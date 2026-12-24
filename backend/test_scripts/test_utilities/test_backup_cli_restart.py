"""
``dev.py backup restore`` restarts LibreFolio at once, as the app does (developer decisions, 23/12/2026): the confirmed restore
is applied now, the command waits for its outcome (five minutes at most), and ``--yes`` restarts in a script too. Selector:
``utils backup-cli-restart``.

(a) A server that is not running: the command says so and the restore waits for the next start, exit 0, no request written.
(b) A server that runs: it is asked to restart (``restart_request``), and the exit code says how the restore ended: applied 0;
    rolled back, cancelled or dead half way 1; confirmed and not applied yet (left waiting by the start, nobody starts the
    server again, not settled in time) 6, its own code (developer decision, 24/12/2026).
(c) The server refuses: nothing restarts. It does not see the checked copy, or the restore was confirmed for another data
    directory: the restore is dropped with its copy, exit 1. Blocked: it waits for the unblock, exit 0.
(d) Nobody takes the request (a server of an earlier version): the command withdraws it and says to restart by hand, exit 6.
(e) Ctrl+C while it waits: nothing is undone, and it says where to look; a request nobody took yet is withdrawn.
(f) ``backup pending``, in every form but ``--allow-removing-backups`` (``test_backup_cli_room.py``), never asks for a restart, nor does a restore a blocked instance keeps waiting.
(g) The checked copy is never removed once the restore is confirmed, however the command ends; the private copy of a sealed
    backup's envelope is gone before the wait.

Pure: the server is a script of this test that plays its part between two looks of the command: the clock is the test's own, no
test waits. Data directories under ``tmp_path``; a real check on a real database at the head. POSIX only.
"""

from __future__ import annotations

import fcntl
import json
import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from backend.app.services.platform.instance_backup import apply, paths, restart, restart_request
from backend.test_scripts.test_utilities import test_backup_cli as cli
from backend.test_scripts.test_utilities import test_backup_cli_restore as restore_cli
from backend.test_scripts.test_utilities.test_cli_output import assert_shape, last_message
from backend.test_scripts.test_utils import print_success
from scripts import backup_cli, backup_restart

pytestmark = pytest.mark.skipif(os.name == "nt", reason="locks and file modes are POSIX only")

app_version = cli.app_version
head_database = cli.head_database
no_inherited_instance_key = restore_cli.no_inherited_instance_key
no_inherited_block = restore_cli.no_inherited_block
no_inherited_restore_limit = restore_cli.no_inherited_restore_limit
no_restart = restore_cli.no_restart
run = restore_cli.run


class Server:
    """A server as the command sees it: the lock on its data directory, its answers, the state its next start leaves.

    ``script``: what happens at each look of the command, one step a look, the last one repeated never."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.now = 0.0
        self.script: list[Callable[[], Any]] = []
        self.looks = 0
        self._lock: int | None = None

    def serve(self) -> None:
        self._lock = os.open(self.root, os.O_RDONLY)
        fcntl.flock(self._lock, fcntl.LOCK_SH)

    def stop(self) -> None:
        if self._lock is not None:
            os.close(self._lock)
            self._lock = None

    def attend(self) -> None:
        self.attended = restart_request.attend(self.root)

    def state(self, status: str, **fields: Any) -> Callable[[], None]:
        def write() -> None:
            path = paths.restore_state_path(self.root)
            record = {**json.loads(path.read_text(encoding="utf-8")), "status": status, **fields}
            if status in ("committed", "rolled_back"):
                record["finished_at"] = datetime.now(UTC).isoformat()
            path.write_text(json.dumps(record), encoding="utf-8")

        return write

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        self.looks += 1
        if self.script:
            self.script.pop(0)()


@pytest.fixture
def server(tmp_path, monkeypatch) -> Iterator[Server]:
    root = restore_cli.instance(tmp_path, monkeypatch)
    monkeypatch.setenv("LIBREFOLIO_WORK_DIR", str(tmp_path / "work-folder"))
    played = Server(root)
    monkeypatch.setattr(backup_restart, "sleep", played.sleep)
    monkeypatch.setattr(backup_restart, "monotonic", lambda: played.now)
    monkeypatch.setattr(restart, "request_restart", lambda: None)
    yield played
    played.stop()


@pytest.fixture
def archive(tmp_path, head_database) -> str:
    return str(cli.restorable(tmp_path, head_database))


def request_left(root: Path) -> bool:
    return os.path.lexists(paths.restart_request_file(root))


def status_of(root: Path) -> str | None:
    state = apply.read_restore(root)
    return state.status if state is not None else None


# =============================================================================
# (a) No server
# =============================================================================


def test_without_a_server_the_restore_waits_for_its_next_start(server, archive, capsys):
    assert run("restore", archive, "--yes") == 0
    out = capsys.readouterr().out
    assert "waits for the next start" in out and "not running" in out and "24 hours" in out, out
    assert not request_left(server.root) and server.looks == 0 and status_of(server.root) == "pending"


# =============================================================================
# (b) A server that restarts
# =============================================================================


def applied(server: Server) -> list[Callable[[], Any]]:
    return [server.attend, server.stop, server.state("applying"), server.state("applied"), server.serve, server.state("committed")]


@pytest.mark.parametrize("confirmation", ["--yes", "typed"])
def test_a_running_server_restarts_and_the_restore_is_applied(server, archive, monkeypatch, capsys, confirmation):
    server.serve()
    server.script = applied(server)
    if confirmation == "--yes":
        code = run("restore", archive, "--yes")
    else:
        with restore_cli.stdin_with(monkeypatch, "restore", terminal=True):
            code = run("restore", archive)
    out = capsys.readouterr().out
    assert code == 0 and server.attended == "restarting", out
    assert "✅ The restore was applied" in out and "every session ends" in out, out
    assert not os.path.lexists(paths.restart_answer_file(server.root)), "nothing of the request is left behind"
    assert "restart LibreFolio within" not in out and "waits for the next start" not in out, out
    print_success("restarted, applied, exit 0")


def test_a_restore_rolled_back_is_exit_1_with_the_reason(server, archive, capsys):
    server.serve()
    server.script = [server.attend, server.stop, server.state("applying"), server.state("rolled_back", reason="first_start_failed")]
    assert run("restore", archive, "--yes") == 1
    out = capsys.readouterr().out
    assert "rolled back" in out and "as it was before" in out and last_message(out)[0].endswith("(first_start_failed)"), out
    assert_shape(last_message(out))


@pytest.mark.parametrize("waiting", restore_cli.WAIT_REASONS)
def test_a_start_that_leaves_it_waiting_is_said_with_its_reason(server, archive, capsys, waiting):
    server.serve()
    server.script = [server.attend, server.stop, server.state("pending", waiting=waiting), server.serve]
    assert run("restore", archive, "--yes") == (0 if waiting == "instance_blocked" else 6)
    out = capsys.readouterr().out
    assert f"({waiting})" in out and "The restore was applied" not in out, out


def test_a_worker_started_again_before_the_restart_is_no_outcome(server, archive, capsys):
    """A worker that starts under its siblings leaves the restore waiting (``server_running``): the server then takes the
    request, restarts whole, and applies it."""
    server.serve()
    server.script = [server.state("pending", waiting="server_running"), server.attend, lambda: None, server.stop, server.state("applied", waiting=None), server.state("committed")]
    assert run("restore", archive, "--yes") == 0
    out = capsys.readouterr().out
    assert "The restore was applied" in out and "server_running" not in out, out


def test_a_server_nobody_starts_again_is_said(server, archive, capsys):
    server.serve()
    server.script = [server.attend, server.stop]
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert "nothing started it again" in out and "24 hours" in out, out
    assert_shape(last_message(out))
    assert server.now < backup_restart.OUTCOME_SECONDS and status_of(server.root) == "pending"


@pytest.mark.parametrize("phase", ["applying", "applied"])
def test_a_first_start_that_died_and_nobody_starts_again_is_exit_1(server, archive, capsys, phase):
    server.serve()
    server.script = [server.attend, server.stop, server.state(phase)]
    assert run("restore", archive, "--yes") == 1
    out = capsys.readouterr().out
    assert "puts the data" in out, out
    assert_shape(last_message(out))


def test_a_start_at_work_is_waited_for_and_never_taken_for_a_dead_one(server, archive, capsys):
    """The safety backup of a large instance takes minutes: the start holds the restore's lock, and the state says nothing."""
    held: list[int] = []

    def start_works() -> None:
        server.stop()
        held.append(os.open(paths.apply_lock_path(server.root), os.O_RDWR))
        fcntl.flock(held[0], fcntl.LOCK_EX)

    server.serve()
    server.script = [server.attend, start_works, *[lambda: None] * 200, lambda: os.close(held[0]), server.state("committed")]
    assert run("restore", archive, "--yes") == 0
    out = capsys.readouterr().out
    assert "The restore was applied" in out and "nothing started it again" not in out, out
    assert server.now > backup_restart.UNSERVED_SECONDS


def test_after_five_minutes_the_command_stops_waiting(server, archive, capsys):
    server.serve()
    server.script = [server.attend]
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert backup_restart.OUTCOME_SECONDS == 300 and 300 <= server.now < 302, server.now
    assert "Not applied yet" in out and out.rstrip().endswith("\n      ./dev.py backup pending") and "Still being applied" not in out, out
    assert_shape(last_message(out))


def test_after_five_minutes_of_work_it_is_still_being_applied(server, archive, capsys):
    server.serve()
    server.script = [server.attend, server.state("applying")]
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert "Still being applied" in out and "Not applied yet" not in out, out
    assert_shape(last_message(out))


@pytest.mark.parametrize("start_ends", [True, False])
def test_the_start_found_at_work_counts_in_the_five_minutes(server, archive, monkeypatch, capsys, start_ends):
    """Four minutes of a start already at work leave one for the rest; a start that never ends takes them all."""
    real = apply.serving_now
    monkeypatch.setattr(apply, "serving_now", lambda root: "starting" if server.now < 240 or not start_ends else real(root))
    server.serve()
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert server.now < 302 and not request_left(server.root), server.now
    assert ("did not answer" if start_ends else "Not applied yet") in out, out


def test_a_restore_cancelled_from_the_app_meanwhile_is_exit_1(server, archive, capsys):
    server.serve()
    server.script = [server.attend, lambda: apply.cancel_restore(data_dir=server.root, drop_copy=True)]
    assert run("restore", archive, "--yes") == 1
    assert "cancelled" in capsys.readouterr().out


def test_a_server_that_was_already_starting_applies_it_without_a_request(server, archive, monkeypatch, capsys):
    answers = iter(["starting", "starting"])
    real = apply.serving_now
    monkeypatch.setattr(apply, "serving_now", lambda root: next(answers, None) or real(root))
    server.script = [server.state("applied"), server.state("committed")]
    assert run("restore", archive, "--yes") == 0
    assert "The restore was applied" in capsys.readouterr().out and not request_left(server.root)


def test_a_start_that_looked_before_the_confirmation_is_followed_by_a_request(server, archive, monkeypatch, capsys):
    """The start held the restore's lock for its later step, having found no restore: nobody else would apply this one."""
    answers = iter(["starting", "starting"])
    real = apply.serving_now
    monkeypatch.setattr(apply, "serving_now", lambda root: next(answers, None) or real(root))
    server.serve()
    server.script = [lambda: None, server.attend, server.stop, server.state("applied"), server.state("committed")]
    assert run("restore", archive, "--yes") == 0
    assert server.attended == "restarting" and "The restore was applied" in capsys.readouterr().out


def test_a_start_that_came_before_the_request_was_taken_is_followed(server, archive, capsys):
    server.serve()
    server.script = [lambda: (server.state("applied")(), server.attend()), server.state("committed")]
    assert run("restore", archive, "--yes") == 0
    assert server.attended == "not_applicable" and "The restore was applied" in capsys.readouterr().out


def test_what_became_of_the_owners_account_is_said_once_the_start_recorded_it(server, archive, capsys):
    server.serve()
    server.script = [server.attend, server.state("committed", owner_user_id=1), server.state("committed", owner_user_id=1, owner_outcome="sent")]
    assert run("restore", archive, "--yes") == 0
    out = capsys.readouterr().out
    assert "a link to choose its password went to the owner's address" in out and "at the next start" not in out, out


# =============================================================================
# (c) Refused
# =============================================================================


def test_a_copy_the_server_does_not_see_is_exit_1_and_the_restore_dropped(server, archive, monkeypatch, capsys):
    server.serve()

    def from_another_container() -> None:
        with monkeypatch.context() as other:
            other.setattr(apply, "_copy_usable", lambda *_: False)
            server.attend()

    server.script = [from_another_container]
    assert run("restore", archive, "--yes") == 1
    out = capsys.readouterr().out
    assert "where the server runs" in out and "Nothing restarted" in out and "The restore was dropped" in out, out
    assert last_message(out)[0].endswith("(copy_missing)"), out
    assert_shape(last_message(out))
    assert status_of(server.root) is None and cli.stages_left(server.root) == [], "another restore can be confirmed"


def test_a_server_that_sees_another_data_directory_is_exit_1(server, archive, monkeypatch, capsys):
    server.serve()
    server.script = [lambda: (server.state("pending", data_dir="/elsewhere")(), server.attend())]
    assert run("restore", archive, "--yes") == 1
    out = capsys.readouterr().out
    assert "Nothing restarted" in out and last_message(out)[0].endswith("(other_data_directory)"), out
    assert_shape(last_message(out))


def test_a_server_that_is_blocked_keeps_it_waiting(server, archive, monkeypatch, capsys):
    server.serve()

    def blocked() -> None:
        with monkeypatch.context() as other:
            other.setenv("LIBREFOLIO_BLOCKED", "true")
            server.attend()

    server.script = [blocked]
    assert run("restore", archive, "--yes") == 0
    assert restore_cli.INSTANCE_BLOCKED_LINE in capsys.readouterr().out and status_of(server.root) == "pending"


# =============================================================================
# (d) Nobody answers
# =============================================================================


def test_a_server_that_never_answers_is_left_running_and_the_request_withdrawn(server, archive, capsys):
    server.serve()
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert "did not answer" in out and "within 24 hours" in out, out
    assert_shape(last_message(out))
    assert not request_left(server.root) and 10 <= server.now < 12 and status_of(server.root) == "pending"


def test_a_request_taken_at_the_last_moment_is_followed(server, archive, monkeypatch, capsys):
    """The server takes it between the command's last look and its withdrawal: it is restarting."""
    server.serve()
    withdraw = restart_request.withdraw

    def taken_first(root: Path) -> bool:
        server.attend()
        server.script = [server.stop, server.state("committed")]
        return withdraw(root)

    monkeypatch.setattr(restart_request, "withdraw", taken_first)
    assert run("restore", archive, "--yes") == 0
    assert "The restore was applied" in capsys.readouterr().out


def test_a_request_taken_and_never_answered_is_not_taken_for_a_restart(server, archive, capsys):
    """Out of its minute (two clocks, a machine that slept) or an answer that could not be written: the server drops the request
    and restarts nothing."""
    server.serve()
    server.script = [lambda: paths.restart_request_file(server.root).unlink()]
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert "did not answer" in out and "within 24 hours" in out and "Still being applied" not in out, out
    assert server.now < 30


def test_a_request_that_cannot_be_written_says_to_restart_by_hand(server, archive, monkeypatch, capsys):
    server.serve()

    def refused(*_: Any, **__: Any) -> None:
        raise OSError(13, "Permission denied")

    monkeypatch.setattr(restart_request, "ask", refused)
    assert run("restore", archive, "--yes") == 6
    out = capsys.readouterr().out
    assert "Permission denied" in out and "within 24 hours" in out, out
    assert_shape(last_message(out))


# =============================================================================
# (e) Ctrl+C, (g) the copies
# =============================================================================


def test_ctrl_c_while_it_waits_undoes_nothing(server, archive, capsys):
    def interrupt() -> None:
        raise KeyboardInterrupt

    server.serve()
    server.script = [server.attend, interrupt]
    assert run("restore", archive, "--yes") == 130
    out = capsys.readouterr().out
    assert "goes on" in out and "backup pending" in out, out
    assert_shape(last_message(out))
    assert status_of(server.root) == "pending" and len(cli.stages_left(server.root)) == 1


def test_ctrl_c_before_the_server_took_the_request_withdraws_it(server, archive, capsys):
    def interrupt() -> None:
        raise KeyboardInterrupt

    server.serve()
    server.script = [interrupt]
    assert run("restore", archive, "--yes") == 130
    out = capsys.readouterr().out
    assert "Nothing restarts" in out and "within 24 hours" in out and "--cancel" in out, out
    assert_shape(last_message(out))
    assert not request_left(server.root) and status_of(server.root) == "pending"


def test_the_private_copy_of_a_sealed_backup_is_gone_before_the_wait(server, monkeypatch):
    """It would take room on a disk that needs it for the safety backup."""
    order: list[str] = []
    monkeypatch.setattr(backup_cli, "_sealed_first", lambda args, command: order.append("opened") or command_then_cleaned(args, command, order))
    monkeypatch.setattr(backup_cli, "_check_and_confirm", lambda args, confirmed: confirmed.append((server.root, "0" * 32)) or 0)
    monkeypatch.setattr(backup_restart, "restart_and_follow", lambda *_: order.append("waited") or 0)
    assert run("restore", "sealed.tar", "--yes") == 0
    assert order == ["opened", "cleaned", "waited"]


def command_then_cleaned(args: Any, command: Callable[[Any], int], order: list[str]) -> int:
    code = command(args)
    order.append("cleaned")
    return code


# =============================================================================
# (f) Never a request
# =============================================================================


@pytest.mark.parametrize("form", [(), ("--json",), ("--cancel",), ("--recover", "previous"), ("--recover", "cancel"), ("--recover", "owner"), ("--recover", "cancel", "--json")], ids=" ".join)
@pytest.mark.parametrize("via", ["cli", "panel"])
def test_pending_in_every_form_never_asks_for_a_restart(server, monkeypatch, form, via):
    restore_cli.write_state(server.root, "pending", confirmed_via=via, confirmed_at=datetime.now(UTC))
    server.serve()
    asked: list[Any] = []
    monkeypatch.setattr(restart_request, "ask", lambda *args, **_: asked.append(args))
    run("pending", *form)
    assert asked == [] and not request_left(server.root) and server.looks == 0


def test_a_blocked_instance_is_never_asked(server, archive, monkeypatch, capsys):
    monkeypatch.setenv("LIBREFOLIO_BLOCKED", "true")
    server.serve()
    assert run("restore", archive, "--yes") == 0
    assert not request_left(server.root) and server.looks == 0
    assert capsys.readouterr().out.rstrip().endswith("(instance_blocked)")


@pytest.mark.parametrize("case", ["server-stopped", "blocked-under-a-running-server"])
def test_a_restore_that_waits_can_be_read_and_cancelled_by_a_machine(server, archive, monkeypatch, capsys, case):
    """Whoever automates a restore confirms it this way without a restart: ``pending``, whose one choice is ``cancel``."""
    if case == "blocked-under-a-running-server":
        monkeypatch.setenv("LIBREFOLIO_BLOCKED", "true")
        server.serve()
    assert run("restore", archive, "--yes") == 0
    assert not request_left(server.root) and server.looks == 0
    capsys.readouterr()
    assert run("pending", "--json") == 0
    [line] = capsys.readouterr().out.splitlines()
    shown = json.loads(line)
    assert (shown["state"], shown["choices"]) == ("pending", ["cancel"]), shown
    assert run("pending", "--recover", "cancel", "--json") == 0
    [line] = capsys.readouterr().out.splitlines()
    assert json.loads(line)["state"] == "none" and status_of(server.root) is None, line
    assert cli.stages_left(server.root) == [] and not request_left(server.root)


def test_a_dry_run_never_asks(server, archive):
    server.serve()
    assert run("restore", archive, "--dry-run") == 0 and not request_left(server.root) and server.looks == 0
