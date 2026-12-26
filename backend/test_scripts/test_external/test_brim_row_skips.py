"""
Test Suite: the rows a BRIM plugin leaves out — «known rows quietly, unknown rows loudly» (W-B86, D-W85-4)

The developer's principle (19/10/2026, skill ``brim-plugin`` rule 10): a row the plugin knows it can drop is dropped without a
word (at most a log line). A row it does not recognise, cannot read, or whose economic effect it does not import is left out
WITH a ``severity="warning"`` notice whose ``context["report_issue"]`` is True: the wizard then shows «open an issue on GitHub»,
so the users become the canaries of a broker whose export changes.

What is pinned:

- A. the shared helper ``_brim_io.RowSkips`` (already written, so these are guards): grouping, order, context, evidence shape,
  short rows padded, nothing collected → no notice;
- B. the rows each in-scope plugin leaves out, one small file per case (a sample of ``sample_reports/`` with one row appended, found
  by its file LINE NUMBER, never by position or wording): the code of the notice, ``report_issue``, no transaction from the row;
  the rows that stay silent; the version bumps; the samples (which rows each lists, and that a normal row still imports); a plain
  string warning that is not one of the rows above is unchanged;
- C. the contract, over EVERY registered plugin: it is either in ``ROW_SKIPS_BY_PLUGIN`` (and obeys it) or in ``ROW_SKIPS_PENDING``
  (the beta decision of 19/10/2026: W-B86 covers only the stable plugins), never both, never neither;
- D. the four catalogue keys the two shared codes need, in EN/IT/FR/ES.

DEGIRO and Scalable also have their own files (``test_brim_degiro.py``, ``test_brim_scalable.py``) for the cases that need their
synthetic writers; Danske Bank has its own cure and test (``test_brim_danske_bank.py``).

PURE: samples and files written in ``tmp_path``, no server, no database, no network, no clock.
"""

from __future__ import annotations

import atexit
import csv
import functools
import hashlib
import io
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import pytest

from backend.app.schemas.brim import BRIMNotice, BRIMParseOutput
from backend.app.services.brim.combined_files import write_combined_csv
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as brim_io
from backend.test_scripts.brim_samples import SampleDir
from scripts.i18n_catalog import load_catalog

# =============================================================================
# CONSTANTS
# =============================================================================

SAMPLE_DIR = SampleDir()
BROKER_ID = 1
ROWS_NOT_RECOGNIZED = "rows_not_recognized"
ROWS_UNREADABLE = "rows_unreadable"
SHARED_CODES = (ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE)
UI_LANGUAGES = ("en", "it", "fr", "es")

# The plugins W-B86 and D-W85-4 cover, and the plugin that has its own cure and test.
OWN_CODE_DANSKE = "broker_danske_bank"

# The plugins the beta decision of 19/10/2026 left out («only the stable plugins»): their rows left out are not classified yet.
# Lot L10 (developer decision 15/12/2026) reverses it plugin by plugin: a beta plugin leaves its rows out through RowSkips as the stable ones do
# (and ``parse_file`` marks its notices ``beta``, see test_brim_beta_importers.py). Avanza, Bux and Disnat have moved to ROW_SKIPS_BY_PLUGIN; lot L11 moves Freetrade and Coinbase;
# lane K3b moves Bitvavo and eToro; lane K3c G5 moves Crypto.com, CoinTracking and Delta; lane K3c G6 moves Investimental.
ROW_SKIPS_PENDING = frozenset(
    {
        "broker_generic_csv",
    }
)

# The version each plugin bumps to (the output for the same file changes: its notices). DEGIRO and Scalable pin theirs in their own files.
# W-B87 block 1 (rows with an economic effect imported): Revolut 1.3.0, Trading 212 1.2.0, eToro 1.3.0, Swissquote 1.2.0 (their output now holds the new transactions); eToro 1.4.0 (lot W5-2c: the overnight refund is an INTEREST), 1.5.0 (the charges of a position are linked to it).
NEW_VERSIONS = {
    "broker_credit_agricole": "2.2.0",  # W5-7: a report-set plugin (the securities and the account exports imported together); 2.1.0 project 66 P2b: its charges are linked
    "broker_directa": "1.2.1",  # project 66 P3 (1.2.0): «Rit.provento etf» is a TAX, the charges are linked; lane K3c G1 (1.2.1): the whole-file warning is the shared English coded one
    "broker_revolut": "1.5.1",  # project 66 P4 (1.4.0): the fee is linked to its trade; #90 (1.5.0): Revolut X's dates, staking rewards imported, Stake/Unstake and near-midnight info notes; lane K3c G4 (1.5.1): no plain string is left, every row it leaves out is a RowSkips notice
    "broker_trading212": "1.3.1",  # project 66 P4 (1.3.0): the withholding is linked to its dividend; lane K3c G1 (1.3.1): unknown action, invalid date and missing asset are RowSkips notices
    "broker_etoro": "1.5.0",  # the fees and taxes of a position are linked to its Open Position (Position ID)
    "broker_traderepublic": "1.4.0",  # lane 73: the Transaction export; 1.3.0 project 66 P2a: its charges are linked; 1.4.0 lane K3 L9 (#90): a crypto FREE_RECEIPT delivery is a REWARD
    "broker_swissquote": "1.5.0",  # 1.3.0 P5b: the costs of a trade, a deposit or a withdrawal are a linked FEE; 1.4.0: debit interest is a FEE; 1.5.0: costs above the proceeds keep the sign
    "broker_ibkr": "1.2.1",  # project 66 P4 (1.2.0): the commission is linked to its trade; lane K3c G1 (1.2.1): the whole-file warning is the coded no_valid_transactions
    "broker_fineco": "1.6.1",  # project 66 P2a (1.6.0): the commission is linked to its trade; lane K3c G1 (1.6.1): the whole-file warning is coded
    "broker_intesa": "1.1.1",  # lane 82 LABELS (1.1.0): leaves the beta, RowSkips for the rows left out; lane K3c G6 (1.1.1, D6): its five Italian notes are coded with an English fallback
    "broker_xtb": "2.1.1",  # lane 83: the History report workbook only, RowSkips for the rows left out; 2.1.0 lot 83-B: the cash keeps the sign of Amount; 2.1.1 lane K3b-L: «no valid transactions» is coded
    "broker_avanza": "1.4.0",  # lane K3 L10 (1.3.2): the rows it leaves out are RowSkips notices; L11 (1.4.0): a row with an amount and no currency is left out, not guessed SEK
    "broker_bux": "1.3.0",  # lane K3 L10 (1.2.2): the same; L11 (1.3.0): a row with an amount and no (or no readable) currency is left out, not guessed EUR
    "broker_freetrade": "1.4.0",  # lane K3 L11: RowSkips for the rows it leaves out, a row with an amount and no currency is left out (not GBP), the file-level notice is coded
    "broker_coinbase": "1.3.0",  # lane K3 L11: the same (EUR was the guess); it was 1.2.0 before the lot
    "broker_disnat": "1.0.2",  # lane K3 L10: the same
    "broker_finpension": "1.1.1",  # lane K3c G2: the rows it leaves out are RowSkips notices, the whole-file warning is the coded no_valid_transactions
    "broker_investengine": "1.0.1",  # lane K3c G2: the same
    "broker_rabobank": "1.1.0",  # lane K3c G2: the same; then a MINOR bump, a row stops being imported (a sign its type does not explain)
    "broker_relai": "1.1.1",  # lane K3c G3: the rows it leaves out are RowSkips notices, the whole-file warning is the coded no_valid_transactions
    "broker_parqet": "1.1.1",  # lane K3c G3: the same
    "broker_saxo": "1.2.0",  # lane K3c G4: a MINOR bump, a row stops being imported (a trade whose event currency differs from the instrument currency, D2); the rows it leaves out are RowSkips notices
    "broker_schwab": "1.2.0",  # lane K3c G3: the same; not bumped again: one bump per release, P5a (it was bumped to 1.2.0 for the linked fee)
    "broker_cryptocom": "1.1.1",  # lane K3c G5: RowSkips for the rows it leaves out; internal transfers and lockups silent (D3); the reward without units is coded (D5)
    "broker_cointracking": "1.3.0",  # a MINOR bump since a row stops being imported or is read as another thing (a fee it cannot read, SOL as a coin); lane K3c G5: RowSkips for the rows it leaves out, the crypto fee note coded, the «Summary» lines gone
    "broker_delta": "1.2.0",  # lane K3c G5: a MINOR bump, a row stops being imported (a crypto-to-crypto BUY/SELL, D1); RowSkips, the crypto fee note coded, no «Summary» lines
    "broker_investimental": "1.3.1",  # lane K3c G6: cancelled, expired and never executed orders silent; an unreadable row or order is RowSkips; the notes on imported orders coded; no «Summary» lines
}


# =============================================================================
# HELPERS
# =============================================================================


def _plugin(code: str):
    """The registered plugin ``code``; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(code)
    assert plugin is not None, f"no BRIM plugin is registered as {code}"
    return plugin


def _registered() -> List[str]:
    BRIMProviderRegistry.auto_discover()
    return sorted(BRIMProviderRegistry._providers)


_COMBINED_FOLDER: List[Path] = []


def _parse_member(code: str, path: Path, folder: Path) -> BRIMParseOutput:
    """The parse of a file of a report-set plugin: a member is never parsed alone (``BRIMSetRequiredError``), so it is the only member
    of a set, combined by the plugin and written by the core as the set API does; the notices cite lines of that combined file."""
    plugin = _plugin(code)
    role = plugin.detect_role(path)
    assert role is not None, f"{code} reads {path.name} as no role of its set"
    combined = folder / f"{path.stem}-{role}-combined.csv"
    write_combined_csv(combined, plugin.combine({role: [path]}))
    return plugin.parse(combined, broker_id=BROKER_ID)


@functools.cache
def _parse_sample(code: str, name: str) -> BRIMParseOutput:
    """The plugin's parse of an untouched sample (cached: a sample never changes inside a run); a report-set plugin's sample is a member, parsed as a set of one."""
    if _plugin(code).report_roles:
        if not _COMBINED_FOLDER:
            _COMBINED_FOLDER.append(Path(tempfile.mkdtemp(prefix="lf-row-skips-combined-")))
            atexit.register(shutil.rmtree, _COMBINED_FOLDER[0], True)
        return _parse_member(code, SAMPLE_DIR / name, _COMBINED_FOLDER[0])
    return _plugin(code).parse(SAMPLE_DIR / name, broker_id=BROKER_ID)


def _physical_lines(name: str) -> List[str]:
    """The lines of a sample as the file has them (BOM dropped), the first one being line 1."""
    return (SAMPLE_DIR / name).read_bytes().decode("utf-8-sig").splitlines()


def _listing(out: BRIMParseOutput, code: str, line: int) -> List[Tuple[BRIMNotice, List[str]]]:
    """The notices of ``code`` whose evidence lists file line ``line``, each with the evidence row of that line."""
    found = []
    for notice in out.warnings:
        if notice.code != code:
            continue
        for evidence in notice.evidence:
            for number, cells in zip(evidence.row_numbers, evidence.rows, strict=False):
                if number == line:
                    found.append((notice, list(cells)))
    return found


def _lines_of(out: BRIMParseOutput, code: str) -> List[int]:
    """Every file line the notices of ``code`` list, sorted."""
    return sorted(number for notice in out.warnings if notice.code == code for evidence in notice.evidence for number in evidence.row_numbers)


# =============================================================================
# A. THE SHARED HELPER — guards, GREEN today
# =============================================================================

HEADERS = ["Date", "Type", "Amount"]


class TestRowSkipsHelper:
    """A — ``RowSkips`` groups the rows a plugin leaves out into at most two notices, ``rows_not_recognized`` first, each a warning that asks for a report."""

    def test_the_two_codes_are_the_shared_ones(self):
        assert (brim_io.ROWS_NOT_RECOGNIZED, brim_io.ROWS_UNREADABLE) == (ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE)

    def test_nothing_collected_gives_no_notice(self):
        skips = brim_io.RowSkips(HEADERS)

        assert (bool(skips), skips.count(), skips.count(ROWS_NOT_RECOGNIZED), skips.count(ROWS_UNREADABLE), skips.notices()) == (False, 0, 0, 0, [])

    def test_a_collected_row_is_counted_by_code_and_in_total(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unreadable(9, ["x", "y", "z"], "a date")
        skips.unknown(4, ["a", "b", "c"], "b")
        skips.unknown(6, ["a", "b2", "c"], "b2")

        assert (bool(skips), skips.count(), skips.count(ROWS_NOT_RECOGNIZED), skips.count(ROWS_UNREADABLE)) == (True, 3, 2, 1)

    def test_the_notices_are_grouped_by_code_unknown_first_whatever_the_order_of_collection(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unreadable(9, ["09/01", "Buy", "abc"], "amount")
        skips.unknown(4, ["04/01", "Zorglub", "1"], "Zorglub")
        skips.unreadable(7, ["07/01", "Buy", ""], "amount")

        notices = skips.notices()

        assert [notice.code for notice in notices] == [ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE]
        assert [[number for evidence in notice.evidence for number in evidence.row_numbers] for notice in notices] == [[4], [9, 7]], "the rows keep the order they were collected in"

    def test_each_notice_is_a_warning_that_asks_for_a_report_with_its_count(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unknown(4, ["04/01", "Zorglub", "1"], "Zorglub")
        skips.unknown(5, ["05/01", "Zorglub", "2"], "Zorglub")
        skips.unreadable(9, ["09/01", "Buy", "abc"], "amount")

        by_code = {notice.code: notice for notice in skips.notices()}

        assert {code: (notice.severity, notice.context) for code, notice in by_code.items()} == {
            ROWS_NOT_RECOGNIZED: ("warning", {"count": 2, "report_issue": True}),
            ROWS_UNREADABLE: ("warning", {"count": 1, "report_issue": True}),
        }
        assert all(notice.message.strip() for notice in by_code.values()), "an English fallback message"

    def test_the_evidence_is_one_table_with_the_header_a_reason_column_and_the_cells_as_text(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unknown(4, ["04/01", None, 12], "the type")

        (notice,) = skips.notices()

        assert len(notice.evidence) == 1
        evidence = notice.evidence[0]
        assert (evidence.title, evidence.headers, evidence.rows, evidence.row_numbers) == ("", [*HEADERS, "Reason"], [["04/01", "", "12", "the type"]], [4])
        assert evidence.comment and evidence.comment.strip(), "a table without a comment is a grid of numbers"

    def test_a_row_shorter_than_the_header_is_padded_with_empty_cells(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unreadable(3, ["only"], "fewer columns than the header")

        (notice,) = skips.notices()

        assert notice.evidence[0].headers == [*HEADERS, "Reason"]
        assert notice.evidence[0].rows == [["only", "", "", "fewer columns than the header"]]

    def test_a_row_longer_than_the_header_gets_numbered_headers_and_the_others_are_padded(self):
        skips = brim_io.RowSkips(HEADERS)
        skips.unknown(3, ["a", "b", "c", "d", "e"], "wide")
        skips.unknown(4, ["a"], "narrow")

        (notice,) = skips.notices()
        evidence = notice.evidence[0]

        assert evidence.headers == [*HEADERS, "#4", "#5", "Reason"]
        assert evidence.rows == [["a", "b", "c", "d", "e", "wide"], ["a", "", "", "", "", "narrow"]]
        assert all(len(row) == len(evidence.headers) for row in evidence.rows), "every row is as wide as its headers"

    def test_a_helper_without_headers_numbers_every_column(self):
        skips = brim_io.RowSkips()
        skips.unknown(2, ["a", "b"], "no header")

        (notice,) = skips.notices()

        assert notice.evidence[0].headers == ["#1", "#2", "Reason"]


# =============================================================================
# B. THE ROWS EACH PLUGIN LEAVES OUT
# =============================================================================

Row = Union[Sequence[str], Mapping[str, str]]


@dataclass(frozen=True)
class SkipCase:
    """One row appended to a sample, and what the plugin owes for it.

    ``row`` is the cells of the new line, or a ``{column name: value}`` dict laid out under the sample's first line (the names are
    compared lowercase, a column the dict does not name is empty). ``code`` is the notice the row must be listed under, with
    ``severity``; ``extra_transactions`` is how many transactions the row gives (0: left out; 1: imported, but a part of it is not);
    ``reason_has`` is a lowercase text the reason of the evidence row must hold (the shared codes only). ``marker`` is set for a
    report-set plugin: the file with the row is a member parsed as a set of one, the notices cite lines of the COMBINED file, and
    ``marker`` is the text that finds the row's line there.
    """

    id: str
    plugin: str
    sample: str
    row: Row
    code: str
    kind: str = "unknown"
    delimiter: str = ";"
    severity: str = "warning"
    extra_transactions: int = 0
    reason_has: Optional[str] = None
    marker: Optional[str] = None


@dataclass(frozen=True)
class SilentCase:
    """A row the plugin knows it can drop: no transaction, and not a word in any notice."""

    id: str
    plugin: str
    sample: str
    row: Row
    delimiter: str = ","


@dataclass(frozen=True)
class OnlyRowCase:
    """A file with the sample's first ``keep_lines`` lines and one row: no transaction at all, so a file level notice is left that is none of the rows' business."""

    id: str
    plugin: str
    sample: str
    row: Row
    keep_lines: int
    delimiter: str
    message_has: str
    #: The code of the whole-file notice: ``no_valid_transactions`` (lane K3c G1), or a plugin's own (Intesa). No plugin writes it as a plain string
    #: (``legacy``) since lane K3b-L, so the code has no default.
    code: str


def _first_line_cells(sample: str, delimiter: str) -> List[str]:
    return next(csv.reader([_physical_lines(sample)[0]], delimiter=delimiter))


def _row_cells(sample: str, row: Row, delimiter: str) -> List[str]:
    """The cells of a case's row: as given, or by column name under the first line of the sample."""
    if not isinstance(row, Mapping):
        return list(row)
    values = {name.strip().lower(): value for name, value in row.items()}
    return [values.get(name.strip().lower(), "") for name in _first_line_cells(sample, delimiter)]


def _write_with_row(folder: Path, sample: str, row: Row, delimiter: str, *, keep_lines: Optional[int] = None) -> Tuple[Path, int]:
    """The sample, or its first ``keep_lines`` lines, plus one row; returns the file and the 1-based line of the new row."""
    raw = (SAMPLE_DIR / sample).read_bytes()
    if keep_lines is not None:
        raw = b"".join(raw.splitlines(keepends=True)[:keep_lines])
    if not raw.endswith(b"\n"):
        raw += b"\n"
    buffer = io.StringIO()
    csv.writer(buffer, delimiter=delimiter, lineterminator="\n").writerow(_row_cells(sample, row, delimiter))
    path = folder / sample
    path.write_bytes(raw + buffer.getvalue().encode("utf-8"))
    return path, raw.count(b"\n") + 1


# --- the rows -----------------------------------------------------------------------------------------------------------------------------------


def _degiro_row(description: str, day: str = "22-09-2025") -> List[str]:
    """A 12-column Account Statement row: date, time, value date, product, ISIN, description, FX, change currency, amount, balance currency, balance, Order Id."""
    return [day, "10:00", day, "", "", description, "", "EUR", "5,00", "EUR", "100,00", ""]


_DIRECTA_ROW = ["27-12-2024", "27-12-2024", "Provento etf", "IEMB", "IE00B2NPKV68", "YYYYYYY", "ISHARES JPMORGAN", "0", "20.95", "0", "EUR", ""]
_SWISSQUOTE_ROW = ["10-08-2022 15:30:02", "113947121", "Buy", "ORFN", "CONSTRAINED CAPITAL", "US8863645383", "200.0", "19.85", "5.96", "0.00", "-3975.96", "168660.08", "USD"]
_IBKR_ROW = ["BUY", "20240130", "US0378331005", "5", "190", "950", "USD", "-1", "USD"]
# A Fineco «Movimenti Dossier Titoli» row (15 cells, the sample's header is physical line 6): a settled purchase, long past, so the N74 rule «only settled rows» never leaves it out first.
_FINECO_ROW = ["15/01/2024", "17/01/2024", "Compravendita titoli", "ISHARES MSCI WORLD ACC", "IE00B4L5Y983", "A", "5", "EUR", "106.30000", "", "531.50", "", "", "", "2.95"]
_TR_ROW = ["2025-02-03", "Aankoop", "-10", "Test fund", "IE00BKX55T58", "1", "", ""]
# A buy of the Transaction export (lane 73), laid out by column name under the clean sample's header
_TRX_ROW = {
    "datetime": "2025-04-01T09:00:00.000Z",
    "date": "2025-04-01",
    "account_type": "DEFAULT",
    "category": "TRADING",
    "type": "BUY",
    "asset_class": "STOCK",
    "name": "Test stock",
    "symbol": "US0378331005",
    "shares": "1.0000000000",
    "price": "100.0000000000",
    "amount": "-100.00",
    "currency": "EUR",
    "description": "Buy trade test",
    "transaction_id": "00000000-0000-4000-8000-0000000000f1",
}
_TRX = "traderepublic-transactions.csv"


def _with(cells: Sequence[str], **positions: str) -> List[str]:
    """``cells`` with the cells at the given 0-based positions replaced (``c3="x"`` is position 3)."""
    changed = list(cells)
    for key, value in positions.items():
        changed[int(key[1:])] = value
    return changed


# A Deblock onramp (1.0.0), laid out by column name under the sample's header: 10 EUR for a little BTC, no fee
_DEBLOCK_ROW = {
    "External ID": "dbk-rowskip",
    "Transaction Timestamp": "2026-10-20T09:00:00Z",
    "Timezone": "UTC",
    "Transaction Type": "Trade",
    "Transaction Description": "onramp",
    "Amount Sent": "10.00",
    "Currency Sent": "EUR",
    "Amount Received": "0.0001",
    "Currency Received": "BTC",
}
_DEBLOCK = "deblock-crypto-transactions.csv"

# An Intesa Sanpaolo movements row (the «Lista Operazione» export, ``;``-separated, header on physical line 9 after a preamble, so a
# row is a list, never a dict laid under the first line): a coupon, the 8 named columns and the two empty trailing cells of the sample.
_INTESA_ROW = ["15/07/2026", "Cedole", "Cedole Su EUR 35.00000 BTPIT 28GN30 160", "Conto 0000/00000000", "CONTABILIZZATO", "Interessi e cedole", "EUR", "122,5", "", ""]
_INTESA = "intesa-lista.csv"

# Avanza, Bux and Disnat (lane K3 L10), laid out by column name under the header of the sample: a deposit each, which imports as it is.
# Each case changes one field, so the reason of the notice names that field.
_AVANZA_ROW = {"Datum": "2025-04-01", "Konto": "Synthetic", "Typ av transaktion": "Insättning", "Värdepapper/beskrivning": "Synthetic movement", "Belopp": "100", "Transaktionsvaluta": "SEK"}
_AVANZA = "avanza-export.csv"
_BUX_ROW = {"Transaction Time (CET)": "2025-04-01 10:00:00.000000", "Transaction Category": "transfers", "Transaction Type": "SEPA Deposit", "Transaction Amount": "100", "Transaction Currency": "EUR"}
_BUX = "bux-export.csv"
_DISNAT_ROW = {"Date de transaction": "2025-04-01", "Date de règlement": "2025-04-01", "Type de transaction": "DEPOT", "Description": "Synthetic movement", "Quantité": "0", "Montant de l'opération": "100", "Devise du compte": "CAN"}
_DISNAT = "disnat-export.csv"

# Freetrade and Coinbase (lane K3 L11), laid out by column name under the header of the sample: a deposit (Freetrade) and a buy (Coinbase), which import as they are.
_FREETRADE_ROW = {"Title": "Synthetic movement", "Type": "TOP_UP", "Timestamp": "2025-04-01T10:00:00.000Z", "Account Currency": "GBP", "Total Amount": "100"}
_FREETRADE = "freetrade-export.csv"
_COINBASE_ROW = {
    "ID": "synthetic",
    "Timestamp": "2025-04-01 10:00:00 UTC",
    "Transaction Type": "Buy",
    "Asset": "BTC",
    "Quantity Transacted": "0.5",
    "Price Currency": "EUR",
    "Price at Transaction": "€1.00",
    "Total (inclusive of fees and/or spread)": "€70.00",
    "Fees and/or Spread": "€0.00",
}
_COINBASE = "coinbase-export.csv"

# Bitvavo and eToro (lane K3b, 15/12/2026), laid out by column name under the header of the sample: a fiat deposit each, which imports as it is.
_BITVAVO_ROW = {"Timezone": "Europe/Amsterdam", "Date": "2025-04-01", "Time": "10:00:00", "Type": "deposit", "Currency": "EUR", "Amount": "100", "Status": "Completed"}
_BITVAVO = "bitvavo-export.csv"
_ETORO_ROW = {"Date": "01/04/2025 10:00:00", "Type": "Deposit", "Details": "-", "Amount": "100.00", "Units": "-", "Position ID": "-"}
_ETORO = "etoro-export.csv"

# Finpension, InvestEngine and Rabobank (lane K3c G2), laid out by column name under the header of the sample: a buy each, which imports as it is.
_FINPENSION_ROW = {"Date": "2025-02-03", "Category": "Buy", "Asset Name": "Synthetic fund", "ISIN": "CH0000000001", "Number of Shares": "1.000000", "Asset Currency": "CHF", "Cash Flow": "-10.00"}
_FINPENSION = "finpension-export.csv"
_INVESTENGINE_ROW = {
    "Security / ISIN": "Synthetic fund / ISIN IE0000000001",
    "Transaction Type": "Buy",
    "Quantity": "1.5",
    "Share Price": "£10.00",
    "Total Trade Value": "£15.00",
    "Trade Date/Time": "03/02/25 10:00:00",
    "Settlement Date": "05/02/25",
    "Broker": "None",
}
_INVESTENGINE = "investengine-export.csv"
_RABOBANK_ROW = {
    "Portefeuille": "12345678",
    "Naam": "Synthetic fund",
    "Datum": "03-02-2025",
    "Type mutatie": "Koop Fondsen",
    "Valuta mutatie": "EUR",
    "Volume": "1,5",
    "Koers": "10,00",
    "Valuta koers": "EUR",
    "Waarde": "15,00",
    "Bedrag": "-15,00",
    "Isin code": "NL0000000001",
}
_RABOBANK = "rabobank-export.csv"

# Saxo (lane K3c G4, beta), laid out by column name under the header of the sample: a buy that imports as it is (the event names the instrument currency).
_SAXO_ROW = {
    "Trade Date": "02-Apr-2025",
    "Value Date": "04-Apr-2025",
    "Type": "Trade",
    "Instrument": "Synthetic ETF",
    "Instrument ISIN": "IE0000000001",
    "Instrument currency": "EUR",
    "Exchange Description": "Euronext Amsterdam",
    "Instrument Symbol": "SYNT:xams",
    "Event": "Buy 2 @ 10.00 EUR",
    "Amount": "-20.00",
    "Conversion Rate": "1",
}
_SAXO = "saxo-export.csv"

# Revolut (lane K3c G4, stable), laid out by column name under the header of each sample: an Invest buy and a Crypto buy, which import as they are.
_REVOLUT_INVEST_ROW = {"Date": "2024-01-15T10:00:00.000Z", "Ticker": "AAPL", "Type": "BUY - MARKET", "Quantity": "1", "Price per share": "$100.00", "Total Amount": "$100.00", "Currency": "USD", "FX Rate": "1.0"}
_REVOLUT_INVEST = "revolut-invest-export.csv"
_REVOLUT_CRYPTO_ROW = {"Symbol": "BTC", "Type": "Buy", "Quantity": "0.001", "Price": "€50,000.00", "Value": "€50.00", "Fees": "€0.00", "Date": "Mar 8, 2022, 2:08:54 PM"}
_REVOLUT_CRYPTO = "revolut-crypto-export.csv"

# Relai, Parqet and Schwab (lane K3c G3), laid out by column name under the header of the sample: a buy each, which imports as it is.
_RELAI_ROW = {
    "Date": "2025-04-01T10:00:00Z",
    "Transaction Type": "Buy",
    "BTC Amount": "0.001",
    "BTC Price": "50000",
    "Currency Pair": "BTC/EUR",
    "Fiat Amount (excl. fees)": "50.00",
    "Fiat Currency": "EUR",
    "Fee": "0.00",
    "Fee Currency": "EUR",
    "Operation ID": "synthetic1",
}
_RELAI = "relai-export.csv"
_PARQET_ROW = {
    "datetime": "2025-04-01T07:00:00.000Z",
    "date": "01.04.2025",
    "time": "09:00:00",
    "price": "10,00",
    "shares": "1",
    "amount": "10",
    "tax": "0",
    "fee": "0",
    "type": "Buy",
    "broker": "synthetic",
    "assettype": "Security",
    "identifier": "LU0000000001",
    "currency": "EUR",
    "holdingname": "Synthetic fund",
}
_PARQET = "parqet-export.csv"
_SCHWAB_ROW = {"Date": "04/01/2025", "Action": "Buy", "Symbol": "SYN", "Description": "Synthetic fund", "Quantity": "1", "Price": "$10.00", "Amount": "-$10.00"}
_SCHWAB = "schwab-export.csv"

# Crypto.com, CoinTracking and Delta (lane K3c G5, beta). Crypto.com and Delta laid out by column name under the header of the sample: a buy each,
# which imports as it is. CoinTracking reads its columns by index and repeats «Cur.» three times, so its row is a list (Type, Buy, Cur., Sell,
# Cur., Fee, Cur., Exchange, Group, Comment, Date, Tx-ID): a buy of BTC paid in EUR, no fee.
_CRYPTOCOM_ROW = {
    "Timestamp (UTC)": "2025-04-01 10:00:00",
    "Transaction Description": "Synthetic buy",
    "Currency": "BTC",
    "Amount": "0.001",
    "Native Currency": "EUR",
    "Native Amount": "50.00",
    "Transaction Kind": "crypto_purchase",
}
_CRYPTOCOM = "cryptocom-export.csv"
_COINTRACKING_ROW = ["Trade", "0.001", "BTC", "50.00", "EUR", "", "", "Kraken", "", "", "2025-04-01 10:00:00", ""]
_COINTRACKING = "cointracking-export.csv"
_DELTA_ROW = {"Date": "2025-04-01 15:00:00-04:00", "Way": "BUY", "Base amount": "1", "Base currency (name)": "AAPL", "Base type": "STOCK", "Quote amount": "100", "Quote currency": "USD", "Exchange": "Nasdaq", "Notes": "Synthetic buy"}
_DELTA = "delta-export.csv"

# Investimental (lane K3c G6, beta), laid out by column name under the header of the sample: each row is a whole order of one row (an Order ID the
# sample does not have). The good shape is a «New» row that already closes the order (``Inactive``) with a trade id: executed, its start in the file,
# BUY 10 for 100. Each case changes the fields that make the plugin unable to read it, or that make it an order the plugin knows it may drop.
_INVESTIMENTAL_ROW = {
    "Order ID": "99000",
    "Order Number": "599000",
    "Side": "Buy",
    "Exchange": "BVB",
    "Symbol": "INVZ",
    "Market": "REGS",
    "Price": "10.000000",
    "Volume": "10",
    "Value": "100.000000",
    "Fee": "0",
    "Account Name": "TEST ACCOUNT [RON]",
    "Last Trade ID": "999",
    "Status": "Inactive",
    "Update Type": "New",
    "Update Time": "2024-12-02 10:00:00",
}
_INVESTIMENTAL = "investimental-export.csv"
# The order is never executed: no trade id, still open (the shape a silent order and the only-row file start from)
_INVESTIMENTAL_OPEN = {**_INVESTIMENTAL_ROW, "Last Trade ID": "0", "Status": "Active"}

_SCALABLE_ROW = {"date": "2026-05-04", "time": "10:00:00", "reference": "SCALROWSKIP1", "description": "Synthetic movement", "assetType": "Cash", "type": "Deposit", "amount": "100", "currency": "EUR", "lf_id": "synthSKIP000000001", "lf_account_index": "1"}

SKIP_CASES: Tuple[SkipCase, ...] = (
    # --- DEGIRO: six codes of its own, all with report_issue; one small statement per code is in test_brim_degiro.py
    SkipCase("degiro-unknown-description", "broker_degiro", "degiro-account-en.csv", _degiro_row("Zorglub bonification"), "degiro_unknown_rows"),
    SkipCase("degiro-unreadable-date", "broker_degiro", "degiro-account-en.csv", _degiro_row("iDEAL Deposit", day="99-99-2025"), "degiro_unknown_rows", kind="unreadable"),
    # --- Crédit Agricole: three codes of its own get report_issue (a member of the set: parsed as a set of one, the line is the combined file's)
    SkipCase("ca-securities-unknown-causale", "broker_credit_agricole", "credit_agricole-export.csv", ["12/07/2026", "FONDO PROVA", "EUR", "CAUSALE MAI VISTA", "10,00", "EUR", "1", "5", "50,00", "12/07/2026"], "ca_securities_unknown_causale", marker="CAUSALE MAI VISTA"),
    SkipCase("ca-account-invalid-amount", "broker_credit_agricole", "credit_agricole-conti.csv", ["12/07/2026", "12/07/2026", "ACCREDITO EMOLUMENTI", "PROVA", "'abc", "EUR"], "ca_account_invalid_amount", kind="unreadable", marker="'abc"),
    SkipCase("ca-account-unknown-causale", "broker_credit_agricole", "credit_agricole-conti.csv", ["12/07/2026", "12/07/2026", "OPERAZIONE MAI VISTA", "QUALCOSA DI NUOVO", "'-250,00", "EUR"], "ca_unknown_causale", severity="info", extra_transactions=1, marker="QUALCOSA DI NUOVO"),
    # --- Scalable: a status nobody knows is unknown, an empty one is unreadable (the known not-executed ones are silent: test_brim_scalable.py)
    SkipCase("scalable-unknown-status", "broker_scalable", "scalable-prime-export.csv", {**_SCALABLE_ROW, "status": "On hold"}, ROWS_NOT_RECOGNIZED, reason_has="on hold"),
    SkipCase("scalable-empty-status", "broker_scalable", "scalable-prime-export.csv", {**_SCALABLE_ROW, "status": ""}, ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("scalable-unreadable-date", "broker_scalable", "scalable-prime-export.csv", {**_SCALABLE_ROW, "status": "Executed", "date": ""}, "scalable_unreadable_rows", kind="unreadable"),
    SkipCase("scalable-security-transfer", "broker_scalable", "scalable-prime-export.csv", {**_SCALABLE_ROW, "status": "Executed", "type": "Security transfer", "assetType": "Security", "isin": "IE00B4L5Y983", "shares": "7", "amount": "0"}, "scalable_not_imported"),
    SkipCase("scalable-deposit-unknown-status", "broker_scalable_deposit", "scalable-deposit-export.csv", {**_SCALABLE_ROW, "status": "On hold", "lf_account": "deposit"}, ROWS_NOT_RECOGNIZED, reason_has="on hold"),
    SkipCase("scalable-deposit-empty-status", "broker_scalable_deposit", "scalable-deposit-export.csv", {**_SCALABLE_ROW, "status": "", "lf_account": "deposit"}, ROWS_UNREADABLE, kind="unreadable"),
    # --- Directa: four string warnings become two codes
    SkipCase("directa-unknown-type", "broker_directa", "directa-export.csv", _with(_DIRECTA_ROW, c2="Zorglub"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="zorglub"),
    SkipCase("directa-unreadable-date", "broker_directa", "directa-export.csv", _with(_DIRECTA_ROW, c0="99-99-2024"), ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("directa-missing-type", "broker_directa", "directa-export.csv", _with(_DIRECTA_ROW, c2=""), ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("directa-insufficient-columns", "broker_directa", "directa-export.csv", _DIRECTA_ROW[:3], ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    # --- Revolut: a stock split with a positive Quantity is imported (W-B87 block 1, test_brim_economic_rows.py); one that adds no readable positive number of shares stays listed
    SkipCase("revolut-stock-split", "broker_revolut", "revolut-invest-export.csv", ["2024-01-15T10:00:00.000Z", "AAPL", "STOCK SPLIT", "-1", "", "$0", "USD", "1.0"], ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="stock split"),
    # --- Trading 212: a multiplicative split pair is imported (W-B87 block 1, test_brim_economic_rows.py); a split row with no partner (own ISIN and time, so no row of the sample can pair with it), a stock distribution and a currency conversion stay listed
    SkipCase(
        "trading212-stock-split",
        "broker_trading212",
        "trading212-export.csv",
        {"Action": "Stock split open", "Time": "2025-06-02 10:00:00.000", "ISIN": "XS0000000001", "Ticker": "ZZZ", "Name": "Lone Split Corp", "No. of shares": "7.45"},
        ROWS_NOT_RECOGNIZED,
        delimiter=",",
        reason_has="stock split",
    ),
    SkipCase(
        "trading212-stock-distribution",
        "broker_trading212",
        "trading212-export.csv",
        {"Action": "Stock distribution", "Time": "2025-01-23 14:46:06.327", "ISIN": "US9078181081", "Ticker": "PALAF", "Name": "Union Pacific", "No. of shares": "11.05"},
        ROWS_NOT_RECOGNIZED,
        delimiter=",",
        reason_has="stock distribution",
    ),
    # lane K3c G1: the three rows it used to skip with a plain string are RowSkips notices (an action nobody maps; an unreadable date; a trade or a dividend without ISIN and ticker)
    SkipCase(
        "trading212-unknown-action",
        "broker_trading212",
        "trading212-export.csv",
        {"Action": "Zorglub", "Time": "2025-06-02 10:00:00.000", "ISIN": "XS0000000001", "Ticker": "ZZZ", "Name": "Synthetic Corp"},
        ROWS_NOT_RECOGNIZED,
        delimiter=",",
        reason_has="zorglub",
    ),
    SkipCase(
        "trading212-invalid-date",
        "broker_trading212",
        "trading212-export.csv",
        {"Action": "Market buy", "Time": "not-a-date", "ISIN": "XS0000000001", "Ticker": "ZZZ", "Name": "Synthetic Corp", "No. of shares": "1", "Total": "-10.00", "Currency (Total)": "EUR"},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="invalid date",
    ),
    SkipCase(
        "trading212-missing-asset",
        "broker_trading212",
        "trading212-export.csv",
        {"Action": "Market buy", "Time": "2025-06-02 10:00:00.000", "No. of shares": "1", "Total": "-10.00", "Currency (Total)": "EUR"},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="requires asset",
    ),
    SkipCase("trading212-currency-conversion", "broker_trading212", "trading212-export.csv", {"Action": "Currency conversion", "Time": "2025-01-24 10:00:00", "Total": "10.00", "Currency (Total)": "EUR"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="currency conversion"),
    # --- eToro: an overnight fee, an overnight refund and an SDRT row are all imported (W-B87 block 1 and lot W5-2c, test_brim_economic_rows.py): no row is left out, so no case
    # --- Trade Republic: a fee or a tax column is not imported (the row is); the strings become two codes
    SkipCase("traderepublic-fee-column", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c6="-1.0"), ROWS_NOT_RECOGNIZED, extra_transactions=1),
    SkipCase("traderepublic-tax-column", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c7="-0.5"), ROWS_NOT_RECOGNIZED, extra_transactions=1),
    SkipCase("traderepublic-unknown-type", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c1="Zorglub"), ROWS_NOT_RECOGNIZED, reason_has="zorglub"),
    SkipCase("traderepublic-invalid-date", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c0="03/02/xx"), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("traderepublic-invalid-amount", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c2="abc"), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("traderepublic-missing-isin", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c4=""), ROWS_UNREADABLE, kind="unreadable"),
    # --- Trade Republic, Transaction export (lane 73): a (category, type) it does not map, a reversed dividend and a positive fee are unknown; date, amount and symbol are unreadable
    SkipCase("traderepublic-transactions-unknown-type", "broker_traderepublic", _TRX, {**_TRX_ROW, "category": "CORPORATE_ACTION", "type": "SPLIT", "amount": ""}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="corporate_action/split"),
    SkipCase("traderepublic-transactions-dividend-reversal", "broker_traderepublic", _TRX, {**_TRX_ROW, "category": "CASH", "type": "DIVIDEND", "shares": "", "price": "", "amount": "-3.00"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="dividend"),
    SkipCase("traderepublic-transactions-positive-fee", "broker_traderepublic", _TRX, {**_TRX_ROW, "fee": "1.00"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="positive fee"),
    SkipCase("traderepublic-transactions-invalid-date", "broker_traderepublic", _TRX, {**_TRX_ROW, "date": "03/02/xx"}, ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("traderepublic-transactions-invalid-amount", "broker_traderepublic", _TRX, {**_TRX_ROW, "amount": "abc"}, ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("traderepublic-transactions-missing-symbol", "broker_traderepublic", _TRX, {**_TRX_ROW, "symbol": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    # --- Swissquote: a lone forex leg (a credit or a debit with no partner of its Order #; a whole pair is imported, W-B87 block 1, test_brim_economic_rows.py) and an unknown transaction are unknown; the values a row needs are unreadable
    SkipCase("swissquote-forex-credit", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c2="Forex Credit"), ROWS_NOT_RECOGNIZED, reason_has="forex credit"),
    SkipCase("swissquote-forex-debit", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c2="Forex Debit"), ROWS_NOT_RECOGNIZED, reason_has="forex debit"),
    SkipCase("swissquote-unknown-transaction", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c2="Zorglub"), ROWS_NOT_RECOGNIZED, reason_has="zorglub"),
    SkipCase("swissquote-invalid-date", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c0="99-99-2022 15:30:02"), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("swissquote-missing-net-amount", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c10=""), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("swissquote-zero-net-amount", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c10="0.00"), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("swissquote-missing-currency", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c12=""), ROWS_UNREADABLE, kind="unreadable", reason_has="missing currency"),
    SkipCase("swissquote-missing-isin-and-symbol", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c3="", c5=""), ROWS_UNREADABLE, kind="unreadable"),
    SkipCase("swissquote-non-positive-quantity", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c6="0"), ROWS_UNREADABLE, kind="unreadable"),
    # --- Fineco (left the beta in W-B92): an operation nobody maps is unknown; a row that cannot be read (date, description, too few cells) is unreadable
    SkipCase("fineco-unknown-operation", "broker_fineco", "fineco-export.csv", _with(_FINECO_ROW, c2="Zorglub", c3="TITOLO PROVA"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="zorglub"),
    SkipCase("fineco-unreadable-date", "broker_fineco", "fineco-export.csv", _with(_FINECO_ROW, c0="99/99/2026", c1="99/99/2026"), ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("fineco-empty-description", "broker_fineco", "fineco-export.csv", _with(_FINECO_ROW, c2=""), ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    SkipCase("fineco-insufficient-columns", "broker_fineco", "fineco-export.csv", _FINECO_ROW[:8], ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    # --- IBKR: an unknown direction and a trade without an ISIN (an FX trade) are unknown; a date that cannot be read is unreadable
    SkipCase("ibkr-unknown-direction", "broker_ibkr", "ibkr-trades-export.csv", _with(_IBKR_ROW, c0="TRANSFER"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="transfer"),
    SkipCase("ibkr-no-isin", "broker_ibkr", "ibkr-trades-export.csv", _with(_IBKR_ROW, c2=""), ROWS_NOT_RECOGNIZED, delimiter=","),
    SkipCase("ibkr-invalid-date", "broker_ibkr", "ibkr-trades-export.csv", _with(_IBKR_ROW, c1="99999999"), ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    # --- Deblock (1.0.0): a type nobody has seen in its export (staking through Kamino) is unknown; an amount with a comma is unreadable (no clock: the date is not the reason)
    SkipCase("deblock-unknown-type", "broker_deblock", _DEBLOCK, {**_DEBLOCK_ROW, "Transaction Type": "Reward", "Transaction Description": "kamino staking"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="kamino staking"),
    SkipCase("deblock-unreadable-amount", "broker_deblock", _DEBLOCK, {**_DEBLOCK_ROW, "Amount Sent": "10,00"}, ROWS_UNREADABLE, kind="unreadable", delimiter=","),
    # --- Avanza, Bux and Disnat (beta, lane K3 L10): a type nobody maps is unknown; a date that cannot be read is unreadable (the reason names the field)
    SkipCase("avanza-unknown-type", "broker_avanza", _AVANZA, {**_AVANZA_ROW, "Typ av transaktion": "Mystery"}, ROWS_NOT_RECOGNIZED, reason_has="mystery"),
    SkipCase("avanza-invalid-date", "broker_avanza", _AVANZA, {**_AVANZA_ROW, "Datum": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid date"),
    SkipCase("bux-unknown-type", "broker_bux", _BUX, {**_BUX_ROW, "Transaction Type": "Mystery", "Transaction Category": "other"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="mystery"),
    SkipCase("bux-invalid-date", "broker_bux", _BUX, {**_BUX_ROW, "Transaction Time (CET)": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("disnat-unknown-type", "broker_disnat", _DISNAT, {**_DISNAT_ROW, "Type de transaction": "MYSTERY"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="mystery"),
    SkipCase("disnat-invalid-date", "broker_disnat", _DISNAT, {**_DISNAT_ROW, "Date de transaction": "-", "Date de règlement": "-"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    # --- Lot L11: a row with an amount and an EMPTY currency is left out (it was a guess: SEK, EUR, GBP, EUR), as Swissquote already did
    SkipCase("avanza-missing-currency", "broker_avanza", _AVANZA, {**_AVANZA_ROW, "Transaktionsvaluta": ""}, ROWS_UNREADABLE, kind="unreadable", reason_has="missing currency"),
    SkipCase("bux-missing-currency", "broker_bux", _BUX, {**_BUX_ROW, "Transaction Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing currency"),
    SkipCase("bux-unreadable-currency", "broker_bux", _BUX, {**_BUX_ROW, "Transaction Currency": "EURO"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="unreadable currency"),
    # --- Freetrade and Coinbase (beta, lane K3 L11): a type or a direction nobody maps is unknown; a date, a missing asset or a missing currency is unreadable
    SkipCase("freetrade-unknown-type", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Type": "MYSTERY_TYPE"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="mystery_type"),
    SkipCase("freetrade-unknown-direction", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Type": "ORDER", "Buy / Sell": "HOLD", "ISIN": "GB0000000001", "Quantity": "1", "Total Amount": "-100"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="hold"),
    SkipCase("freetrade-invalid-date", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Timestamp": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("freetrade-requires-asset", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Type": "ORDER", "Buy / Sell": "BUY", "Quantity": "1", "Total Amount": "-100"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="requires asset"),
    SkipCase("freetrade-missing-currency", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Account Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing currency"),
    SkipCase("coinbase-unknown-type", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Transaction Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="zorglub"),
    SkipCase("coinbase-invalid-date", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Timestamp": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("coinbase-missing-currency", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Price Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing currency"),
    # --- Lane K3b (15/12/2026): a Coinbase Convert (one coin for another) is not imported; a sign that does not fit the type is never turned round
    SkipCase("coinbase-convert", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Transaction Type": "Convert"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="convert between assets"),
    SkipCase("avanza-wrong-sign", "broker_avanza", _AVANZA, {**_AVANZA_ROW, "Belopp": "-100"}, ROWS_NOT_RECOGNIZED, reason_has="deposit with an unexpected sign"),
    SkipCase("bux-wrong-sign", "broker_bux", _BUX, {**_BUX_ROW, "Transaction Amount": "-100"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="deposit with an unexpected sign"),
    SkipCase("swissquote-wrong-sign", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c2="Sell", c10="-100.00"), ROWS_NOT_RECOGNIZED, reason_has="sell with an unexpected sign"),
    # --- Bitvavo and eToro (beta, RowSkips since lane K3b): a type or a status it does not know is unknown; a date, a coin, a cash amount is unreadable
    SkipCase("bitvavo-unknown-type", "broker_bitvavo", _BITVAVO, {**_BITVAVO_ROW, "Type": "airdrop"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="airdrop"),
    SkipCase("bitvavo-unknown-status", "broker_bitvavo", _BITVAVO, {**_BITVAVO_ROW, "Status": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="status not settled: 'zorglub'"),
    SkipCase("bitvavo-invalid-date", "broker_bitvavo", _BITVAVO, {**_BITVAVO_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("bitvavo-wrong-sign", "broker_bitvavo", _BITVAVO, {**_BITVAVO_ROW, "Amount": "-100"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="deposit with an unexpected sign"),
    SkipCase("etoro-unknown-type", "broker_etoro", _ETORO, {**_ETORO_ROW, "Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="zorglub"),
    SkipCase("etoro-invalid-date", "broker_etoro", _ETORO, {**_ETORO_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    # --- Intesa Sanpaolo (lane 82 LABELS, leaves the beta): an Operazione it does not map is unknown (the reason names it); an Operazione without a
    # readable Data, or a mapped one without a readable Importo, is unreadable (the reason names the field). One defect per row: the date is read first.
    SkipCase("intesa-unknown-operation", "broker_intesa", _INTESA, _with(_INTESA_ROW, c1="Zorglub", c2="Zorglub prova"), ROWS_NOT_RECOGNIZED, reason_has="zorglub"),
    SkipCase("intesa-unreadable-date", "broker_intesa", _INTESA, _with(_INTESA_ROW, c0="99/99/2026"), ROWS_UNREADABLE, kind="unreadable", reason_has="date"),
    SkipCase("intesa-missing-date", "broker_intesa", _INTESA, _with(_INTESA_ROW, c0=""), ROWS_UNREADABLE, kind="unreadable", reason_has="date"),
    SkipCase("intesa-unreadable-amount", "broker_intesa", _INTESA, _with(_INTESA_ROW, c7="abc"), ROWS_UNREADABLE, kind="unreadable", reason_has="amount"),
    SkipCase("intesa-missing-amount", "broker_intesa", _INTESA, _with(_INTESA_ROW, c7=""), ROWS_UNREADABLE, kind="unreadable", reason_has="amount"),
    # --- Finpension, InvestEngine and Rabobank (beta, lane K3c G2): a category or type nobody maps is unknown; a date, an amount, an asset or an ISIN that is missing is unreadable
    SkipCase("finpension-unknown-category", "broker_finpension", _FINPENSION, {**_FINPENSION_ROW, "Category": "Zorglub"}, ROWS_NOT_RECOGNIZED, reason_has="unknown category: 'zorglub'"),
    SkipCase("finpension-invalid-date", "broker_finpension", _FINPENSION, {**_FINPENSION_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid date"),
    SkipCase("finpension-requires-asset", "broker_finpension", _FINPENSION, {**_FINPENSION_ROW, "Asset Name": "", "ISIN": ""}, ROWS_UNREADABLE, kind="unreadable", reason_has="buy requires asset"),
    SkipCase("investengine-unknown-type", "broker_investengine", _INVESTENGINE, {**_INVESTENGINE_ROW, "Transaction Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown type: 'zorglub'"),
    SkipCase("investengine-invalid-date", "broker_investengine", _INVESTENGINE, {**_INVESTENGINE_ROW, "Trade Date/Time": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("investengine-missing-isin", "broker_investengine", _INVESTENGINE, {**_INVESTENGINE_ROW, "Security / ISIN": "Synthetic fund"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing isin"),
    SkipCase("investengine-invalid-amount", "broker_investengine", _INVESTENGINE, {**_INVESTENGINE_ROW, "Total Trade Value": "abc"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid amount"),
    SkipCase("rabobank-invalid-amount", "broker_rabobank", _RABOBANK, {**_RABOBANK_ROW, "Bedrag": "abc"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid amount"),
    SkipCase("rabobank-unknown-type", "broker_rabobank", _RABOBANK, {**_RABOBANK_ROW, "Type mutatie": "Zorglub"}, ROWS_NOT_RECOGNIZED, reason_has="unknown type: 'zorglub'"),
    SkipCase("rabobank-invalid-date", "broker_rabobank", _RABOBANK, {**_RABOBANK_ROW, "Datum": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid date"),
    SkipCase("rabobank-requires-isin", "broker_rabobank", _RABOBANK, {**_RABOBANK_ROW, "Isin code": ""}, ROWS_UNREADABLE, kind="unreadable", reason_has="buy requires isin"),
    # --- Relai, Parqet and Schwab (beta, lane K3c G3): a type or an action nobody maps is unknown; a date, an amount, a currency, an asset or a quantity that is missing is unreadable
    SkipCase("relai-unknown-type", "broker_relai", _RELAI, {**_RELAI_ROW, "Transaction Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown type: 'zorglub'"),
    SkipCase("relai-invalid-date", "broker_relai", _RELAI, {**_RELAI_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("relai-missing-btc-amount", "broker_relai", _RELAI, {**_RELAI_ROW, "BTC Amount": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing btc amount"),
    SkipCase("relai-missing-fiat-amount", "broker_relai", _RELAI, {**_RELAI_ROW, "Fiat Amount (excl. fees)": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing fiat amount or currency"),
    SkipCase("relai-missing-fiat-currency", "broker_relai", _RELAI, {**_RELAI_ROW, "Fiat Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing fiat amount or currency"),
    SkipCase("parqet-unknown-type", "broker_parqet", _PARQET, {**_PARQET_ROW, "type": "Zorglub"}, ROWS_NOT_RECOGNIZED, reason_has="unknown type: 'zorglub'"),
    SkipCase("parqet-invalid-date", "broker_parqet", _PARQET, {**_PARQET_ROW, "datetime": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid date"),
    SkipCase("parqet-invalid-amount", "broker_parqet", _PARQET, {**_PARQET_ROW, "amount": "abc"}, ROWS_UNREADABLE, kind="unreadable", reason_has="invalid amount"),
    SkipCase("parqet-requires-identifier", "broker_parqet", _PARQET, {**_PARQET_ROW, "identifier": ""}, ROWS_UNREADABLE, kind="unreadable", reason_has="buy requires identifier or isin"),
    SkipCase("schwab-unknown-action", "broker_schwab", _SCHWAB, {**_SCHWAB_ROW, "Action": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown action: 'zorglub'"),
    SkipCase("schwab-invalid-date", "broker_schwab", _SCHWAB, {**_SCHWAB_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("schwab-requires-asset", "broker_schwab", _SCHWAB, {**_SCHWAB_ROW, "Symbol": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy requires asset"),
    # --- Revolut (stable, lane K3c G4, D4 replaces D-W85-4): no plain string is left. Invest: an unknown type, an invalid date and a trade or dividend without a ticker
    SkipCase("revolut-unknown-type", "broker_revolut", _REVOLUT_INVEST, {**_REVOLUT_INVEST_ROW, "Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown type: 'zorglub'"),
    SkipCase("revolut-invalid-date", "broker_revolut", _REVOLUT_INVEST, {**_REVOLUT_INVEST_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("revolut-requires-asset", "broker_revolut", _REVOLUT_INVEST, {**_REVOLUT_INVEST_ROW, "Ticker": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy requires asset"),
    # Crypto: an unsupported type (the original casing), an invalid date, no symbol, a staking reward without a positive quantity, an invalid or missing cash value
    SkipCase("revolut-crypto-unknown-type", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Type": "Airdrop"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown crypto type: 'airdrop'"),
    SkipCase("revolut-crypto-invalid-date", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("revolut-crypto-requires-symbol", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Symbol": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy requires symbol"),
    SkipCase("revolut-crypto-reward-no-quantity", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Type": "Staking reward", "Quantity": "0", "Price": "", "Value": "", "Fees": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="staking reward without a positive quantity"),
    SkipCase("revolut-crypto-invalid-cash-value", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Value": "abc", "Price": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid cash value"),
    # --- Saxo (beta, lane K3c G4): a trade event nobody maps is unknown, and so is a trade whose event currency differs from the instrument currency (D2: not imported, no guess);
    # a date, an amount, a currency or an identifier that is missing is unreadable
    SkipCase("saxo-unknown-trade-event", "broker_saxo", _SAXO, {**_SAXO_ROW, "Event": "Zorglub 2 @ 10.00 EUR"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown trade event: 'zorglub 2 @ 10.00 eur'"),
    SkipCase("saxo-event-currency-differs", "broker_saxo", _SAXO, {**_SAXO_ROW, "Event": "Buy 2 @ 10.00 USD"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="event currency 'usd' differs from instrument currency 'eur'"),
    SkipCase("saxo-unknown-cash-transfer-event", "broker_saxo", _SAXO, {**_SAXO_ROW, "Type": "Cash Transfer", "Event": "Zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown cash transfer event: 'zorglub'"),
    SkipCase("saxo-unknown-type", "broker_saxo", _SAXO, {**_SAXO_ROW, "Type": "Zorglub", "Event": "Whatever"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown type: 'zorglub: whatever'"),
    SkipCase("saxo-invalid-date", "broker_saxo", _SAXO, {**_SAXO_ROW, "Trade Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid trade date"),
    SkipCase("saxo-missing-amount", "broker_saxo", _SAXO, {**_SAXO_ROW, "Amount": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing or zero amount"),
    SkipCase("saxo-zero-amount", "broker_saxo", _SAXO, {**_SAXO_ROW, "Amount": "0"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing or zero amount"),
    SkipCase("saxo-missing-currency", "broker_saxo", _SAXO, {**_SAXO_ROW, "Instrument currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing instrument currency"),
    SkipCase("saxo-requires-identifier", "broker_saxo", _SAXO, {**_SAXO_ROW, "Instrument ISIN": "", "Instrument Symbol": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy requires isin or ticker"),
    SkipCase("schwab-corporate-action-no-quantity", "broker_schwab", _SCHWAB, {**_SCHWAB_ROW, "Action": "Stock Split", "Quantity": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="corporate action 'stock split' has no quantity"),
    # --- Crypto.com (beta, lane K3c G5, D3): a kind nobody maps is unknown, and so is a transfer with a side outside Crypto.com (only the App wallet <->
    # Exchange transfers and the lockups are silent, below); a swap, an exchange, a deposit and a card top-up are kinds it knows but does not import yet;
    # a timestamp, a crypto currency, a native amount or a reward amount that is missing is unreadable
    SkipCase("cryptocom-unknown-kind", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "zorglub"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown kind: 'zorglub'"),
    SkipCase("cryptocom-external-transfer", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_transfer", "Amount": "-0.001"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown kind: 'crypto_transfer'"),
    SkipCase("cryptocom-withdrawal", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_withdrawal", "Amount": "-0.001"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown kind: 'crypto_withdrawal'"),
    # A lockup swap changes the coin (MCO -> CRO): it is no internal lockup, so it is never silent (D3)
    SkipCase("cryptocom-lockup-swap", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "lockup_swap_debited", "Amount": "-1"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown kind: 'lockup_swap_debited'"),
    # A lockup kind the plugin does not name (a penalty, a fee) may cost coins: the lockups are named one by one, never matched by «lockup»
    SkipCase("cryptocom-unnamed-lockup-kind", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "lockup_penalty", "Amount": "-1"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown kind: 'lockup_penalty'"),
    SkipCase("cryptocom-swap", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_wallet_swap_debited", "Amount": "-0.001"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="not imported yet: 'crypto_wallet_swap_debited'"),
    SkipCase("cryptocom-exchange", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_exchange"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="not imported yet: 'crypto_exchange'"),
    SkipCase("cryptocom-deposit", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_deposit"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="not imported yet: 'crypto_deposit'"),
    SkipCase("cryptocom-card-top-up", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "card_top_up", "Amount": "-0.001"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="not imported yet: 'card_top_up'"),
    SkipCase("cryptocom-invalid-timestamp", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Timestamp (UTC)": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid timestamp"),
    SkipCase("cryptocom-buy-without-crypto-currency", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy without a crypto currency"),
    SkipCase("cryptocom-buy-without-native-amount", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Native Amount": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy without a native amount"),
    SkipCase("cryptocom-sell-without-crypto-currency", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_sale", "Amount": "-0.001", "Currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="sell without a crypto currency"),
    SkipCase("cryptocom-sell-without-native-amount", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_sale", "Amount": "-0.001", "Native Amount": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="sell without a native amount"),
    SkipCase(
        "cryptocom-reward-without-an-amount",
        "broker_cryptocom",
        _CRYPTOCOM,
        {**_CRYPTOCOM_ROW, "Transaction Kind": "referral_card_cashback", "Currency": "", "Amount": "", "Native Currency": "", "Native Amount": ""},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="reward without an amount",
    ),
    # --- CoinTracking (beta, lane K3c G5): a type nobody maps, and a trade with two crypto (or two fiat) legs, are unknown; a row too short, a date, a trade,
    # a deposit, a withdrawal or a staking reward that cannot be read is unreadable
    SkipCase("cointracking-unknown-type", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c0="Zorglub"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown type: 'zorglub'"),
    SkipCase("cointracking-crypto-to-crypto-trade", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c2="ETH", c3="0.05", c4="BTC"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="crypto-to-crypto or fiat-to-fiat trade (eth/btc): not imported yet"),
    SkipCase("cointracking-fiat-to-fiat-trade", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c1="110.00", c2="USD", c3="100.00", c4="EUR"), ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="crypto-to-crypto or fiat-to-fiat trade (usd/eur): not imported yet"),
    SkipCase("cointracking-insufficient-columns", "broker_cointracking", _COINTRACKING, _COINTRACKING_ROW[:5], ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="insufficient columns"),
    SkipCase("cointracking-invalid-date", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c10="not-a-date"), ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("cointracking-incomplete-trade", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c1=""), ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="incomplete trade"),
    SkipCase("cointracking-invalid-deposit", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c0="Deposit", c1="", c3="", c4=""), ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid deposit"),
    SkipCase("cointracking-invalid-withdrawal", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c0="Withdrawal", c1="", c2="", c3=""), ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid withdrawal"),
    SkipCase("cointracking-invalid-staking-reward", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c0="Staking", c1="", c3="", c4=""), ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid staking reward"),
    # --- Delta (beta, lane K3c G5): a way nobody maps, a TRANSFER and (D1, 1.2.0) a crypto-to-crypto BUY or SELL are unknown — the last left out whole, it
    # was an ADJUSTMENT of its base leg; a date, a base asset or amount, a quote currency, a positive fiat quote amount or a dividend that cannot be read is unreadable
    SkipCase("delta-unknown-way", "broker_delta", _DELTA, {**_DELTA_ROW, "Way": "ZORGLUB"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="unknown way: 'zorglub'"),
    SkipCase("delta-transfer", "broker_delta", _DELTA, {**_DELTA_ROW, "Way": "TRANSFER"}, ROWS_NOT_RECOGNIZED, delimiter=",", reason_has="transfer: not imported yet"),
    SkipCase(
        "delta-crypto-to-crypto-buy",
        "broker_delta",
        _DELTA,
        {**_DELTA_ROW, "Base currency (name)": "ETH", "Base type": "CRYPTO", "Quote amount": "0.05", "Quote currency": "BTC", "Exchange": "Binance"},
        ROWS_NOT_RECOGNIZED,
        delimiter=",",
        reason_has="crypto-to-crypto buy (eth/btc): not imported yet",
    ),
    SkipCase(
        "delta-crypto-to-crypto-sell",
        "broker_delta",
        _DELTA,
        {**_DELTA_ROW, "Way": "SELL", "Base currency (name)": "ETH", "Base type": "CRYPTO", "Quote amount": "0.05", "Quote currency": "BTC", "Exchange": "Binance"},
        ROWS_NOT_RECOGNIZED,
        delimiter=",",
        reason_has="crypto-to-crypto sell (eth/btc): not imported yet",
    ),
    SkipCase("delta-invalid-date", "broker_delta", _DELTA, {**_DELTA_ROW, "Date": "not-a-date"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid date"),
    SkipCase("delta-invalid-base-amount", "broker_delta", _DELTA, {**_DELTA_ROW, "Base amount": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid buy base asset/amount"),
    SkipCase(
        "delta-invalid-deposit",
        "broker_delta",
        _DELTA,
        {**_DELTA_ROW, "Way": "DEPOSIT", "Base amount": "", "Base currency (name)": "USD", "Base type": "FIAT", "Quote amount": "", "Quote currency": ""},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="invalid deposit base asset/amount",
    ),
    SkipCase("delta-buy-without-quote-currency", "broker_delta", _DELTA, {**_DELTA_ROW, "Quote currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy without a quote currency"),
    SkipCase("delta-buy-without-positive-quote-amount", "broker_delta", _DELTA, {**_DELTA_ROW, "Quote amount": "0"}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="buy without a positive quote amount"),
    SkipCase("delta-invalid-dividend", "broker_delta", _DELTA, {**_DELTA_ROW, "Way": "DIVIDEND", "Base amount": "", "Quote currency": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="invalid dividend"),
    # --- Investimental (lane K3c G6, beta): a row without Order ID, and three one-row orders it cannot read; each on its own line (an order's line is the line
    # of its final row: test_brim_investimental.py pins it on orders of several rows). It has no row it does not recognise: an Update Type it does not
    # know is an order that was never executed, dropped in silence.
    SkipCase("investimental-missing-order-id", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_ROW, "Order ID": ""}, ROWS_UNREADABLE, kind="unreadable", delimiter=",", reason_has="missing order id"),
    SkipCase(
        "investimental-execution-marker-without-fill",
        "broker_investimental",
        _INVESTIMENTAL,
        {**_INVESTIMENTAL_ROW, "Status": "Active"},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="execution marker but no fill",
    ),
    SkipCase(
        "investimental-missing-currency",
        "broker_investimental",
        _INVESTIMENTAL,
        {**_INVESTIMENTAL_ROW, "Account Name": "TEST ACCOUNT"},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="missing date/side/symbol/currency",
    ),
    SkipCase(
        "investimental-zero-value-and-no-price",
        "broker_investimental",
        _INVESTIMENTAL,
        {**_INVESTIMENTAL_ROW, "Price": "0.000000", "Value": "0.000000"},
        ROWS_UNREADABLE,
        kind="unreadable",
        delimiter=",",
        reason_has="zero value and no valid price",
    ),
)
CASES_BY_ID: Dict[str, SkipCase] = {case.id: case for case in SKIP_CASES}

SILENT_CASES: Tuple[SilentCase, ...] = (
    SilentCase("revolut-transfer", "broker_revolut", "revolut-invest-export.csv", ["2024-01-15T10:00:00.000Z", "AAPL", "TRANSFER FROM REVOLUT TRADING LTD TO REVOLUT SECURITIES EUROPE UAB", "1", "", "$0", "USD", "1.0"]),
    SilentCase("trading212-transfer", "broker_trading212", "trading212-export.csv", {"Action": "Transfer out", "Time": "2025-02-28 08:25:01.076", "ISIN": "DE000A3GK2N1", "Ticker": "XBTI", "Name": "DDA Funds Physical Bitcoin", "No. of shares": "595"}),
    # Lot L11: the types Freetrade and Coinbase know they may drop stay silent when they move to RowSkips
    SilentCase("freetrade-monthly-statement", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Type": "MONTHLY_STATEMENT"}),
    SilentCase("freetrade-property", "broker_freetrade", _FREETRADE, {**_FREETRADE_ROW, "Type": "PROPERTY"}),
    SilentCase("coinbase-send", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Transaction Type": "Send"}),
    SilentCase("coinbase-receive", "broker_coinbase", _COINBASE, {**_COINBASE_ROW, "Transaction Type": "Receive"}),
    # Intesa: a row with no Operazione (a footer, a balance line) and a blank row are not movements: dropped without a word, as before
    SilentCase("intesa-footer-without-operazione", "broker_intesa", _INTESA, ["Saldo contabile al 25/07/2026", "", "", "", "", "", "EUR", "1.234,56", "", ""], delimiter=";"),
    SilentCase("intesa-dated-row-without-operazione", "broker_intesa", _INTESA, _with(_INTESA_ROW, c1="", c2=""), delimiter=";"),
    SilentCase("intesa-blank-row", "broker_intesa", _INTESA, [""] * 10, delimiter=";"),
    # Lane K3c G5, D3: the user's own coins moving inside Crypto.com (App wallet <-> Exchange, a lock or an unlock) have no economic effect: left
    # out in silence, a log line only (they used to be plain strings)
    SilentCase("cryptocom-app-to-exchange-transfer", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "crypto_to_exchange_transfer", "Amount": "-0.001"}),
    SilentCase("cryptocom-exchange-to-app-transfer", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "exchange_to_crypto_transfer"}),
    SilentCase("cryptocom-lockup-lock", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "finance.lockup.dpos_lock.crypto_wallet", "Amount": "-0.001"}),
    SilentCase("cryptocom-lockup-unlock", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "lockup_unlock"}),
    # Lane K3c G6, rule 10 («a cancelled order is safe to drop»): an Investimental order whose every row is a deleted or rejected request, one that expired
    # («OOT», «Exp») or was cancelled («Can») unexecuted, one never executed: left out in silence, a log line only (they used to be a plain string and a
    # «Summary» line). An order whose FINAL request is deleted or rejected needs two rows: test_brim_investimental.py.
    SilentCase("investimental-deleted-request", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_OPEN, "Request ID": "990009", "Request Type": "Change", "Request Status": "Deleted"}),
    SilentCase("investimental-rejected-request", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_OPEN, "Request ID": "990009", "Request Type": "Change", "Request Status": "Rejected"}),
    SilentCase("investimental-expired-oot", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_OPEN, "Status": "Inactive", "Update Type": "OOT"}),
    SilentCase("investimental-expired-exp", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_OPEN, "Status": "Inactive", "Update Type": "Exp"}),
    SilentCase("investimental-cancelled", "broker_investimental", _INVESTIMENTAL, {**_INVESTIMENTAL_OPEN, "Status": "Inactive", "Update Type": "Can"}),
    SilentCase("investimental-never-executed", "broker_investimental", _INVESTIMENTAL, _INVESTIMENTAL_OPEN),
)

# A file level notice that is none of the rows above (a file with no valid row): coded, no ``report_issue``; the sample or the one-row file that gives it, a text of its message and its code.
ONLY_ROW_CASES: Tuple[OnlyRowCase, ...] = (
    OnlyRowCase("directa-no-valid-transactions", "broker_directa", "directa-export.csv", _with(_DIRECTA_ROW, c2="Zorglub"), 10, ",", "No valid transactions found", "no_valid_transactions"),  # lane K3c G1: the shared English text, was Italian
    OnlyRowCase("traderepublic-no-valid-transactions", "broker_traderepublic", "traderepublic-export.csv", _with(_TR_ROW, c1="Zorglub"), 1, ";", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("swissquote-no-valid-transactions", "broker_swissquote", "swissquote-export.csv", _with(_SWISSQUOTE_ROW, c2="Zorglub"), 1, ";", "No valid transactions found", "no_valid_transactions"),  # lane K3b: Swissquote codes it
    OnlyRowCase("fineco-no-valid-transactions", "broker_fineco", "fineco-export.csv", _with(_FINECO_ROW, c2="Zorglub"), 6, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("ibkr-no-valid-transactions", "broker_ibkr", "ibkr-trades-export.csv", _with(_IBKR_ROW, c2=""), 1, ",", "No valid transactions found", "no_valid_transactions"),
    # Lane K3c G2: header only + one unknown row (the one-row file has no transaction): the whole-file warning is coded
    OnlyRowCase("finpension-no-valid-transactions", "broker_finpension", _FINPENSION, {**_FINPENSION_ROW, "Category": "Zorglub"}, 1, ";", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("investengine-no-valid-transactions", "broker_investengine", _INVESTENGINE, {**_INVESTENGINE_ROW, "Transaction Type": "Zorglub"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("rabobank-no-valid-transactions", "broker_rabobank", _RABOBANK, {**_RABOBANK_ROW, "Type mutatie": "Zorglub"}, 1, ";", "No valid transactions found", "no_valid_transactions"),
    # Lane K3c G3: header only + one unknown row: the whole-file warning is coded
    OnlyRowCase("relai-no-valid-transactions", "broker_relai", _RELAI, {**_RELAI_ROW, "Transaction Type": "Zorglub"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("parqet-no-valid-transactions", "broker_parqet", _PARQET, {**_PARQET_ROW, "type": "Zorglub"}, 1, ";", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("schwab-no-valid-transactions", "broker_schwab", _SCHWAB, {**_SCHWAB_ROW, "Action": "Zorglub"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    # Lane K3c G4: header only + one unknown row: the whole-file warning is coded
    OnlyRowCase("revolut-no-valid-transactions", "broker_revolut", _REVOLUT_INVEST, {**_REVOLUT_INVEST_ROW, "Type": "Zorglub"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("revolut-crypto-no-valid-transactions", "broker_revolut", _REVOLUT_CRYPTO, {**_REVOLUT_CRYPTO_ROW, "Type": "Airdrop"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("saxo-no-valid-transactions", "broker_saxo", _SAXO, {**_SAXO_ROW, "Event": "Zorglub 2 @ 10.00 EUR"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    # Lane K3c G5: header only + one unknown row: the whole-file warning is coded
    OnlyRowCase("cryptocom-no-valid-transactions", "broker_cryptocom", _CRYPTOCOM, {**_CRYPTOCOM_ROW, "Transaction Kind": "zorglub"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("cointracking-no-valid-transactions", "broker_cointracking", _COINTRACKING, _with(_COINTRACKING_ROW, c0="Zorglub"), 1, ",", "No valid transactions found", "no_valid_transactions"),
    OnlyRowCase("delta-no-valid-transactions", "broker_delta", _DELTA, {**_DELTA_ROW, "Way": "ZORGLUB"}, 1, ",", "No valid transactions found", "no_valid_transactions"),
    # Intesa: the preamble and the header (9 lines) and one unknown operation: «no securities movement» is a file level notice, not a row skip. Lane K3c
    # G6 (D6): it carries its code and the English fallback (it was the Italian «Nessun movimento titoli importabile…», code ``legacy``)
    OnlyRowCase("intesa-no-valid-transactions", "broker_intesa", _INTESA, _with(_INTESA_ROW, c1="Zorglub"), 9, ";", "No importable securities movement found", "intesa_no_securities_movements"),
    # Lane K3c G6: Investimental, header only + one order never executed (left out in silence): the whole-file warning is coded
    OnlyRowCase("investimental-no-valid-transactions", "broker_investimental", _INVESTIMENTAL, _INVESTIMENTAL_OPEN, 1, ",", "No valid transactions found", "no_valid_transactions"),
)


#: The first text-file case of each (plugin, sample): a report-set plugin (``marker``) names lines of its combined file.
LINE_CASES = list({(case.plugin, case.sample): case for case in reversed(SKIP_CASES) if case.marker is None}.values())


#: Left out of the header-only guard: four samples have lines above their header, Trading 212 refuses a file with no row,
#: and the two Scalable plugins say nothing about one.
NO_HEADER_ONLY_CASE = frozenset(
    {
        "broker_degiro",
        "broker_directa",
        "broker_fineco",
        "broker_intesa",
        "broker_trading212",
        "broker_scalable",
        "broker_scalable_deposit",
    }
)


def _case_ids(cases: Sequence[Any]) -> List[str]:
    return [case.id for case in cases]


def _parse_case(case: Union[SkipCase, SilentCase], folder: Path) -> Tuple[BRIMParseOutput, BRIMParseOutput, int]:
    """The untouched sample's parse, the parse of the sample with the case's row, and the line of that row."""
    path, line = _write_with_row(folder, case.sample, case.row, case.delimiter)
    marker = getattr(case, "marker", None)
    if marker is None:
        return _parse_sample(case.plugin, case.sample), _plugin(case.plugin).parse(path, broker_id=BROKER_ID), line
    # A report-set plugin: the file with the row is the only member of a set; the row's line is a line of the combined file.
    out = _parse_member(case.plugin, path, folder)
    combined = folder / f"{path.stem}-{_plugin(case.plugin).detect_role(path)}-combined.csv"
    lines = [number for number, text in enumerate(combined.read_text(encoding="utf-8-sig").splitlines(), start=1) if marker in text]
    assert len(lines) == 1, f"{case.id}: {len(lines)} lines of the combined file hold {marker!r}, expected exactly one"
    return _parse_sample(case.plugin, case.sample), out, lines[0]


class TestRowsLeftOut:
    """B — a row a plugin does not recognise, cannot read, or does not fully import is listed under its code with ``report_issue``, and its line."""

    @pytest.mark.parametrize("case", SKIP_CASES, ids=_case_ids(SKIP_CASES))
    def test_the_row_is_listed_under_its_code_with_its_line_and_asks_for_a_report(self, case: SkipCase, tmp_path: Path):
        """The new line is in the evidence of exactly one notice of ``case.code``: its severity, ``context.report_issue`` True; the row gives
        ``extra_transactions`` transaction(s); and no plain string warning names the line any more."""
        base, out, line = _parse_case(case, tmp_path)

        listed = _listing(out, case.code, line)
        assert len(listed) == 1, f"{case.id}: line {line} is listed by {len(listed)} notice(s) {case.code}; the parse gives {[(n.code, n.severity, _lines_of(out, n.code)) for n in out.warnings]}"
        notice, cells = listed[0]
        assert notice.severity == case.severity, f"{case.id}: severity {notice.severity!r}, expected {case.severity!r}"
        assert (notice.context or {}).get("report_issue") is True, f"{case.id}: context {notice.context}, report_issue must be True"
        assert len(out.transactions) - len(base.transactions) == case.extra_transactions, f"{case.id}: the row gives {len(out.transactions) - len(base.transactions)} transaction(s), expected {case.extra_transactions}"
        assert not [n.message for n in out.warnings if n.code == "legacy" and re.search(rf"\b(Row|Riga) {line}\b", n.message)], f"{case.id}: a plain string warning still names line {line}"
        if case.reason_has:
            assert case.reason_has in cells[-1].lower(), f"{case.id}: the reason {cells[-1]!r} must name {case.reason_has!r}"

    @pytest.mark.parametrize("case", [case for case in SKIP_CASES if case.code in SHARED_CODES], ids=lambda case: case.id)
    def test_a_shared_notice_counts_its_rows_and_shows_the_header_and_a_reason(self, case: SkipCase, tmp_path: Path):
        """``context.count`` is the number of rows the table lists; every row has a non-empty reason in its last column, one more than the headers' file columns."""
        _, out, line = _parse_case(case, tmp_path)
        listed = _listing(out, case.code, line)
        assert listed, f"{case.id}: presence barrier: line {line} is in no notice {case.code}; the parse gives {[(n.code, _lines_of(out, n.code)) for n in out.warnings]}"
        notice = listed[0][0]
        evidence = notice.evidence[0]

        assert (notice.context or {}).get("count") == len(evidence.row_numbers) == len(evidence.rows)
        assert all(len(row) == len(evidence.headers) for row in evidence.rows), f"{case.id}: a row is not as wide as its headers"
        assert all(row[-1].strip() for row in evidence.rows), f"{case.id}: a row without a reason"
        assert evidence.comment and evidence.comment.strip()

    @pytest.mark.parametrize("case", LINE_CASES, ids=_case_ids(LINE_CASES))
    def test_the_line_named_counts_the_blank_lines_above_it(self, case: SkipCase, tmp_path: Path):
        """The line of the notice is the line of the file: a reader that skips a blank line must not move the numbers after it.

        The two blank lines stand just above the row, one row per plugin and code."""
        path, line = _write_with_row(tmp_path, case.sample, case.row, case.delimiter)
        lines = path.read_bytes().splitlines(keepends=True)
        path.write_bytes(b"".join([*lines[:-1], b"\n\n", lines[-1]]))
        out = _plugin(case.plugin).parse(path, broker_id=BROKER_ID)

        assert len(_listing(out, case.code, line + 2)) == 1, f"{case.id}: the row stands at line {line + 2}; the parse names {_lines_of(out, case.code)}"

    @pytest.mark.parametrize("case", [case for case in LINE_CASES if case.plugin not in NO_HEADER_ONLY_CASE], ids=lambda case: case.id)
    def test_a_file_with_only_its_header_is_read(self, case: SkipCase, tmp_path: Path):
        """Guard: no row at all is an empty import with a notice, not a file refused."""
        path = tmp_path / case.sample
        path.write_bytes((SAMPLE_DIR / case.sample).read_bytes().splitlines(keepends=True)[0])
        out = _plugin(case.plugin).parse(path, broker_id=BROKER_ID)

        assert (out.transactions, out.validation_issues) == ([], [])
        assert out.warnings, f"{case.id}: an empty import says nothing"

    @pytest.mark.parametrize("case", SILENT_CASES, ids=_case_ids(SILENT_CASES))
    def test_a_row_the_plugin_knows_it_may_drop_is_dropped_without_a_word(self, case: SilentCase, tmp_path: Path):
        """Guard (green today and after): a transfer has no economic effect in the file's own words: no transaction, and the notices are those of the sample."""
        base, out, _ = _parse_case(case, tmp_path)

        assert len(out.transactions) == len(base.transactions), f"{case.id}: the row gives a transaction"
        assert [notice.model_dump() for notice in out.warnings] == [notice.model_dump() for notice in base.warnings], f"{case.id}: the row changed the notices"

    @pytest.mark.parametrize("case", ONLY_ROW_CASES, ids=_case_ids(ONLY_ROW_CASES))
    def test_the_file_level_notice_that_is_not_one_of_the_rows_keeps_its_code(self, case: OnlyRowCase, tmp_path: Path):
        """A file with no valid row says so once, in the case's coded notice (``no_valid_transactions``, or the plugin's own), with no ``report_issue``."""
        path, _ = _write_with_row(tmp_path, case.sample, case.row, case.delimiter, keep_lines=case.keep_lines)

        out = _plugin(case.plugin).parse(path, broker_id=BROKER_ID)

        found = [notice for notice in out.warnings if notice.code == case.code and case.message_has in notice.message]
        assert out.transactions == [] and len(found) == 1, f"{case.id}: {[(n.code, n.message) for n in out.warnings]}"
        assert not (found[0].context or {}).get("report_issue")

    def test_fineco_the_four_rows_it_cannot_import_are_grouped_into_the_two_shared_notices(self, tmp_path: Path):
        """Fineco (W-B92): an unknown operation is one ``rows_not_recognized`` row; an unreadable date, an empty description and a row with too
        few cells are three ``rows_unreadable`` rows. Every one is listed on its own line, none gives a transaction, and not one plain
        string warning is left (the four used to be ``Row N: …`` strings)."""
        rows = {
            "unknown": _with(_FINECO_ROW, c2="Zorglub"),
            "date": _with(_FINECO_ROW, c0="99/99/2026", c1="99/99/2026"),
            "description": _with(_FINECO_ROW, c2=""),
            "columns": _FINECO_ROW[:8],
        }
        buffer = io.StringIO()
        csv.writer(buffer, delimiter=",", lineterminator="\n").writerows(rows.values())
        path = tmp_path / "fineco-export.csv"
        path.write_bytes((SAMPLE_DIR / "fineco-export.csv").read_bytes() + buffer.getvalue().encode("utf-8"))
        first = len((SAMPLE_DIR / "fineco-export.csv").read_bytes().splitlines()) + 1
        line = {name: first + index for index, name in enumerate(rows)}

        base, out = _parse_sample("broker_fineco", "fineco-export.csv"), _plugin("broker_fineco").parse(path, broker_id=BROKER_ID)

        assert len(out.transactions) == len(base.transactions), "none of the four rows gives a transaction"
        assert _lines_of(out, ROWS_NOT_RECOGNIZED) == [line["unknown"]]
        assert _lines_of(out, ROWS_UNREADABLE) == sorted([line["date"], line["description"], line["columns"]])
        assert {notice.code: (notice.context or {}).get("count") for notice in out.warnings if notice.code in SHARED_CODES} == {ROWS_NOT_RECOGNIZED: 1, ROWS_UNREADABLE: 3}
        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []

    def test_intesa_the_rows_it_cannot_import_are_grouped_into_the_two_shared_notices(self, tmp_path: Path):
        """Intesa (lane 82 LABELS, leaves the beta): an unknown operation is one ``rows_not_recognized`` row; an unreadable date and an
        unreadable amount are two ``rows_unreadable`` rows. Each is listed on its own line, none gives a transaction, and not one plain
        string warning is left (the three used to be ``Riga N: …`` strings)."""
        rows = {
            "unknown": _with(_INTESA_ROW, c1="Zorglub"),
            "date": _with(_INTESA_ROW, c0="99/99/2026"),
            "amount": _with(_INTESA_ROW, c7="abc"),
        }
        buffer = io.StringIO()
        csv.writer(buffer, delimiter=";", lineterminator="\n").writerows(rows.values())
        path = tmp_path / _INTESA
        path.write_bytes((SAMPLE_DIR / _INTESA).read_bytes() + buffer.getvalue().encode("utf-8"))
        first = len((SAMPLE_DIR / _INTESA).read_bytes().splitlines()) + 1
        line = {name: first + index for index, name in enumerate(rows)}

        base, out = _parse_sample("broker_intesa", _INTESA), _plugin("broker_intesa").parse(path, broker_id=BROKER_ID)

        assert len(out.transactions) == len(base.transactions), "none of the three rows gives a transaction"
        assert _lines_of(out, ROWS_NOT_RECOGNIZED) == [line["unknown"]]
        assert _lines_of(out, ROWS_UNREADABLE) == sorted([line["date"], line["amount"]])
        assert {notice.code: (notice.context or {}).get("count") for notice in out.warnings if notice.code in SHARED_CODES} == {ROWS_NOT_RECOGNIZED: 1, ROWS_UNREADABLE: 2}
        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []

    def test_intesa_the_patrimonio_snapshot_note_is_coded_and_no_row_skip(self, tmp_path: Path):
        """The patrimonio (snapshot) layout is not a list of movements, its notes are not row skips. A fund without its fiscal cost is still
        seeded (an ADJUSTMENT without a cost override) and says so in a note without the link, no shared code. Lane K3c G6 (D6, RED before it:
        an Italian plain string, code ``legacy``): the note is ``intesa_snapshot_no_cost`` naming the fund (its four siblings:
        test_brim_row_notices.py)."""
        sample = "intesa-patrimonio.csv"
        fund = "LU2178929613"
        lines = _physical_lines(sample)
        header = next(cells for cells in csv.reader(lines, delimiter=";") if "ISIN" in cells and "Numero Quote" in cells)
        cost_column = header.index("Controvalore di carico fiscale €")
        edited = []
        for text in lines:
            cells = next(csv.reader([text], delimiter=";"))
            if len(cells) > cost_column and cells[1:2] == [fund]:
                cells[cost_column] = ""
                text = ";".join(cells)
            edited.append(text)
        assert edited != lines, f"presence barrier: {sample} has no fund {fund} to edit"
        path = tmp_path / sample
        path.write_text("\n".join(edited) + "\n", encoding="utf-8")

        base, out = _parse_sample("broker_intesa", sample), _plugin("broker_intesa").parse(path, broker_id=BROKER_ID)

        assert len(out.transactions) == len(base.transactions), "the fund is still seeded"
        name = next(info.extracted_name for info in out.extracted_assets.values() if info.extracted_isin == fund)
        assert base.warnings == [], [(notice.code, notice.message) for notice in base.warnings]
        assert [(notice.code, notice.severity, notice.context) for notice in out.warnings] == [("intesa_snapshot_no_cost", "warning", {"name": name})], [(notice.code, notice.message, notice.context) for notice in out.warnings]
        assert [notice.code for notice in out.warnings if notice.code in SHARED_CODES] == []

    def test_the_revolut_crypto_layout_lists_its_unsupported_types_in_one_notice(self):
        """Lane K3c G4 (plugin 1.5.1, D4): the crypto sample's unsupported types (Send line 5, Receive line 6) are ONE ``rows_not_recognized`` notice of count 2, no plain string.

        Changed by plugin 1.5.0 (#90, Revolut X): it used to give six plain strings and 10 transactions. Now the three «Staking
        reward» rows are imported as REWARD (13 transactions) and the «Stake» row is left out with the info note
        ``revolut_staking_moves``, not a warning; the info note ``revolut_local_time`` lists the rows near midnight. Neither
        info note is a shared code nor asks for a report (test_brim_revolut.py pins their content).
        """
        out = _parse_sample("broker_revolut", "revolut-crypto-export.csv")

        assert sorted(notice.code for notice in out.warnings) == ["revolut_local_time", "revolut_staking_moves", ROWS_NOT_RECOGNIZED], [(notice.code, notice.message) for notice in out.warnings]
        (skipped,) = [notice for notice in out.warnings if notice.code == ROWS_NOT_RECOGNIZED]
        assert (skipped.severity, skipped.context) == ("warning", {"count": 2, "report_issue": True})
        assert [(number, cells[-1]) for number, cells in zip(skipped.evidence[0].row_numbers, skipped.evidence[0].rows, strict=True)] == [(5, "unknown crypto type: 'Send'"), (6, "unknown crypto type: 'Receive'")]
        assert all(notice.severity == "info" and not (notice.context or {}).get("report_issue") for notice in out.warnings if notice.code != ROWS_NOT_RECOGNIZED)
        assert len(out.transactions) == 13

    def test_saxo_a_trade_in_another_currency_is_left_out_and_the_good_row_next_to_it_still_imports(self, tmp_path: Path):
        """Lane K3c G4, decision D2: a trade whose event names a currency other than the instrument's is NOT imported (it used to be, in the instrument currency, with a plain warning);
        it is one ``rows_not_recognized`` row with the reason below; the good trade next to it gives its transaction."""
        good = {**_SAXO_ROW, "Instrument Symbol": "GOOD:xams", "Instrument ISIN": "IE0000000002"}
        other = {**_SAXO_ROW, "Event": "Buy 2 @ 11.00 USD", "Amount": "-22.00"}
        path = tmp_path / _SAXO
        raw = (SAMPLE_DIR / _SAXO).read_bytes().splitlines(keepends=True)[:1]
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        for row in (good, other):
            writer.writerow(_row_cells(_SAXO, row, ","))
        path.write_bytes(raw[0].rstrip(b"\r\n") + b"\n" + buffer.getvalue().encode("utf-8"))

        out = _plugin("broker_saxo").parse(path, broker_id=BROKER_ID)

        assert [(tx.type.value, tx.cash.code) for tx in out.transactions] == [("BUY", "EUR")], "presence barrier: the good row imports, the other gives nothing"
        (notice,) = [n for n in out.warnings if n.code == ROWS_NOT_RECOGNIZED]
        assert (notice.severity, notice.context) == ("warning", {"count": 1, "report_issue": True})
        assert [(number, cells[-1]) for number, cells in zip(notice.evidence[0].row_numbers, notice.evidence[0].rows, strict=True)] == [(3, "event currency 'USD' differs from instrument currency 'EUR'")]
        assert [n.code for n in out.warnings] == [ROWS_NOT_RECOGNIZED], "no plain string «using 'EUR'» is left"

    def test_cryptocom_the_sample_lists_the_kinds_it_does_not_import_with_their_reason(self):
        """Lane K3c G5, D3 (plugin 1.1.1): the swaps (3, 4), the exchanges (5, 6, 7, 65, 66), the card top-up (24) and the deposits (28, 29) are ONE
        ``rows_not_recognized`` notice of count 10, each with its kind; the App wallet <-> Exchange transfers (2, 26, 27) and the lockups (8, 60, 61)
        are silent; no plain string is left."""
        out = _parse_sample("broker_cryptocom", _CRYPTOCOM)

        assert [notice.code for notice in out.warnings] == [ROWS_NOT_RECOGNIZED], [(notice.code, notice.message) for notice in out.warnings]
        (skipped,) = out.warnings
        assert (skipped.severity, skipped.context) == ("warning", {"count": 10, "report_issue": True})
        assert [(number, cells[-1]) for number, cells in zip(skipped.evidence[0].row_numbers, skipped.evidence[0].rows, strict=True)] == [
            (3, "not imported yet: 'crypto_wallet_swap_credited'"),
            (4, "not imported yet: 'crypto_wallet_swap_debited'"),
            (5, "not imported yet: 'crypto_exchange'"),
            (6, "not imported yet: 'crypto_exchange'"),
            (7, "not imported yet: 'crypto_exchange'"),
            (24, "not imported yet: 'card_top_up'"),
            (28, "not imported yet: 'crypto_deposit'"),
            (29, "not imported yet: 'crypto_deposit'"),
            (65, "not imported yet: 'crypto_exchange'"),
            (66, "not imported yet: 'crypto_exchange'"),
        ]

    def test_delta_the_sample_lists_its_two_crypto_to_crypto_trades(self):
        """Lane K3c G5, D1 (plugin 1.2.0): line 2 (BUY ETH for BTC) and line 3 (SELL SOL for ETH) are left out whole, one ``rows_not_recognized`` notice
        of count 2; the only other notice is the coded crypto fee of line 4 (the BNB fee of line 2 goes with its row); no «Summary» line."""
        out = _parse_sample("broker_delta", _DELTA)

        assert sorted(notice.code for notice in out.warnings) == ["crypto_fee_as_adjustment", ROWS_NOT_RECOGNIZED], [(notice.code, notice.message) for notice in out.warnings]
        (skipped,) = [notice for notice in out.warnings if notice.code == ROWS_NOT_RECOGNIZED]
        assert (skipped.severity, skipped.context) == ("warning", {"count": 2, "report_issue": True})
        assert [(number, cells[-1]) for number, cells in zip(skipped.evidence[0].row_numbers, skipped.evidence[0].rows, strict=True)] == [
            (2, "crypto-to-crypto BUY (ETH/BTC): not imported yet"),
            (3, "crypto-to-crypto SELL (SOL/ETH): not imported yet"),
        ]

    def test_the_swissquote_dividend_quantity_note_is_a_coded_note(self):
        """Since lane K3b the note on the dividend's discarded quantity describes a row that is imported: three ``row_discarded_quantity``
        notices in the sample (the code and the text of Avanza and Bux), never a shared code."""
        out = _parse_sample("broker_swissquote", "swissquote-export.csv")

        notes = [notice for notice in out.warnings if notice.code == "row_discarded_quantity"]
        assert len(notes) == 3 and all(notice.message.endswith("discarded quantity for DIVIDEND") and not (notice.context or {}).get("report_issue") for notice in notes), [(notice.code, notice.message) for notice in out.warnings]
        assert [notice for notice in out.warnings if notice.code == "legacy"] == []


# --- the samples ----------------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SampleListing:
    """What a sample lists under the shared codes after the cure: ``{line: text the line holds}`` for each code; nothing else is listed."""

    plugin: str
    sample: str
    not_recognized: Mapping[int, str] = field(default_factory=dict)
    unreadable: Mapping[int, str] = field(default_factory=dict)


SAMPLE_LISTINGS: Tuple[SampleListing, ...] = (
    SampleListing("broker_degiro", "degiro-export.csv"),
    SampleListing("broker_degiro", "degiro-account-en.csv"),
    SampleListing("broker_credit_agricole", "credit_agricole-export.csv"),
    SampleListing("broker_credit_agricole", "credit_agricole-conti.csv"),
    SampleListing("broker_scalable", "scalable-prime-export.csv"),
    SampleListing("broker_scalable", "scalable-broker-export.csv"),
    SampleListing("broker_scalable_deposit", "scalable-deposit-export.csv"),
    # Directa's sample holds a type nobody knows (line 34) and a row without a type (line 35)
    SampleListing("broker_directa", "directa-export.csv", not_recognized={34: "Pippo"}, unreadable={35: "31-05-2024,,"}),
    # A stock split with a positive Quantity is imported (W-B87 block 1): the Invest sample lists nothing
    SampleListing("broker_revolut", "revolut-invest-export.csv"),
    # The Send (5) and Receive (6) rows: one shared notice with the link, never a plain string (lane K3c G4, D4)
    SampleListing("broker_revolut", "revolut-crypto-export.csv", not_recognized={5: "Send", 6: "Receive"}),
    # Revolut X (#90): its Stake and Unstake rows are an info note of their own, never a shared code
    SampleListing("broker_revolut", "revolut-x-account-statement.csv"),
    # A stock distribution (11) and a stock split (13, 14); the transfer (12) is silent
    SampleListing("broker_trading212", "trading212-export.csv", not_recognized={11: "Stock distribution", 13: "Stock split close", 14: "Stock split open"}),
    # The overnight fees (24, 26), the overnight refund (27) and the SDRT row (29) are imported (W-B87 block 1, lot W5-2c): the sample lists nothing
    SampleListing("broker_etoro", "etoro-export.csv"),
    # The two rows with a fee: they are imported, their fee is not
    SampleListing("broker_traderepublic", "traderepublic-export.csv", not_recognized={9: "Sell", 10: "Buy"}),
    # The Transaction export (lane 73): every fee and tax is imported, the samples list nothing
    SampleListing("broker_traderepublic", "traderepublic-transactions.csv"),
    SampleListing("broker_traderepublic", "traderepublic-transactions-excel.csv"),
    # The two forex pairs (lines 3-4 and 10-11) are imported as linked FX_CONVERSION legs (W-B87 block 1): the sample lists nothing
    SampleListing("broker_swissquote", "swissquote-export.csv"),
    # The three FX trades of the trades sample (no ISIN)
    SampleListing("broker_ibkr", "ibkr-trades-export.csv", not_recognized={10: "SELL", 11: "SELL", 12: "SELL"}),
    SampleListing("broker_ibkr", "ibkr-default-currency-export.csv"),
    # The four Fineco samples hold only rows it knows and can read
    SampleListing("broker_fineco", "fineco-export.csv"),
    SampleListing("broker_fineco", "fineco_btp_market.csv"),
    SampleListing("broker_fineco", "fineco_btp_placement.csv"),
    SampleListing("broker_fineco", "fineco_variant_a.csv"),
    # The withdrawal (line 6) has not been seen in a Deblock export yet
    SampleListing("broker_deblock", _DEBLOCK, not_recognized={6: "Withdrawal"}),
    # Freetrade and Coinbase (lot L11): the samples hold only rows they know, can read and import; the rows they drop on purpose are silent
    SampleListing("broker_freetrade", _FREETRADE),
    SampleListing("broker_freetrade", "freetrade-export-sell.csv"),
    # Lane K3b: the sample's two Convert rows (lines 6 and 7) are left out
    SampleListing("broker_coinbase", _COINBASE, not_recognized={6: "Convert", 7: "Convert"}),
    SampleListing("broker_coinbase", "coinbase-export-sell.csv"),
    # Intesa's movements sample holds only coupons and custody fees, every one imported; the snapshot is not a list of movements
    # (the .xlsx twin cannot be read line by line here: TestSamples.test_intesa_the_xlsx_samples_list_no_row_left_out covers it)
    SampleListing("broker_intesa", _INTESA),
    SampleListing("broker_intesa", "intesa-patrimonio.csv"),
    # Saxo (lane K3c G4): every trade of the sample names the instrument currency in its event, so none is left out by D2
    SampleListing("broker_saxo", _SAXO),
    # Crypto.com (lane K3c G5, D3): the swaps, exchanges, card top-up and deposits it does not import yet; the internal transfers and lockups (2, 8, 26, 27, 60, 61) are silent
    SampleListing(
        "broker_cryptocom",
        _CRYPTOCOM,
        not_recognized={
            3: "crypto_wallet_swap_credited",
            4: "crypto_wallet_swap_debited",
            5: "crypto_exchange",
            6: "crypto_exchange",
            7: "crypto_exchange",
            24: "card_top_up",
            28: "crypto_deposit",
            29: "crypto_deposit",
            65: "crypto_exchange",
            66: "crypto_exchange",
        },
    ),
    # CoinTracking (lane K3c G5): its sample holds only rows it imports
    SampleListing("broker_cointracking", _COINTRACKING),
    # Delta (lane K3c G5, D1): the two crypto-to-crypto trades
    SampleListing("broker_delta", _DELTA, not_recognized={2: "BUY,10,ETH,CRYPTO,0.6,BTC", 3: "SELL,100,SOL (Solana),CRYPTO,0.88,ETH"}),
    # Investimental (lane K3c G6): its two orders that expire unexecuted (9058, 12779) are silent; no row or order of the sample is unreadable
    SampleListing("broker_investimental", _INVESTIMENTAL),
)

# What each sample imported before the cure and must keep importing: a normal row of the sample still gives its transaction.
SAMPLE_TRANSACTIONS = {
    ("broker_degiro", "degiro-export.csv"): 57,
    ("broker_degiro", "degiro-account-en.csv"): 17,
    # 156 up to 1.5.0 (with the automatic cash legs); 36 (the transfers in alone) from 2.0.0 to IP-1; 103 from IP-1 (15/12/2026): a securities export alone
    # now imports its rows with no account export (reason no_account) with their own cash and a neutral leg. By hand from the file: 36 transfers in
    # + 51 coupons (one INTEREST each) + 4 purchases (BUY + DEPOSIT) + 1 fund redemption (SELL + WITHDRAWAL) + 2 maturities (SELL + premium INTEREST +
    # WITHDRAWAL) = 36 + 51 + 8 + 2 + 6.
    ("broker_credit_agricole", "credit_agricole-export.csv"): 103,
    ("broker_credit_agricole", "credit_agricole-conti.csv"): 24,
    ("broker_scalable", "scalable-prime-export.csv"): 17,
    ("broker_scalable", "scalable-broker-export.csv"): 19,
    ("broker_scalable_deposit", "scalable-deposit-export.csv"): 9,
    ("broker_directa", "directa-export.csv"): 23,
    ("broker_revolut", "revolut-invest-export.csv"): 9,  # 8 + the stock split (W-B87 block 1)
    ("broker_revolut", "revolut-crypto-export.csv"): 13,  # 10 + the three «Staking reward» rows imported as REWARD (plugin 1.5.0, #90)
    ("broker_revolut", "revolut-x-account-statement.csv"): 12,  # 4 trades with their 4 fees + 4 staking rewards (#90); the 3 Stake/Unstake rows are left out
    ("broker_trading212", "trading212-export.csv"): 12,
    ("broker_etoro", "etoro-export.csv"): 27,  # 23 + two overnight fees + the SDRT row (W-B87 block 1) + the overnight refund (lot W5-2c)
    ("broker_traderepublic", "traderepublic-export.csv"): 9,
    ("broker_traderepublic", "traderepublic-transactions.csv"): 15,  # 9 rows: each amount, fee and tax column is a transaction
    ("broker_traderepublic", "traderepublic-transactions-excel.csv"): 15,
    ("broker_swissquote", "swissquote-export.csv"): 33,  # 17 + two forex pairs, two legs each (W-B87 block 1) + the FEE of 12 rows with costs (P5b)
    ("broker_ibkr", "ibkr-trades-export.csv"): 16,
    ("broker_ibkr", "ibkr-default-currency-export.csv"): 2,
    ("broker_fineco", "fineco-export.csv"): 20,
    ("broker_fineco", "fineco_btp_market.csv"): 6,
    ("broker_fineco", "fineco_btp_placement.csv"): 4,
    ("broker_fineco", "fineco_variant_a.csv"): 5,
    ("broker_deblock", _DEBLOCK): 8,  # 1.0.0: a deposit (ADJUSTMENT), three onramps (BUY) and their four fees; the withdrawal is left out
    ("broker_saxo", _SAXO): 30,  # lane K3c G4 guard (green before and after): no trade of the sample names another currency than the instrument's
    ("broker_intesa", _INTESA): 11,  # 9 coupons (INTEREST) and 2 custody fees (FEE)
    ("broker_intesa", "intesa-lista.xlsx"): 11,
    ("broker_intesa", "intesa-patrimonio.csv"): 8,  # the snapshot seed: one DEPOSIT for the cash and one ADJUSTMENT per holding
    ("broker_intesa", "intesa-patrimonio.xlsx"): 8,
    # Lot L11 (guards, green before and after): the samples of the four plugins that stop guessing a currency import exactly what they imported before
    ("broker_avanza", _AVANZA): 18,  # IP-8 (K3b): its two fee refunds are INTEREST «Fee refund»
    ("broker_bux", _BUX): 17,  # 18 up to lane K3b: the «Sell Trade» of -7.08 (line 20) is a sign that does not fit, left out
    ("broker_freetrade", _FREETRADE): 12,  # 10 up to lane K3b (P5c): the Stamp Duty and the FX Fee of two orders are a TAX and a FEE
    ("broker_freetrade", "freetrade-export-sell.csv"): 1,
    ("broker_coinbase", _COINBASE): 4,  # 6 up to lane K3b: the two Convert rows are left out
    ("broker_coinbase", "coinbase-export-sell.csv"): 2,
    # Lane K3c G5: Crypto.com and CoinTracking import what they imported before (guards); Delta loses the 3 rows of its crypto-to-crypto lines (D1, 1.2.0):
    # the two ADJUSTMENTs of their base leg and the 0.1 BNB fee ADJUSTMENT of line 2 (10 before)
    ("broker_cryptocom", _CRYPTOCOM): 49,
    ("broker_cointracking", _COINTRACKING): 10,
    ("broker_delta", _DELTA): 7,
    # Lane K3c G6 (guard, green before and after): eight trades and their six FEE (INV-2), the same rows as 1.3.0
    ("broker_investimental", _INVESTIMENTAL): 14,
}
# The first 16 hex digits of the SHA-256 of the sample's transactions as ``(type, date, quantity, cash amount, cash currency)`` in order, taken BEFORE lot L11:
# a guessed currency cannot hide in a sample that keeps the same count. Retaken in lane K3b (15/12/2026) for Bux (wrong sign), Freetrade (P5c) and Coinbase
# (Convert), and for Avanza (IP-8, its two fee refunds), after their own tests pinned what changes.
SAMPLE_DIGESTS = {
    ("broker_avanza", _AVANZA): "f068bdd5ec712e55",
    ("broker_bux", _BUX): "9ccabf4842f96e2c",
    ("broker_freetrade", _FREETRADE): "30c45fa530d69457",
    ("broker_freetrade", "freetrade-export-sell.csv"): "a8ac177dc8b02989",
    ("broker_coinbase", _COINBASE): "b6e9e9f6c42c5552",
    ("broker_coinbase", "coinbase-export-sell.csv"): "abbcc141bb21e27e",
}
CA_CODES = ("ca_securities_unknown_causale", "ca_unknown_causale", "ca_account_invalid_amount")


def _listing_id(listing: SampleListing) -> str:
    return f"{listing.plugin}-{listing.sample}"


class TestSamples:
    """B — what each sample lists under the shared codes (the rows it holds that the plugin does not recognise or does not import), and that a normal row still imports."""

    @pytest.mark.parametrize("listing", SAMPLE_LISTINGS, ids=[_listing_id(listing) for listing in SAMPLE_LISTINGS])
    def test_the_expected_lines_hold_the_text_the_listing_names(self, listing: SampleListing):
        """Guard on the fixture (green today): each line the listing expects is in the file and holds the text it names."""
        lines = _physical_lines(listing.sample)

        wrong = {line: text for line, text in {**listing.not_recognized, **listing.unreadable}.items() if line > len(lines) or text.lower() not in lines[line - 1].lower()}

        assert not wrong, f"{listing.sample}: these lines do not hold the text the listing names: {wrong}"

    @pytest.mark.parametrize("listing", SAMPLE_LISTINGS, ids=[_listing_id(listing) for listing in SAMPLE_LISTINGS])
    def test_the_sample_lists_exactly_the_rows_it_holds_that_are_left_out(self, listing: SampleListing):
        """``rows_not_recognized`` lists exactly the lines expected and ``rows_unreadable`` exactly its own; a sample with none lists neither code."""
        out = _parse_sample(listing.plugin, listing.sample)
        assert out.transactions, f"presence barrier: {listing.sample} gives no transaction"

        assert (_lines_of(out, ROWS_NOT_RECOGNIZED), _lines_of(out, ROWS_UNREADABLE)) == (sorted(listing.not_recognized), sorted(listing.unreadable))

    @pytest.mark.parametrize("listing", SAMPLE_LISTINGS, ids=[_listing_id(listing) for listing in SAMPLE_LISTINGS])
    def test_every_shared_notice_of_the_sample_is_a_warning_that_asks_for_a_report(self, listing: SampleListing):
        out = _parse_sample(listing.plugin, listing.sample)

        shared = [notice for notice in out.warnings if notice.code in SHARED_CODES]

        assert sorted(notice.code for notice in shared) == sorted(code for code, rows in ((ROWS_NOT_RECOGNIZED, listing.not_recognized), (ROWS_UNREADABLE, listing.unreadable)) if rows), f"{listing.sample}: {[(n.code, _lines_of(out, n.code)) for n in shared]}"
        assert [notice.code for notice in shared if notice.severity != "warning" or (notice.context or {}).get("report_issue") is not True] == []

    @pytest.mark.parametrize(("plugin", "sample"), sorted(SAMPLE_TRANSACTIONS), ids=[f"{plugin}-{sample}" for plugin, sample in sorted(SAMPLE_TRANSACTIONS)])
    def test_a_normal_row_of_the_sample_still_imports(self, plugin: str, sample: str):
        """Guard (green today and after): the sample gives the transactions it gave before the cure."""
        assert len(_parse_sample(plugin, sample).transactions) == SAMPLE_TRANSACTIONS[(plugin, sample)]

    @pytest.mark.parametrize(("plugin", "sample"), sorted(SAMPLE_DIGESTS), ids=[f"{plugin}-{sample}" for plugin, sample in sorted(SAMPLE_DIGESTS)])
    def test_the_sample_gives_exactly_the_transactions_it_gave_before_the_currency_is_no_longer_guessed(self, plugin: str, sample: str):
        """Guard (green today and after, lot L11): type, date, quantity, cash amount and cash currency of every transaction, in order."""
        out = _parse_sample(plugin, sample)
        shape = [(tx.type.value, tx.date.isoformat(), str(tx.quantity), str(tx.cash.amount) if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]

        assert hashlib.sha256(repr(shape).encode()).hexdigest()[:16] == SAMPLE_DIGESTS[(plugin, sample)], f"{plugin} {sample}: {len(shape)} transactions, not the ones of before the lot"

    def test_the_directa_sample_has_no_plain_string_warning_left(self):
        """The two string warnings of the sample (an unknown type, a missing type) are the two shared codes now."""
        out = _parse_sample("broker_directa", "directa-export.csv")

        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []

    @pytest.mark.parametrize(("plugin", "sample"), [("broker_cryptocom", _CRYPTOCOM), ("broker_cointracking", _COINTRACKING), ("broker_delta", _DELTA)], ids=["cryptocom", "cointracking", "delta"])
    def test_the_lane_k3c_g5_samples_have_no_plain_string_warning_left(self, plugin: str, sample: str):
        """Lane K3c G5: every warning of the three samples carries a code (Delta's «Summary» lines and crypto fee strings are gone)."""
        out = _parse_sample(plugin, sample)

        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []

    @pytest.mark.parametrize(
        ("plugin", "sample"),
        [("broker_investimental", _INVESTIMENTAL), ("broker_intesa", _INTESA), ("broker_intesa", "intesa-lista.xlsx"), ("broker_intesa", "intesa-patrimonio.csv"), ("broker_intesa", "intesa-patrimonio.xlsx")],
        ids=["investimental", "intesa-lista-csv", "intesa-lista-xlsx", "intesa-patrimonio-csv", "intesa-patrimonio-xlsx"],
    )
    def test_the_lane_k3c_g6_samples_have_no_plain_string_warning_left(self, plugin: str, sample: str):
        """Lane K3c G6: every warning of the samples carries a code (Investimental's «final state oot» and «Summary» lines are gone; Intesa's samples
        give no note, a guard). The Investimental sample keeps exactly its fee notice."""
        out = _parse_sample(plugin, sample)
        assert out.transactions, f"presence barrier: {sample} gives no transaction"

        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []
        if plugin == "broker_investimental":
            assert [notice.code for notice in out.warnings] == ["investimental_fee_from_order_log"], [(notice.code, notice.message) for notice in out.warnings]

    @pytest.mark.parametrize("sample", ["traderepublic-export.csv", "traderepublic-transactions.csv", "traderepublic-transactions-excel.csv"])
    def test_the_traderepublic_sample_has_no_plain_string_warning_left(self, sample: str):
        out = _parse_sample("broker_traderepublic", sample)

        assert [(notice.code, notice.message) for notice in out.warnings if notice.code == "legacy"] == []

    @pytest.mark.parametrize("sample", ["intesa-lista.xlsx", "intesa-patrimonio.xlsx"])
    def test_intesa_the_xlsx_samples_list_no_row_left_out(self, sample: str):
        """The .xlsx twins of the Intesa samples (not in SAMPLE_LISTINGS: its fixture guard reads a sample as text lines) list neither shared
        code and keep no plain string warning."""
        out = _parse_sample("broker_intesa", sample)
        assert out.transactions, f"presence barrier: {sample} gives no transaction"

        assert [(notice.code, notice.message) for notice in out.warnings if notice.code in (*SHARED_CODES, "legacy")] == []

    def test_the_ca_samples_give_none_of_the_three_codes_that_ask_for_a_report(self):
        """Guard (green today and after): the two Crédit Agricole samples hold no unknown causale and no invalid amount."""
        found = {(sample, notice.code) for sample in ("credit_agricole-export.csv", "credit_agricole-conti.csv") for notice in _parse_sample("broker_credit_agricole", sample).warnings if notice.code in CA_CODES}

        assert found == set()


class TestVersions:
    """B — the output for the same file changes (its notices), so every plugin bumps its version and the files already parsed offer a new parse."""

    @pytest.mark.parametrize(("code", "version"), sorted(NEW_VERSIONS.items()), ids=sorted(NEW_VERSIONS))
    def test_the_plugin_version_is_bumped(self, code: str, version: str):
        assert _plugin(code).plugin_version == version, f"{code}: plugin_version is {_plugin(code).plugin_version!r}, expected {version}"


# =============================================================================
# C. THE CONTRACT — over every registered plugin
# =============================================================================


@dataclass(frozen=True)
class PluginSkips:
    """How a plugin is held to «known rows quietly, unknown rows loudly».

    ``unknown`` and ``unreadable`` are the ids of the ``SKIP_CASES`` that build a file with such a row (None: the plugin has no such row
    to report, and ``note`` says why). ``own_test`` names the file that tests a plugin with its own cure.
    """

    unknown: Optional[str]
    unreadable: Optional[str]
    note: str = ""
    own_test: Optional[str] = None


ROW_SKIPS_BY_PLUGIN: Dict[str, PluginSkips] = {
    "broker_degiro": PluginSkips("degiro-unknown-description", "degiro-unreadable-date", "both are degiro_unknown_rows, with report_issue"),
    "broker_credit_agricole": PluginSkips("ca-securities-unknown-causale", "ca-account-invalid-amount"),
    "broker_scalable": PluginSkips("scalable-unknown-status", "scalable-empty-status"),
    "broker_scalable_deposit": PluginSkips("scalable-deposit-unknown-status", "scalable-deposit-empty-status"),
    "broker_directa": PluginSkips("directa-unknown-type", "directa-unreadable-date"),
    "broker_revolut": PluginSkips("revolut-stock-split", "revolut-invalid-date", "lane K3c G4, D4: RowSkips replaces D-W85-4, no plain strings left (the Invest and the Crypto layout both)"),
    "broker_trading212": PluginSkips("trading212-stock-split", "trading212-invalid-date", "lane K3c G1: it no longer keeps plain strings, an unknown action, an invalid date and a missing asset are RowSkips notices"),
    "broker_etoro": PluginSkips("etoro-unknown-type", "etoro-invalid-date", "beta, RowSkips since lane K3b: an unknown type, an invalid date, a row without its asset", own_test="test_brim_etoro.py"),
    "broker_traderepublic": PluginSkips("traderepublic-unknown-type", "traderepublic-invalid-date"),
    "broker_swissquote": PluginSkips("swissquote-unknown-transaction", "swissquote-invalid-date"),
    "broker_ibkr": PluginSkips("ibkr-unknown-direction", "ibkr-invalid-date"),
    "broker_fineco": PluginSkips("fineco-unknown-operation", "fineco-unreadable-date", "left the beta in W-B92: too few cells, unreadable date and empty description are rows_unreadable"),
    OWN_CODE_DANSKE: PluginSkips(None, None, "own code, tested in test_brim_danske_bank.py (W-B85)", own_test="test_brim_danske_bank.py"),
    "broker_xtb": PluginSkips(
        None,
        None,
        "🔬 Alpha (no longer beta since 1.4.0), it uses the shared notices since lane 83; 2.0.0 reads only the History report workbook (.xlsx), which this file cannot build from a text sample: its unknown, unreadable and unpaired-transfer rows are tested in test_brim_xtb.py",
        own_test="test_brim_xtb.py",
    ),
    "broker_avanza": PluginSkips("avanza-unknown-type", "avanza-invalid-date", "beta since lane K3 L10: the other rows it cannot import are tested in test_brim_beta_importers.py"),
    "broker_bux": PluginSkips("bux-unknown-type", "bux-invalid-date", "beta since lane K3 L10: the other rows it cannot import are tested in test_brim_beta_importers.py"),
    "broker_disnat": PluginSkips("disnat-unknown-type", "disnat-invalid-date", "beta since lane K3 L10: the other rows it cannot import are tested in test_brim_beta_importers.py"),
    "broker_freetrade": PluginSkips("freetrade-unknown-type", "freetrade-invalid-date", "beta, RowSkips since lane K3 L11: the other rows it cannot import are tested in test_brim_beta_importers.py"),
    "broker_coinbase": PluginSkips("coinbase-unknown-type", "coinbase-invalid-date", "beta, RowSkips since lane K3 L11: the other rows it cannot import are tested in test_brim_beta_importers.py"),
    "broker_bitvavo": PluginSkips("bitvavo-unknown-type", "bitvavo-invalid-date", "beta, RowSkips since lane K3b: its wrong signs and the other rows it leaves out are tested in test_brim_bitvavo.py", own_test="test_brim_bitvavo.py"),
    "broker_finpension": PluginSkips("finpension-unknown-category", "finpension-invalid-date", "beta, RowSkips since lane K3c G2"),
    "broker_investengine": PluginSkips("investengine-unknown-type", "investengine-invalid-date", "beta, RowSkips since lane K3c G2"),
    "broker_rabobank": PluginSkips("rabobank-unknown-type", "rabobank-invalid-date", "beta, RowSkips since lane K3c G2"),
    "broker_relai": PluginSkips("relai-unknown-type", "relai-invalid-date", "beta, RowSkips since lane K3c G3"),
    "broker_parqet": PluginSkips("parqet-unknown-type", "parqet-invalid-date", "beta, RowSkips since lane K3c G3"),
    "broker_saxo": PluginSkips("saxo-unknown-trade-event", "saxo-invalid-date", "beta, RowSkips since lane K3c G4; a trade whose event currency differs from the instrument currency is not imported (D2)"),
    "broker_schwab": PluginSkips("schwab-unknown-action", "schwab-invalid-date", "beta, RowSkips since lane K3c G3"),
    "broker_cryptocom": PluginSkips("cryptocom-unknown-kind", "cryptocom-invalid-timestamp", "beta, RowSkips since lane K3c G5; internal transfers and lockups are silent (D3); a reward without units is a coded warning (D5)"),
    "broker_cointracking": PluginSkips("cointracking-unknown-type", "cointracking-invalid-date", "beta, RowSkips since lane K3c G5; a list-based layout (three «Cur.» columns)"),
    "broker_delta": PluginSkips("delta-unknown-way", "delta-invalid-date", "beta, RowSkips since lane K3c G5; a crypto-to-crypto BUY/SELL is left out whole (D1)"),
    "broker_intesa": PluginSkips(
        "intesa-unknown-operation",
        "intesa-unreadable-date",
        "left the beta in lane 82 LABELS: an unreadable Importo is rows_unreadable too; the patrimonio snapshot's notes are coded (lane K3c G6, D6), never row skips",
    ),
    "broker_investimental": PluginSkips(
        None,
        "investimental-missing-order-id",
        "beta, RowSkips since lane K3c G6: it has no row it does not recognise (an order it knows it may drop is silent, rule 10); an order it cannot read is rows_unreadable on its final row, tested on orders of several rows in test_brim_investimental.py",
        own_test="test_brim_investimental.py",
    ),
    "broker_deblock": PluginSkips(
        "deblock-unknown-type",
        "deblock-unreadable-amount",
        "a new plugin, still beta in the docs, but it uses the shared notices from day one (1.0.0); its other unknown and unreadable rows are tested in test_brim_deblock.py",
        own_test="test_brim_deblock.py",
    ),
}

CONTRACT_PARAMS = [pytest.param(plugin, kind, getattr(skips, kind), id=f"{plugin}-{kind}") for plugin, skips in sorted(ROW_SKIPS_BY_PLUGIN.items()) for kind in ("unknown", "unreadable") if getattr(skips, kind) is not None]


class TestTheContract:
    """C — every registered plugin is classified, and each in-scope plugin leaves no row out silently."""

    def test_every_registered_plugin_is_in_exactly_one_set(self):
        registered = set(_registered())
        in_scope, pending = set(ROW_SKIPS_BY_PLUGIN), set(ROW_SKIPS_PENDING)

        assert not in_scope & pending, f"in both ROW_SKIPS_BY_PLUGIN and ROW_SKIPS_PENDING: {sorted(in_scope & pending)}"
        unclassified = sorted(registered - in_scope - pending)
        assert not unclassified, (
            f"new plugin(s) {unclassified}: classify each. A stable plugin goes in ROW_SKIPS_BY_PLUGIN with how to build a file with an unknown row and an unreadable one "
            f"(skill brim-plugin rule 10: known rows quietly, unknown rows loudly, report_issue); a beta plugin goes in ROW_SKIPS_PENDING with the reason written here "
            f"(beta decision of 19/10/2026, W-B86: only the stable plugins)."
        )
        stale = sorted((in_scope | pending) - registered)
        assert not stale, f"classified but not registered (renamed or removed?): {stale}"

    def test_a_plugin_with_a_case_names_the_cases_of_its_own_plugin(self):
        problems = []
        for plugin, skips in ROW_SKIPS_BY_PLUGIN.items():
            for kind in ("unknown", "unreadable"):
                case_id = getattr(skips, kind)
                if case_id is None:
                    continue
                case = CASES_BY_ID.get(case_id)
                if case is None:
                    problems.append(f"{plugin}: {kind} names the case {case_id!r}, which does not exist")
                elif case.plugin != plugin or case.kind != kind:
                    problems.append(f"{plugin}: {kind} names {case_id!r}, a {case.kind} case of {case.plugin}")
            if skips.own_test is None and skips.unknown is None:
                problems.append(f"{plugin}: no unknown-row case and no own test")
            if (skips.unknown is None or skips.unreadable is None) and not skips.note.strip():
                problems.append(f"{plugin}: a missing case needs a note saying why")
        assert not problems, problems

    def test_the_plugin_with_its_own_cure_has_its_test_file(self):
        folder = Path(__file__).parent
        missing = [skips.own_test for skips in ROW_SKIPS_BY_PLUGIN.values() if skips.own_test and not (folder / skips.own_test).is_file()]

        assert not missing, f"the tests of the plugins with their own cure are not here: {missing}"

    @pytest.mark.parametrize(("plugin", "kind", "case_id"), CONTRACT_PARAMS)
    def test_a_row_left_out_is_never_lost_in_silence(self, plugin: str, kind: str, case_id: str, tmp_path: Path):
        """The contract: the row is listed in a ``warning`` notice that asks for a report and names its line (a row that is imported in part, as the unknown causale of
        Crédit Agricole, is listed too), and an unreadable row gives no transaction — no row is lost without a word."""
        case = CASES_BY_ID[case_id]
        base, out, line = _parse_case(case, tmp_path)

        imported = len(out.transactions) > len(base.transactions)
        listed = [notice for notice in out.warnings if notice.severity == "warning" and (notice.context or {}).get("report_issue") is True and line in {number for evidence in notice.evidence for number in evidence.row_numbers}]
        assert listed, f"{plugin}: the {kind} row on line {line} is in no warning notice with report_issue: {[(n.code, n.severity, n.context) for n in out.warnings]}"
        assert not (kind == "unreadable" and imported), f"{plugin}: the unreadable row on line {line} is imported"
        assert not [n.message for n in out.warnings if n.code == "legacy" and re.search(rf"\b(Row|Riga) {line}\b", n.message)], f"{plugin}: a plain string warning still names line {line}"


# =============================================================================
# D. THE CATALOGUE — the keys the two shared codes need
# =============================================================================

SHARED_KEYS = [f"importWizard.{family}.{code}" for family in ("brimNotice", "brimEvidence") for code in SHARED_CODES]


def _entry(catalogue: Dict[str, Any], key: str) -> Any:
    """The entry at a dotted i18n key, or None when a part of the path is missing."""
    node: Any = catalogue
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


class TestTheCatalogue:
    """D — the wizard words the two shared notices (``importWizard.brimNotice.<code>``) and the comment under their table (``importWizard.brimEvidence.<code>``)
    in the UI language; the notice takes the row count as the ICU variable ``count``."""

    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_the_four_keys_have_a_wording(self, language: str):
        catalogue = load_catalog(language, fallback=False)

        missing = [key for key in SHARED_KEYS if not isinstance(_entry(catalogue, key), str) or not _entry(catalogue, key).strip()]

        assert not missing, f"{language}.json: {len(missing)} of {len(SHARED_KEYS)} key(s) missing or empty: {missing}"

    @pytest.mark.parametrize("language", UI_LANGUAGES)
    @pytest.mark.parametrize("code", SHARED_CODES)
    def test_the_notice_takes_the_row_count_as_an_icu_variable(self, language: str, code: str):
        text = _entry(load_catalog(language, fallback=False), f"importWizard.brimNotice.{code}")

        assert isinstance(text, str) and "{count" in text, f"{language}.json importWizard.brimNotice.{code} must use the ICU variable {{count}} (the notice context has it): {text!r}"
