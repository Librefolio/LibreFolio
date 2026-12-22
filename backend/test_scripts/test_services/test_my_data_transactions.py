"""
«Download my data»: a broker's ``transactions.csv`` imports back as it was (lot PV-X1, release 1.5).

The profile's ZIP holds one ``transactions.csv`` for each broker the user sees, in the columns of the Generic CSV plugin
(``services/my_data/transactions_csv.py``). A file nobody can import back is no copy of one's data, so the contract is the
round trip itself: ledger -> file -> the real plugin -> the real batch, in an empty broker -> the same transactions.

What may differ, and nothing else (``Row`` and ``expected_row`` state it):

- the two tags the plugin puts on every row it reads, ``import`` and ``csv``;
- a TRANSFER is two ADJUSTMENT rows and a CASH_TRANSFER a WITHDRAWAL and a DEPOSIT, each in its own broker's file: one file
  is one broker, and the user links them again with the suggestions;
- the link to an asset event;
- the spaces around a text and its line endings (``\\r\\n`` reads back ``\\n``), as the plugin does with every file.

``TestRoundTrip`` writes in this lane's database inside one session that is rolled back: every row is its own, none is
committed. The other classes are pure: rows in memory, the file read by ``csv.DictReader`` or by the plugin.
"""

import csv
import io
import sys
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

import pytest
import pytest_asyncio

from backend.app.config import PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

# Before any app module that reads DATABASE_URL: this lane's test database.
from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, Broker, Transaction, TransactionType
from backend.app.db.session import get_async_engine
from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers.broker_generic_csv.plugin import _ORDER_FORMATS, BASE_TAGS, DAY_FIRST, HEADER_MAPPINGS, parse_date
from backend.app.services.my_data.transactions_csv import TRANSACTION_COLUMNS, transaction_csv
from backend.app.services.transactions.transaction_service import TransactionService
from backend.app.utils.datetime_utils import utcnow

DAY = date(2025, 3, 4)  # reads as two different days in day-first and month-first, when it is not ISO

#: Texts a CSV, a spreadsheet or the delimiter sniffer could get wrong. Each must come back character by character.
HOSTILE_TEXTS = (
    "=1+1",
    "-2+3 note",
    "@SUM(A1)",
    "+cmd|' /C calc'!A0",
    "'=already quoted",
    "''=twice",
    "'plain apostrophe",
    "'90s rock 'n'-roll",
    "one; two, three",
    'she said "sell"; I did not',
    "first line\nsecond line",
    "a\tb",
    "\t=tabbed",
    "-1.5",
    "è già così — 株式 🚀",
    ",,,,,,,,,,,,",
    '"',
)


# ============================================================================
# READING THE FILE
# ============================================================================


def read_rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=";"))


def parse(tmp_path: Path, text: str, broker_id: int = 1) -> BRIMParseOutput:
    """The file through the real plugin, written to the disk byte by byte as the ZIP holds it."""
    path = tmp_path / f"{uuid.uuid4().hex}.csv"
    path.write_bytes(text.encode("utf-8"))
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance("broker_generic_csv")
    assert plugin is not None
    assert plugin.can_parse(path)
    return plugin.parse(path, broker_id)


def exported(transactions: list[Transaction], assets: dict[int, Asset]) -> str:
    return "".join(transaction_csv(transactions, assets))


# ============================================================================
# THE ROUND TRIP, THROUGH THE DATABASE
# ============================================================================


@dataclass(frozen=True)
class Row:
    """What a transaction is to its owner, without ids. ``parent`` and ``partner`` are the rows it is linked to, by what they are."""

    type: str
    date: date
    asset: Optional[str]
    quantity: Decimal
    amount: Decimal
    currency: Optional[str]
    description: Optional[str]
    tags: frozenset[str]
    cost: Optional[Decimal]
    cost_currency: Optional[str]
    parent: Optional[tuple]
    partner: Optional[tuple]


def _identity(tx: Transaction) -> tuple:
    return (tx.type.value, tx.date, tx.quantity, tx.amount, tx.description)


async def ledger(session: AsyncSession, broker_id: int, names: dict[int, str]) -> Counter[Row]:
    """The broker's transactions as ``Row``; the plugin's own tags left out."""
    rows = list((await session.execute(select(Transaction).where(Transaction.broker_id == broker_id))).scalars())
    by_id = {tx.id: tx for tx in rows}
    return Counter(
        Row(
            type=tx.type.value,
            date=tx.date,
            asset=names[tx.asset_id] if tx.asset_id is not None else None,
            quantity=tx.quantity,
            amount=tx.amount,
            currency=tx.currency,
            description=tx.description,
            tags=frozenset(tag for tag in (tx.tags or "").split(",") if tag) - set(BASE_TAGS),
            cost=tx.cost_basis_override,
            cost_currency=tx.cost_basis_currency,
            parent=_identity(by_id[tx.parent_transaction_id]) if tx.parent_transaction_id in by_id else None,
            partner=_identity(by_id[tx.related_transaction_id]) if tx.related_transaction_id in by_id else None,
        )
        for tx in rows
    )


@dataclass
class World:
    session: AsyncSession
    marker: str
    home: int
    other: int
    empty: int
    assets: dict[int, Asset]

    @property
    def names(self) -> dict[int, str]:
        return {asset_id: asset.display_name for asset_id, asset in self.assets.items()}

    async def commit(self, creates: list[dict]) -> None:
        """The batch of ``POST /transactions/commit``, in this session; every create must be accepted."""
        response = await TransactionService(self.session).execute_batch(creates_raw=creates, updates_raw=[], deletes=[], commit=True)
        assert response.committed, [(issue.index, issue.code, issue.error) for issue in response.issues]
        await self.session.flush()

    async def file_of(self, broker_id: int) -> str:
        rows = list((await self.session.execute(select(Transaction).where(Transaction.broker_id == broker_id).order_by(Transaction.date, Transaction.id))).scalars())
        return exported(rows, self.assets)

    async def import_into(self, broker_id: int, tmp_path: Path, text: str) -> BRIMParseOutput:
        """What the import wizard does with a clean file: parse, map each extracted asset, commit."""
        out = parse(tmp_path, text, broker_id)
        assert [(notice.code, notice.context) for notice in out.warnings] == []
        assert out.validation_issues == []
        assert out.field_todos == []
        mapped: dict[int, int] = {}
        for fake_id, info in out.extracted_assets.items():
            found = [asset_id for asset_id, asset in self.assets.items() if asset.display_name == info.extracted_name]
            assert len(found) == 1, info
            mapped[fake_id] = found[0]
        assert len(set(mapped.values())) == len(mapped), "two assets of the file are one asset for the plugin, or one is two"
        creates = [tx.model_dump(mode="json", exclude_none=True) for tx in out.transactions]
        for create in creates:
            if "asset_id" in create:
                create["asset_id"] = mapped[create["asset_id"]]
        await self.commit(creates)
        return out


@pytest_asyncio.fixture
async def world():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        marker = uuid.uuid4().hex[:10]
        now = utcnow()
        brokers = [Broker(name=f"my-data {marker} {role}", allow_cash_overdraft=True, allow_asset_shorting=True, created_at=now, updated_at=now) for role in ("home", "other", "empty")]
        # Two listings of one ISIN, two assets of one ticker, one known only by its name: the plugin tells them apart by what the file writes.
        assets = [
            Asset(display_name=f"World ETF Milan {marker}", currency="EUR", identifier_isin="IE00B4L5Y983", identifier_ticker=f"SWDA{marker[:4]}"),
            Asset(display_name=f"World ETF London {marker}", currency="USD", identifier_isin="IE00B4L5Y983", identifier_ticker=f"IWDA{marker[:4]}"),
            Asset(display_name=f"Coin A {marker}", currency="USD", identifier_ticker=f"cn{marker[:4]}"),
            Asset(display_name=f"Coin B {marker}", currency="USD", identifier_ticker=f"CN{marker[:4]}"),
            Asset(display_name=f"=Loan; «10%», {marker}", currency="EUR"),
        ]
        session.add_all([*brokers, *assets])
        await session.flush()
        yield World(session, marker, brokers[0].id, brokers[1].id, brokers[2].id, {asset.id: asset for asset in assets})
        await session.rollback()


def item(broker_id: int, tx_type: str, *, amount: Optional[str] = None, code: str = "EUR", cost: Optional[tuple[str, str]] = None, **fields: Any) -> dict:
    create: dict[str, Any] = {"broker_id": broker_id, "type": tx_type, "date": DAY.isoformat(), **fields}
    if amount is not None:
        create["cash"] = {"code": code, "amount": amount}
    if cost is not None:
        create |= {"cost_basis_override": {"code": cost[1], "amount": cost[0]}, "cost_basis_mode": "manual"}
    return create


def every_type(world: World) -> list[dict]:
    """At least one row of every type at ``home``, and the other half of the pairs at ``other``."""
    home, other = world.home, world.other
    milan, london, coin_a, coin_b, loan = world.assets
    fx, fx_same_day, move_out, move_in, cash_out, cash_in = (str(uuid.uuid4()) for _ in range(6))
    creates = [
        item(home, "DEPOSIT", amount="100000", description="first; deposit", tags=["salary", "=2+2", "with space"]),
        item(home, "DEPOSIT", amount="0.01", code="USD"),
        item(home, "WITHDRAWAL", amount="-1.234"),
        item(home, "BUY", asset_id=milan, quantity="10", amount="-1234.56", ref="b1", description="buy"),
        item(home, "FEE", asset_id=milan, amount="-1.5", parent_ref="b1", description="fee of the buy"),
        item(home, "TAX", asset_id=milan, amount="-0.0000001", parent_ref="b1"),
        # Twice the same day, the same trade: the file must not link a charge to its twin, nor make them one.
        item(home, "BUY", asset_id=milan, quantity="10", amount="-1234.56", description="buy"),
        item(home, "BUY", asset_id=london, quantity="1.234", amount="-99.999999", code="USD"),
        item(home, "BUY", asset_id=coin_a, quantity="0.000000000000012345", amount="-1", code="USD"),
        item(home, "BUY", asset_id=coin_b, quantity="123456789012345", amount="-1", code="USD"),
        item(home, "SELL", asset_id=milan, quantity="-3", amount="400", ref="s1"),
        item(home, "TAX", asset_id=milan, amount="-26", parent_ref="s1"),
        item(home, "DIVIDEND", asset_id=london, amount="12.5", code="USD", ref="d1"),
        item(home, "TAX", asset_id=london, amount="-3.25", code="USD", parent_ref="d1"),
        item(home, "INTEREST", asset_id=loan, amount="7"),
        item(home, "INTEREST", amount="0.5"),
        item(home, "FEE", amount="-5", description="custody"),
        item(home, "TAX", amount="-34.2", description="stamp duty"),
        item(home, "FX_CONVERSION", amount="-100", link_uuid=fx),
        item(home, "FX_CONVERSION", amount="108.123456", code="USD", link_uuid=fx),
        item(home, "FX_CONVERSION", amount="-100", link_uuid=fx_same_day),
        item(home, "FX_CONVERSION", amount="108.2", code="USD", link_uuid=fx_same_day),
        item(home, "ADJUSTMENT", asset_id=milan, quantity="2", cost=("41.123456789012", "USD")),
        item(home, "ADJUSTMENT", asset_id=milan, quantity="5", cost=("0", "EUR"), description="a gift"),
        item(home, "ADJUSTMENT", asset_id=milan, quantity="-1"),
        item(home, "REWARD", asset_id=coin_a, quantity="0.5", cost=("1.75", "EUR"), ref="w1"),
        item(home, "TAX", asset_id=coin_a, amount="-0.2", parent_ref="w1"),
        item(home, "REWARD", asset_id=coin_a, quantity="0.25", cost=("0", "EUR")),
        item(home, "TRANSFER", asset_id=milan, quantity="-4", link_uuid=move_out),
        item(other, "TRANSFER", asset_id=milan, quantity="4", link_uuid=move_out, cost=("55.5", "EUR")),
        item(other, "TRANSFER", asset_id=loan, quantity="-7", link_uuid=move_in),
        item(home, "TRANSFER", asset_id=loan, quantity="7", link_uuid=move_in, cost=("1.000001", "EUR")),
        item(home, "CASH_TRANSFER", amount="-250", link_uuid=cash_out),
        item(other, "CASH_TRANSFER", amount="250", link_uuid=cash_out),
        item(other, "CASH_TRANSFER", amount="-10", link_uuid=cash_in),
        item(home, "CASH_TRANSFER", amount="10", link_uuid=cash_in),
    ]
    creates.extend(item(home, "DEPOSIT", amount=str(1000 + index), description=text) for index, text in enumerate(HOSTILE_TEXTS))
    return creates


def expected_row(row: Row) -> Row:
    """The allowed differences of the types (module docstring): a half of a pair between two brokers comes back single."""
    if row.type == "TRANSFER":
        single = "ADJUSTMENT"
    elif row.type == "CASH_TRANSFER":
        single = "WITHDRAWAL" if row.amount < 0 else "DEPOSIT"
    else:
        return row
    return Row(**{**row.__dict__, "type": single, "partner": None})


class TestRoundTrip:
    @pytest.mark.asyncio
    async def test_every_type_comes_back_the_same(self, world, tmp_path):
        creates = every_type(world)
        at_home = {create["type"] for create in creates if create["broker_id"] == world.home}
        assert at_home == {tx_type.value for tx_type in TransactionType}, "a type of the ledger is missing from this test"
        await world.commit(creates)

        before = await ledger(world.session, world.home, world.names)
        await world.import_into(world.empty, tmp_path, await world.file_of(world.home))
        after = await ledger(world.session, world.empty, world.names)

        expected = Counter({expected_row(row): count for row, count in before.items()})
        assert after - expected == Counter()
        assert expected - after == Counter()

    @pytest.mark.asyncio
    async def test_the_other_broker_of_the_pairs_comes_back_too(self, world, tmp_path):
        await world.commit(every_type(world))
        before = await ledger(world.session, world.other, world.names)
        assert before
        await world.import_into(world.empty, tmp_path, await world.file_of(world.other))
        after = await ledger(world.session, world.empty, world.names)
        assert after == Counter({expected_row(row): count for row, count in before.items()})

    @pytest.mark.asyncio
    async def test_a_second_trip_changes_nothing(self, world, tmp_path):
        """The file of the imported broker is the first file, but for the plugin's two tags: a copy of a copy loses nothing."""
        await world.commit(every_type(world))
        first = read_rows(await world.file_of(world.home))
        await world.import_into(world.empty, tmp_path, await world.file_of(world.home))
        second = read_rows(await world.file_of(world.empty))

        def content(rows: list[dict[str, str]]) -> Counter:
            skipped = ("tags", "ref", "parent_ref", "link")
            return Counter(tuple(value for column, value in row.items() if column not in skipped) for row in rows)

        assert content(second) == content(first)


# ============================================================================
# THE FILE ITSELF
# ============================================================================


def tx(tx_id: int, tx_type: TransactionType, **fields: Any) -> Transaction:
    values: dict[str, Any] = {"broker_id": 1, "date": DAY, "quantity": Decimal("0"), "amount": Decimal("0"), **fields}
    return Transaction(id=tx_id, type=tx_type, **values)


def asset(asset_id: int, name: str, **fields: Any) -> Asset:
    return Asset(id=asset_id, display_name=name, currency="EUR", **fields)


class TestTheFile:
    def test_the_columns_are_the_plugins_own(self, tmp_path):
        """Every column is one the plugin reads under its own name; ``fee`` and ``tax`` are never written (a charge is a row)."""
        assert set(TRANSACTION_COLUMNS) <= set(HEADER_MAPPINGS)
        assert not {"fee", "tax", "asset"} & set(TRANSACTION_COLUMNS)
        text = exported([], {})
        assert next(csv.reader(io.StringIO(text), delimiter=";")) == list(TRANSACTION_COLUMNS)

    def test_numbers_are_plain(self):
        """No exponent, no thousands, a decimal point, every stored digit; nothing where there is nothing."""
        rows = read_rows(
            exported(
                [
                    tx(1, TransactionType.ADJUSTMENT, asset_id=1, quantity=Decimal("1E-7"), cost_basis_override=Decimal("0.000000"), cost_basis_currency="EUR"),
                    tx(2, TransactionType.ADJUSTMENT, asset_id=1, quantity=Decimal("1.5E+8")),
                    tx(3, TransactionType.DEPOSIT, amount=Decimal("1.234000"), currency="EUR"),
                    tx(4, TransactionType.DEPOSIT, amount=Decimal("0.123456789012345678"), currency="EUR"),
                ],
                {1: asset(1, "A")},
            )
        )
        assert [row["quantity"] for row in rows] == ["0.0000001", "150000000", "", ""]
        assert [row["amount"] for row in rows] == ["", "", "1.234", "0.123456789012345678"]
        assert [(row["cost_basis"], row["cost_basis_currency"], row["cost_basis_mode"]) for row in rows] == [("0", "EUR", "manual"), ("", "", ""), ("", "", ""), ("", "", "")]

    def test_a_cost_is_written_only_where_the_import_takes_it(self):
        """The giving half of a move may hold a saved cost, and its ADJUSTMENT may not: written, the plugin would refuse the row."""
        rows = read_rows(
            exported(
                [
                    tx(1, TransactionType.TRANSFER, asset_id=1, quantity=Decimal("-2"), cost_basis_override=Decimal("9"), cost_basis_currency="EUR", related_transaction_id=99),
                    tx(2, TransactionType.TRANSFER, asset_id=1, quantity=Decimal("2"), cost_basis_override=Decimal("9"), cost_basis_currency="EUR", related_transaction_id=98),
                    tx(3, TransactionType.TRANSFER, asset_id=1, quantity=Decimal("2"), related_transaction_id=97),
                ],
                {1: asset(1, "A")},
            )
        )
        assert [(row["type"], row["cost_basis"], row["cost_basis_mode"]) for row in rows] == [("ADJUSTMENT", "", ""), ("ADJUSTMENT", "9", "manual"), ("ADJUSTMENT", "", "")]

    def test_a_leg_left_alone_is_a_single_row(self, tmp_path):
        """An FX_CONVERSION without its other leg in this file is refused by the plugin: it leaves as money out or money in."""
        text = exported(
            [
                tx(1, TransactionType.FX_CONVERSION, amount=Decimal("-10"), currency="EUR", related_transaction_id=77),
                tx(2, TransactionType.FX_CONVERSION, amount=Decimal("11"), currency="USD"),
                tx(3, TransactionType.CASH_TRANSFER, amount=Decimal("-5"), currency="EUR"),
            ],
            {},
        )
        assert [(row["type"], row["link"]) for row in read_rows(text)] == [("WITHDRAWAL", ""), ("DEPOSIT", ""), ("WITHDRAWAL", "")]
        assert parse(tmp_path, text).warnings == []

    def test_a_charge_whose_parent_is_not_in_the_file_is_free(self, tmp_path):
        text = exported([tx(1, TransactionType.FEE, amount=Decimal("-1"), currency="EUR", parent_transaction_id=500)], {})
        assert [(row["ref"], row["parent_ref"]) for row in read_rows(text)] == [("", "")]
        assert parse(tmp_path, text).warnings == []

    def test_a_charge_may_come_before_its_operation(self, tmp_path):
        text = exported(
            [
                tx(1, TransactionType.FEE, asset_id=1, amount=Decimal("-1"), currency="EUR", parent_transaction_id=2),
                tx(2, TransactionType.BUY, asset_id=1, quantity=Decimal("1"), amount=Decimal("-9"), currency="EUR"),
            ],
            {1: asset(1, "A")},
        )
        out = parse(tmp_path, text)
        assert out.warnings == []
        assert out.transactions[0].parent_ref == out.transactions[1].ref is not None

    def test_every_row_of_an_asset_names_it_the_same_way(self, tmp_path):
        """The plugin takes an asset by ISIN, else symbol, else name, whatever the case: a code two assets share stays to the first."""
        assets = {
            1: asset(1, "Milan", identifier_isin="IE00B4L5Y983", identifier_ticker="SWDA"),
            2: asset(2, "London", identifier_isin="IE00B4L5Y983", identifier_ticker="IWDA"),
            3: asset(3, "Paris", identifier_isin="IE00B4L5Y983", identifier_ticker="iwda"),
            4: asset(4, " Milan"),
            5: asset(5, "Milan "),
        }
        rows = [tx(index, TransactionType.ADJUSTMENT, asset_id=1 + index % 5, quantity=Decimal("-1")) for index in range(10)]
        text = exported(rows, assets)
        written = {}
        for row, source in zip(read_rows(text), rows, strict=True):
            identity = (row["asset_isin"], row["asset_symbol"], row["asset_name"])
            assert written.setdefault(source.asset_id, identity) == identity
        out = parse(tmp_path, text)
        assert len(out.extracted_assets) == 5
        assert [out.transactions[index].asset_id == out.transactions[index + 5].asset_id for index in range(5)] == [True] * 5

    @pytest.mark.parametrize("order", [DAY_FIRST, *_ORDER_FORMATS])
    def test_the_dates_read_in_every_date_format_setting(self, order):
        """The file has ISO dates, and the user's own date format for the Generic CSV never reads them otherwise."""
        written = read_rows(exported([tx(1, TransactionType.DEPOSIT, amount=Decimal("1"), currency="EUR")], {}))[0]["date"]
        assert written == "2025-03-04"
        assert parse_date(written, order) == DAY

    @pytest.mark.parametrize("text", HOSTILE_TEXTS)
    def test_a_file_of_one_hostile_text_is_still_read(self, tmp_path, text):
        """The delimiter is guessed on the first lines: with one row, a description full of commas could pass for the delimiter."""
        out = parse(tmp_path, exported([tx(1, TransactionType.DEPOSIT, amount=Decimal("1"), currency="EUR", description=text)], {}))
        assert [transaction.description for transaction in out.transactions] == [text]


class TestTheApostrophe:
    """The export puts one apostrophe before a text a spreadsheet would run; the plugin takes exactly one away."""

    @pytest.mark.parametrize(
        ("cell", "read"),
        [
            ("'=1+1", "=1+1"),
            ("''=1+1", "'=1+1"),
            ("'@a", "@a"),
            ("'-x", "-x"),
            ("'+x", "+x"),
            ("'\tx", "\tx"),
            ("'hello", "'hello"),
            ("'90s rock 'n'-roll", "'90s rock 'n'-roll"),
            ("'hello '=1", "'hello '=1"),
            ("=1+1", "=1+1"),
            ("''", "''"),
            ("it's = that", "it's = that"),
        ],
    )
    def test_exactly_one_is_removed(self, tmp_path, cell, read):
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_ALL)
        writer.writerows([["date", "type", "amount", "currency", "description", "asset_name", "tags"], ["2025-03-04", "INTEREST", "1", "EUR", cell, cell, cell]])
        out = parse(tmp_path, buffer.getvalue())
        [transaction] = out.transactions
        assert transaction.description == read
        assert out.extracted_assets[transaction.asset_id].extracted_name == read
        assert read.strip() in (transaction.tags or [])
