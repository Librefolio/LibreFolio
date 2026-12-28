"""
Test Suite: one broken row never stops the rest of the file — Bitvavo, CoinTracking, Delta, Rabobank and Saxo

What is pinned, per plugin, on a file with a good row, the broken one and another good row:

- a row that ends before a cell the plugin reads (a «Total» line, a cut file) is listed under ``rows_unreadable`` («insufficient
  columns»), wherever it ends; a row that lacks only last columns the plugin does not read is imported as before;
- a cell that says «NaN» where the plugin reads a number, a coin or a currency makes the row unreadable: it is listed with its
  reason, and never imported without the fee or the units the cell was to give. A «NaN» in a cell the plugin does not read
  changes nothing;
- a currency that is no currency (a trade paid in a stablecoin) is listed too;
- the line a notice names is the line of the file, blank lines counted.

RED before the change: every case but CoinTracking's short rows refused the whole file, or imported the row without what it could
not read.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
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
    not_a_number: Dict[int, str]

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
        out = _parse(tmp_path, export, export.row[: export.needed])

        assert _types(out) == [*export.types]
        assert out.warnings == []


@each_export
def test_the_line_named_is_the_line_of_the_file(tmp_path: Path, export: Export):
    """RED before the change, but in CoinTracking: each blank line moved the number of every row after it by one."""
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
