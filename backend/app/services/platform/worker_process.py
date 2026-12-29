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
#: A request in a pipe: its length in this many bytes, then the request.
REQUEST_HEADER_BYTES = 8
_READ_BYTES = 1024 * 1024


class Requests(Protocol):
    """Where a worker takes its requests: a ``multiprocessing.Queue``, or a pipe through ``PipeRequests``."""

    def get(self) -> Any: ...


class PipeRequests:
    """The requests of a worker that must not outlive its server.

    Only the server holds the other end of the pipe, so the pipe ends with it, however it ended: then ``get`` answers None,
    a worker's order to leave. (A ``multiprocessing.Queue`` cannot tell: the worker itself holds its writing end open.)
    """

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self) -> Any:
        try:
            return pickle.loads(self._read(int.from_bytes(self._read(REQUEST_HEADER_BYTES), "big")))
        except EOFError:
            return None

    def _read(self, size: int) -> bytearray:
        data = bytearray()
        while len(data) < size:
            part = os.read(self._connection.fileno(), min(size - len(data), _READ_BYTES))
            if not part:
                raise EOFError
            data += part
        return data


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
                pickle.dumps(result)
                response = {
                    "job_id": job_id,
                    "ok": True,
                    "payload": result,
                    "worker_pid": os.getpid(),
                    "execution_seconds": (time.perf_counter() - started),
                    "peak_rss_bytes": peak_rss_bytes(),
                }
            except Exception as exc:
                response = {
                    "job_id": job_id,
                    "ok": False,
                    "error_type": (f"{type(exc).__module__}." f"{type(exc).__qualname__}"),
                    "error_message": str(exc),
                    "traceback": traceback.format_exc(),
                    "worker_pid": os.getpid(),
                    "execution_seconds": (time.perf_counter() - started),
                    "peak_rss_bytes": peak_rss_bytes(),
                }
            response_connection.send(response)
    except (BrokenPipeError, EOFError, OSError):
        return
    finally:
        response_connection.close()


def owned_worker_main(handler_path: str, request_connection: Connection, response_connection: Connection) -> None:
    """The first function of a worker its server owns (``SpawnWorkerPool(owns_workers=True)``): a session, so a process
    group, of its own, which the server ends whole; it leaves when the server is gone, and the system ends it before the
    server."""
    os.setsid()
    end_before_the_others(_OWNED_WORKER_SCORE)
    serve(handler_path, PipeRequests(request_connection), response_connection)


__all__ = [
    "REQUEST_HEADER_BYTES",
    "PipeRequests",
    "end_before_the_others",
    "limit_numeric_threads",
    "owned_worker_main",
    "peak_rss_bytes",
    "resolve_handler",
    "serve",
    "server_gone_signal",
]
