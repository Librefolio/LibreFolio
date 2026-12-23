"""OD-C6 (CLD-6 of the hosting cloud): the owner's link is in no log, is sent again on request, and its state is readable.

``instance_owner`` issues two links for the owner of a managed instance: the confirmation of an address the host changed
(``email_change``) and the choice of a password after a restore (``password_reset``, the one link marked with an address).
The contract pinned here (plan 06_oidcAccess of 1.5, §8.1):

- NO LOG — no log line and no ``repr`` holds a token, whether the email goes or not, at the start, at a restore, at a resend;
  the words of an SMTP server that quotes the link back are masked too.
- ``sent_at`` — written on the token's row by whoever emails it, only after the email went.
- ``resend_owner_link(session)`` — checks first (managed, an owner, a link pending, not blocked, email usable, a public
  address, hourly budget): a check that fails leaves the old link as it was (``revoked`` false). Then the old link is
  revoked and a new one, 7 days, is emailed waiting for the outcome: a refusal now means both are lost (``revoked`` true).
- ``owner_link_status(session)`` — purpose, sent, expiry, expired; None exactly when the resend answers ``no_pending_link``.
- Only the restore's reset link counts: an ordinary «forgot password» of the owner is nobody's to send again.

How. A private SQLite file under ``tmp_path``; the profile and the variables set with ``monkeypatch``; ``send_email`` played
by an outbox. No server, no lane database, no SMTP. ``test_user_cli_owner_link.py`` covers the command on top of it.
"""

import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from structlog.testing import capture_logs

from backend.app.db.models import AccountToken, AccountTokenPurpose, User
from backend.app.services.accounts import auth_service, instance_owner, token_service, user_service
from backend.app.services.accounts.settings_service import initialize_global_settings
from backend.app.services.accounts.token_service import IssuedToken, TokenStatus, hash_token
from backend.app.services.email import delivery, flows, smtp
from backend.app.services.email.messages import EmailContent, EmailRecipientError, build_password_reset
from backend.app.utils.datetime_utils import ensure_utc
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.test_utils import print_section

OLD_EMAIL = "old-owner@zq-link.example.com"
NEW_EMAIL = "new-owner@zq-link.example.com"
PUBLIC_URL = "https://folio.zq-link.example.com"
NOW = datetime(2026, 1, 15, 9, 30, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)
WEEK = timedelta(days=7)
CHANGE = AccountTokenPurpose.EMAIL_CHANGE
RESET = AccountTokenPurpose.PASSWORD_RESET
INHERITED = ("LIBREFOLIO_PUBLIC_URL", "LIBREFOLIO_REGISTRATION", "LIBREFOLIO_MAX_USERS", "LIBREFOLIO_BLOCKED", "LIBREFOLIO_PROFILE")


# =============================================================================
# FIXTURES AND HELPERS
# =============================================================================


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in list(os.environ):
        if name.startswith(("LIBREFOLIO_ADMIN_", "LIBREFOLIO_SMTP_")) or name in INHERITED:
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    monkeypatch.setattr(user_service, "_recorded_owner", user_service._recorded_owner)
    monkeypatch.setattr(delivery, "INSTANCE_BUDGET", SlidingWindowLimiter(50, 3600, max_keys=1))
    monkeypatch.setattr(flows, "FORGOT_BY_MAILBOX", SlidingWindowLimiter(3, 3600, max_keys=10))


@pytest.fixture(autouse=True)
def no_smtp(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(_server: object, _message: object) -> None:
        raise AssertionError("an owner-link test reached the SMTP transport")

    monkeypatch.setattr(smtp, "deliver", refuse)


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    private = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'link.db'}", poolclass=NullPool)
    try:
        async with private.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(private) as session:
            await initialize_global_settings(session)
        yield private
    finally:
        await private.dispose()


@dataclass(frozen=True)
class Sent:
    text: str
    to: str

    @property
    def token(self) -> str:
        return next(line for line in self.text.splitlines() if line.startswith("http")).split("token=", 1)[1].strip()


class Outbox:
    """Stands in for ``instance_owner.send_email``: records every attempt, then raises ``failure`` when one is set."""

    def __init__(self) -> None:
        self.attempts: list[Sent] = []
        self.failure: Optional[BaseException] = None

    async def send_email(self, content: EmailContent, *, to: str, user_id: Optional[int] = None) -> None:
        self.attempts.append(Sent(text=content.text, to=to))
        if self.failure is not None:
            raise self.failure


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> Outbox:
    box = Outbox()
    monkeypatch.setattr(instance_owner, "send_email", box.send_email)
    return box


def _managed(monkeypatch: pytest.MonkeyPatch, variable: Optional[str]) -> None:
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    if variable is not None:
        monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", variable)


def _email_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.zq-link.example.com")
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", "LibreFolio <noreply@example.com>")
    monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", PUBLIC_URL)


async def _add_user(engine: AsyncEngine, username: str, email: str, *, owner: bool = False) -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=username, email=email, hashed_password="$2b$04$x", is_active=True, is_superuser=owner, is_instance_owner=owner)
        session.add(user)
        await session.commit()
    return user.id


async def _rows(engine: AsyncEngine) -> list[AccountToken]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return list((await session.execute(select(AccountToken).order_by(AccountToken.id))).scalars().all())


async def _token_status(engine: AsyncEngine, token: str, purpose: AccountTokenPurpose, now: datetime) -> TokenStatus:
    async with AsyncSession(engine) as session:
        return (await token_service.inspect_token(session, token, purpose, now=now)).status


async def _password(engine: AsyncEngine, user_id: int) -> str:
    async with AsyncSession(engine) as session:
        return (await session.get(User, user_id)).hashed_password


async def _resend(engine: AsyncEngine, now: datetime = LATER) -> Any:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await instance_owner.resend_owner_link(session, now=now)


async def _status(engine: AsyncEngine, now: datetime = LATER) -> Any:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await instance_owner.owner_link_status(session, now=now)


async def _change_scene(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> tuple[int, str]:
    """The host changed the owner's address and the start issued the link, not delivered: the owner's id and the token."""
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        issued = await instance_owner.run_owner_sync(session, now=NOW)
    assert issued.action == "issued" and issued.link_token
    return owner_id, issued.link_token


async def _reset_scene(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, outbox: Outbox) -> tuple[int, str]:
    """A restore gave the instance to its owner and its link was emailed: the owner's id and the token."""
    owner_id = await _add_user(engine, "link_chosen", "someone@other.example.net")
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await instance_owner.assign_owner_and_send_reset(session, owner_id, now=NOW)
    token = outbox.attempts[-1].token
    outbox.attempts.clear()
    return owner_id, token


SCENES = ["email_change", "reset"]


async def _scene(kind: str, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, outbox: Outbox) -> tuple[AccountTokenPurpose, str]:
    """A pending link of ``kind`` on an instance where email works: its purpose and its token."""
    if kind == "reset":
        return RESET, (await _reset_scene(engine, monkeypatch, outbox))[1]
    token = (await _change_scene(engine, monkeypatch))[1]
    _email_ready(monkeypatch)
    return CHANGE, token


def _holds(events: list[dict[str, Any]], *secrets: str) -> list[dict[str, Any]]:
    return [event for event in events if any(secret.lower() in repr(event).lower() for secret in secrets)]


# =============================================================================
# THE LINK IS IN NO LOG
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("why", ["email-off", "refused", "no-public-url"])
async def test_the_start_that_cannot_email_the_link_says_so_without_it(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, why: str) -> None:
    """The link of a changed address, not emailed: one warning that names the reason and the command; no token, page or address."""
    print_section(f"OD-C6: the start, {why}")
    await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    if why != "email-off":
        _email_ready(monkeypatch)
    if why == "no-public-url":
        monkeypatch.delenv("LIBREFOLIO_PUBLIC_URL")
    outbox.failure = delivery.EmailDeliveryError(smtp.SmtpErrorCode.AUTH_FAILED)

    with capture_logs() as events:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            result = await instance_owner.run_owner_sync(session, now=NOW)
        await instance_owner.deliver_owner_change_link(result, engine=engine, now=NOW)

    assert result.link_token and _holds(events, result.link_token, "#token", "confirm-email-change", NEW_EMAIL, OLD_EMAIL) == []
    warned = [event for event in events if event["log_level"] == "warning" and "user owner-link" in event["event"]]
    reason = {"email-off": "email_off", "refused": "smtp_refused", "no-public-url": "no_public_url"}[why]
    assert [event["reason"] for event in warned] == [reason], events
    assert (await _rows(engine))[0].sent_at is None, "it did not go"


@pytest.mark.asyncio
@pytest.mark.parametrize("why", ["email-off", "refused", "unexpected"])
async def test_the_restore_that_cannot_email_the_link_says_so_without_it(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, why: str) -> None:
    """The same for the reset link of a restore: ``link_only``, one warning with the reason, nothing of the link."""
    owner_id = await _add_user(engine, "link_chosen", "someone@other.example.net")
    _managed(monkeypatch, NEW_EMAIL)
    if why != "email-off":
        _email_ready(monkeypatch)
    outbox.failure = RuntimeError(f"boom {NEW_EMAIL}") if why == "unexpected" else delivery.EmailDeliveryError(smtp.SmtpErrorCode.RECIPIENT_REFUSED)
    tokens: list[str] = []
    real = token_service.issue_token

    async def spied(*args: Any, **keywords: Any) -> IssuedToken:
        issued = await real(*args, **keywords)
        tokens.append(issued.token)
        return issued

    monkeypatch.setattr(token_service, "issue_token", spied)
    with capture_logs() as events:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            result = await instance_owner.assign_owner_and_send_reset(session, owner_id, now=NOW)

    assert result.outcome == "link_only" and len(tokens) == 1
    assert _holds(events, tokens[0], "#token", "reset-password", NEW_EMAIL) == []
    warned = [event for event in events if event["log_level"] == "warning" and "user owner-link" in event["event"]]
    reason = {"email-off": "email_off", "refused": "recipient_refused", "unexpected": "internal_error"}[why]
    assert [event["reason"] for event in warned] == [reason], events
    assert (await _rows(engine))[0].sent_at is None


@pytest.mark.asyncio
async def test_the_words_of_a_server_that_quotes_the_link_are_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    """A content filter answers ``554`` naming the address it dislikes, link included, plain or quoted-printable: the log line keeps the server's words without the token."""
    _email_ready(monkeypatch)
    token = "Ab3-_x" * 7 + "Z"
    content = build_password_reset(language="en", link=f"{PUBLIC_URL}/reset-password#token={token}", ttl=WEEK, instance="folio")

    def quoting(_server: object, _message: object) -> None:
        raise smtp.SmtpDeliveryError(smtp.SmtpErrorCode.SEND_FAILED, f"554 blocked URL <{PUBLIC_URL}/reset-password#token={token}> (#token=3D{token})")

    monkeypatch.setattr(smtp, "deliver", quoting)
    with capture_logs() as events:
        with pytest.raises(delivery.EmailDeliveryError) as refused:
            await delivery.send_email(content, to=NEW_EMAIL)
    assert _holds(events, token) == [] and token not in repr(refused.value)
    assert [event for event in events if "554 blocked URL" in str(event.get("detail"))], f"the rest of the answer stays: {events}"


def test_no_repr_shows_a_token() -> None:
    """An ``IssuedToken`` or an ``EmailContent`` written by mistake in a log or an error shows no link."""
    token = token_service.secrets.token_urlsafe(32)
    issued = IssuedToken(token=token, record=AccountToken(purpose=RESET, token_hash=hash_token(token), expires_at=NOW))
    content = build_password_reset(language="en", link=f"{PUBLIC_URL}/reset-password#token={token}", ttl=WEEK, instance="folio")
    assert token in content.text and token in content.html, "barrier: the email carries it"
    assert token not in repr(issued) and token not in repr(content)


# =============================================================================
# sent_at
# =============================================================================


@pytest.mark.asyncio
async def test_sent_at_is_written_once_the_email_went(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The start's delivery and the restore's write ``sent_at`` on their own link; a link only issued has none."""
    await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        result = await instance_owner.run_owner_sync(session, now=NOW)
    assert [row.sent_at for row in await _rows(engine)] == [None], "issued, not sent yet"
    await instance_owner.deliver_owner_change_link(result, engine=engine, now=NOW)
    assert [row.sent_at for row in await _rows(engine)] == [NOW]


@pytest.mark.asyncio
async def test_the_restore_writes_sent_at_too(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    await _reset_scene(engine, monkeypatch, outbox)
    assert [(row.purpose, row.sent_at) for row in await _rows(engine)] == [(RESET, NOW)]


# =============================================================================
# THE RESEND
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", SCENES)
async def test_a_resend_revokes_the_old_link_and_emails_a_new_one(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    """The old link is refused, the new one works, lasts 7 days, went to the owner's address, is marked sent and is in no log."""
    print_section(f"OD-C6: resend, {kind}")
    purpose, old = await _scene(kind, engine, monkeypatch, outbox)

    with capture_logs() as events:
        result = await _resend(engine)

    assert (result.sent, result.reason) == (True, None), result
    assert [mail.to for mail in outbox.attempts] == [NEW_EMAIL]
    new = outbox.attempts[0].token
    assert await _token_status(engine, old, purpose, LATER) == TokenStatus.REVOKED
    assert await _token_status(engine, new, purpose, LATER) == TokenStatus.VALID
    row = (await _rows(engine))[-1]
    assert (row.token_hash, row.sent_at, ensure_utc(row.expires_at)) == (hash_token(new), LATER, LATER + WEEK)
    assert row.email == NEW_EMAIL and row.created_by_user_id is None
    assert _holds(events, old, new, NEW_EMAIL, OLD_EMAIL) == [] and new not in repr(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", SCENES)
async def test_an_expired_link_is_sent_again(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    purpose, _old = await _scene(kind, engine, monkeypatch, outbox)
    moment = NOW + timedelta(days=30)
    assert (await _status(engine, moment)).expired is True
    assert (await _resend(engine, moment)).sent is True
    assert await _token_status(engine, outbox.attempts[0].token, purpose, moment) == TokenStatus.VALID


@pytest.mark.asyncio
async def test_the_confirmed_link_of_a_resend_moves_the_owner(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The new link does what the first would have done, and then nothing waits any more."""
    await _scene("email_change", engine, monkeypatch, outbox)
    await _resend(engine)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        confirmed = await instance_owner.confirm_email_change(session, outbox.attempts[0].token, now=LATER)
    assert confirmed.user.email == NEW_EMAIL
    assert await _status(engine) is None
    assert (await _resend(engine)).reason == "no_pending_link"


CHECKS = ["instance_blocked", "email_off", "email_unusable", "no_public_url", "public_url_unusable", "rate_limited"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", SCENES)
@pytest.mark.parametrize("check", CHECKS)
async def test_a_check_that_fails_first_leaves_the_old_link_valid(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, kind: str, check: str) -> None:
    """What can be known without sending is asked before the revocation: the database stays exactly as it was."""
    purpose, old = await _scene(kind, engine, monkeypatch, outbox)
    if check == "instance_blocked":
        monkeypatch.setenv("LIBREFOLIO_BLOCKED", "1")
    elif check == "email_off":
        monkeypatch.delenv("LIBREFOLIO_SMTP_HOST")
    elif check == "email_unusable":
        monkeypatch.delenv("LIBREFOLIO_SMTP_FROM")
    elif check == "no_public_url":
        monkeypatch.delenv("LIBREFOLIO_PUBLIC_URL")
    elif check == "public_url_unusable":
        monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", "https://folio.example.com/?q=1")
    else:
        monkeypatch.setenv("LIBREFOLIO_SMTP_MAX_PER_HOUR", "1")
        assert delivery.INSTANCE_BUDGET.hit(limit=1).allowed
    async with engine.connect() as connection:
        before = (await connection.execute(text("SELECT * FROM account_tokens ORDER BY id"))).all()

    result = await _resend(engine, NOW + timedelta(minutes=5))

    expected = {"email_unusable": "email_off", "public_url_unusable": "no_public_url"}.get(check, check)
    assert (result.sent, result.reason, result.revoked) == (False, expected, False)
    async with engine.connect() as connection:
        assert (await connection.execute(text("SELECT * FROM account_tokens ORDER BY id"))).all() == before
    assert outbox.attempts == []
    assert await _token_status(engine, old, purpose, NOW + timedelta(minutes=5)) == TokenStatus.VALID


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", SCENES)
@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        pytest.param(delivery.EmailDeliveryError(smtp.SmtpErrorCode.AUTH_FAILED), "smtp_refused", id="auth"),
        pytest.param(delivery.EmailDeliveryError(smtp.SmtpErrorCode.TIMEOUT), "smtp_refused", id="timeout"),
        pytest.param(delivery.EmailDeliveryError(smtp.SmtpErrorCode.RECIPIENT_REFUSED), "recipient_refused", id="recipient"),
        pytest.param(EmailRecipientError("not an address"), "recipient_refused", id="not-an-address"),
        pytest.param(delivery.EmailRateLimitedError(60.0), "rate_limited", id="budget"),
    ],
)
async def test_a_refusal_while_sending_means_both_links_are_lost(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, kind: str, failure: BaseException, reason: str) -> None:
    """After the revocation a refusal says so (``revoked``); the new link stays pending, unsent, and nothing holds its token."""
    purpose, old = await _scene(kind, engine, monkeypatch, outbox)
    outbox.failure = failure

    with capture_logs() as events:
        result = await _resend(engine)

    assert (result.sent, result.reason, result.revoked) == (False, reason, True)
    assert await _token_status(engine, old, purpose, LATER) == TokenStatus.REVOKED
    assert (await _rows(engine))[-1].sent_at is None
    status = await _status(engine)
    assert (status.sent, status.expired, status.expires_at) == (False, False, LATER + WEEK), "the panel sees a link that did not go"
    assert _holds(events, old, outbox.attempts[0].token, NEW_EMAIL, OLD_EMAIL) == []


@pytest.mark.asyncio
async def test_an_error_before_the_commit_revokes_nothing(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The email is composed before the commit: a failure there raises and the old link still works."""
    purpose, old = await _scene("email_change", engine, monkeypatch, outbox)

    def broken(**_keywords: Any) -> EmailContent:
        raise RuntimeError("the template is gone")

    monkeypatch.setattr(instance_owner, "build_email_change_confirmation", broken)
    with pytest.raises(RuntimeError):
        await _resend(engine)
    assert await _token_status(engine, old, purpose, LATER) == TokenStatus.VALID
    assert len(await _rows(engine)) == 1


@pytest.mark.asyncio
async def test_an_email_that_went_is_sent_even_when_the_mark_cannot_be_written(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """«Not sent» would make the host revoke a link the owner has just received: the failure is logged, the answer is sent."""
    await _scene("email_change", engine, monkeypatch, outbox)

    async def locked(*_args: Any, **_keywords: Any) -> None:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(token_service, "mark_sent", locked)
    with capture_logs() as events:
        result = await _resend(engine)
    assert result.sent is True
    assert [event for event in events if event["log_level"] == "error"], "the lost mark is said"


@pytest.mark.asyncio
async def test_nothing_to_send(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """Another profile, no owner recorded, an owner with nothing pending: a reason each, no email, and the status is None."""
    _email_ready(monkeypatch)
    assert (await _resend(engine)).reason == "not_managed"
    _managed(monkeypatch, OLD_EMAIL)
    assert (await _resend(engine)).reason == "no_owner"
    await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    result = await _resend(engine)
    assert (result.sent, result.reason, result.revoked) == (False, "no_pending_link", False)
    assert await _status(engine) is None and outbox.attempts == []


@pytest.mark.asyncio
async def test_nothing_pending_is_said_before_the_checks_of_the_email(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """With email off and nothing pending there is nothing to repair: ``no_pending_link``, not ``email_off``."""
    _managed(monkeypatch, OLD_EMAIL)
    await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    assert (await _resend(engine)).reason == "no_pending_link"


@pytest.mark.asyncio
async def test_the_owners_own_forgotten_password_is_not_the_restores_link(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """An ordinary reset link of the owner, live or expired, is neither shown nor sent again: nobody asked the host for it."""
    _managed(monkeypatch, OLD_EMAIL)
    _email_ready(monkeypatch)
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await user_service.create_password_reset(session, await session.get(User, owner_id), now=NOW)
        await session.commit()
    for moment in (NOW, NOW + timedelta(days=1)):
        assert await _status(engine, moment) is None
        assert (await _resend(engine, moment)).reason == "no_pending_link"
    assert outbox.attempts == []


@pytest.mark.asyncio
@pytest.mark.parametrize("email_goes", [True, False])
@pytest.mark.parametrize("wait", [timedelta(minutes=6), timedelta(hours=2)], ids=["live", "expired"])
async def test_a_forgotten_password_after_a_restore_leaves_no_link_and_no_password(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, wait: timedelta, email_goes: bool) -> None:
    """Whoever knows the address asks «forgot password»: the restore's link, live or expired, is revoked, and the new one too
    when its email does not go. No link waits, yet the owner chose no password: ``null`` never says that they are back in."""
    owner_id, token = await _reset_scene(engine, monkeypatch, outbox)
    password = await _password(engine, owner_id)
    moment = NOW + wait
    monkeypatch.setattr(flows, "send_email", outbox.send_email)
    outbox.failure = None if email_goes else delivery.EmailDeliveryError(smtp.SmtpErrorCode.CONNECTION_FAILED)
    assert await _status(engine, moment) is not None
    await flows.forgotten_password_work(NEW_EMAIL, engine=engine, now=moment)

    asked = outbox.attempts[-1].token
    assert await _token_status(engine, token, RESET, moment) == TokenStatus.REVOKED
    assert await _token_status(engine, asked, RESET, moment) == (TokenStatus.VALID if email_goes else TokenStatus.REVOKED)
    assert await _status(engine, moment) is None
    assert (await _resend(engine, moment)).reason == "no_pending_link"
    assert await _password(engine, owner_id) == password


@pytest.mark.asyncio
async def test_a_blocked_change_has_no_link_to_send(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """Another account took the new address: the link could only be refused, so there is none to send; ``owner_change_status`` says ``blocked``."""
    await _scene("email_change", engine, monkeypatch, outbox)
    await _add_user(engine, "link_stranger", NEW_EMAIL)
    assert await _status(engine) is None
    assert (await _resend(engine)).reason == "no_pending_link" and outbox.attempts == []


@pytest.mark.asyncio
async def test_a_link_for_an_earlier_value_of_the_variable_does_not_count(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    await _scene("email_change", engine, monkeypatch, outbox)
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "third@zq-link.example.com")
    assert await _status(engine) is None
    assert (await _resend(engine)).reason == "no_pending_link"


# =============================================================================
# THE STATUS
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", SCENES)
async def test_the_status_tells_sent_unsent_and_expired(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    """``purpose`` in the contract's words; ``sent`` follows ``sent_at``; ``expired`` is computed here; reading changes nothing."""
    await _scene(kind, engine, monkeypatch, outbox)
    row = (await _rows(engine))[0]
    expires_at = ensure_utc(row.expires_at)

    status = await _status(engine, NOW)
    assert (status.purpose, status.sent, status.expires_at, status.expired) == (kind, row.sent_at is not None, expires_at, False)
    assert (await _status(engine, expires_at)).expired is True, "at the very moment it expires, as inspect_token"

    async with engine.begin() as connection:
        await connection.execute(text("UPDATE account_tokens SET sent_at = NULL"))
    assert (await _status(engine, NOW)).sent is False
    assert len(await _rows(engine)) == 1


@pytest.mark.asyncio
async def test_a_used_reset_link_is_no_longer_pending(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    _owner_id, token = await _reset_scene(engine, monkeypatch, outbox)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert await user_service.complete_password_reset(session, token, "Chosen-Pass-2026!", now=NOW) is not None
    assert await _status(engine) is None


@pytest.mark.asyncio
async def test_a_change_whose_last_link_was_refused_reads_as_expired(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The change is not done and its last link was revoked: it opens nothing, so ``expired`` is true and a resend repairs it."""
    owner_id, _token = await _change_scene(engine, monkeypatch)
    _email_ready(monkeypatch)
    async with AsyncSession(engine) as session:
        await token_service.revoke_tokens(session, user_id=owner_id, purpose=CHANGE, now=NOW)
        await session.commit()
    status = await _status(engine, NOW)
    assert (status.purpose, status.expired) == ("email_change", True)
    assert (await _resend(engine)).sent is True
    assert (await _status(engine)).expired is False


@pytest.mark.asyncio
async def test_a_change_of_address_comes_before_a_reset(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """Both pending: the change's link counts, since its confirmation revokes the reset links; the reset is not touched."""
    _owner_id, reset = await _reset_scene(engine, monkeypatch, outbox)
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "third@zq-link.example.com")
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert (await instance_owner.run_owner_sync(session, now=NOW)).action == "issued"
    assert (await _status(engine, NOW)).purpose == "email_change"
    assert (await _resend(engine, NOW + timedelta(minutes=1))).sent is True
    assert [mail.to for mail in outbox.attempts] == ["third@zq-link.example.com"]
    assert await _token_status(engine, reset, RESET, NOW + timedelta(minutes=1)) == TokenStatus.VALID
