"""Hand-derived mathematics and orchestration tests for rolling risk signals."""

from __future__ import annotations

import math
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.schemas.common import BackwardFillInfo, DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.prices import AssetBackwardFillInfo
from backend.app.schemas.risk.series import AssetReturnPoint, AssetReturnSeries, AssetValuationPoint, AssetValuationSeries, PreparedAssetSeries, PreparedAssetSeriesSet
from backend.app.schemas.signals.inputs import SignalExecutionContext, SignalPricePoint
from backend.app.schemas.signals.outputs import SignalAreaSeries
from backend.app.schemas.signals.result import SignalRequest
from backend.app.schemas.signals.vocabulary import SignalAvailabilityReason, SignalCalendarReturnPointStatus, SignalDomain, SignalErrorCode, SignalStatus, SignalWarningCode
from backend.app.services import signal_plugins as signal_plugins_package
from backend.app.services.risk import rolling as rolling_helpers
from backend.app.services.risk.metrics import (
    annualized_downside_deviation,
    annualized_sharpe,
    annualized_volatility,
    beta,
    compounded_return,
    daily_risk_free_rate,
    omega_ratio,
    sample_covariance,
    sample_variance,
    underwater_drawdown,
)
from backend.app.services.signal_plugins.calendar_rolling_return.plugin import (
    CalendarRollingReturnParams,
    CalendarRollingReturnPlugin,
)
from backend.app.services.signal_plugins.drawdown.plugin import (
    DrawdownParams,
    DrawdownPlugin,
)
from backend.app.services.signals import risk_adapters as signal_helpers
from backend.app.services.signals.base import SignalUnavailableError
from backend.app.services.signals.execution import SignalPreparedSeriesBundle
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.services.signals.service import SignalService


def _facts(model) -> dict:
    """Every field of the model as the process holds it, the ones that left the wire (CF-7a) included."""
    return {name: getattr(model, name) for name in type(model).model_fields}


def _dates(count: int) -> list[date]:
    start = date(2026, 1, 1)
    return [start + timedelta(days=offset) for offset in range(count)]


def _prepared_series(
    asset_id: int,
    dates: list[date],
    prices: list[float],
    *,
    currency: str = "EUR",
) -> PreparedAssetSeries:
    valuations = AssetValuationSeries(
        asset_id=asset_id,
        target_currency=currency,
        points=[
            AssetValuationPoint(
                valuation_date=point_date,
                effective_price_date=point_date,
                is_price_carried_forward=False,
                native_close=Decimal(str(price)),
                native_currency=currency,
                target_close=Decimal(str(price)),
                target_currency=currency,
                price_source="risk_fixture",
            )
            for point_date, price in zip(dates, prices, strict=True)
        ],
    )
    returns = AssetReturnSeries(
        asset_id=asset_id,
        target_currency=currency,
        points=[
            AssetReturnPoint(
                date=current_date,
                previous_valuation_date=previous_date,
                value=current_price / previous_price - 1.0,
            )
            for previous_date, current_date, previous_price, current_price in zip(
                dates[:-1],
                dates[1:],
                prices[:-1],
                prices[1:],
                strict=True,
            )
        ],
    )
    return PreparedAssetSeries(valuations=valuations, returns=returns)


def _prepared_set(
    *series: PreparedAssetSeries,
) -> PreparedAssetSeriesSet:
    dates = [point.valuation_date for point in series[0].valuations.points]
    return PreparedAssetSeriesSet(
        requested_range=DateRangeModel(start=dates[0], end=dates[-1]),
        baseline_date=dates[0],
        effective_range=DateRangeModel(start=dates[1], end=dates[-1]),
        target_currency=series[0].valuations.target_currency,
        series=list(series),
        joint_valuation_dates=dates,
        joint_return_dates=dates[1:],
        n_observations=len(dates) - 1,
        calendar_days=(dates[-1] - dates[0]).days,
        annualization_factor=(len(dates) - 1) * 365 / (dates[-1] - dates[0]).days,
        calendar_coverage=1.0,
        data_quality=DataQualityReport(),
        fx_fingerprint="0" * 64,
    )


def _price_points(dates: list[date], prices: list[float]) -> list[SignalPricePoint]:
    return [SignalPricePoint(date=point_date, close=Decimal(str(price))) for point_date, price in zip(dates, prices, strict=True)]


def _context(dates: list[date]) -> SignalExecutionContext:
    return SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=DateRangeModel(start=dates[3], end=dates[-1]),
        source_reference="risk-fixture",
        target_currency="EUR",
    )


def test_risk_metrics_match_hand_derived_formulas():
    assert compounded_return([0.1, -0.1]) == pytest.approx(-0.01)
    assert sample_variance([1.0, 2.0, 3.0]) == pytest.approx(1.0)
    assert sample_covariance([1.0, 2.0, 3.0], [2.0, 4.0, 6.0]) == pytest.approx(2.0)
    assert annualized_volatility([0.1, -0.1], 365.0) == pytest.approx(math.sqrt(0.02) * math.sqrt(365.0))
    assert daily_risk_free_rate(0.05, 365.0) == pytest.approx((1.05 ** (1 / 365)) - 1)

    daily_rf = daily_risk_free_rate(0.05, 365.0)
    returns = [0.01, 0.02, 0.03]
    expected_sharpe = (sum(returns) / len(returns) - daily_rf) / math.sqrt(0.0001) * math.sqrt(365.0)
    assert annualized_sharpe(
        returns,
        365.0,
        annual_risk_free_rate=0.05,
    ) == pytest.approx(expected_sharpe)
    assert beta([0.02, -0.04, 0.06], [0.01, -0.02, 0.03]) == pytest.approx(2.0)
    assert beta([0.02, -0.04, 0.06], [0.0, 0.0, 0.0]) is None
    assert underwater_drawdown([100.0, 120.0, 90.0, 108.0, 130.0]) == pytest.approx([0.0, 0.0, -0.25, -0.1, 0.0])


@pytest.mark.asyncio
async def test_signal_service_computes_four_risk_plugins_from_prepared_series():
    """The prepared-series risk signals, all four in one batch. RISK_ROLLING_RETURN was the fifth
    until developer's decision 29 (CP-10a): the one Rolling Return is now the calendar plugin, which
    reads no prepared series and is exercised in the I10 section below."""
    dates = _dates(7)
    primary_prices = [100.0, 110.0, 99.0, 118.8, 112.86, 129.789, 119.40588]
    comparison_prices = [
        100.0,
        105.0,
        99.75,
        109.725,
        106.981875,
        115.005515625,
        110.405295,
    ]
    primary = _prepared_series(1, dates, primary_prices)
    comparison = _prepared_series(2, dates, comparison_prices)
    primary_set = _prepared_set(primary)
    pair_set = _prepared_set(primary, comparison)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: primary_set, 2: pair_set},
    )
    requests = [
        SignalRequest(
            instance_id="drawdown",
            signal_code="RISK_DRAWDOWN",
        ),
        SignalRequest(
            instance_id="volatility",
            signal_code="RISK_ROLLING_VOLATILITY",
            params={"window": 2},
        ),
        SignalRequest(
            instance_id="sharpe",
            signal_code="RISK_ROLLING_SHARPE",
            params={"window": 2, "risk_free_annual_rate": 0.0},
        ),
        SignalRequest(
            instance_id="beta",
            signal_code="RISK_ROLLING_BETA",
            params={"window": 2, "comparison_asset_id": 2},
        ),
    ]

    results = await SignalService().compute(
        requests,
        _price_points(dates, primary_prices),
        _context(dates),
        prepared_series_bundle=bundle,
    )

    assert [result.status for result in results] == [SignalStatus.OK] * 4
    assert all(result.risk_metadata is not None for result in results)
    assert all(result.data_quality is not None for result in results)
    assert results[-1].risk_metadata.comparison_asset_id == 2
    assert results[-1].series[0].points[-1].value == pytest.approx(2.0)
    assert results[0].series[0].points[-1].value == pytest.approx(-8.0)
    assert isinstance(results[0].series[0], SignalAreaSeries)


@pytest.mark.asyncio
async def test_prepared_risk_signals_keep_the_carried_days_of_their_joint_calendar():
    """Quote-day filtering is for the indicators (developer's decision of 30/09/2026).

    A prepared risk signal computes on its joint calendar, where a day quoted by the comparison
    carries the primary's last price. The four prepared plugins opt out of quote days and the
    service never filters their input: the carried day stays in the input and in the output.
    """
    dates = _dates(7)
    carried_day = dates[3]
    primary_prices = [100.0, 110.0, 99.0, 99.0, 112.86, 129.789, 119.40588]  # the carried day repeats the day before
    comparison_prices = [100.0, 105.0, 99.75, 109.725, 106.981875, 115.005515625, 110.405295]
    quoted = _prepared_series(1, dates, primary_prices)
    carried_points = [point.model_copy(update={"effective_price_date": dates[2], "is_price_carried_forward": True}) if point.valuation_date == carried_day else point for point in quoted.valuations.points]
    primary = quoted.model_copy(update={"valuations": quoted.valuations.model_copy(update={"points": carried_points})})
    comparison = _prepared_series(2, dates, comparison_prices)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: _prepared_set(primary), 2: _prepared_set(primary, comparison)},
    )
    requests = [
        SignalRequest(instance_id="drawdown", signal_code="RISK_DRAWDOWN"),
        SignalRequest(instance_id="volatility", signal_code="RISK_ROLLING_VOLATILITY", params={"window": 2}),
        SignalRequest(instance_id="sharpe", signal_code="RISK_ROLLING_SHARPE", params={"window": 2, "risk_free_annual_rate": 0.0}),
        SignalRequest(instance_id="beta", signal_code="RISK_ROLLING_BETA", params={"window": 2, "comparison_asset_id": 2}),
    ]

    results = await SignalService().compute(
        requests,
        _price_points(dates, primary_prices),
        _context(dates),
        prepared_series_bundle=bundle,
    )

    # Premise: the carried day reaches the service as a carried point, not as a quote.
    assert primary.valuations.points[3].is_price_carried_forward is True
    assert [result.status for result in results] == [SignalStatus.OK] * 4, [(result.instance_id, result.error) for result in results]
    for result in results:
        assert [point.date for point in result.series[0].points] == dates[3:], result.instance_id
    by_id = {result.instance_id: result for result in results}
    carried_drawdown = next(point for point in by_id["drawdown"].series[0].points if point.date == carried_day)
    assert carried_drawdown.value == pytest.approx((99.0 / 110.0 - 1) * 100)
    # The carried day's own zero return is inside the two-return window that ends on it.
    carried_volatility = next(point for point in by_id["volatility"].series[0].points if point.date == carried_day)
    assert carried_volatility.value == pytest.approx(abs((99.0 / 110.0 - 1) - (99.0 / 99.0 - 1)) / math.sqrt(2) * math.sqrt(365.0) * 100)


@pytest.mark.asyncio
async def test_flat_comparison_variance_is_unavailable_not_zero():
    dates = _dates(7)
    primary_prices = [100.0, 101.0, 99.0, 102.0, 100.0, 103.0, 101.0]
    comparison_prices = [50.0] * len(dates)
    primary = _prepared_series(1, dates, primary_prices)
    comparison = _prepared_series(2, dates, comparison_prices)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={
            None: _prepared_set(primary),
            2: _prepared_set(primary, comparison),
        },
    )

    result = (
        await SignalService().compute(
            [
                SignalRequest(
                    instance_id="beta",
                    signal_code="RISK_ROLLING_BETA",
                    params={"window": 2, "comparison_asset_id": 2},
                )
            ],
            _price_points(dates, primary_prices),
            _context(dates),
            prepared_series_bundle=bundle,
        )
    )[0]

    assert result.status == SignalStatus.UNAVAILABLE
    assert result.availability.reason_code == SignalAvailabilityReason.UNDEFINED_METRIC
    assert result.series == []


@pytest.mark.asyncio
async def test_partially_flat_sharpe_windows_are_explicitly_partial():
    dates = _dates(7)
    prices = [100.0, 110.0, 99.0, 108.9, 119.79, 107.811, 118.5921]
    primary = _prepared_series(1, dates, prices)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: _prepared_set(primary)},
    )

    result = (
        await SignalService().compute(
            [
                SignalRequest(
                    instance_id="sharpe",
                    signal_code="RISK_ROLLING_SHARPE",
                    params={"window": 2},
                )
            ],
            _price_points(dates, prices),
            _context(dates),
            prepared_series_bundle=bundle,
        )
    )[0]

    assert result.status == SignalStatus.PARTIAL
    assert result.availability.reason_code == SignalAvailabilityReason.PARTIAL_UNDEFINED_METRIC
    assert any(warning.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW for warning in result.warnings)
    assert any(point.value is None for point in result.series[0].points)
    assert any(point.value is not None for point in result.series[0].points)


# --------------------------------------------------------------------------- #
# RN-22: the rolling semi-deviation and the rolling Omega
# --------------------------------------------------------------------------- #
# Up 10 %, down 10 %, up, up, down, up: every two-return window but one holds a loss; the one of two gains has none.
_RN22_PRICES = [100.0, 110.0, 99.0, 108.9, 119.79, 107.811, 118.5921]
_RN22_TARGET = 0.03


async def _rn22_results(prices: list[float], requests: list[SignalRequest]):
    dates = _dates(len(prices))
    primary = _prepared_series(1, dates, prices)
    bundle = SignalPreparedSeriesBundle(primary_asset_id=1, series_sets={None: _prepared_set(primary)})
    results = await SignalService().compute(requests, _price_points(dates, prices), _context(dates), prepared_series_bundle=bundle)
    return {result.instance_id: result for result in results}, primary


@pytest.mark.asyncio
async def test_the_rolling_semi_deviation_and_omega_publish_what_the_one_home_answers_for_each_window():
    """Each visible point is the scalar measure of its own window, around the target the request carries (RN-22)."""
    by_id, primary = await _rn22_results(
        _RN22_PRICES,
        [
            SignalRequest(instance_id="semi", signal_code="RISK_ROLLING_DOWNSIDE_DEVIATION", params={"window": 2, "target_annual_return": _RN22_TARGET}),
            SignalRequest(instance_id="omega", signal_code="RISK_ROLLING_OMEGA", params={"window": 2, "target_annual_return": _RN22_TARGET}),
        ],
    )
    returns = [point.value for point in primary.returns.points]
    factor = 365.0

    semi = by_id["semi"]
    assert semi.status == SignalStatus.OK, semi.error
    for point in semi.series[0].points:
        end = [p.valuation_date for p in primary.valuations.points].index(point.date)
        assert point.value == pytest.approx(annualized_downside_deviation(returns[end - 2 : end], factor, annual_target_return=_RN22_TARGET) * 100.0)

    omega = by_id["omega"]
    for point in omega.series[0].points:
        end = [p.valuation_date for p in primary.valuations.points].index(point.date)
        expected = omega_ratio(returns[end - 2 : end], factor, annual_target_return=_RN22_TARGET)
        assert (point.value is None) == (expected is None)
        if expected is not None:
            assert point.value == pytest.approx(expected)


@pytest.mark.asyncio
async def test_a_window_without_a_loss_leaves_the_omega_undefined_and_partial_and_the_semi_deviation_at_zero():
    """Like the Sharpe at zero volatility: «non definita», said, never a huge number; the semi-deviation is a real 0."""
    by_id, _ = await _rn22_results(
        _RN22_PRICES,
        [
            SignalRequest(instance_id="semi", signal_code="RISK_ROLLING_DOWNSIDE_DEVIATION", params={"window": 2}),
            SignalRequest(instance_id="omega", signal_code="RISK_ROLLING_OMEGA", params={"window": 2}),
        ],
    )

    omega = by_id["omega"]
    assert omega.status == SignalStatus.PARTIAL
    assert omega.availability.reason_code == SignalAvailabilityReason.PARTIAL_UNDEFINED_METRIC
    assert any(warning.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW for warning in omega.warnings)
    assert any(point.value is None for point in omega.series[0].points)
    assert any(point.value is not None for point in omega.series[0].points)

    semi = by_id["semi"]
    assert semi.status == SignalStatus.OK
    assert all(point.value is not None for point in semi.series[0].points)
    assert 0.0 in [point.value for point in semi.series[0].points]


@pytest.mark.asyncio
async def test_a_series_that_never_loses_leaves_the_omega_unavailable_as_an_undefined_metric():
    by_id, _ = await _rn22_results(
        [100.0, 101.0, 103.0, 104.0, 107.0, 108.0, 111.0],
        [SignalRequest(instance_id="omega", signal_code="RISK_ROLLING_OMEGA", params={"window": 2})],
    )

    omega = by_id["omega"]
    assert omega.status == SignalStatus.UNAVAILABLE
    assert omega.availability.reason_code == SignalAvailabilityReason.UNDEFINED_METRIC
    assert omega.series == []


def test_the_semi_deviation_shares_the_volatility_axis_and_the_omega_reads_against_one():
    """Switched on together, the volatility and the semi-deviation are two lines on one axis (Q23 a); the Omega's line
    reads against 1× — above it the window gained more than it lost."""
    volatility = SignalPluginRegistry.get_plugin("RISK_ROLLING_VOLATILITY").output_specs[0]
    semi = SignalPluginRegistry.get_plugin("RISK_ROLLING_DOWNSIDE_DEVIATION").output_specs[0]
    omega = SignalPluginRegistry.get_plugin("RISK_ROLLING_OMEGA").output_specs[0]

    assert semi.axis == volatility.axis
    assert semi.unit == volatility.unit
    assert [level.value for level in omega.default_reference_levels] == [1.0]
    assert omega.axis.key != volatility.axis.key


def test_no_signal_that_reads_the_risk_free_rate_is_offered_on_an_fx_pair():
    """Guard of J-4: the FX pair page does not re-ask its signals when the reader's rate changes (the asset chart does),
    because no signal that reads the rate is offered there. The day one declares the FX domain, give the pair page that
    refresh, then change this test."""
    reading_the_rate = {definition.signal_code: definition.compatible_domains for definition in SignalPluginRegistry.list_definitions() if any(field.get("x-control") == "risk_free_rate" for field in definition.params_schema["properties"].values())}

    assert {"RISK_ROLLING_SHARPE", "RISK_ROLLING_OMEGA", "RISK_ROLLING_DOWNSIDE_DEVIATION"} <= set(reading_the_rate), "barrier: the scan no longer finds the signals that read the rate"
    assert [code for code, domains in reading_the_rate.items() if SignalDomain.FX in domains] == []


@pytest.mark.asyncio
async def test_missing_comparison_bundle_reports_domain_unavailability():
    dates = _dates(7)
    prices = [100.0, 101.0, 99.0, 102.0, 100.0, 103.0, 101.0]
    primary = _prepared_series(1, dates, prices)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: _prepared_set(primary)},
    )

    result = (
        await SignalService().compute(
            [
                SignalRequest(
                    instance_id="beta",
                    signal_code="RISK_ROLLING_BETA",
                    params={"window": 2, "comparison_asset_id": 2},
                )
            ],
            _price_points(dates, prices),
            _context(dates),
            prepared_series_bundle=bundle,
        )
    )[0]

    assert result.status == SignalStatus.UNAVAILABLE
    assert result.availability.reason_code == SignalAvailabilityReason.MISSING_COMPARISON_SERIES


# =============================================================================
# E1 — drawdown full_history: the running peak outlives the visible window
# =============================================================================


@pytest.mark.asyncio
async def test_drawdown_measures_visible_range_against_pre_window_peak():
    """THE E1 discriminating test.

    The series' ABSOLUTE peak (200) sits at dates[0], BEFORE the requested
    visible range (dates[3..6], see _context). With the full-history contract
    the visible drawdown is measured against that historical peak — the first
    visible point is -45%, not 0%. A window-relative implementation (peak =
    max of the visible points = 120) would read -8.3% there instead, so the
    exact values below discriminate the two.
    """
    dates = _dates(7)
    prices = [200.0, 150.0, 100.0, 110.0, 105.0, 120.0, 115.0]
    primary = _prepared_series(1, dates, prices)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: _prepared_set(primary)},
    )

    result = (
        await SignalService().compute(
            [SignalRequest(instance_id="drawdown", signal_code="RISK_DRAWDOWN")],
            _price_points(dates, prices),
            _context(dates),
            prepared_series_bundle=bundle,
        )
    )[0]

    assert result.status == SignalStatus.OK
    points = result.series[0].points
    # Sliced to the visible range: dates[3..6], four points.
    assert [point.date for point in points] == dates[3:]
    # Each visible point measured against the 200 peak: 110/200-1, 105/200-1,
    # 120/200-1, 115/200-1 — never reset to the window's own maximum.
    assert [point.value for point in points] == pytest.approx([-45.0, -47.5, -40.0, -42.5])


def test_drawdown_full_history_default_and_opt_out():
    """DrawdownParams defaults to full_history=True; opting out keeps the
    points-based warm-up (no full-history flag on the requirement/plan)."""
    context = _context(_dates(7))

    default_requirement = DrawdownPlugin.warmup_requirement(DrawdownParams(), context)
    assert DrawdownParams().full_history is True
    assert default_requirement.full_history is True
    assert default_requirement.total_points == 2

    opted_out = DrawdownPlugin.warmup_requirement(DrawdownParams(full_history=False), context)
    assert opted_out.full_history is False

    # Plan level: the opt-out means the fetch path stays on points-derived days.
    service = SignalService()
    plan_full = service.prepare_plan([SignalRequest(instance_id="dd", signal_code="RISK_DRAWDOWN")], context)
    assert plan_full.requires_full_history is True
    plan_windowed = service.prepare_plan(
        [SignalRequest(instance_id="dd", signal_code="RISK_DRAWDOWN", params={"full_history": False})],
        context,
    )
    assert plan_windowed.requires_full_history is False


def test_prepare_plan_marks_full_history_when_any_computation_declares_it():
    """A drawdown request in a mixed batch flips the plan-level flag; the fetch
    path (assets.price_query.get_prices_bulk) reads exactly this flag to decide
    between full-history load and points-derived warm-up days."""
    context = _context(_dates(7))
    plan = SignalService().prepare_plan(
        [
            SignalRequest(instance_id="drawdown", signal_code="RISK_DRAWDOWN"),
            SignalRequest(instance_id="volatility", signal_code="RISK_ROLLING_VOLATILITY", params={"window": 2}),
        ],
        context,
    )
    assert plan.requires_full_history is True

    # Same batch without the drawdown → no full-history requirement.
    plan_without = SignalService().prepare_plan(
        [SignalRequest(instance_id="volatility", signal_code="RISK_ROLLING_VOLATILITY", params={"window": 2})],
        context,
    )
    assert plan_without.requires_full_history is False


# =============================================================================
# I10 — ASSET_CALENDAR_ROLLING_RETURN: calendar days, not observations
#
# The plugin is pure: it consumes the already-resolved, already-converted dates
# the Asset adapter hands it and looks the reference price up by EXACT calendar
# date (t - N days). Loaded dates may precede the selected range; emitted dates
# may not. Everything below is hand-derived from fixture prices.
# =============================================================================

CALENDAR_SIGNAL_CODE = "ASSET_CALENDAR_ROLLING_RETURN"
CALENDAR_SERIES_KEY = "calendar_return"
CALENDAR_REPRESENTATIVE_WINDOWS = (1, 7, 14, 30, 60, 90, 365, 1095)
CALENDAR_START = date(2026, 1, 1)  # a Thursday — the weekend fixtures rely on it


def _daily_points(
    start: date,
    closes: list[float],
    backfill: dict[date, BackwardFillInfo] | None = None,
) -> list[SignalPricePoint]:
    """Dense daily neutral input: one point per calendar day, no gaps."""
    resolved_backfill = backfill or {}
    points = []
    for offset, close in enumerate(closes):
        point_date = start + timedelta(days=offset)
        points.append(
            SignalPricePoint(
                date=point_date,
                close=Decimal(str(close)),
                backward_fill_info=resolved_backfill.get(point_date),
            )
        )
    return points


def _weekday_observed_points(start: date, count: int) -> list[SignalPricePoint]:
    """Dense daily input where weekends carry Friday's close forward.

    This is what the Asset adapter actually produces: a value for every
    calendar day, with `backward_fill_info` naming the real observation.
    """
    points: list[SignalPricePoint] = []
    last_observed_date: date | None = None
    last_close: Decimal | None = None
    for offset in range(count):
        current = start + timedelta(days=offset)
        if current.weekday() >= 5 and last_observed_date is not None:
            points.append(
                SignalPricePoint(
                    date=current,
                    close=last_close,
                    backward_fill_info=BackwardFillInfo(
                        actual_rate_date=last_observed_date,
                        days_back=(current - last_observed_date).days,
                    ),
                )
            )
            continue
        close = Decimal(str(100 + offset))
        points.append(SignalPricePoint(date=current, close=close))
        last_observed_date, last_close = current, close
    return points


def _price_on(points: list[SignalPricePoint], target: date) -> SignalPricePoint:
    return next(point for point in points if point.date == target)


def _calendar_context(dates: list[date], visible_start_index: int) -> SignalExecutionContext:
    return SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=DateRangeModel(
            start=dates[visible_start_index],
            end=dates[-1],
        ),
        source_reference="calendar-fixture",
        target_currency="EUR",
    )


def _calendar_compute(
    points: list[SignalPricePoint],
    window_days: int | None = None,
    *,
    visible_start: date | None = None,
):
    params = CalendarRollingReturnPlugin.validate_params({} if window_days is None else {"window_days": window_days})
    dates = [point.date for point in points]
    context = SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=DateRangeModel(
            start=visible_start or min(dates),
            end=max(dates),
        ),
        source_reference="calendar-fixture",
        target_currency="EUR",
    )
    return CalendarRollingReturnPlugin().compute(points, [], params, context)


def _calendar_series(computation):
    return next(series for series in computation.series if series.key == CALENDAR_SERIES_KEY)


def _point_on(series, target: date):
    return next(point for point in series.points if point.date == target)


async def _calendar_result(
    points: list[SignalPricePoint],
    context: SignalExecutionContext,
    window_days: int,
):
    results = await SignalService().compute(
        [
            SignalRequest(
                instance_id="calendar",
                signal_code=CALENDAR_SIGNAL_CODE,
                params={"window_days": window_days},
            )
        ],
        points,
        context,
    )
    return next(result for result in results if result.instance_id == "calendar")


def test_calendar_window_counts_days_not_observations():
    """THE discriminating test for I10.

    Over 2026-01-10 → 2026-01-17 there are 8 calendar dates but only 6 distinct
    observations (two weekends carry Friday forward). An implementation that
    stepped back 7 *observations* would price 115 against 106; the calendar
    contract prices it against the value carried onto 2026-01-10, i.e. 108.
    """
    points = _weekday_observed_points(CALENDAR_START, 20)
    computation = _calendar_compute(points, window_days=7)
    series = _calendar_series(computation)
    current_date = date(2026, 1, 17)  # Saturday, carrying Friday 2026-01-16
    reference_date = date(2026, 1, 10)  # Saturday, carrying Friday 2026-01-09

    assert float(_price_on(points, current_date).close) == 115.0
    assert float(_price_on(points, reference_date).close) == 108.0

    point = _point_on(series, current_date)
    assert point.value == pytest.approx((115.0 / 108.0 - 1) * 100)
    assert point.value == pytest.approx(6.481481481481482)

    observation_count_reference = _price_on(points, date(2026, 1, 7))
    assert observation_count_reference.backward_fill_info is None
    assert float(observation_count_reference.close) == 106.0
    assert point.value != pytest.approx((115.0 / float(observation_count_reference.close) - 1) * 100)

    spanned = [item for item in points if reference_date <= item.date <= current_date]
    observation_dates = {item.backward_fill_info.actual_rate_date if item.backward_fill_info else item.date for item in spanned}
    assert len(spanned) == 8
    assert len(observation_dates) == 6

    assert point.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE
    assert point.provenance.reference_target_date == reference_date
    assert point.provenance.reference_price_date == date(2026, 1, 9)
    assert point.provenance.reference_price_days_back == 1
    assert point.provenance.current_price_date == date(2026, 1, 16)
    assert point.provenance.current_price_days_back == 1


@pytest.mark.parametrize("window_days", CALENDAR_REPRESENTATIVE_WINDOWS)
def test_calendar_return_starts_at_first_resolvable_source_plus_window(
    window_days,
):
    source_start = CALENDAR_START + timedelta(days=3)
    point_count = window_days + 3
    source_end = source_start + timedelta(days=point_count - 1)
    points = _daily_points(
        source_start,
        [100 + offset for offset in range(point_count)],
    )
    context = SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=DateRangeModel(
            start=CALENDAR_START,
            end=source_end,
        ),
        source_reference="late-calendar-source",
        target_currency="EUR",
    )
    params = CalendarRollingReturnPlugin.validate_params({"window_days": window_days})

    CalendarRollingReturnPlugin.validate_input(points, [], params, context)
    computation = CalendarRollingReturnPlugin().compute(
        points,
        [],
        params,
        context,
    )
    series = _calendar_series(computation)

    assert [point.date for point in series.points] == [source_start + timedelta(days=window_days + offset) for offset in range(3)]
    for point in series.points:
        offset = (point.date - source_start).days
        assert point.provenance.reference_target_date == point.date - timedelta(days=window_days)
        assert point.value == pytest.approx(((100.0 + offset) / (100.0 + offset - window_days) - 1) * 100)
        assert point.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE

    last_offset = point_count - 1
    last = _point_on(series, source_start + timedelta(days=last_offset))
    assert last.value == pytest.approx(((100.0 + last_offset) / (100.0 + last_offset - window_days) - 1) * 100)


def test_calendar_return_uses_pre_range_reference_and_slices_selected_range():
    window_days = 7
    selected_start = CALENDAR_START + timedelta(days=window_days)
    selected_end = selected_start + timedelta(days=2)
    points = _daily_points(
        CALENDAR_START,
        [10 + offset for offset in range(window_days + 3)],
    )
    computation = _calendar_compute(
        points,
        window_days=window_days,
        visible_start=selected_start,
    )
    series = _calendar_series(computation)

    assert any(point.date < selected_start for point in points)
    assert [point.date for point in series.points] == [selected_start + timedelta(days=offset) for offset in range(3)]
    boundary = _point_on(series, selected_start)
    assert boundary.value == pytest.approx((17.0 / 10.0 - 1) * 100)
    assert boundary.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE
    assert boundary.provenance.reference_target_date == CALENDAR_START
    assert boundary.provenance.reference_price_date == CALENDAR_START
    assert all(selected_start <= point.date <= selected_end for point in series.points)
    assert [point.date for point in series.points] == sorted({point.date for point in series.points})
    assert computation.warnings == []


def test_calendar_default_window_is_thirty_days():
    points = _daily_points(CALENDAR_START, [100 + offset for offset in range(100)])
    default_series = _calendar_series(_calendar_compute(points))
    explicit_series = _calendar_series(_calendar_compute(points, window_days=30))

    assert CalendarRollingReturnPlugin.implementation_version == "1.4.0"
    assert CalendarRollingReturnPlugin.computes_on_quote_days is False
    assert CalendarRollingReturnPlugin.allows_sparse_input_dates is True
    assert CalendarRollingReturnPlugin.allows_sparse_output_dates is True
    assert CalendarRollingReturnParams().window_days == 30
    assert [(point.date, point.value) for point in default_series.points] == [(point.date, point.value) for point in explicit_series.points]

    probe = _point_on(default_series, CALENDAR_START + timedelta(days=60))
    assert probe.provenance.reference_target_date == CALENDAR_START + timedelta(days=30)
    assert probe.value == pytest.approx((160.0 / 130.0 - 1) * 100)


def test_missing_reference_inside_selected_range_is_null_with_typed_reason():
    missing_reference = CALENDAR_START + timedelta(days=5)
    affected_current = CALENDAR_START + timedelta(days=35)
    points = [
        point
        for point in _daily_points(
            CALENDAR_START,
            [100 + offset for offset in range(40)],
        )
        if point.date != missing_reference
    ]
    computation = _calendar_compute(
        points,
        window_days=30,
        visible_start=CALENDAR_START + timedelta(days=30),
    )
    series = _calendar_series(computation)

    first_available = _point_on(series, CALENDAR_START + timedelta(days=30))
    missing = _point_on(series, affected_current)
    warning = next(item for item in computation.warnings if item.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW)

    assert first_available.value == pytest.approx((130.0 / 100.0 - 1) * 100)
    assert missing.value is None
    assert missing.provenance.status == SignalCalendarReturnPointStatus.MISSING_REFERENCE
    assert missing.provenance.reference_target_date == missing_reference
    assert missing.provenance.reference_price_date is None
    # Z5-F1: the warning says which days are undefined and which period to sync again, so the page can say it in the user's
    # language: the unavailable point's day, and from its missing reference to it.
    assert warning.details == {
        "unavailable_points": 1,
        "reasons": {
            SignalCalendarReturnPointStatus.MISSING_REFERENCE.value: 1,
        },
        "unavailable_start": affected_current.isoformat(),
        "unavailable_end": affected_current.isoformat(),
        "resync_start": missing_reference.isoformat(),
        "resync_end": affected_current.isoformat(),
    }


def test_every_undefined_calendar_window_says_its_days_and_the_period_to_sync_again():
    """Z5-F1: a range whose every point is undefined raises, and the error carries what the warning of a partial result
    does — the first and last undefined day and the period from the earliest reference to the last undefined day — so
    the page says them in the user's language instead of the plugin's English sentence.

    Red before Z5-F1: the details hold the count and the reasons only.
    """
    window_days = 7
    points = _daily_points(CALENDAR_START, [0.0] * 12)
    with pytest.raises(SignalUnavailableError) as exc_info:
        _calendar_compute(points, window_days, visible_start=CALENDAR_START + timedelta(days=window_days))

    assert exc_info.value.reason_code == SignalAvailabilityReason.UNDEFINED_METRIC
    first_day = CALENDAR_START + timedelta(days=window_days)
    last_day = CALENDAR_START + timedelta(days=11)
    assert exc_info.value.details == {
        "window_days": window_days,
        "unavailable_points": 5,
        "reasons": {SignalCalendarReturnPointStatus.INVALID_CURRENT_PRICE.value: 5},
        "unavailable_start": first_day.isoformat(),
        "unavailable_end": last_day.isoformat(),
        "resync_start": CALENDAR_START.isoformat(),
        "resync_end": last_day.isoformat(),
    }


def test_invalid_current_and_reference_prices_carry_distinct_statuses():
    closes = [100.0 + offset for offset in range(80)]
    closes[35] = 0.0
    closes[50] = -5.0
    points = _daily_points(CALENDAR_START, closes)
    computation = _calendar_compute(
        points,
        window_days=30,
        visible_start=CALENDAR_START + timedelta(days=30),
    )
    series = _calendar_series(computation)

    invalid_current = _point_on(series, CALENDAR_START + timedelta(days=35))
    negative_current = _point_on(series, CALENDAR_START + timedelta(days=50))
    invalid_reference = _point_on(series, CALENDAR_START + timedelta(days=65))
    healthy = _point_on(series, CALENDAR_START + timedelta(days=66))

    assert invalid_current.value is None
    assert invalid_current.provenance.status == SignalCalendarReturnPointStatus.INVALID_CURRENT_PRICE
    assert negative_current.value is None
    assert negative_current.provenance.status == SignalCalendarReturnPointStatus.INVALID_CURRENT_PRICE
    assert invalid_reference.value is None
    assert invalid_reference.provenance.status == SignalCalendarReturnPointStatus.INVALID_REFERENCE_PRICE
    assert invalid_reference.provenance.reference_target_date == CALENDAR_START + timedelta(days=35)
    assert healthy.value == pytest.approx((166.0 / 136.0 - 1) * 100)
    assert healthy.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE

    # A null value and a non-available status are two halves of one statement.
    for point in series.points:
        assert (point.value is None) == (point.provenance.status != SignalCalendarReturnPointStatus.AVAILABLE)
    assert any(warning.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW for warning in computation.warnings)


def test_provenance_names_the_real_price_and_fx_observations():
    closes = [100.0 + offset for offset in range(20)]
    closes[3] = 101.0  # carried from 2026-01-02
    closes[10] = 109.0  # carried from 2026-01-10
    closes[15] = 114.0  # carried from 2026-01-15, no FX conversion involved
    backfill = {
        CALENDAR_START
        + timedelta(days=3): AssetBackwardFillInfo(
            actual_rate_date=CALENDAR_START + timedelta(days=1),
            days_back=2,
            fx_rate_date=CALENDAR_START,
            fx_days_back=3,
        ),
        CALENDAR_START
        + timedelta(days=10): AssetBackwardFillInfo(
            actual_rate_date=CALENDAR_START + timedelta(days=9),
            days_back=1,
            fx_rate_date=CALENDAR_START + timedelta(days=8),
            fx_days_back=2,
        ),
        CALENDAR_START
        + timedelta(days=15): BackwardFillInfo(
            actual_rate_date=CALENDAR_START + timedelta(days=14),
            days_back=1,
        ),
    }
    points = _daily_points(CALENDAR_START, closes, backfill=backfill)
    # Precondition: the neutral input really carries the FX half of the
    # staleness, otherwise the assertions below would be about the schema.
    assert _price_on(
        points,
        CALENDAR_START + timedelta(days=10),
    ).backward_fill_info.fx_rate_date == CALENDAR_START + timedelta(days=8)

    series = _calendar_series(_calendar_compute(points, window_days=7))

    backfilled = _point_on(series, CALENDAR_START + timedelta(days=10))
    assert backfilled.value == pytest.approx((109.0 / 101.0 - 1) * 100)
    assert backfilled.provenance.current_price_date == CALENDAR_START + timedelta(days=9)
    assert backfilled.provenance.current_price_days_back == 1
    assert backfilled.provenance.current_fx_date == CALENDAR_START + timedelta(days=8)
    assert backfilled.provenance.current_fx_days_back == 2
    assert backfilled.provenance.reference_target_date == CALENDAR_START + timedelta(days=3)
    assert backfilled.provenance.reference_price_date == CALENDAR_START + timedelta(days=1)
    assert backfilled.provenance.reference_price_days_back == 2
    assert backfilled.provenance.reference_fx_date == CALENDAR_START
    assert backfilled.provenance.reference_fx_days_back == 3

    price_only = _point_on(series, CALENDAR_START + timedelta(days=15))
    assert price_only.provenance.current_price_date == CALENDAR_START + timedelta(days=14)
    assert price_only.provenance.current_price_days_back == 1
    assert price_only.provenance.current_fx_date is None
    assert price_only.provenance.current_fx_days_back is None

    observed = _point_on(series, CALENDAR_START + timedelta(days=12))
    assert observed.value == pytest.approx((112.0 / 105.0 - 1) * 100)
    assert observed.provenance.current_price_date == CALENDAR_START + timedelta(days=12)
    assert observed.provenance.current_price_days_back == 0
    assert observed.provenance.reference_price_date == CALENDAR_START + timedelta(days=5)
    assert observed.provenance.reference_price_days_back == 0
    assert observed.provenance.current_fx_date is None
    assert observed.provenance.reference_fx_date is None


def test_calendar_return_does_not_invent_a_staleness_threshold():
    """A resolved point remains usable however old its source observation is.

    Resolution policy belongs to AssetSourceManager. The plugin consumes the
    dense point at the exact target date and reports, but does not reinterpret,
    the provenance it was given.
    """
    reference_target = CALENDAR_START
    actual_reference = reference_target - timedelta(days=120)
    points = _daily_points(
        CALENDAR_START,
        [100 + offset for offset in range(40)],
        backfill={
            reference_target: BackwardFillInfo(
                actual_rate_date=actual_reference,
                days_back=120,
            )
        },
    )

    point = _point_on(
        _calendar_series(_calendar_compute(points, window_days=30)),
        CALENDAR_START + timedelta(days=30),
    )

    assert point.value == pytest.approx((130.0 / 100.0 - 1) * 100)
    assert point.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE
    assert point.provenance.reference_target_date == reference_target
    assert point.provenance.reference_price_date == actual_reference
    assert point.provenance.reference_price_days_back == 120


@pytest.mark.parametrize("window_days", CALENDAR_REPRESENTATIVE_WINDOWS)
def test_calendar_window_requests_exact_pre_visible_calendar_day_warmup(
    window_days,
):
    dates = [
        CALENDAR_START,
        CALENDAR_START + timedelta(days=window_days),
    ]
    context = _calendar_context(dates, 0)
    params = CalendarRollingReturnPlugin.validate_params({"window_days": window_days})

    requirement = CalendarRollingReturnPlugin.warmup_requirement(params, context)

    assert _facts(requirement) == {
        "minimum_points": 1,
        "stabilization_points": window_days - 1,
        "total_points": window_days,
        "normalized_tolerance": 1e-6,
        "full_history": False,
    }

    plan = SignalService().prepare_plan(
        [
            SignalRequest(
                instance_id="calendar",
                signal_code=CALENDAR_SIGNAL_CODE,
                params={"window_days": window_days},
            )
        ],
        context,
    )
    # AssetSource turns this count into pre-visible calendar days.
    assert plan.max_history_points_before_visible == window_days
    assert plan.requires_full_history is False
    assert plan.max_prepared_history_points_before_visible == 0


@pytest.mark.asyncio
async def test_one_day_calendar_window_uses_pre_range_reference_and_warmup():
    points = _daily_points(CALENDAR_START, [100.0, 102.0])
    dates = [point.date for point in points]
    context = _calendar_context(dates, 1)

    result = await _calendar_result(points, context, 1)

    assert result.status == SignalStatus.OK
    assert result.normalized_params == {"window_days": 1}
    assert result.availability.reason_code is None
    assert result.availability.required_points == 1
    # CF-7a-bis: the result answers the requirement's two counts; the planner's fields stay on the plugin's model.
    assert _facts(result.warmup.requirement) == {"minimum_points": 1, "total_points": 1}
    assert result.warmup.loaded_points == 2
    assert result.warmup.used_points == 1
    assert result.warmup.complete is True
    assert result.warnings == []
    series = next(item for item in result.series if item.key == CALENDAR_SERIES_KEY)
    assert [point.date for point in series.points] == [
        CALENDAR_START + timedelta(days=1),
    ]
    boundary = _point_on(series, CALENDAR_START + timedelta(days=1))
    assert boundary.value == pytest.approx((102.0 / 100.0 - 1) * 100)
    assert boundary.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE
    assert boundary.provenance.reference_target_date == CALENDAR_START
    assert boundary.provenance.reference_price_date == CALENDAR_START


@pytest.mark.asyncio
async def test_invalid_calendar_windows_are_typed_preflight_failures():
    invalid_params = {
        "zero": {"window_days": 0},
        "negative": {"window_days": -1},
        "fractional": {"window_days": 14.5},
        "string": {"window_days": "14"},
        "malformed": {"window_days": {"days": 14}},
    }
    points = _daily_points(CALENDAR_START, [100.0, 101.0])
    context = _calendar_context([point.date for point in points], 1)

    results = await SignalService().compute(
        [
            SignalRequest(
                instance_id=instance_id,
                signal_code=CALENDAR_SIGNAL_CODE,
                params=params,
            )
            for instance_id, params in invalid_params.items()
        ],
        points,
        context,
    )
    results_by_id = {result.instance_id: result for result in results}

    assert set(results_by_id) == set(invalid_params)
    for instance_id, params in invalid_params.items():
        result = results_by_id[instance_id]
        assert result.status == SignalStatus.FAILED
        assert result.normalized_params == params
        assert result.error is not None
        assert result.error.code == SignalErrorCode.INVALID_PARAMS
        assert result.series == []


@pytest.mark.asyncio
async def test_calendar_window_beyond_date_domain_is_typed_unavailable():
    huge_window = (CALENDAR_START - date.min).days + 1
    points = _daily_points(CALENDAR_START, [100.0, 101.0])
    context = _calendar_context([point.date for point in points], 0)
    params = CalendarRollingReturnPlugin.validate_params({"window_days": huge_window})

    requirement = CalendarRollingReturnPlugin.warmup_requirement(params, context)

    assert _facts(requirement) == {
        "minimum_points": 1,
        "stabilization_points": huge_window - 1,
        "total_points": huge_window,
        "normalized_tolerance": 1e-6,
        "full_history": False,
    }

    plan = SignalService().prepare_plan(
        [
            SignalRequest(
                instance_id="calendar",
                signal_code=CALENDAR_SIGNAL_CODE,
                params={"window_days": huge_window},
            )
        ],
        context,
    )
    assert plan.max_history_points_before_visible == huge_window
    assert plan.requires_full_history is False
    assert plan.max_prepared_history_points_before_visible == 0

    with pytest.raises(SignalUnavailableError) as exc_info:
        CalendarRollingReturnPlugin.validate_input(points, [], params, context)

    assert exc_info.value.reason_code == SignalAvailabilityReason.INSUFFICIENT_HISTORY
    assert exc_info.value.details == {
        "window_days": huge_window,
        "requested_start": CALENDAR_START.isoformat(),
        "requested_end": (CALENDAR_START + timedelta(days=1)).isoformat(),
    }

    result = await _calendar_result(points, context, huge_window)

    assert result.status == SignalStatus.UNAVAILABLE
    assert result.availability.reason_code == SignalAvailabilityReason.INSUFFICIENT_HISTORY
    assert result.normalized_params == {"window_days": huge_window}
    assert result.warmup.requirement.total_points == huge_window
    assert result.warmup.complete is False
    assert result.error is None
    assert result.series == []


@pytest.mark.asyncio
async def test_service_uses_pre_range_history_for_every_selected_date():
    window_days = 30
    selected_start = CALENDAR_START + timedelta(days=window_days)
    points = _daily_points(
        CALENDAR_START,
        [100 + offset for offset in range(window_days + 3)],
    )
    dates = [point.date for point in points]
    context = _calendar_context(dates, window_days)

    result = await _calendar_result(points, context, window_days)

    assert result.status == SignalStatus.OK
    assert result.availability.reason_code is None
    assert result.availability.required_points == window_days
    assert result.warmup.requirement.total_points == window_days
    assert result.warmup.loaded_points == window_days + 3
    assert result.warmup.complete is True
    assert result.warmup.used_points == window_days
    assert result.warnings == []
    series = next(item for item in result.series if item.key == CALENDAR_SERIES_KEY)
    assert [point.date for point in series.points] == [selected_start + timedelta(days=offset) for offset in range(3)]
    boundary = _point_on(series, selected_start)
    assert boundary.value == pytest.approx((130.0 / 100.0 - 1) * 100)
    # Provenance must survive output normalization AND visible slicing.
    assert boundary.provenance.status == SignalCalendarReturnPointStatus.AVAILABLE
    assert boundary.provenance.reference_target_date == CALENDAR_START
    assert boundary.provenance.reference_price_date == CALENDAR_START


@pytest.mark.asyncio
async def test_first_undefined_calendar_window_with_later_factual_output_is_partial():
    window_days = 7
    selected_start = CALENDAR_START + timedelta(days=window_days)
    closes = [100.0 + offset for offset in range(10)]
    closes[0] = 0.0
    points = _daily_points(CALENDAR_START, closes)
    context = _calendar_context([point.date for point in points], window_days)

    result = await _calendar_result(points, context, window_days)

    assert result.status == SignalStatus.PARTIAL
    assert result.availability.reason_code == SignalAvailabilityReason.PARTIAL_UNDEFINED_METRIC
    assert result.error is None
    series = _calendar_series(result)
    assert [point.date for point in series.points] == [
        selected_start + timedelta(days=1),
        selected_start + timedelta(days=2),
    ]
    assert all(point.value is not None and math.isfinite(point.value) for point in series.points)
    assert [point.value for point in series.points] == pytest.approx(
        [
            (108.0 / 101.0 - 1) * 100,
            (109.0 / 102.0 - 1) * 100,
        ]
    )
    assert [warning.code for warning in result.warnings] == [
        SignalWarningCode.UNDEFINED_METRIC_WINDOW,
    ]
    warning = next(item for item in result.warnings if item.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW)
    # Z5-F1: the day of the undefined point (the first selected day), and the period from its reference (the unusable price) to it
    assert warning.details == {
        "unavailable_points": 1,
        "reasons": {
            SignalCalendarReturnPointStatus.INVALID_REFERENCE_PRICE.value: 1,
        },
        "unavailable_start": selected_start.isoformat(),
        "unavailable_end": selected_start.isoformat(),
        "resync_start": CALENDAR_START.isoformat(),
        "resync_end": selected_start.isoformat(),
    }


@pytest.mark.asyncio
async def test_one_unusable_reference_makes_the_visible_result_partial():
    closes = [100.0 + offset for offset in range(160)]
    closes[65] = 0.0  # pre-range date: only selected point +95 loses its reference
    points = _daily_points(CALENDAR_START, closes)
    context = _calendar_context([point.date for point in points], 90)

    result = await _calendar_result(points, context, 30)

    assert result.status == SignalStatus.PARTIAL
    assert result.availability.reason_code == SignalAvailabilityReason.PARTIAL_UNDEFINED_METRIC
    assert any(warning.code == SignalWarningCode.UNDEFINED_METRIC_WINDOW for warning in result.warnings)
    series = next(item for item in result.series if item.key == CALENDAR_SERIES_KEY)
    broken = _point_on(series, CALENDAR_START + timedelta(days=95))
    assert broken.value is None
    assert broken.provenance.status == SignalCalendarReturnPointStatus.INVALID_REFERENCE_PRICE
    assert broken.provenance.reference_target_date == CALENDAR_START + timedelta(days=65)
    assert all(point.value is not None for point in series.points if point.date != broken.date)


@pytest.mark.asyncio
async def test_every_visible_reference_unusable_is_unavailable_not_failed():
    closes = [100.0 + offset for offset in range(22)]
    for offset in range(7, 15):
        closes[offset] = 0.0
    points = _daily_points(CALENDAR_START, closes)
    context = _calendar_context([point.date for point in points], 7)

    result = await _calendar_result(points, context, 7)

    assert result.status == SignalStatus.UNAVAILABLE
    assert result.availability.reason_code == SignalAvailabilityReason.UNDEFINED_METRIC
    assert result.error is None
    assert result.availability.required_points == 7
    assert result.warmup.requirement.total_points == 7
    assert result.warmup.used_points == 7
    assert result.warmup.complete is True
    assert result.series == []


@pytest.mark.asyncio
async def test_visible_range_without_enough_calendar_history_is_unavailable():
    window_days = 90
    points = _daily_points(CALENDAR_START, [100 + offset for offset in range(40)])
    context = _calendar_context([point.date for point in points], 35)
    params = CalendarRollingReturnPlugin.validate_params({"window_days": window_days})

    requirement = CalendarRollingReturnPlugin.warmup_requirement(params, context)
    assert _facts(requirement) == {
        "minimum_points": 1,
        "stabilization_points": window_days - 1,
        "total_points": window_days,
        "normalized_tolerance": 1e-6,
        "full_history": False,
    }

    plan = SignalService().prepare_plan(
        [
            SignalRequest(
                instance_id="calendar",
                signal_code=CALENDAR_SIGNAL_CODE,
                params={"window_days": window_days},
            )
        ],
        context,
    )
    assert plan.max_history_points_before_visible == window_days
    assert plan.requires_full_history is False
    assert plan.max_prepared_history_points_before_visible == 0

    result = await _calendar_result(points, context, window_days)

    assert result.status == SignalStatus.UNAVAILABLE
    assert result.availability.reason_code == SignalAvailabilityReason.INSUFFICIENT_HISTORY
    assert result.availability.required_points == window_days
    assert result.availability.warmup_complete is False
    assert (result.warmup.requirement.minimum_points, result.warmup.requirement.total_points) == (requirement.minimum_points, requirement.total_points)
    assert result.warmup.used_points == 35
    assert result.warmup.complete is False
    assert result.series == []


# =============================================================================
# Developer's decision 29 (CP-10a) — ONE Rolling Return, measured in calendar days
#
# RISK_ROLLING_RETURN compounded N observations of the prepared series; the
# calendar plugin above compares prices N calendar days apart. Two rolling
# returns that disagree on what "30" means are one too many: the observation
# plugin goes, with its helper, and the calendar plugin is catalogued.
# =============================================================================

REMOVED_SIGNAL_CODE = "RISK_ROLLING_RETURN"


def test_the_one_rolling_return_is_the_calendar_one():
    """The calendar plugin is now public, still counts calendar days and keeps its 30-day default.

    Its window gets an explicit, inclusive floor of one day (``ge=1``, no longer ``gt=0``: the same
    validation for strict integers) and still no ceiling, because the asset page sends long custom
    windows. Publishing it changes no value, so its implementation version does not move.
    """
    window_schema = CalendarRollingReturnParams.model_json_schema()["properties"]["window_days"]
    bounds = {key: window_schema[key] for key in ("minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum") if key in window_schema}

    assert CalendarRollingReturnPlugin.catalog_visible is True
    assert bounds == {"minimum": 1}
    assert CalendarRollingReturnPlugin.signal_code == CALENDAR_SIGNAL_CODE
    assert CalendarRollingReturnPlugin.computes_on_quote_days is False
    assert CalendarRollingReturnPlugin.implementation_version == "1.4.0"
    assert CalendarRollingReturnPlugin.default_params() == {"window_days": 30}
    assert [spec.key for spec in CalendarRollingReturnPlugin.output_specs] == [CALENDAR_SERIES_KEY]


def test_the_observation_count_rolling_return_and_its_helper_are_gone():
    """The plugin folder leaves the tree, and so does ``rolling_compounded_return_values``, dead code
    that only that plugin called. A ``__pycache__`` git leaves behind does not count: discovery skips
    a folder holding neither ``__init__.py`` nor ``plugin.py``."""
    folder = Path(signal_plugins_package.__file__).parent / "rolling_return"
    # Premise: the path is built where the plugin folders really are.
    assert (folder.parent / "calendar_rolling_return" / "plugin.py").is_file()

    assert {name: (folder / name).exists() for name in ("__init__.py", "plugin.py")} == {"__init__.py": False, "plugin.py": False}
    # Premise: the rolling helpers live in risk/rolling.py, so that is where it would come back.
    assert hasattr(rolling_helpers, "rolling_annualized_volatility_values")
    for module in (signal_helpers, rolling_helpers):
        assert hasattr(module, "rolling_compounded_return_values") is False, module.__name__
        assert "rolling_compounded_return_values" not in module.__all__, module.__name__


@pytest.mark.asyncio
async def test_asking_for_the_removed_rolling_return_fails_as_any_unknown_code():
    """A saved chart or an old client that still asks for RISK_ROLLING_RETURN gets from SignalService
    what any unknown code gets: a FAILED result with ``unknown_signal``, no availability, no series,
    the params it sent echoed back — and its siblings compute untouched. Pinned against a code that
    never existed, so "as any unknown code" is a comparison, not a description."""
    points = _daily_points(CALENDAR_START, [100.0 + offset for offset in range(40)])
    context = _calendar_context([point.date for point in points], 30)

    results = await SignalService().compute(
        [
            SignalRequest(instance_id="removed", signal_code=REMOVED_SIGNAL_CODE, params={"window": 30}),
            SignalRequest(instance_id="never-existed", signal_code="DOES_NOT_EXIST", params={"window": 30}),
            SignalRequest(instance_id="calendar", signal_code=CALENDAR_SIGNAL_CODE, params={"window_days": 30}),
        ],
        points,
        context,
    )
    by_id = {result.instance_id: result for result in results}

    def unknown_shape(result) -> dict:
        """The result with its own identity taken out: what is left must not depend on the code asked for."""
        payload = result.model_dump(mode="json")
        del payload["instance_id"], payload["signal_code"]
        if payload.get("error"):
            payload["error"]["message"] = payload["error"]["message"].replace(result.signal_code, "<code>")
        return payload

    removed = by_id["removed"]
    assert (removed.status, removed.error.code if removed.error else None) == (SignalStatus.FAILED, SignalErrorCode.UNKNOWN_SIGNAL)
    assert removed.availability is None
    assert removed.series == []
    assert removed.normalized_params == {"window": 30}
    assert unknown_shape(removed) == unknown_shape(by_id["never-existed"])
    assert by_id["calendar"].status == SignalStatus.OK


def test_calendar_values_stay_the_exact_decimal_price_return_in_percent():
    """GUARD (CP-10a): moving the formula into ``financial_math.returns.price_return`` changes no value, to the bit.

    The calendar tests above compare with ``pytest.approx``. This one pins every available point of the
    I10 discriminating scenario (weekends carry Friday, window of 7 calendar days) exactly: the plugin
    divides the two Decimal closes, subtracts one, multiplies by a hundred and converts to float once, at
    the end. A float division would stay within ``approx`` and still move bits, so a premise first proves
    that this scenario tells the two arithmetics apart.
    """
    points = _weekday_observed_points(CALENDAR_START, 40)
    by_date = {point.date: point for point in points}
    series = _calendar_series(_calendar_compute(points, window_days=7))
    available = [point for point in series.points if point.value is not None]

    def decimal_percent(point) -> float:
        reference = by_date[point.provenance.reference_target_date]
        return float((by_date[point.date].close / reference.close - Decimal("1")) * Decimal("100"))

    def float_percent(point) -> float:
        reference = by_date[point.provenance.reference_target_date]
        return (float(by_date[point.date].close) / float(reference.close) - 1) * 100

    # Premise: a whole scenario, every point of it available, and one that tells Decimal from float.
    assert len(available) == len(series.points) == 33
    assert any(decimal_percent(point) != float_percent(point) for point in available)

    assert [point.value for point in available] == [decimal_percent(point) for point in available]
    assert _point_on(series, date(2026, 1, 17)).value == float((Decimal("115") / Decimal("108") - Decimal("1")) * Decimal("100"))


@pytest.mark.asyncio
async def test_partial_and_unavailable_calendar_siblings_do_not_change_a_prepared_risk_result():
    """A calendar return that is partial or unavailable shares the batch with a prepared risk signal and
    leaves it exactly as it computes alone. The prepared sibling was RISK_ROLLING_RETURN until decision 29;
    the rolling volatility reads the same prepared series."""
    dates = _dates(160)
    prices = [100.0 + offset for offset in range(len(dates))]
    history_start = min(dates)
    history_end = max(dates)
    missing_reference_date = history_start + timedelta(days=65)
    selected_start = history_start + timedelta(days=90)
    affected_date = history_start + timedelta(days=95)
    bundle = SignalPreparedSeriesBundle(
        primary_asset_id=1,
        series_sets={None: _prepared_set(_prepared_series(1, dates, prices))},
    )
    # Calendar input is independently sparse before the selected range. The
    # prepared series remains complete and factual.
    price_points = [point for point in _price_points(dates, prices) if point.date != missing_reference_date]
    context = SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=DateRangeModel(start=selected_start, end=history_end),
        source_reference="calendar-sibling-fixture",
        target_currency="EUR",
    )
    prepared_request = SignalRequest(
        instance_id="volatility",
        signal_code="RISK_ROLLING_VOLATILITY",
        params={"window": 2},
    )
    partial_calendar_request = SignalRequest(
        instance_id="calendar-partial",
        signal_code=CALENDAR_SIGNAL_CODE,
        params={"window_days": 30},
    )
    unavailable_calendar_request = SignalRequest(
        instance_id="calendar-unavailable",
        signal_code=CALENDAR_SIGNAL_CODE,
        params={"window_days": 200},
    )

    solo = await SignalService().compute(
        [prepared_request],
        price_points,
        context,
        prepared_series_bundle=bundle,
    )
    mixed = await SignalService().compute(
        [
            prepared_request,
            partial_calendar_request,
            unavailable_calendar_request,
        ],
        price_points,
        context,
        prepared_series_bundle=bundle,
    )

    solo_prepared = next(result for result in solo if result.instance_id == "volatility")
    mixed_prepared = next(result for result in mixed if result.instance_id == "volatility")
    partial_calendar = next(result for result in mixed if result.instance_id == "calendar-partial")
    unavailable_calendar = next(result for result in mixed if result.instance_id == "calendar-unavailable")

    assert mixed_prepared.model_dump(mode="json") == solo_prepared.model_dump(mode="json")
    # CF-7a: the risk metadata stays in the process; compared there, the runtime timestamp aside.
    assert mixed_prepared.risk_metadata.model_dump(mode="json", exclude={"computed_at"}) == solo_prepared.risk_metadata.model_dump(mode="json", exclude={"computed_at"})
    assert mixed_prepared.status == SignalStatus.OK
    prepared_series = next(item for item in mixed_prepared.series if item.key == "rolling_volatility")
    # Two daily returns, 258/257 - 1 and 259/258 - 1, annualized on the 365-day factor of a daily calendar.
    assert _point_on(prepared_series, history_end).value == pytest.approx(abs((259.0 / 258.0 - 1) - (258.0 / 257.0 - 1)) / math.sqrt(2) * math.sqrt(365.0) * 100)

    assert partial_calendar.status == SignalStatus.PARTIAL
    assert partial_calendar.availability.reason_code == SignalAvailabilityReason.PARTIAL_UNDEFINED_METRIC
    assert SignalWarningCode.DATA_GAP in {warning.code for warning in partial_calendar.warnings}
    assert SignalWarningCode.UNDEFINED_METRIC_WINDOW in {warning.code for warning in partial_calendar.warnings}
    missing_reference = _point_on(
        _calendar_series(partial_calendar),
        affected_date,
    )
    assert missing_reference.value is None
    assert missing_reference.provenance.status == SignalCalendarReturnPointStatus.MISSING_REFERENCE
    assert missing_reference.provenance.reference_target_date == missing_reference_date

    assert unavailable_calendar.signal_code == CALENDAR_SIGNAL_CODE
    assert unavailable_calendar.status == SignalStatus.UNAVAILABLE
    assert unavailable_calendar.availability.reason_code == SignalAvailabilityReason.INSUFFICIENT_HISTORY
    assert unavailable_calendar.error is None
    assert unavailable_calendar.series == []
