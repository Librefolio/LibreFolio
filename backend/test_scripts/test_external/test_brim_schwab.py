"""
Test Suite: the Charles Schwab plugin — ``broker_schwab`` 1.2.0: a fee counted once, and linked to its operation

Schwab's «Amount» is the cash that moved, «Fees & Comm» already inside it, and the plugin books that commission as a FEE
row of its own. The rest of Schwab is pinned in ``test_brim_providers.py`` and ``test_brim_operation_date.py``.

What is pinned:

- the operation's own cash is the Amount (money out negative) plus the commission's magnitude, for BUY (a «Reinvest
  Shares» too), SELL, DIVIDEND, INTEREST, DEPOSIT and WITHDRAWAL: operation + FEE = the Amount. The result keeps every decimal place
  it has (a figure of more than 15 significant digits is rounded at the 15th, ROUND_HALF_EVEN, DF-8); the FEE stays as read;
- the row stays as it was when the result would change sign or be zero, and for the file's own FEE and TAX rows and the
  corporate actions (ADJUSTMENT);
- the commission names the operation of its own row, also when the row stays as it was; on an own FEE or TAX row, a
  corporate action or a refused row it stays free, and so do the file's own FEE and TAX rows;
- a dividend without a symbol is read as interest, with its warning, and has no asset: neither the INTEREST nor its FEE
  carries one, and no asset with an empty symbol is extracted.

RED before the code change: the version, the ``split-*`` amounts, the ``split-*`` and ``keep-*`` links, the sample's sale
and its commission's link. Guards, green before and after: the ``keep-*`` amounts and the free charges.

Every input is the sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). No server, no
database.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_schwab"
PLUGIN_VERSION = "1.2.0"
SAMPLE = SampleDir() / "schwab-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"

HEADER = ["Date", "Action", "Symbol", "Description", "Quantity", "Price", "Fees & Comm", "Amount"]

#: A row of an output: (type, quantity, cash amount or None, cash currency or None).
Shape = Tuple[str, Decimal, Optional[Decimal], Optional[str]]


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _parse(path: Path) -> BRIMParseOutput:
    return _plugin().parse(path, BROKER_ID)


def _row(action: str, amount: str, fee: str, *, symbol: str = "ACME", quantity: str = "") -> Dict[str, str]:
    """A Schwab row, ``amount`` and ``fee`` written as the export writes money (``-$1,005.00``)."""
    return {"Date": "04/01/2025", "Action": action, "Symbol": symbol, "Description": "Synthetic movement", "Quantity": quantity, "Fees & Comm": fee, "Amount": amount}


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "schwab.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in HEADER} for row in rows)
    return path


def _shape(out: BRIMParseOutput) -> List[Shape]:
    return [(tx.type.value, tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]


def _expected(*rows: Tuple[str, str, Optional[str], Optional[str]]) -> List[Shape]:
    return [(kind, Decimal(quantity), Decimal(amount) if amount is not None else None, currency) for kind, quantity, amount, currency in rows]


def _assert_rows(out: BRIMParseOutput, expected: Sequence[Tuple[str, str, Optional[str], Optional[str]]]) -> None:
    assert out.validation_issues == [], f"no row may be refused: {out.validation_issues}"
    assert _shape(out) == _expected(*expected)


# =============================================================================
# THE CASES — the row, its operation as (type, quantity, own cash), its asset, the commission's magnitude
# =============================================================================


def _case(case_id: str, action: str, amount: str, fee: str, tx_type: str, quantity: str, own: str, charge: str, *, symbol: str = "ACME"):
    row = _row(action, amount, fee, symbol=symbol, quantity=quantity.lstrip("-") if quantity != "0" else "")
    return pytest.param(row, (tx_type, quantity, own, "USD"), symbol or None, charge, id=case_id)


SPLIT_CASES = [
    _case("split-buy", "Buy", "-$1,005.00", "$5.00", "BUY", "10", "-1000.00", "-5.00"),
    _case("split-reinvest-shares", "Reinvest Shares", "-$101.00", "$1.00", "BUY", "2", "-100.00", "-1.00"),
    _case("split-sell", "Sell", "$995.00", "$5.00", "SELL", "-10", "1000.00", "-5.00"),
    _case("split-dividend", "Cash Dividend", "$10.00", "$1.00", "DIVIDEND", "0", "11.00", "-1.00"),
    _case("split-interest", "Credit Interest", "$1.00", "$0.25", "INTEREST", "0", "1.25", "-0.25", symbol=""),
    _case("split-deposit", "Wire Funds", "$975.00", "$25.00", "DEPOSIT", "0", "1000.00", "-25.00", symbol=""),
    _case("split-wire-sent", "Wire Sent", "-$1,025.00", "$25.00", "WITHDRAWAL", "0", "-1000.00", "-25.00", symbol=""),
    _case("split-transfer-out", "MoneyLink Transfer", "-$30.00", "$1.00", "WITHDRAWAL", "0", "-29.00", "-1.00", symbol=""),
    # The commission written negative: its magnitude counts.
    _case("split-fee-written-negative", "Buy", "-$1,005.00", "-$5.00", "BUY", "10", "-1000.00", "-5.00"),
    # -9.999999999999985 has 16 significant digits: the 15th is 8, even, so it stays (half-up would give -9.99999999999999).
    _case("split-tie-stays-even", "Buy", "-$10.00", "$0.000000000000015", "BUY", "1", "-9.99999999999998", "-0.000000000000015"),
    # -9.999999999999975 has 16 significant digits: the 15th is 7, odd, so it goes to the even one (truncation would give -9.99999999999997).
    _case("split-tie-rounds-to-even", "Buy", "-$10.00", "$0.000000000000025", "BUY", "1", "-9.99999999999998", "-0.000000000000025"),
    # DF-8: -1 + 0.9999999 = -0.0000001 is no longer rounded to zero at 6 decimals, so the tiny own cash is kept and split.
    _case("split-tiny-own-cash-is-kept", "Buy", "-$1.00", "$0.9999999", "BUY", "1", "-0.0000001", "-0.9999999"),
]
#: A dividend without a ticker is read as interest, with no asset.
DIVIDEND_WITHOUT_SYMBOL = _case("split-dividend-without-symbol", "Cash Dividend", "$10.00", "$1.00", "INTEREST", "0", "11.00", "-1.00", symbol="")
SIGN_GUARD_CASES = [
    _case("keep-fee-equals-cash", "Buy", "-$1.00", "$1.00", "BUY", "1", "-1.00", "-1.00"),
    _case("keep-fee-above-cash", "Buy", "-$1.00", "$1.50", "BUY", "1", "-1.00", "-1.50"),
    _case("keep-withdrawal-of-the-fee-alone", "Wire Sent", "-$10.00", "$10.00", "WITHDRAWAL", "0", "-10.00", "-10.00", symbol=""),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestOwnCash:
    @pytest.mark.parametrize(("row", "operation", "symbol", "charge"), [*SPLIT_CASES, DIVIDEND_WITHOUT_SYMBOL, *SIGN_GUARD_CASES])
    def test_the_operation_and_its_commission(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], symbol: Optional[str], charge: str):
        """RED for ``split-*``; guard for ``keep-*``. The FEE is the file's figure."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", charge, "USD")])

    def test_a_zero_commission_changes_nothing(self, tmp_path: Path):
        """Guard: no FEE, and the buy is the Amount."""
        out = _parse(_file(tmp_path, _row("Buy", "-$1,005.00", "$0.00", quantity="10")))

        _assert_rows(out, [("BUY", "10", "-1005.00", "USD")])


class TestLinkedFees:
    @pytest.mark.parametrize(("row", "operation", "symbol", "charge"), [*SPLIT_CASES, DIVIDEND_WITHOUT_SYMBOL, *SIGN_GUARD_CASES])
    def test_the_commission_names_the_operation_of_its_row(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], symbol: Optional[str], charge: str):
        """RED before the change."""
        kind, _, own, currency = operation

        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, charge, "USD", symbol), (kind, DAY, own, currency, symbol))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_commission_of_a_dividend_read_as_interest_names_it(self, tmp_path: Path):
        """The FEE of a dividend without a ticker names the INTEREST it became; neither has an asset (RED before that change:
        both carry an asset with an empty symbol)."""
        out = _parse(_file(tmp_path, _row("Cash Dividend", "$10.00", "$1.00", symbol="")))

        assert [tx.type.value for tx in out.transactions] == ["INTEREST", "FEE"]
        interest, fee = out.transactions
        assert interest.ref and fee.parent_ref == interest.ref, f"the FEE names {fee.parent_ref!r}, the INTEREST is {interest.ref!r}"
        assert (interest.asset_id, fee.asset_id) == (None, None), out.extracted_assets
        assert out.extracted_assets == {}
        assert len(out.warnings) == 1, f"the reclassification is told once: {out.warnings}"
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_trades_of_one_day_and_symbol_each_keep_their_own_commission(self, tmp_path: Path):
        """RED before the change: each FEE names the trade of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("Buy", "-$10.10", "$0.10", quantity="1"), _row("Buy", "-$20.20", "$0.20", quantity="2")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("FEE", DAY, "-0.10", "USD", "ACME"), ("BUY", DAY, "-10.00", "USD", "ACME")),
            (("FEE", DAY, "-0.20", "USD", "ACME"), ("BUY", DAY, "-20.00", "USD", "ACME")),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_commission_of_a_refused_trade_stays_free(self, tmp_path: Path):
        """Guard: a buy of quantity 0 is refused, so its commission has no operation; it never names the buy above it."""
        out = _parse(_file(tmp_path, _row("Buy", "-$10.10", "$0.10", quantity="1"), _row("Buy", "-$20.00", "$0.11", quantity="0")))

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, "qtyPositive")], out.validation_issues
        assert [tx.type.value for tx in out.transactions] == ["BUY", "FEE", "FEE"]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-0.11", "USD", "ACME")], exhaustive=False)

    @pytest.mark.parametrize(
        ("row", "operation", "free"),
        [
            pytest.param(_row("Advisor Fee", "-$20.00", "$1.00", symbol=""), ("FEE", "0", "-20.00", "USD"), [("FEE", DAY, "-20.00", "USD", None), ("FEE", DAY, "-1.00", "USD", None)], id="own-fee-row"),
            pytest.param(_row("Foreign Tax Paid", "-$2.00", "$1.00"), ("TAX", "0", "-2.00", "USD"), [("TAX", DAY, "-2.00", "USD", "ACME"), ("FEE", DAY, "-1.00", "USD", "ACME")], id="own-tax-row"),
            pytest.param(_row("Journaled Shares", "", "$1.00", quantity="4"), ("ADJUSTMENT", "4", None, None), [("FEE", DAY, "-1.00", "USD", "ACME")], id="corporate-action"),
        ],
    )
    def test_a_row_that_is_no_parent_keeps_its_amount_and_links_nothing(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, Optional[str], Optional[str]], free: List[RowKey]):
        """Guard: an own FEE or TAX row and a corporate action are no parents: unchanged, and their commission stays free."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", "-1.00", "USD")])
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=free)


# =============================================================================
# THE SAMPLE
# =============================================================================

#: The sample's one commission: the sale of 2023-08-22, «Amount» $5,000.00 after $10.00.
SAMPLE_SALE: RowKey = ("SELL", "2023-08-22", "5010.00", "USD", "FIHBX")
SAMPLE_COMMISSION: RowKey = ("FEE", "2023-08-22", "-10.00", "USD", "FIHBX")


def _advisor_fee(day: str, amount: str) -> RowKey:
    return ("FEE", day, amount, "USD", None)


#: The file's own FEE and TAX rows, one entry per row (two alike are listed twice).
SAMPLE_OWN_CHARGES: List[RowKey] = [
    *(_advisor_fee("2023-08-24", amount) for amount in ("-519.67", "-769.14", "-2019.29")),
    *(_advisor_fee("2023-04-21", amount) for amount in ("-26.58", "-945.32", "-16.13", "-26.58")),
    *(_advisor_fee("2023-01-23", amount) for amount in ("-25.65", "-12.51", "-6.10")),
    ("FEE", "2024-09-06", "-0.50", "USD", "IBN"),
    ("TAX", "2024-09-06", "-1.30", "USD", "IBN"),
]


class TestDividendWithoutSymbol:
    def test_it_adds_no_asset_beside_a_dividend_that_has_one(self, tmp_path: Path):
        """RED before the change: a second, empty asset is extracted for the dividend without a ticker."""
        out = _parse(_file(tmp_path, _row("Cash Dividend", "$10.00", ""), _row("Cash Dividend", "$5.00", "", symbol="")))

        assert [info.extracted_symbol for info in out.extracted_assets.values()] == ["ACME"]
        assert [(tx.type.value, tx.asset_id is None) for tx in out.transactions] == [("DIVIDEND", False), ("INTEREST", True)]


class TestSample:
    def test_the_dividend_without_a_symbol_has_no_asset(self):
        """RED before the change: the «Non-Qualified Div» of 2023-11-07 has no symbol, and gets an asset with an empty one."""
        out = _parse(SAMPLE)

        (interest,) = [tx for tx in out.transactions if tx.type.value == "INTEREST" and tx.date.isoformat() == "2023-11-07"]
        assert (interest.cash.amount, interest.asset_id) == (Decimal("72.06"), None)
        symbols = [info.extracted_symbol for info in out.extracted_assets.values()]
        assert "IBN" in symbols and all(symbols), f"the sample's securities, none with an empty symbol: {symbols}"

    def test_the_sale_is_gross_of_its_commission(self):
        """RED before the change: $5,000.00 received after $10.00, so the sale is 5010."""
        out = _parse(SAMPLE)

        sales = [tx.cash.amount for tx in out.transactions if tx.type.value == "SELL" and tx.date.isoformat() == "2023-08-22"]
        assert sales == [Decimal("5010.00")]

    def test_the_commission_names_the_sale(self):
        """RED before the change."""
        out = _parse(SAMPLE)

        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SAMPLE.name}]", linked=[(SAMPLE_COMMISSION, SAMPLE_SALE)], free=SAMPLE_OWN_CHARGES)
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{SAMPLE.name}]")

    def test_the_file_own_fees_and_tax_stay_free(self):
        """Guard: the advisor fees, the ADR fee and the foreign tax are rows of their own, with no operation to name."""
        out = _parse(SAMPLE)

        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SAMPLE.name}]", linked=[], free=SAMPLE_OWN_CHARGES, exhaustive=False)

    def test_a_row_without_a_commission_keeps_its_amount(self):
        """Guard: the AVGO buy of 2024-06-13 has an empty fee cell."""
        out = _parse(SAMPLE)

        buys = [tx.cash.amount for tx in out.transactions if tx.type.value == "BUY" and tx.date.isoformat() == "2024-06-13"]
        assert buys == [Decimal("-1680.00")]
