"""The portfolio's daily returns as levels, over any stretch of its life: what the trajectory and the yearly returns read.

And the day that closes a chain of returns read on observation days (:func:`closing_move`), for every measure of the portfolio.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from backend.app.schemas.risk.vocabulary import RiskTrajectoryAbsenceReason
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep

_ONE = Decimal("1")
_ONE_DAY = timedelta(days=1)
#: Two levels closer than this are one: a converted amount leaves its rounding, never a return.
ROUNDING = Decimal("1e-12")

#: The daily series from a day to the end, as ``perimeter_returns`` gives it.
type Reader = Callable[[date], tuple[PerimeterStep, ...]]


@dataclass(slots=True)
class LevelStretch:
    """Days on which the portfolio stands at one level, a chain of its returns."""

    start: date
    through: date
    state: PerimeterState
    level: Decimal
    emptied: bool = False  # the one day everything was taken out: it has a return, and leaves nothing


@dataclass(frozen=True, slots=True, eq=False)
class LevelChain:
    """The series as levels, never at zero: a day that lost everything stands still, and is in ``lost`` with its reason."""

    stretches: list[LevelStretch]
    lost: list[tuple[date, RiskTrajectoryAbsenceReason]]

    def index_at(self, day: date) -> int | None:
        index = bisect_right(self.stretches, day, key=lambda stretch: stretch.start) - 1
        return index if index >= 0 and day <= self.stretches[index].through else None

    def level_before(self, index: int) -> Decimal:
        return self.stretches[index - 1].level if index else _ONE

    def measured(self, days: Sequence[date]) -> tuple[list[date], list[Decimal]]:
        """The ascending ``days`` on which the portfolio has a value, and its levels on them."""
        found = [(day, self.stretches[index].level) for day in days if (index := self.index_at(day)) is not None and self.stretches[index].state is PerimeterState.MEASURED]
        return [day for day, _level in found], [level for _day, level in found]

    def moves(self) -> tuple[list[date], list[Decimal]]:
        """The first day of each stretch with a value and its level: what :func:`closing_move` reads."""
        known = [stretch for stretch in self.stretches if stretch.state is PerimeterState.MEASURED]
        return [stretch.start for stretch in known], [stretch.level for stretch in known]


def closing_move(days: Sequence[date], levels: Sequence[Decimal], *, after: date, told: Decimal, through: date) -> date | None:
    """The day that closes a chain of returns read on observation days, None when they tell all of it.

    A move waits for the next observation. After the last one of a period there is none, and what moved the value then (a
    sale of an asset no longer quoted, interest, an exchange rate) would belong to no return. So the last day the value moved
    after that observation, up to the period's end ``through``, is an observation too. The last day and not each: inside a
    period such moves share a return as well. The day of the move and not the period's end: cash that stands still adds nothing.

    ``levels`` hold from their day in ``days`` (ascending) to the next one. ``after`` is the last observation, or the baseline
    when there is none, and ``told`` the level the returns have reached there: a baseline's own day can have moved it.
    """
    last = bisect_right(days, through) - 1
    if last < 0 or after >= through or same_level(levels[last], told):
        return None
    while last > 0 and days[last] > after and same_level(levels[last - 1], levels[last]):
        last -= 1
    return max(days[last], after + _ONE_DAY)


def same_level(one: Decimal, other: Decimal) -> bool:
    return abs(one - other) <= ROUNDING * abs(other)


def level_chain(read: Reader, read_from: date) -> LevelChain:
    """Compound the steps, and find the days no window can hold.

    A return is on the step's first day. What a stretch in debt lost on its first day is not on any step: it is what the
    cumulative return of the first day with a value says beyond that day's own. So is a total loss.
    """
    chain = LevelChain([], [])
    steps = list(read(read_from))
    known_from = _known_to_the_end_from(steps, read)
    if known_from is not None:
        # Money without a rate after the reading starts: a reading that starts on it knows the days after it
        chain.lost.append((known_from, RiskTrajectoryAbsenceReason.UNKNOWN_VALUE))
        steps = [step for step in steps if step.date < known_from]
    level = _compound(chain, steps, _ONE, read, until=known_from)
    if known_from is not None:
        _compound(chain, list(read(known_from)), level, read)
    return chain


def _compound(chain: LevelChain, steps: list[PerimeterStep], level: Decimal, read: Reader, *, until: date | None = None) -> Decimal:
    """Add the steps of one reading to the chain, from ``level``; returns the level they end at. ``until``: they stop before it."""
    cumulative, empty_from = Decimal("0"), None
    index = 0
    while index < len(steps):
        step = steps[index]
        index += 1
        if step.state is PerimeterState.MEASURED:
            period_return = step.period_return or Decimal("0")
            if empty_from is not None and period_return != -_ONE and step.period_return is not None:
                hidden = (_ONE + step.cumulative) / ((_ONE + cumulative) * (_ONE + period_return))
                if hidden > 0:
                    for stretch in chain.stretches[empty_from:]:
                        stretch.level *= hidden
                    level *= hidden
                else:
                    chain.lost.append((chain.stretches[empty_from].start, RiskTrajectoryAbsenceReason.TOTAL_LOSS))
            if period_return > -_ONE:
                level *= _ONE + period_return
            else:
                chain.lost.append((step.date, RiskTrajectoryAbsenceReason.TOTAL_LOSS))
            cumulative, empty_from = step.cumulative, None
            if cumulative == -_ONE:
                # Nothing compounds on zero: the days after it are read again from here
                steps, index = [again for again in read(step.date) if until is None or again.date < until], 1
                cumulative = steps[0].cumulative
        elif step.state is PerimeterState.EMPTY and empty_from is None:
            empty_from = len(chain.stretches)
        chain.stretches.append(LevelStretch(step.date, step.through, step.state, level, step.emptied))
    return level


def _known_to_the_end_from(steps: Sequence[PerimeterStep], read: Reader) -> date | None:
    """The first day whose own reading knows the last day, when ``steps`` do not know it and such a day exists."""
    tail = len(steps)
    while tail and steps[tail - 1].state is PerimeterState.UNKNOWN:
        tail -= 1
    candidates = [step.date for step in steps[tail:] if step.date > steps[0].date]
    found = bisect_left(candidates, True, key=lambda day: read(day)[-1].state is not PerimeterState.UNKNOWN)
    return candidates[found] if found < len(candidates) else None


def opens_from_zero(chain: LevelChain, index: int, day: date, read: Reader) -> bool:
    """Whether ``day`` starts from nothing and brings money in: only a day after one that left nothing can."""
    stretch, before = chain.stretches[index], chain.stretches[index - 1] if index else None
    if stretch.start != day or stretch.state is not PerimeterState.MEASURED or (before is not None and before.state is PerimeterState.MEASURED and not before.emptied):
        return False
    return read(day)[0].opens_from_zero
