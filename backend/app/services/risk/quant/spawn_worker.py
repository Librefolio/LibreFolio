"""Lazy persistent spawn workers for native quantitative engines.

``SpawnWorkerPool(owns_workers=True)`` is for a worker that forks helpers of its own (``platform/calculation_pool.py``).
The server then owns the worker and all its processes: it ends them at once when a job is cancelled, always all together,
and they leave by themselves when the server is gone. Off by default: the quantitative pools run as they always did.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import multiprocessing
import os
import pickle
import queue
import select
import threading
import time
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from backend.app.services.platform.worker_process import MESSAGE_HEADER_BYTES, MessageReader, owned_worker_main, serve

if TYPE_CHECKING:
    from backend.app.services.tools.process_tree import OwnedProcessTree

#: How long an owned worker's process group may take to end, once told; and how often a wait looks at the caller.
_GROUP_END_SECONDS = 3.0
_LOOK_SECONDS = 0.1
_WRITE_BYTES = 64 * 1024

logger = logging.getLogger(__name__)


class SpawnWorkerError(RuntimeError):
    """Base failure raised by the spawned quantitative boundary."""


class SpawnWorkerQueueFullError(SpawnWorkerError):
    """The bounded pool has no capacity for another job."""


class SpawnWorkerLateError(SpawnWorkerError):
    """The job's turn did not come within the time its caller gave it: no worker saw it."""


class SpawnWorkerTimeoutError(SpawnWorkerError):
    """A native job exceeded its hard execution timeout."""


class SpawnWorkerCrashedError(SpawnWorkerError):
    """The child process exited before returning a result."""


class SpawnWorkerCancelledError(SpawnWorkerError):
    """The job was ended before its answer: its caller left (with ``owns_workers`` alone), or the pool closed before its worker started."""


class SpawnWorkerRemoteError(SpawnWorkerError):
    """The child handler raised a serialized exception."""

    def __init__(
        self,
        message: str,
        *,
        remote_type: str,
        remote_traceback: str,
    ) -> None:
        super().__init__(message)
        self.remote_type = remote_type
        self.remote_traceback = remote_traceback


@dataclass(frozen=True, slots=True)
class SpawnWorkerResult:
    """One child result plus process-boundary timings."""

    payload: Any
    worker_pid: int
    cold_start: bool
    queue_wait_seconds: float
    execution_seconds: float
    round_trip_seconds: float
    peak_rss_bytes: int


def _worker_main(
    handler_path: str,
    request_queue,
    response_connection,
) -> None:
    """A quantitative worker: this module's package, and the libraries it opens threads for, are loaded before it."""
    serve(handler_path, request_queue, response_connection)


class _WorkerLane:
    def __init__(
        self,
        *,
        context,
        pool_name: str,
        lane_index: int,
        handler_path: str,
    ) -> None:
        self._context = context
        self._pool_name = pool_name
        self._lane_index = lane_index
        self._handler_path = handler_path
        self._process = None
        self._request_queue = None
        self._response_connection = None
        self._jobs_completed = 0
        #: Held by whoever starts or ends the worker: a job whose worker died and the pool's shutdown may both end it.
        self._turn = threading.Lock()
        self._closed = False

    @property
    def process_id(self) -> int | None:
        if self._process is None:
            return None
        return self._process.pid

    def _start(self) -> None:
        if self._process is not None and self._process.is_alive():
            return
        self._close_channels()
        self._request_queue = self._context.Queue(maxsize=1)
        parent_response, child_response = self._context.Pipe(
            duplex=False,
        )
        self._response_connection = parent_response
        self._process = self._context.Process(
            target=_worker_main,
            args=(
                self._handler_path,
                self._request_queue,
                child_response,
            ),
            name=(f"{self._pool_name}-" f"{self._lane_index + 1}"),
            daemon=True,
        )
        try:
            self._process.start()
        except BaseException:
            child_response.close()
            self._process = None
            self._close_channels()
            raise
        child_response.close()
        self._jobs_completed = 0

    def _send_request(self, message: tuple[str, Any], *, timeout_seconds: float) -> None:
        self._request_queue.put(message, timeout=min(1.0, timeout_seconds))

    def _wait_response(
        self,
        *,
        job_id: str,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout_seconds
        reader = MessageReader(self._response_connection)
        while True:
            process = self._process
            if process is None:
                raise SpawnWorkerCrashedError(
                    f"{self._pool_name} worker is not running",
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SpawnWorkerTimeoutError(
                    f"{self._pool_name} job exceeded " f"{timeout_seconds:g}s",
                )
            try:
                if not self._response_connection.poll(
                    min(0.1, remaining),
                ):
                    if not process.is_alive():
                        raise SpawnWorkerCrashedError(
                            f"{self._pool_name} worker exited " f"with code {process.exitcode}",
                        )
                    continue
                answer = reader.read_part()
            except SpawnWorkerCrashedError:
                raise
            except (EOFError, OSError) as exc:
                if not process.is_alive():
                    raise SpawnWorkerCrashedError(
                        f"{self._pool_name} worker exited " f"with code {process.exitcode}",
                    ) from exc
                raise SpawnWorkerCrashedError(
                    f"{self._pool_name} response channel failed",
                ) from exc
            if answer is not None:  # or the rest of it has the same time to arrive
                return self._response(answer, job_id)

    def _response(self, answer: bytearray, job_id: str) -> dict[str, Any]:
        response = pickle.loads(answer)
        if response.get("job_id") != job_id:
            raise SpawnWorkerCrashedError(
                f"{self._pool_name} returned a mismatched job",
            )
        return response

    def run(
        self,
        payload: Any,
        *,
        timeout_seconds: float,
        queue_wait_seconds: float,
    ) -> SpawnWorkerResult:
        pickle.dumps(payload)
        with self._turn:
            if self._closed:
                raise SpawnWorkerCancelledError(f"{self._pool_name} pool is closed")
            self._start()
            process = self._process
        job_id = uuid.uuid4().hex
        cold_start = self._jobs_completed == 0
        round_trip_started = time.perf_counter()
        try:
            self._send_request(
                (job_id, payload),
                timeout_seconds=timeout_seconds,
            )
            response = self._wait_response(
                job_id=job_id,
                timeout_seconds=timeout_seconds,
            )
        except Exception as exc:
            if isinstance(exc, MemoryError):
                exc.__traceback__ = None  # its frames hold the part of the answer that had arrived
            ended_by_another = self._process is not process
            self.stop()
            if ended_by_another and not isinstance(exc, SpawnWorkerError):  # the job was looking at a worker just closed
                raise SpawnWorkerCrashedError(f"{self._pool_name} worker was stopped during its job") from exc
            raise
        if not response["ok"]:
            self.stop()
            raise SpawnWorkerRemoteError(
                response["error_message"],
                remote_type=response["error_type"],
                remote_traceback=response["traceback"],
            )
        self._jobs_completed += 1
        return SpawnWorkerResult(
            payload=response["payload"],
            worker_pid=response["worker_pid"],
            cold_start=cold_start,
            queue_wait_seconds=queue_wait_seconds,
            execution_seconds=response["execution_seconds"],
            round_trip_seconds=(time.perf_counter() - round_trip_started),
            peak_rss_bytes=response["peak_rss_bytes"],
        )

    def stop(self) -> None:
        """End the worker. Whoever comes second waits for the first, and finds nothing left to end."""
        with self._turn:
            process = self._process
            if process is not None:
                if process.is_alive():
                    try:
                        self._request_queue.put_nowait(None)
                    except (queue.Full, ValueError, OSError):
                        pass
                    process.join(timeout=1.0)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=2.0)
                if process.is_alive():
                    process.kill()
                    process.join(timeout=1.0)
                self._process = None  # before it is closed: see ``run``
                if not process.is_alive():
                    process.close()
            self._jobs_completed = 0
            self._close_channels()

    def close(self) -> None:
        """End the worker for good: a job in line, or one that was about to start its worker, starts none."""
        self._closed = True
        self.stop()

    def _close_channels(self) -> None:
        if self._request_queue is not None:
            try:
                self._request_queue.close()
                self._request_queue.join_thread()
            except (ValueError, OSError):
                pass
        if self._response_connection is not None:
            try:
                self._response_connection.close()
            except OSError:
                pass
        self._request_queue = None
        self._response_connection = None


class _OwnedLane(_WorkerLane):
    """A worker with its helpers, as one process group its server owns.

    - **The worker ends at once** when its job is cancelled, runs out of time or crashes, and its whole group with it. One
      that is not working is told nothing: its requests end, and it leaves.
    - **A pipe carries the requests**, not a ``multiprocessing.Queue``. The queue writes from a thread that waits for ever
      if the worker is ended before it read a long request, because the server keeps the reading end open too.
    - **Never two workers.** A group that could not be ended stays here, and the next job tries again before it starts one.
    """

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self._tree: OwnedProcessTree | None = None
        self._process_id: int | None = None
        self._cancelled = threading.Event()
        self._deadline = 0.0
        self._working = False
        #: Held by the thread that runs a job: whoever closes the lane waits for it.
        self._busy = threading.Lock()

    @property
    def process_id(self) -> int | None:
        return self._process_id

    def expect_job(self) -> None:
        """A new job's own cancellation: a late cancel of the one before never reaches it."""
        self._cancelled = threading.Event()

    def cancel(self) -> None:
        self._cancelled.set()

    def run(self, payload: Any, *, timeout_seconds: float, queue_wait_seconds: float) -> SpawnWorkerResult:
        with self._busy:
            self._deadline = time.monotonic() + timeout_seconds
            return super().run(payload, timeout_seconds=timeout_seconds, queue_wait_seconds=queue_wait_seconds)

    def close(self) -> None:
        self._closed = True
        self.cancel()
        with self._busy:
            self.stop()

    def _start(self) -> None:
        # Deferred: the schemas of the Tools, which the quantitative workers' own processes must not load
        from backend.app.services.tools.process_tree import OwnedProcessTree  # noqa: PLC0415

        if self._cancelled.is_set():
            raise SpawnWorkerCancelledError(f"{self._pool_name} job was cancelled")
        if self._tree is not None:
            if self._response_connection is not None and self._process.is_alive():
                return
            self.stop()
            if self._tree is not None:
                raise SpawnWorkerCrashedError(f"{self._pool_name} worker is still ending")
        worker_requests, self._request_queue = self._context.Pipe(duplex=False)
        self._response_connection, worker_responses = self._context.Pipe(duplex=False)
        process = self._context.Process(
            target=owned_worker_main,
            args=(self._handler_path, worker_requests, worker_responses),
            name=f"{self._pool_name}-{self._lane_index + 1}",
            daemon=True,
        )
        try:
            process.start()
        except BaseException:
            self._close_channels()
            raise
        finally:
            # The worker's ends live in the worker alone, so each side sees the other one go
            worker_requests.close()
            worker_responses.close()
        os.set_blocking(self._request_queue.fileno(), False)
        self._process, self._process_id = process, process.pid
        self._tree = OwnedProcessTree(process)
        self._tree.bind_started_process()
        self._jobs_completed = 0

    def _look(self) -> None:
        """Between two waits: is anybody still waiting for the answer?"""
        if self._cancelled.is_set():
            raise SpawnWorkerCancelledError(f"{self._pool_name} job was cancelled")
        if time.monotonic() >= self._deadline:
            raise SpawnWorkerTimeoutError(f"{self._pool_name} job exceeded its time")

    def _send_request(self, message: tuple[str, Any], *, timeout_seconds: float) -> None:
        self._working = True
        request = pickle.dumps(message)
        channel = self._request_queue.fileno()
        room = select.poll()
        room.register(channel, select.POLLOUT)
        for part in (len(request).to_bytes(MESSAGE_HEADER_BYTES, "big"), request):
            left = memoryview(part)
            while left:
                self._look()
                if room.poll(_LOOK_SECONDS * 1000):
                    try:
                        left = left[os.write(channel, left[:_WRITE_BYTES]) :]
                    except BlockingIOError:
                        continue
                    except OSError as exc:
                        raise SpawnWorkerCrashedError(f"{self._pool_name} worker exited before its request") from exc

    def _wait_response(self, *, job_id: str, timeout_seconds: float) -> dict[str, Any]:
        reader = MessageReader(self._response_connection)
        while True:
            self._look()
            self._adopt_group()
            try:
                if not self._response_connection.poll(_LOOK_SECONDS):
                    continue
                answer = reader.read_part()
            except (EOFError, OSError) as exc:
                # Read from the pipe, never from ``is_alive()``: asking collects the process, and with it the proof that
                # the group is ours
                raise SpawnWorkerCrashedError(f"{self._pool_name} worker exited before its answer") from exc
            if answer is not None:
                response = self._response(answer, job_id)
                self._working = False
                return response

    def _adopt_group(self) -> None:
        """The worker leads its group as soon as it runs; the tree then ends the group, not only the processes it saw."""
        tree = self._tree
        if tree is None or tree.root is None or tree.group_id is not None:
            return
        with contextlib.suppress(ProcessLookupError, ValueError):
            tree.confirm_session(pid=tree.root.pid, group_id=os.getpgid(tree.root.pid), created_at=tree.root.created_at)

    def stop(self) -> None:
        tree = self._tree
        if tree is not None:
            self._adopt_group()
        self._close_channels()
        if tree is None:
            return
        if not self._working and not tree.closed:
            self._process.join(timeout=1.0)
        if not tree.cleanup(time.monotonic() + _GROUP_END_SECONDS):
            logger.warning("%s worker group is still running", self._pool_name)
            return
        self._tree = self._process = self._process_id = None
        self._jobs_completed = 0
        self._working = False

    def _close_channels(self) -> None:
        for connection in (self._request_queue, self._response_connection):
            if connection is not None:
                with contextlib.suppress(OSError):
                    connection.close()
        self._request_queue = None
        self._response_connection = None


async def _settled(work: asyncio.Task[Any]) -> None:
    """Wait for a lane's thread to its end, however often the caller is cancelled meanwhile: only then is the lane free."""
    while not work.done():
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.wait({work})
    if not work.cancelled():
        work.exception()  # looked at: an ended job's error is nobody's any more


class SpawnWorkerPool:
    """Bounded lazy pool of persistent independent spawn workers."""

    def __init__(
        self,
        *,
        name: str,
        handler_path: str,
        workers: int,
        queue_capacity: int,
        timeout_seconds: float,
        idle_timeout_seconds: float = 0.0,
        owns_workers: bool = False,
    ) -> None:
        if workers < 1:
            raise ValueError("spawn worker count must be positive")
        if queue_capacity < 0:
            raise ValueError(
                "spawn worker queue capacity cannot be negative",
            )
        if timeout_seconds <= 0:
            raise ValueError(
                "spawn worker timeout must be positive",
            )
        if idle_timeout_seconds < 0:
            raise ValueError(
                "spawn worker idle timeout cannot be negative",
            )
        self.name = name
        self.handler_path = handler_path
        self.workers = workers
        self.queue_capacity = queue_capacity
        self.timeout_seconds = timeout_seconds
        self.idle_timeout_seconds = idle_timeout_seconds
        self.owns_workers = owns_workers
        lane_type = _OwnedLane if owns_workers else _WorkerLane
        context = multiprocessing.get_context("spawn")
        self._lanes = [
            lane_type(
                context=context,
                pool_name=name,
                lane_index=index,
                handler_path=handler_path,
            )
            for index in range(workers)
        ]
        self._available: asyncio.Queue[int] = asyncio.Queue(
            maxsize=workers,
        )
        for index in range(workers):
            self._available.put_nowait(index)
        self._state_lock = asyncio.Lock()
        self._pending = 0
        self._closed = False
        self._idle_generation = 0
        self._idle_task: asyncio.Task[None] | None = None

    @property
    def process_ids(self) -> tuple[int, ...]:
        return tuple(process_id for lane in self._lanes if (process_id := lane.process_id) is not None)

    async def submit(self, payload: Any, *, start_within: float | None = None) -> SpawnWorkerResult:
        """The worker's answer to ``payload``.

        The pool's time for a job starts with its turn. ``start_within`` is for a caller whose own time counts the wait in
        line too: a job still in line after so many seconds leaves it, and one whose turn came has the rest of the pool's
        time."""
        if start_within is not None and start_within >= self.timeout_seconds:
            raise ValueError("a job must get its turn before its time is over")
        queued_at = time.perf_counter()
        async with self._state_lock:
            if self._closed:
                raise SpawnWorkerError(
                    f"{self.name} pool is closed",
                )
            self._cancel_idle_reap()
            capacity = self.workers + self.queue_capacity
            if self._pending >= capacity:
                raise SpawnWorkerQueueFullError(
                    f"{self.name} queue is full",
                )
            self._pending += 1
        lane_index: int | None = None
        try:
            try:
                lane_index = await asyncio.wait_for(self._available.get(), start_within)
            except TimeoutError as exc:
                raise SpawnWorkerLateError(f"{self.name} job was still in line after {start_within:g}s") from exc
            queue_wait_seconds = time.perf_counter() - queued_at
            if self.owns_workers:
                self._lanes[lane_index].expect_job()
            worker_task = asyncio.create_task(
                asyncio.to_thread(
                    self._lanes[lane_index].run,
                    payload,
                    timeout_seconds=self.timeout_seconds if start_within is None else self.timeout_seconds - queue_wait_seconds,
                    queue_wait_seconds=queue_wait_seconds,
                ),
            )
            try:
                return await asyncio.shield(worker_task)
            except asyncio.CancelledError:
                if self.owns_workers:
                    self._lanes[lane_index].cancel()
                    await _settled(worker_task)
                else:
                    await asyncio.shield(worker_task)
                raise
        finally:
            if lane_index is not None:
                self._available.put_nowait(lane_index)
            async with self._state_lock:
                self._pending -= 1
                if self._pending == 0:
                    self._schedule_idle_reap()

    async def shutdown(self) -> None:
        idle_task: asyncio.Task[None] | None
        async with self._state_lock:
            if self._closed:
                return
            self._closed = True
            self._idle_generation += 1
            idle_task = self._idle_task
            self._idle_task = None
            if idle_task is not None and not idle_task.done():
                idle_task.cancel()
        if idle_task is not None:
            await asyncio.gather(idle_task, return_exceptions=True)
        await asyncio.gather(*(asyncio.to_thread(lane.close) for lane in self._lanes))

    def _cancel_idle_reap(self) -> None:
        self._idle_generation += 1
        task = self._idle_task
        self._idle_task = None
        if task is not None and not task.done():
            task.cancel()

    def _schedule_idle_reap(self) -> None:
        if self.idle_timeout_seconds <= 0 or self._closed or not self.process_ids:
            return
        self._idle_generation += 1
        generation = self._idle_generation
        task = asyncio.create_task(
            self._reap_after_idle(generation),
            name=f"{self.name}-idle-reaper",
        )
        self._idle_task = task
        task.add_done_callback(self._idle_reap_done)

    def _idle_reap_done(self, task: asyncio.Task[None]) -> None:
        if self._idle_task is task:
            self._idle_task = None
        if task.cancelled():
            return
        exception = task.exception()
        if exception is not None:
            logger.error(
                "%s idle reaper failed",
                self.name,
                exc_info=exception,
            )

    async def _reap_after_idle(self, generation: int) -> None:
        await asyncio.sleep(self.idle_timeout_seconds)
        async with self._state_lock:
            if self._closed or self._pending != 0 or generation != self._idle_generation:
                return
            self._idle_task = None
            await asyncio.gather(*(asyncio.to_thread(lane.stop) for lane in self._lanes))


__all__ = [
    "SpawnWorkerCancelledError",
    "SpawnWorkerCrashedError",
    "SpawnWorkerError",
    "SpawnWorkerLateError",
    "SpawnWorkerPool",
    "SpawnWorkerQueueFullError",
    "SpawnWorkerRemoteError",
    "SpawnWorkerResult",
    "SpawnWorkerTimeoutError",
]
