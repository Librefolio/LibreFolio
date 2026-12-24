"""The daily returns of a perimeter — the whole portfolio, a broker, or a slice of assets — from one engine run: the one
series the risk and the trajectories read (TJ-P1 of release 1.5). It is measured on what was really held, never rebuilt
from the assets' returns and today's weights."""

from __future__ import annotations

import bisect
from collections import defaultdict
from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal
from enum import StrEnum
from itertools import pairwise

from backend.app.services.financial_math.portfolio.derived_views import DerivedViewsBuilder
from backend.app.services.financial_math.portfolio.models import DailyStates, PortfolioCalculationResult, StateSegment
from backend.app.services.financial_math.returns import NAVSnapshot, TWRRPeriodPoint, calculate_twrr_period_series, emptied_with_a_return

_ZERO = Decimal("0")
_ONE_DAY = timedelta(days=1)


class PerimeterState(StrEnum):
    """What the perimeter is worth over a step."""

    MEASURED = "measured"  # above zero, every part of it with a value; or the day everything was taken out (``emptied``)
    EMPTY = "empty"  # nothing held, or worth zero or less: no return to show
    UNKNOWN = "unknown"  # a part of a slice has no value, or money of it no rate: never an invented return


@dataclass(frozen=True, slots=True)
class PerimeterStep:
    """The perimeter over the days ``date``..``through``, during which nothing changes.

    ``period_return`` is the return of ``date``, against the last step with a value; every later day of the step returns 0.
    ``cumulative`` is the return since the series' first day. Both are None unless the step is measured, but for the
    first step with a value, where the series starts: its level is 0, or its own return when it starts from zero with money
    put in. ``opens_from_zero`` says so, on that step alone, even when the day ends in debt and has no return: the level 0 is
    then that of the day before. ``emptied`` marks a step of one day, the one a value went to exactly 0 because everything was
    taken out (``returns.emptied_with_a_return``): it has its return, and the days after it are an empty step.
    """

    date: date_type
    through: date_type
    state: PerimeterState
    period_return: Decimal | None
    cumulative: Decimal | None
    opens_from_zero: bool = False
    emptied: bool = False


def perimeter_returns(result: PortfolioCalculationResult, *, slice_asset_ids: Collection[int] | None = None, date_from: date_type | None = None, date_to: date_type | None = None) -> tuple[PerimeterStep, ...]:
    """The unrounded returns of the run's perimeter, or of a slice of its assets, from ``date_from`` to ``date_to``.

    The formula is the TWRR's (``returns.calculate_twrr_period_series``), on the perimeter's value and on the money that
    came in from outside it. For the whole scope that is the capital. For a slice it is every purchase, sale, income and
    cost of its assets (``position_money``): the cash, the costs that name no asset and what a conversion lost are not its
    own, so a slice of every asset is not the portfolio.

    The run replays from the first movement whatever its period, so a series may start before the period of the request
    that made it. ``result`` must come from a run with ``include_positions=True`` when a slice is asked.
    """
    if not len(result.daily_states):
        return ()
    states, unknown = (result.daily_states, _Days(())) if slice_asset_ids is None else _slice_states(result, frozenset(slice_asset_ids), date_from)
    segments = list(states.iter_segments(date_from, date_to))
    known = [segment for segment in segments if segment.start not in unknown]
    if not known:
        return tuple(_step(segment, PerimeterState.UNKNOWN) for segment in segments)
    # The series starts on its first day with a value: a slice whose value is unknown before has no level to start from
    start = known[0].start
    views = DerivedViewsBuilder(states, result.target_currency)
    snapshots, flows = views.build_performance_inputs(start, days=[segment.start for segment in known])
    after_unknown = start > date_type.min and start - _ONE_DAY in unknown
    opens_from_zero = not after_unknown and views.opens_from_zero(start)
    points = {point.date: point for point in calculate_twrr_period_series(_after_unknown_days(snapshots, states, unknown), flows, opens_from_zero=opens_from_zero)}

    steps: list[PerimeterStep] = []
    for before, segment in zip([None, *segments], segments, strict=False):
        if segment.start in unknown:
            steps.append(_step(segment, PerimeterState.UNKNOWN))
        elif segment.state.nav_value > 0:
            steps.append(_step(segment, PerimeterState.MEASURED, points.get(segment.start)))
        else:
            steps += _steps_without_value(segment, None if before is None or before.start in unknown else before, points.get(segment.start))
        if segment.start != start:
            continue
        steps[-1] = replace(steps[-1], opens_from_zero=opens_from_zero)
        if steps[-1].cumulative is None:
            opening = steps.pop()
            if opening.state is PerimeterState.MEASURED or opening.date == opening.through:
                steps.append(replace(opening, cumulative=_ZERO))
            else:  # the level is that of the first day alone
                steps += [replace(opening, through=start, cumulative=_ZERO), replace(opening, date=start + _ONE_DAY, opens_from_zero=False)]
    return tuple(steps)


def _step(segment: StateSegment, state: PerimeterState, point: TWRRPeriodPoint | None = None) -> PerimeterStep:
    period_return, cumulative = (point.period_return, point.cumulative_twrr) if point is not None else (None, None)
    return PerimeterStep(date=segment.start, through=segment.end, state=state, period_return=period_return, cumulative=cumulative)


def _steps_without_value(segment: StateSegment, before: StateSegment | None, point: TWRRPeriodPoint | None) -> list[PerimeterStep]:
    """A segment worth zero or less: empty, but for its first day when that is the one everything was taken out on.

    ``before`` is the segment before it, None when its value is not known.
    """
    if before is None or point is None or not emptied_with_a_return(before.state.nav_value, segment.state.nav_value, point):
        return [_step(segment, PerimeterState.EMPTY)]
    emptying = replace(_step(segment, PerimeterState.MEASURED, point), through=segment.start, emptied=True)
    return [emptying] if segment.end == segment.start else [emptying, replace(_step(segment, PerimeterState.EMPTY), date=segment.start + _ONE_DAY)]


class _Days:
    """A set of days given as spans, both ends included."""

    def __init__(self, spans: Iterable[tuple[date_type, date_type]]) -> None:
        self._spans: list[tuple[date_type, date_type]] = []
        for start, end in sorted(span for span in spans if span[0] <= span[1]):
            if self._spans and start <= self._spans[-1][1]:
                self._spans[-1] = (self._spans[-1][0], max(end, self._spans[-1][1]))
            else:
                self._spans.append((start, end))

    def __contains__(self, day: date_type) -> bool:
        index = bisect.bisect_right(self._spans, day, key=lambda span: span[0]) - 1
        return index >= 0 and day <= self._spans[index][1]


def _after_unknown_days(snapshots: list[NAVSnapshot], states: DailyStates, unknown: _Days) -> list[NAVSnapshot]:
    """The snapshots, each first one after unknown days with the purchase gain that makes the money put in during them count
    as at stake for the whole stretch: 50 of slice, 5 000 more on an unknown day, then 5 100 is +0.99 %, not +100 %. No
    value tells what that money gained before the others, so the whole gain is its own too."""
    result = snapshots[:1]
    for previous, current in pairwise(snapshots):
        before = current.date - _ONE_DAY
        if before in unknown:
            level = states.state_on(previous.date).cumulative_external_cash_flow
            if previous.nav == 0 or states.state_on(before).cumulative_external_cash_flow > level:
                put_in = states.state_on(current.date).cumulative_external_cash_flow - level
                result.append(current._replace(purchase_gain=current.nav - put_in - previous.nav))
                continue
        result.append(current)
    return result


def _slice_states(result: PortfolioCalculationResult, asset_ids: frozenset[int], date_from: date_type | None) -> tuple[DailyStates, _Days]:
    """The run's states with the slice's value, money and purchase gain in place of the scope's (only those three fields are
    the slice's own), and the days its value is not known.

    Not known: an asset held without a value at one broker at least, units in transit without one, a short position open
    (the replay gives a debt of units no value), and every day from a movement after ``date_from`` with no rate.
    """
    if result.position_frames is None:
        raise ValueError("the returns of a slice need the position frames: run the engine with include_positions=True")
    last = result.daily_states.last_date
    unvalued = [(frame.start, frame.end) for frame in result.position_frames if frame.asset_id in asset_ids and frame.market_value is None]
    money: dict[date_type, Decimal] = defaultdict(lambda: _ZERO)
    gains: dict[date_type, Decimal] = defaultdict(lambda: _ZERO)
    short_since: dict[tuple[int, int], date_type] = {}
    for day in result.position_days:
        if day.asset_id not in asset_ids:
            continue
        gains[day.date] += day.purchase_gain
        if day.money is not None:
            money[day.date] += day.money
        elif date_from is None or day.date > date_from:
            unvalued.append((day.date, last))
        position = (day.asset_id, day.broker_id)
        if day.short:
            short_since.setdefault(position, day.date)
        elif position in short_since:
            unvalued.append((short_since.pop(position), day.date - _ONE_DAY))
    unvalued.extend((since, last) for since in short_since.values())

    put_in = sum((amount for day, amount in money.items() if day < result.daily_states.first_date), _ZERO)
    segments: list[StateSegment] = []
    for segment in result.daily_states.segments:
        state = segment.state
        in_transit = {asset_id: value for asset_id, value in result.in_transit_assets.get(segment.start, {}).items() if asset_id in asset_ids}
        if None in in_transit.values():
            unvalued.append((segment.start, segment.end))
        put_in += money.get(segment.start, _ZERO)
        value = sum((state.by_asset[asset_id] for asset_id in asset_ids if asset_id in state.by_asset), _ZERO)
        value += sum((amount for amount in in_transit.values() if amount is not None), _ZERO)
        own = replace(state, nav_value=value, cumulative_external_cash_flow=put_in, purchase_gain=gains.get(segment.start, _ZERO))
        segments.append(StateSegment(start=segment.start, end=segment.end, state=own))
    return DailyStates(segments), _Days(unvalued)
