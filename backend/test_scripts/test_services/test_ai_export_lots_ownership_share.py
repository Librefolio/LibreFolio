"""78 Q — the AI Export reads the lots at the user's share, as its positions, outside the broker page.

AI Export counts the brokers the user owns, each at the user's share (L10b, the domain note «the user's part»); its
positions did, its FIFO lots did not (``load_lots_results``, ``load_asset_lots``: the lots analysis read every broker
whole). Found by the consultant on the fake portfolio: Apple, 5.70 units in the positions, 19 in the lots, a broker owned
at 30%. The broker page keeps the whole broker for both (R11).

Ledger L1 of ``_scope_boundary_books.py`` with A and B owned at 50%: B holds 6 units of the asset, 3 of them the user's.
Rows are written into the test's session and rolled back. L1 opens one lot only, so FIFO and LIFO (EX-B1: every lot
table gives both) read it the same: each figure is asserted on both sides.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import BrokerUserAccess
from backend.app.db.session import get_async_engine
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.types import BrokerScopeSource, BuildScope, DetailLevel, Domain
from backend.app.services.ai_export.dependencies import BuildContext, build_bucket_plan_for_scope
from backend.test_scripts.test_services._scope_boundary_books import L1_DATE_TO, seed_l1

D = Decimal


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()


async def _book_at_half(session: AsyncSession):
    book = await seed_l1(session)
    await session.execute(update(BrokerUserAccess).where(BrokerUserAccess.user_id == book.owner.id).values(share_percentage=D("0.5")))
    await session.flush()
    return book


def _both(pair: dict) -> Decimal:
    """The value of a FIFO/LIFO pair (``{"fifo", "lifo"}``, an amount with its ``code`` too) whose sides must agree."""
    assert D(str(pair["fifo"])) == D(str(pair["lifo"])), pair
    return D(str(pair["fifo"]))


def _context(session: AsyncSession, scope: BuildScope) -> BuildContext:
    return BuildContext(build_component_registry(), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=session)


def _scope(book, domain: Domain, **extra) -> BuildScope:
    return BuildScope(
        request_id=f"78q-{domain.value}-{uuid4().hex}",
        user_id=book.owner.id,
        domain=domain,
        detail_level=DetailLevel.STANDARD,
        period_start=date(2025, 1, 1),
        period_end=L1_DATE_TO,
        target_currency="EUR",
        **extra,
    )


@pytest.mark.asyncio
async def test_portfolio_fifo_summary_counts_the_users_share(session):
    """The portfolio's FIFO summary: 3 units open, worth 450 (3 × 150), as the position — never the broker's 6."""
    book = await _book_at_half(session)
    owned = (book.broker_a.id, book.broker_b.id)
    scope = _scope(book, Domain.PORTFOLIO, broker_scope=owned, broker_scope_source=BrokerScopeSource.OWNED, owned_broker_ids=owned)

    envelope = await _context(session, scope).resolve("portfolio.fifo_summary", required=True)

    row = next(row for row in envelope.payload["assets"] if row["asset_id"] == book.asset.id)
    assert row["open_value"]["code"] == "EUR"
    assert (_both(row["open_quantity"]), _both(row["open_value"])) == (D("3"), D("450"))


@pytest.mark.asyncio
async def test_asset_lot_detail_counts_the_users_share(session):
    """The asset's lot detail: the lot opened for 5 units at 500, 3 open, 2 sold for 300."""
    book = await _book_at_half(session)
    owned = (book.broker_a.id, book.broker_b.id)
    scope = _scope(book, Domain.ASSET, asset_id=book.asset.id, broker_scope=owned, broker_scope_source=BrokerScopeSource.OWNED, owned_broker_ids=owned)

    envelope = await _context(session, scope).resolve("asset.lot_detail", required=True)

    (lot,) = envelope.payload["lots"]
    # original_* are common to both methods (plain decimals); the others are FIFO/LIFO pairs.
    observed = {key: D(str(lot[key])) if not isinstance(lot[key], dict) else _both(lot[key]) for key in ("original_quantity", "original_cost", "open_quantity", "realized_quantity", "cumulative_proceeds")}
    assert observed == {"original_quantity": D("5"), "original_cost": D("500"), "open_quantity": D("3"), "realized_quantity": D("2"), "cumulative_proceeds": D("300")}


@pytest.mark.asyncio
async def test_the_broker_page_keeps_the_whole_broker(session):
    """Guard (R11): from B's page the FIFO summary counts B whole, 6 units worth 900, as its positions do."""
    book = await _book_at_half(session)
    scope = _scope(book, Domain.BROKER, broker_scope=(book.broker_b.id,), broker_id=book.broker_b.id)

    envelope = await _context(session, scope).resolve("broker.fifo_summary", required=True)

    row = next(row for row in envelope.payload["assets"] if row["asset_id"] == book.asset.id)
    assert (_both(row["open_quantity"]), _both(row["open_value"])) == (D("6"), D("900"))
