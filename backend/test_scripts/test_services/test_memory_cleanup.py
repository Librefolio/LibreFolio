"""Python's cleaning of abandoned objects, made rarer once the server has started (``services/platform/memory_cleanup.py``).

PURE: no database, no server. The collector belongs to the whole process: a test puts it back as it found it. That the
chief of a shared calculation cleans as rarely is in ``test_calculation_pool.py``.
"""

from __future__ import annotations

import gc
import weakref
from collections.abc import Iterator

import pytest

from backend.app.services.platform import app_lifespan
from backend.app.services.platform.lifecycle import run_startup_steps
from backend.app.services.platform.memory_cleanup import CLEANUP_THRESHOLDS, clean_less_often, make_cleanup_rarer

#: Python's own, written out: the ones of this process may have been changed.
FACTORY_THRESHOLDS = (2000, 10, 10)


@pytest.fixture(autouse=True)
def collector() -> Iterator[None]:
    """The collector as a new process has it, and at the end as it was found."""
    found = gc.get_threshold()
    gc.unfreeze()
    gc.set_threshold(*FACTORY_THRESHOLDS)
    yield
    gc.unfreeze()
    gc.set_threshold(*found)


class _Ring:
    """Two objects that hold each other: only the collector can free them."""

    def __init__(self) -> None:
        self.other: _Ring | None = None


def _abandoned_ring() -> weakref.ref[_Ring]:
    one, two = _Ring(), _Ring()
    one.other, two.other = two, one
    return weakref.ref(one)


def _work(rounds: int) -> None:
    """Enough objects alive at once to call the collector, so many times over. More than enough: Python does not count the
    few it takes from a store of its own."""
    for _ in range(rounds):
        block = [[] for _ in range(CLEANUP_THRESHOLDS[0] + 5_000)]
        del block


@pytest.mark.asyncio
async def test_the_last_step_of_the_start_makes_the_cleaning_rarer() -> None:
    step = app_lifespan.STARTUP_STEPS[-1]
    assert (step.name, step.skip_when) == ("memory-cleanup", None), "it runs after everything the start creates, and always"

    await run_startup_steps([step])

    assert gc.get_threshold() == CLEANUP_THRESHOLDS
    assert all(ours > factory for ours, factory in zip(CLEANUP_THRESHOLDS, FACTORY_THRESHOLDS, strict=True))
    assert gc.isenabled(), "rarer, never off"


def test_what_the_start_leaves_is_never_looked_at_again_and_nothing_abandoned_is_kept() -> None:
    abandoned, kept = _abandoned_ring(), _Ring()

    make_cleanup_rarer()

    assert abandoned() is None, "cleaned before the rest is set apart: set apart, it would stay for ever"
    assert gc.get_freeze_count() > 0
    assert not any(seen is kept for seen in gc.get_objects()), "an object of the start is out of the collector's sight"


def test_called_twice_it_changes_nothing_more() -> None:
    make_cleanup_rarer()
    later = _Ring()
    make_cleanup_rarer()

    assert gc.get_threshold() == CLEANUP_THRESHOLDS
    assert not any(seen is later for seen in gc.get_objects())


def test_a_ring_abandoned_after_the_start_is_still_cleaned() -> None:
    make_cleanup_rarer()

    young = _abandoned_ring()
    assert young() is not None, "barrier: nobody frees it by itself"
    _work(1)
    assert young() is None

    held = _Ring()
    held.other = held
    seen = weakref.ref(held)
    _work(2)  # it is in use while the collector passes, so it is looked at less often from now on
    del held
    assert seen() is not None, "barrier: nobody frees it by itself"
    _work(CLEANUP_THRESHOLDS[1] + 1)
    assert seen() is None


def test_a_process_that_forks_changes_only_how_often_it_cleans() -> None:
    before = gc.get_freeze_count()

    clean_less_often()

    assert gc.get_threshold() == CLEANUP_THRESHOLDS
    assert gc.get_freeze_count() == before
