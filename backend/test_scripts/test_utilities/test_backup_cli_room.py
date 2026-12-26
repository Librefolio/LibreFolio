"""
What ``dev.py backup`` says and asks about the kept backups a restore may delete to make room for its safety backup (L10,
developer decisions of 24/12/2026). Selector: ``utils backup-cli-room``.

(a) ``restore`` at the terminal: the whole list, then the word ``delete``, then ``restore``. Anything else confirms nothing,
    deletes nothing, removes the checked copy, exit 1; the second question is never asked.
(b) ``restore --yes``: without ``--allow-removing-backups`` nothing is confirmed, exit 1, and the option is named; with it the
    permission holds the ids listed. A restore that needs no backup is as before, with the option and without.
(c) ``pending``: which case a restore waiting for room is in, and what to do. A restore that cancelled itself says how much room
    was missing.
(d) ``pending --allow-removing-backups``: the permission saved, then the restart at once; the reason an earlier start left is
    no outcome. 1 when it would not be enough, with nothing waiting, and for a restore of the hosting panel; nothing saved.
(e) ``pending --json``: ``space``, counted when it is read; ``null`` whenever ``waiting`` is not ``no_space``. No id, name or path.

Pure: the server is the script of ``test_backup_cli_restart.py``, the free room of the disk is the test's. POSIX only.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import shutil
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from backend.app.services.platform.instance_backup import apply, paths, restart_request, restore_room
from backend.app.services.platform.instance_backup.retention import CleanupPolicy
from backend.test_scripts.test_services import test_backup_retention as retention_cases
from backend.test_scripts.test_utilities import test_backup_cli as cli
from backend.test_scripts.test_utilities import test_backup_cli_restart as restart_cli
from backend.test_scripts.test_utilities import test_backup_cli_restore as restore_cli
from backend.test_scripts.test_utils import print_success
from scripts import backup_room

pytestmark = pytest.mark.skipif(os.name == "nt", reason="locks and file modes are POSIX only")

app_version = cli.app_version
head_database = cli.head_database
no_inherited_instance_key = restore_cli.no_inherited_instance_key
no_inherited_block = restore_cli.no_inherited_block
no_inherited_restore_limit = restore_cli.no_inherited_restore_limit
no_restart = restore_cli.no_restart
server = restart_cli.server
archive = restart_cli.archive
run = restore_cli.run
Server = restart_cli.Server

MB = 1024 * 1024
OPTION = "--allow-removing-backups"
QUESTION = 'Type "delete"'
CONFIRMATION = 'Type "restore"'
PERMISSION = backup_room.permission


def planted(root: Path, *days: int, size: int = 10 * MB) -> list[retention_cases.Planted]:
    """Kept backups made ``days`` days ago."""
    now = datetime.now(UTC).replace(microsecond=0)
    return [retention_cases.plant_kept(root, created=now - timedelta(days=day), size=size) for day in days]


def ids(items: list[retention_cases.Planted]) -> list[str]:
    return [item.job.job_id for item in items]


def left(items: list[retention_cases.Planted]) -> list[bool]:
    return [item.archive.is_file() for item in items]


@pytest.fixture
def needed(server, monkeypatch) -> list[retention_cases.Planted]:
    """Two kept backups that the check finds the safety backup needs."""
    items = planted(server.root, 1, 9)
    monkeypatch.setattr(restore_room, "settle", lambda problem, *_, **__: (problem, tuple(ids(items))))
    surely(monkeypatch, "certain")
    return items


def surely(monkeypatch, room: str) -> None:
    """Every report read says how sure the need is: ``certain`` or ``possible``."""
    monkeypatch.setattr(backup_room, "permission", lambda args, report, data_dir: PERMISSION(args, report.model_copy(update={"room_missing": room}), data_dir))


def typed(monkeypatch, *lines: str) -> Any:
    return restore_cli.stdin_with(monkeypatch, "\n".join(lines) + "\n", terminal=True)


def nothing_done(root: Path, items: list[retention_cases.Planted]) -> None:
    assert apply.read_restore(root) is None and cli.stages_left(root) == [], "nothing confirmed, no copy left"
    assert left(items) == [True] * len(items) and not restart_cli.request_left(root)


def assert_listed(out: str, items: list[retention_cases.Planted]) -> None:
    lines = [line for line in out.splitlines() if line.startswith("     • ")]
    assert [line.split()[-1] for line in lines] == [item.folder.name for item in items], out
    assert all(f"{item.job.created_at:%Y-%m-%d %H:%M} UTC" in line and "10.0 MB" in line for item, line in zip(items, lines, strict=True)), lines


# =============================================================================
# (a) At the terminal
# =============================================================================


def test_the_list_is_shown_then_the_two_words_confirm(server, archive, needed, monkeypatch, capsys):
    with typed(monkeypatch, "delete", "restore"):
        assert run("restore", archive) == 0
    out = capsys.readouterr().out
    assert "⚠️  These 2 backups may be deleted (20.0 MB)" in out and f"In {paths.backups_dir(server.root)}:" in out, out
    assert_listed(out, needed)
    assert out.index("•") < out.index(QUESTION) < out.index(CONFIRMATION), out
    state = apply.read_restore(server.root)
    assert (state.status, state.allow_removing_backups, state.allowed_at) == ("pending", ids(needed), state.confirmed_at)
    assert left(needed) == [True, True], "only the start deletes"
    print_success("the list, delete, restore: confirmed with the ids shown")


@pytest.mark.parametrize("answer", ["", "no", "yes", "Delete", "restore"])
def test_any_other_answer_confirms_nothing(server, archive, needed, monkeypatch, capsys, answer):
    with typed(monkeypatch, answer, "restore"):
        assert run("restore", archive) == 1
    out = capsys.readouterr().out
    assert "ℹ️  Nothing restored, and no backup deleted" in out and CONFIRMATION not in out, out
    nothing_done(server.root, needed)


def test_delete_without_restore_confirms_nothing(server, archive, needed, monkeypatch, capsys):
    with typed(monkeypatch, "delete", "no"):
        assert run("restore", archive) == 1
    assert "Nothing restored" in capsys.readouterr().out
    nothing_done(server.root, needed)


def test_the_option_answers_the_first_question_only(server, archive, needed, monkeypatch, capsys):
    with typed(monkeypatch, "restore"):
        assert run("restore", archive, OPTION) == 0
    out = capsys.readouterr().out
    assert QUESTION not in out and CONFIRMATION in out and "2 backups kept on this server may be deleted, as allowed" in out, out
    assert apply.read_restore(server.root).allow_removing_backups == ids(needed)


# =============================================================================
# (b) In a script
# =============================================================================


def test_yes_alone_confirms_nothing_and_names_the_option(server, archive, needed, capsys):
    server.serve()
    assert run("restore", archive, "--yes") == 1
    out = capsys.readouterr().out
    assert "❌ Nothing restored: the safety backup needs the room of these 2 backups (20.0 MB)" in out and f"      {OPTION}" in out.splitlines(), out
    assert_listed(out, needed)
    nothing_done(server.root, needed)
    print_success("--yes alone: nothing confirmed, nobody stopped")


@pytest.mark.parametrize("room", ["certain", "possible", None])
@pytest.mark.parametrize(("to_allow", "allowed", "missing"), [([], False, False), ([], True, False), (["a" * 32], True, False), (["a" * 32], False, True)])
def test_the_rule_of_the_permission(to_allow, allowed, missing, room):
    """Only a room that surely lacks stops a script; a report that does not say is taken as sure."""
    assert backup_room.permission_missing(SimpleNamespace(backups_to_allow=to_allow, room_missing=room), allowed) is (missing and room != "possible")


def test_yes_alone_goes_on_when_the_room_only_may_lack(server, archive, needed, monkeypatch, capsys):
    """Said, and with no permission given: ``--yes`` is none. A restore without room would wait."""
    surely(monkeypatch, "possible")
    assert run("restore", archive, "--yes") == 0
    out = capsys.readouterr().out
    assert "⚠️  There may be too little room for the safety backup" in out and "the restore waits" in out and OPTION in out, out
    assert "as allowed" not in out and "❌" not in out and "•" not in out, out
    state = apply.read_restore(server.root)
    assert (state.status, state.allow_removing_backups, state.allowed_at, left(needed)) == ("pending", None, None, [True, True])


def test_the_terminal_asks_even_when_the_room_only_may_lack(server, archive, needed, monkeypatch, capsys):
    surely(monkeypatch, "possible")
    with typed(monkeypatch, "", "restore"):
        assert run("restore", archive) == 1
    assert QUESTION in capsys.readouterr().out
    nothing_done(server.root, needed)


def test_yes_with_the_option_confirms_and_restarts(server, archive, needed, capsys):
    server.serve()
    server.script = restart_cli.applied(server)
    assert run("restore", archive, "--yes", OPTION) == 0
    out = capsys.readouterr().out
    assert "2 backups kept on this server may be deleted, as allowed" in out and "✅ The restore was applied" in out, out
    assert json.loads(paths.restore_state_path(server.root).read_text(encoding="utf-8"))["allow_removing_backups"] == ids(needed)


@pytest.mark.parametrize("option", [(), (OPTION,)])
def test_a_restore_that_needs_no_backup_is_as_before(server, archive, monkeypatch, capsys, option):
    items = planted(server.root, 1)
    monkeypatch.setattr(restore_room, "settle", lambda problem, *_, **__: (problem, ()))
    assert run("restore", archive, "--yes", *option) == 0
    assert "may be deleted" not in capsys.readouterr().out
    state = apply.read_restore(server.root)
    assert (state.allow_removing_backups, state.allowed_at, left(items)) == (None, None, [True])


@pytest.mark.parametrize("option", [(), (OPTION,)])
def test_without_a_terminal_and_without_yes_nothing_is_confirmed(server, archive, needed, monkeypatch, capsys, option):
    with restore_cli.stdin_with(monkeypatch, "delete\nrestore\n", terminal=False):
        assert run("restore", archive, *option) == 1
    assert "add --yes" in capsys.readouterr().out
    nothing_done(server.root, needed)


@pytest.mark.parametrize("option", [(), (OPTION,)])
def test_a_dry_run_asks_and_allows_nothing(server, archive, needed, capsys, option):
    assert run("restore", archive, "--dry-run", *option) == 0
    assert QUESTION not in capsys.readouterr().out
    nothing_done(server.root, needed)


def test_a_backup_gone_since_the_list_confirms_nothing(server, archive, needed, monkeypatch, capsys):
    """The permission is for the backups shown: one that is not there any more is refused, never replaced by another."""
    listed = backup_room.permission

    def then_gone(args, report, data_dir) -> bool:
        answer = listed(args, report, data_dir)
        needed[1].archive.unlink()
        return answer

    monkeypatch.setattr(backup_room, "permission", then_gone)
    assert run("restore", archive, "--yes", OPTION) == 1
    out = capsys.readouterr().out
    assert "(backups_not_removable)" in out and out.rstrip().endswith("\n\n👉 Restore the archive again: the list is made anew"), out
    assert apply.read_restore(server.root) is None


# =============================================================================
# (c) pending
# =============================================================================


@pytest.fixture
def waits(server, monkeypatch) -> Callable[..., None]:
    """A restore the last start left waiting for room: ``short`` bytes are missing on the disk now."""
    monkeypatch.setattr(restore_room.retention, "policy_of_data_dir", lambda *_, **__: CleanupPolicy())
    monkeypatch.setattr(restore_room.storage_limit, "safety_backup_estimate", lambda *_: MB)
    free = 100 * MB
    monkeypatch.setattr(restore_room.shutil, "disk_usage", lambda _path: SimpleNamespace(total=1000 * MB, used=900 * MB, free=free))

    def write(short: int, **fields: Any) -> None:
        state = {"waiting": "no_space", "needed_bytes": free + short, "missing_bytes": max(short, 0), "confirmed_via": "cli", "confirmed_at": datetime.now(UTC), **fields}
        restore_cli.write_state(server.root, "pending", **state)

    return write


def allowed(items: list[retention_cases.Planted]) -> dict[str, Any]:
    return {"allow_removing_backups": ids(items), "allowed_at": datetime.now(UTC)}


def said(capsys, *argv: str) -> tuple[int, str]:
    code = run("pending", *argv)
    return code, capsys.readouterr().out


def test_pending_that_needs_a_permission_lists_the_backups_and_the_command(server, waits, capsys):
    items = planted(server.root, 1, 9, 20)
    waits(15 * MB)
    code, out = said(capsys)
    assert code == 0 and "⚠️  No room for the safety backup, unless these 2 backups are deleted (no_space)" in out, out
    assert_listed(out, items[1:])
    assert "      ./dev.py backup pending --allow-removing-backups" in out.splitlines() and "Or free 15.0 MB" in out, out


def test_pending_without_room_says_how_much_is_missing(server, waits, capsys):
    planted(server.root, 1)
    waits(214 * MB + 1)
    code, out = said(capsys)
    assert code == 0 and "214.1 MB are missing (no_space)" in out and "Free at least 214.1 MB" in out, f"rounded up, or freeing it would not be enough: {out}"
    assert OPTION not in out and "•" not in out, "no permission would be enough: none is asked"


def test_pending_with_room_now_says_to_restart(server, waits, capsys):
    planted(server.root, 1)
    waits(-MB)
    code, out = said(capsys)
    assert code == 0 and "There is room for the safety backup now" in out and "(no_space)" in out and OPTION not in out, out


def test_pending_already_allowed_lists_what_may_go(server, waits, capsys):
    items = planted(server.root, 1, 9)
    waits(5 * MB, **allowed(items))
    code, out = said(capsys)
    assert code == 0 and "The next start may delete these 2 backups, as allowed (no_space)" in out and OPTION not in out, out
    assert_listed(out, items)


def test_pending_allowed_and_no_longer_enough_warns_before_a_restart(server, waits, capsys):
    items = planted(server.root, 1)
    waits(57 * MB, **allowed(items))
    code, out = said(capsys)
    assert code == 0 and "no longer enough: 47.0 MB are missing (no_space)" in out and "the restore cancels itself" in out, out


@pytest.mark.parametrize(("missing", "removed", "words"), [(47 * MB, 0, "needed 47.0 MB more"), (None, 0, "did not fit"), (MB, 1, "1 of the backups you allowed was deleted")])
def test_pending_after_a_restore_that_cancelled_itself(server, capsys, missing, removed, words):
    restore_cli.write_state(server.root, "rolled_back", reason="allowed_backups_not_enough", missing_bytes=missing, removed_backups=removed)
    code, out = said(capsys)
    assert code == 0 and "The last restore cancelled itself" in out and words in out and "👉" in out, out
    assert ("no backup was deleted" in out) is (removed == 0), out


def stuck_state(server, items: list[retention_cases.Planted], **fields: Any) -> None:
    restore_cli.write_state(server.root, "rolled_back", reason="allowed_backups_not_enough", **{"missing_bytes": 46 * MB, "stuck_backups": ids(items), **fields})


@pytest.mark.parametrize(("days", "removed"), [((9,), 0), ((9,), 1), ((1, 9), 2)])
def test_a_backup_that_could_not_be_deleted_is_named(server, capsys, days, removed):
    items = planted(server.root, *days)
    stuck_state(server, items, removed_backups=removed)
    code, out = said(capsys)
    lines = out.splitlines()
    assert code == 0 and lines[0] == "⚠️  The last restore cancelled itself: the data is as it was (allowed_backups_not_enough)", out
    assert f"   {len(days)} of the backups you allowed could not be deleted, so the safety backup lacked 46.0 MB" in lines, out
    gone = {0: None, 1: "   1 other backup you allowed was deleted", 2: "   2 other backups you allowed were deleted"}[removed]
    assert (gone in lines) if gone else ("other backup" not in out), out
    assert f"   Not deleted, in {paths.backups_dir(server.root)}:" in lines and "Even without" not in out, out
    assert_listed(out, items)
    asked = "Delete that backup yourself" if len(days) == 1 else "Delete those backups yourself"
    assert '👉 Read why in the log of that start: "A kept backup could not be removed"' in lines and f"   {asked}, or free at least 46.0 MB on the data disk" in lines, out
    assert lines[-1] == "   Then restore the archive again", out


def test_a_stuck_backup_deleted_since_is_not_asked_for_again(server, capsys):
    [item] = planted(server.root, 9)
    stuck_state(server, [item])
    item.archive.unlink()
    shutil.rmtree(item.folder)
    code, out = said(capsys)
    assert code == 0 and "could not be deleted" in out and "•" not in out and "yourself" not in out and "ree at least 46.0 MB" in out, out


def test_the_json_line_keeps_its_fields(server, capsys):
    stuck_state(server, planted(server.root, 9))
    code, out = said(capsys, "--json")
    assert code == 0 and "stuck" not in out and len(out.splitlines()) == 1, out


@pytest.mark.parametrize("damaged", [False, True])
def test_the_order_said_is_the_order_kept(server, waits, capsys, damaged):
    items = planted(server.root, 1, 9)
    if damaged:
        (items[0].folder / "state.json").write_text(dataclasses.replace(items[0].job, warnings=("database_integrity",)).to_json(), encoding="utf-8")
    waits(15 * MB, **allowed(items))
    _code, out = said(capsys)
    assert ("Those with a damaged database first, then the oldest, and only as many" in out) is damaged, out
    assert ("The oldest first, and only as many" in out) is not damaged, out


# =============================================================================
# (d) pending --allow-removing-backups
# =============================================================================


@pytest.mark.parametrize("via", ["cli", "admin"])
def test_the_permission_is_saved_and_the_restore_applied_at_once(server, waits, capsys, via):
    items = planted(server.root, 1, 9)
    waits(15 * MB, confirmed_via=via)
    checked_copy(server.root)
    server.serve()
    server.script = [lambda: None, server.attend, lambda: None, server.stop, server.state("applying", waiting=None), server.state("applied"), server.serve, server.state("committed")]
    code, out = said(capsys, OPTION)
    assert code == 0 and server.attended == "restarting" and "✅ Allowed: the next start may delete these 2 backups" in out, out
    assert "The restore was applied" in out and "No room" not in out, "what the start before had found is no outcome"
    assert_listed(out, items)
    assert json.loads(paths.restore_state_path(server.root).read_text(encoding="utf-8"))["allow_removing_backups"] == ids(items)


def checked_copy(root: Path) -> None:
    stage = apply.read_restore(root).stage_id
    copy = paths.stage_data_dir(root, stage)
    (copy / "sqlite").mkdir(parents=True)
    (copy / paths.DATABASE_ENTRY).write_bytes(b"a database")
    paths.stage_dir(root, stage).mkdir(parents=True, exist_ok=True)


def test_a_start_that_leaves_it_waiting_again_is_the_outcome(server, waits, capsys):
    planted(server.root, 1)
    waits(5 * MB)
    checked_copy(server.root)
    server.serve()
    server.script = [server.attend, server.stop, server.state("pending", waiting="no_space"), server.serve]
    code, out = said(capsys, OPTION)
    assert code == 6 and "The next start may delete this backup, as allowed (no_space)" in out and server.now < 10, out


def test_a_restore_that_then_cancels_itself_is_exit_1(server, waits, capsys):
    planted(server.root, 1)
    waits(5 * MB)
    checked_copy(server.root)
    server.serve()
    server.script = [server.attend, server.stop, server.state("rolled_back", reason="allowed_backups_not_enough", waiting=None, missing_bytes=47 * MB)]
    code, out = said(capsys, OPTION)
    assert code == 1 and "The restore cancelled itself" in out and "(allowed_backups_not_enough)" in out and "47.0 MB" in out, out


def test_without_a_server_the_permission_waits_for_its_start(server, waits, capsys):
    items = planted(server.root, 1)
    waits(5 * MB)
    code, out = said(capsys, OPTION)
    assert code == 0 and "is not running: start it" in out and server.looks == 0, out
    state = apply.read_restore(server.root)
    assert (state.waiting, state.allow_removing_backups, left(items)) == ("no_space", ids(items), [True])
    first = paths.restore_state_path(server.root).read_bytes()
    code, out = said(capsys, OPTION)
    assert code == 0 and "Already allowed" in out and paths.restore_state_path(server.root).read_bytes() == first, "given once"


def test_on_a_blocked_instance_nothing_restarts(server, waits, monkeypatch, capsys):
    items = planted(server.root, 1)
    waits(5 * MB)
    monkeypatch.setenv("LIBREFOLIO_BLOCKED", "true")
    server.serve()
    code, out = said(capsys, OPTION)
    assert code == 0 and restore_cli.INSTANCE_BLOCKED_LINE in out and not restart_cli.request_left(server.root), out
    assert apply.read_restore(server.root).allow_removing_backups == ids(items)


@pytest.mark.parametrize(
    ("short", "fields", "code", "words"),
    [
        pytest.param(-MB, {}, 0, "Nothing to allow", id="room-now"),
        pytest.param(214 * MB, {}, 1, "(no_space)", id="not-enough"),
        pytest.param(5 * MB, {"confirmed_via": "panel"}, 1, "(backups_not_removable)", id="panel"),
        pytest.param(5 * MB, {"waiting": "other_data_directory"}, 1, "(other_data_directory)", id="other-directory"),
    ],
)
def test_nothing_is_saved_and_nobody_stopped(server, waits, capsys, short, fields, code, words):
    items = planted(server.root, 1)
    waits(short, **fields)
    server.serve()
    before = paths.restore_state_path(server.root).read_bytes()
    given, out = said(capsys, OPTION)
    assert given == code and words in out, out
    assert paths.restore_state_path(server.root).read_bytes() == before and left(items) == [True]
    assert not restart_cli.request_left(server.root) and server.looks == 0


@pytest.mark.parametrize("status", [None, "committed", "rolled_back"])
def test_with_nothing_waiting_there_is_nothing_to_allow(server, capsys, status):
    if status is not None:
        restore_cli.write_state(server.root, status)
    code, out = said(capsys, OPTION)
    assert code == 1 and "(restore_not_pending)" in out, out


@pytest.mark.parametrize("other", [("--json",), ("--cancel",), ("--recover", "cancel")], ids=" ".join)
@pytest.mark.parametrize("first", [True, False])
def test_the_option_goes_with_no_other(server, waits, capsys, other, first):
    planted(server.root, 1)
    waits(5 * MB)
    before = paths.restore_state_path(server.root).read_bytes()
    with pytest.raises(pytest.fail.Exception, match="argparse exit 2"):
        run("pending", *((OPTION, *other) if first else (*other, OPTION)))
    assert paths.restore_state_path(server.root).read_bytes() == before


# =============================================================================
# (e) For machines
# =============================================================================


def space(capsys) -> dict[str, Any] | None:
    code, out = said(capsys, "--json")
    [line] = out.splitlines()
    assert code == 0
    return json.loads(line)["space"]


def test_space_says_what_would_make_the_room(server, waits, capsys):
    items = planted(server.root, 1, 9)
    waits(15 * MB)
    assert space(capsys) == {"remedy": "allow_removing_backups", "missing_bytes": 15 * MB, "backups": 2}
    waits(5 * MB)
    assert space(capsys) == {"remedy": "allow_removing_backups", "missing_bytes": 5 * MB, "backups": 1}
    waits(21 * MB)
    assert space(capsys) == {"remedy": "free_space", "missing_bytes": 21 * MB, "backups": 0}
    waits(0)
    assert space(capsys) == {"remedy": "restart", "missing_bytes": 0, "backups": 0}
    waits(15 * MB, **allowed(items))
    assert space(capsys) == {"remedy": "restart", "missing_bytes": 0, "backups": 2}
    waits(21 * MB, **allowed(items))
    assert space(capsys) == {"remedy": "free_space", "missing_bytes": MB, "backups": 2}, "never a second permission"
    waits(5 * MB, confirmed_via="panel")
    assert space(capsys) == {"remedy": "free_space", "missing_bytes": 5 * MB, "backups": 0}, "never asked of the panel"
    print_success("space: every case")


def test_space_is_null_when_nothing_waits_for_room_or_nothing_was_measured(server, waits, capsys):
    planted(server.root, 1)
    for fields in ({"waiting": None}, {"waiting": "backup_running"}, {"needed_bytes": None}):
        waits(5 * MB, **fields)
        assert space(capsys) is None, fields
    restore_cli.write_state(server.root, "rolled_back", reason="allowed_backups_not_enough", missing_bytes=5)
    assert space(capsys) is None


def test_the_parser_keeps_the_new_option_whole():
    parser = argparse.ArgumentParser()
    from scripts import backup_cli  # noqa: PLC0415

    backup_cli.register_subparser(parser.add_subparsers())
    assert parser.parse_args(["backup", "restore", "x.zip", OPTION]).allow_removing_backups is True
    assert parser.parse_args(["backup", "pending"]).allow_removing_backups is False


def test_the_request_is_the_only_thing_the_command_leaves(server, waits, capsys):
    """Nobody answers: the permission stays, the request is withdrawn, exit 6."""
    planted(server.root, 1)
    waits(5 * MB)
    server.serve()
    code, out = said(capsys, OPTION)
    assert code == 6 and "did not answer" in out and not restart_request.request_waiting(server.root), out
