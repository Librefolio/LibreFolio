"""
``asset_risk_return`` in historical mode (release 1.5, Trajectory, A13).

L3 asks "am I paid for this risk" of the portfolio the reader really held, so the analytic answers in ``historical``
mode too. There, on a portfolio, it publishes the whole only, measured on its own series (the TWRR, on its
observation days) with that series' annualization: a point per holding speaks of today's composition and stays in
``current_composition``. On one asset the two modes give the same numbers. On the fixture below the assets have 34
observations over 34 days and the Portfolio 25 (24 weekdays, and the Sunday its value last moved on), so a factor taken from the wrong series shows.

What it says about the assets follows the same line: the whole needs no asset's own series, so in ``historical`` mode the
answer has the status, the warnings and the exclusions of ``historical_kpi``. Those cases read real books, on private SQLite
files (``test_portfolio_twrr_new_money.py``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

import pytest

from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskResultStatus, RiskReturnBasis
from backend.app.services.risk import scope as risk_scope_module
from backend.app.services.risk import service as risk_service_module
from backend.app.services.risk.metrics import annualized_expected_return, annualized_volatility, capital_market_line_slope
from backend.app.services.risk.service import RiskService
from backend.app.services.risk_plugins.asset_risk_return.plugin import AssetRiskReturnAnalytic
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import T, _Book, _buy, _day, _deposit, _Row, _Stored, _stored
from backend.test_scripts.test_services.test_risk_service import (
    DAILY_TWRR,
    HELD_RETURNS,
    OBSERVATION_END,
    OBSERVATION_START,
    WEEKDAYS,
    EmptyRowsDb,
    install_portfolio_report,
    install_prepared_series,
    make_prepared_set,
    slice_report,
    slice_request,
    twrr_history,
    twrr_read_on,
    twrr_series,
    twrr_steps,
    with_quote_dates,
)

_empty_caches, _no_holiday_build = books._empty_caches, books._no_holiday_build

HOLDINGS = {1: "300", 2: "200"}
RATES = {"risk_free_annual_rate": 0.03, "target_annual_return": 0.03}


def _prepared():
    return with_quote_dates(make_prepared_set(HELD_RETURNS, baseline=OBSERVATION_START), {1: WEEKDAYS, 2: WEEKDAYS})


def _analytics(rates: dict[str, float]) -> list[dict[str, object]]:
    return [
        {"instance_id": "pair", "analytic_code": "asset_risk_return", "parameters": rates},
        {"instance_id": "kpi", "analytic_code": "historical_kpi", "parameters": rates},
    ]


async def _execute(monkeypatch, request: RiskQueryRequest, *, series=None):
    async def no_holiday_table() -> frozenset:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", no_holiday_table, raising=False)
    series = series or twrr_series(twrr_history(DAILY_TWRR, start=OBSERVATION_START))
    install_portfolio_report(monkeypatch, slice_report(holdings=HOLDINGS, cash="100"), series=series)
    install_prepared_series(monkeypatch, _prepared())
    response = await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=request)
    return {item.instance_id: item for item in response.items}


async def _portfolio(monkeypatch, mode: str, *, rates: dict[str, float] = RATES, series=None):
    request = slice_request(mode=mode, analytics=_analytics(rates), start=OBSERVATION_START, end=OBSERVATION_END)
    return await _execute(monkeypatch, request, series=series)


def test_the_analytic_answers_in_both_modes_and_its_version_moved():
    assert set(AssetRiskReturnAnalytic.supported_modes) == {RiskMode.CURRENT_COMPOSITION, RiskMode.HISTORICAL}
    assert AssetRiskReturnAnalytic.algorithm_version == "1.10.0"


@pytest.mark.asyncio
async def test_a_portfolio_in_historical_mode_gets_the_whole_only(monkeypatch):
    current = (await _portfolio(monkeypatch, "current_composition"))["pair"]
    historical = (await _portfolio(monkeypatch, "historical"))["pair"]

    assert current.output is not None, current.error
    assert historical.output is not None, historical.error
    assert [item.asset_id for item in current.output.items] == [1, 2]  # premise: today's composition has its points
    assert historical.output.items == []
    # What the schema says about the composition stays today's.
    assert historical.output.cash_weight == current.output.cash_weight == pytest.approx(1 / 6)
    assert historical.output.held_cash_weight == current.output.held_cash_weight
    assert historical.output.excluded_weight == current.output.excluded_weight


@pytest.mark.asyncio
@pytest.mark.parametrize("rates", [{"risk_free_annual_rate": 0.0, "target_annual_return": 0.0}, RATES], ids=["no-rate", "3-percent"])
async def test_the_portfolio_pair_is_measured_on_the_portfolio_s_own_series(monkeypatch, rates):
    results = await _portfolio(monkeypatch, "historical", rates=rates)
    pair, kpi = results["pair"], results["kpi"]

    assert pair.output is not None, pair.error
    dates, returns = twrr_read_on(WEEKDAYS)
    factor = len(returns) * 365 / (dates[-1] - OBSERVATION_START).days
    assert pair.output.portfolio_volatility == pytest.approx(annualized_volatility(returns, factor), rel=1e-12)
    assert pair.output.portfolio_expected_annual_return == pytest.approx(annualized_expected_return(returns, factor), rel=1e-12)
    # The same series and factor as the KPI beside it in the request.
    assert pair.output.portfolio_volatility == kpi.output.volatility
    rate = rates["risk_free_annual_rate"]
    assert pair.output.capital_market_line_slope == capital_market_line_slope(pair.output.portfolio_expected_annual_return, pair.output.portfolio_volatility, rate)
    if rate == 0:
        # At a rate of 0 the line's slope is the Sharpe ratio; at another rate the two charge it differently
        # (per year for the line, per observation for the Sharpe), in this mode as in the other.
        assert pair.output.capital_market_line_slope == pytest.approx(kpi.output.sharpe, rel=1e-12)


@pytest.mark.asyncio
async def test_the_historical_answer_says_so_and_counts_the_portfolio_s_observations(monkeypatch):
    results = await _portfolio(monkeypatch, "historical")
    pair, kpi = results["pair"].metadata, results["kpi"].metadata
    current = (await _portfolio(monkeypatch, "current_composition"))["pair"].metadata

    assert pair.method == "asset_risk_return_historical"
    assert current.method == "asset_risk_return_current_composition"
    assert pair.return_basis == RiskReturnBasis.TWRR
    assert (pair.n_observations, pair.calendar_days, pair.coverage) == (kpi.n_observations, kpi.calendar_days, kpi.coverage)
    assert pair.annualization_factor == kpi.annualization_factor
    assert (pair.n_observations, current.n_observations) == (len(twrr_read_on(WEEKDAYS)[0]), 34) == (25, 34)


@pytest.mark.asyncio
async def test_the_current_composition_counts_what_it_counted_before(monkeypatch):
    metadata = (await _portfolio(monkeypatch, "current_composition"))["pair"].metadata

    prepared = _prepared()
    assert (metadata.n_observations, metadata.calendar_days, metadata.coverage) == (prepared.n_observations, prepared.calendar_days, prepared.calendar_coverage)
    assert metadata.annualization_factor == prepared.annualization_factor


def _lost_series():
    """Ten days of history, then everything is lost, on a weekday: nothing after it can be compounded."""
    held = [(day, day, value) for day, value in twrr_history(DAILY_TWRR[:10], start=OBSERVATION_START)]
    lost_on = held[-1][0] + timedelta(days=1)
    return twrr_steps(*held, (lost_on, OBSERVATION_END, "-1"))


@pytest.mark.asyncio
async def test_without_a_portfolio_series_the_pair_is_refused_like_the_other_historical_measures(monkeypatch):
    results = await _portfolio(monkeypatch, "historical", series=_lost_series())
    pair, kpi = results["pair"], results["kpi"]

    assert kpi.status == RiskResultStatus.UNAVAILABLE  # premise: the historical KPI has no series
    assert pair.status == RiskResultStatus.UNAVAILABLE
    assert pair.output is None
    assert (pair.error.code, pair.error.message) == (kpi.error.code, kpi.error.message)


@pytest.mark.asyncio
async def test_without_a_portfolio_series_the_current_composition_still_answers(monkeypatch):
    pair = (await _portfolio(monkeypatch, "current_composition", series=_lost_series()))["pair"]

    assert pair.output is not None, pair.error
    assert len(pair.output.items) == 2


@pytest.mark.asyncio
async def test_without_a_portfolio_series_the_other_analytics_answer_as_before(monkeypatch):
    analytics = [
        {"instance_id": "correlation", "analytic_code": "correlation"},
        {"instance_id": "comparison", "analytic_code": "comparison", "parameters": {"comparison_asset_id": 2}},
    ]
    request = slice_request(mode="historical", analytics=analytics, start=OBSERVATION_START, end=OBSERVATION_END)
    results = await _execute(monkeypatch, request, series=_lost_series())

    # The holdings' own series are all `correlation` reads: it does not need the portfolio's.
    assert results["correlation"].output is not None, results["correlation"].error
    # `comparison` reads the portfolio's series and a benchmark's: refused with that series' error.
    assert results["comparison"].status == RiskResultStatus.UNAVAILABLE
    assert results["comparison"].error.code == RiskErrorCode.UNDEFINED_METRIC


@pytest.mark.asyncio
async def test_one_asset_reads_the_same_numbers_in_both_modes(monkeypatch):
    def request(mode: str) -> RiskQueryRequest:
        payload: dict[str, object] = {
            "scope": {"kind": "asset", "asset_id": 1},
            "date_range": {"start": OBSERVATION_START.isoformat(), "end": OBSERVATION_END.isoformat()},
            "target_currency": "EUR",
            "mode": mode,
            "analytics": [{"instance_id": "pair", "analytic_code": "asset_risk_return", "parameters": RATES}],
        }
        if mode == "current_composition":
            payload["composition_policy"] = "current_buy_and_hold"
        return RiskQueryRequest.model_validate(payload)

    current = (await _execute(monkeypatch, request("current_composition")))["pair"]
    historical = (await _execute(monkeypatch, request("historical")))["pair"]

    assert current.output is not None, current.error
    assert historical.output is not None, historical.error
    assert historical.output == current.output
    prepared = _prepared()
    expected = (prepared.n_observations, prepared.calendar_days, prepared.calendar_coverage)
    for metadata in (current.metadata, historical.metadata):
        assert (metadata.n_observations, metadata.calendar_days, metadata.coverage) == expected
    assert historical.output.items[0].weight == 1.0
    assert not math.isnan(historical.output.portfolio_volatility)
    assert (historical.metadata.n_observations, historical.metadata.annualization_factor, historical.metadata.coverage) == (
        current.metadata.n_observations,
        current.metadata.annualization_factor,
        current.metadata.coverage,
    )


# =============================================================================
# WHAT THE HISTORICAL PAIR SAYS ABOUT THE ASSETS
# =============================================================================

LAST_DAY = 40


def _every_day(start: int, step: int, first: int = -3) -> dict[int, int]:
    return {day: start + day * step % 11 for day in range(first, LAST_DAY + 1)}


A, B = _every_day(100, 7), _every_day(50, 5)
#: 10 A and 20 B from day 0.
BASE = (_deposit(0, "20000"), _buy(0, "A", "10", str(10 * A[0]), name="A"), _buy(0, "B", "20", str(20 * B[0]), name="B"))


@dataclass(frozen=True)
class Partial:
    """A book whose assets leave something to say, and what the measures of the assets say: the codes, and the asset left out."""

    book: _Book
    codes: set[str]
    excluded: str | None = None
    picked: str = ""


PARTIAL_BOOKS = {
    "an-asset-without-a-series": Partial(_Book([*BASE, _buy(5, "LOAN", "1", "500", name="loan")], {"A": A, "B": B}), {"assets_excluded"}, excluded="LOAN"),
    "an-asset-quoted-late": Partial(_Book([*BASE, _buy(5, "LATE", "10", "300", name="late")], {"A": A, "B": B, "LATE": _every_day(30, 3, first=12)}), {"analysis_starts_late", "short_history"}),
    # 4 A left on day 38 and arrive after the end
    "value-in-transit": Partial(_Book([*BASE, _Row(T.TRANSFER, 38, "-4", asset="A", name="leaves", unit_cost="100"), _Row(T.TRANSFER, 45, "4", asset="A", broker="other", pair="leaves", unit_cost="100")], {"A": A, "B": B}), {"zero_risk_residual_includes_in_transit"}),
    # B sold on day 20, NEVER never held: the series of the slice misses the second alone
    "a-slice": Partial(_Book([*BASE, _Row(T.SELL, 20, "-20", str(20 * B[20]), "B")], {"A": A, "B": B, "NEVER": _every_day(70, 3)}), {"slice_assets_not_held"}, picked="A B NEVER"),
}


@pytest.fixture
def no_holidays(monkeypatch) -> None:
    async def none() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_scope_module, "ensure_market_holidays", none)


async def _ask(stored: _Stored, mode: str, *codes: str, scope: dict[str, object]) -> dict[str, RiskAnalyticResult]:
    payload = {
        "scope": scope,
        "date_range": {"start": _day(0), "end": _day(LAST_DAY)},
        "target_currency": "EUR",
        "mode": mode,
        "analytics": [{"instance_id": code, "analytic_code": code, "parameters": {}} for code in codes],
    }
    if mode == "current_composition":
        payload["composition_policy"] = "current_buy_and_hold"
    response = await RiskService(stored.db).execute(user_id=stored.user_id, request=RiskQueryRequest.model_validate(payload))
    results = {item.analytic_code: item for item in response.items}
    assert [result.error for result in results.values() if result.output is None] == []
    return results


def _portfolio_of(stored: _Stored, case: Partial) -> dict[str, object]:
    return {"kind": "portfolio"} | ({"asset_ids": [stored.assets[name] for name in case.picked.split()]} if case.picked else {})


def _said(result: RiskAnalyticResult) -> dict[str, object]:
    """What a result says beside its figures."""
    return {
        "status": result.status,
        "warnings": sorted(warning.model_dump_json() for warning in result.warnings),
        "data_quality": result.data_quality,
        "excluded": result.metadata.excluded_assets,
        "sliced": result.metadata.sliced_asset_ids,
        "scope": result.metadata.scope_reference,
        "basis": result.metadata.return_basis,
    }


def _codes(result: RiskAnalyticResult) -> set[str]:
    return {warning.code for warning in result.warnings}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", PARTIAL_BOOKS)
async def test_the_historical_pair_says_what_the_historical_kpi_says(tmp_path, no_holidays, name):
    case = PARTIAL_BOOKS[name]
    async with _stored(tmp_path, case.book) as stored:
        results = await _ask(stored, "historical", "asset_risk_return", "historical_kpi", "correlation", scope=_portfolio_of(stored, case))
        ids = stored.assets
    pair, kpi, correlation = (results[code] for code in ("asset_risk_return", "historical_kpi", "correlation"))
    assert case.codes <= _codes(correlation), "premise: the measure of the assets has something to say"

    assert _said(pair) == _said(kpi)

    if case.picked:
        (warning,) = pair.warnings
        assert (pair.metadata.sliced_asset_ids, warning.details["asset_ids"]) == ([ids["A"], ids["B"]], [ids["NEVER"]])
    else:
        assert (pair.status, _codes(pair), pair.metadata.excluded_assets) == (RiskResultStatus.OK, set(), [])


@pytest.mark.asyncio
@pytest.mark.parametrize("name", PARTIAL_BOOKS)
async def test_the_pair_of_today_s_composition_keeps_what_it_said_of_the_assets(tmp_path, no_holidays, name):
    case = PARTIAL_BOOKS[name]
    async with _stored(tmp_path, case.book) as stored:
        pair = (await _ask(stored, "current_composition", "asset_risk_return", scope=_portfolio_of(stored, case)))["asset_risk_return"]
        ids = stored.assets

    assert case.codes <= _codes(pair)
    assert [item.asset_id for item in pair.metadata.excluded_assets] == ([ids[case.excluded]] if case.excluded else [])
    if case.excluded or case.picked:
        assert pair.status == RiskResultStatus.PARTIAL
    if case.picked:
        (warning,) = [warning for warning in pair.warnings if warning.code == "slice_assets_not_held"]
        assert (pair.metadata.sliced_asset_ids, warning.details["asset_ids"]) == ([ids["A"]], [ids["B"], ids["NEVER"]])


@pytest.mark.asyncio
async def test_the_pair_of_one_asset_says_it_starts_late_in_both_modes(tmp_path, no_holidays):
    """An asset alone has no portfolio around it: its own prices are all there is, in one mode as in the other."""
    case = PARTIAL_BOOKS["an-asset-quoted-late"]
    async with _stored(tmp_path, case.book) as stored:
        scope = {"kind": "asset", "asset_id": stored.assets["LATE"]}
        current, historical = [(await _ask(stored, mode, "asset_risk_return", scope=scope))["asset_risk_return"] for mode in ("current_composition", "historical")]

    assert case.codes <= _codes(historical)
    assert _said(historical) == _said(current)
