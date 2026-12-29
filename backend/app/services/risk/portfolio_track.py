"""The portfolio's own track: where it stood on every instant of the trajectory, read from what was really held.

An asset is read on its prices; the portfolio on its own daily series (``perimeter_returns``), of the whole, of a broker or of
a slice. Every point is the historical measures of the period its window covers: the same days, the same first day, the same
returns (``results.portfolio_twrr_returns``), read in one pass over all the instants.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Collection, Mapping, Sequence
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
from backend.app.services.financial_math.portfolio.held_spans import asset_held_spans
from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep, perimeter_returns
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.financial_math.portfolio.weights_on_dates import WeightsOnDate, weights_on_dates
from backend.app.services.financial_math.returns import float_price_return
from backend.app.services.market_series import UnionAssetSeries
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.benchmark_days import LastPrice, closes_on_edge_moves, closes_on_observed_days
from backend.app.services.risk.eligibility import quote_days
from backend.app.services.risk.level_chain import LevelChain, Reader, closing_move, level_chain, opens_from_zero, same_level
from backend.app.services.risk.results import observation_days
from backend.app.services.risk.rolling import DatedLevels, WindowComparison, WindowPositions, WindowRatios, WindowSamples, common_day_samples, dated_windows, holding_a_day, window_comparison, window_positions, window_ratios, window_samples
from backend.app.services.risk.scope import ScopeInputs, load_held_history

_ONE_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True, eq=False)
class PortfolioReading:
    """What the track is built from, all of one engine run.

    ``read`` gives the daily series from a day to the end of the period, and ``read_from`` is the day the first instant's
    window opens on. ``held_quote_days`` are the days on which an asset held that day has a quote of its own. ``first_day``
    is the first one the portfolio, or the slice, was worth something: it may come before the reading. ``weights`` has one
    entry per instant. ``held_asset_ids`` are the assets held on some day of the reading, the ones sold since included.
    """

    read: Reader
    read_from: date
    observation_days: AbstractSet[date]
    held_quote_days: AbstractSet[date]
    first_day: date | None
    weights: tuple[WeightsOnDate, ...]
    held_asset_ids: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True, eq=False)
class TrackPart:
    """Some windows read on one list of days. ``closing_day``: the last of them, when it is no observation but the day the
    value last moved after them (``level_chain.closing_move``)."""

    samples: WindowSamples
    levels: DatedLevels
    closing_day: date | None = None


@dataclass(frozen=True, slots=True, eq=False)
class PortfolioTrack:
    """The portfolio on every instant. ``reasons`` says why it has no point, None where it has one.

    ``parts`` are readings of the same windows on different days: the observation days; those up to a closing day, for the
    windows that end between a move and the next observation; every day, for the windows without an observation (nothing held
    has a quote). A window is present in one of them at most.
    """

    reading: PortfolioReading
    instants: tuple[date, ...]
    window_days: int
    reasons: tuple[RiskTrajectoryAbsenceReason | None, ...]
    parts: tuple[TrackPart, ...]

    @property
    def days(self) -> frozenset[date]:
        """Every day some window reads the portfolio on, but for those the windows open on."""
        return frozenset(day for part in self.parts for day in part.levels.days)

    def positions(self) -> WindowPositions:
        return _merged([window_positions(part.samples) for part in self.parts])

    def ratios(self, *, annual_risk_free_rate: float, annual_target_return: float) -> WindowRatios:
        return _merged([window_ratios(part.samples, annual_risk_free_rate=annual_risk_free_rate, annual_target_return=annual_target_return) for part in self.parts])

    def against(self, benchmark: UnionAssetSeries, last_prices: Mapping[date, LastPrice] | None = None) -> WindowComparison:
        """The comparison on the days both have a value; none where the benchmark has no value to open the window on, or a price of zero in it.

        ``last_prices``: the benchmark's on the ``days`` it has no value of its own (``benchmark_days``)."""
        own_closes = {point.valuation_date: point.target_close for point in benchmark.prepared.valuations.points}
        comparisons = []
        for part in self.parts:
            windows = part.samples.windows
            closes = closes_on_observed_days(part.levels.days, observed=self.reading.observation_days, closes=own_closes, last_prices=last_prices or {})
            zeros = holding_a_day(windows, benchmark.zero_price_days)
            openings = [None if zero else benchmark.reference_closes.get(baseline) for baseline, zero in zip(windows.baselines, zeros, strict=True)]
            for edges, rows in self._windows_by_edge_moves(part, closes, last_prices or {}).items():
                compared = dict(sorted({**closes, **dict(edges)}.items()))
                own_levels = replace(part.levels, opening_levels=[level if row in rows else None for row, level in enumerate(part.levels.opening_levels)])
                primary, comparison = common_day_samples(windows, own_levels, DatedLevels(list(compared), list(compared.values()), openings))
                enough = primary.present & (primary.windows.counts >= RISK_MIN_OBSERVATIONS)
                comparisons.append(window_comparison(replace(primary, present=enough), replace(comparison, present=enough)))
        return _merged(comparisons)

    def _windows_by_edge_moves(self, part: TrackPart, closes: Mapping[date, Decimal], last_prices: Mapping[date, LastPrice]) -> dict[tuple[tuple[date, Decimal], ...], set[int]]:
        """The windows of a part, by what the benchmark is worth on the edge moves of each: a day that is the edge of one window is
        inside another, where it adds no observation."""
        days, levels, windows = part.levels.days, part.levels.levels, part.samples.windows
        if all(day in self.reading.observation_days for day in days):
            return {(): set(range(len(windows.instants)))}
        moved = [index for index in range(1, len(days)) if not same_level(levels[index], levels[index - 1])]
        shared = [index for index, day in enumerate(days) if day in closes]
        found: dict[tuple[tuple[date, Decimal], ...], set[int]] = {}
        for row, opening in enumerate(part.levels.opening_levels):
            first = int(windows.first_index[row])
            last = first + int(windows.counts[row]) - 1
            if opening is None or last < first:
                continue
            # The window's first return runs from its own opening, not from the day before
            its_moves = [*([] if same_level(levels[first], opening) else [first]), *moved[bisect_right(moved, first) : bisect_right(moved, last)]]
            its_shared = shared[bisect_left(shared, first) : bisect_right(shared, last)]
            edges = closes_on_edge_moves((days[its_moves[0]], days[its_moves[-1]]) if its_moves else None, (days[its_shared[0]], days[its_shared[-1]]) if its_shared else None, last_prices)
            found.setdefault(tuple(edges.items()), set()).add(row)
        return found or {(): set()}

    def last_window(self) -> tuple[date, list[date], float | None]:
        """The last instant's window: the day it opens on, its observations and their annualization factor."""
        part = next((part for part in self.parts if part.samples.present[-1]), self.parts[0])
        windows = part.samples.windows
        first, count = int(windows.first_index[-1]), int(windows.counts[-1])
        return windows.baselines[-1], list(part.levels.days[first : first + count]), float(windows.annualization[-1]) if count else None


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
    something held was quoted on it, else inside the first observation. It closes as a period that ends on the instant does.
    """
    chain = level_chain(reading.read, reading.read_from)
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
            if opens_from_zero(chain, index, opening_day, reading.read):
                opening = chain.level_before(index)
                length += opening_day in reading.held_quote_days
        reasons.append(reason)
        lengths.append(length)
        openings.append(opening)

    observed = sorted(day for day in reading.observation_days if day >= reading.read_from)
    unquoted = [bisect_left(observed, instant - timedelta(days=window_days - 1)) == bisect_right(observed, instant) for instant in instants]
    calendar, levels = chain.measured(observed)
    moves = chain.moves()
    closings: list[date | None] = []
    for instant, length, opening, reason, alone in zip(instants, lengths, openings, reasons, unquoted, strict=True):
        after, told = instant - timedelta(days=length), opening
        if (index := bisect_right(calendar, instant) - 1) >= 0 and calendar[index] > after:
            after, told = calendar[index], levels[index]
        closings.append(None if alone or reason is not None else closing_move(*moves, after=after, told=told, through=instant))
    parts = [_part(calendar, levels, instants, lengths, openings, reasons, [not alone and closing is None for alone, closing in zip(unquoted, closings, strict=True)])]
    for closing_day in sorted({day for day in closings if day is not None}):
        before = bisect_left(calendar, closing_day)
        days, their_levels = [*calendar[:before], closing_day], [*levels[:before], chain.stretches[chain.index_at(closing_day)].level]
        parts.append(replace(_part(days, their_levels, instants, lengths, openings, reasons, [day == closing_day for day in closings]), closing_day=closing_day))
    if any(alone and reason is None for alone, reason in zip(unquoted, reasons, strict=True)):
        every_day = [reading.read_from + timedelta(days=offset) for offset in range((instants[-1] - reading.read_from).days + 1)]
        parts.append(_part(*chain.measured(every_day), instants, lengths, openings, reasons, unquoted))
    return PortfolioTrack(reading=reading, instants=tuple(instants), window_days=window_days, reasons=tuple(reasons), parts=tuple(parts))


def _absence_reason(chain: LevelChain, first_day: date | None, opening_day: date, instant: date) -> RiskTrajectoryAbsenceReason | None:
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


def _part(calendar: Sequence[date], levels: Sequence[Decimal], instants: Sequence[date], lengths: Sequence[int], openings: Sequence[Decimal | None], reasons: list[RiskTrajectoryAbsenceReason | None], mine: Sequence[bool]) -> TrackPart:
    """The windows that are ``mine``, read on the days of ``calendar``; one with too few observations gets its reason here."""
    windows = dated_windows(calendar, instants, lengths)
    opening_levels: list[Decimal | None] = []
    for row, own in enumerate(mine):
        if own and reasons[row] is None and windows.counts[row] < RISK_MIN_OBSERVATIONS:
            reasons[row] = RiskTrajectoryAbsenceReason.TOO_FEW_OBSERVATIONS
        opening_levels.append(openings[row] if own and reasons[row] is None else None)
    returns = [math.nan, *(float_price_return(start, end) for start, end in pairwise(levels))] if levels else []
    return TrackPart(window_samples(windows, returns, levels, opening_levels), DatedLevels(calendar, levels, opening_levels))


# ---------------------------------------------------------------------------
# One request
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, eq=False)
class PortfolioRun:
    """The engine run of the request's portfolio, or of its slice: its daily series, and the days it held each asset.

    ``first_day`` is the first one it was worth something (a slice: held something), wherever the request's period starts.
    """

    result: PortfolioCalculationResult
    picked: tuple[int, ...]
    spans: Mapping[int, tuple[tuple[date, date], ...]]
    first_day: date | None
    date_end: date

    def read(self, day: date) -> tuple[PerimeterStep, ...]:
        return perimeter_returns(self.result, slice_asset_ids=self.picked or None, date_from=day, date_to=self.date_end)

    def held_on(self, day: date) -> list[int]:
        return [asset_id for asset_id, spans in self.spans.items() if any(start <= day <= end for start, end in spans)]


async def load_portfolio_run(db: AsyncSession, *, user_id: int, request: RiskQueryRequest, scope_inputs: ScopeInputs, reads: PortfolioReads | None = None) -> PortfolioRun:
    """The run of the scope's report, asked with the same arguments and so read from the engine's cache. A slice is the assets
    the request picks, the ones sold since included."""
    scope = _portfolio_scope(request)
    picked = tuple(scope.asset_ids or ())
    date_end = scope_inputs.composition_as_of  # the end of the range, as the scope bounded it
    result = await PortfolioService(db, reads)._engine_run(
        user_id=user_id,
        broker_ids=list(scope.broker_ids) if scope.broker_ids else None,
        date_to=date_end,
        target_currency=request.target_currency,
        apply_ownership_share=scope.apply_ownership_share,
    )
    spans = {asset_id: held for asset_id, held in asset_held_spans(result).items() if not picked or asset_id in picked}
    if picked:
        first_day = min((start for held in spans.values() for start, _end in held), default=None)
    else:
        first_day = next((segment.start for segment in result.daily_states.iter_segments() if segment.state.nav_value > 0), None)
    return PortfolioRun(result=result, picked=picked, spans=spans, first_day=first_day, date_end=date_end)


def _portfolio_scope(request: RiskQueryRequest) -> PortfolioRiskScope:
    if not isinstance(request.scope, PortfolioRiskScope):
        raise TypeError(f"Only a portfolio has a series of its own, not {type(request.scope).__name__}")
    return request.scope


async def load_portfolio_reading(
    db: AsyncSession, *, user_id: int, request: RiskQueryRequest, scope_inputs: ScopeInputs, read_from: date | None = None, instants: Sequence[date] = (), quote_dates: Mapping[int, Collection[date]], run: PortfolioRun | None = None, reads: PortfolioReads | None = None
) -> PortfolioReading:
    """What the portfolio of the request held from ``read_from``, by default the first day of its life.

    ``quote_dates`` are the quote days of the assets held at the end, already read for their tracks; those of the assets sold
    since, or held and left without a track, are read here. ``instants`` are the days its weights are asked on, and
    ``run`` the engine run when the caller has it.
    """
    scope = _portfolio_scope(request)
    if run is None:
        run = await load_portfolio_run(db, user_id=user_id, request=request, scope_inputs=scope_inputs, reads=reads)
    date_end = run.date_end
    if read_from is None:
        read_from = run.first_day or date_end
    history = await load_held_history(
        db,
        user_id=user_id,
        broker_ids=list(scope.broker_ids) if scope.broker_ids else None,
        apply_ownership_share=scope.apply_ownership_share,
        request=request,
        held_at_end=scope_inputs.requested_asset_ids,
        slice_asset_ids=run.picked,
        read_from=read_from,
        reads=reads,
    )
    left_out = [asset_id for asset_id in scope_inputs.requested_asset_ids if asset_id not in quote_dates]
    excluded = await quote_days(db, asset_ids=left_out, date_range=DateRangeModel(start=read_from, end=date_end), target_currency=request.target_currency, market_holidays=await ensure_market_holidays())
    quotes = {asset_id: frozenset(quote_dates[asset_id]) for asset_id in scope_inputs.requested_asset_ids if asset_id in quote_dates} | dict(history.sold_quote_dates) | excluded
    return PortfolioReading(
        read=run.read,
        read_from=read_from,
        observation_days=observation_days(quotes, history.quoted_spans, history.spans, date_from=read_from, date_to=date_end),
        held_quote_days=frozenset(day for asset_id, spans in history.spans.items() for day in quotes.get(asset_id, ()) if any(start <= day <= end for start, end in spans)),
        first_day=run.first_day,
        weights=tuple(weights_on_dates(run.result, instants, slice_asset_ids=run.picked or None)) if instants else (),
        held_asset_ids=history.held_in_range,
    )
