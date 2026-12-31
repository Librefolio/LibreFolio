"""The owner of a managed instance, and the change of its address from the host (release 1.3, workstream A, lot A5-1b part 2).

On a managed instance (``LIBREFOLIO_PROFILE=managed``) the hoster names the paying administrator in
``LIBREFOLIO_ADMIN_EMAIL``; that account is the *owner*, recorded in ``users.is_instance_owner`` (migration 005, at most
one row) because the variable's address cannot identify it once the variable has changed. The owner cannot change its
own address from the app (409 ``ACCOUNT_PROTECTED``): the real change starts from the host.

The flow. The hoster updates the variable and restarts the instance. At that start the step ``owner-sync`` (after
``restore-commit``: a restore's commit revokes every live one-time link, so a link issued earlier would arrive dead)
(``startup_owner_sync``) compares the variable with the recorded owner, managed only:

(a) the initial administrator still waits for its setup (``pending_admin``): nothing here; ``bootstrap_admin_service``
    follows the variable as it always did, and the owner flag is already on that account;
(b) no owner recorded: the account holding the variable's address is recorded as the owner (self-healing; it also covers
    an instance created before the flag existed) only if it is an ACTIVE ADMINISTRATOR; otherwise an error is logged
    (no address, no name) and nobody is recorded. Nothing else;
(c) the owner holds the variable's address (A–Z case aside): nothing; links left from an earlier value are revoked;
(d) the address differs: another account holds the variable's address, or is a username that would shadow it → ``blocked``
    (an error line, no change; ``owner_change_status`` shows it); a live ``email_change`` link of the owner already
    carries it → ``waiting`` (nothing is resent at every restart: the plaintext is not kept); otherwise the owner's older
    links are revoked and a new one is issued — 7 days, carrying the new address — and goes by email to the NEW address.
    When that email does not go — email off or unusable, no usable ``LIBREFOLIO_PUBLIC_URL``, the hourly budget spent, the
    SMTP server refusing — the startup log says why, never the link: the operator repairs the email and runs
    ``./dev.py user owner-link``, which sends a new one (``resend_owner_link``). The delivery runs in the background: an SMTP
    server slow to answer does not hold the start.

Until the click nothing changes — address, flag, sessions —, and the protection stays on the owner. The click
(``POST /email/email-change/confirm``, ``confirm_email_change``) needs no session; in one transaction it moves the owner to
the link's address, verified, ends its sessions and revokes its other change and reset links. The protection then follows
the new address as well as the flag. The notice to the old address is the route's, after the commit.

Why one module, not ``bootstrap_admin_service``: that file is the initial administrator's lifecycle (a waiting account);
this one is the active owner's, and the two meet only in ``pending_admin``. ``account_protection`` is told the owner's id by
the sync (``user_service.note_recorded_owner``): see its docstring for what that rule decides.

No log line holds a token, a link or an address: whoever reads the logs of a hosted instance could otherwise take the
owner's account over (CLD-6). A link reaches the owner by email only, and ``account_tokens.sent_at`` says when it did.
"""

import asyncio
import secrets
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Literal, NamedTuple, Optional

import structlog
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from backend.app.config import SecretFileError, get_settings
from backend.app.config.accounts import AdminBootstrapConfig, AdminBootstrapConfigError, admin_bootstrap_config, owner_admin_email
from backend.app.db.models import AccountToken, AccountTokenPurpose, User, UserIdentity
from backend.app.db.session import begin_writes, get_async_engine
from backend.app.services.accounts import auth_service, token_service, user_service
from backend.app.services.accounts.bootstrap_admin_service import pending_admin
from backend.app.services.email.delivery import EmailDeliveryError, EmailError, EmailRateLimitedError, EmailUnavailableError, budget_status, send_email
from backend.app.services.email.flows import INSTANCE_FALLBACK, account_language, mark_link_sent, require_email
from backend.app.services.email.links import EmailLinksUnavailableError, email_link, links_state, require_links
from backend.app.services.email.messages import EmailContent, EmailRecipientError, build_email_change_confirmation, build_instance_restored, build_password_reset_after_restore
from backend.app.services.email.smtp import SmtpErrorCode
from backend.app.utils.datetime_utils import ensure_utc, utcnow
from backend.app.utils.runtime.errors import code_site

logger = structlog.get_logger(__name__)

CHANGE = AccountTokenPurpose.EMAIL_CHANGE
RESET = AccountTokenPurpose.PASSWORD_RESET


class OwnerSyncAction(StrEnum):
    """What the startup did about the owner's address."""

    OFF = "off"
    PENDING_ADMIN = "pending_admin"
    NO_OWNER = "no_owner"
    HEALED = "healed"
    UNCHANGED = "unchanged"
    BLOCKED = "blocked"
    WAITING = "waiting"
    ISSUED = "issued"
    FAILED = "failed"


@dataclass(frozen=True)
class OwnerSyncResult:
    """The outcome of ``run_owner_sync``. ``token_id``, ``link_token`` and ``new_address`` (the delivery's) exist only after ISSUED; the last two never reach a log."""

    action: OwnerSyncAction
    user_id: Optional[int] = None
    expires_at: Optional[datetime] = None
    token_id: Optional[int] = None
    link_token: Optional[str] = field(default=None, repr=False)
    new_address: Optional[str] = field(default=None, repr=False)


def _variable() -> Optional[str]:
    """``LIBREFOLIO_ADMIN_EMAIL`` when this instance is managed and the variable is usable; None otherwise."""
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        return None
    return owner_admin_email()


async def recorded_owner(session: AsyncSession) -> Optional[User]:
    """The account recorded as the instance owner, read fresh; None when nobody is."""
    statement = select(User).where(User.is_instance_owner == True).execution_options(populate_existing=True)  # type: ignore[arg-type]  # noqa: E712 — SQL `= 1`, the term of the partial index
    return (await session.execute(statement)).scalars().first()


async def _address_taken(session: AsyncSession, address: str, owner_id: int) -> bool:
    """Whether an account other than the owner holds ``address``, or has it as its username (A-21a, rule 2)."""
    holder = await user_service.get_user_by_email(session, address)
    if holder is not None and holder.id != owner_id:
        return True
    return await user_service.address_is_a_username(session, address, other_than=owner_id)


async def _live_links(session: AsyncSession, owner_id: int, now: datetime) -> list[AccountToken]:
    """The owner's ``email_change`` links neither spent nor revoked nor expired."""
    statement = (
        select(AccountToken)
        .where(
            AccountToken.user_id == owner_id,
            AccountToken.purpose == CHANGE,
            AccountToken.consumed_at.is_(None),  # type: ignore[union-attr]
            AccountToken.revoked_at.is_(None),  # type: ignore[union-attr]
            AccountToken.expires_at > now,
        )
        .execution_options(populate_existing=True)
    )
    return list((await session.execute(statement)).scalars().all())


def _carrying(links: list[AccountToken], address: str) -> Optional[AccountToken]:
    return next((link for link in links if link.email is not None and user_service.same_email(link.email, address)), None)


def _log_blocked(owner_id: int) -> None:
    """The one error line of a change that cannot go on because another account holds the variable's address: no address, no name."""
    logger.error(
        "LIBREFOLIO_ADMIN_EMAIL belongs to another account: the instance owner keeps its address and its protection, no confirmation link is sent. Free the address or change the variable",
        owner_id=owner_id,
    )


async def _heal(session: AsyncSession, variable: str) -> OwnerSyncResult:
    """No owner recorded: the ACTIVE ADMINISTRATOR with the variable's address becomes it; nobody else does.

    An ordinary account that put a free address equal to the variable in its profile, or a self-hosted backup restored on a
    managed instance, must not become the permanent owner: the account is recorded only when it is an administrator and
    active. The owner the bootstrap creates is flagged by the bootstrap itself, not here.
    """
    holder = await user_service.get_user_by_email(session, variable)
    if holder is None:
        user_service.note_recorded_owner(None)
        return OwnerSyncResult(OwnerSyncAction.NO_OWNER)
    if not (holder.is_superuser and holder.is_active):
        logger.error("The account with LIBREFOLIO_ADMIN_EMAIL is not an active administrator: the owner is not recorded", account_id=holder.id)
        user_service.note_recorded_owner(None)
        return OwnerSyncResult(OwnerSyncAction.NO_OWNER)
    holder_id = holder.id
    holder.is_instance_owner = True
    session.add(holder)
    try:
        await session.commit()
    except IntegrityError:
        # Another worker of the same start recorded another account first: the index allows one owner.
        await session.rollback()
        other = await recorded_owner(session)
        other_id = other.id if other is not None else None
        user_service.note_recorded_owner(other_id)
        return OwnerSyncResult(OwnerSyncAction.UNCHANGED, user_id=other_id)
    user_service.note_recorded_owner(holder_id)
    logger.info("Instance owner recorded: the account with the address of LIBREFOLIO_ADMIN_EMAIL", user_id=holder_id)
    return OwnerSyncResult(OwnerSyncAction.HEALED, user_id=holder_id)


async def _drop_stale_links(session: AsyncSession, owner_id: int, now: datetime) -> None:
    """The owner holds the variable's address: a live link from an earlier value of the variable is revoked (written only when there is one)."""
    if await _live_links(session, owner_id, now):
        await token_service.revoke_tokens(session, user_id=owner_id, purpose=CHANGE, now=now)
        await session.commit()
        logger.info("Links of an earlier LIBREFOLIO_ADMIN_EMAIL revoked: the owner holds the current address", user_id=owner_id)


async def _issue_link(session: AsyncSession, owner_id: int, variable: str, now: datetime) -> OwnerSyncResult:
    """Issue the link for ``variable`` under SQLite's write lock, so that two workers of one start issue one."""
    # The reads before this end here; the first write takes the lock, and what follows sees what another worker committed.
    await session.commit()
    users = User.__table__  # type: ignore[attr-defined]
    await session.execute(users.update().where(users.c.id == owner_id).values(updated_at=users.c.updated_at))
    links = await _live_links(session, owner_id, now)
    waiting = _carrying(links, variable)
    if waiting is not None:
        # Read before the rollback: it expires the row, and an async session cannot reload it
        expires_at = waiting.expires_at
        await session.rollback()
        return OwnerSyncResult(OwnerSyncAction.WAITING, user_id=owner_id, expires_at=expires_at)
    if await _address_taken(session, variable, owner_id):
        await session.rollback()
        _log_blocked(owner_id)
        return OwnerSyncResult(OwnerSyncAction.BLOCKED, user_id=owner_id)
    await token_service.revoke_tokens(session, user_id=owner_id, purpose=CHANGE, now=now)
    issued = await token_service.issue_token(session, CHANGE, user_id=owner_id, email=variable, now=now)
    token_id, expires_at = issued.record.id, issued.record.expires_at
    await session.commit()
    logger.info("Confirmation link for the instance owner's new address issued", user_id=owner_id, expires_at=expires_at.isoformat())
    return OwnerSyncResult(OwnerSyncAction.ISSUED, user_id=owner_id, expires_at=expires_at, token_id=token_id, link_token=issued.token, new_address=variable)


async def run_owner_sync(session: AsyncSession, *, now: Optional[datetime] = None) -> OwnerSyncResult:
    """Apply the module docstring's branches (a) to (d); commits what it writes. Nothing outside a managed instance."""
    variable = _variable()
    if variable is None:
        return OwnerSyncResult(OwnerSyncAction.OFF)
    moment = now or utcnow()
    if await pending_admin(session) is not None:
        return OwnerSyncResult(OwnerSyncAction.PENDING_ADMIN)
    owner = await recorded_owner(session)
    if owner is None:
        return await _heal(session, variable)
    owner_id, owner_email = owner.id, owner.email
    user_service.note_recorded_owner(owner_id)
    if user_service.same_email(owner_email, variable):
        await _drop_stale_links(session, owner_id, moment)
        return OwnerSyncResult(OwnerSyncAction.UNCHANGED, user_id=owner_id)
    if await _address_taken(session, variable, owner_id):
        _log_blocked(owner_id)
        return OwnerSyncResult(OwnerSyncAction.BLOCKED, user_id=owner_id)
    waiting = _carrying(await _live_links(session, owner_id, moment), variable)
    if waiting is not None:
        return OwnerSyncResult(OwnerSyncAction.WAITING, user_id=owner_id, expires_at=waiting.expires_at)
    return await _issue_link(session, owner_id, variable, moment)


async def owner_change_status(session: AsyncSession) -> Literal["pending", "blocked"] | None:
    """Where the change of the owner's address stands, for the security checks and the hosting panel. Reads only.

    ``"pending"``: managed, an owner recorded, its address is not the variable's and the change is not completed, whether or
    not a live link exists. ``"blocked"``: the same, and another account holds the variable's address (the sync does not
    move). ``None`` otherwise: another profile, no usable variable, no owner recorded, the same address, or the initial
    administrator still waiting for its setup. It never returns or logs an address.
    """
    variable = _variable()
    if variable is None or await pending_admin(session) is not None:
        return None
    owner = await recorded_owner(session)
    if owner is None or user_service.same_email(owner.email, variable):
        return None
    return "blocked" if await _address_taken(session, variable, owner.id) else "pending"


class OwnerLinkReason(StrEnum):
    """Why an owner's link was not sent: the codes of ``./dev.py user owner-link``, read by the hosting panel (contract CLD-6)."""

    NOT_MANAGED = "not_managed"
    NO_OWNER = "no_owner"
    NO_PENDING_LINK = "no_pending_link"
    INSTANCE_BLOCKED = "instance_blocked"
    EMAIL_OFF = "email_off"
    NO_PUBLIC_URL = "no_public_url"
    RATE_LIMITED = "rate_limited"
    SMTP_REFUSED = "smtp_refused"
    RECIPIENT_REFUSED = "recipient_refused"
    INTERNAL_ERROR = "internal_error"


def _failure_reason(exc: Exception) -> OwnerLinkReason:
    """The reason of an email that did not go; ``INTERNAL_ERROR`` for anything the email services do not raise."""
    if isinstance(exc, EmailLinksUnavailableError):
        return OwnerLinkReason.NO_PUBLIC_URL
    if isinstance(exc, EmailUnavailableError):
        return OwnerLinkReason.INSTANCE_BLOCKED if exc.code == "INSTANCE_BLOCKED" else OwnerLinkReason.EMAIL_OFF
    if isinstance(exc, EmailRateLimitedError):
        return OwnerLinkReason.RATE_LIMITED
    if isinstance(exc, EmailRecipientError) or (isinstance(exc, EmailDeliveryError) and exc.code == SmtpErrorCode.RECIPIENT_REFUSED.value):
        return OwnerLinkReason.RECIPIENT_REFUSED
    if isinstance(exc, EmailDeliveryError):
        return OwnerLinkReason.SMTP_REFUSED
    return OwnerLinkReason.INTERNAL_ERROR


def _why_not_sent(exc: Exception) -> dict[str, object]:
    """The fields of the log that say why an email did not go. An unexpected error is told by its type and its place in the
    code: its text may hold anything, the address or the link included."""
    reason = _failure_reason(exc)
    place = {"error_type": type(exc).__name__, **code_site(exc)} if reason == OwnerLinkReason.INTERNAL_ERROR else {}
    return {"reason": reason.value, "code": getattr(exc, "code", None), **place}


def _log_not_sent(user_id: int, token_id: Optional[int], exc: Exception) -> None:
    """The one warning of an owner's link that did not go: the reason and the way out, never the link."""
    logger.warning("The instance owner's link was not sent: repair the email and run `user owner-link`", user_id=user_id, token_id=token_id, **_why_not_sent(exc))


async def _change_content(session: AsyncSession, owner: User, token: str, ttl: timedelta) -> EmailContent:
    """The email with the confirmation link of the owner's new address."""
    return build_email_change_confirmation(
        language=await account_language(session, owner.id),
        username=owner.username,
        link=email_link(CHANGE, token),
        ttl=ttl,
        instance=require_links().instance,
    )


async def _reset_content(session: AsyncSession, user_id: int, token: str, ttl: timedelta) -> EmailContent:
    """The email with the password link of an owner whose instance was restored."""
    return build_password_reset_after_restore(
        language=await account_language(session, user_id),
        link=email_link(RESET, token),
        ttl=ttl,
        instance=require_links().instance,
    )


async def deliver_owner_change_link(result: OwnerSyncResult, *, engine: Optional[AsyncEngine] = None, now: Optional[datetime] = None) -> None:
    """Hand over a new link by email to the new address, and write its ``sent_at``. Never raises.

    When the email does not go, one warning names the reason and the command that sends a new link; the link itself is in
    no log and is lost. It opens a session of its own: the startup runs it in the background, once the server is up.
    """
    if result.action != OwnerSyncAction.ISSUED or result.link_token is None or result.user_id is None or result.new_address is None:
        return
    moment = now or utcnow()
    user_id = result.user_id
    try:
        await require_email()
        async with AsyncSession(engine or get_async_engine(), expire_on_commit=False) as session:
            owner = await user_service.get_user_by_id(session, user_id)
            if owner is None:
                raise LookupError("the owner is gone")
            ttl = max(ensure_utc(result.expires_at) - ensure_utc(moment), timedelta(0)) if result.expires_at else timedelta(0)
            content = await _change_content(session, owner, result.link_token, ttl)
        # No session while the SMTP server answers
        await send_email(content, to=result.new_address, user_id=user_id)
        if result.token_id is not None:
            async with AsyncSession(engine or get_async_engine(), expire_on_commit=False) as session:
                await mark_link_sent(session, result.token_id, moment)
    except Exception as exc:  # noqa: BLE001 — isolation boundary of a background task: said in the log
        _log_not_sent(user_id, result.token_id, exc)
        return
    logger.info("Confirmation link for the instance owner's new address emailed", user_id=user_id, token_id=result.token_id)


#: The deliveries still running: a reference to each task, so none is garbage-collected before it ends.
_DELIVERIES: set[asyncio.Task] = set()


#: What this process's last run of the startup step found, for the synchronous configuration checks (they read no database):
#: see ``startup_change_state``. A worker runs its own step, so each knows its own start.
_startup_state: Optional[Literal["pending", "blocked"]] = None


def startup_change_state() -> Literal["pending", "blocked"] | None:
    """Where the change of the owner's address stood when this process started, for the security checks: ``"pending"`` while it
    waits for the owner's click (a link issued, or one still live), ``"blocked"`` when another account holds the new address,
    ``None`` otherwise — and ``None`` again once the owner has confirmed. Memory only: no database, never an address."""
    return _startup_state


def _remember(result: OwnerSyncResult) -> OwnerSyncResult:
    """Keep what the step found for ``startup_change_state``: only ISSUED/WAITING wait for the click, only BLOCKED is stuck."""
    global _startup_state  # noqa: PLW0603 — one state per process, set by the startup step and cleared by the confirmation
    if result.action in (OwnerSyncAction.ISSUED, OwnerSyncAction.WAITING):
        _startup_state = "pending"
    elif result.action == OwnerSyncAction.BLOCKED:
        _startup_state = "blocked"
    else:
        _startup_state = None
    return result


async def startup_owner_sync(engine: Optional[AsyncEngine] = None) -> OwnerSyncResult:
    """The startup step ``owner-sync``: the owner's address compared with the variable, a new link delivered in the background."""
    if _variable() is None:
        return _remember(OwnerSyncResult(OwnerSyncAction.OFF))
    engine = engine or get_async_engine()
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            result = await run_owner_sync(session)
    except OperationalError as exc:
        # Another worker of the same start holds SQLite's write lock and applies the same change.
        if "locked" not in str(exc):
            logger.error("Instance owner sync failed: the start goes on", error_type=type(exc).__name__)
            return _remember(OwnerSyncResult(OwnerSyncAction.FAILED))
        return _remember(OwnerSyncResult(OwnerSyncAction.WAITING))
    except Exception as exc:  # noqa: BLE001 — a fault here must not keep a hosted instance from starting; it is reported
        logger.error("Instance owner sync failed: the start goes on", exc_info=exc)
        return _remember(OwnerSyncResult(OwnerSyncAction.FAILED))
    _remember(result)
    if result.action == OwnerSyncAction.ISSUED and result.link_token is not None:
        # An SMTP server slow to answer must not hold the start: the link goes out once the server runs.
        task = asyncio.create_task(deliver_owner_change_link(result, engine=engine))
        _DELIVERIES.add(task)
        task.add_done_callback(_DELIVERIES.discard)
    return result


class OwnerEmailChangeLinkInvalidError(EmailError):
    """The link is not a live change link of the owner as things are now: ``code`` is the token's status (``revoked`` when the conditions no longer hold)."""


@dataclass(frozen=True)
class ConfirmedEmailChange:
    """What the click changed: the owner as it is now, and the address it had."""

    user: User
    old_email: str


async def _refusal(session: AsyncSession, user: Optional[User], address: Optional[str]) -> Optional[str]:
    """Why the change cannot go on, as a stable word for the log; None when it can."""
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        return "not_managed"
    if user is None or not user.is_instance_owner:
        return "not_owner"
    if address is None:
        return "no_address"
    variable = owner_admin_email()
    if variable is None or not user_service.same_email(address, variable):
        return "variable_changed"
    if await _address_taken(session, address, user.id):
        return "address_taken"
    return None


async def confirm_email_change(session: AsyncSession, token: str, *, now: Optional[datetime] = None) -> ConfirmedEmailChange:
    """Spend a change link: the owner moves to the link's address, verified, its sessions end; commits.

    Raises ``OwnerEmailChangeLinkInvalidError`` with the token's status when it is not a live ``email_change`` link, and
    with ``revoked`` — the link revoked, nothing changed — when it no longer matches the instance: not managed, the account
    is not the recorded owner, the link carries no address, the host changed the variable again, or another account took
    the address meanwhile. The owner's other change links and its password-reset links (a mailbox that is no longer its
    own) are revoked with the change.
    """
    moment = now or utcnow()
    # The write comes first: it takes SQLite's write lock, and of two clicks racing for the same link only one spends it.
    record = await token_service.consume_token(session, token, CHANGE, now=moment)
    if record is None:
        await session.rollback()
        inspection = await token_service.inspect_token(session, token, CHANGE, now=moment)
        status = inspection.status if inspection.status != token_service.TokenStatus.VALID else token_service.TokenStatus.CONSUMED
        raise OwnerEmailChangeLinkInvalidError(status.value)
    token_id, address, user_id = record.id, record.email, record.user_id
    user = await user_service.get_user_by_id(session, user_id) if user_id is not None else None
    reason = await _refusal(session, user, address)
    if reason is None and user is not None and address is not None:
        old_email = user.email
        try:
            # A savepoint: should the unique index on lower(email) catch an account that took the address after the check,
            # only the change is undone, and the link is revoked below in this same transaction
            async with session.begin_nested():
                user.email = address
                user.email_verified_at = moment
                user.updated_at = moment
                record.consumed_by_user_id = user.id
                session.add(user)
                session.add(record)
                await user_service.end_sessions(session, user)
                await token_service.revoke_tokens(session, user_id=user.id, purpose=CHANGE, now=moment)
                await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.PASSWORD_RESET, now=moment)
                await session.flush()
        except IntegrityError:
            reason = "address_taken"
        else:
            await session.commit()
            await session.refresh(user)
            logger.info("Instance owner's email changed through its confirmation link, sessions ended", user_id=user.id, token_id=token_id)
            global _startup_state  # noqa: PLW0603 — nothing waits for the owner's click any more
            _startup_state = None
            return ConfirmedEmailChange(user=user, old_email=old_email)
    # Not applied: the link was spent for nothing, so it is revoked, in this same transaction (the spending is undone in the
    # same statement, and committed once): there is no moment at which it is neither spent nor revoked
    await session.execute(update(AccountToken).where(AccountToken.id == token_id).values(consumed_at=None, consumed_by_user_id=None, revoked_at=moment).execution_options(synchronize_session=False))
    await session.commit()
    logger.info("Owner email change link refused and revoked", token_id=token_id, reason=reason)
    raise OwnerEmailChangeLinkInvalidError(token_service.TokenStatus.REVOKED.value)


# =============================================================================
# A5-2: a restore on a managed instance gives the instance to the owner the administrator chose
# =============================================================================


class OwnerResetOutcome(StrEnum):
    """How the owner gets in: with a link to choose a password, emailed (``SENT``) or issued and not emailed
    (``LINK_ONLY``), or with the password the account had (``PASSWORD_KEPT``). The restore's saved state keeps these names."""

    SENT = "sent"
    LINK_ONLY = "link_only"
    PASSWORD_KEPT = "password_kept"


@dataclass(frozen=True)
class OwnerResetResult:
    """The outcome of ``assign_owner_and_send_reset`` and its sisters. It holds nothing secret and its ``repr`` shows no
    address or name: the link is in the email only; when the email could not go (``link_only``), ``resend_owner_link`` sends
    a new one. ``expires_at`` is the link's."""

    outcome: OwnerResetOutcome
    user_id: int
    username: str = field(repr=False)
    email: str = field(repr=False)
    expires_at: Optional[datetime] = None


class OwnerAssignmentError(Exception):
    """A precondition of the assignment is missing; nothing was written. ``code``: ``NOT_MANAGED``, ``OWNER_EMAIL_NOT_SET``, ``USER_NOT_FOUND`` or ``EMAIL_TAKEN``."""

    def __init__(self, code: Literal["NOT_MANAGED", "OWNER_EMAIL_NOT_SET", "USER_NOT_FOUND", "EMAIL_TAKEN"]) -> None:
        super().__init__(code)
        self.code = code


class AccountNames(NamedTuple):
    """What the choice of the owner's account reads of an account: an ORM row and a plain SQLite one give the same."""

    id: int
    username: str
    email: str


@dataclass(frozen=True)
class OwnerSeat:
    """Who can take the owner's place now. ``account``: the one to give it to, ``None`` when there is nobody;
    ``address_is_a_username``: the owner's address is the username of another account (A-21a), which has to free it."""

    account: Optional[AccountNames]
    address_is_a_username: bool


def owner_seat(accounts: Iterable[AccountNames], chosen_id: Optional[int], owner_email: str) -> OwnerSeat:
    """The one rule of who becomes the owner after a restore whose assignment was refused: the account the restore chose,
    while it exists; once it is gone, the account that holds the owner's address; else nobody. The account a backup marks as
    its owner is not one: no rule takes a colleague's address and password away."""
    rows = list(accounts)
    account = next((row for row in rows if row.id == chosen_id), None) or next((row for row in rows if user_service.same_email(row.email, owner_email)), None)
    named = any(user_service.same_email(row.username, owner_email) for row in rows if account is None or row.id != account.id)
    return OwnerSeat(account, named)


@dataclass(frozen=True)
class NewOwner:
    """The account to create for the owner; its ``repr`` shows neither name nor address."""

    username: str = field(repr=False)
    email: str = field(repr=False)


def wanted_owner() -> Optional[AdminBootstrapConfig]:
    """The owner a managed instance is configured for, address and username; ``None`` elsewhere, and while the variables do
    not name one. Never raises: a value that cannot be used stops the server at its start already (F02)."""
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        return None
    try:
        return admin_bootstrap_config()
    except (AdminBootstrapConfigError, SecretFileError):
        return None


def new_owner(accounts: Iterable[AccountNames], chosen_id: Optional[int], owner_email: str, wanted_username: str) -> Optional[NewOwner]:
    """The one rule of when an account is created for the owner, and which: only when ``owner_seat`` finds nobody and the
    address is free, as a username too. The offer (``backup pending``) and the transaction both ask it."""
    rows = list(accounts)
    seat = owner_seat(rows, chosen_id, owner_email)
    if seat.account is not None or seat.address_is_a_username:
        return None
    taken = {user_service.email_fold(row.username) for row in rows}
    username = next(name for name in user_service.username_candidates(wanted_username) if user_service.email_fold(name) not in taken)
    return NewOwner(username, owner_email)


async def _assign_account(session: AsyncSession, user: User, owner_email: str, moment: datetime) -> None:
    """Make ``user`` the owner: every other account loses the mark first (the unique index allows one), then ``user`` gets the
    owner's address, administrator and active, the mark, and a verified address."""
    users = User.__table__  # type: ignore[attr-defined]
    await session.execute(users.update().where(users.c.is_instance_owner == 1, users.c.id != user.id).values(is_instance_owner=False))
    user.email = owner_email
    user.is_superuser = True
    user.is_active = True
    user.is_instance_owner = True
    user.email_verified_at = moment
    user.updated_at = moment
    session.add(user)
    await session.flush()


async def _neutralise_tokens(session: AsyncSession, user_id: int, moment: datetime) -> None:
    """Whoever prepared a backup also wrote its tokens: the account's ``password_reset`` and ``email_change`` rows are DELETED
    (their history is unreliable: a row dated in the future would hold «forgot password» back for ever, an opened one would
    vouch for the owner's address in ``owner_email_confirmed``), its live tokens of every other purpose are revoked."""
    await session.execute(delete(AccountToken).where(AccountToken.user_id == user_id, AccountToken.purpose.in_((RESET, CHANGE))).execution_options(synchronize_session=False))  # type: ignore[attr-defined]
    for purpose in AccountTokenPurpose:
        if purpose not in (RESET, CHANGE):
            await token_service.revoke_tokens(session, user_id=user_id, purpose=purpose, now=moment)


async def _deliver_reset_link(session: AsyncSession, user_id: int, owner_email: str, token: str, token_id: int, expires_at: datetime, moment: datetime) -> bool:
    """Email the reset link to the owner's address and write its ``sent_at``; when it cannot go — in any way — one warning
    names the reason and the command that sends a new link, and the answer is False. Never raises. The link is in no log."""
    try:
        await require_email()
        content = await _reset_content(session, user_id, token, max(ensure_utc(expires_at) - ensure_utc(moment), timedelta(0)))
        await send_email(content, to=owner_email, user_id=user_id)
    except Exception as exc:  # noqa: BLE001 — after the commit nothing may raise: said in the log
        _log_not_sent(user_id, token_id, exc)
        return False
    await mark_link_sent(session, token_id, moment)
    logger.info("Owner reset link emailed", user_id=user_id, token_id=token_id)
    return True


async def _give_account(session: AsyncSession, user: User, owner_email: str, moment: datetime) -> None:
    """Make ``user`` the owner and close every way in but its password: its links to a provider, its sessions, its tokens."""
    await _assign_account(session, user, owner_email, moment)
    # A link to a provider opens the account as a password does, and the preparer may have linked it to themselves
    await session.execute(delete(UserIdentity).where(UserIdentity.user_id == user.id).execution_options(synchronize_session=False))  # type: ignore[arg-type]
    await user_service.end_sessions(session, user)
    await _neutralise_tokens(session, user.id, moment)


async def _hand_over(session: AsyncSession, user: User, owner_email: str, moment: datetime, event: str) -> OwnerResetResult:
    """The whole treatment of the account that becomes the owner's, in the caller's transaction under SQLite's write lock;
    then the commit, the log line ``event``, and the email."""
    user_id, username = user.id, user.username
    # The preparer of the backup knows the password it carries: unusable until the owner chooses its own with the link
    user.hashed_password = await asyncio.to_thread(auth_service.unusable_password_hash)
    await _give_account(session, user, owner_email, moment)
    issued = await user_service.create_password_reset(session, user, now=moment, email=owner_email)
    token, token_id, expires_at = issued.token, issued.record.id, issued.record.expires_at
    await session.commit()
    user_service.note_recorded_owner(user_id)
    logger.info(event, user_id=user_id, token_id=token_id)
    outcome = OwnerResetOutcome.SENT if await _deliver_reset_link(session, user_id, owner_email, token, token_id, expires_at, moment) else OwnerResetOutcome.LINK_ONLY
    return OwnerResetResult(outcome, user_id, username, owner_email, expires_at=expires_at)


async def _account_to_give(session: AsyncSession, user_id: int) -> tuple[User, str]:
    """The account ``user_id``, read under SQLite's write lock, and the owner's address it will get: the preconditions of a
    restore's assignment. ``OwnerAssignmentError`` with nothing written. It starts with a ``commit`` of the caller's session."""
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        raise OwnerAssignmentError("NOT_MANAGED")
    owner_email = owner_admin_email()
    if owner_email is None:
        raise OwnerAssignmentError("OWNER_EMAIL_NOT_SET")
    # The reads before this end here; the first write takes the lock, and what follows sees what another call committed.
    await session.commit()
    users = User.__table__  # type: ignore[attr-defined]
    locked = await session.execute(users.update().where(users.c.id == user_id).values(updated_at=users.c.updated_at))
    if locked.rowcount == 0:
        named = await user_service.address_is_a_username(session, owner_email)
        await session.rollback()
        raise OwnerAssignmentError("EMAIL_TAKEN" if named else "USER_NOT_FOUND")
    user = (await session.execute(select(User).where(User.id == user_id).execution_options(populate_existing=True))).scalar_one()
    if await _address_taken(session, owner_email, user_id):
        await session.rollback()
        raise OwnerAssignmentError("EMAIL_TAKEN")
    return user, owner_email


#: The log line of an account given to the owner with a link to choose its password.
_ASSIGNED_WITH_LINK = "Instance owner assigned after a restore, reset link issued"


async def assign_owner_and_send_reset(session: AsyncSession, user_id: int, *, now: Optional[datetime] = None) -> OwnerResetResult:
    """Give a managed instance restored from a backup to the account the owner chose (A5-2); commits once, then sends.

    Called by the restore (B), ONCE, at the first start after the database swap, with the id of the chosen account in the
    restored database. NOTHING in that database is trusted — a backup may come from anywhere, and whoever prepared it wrote
    its tokens too — so every call gives the full treatment, in one transaction under SQLite's write lock: the preconditions;
    the owner mark of every other account cleared, then the chosen account gets the owner's address, administrator, active,
    the mark; its password made unusable, its links to a sign-in provider deleted and its sessions ended; its
    ``password_reset`` and ``email_change`` rows deleted and its live tokens of every other purpose revoked (``_neutralise_tokens``); one new
    reset link, marked with the owner's address. Then the link is emailed to that address; if the email cannot go the outcome is ``link_only``: the log says why, and
    ``resend_owner_link`` sends a new link once the email works. The link is never in the log nor in the result. The protection follows (``note_recorded_owner``).

    A second call repeats the treatment: the previous link dies and a new one is sent (one more email, no harm). At-most-once
    is the caller's, kept in the restore's own state, never in the database.

    The caller must know three things. (1) The first statement is a ``commit`` of the caller's session, which commits any
    work the session had pending: pass a session with nothing else in it. (2) The caller must repeat on the server the check
    of the choice the owner made in the restore's dialog — if an account already has the owner's address, the only valid
    choice is that account; this function answers ``EMAIL_TAKEN`` for any other — and must FAIL CLOSED: a restore on a
    managed instance whose call did not happen, or raised ``OwnerAssignmentError``, is not complete, and must not serve the
    restored accounts. (3) The password hash is never read.

    Raises ``OwnerAssignmentError`` before writing anything: ``NOT_MANAGED``, ``OWNER_EMAIL_NOT_SET``, ``USER_NOT_FOUND``,
    ``EMAIL_TAKEN`` (another account has the address, or has it as its username; the username also when ``user_id`` is gone:
    whoever then takes its place needs it free).
    """
    moment = now or utcnow()
    user, owner_email = await _account_to_give(session, user_id)
    return await _hand_over(session, user, owner_email, moment, _ASSIGNED_WITH_LINK)


async def _tell_the_owner(session: AsyncSession, user_id: int, owner_email: str) -> None:
    """Tell the owner's mailbox that a backup was restored and that the account keeps its password: whoever reads it, and did
    not ask for it, chooses another. Never raises: when it cannot go, one warning says why. It holds no link, so it needs no
    public address."""
    try:
        await require_email()
        language, links = await account_language(session, user_id), links_state()
        await send_email(build_instance_restored(language=language, instance=links.instance if links.ready else INSTANCE_FALLBACK), to=owner_email, user_id=user_id)
    except Exception as exc:  # noqa: BLE001 — after the commit nothing may raise: said in the log
        logger.warning("The notice of the restore was not sent to the instance owner", user_id=user_id, **_why_not_sent(exc))
        return
    logger.info("Notice of the restore emailed to the instance owner", user_id=user_id)


async def assign_owner_keeping_password(session: AsyncSession, user_id: int, *, now: Optional[datetime] = None) -> OwnerResetResult:
    """``assign_owner_and_send_reset`` for an account whose password the owner proved when they confirmed the restore: that
    password goes on opening it. Commits once, then sends.

    Only the first start after such a restore calls it (``owner.assign_restored_owner``); whether the password was proved,
    and is still the one proved, is the caller's to know. Everything else is the same treatment, for the same reasons, and so
    are the refusals and what the caller must know: the owner's address and its protection, the links to a provider, the
    sessions, the tokens. No link is issued. In its place one row says that nobody has shown yet that they read the owner's
    mailbox (``token_service.write_unproved_address``), so ``owner_email_confirmed`` answers ``False``; and a notice goes
    there. The account is given whatever becomes of the notice.

    An account without a password has nothing to keep: it gets the link. A second call repeats the treatment, the notice
    included.
    """
    moment = now or utcnow()
    user, owner_email = await _account_to_give(session, user_id)
    if not auth_service.has_password(user.hashed_password):
        return await _hand_over(session, user, owner_email, moment, _ASSIGNED_WITH_LINK)
    username = user.username
    await _give_account(session, user, owner_email, moment)
    await token_service.write_unproved_address(session, user_id=user_id, email=owner_email, now=moment)
    await session.commit()
    user_service.note_recorded_owner(user_id)
    logger.info("Instance owner assigned after a restore, password kept", user_id=user_id)
    await _tell_the_owner(session, user_id, owner_email)
    return OwnerResetResult(OwnerResetOutcome.PASSWORD_KEPT, user_id, username, owner_email)


async def create_owner_and_send_reset(session: AsyncSession, chosen_id: Optional[int], *, now: Optional[datetime] = None) -> OwnerResetResult:
    """Create the owner's account on a restored managed instance where nobody can be taken for it: an administrator with the
    address of ``LIBREFOLIO_ADMIN_EMAIL``, the only owner, and the link that sets its password. Commits once, then sends.

    Only a person's command calls it (``backup pending --recover new_owner``), never a start or a route: whoever reads that
    mailbox becomes administrator. ``chosen_id`` is the account the restore chose. ``session`` must be fresh: the
    transaction starts here with a write, so what it reads is what another call committed, and two at once give one account.
    The other accounts are not touched, but for the owner's mark a backup may have put on one. ``LIBREFOLIO_MAX_USERS`` does
    not stop it: without an owner nobody could make room.

    The account is born with a password nobody knows, never without one (``NO_PASSWORD``): «Forgot password?» then sends it
    a link, instead of the advice to ask an administrator. It gets the whole treatment (``_hand_over``).

    Raises ``OwnerAssignmentError`` with nothing written: ``NOT_MANAGED``, ``OWNER_EMAIL_NOT_SET``, or ``EMAIL_TAKEN`` when
    an account can be taken after all, or the address is somebody's (``new_owner``).
    """
    moment = now or utcnow()
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        raise OwnerAssignmentError("NOT_MANAGED")
    wanted = wanted_owner()
    if wanted is None:
        raise OwnerAssignmentError("OWNER_EMAIL_NOT_SET")
    await begin_writes(session, User)
    rows = (await session.execute(select(User.id, User.username, User.email))).all()  # type: ignore[call-overload]
    place = new_owner([AccountNames(row.id, row.username, row.email) for row in rows], chosen_id, wanted.email, wanted.username)
    if place is None:
        await session.rollback()
        raise OwnerAssignmentError("EMAIL_TAKEN")
    user, refusal = await user_service.create_user(session, place.username, place.email, secrets.token_urlsafe(32), is_superuser=True, commit=False)
    if user is None:
        await session.rollback()
        raise RuntimeError(f"The rule and the creation of the account disagree: {getattr(refusal, 'code', None)}")
    return await _hand_over(session, user, wanted.email, moment, "Account created for the instance owner after a restore, reset link issued")


# =============================================================================
# OD-C6: the owner's link sent again on request, and its state for the hosting panel
# =============================================================================

#: How long a link sent again lives, whatever its purpose: the host asks for it, and the owner may read it days later.
RESEND_TTL = timedelta(days=7)


@dataclass(frozen=True)
class OwnerLinkStatus:
    """The link the owner is expected to open: ``sent`` is whether its email went, ``expired`` whether it no longer works."""

    purpose: Literal["email_change", "reset"]
    sent: bool
    expires_at: datetime
    expired: bool


@dataclass(frozen=True)
class OwnerLinkResend:
    """The outcome of ``resend_owner_link``. ``reason`` says why nothing was sent; ``revoked`` whether the link of before no
    longer works. It never holds the link."""

    sent: bool
    reason: Optional[OwnerLinkReason] = None
    revoked: bool = False


async def _host_links(session: AsyncSession, owner_id: int, address: str, *purposes: AccountTokenPurpose) -> list[AccountToken]:
    """The links of ``purposes`` the host's flows issued to the owner for ``address``, the last first, whatever became of
    them. A change the account asked for from its profile has a creator, an ordinary «forgot password» has no address:
    neither is one."""
    statement = (
        select(AccountToken)
        .where(AccountToken.user_id == owner_id, AccountToken.purpose.in_(purposes), AccountToken.created_by_user_id.is_(None))  # type: ignore[attr-defined, union-attr]
        .order_by(AccountToken.id.desc())  # type: ignore[union-attr]
        .execution_options(populate_existing=True)
    )
    return [link for link in (await session.execute(statement)).scalars() if link.email is not None and user_service.same_email(link.email, address)]


async def _pending_link(session: AsyncSession, owner: User) -> Optional[AccountToken]:
    """The link the owner is expected to open; None when there is none.

    A change of address that is not done comes first (its confirmation revokes the reset links): its last link counts even
    when it was refused, since the change still waits. Then the password link of a restore, unless used or withdrawn.
    """
    variable = _variable()
    if variable is not None and await owner_change_status(session) == "pending":
        changes = await _host_links(session, owner.id, variable, CHANGE)
        if changes:
            return changes[0]
    resets = await _host_links(session, owner.id, owner.email, RESET)
    return resets[0] if resets and resets[0].consumed_at is None and resets[0].revoked_at is None else None


async def owner_link_status(session: AsyncSession, *, now: Optional[datetime] = None) -> Optional[OwnerLinkStatus]:
    """The state of the owner's link for the hosting panel; None exactly when ``resend_owner_link`` has no link to send
    (``not_managed``, ``no_owner``, ``no_pending_link``). Reads only; never an address nor the link."""
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        return None
    owner = await recorded_owner(session)
    link = await _pending_link(session, owner) if owner is not None else None
    if link is None:
        return None
    return OwnerLinkStatus(
        purpose="email_change" if link.purpose == CHANGE else "reset",
        sent=link.sent_at is not None,
        expires_at=link.expires_at,
        expired=link.revoked_at is not None or link.consumed_at is not None or link.expires_at <= ensure_utc(now or utcnow()),
    )


async def _requested_link_confirms(session: AsyncSession, owner: User) -> bool:
    """Whether the last writing of the owner's address is the use of a link «forgot password» emailed to them
    (``user_service.emailed_on_request``): the two dates are the same instant, written together by
    ``user_service.spend_password_reset``."""
    statement = select(AccountToken).where(AccountToken.user_id == owner.id, AccountToken.consumed_at.is_not(None), AccountToken.revoked_at.is_(None)).execution_options(populate_existing=True)  # type: ignore[union-attr]
    return any(user_service.emailed_on_request(link) and link.consumed_at == owner.email_verified_at for link in (await session.execute(statement)).scalars())


async def owner_email_confirmed(session: AsyncSession) -> Optional[bool]:
    """Whether the owner proved that they read the mailbox of ``LIBREFOLIO_ADMIN_EMAIL``, for the hosting panel.

    ``True``: a link this instance emailed to the owner for that address was opened (the confirmation of a change, the
    password link of a restore, or one of «forgot password»), and nobody wrote the account's address after. ``False``: the
    address is asked for, or is the owner's already, and no such link was opened. ``None``: nothing can be said — not
    managed, no usable variable, the initial administrator still waiting, no owner recorded, no link of the host ever
    issued (a restore that kept the owner's password leaves a row in its place, never opened: ``False``), or one opened
    without the mark of its email (``sent_at``), which the host may have handed over itself. In doubt ``None``, never ``True``.

    ``email_verified_at`` is the clock of the last writing: the click writes it with the same instant as the link's
    ``consumed_at``, so «not before» is the test, and an address the operator writes has none.

    A link of «forgot password» can only make the answer ``True``: not used, or used without that mark, it changes nothing,
    for its row is then the same as that of a link printed on the command line. It holds no address: every writing of an
    account's address ends its live password links, so one that could be used went to the address of that moment, and it
    speaks of the address of now only while its use is the last writing. The two instants are then equal, whatever the
    clock did since. A link an administrator made never counts. Reads only; never an address.

    The rows of a database just restored prove nothing until the restore ends: the caller asks for it only then.
    """
    variable = _variable()
    if variable is None or await pending_admin(session) is not None:
        return None
    owner = await recorded_owner(session)
    if owner is None:
        return None
    if not user_service.same_email(owner.email, variable):
        return False
    links = await _host_links(session, owner.id, variable, CHANGE, RESET)
    opened = [link for link in links if link.consumed_at is not None and link.revoked_at is None]
    written_at = owner.email_verified_at
    if written_at is not None and any(link.sent_at is not None and link.consumed_at >= written_at for link in opened):
        return True
    if await _requested_link_confirms(session, owner):
        return True
    if any(link.sent_at is None for link in opened):
        return None
    return False if links else None


async def _cannot_send() -> Optional[OwnerLinkReason]:
    """Why an email with a link could not go now, as far as it can be known without sending it; None when it can."""
    try:
        state = await require_email()
        require_links()
    except EmailError as exc:
        return _failure_reason(exc)
    return None if (await asyncio.to_thread(budget_status, state.max_per_hour)).allowed else OwnerLinkReason.RATE_LIMITED


async def resend_owner_link(session: AsyncSession, *, now: Optional[datetime] = None) -> OwnerLinkResend:
    """Send the owner a new link in place of the pending one, waiting for the outcome: ``./dev.py user owner-link``.

    What can be known without sending is checked first: a check that fails leaves the old link as it is. Then, in one
    transaction under SQLite's write lock, the pending link is read again, the live links of its purpose are revoked and a
    new one is issued, ``RESEND_TTL`` long; the email is composed before the commit and sent after it. A refusal at that
    point means that neither link reaches the owner (``revoked``): the command can be run again.

    Commits. An unexpected error raises: before the commit nothing has changed; after it the new link waits, unsent.
    """
    moment = ensure_utc(now or utcnow())
    if get_settings().LIBREFOLIO_PROFILE != "managed":
        return OwnerLinkResend(False, OwnerLinkReason.NOT_MANAGED)
    owner = await recorded_owner(session)
    if owner is None:
        return OwnerLinkResend(False, OwnerLinkReason.NO_OWNER)
    if await _pending_link(session, owner) is None:
        return OwnerLinkResend(False, OwnerLinkReason.NO_PENDING_LINK)
    refusal = await _cannot_send()
    if refusal is not None:
        return OwnerLinkResend(False, refusal)

    # The reads before this end here; the first write takes the lock, and what follows sees what another process committed.
    await session.commit()
    await begin_writes(session, User)
    owner = await recorded_owner(session)
    pending = await _pending_link(session, owner) if owner is not None else None
    if owner is None or pending is None:
        await session.rollback()
        return OwnerLinkResend(False, OwnerLinkReason.NO_PENDING_LINK)
    owner_id, purpose, address = owner.id, AccountTokenPurpose(pending.purpose), pending.email
    await token_service.revoke_tokens(session, user_id=owner_id, purpose=purpose, now=moment)
    issued = await token_service.issue_token(session, purpose, user_id=owner_id, email=address, ttl=RESEND_TTL, now=moment)
    token_id = issued.record.id
    if purpose == CHANGE:
        content = await _change_content(session, owner, issued.token, RESEND_TTL)
    else:
        content = await _reset_content(session, owner_id, issued.token, RESEND_TTL)
    await session.commit()
    try:
        await send_email(content, to=address, user_id=owner_id)
    except (EmailError, EmailRecipientError) as exc:
        _log_not_sent(owner_id, token_id, exc)
        return OwnerLinkResend(False, _failure_reason(exc), revoked=True)
    await mark_link_sent(session, token_id, moment)
    logger.info("The instance owner's link was sent again", user_id=owner_id, token_id=token_id, purpose=purpose.value)
    return OwnerLinkResend(True, revoked=True)
