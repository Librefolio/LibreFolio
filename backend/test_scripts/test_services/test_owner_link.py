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
- ``owner_email_confirmed(session)`` — True only when a link the instance emailed to the owner, for the address the variable
  has now, was opened and nobody rewrote the address after; False while that address waits for such a click; None when
  nothing can be said. In doubt None, never True. What a database held before a hand-over says nothing.
- A link of «forgot password» counts there once it was emailed and used, and never otherwise: only the work that emails it
  writes its ``sent_at``, and only for the recorded owner of a managed instance. Printed on the command line or made by an
  administrator, a password link never counts, whoever emails it. Every writing of an address ends the live ones.

How. A private SQLite file under ``tmp_path``; the profile and the variables set with ``monkeypatch``; ``send_email`` played
by an outbox. No server, no lane database, no SMTP. ``test_user_cli_owner_link.py`` covers the command on top of it.
"""

import asyncio
import os
import re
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
from backend.app.services.accounts import auth_service, instance_owner, oidc_identity, token_service, user_service
from backend.app.services.accounts.oidc_client import Identity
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


# =============================================================================
# THE ADDRESS CONFIRMED
# =============================================================================

REPOSITORY = Path(__file__).resolve().parents[3]
THIRD_EMAIL = "third@zq-link.example.com"


async def _confirmed(engine: AsyncEngine) -> Optional[bool]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await instance_owner.owner_email_confirmed(session)


async def _restart(engine: AsyncEngine, now: datetime) -> Any:
    """What a start does about the owner's address, the email included."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        result = await instance_owner.run_owner_sync(session, now=now)
    await instance_owner.deliver_owner_change_link(result, engine=engine, now=now)
    return result


async def _asked(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, variable: str, now: datetime) -> str:
    """The host writes ``variable`` and restarts: the token of the link the owner receives."""
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", variable)
    result = await _restart(engine, now)
    assert result.action == "issued" and result.link_token
    return result.link_token


async def _click(engine: AsyncEngine, token: str, now: datetime) -> None:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await instance_owner.confirm_email_change(session, token, now=now)


async def _choose_password(engine: AsyncEngine, token: str, now: datetime) -> None:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert await user_service.complete_password_reset(session, token, "Chosen-Pass-2026!", now=now) is not None


async def _hand_over(engine: AsyncEngine, user_id: int, now: datetime) -> None:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await instance_owner.assign_owner_and_send_reset(session, user_id, now=now)


async def _changed_owner(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, outbox: Outbox) -> int:
    """An owner who moved from the old address to the new one with the link they received, at ``NOW``."""
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, OLD_EMAIL)
    _email_ready(monkeypatch)
    await _click(engine, await _asked(engine, monkeypatch, NEW_EMAIL, NOW), NOW)
    return owner_id


async def _plant(engine: AsyncEngine, user_id: int, **fields: Any) -> None:
    """A link as a database may hold it: emailed and opened at ``NOW`` for the new address, unless ``fields`` say otherwise."""
    row = {"purpose": CHANGE, "token_hash": hash_token(f"planted-{fields}"), "user_id": user_id, "email": NEW_EMAIL, "created_at": NOW, "expires_at": NOW + WEEK, "sent_at": NOW, "consumed_at": NOW, **fields}
    async with AsyncSession(engine) as session:
        session.add(AccountToken(**row))
        await session.commit()


#: What a link of «forgot password» holds that the host's have not: a password link, no address. Emailed and used at ``NOW``.
FORGOTTEN: dict[str, Any] = {"purpose": RESET, "email": None}


async def _verified_owner(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> int:
    """The owner holding the variable's address, verified at ``NOW``, with no link at all."""
    owner_id = await _add_user(engine, "link_owner", NEW_EMAIL, owner=True)
    async with engine.begin() as connection:
        await connection.execute(User.__table__.update().values(email_verified_at=NOW))
    _managed(monkeypatch, NEW_EMAIL)
    return owner_id


@pytest.mark.asyncio
@pytest.mark.parametrize(("purpose", "address"), [(CHANGE, NEW_EMAIL), (RESET, NEW_EMAIL), (RESET, None)], ids=["change", "password-link", "forgotten-password"])
@pytest.mark.parametrize("opened", [NOW - WEEK, NOW + timedelta(days=36500)], ids=["before", "in-the-future"])
async def test_a_hand_over_leaves_no_trace_of_a_link_opened_before_it(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, purpose: AccountTokenPurpose, address: Optional[str], opened: datetime) -> None:
    """The rows the account already had, whatever their dates, say nothing of the address: False until the owner opens the
    link of this hand-over, then True."""
    owner_id = await _add_user(engine, "link_chosen", NEW_EMAIL)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    await _plant(engine, owner_id, purpose=purpose, email=address, consumed_at=opened, sent_at=opened)

    await _hand_over(engine, owner_id, LATER)
    assert await _confirmed(engine) is False
    assert [(row.purpose, row.consumed_at) for row in await _rows(engine)] == [(RESET, None)], "only the link of the hand-over"
    await _choose_password(engine, outbox.attempts[-1].token, LATER + timedelta(minutes=1))
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
async def test_the_link_opened_confirms_the_address_and_a_restart_changes_nothing(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The click writes the address and spends the link at the same instant: «not before» holds for it."""
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, OLD_EMAIL)
    _email_ready(monkeypatch)
    assert await _confirmed(engine) is None, "the address was never changed"
    token = await _asked(engine, monkeypatch, NEW_EMAIL, NOW)
    assert await _confirmed(engine) is False
    await _click(engine, token, NOW)
    assert await _confirmed(engine) is True
    assert (await _rows(engine))[0].user_id == owner_id
    assert (await _restart(engine, LATER)).action == "unchanged"
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
async def test_the_address_is_confirmed_on_the_clock_of_the_server(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """No instant given, as in production: the click reads the clock once for the link and for the address."""
    await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        result = await instance_owner.run_owner_sync(session)
    await instance_owner.deliver_owner_change_link(result, engine=engine)
    assert result.link_token and await _confirmed(engine) is False
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await instance_owner.confirm_email_change(session, result.link_token)
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
async def test_an_owner_created_after_a_restore_confirms_the_address_with_their_link(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """``backup pending --recover new_owner``: the link of the account it creates is a restore's password link."""
    await _add_user(engine, "link_other", OLD_EMAIL)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert (await instance_owner.create_owner_and_send_reset(session, None)).outcome == "sent"
    assert await _confirmed(engine) is False
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert await user_service.complete_password_reset(session, outbox.attempts[-1].token, "Chosen-Pass-2026!") is not None
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("blocked", [False, True])
async def test_a_new_value_of_the_variable_is_not_confirmed(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, blocked: bool) -> None:
    """From the moment the variable changes, before any link and when no link can be issued."""
    await _changed_owner(engine, monkeypatch, outbox)
    if blocked:
        await _add_user(engine, "link_stranger", THIRD_EMAIL)
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", THIRD_EMAIL)
    assert await _confirmed(engine) is False
    assert (await _restart(engine, LATER)).action == ("blocked" if blocked else "issued")
    assert await _confirmed(engine) is False


@pytest.mark.asyncio
async def test_an_address_that_comes_back_waits_for_a_click_of_its_own(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """New, third, new again: the click of the first time does not count for the last."""
    await _changed_owner(engine, monkeypatch, outbox)
    for day, address in ((1, THIRD_EMAIL), (2, NEW_EMAIL)):
        moment = NOW + timedelta(days=day)
        token = await _asked(engine, monkeypatch, address, moment)
        assert await _confirmed(engine) is False, address
        await _click(engine, token, moment)
        assert await _confirmed(engine) is True, address


@pytest.mark.asyncio
@pytest.mark.parametrize("resent", [False, True])
async def test_the_password_link_of_a_restore_confirms_the_address_once_opened(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, resent: bool) -> None:
    _owner_id, token = await _reset_scene(engine, monkeypatch, outbox)
    assert await _confirmed(engine) is False
    if resent:
        assert (await _resend(engine)).sent is True
        token = outbox.attempts[-1].token
        assert await _confirmed(engine) is False
    await _choose_password(engine, token, (LATER if resent else NOW) + timedelta(minutes=1))
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
async def test_an_address_the_operator_writes_is_never_confirmed(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """``user set-email``: not even to an address the owner had confirmed before."""
    owner_id = await _changed_owner(engine, monkeypatch, outbox)
    for address in (OLD_EMAIL, NEW_EMAIL):
        async with AsyncSession(engine, expire_on_commit=False) as session:
            assert (await user_service.update_profile(session, owner_id, email=address, reserve_owner_address=False))[1] is None
    assert await _confirmed(engine) is False


async def _forgotten(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, outbox: Outbox, now: Optional[datetime] = LATER, identifier: str = NEW_EMAIL) -> str:
    """«Forgot password» asked, its email tried: the token of the link."""
    monkeypatch.setattr(flows, "send_email", outbox.send_email)
    before = len(outbox.attempts)
    await flows.forgotten_password_work(identifier, engine=engine, now=now)
    assert len(outbox.attempts) > before, "precondition: the request came to its email"
    return outbox.attempts[-1].token


async def _verified_at(engine: AsyncEngine, user_id: int) -> Optional[datetime]:
    async with AsyncSession(engine) as session:
        return (await session.get(User, user_id)).email_verified_at


async def _account_link(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, outbox: Outbox, user_id: int, how: str) -> str:
    """A password link of the account, made in one of the ways that prove nothing of its mailbox: its token."""
    other_id = await _add_user(engine, "link_admin", OLD_EMAIL)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        admin = await session.get(User, other_id)
        issued = await user_service.create_password_reset(session, await session.get(User, user_id), created_by_user_id=None if how == "printed" else other_id, now=LATER)
        await session.commit()
        if how == "administrator-emailed":
            monkeypatch.setattr(flows, "send_email", outbox.send_email)
            await flows.send_link_email(session, admin=admin, purpose="password_reset", token=issued.token, now=LATER)
            assert outbox.attempts[-1].token == issued.token, "precondition: the app emailed it"
        if how == "administrator-gone":
            await session.delete(admin)
            await session.commit()
            assert (await _rows(engine))[-1].created_by_user_id is None, "precondition: the link forgot who made it"
    return issued.token


@pytest.mark.asyncio
@pytest.mark.parametrize("scene", ["after-a-restore", "address-never-changed"])
async def test_a_forgotten_password_emailed_and_used_confirms_the_address(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, scene: str) -> None:
    """The owner who comes back with «forgot password», instead of the restore's link, reads that mailbox all the same.
    Asked only, the link says nothing; used, it writes the clock of the address at its own instant. No link waits after."""
    if scene == "after-a-restore":
        owner_id, _token = await _reset_scene(engine, monkeypatch, outbox)
    else:
        owner_id = await _add_user(engine, "link_owner", NEW_EMAIL, owner=True)
        _managed(monkeypatch, NEW_EMAIL)
        _email_ready(monkeypatch)
    waiting, written = await _confirmed(engine), await _verified_at(engine, owner_id)
    assert waiting is (False if scene == "after-a-restore" else None)

    token = await _forgotten(engine, monkeypatch, outbox)
    assert await _confirmed(engine) is waiting, "asked, not used"
    assert await _verified_at(engine, owner_id) == written
    await _choose_password(engine, token, LATER + timedelta(minutes=1))
    assert await _confirmed(engine) is True
    assert await _verified_at(engine, owner_id) == (await _rows(engine))[-1].consumed_at == LATER + timedelta(minutes=1)
    assert await _status(engine) is None and (await _resend(engine)).reason == "no_pending_link", "the link stays the owner's own"


@pytest.mark.asyncio
@pytest.mark.parametrize("scene", ["after-a-restore", "address-never-changed"])
async def test_a_link_used_before_the_mark_of_its_email_changes_nothing(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, scene: str) -> None:
    """The mark is written right after the email goes. A link used in between has the row of one printed on the command
    line when it is used, so it does not write the date of the address: the mark that follows changes nothing."""
    if scene == "after-a-restore":
        owner_id, _token = await _reset_scene(engine, monkeypatch, outbox)
    else:
        owner_id = await _add_user(engine, "link_owner", NEW_EMAIL, owner=True)
        _managed(monkeypatch, NEW_EMAIL)
        _email_ready(monkeypatch)
    waiting, written = await _confirmed(engine), await _verified_at(engine, owner_id)

    async def used_at_once(content: EmailContent, *, to: str, user_id: Optional[int] = None) -> None:
        await outbox.send_email(content, to=to, user_id=user_id)
        await _choose_password(engine, outbox.attempts[-1].token, LATER + timedelta(seconds=1))

    monkeypatch.setattr(flows, "send_email", used_at_once)
    await flows.forgotten_password_work(NEW_EMAIL, engine=engine, now=LATER)
    row = (await _rows(engine))[-1]
    assert (row.sent_at, row.consumed_at) == (LATER, LATER + timedelta(seconds=1)), "precondition: used, then marked"
    assert await _verified_at(engine, owner_id) == written
    assert await _confirmed(engine) is waiting


@pytest.mark.asyncio
async def test_a_forgotten_password_confirms_the_address_on_the_clock_of_the_server(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """No instant given, as in production: one reading of the clock for the link and for the address."""
    await _add_user(engine, "link_owner", NEW_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    token = await _forgotten(engine, monkeypatch, outbox, now=None)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert await user_service.complete_password_reset(session, token, "Chosen-Pass-2026!") is not None
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("how", ["emailed", "printed", "administrator", "administrator-emailed", "administrator-gone", "mark-lost"])
async def test_only_a_forgotten_password_the_instance_emailed_confirms_the_address(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, how: str) -> None:
    """The same owner, the same link used at the same instant: what differs is who saw it. Every way it still opens the account."""
    owner_id, _token = await _reset_scene(engine, monkeypatch, outbox)
    if how == "mark-lost":

        async def locked(*_args: Any, **_keywords: Any) -> None:
            raise RuntimeError("database is locked")

        monkeypatch.setattr(token_service, "mark_sent", locked)
    with capture_logs() as events:
        token = await _forgotten(engine, monkeypatch, outbox) if how in ("emailed", "mark-lost") else await _account_link(engine, monkeypatch, outbox, owner_id, how)
    assert (await _rows(engine))[-1].sent_at == (LATER if how == "emailed" else None)
    if how == "mark-lost":
        assert [event for event in events if event["log_level"] == "error"], "the lost mark is said"
        assert _holds(events, token, NEW_EMAIL) == []

    password = await _password(engine, owner_id)
    await _choose_password(engine, token, LATER + timedelta(minutes=1))
    assert await _password(engine, owner_id) != password
    assert await _confirmed(engine) is (how == "emailed")
    assert await _verified_at(engine, owner_id) == (LATER + timedelta(minutes=1) if how == "emailed" else NOW), "NOW is the hand-over's"


@pytest.mark.asyncio
@pytest.mark.parametrize("how", ["emailed", "printed", "administrator"])
async def test_a_password_link_leaves_a_confirmed_address_confirmed(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, how: str) -> None:
    """A link that proves nothing does not move the clock of the address either: it would undo the owner's own click."""
    owner_id = await _changed_owner(engine, monkeypatch, outbox)
    token = await _forgotten(engine, monkeypatch, outbox) if how == "emailed" else await _account_link(engine, monkeypatch, outbox, owner_id, how)
    assert await _confirmed(engine) is True
    await _choose_password(engine, token, LATER + timedelta(minutes=1))
    assert await _confirmed(engine) is True
    assert await _verified_at(engine, owner_id) == (LATER + timedelta(minutes=1) if how == "emailed" else NOW)


@pytest.mark.asyncio
@pytest.mark.parametrize(("who", "marked"), [("owner", True), ("another-account", False), ("not-managed", False), ("email-refused", False)])
async def test_whose_forgotten_password_carries_the_mark_of_its_email(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, who: str, marked: bool) -> None:
    """Only the recorded owner's, on a managed instance, once the email went: the link of an ordinary account must not count
    later, should it become the owner's."""
    await _add_user(engine, "link_owner", OLD_EMAIL if who == "another-account" else NEW_EMAIL, owner=True)
    if who == "another-account":
        await _add_user(engine, "link_other", NEW_EMAIL)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    if who == "not-managed":
        monkeypatch.setenv("LIBREFOLIO_PROFILE", "selfhosted")
    if who == "email-refused":
        outbox.failure = delivery.EmailDeliveryError(smtp.SmtpErrorCode.CONNECTION_FAILED)
    await _forgotten(engine, monkeypatch, outbox)
    row = (await _rows(engine))[-1]
    assert (row.sent_at, row.revoked_at is not None) == (LATER if marked else None, who == "email-refused")


@pytest.mark.asyncio
async def test_a_forgotten_password_asked_as_the_address_changes_goes_to_the_new_one(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """Between the request's reading of the account and its link, a hand-over gives the account the owner's address: the email
    goes there, and the link counts as any other of the owner."""
    account_id = await _add_user(engine, "link_chosen", OLD_EMAIL)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    create = user_service.create_password_reset
    handed: list[int] = []

    async def create_after_the_hand_over(session: AsyncSession, user: User, **arguments: Any) -> IssuedToken:
        if not handed:
            handed.append(user.id)
            await _hand_over(engine, user.id, NOW)
        return await create(session, user, **arguments)

    monkeypatch.setattr(user_service, "create_password_reset", create_after_the_hand_over)
    token = await _forgotten(engine, monkeypatch, outbox, identifier="link_chosen")
    assert handed == [account_id], "precondition: the address changed after the account was read"
    assert [mail.to for mail in outbox.attempts] == [NEW_EMAIL, NEW_EMAIL], "the hand-over's email, then this one"
    await _choose_password(engine, token, LATER + timedelta(minutes=1))
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("clock", [timedelta(days=1), timedelta(minutes=-1)], ids=["later", "clock-set-back"])
@pytest.mark.parametrize("how", ["operator", "operator-and-back", "verified-elsewhere", "host-link", "hand-over"])
async def test_an_address_written_after_a_forgotten_password_waits_again(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, how: str, clock: timedelta) -> None:
    """Whoever writes it, and whatever the clock says then, the link used before does not count for the address of after."""
    owner_id = await _add_user(engine, "link_owner", NEW_EMAIL, owner=True)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    await _choose_password(engine, await _forgotten(engine, monkeypatch, outbox), LATER)
    assert await _confirmed(engine) is True, "precondition"
    moment = LATER + clock
    if how == "host-link":
        await _asked(engine, monkeypatch, THIRD_EMAIL, moment)
    elif how == "hand-over":
        await _hand_over(engine, owner_id, moment)
    elif how == "verified-elsewhere":
        # As a change confirmed from Profile writes it, or the sign-in provider
        async with AsyncSession(engine, expire_on_commit=False) as session:
            await user_service.move_email(session, await session.get(User, owner_id), THIRD_EMAIL, verified_at=moment)
            await session.commit()
        monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", THIRD_EMAIL)
    else:
        for address in (THIRD_EMAIL, NEW_EMAIL)[: 2 if how == "operator-and-back" else 1]:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                assert (await user_service.update_profile(session, owner_id, email=address, reserve_owner_address=False))[1] is None
        monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", address)
    assert await _confirmed(engine) is (False if how in ("host-link", "hand-over") else None)


@pytest.mark.asyncio
@pytest.mark.parametrize("what", ["clock-set-back", "used-twice", "used-twice-at-once", "another-one-used", "another-one-asked", "same-address-from-the-provider", "another-case", "an-administrators-link"])
async def test_a_used_forgotten_password_goes_on_confirming_the_address(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, what: str) -> None:
    """The address stays the one the link went to: nothing of this takes the answer back."""
    owner_id, _token = await _reset_scene(engine, monkeypatch, outbox)
    token = await _forgotten(engine, monkeypatch, outbox)

    async def use(link: str, moment: datetime) -> bool:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            return await user_service.complete_password_reset(session, link, "Chosen-Pass-2026!", now=moment) is not None

    used = NOW - timedelta(minutes=1) if what == "clock-set-back" else LATER + timedelta(microseconds=1)
    if what == "used-twice-at-once":
        assert sorted(await asyncio.gather(use(token, used), use(token, used + timedelta(microseconds=1)))) == [False, True]
    else:
        assert await use(token, used)
    assert await _confirmed(engine) is True

    after = LATER + timedelta(minutes=30)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        if what == "used-twice":
            assert not await use(token, after)
        elif what == "another-one-used":
            assert await use(await _forgotten(engine, monkeypatch, outbox, now=after), after + timedelta(minutes=1))
        elif what == "another-one-asked":
            await _forgotten(engine, monkeypatch, outbox, now=after)
        elif what == "an-administrators-link":
            assert await use(await _account_link(engine, monkeypatch, outbox, owner_id, "administrator"), LATER + timedelta(minutes=2))
        elif what == "same-address-from-the-provider":
            identity = Identity(issuer=PUBLIC_URL, subject="link-owner", email=NEW_EMAIL, email_verified=True, username=None, groups=())
            assert await oidc_identity.take_address(session, await session.get(User, owner_id), identity, after)
            await session.commit()
        elif what == "another-case":
            assert (await user_service.update_profile(session, owner_id, email=NEW_EMAIL.upper(), reserve_owner_address=False))[1] is None
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({}, True),
        ({"email": NEW_EMAIL.upper()}, True),
        ({"purpose": RESET}, True),
        ({"consumed_at": NOW - timedelta(microseconds=1)}, False),
        ({"consumed_at": None}, False),
        ({"consumed_at": None, "sent_at": None}, False),
        ({"consumed_at": None, "revoked_at": NOW}, False),
        ({"revoked_at": NOW}, False),
        ({"sent_at": None}, None),
        ({"purpose": RESET, "sent_at": None}, None),
        ({"email": THIRD_EMAIL}, None),
        ({"email": THIRD_EMAIL, "purpose": RESET}, None),
        (FORGOTTEN, True),
        ({**FORGOTTEN, "sent_at": None}, None),
        ({**FORGOTTEN, "consumed_at": None}, None),
        ({**FORGOTTEN, "revoked_at": NOW}, None),
        ({**FORGOTTEN, "consumed_at": NOW - timedelta(microseconds=1)}, None),
        ({**FORGOTTEN, "consumed_at": NOW + timedelta(microseconds=1)}, None),
        ({"email": None}, None),
        ({"purpose": AccountTokenPurpose.EMAIL_VERIFICATION}, None),
        ({"purpose": AccountTokenPurpose.EMAIL_VERIFICATION, "email": None}, None),
    ],
    ids=[
        "emailed-and-opened",
        "another-case",
        "password-link",
        "opened-before-the-address",
        "not-opened",
        "never-emailed",
        "withdrawn",
        "opened-and-withdrawn",
        "no-mark-of-the-email",
        "password-link-without-the-mark",
        "another-address",
        "a-restore-for-another-address",
        "forgotten-password",
        "forgotten-without-the-mark",
        "forgotten-not-used",
        "forgotten-withdrawn",
        "forgotten-before-the-address",
        "forgotten-not-at-the-address",
        "change-without-an-address",
        "another-purpose",
        "another-purpose-without-an-address",
    ],
)
async def test_which_link_confirms_the_address(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, fields: dict[str, Any], expected: Optional[bool]) -> None:
    """One link beside an owner whose address was written at ``NOW``. Opened without the mark of its email, it may have been
    handed over by the host (LibreFolio before 1.5 wrote such a link in the log): nothing can be said. A password link with no
    address is not one the host waits for: it can only make the answer True."""
    owner_id = await _verified_owner(engine, monkeypatch)
    await _plant(engine, owner_id, **fields)
    assert await _confirmed(engine) is expected


@pytest.mark.asyncio
@pytest.mark.parametrize("fields", [{}, FORGOTTEN], ids=["with-an-address", "without"])
@pytest.mark.parametrize("whose", ["asked-from-the-profile", "made-by-an-administrator", "of-another-account"])
async def test_a_link_that_is_not_the_hosts_to_the_owner_does_not_count(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, whose: str, fields: dict[str, Any]) -> None:
    owner_id = await _verified_owner(engine, monkeypatch)
    other_id = await _add_user(engine, "link_other", OLD_EMAIL)
    await _plant(engine, other_id if whose == "of-another-account" else owner_id, created_by_user_id={"asked-from-the-profile": owner_id, "made-by-an-administrator": other_id}.get(whose), **fields)
    assert await _confirmed(engine) is None


@pytest.mark.asyncio
async def test_an_emailed_link_counts_beside_one_without_the_mark(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    owner_id = await _verified_owner(engine, monkeypatch)
    await _plant(engine, owner_id, sent_at=None)
    await _plant(engine, owner_id, purpose=RESET)
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("why", ["not-managed", "no-variable", "unusable-variable", "no-owner", "administrator-waiting", "address-never-verified"])
async def test_what_cannot_be_said_is_none(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, why: str) -> None:
    """Beside a link that would confirm the address. An address no date vouches for is not None but False: it waits."""
    owner_id = await _changed_owner(engine, monkeypatch, outbox)
    assert await _confirmed(engine) is True, "precondition"
    statement = {"no-owner": "UPDATE users SET is_instance_owner = 0", "administrator-waiting": "UPDATE users SET is_active = 0", "address-never-verified": "UPDATE users SET email_verified_at = NULL"}.get(why)
    if statement:
        async with engine.begin() as connection:
            await connection.execute(text(statement))
    if why == "administrator-waiting":
        await _plant(engine, owner_id, purpose=AccountTokenPurpose.ADMIN_SETUP, consumed_at=None, sent_at=None)
    if why == "not-managed":
        monkeypatch.setenv("LIBREFOLIO_PROFILE", "selfhosted")
    if why == "no-variable":
        monkeypatch.delenv("LIBREFOLIO_ADMIN_EMAIL")
    if why == "unusable-variable":
        monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "not an address")
    assert await _confirmed(engine) is (False if why == "address-never-verified" else None)


@pytest.mark.asyncio
async def test_asking_whether_the_address_is_confirmed_writes_nothing(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    await _changed_owner(engine, monkeypatch, outbox)

    async def everything() -> list[Any]:
        async with engine.connect() as connection:
            return [(await connection.execute(text(f"SELECT * FROM {table} ORDER BY id"))).all() for table in ("users", "account_tokens")]

    before = await everything()
    with capture_logs() as events:
        assert await _confirmed(engine) is True
    assert await everything() == before and events == []


# =============================================================================
# THE PASSWORD KEPT AT A RESTORE (161-H2): no link to open, and the address waits for its first one
# =============================================================================


async def _keep_password(engine: AsyncEngine, user_id: int, now: datetime = NOW) -> None:
    call = getattr(instance_owner, "assign_owner_keeping_password", None)
    assert call is not None, "red until 161-H2: instance_owner has no assign_owner_keeping_password"
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert (await call(session, user_id, now=now)).outcome == "password_kept"


async def _kept_scene(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> int:
    """An instance just restored whose owner proved the password of their account when they confirmed: its id."""
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL)
    _managed(monkeypatch, NEW_EMAIL)
    _email_ready(monkeypatch)
    await _keep_password(engine, owner_id)
    return owner_id


@pytest.mark.asyncio
async def test_with_the_password_kept_no_link_waits_and_the_address_is_not_confirmed(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The answer is False, never None: nobody has read that mailbox yet, and the hosting provider must not take it for
    confirmed. There is no link to describe nor to send again; a restart changes nothing."""
    print_section("161-H2: not confirmed, no link")
    await _kept_scene(engine, monkeypatch)
    assert (await _confirmed(engine), await _status(engine)) == (False, None)
    assert (await _resend(engine)).reason == "no_pending_link"
    assert (await _restart(engine, LATER)).action == "unchanged"
    assert (await _confirmed(engine), await _status(engine)) == (False, None)
    assert len(await _rows(engine)) == 1, "the mark alone"


@pytest.mark.asyncio
async def test_forgot_password_a_second_after_the_restore_goes_and_used_confirms_the_address(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The way back of an owner who did not ask for the restore, which the notice of a moment before names: the mark must not
    count as a link asked for just now."""
    print_section("161-H2: forgot password one second after")
    await _kept_scene(engine, monkeypatch)
    token = await _forgotten(engine, monkeypatch, outbox, NOW + timedelta(seconds=1))
    assert await _confirmed(engine) is False, "asked, not used"
    await _choose_password(engine, token, NOW + timedelta(seconds=30))
    assert await _confirmed(engine) is True
    assert await _status(engine) is None, "the link stays the owner's own"


@pytest.mark.asyncio
async def test_with_the_password_kept_a_change_of_address_confirms_the_new_one(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """The mark names the address of the restore: once the host's change is confirmed, it says nothing of the new one."""
    await _kept_scene(engine, monkeypatch)
    token = await _asked(engine, monkeypatch, THIRD_EMAIL, LATER)
    assert await _confirmed(engine) is False
    await _click(engine, token, LATER + timedelta(minutes=1))
    assert await _confirmed(engine) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("then", ["password-kept", "link"])
async def test_another_restore_over_a_mark_leaves_the_address_not_confirmed(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, then: str) -> None:
    """Even after a confirmed address: with a password one mark is left, with a link that link; the mark of before is gone."""
    owner_id = await _kept_scene(engine, monkeypatch)
    first = (await _rows(engine))[0].token_hash
    await _choose_password(engine, await _forgotten(engine, monkeypatch, outbox, LATER), LATER)
    assert await _confirmed(engine) is True, "precondition"
    again = LATER + timedelta(days=1)
    if then == "link":
        await _hand_over(engine, owner_id, again)
    else:
        await _keep_password(engine, owner_id, again)
    rows = await _rows(engine)
    assert len(rows) == 1 and rows[0].token_hash != first, f"one row, the new one: {len(rows)}"
    assert await _confirmed(engine) is False
    assert ((await _status(engine, again)) is None) is (then == "password-kept")


#: Every way the code deletes links: SQLAlchemy's ``delete()`` on the model or its table, and SQL.
_DELETES_LINKS = re.compile(r"\bdelete\(\s*AccountToken\b|AccountToken\.__table__\.delete\b|DELETE\s+FROM\s+[\"'`\[]?account_tokens\b", re.IGNORECASE)


def _deletions(sources: dict[str, str]) -> dict[str, int]:
    return {name: found for name, source in sorted(sources.items()) if (found := len(_DELETES_LINKS.findall(source)))}


def test_nothing_else_deletes_a_link_that_was_opened() -> None:
    """An opened link is the proof of the owner's address: a clean-up of old links would turn True into None. Two places
    delete some, each because what the row says is not to be believed: the hand-over and the commit of a restore. Another
    one here: decide first what becomes of the owner's opened links. A row deleted one by one (``session.delete``) is not
    seen by this search, nor an account deleted with its links: the owner's cannot be."""
    assert _deletions({"a": "delete(AccountToken)", "b": "AccountToken.__table__.delete()", "c": 'conn.execute("delete from account_tokens")', "d": "select(AccountToken)"}) == {"a": 1, "b": 1, "c": 1}, "the search finds each form"
    files = [REPOSITORY / "dev.py", *(path for folder in ("backend/app", "backend/alembic", "scripts") for path in (REPOSITORY / folder).rglob("*.py"))]
    assert len(files) > 500, "the search reads the code"
    assert _deletions({str(path.relative_to(REPOSITORY)): path.read_text(encoding="utf-8") for path in files}) == {
        "backend/app/services/accounts/instance_owner.py": 1,
        "backend/app/services/platform/instance_backup/apply.py": 1,
    }


#: Every way the code writes the address of an account that exists: the attribute, SQLAlchemy's ``update()``, and SQL.
_WRITES_ADDRESS = re.compile(
    r"\b(?:user|owner|account|current_user|record|row)\.email\s*=(?!=)|update\(\s*User\b(?:(?!\n\n)[\s\S])*?\.values\([^)]*\bemail\s*=|User\.__table__\.update\b|setattr\([^)]*[\"']email[\"']|\bUPDATE\s+users\s+SET\b[^\"\n]*?\bemail\s*=[^\"\n]*?\bWHERE\b",
    re.IGNORECASE,
)


def _address_writings(sources: dict[str, str]) -> dict[str, int]:
    return {name: found for name, source in sorted(sources.items()) if (found := len(_WRITES_ADDRESS.findall(source)))}


def test_nothing_else_writes_the_address_of_an_account() -> None:
    """A used link of «forgot password» counts because a link that can be used went to the address of now: each of these ends
    the live password links in the same transaction (the test after this one), but for the same address written in another
    case. Another one here: end them there too. ``move_email`` serves the profile, the operator's command, the confirmed
    change and the sign-in provider."""
    samples = {
        "a": "user.email = address",
        "b": "update(User).where(User.id == 1).values(is_active=True, email=address)",
        "c": 'conn.execute("UPDATE users SET is_active = 1, email = ? WHERE id = ?")',
        "d": 'setattr(user, "email", address)',
        "e": "if user.email == address: pass",
        "f": "select(User).where(User.email == address)",
        "g": 'conn.execute("UPDATE users SET is_active = 1 WHERE lower(email) = ?")',
    }
    assert _address_writings(samples) == {"a": 1, "b": 1, "c": 1, "d": 1}, "the search finds each form"
    files = [REPOSITORY / "dev.py", *(path for folder in ("backend/app", "scripts") for path in (REPOSITORY / folder).rglob("*.py"))]
    assert len(files) > 500, "the search reads the code"
    assert _address_writings({str(path.relative_to(REPOSITORY)): path.read_text(encoding="utf-8") for path in files}) == {
        "backend/app/services/accounts/instance_owner.py": 2,  # confirm_email_change, _assign_account
        "backend/app/services/accounts/user_service.py": 2,  # move_email, and the same address in another case
        "backend/app/services/platform/instance_backup/apply.py": 1,  # _close_owner_account, its live links revoked before
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("writer", ["move_email", "confirm_email_change", "hand_over", "another-case"])
async def test_a_new_address_ends_the_live_link_of_a_forgotten_password(engine: AsyncEngine, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, writer: str) -> None:
    """A link emailed to the address of before opens nothing once the address is another. The commit of a restore, the fourth
    writer, revokes every live link: ``test_backup_apply.py``."""
    owner_id = await _add_user(engine, "link_owner", OLD_EMAIL, owner=True)
    _managed(monkeypatch, OLD_EMAIL)
    _email_ready(monkeypatch)
    change = await _asked(engine, monkeypatch, NEW_EMAIL, NOW) if writer == "confirm_email_change" else None
    token = await _forgotten(engine, monkeypatch, outbox, identifier=OLD_EMAIL)
    assert await _token_status(engine, token, RESET, LATER) == TokenStatus.VALID, "precondition"
    if change is not None:
        await _click(engine, change, LATER)
    elif writer == "hand_over":
        monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", NEW_EMAIL)
        await _hand_over(engine, owner_id, LATER)
    else:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            assert (await user_service.update_profile(session, owner_id, email=OLD_EMAIL.upper() if writer == "another-case" else NEW_EMAIL, reserve_owner_address=False))[1] is None
    after = await _token_status(engine, token, RESET, LATER)
    assert after == {"another-case": TokenStatus.VALID, "hand_over": TokenStatus.UNKNOWN}.get(writer, TokenStatus.REVOKED)
