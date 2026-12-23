"""TJ-P2a: what a slice of the portfolio (a portfolio scope with ``asset_ids``) reads, through ``RiskService.execute``.

1. In historical mode the KPI, the VaR, the drawdown and the comparison read the slice's own series: the value of every
   asset picked and held on some day of the range, the ones sold since included, its purchases and sales kept out of the
   return. The basis is ``twrr``, the metadata names those assets, and ``slice_assets_not_held`` only the ones never held in
   the range.
2. The weights are still those of what is held at the end, and so are correlation and optimisation, and every measure of
   ``current_composition``: their numbers, their warning and their metadata did not change.
3. A day on which the slice has no known value leaves the readers of its series without an answer, and no other measure.
4. An asset held by somebody else, or at a broker out of the scope, is «not held», like one that does not exist.

Invented numbers. The expected values are worked out here from the closes, with plain arithmetic: the slice is bought at the
closes of day 0 and sold at a close, so a day's return is the value of what was held over its value the day before.

Isolation: PURE. A private SQLite file per test, and the optimiser's worker process ended by the test that starts it; the caches and the holidays are those of ``test_portfolio_twrr_new_money.py``.
Runs in ``./dev.py test services risk-sliced-portfolio``.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from uuid import uuid4

import pytest
import pytest_asyncio

import backend.app.services.risk.scope as risk_scope_module
from backend.app.db.models import Broker, BrokerUserAccess, Transaction, User, UserRole
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus, RiskReturnBasis
from backend.app.services.risk.quant.workers import shutdown_quant_worker_pools
from backend.app.services.risk.scope import RiskScopeNotFoundError
from backend.app.services.risk.service import RiskService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored

# The fixtures of the books: the first two run around every test here too
_empty_caches, _no_holiday_build, contexts = books._empty_caches, books._no_holiday_build, books.contexts

D, T = books.D, books.T
LAST_DAY = 40
SOLD_ON = 20

#: Quoted every day from the Friday before day 0, never twice at the same close.
A = {day: 100 + day * 7 % 11 for day in range(-3, LAST_DAY + 1)}
B = {day: 50 + day * 5 % 7 for day in range(-3, LAST_DAY + 1)}
C = {day: 200 + day * 8 % 13 for day in range(-3, LAST_DAY + 1)}
E = {day: 30 + day * 4 % 9 for day in range(-3, LAST_DAY + 1)}
CLOSES = {"A": A, "B": B, "C": C, "E": E}


def _bought(asset: str, quantity: int, day: int = 0, **extra) -> _Row:
    return _buy(day, asset, str(quantity), str(quantity * CLOSES[asset][day]), name=asset, **extra)


def _sold(asset: str, quantity: int, day: int, **extra) -> _Row:
    return _Row(T.SELL, day, f"-{quantity}", str(quantity * CLOSES[asset][day]), asset, **extra)


#: 10 A and 20 B from day 0, B sold on day 20; 100 E beside them, never in the slice of A and B; C is never held.
HELD = _Book([_deposit(0, "20000"), _bought("A", 10), _bought("B", 20), _bought("E", 100), _sold("B", 20, SOLD_ON)], CLOSES)

READERS = ("historical_kpi", "historical_var", "drawdown_summary", "comparison")
PARAMETERS = {"historical_var": {"horizon_days": 1}}


@pytest.fixture(autouse=True)
def _no_holidays_for_the_scope(monkeypatch) -> None:
    async def no_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_scope_module, "ensure_market_holidays", no_holidays)


@pytest_asyncio.fixture
async def optimiser() -> AsyncIterator[None]:
    """For the tests that ask for the optimisation, or for the simulation: its worker process ends with them."""
    yield
    await shutdown_quant_worker_pools()


async def _ask(stored: _Stored, picked: Sequence[str | int], *codes: str, mode: str = "historical", start: int = 0, last_day: int = LAST_DAY, user_id: int | None = None, **scope) -> dict[str, RiskAnalyticResult]:
    """One request on the slice of ``picked`` (names of the book, or raw ids); ``comparison`` is read against C."""
    parameters = PARAMETERS | {"comparison": {"comparison_asset_id": stored.assets.get("C")}}
    payload = {
        "scope": {"kind": "portfolio", "asset_ids": [stored.assets[name] if isinstance(name, str) else name for name in picked], **scope},
        "date_range": {"start": _day(start), "end": _day(last_day)},
        "target_currency": "EUR",
        "mode": mode,
        "analytics": [{"instance_id": code, "analytic_code": code, "parameters": parameters.get(code, {})} for code in codes],
    }
    if mode == "current_composition":
        payload["composition_policy"] = "current_buy_and_hold"
    response = await RiskService(stored.db).execute(user_id=user_id or stored.user_id, request=RiskQueryRequest.model_validate(payload))
    return {item.analytic_code: item for item in response.items}


def _moves(values: Sequence[float]) -> list[float]:
    return [after / before - 1 for before, after in pairwise(values)]


def _between(closes: dict[int, int], first: int, last: int) -> list[int]:
    return [closes[day] for day in range(first, last + 1)]


#: Day 0, bought at the close, 0; then 10 A and 20 B up to the day B goes, at its close; then A.
SLICE_RETURNS = [0.0, *_moves([10 * a + 20 * b for a, b in zip(_between(A, 0, SOLD_ON), _between(B, 0, SOLD_ON), strict=True)]), *_moves(_between(A, SOLD_ON, LAST_DAY))]


def _volatility(returns: Sequence[float]) -> float:
    """One return a day: 365 of them a year."""
    return statistics.stdev(returns) * math.sqrt(365)


def _deepest_fall(returns: Sequence[float]) -> float:
    level, peak, deepest = 1.0, 1.0, 0.0
    for value in returns:
        level *= 1 + value
        peak = max(peak, level)
        deepest = min(deepest, level / peak - 1)
    return deepest


def _not_held(result: RiskAnalyticResult) -> list[int]:
    """The assets the warning names; empty without a warning."""
    named = [warning.details["asset_ids"] for warning in result.warnings if warning.code == "slice_assets_not_held"]
    assert len(named) <= 1
    return named[0] if named else []


@dataclass(frozen=True)
class _Told:
    """What a result says it was measured on."""

    basis: RiskReturnBasis
    assets: list[int]
    never_held: list[int]
    observations: int


def _told(result: RiskAnalyticResult) -> _Told:
    assert result.output is not None, result.error
    assert result.metadata.scope_reference.endswith("/assets:" + ",".join(map(str, result.metadata.sliced_asset_ids)))
    return _Told(result.metadata.return_basis, result.metadata.sliced_asset_ids, _not_held(result), result.metadata.n_observations)


# =============================================================================
# 1. THE SERIES OF THE SLICE
# =============================================================================


@pytest.mark.asyncio
async def test_a_sliced_historical_kpi_reads_the_slice_series(tmp_path):
    """A and B together while B was held, then A. Neither the portfolio, which holds E too, nor A at all of the slice."""
    async with _stored(tmp_path, HELD) as stored:
        result = (await _ask(stored, "AB", "historical_kpi"))["historical_kpi"]
        assert _told(result) == _Told(RiskReturnBasis.TWRR, [stored.assets["A"], stored.assets["B"]], [], len(SLICE_RETURNS))
        whole = (await stored.risk(LAST_DAY, "historical_kpi"))["historical_kpi"]
    expected = _volatility(SLICE_RETURNS)
    others = (_volatility([0.0, *_moves(_between(A, 0, LAST_DAY))]), whole.output.volatility)
    assert all(abs(other - expected) > 0.01 for other in others), "precondition: the three series tell themselves apart"
    assert result.metadata.method == "historical_twrr"
    assert result.output.volatility == pytest.approx(expected, rel=1e-9)
    assert result.output.max_drawdown == pytest.approx(_deepest_fall(SLICE_RETURNS), rel=1e-9)
    assert result.output.worst_realization == pytest.approx(min(SLICE_RETURNS), rel=1e-9)


@pytest.mark.asyncio
async def test_a_sliced_drawdown_declares_twrr(tmp_path):
    async with _stored(tmp_path, HELD) as stored:
        result = (await _ask(stored, "AB", "drawdown_summary"))["drawdown_summary"]
    assert (result.output.return_basis, result.metadata.return_basis) == (RiskReturnBasis.TWRR, RiskReturnBasis.TWRR)
    assert (result.output.calculation_basis, result.metadata.method) == ("historical_twrr", "historical_twrr")
    assert result.output.maximum_drawdown == pytest.approx(_deepest_fall(SLICE_RETURNS), rel=1e-9)


@pytest.mark.asyncio
async def test_a_sliced_var_reads_the_slice_series(tmp_path):
    """On a horizon of a day the worst stretch is the worst return, on its day."""
    async with _stored(tmp_path, HELD) as stored:
        output = (await _ask(stored, "AB", "historical_var"))["historical_var"].output
    assert output.observations == len(SLICE_RETURNS)
    worst = min(SLICE_RETURNS)
    assert output.worst_horizon.compounded_return == pytest.approx(worst, rel=1e-9)
    assert output.worst_horizon.end_date == _day(SLICE_RETURNS.index(worst))


@pytest.mark.asyncio
async def test_a_sliced_comparison_reads_the_slice_series(tmp_path):
    """Against C, day by day, its move of day 0 included."""
    benchmark = _moves(_between(C, -1, LAST_DAY))
    beta = statistics.covariance(SLICE_RETURNS, benchmark) / statistics.variance(benchmark)
    async with _stored(tmp_path, HELD) as stored:
        output = (await _ask(stored, "AB", "comparison"))["comparison"].output
    assert output.observations == len(benchmark) == len(SLICE_RETURNS)
    assert output.beta == pytest.approx(beta, rel=1e-9)
    assert output.correlation == pytest.approx(statistics.correlation(SLICE_RETURNS, benchmark), rel=1e-9)


@pytest.mark.asyncio
async def test_the_weights_of_a_slice_stay_on_what_is_held_at_the_end(tmp_path, contexts):
    """The series of A and B beside the weight of A alone."""
    async with _stored(tmp_path, HELD) as stored:
        await _ask(stored, "AB", "historical_kpi")
        a, b = stored.assets["A"], stored.assets["B"]
    (context,) = contexts
    assert context.primary_returns == pytest.approx(SLICE_RETURNS, abs=1e-12)
    assert context.weights == {a: 1.0} and context.cash_weight == 0
    assert float(context.scope_value) == 10 * A[LAST_DAY]
    assert (context.sliced_asset_ids, context.series_sliced_asset_ids) == ((a,), (a, b))


# =============================================================================
# 2. WHAT EACH MEASURE OF A REQUEST SAYS IT IS ABOUT
# =============================================================================


@pytest.mark.asyncio
async def test_each_measure_of_a_request_names_the_assets_it_left_out(tmp_path, optimiser):
    """A and E held to the end, B sold on day 20, C never held. The series has three assets, the per-asset readers two."""
    async with _stored(tmp_path, HELD) as stored:
        a, b, c, e = (stored.assets[name] for name in "ABCE")
        results = await _ask(stored, "ABCE", *READERS, "correlation", "portfolio_optimization")
    days = LAST_DAY + 1
    assert {code: _told(result) for code, result in results.items()} == {
        **dict.fromkeys(READERS, _Told(RiskReturnBasis.TWRR, [a, b, e], [c], days)),
        **dict.fromkeys(("correlation", "portfolio_optimization"), _Told(RiskReturnBasis.PRICE_ONLY, [a, e], [b, c], days)),
    }
    assert results["correlation"].output.asset_ids == [a, e]
    assert {result.status for result in results.values()} == {RiskResultStatus.PARTIAL}, "an asset never held is something left out"


@pytest.mark.asyncio
async def test_an_asset_sold_since_leaves_nothing_out_of_the_series(tmp_path):
    """The readers of the series are whole; the correlation of the same request is not."""
    async with _stored(tmp_path, HELD) as stored:
        results = await _ask(stored, "ABE", *READERS, "correlation")
        assert _not_held(results["correlation"]) == [stored.assets["B"]], "precondition: today's holdings lack one"
    assert {code: (results[code].status, _not_held(results[code])) for code in READERS} == dict.fromkeys(READERS, (RiskResultStatus.OK, []))


@pytest.mark.asyncio
async def test_a_slice_sold_whole_is_not_found(tmp_path):
    async with _stored(tmp_path, HELD) as stored:
        for picked in ("B", "BC"):
            with pytest.raises(RiskScopeNotFoundError):
                await _ask(stored, picked, "historical_kpi")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("start", "in_the_series"),
    [
        # Held at the start of the day it was sold on
        pytest.param(5, True, id="sold-on-the-first-day-of-the-range"),
        pytest.param(6, False, id="sold-the-day-before"),
    ],
)
async def test_an_asset_sold_before_the_range_was_never_held_in_it(tmp_path, start, in_the_series):
    """B goes on day 5. From that close on the slice is A alone, whatever the range says of B."""
    book = _Book([_deposit(0, "20000"), _bought("A", 10), _bought("B", 20), _sold("B", 20, 5)], CLOSES)
    alone = _moves(_between(A, start, LAST_DAY))
    async with _stored(tmp_path, book) as stored:
        a, b = stored.assets["A"], stored.assets["B"]
        results = await _ask(stored, "AB", *READERS, start=start)
    held, never = ([a, b], []) if in_the_series else ([a], [b])
    assert {code: _told(result) for code, result in results.items()} == dict.fromkeys(READERS, _Told(RiskReturnBasis.TWRR, held, never, len(alone)))
    assert results["historical_kpi"].output.volatility == pytest.approx(_volatility(alone), rel=1e-9)


# =============================================================================
# 3. THE MEASURES OF TODAY'S HOLDINGS
# =============================================================================


@pytest.mark.asyncio
async def test_the_current_composition_of_a_slice_replays_what_is_held_today(tmp_path):
    """The same slice at today's weights: A alone, from the close before day 0, with B and C left out."""
    alone = _moves(_between(A, -1, LAST_DAY))
    async with _stored(tmp_path, HELD) as stored:
        a, b, c = (stored.assets[name] for name in "ABC")
        results = await _ask(stored, "ABC", "historical_kpi", "historical_var", "comparison", "correlation", "risk_contribution", mode="current_composition")
    replayed = ("historical_kpi", "historical_var", "comparison")
    assert {code: _told(result) for code, result in results.items()} == {
        **dict.fromkeys(replayed, _Told(RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST, [a], [b, c], len(alone))),
        **dict.fromkeys(("correlation", "risk_contribution"), _Told(RiskReturnBasis.PRICE_ONLY, [a], [b, c], len(alone))),
    }
    assert results["historical_kpi"].output.volatility == pytest.approx(_volatility(alone), rel=1e-9)
    assert [(item.asset_id, item.weight) for item in results["risk_contribution"].output.items] == [(a, 1.0)]


#: A and E are quoted on weekdays and B every day: its series is read on more days than their joint calendar has.
WEEKDAYS = [day for day in range(-3, LAST_DAY + 1) if _day(day).weekday() < 5]
ON_WEEKDAYS = _Book(HELD.rows, {**CLOSES, **{name: {day: CLOSES[name][day] for day in WEEKDAYS} for name in "AE"}})


@pytest.mark.asyncio
async def test_the_optimisation_of_a_slice_annualises_on_the_calendar_of_its_assets(tmp_path, optimiser):
    """A year has as many returns as the calendar of the prices says, 30 weekdays in 40 days: the app counts from the eve of day
    0 to day 39, and declares that factor. Not as many as the days the slice's own series is read on."""
    async with _stored(tmp_path, ON_WEEKDAYS) as stored:
        result = (await _ask(stored, "ABE", "portfolio_optimization"))["portfolio_optimization"]
        whole = (await stored.risk(LAST_DAY, "historical_kpi"))["historical_kpi"]
    assert [day for day in WEEKDAYS if day >= 0][-1] == 39 and len([day for day in WEEKDAYS if day >= 0]) == 30
    a_year = 30 * 365 / 40
    assert result.metadata.annualization_factor == pytest.approx(a_year)
    assert whole.metadata.annualization_factor > a_year + 10, "precondition: what was held is read on more days"
    assert result.output.expected_annual_return == pytest.approx(result.output.expected_period_return * a_year, rel=1e-9)


# =============================================================================
# 4. A DAY WITHOUT A VALUE
# =============================================================================


#: Z, in dollars and without a rate, is bought for 100 euros on day 5: from then on nobody knows what the slice is worth.
WITHOUT_A_RATE = _Book([*HELD.rows, _buy(5, "Z", "1", "100", name="Z")], {**CLOSES, "Z": {day: 100 + day for day in range(5, LAST_DAY + 1)}}, currencies={"Z": "USD"})


@pytest.mark.asyncio
async def test_a_day_without_a_value_stops_only_the_readers_of_the_series(tmp_path):
    async with _stored(tmp_path, WITHOUT_A_RATE) as stored:
        results = await _ask(stored, "AEZ", *READERS, "correlation")
        a, e, z = (stored.assets[name] for name in "AEZ")
    for code in READERS:
        result = results[code]
        assert (result.status, result.output) == (RiskResultStatus.UNAVAILABLE, None), code
        assert (result.error.code, result.error.details) == (RiskErrorCode.UNDEFINED_METRIC, {"first_unknown_day": _day(5).isoformat()}), code
        assert (result.metadata.return_basis, result.metadata.sliced_asset_ids) == (RiskReturnBasis.TWRR, sorted((a, e, z))), code
    pair = next(cell for cell in results["correlation"].output.cells if (cell.row_asset_id, cell.column_asset_id) == (a, e))
    assert pair.value == pytest.approx(statistics.correlation(_moves(_between(A, -1, LAST_DAY)), _moves(_between(E, -1, LAST_DAY))), rel=1e-9)


@pytest.mark.asyncio
async def test_a_day_without_a_value_does_not_stop_the_optimisation(tmp_path, optimiser):
    """It reads A and E on their prices, as the correlation does."""
    async with _stored(tmp_path, WITHOUT_A_RATE) as stored:
        result = (await _ask(stored, "AEZ", "portfolio_optimization"))["portfolio_optimization"]
    assert result.output is not None, result.error


# =============================================================================
# 5. WHOSE ASSETS
# =============================================================================


async def _held_by_another_user(stored: _Stored, asset: str) -> int:
    """A second user, whose own broker holds ``asset`` from day 0. Returns their id."""
    tag = uuid4().hex[:12]
    user, broker = User(username=tag, email=f"{tag}@test.com", hashed_password="x", is_active=True), Broker(name=f"theirs {tag}")
    stored.db.add_all([user, broker])
    await stored.db.flush()
    stored.db.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=D("1")))
    stored.db.add(Transaction(broker_id=broker.id, type=T.DEPOSIT, date=_day(0), quantity=D("0"), amount=D("5000"), currency="EUR"))
    stored.db.add(Transaction(broker_id=broker.id, asset_id=stored.assets[asset], type=T.BUY, date=_day(0), quantity=D("10"), amount=D(-10 * CLOSES[asset][0]), currency="EUR"))
    await stored.db.commit()
    return user.id


@pytest.mark.asyncio
async def test_an_asset_of_another_user_is_only_ever_not_held(tmp_path):
    """C is somebody else's. Picked beside A it is named as one never held, as an id that no asset has; alone, the slice is
    not found. The numbers are those of A."""
    nobody = 987_654
    alone = [0.0, *_moves(_between(A, 0, LAST_DAY))]
    async with _stored(tmp_path, HELD) as stored:
        other = await _held_by_another_user(stored, "C")
        a, c = stored.assets["A"], stored.assets["C"]
        theirs = (await _ask(stored, "C", "historical_kpi", user_id=other))["historical_kpi"]
        assert _told(theirs).assets == [c], "precondition: the other user does hold it"
        results = await _ask(stored, ["A", "C", nobody], *READERS)
        for picked in (["C"], [nobody]):
            with pytest.raises(RiskScopeNotFoundError):
                await _ask(stored, picked, "historical_kpi")
    assert {code: _told(result) for code, result in results.items()} == dict.fromkeys(READERS, _Told(RiskReturnBasis.TWRR, [a], [c, nobody], len(alone)))
    assert results["historical_kpi"].output.volatility == pytest.approx(_volatility(alone), rel=1e-9)


@pytest.mark.asyncio
async def test_an_asset_held_at_a_broker_out_of_the_scope_is_not_held(tmp_path):
    """B was held at the other broker, and sold there on day 20: the slice of the first one never held it."""
    rows = [_deposit(0, "5000"), _bought("A", 10), _deposit(0, "5000", broker="other"), _bought("B", 20, broker="other"), _sold("B", 20, SOLD_ON, broker="other")]
    async with _stored(tmp_path, _Book(rows, CLOSES)) as stored:
        a, b = stored.assets["A"], stored.assets["B"]
        one = (await _ask(stored, "AB", "historical_kpi", broker_ids=[stored.brokers["main"]]))["historical_kpi"]
        both = (await _ask(stored, "AB", "historical_kpi"))["historical_kpi"]
    assert (_told(both).assets, _told(both).never_held) == ([a, b], []), "precondition: in both brokers it was"
    assert (_told(one).assets, _told(one).never_held) == ([a], [b])
    assert one.output.volatility == pytest.approx(_volatility([0.0, *_moves(_between(A, 0, LAST_DAY))]), rel=1e-9)
    assert both.output.volatility == pytest.approx(_volatility(SLICE_RETURNS), rel=1e-9)
