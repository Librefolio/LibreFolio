"""
Test Suite: the Saxo plugin — ``broker_saxo``: signs, rows it cannot read, its header, line numbers

What is pinned:

- a cash figure whose sign is not its type's is never turned round (the developer, 15/12/2026): a purchase of money in, a sale, a
  dividend or a deposit of money out, a withdrawal or a «Cash amount» of money in. The row is left out under
  ``rows_not_recognized`` («<TYPE> with an unexpected sign»), with no asset of its own, and the rows beside it are imported. A sale
  whose commission is more than it brought in is among them: the file has no column that names the commission. No sample shows
  how Saxo declares a fee given back, so a «Cash amount» of money in is left out whatever its event says;
- a figure with its type's sign is imported as the file writes it.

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


def _row(kind: str, event: str, amount: str, *, isin: str = "") -> Dict[str, str]:
    row = dict.fromkeys(SAXO_HEADER, "")
    return {**row, "Trade Date": "10-Apr-2025", "Value Date": "14-Apr-2025", "Type": kind, "Instrument ISIN": isin, "Instrument currency": "EUR", "Event": event, "Amount": amount, "Conversion Rate": "1"}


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
