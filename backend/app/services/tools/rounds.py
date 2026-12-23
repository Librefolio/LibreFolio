"""The supervisor's record of a calculation that may pause between two rounds (lot PN-P2 of release 1.5).

A round ends with a whole result. The supervisor shows it, keeps the calculation alive and waits: whoever decides first
ends the pause, with «go on» or with a reason to close. From the first round on there is an answer to give, so whatever
closes the calculation later, its last shown result is the result.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from backend.app.schemas.tools import ToolClosedReason, ToolComputeClosed, ToolComputeRound, ToolItemMetrics

type PauseDecision = Literal["continue"] | ToolClosedReason


@dataclass(slots=True)
class ToolRoundsChannel:
    """Who can answer a paused calculation: the streaming route. The executor hands it the rounds and the closing, in the
    event loop of ``compute``, and moves ``deadline``, until when the stream may stay open, at every pause and round."""

    listener: Callable[[ToolComputeRound | ToolComputeClosed], None]
    deadline: float


@dataclass(frozen=True, slots=True)
class RoundLimits:
    """What a round and a pause may take, from the operation's effective policy and the platform's."""

    soft_timeout_ms: int
    job_timeout_ms: int
    output_reserve_ms: int
    answer_timeout_ms: int
    memory_bytes: int

    def next_deadlines(self, now: float) -> tuple[float, float]:
        """The soft and hard deadlines of a round that starts now, as ``ToolExecutor._start_job`` sets the first one's."""
        hard = now + self.job_timeout_ms / 1000
        return min(now + self.soft_timeout_ms / 1000, hard - self.output_reserve_ms / 1000), hard


@dataclass(slots=True)
class JobRounds:
    """One job's rounds. The I/O owner's thread opens the pauses and carries out what is decided; the event loop (an answer,
    another calculation) only decides, once per pause: the first decision stands, the others have no effect."""

    limits: RoundLimits
    #: Called by the I/O owner's thread; both hand over to the event loop.
    on_round: Callable[[object, ToolItemMetrics, float], None]
    on_resumed: Callable[[float], None]
    count: int = 0
    shown: object = None
    #: When the pause in progress began and until when it waits; None while the calculation searches, or has ended.
    paused_since: float | None = None
    answer_deadline: float = 0.0
    #: Set once: the calculation searches no more.
    closed: ToolClosedReason | None = None
    decided: threading.Event = field(default_factory=threading.Event)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def paused(self) -> bool:
        return self.paused_since is not None

    @property
    def resting(self) -> bool:
        """Paused, or on its way out: it holds no search of its user's."""
        return self.paused_since is not None or self.closed is not None

    def show(self, result: object) -> None:
        self.count += 1
        self.shown = result

    def open_pause(self, now: float) -> float:
        with self._lock:
            self.decided.clear()
            self.answer_deadline = now + self.limits.answer_timeout_ms / 1000
            self.paused_since = now
            return self.answer_deadline

    def decide(self, decision: PauseDecision) -> bool:
        """End the pause in progress; False when there is none, or somebody decided first."""
        with self._lock:
            if self.paused_since is None:
                return False
            self.paused_since = None
            self._close(decision)
            self.decided.set()
            return True

    def close(self, reason: ToolClosedReason) -> None:
        """The calculation ends by itself, paused or not; an earlier reason stands."""
        with self._lock:
            self.paused_since = None
            self._close(reason)

    def _close(self, decision: PauseDecision) -> None:
        if decision != "continue" and self.closed is None:
            self.closed = decision
