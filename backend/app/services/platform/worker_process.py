"""The child's side of a spawned worker: load a handler, answer one request after another.

A leaf, on purpose: only the standard library. A worker that forks may have one thread of the operating system, and the
numeric libraries open theirs while they are being imported. So the process starts here, sets their limit, and only then
imports the handler. (The quantitative workers of ``risk/quant/spawn_worker.py`` start from their own package, which has
already imported them: they never fork.)
"""

from __future__ import annotations

import contextlib
import importlib
import multiprocessing
import os
import pickle
import resource
import sys
import time
import traceback
from collections.abc import Callable
from multiprocessing.connection import Connection
from pathlib import Path
from typing import Any, Protocol

#: The libraries that open one thread per CPU, each limited to one.
_THREAD_LIMITS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
#: What the system adds to the size of a worker its server owns, when it must end a process for lack of memory (0 … 1000).
_OWNED_WORKER_SCORE = 900
#: How much lower the CPU priority of such a worker is than its server's (``nice``, 0 … 19).
_OWNED_WORKER_NICE = 10
#: A message in a pipe: its length in this many bytes, then the message, never empty.
MESSAGE_HEADER_BYTES = 8
#: What a pipe holds at most: asking for more takes memory, and gives no more.
_PART_BYTES = 64 * 1024


class Requests(Protocol):
    """Where a worker takes its requests: a ``multiprocessing.Queue``, or a pipe through ``PipeRequests``."""

    def get(self) -> Any: ...


class MessageReader:
    """The messages of a pipe, a part at a time. Whoever reads waits for the pipe in its own way, and between two parts it can
    see that its time is up, or that nobody wants the message any more: a sender that stops half way holds nobody."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection
        self._data = bytearray()
        self._size: int | None = None

    def read_part(self) -> bytearray | None:
        """Take what the pipe holds: the message, when this part ends it. It waits only if the pipe is empty.
        ``EOFError`` once the sender is gone, with a message half read or without."""
        wanted = (MESSAGE_HEADER_BYTES if self._size is None else self._size) - len(self._data)
        part = os.read(self._connection.fileno(), min(wanted, _PART_BYTES))
        if not part:
            raise EOFError
        self._data += part
        if len(part) < wanted:
            return None
        whole, self._data = self._data, bytearray()
        if self._size is None:
            self._size = int.from_bytes(whole, "big")
            return None
        self._size = None
        return whole


def write_message(connection: Connection, *parts: bytes) -> None:
    """Send one message, joined from ``parts``; it returns once the other side has taken it all but what a pipe holds."""
    for part in (sum(map(len, parts)).to_bytes(MESSAGE_HEADER_BYTES, "big"), *parts):
        left = memoryview(part)
        while left:
            left = left[os.write(connection.fileno(), left) :]


class PipeRequests:
    """The requests of a worker that must not outlive its server.

    Only the server holds the other end of the pipe, so the pipe ends with it, however it ended: then ``get`` answers None,
    a worker's order to leave. (A ``multiprocessing.Queue`` cannot tell: the worker itself holds its writing end open.)
    """

    def __init__(self, connection: Connection) -> None:
        self._reader = MessageReader(connection)

    def get(self) -> Any:
        try:
            while (request := self._reader.read_part()) is None:
                pass
        except EOFError:
            return None
        return pickle.loads(request)


def server_gone_signal() -> int:
    """What becomes ready, in ``multiprocessing.connection.wait``, once the process that started this one is gone."""
    parent = multiprocessing.parent_process()
    if parent is None:
        raise RuntimeError("only a process started by multiprocessing has a server to watch")
    return parent.sentinel


def end_before_the_others(score: int) -> None:
    """With no memory left, Linux ends the process with the highest score: about its thousandths of the memory, plus this
    number. So a server that grew while its workers calculate outlives them. A process may only raise its own number."""
    with contextlib.suppress(OSError, ValueError):  # not Linux, or closed to it: the system chooses by size alone
        own = Path("/proc/self/oom_score_adj")
        own.write_text(str(max(score, int(own.read_text()))))


def give_way_to_the_others() -> None:
    """Take the CPU only when nobody else on the machine wants it; what this process starts later does the same.

    Twice, because Linux may share the CPU among the sessions first (``man 7 sched``, autogroup), and only then inside each
    one: there ``nice`` says nothing against a server of another session, and the session has a number of its own. So it
    is only for a process that has just opened its session: before that, it would slow its server down."""
    lowered = os.nice(_OWNED_WORKER_NICE)
    with contextlib.suppress(OSError):  # no such file, or somebody else wrote one a moment ago
        Path("/proc/self/autogroup").write_text(str(lowered))


def limit_numeric_threads() -> None:
    """One thread for the numeric libraries; only for those imported after this call."""
    for name in _THREAD_LIMITS:
        os.environ[name] = "1"


def peak_rss_bytes() -> int:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak if sys.platform == "darwin" else peak * 1024)


def resolve_handler(handler_path: str) -> Callable[..., Any]:
    module_name, separator, attribute_name = handler_path.partition(":")
    if not separator or not module_name or not attribute_name:
        raise ValueError(
            "worker handler path must use 'module:attribute'",
        )
    module = importlib.import_module(module_name)
    handler = getattr(module, attribute_name)
    if not callable(handler):
        raise TypeError(
            f"worker handler '{handler_path}' is not callable",
        )
    return handler


def serve(handler_path: str, requests: Requests, response_connection: Connection) -> None:
    """Answer the requests until None, or until the server no longer listens."""
    limit_numeric_threads()
    handler = resolve_handler(handler_path)
    try:
        while True:
            message = requests.get()
            if message is None:
                return
            job_id, payload = message
            started = time.perf_counter()
            try:
                result = handler(payload)
                response = pickle.dumps(
                    {
                        "job_id": job_id,
                        "ok": True,
                        "payload": result,
                        "worker_pid": os.getpid(),
                        "execution_seconds": (time.perf_counter() - started),
                        "peak_rss_bytes": peak_rss_bytes(),
                    }
                )
            except Exception as exc:
                response = pickle.dumps(
                    {
                        "job_id": job_id,
                        "ok": False,
                        "error_type": (f"{type(exc).__module__}." f"{type(exc).__qualname__}"),
                        "error_message": str(exc),
                        "traceback": traceback.format_exc(),
                        "worker_pid": os.getpid(),
                        "execution_seconds": (time.perf_counter() - started),
                        "peak_rss_bytes": peak_rss_bytes(),
                    }
                )
            write_message(response_connection, response)
    except (BrokenPipeError, EOFError, OSError):
        return
    finally:
        response_connection.close()


def owned_worker_main(handler_path: str, request_connection: Connection, response_connection: Connection) -> None:
    """The first function of a worker its server owns (``SpawnWorkerPool(owns_workers=True)``): a session, so a process
    group, of its own, which the server ends whole; it leaves when the server is gone, the system ends it before the
    server, and it gives way to whoever wants the CPU."""
    os.setsid()
    give_way_to_the_others()
    end_before_the_others(_OWNED_WORKER_SCORE)
    serve(handler_path, PipeRequests(request_connection), response_connection)


__all__ = [
    "MESSAGE_HEADER_BYTES",
    "MessageReader",
    "PipeRequests",
    "end_before_the_others",
    "give_way_to_the_others",
    "limit_numeric_threads",
    "owned_worker_main",
    "peak_rss_bytes",
    "resolve_handler",
    "serve",
    "server_gone_signal",
    "write_message",
]
