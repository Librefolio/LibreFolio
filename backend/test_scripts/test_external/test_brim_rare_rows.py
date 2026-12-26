"""
Test Suite: the ``*-rare-rows.csv`` samples of Bitvavo, CoinTracking, Delta, Rabobank and Saxo

The first sample of these five beta plugins holds the everyday rows of an export. The second one, ``<broker>-rare-rows.csv``, holds
the rows a user meets once in a while: an operation written with its short name, a row of empty cells, a trade whose event
cannot be read, a fee in another money, a row the plugin does not import. Every value is invented, on the columns of the first
sample.

What is pinned, per file: every transaction the plugin makes (type, day, asset, quantity, cash), in the order of the file;
which charge names which operation; every row left out, with its line and its reason; the other notices. A row that is in none
of these is a row the plugin passes over in silence: ``silent`` names them, and only a row without a single value may be there.

The tests over every sample (``test_brim_providers.py``: detection, valid rows, links, idempotence; ``test_brim_detection.py``;
``test_brim_values_rounded.py``) read these files too.

Not here: a cash figure whose sign its type does not explain. The plugins leave the row out (question 8, 15/12/2026:
``test_brim_bitvavo.py``, ``test_brim_rabobank.py``, ``test_brim_saxo.py``); these samples hold no such row.

No server, no database, no network.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

SAMPLE_DIR = SampleDir()
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7

#: A transaction: (type, day, asset, quantity, cash amount, cash currency); the asset by its ISIN, else by its symbol.
Shape = Tuple[str, str, Optional[str], Decimal, Optional[Decimal], Optional[str]]


def _tx(kind: str, day: str, asset: Optional[str], quantity: str, cash: Optional[str] = None, currency: Optional[str] = None) -> Shape:
    return (kind, day, asset, Decimal(quantity), None if cash is None else Decimal(cash), currency)


@dataclass(frozen=True)
class RareRows:
    """What one sample gives. ``not_recognized`` and ``unreadable``: line of the file → reason. ``other_codes``: the notices that list no row left out."""

    code: str
    delimiter: str
    transactions: List[Shape]
    linked: List[Tuple[RowKey, RowKey]] = field(default_factory=list)
    free: List[RowKey] = field(default_factory=list)
    not_recognized: Dict[int, str] = field(default_factory=dict)
    unreadable: Dict[int, str] = field(default_factory=dict)
    silent: Tuple[int, ...] = ()
    other_codes: Tuple[str, ...] = ()

    @property
    def sample(self) -> str:
        return f"{self.code.removeprefix('broker_')}-rare-rows.csv"


SYNTHETIC_FUND = "NL0000000001"
SYNTHETIC_ETF = "IE0000000001"

SAMPLES: Tuple[RareRows, ...] = (
    RareRows(
        code="broker_bitvavo",
        delimiter=",",
        transactions=[
            _tx("ADJUSTMENT", "2025-04-07", "ADA", "-0.35"),  # staking units taken back
            _tx("SELL", "2025-04-06", "ETH", "-0.00001", "0.02", "EUR"),  # the fee is more than the sale brought in: -0.03 = 0.02 - 0.05
            _tx("FEE", "2025-04-06", "ETH", "0", "-0.05", "EUR"),
            _tx("BUY", "2025-04-05", "BTC", "0.002", "-100", "EUR"),  # its fee is in coins: the cash stays the file's
            _tx("ADJUSTMENT", "2025-04-05", "BTC", "-0.000004"),
            _tx("WITHDRAWAL", "2025-04-04", None, "0", "-40", "EUR"),
            _tx("FEE", "2025-04-04", None, "0", "-0.5", "EUR"),
            _tx("ADJUSTMENT", "2025-04-03", "ADA", "150"),
            _tx("FEE", "2025-04-03", None, "0", "-0.8", "EUR"),
            _tx("DEPOSIT", "2025-04-01", None, "0", "300", "EUR"),
        ],
        linked=[
            (("FEE", "2025-04-06", "-0.05", "EUR", "ETH"), ("SELL", "2025-04-06", "0.02", "EUR", "ETH")),
            (("FEE", "2025-04-04", "-0.5", "EUR", None), ("WITHDRAWAL", "2025-04-04", "-40", "EUR", None)),
        ],
        free=[("FEE", "2025-04-03", "-0.8", "EUR", None)],
        not_recognized={2: "status not settled: 'Pending'", 3: "unknown type: 'rebate'"},
        silent=(9,),
    ),
    RareRows(
        code="broker_cointracking",
        delimiter=",",
        transactions=[
            _tx("BUY", "2025-04-01", "BTC", "0.004", "-200", "EUR"),
            _tx("FEE", "2025-04-01", "BTC", "0", "-1.5", "EUR"),
            _tx("SELL", "2025-04-02", "ETH", "-0.05", "90", "EUR"),
            _tx("ADJUSTMENT", "2025-04-02", "BNB", "-0.001"),
            _tx("INTEREST", "2025-04-04", None, "0", "3.2", "EUR"),  # a staking reward paid in euros
            _tx("FEE", "2025-04-04", None, "0", "-0.2", "EUR"),
            _tx("DEPOSIT", "2025-04-05", None, "0", "1500", "EUR"),  # written «1,500.00000000», on a dotted date
            _tx("FEE", "2025-04-05", None, "0", "-2", "EUR"),
            _tx("WITHDRAWAL", "2025-04-06", None, "0", "-75", "EUR"),
            _tx("FEE", "2025-04-06", None, "0", "-1", "EUR"),
            _tx("ADJUSTMENT", "2025-04-07", "DOT", "2"),
            _tx("FEE", "2025-04-07", "DOT", "0", "-0.4", "EUR"),
        ],
        linked=[
            (("FEE", "2025-04-01", "-1.5", "EUR", "BTC"), ("BUY", "2025-04-01", "-200", "EUR", "BTC")),
            (("FEE", "2025-04-04", "-0.2", "EUR", None), ("INTEREST", "2025-04-04", "3.2", "EUR", None)),
            (("FEE", "2025-04-05", "-2", "EUR", None), ("DEPOSIT", "2025-04-05", "1500", "EUR", None)),
            (("FEE", "2025-04-06", "-1", "EUR", None), ("WITHDRAWAL", "2025-04-06", "-75", "EUR", None)),
        ],
        free=[("FEE", "2025-04-07", "-0.4", "EUR", "DOT")],
        not_recognized={4: "crypto-to-crypto or fiat-to-fiat trade (BTC/ETH): not imported yet", 10: "unknown type: 'Gift/Tip'"},
        unreadable={11: "invalid withdrawal"},
        silent=(6, 12),
        other_codes=("crypto_fee_as_adjustment",),
    ),
    RareRows(
        code="broker_delta",
        delimiter=",",
        transactions=[
            _tx("ADJUSTMENT", "2025-04-06", "DOT", "3"),
            _tx("FEE", "2025-04-06", "DOT", "0", "-0.4", "EUR"),
            _tx("WITHDRAWAL", "2025-04-05", None, "0", "-120", "EUR"),
            _tx("FEE", "2025-04-05", None, "0", "-1.5", "EUR"),
            _tx("DIVIDEND", "2025-04-04", "SYNT", "0", "3.4", "USD"),
            _tx("SELL", "2025-04-03", "BTC", "-0.01", "1250.5", "EUR"),  # written «1,250.50»
            _tx("FEE", "2025-04-03", "BTC", "0", "-2.5", "EUR"),
            _tx("BUY", "2025-04-02", "BTC", "0.03", "-2400", "EUR"),  # a date without its time
            _tx("ADJUSTMENT", "2025-04-02", "BNB", "-0.002"),
        ],
        linked=[
            (("FEE", "2025-04-05", "-1.5", "EUR", None), ("WITHDRAWAL", "2025-04-05", "-120", "EUR", None)),
            (("FEE", "2025-04-03", "-2.5", "EUR", "BTC"), ("SELL", "2025-04-03", "1250.5", "EUR", "BTC")),
        ],
        free=[("FEE", "2025-04-06", "-0.4", "EUR", "DOT")],
        not_recognized={2: "TRANSFER: not imported yet", 3: "unknown way: 'AIRDROP'"},
        unreadable={4: "BUY without a quote currency"},
        other_codes=("crypto_fee_as_adjustment",),
    ),
    RareRows(
        code="broker_rabobank",
        delimiter=";",
        transactions=[
            _tx("SELL", "2025-04-10", SYNTHETIC_FUND, "-1.5", "39", "EUR"),  # «Verkoop», its volume without a sign
            _tx("WITHDRAWAL", "2025-04-08", None, "0", "-200", "EUR"),  # «Opname» alone
            _tx("BUY", "2025-04-03", SYNTHETIC_FUND, "40", "-1000", "EUR"),
            _tx("DEPOSIT", "2025-04-01", None, "0", "1250", "EUR"),  # «Storting» alone, written «1.250,00»
        ],
        not_recognized={2: "unknown type: 'Omwisseling'"},
    ),
    RareRows(
        code="broker_saxo",
        delimiter=",",
        transactions=[
            _tx("SELL", "2025-04-07", SYNTHETIC_ETF, "-1.5", "30.5", "EUR"),  # «Verkoop 1,5 @ 21,00 EUR», the month in full
            _tx("BUY", "2025-04-04", "SYNU:xxxx", "4", "-21", "EUR"),  # no ISIN: named by its symbol
            _tx("BUY", "2025-04-03", SYNTHETIC_ETF, "3", "-62", "EUR"),
            _tx("WITHDRAWAL", "2025-04-02", None, "0", "-15", "EUR"),
        ],
        not_recognized={
            2: "unknown type: 'Corporate action: Spin-off'",
            3: "unknown trade event: 'Buy 0 @ 20.10 EUR'",
            4: "unknown trade event: 'Sell 2 @ Market'",
            5: "event currency 'EUR' differs from instrument currency 'USD'",
            6: "unknown cash transfer event: 'Internal transfer'",
        },
    ),
)


def _plugin(code: str) -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(code)
    assert plugin is not None, f"no BRIM plugin is registered as {code}"
    return plugin


def _parse(rare: RareRows) -> BRIMParseOutput:
    return _plugin(rare.code).parse(SAMPLE_DIR / rare.sample, BROKER_ID)


def _asset(out: BRIMParseOutput, tx: TXCreateItem) -> Optional[str]:
    if tx.asset_id is None:
        return None
    info = out.extracted_assets[tx.asset_id]
    return info.extracted_isin or info.extracted_symbol


def _shapes(out: BRIMParseOutput) -> List[Shape]:
    return [(tx.type.value, tx.date.isoformat(), _asset(out, tx), tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]


def _file_rows(rare: RareRows) -> Dict[int, List[str]]:
    """The rows under the header, by their line in the file (no cell of these samples holds a line break)."""
    lines = (SAMPLE_DIR / rare.sample).read_text(encoding="utf-8-sig").splitlines()
    return {number: next(csv.reader([line], delimiter=rare.delimiter), []) for number, line in enumerate(lines[1:], start=2)}


@pytest.mark.parametrize("rare", SAMPLES, ids=[rare.sample for rare in SAMPLES])
class TestRareRows:
    def test_each_transaction_of_the_file(self, rare: RareRows):
        out = _parse(rare)

        assert _shapes(out) == rare.transactions
        assert {tx.broker_id for tx in out.transactions} == {BROKER_ID}
        assert out.validation_issues == []

    def test_each_charge_names_the_operation_of_its_row_or_stays_free(self, rare: RareRows):
        out = _parse(rare)

        assert_expected_charge_links(out, rare.code, linked=rare.linked, free=rare.free)
        assert_charge_link_structure(out, rare.code)

    def test_each_row_left_out_is_listed_with_its_reason(self, rare: RareRows):
        out = _parse(rare)

        for code, reasons in ((ROWS_NOT_RECOGNIZED, rare.not_recognized), (ROWS_UNREADABLE, rare.unreadable)):
            if reasons:
                assert_left_out(out, reasons, code)
        expected = [*rare.other_codes, *([ROWS_NOT_RECOGNIZED] if rare.not_recognized else []), *([ROWS_UNREADABLE] if rare.unreadable else [])]
        assert [notice.code for notice in out.warnings] == expected

    def test_only_a_row_without_a_value_is_passed_over_in_silence(self, rare: RareRows):
        """A blank row costs nothing and is no notice; every other row of the file is a transaction or is listed. The rows that
        make one are counted by the days of the transactions: in these samples every imported row has a day of its own."""
        rows = _file_rows(rare)
        blank = tuple(number for number, cells in rows.items() if not any(cell.strip() for cell in cells))
        assert blank == rare.silent

        imported_days = {tx.date for tx in _parse(rare).transactions}
        assert len(rows) == len(blank) + len(rare.not_recognized) + len(rare.unreadable) + len(imported_days)

    def test_the_sample_has_the_header_of_the_first_one(self, rare: RareRows):
        """Invented rows, on the real columns: the header is, to the byte, the one of the plugin's first sample."""
        first = SAMPLE_DIR / f"{rare.code.removeprefix('broker_')}-export.csv"

        assert (SAMPLE_DIR / rare.sample).read_bytes().splitlines()[0] == first.read_bytes().splitlines()[0]


class TestNotes:
    def test_the_comment_of_a_cointracking_row_is_in_the_description_of_its_fee(self):
        rare = next(rare for rare in SAMPLES if rare.code == "broker_cointracking")

        fees = {tx.date.isoformat(): tx.description for tx in _parse(rare).transactions if tx.type.value == "FEE"}

        assert fees["2025-04-01"] == "CoinTracking fee: Trade: Kraken — monthly plan"
        assert fees["2025-04-06"] == "CoinTracking fee: Withdrawal: Kraken", "a row without a comment adds nothing"

    def test_the_note_of_a_delta_row_is_the_description_of_its_operation(self):
        rare = next(rare for rare in SAMPLES if rare.code == "broker_delta")

        sell = next(tx for tx in _parse(rare).transactions if tx.type.value == "SELL")

        assert sell.description == "A crypto sell for euros with its fee"
