"""TJ-B2 — the portfolio's weights on a list of dates: ``weights_on_dates`` reads what the engine already replayed.

The contract (``financial_math/portfolio/weights_on_dates.py``): one ``WeightsOnDate`` per asked date, in the asked
order. A weight is the asset's value over the perimeter's NAV, exact. An asset has no weight (None) when it is not held
that day, and when it is held without a value: then ``held_asset_ids`` and ``unvalued_asset_ids`` name it. ``cash_share``
is cash plus value in transit, exact too, below zero on an overdrawn account. A slice is weighed on its own value and has
no cash. Where the value is at or below zero, or the date is outside the run, there is no share at all.

Two kinds of test:

- the engine and the risk scope on one invented book, on a private SQLite file under ``tmp_path`` (the app schema, an
  engine of its own, NullPool, disposed at the end): today's weights and cash are those the risk page already shows;
- the rules one by one, on results built by hand.

PURE with respect to the lane: no session on its database, no server, no network, fixed past dates. The engine's blob
cache and the report's L2 cache are process-global and keyed by row ids, which every private book starts from 1: both are
emptied around each test.

RED on eb5e811c2, by absence: the module does not exist, so this file fails at collection.

Runs in ``./dev.py test services financial-math`` (the runner collects the whole ``test_financial_math/`` directory).
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.risk.scope import RiskAnalyticRequest, RiskQueryRequest
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.models import DailyPortfolioState, DailyStates, PortfolioCalculationResult, PositionFrame, StateSegment, ValuationSource
from backend.app.services.financial_math.portfolio.weights_on_dates import weights_on_dates
from backend.app.services.portfolio import report as report_module
from backend.app.services.risk.analytic_helpers import held_cash_weight
from backend.app.services.risk.results import build_execution_context
from backend.app.services.risk.scope import load_scope_inputs, prepare_asset_series

ZERO = Decimal("0")
#: The risk publishes floats, and its cash is a difference of sums: equal within float noise, not to the digit.
FLOAT_TOL = 1e-12


@pytest.fixture(autouse=True)
def _empty_portfolio_caches() -> Iterator[None]:
    engine_module._portfolio_blob_cache.clear()
    report_module._portfolio_l2_cache.clear()
    yield
    engine_module._portfolio_blob_cache.clear()
    report_module._portfolio_l2_cache.clear()


# =============================================================================
# 1. THE ENGINE AND THE RISK SCOPE ON ONE BOOK
# =============================================================================

START = date(2025, 1, 6)
T = TransactionType


def _day(offset: int) -> date:
    return START + timedelta(days=offset)


END = _day(20)

# (label, broker, asset, type, day, quantity, amount in EUR). The transfer of 400 leaves A on day 19 and reaches B on day
# 22: on END it is in transit.
_ROWS = (
    ("deposit_a", "A", None, T.DEPOSIT, 0, "0", "6000"),
    ("deposit_b", "B", None, T.DEPOSIT, 0, "0", "3900"),
    ("buy_x_a", "A", "X", T.BUY, 1, "20", "-2000"),
    ("buy_x_b", "B", "X", T.BUY, 1, "10", "-1000"),
    ("buy_sold", "A", "SOLD", T.BUY, 1, "5", "-500"),
    ("buy_unquoted", "A", "UNQUOTED", T.BUY, 2, "4", "-200"),
    ("buy_no_rate", "A", "NO_RATE", T.BUY, 2, "3", "-300"),
    ("sell_sold", "A", "SOLD", T.SELL, 8, "-5", "500"),
    ("buy_late", "B", "LATE", T.BUY, 10, "10", "-500"),
    ("cash_out", "A", None, T.CASH_TRANSFER, 19, "0", "-400"),
    ("cash_in", "B", None, T.CASH_TRANSFER, 22, "0", "400"),
)
#: X is worth 100, then 110 from day 15; LATE 50, then 60. UNQUOTED has no quote: its last trade values it at 50 a unit.
#: NO_RATE is quoted in USD and no EUR/USD rate is stored: held, but without a value.
_CLOSES = {"X": ("100", "110"), "LATE": ("50", "60"), "SOLD": ("100", "100"), "NO_RATE": ("100", "100")}
_CURRENCIES = {"NO_RATE": "USD"}


@dataclass(frozen=True)
class _Book:
    db: AsyncSession
    user_id: int
    brokers: dict[str, int]
    assets: dict[str, int]

    async def run(self, broker: str | None = None) -> PortfolioCalculationResult:
        """The engine's run of the whole portfolio, or of one broker, from the first transaction to END."""
        broker_ids = [self.brokers[broker]] if broker else None
        return await PortfolioCalculationEngine(self.db).calculate(user_id=self.user_id, broker_ids=broker_ids, date_to=END, target_currency="EUR", include_positions=True)

    def risk_request(self, broker: str | None = None, slice_labels: tuple[str, ...] | None = None) -> RiskQueryRequest:
        scope: dict[str, object] = {"kind": "portfolio"}
        if broker:
            scope["broker_ids"] = [self.brokers[broker]]
        if slice_labels:
            scope["asset_ids"] = [self.assets[label] for label in slice_labels]
        return RiskQueryRequest(scope=scope, date_range=DateRangeModel(start=START, end=END), target_currency="EUR", mode="historical", analytics=[RiskAnalyticRequest(instance_id="kpi", analytic_code="historical_kpi")])

    def by_label(self, weights: Mapping[int, Decimal | None]) -> dict[str, Decimal | None]:
        labels = {asset_id: label for label, asset_id in self.assets.items()}
        return {labels[asset_id]: weight for asset_id, weight in weights.items()}


@asynccontextmanager
async def _private_book(directory: Path) -> AsyncIterator[_Book]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'weights_on_dates.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as db:
            tag = uuid4().hex[:12]
            user = User(username=f"tjb2_{tag}", email=f"tjb2_{tag}@test.com", hashed_password="fakehash", is_active=True)
            brokers = {label: Broker(name=f"TJ-B2 {label} {tag}") for label in ("A", "B")}
            assets = {label: Asset(display_name=f"TJ-B2 {label} {tag}", currency=_CURRENCIES.get(label, "EUR"), asset_type=AssetType.STOCK) for label in ("X", "LATE", "SOLD", "UNQUOTED", "NO_RATE")}
            db.add_all([user, *brokers.values(), *assets.values()])
            await db.flush()
            db.add_all(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")) for broker in brokers.values())
            db.add_all(PriceHistory(asset_id=assets[label].id, date=_day(offset), close=Decimal(before if offset < 15 else after), currency=_CURRENCIES.get(label, "EUR"), source_plugin_key="tjb2_test") for label, (before, after) in _CLOSES.items() for offset in range(21))
            rows = {label: Transaction(broker_id=brokers[broker].id, asset_id=assets[asset].id if asset else None, type=kind, date=_day(offset), quantity=Decimal(quantity), amount=Decimal(amount), currency="EUR") for label, broker, asset, kind, offset, quantity, amount in _ROWS}
            db.add_all(rows.values())
            await db.flush()
            rows["cash_out"].related_transaction_id = rows["cash_in"].id
            rows["cash_in"].related_transaction_id = rows["cash_out"].id
            await db.commit()
            yield _Book(db=db, user_id=user.id, brokers={label: broker.id for label, broker in brokers.items()}, assets={label: asset.id for label, asset in assets.items()})
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_weights_on_a_date_before_a_purchase_are_null(tmp_path: Path) -> None:
    """None before the purchase and from the day of the sale; a weight from the purchase day on."""
    async with _private_book(tmp_path) as book:
        before, purchase = weights_on_dates(await book.run(), [_day(5), _day(10)])

    # Day 5: X 3000, SOLD 500, UNQUOTED 200, cash 5900. Day 10: SOLD is cash again, and 500 of it bought LATE. NAV 9600.
    nav = Decimal("9600")
    assert book.by_label(before.weights) == {"X": Decimal("3000") / nav, "SOLD": Decimal("500") / nav, "UNQUOTED": Decimal("200") / nav, "NO_RATE": None, "LATE": None}
    assert before.held_asset_ids == {book.assets[label] for label in ("X", "SOLD", "UNQUOTED", "NO_RATE")}
    assert before.unvalued_asset_ids == {book.assets["NO_RATE"]}
    assert book.by_label(purchase.weights) == {"X": Decimal("3000") / nav, "SOLD": None, "UNQUOTED": Decimal("200") / nav, "NO_RATE": None, "LATE": Decimal("500") / nav}
    assert before.cash_share == purchase.cash_share == Decimal("5900") / nav


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "broker,slice_labels,expected",
    [
        # X 3300 of 10000 (cash 5500, in transit 400)
        pytest.param(None, None, {"X": ("3300", "10000"), "LATE": ("600", "10000"), "UNQUOTED": ("200", "10000"), "NO_RATE": None, "SOLD": None}, id="whole-portfolio"),
        # A alone: X 2200, UNQUOTED 200, cash 3100; the transfer left the perimeter
        pytest.param("A", None, {"X": ("2200", "5500"), "UNQUOTED": ("200", "5500"), "NO_RATE": None, "SOLD": None}, id="one-broker"),
        # The slice is its own 100 %; SOLD is asked but no longer held, and the risk scope leaves it out
        pytest.param(None, ("X", "UNQUOTED", "NO_RATE", "SOLD"), {"X": ("3300", "3500"), "UNQUOTED": ("200", "3500"), "NO_RATE": None, "SOLD": None}, id="slice"),
    ],
)
async def test_todays_weights_match_the_risk_scope(tmp_path: Path, broker: str | None, slice_labels: tuple[str, ...] | None, expected: dict[str, tuple[str, str] | None]) -> None:
    """The valued assets weigh what the risk says. NO_RATE is held without a value: None here, 0 in the risk scope."""
    async with _private_book(tmp_path) as book:
        slice_ids = [book.assets[label] for label in slice_labels] if slice_labels else None
        [today] = weights_on_dates(await book.run(broker), [END], slice_asset_ids=slice_ids)
        risk = await load_scope_inputs(book.db, user_id=book.user_id, request=book.risk_request(broker, slice_labels))

    assert risk.composition_as_of == END, "precondition: the risk scope weighs the same day"
    assert risk.composition_error is None
    assert book.by_label(today.weights) == {label: Decimal(share[0]) / Decimal(share[1]) if share else None for label, share in expected.items()}
    assert today.held_asset_ids == set(risk.requested_asset_ids)
    assert today.unvalued_asset_ids == {book.assets["NO_RATE"]}
    valued = {asset_id: weight for asset_id, weight in risk.weights.items() if asset_id not in today.unvalued_asset_ids}
    assert {asset_id: float(weight) for asset_id, weight in today.weights.items() if weight is not None} == pytest.approx(valued, abs=FLOAT_TOL)
    assert {asset_id: risk.weights[asset_id] for asset_id in today.unvalued_asset_ids} == {book.assets["NO_RATE"]: 0}


@pytest.mark.asyncio
async def test_todays_cash_share_matches_held_cash_weight(tmp_path: Path) -> None:
    """Cash 5500 and 400 in transit of 10000: 59 %, without the 2 % the risk leaves out for want of a quote."""
    async with _private_book(tmp_path) as book:
        result = await book.run()
        [today] = weights_on_dates(result, [END])
        request = book.risk_request()
        inputs = await load_scope_inputs(book.db, user_id=book.user_id, request=request)
        prepared = await prepare_asset_series(book.db, asset_ids=inputs.requested_asset_ids, date_range=request.date_range, target_currency="EUR")
        context = build_execution_context(request=request, scope_inputs=inputs, prepared=prepared)

    state = result.daily_states.state_on(END)
    assert (state.cash_value, state.in_transit_market_value) == (Decimal("5500"), Decimal("400")), "precondition: cash, and a transfer still in transit"
    assert context.excluded_weight == pytest.approx(0.02), "precondition: the unquoted asset is in the risk's residual"
    assert today.cash_share == Decimal("0.59")
    assert float(today.cash_share) == pytest.approx(held_cash_weight(context), abs=FLOAT_TOL)


# =============================================================================
# 2. THE RULES, ON RESULTS BUILT BY HAND
# =============================================================================

A, B = 10, 20
X, Y, M = 100, 200, 300
D1, D3, D4, D6, D9 = date(2025, 3, 1), date(2025, 3, 3), date(2025, 3, 4), date(2025, 3, 6), date(2025, 3, 9)


def _frame(asset_id: int, value: str | None, *, broker_id: int = A, start: date = D1, end: date = D9, source: ValuationSource | None = None) -> PositionFrame:
    """A position worth ``value`` from ``start`` to ``end``; held without a value when it is None."""
    amount = Decimal(value) if value is not None else None
    if source is None:
        source = ValuationSource.MISSING if amount is None else ValuationSource.MARKET_PRICE
    return PositionFrame(broker_id=broker_id, asset_id=asset_id, start=start, end=end, quantity=Decimal("1"), market_value=amount, cost_basis=ZERO, cost_complete=amount is not None, valuation_source=source, unrealized_pnl=amount)


def _segment(start: date, end: date, frames: tuple[PositionFrame, ...], cash: str, transit: str) -> StateSegment:
    """The state the engine composes from the frames covering ``start``: NAV = values + cash + value in transit."""
    by_asset: dict[int, Decimal] = {}
    for frame in frames:
        if frame.start <= start <= frame.end and frame.market_value is not None:
            by_asset[frame.asset_id] = by_asset.get(frame.asset_id, ZERO) + frame.market_value
    market, cash_value, in_transit = sum(by_asset.values(), ZERO), Decimal(cash), Decimal(transit)
    state = DailyPortfolioState(
        date=start,
        cash_value=cash_value,
        market_value=market,
        broker_nav_value=market + cash_value,
        in_transit_cash_value=in_transit,
        in_transit_asset_market_value=ZERO,
        in_transit_market_value=in_transit,
        nav_value=market + cash_value + in_transit,
        open_cost_basis=ZERO,
        in_transit_asset_cost_basis=ZERO,
        in_transit_book_value=in_transit,
        book_value=cash_value + in_transit,
        unrealized_gain_loss=market,
        external_cash_flow=ZERO,
        cumulative_external_cash_flow=ZERO,
        book_asset_like=ZERO,
        cash_from_contributed_capital=ZERO,
        cash_from_generated_returns=ZERO,
        total_pnl=ZERO,
        by_asset=by_asset,
    )
    return StateSegment(start=start, end=end, state=state)


def _result(*frames: PositionFrame, cash: str = "0", transit: str = "0") -> PortfolioCalculationResult:
    """A run of the nine days D1..D9, a new computed day wherever a frame starts or has just ended."""
    starts = sorted({D1, *(frame.start for frame in frames), *(frame.end + timedelta(days=1) for frame in frames if frame.end < D9)})
    ends = [*(start - timedelta(days=1) for start in starts[1:]), D9]
    return PortfolioCalculationResult(daily_states=DailyStates(_segment(start, end, frames, cash, transit) for start, end in zip(starts, ends, strict=True)), position_frames=frames, date_from=D1, date_to=D9)


def test_an_asset_at_two_brokers_is_one_weight() -> None:
    [item] = weights_on_dates(_result(_frame(X, "300", broker_id=A), _frame(X, "200", broker_id=B), cash="500"), [D4])
    assert item.weights == {X: Decimal("0.5")}
    assert item.cash_share == Decimal("0.5")


def test_a_short_weighs_below_zero_and_never_nothing() -> None:
    """300 owned, 100 sold short, 800 of cash: 30 %, −10 % and 80 % of 1 000. Nothing would mean «not held that day»."""
    [whole] = weights_on_dates(_result(_frame(X, "300"), _frame(M, "-100"), cash="800"), [D4])
    [pair] = weights_on_dates(_result(_frame(X, "300"), _frame(M, "-100"), cash="800"), [D4], slice_asset_ids=[X, M])

    assert whole.weights == {X: Decimal("0.3"), M: Decimal("-0.1")}
    assert whole.cash_share == Decimal("0.8")
    assert pair.weights == {X: Decimal("1.5"), M: Decimal("-0.5")}
    assert whole.held_asset_ids == pair.held_asset_ids == {X, M}
    assert whole.unvalued_asset_ids == set()


def test_the_weights_are_exact() -> None:
    [item] = weights_on_dates(_result(_frame(X, "100"), cash="200"), [D4])
    assert item.weights[X] == Decimal("1") / Decimal("3")
    assert item.cash_share == Decimal("2") / Decimal("3")


def test_the_cash_share_counts_the_value_in_transit() -> None:
    [item] = weights_on_dates(_result(_frame(X, "700"), cash="200", transit="100"), [D4])
    assert item.cash_share == Decimal("0.3")


def test_an_asset_held_without_a_value_has_no_weight_and_is_named() -> None:
    """No weight either way: the sets tell «held without a value» (day 3) from «not held» (day 4)."""
    held, gone = weights_on_dates(_result(_frame(X, "600"), _frame(M, None, end=D3), cash="400"), [D3, D4])
    assert held.weights == {X: Decimal("0.6"), M: None}
    assert held.held_asset_ids == {X, M}
    assert held.unvalued_asset_ids == {M}
    assert gone.weights == {X: Decimal("0.6"), M: None}
    assert gone.held_asset_ids == {X}
    assert gone.unvalued_asset_ids == set()


def test_an_asset_valued_at_one_broker_only_weighs_that_part_and_is_named() -> None:
    """As the NAV and the risk scope count it: the part without a value adds nothing."""
    [item] = weights_on_dates(_result(_frame(X, "300", broker_id=A), _frame(X, None, broker_id=B), cash="700"), [D4])
    assert item.weights == {X: Decimal("0.3")}
    assert item.held_asset_ids == item.unvalued_asset_ids == {X}


def test_an_asset_counted_at_its_cost_has_a_value() -> None:
    [item] = weights_on_dates(_result(_frame(X, "250", source=ValuationSource.ESTIMATED_AT_COST), cash="750"), [D4])
    assert item.weights == {X: Decimal("0.25")}
    assert item.unvalued_asset_ids == set()


@pytest.mark.parametrize("cash", ["-500", "-600"], ids=["zero", "negative"])
def test_a_nav_at_or_below_zero_has_no_shares_but_says_what_is_held(cash: str) -> None:
    [item] = weights_on_dates(_result(_frame(X, "500"), _frame(M, None), _frame(Y, "40", end=D3), cash=cash), [D4])
    assert item.weights == {X: None, M: None, Y: None}
    assert item.cash_share is None
    assert item.held_asset_ids == {X, M}
    assert item.unvalued_asset_ids == {M}


def test_a_negative_cash_is_a_negative_share() -> None:
    [item] = weights_on_dates(_result(_frame(X, "1200"), cash="-200"), [D4])
    assert item.weights == {X: Decimal("1.2")}
    assert item.cash_share == Decimal(-200) / Decimal(1000)


def test_a_slice_is_weighed_on_its_own_value_and_has_no_cash() -> None:
    """Y and its value stay out, the cash too; 999 is asked but was never held."""
    result = _result(_frame(X, "300", broker_id=A), _frame(X, "150", broker_id=B), _frame(M, "150"), _frame(Y, None), cash="600")
    [item] = weights_on_dates(result, [D4], slice_asset_ids=[X, M, 999])
    assert item.weights == {X: Decimal("0.75"), M: Decimal("0.25"), 999: None}
    assert item.cash_share == ZERO
    assert item.held_asset_ids == {X, M}
    assert item.unvalued_asset_ids == set()


def test_a_slice_without_a_value_has_no_shares_even_in_a_portfolio_worth_something() -> None:
    [item] = weights_on_dates(_result(_frame(X, "300"), _frame(M, None), cash="600"), [D4], slice_asset_ids=[M])
    assert item.weights == {M: None}
    assert item.cash_share is None
    assert item.held_asset_ids == item.unvalued_asset_ids == {M}


def test_a_date_outside_the_run_holds_nothing() -> None:
    days = [D1 - timedelta(days=1), D9 + timedelta(days=1)]
    items = weights_on_dates(_result(_frame(X, "300"), cash="700"), days)
    assert [item.date for item in items] == days
    for item in items:
        assert item.weights == {X: None}
        assert item.cash_share is None
        assert item.held_asset_ids == item.unvalued_asset_ids == set()


def test_the_answers_follow_the_asked_order() -> None:
    """Unsorted and repeated dates, on computed days (D1, D4) and on the days that carry them (D3, D6)."""
    days = [D6, D1, D4, D3, D1]
    items = weights_on_dates(_result(_frame(X, "250", end=D3), _frame(X, "1000", start=D4), cash="1000"), days)
    assert [item.date for item in items] == days
    assert [item.weights[X] for item in items] == [Decimal(share) for share in ("0.5", "0.2", "0.5", "0.2", "0.2")]


def test_a_run_without_position_frames_is_refused() -> None:
    result = _result(_frame(X, "300"), cash="700")
    result.position_frames = None
    with pytest.raises(ValueError, match="include_positions"):
        weights_on_dates(result, [D4])


@pytest.mark.parametrize("slice_asset_ids,weights", [(None, {}), ([X, M], {X: None, M: None})], ids=["whole", "slice"])
def test_an_empty_run_answers_with_nothing_held(slice_asset_ids: list[int] | None, weights: dict[int, None]) -> None:
    [item] = weights_on_dates(PortfolioCalculationResult(daily_states=DailyStates()), [D4], slice_asset_ids=slice_asset_ids)
    assert item.date == D4
    assert item.weights == weights
    assert item.cash_share is None
    assert item.held_asset_ids == item.unvalued_asset_ids == set()
