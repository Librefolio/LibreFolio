"""
The owner's account after a restore, with A's REAL function (workstream B, lot B5-1e). Selector: ``services backup-owner-real``.

``test_backup_owner.py`` plays ``assign_owner_and_send_reset`` with a fake behind ``owner._assign_owner``. Here nothing of
the chain is played but the mail: a real backup at the migration head (accounts, ``users.is_instance_owner``) is confirmed
from the app on the ``managed`` profile, applied and committed by the real lifecycle, and ``owner.assign_restored_owner``
calls the real ``instance_owner.assign_owner_and_send_reset`` on the restored database. The email goes to an outbox
(``instance_owner.send_email``, as A's ``test_owner_assignment.py`` fakes it) and the SMTP transport is a tripwire.

(a) The whole round: the chosen account is the owner (address, administrator, active, ``is_instance_owner``; the backup's
    password opens nothing; no other account marked); ONE live password-reset link exists (the planted one, dated in the
    future, is gone); the outbox got one email to the owner's address; ``owner_outcome`` is ``sent``; the link is in no
    place the restore writes or prints (``restore.json``, ``read_restore``, ``backup pending`` with and without ``--json``,
    the log).
(b) The email cannot go (the outbox raises, or SMTP is off): ``link_only``. The link is nowhere (OD-C6): not in the state
    file, ``read_restore``, the ``backup pending`` outputs, nor in any log line, A's included; A's one warning names
    ``user owner-link``, which sends a new link.
(c) The fail-closed round: another account holds the owner's address and the chosen one is a different account: the real
    function raises ``EMAIL_TAKEN``, recorded as ``error:EMAIL_TAKEN``; the guard's hook says so; the database is not changed
    by the refusal. Once the administrator frees the address, ``backup pending --recover owner`` (nobody serving) runs the
    real call again: exit 0, the owner assigned, the hook says ``None``.
(d) A crash between A's call and our record: the next start calls A again; the previous link is dead, ONE link is live, a
    second email goes, the outcome is recorded.
(e) Only the chosen id goes to A: the spy sees ``(user_id)`` and nothing else — no ``since``, no ``now`` — on a fresh session.
(f) ``user reassign-owner`` (request 161 of the cloud): when it works it also closes what the restore still waited for — a
    refusal, the next start's assignment, or nobody picked (``none``): the state records the account named and ``sent`` or
    ``link_only``, so the next start serves and calls A no more, and ``--recover`` offers nothing. A refused command, a
    restore already settled or not committed, and an instance without a restore leave the state as it was. It takes the
    owner's lock: held by another process, nothing changes. A state that cannot be written is said (exit not 0), and the
    command run again closes it.
(g) The account the restore chose is not in the database any more (request 161, point 1): ``--recover owner`` takes the one
    that holds the owner's address, and only that one — never the account a backup marks as its owner. The command picks and
    writes the account in the state, a start never does; ``owner_changed`` says it, and does not say «done». While the
    chosen account is there the choice stays. The username is said to a person at a terminal, never with ``--json``, in a
    pipe or in the log, which names no account by its id either.
(h) Nobody can be taken, refused or open without an owner (request 161, point 2): ``--recover new_owner`` creates the
    owner's account, an administrator with a password nobody knows, and closes the restore. Offered alone, exactly where the
    transaction would create it. Only the command does it: no start, no route. A person at a terminal reads the username and
    the address and types ``create``; a program says ``--yes``, and then nobody is named. Killed at any step and run again,
    there is one account, one owner and one live link.
(i) A second restore confirmed over one whose owner still has no account carries it inside its state: cancelled, rolled back
    or out of time, the first is there again as it was; meanwhile the guard reads through, and the instance never opens.
    Whoever asks about the second reads that it was undone.
(j) ``owner_email_confirmed`` of the hosting panel: nothing is said while a restore is under way or owes the owner their
    account; then False until the owner opens the link they received, then True.
(k) The password of the chosen account, proved when the owner confirmed (161-H2): the first start leaves it as it is, and
    gives and closes everything else as in (a). No link: ``password_kept`` is recorded, a notice without a link goes to the
    owner's address, and ``owner_email_confirmed`` is False until the owner uses a link «forgot password» sends, at once if
    they want. A notice that cannot go changes nothing. A command that gives the instance to an owner sends the link.

Pure: the data directory is under ``tmp_path`` (the helpers of ``test_backup_apply.py``), the restore is real, only the
mail is fake. No lane database, no server, no network.
"""

from __future__ import annotations

import ast
import asyncio
import errno
import hashlib
import importlib
import json
import os
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from fastapi import Response
from pydantic import SecretStr, create_model
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from structlog.testing import capture_logs

from backend.app.api.v1 import panel
from backend.app.api.v1.backup import panel_restore
from backend.app.api.v1.backup import restore as routes
from backend.app.services.accounts import auth_service, token_service, user_service
from backend.app.services.email import delivery, flows, smtp
from backend.app.services.email.messages import EmailContent
from backend.app.services.platform import admin_notices, restore_guard
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_services import test_session_version as sessions
from backend.test_scripts.test_utilities import test_backup_cli as cli
from backend.test_scripts.test_utilities import test_backup_cli_recover as recover
from backend.test_scripts.test_utilities.test_cli_output import assert_shape, last_message
from backend.test_scripts.test_utils import print_section, print_success
from scripts import backup_cli, backup_restart, user_cli

# The module fixtures of the restore tests, re-exported (autouse there, so here): the real databases and the checked copy,
# the configured data directory that must stay absent, the JWT secret, the boots cache, no inherited block.
databases = cases.databases
head_archive = cases.head_archive
checked = base.checked
configured_data_dir = cases.configured_data_dir
secret = sessions.secret
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block

INSTANCE_OWNER = "backend.app.services.accounts.instance_owner"
OWNER_MODULE = "backend.app.services.platform.instance_backup.owner"
#: The owner's address (the hoster's variable), distinctive.
OWNER_EMAIL = "owner.b51e@zq-real.example.com"
#: What the instance sends from and links to: an email that can go (A's ``test_owner_assignment.py`` uses the same pair).
SMTP_HOST = "smtp.zq-real.example.com"
SENDER_HEADER = "LibreFolio <noreply@example.com>"
PUBLIC_URL = "https://folio.zq-real.example.com:8443/app"
#: Variables a developer's shell may carry that the cases set themselves.
CLEAN_PREFIXES = ("LIBREFOLIO_ADMIN_", "LIBREFOLIO_SMTP_")
CLEAN_NAMES = ("LIBREFOLIO_PUBLIC_URL", "LIBREFOLIO_REGISTRATION", "LIBREFOLIO_MAX_USERS", "LIBREFOLIO_PROFILE")
#: The account the owner chooses, the one that holds the address (case c), and the planted token's date.
CHOSEN = base.ADA
FAR_FUTURE = datetime(2126, 1, 1, tzinfo=UTC)
#: The username the hosting provider asks for the owner (``LIBREFOLIO_ADMIN_USERNAME``), one no text says by chance.
WANTED = "zq_wanted_owner"


# =============================================================================
# The mail, played; everything else is real
# =============================================================================


@dataclass(frozen=True)
class SentEmail:
    content: EmailContent
    to: str
    user_id: int | None


@dataclass
class Outbox:
    """``instance_owner.send_email`` replaced: each attempt recorded, then ``failure`` raised when set."""

    attempts: list[SentEmail] = field(default_factory=list)
    failure: BaseException | None = None

    async def send_email(self, content: EmailContent, *, to: str, user_id: int | None = None) -> None:
        self.attempts.append(SentEmail(content=content, to=to, user_id=user_id))
        if self.failure is not None:
            raise self.failure

    def token_of(self, attempt: int = -1) -> str:
        """The token in the link of an email: what only the owner's mailbox should hold."""
        link = next(line.strip() for line in self.attempts[attempt].content.text.splitlines() if line.startswith("http"))
        return link.split("token=", 1)[1]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith(CLEAN_PREFIXES) or name in CLEAN_NAMES:
            monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def cheap_bcrypt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)


@pytest.fixture(autouse=True)
def private_owner_knowledge(monkeypatch: pytest.MonkeyPatch) -> None:
    """``note_recorded_owner`` keeps the owner's id for the life of a process: put back after every test."""
    if hasattr(user_service, "_recorded_owner"):
        monkeypatch.setattr(user_service, "_recorded_owner", user_service._recorded_owner)


@pytest.fixture(autouse=True)
def no_smtp_conversation(monkeypatch: pytest.MonkeyPatch) -> Any:
    attempts: list[str] = []

    def refuse(_server: object, message: object) -> None:
        attempts.append(type(message).__name__)
        raise AssertionError("a real-owner test reached the SMTP transport")

    monkeypatch.setattr(smtp, "deliver", refuse)
    yield attempts
    assert attempts == []


@pytest.fixture
def instance_owner() -> ModuleType:
    return importlib.import_module(INSTANCE_OWNER)


@pytest.fixture
def owner() -> ModuleType:
    return importlib.import_module(OWNER_MODULE)


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch, instance_owner: ModuleType) -> Outbox:
    box = Outbox()
    monkeypatch.setattr(instance_owner, "send_email", box.send_email)
    return box


def email_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    """The instance can send email and knows its public address."""
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", SMTP_HOST)
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", SENDER_HEADER)
    monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", PUBLIC_URL)
    assert delivery.email_config_state().usable, "barrier: the email configuration is usable"


# =============================================================================
# A real restore, up to the commit
# =============================================================================


@dataclass
class Restored:
    """A committed restore on the managed profile: the instance, the chosen account's id, the planted token's hash, and the
    password hash every account of the backup held."""

    instance: base.Instance
    chosen_id: int
    planted: str
    backup_hashes: dict[str, str]

    @property
    def root(self) -> Path:
        return self.instance.root

    @property
    def database(self) -> Path:
        return self.instance.root / DATABASE_ENTRY


def plant_reset(database: Path, user_id: int) -> str:
    """A live password-reset token of the chosen account, dated in the far future: whoever prepared the backup wrote it.
    Its hash."""

    def stored(moment: datetime) -> str:
        return moment.astimezone(UTC).replace(tzinfo=None).isoformat(sep=" ", timespec="microseconds")

    planted = hashlib.sha256(b"b51e-planted").hexdigest()
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute(
            "INSERT INTO account_tokens (purpose, token_hash, user_id, email, grants_admin, created_at, expires_at) VALUES ('password_reset', ?, ?, ?, 0, ?, ?)",
            (planted, user_id, "planted@other-instance.example.net", stored(FAR_FUTURE), stored(FAR_FUTURE + timedelta(days=1))),
        )
    return planted


def restored_instance(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, *, holder: str | None = None, proved: bool = False, in_the_copy: Callable[[Path], None] | None = None) -> Restored:
    """The backup's accounts given the backup's password, a planted reset token for the chosen account, the restore
    confirmed from the app naming the chosen account, applied and committed. ``holder``: the username of another account of
    the backup that holds the owner's address (the check's report, hand-made, still says none does). ``proved``: the owner
    typed that password too. ``in_the_copy``: what else the backup holds."""
    apply = base.apply_module()
    instance = base.owner_case(tmp_path, databases, checked, monkeypatch, profile="managed", owner_email=OWNER_EMAIL, candidates=[base.ADA, base.ZOE])
    copy_database = instance.copy / DATABASE_ENTRY
    if holder is not None:
        cases.execute(copy_database, f"UPDATE users SET email = '{OWNER_EMAIL}' WHERE username = '{holder}'")
    hashes = base.with_backup_passwords(copy_database)
    chosen_id = CHOSEN["user_id"]
    assert base.accounts_of(copy_database)[CHOSEN["username"]]["id"] == chosen_id, "precondition: the chosen account's id in the backup"
    assert base.OWNER_COLUMN in base.accounts_of(copy_database)[CHOSEN["username"]], "precondition: the backup is at the head, with A's is_instance_owner column"
    planted = plant_reset(copy_database, chosen_id)
    base.link_to_providers(copy_database)
    if in_the_copy is not None:
        in_the_copy(copy_database)
    typed = {"owner_password": apply.OwnerPassword(value=SecretStr(base.BACKUP_PASSWORD), by_the_owner=True, counted=lambda verify: verify())} if proved else {}
    state, _events = base.committed_after(apply, instance, owner_user_id=chosen_id, **typed)
    assert (state.status, state.owner_user_id, state.owner_outcome) == ("committed", chosen_id, None), f"precondition: committed, the owner chosen, nothing recorded yet: {state}"
    assert state.owner_password_proved is proved, f"precondition: the password proved, or not: {state}"
    return Restored(instance=instance, chosen_id=chosen_id, planted=planted, backup_hashes=hashes)


def run(coroutine: Any) -> Any:
    return asyncio.run(coroutine)


def step(owner: ModuleType, restored: Restored) -> tuple[Any, list[dict[str, Any]]]:
    """``assign_restored_owner`` on the restored data, what it returned and what was logged."""
    with capture_logs() as events:
        returned = run(owner.assign_restored_owner(restored.root))
    return returned, list(events)


# =============================================================================
# What the database and the files say
# =============================================================================


def user_row(database: Path, user_id: int) -> dict[str, Any]:
    with closing(cases.read_only(database)) as conn:
        cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, cursor.fetchone(), strict=True))


def reset_links(database: Path, user_id: int) -> list[tuple[str, str | None, str | None, str | None]]:
    """The ``password_reset`` rows of an account: (token_hash, email, consumed_at, revoked_at), by id. A row is told by its
    hash, not its id: the table reuses the id of a row that was deleted."""
    return cases.rows_of(database, f"SELECT token_hash, email, consumed_at, revoked_at FROM account_tokens WHERE purpose = 'password_reset' AND user_id = {user_id} ORDER BY id")


def owners(database: Path) -> list[int]:
    return [row[0] for row in cases.rows_of(database, "SELECT id FROM users WHERE is_instance_owner = 1 ORDER BY id")]


def snapshot(database: Path) -> dict[str, list[tuple]]:
    return {table: cases.rows_of(database, f"SELECT * FROM {table} ORDER BY 1") for table in ("users", "account_tokens", "user_identities")}


def assert_the_owner(restored: Restored) -> None:
    """The chosen account holds the owner's role; the backup's password opens nothing; nobody else is the owner."""
    row = user_row(restored.database, restored.chosen_id)
    assert (row["email"], row["is_superuser"], row["is_active"], row["is_instance_owner"]) == (OWNER_EMAIL, 1, 1, 1), f"the owner's address, an active administrator, the instance owner: {row['email']}, {row['is_superuser']}, {row['is_active']}, {row['is_instance_owner']}"
    assert row["hashed_password"] != restored.backup_hashes[CHOSEN["username"]], "the backup's hash is gone"
    assert not auth_service.verify_password(base.BACKUP_PASSWORD, row["hashed_password"]), "the backup's password opens nothing"
    assert owners(restored.database) == [restored.chosen_id], f"the chosen account is the only owner: {owners(restored.database)}"
    linked = base.links_of(restored.database)
    assert linked == {name: set() if name == CHOSEN["username"] else set(base.PROVIDERS) for name in linked}, f"OD-R: no person of a provider opens the chosen account, the others keep their links: {linked}"


def assert_one_live_link(restored: Restored) -> str:
    """ONE password-reset row for the chosen account, live, marked with the owner's address; the planted one is gone. Its hash."""
    rows = reset_links(restored.database, restored.chosen_id)
    assert len(rows) == 1, f"one password-reset link: {rows}"
    link_hash, email, consumed_at, revoked_at = rows[0]
    assert link_hash != restored.planted and (email, consumed_at, revoked_at) == (OWNER_EMAIL, None, None), f"the planted link is gone, the new one is live and marked with the owner's address: {rows}"
    return link_hash


def state_text(root: Path) -> str:
    return base.state_file(root).read_text(encoding="utf-8")


def assert_no_secret_where_we_write(restored: Restored, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, *secrets: str) -> None:
    """Neither ``secrets`` (a token, the path of a link) nor any link is in what the restore writes or prints: ``restore.json``,
    what ``read_restore`` reads, ``backup pending`` and ``backup pending --json``."""
    cli.point_at(monkeypatch, restored.root)
    human = recover.go(capsys, "pending")
    machine = recover.go(capsys, "pending", "--json")
    read = repr(base.apply_module().read_restore(restored.root).model_dump())
    places = {"restore.json": state_text(restored.root), "read_restore": read, "pending": human.out + human.err, "pending --json": machine.out + machine.err}
    assert (human.code, machine.code) == (0, 0), f"pending reads: {human.code}, {machine.code}"
    shown = [(place, secret) for place, text in places.items() for secret in (*secrets, "reset-password", "owner_reset_path") if secret and secret in text]
    assert shown == [], f"a secret in what the restore writes or prints: {shown}"


def not_sent_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A's line about an email that did not go, for ``link_only``."""
    return [event for event in events if event.get("log_level") == "warning" and "user owner-link" in str(event.get("event"))]


def spied_tokens(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The plaintext of every token issued from here on: with the email off, only a spy can know it."""
    tokens: list[str] = []
    real = token_service.issue_token

    async def spied(*args: Any, **keywords: Any) -> Any:
        issued = await real(*args, **keywords)
        tokens.append(issued.token)
        return issued

    monkeypatch.setattr(token_service, "issue_token", spied)
    return tokens


def secret_in(events: list[dict[str, Any]], token: str) -> list[dict[str, Any]]:
    return [event for event in events if token in repr(event)]


# =============================================================================
# (a) The whole round, the email goes
# =============================================================================


def test_the_real_round_makes_the_chosen_account_the_owner_and_emails_one_link(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(a) B5-1e: a restore from the app on the managed profile, committed; the real function then gives the chosen account
    the owner's address, administrator, active, the instance-owner mark; its password opens nothing; ONE reset link is live
    (the planted one, dated in the future, is gone) and goes by email to the owner's address; ``sent`` is recorded; the token
    is in the email only: no state file, no ``read_restore``, no ``pending`` output, no log line holds it."""
    print_section("(a) B5-1e the real round: sent")
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    returned, events = step(owner, restored)
    assert returned is not None and (returned.status, returned.owner_user_id, returned.owner_outcome) == ("committed", restored.chosen_id, "sent"), f"the step recorded sent: {returned}"
    assert_the_owner(restored)
    assert_one_live_link(restored)
    assert [(mail.to, mail.user_id, mail.content.kind) for mail in outbox.attempts] == [(OWNER_EMAIL, restored.chosen_id, "password_reset")], f"one email, to the owner's address: {outbox.attempts}"
    token = outbox.token_of()
    assert secret_in(events, token) == [], f"the link is in no log line when the email went: {secret_in(events, token)}"
    assert base.apply_module().read_restore(restored.root).owner_outcome == "sent"
    assert base.apply_module().owner_assignment_problem(restored.root) is None, "nothing keeps the owner out"
    assert_no_secret_where_we_write(restored, capsys, monkeypatch, token)
    print_success("sent: the owner, one link, no secret")


# =============================================================================
# (b) The whole round, the email cannot go
# =============================================================================


@pytest.mark.parametrize("why", ["the-outbox-raises", "smtp-is-off"])
def test_the_real_round_without_email_records_link_only_and_writes_the_link_nowhere(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, why):
    """(b) B5-1e: the email cannot go (the transport raises, or SMTP is not configured): ``link_only`` is recorded. The link
    is in no log line, not in ``restore.json``, ``read_restore``, nor the outputs of ``backup pending``; A's one warning says
    how to send a new one."""
    print_section(f"(b) B5-1e the real round: link_only ({why})")
    if why == "the-outbox-raises":
        email_ready(monkeypatch)
        outbox.failure = RuntimeError("b51e smtp down")
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    tokens = spied_tokens(monkeypatch)
    returned, events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "link_only", f"the step recorded link_only: {returned}"
    assert_the_owner(restored)
    assert_one_live_link(restored)
    assert len(not_sent_events(events)) == 1, f"one warning names the way out: {[event.get('event') for event in events]}"
    assert len(tokens) == 1, "barrier: one link issued"
    shown = secret_in(events, tokens[0]) + secret_in(events, "reset-password")
    assert shown == [], f"the link is in no log line: {[event.get('event') for event in shown]}"
    assert base.apply_module().read_restore(restored.root).owner_outcome == "link_only"
    assert_no_secret_where_we_write(restored, capsys, monkeypatch, tokens[0])
    print_success(f"link_only ({why}): the link nowhere")


# =============================================================================
# (c) The fail-closed round
# =============================================================================


def test_another_account_holding_the_address_fails_closed_and_the_recover_command_finishes_the_job(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(c) B5-1e: the backup's zoe holds the owner's address and the chosen account is another one (the report, written by
    hand, says nobody does). The real function raises ``EMAIL_TAKEN``: ``error:EMAIL_TAKEN`` is recorded, the guard's hook
    says so, and the refusal changed nothing in the database. The administrator frees the address; ``backup pending --recover
    owner`` (nobody serving) runs the real call again: exit 0, the owner assigned, the hook says ``None``."""
    print_section("(c) B5-1e fail closed, then --recover owner")
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder="zoe_admin")
    apply = base.apply_module()
    before = snapshot(restored.database)
    returned, _events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "error:EMAIL_TAKEN", f"the refusal recorded: {returned}"
    assert apply.read_restore(restored.root).owner_outcome == "error:EMAIL_TAKEN"
    assert apply.owner_assignment_problem(restored.root) == "EMAIL_TAKEN", "the guard keeps serving nothing"
    assert snapshot(restored.database) == before, "the refusal changed nothing in the database"
    assert outbox.attempts == [], "no email went"
    # The administrator fixes the cause: the other account no longer holds the address.
    cases.execute(restored.database, "UPDATE users SET email = 'zoe.freed.b51e@example.com' WHERE username = 'zoe_admin'")
    cli.point_at(monkeypatch, restored.root)
    ran = recover.go(capsys, "pending", "--recover", "owner")
    assert ran.code == 0, f"--recover owner: exit 0, not {ran.code}\n{ran.out}{ran.err}"
    assert apply.read_restore(restored.root).owner_outcome in ("sent", "link_only"), f"the new outcome recorded: {apply.read_restore(restored.root).owner_outcome}"
    assert apply.owner_assignment_problem(restored.root) is None, "nothing keeps the owner out any more"
    assert_the_owner(restored)
    assert_one_live_link(restored)
    assert [mail.to for mail in outbox.attempts] == [OWNER_EMAIL], f"one email, to the owner: {outbox.attempts}"
    assert outbox.token_of() not in ran.out + ran.err + state_text(restored.root), "the link is not in the command's output nor the state"
    print_success("EMAIL_TAKEN, then --recover owner: the owner")


# =============================================================================
# (d) After a crash between the call and the record
# =============================================================================


def test_after_a_crash_between_the_call_and_the_record_the_next_start_calls_again(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(d) B5-1e: A's call happened but the record did not (``record_owner_outcome`` fails once): nothing is recorded and
    the owner stays pending; the next start calls A again: the old link is dead (its row gone), ONE link is live, a second
    email goes, ``sent`` is recorded, the chosen account is still the owner."""
    print_section("(d) B5-1e crash between the call and the record")
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    apply = base.apply_module()
    real_record = apply.record_owner_outcome
    failed: list[str] = []

    def crashes_once(*args: Any, **kwargs: Any) -> Any:
        if not failed:
            failed.append("once")
            raise OSError("b51e the record could not be written")
        return real_record(*args, **kwargs)

    monkeypatch.setattr(apply, "record_owner_outcome", crashes_once)
    first, _events = step(owner, restored)
    assert first is None and failed == ["once"], f"the record failed, the step went on without it: {first}, {failed}"
    assert apply.read_restore(restored.root).owner_outcome is None, "nothing recorded: the owner is pending"
    assert apply.owner_assignment_problem(restored.root) == "pending"
    assert len(outbox.attempts) == 1, "the first call sent its email"
    first_token = outbox.token_of(0)
    first_link = assert_one_live_link(restored)
    second, _events = step(owner, restored)
    assert second is not None and second.owner_outcome == "sent", f"the next start records what A answered: {second}"
    assert len(outbox.attempts) == 2 and outbox.token_of(1) != first_token, f"a second email with a new link: {len(outbox.attempts)}"
    second_link = assert_one_live_link(restored)
    assert second_link != first_link, "the first link died: its row is gone, a new one is live"
    assert_the_owner(restored)
    assert apply.owner_assignment_problem(restored.root) is None
    print_success("crash: called again, one live link, the owner")


# =============================================================================
# (f) user reassign-owner closes what the restore still waited for
# =============================================================================

#: The account ``user reassign-owner`` names here: not the one the restore chose. It holds the owner's address where the
#: chosen one was refused for it.
NAMED = base.ZOE


def with_outcome(restored: Restored, *, user_id: int | None, outcome: str | None) -> None:
    """``restore.json`` with this account and this outcome, the rest as the commit left it."""
    path = base.state_file(restored.root)
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "owner_user_id": user_id, "owner_outcome": outcome}), encoding="utf-8")


def reassign(restored: Restored, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], username: str = NAMED["username"]) -> tuple[bool, str]:
    """``dev.py user reassign-owner <username>`` on the restored instance, in this process: its answer (True: exit 0) and
    what it printed, which reads as the other commands do (but the one line of A's refusal, older than that rule)."""
    cli.point_at(monkeypatch, restored.root)
    engine = create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)
    monkeypatch.setattr(user_cli, "get_async_engine", lambda: engine)
    capsys.readouterr()
    answer = run(user_cli.cmd_reassign_owner(username))
    printed = capsys.readouterr().out
    if len(printed.splitlines()) > 1:
        assert_shape(printed.rstrip().splitlines())
    return answer, printed


def left_open(restored: Restored, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    """What ``backup pending --json`` says of the owner."""
    cli.point_at(monkeypatch, restored.root)
    line = recover.the_line(recover.go(capsys, "pending", "--json"))
    return {key: line[key] for key in ("reason", "choices", "owner_refusal")}


NOTHING_LEFT = {"reason": None, "choices": [], "owner_refusal": None}


@pytest.mark.parametrize(
    ("chosen", "outcome", "closed"),
    [
        pytest.param(True, "error:EMAIL_TAKEN", True, id="refused"),
        pytest.param(True, None, True, id="waiting-for-the-next-start"),
        pytest.param(False, "none", False, id="nobody-picked"),
    ],
)
def test_reassign_owner_closes_what_the_restore_still_waited_for(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, chosen, outcome, closed):
    """(f) The state records the account named and ``sent``; the guard's hook says nothing is left; ``pending --json`` offers
    nothing; the next start calls A no more, so the owner just named stays; ``--recover owner`` finds nothing to do. The
    command says to restart only where the instance was closed."""
    print_section(f"(f) reassign-owner after {outcome}")
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    apply = base.apply_module()
    with_outcome(restored, user_id=restored.chosen_id if chosen else None, outcome=outcome)
    assert (apply.owner_assignment_problem(restored.root) is not None) is closed, "barrier: closed, or open without an owner"
    answer, printed = reassign(restored, monkeypatch, capsys)
    state = apply.read_restore(restored.root)
    assert answer is True and printed.startswith(f"✅ '{NAMED['username']}' now owns this instance\n"), printed
    assert (state.owner_user_id, state.owner_outcome) == (NAMED["user_id"], "sent"), f"the state records what was done: {state.owner_user_id}, {state.owner_outcome}"
    assert apply.owner_assignment_problem(restored.root) is None, "the next start serves"
    assert left_open(restored, monkeypatch, capsys) == NOTHING_LEFT
    assert ("Restart LibreFolio" in printed) is closed, f"a restart is needed only where the instance was closed: {printed}"
    returned, _events = step(owner, restored)
    assert returned is None and len(outbox.attempts) == 1, "the next start calls A no more"
    assert owners(restored.database) == [NAMED["user_id"]], "the account named stays the owner"
    again = recover.go(capsys, "pending", "--recover", "owner")
    assert again.code == 4 and owners(restored.database) == [NAMED["user_id"]], f"nothing left to recover: {again.out}"
    print_success("closed")


def test_reassign_owner_without_email_closes_the_restore_with_link_only(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(f) The email cannot go: the account is the owner's all the same, and ``link_only`` is what the state records. The
    command names both things left to do, the restart and the link."""
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")
    answer, printed = reassign(restored, monkeypatch, capsys)
    state = base.apply_module().read_restore(restored.root)
    assert (answer, state.owner_user_id, state.owner_outcome) == (True, NAMED["user_id"], "link_only"), printed
    assert "Restart LibreFolio" in printed and printed.rstrip().endswith("\n      ./dev.py user owner-link"), printed
    print_success("link_only")


@pytest.mark.parametrize("outcome", ["error:EMAIL_TAKEN", None, "none"])
def test_a_refused_reassign_owner_leaves_the_restore_as_it_was(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome):
    """(f) The account named is refused (another one holds the address): not a byte of the state changes, nobody is the
    owner more than before, no email."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=None if outcome == "none" else restored.chosen_id, outcome=outcome)
    before, data = state_text(restored.root), snapshot(restored.database)
    answer, printed = reassign(restored, monkeypatch, capsys, CHOSEN["username"])
    assert answer is False and printed.startswith("❌"), printed
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success(f"{outcome}: untouched")


@pytest.mark.parametrize(
    "fields",
    [
        pytest.param({"owner_outcome": "sent"}, id="sent"),
        pytest.param({"owner_outcome": "link_only"}, id="link_only"),
        pytest.param({"owner_outcome": "kept"}, id="kept"),
        pytest.param({"owner_user_id": None}, id="no-owner-was-asked-for"),
        pytest.param({"status": "applied", "finished_at": None}, id="not-committed"),
    ],
)
def test_reassign_owner_does_not_touch_a_restore_with_nothing_to_close(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, fields):
    """(f) The state tells what the restore did: once that is settled, or before the commit, a later change of owner is not
    its business. The command works as ever."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    path = base.state_file(restored.root)
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **fields}), encoding="utf-8")
    before = state_text(restored.root)
    answer, printed = reassign(restored, monkeypatch, capsys)
    assert answer is True and "Restart" not in printed, printed
    assert state_text(restored.root) == before and owners(restored.database) == [NAMED["user_id"]]
    print_success("untouched")


def test_reassign_owner_waits_its_turn_while_another_process_sets_the_owner(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(f) A start is giving the owner their account (it holds ``owner.lock``): the command changes nothing, says so and
    says what to do; run again when that is over, it works."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")
    before, data = state_text(restored.root), snapshot(restored.database)
    with recover.owner_lock_held(restored.root):
        answer, printed = reassign(restored, monkeypatch, capsys)
    assert answer is False and "(restore_in_use)" in printed.splitlines()[0] and "👉" in printed, printed
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    assert reassign(restored, monkeypatch, capsys)[0] is True, "then it works"
    print_success("one at a time")


def test_reassign_owner_says_when_the_restore_cannot_be_written(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(f) Something keeps the command from the restore's own folder (here a folder in the place of ``owner.lock``): nothing
    changes, and it asks to remove the cause; nobody else is setting the owner, so it is no ``restore_in_use``."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")
    lock = base.apply_module().restore_dir(restored.root) / "owner.lock"
    lock.unlink(missing_ok=True)
    lock.mkdir()
    before, data = state_text(restored.root), snapshot(restored.database)
    answer, printed = reassign(restored, monkeypatch, capsys)
    first = printed.splitlines()[0]
    assert answer is False and first.startswith("❌ Nothing changed") and "Is a directory" in first and "👉" in printed, printed
    assert "restore_in_use" not in printed and "Once that is over" not in printed, f"nothing to wait for: {printed}"
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    lock.rmdir()
    assert reassign(restored, monkeypatch, capsys)[0] is True, "then it works"
    print_success("the cause, not a wait")


def test_a_reassign_owner_the_state_could_not_record_says_so_and_run_again_closes_it(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(f) The account is given, then the state cannot be written (or the command dies there): not a success, the instance
    is still closed, and the command run again finishes the job on the same account."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    apply = base.apply_module()
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")

    def full(*_args: Any) -> None:
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as broken:
        broken.setattr(apply, "_write_state", full)
        answer, printed = reassign(restored, broken, capsys)
    assert answer is False and printed.startswith("⚠️") and "No space left on device" in printed and "👉" in printed, printed
    assert owners(restored.database) == [NAMED["user_id"]], "the account was given"
    assert apply.owner_assignment_problem(restored.root) == "EMAIL_TAKEN", "the restore still waits"
    answer, printed = reassign(restored, monkeypatch, capsys)
    assert answer is True and apply.owner_assignment_problem(restored.root) is None, printed
    assert owners(restored.database) == [NAMED["user_id"]] and len([row for row in reset_links(restored.database, NAMED["user_id"]) if row[3] is None]) == 1, "one owner, one live link"
    print_success("said, then closed")


def test_reassign_owner_started_as_root_runs_as_the_owner_of_the_data(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(f) It writes the state of the restore, which only its owner reads: written by root, the server could not read it
    and would serve nothing. So it switches user first, as ``dev.py backup`` does; when it cannot, nothing changes."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")
    before, data = state_text(restored.root), snapshot(restored.database)
    asked: list[Path] = []
    monkeypatch.setattr(backup_cli, "_drop_root_privileges", lambda data_dir: asked.append(data_dir) or "cannot switch to the owner of the data")
    answer, printed = reassign(restored, monkeypatch, capsys)
    assert answer is False and asked == [restored.root.resolve()] and "cannot switch" in printed, printed
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("never as root")


# =============================================================================
# (g) The account the restore chose is gone: --recover owner picks again
# =============================================================================


def gone(restored: Restored) -> None:
    """The chosen account deleted from the restored database, as a command on the server does."""
    cases.execute(restored.database, f"DELETE FROM users WHERE id = {restored.chosen_id}")


def nobody_there(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, *, outcome: str, named: bool = True, holder: str | None = None) -> Restored:
    """The chosen account is gone, and the restore recorded ``outcome``; ``named``: whether its state names that account."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=holder)
    gone(restored)
    with_outcome(restored, user_id=restored.chosen_id if named else None, outcome=outcome)
    monkeypatch.setenv("LIBREFOLIO_ADMIN_USERNAME", WANTED)
    cli.point_at(monkeypatch, restored.root)
    return restored


def refused(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, *, code: str = "USER_NOT_FOUND", holder: str | None = None) -> Restored:
    """A closed instance: the chosen account is gone and the restore recorded ``error:<code>``."""
    return nobody_there(tmp_path, databases, checked, monkeypatch, outcome=f"error:{code}", holder=holder)


def recover_with(capsys: pytest.CaptureFixture[str], choice: str, *options: str) -> tuple[recover.Ran, list[dict[str, Any]]]:
    """``backup pending --recover <choice>``, and every line it logged at any level."""
    with capture_logs() as events:
        ran = recover.go(capsys, "pending", *options, "--recover", choice)
    return ran, list(events)


def recover_owner(capsys: pytest.CaptureFixture[str], *options: str) -> tuple[recover.Ran, list[dict[str, Any]]]:
    return recover_with(capsys, "owner", *options)


def names_nobody(text: str, events: list[dict[str, Any]]) -> None:
    """Neither a username nor an address in ``text`` or in the log, and no account's id in the log."""
    assert events, "barrier: the command logged"
    logged = [event for event in events if {"user_id", "username", "email", "owner_id", "account_id"} & set(event)]
    assert logged == [], f"a line of the log names an account: {logged}"
    said = [name for name in (CHOSEN["username"], NAMED["username"], OWNER_EMAIL, WANTED) if name in text or name in repr(events)]
    assert said == [], f"an account named: {said}\n{text}\n{events}"


@pytest.mark.parametrize("code", ["USER_NOT_FOUND", "EMAIL_TAKEN"])
def test_with_the_chosen_account_gone_recover_owner_takes_the_one_with_the_owner_s_address(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, code):
    """(g) Exit 0 at the first run, whatever the refusal recorded: zoe, who holds the address, is the only owner and the one
    in the state; ``owner_changed``; the line and the log name nobody."""
    print_section(f"(g) the chosen account is gone, {code}")
    restored = refused(tmp_path, databases, checked, monkeypatch, code=code, holder=NAMED["username"])
    apply = base.apply_module()
    ran, events = recover_owner(capsys, "--json")
    line = recover.the_line(ran)
    state = apply.read_restore(restored.root)
    assert (ran.code, state.owner_user_id, state.owner_outcome) == (0, NAMED["user_id"], "sent"), f"zoe takes the place: exit {ran.code}, {state.owner_user_id}, {state.owner_outcome}\n{ran.err}"
    assert {key: line.get(key) for key in ("reason", "choices", "owner_refusal", "owner_changed", "owner_link")} == {**NOTHING_LEFT, "owner_changed": True, "owner_link": "sent"}, line
    assert owners(restored.database) == [NAMED["user_id"]] and apply.owner_assignment_problem(restored.root) is None, "one owner, the next start serves"
    assert [mail.to for mail in outbox.attempts] == [OWNER_EMAIL], "one email, to the owner's address"
    names_nobody(ran.out + ran.err, events)
    print_success("zoe is the owner")


@pytest.mark.parametrize("terminal", [True, False], ids=["terminal", "pipe"])
def test_recover_owner_names_the_account_it_took_only_to_a_person_at_a_terminal(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, terminal):
    """(g) A person sees who becomes the owner, as the report of a restore shows it. Sent to a file or a pipe the same line
    says that it is another account, and names nobody."""
    refused(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    monkeypatch.setattr("sys.stdout.isatty", lambda: terminal, raising=False)
    ran, events = recover_owner(capsys)
    assert ran.code == 0 and sum(line.startswith("ℹ️") for line in ran.lines) == 1, f"said once: {ran.out}"
    assert (f"'{NAMED['username']}'" in ran.out) is terminal, f"named to a person only: {ran.out}"
    names_nobody("" if terminal else ran.out, events)
    print_success("said")


def test_the_account_a_backup_marks_as_its_owner_is_never_taken(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) The chosen account is gone and nobody holds the owner's address, but the backup marked zoe as its owner: by rule
    nobody takes a colleague's address and password away. Refused as before, zoe exactly as she was; the state still names
    the restore's choice, so the instance stays closed, and what is offered then is a new account."""
    restored = refused(tmp_path, databases, checked, monkeypatch, code="EMAIL_TAKEN")
    cases.execute(restored.database, f"UPDATE users SET is_instance_owner = 1 WHERE id = {NAMED['user_id']}")
    data = snapshot(restored.database)
    ran, _events = recover_owner(capsys, "--json")
    line = recover.the_line(ran)
    state = base.apply_module().read_restore(restored.root)
    assert (ran.code, line["error"], line["owner_refusal"], line.get("owner_changed", "<missing>")) == (5, "owner_assignment_failed", "user_not_found", False), line
    assert (state.owner_user_id, state.owner_outcome) == (restored.chosen_id, "error:USER_NOT_FOUND"), "the restore's choice stays"
    assert base.apply_module().owner_assignment_problem(restored.root) == "USER_NOT_FOUND", "the instance stays closed"
    assert (snapshot(restored.database), outbox.attempts) == (data, []), "not a row changed, no email"
    assert line["choices"] == ["new_owner"], line
    print_success("the mark takes nobody")


def test_while_the_chosen_account_is_there_the_choice_stays(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) Another account holds the address, but the one the restore chose is there: no account takes its place, the
    refusal is the same and not a row changes."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with_outcome(restored, user_id=restored.chosen_id, outcome="error:EMAIL_TAKEN")
    cli.point_at(monkeypatch, restored.root)
    before, data = json.loads(state_text(restored.root)), snapshot(restored.database)
    ran, _events = recover_owner(capsys, "--json")
    assert (ran.code, recover.the_line(ran)["owner_refusal"], recover.the_line(ran).get("owner_changed", "<missing>")) == (5, "email_taken", False), ran.out
    assert (json.loads(state_text(restored.root)), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("the choice stays")


def test_an_address_that_is_an_old_username_is_said_until_it_is_freed(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) Nobody holds the address, but an account from before that rule has it as its username: ``email_taken``, so the
    operator knows what to free, and the same word at every run. Freed, the word is the true one: nobody is there to take,
    and a new account is offered."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    cases.execute(restored.database, f"UPDATE users SET username = '{OWNER_EMAIL.upper()}' WHERE id = {NAMED['user_id']}")
    data = snapshot(restored.database)
    for turn in ("first", "second"):
        ran, _events = recover_owner(capsys, "--json")
        assert (ran.code, recover.the_line(ran)["owner_refusal"]) == (5, "email_taken"), f"the {turn} run: {ran.out}"
    assert snapshot(restored.database) == data, "nothing changed"
    cases.execute(restored.database, f"UPDATE users SET username = 'zoe_renamed' WHERE id = {NAMED['user_id']}")
    ran, _events = recover_owner(capsys, "--json")
    assert (ran.code, recover.the_line(ran)["owner_refusal"], recover.the_line(ran)["choices"]) == (5, "user_not_found", ["new_owner"]), f"freed: {ran.out}"
    print_success("said, then freed")


def test_no_start_ever_picks_another_account(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) Only the command picks. An account that holds the address is there to take, and three starts in a row leave the
    state and the database byte for byte as they were, and call nobody."""
    restored = refused(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    before, data = state_text(restored.root), snapshot(restored.database)
    for _turn in range(3):
        returned, _events = step(owner, restored)
        assert returned is None
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("three starts, nothing")


def test_with_the_server_on_the_command_picks_and_the_next_start_gives(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) A server serves: the command writes the other account in the state and gives nothing, so the word is ``pending``
    with ``owner_changed`` already true. The next start gives it to that account."""
    restored = refused(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    data = snapshot(restored.database)
    with recover.serving(restored.root):
        ran, _events = recover_owner(capsys, "--json")
    line = recover.the_line(ran)
    state = base.apply_module().read_restore(restored.root)
    assert (ran.code, state.owner_user_id, state.owner_outcome) == (0, NAMED["user_id"], None), f"written in the state: {state.owner_user_id}, {state.owner_outcome}"
    assert (line["owner_refusal"], line.get("owner_changed", "<missing>"), line.get("owner_link", "<absent>")) == ("pending", True, "<absent>"), line
    assert snapshot(restored.database) == data, "nothing given yet"
    returned, _events = step(owner, restored)
    assert returned.owner_outcome == "sent" and owners(restored.database) == [NAMED["user_id"]], "the start gives it"
    print_success("picked, then given")


def test_owner_changed_does_not_say_that_the_work_is_done(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(g) Picked with the server on, then the start refuses the account it finds (the address became another's username):
    closed, ``owner`` offered, and ``owner_changed`` true all the same. Done is ``reason`` and ``owner_refusal`` both null."""
    restored = refused(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"])
    with recover.serving(restored.root):
        assert recover_owner(capsys, "--json")[0].code == 0, "barrier: picked"
    cases.execute(restored.database, f"UPDATE users SET username = '{OWNER_EMAIL}' WHERE id = {base.BOB_ID}")
    step(owner, restored)
    line = recover.the_line(recover.go(capsys, "pending", "--json"))
    assert {key: line.get(key) for key in ("reason", "choices", "owner_refusal", "owner_changed")} == {"reason": "owner_assignment", "choices": ["owner"], "owner_refusal": "email_taken", "owner_changed": True}, line
    print_success("changed, not done")


@pytest.mark.parametrize(("username", "changed"), [(NAMED["username"], True), (CHOSEN["username"], False)], ids=["another-account", "the-same-account"])
def test_reassign_owner_says_whether_the_account_is_the_restore_s_choice(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, username, changed):
    """(g) ``user reassign-owner`` while the restore waits for its owner: ``owner_changed`` only when it names another
    account than the one chosen. Confirming the restore wrote ``false``."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=username if changed else None)
    assert json.loads(state_text(restored.root)).get("owner_changed", "<missing>") is False, "a new restore starts from false"
    assert reassign(restored, monkeypatch, capsys, username)[0] is True
    line = recover.the_line(recover.go(capsys, "pending", "--json"))
    assert line.get("owner_changed", "<missing>") is changed, line
    print_success(f"{changed}")


# =============================================================================
# (h) Nobody can be taken: --recover new_owner creates the owner's account
# =============================================================================

#: The states where nobody is the owner and nobody can be taken: what the restore recorded, whether it names an account,
#: and whether the instance is closed.
NOBODY = [
    pytest.param("error:USER_NOT_FOUND", True, True, id="refused"),
    pytest.param("none", False, False, id="nobody-picked"),
    pytest.param("sent", True, False, id="the-owner-was-deleted-later"),
]
WAYS = {True: "owner_assignment", False: None}


class Killed(BaseException):
    """The process dies here: nothing of the command runs after it."""


def new_owner(capsys: pytest.CaptureFixture[str], *options: str) -> tuple[recover.Ran, list[dict[str, Any]]]:
    """``backup pending --recover new_owner``; as a program runs it unless ``options`` say otherwise."""
    return recover_with(capsys, "new_owner", *(options or ("--yes", "--json")))


def everything_else(database: Path, new_id: int | None) -> dict[str, list[tuple]]:
    """Every row of every table, but the account ``new_id`` and its tokens: what no command may touch."""
    kept: dict[str, list[tuple]] = {}
    for (table,) in cases.rows_of(database, "SELECT name FROM sqlite_master WHERE type = 'table' AND name != 'sqlite_sequence' ORDER BY name"):
        but = {"users": "id", "account_tokens": "user_id"}.get(table)
        kept[table] = cases.rows_of(database, f'SELECT * FROM "{table}"' + (f" WHERE {but} IS NOT {new_id or 0}" if but else "") + " ORDER BY 1")
    return kept


def with_the_address(database: Path) -> list[int]:
    return [row[0] for row in cases.rows_of(database, f"SELECT id FROM users WHERE lower(email) = '{OWNER_EMAIL.lower()}' OR lower(username) = '{OWNER_EMAIL.lower()}'")]


def assert_one_new_owner(restored: Restored) -> int:
    """One account has the owner's address, it alone is the owner, and one link of its opens it. Its id."""
    found = with_the_address(restored.database)
    assert len(found) == 1 and owners(restored.database) == found, f"one account, the only owner: {found}, {owners(restored.database)}"
    live = [row for row in reset_links(restored.database, found[0]) if row[2] is None and row[3] is None]
    assert len(live) == 1 and live[0][1] == OWNER_EMAIL, f"one live link, for the owner's address: {live}"
    return found[0]


def at_a_terminal(monkeypatch: pytest.MonkeyPatch, answer: str | None) -> list[str]:
    """A person at a terminal who types ``answer`` (``None``: end of input). The questions asked, each with nothing after it."""
    asked: list[str] = []

    def typed(prompt: str = "") -> str:
        asked.append(prompt)
        if answer is None:
            raise EOFError
        return answer

    monkeypatch.setattr("builtins.input", typed)
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True, raising=False)
    return asked


@pytest.mark.parametrize(("outcome", "named", "closed"), NOBODY)
def test_new_owner_gives_the_instance_to_an_account_of_its_own(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, named, closed):
    """(h) Offered alone, it creates the account at once (the limit of accounts does not stop it) and closes the restore:
    ``reason`` and ``owner_refusal`` null, ``owner_changed`` true, the next start serves and calls nobody. One email, a link
    of 30 minutes. Not a row of another account, a portfolio or a setting moves; nobody is named. Run again: exit 4."""
    print_section(f"(h) new_owner, {outcome}")
    monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
    restored = nobody_there(tmp_path, databases, checked, monkeypatch, outcome=outcome, named=named)
    apply = base.apply_module()
    assert left_open(restored, monkeypatch, capsys) == {"reason": WAYS[closed], "choices": ["new_owner"], "owner_refusal": "user_not_found" if closed else "no_account"}
    before = everything_else(restored.database, None)

    ran, events = new_owner(capsys)

    line = recover.the_line(ran)
    assert (ran.code, line["recover"], line.get("error", "<absent>")) == (0, {"choice": "new_owner", "done": True}, "<absent>"), f"{line}\n{ran.err}"
    assert {key: line[key] for key in ("reason", "choices", "owner_refusal", "owner_changed", "owner_link")} == {**NOTHING_LEFT, "owner_changed": True, "owner_link": "sent"}, line
    new_id = assert_one_new_owner(restored)
    row = user_row(restored.database, new_id)
    assert (row["username"], row["email"], row["is_superuser"], row["is_active"]) == (WANTED, OWNER_EMAIL, 1, 1)
    assert auth_service.has_password(row["hashed_password"]) and not auth_service.verify_password(base.BACKUP_PASSWORD, row["hashed_password"])
    lives = cases.rows_of(restored.database, f"SELECT CAST(round((julianday(expires_at) - julianday(created_at)) * 1440) AS INTEGER) FROM account_tokens WHERE user_id = {new_id}")
    assert lives == [(30,)], f"minutes: {lives}"
    assert everything_else(restored.database, new_id) == before, "nothing of the others moved"
    assert [mail.to for mail in outbox.attempts] == [OWNER_EMAIL]
    names_nobody(ran.out + ran.err, events)
    state = apply.read_restore(restored.root)
    assert (state.owner_user_id, state.owner_outcome, state.owner_changed, apply.owner_assignment_problem(restored.root)) == (new_id, "sent", True, None)
    after, text = snapshot(restored.database), state_text(restored.root)
    assert step(owner, restored)[0] is None, "the next start has nobody to give anything to"
    again, _events = new_owner(capsys)
    line = recover.the_line(again)
    assert (again.code, line["error"], line["choices"], line["owner_changed"], line.get("owner_link", "<absent>")) == (4, "choice_not_valid", [], True, "<absent>"), line
    assert (snapshot(restored.database), state_text(restored.root), len(outbox.attempts)) == (after, text, 1), "the second run changed nothing"
    print_success("one account, one owner, one link")


def test_a_new_owner_whose_email_did_not_go_is_a_success_that_says_so(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) ``owner_link`` ``not_sent``, exit 0: the account is there. The text names the command that sends the link."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    outbox.failure = RuntimeError("b51e smtp down")
    ran, events = new_owner(capsys, "--yes")
    assert ran.code == 0 and ran.out.startswith("⚠️  The owner has a new account, but the email with the link could not go\n"), ran.out
    assert_shape(ran.out.rstrip().splitlines())
    assert "👉 Restart LibreFolio: it serves again\n" in ran.out and ran.out.endswith("\n      ./dev.py user owner-link\n"), ran.out
    names_nobody(ran.out + ran.err, events)
    assert base.apply_module().read_restore(restored.root).owner_outcome == "link_only"
    assert_one_new_owner(restored)
    print_success("not_sent")


@pytest.mark.parametrize("closed", [True, False], ids=["closed", "open"])
def test_new_owner_says_what_it_did_and_the_restart_only_where_one_is_needed(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, closed):
    """(h) Without ``--json`` the same, in words, and nobody named: whoever reads the output of a script is not the owner."""
    restored = refused(tmp_path, databases, checked, monkeypatch) if closed else nobody_there(tmp_path, databases, checked, monkeypatch, outcome="none", named=False)
    ran, events = new_owner(capsys, "--yes")
    assert ran.code == 0 and ran.out.startswith("✅ The owner has a new account\n"), ran.out
    assert_shape(ran.out.rstrip().splitlines())
    assert ("👉 Restart LibreFolio: it serves again" in ran.out) is closed, ran.out
    names_nobody(ran.out + ran.err, events)
    assert_one_new_owner(restored)
    print_success("said")


def test_the_question_shows_the_address_and_create_goes_on(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) A person at a terminal reads the username and the address before anything is written; ``create`` goes on. After
    the answer nobody is named any more, and the log names nobody at all."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    cases.execute(restored.database, f"UPDATE users SET username = '{WANTED.upper()}' WHERE id = {base.BOB_ID}")
    asked = at_a_terminal(monkeypatch, "create")
    ran, events = recover_with(capsys, "new_owner")
    assert ran.code == 0 and asked == ['   Type "create" to go on, or press Enter to stop here: '], f"{asked}\n{ran.out}"
    question, _, done = ran.out.partition("👉 Is the address right?\n")
    assert question == f"""⚠️  A new administrator will be created for the owner
   No account of the restored data can be taken for the owner.

   Username   {WANTED}-2
   Address    {OWNER_EMAIL}   (LIBREFOLIO_ADMIN_EMAIL)

   Whoever reads that mailbox becomes administrator and can reach every portfolio here.

"""
    assert "✅ The owner has a new account" in done, ran.out
    names_nobody(done, events)
    assert user_row(restored.database, assert_one_new_owner(restored))["username"] == f"{WANTED}-2", "the one it showed"
    print_success("shown, then created")


@pytest.mark.parametrize("answer", ["", "yes", "CREATE", None], ids=["enter", "another-word", "other-capitals", "end-of-input"])
def test_any_other_answer_changes_nothing(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, answer):
    """(h) Only the word ``create`` is a yes: exit 5, and not a byte moves."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    before, data = state_text(restored.root), snapshot(restored.database)
    asked = at_a_terminal(monkeypatch, answer)
    ran, _events = recover_with(capsys, "new_owner")
    assert (ran.code, len(asked)) == (5, 1) and ran.out.rstrip().endswith("Nothing changed: no account was created"), ran.out
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("nothing")


def test_with_the_server_on_the_account_is_there_at_once(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) A server serves the data directory: the account is created now, not at the next start; a closed instance still
    needs one to serve, and the text says it."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    with recover.serving(restored.root):
        ran, _events = new_owner(capsys, "--yes")
    assert ran.code == 0 and "👉 Restart LibreFolio: it serves again" in ran.out, ran.out
    assert_one_new_owner(restored)
    assert left_open(restored, monkeypatch, capsys) == NOTHING_LEFT
    print_success("at once")


# --- When it is offered: by the rule the transaction follows ----------------------


def _as_it_is(_restored: Restored, _monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing in the way."""


def _changed(statement: str) -> Any:
    return lambda restored, _monkeypatch: cases.execute(restored.database, statement)


def _without_the_address(_restored: Restored, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LIBREFOLIO_ADMIN_EMAIL")
    monkeypatch.delenv("LIBREFOLIO_ADMIN_USERNAME")


def _names_a_colleague(restored: Restored, _monkeypatch: pytest.MonkeyPatch) -> None:
    with_outcome(restored, user_id=NAMED["user_id"], outcome=json.loads(state_text(restored.root))["owner_outcome"])


#: What stands in the way of a new account, and whether it is offered then.
SCENES = [
    pytest.param(_as_it_is, True, id="nobody-to-take"),
    pytest.param(_changed(f"UPDATE users SET is_instance_owner = 1, is_superuser = 1 WHERE id = {NAMED['user_id']}"), None, id="a-colleague-marked-as-the-owner"),
    pytest.param(_changed(f"UPDATE users SET email = '{OWNER_EMAIL.upper()}' WHERE id = {NAMED['user_id']}"), False, id="the-address-is-somebody-s"),
    pytest.param(_changed(f"UPDATE users SET email = '{OWNER_EMAIL}', is_active = 0, is_superuser = 0 WHERE id = {NAMED['user_id']}"), False, id="the-address-is-a-closed-account-s"),
    pytest.param(_changed(f"UPDATE users SET username = '{OWNER_EMAIL.upper()}' WHERE id = {NAMED['user_id']}"), False, id="the-address-is-a-username"),
    pytest.param(_names_a_colleague, False, id="the-restore-s-choice-is-there"),
    pytest.param(_without_the_address, False, id="no-address-of-the-owner"),
    pytest.param(lambda _restored, monkeypatch: monkeypatch.setenv("LIBREFOLIO_ADMIN_USERNAME", "an@address"), False, id="a-username-nobody-can-have"),
    pytest.param(lambda _restored, monkeypatch: monkeypatch.setenv("LIBREFOLIO_PROFILE", "selfhosted"), False, id="not-managed"),
]


@pytest.mark.parametrize("closed", [True, False], ids=["closed", "open"])
@pytest.mark.parametrize(("arrange", "offered"), SCENES)
def test_new_owner_is_offered_exactly_where_the_transaction_would_create(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner, arrange, offered, closed):
    """(h) One rule, two readers: ``choices`` names ``new_owner`` where the transaction, run on a copy of the same database,
    creates the account, and nowhere else. Always alone. Where it is not offered the command exits 4 and changes nothing."""
    restored = refused(tmp_path, databases, checked, monkeypatch) if closed else nobody_there(tmp_path, databases, checked, monkeypatch, outcome="none", named=False)
    arrange(restored, monkeypatch)
    choices = left_open(restored, monkeypatch, capsys)["choices"]
    # A mark without the address: an open instance has an owner, a closed one still waits for its own.
    expected = closed if offered is None else offered
    assert choices == (["new_owner"] if expected else ["owner"] if closed else []), choices

    copy = tmp_path / "parity.db"
    with closing(sqlite3.connect(restored.database)) as source, closing(sqlite3.connect(copy)) as target:
        source.backup(target)
    chosen = json.loads(state_text(restored.root))["owner_user_id"]

    async def transaction() -> bool:
        engine = create_async_engine(f"sqlite+aiosqlite:///{copy}", poolclass=NullPool)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                await instance_owner.create_owner_and_send_reset(session, chosen)
        except instance_owner.OwnerAssignmentError:
            return False
        finally:
            await engine.dispose()
        return True

    creates = run(transaction())
    assert creates is (True if offered is None else offered), "the transaction agrees with the offer"
    if not expected:
        before, data = state_text(restored.root), snapshot(restored.database)
        ran, _events = new_owner(capsys)
        assert (ran.code, recover.the_line(ran)["error"], recover.the_line(ran)["choices"]) == (4, "choice_not_valid", choices), ran.out
        assert (state_text(restored.root), snapshot(restored.database)) == (before, data), "nothing changed"
    print_success(f"{choices}")


@pytest.mark.parametrize("code", ["EMAIL_TAKEN", "NOT_MANAGED", "OWNER_EMAIL_NOT_SET", "A_CODE_OF_TOMORROW"])
def test_after_another_refusal_owner_comes_first(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, code):
    """(h) The refusal recorded is another one: ``owner`` alone, which records the true reason; the new account after it."""
    restored = refused(tmp_path, databases, checked, monkeypatch, code=code)
    assert left_open(restored, monkeypatch, capsys)["choices"] == ["owner"]
    assert new_owner(capsys)[0].code == 4 and with_the_address(restored.database) == []
    ran, _events = recover_owner(capsys, "--json")
    assert (ran.code, recover.the_line(ran)["choices"]) == (5, ["new_owner"]), ran.out
    print_success("owner, then new_owner")


# --- Never by itself, never twice, never half ---------------------------------------


@pytest.mark.parametrize(("outcome", "named", "closed"), NOBODY)
def test_no_start_ever_creates_an_account(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner, outcome, named, closed):
    """(h) Three starts in a row, the owner's step and the owner's address after it: the state and the database byte for
    byte as they were."""
    restored = nobody_there(tmp_path, databases, checked, monkeypatch, outcome=outcome, named=named)
    before, data = state_text(restored.root), snapshot(restored.database)
    engine = create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)
    for _turn in range(3):
        assert step(owner, restored)[0] is None
        assert run(instance_owner.startup_owner_sync(engine)).action == "no_owner", "barrier: the step ran and found nobody"
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("three starts, nobody")


def test_only_the_command_reaches_the_function_that_creates_the_account():
    """(h) No route, no start, no other service names it: in the server's code the function is in its own module and in the
    one of the command, whose function nothing in the server calls."""
    app = Path(importlib.import_module("backend.app").__file__).parent
    named: dict[str, set[str]] = {}
    for path in app.rglob("*.py"):
        used: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Name):
                used.add(node.id)
            elif isinstance(node, ast.Attribute):
                used.add(node.attr)
            elif isinstance(node, ast.ImportFrom):
                used |= {alias.name for alias in node.names}
            elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                used.add(node.name)
        for name in ("create_owner_and_send_reset", "create_owner_by_command", "assign_restored_owner"):
            if name in used:
                named.setdefault(name, set()).add(path.relative_to(app).as_posix())
    command = "services/platform/instance_backup/owner.py"
    assert named["assign_restored_owner"] == {command, "services/platform/app_lifespan.py"}, "barrier: the scan sees what a start calls"
    assert named["create_owner_and_send_reset"] == {"services/accounts/instance_owner.py", command}, named
    assert named["create_owner_by_command"] == {command}, named
    print_success("the command only")


def test_the_address_taken_at_the_last_moment_creates_nobody(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner):
    """(h) Somebody takes the address between the offer and the transaction: exit 5, ``owner_assignment_failed``, and what
    is offered now is what the database says now."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    real = instance_owner.create_owner_and_send_reset

    async def late(*args: Any, **keywords: Any) -> Any:
        cases.execute(restored.database, f"UPDATE users SET email = '{OWNER_EMAIL}' WHERE id = {NAMED['user_id']}")
        return await real(*args, **keywords)

    monkeypatch.setattr(instance_owner, "create_owner_and_send_reset", late)
    before = state_text(restored.root)
    ran, events = new_owner(capsys)
    line = recover.the_line(ran)
    assert (ran.code, line["error"], line["choices"], line["owner_changed"], line.get("owner_link", "<absent>")) == (5, "owner_assignment_failed", ["owner"], False, "<absent>"), line
    assert_shape(ran.err.rstrip().splitlines())
    assert ran.err.startswith("❌ No account was created") and "(owner_assignment_failed)" in ran.err.splitlines()[0], ran.err
    assert (state_text(restored.root), with_the_address(restored.database), outbox.attempts) == (before, [NAMED["user_id"]], [])
    names_nobody(ran.out + ran.err, events)
    print_success("nobody created")


@pytest.mark.parametrize("closed", [True, False], ids=["closed", "open"])
@pytest.mark.parametrize("moment", ["before-the-commit", "while-the-email-goes", "before-the-state-is-written"])
def test_killed_half_way_and_run_again_there_is_one_account(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner, moment, closed):
    """(h) Before the commit nothing happened, and the same word is offered. After it the account is the owner: a closed
    instance offers ``owner``, which finishes the job on that account; an open one has nothing left to do but the link, which
    ``user owner-link`` sends. In the end one account, one owner, one live link."""
    print_section(f"(h) killed {moment}")
    restored = refused(tmp_path, databases, checked, monkeypatch) if closed else nobody_there(tmp_path, databases, checked, monkeypatch, outcome="none", named=False)
    before, data = state_text(restored.root), snapshot(restored.database)

    def dies(*_args: Any, **_keywords: Any) -> Any:
        raise Killed

    with monkeypatch.context() as broken:
        if moment == "before-the-commit":
            broken.setattr(user_service, "create_password_reset", dies)
        elif moment == "while-the-email-goes":
            broken.setattr(instance_owner, "send_email", dies)
        else:
            broken.setattr(base.apply_module(), "record_owner_by_hand", dies)
        with pytest.raises(Killed):
            new_owner(capsys)
    assert state_text(restored.root) == before, "the state was not written"
    if moment == "before-the-commit":
        assert snapshot(restored.database) == data, "nothing happened"
        ran, _events = new_owner(capsys)
    else:
        created = assert_one_new_owner(restored)
        assert new_owner(capsys)[0].code == 4, "never a second account"
        left = left_open(restored, monkeypatch, capsys)
        if closed:
            assert left == {"reason": "owner_assignment", "choices": ["owner"], "owner_refusal": "user_not_found"}
            ran, _events = recover_owner(capsys, "--json")
        else:
            assert left == NOTHING_LEFT and recover.the_line(recover.go(capsys, "pending", "--json"))["owner_changed"] is False
            engine = create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)
            monkeypatch.setattr(user_cli, "get_async_engine", lambda: engine)
            assert user_cli.cmd_owner_link() == 0, capsys.readouterr().out
            ran = None
        assert with_the_address(restored.database) == [created], "the same account"
    assert ran is None or ran.code == 0, ran
    assert_one_new_owner(restored)
    assert left_open(restored, monkeypatch, capsys) == NOTHING_LEFT
    print_success("one account")


def test_one_command_at_a_time(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) A start or another command is setting the owner: exit 5, ``restore_in_use``, nothing changes; then it works."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    before, data = state_text(restored.root), snapshot(restored.database)
    with recover.owner_lock_held(restored.root):
        ran, _events = new_owner(capsys)
    assert (ran.code, recover.the_line(ran)["error"], recover.the_line(ran)["choices"]) == (5, "restore_in_use", ["new_owner"]), ran.out
    assert "(restore_in_use)" in ran.err.splitlines()[0], ran.err
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    assert new_owner(capsys)[0].code == 0, "then it works"
    print_success("one at a time")


def test_a_database_that_refuses_the_write_creates_nobody_and_says_no_name(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) Any other failure: exit 5, ``failed``, no account, and the message holds no value of the row (a database error
    would print them)."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    cases.execute(restored.database, "CREATE TRIGGER no_more BEFORE INSERT ON users BEGIN SELECT RAISE(ABORT, 'no more accounts'); END")
    before, data = state_text(restored.root), snapshot(restored.database)
    ran, events = new_owner(capsys)
    assert (ran.code, recover.the_line(ran)["error"]) == (5, "failed"), ran.out
    assert ran.err.startswith("❌ No account was created"), ran.err
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    names_nobody(ran.out + ran.err, events)
    print_success("no name")


def test_a_new_account_the_state_could_not_record_is_finished_by_owner(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) A closed instance, the account created, the state not written (a full disk): exit 5 and the command that
    finishes, which gives the instance to that very account."""
    restored = refused(tmp_path, databases, checked, monkeypatch)

    def full(*_args: Any) -> None:
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as broken:
        broken.setattr(base.apply_module(), "_write_state", full)
        ran, events = new_owner(capsys)
    line = recover.the_line(ran)
    assert (ran.code, line["error"], line["choices"]) == (5, "failed", ["owner"]), line
    assert_shape(ran.err.rstrip().splitlines())
    assert ran.err.startswith("⚠️") and "No space left on device" in ran.err and ran.err.endswith("\n      ./dev.py backup pending --recover owner\n"), ran.err
    names_nobody(ran.out + ran.err, events)
    created = assert_one_new_owner(restored)
    assert recover_owner(capsys, "--json")[0].code == 0 and assert_one_new_owner(restored) == created
    assert left_open(restored, monkeypatch, capsys) == NOTHING_LEFT
    print_success("finished by owner")


def test_an_open_instance_whose_state_cannot_be_written_has_its_owner_all_the_same(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(h) An open instance waits for nothing: the record that failed is in the log, and the command is a success."""
    restored = nobody_there(tmp_path, databases, checked, monkeypatch, outcome="none", named=False)

    def full(*_args: Any) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(base.apply_module(), "_write_state", full)
    ran, events = new_owner(capsys)
    line = recover.the_line(ran)
    assert (ran.code, line["owner_refusal"], line["owner_changed"], line["owner_link"]) == (0, None, False, "sent"), line
    assert [event for event in events if event["log_level"] == "error" and event.get("error") == "OSError"], "said in the log"
    assert_one_new_owner(restored)
    print_success("an owner")


# --- What a person reads before ------------------------------------------------------


@pytest.mark.parametrize(("outcome", "named", "closed"), NOBODY)
def test_pending_names_the_command_that_creates_the_account(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, named, closed):
    """(h) ``backup pending`` names the choice that is offered, not ``--recover owner``, which would be refused here; before
    it, the command that gives the instance to an account that is there."""
    nobody_there(tmp_path, databases, checked, monkeypatch, outcome=outcome, named=named)
    ran = recover.go(capsys, "pending")
    assert ran.code == 0 and ran.out.endswith("\n      ./dev.py backup pending --recover new_owner\n"), ran.out
    message = last_message(ran.out)
    assert "      ./dev.py user reassign-owner <username>" in message, message  # the one name nobody but the reader knows
    assert_shape([line for line in message if "<username>" not in line])
    assert "--recover owner" not in ran.out and ("(USER_NOT_FOUND)" in ran.out) is closed, ran.out
    print_success("named")


# =============================================================================
# (i) A second restore never loses an owner still owed
# =============================================================================

#: What the first restore recorded, where its owner still has no account, and what the restore guard says of it (``None``:
#: the instance serves).
OWED = [
    pytest.param("error:EMAIL_TAKEN", "EMAIL_TAKEN", id="refused"),
    pytest.param("error:USER_NOT_FOUND", "USER_NOT_FOUND", id="refused-and-nobody-to-take"),
    pytest.param(None, "pending", id="not-given-yet"),
    pytest.param("none", None, id="nobody-picked"),
    pytest.param("sent", None, id="the-owner-was-deleted-later"),
]
CLOSED = [case for case in OWED if case.values[1] is not None]
#: What a person reads while the restore on top is another than the one whose owner has no account.
CLOSED_MEANWHILE = "⚠️  LibreFolio serves no data meanwhile: the owner has no account in the data of now"
#: How long after its confirmation a restore waits no more.
OVER = timedelta(hours=25)


def owing(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, outcome: str | None) -> Restored:
    """A committed restore that recorded ``outcome``, its owner without an account; a second checked copy beside it."""
    if outcome in ("error:EMAIL_TAKEN", None):
        email_ready(monkeypatch)
        restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=NAMED["username"] if outcome else None)
        with_outcome(restored, user_id=restored.chosen_id, outcome=outcome)
        cli.point_at(monkeypatch, restored.root)
    else:
        restored = nobody_there(tmp_path, databases, checked, monkeypatch, outcome=outcome, named=outcome != "none")
    another_copy(restored, checked, base.OTHER_STAGE)
    return restored


def another_copy(restored: Restored, checked: base.Checked, stage_id: str) -> None:
    base.add_stage(restored.instance, checked, stage_id)
    path = base.stage_dir(restored.root, stage_id) / base.STAGE_REPORT_FILE
    record = {**json.loads(path.read_text(encoding="utf-8")), "owner_candidates": [], "owner_email_checked": OWNER_EMAIL, "owner_conflicts": []}
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def confirm_over(restored: Restored, stage_id: str = base.OTHER_STAGE, *, earlier: timedelta = timedelta(0)) -> Any:
    """The other copy confirmed at a terminal over the restore there; ``earlier``: so long ago."""
    state = base.apply_module().confirm_restore(stage_id, confirmed_by="cli", confirmed_via="cli", data_dir=restored.root, now=restored.instance.confirm_at - earlier)
    assert (state.status, state.stage_id) == ("pending", stage_id), "precondition: confirmed"
    return state


def start(restored: Restored, n: int, *, dies: bool = False) -> Any:
    """The restore's steps of the ``n``-th start: apply or undo, then commit; ``dies``: before the commit."""
    apply = base.apply_module()
    boot = base.never_ran(apply, n)
    state = apply.apply_pending_restore(restored.root, boot=boot, now=restored.instance.applied_at)
    return state if dies else apply.finish_pending_restore(restored.root, boot=boot, now=restored.instance.committed_at)


def word(restored: Restored) -> str | None:
    """What the restore guard reads at a start: any word keeps the instance closed."""
    return base.apply_module().owner_assignment_problem(restored.root)


def read_by_a_program(restored: Restored, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    """The line of ``backup pending --json``, but what it says of the safety backups: a second restore makes one."""
    line = recover.the_line(recover.go(capsys, "pending", "--json"))
    return {key: value for key, value in line.items() if key not in ("safety_copy", "newest_safety_backup", "space")}


def cancelled(restored: Restored) -> None:
    base.apply_module().cancel_restore(data_dir=restored.root, drop_copy=True)


def first_start_failed(restored: Restored) -> None:
    assert start(restored, 1, dies=True).status == "applied", "precondition: applied"
    start(restored, 2)


def not_put_in_place(restored: Restored) -> None:
    with base.running(base.apply_module(), fail_at=frozenset({3})):
        start(restored, 1)


def copy_gone(restored: Restored) -> None:
    base.shutil.rmtree(base.stage_work_dir(restored.root, base.OTHER_STAGE))
    start(restored, 1)


#: How a second restore ends without replacing the data: the reason it records (``None``: cancelled, it records nothing).
ENDS = [
    pytest.param(cancelled, None, id="cancelled"),
    pytest.param(first_start_failed, "first_start_failed", id="first-start-failed"),
    pytest.param(not_put_in_place, "swap_failed", id="not-put-in-place"),
    pytest.param(copy_gone, "stage_missing", id="copy-gone"),
]


@pytest.mark.parametrize(("outcome", "closing"), OWED)
@pytest.mark.parametrize(("end", "reason"), ENDS)
def test_a_second_restore_that_ends_gives_the_first_one_back(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, end, reason, outcome, closing):
    """(i) Cancelled, or rolled back for any reason: a program reads the same line as before it was confirmed, the instance
    is closed by the same word, or open as it was, and nothing of the second restore is left on disk."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    apply = base.apply_module()
    first, line, data = apply.read_restore(restored.root), read_by_a_program(restored, capsys), snapshot(restored.database)
    assert (word(restored), line["state"]) == (closing, "committed"), "precondition"
    confirm_over(restored)
    end(restored)
    assert word(restored) == closing, "closed by the same word, or open as before"
    assert read_by_a_program(restored, capsys) == line
    state = apply.read_restore(restored.root)
    assert state.model_copy(update={"undone": None}) == first, "the state of before, whole"
    assert (state.undone.reason if state.undone is not None else None) == reason
    assert (snapshot(restored.database), outbox.attempts) == (data, []), "the data of before, and nobody was written to"
    left = [path for path in (base.stage_dir(restored.root, base.OTHER_STAGE), base.stage_work_dir(restored.root, base.OTHER_STAGE)) if base.lexists(path)]
    assert (left, base.safety_backups_of(restored.root)) == ([], []), "nothing of the second restore is left"
    assert start(restored, 5) == state and word(restored) == closing, "a later start changes nothing"
    print_success(f"{outcome}, {reason}")


@pytest.mark.parametrize(("outcome", "closing"), OWED)
@pytest.mark.parametrize("started", [False, True], ids=["read", "started"])
def test_a_second_restore_whose_time_is_over_gives_the_first_one_back(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, started, outcome, closing):
    """(i) Confirmed more than a day ago and never applied: every reader finds the first restore again, before any start."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    line = read_by_a_program(restored, capsys)
    confirm_over(restored, earlier=OVER)
    if started:
        start(restored, 1)
        assert base.OTHER_STAGE not in {path.name for path in base.stage_dir(restored.root, base.OTHER_STAGE).parent.iterdir()}, "its copy is gone"
    assert (word(restored), read_by_a_program(restored, capsys)) == (closing, line)
    assert told_to_the_app(restored, monkeypatch) == ("rolled_back", base.OTHER_STAGE, "stage_expired")
    print_success(f"{outcome}")


def test_the_owner_given_after_the_second_restore_s_time_is_over_stays_theirs(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) No start yet: the command works at once, on the first restore; the state it writes is the one a start would have
    written, and the next start changes nothing."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    confirm_over(restored, earlier=OVER)
    assert reassign(restored, monkeypatch, capsys)[0] is True
    stored = json.loads(state_text(restored.root))
    assert (stored["status"], stored["stage_id"], stored["owner_outcome"], stored["undone"]["stage_id"], stored["undone"]["reason"]) == ("committed", restored.instance.stage_id, "sent", base.OTHER_STAGE, "stage_expired")
    start(restored, 1)
    assert json.loads(state_text(restored.root)) == stored
    assert step(owner, restored)[0] is None and (word(restored), owners(restored.database)) == (None, [NAMED["user_id"]])
    assert told_to_the_app(restored, monkeypatch) == ("rolled_back", base.OTHER_STAGE, "stage_expired"), "the last one tried, until another is confirmed"
    print_success("given")


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_while_a_second_restore_waits_it_can_only_be_cancelled(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) A start that cannot apply it goes on: the instance stays closed. ``choices`` is ``cancel`` alone, and neither way
    to give the owner an account is accepted: the data is about to be replaced."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    confirm_over(restored)
    monkeypatch.setenv("LIBREFOLIO_BLOCKED", "1")
    assert start(restored, 1).waiting == "instance_blocked", "precondition: it waits"
    assert word(restored) == closing
    line = read_by_a_program(restored, capsys)
    assert {key: line[key] for key in ("state", "reason", "choices", "owner_refusal")} == {"state": "pending", "reason": None, "choices": ["cancel"], "owner_refusal": None}
    before, data = state_text(restored.root), snapshot(restored.database)
    for choice, options in (("owner", ("--json",)), ("new_owner", ("--yes", "--json"))):
        ran, _events = recover_with(capsys, choice, *options)
        assert (ran.code, recover.the_line(ran)["error"]) == (4, "choice_not_valid"), ran.out
    assert run(owner.assign_restored_owner(restored.root)) is None, "the start's own step gives nothing"
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nothing changed"
    print_success("cancel, and nothing else")


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_a_second_cancel_finds_the_first_restore_and_changes_nothing(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) The first cancel gives the restore of before back, so a second one is what it was before the second restore: not
    a choice of a completed restore, exit 4. Its line still says that nothing waits any more."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    offered = read_by_a_program(restored, capsys)["choices"]
    confirm_over(restored)
    first, _events = recover_with(capsys, "cancel", "--json")
    line = recover.the_line(first)
    assert (first.code, line["state"], line["choices"], line["recover"]["done"]) == (0, "committed", offered, True), line
    after = state_text(restored.root)
    again, _events = recover_with(capsys, "cancel", "--json")
    line = recover.the_line(again)
    assert (again.code, line["error"], line["state"], line["choices"]) == (4, "choice_not_valid", "committed", offered), line
    assert (state_text(restored.root), word(restored)) == (after, closing), "nothing changed"
    print_success(f"cancel twice, {outcome}")


@pytest.mark.parametrize(("meanwhile", "code", "error"), [pytest.param(cancelled, 3, "nothing_to_recover", id="dropped"), pytest.param(copy_gone, 5, "failed", id="undone-by-a-start")])
def test_a_cancel_that_comes_second_says_whether_the_restore_was_dropped(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, meanwhile, code, error):
    """(i) Somebody else, or a start, ends the second restore while this command cancels it: dropped is «already done», exit
    3, as with no restore before it; undone by a start is not."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    confirm_over(restored)
    apply = base.apply_module()
    real = apply.cancel_restore

    def too_late(**options: Any) -> Any:
        monkeypatch.setattr(apply, "cancel_restore", real)
        meanwhile(restored)
        return real(**options)

    monkeypatch.setattr(apply, "cancel_restore", too_late)
    ran, _events = recover_with(capsys, "cancel", "--json")
    line = recover.the_line(ran)
    assert (ran.code, line["error"], line["state"], line["reason"]) == (code, error, "committed", "owner_assignment"), line
    assert word(restored) == "EMAIL_TAKEN"
    print_success(f"exit {code}")


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_reassign_owner_waits_for_the_end_of_a_second_restore(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) ``user reassign-owner`` would give the account in data about to be replaced, or that a start may give to another
    once the second is cancelled: refused, with the way out, which works."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    account = NAMED if outcome is not None else CHOSEN  # the commit gave the chosen one the owner's address already
    confirm_over(restored)
    before, data = state_text(restored.root), snapshot(restored.database)
    answer, printed = reassign(restored, monkeypatch, capsys, account["username"])
    assert answer is False and printed.startswith("❌ Nothing changed: ") and "(restore_already_pending)" in printed.splitlines()[0], printed
    assert printed.endswith(f"\n      ./dev.py backup pending --cancel\n      ./dev.py user reassign-owner {account['username']}\n"), printed
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, []), "nobody got the instance"
    cancelled(restored)
    assert reassign(restored, monkeypatch, capsys, account["username"])[0] is True, "the way out works"
    assert (word(restored), left_open(restored, monkeypatch, capsys), owners(restored.database)) == (None, NOTHING_LEFT, [account["user_id"]])
    print_success("one owner")


def test_reassign_owner_says_to_start_the_server_while_a_second_restore_is_half_way(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) A second restore already in place, its start dead before the commit: there is nothing to cancel, the next start
    ends it."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    confirm_over(restored)
    assert start(restored, 1, dies=True).status == "applied"
    before, data = state_text(restored.root), snapshot(restored.database)
    answer, printed = reassign(restored, monkeypatch, capsys)
    assert answer is False and printed.startswith("❌ Nothing changed: ") and "(restore_in_use)" in printed.splitlines()[0], printed
    assert "👉 Start LibreFolio" in printed and "--cancel" not in printed, printed
    assert (state_text(restored.root), snapshot(restored.database), outbox.attempts) == (before, data, [])
    print_success("half way")


def confirmed_in_the_middle(monkeypatch: pytest.MonkeyPatch, owner: ModuleType, instance_owner: ModuleType, restored: Restored) -> list[int]:
    """The other copy is confirmed right after the account was given to the owner, before anybody recorded it."""
    given: list[int] = []

    def then_confirmed(give: Callable[..., Any]) -> Callable[..., Any]:
        async def both(*args: Any) -> Any:
            result = await give(*args)
            confirm_over(restored)
            given.append(1)
            return result

        return both

    assign, refusal = owner._assign_owner()
    monkeypatch.setattr(owner, "_assign_owner", lambda: (then_confirmed(assign), refusal))
    monkeypatch.setattr(instance_owner, "create_owner_and_send_reset", then_confirmed(instance_owner.create_owner_and_send_reset))
    return given


@pytest.mark.parametrize(
    ("who", "outcome"),
    [
        pytest.param("reassign", "error:EMAIL_TAKEN", id="reassign-owner"),
        pytest.param("reassign", "none", id="reassign-owner-where-it-serves"),
        pytest.param("new_owner", "error:USER_NOT_FOUND", id="new-owner"),
        pytest.param("start", None, id="the-start"),
    ],
)
def test_an_owner_given_while_a_second_restore_is_confirmed_is_recorded_all_the_same(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner, who, outcome):
    """(i) The confirmation does not wait for the owner's lock: the account given is recorded in the restore it belongs to,
    where that one is now, and no later start gives the instance to anybody else."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    given = confirmed_in_the_middle(monkeypatch, owner, instance_owner, restored)
    if who == "reassign":
        assert reassign(restored, monkeypatch, capsys)[0] is True
    elif who == "new_owner":
        assert new_owner(capsys)[0].code == 0
    else:
        step(owner, restored)
    assert given == [1], "barrier: confirmed in the middle"
    state = base.apply_module().read_restore(restored.root)
    (now,) = owners(restored.database)
    assert (state.status, state.owner_owed.owner_user_id, state.owner_owed.owner_outcome) == ("pending", now, "sent")
    assert word(restored) is None, "nothing keeps it closed any more"
    cancelled(restored)
    assert step(owner, restored)[0] is None and (word(restored), owners(restored.database)) == (None, [now])
    assert (left_open(restored, monkeypatch, capsys), len(outbox.attempts)) == (NOTHING_LEFT, 1)
    print_success("recorded")


@pytest.mark.parametrize("outcome", ["error:EMAIL_TAKEN", "none"])
def test_reassign_owner_reads_the_restore_once(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome):
    """(i) The other copy is confirmed as soon as the command has read the restore that waits for its owner: whether a second
    one is there and which one waits come from the same read, so the account given is recorded in the one that waited."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    apply = base.apply_module()
    read, assign, confirmed = apply.read_restore, user_cli.assign_owner_by_hand, []

    def read_then_confirmed(data_dir: Path) -> Any:
        state = read(data_dir)
        monkeypatch.setattr(apply, "read_restore", read)
        confirmed.append(confirm_over(restored))
        return state

    async def by_hand(*args: Any) -> Any:
        monkeypatch.setattr(apply, "read_restore", read_then_confirmed)
        return await assign(*args)

    monkeypatch.setattr(user_cli, "assign_owner_by_hand", by_hand)
    assert reassign(restored, monkeypatch, capsys)[0] is True
    assert len(confirmed) == 1, "barrier: confirmed after the first read"
    state = apply.read_restore(restored.root)
    (now,) = owners(restored.database)
    assert (state.status, state.owner_owed.owner_user_id, state.owner_owed.owner_outcome) == ("pending", now, "sent")
    cancelled(restored)
    assert (word(restored), left_open(restored, monkeypatch, capsys)) == (None, NOTHING_LEFT)
    print_success("recorded")


@pytest.mark.parametrize("end", ["cancelled", "undone"])
def test_killed_after_any_write_no_start_serves(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, end):
    """(i) The process dies right after each write of the state in turn, from the confirmation of the second restore to its
    end: what is on disk keeps the instance closed, and so does every start that follows, but one that ends the second
    restore well."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    apply = base.apply_module()
    real = apply._write_state
    saved = {folder: tmp_path / name for name, folder in (("data", restored.root), ("copy", base.stage_work_dir(restored.root, base.OTHER_STAGE)))}
    for folder, kept in saved.items():
        base.shutil.copytree(folder, kept, symlinks=True)
    left: list[str] = []
    for nth in range(1, 40):
        for folder, kept in saved.items():
            base.shutil.rmtree(folder, ignore_errors=True)
            base.shutil.copytree(kept, folder, symlinks=True)
        writes = 0

        def write(data_dir: Path, state: Any, last: int = nth) -> None:
            nonlocal writes
            real(data_dir, state)
            writes += 1
            if writes == last:
                raise Killed

        with monkeypatch.context() as killing:
            killing.setattr(apply, "_write_state", write)
            try:
                confirm_over(restored)
                (cancelled if end == "cancelled" else first_start_failed)(restored)
            except Killed:
                pass
            else:
                break
        left.append(apply.read_restore(restored.root).status)
        assert word(restored) == "EMAIL_TAKEN", f"killed after write {nth}, {left[-1]}"
        with monkeypatch.context() as blocked:
            blocked.setenv("LIBREFOLIO_BLOCKED", "1")  # one that still waits is not applied: that would settle its own owner
            start(restored, 5)
        assert word(restored) == "EMAIL_TAKEN", f"the start after write {nth}, {left[-1]}"
        if left[-1] != "pending":
            assert left_open(restored, monkeypatch, capsys) == {"reason": "owner_assignment", "choices": ["owner"], "owner_refusal": "email_taken"}
    else:
        pytest.fail("the writes never ended")
    expected = {"cancelled": {"pending", "committed"}, "undone": {"pending", "applying", "applied", "rolling_back", "rolled_back", "committed"}}[end]
    assert set(left) == expected, f"barrier: killed in every state: {left}"
    print_success(f"{len(left)} writes")


@pytest.mark.parametrize(("outcome", "closing"), [case for case in OWED if case.id in ("refused", "nobody-picked")])
def test_a_first_restore_that_cannot_be_written_back_comes_back_at_the_next_start(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) A full disk is one reason a restore is undone, and the last write may fail too: the second one stays, rolled back,
    the instance as closed as before, and nobody reads that a restore succeeded. A person reads why the instance is closed and
    that a start tries again, whatever undid the second one; not where it serves, nor once the first is back."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    line = read_by_a_program(restored, capsys)
    confirm_over(restored)
    apply = base.apply_module()
    real = apply._write_state

    def full(data_dir: Path, state: Any) -> None:
        if state.status == "committed":
            raise OSError(errno.ENOSPC, "No space left on device")
        real(data_dir, state)

    with monkeypatch.context() as disk:
        disk.setattr(apply, "_write_state", full)
        not_put_in_place(restored)
    assert json.loads(state_text(restored.root))["status"] == "rolled_back", "barrier: not written back"
    assert word(restored) == closing
    assert told_to_the_app(restored, monkeypatch) == ("rolled_back", base.OTHER_STAGE, "swap_failed")
    undone = apply.read_restore(restored.root)
    for reason in ("allowed_backups_not_enough", "swap_failed"):
        real(restored.root, undone.model_copy(update={"reason": reason}))
        ran = recover.go(capsys, "pending")
        assert ran.code == 0 and f"({reason})" in ran.out, ran.out
        assert (CLOSED_MEANWHILE in ran.out.splitlines()) is (closing is not None), ran.out
        if closing is not None:
            message = last_message(ran.out)
            assert "restart the server" in ran.out and message[-1] == "      ./dev.py backup pending", ran.out
            assert_shape(message)
    start(restored, 5)
    assert (word(restored), read_by_a_program(restored, capsys)) == (closing, line)
    assert CLOSED_MEANWHILE not in recover.go(capsys, "pending").out, "the first is back, with its own lines"
    assert told_to_the_app(restored, monkeypatch) == ("rolled_back", base.OTHER_STAGE, "swap_failed")
    print_success("written at the next start")


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_a_second_restore_that_succeeds_forgets_the_first(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) Its data replaced the other's: from the commit only its own owner counts, and the state holds nothing of the
    first."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    confirm_over(restored)
    assert start(restored, 1, dies=True).status == "applied" and word(restored) == closing, "before the commit, still closed"
    state = start(restored, 1)
    assert (state.status, state.stage_id, state.owner_user_id, state.owner_outcome) == ("committed", base.OTHER_STAGE, None, "none")
    assert restored.instance.stage_id not in state_text(restored.root), state_text(restored.root)
    assert (state.owner_owed, state.undone, word(restored)) == (None, None, None)
    print_success("the first is forgotten")


@pytest.mark.parametrize("half_way", [True, False], ids=["half-way", "at-rest"])
def test_a_third_restore_carries_the_same_owner(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, half_way):
    """(i) Confirmed over a second one rolled back, whether or not a start gave the first back in between; and what is
    carried never grows."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    line = read_by_a_program(restored, capsys)
    confirm_over(restored)
    with base.running(base.apply_module(), fail_at=frozenset({3})):
        state = start(restored, 1, dies=half_way)
    assert state.status == ("rolled_back" if half_way else "committed"), "precondition"
    third = "a" * 32
    another_copy(restored, checked, third)
    state = confirm_over(restored, third)
    assert (state.owner_owed.stage_id, state.owner_owed.owner_owed, state.owner_owed.undone, state.undone) == (restored.instance.stage_id, None, None, None)
    assert base.OTHER_STAGE not in state_text(restored.root) and word(restored) == "EMAIL_TAKEN"
    cancelled(restored)
    assert (word(restored), read_by_a_program(restored, capsys)) == ("EMAIL_TAKEN", line)
    assert base.OTHER_STAGE not in state_text(restored.root), "no trace of the second"
    print_success("the same owner")


def test_a_state_does_not_grow_at_every_restore_undone(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) Ten restores undone in a row: the state holds the first and the last one tried, and nothing of the others."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    sizes: list[int] = []
    for stage_id in ("0123456789"[n] * 32 for n in range(10)):
        another_copy(restored, checked, stage_id)
        confirm_over(restored, stage_id)
        not_put_in_place(restored)
        assert told_to_the_app(restored, monkeypatch) == ("rolled_back", stage_id, "swap_failed")
        sizes.append(len(state_text(restored.root)))
    assert max(sizes) - min(sizes) < 100, sizes
    assert word(restored) == "EMAIL_TAKEN"
    print_success(f"{sizes[-1]} bytes")


def test_a_restore_that_owes_nobody_is_not_carried(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) The first gave the owner their account: a second one cancelled leaves no state, one undone says so, as ever."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    assert step(owner, restored)[0].owner_outcome == "sent", "precondition"
    cli.point_at(monkeypatch, restored.root)
    for end, name in ((cancelled, "none"), (not_put_in_place, "rolled_back")):
        another_copy(restored, checked, base.OTHER_STAGE)
        assert confirm_over(restored).owner_owed is None
        end(restored)
        assert read_by_a_program(restored, capsys)["state"] == name
    print_success("nobody carried")


def test_the_start_that_undoes_a_second_restore_gives_the_owner_the_account_not_given_yet(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) The first restore was never refused, only interrupted: that same start finishes it."""
    restored = owing(tmp_path, databases, checked, monkeypatch, None)
    confirm_over(restored)
    first_start_failed(restored)
    assert step(owner, restored)[0].owner_outcome == "sent" and word(restored) is None
    assert_the_owner(restored)
    assert [mail.to for mail in outbox.attempts] == [OWNER_EMAIL]
    print_success("given")


# --- Who asks about the second restore ------------------------------------------------


def told_to_the_app(restored: Restored, monkeypatch: pytest.MonkeyPatch) -> tuple[str, str | None, str | None]:
    """What the app's status route says of the last restore."""
    monkeypatch.setattr(routes, "get_data_dir", lambda: restored.root)
    status = routes.get_restore_status(None)
    return status.state, status.stage_id, status.reason


def told_to_the_panel(restored: Restored, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str | None, str | None]]:
    """What the hosting panel reads of the last restore: the instance's status, then the restore's own route."""
    monkeypatch.setattr(panel, "get_data_dir", lambda: restored.root)
    monkeypatch.setattr(panel_restore, "get_data_dir", lambda: restored.root)

    async def summary() -> Any:
        engine = create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)
        async with AsyncSession(engine) as session:
            return await panel._restore_summary(session)

    return [(read.state, read.stage_id, read.reason) for read in (run(summary()), panel_restore.get_panel_restore_status(None))]


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_the_hosting_panel_reads_the_first_restore_again(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) Its two routes say what they said before the second restore, never what became of that one."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    before = told_to_the_panel(restored, monkeypatch)
    assert before == [("committed", restored.instance.stage_id, "owner_assignment" if closing else None), ("committed", restored.instance.stage_id, None)], "precondition"
    confirm_over(restored)
    assert [read[:2] for read in told_to_the_panel(restored, monkeypatch)] == [("pending", base.OTHER_STAGE)] * 2
    not_put_in_place(restored)
    assert told_to_the_panel(restored, monkeypatch) == before
    print_success("the first again")


# =============================================================================
# (j) Whether the owner's address is confirmed, for the hosting panel
# =============================================================================


def confirmed(restored: Restored, monkeypatch: pytest.MonkeyPatch) -> bool | None:
    monkeypatch.setattr(panel, "get_data_dir", lambda: restored.root)

    async def answer() -> bool | None:
        async with AsyncSession(create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)) as session:
            return await panel._owner_email_confirmed(session)

    return run(answer())


def choose_a_password(restored: Restored, instance_owner: ModuleType, outbox: Outbox, now: datetime | None = None) -> None:
    """The owner opens the link they received and chooses a password."""
    token = outbox.token_of()

    async def choose() -> None:
        async with AsyncSession(create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool)) as session:
            assert await instance_owner.user_service.complete_password_reset(session, token, "Chosen-Pass-2026!", now=now) is not None

    run(choose())


def forget_the_password(restored: Restored, monkeypatch: pytest.MonkeyPatch, outbox: Outbox, now: datetime) -> None:
    """The owner asks «forgot password» instead of opening the link of the restore, and receives another."""
    monkeypatch.setattr(flows, "send_email", outbox.send_email)
    monkeypatch.setattr(flows, "FORGOT_BY_MAILBOX", SlidingWindowLimiter(3, 3600, max_keys=10))
    monkeypatch.setattr(delivery, "INSTANCE_BUDGET", SlidingWindowLimiter(50, 3600, max_keys=1))
    before = len(outbox.attempts)
    run(flows.forgotten_password_work(OWNER_EMAIL, engine=create_async_engine(f"sqlite+aiosqlite:///{restored.database}", poolclass=NullPool), now=now))
    assert [mail.to for mail in outbox.attempts[before:]] == [OWNER_EMAIL], "precondition: the email went"


def vouched_for(restored: Restored) -> None:
    """The restored owner's account as if a link sent to the owner's address had been opened."""
    with closing(sqlite3.connect(restored.database)) as conn, conn:
        conn.execute("UPDATE users SET email = ?, is_instance_owner = 1, is_active = 1, is_superuser = 1, email_verified_at = '2026-10-20 10:00:00.000000' WHERE id = ?", (OWNER_EMAIL, restored.chosen_id))
        conn.execute(
            "INSERT INTO account_tokens (purpose, token_hash, user_id, email, grants_admin, created_at, expires_at, sent_at, consumed_at)"
            " VALUES ('email_change', 'zq-vouched', ?, ?, 0, '2026-10-20 09:00:00.000000', '2126-10-20 09:00:00.000000', '2026-10-20 09:00:00.000000', '2026-10-20 10:00:00.000000')",
            (restored.chosen_id, OWNER_EMAIL),
        )


@pytest.mark.parametrize("back_in", ["restore-link", "forgotten-password"])
def test_the_address_is_confirmed_once_the_owner_opens_a_link_they_received(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner, back_in):
    """(j) Nothing while the owner waits for the account; then False, whatever was in the database; True after the link of the
    restore, or after the one of «forgot password» that took its place."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    vouched_for(restored)
    assert (word(restored), confirmed(restored, monkeypatch)) == ("pending", None)
    step(owner, restored)
    assert (word(restored), confirmed(restored, monkeypatch)) == (None, False)
    moment = datetime.now(UTC) + timedelta(minutes=10)
    if back_in == "forgotten-password":
        forget_the_password(restored, monkeypatch, outbox, moment)
        assert confirmed(restored, monkeypatch) is False, "asked, not used"
    choose_a_password(restored, instance_owner, outbox, moment)
    assert confirmed(restored, monkeypatch) is True
    print_success("None, False, True")


@pytest.mark.parametrize(("outcome", "closing"), [CLOSED[0], CLOSED[2]])
def test_nothing_is_said_of_the_address_while_a_restore_owes_the_owner(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(j) Also while a second restore waits over it, and once that one was undone."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    cases.execute(restored.database, f"UPDATE users SET email = 'zq-elsewhere@example.com' WHERE email = '{OWNER_EMAIL}'")
    vouched_for(restored)
    assert (word(restored), confirmed(restored, monkeypatch)) == (closing, None)
    confirm_over(restored)
    assert confirmed(restored, monkeypatch) is None
    not_put_in_place(restored)
    assert confirmed(restored, monkeypatch) is None
    print_success("nothing said")


def test_nothing_is_said_of_the_address_while_a_restore_is_under_way_or_cannot_be_read(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner):
    """(j) A restore that only waits for the next start changes nothing: the data serving is still the one that says it."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    step(owner, restored)
    choose_a_password(restored, instance_owner, outbox)
    another_copy(restored, checked, base.OTHER_STAGE)
    confirm_over(restored)
    assert confirmed(restored, monkeypatch) is True, "it waits"
    for status in ("applying", "applied", "rolling_back"):
        state = base.apply_module().read_restore(restored.root)
        base.apply_module()._write_state(restored.root, state.model_copy(update={"status": status}))
        assert confirmed(restored, monkeypatch) is None, status
    base.state_file(restored.root).write_text("{", encoding="utf-8")
    assert confirmed(restored, monkeypatch) is None, "unreadable"
    print_success("nothing said")


@pytest.mark.parametrize("first", ["settled", "none"])
def test_without_an_owner_still_owed_the_hosting_panel_reads_the_restore_undone(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, first):
    """(i) GUARD: nothing to give back, so ``rolled_back`` stays, with its stage and its reason, on both routes and at every
    later start: a panel counts on it to try that restore again."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    assert step(owner, restored)[0].owner_outcome == "sent", "precondition"
    if first == "none":
        base.state_file(restored.root).unlink()
    cli.point_at(monkeypatch, restored.root)
    another_copy(restored, checked, base.OTHER_STAGE)
    confirm_over(restored)
    not_put_in_place(restored)
    for _again in range(2):
        assert told_to_the_panel(restored, monkeypatch) == [("rolled_back", base.OTHER_STAGE, "swap_failed")] * 2
        start(restored, 5)
    print_success("rolled back, at rest")


@pytest.mark.parametrize(("outcome", "closing"), [case for case in OWED if case.id in ("refused", "nobody-picked")])
def test_whoever_asks_about_the_second_restore_reads_that_it_was_undone(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) The page that restarted the server (its ticket), the Restore card, the administrator's notice, the terminal that
    waits and ``backup pending`` say «rolled back», never that a restore succeeded."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    capsys.readouterr()
    confirm_over(restored)
    apply = base.apply_module()
    monkeypatch.setattr(routes, "get_data_dir", lambda: restored.root)
    _state, ticket = apply.prepare_restart(data_dir=restored.root)
    not_put_in_place(restored)
    told = routes.get_restore_outcome(Response(), ticket)
    assert (told.state, told.reason) == ("rolled_back", "swap_failed")
    status = routes.get_restore_status(None)
    assert (status.state, status.stage_id, status.reason, status.safety_backup_restored) == ("rolled_back", base.OTHER_STAGE, "swap_failed", True)
    undone = apply.read_restore(restored.root).undone
    assert [(notice.notice_id, notice.event) for notice in admin_notices.restore_notices(restored.root)] == [("backup.restore_rolled_back", undone.finished_at.isoformat())]
    capsys.readouterr()
    assert backup_restart._follow(restored.root, base.OTHER_STAGE, float("inf"), None) == 1
    assert "The restore was rolled back" in capsys.readouterr().out
    printed = recover.go(capsys, "pending").out
    assert printed.startswith("⚠️  The last restore was rolled back on ") and "(swap_failed)" in printed.splitlines()[0], printed
    assert "\n✅ The restore before it was applied on " in printed and "The last restore was applied" not in printed, printed
    # The numbers of one that cancelled itself for room are of the same restore.
    first = apply.read_restore(restored.root)
    apply._write_state(restored.root, first.model_copy(update={"undone": undone.model_copy(update={"reason": "allowed_backups_not_enough", "removed_backups": 2})}))
    assert (routes.get_restore_status(None).removed_backups, routes.get_restore_outcome(Response(), ticket).removed_backups) == (2, 2)
    print_success("rolled back")


def test_what_is_kept_inside_the_state_is_shown_to_no_program(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) Neither what is carried nor what was undone adds a key or a value to the line of ``pending --json``."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "none")
    keys = set(recover.the_line(recover.go(capsys, "pending", "--json")))
    carried = confirm_over(restored)
    inside = {str(value) for value in carried.owner_owed.model_dump(mode="json").values()} - {str(value) for value in carried.model_dump(mode="json", exclude={"owner_owed"}).values()}
    assert restored.instance.stage_id in inside, "barrier: values of the first restore alone"
    for shown in ("waiting", "undone"):
        if shown == "undone":
            not_put_in_place(restored)
        line = recover.the_line(recover.go(capsys, "pending", "--json"))
        text = json.dumps(line)
        assert set(line) == keys and "owner_owed" not in text and "undone" not in text
        assert (restored.instance.stage_id in text, base.OTHER_STAGE in text) == (False, False), text
        if shown == "waiting":
            assert carried.owner_owed.finished_at.strftime("%Y-%m-%dT%H:%M") not in text, text
    print_success("nothing more")


def test_an_earlier_version_reads_the_state_and_drops_what_it_does_not_know(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) Going back to a version without the two inner fields: the state is readable there, and rewritten it has neither."""
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    confirm_over(restored)
    state = base.apply_module().RestoreState
    new = {"owner_owed", "undone"}
    assert new <= set(state.model_fields)
    before = create_model("RestoreStateOfBefore", __config__=state.model_config, **{name: (info.annotation, info) for name, info in state.model_fields.items() if name not in new})
    read = before.model_validate_json(state_text(restored.root))
    assert (read.status, read.stage_id) == ("pending", base.OTHER_STAGE)
    base.state_file(restored.root).write_text(read.model_dump_json(), encoding="utf-8")
    assert base.apply_module().read_restore(restored.root).owner_owed is None
    print_success("readable")


# --- What a person reads --------------------------------------------------------------


@pytest.mark.parametrize(("outcome", "closing"), OWED)
def test_pending_says_that_the_instance_stays_closed_and_the_cancel_what_comes_back(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, outcome, closing):
    """(i) While the second waits: why LibreFolio serves nothing, and how to give the owner an account first. After the
    cancel: what the first restore still waits for, in the same words as ``backup pending``."""
    restored = owing(tmp_path, databases, checked, monkeypatch, outcome)
    first = recover.go(capsys, "pending").out
    confirm_over(restored)
    waiting = recover.go(capsys, "pending").out
    assert waiting.startswith("⏳ A restore waits for the next start of the server\n"), waiting
    assert ("LibreFolio serves no data" in waiting) is (closing is not None), waiting
    if closing is not None:
        assert_shape(last_message(waiting))
        assert waiting.endswith("\n\n👉 To give the owner an account first, drop this restore:\n      ./dev.py backup pending --cancel\n"), waiting
    ran = recover.go(capsys, "pending", "--cancel")
    assert ran.code == 0 and ran.out.startswith("✅ The restore waiting for the next start was dropped"), ran.out
    dropped, _blank, back = ran.out.partition("\n\n")
    assert "\n" not in dropped and back and first.endswith(back), f"{ran.out}\n---\n{first}"
    print_success("said")


def test_the_guard_stays_shut_through_a_second_restore(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """(i) The real probe of a start, before the second restore, while it waits, and after its cancel."""
    for name in ("_owner_problem", "_interrupted", "_owner_checked_at"):
        monkeypatch.setattr(restore_guard, name, getattr(restore_guard, name))
    restored = owing(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    for act in (lambda: None, lambda: confirm_over(restored), lambda: cancelled(restored)):
        act()
        assert restore_guard.probe_owner_assignment(restored.root) == "EMAIL_TAKEN"
        assert (restore_guard.restore_interrupted(), restore_guard.restore_interrupted_reason()) == (True, "owner_assignment")
    print_success("shut")


# =============================================================================
# (k) The password proved when the restore was confirmed (161-H2)
# =============================================================================

MARK = "SELECT token_hash FROM account_tokens WHERE purpose = 'password_reset' AND user_id = {user_id} AND email = '{email}' AND created_at = expires_at AND revoked_at = created_at AND sent_at IS NULL AND consumed_at IS NULL AND created_by_user_id IS NULL"


def assert_the_owner_with_their_password(restored: Restored) -> None:
    """The chosen account is the owner's as in (a), but for the very hash of the backup, which opens it."""
    row = user_row(restored.database, restored.chosen_id)
    assert (row["email"], row["is_superuser"], row["is_active"], row["is_instance_owner"]) == (OWNER_EMAIL, 1, 1, 1), f"the owner's address, an active administrator, the owner: {row}"
    assert row["hashed_password"] == restored.backup_hashes[CHOSEN["username"]] and auth_service.verify_password(base.BACKUP_PASSWORD, row["hashed_password"]), "[new] 161-H2: the backup's password opens the account"
    assert owners(restored.database) == [restored.chosen_id], "the only owner"
    linked = base.links_of(restored.database)
    assert linked == {name: set() if name == CHOSEN["username"] else set(base.PROVIDERS) for name in linked}, f"no person of a provider opens it: {linked}"


def assert_one_mark(restored: Restored) -> str:
    """The one ``password_reset`` row of the account is a mark: never a link, never sent. Its hash."""
    marks = cases.rows_of(restored.database, MARK.format(user_id=restored.chosen_id, email=OWNER_EMAIL))
    assert [row[0] for row in reset_links(restored.database, restored.chosen_id)] == [row[0] for row in marks] and len(marks) == 1, f"one mark and no link: {reset_links(restored.database, restored.chosen_id)}"
    return marks[0][0]


@pytest.mark.parametrize("notice", ["goes", "refused", "email-off"])
def test_a_proved_password_goes_on_opening_the_owner_s_account(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, notice):
    print_section(f"(k) 161-H2 the password stays, the notice: {notice}")
    if notice != "email-off":
        email_ready(monkeypatch)
    if notice == "refused":
        outbox.failure = RuntimeError("161h2 smtp down")
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    tokens = spied_tokens(monkeypatch)
    sessions_before = user_row(restored.database, restored.chosen_id)["session_version"]
    returned, events = step(owner, restored)
    assert returned is not None and (returned.status, returned.owner_user_id, returned.owner_outcome) == ("committed", restored.chosen_id, "password_kept"), f"[new] 161-H2: {returned}"
    assert_the_owner_with_their_password(restored)
    mark = assert_one_mark(restored)
    assert mark != restored.planted and tokens == [], "the planted link is gone and none was issued"
    assert user_row(restored.database, restored.chosen_id)["session_version"] > sessions_before, "the sessions end"
    assert [(mail.to, mail.user_id, mail.content.kind) for mail in outbox.attempts] == ([] if notice == "email-off" else [(OWNER_EMAIL, restored.chosen_id, "instance_restored")]), f"the notice, to the owner's address: {outbox.attempts}"
    assert (len(not_sent_events(events)), len([event for event in events if "was not sent" in event["event"]])) == (0, 0 if notice == "goes" else 1), f"a warning when it did not go, and no command to run: {events}"
    assert word(restored) is None, "the instance serves"
    told = ("committed", restored.instance.stage_id, None)
    assert (told_to_the_app(restored, monkeypatch), told_to_the_panel(restored, monkeypatch)) == (told, [told] * 2), "the app and the hosting panel read what they read after any restore that ended well"
    assert base.apply_module().owner_pending(restored.root) is None and step(owner, restored)[0] is None, "the next start has nothing to do"
    assert_no_secret_where_we_write(restored, capsys, monkeypatch, base.BACKUP_PASSWORD, restored.backup_hashes[CHOSEN["username"]], mark)
    assert not secret_in(events, OWNER_EMAIL) and not secret_in(events, CHOSEN["username"]), "no address nor name in the log"
    print_success("password_kept")


def test_after_a_crash_before_the_record_the_password_still_stays(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    apply = base.apply_module()
    real = apply.record_owner_outcome
    with monkeypatch.context() as patched:
        patched.setattr(apply, "record_owner_outcome", lambda *_args: (_ for _ in ()).throw(OSError("161h2 the record could not be written")))
        assert step(owner, restored)[0] is None and word(restored) == "pending", "precondition: given, not recorded"
    assert apply.record_owner_outcome is real
    first = assert_one_mark(restored)
    returned, _events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "password_kept", f"the next start finishes: {returned}"
    assert assert_one_mark(restored) != first, "one mark, the last"
    assert_the_owner_with_their_password(restored)
    assert [mail.content.kind for mail in outbox.attempts] == ["instance_restored"] * 2, "one more notice, no harm"
    print_success("called again: the password stays")


def test_only_the_chosen_id_goes_to_the_function_that_keeps_the_password(tmp_path, databases, checked, monkeypatch, outbox, owner, instance_owner):
    """Its sister is not called at all; a restore without a proved password calls the sister alone."""
    email_ready(monkeypatch)
    seen: list[tuple[str, tuple, dict]] = []

    def spied(name: str) -> None:
        real = getattr(instance_owner, name, None)
        assert real is not None, f"[new] 161-H2: instance_owner has no {name}"

        async def spy(session: AsyncSession, *args: Any, **kwargs: Any) -> Any:
            seen.append((name, args, kwargs))
            return await real(session, *args, **kwargs)

        monkeypatch.setattr(instance_owner, name, spy)

    for name in ("assign_owner_keeping_password", "assign_owner_and_send_reset"):
        spied(name)
    for proved, name in ((True, "assign_owner_keeping_password"), (False, "assign_owner_and_send_reset")):
        seen.clear()
        restored = restored_instance(tmp_path / name, databases, checked, monkeypatch, proved=proved)
        step(owner, restored)
        assert seen == [(name, (restored.chosen_id,), {})], f"proved {proved}: {seen}"
    print_success("each start calls its own")


def test_a_refused_owner_recovered_by_command_gets_the_link(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """``LIBREFOLIO_ADMIN_EMAIL`` became another account's address after the commit: refused, and nothing changed. Once it is
    put right, the command that tries again drops the proof (161-H1): the password is closed and the link goes out."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    elsewhere = "zoe.161h2@example.com"
    cases.execute(restored.database, f"UPDATE users SET email = '{elsewhere}' WHERE username = 'zoe_admin'")
    cases.owner_email_is(monkeypatch, elsewhere)
    before = snapshot(restored.database)
    returned, _events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "error:EMAIL_TAKEN" and word(restored) == "EMAIL_TAKEN", f"refused, closed: {returned}"
    assert snapshot(restored.database) == before and outbox.attempts == [], "nothing changed, nothing sent"
    cases.owner_email_is(monkeypatch, OWNER_EMAIL)
    cli.point_at(monkeypatch, restored.root)
    ran = recover.go(capsys, "pending", "--recover", "owner")
    assert (ran.code, base.apply_module().read_restore(restored.root).owner_outcome) == (0, "sent"), f"{ran.out}{ran.err}"
    assert_the_owner(restored)
    assert_one_live_link(restored)
    print_success("--recover owner: the link")


def test_an_owner_named_by_hand_gets_the_link(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """The operator names the very account the restore waits to give with its password: the command sends the link."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    done, said = reassign(restored, monkeypatch, capsys, CHOSEN["username"])
    assert done and base.apply_module().read_restore(restored.root).owner_outcome == "sent", said
    assert_the_owner(restored)
    assert_one_live_link(restored)
    print_success("reassign-owner: the link")


def test_with_the_password_kept_the_hosting_panel_reads_no_until_a_link_is_used(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner):
    """Whatever the database said before; and no link waits for the owner. «Forgot password» goes a minute after the start."""
    print_section("(k) 161-H2 owner_email_confirmed")
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    vouched_for(restored)
    assert (word(restored), confirmed(restored, monkeypatch)) == ("pending", None)
    step(owner, restored)
    assert (word(restored), confirmed(restored, monkeypatch)) == (None, False)
    moment = datetime.now(UTC) + timedelta(seconds=2)
    forget_the_password(restored, monkeypatch, outbox, moment)
    assert confirmed(restored, monkeypatch) is False, "asked, not used"
    choose_a_password(restored, instance_owner, outbox, moment)
    assert confirmed(restored, monkeypatch) is True
    print_success("None, False, True")


def test_a_second_restore_cancelled_leaves_the_owner_as_the_first_one_did(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    step(owner, restored)
    mark = assert_one_mark(restored)
    another_copy(restored, checked, base.OTHER_STAGE)
    confirm_over(restored)
    assert confirmed(restored, monkeypatch) is False, "it waits: the data serving is still the one that says it"
    cancelled(restored)
    assert (word(restored), confirmed(restored, monkeypatch), assert_one_mark(restored)) == (None, False, mark)
    assert_the_owner_with_their_password(restored)
    print_success("cancelled: still no, still the password")


def test_a_restore_carried_through_a_second_one_still_keeps_the_password(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    """The second is confirmed before the owner has the account, then cancelled: the proof was carried with the first."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True)
    another_copy(restored, checked, base.OTHER_STAGE)
    confirm_over(restored)
    assert word(restored) == "pending", "precondition: the first still owes the owner"
    cancelled(restored)
    returned, _events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "password_kept", f"{returned}"
    assert_the_owner_with_their_password(restored)
    print_success("carried, given back, kept")


def test_a_mark_the_backup_carries_gives_way_to_the_one_of_this_restore(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner):
    email_ready(monkeypatch)

    def carried(copy: Path) -> None:
        at = "2026-10-20 09:00:00.000000"
        cases.execute(copy, f"INSERT INTO account_tokens (purpose, token_hash, user_id, email, grants_admin, created_at, expires_at, revoked_at) VALUES ('password_reset', 'zq-carried-mark', {CHOSEN['user_id']}, '{OWNER_EMAIL}', 0, '{at}', '{at}', '{at}')")

    restored = restored_instance(tmp_path, databases, checked, monkeypatch, proved=True, in_the_copy=carried)
    assert "zq-carried-mark" in [row[0] for row in reset_links(restored.database, restored.chosen_id)], "precondition: the commit leaves it"
    step(owner, restored)
    assert assert_one_mark(restored) != "zq-carried-mark" and confirmed(restored, monkeypatch) is False
    print_success("one mark, this restore's")


# =============================================================================
# (e) Only the chosen id goes to A
# =============================================================================


def test_only_the_chosen_id_goes_to_a_on_a_fresh_session(tmp_path, databases, checked, monkeypatch, capsys, outbox, owner, instance_owner):
    """(e) B5-1e: the real function is wrapped by a spy: it is called once with the chosen account's id as its only
    argument besides the session (no ``since``, no ``now``, no keyword), on a fresh ``AsyncSession`` with nothing pending in
    it; and a second start calls it again with a session of its own."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch)
    real = instance_owner.assign_owner_and_send_reset
    seen: list[dict[str, Any]] = []

    async def spy(session: AsyncSession, *args: Any, **kwargs: Any) -> Any:
        seen.append({"session": session, "args": args, "kwargs": kwargs, "fresh": not (session.new or session.dirty or session.deleted or session.in_transaction()), "is_async_session": isinstance(session, AsyncSession)})
        return await real(session, *args, **kwargs)

    monkeypatch.setattr(instance_owner, "assign_owner_and_send_reset", spy)
    returned, _events = step(owner, restored)
    assert returned is not None and returned.owner_outcome == "sent", f"the round went through the spy: {returned}"
    assert [(call["args"], call["kwargs"], call["fresh"], call["is_async_session"]) for call in seen] == [((restored.chosen_id,), {}, True, True)], f"only the chosen id, nothing else, a fresh session: {seen}"
    # A restart half way: the state forgets the outcome; the call is repeated with a new session.
    apply = base.apply_module()
    record = json.loads(state_text(restored.root))
    record["owner_outcome"] = None
    base.state_file(restored.root).write_text(json.dumps(record), encoding="utf-8")
    assert apply.read_restore(restored.root).owner_outcome is None
    step(owner, restored)
    assert len(seen) == 2 and seen[1]["session"] is not seen[0]["session"], "a session of its own at each start"
    assert [(call["args"], call["kwargs"]) for call in seen] == [((restored.chosen_id,), {})] * 2, f"the same, only the id: {seen}"
    print_success("A receives the chosen id only")
