"""
Test Suite: one broken row never stops the rest of the file — Bitvavo, Coinbase, CoinTracking, Crypto.com, Delta, eToro, Rabobank, Saxo
and Swissquote

What is pinned, per plugin, on a file with a good row, the broken one and another good row:

- a row that ends before a cell the plugin reads (a «Total» line, a cut file) is listed under ``rows_unreadable`` («insufficient
  columns»), wherever it ends; a row that lacks only last columns the plugin does not read is imported as before. The special cases of
  a short row are beside their plugin (``test_brim_coinbase.py``, ``test_brim_etoro.py``, ``test_brim_swissquote.py``), and so is
  Investimental, whose rows are the updates of an order (``test_brim_investimental.py``);
- a cell that says «NaN» where the plugin reads a number, a coin or a currency makes the row unreadable: it is listed with its
  reason, and never imported without the fee or the units the cell was to give. A «NaN» in a cell the plugin does not read
  changes nothing. For Coinbase, Crypto.com, eToro and Swissquote see ``test_brim_unknown_currencies.py`` and
  ``test_brim_unreadable_charges.py``: here they have the short rows only;
- a currency that is no currency (a trade paid in a stablecoin) is listed too;
- in the three coin importers any code no currency has is a coin, but what is written like a currency and is none («EURO», «978», «XXX») is
  neither a coin nor money: its row is listed and makes no asset of that name;
- the line a notice names is the line of the file, blank lines counted.

RED before the change: every case but CoinTracking's short rows refused the whole file, or imported the row without what it could
not read. Coinbase, Crypto.com, eToro and Swissquote came later: their short rows still refused the whole file.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import ROWS_UNREADABLE
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

BROKER_ID = 7


@dataclass(frozen=True)
class Export:
    """A plugin's file: a row it imports in full, how many of its cells the plugin needs, and what a «NaN» in each cell it reads gives
    (column number, from 0 → reason)."""

    name: str
    delimiter: str
    row: Tuple[str, ...]
    types: Tuple[str, ...]
    needed: int
    not_a_number: Dict[int, str] = field(default_factory=dict)

    @property
    def header(self) -> List[str]:
        first_line = (SampleDir() / f"{self.name}-export.csv").read_text(encoding="utf-8-sig").splitlines()[0]
        return next(csv.reader([first_line], delimiter=self.delimiter))


EXPORTS = (
    Export(
        name="rabobank",
        delimiter=";",
        row=("12345678", "Synthetisch Aandelenfonds", "10-04-2025", "Koop", "EUR", "4,0000", "25,00", "EUR", "0", "100,00", "-100,00", "NL0000000001", "09:00:00.000", "Clearstream - Vestima"),
        types=("BUY",),
        needed=12,
        not_a_number={4: "invalid currency: 'NAN'", 5: "invalid volume", 10: "invalid amount"},
    ),
    Export(
        name="saxo",
        delimiter=",",
        row=("", "10-Apr-2025", "14-Apr-2025", "Trade", "Synthetic World ETF", "IE0000000001", "EUR", "Euronext Amsterdam", "SYNW:xams", "Buy 2 @ 10.00 EUR", "-21", "1", "1"),
        types=("BUY",),
        needed=11,
        not_a_number={6: "invalid currency: 'NAN'", 10: "missing or zero amount"},
    ),
    Export(
        name="bitvavo",
        delimiter=",",
        row=("Europe/Amsterdam", "2025-04-10", "10:00:00", "buy", "ETH", "0.005", "EUR", "2000", "EUR", "-10.05", "EUR", "0.05", "Completed", "synthetic-id", ""),
        types=("BUY", "FEE"),
        needed=14,
        not_a_number={4: "buy without a coin", 5: "invalid amount", 8: "invalid currency: 'NAN'", 9: "buy without its cash amount", 10: "invalid fee", 11: "invalid fee"},
    ),
    Export(
        name="delta",
        delimiter=",",
        row=("2025-04-10 10:00:00+02:00", "BUY", "2", "ETH", "CRYPTO", "800", "EUR", "Kraken", "", "", "1.5", "EUR", "", ""),
        types=("BUY", "FEE"),
        needed=12,
        not_a_number={2: "invalid BUY base asset/amount", 3: "invalid BUY base asset/amount", 5: "BUY without a positive quote amount", 6: "BUY without a quote currency", 10: "invalid fee", 11: "invalid fee"},
    ),
    Export(
        name="cointracking",
        delimiter=",",
        row=("Trade", "0.004", "BTC", "200", "EUR", "1.5", "EUR", "Kraken", "", "", "2025-04-10 09:00:00", ""),
        types=("BUY", "FEE"),
        needed=12,
        not_a_number={1: "incomplete trade", 2: "incomplete trade", 3: "incomplete trade", 4: "incomplete trade", 5: "invalid fee", 6: "invalid fee"},
    ),
    Export(
        name="coinbase",
        delimiter=",",
        row=("synthetic-id", "2025-04-10 10:00:00 UTC", "Buy", "ETH", "0.5", "EUR", "€200.00", "€100.00", "€101.50", "€1.50", ""),
        types=("BUY", "FEE"),
        needed=10,
    ),
    Export(
        name="cryptocom",
        delimiter=",",
        row=("2025-04-10 10:00:00", "Synthetic purchase", "ETH", "0.5", "", "", "EUR", "1000", "1100", "crypto_purchase", ""),
        types=("BUY",),
        needed=10,
    ),
    Export(
        name="etoro",
        delimiter=",",
        row=("10/04/2025 10:00:00", "Open Position", "SYN/EUR", "200.00", "2", "", "", "", "", "", ""),
        types=("BUY",),
        needed=5,
    ),
    Export(
        name="swissquote",
        delimiter=";",
        row=("10-04-2025 10:00:00", "00000001", "Buy", "SYN", "SYNTHETIC ETF", "IE0000000001", "2.0", "100.00", "1.50", "0.00", "-201.50", "1000.00", "CHF"),
        types=("BUY", "FEE"),
        needed=13,
    ),
)
BY_NAME = {export.name: export for export in EXPORTS}


def _parse(folder: Path, export: Export, *rows: Tuple[str, ...]) -> BRIMParseOutput:
    path = folder / f"{export.name}.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=export.delimiter, lineterminator="\n")
        writer.writerow(export.header)
        writer.writerows(rows)
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(f"broker_{export.name}")
    assert plugin is not None, f"no BRIM plugin is registered as broker_{export.name}"
    return plugin.parse(path, BROKER_ID)


def _types(out: BRIMParseOutput) -> List[str]:
    assert out.validation_issues == []
    return [tx.type.value for tx in out.transactions]


def _with(row: Tuple[str, ...], column: int, text: str) -> Tuple[str, ...]:
    return (*row[:column], text, *row[column + 1 :])


each_export = pytest.mark.parametrize("export", EXPORTS, ids=[export.name for export in EXPORTS])
#: Written like a currency, and none: its name, its number, ISO 4217's «no currency».
neither_coin_nor_money = pytest.mark.parametrize("code", ["EURO", "978", "XXX"])


@each_export
def test_the_good_row_is_imported_in_full(tmp_path: Path, export: Export):
    """The presence barrier of every case below."""
    out = _parse(tmp_path, export, export.row)

    assert _types(out) == [*export.types]
    assert out.warnings == []


class TestShortRows:
    @each_export
    def test_a_row_cut_before_a_cell_it_needs_is_listed(self, tmp_path: Path, export: Export):
        for cells in range(1, export.needed):
            short = export.row[:cells] if any(export.row[:cells]) else ("Total",)
            out = _parse(tmp_path, export, export.row, short, export.row)

            assert _types(out) == [*export.types] * 2, f"{cells} cells"
            assert_left_out(out, {3: "insufficient columns"}, ROWS_UNREADABLE)

    @each_export
    def test_a_total_line_is_listed(self, tmp_path: Path, export: Export):
        out = _parse(tmp_path, export, export.row, export.row, ("Total", "123"))

        assert _types(out) == [*export.types] * 2
        assert_left_out(out, {4: "insufficient columns"}, ROWS_UNREADABLE)

    @each_export
    def test_a_row_that_lacks_only_cells_nobody_reads_is_imported(self, tmp_path: Path, export: Export):
        """The last cells missing or there and empty are the same row (Crypto.com's Transaction Hash, which would end the description)."""
        out = _parse(tmp_path, export, export.row[: export.needed])

        assert _types(out) == [*export.types]
        assert out.warnings == []
        assert out == _parse(tmp_path, export, (*export.row[: export.needed], *[""] * (len(export.header) - export.needed)))


@each_export
def test_the_line_named_is_the_line_of_the_file(tmp_path: Path, export: Export):
    """RED before the change, but in CoinTracking: the short row refused the file, or each blank line moved the number of every row after it by one."""
    out = _parse(tmp_path, export, (), export.row, (), (), ("Total", "123"))

    assert _types(out) == [*export.types]
    assert_left_out(out, {6: "insufficient columns"}, ROWS_UNREADABLE)


class TestNotANumber:
    @pytest.mark.parametrize(
        ("name", "column", "reason"),
        [pytest.param(export.name, column, reason, id=f"{export.name}-{column}") for export in EXPORTS for column, reason in export.not_a_number.items()],
    )
    def test_a_nan_in_a_cell_it_reads_lists_the_row(self, tmp_path: Path, name: str, column: int, reason: str):
        export = BY_NAME[name]
        out = _parse(tmp_path, export, export.row, _with(export.row, column, "NaN"), export.row)

        assert _types(out) == [*export.types] * 2, "the row is left out whole, the rows beside it are imported"
        assert_left_out(out, {3: reason}, ROWS_UNREADABLE)

    @pytest.mark.parametrize(("name", "column"), [("rabobank", 6), ("saxo", 11), ("bitvavo", 7), ("delta", 13), ("cointracking", 8)])
    def test_a_nan_in_a_cell_it_does_not_read_changes_nothing(self, tmp_path: Path, name: str, column: int):
        export = BY_NAME[name]
        out = _parse(tmp_path, export, _with(export.row, column, "NaN"))

        assert _types(out) == [*export.types]
        assert out.warnings == []


class TestCurrency:
    def test_a_bitvavo_trade_paid_in_a_stablecoin_is_listed(self, tmp_path: Path):
        export = BY_NAME["bitvavo"]
        out = _parse(tmp_path, export, export.row, _with(export.row, 8, "USDC"))

        assert _types(out) == [*export.types]
        assert_left_out(out, {3: "invalid currency: 'USDC'"}, ROWS_UNREADABLE)

    def test_a_delta_deposit_of_money_in_no_currency_is_listed(self, tmp_path: Path):
        export = BY_NAME["delta"]
        out = _parse(tmp_path, export, export.row, ("2025-04-11 10:00:00+02:00", "DEPOSIT", "5", "ZZZ", "FIAT", *[""] * 9))

        assert _types(out) == [*export.types]
        assert_left_out(out, {3: "invalid currency: 'ZZZ'"}, ROWS_UNREADABLE)

    @neither_coin_nor_money
    @pytest.mark.parametrize(
        ("name", "column", "reason"),
        [
            pytest.param("rabobank", 4, "invalid currency: '{code}'", id="rabobank"),
            pytest.param("saxo", 6, "invalid currency: '{code}'", id="saxo"),
            pytest.param("bitvavo", 8, "invalid currency: '{code}'", id="bitvavo-paid-in"),
            pytest.param("bitvavo", 10, "invalid fee", id="bitvavo-fee"),
            pytest.param("delta", 11, "invalid fee", id="delta-fee"),
            pytest.param("cointracking", 6, "invalid fee", id="cointracking-fee"),
        ],
    )
    def test_a_name_a_number_or_no_currency_is_listed(self, tmp_path: Path, name: str, column: int, reason: str, code: str):
        """RED before the change: the row in «XXX» was imported in it, the others were refused rows, or lost their fee."""
        export = BY_NAME[name]
        out = _parse(tmp_path, export, export.row, _with(export.row, column, code), export.row)

        assert _types(out) == [*export.types] * 2
        assert_left_out(out, {3: reason.format(code=code)}, ROWS_UNREADABLE)


def _bitvavo(kind: str, currency: str, amount: str) -> Tuple[str, ...]:
    return ("Europe/Amsterdam", "2025-04-11", "10:00:00", kind, currency, amount, "", "", "", "", "", "", "Completed", "synthetic-id-2", "")


def _cointracking(kind: str, buy: str, buy_currency: str, sell: str, sell_currency: str) -> Tuple[str, ...]:
    return (kind, buy, buy_currency, sell, sell_currency, "", "", "Kraken", "", "", "2025-04-11 09:00:00", "")


def _delta(way: str, base: str, base_type: str, quote_amount: str = "", quote: str = "") -> Tuple[str, ...]:
    return ("2025-04-11 10:00:00+02:00", way, "2", base, base_type, quote_amount, quote, "Kraken", "", "", "", "", "", "")


@dataclass(frozen=True)
class CodeCase:
    """A row whose cell «{code}» says a coin or a currency; ``good`` is a code it takes, and the type the row then has."""

    name: str
    row: Tuple[str, ...]
    good: Tuple[str, str]
    reason: str = "invalid currency: '{code}'"

    def with_code(self, code: str) -> Tuple[str, ...]:
        return tuple(cell.format(code=code) for cell in self.row)


CODE_CASES = {
    "bitvavo, a deposit": CodeCase("bitvavo", _bitvavo("deposit", "{code}", "50"), ("ADA", "ADJUSTMENT")),
    "bitvavo, a withdrawal": CodeCase("bitvavo", _bitvavo("withdrawal", "{code}", "-50"), ("ADA", "ADJUSTMENT")),
    "cointracking, the coin bought": CodeCase("cointracking", _cointracking("Trade", "5", "{code}", "200", "EUR"), ("ADA", "BUY")),
    "cointracking, the money paid": CodeCase("cointracking", _cointracking("Trade", "5", "ADA", "200", "{code}"), ("EUR", "BUY")),
    "cointracking, the coin sold": CodeCase("cointracking", _cointracking("Trade", "200", "EUR", "5", "{code}"), ("ADA", "SELL")),
    "cointracking, the money received": CodeCase("cointracking", _cointracking("Trade", "200", "{code}", "5", "ADA"), ("EUR", "SELL")),
    "cointracking, a deposit": CodeCase("cointracking", _cointracking("Deposit", "5", "{code}", "", ""), ("ADA", "ADJUSTMENT")),
    "cointracking, a withdrawal": CodeCase("cointracking", _cointracking("Withdrawal", "", "", "5", "{code}"), ("ADA", "ADJUSTMENT")),
    "cointracking, a staking reward": CodeCase("cointracking", _cointracking("Staking", "5", "{code}", "", ""), ("ADA", "REWARD")),
    "delta, the money of a purchase": CodeCase("delta", _delta("BUY", "ADA", "CRYPTO", "800", "{code}"), ("EUR", "BUY")),
    "delta, the money of a sale": CodeCase("delta", _delta("SELL", "ADA", "CRYPTO", "800", "{code}"), ("EUR", "SELL")),
    "delta, the money of a dividend": CodeCase("delta", _delta("DIVIDEND", "SYNT", "STOCK", "8", "{code}"), ("EUR", "DIVIDEND"), "invalid dividend"),
    "delta, a deposit of a coin": CodeCase("delta", _delta("DEPOSIT", "{code}", "CRYPTO"), ("ADA", "ADJUSTMENT")),
    "delta, a withdrawal of a coin": CodeCase("delta", _delta("WITHDRAW", "{code}", "CRYPTO"), ("ADA", "ADJUSTMENT")),
    "delta, a deposit of money": CodeCase("delta", _delta("DEPOSIT", "{code}", "FIAT"), ("EUR", "DEPOSIT")),
}


class TestNeitherACoinNorMoney:
    """Bitvavo, CoinTracking and Delta: every cell that says the coin or the money of a row."""

    @pytest.mark.parametrize("name", CODE_CASES)
    def test_the_same_row_with_a_code_it_takes_is_imported(self, tmp_path: Path, name: str):
        """Guard, green before and after, and the presence barrier of the case below."""
        case = CODE_CASES[name]
        export = BY_NAME[case.name]
        code, tx_type = case.good
        out = _parse(tmp_path, export, export.row, case.with_code(code))

        assert _types(out) == [*export.types, tx_type]
        assert out.warnings == []

    @neither_coin_nor_money
    @pytest.mark.parametrize("name", CODE_CASES)
    def test_the_row_is_listed_and_makes_no_asset(self, tmp_path: Path, name: str, code: str):
        """RED before the change: «XXX» was money, «EURO» and «978» were money the transaction refused."""
        case = CODE_CASES[name]
        export = BY_NAME[case.name]
        good = _parse(tmp_path, export, export.row, export.row)

        out = _parse(tmp_path, export, export.row, case.with_code(code), export.row)

        assert _types(out) == [*export.types] * 2
        assert_left_out(out, {3: case.reason.format(code=code)}, ROWS_UNREADABLE)
        assert [notice.code for notice in out.warnings] == [ROWS_UNREADABLE]
        assert out.extracted_assets == good.extracted_assets, "neither the code nor the security of the row is offered"

    def test_a_delta_stock_whose_ticker_is_the_name_of_a_metal_is_that_stock(self, tmp_path: Path):
        """A ticker is no currency, so the rule does not ask it: RED before the change, when «GOLD» was money, the name of XAU."""
        export = BY_NAME["delta"]
        out = _parse(tmp_path, export, export.row, _delta("DEPOSIT", "GOLD", "STOCK"))

        assert _types(out) == [*export.types, "ADJUSTMENT"]
        assert out.warnings == []
        deposit = out.transactions[-1]
        assert (deposit.quantity, deposit.cash) == (Decimal("2"), None)
        assert out.extracted_assets[deposit.asset_id].extracted_symbol == "GOLD"
