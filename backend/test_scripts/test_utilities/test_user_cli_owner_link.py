"""``./dev.py user owner-link`` (OD-C6, CLD-6 of the hosting cloud): the owner's link sent again, for a machine.

The contract (plan 06_oidcAccess of 1.5, §8.1), read by the hosting cloud over an exec on the machine:

- standard output holds ONE JSON line, ``{"owner_link":"sent"}`` or ``{"owner_link":"not_sent","reason":"<code>"}``, whatever
  happens but a usage error; the log lines and everything else go to standard error;
- exit 0 sent; 2 usage (argparse, no line); 3 no link touched; 5 the old link no longer works and the new one did not go;
  1 an unexpected error (``internal_error``);
- no stream ever holds the link, its token or an address.

How. The real ``dev.py`` in a child process, in test mode on a private data directory under ``tmp_path``, its emails going
to ``FakeSmtpServer`` on 127.0.0.1: the exit code and the two streams are the ones the cloud reads. No LibreFolio server, no
lane database. What the service decides, reason by reason, is ``test_services/test_owner_link.py``.
"""

import asyncio
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from backend.app.db.models import AccountTokenPurpose, User
from backend.app.services.accounts import token_service
from backend.app.services.accounts.settings_service import initialize_global_settings
from backend.app.services.accounts.token_service import hash_token
from backend.app.utils.datetime_utils import utcnow
from backend.test_scripts.fixtures.email.fake_smtp import FakeSmtpServer, closed_port
from backend.test_scripts.test_utils import print_section
from scripts import user_cli

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OLD_EMAIL = "old-owner@example.com"
NEW_EMAIL = "new-owner@example.com"
PUBLIC_URL = "https://folio.example.com"
TIMEOUT_S = 120


async def _build(database: Path, *, pending: bool) -> str:
    """A database whose recorded owner is at OLD_EMAIL, with a live link for NEW_EMAIL when ``pending``: its token."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{database}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            await initialize_global_settings(session)
            owner = User(username="cli_owner", email=OLD_EMAIL, hashed_password="$2b$04$x", is_active=True, is_superuser=True, is_instance_owner=True)
            session.add(owner)
            await session.commit()
            if not pending:
                return ""
            issued = await token_service.issue_token(session, AccountTokenPurpose.EMAIL_CHANGE, user_id=owner.id, email=NEW_EMAIL, ttl=timedelta(days=7), now=utcnow())
            await session.commit()
            return issued.token
    finally:
        await engine.dispose()


class Instance:
    """A managed instance as a data directory and its variables; ``run`` starts the command in a child."""

    def __init__(self, tmp_path: Path, *, pending: bool = True) -> None:
        self.data_dir = tmp_path / "data"
        self.database = self.data_dir / "sqlite" / "app.db"
        self.database.parent.mkdir(parents=True)
        self.old_token = asyncio.run(_build(self.database, pending=pending))
        self.env = {name: value for name, value in os.environ.items() if not name.startswith(("LIBREFOLIO_", "COVERAGE_"))}
        self.env.update(
            LIBREFOLIO_TEST_MODE="1",
            LIBREFOLIO_TEST_DATA_DIR=str(self.data_dir),
            LIBREFOLIO_DATA_DIR=str(tmp_path / "never-production"),
            LIBREFOLIO_PROFILE="managed",
            LIBREFOLIO_ADMIN_EMAIL=NEW_EMAIL,
            LIBREFOLIO_PUBLIC_URL=PUBLIC_URL,
            PYTHONUTF8="1",
        )

    def smtp(self, host: str, port: int) -> None:
        self.env.update(LIBREFOLIO_SMTP_HOST=host, LIBREFOLIO_SMTP_PORT=str(port), LIBREFOLIO_SMTP_TLS="none", LIBREFOLIO_SMTP_FROM="noreply@example.com")

    def run(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "dev.py", "user", "--test-db", "owner-link", *arguments]
        return subprocess.run(command, cwd=PROJECT_ROOT, env=self.env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=TIMEOUT_S, check=False)

    def tokens(self) -> list[tuple]:
        connection = sqlite3.connect(self.database)
        try:
            return connection.execute("SELECT token_hash, revoked_at IS NOT NULL, sent_at IS NOT NULL FROM account_tokens ORDER BY id").fetchall()
        finally:
            connection.close()


def _line(ran: subprocess.CompletedProcess[str]) -> dict[str, str]:
    """The one JSON line of standard output, with nothing before or after it."""
    assert ran.stdout.count("\n") == 1 and ran.stdout.endswith("\n"), f"one line on stdout: {ran.stdout!r}\n{ran.stderr}"
    return json.loads(ran.stdout)


def _says_no_secret(ran: subprocess.CompletedProcess[str], *tokens: str) -> None:
    said = (ran.stdout + ran.stderr).lower()
    for secret in (*tokens, "token=", "confirm-email-change", OLD_EMAIL, NEW_EMAIL):
        assert not secret or secret.lower() not in said, f"a stream holds {secret[:12]}…"


def test_sent_is_exit_0_and_the_owner_gets_a_link_that_works(tmp_path: Path) -> None:
    """The email leaves before the command ends: the old link revoked, the new one marked sent, its token only in the email."""
    print_section("OD-C6: user owner-link, sent")
    instance = Instance(tmp_path)
    with FakeSmtpServer() as mail:
        instance.smtp(mail.host, mail.port)
        ran = instance.run()
        received = list(mail.messages)
    assert (ran.returncode, _line(ran)) == (0, {"owner_link": "sent"}), ran.stderr
    assert [message.rcpt_tos for message in received] == [[NEW_EMAIL]]
    body = received[0].message.get_body(("plain",)).get_content()
    token = re.search(rf"{re.escape(PUBLIC_URL)}/confirm-email-change#token=(\S+)", body).group(1)
    assert instance.tokens() == [(hash_token(instance.old_token), 1, 0), (hash_token(token), 0, 1)]
    _says_no_secret(ran, instance.old_token, token)


@pytest.mark.parametrize(("refuse", "reason"), [("recipient", "recipient_refused"), ("server", "smtp_refused")])
def test_a_refusal_while_sending_is_exit_5(tmp_path: Path, refuse: str, reason: str) -> None:
    """The server refuses the address, or cannot be reached: the old link is revoked already, and the code says so."""
    print_section(f"OD-C6: user owner-link, {reason}")
    instance = Instance(tmp_path)
    if refuse == "recipient":
        with FakeSmtpServer(refuse_recipients=[NEW_EMAIL]) as mail:
            instance.smtp(mail.host, mail.port)
            ran = instance.run()
    else:
        with closed_port() as port:
            instance.smtp("127.0.0.1", port)
            ran = instance.run()
    assert (ran.returncode, _line(ran)) == (5, {"owner_link": "not_sent", "reason": reason}), ran.stderr
    assert [(revoked, sent) for _hash, revoked, sent in instance.tokens()] == [(1, 0), (0, 0)]
    _says_no_secret(ran, instance.old_token)


def test_a_check_that_fails_first_is_exit_3_and_touches_no_link(tmp_path: Path) -> None:
    """Email off: the old link still works."""
    instance = Instance(tmp_path)
    ran = instance.run()
    assert (ran.returncode, _line(ran)) == (3, {"owner_link": "not_sent", "reason": "email_off"}), ran.stderr
    assert instance.tokens() == [(hash_token(instance.old_token), 0, 0)]
    _says_no_secret(ran, instance.old_token)


def test_nothing_pending_is_exit_3(tmp_path: Path) -> None:
    ran = Instance(tmp_path, pending=False).run()
    assert (ran.returncode, _line(ran)) == (3, {"owner_link": "not_sent", "reason": "no_pending_link"}), ran.stderr


def test_an_unexpected_error_is_exit_1_with_its_line(tmp_path: Path) -> None:
    """A database that is no database: the line is written all the same, the cause's type on standard error, no address."""
    instance = Instance(tmp_path)
    instance.database.write_bytes(b"not a database" * 512)
    ran = instance.run()
    assert (ran.returncode, _line(ran)) == (1, {"owner_link": "not_sent", "reason": "internal_error"}), ran.stderr
    assert "DatabaseError" in ran.stderr, "the cause is said, by its type"
    _says_no_secret(ran, instance.old_token)


def test_a_usage_error_is_exit_2_without_a_line(tmp_path: Path) -> None:
    ran = Instance(tmp_path, pending=False).run("--unknown")
    assert (ran.returncode, ran.stdout) == (2, ""), ran.stdout


def test_an_error_that_quotes_the_link_is_said_by_its_type_only(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """The text of an unexpected exception may hold anything (SQL parameters, an address, a link): it is never written."""
    canary = f"{PUBLIC_URL}/confirm-email-change#token=canary {NEW_EMAIL}"

    async def broken() -> None:
        raise RuntimeError(canary) from ValueError(canary)

    monkeypatch.setattr(user_cli, "_resend_owner_link", broken)
    code = user_cli.cmd_owner_link()
    said = capsys.readouterr()
    assert code == 1 and json.loads(said.out) == {"owner_link": "not_sent", "reason": "internal_error"}
    assert "RuntimeError" in said.err and "canary" not in said.err and NEW_EMAIL not in said.err
