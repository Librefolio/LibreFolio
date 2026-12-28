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

Pure: the data directory is under ``tmp_path`` (the helpers of ``test_backup_apply.py``), the restore is real, only the
mail is fake. No lane database, no server, no network.
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib
import json
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from structlog.testing import capture_logs

from backend.app.services.accounts import auth_service, token_service, user_service
from backend.app.services.email import delivery, smtp
from backend.app.services.email.messages import EmailContent
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_services import test_session_version as sessions
from backend.test_scripts.test_utilities import test_backup_cli as cli
from backend.test_scripts.test_utilities import test_backup_cli_recover as recover
from backend.test_scripts.test_utilities.test_cli_output import assert_shape
from backend.test_scripts.test_utils import print_section, print_success
from scripts import backup_cli, user_cli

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


def restored_instance(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, *, holder: str | None = None) -> Restored:
    """The backup's accounts given the backup's password, a planted reset token for the chosen account, the restore
    confirmed from the app naming the chosen account, applied and committed. ``holder``: the username of another account of
    the backup that holds the owner's address (the check's report, hand-made, still says none does)."""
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
    state, _events = base.committed_after(apply, instance, owner_user_id=chosen_id)
    assert (state.status, state.owner_user_id, state.owner_outcome) == ("committed", chosen_id, None), f"precondition: committed, the owner chosen, nothing recorded yet: {state}"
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


def refused(tmp_path: Path, databases: cases.Databases, checked: base.Checked, monkeypatch: pytest.MonkeyPatch, *, code: str = "USER_NOT_FOUND", holder: str | None = None) -> Restored:
    """A closed instance: the chosen account is gone and the restore recorded ``error:<code>``."""
    email_ready(monkeypatch)
    restored = restored_instance(tmp_path, databases, checked, monkeypatch, holder=holder)
    gone(restored)
    with_outcome(restored, user_id=restored.chosen_id, outcome=f"error:{code}")
    cli.point_at(monkeypatch, restored.root)
    return restored


def recover_owner(capsys: pytest.CaptureFixture[str], *options: str) -> tuple[recover.Ran, list[dict[str, Any]]]:
    """``backup pending --recover owner``, and every line it logged at any level."""
    with capture_logs() as events:
        ran = recover.go(capsys, "pending", *options, "--recover", "owner")
    return ran, list(events)


def names_nobody(text: str, events: list[dict[str, Any]]) -> None:
    """Neither a username nor an address in ``text`` or in the log, and no account's id in the log."""
    assert events, "barrier: the command logged"
    logged = [event for event in events if {"user_id", "username", "email", "owner_id", "account_id"} & set(event)]
    assert logged == [], f"a line of the log names an account: {logged}"
    said = [name for name in (CHOSEN["username"], NAMED["username"], OWNER_EMAIL) if name in text or name in repr(events)]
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
    the restore's choice, so the instance stays closed."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    cases.execute(restored.database, f"UPDATE users SET is_instance_owner = 1 WHERE id = {NAMED['user_id']}")
    data = snapshot(restored.database)
    ran, _events = recover_owner(capsys, "--json")
    line = recover.the_line(ran)
    state = base.apply_module().read_restore(restored.root)
    assert (ran.code, line["error"], line["owner_refusal"], line.get("owner_changed", "<missing>")) == (5, "owner_assignment_failed", "user_not_found", False), line
    assert (state.owner_user_id, state.owner_outcome) == (restored.chosen_id, "error:USER_NOT_FOUND"), "the restore's choice stays"
    assert base.apply_module().owner_assignment_problem(restored.root) == "USER_NOT_FOUND", "the instance stays closed"
    assert (snapshot(restored.database), outbox.attempts) == (data, []), "not a row changed, no email"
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
    operator knows what to free, and the same word at every run. Freed, the word is the true one: nobody is there to take."""
    restored = refused(tmp_path, databases, checked, monkeypatch)
    cases.execute(restored.database, f"UPDATE users SET username = '{OWNER_EMAIL.upper()}' WHERE id = {NAMED['user_id']}")
    data = snapshot(restored.database)
    for turn in ("first", "second"):
        ran, _events = recover_owner(capsys, "--json")
        assert (ran.code, recover.the_line(ran)["owner_refusal"]) == (5, "email_taken"), f"the {turn} run: {ran.out}"
    assert snapshot(restored.database) == data, "nothing changed"
    cases.execute(restored.database, f"UPDATE users SET username = 'zoe_renamed' WHERE id = {NAMED['user_id']}")
    ran, _events = recover_owner(capsys, "--json")
    assert (ran.code, recover.the_line(ran)["owner_refusal"]) == (5, "user_not_found"), f"freed: {ran.out}"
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
