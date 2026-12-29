"""A calculation shared out among processes (``services/platform/calculation_pool.py`` and ``calculation_chief.py``), with
small tasks in place of the real ones (``_calculation_jobs.py``): who did each one, in which order they come back, what is
left when a process dies, when the caller leaves, when the memory is short.

PURE: no database, no server, no port. Every process is started here; the machine's CPUs and memory are set by the test,
so the answers do not depend on it. The limits are set in the server and travel with the job: a patch would not reach
the chief. Four processes at most, a few tens of MB. Each test starts a chief (about 1 s).
"""

from __future__ import annotations

import asyncio
import gc
import json
import os
import signal
import sys
import time
import tracemalloc
import weakref
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from typing import Any

import psutil
import pytest
import pytest_asyncio
import structlog
from structlog.testing import capture_logs

from backend.app.services.platform import calculation_chief, calculation_pool
from backend.app.services.platform.calculation_pool import close_when_idle, get_ready, run_tasks, shutdown_calculation_pool
from backend.app.services.platform.memory_cleanup import CLEANUP_THRESHOLDS
from backend.app.services.platform.worker_process import MessageReader
from backend.app.services.risk.quant import spawn_worker
from backend.app.services.risk.quant.spawn_worker import SpawnWorkerCancelledError
from backend.app.services.tools.cpus import one_core_only
from backend.test_scripts.test_services._calculation_jobs import STAYS, WORK, TooMuch, task

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the calculation is shared out on Linux only")

MB = 1024 * 1024
#: A wait that a slow machine may need; reached only when the test fails.
PATIENCE_SECONDS = 20.0
#: «At once», for a caller who leaves.
CANCEL_SECONDS = 1.0


@pytest_asyncio.fixture
async def pool(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """Eight CPUs and room for everybody, until a test says otherwise; the chief ended at the end."""
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: 8)
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: 4096 * MB)
    monkeypatch.setattr(calculation_pool, "RESERVE_BYTES", 0)
    monkeypatch.setattr(calculation_pool, "CHIEF_BYTES", 0)
    monkeypatch.setattr(calculation_pool, "HELPER_BYTES", MB)
    monkeypatch.setattr(calculation_pool, "CEILING_BYTES", 64 * 1024 * MB)
    monkeypatch.setattr(calculation_pool, "PROCESS_LIMIT", 8)
    monkeypatch.setattr(calculation_pool, "_idle_seconds", calculation_pool.IDLE_SECONDS)
    yield
    await shutdown_calculation_pool()


async def _until(condition: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not condition():
        assert time.monotonic() < deadline, f"never happened: {what}"
        await asyncio.sleep(0.01)


def _read(answers: list[bytes]) -> list[dict]:
    return [json.loads(answer) for answer in answers]


def _names(answers: list[bytes]) -> list[str]:
    return [answer["name"] for answer in _read(answers)]


def _pids(answers: list[bytes]) -> set[int]:
    return {answer["pid"] for answer in _read(answers)}


def _chief_pid() -> int:
    assert calculation_pool._pool is not None, "barrier: no chief was ever asked for"
    (pid,) = calculation_pool._pool.process_ids
    return pid


def _signed(folder: Path) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in folder.glob("*.json")]


def _alive(signed: dict) -> bool:
    """The process that signed is still at work: not another one with its number, not one that only waits to be collected."""
    try:
        process = psutil.Process(signed["pid"])
        return process.create_time() == signed["born"] and process.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def _identity(pid: int) -> dict:
    return {"pid": pid, "born": psutil.Process(pid).create_time()}


async def _working(folder: Path, helpers: int) -> list[dict]:
    """Wait until so many helpers hold a task; who they are, and their chief."""
    await _until(lambda: len(_signed(folder)) == helpers, f"{helpers} helpers at work")
    return [*_signed(folder), _identity(_chief_pid())]


# =============================================================================
# WHO WORKS
# =============================================================================


@pytest.mark.asyncio
async def test_with_eight_cpus_several_processes_work_at_the_same_time(pool: None, tmp_path: Path) -> None:
    # Each task waits for the other two: done one after the other, none would ever finish
    answers = await run_tasks(WORK, [task(name, "meet", folder=str(tmp_path), count=3) for name in "abc"], max_processes=4)
    told = _read(answers)
    assert _names(answers) == ["a", "b", "c"]
    assert len(_pids(answers)) == 3 and os.getpid() not in _pids(answers)
    assert {answer["parent"] for answer in told} == {_chief_pid()}, "the three are copies of one chief"


@pytest.mark.asyncio
@pytest.mark.parametrize(("reading", "says"), [pytest.param("cpu_count_usable", 1, id="one-cpu"), pytest.param("one_core_only", True, id="the-threads-of-one-core")])
async def test_with_one_core_no_process_starts_and_the_answers_are_the_same(pool: None, monkeypatch: pytest.MonkeyPatch, reading: str, says: int | bool) -> None:
    tasks = [task(name) for name in "abcd"]
    shared = await run_tasks(WORK, tasks, max_processes=4)
    await shutdown_calculation_pool()
    monkeypatch.setattr(calculation_pool, reading, lambda: says)

    alone = await run_tasks(WORK, tasks, max_processes=4)

    assert _pids(alone) == {os.getpid()} and calculation_pool._pool is None
    assert [(answer["name"], answer["sum"]) for answer in _read(alone)] == [(answer["name"], answer["sum"]) for answer in _read(shared)]


@pytest.mark.asyncio
async def test_the_caller_s_limit_counts_the_server_too(pool: None) -> None:
    tasks = [task(name) for name in "abcd"]
    assert _pids(await run_tasks(WORK, tasks, max_processes=1)) == {os.getpid()}
    assert calculation_pool._pool is None, "one process is the server alone"
    assert _pids(await run_tasks(WORK, tasks, max_processes=2)) == {_chief_pid()}, "two are the server and a chief without helpers"


@pytest.mark.asyncio
async def test_the_chief_and_its_helpers_clean_their_memory_as_rarely_as_the_server(pool: None, tmp_path: Path) -> None:
    before = gc.get_threshold()
    alone = _read(await run_tasks(WORK, [task("a")], max_processes=2))
    shared = _read(await run_tasks(WORK, [task(name, "meet", folder=str(tmp_path), count=2) for name in "ab"], max_processes=3))

    assert [answer["pid"] for answer in alone] == [_chief_pid()] and _chief_pid() not in {answer["pid"] for answer in shared}, "barrier: the chief, then two helpers"
    assert {tuple(answer["cleanup"]) for answer in (*alone, *shared)} == {CLEANUP_THRESHOLDS}
    assert gc.get_threshold() == before, "each process has its own: asking a chief changes nothing in the one that asks"


def _nice(pid: int) -> int:
    return os.getpriority(os.PRIO_PROCESS, pid)


def _autogroup(pid: int) -> int | None:
    """The number Linux gives a whole session, where it shares the CPU among the sessions first; None where it does not."""
    file = Path(f"/proc/{pid}/autogroup")
    return int(file.read_text().split()[-1]) if file.exists() else None


@pytest.mark.asyncio
async def test_the_chief_and_its_helpers_give_way_to_whoever_wants_the_cpu(pool: None, tmp_path: Path) -> None:
    before, group_before = _nice(os.getpid()), _autogroup(os.getpid())
    lowered = min(19, before + 10)
    for attempt in range(5):  # Linux takes one autogroup number every 0.1 s, from the whole machine: another run may have taken the turn
        folder = tmp_path / str(attempt)
        folder.mkdir()
        job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(folder)) for name in "ab"], max_processes=3))
        *helpers, chief = await _working(folder, 2)
        nice = [_nice(process["pid"]) for process in (*helpers, chief)]
        group = _autogroup(chief["pid"])
        (folder / "go").touch()
        await job
        assert nice == [lowered] * 3, "relative to the server's, never a fixed number: a test lane runs at a low priority already"
        if group in (None, lowered):
            break
        await shutdown_calculation_pool()
    assert group == (None if group_before is None else lowered)
    assert (_nice(os.getpid()), _autogroup(os.getpid())) == (before, group_before), "the server keeps its own"


@pytest.mark.asyncio
async def test_no_task_starts_nothing(pool: None) -> None:
    assert await run_tasks(WORK, [], max_processes=4) == []
    assert calculation_pool._pool is None
    with pytest.raises(ValueError, match="server"):
        await run_tasks(WORK, [], max_processes=0)


@pytest.mark.asyncio
async def test_the_answers_keep_the_order_of_the_tasks_whoever_ends_first(pool: None) -> None:
    names = [f"task-{place}" for place in range(6)]
    answers = await run_tasks(WORK, [task(name, "sleep", seconds=0.3 - place * 0.05) for place, name in enumerate(names)], max_processes=4)
    assert _names(answers) == names and len(_pids(answers)) > 1


@pytest.mark.asyncio
async def test_more_tasks_than_a_byte_can_count_go_in_more_rounds(pool: None) -> None:
    names = [f"task-{place}" for place in range(calculation_chief.ROUND_TASKS * 2 + 7)]
    answers = await run_tasks(WORK, [task(name) for name in names], max_processes=3)
    assert _names(answers) == names and os.getpid() not in _pids(answers)


@pytest.mark.asyncio
async def test_a_chief_with_a_second_thread_never_forks_and_answers_the_same(pool: None) -> None:
    await run_tasks(WORK, [task("opens-a-thread", "thread")], max_processes=2)
    answers = await run_tasks(WORK, [task(name) for name in "abcd"], max_processes=4)
    assert _names(answers) == ["a", "b", "c", "d"] and _pids(answers) == {_chief_pid()}


# =============================================================================
# READY BEFORE THE TASKS
# =============================================================================


@pytest.mark.asyncio
async def test_a_chief_that_started_early_does_the_job(pool: None) -> None:
    await get_ready(WORK, max_processes=2)
    early = _chief_pid()
    assert _pids(await run_tasks(WORK, [task("a")], max_processes=2)) == {early}
    await get_ready(WORK, max_processes=2)
    assert _chief_pid() == early, "a chief that runs already is ready"


@pytest.mark.asyncio
async def test_a_job_that_comes_while_the_chief_starts_waits_for_that_one(pool: None) -> None:
    early = asyncio.create_task(get_ready(WORK, max_processes=2))
    await _until(lambda: calculation_pool._pool is not None and bool(calculation_pool._pool.process_ids), "the chief starting")
    starting = _chief_pid()
    assert _pids(await run_tasks(WORK, [task("a")], max_processes=2)) == {starting}
    assert early.done()


@pytest.mark.asyncio
@pytest.mark.parametrize(("max_processes", "cpus", "free_mb"), [pytest.param(1, 8, 4096, id="the-caller-s-limit"), pytest.param(4, 1, 4096, id="one-cpu"), pytest.param(4, 8, -1, id="no-memory")])
async def test_no_chief_starts_early_for_a_job_the_server_will_do(pool: None, monkeypatch: pytest.MonkeyPatch, max_processes: int, cpus: int, free_mb: int) -> None:
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: cpus)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: free_mb * MB)
    await get_ready(WORK, max_processes=max_processes)
    assert calculation_pool._pool is None


@pytest.mark.asyncio
async def test_a_chief_that_cannot_get_ready_is_no_error_of_the_caller(pool: None) -> None:
    await get_ready("backend.test_scripts.test_services._calculation_jobs:nothing_of_that_name", max_processes=2)
    assert _names(await run_tasks(WORK, [task("a")], max_processes=2)) == ["a"]


@pytest.mark.asyncio
async def test_a_caller_who_leaves_while_the_chief_starts_leaves_no_process(pool: None) -> None:
    early = asyncio.create_task(get_ready(WORK, max_processes=2))
    await _until(lambda: calculation_pool._pool is not None and bool(calculation_pool._pool.process_ids), "the chief starting")
    chief = _identity(_chief_pid())
    left = time.monotonic()
    early.cancel()
    with pytest.raises(asyncio.CancelledError):
        await early
    assert time.monotonic() - left < CANCEL_SECONDS and not _alive(chief)


# =============================================================================
# WHAT GOES WRONG
# =============================================================================


@pytest.mark.asyncio
async def test_a_helper_killed_loses_only_its_task_and_the_server_does_it(pool: None) -> None:
    names = ["a", "killer", "c", "d", "e"]
    answers = await run_tasks(WORK, [task(name, "die" if name == "killer" else "tell") for name in names], max_processes=3)
    told = {answer["name"]: answer["pid"] for answer in _read(answers)}
    assert _names(answers) == names
    assert told.pop("killer") == os.getpid(), "the lost task is the server's"
    assert os.getpid() not in told.values(), "and only that one"


@pytest.mark.asyncio
async def test_an_answer_is_packed_only_to_come_from_another_process(pool: None) -> None:
    names = ["killer", "b", "c", "d"]
    answers = await run_tasks(WORK, [task(name, "die" if name == "killer" else "tell", whole=True) for name in names], max_processes=3)
    assert [answer.name for answer in answers] == names
    assert [(answer.packed, answer.pid == os.getpid()) for answer in answers] == [(False, True)] + [(True, False)] * 3, "the server's own as it is"


@pytest.mark.asyncio
async def test_an_answer_that_cannot_be_packed_is_the_server_s(pool: None) -> None:
    with capture_logs() as lines:
        answers = await run_tasks(WORK, [task("a", "stay"), task("b")], max_processes=2)
    assert answers[0] is STAYS and _names(answers[1:]) == ["b"]
    assert [(line["log_level"], line["errors"]) for line in lines] == [("warning", ["TypeError"])]


@pytest.mark.asyncio
async def test_with_every_helper_killed_the_chief_does_the_tasks_nobody_took(pool: None) -> None:
    names = ["killer-1", "killer-2", "c", "d", "e", "f"]
    answers = await run_tasks(WORK, [task(name, "die" if name.startswith("killer") else "tell") for name in names], max_processes=3)
    told = {answer["name"]: answer["pid"] for answer in _read(answers)}
    assert _names(answers) == names
    assert {told.pop("killer-1"), told.pop("killer-2")} == {os.getpid()}
    assert os.getpid() not in told.values(), "the server did tasks that no helper had taken"


@pytest.mark.asyncio
async def test_a_chief_killed_leaves_every_task_to_the_server_and_no_process(pool: None, tmp_path: Path) -> None:
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "abc"], max_processes=3))
    working = await _working(tmp_path, 2)
    killed = _chief_pid()

    os.kill(killed, signal.SIGKILL)
    answers = await job

    assert _names(answers) == ["a", "b", "c"] and _pids(answers) == {os.getpid()}
    await _until(lambda: not any(_alive(process) for process in working), "the chief and its helpers gone")
    assert _pids(await run_tasks(WORK, [task("next")], max_processes=2)) == {_chief_pid()} != {killed}, "the next call has a new chief"


@pytest.mark.asyncio
async def test_a_chief_killed_while_it_waits_for_work_is_replaced_at_the_next_call(pool: None) -> None:
    await run_tasks(WORK, [task("a")], max_processes=2)
    killed = _identity(_chief_pid())
    os.kill(killed["pid"], signal.SIGKILL)
    await _until(lambda: not _alive(killed), "the idle chief gone")

    answers = await run_tasks(WORK, [task(name) for name in "bcd"], max_processes=3)

    assert _names(answers) == ["b", "c", "d"] and os.getpid() not in _pids(answers)
    assert {told["parent"] for told in _read(answers)} == {_chief_pid()} != {killed["pid"]}


@pytest.mark.asyncio
async def test_an_error_of_the_calculation_keeps_its_class(pool: None) -> None:
    with pytest.raises(TooMuch, match="wrong"):
        await run_tasks(WORK, [task("a"), task("wrong", "fail"), task("c")], max_processes=3)
    with pytest.raises(TooMuch, match="wrong"):
        await run_tasks(WORK, [task("wrong", "fail")], max_processes=2)
    with capture_logs() as lines, pytest.raises(AttributeError):
        await run_tasks(f"{WORK}-missing", [task("a")], max_processes=2)
    assert [(line["log_level"], line["error_type"]) for line in lines] == [("warning", "AttributeError")], "the chief's own error has its name in the log"


@pytest.mark.asyncio
async def test_an_answer_too_big_for_the_server_s_memory_is_let_go_before_the_server_computes_it(pool: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """The answers of a whole job arrive together, the server's own one at a time: it may have room for these alone. What
    had arrived of the first ones must be gone by then."""

    class Half(bytearray):
        """A bytearray that can be watched."""

    held: list[weakref.ref[Half]] = []

    def no_room(_: MessageReader) -> None:
        part = Half(1024)
        held.append(weakref.ref(part))
        raise MemoryError

    left: list[bool] = []
    computes = calculation_pool._compute_here

    def compute_here(function_path: str, one: bytes) -> bytes:
        left.append(held[0]() is not None)
        return computes(function_path, one)

    monkeypatch.setattr(calculation_pool, "_compute_here", compute_here)
    with monkeypatch.context() as short:
        short.setattr(spawn_worker.MessageReader, "read_part", no_room)
        answers = await run_tasks(WORK, [task(name) for name in "abc"], max_processes=3)

    assert _names(answers) == ["a", "b", "c"] and _pids(answers) == {os.getpid()}
    assert len(held) == 1 and left == [False] * 3
    assert _pids(await run_tasks(WORK, [task("next")], max_processes=2)) == {_chief_pid()}, "the next call has a new chief"


@pytest.mark.asyncio
async def test_an_answer_the_server_has_no_memory_to_open_is_let_go_and_computed_there(pool: None, monkeypatch: pytest.MonkeyPatch) -> None:
    held: list[int] = []
    in_a_thread = asyncio.to_thread

    async def to_thread(function: Callable[..., Any], *args: Any, **named: Any) -> Any:
        if function is calculation_pool._compute_here:  # when it is asked for, not when the thread gets to it: that depends on the machine
            held.append(tracemalloc.get_traced_memory()[0])
        return await in_a_thread(function, *args, **named)

    monkeypatch.setattr(asyncio, "to_thread", to_thread)
    tracemalloc.start()
    try:
        with capture_logs() as lines:
            answers = await run_tasks(WORK, [task("a"), task("b", "too-big", megabytes=32), task("c")], max_processes=3)
    finally:
        tracemalloc.stop()

    assert _names(answers) == ["a", "b", "c"]
    assert [answer["pid"] == os.getpid() for answer in _read(answers)] == [False, True, False], "the server computes that one alone"
    assert len(held) == 1 and held[0] < 16 * MB, "what had arrived of it was still there"
    assert [(line["log_level"], line.get("answers")) for line in lines] == [("info", None), ("warning", 1)]


# =============================================================================
# THE TIME
# =============================================================================


@pytest.mark.asyncio
async def test_when_its_time_is_up_a_job_gives_back_what_is_done_and_the_server_does_the_rest(pool: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Each helper ends the task it holds: nothing is computed twice."""
    monkeypatch.setattr(calculation_pool, "HAND_BACK_SECONDS", 3.0)
    asked = time.monotonic()
    names = [f"task-{place}" for place in range(8)]
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold" if place < 2 else "tell", folder=str(tmp_path)) for place, name in enumerate(names)], max_processes=3))
    *helpers, _chief = await _working(tmp_path, 2)
    assert time.monotonic() - asked < 3, "barrier: the helpers had begun before the time was up"
    await asyncio.sleep(asked + 4.5 - time.monotonic())
    (tmp_path / "go").touch()
    answers = _read(await job)

    assert [answer["name"] for answer in answers] == names
    assert {answer["pid"] for answer in answers[:2]} == {helper["pid"] for helper in helpers}, "the two in hand are not lost"
    assert {answer["pid"] for answer in answers[2:]} == {os.getpid()}, "nobody took another one, nor did the chief"


@pytest.mark.asyncio
async def test_a_chief_that_works_alone_keeps_to_the_time_too(pool: None, monkeypatch: pytest.MonkeyPatch) -> None:
    await run_tasks(WORK, [task("the chief is ready")], max_processes=2)
    monkeypatch.setattr(calculation_pool, "HAND_BACK_SECONDS", 1.0)
    answers = _read(await run_tasks(WORK, [task(name, "sleep", seconds=0.4) for name in "abcdef"], max_processes=2))
    by_chief = [answer["name"] for answer in answers if answer["pid"] == _chief_pid()]
    assert [answer["name"] for answer in answers] == list("abcdef")
    assert by_chief and by_chief == list("abc")[: len(by_chief)], "the first ones, and no more once the second had passed"
    assert {answer["pid"] for answer in answers} == {_chief_pid(), os.getpid()}


@pytest.mark.asyncio
@pytest.mark.parametrize("allowed", [pytest.param(2, id="the-chief-alone"), pytest.param(3, id="with-helpers")])
async def test_a_job_whose_time_was_up_while_the_chief_started_is_all_the_server_s(pool: None, monkeypatch: pytest.MonkeyPatch, allowed: int) -> None:
    monkeypatch.setattr(calculation_pool, "HAND_BACK_SECONDS", 0.05)
    answers = await run_tasks(WORK, [task(name) for name in "abc"], max_processes=allowed)
    assert _names(answers) == ["a", "b", "c"] and _pids(answers) == {os.getpid()}
    assert calculation_pool._pool is not None and calculation_pool._pool.process_ids, "barrier: a chief was asked, and is still there"


@pytest.mark.asyncio
async def test_a_call_still_in_line_when_its_time_is_up_asks_the_chief_nothing(pool: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "abc"], max_processes=3))
    *helpers, chief = await _working(tmp_path, 2)
    with capture_logs() as lines, monkeypatch.context() as short:
        short.setattr(calculation_pool, "HAND_BACK_SECONDS", 0.5)
        second = asyncio.create_task(run_tasks(WORK, [task(name) for name in "de"], max_processes=3))
        await _until(second.done, "the second call answered while the first one is at work")
    assert not first.done() and _names(await second) == ["d", "e"] and _pids(await second) == {os.getpid()}
    assert [(line["log_level"], line["error_type"]) for line in lines] == [("warning", "SpawnWorkerLateError")]

    (tmp_path / "go").touch()
    assert {helper["pid"] for helper in helpers} <= _pids(await first), "the first call lost nothing"
    assert _pids(await run_tasks(WORK, [task("next")], max_processes=2)) == {chief["pid"]}, "and the chief is free again"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "stuck_first",
    [pytest.param(lambda: run_tasks(WORK, [task("a")], max_processes=2), id="a-call"), pytest.param(lambda: get_ready(WORK, max_processes=2), id="an-early-start")],
)
async def test_two_stuck_chiefs_never_cost_a_call_twice(pool: None, monkeypatch: pytest.MonkeyPatch, stuck_first: Callable[[], Awaitable[object]]) -> None:
    """The first one is ended after 3 s, with the second call in line behind it: a chief of its own, stuck too, would take
    3 s more. With the real limits, the two together would last about as long as an export may."""

    def nothing_yet(_: MessageReader) -> None:
        time.sleep(0.05)

    monkeypatch.setattr(calculation_pool, "JOB_SECONDS", 3.0)
    monkeypatch.setattr(calculation_pool, "HAND_BACK_SECONDS", 2.0)
    monkeypatch.setattr(spawn_worker.MessageReader, "read_part", nothing_yet)
    first = asyncio.ensure_future(stuck_first())
    await _until(lambda: calculation_pool._pool is not None and bool(calculation_pool._pool.process_ids), "the first chief starting")
    asked = time.monotonic()
    assert _pids(await run_tasks(WORK, [task("b")], max_processes=2)) == {os.getpid()}
    assert time.monotonic() - asked < 4.5
    await first


@pytest.mark.asyncio
async def test_a_helper_that_never_ends_loses_only_its_task(pool: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(calculation_pool, "HAND_BACK_SECONDS", 3.0)
    monkeypatch.setattr(calculation_pool, "LET_GO_SECONDS", 1.0)
    names = [f"task-{place}" for place in range(8)]
    asked = time.monotonic()
    job = asyncio.create_task(run_tasks(WORK, [task(name, "tell" if place else "hold", folder=str(tmp_path)) for place, name in enumerate(names)], max_processes=3))
    stuck, chief = await _working(tmp_path, 1)
    answers = _read(await job)

    assert [answer["name"] for answer in answers] == names
    assert [answer["name"] for answer in answers if answer["pid"] == os.getpid()] == names[:1], "the seven that were done came back"
    assert not _alive(stuck) and _alive(chief)
    assert 3.5 < time.monotonic() - asked < 10, "after the time to end what it held, and long before the chief's own limit"


# =============================================================================
# WHO LEAVES
# =============================================================================


@pytest.mark.asyncio
async def test_a_cancelled_call_returns_at_once_and_leaves_no_process(pool: None, tmp_path: Path) -> None:
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "abc"], max_processes=3))
    working = await _working(tmp_path, 2)

    left = time.monotonic()
    job.cancel()
    with pytest.raises(asyncio.CancelledError):
        await job

    assert time.monotonic() - left < CANCEL_SECONDS
    assert not any(_alive(process) for process in working)


@pytest.mark.asyncio
async def test_a_call_cancelled_while_the_server_computes_returns_at_once(pool: None) -> None:
    job = asyncio.create_task(run_tasks(WORK, [task("slow", "sleep", seconds=3)], max_processes=1))
    await asyncio.sleep(0.1)
    left = time.monotonic()
    job.cancel()
    with pytest.raises(asyncio.CancelledError):
        await job
    assert time.monotonic() - left < CANCEL_SECONDS


@pytest.mark.asyncio
async def test_the_server_s_shutdown_ends_a_job_and_the_ones_in_line_and_computes_nothing_more(pool: None, tmp_path: Path) -> None:
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "abc"], max_processes=3))
    working = await _working(tmp_path, 2)
    in_line = asyncio.create_task(run_tasks(WORK, [task("waits")], max_processes=2))
    await _until(lambda: calculation_pool._pool is not None and calculation_pool._pool._pending == 2, "the second call in line")

    left = time.monotonic()
    await shutdown_calculation_pool()

    assert time.monotonic() - left < CANCEL_SECONDS
    assert not any(_alive(process) for process in working)
    for call in (job, in_line):
        with pytest.raises(SpawnWorkerCancelledError):
            await call


@pytest.mark.asyncio
async def test_an_idle_chief_leaves_after_its_time_and_the_next_call_starts_another(pool: None) -> None:
    await run_tasks(WORK, [task("a")], max_processes=2)
    first = _identity(_chief_pid())
    close_when_idle(0.1)
    assert _pids(await run_tasks(WORK, [task("b")], max_processes=2)) == {first["pid"]}, "barrier: the same chief, still ready"

    await _until(lambda: not _alive(first), "the idle chief gone")

    assert calculation_pool._pool is not None
    await _until(lambda: calculation_pool._pool.process_ids == (), "the pool without a process")
    assert _names(await run_tasks(WORK, [task("c")], max_processes=2)) == ["c"]
    with pytest.raises(ValueError, match="above zero"):
        close_when_idle(0)


# =============================================================================
# TWO CALLS
# =============================================================================


@pytest.mark.asyncio
async def test_a_second_call_waits_for_the_chief_and_each_has_its_own_answers(pool: None, tmp_path: Path) -> None:
    first = asyncio.create_task(run_tasks(WORK, [task(f"first-{place}", "hold", folder=str(tmp_path)) for place in range(3)], max_processes=3))
    working = await _working(tmp_path, 2)
    second = asyncio.create_task(run_tasks(WORK, [task(f"second-{place}") for place in range(4)], max_processes=3))
    await _until(lambda: calculation_pool._pool is not None and calculation_pool._pool._pending == 2, "the second call in line")
    chief = _chief_pid()
    assert psutil.Process(chief).children() and len(psutil.Process(chief).children()) == 2, "nothing started for the second call"

    (tmp_path / "go").touch()
    answers = await asyncio.gather(first, second)

    assert [_names(answer) for answer in answers] == [["first-0", "first-1", "first-2"], [f"second-{place}" for place in range(4)]]
    parents = {told["parent"] for answer in answers for told in _read(answer)}
    assert parents == {chief} == {working[-1]["pid"]}, "one chief for both"


@pytest.mark.asyncio
async def test_a_call_right_after_a_cancelled_one_starts_only_when_the_old_processes_are_gone(pool: None, tmp_path: Path) -> None:
    """A page closed while its export runs, then the export asked again."""
    closed = asyncio.create_task(run_tasks(WORK, [task(f"closed-{place}", "hold", folder=str(tmp_path)) for place in range(3)], max_processes=3))
    working = await _working(tmp_path, 2)
    closed.cancel()
    again = asyncio.create_task(run_tasks(WORK, [task(f"again-{place}") for place in range(4)], max_processes=3))
    started_with: list[bool] = []

    def new_chief() -> bool:
        pids = calculation_pool._pool.process_ids if calculation_pool._pool else ()
        if not pids or pids[0] == working[-1]["pid"]:
            return False
        started_with.append(any(_alive(process) for process in working))
        return True

    await _until(new_chief, "a new chief")
    answers = await again

    assert started_with == [False], "the new chief found processes of the old one"
    assert _names(answers) == [f"again-{place}" for place in range(4)]
    assert working[-1]["pid"] not in {told["parent"] for told in _read(answers)}
    with pytest.raises(asyncio.CancelledError):
        await closed


@pytest.mark.asyncio
async def test_with_the_line_full_the_server_computes_the_call(pool: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calculation_pool, "LINE", 0)
    first = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "abc"], max_processes=3))
    await _working(tmp_path, 2)
    assert _pids(await run_tasks(WORK, [task("second")], max_processes=3)) == {os.getpid()}
    (tmp_path / "go").touch()
    assert _names(await first) == ["a", "b", "c"]


# =============================================================================
# THE MEMORY
# =============================================================================


@pytest.mark.parametrize(
    ("free_mb", "cpus", "allowed", "chief_runs", "processes"),
    [
        pytest.param(5000, 8, 8, False, 8, id="room-for-all"),
        pytest.param(950, 8, 8, False, 3, id="room-for-two-helpers"),
        pytest.param(950, 8, 8, True, 5, id="a-chief-that-runs-is-already-counted"),
        pytest.param(949, 8, 8, False, 2, id="one-helper-is-no-better-than-the-chief-alone"),
        pytest.param(760, 8, 8, False, 2, id="the-chief-alone"),
        pytest.param(700, 8, 8, False, 1, id="not-even-the-chief"),
        pytest.param(0, 8, 8, True, 1, id="nothing-left"),
        pytest.param(None, 8, 8, False, 1, id="unknown"),
        pytest.param(5000, 1, 8, False, 1, id="one-cpu"),
        pytest.param(5000, 2, 8, False, 3, id="two-cpus-two-helpers-the-server-mostly-waits"),
        pytest.param(5000, 3, 8, False, 4, id="three-cpus"),
        pytest.param(5000, 64, 64, False, 8, id="never-more-than-the-limit"),
        pytest.param(5000, 8, 2, False, 2, id="the-caller-allows-two"),
    ],
)
def test_how_many_processes_work(monkeypatch: pytest.MonkeyPatch, free_mb: int | None, cpus: int, allowed: int, chief_runs: bool, processes: int) -> None:
    for name, size in (("RESERVE_BYTES", 500), ("CHIEF_BYTES", 250), ("HELPER_BYTES", 100)):
        monkeypatch.setattr(calculation_pool, name, size * MB)
    monkeypatch.setattr(calculation_pool, "PROCESS_LIMIT", 8)
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: cpus)
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: None if free_mb is None else free_mb * MB)
    monkeypatch.setattr(calculation_pool, "_chief_runs", lambda: chief_runs)
    assert calculation_pool._processes_now(allowed, 50) == processes


@pytest.mark.parametrize(
    ("usable", "siblings", "one_core"),
    [
        pytest.param({0, 1}, {0: "0-1\n", 1: "0-1\n"}, True, id="two-threads-of-one-core"),
        pytest.param({8, 0}, {0: "0,8\n", 8: "0,8\n"}, True, id="numbered-far-apart"),
        pytest.param({2, 3}, {0: "0-3\n", 2: "0-3\n", 3: "0-3\n"}, True, id="two-of-its-four-threads"),
        pytest.param({0, 2}, {0: "0-1\n", 2: "2-3\n"}, False, id="two-cores-one-thread-each"),
        pytest.param({0, 1, 2, 3}, {0: "0-1\n", 1: "0-1\n", 2: "2-3\n", 3: "2-3\n"}, False, id="two-whole-cores"),
        pytest.param({0, 1}, {0: "0\n", 1: "1\n"}, False, id="cores-of-one-thread"),
        pytest.param({0, 1}, {}, False, id="the-machine-does-not-say"),
        pytest.param({0, 1}, {0: "\n"}, False, id="empty"),
        pytest.param({0, 1}, {0: "0-1:2\n"}, False, id="not-a-list-of-cpus"),
        pytest.param({0, 1}, {0: "0-\n"}, False, id="cut-short"),
        pytest.param({0, 1}, {0: "4-5\n"}, False, id="another-core-s"),
    ],
)
def test_the_usable_cpus_are_one_core_only_when_the_machine_says_so(tmp_path: Path, usable: set[int], siblings: dict[int, str], one_core: bool) -> None:
    for cpu, text in siblings.items():
        (tmp_path / f"cpu{cpu}" / "topology").mkdir(parents=True)
        (tmp_path / f"cpu{cpu}" / "topology" / "thread_siblings_list").write_text(text)
    assert one_core_only(affinity=usable, cpu_root=tmp_path) is one_core


def test_never_more_helpers_than_tasks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: 8)
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    monkeypatch.setattr(calculation_pool, "PROCESS_LIMIT", 8)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: 64 * 1024 * MB)
    assert [calculation_pool._processes_now(8, tasks) for tasks in (1, 2, 3, 50)] == [2, 3, 4, 8]


@pytest.mark.asyncio
@pytest.mark.parametrize(("free_mb", "helpers"), [(2, 2), (1, 0), (0, 0)])
async def test_with_little_memory_fewer_helpers_work_and_no_answer_is_missing(pool: None, monkeypatch: pytest.MonkeyPatch, free_mb: int, helpers: int) -> None:
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: free_mb * MB)  # one MB each, as the fixture says
    names = [f"task-{place}" for place in range(8)]
    answers = await run_tasks(WORK, [task(name, "sleep", seconds=0.05) for name in names], max_processes=8)
    assert _names(answers) == names
    assert len(_pids(answers) - {_chief_pid()}) == helpers


@pytest.mark.asyncio
async def test_over_the_ceiling_half_way_the_chief_does_the_rest_alone(pool: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calculation_pool, "CEILING_BYTES", 1)
    names = [f"task-{place}" for place in range(12)]
    answers = await run_tasks(WORK, [task(name, "sleep", seconds=0.1) for name in names], max_processes=3)
    chief = _chief_pid()
    by_chief = [answer["name"] for answer in _read(answers) if answer["pid"] == chief]
    assert _names(answers) == names and os.getpid() not in _pids(answers)
    assert len(_pids(answers)) == 3, "barrier: two helpers had begun"
    assert len(by_chief) >= 6, "the helpers went on taking tasks over the ceiling"


@pytest.mark.asyncio
@pytest.mark.parametrize(("left_mb", "by_chief"), [pytest.param(49, 10, id="under-half-of-the-reserve"), pytest.param(50, 0, id="half-is-still-enough")])
async def test_with_the_memory_running_out_half_way_the_chief_does_the_rest_alone(pool: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, left_mb: int, by_chief: int) -> None:
    """Somebody else takes the memory while the helpers work: each ends the task it holds, and no other is handed out."""
    monkeypatch.setattr(calculation_pool, "RESERVE_BYTES", 100 * MB)
    signed = tmp_path / "signed"
    signed.mkdir()
    free = tmp_path / "memory_free_bytes"
    free.write_text(str(1000 * MB))
    await run_tasks(WORK, [task("chief", "read-from", folder=str(tmp_path), reading=free.name)], max_processes=2)

    names = [f"task-{place}" for place in range(12)]
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(signed)) if place < 2 else task(name) for place, name in enumerate(names)], max_processes=3))
    await _working(signed, 2)
    free.write_text(str(left_mb * MB))
    looks = tmp_path / f"{free.name}-read"
    if by_chief:
        await _until((tmp_path / "taken-back").exists, "the chief took the other tasks back")
    else:  # by the second look, it has done what it does after the first
        await _until(lambda: looks.read_text().split().count(str(left_mb * MB)) > 1, "the chief looked twice")
        assert not (tmp_path / "taken-back").exists()
    (signed / "go").touch()
    answers = _read(await job)

    assert [answer["name"] for answer in answers] == names
    assert sum(answer["pid"] == _chief_pid() for answer in answers) == by_chief
    assert os.getpid() not in {answer["pid"] for answer in answers}, "every task was done, the ones in hand too"


@pytest.mark.asyncio
async def test_without_a_measure_of_what_they_hold_no_helper_starts_and_the_log_says_so(pool: None, tmp_path: Path) -> None:
    """An old system does not give the figure the ceiling is checked with: helpers would have no ceiling at all."""
    (tmp_path / "memory_held_bytes").write_text("")
    await run_tasks(WORK, [task("chief", "read-from", folder=str(tmp_path), reading="memory_held_bytes")], max_processes=2)

    with capture_logs() as lines:
        answers = await run_tasks(WORK, [task(name) for name in "abcd"], max_processes=4)

    assert _names(answers) == ["a", "b", "c", "d"] and _pids(answers) == {_chief_pid()}
    assert [line["event"].startswith("Calculation not shared out: the memory it holds cannot be measured") for line in lines if line["log_level"] == "warning"] == [True]


@pytest.mark.asyncio
async def test_the_system_ends_the_helpers_first_then_the_chief_and_the_server_last(pool: None, tmp_path: Path) -> None:
    """``oom_score_adj``: what Linux adds to a process's size when it must end one for lack of memory; 1000 comes first."""

    def score(pid: int) -> int:
        return int(Path(f"/proc/{pid}/oom_score_adj").read_text())

    before = score(os.getpid())
    job = asyncio.create_task(run_tasks(WORK, [task(name, "hold", folder=str(tmp_path)) for name in "ab"], max_processes=3))
    *helpers, chief = await _working(tmp_path, 2)
    scores = [score(helper["pid"]) for helper in helpers], score(chief["pid"]), score(os.getpid())
    (tmp_path / "go").touch()
    await job

    # A server that starts above 900 keeps its chief there: nobody may lower its own
    assert scores == ([1000, 1000], max(900, before), before)


@pytest.mark.asyncio
async def test_the_chief_reads_the_memory_again_before_it_forks(pool: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # Room in the server's eyes; when the chief's turn comes, no machine has this much
    monkeypatch.setattr(calculation_pool, "HELPER_BYTES", 1 << 60)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: 1 << 62)
    answers = await run_tasks(WORK, [task(name) for name in "abcd"], max_processes=4)
    assert _names(answers) == ["a", "b", "c", "d"] and _pids(answers) == {_chief_pid()}


# =============================================================================
# THE LOG
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("processes", [2, 3], ids=["the-chief", "its-helpers"])
async def test_the_server_writes_the_lines_of_the_tasks_done_elsewhere_once_each(processes: int, pool: None, capfd: pytest.CaptureFixture[str]) -> None:
    """In its own log, for the request that asked. A task handed back leaves its lines there: the server writes them anew."""
    tasks = [task(name, "write-and-fail" if name == "b" else "write") for name in "abcd"]
    with capture_logs(processors=[structlog.contextvars.merge_contextvars]) as lines, structlog.contextvars.bound_contextvars(request_id="the-request"):
        answers = await run_tasks(WORK, tasks, max_processes=processes)

    assert _names(answers) == ["a", "b", "c", "d"] and [answer["pid"] == os.getpid() for answer in _read(answers)] == [False, True, False, False]
    *sent, done, by_server = lines
    assert [(line["event"], line.get("about")) for line in sent] == [said for name in "acd" for said in (("A line of a task", name), (f"a plain line of {name}", None))]
    assert {(line["log_level"], line["request_id"], line["worker"]) for line in sent} == {("warning", "the-request", "calculation")}
    assert {line["worker_logger"] for line in sent} == {"a.calculation", "a.library"} and all("worker_at" in line for line in sent if "about" in line)
    assert (done["event"], done["log_level"], done["unanswered"], done["errors"]) == ("Shared calculation done", "warning", 1, ["MemoryError"])
    assert (by_server["event"], by_server["about"], by_server.get("worker")) == ("A line of a task", "b", None)
    assert "a line of a task" not in "".join(capfd.readouterr()).lower(), "no other process writes them"


@pytest.mark.asyncio
async def test_the_log_says_how_many_and_how_long_never_what(pool: None, caplog: pytest.LogCaptureFixture, capfd: pytest.CaptureFixture[str]) -> None:
    with caplog.at_level("INFO"):
        await run_tasks(WORK, [task("a-secret-name"), task("another-secret-name")], max_processes=3)
        with pytest.raises(TooMuch):
            await run_tasks(WORK, [task("a-secret-error", "fail"), task("b")], max_processes=3)
    out, err = capfd.readouterr()
    written = "\n".join([caplog.text, out, err])
    assert "Shared calculation done" in written, "barrier: nothing was logged"
    assert "secret" not in written
