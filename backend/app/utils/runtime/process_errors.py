"""Errors that speak of the process, not of the data: no memory, no file, no thread or process left.

A calculation may turn any error into a piece of its answer: «this indicator failed». When another process computes for the
server, such an answer would say of the data what was true of that process alone, and the figures would change without a
word. So where the server can compute a task again (``platform/calculation_chief.py``), it runs inside
``process_errors_leave()``: these errors go through, and the task has no answer there.

Whoever catches every error of a calculation calls ``let_process_error_leave`` first. In the server it does nothing: there
is nobody else to ask, and the error is the answer.
"""

from __future__ import annotations

import contextlib
import errno
from collections.abc import Iterator
from contextvars import ContextVar

from backend.app.utils.runtime.errors import linked_errors

_ERROR_NUMBERS = frozenset({errno.ENOMEM, errno.EMFILE, errno.ENFILE, errno.EAGAIN})
#: In errors of a plain class, only the words tell: Python's for a thread, and TA-Lib's for the memory.
_WORDS = ("can't start new thread", "TA_ALLOC_ERR")

_leave: ContextVar[bool] = ContextVar("process_errors_leave", default=False)


@contextlib.contextmanager
def process_errors_leave() -> Iterator[None]:
    """In this block an error that speaks of the process is never made an answer."""
    token = _leave.set(True)
    try:
        yield
    finally:
        _leave.reset(token)


def let_process_error_leave(error: Exception) -> None:
    """Raise ``error`` again when it, or what caused it, speaks of the process, inside ``process_errors_leave()``."""
    if _leave.get() and any(_of_the_process(item) for item in linked_errors(error)):
        raise error


def _of_the_process(error: BaseException) -> bool:
    if isinstance(error, MemoryError):
        return True
    if isinstance(error, OSError):
        return error.errno in _ERROR_NUMBERS
    return any(words in str(error) for words in _WORDS)


__all__ = ["let_process_error_leave", "process_errors_leave"]
