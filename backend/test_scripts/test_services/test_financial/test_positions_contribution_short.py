"""A short in the dashboard's figures: the Performance row, the summary's identity, and the engine's cache.

**The row.** A buy-back's gain is the row's, but it is not one of the row's sales. Under test: ``PortfolioService.get_positions_contribution`` (``backend/app/services/portfolio/positions.py``). The
annualized return of a position closed in the period divides the row's result by the cost of the units that left it, and
only when the realized sales are as many as the outgoing movements (``contributions.closed_position_base``). The
purchase that buys a short back realizes a gain without any held unit leaving: counted as a sale, it would break that
count and the figure would go to «—»; counted in the cost sold, it would enlarge the base.

- A short sold at 50 and bought back at 45 realizes 50. Its row has no annualized return, whatever is counted: it
  never held a unit, so it has no closing date (``holding_window.closed_position_window``).
- A position sold across zero has both a closing and a buy-back: there the figure depends on the count.

**The identity.** Once nothing is short, the period's P&L is what was realized plus what is unrealized: a position that
crossed zero leaves nothing in the «other» result, in the summary and in the table.

**The cache.** Units sent without holding them are owed at the cost their other leg receives, so a view of the sender alone
depends on a row of a broker it does not hold: editing only that row must give new figures, not the cached ones
(``engine.compute_tx_fingerprint``'s caller in ``PortfolioCalculationEngine.calculate``).

Every book is a private SQLite file under ``tmp_path``: nothing is read from, or written to, the lane's database. The
row is found by its broker and asset. Amounts are invented, all in EUR; for the annualized return the closing falls 365
days after the opening, so it is the plain ratio.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.schemas.portfolio.summary import AssetPeriodContribution
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.portfolio_service import PortfolioService

D = Decimal
ZERO = D("0")
EUR = "EUR"

DATE_FROM = date(2024, 1, 1)
DATE_TO = date(2025, 12, 31)
OPENED = date(2024, 6, 10)
CLOSED = date(2025, 6, 10)  # 365 days later
BOUGHT_BACK = date(2025, 9, 10)

# The priced book: every day of the period, always at 50
JUNE_1 = date(2025, 6, 1)
JUNE_18 = date(2025, 6, 18)

#: (type, day, quantity, amount)
Movement = tuple[TransactionType, date, str, str]


def _clear_portfolio_caches() -> None:
    report_module._portfolio_l2_cache.clear()
    wac_module._wac_cache.clear()
    portfolio_engine_module._portfolio_blob_cache.clear()


@pytest.fixture(autouse=True)
def no_cached_portfolio(request):
    """No report, WAC or engine blob crosses into or out of a test: each private file numbers its rows from 1."""
    _clear_portfolio_caches()
    request.addfinalizer(_clear_portfolio_caches)


@asynccontextmanager
async def _book(directory: Path) -> AsyncIterator[AsyncSession]:
    """A session on an empty private database."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'short.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session
    finally:
        await engine.dispose()


async def _seed(session: AsyncSession, *movements: Movement, deposited_on: date = DATE_FROM) -> tuple[User, Broker, Asset]:
    """One user owning one broker whole, one asset, a deposit of 1000 and ``movements``."""
    tag = uuid4().hex[:12]
    user = User(username=f"short_{tag}", email=f"short_{tag}@test.com", hashed_password="fakehash", is_active=True)
    asset = Asset(display_name=f"Short {tag}", currency=EUR, asset_type=AssetType.STOCK)
    session.add_all([user, asset])
    await session.flush()
    broker = await _broker_of(session, user)
    session.add(Transaction(broker_id=broker.id, type=TransactionType.DEPOSIT, date=deposited_on, quantity=ZERO, amount=D("1000"), currency=EUR))
    session.add_all([Transaction(broker_id=broker.id, asset_id=asset.id, type=kind, date=day, quantity=D(quantity), amount=D(amount), currency=EUR) for kind, day, quantity, amount in movements])
    await session.commit()
    return user, broker, asset


async def _broker_of(session: AsyncSession, user: User) -> Broker:
    broker = Broker(name=f"Short {uuid4().hex[:12]}")
    session.add(broker)
    await session.flush()
    session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=D("1")))
    return broker


async def _price_at_50(session: AsyncSession, asset: Asset) -> None:
    """A close of 50 on every day of the June period."""
    days = [JUNE_1 + timedelta(days=offset) for offset in range((JUNE_18 - JUNE_1).days + 1)]
    session.add_all([PriceHistory(asset_id=asset.id, date=day, close=D("50"), currency=EUR, source_plugin_key="test") for day in days])
    await session.commit()


def _the_row(positions: list[AssetPeriodContribution], broker: Broker, asset: Asset) -> AssetPeriodContribution:
    rows = [row for row in positions if (row.broker_id, row.asset_id) == (broker.id, asset.id)]
    assert len(rows) == 1, f"one row for the asset at the broker, got {len(rows)}"
    return rows[0]


async def _row(directory: Path, *movements: Movement) -> AssetPeriodContribution:
    """The Performance row of one asset at one broker, never priced but by its trades, after ``movements``."""
    async with _book(directory) as session:
        user, broker, asset = await _seed(session, *movements)
        table = await PortfolioService(session).get_positions_contribution(user_id=user.id, broker_ids=[broker.id], date_from=DATE_FROM, date_to=DATE_TO, target_currency_override=EUR)
    return _the_row(table.positions, broker, asset)


class TestShortInThePerformanceTable:
    @pytest.mark.asyncio
    async def test_a_short_bought_back_realizes_its_gain_on_the_row(self, tmp_path):
        """10 sold at 50, bought back at 45."""
        row = await _row(tmp_path, (TransactionType.SELL, OPENED, "-10", "500"), (TransactionType.BUY, CLOSED, "10", "-450"))

        assert (row.period_realized_gain_loss, row.period_pnl) == (D("50"), D("50"))
        assert (row.is_fully_sold, row.end_value) == (True, ZERO)
        assert row.annualized_return is None, "no unit was ever held: no flight to annualize over"

    @pytest.mark.asyncio
    async def test_a_buy_back_is_neither_a_sale_nor_a_cost_sold(self, tmp_path):
        """10 held at 40, 15 sold at 50 a year later, the 5 short bought back at 45: 100 + 25 of gain on the 400 the held
        units cost, 31.25% over 365 days. Were the buy-back counted as a sale there would be no figure; were its 225 in
        the cost sold, it would be 125 on 625, 20%."""
        row = await _row(
            tmp_path,
            (TransactionType.BUY, OPENED, "10", "-400"),
            (TransactionType.SELL, CLOSED, "-15", "750"),
            (TransactionType.BUY, BOUGHT_BACK, "5", "-225"),
        )

        assert (row.period_realized_gain_loss, row.period_pnl, row.is_fully_sold) == (D("125"), D("125"), True)
        assert row.annualized_return == D("0.3125")


class TestPeriodAcrossZero:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("movements", "realized", "unrealized"),
        [
            pytest.param(
                [(TransactionType.SELL, date(2025, 6, 3), "-10", "500"), (TransactionType.BUY, date(2025, 6, 12), "15", "-675")],
                "50",
                "25",
                id="short-10-then-15-bought",
            ),
            pytest.param(
                [(TransactionType.BUY, date(2025, 6, 3), "10", "-400"), (TransactionType.SELL, date(2025, 6, 6), "-15", "750"), (TransactionType.BUY, date(2025, 6, 12), "5", "-225")],
                "125",
                "0",
                id="held-10-sold-15-short-closed",
            ),
            pytest.param(
                [(TransactionType.BUY, date(2025, 6, 3), "10", "-400"), (TransactionType.SELL, date(2025, 6, 6), "-15", "750"), (TransactionType.BUY, date(2025, 6, 12), "12", "-540")],
                "125",
                "35",
                id="held-10-sold-15-then-12-bought",
            ),
        ],
    )
    async def test_the_result_is_what_was_realized_plus_what_is_unrealized(self, tmp_path, movements, realized, unrealized):
        """Bought back at 45, worth 50 all along: no part of the result is left unexplained once nothing is short. The row says
        the same; closed at both ends of the period, it has no unrealized part to show."""
        async with _book(tmp_path) as session:
            user, broker, asset = await _seed(session, *movements, deposited_on=date(2025, 6, 2))
            await _price_at_50(session, asset)
            service = PortfolioService(session)
            scope = {"user_id": user.id, "broker_ids": [broker.id], "date_from": JUNE_1, "date_to": JUNE_18, "target_currency_override": EUR}
            summary = await service.get_summary(**scope)
            table = await service.get_positions_contribution(**scope)

        expected = (D(realized) + D(unrealized), D(realized), D(unrealized))
        assert (summary.period_pnl.amount, summary.period_realized_gain_loss.amount, summary.period_unrealized_gain_loss_delta.amount) == expected
        assert summary.period_other_result.amount == ZERO
        row = _the_row(table.positions, broker, asset)
        assert (row.period_pnl, row.period_realized_gain_loss) == expected[:2]
        assert row.period_unrealized_delta == (None if row.is_fully_sold else D(unrealized))
        assert row.is_fully_sold is (D(unrealized) == ZERO)
        assert table.other_effects == []


class TestTheOtherLegOfATransferIsPartOfTheCacheKey:
    @pytest.mark.asyncio
    async def test_editing_only_the_other_legs_cost_changes_the_senders_figures(self, tmp_path):
        """10 units sent without holding them, received at 50 each, bought back for 450: 50 realized. The receiving row,
        of a broker out of the view, is corrected to 80: 350. Nothing of the view's own rows moved."""
        async with _book(tmp_path) as session:
            user, sender, asset = await _seed(session, (TransactionType.BUY, date(2025, 6, 12), "10", "-450"), deposited_on=date(2025, 6, 2))
            await _price_at_50(session, asset)
            receiver = await _broker_of(session, user)
            sent, received = (Transaction(broker_id=broker.id, asset_id=asset.id, type=TransactionType.TRANSFER, date=date(2025, 6, 3), quantity=D(quantity), amount=ZERO, currency=EUR) for broker, quantity in ((sender, "-10"), (receiver, "10")))
            received.cost_basis_override, received.cost_basis_currency = D("50"), EUR
            session.add_all([sent, received])
            await session.flush()
            sent.related_transaction_id, received.related_transaction_id = received.id, sent.id
            await session.commit()

            async def realized() -> tuple[Decimal, Decimal]:
                """In the summary and in the report, each asked of a new service, as two requests would."""
                summary = await PortfolioService(session).get_summary(user_id=user.id, broker_ids=[sender.id], date_from=JUNE_1, date_to=JUNE_18, target_currency_override=EUR)
                query = PortfolioReportQuery(broker_ids=[sender.id], target_currency=EUR, date_range={"start": JUNE_1, "end": JUNE_18}, include_summary=True)
                report = await PortfolioService(session).get_report(user.id, query)
                return summary.period_realized_gain_loss.amount, report.summary.period_realized_gain_loss.amount

            assert await realized() == (D("50"), D("50"))

            received.cost_basis_override = D("80")
            received.updated_at += timedelta(seconds=1)
            await session.commit()

            assert await realized() == (D("350"), D("350"))
