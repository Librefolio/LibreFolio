"""EX-P7d of release 1.5 — the lots of many assets in one call: one read per kind of row, whatever the number of assets.

``LotsAnalysisService.get_assets_lots_analysis_methods`` reads the rows of every asset together, then builds each asset's
analysis from its own rows. Asked together or one by one, an asset answers the same bytes: nothing of an asset may reach
another one through the common reads. The book holds one asset per road those reads take: a transfer from a broker the
user does not see, a transfer still in transit on the last day, a split, an income of amount 0 with a linked cost, no
price, a short sale; and two rows that name a row of another asset. Rows are written into the test's session and rolled
back.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import event, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetEvent, AssetEventType, Broker, BrokerUserAccess, Transaction, TransactionType, User
from backend.app.db.session import get_async_engine
from backend.app.schemas.portfolio.lots import LotAnalysisType
from backend.app.services.financial_math.fifo.models import LotMatchingMethod
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.test_scripts.test_services._scope_boundary_books import add_prices, asset_row, link, new_asset, new_broker, new_user

D = Decimal
BUY, SELL, TRANSFER, ADJUSTMENT = TransactionType.BUY, TransactionType.SELL, TransactionType.TRANSFER, TransactionType.ADJUSTMENT
DIVIDEND, FEE = TransactionType.DIVIDEND, TransactionType.FEE
METHODS = [LotMatchingMethod.FIFO, LotMatchingMethod.LIFO]
_END = date(2025, 1, 20)
_LATE = date(2025, 1, 25)


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()


@dataclass(frozen=True)
class Book:
    owner: User
    broker_a: Broker
    broker_b: Broker
    #: By name, in the order of the book.
    assets: dict[str, Asset]

    @property
    def ids(self) -> list[int]:
        return [asset.id for asset in self.assets.values()]


async def _seed(session: AsyncSession) -> Book:
    """The user owns A at 60 % (short sales allowed) and B whole; broker C is somebody else's."""
    owner, other = await new_user(session, "owner"), await new_user(session, "other")
    broker_a, broker_b, broker_c = await new_broker(session, "A", owner), await new_broker(session, "B", owner), await new_broker(session, "C", other)
    broker_a.allow_asset_shorting = True
    await session.execute(update(BrokerUserAccess).where(BrokerUserAccess.broker_id == broker_a.id).values(share_percentage=D("0.6")))
    names = ("plain", "from_outside", "in_transit", "split", "zero_income", "no_price", "short", "names_another", "never_moved", "sold")
    assets = {name: await new_asset(session, name) for name in names}
    for index, (name, asset) in enumerate(assets.items()):
        if name != "no_price":
            # The first close comes before the first movement: it is the one the window starts from
            add_prices(session, asset, {date(2025, 1, 2): str(90 + index), date(2025, 1, 6): str(95 + index), date(2025, 1, 14): str(120 + index)})

    def row(name: str, tx_type: TransactionType, day: int, quantity: str, amount: str = "0", *, broker: Broker = broker_a, **extra) -> Transaction:
        return asset_row(broker, assets[name], tx_type, date(2025, 1, day), quantity, amount=amount, **extra)

    split_event = AssetEvent(asset_id=assets["split"].id, date=date(2025, 1, 12), type=AssetEventType.SPLIT, value=D("2"), currency="EUR")
    session.add(split_event)
    await session.flush()
    split_row = row("split", ADJUSTMENT, 12, "10")
    split_row.asset_event_id = split_event.id

    outside_out, outside_in = row("from_outside", TRANSFER, 9, "-7", broker=broker_c), row("from_outside", TRANSFER, 10, "7", cost="80")
    transit_out, transit_in = row("in_transit", TRANSFER, 15, "-6"), row("in_transit", TRANSFER, _LATE.day, "6", broker=broker_b, cost="100")
    dividend, dividend_fee = row("zero_income", DIVIDEND, 10, "0"), row("zero_income", FEE, 11, "0", "-3")
    # Two rows of one asset that name another asset's: a late departure of ``plain``, which ``plain`` alone would not read,
    # and the dividend of ``zero_income``, held before by both lots of ``sold``, of which the fee finds one open
    unnamed_leg = row("plain", TRANSFER, _LATE.day, "-1")
    stray_leg, stray_fee = row("names_another", TRANSFER, 13, "-2"), row("sold", FEE, 18, "0", "-5")
    session.add_all(
        [
            row("plain", BUY, 5, "10", "-1000"),
            row("plain", DIVIDEND, 8, "0", "12"),
            row("from_outside", BUY, 5, "3", "-300", broker=broker_b),
            outside_out,
            outside_in,
            row("in_transit", BUY, 5, "10", "-1000"),
            transit_out,
            transit_in,
            row("split", BUY, 5, "10", "-1000"),
            split_row,
            row("split", SELL, 16, "-5", "300"),
            row("zero_income", BUY, 5, "4", "-400"),
            dividend,
            dividend_fee,
            row("no_price", BUY, 7, "8", "-160"),
            row("short", SELL, 7, "-5", "500"),
            row("short", BUY, 15, "2", "-180"),
            unnamed_leg,
            row("names_another", BUY, 5, "9", "-900"),
            stray_leg,
            stray_fee,
            row("sold", BUY, 5, "10", "-1000"),
            row("sold", BUY, 8, "10", "-1100"),
            row("sold", SELL, 16, "-10", "1300"),
        ]
    )
    await session.flush()
    await link(session, outside_out, outside_in)
    await link(session, transit_out, transit_in)
    stray_leg.related_transaction_id = unnamed_leg.id
    dividend_fee.parent_transaction_id = stray_fee.parent_transaction_id = dividend.id
    await session.flush()
    return Book(owner=owner, broker_a=broker_a, broker_b=broker_b, assets=assets)


async def _lots(session: AsyncSession, book: Book, asset_ids: list[int], *, share: bool = True, **asked):
    """The analysis of the assets at the owner's share, which reads the lot summary only, or whole with every analysis."""
    request = {
        "user_id": book.owner.id,
        "broker_ids": None,
        "date_from": None,
        "date_to": _END,
        "target_currency": "EUR",
        "selected_lot_ids": None,
        "requested_analyses": [LotAnalysisType.LOT_SUMMARY] if share else list(LotAnalysisType),
        "matching_methods": METHODS,
        "apply_ownership_share": share,
    } | asked
    return await LotsAnalysisService(session).get_assets_lots_analysis_methods(asset_ids=asset_ids, **request)


async def _selects(call) -> list[str]:
    statements: list[str] = []

    def before_cursor_execute(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    engine = get_async_engine().sync_engine
    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        await call
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    return statements


@pytest.mark.asyncio
@pytest.mark.parametrize("share", [True, False], ids=["at the share", "whole"])
async def test_together_or_one_by_one_every_asset_answers_the_same(session, share):
    book = await _seed(session)

    together = await _lots(session, book, book.ids, share=share)
    alone = {asset_id: (await _lots(session, book, [asset_id], share=share))[asset_id] for asset_id in book.ids}

    assert list(together) == book.ids
    assert {name: together[asset.id].model_dump_json() for name, asset in book.assets.items()} == {name: alone[asset.id].model_dump_json() for name, asset in book.assets.items()}


@pytest.mark.asyncio
async def test_every_road_of_the_book_is_taken(session):
    """The preconditions of the comparison above: each asset shows what it is in the book for, at the owner's share."""
    book = await _seed(session)
    answers = await _lots(session, book, book.ids)
    fifo = {name: answers[asset.id].methods[LotMatchingMethod.FIFO] for name, asset in book.assets.items()}

    assert {name: sum((lot.open_quantity for lot in block.lots or []), D("0")) for name, block in fifo.items()} == {
        "plain": D("6"),  # 10 at 60 %
        "from_outside": D("7.2"),  # 7 received on A at 60 %, 3 on B
        "in_transit": D("6"),  # 6 of the 10 left A and did not arrive: still A's, at 60 %
        "split": D("9"),  # 20 after the split, less 5
        "zero_income": D("2.4"),
        "no_price": D("4.8"),
        "short": D("1.8"),  # 5 sold short, 2 bought back
        "names_another": D("0"),  # its replay refuses a leg that names another asset's
        "never_moved": D("0"),
        "sold": D("6"),
    }
    assert [lot.original_cost for lot in fifo["no_price"].lots] == [D("96")]
    assert [lot.allocated_fees for lot in fifo["sold"].lots] == [D("0"), D("3")], "the parent is not among this asset's rows: the fee goes to the lot still open"
    assert sum((lot.allocated_fees for lot in fifo["zero_income"].lots), D("0")) == D("1.8"), "the fee of a dividend of 0 is on the lots that earned it"


@pytest.mark.asyncio
async def test_ten_assets_ask_as_many_reads_as_three(session):
    """Every amount is in the target currency, so no rate is read: only the rows are. The three hold a
    split, a transfer and a linked cost, so every kind of read is made for them too."""
    book = await _seed(session)
    three = [book.assets[name].id for name in ("split", "in_transit", "sold")]

    for_three = await _selects(_lots(session, book, three))
    for_ten = await _selects(_lots(session, book, book.ids))

    assert len(book.ids) == 10
    assert len(for_ten) == len(for_three), "\n".join(for_ten)


@pytest.mark.asyncio
async def test_a_missing_asset_among_others_is_refused_by_name(session):
    book = await _seed(session)
    missing = (await session.execute(select(func.max(Asset.id)))).scalar_one() + 1000

    with pytest.raises(ValueError, match=f"^Asset {missing} not found$"):
        await _lots(session, book, [*book.ids, missing])
    with pytest.raises(ValueError, match=f"^Asset {missing} not found$"):
        await _lots(session, book, [missing])


@pytest.mark.asyncio
async def test_no_movement_and_no_visible_broker_keep_their_empty_answers(session):
    """An asset nobody moved answers empty with the scope's brokers; a user who sees no broker, empty without any."""
    book = await _seed(session)
    stranger = await new_user(session, "stranger")
    asset_id = book.assets["never_moved"].id

    unmoved = (await _lots(session, book, book.ids))[asset_id]
    unseen = await _lots(session, book, book.ids, user_id=stranger.id)

    assert unmoved.calculation_metadata.broker_ids == sorted([book.broker_a.id, book.broker_b.id])
    assert list(unseen) == book.ids
    assert all(answer.calculation_metadata.broker_ids == [] for answer in unseen.values())
    assert not any(block.lots for answer in [unmoved, *unseen.values()] for block in answer.methods.values())
