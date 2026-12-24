"""How often a user may download their data: one export at a time, and one every five minutes.

An export reads the user's whole ledger and every file they uploaded. The five minutes run from the last export that
**succeeded**: one that broke, or that the user stopped, can be asked again at once. They are real time: the minutes the
machine slept count. The counts live in this process: with N worker processes they are N times as many, and a restart
forgets them.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Optional

from backend.app.utils.runtime.rate_window import SlidingWindowLimiter

#: The time between two successful exports of one user.
EXPORT_WINDOW_SECONDS = 300
#: What «try again in» says while an export runs: nobody knows when it ends.
RUNNING_RETRY_SECONDS = 30

RefusalReason = Literal["running", "recent"]


@dataclass(frozen=True)
class ExportAvailability:
    """Whether an export may start now; when it may not, why and after how many whole seconds to try again."""

    available: bool
    retry_after: int = 0
    reason: Optional[RefusalReason] = None


class ExportLease:
    """The place one running export holds; ``release`` gives it back, once however often it is called."""

    def __init__(self, gate: ExportGate, user_id: int) -> None:
        self._gate = gate
        self._user_id = user_id
        self._released = False

    def release(self, *, succeeded: bool = False) -> None:
        if not self._released:
            self._released = True
            self._gate._leave(self._user_id, succeeded=succeeded)  # noqa: SLF001 — the lease is the gate's own other half


class ExportGate:
    """Which users are exporting now, and who did in the last five minutes. Thread-safe."""

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._recent = SlidingWindowLimiter(1, EXPORT_WINDOW_SECONDS, clock=clock)
        self._running: set[int] = set()
        self._lock = threading.Lock()

    def _availability(self, user_id: int) -> ExportAvailability:
        if user_id in self._running:
            return ExportAvailability(available=False, retry_after=RUNNING_RETRY_SECONDS, reason="running")
        decision = self._recent.peek(user_id)
        if not decision.allowed:
            return ExportAvailability(available=False, retry_after=max(1, math.ceil(decision.retry_after)), reason="recent")
        return ExportAvailability(available=True)

    def availability(self, user_id: int) -> ExportAvailability:
        """The answer ``enter`` would give now."""
        with self._lock:
            return self._availability(user_id)

    def enter(self, user_id: int) -> tuple[ExportAvailability, Optional[ExportLease]]:
        """Take the user's place: the lease when an export may start, ``None`` when it may not."""
        with self._lock:
            availability = self._availability(user_id)
            if not availability.available:
                return availability, None
            self._running.add(user_id)
            return availability, ExportLease(self, user_id)

    def _leave(self, user_id: int, *, succeeded: bool) -> None:
        with self._lock:
            self._running.discard(user_id)
            if succeeded:
                self._recent.hit(user_id)


#: The gate of this process.
export_gate = ExportGate()
