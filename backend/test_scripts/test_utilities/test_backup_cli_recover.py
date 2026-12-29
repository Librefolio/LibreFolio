"""
``dev.py backup pending --json`` and ``backup pending --recover <choice>`` (workstream B, lot B5-2; interface
``B-b52-interface.md``). Selector: ``utils backup-cli-recover``.

Written before the code (red until lot B5-2 lands): ``--json`` does not exist, and ``--recover`` is still a bare flag
that takes no argument, so argparse refuses what the tests give it and each test fails on its own with that message.
The human messages are not final: the tests pin exit codes, the one-line JSON object, what is on disk, and the stable
codes already on a ❌ line (``restore_nothing_to_recover``, ``restore_in_use``, ``restore_apply_failed``).

(a) ``pending --json`` (a read): exactly one line on standard output, ``\\n`` at its end, valid JSON, no ANSI escape, no
    other byte. Keys, always present: ``state`` (``none``, ``pending``, ``in_progress``, ``committed``, ``rolled_back``,
    ``unreadable``), ``reason`` (the rollback reason of ``rolled_back``, the unreadable reason ``io`` / ``not_a_file`` /
    ``invalid`` of ``unreadable``, else ``null``), ``waiting``, ``backup_created_at`` (ISO 8601 UTC with ``Z``;
    ``null`` for ``none`` and ``unreadable``), ``safety_copy`` (``{"present", "at"}``: whether the safety backup
    the readable state names is still kept, and when it was made; ``.restore/previous/`` never counts), ``choices`` (``[]``,
    ``["cancel"]`` for ``pending``, ``["previous"]`` for ``unreadable``), ``newest_safety_backup`` (``{"present", "at"}``:
    the newest safety backup in ``backups/``, of any restore, whatever the state; ``present`` is ``null`` when none was
    found and something there could not be read), ``previous_moves_data`` (``false``: what ``--recover previous`` does to
    the data), ``owner_refusal`` (why the owner has no account after a committed restore, or ``null``: (h)) and
    ``owner_changed`` (whether a command put another account than the restore's choice in the state: (i)). Exit 0
    whenever the line was printed, an unreadable state included; nothing is written to the data directory. The log lines
    of the modules the command calls (the unreadable state logs an error; the standard output is where a logging handler
    of the application writes) never reach standard output.
(b) Privacy: ``confirmed_by`` (``alice@example.test``), the data directory (a distinctively named folder), the stage
    id and the names of the safety backups are in neither the line nor, for ``pending --json``, standard error.
(c) A data directory that is missing, or is no folder: standard output stays empty, the cause is on standard error, exit
    5. Usage errors are argparse's (exit 2): ``--json`` with ``--cancel``, ``--recover`` without an argument,
    ``--recover`` with ``--cancel``. The choice word is not an argparse ``choices``: an unknown word is exit 4.
(d) ``--recover previous``: with an unreadable state (each reason) exit 0, the state kept aside, no data moved; with
    data an earlier version left in ``.restore/previous/``, exit 5 ``restore_apply_failed`` and nothing touched; run again, exit 3 and the data directory byte for byte as the first run left it. A readable state: exit 4;
    none: exit 3; an unknown word: exit 4 whatever the state; ``--recover cancel`` on a pending restore: exit 0, dropped
    with its copy, again exit 3; on an unreadable state exit 4; a server serving the data directory: exit 5, nothing
    moved; an ``OSError``: exit 5, nothing claimed done. It never asks anything.
(e) With ``--json``, one line again: the state AFTER the action, ``recover`` = ``{"choice", "done"}``, and ``error``
    (``nothing_to_recover``, ``choice_not_valid``, ``restore_in_use``, ``restore_apply_failed``, ``failed``) when the exit
    code is not 0. One more key, ``owner_link``, belongs to ``--recover owner`` alone (see (g)). (f) Without ``--json`` the
    same codes, today's human text (a ✅ line when done, a ❌ line when not).

(g) Lot B5-1b (interface ``B-b51-interface.md`` §9.2; written RED before it): ``--recover owner``, the way out of an
    ``owner_outcome`` of ``error:<CODE>`` (a committed restore confirmed from the app, an owner named). The snapshot of
    exactly that state is ``reason: "owner_assignment"``, ``choices: ["owner"]`` (no code, name, id or link anywhere); every
    other committed state keeps ``reason: null``, ``choices: []``. ``--recover owner`` where the state does not offer it:
    exit 4 ``choice_not_valid`` (no state at all: exit 3), nothing changes — and a second run after a success is such a
    state (exit 4); a race lost to another reset (``RestoreOwnerNotFailedError``): exit 3; ``owner.lock`` held: exit 5
    ``restore_in_use``; ``OSError``/``BackupPathError``: exit 5 ``failed``. Offered: the outcome is cleared; a server
    serves the data directory: nothing else, A not called, exit 0 and one ✅ line; nobody serves: the step runs at once
    (A's function played by a fake behind ``owner._assign_owner``): outcome recorded (``sent`` or ``link_only``), not
    ``error:`` -> exit 0 and the lines ``_print_owner_outcome`` prints for it (R13: for ``link_only`` one ⚠️ line naming
    ``user owner-link``, never a link, a path or a token anywhere: the fake result carries a stray
    ``reset_path`` canary and a stale state may carry an ``owner_reset_path`` key, neither reaches the state file, the
    output or the log); ``error:`` again ->
    exit 5 ``owner_assignment_failed`` and a ❌ line with the code; nothing recorded (A missing, a transient failure) ->
    exit 0 and a ⏳ line. With ``--json`` one line that names no code, name, address, id or link, and the log lines of the
    modules never reach standard output.
    Lot CL-12 (written RED before it): the line also has a top-level ``owner_link``, ``sent``
    when the outcome recorded is ``sent`` and ``not_sent`` when it is ``link_only`` (that word never reaches the line),
    present only when this very command set the owner's account, exit 0 either way. Absent, not null, everywhere else: a
    server serving, A refusing again, nothing recorded, the account set by someone else meanwhile, exit 3 or 4, ``--recover
    previous`` and ``cancel``, ``pending --json`` alone, a state that already records an outcome included. No reason key
    beside it, and ``recover`` stays ``{"choice", "done"}``.

(h) ``owner_refusal`` (request 161 of the cloud): one word for each refusal of the assignment (``email_taken``,
    ``user_not_found``, ``not_managed``, ``owner_email_not_set``; ``unknown`` for a code this version does not know),
    ``pending`` until a start gives the account, ``no_account`` when a managed instance restored a backup and nobody is
    recorded as its owner now, by its database and not by what the restore recorded; ``null`` otherwise, and when the
    database cannot tell. ``reason`` and ``choices`` stay as they were. A read: nothing written.

(i) ``owner_changed`` (request 161, point 1): ``true`` when the state records it, ``false`` when it does not or there is no
    restore, ``null`` when the state cannot be read or an earlier version wrote it, without the field.

(j) ``--recover new_owner`` and ``--yes`` (request 161, point 2): what it does is ``test_backup_owner_real.py``'s, on a real
    restored database; here its usage. ``--yes`` goes with ``new_owner`` only, and ``new_owner`` needs it with ``--json`` or
    without a terminal to ask on: exit 2, on standard error, before anything is read. Where the state does not offer it,
    exit 4 (3 without a restore), as for every choice, and no question.

Pure, as ``test_backup_cli_restore.py``, whose fixtures and helpers are imported: data directories under ``tmp_path`` seen
through ``LIBREFOLIO_DATA_DIR`` (production mode, checked); the commands run in this process through the parser
``register_subparser`` builds, standard output and standard error told apart by ``capsys``; the cases that must not hang
(a FIFO where the state should be) and the real streams run the script in a process of their own, with a timeout.
POSIX-only (modes, FIFOs).
"""

from __future__ import annotations

import argparse
import errno
import fcntl
import importlib
import json
import logging
import os
import re
import shutil
import sqlite3
import sys
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager, nullcontext
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from backend.app.services.platform.instance_backup.last_backup import SAFETY_ORIGIN
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, STATE_FILE, restore_dir, stage_data_dir, stage_dir
from backend.test_scripts.test_services import test_backup_retention as kept_backups
from backend.test_scripts.test_utilities import test_backup_cli as cli
from backend.test_scripts.test_utilities import test_backup_cli_restore as base
from backend.test_scripts.test_utils import print_section, print_success
from scripts import backup_cli

pytestmark = pytest.mark.skipif(os.name == "nt", reason="file modes and FIFOs are POSIX only")

# The fixtures of the restore tests, re-exported (autouse there, so here): the application version, no signal sent,
# no block nor restore limit inherited from a developer's shell.
app_version = cli.app_version
no_restart = base.no_restart
no_inherited_block = base.no_inherited_block
no_inherited_restore_limit = base.no_inherited_restore_limit
within_the_24_hours = base.within_the_24_hours

#: The keys of the line, always present (interface, ``backup pending --json``).
KEYS = {"state", "reason", "waiting", "backup_created_at", "safety_copy", "choices", "space", "newest_safety_backup", "previous_moves_data", "owner_refusal", "owner_changed"}
#: ``newest_safety_backup`` where ``backups/`` could be read and holds none, and where nobody can tell.
NO_SAFETY_BACKUP = {"present": False, "at": None}
NOT_KNOWN = {"present": None, "at": None}
#: What a state's ``choices`` are, by ``state``.
CHOICES = {"none": [], "pending": ["cancel"], "in_progress": [], "committed": [], "rolled_back": [], "unreadable": ["previous"]}
#: The backup the states ``base.write_state`` writes were made from.
BACKUP_AT = base.CONFIRMED_AT - timedelta(days=1)
#: Privacy canaries: nothing of these may be in what a script reads (interface: never a username, an email, a path, a stage id).
CANARY_USER = "alice@example.test"
CANARY_FOLDER = "canary-datadir-7f3a"
CANARY_STAGE = "5ca1ab1e0000000000000000c0ffee77"
CANARIES = (CANARY_USER, CANARY_FOLDER, CANARY_STAGE)
assert len(CANARY_STAGE) == 32
ISO_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z")


# =============================================================================
# Running a command, reading its line
# =============================================================================


@dataclass
class Ran:
    """What one command did: its exit code, and what it printed on each stream."""

    code: int
    out: str
    err: str

    @property
    def lines(self) -> list[str]:
        return base.said(self.out)

    @property
    def refused(self) -> list[str]:
        return [line for line in self.lines if line.startswith("❌")]


def parser() -> argparse.ArgumentParser:
    """``dev.py``'s parser with the ``backup`` group, as ``register_subparser`` declares it."""
    root = argparse.ArgumentParser(prog="dev.py")
    backup_cli.register_subparser(root.add_subparsers(dest="command"))
    return root


@pytest.fixture(autouse=True)
def asks_nothing(monkeypatch) -> None:
    """Interface: ``--recover`` never asks anything (no prompt, no terminal needed): a question is a failure."""

    def asked(*args: Any, **kwargs: Any) -> str:
        raise AssertionError("the command asked a question: --recover never asks anything")

    monkeypatch.setattr("builtins.input", asked)
    monkeypatch.setattr("getpass.getpass", asked)


def go(capsys, *argv: str) -> Ran:
    """``dev.py backup <argv>`` in this process: parsed as ``register_subparser`` declares it, then run. An argument the
    command line does not take, or an exception escaping the command (a traceback for the user), fails the test."""
    capsys.readouterr()
    try:
        args = parser().parse_args(["backup", *argv])
    except SystemExit as exc:
        pytest.fail(f"dev.py backup {' '.join(argv)}: the command line does not take these arguments (argparse exit {exc.code}): {capsys.readouterr().err[-cli.TAIL:]}")
    try:
        code = args.func(args)
    except Exception as exc:
        pytest.fail(f"dev.py backup {' '.join(argv)} raised {type(exc).__name__} ({exc}): the user would get a traceback instead of a message")
    captured = capsys.readouterr()
    return Ran(code, captured.out, captured.err)


def refused_by_parser(capsys, *argv: str) -> str:
    """The message argparse refuses ``dev.py backup <argv>`` with (exit 2); the test fails when it is accepted."""
    capsys.readouterr()
    with pytest.raises(SystemExit) as done:
        parser().parse_args(["backup", *argv])
    err = capsys.readouterr().err
    assert done.value.code == 2, f"dev.py backup {' '.join(argv)}: argparse exit 2, not {done.value.code}: {err}"
    return err


def accepts(capsys, *argv: str) -> None:
    """Barrier: the arguments of ``dev.py backup <argv>`` are read without an error (nothing runs)."""
    capsys.readouterr()
    try:
        parser().parse_args(["backup", *argv])
    except SystemExit as exc:
        pytest.fail(f"precondition: dev.py backup {' '.join(argv)} must be accepted (lot B5-2's options): argparse exit {exc.code}: {capsys.readouterr().err[-cli.TAIL:]}")


def the_line(ran: Ran) -> dict[str, Any]:
    """The one JSON object a ``--json`` command printed: exactly one line, ``\\n`` at its end, no escape sequence, no
    other control character."""
    out = ran.out
    assert out.endswith("\n") and out.count("\n") == 1, f"standard output is exactly one line ending with a line break (exit {ran.code}): {out!r}"
    assert "\x1b" not in out and all(char.isprintable() for char in out[:-1]), f"no ANSI escape, no control character on the line: {out!r}"
    try:
        line = json.loads(out)
    except ValueError:
        pytest.fail(f"the line is valid JSON (exit {ran.code}): {out!r}")
    assert isinstance(line, dict), f"the line is a JSON object: {out!r}"
    return line


def instant(value: Any) -> datetime:
    """An ISO 8601 UTC moment with ``Z``, as a datetime."""
    assert isinstance(value, str) and ISO_UTC.fullmatch(value), f"an ISO 8601 UTC moment ending with Z: {value!r}"
    return datetime.fromisoformat(value[:-1] + "+00:00")


def instance(tmp_path: Path, monkeypatch, name: str = "instance") -> Path:
    """The data directory of the commands: the production one they see."""
    return cli.point_at(monkeypatch, cli.make_data_dir(tmp_path / name))


@contextmanager
def serving(root: Path) -> Iterator[None]:
    """A server serving the data directory: its serving lock held by this process, through a descriptor of its own, as
    ``hold_serving_lock`` holds it; released at the end."""
    apply = base.apply_module()
    assert apply.hold_serving_lock(root) is True, "precondition: a server serves the data directory"
    try:
        yield
    finally:
        os.close(apply._SERVING.pop(str(root.resolve())))


# =============================================================================
# The states, each as a start leaves it on disk
# =============================================================================

Arrange = Callable[[Any, Path], None]


def _none(monkeypatch, root: Path) -> None:
    """No state file at all."""


def _status(status: str, **extra: Any) -> Arrange:
    return lambda monkeypatch, root: base.write_state(root, status, **extra)


def _unreadable(reason: str) -> Arrange:
    return lambda monkeypatch, root: base.unreadable_as(monkeypatch, root, reason)


#: Every state ``--json`` names: how it is written, its ``state``, ``reason`` and whether a backup is named.
STATES = [
    pytest.param(_none, "none", None, False, id="none"),
    pytest.param(_status("pending"), "pending", None, True, id="pending"),
    pytest.param(_status("applying"), "in_progress", None, True, id="applying"),
    pytest.param(_status("applied"), "in_progress", None, True, id="applied"),
    # The rolling-back state carries the reason it is rolled back for; ``in_progress`` has none (interface table).
    pytest.param(_status("rolling_back"), "in_progress", None, True, id="rolling_back"),
    pytest.param(_status("committed"), "committed", None, True, id="committed"),
    pytest.param(_status("rolled_back", reason="first_start_failed"), "rolled_back", "first_start_failed", True, id="rolled_back-first_start_failed"),
    pytest.param(_status("rolled_back", reason="swap_interrupted"), "rolled_back", "swap_interrupted", True, id="rolled_back-swap_interrupted"),
    pytest.param(_status("rolled_back", reason="swap_failed"), "rolled_back", "swap_failed", True, id="rolled_back-swap_failed"),
    pytest.param(_status("rolled_back", reason="stage_missing"), "rolled_back", "stage_missing", True, id="rolled_back-stage_missing"),
    pytest.param(_status("rolled_back", reason="stage_expired"), "rolled_back", "stage_expired", True, id="rolled_back-stage_expired"),
    pytest.param(_unreadable("io"), "unreadable", "io", False, id="unreadable-io"),
    pytest.param(_unreadable("not_a_file"), "unreadable", "not_a_file", False, id="unreadable-not_a_file"),
    pytest.param(_unreadable("invalid"), "unreadable", "invalid", False, id="unreadable-invalid"),
]


def canary_state(status: str, **extra: Any) -> Arrange:
    """The state of ``status`` with the canaries in it: the administrator, the stage id (the data directory is the
    canary folder). Unreadable ones keep the canaries in what they hold."""

    def arrange(monkeypatch, root: Path) -> None:
        if status in ("io", "not_a_file", "invalid"):
            raw = base.write_state(root, "applying", confirmed_by=CANARY_USER, stage_id=CANARY_STAGE)
            path = base.state_path(root)
            if status == "invalid":
                path.write_bytes(b"{" + raw)
            elif status == "not_a_file":
                path.unlink()
                path.mkdir(mode=0o700)
                (path / "inside.json").write_bytes(raw)
            else:
                base.unreadable_state(monkeypatch, root)
            return
        base.write_state(root, status, confirmed_by=CANARY_USER, stage_id=CANARY_STAGE, **extra)

    return arrange


CANARY_STATES = [
    pytest.param(canary_state("pending", waiting="other_data_directory"), id="pending"),
    pytest.param(canary_state("applying"), id="applying"),
    pytest.param(canary_state("committed"), id="committed"),
    pytest.param(canary_state("rolled_back"), id="rolled_back"),
    pytest.param(canary_state("io"), id="unreadable-io"),
    pytest.param(canary_state("not_a_file"), id="unreadable-not_a_file"),
    pytest.param(canary_state("invalid"), id="unreadable-invalid"),
]


# =============================================================================
# (a) pending --json
# =============================================================================


@pytest.mark.parametrize(("arrange", "state", "reason", "has_backup"), STATES)
def test_pending_json_is_one_line_with_the_state_and_writes_nothing(tmp_path, monkeypatch, capsys, arrange, state, reason, has_backup):
    """(a) Each of the six states (and each reason): exit 0, one line, the keys, ``state``, ``reason``, ``choices``,
    ``waiting`` null, ``backup_created_at`` named or null, no safety copy; no ``recover``, no ``error``; nothing written."""
    print_section("pending --json: the six states")
    root = instance(tmp_path, monkeypatch)
    arrange(monkeypatch, root)
    before = base.everything(root)
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert ran.code == 0, f"exit 0 whenever the line was printed, an unreadable state included: exit {ran.code}: {ran.out}"
    assert KEYS <= set(line), f"the keys are always present: missing {sorted(KEYS - set(line))}: {line}"
    assert (line["state"], line["reason"], line["choices"], line["waiting"]) == (state, reason, CHOICES[state], None), f"state, reason, choices, waiting: {line}"
    assert "recover" not in line and "error" not in line and "owner_link" not in line, f"a read has no recover object, no error and no owner_link: {line}"
    if has_backup:
        assert instant(line["backup_created_at"]) == BACKUP_AT, f"the backup's moment, in UTC: {line}"
    else:
        assert line["backup_created_at"] is None, f"no backup named: {line}"
    assert line["safety_copy"] == {"present": False, "at": None}, f"no data of before kept: {line}"
    assert line["newest_safety_backup"] == NO_SAFETY_BACKUP, f"no backups/ at all: none: {line}"
    assert line["previous_moves_data"] is False, f"said in every state: {line}"
    assert base.everything(root) == before, "a read writes, moves and removes nothing"
    print_success(f"{state}/{reason}: exit 0, one line")


@pytest.mark.parametrize("waiting", [*base.WAIT_REASONS, None])
def test_pending_json_names_why_a_pending_restore_waits(tmp_path, monkeypatch, capsys, waiting):
    """(a) ``waiting``: what the last start recorded on a pending restore, or null."""
    root = instance(tmp_path, monkeypatch)
    base.write_state(root, "pending", **({"waiting": waiting} if waiting else {}))
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert (ran.code, line["state"], line["waiting"], line["choices"]) == (0, "pending", waiting, ["cancel"]), f"{waiting}: {line}"
    assert line["space"] is None, "no measure in a state written before there was one"
    print_success(f"waiting {waiting}")


def test_pending_json_gives_the_backup_moment_in_utc_with_z(tmp_path, monkeypatch, capsys):
    """(a) ``backup_created_at`` is the instant in UTC, ending with ``Z``, whatever the offset the state was written with."""
    root = instance(tmp_path, monkeypatch)
    made = datetime(2026, 10, 20, 10, 30, 15, tzinfo=timezone(timedelta(hours=2)))
    base.write_state(root, "committed", backup_created_at=made)
    line = the_line(go(capsys, "pending", "--json"))
    assert instant(line["backup_created_at"]) == datetime(2026, 10, 20, 8, 30, 15, tzinfo=UTC), f"10:30:15+02:00 is 08:30:15Z: {line}"
    print_success("backup_created_at: UTC with Z")


# =============================================================================
# (a) safety_copy
# =============================================================================


def _previous_with(*names: str) -> Callable[[Path, Path], None]:
    return lambda root, elsewhere: base.previous_holding(root, *names)


def _previous_empty(root: Path, elsewhere: Path) -> None:
    (restore_dir(root) / "previous").mkdir(mode=0o700, parents=True)


def _previous_with_a_note_only(root: Path, elsewhere: Path) -> None:
    _previous_empty(root, elsewhere)
    (restore_dir(root) / "previous" / "notes.txt").write_text("not a swapped folder\n", encoding="utf-8")


def _previous_a_link(root: Path, elsewhere: Path) -> None:
    (elsewhere / "sqlite").mkdir(parents=True)
    restore_dir(root).mkdir(mode=0o700, parents=True, exist_ok=True)
    os.symlink(elsewhere, restore_dir(root) / "previous")


def _previous_a_file(root: Path, elsewhere: Path) -> None:
    restore_dir(root).mkdir(mode=0o700, parents=True, exist_ok=True)
    (restore_dir(root) / "previous").write_text("sqlite", encoding="utf-8")


def _no_previous(root: Path, elsewhere: Path) -> None:
    restore_dir(root).mkdir(mode=0o700, parents=True, exist_ok=True)


NO_SAFETY_COPY = [
    pytest.param(_no_previous, id="no-previous"),
    pytest.param(_previous_with("sqlite", "custom-uploads"), id="data-an-earlier-version-set-aside"),
    pytest.param(_previous_empty, id="empty"),
    pytest.param(_previous_with_a_note_only, id="no-swapped-folder"),
    pytest.param(_previous_a_link, id="a-link-to-a-folder-holding-sqlite"),
    pytest.param(_previous_a_file, id="a-file"),
]


@pytest.mark.parametrize("arrange", NO_SAFETY_COPY)
@pytest.mark.parametrize("state", [_none, _status("pending"), _unreadable("invalid")], ids=["none", "pending", "unreadable"])
def test_safety_copy_is_absent_whatever_previous_holds(tmp_path, monkeypatch, capsys, arrange, state):
    """(a) ``{"present": false, "at": null}`` with a state that names no safety backup: ``previous/`` never counts."""
    root = instance(tmp_path, monkeypatch)
    state(monkeypatch, root)
    arrange(root, tmp_path / "elsewhere")
    line = the_line(go(capsys, "pending", "--json"))
    assert line["safety_copy"] == {"present": False, "at": None}, f"no data of before kept: {line}"
    print_success("safety_copy absent")


@pytest.mark.parametrize("status", ["applying", "applied", "rolling_back", "committed", "rolled_back"])
@pytest.mark.parametrize("kept", ["its-own", "another-restore's", "none"])
def test_safety_copy_is_the_safety_backup_the_state_names(tmp_path, monkeypatch, capsys, status, kept):
    """(a) Present only while the safety backup of the very restore the line is about is kept in ``backups/``: ``at`` is when
    it was made. One of an older restore does not count, nor does a name whose folder is gone."""
    from backend.app.services.platform.instance_backup import jobs, replace  # noqa: PLC0415

    root = instance(tmp_path, monkeypatch)
    safety = replace.make_safety_backup(root)
    named = safety if kept != "another-restore's" else safety.model_copy(update={"folder": safety.folder[:-8] + "0123abcd"})
    if kept == "none":
        shutil.rmtree(root / "backups" / safety.folder)
    base.write_state(root, status, mode="replace", safety_backup=named)
    line = the_line(go(capsys, "pending", "--json"))
    assert line["state"] != "unreadable", f"precondition: the state is read: {line}"
    copy = line["safety_copy"]
    if kept == "its-own":
        made = jobs._read_state(root / "backups" / safety.folder).created_at.replace(microsecond=0)
        assert copy["present"] is True and instant(copy["at"]) == made, f"present, made at {made}: {copy}"
    else:
        assert copy == {"present": False, "at": None}, f"{kept}: {copy}"
    print_success(f"{status}, {kept}: {copy}")


# =============================================================================
# (a) newest_safety_backup, previous_moves_data
# =============================================================================

#: When the planted safety backup was made, and what the line says of it.
SAFETY_AT = datetime(2026, 11, 3, 21, 4, 5, tzinfo=UTC)
SAFETY_BACKUP = {"present": True, "at": "2026-11-03T21:04:05Z"}
DAY = timedelta(days=1)


def plant_safety(root: Path, created: datetime = SAFETY_AT) -> kept_backups.Planted:
    """A safety backup kept in ``backups/``, as the start of a restore leaves it."""
    return kept_backups.plant_kept(root, created=created, origin=SAFETY_ORIGIN)


@pytest.mark.parametrize("reason", base.REASONS)
def test_the_newest_safety_backup_is_said_before_and_after_previous(tmp_path, monkeypatch, capsys, reason):
    """(a)(d) The unreadable state names no backup, and ``previous`` leaves no state at all: the safety backup in ``backups/``
    is said by both lines, and by the one of a second run."""
    print_section("newest_safety_backup")
    root = instance(tmp_path, monkeypatch)
    plant_safety(root)
    base.unreadable_as(monkeypatch, root, reason)
    said = [the_line(go(capsys, "pending", "--json", *more)) for more in ((), ("--recover", "previous"), ("--recover", "previous"), ())]
    assert [line["state"] for line in said] == ["unreadable", "none", "none", "none"], f"precondition: set aside once: {said}"
    assert [line["newest_safety_backup"] for line in said] == [SAFETY_BACKUP] * 4, f"before and after: {said}"
    print_success(f"{reason}: the same safety backup before and after previous")


@pytest.mark.parametrize("state", [_none, _status("pending"), _status("committed"), _unreadable("invalid")], ids=["none", "pending", "committed", "unreadable"])
def test_of_two_safety_backups_the_newest_is_said_whatever_the_state(tmp_path, monkeypatch, capsys, state):
    """(a) By when they were made, not by the order they were written; a more recent ordinary backup does not count."""
    root = instance(tmp_path, monkeypatch)
    plant_safety(root)
    plant_safety(root, SAFETY_AT - 7 * DAY)
    kept_backups.plant_kept(root, created=SAFETY_AT + DAY, origin="ui")
    state(monkeypatch, root)
    line = the_line(go(capsys, "pending", "--json"))
    assert line["newest_safety_backup"] == SAFETY_BACKUP, f"the newest of the two: {line}"
    print_success("the newest safety backup")


def test_ordinary_backups_are_no_safety_backup(tmp_path, monkeypatch, capsys):
    """(a) One kept backup of every other origin: none is a safety backup, and all were read."""
    root = instance(tmp_path, monkeypatch)
    ordinary = [origin for origin in kept_backups.ORIGINS if origin != SAFETY_ORIGIN]
    assert len(ordinary) == len(kept_backups.ORIGINS) - 1 > 0, f"precondition: the safety origin is one of {kept_backups.ORIGINS}"
    for origin in ordinary:
        kept_backups.plant_kept(root, created=SAFETY_AT, origin=origin)
    base.unreadable_as(monkeypatch, root, "invalid")
    line = the_line(go(capsys, "pending", "--json"))
    assert line["newest_safety_backup"] == NO_SAFETY_BACKUP, f"known: none: {line}"
    print_success(f"{', '.join(ordinary)}: no safety backup")


def _mode(of: Callable[[Path, Path], Path], mode: int) -> Callable[[Path, Path], None]:
    return lambda root, folder: of(root, folder).chmod(mode)


def _state_replaced(content: bytes | None) -> Callable[[Path, Path], None]:
    """The state of the kept backup holding ``content``, or a folder in its place."""

    def damage(root: Path, folder: Path) -> None:
        path = folder / STATE_FILE
        path.unlink()
        if content is None:
            path.mkdir()
        else:
            path.write_bytes(content)

    return damage


def _field_replaced(**fields: object) -> Callable[[Path, Path], None]:
    """The state of the kept backup still a JSON object with every field, but ``fields`` of a type no state has."""

    def damage(root: Path, folder: Path) -> None:
        path = folder / STATE_FILE
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **fields}), encoding="utf-8")

    return damage


def _entry_a_link(root: Path, folder: Path) -> None:
    folder.symlink_to(folder.rename(root.parent / "entry-elsewhere"))


def _backups_a_link(root: Path, folder: Path) -> None:
    folder.parent.rename(root.parent / "backups-elsewhere")
    folder.parent.symlink_to(root.parent / "backups-elsewhere")


def _backups_a_file(root: Path, folder: Path) -> None:
    shutil.rmtree(folder.parent)
    folder.parent.write_text("no folder", encoding="utf-8")


#: What happens to the only safety backup (its folder is given), and what the line says then.
DAMAGES = [
    pytest.param(_mode(lambda root, folder: folder.parent, 0o000), NOT_KNOWN, id="backups-without-permission", marks=cli.needs_permission_checks),
    pytest.param(_mode(lambda root, folder: folder.parent, 0o400), NOT_KNOWN, id="backups-listed-but-not-entered", marks=cli.needs_permission_checks),
    pytest.param(_mode(lambda root, folder: folder, 0o000), NOT_KNOWN, id="entry-without-permission", marks=cli.needs_permission_checks),
    pytest.param(_state_replaced(b'{"job_id": '), NOT_KNOWN, id="entry-with-a-damaged-state"),
    pytest.param(_state_replaced(b"{}"), NOT_KNOWN, id="entry-with-an-empty-state"),
    pytest.param(_field_replaced(file_name=5), NOT_KNOWN, id="entry-with-a-number-for-file-name"),
    pytest.param(_field_replaced(file_name="a\0b"), NOT_KNOWN, id="entry-with-a-file-name-no-path-can-have"),
    pytest.param(_field_replaced(job_id=None), NOT_KNOWN, id="entry-without-a-job-id"),
    pytest.param(_state_replaced(None), NOT_KNOWN, id="entry-with-a-folder-for-state"),
    pytest.param(_entry_a_link, NOT_KNOWN, id="entry-a-link-never-followed"),
    pytest.param(_backups_a_link, NOT_KNOWN, id="backups-a-link-never-followed"),
    pytest.param(_backups_a_file, NOT_KNOWN, id="backups-a-file"),
    pytest.param(lambda root, folder: shutil.rmtree(folder.parent), NO_SAFETY_BACKUP, id="backups-absent"),
    pytest.param(lambda root, folder: shutil.rmtree(folder), NO_SAFETY_BACKUP, id="entry-gone"),
    pytest.param(lambda root, folder: next(folder.glob("*.zip")).unlink(), NO_SAFETY_BACKUP, id="entry-without-its-archive"),
]


@contextmanager
def modes_given_back(root: Path) -> Iterator[None]:
    """The folders of ``backups/`` searchable again at the end, so that ``tmp_path`` can be removed."""
    try:
        yield
    finally:
        for folder in (root / "backups", *((root / "backups").iterdir() if os.access(root / "backups", os.R_OK) and (root / "backups").is_dir() else ())):
            if folder.is_dir() and not folder.is_symlink():
                folder.chmod(0o700)


@pytest.mark.parametrize(("damage", "expected"), DAMAGES)
def test_a_safety_backup_that_cannot_be_read_is_not_known_never_absent(tmp_path, monkeypatch, capsys, damage, expected):
    """(a) ``null`` where ``backups/`` or a kept backup in it could not be read, ``false`` only where everything was read and
    there is none. The same directory says ``true`` before."""
    root = instance(tmp_path, monkeypatch)
    planted = plant_safety(root)
    base.unreadable_as(monkeypatch, root, "invalid")
    assert the_line(go(capsys, "pending", "--json"))["newest_safety_backup"] == SAFETY_BACKUP, "control: read as it is, it is there"
    with modes_given_back(root):
        damage(root, planted.folder)
        ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert (ran.code, line["newest_safety_backup"]) == (0, expected), f"exit {ran.code}: {line}"
    print_success(f"{expected['present']}")


@pytest.mark.parametrize("unreadable", ["older", "newer"])
def test_a_safety_backup_that_can_be_read_is_said_beside_one_that_cannot(tmp_path, monkeypatch, capsys, unreadable):
    """(a) One is enough to say ``true``: the newest of those that can be read."""
    root = instance(tmp_path, monkeypatch)
    plant_safety(root)
    _state_replaced(b"{")(root, plant_safety(root, SAFETY_AT + (DAY if unreadable == "newer" else -DAY)).folder)
    line = the_line(go(capsys, "pending", "--json"))
    assert line["newest_safety_backup"] == SAFETY_BACKUP, f"the one that can be read: {line}"
    print_success(f"beside an unreadable {unreadable} one")


@pytest.mark.parametrize(
    "damage",
    [
        pytest.param(_mode(lambda root, folder: folder.parent, 0o400), id="backups-listed-but-not-entered", marks=cli.needs_permission_checks),
        pytest.param(_field_replaced(file_name=5), id="entry-with-a-number-for-file-name"),
    ],
)
def test_the_line_is_printed_when_the_backup_its_state_names_cannot_be_read(tmp_path, monkeypatch, capsys, damage):
    """(a) A state that names its safety backup, which cannot be read: the line is printed all the same, with no
    ``safety_copy`` and a safety backup that is not known."""
    from backend.app.services.platform.instance_backup.replace import SafetyBackupRef  # noqa: PLC0415

    root = instance(tmp_path, monkeypatch)
    planted = plant_safety(root)
    base.write_state(root, "committed", mode="replace", safety_backup=SafetyBackupRef(folder=planted.folder.name, file_name=planted.job.file_name, sha256=planted.job.file_sha256))
    line = the_line(go(capsys, "pending", "--json"))
    assert (line["safety_copy"], line["newest_safety_backup"]) == (SAFETY_BACKUP, SAFETY_BACKUP), f"control: both name it: {line}"
    with modes_given_back(root):
        damage(root, planted.folder)
        ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert (ran.code, line["state"], line["safety_copy"], line["newest_safety_backup"]) == (0, "committed", {"present": False, "at": None}, NOT_KNOWN), f"exit {ran.code}: {line}"
    print_success("the line is printed")


@pytest.mark.parametrize("reason", base.REASONS)
def test_previous_moves_data_says_what_previous_does_to_the_data(tmp_path, monkeypatch, capsys, reason):
    """(d) The key is a constant: this ties it to ``recover_unreadable_restore``. Every path of the data directory, the backups and
    the copies in ``.restore/`` included, has the same bytes before and after ``previous``; only the state changes its name."""
    root = instance(tmp_path, monkeypatch)
    plant_safety(root)
    kept_backups.plant_kept(root, created=SAFETY_AT - DAY)
    base.checked_copies(root, 1)
    base.unreadable_as(monkeypatch, root, reason)

    def but_the_state() -> dict[str, tuple]:
        return {name: found for name, found in base.everything(root).items() if not name.startswith(".restore/restore.json")}

    before = but_the_state()
    assert {"sqlite/app.db", "backups"} <= set(before) and any(name.startswith(".restore/stage/") for name in before), f"precondition: the data, the backups, a copy: {sorted(before)}"
    line = the_line(go(capsys, "pending", "--json", "--recover", "previous"))
    assert line["recover"] == {"choice": "previous", "done": True}, f"precondition: done: {line}"
    moved = but_the_state() != before
    assert line["previous_moves_data"] is moved is False, f"the key says what happened (moved: {moved}): {line}"
    print_success(f"{reason}: no data moved, and the line says so")


# =============================================================================
# (a)(b) what never reaches standard output
# =============================================================================


def plant_canary_backups(root: Path) -> tuple[str, ...]:
    """A safety backup that can be read and one that cannot: what names them, which nothing printed may hold."""
    sound, damaged = plant_safety(root), plant_safety(root, SAFETY_AT + DAY)
    _state_replaced(b"{")(root, damaged.folder)
    return tuple(name for kept in (sound, damaged) for name in (kept.folder.name, kept.job.job_id[:8], kept.archive.name))


@pytest.mark.parametrize("arrange", CANARY_STATES)
def test_pending_json_names_neither_the_administrator_nor_the_data_directory_nor_the_stage(tmp_path, monkeypatch, capsys, arrange):
    """(b) A state whose ``confirmed_by`` is an email, in a data directory with a distinctive name, with a distinctive
    stage id: none of the three is in the line, nor on standard error; no key named after them either."""
    root = instance(tmp_path, monkeypatch, CANARY_FOLDER)
    names = plant_canary_backups(root)
    arrange(monkeypatch, root)
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert ran.code == 0, f"exit 0: {ran.out}"
    assert line["newest_safety_backup"] == SAFETY_BACKUP, f"precondition: the line says the safety backup: {line}"
    for canary in (*CANARIES, *names):
        assert canary not in ran.out, f"{canary!r} must not be on standard output: {ran.out}"
        assert canary not in ran.err, f"{canary!r} must not be on standard error: {ran.err}"
    assert os.fspath(root) not in ran.out and not ({"confirmed_by", "data_dir", "stage_id", "path"} & set(line)), f"no path, no confirmed_by, data_dir or stage_id key: {line}"
    print_success("no canary on either stream")


@pytest.mark.parametrize("choice", ["previous", "cancel"])
def test_recover_json_names_neither_the_administrator_nor_the_data_directory_nor_the_stage(tmp_path, monkeypatch, capsys, choice):
    """(b) The same for the line an action prints."""
    root = instance(tmp_path, monkeypatch, CANARY_FOLDER)
    names = plant_canary_backups(root)
    if choice == "previous":
        canary_state("invalid")(monkeypatch, root)
    else:
        (stage_data_dir(root, CANARY_STAGE) / "sqlite").mkdir(mode=0o700, parents=True)
        stage_dir(root, CANARY_STAGE).mkdir(mode=0o700, parents=True, exist_ok=True)
        (stage_dir(root, CANARY_STAGE) / "report.json").write_text("{}\n", encoding="utf-8")
        base.write_state(root, "pending", confirmed_by=CANARY_USER, stage_id=CANARY_STAGE)
    ran = go(capsys, "pending", "--json", "--recover", choice)
    line = the_line(ran)
    assert ran.code == 0, f"precondition: {choice} done: exit {ran.code}: {ran.out}"
    assert line["newest_safety_backup"] == SAFETY_BACKUP, f"precondition: the line says the safety backup: {line}"
    for canary in (*CANARIES, *names):
        assert canary not in ran.out, f"{canary!r} must not be on standard output: {ran.out}"
    print_success(f"--recover {choice} --json: no canary")


class StdoutHandler(logging.Handler):
    """A logging handler writing to whatever ``sys.stdout`` is when a record is emitted: where the application's console
    handler writes (``logging_config``); it also records what was logged."""

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())
        sys.stdout.write(record.getMessage() + "\n")


@contextmanager
def logs_to_stdout() -> Iterator[StdoutHandler]:
    handler = StdoutHandler()
    root = logging.getLogger()
    level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    try:
        yield handler
    finally:
        root.removeHandler(handler)
        root.setLevel(level)


@pytest.mark.parametrize("argv", [("pending", "--json"), ("pending", "--json", "--recover", "previous")], ids=["pending", "recover-previous"])
def test_log_lines_of_the_modules_never_reach_standard_output(tmp_path, monkeypatch, capsys, argv):
    """(a) The unreadable state logs an error (and a recovery a warning) from the modules the command calls; a logging
    handler writing to standard output must not put them before the line: standard output is that one line alone."""
    root = instance(tmp_path, monkeypatch)
    base.unreadable_as(monkeypatch, root, "invalid")
    with logs_to_stdout() as handler:
        # Control: this handler would show the log line of the module on standard output.
        base.apply_module().restore_state_problem(root)
        control = capsys.readouterr().out
        assert handler.messages and control, f"precondition: reading the unreadable state logs a line this handler writes to standard output: {handler.messages}: {control!r}"
        ran = go(capsys, *argv)
    line = the_line(ran)
    assert ran.code == 0 and line["state"] in ("unreadable", "none"), f"exit 0, the line: {ran.out}"
    print_success("no log line on standard output")


def test_the_script_prints_one_line_on_standard_output_for_each_state(tmp_path):
    """(a), end to end, in a process of its own: its real streams, for an unreadable state (it logs) and for none."""
    data = cli.make_data_dir(tmp_path / "instance").resolve()
    env = cli.child_env(data)
    none = cli.script("pending", "--json", env=env, cwd=tmp_path)
    assert none.returncode == 0 and json.loads(none.stdout)["state"] == "none" and none.stdout.count("\n") == 1, f"none: exit {none.returncode}\n{none.stdout[-cli.TAIL:]}{none.stderr[-cli.TAIL:]}"
    base.write_state(data, "applying")
    base.state_path(data).write_text("{" + base.STATE_MARK, encoding="utf-8")
    done = cli.script("pending", "--json", env=env, cwd=tmp_path)
    assert done.returncode == 0 and done.stdout.count("\n") == 1, f"unreadable: exit {done.returncode}\n{done.stdout[-cli.TAIL:]}{done.stderr[-cli.TAIL:]}"
    line = json.loads(done.stdout)
    assert (line["state"], line["reason"], line["choices"]) == ("unreadable", "invalid", ["previous"]), f"the unreadable state: {line}"
    assert base.STATE_MARK not in done.stdout and "Traceback" not in done.stderr, f"nothing of the state's content, no traceback: {done.stderr[-cli.TAIL:]}"
    print_success("script: one line for none and for unreadable")


@cli.needs_fifos
def test_a_fifo_where_the_state_should_be_is_never_opened(tmp_path):
    """(a) ``not_a_file`` for a FIFO, in a process of its own with a timeout: opening it would wait for a writer for ever.
    ``--recover previous`` then sets it aside, still without opening it."""
    data = cli.make_data_dir(tmp_path / "instance").resolve()
    base.state_path(data).parent.mkdir(mode=0o700, parents=True)
    os.mkfifo(base.state_path(data))
    env = cli.child_env(data)
    shown = cli.script("pending", "--json", env=env, cwd=tmp_path)
    assert shown.returncode == 0, f"pending --json: exit 0: exit {shown.returncode}\n{shown.stdout[-cli.TAIL:]}{shown.stderr[-cli.TAIL:]}"
    line = json.loads(shown.stdout)
    assert (line["state"], line["reason"], line["choices"]) == ("unreadable", "not_a_file", ["previous"]), f"a FIFO is not a file: {line}"
    done = cli.script("pending", "--json", "--recover", "previous", env=env, cwd=tmp_path)
    assert done.returncode == 0, f"--recover previous: exit 0: exit {done.returncode}\n{done.stdout[-cli.TAIL:]}{done.stderr[-cli.TAIL:]}"
    assert (json.loads(done.stdout)["state"], json.loads(done.stdout)["recover"]) == ("none", {"choice": "previous", "done": True}), f"recovered: {done.stdout}"
    print_success("FIFO: not_a_file, recovered, never opened")


def test_a_link_where_the_state_should_be_is_not_a_file(tmp_path, monkeypatch, capsys):
    """(a) A link to a good state file is ``not_a_file``: it is never followed."""
    root = instance(tmp_path, monkeypatch)
    base.write_state(root, "pending")
    target = tmp_path / "elsewhere.json"
    target.write_bytes(base.state_path(root).read_bytes())
    base.state_path(root).unlink()
    base.state_path(root).symlink_to(target)
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert (ran.code, line["state"], line["reason"]) == (0, "unreadable", "not_a_file"), f"a link is not followed: {line}"
    print_success("link: not_a_file")


# =============================================================================
# (c) a data directory that cannot be determined, usage errors
# =============================================================================


@pytest.mark.parametrize("what", ["missing", "a-file"])
@pytest.mark.parametrize("argv", [("pending", "--json"), ("pending", "--json", "--recover", "previous")], ids=["pending", "recover-previous"])
def test_a_data_directory_that_cannot_be_used_is_exit_5_with_nothing_on_standard_output(tmp_path, monkeypatch, capsys, what, argv):
    """(c) Missing, or no folder: standard output empty, the cause on standard error, exit 5; nothing created."""
    place = tmp_path / "absent"
    if what == "a-file":
        place.write_text("not a folder", encoding="utf-8")
    cli.point_at(monkeypatch, place)
    ran = go(capsys, *argv)
    assert (ran.code, ran.out) == (5, ""), f"exit 5 and an empty standard output: exit {ran.code}: {ran.out!r}"
    assert ran.err.strip(), "the cause is on standard error"
    assert place.is_file() if what == "a-file" else not place.exists(), "nothing created"
    print_success(f"{what}: exit 5, stdout empty")


def test_json_is_accepted_beside_the_actions_that_may_take_it(capsys):
    """(c) Barrier: ``--json`` alone, and with ``--recover <word>`` in either order (any word: the word is judged by the
    command, exit 4, not by argparse)."""
    for argv in (("pending", "--json"), ("pending", "--json", "--recover", "previous"), ("pending", "--recover", "cancel", "--json"), ("pending", "--recover=previous"), ("pending", "--json", "--recover", "restore")):
        accepts(capsys, *argv)
    print_success("--json and --recover WORD accepted")


@pytest.mark.parametrize("argv", [("pending", "--json", "--cancel"), ("pending", "--cancel", "--json")], ids=["json-cancel", "cancel-json"])
def test_json_and_cancel_cannot_go_together(capsys, argv):
    """(c) argparse refuses them (exit 2) naming both; the message is not «unrecognized arguments» (``--json`` exists)."""
    accepts(capsys, "pending", "--json")
    err = refused_by_parser(capsys, *argv)
    assert "--json" in err and "--cancel" in err and "unrecognized" not in err, f"refused as exclusive, both named: {err}"
    print_success(f"{' '.join(argv)}: exit 2")


@pytest.mark.parametrize("argv", [("pending", "--recover"), ("pending", "--recover", "--json"), ("pending", "--json", "--recover")], ids=["bare", "bare-then-json", "json-then-bare"])
def test_recover_needs_an_argument(capsys, argv):
    """(c) ``--recover`` was a bare flag in the 1.3 development builds, never released: it now takes a choice."""
    accepts(capsys, "pending", "--recover", "previous")
    err = refused_by_parser(capsys, *argv)
    assert "--recover" in err and "expected one argument" in err, f"refused: --recover expects one argument: {err}"
    print_success(f"{' '.join(argv)}: exit 2")


@pytest.mark.parametrize("argv", [("pending", "--cancel", "--recover", "x"), ("pending", "--recover", "x", "--cancel"), ("pending", "--recover", "previous", "--cancel")], ids=["cancel-recover", "recover-cancel", "previous-cancel"])
def test_recover_and_cancel_exclude_each_other(capsys, argv):
    """(c) argparse refuses them together (exit 2), naming both."""
    accepts(capsys, "pending", "--recover", "x")
    err = refused_by_parser(capsys, *argv)
    assert "not allowed with" in err and "--recover" in err and "--cancel" in err, f"refused as exclusive: {err}"
    print_success(f"{' '.join(argv)}: exit 2")


# =============================================================================
# (d)(e)(f) --recover <choice>
# =============================================================================


def unreadable_with_previous(monkeypatch, root: Path) -> None:
    base.unreadable_as(monkeypatch, root, "invalid")
    base.previous_holding(root, "custom-uploads", "broker_reports")


def pending_with_a_copy(monkeypatch, root: Path) -> None:
    """A pending restore whose checked copy is kept in ``.restore/stage/``."""
    stage = base.checked_copies(root, 1)[0]
    base.write_state(root, "pending", stage_id=stage)


def pending_and_previous(monkeypatch, root: Path) -> None:
    base.write_state(root, "pending")
    base.previous_holding(root, "custom-uploads")


def none_with_previous(monkeypatch, root: Path) -> None:
    base.previous_holding(root, "custom-uploads")


def applying_with_previous(monkeypatch, root: Path) -> None:
    base.write_state(root, "applying")
    base.previous_holding(root, "custom-uploads")


@dataclass(frozen=True)
class Case:
    """One ``--recover`` and what it must do: the choice, the exit code, the ``error`` of its line, the ``state`` the
    line describes after the action, whether a server serves the data directory, what is made to fail."""

    arrange: Arrange
    choice: str
    code: int
    error: str | None
    after: str
    serve: bool = False
    fail: str | None = None
    #: The stable code the human text holds on its ❌ line (today's messages), where the interface fixes one.
    word: str | None = None


NOT_VALID = "choice_not_valid"
CASES = [
    pytest.param(Case(_unreadable("invalid"), "previous", 0, None, "none"), id="previous-on-unreadable"),
    pytest.param(Case(unreadable_with_previous, "previous", 5, "restore_apply_failed", "unreadable", word="restore_apply_failed"), id="previous-with-data-an-earlier-version-set-aside"),
    pytest.param(Case(none_with_previous, "previous", 3, "nothing_to_recover", "none", word="restore_nothing_to_recover"), id="previous-on-none"),
    pytest.param(Case(pending_and_previous, "previous", 4, NOT_VALID, "pending"), id="previous-on-pending"),
    pytest.param(Case(applying_with_previous, "previous", 4, NOT_VALID, "in_progress"), id="previous-on-applying"),
    pytest.param(Case(lambda mp, root: base.write_state(root, "committed"), "previous", 4, NOT_VALID, "committed"), id="previous-on-committed"),
    pytest.param(Case(lambda mp, root: base.write_state(root, "rolled_back"), "previous", 4, NOT_VALID, "rolled_back"), id="previous-on-rolled_back"),
    pytest.param(Case(unreadable_with_previous, "restore", 4, NOT_VALID, "unreadable"), id="unknown-word-on-unreadable"),
    pytest.param(Case(_none, "restore", 4, NOT_VALID, "none"), id="unknown-word-on-none"),
    pytest.param(Case(pending_and_previous, "restore", 4, NOT_VALID, "pending"), id="unknown-word-on-pending"),
    pytest.param(Case(pending_with_a_copy, "cancel", 0, None, "none"), id="cancel-on-pending"),
    pytest.param(Case(_none, "cancel", 3, "nothing_to_recover", "none"), id="cancel-on-none"),
    pytest.param(Case(unreadable_with_previous, "cancel", 4, NOT_VALID, "unreadable"), id="cancel-on-unreadable"),
    pytest.param(Case(_unreadable("invalid"), "previous", 5, "restore_in_use", "unreadable", serve=True, word="restore_in_use"), id="previous-while-served"),
    pytest.param(Case(unreadable_with_previous, "previous", 5, "failed", "unreadable", fail="recover"), id="previous-oserror"),
    pytest.param(Case(pending_with_a_copy, "cancel", 5, "failed", "pending", fail="cancel"), id="cancel-oserror"),
]


def make_it_fail(monkeypatch, what: str | None) -> None:
    """The recovery or the cancel raising an ``OSError``."""
    apply = base.apply_module()

    def refused(*args: Any, **kwargs: Any) -> None:
        raise OSError(errno.EIO, os.strerror(errno.EIO))

    if what == "recover":
        monkeypatch.setattr(apply, "recover_unreadable_restore", refused)
    elif what == "cancel":
        monkeypatch.setattr(apply, "cancel_restore", refused)


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("case", CASES)
def test_recover_exits_with_the_code_of_the_interface_with_or_without_json(tmp_path, monkeypatch, capsys, case, as_json):
    """(d)(e)(f) The exit codes are fixed and the same with or without ``--json``: 0 done, 3 nothing to recover, 4 the
    choice is not valid in this state, 5 failed. With ``--json``: one line, the state after the action, ``recover`` and
    ``error``; without it today's text, a ✅ line when done and a ❌ line when not. A refusal changes nothing."""
    print_section("pending --recover <choice>")
    root = instance(tmp_path, monkeypatch)
    case.arrange(monkeypatch, root)
    make_it_fail(monkeypatch, case.fail)
    before = base.everything(root)
    argv = ("pending", *(("--json",) if as_json else ()), "--recover", case.choice)
    with serving(root) if case.serve else nullcontext():
        ran = go(capsys, *argv)
    assert ran.code == case.code, f"{' '.join(argv)}: exit {case.code}, not {ran.code}\n{ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert line["state"] == case.after and line["choices"] == CHOICES[case.after], f"the state after the action is {case.after}: {line}"
        assert line["recover"] == {"choice": case.choice, "done": case.code == 0}, f"recover says what was asked and whether it was done: {line}"
        assert line.get("error") == case.error, f"error {case.error!r} (absent when the exit code is 0): {line}"
        assert "owner_link" not in line, f"previous and cancel never set the owner's account: no owner_link: {line}"
        assert (line["newest_safety_backup"], line["previous_moves_data"]) == (NO_SAFETY_BACKUP, False), f"said beside a recovery too, an earlier version's data set aside or not: {line}"
        if case.code == 0:
            assert "error" not in line, f"no error when done: {line}"
    else:
        assert not ran.out.lstrip().startswith("{"), f"human text, not the line: {ran.out}"
        if case.code == 0:
            assert any(line.startswith("✅") for line in ran.lines) and not ran.refused, f"done: a ✅ line, no ❌: {ran.out}"
        else:
            assert ran.refused and not any(line.startswith("✅") for line in ran.lines), f"not done: a ❌ line, no ✅ (nothing is claimed done): {ran.out}"
            if case.word:
                assert case.word in " ".join(ran.refused), f"today's code {case.word} stays on the ❌ line: {ran.refused}"
    if case.code != 0:
        assert base.everything(root) == before, "a refused or failed recovery changes nothing"
    print_success(f"{case.choice}: exit {case.code}, {'json' if as_json else 'human'}")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("reason", base.REASONS)
def test_recover_previous_sets_the_state_aside_and_a_second_run_changes_nothing(tmp_path, monkeypatch, capsys, reason, as_json):
    """(d) With an unreadable state (each reason): exit 0; the live folders as they were; the state kept aside as
    ``restore.json.unreadable-<UTC>``. Run again: exit 3 and the data directory, ``.restore`` included, byte for byte as
    the first run left it."""
    root = instance(tmp_path, monkeypatch)
    base.unreadable_as(monkeypatch, root, reason)
    state = None if reason == "not_a_file" else base.state_path(root).read_bytes()
    live_before = {name: base.files_below(root / name) for name in base.SWAPPED}
    flags = ("--json",) if as_json else ()
    first = go(capsys, "pending", *flags, "--recover", "previous")
    assert first.code == 0, f"--recover previous on an unreadable state ({reason}): exit 0: exit {first.code}\n{first.out}{first.err}"
    if as_json:
        assert (the_line(first)["state"], the_line(first)["recover"]) == ("none", {"choice": "previous", "done": True}), f"the state after is none: {first.out}"
    assert {name: base.files_below(root / name) for name in base.SWAPPED} == live_before, "the data as it was"
    kept = [path for path in restore_dir(root).iterdir() if re.fullmatch(r"restore\.json\.unreadable-\d{8}T\d{6}Z", path.name)]
    assert not os.path.lexists(base.state_path(root)) and len(kept) == 1, f"the state renamed: {sorted(path.name for path in restore_dir(root).iterdir())}"
    if state is not None:
        assert kept[0].read_bytes() == state, "the state kept as it was"
    after_first = base.everything(root)
    second = go(capsys, "pending", *flags, "--recover", "previous")
    assert second.code == 3, f"--recover previous again: nothing to recover, exit 3: exit {second.code}\n{second.out}{second.err}"
    assert base.everything(root) == after_first, "the second run moved nothing, wrote nothing, kept no second unreadable state"
    if as_json:
        line = the_line(second)
        assert (line["state"], line["recover"], line["error"]) == ("none", {"choice": "previous", "done": False}, "nothing_to_recover"), f"the second line: {line}"
    print_success(f"{reason}: set aside, then exit 3 and nothing changed")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
def test_recover_cancel_drops_a_pending_restore_with_its_copy_and_a_second_run_changes_nothing(tmp_path, monkeypatch, capsys, as_json):
    """(d) ``--recover cancel`` on a pending restore: exit 0, the state gone, its checked copy gone, the live data as it
    was. Run again: exit 3 and nothing changed."""
    root = instance(tmp_path, monkeypatch)
    pending_with_a_copy(monkeypatch, root)
    live = base.live(root)
    flags = ("--json",) if as_json else ()
    first = go(capsys, "pending", *flags, "--recover", "cancel")
    assert first.code == 0, f"--recover cancel: exit 0: exit {first.code}\n{first.out}{first.err}"
    base.nothing_pending(root)
    assert base.live(root) == live, "the live data as it was"
    if as_json:
        assert (the_line(first)["state"], the_line(first)["recover"]) == ("none", {"choice": "cancel", "done": True}), f"the state after is none: {first.out}"
    after_first = base.everything(root)
    second = go(capsys, "pending", *flags, "--recover", "cancel")
    assert second.code == 3, f"--recover cancel again: nothing to recover, exit 3: exit {second.code}\n{second.out}{second.err}"
    assert base.everything(root) == after_first, "the second run changed nothing"
    print_success("cancel: dropped with its copy, then exit 3")


# =============================================================================
# (g) B5-1b §9.2: --recover owner
# =============================================================================

OWNER_MODULE = "backend.app.services.platform.instance_backup.owner"
APPLY_MODULE = "backend.app.services.platform.instance_backup.apply"
#: The chosen account, a distinctive number: it must never be in a line (a plain 42 could be a minute of a timestamp).
OWNER_ID = 4217
OWNER_EMAIL = "owner.b51c@example.com"
#: A stray ``reset_path`` on A's ``link_only`` result and the value of a stale ``owner_reset_path`` key in a state file
#: of an older LibreFolio: a canary that must reach no state file, no standard stream and no log line (the real link is
#: in A's email only).
LINK_CANARY = "/reset-password#token=b51c-canary-0123456789abcdef"
#: The owner's chosen-account codes that must never reach the line.
FAILED_CODE = "EMAIL_TAKEN"
OTHER_CODE = "USER_NOT_FOUND"


class Outcome(StrEnum):
    """A's ``OwnerResetOutcome``: ``sent`` or ``link_only`` only."""

    SENT = "sent"
    LINK_ONLY = "link_only"


#: What the line's ``owner_link`` says of each outcome ``--recover owner`` records (lot CL-12).
OWNER_LINK = {Outcome.SENT: "sent", Outcome.LINK_ONLY: "not_sent"}


class FakeOwnerAssignmentError(Exception):
    """A's ``OwnerAssignmentError``: its ``code`` is all that is recorded."""

    def __init__(self, code: str) -> None:
        super().__init__(f"the owner {OWNER_EMAIL} cannot be assigned: {code}")
        self.code = code


@dataclass
class FakeA:
    """A's ``assign_owner_and_send_reset(session, user_id, *, now=None)``: each call's user id recorded, then ``outcome``
    answered or ``raises`` raised; a ``since=`` is a ``TypeError``, as for the real function. It reads no database: the
    commands under test never give it more than a session object."""

    outcome: Outcome | None = None
    raises: BaseException | None = None
    calls: list[int] = field(default_factory=list)

    async def __call__(self, session: Any, user_id: int, *, now: Any = None) -> Any:
        self.calls.append(user_id)
        if self.raises is not None:
            raise self.raises
        assert self.outcome is not None, "a FakeA answers an outcome or raises"
        result = SimpleNamespace(outcome=self.outcome, user_id=user_id, username="b51c_owner", email=OWNER_EMAIL, expires_at=None)
        if self.outcome is Outcome.LINK_ONLY:
            result.reset_path = LINK_CANARY  # a stray attribute: the restore must never read it
        return result


@dataclass
class Wired:
    """What ``owner._assign_owner`` was asked: the fake, and each lookup."""

    fake: FakeA | None
    lookups: list[str] = field(default_factory=list)


def wire(monkeypatch, fake: FakeA | None) -> Wired:
    """``owner._assign_owner`` replaced, as ``test_backup_owner.py`` does: it returns ``(fake, FakeOwnerAssignmentError)``,
    or raises ``ImportError`` (A not merged) for ``fake`` ``None``. The command must reach A's function only through it."""
    owner = importlib.import_module(OWNER_MODULE)
    assert callable(getattr(owner, "_assign_owner", None)), "precondition: owner._assign_owner() is the lazy lookup of A's function (B5-1)"
    wired = Wired(fake)

    def lookup() -> tuple[Any, type[Exception]]:
        wired.lookups.append("_assign_owner")
        if fake is None:
            raise ImportError("cannot import name 'assign_owner_and_send_reset' from 'backend.app.services.accounts.instance_owner'")
        return fake, FakeOwnerAssignmentError

    monkeypatch.setattr(owner, "_assign_owner", lookup)
    return wired


def owner_state(status: str = "committed", *, code: str | None = FAILED_CODE, outcome: str | None = None, **extra: Any) -> Arrange:
    """A restore confirmed from the app with the owner named, its outcome ``error:<code>`` (or ``outcome`` as given)."""
    recorded = outcome if outcome is not None else (f"error:{code}" if code else None)
    fields: dict[str, Any] = {"confirmed_by": "b51c-admin", "confirmed_via": "admin", "owner_user_id": OWNER_ID, "owner_outcome": recorded, **extra}
    return lambda monkeypatch, root: base.write_state(root, status, **fields)


def recorded_owner(root: Path) -> tuple[Any, Any]:
    """What ``restore.json`` says of the owner: id, outcome. The file never holds an ``owner_reset_path`` key nor a link."""
    raw = base.state_path(root).read_text(encoding="utf-8")
    record = json.loads(raw)
    assert "owner_reset_path" not in record, f"the state has no owner_reset_path key: {sorted(record)}"
    assert LINK_CANARY not in raw, "no link in restore.json"
    return tuple(record.get(name, "<missing>") for name in ("owner_user_id", "owner_outcome"))


def with_stale_link(root: Path) -> None:
    """``owner_reset_path`` written into the state file as raw JSON, as a state of an older LibreFolio holds it."""
    path = base.state_path(root)
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**record, "owner_reset_path": LINK_CANARY}), encoding="utf-8")
    path.chmod(0o600)


def outcome_lines(capsys, outcome: str | None) -> list[str]:
    """The lines ``_print_owner_outcome`` prints for a state recording ``outcome``: what a recovery that ends with that
    outcome must say, whatever the words are."""
    capsys.readouterr()
    backup_cli._print_owner_outcome(SimpleNamespace(owner_user_id=OWNER_ID, owner_outcome=outcome))
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert lines, f"precondition: _print_owner_outcome says something for {outcome!r}"
    return lines


@contextmanager
def owner_lock_held(root: Path) -> Iterator[None]:
    """``.restore/owner.lock`` held by another holder, as the startup step of a server (or a second command) holds it: an
    exclusive ``flock`` on a descriptor of the test's own, which conflicts with the product's."""
    fd = os.open(restore_dir(root) / "owner.lock", os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def never_in(ran: Ran, *secrets: str) -> None:
    shown = [secret for secret in secrets if secret in ran.out]
    assert shown == [], f"standard output holds {shown}: {ran.out}"


# --- the snapshot ---------------------------------------------------------------

#: (how the state is written, its ``state``, ``reason``, ``choices``).
OWNER_SNAPSHOTS = [
    pytest.param(owner_state(code=FAILED_CODE), "committed", "owner_assignment", ["owner"], id="committed-admin-owner-error"),
    pytest.param(owner_state(code=OTHER_CODE), "committed", "owner_assignment", ["owner"], id="committed-admin-owner-other-error"),
    pytest.param(owner_state(code=None), "committed", None, [], id="committed-owner-pending"),
    *(pytest.param(owner_state(outcome=value), "committed", None, [], id=f"committed-{value}") for value in ("sent", "link_only")),
    # B5-1j: the owner picked at a confirmation from the command line or by the hosting panel is recovered like the app's.
    pytest.param(owner_state(confirmed_by="cli", confirmed_via="cli"), "committed", "owner_assignment", ["owner"], id="committed-cli-error"),
    pytest.param(owner_state(confirmed_by="panel", confirmed_via="panel"), "committed", "owner_assignment", ["owner"], id="committed-panel-error"),
    pytest.param(owner_state(code=None, confirmed_by="cli", confirmed_via="cli"), "committed", None, [], id="committed-cli-owner-pending"),
    pytest.param(owner_state(outcome="link_only", confirmed_by="cli", confirmed_via="cli"), "committed", None, [], id="committed-cli-link_only"),
    pytest.param(owner_state(owner_user_id=None, outcome="none", confirmed_by="cli", confirmed_via="cli"), "committed", None, [], id="committed-cli-nobody-picked"),
    pytest.param(owner_state(owner_user_id=None), "committed", None, [], id="committed-no-owner-error"),
    pytest.param(owner_state("pending"), "pending", None, ["cancel"], id="pending-owner-error"),
    pytest.param(owner_state("applying"), "in_progress", None, [], id="applying-owner-error"),
    pytest.param(owner_state("rolled_back"), "rolled_back", "first_start_failed", [], id="rolled_back-owner-error"),
]


@pytest.mark.parametrize(("arrange", "state", "reason", "choices"), OWNER_SNAPSHOTS)
def test_pending_json_offers_owner_only_for_a_failed_owner_assignment(tmp_path, monkeypatch, capsys, arrange, state, reason, choices):
    """(g) §9.2, B5-1j: ``reason: "owner_assignment"`` and ``choices: ["owner"]`` only for a committed restore with an owner
    named and an ``error:`` outcome, whoever confirmed it (the app, the command line, the panel); every other state is as
    today. A read: nothing written."""
    print_section("(g) B5-1b pending --json: the owner's choice")
    root = instance(tmp_path, monkeypatch)
    arrange(monkeypatch, root)
    before = base.everything(root)
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert ran.code == 0, f"exit 0: {ran.out}"
    assert (line["state"], line["reason"], line["choices"]) == (state, reason, choices), f"state, reason, choices: {line}"
    assert set(line) == KEYS, f"a read has the usual keys only, no owner_link even where an outcome is recorded: {line}"
    assert base.everything(root) == before, "a read writes nothing"
    print_success(f"{state}/{reason}: {choices}")


@pytest.mark.parametrize("code", [FAILED_CODE, OTHER_CODE])
def test_the_owner_assignment_snapshot_names_no_code_name_address_id_or_link(tmp_path, monkeypatch, capsys, code):
    """(g) §9.2: the line of a failed owner assignment has the usual keys and no other, and none of the code, the owner's
    id, its address, the link of a stale state (an ``owner_reset_path`` key an older LibreFolio wrote), the administrator, the stage or the data directory; standard error is as
    clean."""
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", OWNER_EMAIL)
    root = instance(tmp_path, monkeypatch, CANARY_FOLDER)
    owner_state(code=code, confirmed_by=CANARY_USER, stage_id=CANARY_STAGE)(monkeypatch, root)
    with_stale_link(root)
    ran = go(capsys, "pending", "--json")
    line = the_line(ran)
    assert set(line) == KEYS and line["choices"] == ["owner"], f"only the usual keys: {line}"
    secrets = (*CANARIES, code, str(OWNER_ID), OWNER_EMAIL, LINK_CANARY, "reset-password", "owner_user_id", "owner_outcome", "owner_reset_path")
    shown = [secret for secret in secrets if secret in ran.out or secret in ran.err]
    assert shown == [], f"the line and standard error hold {shown}: {ran.out}{ran.err}"
    print_success("owner_assignment: names nothing")


# --- (h) owner_refusal: why the owner has no account ---------------------------------

#: (how the state is written, ``owner_refusal``, ``reason``, ``choices``): ``reason`` and ``choices`` as before the key.
REFUSALS = [
    *(pytest.param(owner_state(code=code), code.lower(), "owner_assignment", ["owner"], id=f"refused-{code}") for code in ("EMAIL_TAKEN", "USER_NOT_FOUND", "NOT_MANAGED", "OWNER_EMAIL_NOT_SET")),
    pytest.param(owner_state(code="A_CODE_OF_TOMORROW"), "unknown", "owner_assignment", ["owner"], id="refused-by-a-code-not-known"),
    pytest.param(owner_state(code=None), "pending", None, [], id="waits-for-the-next-start"),
    *(pytest.param(owner_state(outcome=value), None, None, [], id=value) for value in ("sent", "link_only", "kept")),
    pytest.param(owner_state("applied", code=None), None, None, [], id="not-committed-yet"),
    pytest.param(owner_state("rolled_back"), None, "first_start_failed", [], id="rolled_back"),
    pytest.param(_none, None, None, [], id="no-restore"),
    pytest.param(_unreadable("invalid"), None, "invalid", ["previous"], id="unreadable"),
]


def an_owner_column(root: Path, *owners: int) -> None:
    """The small database of the data directory given the column that marks the owner, with ``owners`` marked."""
    with closing(sqlite3.connect(root / DATABASE_ENTRY)) as conn, conn:
        conn.execute("ALTER TABLE users ADD COLUMN is_instance_owner BOOLEAN NOT NULL DEFAULT 0")
        conn.executemany("UPDATE users SET is_instance_owner = 1 WHERE id = ?", [(owner,) for owner in owners])


@pytest.mark.parametrize(("arrange", "refusal", "reason", "choices"), REFUSALS)
def test_pending_json_says_why_the_owner_has_no_account(tmp_path, monkeypatch, capsys, arrange, refusal, reason, choices):
    """(h) One word for each refusal, ``pending`` until a start gives the account, ``null`` in any other state; ``reason``
    and ``choices`` do not move. The instance has an owner, so ``no_account`` is out of the question."""
    print_section(f"(h) owner_refusal {refusal}")
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    root = instance(tmp_path, monkeypatch)
    an_owner_column(root, 1)
    arrange(monkeypatch, root)
    before = base.everything(root)
    line = the_line(go(capsys, "pending", "--json"))
    assert (line.get("owner_refusal", "<missing>"), line["reason"], line["choices"]) == (refusal, reason, choices), f"owner_refusal, reason, choices: {line}"
    assert base.everything(root) == before, "a read writes nothing"
    print_success(f"{refusal}")


#: (the profile, the state, the accounts marked as the owner, ``owner_refusal``).
OWNERLESS = [
    pytest.param("managed", owner_state(owner_user_id=None, outcome="none", confirmed_via="cli"), (), "no_account", id="nobody-could-be-picked"),
    pytest.param("managed", owner_state(owner_user_id=None, outcome="none", confirmed_via="cli"), (2,), None, id="nobody-was-picked-then-one-was-named"),
    pytest.param("managed", owner_state(owner_user_id=None, code=None, confirmed_via="cli"), (), "no_account", id="confirmed-without-the-owner-s-address"),
    pytest.param("managed", _status("rolled_back"), (), None, id="rolled_back"),
    pytest.param("managed", _none, (), None, id="no-restore"),
    pytest.param("selfhosted", owner_state(owner_user_id=None, outcome="none", confirmed_via="cli"), (), None, id="not-managed"),
]


@pytest.mark.parametrize(("profile", "arrange", "owners", "refusal"), OWNERLESS)
def test_pending_json_says_no_account_from_the_database_not_from_the_restore(tmp_path, monkeypatch, capsys, profile, arrange, owners, refusal):
    """(h) ``no_account``: a managed instance whose restore is committed and whose database marks no owner **now**. The
    outcome ``none`` stays in the state for ever, so an owner named afterwards must turn the word off. The instance
    serves: no ``owner_assignment``, no choice."""
    print_section(f"(h) owner_refusal {refusal}, {profile}")
    monkeypatch.setenv("LIBREFOLIO_PROFILE", profile)
    root = instance(tmp_path, monkeypatch)
    an_owner_column(root, *owners)
    arrange(monkeypatch, root)
    before = base.everything(root)
    line = the_line(go(capsys, "pending", "--json"))
    assert line.get("owner_refusal", "<missing>") == refusal, f"owner_refusal: {line}"
    assert line["reason"] != "owner_assignment" and "owner" not in line["choices"], f"the instance serves, nothing to recover: {line}"
    assert base.everything(root) == before, "a read writes nothing, beside the database neither"
    print_success(f"{refusal}")


@pytest.mark.parametrize("damage", ["not_a_database", "missing", "no_column"])
def test_pending_json_says_nothing_of_the_owner_when_the_database_cannot_tell(tmp_path, monkeypatch, capsys, damage):
    """(h) Not known is never said as ``no_account``: a database that cannot be read, is gone, or knows no owner's mark
    (an older version's) gives ``null``; the line is printed, exit 0."""
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    root = instance(tmp_path, monkeypatch)
    owner_state(owner_user_id=None, outcome="none", confirmed_via="cli")(monkeypatch, root)
    if damage == "not_a_database":
        (root / DATABASE_ENTRY).write_bytes(b"no database at all, only text" * 100)
    elif damage == "missing":
        (root / DATABASE_ENTRY).unlink()
    ran = go(capsys, "pending", "--json")
    assert (ran.code, the_line(ran).get("owner_refusal", "<missing>")) == (0, None), f"{damage}: {ran.out}"
    print_success(damage)


def test_pending_json_sees_an_owner_named_while_the_server_runs(tmp_path, monkeypatch, capsys):
    """(h) The server's database keeps its last writes in a file beside it (WAL) until it gathers them: an owner named a
    moment ago is there, and is seen."""
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    root = instance(tmp_path, monkeypatch)
    an_owner_column(root)
    owner_state(owner_user_id=None, outcome="none", confirmed_via="cli")(monkeypatch, root)
    with closing(sqlite3.connect(root / DATABASE_ENTRY)) as server:
        assert server.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        server.execute("PRAGMA wal_autocheckpoint=0")
        assert the_line(go(capsys, "pending", "--json")).get("owner_refusal") == "no_account", "barrier: nobody yet"
        with server:
            server.execute("UPDATE users SET is_instance_owner = 1 WHERE id = 2")
        assert the_line(go(capsys, "pending", "--json")).get("owner_refusal", "<missing>") is None, "the owner just named is seen"
    print_success("WAL read")


def test_pending_json_leaves_nothing_beside_a_wal_database_at_rest(tmp_path, monkeypatch, capsys):
    """(h) The server is off and its database still says WAL: reading it leaves no ``-wal`` nor ``-shm`` file behind."""
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    root = instance(tmp_path, monkeypatch)
    an_owner_column(root)
    owner_state(owner_user_id=None, outcome="none", confirmed_via="cli")(monkeypatch, root)
    with closing(sqlite3.connect(root / DATABASE_ENTRY)) as server:
        assert server.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    before = base.everything(root)
    assert the_line(go(capsys, "pending", "--json")).get("owner_refusal") == "no_account"
    assert base.everything(root) == before, "nothing beside the database, nothing written"
    print_success("nothing left")


def without_the_field(monkeypatch, root: Path) -> None:
    """A committed restore as an earlier version wrote it: its state has no ``owner_changed``."""
    owner_state()(monkeypatch, root)
    path = base.state_path(root)
    record = json.loads(path.read_text(encoding="utf-8"))
    record.pop("owner_changed", None)
    path.write_text(json.dumps(record), encoding="utf-8")


@pytest.mark.parametrize(
    ("arrange", "changed"),
    [
        pytest.param(_none, False, id="no-restore"),
        pytest.param(owner_state("pending", owner_changed=False), False, id="a-new-restore"),
        pytest.param(owner_state(owner_changed=False), False, id="refused-with-the-restore-s-choice"),
        pytest.param(owner_state(owner_changed=True), True, id="refused-with-another-account"),
        pytest.param(owner_state(outcome="sent", owner_changed=True), True, id="given-to-another-account"),
        pytest.param(without_the_field, None, id="written-by-an-earlier-version"),
        pytest.param(_unreadable("invalid"), None, id="unreadable"),
    ],
)
def test_pending_json_says_whether_the_owner_s_account_changed(tmp_path, monkeypatch, capsys, arrange, changed):
    """(i) What the state records, ``false`` without a restore, ``null`` where nobody knows. A read: nothing written."""
    print_section(f"(i) owner_changed {changed}")
    root = instance(tmp_path, monkeypatch)
    arrange(monkeypatch, root)
    before = base.everything(root)
    line = the_line(go(capsys, "pending", "--json"))
    assert line.get("owner_changed", "<missing>") is changed, f"owner_changed: {line}"
    assert base.everything(root) == before, "a read writes nothing"
    print_success(f"{changed}")


def test_the_help_and_the_choices_name_owner():
    """(g) §9.2, (j): the words a program may find in ``choices`` and may give to ``--recover``: few, and each one that its
    reader takes (the hosting panel's: a letter, then letters, digits and ``_``, up to 64; six words at most)."""
    assert backup_cli.RECOVER_CHOICES == ("previous", "cancel", "owner", "new_owner"), f"the choices: {backup_cli.RECOVER_CHOICES}"
    assert len(backup_cli.RECOVER_CHOICES) <= 6 and all(re.fullmatch(r"[a-z][a-z0-9_]{0,63}", word) for word in backup_cli.RECOVER_CHOICES)
    print_success("RECOVER_CHOICES")


def test_pending_help_names_the_owner_choice(monkeypatch, capsys):
    """(g) §9.2, (j): the help of ``--recover`` names ``owner`` and ``new_owner``, and ``--yes`` has its own entry."""
    text = cli.help_of(monkeypatch, capsys, "backup", "pending")
    recover = text[text.rindex("--recover") :].split(" --json ")[0]
    assert recover.startswith("--recover CHOICE") and " owner:" in recover and " new_owner:" in recover, f"--recover's own entry of the help names both: {recover}"
    assert " --yes " in text[text.rindex("--recover") :], f"--yes: {text}"
    print_success("pending --help: owner")


# --- (j) --recover new_owner: its usage --------------------------------------------


def usage_error(capsys, *argv: str) -> str:
    """What ``dev.py backup pending <argv>`` says when it is used wrongly: exit 2, nothing on standard output."""
    capsys.readouterr()
    args = parser().parse_args(["backup", "pending", *argv])
    with pytest.raises(SystemExit) as done:
        args.func(args)
    said = capsys.readouterr()
    assert (done.value.code, said.out) == (2, ""), f"exit {done.value.code}: {said.out}{said.err}"
    return said.err


@pytest.fixture
def nothing_to_read(tmp_path, monkeypatch) -> Path:
    """A data directory that is not there: whatever reads it answers exit 5, so an exit 2 read nothing."""
    monkeypatch.delenv("LIBREFOLIO_TEST_MODE", raising=False)
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR", str(tmp_path / "gone"))
    return tmp_path / "gone"


def terminals(monkeypatch, *, stdin: bool, stdout: bool) -> None:
    monkeypatch.setattr("sys.stdin.isatty", lambda: stdin, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: stdout, raising=False)


@pytest.mark.parametrize(
    ("argv", "stdin", "stdout"),
    [
        pytest.param(("--json",), True, True, id="json-at-a-terminal"),
        pytest.param(("--json",), False, False, id="json"),
        pytest.param((), False, True, id="nobody-types"),
        pytest.param((), True, False, id="the-text-goes-to-a-file"),
        pytest.param((), False, False, id="a-script"),
    ],
)
def test_new_owner_without_a_person_to_ask_needs_yes(monkeypatch, capsys, nothing_to_read, argv, stdin, stdout):
    """(j) The question names an address: it is asked only where a person reads it and types. Anywhere else ``--yes``, and
    without it nothing is read, written or made."""
    terminals(monkeypatch, stdin=stdin, stdout=stdout)
    said = usage_error(capsys, *argv, "--recover", "new_owner")
    assert "--yes" in said and "new_owner" in said, said
    assert not nothing_to_read.exists()
    assert go(capsys, "pending", *argv, "--recover", "new_owner", "--yes").code == 5, "barrier: with --yes the data directory is read"
    print_success("exit 2")


@pytest.mark.parametrize("argv", [("--yes",), ("--yes", "--json"), ("--recover", "owner", "--yes"), ("--recover", "previous", "--yes", "--json"), ("--recover", "cancel", "--yes"), ("--cancel", "--yes"), ("--allow-removing-backups", "--yes"), ("--recover", "tomorrow", "--yes")])
def test_yes_goes_with_new_owner_only(monkeypatch, capsys, nothing_to_read, argv):
    """(j) The other choices never ask, so a ``--yes`` there is somebody who means another command: exit 2, nothing read."""
    said = usage_error(capsys, *argv)
    assert "--yes" in said and "new_owner" in said, said
    print_success(f"{' '.join(argv)}: exit 2")


@pytest.mark.parametrize("arrange", [pytest.param(_none, id="no-state"), pytest.param(owner_state(), id="refused-nobody-can-tell"), pytest.param(owner_state("pending"), id="pending"), pytest.param(_unreadable("invalid"), id="unreadable")])
def test_new_owner_where_it_is_not_offered_asks_nothing_and_changes_nothing(tmp_path, monkeypatch, capsys, arrange):
    """(j) At a terminal too: the question comes only once the choice is a valid one (``asks_nothing`` fails on any)."""
    root = instance(tmp_path, monkeypatch)
    arrange(monkeypatch, root)
    before = base.everything(root)
    terminals(monkeypatch, stdin=True, stdout=True)
    ran = go(capsys, "pending", "--recover", "new_owner")
    assert ran.code == (3 if before == base.everything(root) and not base.state_path(root).exists() else 4), ran.out
    assert base.everything(root) == before, "nothing changed"
    print_success(f"exit {ran.code}")


# --- --recover owner where the state does not offer it ----------------------------

NOT_OFFERED = [
    pytest.param(_none, 3, "nothing_to_recover", "none", id="no-state"),
    pytest.param(owner_state(code=None), 4, NOT_VALID, "committed", id="committed-owner-pending"),
    *(pytest.param(owner_state(outcome=value), 4, NOT_VALID, "committed", id=f"committed-{value}") for value in ("sent", "link_only")),
    pytest.param(owner_state(code=None, confirmed_by="cli", confirmed_via="cli"), 4, NOT_VALID, "committed", id="committed-cli-owner-pending"),
    pytest.param(owner_state(owner_user_id=None, outcome="none", confirmed_by="panel", confirmed_via="panel"), 4, NOT_VALID, "committed", id="committed-panel-nobody-picked"),
    pytest.param(owner_state(owner_user_id=None), 4, NOT_VALID, "committed", id="committed-no-owner-error"),
    pytest.param(lambda mp, root: base.write_state(root, "committed"), 4, NOT_VALID, "committed", id="committed-no-owner-at-all"),
    pytest.param(owner_state("pending"), 4, NOT_VALID, "pending", id="pending-owner-error"),
    pytest.param(owner_state("applying"), 4, NOT_VALID, "in_progress", id="applying-owner-error"),
    pytest.param(owner_state("rolled_back"), 4, NOT_VALID, "rolled_back", id="rolled_back-owner-error"),
    pytest.param(_unreadable("invalid"), 4, NOT_VALID, "unreadable", id="unreadable"),
]


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize(("arrange", "code", "error", "after"), NOT_OFFERED)
def test_recover_owner_where_the_state_does_not_offer_it_changes_nothing(tmp_path, monkeypatch, capsys, arrange, code, error, after, as_json):
    """(g) §9.2, B5-1j: anything but a failed owner assignment (no outcome yet, an outcome of A, nobody picked, no
    owner, another phase, an unreadable state): exit 4 ``choice_not_valid``, and with no state at all exit 3
    ``nothing_to_recover``; a ❌ line; nothing on disk changes; A's function is never looked up."""
    print_section("(g) B5-1b --recover owner: not offered")
    root = instance(tmp_path, monkeypatch)
    arrange(monkeypatch, root)
    wired = wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    before = base.everything(root)
    argv = ("pending", *(("--json",) if as_json else ()), "--recover", "owner")
    ran = go(capsys, *argv)
    assert ran.code == code, f"{' '.join(argv)}: exit {code}, not {ran.code}\n{ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert line["state"] == after and "owner" not in line["choices"], f"the state after is {after}, owner not offered: {line}"
        assert (line["recover"], line["error"]) == ({"choice": "owner", "done": False}, error), f"recover not done, error {error}: {line}"
        assert set(line) == KEYS | {"recover", "error"}, f"no owner_link: this command set nothing, whatever the state records: {line}"
    else:
        assert ran.refused and not any(line.startswith("✅") for line in ran.lines), f"not done: a ❌ line, no ✅: {ran.out}"
    assert base.everything(root) == before, "a refused --recover owner changes nothing"
    assert (wired.lookups, wired.fake.calls) == ([], []), f"A's function never reached: {wired.lookups}, {wired.fake.calls}"
    print_success(f"exit {code} {error}")


@pytest.mark.parametrize("choice", ["previous", "cancel"])
def test_the_other_choices_are_not_valid_while_the_owner_assignment_failed(tmp_path, monkeypatch, capsys, choice):
    """(g) §9.2: a failed owner assignment offers ``owner`` only: ``--recover previous`` and ``--recover cancel`` are exit 4
    ``choice_not_valid`` there, the line saying ``["owner"]`` is what is valid, nothing changed."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    before = base.everything(root)
    ran = go(capsys, "pending", "--json", "--recover", choice)
    line = the_line(ran)
    assert (ran.code, line["error"], line["choices"], line["reason"]) == (4, NOT_VALID, ["owner"], "owner_assignment"), f"{choice}: exit 4, owner still offered: {line}"
    assert base.everything(root) == before, "nothing changed"
    print_success(f"{choice}: exit 4, owner still offered")


@pytest.mark.parametrize("choice", ["previous", "cancel"])
@pytest.mark.parametrize("outcome", [Outcome.SENT, Outcome.LINK_ONLY])
def test_the_other_choices_have_no_owner_link_where_an_outcome_is_recorded(tmp_path, monkeypatch, capsys, outcome, choice):
    """(g) CL-12: ``--recover previous`` and ``--recover cancel`` on a state that records ``sent`` or ``link_only``: exit 4,
    and no ``owner_link``: the key is about what this command did, not about what the state records."""
    root = instance(tmp_path, monkeypatch)
    owner_state(outcome=outcome.value)(monkeypatch, root)
    ran = go(capsys, "pending", "--json", "--recover", choice)
    line = the_line(ran)
    assert (ran.code, line["error"]) == (4, NOT_VALID), f"{choice}: not valid there: exit {ran.code}: {line}"
    assert set(line) == KEYS | {"recover", "error"}, f"no owner_link: {line}"
    print_success(f"{choice} on {outcome.value}: no owner_link")


# --- --recover owner, offered -------------------------------------------------------


def run_owner(capsys, as_json: bool) -> Ran:
    return go(capsys, "pending", *(("--json",) if as_json else ()), "--recover", "owner")


def text_of(ran: Ran, as_json: bool) -> str:
    """What the command said in words: standard output, or with ``--json`` standard error."""
    return ran.err if as_json else ran.out


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("outcome", [Outcome.SENT, Outcome.LINK_ONLY])
def test_recover_owner_clears_the_outcome_and_assigns_the_owner_at_once_when_nobody_serves(tmp_path, monkeypatch, capsys, caplog, outcome, as_json):
    """(g) §9.2: nobody serves the data directory: the outcome is cleared, A's function called once for the chosen account,
    its outcome recorded, exit 0 and the lines ``_print_owner_outcome`` prints for it — for ``link_only`` the ⚠️ line that
    names ``user owner-link``, never a link: the stray ``reset_path`` of A's result is in no stream, no log
    line and no state file. A ``--json`` line: committed, no reason, no choice left, ``recover`` done, and ``owner_link``
    ``sent`` or ``not_sent`` (CL-12; exit 0 also when no email went). The human text does not say the key."""
    print_section(f"(g) B5-1b --recover owner: {outcome.value}")
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    fake = FakeA(outcome=outcome)
    wire(monkeypatch, fake)
    expected = outcome_lines(capsys, outcome.value)
    ran = run_owner(capsys, as_json)
    assert ran.code == 0, f"exit 0: exit {ran.code}\n{ran.out}{ran.err}"
    assert fake.calls == [OWNER_ID], f"A called once, for the chosen account: {fake.calls}"
    assert recorded_owner(root) == (OWNER_ID, outcome.value), f"the new outcome recorded, no link key: {recorded_owner(root)}"
    said_lines = text_of(ran, as_json).splitlines()
    missing = [line for line in expected if line not in said_lines]
    assert missing == [], f"the lines of the new outcome are said: {missing}\n{text_of(ran, as_json)}"
    assert not any(line.startswith("❌") for line in said_lines), f"nothing failed: {ran.out}{ran.err}"
    both = ran.out + ran.err
    assert LINK_CANARY not in both and "reset-password" not in both, f"no link in any stream: {both}"
    assert LINK_CANARY not in caplog.text, "no link in any log line"
    if outcome is Outcome.LINK_ONLY:
        warned = [line for line in said_lines if line.startswith("⚠️")]
        assert len(warned) == 1 and "user owner-link" in warned[0], f"link_only: one ⚠️ line that names the command: {said_lines}"
    if as_json:
        line = the_line(ran)
        assert (line["state"], line["reason"], line["choices"], line["recover"]) == ("committed", None, [], {"choice": "owner", "done": True}), f"the line: {line}"
        assert "error" not in line, f"no error when done: {line}"
        assert line.get("owner_link") == OWNER_LINK[outcome], f"[new] CL-12: owner_link {OWNER_LINK[outcome]!r} for a recorded {outcome.value}: {line}"
        assert set(line) == KEYS | {"recover", "owner_link"}, f"the usual keys, recover and owner_link, no reason key: {line}"
        never_in(ran, LINK_CANARY, str(OWNER_ID), FAILED_CODE, OWNER_EMAIL, "reset-password", "link_only")
    else:
        assert "owner_link" not in both and "not_sent" not in both, f"the human text is unchanged: it does not say the key: {both}"
    print_success(f"{outcome.value}: exit 0")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("via", ["cli", "panel"])
def test_recover_owner_clears_the_failed_outcome_of_a_command_line_or_panel_restore_and_assigns_the_owner(tmp_path, monkeypatch, capsys, caplog, via, as_json):
    """(g) B5-1j: the owner picked for a restore confirmed via ``cli`` or ``panel`` whose assignment failed
    (``error:EMAIL_TAKEN``): ``--recover owner`` clears the error and, nobody serving, calls A once for the picked account and
    records its outcome — exit 0, the lines ``_print_owner_outcome`` prints for it, no link anywhere. Red before B5-1j:
    exit 4 ``choice_not_valid``."""
    print_section(f"(g) B5-1j --recover owner via {via}")
    root = instance(tmp_path, monkeypatch)
    owner_state(confirmed_by=via, confirmed_via=via)(monkeypatch, root)
    fake = FakeA(outcome=Outcome.LINK_ONLY)
    wire(monkeypatch, fake)
    snapshot = the_line(go(capsys, "pending", "--json"))
    assert (snapshot["reason"], snapshot["choices"]) == ("owner_assignment", ["owner"]), f"[new] B5-1j: the snapshot offers owner for a restore via {via}: {snapshot}"
    expected = outcome_lines(capsys, "link_only")
    ran = run_owner(capsys, as_json)
    assert ran.code == 0, f"exit 0: exit {ran.code}\n{ran.out}{ran.err}"
    assert fake.calls == [OWNER_ID], f"A called once, for the picked account: {fake.calls}"
    assert recorded_owner(root) == (OWNER_ID, "link_only"), f"the new outcome recorded: {recorded_owner(root)}"
    said_lines = text_of(ran, as_json).splitlines()
    assert [line for line in expected if line not in said_lines] == [], f"the lines of the new outcome are said: {text_of(ran, as_json)}"
    assert LINK_CANARY not in ran.out + ran.err + caplog.text and "reset-password" not in ran.out + ran.err, "no link in any stream or log"
    if as_json:
        line = the_line(ran)
        assert line.get("owner_link") == "not_sent", f"[new] CL-12: exit 0 with owner_link not_sent for a restore via {via}: {line}"
        assert set(line) == KEYS | {"recover", "owner_link"}, f"the usual keys, recover and owner_link: {line}"
    print_success(f"via {via}: recovered")


def test_the_link_only_line_names_the_command_that_sends_the_link_and_prints_no_link(capsys):
    """(g) R13: the ``link_only`` line of ``_print_owner_outcome`` is one ⚠️ line that says the account is set, no email
    could be sent and ``user owner-link`` sends the link (OD-C6): no link, path or token, even when the state object still carries
    an ``owner_reset_path`` attribute (a stale one is never read)."""
    capsys.readouterr()
    backup_cli._print_owner_outcome(SimpleNamespace(owner_user_id=OWNER_ID, owner_outcome="link_only", owner_reset_path=LINK_CANARY))
    out = capsys.readouterr().out
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) == 1 and lines[0].startswith("⚠️") and "./dev.py user owner-link" in lines[0], f"one ⚠️ line that names the command: {out!r}"
    assert " log" not in lines[0].lower(), f"OD-C6: the link is in no log, and the line does not send there: {out!r}"
    assert LINK_CANARY not in out and "reset-password" not in out, f"no link, no path: {out!r}"
    print_success("link_only: one ⚠️ line, the command, no link")


@pytest.mark.parametrize("outcome", ["already_issued", "already_done"])
def test_the_outcomes_a_no_longer_answers_are_not_said_as_a_success(capsys, outcome):
    """(g) R13: ``already_issued`` and ``already_done`` are gone from A: a state that still records one (never written by
    this LibreFolio) is not reported as an account that is set — it falls in the generic ❌ line."""
    capsys.readouterr()
    backup_cli._print_owner_outcome(SimpleNamespace(owner_user_id=OWNER_ID, owner_outcome=outcome))
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert len(lines) == 1 and lines[0].startswith("❌"), f"[new] R13: {outcome} is no known outcome: {lines}"
    print_success(f"{outcome}: not a success")


def test_recover_owner_drops_a_stale_link_key_from_the_state(tmp_path, monkeypatch, capsys, caplog):
    """(g) R13: a state of an older LibreFolio that still holds ``owner_reset_path``: after ``--recover owner`` the file has
    no such key and the old link is in no stream and no log line."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    with_stale_link(root)
    wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    ran = run_owner(capsys, False)
    assert ran.code == 0, f"exit 0: exit {ran.code}\n{ran.out}{ran.err}"
    assert recorded_owner(root) == (OWNER_ID, "sent"), f"recorded, the stale key and its link gone: {recorded_owner(root)}"
    assert LINK_CANARY not in ran.out + ran.err + caplog.text, "the old link is in no stream and no log"
    print_success("stale link dropped")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
def test_recover_owner_says_the_new_error_and_exits_5_when_a_refuses_again(tmp_path, monkeypatch, capsys, as_json):
    """(g) §9.2: A refuses again (another code): the new ``error:<CODE>`` is recorded, exit 5 ``owner_assignment_failed``,
    a ❌ line with the code and no ✅ line; the snapshot offers ``owner`` again, still without the code."""
    root = instance(tmp_path, monkeypatch)
    owner_state(code=FAILED_CODE)(monkeypatch, root)
    fake = FakeA(raises=FakeOwnerAssignmentError(OTHER_CODE))
    wire(monkeypatch, fake)
    ran = run_owner(capsys, as_json)
    assert ran.code == 5, f"exit 5: exit {ran.code}\n{ran.out}{ran.err}"
    assert fake.calls == [OWNER_ID], f"A called once: {fake.calls}"
    assert recorded_owner(root) == (OWNER_ID, f"error:{OTHER_CODE}"), f"the new code recorded: {recorded_owner(root)}"
    said_lines = text_of(ran, as_json).splitlines()
    failed = [line for line in said_lines if line.startswith("❌")]
    assert failed and OTHER_CODE in " ".join(failed) and not any(line.startswith("✅") for line in said_lines), f"a ❌ line with the code, no ✅: {ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert (line["state"], line["reason"], line["choices"], line["recover"], line["error"]) == ("committed", "owner_assignment", ["owner"], {"choice": "owner", "done": False}, "owner_assignment_failed"), f"the line: {line}"
        assert set(line) == KEYS | {"recover", "error"}, f"no owner_link when the assignment fails again: {line}"
        never_in(ran, OTHER_CODE, FAILED_CODE, str(OWNER_ID), OWNER_EMAIL)
    print_success("refused again: exit 5")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
def test_recover_owner_can_be_run_again_after_a_new_failure(tmp_path, monkeypatch, capsys, as_json):
    """(g) §9.2: after exit 5 the same state offers ``owner`` again: a second run, A answering now, exits 0."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    with monkeypatch.context() as first:
        wire(first, FakeA(raises=FakeOwnerAssignmentError(OTHER_CODE)))
        assert run_owner(capsys, as_json).code == 5, "precondition: the first run fails again"
    fake = FakeA(outcome=Outcome.SENT)
    wire(monkeypatch, fake)
    ran = run_owner(capsys, as_json)
    assert ran.code == 0 and fake.calls == [OWNER_ID], f"the second run assigns the owner: exit {ran.code}, {fake.calls}\n{ran.out}{ran.err}"
    assert recorded_owner(root) == (OWNER_ID, "sent"), f"sent: {recorded_owner(root)}"
    if as_json:
        line = the_line(ran)
        assert line.get("owner_link") == "sent", f"[new] CL-12: the run that set the account says owner_link sent: {line}"
    print_success("fail then succeed")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("missing", ["a-missing", "a-transient-failure"])
def test_recover_owner_says_it_is_set_at_the_next_start_when_nothing_is_recorded(tmp_path, monkeypatch, capsys, missing, as_json):
    """(g) §9.2: A's function missing (``ImportError``) or failing with something that is not its refusal: no outcome is
    recorded, exit 0, a ⏳ line (the account is set at the next start), no ❌ line; the outcome stays cleared and the
    snapshot offers nothing."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    with_stale_link(root)
    wired = wire(monkeypatch, None if missing == "a-missing" else FakeA(raises=RuntimeError("b51c transient failure text")))
    expected = outcome_lines(capsys, None)
    ran = run_owner(capsys, as_json)
    assert ran.code == 0, f"exit 0: exit {ran.code}\n{ran.out}{ran.err}"
    assert wired.lookups == ["_assign_owner"], f"A's function looked up once, through owner._assign_owner: {wired.lookups}"
    assert recorded_owner(root) == (OWNER_ID, None), f"nothing recorded, the old outcome and a stale link gone: {recorded_owner(root)}"
    said_lines = text_of(ran, as_json).splitlines()
    assert [line for line in expected if line not in said_lines] == [] and any(line.startswith("⏳") for line in said_lines), f"the ⏳ line: {ran.out}{ran.err}"
    assert not any(line.startswith("❌") for line in said_lines), f"not a failure: {ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert (line["state"], line["reason"], line["choices"], line["recover"]) == ("committed", None, [], {"choice": "owner", "done": True}), f"the line: {line}"
        assert "error" not in line, f"no error: {line}"
        assert set(line) == KEYS | {"recover"}, f"no owner_link when nothing was recorded: {line}"
    print_success(f"{missing}: exit 0, pending")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
def test_recover_owner_while_a_server_serves_clears_the_outcome_and_calls_nothing(tmp_path, monkeypatch, capsys, as_json):
    """(g) §9.2: a server serves the data directory: the outcome is cleared and nothing else changes (the file has no
    ``owner_reset_path`` key before nor after), A's function is not even looked up, exit 0 and one ✅ line saying the
    account is set when LibreFolio starts again."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    wired = wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    before = json.loads(base.state_path(root).read_text(encoding="utf-8"))
    with serving(root):
        ran = run_owner(capsys, as_json)
    assert ran.code == 0, f"exit 0: exit {ran.code}\n{ran.out}{ran.err}"
    assert (wired.lookups, wired.fake.calls) == ([], []), f"a running server only retries at its start: A not reached: {wired.lookups}, {wired.fake.calls}"
    after = json.loads(base.state_path(root).read_text(encoding="utf-8"))
    assert "owner_reset_path" not in before and "owner_reset_path" not in after, f"no owner_reset_path key before nor after: {sorted(before)} / {sorted(after)}"
    assert after["owner_outcome"] is None, f"cleared: {after}"
    assert {key: value for key, value in after.items() if key != "owner_outcome"} == {key: value for key, value in before.items() if key != "owner_outcome"}, "nothing else changed"
    said_lines = text_of(ran, as_json).splitlines()
    done = [line for line in said_lines if line.startswith("✅")]
    assert len(done) == 1 and "start" in done[0].lower() and not any(line.startswith("❌") for line in said_lines), f"one ✅ line about the next start: {ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert (line["state"], line["reason"], line["choices"], line["recover"]) == ("committed", None, [], {"choice": "owner", "done": True}), f"the line: {line}"
        assert set(line) == KEYS | {"recover"}, f"no owner_link: the running server sets the account at its next start: {line}"
        never_in(ran, LINK_CANARY, str(OWNER_ID), FAILED_CODE)
    print_success("served: cleared, A not called")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
def test_recover_owner_while_the_owner_lock_is_held_is_exit_5_restore_in_use(tmp_path, monkeypatch, capsys, as_json):
    """(g) §9.2: another process holds ``.restore/owner.lock``: exit 5 ``restore_in_use``, a ❌ line (naming it), no ✅ line,
    the state byte for byte, A not reached; the snapshot still offers ``owner``."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    wired = wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    with owner_lock_held(root):
        before = base.everything(root)
        ran = run_owner(capsys, as_json)
        after = base.everything(root)
    assert ran.code == 5, f"exit 5: exit {ran.code}\n{ran.out}{ran.err}"
    assert after == before, "the state and the folder as they were"
    assert (wired.lookups, wired.fake.calls) == ([], []), f"A not reached: {wired.lookups}"
    said_lines = text_of(ran, as_json).splitlines()
    failed = [line for line in said_lines if line.startswith("❌")]
    assert failed and "restore_in_use" in " ".join(failed) and not any(line.startswith("✅") for line in said_lines), f"a ❌ line with restore_in_use: {ran.out}{ran.err}"
    if as_json:
        line = the_line(ran)
        assert (line["state"], line["reason"], line["choices"], line["recover"], line["error"]) == ("committed", "owner_assignment", ["owner"], {"choice": "owner", "done": False}, "restore_in_use"), f"the line: {line}"
        assert set(line) == KEYS | {"recover", "error"}, f"no owner_link: {line}"
    print_success("owner lock held: exit 5")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize(
    ("raised", "code", "error"),
    [
        pytest.param("not-failed", 3, "nothing_to_recover", id="reset-meanwhile"),
        pytest.param("oserror", 5, "failed", id="oserror"),
        pytest.param("path", 5, "failed", id="backup-path-error"),
    ],
)
def test_recover_owner_maps_what_the_reset_raises(tmp_path, monkeypatch, capsys, raised, code, error, as_json):
    """(g) §9.2: ``RestoreOwnerNotFailedError`` (someone reset it meanwhile): exit 3 ``nothing_to_recover``;
    ``OSError`` or ``BackupPathError``: exit 5 ``failed``. A ❌ line, no ✅ line, A not reached, nothing claimed done."""
    apply = importlib.import_module(APPLY_MODULE)
    paths = importlib.import_module("backend.app.services.platform.instance_backup.paths")
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    wired = wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    errors = {
        "not-failed": lambda: getattr(apply, "RestoreOwnerNotFailedError", None) and apply.RestoreOwnerNotFailedError("someone reset it"),
        "oserror": lambda: OSError(errno.EIO, os.strerror(errno.EIO)),
        "path": lambda: paths.BackupPathError(root),
    }
    error_to_raise = errors[raised]()
    assert error_to_raise is not None, "[new] B5-1b §9.1: apply.RestoreOwnerNotFailedError does not exist yet"

    def refused(*args: Any, **kwargs: Any) -> bool:
        raise error_to_raise

    monkeypatch.setattr(apply, "reset_owner_assignment", refused, raising=False)
    before = base.everything(root)
    ran = run_owner(capsys, as_json)
    assert ran.code == code, f"{raised}: exit {code}, not {ran.code}\n{ran.out}{ran.err}"
    said_lines = text_of(ran, as_json).splitlines()
    assert any(line.startswith("❌") for line in said_lines) and not any(line.startswith("✅") for line in said_lines), f"a ❌ line, no ✅: {ran.out}{ran.err}"
    assert (wired.lookups, wired.fake.calls) == ([], []), f"A not reached: {wired.lookups}"
    assert base.everything(root) == before, "nothing changed"
    if as_json:
        line = the_line(ran)
        assert (line["recover"], line["error"]) == ({"choice": "owner", "done": False}, error), f"recover not done, error {error}: {line}"
        assert set(line) == KEYS | {"recover", "error"}, f"no owner_link: {line}"
    print_success(f"{raised}: exit {code}")


@pytest.mark.parametrize("as_json", [False, True], ids=["human", "json"])
@pytest.mark.parametrize("path", ["served", "assigned"])
def test_a_second_recover_owner_finds_a_state_that_does_not_offer_it(tmp_path, monkeypatch, capsys, path, as_json):
    """(g) §9.2 idempotence: once the outcome is cleared (a server served) or replaced (A answered) the state offers no
    ``owner``: the second run is exit 4 ``choice_not_valid`` and changes nothing, A is not called again."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    fake = FakeA(outcome=Outcome.SENT)
    wire(monkeypatch, fake)
    with serving(root) if path == "served" else nullcontext():
        first = run_owner(capsys, as_json)
    assert first.code == 0, "precondition: the first run is done"
    calls = list(fake.calls)
    after_first = base.everything(root)
    second = run_owner(capsys, as_json)
    assert second.code == 4, f"the second run: exit 4, not {second.code}\n{second.out}{second.err}"
    assert base.everything(root) == after_first and fake.calls == calls, "the second run changed nothing and called nothing"
    if as_json:
        assert the_line(second)["error"] == NOT_VALID, f"choice_not_valid: {second.out}"
        assert set(the_line(second)) == KEYS | {"recover", "error"}, f"the second run set nothing: no owner_link: {second.out}"
        said_link = the_line(first).get("owner_link", "<absent>")
        expected_link = "<absent>" if path == "served" else "sent"
        assert said_link == expected_link, f"[new] CL-12: the first run's owner_link is {expected_link}: {first.out}"
    print_success(f"{path}: second run exit 4")


def test_recover_owner_has_no_owner_link_when_another_start_set_the_account_meanwhile(tmp_path, monkeypatch, capsys):
    """(g) CL-12: ``owner_link`` is there only when this very command set the account. A server that starts right after the
    error is cleared, and sets it first (``sent`` recorded before this command's own step runs, which then finds nothing
    pending): exit 0, the state records ``sent``, A not reached from here, and no ``owner_link``."""
    apply = importlib.import_module(APPLY_MODULE)
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    wired = wire(monkeypatch, FakeA(outcome=Outcome.LINK_ONLY))
    reset = apply.reset_owner_assignment

    def reset_then_another_start_sets_it(*args: Any, **kwargs: Any) -> bool:
        served = reset(*args, **kwargs)
        stage_id = json.loads(base.state_path(root).read_text(encoding="utf-8"))["stage_id"]
        apply.record_owner_outcome(root, stage_id, "sent")
        return served

    monkeypatch.setattr(apply, "reset_owner_assignment", reset_then_another_start_sets_it)
    ran = run_owner(capsys, True)
    line = the_line(ran)
    assert ran.code == 0 and recorded_owner(root) == (OWNER_ID, "sent"), f"precondition: done, the other start's outcome recorded: exit {ran.code}, {recorded_owner(root)}"
    assert (wired.lookups, wired.fake.calls) == ([], []), f"precondition: this command did not set the account: {wired.lookups}"
    assert set(line) == KEYS | {"recover"}, f"no owner_link: this command did not set the account: {line}"
    print_success("set by someone else: no owner_link")


# --- --json: one line that names nothing, no log line on standard output -----------

#: How each scenario of ``--recover owner --json`` is set up: the fake, whether a server serves or the lock is held, and
#: what the line must say happened (barrier: the recovery really ran, so that "names nothing" is not true of a refusal),
#: ``owner_link`` last (``None``: the key is absent).
SCENARIOS = [
    pytest.param(FakeA(outcome=Outcome.SENT), "free", True, None, "sent", id="sent"),
    pytest.param(FakeA(outcome=Outcome.LINK_ONLY), "free", True, None, "not_sent", id="link_only"),
    pytest.param(FakeA(raises=FakeOwnerAssignmentError(OTHER_CODE)), "free", False, "owner_assignment_failed", None, id="refused-again"),
    pytest.param(FakeA(outcome=Outcome.SENT), "served", True, None, None, id="served"),
    pytest.param(FakeA(outcome=Outcome.SENT), "locked", False, "restore_in_use", None, id="locked"),
]


@pytest.mark.parametrize(("fake", "where", "done", "error", "link"), SCENARIOS)
def test_recover_owner_json_is_one_line_that_names_nothing(tmp_path, monkeypatch, capsys, fake, where, done, error, link):
    """(g) §9.2, CL-12: whatever happened, standard output is the one line, whose keys are the usual ones plus ``recover``
    (and ``error``, and ``owner_link``), and it holds none of the owner's id, address, link, either code, the word
    ``link_only``, the administrator, the stage or the data directory."""
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", OWNER_EMAIL)
    root = instance(tmp_path, monkeypatch, CANARY_FOLDER)
    owner_state(confirmed_by=CANARY_USER, stage_id=CANARY_STAGE)(monkeypatch, root)
    with_stale_link(root)
    wire(monkeypatch, FakeA(outcome=fake.outcome, raises=fake.raises))
    with serving(root) if where == "served" else owner_lock_held(root) if where == "locked" else nullcontext():
        ran = run_owner(capsys, True)
    line = the_line(ran)
    assert line.get("recover") == {"choice": "owner", "done": done} and line.get("error") == error, f"barrier: the recovery ran as the scenario says (done {done}, error {error}): {line}"
    assert line.get("owner_link", "<absent>") == (link or "<absent>"), f"[new] CL-12: owner_link {link or 'absent'}: {line}"
    extra = {"recover"} | ({"error"} if error else set()) | ({"owner_link"} if link else set())
    assert set(line) == KEYS | extra, f"the usual keys and {sorted(extra)}, no other: {line}"
    never_in(ran, *CANARIES, str(OWNER_ID), OWNER_EMAIL, "@", LINK_CANARY, "reset-password", "#token=", "link_only", FAILED_CODE, OTHER_CODE, "owner_user_id", "owner_reset_path")
    assert os.fspath(root) not in ran.out, "no path on standard output"
    print_success(f"{where}: one line, names nothing")


def test_log_lines_of_the_owner_recovery_never_reach_standard_output(tmp_path, monkeypatch, capsys):
    """(g) §9.2: the reset and the step log (the reset one line, the step one more); a logging handler writing to standard
    output must not put them before the line: with ``--json`` standard output is that one line alone."""
    root = instance(tmp_path, monkeypatch)
    owner_state()(monkeypatch, root)
    wire(monkeypatch, FakeA(outcome=Outcome.SENT))
    other = cli.make_data_dir(tmp_path / "other")
    base.unreadable_as(monkeypatch, other, "invalid")
    with logs_to_stdout() as handler:
        # Control: this handler would show the log line of a module on standard output.
        base.apply_module().restore_state_problem(other)
        control = capsys.readouterr().out
        assert handler.messages and control, f"precondition: a module's log line reaches this handler's standard output: {handler.messages}: {control!r}"
        seen = len(handler.messages)
        ran = run_owner(capsys, True)
    line = the_line(ran)
    assert ran.code == 0 and line["recover"]["done"] is True, f"exit 0, done: {ran.out}"
    assert len(handler.messages) > seen, f"barrier: the recovery logged (the reset's line), so the check proves something: {handler.messages}"
    print_success("no log line on standard output")
