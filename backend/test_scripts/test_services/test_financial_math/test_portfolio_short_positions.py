"""SH-2: the daily engine values a position sold short, and the returns, the splits and the spans read it.

A position below zero beyond the dust is a short: worth quantity x price, a debt; its basis is what its sale brought in,
below zero too, so its unrealized gain is value less basis. It counts in ``by_asset`` and ``short_by_asset``, in no type,
sector or country. On a day with new money it is a purchase the other way round (``DayPurchases``).

Invented numbers, every expected figure worked out by hand from the rows. The books and their private SQLite files are
those of ``test_portfolio_twrr_new_money.py``; each test asserts the values first, then what is read from them.

Isolation: PURE with respect to the lane (no server, no network, its own database under ``tmp_path``, process caches
emptied around each test). Runs in ``./dev.py test services financial-math`` (the runner collects the whole directory).
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

import pytest
from sqlalchemy import select

from backend.app.db.models import AssetType, Broker, FxRate, PriceHistory, Transaction
from backend.app.services.financial_math.average_cost import ShortOpened
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.held_spans import asset_held_spans
from backend.app.services.financial_math.portfolio.models import DailyPortfolioState, PortfolioCalculationResult, PositionFrame, ValuationSource
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep, perimeter_returns
from backend.app.services.financial_math.portfolio.period import period_other_result
from backend.app.services.financial_math.portfolio.purchase_gain import DayPurchases
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD
from backend.app.services.portfolio.lots_analysis_service import get_lots_analysis
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _step_on, _Stored, _stored

# Both run around every test here too
_empty_caches = books._empty_caches
_no_holiday_build = books._no_holiday_build

D = Decimal
T = books.T
ZERO = D("0")
#: Exact operations in another order, or a rate the engine divides by, differ by far less than this.
SAME = D("1e-18")
STOCK = AssetType.STOCK.value


def _short(day: int, quantity: str, received: str, name: str = "short", asset: str = "A", **extra) -> _Row:
    """A sale of units the broker does not hold."""
    return _Row(T.SELL, day, f"-{quantity}", received, asset, name=name, **extra)


def _units_out(day: int, quantity: str) -> _Row:
    return _Row(T.ADJUSTMENT, day, f"-{quantity}", asset="A", name="units out")


def _transfer(quantity: str, left: int, arrived: int, unit_cost: str) -> tuple[_Row, _Row]:
    """``quantity`` units of A from «main», which holds none, to «other»."""
    return (
        _Row(T.TRANSFER, left, f"-{quantity}", asset="A", name="leaves", unit_cost=unit_cost),
        _Row(T.TRANSFER, arrived, quantity, asset="A", broker="other", pair="leaves", unit_cost=unit_cost),
    )


async def _run(stored: _Stored, last_day: int, broker: str | None = None) -> PortfolioCalculationResult:
    broker_ids = [stored.brokers[broker]] if broker else None
    return await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, broker_ids=broker_ids, date_to=_day(last_day), target_currency="EUR", include_positions=True, include_candles=True)


def _states(run: PortfolioCalculationResult, last_day: int) -> list[DailyPortfolioState]:
    return [run.daily_states.state_on(_day(day)) for day in range(last_day + 1)]


def _values(run: PortfolioCalculationResult, last_day: int) -> list[Decimal]:
    return [state.nav_value for state in _states(run, last_day)]


def _frame(run: PortfolioCalculationResult, asset_id: int, day: int) -> PositionFrame:
    """The one position of the asset on the day."""
    (frame,) = [frame for frame in run.position_frames if frame.asset_id == asset_id and frame.start <= _day(day) <= frame.end]
    return frame


def _step(steps: Sequence[PerimeterStep], day: int) -> PerimeterStep:
    (step,) = [step for step in steps if step.date <= _day(day) <= step.through]
    return step


def _is(value: Decimal | None, expected: Decimal | str) -> bool:
    return value is not None and abs(value - D(expected)) <= SAME


async def _twrr(stored: _Stored, last_day: int, broker: str | None = None) -> list[Decimal | None]:
    """The report's cumulative TWRR at the end of every day."""
    report = await stored.report(last_day, broker)
    return [_step_on(report, day).twrr for day in range(last_day + 1)]


# =============================================================================
# 1. THE VALUE OF A SHORT, DAY BY DAY
# =============================================================================

#: 1 000 in; 10 sold short at 50; at 55 they cost 50 more to buy back; bought back at 45, 50 are earned.
THREE_DAYS = _Book([_deposit(0, "1000"), _short(1, "10", "500"), _buy(3, "A", "10", "450", name="back")], {"A": {0: 50, 1: 50, 2: 55, 3: 45}})


def _realized_until(run: PortfolioCalculationResult, day: int) -> Decimal:
    return sum((sale.proceeds - sale.cost for sale in run.realized_sales if sale.date <= _day(day)), ZERO)


@pytest.mark.asyncio
class TestThreeDays:
    async def test_the_values_the_results_and_the_identity(self, tmp_path):
        """Cash 1 000, 1 500, 1 500, 1 050; the units 0, -10 x 50, -10 x 55, 0."""
        async with _stored(tmp_path, THREE_DAYS) as stored:
            run = await _run(stored, 3)
        states = _states(run, 3)
        assert [state.cash_value for state in states] == [1000, 1500, 1500, 1050]
        assert [state.market_value for state in states] == [0, -500, -550, 0]
        assert [state.nav_value for state in states] == [1000, 1000, 950, 1050]
        realized = [_realized_until(run, day) for day in range(4)]
        unrealized = [state.market_value - state.open_cost_basis for state in states]
        assert realized == [0, 0, 0, 50]  # 500 received - 450 paid
        assert unrealized == [0, 0, -50, 0]  # -550 - (-500)
        assert [state.total_pnl for state in states] == [0, 0, -50, 50]
        assert [period_other_result(state.total_pnl, open_, closed, ZERO, ZERO) for state, open_, closed in zip(states, unrealized, realized, strict=True)] == [0, 0, 0, 0]

    async def test_the_daily_returns(self, tmp_path):
        """950 / 1 000 - 1 = -5 %, then 1 050 / 950 - 1 = 100 / 950 = +10.526316 %; together 1 050 / 1 000 - 1 = +5 %."""
        async with _stored(tmp_path, THREE_DAYS) as stored:
            run = await _run(stored, 3)
            assert _values(run, 3) == [1000, 1000, 950, 1050], "precondition: the values"
            line = await _twrr(stored, 3)
        steps = perimeter_returns(run)
        returns = [_step(steps, day).period_return for day in (1, 2, 3)]
        assert returns[:2] == [0, D("-0.05")]
        assert _is(returns[2], D("100") / D("950"))
        assert round(returns[2], 8) == D("0.10526316")
        assert line == [0, 0, D("-0.05"), D("0.05")]

    async def test_the_summary_of_the_period(self, tmp_path):
        async with _stored(tmp_path, THREE_DAYS) as stored:
            open_, closed = (await stored.report(2)).summary, (await stored.report(3)).summary
        assert [summary.net_worth.amount for summary in (open_, closed)] == [950, 1050], "precondition: the values"
        assert [summary.period_unrealized_gain_loss_delta.amount for summary in (open_, closed)] == [-50, 0]
        assert [summary.period_realized_gain_loss.amount for summary in (open_, closed)] == [0, 50]
        assert [summary.period_other_result.amount for summary in (open_, closed)] == [0, 0]

    @pytest.mark.parametrize(("day", "total"), [pytest.param(2, "-50", id="open"), pytest.param(3, "50", id="bought-back")])
    async def test_the_lot_and_the_position_make_the_same(self, tmp_path, day, total):
        """The FIFO lot of the short, on a broker that allows it: 500 - 550 while open, 500 - 450 once bought back."""
        async with _stored(tmp_path, THREE_DAYS) as stored:
            broker = await stored.db.get(Broker, stored.brokers["main"])
            broker.allow_asset_shorting = True
            await stored.db.commit()
            analysis = await get_lots_analysis(stored.db, stored.user_id, stored.assets["A"], [stored.brokers["main"]], None, _day(day), "EUR", None, ["LOT_SUMMARY"])
            run = await _run(stored, day)
        (lot,) = analysis.lots
        assert lot.total_pnl == D(total)
        open_part = sum((frame.unrealized_pnl for frame in run.position_frames if frame.end == _day(day)), ZERO)
        assert open_part + _realized_until(run, day) == D(total)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rows", "close", "basis", "value", "unrealized"),
    [
        pytest.param([_short(1, "10", "500")], 55, "-500", "-550", "-50", id="sale-its-proceeds"),
        pytest.param([_units_out(1, "10")], 50, "0", "-500", "-500", id="adjustment-nothing"),
        # 10 units at the 20 each they cost the broker that receives them
        pytest.param([_deposit(0, "1000", broker="other"), *_transfer("10", 1, 1, "20")], 22, "-200", "-220", "-20", id="transfer-the-other-legs-cost"),
    ],
)
async def test_the_basis_of_a_short_by_what_opened_it(tmp_path, rows, close, basis, value, unrealized):
    async with _stored(tmp_path, _Book([_deposit(0, "1000"), *rows], {"A": dict.fromkeys(range(3), close)})) as stored:
        run = await _run(stored, 2, "main")
    state = run.daily_states.state_on(_day(2))
    assert (state.market_value, state.open_cost_basis) == (D(value), D(basis))
    frame = _frame(run, stored.assets["A"], 2)
    assert (frame.quantity, frame.market_value, frame.cost_basis, frame.unrealized_pnl) == (-10, D(value), D(basis), D(unrealized))


# =============================================================================
# 2. WHAT IS OWNED AND WHAT IS OWED
# =============================================================================

#: 4 A bought at 50 out of 1 000: 800 stay in cash.
NEVER_SHORT = _Book([_deposit(0, "1000"), _buy(0, "A", "4", "200")], {"A": {0: 50, 1: 55, 2: 60}})
#: «main» owns 20 A at 50, «other» owes 10 of the same.
OWNED_AND_OWED = _Book([_deposit(0, "2000"), _deposit(0, "1000", broker="other"), _buy(0, "A", "20", "1000"), _short(1, "10", "500", broker="other")], {"A": {0: 50, 1: 50}})


@pytest.mark.asyncio
class TestAllocation:
    async def test_a_book_that_never_goes_short_by_type(self, tmp_path):
        """4 x 50, 4 x 55 and 4 x 60, beside 800 in cash."""
        async with _stored(tmp_path, NEVER_SHORT) as stored:
            states = _states(await _run(stored, 2), 2)
        assert [state.by_type for state in states] == [{STOCK: value, "Liquidity": 800} for value in (200, 220, 240)]
        assert [state.by_asset for state in states] == [{stored.assets["A"]: value} for value in (200, 220, 240)]

    async def test_a_book_that_never_goes_short_owes_nothing(self, tmp_path):
        async with _stored(tmp_path, NEVER_SHORT) as stored:
            states = _states(await _run(stored, 2), 2)
        assert [state.market_value for state in states] == [200, 220, 240], "precondition: the values"
        assert [state.short_by_asset for state in states] == [{}, {}, {}]

    async def test_owned_at_a_broker_and_owed_at_another(self, tmp_path):
        """20 x 50 owned, 10 x 50 owed. Cash: 2 000 - 1 000 and 1 000 + 500."""
        async with _stored(tmp_path, OWNED_AND_OWED) as stored:
            state = _states(await _run(stored, 1), 1)[1]
        assert (state.cash_value, state.market_value, state.nav_value) == (2500, 500, 3000)
        assert state.by_asset == {stored.assets["A"]: 500}
        assert state.by_type == {STOCK: 1000, "Liquidity": 2500}
        assert state.by_sector == {"Unknown": 1000, "Liquidity": 2500}
        assert state.by_geography == {"Unknown": 1000}
        assert state.short_by_asset == {stored.assets["A"]: -500}

    async def test_a_short_alone_is_in_no_slice(self, tmp_path):
        async with _stored(tmp_path, THREE_DAYS) as stored:
            state = _states(await _run(stored, 2), 2)[2]
        assert state.by_asset == {stored.assets["A"]: -550}
        assert (state.by_type, state.by_sector, state.by_geography) == ({"Liquidity": 1500}, {"Liquidity": 1500}, {})
        assert state.short_by_asset == {stored.assets["A"]: -550}


@pytest.mark.asyncio
class TestDust:
    async def test_dust_below_zero_is_no_short(self, tmp_path):
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _units_out(1, "0.000000001")], {"A": {0: 50, 1: 50}})) as stored:
            moved = await stored.db.scalar(select(Transaction.quantity).where(Transaction.id == stored.rows["units out"].id))
            assert moved == D("-0.000000001") and -moved < QUANTITY_DUST_THRESHOLD, "precondition: the units as stored"
            state = _states(await _run(stored, 1), 1)[1]
        assert (state.market_value, state.nav_value, state.by_asset) == (0, 1000, {})
        assert state.short_by_asset == {}

    @pytest.mark.parametrize(("times", "value"), [pytest.param(1, "0", id="the-threshold-itself"), pytest.param(2, "-1", id="beyond-it")])
    async def test_the_threshold(self, tmp_path, times, value):
        """0.00001 units at 50 000 are 0.50: the threshold itself is dust, twice as much is a debt of 1."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _units_out(1, str(QUANTITY_DUST_THRESHOLD * times))], {"A": {0: 50000, 1: 50000}})) as stored:
            state = _states(await _run(stored, 1), 1)[1]
        assert (state.market_value, state.nav_value) == (D(value), 1000 + D(value))

    async def test_a_sale_past_the_units_held_by_dust_opens_nothing(self, tmp_path):
        """10 held at 50, 10.000009 sold at 50 the day 9 000 come in, close 55. Everything stands in cash, 500 + 9 000 + 500,
        and no unit is left to lose on the close: 0 %."""
        rows = [_deposit(0, "1000"), _buy(0, "A", "10", "500"), _deposit(2, "9000"), _short(2, "10.000009", "500")]
        async with _stored(tmp_path, _Book(rows, {"A": {0: 50, 1: 50, 2: 55}})) as stored:
            run = await _run(stored, 2)
            assert _values(run, 2) == [1000, 1000, 10000]
            assert _states(run, 2)[2].by_asset == {}
            assert _states(run, 2)[2].purchase_gain == 0
            assert await _twrr(stored, 2) == [0, 0, 0]


# =============================================================================
# 3. TWO BROKERS
# =============================================================================


@pytest.mark.asyncio
class TestTransferOfUnitsNotHeld:
    """1 000 at each broker; 10 A leave «main», which holds none, for «other»: together they own and owe the same units."""

    CLOSES = {"A": {0: 20, 1: 20, 2: 22, 3: 25, 4: 24}}

    async def test_the_same_day(self, tmp_path):
        """«main» owes 220, 250 and 240, «other» owns them: 2 000 every day."""
        book = _Book([_deposit(0, "1000"), _deposit(0, "1000", broker="other"), *_transfer("10", 2, 2, "20")], self.CLOSES)
        async with _stored(tmp_path, book) as stored:
            whole, main, other = [_values(await _run(stored, 4, broker), 4) for broker in (None, "main", "other")]
        assert main == [1000, 1000, 780, 750, 760]
        assert other == [1000, 1000, 1220, 1250, 1240]
        assert whole == [a + b for a, b in zip(main, other, strict=True)] == [2000] * 5

    async def test_two_days_in_transit(self, tmp_path):
        """The units leave on day 2 and arrive on day 4. On their way they belong to «main», against the units it owes: read in
        the whole portfolio it keeps its 1 000 until they arrive. Read alone neither broker has them, so they are what the
        two lack to the whole."""
        book = _Book([_deposit(0, "1000"), _deposit(0, "1000", broker="other"), *_transfer("10", 2, 4, "20")], self.CLOSES)
        async with _stored(tmp_path, book) as stored:
            run = await _run(stored, 4)
            main, other = [_values(await _run(stored, 4, broker), 4) for broker in ("main", "other")]
        states = _states(run, 4)
        on_the_way = [state.in_transit_asset_market_value for state in states]
        assert on_the_way == [0, 0, 220, 250, 0]
        assert main == [1000, 1000, 780, 750, 760]
        assert other == [1000, 1000, 1000, 1000, 1240]
        assert [state.nav_value for state in states] == [2000] * 5
        assert [a + b + c for a, b, c in zip(main, other, on_the_way, strict=True)] == [2000] * 5
        parts = [[state.broker_contributions[stored.brokers[name]].nav_contribution for state in states] for name in ("main", "other")]
        assert parts == [[1000, 1000, 1000, 1000, 760], [1000, 1000, 1000, 1000, 1240]]


# =============================================================================
# 4. THE CANDLE
# =============================================================================


async def _set_range(stored: _Stored, asset: str, day: int, open_: str, high: str, low: str) -> None:
    """Give the quote of a day its open, high and low."""
    quote = (await stored.db.execute(select(PriceHistory).where(PriceHistory.asset_id == stored.assets[asset], PriceHistory.date == _day(day)))).scalar_one()
    quote.open, quote.high, quote.low = D(open_), D(high), D(low)
    await stored.db.commit()


def _candle(run: PortfolioCalculationResult, day: int) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    candle = run.daily_states.state_on(_day(day)).pnl_candle
    return candle.open, candle.high, candle.low, candle.close


@pytest.mark.asyncio
class TestCandle:
    async def test_the_days_low_price_is_the_high_of_a_short(self, tmp_path):
        """10 short at 50; open 52, high 58, low 47, close 55: -10 x 2, then +10 x 3 at the low, -10 x 8 at the high, -10 x 5."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _short(1, "10", "500")], {"A": {0: 50, 1: 50, 2: 55}})) as stored:
            await _set_range(stored, "A", 2, "52", "58", "47")
            run = await _run(stored, 2)
        assert _candle(run, 2) == (-20, 30, -80, -50)

    async def test_a_quote_without_a_range_is_flat(self, tmp_path):
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _short(1, "10", "500")], {"A": {0: 50, 1: 50, 2: 55}})) as stored:
            run = await _run(stored, 2)
        assert _candle(run, 2) == (-50, -50, -50, -50)

    async def test_beside_an_asset_owned(self, tmp_path):
        """The short above, and 10 L owned at 100: open 100, high 110, low 95, close 102, that is 0, +100, -50 and +20."""
        rows = [_deposit(0, "2000"), _buy(0, "L", "10", "1000"), _short(1, "10", "500")]
        async with _stored(tmp_path, _Book(rows, {"A": {0: 50, 1: 50, 2: 55}, "L": {0: 100, 1: 100, 2: 102}})) as stored:
            await _set_range(stored, "A", 2, "52", "58", "47")
            await _set_range(stored, "L", 2, "100", "110", "95")
            run = await _run(stored, 2)
        assert _candle(run, 2) == (0 - 20, 100 + 30, -50 - 80, 20 - 50)


# =============================================================================
# 5. WITHOUT A PRICE
# =============================================================================


@pytest.mark.asyncio
class TestWithoutAPrice:
    @pytest.mark.parametrize(
        ("rows", "closes", "values", "source"),
        [
            pytest.param([_short(1, "10", "500")], {0: 50, 1: 50, 2: 55}, ["-500", "-550", "-550"], ValuationSource.MARKET_PRICE, id="the-last-quote"),
            pytest.param([_short(1, "10", "500")], {}, ["-500", "-500", "-500"], ValuationSource.LAST_TRADE_PRICE, id="never-quoted-the-price-of-the-sale"),
            # «main» alone: no quote and no trade, 10 units at the 20 each of the other leg
            pytest.param([_deposit(0, "0.01", broker="other"), *_transfer("10", 1, 1, "20")], {}, ["-200", "-200", "-200"], ValuationSource.ESTIMATED_AT_COST, id="never-quoted-nor-traded-its-basis"),
        ],
    )
    async def test_the_value_of_the_days_without_a_quote(self, tmp_path, rows, closes, values, source):
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), *rows], {"A": closes})) as stored:
            run = await _run(stored, 3, "main")
        states = _states(run, 3)[1:]
        assert [state.market_value for state in states] == [D(value) for value in values]
        assert [state.nav_complete for state in states] == [True] * 3
        assert [state.short_by_asset for state in states] == [{stored.assets["A"]: D(value)} for value in values]
        assert _frame(run, stored.assets["A"], 3).valuation_source == source

    async def test_units_out_that_nothing_values_leave_the_day_incomplete(self, tmp_path):
        """10 units out of a broker that holds none, never quoted, traded or paid: a debt nobody can size, never a 0."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _units_out(1, "10")], {"A": {}})) as stored:
            run = await _run(stored, 2)
            before, *states = _states(run, 2)
            asset = stored.assets["A"]
        assert before.nav_complete and not before.missing_price_asset_ids
        for state in states:
            assert state.missing_price_asset_ids == {asset}
            assert not state.nav_complete
            assert state.pnl_candle is None
            assert asset not in state.by_asset and asset not in state.short_by_asset
        assert _frame(run, asset, 2).market_value is None


# =============================================================================
# 6. A SHORT IN ANOTHER CURRENCY
# =============================================================================


@pytest.mark.asyncio
async def test_the_unrealized_gain_of_a_short_in_dollars_splits_into_price_and_rate(tmp_path):
    """10 short for 500 USD with 2 dollars to a euro: a basis of 250 EUR. Then 55 USD at 2.5: worth -550 / 2.5 = -220.

    The basis at today's rate is -500 / 2.5 = -200, so the price made -220 + 200 = -20 and the rate -200 + 250 = +50. The
    500 USD of the sale lost as much, 200 - 250: the portfolio is worth 1 000 + 200 - 220 = 980."""
    book = _Book([_deposit(0, "1000"), _short(1, "10", "500", currency="USD")], {"A": {0: 50, 1: 50, 2: 55}}, currencies={"A": "USD"}, usd_per_eur="2")
    async with _stored(tmp_path, book) as stored:
        stored.db.add(FxRate(date=_day(2), base="EUR", quote="USD", rate=D("2.5"), source="TEST"))
        await stored.db.commit()
        opened, state = _states(await _run(stored, 2), 2)[1:]
    assert (opened.market_value, opened.open_cost_basis, opened.nav_value) == (-250, -250, 1000)
    assert (state.market_value, state.open_cost_basis, state.nav_value) == (-220, -250, 980)
    split = state.unrealized_by_currency["USD"]
    assert (split.asset, split.fx, split.unsplit) == (-20, 50, 0)


# =============================================================================
# 7. THE RETURN
# =============================================================================


@pytest.mark.asyncio
class TestValueAtOrBelowZero:
    @pytest.mark.parametrize(
        ("price", "value"),
        [pytest.param(160, "-100", id="the-debt-exceeds-the-rest"), pytest.param(150, "0", id="the-debt-eats-exactly-everything")],
    )
    async def test_a_debt_that_eats_everything_has_no_return(self, tmp_path, price, value):
        """1 500 in cash and 10 units owed, at 50, 100 and then 150 or 160 each."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _short(1, "10", "500")], {"A": {0: 50, 1: 50, 2: 100, 3: price}})) as stored:
            assert _values(await _run(stored, 3), 3) == [1000, 1000, 500, D(value)]
            assert await _twrr(stored, 3) == [0, 0, D("-0.5"), None]

    async def test_everything_withdrawn_with_the_short_open(self, tmp_path):
        """At 55 the portfolio is worth 1 500 - 550 = 950, taken out that day: 0 left, and (0 + 950 - 1 000) / 1 000 = -5 %."""
        rows = [_deposit(0, "1000"), _short(1, "10", "500"), _Row(T.WITHDRAWAL, 2, amount="-950")]
        async with _stored(tmp_path, _Book(rows, {"A": {0: 50, 1: 50, 2: 55}})) as stored:
            assert _values(await _run(stored, 2), 2) == [1000, 1000, 0]
            assert await _twrr(stored, 2) == [0, 0, D("-0.05")]


@pytest.mark.asyncio
class TestDayWithNewMoney:
    @pytest.mark.parametrize(
        ("rows", "close", "value", "twrr"),
        [
            # 1 000 + 500 - 550
            pytest.param([_short(0, "10", "500")], 55, "950", "-0.05", id="short"),
            pytest.param([_short(0, "10", "500"), _Row(T.FEE, 0, amount="-10", charge_of="short")], 55, "940", "-0.06", id="short-with-a-linked-fee"),
            # Units out bring nothing in: the whole debt of 10 x 50 is lost
            pytest.param([_units_out(0, "10")], 50, "500", "-0.5", id="units-out-by-adjustment"),
        ],
    )
    async def test_the_first_day(self, tmp_path, rows, close, value, twrr):
        """1 000 in, and a short opened the same day: the day's result on the 1 000 put in."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), *rows], {"A": {0: close}})) as stored:
            assert _values(await _run(stored, 0), 0) == [D(value)]
            assert await _twrr(stored, 0) == [D(twrr)]

    @pytest.mark.parametrize(
        ("before", "rows", "closes", "value", "gain", "twrr"),
        [
            # 1 000 + 9 000 + 5 000 - 5 500. The old 1 000 stand still, then 9 500 / 10 000 - 1
            pytest.param([], [_short(2, "100", "5000")], (50, 50, 55), "9500", "-500", "-0.05", id="a-large-short"),
            # 100 short at 50 are 200 at 25 after the 2:1 split: 15 000 - 200 x 27.5
            pytest.param([], [_short(2, "100", "5000"), _Row(T.ADJUSTMENT, 2, "-100", asset="A", split=True)], (50, 50, "27.5"), "9500", "-500", "-0.05", id="split-the-same-day"),
            # 10 owned, 15 sold: 500 + 9 000 + 750 - 5 x 55. The 5 sold short lose 25: 9 975 / 10 000 - 1
            pytest.param([_buy(0, "A", "10", "500")], [_short(2, "15", "750")], (50, 50, 55), "9975", "-25", "-0.0025", id="a-sale-of-more-than-is-owned"),
            # 10 short since day 1 lose 50, the old money's: 0.95. The 100 of the day lose 500 of 9 950: 0.95 x 9 450 / 9 950 - 1
            pytest.param([_short(1, "10", "500", name="old")], [_short(2, "100", "5000")], (50, 50, 55), "9450", "-500", "-0.097739", id="more-of-a-short-already-open"),
            # Sold at 50, back at 45 for the old money: 1 500 + 9 000 - 450, and (10 050 - 9 000) / 1 000 - 1
            pytest.param([_short(1, "10", "500")], [_buy(2, "A", "10", "450", name="back")], (50, 50, 55), "10050", "0", "0.05", id="a-buy-back-is-the-old-moneys"),
        ],
    )
    async def test_9000_beside_1000(self, tmp_path, before, rows, closes, value, gain, twrr):
        book = _Book([_deposit(0, "1000"), *before, _deposit(2, "9000"), *rows], {"A": dict(enumerate(closes))}, split_ratio={"A": (2, "2")} if any(row.split for row in rows) else {})
        async with _stored(tmp_path, book) as stored:
            run = await _run(stored, 2)
            assert _values(run, 2) == [1000, 1000, D(value)]
            assert _states(run, 2)[2].purchase_gain == D(gain)
            assert await _twrr(stored, 2) == [0, 0, D(twrr)]

    @pytest.mark.parametrize(("broker", "cash", "units"), [pytest.param("main", 1000, -10, id="the-sender-alone"), pytest.param("other", 1000, 10, id="the-receiver-alone"), pytest.param(None, 2000, 0, id="both-brokers")])
    @pytest.mark.parametrize("close", [pytest.param(None, id="never-quoted"), pytest.param(20, id="quoted-at-its-cost"), pytest.param(22, id="quoted-above-its-cost")])
    async def test_units_sent_that_were_not_held_make_no_return(self, tmp_path, broker, cash, units, close):
        """10 A leave «main», which holds none, for «other» the day 1 000 come in at each. The capital counts them at their
        value of the day, 10 x 22, and so does the debt: «main» alone is worth 780 with 780 put in, «other» 1 220 with 1 220, both 2 000 with 2 000.
        Nothing was made or lost, so the day returns 0, whatever they cost the broker that receives them."""
        rows = [_deposit(0, "1000"), _deposit(0, "1000", broker="other"), *_transfer("10", 0, 0, "20")]
        async with _stored(tmp_path, _Book(rows, {"A": {} if close is None else {0: close}})) as stored:
            (state,) = _states(await _run(stored, 0, broker), 0)
            assert (state.nav_value, state.total_pnl) == (cash + units * (close or 20), 0)
            assert await _twrr(stored, 0, broker) == [0]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("slice_", "states"),
    [
        pytest.param(("A",), [PerimeterState.EMPTY, PerimeterState.UNKNOWN, PerimeterState.UNKNOWN], id="the-short-alone"),
        pytest.param(("A", "L"), [PerimeterState.MEASURED, PerimeterState.UNKNOWN, PerimeterState.UNKNOWN], id="beside-an-asset-owned"),
        pytest.param(("L",), [PerimeterState.MEASURED] * 3, id="the-asset-owned-alone"),
    ],
)
async def test_a_slice_with_a_short_open_has_no_return(tmp_path, slice_, states):
    rows = [_deposit(0, "2000"), _buy(0, "L", "10", "1000"), _short(1, "10", "500")]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 50, 1: 50, 2: 55}, "L": {0: 100, 1: 101, 2: 102}})) as stored:
        steps = perimeter_returns(await _run(stored, 2), slice_asset_ids=[stored.assets[name] for name in slice_])
    read = [_step(steps, day) for day in range(3)]
    assert [step.state for step in read] == states
    assert all(step.period_return is None and step.cumulative is None for step in read if step.state is PerimeterState.UNKNOWN)


# =============================================================================
# 8. WHAT THE DAY'S MONEY MADE (DayPurchases)
# =============================================================================

KEY = (1, 1)


def _tx(tx_id: int, kind, amount: str = "0", parent: int | None = None) -> Transaction:
    return Transaction(id=tx_id, type=kind, amount=D(amount), parent_transaction_id=parent)


def _bought(day: DayPurchases, tx_id: int, quantity: str, held_before: str, paid: str) -> None:
    day.move(_tx(tx_id, T.BUY, f"-{paid}"), KEY, D(quantity), D(held_before), D(paid))


def _sold(day: DayPurchases, tx_id: int, quantity: str, held_before: str, received: str, *, short: str, proceeds: str) -> None:
    """A sale of which ``short`` units, sold for ``proceeds``, were not held."""
    day.move(_tx(tx_id, T.SELL, received), KEY, -D(quantity), D(held_before), D(received), short=ShortOpened(D(short), D(proceeds), D(proceeds)))


def _fee(day: DayPurchases, tx_id: int, amount: str, parent: int) -> None:
    day.charge(_tx(tx_id, T.FEE, f"-{amount}", parent), D(amount), KEY)


def _gain(day: DayPurchases, price: str | None) -> Decimal:
    return day.gain(lambda _key, units: None if price is None else units * D(price))


class TestDayPurchases:
    """10 units sold at 50 each, and a close at 55 unless the case says otherwise."""

    @pytest.mark.parametrize(
        ("price", "gain"),
        [
            pytest.param("55", "-50", id="above-the-sale"),
            pytest.param("45", "50", id="below-the-sale"),
            pytest.param("0", "500", id="worth-zero-the-whole-proceeds"),
            pytest.param(None, "0", id="no-price-no-gain"),
        ],
    )
    def test_a_short_is_its_proceeds_less_its_value(self, price, gain):
        day = DayPurchases()
        _sold(day, 1, "10", "0", "500", short="10", proceeds="500")
        assert _gain(day, price) == D(gain)

    def test_two_sales_of_a_day_add_up(self):
        """100 at 50 and 50 at 60: 8 000 - 150 x 55."""
        day = DayPurchases()
        _sold(day, 1, "100", "0", "5000", short="100", proceeds="5000")
        _sold(day, 2, "50", "-100", "3000", short="50", proceeds="3000")
        assert _gain(day, "55") == -250

    @pytest.mark.parametrize(
        ("held", "bought", "short", "gain", "gain_after_a_fee_of_10"),
        [
            # 4 bought and sold at 50 make 0; 6 short: 300 - 330. The whole sale is the day's, and so is its fee
            pytest.param("0", "4", "6", "-30", "-40", id="bought-that-day"),
            # The 4 held before are the old money's, with 4 / 10 of the fee
            pytest.param("4", None, "6", "-30", "-36", id="held-before"),
            # 2 held before, 4 bought that day, 4 short: 200 - 220, and 8 / 10 of the fee
            pytest.param("2", "4", "4", "-20", "-28", id="some-of-both"),
        ],
    )
    def test_a_sale_that_closes_units_and_opens_a_short(self, held, bought, short, gain, gain_after_a_fee_of_10):
        def day_of_the_sale() -> DayPurchases:
            day = DayPurchases()
            if bought:
                _bought(day, 1, bought, held, str(50 * D(bought)))
            _sold(day, 2, "10", str(D(held) + D(bought or "0")), "500", short=short, proceeds=str(50 * D(short)))
            return day

        assert _gain(day_of_the_sale(), "55") == D(gain)
        with_a_fee = day_of_the_sale()
        _fee(with_a_fee, 3, "10", parent=2)
        assert _gain(with_a_fee, "55") == D(gain_after_a_fee_of_10)

    @pytest.mark.parametrize(
        ("old", "after", "price"),
        [
            pytest.param("0", "-200", "27.5", id="2-for-1"),
            pytest.param("0", "-50", "110", id="1-for-2"),
            pytest.param("-10", "-220", "27.5", id="2-for-1-beside-a-short-of-before"),
        ],
    )
    def test_a_split_the_same_day_rescales_the_units_sold(self, old, after, price):
        """100 short at 50 are as many euros after the split: 5 000 - 5 500."""
        day = DayPurchases()
        _sold(day, 1, "100", old, "5000", short="100", proceeds="5000")
        day.split(KEY, D(old) - 100, D(after))
        assert _gain(day, price) == -500

    @pytest.mark.parametrize(
        ("quantity", "paid", "fee", "gain"),
        [
            pytest.param("10", "450", "5", "0", id="all-of-it"),
            # 5 of the 15 are a purchase: 5 x 55 - 5 x 45, less 5 / 15 of the fee
            pytest.param("15", "675", "15", "45", id="and-more"),
        ],
    )
    def test_a_buy_back_and_its_fee_are_the_old_moneys(self, quantity, paid, fee, gain):
        """10 short since before, bought back at 45 with a close at 55."""
        day = DayPurchases()
        _bought(day, 1, quantity, "-10", paid)
        _fee(day, 2, fee, parent=1)
        assert _gain(day, "55") == D(gain)


# =============================================================================
# 9. THE DAYS HELD
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rows", "span"),
    [
        pytest.param([_short(1, "10", "500"), _buy(3, "A", "10", "450", name="back")], (1, 3), id="bought-back"),
        pytest.param([_short(1, "10", "500")], (1, 5), id="still-open"),
        # 10 owned, then 5 owed: one stretch from the first purchase to the buy-back
        pytest.param([_buy(0, "A", "10", "500"), _short(2, "15", "750"), _buy(4, "A", "5", "225", name="back")], (0, 4), id="owned-then-owed"),
    ],
)
async def test_the_days_with_a_short_open_are_held(tmp_path, rows, span):
    async with _stored(tmp_path, _Book([_deposit(0, "1000"), *rows], {"A": {0: 50, 1: 50, 2: 55, 3: 45}})) as stored:
        spans = asset_held_spans(await _run(stored, 5))
    assert {asset_id: [((start - _day(0)).days, (end - _day(0)).days) for start, end in held] for asset_id, held in spans.items()} == {stored.assets["A"]: [span]}
