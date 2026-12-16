"""EX-B1 (J-10, release 1.5): every lot table of the AI Export gives FIFO and LIFO side by side.

The example of the plan (`05_aiExport/studio-EX.md` §3), one EUR broker, read over the period 1 Jul – 31 Dec 2025:

- ETF-A: BUY 10 at 100 on 10 Jan, BUY 10 at 120 on 10 Mar, SELL 10 at 130 on 10 Jun (quoted 135 at the end).
  FIFO sells the January lot (realized 300, the March lot stays open at a cost of 1 200); LIFO sells the March lot
  (realized 100, the January lot stays open at a cost of 1 000). Each lot closed before the period in ONE method only,
  so both stay in the export.
- ETF-B: BUY 8 at 50 on 5 Feb, never sold: the two methods give the same lot.
- ETF-C: BUY 5 on 1 Feb, SELL 5 on 1 Apr: its one lot closed before the period in BOTH methods, so it stays out.

One row per lot, identified by the purchase that opened it; the fields a method cannot change once (opening date,
price, quantity and cost), the others as a pair `{"fifo": …, "lifo": …}`; `matching_methods` names both. The subject is
the real lots analysis the components read, over rows of the test's own, written into the session and rolled back.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import TransactionType
from backend.app.db.session import get_async_engine
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.types import BuildScope, DetailLevel, Domain
from backend.app.services.ai_export.dependencies import BuildContext, build_bucket_plan_for_scope
from backend.test_scripts.test_services._scope_boundary_books import add_prices, asset_row, new_asset, new_broker, new_user

D = Decimal
PERIOD_START = date(2025, 7, 1)
PERIOD_END = date(2025, 12, 31)


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()


@pytest_asyncio.fixture
async def book(session):
    owner = await new_user(session, "lotmethods")
    broker = await new_broker(session, "lot methods", owner)
    etf_a = await new_asset(session, "ETF-A")
    etf_b = await new_asset(session, "ETF-B")
    etf_c = await new_asset(session, "ETF-C")
    add_prices(session, etf_a, {date(2025, 1, 10): "100", date(2025, 3, 10): "120", date(2025, 6, 10): "130", PERIOD_END: "135"})
    add_prices(session, etf_b, {date(2025, 2, 5): "50", PERIOD_END: "55"})
    add_prices(session, etf_c, {date(2025, 2, 1): "100", date(2025, 4, 1): "110", PERIOD_END: "110"})
    session.add_all(
        [
            asset_row(broker, etf_a, TransactionType.BUY, date(2025, 1, 10), "10", amount="-1000"),
            asset_row(broker, etf_a, TransactionType.BUY, date(2025, 3, 10), "10", amount="-1200"),
            asset_row(broker, etf_a, TransactionType.SELL, date(2025, 6, 10), "-10", amount="1300"),
            asset_row(broker, etf_b, TransactionType.BUY, date(2025, 2, 5), "8", amount="-400"),
            asset_row(broker, etf_c, TransactionType.BUY, date(2025, 2, 1), "5", amount="-500"),
            asset_row(broker, etf_c, TransactionType.SELL, date(2025, 4, 1), "-5", amount="550"),
        ]
    )
    await session.flush()
    return {"owner": owner, "broker": broker, "etf_a": etf_a, "etf_b": etf_b, "etf_c": etf_c}


def _context(session: AsyncSession, book: dict, domain: Domain, **extra: object) -> BuildContext:
    broker_id = book["broker"].id
    scope = BuildScope(
        request_id=f"ex-b1-{uuid4().hex}",
        user_id=book["owner"].id,
        domain=domain,
        detail_level=DetailLevel.STANDARD,
        period_start=PERIOD_START,
        period_end=PERIOD_END,
        target_currency="EUR",
        broker_scope=(broker_id,),
        **extra,
    )
    return BuildContext(build_component_registry(), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=session)


def _amount(value: object) -> Decimal | None:
    """A common amount, `{code, amount}` in the multi-asset components."""
    if value is None:
        return None
    if isinstance(value, dict):
        assert value["code"] == "EUR", value
        return D(str(value["amount"]))
    return D(str(value))


def _pair(row: dict, field: str, *, money: bool = False) -> tuple[object, object]:
    """A FIFO/LIFO pair; in the multi-asset components an amount names its currency once, `{code, fifo, lifo}`."""
    pair = row[field]
    assert set(pair) - {"code"} == {"fifo", "lifo"}, (field, pair)
    if "code" in pair:
        assert money and pair["code"] == "EUR", (field, pair)
    return tuple(None if pair[side] is None else D(str(pair[side])) for side in ("fifo", "lifo"))


def _lot_view(row: dict) -> dict:
    return {
        "opening_date": row["opening_date"],
        "original_quantity": D(str(row["original_quantity"])),
        "open_quantity": _pair(row, "open_quantity"),
        "realized_pnl": _pair(row, "realized_pnl", money=True),
    }


EXPECTED_LOTS = {
    # ETF-A, January lot: sold by FIFO, kept by LIFO
    ("etf_a", "2025-01-10"): {"opening_date": "2025-01-10", "original_quantity": D("10"), "open_quantity": (D("0"), D("10")), "realized_pnl": (D("300"), D("0"))},
    # ETF-A, March lot: kept by FIFO, sold by LIFO
    ("etf_a", "2025-03-10"): {"opening_date": "2025-03-10", "original_quantity": D("10"), "open_quantity": (D("10"), D("0")), "realized_pnl": (D("0"), D("100"))},
    # ETF-B: no outflow, the same lot in both methods
    ("etf_b", "2025-02-05"): {"opening_date": "2025-02-05", "original_quantity": D("8"), "open_quantity": (D("8"), D("8")), "realized_pnl": (D("0"), D("0"))},
}


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", [Domain.PORTFOLIO, Domain.BROKER], ids=["portfolio", "broker"])
async def test_lot_table_pairs_fifo_and_lifo_per_lot(session, book, domain):
    extra = {"broker_id": book["broker"].id} if domain is Domain.BROKER else {}
    context = _context(session, book, domain, **extra)
    payload = (await context.resolve(f"{domain.value}.fifo_lots", required=True)).payload

    asset_key = {book[key].id: key for key in ("etf_a", "etf_b", "etf_c")}
    observed = {(asset_key[row["asset_id"]], row["opening_date"]): _lot_view(row) for row in payload["lots"] if row["asset_id"] in asset_key}

    assert payload["matching_methods"] == ["FIFO", "LIFO"]
    # ETF-C's lot closed before the period in both methods: out. ETF-A's two lots each closed before it in one method only: in.
    assert observed == EXPECTED_LOTS
    # One row per lot, the same reference in both methods.
    refs = [row["lot_ref"] for row in payload["lots"]]
    assert len(refs) == len(set(refs))


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", [Domain.PORTFOLIO, Domain.BROKER], ids=["portfolio", "broker"])
async def test_lot_summary_pairs_realized_and_residual_cost(session, book, domain):
    extra = {"broker_id": book["broker"].id} if domain is Domain.BROKER else {}
    context = _context(session, book, domain, **extra)
    payload = (await context.resolve(f"{domain.value}.fifo_summary", required=True)).payload

    rows = {row["asset_id"]: row for row in payload["assets"]}
    etf_a = rows[book["etf_a"].id]
    assert payload["matching_methods"] == ["FIFO", "LIFO"]
    assert _pair(etf_a, "realized_pnl", money=True) == (D("300"), D("100"))
    assert _pair(etf_a, "residual_cost_basis", money=True) == (D("1200"), D("1000"))
    # The fields a method cannot change are given once.
    assert D(str(etf_a["original_quantity"])) == D("20")
    assert _amount(etf_a["original_cost"]) == D("2200")
    assert book["etf_c"].id not in rows


@pytest.mark.asyncio
async def test_asset_lot_detail_pairs_fifo_and_lifo(session, book):
    context = _context(session, book, Domain.ASSET, asset_id=book["etf_a"].id)
    payload = (await context.resolve("asset.lot_detail", required=True)).payload

    observed = {row["opening_date"]: _lot_view(row) for row in payload["lots"]}
    assert payload["matching_methods"] == ["FIFO", "LIFO"]
    assert observed == {key[1]: value for key, value in EXPECTED_LOTS.items() if key[0] == "etf_a"}
