"""
The positions held at the end of any day of a run, from the real engine: ``PortfolioCalculationEngine.calculate(include_positions=True)``
read by ``held_spans.positions_held_on``.

The Dashboard runs the engine from t=0 (``date_from=None``) so that every cumulative figure is right, and the Performance
table needs the positions held at the start of its period: quantity ≠ 0 at the **end** of that day, movements dated on it
included, each valued that day. Until release 1.5 the engine took a snapshot of that day (``period_start``, MF-A); the
table reads the same positions from the run's frames since EX-P2, and the snapshot is gone (EX-P9b).

The ledger — one user owning 100 % of one broker, everything in EUR, read in EUR up to END = 2025-05-31:

- E0 = 2025-05-02: DEPOSIT 10000; BUY 10 X for 1000; ADJUSTMENT +5 W at a cost of 40 a unit (W has no price ever);
- E1 = 2025-05-06: BUY 5 Y for 500 (Y is never quoted);
- E2 = 2025-05-12: BUY 10 X for 1200, and X closes 115 the same day (the quote wins over the BUY's price);
- E3 = 2025-05-15: nothing happens;
- E4 = 2025-05-20: SELL 5 Y for 600 (Y is gone); X closes 130.

The positions held at the end of each day, by hand (quantity, market value, cost basis, valuation source):

- E0: X 10, 1000 (the BUY's 100), 1000, LAST_TRADE_PRICE; W 5, 200, 200, ESTIMATED_AT_COST;
- E2 and E3: X 20, 2300 (20 × 115), 2200, MARKET_PRICE; Y 5, 500 (the BUY's 100), 500, LAST_TRADE_PRICE; W as on E0;
- END: X 20, 2600 (20 × 130), 2200, MARKET_PRICE; W as on E0.

- TestPositionsHeldOnADay — a run from t=0 gives the table's row for D (E0, E2, E3, END); so does a run that starts on D
  and, with every detail of the valuation, a run that ends on D; before the first transaction nothing is held;
- TestOneRunAnswersForEveryDay — the second start asked is answered by the cached run, with its own day's positions; a
  cached run from t=0 never answers for a run that starts later, nor the reverse (the start is in the cache's key);
- TestHowManyRunsTheBlobCacheKeeps — ten results at most, two hours each (EX-P4).

Isolation: the test owns its user, broker and assets (unique names) and writes only through a session that is rolled
back: nothing is committed. Everything is EUR, so no FX rate is read. The report, WAC and engine blob caches are
emptied around each test, and between the runs a test compares (the cache would otherwise hand the second run the
first one's blob). Positions are found by the test's own asset ids.

Reference: backend/app/services/financial_math/portfolio/engine.py (calculate, the blob cache),
backend/app/services/financial_math/portfolio/daily_state.py (build, _build_position_state),
backend/app/services/financial_math/portfolio/held_spans.py (positions_held_on).
"""

import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio

from backend.app.config import PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy.ext.asyncio import AsyncSession

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.db.session import get_async_engine
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.held_spans import positions_held_on
from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult, ValuationSource
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.utils.runtime import cache as cache_module
from backend.test_scripts.test_utils import print_section, print_success

EUR = "EUR"
ZERO = Decimal("0")

BEFORE = date(2025, 4, 30)  # before the first transaction
E0 = date(2025, 5, 2)
E1 = date(2025, 5, 6)
E2 = date(2025, 5, 12)
E3 = date(2025, 5, 15)  # nothing happens
E4 = date(2025, 5, 20)
END = date(2025, 5, 31)

MARKET = ValuationSource.MARKET_PRICE
TRADE = ValuationSource.LAST_TRADE_PRICE
AT_COST = ValuationSource.ESTIMATED_AT_COST

# (quantity, market value, cost basis, valuation source) by asset label, at the end of each day.
_W = ("5", "200", "200", AT_COST)
HELD_AT_END_OF: dict[date, dict[str, tuple[str, str, str, ValuationSource]]] = {
    E0: {"X": ("10", "1000", "1000", TRADE), "W": _W},
    E2: {"X": ("20", "2300", "2200", MARKET), "Y": ("5", "500", "500", TRADE), "W": _W},
    E3: {"X": ("20", "2300", "2200", MARKET), "Y": ("5", "500", "500", TRADE), "W": _W},
    END: {"X": ("20", "2600", "2200", MARKET), "W": _W},
}

HELD_DAYS = [
    pytest.param(E0, id="first-transaction-day"),
    pytest.param(E2, id="a-day-with-a-buy-and-a-quote"),
    pytest.param(E3, id="a-day-with-nothing"),
    pytest.param(END, id="the-last-day"),
]


# =============================================================================
# HELPERS
# =============================================================================


@dataclass
class _Book:
    user: User
    broker: Broker
    assets: dict[str, Asset]


def _clear_portfolio_caches() -> None:
    """Empty the report (layer 2), WAC and engine blob caches."""
    report_module._portfolio_l2_cache.clear()
    wac_module._wac_cache.clear()
    portfolio_engine_module._portfolio_blob_cache.clear()


async def _persist(session: AsyncSession, keep_alive: list[object], *rows: object) -> None:
    """Add and flush ``rows`` (never commit), keeping a strong reference to each one."""
    session.add_all(rows)
    await session.flush()
    keep_alive.extend(rows)


async def _ledger(session: AsyncSession, keep_alive: list[object]) -> _Book:
    tag = uuid4().hex[:12]
    user = User(username=f"held_day_{tag}", email=f"held_day_{tag}@test.com", hashed_password="fakehash", is_active=True)
    broker = Broker(name=f"Held on a day {tag}")
    assets = {name: Asset(display_name=f"Held on a day {name} {tag}", currency=EUR, asset_type=AssetType.STOCK) for name in ("X", "Y", "W")}
    await _persist(session, keep_alive, user, broker, *assets.values())
    await _persist(session, keep_alive, BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))

    def trade(asset: str, kind: TransactionType, day: date, quantity: str, amount: str) -> Transaction:
        return Transaction(broker_id=broker.id, asset_id=assets[asset].id, type=kind, date=day, quantity=Decimal(quantity), amount=Decimal(amount), currency=EUR)

    def close(asset: str, day: date, value: str) -> PriceHistory:
        price = Decimal(value)
        return PriceHistory(asset_id=assets[asset].id, date=day, open=price, high=price, low=price, close=price, volume=Decimal("1"), currency=EUR, source_plugin_key="held_on_a_day_test")

    await _persist(
        session,
        keep_alive,
        Transaction(broker_id=broker.id, asset_id=None, type=TransactionType.DEPOSIT, date=E0, quantity=ZERO, amount=Decimal("10000"), currency=EUR),
        trade("X", TransactionType.BUY, E0, "10", "-1000"),
        # In kind, no cash, no quote, no BUY or SELL: W has no price at all.
        Transaction(broker_id=broker.id, asset_id=assets["W"].id, type=TransactionType.ADJUSTMENT, date=E0, quantity=Decimal("5"), amount=ZERO, cost_basis_override=Decimal("40"), cost_basis_currency=EUR),
        trade("Y", TransactionType.BUY, E1, "5", "-500"),
        trade("X", TransactionType.BUY, E2, "10", "-1200"),
        close("X", E2, "115"),
        trade("Y", TransactionType.SELL, E4, "-5", "600"),
        close("X", E4, "130"),
    )
    return _Book(user=user, broker=broker, assets=assets)


async def _calculate(session: AsyncSession, book: _Book, **kwargs) -> PortfolioCalculationResult:
    return await PortfolioCalculationEngine(session).calculate(**({"user_id": book.user.id, "date_to": END, "target_currency": EUR, "include_positions": True} | kwargs))


def _held(result: PortfolioCalculationResult, book: _Book, day: date) -> dict[str, tuple[Decimal, Decimal | None, Decimal, str]]:
    """The positions at the end of ``day`` by asset label: (quantity, market value, cost basis, valuation source)."""
    labels = {(book.broker.id, asset.id): label for label, asset in book.assets.items()}
    return {labels[key]: _figures(frame) for key, frame in positions_held_on(result, day).items()}


def _figures(position) -> tuple[Decimal, Decimal | None, Decimal, str]:
    return position.quantity, position.market_value, position.cost_basis, str(position.valuation_source)


def _expected(day: date) -> dict[str, tuple[Decimal, Decimal, Decimal, str]]:
    """The positions held at the end of ``day``, from HELD_AT_END_OF."""
    return {label: (Decimal(quantity), Decimal(value), Decimal(cost), str(source)) for label, (quantity, value, cost, source) in HELD_AT_END_OF[day].items()}


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture(scope="module")
def engine():
    return get_async_engine()


@pytest_asyncio.fixture
async def session(engine):
    async with AsyncSession(engine, expire_on_commit=False) as s:
        yield s
        await s.rollback()


@pytest.fixture
def keep_alive() -> list[object]:
    """Strong references to every row the test flushes (see _persist)."""
    return []


@pytest.fixture(autouse=True)
def clean_portfolio_caches(request):
    """No cached report, WAC or engine blob crosses into or out of a test."""
    _clear_portfolio_caches()
    request.addfinalizer(_clear_portfolio_caches)


# =============================================================================
# THE TESTS
# =============================================================================


class TestPositionsHeldOnADay:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("day", HELD_DAYS)
    async def test_a_run_from_t0_gives_the_positions_held_at_the_end_of_the_day(self, session, keep_alive, day):
        print_section(f"positions held on {day}, from t=0")
        book = await _ledger(session, keep_alive)

        result = await _calculate(session, book, date_from=None)

        assert result.daily_states[0].date == E0, "the engine runs from the first transaction"
        assert _held(result, book, day) == _expected(day)
        print_success(f"positions of {day}")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("day", HELD_DAYS)
    async def test_a_run_that_starts_on_the_day_gives_the_same(self, session, keep_alive, day):
        print_section(f"positions held on {day}, from a run that starts on it")
        book = await _ledger(session, keep_alive)

        result = await _calculate(session, book, date_from=day)

        assert result.daily_states[0].date == day
        assert _held(result, book, day) == _expected(day)
        print_success(f"positions of {day}")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("day", HELD_DAYS)
    async def test_a_run_that_ends_on_the_day_gives_the_same(self, session, keep_alive, day):
        """``position_states_end``, which the frames never enter: nothing of the days after reaches the day's positions."""
        print_section(f"positions held on {day}, from a run that ends on it")
        book = await _ledger(session, keep_alive)
        labels = {asset.id: label for label, asset in book.assets.items()}

        ended = (await _calculate(session, book, date_from=None, date_to=day)).position_states_end

        assert {ps.date for ps in ended} == {day} and {ps.broker_id for ps in ended} == {book.broker.id}
        assert len(ended) == len(_expected(day)), "one row per position"
        assert {labels[ps.asset_id]: _figures(ps) for ps in ended} == _expected(day)
        print_success(f"positions of {day}")

    @pytest.mark.asyncio
    async def test_nothing_is_held_before_the_first_transaction(self, session, keep_alive):
        print_section("positions held before the first transaction")
        book = await _ledger(session, keep_alive)

        result = await _calculate(session, book, date_from=None)

        assert positions_held_on(result, BEFORE) == {}
        assert result.daily_states[0].date == E0
        print_success("nothing held")


class TestOneRunAnswersForEveryDay:
    @pytest.mark.asyncio
    async def test_the_cached_run_answers_for_another_day_with_that_days_positions(self, session, keep_alive):
        print_section("engine cache: two starts, one run")
        book = await _ledger(session, keep_alive)

        first = await _calculate(session, book, date_from=None)
        second = await _calculate(session, book, date_from=None)

        assert second is first
        assert _held(first, book, E0) == _expected(E0) and _held(second, book, E2) == _expected(E2)
        print_success("E0 and E2 from one run")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("order", [(None, E2), (E2, None)], ids=["from-t0-first", "from-a-day-first"])
    async def test_a_cached_run_does_not_answer_for_one_with_another_start(self, session, keep_alive, order):
        print_section(f"engine cache: runs from {order[0]} then {order[1]}")
        book = await _ledger(session, keep_alive)

        starts = [(await _calculate(session, book, date_from=date_from)).daily_states[0].date for date_from in order]

        assert starts == [date_from or E0 for date_from in order]
        print_success("each with its own first day")


class TestHowManyRunsTheBlobCacheKeeps:
    """EX-P4 (release 1.5): each first day asked leaves its own result, tens of MB for a real portfolio."""

    @pytest.mark.asyncio
    async def test_twelve_views_leave_ten_results(self, session, keep_alive):
        """The limit bounds the memory. Which ten stay is the cache's choice: a full one tends to keep the old results."""
        print_section("EX-P4 engine cache: twelve views, ten results")
        book = await _ledger(session, keep_alive)
        days = [E0 + timedelta(days=number) for number in range(12)]

        for day in days:
            await _calculate(session, book, date_from=day)

        assert len(portfolio_engine_module._portfolio_blob_cache) == 10
        print_success("ten results kept")

    @pytest.mark.asyncio
    async def test_a_result_nobody_asks_for_again_goes_after_two_hours(self, session, keep_alive, monkeypatch):
        print_section("EX-P4 engine cache: two hours")
        book = await _ledger(session, keep_alive)
        first = await _calculate(session, book, date_from=None)
        now = time.time()

        monkeypatch.setattr(cache_module, "_wall_clock", lambda: now + 2 * 3600 - 60)
        assert await _calculate(session, book, date_from=None) is first
        monkeypatch.setattr(cache_module, "_wall_clock", lambda: now + 2 * 3600 + 60)
        assert await _calculate(session, book, date_from=None) is not first
        print_success("kept for two hours, then built again")
