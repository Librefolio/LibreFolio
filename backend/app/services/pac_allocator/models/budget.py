"""The cooperative time-budget checkpoint of the planner engine."""

from __future__ import annotations

from typing import Callable

Checkpoint = Callable[[], None]


def check_budget(checkpoint: Checkpoint | None) -> None:
    if checkpoint is not None:
        checkpoint()
