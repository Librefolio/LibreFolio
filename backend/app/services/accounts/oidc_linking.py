"""An account and its links to the sign-in provider (plan 06_oidcAccess of release 1.5): link, unlink, synchronise, and the
way back an administrator's link gives.

What a person proves decides what they may do. From Profile, the current password links the account, even one that no
longer signs in here; with an administrator's link, the link does, and the new link takes the place of every other. Linking
is never a sign-in: ``last_login_at`` stays empty until somebody comes in through it.

«Linked» always means to today's provider. A link to an earlier one opens nothing: it is no way in, and goes with the
others when the account is unlinked.

Every decision is taken under SQLite's write lock, on the account as it is then. A refusal is ``SignInRefusedError`` with the
code the page explains, and nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import structlog
from sqlalchemy import and_, delete, not_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.oidc import OidcConfig
from backend.app.db.models import AccountToken, User, UserIdentity
from backend.app.db.session import begin_writes
from backend.app.services.accounts import password_login, user_service
from backend.app.services.accounts.auth_service import has_password
from backend.app.services.accounts.oidc_client import Identity
from backend.app.services.accounts.oidc_identity import SignInRefusedError, follows_provider, linked_user, require_group, take_address, usable_address

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class LinkState:
    """What Profile shows of the link, and what it may do with it."""

    link: UserIdentity | None
    has_password: bool
    password_allowed: bool
    can_unlink: bool
    can_sync: bool


async def link_state(session: AsyncSession, user: User) -> LinkState:
    """The account's link to today's provider, and what may be done with it."""
    link = (await password_login.links_to_provider(session, [user.id])).get(user.id)
    mode = (await password_login.password_login_state(session)).mode
    return LinkState(
        link=link,
        has_password=has_password(user.hashed_password),
        password_allowed=password_login.may_use_password(mode, is_superuser=user.is_superuser),
        can_unlink=link is not None and password_login.password_opens(user, mode),
        can_sync=link is not None and follows_provider(user),
    )


async def _account_of_the_round(session: AsyncSession, user_id: int | None, session_version: int | None) -> User:
    """The account that began the round, read again under the write lock: still active, and in the same session."""
    await begin_writes(session, User)
    statement = select(User).where(User.id == user_id).execution_options(populate_existing=True)
    user = (await session.execute(statement)).scalar_one_or_none()
    if user is None or not user.is_active or user.session_version != session_version:
        raise SignInRefusedError("OIDC_SESSION_CHANGED")
    return user


async def _write_link(session: AsyncSession, user: User, identity: Identity, *, only_one: bool) -> None:
    """Link ``user`` to ``identity`` in the place of its link to that provider, or of every link (``only_one``). Not committed."""
    owner = await linked_user(session, identity)
    if owner is not None and owner.id != user.id:
        raise SignInRefusedError("OIDC_IDENTITY_IN_USE")
    replaced = [UserIdentity.user_id == user.id, not_(and_(UserIdentity.issuer == identity.issuer, UserIdentity.subject == identity.subject))]  # type: ignore[arg-type]
    if not only_one:
        replaced.append(UserIdentity.issuer == identity.issuer)  # type: ignore[arg-type]
    # A statement of its own, before the new row: an account has one link per provider
    await session.execute(delete(UserIdentity).where(*replaced).execution_options(synchronize_session=False))
    if owner is None:
        session.add(UserIdentity(user_id=user.id, issuer=identity.issuer, subject=identity.subject))


async def link(session: AsyncSession, identity: Identity, config: OidcConfig, *, user_id: int | None, session_version: int | None) -> None:
    """Link the account that asked from Profile, its password already checked; commits."""
    require_group(identity, config)
    try:
        user = await _account_of_the_round(session, user_id, session_version)
        await _write_link(session, user, identity, only_one=False)
        await session.commit()
    except BaseException:
        await session.rollback()
        raise
    logger.info("Account linked to the sign-in provider", user_id=user_id)


async def unlink(session: AsyncSession, user: User) -> bool:
    """Take every link of ``user`` away, earlier providers' included; commits. False, and nothing changed, when no password
    would open the account."""
    user_id = user.id  # read now: a rollback expires ``user``
    if not await user_service.refreshed_under_lock(session, user):
        return True  # the account went meanwhile, and its links with it
    if not password_login.password_opens(user, (await password_login.password_login_state(session)).mode):
        await session.rollback()
        return False
    removed = (await session.execute(delete(UserIdentity).where(UserIdentity.user_id == user_id).execution_options(synchronize_session=False))).rowcount  # type: ignore[arg-type]
    await session.commit()
    logger.info("Account unlinked from the sign-in provider", user_id=user_id, links=removed)
    return True


async def synchronize(session: AsyncSession, identity: Identity, config: OidcConfig, *, user_id: int | None, session_version: int | None, now: datetime) -> tuple[User, str | None]:
    """Take the provider's email address for the account that asked, and nothing else; commits. The account, and the address it
    had when it got a new one, else None: its sessions ended then, and the caller gives this browser another."""
    require_group(identity, config)
    try:
        user = await _account_of_the_round(session, user_id, session_version)
        if not follows_provider(user):
            raise SignInRefusedError("OIDC_SESSION_CHANGED")  # it became the owner's account meanwhile
        owner = await linked_user(session, identity)
        if owner is None or owner.id != user.id:
            raise SignInRefusedError("OIDC_OTHER_IDENTITY")
        address, before = usable_address(identity), user.email
        if address is None:
            raise SignInRefusedError("OIDC_EMAIL_MISSING")
        if not identity.email_verified and not user_service.same_email(address, before):
            raise SignInRefusedError("OIDC_EMAIL_UNVERIFIED")
        if identity.email_verified and not await take_address(session, user, identity, now):
            raise SignInRefusedError("OIDC_EMAIL_TAKEN")
        previous = None if user_service.same_email(user.email, before) else before
        await session.commit()
        await session.refresh(user)
    except BaseException:
        await session.rollback()
        raise
    return user, previous


async def link_offered(session: AsyncSession, record: AccountToken, user: User) -> bool:
    """Whether a password-reset link may link the provider instead: an administrator made it, or no password would open the
    account. One asked for alone, for an account with a password, only sets a password."""
    if password_login.configured_issuer() is None:
        return False
    return record.created_by_user_id is not None or not password_login.password_opens(user, (await password_login.password_login_state(session)).mode)


async def link_with_reset_link(session: AsyncSession, identity: Identity, config: OidcConfig, *, token: str | None, now: datetime) -> int:
    """Spend a password-reset link to link its account to ``identity``, in the place of every other link; commits. The account's id.

    It does what a new password does — the sessions end, the other links die — and leaves the password as it is. A refusal
    leaves the link unspent.
    """
    require_group(identity, config)
    try:
        await begin_writes(session, User)
        spent = await user_service.spend_password_reset(session, token or "", now=now)
        if spent is None or not await link_offered(session, *spent):
            raise SignInRefusedError("TOKEN_INVALID")
        user_id = spent[1].id
        await _write_link(session, spent[1], identity, only_one=True)
        await session.commit()
    except BaseException:
        await session.rollback()
        raise
    logger.info("Account linked to the sign-in provider through a reset link, sessions ended", user_id=user_id)
    return user_id
