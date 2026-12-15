"""
Test Suite: the Freetrade plugin — ``broker_freetrade`` 1.3.0: a dividend's withheld tax is a TAX of its own, linked to it

Freetrade's «Total Amount» of a dividend is what was paid in, after the withheld tax. The plugin imported that alone. The
free shares are pinned in ``test_brim_rewards.py``, the rest of Freetrade in ``test_brim_providers.py``.

What is pinned:

- on a dividend whose «Instrument Currency» is the «Account Currency», with a withheld tax above zero and
  «Gross Distribution» − withheld == «Total Amount» exactly (the two rows must sum to the figure the file prints): a
  DIVIDEND of the gross and a TAX of ``-withheld``, both as the file writes them; the TAX names the DIVIDEND and takes its asset; the «per share» figure of the description is
  the gross over the row's «Quantity»;
- a dividend withheld in full («Total Amount» 0, gross = withheld) gives the same two rows; a total of 0 that the columns
  do not prove is refused, as before;
- a negative «Total Amount» is never split: the row keeps its own figure, which the dividend's sign rule refuses;
- otherwise the row stays as it was, with no note: another instrument currency, nothing withheld, no gross, figures that
  do not add up.

ORDER rows (decision of 15/12/2026, new imports only): the «Stamp Duty» of a buy or sell is a TAX and its «FX Fee Amount» a
FEE, each linked to the trade, in the account currency, named in its description; the trade's own cash is «Total Amount»
without them (``Total Amount`` = shares + stamp duty + FX fee). A zero, empty or unreadable cell gives no row.

RED before the code change: the version, the ``split-*`` amounts, links and «per share» figures. Guards, green before and
after: the rows that stay as they were and the sample's dividends.

Every input is the sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). No server, no
database.
"""

from __future__ import annotations

import csv
import re
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_freetrade"
PLUGIN_VERSION = "1.4.0"
SAMPLE = SampleDir() / "freetrade-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "GB0000000001"

HEADER = [
    "Title",
    "Type",
    "Timestamp",
    "Account Currency",
    "Total Amount",
    "Buy / Sell",
    "Ticker",
    "ISIN",
    "Price per Share in Account Currency",
    "Stamp Duty",
    "Quantity",
    "Venue",
    "Order ID",
    "Order Type",
    "Instrument Currency",
    "Total Shares Amount",
    "Price per Share",
    "FX Rate",
    "Base FX Rate",
    "FX Fee (BPS)",
    "FX Fee Amount",
    "Dividend Ex Date",
    "Dividend Pay Date",
    "Dividend Eligible Quantity",
    "Dividend Amount Per Share",
    "Dividend Gross Distribution Amount",
    "Dividend Net Distribution Amount",
    "Dividend Withheld Tax Percentage",
    "Dividend Withheld Tax Amount",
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


def _dividend(total: str, gross: str, withheld: str, *, account: str = "GBP", instrument: str = "GBP") -> Dict[str, str]:
    """A Freetrade dividend on 100 shares."""
    return {
        "Title": "Synthetic plc",
        "Type": "DIVIDEND",
        "Timestamp": f"{DAY}T10:00:00.000Z",
        "Account Currency": account,
        "Total Amount": total,
        "Ticker": "SYN",
        "ISIN": ISIN,
        "Quantity": "100.00000000",
        "Instrument Currency": instrument,
        "Dividend Eligible Quantity": "100.00000000",
        "Dividend Gross Distribution Amount": gross,
        "Dividend Withheld Tax Amount": withheld,
    }


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "freetrade.csv"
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


def _per_share(out: BRIMParseOutput, currency: str) -> Decimal:
    """The «per share» figure of the one DIVIDEND's description, as a number."""
    (description,) = [tx.description for tx in out.transactions if tx.type.value == "DIVIDEND"]
    found = re.search(rf"yielding (\S+) {currency} per share", description)
    assert found, f"no «per share» figure in {description!r}"
    return Decimal(found[1])


# =============================================================================
# THE CASES
# =============================================================================

#: The row, then (gross, tax, currency) of the two rows it gives, and the gross per share.
SPLIT_CASES = [
    pytest.param(_dividend("8.50", "10.00", "1.50"), "10.00", "-1.50", "GBP", "0.1", id="split-dividend"),
    pytest.param(_dividend("8.50", "10.00", "1.50", account="USD", instrument="USD"), "10.00", "-1.50", "USD", "0.1", id="split-on-a-usd-account"),
    pytest.param(_dividend("1049.38", "1234.56", "185.18"), "1234.56", "-185.18", "GBP", "12.3456", id="split-larger-figures"),
    # Nothing was paid in: the whole gross was withheld.
    pytest.param(_dividend("0.00", "10.00", "10.00"), "10.00", "-10.00", "GBP", "0.1", id="split-withheld-in-full"),
]
#: Rows that stay as they were: the row, the cash of its one DIVIDEND and that cash per share.
UNCHANGED_CASES = [
    pytest.param(_dividend("8.50", "10.00", "1.50", instrument="USD"), "8.50", "0.085", id="another-instrument-currency"),
    pytest.param(_dividend("10.00", "10.00", "0.00"), "10.00", "0.1", id="nothing-withheld"),
    pytest.param(_dividend("8.50", "10.00", ""), "8.50", "0.085", id="no-withheld-figure"),
    pytest.param(_dividend("8.50", "10.00", "-1.50"), "8.50", "0.085", id="withheld-below-zero"),
    pytest.param(_dividend("8.50", "", "1.50"), "8.50", "0.085", id="no-gross"),
    pytest.param(_dividend("8.49", "10.00", "1.50"), "8.49", "0.0849", id="off-by-a-cent"),
    # 10.004 - 2.00 = 8.004, not the 8.00 that was paid in: the proof is exact, not to the nearest cent.
    pytest.param(_dividend("8.00", "10.004", "2.00"), "8.00", "0.08", id="off-by-less-than-a-cent"),
    pytest.param(_dividend("10.00", "10.00", "1.50"), "10.00", "0.1", id="total-is-the-gross"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestAmounts:
    @pytest.mark.parametrize(("row", "gross", "tax", "currency", "per_share"), SPLIT_CASES)
    def test_the_dividend_is_the_gross_and_the_tax_its_own_row(self, tmp_path: Path, row: Dict[str, str], gross: str, tax: str, currency: str, per_share: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [("DIVIDEND", "0", gross, currency), ("TAX", "0", tax, currency)])

    @pytest.mark.parametrize(("row", "gross", "tax", "currency", "per_share"), SPLIT_CASES)
    def test_the_figure_per_share_follows_the_dividend(self, tmp_path: Path, row: Dict[str, str], gross: str, tax: str, currency: str, per_share: str):
        """RED before the change: the description states the gross per share."""
        out = _parse(_file(tmp_path, row))

        assert _per_share(out, currency) == Decimal(per_share)

    @pytest.mark.parametrize(("row", "cash", "per_share"), UNCHANGED_CASES)
    def test_a_row_that_cannot_be_split_stays_as_it_was(self, tmp_path: Path, row: Dict[str, str], cash: str, per_share: str):
        """Guard: one row, no TAX, no note."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [("DIVIDEND", "0", cash, "GBP")])
        assert out.warnings == [] and out.field_todos == [], (out.warnings, out.field_todos)
        assert _per_share(out, "GBP") == Decimal(per_share)

    @pytest.mark.parametrize(
        ("row", "code"),
        [
            pytest.param(_dividend("0.00", "0.00", "0.00"), "cashRequired", id="nothing-at-all"),
            pytest.param(_dividend("0.00", "10.00", "5.00"), "cashRequired", id="tax-is-not-the-gross"),
            # RED before the change: the magnitudes add up (10 − 2 = 8), so it was split into a DIVIDEND of +10.
            pytest.param(_dividend("-8.00", "10.00", "2.00"), "cashSignPositive", id="negative-total"),
        ],
    )
    def test_a_total_that_proves_no_split_is_refused(self, tmp_path: Path, row: Dict[str, str], code: str):
        """Guard for a total of 0: no row, the refusal's code. The ordinary dividend above shows that the file was read."""
        out = _parse(_file(tmp_path, _dividend("10.00", "10.00", "0.00"), row))

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, code)], out.validation_issues
        assert _shape(out) == _expected(("DIVIDEND", "0", "10.00", "GBP"))


class TestLinkedTaxes:
    @pytest.mark.parametrize(("row", "gross", "tax", "currency", "per_share"), SPLIT_CASES)
    def test_the_tax_names_the_dividend_of_its_row(self, tmp_path: Path, row: Dict[str, str], gross: str, tax: str, currency: str, per_share: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("TAX", DAY, tax, currency, ISIN), ("DIVIDEND", DAY, gross, currency, ISIN))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_dividends_of_one_day_and_security_each_keep_their_own_tax(self, tmp_path: Path):
        """RED before the change: each TAX names the dividend of its own row, not the other one."""
        out = _parse(_file(tmp_path, _dividend("8.50", "10.00", "1.50"), _dividend("17.00", "20.00", "3.00")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("TAX", DAY, "-1.50", "GBP", ISIN), ("DIVIDEND", DAY, "10.00", "GBP", ISIN)),
            (("TAX", DAY, "-3.00", "GBP", ISIN), ("DIVIDEND", DAY, "20.00", "GBP", ISIN)),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)


def _order(total: str, side: str = "BUY", *, stamp: str = "", fx_fee: str = "") -> Dict[str, str]:
    """A Freetrade order on 10 shares."""
    return {
        "Title": "Synthetic plc",
        "Type": "ORDER",
        "Timestamp": f"{DAY}T10:00:00.000Z",
        "Account Currency": "GBP",
        "Total Amount": total,
        "Buy / Sell": side,
        "Ticker": "SYN",
        "ISIN": ISIN,
        "Quantity": "10.00000000",
        "Stamp Duty": stamp,
        "FX Fee Amount": fx_fee,
    }


def _by_type(out: BRIMParseOutput, kind: str):
    return [tx for tx in out.transactions if tx.type.value == kind]


class TestOrderCharges:
    def test_a_buy_with_both_charges(self, tmp_path: Path):
        """RED before the change: the trade held 1000.00 + 5.00 + 7.76 in one row."""
        out = _parse(_file(tmp_path, _order("1012.76", stamp="5.00", fx_fee="7.76")))

        _assert_rows(out, [("BUY", "10.00000000", "-1000.00", "GBP"), ("TAX", "0", "-5.00", "GBP"), ("FEE", "0", "-7.76", "GBP")])
        assert_expected_charge_links(
            out,
            PLUGIN_CODE,
            linked=[
                (("TAX", DAY, "-5.00", "GBP", ISIN), ("BUY", DAY, "-1000.00", "GBP", ISIN)),
                (("FEE", DAY, "-7.76", "GBP", ISIN), ("BUY", DAY, "-1000.00", "GBP", ISIN)),
            ],
            free=[],
        )
        assert_charge_link_structure(out, PLUGIN_CODE)
        assert [tx.description for tx in _by_type(out, "TAX") + _by_type(out, "FEE")] == ["Stamp Duty: Synthetic plc", "FX Fee: Synthetic plc"]
        assert [tx.tags for tx in _by_type(out, "TAX") + _by_type(out, "FEE")] == [["import", "freetrade", "tax"], ["import", "freetrade", "fee"]]

    def test_a_sell_with_a_charge_is_larger_than_its_total(self, tmp_path: Path):
        """RED before the change: the money in is the total plus the charge, the charge takes the difference back."""
        out = _parse(_file(tmp_path, _order("995.00", "SELL", stamp="5.00")))

        _assert_rows(out, [("SELL", "-10.00000000", "1000.00", "GBP"), ("TAX", "0", "-5.00", "GBP")])
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("TAX", DAY, "-5.00", "GBP", ISIN), ("SELL", DAY, "1000.00", "GBP", ISIN))], free=[])

    def test_only_the_fx_fee(self, tmp_path: Path):
        out = _parse(_file(tmp_path, _order("107.76", fx_fee="7.76")))

        _assert_rows(out, [("BUY", "10.00000000", "-100.00", "GBP"), ("FEE", "0", "-7.76", "GBP")])

    @pytest.mark.parametrize("stamp", ["0.00", "", "0"], ids=["zero", "empty", "plain-zero"])
    def test_no_charge_no_row(self, tmp_path: Path, stamp: str):
        """Guard: a zero or empty cell gives no row."""
        out = _parse(_file(tmp_path, _order("100.00", stamp=stamp, fx_fee=stamp)))

        _assert_rows(out, [("BUY", "10.00000000", "-100.00", "GBP")])

    def test_an_unreadable_charge_leaves_the_row_as_it_was(self, tmp_path: Path):
        """Guard: nothing to split on a figure that cannot be read."""
        out = _parse(_file(tmp_path, _order("100.00", stamp="n/a")))

        _assert_rows(out, [("BUY", "10.00000000", "-100.00", "GBP")])

    def test_a_charge_the_total_cannot_hold_leaves_the_row_as_it_was(self, tmp_path: Path):
        """Guard: a total smaller than its charges is not split."""
        out = _parse(_file(tmp_path, _order("5.00", stamp="9.00")))

        _assert_rows(out, [("BUY", "10.00000000", "-5.00", "GBP")])

    def test_the_orders_of_the_sample_add_up_to_their_total(self):
        """RED before the change: operation + charges is the file's Total Amount on every order, the FX one too."""
        with SAMPLE.open(encoding="utf-8", newline="") as handle:
            totals = [(row["Title"], Decimal(row["Total Amount"])) for row in csv.DictReader(handle) if row["Type"] == "ORDER"]
        out = _parse(SAMPLE)
        assert out.validation_issues == [], out.validation_issues
        by_ref = {tx.ref: tx for tx in out.transactions if tx.ref}
        sums: Dict[str, Decimal] = {}
        for tx in out.transactions:
            if tx.type.value in ("BUY", "SELL"):
                assert tx.cash is not None
                sums[tx.description.split(": ", 1)[1]] = tx.cash.amount
        for tx in out.transactions:
            if tx.type.value in ("TAX", "FEE") and tx.parent_ref:
                parent = by_ref[tx.parent_ref]
                sums[parent.description.split(": ", 1)[1]] += tx.cash.amount
        for title, total in totals:
            assert abs(sums[title]) == total, (title, sums[title], total)
        # The two charged orders of the sample.
        assert sorted((tx.type.value, tx.cash.amount) for tx in out.transactions if tx.type.value in ("TAX", "FEE")) == [("FEE", Decimal("-7.76")), ("TAX", Decimal("-25.22"))]

    def test_the_sell_sample_has_no_empty_charge_rows(self):
        """Guard: a zero stamp duty and a zero FX fee give no row."""
        out = _parse(SampleDir() / "freetrade-export-sell.csv")

        assert [tx.type.value for tx in out.transactions] == ["SELL"]
        assert out.transactions[0].cash.amount == Decimal("250.50")


class TestSamples:
    def test_the_dividends_of_the_sample_stay_net(self, tmp_path: Path):
        """Guard: one GBP dividend with nothing withheld, two USD dividends on a GBP account; no TAX.

        Only the sample's header and DIVIDEND lines are parsed (the sample itself is never edited): what its ORDER rows
        give is not this suite's matter."""
        header, *lines = SAMPLE.read_text(encoding="utf-8").splitlines()
        dividend_lines = [line for line in lines if line.split(",")[1] == "DIVIDEND"]
        path = tmp_path / "freetrade-sample-dividends.csv"
        path.write_text("\n".join([header, *dividend_lines]) + "\n", encoding="utf-8")

        out = _parse(path)

        assert out.validation_issues == [], out.validation_issues
        assert sorted((tx.type.value, tx.date.isoformat(), tx.cash.amount, tx.cash.code) for tx in out.transactions) == [
            ("DIVIDEND", "2024-02-15", Decimal("6.78"), "GBP"),
            ("DIVIDEND", "2024-03-27", Decimal("0.31"), "GBP"),
            ("DIVIDEND", "2024-03-28", Decimal("26.69"), "GBP"),
        ]
