"""TJ-P0b: the portfolio's return on a day on which new money comes in, and the days the risk page reads it on.

Three rules, through the real services (``PortfolioService.get_report``, ``RiskService.execute``):

1. on a day with a net inflow F the return is split at the purchase: r = (V1 - F - G) / V0 * V1 / (V1 - G) - 1, with V0
   yesterday's value, V1 today's, and G what the day's purchases made from the price paid to the close, less the FEE and
   TAX rows of that day linked to them (``parent_transaction_id``) or to nothing. A linked cost follows its operation: one
   of a sale counts for the units bought that same day, one of a dividend never. Without a net inflow, or with G = 0,
   (V1 - F - V0) / V0 stays. A day that starts from nothing and the costs without a link have their own file,
   ``test_portfolio_twrr_zero_start_and_free_costs.py``;
2. the risk page reads the series on the days on which an asset held THAT day (at its start, at its end, or in transit
   between two brokers of the scope) had a quote, not on the quote days of what is held at the end of the period. An asset
   holds the days without a quote back from the first quote of its whole history (from the first rate, when it needs one)
   until its last one, up to the end of the period, is stale
   (``STALE_PRICE_THRESHOLD_DAYS``), however far apart its quotes are: it may have moved, and a 0 there would be false.
   Outside that stretch it stands still like cash. On a day with cash and such assets alone, any asset held at some time in
   the period stands in for the market's calendar;
3. a cumulative TWRR at or below -100 % makes only the analytics that read it unavailable (``undefined_metric``).

Invented numbers. Day 0 is a Monday and the first day of every book, so the TWRR read at the end of day 1 is the return of
day 1. Each book asserts its values of day 0 and day 1 first: a red is about the return, never about the setup.

Isolation: PURE with respect to the lane. Every test has its own SQLite file under ``tmp_path`` (NullPool, disposed), no
server, no network. The process-wide caches are keyed by row ids, which every private file starts from 1: emptied around
each test. The market holidays are stubbed empty (their build starts a process): a weekend quote that repeats the close
before it is still no quote, so where days are counted the closes change every day.

Runs in ``./dev.py test services portfolio-twrr-new-money``.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as engine_module
import backend.app.services.risk.service as risk_service_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetEvent, AssetEventType, AssetType, Broker, BrokerUserAccess, FxRate, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import DateRangeModel, OpenDateRangeModel
from backend.app.schemas.portfolio.history import PortfolioHistoryPoint
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.scope import RiskAnalyticRequest, RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus
from backend.app.services.financial_math.portfolio.daily_state import DailyStateBuilder
from backend.app.services.financial_math.portfolio.derived_views import DerivedViewsBuilder
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.platform.data_quality_thresholds import STALE_PRICE_THRESHOLD_DAYS
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.base import RiskExecutionContext
from backend.app.services.risk.service import RiskService

D = Decimal
T = TransactionType
START = date(2025, 1, 6)
SIX_PLACES = D("0.000001")


def _day(offset: int) -> date:
    return START + timedelta(days=offset)


@pytest.fixture(autouse=True)
def _empty_caches() -> Iterator[None]:
    caches = (engine_module._portfolio_blob_cache, report_module._portfolio_l2_cache, wac_module._wac_cache)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


@pytest.fixture(autouse=True)
def _no_holiday_build(monkeypatch) -> None:
    async def no_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", no_holidays)


# =============================================================================
# THE BOOKS
# =============================================================================


@dataclass(frozen=True)
class _Row:
    """One transaction, stored in the order of the book. ``name`` is what ``charge_of`` (the parent of a FEE or a TAX) and
    ``pair`` (the other leg of a transfer or a conversion, given on one leg) refer to; ``split``: linked to its SPLIT."""

    kind: TransactionType
    day: int
    quantity: str = "0"
    amount: str = "0"
    asset: str | None = None
    broker: str = "main"
    currency: str = "EUR"
    name: str | None = None
    charge_of: str | None = None
    pair: str | None = None
    split: bool = False
    unit_cost: str | None = None
    unit_cost_currency: str = "EUR"


@dataclass(frozen=True)
class _Book:
    rows: Sequence[_Row]
    closes: Mapping[str, Mapping[int, object]] = field(default_factory=dict)
    currencies: Mapping[str, str] = field(default_factory=dict)  # per asset, EUR by default
    usd_per_eur: str | None = None
    split_ratio: Mapping[str, tuple[int, str]] = field(default_factory=dict)
    share: str = "1"


@dataclass(frozen=True)
class _Stored:
    db: AsyncSession
    user_id: int
    brokers: dict[str, int]
    assets: dict[str, int]
    rows: dict[str, Transaction]

    async def report(self, last_day: int, broker: str | None = None) -> PortfolioReportResponse:
        query = PortfolioReportQuery(broker_ids=[self.brokers[broker]] if broker else None, date_range=OpenDateRangeModel(start=START, end=_day(last_day)), target_currency="EUR", include_summary=True, include_history=True)
        return await PortfolioService(self.db).get_report(self.user_id, query)

    async def risk(self, last_day: int, *codes: str, benchmark: str | None = None, **scope) -> dict[str, RiskAnalyticResult]:
        """The historical analytics of the whole portfolio by code; ``benchmark`` is what ``comparison`` is read against."""
        analytics = [RiskAnalyticRequest(instance_id=code, analytic_code=code, parameters={"comparison_asset_id": self.assets[benchmark]} if code == "comparison" else {}) for code in codes]
        request = RiskQueryRequest(scope={"kind": "portfolio", **scope}, date_range=DateRangeModel(start=START, end=_day(last_day)), target_currency="EUR", mode="historical", analytics=analytics)
        return {item.analytic_code: item for item in (await RiskService(self.db).execute(user_id=self.user_id, request=request)).items}


@asynccontextmanager
async def _stored(tmp_path: Path, book: _Book) -> AsyncIterator[_Stored]:
    """The book on a private SQLite file: one user, owner of every broker at the book's share."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'book.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as db:
            tag = uuid4().hex[:12]
            user = User(username=tag, email=f"{tag}@test.com", hashed_password="x", is_active=True)
            brokers = {name: Broker(name=f"{name} {tag}") for name in dict.fromkeys(row.broker for row in book.rows)}
            names = dict.fromkeys([*book.closes, *(row.asset for row in book.rows if row.asset)])
            assets = {name: Asset(display_name=f"{name} {tag}", currency=book.currencies.get(name, "EUR"), asset_type=AssetType.STOCK) for name in names}
            db.add_all([user, *brokers.values(), *assets.values()])
            await db.flush()
            db.add_all(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=D(book.share)) for broker in brokers.values())
            db.add_all(PriceHistory(asset_id=assets[name].id, date=_day(day), close=D(str(close)), currency=assets[name].currency, source_plugin_key="test") for name, series in book.closes.items() for day, close in series.items())
            if book.usd_per_eur:
                db.add_all(FxRate(date=_day(day), base="EUR", quote="USD", rate=D(book.usd_per_eur), source="TEST") for day in range(2))
            events = {name: AssetEvent(asset_id=assets[name].id, date=_day(day), type=AssetEventType.SPLIT, value=D(ratio), currency=assets[name].currency) for name, (day, ratio) in book.split_ratio.items()}
            db.add_all(events.values())
            await db.flush()
            stored: dict[str, Transaction] = {}
            for index, row in enumerate(book.rows):
                transaction = Transaction(
                    broker_id=brokers[row.broker].id,
                    asset_id=assets[row.asset].id if row.asset else None,
                    type=row.kind,
                    date=_day(row.day),
                    quantity=D(row.quantity),
                    amount=D(row.amount),
                    currency=row.currency,
                    asset_event_id=events[row.asset].id if row.split else None,
                    cost_basis_override=D(row.unit_cost) if row.unit_cost else None,
                    cost_basis_currency=row.unit_cost_currency if row.unit_cost else None,
                )
                db.add(transaction)
                await db.flush()  # one by one: the ids follow the order of the book
                stored[row.name or f"row {index}"] = transaction
            for index, row in enumerate(book.rows):
                transaction = stored[row.name or f"row {index}"]
                if row.charge_of:
                    transaction.parent_transaction_id = stored[row.charge_of].id
                if row.pair:
                    transaction.related_transaction_id, stored[row.pair].related_transaction_id = stored[row.pair].id, transaction.id
            await db.commit()
            yield _Stored(db, user.id, {name: broker.id for name, broker in brokers.items()}, {name: asset.id for name, asset in assets.items()}, stored)
    finally:
        await engine.dispose()


def _deposit(day: int, amount: str, **extra) -> _Row:
    return _Row(T.DEPOSIT, day, amount=amount, **extra)


def _buy(day: int, asset: str, quantity: str, paid: str, name: str = "purchase", **extra) -> _Row:
    return _Row(T.BUY, day, quantity, f"-{paid}", asset, name=name, **extra)


def _step_on(report: PortfolioReportResponse, day: int) -> PortfolioHistoryPoint:
    (step,) = [step for step in report.history if step.date <= _day(day) <= step.through]
    return step


async def _day_one(stored: _Stored, v0: str, v1: str, broker: str | None = None) -> Decimal:
    """The return of day 1: the summary's TWRR, which is the last point of the history. Precondition: the two values."""
    report = await stored.report(1, broker)
    assert [_step_on(report, day).nav_value.amount for day in (0, 1)] == [D(v0), D(v1)], "precondition: the values of day 0 and day 1"
    assert report.summary.twrr_percent == _step_on(report, 1).twrr, "the card is the last point of the line"
    return report.summary.twrr_percent


def _split_day(v0: str, v1: str, inflow: str, gain: str) -> Decimal:
    return ((D(v1) - D(inflow) - D(gain)) / D(v0) * D(v1) / (D(v1) - D(gain)) - 1).quantize(SIX_PLACES)


# =============================================================================
# 1. THE RETURN OF A DAY WITH NEW MONEY
# =============================================================================

A_FALLS = {"A": {0: 100, 1: 98}}
A_RISES = {"A": {0: 100, 1: 102}}
#: 50 EUR on the account; the day after another 5 000 come in.
SMALL_THEN_LARGE = (_deposit(0, "50"), _deposit(1, "5000"))
#: 1 000 EUR in A, which makes +2 % the day after.
INVESTED = (_deposit(0, "1000"), _buy(0, "A", "10", "1000", name="first purchase"))

ALL_INVESTED = _Book([*SMALL_THEN_LARGE, _buy(1, "A", "50", "5000")], A_FALLS)
LINKED_FEE = _Book([*SMALL_THEN_LARGE, _buy(1, "A", "49", "4900"), _Row(T.FEE, 1, amount="-5", name="fee", charge_of="purchase")], A_FALLS)
LINKED_FEE_AND_TAX = _Book([*LINKED_FEE.rows, _Row(T.TAX, 1, amount="-10", charge_of="purchase")], A_FALLS)
FREE_FEE = _Book([*SMALL_THEN_LARGE, _buy(1, "A", "49", "4900"), _Row(T.FEE, 1, amount="-5")], A_FALLS)
SOLD_THE_SAME_DAY = _Book([*SMALL_THEN_LARGE, _buy(1, "A", "50", "5000"), _Row(T.SELL, 1, "-50", "4900", "A", name="sale")], {"A": {0: 100, 1: 120}})
SALE_WITH_A_FEE = _Book([*SOLD_THE_SAME_DAY.rows, _Row(T.FEE, 1, amount="-5", charge_of="sale")], SOLD_THE_SAME_DAY.closes)
PART_OF_THE_SALE_BOUGHT_THAT_DAY = _Book(
    [
        _deposit(0, "1050"),
        _buy(0, "A", "10", "1000", name="first purchase"),
        _deposit(1, "5000"),
        _buy(1, "A", "40", "4000"),
        _Row(T.SELL, 1, "-50", "4900", "A", name="sale"),
        _Row(T.FEE, 1, amount="-5", charge_of="sale"),
    ],
    {"A": {0: 100, 1: 120}},
)
DIVIDEND_WITH_A_TAX = _Book(
    [
        *INVESTED,
        _deposit(1, "5000"),
        _Row(T.DIVIDEND, 1, amount="20", asset="A", name="dividend"),
        _Row(T.TAX, 1, amount="-5", charge_of="dividend"),
        _buy(1, "B", "10", "5000"),
    ],
    {**A_RISES, "B": {0: 500, 1: 490}},
)
IN_DOLLARS = _Book(
    [
        *SMALL_THEN_LARGE,
        _Row(T.FX_CONVERSION, 1, amount="-5000", name="euros out"),
        _Row(T.FX_CONVERSION, 1, amount="10000", currency="USD", pair="euros out"),
        _buy(1, "A", "100", "10000", currency="USD"),
    ],
    A_FALLS,
    currencies={"A": "USD"},
    usd_per_eur="2",
)
SPLIT_THE_SAME_DAY = _Book([*ALL_INVESTED.rows, _Row(T.ADJUSTMENT, 1, "50", asset="A", split=True)], {"A": {0: 100, 1: 49}}, split_ratio={"A": (1, "2")})
YESTERDAYS_PRICE = _Book([*INVESTED, _deposit(1, "500"), _buy(1, "A", "5", "500")], A_RISES)
OLD_CASH_INVESTED = _Book([_deposit(0, "1000"), _deposit(1, "10000"), _buy(1, "A", "10", "1000")], A_RISES)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "v0", "v1", "inflow", "gain", "twrr"),
    [
        pytest.param(ALL_INVESTED, "50", "4950", "5000", "-100", "-0.019802", id="1-small-then-large"),
        # 5 bought at yesterday's 100, now 102. Not the +2 % of every unit: a known limit of the rule
        pytest.param(YESTERDAYS_PRICE, "1000", "1530", "500", "10", "0.026711", id="4-bought-at-yesterdays-price"),
        pytest.param(LINKED_FEE, "50", "4947", "5000", "-103", "-0.020396", id="5-linked-fee"),
        pytest.param(LINKED_FEE_AND_TAX, "50", "4937", "5000", "-113", "-0.022376", id="5b-linked-fee-and-tax"),
        # A fee without a parent counts as a linked one, never divided by yesterday's 50 alone
        pytest.param(FREE_FEE, "50", "4947", "5000", "-103", "-0.020396", id="5c-fee-not-linked"),
        # The 50 units never saw the close at 120: they count at the 4 900 they were sold for
        pytest.param(SOLD_THE_SAME_DAY, "50", "4950", "5000", "-100", "-0.019802", id="6-sold-the-same-day"),
        # Every unit sold was bought that day: the whole fee of the sale is theirs
        pytest.param(SALE_WITH_A_FEE, "50", "4945", "5000", "-105", "-0.020792", id="6b-fee-linked-to-the-sale"),
        # 40 of the 50 units sold were bought that day: 40 * 98 - 4 000, and 4 of the fee of 5
        pytest.param(PART_OF_THE_SALE_BOUGHT_THAT_DAY, "1050", "5945", "5000", "-84", "-0.033654", id="6c-fee-of-the-sale-prorated"),
        pytest.param(OLD_CASH_INVESTED, "1000", "11020", "10000", "20", "0.001818", id="7-old-cash-invested"),
        pytest.param(IN_DOLLARS, "50", "4950", "5000", "-100", "-0.019802", id="8-converted-to-dollars"),
        # 50 bought at 100 are 100 units at 49 after the 2:1 split
        pytest.param(SPLIT_THE_SAME_DAY, "50", "4950", "5000", "-100", "-0.019802", id="11-split-the-same-day"),
        # A held from before pays 20 less a tax of 5: income of the old holding. G is B's alone, 10 * 490 - 5 000
        pytest.param(DIVIDEND_WITH_A_TAX, "1000", "5935", "5000", "-100", "0.017850", id="14-tax-linked-to-a-dividend"),
    ],
)
async def test_the_day_is_split_at_the_purchase(tmp_path, book, v0, v1, inflow, gain, twrr):
    async with _stored(tmp_path, book) as stored:
        assert await _day_one(stored, v0, v1) == D(twrr) == _split_day(v0, v1, inflow, gain)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "v0", "v1", "twrr"),
    [
        pytest.param(_Book([*INVESTED, _deposit(1, "10000")], A_RISES), "1000", "11020", "0.02", id="2-idle-deposit"),
        pytest.param(_Book([*INVESTED, _deposit(1, "500"), _buy(1, "B", "10", "500")], {**A_RISES, "B": {0: 50, 1: 50}}), "1000", "1520", "0.02", id="3-bought-at-the-close"),
        # 500 out, 4 bought at 100 and now 98: (492 + 500 - 1 000) / 1 000
        pytest.param(_Book([_deposit(0, "1000"), _Row(T.WITHDRAWAL, 1, amount="-500"), _buy(1, "A", "4", "400")], A_FALLS), "1000", "492", "-0.008", id="12-net-withdrawal"),
        pytest.param(_Book([_deposit(0, "1000"), _deposit(1, "500"), _Row(T.WITHDRAWAL, 1, amount="-500"), _buy(1, "A", "4", "400")], A_FALLS), "1000", "992", "-0.008", id="12-flows-that-cancel-out"),
    ],
)
async def test_the_days_that_keep_todays_rule(tmp_path, book, v0, v1, twrr):
    async with _stored(tmp_path, book) as stored:
        assert await _day_one(stored, v0, v1) == D(twrr)


@pytest.mark.asyncio
async def test_a_transfer_from_another_broker_is_not_a_purchase(tmp_path):
    """Case 10, the receiving broker alone: 1 000 in cash, and 10 A arrive on the day they fall from 100 to 98. They enter
    at their value of the day, 980. Read as a purchase at their cost of 100 they would move the return to +0.98 %."""
    rows = [
        _deposit(0, "1000"),
        _deposit(0, "1000", broker="other"),
        _buy(0, "A", "10", "1000", broker="other"),
        _Row(T.TRANSFER, 1, "-10", asset="A", broker="other", name="leaves"),
        _Row(T.TRANSFER, 1, "10", asset="A", pair="leaves", unit_cost="100"),
    ]
    async with _stored(tmp_path, _Book(rows, A_FALLS)) as stored:
        assert await _day_one(stored, "1000", "1980", broker="main") == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("held", [_Row(T.ADJUSTMENT, 0, "10", asset="A", unit_cost="80"), _buy(0, "A", "10", "800", name="first purchase")], ids=["in-kind-at-a-cost", "bought"])
async def test_an_asset_without_quotes_gives_no_purchase_gain(tmp_path, held):
    """Case 13: 10 held at 80 and 10 bought at 120 next to the deposit that pays them; A has no quote at all. The purchase
    is itself the price of the day (a trade), so what was bought is worth what it cost and the 10 held before go from 80
    to 120: +400 on 800, today's number. Against the average cost, 100, the purchase would have lost 200."""
    funding = [_deposit(0, "800")] if held.kind == T.BUY else []
    async with _stored(tmp_path, _Book([*funding, held, _deposit(1, "1200"), _buy(1, "A", "10", "1200")])) as stored:
        assert await _day_one(stored, "800", "2400") == D("0.5")
        (holding,) = (await stored.report(1)).summary.holdings
        assert holding.valuation_source == "LAST_TRADE_PRICE"


@pytest.mark.asyncio
async def test_a_part_owner_has_the_return_of_the_whole(tmp_path):
    """Case 5 owned at one half: every amount halves, the linked fee too, and the return is the one of the whole."""
    async with _stored(tmp_path, replace(LINKED_FEE, share="0.5")) as stored:
        assert await _day_one(stored, "25", "2473.5") == D("-0.020396")


@pytest.mark.asyncio
async def test_a_fee_stored_before_its_purchase_is_still_linked(tmp_path):
    """Case 5 with the fee's row first: the link decides, not the order of the day's rows."""
    *funding, purchase, fee = LINKED_FEE.rows
    async with _stored(tmp_path, replace(LINKED_FEE, rows=[*funding, fee, purchase])) as stored:
        assert stored.rows["fee"].id < stored.rows["purchase"].id, "precondition: the fee is stored first"
        assert await _day_one(stored, "50", "4947") == D("-0.020396")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "gain"),
    [
        pytest.param(ALL_INVESTED, "-100", id="purchase"),
        pytest.param(LINKED_FEE_AND_TAX, "-113", id="linked-fee-and-tax"),
        pytest.param(FREE_FEE, "-103", id="fee-not-linked"),
        pytest.param(SOLD_THE_SAME_DAY, "-100", id="sold-the-same-day"),
        pytest.param(PART_OF_THE_SALE_BOUGHT_THAT_DAY, "-84", id="fee-of-the-sale-prorated"),
        pytest.param(DIVIDEND_WITH_A_TAX, "-100", id="tax-linked-to-a-dividend"),
        pytest.param(SPLIT_THE_SAME_DAY, "-100", id="split-the-same-day"),
        pytest.param(IN_DOLLARS, "-100", id="in-dollars"),
        pytest.param(replace(LINKED_FEE, share="0.5"), "-51.5", id="half-owned"),
        pytest.param(_Book([*INVESTED, _deposit(1, "10000")], A_RISES), "0", id="no-purchase-that-day"),
    ],
)
async def test_the_engine_carries_the_purchase_gain(tmp_path, book, gain):
    """``DailyPortfolioState.purchase_gain`` on the day, then on the snapshots the returns read: like a flow, the gain
    counts on the first snapshot dated on or after its day, here day 2 when day 1 is not asked for."""
    async with _stored(tmp_path, book) as stored:
        run = await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, date_to=_day(2), target_currency="EUR")
        assert run.daily_states.state_on(_day(1)).purchase_gain == D(gain)
        views = DerivedViewsBuilder(run.daily_states, "EUR")
        for asked in (1, 2):
            snapshots, _flows = views.build_performance_inputs(START, days=[_day(asked)])
            assert [(snapshot.date, snapshot.purchase_gain) for snapshot in snapshots if snapshot.date > START] == [(_day(asked), D(gain))]


# =============================================================================
# 2. THE RISK PAGE READS THE SAME SERIES, ON THE DAYS OF WHAT WAS HELD
# =============================================================================


@pytest.fixture
def contexts(monkeypatch) -> list[RiskExecutionContext]:
    """The execution contexts the risk service builds: they hold the series and its observation days."""
    seen: list[RiskExecutionContext] = []
    build = risk_service_module.build_execution_context

    def spy(**arguments) -> RiskExecutionContext:
        seen.append(build(**arguments))
        return seen[-1]

    monkeypatch.setattr(risk_service_module, "build_execution_context", spy)
    return seen


@pytest.mark.asyncio
async def test_a_purchase_paid_by_a_large_deposit_loses_what_the_asset_lost(tmp_path):
    """50 EUR, then 5 000 more on day 5, invested at 100; A closes at 98 and stays there: a fall of 1.98 %."""
    rows = [_deposit(0, "50"), _deposit(5, "5000"), _buy(5, "A", "50", "5000")]
    async with _stored(tmp_path, _Book(rows, {"A": {day: 100 if day < 5 else 98 for day in range(41)}})) as stored:
        drawdown = (await stored.risk(40, "drawdown_summary"))["drawdown_summary"]
        assert drawdown.output is not None, drawdown.error
        assert drawdown.output.maximum_drawdown == pytest.approx(4950 / 5050 - 1, abs=1e-6)


@pytest.mark.asyncio
async def test_the_card_the_line_and_the_risk_read_one_series(tmp_path, contexts):
    """Case 1, then A climbs by 1 a day from 98: the portfolio ends at 50 + 50 * 107 = 5 400. The card and the line round
    to six decimals, the risk page does not."""
    async with _stored(tmp_path, _Book(ALL_INVESTED.rows, {"A": {0: 100, **{day: 97 + day for day in range(1, 11)}}})) as stored:
        report = await stored.report(10)
        # -1.98 % on day 1, then 4 950 -> 5 400 with no flow: 4 950 / 5 050 * 5 400 / 4 950 - 1
        expected = D("5400") / D("5050") - 1
        assert report.summary.twrr_percent == _step_on(report, 10).twrr == expected.quantize(SIX_PLACES)
        await stored.risk(10, "drawdown_summary")
        assert math.prod(1 + value for value in contexts[-1].primary_returns) - 1 == pytest.approx(float(expected), abs=1e-9)


@pytest.mark.asyncio
async def test_a_fall_lived_with_an_asset_sold_since_is_in_the_drawdown(tmp_path):
    """OLD goes 100, 50, 100 and is sold on day 20; NEW, quoted only from day 21, is what is held at the end."""
    rows = [_deposit(0, "1000"), _buy(0, "OLD", "10", "1000", name="old"), _Row(T.SELL, 20, "-10", "1000", "OLD"), _buy(21, "NEW", "10", "1000")]
    old = {day: 100 - 5 * day if day <= 10 else 5 * day for day in range(21)}
    async with _stored(tmp_path, _Book(rows, {"OLD": old, "NEW": {day: 100 + day % 2 for day in range(21, 61)}})) as stored:
        drawdown = (await stored.risk(60, "drawdown_summary"))["drawdown_summary"]
        assert drawdown.output.maximum_drawdown == pytest.approx(-0.5)


def _climbing(first: int, last: int, start: int = 100) -> dict[int, int]:
    """A close every day, never the one before it."""
    return {day: start + day for day in range(first, last + 1)}


async def _assert_observations(stored: _Stored, contexts: list[RiskExecutionContext], last_day: int, days: Sequence[int], *, baseline: int = 0) -> None:
    drawdown = (await stored.risk(last_day, "drawdown_summary"))["drawdown_summary"]
    # Where the first return starts from, never an observation itself: day 0, the first of the history, or the day before
    # it when an asset bought on day 0 has a quote that day.
    assert contexts[-1].primary_baseline_date == _day(baseline)
    assert list(contexts[-1].primary_return_dates) == [_day(day) for day in days]
    assert drawdown.metadata.n_observations == len(days)


def _longest_gap(context: RiskExecutionContext) -> int:
    """The calendar days of the longest return, the baseline's included."""
    seen = [context.primary_baseline_date, *context.primary_return_dates]
    return max((after - before).days for before, after in zip(seen, seen[1:], strict=False))


@pytest.mark.asyncio
async def test_the_cash_days_before_the_first_purchase_are_observations(tmp_path, contexts):
    """A is quoted on days 0 to 20 and bought on day 10. Before that there is only cash, and A, held later in the period,
    gives the days: 1 to 9, then 10 to 20 as held. Day 0 is the baseline: 20 returns."""
    rows = [_deposit(0, "2000"), _buy(10, "A", "10", "1100")]
    async with _stored(tmp_path, _Book(rows, {"A": _climbing(0, 20)})) as stored:
        await _assert_observations(stored, contexts, 20, range(1, 21))


@pytest.mark.asyncio
async def test_the_cash_days_after_the_last_sale_are_read_on_the_quotes_of_what_was_held(tmp_path, contexts):
    """A is sold on day 5 and nothing is held any more. Its quotes go on, on weekdays only: days 7 to 11 and 14 to 18 are
    observations, the two weekends in between and day 20 are not. A is bought on day 0 and quoted: day 0 is one too."""
    quoted = [*range(6), *range(7, 12), *range(14, 19)]
    rows = [_deposit(0, "1000"), _buy(0, "A", "10", "1000"), _Row(T.SELL, 5, "-10", "1050", "A")]
    async with _stored(tmp_path, _Book(rows, {"A": {day: 100 + day for day in quoted}})) as stored:
        await _assert_observations(stored, contexts, 20, quoted, baseline=-1)


@pytest.mark.asyncio
@pytest.mark.parametrize("beside", [(), (_buy(0, "LOAN", "4", "400", name="loan"),)], ids=["alone", "beside-an-asset-never-quoted"])
async def test_a_day_with_only_an_unquoted_asset_is_not_an_observation(tmp_path, contexts, beside):
    """A is held from day 0 and has no quote on days 3 to 5; B has one, but is bought on day 8. Those are not cash days:
    A's last quote is still a good one, and what it did on those days is not known until day 6. Day 0, when A is bought, counts."""
    rows = [_deposit(0, "2000"), *beside, _buy(0, "A", "10", "1000", name="a"), _buy(8, "B", "10", "580", name="b")]
    closes = {"A": {day: 100 + day for day in range(11) if day not in (3, 4, 5)}, "B": _climbing(0, 10, 50)}
    async with _stored(tmp_path, _Book(rows, closes)) as stored:
        await _assert_observations(stored, contexts, 10, [0, 1, 2, *range(6, 11)], baseline=-1)


#: A is quoted on weekdays from the Friday before day 0 to day 60, a Friday, except one Wednesday; 100 + the day.
A_ON_WEEKDAYS = {day: 100 + day for day in range(-3, 61) if _day(day).weekday() < 5 and day != 16}
#: 1 000 lent on day 0 and 1 000 kept in cash; A is bought on day 30 at its close. LOAN has no quote.
A_LOAN_THEN_A = (_deposit(0, "2000"), _buy(0, "LOAN", "10", "1000", name="loan"), _buy(30, "A", "5", "650", name="a"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("more", "loan_quotes"),
    [
        pytest.param((), {}, id="held-to-the-end"),
        pytest.param((_Row(T.SELL, 45, "-10", "1000", "LOAN"),), {}, id="repaid-since"),
        pytest.param((), {-10: 100}, id="last-quoted-before-the-period"),
    ],
)
async def test_an_asset_with_no_fresh_quote_in_the_period_does_not_hold_the_days_back(tmp_path, contexts, more, loan_quotes):
    """On days 0 to 29 only the loan is held: it stands still at its cost, so those days are read as days in cash, on the
    quotes of A. Dropped, they would be one return of 30 days next to returns of one."""
    days = [day for day in A_ON_WEEKDAYS if day > 0]
    async with _stored(tmp_path, _Book([*A_LOAN_THEN_A, *more], {"A": A_ON_WEEKDAYS, "LOAN": loan_quotes})) as stored:
        await _assert_observations(stored, contexts, 60, days)
    own = list(A_ON_WEEKDAYS)
    assert _longest_gap(contexts[-1]) <= max(after - before for before, after in zip(own, own[1:], strict=False)) == 3


@pytest.mark.asyncio
async def test_a_quote_of_the_day_before_the_period_holds_the_first_days_back(tmp_path, contexts):
    """The same loan, quoted the day before the period: until that quote is stale, on day 7, it may have moved."""
    days = [day for day in A_ON_WEEKDAYS if day >= STALE_PRICE_THRESHOLD_DAYS]
    async with _stored(tmp_path, _Book(A_LOAN_THEN_A, {"A": A_ON_WEEKDAYS, "LOAN": {-1: 100}})) as stored:
        await _assert_observations(stored, contexts, 60, days)


@pytest.mark.asyncio
async def test_an_asset_quoted_once_a_month_since_before_the_period_holds_its_first_days_back(tmp_path, contexts):
    """MONTHLY, quoted on days -12, 18 and 48, is held alone until DAILY is bought on day 10. What it did on days 1 to 9 is not
    known until day 18: they are not days at 0, although its first quote of the period comes after them."""
    rows = [_deposit(0, "3000"), _buy(0, "MONTHLY", "10", "1000", name="monthly"), _buy(10, "DAILY", "10", "1100", name="daily")]
    async with _stored(tmp_path, _Book(rows, {"MONTHLY": {-12: 100, 18: 103, 48: 101}, "DAILY": _climbing(-20, 50)})) as stored:
        await _assert_observations(stored, contexts, 50, range(10, 51))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("first_rate", "days"),
    [
        # At its cost until the rate of day 10; after it, not known until day 30
        pytest.param(10, [*range(1, 10), *range(20, 41)], id="a-rate-after-the-first-quote"),
        pytest.param(None, range(1, 41), id="never-a-rate"),
    ],
)
async def test_an_asset_in_another_currency_holds_the_days_back_from_its_first_rate(tmp_path, contexts, first_rate, days):
    """U, in dollars and quoted on days 2 and 30, is held alone until A is bought on day 20."""
    rows = [_deposit(0, "4000"), _buy(0, "U", "10", "500", name="u"), _buy(20, "A", "10", "1200")]
    async with _stored(tmp_path, _Book(rows, {"U": {2: 100, 30: 104}, "A": _climbing(-3, 40)}, currencies={"U": "USD"})) as stored:
        if first_rate is not None:
            stored.db.add(FxRate(date=_day(first_rate), base="EUR", quote="USD", rate=D("2"), source="TEST"))
            await stored.db.commit()
        await _assert_observations(stored, contexts, 40, days)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("more", "quoted_on", "held_back", "observations", "longest_gap"),
    [
        pytest.param((), 10, range(11, 11 + STALE_PRICE_THRESHOLD_DAYS), 39, 8, id="before-a-is-bought"),
        pytest.param((), 50, (), 43, 3, id="while-a-is-held"),
        pytest.param((_Row(T.SELL, 45, "-10", "1000", "LOAN"),), 50, (), 43, 3, id="after-it-was-repaid"),
    ],
)
async def test_one_quote_does_not_hold_back_the_whole_period(tmp_path, contexts, more, quoted_on, held_back, observations, longest_gap):
    """The same loan with one quote in 60 days, a price typed by hand: it holds back the days after it until it is stale, and no
    other. It says nothing of the days before it, nor of the loan once repaid."""
    days = [day for day in A_ON_WEEKDAYS if day > 0 and day not in held_back]
    async with _stored(tmp_path, _Book([*A_LOAN_THEN_A, *more], {"A": A_ON_WEEKDAYS, "LOAN": {quoted_on: 100}})) as stored:
        await _assert_observations(stored, contexts, 60, days)
    assert (len(days), _longest_gap(contexts[-1])) == (observations, longest_gap)


@pytest.mark.asyncio
async def test_between_two_quotes_far_apart_the_days_are_held_back(tmp_path, contexts):
    """The same loan quoted on days 3 and 18. What it did in between is read on day 18, so a 0 on days 4 to 17 would be false,
    also after the quote of day 3 is stale. That of day 18 is stale from day 26, a Saturday: days 28 and 29 count, before A is
    bought."""
    held_back = {*range(4, 18), *range(19, 18 + STALE_PRICE_THRESHOLD_DAYS + 1)}
    days = [day for day in A_ON_WEEKDAYS if day > 0 and day not in held_back]
    assert {1, 2, 3, 18, 28, 29} <= set(days), "precondition: A is quoted on both sides of what is held back"
    async with _stored(tmp_path, _Book(A_LOAN_THEN_A, {"A": A_ON_WEEKDAYS, "LOAN": {3: 100, 18: 101}})) as stored:
        await _assert_observations(stored, contexts, 60, days)
    assert (len(days), _longest_gap(contexts[-1])) == (29, 15)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("quoted_on", "days"),
    [
        pytest.param((10,), [*range(1, 11), *range(10 + STALE_PRICE_THRESHOLD_DAYS + 1, 41)], id="one-quote"),
        # The second comes on the last day the first holds back
        pytest.param((10, 10 + STALE_PRICE_THRESHOLD_DAYS), [*range(1, 11), 10 + STALE_PRICE_THRESHOLD_DAYS, *range(10 + 2 * STALE_PRICE_THRESHOLD_DAYS + 1, 41)], id="two-quotes"),
    ],
)
async def test_a_quote_holds_back_until_the_day_it_is_stale(tmp_path, contexts, quoted_on, days):
    """The loan alone is held until C, quoted every day, is bought on day 30. On the day its last quote is exactly as old as the
    threshold it still holds back; the day after, the quote is stale and the day counts."""
    rows = [_deposit(0, "3000"), _buy(0, "LOAN", "10", "1000", name="loan"), _buy(30, "C", "10", "800", name="c")]
    async with _stored(tmp_path, _Book(rows, {"LOAN": {day: 100 + day for day in quoted_on}, "C": _climbing(-3, 40, 50)})) as stored:
        await _assert_observations(stored, contexts, 40, days)


@pytest.mark.asyncio
async def test_an_asset_quoted_once_a_month_and_held_alone_is_read_on_its_quotes(tmp_path, contexts):
    """Nothing else is held in the period, so nothing else says when the market was open: one observation per quote."""
    rows = [_deposit(0, "2000"), _buy(1, "MONTHLY", "10", "1000", name="monthly")]
    async with _stored(tmp_path, _Book(rows, {"MONTHLY": {10: 100, 40: 103, 70: 101}})) as stored:
        await _assert_observations(stored, contexts, 90, [10, 40, 70])


@pytest.mark.asyncio
async def test_an_asset_quoted_once_a_month_after_a_daily_one_was_sold(tmp_path, contexts):
    """DAILY, quoted every day to the end, is sold on day 10 for MONTHLY, quoted on days 12 and 42. Day 11, before its first
    quote, and the days after its last one is stale count, at a return of 0. Days 13 to 41 don't, although the quote of day 12
    is stale from day 20: what MONTHLY made in the meantime, 20 on 2 110, is read on day 42."""
    rows = [_deposit(0, "2000"), _buy(1, "DAILY", "10", "1010", name="daily"), _Row(T.SELL, 10, "-10", "1100", "DAILY"), _buy(10, "MONTHLY", "10", "1000", name="monthly")]
    standing_still = [11, *range(42 + STALE_PRICE_THRESHOLD_DAYS + 1, 61)]
    async with _stored(tmp_path, _Book(rows, {"DAILY": _climbing(0, 60), "MONTHLY": {12: 102, 42: 104}})) as stored:
        await _assert_observations(stored, contexts, 60, sorted([*range(1, 11), 12, 42, *standing_still]))
        returns = dict(zip(contexts[-1].primary_return_dates, contexts[-1].primary_returns, strict=True))
        assert {day for day in standing_still if returns[_day(day)]} == set()
        assert returns[_day(42)] == pytest.approx(20 / 2110, abs=1e-6)


@pytest.mark.asyncio
async def test_an_asset_quoted_once_a_month_keeps_the_beta_of_what_it_follows(tmp_path):
    """DAILY and, from day 21, SLOW are the benchmark itself, and 9 parts out of 10 of the money are in them. With SLOW quoted
    every 28 days or every weekday the beta and the correlation are the same. Read as days at 0 between two quotes, its days
    would stand beside the benchmark's moves, and both would fall to nothing."""
    moves = random.Random(1)
    index = {-3: 100.0}
    for day in range(-2, 641):
        if _day(day).weekday() < 5:
            index[day] = round(index[max(index)] * (1 + moves.gauss(0.0003, 0.01)), 4)
    paid, sold = round(90 * index[1], 2), round(90 * index[21], 2)
    rows = [_deposit(0, "10000"), _buy(1, "DAILY", "90", str(paid), name="daily"), _Row(T.SELL, 21, "-90", str(sold), "DAILY"), _buy(21, "SLOW", "90", str(sold), name="slow")]

    read = {}
    for name, slow in (("monthly", {day: index[day] for day in range(23, 641, 28)}), ("full", index)):
        (tmp_path / name).mkdir()
        async with _stored(tmp_path / name, _Book(rows, {"DAILY": index, "SLOW": slow, "BENCHMARK": index})) as stored:
            comparison = (await stored.risk(640, "comparison", benchmark="BENCHMARK"))["comparison"]
            assert comparison.output is not None, comparison.error
            read[name] = comparison.output
        for cache in (engine_module._portfolio_blob_cache, report_module._portfolio_l2_cache, wac_module._wac_cache):
            cache.clear()  # the second book's rows have the ids of the first's
    assert read["full"].beta == pytest.approx(0.9, abs=0.1) and read["full"].correlation == pytest.approx(1, abs=0.01), "precondition: the portfolio follows the benchmark"
    assert read["monthly"].beta == pytest.approx(read["full"].beta, abs=0.05)
    assert read["monthly"].correlation == pytest.approx(read["full"].correlation, abs=0.01)


@pytest.mark.asyncio
@pytest.mark.parametrize(("paid_on", "read_on"), [(15, 15), (12, 14)], ids=["on-a-quoted-day", "on-a-saturday"])
async def test_the_interest_of_an_asset_never_quoted_is_read_when_it_is_paid(tmp_path, contexts, paid_on, read_on):
    """The loan pays 50 on 2 000: +2.5 % that day, or on the first quoted day after it, and nothing on the day A is bought.
    A then goes from 130 to 160, and 2 050 become 2 200."""
    rows = [*A_LOAN_THEN_A, _Row(T.INTEREST, paid_on, amount="50", asset="LOAN")]
    async with _stored(tmp_path, _Book(rows, {"A": A_ON_WEEKDAYS})) as stored:
        await stored.risk(60, "drawdown_summary")
        returns = dict(zip(contexts[-1].primary_return_dates, contexts[-1].primary_returns, strict=True))
        assert (await stored.report(60)).summary.twrr_percent == D("0.1"), "the card reads the same series"
        assert math.prod(1 + value for value in returns.values()) - 1 == pytest.approx(0.1, abs=1e-9)
        assert {day: value for day, value in returns.items() if day <= _day(30) and value} == {_day(read_on): pytest.approx(0.025, abs=1e-9)}
        assert returns[_day(30)] == 0


@pytest.mark.asyncio
async def test_beside_a_quoted_asset_the_one_never_quoted_adds_no_day(tmp_path, contexts):
    """The loan is held from day 0 and A, quoted on weekdays, from day 1; C is quoted every day and bought on day 30. Until
    then only the quotes of A count: the weekends are not days in cash."""
    rows = [_deposit(0, "3000"), _buy(0, "LOAN", "10", "1000", name="loan"), _buy(1, "A", "5", "505", name="a"), _buy(30, "C", "10", "800", name="c")]
    async with _stored(tmp_path, _Book(rows, {"A": A_ON_WEEKDAYS, "C": _climbing(-3, 40, 50)})) as stored:
        await _assert_observations(stored, contexts, 40, [*(day for day in A_ON_WEEKDAYS if 0 < day < 30), *range(30, 41)])


#: OLD is held from day 2 and sold on day 10, quoted every day to the end. NEW is bought on day 10, first quoted on day 12.
WITH_A_SALE = _Book(
    [_deposit(0, "2000"), _buy(2, "OLD", "10", "1020", name="old"), _Row(T.SELL, 10, "-10", "1100", "OLD"), _buy(10, "NEW", "10", "600")],
    {"OLD": _climbing(0, 16), "NEW": _climbing(12, 16, 50)},
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("new_before", "day_after_counts"),
    [
        pytest.param({}, True, id="new-not-quoted-yet"),
        # With a good quote NEW holds a day back, so day 10 counts only because OLD is still held at its start
        pytest.param({9: 59}, False, id="new-quoted-the-day-before"),
    ],
)
async def test_the_day_of_a_sale_is_an_observation(tmp_path, contexts, new_before, day_after_counts):
    """On day 10 OLD, quoted, is held only at the start and NEW, without a quote that day, only at the end: the day counts.
    On day 11 only NEW is held. If it has not had its first quote yet it stands still like cash, and the quote of OLD, held
    earlier in the period, makes the day count; if it was quoted on day 9 the day waits for its next quote."""
    async with _stored(tmp_path, replace(WITH_A_SALE, closes={**WITH_A_SALE.closes, "NEW": {**new_before, **WITH_A_SALE.closes["NEW"]}})) as stored:
        await _assert_observations(stored, contexts, 16, [day for day in range(1, 17) if day != 11 or day_after_counts])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("new_before", "day_13_counts"),
    [
        pytest.param({}, True, id="new-not-quoted-yet"),
        # Between its quotes of days 4 and 14 NEW holds back: days 6 to 8 count only because OLD is on its way
        pytest.param({4: 64}, False, id="new-quoted-when-bought"),
    ],
)
async def test_the_days_in_transit_between_two_brokers_are_observations(tmp_path, contexts, new_before, day_13_counts):
    """OLD leaves one broker on day 5 and reaches the other on day 9. On days 6 to 8 the brokers hold only NEW, without a quote,
    and OLD, quoted, is still the portfolio's: they count. OLD is sold on day 12. On day 13 only NEW is held: if it has not
    had its first quote yet it stands still like cash and the quote of OLD makes the day count; if it was quoted on day 4 what
    it did since is read on its next quote, day 14, also with the old one stale."""
    rows = [
        _deposit(0, "2000"),
        _buy(2, "OLD", "10", "1020", name="old"),
        _buy(4, "NEW", "10", "640", name="new"),
        _Row(T.TRANSFER, 5, "-10", asset="OLD", name="leaves"),
        _Row(T.TRANSFER, 9, "10", asset="OLD", broker="other", pair="leaves"),
        _Row(T.SELL, 12, "-10", "1120", "OLD", broker="other"),
    ]
    async with _stored(tmp_path, _Book(rows, {"OLD": _climbing(0, 15), "NEW": {**new_before, **_climbing(14, 15, 50)}})) as stored:
        on_the_way = _step_on(await stored.report(15), 7)
        assert (on_the_way.market_value.amount, on_the_way.in_transit_asset_market_value.amount) == (640, 1070), "precondition: OLD travels on day 7"
        await _assert_observations(stored, contexts, 15, [day for day in range(1, 16) if day != 13 or day_13_counts])


@pytest.mark.asyncio
async def test_a_long_stretch_of_cash_counts_in_the_measures(tmp_path):
    """A held for 10 days, 60 days of cash, A again for 10. A is quoted on weekdays, the benchmark every day and never held:
    the measures are read on the weekdays, the cash ones at a return of 0. A is bought at its close on day 0, which
    is the first observation, a return of 0 too; both are quoted before it, so the benchmark has a return for that day. Expected
    values: from the day returns of the book, worked out here with ``statistics``."""
    weekdays = [day for day in range(81) if _day(day).weekday() < 5]
    price = {day: round(100 + 3 * math.sin(day * 0.9), 2) for day in weekdays}
    index = {day: round(200 + 5 * math.sin(day * 0.9 + 0.4) + 0.1 * day, 2) for day in range(-1, 81)}
    sold, bought = round(10 * price[10], 2), round(9 * price[70], 2)
    rows = [_deposit(0, "1000"), _buy(0, "A", "10", "1000", name="first purchase"), _Row(T.SELL, 10, "-10", str(sold), "A"), _buy(70, "A", "9", str(bought))]

    value = {day: 10 * price[day] if day < 10 else sold if day < 70 else sold - bought + 9 * price[day] for day in weekdays}
    value[-1] = value[0]  # nothing the day before, and all of it bought at the close
    spans = list(zip([-1, *weekdays], weekdays, strict=False))
    mine, market = ([series[after] / series[before] - 1 for before, after in spans] for series in (value, index))
    assert mine.count(0) >= 40, "precondition: most days are cash"
    yearly = math.sqrt(len(spans) * 365 / (weekdays[-1] + 1))

    async with _stored(tmp_path, _Book(rows, {"A": {-3: 99, **price}, "BENCHMARK": index})) as stored:
        results = await stored.risk(80, "historical_kpi", "comparison", benchmark="BENCHMARK")
        kpi, comparison = results["historical_kpi"].output, results["comparison"].output
        assert comparison.observations == results["historical_kpi"].metadata.n_observations == len(spans)
        # The report rounds the TWRR to six places: equal within that, not to the digit
        assert kpi.volatility == pytest.approx(statistics.stdev(mine) * yearly, rel=1e-3)
        assert comparison.beta == pytest.approx(statistics.covariance(mine, market) / statistics.variance(market), rel=1e-3)
        assert comparison.correlation == pytest.approx(statistics.correlation(mine, market), rel=1e-3)
        assert comparison.tracking_error == pytest.approx(statistics.stdev([a - b for a, b in zip(mine, market, strict=True)]) * yearly, rel=1e-3)


@pytest.mark.asyncio
@pytest.mark.parametrize("one_whole_broker", [False, True], ids=["whole-portfolio", "one-broker-without-the-ownership-share"])
async def test_one_risk_request_replays_the_portfolio_once(tmp_path, monkeypatch, one_whole_broker):
    """From empty caches: whoever reads the engine's result again in the same request reads it from its cache."""
    replays: list[DailyStateBuilder] = []
    build = DailyStateBuilder.build

    def counting(self, *args, **kwargs):
        replays.append(self)
        return build(self, *args, **kwargs)

    monkeypatch.setattr(DailyStateBuilder, "build", counting)
    async with _stored(tmp_path, replace(WITH_A_SALE, share="0.5")) as stored:
        scope = {"broker_ids": [stored.brokers["main"]], "apply_ownership_share": False} if one_whole_broker else {}
        drawdown = (await stored.risk(16, "drawdown_summary", **scope))["drawdown_summary"]
        assert drawdown.output is not None, drawdown.error
        assert len(replays) == 1


# =============================================================================
# 3. A TWRR AT OR BELOW -100 %
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("fee", ["50", "60"], ids=["exactly-minus-100", "below-minus-100"])
async def test_only_the_analytics_that_read_a_lost_series_are_unavailable(tmp_path, fee):
    """50 EUR, then on day 5 a fee as large as the 50 or larger, with no money coming in: that day returns -100 % or -120 %.
    5 000 EUR arrive the day after and A and B are bought on day 7: what they do compounds on a series already lost. The
    correlation reads their prices and never the TWRR."""
    rows = [_deposit(0, "50"), _Row(T.FEE, 5, amount=f"-{fee}"), _deposit(6, "5000"), _buy(7, "A", "20", "2140", name="a"), _buy(7, "B", "20", "1020", name="b")]
    closes = {"A": _climbing(0, 40), "B": {day: 50 + day % 3 for day in range(41)}}
    readers = ("drawdown_summary", "historical_kpi", "historical_var")
    async with _stored(tmp_path, _Book(rows, closes)) as stored:
        assert (await stored.report(40)).summary.twrr_percent <= -1, "precondition: the TWRR is lost"
        results = await stored.risk(40, *readers, "correlation")
        answers = {code: (results[code].status, results[code].error.code if results[code].error else None) for code in readers}
        assert answers == dict.fromkeys(readers, (RiskResultStatus.UNAVAILABLE, RiskErrorCode.UNDEFINED_METRIC))
        assert results["correlation"].output is not None, results["correlation"].error
