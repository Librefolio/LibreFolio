"""
The restart a restore confirmed on the command line asks of the running server: ``instance_backup/restart_request.py``, a
request file in ``.restore/`` the server looks for, and its answer. Selector: ``services backup-restart-request``.

(a) The server takes a request and answers ``restarting``, then asks its own restart (``restart.request_restart``), once,
    whatever the number of its processes; request and answer are private files (0600).
(b) It refuses, restarting nothing: a restore confirmed by the hosting panel or from the app (``not_applicable``: the panel's
    confirmation never restarts anything), another restore, none, one a start already left waiting; the checked copy it does
    not see (``copy_missing``: the command ran in another container); another data directory; a blocked instance.
(c) What is no request: one older than a minute, from the future, not one of ours, a link: removed, nothing answered.
(d) The command's side: ``ask``, ``answer_to``, and ``withdraw``, which says whether the server had not taken it.
(e) ``apply.serving_now``: ``served``, ``free`` or ``starting``, asked under the lock of the restore, so that it never makes a
    start leave its restore waiting (``server_running``).
(f) The lifespan's steps: after the idle monitor, never skipped; a watcher that takes a request and stops when asked; and the
    idle monitor finds the machine busy while a request waits.

Pure: data directories under ``tmp_path``, the restore's state written as ``apply.RestoreState`` writes it, no signal sent.
POSIX only (locks, modes).
"""

from __future__ import annotations

import asyncio
import fcntl
import json
import os
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from backend.app.services.platform import app_lifespan
from backend.app.services.platform.instance_backup import apply, paths, restart, restart_request
from backend.app.services.platform.sleep_wake import idle_monitor
from backend.app.services.platform.sleep_wake.activity import Activity
from backend.test_scripts.test_utils import print_success

pytestmark = pytest.mark.skipif(os.name == "nt", reason="locks and file modes are POSIX only")

STAGE = "0123456789abcdef0123456789abcdef"
NOW = datetime(2026, 12, 23, 22, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def not_blocked(monkeypatch) -> None:
    monkeypatch.delenv("LIBREFOLIO_BLOCKED", raising=False)


@pytest.fixture
def restarts(monkeypatch) -> list[str]:
    """Each restart the server asked of itself: recorded, never sent."""
    asked: list[str] = []
    monkeypatch.setattr(restart, "request_restart", lambda: asked.append("restart"))
    return asked


@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    """A data directory with a restore confirmed on the command line, its checked copy in the work folder."""
    monkeypatch.setenv("LIBREFOLIO_WORK_DIR", str(tmp_path / "work"))
    data = (tmp_path / "data").resolve()
    data.mkdir()
    copy = paths.stage_data_dir(data, STAGE)
    (copy / "sqlite").mkdir(parents=True)
    (copy / paths.DATABASE_ENTRY).write_bytes(b"a database")
    paths.stage_dir(data, STAGE).mkdir(parents=True, exist_ok=True)
    confirmed(data)
    return data


def confirmed(data: Path, via: str = "cli", **fields: Any) -> None:
    state = apply.RestoreState(
        **{
            "status": "pending",
            "stage_id": STAGE,
            "data_dir": str(data.resolve()),
            "confirmed_at": NOW,
            "confirmed_by": "cli",
            "confirmed_via": via,
            "backup_created_at": NOW - timedelta(days=1),
            "backup_app_version": "v1.4.0",
            "action": "same",
            **fields,
        }
    )
    path = paths.restore_state_path(data)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    path.write_text(state.model_dump_json(), encoding="utf-8")


def attend(data: Path, later: float = 1.0) -> str | None:
    return restart_request.attend(data, now=NOW + timedelta(seconds=later))


# =============================================================================
# (a) Taken
# =============================================================================


def test_a_request_for_the_restore_waiting_restarts_the_server_once(root, restarts):
    request = restart_request.ask(root, STAGE, now=NOW)
    path = paths.restart_request_file(root)
    assert stat.S_IMODE(path.lstat().st_mode) == 0o600
    assert attend(root) == "restarting"
    assert not path.exists() and restarts == ["restart"]
    answer = restart_request.answer_to(root, request)
    assert answer is not None and answer.answer == "restarting"
    assert stat.S_IMODE(paths.restart_answer_file(root).lstat().st_mode) == 0o600
    assert attend(root) is None and restarts == ["restart"], "another process of the server finds nothing to take"
    print_success("taken once, answered, restarted")


@pytest.mark.parametrize(("launcher", "in_place"), [(True, True), (False, False)])
def test_the_answer_says_whether_the_server_starts_again_by_itself(root, restarts, monkeypatch, launcher, in_place):
    monkeypatch.setattr(restart, "launcher_pid", lambda: restart.server_pid() if launcher else None)
    request = restart_request.ask(root, STAGE, now=NOW)
    attend(root)
    assert restart_request.answer_to(root, request).in_place is in_place


def test_of_two_processes_that_read_the_same_request_one_takes_it(root, restarts, monkeypatch):
    """The other process removes the request between this one's read and its own removal."""
    restart_request.ask(root, STAGE, now=NOW)
    read = restart_request.read_regular_file

    def read_then_taken(path, **options):
        raw = read(path, **options)
        path.unlink()
        return raw

    monkeypatch.setattr(restart_request, "read_regular_file", read_then_taken)
    assert attend(root) is None and restarts == []


def test_an_answer_that_cannot_be_written_restarts_nothing(root, restarts, monkeypatch):
    restart_request.ask(root, STAGE, now=NOW)
    monkeypatch.setattr(restart_request, "write_private_atomic", lambda *_: (_ for _ in ()).throw(OSError(28, "No space left on device")))
    assert attend(root) is None and restarts == []


# =============================================================================
# (b) Refused
# =============================================================================


@pytest.mark.parametrize("via", ["panel", "admin"])
def test_a_restore_confirmed_by_the_panel_or_the_app_is_never_restarted_by_a_request(root, restarts, via):
    confirmed(root, via)
    request = restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "not_applicable" and restarts == []
    assert restart_request.answer_to(root, request).answer == "not_applicable"


@pytest.mark.parametrize(
    "fields",
    [
        pytest.param({"stage_id": "f" * 32}, id="another-restore"),
        pytest.param({"status": "applied"}, id="being-applied"),
        pytest.param({"status": "committed"}, id="settled"),
        pytest.param({"waiting": "no_space"}, id="left-waiting-by-a-start"),
        pytest.param({"confirmed_at": NOW - timedelta(days=2)}, id="expired"),
    ],
)
def test_a_request_for_no_restore_to_apply_restarts_nothing(root, restarts, fields):
    confirmed(root, **fields)
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "not_applicable" and restarts == []


YES = {"allow_removing_backups": ["a" * 32], "allowed_at": NOW}


@pytest.mark.parametrize("waiting", [None, "no_space", "backup_running", "server_running"])
@pytest.mark.parametrize("via", ["cli", "admin"])
def test_once_its_backups_may_go_a_restore_left_waiting_is_restarted(root, restarts, via, waiting):
    """``backup pending --allow-removing-backups`` restarts at once, a restore the app confirmed too."""
    confirmed(root, via, waiting=waiting, **YES)
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "restarting" and restarts == ["restart"]


@pytest.mark.parametrize(("via", "waiting"), [("panel", None), ("panel", "no_space"), ("cli", "other_data_directory"), ("admin", "instance_blocked")])
def test_not_even_then_one_of_the_panel_or_one_a_restart_does_not_help(root, restarts, via, waiting):
    confirmed(root, via, waiting=waiting, **YES)
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "not_applicable" and restarts == []


def test_a_worker_started_again_meanwhile_does_not_cancel_the_request(root, restarts):
    """A worker uvicorn starts again under its running siblings leaves the restore waiting (``server_running``): it asks for a
    restart of the whole server, which is what this request is."""
    confirmed(root, waiting="server_running")
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "restarting" and restarts == ["restart"]


def test_no_restore_or_an_unreadable_one_restarts_nothing(root, restarts):
    state = paths.restore_state_path(root)
    for content in (None, "not a state"):
        state.unlink(missing_ok=True)
        if content is not None:
            state.write_text(content, encoding="utf-8")
        restart_request.ask(root, STAGE, now=NOW)
        assert attend(root) == "not_applicable" and restarts == [], content


def test_a_copy_the_server_does_not_see_is_said_and_nothing_restarts(root, restarts):
    (paths.stage_data_dir(root, STAGE) / paths.DATABASE_ENTRY).unlink()
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "copy_missing" and restarts == []


def test_another_data_directory_is_said_and_nothing_restarts(root, restarts):
    confirmed(root, data_dir="/somewhere/else")
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "other_data_directory" and restarts == []


@pytest.mark.parametrize("value", ["true", "maybe"])
def test_a_blocked_instance_is_not_restarted(root, restarts, monkeypatch, value):
    monkeypatch.setenv("LIBREFOLIO_BLOCKED", value)
    restart_request.ask(root, STAGE, now=NOW)
    assert attend(root) == "instance_blocked" and restarts == []


# =============================================================================
# (c) No request
# =============================================================================


@pytest.mark.parametrize("later", [61.0, 86_400.0, -61.0])
def test_a_request_out_of_its_minute_is_removed_and_never_obeyed(root, restarts, later):
    request = restart_request.ask(root, STAGE, now=NOW)
    assert attend(root, later) is None and restarts == []
    assert not paths.restart_request_file(root).exists() and restart_request.answer_to(root, request) is None


def test_a_machine_that_slept_hours_with_a_request_restarts_nothing_and_keeps_the_restore(root, restarts, monkeypatch):
    """The age is read on the wall clock, which jumps ahead at the wake; a monotonic one may stand still while it sleeps. The
    restore waits for a start as before, for its 24 hours."""
    before = paths.restore_state_path(root).read_bytes()
    restart_request.ask(root, STAGE, now=NOW)

    class Awake(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW + timedelta(hours=5)

    monkeypatch.setattr(restart_request, "datetime", Awake)
    assert restart_request.attend(root) is None and restarts == []
    assert not paths.restart_request_file(root).exists()
    assert paths.restore_state_path(root).read_bytes() == before
    assert apply.restart_refusal(root, STAGE, now=NOW + timedelta(hours=5)) is None, "a new request would still be taken"


@pytest.mark.parametrize("content", ["", "{}", "[]", "x" * 10_000, json.dumps({"format": 1, "id": "../x", "stage_id": STAGE, "asked_at": NOW.isoformat()})])
def test_what_is_not_a_request_is_removed(root, restarts, content):
    path = paths.restart_request_file(root)
    path.write_text(content, encoding="utf-8")
    assert attend(root) is None and restarts == [] and not path.exists()


def test_a_link_is_never_followed(root, restarts, tmp_path):
    restart_request.ask(root, STAGE, now=NOW)
    path = paths.restart_request_file(root)
    target = tmp_path / "elsewhere.json"
    path.rename(target)
    path.symlink_to(target)
    assert attend(root) is None and restarts == []
    assert target.exists() and not os.path.lexists(path)


def test_without_a_request_or_a_restore_folder_nothing_is_created(tmp_path, restarts):
    data = tmp_path / "empty"
    data.mkdir()
    assert attend(data) is None and list(data.iterdir()) == []


# =============================================================================
# (d) The command's side
# =============================================================================


def test_withdraw_says_whether_the_server_had_not_taken_it(root, restarts):
    restart_request.ask(root, STAGE, now=NOW)
    assert restart_request.withdraw(root) is True and not paths.restart_request_file(root).exists()
    restart_request.ask(root, STAGE, now=NOW)
    attend(root)
    assert restart_request.withdraw(root) is False


def test_the_answer_to_another_request_is_none_of_mine(root, restarts):
    first = restart_request.ask(root, STAGE, now=NOW)
    attend(root)
    second = restart_request.ask(root, STAGE, now=NOW)
    assert first.id != second.id and restart_request.answer_to(root, second) is None


# =============================================================================
# (e) Whether a server serves
# =============================================================================


def held(path: Path, kind: int) -> int:
    fd = os.open(path, os.O_RDONLY)
    fcntl.flock(fd, kind)
    return fd


def test_serving_now_tells_a_server_that_serves_from_none_and_from_one_that_starts(root):
    assert apply.serving_now(root) == "free"
    server = held(root, fcntl.LOCK_SH)
    try:
        assert apply.serving_now(root) == "served"
    finally:
        os.close(server)
    start = held(paths.apply_lock_path(root), fcntl.LOCK_EX)
    try:
        assert apply.serving_now(root) == "starting", "a start holds the restore's lock: it is not waited for"
    finally:
        os.close(start)
    assert apply.serving_now(root) == "free", "the question leaves no lock behind"


def test_serving_now_asks_only_under_the_lock_a_start_takes_before_its_own_question(root, monkeypatch):
    """A start asks the same lock while it holds the restore's: were this one held outside it, that start would find «a server
    serves» and leave its restore waiting."""
    seen: list[bool] = []
    flock = fcntl.flock

    def watched(fd: int, kind: int) -> None:
        if os.fstat(fd).st_ino == root.stat().st_ino and kind & fcntl.LOCK_EX:
            probe = os.open(paths.apply_lock_path(root), os.O_RDWR)
            try:
                flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
                seen.append(False)
            except BlockingIOError:
                seen.append(True)
            finally:
                os.close(probe)
        flock(fd, kind)

    monkeypatch.setattr(apply.fcntl, "flock", watched)
    assert apply.serving_now(root) == "free"
    assert seen == [True]


def test_serving_now_is_unknown_where_locks_do_not_work(root, monkeypatch):
    monkeypatch.setattr(apply, "fcntl", None)
    assert apply.serving_now(root) == "unknown"


# =============================================================================
# (f) The lifespan and the idle monitor
# =============================================================================


def test_the_steps_run_after_the_idle_monitor_and_are_never_skipped():
    startup = [step.name for step in app_lifespan.STARTUP_STEPS]
    shutdown = [step.name for step in app_lifespan.SHUTDOWN_STEPS]
    assert startup.index("restart-requests") > startup.index("idle-monitor") and "restart-requests" in shutdown
    [step] = [step for step in app_lifespan.STARTUP_STEPS if step.name == "restart-requests"]
    assert step.skip_when is None


@pytest.mark.asyncio
async def test_the_watcher_takes_a_request_and_stops_when_asked(root, restarts, monkeypatch):
    confirmed(root, confirmed_at=datetime.now(UTC))
    monkeypatch.setattr(restart_request, "CHECK_SECONDS", 0.01)
    assert restart_request.start_watching(root) is None, "a startup step never hands back a task that does not end"
    try:
        request = restart_request.ask(root, STAGE)
        async with asyncio.timeout(20):
            while not restarts:
                await asyncio.sleep(0.01)
        assert restarts == ["restart"] and restart_request.answer_to(root, request).answer == "restarting"
    finally:
        task = restart_request.stop_watching()
    async with asyncio.timeout(20):
        await task
    assert restart_request.stop_watching() is None


@pytest.mark.asyncio
async def test_a_failing_look_does_not_end_the_watcher(root, monkeypatch):
    looks: list[Path] = []

    def look(data_dir: Path) -> None:
        looks.append(data_dir)
        raise RuntimeError("simulated")

    monkeypatch.setattr(restart_request, "CHECK_SECONDS", 0.01)
    monkeypatch.setattr(restart_request, "attend", look)
    restart_request.start_watching(root)
    async with asyncio.timeout(20):
        while len(looks) < 3:
            await asyncio.sleep(0.01)
        await restart_request.stop_watching()


class NoSuspension:
    def __init__(self) -> None:
        self.asked = 0

    async def suspend(self) -> None:
        self.asked += 1


@pytest.mark.asyncio
async def test_the_machine_is_not_suspended_while_a_request_waits(root):
    activity = Activity(clock=lambda: 1_000_000.0)
    activity.started_at = 0.0
    activity.register_busy_check("restore-restart", lambda: restart_request.request_waiting(root))
    suspender = NoSuspension()
    monitor = idle_monitor.IdleMonitor(activity=activity, suspender=suspender, minutes=5)
    restart_request.ask(root, STAGE, now=NOW)
    assert await monitor.check() == "busy" and suspender.asked == 0
    restart_request.withdraw(root)
    assert await monitor.check() == "suspended"


@pytest.mark.asyncio
async def test_the_idle_monitor_the_app_starts_asks_whether_a_request_waits(root, monkeypatch):
    activity = Activity()
    monkeypatch.setattr(idle_monitor, "_running", None)
    monkeypatch.setattr(idle_monitor, "_mode", lambda: "fly")
    monkeypatch.setattr(idle_monitor, "current_activity", lambda: activity)
    monkeypatch.setattr(idle_monitor, "FlySuspender", NoSuspension)
    monkeypatch.setattr(idle_monitor, "get_data_dir", lambda: root)
    idle_monitor.start_idle_monitor()
    try:
        assert "restore-restart" not in activity.busy_reasons()
        restart_request.ask(root, STAGE)
        assert "restore-restart" in activity.busy_reasons()
    finally:
        await idle_monitor.stop_idle_monitor()
