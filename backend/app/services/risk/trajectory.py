"""The trajectory's inputs: each asset read through a window that ends on every instant of the period.

The bar of the trajectory goes from the first to the last day of the period; on each instant an asset stands where its last
``window_days`` calendar days put it. So the prices are read from one window before the period, on the union of the days some
asset is quoted (:func:`backend.app.services.market_series.prepare_union_calendar_series`), and the statistics come from the
dated windows of :mod:`backend.app.services.risk.rolling`. Who is present on which instant is decided here, once: the three
layers of the assets (positions, ratios, against the benchmark) describe the same points and can be joined by subject and
date. The fourth layer is the portfolio's own, measured on its own days (:mod:`backend.app.services.risk.portfolio_track`) and
joined by date.
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from itertools import groupby
from typing import Any, Optional, TypeVar

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason, DataQualityReport
from backend.app.schemas.risk.outputs import RiskAnalyticOutput, RiskTrajectoryAbsence
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.series import RiskFreeReference
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskReturnBasis, RiskTrajectoryAbsenceReason
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.market_series import AssetPriceReading, UnionAssetSeries, prepare_union_calendar_series
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.risk.base import RiskComputation, RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.benchmark_days import LastPrice
from backend.app.services.risk.plan import PORTFOLIO_TRACK, AnalyticPlan
from backend.app.services.risk.portfolio_track import PortfolioTrack, build_portfolio_track, load_portfolio_reading
from backend.app.services.risk.results import assets_excluded_warnings, never_held_warnings
from backend.app.services.risk.rolling import DatedWindows, WindowSamples, dated_windows, holding_a_day, window_samples
from backend.app.services.risk.scope import ScopeInputs, excluded_assets_of, last_prices_on, load_never_priced_asset_ids, portfolio_reference, read_observed_prices

MIN_WINDOW_DAYS = 91
"""Three months: below it a volatility says little (decision A8)."""

MAX_WINDOW_DAYS = 1095
"""Three years: a longer window hides what the trajectory is there to show (decision B1)."""

MAX_INSTANTS = 160
"""How many instants one answer holds at most, the first and the last day included (decision B3)."""

_FRIDAY = 4
_DECIMALS = 6
_T = TypeVar("_T")


def trajectory_window_days(requested: Optional[int], period: DateRangeModel) -> int:
    """The window in calendar days: the one asked, or the period's own length («Periodo») between the two limits.

    Both ends of the period count, so the window ending on its last day starts from the close of the day before it, the
    baseline of every analytic of that period.
    """
    if requested is not None:
        return requested
    return min(max((_period_end(period) - period.start).days + 1, MIN_WINDOW_DAYS), MAX_WINDOW_DAYS)


def trajectory_instants(period: DateRangeModel) -> tuple[tuple[date, ...], int]:
    """The days the bar stops on, and how many weeks apart: the first day, the Fridays between, the last day.

    A long period takes one Friday every few weeks, to stay within :data:`MAX_INSTANTS`. The Fridays belong to a fixed grid,
    not to the period's start, so moving an end leaves the points between where they were as long as the step is the same.
    """
    start, end = period.start, _period_end(period)
    first_friday = start + timedelta(days=(_FRIDAY - start.weekday()) % 7)
    fridays = [first_friday + timedelta(weeks=week) for week in range((end - first_friday).days // 7 + 1)] if first_friday <= end else []
    step = 1
    while len(instants := sorted({start, *(day for day in fridays if day.toordinal() // 7 % step == 0), end})) > MAX_INSTANTS:
        step += 1
    return tuple(instants), step


def _period_end(period: DateRangeModel) -> date:
    return period.end or period.start


@dataclass(frozen=True, slots=True, eq=False)
class AssetTrack:
    """One asset on every instant.

    ``samples.present`` says where it has a point, for every layer alike. ``sessions`` counts, per window, the days the asset
    itself was quoted: the window's observations also hold the days on which only another asset was. ``absences`` gives the
    stretches of instants without a point, with their reason. ``series`` holds its closes and its quote days.
    """

    asset_id: int
    series: UnionAssetSeries
    samples: WindowSamples
    sessions: tuple[int, ...]
    absences: tuple[RiskTrajectoryAbsence, ...]

    @property
    def present_instants(self) -> list[date]:
        return self.where_present(self.samples.windows.instants)

    def where_present(self, values: Iterable[_T]) -> list[_T]:
        """The values, one per instant, of the instants on which the asset has a point."""
        return [value for value, present in zip(values, self.samples.present, strict=True) if present]

    def undefined_at_the_end(self, values: Sequence[Optional[float]]) -> bool:
        """Whether a measure is undefined on the last instant, where the page opens and today's analytics measure."""
        return bool(self.samples.present[-1]) and values[-1] is None


@dataclass(frozen=True, slots=True, eq=False)
class Trajectory:
    """The tracks of a perimeter on one list of instants, and what an answer says about them all."""

    window_days: int
    step_weeks: int
    calendar: tuple[date, ...]
    calendar_id: str
    windows: DatedWindows
    tracks: Mapping[int, AssetTrack]
    data_quality: DataQualityReport
    labels: Mapping[int, str] = field(default_factory=dict)
    # The portfolio's own track, for its layer alone
    portfolio: Optional[PortfolioTrack] = None
    # Beside that track, the last price of the comparison asset on the days it has no value of its own (``benchmark_days``)
    benchmark_last_prices: Mapping[date, LastPrice] = field(default_factory=dict)

    @property
    def instants(self) -> tuple[date, ...]:
        return self.windows.instants

    @property
    def head(self) -> dict[str, Any]:
        """What every layer repeats, so that a page can tell whether two answers can be joined."""
        return {"window_days": self.window_days, "step_weeks": self.step_weeks, "calendar_id": self.calendar_id, "instants": list(self.instants)}


def build_trajectory(
    readings: Sequence[AssetPriceReading],
    *,
    period: DateRangeModel,
    window_days: int,
    target_currency: str,
    market_holidays: AbstractSet[date] = frozenset(),
    labels: Optional[Mapping[int, str]] = None,
) -> Trajectory:
    """Prepare the readings from one window before the period and read each asset through its windows."""
    instants, step_weeks = trajectory_instants(period)
    prepared = prepare_union_calendar_series(
        readings,
        requested_range=trajectory_read_range(period, window_days),
        target_currency=target_currency,
        market_holidays=market_holidays,
        # The eve of each window, where an asset's opens, and its first day, on whose close the portfolio's does
        reference_days=[instant - timedelta(days=days) for instant in instants for days in (window_days, window_days - 1)],
    )
    windows = dated_windows(prepared.calendar, instants, window_days)
    return Trajectory(
        window_days=window_days,
        step_weeks=step_weeks,
        calendar=prepared.calendar,
        calendar_id=prepared.calendar_id,
        windows=windows,
        tracks={series.asset_id: _asset_track(series, prepared.calendar, windows) for series in prepared.series},
        data_quality=prepared.data_quality,
        labels=labels or {},
    )


def trajectory_read_range(period: DateRangeModel, window_days: int) -> DateRangeModel:
    """The days whose returns the windows read: the day before them is the baseline of the first instant's window."""
    return DateRangeModel(start=period.start - timedelta(days=window_days - 1), end=_period_end(period))


def _asset_track(series: UnionAssetSeries, calendar: Sequence[date], windows: DatedWindows) -> AssetTrack:
    closes = {point.valuation_date: point.target_close for point in series.prepared.valuations.points}
    returns = {point.date: float(point.value) for point in series.prepared.returns.points}
    baseline_closes = [series.reference_closes.get(day) for day in windows.baselines]
    samples = window_samples(windows, [returns.get(day, math.nan) for day in calendar], [closes.get(day) for day in calendar], baseline_closes)
    own_quotes = set(series.prepared.quote_dates)
    quoted_before = np.concatenate(([0], np.cumsum([day in own_quotes for day in calendar], dtype="int64")))
    sessions = tuple((quoted_before[windows.first_index + windows.counts] - quoted_before[windows.first_index]).tolist())
    zeros = holding_a_day(windows, series.zero_price_days)
    reasons = [_absence_reason(close is not None, zero, count) for close, zero, count in zip(baseline_closes, zeros, sessions, strict=True)]
    return AssetTrack(
        asset_id=series.asset_id,
        series=series,
        samples=replace(samples, present=np.asarray([reason is None for reason in reasons], dtype=bool)),
        sessions=sessions,
        absences=absence_stretches(windows.instants, reasons),
    )


def _absence_reason(full_window: bool, holds_zero: bool, sessions: int) -> Optional[RiskTrajectoryAbsenceReason]:
    """Why an asset has no point: first a price to start from (decision A4), none of them zero, then enough quotes of its own (R5)."""
    if not full_window:
        return RiskTrajectoryAbsenceReason.NO_FULL_WINDOW
    if holds_zero:
        return RiskTrajectoryAbsenceReason.ZERO_PRICE
    if sessions < RISK_MIN_OBSERVATIONS:
        return RiskTrajectoryAbsenceReason.TOO_FEW_OBSERVATIONS
    return None


def absence_stretches(instants: Sequence[date], reasons: Sequence[Optional[RiskTrajectoryAbsenceReason]]) -> tuple[RiskTrajectoryAbsence, ...]:
    """The stretches of consecutive instants that have no point for the same reason."""
    absences: list[RiskTrajectoryAbsence] = []
    for reason, stretch in groupby(zip(instants, reasons, strict=True), key=lambda item: item[1]):
        if reason is not None:
            days = [day for day, _reason in stretch]
            absences.append(RiskTrajectoryAbsence(reason=reason, first=days[0], last=days[-1]))
    return tuple(absences)


# ---------------------------------------------------------------------------
# One request
# ---------------------------------------------------------------------------


class TrajectoryContexts:
    """The execution contexts of the trajectory layers of one request.

    The layers that ask for the same window over the same assets share one reading of the prices: the page asks for them
    together. Each context speaks for the tracks alone — their data quality, their exclusions — since the preparation of the
    period starts where every asset has a price, and its warnings about a late start are not true here.
    """

    def __init__(self, db: AsyncSession, *, user_id: int, request: RiskQueryRequest, scope_inputs: ScopeInputs, context: RiskExecutionContext, market_holidays: AbstractSet[date], reads: PortfolioReads | None = None) -> None:
        self._db = db
        self._reads = reads
        self._user_id = user_id
        self._request = request
        self._scope_inputs = scope_inputs
        self._context = context
        self._market_holidays = market_holidays
        self._answers: dict[tuple[int, tuple[int, ...]], RiskExecutionContext | RiskUnavailableError] = {}
        self._portfolios: dict[int, PortfolioTrack] = {}

    async def context_for(self, plan: AnalyticPlan) -> RiskExecutionContext:
        """The context of one layer; raises the refusal of its preparation (``RESOURCE_LIMIT`` past the price budget)."""
        window_days = trajectory_window_days(plan.params.window_days, self._request.date_range)
        comparison_asset_ids = () if plan.params.comparison_asset_id is None else (plan.params.comparison_asset_id,)
        key = (window_days, tuple(sorted({*self._scope_inputs.requested_asset_ids, *comparison_asset_ids})))
        if key not in self._answers:
            try:
                self._answers[key] = await self._prepare(*key)
            except RiskUnavailableError as refusal:
                self._answers[key] = refusal
        answer = self._answers[key]
        if isinstance(answer, RiskUnavailableError):
            raise answer
        if plan.request.analytic_code == PORTFOLIO_TRACK:
            return await self._portfolio_context(answer, plan.params.comparison_asset_id)
        return answer

    async def _portfolio_context(self, answer: RiskExecutionContext, comparison_asset_id: Optional[int]) -> RiskExecutionContext:
        """The context of the portfolio's own layer: its track beside the assets', and what is true of the portfolio alone.

        Its series values every holding, so an asset without a price is not missing from it; a benchmark without one is. Its
        cash holds the value in transit, so the scope's note on it is said here.
        """
        trajectory = answer.trajectory
        if trajectory.window_days not in self._portfolios:
            reading = await load_portfolio_reading(
                self._db,
                user_id=self._user_id,
                request=self._request,
                scope_inputs=self._scope_inputs,
                read_from=trajectory.instants[0] - timedelta(days=trajectory.window_days - 1),
                instants=trajectory.instants,
                quote_dates={asset_id: track.series.prepared.quote_dates for asset_id, track in trajectory.tracks.items()},
                reads=self._reads,
            )
            self._portfolios[trajectory.window_days] = await asyncio.to_thread(build_portfolio_track, reading, trajectory.instants, trajectory.window_days)
        excluded = tuple(item for item in answer.excluded_assets if item.asset_id == comparison_asset_id)
        portfolio = self._portfolios[trajectory.window_days]
        benchmark = trajectory.tracks.get(comparison_asset_id) if comparison_asset_id is not None else None
        last_prices = {}
        if benchmark is not None:
            unquoted = portfolio.days.difference(point.valuation_date for point in benchmark.series.prepared.valuations.points)
            last_prices = await last_prices_on(self._db, asset_id=benchmark.asset_id, days=unquoted, target_currency=self._request.target_currency)
        picked = self._scope_inputs.slice_asset_ids
        warnings = self._scope_inputs.warnings
        if picked:
            # A slice's series holds the assets sold since too: only one never held in it is worth a note
            picked = tuple(sorted({*picked, *portfolio.reading.held_asset_ids}))
            warnings = never_held_warnings(warnings, set(picked))
        return replace(
            answer,
            scope_reference=portfolio_reference(answer.broker_ids, picked),
            sliced_asset_ids=picked,
            data_quality=self._scope_inputs.data_quality,
            excluded_assets=excluded,
            execution_warnings=(*warnings, *assets_excluded_warnings(excluded)),
            trajectory=replace(trajectory, portfolio=portfolio, benchmark_last_prices=last_prices),
        )

    async def _prepare(self, window_days: int, asset_ids: tuple[int, ...]) -> RiskExecutionContext:
        period, target_currency = self._request.date_range, self._request.target_currency
        readings = await read_observed_prices(self._db, asset_ids=asset_ids, date_range=trajectory_read_range(period, window_days), target_currency=target_currency)
        labels = dict((await self._db.execute(select(Asset.id, Asset.display_name).where(Asset.id.in_(asset_ids)))).all()) if asset_ids else {}
        # Pure arithmetic, over a second on a large scope: off the event loop.
        trajectory = await asyncio.to_thread(build_trajectory, readings, period=period, window_days=window_days, target_currency=target_currency, market_holidays=self._market_holidays, labels=labels)
        unpriced = tuple(item.asset_id for item in trajectory.data_quality.unusable_assets if item.reason == DataQualityExclusionReason.MISSING_PRICE)
        excluded = excluded_assets_of(
            tuple(asset_id for asset_id in asset_ids if asset_id not in trajectory.tracks),
            trajectory.data_quality,
            await load_never_priced_asset_ids(self._db, unpriced),
        )
        # No weight enters a track, so the note on the value in transit that weighs as cash is not theirs.
        scope_warnings = [warning for warning in self._scope_inputs.warnings if warning.code != "zero_risk_residual_includes_in_transit"]
        return replace(
            self._context,
            scope_asset_ids=tuple(asset_id for asset_id in self._scope_inputs.requested_asset_ids if asset_id in trajectory.tracks),
            prepared_series=None,
            primary_baseline_date=None,
            primary_return_dates=(),
            primary_returns=(),
            primary_return_basis=RiskReturnBasis.PRICE_ONLY,
            # The period's own series may not exist (a day that lost everything): the tracks do not read it
            primary_series_error=None,
            annualization_factor=None,
            calendar_days=0,
            coverage=0.0,
            data_quality=trajectory.data_quality,
            prepared_data_quality=trajectory.data_quality,
            excluded_assets=excluded,
            execution_warnings=(*scope_warnings, *assets_excluded_warnings(excluded)),
            trajectory=trajectory,
        )


# ---------------------------------------------------------------------------
# What the three layers share
# ---------------------------------------------------------------------------


class TrajectoryParams(BaseModel):
    """The window every layer is measured on."""

    model_config = ConfigDict(extra="forbid")

    # Absent, the window is the period itself: its length is counted here, never by the page.
    window_days: Optional[int] = Field(None, ge=MIN_WINDOW_DAYS, le=MAX_WINDOW_DAYS, json_schema_extra={"x-i18n-key": "chartSettings.params.window", "x-control-order": 1})


def require_trajectory(context: RiskExecutionContext) -> Trajectory:
    """The prepared tracks, or a domain unavailability when no scope asset has one."""
    trajectory = context.trajectory
    if trajectory is None or not any(asset_id in trajectory.tracks for asset_id in context.scope_asset_ids):
        raise RiskUnavailableError("No scope asset has a price to follow over this period", code=RiskErrorCode.DATA_UNAVAILABLE)
    return trajectory


def trajectory_tracks(trajectory: Trajectory, context: RiskExecutionContext, comparison_asset_id: Optional[int]) -> list[AssetTrack]:
    """The subjects of an answer: the scope's assets, then the comparison asset when it is not one of them."""
    comparison_asset_ids = () if comparison_asset_id is None else (comparison_asset_id,)
    return [trajectory.tracks[asset_id] for asset_id in dict.fromkeys((*context.scope_asset_ids, *comparison_asset_ids)) if asset_id in trajectory.tracks]


def subject_key(asset_id: int) -> str:
    return f"asset:{asset_id}"


def published(value: Optional[float]) -> Optional[float]:
    """A number as an answer writes it: six decimals halve its weight, and a volatility of 0.31 % still has four digits."""
    return None if value is None else round(value, _DECIMALS) + 0.0


def trajectory_computation(
    trajectory: Trajectory,
    output: RiskAnalyticOutput,
    *,
    method: str,
    comparison_asset_id: Optional[int],
    warnings: Sequence[RiskWarning] = (),
    risk_free: Optional[RiskFreeReference] = None,
) -> RiskComputation:
    """A layer's result: its metadata describes the last instant's window."""
    windows = trajectory.windows
    observations, first = int(windows.counts[-1]), int(windows.first_index[-1])
    window_start, window_end = windows.baselines[-1] + timedelta(days=1), trajectory.instants[-1]
    days = trajectory.calendar[first : first + observations]
    left_out = sum(max(0, (min(span.end, window_end) - max(span.start, window_start)).days + 1) for span in trajectory.data_quality.incomplete_valuation_ranges)
    return RiskComputation(
        output=output,
        method=method,
        warnings=tuple(warnings),
        comparison_asset_id=comparison_asset_id,
        risk_free=risk_free,
        analyzed_range=DateRangeModel(start=days[0], end=days[-1]) if days else DateRangeModel(start=window_start, end=window_end),
        n_observations=observations,
        calendar_days=(days[-1] - windows.baselines[-1]).days if days else 0,
        annualization_factor=float(windows.annualization[-1]) if days else None,
        coverage=observations / (observations + left_out) if days else 0.0,
        return_basis=RiskReturnBasis.PRICE_ONLY,
    )
