"""The whole life of a portfolio, and of the benchmarks beside it, ready to be told year by year.

The portfolio is read on its own daily series from the first day it was worth something, wherever the request's period
starts: the period only finds the engine run already in memory. Each benchmark is read alone, on its own prices, inside the
life of the portfolio. The returns by calendar year are ``metrics.calendar_year_returns``.
"""

from __future__ import annotations

import asyncio
from bisect import bisect_right
from collections.abc import Iterable, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason, DataQualityReport, IssueCode
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskReturnBasis, RiskTrajectoryAbsenceReason
from backend.app.services.financial_math.portfolio.data_quality import build_data_quality_report
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.financial_math.returns import float_price_return
from backend.app.services.portfolio.engine_facts import _engine_missing_fx_pairs
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.base import RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.eligibility import quote_days
from backend.app.services.risk.level_chain import LevelChain, Reader, closing_move, level_chain, opens_from_zero
from backend.app.services.risk.metrics import YEAR_EDGE_DAYS, ReturnSpan
from backend.app.services.risk.portfolio_track import PortfolioRun, load_portfolio_reading, load_portfolio_run
from backend.app.services.risk.results import never_held_warnings
from backend.app.services.risk.scope import ScopeInputs, load_never_priced_asset_ids, portfolio_reference, prepare_asset_series, scope_exclusions

_ONE_DAY = timedelta(days=1)
_NO_RATE = DataQualityExclusionReason.MISSING_FX.value
_NO_PRICE = DataQualityExclusionReason.MISSING_PRICE.value
_ONE_PRICE = "insufficient_history"
# What the scope's report says of the end of the period and of the assets, the same wherever the period starts. The rest of
# its notes are about the days of the period: here they are read again on the whole life.
_NOTES_OF_THE_END = frozenset({IssueCode.TRANSACTION_IMPLIED, IssueCode.VALUED_AT_COST, IssueCode.MISSING_COST_BASIS, IssueCode.INVALID_SPLIT_RATIO})


@dataclass(frozen=True, slots=True)
class BenchmarkReading:
    """One benchmark inside the portfolio's life: its returns, or the reason it has none."""

    asset_id: int
    spans: tuple[ReturnSpan, ...] = ()
    unavailable_reason: str | None = None


@dataclass(frozen=True, slots=True)
class YearlyReadings:
    """What the bars are drawn from. ``unknown_years`` hold a day on which the portfolio's value is not known: no bar of its own."""

    life: DateRangeModel
    portfolio: tuple[ReturnSpan, ...]
    unknown_years: frozenset[int]
    benchmarks: tuple[BenchmarkReading, ...]


# ---------------------------------------------------------------------------
# The portfolio
# ---------------------------------------------------------------------------


def closing_day(chain: LevelChain, index: int) -> date:
    """The day the returns of a stretch with a value run to: its last one, the day everything was taken out included; or the day
    after it, when that one ended in debt or lost everything."""
    stretch = chain.stretches[index]
    if index + 1 == len(chain.stretches) or chain.stretches[index + 1].state is not PerimeterState.EMPTY:
        return stretch.through
    after = chain.stretches[index + 1]
    counts = after.level != stretch.level or (after.start, RiskTrajectoryAbsenceReason.TOTAL_LOSS) in chain.lost
    return after.start if counts else stretch.through


def opening_day(chain: LevelChain, index: int, read: Reader, held_quote_days: AbstractSet[date]) -> date:
    """The day the returns of a stretch with a value run from: its first one, or its eve when that day counts itself.

    It does when it starts from zero with something quoted in hand, as in every historical measure, and when it lost everything.
    """
    day = chain.stretches[index].start
    counts = (day in held_quote_days and opens_from_zero(chain, index, day, read)) or (day, RiskTrajectoryAbsenceReason.TOTAL_LOSS) in chain.lost
    return day - _ONE_DAY if counts else day


def portfolio_spans(chain: LevelChain, *, read: Reader, observation_days: Iterable[date], held_quote_days: AbstractSet[date]) -> tuple[ReturnSpan, ...]:
    """The returns of the portfolio's life, one span per stretch of days with a known value.

    Between two observation days a return is the ratio of the two levels. A day that lost everything is a return of −1, and the
    next one runs from what was left standing. Each year closes as every period does (``level_chain.closing_move``): what moved
    the value after its last observation never slips into the next one.
    """
    total_losses = {day for day, reason in chain.lost if reason is RiskTrajectoryAbsenceReason.TOTAL_LOSS}
    runs = _runs(chain, PerimeterState.MEASURED)
    observed = sorted(total_losses.union(observation_days))
    moves = chain.moves()
    spans: list[ReturnSpan] = []
    for first, last in runs:
        after_unknown = first > 0 and chain.stretches[first - 1].state is PerimeterState.UNKNOWN
        baseline, through = opening_day(chain, first, read, held_quote_days), chain.stretches[last].through
        opening = chain.stretches[first].level if after_unknown else chain.level_before(first)
        days = [day for day in observed if baseline < day <= through]
        days = sorted({*days, *_year_closings(chain, moves, days, baseline=baseline, opening=opening, through=through)})
        levels = [opening, *(chain.stretches[chain.index_at(day)].level for day in days)]
        if last + 1 < len(chain.stretches) and chain.stretches[last + 1].state is PerimeterState.EMPTY:
            closing = closing_day(chain, last)
            level = chain.stretches[last if closing == through else last + 1].level
            if closing > (days[-1] if days else baseline) or level != levels[-1]:
                days.append(max(closing, baseline + _ONE_DAY))  # held for its opening day alone: the day after says what it made
                levels.append(level)
        returns = [-1.0 if day in total_losses else float_price_return(start, end) for day, (start, end) in zip(days, pairwise(levels), strict=True)]
        spans.append(ReturnSpan(baseline=baseline, dates=tuple(days), returns=tuple(returns)))
    return tuple(spans)


def years_of_unknown_value(chain: LevelChain) -> frozenset[int]:
    """The years that hold a day on which the portfolio's value is not known."""
    years = {day.year for day, reason in chain.lost if reason is RiskTrajectoryAbsenceReason.UNKNOWN_VALUE}
    for stretch in chain.stretches:
        if stretch.state is PerimeterState.UNKNOWN:
            years.update(range(stretch.start.year, stretch.through.year + 1))
    return frozenset(years)


def _runs(chain: LevelChain, *states: PerimeterState) -> list[tuple[int, int]]:
    """The first and the last index of each run of stretches in one of ``states``."""
    runs: list[tuple[int, int]] = []
    for index, stretch in enumerate(chain.stretches):
        if stretch.state not in states:
            continue
        if runs and runs[-1][1] == index - 1:
            runs[-1] = (runs[-1][0], index)
        else:
            runs.append((index, index))
    return runs


def _year_closings(chain: LevelChain, moves: tuple[Sequence[date], Sequence[Decimal]], days: Sequence[date], *, baseline: date, opening: Decimal, through: date) -> set[date]:
    """The days that close each year of a stretch, when its observation ``days`` do not tell the year to its end.

    The day the value last moved after them. And the year's last one when a week and more went by with only cash, or assets
    nobody quotes, in hand: that year stood still to its end, it did not stop. Less than a week is only the market closed.
    """
    closings: set[date] = set()
    known, level = baseline, opening
    for year in range(baseline.year, through.year + 1):
        end = min(through, date(year, 12, 31))
        if (index := bisect_right(days, end)) and days[index - 1] > known:
            known = days[index - 1]
            level = chain.stretches[chain.index_at(known)].level
        if (moved_on := closing_move(*moves, after=known, told=level, through=end)) is not None:
            closings.add(moved_on)
            known, level = moved_on, chain.stretches[chain.index_at(moved_on)].level
        if end > known and (end - max(known, date(year, 1, 1))).days >= YEAR_EDGE_DAYS:
            closings.add(end)
            known = end
    return closings


# ---------------------------------------------------------------------------
# The benchmarks
# ---------------------------------------------------------------------------


def benchmark_windows(stretches: Sequence[tuple[date, date]], *, unknown_years: AbstractSet[int], end: date) -> list[tuple[date, date]]:
    """Where a benchmark is measured beside a portfolio worth something on ``stretches``, each from the close its returns run
    from to its last day. The one place that cuts a benchmark.

    In a year whose bar of the portfolio is not whole at its start or at its end, the benchmark has the same start or end. A
    hole in the middle cuts nothing, and nor does a year without a bar of the portfolio. Never before the first bar of the
    portfolio, nor after the last year it had a value.
    """
    born = stretches[0][0]
    windows: list[tuple[date, date]] = []
    for year in range((born + _ONE_DAY).year, stretches[-1][1].year + 1):
        eve, year_end = date(year - 1, 12, 31), date(year, 12, 31)
        start, through = max(born, eve), min(end, year_end)
        held = [] if year in unknown_years else [(opening, closing) for opening, closing in stretches if opening < year_end and closing > eve]
        if held and held[0][0] > date(year, 1, YEAR_EDGE_DAYS):
            start = held[0][0]
        if held and held[-1][1] <= date(year, 12, 31 - YEAR_EDGE_DAYS):
            through = held[-1][1]
        if windows and windows[-1][1] == start:
            windows[-1] = (windows[-1][0], through)
        else:
            windows.append((start, through))
    return windows or [(born, born)]


async def _read_benchmark(db: AsyncSession, asset_id: int, *, windows: Sequence[tuple[date, date]], target_currency: str, market_holidays: AbstractSet[date]) -> BenchmarkReading:
    """One benchmark on its own quotes, alone, so that neither its calendar nor the price budget depends on the others."""
    spans: list[ReturnSpan] = []
    reasons: set[str] = set()
    for baseline, end in windows:
        if baseline >= end:
            reasons.add(_ONE_PRICE)
            continue
        prepared = await prepare_asset_series(db, asset_ids=(asset_id,), date_range=DateRangeModel(start=baseline + _ONE_DAY, end=end), target_currency=target_currency, market_holidays=market_holidays)
        points = [point for series in prepared.series for point in series.returns.points]
        if points:
            spans.append(ReturnSpan(baseline=points[0].previous_valuation_date, dates=tuple(point.date for point in points), returns=tuple(float(point.value) for point in points)))
            continue
        reason = str(scope_exclusions((asset_id,), prepared)[0].reason)
        reasons.add(_NO_PRICE if reason == _ONE_PRICE and not _quoted_in_the_window(prepared.series) else reason)
    # Prices or rates that are not there yet leave their years without a bar. A price that cannot be read refuses the benchmark
    absent = (_NO_RATE, _ONE_PRICE, _NO_PRICE)
    unreadable = sorted(reasons.difference(absent))
    if spans and not unreadable:
        return BenchmarkReading(asset_id, spans=tuple(spans))
    reason = unreadable[0] if unreadable else next(reason for reason in absent if reason in reasons)
    if reason == _NO_PRICE and await load_never_priced_asset_ids(db, (asset_id,)):
        reason = "no_price_source"
    return BenchmarkReading(asset_id, unavailable_reason=reason)


def _quoted_in_the_window(series) -> bool:
    """Whether the benchmark has at least a quote of its own there: a price carried from before is not one."""
    return any(item.quote_dates or any(not point.is_price_carried_forward for point in item.valuations.points) for item in series)


# ---------------------------------------------------------------------------
# One request
# ---------------------------------------------------------------------------


async def yearly_context(
    db: AsyncSession,
    *,
    user_id: int,
    request: RiskQueryRequest,
    scope_inputs: ScopeInputs,
    context: RiskExecutionContext,
    benchmark_asset_ids: tuple[int, ...],
    include_portfolio: bool,
    market_holidays: AbstractSet[date] = frozenset(),
    reads: PortfolioReads | None = None,
) -> RiskExecutionContext:
    """The context of the yearly returns: nothing in it depends on where the request's period starts.

    Without ``include_portfolio`` only the stretches with a value are read, since they cut the benchmarks: the answer of a
    benchmark is the same either way.
    """
    run = await load_portfolio_run(db, user_id=user_id, request=request, scope_inputs=scope_inputs, reads=reads)
    chain = await asyncio.to_thread(level_chain, run.read, run.first_day) if run.first_day is not None else LevelChain([], [])
    if all(stretch.state is PerimeterState.EMPTY for stretch in chain.stretches):
        raise RiskUnavailableError("The portfolio was never worth anything", code=RiskErrorCode.INSUFFICIENT_HISTORY, details={"observations": 0, "required": 1})

    spans: tuple[ReturnSpan, ...] = ()
    unknown_years = years_of_unknown_value(chain)
    if include_portfolio:
        reading = await load_portfolio_reading(db, user_id=user_id, request=request, scope_inputs=scope_inputs, quote_dates={}, run=run, reads=reads)
        spans = await asyncio.to_thread(portfolio_spans, chain, read=run.read, observation_days=reading.observation_days, held_quote_days=reading.held_quote_days)

    stretches: list[tuple[date, date]] = []
    for first, last in _runs(chain, PerimeterState.MEASURED, PerimeterState.UNKNOWN):
        opening = chain.stretches[first].start
        if not stretches or stretches[-1][1].year < opening.year:  # only the first opening of a year can cut a benchmark
            quoted = await quote_days(db, asset_ids=run.held_on(opening), date_range=DateRangeModel(start=opening, end=opening), target_currency=request.target_currency, market_holidays=market_holidays)
            opening = opening_day(chain, first, run.read, frozenset().union(*quoted.values()))
        stretches.append((opening, closing_day(chain, last)))
    windows = benchmark_windows(stretches, unknown_years=unknown_years, end=run.date_end)
    life = DateRangeModel(start=windows[0][0], end=windows[-1][1])
    benchmarks = [await _read_benchmark(db, asset_id, windows=windows, target_currency=request.target_currency, market_holidays=market_holidays) for asset_id in benchmark_asset_ids]

    # A slice's own series holds the assets sold since too: only one never held in it is worth a note
    picked = tuple(sorted({*scope_inputs.slice_asset_ids, *run.spans})) if run.picked else ()
    return replace(
        context,
        scope_reference=portfolio_reference(context.broker_ids, picked),
        sliced_asset_ids=picked,
        series_sliced_asset_ids=picked,
        requested_range=life,
        prepared_series=None,
        primary_baseline_date=None,
        primary_return_dates=(),
        primary_returns=(),
        primary_return_basis=RiskReturnBasis.TWRR,
        # A day that lost everything ends the period's series, and here costs its own year alone
        primary_series_error=None,
        annualization_factor=None,
        calendar_days=0,
        coverage=0.0,
        portfolio_data_quality=await _whole_life_quality(db, run, request.target_currency, scope_inputs.data_quality),
        prepared_data_quality=None,
        excluded_assets=(),
        execution_warnings=never_held_warnings(scope_inputs.warnings, set(picked)),
        yearly=YearlyReadings(life=life, portfolio=spans, unknown_years=unknown_years, benchmarks=tuple(benchmarks)),
    )


async def _whole_life_quality(db: AsyncSession, run: PortfolioRun, target_currency: str, report: DataQualityReport) -> DataQualityReport:
    """The portfolio's data quality over its whole life, from the same run: ``report`` speaks of the days of the period."""
    portfolio = PortfolioService(db)
    configured, real_provider = await portfolio._get_configured_fx_pair_sets()
    quality = build_data_quality_report(
        run.result.daily_states,
        missing_price_assets_dto=report.missing_price_assets or None,
        stale_prices_dto=report.stale_prices or None,
        missing_fx_pairs_dto=portfolio._merge_missing_pairs([*report.missing_fx_pairs, *_engine_missing_fx_pairs(run.result, None, run.date_end)]) or None,
        non_iso_currency_assets=portfolio._non_iso_currency_assets(await portfolio._held_asset_quote_facts(run.result)) or None,
        report_currency=target_currency,
        share_mismatches=run.result.share_mismatches,
        configured_fx_pairs=configured,
        real_provider_fx_pairs=real_provider,
        period_to=run.date_end,
    )
    return quality.model_copy(update={"issues": [*(issue for issue in report.issues if issue.code in _NOTES_OF_THE_END), *quality.issues]})
