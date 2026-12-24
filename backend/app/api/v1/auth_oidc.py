"""Signing in through an external provider (OpenID Connect; plan 06_oidcAccess of release 1.5).

``start`` and ``callback`` are pages the browser opens, not calls of the app: they always answer with a redirect, never with
JSON. What went wrong is a code of a closed list in ``/?auth_error=``, which the login page explains; the reason is in the
log. A precise code comes only after the provider's ticket was checked: every fault before that is ``OIDC_FAILED``.

A round that carries a secret of the app — an invitation — starts from a POST that answers with the provider's address, so
the secret never stands in an address a proxy logs.

The rules are in ``services/accounts``: ``oidc_client`` (what is believed), ``oidc_flow`` (the cookie of a round) and
``oidc_identity`` (who comes in).
"""

import asyncio
import secrets
from typing import Annotated
from urllib.parse import urlencode, urlsplit

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import issue_session_cookie, session_cookie_secure, session_ttl_hours
from backend.app.config.accounts import public_url
from backend.app.config.oidc import OidcConfig, oidc_config
from backend.app.db.models import AccountTokenPurpose
from backend.app.db.session import get_session_generator
from backend.app.schemas.auth import OidcInviteRequest, OidcRoundResponse
from backend.app.services.accounts import oidc_client, oidc_flow, oidc_identity, token_service
from backend.app.services.accounts.oidc_client import OidcProtocolError, OidcUnavailableError
from backend.app.services.accounts.oidc_flow import Flow, FlowExpiredError, FlowKind
from backend.app.services.accounts.oidc_identity import SignInRefusedError
from backend.app.services.platform.client_address import rate_limit_address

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
        "OIDC_NO_ACCOUNT",
        "OIDC_REGISTRATION_CLOSED",
        "OIDC_TOO_MANY_ATTEMPTS",
        "OIDC_UNAVAILABLE",
        "USER_LIMIT_REACHED",
    }
)
#: What a provider says when the person, or its own rules, stopped the sign-in; any other word is a fault of the round.
_DENIED = frozenset({"access_denied", "login_required", "consent_required", "interaction_required", "account_selection_required"})
_LATER = frozenset({"temporarily_unavailable", "server_error"})


class _Denied(Exception):
    """The provider sent the person back without a sign-in."""


# =============================================================================
# THE START
# =============================================================================


async def _begin(config: OidcConfig, kind: FlowKind, landing: str | None, invite_token: str | None = None) -> tuple[Flow, str]:
    """A new round, and the provider's page it goes to."""
    provider = await oidc_client.discover(config)
    flow = Flow(kind=kind, issuer=config.issuer, landing=oidc_flow.safe_landing(landing), invite_token=invite_token)
    return flow, oidc_client.authorization_url(config, provider, state=flow.state, nonce=flow.nonce, verifier=flow.verifier)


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


def _back_with(code: str) -> RedirectResponse:
    """The login page, with the code it explains."""
    return _to(f"/?{urlencode({'auth_error': code})}")


def _report(exc: Exception) -> str:
    """Log why a round ended, and the code of it."""
    if isinstance(exc, SignInRefusedError) and exc.code in AUTH_ERROR_CODES:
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
    config = await asyncio.to_thread(oidc_config)
    if config is None:
        raise HTTPException(status_code=404, detail="No sign-in provider is configured")
    _refuse_wrong_address(request)
    inspection = await token_service.inspect_token(session, body.invite_token, AccountTokenPurpose.INVITE)
    if inspection.status != token_service.TokenStatus.VALID:
        raise HTTPException(status_code=400, detail={"error_code": "INVITE_INVALID", "message": "This invitation is not valid"})
    try:
        flow, address = await _begin(config, "invite", body.redirect, body.invite_token)
    except (OidcUnavailableError, OidcProtocolError) as exc:
        code = _report(exc)
        raise HTTPException(status_code=503 if code == "OIDC_UNAVAILABLE" else 502, detail={"error_code": code, "message": "The sign-in provider cannot be used now"}) from exc
    response.headers.update(_NO_STORE)
    _keep(response, request, flow)
    return OidcRoundResponse(authorization_url=address)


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
    ``/?auth_error=<code>``. The cookie of the round is cleared either way, and a round is over after one return.

    Every parameter is optional here, so a missing one is a code too, not a 422.
    """
    address = rate_limit_address(request)
    reserved = await asyncio.to_thread(oidc_identity.reserve_attempt, address)
    if reserved is not None and not reserved.allowed:
        logger.warning("Sign-in from the provider refused: too many failed returns from one address")
        # The round is not over: who shares the address with whoever failed can still finish it
        return _back_with("OIDC_TOO_MANY_ATTEMPTS")
    failed_checks = False
    try:
        config = await asyncio.to_thread(oidc_config)
        if config is None:
            raise OidcProtocolError("no provider is configured")
        flow = oidc_flow.unpack(request.cookies.get(oidc_flow.FLOW_COOKIE))
        identity = await _returned_identity(config, flow, code=code, state=state, error=error, iss=iss)
        user = await oidc_identity.sign_in(session, identity, config, invite_token=flow.invite_token, address=address, schedule=background.add_task)
        response = _to(flow.landing)
        issue_session_cookie(response, request, user, await session_ttl_hours(session))
    except Exception as exc:  # noqa: BLE001 — a page of the browser: every failure is a code, its cause in the log
        failed_checks = isinstance(exc, OidcProtocolError)
        response = _back_with(_report(exc))
    if not failed_checks:
        await asyncio.to_thread(oidc_identity.give_back_attempt, address, reserved)
    _forget(response, request)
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
