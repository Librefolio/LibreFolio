"""
Test Suite: the Rabobank plugin — ``broker_rabobank``: signs, the dividend tax, rows it cannot read, line numbers

What is pinned:

- a cash figure whose sign is not its type's is never turned round (the developer, 15/12/2026): a purchase or a fee of money in, a
  sale, a dividend or a «Storting» of money out, an «Opname» of money in. The row is left out under ``rows_not_recognized``
  («<TYPE> with an unexpected sign»), with no asset of its own, and the rows beside it are imported;
- ``Rente`` of money out is interest charged: a FEE, as Avanza, Swissquote and DEGIRO do;
- ``Dividendbelasting`` of money out is a TAX. It is linked to the one dividend of its day and ISIN, above or below it in the
  file; with no such dividend, with two, or without an ISIN it stays free. Of money in, it is left out: no sample shows how
  Rabobank declares a tax given back;
- the word gives the direction of a «Verkoop» whose ``Volume`` has no sign: the units go out.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers.broker_rabobank.plugin import EXPECTED_HEADER
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_left_out import assert_left_out

PLUGIN_CODE = "broker_rabobank"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
FUND = "NL0000000001"
OTHER_FUND = "NL0000000002"
DAY = "2025-04-10"

#: A transaction: (type, asset's ISIN, quantity, cash amount).
Shape = Tuple[str, Optional[str], Decimal, Decimal]


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _row(kind: str, amount: str, *, isin: str = "", volume: str = "0", day: str = "10-04-2025") -> Dict[str, str]:
    row = dict.fromkeys(EXPECTED_HEADER, "")
    return {**row, "Portefeuille": "12345678", "Datum": day, "Type mutatie": kind, "Valuta mutatie": "EUR", "Volume": volume, "Bedrag": amount, "Isin code": isin}


#: The good row beside the row under test: whatever happens to the other, this one is imported.
GOOD = _row("Storting", "50,00", day="01-04-2025")
GOOD_SHAPE: Shape = ("DEPOSIT", None, Decimal("0"), Decimal("50"))


def _parse(folder: Path, *rows: Dict[str, str]) -> BRIMParseOutput:
    path = folder / "rabobank.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXPECTED_HEADER, delimiter=";")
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
            pytest.param(_row("Koop Fondsen", "100,00", isin=FUND, volume="4"), "BUY", id="a-purchase-of-money-in"),
            pytest.param(_row("Verkoop Fondsen", "-100,00", isin=FUND, volume="-4"), "SELL", id="a-sale-of-money-out"),
            pytest.param(_row("Contant dividend", "-8,00", isin=FUND, volume="4"), "DIVIDEND", id="a-dividend-of-money-out"),
            pytest.param(_row("Storting", "-20,00"), "DEPOSIT", id="a-deposit-of-money-out"),
            pytest.param(_row("Opname", "20,00"), "WITHDRAWAL", id="a-withdrawal-of-money-in"),
            pytest.param(_row("Tarieven en services", "3,00"), "FEE", id="a-fee-of-money-in"),
            pytest.param(_row("Dividendbelasting", "1,50", isin=FUND), "TAX", id="a-dividend-tax-of-money-in"),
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
            pytest.param(_row("Koop Fondsen", "-100,00", isin=FUND, volume="4"), ("BUY", FUND, "4", "-100"), id="purchase"),
            pytest.param(_row("Verkoop Fondsen", "100,00", isin=FUND, volume="-4"), ("SELL", FUND, "-4", "100"), id="sale"),
            pytest.param(_row("Verkoop", "100,00", isin=FUND, volume="4"), ("SELL", FUND, "-4", "100"), id="sale-without-a-sign-on-its-volume"),
            pytest.param(_row("Contant dividend", "8,00", isin=FUND, volume="4"), ("DIVIDEND", FUND, "0", "8"), id="dividend"),
            pytest.param(_row("Storting / opname", "-20,00"), ("WITHDRAWAL", None, "0", "-20"), id="deposit-or-withdrawal-of-money-out"),
            pytest.param(_row("Storting / opname", "20,00"), ("DEPOSIT", None, "0", "20"), id="deposit-or-withdrawal-of-money-in"),
            pytest.param(_row("Tarieven en services", "-3,00"), ("FEE", None, "0", "-3"), id="fee"),
            pytest.param(_row("Rente beleggersrekening", "1,63"), ("INTEREST", None, "0", "1.63"), id="interest-received"),
            pytest.param(_row("Rente beleggersrekening", "-1,63"), ("FEE", None, "0", "-1.63"), id="interest-charged"),
        ],
    )
    def test_the_file_s_sign_is_kept(self, tmp_path: Path, row: Dict[str, str], expected: Tuple[str, Optional[str], str, str]):
        out = _parse(tmp_path, row)

        kind, asset, quantity, amount = expected
        assert _shapes(out) == [(kind, asset, Decimal(quantity), Decimal(amount))]
        assert out.warnings == []


class TestDividendTax:
    TAX = _row("Dividendbelasting", "-1,50", isin=FUND)
    DIVIDEND = _row("Contant dividend", "10,00", isin=FUND)
    TAX_KEY: RowKey = ("TAX", DAY, "-1.5", "EUR", FUND)
    DIVIDEND_KEY: RowKey = ("DIVIDEND", DAY, "10", "EUR", FUND)

    @pytest.mark.parametrize("rows", [(TAX, DIVIDEND), (DIVIDEND, TAX)], ids=["tax-above", "tax-below"])
    def test_the_tax_names_the_dividend_of_its_day_and_security(self, tmp_path: Path, rows: Tuple[Dict[str, str], ...]):
        out = _parse(tmp_path, *rows, _row("Contant dividend", "7,00", isin=OTHER_FUND), _row("Contant dividend", "9,00", isin=FUND, day="09-04-2025"))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(self.TAX_KEY, self.DIVIDEND_KEY)], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)
        assert out.warnings == []

    @pytest.mark.parametrize(
        ("rows", "tax"),
        [
            pytest.param([TAX], TAX_KEY, id="no-dividend"),
            pytest.param([TAX, _row("Contant dividend", "9,00", isin=FUND, day="09-04-2025")], TAX_KEY, id="a-dividend-of-another-day"),
            pytest.param([TAX, _row("Contant dividend", "7,00", isin=OTHER_FUND)], TAX_KEY, id="a-dividend-of-another-security"),
            pytest.param([TAX, DIVIDEND, _row("Contant dividend", "4,00", isin=FUND)], TAX_KEY, id="two-dividends"),
            pytest.param([_row("Dividendbelasting", "-1,50"), DIVIDEND], ("TAX", DAY, "-1.5", "EUR", None), id="no-isin"),
        ],
    )
    def test_without_one_certain_dividend_the_tax_stays_free(self, tmp_path: Path, rows: List[Dict[str, str]], tax: RowKey):
        out = _parse(tmp_path, *rows)

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[tax])
        assert out.warnings == [], "a free tax is no notice"
