"""AI Export beside Risk on a stored portfolio: the measures of today's holdings and those of the portfolio's own history (TJ-P3).

``RiskService`` is the real one. Every figure is compared with Risk's answer to a request this file writes itself, over a
window written as two dates. What the components send, and what they do with an error, is tested with a stub in
``test_ai_export_components_risk_evidence.py`` and ``test_ai_export_components_recent_volatility.py``.

THE BOOK. ``main`` holds only cash until 40 days before the end, then buys SHARE and TWIN, whose returns are almost the
same; ``side`` holds GOLD from the first day, 14 months before the end. So over the 12 months the portfolio's own volatility
is far below that of today's weights, and a figure read in the wrong mode cannot pass for the right one. The young portfolios
buy SHARE and GOLD on the day they open, inside the 12 months. Prices are invented, on weekdays, in EUR.

Isolation: no lane database, no server, no network. Each test has a private SQLite file under ``tmp_path``, with the books and
the fixtures of ``test_portfolio_twrr_new_money.py`` (empty portfolio caches, no holiday build).

Runs in ``./dev.py test services ai-export``.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping
from datetime import date

import pytest

import backend.app.services.ai_export.components.recent_volatility as recent_volatility_module
import backend.app.services.ai_export.components.risk_evidence as risk_evidence_module
import backend.app.services.risk.scope as risk_scope_module
from backend.app.db.models import Broker, BrokerUserAccess, UserRole
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskAnalyticRequest, RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskMode
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.recent_volatility import PortfolioRecentVolatilityPayload, _build_recent_volatility
from backend.app.services.ai_export.components.risk_evidence import PAIRS_MIN_CORRELATION, PAIRS_MIN_RISK_SHARE_RATIO, PortfolioRiskConcentrationPayload, PortfolioTailRiskPayload, _build_correlated_pairs, _build_risk_concentration, _build_tail_risk
from backend.app.services.ai_export.components.types import BrokerScopeSource, BuildScope, DetailLevel, Domain
from backend.app.services.ai_export.dependencies import BuildContext, build_bucket_plan_for_scope
from backend.app.services.risk.service import RiskService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored

_empty_caches, _no_holiday_build = books._empty_caches, books._no_holiday_build

LAST_DAY = 420
PERIOD_END = date(2026, 3, 2)
TWELVE_MONTHS = DateRangeModel(start=date(2025, 3, 2), end=PERIOD_END)
SIXTY_DAYS = DateRangeModel(start=date(2026, 1, 2), end=PERIOD_END)
BAD_MONTH = {"confidence_level": 0.95, "horizon_days": 30}


@pytest.fixture(autouse=True)
def _no_holidays_for_the_history(monkeypatch) -> None:
    """The portfolio's own series asks for the holidays through the scope module too."""

    async def no_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_scope_module, "ensure_market_holidays", no_holidays)


# =============================================================================
# THE BOOKS
# =============================================================================


def _prices() -> dict[str, dict[int, float]]:
    """SHARE and TWIN share most of each day's move; GOLD moves on its own."""
    draw = random.Random(20260302)
    values, series = {"SHARE": 100.0, "TWIN": 50.0, "GOLD": 100.0}, {"SHARE": {}, "TWIN": {}, "GOLD": {}}
    for day in range(-10, LAST_DAY + 1):
        if _day(day).weekday() >= 5:
            continue
        for name, value in values.items():
            series[name][day] = round(value, 4)
        common = draw.gauss(0, 0.012)
        values["SHARE"] *= math.exp(common + draw.gauss(0, 0.003))
        values["TWIN"] *= math.exp(common + draw.gauss(0, 0.003))
        values["GOLD"] *= math.exp(draw.gauss(0, 0.01))
    return series


PRICES = _prices()


def _bought(day: int, asset: str, quantity: int, broker: str = "main") -> _Row:
    """A purchase at the last close known on the day."""
    close = PRICES[asset][max(quoted for quoted in PRICES[asset] if quoted <= day)]
    return _buy(day, asset, str(quantity), f"{close * quantity:.2f}", name=f"{asset} {day}", broker=broker)


BOUGHT_LATE = _Book(
    [_deposit(0, "10000"), _deposit(0, "5000", broker="side"), _bought(0, "GOLD", 30, "side"), _bought(LAST_DAY - 40, "SHARE", 25), _bought(LAST_DAY - 40, "TWIN", 40)],
    PRICES,
)
WHOLE, FILTERED = pytest.param(("main", "side"), id="whole portfolio"), pytest.param(("main",), id="one broker")


def _opened(days_before_the_end: int) -> _Book:
    day = LAST_DAY - days_before_the_end
    return _Book([_deposit(day, "10000"), _bought(day, "SHARE", 30), _bought(day, "GOLD", 20)], {name: PRICES[name] for name in ("SHARE", "GOLD")})


# =============================================================================
# THE EXPORT, AND RISK ASKED DIRECTLY
# =============================================================================


def _export(stored: _Stored, brokers: tuple[str, ...]) -> tuple[BuildContext, BuildScope]:
    owned = tuple(stored.brokers.values())
    asked = tuple(stored.brokers[name] for name in brokers)
    scope = BuildScope(
        request_id="tj-p3-real-history",
        user_id=stored.user_id,
        domain=Domain.PORTFOLIO,
        detail_level=DetailLevel.STANDARD,
        period_start=date(2025, 12, 2),
        period_end=PERIOD_END,
        target_currency="EUR",
        broker_scope=asked,
        broker_scope_source=BrokerScopeSource.OWNED if set(asked) == set(owned) else BrokerScopeSource.REQUESTED,
        owned_broker_ids=owned,
    )
    return BuildContext(build_component_registry(), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=stored.db), scope


async def _risk(stored: _Stored, brokers: tuple[str, ...], window: DateRangeModel, mode: RiskMode, analytics: Mapping[str, dict]) -> dict[str, RiskAnalyticResult]:
    """Risk's own answers, by analytic."""
    policy = {"composition_policy": "current_buy_and_hold"} if mode is RiskMode.CURRENT_COMPOSITION else {}
    request = RiskQueryRequest(
        scope={"kind": "portfolio", "broker_ids": [stored.brokers[name] for name in brokers]},
        date_range=window,
        target_currency="EUR",
        mode=mode,
        analytics=[RiskAnalyticRequest(instance_id=code, analytic_code=code, parameters=parameters) for code, parameters in analytics.items()],
        **policy,
    )
    return {item.analytic_code: item for item in (await RiskService(stored.db).execute(user_id=stored.user_id, request=request)).items}


async def _history(stored: _Stored, brokers: tuple[str, ...] = ("main",), window: DateRangeModel = TWELVE_MONTHS) -> dict[str, RiskAnalyticResult]:
    return await _risk(stored, brokers, window, RiskMode.HISTORICAL, {"historical_var": BAD_MONTH, "historical_kpi": {}})


def _answer(result: RiskAnalyticResult) -> dict:
    """All a result says, but the name of the request's item and the instant it was computed."""
    return result.model_dump(exclude={"instance_id": True, "metadata": {"computed_at"}})


def _printed_volatility(payload: PortfolioRiskConcentrationPayload) -> float:
    """The volatility of today's weights. The one place that names the payload's field."""
    return payload.todays_holdings_volatility_ratio


# =============================================================================
# TODAY'S WEIGHTS: THE CONTRIBUTIONS AND THE PAIRS STAY THEIRS
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("brokers", [WHOLE, FILTERED])
async def test_the_contributions_and_the_pairs_are_those_of_todays_weights(tmp_path, brokers):
    async with _stored(tmp_path, BOUGHT_LATE) as stored:
        today = await _risk(stored, brokers, TWELVE_MONTHS, RiskMode.CURRENT_COMPOSITION, {"risk_contribution": {}, "correlation": {}})
        lived = await _history(stored, brokers)
        context, _scope = _export(stored, brokers)
        concentration = await _build_risk_concentration(context, {})
        pairs = await _build_correlated_pairs(context, {})

    contribution, correlation = today["risk_contribution"], today["correlation"]
    assert contribution.output is not None and correlation.output is not None, "precondition: Risk measures today's weights"
    assert lived["historical_kpi"].output.volatility < 0.7 * contribution.output.portfolio_volatility, "precondition: the history's volatility is another one"

    assert _printed_volatility(concentration) == contribution.output.portfolio_volatility
    assert {row.asset_id: (row.weight_ratio, row.risk_share_ratio) for row in concentration.rows} == {item.asset_id: (item.weight, item.percentage_contribution) for item in contribution.output.items}
    assert (concentration.effective_number_of_assets, concentration.diversification_multiple, concentration.excluded_weight_ratio) == (
        contribution.output.effective_number_of_assets,
        contribution.output.diversification_ratio,
        contribution.output.excluded_weight,
    )

    # Every holding carries risk and there are three at most, so the section lists every pair, on one side or the other.
    # The two halves of the matrix can differ in the last digit.
    assert all(abs(item.percentage_contribution) >= PAIRS_MIN_RISK_SHARE_RATIO for item in contribution.output.items), "precondition: no holding is left out of the pairs"
    cells = {frozenset((cell.row_asset_id, cell.column_asset_id)): cell.value for cell in correlation.output.cells if cell.row_asset_id != cell.column_asset_id}
    high = {pair: value for pair, value in cells.items() if value >= PAIRS_MIN_CORRELATION}
    assert set(high) == {frozenset((stored.assets["SHARE"], stored.assets["TWIN"]))}, "precondition: SHARE and TWIN move together, GOLD with neither"
    assert {frozenset((row.first_asset_id, row.second_asset_id)): row.correlation for row in pairs.high_pairs} == pytest.approx(high, rel=1e-12)
    assert {frozenset((row.first_asset_id, row.second_asset_id)): row.correlation for row in pairs.low_pairs} == pytest.approx({pair: value for pair, value in cells.items() if pair not in high}, rel=1e-12)

    for payload, result in ((concentration, contribution), (pairs, correlation)):
        measured = result.metadata
        assert (payload.status.value, payload.composition_as_of) == (result.status.value, measured.composition_as_of)
        assert (payload.requested_start, payload.requested_end) == (TWELVE_MONTHS.start, TWELVE_MONTHS.end)
        assert (payload.analyzed_start, payload.analyzed_end, payload.n_observations, payload.coverage_ratio) == (measured.analyzed_range.start, measured.analyzed_range.end, measured.n_observations, measured.coverage)


# =============================================================================
# THE TWO ROWS: THE PORTFOLIO'S OWN HISTORY AND TODAY'S HOLDINGS
# =============================================================================


def _window_of(result: RiskAnalyticResult) -> tuple:
    measured = result.metadata
    return result.status.value, measured.analyzed_range.start, measured.analyzed_range.end, measured.n_observations


def _bad_months(payload: PortfolioTailRiskPayload) -> dict[str, tuple]:
    """Each row of the bad month: its window and its figures."""
    return {
        row.measured_on.value: (
            (row.status.value, row.analyzed_start, row.analyzed_end, row.n_observations),
            (row.value_at_risk_loss_ratio, row.expected_shortfall_loss_ratio, row.worst_window_return_ratio, row.worst_window_start, row.worst_window_end, row.horizon_observations, row.overlapping_windows),
            row.coverage_ratio,
        )
        for row in payload.rows
    }


def _bad_month(result: RiskAnalyticResult) -> tuple:
    """The same, from Risk's answer."""
    output, worst = result.output, result.output.worst_horizon
    return _window_of(result), (output.value_at_risk, output.conditional_value_at_risk, worst.compounded_return, worst.start_date, worst.end_date, output.horizon_observations, output.observations), result.metadata.coverage


def _volatilities(payload: PortfolioRecentVolatilityPayload) -> dict[tuple[str, str], tuple]:
    """Each figure of the portfolio, by row and window: the volatility, the window it was measured on, its factor."""
    facts = {(item.measured_on.value, item.window.value): ((item.status.value, item.analyzed_start, item.analyzed_end, item.n_observations), item.annualization_factor) for item in payload.windows}
    figures = {(row.measured_on.value, window): figure for row in payload.portfolio_rows for window, figure in (("long", row.long_volatility_ratio), ("recent", row.recent_volatility_ratio))}
    return {key: (figure, *facts[key]) for key, figure in figures.items()}


def _volatility(result: RiskAnalyticResult) -> tuple:
    """The same, from Risk's answer: ``historical_kpi`` on the history, ``risk_contribution`` on today's holdings."""
    figure = result.output.volatility if result.analytic_code == "historical_kpi" else result.output.portfolio_volatility
    return figure, _window_of(result), result.metadata.annualization_factor


async def _today(stored: _Stored, brokers: tuple[str, ...] = ("main",), window: DateRangeModel = TWELVE_MONTHS) -> dict[str, RiskAnalyticResult]:
    return await _risk(stored, brokers, window, RiskMode.CURRENT_COMPOSITION, {"risk_contribution": {}, "historical_var": BAD_MONTH})


@pytest.mark.asyncio
@pytest.mark.parametrize("brokers", [WHOLE, FILTERED])
async def test_each_row_is_risks_own_answer_in_its_mode(tmp_path, brokers):
    async with _stored(tmp_path, BOUGHT_LATE) as stored:
        year, recent = await _history(stored, brokers), await _history(stored, brokers, SIXTY_DAYS)
        year_today, recent_today = await _today(stored, brokers), await _today(stored, brokers, SIXTY_DAYS)
        context, scope = _export(stored, brokers)
        results = (
            await risk_evidence_module.portfolio_history_tail_result(context, scope),
            await risk_evidence_module.portfolio_history_volatility_result(context, scope),
            await recent_volatility_module.portfolio_history_recent_volatility_result(context, scope),
        )
        tail = await _build_tail_risk(context, {})
        volatility = await _build_recent_volatility(context, {})
        concentration = await _build_risk_concentration(context, {})

    assert year["historical_var"].output.value_at_risk < year_today["historical_var"].output.value_at_risk, "precondition: today's holdings have another bad month"
    for lived, today in ((year, year_today), (recent, recent_today)):
        assert lived["historical_kpi"].output.volatility < 0.9 * today["risk_contribution"].output.portfolio_volatility, "precondition: today's holdings have another volatility"

    assert [_answer(result) for result in results] == [_answer(result) for result in (year["historical_var"], year["historical_kpi"], recent["historical_kpi"])]
    assert _bad_months(tail) == {"portfolio_history": _bad_month(year["historical_var"]), "todays_holdings": _bad_month(year_today["historical_var"])}
    figures = _volatilities(volatility)
    assert figures == {
        ("portfolio_history", "long"): _volatility(year["historical_kpi"]),
        ("portfolio_history", "recent"): _volatility(recent["historical_kpi"]),
        ("todays_holdings", "long"): _volatility(year_today["risk_contribution"]),
        ("todays_holdings", "recent"): _volatility(recent_today["risk_contribution"]),
    }
    assert figures["todays_holdings", "long"][0] == _printed_volatility(concentration), "one long figure on today's holdings in the whole export"


@pytest.mark.asyncio
async def test_a_portfolio_younger_than_the_window_is_measured_from_its_own_start(tmp_path):
    """Opened on day 220, 14 August 2025, 200 days before the end. The prices, and so the returns, are those of the weekdays.
    Today's holdings are measured on the prices of the whole window."""
    weekdays = [day for day in range(220, LAST_DAY + 1) if _day(day).weekday() < 5]
    lived = ("ok", date(2025, 8, 14), PERIOD_END, len(weekdays))
    async with _stored(tmp_path, _opened(200)) as stored:
        asked, today = await _history(stored), await _today(stored)
        context, _scope = _export(stored, ("main",))
        tail, volatility = await _build_tail_risk(context, {}), await _build_recent_volatility(context, {})

    assert [_window_of(asked[code]) for code in ("historical_var", "historical_kpi")] == [lived, lived]
    assert today["historical_var"].metadata.analyzed_range.start < date(2025, 3, 5), "precondition: the prices go back twelve months"
    assert _bad_months(tail) == {"portfolio_history": _bad_month(asked["historical_var"]), "todays_holdings": _bad_month(today["historical_var"])}
    figures = _volatilities(volatility)
    assert figures["portfolio_history", "long"][:2] == (asked["historical_kpi"].output.volatility, lived)
    assert figures["todays_holdings", "long"] == _volatility(today["risk_contribution"])


@pytest.mark.asyncio
async def test_fifty_days_of_history_are_too_few_for_the_bad_month(tmp_path):
    """Too few for the bad month of the history, enough for its volatility. Today's holdings have both, on their prices. Opened
    on Sunday 11 January 2026: the first weekday is the 12th."""
    async with _stored(tmp_path, _opened(50)) as stored:
        today = await _today(stored)
        context, _scope = _export(stored, ("main",))
        tail, volatility = await _build_tail_risk(context, {}), await _build_recent_volatility(context, {})

    missing = next(row for row in tail.rows if row.measured_on.value == "portfolio_history")
    assert (missing.status.value, missing.reason_code) == ("unavailable", "insufficient_history")
    assert (missing.value_at_risk_loss_ratio, missing.expected_shortfall_loss_ratio, missing.worst_window_return_ratio, missing.analyzed_start) == (None, None, None, None)
    assert _bad_months(tail)["todays_holdings"] == _bad_month(today["historical_var"])

    figures = _volatilities(volatility)
    assert figures["portfolio_history", "long"][0] is not None
    assert figures["portfolio_history", "long"][1][:3] == ("ok", date(2026, 1, 12), PERIOD_END)
    assert {row.measured_on.value: (row.windows_comparable, row.comparability_reason_code) for row in volatility.portfolio_rows} == {"portfolio_history": (False, "long_window_too_short"), "todays_holdings": (True, None)}


# =============================================================================
# A BROKER WITHOUT MOVEMENTS
# =============================================================================


@pytest.mark.asyncio
async def test_a_broker_without_movements_has_no_measure_and_every_section_gives_the_same_reason(tmp_path):
    """Nothing held and no history is a property of the data: no section calls it a failure."""
    async with _stored(tmp_path, BOUGHT_LATE) as stored:
        broker = Broker(name="empty")
        stored.db.add(broker)
        await stored.db.flush()
        stored.db.add(BrokerUserAccess(broker_id=broker.id, user_id=stored.user_id, role=UserRole.OWNER, share_percentage=1))
        await stored.db.commit()
        stored.brokers["empty"] = broker.id
        context, _scope = _export(stored, ("empty",))
        concentration = await _build_risk_concentration(context, {})
        tail = await _build_tail_risk(context, {})
        pairs = await _build_correlated_pairs(context, {})

    reasons = {"concentration": concentration, **{row.measured_on.value: row for row in tail.rows}, "pairs": pairs}
    assert {name: (said.status.value, said.reason_code) for name, said in reasons.items()} == dict.fromkeys(["concentration", "portfolio_history", "todays_holdings", "pairs"], ("unavailable", "insufficient_history"))
    assert (concentration.rows, pairs.high_pairs, pairs.low_pairs) == ((), (), ())
