"""
User endpoints.

Provides user search functionality for features like broker sharing.
A normal search gives no email; only the administrators' search (admins=true) does, for the ask-admin window.
"""

import asyncio
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import account_protection
from backend.app.api.v1.auth import deletion_preview_read, get_current_user
from backend.app.api.v1.settings import require_admin
from backend.app.db.models import AccountToken, AccountTokenPurpose, User, UserIdentity
from backend.app.db.session import begin_writes, get_session_generator
from backend.app.logging_config import get_logger
from backend.app.schemas.settings import PasswordLoginMode
from backend.app.schemas.users import (
    AccountDeletionPreviewRead,
    AccountLinkListResponse,
    AccountLinkRead,
    AddressProbeIssued,
    AdminUserListResponse,
    AdminUserRead,
    AdminUserUpdateRequest,
    InviteCreateRequest,
    InviteCreateResponse,
    InviteRead,
    LinkTokenResponse,
    OnboardingResetRequest,
    OverLimitRead,
    OverLimitResolveRequest,
    OverLimitResolveResponse,
    OverLimitUserRead,
    UserSearchItem,
    UserSearchResponse,
    UserUsageRead,
)
from backend.app.services.accounts import account_links, address_probe, email_change, password_login, registration_service, token_service, user_limit_service, user_service
from backend.app.services.accounts.auth_service import has_password
from backend.app.services.accounts.onboarding_service import reset_onboarding_progress
from backend.app.services.accounts.registration_service import RegistrationError
from backend.app.services.accounts.user_service import search_users
from backend.app.services.email import verification as email_verification
from backend.app.services.platform.instance_key import InstanceKeyError

logger = get_logger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/search", response_model=UserSearchResponse, response_model_exclude_unset=True, summary="Search users by username")
async def search_users_endpoint(
    q: str = Query("", description="Search query; empty lists all active users (used to pre-populate selects)"),
    exclude_broker_id: int | None = Query(None, description="Exclude users already on this broker"),
    admins: bool = Query(False, description="If true, return only superusers, each flagged is_admin=true"),
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session_generator),
):
    """
    Search for users by username (ILIKE match). Email only with admins=true, for the ask-admin window; a normal search has none. An empty query returns every active user so pickers can show the full list up-front. Optionally excludes users already having access to a specific broker. With admins=true, returns only superusers (used by the update-check hint that points non-admins to an administrator).
    """
    results = await search_users(
        session=session,
        query=q,
        exclude_broker_id=exclude_broker_id,
        admins_only=admins,
    )

    users = [UserSearchItem(**r) for r in results]
    return UserSearchResponse(items=users)


# =============================================================================
# Administration (admin only)
# Static paths first: /users/invites and /users/account-links must not be read as /users/{user_id}.
# =============================================================================


def _usage_read(usage: registration_service.UserUsage) -> UserUsageRead:
    """The usage of the instance as administrators see it, the subscription link included."""
    return UserUsageRead(used=usage.used, max_users=usage.max_users, billing_url=registration_service.billing_link())


def _limit_reached(usage: registration_service.UserUsage) -> HTTPException:
    """409 for an administrator who asks past the limit: with the numbers and the subscription link."""
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"error_code": "USER_LIMIT_REACHED", "message": "The instance has reached its maximum number of users", "limit": usage.max_users, "used": usage.used, "billing_url": registration_service.billing_link()},
    )


def _invite_read(invite: AccountToken) -> InviteRead:
    return InviteRead(id=invite.id, grants_admin=invite.grants_admin, email=invite.email, created_at=invite.created_at, expires_at=invite.expires_at, created_by_user_id=invite.created_by_user_id)


def _admin_user_read(
    user: User,
    *,
    protection: Optional[user_service.ProtectionContext] = None,
    holds_place: bool = False,
    pending_setup: bool = False,
    pending_verification: bool = False,
    pending_email_change: bool = False,
    avatar_url: Optional[str] = None,
    link: Optional[UserIdentity],
    password_mode: PasswordLoginMode,
) -> AdminUserRead:
    return AdminUserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        created_at=user.created_at,
        protected=user_service.account_protection(user, protection) is not None,
        holds_place=holds_place,
        pending_setup=pending_setup,
        pending_verification=pending_verification,
        pending_email_change=pending_email_change,
        avatar_url=avatar_url,
        has_password=has_password(user.hashed_password),
        password_allowed=password_login.may_use_password(password_mode, is_superuser=user.is_superuser),
        provider_linked=link is not None,
        provider_last_login_at=link.last_login_at if link is not None else None,
        has_way_in=link is not None or password_login.password_opens(user, password_mode),
    )


def _protected(user: User, message: str = account_protection.CHANGE_MESSAGE) -> Optional[HTTPException]:
    """409 ``ACCOUNT_PROTECTED`` when nobody may delete, deactivate or demote ``user``; ``message`` words it (the shared answer: ``api/account_protection.py``)."""
    return account_protection.protection_refusal(user, message)


def _user_not_found() -> HTTPException:
    """404 for an account that does not exist, or no longer does (A-54): one body, ``_user_or_404``'s."""
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


async def _user_or_404(session: AsyncSession, user_id: int) -> User:
    user = await user_service.get_user_by_id(session, user_id)
    if user is None:
        raise _user_not_found()
    return user


@router.post("/invites", response_model=InviteCreateResponse, status_code=status.HTTP_201_CREATED, summary="Create an invitation (admin)")
async def create_invite(request: InviteCreateRequest, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> InviteCreateResponse:
    """Create an invitation and return its link, once. Refused when registration is disabled or no place is left."""
    try:
        issued = await registration_service.create_invite(session, created_by_user_id=admin.id, grants_admin=request.grants_admin, email=request.email)
    except RegistrationError as exc:
        await session.rollback()
        if exc.code == "USER_LIMIT_REACHED":
            raise _limit_reached(await registration_service.user_usage(session)) from None
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": exc.code, "message": exc.message}) from None
    await session.commit()
    path = token_service.token_path(AccountTokenPurpose.INVITE, issued.token)
    return InviteCreateResponse(invite=_invite_read(issued.record), token=issued.token, path=path, url=registration_service.public_link(path))


def _account_link_read(view: account_links.AccountLinkView) -> AccountLinkRead:
    record = view.record
    used = view.state == account_links.LinkState.USED
    revoked = view.state == account_links.LinkState.REVOKED
    return AccountLinkRead(
        id=record.id,
        purpose=AccountTokenPurpose(record.purpose).value,
        state=view.state.value,
        revocable=view.revocable,
        username=view.username,
        email=record.email,
        grants_admin=record.grants_admin,
        created_by_username=view.created_by_username,
        created_at=record.created_at,
        expires_at=record.expires_at,
        used_at=record.consumed_at if used else None,
        used_by_username=view.used_by_username,
        revoked_at=record.revoked_at if revoked else None,
    )


@router.get("/account-links", response_model=AccountLinkListResponse, summary="List every account link with its state (admin)")
async def list_account_links(admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> AccountLinkListResponse:
    """Every account link — invitations, password resets, email verifications, the setup link, the owner's email
    change, the changes of address asked from Profile —, newest first, each with its state: ``open``, ``used``,
    ``expired`` or ``revoked``. Never a token."""
    return AccountLinkListResponse(items=[_account_link_read(view) for view in await account_links.list_links(session)])


@router.delete("/account-links/{link_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Revoke an open account link (admin)")
async def revoke_account_link(link_id: int, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> Response:
    """Revoke an open link: it stops working at once; an invitation frees its place; a change of address asked from
    Profile stops waiting (the account keeps its address).

    404 when no such link is open (unknown, used, expired or revoked); 409 ``LINK_NOT_REVOCABLE`` for the setup link of
    the initial administrator (cancelled from its account) and the owner's email change (driven by the host).
    """
    outcome = await account_links.revoke_link(session, link_id)
    if outcome == "not_found":
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account link not found")
    if outcome == "not_revocable":
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "LINK_NOT_REVOCABLE", "message": "This link is not revoked here"})
    await session.commit()
    logger.info("Account link revoked by an administrator", link_id=link_id, admin_id=admin.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/over-limit", response_model=OverLimitRead, summary="The accounts over the plan, and who may stay (admin)")
async def list_over_limit(admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> OverLimitRead:
    """When the active accounts outnumber ``LIBREFOLIO_MAX_USERS``: the numbers and the active accounts to choose from
    (who must stay is marked ``protected``). Otherwise ``over_limit`` is false and ``users`` is empty."""
    choice = await user_limit_service.list_for_choice(session, admin)
    return OverLimitRead(
        over_limit=choice.over_limit,
        active=choice.active,
        max_users=choice.max_users,
        live_invites=choice.live_invites,
        max_keep=choice.max_keep,
        users=[OverLimitUserRead(id=row.id, username=row.username, email=row.email, is_superuser=row.is_superuser, protected=row.protected, owned_brokers_alone=row.owned_brokers_alone) for row in choice.users],
    )


_OVER_LIMIT_REFUSALS = {"NOT_OVER_LIMIT": status.HTTP_409_CONFLICT}


@router.post("/over-limit/resolve", response_model=OverLimitResolveResponse, summary="Choose who keeps the access when the accounts are over the plan (admin)")
async def resolve_over_limit(request: OverLimitResolveRequest, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> OverLimitResolveResponse:
    """Keep the accounts of ``keep_user_ids``; deactivate every other active account (sessions end, nothing is deleted).
    Live invitations are revoked only as far as the kept accounts need their places. All or nothing, in one transaction.

    409 ``NOT_OVER_LIMIT``: the instance is not over its limit (another administrator chose first). 422 ``UNKNOWN_USER``,
    ``TOO_MANY_KEPT``, ``PROTECTED_MISSING`` or ``NO_ADMIN_KEPT``: the choice breaks a rule, and nothing changed."""
    try:
        resolution = await user_limit_service.resolve(session, admin, request.keep_user_ids)
    except user_limit_service.UserLimitError as refused:
        raise HTTPException(status_code=_OVER_LIMIT_REFUSALS.get(refused.code, status.HTTP_422_UNPROCESSABLE_CONTENT), detail={"error_code": refused.code, "message": str(refused)}) from None
    return OverLimitResolveResponse(kept=resolution.kept, deactivated=resolution.deactivated, revoked_invites=resolution.revoked_invites)


@router.post("/address-probe", response_model=AddressProbeIssued, summary="A nonce to check that this instance answers at another address (admin)")
def issue_address_probe(admin: Annotated[User, Depends(require_admin)]) -> AddressProbeIssued:
    """A short-lived signed nonce: ``GET <address>/api/v1/auth/address-probe?nonce=…`` answers ``match: true`` only
    when this instance answers at that address. Sync: deriving the key reads the instance key file. An instance key
    that cannot be used answers 503 ``INSTANCE_KEY_UNAVAILABLE`` (H-19): the configuration checks say why.
    """
    try:
        nonce, expires_at = address_probe.issue_probe_nonce()
    except InstanceKeyError:
        logger.warning("Address probe: the instance key cannot be used, no nonce issued", admin_id=admin.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "INSTANCE_KEY_UNAVAILABLE", "message": "The instance key cannot be used: see the configuration checks"},
        ) from None
    return AddressProbeIssued(nonce=nonce, expires_at=expires_at)


@router.get("", response_model=AdminUserListResponse, summary="List every account (admin)")
async def list_accounts(admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> AdminUserListResponse:
    """Every account, oldest first, with the usage of the instance."""
    users = await user_service.list_users(session)
    # The waiting accounts whose live verification link already holds their place: Reactivate needs no free one (workstream E)
    holders = await email_verification.place_holders(session)
    # The initial administrator waiting for its setup link (F02): the tab offers it no reactivation
    pending = await registration_service.pending_admin_ids(session)
    # The accounts waiting for their email verification, live link or expired: the tab badges them (E-7)
    waiting = await email_verification.waiting_ids(session)
    # The accounts whose change of address asked from Profile waits for its link (project 71): the tab badges them
    changing = await email_change.pending_ids(session)
    # Each account's avatar, drawn after the row's chevron (N69-4): one query for the whole list
    avatars = await user_service.avatar_urls(session, [user.id for user in users])
    # The profile and the owner's address, read once for the whole list (A-63 (c)): not once per row
    protection = await asyncio.to_thread(user_service.protection_context)
    # How each account may come in: its link to the sign-in provider, and who may use a password
    links = await password_login.links_to_provider(session, [user.id for user in users])
    mode = (await password_login.password_login_state(session)).mode
    return AdminUserListResponse(
        items=[
            _admin_user_read(
                user,
                protection=protection,
                holds_place=user.id in holders,
                pending_setup=user.id in pending,
                pending_verification=user.id in waiting,
                pending_email_change=user.id in changing,
                avatar_url=avatars.get(user.id),
                link=links.get(user.id),
                password_mode=mode,
            )
            for user in users
        ],
        usage=_usage_read(await registration_service.user_usage(session)),
    )


#: The refusal of a reactivation or a demotion of the initial administrator waiting for its setup (F02, A-43).
_PENDING_SETUP_DETAIL = {"error_code": "PENDING_SETUP", "message": "This administrator activates the account through its setup link"}


@router.patch("/{user_id}", response_model=AdminUserRead, summary="Activate, deactivate, promote or demote an account (admin)")
async def update_account(user_id: int, request: AdminUserUpdateRequest, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> AdminUserRead:
    """Change whether an account is active and an administrator, all or nothing.

    A protected account is neither deactivated nor demoted (409 ``ACCOUNT_PROTECTED``, before any other refusal). The
    last active administrator can be neither deactivated nor demoted (409 ``LAST_ADMIN``); a reactivation needs a free
    place (409 ``USER_LIMIT_REACHED``), except for an account waiting for its email verification with a live link,
    which already holds one. The initial administrator waiting for its setup (F02) is neither reactivated nor demoted
    here (409 ``PENDING_SETUP``): nobody knows its password, and it keeps its role until its setup. Deactivating it
    cancels its setup link (A-43): the link stops working and the account keeps waiting; a protected one refuses that
    too. With ``cancel_setup`` the request is that cancellation and nothing else: an account that no longer waits — its
    setup done since the caller looked — answers 409 ``SETUP_COMPLETED``, nothing changed (A-51). The service decides
    under SQLite's write lock, from the account as it is then: one deleted since the route read it answers 404 (A-54); the
    place a reactivation needs is counted under the same lock (A-56). Deactivating or demoting ends every session of the
    account.
    """
    user = await _user_or_404(session, user_id)
    pending = await registration_service.is_pending_admin(session, user)
    deactivate = request.is_active is False and user.is_active
    # Deactivating the initial administrator waiting for its setup, already inactive, cancels its setup link (A-43):
    # a deactivation all the same, which a protected account refuses
    cancel = request.is_active is False and pending
    demote = request.is_superuser is False and user.is_superuser
    if (deactivate or cancel or demote) and (refusal := _protected(user)):
        raise refusal
    if demote and pending:
        # The initial administrator keeps its role until its setup (A-43): to cancel it, deactivate it or delete it
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_PENDING_SETUP_DETAIL)
    if request.is_active is True and not user.is_active:
        if pending:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_PENDING_SETUP_DETAIL)
        # Counted under SQLite's write lock (A-56): of two reactivations that saw the last free place, the second sees the
        # first; update_user_status then decides under the same lock
        await begin_writes(session, User)
        usage = await registration_service.user_usage(session)
        # An account waiting for its email verification already holds its place while its link is live (workstream E).
        if usage.full and not await email_verification.holds_place(session, user):
            await session.rollback()
            raise _limit_reached(usage)
    outcome = await user_service.update_user_status(session, user, is_active=request.is_active, is_superuser=request.is_superuser, cancel_setup=request.cancel_setup)
    if outcome == "NOT_FOUND":
        raise _user_not_found()
    if outcome == "LAST_ADMIN":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "LAST_ADMIN", "message": "The last active administrator can be neither deactivated nor demoted"})
    if outcome == "SETUP_COMPLETED":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "SETUP_COMPLETED", "message": "This account does not wait for its setup: nothing was changed"})
    logger.info("Account updated by an administrator", user_id=user.id, admin_id=admin.id, is_active=user.is_active, is_superuser=user.is_superuser)
    # The answer replaces the row in the Users tab: it carries the same flags as the list (workstream E, F02, E-7).
    avatars = await user_service.avatar_urls(session, [user.id])
    return _admin_user_read(
        user,
        holds_place=await email_verification.holds_place(session, user),
        pending_setup=await registration_service.is_pending_admin(session, user),
        pending_verification=await email_verification.awaiting_verification(session, user),
        pending_email_change=await email_change.pending(session, user.id) is not None,
        avatar_url=avatars.get(user.id),
        link=(await password_login.links_to_provider(session, [user.id])).get(user.id),
        password_mode=(await password_login.password_login_state(session)).mode,
    )


@router.get("/{user_id}/deletion-preview", response_model=AccountDeletionPreviewRead, summary="What deleting an account would take with it (admin)")
async def preview_account_deletion(user_id: int, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> AccountDeletionPreviewRead:
    """The brokers that would go with the account, those where only its access would go, and the transfers left
    unpaired. Nothing is written.
    """
    preview = await user_service.preview_user_deletion(session, user_id)
    if preview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return deletion_preview_read(preview)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an account (admin)")
async def delete_account(user_id: int, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> Response:
    """Delete an account by the rule of deleting one's own: its brokers per ``deletion-preview``, then the account.

    Refused for the caller's own account (409 ``SELF_DELETION``: that is deleted from the profile), for a protected
    account (409 ``ACCOUNT_PROTECTED``, before any other answer: demoting it would be refused too) and for an
    administrator (409 ``DEMOTE_FIRST``: demote it first, so the last one never goes from here) — but the initial
    administrator waiting for its setup, which cannot be demoted and never was an active one: deleting it is the hard
    cancellation of its setup (A-43). Whether the account is an administrator, and whether it still waits, are read under
    SQLite's write lock: one set up (A-51) or promoted (A-55) since the route read it answers ``DEMOTE_FIRST``, one deleted
    meanwhile 404 (A-54). All or nothing; cannot be undone.
    """
    user = await _user_or_404(session, user_id)
    if user.id == admin.id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "SELF_DELETION", "message": "Delete your own account from your profile"})
    if refusal := _protected(user):
        raise refusal
    # Decided under SQLite's write lock, from the account as it is then: one set up (A-51) or promoted (A-55) since the
    # read above is an active administrator, which goes only after its demotion; one deleted meanwhile is not found (A-54)
    if not await user_service.refreshed_under_lock(session, user):
        raise _user_not_found()
    if user.is_superuser and not await registration_service.is_pending_admin(session, user):
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "DEMOTE_FIRST", "message": "An administrator must be demoted before it can be deleted"})
    # A failed deletion rolls the session back and expires every object in it, the caller's included: read them first
    username, admin_id = user.username, admin.id
    try:
        result = await user_service.delete_account(session, user)
    except Exception as exc:
        logger.exception("Account deletion by an administrator failed: nothing was deleted", user_id=user_id, admin_id=admin_id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Account deletion failed: nothing was deleted") from exc
    logger.warning("Account deleted by an administrator", user_id=user_id, username=username, admin_id=admin_id, brokers_deleted=result.deleted_broker_ids, files_removed=result.files_removed)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{user_id}/password-reset-link", response_model=LinkTokenResponse, status_code=status.HTTP_201_CREATED, summary="Create a password-reset link (admin)")
async def create_password_reset_link(user_id: int, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> LinkTokenResponse:
    """A single-use link to set a new password, shown once; the links issued before for that account stop working.

    An account deleted since the route read it answers 404 (A-54). A protected account (the paying administrator of a
    managed instance) answers 409 ``ACCOUNT_PROTECTED`` before anything else: no link is made and none is revoked.
    """
    user = await _user_or_404(session, user_id)
    if refusal := _protected(user, account_protection.ELSEWHERE_MESSAGE):
        raise refusal
    if not await user_service.refreshed_under_lock(session, user):
        raise _user_not_found()
    issued = await user_service.create_password_reset(session, user, created_by_user_id=admin.id)
    await session.commit()
    path = token_service.token_path(AccountTokenPurpose.PASSWORD_RESET, issued.token)
    return LinkTokenResponse(token=issued.token, path=path, url=registration_service.public_link(path), expires_at=issued.record.expires_at)


@router.post("/{user_id}/sessions/revoke", status_code=status.HTTP_204_NO_CONTENT, summary="Sign an account out everywhere (admin)")
async def revoke_account_sessions(user_id: int, admin: Annotated[User, Depends(require_admin)], session: AsyncSession = Depends(get_session_generator)) -> Response:
    """End every session of the account: each device is signed out at its next request. An account deleted since the
    route read it answers 404 (A-54). A protected account (the paying administrator of a managed instance) answers 409
    ``ACCOUNT_PROTECTED`` before anything else: no session ends.
    """
    user = await _user_or_404(session, user_id)
    if refusal := _protected(user, account_protection.ELSEWHERE_MESSAGE):
        raise refusal
    if not await user_service.refreshed_under_lock(session, user):
        raise _user_not_found()
    await user_service.end_sessions(session, user)
    await session.commit()
    logger.info("Sessions ended by an administrator", user_id=user.id, admin_id=admin.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{user_id}/onboarding/reset", status_code=status.HTTP_204_NO_CONTENT, summary="Restart the onboarding of an account (admin)")
async def reset_account_onboarding(
    user_id: int,
    admin: Annotated[User, Depends(require_admin)],
    request: Optional[OnboardingResetRequest] = None,
    session: AsyncSession = Depends(get_session_generator),
) -> Response:
    """Put the onboarding flows of the account — all of them, or ``flow`` — back to pending, steps included. An account
    deleted since the route read it answers 404 (A-54).
    """
    user = await _user_or_404(session, user_id)
    if not await user_service.refreshed_under_lock(session, user):
        raise _user_not_found()
    flow = request.flow if request is not None else None
    await reset_onboarding_progress(session, user.id, flow)
    logger.info("Onboarding reset by an administrator", user_id=user.id, admin_id=admin.id, flow=flow.value if flow else None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
