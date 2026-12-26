"""
Which plugins recognise a report, and how much of the file they read to tell. Selector: ``services brim-detection``.

What is tested:

(a) ``SAMPLE_PLUGINS``: for every sample report of the repository, the exact list of plugins that accept it, best match
    first. A change here is a change of what the import wizard offers to the user. A new sample needs its line.
(b) The first rows of a report (``_brim_io.read_head_rows``) are the first rows of the whole read, for every sample.
(c) Excel files that are easy to read wrong from their beginning: a sheet that declares a wrong size, an empty sheet
    before the data, a first sheet whose data start far down, blank rows above the header.
(d) The memory of recognising a large report that belongs to no broker stays far below the size of its whole content.

Pure: the samples and files written under ``tmp_path`` (invented values); no server, no database, no network.
"""

from __future__ import annotations

import csv
import tracemalloc
from pathlib import Path
from typing import Any, List

import openpyxl
import pytest

from backend.app.services.brim.brim_provider import HEAD_SIZE, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io
from backend.test_scripts.brim_samples import SampleDir, declare_sheet_size

SAMPLE_DIR = SampleDir()
MB = 1024 * 1024
#: Above what the head of a file costs (a few MB), far below the whole content of the files of (d), 17 MB and more
MEMORY_CEILING = 12 * MB

#: Sample file -> the plugins that accept it, by detection priority, without their ``broker_`` prefix
SAMPLE_PLUGINS = {
    "avanza-export.csv": "avanza",
    "bitvavo-export.csv": "bitvavo generic_csv",
    "bitvavo-rare-rows.csv": "bitvavo generic_csv",
    "bux-export.csv": "bux",
    "coinbase-export-sell.csv": "coinbase",
    "coinbase-export.csv": "coinbase",
    "cointracking-export.csv": "cointracking generic_csv",
    "cointracking-rare-rows.csv": "cointracking generic_csv",
    "credit_agricole-account.xlsx": "credit_agricole",
    "credit_agricole-conti-contract.csv": "credit_agricole",
    "credit_agricole-conti.csv": "credit_agricole",
    "credit_agricole-conti.xlsx": "credit_agricole",
    "credit_agricole-early-account-1.csv": "credit_agricole",
    "credit_agricole-early-account-2.xlsx": "credit_agricole",
    "credit_agricole-early-securities.xlsx": "credit_agricole",
    "credit_agricole-export.csv": "credit_agricole",
    "credit_agricole-export.xlsx": "credit_agricole",
    "credit_agricole-gap-account-1.xlsx": "credit_agricole",
    "credit_agricole-gap-account-2.xlsx": "credit_agricole",
    "credit_agricole-gap-securities.xlsx": "credit_agricole",
    "credit_agricole-history-account.xlsx": "credit_agricole",
    "credit_agricole-history-securities.xlsx": "credit_agricole",
    "credit_agricole-securities-contract.csv": "credit_agricole",
    "credit_agricole-securities.csv": "credit_agricole",
    "cryptocom-export.csv": "cryptocom",
    "danske_bank-cash.csv": "danske_bank",
    "danske_bank-custody.xlsx": "danske_bank",
    "danske_bank-gap-cash.csv": "danske_bank",
    "danske_bank-gap-custody-1.xlsx": "danske_bank",
    "danske_bank-gap-custody-2.xlsx": "danske_bank",
    "deblock-crypto-transactions.csv": "deblock",
    "degiro-account-en.csv": "degiro",
    "degiro-export.csv": "degiro",
    "delta-export.csv": "delta",
    "delta-rare-rows.csv": "delta",
    "directa-export.csv": "directa",
    "disnat-export.csv": "disnat",
    "etoro-export.csv": "etoro generic_csv",
    "fineco-export.csv": "fineco",
    "fineco_btp_market.csv": "fineco",
    "fineco_btp_placement.csv": "fineco",
    "fineco_variant_a.csv": "fineco",
    "finpension-bvg-export.csv": "finpension",
    "finpension-export.csv": "finpension",
    "freetrade-export-sell.csv": "freetrade",
    "freetrade-export.csv": "freetrade",
    "generic_dates.csv": "generic_csv",
    "generic_fx_tags_cost.csv": "generic_csv",
    "generic_malformed_row.csv": "generic_csv",
    "generic_multilang.csv": "generic_csv",
    "generic_no_asset.csv": "generic_csv",
    "generic_simple.csv": "generic_csv",
    "generic_types.csv": "generic_csv",
    "generic_with_assets.csv": "generic_csv",
    "generic_with_warnings.csv": "generic_csv",
    "ibkr-default-currency-export.csv": "ibkr",
    "ibkr-trades-export.csv": "ibkr",
    "intesa-lista.csv": "intesa",
    "intesa-lista.xlsx": "intesa",
    "intesa-patrimonio.csv": "intesa",
    "intesa-patrimonio.xlsx": "intesa",
    "investengine-export.csv": "investengine",
    "investimental-export.csv": "investimental",
    "parqet-export.csv": "parqet generic_csv",
    "rabobank-export.csv": "rabobank",
    "rabobank-rare-rows.csv": "rabobank",
    "relai-export.csv": "relai",
    "revolut-crypto-export.csv": "revolut generic_csv",
    "revolut-invest-export.csv": "revolut generic_csv",
    "revolut-x-account-statement.csv": "revolut generic_csv",
    "saxo-export.csv": "saxo",
    "saxo-rare-rows.csv": "saxo",
    "scalable-broker-export.csv": "scalable generic_csv",
    "scalable-deposit-export.csv": "scalable_deposit generic_csv",
    "scalable-prime-export.csv": "scalable generic_csv",
    "schwab-export.csv": "schwab generic_csv",
    "swissquote-export.csv": "swissquote",
    "traderepublic-export.csv": "traderepublic",
    "traderepublic-transactions-excel.csv": "traderepublic",
    "traderepublic-transactions.csv": "traderepublic generic_csv",
    "trading212-export.csv": "trading212",
    "xtb-export.xlsx": "xtb",
}


def _samples() -> List[Path]:
    return [path for path in SAMPLE_DIR.rglob("*") if path.suffix in (".csv", ".xlsx")]


def _sample(name: str) -> Path:
    return next(path for path in _samples() if path.name == name)


def _plugins(path: Path) -> str:
    return " ".join(code.removeprefix("broker_") for code in BRIMProviderRegistry.get_compatible_plugins(path))


# =============================================================================
# (a) THE SAMPLES
# =============================================================================


def test_every_sample_has_its_line_and_every_line_its_sample():
    names = [path.name for path in _samples()]
    assert len(names) == len(set(names)), "two samples share a name: the table could not tell them apart"
    assert set(names) == set(SAMPLE_PLUGINS)


@pytest.mark.parametrize("name", sorted(SAMPLE_PLUGINS))
def test_a_sample_is_accepted_by_exactly_these_plugins(name: str):
    assert _plugins(_sample(name)) == SAMPLE_PLUGINS[name]


# =============================================================================
# (b) THE HEAD IS THE BEGINNING OF THE WHOLE
# =============================================================================


def _trimmed(rows: List[List[Any]]) -> List[List[Any]]:
    """The rows without their trailing empty cells: how far a row is filled up is not part of what it says."""
    result = []
    for row in rows:
        cells = list(row)
        while cells and cells[-1] in (None, ""):
            cells.pop()
        result.append(cells)
    return result


@pytest.mark.parametrize("name", sorted(SAMPLE_PLUGINS))
def test_the_head_rows_are_the_first_rows_of_the_whole_read(name: str):
    path = _sample(name)
    whole = _brim_io.read_rows(path)
    for limit in (1, 5, 60):
        assert _trimmed(_brim_io.read_head_rows(path, limit)) == _trimmed(whole[:limit])


def test_the_head_of_a_long_file_ends_at_a_whole_line(tmp_path: Path):
    """The part read is cut at a line end: no row is cut in two, and no accented letter either."""
    path = tmp_path / "long.csv"
    path.write_text("".join(f"{number};perché;così\n" for number in range(60_000)), encoding="utf-8")

    rows = _brim_io.read_head_rows(path, 1_000_000)

    assert 1_000 < len(rows) < 60_000, "premise: the file is longer than its head"
    assert rows == [[str(number), "perché", "così"] for number in range(len(rows))]


@pytest.mark.parametrize("line_end", ["\r", ""], ids=["cr-only", "no-line-end"])
@pytest.mark.parametrize("shift", range(3))
def test_the_cut_never_splits_a_letter(line_end: str, shift: int, tmp_path: Path):
    """With no LF to cut at, a letter of three bytes split in two would turn the whole head to another encoding, the BOM in its header."""
    path = tmp_path / "long.csv"
    path.write_bytes(("Date;Società" + line_end + ";" + "x" * shift + ("€" * 50 + line_end) * 3_000).encode("utf-8-sig"))
    assert path.stat().st_size > HEAD_SIZE, "premise: the file is longer than its head"

    with BRIMProvider._open_head(path) as handle:
        head = handle.read()

    assert head.startswith("Date;Società")
    assert len(head) > 80_000 and set(head[12:]) <= set(";x€\n"), "the head is still read as UTF-8"


def test_the_head_keeps_the_encoding_fallback(tmp_path: Path):
    path = tmp_path / "windows.csv"
    path.write_bytes("Società;Qualità\nPiù;Metà\n".encode("cp1252"))
    assert _brim_io.read_head_rows(path, 5) == [["Società", "Qualità"], ["Più", "Metà"]]


# =============================================================================
# (c) EXCEL FILES EASY TO READ WRONG
# =============================================================================

#: The samples the three plugins that search the first rows of a workbook accept
WORKBOOKS = {
    "intesa-lista.xlsx": "intesa",
    "intesa-patrimonio.xlsx": "intesa",
    "credit_agricole-export.xlsx": "credit_agricole",
    "credit_agricole-account.xlsx": "credit_agricole",
    "directa-export.csv": "directa",
}


def _workbook(name: str) -> openpyxl.Workbook:
    """The sample as a workbook: Directa has no Excel sample, so its CSV rows are written in one."""
    path = _sample(name)
    if path.suffix == ".xlsx":
        return openpyxl.load_workbook(path)
    workbook = openpyxl.Workbook()
    for row in _brim_io.read_rows(path):
        workbook.active.append(row)
    return workbook


@pytest.mark.parametrize("name", sorted(WORKBOOKS))
class TestWorkbooks:
    def test_a_wrong_declared_size_hides_nothing(self, name: str, tmp_path: Path):
        path = tmp_path / "report.xlsx"
        _workbook(name).save(path)
        assert _plugins(path) == WORKBOOKS[name], "premise: the plugin accepts the workbook"
        declare_sheet_size(path, "A1")
        assert _plugins(path) == WORKBOOKS[name]

    def test_an_empty_sheet_before_the_data_is_passed_over(self, name: str, tmp_path: Path):
        path = tmp_path / "report.xlsx"
        workbook = _workbook(name)
        workbook.create_sheet("Empty", 0)
        workbook.save(path)
        assert _plugins(path) == WORKBOOKS[name]

    def test_the_sheet_looked_at_is_the_one_the_import_reads(self, name: str, tmp_path: Path):
        """The import takes the first sheet with data, however far down: a plugin offered for the second one would then fail."""
        path = tmp_path / "report.xlsx"
        workbook = _workbook(name)
        workbook.create_sheet("Late", 0).cell(500, 1, "a note")
        workbook.save(path)
        assert _brim_io.read_rows(path)[499][0] == "a note", "premise: the import reads the sheet of the note"
        assert _plugins(path) == ""

    def test_blank_rows_above_the_header(self, name: str, tmp_path: Path):
        path = tmp_path / "report.xlsx"
        workbook = _workbook(name)
        workbook.worksheets[0].insert_rows(1, 5)
        workbook.save(path)
        assert _plugins(path) == WORKBOOKS[name]


# =============================================================================
# (d) THE MEMORY
# =============================================================================


def _row(number: int) -> List[str]:
    return [f"{number % 28 + 1:02d}/03/2026", f"invented {number}", f"text {number * 7919}", f"{number * 31 % 9973},25", f"{number * 17 % 9001},50", f"note {number * 104729}"]


def _large_csv(path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow([f"Column {letter}" for letter in "ABCDEF"])
        writer.writerows(_row(number) for number in range(30_000))


def _one_line_csv(path: Path) -> None:
    path.write_bytes(b"a;b;c;" * 110_000)


def _large_xlsx(path: Path) -> None:
    workbook = openpyxl.Workbook(write_only=True)
    sheet = workbook.create_sheet("Report")
    sheet.append([f"Column {letter}" for letter in "ABCDEF"])
    for number in range(3_500):
        sheet.append(_row(number))
    workbook.save(path)


@pytest.mark.parametrize(
    ("name", "write"),
    [pytest.param("large.csv", _large_csv, id="csv"), pytest.param("one-line.csv", _one_line_csv, id="one-line-csv"), pytest.param("large.xlsx", _large_xlsx, id="xlsx")],
)
def test_recognising_a_large_report_does_not_read_it_whole(name: str, write: Any, tmp_path: Path):
    path = tmp_path / name
    write(path)
    BRIMProviderRegistry.get_compatible_plugins(_sample("intesa-lista.xlsx"))  # what the first call loads is not the file's cost

    tracemalloc.start()
    try:
        found = BRIMProviderRegistry.get_compatible_plugins(path)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    print(f"{name}: {path.stat().st_size / MB:.1f} MB on disk, peak {peak / MB:.1f} MB")
    assert found == [], "premise: the report belongs to no broker"
    assert peak < MEMORY_CEILING, f"peak {peak / MB:.1f} MB for a file of {path.stat().st_size / MB:.1f} MB"
