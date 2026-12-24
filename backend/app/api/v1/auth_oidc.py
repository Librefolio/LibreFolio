"""Signing in through an external provider (OpenID Connect; plan 06_oidcAccess of release 1.5).

``start`` and ``callback`` are pages the browser opens, not calls of the app: they always answer with a redirect, never with
JSON. What went wrong is a code of a closed list in ``/?auth_error=``, which the login page explains; the reason is in the
log. A precise code comes only after the provider's ticket was checked: every fault before that is ``OIDC_FAILED``.

One return serves every kind of round (``oidc_flow.FlowKind``), and does one thing for each. A round begun in Profile ends on
the page it began from, with ``auth_done=<outcome>`` or ``auth_error=<code>``; the others say what went wrong on the login page,
with ``auth_from=<kind>`` beside the code when they began from a link, which that page's own button would not use again.

A round that carries a secret of the app — an invitation, an administrator's link — or that acts on the account signed in
starts from a POST that answers with the provider's address: the secret never stands in an address a proxy logs, and no
other site can begin one.

The rules are in ``services/accounts``: ``oidc_client`` (what is believed), ``oidc_flow`` (the cookie of a round),
``oidc_identity`` (who comes in) and ``oidc_linking`` (an account and its links).
"""

import asyncio
import secrets
from typing import Annotated, Any
from urllib.parse import urlencode, urlsplit, urlunsplit

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import confirm_current_password, get_current_user, issue_session_cookie, renew_session_cookie, session_cookie_secure, session_ttl_hours
from backend.app.config.accounts import public_url
from backend.app.config.oidc import OidcConfig, oidc_config
from backend.app.db.models import AccountTokenPurpose, User
from backend.app.db.session import get_session_generator
from backend.app.schemas.auth import OidcInviteRequest, OidcLinkRead, OidcLinkRequest, OidcResetLinkRequest, OidcRoundResponse, OidcSyncRequest
from backend.app.services.accounts import oidc_client, oidc_flow, oidc_identity, oidc_linking, token_service, user_service
from backend.app.services.accounts.oidc_client import OidcProtocolError, OidcUnavailableError
from backend.app.services.accounts.oidc_flow import Flow, FlowExpiredError, FlowKind
from backend.app.services.accounts.oidc_identity import SignInRefusedError
from backend.app.services.email import flows
from backend.app.services.platform.client_address import rate_limit_address
from backend.app.utils.datetime_utils import utcnow

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/auth/oidc", tags=["Auth"])

_NO_STORE = {"Cache-Control": "no-store"}
#: Every code ``/?auth_error=`` may carry: the login page has a text for each, and nothing else leaves in that address.
AUTH_ERROR_CODES = frozenset(
    {
        "ACCOUNT_DISABLED",
        "EMAIL_NOT_VERIFIED",
        "EMAIL_RATE_LIMITED",
        "EMAIL_VERIFICATION_UNAVAILABLE",
        "INVITE_INVALID",
        "OIDC_DENIED",
        "OIDC_EMAIL_MISSING",
        "OIDC_EMAIL_TAKEN",
        "OIDC_FAILED",
        "OIDC_FLOW_EXPIRED",
        "OIDC_GROUP_REQUIRED",
        "OIDC_IDENTITY_IN_USE",
        "OIDC_NO_ACCOUNT",
        "OIDC_REGISTRATION_CLOSED",
        "OIDC_TOO_MANY_ATTEMPTS",
        "OIDC_UNAVAILABLE",
        "TOKEN_INVALID",
        "USER_LIMIT_REACHED",
        "instance_blocked",
    }
)
#: The same for the page a round of Profile comes back to.
PROFILE_ERROR_CODES = frozenset(
    {
        "OIDC_DENIED",
        "OIDC_EMAIL_MISSING",
        "OIDC_EMAIL_TAKEN",
        "OIDC_EMAIL_UNVERIFIED",
        "OIDC_FAILED",
        "OIDC_FLOW_EXPIRED",
        "OIDC_GROUP_REQUIRED",
        "OIDC_IDENTITY_IN_USE",
        "OIDC_OTHER_IDENTITY",
        "OIDC_SESSION_CHANGED",
        "OIDC_TOO_MANY_ATTEMPTS",
        "OIDC_UNAVAILABLE",
        "USER_LIMIT_REACHED",
        "instance_blocked",
    }
)
# What ``auth_done=`` may say: ``linked`` (from Profile, or on the login page from an administrator's link), ``email_updated``
# and ``email_unchanged``.
_PROFILE_PAGE = "/settings"
#: The rounds that begin from a link: ``auth_from=`` names the kind, never the link's token.
_FROM_A_LINK = frozenset({"invite", "reset_link"})
#: What a provider says when the person, or its own rules, stopped the sign-in; any other word is a fault of the round.
_DENIED = frozenset({"access_denied", "login_required", "consent_required", "interaction_required", "account_selection_required"})
_LATER = frozenset({"temporarily_unavailable", "server_error"})


class _Denied(Exception):
    """The provider sent the person back without a sign-in."""


# =============================================================================
# THE START
# =============================================================================


async def _begin(config: OidcConfig, kind: FlowKind, landing: str | None, **carried: Any) -> tuple[Flow, str]:
    """A new round, and the provider's page it goes to; ``carried`` is what its kind needs at the return."""
    provider = await oidc_client.discover(config)
    page = oidc_flow.safe_landing(landing, _PROFILE_PAGE if kind in oidc_flow.FROM_PROFILE else oidc_flow.DEFAULT_LANDING)
    flow = Flow(kind=kind, issuer=config.issuer, landing=page, **carried)
    return flow, oidc_client.authorization_url(config, provider, state=flow.state, nonce=flow.nonce, verifier=flow.verifier)


async def _begin_from_app(request: Request, response: Response, config: OidcConfig, kind: FlowKind, landing: str | None, **carried: Any) -> OidcRoundResponse:
    """A round that starts from a request of the app: 503 ``OIDC_UNAVAILABLE`` or 502 ``OIDC_FAILED`` when it cannot."""
    try:
        flow, address = await _begin(config, kind, landing, **carried)
    except (OidcUnavailableError, OidcProtocolError) as exc:
        code = _report(exc)
        raise HTTPException(status_code=503 if code == "OIDC_UNAVAILABLE" else 502, detail={"error_code": code, "message": "The sign-in provider cannot be used now"}) from exc
    response.headers.update(_NO_STORE)
    _keep(response, request, flow)
    return OidcRoundResponse(authorization_url=address)


async def _config_for_the_app(request: Request) -> OidcConfig:
    """The provider, for a request of the app: 404 without one, 409 ``OIDC_WRONG_ADDRESS`` from another address."""
    config = await asyncio.to_thread(oidc_config)
    if config is None:
        raise HTTPException(status_code=404, detail="No sign-in provider is configured")
    _refuse_wrong_address(request)
    return config


def _keep(response: Response, request: Request, flow: Flow) -> None:
    response.set_cookie(
        oidc_flow.FLOW_COOKIE,
        oidc_flow.pack(flow),
        max_age=oidc_flow.FLOW_COOKIE_SECONDS,
        path=oidc_flow.FLOW_COOKIE_PATH,
        httponly=True,
        samesite="lax",
        secure=session_cookie_secure(request),
    )


def _forget(response: Response, request: Request) -> None:
    response.delete_cookie(oidc_flow.FLOW_COOKIE, path=oidc_flow.FLOW_COOKIE_PATH, httponly=True, samesite="lax", secure=session_cookie_secure(request))


def _to(address: str) -> RedirectResponse:
    return RedirectResponse(address, status_code=302, headers=_NO_STORE)


def _begun(request: Request) -> Flow | None:
    """The round this browser began, out of time too, to know which page it ends on. None for a cookie that says nothing."""
    try:
        return oidc_flow.unpack(request.cookies.get(oidc_flow.FLOW_COOKIE))
    except FlowExpiredError as exc:
        return exc.flow
    except OidcProtocolError:
        return None


def _back_with(code: str, flow: Flow | None = None) -> RedirectResponse:
    """The page that explains the code: the one a round of Profile began from, the login page for any other."""
    if flow is not None and flow.kind in oidc_flow.FROM_PROFILE:
        return _to(_saying(flow.landing, auth_error=code))
    return _to(_saying("/", auth_error=code, **({"auth_from": flow.kind} if flow is not None and flow.kind in _FROM_A_LINK else {})))


def _saying(page: str, **said: str) -> str:
    """``page`` with ``said`` in its query, whatever it already holds."""
    parts = urlsplit(page)
    return urlunsplit(parts._replace(query="&".join(filter(None, (parts.query, urlencode(said))))))


def _report(exc: Exception, codes: frozenset[str] = AUTH_ERROR_CODES) -> str:
    """Log why a round ended, and the code of it, one of ``codes``."""
    if isinstance(exc, SignInRefusedError) and exc.code in codes:
        logger.info("Sign-in from the provider refused", code=exc.code)
        return exc.code
    if isinstance(exc, FlowExpiredError):
        logger.info("Sign-in from the provider: the round is over, or its cookie did not come back")
        return "OIDC_FLOW_EXPIRED"
    if isinstance(exc, _Denied):
        logger.info("Sign-in from the provider: sent back without a sign-in", reason=str(exc))
        return "OIDC_DENIED"
    if isinstance(exc, OidcUnavailableError):
        logger.warning("The sign-in provider does not answer", reason=str(exc))
        return "OIDC_UNAVAILABLE"
    if isinstance(exc, OidcProtocolError):
        logger.warning("Sign-in from the provider failed", reason=str(exc))
        return "OIDC_FAILED"
    # A database error would print its parameters, an address among them: its class alone
    logger.error("Sign-in from the provider failed", reason=type(exc).__name__, exc_info=None if isinstance(exc, SQLAlchemyError) else exc)
    return "OIDC_FAILED"


@router.get("/start", status_code=302, response_class=RedirectResponse, summary="Go to the sign-in provider")
async def start(request: Request, redirect: str | None = None) -> Response:
    """Open the provider's sign-in page: the button of the login page. ``redirect`` is the page of the app to land on.

    Always a redirect: to the provider, or to ``/?auth_error=<code>`` (``OIDC_UNAVAILABLE``, ``OIDC_FAILED``).
    """
    try:
        config = await asyncio.to_thread(oidc_config)
        if config is None:
            raise OidcProtocolError("no provider is configured")
        flow, address = await _begin(config, "login", redirect)
    except Exception as exc:  # noqa: BLE001 — a page of the browser: every failure is a code, its cause in the log
        return _back_with(_report(exc))
    response = _to(address)
    _keep(response, request, flow)
    return response


def _origin(address: str) -> tuple[str, str | None, int | None]:
    parts = urlsplit(address)
    return parts.scheme.lower(), parts.hostname, parts.port or {"https": 443, "http": 80}.get(parts.scheme.lower())


def _refuse_wrong_address(request: Request) -> None:
    """409 ``OIDC_WRONG_ADDRESS`` when the app is open at another address than ``LIBREFOLIO_PUBLIC_URL``: the provider sends
    people back there, where the cookie of this round would not be. No ``Origin``, or an opaque one, says nothing."""
    said, ours = request.headers.get("origin"), public_url()
    if said in (None, "", "null") or ours is None:
        return
    try:
        same = _origin(said) == _origin(ours)
    except ValueError:
        same = False
    if not same:
        raise HTTPException(status_code=409, detail={"error_code": "OIDC_WRONG_ADDRESS", "message": "Open the app at its public address to go through the sign-in provider", "address": ours})


@router.post("/invite", response_model=OidcRoundResponse)
async def start_with_invite(body: OidcInviteRequest, request: Request, response: Response, session: Annotated[AsyncSession, Depends(get_session_generator)]) -> OidcRoundResponse:
    """Begin the sign-in that opens the account of an invitation; the app then loads ``authorization_url``.

    A POST, so the invitation's token stands in no address. It is spent only when the account is created. 404 without a
    provider; 400 ``INVITE_INVALID``; 409 ``OIDC_WRONG_ADDRESS`` with the ``address`` to open; 503 ``OIDC_UNAVAILABLE``;
    502 ``OIDC_FAILED``.
    """
    config = await _config_for_the_app(request)
    inspection = await token_service.inspect_token(session, body.invite_token, AccountTokenPurpose.INVITE)
    if inspection.status != token_service.TokenStatus.VALID:
        raise HTTPException(status_code=400, detail={"error_code": "INVITE_INVALID", "message": "This invitation is not valid"})
    return await _begin_from_app(request, response, config, "invite", body.redirect, invite_token=body.invite_token)


@router.get("/link", response_model=OidcLinkRead, summary="The account's link to the sign-in provider")
async def read_link(current_user: Annotated[User, Depends(get_current_user)], session: Annotated[AsyncSession, Depends(get_session_generator)]) -> OidcLinkRead:
    """Whether the account signed in is linked to today's provider, and what it may do with the link."""
    state = await oidc_linking.link_state(session, current_user)
    return OidcLinkRead(
        linked=state.link is not None,
        linked_at=state.link.created_at if state.link else None,
        last_login_at=state.link.last_login_at if state.link else None,
        has_password=state.has_password,
        password_allowed=state.password_allowed,
        can_unlink=state.can_unlink,
        can_sync=state.can_sync,
    )


@router.post("/link", response_model=OidcRoundResponse, summary="Link the account to the sign-in provider")
async def start_link(body: OidcLinkRequest, request: Request, response: Response, current_user: Annotated[User, Depends(get_current_user)], session: Annotated[AsyncSession, Depends(get_session_generator)]) -> OidcRoundResponse:
    """Begin the round that links the account signed in; the app then loads ``authorization_url``.

    It needs the current password, under the limit of the sign-in, even one that no longer signs in here: a stolen session
    must not become a way in that outlives it. The browser comes back to ``redirect`` with ``auth_done=linked`` or
    ``auth_error=<code>``. 404 without a provider; 409 ``OIDC_WRONG_ADDRESS`` or ``OIDC_ALREADY_LINKED``; 400
    ``CURRENT_PASSWORD_INVALID``; 429 ``TOO_MANY_ATTEMPTS``; 503 ``OIDC_UNAVAILABLE``; 502 ``OIDC_FAILED``.
    """
    config = await _config_for_the_app(request)
    if (await oidc_linking.link_state(session, current_user)).link is not None:
        raise HTTPException(status_code=409, detail={"error_code": "OIDC_ALREADY_LINKED", "message": "This account is already linked to the sign-in provider"})
    await confirm_current_password(current_user, body.current_password, request, refused="Link to the sign-in provider refused: wrong current password")
    return await _begin_from_app(request, response, config, "link", body.redirect, user_id=current_user.id, session_version=current_user.session_version)


@router.delete("/link", status_code=204, summary="Unlink the account from the sign-in provider")
async def remove_link(current_user: Annotated[User, Depends(get_current_user)], session: Annotated[AsyncSession, Depends(get_session_generator)]) -> Response:
    """Take every link of the account signed in away, those to an earlier provider included. 409 ``OIDC_LAST_WAY_IN``, and
    nothing changed, when no password would open the account."""
    if not await oidc_linking.unlink(session, current_user):
        raise HTTPException(status_code=409, detail={"error_code": "OIDC_LAST_WAY_IN", "message": "The sign-in provider is this account's only way in"})
    return Response(status_code=204)


@router.post("/sync", response_model=OidcRoundResponse, summary="Take the email address from the sign-in provider again")
async def start_sync(body: OidcSyncRequest, request: Request, response: Response, current_user: Annotated[User, Depends(get_current_user)], session: Annotated[AsyncSession, Depends(get_session_generator)]) -> OidcRoundResponse:
    """Begin the round that updates the email address of an account without a password; the app then loads
    ``authorization_url``.

    The browser comes back to ``redirect`` with ``auth_done=email_updated`` or ``email_unchanged``, or ``auth_error=<code>``.
    404 without a provider; 409 ``OIDC_WRONG_ADDRESS``, or ``OIDC_SYNC_UNAVAILABLE`` for an account that is not linked or
    whose address does not follow the provider; 503 ``OIDC_UNAVAILABLE``; 502 ``OIDC_FAILED``.
    """
    config = await _config_for_the_app(request)
    if not (await oidc_linking.link_state(session, current_user)).can_sync:
        raise HTTPException(status_code=409, detail={"error_code": "OIDC_SYNC_UNAVAILABLE", "message": "The email address of this account does not follow the sign-in provider"})
    return await _begin_from_app(request, response, config, "sync", body.redirect, user_id=current_user.id, session_version=current_user.session_version)


@router.post("/reset-link", response_model=OidcRoundResponse, summary="Link the account of a password-reset link")
async def start_with_reset_link(body: OidcResetLinkRequest, request: Request, response: Response, session: Annotated[AsyncSession, Depends(get_session_generator)]) -> OidcRoundResponse:
    """Begin the round that spends a password-reset link to link its account to whoever comes back from the provider.

    A POST, so the token stands in no address. The link is spent only when the account is linked; the browser then goes to
    the login page with ``auth_done=linked``, or ``auth_error=<code>``. 404 without a provider; 409 ``OIDC_WRONG_ADDRESS``;
    400 ``TOKEN_INVALID``; 403 ``OIDC_LINK_NOT_OFFERED`` for a link the account asked for alone and that may set a password;
    503 ``OIDC_UNAVAILABLE``; 502 ``OIDC_FAILED``.
    """
    config = await _config_for_the_app(request)
    inspection = await token_service.inspect_token(session, body.token, AccountTokenPurpose.PASSWORD_RESET)
    record = inspection.record
    owner = await user_service.get_user_by_id(session, record.user_id) if record is not None and record.user_id is not None else None
    if inspection.status != token_service.TokenStatus.VALID or record is None or owner is None:
        raise HTTPException(status_code=400, detail={"error_code": "TOKEN_INVALID", "message": "This link is not valid"})
    if not await oidc_linking.link_offered(session, record, owner):
        raise HTTPException(status_code=403, detail={"error_code": "OIDC_LINK_NOT_OFFERED", "message": "This link only sets a new password"})
    return await _begin_from_app(request, response, config, "reset_link", None, reset_token=body.token)


# =============================================================================
# THE RETURN
# =============================================================================


@router.get("/callback", status_code=302, response_class=RedirectResponse, summary="Come back from the sign-in provider")
async def callback(
    request: Request,
    background: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session_generator)],
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    iss: str | None = None,
) -> Response:
    """Where the provider sends the browser back: the session cookie of a password sign-in and the page to land on, or
    ``/?auth_error=<code>``; for a round of Profile, the page it began from with its outcome. The cookie of the round is
    cleared either way, and a round is over after one return.

    Every parameter is optional here, so a missing one is a code too, not a 422.
    """
    address = rate_limit_address(request)
    reserved = await asyncio.to_thread(oidc_identity.reserve_attempt, address)
    if reserved is not None and not reserved.allowed:
        logger.warning("Sign-in from the provider refused: too many failed returns from one address")
        # The round is not over: who shares the address with whoever failed can still finish it
        return _back_with("OIDC_TOO_MANY_ATTEMPTS", _begun(request))
    failed_checks = False
    try:
        config = await asyncio.to_thread(oidc_config)
        if config is None:
            raise OidcProtocolError("no provider is configured")
        flow = oidc_flow.unpack(request.cookies.get(oidc_flow.FLOW_COOKIE))
        identity = await _returned_identity(config, flow, code=code, state=state, error=error, iss=iss)
        if flow.kind in ("login", "invite"):
            user = await oidc_identity.sign_in(session, identity, config, invite_token=flow.invite_token, address=address, schedule=background.add_task)
            response = _to(flow.landing)
            issue_session_cookie(response, request, user, await session_ttl_hours(session), origin="provider")
        else:
            await oidc_identity.refuse_when_closed(session, identity, config)
            if flow.kind == "reset_link":
                linked = await oidc_linking.link_with_reset_link(session, identity, config, token=flow.reset_token, now=utcnow())
                background.add_task(flows.provider_linked_work, linked, config.button_label, engine=session.bind)
                response = _to(_saying("/", auth_done="linked"))
            else:
                response = await _finish_from_profile(request, background, session, flow, identity, config)
    except Exception as exc:  # noqa: BLE001 — a page of the browser: every failure is a code, its cause in the log
        failed_checks = isinstance(exc, OidcProtocolError)
        begun = _begun(request)
        response = _back_with(_report(exc, PROFILE_ERROR_CODES if begun is not None and begun.kind in oidc_flow.FROM_PROFILE else AUTH_ERROR_CODES), begun)
    if not failed_checks:
        await asyncio.to_thread(oidc_identity.give_back_attempt, address, reserved)
    _forget(response, request)
    return response


async def _finish_from_profile(request: Request, background: BackgroundTasks, session: AsyncSession, flow: Flow, identity: oidc_client.Identity, config: OidcConfig) -> Response:
    """A round of Profile: this browser must still hold the session that began it, whose account it changes."""
    try:
        current_user = await get_current_user(request, session)
    except HTTPException:
        raise SignInRefusedError("OIDC_SESSION_CHANGED") from None
    if current_user.id != flow.user_id:
        raise SignInRefusedError("OIDC_SESSION_CHANGED")
    if flow.kind == "link":
        await oidc_linking.link(session, identity, config, user_id=flow.user_id, session_version=flow.session_version)
        background.add_task(flows.provider_linked_work, flow.user_id, config.button_label, engine=session.bind)
        return _to(_saying(flow.landing, auth_done="linked"))
    if flow.kind != "sync":
        raise OidcProtocolError("a kind of round the return does not serve")
    user, previous = await oidc_linking.synchronize(session, identity, config, user_id=flow.user_id, session_version=flow.session_version, now=utcnow())
    response = _to(_saying(flow.landing, auth_done="email_unchanged" if previous is None else "email_updated"))
    if previous is not None:
        background.add_task(flows.email_changed_work, user.id, previous, user.email, engine=session.bind, provider=config.button_label)
        await renew_session_cookie(response, request, user, session)
    return response


async def _returned_identity(config: OidcConfig, flow: Flow, *, code: str | None, state: str | None, error: str | None, iss: str | None) -> oidc_client.Identity:
    """Who came back, once the return is the one this browser's round waits for."""
    if state is None or not secrets.compare_digest(state.encode(), flow.state.encode()):
        raise OidcProtocolError("return: its state is not the one of this browser's round")
    if flow.issuer != config.issuer:
        raise FlowExpiredError()  # the provider was changed during the round
    if iss is not None and iss != config.issuer:
        raise OidcProtocolError("return: it names another issuer")
    if error is not None:
        word = oidc_client.error_word(error)
        if word in _DENIED:
            raise _Denied(word)
        raise OidcUnavailableError(f"return: {word}") if word in _LATER else OidcProtocolError(f"return: {word}")
    provider = await oidc_client.discover(config)
    if iss is None and provider.names_itself:
        raise OidcProtocolError("return: it does not name its issuer, which the provider promises")
    if not code:
        raise OidcProtocolError("return: no code")
    return await oidc_client.identify(config, provider, code=code, verifier=flow.verifier, nonce=flow.nonce)
