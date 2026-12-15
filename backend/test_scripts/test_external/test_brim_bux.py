"""
Test Suite: the BUX plugin — ``broker_bux`` 1.2.0: a dividend's tax is a TAX of its own, linked to the dividend

A BUX dividend row may state the gross, the tax and the net. The plugin imported the net alone. The sample leaves these
columns empty, so every row here is invented. The rest of BUX is in ``test_brim_providers.py``.

What is pinned:

- on a dividend row that states gross, tax and net, with a tax that is not zero and ``|gross| - |tax| == |net|``
  exactly (the two rows must sum to the figure the file prints): a DIVIDEND of the gross, as the file writes it, and a
  TAX of ``-|tax|`` that names it and takes its asset, both in the «Dividend Currency»;
- a dividend withheld in full (net 0, gross = tax) gives the same two rows; a net of 0 that the columns do not prove (no
  gross and tax, or a tax that is not the gross) is left out, as before;
- otherwise the row stays as it was: a missing amount or currency, no tax, figures that do not add up, a row that is not
  a dividend;
- an amount whose sign is not its type's is never turned round (question 8, the developer, 15/12/2026): a sale, a
  dividend or a deposit of money out, a buy, a withdrawal or a fee of money in. The row is left out under
  ``rows_not_recognized`` («<TYPE> with an unexpected sign»), with no asset of its own. The sample has one: a «Sell
  Trade» of −7.08, imported before as a sale of +7.08.

RED before the code change: the version, the ``split-*`` amounts and links. Guards, green before and after: the rows that
stay as they were and the sample.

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
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_bux"
PLUGIN_VERSION = "1.3.0"
SAMPLE = SampleDir() / "bux-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "XS0000000001"

HEADER = [
    "Transaction Time (CET)",
    "Transaction Category",
    "Transaction Type",
    "Transfer Type",
    "Transaction Amount",
    "Transaction Currency",
    "Cash Balance Amount",
    "Asset Id",
    "Asset Name",
    "Asset Quantity",
    "Asset Price",
    "Asset Currency",
    "Currency Pair",
    "Exchange Rate",
    "Profit And Loss Amount",
    "Profit And Loss Currency",
    "Dividend Currency",
    "Dividend Gross Amount",
    "Dividend Net Amount",
    "Dividend Tax Amount",
    "Transaction Description",
]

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


def _row(gross: str, net: str, tax: str, *, currency: str = "EUR", amount: str = "8.50", category: str = "dividends", kind: str = "Cash Dividend") -> Dict[str, str]:
    """A BUX row: ``amount`` is the «Transaction Amount» in EUR, the rest the dividend's columns."""
    return {
        "Transaction Time (CET)": f"{DAY} 10:00:00.000000",
        "Transaction Category": category,
        "Transaction Type": kind,
        "Transaction Amount": amount,
        "Transaction Currency": "EUR",
        "Cash Balance Amount": "100",
        "Asset Id": ISIN,
        "Asset Name": "Synthetic security",
        "Dividend Currency": currency,
        "Dividend Gross Amount": gross,
        "Dividend Net Amount": net,
        "Dividend Tax Amount": tax,
    }


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "bux.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in HEADER} for row in rows)
    return path


def _shape(out: BRIMParseOutput) -> List[Shape]:
    return [(tx.type.value, tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]


def _expected(*rows: Tuple[str, str, str, str]) -> List[Shape]:
    return [(kind, Decimal(quantity), Decimal(amount), currency) for kind, quantity, amount, currency in rows]


def _assert_rows(out: BRIMParseOutput, expected: Sequence[Tuple[str, str, str, str]]) -> None:
    assert out.validation_issues == [], f"no row may be refused: {out.validation_issues}"
    assert _shape(out) == _expected(*expected)


# =============================================================================
# THE CASES
# =============================================================================

#: The row, then (gross, tax, currency) of the two rows it gives.
SPLIT_CASES = [
    pytest.param(_row("10.00", "8.50", "1.50"), "10.00", "-1.50", "EUR", id="split-dividend"),
    pytest.param(_row("10.00", "8.50", "-1.50"), "10.00", "-1.50", "EUR", id="split-tax-written-negative"),
    # The cash of the row is in EUR, the dividend's figures in USD: both rows are in USD.
    pytest.param(_row("10.00", "8.50", "1.50", currency="USD", amount="7.40"), "10.00", "-1.50", "USD", id="split-in-the-dividend-currency"),
    # Nothing was paid in: the whole gross was withheld.
    pytest.param(_row("10.00", "0.00", "10.00", amount="0.00"), "10.00", "-10.00", "EUR", id="split-withheld-in-full"),
]
#: Rows that stay as they were: the row and its one output row.
UNCHANGED_CASES = [
    pytest.param(_row("", "8.50", "1.50"), ("DIVIDEND", "0", "8.50", "EUR"), id="no-gross"),
    pytest.param(_row("10.00", "8.50", ""), ("DIVIDEND", "0", "8.50", "EUR"), id="no-tax"),
    pytest.param(_row("10.00", "", "1.50"), ("DIVIDEND", "0", "8.50", "EUR"), id="no-net"),
    pytest.param(_row("10.00", "8.50", "1.50", currency=""), ("DIVIDEND", "0", "8.50", "EUR"), id="no-dividend-currency"),
    pytest.param(_row("8.50", "8.50", "0.00"), ("DIVIDEND", "0", "8.50", "EUR"), id="zero-tax"),
    pytest.param(_row("10.00", "8.49", "1.50"), ("DIVIDEND", "0", "8.49", "EUR"), id="off-by-a-cent"),
    # 10.004 - 2.00 = 8.004, not the 8.00 the file prints: the proof is exact, not to the nearest cent.
    pytest.param(_row("10.004", "8.00", "2.00", amount="8.00"), ("DIVIDEND", "0", "8.00", "EUR"), id="off-by-less-than-a-cent"),
    pytest.param(_row("10.00", "10.00", "1.50"), ("DIVIDEND", "0", "10.00", "EUR"), id="net-is-the-gross"),
    pytest.param(_row("10.00", "8.50", "1.50", amount="-1.50", category="fees", kind="Trading Fee"), ("FEE", "0", "-1.50", "EUR"), id="not-a-dividend-row"),
]


def _cash_row(kind: str, category: str, amount: str, *, quantity: str = "", isin: str = ISIN) -> Dict[str, str]:
    """A BUX row that is not a dividend: its «Transaction Amount» in EUR, the dividend's columns empty."""
    row = _row("", "", "", currency="", amount=amount, category=category, kind=kind)
    row.update({"Asset Id": isin, "Asset Quantity": quantity})
    return row


#: An amount whose sign is not its type's: left out, never turned round (question 8, 15/12/2026). RED before the change:
#: each was imported with its sign forced. The row and its type.
WRONG_SIGN_CASES = [
    pytest.param(_cash_row("Sell Trade", "trades", "-7.08", quantity="0.5"), "SELL", id="sale-of-money-out"),
    pytest.param(_cash_row("Buy Trade", "trades", "500", quantity="1"), "BUY", id="buy-of-money-in"),
    pytest.param(_row("", "-8.00", "", amount="-8.00"), "DIVIDEND", id="dividend-of-money-out"),
    pytest.param(_cash_row("Sepa Deposit", "deposits", "-100", isin=""), "DEPOSIT", id="deposit-of-money-out"),
    pytest.param(_cash_row("Sepa Withdrawal", "withdrawals", "100", isin=""), "WITHDRAWAL", id="withdrawal-of-money-in"),
    pytest.param(_cash_row("Trading Fee", "fees", "1.50"), "FEE", id="fee-given-back"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestAmounts:
    @pytest.mark.parametrize(("row", "gross", "tax", "currency"), SPLIT_CASES)
    def test_the_dividend_is_the_gross_and_the_tax_its_own_row(self, tmp_path: Path, row: Dict[str, str], gross: str, tax: str, currency: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [("DIVIDEND", "0", gross, currency), ("TAX", "0", tax, currency)])

    @pytest.mark.parametrize(("row", "operation"), UNCHANGED_CASES)
    def test_a_row_that_cannot_be_split_stays_as_it_was(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str]):
        """Guard: one row, no TAX."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation])

    @pytest.mark.parametrize(
        "row",
        [
            pytest.param(_row("0.00", "0.00", "0.00", amount="0.00"), id="nothing-at-all"),
            pytest.param(_row("10.00", "0.00", "5.00", amount="0.00"), id="tax-is-not-the-gross"),
        ],
    )
    def test_a_net_of_zero_that_proves_no_split_is_left_out(self, tmp_path: Path, row: Dict[str, str]):
        """Guard: the row gives nothing; the ordinary dividend above it shows that the file was read."""
        out = _parse(_file(tmp_path, _row("8.50", "8.50", "0.00"), row))

        _assert_rows(out, [("DIVIDEND", "0", "8.50", "EUR")])


class TestLinkedTaxes:
    @pytest.mark.parametrize(("row", "gross", "tax", "currency"), SPLIT_CASES)
    def test_the_tax_names_the_dividend_of_its_row(self, tmp_path: Path, row: Dict[str, str], gross: str, tax: str, currency: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("TAX", DAY, tax, currency, ISIN), ("DIVIDEND", DAY, gross, currency, ISIN))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_dividends_of_one_day_and_security_each_keep_their_own_tax(self, tmp_path: Path):
        """RED before the change: each TAX names the dividend of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("10.00", "8.50", "1.50"), _row("20.00", "17.00", "3.00", amount="17.00")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("TAX", DAY, "-1.50", "EUR", ISIN), ("DIVIDEND", DAY, "10.00", "EUR", ISIN)),
            (("TAX", DAY, "-3.00", "EUR", ISIN), ("DIVIDEND", DAY, "20.00", "EUR", ISIN)),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)


class TestWrongSign:
    @pytest.mark.parametrize(("row", "tx_type"), WRONG_SIGN_CASES)
    def test_a_sign_that_does_not_fit_leaves_the_row_out(self, tmp_path: Path, row: Dict[str, str], tx_type: str):
        """RED before the change: the row was imported with its sign forced."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == [], _shape(out)
        assert out.extracted_assets == {}
        assert_left_out(out, {2: f"{tx_type} with an unexpected sign"})

    def test_the_other_rows_are_imported(self, tmp_path: Path):
        """RED before the change. The good buy is imported; the wrong sale has no asset of its own."""
        out = _parse(_file(tmp_path, _cash_row("Buy Trade", "trades", "-100", quantity="1"), _cash_row("Sell Trade", "trades", "-5", quantity="1", isin="XS0000000002")))

        _assert_rows(out, [("BUY", "1", "-100", "EUR")])
        assert [info.extracted_isin for info in out.extracted_assets.values()] == [ISIN]
        assert_left_out(out, {3: "SELL with an unexpected sign"})


class TestSamples:
    def test_the_sale_of_money_out_of_the_sample_is_left_out(self):
        """RED before the change: the «Sell Trade» of −7.08 (line 20) was a sale of +7.08."""
        out = _parse(SAMPLE)

        assert [tx for tx in out.transactions if tx.type.value == "SELL"] == []
        assert_left_out(out, {20: "SELL with an unexpected sign"}, exhaustive=False)

    def test_the_dividends_of_the_sample_stay_as_they_were(self):
        """Guard: the sample leaves the dividend's columns empty, so it gives no TAX."""
        out = _parse(SAMPLE)

        dividends = sorted((tx.date.isoformat(), tx.cash.amount, tx.cash.code) for tx in out.transactions if tx.type.value == "DIVIDEND")
        assert dividends == [("2023-05-05", Decimal("16.4"), "EUR"), ("2023-08-14", Decimal("14.76"), "EUR")]
        assert [tx for tx in out.transactions if tx.type.value == "TAX"] == []
