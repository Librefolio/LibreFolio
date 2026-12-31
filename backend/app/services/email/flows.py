"""What LibreFolio sends, and to whom: one function per email that an action of the application sends.

Every email of an account goes out in the account's language: its own (``user_settings.language``), otherwise the
instance's ``default_language``, otherwise English. A language that names none of the four counts as unset. The
functions here only decide content, recipient and language; ``delivery.send_email`` checks the configuration and the
hourly budget, sends, and logs. Every link an email carries comes from ``links.email_link``: only
``LIBREFOLIO_PUBLIC_URL`` (developer decision 45).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from backend.app.config import get_settings
from backend.app.config.oidc import oidc_config
from backend.app.db.models import AccountToken, AccountTokenPurpose, User, UserSettings
from backend.app.db.session import get_async_engine
from backend.app.schemas.settings import SETTINGS_REGISTRY
from backend.app.services.accounts import password_login, token_service, user_service
from backend.app.services.accounts.auth_service import has_password
from backend.app.services.accounts.global_settings_service import get_setting_value
from backend.app.services.accounts.token_service import IssuedToken
from backend.app.services.email import delivery
from backend.app.services.email.delivery import EmailError, EmailRateLimitedError, EmailUnavailableError, send_email
from backend.app.services.email.links import email_link, links_state, require_links
from backend.app.services.email.messages import (
    EmailContent,
    build_email_changed,
    build_email_changed_new_address,
    build_invite,
    build_no_way_in,
    build_password_reset,
    build_provider_email_changed,
    build_provider_linked,
    build_provider_sign_in,
    build_test_message,
    email_language,
    supported_email_language,
)
from backend.app.services.platform.attempt_store import StoredWindowLimiter, one_decision
from backend.app.utils.datetime_utils import ensure_utc, utcnow

logger = structlog.get_logger(__name__)

LinkPurpose = Literal["invite", "password_reset"]

_PURPOSES: dict[str, AccountTokenPurpose] = {"invite": AccountTokenPurpose.INVITE, "password_reset": AccountTokenPurpose.PASSWORD_RESET}

# «Forgot password», per client address: not a limiter of its own. It spends the counter every activation and reset
# email asks for, ``delivery.ADDRESS_BUDGET`` (``LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS`` an hour, 20 by default),
# keyed by workstream H's ``client_rate_key()``: an IPv6 client counts by its /64, which one subscriber usually holds
# whole. The address is H's ``rate_limit_address()``, from ``client_address()``: the header a trusted proxy sets when
# ``LIBREFOLIO_CLIENT_IP_HEADER`` names it, otherwise the connection's, which follows ``X-Forwarded-For`` only from the
# proxies uvicorn trusts (``FORWARDED_ALLOW_IPS``).
#: «Forgot password», per identifier as written (case-insensitive): 3 requests an hour, whether an account matches or not.
FORGOT_BY_IDENTIFIER = StoredWindowLimiter("forgot.identifier", 3, 60 * 60)
#: «Forgot password», per recipient mailbox (``delivery.mailbox_budget_key()``: the aliases of one mailbox count
#: together): 3 emails an hour, whatever account they are for — several accounts may give the same mailbox.
FORGOT_BY_MAILBOX = StoredWindowLimiter("forgot.mailbox", 3, 60 * 60)
#: Per account, counted on its reset links: at most one email every 5 minutes, and 3 an hour; past them, in silence.
RESET_EMAIL_MIN_INTERVAL = timedelta(minutes=5)
RESET_EMAILS_PER_HOUR = 3
#: The emails of an email change (the notice to the old address, the confirmation to the new one, UA2): 3 changes an hour
#: per account, and 3 emails an hour per recipient mailbox (``delivery.mailbox_budget_key()``). Without them, an account
#: could point its email at any address, change it again, and so have the instance write to that address as often as the
#: hourly budget allows. Counted on what went out: a change with at least one email sent, an email sent to that mailbox.
EMAIL_CHANGE_NOTICES_BY_ACCOUNT = StoredWindowLimiter("change-notice.account", 3, 60 * 60)
EMAIL_CHANGE_NOTICES_BY_MAILBOX = StoredWindowLimiter("change-notice.mailbox", 3, 60 * 60)

#: The notices of a link to the sign-in provider: 3 an hour per mailbox, so linking and unlinking fills nobody's.
LINK_NOTICES_BY_MAILBOX = StoredWindowLimiter("link-notice.mailbox", 3, 60 * 60)


class EmailAccountInactiveError(EmailError):
    """A password-reset link of an account that is not active: it would set a password nobody can use yet."""

    def __init__(self) -> None:
        super().__init__("EMAIL_ACCOUNT_INACTIVE")


class EmailLinkInvalidError(EmailError):
    """The token is not a live link of that purpose: ``code`` is its status (``expired``, ``consumed``, ``revoked``, ``unknown``)."""


class EmailRecipientRequiredError(EmailError):
    """An invitation without an address to send it to: none given, and none written in the invitation."""

    def __init__(self) -> None:
        super().__init__("EMAIL_RECIPIENT_REQUIRED")


class EmailRecipientNotAllowedError(EmailError):
    """A password-reset link goes only to the address of its account: another address is refused."""

    def __init__(self) -> None:
        super().__init__("EMAIL_RECIPIENT_NOT_ALLOWED")


@dataclass(frozen=True)
class LinkEmailSent:
    """Where a link went, and in which language."""

    to: str
    language: str


async def account_language(session: AsyncSession, user_id: int) -> str:
    """The language of the emails of an account: its own, else the instance's ``default_language``, else English.

    Reads the language column alone: a settings row that no longer validates (an old theme, say) never stops an email.
    Creates nothing.
    """
    own = (await session.execute(select(UserSettings.language).where(UserSettings.user_id == user_id))).scalar_one_or_none()
    language = supported_email_language(own)
    if language is not None:
        return language
    return await instance_language(session)


async def instance_language(session: AsyncSession) -> str:
    """The instance's ``default_language``, else English: the language of an email to someone without an account."""
    return email_language(await get_setting_value(session, SETTINGS_REGISTRY.global_.DEFAULT_LANGUAGE.key, "en"))


async def send_test_email(session: AsyncSession, user: User, *, instance: str) -> str:
    """Send the test email to ``user``'s own address, in their language; returns that language.

    ``instance`` names the instance in the text. Raises what ``delivery.send_email`` raises.
    """
    language = await account_language(session, user.id)
    content = build_test_message(language=language, username=user.username, instance=instance)
    await send_email(content, to=user.email, user_id=user.id)
    return language


async def require_email() -> delivery.EmailConfigState:
    """The configuration when email can be used now, else ``EmailUnavailableError`` (``INSTANCE_BLOCKED`` while the
    hosting provider blocks the instance); read off the event loop."""
    if delivery.sending_blocked():
        raise EmailUnavailableError("INSTANCE_BLOCKED")
    state = await asyncio.to_thread(delivery.email_config_state)
    if not state.usable:
        raise EmailUnavailableError(state.problem or "EMAIL_NOT_CONFIGURED")
    return state


def link_ttl(record: AccountToken, now: datetime) -> timedelta:
    """How long the link of ``record`` still works at ``now``: never negative."""
    return max(record.expires_at - ensure_utc(now), timedelta(0))


async def send_link_email(
    session: AsyncSession,
    *,
    admin: User,
    purpose: LinkPurpose,
    token: str,
    to: str | None = None,
    language: str | None = None,
    now: datetime | None = None,
) -> LinkEmailSent:
    """Email a link an administrator has just created, built from ``LIBREFOLIO_PUBLIC_URL`` alone.

    An invitation goes to ``to``, else to the address written in it, in ``language`` or the instance's; a
    password-reset link goes only to the address of its account, in the account's language. Raises
    ``EmailUnavailableError``, ``EmailLinksUnavailableError``, ``EmailLinkInvalidError`` (the token is not a live link of
    that purpose), ``EmailRecipientRequiredError``, ``EmailRecipientNotAllowedError``, ``EmailAccountInactiveError`` (a
    reset link of an inactive account), and what ``send_email`` raises.
    """
    await require_email()
    links = require_links()
    moment = now or utcnow()
    inspection = await token_service.inspect_token(session, token, _PURPOSES[purpose], now=moment)
    if inspection.status != token_service.TokenStatus.VALID or inspection.record is None:
        raise EmailLinkInvalidError(inspection.status.value)
    record = inspection.record
    link = email_link(_PURPOSES[purpose], token)
    if purpose == "invite":
        recipient = to or record.email
        if not recipient:
            raise EmailRecipientRequiredError()
        lang = supported_email_language(language) or await instance_language(session)
        content = build_invite(language=lang, link=link, ttl=link_ttl(record, moment), instance=links.instance, inviter=admin.username, grants_admin=record.grants_admin)
        user_id = None
    else:
        if to is not None:
            raise EmailRecipientNotAllowedError()
        user = await user_service.get_user_by_id(session, record.user_id) if record.user_id is not None else None
        if user is None:
            raise EmailLinkInvalidError(token_service.TokenStatus.UNKNOWN.value)
        if not user.is_active:
            raise EmailAccountInactiveError()
        recipient = user.email
        lang = await account_language(session, user.id)
        content = build_password_reset(language=lang, link=link, ttl=link_ttl(record, moment), instance=links.instance)
        user_id = user.id
    await send_email(content, to=recipient, user_id=user_id)
    logger.info("Link emailed by an administrator", admin_id=admin.id, purpose=purpose, token_id=record.id, user_id=user_id, language=lang)
    return LinkEmailSent(to=recipient, language=lang)


async def admit_forgotten_password(address: str | None, identifier: str) -> None:
    """Whether a «forgot password» request may go on, before anything about the accounts is read.

    Raises ``EmailUnavailableError`` or ``EmailLinksUnavailableError`` (the configuration, the same for everyone) and
    ``EmailRateLimitedError``: too many requests from this address (the counter shared with the activation emails) or for
    this identifier, or the hourly budget of the instance spent; ``retry_after`` is the longest wait of the counters that
    refuse. None of them depends on whether an account matches.
    """
    state = await require_email()
    require_links()
    # The instance's budget and the address's counter are only peeked here: the address's unit is spent by
    # ``forgotten_password_work`` when a reset email really goes, so a request for an unknown account costs it nothing, and
    # the answer cannot depend on whether an account matches. The identifier's counter is hit (a refused hit is not
    # recorded). Without an address (a unix socket), the address counter does not apply: one shared count would let a
    # single client block the feature for everyone; the limits per identifier and per account, and the hourly budget,
    # still do.
    identifier_key = identifier.strip().casefold()

    def wait() -> float | None:
        budget = delivery.budget_status(state.max_per_hour)
        by_address = delivery.address_budget_peek(address)
        if not by_address.allowed:
            # The wait is the longest of the counters that stop the request (a peek: this request does not count there)
            return delivery.longest_wait(by_address, FORGOT_BY_IDENTIFIER.peek(identifier_key), budget)
        by_identifier = FORGOT_BY_IDENTIFIER.hit(identifier_key)
        if not by_identifier.allowed:
            return delivery.longest_wait(by_identifier, budget)
        return None if budget.allowed else budget.retry_after

    retry_after = await asyncio.to_thread(one_decision, wait)
    if retry_after is not None:
        raise EmailRateLimitedError(retry_after)


async def _recent_resets(session: AsyncSession, user_id: int, now: datetime) -> list[datetime]:
    """When the reset links of the account created in the last hour were created, whoever created them. The mark a restore
    leaves for its owner is not one: the email of that restore tells them to use «forgot password» at once."""
    statement = select(AccountToken.created_at).where(
        AccountToken.purpose == AccountTokenPurpose.PASSWORD_RESET,
        AccountToken.user_id == user_id,
        AccountToken.created_at > now - timedelta(hours=1),
        token_service.ever_lived(),
    )
    return list((await session.execute(statement)).scalars().all())


async def _reset_emails_allowed(session: AsyncSession, user_id: int, now: datetime) -> bool:
    """At most one reset link every ``RESET_EMAIL_MIN_INTERVAL`` and ``RESET_EMAILS_PER_HOUR`` an hour, per account."""
    created = await _recent_resets(session, user_id, now)
    return len(created) < RESET_EMAILS_PER_HOUR and all(value <= now - RESET_EMAIL_MIN_INTERVAL for value in created)


async def _admin_link_live(session: AsyncSession, user_id: int, now: datetime) -> bool:
    """Whether an administrator gave the account a reset link that still works: a request must not cancel it."""
    statement = select(AccountToken.id).where(
        AccountToken.purpose == AccountTokenPurpose.PASSWORD_RESET,
        AccountToken.user_id == user_id,
        AccountToken.created_by_user_id.is_not(None),  # type: ignore[union-attr]
        AccountToken.consumed_at.is_(None),  # type: ignore[union-attr]
        AccountToken.revoked_at.is_(None),  # type: ignore[union-attr]
        AccountToken.expires_at > now,
    )
    return (await session.execute(statement.limit(1))).first() is not None


async def _held_back(session: AsyncSession, user_id: int, moment: datetime) -> str | None:
    """Why no reset email goes to the account now, as the line to log, or None: it had a reset link moments ago (the per-account limits), or an administrator's reset link is still live."""
    if not await _reset_emails_allowed(session, user_id, moment):
        return "Forgotten password: the account had a reset link moments ago, nothing sent"
    if await _admin_link_live(session, user_id, moment):
        return "Forgotten password: an administrator's reset link is still live, nothing sent"
    return None


def _reset_race_lost(created: list[datetime], moment: datetime) -> bool:
    """Whether the reset links of the account, the new one included, are past its per-account limits: another request won."""
    return len(created) > RESET_EMAILS_PER_HOUR or sum(value > moment - RESET_EMAIL_MIN_INTERVAL for value in created) > 1


async def _may_send_now(user: User, max_per_hour: int) -> bool:
    """Whether the instance's hourly budget and the mailbox's own limit let one more «forgot password» email go; the mailbox's
    unit is spent."""
    if not (await asyncio.to_thread(delivery.budget_status, max_per_hour)).allowed:
        logger.warning("Forgotten password: the hourly limit of the instance is reached, nothing sent", user_id=user.id)
        return False
    if not (await asyncio.to_thread(FORGOT_BY_MAILBOX.hit, delivery.mailbox_budget_key(user.email))).allowed:
        logger.info("Forgotten password: the mailbox had reset emails moments ago, nothing sent", user_id=user.id)
        return False
    return True


async def _send_the_way_in(session: AsyncSession, user: User, address: str | None) -> None:
    """The «forgot password» email of an account that cannot use a password: that it signs in with today's provider, when it is
    linked to it, or whom to ask, when it has no password and no link. An account with a password that is closed to it, and no
    link, gets nothing. It makes no link and revokes none."""
    config = await asyncio.to_thread(oidc_config)
    linked = config is not None and user.id in await password_login.links_to_provider(session, [user.id])
    if not linked and has_password(user.hashed_password):
        logger.info("Forgotten password: the account cannot use a password here, nothing sent", user_id=user.id)
        return
    state = await require_email()
    links = require_links()
    if not await _may_send_now(user, state.max_per_hour):
        return
    if not (await asyncio.to_thread(delivery.address_budget_hit, address)).allowed:
        logger.info("Forgotten password: the client address had its emails moments ago, nothing sent", user_id=user.id)
        return
    language = await account_language(session, user.id)
    if linked:
        content = build_provider_sign_in(language=language, provider=config.button_label, link=f"{links.base}/", instance=links.instance)
        done = "Forgotten password: the account cannot use a password here, told to use the sign-in provider"
    else:
        content = build_no_way_in(language=language, instance=links.instance)
        done = "Forgotten password: the account has no way in, told to ask an administrator"
    await send_email(content, to=user.email, user_id=user.id)
    logger.info(done, user_id=user.id, language=language)


async def mark_link_sent(session: AsyncSession, token_id: int, moment: datetime) -> None:
    """Write ``sent_at`` on a link of the owner of a managed instance once its email went; commits. Never raises: the link did
    go, and saying otherwise would have the host revoke a link the owner has just received."""
    try:
        await token_service.mark_sent(session, token_id, now=moment)
        await session.commit()
    except Exception as exc:  # noqa: BLE001 — see the docstring; the lost mark is logged
        logger.error("The instance owner's link was emailed, but its sent_at could not be written", token_id=token_id, exc_info=exc)
        await session.rollback()


async def _email_the_reset_link(session: AsyncSession, user: User, issued: IssuedToken, instance: str, moment: datetime) -> str:
    """Email a link just committed to the address of ``user``, in the language this gives back. Raises when the email does not
    go, the link revoked. Once it went, the link of a managed instance's recorded owner is marked as emailed
    (``mark_link_sent``)."""
    # Read now: after a rollback the rows are expired, and an async session cannot reload them inside the handler.
    user_id, token_id = user.id, issued.record.id
    of_the_owner = user.is_instance_owner and get_settings().LIBREFOLIO_PROFILE == "managed"
    try:
        language = await account_language(session, user_id)
        content = build_password_reset(language=language, link=email_link(AccountTokenPurpose.PASSWORD_RESET, issued.token), ttl=link_ttl(issued.record, moment), instance=instance)
        await send_email(content, to=user.email, user_id=user_id)
    except Exception:
        # Whatever stopped it, the link reached nobody: it must not stay live.
        await session.rollback()
        await token_service.revoke_tokens(session, token_id=token_id)
        await session.commit()
        raise
    if of_the_owner:
        await mark_link_sent(session, token_id, moment)
    return language


async def forgotten_password_work(identifier: str, *, engine: AsyncEngine | None = None, now: datetime | None = None, address: str | None = None) -> None:
    """The work of a «forgot password» request, after its answer: a reset link by email to the account, if there is one.

    Runs in the background with a session of its own. It looks the account up as the login does; an unknown or
    inactive account, one past its limits or holding an administrator's live reset link, a mailbox past its
    limit, a configuration changed meanwhile or a refused email end it in silence, logged without the identifier. The
    link is created only once the email can go out (configuration, links and hourly budget checked again), and revoked
    when the email does not go out after all. ``address`` is the client's: once every check has admitted the email, just
    before the commit, the work spends a unit of that address's counter (``delivery.ADDRESS_BUDGET``); if the counter
    filled meanwhile, nothing is sent and nothing is kept. Only an email that goes is counted, and the answer to the
    request never depends on it. An account that cannot use a password (it has none, or ``password_login`` closes it) gets no
    link but its way in instead (``_send_the_way_in``). Never raises.

    The email goes to the address the account has when the link is made, read again under SQLite's write lock: whoever
    changes the address after that ends the link too. The recorded owner of a managed instance, once they used it, proved
    that they read that mailbox (``user_service.emailed_on_request``).
    """
    try:
        async with AsyncSession(engine or get_async_engine(), expire_on_commit=False) as session:
            user = await user_service.get_user_by_username_or_email(session, identifier.strip())
            if user is None or not user.is_active:
                logger.info("Forgotten password: no active account matches, nothing sent")
                return
            # Read now: a rollback expires ``user``, and an async session cannot reload it inside a log call.
            user_id = user.id
            if not password_login.password_opens(user, (await password_login.password_login_state(session)).mode):
                await _send_the_way_in(session, user, address)
                return
            moment = now or utcnow()
            held_back = await _held_back(session, user_id, moment)
            if held_back is not None:
                logger.info(held_back, user_id=user_id)
                return
            # Checked again now, since the answer went out: nothing is created when the email cannot go.
            state = await require_email()
            links = require_links()
            if not await _may_send_now(user, state.max_per_hour):
                return
            issued = await user_service.create_password_reset(session, user, now=moment)
            # The link's first write took the lock: the address and the owner's mark of now, not of the first reading
            await session.refresh(user)
            # Counted again inside the write transaction, the new link included: of two requests that passed the first
            # count together, the second sees the first one's link here and stops (SQLite writes one at a time).
            created = await _recent_resets(session, user_id, moment)
            if _reset_race_lost(created, moment):
                await session.rollback()
                logger.info("Forgotten password: another request won the race, nothing sent", user_id=user_id)
                return
            if not (await asyncio.to_thread(delivery.address_budget_hit, address)).allowed:
                await session.rollback()
                logger.info("Forgotten password: the client address had its emails moments ago, nothing sent", user_id=user_id)
                return
            await session.commit()
            # Read now, as ``user_id``: a mark that cannot be written ends in a rollback.
            token_id = issued.record.id
            language = await _email_the_reset_link(session, user, issued, links.instance, moment)
            logger.info("Forgotten password: reset link emailed", user_id=user_id, token_id=token_id, language=language)
    except (EmailError, ValueError) as exc:
        logger.warning("Forgotten password: no email sent", reason=type(exc).__name__, code=getattr(exc, "code", None))
    except Exception as exc:  # noqa: BLE001 — a background task has nobody to raise to: log and end
        # No traceback: a database error would print its SQL parameters, the identifier among them.
        logger.error("Forgotten password: the request failed", error=type(exc).__name__)


#: The name of the instance in an email that carries no link, when ``LIBREFOLIO_PUBLIC_URL`` gives none: never the host of a
#: request, which its sender writes (night decision of 15/10, to be reviewed).
INSTANCE_FALLBACK = "LibreFolio"


async def email_changed_work(user_id: int, old_address: str, new_address: str, *, engine: AsyncEngine | None = None, by_host: bool = False, provider: str | None = None) -> None:
    """The two emails of a completed change of address, after the answer, with a session of its own (UA2).

    The change is complete when this runs: at once for a change made in Profile, at the click on the link for the
    owner of a managed instance (``by_host``). Two short emails go out in the account's language, the old address first:

    - to the address the account had: the notice that it changed (``build_email_changed``), with nothing of the new
      address (N62);
    - to the address it has now: the confirmation that it is the account's address now
      (``build_email_changed_new_address``), with nothing of the old one.

    When the address followed the sign-in provider (``provider``, its name), only the address the account had is told
    (``build_provider_email_changed``): whoever changed it did so there.

    None carries a link, so ``LIBREFOLIO_PUBLIC_URL`` is not needed: the instance is named by it when set, else
    «LibreFolio». Nothing goes when the addresses are the same (``user_service.same_email()``, the one rule of decision
    P18: A–Z in any case), email is off (an ``info`` line, not a warning: the self-hosted default), the account is gone,
    email cannot be used now, or the account had 3 changes with emails in the hour (``EMAIL_CHANGE_NOTICES_BY_ACCOUNT``,
    one unit per change that sent at least one email). Each recipient mailbox has its own 3 an hour
    (``EMAIL_CHANGE_NOTICES_BY_MAILBOX``, one unit per email sent there): a mailbox past it gets nothing, the other still
    does. Each email is sent and logged on its own, so the failure of one never stops the other, and neither undoes the
    change; a refusal or a failure is logged without either address. Never raises.
    """
    if user_service.same_email(old_address, new_address):
        return
    try:
        # Email off is the default of a self-hosted instance, not a fault: no warning for it.
        if not (await asyncio.to_thread(delivery.email_config_state)).configured:
            logger.info("Email change notice: email is off, nothing sent", user_id=user_id)
            return
        async with AsyncSession(engine or get_async_engine(), expire_on_commit=False) as session:
            user = await user_service.get_user_by_id(session, user_id)
            if user is None:
                logger.info("Email change notice: the account no longer exists, nothing sent", user_id=user_id)
                return
            await require_email()
            if not (await asyncio.to_thread(EMAIL_CHANGE_NOTICES_BY_ACCOUNT.peek, user_id)).allowed:
                logger.info("Email change notice: past its limits, nothing sent", user_id=user_id)
                return
            language = await account_language(session, user_id)
        links = links_state()
        instance = links.instance if links.ready else INSTANCE_FALLBACK
        emails: list[tuple[Literal["previous", "new"], str, EmailContent]]
        if provider is not None:
            emails = [("previous", old_address, build_provider_email_changed(language=language, provider=provider, instance=instance))]
        else:
            emails = [
                ("previous", old_address, build_email_changed(language=language, instance=instance, by_host=by_host)),
                ("new", new_address, build_email_changed_new_address(language=language, instance=instance, by_host=by_host)),
            ]
        sent = [await _send_change_email(user_id, side, address, content) for side, address, content in emails]
        if any(sent):
            await asyncio.to_thread(EMAIL_CHANGE_NOTICES_BY_ACCOUNT.hit, user_id)
    except (EmailError, ValueError) as exc:
        logger.warning("Email change notice: not sent", user_id=user_id, reason=type(exc).__name__, code=getattr(exc, "code", None))
    except Exception as exc:  # noqa: BLE001 — a background task has nobody to raise to: log and end
        # No traceback: a database error would print its SQL parameters.
        logger.error("Email change notice: the request failed", user_id=user_id, error=type(exc).__name__)


#: The log lines of the two emails of a change, by recipient: never the address itself.
_CHANGE_LOG: dict[str, dict[str, str]] = {
    "previous": {"sent": "Email change notice sent to the previous address", "held": "Email change notice: the previous mailbox is past its limit, not sent there"},
    "new": {"sent": "Email change notice sent to the new address", "held": "Email change notice: the new mailbox is past its limit, not sent there"},
}


async def _send_change_email(user_id: int, side: Literal["previous", "new"], address: str, content: EmailContent) -> bool:
    """One email of a completed change, to ``address`` (``side`` names it in the log, never the address): whether it went.

    The mailbox's own limit is checked first; a refusal of email is logged and swallowed, so the other email still goes.
    """
    mailbox = delivery.mailbox_budget_key(address)
    if not (await asyncio.to_thread(EMAIL_CHANGE_NOTICES_BY_MAILBOX.peek, mailbox)).allowed:
        logger.info(_CHANGE_LOG[side]["held"], user_id=user_id)
        return False
    try:
        await send_email(content, to=address, user_id=user_id)
    except (EmailError, ValueError) as exc:
        logger.warning("Email change notice: not sent", user_id=user_id, recipient=side, reason=type(exc).__name__, code=getattr(exc, "code", None))
        return False
    await asyncio.to_thread(EMAIL_CHANGE_NOTICES_BY_MAILBOX.hit, mailbox)
    logger.info(_CHANGE_LOG[side]["sent"], user_id=user_id, language=content.language)
    return True


async def provider_linked_work(user_id: int, provider: str, *, engine: AsyncEngine | None = None) -> None:
    """The notice of a link to the sign-in provider ``provider``, after the answer, with a session of its own: to the
    account's address, whoever made the link and from wherever. The link stands whatever happens here. Never raises."""
    try:
        # Email off is the default of a self-hosted instance, not a fault: no warning for it.
        if not (await asyncio.to_thread(delivery.email_config_state)).configured:
            logger.info("Link notice: email is off, nothing sent", user_id=user_id)
            return
        async with AsyncSession(engine or get_async_engine(), expire_on_commit=False) as session:
            user = await user_service.get_user_by_id(session, user_id)
            if user is None:
                logger.info("Link notice: the account no longer exists, nothing sent", user_id=user_id)
                return
            await require_email()
            language = await account_language(session, user_id)
        if not (await asyncio.to_thread(LINK_NOTICES_BY_MAILBOX.hit, delivery.mailbox_budget_key(user.email))).allowed:
            logger.info("Link notice: the mailbox is past its limit, nothing sent", user_id=user_id)
            return
        links = links_state()
        await send_email(build_provider_linked(language=language, provider=provider, instance=links.instance if links.ready else INSTANCE_FALLBACK), to=user.email, user_id=user_id)
        logger.info("Link notice sent", user_id=user_id, language=language)
    except (EmailError, ValueError) as exc:
        logger.warning("Link notice: not sent", user_id=user_id, reason=type(exc).__name__, code=getattr(exc, "code", None))
    except Exception as exc:  # noqa: BLE001 — a background task has nobody to raise to: log and end
        # No traceback: a database error would print its SQL parameters.
        logger.error("Link notice: the request failed", user_id=user_id, error=type(exc).__name__)
