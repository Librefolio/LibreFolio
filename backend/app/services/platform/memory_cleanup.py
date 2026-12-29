"""How often Python stops to look for abandoned objects: less than it would by itself.

An object nobody uses any more is freed at once. The exception is a group of objects that hold each other: to find those,
Python stops the whole process and goes through the ones alive. With its own thresholds it does so whenever 2,000 more are
alive, and a calculation makes millions: a large part of its time goes there, in pauses every page waits for.

``make_cleanup_rarer`` is the last step of the server's start. A process the server starts is a new interpreter, with
Python's own thresholds: one that wants these asks for them (``clean_less_often``), as the chief of a shared calculation
does (``calculation_chief.py``), and the helpers it forks have them from it.

The thresholds are measured on Python 3.13. Another version may count and look in another way: measure again there.

Only the standard library and the log: a worker loads this module before the numeric libraries are limited to one thread.
"""

from __future__ import annotations

import gc
import time

from backend.app.logging_config import get_logger

logger = get_logger(__name__)

#: New objects still alive before the young ones are looked at; young looks before a middle one; middle looks before one at
#: everything. Python's own are 2,000, 10 and 10.
CLEANUP_THRESHOLDS = (100_000, 20, 100)


def clean_less_often() -> None:
    """The thresholds alone: for a process that sets its objects apart by itself, before it forks."""
    gc.set_threshold(*CLEANUP_THRESHOLDS)


def make_cleanup_rarer() -> None:
    """Clean once, then never look again at what the start leaves, and look less often at the rest.

    What is alive now (modules, schemas, catalogues) lives as long as the process: every look at it is wasted.
    """
    started = time.perf_counter()
    gc.collect()  # first: what is abandoned now would be set apart too, and stay for ever
    gc.freeze()
    clean_less_often()
    logger.info("Memory cleaning made rarer", objects_set_apart=gc.get_freeze_count(), milliseconds=round((time.perf_counter() - started) * 1000))
