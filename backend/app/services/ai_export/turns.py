"""One AI Export at a time in this process (EX-P5, release 1.5).

An export is one long Python calculation, and Python runs one calculation at a time: several exports together share the
same CPU and all end late, past the wait of the page that asked. In turn, the first ones end early and only one is in
memory. The turn is taken inside the request, so a waiting export counts as a request in flight (``sleep_wake/activity.py``)
and needs no job, state or endpoint of its own.

Requests start in their order. A place is freed at once by an export that ends, fails or is cancelled, and by a waiting
request whose page closed: that one never starts. Two limits keep the queue moving:

* ``MAX_BUILD_SECONDS`` for the export that has the turn. Past it the export is cancelled and its turn passes on, without
  waiting for it to stop. What it already gave to a worker thread cannot be stopped: that ends in the background, so for
  that while two calculations may run;
* ``MAX_WAIT_SECONDS`` for a waiting request, since behind a proxy the server may never learn that the page is gone.

Both are the 90 seconds the page waits (``AI_EXPORT_TIMEOUT_MS`` in ``frontend/src/lib/features/ai-export/aiExportClient.ts``):
past them nobody reads the answer. An export takes 10 to 20 seconds on the measured machines.
"""

from __future__ import annotations

import asyncio
import time
import weakref
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from backend.app.logging_config import get_logger

logger = get_logger(__name__)

MAX_BUILD_SECONDS = 90.0
MAX_WAIT_SECONDS = 90.0


class ExportClientLeftError(Exception):
    """The page that asked for the export closed while the request waited for its turn; nothing was built."""


class ExportTimedOutError(Exception):
    """The export did not end within ``MAX_BUILD_SECONDS``, or did not start within ``MAX_WAIT_SECONDS``."""


@dataclass
class _Turns:
    #: Granted in the order of arrival, whoever fails or leaves in between.
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    waiting: int = 0


#: One queue per event loop: an ``asyncio.Lock`` belongs to one loop. The app has a single one.
_turns: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, _Turns] = weakref.WeakKeyDictionary()


def _current() -> _Turns:
    return _turns.setdefault(asyncio.get_running_loop(), _Turns())


async def _wait_for_turn(turns: _Turns, before_wait: Callable[[], Awaitable[None]] | None, client_left: Callable[[], Awaitable[None]] | None) -> None:
    """Take the turn, or raise without it: the page closed, the wait was too long, the request was cancelled."""
    turn = asyncio.ensure_future(turns.lock.acquire())
    watched = {turn}
    turns.waiting += 1
    taken = False
    try:
        if before_wait is not None:
            await before_wait()
        left = None
        if client_left is not None:
            left = asyncio.ensure_future(client_left())
            watched.add(left)
        await asyncio.wait(watched, timeout=MAX_WAIT_SECONDS, return_when=asyncio.FIRST_COMPLETED)
        if left is not None and left.done():
            left.result()
            raise ExportClientLeftError
        if not turn.done():
            raise ExportTimedOutError(f"the export did not get its turn within {MAX_WAIT_SECONDS:g} s")
        taken = turn.result()
    finally:
        turns.waiting -= 1
        for task in watched:
            task.cancel()
        # The turn may have been granted in the same step the request gave up: it goes to the next one.
        if not taken:
            turn.add_done_callback(lambda done: turns.lock.release() if not done.cancelled() and done.exception() is None else None)


async def build_in_turn[T](
    build: Callable[[], Awaitable[T]],
    *,
    before_wait: Callable[[], Awaitable[None]] | None = None,
    client_left: Callable[[], Awaitable[None]] | None = None,
) -> T:
    """``await build()`` when no other export runs.

    ``before_wait`` runs only when the request must wait, with its place already taken: the caller gives back what it
    holds. ``client_left`` ends when the page that asked is gone; it is watched while waiting, not while building.
    Raises ``ExportClientLeftError`` or ``ExportTimedOutError``; what ``build`` raises goes through.
    """
    turns = _current()
    # A freed turn is still unlocked until the first waiting request resumes: whoever arrives in between waits too.
    if turns.lock.locked() or turns.waiting:
        asked = time.monotonic()
        await _wait_for_turn(turns, before_wait, client_left)
        logger.info("AI export waited for its turn", waited_s=round(time.monotonic() - asked, 1))
    else:
        await turns.lock.acquire()
    work = asyncio.ensure_future(build())
    try:
        await asyncio.wait({work}, timeout=MAX_BUILD_SECONDS)
    finally:
        turns.lock.release()
        in_time = work.done()
        if not in_time:
            # Too slow, or its request was cancelled. Only this request waits for it to stop: it still uses its session.
            work.cancel()
            await asyncio.gather(work, return_exceptions=True)
    if in_time:
        return work.result()
    raise ExportTimedOutError(f"the export did not end within {MAX_BUILD_SECONDS:g} s")
