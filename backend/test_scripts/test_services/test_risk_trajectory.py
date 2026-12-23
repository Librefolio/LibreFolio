"""The trajectory (TJ-B3): where each asset stands on a list of days, each day measured on the window behind it.

``risk/trajectory.py`` prepares the tracks once, on the union calendar; three analytics publish them as layers with the same
dates: positions (volatility, expected return), ratios (Sharpe, Sortino, the line's slope) and benchmark (beta, correlation…).

Pure: no database, no network. The new module and the new analytics are looked up when a case runs, so that a missing one
fails that case and not the import of the file.
"""

from __future__ import annotations

import asyncio
import importlib
import math
import random
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from functools import cached_property

import pytest
from pydantic import TypeAdapter, ValidationError

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason, DataQualityReport
from backend.app.schemas.prices import FAPricePoint, FAPriceQueryResult
from backend.app.schemas.risk.outputs import RiskAnalyticOutput
from backend.app.schemas.risk.scope import RiskAnalyticRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskReturnBasis, RiskScopeKind
from backend.app.services.market_series import prepare_asset_series_set_from_readings
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.risk import metrics
from backend.app.services.risk.base import RiskComputation, RiskExecutionContext, RiskSeriesInputs, RiskUnavailableError
from backend.app.services.risk.plan import AnalyticPlan
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.results import available_observations, success_result
from backend.app.services.risk.rolling import window_comparison, window_positions, window_ratios
from backend.test_scripts.test_services.test_series_preparation import DenseReading, dense_asset, every_calendar_day, weekdays

POSITIONS, RATIOS, BENCHMARK = LAYERS = ("trajectory_positions", "trajectory_ratios", "trajectory_benchmark")
END = date(2026, 3, 27)  # a Friday
BASELINE = date(2025, 12, 26)  # 91 days before it, a Friday too
ONE_DAY = DateRangeModel(start=END, end=END)  # one instant, one window
OPEN_DAYS = weekdays(BASELINE, END)  # the baseline and the 65 weekdays of the window
NO_FULL_WINDOW, TOO_FEW = "no_full_window", "too_few_observations"
# A published figure is rounded to 6 decimals: half a unit of the last one, and a little for the binary form.
PUBLISHED = 5.001e-7


# =============================================================================
# Building a trajectory and asking a layer
# =============================================================================


def module():
    return importlib.import_module("backend.app.services.risk.trajectory")


@dataclass(frozen=True)
class Reading(DenseReading):
    """A ``DenseReading`` that finds a day at once: the long histories ask thousands of them."""

    @cached_property
    def _by_day(self) -> dict[date, FAPricePoint]:
        return {point.date: point for point in self.result.prices}

    def point_on(self, day: date) -> FAPricePoint | None:
        return self._by_day.get(day)


def closes(days: Sequence[date], seed: int) -> dict[date, str]:
    """A price around 100 that moves by up to 1.5 on each of ``days``."""
    generator = random.Random(seed)
    cents, prices = 10_000, {}
    for day in days:
        prices[day] = str(Decimal(cents) / 100)
        cents += generator.randint(-150, 155)
    return prices


def asset(asset_id: int, prices: dict[date, str], *, usd: dict[date, str] | None = None) -> Reading:
    return Reading(dense_asset(asset_id, prices, usd=usd, first=min(prices)))


def build(readings: Sequence[Reading], period: DateRangeModel, window_days: int = 91):
    return module().build_trajectory(readings, period=period, window_days=window_days, target_currency="EUR", labels={reading.asset_id: f"Asset {reading.asset_id}" for reading in readings})


def context_of(scope: Sequence[int], *, period: DateRangeModel = ONE_DAY, prepared=None, scope_kind: RiskScopeKind = RiskScopeKind.ASSET_SET, **more) -> RiskExecutionContext:
    return RiskExecutionContext(
        scope_kind=scope_kind,
        scope_reference="test",
        requested_range=period,
        target_currency="EUR",
        mode=RiskMode.HISTORICAL,
        composition_policy=None,
        scope_asset_ids=tuple(scope),
        prepared_series=prepared,
        primary_baseline_date=None,
        primary_return_dates=(),
        primary_returns=(),
        primary_return_basis=RiskReturnBasis.TWRR if scope_kind == RiskScopeKind.PORTFOLIO else RiskReturnBasis.PRICE_ONLY,
        annualization_factor=prepared.annualization_factor if prepared else None,
        calendar_days=prepared.calendar_days if prepared else 0,
        coverage=0.0,
        data_quality=DataQualityReport(),
        requested_scope_asset_ids=tuple(scope),
        **more,
    )


def analytic(code: str):
    plugin = RiskAnalyticRegistry.get_plugin(code)
    assert plugin is not None, f"{code} is not registered"
    return plugin


def compute(code: str, context: RiskExecutionContext, **params) -> RiskComputation:
    plugin = analytic(code)
    return asyncio.run(plugin().execute(plugin.validate_params(params), context))


def layer(code: str, trajectory, scope: Sequence[int], **params) -> RiskComputation:
    return compute(code, context_of(scope, trajectory=trajectory), **params)


def absences(items) -> list[tuple[str, date, date]]:
    return [(item.reason, item.first, item.last) for item in items]


def floats_of(value: object) -> Iterator[float]:
    if isinstance(value, float):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from floats_of(item)
    elif isinstance(value, list):
        for item in value:
            yield from floats_of(item)


# =============================================================================
# The window
# =============================================================================


@pytest.mark.parametrize(
    ("period_days", "window"),
    [(1, 91), (90, 91), (91, 91), (92, 92), (365, 365), (1095, 1095), (1096, 1095), (9_000, 1095)],
)
def test_the_period_window_is_the_period_within_its_bounds(period_days, window):
    period = DateRangeModel(start=END - timedelta(days=period_days - 1), end=END)

    assert module().trajectory_window_days(None, period) == window


@pytest.mark.parametrize("requested", [91, 200, 1095])
def test_a_window_that_was_asked_is_the_one_used(requested):
    assert module().trajectory_window_days(requested, ONE_DAY) == requested


def test_a_period_without_an_end_is_one_day():
    period = DateRangeModel(start=END)

    assert module().trajectory_window_days(None, period) == 91
    assert module().trajectory_instants(period) == ((END,), 1)


# =============================================================================
# The instants
# =============================================================================


@pytest.mark.parametrize(
    ("start", "end", "instants"),
    [
        pytest.param(date(2026, 1, 1), date(2026, 1, 31), [1, 2, 9, 16, 23, 30, 31], id="thursday-to-saturday"),
        pytest.param(date(2026, 1, 2), date(2026, 1, 16), [2, 9, 16], id="both-ends-on-a-friday"),
        pytest.param(date(2026, 1, 5), date(2026, 1, 8), [5, 8], id="no-friday-inside"),
        pytest.param(date(2026, 1, 9), date(2026, 1, 9), [9], id="one-day"),
    ],
)
def test_the_instants_are_the_two_ends_and_the_fridays_between(start, end, instants):
    assert module().trajectory_instants(DateRangeModel(start=start, end=end)) == (tuple(date(2026, 1, day) for day in instants), 1)


def expected_instants(period: DateRangeModel, step: int) -> tuple[date, ...]:
    """Every day of the period looked at in turn."""
    inside = [day for day in every_calendar_day(period.start, period.end) if day.weekday() == 4 and (day.toordinal() // 7) % step == 0]
    return tuple(sorted({period.start, *inside, period.end}))


@pytest.mark.parametrize("days", [1_107, 2_000, 3_653, 7_306, 18_263, 36_525])
@pytest.mark.parametrize("start", [date(1926, 1, 1), date(1926, 1, 6)], ids=["from-a-friday", "from-a-wednesday"])
def test_the_step_is_the_smallest_that_keeps_160_instants(start, days):
    period = DateRangeModel(start=start, end=start + timedelta(days=days - 1))

    instants, step = module().trajectory_instants(period)

    assert instants == expected_instants(period, step)
    assert len(instants) <= 160
    assert step == 1 or len(expected_instants(period, step - 1)) > 160


def test_no_period_of_up_to_a_century_has_more_than_160_instants():
    counts = {days: len(module().trajectory_instants(DateRangeModel(start=END - timedelta(days=days), end=END))[0]) for days in range(0, 36_525, 97)}

    assert {days: count for days, count in counts.items() if count > 160} == {}


def test_exactly_160_instants_keep_every_friday_and_one_more_thins_them():
    # From a Thursday, the 158th Friday is 1 + 157 × 7 = 1100 days later.
    start = date(2023, 1, 5)
    full, over = (DateRangeModel(start=start, end=start + timedelta(days=days)) for days in (1_101, 1_108))

    instants, step = module().trajectory_instants(full)
    thinned, thinned_step = module().trajectory_instants(over)

    assert (len(instants), step) == (160, 1)
    assert len(expected_instants(over, 1)) == 161
    assert (thinned, thinned_step) == (expected_instants(over, 2), 2)


def test_two_periods_with_the_same_step_share_their_inner_fridays():
    first = DateRangeModel(start=date(2019, 1, 1), end=END)
    second = DateRangeModel(start=date(2019, 1, 9), end=END - timedelta(days=3))

    (first_instants, first_step), (second_instants, second_step) = module().trajectory_instants(first), module().trajectory_instants(second)

    assert first_step == second_step == 3
    assert set(second_instants[1:-1]) <= set(first_instants)
    assert second_instants[1:-1] == tuple(day for day in first_instants[1:-1] if second.start < day < second.end)


# =============================================================================
# The last instant is today's analytic
# =============================================================================


def book_of(period_days: int) -> tuple[list[Reading], DateRangeModel]:
    """A listing in EUR, one in USD whose rate steps on Sundays, one quoted every day, and the benchmark (9): all with a
    price before the first window of the period."""
    period = DateRangeModel(start=END - timedelta(days=period_days - 1), end=END)
    first = period.start - timedelta(days=period_days + 5)
    days = every_calendar_day(first, END)
    open_days = [day for day in days if day.weekday() < 5 or day == first]
    rates = {day: str(Decimal(88 + index % 7) / 100) for index, day in enumerate(day for day in days if day.weekday() == 6 or day == first)}
    return [asset(1, closes(open_days, 1)), asset(2, closes(open_days, 2), usd=rates), asset(3, closes(days, 3)), asset(9, closes(open_days, 9))], period


@pytest.mark.parametrize("period_days", [91, 182, 365, 1095])
def test_the_last_instant_on_the_period_window_equals_todays_analytic(period_days):
    """«Periodo»: the last window is the period itself, so the last point is what the risk page measures today."""
    readings, period = book_of(period_days)
    scope, everyone, rate, target = (1, 2, 3), (1, 2, 3, 9), 0.03, 0.02
    today = prepare_asset_series_set_from_readings(readings, requested_range=period, target_currency="EUR")
    assert today.baseline_date == period.start - timedelta(days=1), "premise: every asset has a price before the period"
    factor = today.annualization_factor
    returns = {item.returns.asset_id: [point.value for point in item.returns.points] for item in today.series}
    summaries = {asset_id: metrics.comparison_summary(returns[asset_id], returns[9], factor) for asset_id in scope}
    today_context = context_of(scope, period=period, prepared=today)
    todays_points = {item.asset_id: item for item in compute("asset_set_risk_return", today_context, risk_free_annual_rate=rate).output.items}
    todays_comparison = compute("asset_set_comparison", today_context, comparison_asset_id=9, risk_free_annual_rate=rate, target_annual_return=target).output

    trajectory = build(readings, period, module().trajectory_window_days(None, period))

    # Before rounding: the last row of every track.
    assert (trajectory.window_days, trajectory.windows.instants[-1]) == (period_days, END)
    assert (trajectory.windows.counts[-1], trajectory.windows.annualization[-1]) == (today.n_observations, factor)
    for asset_id in everyone:
        samples = trajectory.tracks[asset_id].samples
        positions, ratios = window_positions(samples), window_ratios(samples, annual_risk_free_rate=rate, annual_target_return=target)
        measured = (positions.volatility[-1], positions.expected_return[-1], positions.window_return[-1], ratios.sharpe[-1], ratios.sortino[-1])
        assert measured == pytest.approx(
            (
                metrics.annualized_volatility(returns[asset_id], factor),
                metrics.annualized_expected_return(returns[asset_id], factor),
                metrics.compounded_return(returns[asset_id]),
                metrics.annualized_sharpe(returns[asset_id], factor, annual_risk_free_rate=rate),
                metrics.annualized_sortino(returns[asset_id], factor, annual_target_return=target),
            ),
            rel=1e-12,
        ), asset_id
    for asset_id in scope:
        against = window_comparison(trajectory.tracks[asset_id].samples, trajectory.tracks[9].samples)
        for name in ("active_return", "tracking_error", "information_ratio", "correlation", "beta"):
            assert getattr(against, name)[-1] == pytest.approx(getattr(summaries[asset_id], name), rel=1e-12), (asset_id, name)

    # The answers.
    positions = layer(POSITIONS, trajectory, scope, comparison_asset_id=9).output.subjects
    ratios = layer(RATIOS, trajectory, scope, comparison_asset_id=9, risk_free_annual_rate=rate, target_annual_return=target).output.subjects
    against = layer(BENCHMARK, trajectory, scope, comparison_asset_id=9).output.subjects
    for asset_id in scope:
        point, ratio, item = positions[f"asset:{asset_id}"].points[END], ratios[f"asset:{asset_id}"].points[END], todays_points[asset_id]
        assert (point.x, point.y) == pytest.approx((item.volatility, item.expected_annual_return), abs=PUBLISHED, rel=0)
        assert ratio.capital_market_line_slope == pytest.approx(item.capital_market_line_slope, abs=PUBLISHED, rel=0)
        assert ratio.sharpe == pytest.approx(metrics.annualized_sharpe(returns[asset_id], factor, annual_risk_free_rate=rate), abs=PUBLISHED, rel=0)
        assert ratio.sortino == pytest.approx(metrics.annualized_sortino(returns[asset_id], factor, annual_target_return=target), abs=PUBLISHED, rel=0)
    for item in todays_comparison.items:
        for name in ("active_return", "tracking_error", "information_ratio", "correlation", "beta"):
            assert getattr(against[f"asset:{item.asset_id}"].points[END], name) == pytest.approx(getattr(item, name), abs=PUBLISHED, rel=0), (item.asset_id, name)
    point, ratio = positions["asset:9"].points[END], ratios["asset:9"].points[END]
    assert (point.x, point.y) == pytest.approx((todays_comparison.comparison_volatility, todays_comparison.comparison_expected_annual_return), abs=PUBLISHED, rel=0)
    assert (ratio.sharpe, ratio.sortino, ratio.capital_market_line_slope) == pytest.approx((todays_comparison.comparison_sharpe, todays_comparison.comparison_sortino, todays_comparison.capital_market_line_slope), abs=PUBLISHED, rel=0)


# =============================================================================
# Who has a point on which day
# =============================================================================

WINTER = DateRangeModel(start=date(2026, 1, 1), end=END)


def test_a_young_asset_has_no_key_before_a_full_window():
    # First price on Friday 14 November 2025; 91 days later is Friday 13 February.
    young = asset(2, closes(weekdays(date(2025, 11, 14), END), 2))
    trajectory = build([asset(1, closes(weekdays(date(2025, 9, 1), END), 1)), young], WINTER)

    subjects = layer(POSITIONS, trajectory, (1, 2)).output.subjects

    february, march = [date(2026, 2, day) for day in (13, 20, 27)], [date(2026, 3, day) for day in (6, 13, 20, 27)]
    assert list(subjects["asset:2"].points) == [*february, *march]
    assert absences(subjects["asset:2"].absent) == [(NO_FULL_WINDOW, date(2026, 1, 1), date(2026, 2, 6))]
    assert tuple(subjects["asset:1"].points) == trajectory.windows.instants
    assert subjects["asset:1"].absent == []


def weekend_repeat(prices: dict[date, str]) -> dict[date, str]:
    """The prices with a row stored on Saturday 31 January that repeats Friday's close: a carry, not a quote."""
    return prices | {date(2026, 1, 31): prices[date(2026, 1, 30)]}


@pytest.mark.parametrize(
    ("own_quotes", "stored", "present"),
    [
        pytest.param(20, dict, True, id="twenty"),
        pytest.param(19, dict, False, id="nineteen"),
        pytest.param(19, weekend_repeat, False, id="nineteen-and-a-weekend-repeat"),
    ],
)
def test_the_floor_counts_the_assets_own_quotes(own_quotes, stored, present):
    """The last window has 65 days thanks to the other asset. The quote on its baseline is a reference, not an observation,
    though the window of the week before makes that day one of the calendar's; the quote on the instant counts."""
    week_before = END - timedelta(days=7)
    january = weekdays(date(2026, 1, 5), date(2026, 1, 30))[-(own_quotes - 1) :]
    sparse = asset(2, stored(closes([BASELINE, *january, END], 2)))
    trajectory = build([asset(1, closes(weekdays(BASELINE - timedelta(days=7), END), 1)), sparse], DateRangeModel(start=week_before, end=END))

    track = trajectory.tracks[2]

    assert trajectory.windows.instants == (week_before, END)
    assert trajectory.windows.counts.tolist() == [65, 65]
    assert track.sessions[-1] == own_quotes
    assert track.samples.present.tolist() == [False, present]
    assert absences(track.absences) == [(NO_FULL_WINDOW, week_before, week_before)] + ([] if present else [(TOO_FEW, END, END)])


def foreign_with_holes(asset_id: int, days: Sequence[date], *holes: date) -> Reading:
    """A USD asset quoted on ``holes`` in a currency without a rate, which the price query leaves unconverted: those days are nobody's."""
    dense = dense_asset(asset_id, closes(days, asset_id), usd={days[0]: "0.90"}, first=days[0])
    return Reading(FAPriceQueryResult(asset_id=asset_id, prices=[FAPricePoint(date=point.date, close=point.close, currency="GBP", source_plugin_key="fixture") if point.date in holes else point for point in dense.prices]))


def test_a_quote_on_a_day_left_out_of_the_calendar_is_no_session():
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), foreign_with_holes(2, OPEN_DAYS, date(2026, 2, 4))], ONE_DAY)

    assert trajectory.windows.counts.tolist() == [64]
    assert trajectory.tracks[1].sessions == (64,)


def patchy(asset_id: int) -> Reading:
    """One quote on 2 June 2025, then every weekday from 1 October to 31 December, then nothing."""
    return asset(asset_id, closes([date(2025, 6, 2), *weekdays(date(2025, 10, 1), date(2025, 12, 31))], asset_id))


PATCHY_PERIOD = DateRangeModel(start=date(2025, 8, 1), end=END)
# Until 31 August the window opens before 2 June. The 20th quote of October is on the 28th; the last 20 of December start on
# the 4th, which leaves the window on 5 March.
PATCHY_ABSENCES = [
    (NO_FULL_WINDOW, date(2025, 8, 1), date(2025, 8, 29)),
    (TOO_FEW, date(2025, 9, 5), date(2025, 10, 24)),
    (TOO_FEW, date(2026, 3, 6), END),
]
PATCHY_DAYS = [day for day in weekdays(date(2025, 10, 31), date(2026, 2, 27)) if day.weekday() == 4]


def test_the_absences_say_why_one_stretch_at_a_time():
    """In August both conditions fail and the missing baseline is the one named; the two stretches with few quotes stay
    apart, because the asset is there between them."""
    trajectory = build([asset(1, closes(weekdays(date(2025, 4, 1), END), 1)), patchy(2)], PATCHY_PERIOD)

    subject = layer(POSITIONS, trajectory, (1, 2)).output.subjects["asset:2"]

    assert absences(trajectory.tracks[2].absences) == PATCHY_ABSENCES
    assert absences(subject.absent) == PATCHY_ABSENCES
    assert list(subject.points) == PATCHY_DAYS


def test_the_three_layers_have_the_same_keys():
    trajectory = build([asset(1, closes(weekdays(date(2025, 4, 1), END), 1)), patchy(2), asset(9, closes(weekdays(date(2025, 4, 1), END), 9))], PATCHY_PERIOD)

    outputs = {code: layer(code, trajectory, (1, 2), comparison_asset_id=9).output for code in LAYERS}

    keys = {code: {key: list(subject.points) for key, subject in output.subjects.items()} for code, output in outputs.items()}
    assert keys[POSITIONS] == {"asset:1": list(trajectory.windows.instants), "asset:2": PATCHY_DAYS, "asset:9": list(trajectory.windows.instants)}
    assert keys[RATIOS] == keys[POSITIONS]
    assert keys[BENCHMARK] == {key: days for key, days in keys[POSITIONS].items() if key != "asset:9"}
    for output in outputs.values():
        assert (output.window_days, output.step_weeks, output.calendar_id, tuple(output.instants)) == (91, 1, trajectory.calendar_id, trajectory.windows.instants)


def test_a_day_without_the_benchmark_has_a_position_and_no_comparison():
    trajectory = build([asset(1, closes(weekdays(date(2025, 4, 1), END), 1)), patchy(9)], PATCHY_PERIOD)

    positions, ratios, against = (layer(code, trajectory, (1,), comparison_asset_id=9).output.subjects for code in LAYERS)

    assert list(positions["asset:1"].points) == list(ratios["asset:1"].points) == list(trajectory.windows.instants)
    assert {key: list(subject.points) for key, subject in against.items()} == {"asset:1": PATCHY_DAYS}


def test_an_asset_with_no_point_stays_with_its_reason():
    """Not an excluded asset: it has prices, just not a full window yet."""
    newborn = asset(2, closes(weekdays(date(2026, 3, 2), END), 2))
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), newborn], ONE_DAY)

    computation = layer(POSITIONS, trajectory, (1, 2))

    subject = computation.output.subjects["asset:2"]
    assert (subject.points, absences(subject.absent)) == ({}, [(NO_FULL_WINDOW, END, END)])
    assert computation.excluded_assets == ()


def test_a_long_period_thins_its_instants():
    period = DateRangeModel(start=date(2021, 3, 28), end=END)  # five years: 261 Fridays
    trajectory = build([asset(1, closes(weekdays(date(2020, 12, 1), END), 1))], period)

    output = layer(POSITIONS, trajectory, (1,)).output

    assert output.step_weeks == 2
    assert tuple(output.instants) == expected_instants(period, 2)
    assert len(output.instants) < 160
    assert list(output.subjects["asset:1"].points) == output.instants


# =============================================================================
# The numbers of a point
# =============================================================================


def test_the_volatility_error_counts_the_assets_own_sessions():
    """Beside an asset quoted every day the window has 91 observations, of which 65 are this asset's own: a carried price
    says nothing new about its volatility. The error of the expected return counts the time that passed: 91 days."""
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), asset(2, closes(every_calendar_day(BASELINE, END), 2))], ONE_DAY)
    volatility = window_positions(trajectory.tracks[1].samples).volatility[0]

    points = {key: subject.points[END] for key, subject in layer(POSITIONS, trajectory, (1, 2)).output.subjects.items()}

    assert trajectory.windows.counts.tolist() == [91]
    assert (trajectory.tracks[1].sessions, trajectory.tracks[2].sessions) == ((65,), (91,))
    assert points["asset:1"].x == round(volatility, 6)
    assert points["asset:1"].x_err == round(volatility / math.sqrt(2 * 65), 6)
    assert points["asset:1"].y_err == round(volatility / math.sqrt(91 / 365), 6)


def test_the_ratios_layer_changes_with_the_rate_alone():
    readings, period = book_of(91)
    today = prepare_asset_series_set_from_readings(readings, requested_range=period, target_currency="EUR")
    returns = next([point.value for point in item.returns.points] for item in today.series if item.returns.asset_id == 1)
    trajectory = build(readings, period)

    def ratios(**rates):
        return {day: (point.sharpe, point.sortino, point.capital_market_line_slope) for day, point in layer(RATIOS, trajectory, (1,), **rates).output.subjects["asset:1"].points.items()}

    plain, with_rate, with_target = ratios(), ratios(risk_free_annual_rate=0.03), ratios(target_annual_return=0.03)

    assert plain == ratios(risk_free_annual_rate=0.0, target_annual_return=0.0)
    assert list(plain) == list(with_rate) == list(with_target)
    for day, (sharpe, sortino, slope) in plain.items():
        assert with_rate[day][0] < sharpe and with_rate[day][1] == sortino and with_rate[day][2] < slope, day
        assert with_target[day][0] == sharpe and with_target[day][1] < sortino and with_target[day][2] == slope, day
    assert with_rate[END][0] == pytest.approx(metrics.annualized_sharpe(returns, today.annualization_factor, annual_risk_free_rate=0.03), abs=PUBLISHED, rel=0)
    assert with_target[END][1] == pytest.approx(metrics.annualized_sortino(returns, today.annualization_factor, annual_target_return=0.03), abs=PUBLISHED, rel=0)
    # The other two layers know no rate at all.
    for code in (POSITIONS, BENCHMARK):
        assert {"risk_free_annual_rate", "target_annual_return"}.isdisjoint(analytic(code).params_model.model_fields)


def test_an_undefined_measure_is_null_and_named_in_a_warning():
    """Asset 2 never moves, nor does the benchmark: no Sharpe, no Sortino, no line, no beta, no correlation. A volatility of
    zero is a measure like any other."""
    still = dict.fromkeys(OPEN_DAYS, "50")
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), asset(2, still), asset(9, still)], ONE_DAY)

    positions, ratios, against = (layer(code, trajectory, (1, 2), comparison_asset_id=9) for code in LAYERS)

    assert (positions.output.subjects["asset:2"].points[END].x, positions.warnings) == (0.0, ())
    assert ratios.output.subjects["asset:2"].points[END].model_dump() == {"sharpe": None, "sortino": None, "capital_market_line_slope": None}
    assert None not in ratios.output.subjects["asset:1"].points[END].model_dump().values()
    assert {warning.code: sorted(warning.details["asset_ids"]) for warning in ratios.warnings} == {"sharpe_undefined": [2, 9], "sortino_undefined": [2, 9]}
    assert {warning.message_i18n_key for warning in ratios.warnings} == {"risk.warnings.sharpe_undefined_assets", "risk.warnings.sortino_undefined_assets"}
    moving, unmoving = (against.output.subjects[key].points[END] for key in ("asset:1", "asset:2"))
    assert (moving.beta, moving.correlation) == (unmoving.beta, unmoving.correlation) == (None, None)
    assert moving.information_ratio is not None
    assert (unmoving.active_return, unmoving.tracking_error, unmoving.information_ratio) == (0.0, 0.0, None)
    assert {warning.code: sorted(warning.details["asset_ids"]) for warning in against.warnings} == {"comparison_beta_undefined": [1, 2], "comparison_correlation_undefined": [1, 2]}


def test_a_measure_undefined_in_the_past_raises_no_warning():
    days = weekdays(date(2025, 9, 1), END)
    late_mover = asset(1, dict.fromkeys(days, "100") | closes([day for day in days if day >= date(2026, 1, 5)], 1))
    trajectory = build([late_mover], WINTER)

    computation = layer(RATIOS, trajectory, (1,))

    points = computation.output.subjects["asset:1"].points
    assert (points[date(2026, 1, 2)].sharpe, points[END].sharpe is None) == (None, False)
    assert computation.warnings == ()


# =============================================================================
# The benchmark
# =============================================================================


def test_a_benchmark_outside_the_scope_is_a_subject_of_its_own():
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), asset(9, closes(OPEN_DAYS, 9))], ONE_DAY)

    subjects = layer(POSITIONS, trajectory, (1,), comparison_asset_id=9).output.subjects

    assert {key: (subject.asset_id, subject.label, subject.role) for key, subject in subjects.items()} == {"asset:1": (1, "Asset 1", "asset"), "asset:9": (9, "Asset 9", "benchmark")}
    # Nobody asked for it: it is not there, though the readings hold it.
    assert set(layer(POSITIONS, trajectory, (1,)).output.subjects) == {"asset:1"}


def test_a_benchmark_inside_the_scope_is_there_once_and_as_an_asset():
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), asset(2, closes(OPEN_DAYS, 2))], ONE_DAY)

    positions, ratios, against = (layer(code, trajectory, (1, 2), comparison_asset_id=2) for code in LAYERS)

    assert {key: subject.role for key, subject in positions.output.subjects.items()} == {"asset:1": "asset", "asset:2": "asset"}
    assert set(ratios.output.subjects) == {"asset:1", "asset:2"}
    assert set(against.output.subjects) == {"asset:1"}


def test_without_a_track_of_the_benchmark_only_its_own_layer_is_unavailable():
    never_priced = Reading(FAPriceQueryResult(asset_id=9, prices=[]))
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), never_priced], ONE_DAY)

    for code in (POSITIONS, RATIOS):
        assert set(layer(code, trajectory, (1,), comparison_asset_id=9).output.subjects) == {"asset:1"}
    with pytest.raises(RiskUnavailableError) as refused:
        layer(BENCHMARK, trajectory, (1,), comparison_asset_id=9)
    assert refused.value.code == RiskErrorCode.DATA_UNAVAILABLE


# =============================================================================
# The answer around the points
# =============================================================================


def test_an_asset_without_a_price_has_no_track_and_is_in_the_data_quality():
    trajectory = build([asset(1, closes(OPEN_DAYS, 1)), Reading(FAPriceQueryResult(asset_id=2, prices=[]))], ONE_DAY)

    assert set(trajectory.tracks) == {1}
    assert [(item.asset_id, item.reason) for item in trajectory.data_quality.unusable_assets] == [(2, DataQualityExclusionReason.MISSING_PRICE)]


def test_every_figure_has_six_decimals_and_no_negative_zero():
    """Both assets go between 100 and 101; the second ends one hundred-thousandth below 100, a return of −1e-7."""
    steady = {day: "100" if index % 2 == 0 else "101" for index, day in enumerate([BASELINE, *OPEN_DAYS[1:-1]])} | {END: "100"}
    trajectory = build([asset(1, steady), asset(2, steady | {END: "99.99999"})], ONE_DAY)
    assert -5e-7 < window_positions(trajectory.tracks[2].samples).window_return[0] < 0

    outputs = [layer(code, trajectory, (1, 2), comparison_asset_id=1).output for code in LAYERS]

    figures = [value for output in outputs for value in floats_of(output.model_dump())]
    assert len(figures) > 10
    assert [value for value in figures if round(value, 6) != value or (value == 0 and math.copysign(1, value) < 0)] == []
    assert outputs[0].subjects["asset:2"].points[END].window_return == outputs[2].subjects["asset:2"].points[END].active_return == 0.0


@pytest.mark.parametrize("code", LAYERS)
def test_an_output_survives_the_wire(code):
    """Absences, nulls and dates as keys included."""
    readings = [asset(1, dict.fromkeys(weekdays(date(2025, 4, 1), END), "50")), patchy(2), asset(9, closes(weekdays(date(2025, 4, 1), END), 9))]
    output = layer(code, build(readings, PATCHY_PERIOD), (1, 2), comparison_asset_id=9).output

    restored = TypeAdapter(RiskAnalyticOutput).validate_json(output.model_dump_json())

    assert output.kind == code
    assert restored == output


def result_of(code: str, trajectory, scope: Sequence[int], *, scope_kind: RiskScopeKind = RiskScopeKind.ASSET_SET, **params):
    """The whole result the service would build from the layer."""
    plugin = analytic(code)
    plan = AnalyticPlan(request=RiskAnalyticRequest(instance_id="layer", analytic_code=code), analytic_class=plugin, analytic=plugin(), params=plugin.validate_params(params))
    context = context_of(scope, scope_kind=scope_kind, trajectory=trajectory)
    assert available_observations(plan, context) is None
    return success_result(plan=plan, context=context, computation=compute(code, context, **params))


@pytest.mark.parametrize("scope_kind", [RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO])
@pytest.mark.parametrize("code", LAYERS)
def test_the_metadata_describe_the_last_window(code, scope_kind):
    """The period ends on Sunday 22 March: its last window opens on Sunday 21 December and closes on Friday the 20th, 65
    weekdays in 89 days, none left out. The returns are of prices, whatever the scope."""
    days = weekdays(date(2025, 11, 3), date(2026, 3, 20))
    trajectory = build([asset(1, closes(days, 1)), asset(9, closes(days, 9))], DateRangeModel(start=date(2026, 3, 2), end=date(2026, 3, 22)))

    metadata = result_of(code, trajectory, (1,), scope_kind=scope_kind, comparison_asset_id=9).metadata

    assert (metadata.n_observations, metadata.calendar_days, metadata.annualization_factor) == (65, 89, 65 * 365 / 89)
    assert (metadata.analyzed_range.start, metadata.analyzed_range.end, metadata.coverage) == (date(2025, 12, 22), date(2026, 3, 20), 1.0)
    assert (metadata.return_basis, metadata.comparison_asset_id, metadata.algorithm_version) == (RiskReturnBasis.PRICE_ONLY, 9, "1.0.0")


@pytest.mark.parametrize(
    ("holes", "first", "observations"),
    [
        pytest.param([date(2026, 2, 4)], date(2025, 12, 29), 64, id="one"),
        pytest.param([date(2026, 2, 6), date(2026, 2, 9)], date(2025, 12, 29), 63, id="a-friday-and-the-monday-after"),
        pytest.param([date(2026, 2, 3), date(2026, 2, 4), date(2026, 2, 5)], date(2025, 12, 29), 62, id="three-in-a-row"),
        pytest.param([date(2025, 12, 23), BASELINE], date(2025, 12, 29), 65, id="before-the-last-window"),
        pytest.param([date(2025, 12, 24), BASELINE, date(2025, 12, 29)], date(2025, 12, 30), 64, id="across-its-start"),
    ],
)
def test_the_coverage_counts_the_days_left_out_of_the_last_window(holes, first, observations):
    """The last window has 65 weekdays, from 29 December to 27 March; the one of the week before starts a week earlier. A
    day somebody quoted but nobody can use lowers the coverage, only when it is one of the last window's."""
    days = weekdays(BASELINE - timedelta(days=7), END)
    trajectory = build([asset(1, closes(days, 1)), foreign_with_holes(2, days, *holes)], DateRangeModel(start=END - timedelta(days=7), end=END))
    assert trajectory.windows.counts[0] == 65 - sum(day <= END - timedelta(days=7) for day in holes), "premise: every hole of the first window is a day less there"

    metadata = result_of(POSITIONS, trajectory, (1, 2)).metadata

    assert (metadata.analyzed_range.start, metadata.analyzed_range.end) == (first, END)
    assert (metadata.n_observations, metadata.coverage) == (observations, pytest.approx(observations / 65))


def test_the_ratios_say_the_rate_they_charged():
    trajectory = build([asset(1, closes(OPEN_DAYS, 1))], ONE_DAY)

    metadata = result_of(RATIOS, trajectory, (1,), risk_free_annual_rate=0.03).metadata

    assert (metadata.risk_free.annual_rate, metadata.risk_free.currency) == (0.03, "EUR")


def test_a_last_window_without_a_quote_has_no_annualization():
    """The only asset stopped in November: the last window holds nothing, and says so instead of a NaN."""
    stopped = asset(1, closes(weekdays(date(2025, 6, 2), date(2025, 11, 28)), 1))
    trajectory = build([stopped], DateRangeModel(start=date(2025, 11, 1), end=END))
    assert trajectory.windows.counts[-1] == 0 < trajectory.windows.counts[0]

    result = result_of(POSITIONS, trajectory, (1,))

    assert date(2025, 11, 28) in result.output.subjects["asset:1"].points
    assert (result.metadata.n_observations, result.metadata.calendar_days, result.metadata.annualization_factor) == (0, 0, None)


@pytest.mark.parametrize("code", LAYERS)
def test_without_a_track_in_the_scope_a_layer_is_unavailable(code):
    analytic(code)
    trajectory = build([Reading(FAPriceQueryResult(asset_id=1, prices=[])), asset(9, closes(OPEN_DAYS, 9))], ONE_DAY)

    for context in (context_of((1,)), context_of((1,), trajectory=trajectory)):
        with pytest.raises(RiskUnavailableError) as refused:
            compute(code, context, comparison_asset_id=9)
        assert refused.value.code == RiskErrorCode.DATA_UNAVAILABLE


# =============================================================================
# The declarations
# =============================================================================


@pytest.mark.parametrize(("code", "name"), [(POSITIONS, "trajectoryPositions"), (RATIOS, "trajectoryRatios"), (BENCHMARK, "trajectoryBenchmark")])
def test_what_a_layer_declares(code, name):
    plugin = analytic(code)

    assert set(plugin.supported_scopes) == {RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO}
    assert plugin.supported_modes == (RiskMode.HISTORICAL,)
    assert (plugin.output_kind, plugin.series_inputs, plugin.min_observations) == (code, RiskSeriesInputs.SCOPE_ASSETS, RISK_MIN_OBSERVATIONS)
    assert (plugin.name_i18n_key, plugin.description_i18n_key) == (f"risk.analytics.{name}.name", f"risk.analytics.{name}.description")


@pytest.mark.parametrize("code", LAYERS)
def test_the_parameters_of_a_layer(code):
    plugin = analytic(code)

    assert plugin.validate_params({"comparison_asset_id": 9}).window_days is None
    for window_days in (91, 1095):
        assert plugin.validate_params({"comparison_asset_id": 9, "window_days": window_days}).window_days == window_days
    for wrong in ({"window_days": 90}, {"window_days": 1096}, {"comparison_asset_id": 0}, {"surprise": 1}):
        with pytest.raises(ValidationError):
            plugin.validate_params({"comparison_asset_id": 9} | wrong)


def test_only_the_benchmark_layer_needs_a_benchmark():
    for code in (POSITIONS, RATIOS):
        assert analytic(code).validate_params({}).comparison_asset_id is None
    benchmark = analytic(BENCHMARK)

    for wrong in ({}, {"comparison_asset_id": None}):
        with pytest.raises(ValidationError):
            benchmark.validate_params(wrong)


def test_the_rates_of_the_ratios_start_at_zero_and_stay_above_a_total_loss():
    ratios = analytic(RATIOS)

    params = ratios.validate_params({})

    assert (params.risk_free_annual_rate, params.target_annual_return) == (0.0, 0.0)
    for name in ("risk_free_annual_rate", "target_annual_return"):
        with pytest.raises(ValidationError):
            ratios.validate_params({name: -1.0})
