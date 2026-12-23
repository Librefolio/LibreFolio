"""The portfolio's own track: where it stood on every instant of the trajectory, read from what was really held.

An asset is read on its prices; the portfolio on its own daily series (``perimeter_returns``), of the whole, of a broker or of
a slice. Every point is the historical measures of the period its window covers: the same days, the same first day, the same
returns (``results.portfolio_twrr_returns``), read in one pass over all the instants.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Collection, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, fields, replace
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.risk.scope import PortfolioRiskScope, RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskTrajectoryAbsenceReason
from backend.app.services.assets.market_calendar import ensure_market_holidays
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep, perimeter_returns
from backend.app.services.financial_math.portfolio.weights_on_dates import WeightsOnDate, weights_on_dates
from backend.app.services.financial_math.returns import float_price_return
from backend.app.services.market_series import UnionAssetSeries
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.eligibility import quote_days
from backend.app.services.risk.results import observation_days
from backend.app.services.risk.rolling import DatedLevels, WindowComparison, WindowPositions, WindowRatios, WindowSamples, common_day_samples, dated_windows, holding_a_day, window_comparison, window_positions, window_ratios, window_samples
from backend.app.services.risk.scope import ScopeInputs, load_held_history

_ONE = Decimal("1")
_ONE_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True, eq=False)
class PortfolioReading:
    """What the track is built from, all of one engine run.

    ``read`` gives the daily series from a day to the end of the period, and ``read_from`` is the day the first instant's
    window opens on. ``held_quote_days`` are the days on which an asset held that day has a quote of its own. ``first_day``
    is the first one the portfolio, or the slice, was worth something: it may come before the reading. ``weights`` has one
    entry per instant. ``held_asset_ids`` are the assets held on some day of the reading, the ones sold since included.
    """

    read: Callable[[date], tuple[PerimeterStep, ...]]
    read_from: date
    observation_days: AbstractSet[date]
    held_quote_days: AbstractSet[date]
    first_day: date | None
    weights: tuple[WeightsOnDate, ...]
    held_asset_ids: tuple[int, ...] = ()


@dataclass(slots=True)
class _Stretch:
    """Days on which the portfolio stands at one level, a chain of its returns."""

    start: date
    through: date
    state: PerimeterState
    level: Decimal


@dataclass(frozen=True, slots=True, eq=False)
class _Chain:
    """The series as levels, never at zero: a day that lost everything stands still, and is in ``lost`` with its reason."""

    stretches: list[_Stretch]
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


def _chain(reading: PortfolioReading) -> _Chain:
    """Compound the steps, and find the days no window can hold.

    A return is on the step's first day. What an empty stretch lost on its first day is not on any step: it is what the
    cumulative return of the first day with a value says beyond that day's own.
    """
    chain = _Chain([], [])
    steps = list(reading.read(reading.read_from))
    known_from = _known_to_the_end_from(steps, reading.read)
    if known_from is not None:
        # Money without a rate after the reading starts: a reading that starts on it knows the days after it
        chain.lost.append((known_from, RiskTrajectoryAbsenceReason.UNKNOWN_VALUE))
        steps = [step for step in steps if step.date < known_from]
    level = _compound(chain, steps, _ONE, reading.read, until=known_from)
    if known_from is not None:
        _compound(chain, list(reading.read(known_from)), level, reading.read)
    return chain


def _compound(chain: _Chain, steps: list[PerimeterStep], level: Decimal, read: Callable[[date], tuple[PerimeterStep, ...]], *, until: date | None = None) -> Decimal:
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
        chain.stretches.append(_Stretch(step.date, step.through, step.state, level))
    return level


def _known_to_the_end_from(steps: Sequence[PerimeterStep], read: Callable[[date], tuple[PerimeterStep, ...]]) -> date | None:
    """The first day whose own reading knows the last day, when ``steps`` do not know it and such a day exists."""
    tail = len(steps)
    while tail and steps[tail - 1].state is PerimeterState.UNKNOWN:
        tail -= 1
    candidates = [step.date for step in steps[tail:] if step.date > steps[0].date]
    found = bisect_left(candidates, True, key=lambda day: read(day)[-1].state is not PerimeterState.UNKNOWN)
    return candidates[found] if found < len(candidates) else None


@dataclass(frozen=True, slots=True, eq=False)
class PortfolioTrack:
    """The portfolio on every instant. ``reasons`` says why it has no point, None where it has one.

    ``parts`` are readings of the same windows on different days: the observation days and, for the windows without any
    (nothing held has a quote), every day. A window is present in one of them at most.
    """

    reading: PortfolioReading
    instants: tuple[date, ...]
    window_days: int
    reasons: tuple[RiskTrajectoryAbsenceReason | None, ...]
    parts: tuple[tuple[WindowSamples, DatedLevels], ...]

    def positions(self) -> WindowPositions:
        return _merged([window_positions(samples) for samples, _levels in self.parts])

    def ratios(self, *, annual_risk_free_rate: float, annual_target_return: float) -> WindowRatios:
        return _merged([window_ratios(samples, annual_risk_free_rate=annual_risk_free_rate, annual_target_return=annual_target_return) for samples, _levels in self.parts])

    def against(self, benchmark: UnionAssetSeries) -> WindowComparison:
        """The comparison on the days both have a value; none where the benchmark has no value to open the window on, or a price of zero in it."""
        closes = {point.valuation_date: point.target_close for point in benchmark.prepared.valuations.points}
        comparisons = []
        for samples, levels in self.parts:
            zeros = holding_a_day(samples.windows, benchmark.zero_price_days)
            openings = [None if zero else benchmark.reference_closes.get(baseline) for baseline, zero in zip(samples.windows.baselines, zeros, strict=True)]
            primary, comparison = common_day_samples(samples.windows, levels, DatedLevels(list(closes), list(closes.values()), openings))
            enough = primary.present & (primary.windows.counts >= RISK_MIN_OBSERVATIONS)
            comparisons.append(window_comparison(replace(primary, present=enough), replace(comparison, present=enough)))
        return _merged(comparisons)

    def last_window(self) -> tuple[date, list[date], float | None]:
        """The last instant's window: the day it opens on, its observations and their annualization factor."""
        samples, levels = next((part for part in self.parts if part[0].present[-1]), self.parts[0])
        windows = samples.windows
        first, count = int(windows.first_index[-1]), int(windows.counts[-1])
        return windows.baselines[-1], list(levels.days[first : first + count]), float(windows.annualization[-1]) if count else None


def _merged[Measures: (WindowPositions, WindowRatios, WindowComparison)](parts: Sequence[Measures]) -> Measures:
    """The measures of the one part each window is present in."""
    if len(parts) == 1:
        return parts[0]
    kind = type(parts[0])
    return kind(**{item.name: [next((value for value in values if value is not None), None) for values in zip(*(getattr(part, item.name) for part in parts), strict=True)] for item in fields(kind)})


def build_portfolio_track(reading: PortfolioReading, instants: Sequence[date], window_days: int) -> PortfolioTrack:
    """Read the portfolio through a window of ``window_days`` ending on each instant.

    The window covers the days from ``O = instant − (window_days − 1)``, and opens as a period that starts on ``O`` does: on
    its close, without its return. A day that starts from zero counts its own return: as an observation, from the eve, when
    something held was quoted on it, else inside the first observation.
    """
    chain = _chain(reading)
    reasons: list[RiskTrajectoryAbsenceReason | None] = []
    lengths: list[int] = []
    openings: list[Decimal | None] = []
    for instant in instants:
        opening_day = instant - timedelta(days=window_days - 1)
        reason = _absence_reason(chain, reading.first_day, opening_day, instant)
        length, opening = window_days - 1, None
        if reason is None:
            index = chain.index_at(opening_day)
            opening = chain.stretches[index].level
            if _opens_from_zero(chain, index, opening_day, reading.read):
                opening = chain.level_before(index)
                length += opening_day in reading.held_quote_days
        reasons.append(reason)
        lengths.append(length)
        openings.append(opening)

    observed = sorted(day for day in reading.observation_days if day >= reading.read_from)
    unquoted = [bisect_left(observed, instant - timedelta(days=window_days - 1)) == bisect_right(observed, instant) for instant in instants]
    parts = [_part(chain, observed, instants, lengths, openings, reasons, [not alone for alone in unquoted])]
    if any(alone and reason is None for alone, reason in zip(unquoted, reasons, strict=True)):
        every_day = [reading.read_from + timedelta(days=offset) for offset in range((instants[-1] - reading.read_from).days + 1)]
        parts.append(_part(chain, every_day, instants, lengths, openings, reasons, unquoted))
    return PortfolioTrack(reading=reading, instants=tuple(instants), window_days=window_days, reasons=tuple(reasons), parts=tuple(parts))


def _absence_reason(chain: _Chain, first_day: date | None, opening_day: date, instant: date) -> RiskTrajectoryAbsenceReason | None:
    """Why the window of ``instant`` cannot be measured, but for the count of its observations."""
    if first_day is None or opening_day < first_day or (opening := chain.index_at(opening_day)) is None:
        return RiskTrajectoryAbsenceReason.NO_FULL_WINDOW
    last = chain.index_at(instant)
    held = {reason for day, reason in chain.lost if opening_day < day <= instant}
    through = last if last is not None else len(chain.stretches) - 1
    if RiskTrajectoryAbsenceReason.UNKNOWN_VALUE in held or any(stretch.state is PerimeterState.UNKNOWN for stretch in chain.stretches[opening : through + 1]):
        return RiskTrajectoryAbsenceReason.UNKNOWN_VALUE
    if last is None or chain.stretches[last].state is not PerimeterState.MEASURED:
        return RiskTrajectoryAbsenceReason.NO_VALUE
    return RiskTrajectoryAbsenceReason.TOTAL_LOSS if held else None


def _opens_from_zero(chain: _Chain, index: int, day: date, read: Callable[[date], tuple[PerimeterStep, ...]]) -> bool:
    """Whether ``day`` starts from nothing and brings money in: only a day after one without a value can."""
    stretch = chain.stretches[index]
    if stretch.start != day or stretch.state is not PerimeterState.MEASURED or (index and chain.stretches[index - 1].state is PerimeterState.MEASURED):
        return False
    return read(day)[0].opens_from_zero


def _part(chain: _Chain, days: Sequence[date], instants: Sequence[date], lengths: Sequence[int], openings: Sequence[Decimal | None], reasons: list[RiskTrajectoryAbsenceReason | None], mine: Sequence[bool]) -> tuple[WindowSamples, DatedLevels]:
    """The windows that are ``mine``, read on ``days``; one with too few observations gets its reason here."""
    calendar, levels = chain.measured(days)
    windows = dated_windows(calendar, instants, lengths)
    opening_levels: list[Decimal | None] = []
    for row, own in enumerate(mine):
        if own and reasons[row] is None and windows.counts[row] < RISK_MIN_OBSERVATIONS:
            reasons[row] = RiskTrajectoryAbsenceReason.TOO_FEW_OBSERVATIONS
        opening_levels.append(openings[row] if own and reasons[row] is None else None)
    returns = [math.nan, *(float_price_return(start, end) for start, end in pairwise(levels))] if levels else []
    return window_samples(windows, returns, levels, opening_levels), DatedLevels(calendar, levels, opening_levels)


# ---------------------------------------------------------------------------
# One request
# ---------------------------------------------------------------------------


async def load_portfolio_reading(db: AsyncSession, *, user_id: int, request: RiskQueryRequest, scope_inputs: ScopeInputs, instants: Sequence[date], window_days: int, quote_dates: Mapping[int, Collection[date]]) -> PortfolioReading:
    """What the portfolio of the request held, from one window before the period.

    ``quote_dates`` are the quote days of the assets held at the end, already read for their tracks; those of the assets sold
    since, or held and left without a track, are read here. A slice is the assets the request picks, the ones sold since
    included. The engine run is the one of the scope's report, asked with the same arguments and so read from the engine's cache.
    """
    scope = request.scope
    if not isinstance(scope, PortfolioRiskScope):
        raise TypeError(f"Only a portfolio has a series of its own, not {type(scope).__name__}")
    broker_ids = list(scope.broker_ids) if scope.broker_ids else None
    picked = tuple(scope.asset_ids or ())
    read_from = instants[0] - timedelta(days=window_days - 1)
    date_end = scope_inputs.composition_as_of  # the end of the range, as the scope bounded it
    history = await load_held_history(
        db,
        user_id=user_id,
        broker_ids=broker_ids,
        apply_ownership_share=scope.apply_ownership_share,
        request=request,
        held_at_end=scope_inputs.requested_asset_ids,
        slice_asset_ids=picked,
        read_from=read_from,
    )
    run = await PortfolioService(db)._engine_run(
        user_id=user_id,
        broker_ids=broker_ids,
        date_from=min(request.date_range.start, date_end),
        date_to=date_end,
        target_currency=request.target_currency,
        apply_ownership_share=scope.apply_ownership_share,
    )
    left_out = [asset_id for asset_id in scope_inputs.requested_asset_ids if asset_id not in quote_dates]
    excluded = await quote_days(db, asset_ids=left_out, date_range=DateRangeModel(start=read_from, end=date_end), target_currency=request.target_currency, market_holidays=await ensure_market_holidays())
    quotes = {asset_id: frozenset(quote_dates[asset_id]) for asset_id in scope_inputs.requested_asset_ids if asset_id in quote_dates} | dict(history.sold_quote_dates) | excluded
    if picked:
        first_day = min((start for spans in history.spans.values() for start, _end in spans), default=None)
    else:
        first_day = next((segment.start for segment in run.daily_states.iter_segments() if segment.state.nav_value > 0), None)

    def read(day: date) -> tuple[PerimeterStep, ...]:
        return perimeter_returns(run, slice_asset_ids=picked or None, date_from=day, date_to=date_end)

    return PortfolioReading(
        read=read,
        read_from=read_from,
        observation_days=observation_days(quotes, history.quoted_spans, history.spans, date_from=read_from, date_to=date_end),
        held_quote_days=frozenset(day for asset_id, spans in history.spans.items() for day in quotes.get(asset_id, ()) if any(start <= day <= end for start, end in spans)),
        first_day=first_day,
        weights=tuple(weights_on_dates(run, instants, slice_asset_ids=picked or None)),
        held_asset_ids=history.held_in_range,
    )
