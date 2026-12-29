"""``SpawnWorkerPool(owns_workers=True)``: a worker its server ends at once, whole, and that leaves with its server.

What the option changes, and what a caller without it keeps, is in ``test_risk_spawn_worker.py``. The jobs are its own
(``worker_handlers.py``), and the ones that need helpers are in ``test_calculation_pool.py``.

The last tests are for both kinds of worker: a shutdown that meets a job, or the end of a worker, ends in order.

PURE: no database, no server, no port; every process is started here. One worker at a time, about 1 s to start.
"""

from __future__ import annotations

import asyncio
import json
import multiprocessing
import os
import signal
import subprocess
import sys
import textwrap
import threading
import time
import weakref
from collections.abc import Callable, Iterator
from multiprocessing.connection import Connection
from pathlib import Path

import psutil
import pytest

from backend.app.services.risk.quant import spawn_worker
from backend.app.services.risk.quant.spawn_worker import (
    SpawnWorkerCancelledError,
    SpawnWorkerCrashedError,
    SpawnWorkerError,
    SpawnWorkerLateError,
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

KINDS = pytest.mark.parametrize("owns_workers", [pytest.param(False, id="plain"), pytest.param(True, id="owned")])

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


@pytest.fixture(autouse=True)
def _every_worker_ended() -> Iterator[None]:
    """End the workers a failed test leaves alive. Nobody else would: ``multiprocessing`` ends them when the interpreter
    exits, and a pytest run here leaves with ``os._exit`` (``conftest.py``)."""
    yield
    started = {process.pid for process in multiprocessing.active_children()}
    left = [child for child in psutil.Process().children() if child.pid in started and not _gone(child)]
    for worker in left:
        worker.kill()
    psutil.wait_procs(left, timeout=PATIENCE_SECONDS)
    assert not left, f"the test left its workers alive, ended now: {[worker.pid for worker in left]}"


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


# =============================================================================
# THE WORKER THAT STOPS HALF WAY THROUGH ITS ANSWER
# =============================================================================


@pytest.fixture
def stops_half_way(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[psutil.Process]]:
    """The first worker with a long answer is stopped, not ended (SIGSTOP), as soon as the server sees it arrive: a pipe holds
    64 KB of it. Whoever it is, it is let go at the end, or a thread that reads would never leave the test."""
    stopped: list[psutil.Process] = []
    looks = Connection.poll

    def poll(connection: Connection, timeout: float | None = 0.0) -> bool:
        ready = looks(connection, timeout)
        if ready and not stopped:
            (worker,) = [child for child in psutil.Process().children() if "spawn_main" in " ".join(child.cmdline())]
            stopped.append(worker)
            worker.suspend()
        return ready

    monkeypatch.setattr(Connection, "poll", poll)
    yield stopped
    for worker in stopped:
        if not _gone(worker):
            worker.kill()


async def _ended_within(job: asyncio.Task, seconds: float) -> bool:
    return bool((await asyncio.wait({job}, timeout=seconds))[0])


@pytest.mark.asyncio
@KINDS
async def test_a_worker_stopped_half_way_through_its_answer_is_ended_when_the_time_is_up(stops_half_way: list[psutil.Process], owns_workers: bool) -> None:
    pool = _pool(owns_workers=owns_workers, timeout_seconds=3.0)
    job = asyncio.create_task(pool.submit({"action": "echo", "value": LONG_REQUEST}))
    try:
        # Its time, then the end of a worker that does not listen: 4 s at most
        assert await _ended_within(job, 3.0 + 6.0), "the server waits for the rest of the answer"
        with pytest.raises(SpawnWorkerTimeoutError):
            await job
        assert stops_half_way and _gone(stops_half_way[0]) and pool.process_ids == ()
        assert (await pool.submit({"action": "echo", "value": 1})).payload["value"] == 1
    finally:
        for worker in stops_half_way:
            if not _gone(worker):
                worker.kill()
        await asyncio.wait({job})
        await pool.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("who", ["caller", "shutdown"])
async def test_whoever_leaves_does_not_wait_for_a_worker_stopped_half_way_through_its_answer(stops_half_way: list[psutil.Process], who: str) -> None:
    pool = _pool()
    job = asyncio.create_task(pool.submit({"action": "echo", "value": LONG_REQUEST}))
    leaving = None
    try:
        await _until(lambda: bool(stops_half_way), "the worker stopped")
        if who == "caller":
            job.cancel()
        else:
            leaving = asyncio.create_task(pool.shutdown())
        assert await _ended_within(job, 3.0), "the server waits for the rest of the answer"
        with pytest.raises(asyncio.CancelledError if who == "caller" else SpawnWorkerCancelledError):
            await job
        assert _gone(stops_half_way[0])
    finally:
        for worker in stops_half_way:
            if not _gone(worker):
                worker.kill()
        await asyncio.wait({job, *([leaving] if leaving else [])})
        await pool.shutdown()


@pytest.mark.asyncio
@KINDS
@pytest.mark.parametrize("dies", [pytest.param(True, id="its-worker-dies"), pytest.param(False, id="at-work")])
async def test_a_shutdown_that_meets_a_job_raises_nothing_and_ends_it_with_the_pool_s_own_error(tmp_path: Path, owns_workers: bool, dies: bool) -> None:
    pool = _pool(owns_workers=owns_workers)
    job, worker = await _long_job(pool, tmp_path / "started")
    if dies:
        worker.kill()
    ended, of_the_job = await asyncio.gather(pool.shutdown(), job, return_exceptions=True)
    assert ended is None and isinstance(of_the_job, SpawnWorkerError)
    assert _gone(worker) and pool.process_ids == ()


@pytest.mark.asyncio
@KINDS
async def test_a_job_in_line_when_the_pool_closes_starts_no_worker(tmp_path: Path, owns_workers: bool) -> None:
    pool = _pool(owns_workers=owns_workers)
    job, worker = await _long_job(pool, tmp_path / "started")
    in_line = asyncio.create_task(pool.submit({"action": "echo", "value": 1}))
    await _until(lambda: pool._pending == 2, "the second job in line")
    await pool.shutdown()
    said = await asyncio.gather(job, in_line, return_exceptions=True)
    assert isinstance(said[0], SpawnWorkerError) and isinstance(said[1], SpawnWorkerCancelledError), said
    assert _gone(worker) and pool.process_ids == ()


class _StillPreparing:
    """A request that is being written while the pool closes: the job has its place, and no worker yet."""

    def __init__(self) -> None:
        self.asked, self.closed = threading.Event(), threading.Event()

    def __reduce__(self) -> tuple[type[dict], tuple[dict[str, object]]]:
        self.asked.set()
        self.closed.wait(timeout=1.0)  # a shutdown that waits for the job never says so
        return dict, ({"action": "echo", "value": 1},)


@pytest.mark.asyncio
@KINDS
async def test_a_job_about_to_start_its_worker_when_the_pool_closes_starts_none(owns_workers: bool) -> None:
    pool, request = _pool(owns_workers=owns_workers), _StillPreparing()
    job = asyncio.create_task(pool.submit(request))
    await _until(request.asked.is_set, "the job in its place")
    await pool.shutdown()
    request.closed.set()
    with pytest.raises(SpawnWorkerCancelledError):
        await job
    assert pool.process_ids == ()


@pytest.mark.asyncio
@KINDS
async def test_a_lane_is_closed_before_it_ends_its_job_or_its_worker(monkeypatch: pytest.MonkeyPatch, owns_workers: bool) -> None:
    """The other way round, a job in line has a moment to start a worker."""
    (lane,) = _pool(owns_workers=owns_workers)._lanes
    seen: list[tuple[str, bool]] = []
    steps = ["cancel", "stop"] if owns_workers else ["stop"]
    for step in steps:
        monkeypatch.setattr(lane, step, lambda step=step: seen.append((step, lane._closed)))
    lane.close()
    assert seen == [(step, True) for step in steps]


def _meet(monkeypatch: pytest.MonkeyPatch, lane: spawn_worker._WorkerLane, moment: str, act: Callable[[], object]) -> tuple[threading.Thread, list[object]]:
    """Have another thread act while ``lane`` ends its worker, at a point the test chooses: as it begins to look at the
    process (``is_alive``), or once it has closed it (``close``). What the action gave, or raised, goes in the list."""
    said: list[object] = []

    def other() -> None:
        try:
            said.append(act())
        except Exception as exc:  # whatever it is, it is what the caller would get
            said.append(exc)

    thread, real = threading.Thread(target=other), getattr(lane._process, moment)

    def meet() -> object:
        answer = real() if moment == "close" else None
        if thread.ident is None:
            thread.start()
            thread.join(timeout=2.0)  # an action that does not wait for the end of the worker is over well within this
        return answer if moment == "close" else real()

    monkeypatch.setattr(lane._process, moment, meet)
    return thread, said


@pytest.mark.asyncio
@pytest.mark.parametrize("moment", ["is_alive", "close"])
async def test_a_second_stop_waits_for_the_first_and_finds_nothing_left_to_end(monkeypatch: pytest.MonkeyPatch, moment: str) -> None:
    pool = _pool(owns_workers=False)
    await pool.submit({"action": "echo", "value": 1})
    (lane,) = pool._lanes
    worker = psutil.Process(lane.process_id)
    second, said = _meet(monkeypatch, lane, moment, lambda: (lane.stop(), _gone(worker)))
    await asyncio.to_thread(lane.stop)
    await asyncio.to_thread(second.join, PATIENCE_SECONDS)
    assert said == [(None, True)] and lane.process_id is None


@pytest.mark.asyncio
async def test_a_job_that_starts_while_the_worker_before_ends_gets_one_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = _pool(owns_workers=False)
    try:
        before = await pool.submit({"action": "echo", "value": 1})
        (lane,) = pool._lanes
        job, said = _meet(monkeypatch, lane, "close", lambda: lane.run({"action": "echo", "value": 2}, timeout_seconds=PATIENCE_SECONDS, queue_wait_seconds=0.0).payload)
        await asyncio.to_thread(lane.stop)
        await asyncio.to_thread(job.join, PATIENCE_SECONDS)
        assert said == [{"value": 2, "pid": lane.process_id}] and lane.process_id != before.worker_pid
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_a_job_that_looks_at_its_worker_just_closed_ends_with_the_pool_s_own_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The shutdown closes the process, and goes on only when the job has looked at it."""
    pool = _pool(owns_workers=False)
    try:
        job, worker = await _long_job(pool, tmp_path / "started")
        (lane,) = pool._lanes
        process, stop, closed, looked = lane._process, lane.stop, threading.Event(), threading.Event()
        look, close, shutdown = process.is_alive, process.close, threading.Thread(target=stop)

        def look_once_it_is_closed() -> bool:
            if threading.current_thread() is not shutdown:
                if shutdown.ident is None:
                    shutdown.start()
                closed.wait(PATIENCE_SECONDS)
            return look()

        def close_and_wait() -> None:
            close()
            closed.set()
            looked.wait(PATIENCE_SECONDS)

        monkeypatch.setattr(process, "is_alive", look_once_it_is_closed)
        monkeypatch.setattr(process, "close", close_and_wait)
        monkeypatch.setattr(lane, "stop", lambda: (looked.set(), stop()))  # called by the job once it has its error
        with pytest.raises(SpawnWorkerCrashedError):
            await job
        await asyncio.to_thread(shutdown.join, PATIENCE_SECONDS)
        assert closed.is_set() and _gone(worker)
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
@KINDS
async def test_the_wait_in_line_counts_only_for_a_job_that_says_so(monkeypatch: pytest.MonkeyPatch, owns_workers: bool) -> None:
    pool = _pool(owns_workers=owns_workers)
    seen: list[dict[str, float]] = []
    monkeypatch.setattr(pool._lanes[0], "run", lambda payload, **times: seen.append(times) or payload)
    try:
        lane = pool._available.get_nowait()  # another job is at work
        with pytest.raises(SpawnWorkerLateError):
            await pool.submit("late", start_within=0.05)
        assert seen == [] and pool._pending == 0

        jobs = [asyncio.create_task(pool.submit(name, **times)) for name, times in (("in time", {"start_within": PATIENCE_SECONDS / 2}), ("any time", {}))]
        await _until(lambda: pool._pending == 2, "both in line")
        await asyncio.sleep(0.05)
        pool._available.put_nowait(lane)
        assert await asyncio.gather(*jobs) == ["in time", "any time"]
        counted, not_counted = seen
        assert counted["queue_wait_seconds"] >= 0.05 and counted["timeout_seconds"] == PATIENCE_SECONDS - counted["queue_wait_seconds"]
        assert not_counted["queue_wait_seconds"] >= 0.05 and not_counted["timeout_seconds"] == PATIENCE_SECONDS

        with pytest.raises(ValueError, match="before its time is over"):
            await pool.submit("never", start_within=PATIENCE_SECONDS)
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
@KINDS
async def test_what_had_arrived_of_an_answer_too_big_is_gone_while_its_error_is_still_held(monkeypatch: pytest.MonkeyPatch, owns_workers: bool) -> None:
    """Whoever gets the error may need that room at once, and cannot tell when the thread that met it lets go."""

    class Part(bytearray):
        """A bytearray that can be watched."""

    arrived: list[weakref.ref[Part]] = []

    def no_room(_: spawn_worker.MessageReader) -> None:
        part = Part(1024)
        arrived.append(weakref.ref(part))
        raise MemoryError

    monkeypatch.setattr(spawn_worker.MessageReader, "read_part", no_room)
    pool = _pool(owns_workers=owns_workers)
    try:
        with pytest.raises(MemoryError) as held:
            await pool.submit({"action": "echo", "value": 1})
        assert [part() for part in arrived] == [None] and held.value.__traceback__ is not None
    finally:
        await pool.shutdown()


@pytest.mark.asyncio
async def test_an_error_nobody_s_stop_caused_keeps_its_class(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = _pool(owns_workers=False)

    def refuse(*_: object, **__: object) -> None:
        raise LookupError("not a worker's error")

    monkeypatch.setattr(pool._lanes[0], "_send_request", refuse)
    try:
        with pytest.raises(LookupError) as met:
            await pool.submit({"action": "echo", "value": 1})
        assert met.traceback[-1].name == "refuse", "it still says where it was born"
    finally:
        await pool.shutdown()
