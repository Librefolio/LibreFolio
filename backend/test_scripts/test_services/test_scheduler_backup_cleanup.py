"""The hourly clean-up of the kept backups in the scheduler's run (workstream B, lot FB-24, contract
``B6r-fb24-backend-interface`` §6, decision D3).

``run_due_jobs(reason)`` calls ``retention.apply_cleanup``, once an hour at most (the wall clock: hours asleep count), on a
worker thread (``asyncio.to_thread``), inside the busy span of the run. It is no job: ``JOB_NAMES`` holds the
scheduler's jobs only — ``("current_price", "history_sync", "profile_read")`` since lot B6 of project 68, the weekly read
of the enrichers being the third —, none of them the clean-up, and the ``RunReport`` (and what ``wake-sync`` answers from
it) has one outcome per job and none for the clean-up. Any error of the clean-up is logged and swallowed. The first run of a process applies it at once.

Lot 90 B2: every run, never gated by the hour, also removes the backup jobs of ``backups/.jobs/`` past ``JOB_RETENTION``
(``jobs.remove_expired_jobs``, on a worker thread, inside the busy span; an error logged and swallowed), so a hosting
panel's job nobody deleted is gone at the first run after its hour. The last test runs the real removal on a data
directory of its own (``tmp_path``).

Pure, on the fakes of ``test_scheduler_catchup.py`` (its ``World``, ``MonotonicClock`` and ``Activity``, imported): every
collaborator of ``run_due_jobs`` is replaced; ``scheduler.time_module`` is a fake pair of clocks, the wall and the monotonic
one, that move only when the test moves them; ``apply_cleanup`` is a recorder put in place of the product's, on ``retention`` and on the scheduler's own
namespace. The gate that lets one run in an hour is state of the process, which the contract does not name: each test starts
its clock a thousand hours after the one before, so that its first run is always one the gate lets through. No database,
no server, no network.
"""

from __future__ import annotations

import dataclasses
import itertools
import threading
import time as time_module
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from backend.app.services.platform.instance_backup import jobs as backup_jobs
from backend.app.services.platform.instance_backup import paths as backup_paths
from backend.app.services.platform.scheduler import scheduler
from backend.test_scripts.test_services import test_backup_retention as retention_cases
from backend.test_scripts.test_services import test_scheduler_catchup as catchup
from backend.test_scripts.test_services.test_scheduler_catchup import REASONS, MonotonicClock, RecordingActivity
from backend.test_scripts.test_utils import print_success

# The fixtures of ``test_scheduler_catchup.py``: the process's ``Activity`` replaced by one on a fake clock (autouse) and the
# collaborators of ``run_due_jobs`` faked.
activity = catchup.activity
world = catchup.world

HOUR = 3600.0
#: Each test's clock starts this many seconds after the last one's.
STEP = 1000 * HOUR
_TESTS = itertools.count(1)


class CleanupSpy:
    """``apply_cleanup`` in place of the product's: each call with the thread it ran in and whether ``scheduler`` was listed
    busy; it raises ``error`` when one is given."""

    def __init__(self, activity: RecordingActivity, error: BaseException | None = None) -> None:
        self.activity = activity
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> tuple[str, ...]:
        self.calls.append({"thread": threading.get_ident(), "busy": "scheduler" in self.activity.busy_reasons(), "args": args, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return ()


class Clocks(MonotonicClock):
    """``now`` moves both clocks, as time awake does; ``asleep`` moves the wall clock alone, as a sleep of the computer (or
    a clock set back, when negative) does."""

    def __init__(self, start: float) -> None:
        super().__init__(start)
        self.asleep = 0.0

    def time(self) -> float:
        return self.now + self.asleep


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clocks:
    """``scheduler.time_module`` with the two fake clocks, started well after any reading an earlier test left."""
    fake = Clocks(time_module.monotonic() + STEP * next(_TESTS))
    monkeypatch.setattr(scheduler, "time_module", fake)
    return fake


def spy_on_cleanup(monkeypatch: pytest.MonkeyPatch, activity: RecordingActivity, error: BaseException | None = None) -> CleanupSpy:
    module = retention_cases.retention_module()
    retention_cases.new_attr(module, "apply_cleanup")
    spy = CleanupSpy(activity, error)
    monkeypatch.setattr(module, "apply_cleanup", spy)
    monkeypatch.setattr(scheduler, "apply_cleanup", spy, raising=False)
    return spy


@pytest.mark.asyncio
async def test_a_run_applies_the_cleanup_in_a_worker_thread_inside_its_busy_span(world, activity, clock, monkeypatch):
    """The first run of the process: once, off the event loop, while ``scheduler`` is listed busy."""
    spy = spy_on_cleanup(monkeypatch, activity)
    await scheduler.run_due_jobs("tick")
    assert len(spy.calls) == 1, f"one clean-up for the first run: {spy.calls}"
    assert spy.calls[0]["busy"] is True, "inside the busy span of the run"
    assert spy.calls[0]["thread"] != threading.get_ident(), "on a worker thread, not on the event loop"


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", REASONS)
async def test_the_first_run_applies_it_whatever_its_reason(world, activity, clock, monkeypatch, reason):
    spy = spy_on_cleanup(monkeypatch, activity)
    await scheduler.run_due_jobs(reason)
    assert len(spy.calls) == 1, f"a {reason} run applies the clean-up: {spy.calls}"


@pytest.mark.asyncio
async def test_it_runs_at_most_once_an_hour(world, activity, clock, monkeypatch):
    """Runs at 0, 30 min and 59 min: one clean-up; past the hour: a second; and not again within the next hour."""
    spy = spy_on_cleanup(monkeypatch, activity)
    await scheduler.run_due_jobs("tick")
    for minutes in (30, 59):
        clock.now += (minutes * 60.0) - (clock.now - clock.readings[0])
        await scheduler.run_due_jobs("tick")
    assert len(spy.calls) == 1, f"within the hour, the clean-up does not run again: {len(spy.calls)}"
    clock.now = clock.readings[0] + HOUR + 1
    await scheduler.run_due_jobs("tick")
    assert len(spy.calls) == 2, f"an hour and a second after the first: a second clean-up: {len(spy.calls)}"
    clock.now += 30 * 60.0
    await scheduler.run_due_jobs("tick")
    assert len(spy.calls) == 2, "and the hour is counted from the second one"


@pytest.mark.asyncio
async def test_the_hours_asleep_count(world, activity, clock, monkeypatch):
    """An instance awake for a minute a day cleans up every day, not after sixty days; half an hour asleep is not an hour."""
    spy = spy_on_cleanup(monkeypatch, activity)
    await scheduler.run_due_jobs("wake")
    clock.now += 60.0
    clock.asleep += HOUR / 2
    await scheduler.run_due_jobs("wake")
    assert len(spy.calls) == 1, f"half an hour later: not again: {len(spy.calls)}"
    clock.asleep += 8 * HOUR
    await scheduler.run_due_jobs("wake")
    assert len(spy.calls) == 2, f"after a night asleep: a second clean-up: {len(spy.calls)}"


@pytest.mark.asyncio
async def test_a_clock_set_back_does_not_hold_the_cleanup(world, activity, clock, monkeypatch):
    """With the clock a day behind the last clean-up, waiting for an hour past it would take a day: it runs, and counts anew."""
    spy = spy_on_cleanup(monkeypatch, activity)
    await scheduler.run_due_jobs("tick")
    clock.asleep -= 24 * HOUR
    await scheduler.run_due_jobs("tick")
    await scheduler.run_due_jobs("tick")
    assert len(spy.calls) == 2, f"once at the new time, then the hour holds: {len(spy.calls)}"


@pytest.mark.asyncio
async def test_an_error_of_the_cleanup_is_logged_and_does_not_touch_the_run(world, activity, clock, monkeypatch):
    """The report is the run's own: both jobs, ``ok``; the error is a line of the log, not an outcome."""
    spy = spy_on_cleanup(monkeypatch, activity, error=RuntimeError("the clean-up broke"))
    with capture_logs() as events:
        report = await scheduler.run_due_jobs("tick")
    assert spy.calls, "barrier: the clean-up ran"
    assert (report.status, [outcome.name for outcome in report.jobs]) == ("ok", ["current_price", "history_sync", "profile_read"]), f"the run is not changed by a clean-up that fails: {report}"
    assert {str(event.get("log_level")) for event in events} & {"warning", "error", "critical"}, f"the error is logged: {[(event.get('log_level'), event.get('event')) for event in events]}"
    assert "scheduler" not in activity.busy_reasons(), "and the busy span is closed"


@pytest.mark.asyncio
async def test_the_cleanup_is_no_job_and_the_report_has_the_same_shape(world, activity, clock, monkeypatch):
    """The clean-up ran, yet ``JOB_NAMES`` is the scheduler's three jobs (lot B6 added ``profile_read``) and no job is
    the clean-up; the ``RunReport`` keeps its fields and has one outcome per job, in ``JOB_NAMES`` order, none for it."""
    spy = spy_on_cleanup(monkeypatch, activity)
    report = await scheduler.run_due_jobs("tick")
    assert spy.calls, "barrier: the clean-up ran"
    assert scheduler.JOB_NAMES == ("current_price", "history_sync", "profile_read"), f"JOB_NAMES are the scheduler's jobs only: {scheduler.JOB_NAMES}"
    assert not any("clean" in name or "backup" in name for name in scheduler.JOB_NAMES), f"no job is the clean-up: {scheduler.JOB_NAMES}"
    assert [field.name for field in dataclasses.fields(scheduler.RunReport)] == ["reason", "status", "started_at", "finished_at", "jobs"], "the RunReport has its fields"
    assert tuple(outcome.name for outcome in report.jobs) == scheduler.JOB_NAMES, f"and one outcome per job, none for the clean-up: {report.jobs}"


# =============================================================================
# Lot 90 B2: the expired backup jobs, at every run
# =============================================================================


class ExpirySpy:
    """``jobs.remove_expired_jobs`` in place of the product's, as the scheduler reaches it: each call with its thread,
    whether ``scheduler`` was listed busy and its arguments; it raises ``error`` when one is given."""

    def __init__(self, activity: RecordingActivity, error: BaseException | None = None) -> None:
        self.activity = activity
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> int:
        self.calls.append({"thread": threading.get_ident(), "busy": "scheduler" in self.activity.busy_reasons(), "args": args, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return 0


def spy_on_expiry(monkeypatch: pytest.MonkeyPatch, activity: RecordingActivity, data_dir: Path, error: BaseException | None = None) -> ExpirySpy:
    spy = ExpirySpy(activity, error)
    monkeypatch.setattr(scheduler.backup_jobs, "remove_expired_jobs", spy)
    monkeypatch.setattr(scheduler, "get_data_dir", lambda: data_dir)
    return spy


@pytest.mark.asyncio
async def test_every_run_removes_the_expired_backup_jobs_in_a_worker_thread_inside_its_busy_span(world, activity, clock, monkeypatch, tmp_path):
    """B2: unlike the hourly clean-up, every run (0, 1 and 2 minutes) removes the expired jobs of the data directory,
    off the event loop, while ``scheduler`` is listed busy: a hosting panel's job goes at most a tick after its hour."""
    spy_on_cleanup(monkeypatch, activity)
    spy = spy_on_expiry(monkeypatch, activity, tmp_path)
    for _ in range(3):
        await scheduler.run_due_jobs("tick")
        clock.now += 60.0
    assert len(spy.calls) == 3, f"one removal per run, never gated by the hour: {spy.calls}"
    assert all(call["args"] == (tmp_path,) and call["kwargs"] == {} for call in spy.calls), f"on the data directory: {spy.calls}"
    assert all(call["busy"] for call in spy.calls), "inside the busy span of each run"
    assert all(call["thread"] != threading.get_ident() for call in spy.calls), "on a worker thread, not on the event loop"


@pytest.mark.asyncio
async def test_an_error_of_the_expired_jobs_removal_is_logged_and_does_not_touch_the_run(world, activity, clock, monkeypatch, tmp_path):
    """B2: as the clean-up's, a failing removal is a warning of the log, never an outcome; the run's report is its own."""
    spy_on_cleanup(monkeypatch, activity)
    spy = spy_on_expiry(monkeypatch, activity, tmp_path, error=OSError("the removal broke"))
    with capture_logs() as events:
        report = await scheduler.run_due_jobs("tick")
    assert spy.calls, "barrier: the removal ran"
    assert (report.status, [outcome.name for outcome in report.jobs]) == ("ok", ["current_price", "history_sync", "profile_read"]), f"the run is not changed: {report}"
    assert any(event.get("log_level") == "warning" and "expired backup jobs" in str(event.get("event")) for event in events), f"the error is logged: {[(event.get('log_level'), event.get('event')) for event in events]}"
    assert "scheduler" not in activity.busy_reasons(), "and the busy span is closed"


def _plant_job(data_dir: Path, origin: str, finished_ago: timedelta) -> Path:
    """A finished job of ``origin`` in ``backups/.jobs/<id>/``, its archive beside its state, ended ``finished_ago`` ago."""
    job_id = uuid.uuid4().hex
    folder = backup_paths.ensure_private_dir(backup_paths.job_dir(data_dir, job_id), data_dir)
    ended = datetime.now(UTC) - finished_ago
    name = backup_jobs.archive_name(ended)
    (folder / name).write_bytes(b"archive")
    job = backup_jobs.BackupJob(job_id=job_id, origin=origin, status="done", phase=None, done_bytes=7, total_bytes=7, created_at=ended - timedelta(seconds=5), finished_at=ended, file_name=name, file_size=7)
    backup_jobs._write_state(folder, job)  # noqa: SLF001 — the state as the product writes it
    return folder


@pytest.mark.asyncio
async def test_a_panel_job_nobody_deleted_is_gone_at_the_first_run_after_its_hour(world, activity, clock, monkeypatch, tmp_path):
    """B2, the documented time: a hosting panel's finished job stays in ``.jobs/`` for ``JOB_RETENTION`` after its end (it
    counts in the space used), and the first scheduler run past that hour removes it, archive and all. The real
    ``remove_expired_jobs`` on a data directory of the test: a job a minute short of its hour stays."""
    spy_on_cleanup(monkeypatch, activity)
    monkeypatch.setattr(scheduler, "get_data_dir", lambda: tmp_path)
    expired = _plant_job(tmp_path, "panel", backup_jobs.JOB_RETENTION + timedelta(seconds=1))
    young = _plant_job(tmp_path, "panel", backup_jobs.JOB_RETENTION - timedelta(minutes=1))
    await scheduler.run_due_jobs("tick")
    assert not expired.exists(), f"the job past its hour is removed by the run: {sorted(p.name for p in expired.parent.iterdir())}"
    assert young.is_dir() and any(young.iterdir()), "a job still within its hour stays, its archive with it"
    print_success("past JOB_RETENTION: removed at the run; a minute short of it: kept")
