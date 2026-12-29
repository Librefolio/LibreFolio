"""Share a calculation out among processes, or do it in the server: the same answers either way.

``run_tasks`` takes the path of a function and one bytes per task, and gives the answers in the order of the tasks. How
many processes work is decided at each call: the fewest of what the caller allows, a fixed limit, the memory free at that
moment, and one helper per CPU, since the server mostly waits. With one CPU, or the threads of one core only, the server
is alone: more processes there take much more CPU for about the same time.

| Processes | Who works |
|---|---|
| 1 | the server, in a thread, one task at a time |
| 2 | one more process, the chief (``calculation_chief.py``) |
| 3 and more | the chief forks: one helper fewer than the processes |

- **It never fails because of a process.** What a helper or the chief does not deliver, or the server has no memory to
  receive or to open, the server computes. So an error of the calculation itself is always raised by the server, with its
  own class.
  The same when it takes long: after ``HAND_BACK_SECONDS`` the chief gives back what is done, and the server does the rest.
- **An error that only one process has never reaches an answer:** no memory, no file or no thread left there. A function
  that catches its own errors lets those leave (``utils/runtime/process_errors.py``).
- **Only what travels is packed.** The answer of another process comes packed and is opened here; one the server computed is
  kept as it is, so a calculation it does alone costs what it costs without this module.
- **The server writes the log**, the lines of a task done elsewhere too, for the request that asked, each one once.
- **One calculation at a time.** A second call waits for the chief, in line: never a second chief, never twice the memory.
  With the line full, or still in line after ``HAND_BACK_SECONDS``, it is computed in the server.
- **A call's time starts when it is made**, not when its turn comes: a chief that is stuck costs a call ``JOB_SECONDS`` at
  most, even one that waited for another stuck chief before.
- **A cancelled call returns at once**, and its processes are ended before the next call gets the chief.
- **The chief may start before the tasks are known**, while the caller still reads them: ``get_ready``.
- **It gives way.** The chief and its helpers have a lower CPU priority than the server: pages and imports go first.
- **Only on Linux.** Elsewhere, and where the machine does not say how much memory is free, the server does everything.

The chief stays ready after a job, for ``close_when_idle``. Tasks and answers travel in pipes only, never on disk.
"""

from __future__ import annotations

import asyncio
import logging
import pickle
import sys
import threading
import time
from collections.abc import Sequence
from typing import Any

from backend.app.logging_config import ChildLine, get_logger, write_child_line
from backend.app.services.platform.calculation_chief import CalculationJob, CalculationResult, helpers_that_fit
from backend.app.services.platform.memory_limits import memory_free_bytes
from backend.app.services.platform.worker_process import resolve_handler
from backend.app.services.risk.quant.spawn_worker import SpawnWorkerCancelledError, SpawnWorkerError, SpawnWorkerPool, SpawnWorkerRemoteError
from backend.app.services.tools.cpus import cpu_count_usable, one_core_only

logger = get_logger(__name__)

_MB = 1024 * 1024

# Measured on the AI Export, the one caller so far (EX-P7c).
#: The memory left to the rest of the server: never counted as free. Under half of it, a job at work hands out no more.
#: The server grows by up to 170 MB in its first export.
RESERVE_BYTES = 512 * _MB
#: The chief with its libraries, until it runs: then it is already part of the memory in use. 128 MB at work alone.
CHIEF_BYTES = 150 * _MB
#: What one helper adds to the chief it is a copy of: 48 MB at most.
HELPER_BYTES = 60 * _MB
#: The chief and its helpers together: over it, no more tasks are handed out. 290 MB with four helpers.
CEILING_BYTES = 500 * _MB
#: The processes of a job, the server included, whatever the caller allows: a fifth helper gains nothing.
PROCESS_LIMIT = 5
#: How long after a call, its wait in line included, the chief gives back what is done: the server does the rest. A call
#: still in line then asks the chief nothing.
HAND_BACK_SECONDS = 30.0
#: How long after that a helper may go on with the task in its hands: then it is ended, and what the others did goes back.
LET_GO_SECONDS = 5.0
#: A chief that has still not answered so long after a call, the wait in line and its own start included, is stuck: it is
#: ended, and the server does everything.
JOB_SECONDS = 40.0
#: How long the chief stays ready, until ``close_when_idle`` says otherwise. Starting it again costs 2 s of CPU and 1 s of
#: wait; keeping it, 105 MB.
IDLE_SECONDS = 15.0
#: The calls that may wait for the chief.
LINE = 32

_pool_lock = threading.Lock()
_pool: SpawnWorkerPool | None = None
_idle_seconds = IDLE_SECONDS


def _chief() -> SpawnWorkerPool:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = SpawnWorkerPool(
                name="calculation",
                handler_path="backend.app.services.platform.calculation_chief:lead",
                workers=1,
                queue_capacity=LINE,
                timeout_seconds=JOB_SECONDS,
                idle_timeout_seconds=_idle_seconds,
                owns_workers=True,
            )
        return _pool


def _chief_runs() -> bool:
    return _pool is not None and bool(_pool.process_ids)


def can_share_out() -> bool:
    """Whether another process could ever help here. The memory free at the moment is ``run_tasks``'s own question."""
    return sys.platform == "linux" and cpu_count_usable() > 1 and not one_core_only()


def _processes_now(allowed: int, tasks: int) -> int:
    """How many processes may work on this call, the server included. Reads the machine's files: off the event loop."""
    wanted = min(allowed, cpu_count_usable() + 1, PROCESS_LIMIT)
    if wanted < 2 or not can_share_out():
        return 1
    free = memory_free_bytes()
    if free is None:
        return 1
    room = free - RESERVE_BYTES - (0 if _chief_runs() else CHIEF_BYTES)
    if room < 0:
        return 1
    return 1 + max(1, helpers_that_fit(min(wanted - 1, tasks), room, helper_bytes=HELPER_BYTES))


def _compute_here(function_path: str, task: bytes) -> Any:
    return resolve_handler(function_path)(task)


def _open(packed: list[bytes | None], place: int) -> tuple[bool, Any]:
    """The answer at ``place``, and whether there was memory to open it. Its bytes leave the list here and end with this
    call, whatever happens: an error that left the thread would hold them while the server computes."""
    travelled, packed[place] = packed[place], None
    try:
        return True, pickle.loads(travelled)
    except MemoryError:
        return False, None


def _write_lines(lines: list[ChildLine]) -> None:
    for line in lines:
        write_child_line(line, worker="calculation")


async def _ask_the_chief(function_path: str, tasks: list[bytes], processes: int) -> list[bytes | None]:
    hand_back_at = time.monotonic() + HAND_BACK_SECONDS
    job = CalculationJob(
        function_path=function_path,
        tasks=tasks,
        helpers=processes - 1,
        reserve_bytes=RESERVE_BYTES,
        helper_bytes=HELPER_BYTES,
        ceiling_bytes=CEILING_BYTES,
        hand_back_at=hand_back_at,
        let_go_at=hand_back_at + LET_GO_SECONDS,
        log_level=logging.getLogger().getEffectiveLevel(),
    )
    started = time.monotonic()
    try:
        result: CalculationResult = (await _chief().submit(job, start_within=HAND_BACK_SECONDS)).payload
    except SpawnWorkerCancelledError:  # the server is stopping: nothing is computed any more
        raise
    except (SpawnWorkerError, OSError, MemoryError) as exc:
        failed = exc.remote_type.rpartition(".")[2] if isinstance(exc, SpawnWorkerRemoteError) else type(exc).__name__
        logger.warning("Shared calculation fell back to the server", error_type=failed, tasks=len(tasks), seconds=round(time.monotonic() - started, 2))
        return [None] * len(tasks)  # after a MemoryError too: the answers came all together, the server's own may still fit
    if result.lines:
        await asyncio.to_thread(_write_lines, result.lines)
    if not tasks:
        logger.info("Shared calculation ready to start", seconds=round(time.monotonic() - started, 2))
        return []
    logger.log(
        logging.WARNING if result.errors else logging.INFO,
        "Shared calculation done",
        tasks=len(tasks),
        helpers=result.helpers,
        unanswered=result.answers.count(None),
        seconds=round(time.monotonic() - started, 2),
        held_mb=None if result.held_bytes is None else result.held_bytes // _MB,
        over_ceiling=result.over_ceiling,
        memory_short=result.memory_short,
        out_of_time=result.out_of_time,
        errors=result.errors,
    )
    return result.answers


async def run_tasks(function_path: str, tasks: Sequence[bytes], *, max_processes: int) -> list[Any]:
    """The answers of ``function_path`` («module:function») to each task, in order.

    The function must depend on its task alone: it runs in any process, after any other task. Two things differ from one
    process to another, and may not reach its answer:

    - the order of a set of texts, which each interpreter draws at its start: sort it first;
    - the last digits of a numpy product of long vectors or large matrices (seen at 200,000 elements, not at 9,000), which
      depend on how many threads share it: the server has several, the chief and its helpers one.

    A caller's tests compute its real task in interpreters with another order, as ``test_price_asset_series.py`` does.

    An answer may be anything that ``pickle`` can carry; what it cannot is computed here every time, with a warning.

    ``max_processes`` counts the server too: 1 keeps everything here. An error of the function is raised as it is; the
    tasks after it are not computed here.
    """
    if max_processes < 1:
        raise ValueError("a calculation needs at least the server's own process")
    waiting = list(tasks)
    if not waiting:
        return []
    packed: list[bytes | None] = [None] * len(waiting)
    processes = await asyncio.to_thread(_processes_now, max_processes, len(waiting))
    if processes > 1:
        packed = list(await _ask_the_chief(function_path, waiting, processes))
    answers: list[Any] = []
    too_big = 0
    # One thread per task: a cancelled call leaves at most the task in progress behind
    for place, task in enumerate(waiting):
        if packed[place] is not None:
            fits, answer = await asyncio.to_thread(_open, packed, place)
            if fits:
                answers.append(answer)
                continue
            too_big += 1
        answers.append(await asyncio.to_thread(_compute_here, function_path, task))
    if too_big:
        logger.warning("Shared calculation answers did not fit in memory: computed again in the server", answers=too_big)
    return answers


async def get_ready(function_path: str, *, max_processes: int) -> None:
    """Start the chief now, with the libraries of ``function_path``, for a ``run_tasks`` whose tasks are still being read:
    that call finds it ready, or waits for the rest of its start. Nothing when a chief runs already, or when the call would
    stay in the server. Cancelling it ends the chief."""
    if not _chief_runs() and await asyncio.to_thread(_processes_now, max_processes, max_processes) > 1:
        await _ask_the_chief(function_path, [], 1)


def close_when_idle(seconds: float) -> None:
    """How long the chief stays ready after a job, from the end of the next one."""
    global _idle_seconds
    if seconds <= 0:
        raise ValueError("the chief stays ready for a time above zero")
    with _pool_lock:
        _idle_seconds = seconds
        if _pool is not None:
            _pool.idle_timeout_seconds = seconds


async def shutdown_calculation_pool() -> None:
    """End the chief, with the job it works on. A later call would start a new one."""
    global _pool
    with _pool_lock:
        pool, _pool = _pool, None
    if pool is not None:
        await pool.shutdown()


__all__ = ["can_share_out", "close_when_idle", "get_ready", "run_tasks", "shutdown_calculation_pool"]
