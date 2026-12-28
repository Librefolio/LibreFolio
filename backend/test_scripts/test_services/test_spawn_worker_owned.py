"""``SpawnWorkerPool(owns_workers=True)``: a worker its server ends at once, whole, and that leaves with its server.

What the option changes, and what a caller without it keeps, is in ``test_risk_spawn_worker.py``. The jobs are its own
(``worker_handlers.py``), and the ones that need helpers are in ``test_calculation_pool.py``.

PURE: no database, no server, no port; every process is started here. One worker at a time, about 1 s to start.
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import sys
import textwrap
import time
from collections.abc import Callable
from pathlib import Path

import psutil
import pytest

from backend.app.services.risk.quant import spawn_worker
from backend.app.services.risk.quant.spawn_worker import (
    SpawnWorkerCancelledError,
    SpawnWorkerCrashedError,
    SpawnWorkerPool,
    SpawnWorkerRemoteError,
    SpawnWorkerTimeoutError,
)
from backend.app.services.tools.process_tree import OwnedProcessTree

HANDLER_PATH = "backend.test_scripts.test_services.worker_handlers:dispatch_worker_fixture"
REPO_ROOT = Path(__file__).resolve().parents[3]
#: A wait that a slow machine may need; reached only when the test fails.
PATIENCE_SECONDS = 30.0
#: Longer than any of these tests: whoever waits for this job to end has failed.
LONG_JOB_SECONDS = 60
#: «At once», for a caller who leaves.
CANCEL_SECONDS = 1.0
#: Far more than a pipe holds (64 KB): the worker has to read while the server writes.
LONG_REQUEST = "x" * 8_000_000

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the processes are read in /proc")


def _pool(**options: object) -> SpawnWorkerPool:
    return SpawnWorkerPool(**{"name": "owned", "handler_path": HANDLER_PATH, "workers": 1, "queue_capacity": 4, "timeout_seconds": PATIENCE_SECONDS, "owns_workers": True, **options})


async def _until(condition: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not condition():
        assert time.monotonic() < deadline, f"never happened: {what}"
        await asyncio.sleep(0.01)


def _gone(process: psutil.Process) -> bool:
    try:
        return not process.is_running() or process.status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True


async def _long_job(pool: SpawnWorkerPool, marker: Path) -> tuple[asyncio.Task, psutil.Process]:
    job = asyncio.create_task(pool.submit({"action": "mark_and_sleep", "marker": str(marker), "seconds": LONG_JOB_SECONDS}))
    await _until(marker.exists, "the job at work")
    return job, psutil.Process(pool.process_ids[0])


@pytest.mark.asyncio
async def test_the_worker_stays_between_jobs_in_a_group_of_its_own() -> None:
    pool = _pool()
    try:
        first = await pool.submit({"action": "echo", "value": LONG_REQUEST})
        second = await pool.submit({"action": "echo", "value": 2})
        assert first.payload["value"] == LONG_REQUEST and second.payload["value"] == 2
        assert (first.cold_start, second.cold_start) == (True, False)
        assert pool.process_ids == (first.worker_pid,) == (second.worker_pid,)
        assert os.getpgid(first.worker_pid) == first.worker_pid != os.getpgrp()
        worker = psutil.Process(first.worker_pid)
    finally:
        await pool.shutdown()
    assert pool.process_ids == () and _gone(worker)


@pytest.mark.asyncio
async def test_a_cancelled_job_returns_at_once_and_its_worker_is_gone(tmp_path: Path) -> None:
    pool = _pool()
    try:
        job, worker = await _long_job(pool, tmp_path / "started")
        left = time.monotonic()
        job.cancel()
        with pytest.raises(asyncio.CancelledError):
            await job
        assert time.monotonic() - left < CANCEL_SECONDS
        assert _gone(worker) and pool.process_ids == ()
        again = await pool.submit({"action": "echo", "value": 1})
        assert again.cold_start and again.worker_pid != worker.pid
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_a_job_cancelled_twice_frees_the_worker_s_place_once_its_process_is_gone(tmp_path: Path) -> None:
    pool = _pool()
    try:
        job, worker = await _long_job(pool, tmp_path / "started")
        next_job = asyncio.create_task(pool.submit({"action": "echo", "value": 1}))
        job.cancel()
        await asyncio.sleep(0)
        job.cancel()
        with pytest.raises(asyncio.CancelledError):
            await job
        assert _gone(worker)
        assert (await next_job).worker_pid != worker.pid
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_a_job_cancelled_while_its_worker_starts_leaves_nothing_waiting() -> None:
    """The worker is ended before it read the long request: a ``multiprocessing.Queue`` would keep a thread writing it for ever."""
    pool = _pool()
    try:
        job = asyncio.create_task(pool.submit({"action": "echo", "value": LONG_REQUEST}))
        await _until(lambda: pool.process_ids != (), "the worker started")
        left = time.monotonic()
        job.cancel()
        with pytest.raises(asyncio.CancelledError):
            await job
        assert time.monotonic() - left < CANCEL_SECONDS
        assert pool.process_ids == ()
        assert (await pool.submit({"action": "echo", "value": 1})).cold_start
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_a_job_that_takes_too_long_or_loses_its_worker_ends_with_its_own_error(tmp_path: Path) -> None:
    pool = _pool()
    try:
        job, worker = await _long_job(pool, tmp_path / "started")
        os.kill(worker.pid, signal.SIGKILL)
        with pytest.raises(SpawnWorkerCrashedError):
            await job
        with pytest.raises(SpawnWorkerRemoteError, match="fixture failure") as failed:
            await pool.submit({"action": "fail"})
        assert failed.value.remote_type == "builtins.ValueError"
        assert (await pool.submit({"action": "echo", "value": 1})).payload["value"] == 1

        pool.timeout_seconds = 0.3  # less than the job, on a worker that is already warm
        slow = psutil.Process(pool.process_ids[0])
        with pytest.raises(SpawnWorkerTimeoutError):
            await pool.submit({"action": "sleep", "seconds": LONG_JOB_SECONDS})
        assert _gone(slow) and pool.process_ids == ()
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_the_shutdown_ends_the_job_at_work_and_the_ones_in_line(tmp_path: Path) -> None:
    pool = _pool()
    job, worker = await _long_job(pool, tmp_path / "started")
    in_line = asyncio.create_task(pool.submit({"action": "echo", "value": 1}))
    await _until(lambda: pool._pending == 2, "the second job in line")
    left = time.monotonic()
    await pool.shutdown()
    assert time.monotonic() - left < CANCEL_SECONDS
    assert _gone(worker) and pool.process_ids == ()
    for waiting in (job, in_line):
        with pytest.raises(SpawnWorkerCancelledError):
            await waiting
    assert pool.process_ids == (), "the job in line started a worker after the shutdown"


@pytest.mark.asyncio
async def test_a_worker_that_cannot_be_ended_keeps_its_place_until_it_is(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(spawn_worker, "_GROUP_END_SECONDS", 0.05)
    pool = _pool()
    try:
        job, worker = await _long_job(pool, tmp_path / "started")
        with monkeypatch.context() as stuck:
            stuck.setattr(OwnedProcessTree, "cleanup", lambda _tree, _deadline: False)
            job.cancel()
            with pytest.raises(asyncio.CancelledError):
                await job
            with pytest.raises(SpawnWorkerCrashedError, match="still ending"):
                await pool.submit({"action": "echo", "value": 1})
            assert pool.process_ids == (worker.pid,), "a second worker beside the first"
        monkeypatch.setattr(spawn_worker, "_GROUP_END_SECONDS", PATIENCE_SECONDS)
        assert (await pool.submit({"action": "echo", "value": 2})).worker_pid != worker.pid
        assert _gone(worker)
    finally:
        await pool.shutdown()


# =============================================================================
# THE SERVER THAT DISAPPEARS
# =============================================================================


def _run(script: str, *arguments: str) -> subprocess.Popen[str]:
    """A small server: a fresh interpreter that owns a pool. It says one JSON line, then goes on as its script does."""
    return subprocess.Popen([sys.executable, "-c", textwrap.dedent(script), HANDLER_PATH, *arguments], cwd=REPO_ROOT, stdout=subprocess.PIPE, text=True, start_new_session=True)


def _end(server: subprocess.Popen[str], worker: psutil.Process) -> None:
    server.kill()
    if not _gone(worker):
        worker.kill()
    server.communicate()  # last: a worker left behind holds the pipe open


SERVER = """
    import asyncio, json, sys
    from pathlib import Path
    from backend.app.services.risk.quant.spawn_worker import SpawnWorkerPool

    async def main():
        handler, marker = sys.argv[1:]
        pool = SpawnWorkerPool(name="owned", handler_path=handler, workers=1, queue_capacity=0, timeout_seconds=60, owns_workers=True)
        await pool.submit({"action": "echo", "value": 1})
        print(json.dumps({"worker": pool.process_ids[0]}), flush=True)
        if marker:
            await pool.submit({"action": "mark_and_sleep", "marker": marker, "seconds": 3})
        await asyncio.sleep(60)

    asyncio.run(main())
"""


@pytest.mark.asyncio
@pytest.mark.parametrize("at_work", [pytest.param(False, id="idle"), pytest.param(True, id="at-work")])
async def test_a_worker_leaves_when_its_server_is_killed(tmp_path: Path, at_work: bool) -> None:
    marker = tmp_path / "started"
    server = _run(SERVER, str(marker) if at_work else "")
    said = next(line for line in server.stdout if line.startswith("{"))  # past the lines of its log
    worker = psutil.Process(json.loads(said)["worker"])
    try:
        if at_work:
            await _until(marker.exists, "the job at work")
        assert not _gone(worker), "barrier: the worker was alive"
        os.kill(server.pid, signal.SIGKILL)
        # At work it leaves with its answer, which nobody reads: the job here takes 3 s
        await _until(lambda: _gone(worker), "the worker gone after its server")
    finally:
        _end(server, worker)
