"""Who comes in from the sign-in provider (plan 06_oidcAccess of release 1.5): the rules after the ticket is checked.

``sign_in`` takes the ``Identity`` ``oidc_client`` believes and answers with the account, or ``SignInRefusedError`` with the code
the login page explains. In order:

1. the required group (``LIBREFOLIO_OIDC_ALLOWED_GROUP``), read at every sign-in;
2. the account already linked to that person: it comes in, if it is active;
3. nobody linked: a new account, under the registration mode, the invitation and the limit of any registration
   (``registration_service``). It needs an email address. When that address is already an account's, nothing is linked:
   an address never proves that two accounts are one person's. Whoever the provider verified the address of is told first,
   it is theirs; anybody else only after the registration rule let them through, so they cannot ask which addresses have
   an account.

On a **closed** instance — blocked by its host, or over its user limit — only a linked and active account comes in: it may be the
only way to the block page, the backup or the choice of who stays. Everybody else reads why, and nothing is written: an
account that waits for its verification stays so, since it would be one more. The address follows the provider again at the
first sign-in after the reopening.

The provider says who somebody is, never what they may do: neither the role nor the status of an account follows it. Its
email address does, for an account without a password that is not the owner's, and only when the provider verified it.

No log line holds an address, a name or an identifier of the provider.
"""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog
from pydantic import validate_email
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import SecretFileError
from backend.app.config.accounts import USERNAME_MAX_LENGTH, USERNAME_MIN_LENGTH, USERNAME_RESERVED_CHARACTER, login_limit_enabled, public_url
from backend.app.config.oidc import ALLOWED_GROUP_VARIABLE, OidcConfig, oidc_config
from backend.app.config.platform import instance_blocked
from backend.app.db.models import User, UserIdentity
from backend.app.db.session import begin_writes
from backend.app.services.accounts import registration_service, user_limit_service, user_service
from backend.app.services.accounts.auth_service import has_password
from backend.app.services.accounts.donation_popup_service import count_login
from backend.app.services.accounts.oidc_client import Identity
from backend.app.services.accounts.oidc_flow import FLOW_COOKIE_PATH
from backend.app.services.accounts.registration_service import ProviderBirth, RegistrationError
from backend.app.services.email import flows, verification
from backend.app.services.email.delivery import EmailError, EmailRateLimitedError
from backend.app.services.platform.attempt_store import StoredWindowLimiter, one_decision
from backend.app.services.platform.client_address import client_rate_key
from backend.app.utils.datetime_utils import utcnow
from backend.app.utils.runtime.rate_window import RateDecision

logger = structlog.get_logger(__name__)

#: Returns that fail their checks, per client address: the figures of the password sign-in's own limit per address.
CALLBACK_BY_ADDRESS = StoredWindowLimiter("oidc.callback", 50, 15 * 60)

#: What the refusals of the registration rule are called for who comes from the provider. Any other is a fault of ours: a
#: username this module made up, for one.
_REFUSALS = {
    "INVITE_REQUIRED": "OIDC_NO_ACCOUNT",
    "REGISTRATION_DISABLED": "OIDC_REGISTRATION_CLOSED",
    "ACCOUNT_EXISTS": "OIDC_EMAIL_TAKEN",
    "INVITE_INVALID": "INVITE_INVALID",
    "EMAIL_VERIFICATION_UNAVAILABLE": "EMAIL_VERIFICATION_UNAVAILABLE",
    "USER_LIMIT_REACHED": "USER_LIMIT_REACHED",
}


class SignInRefusedError(Exception):
    """The provider's person is known and does not come in: ``code`` is what the login page explains."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class PublicProvider:
    """What the login page needs: the name on the button, and the full address it opens."""

    label: str
    start_url: str


def public_provider() -> PublicProvider | None:
    """The configured provider for the public configuration; None without one, or with one that cannot be used (the start
    stops on it). Reads a secret file: off the event loop."""
    try:
        config = oidc_config()
    except (ValueError, SecretFileError):
        return None
    return None if config is None else PublicProvider(label=config.button_label, start_url=f"{public_url()}{FLOW_COOKIE_PATH}/start")


async def warn_open_to_the_provider(session: AsyncSession) -> None:
    """Startup: say in the log that the registration is open, by variable or by setting, to everyone the provider knows.
    Never raises on variables that cannot be used: ``log_configuration_audit`` stops the start on them."""
    try:
        config = await asyncio.to_thread(oidc_config)
    except (ValueError, SecretFileError):
        return
    if config is not None and config.allowed_group is None and (await registration_service.effective_registration_mode(session)).mode == "open":
        logger.warning(f"The registration is open and {ALLOWED_GROUP_VARIABLE} is not set: anyone with an account at the sign-in provider can create one here")


# =============================================================================
# THE LIMIT OF THE RETURNS
# =============================================================================


def reserve_attempt(address: str | None) -> RateDecision | None:
    """Count a return from ``address`` before it is checked; ``give_back_attempt`` when it did not fail its checks.

    None while nothing is counted: ``LIBREFOLIO_LOGIN_LIMIT=off``, or no address of the client is known. Blocks.
    """
    key = client_rate_key(address)
    return None if key is None or not login_limit_enabled() else one_decision(lambda: CALLBACK_BY_ADDRESS.hit(key))


def give_back_attempt(address: str | None, reserved: RateDecision | None) -> None:
    """Forget the attempt ``reserve_attempt`` counted. Blocks."""
    if reserved is not None and reserved.counted_at is not None:
        CALLBACK_BY_ADDRESS.take_back(client_rate_key(address), reserved.counted_at)


# =============================================================================
# THE SIGN-IN
# =============================================================================


async def sign_in(session: AsyncSession, identity: Identity, config: OidcConfig, *, invite_token: str | None, address: str | None, schedule: Callable[..., Any], now: datetime | None = None) -> User:
    """The account ``identity`` comes in with, created if the rules allow it; commits. ``SignInRefusedError`` otherwise.

    ``address`` is the client's, for the limits on emails; ``schedule`` runs a task after the answer.
    """
    moment = now or utcnow()
    require_group(identity, config)
    try:
        closed = await _why_closed(session)
        user = await linked_user(session, identity)
        if closed is not None:
            if user is None or await verification.awaiting_verification(session, user):
                raise SignInRefusedError(closed)
            return await _enter(session, identity, config, moment, schedule, closed=True)
        if user is None:
            user = await _first_sign_in(session, identity, invite_token, moment)
            if not user.is_active:
                await _announce_link(session, user, address, schedule)
        elif not user.is_active:
            await _wake_up(session, user, identity, address, moment)
        return await _enter(session, identity, config, moment, schedule)
    except BaseException:
        # A refusal may come while the write lock is held
        await session.rollback()
        raise


async def _why_closed(session: AsyncSession) -> str | None:
    """The code of a closed instance, None on an open one. The block wins, as at the door (``api/v1/router.py``)."""
    if instance_blocked():
        return "instance_blocked"
    return None if await user_limit_service.over_limit_state(session) is None else "USER_LIMIT_REACHED"


async def refuse_when_closed(session: AsyncSession, identity: Identity, config: OidcConfig) -> None:
    """End a round that would change a link or an address, begun before the instance closed. The group comes first, as always."""
    require_group(identity, config)
    if (closed := await _why_closed(session)) is not None:
        raise SignInRefusedError(closed)


def require_group(identity: Identity, config: OidcConfig) -> None:
    """Refuse whoever is not in the required group, when one is set."""
    if config.allowed_group is not None and config.allowed_group not in identity.groups:
        logger.info("The provider's person is not in the required group", groups_received=len(identity.groups))
        raise SignInRefusedError("OIDC_GROUP_REQUIRED")


def follows_provider(user: User) -> bool:
    """Whether the account's email address is the provider's to change: an account with a password changes its own, and the
    owner's is its host's."""
    return not has_password(user.hashed_password) and not user.is_instance_owner


async def linked_user(session: AsyncSession, identity: Identity) -> User | None:
    """The account linked to this person of this provider."""
    statement = select(User).join(UserIdentity, UserIdentity.user_id == User.id).where(UserIdentity.issuer == identity.issuer, UserIdentity.subject == identity.subject)  # type: ignore[arg-type]
    return (await session.execute(statement)).scalar_one_or_none()


def usable_address(identity: Identity) -> str | None:
    """The provider's email address as a registration would take it, None when there is none or it is not one."""
    if identity.email is None or "<" in identity.email:
        return None
    try:
        return validate_email(identity.email)[1]
    except ValueError:
        logger.warning("The provider's email address is not one a registration accepts")
        return None


async def _first_sign_in(session: AsyncSession, identity: Identity, invite_token: str | None, now: datetime) -> User:
    """A new account for a person nobody is linked to, committed; inactive when it waits for its verification link."""
    address = usable_address(identity)
    if address is None:
        raise SignInRefusedError("OIDC_EMAIL_MISSING")
    # Everything under SQLite's write lock: of two first sign-ins of one person, the second finds the first one's account
    await begin_writes(session, User)
    if (already := await linked_user(session, identity)) is not None:
        return already
    try:
        if identity.email_verified and await user_service.new_email_is_taken(session, address, reserve_owner_address=True):
            raise SignInRefusedError("OIDC_EMAIL_TAKEN")
        admitted = await registration_service.admission(session, invite_token, now)
        return await registration_service.open_account(
            session,
            admitted,
            username=await _free_username(session, identity, address),
            email=address,
            born_with=ProviderBirth(issuer=identity.issuer, subject=identity.subject, email_verified=identity.email_verified),
            invite_token=invite_token,
            now=now,
        )
    except RegistrationError as exc:
        if exc.code not in _REFUSALS:
            raise
        logger.info("Sign-in from the provider refused: no new account", reason=exc.code)
        raise SignInRefusedError(_REFUSALS[exc.code]) from None


async def _free_username(session: AsyncSession, identity: Identity, address: str) -> str:
    """The provider's username, or the address before its ``@``, made to fit the rule of a new one, with a number when it
    is taken or too short."""
    wanted = ""
    for source in (identity.username or "", address.partition("@")[0], "user"):
        wanted = "".join(character for character in source if character.isprintable()).strip().replace(USERNAME_RESERVED_CHARACTER, "_")[:USERNAME_MAX_LENGTH].strip()
        if wanted:
            break
    if len(wanted) >= USERNAME_MIN_LENGTH and not await user_service.username_is_taken(session, wanted):
        return wanted
    for number in itertools.count(2):
        suffix = f"-{number}"
        candidate = wanted[: USERNAME_MAX_LENGTH - len(suffix)] + suffix
        if not await user_service.username_is_taken(session, candidate):
            return candidate
    raise AssertionError("unreachable: the numbers do not end")


async def _announce_link(session: AsyncSession, user: User, address: str | None, schedule: Callable[..., Any]) -> None:
    """The verification email of an account just created, as a registration's; then the refusal that says it waits."""
    verdict = await verification.registration_email_verdict(address)
    if not verdict.allowed:
        logger.info("Verification email held: address limit or instance budget reached", user_id=user.id, by_address=verdict.by_address, by_instance=verdict.by_instance)
        raise SignInRefusedError("EMAIL_RATE_LIMITED")
    schedule(verification.registration_email_work, user.id, engine=session.bind)
    raise SignInRefusedError("EMAIL_NOT_VERIFIED")


async def _wake_up(session: AsyncSession, user: User, identity: Identity, address: str | None, now: datetime) -> None:
    """An inactive account: it comes in only if it waited for its verification and the provider has done it since. A
    deactivated one is refused; one that still waits gets its link again, since it has no password to ask for it."""
    user_id = user.id  # read now: a rollback of what follows expires ``user``
    if not await verification.awaiting_verification(session, user):
        raise SignInRefusedError("ACCOUNT_DISABLED")
    try:
        if identity.email_verified and await take_address(session, user, identity, now):
            await verification.confirm_by_provider(session, user, now=now)
            await session.commit()
            return
        await verification.resend_to_waiting(session, user, address=address, now=now)
    except verification.EmailVerificationNotNeededError:
        return  # its link was clicked meanwhile
    except verification.VerificationAccountDisabledError:
        raise SignInRefusedError("ACCOUNT_DISABLED") from None
    except verification.VerificationUserLimitError:
        raise SignInRefusedError("USER_LIMIT_REACHED") from None
    except EmailRateLimitedError:
        raise SignInRefusedError("EMAIL_RATE_LIMITED") from None
    except (EmailError, ValueError) as exc:
        logger.warning("Verification email: not sent", user_id=user_id, reason=type(exc).__name__, code=getattr(exc, "code", None))
        raise SignInRefusedError("EMAIL_VERIFICATION_UNAVAILABLE") from None
    raise SignInRefusedError("EMAIL_NOT_VERIFIED")


async def take_address(session: AsyncSession, user: User, identity: Identity, now: datetime) -> bool:
    """Give ``user`` the address the provider verified, if it follows the provider; whether it has that address now.

    An address of somebody else is left alone: the account keeps the one it has. Not committed.
    """
    address = usable_address(identity)
    if address is None or not identity.email_verified:
        return False
    if user_service.same_email(address, user.email):
        user.email_verified_at = user.email_verified_at or now
        return True
    if not follows_provider(user):
        return False
    if await user_service.email_refusal(session, user, address) is not None:
        logger.info("The provider's new address is another account's: the old one stays", user_id=user.id)
        return False
    await user_service.move_email(session, user, address, verified_at=now)
    logger.info("Email address updated from the provider", user_id=user.id)
    return True


async def _enter(session: AsyncSession, identity: Identity, config: OidcConfig, now: datetime, schedule: Callable[..., Any], *, closed: bool = False) -> User:
    """Count the sign-in and mark the link as used, on the account and the link as they are under the write lock; commits.
    The address follows the provider, but on a ``closed`` instance, and the mailbox it leaves is told: not the one
    of an account that was waiting for its verification (``_wake_up``), which nobody proved was theirs."""
    await begin_writes(session, User)
    statement = select(User, UserIdentity).join(UserIdentity, UserIdentity.user_id == User.id).where(UserIdentity.issuer == identity.issuer, UserIdentity.subject == identity.subject)  # type: ignore[arg-type]
    found = (await session.execute(statement.execution_options(populate_existing=True))).one_or_none()
    if found is None or not found[0].is_active:
        raise SignInRefusedError("ACCOUNT_DISABLED")
    user, link = found
    previous = user.email
    if not closed:
        await take_address(session, user, identity, now)
    count_login(user)
    link.last_login_at = now
    await session.commit()
    await session.refresh(user)
    if not user_service.same_email(previous, user.email):
        schedule(flows.email_changed_work, user.id, previous, user.email, engine=session.bind, provider=config.button_label)
    logger.info("User signed in from the provider", user_id=user.id)
    return user
