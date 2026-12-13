"""78 Q — the lots analysis at the user's share of each broker: ``apply_ownership_share``, default off.

The positions count an owner's share of each broker, each leg at its own broker's share (J-43). The lots analysis read
every broker whole, so the AI Export said 19 units of Apple in its lots and 5.70 in its positions on a broker owned at
30%. ``LotsAnalysisService.get_lots_analysis(apply_ownership_share=True)`` reads the replay piece by piece at the share
(``financial_math/lots/ownership.py``); the default stays whole, as the lots page shows it.

The oracle is the positions: on the same ledger and the same shares, the portfolio report with the share. Rows are
written into the test's session and rolled back (``_scope_boundary_books.py``, ledgers L1 and L2).
"""

from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Broker, BrokerUserAccess, User
from backend.app.db.session import get_async_engine
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.lots import LotAnalysisType
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services._scope_boundary_books import L1_DATE_TO, L2_DATE_TO, seed_l1, seed_l2

D = Decimal


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()


async def _set_share(session: AsyncSession, broker: Broker, user: User, share: str) -> None:
    await session.execute(update(BrokerUserAccess).where(BrokerUserAccess.broker_id == broker.id, BrokerUserAccess.user_id == user.id).values(share_percentage=D(share)))
    await session.flush()


async def _lots(session: AsyncSession, book, date_to: date, *, analyses=(LotAnalysisType.LOT_SUMMARY,), **share):
    return await LotsAnalysisService(session).get_lots_analysis(
        user_id=book.owner.id,
        asset_id=book.asset.id,
        broker_ids=[book.broker_a.id, book.broker_b.id],
        date_from=None,
        date_to=date_to,
        target_currency="EUR",
        selected_lot_ids=None,
        requested_analyses=list(analyses),
        **share,
    )


async def _position(session: AsyncSession, book, date_to: date) -> tuple[Decimal, Decimal]:
    """The oracle: quantity and unrealized gain of the asset at its brokers, from the report at the owner's share."""
    query = PortfolioReportQuery(
        broker_ids=[book.broker_a.id, book.broker_b.id],
        date_range=OpenDateRangeModel(start=date(2025, 1, 1), end=date_to),
        target_currency="EUR",
        include_summary=True,
        include_history=False,
        include_allocation_history=False,
        include_breakdown=False,
        include_positions_contribution=False,
        apply_ownership_share=True,
    )
    report = await PortfolioService(session).get_report(book.owner.id, query)
    holdings = [holding for holding in report.summary.holdings if holding.asset_id == book.asset.id]
    return sum((D(str(holding.quantity)) for holding in holdings), D("0")), sum((D(str(holding.gain_loss)) for holding in holdings), D("0"))


def _figures(lot) -> dict:
    return {
        "original_quantity": lot.original_quantity,
        "original_cost": lot.original_cost,
        "open_quantity": lot.open_quantity,
        "realized_quantity": lot.realized_quantity,
        "realized_pnl": lot.realized_pnl,
        "cumulative_proceeds": lot.cumulative_proceeds,
        "market_pnl": lot.market_pnl,
    }


@pytest.mark.asyncio
async def test_the_default_reads_every_broker_whole(session):
    """Guard: without the option the lots page reads A at 30% and B at 50% whole, as before 78 Q."""
    book = await seed_l1(session)
    await _set_share(session, book.broker_a, book.owner, "0.3")
    await _set_share(session, book.broker_b, book.owner, "0.5")

    response = await _lots(session, book, L1_DATE_TO)

    assert [_figures(lot) for lot in response.lots] == [{"original_quantity": D("10"), "original_cost": D("1000"), "open_quantity": D("6"), "realized_quantity": D("4"), "realized_pnl": D("200"), "cumulative_proceeds": D("600"), "market_pnl": D("300")}]


@pytest.mark.asyncio
async def test_one_share_scales_the_lot_as_the_position(session):
    """A and B at 50%: the position at B holds 3 units with an unrealized gain of 150; so does the lot, sold 2 for 300."""
    book = await seed_l1(session)
    await _set_share(session, book.broker_a, book.owner, "0.5")
    await _set_share(session, book.broker_b, book.owner, "0.5")

    response = await _lots(session, book, L1_DATE_TO, apply_ownership_share=True)
    quantity, gain = await _position(session, book, L1_DATE_TO)

    (lot,) = response.lots
    assert (quantity, gain) == (D("3"), D("150"))
    assert (lot.open_quantity, lot.market_pnl) == (quantity, gain)
    assert _figures(lot) == {"original_quantity": D("5"), "original_cost": D("500"), "open_quantity": D("3"), "realized_quantity": D("2"), "realized_pnl": D("100"), "cumulative_proceeds": D("300"), "market_pnl": D("150")}


@pytest.mark.asyncio
async def test_a_lot_moved_across_shares_says_what_the_position_says(session):
    """A at 30%, B whole: the lot moved from A to B, where it was sold in part. The position at B holds 6 units with an
    unrealized gain of 300 (J-43: the gap of the transfer is reported apart); the lot says the same, its base following
    its pieces — never 3 units opened for 300 and an unrealized gain of 1000."""
    book = await seed_l1(session)
    await _set_share(session, book.broker_a, book.owner, "0.3")

    response = await _lots(session, book, L1_DATE_TO, apply_ownership_share=True)
    quantity, gain = await _position(session, book, L1_DATE_TO)

    (lot,) = response.lots
    assert (quantity, gain) == (D("6"), D("300"))
    assert (lot.open_quantity, lot.market_pnl, lot.realized_pnl) == (quantity, gain, D("200"))
    assert (lot.original_quantity, lot.original_cost) == (D("10"), D("1000"))


@pytest.mark.asyncio
async def test_units_in_transit_count_at_the_share_of_the_broker_they_left(session):
    """Ledger L2, A at 30%: on 14 Jan the 10 units sent from A have not reached B; the lot holds 3 in transit."""
    book = await seed_l2(session)
    await _set_share(session, book.broker_a, book.owner, "0.3")

    response = await _lots(session, book, L2_DATE_TO, apply_ownership_share=True)

    (lot,) = response.lots
    assert lot.open_quantity == D("3")
    assert [(custody.custody_type, custody.quantity) for custody in lot.current_custody] == [("IN_TRANSIT", D("3"))]


@pytest.mark.asyncio
async def test_with_every_share_whole_the_option_changes_nothing(session):
    book = await seed_l1(session)

    shared = await _lots(session, book, L1_DATE_TO, apply_ownership_share=True)
    whole = await _lots(session, book, L1_DATE_TO)

    assert [_figures(lot) for lot in shared.lots] == [_figures(lot) for lot in whole.lots]


@pytest.mark.asyncio
async def test_a_lot_owned_at_zero_leaves_the_summary(session):
    """An owner at 0% of A and B owns none of the lot: it leaves the summary, as the position holds nothing."""
    book = await seed_l1(session)
    await _set_share(session, book.broker_a, book.owner, "0")
    await _set_share(session, book.broker_b, book.owner, "0")

    shared = await _lots(session, book, L1_DATE_TO, apply_ownership_share=True)
    whole = await _lots(session, book, L1_DATE_TO)

    assert (shared.lots, len(whole.lots)) == ([], 1)


@pytest.mark.asyncio
async def test_the_share_is_refused_where_it_is_not_read(session):
    """Only the lot summary reads the share today: an analysis that would read the whole pieces is refused, never mixed."""
    book = await seed_l1(session)

    with pytest.raises(ValueError, match="ownership share"):
        await _lots(session, book, L1_DATE_TO, analyses=(LotAnalysisType.LOT_SUMMARY, LotAnalysisType.VALUE_HISTORY), apply_ownership_share=True)
