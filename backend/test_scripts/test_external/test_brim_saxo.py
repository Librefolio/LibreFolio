"""
Test Suite: the Saxo plugin — ``broker_saxo``: signs, rows it cannot read, its header, line numbers

What is pinned:

- a cash figure whose sign is not its type's is never turned round (the developer, 15/12/2026): a purchase of money in, a sale, a
  dividend or a deposit of money out, a withdrawal or a «Cash amount» of money in. The row is left out under
  ``rows_not_recognized`` («<TYPE> with an unexpected sign»), with no asset of its own, and the rows beside it are imported. A sale
  whose commission is more than it brought in is among them: the file has no column that names the commission. No sample shows
  how Saxo declares a fee given back, so a «Cash amount» of money in is left out whatever its event says;
- a figure with its type's sign is imported as the file writes it;
- a comma in the quantity of an ``Event`` that can group thousands («1,250») is read by the price beside it: with a decimal dot there
  («@ 2.00») it groups, without one nobody can say, and the row is left out («ambiguous quantity»). Only the ``Event`` is evidence: the
  sample writes «139.74» there beside a decimal comma in ``Amount``. A row whose quantity had grouped thousands may group them in
  ``Amount`` too.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import ROWS_UNREADABLE
from backend.app.services.brim_providers.broker_saxo.plugin import SAXO_HEADER
from backend.test_scripts.brim_left_out import assert_left_out

PLUGIN_CODE = "broker_saxo"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
ETF = "IE0000000001"

#: A transaction: (type, asset's ISIN, quantity, cash amount).
Shape = Tuple[str, Optional[str], Decimal, Decimal]


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _row(kind: str, event: str, amount: str, *, isin: str = "", currency: str = "EUR", rate: str = "1") -> Dict[str, str]:
    row = dict.fromkeys(SAXO_HEADER, "")
    return {**row, "Trade Date": "10-Apr-2025", "Value Date": "14-Apr-2025", "Type": kind, "Instrument ISIN": isin, "Instrument currency": currency, "Event": event, "Amount": amount, "Conversion Rate": rate}


#: The good row beside the row under test: whatever happens to the other, this one is imported.
GOOD = _row("Cash Transfer", "Deposit", "50")
GOOD_SHAPE: Shape = ("DEPOSIT", None, Decimal("0"), Decimal("50"))


def _parse(folder: Path, *rows: Dict[str, str]) -> BRIMParseOutput:
    path = folder / "saxo.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SAXO_HEADER)
        writer.writeheader()
        writer.writerows(rows)
    return _plugin().parse(path, BROKER_ID)


def _shapes(out: BRIMParseOutput) -> List[Shape]:
    assert out.validation_issues == []
    assert {tx.broker_id for tx in out.transactions} == {BROKER_ID}
    return [(tx.type.value, out.extracted_assets[tx.asset_id].extracted_isin if tx.asset_id is not None else None, tx.quantity, tx.cash.amount) for tx in out.transactions]


class TestSigns:
    @pytest.mark.parametrize(
        ("row", "tx_type"),
        [
            pytest.param(_row("Trade", "Buy 2 @ 10.00 EUR", "20", isin=ETF), "BUY", id="a-purchase-of-money-in"),
            pytest.param(_row("Trade", "Sell 2 @ 10.00 EUR", "-20", isin=ETF), "SELL", id="a-sale-of-money-out"),
            pytest.param(_row("Trade", "Sell 1 @ 0.50 EUR", "-0.5", isin=ETF), "SELL", id="a-sale-below-its-commission"),
            pytest.param(_row("Corporate action", "Dividend", "-1.83", isin=ETF), "DIVIDEND", id="a-dividend-of-money-out"),
            pytest.param(_row("Cash Transfer", "Deposit", "-500"), "DEPOSIT", id="a-deposit-of-money-out"),
            pytest.param(_row("Cash Transfer", "Withdrawal", "280"), "WITHDRAWAL", id="a-withdrawal-of-money-in"),
            pytest.param(_row("Cash amount", "Custody Fee", "2"), "FEE", id="a-cash-amount-of-money-in"),
        ],
    )
    def test_a_sign_the_type_does_not_explain_leaves_the_row_out(self, tmp_path: Path, row: Dict[str, str], tx_type: str):
        out = _parse(tmp_path, row, GOOD)

        assert_left_out(out, {2: f"{tx_type} with an unexpected sign"})
        assert _shapes(out) == [GOOD_SHAPE], "the good row beside it is imported"
        assert out.extracted_assets == {}, "a row left out brings no asset"

    @pytest.mark.parametrize(
        ("row", "expected"),
        [
            pytest.param(_row("Trade", "Buy 2 @ 10.00 EUR", "-21", isin=ETF), ("BUY", ETF, "2", "-21"), id="purchase"),
            pytest.param(_row("Trade", "Sell 2 @ 10.00 EUR", "19", isin=ETF), ("SELL", ETF, "-2", "19"), id="sale"),
            pytest.param(_row("Corporate action", "Dividend", "1.83", isin=ETF), ("DIVIDEND", ETF, "0", "1.83"), id="dividend"),
            pytest.param(_row("Cash Transfer", "Withdrawal", "-280"), ("WITHDRAWAL", None, "0", "-280"), id="withdrawal"),
            pytest.param(_row("Cash amount", "Custody Fee", "-2"), ("FEE", None, "0", "-2"), id="cash-amount"),
        ],
    )
    def test_the_file_s_sign_is_kept(self, tmp_path: Path, row: Dict[str, str], expected: Tuple[str, Optional[str], str, str]):
        out = _parse(tmp_path, row)

        kind, asset, quantity, amount = expected
        assert _shapes(out) == [(kind, asset, Decimal(quantity), Decimal(amount))]
        assert out.warnings == []


class TestHeader:
    @pytest.mark.parametrize(
        "header",
        [
            pytest.param(", ".join(SAXO_HEADER), id="a-space-after-each-comma"),
            pytest.param(",".join([*SAXO_HEADER[:-1], f"{SAXO_HEADER[-1]} "]), id="a-space-at-the-end"),
        ],
    )
    def test_a_space_beside_a_column_s_name_changes_nothing(self, tmp_path: Path, header: str):
        """RED before the change: with a space the file was not recognised, nor read."""
        path = tmp_path / "saxo.csv"
        path.write_text("\n".join([header, ",".join(GOOD.values())]) + "\n", encoding="utf-8")

        assert _plugin().can_parse(path) is True
        assert _shapes(_plugin().parse(path, BROKER_ID)) == [GOOD_SHAPE]

    def test_another_header_is_still_refused(self, tmp_path: Path):
        """Guard: only the spaces around a name are forgiven."""
        path = tmp_path / "saxo.csv"
        path.write_text(",".join([*SAXO_HEADER[:-1], "Rate"]) + "\n", encoding="utf-8")

        assert _plugin().can_parse(path) is False
        with pytest.raises(BRIMParseError):
            _plugin().parse(path, BROKER_ID)


class TestTheCommaOfAQuantity:
    @pytest.mark.parametrize(("verb", "sign"), [("Buy", 1), ("Sell", -1)])
    @pytest.mark.parametrize(
        ("quantity", "price", "read"),
        [
            pytest.param("1,250", "2.00", "1250", id="1,250"),
            pytest.param("12,500", "2.00", "12500", id="12,500"),
            pytest.param("125,000", "0.50", "125000", id="125,000"),
            pytest.param("1,250,000", "2.00", "1250000", id="two-groups"),
            pytest.param("1,250", "139.74", "1250", id="another-price"),
        ],
    )
    def test_a_dot_in_the_price_says_the_comma_groups_thousands(self, tmp_path: Path, verb: str, sign: int, quantity: str, price: str, read: str):
        """RED before the change: «1,250» was 1.25 shares, and «1,250,000» an unknown event."""
        out = _parse(tmp_path, _row("Trade", f"{verb} {quantity} @ {price} EUR", str(-2501 * sign), isin=ETF))

        assert _shapes(out) == [("BUY" if sign > 0 else "SELL", ETF, sign * Decimal(read), Decimal(-2501 * sign))]
        assert out.warnings == []

    @pytest.mark.parametrize(("verb", "amount"), [("Buy", "-2501.50"), ("Sell", "2498.50")])
    @pytest.mark.parametrize(("quantity", "price"), [("1,250", "2"), ("1,250", "2,00"), ("12,500", "2"), ("125,000", "2,5"), ("1,250,000", "2")])
    def test_without_it_the_row_is_left_out(self, tmp_path: Path, verb: str, amount: str, quantity: str, price: str):
        """RED before the change: the comma was read as the decimal mark. The dots of ``Amount`` and of ``Conversion Rate`` prove nothing."""
        out = _parse(tmp_path, GOOD, _row("Trade", f"{verb} {quantity} @ {price} EUR", amount, isin=ETF, rate="0.92139706"), GOOD)

        assert _shapes(out) == [GOOD_SHAPE] * 2, "the rows beside it are imported"
        assert_left_out(out, {3: f"ambiguous quantity: '{quantity}'"}, ROWS_UNREADABLE)
        assert [notice.code for notice in out.warnings] == [ROWS_UNREADABLE]
        assert out.extracted_assets == {}, "a row left out brings no asset"

    @pytest.mark.parametrize("price", ["2.00", "2,00", "2"])
    @pytest.mark.parametrize(
        ("quantity", "read"),
        [("1,5", "1.5"), ("1,25", "1.25"), ("1,2500", "1.25"), ("0,125", "0.125"), ("1234,567", "1234.567"), ("1.5", "1.5"), ("3", "3"), ("1,250.5", "1250.5")],
    )
    def test_a_quantity_that_reads_one_way_only_is_read_so(self, tmp_path: Path, quantity: str, read: str, price: str):
        """Guard, green before and after: no group of three digits after one to three that do not start with 0, or both marks."""
        out = _parse(tmp_path, _row("Trade", f"Buy {quantity} @ {price} EUR", "-21", isin=ETF))

        assert _shapes(out) == [("BUY", ETF, Decimal(read), Decimal("-21"))]
        assert out.warnings == []


class TestTheAmountBesideTheQuantity:
    @pytest.mark.parametrize(
        ("event", "amount", "tx_type", "quantity", "read"),
        [
            pytest.param("Buy 1,250 @ 2.00 EUR", "-2,500", "BUY", "1250", "-2500", id="grouped"),
            pytest.param("Buy 1,250,000 @ 2.00 EUR", "-2,500,000", "BUY", "1250000", "-2500000", id="two-groups"),
            pytest.param("Sell 1,250 @ 2.00 EUR", "2,500", "SELL", "-1250", "2500", id="a-sale"),
            pytest.param("Buy 1,250 @ 2.00 EUR", "-2501,50", "BUY", "1250", "-2501.50", id="a-decimal-comma"),
            pytest.param("Buy 1,250 @ 2.00 EUR", "-2,501.50", "BUY", "1250", "-2501.50", id="both-marks"),
            pytest.param("Buy 1,250.5 @ 2 EUR", "-2,501", "BUY", "1250.5", "-2501", id="a-quantity-that-says-it-itself"),
        ],
    )
    def test_a_row_that_groups_its_quantity_may_group_its_amount(self, tmp_path: Path, event: str, amount: str, tx_type: str, quantity: str, read: str):
        """RED before the change: the quantity was 1.25, and «-2,500» was 2.50 of money."""
        out = _parse(tmp_path, _row("Trade", event, amount, isin=ETF))

        assert _shapes(out) == [(tx_type, ETF, Decimal(quantity), Decimal(read))]
        assert out.warnings == []

    @pytest.mark.parametrize(
        ("row", "expected"),
        [
            pytest.param(_row("Trade", "Buy 3 @ 139.74 USD", "-422,99", isin=ETF, currency="USD"), ("BUY", ETF, "3", "-422.99"), id="the-sample-s-own-style"),
            pytest.param(_row("Trade", "Buy 3 @ 2.00 EUR", "-2,500", isin=ETF), ("BUY", ETF, "3", "-2.500"), id="a-quantity-with-no-comma"),
            pytest.param(_row("Trade", "Buy 1,5 @ 2.00 EUR", "-2,500", isin=ETF), ("BUY", ETF, "1.5", "-2.500"), id="a-decimal-quantity"),
            pytest.param(_row("Cash Transfer", "Deposit", "2,500"), ("DEPOSIT", None, "0", "2.500"), id="a-row-with-no-quantity"),
        ],
    )
    def test_in_any_other_row_the_comma_of_the_amount_is_the_decimal_mark(self, tmp_path: Path, row: Dict[str, str], expected: Tuple[str, Optional[str], str, str]):
        """Guard, green before and after."""
        out = _parse(tmp_path, row)

        kind, asset, quantity, amount = expected
        assert _shapes(out) == [(kind, asset, Decimal(quantity), Decimal(amount))]
        assert out.warnings == []
