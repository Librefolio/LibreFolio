"""
Test Suite: Crédit Agricole report sets — the rows, the classes, rule M, the pairs and the balances (W5-7, steps 2-5)

The modules under test are not wired to the plugin yet, so they are tested directly:

- ``broker_credit_agricole._rows``: the two exports read as rows (``read_securities``, ``read_account``), what the XLSX
  header (the testata) states, ``account_fingerprint``, ``detect_role``;
- ``broker_credit_agricole._report_set``: rule M with the Crédit Agricole policy, the classes of a row, the pairs of a
  securities row and an account row, the statements, intervals and holes of the account balances, the truth points
  (``Analysis``), ``describe_member`` and ``describe_set``;
- ``broker_credit_agricole._classify``: the causale registry (its tiers).

What is pinned, by area (letters follow the plan, W5-7):

- A reading: what is not a row (blank rows, rows without a date or a causale, the recap footer), a zero amount dropped,
  an unreadable amount kept as ``invalid``; ``cells`` keep the file's text; the testata in its two spellings (label and
  value in one cell, or the value in the next filled cell) and the five-digit year ``02026`` only there;
  ``chain_closes``; ``account_fingerprint``;
- B ``detect_role`` for CSV and XLSX; ``None`` for anything else;
- C ``describe_member``: role, rows and coverage on the ``trade`` and ``value`` axes;
- D rule M: identical rows once, a download cut mid-day loses the day without a mismatch, two downloads that contradict
  are a mismatch, multiplicity inside one file is kept;
- E classes of a securities row and of an account row;
- F pairing: the key is the kind of fact, the amount to the cent and the VALUE date; operation dates may differ; no
  guess on ambiguity; the outcome of every row;
- G balances: ``explained_by_rows`` cell by cell and the six scenarios of the plan (closed chain, the real-world hole,
  the key test that the hole disappears once the rows are there, a broken chain, a CSV-only set, a broken interval
  after a good opening);
- H in-flight cash; I opening positions; J zones; K dates (the operation date is never replaced by the value date);
- L ``describe_set``.

From the section "W5-7 STEP 6" on, the subject is the plugin ``broker_credit_agricole`` 2.0.0 wired to that analysis: its
contract, ``combine`` (the combined table), ``parse`` (the combined file), the standalone account rows (parity with 1.5.0, as
literals) and the end-to-end proofs (``apply_history`` and ``compute_gap_fix`` on a private in-memory database).

The last section, "LINKED CHARGES" (project 66, wave P2b), pins which FEE/TAX names which parent: the withholding of a coupon
its coupon, «SPESE STACCO CEDOLA DEL <date> … TIT: <ISIN>» the one coupon of that ISIN and date, «ADDEBITO CAPITAL GAIN …
DATA:<date>» the one sale or redemption of that day; anything else stays free.

Every file is synthetic: written under ``tmp_path_factory`` by the builders of this module, with invented names, ISINs,
dossier numbers and amounts. No server, no database, no network, no clock: pure.

Plan: LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/04_importTransactions/plan-phase01ImportTransactions.prompt.md,
section "W5-7 · Crédit Agricole sui report set — piano dettagliato".
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import openpyxl
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlmodel import SQLModel

import backend.app.db.models  # noqa: F401 — registers the app tables on SQLModel.metadata (the end-to-end proofs of step 6)
from backend.app.db.models import Asset, AssetType, Broker, Transaction, TransactionType
from backend.app.schemas.brim import BRIMAssetMapping, BRIMCheckpoint, BRIMCombinedTable, BRIMCoverage, BRIMEvidence, BRIMFileInfo, BRIMFileStatus, BRIMGapFixRequest, BRIMParseOutput, BRIMTruthCash, is_fake_asset_id
from backend.app.schemas.common import Currency, DateRangeModel
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim import brim_report_sets, storage
from backend.app.services.brim.brim_gap_fix import compute_gap_fix
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider, BRIMSetRequiredError
from backend.app.services.brim.combined_files import write_combined_csv
from backend.app.services.brim.duplicates import detect_tx_duplicates
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers.broker_credit_agricole import _classify as classify_module
from backend.app.services.brim_providers.broker_credit_agricole._booking import SECURITIES_EVIDENCE_HEADERS
from backend.app.services.brim_providers.broker_credit_agricole._report_set import (
    ZONE_BEFORE,
    ZONE_GAP,
    ZONE_WINDOW,
    Analysis,
    Statement,
    classify_account,
    classify_securities,
    describe_member,
    describe_set,
    explained_by_rows,
    pair_rows,
)
from backend.app.services.brim_providers.broker_credit_agricole._rows import (
    ACCOUNT_COLUMNS,
    ROLE_ACCOUNT,
    ROLE_SECURITIES,
    SECURITIES_COLUMNS,
    AccountRow,
    SecuritiesRow,
    account_fingerprint,
    detect_role,
    parse_testata_date,
    read_account,
    read_securities,
)
from backend.app.services.brim_providers.broker_credit_agricole._rows import (
    Testata as Header,
)
from backend.app.services.financial_math.native_cash import cash_movement_from_transaction, first_negative_cash, native_balances
from backend.test_scripts.brim_charge_links import (
    RowKey,
    assert_charge_link_structure,
    assert_expected_charge_links,
    assert_sample_reimport_adds_nothing,
    changes_besides_links,
    load_previous_snapshot,
    sample_input,
    sample_reimport_report,
    version_tuple,
)
from backend.test_scripts.brim_samples import SampleDir

# =============================================================================
# CONSTANTS
# =============================================================================

SECURITIES_CSV_HEADER = "Data operazione;Nome;Divisa;Causale;Prezzo;Divisa;Cambio;Quantità;Controvalore in Euro;Data valuta"
ACCOUNT_CSV_HEADER = "Data Op.;Data Val.;Causale;Descrizione;Importo;Divisa"

INCOME_CAUSALE = "CEDOLE, DIVIDENDI, PREMI ESTRATTI"
TRADE_CAUSALE = "COMPRAVENDITA TITOLI/FONDI/OPZIONI"
SCT_CAUSALE = "GIROCONTO/BONIFICO"
MATURITY_CAUSALE = "TITOLI SCADUTI O ESTRATTI"

# Invented securities. The securities export prints the name in full, the account export truncates it (a prefix).
BOND_A, BOND_A_ACC, ISIN_A = "BTP SAMPLE 1/12/2026 1.25%", "BTP SAMPLE 1/12/2026", "IT0000000001"
BOND_B, BOND_B_ACC, ISIN_B = "BTP DEMO 15/03/2033 3.35%", "BTP DEMO 15/03/2033", "IT0000000002"
FUND_X = "SAMPLE GLOB EQ FUND"
FUND_R_SEC, FUND_R_ACC = "SAMPLE FUND SICAV CL B", "SAMPLE FUND SICAV"

SAME = "="  # a value date equal to the operation date


# =============================================================================
# BUILDERS — the two exports as the bank writes them, from invented rows
# =============================================================================


def d(text: str) -> date:
    return date.fromisoformat(text)


def dmy(text: str) -> str:
    return d(text).strftime("%d/%m/%Y")


def it(amount: Any, *, thousands: bool = True) -> str:
    """A number as the bank writes it: comma decimal, dot thousands (``1.234,56``)."""
    places = max(2, -Decimal(str(amount)).as_tuple().exponent)  # an amount written with three decimals (1000,005) keeps them
    text = f"{abs(Decimal(str(amount))):,.{places}f}".replace(",", "\x00").replace(".", ",").replace("\x00", "." if thousands else "")
    return ("-" if Decimal(str(amount)) < 0 else "") + text


@dataclass(frozen=True)
class Sec:
    """One securities row. Dates are ISO; ``value`` is ``"="`` (the operation date), a date, or ``""`` (empty cell)."""

    op: str
    name: str
    causale: str
    qty: str = "0"
    ctv: str = "0"
    value: str = SAME
    currency: str = "EUR"

    def value_text(self) -> str:
        return dmy(self.op) if self.value == SAME else (dmy(self.value) if self.value else "")


@dataclass(frozen=True)
class Acc:
    """One account row. ``amount`` is a plain decimal text, or any text written as is (an unreadable amount)."""

    op: str
    causale: str
    desc: str
    amount: str
    value: str = SAME
    currency: str = "EUR"

    def value_text(self) -> str:
        return dmy(self.op) if self.value == SAME else (dmy(self.value) if self.value else "")

    def amount_text(self, *, apostrophe: bool = True) -> str:
        try:
            number = Decimal(self.amount)
        except Exception:  # noqa: BLE001 — a test amount that is not a number is written as is, on purpose
            return self.amount
        return ("'-" if apostrophe else "-") + it(abs(number)) if number < 0 else it(number)


def _sec_cells(row: Sec) -> List[str]:
    return [dmy(row.op), row.name, row.currency, row.causale, "0,00", row.currency, "1", row.qty, it(row.ctv) if row.ctv != "" else "", row.value_text()]


def _acc_cells(row: Acc) -> List[str]:
    return [dmy(row.op), row.value_text(), row.causale, row.desc, row.amount_text(), row.currency]


def _write_text(path: Path, lines: Sequence[str]) -> Path:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return path


def write_securities_csv(path: Path, rows: Sequence[Sec], *, extra: Sequence[str] = ()) -> Path:
    return _write_text(path, [SECURITIES_CSV_HEADER, *(";".join(_sec_cells(row)) for row in rows), *extra])


def write_securities_xlsx(
    path: Path,
    rows: Sequence[Sec],
    *,
    dossier: str = "1234500001",
    support: str = "9876500002",
    liquidity: Optional[str] = "7.250,00 EUR",
    updated: Optional[str] = "25/07/02026",
) -> Path:
    """The securities XLSX: a preamble, two empty leading columns, the ``Divisa`` cell holding the causale (a real quirk),
    and recap rows without a date at the end."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append([])
    sheet.append([])
    sheet.append([None] * 11 + ["Lista Movimenti Deposito Titoli"])
    sheet.append([])
    sheet.append([])
    sheet.append([None, None, "Dossier n.", dossier] if dossier else [])
    sheet.append([None, None, "C/C di appoggio", support, None, None, None, None, None, None, "Data Aggiornamento", updated] if support else [None] * 10 + ["Data Aggiornamento", updated])
    sheet.append([None, None, "Liquidità", liquidity, None, None, None, None, None, None, "Intestatari", "ROSSI MARIO"] if liquidity else [])
    sheet.append([])
    sheet.append([None, None, "Data operazione", "Nome", "Divisa", "Causale", "Prezzo", "Divisa prezzo", "Cambio", "Quantità", "Ctv in Eur", "Data Valuta"])
    for row in rows:
        sheet.append([None, None, dmy(row.op), row.name, row.causale, row.causale, "0,00", row.currency, "1", row.qty, it(row.ctv) if row.ctv != "" else "", row.value_text()])
    sheet.append([None, None, None, "Totale operazioni", None, None, None, None, None, None, "0,00"])
    sheet.append([None, None, "Riepilogo cedole", None, None, None, None, None, None, None, "0,00"])
    workbook.save(path)
    return path


def write_account_csv(path: Path, rows: Sequence[Acc], *, extra: Sequence[str] = ()) -> Path:
    return _write_text(path, [ACCOUNT_CSV_HEADER, *(";".join(_acc_cells(row)) for row in rows), *extra])


def write_account_xlsx(
    path: Path,
    rows: Sequence[Acc],
    *,
    opening: Optional[str] = None,
    closing: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    form: str = "one_cell",
    thousands: bool = False,
) -> Path:
    """The account XLSX with its testata above the table.

    ``form``: ``one_cell`` (``Saldo Iniziale 1000,00 EUR`` in one cell), ``next_cell`` (the label in a cell, the value in
    the next filled cell, as text) or ``typed`` (the same, but numbers and dates are real cells).
    """
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Lista Movimenti Conto"])
    balances: List[Any] = []
    periods: List[Any] = []
    for label, column, amount, day_text in (("Saldo Iniziale", 0, opening, None), ("Saldo Finale", 3, closing, None), ("Data dal", 0, None, date_from), ("Data al", 3, None, date_to)):
        value: Any = None
        if amount is not None:
            value = f"{it(amount, thousands=thousands)} EUR" if form != "typed" else float(Decimal(amount))
        elif day_text is not None:
            value = dmy(day_text) if form != "typed" else datetime.combine(d(day_text), datetime.min.time())
        if value is None:
            continue
        target = balances if amount is not None else periods
        while len(target) < column + 3:
            target.append(None)
        if form == "one_cell":
            target[column] = f"{label} {value}"
        else:
            target[column] = label
            target[column + 2] = value
    if balances:
        sheet.append(balances)
    if periods:
        sheet.append(periods)
    sheet.append([])
    sheet.append(["Data Op.", "Data Val.", "Causale", "Descrizione", "Importo", "Divisa"])
    for row in rows:
        sheet.append(_acc_cells(row))
    sheet.append(["Totale Entrate/Uscite/Movimenti €", None, None, None, "0,00"])
    sheet.append([None, None, None, "Totale Entrate/Uscite/Movimenti €", "0,00"])
    workbook.save(path)
    return path


class Work:
    """A folder of synthetic files, and the analysis of a set of them."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.count = 0

    def _path(self, stem: str, extension: str) -> Path:
        self.count += 1
        return self.folder / f"{stem}-{self.count}.{extension}"

    def sec(self, rows: Sequence[Sec], kind: str = "csv", **options: Any) -> Path:
        if kind == "csv":
            return write_securities_csv(self._path("securities", "csv"), rows, **options)
        return write_securities_xlsx(self._path("securities", "xlsx"), rows, **options)

    def acc(self, rows: Sequence[Acc], kind: str = "csv", **options: Any) -> Path:
        if kind == "csv":
            return write_account_csv(self._path("account", "csv"), rows, **options)
        return write_account_xlsx(self._path("account", "xlsx"), rows, **options)

    def text(self, name: str, lines: Sequence[str]) -> Path:
        return _write_text(self.folder / name, lines)

    @staticmethod
    def analysis(sec: Sequence[Path] = (), acc: Sequence[Path] = ()) -> Analysis:
        return Analysis({ROLE_SECURITIES: list(sec), ROLE_ACCOUNT: list(acc)})


@pytest.fixture
def work(tmp_path_factory: pytest.TempPathFactory) -> Work:
    return Work(tmp_path_factory.mktemp("ca"))


# --- row factories: the facts of the plan (a coupon, a purchase, a fund redemption, a maturity) --------------------


def coupon_sec(op: str, amount: str, *, name: str = BOND_A, value: str = SAME, qty: str = "40000", currency: str = "EUR") -> Sec:
    return Sec(op, name, "CEDOLA", qty, amount, value, currency)


def coupon_acc(op: str, amount: str, *, name: str = BOND_A_ACC, isin: str = ISIN_A, ritenuta: str = "31,25", value: str = SAME, currency: str = "EUR") -> Acc:
    desc = f"CEDOLA:{name} {isin} DOS:00000/00000000 NOMINALE: 40.000,00 TASSO: 1,25 ALIQ: 12,50 RITENUTA: {ritenuta} DATA : 01/06/2026 N.MOVIM: 1"
    return Acc(op, INCOME_CAUSALE, desc, amount, value, currency)


def buy_sec(op: str, amount: str, *, name: str = BOND_B, qty: str = "5000", value: str = SAME) -> Sec:
    return Sec(op, name, "ACQ.CONT.SU MERC.", qty, amount, value)


def buy_acc(op: str, amount: str, *, name: str = BOND_B_ACC, value: str = SAME) -> Acc:
    return Acc(op, TRADE_CAUSALE, f"NOTA INF. ACQ. TIT:{name} DOSS:00000/00000000", f"-{amount}", value)


def fund_buy_sec(op: str, amount: str, *, value: str = SAME) -> Sec:
    return Sec(op, FUND_X, "SICAV: SOTTOSCR", "1867.178", amount, value)


def fund_buy_acc(op: str, amount: str, *, value: str = SAME) -> Acc:
    return Acc(op, TRADE_CAUSALE, f"SOTTOSC SICAV ORD.:2026/000000001 {FUND_X}", f"-{amount}", value)


def redeem_sec(op: str, amount: str, *, name: str = FUND_R_SEC, value: str = SAME) -> Sec:
    return Sec(op, name, "FONDI: RIMBORSO", "100", amount, value)


def redeem_acc(op: str, amount: str, *, name: str = FUND_R_ACC, value: str = SAME) -> Acc:
    return Acc(op, SCT_CAUSALE, f"ORD:{name} DT.ORD:000000 DESCR.OPERAZIONE SCT::RIMBORSI: : :SU {name} CL B", amount, value)


def matured_sec(op: str, amount: str, *, name: str = BOND_A, value: str = SAME) -> Sec:
    return Sec(op, name, "TITOLI SCADUTI", "40000", amount, value)


def matured_acc(op: str, amount: str, *, name: str = BOND_A_ACC, value: str = SAME) -> Acc:
    return Acc(op, MATURITY_CAUSALE, f"RIMB.TIT. {name} (0000000 ) DOS:00000/00000000", amount, value)


def transfer_sec(op: str, name: str, qty: str, *, causale: str = "GIRO ALTRO DOSSIER", value: str = SAME) -> Sec:
    return Sec(op, name, causale, qty, "0", value)


def pos_acc(op: str, amount: str, tag: str = "a") -> Acc:
    return Acc(op, "PAGAMENTO TRAMITE POS", f"POS CARTA 00000000 {tag}", amount)


def salary_acc(op: str, amount: str, tag: str = "a") -> Acc:
    return Acc(op, "ACCREDITO EMOLUMENTI", f"STIPENDIO SAMPLE {tag}", amount)


FACTORIES: Dict[str, Tuple[Callable[..., Sec], Callable[..., Acc]]] = {
    "coupon": (coupon_sec, coupon_acc),
    "buy": (buy_sec, buy_acc),
    "redeem": (redeem_sec, redeem_acc),
    "matured": (matured_sec, matured_acc),
}


# --- helpers to read results ---------------------------------------------------------------------------------------


def pick(rows: Sequence[Any], **attrs: Any) -> Any:
    """The one row whose attributes equal ``attrs`` (a row is found by what it is, never by its position)."""
    found = [row for row in rows if all(getattr(row, key) == value for key, value in attrs.items())]
    assert len(found) == 1, f"{len(found)} rows match {attrs}"
    return found[0]


def codes(analysis: Analysis) -> List[str]:
    return [notice.code for notice in analysis.set_notices()]


def notice_of(analysis: Analysis, code: str) -> Any:
    return pick(analysis.set_notices(), code=code)


def outcome_of(row: Any) -> Tuple[str, str]:
    return row.outcome.kind, row.outcome.reason


@dataclass
class Paired:
    securities: List[SecuritiesRow]
    account: List[AccountRow]
    pairs: List[Tuple[SecuritiesRow, AccountRow]]
    ambiguous: List[Any]

    def indexes(self) -> set:
        return {(self.securities.index(sec), self.account.index(acc)) for sec, acc in self.pairs}


def pair(work: Work, secs: Sequence[Sec], accs: Sequence[Acc]) -> Paired:
    """Read two files and run ``pair_rows`` on their rows, with no rule M and no balances in between."""
    securities = read_securities(work.sec(secs)).rows
    account = read_account(work.acc(accs)).rows
    for sec in securities:
        sec.klass = classify_securities(sec)
    for acc in account:
        acc.klass, acc.tier = classify_account(acc)
    pairs, ambiguous = pair_rows(securities, account)
    return Paired(securities, account, pairs, ambiguous)


def acc_row(op: str, amount: str, *, causale: str = "X", description: str = "", value: Optional[str] = None) -> AccountRow:
    day = d(op)
    return AccountRow(1, 1, 2, day, d(value) if value else day, causale, description, None if amount == "?" else Decimal(amount), "EUR", {})


def sec_row(causale: str, *, name: str = "N", op: str = "2026-01-02") -> SecuritiesRow:
    return SecuritiesRow(1, 1, 2, d(op), d(op), name, causale, None, None, None, "EUR", {})


# =============================================================================
# A. READING
# =============================================================================


class TestReadingSecurities:
    def test_what_is_a_row_and_what_is_not(self, work):
        path = work.text(
            "securities-mixed.csv",
            [
                SECURITIES_CSV_HEADER,
                f"01/06/2026;{BOND_A};EUR;CEDOLA;0,00;EUR;1;40000;187,50;01/06/2026",
                "",
                ";;;;;;;;;",
                ";NO DATE;EUR;CEDOLA;0,00;EUR;1;100;10,00;01/06/2026",
                "02/06/2026;NO CAUSALE;EUR;;0,00;EUR;1;100;10,00;02/06/2026",
                f"03/06/2026;{FUND_X};EUR;SICAV: SOTTOSCR;25,10;EUR;1;1867.178;46.870,00;05/06/2026",
                ";Totale operazioni;;;;;;;;",
            ],
        )
        rows = read_securities(path).rows
        assert [row.causale for row in rows] == ["CEDOLA", "SICAV: SOTTOSCR"]
        coupon, fund = rows
        assert (coupon.op, coupon.value, coupon.name, coupon.currency) == (d("2026-06-01"), d("2026-06-01"), BOND_A, "EUR")
        assert (coupon.qty, coupon.ctv) == (Decimal("40000"), Decimal("187.50"))
        assert (fund.op, fund.value) == (d("2026-06-03"), d("2026-06-05"))
        assert (fund.qty, fund.ctv, fund.price) == (Decimal("1867.178"), Decimal("46870.00"), Decimal("25.10"))
        # The file's own text is kept next to the parsed value.
        assert coupon.cells["Controvalore"] == "187,50"
        assert fund.cells["Quantità"] == "1867.178"
        assert fund.cells["Data valuta"] == "05/06/2026"
        # The row number is the physical line (header = 1), so the blank lines count.
        assert (coupon.row, fund.row) == (2, 7)
        assert fund.source == "securities:7"

    def test_the_causale_is_upper_cased_and_a_value_date_may_be_empty(self, work):
        path = work.text("securities-lower.csv", [SECURITIES_CSV_HEADER, f"01/06/2026;{BOND_A};EUR;cedola;0,00;EUR;1;40000;187,50;"])
        (row,) = read_securities(path).rows
        assert row.causale == "CEDOLA"
        assert row.value is None
        assert row.cells["Data valuta"] == ""

    def test_a_five_digit_year_is_only_read_in_the_testata_never_in_a_row(self, work):
        path = work.text("securities-year.csv", [SECURITIES_CSV_HEADER, f"01/06/02026;{BOND_A};EUR;CEDOLA;0,00;EUR;1;40000;187,50;01/06/2026"])
        assert read_securities(path).rows == []

    def test_xlsx_reads_like_the_csv_and_takes_the_currency_from_the_price_currency(self, work):
        rows = [coupon_sec("2026-06-01", "187.50"), fund_buy_sec("2026-06-03", "46870.00", value="2026-06-05"), buy_sec("2026-06-10", "5000.00", value="2026-06-12")]
        usd = Sec("2026-06-11", "SAMPLE US ETF", "ACQ.CONT.SU MERC.", "10", "900.00", SAME, "USD")
        as_tuple = lambda row: (row.op, row.value, row.name, row.causale, row.qty, row.ctv, row.currency)  # noqa: E731
        from_csv = read_securities(work.sec([*rows, usd], "csv")).rows
        from_xlsx = read_securities(work.sec([*rows, usd], "xlsx")).rows
        assert [as_tuple(row) for row in from_xlsx] == [as_tuple(row) for row in from_csv]
        assert pick(from_xlsx, name="SAMPLE US ETF").currency == "USD"
        # The recap rows at the foot are not rows.
        assert len(from_xlsx) == 4

    def test_the_securities_testata(self, work):
        testata = read_securities(work.sec([coupon_sec("2026-06-01", "187.50")], "xlsx")).testata
        assert testata.dossier == "1234500001"
        assert testata.support_account == "9876500002"
        assert testata.liquidity == Decimal("7250.00")
        assert testata.liquidity_currency == "EUR"
        assert testata.updated == date(2026, 7, 25)  # written 25/07/02026
        assert not testata.has_balances

    def test_a_csv_has_no_testata(self, work):
        testata = read_securities(work.sec([coupon_sec("2026-06-01", "187.50")])).testata
        assert testata == Header()
        assert account_fingerprint(testata) is None

    def test_a_file_without_the_header_has_no_rows(self, work):
        path = work.text("securities-nothing.csv", ["Colonna A;Colonna B", "1;2"])
        file = read_securities(path)
        assert file.rows == []
        assert file.testata == Header()


class TestReadingAccount:
    def test_what_is_a_row_and_what_is_not(self, work):
        path = work.text(
            "account-mixed.csv",
            [
                ACCOUNT_CSV_HEADER,
                "30/07/2026;30/07/2026;PAGAMENTO UTENZE;SDD A : UTILITY PROVIDER ADDEBITO SDD NUMERO 0000000001;'-61,20;EUR",
                "29/07/2026;29/07/2026;ACCREDITO EMOLUMENTI;PENSIONE SAMPLE;2.879,70;EUR",
                "28/07/2026;28/07/2026;COMMISSIONI/SPESE;STORNO AZZERATO;0,00;EUR",
                "27/07/2026;27/07/2026;COMMISSIONI/SPESE;STORNO AZZERATO CON APICE;'0,00;EUR",
                "26/07/2026;26/07/2026;PAGAMENTO TRAMITE POS;POS ILLEGGIBILE;n/d;EUR",
                "",
                ";;;;;",
                ";;PAGAMENTO UTENZE;SENZA DATA;'-5,00;EUR",
                "25/07/2026;25/07/2026;;SENZA CAUSALE;'-5,00;EUR",
                "Totale Entrate/Uscite/Movimenti €;;;;;",
                ";;;Totale Entrate;1234,00;",
            ],
        )
        rows = read_account(path).rows
        assert [row.description for row in rows] == ["SDD A : UTILITY PROVIDER ADDEBITO SDD NUMERO 0000000001", "PENSIONE SAMPLE", "POS ILLEGGIBILE"]
        utility, pension, unreadable = rows
        assert utility.amount == Decimal("-61.20")
        assert utility.cells["Importo"] == "'-61,20"  # the apostrophe is the file's text
        assert pension.amount == Decimal("2879.70")
        assert unreadable.amount is None
        assert unreadable.cells["Importo"] == "n/d"
        assert (utility.op, utility.value, utility.currency) == (d("2026-07-30"), d("2026-07-30"), "EUR")

    def test_an_unreadable_amount_is_an_invalid_row_that_is_excluded(self, work):
        analysis = work.analysis(acc=[work.acc([pos_acc("2026-07-26", "n/d"), pos_acc("2026-07-27", "-10.00", "b")])])
        invalid = pick(analysis.account, description="POS CARTA 00000000 a")
        assert invalid.klass == "invalid"
        assert outcome_of(invalid) == ("excluded", "invalid")
        assert outcome_of(pick(analysis.account, description="POS CARTA 00000000 b")) == ("standalone", "")

    def test_the_currency_defaults_to_eur_and_is_read_when_given(self, work):
        path = work.text("account-ccy.csv", [ACCOUNT_CSV_HEADER, "01/06/2026;01/06/2026;PAGAMENTO TRAMITE POS;POS A;'-1,00;", "02/06/2026;02/06/2026;PAGAMENTO TRAMITE POS;POS B;'-1,00;USD"])
        assert [row.currency for row in read_account(path).rows] == ["EUR", "USD"]

    def test_the_cells_keep_the_files_text(self, work):
        rows = read_account(work.acc([Acc("2026-06-01", "PAGAMENTO TRAMITE POS", "POS X", "-1234.50", "2026-06-03")])).rows
        (row,) = rows
        assert row.cells == {
            "Data Op.": "01/06/2026",
            "Data Val.": "03/06/2026",
            "Causale": "PAGAMENTO TRAMITE POS",
            "Descrizione": "POS X",
            "Importo": "'-1.234,50",
            "Divisa": "EUR",
        }


class TestTestata:
    @pytest.mark.parametrize("form", ["one_cell", "next_cell", "typed"])
    def test_the_testata_in_its_three_spellings(self, work, form):
        path = work.acc([pos_acc("2025-08-05", "-10.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-08-01", date_to="2025-12-31", form=form)
        testata = read_account(path).testata
        assert (testata.opening, testata.closing) == (Decimal("1000.00"), Decimal("1500.00"))
        assert (testata.date_from, testata.date_to) == (d("2025-08-01"), d("2025-12-31"))
        assert testata.currency == ("EUR" if form != "typed" else None)
        assert testata.has_balances
        assert testata.declared == (d("2025-08-01"), d("2025-12-31"))

    def test_thousands_separators_in_a_balance(self, work):
        path = work.acc([], "xlsx", opening="12345.60", closing="1000000.00", date_from="2025-08-01", date_to="2025-08-31", thousands=True)
        testata = read_account(path).testata
        assert (testata.opening, testata.closing) == (Decimal("12345.60"), Decimal("1000000.00"))

    def test_a_negative_balance(self, work):
        path = work.acc([], "xlsx", opening="-250.00", closing="40.00", date_from="2025-08-01", date_to="2025-08-31")
        assert read_account(path).testata.opening == Decimal("-250.00")

    def test_an_xlsx_without_a_testata_states_nothing(self, work):
        file = read_account(work.acc([pos_acc("2025-08-05", "-10.00")], "xlsx"))
        assert file.testata == Header()
        assert not file.testata.has_balances
        assert file.testata.declared is None
        assert file.chain_closes is None
        assert len(file.rows) == 1

    def test_a_partial_testata_has_no_balances(self, work):
        testata = read_account(work.acc([], "xlsx", opening="1000.00", date_from="2025-08-01", date_to="2025-08-31")).testata
        assert testata.opening == Decimal("1000.00")
        assert testata.closing is None
        assert not testata.has_balances

    def test_a_period_written_backwards_is_not_declared(self):
        assert Header(date_from=d("2025-09-01"), date_to=d("2025-08-01")).declared is None

    def test_a_csv_has_no_testata(self, work):
        file = read_account(work.acc([pos_acc("2025-08-05", "-10.00")]))
        assert file.testata == Header()
        assert file.chain_closes is None

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("25/07/02026", date(2026, 7, 25)),
            ("25/07/2026", date(2026, 7, 25)),
            ("Data Aggiornamento 25/07/02026", date(2026, 7, 25)),
            ("1/2/2026", date(2026, 2, 1)),
            ("31/02/2026", None),
            ("not a date", None),
            ("", None),
            (None, None),
            (date(2026, 7, 25), date(2026, 7, 25)),
            (datetime(2026, 7, 25, 10, 30), date(2026, 7, 25)),
        ],
    )
    def test_parse_testata_date(self, text, expected):
        assert parse_testata_date(text) == expected


class TestChainCloses:
    OPENING_ROWS = [salary_acc("2025-08-05", "500.00")]

    @pytest.mark.parametrize(
        ("closing", "expected"),
        [("1500.00", True), ("1500.01", True), ("1499.99", True), ("1500.02", False), ("1499.98", False), ("0.00", False)],
    )
    def test_the_chain_closes_to_the_cent(self, work, closing, expected):
        path = work.acc(self.OPENING_ROWS, "xlsx", opening="1000.00", closing=closing, date_from="2025-08-01", date_to="2025-08-31")
        assert read_account(path).chain_closes is expected

    def test_the_sum_is_over_every_row_of_the_file(self, work):
        rows = [salary_acc("2025-08-05", "500.00"), pos_acc("2025-08-06", "-120.40"), pos_acc("2025-08-07", "-79.60", "b")]
        path = work.acc(rows, "xlsx", opening="1000.00", closing="1300.00", date_from="2025-08-01", date_to="2025-08-31")
        assert read_account(path).chain_closes is True

    def test_an_unreadable_row_means_the_chain_is_not_checked(self, work):
        path = work.acc([*self.OPENING_ROWS, pos_acc("2025-08-06", "n/d")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-08-01", date_to="2025-08-31")
        assert read_account(path).chain_closes is None

    def test_a_zero_row_is_dropped_before_the_sum(self, work):
        path = work.acc([*self.OPENING_ROWS, pos_acc("2025-08-06", "0.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-08-01", date_to="2025-08-31")
        file = read_account(path)
        assert len(file.rows) == 1
        assert file.chain_closes is True

    def test_row_span(self, work):
        file = read_account(work.acc([salary_acc("2025-08-20", "1.00"), pos_acc("2025-08-05", "-1.00"), pos_acc("2025-08-12", "-1.00", "b")]))
        assert file.row_span == (d("2025-08-05"), d("2025-08-20"))
        assert read_account(work.acc([])).row_span is None


class TestAccountFingerprint:
    def _fingerprint(self, work, **options):
        return read_securities(work.sec([coupon_sec("2026-06-01", "187.50")], "xlsx", **options)).testata

    def test_it_is_a_sha256_hex_and_never_contains_the_numbers(self, work):
        testata = self._fingerprint(work)
        fingerprint = account_fingerprint(testata)
        assert fingerprint is not None
        assert re.fullmatch(r"[0-9a-f]{64}", fingerprint)
        assert testata.dossier not in fingerprint
        assert testata.support_account not in fingerprint

    def test_the_same_dossier_and_support_account_give_the_same_key(self, work):
        assert account_fingerprint(self._fingerprint(work)) == account_fingerprint(self._fingerprint(work, liquidity="1,00 EUR"))

    def test_another_dossier_gives_another_key(self, work):
        assert account_fingerprint(self._fingerprint(work)) != account_fingerprint(self._fingerprint(work, dossier="1234500099"))

    def test_another_support_account_gives_another_key(self, work):
        assert account_fingerprint(self._fingerprint(work)) != account_fingerprint(self._fingerprint(work, support="9876500099"))

    def test_a_testata_that_names_neither_gives_none(self, work):
        assert account_fingerprint(Header()) is None
        assert account_fingerprint(Header(opening=Decimal("1"), closing=Decimal("2"))) is None
        assert account_fingerprint(self._fingerprint(work, dossier="", support="")) is None


# =============================================================================
# B. ROLES
# =============================================================================


class TestDetectRole:
    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_a_securities_export(self, work, kind):
        assert detect_role(work.sec([coupon_sec("2026-06-01", "187.50")], kind)) == ROLE_SECURITIES

    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_an_account_export(self, work, kind):
        assert detect_role(work.acc([pos_acc("2026-06-01", "-1.00")], kind)) == ROLE_ACCOUNT

    def test_an_export_without_rows_still_has_its_role(self, work):
        assert detect_role(work.sec([])) == ROLE_SECURITIES
        assert detect_role(work.acc([], "xlsx", opening="1.00", closing="1.00", date_from="2025-08-01", date_to="2025-08-31")) == ROLE_ACCOUNT

    def test_an_unrelated_csv_has_no_role(self, work):
        assert detect_role(work.text("other.csv", ["Date;Description;Amount", "2026-06-01;Coffee;-1.20"])) is None

    def test_an_unreadable_file_has_no_role(self, work):
        broken = work.folder / "broken.xlsx"
        broken.write_bytes(b"this is not a zip archive")
        assert detect_role(broken) is None
        assert detect_role(work.folder / "missing.csv") is None

    def test_another_extension_has_no_role(self, work):
        text = work.sec([coupon_sec("2026-06-01", "187.50")]).read_text(encoding="utf-8-sig")
        for extension in ("txt", "pdf", "xls"):
            path = work.folder / f"securities.{extension}"
            path.write_text(text, encoding="utf-8")
            assert detect_role(path) is None

    def test_a_combined_file_is_not_an_original(self, work):
        combined = work.text("combined.csv", ["lf_row_kind;Data operazione;Nome;Causale;Quantità;Data Op.;Descrizione;Importo", "pair;01/06/2026;X;CEDOLA;1;01/06/2026;Y;1,00"])
        assert detect_role(combined) is None


# =============================================================================
# C. DESCRIBE A MEMBER
# =============================================================================


class TestDescribeMember:
    SECURITIES = [coupon_sec("2026-06-01", "10.00", value="2026-06-03"), coupon_sec("2026-06-20", "20.00", value="2026-06-24"), coupon_sec("2026-07-10", "30.00", value="2026-07-14")]

    def test_securities_csv(self, work):
        summary = describe_member(work.sec(self.SECURITIES))
        assert summary.role == ROLE_SECURITIES
        assert summary.rows == 3
        assert summary.coverage == [BRIMCoverage(axis="trade", start=d("2026-06-01"), end=d("2026-07-10")), BRIMCoverage(axis="value", start=d("2026-06-03"), end=d("2026-07-14"))]
        assert summary.account_fingerprint is None

    def test_securities_xlsx_has_a_fingerprint(self, work):
        summary = describe_member(work.sec(self.SECURITIES, "xlsx"))
        assert summary.rows == 3
        assert summary.account_fingerprint is not None
        assert re.fullmatch(r"[0-9a-f]{64}", summary.account_fingerprint)

    def test_the_fingerprint_is_the_one_of_the_testata(self, work):
        path = work.sec(self.SECURITIES, "xlsx")
        assert describe_member(path).account_fingerprint == account_fingerprint(read_securities(path).testata)

    def test_account_csv_has_the_axes_of_its_rows(self, work):
        rows = [pos_acc("2025-09-10", "-1.00"), Acc("2025-11-20", "PAGAMENTO TRAMITE POS", "POS B", "-2.00", "2025-11-24")]
        summary = describe_member(work.acc(rows))
        assert summary.role == ROLE_ACCOUNT
        assert summary.account_fingerprint is None
        assert summary.coverage == [BRIMCoverage(axis="trade", start=d("2025-09-10"), end=d("2025-11-20")), BRIMCoverage(axis="value", start=d("2025-09-10"), end=d("2025-11-24"))]

    def test_account_xlsx_adds_the_declared_period_when_it_differs_from_the_rows(self, work):
        rows = [pos_acc("2025-09-10", "-1.00"), pos_acc("2025-11-20", "-2.00", "b")]
        path = work.acc(rows, "xlsx", opening="1000.00", closing="997.00", date_from="2025-08-01", date_to="2025-12-31")
        summary = describe_member(path)
        assert summary.coverage == [
            BRIMCoverage(axis="trade", start=d("2025-09-10"), end=d("2025-11-20")),
            BRIMCoverage(axis="trade", start=d("2025-08-01"), end=d("2025-12-31")),
            BRIMCoverage(axis="value", start=d("2025-09-10"), end=d("2025-11-20")),
        ]
        assert summary.account_fingerprint is None

    def test_account_xlsx_with_a_declared_period_equal_to_its_rows_has_one_trade_entry(self, work):
        rows = [pos_acc("2025-09-10", "-1.00"), pos_acc("2025-09-20", "-2.00", "b")]
        path = work.acc(rows, "xlsx", opening="1000.00", closing="997.00", date_from="2025-09-10", date_to="2025-09-20")
        assert [c.axis for c in describe_member(path).coverage] == ["trade", "value"]

    def test_a_file_without_value_dates_has_no_value_axis(self, work):
        summary = describe_member(work.sec([coupon_sec("2026-06-01", "10.00", value="")]))
        assert [c.axis for c in summary.coverage] == ["trade"]

    def test_an_export_without_rows_has_no_coverage(self, work):
        summary = describe_member(work.sec([]))
        assert (summary.role, summary.rows, summary.coverage) == (ROLE_SECURITIES, 0, [])

    def test_an_unrelated_file_has_no_role(self, work):
        summary = describe_member(work.text("other.csv", ["A;B", "1;2"]))
        assert (summary.role, summary.rows, summary.coverage) == (None, 0, [])


# =============================================================================
# D. RULE M, THE CRÉDIT AGRICOLE POLICY
# =============================================================================


class TestRuleM:
    def test_the_csv_and_the_xlsx_of_one_export_count_once(self, work):
        rows = [coupon_sec("2026-06-01", "187.50"), buy_sec("2026-06-10", "5000.00"), redeem_sec("2026-06-15", "900.00")]
        analysis = work.analysis(sec=[work.sec(rows, "csv"), work.sec(rows, "xlsx")])
        assert sorted((row.op, row.name, row.causale, row.ctv) for row in analysis.securities) == sorted((d(r.op), r.name, r.causale, Decimal(r.ctv)) for r in rows)
        assert analysis.superseded == []
        assert analysis.mismatch == {ROLE_SECURITIES: [], ROLE_ACCOUNT: []}
        assert "overlap_mismatch" not in codes(analysis)

    def test_the_csv_and_the_xlsx_of_one_account_export_count_once(self, work):
        rows = [pos_acc("2025-09-10", "-10.00"), salary_acc("2025-09-12", "1500.00")]
        analysis = work.analysis(acc=[work.acc(rows, "csv"), work.acc(rows, "xlsx")])
        assert sorted(row.description for row in analysis.account) == sorted(r.desc for r in rows)
        assert analysis.superseded == []
        assert analysis.mismatch[ROLE_ACCOUNT] == []

    def _full_and_cut(self):
        """A full download (10-01..10-03, four rows on the 3rd) and one cut mid-day (only one of those four rows on the 3rd, then 4th and 5th)."""
        day3 = [pos_acc("2025-10-03", "-3.00", tag) for tag in ("g1", "g2", "g3", "g4")]
        full = [pos_acc("2025-10-01", "-1.00", "f1"), pos_acc("2025-10-01", "-1.10", "f2"), pos_acc("2025-10-02", "-2.00", "f3"), *day3]
        cut = [day3[0], pos_acc("2025-10-04", "-4.00", "h1"), pos_acc("2025-10-05", "-5.00", "h2")]
        return full, cut

    @pytest.mark.parametrize("cut_first", [False, True])
    def test_a_download_cut_mid_day_loses_that_day_without_a_mismatch(self, work, cut_first):
        full, cut = self._full_and_cut()
        paths = [work.acc(full), work.acc(cut)]
        analysis = work.analysis(acc=paths[::-1] if cut_first else paths)
        descriptions = sorted(row.description for row in analysis.account)
        assert descriptions == sorted(r.desc for r in [*full, cut[1], cut[2]])
        assert analysis.mismatch[ROLE_ACCOUNT] == []
        assert "overlap_mismatch" not in codes(analysis)
        (lost,) = analysis.superseded
        assert lost.description == "POS CARTA 00000000 g1"
        assert outcome_of(lost) == ("excluded", "superseded")
        assert lost.file_index == (2 if not cut_first else 1)

    def test_a_download_that_ends_on_the_cut_day_loses_it_too(self, work):
        day3 = [pos_acc("2025-10-03", "-3.00", tag) for tag in ("g1", "g2", "g3")]
        cut = [pos_acc("2025-10-01", "-1.00", "f1"), day3[0]]
        full = [*day3, pos_acc("2025-10-04", "-4.00", "h1"), pos_acc("2025-10-06", "-6.00", "h2")]
        analysis = work.analysis(acc=[work.acc(cut), work.acc(full)])
        assert sorted(row.description for row in analysis.account) == sorted(r.desc for r in [cut[0], *full])
        assert analysis.mismatch[ROLE_ACCOUNT] == []
        assert [outcome_of(row) for row in analysis.superseded] == [("excluded", "superseded")]

    def test_two_downloads_that_each_hold_a_row_the_other_lacks_are_a_mismatch(self, work):
        shared = pos_acc("2025-10-02", "-2.00", "x")
        first = [pos_acc("2025-10-01", "-1.00", "a1"), shared, pos_acc("2025-10-02", "-2.20", "only_first")]
        second = [shared, pos_acc("2025-10-02", "-2.30", "only_second"), pos_acc("2025-10-05", "-5.00", "z")]
        analysis = work.analysis(acc=[work.acc(first), work.acc(second)])
        assert analysis.mismatch[ROLE_ACCOUNT] == [d("2025-10-02")]
        assert analysis.mismatch[ROLE_SECURITIES] == []
        notice = notice_of(analysis, "overlap_mismatch")
        assert notice.severity == "warning"
        assert notice.context == {"role": ROLE_ACCOUNT, "days": 1, "first": "2025-10-02", "last": "2025-10-02"}
        # The file with the later end owns the tied day; the other one's rows of that day are not counted twice.
        assert {row.description for row in analysis.superseded} == {"POS CARTA 00000000 x", "POS CARTA 00000000 only_first"}
        assert {outcome_of(row) for row in analysis.superseded} == {("excluded", "superseded")}
        assert "POS CARTA 00000000 only_second" in {row.description for row in analysis.account}

    def test_the_same_for_securities(self, work):
        shared = coupon_sec("2026-06-02", "20.00", name=BOND_A)
        first = [coupon_sec("2026-06-01", "10.00"), shared, coupon_sec("2026-06-02", "21.00", name="ONLY FIRST BOND")]
        second = [shared, coupon_sec("2026-06-02", "22.00", name="ONLY SECOND BOND"), coupon_sec("2026-06-09", "90.00")]
        analysis = work.analysis(sec=[work.sec(first), work.sec(second)])
        assert analysis.mismatch[ROLE_SECURITIES] == [d("2026-06-02")]
        assert notice_of(analysis, "overlap_mismatch").context["role"] == ROLE_SECURITIES

    def test_multiplicity_inside_the_winning_file_is_kept(self, work):
        twice = [pos_acc("2025-10-02", "-9.00", "same"), pos_acc("2025-10-02", "-9.00", "same")]
        winner = [pos_acc("2025-10-01", "-1.00", "a"), *twice, pos_acc("2025-10-03", "-3.00", "c")]
        loser = [twice[0], pos_acc("2025-10-05", "-5.00", "e")]
        analysis = work.analysis(acc=[work.acc(winner), work.acc(loser)])
        assert [row.description for row in analysis.account].count("POS CARTA 00000000 same") == 2
        assert analysis.mismatch[ROLE_ACCOUNT] == []

    def test_the_same_two_rows_in_two_downloads_stay_two_not_four(self, work):
        twice = [pos_acc("2025-10-02", "-9.00", "same"), pos_acc("2025-10-02", "-9.00", "same")]
        analysis = work.analysis(acc=[work.acc(twice), work.acc(twice)])
        assert [row.description for row in analysis.account] == ["POS CARTA 00000000 same"] * 2
        assert analysis.superseded == []

    def test_an_older_securities_download_that_is_a_subset_of_the_bigger_one_adds_nothing(self, work):
        everything = [coupon_sec("2026-06-01", "10.00"), buy_sec("2026-06-20", "500.00"), redeem_sec("2026-07-10", "30.00"), matured_sec("2026-08-15", "40.00")]
        older = everything[:2]
        analysis = work.analysis(sec=[work.sec(older), work.sec(everything)])
        assert sorted(row.causale for row in analysis.securities) == sorted(r.causale for r in everything)
        assert analysis.superseded == []
        assert analysis.mismatch[ROLE_SECURITIES] == []

    def test_a_securities_download_cut_mid_day_loses_that_day(self, work):
        day = [coupon_sec("2026-06-05", f"{n}.00", name=f"BOND {n}") for n in (1, 2, 3, 4)]
        full = [coupon_sec("2026-06-01", "9.00", name="BOND 0"), *day]
        cut = [day[0], coupon_sec("2026-06-09", "8.00", name="BOND 9")]
        analysis = work.analysis(sec=[work.sec(full), work.sec(cut)])
        assert analysis.mismatch[ROLE_SECURITIES] == []
        assert [row.name for row in analysis.superseded] == ["BOND 1"]
        assert outcome_of(analysis.superseded[0]) == ("excluded", "superseded")
        assert sorted(row.name for row in analysis.securities) == sorted(["BOND 0", "BOND 1", "BOND 2", "BOND 3", "BOND 4", "BOND 9"])

    def test_the_two_roles_are_merged_apart(self, work):
        sec_rows = [coupon_sec("2026-06-01", "10.00")]
        acc_rows = [coupon_acc("2026-06-01", "10.00")]
        analysis = work.analysis(sec=[work.sec(sec_rows), work.sec(sec_rows)], acc=[work.acc(acc_rows)])
        assert len(analysis.securities) == 1
        assert len(analysis.account) == 1
        assert len(analysis.pairs) == 1

    def test_the_source_of_a_row_names_its_file_only_when_there_are_several(self, work):
        one = work.analysis(acc=[work.acc([pos_acc("2025-10-01", "-1.00")])])
        assert one.account[0].source == "account:2"
        two = work.analysis(acc=[work.acc([pos_acc("2025-10-01", "-1.00")]), work.acc([pos_acc("2025-10-09", "-1.00")])])
        assert sorted(row.source for row in two.account) == ["account#1:2", "account#2:2"]


# =============================================================================
# E. CLASSES
# =============================================================================


class TestClassesOfSecurities:
    @pytest.mark.parametrize(
        ("causale", "klass"),
        [
            ("CEDOLA", "coupon"),
            ("ACQ.CONT.SU MERC.", "buy"),
            ("SICAV: SOTTOSCR", "buy"),
            ("FONDI: RIMBORSO", "redeem"),
            ("TITOLI SCADUTI", "matured"),
            ("GIRO ALTRO DOSSIER", "transfer_in"),
            ("VERS.TITOLI", "transfer_in"),
            ("QUALCOSA DI NUOVO", "unknown"),
            ("", "unknown"),
        ],
    )
    def test_the_class_of_a_causale(self, causale, klass):
        assert classify_securities(sec_row(causale)) == klass

    def test_analysis_classifies_every_row_read(self, work):
        rows = [
            coupon_sec("2026-06-01", "1.00"),
            buy_sec("2026-06-02", "2.00"),
            fund_buy_sec("2026-06-03", "3.00"),
            redeem_sec("2026-06-04", "4.00"),
            matured_sec("2026-06-05", "5.00"),
            transfer_sec("2026-06-06", "T1", "10"),
            transfer_sec("2026-06-07", "T2", "10", causale="VERS.TITOLI"),
            Sec("2026-06-08", "ODD", "FOO BAR", "1", "6.00"),
        ]
        analysis = work.analysis(sec=[work.sec(rows)])
        assert {row.causale: row.klass for row in analysis.securities} == {
            "CEDOLA": "coupon",
            "ACQ.CONT.SU MERC.": "buy",
            "SICAV: SOTTOSCR": "buy",
            "FONDI: RIMBORSO": "redeem",
            "TITOLI SCADUTI": "matured",
            "GIRO ALTRO DOSSIER": "transfer_in",
            "VERS.TITOLI": "transfer_in",
            "FOO BAR": "unknown",
        }


COUPON_DESC = coupon_acc("2026-06-01", "1.00").desc
BUY_DESC = buy_acc("2026-06-01", "1.00").desc
SELL_DESC = f"NOTA INF. VEND. TIT:{BOND_B_ACC} DOSS:00000/00000000"
FUND_BUY_DESC = fund_buy_acc("2026-06-01", "1.00").desc
REDEEM_DESC = redeem_acc("2026-06-01", "1.00").desc
SALARY_TRANSFER_DESC = "ORD:IMPRESA DEMO SRL DT.ORD:000000 DESCR.OPERAZIONE SCT::STIPENDIO DI MAGGIO"
MATURITY_DESC = matured_acc("2026-06-01", "1.00").desc
DIVIDEND_ISIN = "IT0000000003"
DIVIDEND_DESC = f"DIVIDENDO AZIONE SAMPLE CORP {DIVIDEND_ISIN} DOS:00000/00000000 N.MOVIM: 1"


class TestClassesOfAccount:
    @pytest.mark.parametrize(
        ("causale", "description", "amount", "klass"),
        [
            (INCOME_CAUSALE, COUPON_DESC, "187.50", "coupon"),
            (INCOME_CAUSALE, "DIVIDENDO AZIONE SAMPLE", "12.00", "coupon"),
            (INCOME_CAUSALE, DIVIDEND_DESC, "95.40", "dividend"),  # the word DIVIDEND and an ISIN: a dividend, not a coupon
            (INCOME_CAUSALE, "DIVIDENDO CONGUAGLIO SENZA TITOLO IDENTIFICATO", "12.00", "coupon"),  # the keyword but no ISIN
            (INCOME_CAUSALE, DIVIDEND_DESC, "-95.40", "standalone"),  # a clawback is never a dividend
            (INCOME_CAUSALE, "STORNO CEDOLA ERRATA", "-50.00", "standalone"),
            (TRADE_CAUSALE, BUY_DESC, "-5000.00", "trade_buy"),
            (TRADE_CAUSALE, FUND_BUY_DESC, "-100.00", "trade_buy"),
            (TRADE_CAUSALE, SELL_DESC, "5000.00", "trade_sell"),
            (TRADE_CAUSALE, "OPERAZIONE SENZA PAROLA CHIAVE", "-5000.00", "trade_unknown"),
            (TRADE_CAUSALE, BUY_DESC, "5000.00", "trade_unknown"),  # the word says buy, the sign says money in
            (TRADE_CAUSALE, SELL_DESC, "-5000.00", "trade_unknown"),  # the word says sell, the sign says money out
            (SCT_CAUSALE, REDEEM_DESC, "900.00", "redemption"),
            (SCT_CAUSALE, SALARY_TRANSFER_DESC, "900.00", "standalone"),
            (SCT_CAUSALE, REDEEM_DESC, "-900.00", "standalone"),
            (MATURITY_CAUSALE, MATURITY_DESC, "30000.00", "maturity"),
            (MATURITY_CAUSALE, MATURITY_DESC, "-30000.00", "standalone"),
            ("PAGAMENTO TRAMITE POS", "POS CARTA 00000000", "-42.10", "standalone"),
            ("ACCREDITO EMOLUMENTI", "STIPENDIO", "2000.00", "standalone"),
            ("COMMISSIONI/SPESE", "SPESE DI GESTIONE", "-10.00", "standalone"),
            ("INTERESSI/COMPETENZE", "CANONE MENSILE", "-4.00", "standalone"),
            ("INTERESSI/COMPETENZE", "INTERESSI ATTIVI", "0.80", "standalone"),
            ("QUALCOSA DI NUOVO", "NON LO CONOSCO", "-1.00", "standalone"),
        ],
    )
    def test_the_class_of_a_row(self, causale, description, amount, klass):
        assert classify_account(acc_row("2026-06-01", amount, causale=causale, description=description))[0] == klass

    def test_an_unreadable_amount_is_invalid(self):
        assert classify_account(acc_row("2026-06-01", "?", causale=INCOME_CAUSALE, description=COUPON_DESC)) == ("invalid", "")

    @pytest.mark.parametrize(
        ("causale", "description", "amount", "tier"),
        [
            (INCOME_CAUSALE, COUPON_DESC, "187.50", classify_module.TIER_TYPED),
            ("COMMISSIONI/SPESE", "SPESE", "-10.00", classify_module.TIER_TYPED),
            (TRADE_CAUSALE, BUY_DESC, "-5000.00", classify_module.TIER_UNRESOLVED),
            (SCT_CAUSALE, REDEEM_DESC, "900.00", classify_module.TIER_UNRESOLVED),
            (SCT_CAUSALE, SALARY_TRANSFER_DESC, "900.00", classify_module.TIER_DECLARED_CASH),
            ("PAGAMENTO TRAMITE POS", "POS", "-1.00", classify_module.TIER_DECLARED_CASH),
            ("QUALCOSA DI NUOVO", "NON LO CONOSCO", "-1.00", classify_module.TIER_UNKNOWN),
        ],
    )
    def test_the_tier_of_a_row(self, causale, description, amount, tier):
        assert classify_account(acc_row("2026-06-01", amount, causale=causale, description=description))[1] == tier

    def test_an_unknown_causale_has_the_unknown_tier_through_the_analysis(self, work):
        rows = [Acc("2026-06-01", "QUALCOSA DI NUOVO", "NON LO CONOSCO", "-1.00"), pos_acc("2026-06-02", "-1.00")]
        analysis = work.analysis(acc=[work.acc(rows)])
        assert pick(analysis.account, causale="QUALCOSA DI NUOVO").tier == classify_module.TIER_UNKNOWN
        assert pick(analysis.account, causale="PAGAMENTO TRAMITE POS").tier == classify_module.TIER_DECLARED_CASH

    def test_superseded_rows_are_classified_too(self, work):
        full = [pos_acc("2025-10-01", "-1.00", "a"), pos_acc("2025-10-01", "-2.00", "b")]
        cut = [full[0], pos_acc("2025-10-09", "-9.00", "z")]
        analysis = work.analysis(acc=[work.acc(full), work.acc(cut)])
        (lost,) = analysis.superseded
        assert lost.klass == "standalone"
        assert lost.tier == classify_module.TIER_DECLARED_CASH


# =============================================================================
# F. PAIRING
# =============================================================================


class TestPairing:
    DAY = "2026-04-10"

    @pytest.mark.parametrize("kind", sorted(FACTORIES))
    def test_each_kind_of_fact_pairs_with_its_other_half(self, work, kind):
        make_sec, make_acc = FACTORIES[kind]
        result = pair(work, [make_sec(self.DAY, "250.00")], [make_acc(self.DAY, "250.00")])
        assert result.indexes() == {(0, 0)}
        assert result.ambiguous == []

    def test_a_fund_subscription_pairs_with_its_account_row(self, work):
        result = pair(work, [fund_buy_sec(self.DAY, "46870.00")], [fund_buy_acc(self.DAY, "46870.00")])
        assert result.indexes() == {(0, 0)}

    @pytest.mark.parametrize(("sec_kind", "acc_kind"), [(a, b) for a in sorted(FACTORIES) for b in sorted(FACTORIES) if a != b])
    def test_a_different_kind_of_fact_never_pairs_even_with_the_same_amount_and_value_date(self, work, sec_kind, acc_kind):
        result = pair(work, [FACTORIES[sec_kind][0](self.DAY, "250.00")], [FACTORIES[acc_kind][1](self.DAY, "250.00")])
        assert result.pairs == []
        assert result.ambiguous == []

    def test_an_account_dividend_never_pairs_with_a_securities_coupon(self, work):
        sec = Sec(self.DAY, BOND_A, "CEDOLA", "40000", "95.40")
        acc = Acc(self.DAY, INCOME_CAUSALE, DIVIDEND_DESC, "95.40")
        result = pair(work, [sec], [acc])
        assert result.account[0].klass == "dividend"
        assert result.pairs == []
        assert result.ambiguous == []

    def test_an_account_dividend_and_a_securities_coupon_are_left_as_they_are(self, work):
        account = work.acc([Acc("2025-08-10", INCOME_CAUSALE, DIVIDEND_DESC, "95.40"), pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-2.00", "b")])
        analysis = work.analysis(sec=[work.sec([Sec("2025-08-10", BOND_A, "CEDOLA", "40000", "95.40")])], acc=[account])
        assert analysis.pairs == []
        assert outcome_of(analysis.securities[0]) == ("excluded", "no_counterpart")
        assert outcome_of(pick(analysis.account, klass="dividend")) == ("standalone", "")

    def test_an_unpaired_account_dividend_is_standalone(self, work):
        analysis = work.analysis(acc=[work.acc([Acc("2025-08-10", INCOME_CAUSALE, DIVIDEND_DESC, "95.40")])])
        assert outcome_of(analysis.account[0]) == ("standalone", "")

    def test_a_cash_row_is_not_the_half_of_anything(self, work):
        result = pair(work, [coupon_sec(self.DAY, "250.00")], [pos_acc(self.DAY, "250.00")])
        assert result.pairs == []

    @pytest.mark.parametrize(
        ("sec_op", "acc_op", "value"),
        [
            ("2026-03-17", "2026-03-25", "2026-03-25"),  # an order on the 17th, debited on the 25th
            ("2026-03-27", "2026-03-25", "2026-03-29"),  # the account row two days BEFORE the securities row
            ("2026-03-25", "2026-03-25", "2026-03-25"),
            ("2026-03-01", "2026-03-31", "2026-04-02"),
        ],
    )
    def test_the_operation_dates_may_differ_in_either_direction(self, work, sec_op, acc_op, value):
        result = pair(work, [buy_sec(sec_op, "5000.00", value=value)], [buy_acc(acc_op, "5000.00", value=value)])
        assert result.indexes() == {(0, 0)}

    @pytest.mark.parametrize("acc_value", ["2026-03-24", "2026-03-26", "2026-04-25"])
    def test_a_value_date_that_differs_does_not_pair(self, work, acc_value):
        result = pair(work, [buy_sec("2026-03-25", "5000.00")], [buy_acc("2026-03-25", "5000.00", value=acc_value)])
        assert result.pairs == []
        assert result.ambiguous == []

    def test_a_missing_value_date_pairs_nothing(self, work):
        assert pair(work, [coupon_sec(self.DAY, "250.00", value="")], [coupon_acc(self.DAY, "250.00")]).pairs == []
        assert pair(work, [coupon_sec(self.DAY, "250.00")], [coupon_acc(self.DAY, "250.00", value="")]).pairs == []
        assert pair(work, [coupon_sec(self.DAY, "250.00", value="")], [coupon_acc(self.DAY, "250.00", value="")]).pairs == []

    @pytest.mark.parametrize("acc_amount", ["250.01", "249.99", "25.00", "2500.00"])
    def test_an_amount_that_differs_by_a_cent_does_not_pair(self, work, acc_amount):
        assert pair(work, [coupon_sec(self.DAY, "250.00")], [coupon_acc(self.DAY, acc_amount)]).pairs == []

    def test_a_different_currency_does_not_pair(self, work):
        assert pair(work, [coupon_sec(self.DAY, "250.00", currency="USD")], [coupon_acc(self.DAY, "250.00")]).pairs == []
        assert pair(work, [coupon_sec(self.DAY, "250.00", currency="USD")], [coupon_acc(self.DAY, "250.00", currency="USD")]).indexes() == {(0, 0)}

    def test_the_amount_is_compared_in_absolute_value(self, work):
        # The securities export may write a purchase negative or positive; the account always writes it negative.
        assert pair(work, [Sec(self.DAY, BOND_B, "ACQ.CONT.SU MERC.", "5000", "-5000.00")], [buy_acc(self.DAY, "5000.00")]).indexes() == {(0, 0)}

    def test_a_row_without_an_amount_pairs_nothing(self, work):
        assert pair(work, [Sec(self.DAY, BOND_B, "ACQ.CONT.SU MERC.", "5000", "")], [buy_acc(self.DAY, "5000.00")]).pairs == []
        assert pair(work, [buy_sec(self.DAY, "5000.00")], [Acc(self.DAY, TRADE_CAUSALE, BUY_DESC, "n/d")]).pairs == []

    def test_a_row_pairs_at_most_once(self, work):
        twins = [coupon_sec(self.DAY, "100.00"), coupon_sec(self.DAY, "100.00")]
        result = pair(work, twins, [coupon_acc(self.DAY, "100.00")])
        assert len(result.pairs) == 1
        assert result.ambiguous == []
        assert len({id(sec) for sec, _ in result.pairs}) == 1
        # The reverse: two identical account rows and one securities row.
        result = pair(work, [coupon_sec(self.DAY, "100.00")], [coupon_acc(self.DAY, "100.00"), coupon_acc(self.DAY, "100.00")])
        assert len(result.pairs) == 1
        assert result.ambiguous == []

    def test_interchangeable_twins_pair_without_ambiguity(self, work):
        result = pair(work, [coupon_sec(self.DAY, "100.00"), coupon_sec(self.DAY, "100.00")], [coupon_acc(self.DAY, "100.00"), coupon_acc(self.DAY, "100.00")])
        assert result.indexes() == {(0, 0), (1, 1)} or result.indexes() == {(0, 1), (1, 0)}
        assert len(result.pairs) == 2
        assert result.ambiguous == []

    def test_candidates_with_a_different_isin_and_no_compatible_name_are_all_left_out(self, work):
        accs = [coupon_acc(self.DAY, "100.00", name="ZZZ ALPHA 2030", isin=ISIN_A), coupon_acc(self.DAY, "100.00", name="ZZZ BETA 2031", isin=ISIN_B)]
        result = pair(work, [coupon_sec(self.DAY, "100.00")], accs)
        assert result.pairs == []
        assert len(result.ambiguous) == 3

    def test_two_candidates_with_the_same_name_but_a_different_isin_are_ambiguous(self, work):
        accs = [coupon_acc(self.DAY, "100.00", isin=ISIN_A), coupon_acc(self.DAY, "100.00", isin=ISIN_B)]
        result = pair(work, [coupon_sec(self.DAY, "100.00")], accs)
        assert result.pairs == []
        assert len(result.ambiguous) == 3

    def test_two_candidates_with_a_different_withholding_are_ambiguous(self, work):
        accs = [coupon_acc(self.DAY, "100.00", ritenuta="31,25"), coupon_acc(self.DAY, "100.00", ritenuta="10,00")]
        result = pair(work, [coupon_sec(self.DAY, "100.00")], accs)
        assert result.pairs == []
        assert len(result.ambiguous) == 3

    def test_candidates_with_a_different_name_and_no_compatible_one_are_ambiguous(self, work):
        accs = [buy_acc(self.DAY, "100.00", name="ALPHA BOND 2030"), buy_acc(self.DAY, "100.00", name="BETA BOND 2031")]
        result = pair(work, [buy_sec(self.DAY, "100.00", name="GAMMA BOND 2040 1%")], accs)
        assert result.pairs == []
        assert len(result.ambiguous) == 3

    def test_a_compatible_name_breaks_the_tie_and_the_other_row_stays_unpaired(self, work):
        accs = [buy_acc(self.DAY, "100.00", name="ALPHA BOND 2030"), buy_acc(self.DAY, "100.00", name="BETA BOND 2031")]
        for ordered in (accs, accs[::-1]):
            result = pair(work, [buy_sec(self.DAY, "100.00", name="ALPHA BOND 2030 1%")], ordered)
            (matched,) = result.pairs
            assert "ALPHA BOND 2030" in matched[1].description
            assert result.ambiguous == []

    def test_the_name_may_be_the_longer_one_or_the_shorter_one(self, work):
        accs = [buy_acc(self.DAY, "100.00", name="ALPHA BOND 2030 1% CUM"), buy_acc(self.DAY, "100.00", name="BETA BOND 2031")]
        result = pair(work, [buy_sec(self.DAY, "100.00", name="ALPHA BOND 2030")], accs)
        (matched,) = result.pairs
        assert "ALPHA" in matched[1].description

    def test_two_securities_rows_and_a_name_that_fits_one(self, work):
        secs = [coupon_sec(self.DAY, "100.00", name="ALPHA BOND 2030 1%"), coupon_sec(self.DAY, "100.00", name="BETA BOND 2031 2%")]
        result = pair(work, secs, [coupon_acc(self.DAY, "100.00", name="ALPHA BOND 2030", isin=ISIN_A)])
        assert result.indexes() == {(0, 0)}
        assert result.ambiguous == []

    def test_two_securities_rows_and_a_name_that_fits_none_are_ambiguous(self, work):
        secs = [coupon_sec(self.DAY, "100.00", name="ALPHA BOND 2030 1%"), coupon_sec(self.DAY, "100.00", name="BETA BOND 2031 2%")]
        result = pair(work, secs, [coupon_acc(self.DAY, "100.00", name="GAMMA BOND 2040", isin=ISIN_A)])
        assert result.pairs == []
        assert len(result.ambiguous) == 3

    def test_an_ambiguous_key_does_not_block_the_others(self, work):
        accs = [coupon_acc(self.DAY, "100.00", isin=ISIN_A), coupon_acc(self.DAY, "100.00", isin=ISIN_B), buy_acc(self.DAY, "7000.00")]
        result = pair(work, [coupon_sec(self.DAY, "100.00"), buy_sec(self.DAY, "7000.00")], accs)
        assert result.indexes() == {(1, 2)}
        assert len(result.ambiguous) == 3

    def test_up_to_eight_candidates_are_tried(self, work):
        result = pair(work, [coupon_sec(self.DAY, "100.00")], [coupon_acc(self.DAY, "100.00") for _ in range(8)])
        assert len(result.pairs) == 1
        assert result.ambiguous == []

    def test_over_eight_candidates_are_ambiguous(self, work):
        result = pair(work, [coupon_sec(self.DAY, "100.00")], [coupon_acc(self.DAY, "100.00") for _ in range(9)])
        assert result.pairs == []
        assert len(result.ambiguous) == 10
        result = pair(work, [coupon_sec(self.DAY, "100.00") for _ in range(9)], [coupon_acc(self.DAY, "100.00")])
        assert result.pairs == []
        assert len(result.ambiguous) == 10


class TestDatesAreNeverReplaced:
    """K: the value date only pairs the rows; the transaction keeps the operation date (decision of 28/10)."""

    def test_the_rows_keep_their_operation_date(self, work):
        sec = buy_sec("2026-03-17", "5000.00", value="2026-03-25")
        acc = buy_acc("2026-03-24", "5000.00", value="2026-03-25")
        analysis = work.analysis(sec=[work.sec([sec])], acc=[work.acc([acc])])
        ((paired_sec, paired_acc),) = analysis.pairs
        assert paired_sec.op == d("2026-03-17")
        assert paired_acc.op == d("2026-03-24")
        assert paired_sec.value == paired_acc.value == d("2026-03-25")
        assert paired_sec.op != paired_sec.value
        assert paired_acc.op != paired_acc.value
        assert paired_sec.cells["Data operazione"] == "17/03/2026"
        assert paired_acc.cells["Data Op."] == "24/03/2026"
        assert paired_sec.day == d("2026-03-17")

    def test_rule_m_and_the_coverage_run_on_the_operation_date(self, work):
        sec = work.sec([buy_sec("2026-03-17", "5000.00", value="2026-03-25")])
        summary = describe_member(sec)
        assert summary.coverage[0] == BRIMCoverage(axis="trade", start=d("2026-03-17"), end=d("2026-03-17"))
        assert summary.coverage[1] == BRIMCoverage(axis="value", start=d("2026-03-25"), end=d("2026-03-25"))
        assert work.analysis(sec=[sec]).segments() == [DateRangeModel(start=d("2026-03-17"), end=d("2026-03-17"))]


class TestOutcomes:
    """F: one outcome per row, and the reason when it is left out."""

    def test_a_pair_is_a_pair_on_both_sides(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc([coupon_acc("2025-08-10", "100.00")])])
        assert outcome_of(analysis.securities[0]) == ("pair", "")
        assert outcome_of(analysis.account[0]) == ("pair", "")

    def test_a_transfer_in_is_standalone_always(self, work):
        for acc in ([], [work.acc([pos_acc("2025-08-01", "-1.00")])]):
            analysis = work.analysis(sec=[work.sec([transfer_sec("2025-08-10", "T1", "100"), transfer_sec("2030-01-01", "T2", "100", causale="VERS.TITOLI")])], acc=acc)
            assert {outcome_of(row) for row in analysis.securities} == {("standalone", "")}

    def test_an_unknown_causale_is_excluded_as_unknown_type(self, work):
        analysis = work.analysis(sec=[work.sec([Sec("2025-08-10", "ODD", "FOO BAR", "1", "6.00")])], acc=[work.acc([pos_acc("2025-08-01", "-1.00")])])
        assert outcome_of(analysis.securities[0]) == ("excluded", "unknown_type")

    def test_without_an_account_export_an_unpaired_row_with_a_controvalore_has_no_account(self, work):
        """IP-1 (15/12/2026, «B, neutral cash before the account»): until then every such row was ``outside_cash_coverage``; now it is
        imported on its own (``standalone``, ``no_account``). The rows without a ``Controvalore`` are in ``TestRowsWithoutAnAccountExport``."""
        rows = [coupon_sec("2025-08-10", "1.00", name="C"), buy_sec("2025-08-10", "2.00", name="B"), redeem_sec("2025-08-10", "3.00", name="R"), matured_sec("2025-08-10", "4.00", name="M")]
        analysis = work.analysis(sec=[work.sec(rows)])
        assert {outcome_of(row) for row in analysis.securities} == {("standalone", "no_account")}

    def test_the_reason_follows_the_days_the_account_covers(self, work):
        # The account covers 2025-08-01 .. 2025-08-31 (its first and last row) and 2025-10-01 .. 2025-10-31.
        account = [work.acc([pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-2.00", "b")]), work.acc([pos_acc("2025-10-01", "-1.00", "c"), pos_acc("2025-10-31", "-2.00", "d")])]
        rows = {
            "BEFORE": coupon_sec("2025-07-10", "10.00", name="BEFORE"),
            "INSIDE": coupon_sec("2025-08-15", "11.00", name="INSIDE"),
            "IN THE HOLE": coupon_sec("2025-09-15", "12.00", name="IN THE HOLE"),
            "SECOND": coupon_sec("2025-10-15", "13.00", name="SECOND"),
            "AFTER": coupon_sec("2025-11-05", "14.00", name="AFTER"),
            "LAST DAY": coupon_sec("2025-10-31", "15.00", name="LAST DAY"),
        }
        analysis = work.analysis(sec=[work.sec(list(rows.values()))], acc=account)
        # IP-1: BEFORE and IN THE HOLE are uncovered on both days, in no hole (the account files state no balance, so there is no hole at all
        # between them): no account export covers them, they are imported on their own. The other four keep their reason.
        expected = {
            "BEFORE": ("standalone", "no_account"),
            "INSIDE": ("excluded", "no_counterpart"),
            "IN THE HOLE": ("standalone", "no_account"),
            "SECOND": ("excluded", "no_counterpart"),
            "AFTER": ("excluded", "not_yet_settled"),
            "LAST DAY": ("excluded", "no_counterpart"),
        }
        assert {name: outcome_of(pick(analysis.securities, name=name)) for name in rows} == expected

    def test_the_reason_reads_the_value_date_not_the_operation_date(self, work):
        account = work.acc([pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-2.00", "b")])
        sec = coupon_sec("2025-08-29", "10.00", value="2025-09-02")
        analysis = work.analysis(sec=[work.sec([sec])], acc=[account])
        assert outcome_of(analysis.securities[0]) == ("excluded", "not_yet_settled")

    def test_an_ambiguous_securities_row_says_so(self, work):
        accs = [coupon_acc("2025-08-10", "100.00", isin=ISIN_A), coupon_acc("2025-08-10", "100.00", isin=ISIN_B), pos_acc("2025-08-01", "-1.00")]
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc(accs)])
        assert outcome_of(analysis.securities[0]) == ("excluded", "ambiguous")
        # An account row is cash the bank really moved: ambiguous, it is still imported (standalone).
        assert [outcome_of(row) for row in analysis.account if row.klass == "coupon"] == [("standalone", "ambiguous")] * 2
        assert analysis.pairs == []

    def test_the_account_rows_that_are_real_cash_stay_standalone_unpaired(self, work):
        rows = [
            coupon_acc("2025-08-10", "11.00"),
            redeem_acc("2025-08-11", "12.00"),
            matured_acc("2025-08-12", "13.00"),
            pos_acc("2025-08-13", "-14.00"),
            Acc("2025-08-14", "QUALCOSA DI NUOVO", "NON LO CONOSCO", "-15.00"),
        ]
        analysis = work.analysis(acc=[work.acc(rows)])
        assert [outcome_of(row) for row in analysis.account] == [("standalone", "")] * 5

    def test_an_unpaired_trade_on_the_account_is_still_cash_the_bank_moved(self, work):
        rows = [
            buy_acc("2025-08-10", "11.00"),
            Acc("2025-08-11", TRADE_CAUSALE, SELL_DESC, "12.00"),
            Acc("2025-08-12", TRADE_CAUSALE, "OPERAZIONE SENZA PAROLA CHIAVE", "-13.00"),
        ]
        analysis = work.analysis(acc=[work.acc(rows)])
        assert [row.klass for row in analysis.account] == ["trade_buy", "trade_sell", "trade_unknown"]
        assert [outcome_of(row) for row in analysis.account] == [("standalone", "no_counterpart")] * 3

    def test_the_counts_follow_the_outcomes(self, work):
        sec = [coupon_sec("2025-08-10", "100.00"), coupon_sec("2025-08-20", "50.00", name="LONELY BOND")]
        acc = [coupon_acc("2025-08-10", "100.00"), pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-1.00", "b")]
        counts = work.analysis(sec=[work.sec(sec)], acc=[work.acc(acc)]).counts()
        assert counts[("pair", "")] == 2
        assert counts[("standalone", "")] == 2
        assert counts[("excluded", "no_counterpart")] == 1


# =============================================================================
# G. BALANCES
# =============================================================================


def statement(day: str, amount: str, kind: str = "start") -> Statement:
    return Statement(as_of=d(day), amount=Decimal(amount), kind=kind, file_index=1, currency="EUR")


class TestExplainedByRows:
    START, END = statement("2025-06-30", "1000.00"), statement("2025-07-31", "1300.00", "end")

    def _explain(self, *rows: AccountRow):
        return explained_by_rows(self.START, self.END, list(rows))

    @pytest.mark.parametrize(
        ("rows_sum", "kind", "residual"),
        [
            ("300.00", "closed", "0.00"),
            ("299.99", "closed", "0.01"),
            ("300.01", "closed", "-0.01"),
            ("299.98", "broken", "0.02"),
            ("300.02", "broken", "-0.02"),
            ("100.00", "broken", "200.00"),
            ("-300.00", "broken", "600.00"),
        ],
    )
    def test_the_residual_and_its_kind(self, rows_sum, kind, residual):
        interval = self._explain(acc_row("2025-07-15", rows_sum))
        assert interval.kind == kind
        assert interval.residual == Decimal(residual)
        assert interval.rows == 1

    def test_several_rows_are_summed(self):
        interval = self._explain(acc_row("2025-07-10", "500.00"), acc_row("2025-07-20", "-250.00"), acc_row("2025-07-25", "50.00"))
        assert (interval.kind, interval.residual, interval.rows) == ("closed", Decimal("0.00"), 3)

    def test_no_row_at_all_is_a_hole(self):
        interval = self._explain()
        assert (interval.kind, interval.residual, interval.rows) == ("hole", Decimal("300.00"), 0)

    def test_no_row_and_nothing_to_explain_is_closed(self):
        interval = explained_by_rows(self.START, statement("2025-07-31", "1000.00", "end"), [])
        assert (interval.kind, interval.residual) == ("closed", Decimal("0.00"))

    def test_the_start_day_is_excluded(self):
        # A row dated on the start day is already in the opening balance.
        interval = self._explain(acc_row("2025-06-30", "300.00"))
        assert (interval.kind, interval.rows) == ("hole", 0)
        interval = self._explain(acc_row("2025-06-30", "999.00"), acc_row("2025-07-10", "300.00"))
        assert (interval.kind, interval.rows) == ("closed", 1)

    def test_the_end_day_is_included(self):
        interval = self._explain(acc_row("2025-07-31", "300.00"))
        assert (interval.kind, interval.rows) == ("closed", 1)

    def test_a_row_after_the_end_is_not_in_the_stretch(self):
        interval = self._explain(acc_row("2025-08-01", "300.00"))
        assert (interval.kind, interval.rows) == ("hole", 0)

    def test_a_row_before_the_start_is_not_in_the_stretch(self):
        interval = self._explain(acc_row("2025-06-29", "300.00"))
        assert (interval.kind, interval.rows) == ("hole", 0)

    def test_an_unreadable_row_inside_is_broken(self):
        interval = self._explain(acc_row("2025-07-10", "300.00"), acc_row("2025-07-12", "?"))
        assert interval.kind == "broken"

    def test_an_unreadable_row_inside_is_broken_even_when_the_rest_would_close(self):
        assert self._explain(acc_row("2025-07-12", "?")).kind == "broken"

    def test_an_unreadable_row_outside_is_ignored(self):
        assert self._explain(acc_row("2025-08-12", "?")).kind == "hole"

    def test_the_days_of_the_stretch(self):
        interval = self._explain()
        assert interval.days == DateRangeModel(start=d("2025-07-01"), end=d("2025-07-31"))

    def test_two_statements_of_one_day_that_disagree_are_not_a_hole(self):
        # An empty stretch of zero days cannot hide money: the disagreement is broken, never a correction.
        interval = explained_by_rows(statement("2025-07-31", "1000.00"), statement("2025-07-31", "1005.00", "end"), [])
        assert interval.kind == "broken"
        assert interval.residual == Decimal("5.00")


# The shared story of the scenarios (all numbers invented, deliberately tiny):
#   balance on 2025-06-30: 5000.00; July (unseen by file A and B): +1500.00 on the 10th, -200.00 on the 20th -> 6300.00 on 07-31;
#   August to December (file B): +1500, -400, -150, +1500, -20 -> 8730.00 on 12-31.
JULY_ROWS = [salary_acc("2025-07-10", "1500.00", "luglio"), pos_acc("2025-07-20", "-200.00", "luglio")]
B_ROWS = [
    salary_acc("2025-08-05", "1500.00", "agosto"),
    pos_acc("2025-09-12", "-400.00", "settembre"),
    pos_acc("2025-10-15", "-150.00", "ottobre"),
    salary_acc("2025-11-03", "1500.00", "novembre"),
    Acc("2025-12-10", "COMMISSIONI/SPESE", "SPESE DI GESTIONE DICEMBRE", "-20.00"),
]
A_ROWS = B_ROWS[2:]  # the bank cut the old rows: only October to December are left


def file_b(work: Work) -> Path:
    return work.acc(B_ROWS, "xlsx", opening="6300.00", closing="8730.00", date_from="2025-08-01", date_to="2025-12-31")


def file_a(work: Work) -> Path:
    return work.acc(A_ROWS, "xlsx", opening="5000.00", closing="8730.00", date_from="2025-07-01", date_to="2025-12-31")


class TestBalanceScenarios:
    def test_1_one_file_whose_chain_closes(self, work):
        rows = [salary_acc("2025-08-05", "2000.00"), pos_acc("2025-09-10", "-300.00"), Acc("2025-11-20", "COMMISSIONI/SPESE", "SPESE", "-25.50")]
        path = work.acc(rows, "xlsx", opening="1000.00", closing="2674.50", date_from="2025-08-01", date_to="2025-12-31")
        assert read_account(path).chain_closes is True
        analysis = work.analysis(acc=[path])
        assert [(s.kind, s.as_of, s.amount) for s in analysis.statements] == [("start", d("2025-07-31"), Decimal("1000.00")), ("end", d("2025-12-31"), Decimal("2674.50"))]
        assert [i.kind for i in analysis.intervals] == ["closed"]
        (checkpoint,) = analysis.checkpoints
        assert checkpoint.kind == "opening"
        assert (checkpoint.cash.as_of, checkpoint.cash.stated, checkpoint.cash.amount, checkpoint.cash.in_flight) == (d("2025-07-31"), Decimal("1000.00"), Decimal("1000.00"), Decimal("0"))
        assert checkpoint.cash.currency == "EUR"
        assert checkpoint.cash.source == "account#1:start"
        (verification,) = analysis.verifications
        assert (verification.kind, verification.as_of, verification.stated) == ("verification", d("2025-12-31"), Decimal("2674.50"))
        assert analysis.holes == []
        assert analysis.gaps() == []
        assert analysis.set_notices() == []

    def test_2_the_real_world_shape_has_one_hole(self, work):
        for a_first in (True, False):
            paths = [file_a(work), file_b(work)]
            analysis = work.analysis(acc=paths if a_first else paths[::-1])
            a_index = 1 if a_first else 2
            assert read_account(paths[0]).chain_closes is False  # A: rows are missing against its balances
            assert read_account(paths[1]).chain_closes is True
            opening = analysis.opening_statement
            assert (opening.as_of, opening.amount, opening.kind, opening.file_index) == (d("2025-06-30"), Decimal("5000.00"), "start", a_index)
            (hole,) = analysis.holes
            assert hole.kind == "hole"
            assert hole.days == DateRangeModel(start=d("2025-07-01"), end=d("2025-07-31"))
            assert hole.residual == Decimal("1300.00")
            assert [c.kind for c in analysis.checkpoints] == ["opening", "gap"]
            opening_cp, gap_cp = analysis.checkpoints
            assert (opening_cp.cash.as_of, opening_cp.cash.stated) == (d("2025-06-30"), Decimal("5000.00"))
            assert (gap_cp.cash.as_of, gap_cp.cash.stated, gap_cp.cash.kind) == (d("2025-07-31"), Decimal("6300.00"), "gap")
            assert analysis.gaps() == [DateRangeModel(start=d("2025-07-01"), end=d("2025-07-31"))]
            notice = notice_of(analysis, "account_gap")
            assert notice.severity == "warning"
            assert notice.context == {"start": "2025-07-01", "end": "2025-07-31", "amount": "1300.00", "currency": "EUR", "corrected": True}  # 66 IMP-AMT: the amount travels with its currency
            assert "balance_chain_broken" not in codes(analysis)
            # B's rows are in the set once, A's identical rows are not counted twice.
            assert sorted(row.description for row in analysis.account) == sorted(r.desc for r in B_ROWS)
            assert analysis.superseded == []
            # Both files state the same closing balance on the last day: one verification, no conflict.
            assert [(v.kind, v.as_of) for v in analysis.verifications] == [("verification", d("2025-12-31"))]
            assert analysis.conflicting_days == []

    def test_2_the_days_the_account_covers(self, work):
        analysis = work.analysis(acc=[file_a(work), file_b(work)])
        assert analysis.cash_spans == [(d("2025-08-01"), d("2025-12-31"))]  # B declares its whole period; A adds nothing outside it

    def test_3_the_rows_of_the_missing_month_make_the_hole_disappear(self, work):
        july = work.acc(JULY_ROWS)
        analysis = work.analysis(acc=[file_a(work), file_b(work), july])
        assert [i.kind for i in analysis.intervals] == ["closed", "closed"]
        assert analysis.opening_statement.as_of == d("2025-06-30")
        assert analysis.holes == []
        assert analysis.gaps() == []
        assert [c.kind for c in analysis.checkpoints] == ["opening"]
        assert "account_gap" not in codes(analysis)
        assert "balance_chain_broken" not in codes(analysis)
        assert analysis.zone(d("2025-07-15")) == ZONE_WINDOW

    def test_3_the_missing_month_in_an_xlsx_without_balances_does_the_same(self, work):
        analysis = work.analysis(acc=[file_a(work), file_b(work), work.acc(JULY_ROWS, "xlsx")])
        assert analysis.holes == []
        assert "account_gap" not in codes(analysis)

    def test_4_a_file_that_does_not_add_up_is_only_a_verification(self, work):
        analysis = work.analysis(acc=[file_a(work)])
        (interval,) = analysis.intervals
        assert interval.kind == "broken"
        assert interval.residual == Decimal("2400.00")
        assert analysis.opening_statement is None
        assert analysis.checkpoints == []
        assert analysis.holes == []
        assert analysis.gaps() == []
        assert [(v.kind, v.as_of) for v in analysis.verifications] == [("verification", d("2025-06-30")), ("verification", d("2025-12-31"))]
        assert list(codes(analysis)) == ["balance_chain_broken"]
        assert notice_of(analysis, "balance_chain_broken").context == {"date": "2025-12-31"}
        assert notice_of(analysis, "balance_chain_broken").severity == "warning"
        # It covers only the days of its rows.
        assert analysis.cash_spans == [(d("2025-10-15"), d("2025-12-10"))]

    def test_5_a_set_of_csv_files_states_no_balance_but_still_pairs(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc([coupon_acc("2025-08-10", "100.00")])])
        assert analysis.statements == []
        assert analysis.checkpoints == []
        assert analysis.verifications == []
        assert analysis.opening_statement is None
        assert codes(analysis) == ["no_balance"]
        notice = notice_of(analysis, "no_balance")
        assert (notice.severity, notice.context) == ("info", None)
        assert len(analysis.pairs) == 1
        assert analysis.zone(d("2025-08-10")) == ""
        assert analysis.securities[0].outcome.zone == ""

    def test_6_a_broken_interval_after_a_good_opening_keeps_the_opening_and_the_gaps(self, work):
        f1 = work.acc([salary_acc("2025-07-05", "800.00"), pos_acc("2025-07-20", "-300.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-07-01", date_to="2025-07-31")
        f2 = work.acc([salary_acc("2025-09-05", "500.00"), pos_acc("2025-09-18", "-200.00")], "xlsx", opening="2200.00", closing="2500.00", date_from="2025-09-01", date_to="2025-09-30")
        f3 = work.acc([salary_acc("2025-10-08", "300.00"), pos_acc("2025-10-22", "-200.00")], "xlsx", opening="2500.00", closing="2900.00", date_from="2025-10-01", date_to="2025-10-31")
        analysis = work.analysis(acc=[f1, f2, f3])
        assert [i.kind for i in analysis.intervals] == ["closed", "hole", "closed", "broken"]
        assert analysis.opening_statement.as_of == d("2025-06-30")
        # The earlier gap is kept, with its correction point; the broken stretch adds a notice and no correction.
        assert [c.kind for c in analysis.checkpoints] == ["opening", "gap"]
        assert analysis.checkpoints[1].cash.as_of == d("2025-08-31")
        assert analysis.checkpoints[1].cash.stated == Decimal("2200.00")
        assert analysis.gaps() == [DateRangeModel(start=d("2025-08-01"), end=d("2025-08-31"))]
        assert sorted(codes(analysis)) == ["account_gap", "balance_chain_broken"]
        assert notice_of(analysis, "balance_chain_broken").context == {"date": "2025-10-31"}
        assert notice_of(analysis, "account_gap").context["amount"] == "700.00"
        assert notice_of(analysis, "account_gap").context["corrected"] is True  # a hole BEFORE a later broken interval keeps its correction
        # The balances of the broken stretch are compared, never used.
        assert [v.as_of for v in analysis.verifications] == [d("2025-07-31"), d("2025-09-30"), d("2025-10-31")]
        assert {v.kind for v in analysis.verifications} == {"verification"}

    def test_two_statements_of_one_day_that_disagree_are_reported(self, work):
        f1 = work.acc([salary_acc("2025-07-05", "500.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-07-01", date_to="2025-07-31")
        f2 = work.acc([salary_acc("2025-08-05", "200.00")], "xlsx", opening="1600.00", closing="1800.00", date_from="2025-08-01", date_to="2025-08-31")
        analysis = work.analysis(acc=[f1, f2])
        assert analysis.conflicting_days == [d("2025-07-31")]
        assert "balance_chain_broken" in codes(analysis)

    def test_a_statement_is_the_eve_of_the_first_day_and_the_last_day(self, work):
        path = work.acc([], "xlsx", opening="1.00", closing="1.00", date_from="2025-08-01", date_to="2025-08-31")
        analysis = work.analysis(acc=[path])
        assert [(s.kind, s.as_of) for s in analysis.statements] == [("start", d("2025-07-31")), ("end", d("2025-08-31"))]

    def test_a_file_without_all_four_header_fields_gives_no_statement(self, work):
        for options in ({"opening": "1.00", "closing": "1.00", "date_from": "2025-08-01"}, {"opening": "1.00", "date_from": "2025-08-01", "date_to": "2025-08-31"}, {}):
            analysis = work.analysis(acc=[work.acc([pos_acc("2025-08-05", "-1.00")], "xlsx", **options)])
            assert analysis.statements == []
            assert "no_balance" in codes(analysis)

    def test_the_liquidity_of_the_securities_header_is_a_verification_inside_the_covered_days(self, work):
        account = work.acc([salary_acc("2026-07-01", "1.00"), pos_acc("2026-07-31", "-1.00")])
        securities = work.sec([coupon_sec("2026-07-10", "5.00")], "xlsx", liquidity="7.250,00 EUR", updated="25/07/02026")
        analysis = work.analysis(sec=[securities], acc=[account])
        (verification,) = analysis.verifications
        assert (verification.as_of, verification.stated, verification.source) == (d("2026-07-25"), Decimal("7250.00"), "securities:liquidity")

    def test_the_liquidity_outside_the_covered_days_is_not_used(self, work):
        account = work.acc([salary_acc("2026-07-01", "1.00"), pos_acc("2026-07-20", "-1.00")])
        securities = work.sec([coupon_sec("2026-07-10", "5.00")], "xlsx", liquidity="7.250,00 EUR", updated="25/07/02026")
        assert work.analysis(sec=[securities], acc=[account]).verifications == []


# =============================================================================
# H. IN-FLIGHT CASH
# =============================================================================


class TestInFlight:
    def test_an_order_recorded_before_the_bank_books_it(self, work):
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-17", "5000.00", value="2025-09-25")])], acc=[work.acc([buy_acc("2025-09-25", "5000.00")])])
        assert len(analysis.pairs) == 1
        expected = {"2025-09-16": "0", "2025-09-17": "-5000.00", "2025-09-20": "-5000.00", "2025-09-24": "-5000.00", "2025-09-25": "0", "2025-09-30": "0"}
        assert {day: analysis.in_flight(d(day)) for day in expected} == {day: Decimal(amount) for day, amount in expected.items()}

    def test_the_bank_books_it_before_the_securities_row(self, work):
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-25", "5000.00", value="2025-09-26")])], acc=[work.acc([buy_acc("2025-09-23", "5000.00", value="2025-09-26")])])
        assert len(analysis.pairs) == 1
        expected = {"2025-09-22": "0", "2025-09-23": "5000.00", "2025-09-24": "5000.00", "2025-09-25": "0", "2025-09-30": "0"}
        assert {day: analysis.in_flight(d(day)) for day in expected} == {day: Decimal(amount) for day, amount in expected.items()}

    def test_an_unpaired_row_is_never_in_flight(self, work):
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-17", "5000.00", value="2025-09-25")])], acc=[work.acc([buy_acc("2025-09-26", "5000.00")])])
        assert analysis.pairs == []
        assert analysis.in_flight(d("2025-09-20")) == Decimal("0")

    def test_the_opening_balance_between_the_two_dates(self, work):
        # Order on the 17th (value 25th), debited on the 25th; the statement is dated the 20th.
        account = work.acc([buy_acc("2025-09-25", "5000.00"), salary_acc("2025-09-26", "4000.00")], "xlsx", opening="3000.00", closing="2000.00", date_from="2025-09-21", date_to="2025-09-30")
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-17", "5000.00", value="2025-09-25")])], acc=[account])
        # IP-9: the pair (order 09-17, debit 09-25) straddles the statement day (09-20), so the opening moves to the order's day, 09-17.
        (opening,) = [c for c in analysis.checkpoints if c.kind == "opening"]
        assert opening.cash.as_of == d("2025-09-17")
        assert opening.cash.stated == Decimal("3000.00")
        assert opening.cash.in_flight == Decimal("-5000.00")
        assert opening.cash.amount == Decimal("-2000.00")  # stated + in_flight: the ledger already spent it
        (verification,) = [v for v in analysis.verifications if v.as_of == d("2025-09-30")]
        assert (verification.as_of, verification.in_flight, verification.amount) == (d("2025-09-30"), Decimal("0"), Decimal("2000.00"))

    def test_the_opening_balance_when_the_bank_booked_first(self, work):
        # Debited on the 23rd, recorded on the 25th; the statement is dated the 24th.
        account = work.acc([salary_acc("2025-09-28", "100.00")], "xlsx", opening="8000.00", closing="8100.00", date_from="2025-09-25", date_to="2025-09-30")
        bank_first = work.acc([buy_acc("2025-09-23", "5000.00", value="2025-09-26")])
        sec = work.sec([buy_sec("2025-09-25", "5000.00", value="2025-09-26")])
        analysis = work.analysis(sec=[sec], acc=[account, bank_first])
        # The debit (09-23) comes before the stated day (09-24): the opening is worked out from its eve (09-22), where neither half of the pair is
        # on the books (13000.00 = 8000.00 + 5000.00); the stated day is then a verification, which holds the cash in flight (booked, not recorded).
        (opening,) = [c for c in analysis.checkpoints if c.kind == "opening"]
        assert (opening.cash.as_of, opening.cash.stated, opening.cash.in_flight, opening.cash.amount) == (d("2025-09-22"), Decimal("13000.00"), Decimal("0"), Decimal("13000.00"))
        (declared,) = [v for v in analysis.verifications if v.as_of == d("2025-09-24")]
        assert (declared.stated, declared.in_flight, declared.amount) == (Decimal("8000.00"), Decimal("5000.00"), Decimal("13000.00"))

    def test_a_verification_between_the_two_dates(self, work):
        first = work.acc([salary_acc("2025-09-10", "1000.00")], "xlsx", opening="7000.00", closing="8000.00", date_from="2025-09-01", date_to="2025-09-20")
        debit = work.acc([buy_acc("2025-09-25", "5000.00")])
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-17", "5000.00", value="2025-09-25")])], acc=[first, debit])
        (verification,) = [v for v in analysis.verifications if v.as_of == d("2025-09-20")]
        assert (verification.stated, verification.in_flight, verification.amount) == (Decimal("8000.00"), Decimal("-5000.00"), Decimal("3000.00"))
        (opening,) = [c for c in analysis.checkpoints if c.kind == "opening"]
        assert opening.cash.in_flight == Decimal("0")

    def test_a_verification_when_the_bank_booked_first(self, work):
        first = work.acc([salary_acc("2025-09-10", "1000.00"), buy_acc("2025-09-23", "5000.00", value="2025-09-26")], "xlsx", opening="7000.00", closing="3000.00", date_from="2025-09-01", date_to="2025-09-24")
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-09-25", "5000.00", value="2025-09-26")])], acc=[first])
        assert len(analysis.pairs) == 1
        (verification,) = [v for v in analysis.verifications if v.as_of == d("2025-09-24")]
        assert (verification.stated, verification.in_flight, verification.amount) == (Decimal("3000.00"), Decimal("5000.00"), Decimal("8000.00"))


# =============================================================================
# I. OPENING POSITIONS
# =============================================================================


class TestOpeningPositions:
    ACCOUNT = staticmethod(lambda work: work.acc([salary_acc("2025-08-05", "100.00")], "xlsx", opening="1000.00", closing="1100.00", date_from="2025-08-01", date_to="2025-08-31"))

    def test_the_transfers_up_to_the_opening_give_one_position_per_title(self, work):
        rows = [
            transfer_sec("2025-07-15", "BTP SAMPLE 1/12/2026 1.25%", "1000"),
            transfer_sec("2025-07-31", "btp  sample 1/12/2026 1.25%", "500", causale="VERS.TITOLI"),
            transfer_sec("2025-07-16", "SAMPLE GLOB EQ FUND", "-20"),
        ]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[self.ACCOUNT(work)])
        (opening,) = analysis.checkpoints
        positions = {position.name.lower().replace("  ", " "): position for position in opening.positions}
        assert set(positions) == {"btp sample 1/12/2026 1.25%", "sample glob eq fund"}
        bond = positions["btp sample 1/12/2026 1.25%"]
        assert bond.quantity == Decimal("1500")
        assert bond.proof == "exact:transfer_in"
        assert bond.as_of == d("2025-07-31")
        assert len(bond.rows) == 2
        fund = positions["sample glob eq fund"]
        assert fund.quantity == Decimal("20")  # the sum of the absolute quantities

    def test_a_transfer_after_the_opening_gives_no_position(self, work):
        rows = [transfer_sec("2025-08-01", "BTP SAMPLE 1/12/2026 1.25%", "1000"), transfer_sec("2025-09-10", "OTHER BOND", "5")]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[self.ACCOUNT(work)])
        (opening,) = analysis.checkpoints
        assert opening.positions == []
        assert {outcome_of(row) for row in analysis.securities} == {("standalone", "")}

    def test_only_a_transfer_gives_a_position(self, work):
        rows = [coupon_sec("2025-07-15", "10.00"), buy_sec("2025-07-16", "20.00")]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[self.ACCOUNT(work)])
        assert analysis.checkpoints[0].positions == []

    def test_without_an_opening_there_is_no_checkpoint_at_all(self, work):
        analysis = work.analysis(sec=[work.sec([transfer_sec("2025-07-15", "BTP SAMPLE 1/12/2026 1.25%", "1000")])], acc=[work.acc([pos_acc("2025-08-05", "-1.00")])])
        assert analysis.checkpoints == []
        assert work.analysis(sec=[work.sec([transfer_sec("2025-07-15", "BTP SAMPLE 1/12/2026 1.25%", "1000")])]).checkpoints == []

    def test_a_gap_checkpoint_carries_no_position(self, work):
        analysis = work.analysis(sec=[work.sec([transfer_sec("2025-06-01", "BTP SAMPLE 1/12/2026 1.25%", "1000")])], acc=[file_a(work), file_b(work)])
        opening, gap = analysis.checkpoints
        assert [p.quantity for p in opening.positions] == [Decimal("1000")]
        assert gap.positions == []


# =============================================================================
# J. ZONES
# =============================================================================


class TestZones:
    @pytest.mark.parametrize(
        ("day", "zone"),
        [
            ("2025-06-01", ZONE_BEFORE),
            ("2025-06-29", ZONE_BEFORE),
            ("2025-06-30", ZONE_BEFORE),  # the opening day itself is still "before"
            ("2025-07-01", ZONE_GAP),
            ("2025-07-15", ZONE_GAP),
            ("2025-07-31", ZONE_GAP),  # the last day of the hole
            ("2025-08-01", ZONE_WINDOW),
            ("2025-12-31", ZONE_WINDOW),
            ("2026-03-01", ZONE_WINDOW),
        ],
    )
    def test_the_zone_of_a_day(self, work, day, zone):
        analysis = work.analysis(acc=[file_a(work), file_b(work)])
        assert analysis.zone(d(day)) == zone

    def test_a_day_without_a_date_has_no_zone(self, work):
        analysis = work.analysis(acc=[file_a(work), file_b(work)])
        assert analysis.zone(None) == ""

    def test_without_an_opening_the_zone_is_empty(self, work):
        for acc in ([], [work.acc([pos_acc("2025-08-05", "-1.00")])], [file_a(work)]):
            assert work.analysis(acc=acc).zone(d("2025-08-05")) == ""

    def test_without_a_hole_every_day_after_the_opening_is_a_window(self, work):
        path = work.acc([salary_acc("2025-08-05", "100.00")], "xlsx", opening="1000.00", closing="1100.00", date_from="2025-08-01", date_to="2025-08-31")
        analysis = work.analysis(acc=[path])
        assert [analysis.zone(d(day)) for day in ("2025-07-31", "2025-08-01", "2025-09-15")] == [ZONE_BEFORE, ZONE_WINDOW, ZONE_WINDOW]

    def test_rows_carry_the_zone_of_their_account_date(self, work):
        account = work.acc([salary_acc("2025-08-05", "100.00"), buy_acc("2025-08-10", "50.00")], "xlsx", opening="1000.00", closing="1050.00", date_from="2025-08-01", date_to="2025-08-31")
        sec = work.sec([buy_sec("2025-08-10", "50.00"), transfer_sec("2025-07-15", "T1", "10")])
        analysis = work.analysis(sec=[sec], acc=[account])
        assert pick(analysis.securities, causale="ACQ.CONT.SU MERC.").outcome.zone == ZONE_WINDOW
        assert pick(analysis.securities, causale="GIRO ALTRO DOSSIER").outcome.zone == ZONE_BEFORE
        assert pick(analysis.account, causale="ACCREDITO EMOLUMENTI").outcome.zone == ZONE_WINDOW
        assert pick(analysis.account, causale=TRADE_CAUSALE).outcome.zone == ZONE_WINDOW


# =============================================================================
# L. THE SHAPE OF A SET
# =============================================================================


class TestDescribeSet:
    def test_the_segments_are_the_merged_securities_coverage(self, work):
        august = work.sec([coupon_sec("2025-08-01", "1.00"), coupon_sec("2025-08-31", "1.00", name="B")])
        september = work.sec([coupon_sec("2025-09-01", "1.00", name="C"), coupon_sec("2025-09-30", "1.00", name="D")])
        november = work.sec([coupon_sec("2025-11-05", "1.00", name="E"), coupon_sec("2025-11-20", "1.00", name="F")])
        shape = describe_set({ROLE_SECURITIES: [august, september, november]})
        assert [(s.start, s.end) for s in shape.segments] == [(d("2025-08-01"), d("2025-09-30")), (d("2025-11-05"), d("2025-11-20"))]
        assert shape.gaps == []

    def test_the_gaps_are_the_holes(self, work):
        shape = describe_set({ROLE_ACCOUNT: [file_a(work), file_b(work)]})
        assert [(g.start, g.end) for g in shape.gaps] == [(d("2025-07-01"), d("2025-07-31"))]
        assert [n.code for n in shape.notices] == ["account_gap"]
        assert shape.segments == []

    def test_a_clean_set_has_no_notice(self, work):
        path = work.acc([salary_acc("2025-08-05", "100.00"), coupon_acc("2025-08-10", "1.00")], "xlsx", opening="1000.00", closing="1101.00", date_from="2025-08-01", date_to="2025-08-31")
        shape = describe_set({ROLE_ACCOUNT: [path], ROLE_SECURITIES: [work.sec([coupon_sec("2025-08-10", "1.00")])]})
        assert shape.notices == []
        assert shape.gaps == []

    def test_an_export_without_rows_is_an_empty_member(self, work):
        shape = describe_set({ROLE_SECURITIES: [work.sec([]), work.sec([coupon_sec("2025-08-10", "1.00")])]})
        (notice,) = [n for n in shape.notices if n.code == "empty_member"]
        assert (notice.severity, notice.context) == ("warning", {"role": ROLE_SECURITIES, "file": 1})

    def test_an_account_file_without_the_header_is_an_empty_member(self, work):
        shape = describe_set({ROLE_ACCOUNT: [work.text("not-an-account.csv", ["A;B", "1;2"])]})
        (notice,) = [n for n in shape.notices if n.code == "empty_member"]
        assert notice.context == {"role": ROLE_ACCOUNT, "file": 1}

    def test_a_mismatch_between_two_downloads(self, work):
        first = work.acc([pos_acc("2025-10-01", "-1.00", "a"), pos_acc("2025-10-02", "-2.00", "only_first")])
        second = work.acc([pos_acc("2025-10-02", "-2.30", "only_second"), pos_acc("2025-10-05", "-5.00", "z")])
        shape = describe_set({ROLE_ACCOUNT: [first, second]})
        assert "overlap_mismatch" in [n.code for n in shape.notices]

    def test_a_broken_chain(self, work):
        shape = describe_set({ROLE_ACCOUNT: [file_a(work)]})
        assert [n.code for n in shape.notices] == ["balance_chain_broken"]

    def test_csv_only_account_files_say_no_balance(self, work):
        shape = describe_set({ROLE_ACCOUNT: [work.acc([pos_acc("2025-08-05", "-1.00")])]})
        (notice,) = shape.notices
        assert (notice.code, notice.severity) == ("no_balance", "info")

    def test_a_set_without_an_account_says_nothing_about_balances(self, work):
        shape = describe_set({ROLE_SECURITIES: [work.sec([coupon_sec("2025-08-10", "1.00")])]})
        assert shape.notices == []

    def test_an_empty_set(self):
        shape = describe_set({})
        assert (shape.segments, shape.gaps, shape.notices) == ([], [], [])


# =============================================================================
# N. THE MONEY FINDINGS OF THE REVIEW (decisions of 28/10)
# =============================================================================


def balanced_xlsx(work: Work, rows: Sequence[Acc], *, opening: str, date_from: str, date_to: str) -> Path:
    """An account XLSX whose chain closes: the closing balance is the opening plus the rows."""
    closing = Decimal(opening) + sum((Decimal(row.amount) for row in rows), Decimal("0"))
    return work.acc(rows, "xlsx", opening=opening, closing=f"{closing:.2f}", date_from=date_from, date_to=date_to)


SELL_BOND_A_DESC = f"NOTA INF. VEND. TIT:{BOND_A_ACC} DOSS:00000/00000000"


class TestAccountRowsAreNeverDroppedForLackOfAPair:
    """Rule 1: an account row is cash the bank really moved."""

    @pytest.mark.parametrize(
        ("row", "klass"),
        [
            (Acc("2025-08-10", TRADE_CAUSALE, SELL_BOND_A_DESC, "5000.00"), "trade_sell"),
            (buy_acc("2025-08-10", "5000.00", name=BOND_A_ACC), "trade_buy"),
            (fund_buy_acc("2025-08-10", "5000.00"), "trade_buy"),
            (Acc("2025-08-10", TRADE_CAUSALE, "OPERAZIONE SENZA PAROLA CHIAVE", "-5000.00"), "trade_unknown"),
            (Acc("2025-08-10", TRADE_CAUSALE, BUY_DESC, "5000.00"), "trade_unknown"),  # the word says buy, the sign says money in
        ],
    )
    def test_an_unpaired_trade_is_standalone_with_its_reason(self, work, row, klass):
        analysis = work.analysis(acc=[work.acc([row])])
        assert analysis.account[0].klass == klass
        assert outcome_of(analysis.account[0]) == ("standalone", "no_counterpart")

    def test_an_unpaired_trade_is_standalone_even_next_to_a_securities_export(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-20", "9.00", name="LONELY BOND")])], acc=[work.acc([Acc("2025-08-10", TRADE_CAUSALE, SELL_BOND_A_DESC, "5000.00")])])
        assert outcome_of(analysis.account[0]) == ("standalone", "no_counterpart")

    def test_an_invalid_and_a_superseded_account_row_stay_excluded(self, work):
        invalid = work.analysis(acc=[work.acc([pos_acc("2025-08-10", "n/d")])])
        assert outcome_of(invalid.account[0]) == ("excluded", "invalid")
        full = [pos_acc("2025-10-01", "-1.00", "a"), pos_acc("2025-10-01", "-2.00", "b")]
        cut = [full[0], pos_acc("2025-10-09", "-9.00", "z")]
        superseded = work.analysis(acc=[work.acc(full), work.acc(cut)])
        assert [outcome_of(row) for row in superseded.superseded] == [("excluded", "superseded")]

    def test_one_securities_row_against_two_account_rows(self, work):
        accs = [coupon_acc("2025-08-10", "100.00", name="ZZZ ALPHA 2030", isin=ISIN_A), coupon_acc("2025-08-10", "100.00", name="ZZZ BETA 2031", isin=ISIN_B)]
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc(accs)])
        assert analysis.pairs == []
        assert [outcome_of(row) for row in analysis.securities] == [("excluded", "ambiguous")]
        assert [outcome_of(row) for row in analysis.account] == [("standalone", "ambiguous")] * 2

    def test_two_securities_rows_against_one_account_row(self, work):
        secs = [coupon_sec("2025-08-10", "100.00", name="ALPHA BOND 2030 1%"), coupon_sec("2025-08-10", "100.00", name="BETA BOND 2031 2%")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=[work.acc([coupon_acc("2025-08-10", "100.00", name="GAMMA BOND 2040", isin=ISIN_A)])])
        assert analysis.pairs == []
        assert [outcome_of(row) for row in analysis.securities] == [("excluded", "ambiguous")] * 2
        assert [outcome_of(row) for row in analysis.account] == [("standalone", "ambiguous")]

    def test_two_securities_rows_against_two_account_rows(self, work):
        secs = [coupon_sec("2025-08-10", "100.00", name="ALPHA BOND 2030 1%"), coupon_sec("2025-08-10", "100.00", name="BETA BOND 2031 2%")]
        accs = [coupon_acc("2025-08-10", "100.00", name="GAMMA BOND 2040", isin=ISIN_A), coupon_acc("2025-08-10", "100.00", name="DELTA BOND 2041", isin=ISIN_B)]
        analysis = work.analysis(sec=[work.sec(secs)], acc=[work.acc(accs)])
        assert analysis.pairs == []
        assert [outcome_of(row) for row in analysis.securities] == [("excluded", "ambiguous")] * 2
        assert [outcome_of(row) for row in analysis.account] == [("standalone", "ambiguous")] * 2


# --- rule 2: a hole after a broken interval is not corrected ---------------------------------------------------------


def hole_after_broken_files(work: Work) -> List[Path]:
    """July closes, August is broken by -100 (its rows add 200, its balances 100), September has no file (a hole of +300), October closes."""
    f1 = work.acc([salary_acc("2025-07-05", "800.00"), pos_acc("2025-07-20", "-300.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-07-01", date_to="2025-07-31")
    f2 = work.acc([salary_acc("2025-08-05", "500.00"), pos_acc("2025-08-18", "-300.00")], "xlsx", opening="1500.00", closing="1600.00", date_from="2025-08-01", date_to="2025-08-31")
    f3 = work.acc([salary_acc("2025-10-08", "300.00"), pos_acc("2025-10-22", "-200.00")], "xlsx", opening="1900.00", closing="2000.00", date_from="2025-10-01", date_to="2025-10-31")
    return [f1, f2, f3]


def hole_after_broken(work: Work) -> Analysis:
    return work.analysis(acc=hole_after_broken_files(work))


class TestHoleAfterABrokenInterval:
    def test_the_intervals_of_the_scenario(self, work):
        analysis = hole_after_broken(work)
        assert [i.kind for i in analysis.intervals] == ["closed", "broken", "hole", "closed"]
        assert analysis.intervals[1].residual == Decimal("-100.00")
        assert analysis.intervals[2].residual == Decimal("300.00")
        assert analysis.opening_statement.as_of == d("2025-06-30")

    def test_no_gap_checkpoint_after_a_broken_interval(self, work):
        analysis = hole_after_broken(work)
        assert [c.kind for c in analysis.checkpoints] == ["opening"]

    def test_the_hole_is_still_reported_but_not_corrected(self, work):
        analysis = hole_after_broken(work)
        assert analysis.gaps() == [DateRangeModel(start=d("2025-09-01"), end=d("2025-09-30"))]
        notice = notice_of(analysis, "account_gap")
        assert notice.severity == "warning"
        assert notice.context == {"start": "2025-09-01", "end": "2025-09-30", "amount": "300.00", "currency": "EUR", "corrected": False}
        assert notice_of(analysis, "balance_chain_broken").context == {"date": "2025-08-31"}

    def test_the_end_of_the_hole_is_only_compared(self, work):
        analysis = hole_after_broken(work)
        (verification,) = [v for v in analysis.verifications if v.as_of == d("2025-09-30")]
        assert (verification.kind, verification.stated) == ("verification", Decimal("1900.00"))
        assert {v.kind for v in analysis.verifications} == {"verification"}

    def test_a_hole_before_a_later_broken_interval_keeps_its_checkpoint(self, work):
        f1 = work.acc([salary_acc("2025-07-05", "800.00"), pos_acc("2025-07-20", "-300.00")], "xlsx", opening="1000.00", closing="1500.00", date_from="2025-07-01", date_to="2025-07-31")
        f2 = work.acc([salary_acc("2025-09-05", "500.00"), pos_acc("2025-09-18", "-200.00")], "xlsx", opening="2200.00", closing="2500.00", date_from="2025-09-01", date_to="2025-09-30")
        f3 = work.acc([salary_acc("2025-10-08", "300.00")], "xlsx", opening="2500.00", closing="2900.00", date_from="2025-10-01", date_to="2025-10-31")
        analysis = work.analysis(acc=[f1, f2, f3])
        assert [i.kind for i in analysis.intervals] == ["closed", "hole", "closed", "broken"]
        assert [c.kind for c in analysis.checkpoints] == ["opening", "gap"]
        assert notice_of(analysis, "account_gap").context["corrected"] is True


# --- rule 3: opening positions include what is in flight -------------------------------------------------------------


def opening_positions(analysis: Analysis) -> Dict[str, Decimal]:
    """The positions of the opening checkpoint by normalised title."""
    (opening,) = [c for c in analysis.checkpoints if c.kind == "opening"]
    return {core.norm(position.name): position.quantity for position in opening.positions}


PERIOD = {"opening": "10000.00", "date_from": "2025-08-01", "date_to": "2025-08-31"}  # the opening statement is the eve of it: 2025-07-31


class TestOpeningPositionsInFlight:
    def test_a_purchase_recorded_before_the_opening_and_booked_after_it_adds_its_quantity(self, work):
        sec = work.sec([transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-07-29", "5000.00", name="btp demo  15/03/2033 3.35%", qty="500", value="2025-08-01")])
        account = balanced_xlsx(work, [buy_acc("2025-08-01", "5000.00")], **PERIOD)
        analysis = work.analysis(sec=[sec], acc=[account])
        assert len(analysis.pairs) == 1
        assert analysis.opening_statement.as_of == d("2025-07-31")
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1500")}

    def test_a_purchase_booked_by_the_bank_before_the_opening_but_recorded_after_it_changes_nothing(self, work):
        # The ledger holds what is recorded by the opening day; the account date does not matter.
        sec = work.sec([transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-08-01", "5000.00", qty="500", value="2025-08-02")])
        account = balanced_xlsx(work, [], **PERIOD)
        bank_first = work.acc([buy_acc("2025-07-30", "5000.00", value="2025-08-02")])
        analysis = work.analysis(sec=[sec], acc=[account, bank_first])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1000")}

    def test_a_purchase_recorded_and_booked_before_the_opening_is_added(self, work):
        # An old account file (a CSV) that precedes the first XLSX: the purchase is in the ledger at the opening.
        sec = work.sec([transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-07-20", "3000.00", qty="300", value="2025-07-21")])
        account = balanced_xlsx(work, [], **PERIOD)
        old_csv = work.acc([buy_acc("2025-07-21", "3000.00")])
        analysis = work.analysis(sec=[sec], acc=[account, old_csv])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1300")}

    def test_a_redemption_in_flight_is_negative(self, work):
        sec = work.sec([transfer_sec("2025-07-15", FUND_R_SEC, "300"), redeem_sec("2025-07-29", "900.00", value="2025-08-01")])
        account = balanced_xlsx(work, [redeem_acc("2025-08-01", "900.00")], **PERIOD)
        analysis = work.analysis(sec=[sec], acc=[account])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(FUND_R_SEC): Decimal("200")}

    def test_a_redemption_booked_first_but_recorded_after_the_opening_changes_nothing(self, work):
        sec = work.sec([transfer_sec("2025-07-15", FUND_R_SEC, "300"), redeem_sec("2025-08-01", "900.00", value="2025-08-02")])
        bank_first = work.acc([redeem_acc("2025-07-30", "900.00", value="2025-08-02")])
        analysis = work.analysis(sec=[sec], acc=[balanced_xlsx(work, [], **PERIOD), bank_first])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(FUND_R_SEC): Decimal("300")}

    def test_a_redemption_recorded_and_booked_before_the_opening_is_subtracted(self, work):
        sec = work.sec([transfer_sec("2025-07-15", FUND_R_SEC, "300"), redeem_sec("2025-07-20", "900.00", value="2025-07-21")])
        old_csv = work.acc([redeem_acc("2025-07-21", "900.00")])
        analysis = work.analysis(sec=[sec], acc=[balanced_xlsx(work, [], **PERIOD), old_csv])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(FUND_R_SEC): Decimal("200")}

    def test_a_maturity_in_flight_leaves_the_title_without_a_position(self, work):
        matured = Sec("2025-07-29", BOND_A, "TITOLI SCADUTI", "0", "40000.00", "2025-08-01")  # the quantity is 0 in the file: the number is unknown
        sec = work.sec([transfer_sec("2025-07-15", BOND_A, "40000"), transfer_sec("2025-07-16", BOND_B, "10"), matured])
        account = balanced_xlsx(work, [matured_acc("2025-08-01", "40000.00")], **PERIOD)
        analysis = work.analysis(sec=[sec], acc=[account])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("10")}

    def test_pairs_wholly_after_the_opening_change_nothing(self, work):
        # The ledger does not hold them at the opening day, whichever the account date.
        sec = work.sec([transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-08-05", "2000.00", qty="200", value="2025-08-06"), Sec("2025-08-10", BOND_B, "TITOLI SCADUTI", "0", "700.00", "2025-08-11")])
        account = balanced_xlsx(work, [buy_acc("2025-08-06", "2000.00"), matured_acc("2025-08-11", "700.00", name=BOND_B_ACC)], **PERIOD)
        analysis = work.analysis(sec=[sec], acc=[account])
        assert len(analysis.pairs) == 2
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1000")}

    def test_a_maturity_recorded_before_the_opening_leaves_the_title_without_a_position(self, work):
        sec = work.sec([transfer_sec("2025-07-05", BOND_B, "1000"), Sec("2025-07-10", BOND_B, "TITOLI SCADUTI", "0", "700.00", "2025-07-11")])
        old_csv = work.acc([matured_acc("2025-07-11", "700.00", name=BOND_B_ACC)])
        analysis = work.analysis(sec=[sec], acc=[balanced_xlsx(work, [], **PERIOD), old_csv])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {}

    def test_a_title_without_a_transfer_gets_no_position_from_a_pair_in_flight(self, work):
        sec = work.sec([buy_sec("2025-07-29", "5000.00", qty="500", value="2025-08-01")])
        account = balanced_xlsx(work, [buy_acc("2025-08-01", "5000.00")], **PERIOD)
        analysis = work.analysis(sec=[sec], acc=[account])
        assert len(analysis.pairs) == 1
        assert opening_positions(analysis) == {}


# --- rule 4: a row inside a hole is imported -------------------------------------------------------------------------


class TestRowsInsideAHoleAreImported:
    def _july_hole(self, work: Work, rows: Sequence[Sec]) -> Analysis:
        return work.analysis(sec=[work.sec(rows)], acc=[file_a(work), file_b(work)])  # the hole is 2025-07-01 .. 2025-07-31

    def test_coupon_buy_and_maturity_inside_the_hole_are_standalone(self, work):
        rows = [
            coupon_sec("2025-07-15", "10.00", name="IN COUPON"),
            buy_sec("2025-07-31", "20.00", name="IN BUY"),  # the last day of the hole is inside
            matured_sec("2025-07-01", "30.00", name="IN MATURITY"),  # so is the first
            redeem_sec("2025-07-20", "40.00", name="IN REDEMPTION"),
        ]
        analysis = self._july_hole(work, rows)
        assert len(analysis.holes) == 1
        for row in analysis.securities:
            assert outcome_of(row) == ("standalone", "in_gap"), row.name
            assert row.outcome.zone == ZONE_GAP

    def test_a_row_just_outside_the_hole_keeps_its_outcome(self, work):
        rows = [
            coupon_sec("2025-06-30", "10.00", name="OPENING DAY"),  # the opening day itself is not in the hole
            coupon_sec("2025-08-01", "20.00", name="NEXT DAY"),  # the account covers it: no counterpart
            Sec("2025-07-30", "OP INSIDE VALUE OUTSIDE", "CEDOLA", "1", "30.00", "2025-08-02"),  # the value date decides
        ]
        analysis = self._july_hole(work, rows)
        # IP-1: 06-30 is no account file's day (file A covers October to December only) and is not in the hole: no_account, not left out.
        assert outcome_of(pick(analysis.securities, name="OPENING DAY")) == ("standalone", "no_account")
        assert outcome_of(pick(analysis.securities, name="NEXT DAY")) == ("excluded", "no_counterpart")
        assert outcome_of(pick(analysis.securities, name="OP INSIDE VALUE OUTSIDE")) == ("excluded", "no_counterpart")

    def test_both_dates_must_lie_inside_the_hole_and_the_operation_date_is_the_fallback(self, work):
        rows = [
            Sec("2025-07-10", "BOTH INSIDE", "CEDOLA", "1", "10.00", "2025-07-12"),
            Sec("2025-07-10", "NO VALUE DATE", "CEDOLA", "1", "20.00", ""),
            Sec("2025-06-20", "NO VALUE DATE OUTSIDE", "CEDOLA", "1", "30.00", ""),
            Sec("2025-06-20", "OP OUTSIDE VALUE INSIDE", "CEDOLA", "1", "40.00", "2025-07-05"),
        ]
        analysis = self._july_hole(work, rows)
        assert outcome_of(pick(analysis.securities, name="BOTH INSIDE")) == ("standalone", "in_gap")
        assert outcome_of(pick(analysis.securities, name="NO VALUE DATE")) == ("standalone", "in_gap")
        assert outcome_of(pick(analysis.securities, name="NO VALUE DATE OUTSIDE")) == ("standalone", "no_account")  # IP-1: 06-20 is no file's day and no hole's
        # The operation date is outside the hole: the cash may already be in the balance the hole is corrected to (single count).
        assert outcome_of(pick(analysis.securities, name="OP OUTSIDE VALUE INSIDE")) == ("excluded", "outside_cash_coverage")

    def test_an_operation_date_inside_and_a_value_date_after_the_hole_is_not_imported(self, work):
        rows = [Sec("2025-07-20", "OP INSIDE VALUE AFTER", "CEDOLA", "1", "10.00", "2025-08-03"), buy_sec("2025-07-31", "20.00", name="LAST DAY VALUE NEXT", value="2025-08-01")]
        analysis = self._july_hole(work, rows)
        assert outcome_of(pick(analysis.securities, name="OP INSIDE VALUE AFTER")) == ("excluded", "no_counterpart")
        assert outcome_of(pick(analysis.securities, name="LAST DAY VALUE NEXT")) == ("excluded", "no_counterpart")

    def test_the_two_dates_must_lie_in_the_same_hole(self, work):
        # July closes, August is a hole, September closes, October is a hole, November closes.
        f1 = work.acc([salary_acc("2025-07-05", "1000.00"), pos_acc("2025-07-20", "-600.00")], "xlsx", opening="5000.00", closing="5400.00", date_from="2025-07-01", date_to="2025-07-31")
        f2 = work.acc([salary_acc("2025-09-10", "500.00")], "xlsx", opening="5200.00", closing="5700.00", date_from="2025-09-01", date_to="2025-09-30")
        f3 = work.acc([salary_acc("2025-11-10", "100.00")], "xlsx", opening="5500.00", closing="5600.00", date_from="2025-11-01", date_to="2025-11-30")
        rows = [
            Sec("2025-08-20", "SAME HOLE", "CEDOLA", "1", "10.00", "2025-08-25"),
            Sec("2025-08-20", "OTHER HOLE", "CEDOLA", "1", "20.00", "2025-10-05"),
        ]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[f1, f2, f3])
        assert len(analysis.holes) == 2
        assert outcome_of(pick(analysis.securities, name="SAME HOLE")) == ("standalone", "in_gap")
        assert outcome_of(pick(analysis.securities, name="OTHER HOLE")) == ("excluded", "outside_cash_coverage")

    def test_a_fund_booked_by_the_bank_before_the_securities_date_is_counted_once(self, work):
        # The SICAV case: operation 1 September, value 31 August; the bank debited 30 August, a day no file covers.
        # B's opening balance (eve of 1 September) already holds the debit, so the correction of the hole takes it: the row must not take it again.
        f1 = balanced_xlsx(work, [salary_acc("2025-07-05", "1000.00"), pos_acc("2025-07-20", "-600.00")], opening="5000.00", date_from="2025-07-01", date_to="2025-07-31")  # 5400.00 on 07-31
        f2 = balanced_xlsx(work, [salary_acc("2025-09-10", "500.00")], opening="4400.00", date_from="2025-09-01", date_to="2025-09-30")  # 5400 - 1000 for the fund on 08-30
        sec = work.sec([fund_buy_sec("2025-09-01", "1000.00", value="2025-08-31")])
        analysis = work.analysis(sec=[sec], acc=[f1, f2])
        (hole,) = analysis.holes
        assert (hole.days, hole.residual) == (DateRangeModel(start=d("2025-08-01"), end=d("2025-08-31")), Decimal("-1000.00"))
        assert [c.kind for c in analysis.checkpoints] == ["opening", "gap"]  # the correction holds the -1000.00 ...
        assert analysis.checkpoints[1].cash.stated == Decimal("4400.00")
        (row,) = analysis.securities
        assert row.outcome.kind == "excluded"  # ... so the row, dated 1 September, must not take it again
        assert outcome_of(row) == ("excluded", "outside_cash_coverage")
        assert not any(outcome_of(r) == ("standalone", "in_gap") for r in analysis.securities)

    @pytest.mark.parametrize("account_amount", ["1000.01", "1010.00"])  # a cent off, or the amount with a fee
    def test_an_account_row_that_fails_to_pair_is_the_single_count_of_its_cash(self, work, account_amount):
        # File B holds the debit (op 1 September, value 31 August) but its amount differs from the securities row's: no pair.
        # The securities row has its value date inside the hole and its operation date outside: it must stay out; the account row is the cash.
        f1 = balanced_xlsx(work, [salary_acc("2025-07-05", "1000.00"), pos_acc("2025-07-20", "-600.00")], opening="5000.00", date_from="2025-07-01", date_to="2025-07-31")  # 5400.00 on 07-31
        f2 = balanced_xlsx(work, [buy_acc("2025-09-01", account_amount, name=BOND_B_ACC, value="2025-08-31"), salary_acc("2025-09-10", "500.00")], opening="5200.00", date_from="2025-09-01", date_to="2025-09-30")
        sec = work.sec([buy_sec("2025-09-01", "1000.00", name=BOND_B, qty="5000", value="2025-08-31")])
        analysis = work.analysis(sec=[sec], acc=[f1, f2])
        assert len(analysis.holes) == 1
        assert analysis.pairs == []
        (row,) = analysis.securities
        assert row.outcome.kind == "excluded"
        assert outcome_of(pick(analysis.account, causale=TRADE_CAUSALE)) == ("standalone", "no_counterpart")
        assert not any(outcome_of(r) == ("standalone", "in_gap") for r in analysis.securities)

    def test_a_transfer_and_an_unknown_type_are_not_changed_by_the_hole(self, work):
        rows = [transfer_sec("2025-07-15", "T1", "10"), Sec("2025-07-16", "ODD", "FOO BAR", "1", "6.00")]
        analysis = self._july_hole(work, rows)
        assert outcome_of(pick(analysis.securities, name="T1")) == ("standalone", "")
        assert outcome_of(pick(analysis.securities, name="ODD")) == ("excluded", "unknown_type")

    def test_a_hole_that_is_not_corrected_still_imports_its_rows(self, work):
        sec = work.sec([coupon_sec("2025-09-15", "10.00", name="IN THE HOLE"), coupon_sec("2025-08-15", "20.00", name="IN THE BROKEN STRETCH")])
        analysis = work.analysis(sec=[sec], acc=hole_after_broken_files(work))
        assert [c.kind for c in analysis.checkpoints] == ["opening"]
        assert len(analysis.holes) == 1
        assert outcome_of(pick(analysis.securities, name="IN THE HOLE")) == ("standalone", "in_gap")
        assert outcome_of(pick(analysis.securities, name="IN THE BROKEN STRETCH")) == ("excluded", "no_counterpart")


# --- rule 5: the notices that count what was left unpaired -----------------------------------------------------------


def unpaired_set(work: Work) -> Tuple[List[Path], List[Path]]:
    """Three rows ambiguous, four with no counterpart (and one with no account export, ``no_account``, which is counted in neither)."""
    accs = [
        coupon_acc("2025-08-10", "100.00", isin=ISIN_A),
        coupon_acc("2025-08-10", "100.00", isin=ISIN_B),
        buy_acc("2025-08-12", "50.00"),
        Acc("2025-08-13", TRADE_CAUSALE, SELL_BOND_A_DESC, "60.00"),
        Acc("2025-08-14", TRADE_CAUSALE, "OPERAZIONE SENZA PAROLA CHIAVE", "-70.00"),
        pos_acc("2025-08-01", "-1.00"),
        pos_acc("2025-08-31", "-2.00", "b"),
    ]
    secs = [coupon_sec("2025-08-10", "100.00"), coupon_sec("2025-08-20", "7.00", name="LONELY BOND"), coupon_sec("2025-07-01", "8.00", name="OUTSIDE BOND")]
    return [work.sec(secs)], [work.acc(accs)]


class TestPairingNotices:
    def test_the_ambiguous_notice_counts_securities_and_account_rows(self, work):
        sec, acc = unpaired_set(work)
        notice = notice_of(work.analysis(sec=sec, acc=acc), "ambiguous")
        assert notice.severity == "warning"
        assert notice.context == {"rows": 3}

    def test_the_no_counterpart_notice_counts_unpaired_securities_and_account_rows(self, work):
        sec, acc = unpaired_set(work)
        analysis = work.analysis(sec=sec, acc=acc)
        notice = notice_of(analysis, "no_counterpart")
        assert notice.severity == "warning"
        assert notice.context == {"rows": 4}  # LONELY BOND, plus the three trades of the account

    def test_describe_set_returns_them(self, work):
        sec, acc = unpaired_set(work)
        shape = describe_set({ROLE_SECURITIES: sec, ROLE_ACCOUNT: acc})
        assert pick(shape.notices, code="ambiguous").context == {"rows": 3}
        assert pick(shape.notices, code="no_counterpart").context == {"rows": 4}

    def test_no_notice_when_nothing_is_left_unpaired(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc([coupon_acc("2025-08-10", "100.00")])])
        assert "ambiguous" not in codes(analysis)
        assert "no_counterpart" not in codes(analysis)
        shape = describe_set({ROLE_SECURITIES: [work.sec([coupon_sec("2025-08-10", "100.00")])], ROLE_ACCOUNT: [work.acc([coupon_acc("2025-08-10", "100.00")])]})
        assert {notice.code for notice in shape.notices} == {"no_balance"}

    def test_only_the_ambiguous_notice_when_nothing_else_is_left_over(self, work):
        accs = [coupon_acc("2025-08-10", "100.00", isin=ISIN_A), coupon_acc("2025-08-10", "100.00", isin=ISIN_B)]
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc(accs)])
        assert notice_of(analysis, "ambiguous").context == {"rows": 3}
        assert "no_counterpart" not in codes(analysis)

    def test_a_row_outside_the_cash_coverage_or_not_yet_settled_is_not_counted(self, work):
        account = work.acc([pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-2.00", "b")])
        secs = [coupon_sec("2025-07-01", "8.00", name="BEFORE"), coupon_sec("2025-09-15", "9.00", name="AFTER")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=[account])
        assert "no_counterpart" not in codes(analysis)

    def test_a_paired_trade_is_never_counted(self, work):
        analysis = work.analysis(sec=[work.sec([buy_sec("2025-08-10", "50.00")])], acc=[work.acc([buy_acc("2025-08-10", "50.00")])])
        assert "no_counterpart" not in codes(analysis)


# --- rule 7: the pairing key rounds half up to the cent ---------------------------------------------------------------


class TestPairingKeyRoundsHalfUp:
    DAY = "2026-04-10"

    @pytest.mark.parametrize(
        ("sec_amount", "acc_amount", "pairs"),
        [
            ("1000.005", "1000.01", True),  # half up: 1000.005 -> 1000.01 (half-even would give 1000.00)
            ("1000.004", "1000.00", True),
            ("1000.006", "1000.01", True),
            ("1000.00", "1000.005", False),  # 1000.005 -> 1000.01 on the account side too: it differs from 1000.00
            ("1000.01", "1000.005", True),
            ("2000.015", "2000.02", True),
            ("1000.015", "1000.01", False),  # the known limit: 1000.015 rounds up to 1000.02, one cent from the account's 1000.01
        ],
    )
    def test_the_amount_is_rounded_half_up_to_the_cent_on_both_sides(self, work, sec_amount, acc_amount, pairs):
        result = pair(work, [coupon_sec(self.DAY, sec_amount)], [coupon_acc(self.DAY, acc_amount)])
        assert (len(result.pairs) == 1) is pairs

    def test_a_securities_amount_of_1000_015_does_not_pair_with_1000_01_known_limit(self, work):
        assert pair(work, [coupon_sec(self.DAY, "1000.015")], [coupon_acc(self.DAY, "1000.01")]).pairs == []

    def test_the_same_rule_holds_for_a_purchase(self, work):
        result = pair(work, [buy_sec(self.DAY, "5000.005")], [buy_acc(self.DAY, "5000.01")])
        assert len(result.pairs) == 1


# =============================================================================
# W5-7 STEP 6 — THE PLUGIN ON THE REPORT SET (written red first, before the wiring)
# =============================================================================
#
# Everything above reads the exports (rows, rule M, pairs, balances). From here the plugin ``broker_credit_agricole`` 2.0.0
# is the subject: its contract (roles, ``can_parse``, ``parse`` of an original), ``combine`` (the combined table) and
# ``parse`` (the combined file). The contract is the sheet "W-CP3 · contratto di combine / parse" of the plan W5-7.
#
# Every set is synthetic and built by the builders above. Each scenario is combined once, written with the core's
# ``write_combined_csv`` and parsed once; the end-to-end proofs run ``apply_history`` and ``compute_gap_fix`` on a private
# in-memory SQLite database (never the lane's), as the wizard does for a first import.
#
# What is NOT here: the optional ``portfolio`` role (step 7).

PLUGIN_CODE = "broker_credit_agricole"
SAMPLE_DIR = SampleDir()
BROKER_ID = 1
REAL_ASSET_BASE = 101

NEW_BOND, NEW_BOND_ACC = "BTP NUOVO 1/2/2036 3.00%", "BTP NUOVO 1/2/2036"
LONELY_BOND = "BTP LONELY 1/1/2030 2%"

LF_HEADERS = ["lf_row_kind", "lf_zone", "lf_reason", "lf_checkpoint", "lf_source", "lf_match_key", "lf_value", "lf_currency", "lf_proof"]
COMBINED_HEADERS = [*LF_HEADERS, *(f"securities:{column}" for column in SECURITIES_COLUMNS), *(f"account:{column}" for column in ACCOUNT_COLUMNS)]
DATA_KINDS = {"pair", "standalone", "excluded"}
TRUTH_KINDS = {"truth_cash", "truth_position", "verification"}
ITALIAN_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
ITALIAN_MONEY_RE = re.compile(r"^-?\d+,\d{2}$")
PLAIN_QUANTITY_RE = re.compile(r"^\d+(\.\d+)?$")
SOURCE_TOKEN_RE = re.compile(r"^(securities|account)(?:#([1-9]\d*))?:([1-9]\d*)$")


def ca_plugin() -> BRIMProvider:
    """The registered Crédit Agricole plugin (looked up inside every test, never at import time)."""
    BRIMProviderRegistry.auto_discover()
    found = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    if found is None:
        pytest.fail(f"no BRIM plugin is registered as {PLUGIN_CODE}", pytrace=False)
    return found


# --- the scenarios: member files built once, combined once, parsed once -------------------------------------------------


@dataclass
class Run:
    """A scenario after the plugin: its member files, the combined table, the combined file and its parse."""

    members: Dict[str, List[Path]]
    folder: Path
    table: BRIMCombinedTable
    path: Path
    output: BRIMParseOutput

    @property
    def records(self) -> List[Dict[str, str]]:
        return records_of(self.table)


BUILDERS: Dict[str, Callable[[Work], Dict[str, List[Path]]]] = {}
_RUNS: Dict[str, Run] = {}


def builder(name: str) -> Callable[[Callable[[Work], Dict[str, List[Path]]]], Callable[[Work], Dict[str, List[Path]]]]:
    def register(function: Callable[[Work], Dict[str, List[Path]]]) -> Callable[[Work], Dict[str, List[Path]]]:
        BUILDERS[name] = function
        return function

    return register


def records_of(table: BRIMCombinedTable) -> List[Dict[str, str]]:
    return [dict(zip(table.headers, row, strict=True)) for row in table.rows]


def run_of(name: str, tmp_path_factory: pytest.TempPathFactory) -> Run:
    """The scenario ``name`` combined and parsed through the plugin, once per session."""
    if name not in _RUNS:
        work = Work(tmp_path_factory.mktemp(f"ca-{name}"))
        members = BUILDERS[name](work)
        plugin = ca_plugin()
        table = plugin.combine(members)
        path = work.folder / "combined.csv"
        write_combined_csv(path, table)
        _RUNS[name] = Run(members, work.folder, table, path, plugin.parse(path, broker_id=BROKER_ID))
    return _RUNS[name]


def account_xlsx(work: Work, rows: Sequence[Acc], *, opening: str, date_from: str, date_to: str) -> Path:
    """An account XLSX whose balances add up: the closing balance is the opening one plus its rows."""
    closing = Decimal(opening) + sum((Decimal(row.amount) for row in rows), Decimal(0))
    return work.acc(rows, "xlsx", opening=opening, closing=f"{closing:.2f}", date_from=date_from, date_to=date_to)


def set_of(securities: Sequence[Path], account: Sequence[Path]) -> Dict[str, List[Path]]:
    return {ROLE_SECURITIES: list(securities), ROLE_ACCOUNT: list(account)}


# --- the sets ---------------------------------------------------------------------------------------------------------


@builder("full")
def _full(work: Work) -> Dict[str, List[Path]]:
    """A month of every kind of fact. The account opens at 0 on 2026-01-31; the securities export states 4.443,75 on 2026-02-15.

    - a transfer from another dossier before the opening (40000 BOND_A), a coupon with its withholding, a purchase, a
      *collocamento* (the order is on 02-10, the bank books it on 02-18), a fund subscription, a fund redemption, a maturity
      with a premium (40500 for 40000 held), a payment whose value date is two days after its operation date, and a coupon
      that only the account export shows;
    - a securities coupon with no row in the account (excluded).
    """
    secs = [
        transfer_sec("2026-01-25", BOND_A, "40000"),
        coupon_sec("2026-02-05", "93.75"),
        buy_sec("2026-02-09", "250.00"),
        Sec("2026-02-10", NEW_BOND, "ACQ.CONT.SU MERC.", "2000", "2000.00", "2026-02-18"),
        fund_buy_sec("2026-02-12", "400.00"),
        coupon_sec("2026-02-15", "77.00", name=LONELY_BOND),
        redeem_sec("2026-02-20", "150.00"),
        matured_sec("2026-02-25", "40500.00"),
    ]
    accs = [
        salary_acc("2026-02-01", "5000.00"),
        coupon_acc("2026-02-05", "93.75"),
        buy_acc("2026-02-09", "250.00"),
        fund_buy_acc("2026-02-12", "400.00"),
        buy_acc("2026-02-18", "2000.00", name=NEW_BOND_ACC),
        redeem_acc("2026-02-20", "150.00"),
        Acc("2026-02-22", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 a", "-25.50", "2026-02-24"),
        matured_acc("2026-02-25", "40500.00"),
        coupon_acc("2026-02-27", "46.88", ritenuta="15,62"),
    ]
    return set_of([work.sec(secs, "xlsx", liquidity="4.443,75 EUR", updated="15/02/02026")], [account_xlsx(work, accs, opening="0", date_from="2026-02-01", date_to="2026-02-28")])


@builder("five_days")
def _five_days(work: Work) -> Dict[str, List[Path]]:
    """The account opens at 0 on 2026-01-31 and its first row is five days later (02-05). No transfer."""
    accs = [salary_acc("2026-02-05", "1000.00"), coupon_acc("2026-02-10", "93.75")]
    return set_of([work.sec([coupon_sec("2026-02-10", "93.75")])], [account_xlsx(work, accs, opening="0", date_from="2026-02-01", date_to="2026-02-28")])


@builder("straddle")
def _straddle(work: Work) -> Dict[str, List[Path]]:
    """A purchase ordered on 01-29 and booked on 02-02 straddles the opening (2026-01-31, balance 0)."""
    secs = [buy_sec("2026-01-29", "250.00", value="2026-02-02")]
    accs = [buy_acc("2026-02-02", "250.00"), salary_acc("2026-02-03", "1000.00")]
    return set_of([work.sec(secs)], [account_xlsx(work, accs, opening="0", date_from="2026-02-01", date_to="2026-02-28")])


def _january(work: Work) -> Path:
    accs = [salary_acc("2026-01-01", "1000.00"), coupon_acc("2026-01-10", "93.75")]
    return account_xlsx(work, accs, opening="0", date_from="2026-01-01", date_to="2026-01-31")


def _march(work: Work) -> Path:
    return account_xlsx(work, [pos_acc("2026-03-05", "-50.00")], opening="1500.00", date_from="2026-03-01", date_to="2026-03-31")


@builder("hole")
def _hole(work: Work) -> Dict[str, List[Path]]:
    """Two account exports with February missing: January closes at 1093.75, March opens at 1500.00."""
    secs = [coupon_sec("2026-01-10", "93.75")]
    return set_of([work.sec(secs)], [_january(work), _march(work)])


@builder("hole_filled")
def _hole_filled(work: Work) -> Dict[str, List[Path]]:
    """The same two exports and the February one between them (it opens at 1093.75 and closes at 1500.00)."""
    secs = [coupon_sec("2026-01-10", "93.75")]
    february = account_xlsx(work, [Acc("2026-02-10", "ACCREDITO EMOLUMENTI", "STIPENDIO SAMPLE b", "700.00"), pos_acc("2026-02-20", "-293.75")], opening="1093.75", date_from="2026-02-01", date_to="2026-02-28")
    return set_of([work.sec(secs)], [_january(work), february, _march(work)])


@builder("hole_securities")
def _hole_securities(work: Work) -> Dict[str, List[Path]]:
    """The hole of February, but the securities export has two rows in it: a coupon (+62.50) and a purchase (-100.00)."""
    secs = [coupon_sec("2026-01-10", "93.75"), coupon_sec("2026-02-10", "62.50"), buy_sec("2026-02-12", "100.00")]
    return set_of([work.sec(secs)], [_january(work), _march(work)])


@builder("coupons")
def _coupons(work: Work) -> Dict[str, List[Path]]:
    """Three coupons in both exports (two titles) and one that only the account shows: four coupons, no balance."""
    secs = [coupon_sec("2026-02-03", "93.75"), coupon_sec("2026-02-10", "50.00"), coupon_sec("2026-02-17", "12.50", name=BOND_B, qty="5000"), coupon_sec("2026-02-18", "7.00", name=LONELY_BOND)]
    accs = [
        coupon_acc("2026-02-03", "93.75"),
        coupon_acc("2026-02-10", "50.00", ritenuta="16,67"),
        coupon_acc("2026-02-17", "12.50", name=BOND_B_ACC, isin=ISIN_B, ritenuta="4,17"),
        coupon_acc("2026-02-24", "20.00", ritenuta="6,67"),
    ]
    return set_of([work.sec(secs)], [work.acc(accs)])


@builder("excluded")
def _excluded(work: Work) -> Dict[str, List[Path]]:
    """One row of every reason a row is left out, around two valid account payments (02-10, 02-20)."""
    secs = [
        coupon_sec("2026-01-05", "8.00", name="EARLY BOND 1/1/2030"),  # before the account export, with a Controvalore: no_account (IP-1: imported on its own)
        Sec("2026-01-06", "NO CTV BOND 1/1/2030", "CEDOLA", "100", ""),  # before the account export, no Controvalore: still outside_cash_coverage
        coupon_sec("2026-03-05", "9.00", name="LATE BOND 1/1/2030"),  # after it: not_yet_settled
        coupon_sec("2026-02-12", "7.00", name="MIDDLE BOND 1/1/2030"),  # inside it, no row in the account: no_counterpart
        Sec("2026-02-12", "ODD ROW SAMPLE", "OPERAZIONE STRANA", "0", "0"),  # a causale nobody knows: unknown_type
    ]
    accs = [pos_acc("2026-02-10", "-1.00"), pos_acc("2026-02-15", "n/d", "b"), pos_acc("2026-02-20", "-2.00", "c")]  # the middle one is unreadable: invalid
    return set_of([work.sec(secs)], [work.acc(accs)])


#: The standalone account rows and what the 1.5.0 plugin made of them (captured from the 1.5.0 plugin on exactly these rows).
PARITY_ACCOUNT_ROWS: List[Acc] = [
    salary_acc("2026-03-02", "1500.00"),
    Acc("2026-03-03", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 a", "-25.50"),
    Acc("2026-03-04", "INTERESSI/COMPETENZE", "CANONE MENSILE SAMPLE", "-4.00"),
    Acc("2026-03-05", "INTERESSI/COMPETENZE", "INTERESSI CREDITORI SAMPLE", "0.35"),
    Acc("2026-03-06", "COMMISSIONI/SPESE", "COMMISSIONE BONIFICO SAMPLE", "-2.00"),
    Acc("2026-03-07", "COMMISSIONI/SPESE", "IMPOSTA DI BOLLO SAMPLE", "-34.20"),
    coupon_acc("2026-03-10", "93.75"),
    Acc("2026-03-11", INCOME_CAUSALE, f"DIVIDENDO SAMPLE CORP {ISIN_B} DOS:00000/00000000", "12.00"),
    buy_acc("2026-03-12", "250.00"),
    Acc("2026-03-13", "CAUSALE NUOVA SAMPLE", "MOVIMENTO SAMPLE", "-9.00"),
    redeem_acc("2026-03-14", "150.00"),
    matured_acc("2026-03-15", "1000.00", name="BTP ALTRO 1/3/2026"),
    Acc("2026-03-16", "COMMISS./SPESE SU OPERAZ. TITOLI", "SPESE SAMPLE OPERAZIONE DOSSIER: 00000", "-3.00"),
]


@builder("parity")
def _parity(work: Work) -> Dict[str, List[Path]]:
    """Account rows with no securities counterpart at all: each is a standalone row. One unrelated securities row completes the set."""
    # Dated inside the days the account covers (03-02 .. 03-16), so it stays a row with no counterpart: before IP-1 it was dated 03-01, a day
    # no account file covers, which now makes it a no_account row imported on its own (an INTEREST the parity literals do not have).
    return set_of([work.sec([coupon_sec("2026-03-05", "8.00", name="UNRELATED SAMPLE BOND")])], [work.acc(PARITY_ACCOUNT_ROWS)])


@builder("maturity_derived")
def _maturity_derived(work: Work) -> Dict[str, List[Path]]:
    """A maturity with no position held by the other securities rows: 40160 at price 100.40, the nominal is derived (40000)."""
    row = Sec("2026-02-10", BOND_A, "TITOLI SCADUTI", "0", "40160.00")
    cells = _sec_cells(row)
    cells[4] = "100,40"  # the price column
    securities = _write_text(work.folder / "securities-priced.csv", [SECURITIES_CSV_HEADER, ";".join(cells)])
    return set_of([securities], [work.acc([matured_acc("2026-02-10", "40160.00")])])


# --- typed cells (point e): the XLSX as Excel writes it, numbers and dates are real cells ---------------------------------


TYPED_SECS = [coupon_sec("2026-02-05", "1234.56"), fund_buy_sec("2026-02-10", "2500.75")]
TYPED_ACCS = [salary_acc("2026-02-01", "4000.55"), coupon_acc("2026-02-05", "1234.56"), fund_buy_acc("2026-02-10", "2500.75")]


def _as_day(text: str) -> datetime:
    return datetime.combine(d(text), datetime.min.time())


def _typed_value(row_value: str, op: str) -> Optional[datetime]:
    return _as_day(op if row_value == SAME else row_value) if row_value else None


def write_securities_xlsx_typed(path: Path, rows: Sequence[Sec]) -> Path:
    """The securities XLSX with real date and number cells (the layout of ``write_securities_xlsx``)."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append([])
    sheet.append([])
    sheet.append([None] * 11 + ["Lista Movimenti Deposito Titoli"])
    sheet.append([])
    sheet.append([None, None, "Data operazione", "Nome", "Divisa", "Causale", "Prezzo", "Divisa prezzo", "Cambio", "Quantità", "Ctv in Eur", "Data Valuta"])
    for row in rows:
        sheet.append([None, None, _as_day(row.op), row.name, row.causale, row.causale, 0.0, row.currency, 1.0, float(Decimal(row.qty)), float(Decimal(row.ctv)), _typed_value(row.value, row.op)])
    sheet.append([None, None, None, "Totale operazioni", None, None, None, None, None, None, 0.0])
    workbook.save(path)
    return path


def write_account_xlsx_typed(path: Path, rows: Sequence[Acc], *, opening: str, date_from: str, date_to: str) -> Path:
    """The account XLSX with real cells, the testata included (the layout of ``write_account_xlsx``)."""
    closing = Decimal(opening) + sum((Decimal(row.amount) for row in rows), Decimal(0))
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Lista Movimenti Conto"])
    sheet.append(["Saldo Iniziale", None, float(Decimal(opening)), "Saldo Finale", None, float(closing)])
    sheet.append(["Data dal", None, _as_day(date_from), "Data al", None, _as_day(date_to)])
    sheet.append([])
    sheet.append(["Data Op.", "Data Val.", "Causale", "Descrizione", "Importo", "Divisa"])
    for row in rows:
        sheet.append([_as_day(row.op), _typed_value(row.value, row.op), row.causale, row.desc, float(Decimal(row.amount)), row.currency])
    sheet.append(["Totale Entrate/Uscite/Movimenti €", None, None, None, 0.0])
    workbook.save(path)
    return path


@builder("typed")
def _typed(work: Work) -> Dict[str, List[Path]]:
    securities = write_securities_xlsx_typed(work.folder / "securities-typed.xlsx", TYPED_SECS)
    account = write_account_xlsx_typed(work.folder / "account-typed.xlsx", TYPED_ACCS, opening="0", date_from="2026-02-01", date_to="2026-02-28")
    return set_of([securities], [account])


@builder("typed_twin")
def _typed_twin(work: Work) -> Dict[str, List[Path]]:
    """The same facts as the typed set, in CSV: the cells are text, written with the bank's thousands separators."""
    return set_of([work.sec(TYPED_SECS)], [work.acc(TYPED_ACCS)])


# --- reading a parse -----------------------------------------------------------------------------------------------------


def names_of(output: BRIMParseOutput) -> Dict[int, Optional[str]]:
    return {asset_id: info.extracted_name for asset_id, info in output.extracted_assets.items()}


def tx_tuples(output: BRIMParseOutput) -> List[Tuple[Any, ...]]:
    """``(type, date, quantity, cash, title)`` of every transaction, sorted (order is not what is pinned)."""
    names = names_of(output)
    found = [(tx.type.value, tx.date, tx.quantity, None if tx.cash is None else tx.cash.amount, None if tx.asset_id is None else names.get(tx.asset_id)) for tx in output.transactions]
    return sorted(found, key=lambda item: (item[1], item[0], item[4] or "", item[3] if item[3] is not None else Decimal(0)))


def expected(*items: Tuple[Any, ...]) -> List[Tuple[Any, ...]]:
    """Expected ``tx_tuples`` from ``(type, "YYYY-MM-DD", quantity, cash, title)``, sorted the same way."""
    found = [(kind, d(day), Decimal(quantity), None if cash is None else Decimal(cash), title) for kind, day, quantity, cash, title in items]
    return sorted(found, key=lambda item: (item[1], item[0], item[4] or "", item[3] if item[3] is not None else Decimal(0)))


def txs_of(output: BRIMParseOutput, **attrs: Any) -> List[Any]:
    """The transactions of a parse that match ``attrs``: ``type`` (its value text), ``date`` (ISO text) and ``title``."""
    names = names_of(output)
    found = []
    for tx in output.transactions:
        view = {"type": tx.type.value, "date": tx.date.isoformat(), "title": names.get(tx.asset_id)}
        if all(view[key] == value for key, value in attrs.items()):
            found.append(tx)
    return found


def one_tx(output: BRIMParseOutput, **attrs: Any) -> Any:
    found = txs_of(output, **attrs)
    assert len(found) == 1, f"{len(found)} transactions match {attrs}"
    return found[0]


def notice_codes(output: BRIMParseOutput) -> List[str]:
    return [notice.code for notice in output.warnings]


def checkpoint_at(output: BRIMParseOutput, as_of: str) -> Any:
    found = [checkpoint for checkpoint in output.checkpoints if checkpoint.as_of == d(as_of)]
    assert len(found) == 1, f"one checkpoint expected at {as_of}, got {[item.as_of.isoformat() for item in output.checkpoints]}"
    return found[0]


def cash_of(items: Sequence[Any]) -> Dict[str, Decimal]:
    return {item.currency: item.amount for item in items}


# --- reading a combined table ----------------------------------------------------------------------------------------------


def by_kind(records: Sequence[Dict[str, str]], *kinds: str) -> List[Dict[str, str]]:
    return [record for record in records if record["lf_row_kind"] in kinds]


def record_of(records: Sequence[Dict[str, str]], role: str, row: int) -> Dict[str, str]:
    """The one data row of the table that comes from line ``row`` of the (single) file of ``role``."""
    token = f"{role}:{row}"
    found = [record for record in by_kind(records, *DATA_KINDS) if token in record["lf_source"].split(" + ")]
    assert len(found) == 1, f"{len(found)} data rows come from {token}"
    return found[0]


def day_text(text: str) -> date:
    return datetime.strptime(text, "%d/%m/%Y").date()


def row_day(record: Dict[str, str]) -> Tuple[date, int]:
    """The day a table row is placed at, and 0 for a fact / 1 for a truth point of that day."""
    if record["lf_row_kind"] in TRUTH_KINDS:
        return d(record["lf_checkpoint"]), 1
    return day_text(record["securities:Data operazione"] or record["account:Data Op."]), 0


def truths(records: Sequence[Dict[str, str]], kind: str) -> List[Dict[str, str]]:
    return [record for record in records if record["lf_row_kind"] == kind]


# =============================================================================
# 1. THE PLUGIN'S CONTRACT: identity, roles, recognition, the refusal of an original
# =============================================================================


class TestPluginContract:
    """The plugin is a report-set plugin: 2.2.0, history tag, ``import`` policy, its two roles (the securities one required), sample sets."""

    def test_version_history_tag_and_policy(self):
        plugin = ca_plugin()
        assert plugin.plugin_version == "2.2.0"  # 2.0.0 the report set; 2.1.0 project 66 P2b, the linked charges; 2.2.0 the rows before the account export
        assert plugin.history_tag == "credit_agricole"
        assert plugin.pre_checkpoint_policy == "import"  # every row is imported, nothing is summarised before a checkpoint
        assert plugin.is_report_set_plugin is True

    def test_the_securities_role_is_required_and_the_account_role_is_not(self):
        """IP-3 (15/12/2026): a securities export alone is a set (``no_account`` rows, neutral cash); an account export alone is not."""
        roles = {role.code: role for role in ca_plugin().report_roles}
        assert [role.code for role in ca_plugin().report_roles][:2] == [ROLE_SECURITIES, ROLE_ACCOUNT]
        securities, account = roles[ROLE_SECURITIES], roles[ROLE_ACCOUNT]
        assert (securities.required, securities.multiple, sorted(securities.extensions)) == (True, True, [".csv", ".xlsx"])
        assert (account.required, account.multiple, sorted(account.extensions)) == (False, True, [".csv", ".xlsx"])
        assert (securities.must_cover, account.must_cover, account.max_history) == (None, ROLE_SECURITIES, "P2Y")

    def test_the_sample_sets_are_synthetic_sets_of_the_two_roles(self):
        """Every set holds securities; the account role is there too, except in the securities-alone set (IP-3, checked below)."""
        sample_sets = ca_plugin().test_sample_sets
        assert sample_sets, "a report-set plugin declares its sample sets"
        for sample_set in sample_sets:
            assert {ROLE_SECURITIES} <= set(sample_set) <= {ROLE_SECURITIES, ROLE_ACCOUNT}
            for role, names in sample_set.items():
                assert names, f"a sample set has no {role} file"
                for name in names:
                    assert (SAMPLE_DIR / name).is_file(), f"{name} is not in sample_reports/"
                    assert ca_plugin().detect_role(SAMPLE_DIR / name) == role


class TestRecognition:
    """``detect_role``, ``can_parse``, ``describe_member`` and ``describe_set`` are the analysis of the set, exposed by the plugin."""

    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_detect_role_of_the_two_exports(self, work, kind):
        plugin = ca_plugin()
        assert plugin.detect_role(work.sec([coupon_sec("2026-02-05", "93.75")], kind)) == ROLE_SECURITIES
        assert plugin.detect_role(work.acc([pos_acc("2026-02-05", "-1.00")], kind)) == ROLE_ACCOUNT

    def test_a_combined_file_an_unrelated_file_and_a_binary_file_have_no_role(self, work, tmp_path_factory):
        plugin = ca_plugin()
        combined = run_of("full", tmp_path_factory).path
        assert plugin.detect_role(combined) is None
        assert plugin.detect_role(work.text("other.csv", ["a;b;c", "1;2;3"])) is None
        binary = work.folder / "garbage.xlsx"
        binary.write_bytes(b"\x00\x01\x02 not a workbook")
        assert plugin.detect_role(binary) is None

    def test_can_parse_the_exports_and_the_combined_file_and_nothing_else(self, work, tmp_path_factory):
        plugin = ca_plugin()
        binary = work.folder / "garbage.xlsx"
        binary.write_bytes(b"\x00\x01\x02 not a workbook")
        for kind in ("csv", "xlsx"):
            assert plugin.can_parse(work.sec([coupon_sec("2026-02-05", "93.75")], kind)) is True
            assert plugin.can_parse(work.acc([pos_acc("2026-02-05", "-1.00")], kind)) is True  # so that the wizard can say "the set is needed"
        assert plugin.can_parse(run_of("full", tmp_path_factory).path) is True
        assert plugin.can_parse(work.text("other.csv", ["a;b;c", "1;2;3"])) is False
        assert plugin.can_parse(work.text("notes.txt", [SECURITIES_CSV_HEADER])) is False
        assert plugin.can_parse(binary) is False
        assert plugin.can_parse(work.folder / "missing.csv") is False

    def test_describe_member_is_the_analysis_of_the_member(self, work):
        plugin = ca_plugin()
        securities = work.sec([coupon_sec("2026-02-05", "93.75"), buy_sec("2026-02-09", "250.00")], "xlsx")
        account = account_xlsx(work, [salary_acc("2026-02-01", "100.00")], opening="0", date_from="2026-02-01", date_to="2026-02-28")
        for path, role, rows in ((securities, ROLE_SECURITIES, 2), (account, ROLE_ACCOUNT, 1)):
            summary = plugin.describe_member(path)
            assert (summary.role, summary.rows) == (role, rows)
            assert summary == describe_member(path)

    def test_describe_set_is_the_analysis_of_the_set(self, tmp_path_factory):
        members = run_of("hole", tmp_path_factory).members
        shape = ca_plugin().describe_set(members)
        assert shape == describe_set(members)
        assert [(gap.start, gap.end) for gap in shape.gaps] == [(d("2026-02-01"), d("2026-02-28"))]


class TestAnOriginalIsNeverImportedAlone:
    """An export is imported through the combined file only: the original is refused with the role that is missing."""

    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_a_securities_export_is_refused_but_names_no_missing_role(self, work, kind):
        """IP-3: the securities export alone is a valid set, so the original still raises (a member is never imported outside its set)
        but nothing is missing: the error asks for the set to be imported, not for another export."""
        with pytest.raises(BRIMSetRequiredError) as raised:
            ca_plugin().parse(work.sec([coupon_sec("2026-02-05", "93.75")], kind), broker_id=BROKER_ID)
        assert raised.value.missing_roles == []

    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_an_account_export_asks_for_the_securities(self, work, kind):
        with pytest.raises(BRIMSetRequiredError) as raised:
            ca_plugin().parse(work.acc([pos_acc("2026-02-05", "-1.00")], kind), broker_id=BROKER_ID)
        assert raised.value.missing_roles == [ROLE_SECURITIES]

    def test_guard_a_csv_that_is_neither_an_original_nor_a_combined_file_is_a_parse_error(self, work):
        """Guard: green with the 1.5.0 plugin too (it refused an unknown header), and it must stay so."""
        with pytest.raises(BRIMParseError) as raised:
            ca_plugin().parse(work.text("other.csv", ["a;b;c", "1;2;3"]), broker_id=BROKER_ID)
        assert not isinstance(raised.value, BRIMSetRequiredError)


# =============================================================================
# 2. THE COMBINED TABLE (``combine``)
# =============================================================================


class TestCombinedTable:
    """Columns, one row per fact, kinds, reasons, order, privacy, purity."""

    def test_the_columns_and_their_order(self, tmp_path_factory):
        assert run_of("full", tmp_path_factory).table.headers == COMBINED_HEADERS

    def test_one_row_per_fact_and_the_kind_of_each(self, tmp_path_factory):
        records = run_of("full", tmp_path_factory).records
        assert Counter(record["lf_row_kind"] for record in records) == {"pair": 6, "standalone": 4, "excluded": 1, "truth_cash": 1, "truth_position": 1, "verification": 2}

    def test_each_row_of_each_file_is_in_the_table_exactly_once(self, tmp_path_factory):
        run = run_of("full", tmp_path_factory)
        wanted = [f"{ROLE_SECURITIES}:{row.row}" for row in read_securities(run.members[ROLE_SECURITIES][0]).rows]
        wanted += [f"{ROLE_ACCOUNT}:{row.row}" for row in read_account(run.members[ROLE_ACCOUNT][0]).rows]
        seen: List[str] = []
        for record in by_kind(run.records, *DATA_KINDS):
            tokens = record["lf_source"].split(" + ")
            assert all(SOURCE_TOKEN_RE.match(token) for token in tokens), record["lf_source"]
            seen += tokens
        assert sorted(seen) == sorted(wanted)

    def test_a_pair_is_one_row_with_both_halves(self, tmp_path_factory):
        run = run_of("full", tmp_path_factory)
        pairs = by_kind(run.records, "pair")
        coupon = next(record for record in pairs if record["securities:Data operazione"] == "05/02/2026")
        assert len(coupon["lf_source"].split(" + ")) == 2
        assert coupon["securities:Nome"] == BOND_A
        assert coupon["account:Descrizione"].startswith("CEDOLA:")
        assert (coupon["securities:Controvalore"], coupon["account:Importo"]) == ("93,75", "93,75")
        assert coupon["lf_zone"] == "window"
        assert all(record["securities:Nome"] and record["account:Descrizione"] for record in pairs)

    def test_the_collocamento_pair_keeps_its_two_dates(self, tmp_path_factory):
        """The order is on 02-10 (securities), the bank books it on 02-18 (account): both are in the row."""
        record = next(record for record in by_kind(run_of("full", tmp_path_factory).records, "pair") if record["securities:Nome"] == NEW_BOND)
        assert (record["securities:Data operazione"], record["securities:Data valuta"], record["account:Data Op."]) == ("10/02/2026", "18/02/2026", "18/02/2026")

    def test_a_row_of_one_export_only_has_empty_cells_for_the_other(self, tmp_path_factory):
        records = run_of("full", tmp_path_factory).records
        for record in by_kind(records, "standalone", "excluded"):
            halves = [bool(record[f"securities:{SECURITIES_COLUMNS[0]}"]), bool(record[f"account:{ACCOUNT_COLUMNS[0]}"])]
            assert sorted(halves) == [False, True], record["lf_source"]

    def test_the_standalone_and_excluded_rows_and_their_reason(self, tmp_path_factory):
        run = run_of("full", tmp_path_factory)
        by_day = {record["securities:Data operazione"] or record["account:Data Op."]: record for record in by_kind(run.records, "standalone", "excluded")}
        assert by_day["25/01/2026"]["lf_row_kind"] == "standalone"  # the transfer from another dossier
        assert (by_day["25/01/2026"]["lf_zone"], by_day["25/01/2026"]["lf_reason"]) == ("before", "")
        assert (by_day["01/02/2026"]["lf_row_kind"], by_day["01/02/2026"]["lf_reason"]) == ("standalone", "")  # the salary
        assert (by_day["15/02/2026"]["lf_row_kind"], by_day["15/02/2026"]["lf_reason"]) == ("excluded", "no_counterpart")  # the lonely coupon
        assert (by_day["27/02/2026"]["lf_row_kind"], by_day["27/02/2026"]["lf_reason"]) == ("standalone", "")  # the coupon of the account alone

    def test_every_reason_a_row_is_left_out(self, tmp_path_factory):
        run = run_of("excluded", tmp_path_factory)
        securities = {row.name: row for row in read_securities(run.members[ROLE_SECURITIES][0]).rows}
        account = {row.description: row for row in read_account(run.members[ROLE_ACCOUNT][0]).rows}
        got = {
            "EARLY BOND 1/1/2030": record_of(run.records, ROLE_SECURITIES, securities["EARLY BOND 1/1/2030"].row),
            "NO CTV BOND 1/1/2030": record_of(run.records, ROLE_SECURITIES, securities["NO CTV BOND 1/1/2030"].row),
            "LATE BOND 1/1/2030": record_of(run.records, ROLE_SECURITIES, securities["LATE BOND 1/1/2030"].row),
            "MIDDLE BOND 1/1/2030": record_of(run.records, ROLE_SECURITIES, securities["MIDDLE BOND 1/1/2030"].row),
            "ODD ROW SAMPLE": record_of(run.records, ROLE_SECURITIES, securities["ODD ROW SAMPLE"].row),
            "POS CARTA 00000000 b": record_of(run.records, ROLE_ACCOUNT, account["POS CARTA 00000000 b"].row),
        }
        assert {name: (record["lf_row_kind"], record["lf_reason"]) for name, record in got.items()} == {
            "EARLY BOND 1/1/2030": ("standalone", "no_account"),
            "NO CTV BOND 1/1/2030": ("excluded", "outside_cash_coverage"),
            "LATE BOND 1/1/2030": ("excluded", "not_yet_settled"),
            "MIDDLE BOND 1/1/2030": ("excluded", "no_counterpart"),
            "ODD ROW SAMPLE": ("excluded", "unknown_type"),
            "POS CARTA 00000000 b": ("excluded", "invalid"),
        }

    def test_a_securities_row_inside_a_hole_is_standalone_in_gap(self, tmp_path_factory):
        run = run_of("hole_securities", tmp_path_factory)
        rows = {row.op: row for row in read_securities(run.members[ROLE_SECURITIES][0]).rows}
        for day in ("2026-02-10", "2026-02-12"):
            record = record_of(run.records, ROLE_SECURITIES, rows[d(day)].row)
            assert (record["lf_row_kind"], record["lf_reason"], record["lf_zone"]) == ("standalone", "in_gap", "gap"), day

    def test_the_table_is_ordered_by_operation_date_and_a_days_truth_points_come_after_its_facts(self, tmp_path_factory):
        keys = [row_day(record) for record in run_of("full", tmp_path_factory).records]
        assert keys == sorted(keys)

    def test_the_cash_truth_points(self, tmp_path_factory):
        records = run_of("full", tmp_path_factory).records
        (opening,) = truths(records, "truth_cash")
        assert (opening["lf_checkpoint"], opening["lf_zone"], opening["lf_currency"], Decimal(opening["lf_value"])) == ("2026-01-31", "before", "EUR", Decimal("0"))
        # the securities export states 4.443,75 on 02-15; the 2000.00 purchase ordered on 02-10 is booked on 02-18: it is in flight
        assert {record["lf_checkpoint"]: Decimal(record["lf_value"]) for record in truths(records, "verification")} == {"2026-02-15": Decimal("2443.75"), "2026-02-28": Decimal("43115.13")}

    def test_the_opening_position_is_what_the_transfer_proves(self, tmp_path_factory):
        (position,) = truths(run_of("full", tmp_path_factory).records, "truth_position")
        assert (position["lf_checkpoint"], position["lf_proof"], Decimal(position["lf_value"])) == ("2026-01-31", "exact:transfer_in", Decimal("40000"))

    def test_a_pair_that_straddles_the_opening_is_in_flight_at_the_opening(self, tmp_path_factory):
        """Ordered on 01-29, booked on 02-02: at the end of the day of the order the ledger holds it and the bank does not. IP-9: the
        opening is dated at that day (01-29), not on the statement's (01-31)."""
        (opening,) = truths(run_of("straddle", tmp_path_factory).records, "truth_cash")
        assert (opening["lf_checkpoint"], Decimal(opening["lf_value"])) == ("2026-01-29", Decimal("-250.00"))

    def test_a_hole_is_closed_by_a_cash_truth_at_its_end_and_a_covered_stretch_is_not(self, tmp_path_factory):
        hole = truths(run_of("hole", tmp_path_factory).records, "truth_cash")
        assert [(record["lf_checkpoint"], record["lf_zone"], Decimal(record["lf_value"])) for record in hole] == [("2025-12-31", "before", Decimal("0")), ("2026-02-28", "gap", Decimal("1500.00"))]
        filled = truths(run_of("hole_filled", tmp_path_factory).records, "truth_cash")
        assert [record["lf_checkpoint"] for record in filled] == ["2025-12-31"]

    def test_the_summary_is_json_and_states_the_balance_chain(self, tmp_path_factory):
        summary = run_of("full", tmp_path_factory).table.summary
        assert "balance_chain" in summary
        assert isinstance(json.dumps(summary), str)

    def test_combine_is_a_pure_function_of_the_members(self, tmp_path_factory):
        run = run_of("full", tmp_path_factory)
        again = ca_plugin().combine(run.members)
        assert (again.headers, again.rows, again.summary) == (run.table.headers, run.table.rows, run.table.summary)

    def test_the_combined_file_never_holds_a_dossier_a_support_account_or_an_owner(self, tmp_path_factory):
        text = run_of("full", tmp_path_factory).path.read_text(encoding="utf-8-sig")
        for secret in ("1234500001", "9876500002", "ROSSI MARIO"):  # the testata of the securities XLSX
            assert secret not in text


# =============================================================================
# 3. THE CELLS ARE REWRITABLE (point e)
# =============================================================================


class TestRewritableCells:
    """An XLSX with real number and date cells gives a combined file that reads back to the same figures."""

    def test_the_cells_of_a_typed_xlsx_are_written_the_way_the_combined_file_reads_them(self, tmp_path_factory):
        records = by_kind(run_of("typed", tmp_path_factory).records, *DATA_KINDS)
        assert len(records) == 3  # the coupon pair, the fund pair and the salary
        for record in records:
            for column in ("securities:Data operazione", "securities:Data valuta", "account:Data Op.", "account:Data Val."):
                assert record[column] == "" or ITALIAN_DATE_RE.match(record[column]), (column, record[column])
            for column in ("securities:Controvalore", "account:Importo"):
                assert record[column] == "" or ITALIAN_MONEY_RE.match(record[column]), (column, record[column])
            assert record["securities:Quantità"] == "" or PLAIN_QUANTITY_RE.match(record["securities:Quantità"]), record["securities:Quantità"]

    def test_the_figures_are_the_ones_of_the_cells(self, tmp_path_factory):
        pairs = {record["securities:Nome"]: record for record in by_kind(run_of("typed", tmp_path_factory).records, "pair")}
        coupon, fund = pairs[BOND_A], pairs[FUND_X]
        assert (coupon["securities:Data operazione"], coupon["securities:Controvalore"], coupon["account:Importo"]) == ("05/02/2026", "1234,56", "1234,56")
        assert (fund["securities:Data operazione"], fund["securities:Quantità"], fund["securities:Controvalore"], fund["account:Importo"]) == ("10/02/2026", "1867.178", "2500,75", "-2500,75")

    def test_the_combined_file_of_a_typed_xlsx_is_parsed_to_the_same_transactions(self, tmp_path_factory):
        output = run_of("typed", tmp_path_factory).output
        assert tx_tuples(output) == expected(
            ("DEPOSIT", "2026-02-01", "0", "4000.55", None),
            ("INTEREST", "2026-02-05", "0", "1265.81", BOND_A),
            ("TAX", "2026-02-05", "0", "-31.25", BOND_A),
            ("BUY", "2026-02-10", "1867.178", "-2500.75", FUND_X),
        )
        assert cash_of(checkpoint_at(output, "2026-01-31").cash) == {"EUR": Decimal("0")}
        assert [(item.as_of, cash_of(item.cash)) for item in output.verifications] == [(d("2026-02-28"), {"EUR": Decimal("2734.36")})]

    def test_the_same_facts_in_csv_make_the_same_transactions(self, tmp_path_factory):
        assert tx_tuples(run_of("typed_twin", tmp_path_factory).output) == tx_tuples(run_of("typed", tmp_path_factory).output)

    def test_the_combined_file_reads_back_to_the_table_it_was_written_from(self, tmp_path_factory):
        run = run_of("typed", tmp_path_factory)
        with run.path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle, delimiter=";"))
        assert rows == [run.table.headers, *run.table.rows]


# =============================================================================
# 4. THE PARSE OF THE COMBINED FILE (``parse``)
# =============================================================================


class TestParseOfTheCombinedFile:
    """What each row of the full set becomes."""

    def test_the_transactions(self, tmp_path_factory):
        assert tx_tuples(run_of("full", tmp_path_factory).output) == expected(
            ("ADJUSTMENT", "2026-01-25", "40000", None, BOND_A),
            ("DEPOSIT", "2026-02-01", "0", "5000.00", None),
            ("INTEREST", "2026-02-05", "0", "125.00", BOND_A),
            ("TAX", "2026-02-05", "0", "-31.25", BOND_A),
            ("BUY", "2026-02-09", "5000", "-250.00", BOND_B),
            ("BUY", "2026-02-10", "2000", "-2000.00", NEW_BOND),
            ("BUY", "2026-02-12", "1867.178", "-400.00", FUND_X),
            ("SELL", "2026-02-20", "-100", "150.00", FUND_R_SEC),
            ("WITHDRAWAL", "2026-02-22", "0", "-25.50", None),
            ("SELL", "2026-02-25", "-40000", "40000.00", BOND_A),
            ("INTEREST", "2026-02-25", "0", "500.00", BOND_A),
            ("INTEREST", "2026-02-27", "0", "62.50", BOND_A),
            ("TAX", "2026-02-27", "0", "-15.62", BOND_A),
        )

    def test_a_coupon_pair_is_the_gross_interest_and_its_withholding(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        interest = one_tx(output, type="INTEREST", date="2026-02-05")
        tax = one_tx(output, type="TAX", date="2026-02-05")
        assert (interest.tags, interest.description, interest.quantity) == (["import", "credit_agricole"], f"CEDOLA: {BOND_A}", 0)
        assert "withholding_tax" in tax.tags
        assert interest.cash.amount + tax.cash.amount == Decimal("93.75")  # what the bank credited

    def test_a_purchase_has_no_deposit_before_it(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        deposits = txs_of(output, type="DEPOSIT")
        assert [(tx.date, tx.cash.amount) for tx in deposits] == [(d("2026-02-01"), Decimal("5000.00"))]  # the salary and nothing else

    def test_a_maturity_with_a_premium_is_a_par_sale_and_the_premium(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        assert "maturity_premium" in one_tx(output, type="INTEREST", date="2026-02-25").tags
        assert "maturity_premium" not in one_tx(output, type="SELL", date="2026-02-25").tags

    def test_a_maturity_with_no_position_derives_its_nominal_and_asks_to_verify(self, tmp_path_factory):
        output = run_of("maturity_derived", tmp_path_factory).output
        assert tx_tuples(output) == expected(("SELL", "2026-02-10", "-40000", "40000.00", BOND_A), ("INTEREST", "2026-02-10", "0", "160.00", BOND_A))
        sale = one_tx(output, type="SELL")
        todos = [todo for todo in output.field_todos if output.transactions[todo.tx_index] is sale]
        assert [(todo.reason_code, todo.field, todo.severity) for todo in todos] == [("derived_quantity", "quantity", "warning")]

    def test_a_transfer_from_another_dossier_is_an_adjustment_and_a_notice(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        transfer = one_tx(output, type="ADJUSTMENT")
        assert transfer.cash is None
        assert transfer.description.startswith("[GIRO ALTRO DOSSIER — successione / transfer-in]")
        notice = next(notice for notice in output.warnings if notice.code == "ca_succession_transfer_in")
        assert notice.severity == "info"

    def test_one_title_is_one_asset_and_the_isin_of_a_pair_links_the_coupon_of_the_account_alone(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        names = names_of(output)
        bond_a = {tx.asset_id for tx in output.transactions if names.get(tx.asset_id) == BOND_A}
        assert len(bond_a) == 1 and None not in bond_a
        assert one_tx(output, type="INTEREST", date="2026-02-27").asset_id in bond_a  # the account coupon, written with the short name
        assert sorted(name for name in names.values() if name in (BOND_A, BOND_B, NEW_BOND, FUND_X, FUND_R_SEC)) == sorted([BOND_A, BOND_B, NEW_BOND, FUND_X, FUND_R_SEC])
        assert all(asset_id is None or is_fake_asset_id(asset_id) for asset_id in (tx.asset_id for tx in output.transactions))

    def test_nothing_is_invented_and_nothing_is_rejected(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        assert output.validation_issues == []
        assert all(tx.broker_id == BROKER_ID for tx in output.transactions)

    def test_the_excluded_row_imports_nothing_and_has_a_notice(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        assert not [tx for tx in output.transactions if tx.cash is not None and tx.cash.amount == Decimal("77.00")]
        assert any("no_counterpart" in code for code in notice_codes(output))

    def test_every_reason_a_row_is_left_out_has_a_notice_and_no_transaction(self, tmp_path_factory):
        output = run_of("excluded", tmp_path_factory).output
        # IP-1: the early coupon (no_account) is the one row left out of the list that is imported: its own cash, no neutral leg (a coupon has none).
        assert tx_tuples(output) == expected(("INTEREST", "2026-01-05", "0", "8.00", "EARLY BOND 1/1/2030"), ("WITHDRAWAL", "2026-02-10", "0", "-1.00", None), ("WITHDRAWAL", "2026-02-20", "0", "-2.00", None))
        codes = " ".join(notice_codes(output))
        # a notice per reason; its code is the plugin's choice (``excluded_<reason>``, or its own name for an unknown causale and an unreadable amount)
        for reason in ("outside_cash_coverage", "not_yet_settled", "no_counterpart", "unknown", "invalid"):
            assert reason in codes, reason

    def test_the_opening_checkpoint_and_the_verifications(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        opening = checkpoint_at(output, "2026-01-31")
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [d("2026-01-31")]
        assert (opening.kind, cash_of(opening.cash)) == ("opening", {"EUR": Decimal("0")})
        names = names_of(output)
        assert {names[position.asset_id]: (position.quantity, position.exactness) for position in opening.positions} == {BOND_A: (Decimal("40000"), "exact")}
        assert opening.absorbed.count == 0  # with the policy import nothing is summarised
        assert opening.absorbed.opening_cash == []
        assert [(item.as_of, cash_of(item.cash)) for item in output.verifications] == [(d("2026-02-15"), {"EUR": Decimal("2443.75")}), (d("2026-02-28"), {"EUR": Decimal("43115.13")})]

    def test_a_hole_is_a_gap_checkpoint_at_its_end(self, tmp_path_factory):
        output = run_of("hole", tmp_path_factory).output
        assert [(checkpoint.as_of, checkpoint.kind, cash_of(checkpoint.cash)) for checkpoint in output.checkpoints] == [
            (d("2025-12-31"), "opening", {"EUR": Decimal("0")}),
            (d("2026-02-28"), "gap", {"EUR": Decimal("1500.00")}),
        ]
        assert [(item.as_of, cash_of(item.cash)) for item in output.verifications] == [(d("2026-01-31"), {"EUR": Decimal("1093.75")}), (d("2026-03-31"), {"EUR": Decimal("1450.00")})]

    def test_a_securities_row_inside_a_hole_brings_its_cash_and_no_counter_leg(self, tmp_path_factory):
        output = run_of("hole_securities", tmp_path_factory).output
        assert tx_tuples(output) == expected(
            ("DEPOSIT", "2026-01-01", "0", "1000.00", None),
            ("INTEREST", "2026-01-10", "0", "125.00", BOND_A),
            ("TAX", "2026-01-10", "0", "-31.25", BOND_A),
            ("INTEREST", "2026-02-10", "0", "62.50", BOND_A),
            ("BUY", "2026-02-12", "5000", "-100.00", BOND_B),
            ("WITHDRAWAL", "2026-03-05", "0", "-50.00", None),
        )

    def test_a_combined_file_keeps_its_parse_after_a_rewrite_of_its_cells(self, tmp_path_factory):
        """The parse reads the file, not the table: the file written by the core and read back gives the same transactions."""
        run = run_of("full", tmp_path_factory)
        assert tx_tuples(ca_plugin().parse(run.path, broker_id=BROKER_ID)) == tx_tuples(run.output)


class TestNoAutoCash:
    """Point d: the cash of a fact is the account's, so the securities side never adds a counter leg.

    That holds for a pair and for a row inside a hole of the account (``in_gap``): their cash is real, the account or the securities row
    states it, and nothing balances it. The one exception, since IP-1 (15/12/2026), is a ``no_account`` row, a row with no account export
    at all: it is imported with its own cash and the parse adds the neutral leg (``Cassa neutra``, tag ``no_account_cover``) so that the
    cash never goes below zero. ``test_a_no_account_row_is_the_one_exception`` pins it; the sets below hold none.
    """

    def test_a_coupon_is_one_interest_whatever_the_number_of_its_rows(self, tmp_path_factory):
        output = run_of("coupons", tmp_path_factory).output
        assert len(txs_of(output, type="INTEREST")) == 4  # three coupons in both exports and one in the account alone
        assert len(txs_of(output, type="TAX")) == 4
        assert len(output.transactions) == 8

    def test_no_transaction_is_an_auto_cash_leg(self, tmp_path_factory):
        for name in ("coupons", "full", "hole_securities"):
            output = run_of(name, tmp_path_factory).output
            assert not [tx for tx in output.transactions if "auto_cash" in (tx.tags or [])], name
            assert not [tx for tx in output.transactions if (tx.description or "").startswith("Auto cash")], name

    def test_a_no_account_row_is_the_one_exception(self, tmp_path_factory):
        """IP-1. Every set above has pairs and rows in a hole only, and no neutral leg; the set whose rows have no account export has them,
        and each leg belongs to a ``no_account`` row (a purchase, a redemption or a maturity: five legs for the six rows of the kinds set)."""
        for name in ("coupons", "full", "hole_securities"):
            output = run_of(name, tmp_path_factory).output
            assert not [tx for tx in output.transactions if (tx.description or "").startswith("Cassa neutra")], name
            assert not [tx for tx in output.transactions if NO_ACCOUNT_TAG in (tx.tags or [])], name
        legs = [tx for tx in run_of("no_account_kinds", tmp_path_factory).output.transactions if (tx.description or "").startswith("Cassa neutra")]
        assert len(legs) == 5
        assert all(NO_ACCOUNT_TAG in (tx.tags or []) for tx in legs)

    def test_the_coupons_cash_and_titles(self, tmp_path_factory):
        output = run_of("coupons", tmp_path_factory).output
        assert tx_tuples(output) == expected(
            ("INTEREST", "2026-02-03", "0", "125.00", BOND_A),
            ("TAX", "2026-02-03", "0", "-31.25", BOND_A),
            ("INTEREST", "2026-02-10", "0", "66.67", BOND_A),
            ("TAX", "2026-02-10", "0", "-16.67", BOND_A),
            ("INTEREST", "2026-02-17", "0", "16.67", BOND_B),
            ("TAX", "2026-02-17", "0", "-4.17", BOND_B),
            ("INTEREST", "2026-02-24", "0", "26.67", BOND_A),
            ("TAX", "2026-02-24", "0", "-6.67", BOND_A),
        )

    def test_the_two_titles_are_two_assets(self, tmp_path_factory):
        output = run_of("coupons", tmp_path_factory).output
        names = names_of(output)
        ids = {title: {tx.asset_id for tx in output.transactions if names.get(tx.asset_id) == title} for title in (BOND_A, BOND_B)}
        assert all(len(found) == 1 for found in ids.values())
        assert ids[BOND_A] != ids[BOND_B]
        assert one_tx(output, type="INTEREST", date="2026-02-24").asset_id in ids[BOND_A]  # the account-only coupon, by its ISIN


class TestOperationDates:
    """Point c: a transaction is recorded on the day it was made (the operation date), never on the value date."""

    def test_the_collocamento_is_on_the_day_of_the_order_not_the_value_date(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        order = one_tx(output, type="BUY", title=NEW_BOND)
        assert order.date == d("2026-02-10")  # ordered eight days before the value date

    def test_a_payment_is_on_its_operation_date_not_on_its_value_date(self, tmp_path_factory):
        assert one_tx(run_of("full", tmp_path_factory).output, type="WITHDRAWAL").date == d("2026-02-22")  # the value date is 02-24

    def test_no_transaction_of_the_set_is_dated_on_a_value_date_that_is_not_an_operation_date(self, tmp_path_factory):
        run = run_of("full", tmp_path_factory)
        securities = read_securities(run.members[ROLE_SECURITIES][0]).rows
        account = read_account(run.members[ROLE_ACCOUNT][0]).rows
        operation_days = {row.op for row in [*securities, *account]}
        value_only = {row.value for row in [*securities, *account] if row.value is not None} - operation_days
        assert value_only, "premise: the set has value dates that are nobody's operation date"
        tx_days = {tx.date for tx in run.output.transactions}
        assert not (tx_days & value_only)
        assert tx_days <= operation_days

    def test_a_table_row_is_placed_on_its_operation_date(self, tmp_path_factory):
        """The table is ordered by operation date, a pair by the securities one: the collocamento is between 02-09 and 02-12."""
        pairs = [record["securities:Data operazione"] for record in by_kind(run_of("full", tmp_path_factory).records, "pair")]
        assert [day_text(day) for day in pairs] == sorted(day_text(day) for day in pairs)
        assert pairs.index("10/02/2026") == pairs.index("09/02/2026") + 1


# =============================================================================
# 5. THE STANDALONE ACCOUNT ROWS ARE THE 1.5.0 ONES (proof 6)
# =============================================================================

#: ``(type, date, quantity, cash, title)`` of the standalone account rows of ``PARITY_ACCOUNT_ROWS``, as the 1.5.0 plugin made them.
PARITY_TRANSACTIONS = [
    ("DEPOSIT", "2026-03-02", "0", "1500.00", None),
    ("WITHDRAWAL", "2026-03-03", "0", "-25.50", None),
    ("FEE", "2026-03-04", "0", "-4.00", None),
    ("INTEREST", "2026-03-05", "0", "0.35", None),
    ("FEE", "2026-03-06", "0", "-2.00", None),
    ("TAX", "2026-03-07", "0", "-34.20", None),
    ("INTEREST", "2026-03-10", "0", "125.00", "BTP SAMPLE 1/12/2026"),
    ("TAX", "2026-03-10", "0", "-31.25", "BTP SAMPLE 1/12/2026"),
    ("DIVIDEND", "2026-03-11", "0", "12.00", "SAMPLE CORP"),
    ("WITHDRAWAL", "2026-03-12", "0", "-250.00", None),
    ("WITHDRAWAL", "2026-03-13", "0", "-9.00", None),
    ("DEPOSIT", "2026-03-14", "0", "150.00", None),
    ("FEE", "2026-03-16", "0", "-3.00", None),
]
PARITY_TAGS = {
    ("2026-03-02", "DEPOSIT"): ["import", "credit_agricole", "accredito_emolumenti"],
    ("2026-03-03", "WITHDRAWAL"): ["import", "credit_agricole", "pagamento_tramite_pos"],
    ("2026-03-04", "FEE"): ["import", "credit_agricole", "interessi_competenze"],
    ("2026-03-05", "INTEREST"): ["import", "credit_agricole", "interessi_competenze"],
    ("2026-03-06", "FEE"): ["import", "credit_agricole", "commissioni_spese"],
    ("2026-03-07", "TAX"): ["import", "credit_agricole", "commissioni_spese"],
    ("2026-03-10", "INTEREST"): ["import", "credit_agricole", "cedole_dividendi_premi_estratti"],
    ("2026-03-10", "TAX"): ["import", "credit_agricole", "cedole_dividendi_premi_estratti", "withholding_tax"],
    ("2026-03-11", "DIVIDEND"): ["import", "credit_agricole", "cedole_dividendi_premi_estratti"],
    ("2026-03-12", "WITHDRAWAL"): ["import", "credit_agricole", "compravendita_titoli_fondi_opzioni"],
    ("2026-03-13", "WITHDRAWAL"): ["import", "credit_agricole", "causale_nuova_sample"],
    ("2026-03-14", "DEPOSIT"): ["import", "credit_agricole", "giroconto_bonifico"],
    ("2026-03-16", "FEE"): ["import", "credit_agricole", "commiss_spese_su_operaz_titoli"],
}


class TestStandaloneAccountRowsKeepTheirTransactions:
    """Proof 6. The literals above are what the 1.5.0 plugin returned for the same rows (captured before the rewrite)."""

    def test_types_dates_cash_and_titles(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        rest = [item for item in tx_tuples(output) if item[0] != "SELL"]
        assert rest == expected(*PARITY_TRANSACTIONS)

    def test_tags_and_the_description_of_the_account_row(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        rows = {acc.op: acc for acc in PARITY_ACCOUNT_ROWS}
        for (day, kind), tags in PARITY_TAGS.items():
            tx = one_tx(output, type=kind, date=day)
            assert tx.tags == tags, (day, kind)
            if (day, kind) != ("2026-03-10", "TAX"):  # the withholding leg of a coupon prefixes its label
                assert tx.description == rows[day].desc, (day, kind)

    def test_a_coupon_without_a_pair_is_gross_interest_plus_tax_like_before(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        interest, tax = one_tx(output, type="INTEREST", date="2026-03-10"), one_tx(output, type="TAX", date="2026-03-10")
        assert interest.asset_id == tax.asset_id
        assert interest.description.startswith("CEDOLA:BTP SAMPLE 1/12/2026 IT0000000001")
        assert tax.description.startswith("[CEDOLE, DIVIDENDI, PREMI ESTRATTI — ritenuta]")

    def test_a_standalone_maturity_sells_the_nominal_it_derives(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        assert [item for item in tx_tuples(output) if item[0] == "SELL"] == expected(("SELL", "2026-03-15", "-1000", "1000.00", "BTP ALTRO 1/3/2026"))
        assert "account_maturity" in one_tx(output, type="SELL").tags

    def test_the_unresolved_trades_are_blockers_and_the_unallocated_charge_a_todo(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        found = {}
        for todo in output.field_todos:
            tx = output.transactions[todo.tx_index]
            found[(tx.date.isoformat(), tx.type.value)] = (todo.severity, todo.reason_code, todo.field, (todo.context or {}).get("reason"))
        assert found == {
            ("2026-03-12", "WITHDRAWAL"): ("blocker", "ca_account_trade_unresolved", "asset_id", "no_quantity"),
            ("2026-03-14", "DEPOSIT"): ("blocker", "ca_account_trade_unresolved", "asset_id", "fund_redemption"),
            ("2026-03-16", "FEE"): ("warning", "ca_account_charge_unallocated", "asset_id", None),
        }

    def test_an_unknown_causale_is_a_notice_that_names_it(self, tmp_path_factory):
        output = run_of("parity", tmp_path_factory).output
        notice = next(notice for notice in output.warnings if notice.code == "ca_unknown_causale")
        assert notice.severity == "info"
        assert notice.context["causali"] == ["CAUSALE NUOVA SAMPLE"]
        assert notice.context["row_count"] == 1


# =============================================================================
# 6. END TO END: combine -> parse -> apply_history -> compute_gap_fix (proofs 1-4)
# =============================================================================


@dataclass
class FirstImport:
    """A first import of a parse, run as the wizard runs it: the history, then the gap-fix, on a private in-memory database."""

    response: Any
    history_start: date
    kept: List[BRIMCheckpoint]
    selection: List[TXCreateItem]
    titles: Dict[str, int]


async def first_import(output: BRIMParseOutput, seeded: Sequence[Tuple[date, str]] = ()) -> FirstImport:
    """``apply_history`` on an empty history (or on the history of ``seeded``), then ``compute_gap_fix`` with every transaction dated
    on or after H0.

    ``seeded`` is ``(date, tags)`` of DEPOSITs of 2000.00 EUR the broker already holds, as an earlier import left them; with it the
    call is a LATER import (H0 comes from the database).

    The wizard hides what precedes H0 (the opening brings it) and resolves every fake asset to a real one: here the real ids
    are ``REAL_ASSET_BASE`` + the rank of the fake one. The database is private to the call and closed before it returns.
    """
    plugin = ca_plugin()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            if seeded:
                session.add(Broker(id=BROKER_ID, name="Seeded broker"))
                for day, tags in seeded:
                    session.add(Transaction(broker_id=BROKER_ID, type=TransactionType.DEPOSIT, date=day, amount=Decimal("2000.00"), currency="EUR", tags=tags))
                await session.commit()
            checkpoints, verifications, history_start = await brim_report_sets.apply_history(session, broker_id=BROKER_ID, plugin=plugin, output=output)
            assert history_start is not None, "premise: a first import has an H0"
            real = {fake: REAL_ASSET_BASE + index for index, fake in enumerate(sorted(output.extracted_assets))}
            selection = [tx.model_copy(update={"asset_id": real.get(tx.asset_id, tx.asset_id)}) for tx in output.transactions if tx.date >= history_start]
            resolved = [checkpoint.model_copy(update={"positions": [position.model_copy(update={"asset_id": real[position.asset_id]}) for position in checkpoint.positions]}) for checkpoint in checkpoints]
            request = BRIMGapFixRequest(broker_id=BROKER_ID, plugin_code=PLUGIN_CODE, checkpoints=resolved, verifications=verifications, selection=selection)
            response = await compute_gap_fix(session, request)
    finally:
        await engine.dispose()
    names = names_of(output)
    return FirstImport(response, history_start, list(checkpoints), selection, {names[fake]: real_id for fake, real_id in real.items()})


def gf_checkpoint(response: Any, as_of: str) -> Any:
    found = [result for result in response.checkpoints if result.as_of == d(as_of)]
    assert len(found) == 1, f"one gap-fix result expected at {as_of}, got {[result.as_of.isoformat() for result in response.checkpoints]}"
    return found[0]


def gf_verification(response: Any, as_of: str) -> Any:
    found = [result for result in response.verifications if result.as_of == d(as_of)]
    assert len(found) == 1, f"one verification expected at {as_of}, got {[result.as_of.isoformat() for result in response.verifications]}"
    return found[0]


def gf_cash(result: Any) -> Dict[str, Tuple[Decimal, Decimal, Decimal]]:
    """``{currency: (bank, librefolio, difference)}``."""
    return {row.currency: (row.bank, row.librefolio, row.difference) for row in result.cash}


def gf_positions(result: Any, titles: Dict[str, int]) -> Dict[str, Tuple[str, Decimal, Decimal, Decimal]]:
    by_id = {real_id: title for title, real_id in titles.items()}
    return {by_id[row.asset_id]: (row.exactness, row.bank, row.librefolio, row.difference) for row in result.positions}


def gf_proposals(result: Any) -> List[Tuple[str, Optional[Decimal], date]]:
    return sorted((item.type.value, None if item.cash is None else item.cash.amount, item.date) for item in result.proposals)


def money(value: str) -> Tuple[Decimal, Decimal, Decimal]:
    """A cash row that agrees: the bank's figure on both sides, no difference."""
    return Decimal(value), Decimal(value), Decimal(0)


class TestFirstImportEndToEnd:
    """The truth points of the plugin, against the ledger a first import builds from its transactions."""

    @pytest.mark.asyncio
    async def test_the_full_set_agrees_with_the_bank_at_the_opening_and_at_both_verifications(self, tmp_path_factory):
        """Proof 1, with the cash in flight of a collocamento between the opening and the end of the month.

        The account opens at 0 and the opening position (the transfer) is held by the ledger from its own date: nothing to
        correct. The securities export states 4.443,75 on 02-15, with 2000.00 ordered and not yet booked: the ledger, which
        records the order on 02-10, holds 2443.75, and so does the truth. The last balance closes the month to the cent."""
        flow = await first_import(run_of("full", tmp_path_factory).output)
        assert flow.history_start == d("2026-01-25")
        assert [checkpoint.as_of for checkpoint in flow.kept] == [d("2026-01-31")], "the opening is kept by apply_history"
        opening = gf_checkpoint(flow.response, "2026-01-31")
        assert (opening.kind, gf_cash(opening), gf_proposals(opening)) == ("opening", {"EUR": money("0")}, [])
        assert gf_positions(opening, flow.titles) == {BOND_A: ("exact", Decimal("40000"), Decimal("40000"), Decimal(0))}
        for day, value in (("2026-02-15", "2443.75"), ("2026-02-28", "43115.13")):
            verified = gf_verification(flow.response, day)
            assert (verified.ok, gf_cash(verified)) == (True, {"EUR": money(value)}), day

    @pytest.mark.asyncio
    async def test_the_opening_survives_apply_history_when_the_first_row_is_five_days_later(self, tmp_path_factory):
        """Proof 2. The account opens on 01-31 and its first row is 02-05: with the policy ``import`` H0 is the first
        transaction, and the opening must still be a checkpoint of the import (it compares the bank with the ledger on the eve
        of the history, and the ledger is empty then, as the bank's balance is 0)."""
        run = run_of("five_days", tmp_path_factory)
        assert [checkpoint.as_of for checkpoint in run.output.checkpoints] == [d("2026-01-31")], "premise: the plugin states the opening"
        assert min(tx.date for tx in run.output.transactions) == d("2026-02-05"), "premise: the first transaction is five days after it"
        flow = await first_import(run.output)
        assert [checkpoint.as_of for checkpoint in flow.kept] == [d("2026-01-31")], "CORE: apply_history dropped the opening that precedes H0 by more than a day; the plugin does state it"
        opening = gf_checkpoint(flow.response, "2026-01-31")
        assert (gf_cash(opening), gf_proposals(opening)) == ({"EUR": money("0")}, [])
        verified = gf_verification(flow.response, "2026-02-28")
        assert (verified.ok, gf_cash(verified)) == (True, {"EUR": money("1093.75")})

    @pytest.mark.asyncio
    async def test_a_pair_that_straddles_the_opening_leaves_no_difference(self, tmp_path_factory):
        """Proof 3. Ordered on 01-29 (securities), booked on 02-02 (account): on 01-31 the ledger holds the purchase and the
        bank does not, so the opening states the bank's balance plus the cash in flight, and the difference is 0."""
        run = run_of("straddle", tmp_path_factory)
        flow = await first_import(run.output)
        assert one_tx(run.output, type="BUY").date == d("2026-01-29"), "premise: the purchase is recorded on the day of the order"
        assert flow.history_start == d("2026-01-29")
        opening = gf_checkpoint(flow.response, "2026-01-29")  # IP-9: the opening is on the day of the order
        assert (gf_cash(opening), gf_proposals(opening)) == ({"EUR": money("-250.00")}, [])
        verified = gf_verification(flow.response, "2026-02-28")
        assert (verified.ok, gf_cash(verified)) == (True, {"EUR": money("750.00")})

    @pytest.mark.asyncio
    async def test_a_month_without_rows_is_one_cash_correction(self, tmp_path_factory):
        """Proof 4. January closes at 1093.75 and March opens at 1500.00, and no export covers February: 406.25 of cash the
        files do not show, proposed once, at the end of the hole. Everything else agrees with the bank."""
        flow = await first_import(run_of("hole", tmp_path_factory).output)
        gaps = [result for result in flow.response.checkpoints if result.kind == "gap"]
        assert [result.as_of for result in gaps] == [d("2026-02-28")]
        assert gf_cash(gaps[0]) == {"EUR": (Decimal("1500.00"), Decimal("1093.75"), Decimal("406.25"))}
        assert gf_proposals(gaps[0]) == [("DEPOSIT", Decimal("406.25"), d("2026-02-28"))]
        assert gf_proposals(gf_checkpoint(flow.response, "2025-12-31")) == []
        assert {verified.as_of: verified.ok for verified in flow.response.verifications} == {d("2026-01-31"): True, d("2026-03-31"): True}

    @pytest.mark.asyncio
    async def test_the_same_months_with_the_february_rows_need_no_correction(self, tmp_path_factory):
        flow = await first_import(run_of("hole_filled", tmp_path_factory).output)
        assert [result.as_of for result in flow.response.checkpoints if result.kind == "gap"] == []
        assert all(not result.proposals for result in flow.response.checkpoints)
        assert flow.response.verifications and all(verified.ok for verified in flow.response.verifications)
        assert d("2026-03-31") in {verified.as_of for verified in flow.response.verifications}

    @pytest.mark.asyncio
    async def test_securities_rows_inside_the_hole_leave_only_what_is_left_of_it(self, tmp_path_factory):
        """The coupon (+62.50) and the purchase (-100.00) of February are in the ledger, which holds 1093.75 + 62.50 - 100.00 =
        1056.25 at the end of the hole while the bank states 1500.00: the correction is 443.75, not the 406.25 of the bare hole."""
        flow = await first_import(run_of("hole_securities", tmp_path_factory).output)
        (gap,) = [result for result in flow.response.checkpoints if result.kind == "gap"]
        assert gf_cash(gap) == {"EUR": (Decimal("1500.00"), Decimal("1056.25"), Decimal("443.75"))}
        assert gf_proposals(gap) == [("DEPOSIT", Decimal("443.75"), d("2026-02-28"))]
        assert all(verified.ok for verified in flow.response.verifications)


class TestApplyHistoryKeepsTheOpening:
    """The core alone, with the policy ``import`` and no plugin of ours: does the opening survive a first row that is not the next day?

    Proof 2 asks it of the plugin's own output; this isolates the core, so that a red there is read as the core's."""

    @staticmethod
    def _output(first_row: str) -> BRIMParseOutput:
        return BRIMParseOutput(
            transactions=[TXCreateItem(broker_id=BROKER_ID, type=TransactionType.DEPOSIT, date=d(first_row), cash=Currency(code="EUR", amount=Decimal("1000.00")), tags=["import", "credit_agricole"])],
            checkpoints=[BRIMCheckpoint(as_of=d("2026-01-31"), kind="opening", cash=[BRIMTruthCash(currency="EUR", amount=Decimal("0"))])],
        )

    @staticmethod
    async def _kept(first_row: str) -> List[date]:
        plugin = SimpleNamespace(history_tag="credit_agricole", pre_checkpoint_policy="import")
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        try:
            async with engine.begin() as connection:
                await connection.run_sync(SQLModel.metadata.create_all)
            async with AsyncSession(engine, expire_on_commit=False) as session:
                kept, _verifications, _start = await brim_report_sets.apply_history(session, broker_id=BROKER_ID, plugin=plugin, output=TestApplyHistoryKeepsTheOpening._output(first_row))
        finally:
            await engine.dispose()
        return [checkpoint.as_of for checkpoint in kept]

    @pytest.mark.asyncio
    async def test_guard_an_opening_the_day_before_the_first_row_is_kept(self):
        """Guard, green today: the premise of the next test (the stub plugin is read as a plugin with the policy import)."""
        assert await self._kept("2026-02-01") == [d("2026-01-31")]

    @pytest.mark.asyncio
    async def test_an_opening_five_days_before_the_first_row_is_kept(self):
        assert await self._kept("2026-02-05") == [d("2026-01-31")]


# =============================================================================
# LINKED CHARGES (project 66, wave P2b) — a coupon's withholding, its detach fee, the capital gain of a sale
# =============================================================================
#
# P2 contract §2 and §5 (21/11/2026); decisions of 16/11, «Plugin per plugin» and «Crédit Agricole, sugli estratti veri». A
# charge is linked only when it has exactly ONE candidate parent, else it stays free:
#
# - the withholding a coupon spells out (``RITENUTA: …``) is booked from that coupon's row: it names that coupon (the pair
#   arm, ``_booking.book_movement``, and the account arm, ``_booking.book_account_row``);
# - «SPESE STACCO CEDOLA DEL <date> … TIT: <ISIN>» names the one coupon (INTEREST) of that ISIN dated <date>;
# - «ADDEBITO CAPITAL GAIN … DATA:<date>» names the one sale or redemption (SELL) of <date>; with no asset of its own it
#   takes the parent's (``_create_linked_charge``);
# - free: the commissions and accrued interest inside a trade (the file gives the total only: no charge is emitted, the
#   trade stays as it is), the account's own charges (stamp duty, management fee, canone), a match with zero or two candidates.
#
# Every date agrees in the invented rows: a coupon's operation date, its ``DATA :`` and the date its detach fee names. Which of
# them a coupon is matched on when they differ is not pinned here.
#
# RED before the code: the expected links of the samples and of the invented sets, and the version. Green before and after
# (guards): the structure, the snapshot comparison (taken at HEAD 595738c0c, plugin 2.0.0, on the sets as the tests combine
# them), the reimport over the previous version's rows, and the «free» cases — those pass today because nothing links; each
# has a twin one row away that must link.

CHARGE_CAUSALE = "COMMISS./SPESE SU OPERAZ. TITOLI"
OTHER_BOND_ACC, ISIN_C = "BTP OTHER 1/9/2030", "IT0000000003"
THIRD_BOND_ACC, ISIN_D = "BTP THIRD 1/3/2031", "IT0000000004"
COUPON_DAY, SALE_DAY = "2026-06-01", "2026-07-20"


def ca_key(kind: str, day: str, amount: str, identifier: Optional[str] = None) -> RowKey:
    """A row of a parse output named by what it is (``RowKey``), in EUR: the identifier is the ISIN the plugin extracted,
    None for no asset or a title known by name only."""
    return (kind, day, amount, "EUR", identifier)


def coupon_on(op: str, amount: str, *, name: str = BOND_A_ACC, isin: str = ISIN_A, ritenuta: str = "31,25") -> Acc:
    """An account coupon whose own ``DATA :`` is its operation date (``coupon_acc`` always writes 01/06/2026)."""
    desc = f"CEDOLA:{name} {isin} DOS:00000/00000000 NOMINALE: 40.000,00 TASSO: 1,25 ALIQ: 12,50 RITENUTA: {ritenuta} DATA : {dmy(op)} N.MOVIM: 1"
    return Acc(op, INCOME_CAUSALE, desc, amount)


def detach_fee_acc(op: str, coupon_day: str, *, isin: str = ISIN_A, amount: str = "-1.50") -> Acc:
    """«SPESE STACCO CEDOLA DEL <coupon_day> … TIT: <isin>», booked on ``op``."""
    return Acc(op, CHARGE_CAUSALE, f"SPESE STACCO CEDOLA DEL {dmy(coupon_day)} DOSSIER: 00000/00000000 TIT: {isin}", amount)


def capital_gain_acc(op: str, sale_day: str, *, amount: str = "-21.42") -> Acc:
    """«ADDEBITO CAPITAL GAIN … DATA:<sale_day>», booked on ``op``."""
    return Acc(op, CHARGE_CAUSALE, f"ADDEBITO CAPITAL GAIN (D.LGS 461/97) 0000000000000 DATA:{dmy(sale_day)}", amount)


def sell_acc(op: str, amount: str, *, name: str = OTHER_BOND_ACC) -> Acc:
    """A sale on the account; the plugin reads its quantity from a coupon of the same title (``coupon_on`` with ``name``)."""
    return Acc(op, TRADE_CAUSALE, f"NOTA INF. VEND. TIT:{name} DOSS:00000/00000000", amount)


def linked_parse(work: Work, accs: Sequence[Acc], secs: Sequence[Sec] = ()) -> BRIMParseOutput:
    """An account export (and a securities export when ``secs``) combined by the plugin, written by the core, parsed."""
    members: Dict[str, List[Path]] = {ROLE_ACCOUNT: [work.acc(accs)]}
    if secs:
        members[ROLE_SECURITIES] = [work.sec(secs)]
    plugin = ca_plugin()
    path = work.folder / f"combined-{work.count}.csv"
    write_combined_csv(path, plugin.combine(members))
    return plugin.parse(path, broker_id=BROKER_ID)


def parse_sample_set(sample: str, folder: Path) -> BRIMParseOutput:
    """A sample or a sample set (``a.csv+b.xlsx``) combined and parsed as the snapshot was (``sample_input``)."""
    plugin = ca_plugin()
    return plugin.parse(sample_input(plugin, sample, folder), broker_id=BROKER_ID)


def the_row(out: BRIMParseOutput, kind: str, day: str, amount: str) -> TXCreateItem:
    """The one row of ``kind`` on ``day`` for ``amount`` (presence barrier: exactly one)."""
    found = [tx for tx in out.transactions if tx.type.value == kind and tx.date.isoformat() == day and tx.cash is not None and tx.cash.amount == Decimal(amount)]
    assert len(found) == 1, f"presence barrier: {len(found)} {kind} rows on {day} for {amount}; output {[(tx.type.value, tx.date.isoformat(), tx.cash.amount if tx.cash else None) for tx in out.transactions]}"
    return found[0]


# The samples. The conti exports: one coupon of IT0000000001 on 01/06/2026 with its withholding and its detach fee; the
# capital gain names 21/05/2026, a day with a purchase and no sale (zero candidates); stamp duty, management fee, canone
# are the account's own.
_CONTI_LINKED = [
    (ca_key("TAX", "2026-06-01", "-31.25", ISIN_A), ca_key("INTEREST", "2026-06-01", "250.00", ISIN_A)),
    (ca_key("FEE", "2026-06-01", "-1.50", ISIN_A), ca_key("INTEREST", "2026-06-01", "250.00", ISIN_A)),
]
_CONTI_FREE = [ca_key("TAX", "2026-06-30", "-87.50"), ca_key("FEE", "2026-06-30", "-10.00"), ca_key("FEE", "2026-06-30", "-4.00"), ca_key("TAX", "2026-07-14", "-21.42")]

#: Per sample or sample set: (linked (charge, parent), free charges). Every FEE/TAX of the output is in one of the two.
CA_LINK_EXPECTATIONS: Dict[str, Tuple[List[Tuple[RowKey, RowKey]], List[RowKey]]] = {
    "credit_agricole-securities.csv+credit_agricole-account.xlsx": (
        [
            (ca_key("TAX", "2026-03-01", "-31.25", ISIN_A), ca_key("INTEREST", "2026-03-01", "250.00", ISIN_A)),  # a pair: the securities coupon and the account row
            (ca_key("TAX", "2026-03-22", "-14.29", ISIN_B), ca_key("INTEREST", "2026-03-22", "114.29", ISIN_B)),  # the account coupon alone
        ],
        [],
    ),
    "credit_agricole-gap-securities.xlsx+credit_agricole-gap-account-1.xlsx+credit_agricole-gap-account-2.xlsx": (
        [
            (ca_key("TAX", "2026-05-12", "-31.25", ISIN_A), ca_key("INTEREST", "2026-05-12", "250.00", ISIN_A)),
            (ca_key("TAX", "2026-08-12", "-31.25", ISIN_A), ca_key("INTEREST", "2026-08-12", "250.00", ISIN_A)),
        ],
        [],  # the coupon of 10/07/2026 is in the hole: booked from the securities row, with no withholding to say
    ),
    "credit_agricole-conti.csv": (_CONTI_LINKED, _CONTI_FREE),
    "credit_agricole-conti.xlsx": (_CONTI_LINKED, _CONTI_FREE),
    "credit_agricole-conti-contract.csv": (_CONTI_LINKED, _CONTI_FREE),
    "credit_agricole-securities-contract.csv+credit_agricole-conti-contract.csv": (_CONTI_LINKED, _CONTI_FREE),  # the import E2E's set
    "credit_agricole-export.csv": ([], []),  # a securities export alone: its 36 transfers, no charge
    "credit_agricole-export.xlsx": ([], []),
}
CA_LINK_SAMPLES = sorted(CA_LINK_EXPECTATIONS)
#: The samples whose rows have no account export at all: IP-1 (15/12/2026) imports them on their own (``no_account``), so their output
#: GROWS by the rows of that one rule, every transaction of which carries ``NO_ACCOUNT_TAG``. The two guards below read these two samples
#: as «the previous version's rows are all still there, unchanged, and every other row is a no_account one».
CA_GROWN_BY_NO_ACCOUNT = frozenset({"credit_agricole-export.csv", "credit_agricole-export.xlsx"})
NO_ACCOUNT_TAG = "no_account_cover"
#: The ids name the set: pytest replaces a long one by ``sample<n>``.
CA_LINK_PARAMS = [pytest.param(sample, id=sample) for sample in CA_LINK_SAMPLES]

#: The day a capital gain is booked on, weeks after the sale it names; an inflow the plugin cannot resolve (a fund
#: redemption paid by transfer with no securities row: a DEPOSIT); the reason codes of the todos these tests read.
GAIN_DAY, UNRESOLVED_INFLOW = "2026-08-14", "250.00"
UNALLOCATED, UNRESOLVED = "ca_account_charge_unallocated", "ca_account_trade_unresolved"

#: The three SELL kinds a capital gain names, each booked alone on SALE_DAY: (account rows, securities rows, the SELL's amount).
GAIN_SALES = [
    pytest.param([coupon_on(COUPON_DAY, "200.00", name=OTHER_BOND_ACC, isin=ISIN_C, ritenuta="25,00"), sell_acc(SALE_DAY, "40180.00")], [], "40180.00", id="sale"),
    pytest.param([matured_acc(SALE_DAY, "40000.00", name="BTP LONE 1/1/2026")], [], "40000.00", id="maturity"),
    pytest.param([redeem_acc(SALE_DAY, "300.00")], [redeem_sec(SALE_DAY, "300.00")], "300.00", id="fund-redemption"),
]


def todos_on(out: BRIMParseOutput, tx: TXCreateItem, reason_code: str) -> List[Any]:
    """The field todos of ``reason_code`` on ``tx`` (its index found by identity, not by equality)."""
    index = next(i for i, row in enumerate(out.transactions) if row is tx)
    return [todo for todo in out.field_todos if todo.reason_code == reason_code and todo.tx_index == index]


def todo_keys(out: BRIMParseOutput) -> List[Tuple[int, str]]:
    """Every field todo as (row index, reason), sorted: what two parses of the same rows can be compared on."""
    return sorted((todo.tx_index, todo.reason_code) for todo in out.field_todos)


def _assets_by_name(rows: Sequence[TXCreateItem], assets: Dict[int, Any]) -> List[TXCreateItem]:
    """``rows`` with each fake asset id replaced by the rank of its name among ``assets``' names, so two parses that numbered the same
    securities differently (the fake ids count down in booking order) can be compared row by row."""
    rank = {name: index for index, name in enumerate(sorted({assets[row.asset_id].extracted_name or "" for row in rows if row.asset_id is not None}), start=1)}
    return [row.model_copy(update={"asset_id": rank[assets[row.asset_id].extracted_name or ""]}) if row.asset_id is not None else row for row in rows]


class TestLinkedCharges:
    """Project 66, wave P2b (P2 contract §2 and §5): the withholding of a coupon, its detach fee and the capital gain of a
    sale name their one parent; with zero or two candidates the charge stays free."""

    # -- the samples ---------------------------------------------------------------------------------------------------

    @pytest.mark.parametrize("sample", CA_LINK_PARAMS)
    def test_each_charge_names_its_one_parent(self, sample: str, tmp_path: Path):
        """RED before P2b (the samples with charges): the expected links, exhaustive (every FEE/TAX is linked or declared free)."""
        linked, free = CA_LINK_EXPECTATIONS[sample]
        out = parse_sample_set(sample, tmp_path)

        assert out.validation_issues == [], f"{sample}: {out.validation_issues}"
        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{sample}]", linked=linked, free=free)

    @pytest.mark.parametrize("sample", CA_LINK_PARAMS)
    def test_the_links_are_well_formed(self, sample: str, tmp_path: Path):
        assert_charge_link_structure(parse_sample_set(sample, tmp_path), f"{PLUGIN_CODE} [{sample}]")

    @pytest.mark.parametrize("sample", CA_LINK_PARAMS)
    def test_only_the_names_change_from_the_previous_version(self, sample: str, tmp_path: Path):
        """Guard: every row equals the snapshot's, in order, but for ``ref``/``parent_ref``: amounts (the trades with their
        commissions inside too), assets, types unchanged."""
        previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
        out = parse_sample_set(sample, tmp_path)

        before, after = previous.transactions, out.transactions
        if sample in CA_GROWN_BY_NO_ACCOUNT:
            # IP-1: the rows with no account export are new; the previous version's rows must all be there, in order, unchanged. The fake
            # asset ids are numbered in booking order and the new rows are booked between the old ones, so the assets are compared by name.
            after = [tx for tx in after if NO_ACCOUNT_TAG not in (tx.tags or [])]
            assert len(after) < len(out.transactions), f"presence barrier: {sample} has no row imported with no account export"
            before, after = _assets_by_name(before, previous.extracted_assets), _assets_by_name(after, out.extracted_assets)
        problems = changes_besides_links(before, after)
        assert not problems, f"{sample}: the output changed besides its links (snapshot HEAD {previous.source_head}):\n  " + "\n  ".join(problems)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("sample", CA_LINK_PARAMS)
    async def test_reimport_over_the_previous_version_adds_nothing(self, sample: str):
        """Guard (P2 contract §2.1): the set, reimported over the rows the previous version saved (without links), adds no row."""
        if sample in CA_GROWN_BY_NO_ACCOUNT:
            # IP-1: a securities export alone now imports its rows with no account export, which the previous version did not: the reimport
            # adds exactly those (the transactions tagged NO_ACCOUNT_TAG) and none of the rows the previous version saved.
            report = await sample_reimport_report(ca_plugin(), sample)
            tagged = {index for index, tx in enumerate(report.output.transactions) if NO_ACCOUNT_TAG in (tx.tags or [])}
            assert tagged, f"presence barrier: {sample} has no row imported with no account export"
            untagged = set(range(len(report.output.transactions))) - tagged
            assert untagged <= report.duplicates, f"{sample}: rows of the previous version the reimport would add again: {sorted(untagged - report.duplicates)}"
            assert set(report.unique) == tagged, f"{sample}: the reimport adds {sorted(set(report.unique) ^ tagged)} besides (or instead of) the no_account rows"
            return
        out = await assert_sample_reimport_adds_nothing(ca_plugin(), sample)

        assert out.transactions, f"{sample}: the criterion ran on an empty output"

    def test_the_version_is_above_the_previous_one(self):
        """RED before P2b: the plugin goes up a version (P2 contract §1)."""
        for sample in CA_LINK_SAMPLES:
            previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
            assert version_tuple(ca_plugin().plugin_version) > version_tuple(previous.plugin_version), f"{PLUGIN_CODE} {ca_plugin().plugin_version}: not above the snapshot's {previous.plugin_version} ({sample})"

    # -- «SPESE STACCO CEDOLA DEL <date> … TIT: <ISIN>»: the one coupon of that ISIN and date (invented rows) -------------

    def test_a_detach_fee_above_its_coupon_names_it_and_keeps_todays_order(self, work: Work):
        """RED before P2b. The fee is written above its coupon on the same day: the combined file keeps the account's row
        order within a day, so the fee is booked first. It names the coupon all the same, and stays before it."""
        out = linked_parse(work, [detach_fee_acc(COUPON_DAY, COUPON_DAY), coupon_on(COUPON_DAY, "218.75")])
        fee, coupon = the_row(out, "FEE", COUPON_DAY, "-1.50"), the_row(out, "INTEREST", COUPON_DAY, "250.00")
        assert out.transactions.index(fee) < out.transactions.index(coupon), "presence barrier: the fee is read before its coupon"

        interest = ca_key("INTEREST", COUPON_DAY, "250.00", ISIN_A)
        assert_expected_charge_links(out, "fee above its coupon", linked=[(ca_key("FEE", COUPON_DAY, "-1.50", ISIN_A), interest), (ca_key("TAX", COUPON_DAY, "-31.25", ISIN_A), interest)], free=[])

    def test_a_detach_fee_booked_days_later_names_the_coupon_of_its_date(self, work: Work):
        """RED before P2b. The fee is booked on 03/06 and names the coupon of 01/06: the date is the one written after ``DEL``."""
        out = linked_parse(work, [coupon_on(COUPON_DAY, "218.75"), detach_fee_acc("2026-06-03", COUPON_DAY)])

        interest = ca_key("INTEREST", COUPON_DAY, "250.00", ISIN_A)
        assert_expected_charge_links(out, "fee booked later", linked=[(ca_key("FEE", "2026-06-03", "-1.50", ISIN_A), interest), (ca_key("TAX", COUPON_DAY, "-31.25", ISIN_A), interest)], free=[])

    def test_a_detach_fee_names_a_paired_coupon(self, work: Work):
        """RED before P2b. The coupon is a pair (the securities row and the account row, one INTEREST whose title the pair
        gives its ISIN): the fee of the account names it, as does the withholding (the pair arm)."""
        out = linked_parse(work, [coupon_on(COUPON_DAY, "218.75"), detach_fee_acc(COUPON_DAY, COUPON_DAY)], secs=[coupon_sec(COUPON_DAY, "218.75")])
        coupon = the_row(out, "INTEREST", COUPON_DAY, "250.00")
        assert coupon.description == f"CEDOLA: {BOND_A}", f"presence barrier: the coupon is booked from the pair (the securities name), got {coupon.description!r}"

        interest = ca_key("INTEREST", COUPON_DAY, "250.00", ISIN_A)
        assert_expected_charge_links(out, "paired coupon", linked=[(ca_key("FEE", COUPON_DAY, "-1.50", ISIN_A), interest), (ca_key("TAX", COUPON_DAY, "-31.25", ISIN_A), interest)], free=[])

    def test_a_detach_fee_names_the_coupon_not_the_maturity_premium_of_its_day(self, work: Work):
        """RED before P2b. The last coupon and the maturity on one day: the maturity books a SELL at par and its premium as an
        INTEREST of the same title. The premium is no coupon: the fee names the coupon."""
        out = linked_parse(work, [coupon_on(COUPON_DAY, "218.75"), matured_acc(COUPON_DAY, "40500.00"), detach_fee_acc(COUPON_DAY, COUPON_DAY)])
        premium, coupon = the_row(out, "INTEREST", COUPON_DAY, "500.00"), the_row(out, "INTEREST", COUPON_DAY, "250.00")
        # presence barrier: the premium is a second INTEREST of the coupon's security and day, so only its exclusion lets the fee link
        assert premium.asset_id is not None and premium.asset_id == coupon.asset_id, f"the premium should share the coupon's security: {premium.asset_id} vs {coupon.asset_id}"
        assert "maturity_premium" in (premium.tags or []), f"presence barrier: the premium is tagged as such, got {premium.tags}"

        interest = ca_key("INTEREST", COUPON_DAY, "250.00", ISIN_A)
        assert_expected_charge_links(out, "coupon and maturity", linked=[(ca_key("FEE", COUPON_DAY, "-1.50", ISIN_A), interest), (ca_key("TAX", COUPON_DAY, "-31.25", ISIN_A), interest)], free=[])

    def test_a_detach_fee_with_two_coupons_of_its_isin_and_date_stays_free(self, work: Work):
        """Guard for the fee (green today; the one-coupon twins link). Two coupons of the same ISIN on the same day: two
        candidates, the fee stays free; each withholding still names its own coupon (RED before P2b)."""
        out = linked_parse(work, [coupon_on(COUPON_DAY, "218.75"), coupon_on(COUPON_DAY, "100.00", ritenuta="14,29"), detach_fee_acc(COUPON_DAY, COUPON_DAY)])

        linked = [
            (ca_key("TAX", COUPON_DAY, "-31.25", ISIN_A), ca_key("INTEREST", COUPON_DAY, "250.00", ISIN_A)),
            (ca_key("TAX", COUPON_DAY, "-14.29", ISIN_A), ca_key("INTEREST", COUPON_DAY, "114.29", ISIN_A)),
        ]
        assert_expected_charge_links(out, "two coupons", linked=linked, free=[ca_key("FEE", COUPON_DAY, "-1.50", ISIN_A)])

    @pytest.mark.parametrize(
        "coupon",
        [
            pytest.param(coupon_on("2026-06-02", "218.75"), id="another-day"),
            pytest.param(coupon_on(COUPON_DAY, "218.75", name=BOND_B_ACC, isin=ISIN_B), id="another-isin"),
        ],
    )
    def test_a_detach_fee_without_a_coupon_of_its_isin_and_date_stays_free(self, coupon: Acc, work: Work):
        """Guard (green today; the twin with both equal links). One coupon that differs from the fee in its day or its ISIN:
        zero candidates."""
        out = linked_parse(work, [coupon, detach_fee_acc(COUPON_DAY, COUPON_DAY)])
        the_row(out, "INTEREST", coupon.op, "250.00")  # presence barrier: the near-miss coupon is in the output
        fee = the_row(out, "FEE", COUPON_DAY, "-1.50")

        assert fee.parent_ref is None, f"zero candidates: the fee names {fee.parent_ref!r}"

    # -- «ADDEBITO CAPITAL GAIN … DATA:<date>»: the one sale or redemption of that day (invented rows) --------------------

    @pytest.mark.parametrize(
        ("accs", "secs", "sell_amount"),
        [
            pytest.param([coupon_on(COUPON_DAY, "200.00", name=OTHER_BOND_ACC, isin=ISIN_C, ritenuta="25,00"), sell_acc(SALE_DAY, "40180.00")], [], "40180.00", id="sale"),
            pytest.param([matured_acc(SALE_DAY, "40000.00", name="BTP LONE 1/1/2026")], [], "40000.00", id="maturity"),
            pytest.param([redeem_acc(SALE_DAY, "300.00")], [redeem_sec(SALE_DAY, "300.00")], "300.00", id="fund-redemption"),
        ],
    )
    def test_a_capital_gain_names_the_one_sale_of_its_date_and_takes_its_asset(self, accs: List[Acc], secs: List[Sec], sell_amount: str, work: Work):
        """RED before P2b. One SELL on the date the charge names (a sale, a maturity, a fund redemption): the capital gain,
        booked weeks later and with no title of its own, names it and takes its asset."""
        out = linked_parse(work, [*accs, capital_gain_acc("2026-08-14", SALE_DAY)], secs=secs)
        sale, gain = the_row(out, "SELL", SALE_DAY, sell_amount), the_row(out, "TAX", "2026-08-14", "-21.42")

        assert sale.ref and gain.parent_ref == sale.ref, f"the capital gain should name the sale: parent_ref={gain.parent_ref!r}, the sale's ref={sale.ref!r}"
        assert gain.asset_id == sale.asset_id, f"the capital gain takes the sale's asset: {gain.asset_id} vs {sale.asset_id}"
        assert_charge_link_structure(out, "capital gain")

    @pytest.mark.parametrize(
        "accs",
        [
            pytest.param(
                [
                    coupon_on(COUPON_DAY, "200.00", name=OTHER_BOND_ACC, isin=ISIN_C, ritenuta="25,00"),
                    coupon_on(COUPON_DAY, "150.00", name=THIRD_BOND_ACC, isin=ISIN_D, ritenuta="18,75"),
                    sell_acc(SALE_DAY, "40180.00"),
                    sell_acc(SALE_DAY, "39950.00", name=THIRD_BOND_ACC),
                ],
                id="two-sales",
            ),
            pytest.param(
                [coupon_on(COUPON_DAY, "200.00", name=OTHER_BOND_ACC, isin=ISIN_C, ritenuta="25,00"), sell_acc(SALE_DAY, "40180.00"), matured_acc(SALE_DAY, "40000.00", name="BTP LONE 1/1/2026")],
                id="a-sale-and-a-maturity",
            ),
        ],
    )
    def test_a_capital_gain_with_two_sales_of_its_date_stays_free(self, accs: List[Acc], work: Work):
        """Guard (green today; the one-sale twins link). Two SELL rows on the date the charge names: the charge stays free,
        with no asset (the field todo of a charge on no title stays the plugin's)."""
        out = linked_parse(work, [*accs, capital_gain_acc("2026-08-14", SALE_DAY)])
        sales = [tx for tx in out.transactions if tx.type.value == "SELL" and tx.date.isoformat() == SALE_DAY]
        assert len(sales) == 2, f"presence barrier: two sales on {SALE_DAY}, got {[(tx.type.value, tx.date.isoformat()) for tx in out.transactions]}"

        gain = the_row(out, "TAX", "2026-08-14", "-21.42")
        assert (gain.parent_ref, gain.asset_id) == (None, None), f"two candidates: the capital gain names {gain.parent_ref!r}, asset {gain.asset_id}"

    # -- the consultant's rulings of 21/11: an unresolved inflow competes, a linked gain loses its todo (invented rows) --

    @pytest.mark.parametrize(("accs", "secs", "sell_amount"), GAIN_SALES)
    @pytest.mark.parametrize(
        ("deposit_day", "linked"),
        [pytest.param(SALE_DAY, False, id="deposit-on-the-sale-day-stays-free"), pytest.param("2026-07-21", True, id="deposit-next-day-links")],
    )
    def test_an_unresolved_deposit_of_its_date_competes_with_the_sale(self, accs: List[Acc], secs: List[Sec], sell_amount: str, deposit_day: str, linked: bool, work: Work):
        """Ruling 1 (21/11). An inflow the plugin could not resolve (an unresolved DEPOSIT: a fund redemption paid by
        transfer) is never a parent, but on the date the capital gain names it is a second candidate: with one SELL beside
        it the gain stays free and keeps its unallocated todo. Twin: the same DEPOSIT one day later, and the gain links."""
        out = linked_parse(work, [*accs, redeem_acc(deposit_day, UNRESOLVED_INFLOW), capital_gain_acc(GAIN_DAY, SALE_DAY)], secs=secs)
        sale, deposit = the_row(out, "SELL", SALE_DAY, sell_amount), the_row(out, "DEPOSIT", deposit_day, UNRESOLVED_INFLOW)
        assert len(todos_on(out, deposit, UNRESOLVED)) == 1, f"presence barrier: the DEPOSIT is an inflow the plugin could not resolve, todos {todo_keys(out)}"
        gain = the_row(out, "TAX", GAIN_DAY, "-21.42")

        assert deposit.ref is None, f"an unresolved DEPOSIT is never a parent: it carries ref {deposit.ref!r}"
        if linked:
            assert sale.ref and gain.parent_ref == sale.ref, f"one SELL on its date: the gain should name it, parent_ref={gain.parent_ref!r}, the sale's ref={sale.ref!r}"
            assert gain.asset_id is not None and gain.asset_id == sale.asset_id, f"the linked gain takes the sale's asset: {gain.asset_id} vs {sale.asset_id}"
            assert [todo for todo in out.field_todos if todo.reason_code == UNALLOCATED] == [], f"a linked gain has no unallocated todo: {todo_keys(out)}"
        else:
            assert (gain.parent_ref, gain.asset_id) == (None, None), f"two candidates: the gain names {gain.parent_ref!r}, asset {gain.asset_id}"
            assert len(todos_on(out, gain, UNALLOCATED)) == 1, f"a free gain keeps its unallocated todo: {todo_keys(out)}"
        assert_charge_link_structure(out, "capital gain beside an unresolved deposit")

    @pytest.mark.parametrize(
        ("secs", "parent_kind", "linked"),
        [
            pytest.param([], "DEPOSIT", False, id="unresolved-deposit-stays-free"),
            pytest.param([redeem_sec(SALE_DAY, "300.00")], "SELL", True, id="resolved-redemption-links"),
        ],
    )
    def test_an_unresolved_deposit_alone_is_no_parent(self, secs: List[Sec], parent_kind: str, linked: bool, work: Work):
        """Ruling 1 (21/11). The only inflow on the date the capital gain names is an unresolved DEPOSIT: no parent, the
        gain stays free with its unallocated todo. Twin: the same account row resolved by its securities row is a SELL (a
        fund redemption), and the gain links."""
        out = linked_parse(work, [redeem_acc(SALE_DAY, "300.00"), capital_gain_acc(GAIN_DAY, SALE_DAY)], secs=secs)
        inflow, gain = the_row(out, parent_kind, SALE_DAY, "300.00"), the_row(out, "TAX", GAIN_DAY, "-21.42")
        assert len(todos_on(out, inflow, UNRESOLVED)) == (0 if linked else 1), f"presence barrier: the inflow is resolved only in the twin, todos {todo_keys(out)}"

        if linked:
            assert inflow.ref and gain.parent_ref == inflow.ref, f"the gain should name the redemption: parent_ref={gain.parent_ref!r}, its ref={inflow.ref!r}"
            assert gain.asset_id is not None and gain.asset_id == inflow.asset_id, f"the linked gain takes the redemption's asset: {gain.asset_id} vs {inflow.asset_id}"
            assert [todo for todo in out.field_todos if todo.reason_code == UNALLOCATED] == [], f"a linked gain has no unallocated todo: {todo_keys(out)}"
        else:
            assert inflow.ref is None, f"an unresolved DEPOSIT is never a parent: it carries ref {inflow.ref!r}"
            assert (gain.parent_ref, gain.asset_id) == (None, None), f"no SELL on its date: the gain names {gain.parent_ref!r}, asset {gain.asset_id}"
            assert len(todos_on(out, gain, UNALLOCATED)) == 1, f"a free gain keeps its unallocated todo: {todo_keys(out)}"

    @pytest.mark.parametrize(("accs", "secs", "sell_amount"), GAIN_SALES)
    def test_a_linked_capital_gain_drops_only_its_unallocated_todo(self, accs: List[Acc], secs: List[Sec], sell_amount: str, work: Work):
        """Ruling 2 (21/11). A capital gain that links takes the sale's asset, so its ``ca_account_charge_unallocated`` todo
        no longer fires; every other todo stays, on the same row. Twin: the same rows with the gain naming a day without a
        sale (zero candidates): free, the todo on the gain, and nothing else differs."""
        out = linked_parse(work, [*accs, capital_gain_acc(GAIN_DAY, SALE_DAY)], secs=secs)
        free = linked_parse(work, [*accs, capital_gain_acc(GAIN_DAY, "2026-07-19")], secs=secs)
        sale, gain = the_row(out, "SELL", SALE_DAY, sell_amount), the_row(out, "TAX", GAIN_DAY, "-21.42")
        free_gain = the_row(free, "TAX", GAIN_DAY, "-21.42")
        # presence barrier: the twin is free and carries the todo the linked parse must drop
        assert (free_gain.parent_ref, free_gain.asset_id) == (None, None), f"the twin's gain names {free_gain.parent_ref!r}, asset {free_gain.asset_id}"
        assert len(todos_on(free, free_gain, UNALLOCATED)) == 1, f"presence barrier: the free twin's gain has its unallocated todo, todos {todo_keys(free)}"

        assert sale.ref and gain.parent_ref == sale.ref, f"the gain should name the sale: parent_ref={gain.parent_ref!r}, the sale's ref={sale.ref!r}"
        assert gain.asset_id is not None and gain.asset_id == sale.asset_id, f"the linked gain takes the sale's asset: {gain.asset_id} vs {sale.asset_id}"
        assert [todo for todo in out.field_todos if todo.reason_code == UNALLOCATED] == [], f"a linked gain has no unallocated todo: {todo_keys(out)}"
        gain_index = next(i for i, row in enumerate(free.transactions) if row is free_gain)
        assert todo_keys(free) == sorted([*todo_keys(out), (gain_index, UNALLOCATED)]), f"only the gain's todo differs: linked {todo_keys(out)}, free {todo_keys(free)}"

    @pytest.mark.parametrize(
        ("inflow", "inflow_amount", "unresolved", "linked"),
        [
            pytest.param(Acc(SALE_DAY, SCT_CAUSALE, SALARY_TRANSFER_DESC, "250.00"), "250.00", False, True, id="incoming-bank-transfer-links"),
            pytest.param(sell_acc(SALE_DAY, "9950.00", name="BTP UNKNOWN 1/1/2032"), "9950.00", True, False, id="unresolved-trade-sale-stays-free"),
        ],
    )
    def test_only_an_unresolved_deposit_competes_with_the_sale(self, inflow: Acc, inflow_amount: str, unresolved: bool, linked: bool, work: Work):
        """Ruling 1, its boundary (21/11). A competitor is a DEPOSIT booked as UNRESOLVED, with its
        ``ca_account_trade_unresolved`` todo: an unresolved COMPRAVENDITA sale (a title the file cannot resolve) beside the
        one SELL of the date leaves the capital gain free. A real incoming bank transfer, an ordinary DEPOSIT, is no
        competitor: beside the same SELL the gain links. Each case is the other's twin, one inflow of the same day apart."""
        accs = [coupon_on(COUPON_DAY, "200.00", name=OTHER_BOND_ACC, isin=ISIN_C, ritenuta="25,00"), sell_acc(SALE_DAY, "40180.00"), inflow]
        out = linked_parse(work, [*accs, capital_gain_acc(GAIN_DAY, SALE_DAY)])
        sale, deposit = the_row(out, "SELL", SALE_DAY, "40180.00"), the_row(out, "DEPOSIT", SALE_DAY, inflow_amount)
        assert len(todos_on(out, deposit, UNRESOLVED)) == (1 if unresolved else 0), f"presence barrier: the DEPOSIT is unresolved only for the trade sale, todos {todo_keys(out)}"
        gain = the_row(out, "TAX", GAIN_DAY, "-21.42")

        assert deposit.ref is None, f"a DEPOSIT is never a parent: it carries ref {deposit.ref!r}"
        if linked:
            assert sale.ref and gain.parent_ref == sale.ref, f"a bank transfer is no competitor: the gain should name the sale, parent_ref={gain.parent_ref!r}, the sale's ref={sale.ref!r}"
            assert gain.asset_id is not None and gain.asset_id == sale.asset_id, f"the linked gain takes the sale's asset: {gain.asset_id} vs {sale.asset_id}"
            assert [todo for todo in out.field_todos if todo.reason_code == UNALLOCATED] == [], f"a linked gain has no unallocated todo: {todo_keys(out)}"
        else:
            assert (gain.parent_ref, gain.asset_id) == (None, None), f"an unresolved trade sale competes: the gain names {gain.parent_ref!r}, asset {gain.asset_id}"
            assert len(todos_on(out, gain, UNALLOCATED)) == 1, f"a free gain keeps its unallocated todo: {todo_keys(out)}"


# =============================================================================
# IP-1 (15/12/2026) — ROWS WITH NO ACCOUNT EXPORT: ``standalone`` / ``no_account``, neutral cash before the account
# =============================================================================
#
# Developer decision of 15/12/2026, «B, neutral cash before the account». A securities row that carries money (a coupon, a purchase, a
# fund redemption, a maturity) and has a ``Controvalore`` used to be left out (``outside_cash_coverage``) when no account export
# covered its settlement day, it was not in a hole between two balances and not after the last covered day. Now it is imported on
# its own (``standalone``, reason ``no_account``) with the cash it states, and the parse adds a «neutral leg» so that cash never goes
# below zero before the account starts.
#
# The rule (``Analysis._unpaired_securities_reason`` / ``_settle_securities``), all of these together:
#   - the class carries money (``PAIRED_SECURITIES``) and the row has a ``Controvalore``;
#   - it is not ``ambiguous`` (precedence unchanged), and a row with both days inside ONE hole stays ``in_gap``;
#   - NEITHER its operation day NOR its value day (``value or op``) is covered by the account files, and NEITHER lies inside a hole;
#   - its value day is not after the last covered day (that stays ``not_yet_settled``);
#   - with no account file at all every such row with a ``Controvalore`` is ``no_account``.
# Everything else keeps its reason, ``outside_cash_coverage`` included (no ``Controvalore``; one day covered and the other not; one day
# inside a hole and the other not in the same one).
#
# What the parse writes for it (tests below, by area):
#   B  the classification, one test per condition;                 C  the opening positions count its quantities;
#   D  the combined table;                                         E  the transactions, the tag, the marker, the legs, the notice;
#   F  the cash on the real path (``first_negative_cash``), against the hand figures of the history sample set;
#   P  the plugin contract and the set preview (``may_start_late``).
#
# The oracle is the hand figures of the history sample set, never the output of the code.

NO_ACCOUNT_MARK = " [senza estratto conto]"
NO_ACCOUNT_CAUSALI = {"coupon": "CEDOLA", "buy": "ACQ.CONT.SU MERC.", "redeem": "FONDI: RIMBORSO", "matured": "TITOLI SCADUTI"}
MONEY_CLASSES = list(NO_ACCOUNT_CAUSALI)
HISTORY_SECURITIES = SAMPLE_DIR / "credit_agricole-history-securities.xlsx"
HISTORY_ACCOUNT = SAMPLE_DIR / "credit_agricole-history-account.xlsx"
# The history sample set, row by row (dates ISO, amounts as written): five rows with no account export, a transfer and a pair.
HISTORY_NO_ACCOUNT_DAYS = ["2025-03-10", "2025-06-20", "2025-09-15", "2026-02-02", "2026-03-15"]


def secs_of_class(klass: str, op: str, amount: str = "10.00", **options: Any) -> Sec:
    """A securities row of ``klass`` named after it (``BUY ROW``…), with the amount ``amount``."""
    return FACTORIES[klass][0](op, amount, name=f"{klass.upper()} ROW", **options)


def sec_without_ctv(klass: str, op: str, *, value: str = SAME) -> Sec:
    """The same row with an empty ``Controvalore`` cell (``ctv`` is ``None``)."""
    return Sec(op, f"{klass.upper()} ROW", NO_ACCOUNT_CAUSALI[klass], "100", "", value)


def august(work: Work) -> Path:
    """An account CSV that covers 2025-08-01 .. 2025-08-31 (its first and last row; a CSV states no balance)."""
    return work.acc([pos_acc("2025-08-01", "-1.00"), pos_acc("2025-08-31", "-2.00", "b")])


def october(work: Work) -> Path:
    return work.acc([pos_acc("2025-10-01", "-1.00", "c"), pos_acc("2025-10-31", "-2.00", "d")])


def position_of(output: BRIMParseOutput, tx: Any) -> int:
    """The index of ``tx`` in the output, found by identity (two transactions can be equal)."""
    return next(index for index, item in enumerate(output.transactions) if item is tx)


def legs_of(output: BRIMParseOutput) -> List[Any]:
    return [tx for tx in output.transactions if (tx.description or "").startswith("Cassa neutra")]


@builder("history")
def _history(work: Work) -> Dict[str, List[Path]]:
    """The history sample set as shipped (a year of securities rows, an account export of one month): its five rows before April have
    no account export. The sample files are read where they are; nothing is copied."""
    return set_of([HISTORY_SECURITIES], [HISTORY_ACCOUNT])


@builder("no_account_kinds")
def _no_account_kinds(work: Work) -> Dict[str, List[Path]]:
    """One row of every kind of ``no_account`` row, in January 2026, before an account CSV that covers 02-10 .. 02-20.

    - a transfer of 40000 BOND_A (seeds the nominal a maturity closes);
    - 01-05 a purchase, 01-06 a fund redemption, 01-07 a coupon;
    - 01-08 a maturity of BOND_A with 40500.00 credited for the 40000 held (500.00 above par);
    - 01-09 a purchase in USD, valued 01-13 (the leg and the BUY are dated on the operation day, not on the value day);
    - 01-10 a maturity of a bond the file holds no position of: its nominal is unknown, the SELL carries the whole 1000.00.
    """
    secs = [
        transfer_sec("2026-01-02", BOND_A, "40000"),
        buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000"),
        redeem_sec("2026-01-06", "150.00", name=FUND_R_SEC),
        coupon_sec("2026-01-07", "93.75", name=BOND_A),
        matured_sec("2026-01-08", "40500.00", name=BOND_A),
        Sec("2026-01-09", "USD BOND 1/1/2030", "ACQ.CONT.SU MERC.", "100", "300.00", "2026-01-13", "USD"),  # ordered 01-09, valued 01-13 (still before the account)
        matured_sec("2026-01-10", "1000.00", name="BTP LONE 1/1/2031"),
    ]
    accs = [pos_acc("2026-02-10", "-1.00"), pos_acc("2026-02-20", "-2.00", "c")]
    return set_of([work.sec(secs)], [work.acc(accs)])


def priced_securities_csv(work: Work, rows: Sequence[Sec], prices: Dict[str, str]) -> Path:
    """A securities CSV in which the rows named in ``prices`` carry a price (the writer leaves every price at 0,00)."""
    lines = []
    for row in rows:
        cells = _sec_cells(row)
        cells[4] = prices.get(row.name, cells[4])
        lines.append(";".join(cells))
    return _write_text(work.folder / "securities-priced.csv", [SECURITIES_CSV_HEADER, *lines])


@builder("no_account_derived")
def _no_account_derived(work: Work) -> Dict[str, List[Path]]:
    """A purchase, then a maturity with no position held and a price (100.40 for 40160.00 credited: the nominal is derived, 40000), both
    before an account CSV that covers 02-10 .. 02-20."""
    rows = [buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000"), Sec("2026-01-08", BOND_A, "TITOLI SCADUTI", "0", "40160.00")]
    accs = [pos_acc("2026-02-10", "-1.00"), pos_acc("2026-02-20", "-2.00", "c")]
    return set_of([priced_securities_csv(work, rows, {BOND_A: "100,40"})], [work.acc(accs)])


@builder("no_account_zero_quantity")
def _no_account_zero_quantity(work: Work) -> Dict[str, List[Path]]:
    """A maturity as the bank writes it (quantity 0), with no price and no position: the nominal cannot be known."""
    rows = [Sec("2026-01-10", "BTP LONE 1/1/2031", "TITOLI SCADUTI", "0", "1000.00")]
    accs = [pos_acc("2026-02-10", "-1.00"), pos_acc("2026-02-20", "-2.00", "c")]
    return set_of([work.sec(rows)], [work.acc(accs)])


# =============================================================================
# B. THE CLASSIFICATION — one test per condition of the rule
# =============================================================================


class TestRowsWithoutAnAccountExport:
    """``Analysis``: a row is ``no_account`` only when every condition holds; each test breaks one."""

    @pytest.mark.parametrize("klass", MONEY_CLASSES)
    def test_with_no_account_file_at_all_a_row_with_a_controvalore_has_no_account(self, work, klass):
        analysis = work.analysis(sec=[work.sec([secs_of_class(klass, "2025-08-10")])])
        assert analysis.cash_spans == []
        assert outcome_of(analysis.securities[0]) == ("standalone", "no_account")

    @pytest.mark.parametrize("klass", MONEY_CLASSES)
    def test_before_the_first_day_the_account_covers_a_row_has_no_account(self, work, klass):
        analysis = work.analysis(sec=[work.sec([secs_of_class(klass, "2025-07-10")])], acc=[august(work)])
        assert outcome_of(analysis.securities[0]) == ("standalone", "no_account")

    @pytest.mark.parametrize("klass", MONEY_CLASSES)
    def test_between_two_account_exports_that_state_no_balance_a_row_has_no_account(self, work, klass):
        """Two CSV exports, September between them: no statement bridges them, so there is no hole, and no file covers the day."""
        analysis = work.analysis(sec=[work.sec([secs_of_class(klass, "2025-09-15")])], acc=[august(work), october(work)])
        assert analysis.holes == []
        assert outcome_of(analysis.securities[0]) == ("standalone", "no_account")

    @pytest.mark.parametrize("klass", MONEY_CLASSES)
    @pytest.mark.parametrize("account", ["none", "later"])
    def test_a_row_without_a_controvalore_stays_outside_the_cash_coverage(self, work, klass, account):
        """The money of the row is not in the file: nothing to import on its own."""
        accounts = [] if account == "none" else [august(work)]
        row = sec_without_ctv(klass, "2025-07-10")
        analysis = work.analysis(sec=[work.sec([row])], acc=accounts)
        assert analysis.securities[0].ctv is None
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_an_ambiguous_row_stays_ambiguous_even_when_no_file_covers_its_days(self, work):
        """Precedence is unchanged: ambiguous first. The two account coupons that could be its pair are booked on 09-05 and valued 08-10,
        the securities row's own day, which no file covers (the account's only day is 09-05)."""
        accs = [coupon_acc("2025-09-05", "100.00", isin=ISIN_A, value="2025-08-10"), coupon_acc("2025-09-05", "100.00", isin=ISIN_B, value="2025-08-10")]
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc(accs)])
        assert not analysis.pairs
        assert analysis.cash_spans == [(d("2025-09-05"), d("2025-09-05"))]
        assert outcome_of(analysis.securities[0]) == ("excluded", "ambiguous")

    def test_a_pair_stays_a_pair(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2025-08-10", "100.00")])], acc=[work.acc([coupon_acc("2025-08-10", "100.00")])])
        assert outcome_of(analysis.securities[0]) == ("pair", "")
        assert outcome_of(analysis.account[0]) == ("pair", "")

    def test_a_row_whose_operation_day_is_not_covered_but_whose_value_day_is_is_not_no_account(self, work):
        """Ordered on 07-30, valued 08-02, a day the August export covers: the account's day covers the cash, there is just no row for it.

        NOT ``outside_cash_coverage`` (the brief's list of 15/12 says it is, the code reads the value day and has always said
        ``no_counterpart``; the existing «OP INSIDE VALUE OUTSIDE» test of the hole pins the same): pinned as unchanged."""
        row = Sec("2025-07-30", "OP UNCOVERED VALUE COVERED", "CEDOLA", "1", "10.00", "2025-08-02")
        analysis = work.analysis(sec=[work.sec([row])], acc=[august(work)])
        assert outcome_of(analysis.securities[0]) == ("excluded", "no_counterpart")

    def test_a_row_whose_operation_day_is_covered_but_whose_value_day_is_not_stays_outside_the_cash_coverage(self, work):
        """Ordered on 08-20 (August covers it), valued 09-10 (September is between the two exports): one day covered, the other not."""
        row = Sec("2025-08-20", "OP COVERED VALUE UNCOVERED", "CEDOLA", "1", "10.00", "2025-09-10")
        analysis = work.analysis(sec=[work.sec([row])], acc=[august(work), october(work)])
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_a_row_after_the_last_covered_day_stays_not_yet_settled(self, work):
        rows = [
            coupon_sec("2025-09-15", "10.00", name="AFTER BOTH"),
            Sec("2025-07-20", "OP BEFORE VALUE AFTER", "CEDOLA", "1", "20.00", "2025-09-05"),  # the operation day is no file's day, the value day is past the last one
        ]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[august(work)])
        assert outcome_of(pick(analysis.securities, name="AFTER BOTH")) == ("excluded", "not_yet_settled")
        assert outcome_of(pick(analysis.securities, name="OP BEFORE VALUE AFTER")) == ("excluded", "not_yet_settled")

    def test_a_transfer_in_and_an_unknown_causale_are_not_changed(self, work):
        rows = [transfer_sec("2025-08-10", "T1", "100"), Sec("2025-08-10", "ODD", "FOO BAR", "1", "6.00")]
        for accounts in ([], [august(work)]):
            analysis = work.analysis(sec=[work.sec(rows)], acc=accounts)
            assert outcome_of(pick(analysis.securities, name="T1")) == ("standalone", "")
            assert outcome_of(pick(analysis.securities, name="ODD")) == ("excluded", "unknown_type")

    # -- the holes (file A states 06-30, file B 07-31: July is the hole; they cover 08-01 on) --------------------------------

    def _july_hole(self, work: Work, rows: Sequence[Sec]) -> Analysis:
        return work.analysis(sec=[work.sec(rows)], acc=[file_a(work), file_b(work)])

    def test_a_row_with_one_day_inside_a_hole_and_the_other_outside_it_stays_outside_the_cash_coverage(self, work):
        rows = [
            Sec("2025-06-20", "OP OUTSIDE VALUE INSIDE", "CEDOLA", "1", "10.00", "2025-07-05"),
            Sec("2025-07-10", "OP INSIDE VALUE OUTSIDE", "CEDOLA", "1", "20.00", "2025-06-25"),
        ]
        analysis = self._july_hole(work, rows)
        assert len(analysis.holes) == 1
        assert outcome_of(pick(analysis.securities, name="OP OUTSIDE VALUE INSIDE")) == ("excluded", "outside_cash_coverage")
        assert outcome_of(pick(analysis.securities, name="OP INSIDE VALUE OUTSIDE")) == ("excluded", "outside_cash_coverage")

    def test_a_row_with_both_days_inside_one_hole_stays_in_gap(self, work):
        analysis = self._july_hole(work, [Sec("2025-07-10", "BOTH INSIDE", "CEDOLA", "1", "10.00", "2025-07-12")])
        assert outcome_of(analysis.securities[0]) == ("standalone", "in_gap")

    def test_a_row_before_the_hole_with_both_days_outside_it_has_no_account(self, work):
        """06-30 is the eve of the hole (file A's balance day), 06-20 an earlier day: neither is in the hole, no file covers either."""
        rows = [coupon_sec("2025-06-30", "10.00", name="EVE OF THE HOLE"), coupon_sec("2025-06-20", "11.00", name="WELL BEFORE")]
        analysis = self._july_hole(work, rows)
        assert {outcome_of(row) for row in analysis.securities} == {("standalone", "no_account")}

    def test_a_row_with_one_day_in_each_of_two_holes_stays_outside_the_cash_coverage(self, work):
        f1 = work.acc([salary_acc("2025-07-05", "1000.00"), pos_acc("2025-07-20", "-600.00")], "xlsx", opening="5000.00", closing="5400.00", date_from="2025-07-01", date_to="2025-07-31")
        f2 = work.acc([salary_acc("2025-09-10", "500.00")], "xlsx", opening="5200.00", closing="5700.00", date_from="2025-09-01", date_to="2025-09-30")
        f3 = work.acc([salary_acc("2025-11-10", "100.00")], "xlsx", opening="5500.00", closing="5600.00", date_from="2025-11-01", date_to="2025-11-30")
        row = Sec("2025-08-20", "ONE DAY IN EACH HOLE", "CEDOLA", "1", "20.00", "2025-10-05")
        analysis = work.analysis(sec=[work.sec([row])], acc=[f1, f2, f3])
        assert len(analysis.holes) == 2
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    # -- what counts and what is said -------------------------------------------------------------------------------------

    def test_the_counts_and_the_two_left_over_notices_follow_the_outcomes(self, work):
        """``unpaired_set``'s OUTSIDE BOND (07-01, no file covers it) is ``no_account``: counted by outcome, in neither warning notice."""
        sec, acc = unpaired_set(work)
        analysis = work.analysis(sec=sec, acc=acc)
        assert analysis.counts()[("standalone", "no_account")] == 1
        assert notice_of(analysis, "ambiguous").context == {"rows": 3}
        assert notice_of(analysis, "no_counterpart").context == {"rows": 4}


# =============================================================================
# C. THE OPENING POSITIONS COUNT THE no_account ROWS
# =============================================================================


class TestOpeningPositionsCountNoAccountRows:
    """The quantity truth of the opening: the transfers up to the day, plus the purchases and redemptions recorded by the day, the
    ``no_account`` ones now among them. The statement is the eve of the August export: 2025-07-31 (``PERIOD``)."""

    def _analysis(self, work: Work, rows: Sequence[Sec], *extra_accounts: Path) -> Analysis:
        return work.analysis(sec=[work.sec(rows)], acc=[balanced_xlsx(work, [], **PERIOD), *extra_accounts])

    def test_a_no_account_purchase_adds_its_quantity(self, work):
        rows = [transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-07-20", "3000.00", qty="500", value="2025-07-21")]
        analysis = self._analysis(work, rows)
        assert outcome_of(pick(analysis.securities, klass="buy")) == ("standalone", "no_account")
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1500")}

    def test_a_no_account_redemption_takes_its_quantity_away(self, work):
        rows = [transfer_sec("2025-07-15", FUND_R_SEC, "300"), redeem_sec("2025-07-20", "900.00")]  # 100 units
        analysis = self._analysis(work, rows)
        assert outcome_of(pick(analysis.securities, klass="redeem")) == ("standalone", "no_account")
        assert opening_positions(analysis) == {core.norm(FUND_R_SEC): Decimal("200")}

    def test_a_no_account_maturity_leaves_the_title_without_a_position(self, work):
        """Its quantity is 0 in the file (the number is unknown), like a paired maturity: the title has no proof, the other keeps its."""
        matured = Sec("2025-07-20", BOND_A, "TITOLI SCADUTI", "0", "40000.00")
        rows = [transfer_sec("2025-07-15", BOND_A, "40000"), transfer_sec("2025-07-16", BOND_B, "10"), matured]
        analysis = self._analysis(work, rows)
        assert outcome_of(pick(analysis.securities, klass="matured")) == ("standalone", "no_account")
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("10")}

    def test_a_no_account_row_recorded_on_the_opening_day_counts(self, work):
        rows = [transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-07-31", "3000.00", qty="500")]
        analysis = self._analysis(work, rows)
        assert outcome_of(pick(analysis.securities, klass="buy")) == ("standalone", "no_account")
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1500")}

    def test_a_no_account_row_recorded_after_the_opening_day_changes_nothing(self, work):
        """September lies between the August export (the opening) and an October CSV: no file covers it, no balance bridges it."""
        rows = [transfer_sec("2025-07-15", BOND_B, "1000"), buy_sec("2025-09-15", "3000.00", qty="500")]
        analysis = self._analysis(work, rows, october(work))
        assert outcome_of(pick(analysis.securities, klass="buy")) == ("standalone", "no_account")
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("1000")}

    def test_a_title_without_a_transfer_gets_no_position_from_a_no_account_purchase(self, work):
        """As for a pair in flight: a purchase alone does not prove what was held, only a transfer does."""
        analysis = self._analysis(work, [buy_sec("2025-07-20", "3000.00", qty="500")])
        assert outcome_of(analysis.securities[0]) == ("standalone", "no_account")
        assert opening_positions(analysis) == {}

    def test_the_history_set_proves_six_thousand(self):
        """The transfer of 1000 and the purchase of 5000 (both before 2026-03-31): the sample's hand figure."""
        analysis = Analysis({ROLE_SECURITIES: [HISTORY_SECURITIES], ROLE_ACCOUNT: [HISTORY_ACCOUNT]})
        assert opening_positions(analysis) == {core.norm(BOND_B): Decimal("6000")}


# =============================================================================
# D. THE COMBINED TABLE
# =============================================================================


def line_numbers_where(path: Path, column: str, value: str) -> List[int]:
    """The line numbers (1 = the header) of a combined file whose ``column`` holds ``value``, read with the csv module."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = next(reader)
        position = header.index(column)
        return [reader.line_num for cells in reader if cells and cells[position] == value]


class TestNoAccountCombinedTable:
    def test_each_row_is_a_standalone_line_with_the_reason_no_account(self, tmp_path_factory):
        run = run_of("history", tmp_path_factory)
        rows = {row.op: row for row in read_securities(HISTORY_SECURITIES).rows}
        for day in HISTORY_NO_ACCOUNT_DAYS:
            record = record_of(run.records, ROLE_SECURITIES, rows[d(day)].row)
            assert (record["lf_row_kind"], record["lf_reason"], record["lf_zone"]) == ("standalone", "no_account", "before"), day

    def test_the_transfer_the_pair_and_the_account_rows_have_no_reason(self, tmp_path_factory):
        run = run_of("history", tmp_path_factory)
        rows = {row.op: row for row in read_securities(HISTORY_SECURITIES).rows}
        transfer = record_of(run.records, ROLE_SECURITIES, rows[d("2025-02-03")].row)
        assert (transfer["lf_row_kind"], transfer["lf_reason"]) == ("standalone", "")
        pair = record_of(run.records, ROLE_SECURITIES, rows[d("2026-04-15")].row)
        assert (pair["lf_row_kind"], pair["lf_reason"]) == ("pair", "")
        assert pair["account:Descrizione"], "the pair has both halves"
        account_only = [record for record in by_kind(run.records, *DATA_KINDS) if not record["securities:Causale"]]
        assert len(account_only) == 2  # the salary and the payment
        assert {(record["lf_row_kind"], record["lf_reason"]) for record in account_only} == {("standalone", "")}

    def test_the_kinds_of_the_set_by_hand(self, tmp_path_factory):
        """Seven securities rows (a transfer, five no_account, a coupon that pairs) and three account rows (the salary, a payment, the coupon's):
        one pair, eight standalone (1 + 5 + 2), the opening balance, the opening position and the closing balance."""
        records = run_of("history", tmp_path_factory).records
        assert Counter(record["lf_row_kind"] for record in records) == {"pair": 1, "standalone": 8, "truth_cash": 1, "truth_position": 1, "verification": 1}

    def test_the_summary_counts_the_reason(self, tmp_path_factory):
        summary = run_of("history", tmp_path_factory).table.summary
        assert summary["reasons"] == {"no_account": 5}
        assert summary["outcomes"] == {"pair": 1, "standalone": 8}
        assert summary["rows"] == {"securities": 7, "account": 3}

    def test_the_summary_of_a_set_with_a_row_of_each_reason(self, tmp_path_factory):
        """The ``excluded`` set: the early coupon is ``no_account``, the one without a Controvalore still ``outside_cash_coverage``."""
        reasons = run_of("excluded", tmp_path_factory).table.summary["reasons"]
        assert (reasons["no_account"], reasons["outside_cash_coverage"]) == (1, 1)

    def test_the_cash_truths_of_the_history_set(self, tmp_path_factory):
        records = run_of("history", tmp_path_factory).records
        (opening,) = truths(records, "truth_cash")
        assert (opening["lf_checkpoint"], opening["lf_zone"], Decimal(opening["lf_value"])) == ("2026-03-31", "before", Decimal("3000.00"))
        (position,) = truths(records, "truth_position")
        assert (position["lf_checkpoint"], position["securities:Nome"], Decimal(position["lf_value"])) == ("2026-03-31", BOND_B, Decimal("6000"))
        assert {record["lf_checkpoint"]: Decimal(record["lf_value"]) for record in truths(records, "verification")} == {"2026-04-30": Decimal("4387.50")}


# =============================================================================
# E. THE PARSE: the transactions, the tag, the marker, the neutral legs, the notice
# =============================================================================


class TestNoAccountParse:
    def test_the_history_set_becomes_these_transactions(self, tmp_path_factory):
        """By hand. Each purchase has its DEPOSIT, the redemption its WITHDRAWAL, the coupons only their (net) interest: 100.00 is what the
        file shows, one INTEREST and no TAX. The coupon of April pairs with the account's, which spells out its withholding (87.50 + 12.50)."""
        assert tx_tuples(run_of("history", tmp_path_factory).output) == expected(
            ("ADJUSTMENT", "2025-02-03", "1000", None, BOND_B),
            ("DEPOSIT", "2025-03-10", "0", "5000.00", None),
            ("BUY", "2025-03-10", "5000", "-5000.00", BOND_B),
            ("DEPOSIT", "2025-06-20", "0", "4000.00", None),
            ("BUY", "2025-06-20", "1867.178", "-4000.00", FUND_X),
            ("INTEREST", "2025-09-15", "0", "100.00", BOND_B),
            ("SELL", "2026-02-02", "-100", "4400.00", FUND_X),
            ("WITHDRAWAL", "2026-02-02", "0", "-4400.00", None),
            ("INTEREST", "2026-03-15", "0", "100.00", BOND_B),
            ("DEPOSIT", "2026-04-05", "0", "1500.00", None),
            ("WITHDRAWAL", "2026-04-10", "0", "-200.00", None),
            ("INTEREST", "2026-04-15", "0", "100.00", BOND_B),
            ("TAX", "2026-04-15", "0", "-12.50", BOND_B),
        )

    def test_the_kinds_set_becomes_these_transactions(self, tmp_path_factory):
        """The maturity of 40500.00 closes 40000 held: the SELL is the principal at par (40000.00), the 500.00 above par is its own INTEREST,
        and the leg is the principal only. The maturity of a bond with no known nominal is one SELL of the whole 1000.00 and a leg of 1000.00."""
        assert tx_tuples(run_of("no_account_kinds", tmp_path_factory).output) == expected(
            ("ADJUSTMENT", "2026-01-02", "40000", None, BOND_A),
            ("DEPOSIT", "2026-01-05", "0", "250.00", None),
            ("BUY", "2026-01-05", "5000", "-250.00", BOND_B),
            ("SELL", "2026-01-06", "-100", "150.00", FUND_R_SEC),
            ("WITHDRAWAL", "2026-01-06", "0", "-150.00", None),
            ("INTEREST", "2026-01-07", "0", "93.75", BOND_A),
            ("SELL", "2026-01-08", "-40000", "40000.00", BOND_A),
            ("INTEREST", "2026-01-08", "0", "500.00", BOND_A),
            ("WITHDRAWAL", "2026-01-08", "0", "-40000.00", None),
            ("DEPOSIT", "2026-01-09", "0", "300.00", None),
            ("BUY", "2026-01-09", "100", "-300.00", "USD BOND 1/1/2030"),
            ("SELL", "2026-01-10", "-40000", "1000.00", "BTP LONE 1/1/2031"),
            ("WITHDRAWAL", "2026-01-10", "0", "-1000.00", None),
            ("WITHDRAWAL", "2026-02-10", "0", "-1.00", None),
            ("WITHDRAWAL", "2026-02-20", "0", "-2.00", None),
        )

    def test_nothing_is_rejected_and_nothing_asks_the_user(self, tmp_path_factory):
        for name in ("history", "no_account_kinds"):
            output = run_of(name, tmp_path_factory).output
            assert output.validation_issues == [], name
            assert all(tx.broker_id == BROKER_ID for tx in output.transactions), name
        assert run_of("history", tmp_path_factory).output.field_todos == []

    def test_every_transaction_of_a_no_account_row_has_the_tag_and_no_other_has_it(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        tagged = [tx for tx in output.transactions if NO_ACCOUNT_TAG in (tx.tags or [])]
        assert {tx.date for tx in tagged} == {d(day) for day in ("2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09", "2026-01-10")}
        untagged = [tx for tx in output.transactions if NO_ACCOUNT_TAG not in (tx.tags or [])]
        assert sorted((tx.type.value, tx.date.isoformat()) for tx in untagged) == [("ADJUSTMENT", "2026-01-02"), ("WITHDRAWAL", "2026-02-10"), ("WITHDRAWAL", "2026-02-20")]
        assert len(tagged) == 12  # buy 2, redeem 2, coupon 1, maturity 3 (SELL, premium, leg), USD buy 2, lone maturity 2

    def test_the_main_row_keeps_its_description_and_ends_with_the_marker(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        buy, coupon, redeem = one_tx(output, type="BUY", date="2026-01-05"), one_tx(output, type="INTEREST", date="2026-01-07"), one_tx(output, type="SELL", date="2026-01-06")
        assert buy.description == f"ACQ.CONT.SU MERC.: {BOND_B}{NO_ACCOUNT_MARK}"
        assert coupon.description == f"CEDOLA: {BOND_A}{NO_ACCOUNT_MARK}"
        assert redeem.description == f"FONDI: RIMBORSO: {FUND_R_SEC}{NO_ACCOUNT_MARK}"
        for tx in (buy, coupon, redeem):
            assert tx.tags == ["import", "credit_agricole", NO_ACCOUNT_TAG]
            assert (tx.ref, tx.parent_ref, tx.link_uuid) == (None, None, None)

    def test_the_maturity_and_its_premium_end_with_the_marker(self, tmp_path_factory):
        """The maturity's long description (the nominal and the premium) and the premium's own end with the marker; the tag follows
        ``import`` and ``credit_agricole`` (the premium also keeps ``maturity_premium``: where the two extra tags sit is not pinned)."""
        output = run_of("no_account_kinds", tmp_path_factory).output
        sale, premium = one_tx(output, type="SELL", date="2026-01-08"), one_tx(output, type="INTEREST", date="2026-01-08")
        assert sale.description.startswith(f"TITOLI SCADUTI: {BOND_A} (redeemed at par")
        assert sale.description.endswith(NO_ACCOUNT_MARK)
        assert sale.tags == ["import", "credit_agricole", NO_ACCOUNT_TAG]
        assert premium.description.startswith("[TITOLI SCADUTI — premio/rivalutazione a scadenza]")
        assert premium.description.endswith(NO_ACCOUNT_MARK)
        assert premium.tags[:2] == ["import", "credit_agricole"]
        assert {NO_ACCOUNT_TAG, "maturity_premium"} <= set(premium.tags)
        assert (premium.cash.amount, sale.cash.amount) == (Decimal("500.00"), Decimal("40000.00"))

    def test_a_purchase_has_a_deposit_before_it_a_redemption_a_withdrawal_after_it(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        buy, deposit = one_tx(output, type="BUY", date="2026-01-05"), one_tx(output, type="DEPOSIT", date="2026-01-05")
        assert position_of(output, deposit) < position_of(output, buy)
        assert (deposit.date, deposit.cash.amount, deposit.cash.code, deposit.asset_id, deposit.quantity) == (buy.date, -buy.cash.amount, buy.cash.code, None, 0)
        assert deposit.description == f"Cassa neutra: ACQ.CONT.SU MERC.: {BOND_B}{NO_ACCOUNT_MARK}"
        assert deposit.tags == ["import", "credit_agricole", NO_ACCOUNT_TAG]
        assert (deposit.ref, deposit.parent_ref, deposit.link_uuid) == (None, None, None)

        sale, withdrawal = one_tx(output, type="SELL", date="2026-01-06"), one_tx(output, type="WITHDRAWAL", date="2026-01-06")
        assert position_of(output, withdrawal) > position_of(output, sale)
        assert (withdrawal.date, withdrawal.cash.amount, withdrawal.cash.code, withdrawal.asset_id, withdrawal.quantity) == (sale.date, -sale.cash.amount, sale.cash.code, None, 0)
        assert withdrawal.description == f"Cassa neutra: FONDI: RIMBORSO: {FUND_R_SEC}{NO_ACCOUNT_MARK}"
        assert withdrawal.tags == ["import", "credit_agricole", NO_ACCOUNT_TAG]
        assert (withdrawal.ref, withdrawal.parent_ref, withdrawal.link_uuid) == (None, None, None)

    def test_the_leg_of_a_maturity_is_the_principal_only_the_premium_has_none(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        sale = one_tx(output, type="SELL", date="2026-01-08")
        legs = [tx for tx in legs_of(output) if tx.date == d("2026-01-08")]
        assert len(legs) == 1, "one leg for the maturity: the premium is real money and has none"
        assert (legs[0].type, legs[0].cash.amount) == (TransactionType.WITHDRAWAL, Decimal("-40000.00"))
        assert position_of(output, legs[0]) > position_of(output, sale)
        assert legs[0].description == f"Cassa neutra: TITOLI SCADUTI: {BOND_A}{NO_ACCOUNT_MARK}"
        assert sale.cash.amount + legs[0].cash.amount == 0

    def test_a_maturity_of_an_unknown_nominal_has_a_leg_of_the_whole_amount(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        sale, leg = one_tx(output, type="SELL", date="2026-01-10"), one_tx(output, type="WITHDRAWAL", date="2026-01-10")
        assert (sale.cash.amount, leg.cash.amount) == (Decimal("1000.00"), Decimal("-1000.00"))
        assert [tx.type.value for tx in output.transactions if tx.date == d("2026-01-10")] == ["SELL", "WITHDRAWAL"], "no premium: the whole amount is the SELL"
        assert position_of(output, leg) > position_of(output, sale)

    def test_a_coupon_is_the_net_amount_one_interest_and_no_leg(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        on_the_day = [tx for tx in output.transactions if tx.date == d("2026-01-07")]
        assert [(tx.type.value, tx.cash.amount) for tx in on_the_day] == [("INTEREST", Decimal("93.75"))]

    def test_the_leg_is_in_the_currency_of_its_row(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        buy, deposit = one_tx(output, type="BUY", date="2026-01-09"), one_tx(output, type="DEPOSIT", date="2026-01-09")
        assert (buy.cash.code, deposit.cash.code, deposit.cash.amount) == ("USD", "USD", Decimal("300.00"))

    def test_the_leg_is_dated_on_the_operation_day_not_on_the_value_day(self, tmp_path_factory):
        """The USD purchase is ordered on 01-09 and valued 01-13 (premise read back from the file): the BUY and its DEPOSIT are on 01-09."""
        run = run_of("no_account_kinds", tmp_path_factory)
        row = pick(read_securities(run.members[ROLE_SECURITIES][0]).rows, name="USD BOND 1/1/2030")
        assert (row.op, row.value) == (d("2026-01-09"), d("2026-01-13"))
        assert [(tx.type.value, tx.date) for tx in run.output.transactions if tx.date in (d("2026-01-09"), d("2026-01-13"))] == [("DEPOSIT", d("2026-01-09")), ("BUY", d("2026-01-09"))]

    def test_a_maturity_whose_nominal_is_derived_from_the_price_keeps_its_todo_on_the_sell(self, tmp_path_factory):
        """The realistic unknown nominal: no transfer in the file, a price of 100.40 and a quantity of 0 (as the bank writes it). The SELL is
        the derived par (40000.00), the 160.00 above it is the premium (real money, no leg), the leg is the SELL's cash. The purchase
        before it adds a DEPOSIT to the output, so the todo's ``tx_index`` must still be the SELL's, not the one the insertion moved."""
        output = run_of("no_account_derived", tmp_path_factory).output
        assert tx_tuples(output) == expected(
            ("DEPOSIT", "2026-01-05", "0", "250.00", None),
            ("BUY", "2026-01-05", "5000", "-250.00", BOND_B),
            ("SELL", "2026-01-08", "-40000", "40000.00", BOND_A),
            ("INTEREST", "2026-01-08", "0", "160.00", BOND_A),
            ("WITHDRAWAL", "2026-01-08", "0", "-40000.00", None),
            ("WITHDRAWAL", "2026-02-10", "0", "-1.00", None),
            ("WITHDRAWAL", "2026-02-20", "0", "-2.00", None),
        )
        sale = one_tx(output, type="SELL")
        assert [(todo.reason_code, todo.field) for todo in output.field_todos if output.transactions[todo.tx_index] is sale] == [("derived_quantity", "quantity")]
        assert len(output.field_todos) == 1, "one todo, and it is the SELL's"

    def test_a_maturity_the_sell_of_which_is_rejected_leaves_no_leg_behind(self, tmp_path_factory):
        """A maturity with a quantity of 0, no price and no position cannot make a SELL (a SELL needs a quantity below zero: the validation
        issue ``qtyNegative``, today's behaviour for any row). The leg balances that SELL: with no SELL there must be no leg, or the cash
        would be wrong by the whole amount. DESIGN POINT for the caller: the row is still a ``no_account`` row and is still counted."""
        output = run_of("no_account_zero_quantity", tmp_path_factory).output
        assert [issue.code for issue in output.validation_issues] == ["qtyNegative"]
        assert [(tx.type.value, tx.date.isoformat()) for tx in output.transactions if tx.date == d("2026-01-10")] == []
        assert not [tx for tx in legs_of(output) if tx.date == d("2026-01-10")]

    def test_a_no_account_row_and_its_leg_share_the_title_only_on_the_row(self, tmp_path_factory):
        output = run_of("history", tmp_path_factory).output
        names = names_of(output)
        titles = {tx.asset_id for tx in output.transactions if names.get(tx.asset_id) == BOND_B}
        assert len(titles) == 1 and None not in titles, "the transfer, the purchase, the coupons and the pair are one asset"
        assert {tx.asset_id for tx in output.transactions if tx.description.startswith("Cassa neutra")} == {None}

    @pytest.mark.parametrize("name", ["full", "coupons", "hole_securities", "parity", "typed"])
    def test_pairs_rows_in_a_hole_and_account_rows_never_get_the_tag_the_marker_or_a_leg(self, tmp_path_factory, name):
        """A pair, an ``in_gap`` row and an account row keep their transactions exactly: no tag, no marker, no neutral leg."""
        output = run_of(name, tmp_path_factory).output
        assert output.transactions, name
        assert not [tx for tx in output.transactions if NO_ACCOUNT_TAG in (tx.tags or [])], name
        assert not [tx for tx in output.transactions if NO_ACCOUNT_MARK in (tx.description or "")], name
        assert not legs_of(output), name

    def test_an_in_gap_row_is_imported_without_a_leg(self, tmp_path_factory):
        """The coupon (+62.50) and the purchase (-100.00) inside February's hole: the correction at the end of the hole takes what is left."""
        output = run_of("hole_securities", tmp_path_factory).output
        assert [tx.description for tx in output.transactions if tx.date in (d("2026-02-10"), d("2026-02-12"))] == [f"CEDOLA: {BOND_A}", f"ACQ.CONT.SU MERC.: {BOND_B}"]

    # -- the notice ---------------------------------------------------------------------------------------------------------

    def test_one_info_notice_counts_the_rows_not_the_legs(self, tmp_path_factory):
        output = run_of("history", tmp_path_factory).output
        (notice,) = [item for item in output.warnings if item.code == "ca_no_account_neutral"]
        assert notice.severity == "info"
        assert notice.context == {"count": 5}  # the five rows: not the transfer, not the pair, not the three legs
        kinds = run_of("no_account_kinds", tmp_path_factory).output
        (other,) = [item for item in kinds.warnings if item.code == "ca_no_account_neutral"]
        assert other.context == {"count": 6}  # six rows, five legs: the coupon has none, the maturity with a premium has one

    def test_the_evidence_is_one_securities_table_with_a_line_number_per_row(self, tmp_path_factory):
        run = run_of("history", tmp_path_factory)
        (notice,) = [item for item in run.output.warnings if item.code == "ca_no_account_neutral"]
        (table,) = notice.evidence
        assert table.title == "Titoli"
        assert table.headers == list(SECURITIES_EVIDENCE_HEADERS)
        assert table.comment and table.comment.strip()
        by_day = {row.op: row for row in read_securities(HISTORY_SECURITIES).rows}
        assert table.rows == [[by_day[d(day)].cells.get(label, "") for label in SECURITIES_EVIDENCE_HEADERS] for day in HISTORY_NO_ACCOUNT_DAYS]
        assert [row[1] for row in table.rows] == [BOND_B, FUND_X, BOND_B, FUND_X, BOND_B]
        assert table.row_numbers == line_numbers_where(run.path, "lf_reason", "no_account")
        assert len(table.row_numbers) == len(table.rows) == 5

    def test_the_row_left_out_by_lack_of_a_controvalore_is_not_in_the_notice(self, tmp_path_factory):
        output = run_of("excluded", tmp_path_factory).output
        (notice,) = [item for item in output.warnings if item.code == "ca_no_account_neutral"]
        assert notice.context == {"count": 1}
        assert [row[1] for row in notice.evidence[0].rows] == ["EARLY BOND 1/1/2030"]
        left_out = [item for item in output.warnings if item.code == "excluded_outside_cash_coverage"]
        assert [(item.context, [row[1] for row in item.evidence[0].rows]) for item in left_out] == [({"count": 1, "reason": "outside_cash_coverage"}, ["NO CTV BOND 1/1/2030"])]

    @pytest.mark.parametrize("name", ["full", "coupons", "hole_securities", "parity", "typed", "straddle"])
    def test_without_a_no_account_row_there_is_no_notice(self, tmp_path_factory, name):
        assert "ca_no_account_neutral" not in notice_codes(run_of(name, tmp_path_factory).output), name

    def test_the_rows_are_no_longer_reported_as_left_out(self, tmp_path_factory):
        """Before IP-1 the five rows of the history set were five ``outside_cash_coverage`` lines in one warning."""
        codes = notice_codes(run_of("history", tmp_path_factory).output)
        assert "excluded_outside_cash_coverage" not in codes
        assert not [code for code in codes if code.startswith("excluded_")], codes

    def test_the_checkpoints_and_the_verification_of_the_history_set(self, tmp_path_factory):
        output = run_of("history", tmp_path_factory).output
        opening = checkpoint_at(output, "2026-03-31")
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [d("2026-03-31")]
        assert (opening.kind, cash_of(opening.cash)) == ("opening", {"EUR": Decimal("3000.00")})
        names = names_of(output)
        assert {names[position.asset_id]: (position.quantity, position.exactness) for position in opening.positions} == {BOND_B: (Decimal("6000"), "exact")}
        assert [(item.as_of, cash_of(item.cash)) for item in output.verifications] == [(d("2026-04-30"), {"EUR": Decimal("4387.50")})]
        bond_assets = {tx.asset_id for tx in output.transactions if names.get(tx.asset_id) == BOND_B}
        assert {position.asset_id for position in opening.positions} == bond_assets


# =============================================================================
# F. THE CASH ON THE REAL PATH: the rule the balance validator applies
# =============================================================================


def as_cash_rows(items: Sequence[Any]) -> List[SimpleNamespace]:
    """The shape ``cash_movement_from_transaction`` reads (a stored transaction's ``id``, ``type``, ``date``, ``broker_id``,
    ``asset_id``, ``currency`` and ``amount``), from the ``TXCreateItem`` of a parse or of a gap-fix proposal."""
    return [SimpleNamespace(id=index, type=tx.type, date=tx.date, broker_id=tx.broker_id, asset_id=tx.asset_id, currency=tx.cash.code if tx.cash else None, amount=tx.cash.amount if tx.cash else None, description=tx.description) for index, tx in enumerate(items, start=1)]


class TestNoAccountCashNeverGoesNegative:
    """``balances.py`` judges the END of each day through ``native_cash.first_negative_cash`` over the cash movements of the broker. The
    parse of the history set, with the gap-fix's correction added, passes it, and the balances are the hand figures; without the neutral
    legs the same checker reports the first purchase. The legs are what make it pass."""

    @staticmethod
    def _movements(items: Sequence[Any]) -> List[Any]:
        return [movement for movement in (cash_movement_from_transaction(row) for row in as_cash_rows(items)) if movement is not None]

    @pytest.mark.asyncio
    async def test_the_history_set_never_goes_below_zero_and_the_balances_are_the_hand_figures(self, tmp_path_factory):
        run = run_of("history", tmp_path_factory)
        flow = await first_import(run.output)
        opening = gf_checkpoint(flow.response, "2026-03-31")
        ledger = [*flow.selection, *opening.proposals]
        movements = self._movements(ledger)

        assert first_negative_cash(movements) is None
        by_day = {day: native_balances(movements, as_of=d(day))[BROKER_ID]["EUR"] for day in ("2025-03-10", "2025-06-20", "2025-09-15", "2026-02-02", "2026-03-15", "2026-03-31", "2026-04-05", "2026-04-10", "2026-04-15")}
        assert by_day == {
            "2025-03-10": Decimal("0"),
            "2025-06-20": Decimal("0"),
            "2025-09-15": Decimal("100.00"),
            "2026-02-02": Decimal("100.00"),
            "2026-03-15": Decimal("200.00"),
            "2026-03-31": Decimal("3000.00"),
            "2026-04-05": Decimal("4500.00"),
            "2026-04-10": Decimal("4300.00"),
            "2026-04-15": Decimal("4387.50"),
        }

    @pytest.mark.asyncio
    async def test_without_the_neutral_legs_the_same_checker_reports_the_first_purchase(self, tmp_path_factory):
        """NEGATIVE CONTROL. The legs removed, the cash of the 2025-03-10 purchase (-5000.00) has nothing before it."""
        flow = await first_import(run_of("history", tmp_path_factory).output)
        ledger = [*flow.selection, *gf_checkpoint(flow.response, "2026-03-31").proposals]
        legless = [tx for tx in ledger if not (tx.description or "").startswith("Cassa neutra")]
        assert len(legless) == len(ledger) - 3, "premise: the set has three legs (two purchases, one redemption)"

        hit = first_negative_cash(self._movements(legless))

        assert hit is not None
        assert (hit.day, hit.currency, hit.balance) == (d("2025-03-10"), "EUR", Decimal("-5000.00"))
        assert native_balances(self._movements(legless), as_of=d("2026-03-15"))[BROKER_ID]["EUR"] == Decimal("-4400.00")

    @pytest.mark.asyncio
    async def test_the_gap_fix_proposes_exactly_the_cash_the_history_does_not_explain(self, tmp_path_factory):
        """The ledger holds 200.00 at the end of 2026-03-31 (the two coupons), the opening balance of the account export states 3000.00:
        one DEPOSIT of 2800.00 dated on that day. The opening position of the bond, 6000, is what the transfer and the purchase make:
        no difference. Every verification agrees."""
        run = run_of("history", tmp_path_factory)
        flow = await first_import(run.output)

        assert flow.history_start == d("2025-02-03")
        assert [checkpoint.as_of for checkpoint in flow.kept] == [d("2026-03-31")]
        opening = gf_checkpoint(flow.response, "2026-03-31")
        assert opening.kind == "opening"
        assert gf_cash(opening) == {"EUR": (Decimal("3000.00"), Decimal("200.00"), Decimal("2800.00"))}
        assert gf_proposals(opening) == [("DEPOSIT", Decimal("2800.00"), d("2026-03-31"))]
        assert gf_positions(opening, flow.titles) == {BOND_B: ("exact", Decimal("6000"), Decimal("6000"), Decimal(0))}
        assert [result.as_of for result in flow.response.checkpoints] == [d("2026-03-31")]
        verified = gf_verification(flow.response, "2026-04-30")
        assert (verified.ok, gf_cash(verified)) == (True, {"EUR": money("4387.50")})

    @pytest.mark.asyncio
    async def test_the_kinds_set_never_goes_below_zero_either(self, tmp_path_factory):
        """Every purchase, redemption and maturity of the kinds set ends its day at zero or above; the coupon and the premium stay."""
        output = run_of("no_account_kinds", tmp_path_factory).output
        movements = self._movements(output.transactions)
        assert first_negative_cash(movements) is None
        eur = {day: native_balances(movements, as_of=d(day))[BROKER_ID]["EUR"] for day in ("2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-10", "2026-02-20")}
        assert eur == {"2026-01-05": Decimal("0"), "2026-01-06": Decimal("0"), "2026-01-07": Decimal("93.75"), "2026-01-08": Decimal("593.75"), "2026-01-10": Decimal("593.75"), "2026-02-20": Decimal("590.75")}
        assert native_balances(movements)[BROKER_ID]["USD"] == Decimal("0")


# =============================================================================
# P. THE PLUGIN CONTRACT AND THE PREVIEW OF THE SET (``may_start_late``)
# =============================================================================


class TestAccountMayStartLate:
    """The account export is not needed from the first trade of the securities export: the bank exports a month of it, and what precedes
    is imported from the securities rows (``no_account``). ``coverage_starts_late`` is never raised for it; ``coverage_ends_early`` is."""

    def test_only_the_account_role_may_start_late(self):
        roles = {role.code: role for role in ca_plugin().report_roles}
        assert (roles[ROLE_SECURITIES].may_start_late, roles[ROLE_ACCOUNT].may_start_late) == (False, True)

    def test_the_history_sample_set_is_declared_third(self):
        sets = ca_plugin().test_sample_sets
        assert sets[2] == {ROLE_SECURITIES: [HISTORY_SECURITIES.name], ROLE_ACCOUNT: [HISTORY_ACCOUNT.name]}

    @staticmethod
    def _preview(work: Work, monkeypatch: pytest.MonkeyPatch, files: Sequence[Path]) -> Any:
        """``build_preview`` of the files uploaded together, through the real storage redirected to a temporary folder."""
        monkeypatch.setattr(storage, "get_broker_reports_dir", lambda: work.folder / "reports")
        (work.folder / "reports").mkdir()
        members = [storage.save_uploaded_file(path.read_bytes(), path.name, user_id=1, broker_id=BROKER_ID) for path in files]
        return brim_report_sets.build_preview(ca_plugin(), members, broker_id=BROKER_ID, plugin_code=PLUGIN_CODE, batch_id="ip1", history_start=None, gap_fix_dates=[])

    def test_the_history_set_raises_neither_coverage_warning(self, work, monkeypatch):
        """The account starts on 2026-04-01 for securities rows from 2025-02-03 and ends on 04-30 after the last of them (04-15)."""
        preview = self._preview(work, monkeypatch, [HISTORY_SECURITIES, HISTORY_ACCOUNT])
        assert not [notice.code for notice in preview.warnings if notice.code.startswith("coverage_")]
        assert preview.complete is True

    def test_an_account_that_ends_before_the_last_trade_still_warns(self, work, monkeypatch):
        securities = work.sec([coupon_sec("2026-04-01", "10.00", name="FIRST"), coupon_sec("2026-04-20", "20.00", name="LAST")], "xlsx")
        account = work.acc([pos_acc("2026-04-02", "-1.00")], "xlsx", opening="100.00", closing="99.00", date_from="2026-04-01", date_to="2026-04-10")
        preview = self._preview(work, monkeypatch, [securities, account])
        found = [notice for notice in preview.warnings if notice.code.startswith("coverage_")]
        assert [notice.code for notice in found] == ["coverage_ends_early"]
        assert (found[0].context["role"], found[0].context["covered_role"]) == (ROLE_ACCOUNT, ROLE_SECURITIES)


# =============================================================================
# IP-1 FOLLOW-UP (15/12/2026) — no_account ONLY WHERE NO ACCOUNT EXPORT BOUNDS THE STRETCH
# =============================================================================
#
# An independent review of the first cut found holes: a row is ``no_account`` only when nothing bounds its days. It stays
# ``outside_cash_coverage`` when:
#   (a) its operation day or value day lies inside the period an account file DECLARES (Data dal .. Data al), even if that file's
#       balances do not add up and the days it covers are only its first row .. its last row;
#   (b) one of its days lies inside ANY interval between two consecutive statements (``start.as_of < day <= end.as_of``), whatever
#       its kind: closed with no rows, hole, broken. The day equal to the START of an interval is not inside it;
#   (c) its later day is after the last covered day: ``not_yet_settled`` when the VALUE day is after it (as today); when only the
#       operation day is after it and the value day is an earlier, uncovered day, ``outside_cash_coverage``;
#   (d) no day is covered although statements exist (every account file states balances, holds no row and does not close): the rows
#       after the last ``Data al`` are ``not_yet_settled``, the rows inside the period follow the hole rule, the rows before the first
#       statement stay ``no_account``.
# What stays ``no_account`` is guarded below: a day before the first statement, and the eve the first statement states.


def january_march_closed(work: Work) -> List[Path]:
    """Two XLSX whose balances add up (January closes at 1000.00, March opens at 1000.00), with nothing in February: that stretch is
    ``closed`` with no rows (statements 2026-01-31 and 2026-02-28)."""
    jan = account_xlsx(work, [pos_acc("2026-01-10", "-500.00")], opening="1500.00", date_from="2026-01-01", date_to="2026-01-31")
    mar = account_xlsx(work, [pos_acc("2026-03-10", "-100.00")], opening="1000.00", date_from="2026-03-01", date_to="2026-03-31")
    return [jan, mar]


def january_february_broken_march(work: Work) -> List[Path]:
    """January closes (1000.00 at 01-31). February states 1000.00 -> 900.00 but its two rows sum to -70.00 (a stretch that does not
    add up: ``broken``), it covers only its rows, 02-05 .. 02-10. March opens at 900.00 and closes. So 02-15 is no file's day, inside the
    broken stretch, and not after the last covered day."""
    jan = account_xlsx(work, [pos_acc("2026-01-10", "-500.00")], opening="1500.00", date_from="2026-01-01", date_to="2026-01-31")
    feb = work.acc([pos_acc("2026-02-05", "-50.00"), pos_acc("2026-02-10", "-20.00", "b")], "xlsx", opening="1000.00", closing="900.00", date_from="2026-02-01", date_to="2026-02-28")
    mar = account_xlsx(work, [pos_acc("2026-03-10", "-100.00")], opening="900.00", date_from="2026-03-01", date_to="2026-03-31")
    return [jan, feb, mar]


def broken_quarter(work: Work) -> Path:
    """One XLSX for 2026-01-01 .. 2026-03-31, opening 3000.00, closing 2500.00, three payments summing to -400.00: 3000 - 400 is 2600,
    so the balances do not add up (one ``broken`` stretch) and the file covers only 01-05 .. 03-20, its first and last row."""
    rows = [pos_acc("2026-01-05", "-100.00"), pos_acc("2026-02-10", "-200.00", "b"), pos_acc("2026-03-20", "-100.00", "c")]
    return work.acc(rows, "xlsx", opening="3000.00", closing="2500.00", date_from="2026-01-01", date_to="2026-03-31")


def only_balances(work: Work) -> Path:
    """An XLSX that states 1000.00 on the eve of 2026-01-01 and 900.00 on 2026-01-31 and holds no row: it does not close, so it covers
    no day at all, and the stretch is a ``hole``."""
    return work.acc([], "xlsx", opening="1000.00", closing="900.00", date_from="2026-01-01", date_to="2026-01-31")


@builder("no_account_declared")
def _no_account_declared(work: Work) -> Dict[str, List[Path]]:
    """A purchase of 5000.00 on 01-02, a day inside the declared period of ``broken_quarter`` that no row covers."""
    return set_of([work.sec([buy_sec("2026-01-02", "5000.00")])], [broken_quarter(work)])


class TestNoAccountStaysExcludedWhereTheBalancesDecide:
    """``no_account`` is for rows nothing bounds; where a statement or a declared period bounds the stretch the old rule stays."""

    # -- (a) the declared period ------------------------------------------------------------------------------------------------

    @pytest.mark.parametrize(
        ("op", "value"),
        [("2026-01-02", SAME), ("2025-12-20", "2026-01-02")],
        ids=["the-operation-day-is-inside", "the-value-day-is-inside"],
    )
    def test_a_day_inside_the_declared_period_of_a_file_that_does_not_add_up_is_not_no_account(self, work, op, value):
        """01-02 is before the first row (01-05), so no day of it is covered, but the file declares 01-01 .. 03-31 and states 3000.00 on
        the eve and 2500.00 at the end: the bank has a say about these days, the securities export is not the only record."""
        row = Sec(op, "BOUNDED BOND", "ACQ.CONT.SU MERC.", "100", "5000.00", value)
        analysis = work.analysis(sec=[work.sec([row])], acc=[broken_quarter(work)])
        assert analysis.cash_spans == [(d("2026-01-05"), d("2026-03-20"))], "premise: the file covers only its rows"
        assert [(interval.start.as_of, interval.end.as_of, interval.kind) for interval in analysis.intervals] == [(d("2025-12-31"), d("2026-03-31"), "broken")]
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_a_day_inside_the_declared_period_of_a_file_that_states_no_balance_is_not_no_account(self, work):
        """The period is declared (``Data dal`` .. ``Data al``) but no balance is: no statement, so (b) cannot decide: (a) does."""
        account = work.acc([pos_acc("2026-01-05", "-100.00"), pos_acc("2026-03-20", "-100.00", "c")], "xlsx", date_from="2026-01-01", date_to="2026-03-31")
        analysis = work.analysis(sec=[work.sec([buy_sec("2026-01-02", "5000.00")])], acc=[account])
        assert analysis.statements == [] and analysis.account_files[0].testata.declared == (d("2026-01-01"), d("2026-03-31")), "premise"
        assert analysis.cash_spans == [(d("2026-01-05"), d("2026-03-20"))], "premise: the file covers only its rows"
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_the_parse_of_such_a_row_imports_no_purchase_and_no_deposit(self, tmp_path_factory):
        """Before: a BUY of 5000.00 and a DEPOSIT of 5000.00 invented before an account that states 3000.00 on the eve."""
        output = run_of("no_account_declared", tmp_path_factory).output
        assert txs_of(output, type="WITHDRAWAL")  # presence barrier: the account's payments are imported
        assert not txs_of(output, type="DEPOSIT") and not txs_of(output, type="BUY")
        assert "ca_no_account_neutral" not in notice_codes(output)
        assert "excluded_outside_cash_coverage" in notice_codes(output)

    # -- (b) any interval between two statements --------------------------------------------------------------------------------

    @pytest.mark.parametrize(
        ("op", "value"),
        [("2026-02-15", SAME), ("2025-12-15", "2026-02-15")],
        ids=["the-operation-day-is-inside", "the-value-day-is-inside"],
    )
    def test_a_day_inside_a_closed_stretch_with_no_rows_is_not_no_account(self, work, op, value):
        """January closes at 1000.00, March opens at 1000.00: February is a stretch the bank states to be empty of net change. A coupon
        in it is a row the bank would have shown; it is not an unknown to be covered by a neutral leg."""
        row = Sec(op, BOND_A, "CEDOLA", "40000", "100.00", value)
        analysis = work.analysis(sec=[work.sec([row])], acc=january_march_closed(work))
        assert [(interval.start.as_of, interval.end.as_of, interval.kind) for interval in analysis.intervals if interval.start.as_of == d("2026-01-31")] == [(d("2026-01-31"), d("2026-02-28"), "closed")]
        assert not analysis.holes, "premise: a closed stretch is not a hole"
        assert not analysis._covered(d("2026-02-15")), "premise: no file covers the day"
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_a_day_inside_a_broken_stretch_after_the_opening_is_not_no_account(self, work):
        analysis = work.analysis(sec=[work.sec([coupon_sec("2026-02-15", "100.00")])], acc=january_february_broken_march(work))
        assert [interval.kind for interval in analysis.broken] == ["broken"] and analysis.broken[0].start.as_of == d("2026-01-31"), "premise: February does not add up"
        assert not analysis._covered(d("2026-02-15")), "premise: 02-15 is no file's day"
        assert analysis.cash_spans[-1][1] > d("2026-02-15"), "premise: it is not after the last covered day"
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    @pytest.mark.parametrize("day", ["2025-11-10", "2025-12-31"], ids=["before-the-first-statement", "the-eve-the-first-statement-states"])
    def test_a_day_no_statement_bounds_stays_no_account(self, work, day):
        """Guard (green today and after). The first statement states the eve of 2026-01-01, 2025-12-31: that day is the START of the first
        interval, which is not inside it (``start < day <= end``); and everything before it has no balance at all."""
        analysis = work.analysis(sec=[work.sec([coupon_sec(day, "100.00")])], acc=january_march_closed(work))
        assert analysis.statements, "premise: the set states balances"
        assert outcome_of(analysis.securities[0]) == ("standalone", "no_account")

    # -- (c) the later day is after the last covered day ------------------------------------------------------------------------

    def test_an_operation_day_after_the_last_covered_day_with_an_uncovered_value_day_before_is_not_no_account(self, work):
        """Ordered on 04-20 and valued 01-05 (before the one February export): the later day is past everything the files cover, so the
        row is not known to lie outside the files: it is left out, as before the rule (it is not ``not_yet_settled``: the value day is
        not after the last covered day)."""
        february = account_xlsx(work, [pos_acc("2026-02-10", "-100.00")], opening="1000.00", date_from="2026-02-01", date_to="2026-02-28")
        row = Sec("2026-04-20", "OP AFTER VALUE BEFORE", "CEDOLA", "1", "10.00", "2026-01-05")
        analysis = work.analysis(sec=[work.sec([row])], acc=[february])
        assert analysis.cash_spans == [(d("2026-02-01"), d("2026-02-28"))]
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")

    def test_both_days_after_the_last_covered_day_stay_not_yet_settled(self, work):
        """Guard (green today and after)."""
        february = account_xlsx(work, [pos_acc("2026-02-10", "-100.00")], opening="1000.00", date_from="2026-02-01", date_to="2026-02-28")
        analysis = work.analysis(sec=[work.sec([coupon_sec("2026-04-20", "10.00")])], acc=[february])
        assert outcome_of(analysis.securities[0]) == ("excluded", "not_yet_settled")

    def test_a_covered_value_day_with_an_operation_day_after_the_last_covered_day_has_no_counterpart(self, work):
        """Guard (green today and after): the value day is a day the file covers, and the file has no row for it."""
        february = account_xlsx(work, [pos_acc("2026-02-10", "-100.00")], opening="1000.00", date_from="2026-02-01", date_to="2026-02-28")
        row = Sec("2026-04-20", "OP AFTER VALUE COVERED", "CEDOLA", "1", "10.00", "2026-02-20")
        analysis = work.analysis(sec=[work.sec([row])], acc=[february])
        assert outcome_of(analysis.securities[0]) == ("excluded", "no_counterpart")

    # -- (d) statements, but no covered day -------------------------------------------------------------------------------------

    def test_balances_without_a_covered_day_leave_no_account_only_to_what_precedes_them(self, work):
        """Every file states balances, holds no row and does not close: no day is covered. Before the first statement, no_account; inside
        the stated period the hole rule (``in_gap``); after ``Data al`` (2026-01-31) the row is not settled yet."""
        rows = [
            coupon_sec("2025-11-10", "11.00", name="BEFORE"),
            coupon_sec("2025-12-31", "10.00", name="EVE"),
            coupon_sec("2026-01-15", "12.00", name="INSIDE"),
            coupon_sec("2026-01-31", "14.00", name="LAST DAY"),
            coupon_sec("2026-02-10", "13.00", name="AFTER"),
        ]
        analysis = work.analysis(sec=[work.sec(rows)], acc=[only_balances(work)])
        assert analysis.cash_spans == [] and [interval.kind for interval in analysis.intervals] == ["hole"], "premise: statements, no covered day"
        found = {row.name: outcome_of(row) for row in analysis.securities}
        assert found == {
            "BEFORE": ("standalone", "no_account"),
            "EVE": ("standalone", "no_account"),
            "INSIDE": ("standalone", "in_gap"),
            "LAST DAY": ("standalone", "in_gap"),
            "AFTER": ("excluded", "not_yet_settled"),
        }

    def test_balances_without_a_covered_day_and_a_row_without_a_controvalore(self, work):
        """Guard (green today and after): a row that states no money is never ``no_account``, whatever the days."""
        row = Sec("2025-11-10", "NO CTV", "CEDOLA", "100", "")
        analysis = work.analysis(sec=[work.sec([row])], acc=[only_balances(work)])
        assert outcome_of(analysis.securities[0]) == ("excluded", "outside_cash_coverage")


# =============================================================================
# THE BOOKING OF A REFUSED no_account PURCHASE
# =============================================================================


@builder("no_account_refused_buy")
def _no_account_refused_buy(work: Work) -> Dict[str, List[Path]]:
    """Two purchases on 01-05 of one title for the same 250.00: the first complete, the second with an empty ``Quantità`` (a BUY needs a
    quantity above zero: the row is refused). Both are no_account rows; their DEPOSITs are the same transaction down to the last field."""
    rows = [buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000"), Sec("2026-01-05", BOND_B, "ACQ.CONT.SU MERC.", "", "250.00")]
    accs = [pos_acc("2026-02-10", "-1.00"), pos_acc("2026-02-20", "-2.00", "c")]
    return set_of([work.sec(rows)], [work.acc(accs)])


class TestARefusedNoAccountPurchaseTakesItsOwnLegAway:
    def test_the_output_keeps_the_deposit_of_the_accepted_purchase_before_its_buy(self, tmp_path_factory):
        """The refused row's leg is written first and removed when the BUY is refused. Two DEPOSITs equal field by field must not be
        confused: what stays is the pair of the accepted row, in the order DEPOSIT then BUY, and no other DEPOSIT."""
        output = run_of("no_account_refused_buy", tmp_path_factory).output
        assert [issue.code for issue in output.validation_issues] == ["qtyPositive"], "premise: exactly one row is refused"
        on_the_day = [(position, tx) for position, tx in enumerate(output.transactions) if tx.date == d("2026-01-05")]
        assert [tx.type.value for _position, tx in on_the_day] == ["DEPOSIT", "BUY"], "the DEPOSIT of the accepted purchase, then its BUY, and nothing else"
        deposit, buy = on_the_day[0][1], on_the_day[1][1]
        assert (deposit.cash.amount, buy.cash.amount, buy.quantity) == (Decimal("250.00"), Decimal("-250.00"), Decimal("5000"))
        assert len(txs_of(output, type="DEPOSIT")) == 1
        assert not [tx for tx in output.transactions if tx.type.value == "DEPOSIT" and tx.date != d("2026-01-05")]


# =============================================================================
# IP-2 (15/12/2026) — THE OPENING IS COMPUTED WHEN ACCOUNT ROWS PRECEDE THE FIRST BALANCE
# =============================================================================
#
# Today the opening truth point is the earliest ``Saldo Iniziale`` that opens a closed or hole stretch, dated on the eve of that file's
# ``Data dal``. When account rows exist BEFORE that day (an export without balances, a CSV, then an Excel with balances) the gap-fix
# puts the opening correction on the Excel's eve, so the ledger's cash of those earlier rows runs below zero before it.
#
# The rule (developer decision D3): when the first covered stretch ``cash_spans[0] = (first, last)`` starts before the stated opening
# and reaches it with no interruption (``first <= opening_statement.as_of <= last``), the opening MOVES to ``E = first - 1 day`` and
# its cash is COMPUTED: ``stated(E) = declared opening - sum(every kept account row with E < op <= opening_statement.as_of, in the
# statement's currency)``; ``in_flight(E)`` is added as ever; the positions are those at E. The declared statement becomes a
# VERIFICATION at its own date. Rows with op <= E are ``before``, later rows ``window``. The truth_cash line says
# ``lf_proof = computed:<declared date>`` and the parse emits one warning ``opening_balance_computed``.
#
# NOT computed, everything exactly as before: (a) no account balance at all, (b) ``first`` after the opening day (the Excel is first),
# (c) the first covered stretch ends before the opening day, (d) an unreadable amount among the rows in (E, as_of], (e) no opening.
#
# The oracle is the hand figures below, never the output of the code.

EARLY_EVE = d("2026-01-04")  # the eve of the first covered day (2026-01-05) of the early sample set
EARLY_DECLARED = d("2026-02-28")  # the eve of the Excel's Data dal
EARLY_SECURITIES = SAMPLE_DIR / "credit_agricole-early-securities.xlsx"
EARLY_ACCOUNT_CSV = SAMPLE_DIR / "credit_agricole-early-account-1.csv"
EARLY_ACCOUNT_XLSX = SAMPLE_DIR / "credit_agricole-early-account-2.xlsx"
NOT_COMPUTED = "opening_balance_computed"
REPLACES_OPENING = "replaces_opening"  # ``lf_proof`` of the verification line of the stated opening day when the opening is computed


def early_analysis() -> Analysis:
    return Analysis({ROLE_SECURITIES: [EARLY_SECURITIES], ROLE_ACCOUNT: [EARLY_ACCOUNT_CSV, EARLY_ACCOUNT_XLSX]})


@builder("early")
def _early(work: Work) -> Dict[str, List[Path]]:
    """The early sample set as shipped. CSV rows 01-05 -300.00, 01-20 +2000.00, 02-10 coupon +87.50 (paired), 02-28 -100.00; the Excel
    states 2500.00 on 02-28 (period 03-01 .. 03-31) and 4587.50 at the end; one transfer in of 1000 on 01-02.

    Hand figures: first covered day 01-05, so E = 01-04; the rows after E up to 02-28 sum to -300 + 2000 + 87.50 - 100 = 1687.50; the
    computed cash at E is 2500.00 - 1687.50 = 812.50; the opening position of the transferred bond is 1000."""
    return set_of([EARLY_SECURITIES], [EARLY_ACCOUNT_CSV, EARLY_ACCOUNT_XLSX])


def early_csv_rows(*extra: Acc) -> List[Acc]:
    """CSV rows of the variants: 01-05 -300.00, 01-20 +2000.00, 02-28 -100.00 (sum 1600.00 up to the opening day), then ``extra``."""
    return [pos_acc("2026-01-05", "-300.00"), salary_acc("2026-01-20", "2000.00"), pos_acc("2026-02-28", "-100.00", "b"), *extra]


def early_excel(work: Work, opening: str = "2500.00") -> Path:
    """The Excel of the variants: period 03-01 .. 03-31, ``opening`` on 02-28, one salary on 03-05 (closing = opening + 2000.00)."""
    return account_xlsx(work, [salary_acc("2026-03-05", "2000.00", "c")], opening=opening, date_from="2026-03-01", date_to="2026-03-31")


def parse_members(work: Work, securities: Sequence[Sec], accounts: Sequence[Path]) -> Tuple[BRIMCombinedTable, BRIMParseOutput]:
    """The combined table and the parse of a set: ``securities`` written as a CSV, ``accounts`` as given."""
    plugin = ca_plugin()
    table = plugin.combine(set_of([work.sec(securities)], accounts))
    path = work.folder / "combined.csv"
    write_combined_csv(path, table)
    return table, plugin.parse(path, broker_id=BROKER_ID)


def computed_notices(output: BRIMParseOutput) -> List[Any]:
    return [notice for notice in output.warnings if notice.code == NOT_COMPUTED]


class TestTheOpeningIsComputedAtTheEveOfTheFirstRow:
    """Analysis level, on the early sample set."""

    def test_the_opening_moves_to_the_eve_of_the_first_covered_day(self):
        analysis = early_analysis()
        assert analysis.cash_spans == [(d("2026-01-05"), d("2026-03-31"))], "premise: one stretch from the CSV's first row through the Excel"
        assert [(checkpoint.kind, checkpoint.cash.as_of) for checkpoint in analysis.checkpoints] == [("opening", EARLY_EVE)]

    def test_the_cash_is_the_declared_balance_less_the_rows_in_between(self):
        """2500.00 - (-300.00 + 2000.00 + 87.50 - 100.00) = 812.50. Nothing is in flight at E: the one pair (the coupon) is dated 02-10
        on both sides."""
        (opening,) = analysis_openings(early_analysis())
        assert (opening.cash.stated, opening.cash.in_flight, opening.cash.amount, opening.cash.currency) == (Decimal("812.50"), Decimal(0), Decimal("812.50"), "EUR")
        assert opening.cash.source == "account#2:start"

    def test_the_opening_statement_itself_is_unchanged(self):
        analysis = early_analysis()
        assert analysis.opening_statement is not None and analysis.opening_statement.as_of == EARLY_DECLARED
        assert (analysis.opening_statement.amount, analysis.opening_statement.kind) == (Decimal("2500.00"), "start")

    def test_the_position_is_proved_at_the_eve(self):
        (opening,) = analysis_openings(early_analysis())
        assert [(position.as_of, position.name, position.quantity) for position in opening.positions] == [(EARLY_EVE, BOND_B, Decimal("1000"))]

    def test_the_declared_statement_becomes_a_verification_and_no_other_opening_exists(self):
        analysis = early_analysis()
        assert len(analysis.checkpoints) == 1, "one opening, and no gap"
        assert [(item.kind, item.as_of, item.amount, item.source) for item in analysis.verifications] == [
            ("verification", EARLY_DECLARED, Decimal("2500.00"), "account#2:start"),
            ("verification", d("2026-03-31"), Decimal("4587.50"), "account#2:end"),
        ]

    def test_the_zones_follow_the_computed_opening(self):
        """Up to and including E is ``before``; the first row after it, a row in the middle and the declared day are ``window``."""
        analysis = early_analysis()
        assert pick(analysis.securities, op=d("2026-01-02")).outcome.zone == ZONE_BEFORE, "the transfer in (a standalone) is before E"
        by_day = {row.op: row.outcome.zone for row in analysis.account}
        assert by_day[d("2026-01-05")] == ZONE_WINDOW
        assert by_day[d("2026-01-20")] == ZONE_WINDOW
        assert by_day[d("2026-02-28")] == ZONE_WINDOW
        assert analysis.zone(EARLY_EVE) == ZONE_BEFORE and analysis.zone(d("2026-01-05")) == ZONE_WINDOW

    def test_a_pair_recorded_before_the_eve_and_booked_after_it_is_in_flight_at_the_eve(self, work):
        """Hand figures. The order is on 01-03 (valued, and debited by the bank, on 01-10): recorded by E = 01-04, not yet booked.

        CSV rows: 01-05 -300.00, 01-10 -1000.00 (the purchase's debit), 02-28 +1500.00 (sum 200.00). The Excel states 2000.00 on
        02-28. stated(E) = 2000.00 - 200.00 = 1800.00, the bank's balance at E. The ledger holds the BUY of -1000.00 (dated 01-03) by E and
        not the bank's debit: in_flight(E) = -1000.00, the truth amount 800.00. The position: the transfer of 400 plus the 1000 bought."""
        secs = [transfer_sec("2026-01-02", BOND_B, "400"), buy_sec("2026-01-03", "1000.00", name=BOND_B, qty="1000", value="2026-01-10")]
        csv_rows = [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-10", "1000.00"), Acc("2026-02-28", "ACCREDITO EMOLUMENTI", "STIPENDIO SAMPLE b", "1500.00")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=[work.acc(csv_rows), early_excel(work, opening="2000.00")])
        assert [outcome_of(row) for row in analysis.securities if row.klass == "buy"] == [("pair", "")], "premise: the order and its debit are a pair"
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == d("2026-01-03"), "IP-9: the pair straddles E (01-04), so the opening moves to the order's day"
        assert (opening.cash.stated, opening.cash.in_flight, opening.cash.amount) == (Decimal("1800.00"), Decimal("-1000.00"), Decimal("800.00"))
        assert [(position.name, position.quantity) for position in opening.positions] == [(BOND_B, Decimal("1400"))]
        assert [(item.as_of, item.amount) for item in analysis.verifications][0] == (EARLY_DECLARED, Decimal("2000.00")), "the declared one: the pair is on both sides by then"


def analysis_openings(analysis: Analysis) -> List[Any]:
    return [checkpoint for checkpoint in analysis.checkpoints if checkpoint.kind == "opening"]


class TestTheCombinedTableAndTheParseOfAComputedOpening:
    def test_the_cash_truth_line_is_marked_computed_and_dated_at_the_eve(self, tmp_path_factory):
        records = run_of("early", tmp_path_factory).records
        (opening,) = truths(records, "truth_cash")
        assert (opening["lf_checkpoint"], opening["lf_zone"], opening["lf_proof"], opening["lf_currency"], Decimal(opening["lf_value"])) == ("2026-01-04", "before", "computed:2026-02-28:812.50", "EUR", Decimal("812.50"))
        assert opening["lf_source"] == "account#2:start"

    def test_the_declared_balance_and_the_end_balance_are_verification_lines(self, tmp_path_factory):
        records = run_of("early", tmp_path_factory).records
        found = {record["lf_checkpoint"]: (record["lf_source"], Decimal(record["lf_value"]), record["lf_proof"]) for record in truths(records, "verification")}
        assert found == {"2026-02-28": ("account#2:start", Decimal("2500.00"), REPLACES_OPENING), "2026-03-31": ("account#2:end", Decimal("4587.50"), "")}, "only the verification of the stated opening day replaces the opening that was dropped"

    def test_the_position_line_is_at_the_eve(self, tmp_path_factory):
        (position,) = truths(run_of("early", tmp_path_factory).records, "truth_position")
        assert (position["lf_checkpoint"], position["securities:Nome"], Decimal(position["lf_value"])) == ("2026-01-04", BOND_B, Decimal("1000"))

    def test_the_zones_of_the_rows_in_the_table(self, tmp_path_factory):
        records = by_kind(run_of("early", tmp_path_factory).records, *DATA_KINDS)
        zones = {(record["securities:Data operazione"] or record["account:Data Op."], record["lf_row_kind"]): record["lf_zone"] for record in records}
        assert zones[("02/01/2026", "standalone")] == "before" and zones[("05/01/2026", "standalone")] == "window" and zones[("28/02/2026", "standalone")] == "window"
        assert zones[("10/02/2026", "pair")] == "window"

    def test_the_summary_names_the_computed_checkpoint(self, tmp_path_factory):
        assert run_of("early", tmp_path_factory).table.summary["checkpoints"] == [{"as_of": "2026-01-04", "kind": "opening", "cash": "812.50", "positions": 1}]

    def test_one_warning_says_the_opening_was_computed(self, tmp_path_factory):
        output = run_of("early", tmp_path_factory).output
        (notice,) = computed_notices(output)
        assert notice.severity == "warning"
        assert notice.context == {"date": "2026-01-04", "amount": "812.50", "currency": "EUR", "statement_date": "2026-02-28", "uncovered_from": "", "uncovered_to": "", "uncovered_days": 0}, "no report_issue, no beta; every day is covered"
        (table,) = notice.evidence
        assert (table.title, table.headers) == ("Saldo della banca", ["Fonte", "Data", "Saldo"])
        assert len(table.rows) == 2 and table.comment and table.comment.strip()
        assert [row[1] for row in table.rows] == ["2026-01-04", "2026-02-28"]
        assert [Decimal(row[2].split()[0]) for row in table.rows] == [Decimal("812.50"), Decimal("2500.00")]
        assert [row[2].split()[1] for row in table.rows] == ["EUR", "EUR"], "each row in the currency of its own statement"
        # The two rows are bank balances, so they differ only by the account rows moved in between: 2500.00 - 812.50 = 1687.50, the sum of
        # the rows after E up to the declared day (-300 + 2000 + 87.50 - 100).
        assert Decimal(table.rows[1][2].split()[0]) - Decimal(table.rows[0][2].split()[0]) == Decimal("1687.50")

    def test_the_checkpoint_and_the_verifications_of_the_output(self, tmp_path_factory):
        output = run_of("early", tmp_path_factory).output
        opening = checkpoint_at(output, "2026-01-04")
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [EARLY_EVE]
        assert (opening.kind, cash_of(opening.cash)) == ("opening", {"EUR": Decimal("812.50")})
        names = names_of(output)
        assert {names[position.asset_id]: (position.quantity, position.exactness) for position in opening.positions} == {BOND_B: (Decimal("1000"), "exact")}
        assert [(item.as_of, cash_of(item.cash)) for item in output.verifications] == [(EARLY_DECLARED, {"EUR": Decimal("2500.00")}), (d("2026-03-31"), {"EUR": Decimal("4587.50")})]

    def test_the_notice_of_the_in_flight_case_shows_the_banks_figure_not_the_ledgers(self, work):
        """The bank's balance at E is 1800.00; the ledger's truth amount (stated + in_flight) is 800.00. The notice and the proof show what
        the user can compare with the bank statement (1800.00); the checkpoint and the ``lf_value`` of the truth line keep the truth amount.
        The two evidence rows are bank balances, 1800.00 at E and 2000.00 on the declared day: they differ by the rows moved, 200.00
        (-300 - 1000 + 1500)."""
        secs = [transfer_sec("2026-01-02", BOND_B, "400"), buy_sec("2026-01-03", "1000.00", name=BOND_B, qty="1000", value="2026-01-10")]
        csv_rows = [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-10", "1000.00"), Acc("2026-02-28", "ACCREDITO EMOLUMENTI", "STIPENDIO SAMPLE b", "1500.00")]
        table, output = parse_members(work, secs, [work.acc(csv_rows), early_excel(work, opening="2000.00")])
        (notice,) = computed_notices(output)
        assert notice.context == {"date": "2026-01-03", "amount": "1800.00", "currency": "EUR", "statement_date": "2026-02-28", "uncovered_from": "", "uncovered_to": "", "uncovered_days": 0}
        (evidence,) = notice.evidence
        assert [Decimal(row[2].split()[0]) for row in evidence.rows] == [Decimal("1800.00"), Decimal("2000.00")]
        assert cash_of(checkpoint_at(output, "2026-01-03").cash) == {"EUR": Decimal("800.00")}  # IP-9: dated on the day of the order
        (line,) = truths(records_of(table), "truth_cash")
        assert (line["lf_proof"], Decimal(line["lf_value"])) == ("computed:2026-02-28:1800.00", Decimal("800.00"))


class TestTheComputedOpeningOnTheRealPath:
    """``apply_history`` and ``compute_gap_fix`` on a private database (``first_import``), then the checker the balance validator uses."""

    @staticmethod
    def _ledger(flow: FirstImport) -> List[Any]:
        """The imported rows plus every correction the gap-fix proposes, each dated as the gap-fix dates it."""
        return [*flow.selection, *[tx for result in flow.response.checkpoints for tx in result.proposals]]

    @pytest.mark.asyncio
    async def test_the_opening_correction_is_dated_at_the_eve_and_the_cash_never_goes_below_zero(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output)
        movements = TestNoAccountCashNeverGoesNegative._movements(self._ledger(flow))

        assert first_negative_cash(movements) is None
        by_day = {day: native_balances(movements, as_of=d(day))[BROKER_ID]["EUR"] for day in ("2026-01-04", "2026-01-05", "2026-01-20", "2026-02-10", "2026-02-28", "2026-03-05", "2026-03-10")}
        assert by_day == {
            "2026-01-04": Decimal("812.50"),
            "2026-01-05": Decimal("512.50"),
            "2026-01-20": Decimal("2512.50"),
            "2026-02-10": Decimal("2600.00"),
            "2026-02-28": Decimal("2500.00"),
            "2026-03-05": Decimal("4500.00"),
            "2026-03-10": Decimal("4587.50"),
        }

    @pytest.mark.asyncio
    async def test_the_gap_fix_proposes_one_deposit_at_the_eve(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output)
        assert flow.history_start == d("2026-01-02")
        assert [checkpoint.as_of for checkpoint in flow.kept] == [EARLY_EVE]
        opening = gf_checkpoint(flow.response, "2026-01-04")
        assert gf_cash(opening) == {"EUR": (Decimal("812.50"), Decimal(0), Decimal("812.50"))}
        assert gf_proposals(opening) == [("DEPOSIT", Decimal("812.50"), EARLY_EVE)]
        assert gf_positions(opening, flow.titles) == {BOND_B: ("exact", Decimal("1000"), Decimal("1000"), Decimal(0))}
        assert [result.as_of for result in flow.response.checkpoints] == [EARLY_EVE]

    @pytest.mark.asyncio
    async def test_the_declared_balance_and_the_end_balance_agree_by_construction(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output)
        declared, closing = gf_verification(flow.response, "2026-02-28"), gf_verification(flow.response, "2026-03-31")
        assert (declared.ok, gf_cash(declared)) == (True, {"EUR": money("2500.00")})
        assert (closing.ok, gf_cash(closing)) == (True, {"EUR": money("4587.50")})

    @pytest.mark.asyncio
    async def test_negative_control_the_checker_reports_the_first_payment_when_the_correction_sits_at_the_declared_date(self, tmp_path_factory):
        """The defect the lot removes, shown on the same checker: the same correction dated on the Excel's eve (02-28), as before the lot,
        leaves the cash at -300.00 at the end of 01-05."""
        flow = await first_import(run_of("early", tmp_path_factory).output)
        moved = [tx.model_copy(update={"date": EARLY_DECLARED}) if tx.type == TransactionType.DEPOSIT and tx.date == EARLY_EVE else tx for tx in self._ledger(flow)]
        assert any(tx.date == EARLY_DECLARED and tx.type == TransactionType.DEPOSIT for tx in moved), "premise: the correction was found and moved"

        hit = first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(moved))

        assert hit is not None and (hit.day, hit.currency, hit.balance) == (d("2026-01-05"), "EUR", Decimal("-300.00"))

    @pytest.mark.asyncio
    async def test_the_in_flight_case_corrects_to_the_truth_amount(self, work):
        """Ledger at the opening (IP-9: 01-03, the day of the order): the BUY of -1000.00. Truth 800.00, so the correction is +1800.00. The bank's debit (01-10) is the
        pair's other half and is not booked twice: at 02-28 the ledger holds 800 - 300 + 1500 = 2000.00, the declared balance."""
        secs = [transfer_sec("2026-01-02", BOND_B, "400"), buy_sec("2026-01-03", "1000.00", name=BOND_B, qty="1000", value="2026-01-10")]
        csv_rows = [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-10", "1000.00"), Acc("2026-02-28", "ACCREDITO EMOLUMENTI", "STIPENDIO SAMPLE b", "1500.00")]
        _table, output = parse_members(work, secs, [work.acc(csv_rows), early_excel(work, opening="2000.00")])
        flow = await first_import(output)
        opening = gf_checkpoint(flow.response, "2026-01-03")  # IP-9: the opening is dated on the day of the order
        assert gf_proposals(opening) == [("DEPOSIT", Decimal("1800.00"), d("2026-01-03"))]
        assert gf_positions(opening, flow.titles) == {BOND_B: ("exact", Decimal("1400"), Decimal("1400"), Decimal(0))}
        declared = gf_verification(flow.response, "2026-02-28")
        assert (declared.ok, gf_cash(declared)) == (True, {"EUR": money("2000.00")})
        # The pair's order (01-03) and the correction share a day: the ledger is never below zero (it was, by 1000.00 on 01-03, when the
        # correction sat on 01-04).
        assert first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(self._ledger(flow))) is None


class TestARowDatedOnTheEveOfTheComputedOpening:
    """A securities row with a Controvalore dated exactly on E follows the rule of rows with no account export unchanged: ``no_account``,
    unless a period an account file declares contains E (then ``outside_cash_coverage``)."""

    @staticmethod
    def _secs() -> List[Sec]:
        return [transfer_sec("2026-01-02", BOND_B, "1000"), buy_sec("2026-01-04", "500.00", name=BOND_B, qty="100")]

    def test_the_row_on_the_eve_has_no_account_and_the_opening_counts_its_quantity(self, work):
        analysis = work.analysis(sec=[work.sec(self._secs())], acc=[work.acc(early_csv_rows()), early_excel(work)])
        buy = pick(analysis.securities, klass="buy")
        assert buy.op == EARLY_EVE
        assert (outcome_of(buy), buy.outcome.zone) == (("standalone", "no_account"), ZONE_BEFORE)
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == EARLY_EVE and opening.cash.stated == Decimal("900.00"), "2500.00 - (-300 + 2000 - 100); the securities row does not enter it"
        assert [(position.name, position.quantity) for position in opening.positions] == [(BOND_B, Decimal("1100"))], "the transfer of 1000 and the 100 bought, recorded on E"

    @pytest.mark.asyncio
    async def test_the_leg_and_the_row_net_to_zero_and_the_correction_on_the_same_day_is_right(self, work):
        """The DEPOSIT (+500.00) and the BUY (-500.00) are dated 01-04, the correction too: the cash at the end of E is the truth, 900.00."""
        table, output = parse_members(work, self._secs(), [work.acc(early_csv_rows()), early_excel(work)])
        on_the_eve = [(tx.type.value, tx.cash.amount) for tx in output.transactions if tx.date == EARLY_EVE]
        assert on_the_eve == [("DEPOSIT", Decimal("500.00")), ("BUY", Decimal("-500.00"))]
        flow = await first_import(output)
        opening = gf_checkpoint(flow.response, "2026-01-04")
        assert gf_proposals(opening) == [("DEPOSIT", Decimal("900.00"), EARLY_EVE)]
        assert gf_positions(opening, flow.titles) == {BOND_B: ("exact", Decimal("1100"), Decimal("1100"), Decimal(0))}
        movements = TestNoAccountCashNeverGoesNegative._movements([*flow.selection, *opening.proposals])
        assert first_negative_cash(movements) is None
        assert native_balances(movements, as_of=EARLY_EVE)[BROKER_ID]["EUR"] == Decimal("900.00")
        declared = gf_verification(flow.response, "2026-02-28")
        assert (declared.ok, gf_cash(declared)) == (True, {"EUR": money("2500.00")})

    def test_a_period_declared_by_an_account_file_that_contains_the_eve_leaves_the_row_out(self, work):
        """Excel X declares 01-01 .. 01-31 and states no balance: it covers only its rows (01-05 .. 01-20), and the CSV and the Excel with the
        opening follow without a day between. E = 01-04 is in X's declared period: the bank has a say about that day, so the purchase is
        not an unknown to be covered by a neutral leg. (A balance of X inside the stretch would stop the computation, see the tests of a
        balance inside the stretch.)"""
        x = work.acc([pos_acc("2026-01-05", "-300.00"), salary_acc("2026-01-20", "2000.00")], "xlsx", date_from="2026-01-01", date_to="2026-01-31")
        csv_file = work.acc([pos_acc("2026-01-21", "-10.00", "d"), pos_acc("2026-02-28", "-100.00", "b")])
        analysis = work.analysis(sec=[work.sec(self._secs())], acc=[x, csv_file, early_excel(work)])
        assert analysis.opening_statement is not None and analysis.opening_statement.as_of == EARLY_DECLARED, "premise: the opening is the third file's"
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == EARLY_EVE, "premise: the opening is still computed from the first covered day"
        assert opening.cash.stated == Decimal("910.00"), "2500.00 - (-300 + 2000 - 10 - 100)"
        assert outcome_of(pick(analysis.securities, klass="buy")) == ("excluded", "outside_cash_coverage")


class TestTheOpeningIsNotComputed:
    """Everything stays exactly as before: the checkpoint on the declared day, no marker on the truth line, no warning."""

    @staticmethod
    def _assert_as_before(analysis: Analysis, table: BRIMCombinedTable, output: BRIMParseOutput, declared: date) -> None:
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == declared == analysis.opening_statement.as_of
        assert computed_notices(output) == []
        assert [record["lf_proof"] for record in truths(records_of(table), "truth_cash")] == [""]
        assert [record["lf_checkpoint"] for record in truths(records_of(table), "truth_cash")] == [declared.isoformat()]
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [declared]

    def test_b_the_excel_is_first_and_the_balances_run_from_day_one(self, work):
        """The Excel covers 01-01 .. 01-31 and states 1000.00 on 12-31; a CSV follows. The first covered day (01-01) is after the opening."""
        excel = account_xlsx(work, [pos_acc("2026-01-10", "-100.00")], opening="1000.00", date_from="2026-01-01", date_to="2026-01-31")
        accounts = [excel, work.acc([pos_acc("2026-02-05", "-50.00", "b")])]
        secs = [transfer_sec("2025-12-20", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert analysis.cash_spans[0][0] > analysis.opening_statement.as_of, "premise"
        table, output = parse_members(work, secs, accounts)
        self._assert_as_before(analysis, table, output, d("2025-12-31"))

    def test_d_an_unreadable_amount_between_the_eve_and_the_opening_day(self, work):
        """A CSV row whose amount cannot be read lies in (E, as_of]: the sum is not known, nothing is computed."""
        bad = Acc("2026-01-10", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 bad", "abc")
        accounts = [work.acc(early_csv_rows(bad)), early_excel(work)]
        secs = [transfer_sec("2026-01-02", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert [row.amount for row in analysis.account if row.op == d("2026-01-10")] == [None], "premise: the amount is unreadable"
        assert analysis.cash_spans[0][0] <= analysis.opening_statement.as_of, "premise: the first covered day is not after the opening day"
        table, output = parse_members(work, secs, accounts)
        self._assert_as_before(analysis, table, output, EARLY_DECLARED)

    def test_a_no_account_balance_at_all(self, work):
        """Only CSV exports: no statement, no opening, no checkpoint, and no warning of a computed one."""
        accounts = [work.acc(early_csv_rows())]
        secs = [transfer_sec("2026-01-02", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert analysis.statements == [] and analysis.checkpoints == []
        table, output = parse_members(work, secs, accounts)
        assert computed_notices(output) == [] and output.checkpoints == [] and truths(records_of(table), "truth_cash") == []

    def test_a_period_without_balances(self, work):
        """An Excel that declares its period but states no balance: no opening either."""
        accounts = [work.acc(early_csv_rows()), work.acc([salary_acc("2026-03-05", "2000.00", "c")], "xlsx", date_from="2026-03-01", date_to="2026-03-31")]
        secs = [transfer_sec("2026-01-02", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert analysis.statements == [] and analysis.checkpoints == []
        _table, output = parse_members(work, secs, accounts)
        assert computed_notices(output) == [] and output.checkpoints == []

    def test_e_no_opening_statement(self, work):
        """The only Excel does not add up from its first day (2500.00 + 2000.00 is not 4000.00): its stretch is broken, so no
        ``Saldo Iniziale`` can open the history, and there is no opening to compute."""
        broken = work.acc([salary_acc("2026-03-05", "2000.00", "c")], "xlsx", opening="2500.00", closing="4000.00", date_from="2026-03-01", date_to="2026-03-31")
        accounts = [work.acc(early_csv_rows()), broken]
        secs = [transfer_sec("2026-01-02", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert analysis.opening_statement is None and analysis.checkpoints == []
        _table, output = parse_members(work, secs, accounts)
        assert computed_notices(output) == [] and output.checkpoints == []

    def test_a_row_in_another_currency_is_not_summed(self, work):
        """The computed case with a USD row among the rows in (E, as_of]: only the statement's currency (EUR) is summed. The sum is the
        EUR rows' (-300 + 2000 - 100 = 1600.00), so stated = 2500.00 - 1600.00 = 900.00 and not 950.00 (50.00 of USD subtracted too)."""
        usd = Acc("2026-01-10", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 usd", "-50.00", currency="USD")
        analysis = work.analysis(sec=[work.sec([transfer_sec("2026-01-02", BOND_B, "1000")])], acc=[work.acc(early_csv_rows(usd)), early_excel(work)])
        assert [row.currency for row in analysis.account if row.op == d("2026-01-10")] == ["USD"], "premise"
        (opening,) = analysis_openings(analysis)
        assert (opening.cash.as_of, opening.cash.stated, opening.cash.currency) == (EARLY_EVE, Decimal("900.00"), "EUR")


# --- the old sample sets: nothing computed ---------------------------------------------------------------------------------------


def _sample_set_members(position: int) -> Dict[str, List[Path]]:
    return {role: [SAMPLE_DIR / name for name in names] for role, names in ca_plugin().test_sample_sets[position].items()}


for _position in range(3):
    builder(f"sample_set_{_position}")(lambda work, _position=_position: _sample_set_members(_position))


class TestTheOldSampleSetsKeepTheirOpening:
    """The main set, the gap set and the history set have the Excel first (their balances run from day one): the opening is the declared one."""

    @pytest.mark.parametrize("position", [0, 1, 2], ids=["main", "gap", "history"])
    def test_no_computed_opening(self, tmp_path_factory, position):
        members = _sample_set_members(position)
        analysis = Analysis(members)
        assert analysis.checkpoints, "premise: the set has an opening"
        assert analysis.checkpoints[0].cash.as_of == analysis.opening_statement.as_of
        run = run_of(f"sample_set_{position}", tmp_path_factory)
        assert computed_notices(run.output) == []
        assert {record["lf_proof"] for record in truths(run.records, "truth_cash")} == {""}
        assert run.output.checkpoints and run.output.checkpoints[0].as_of == analysis.opening_statement.as_of

    def test_the_early_set_is_the_one_that_is_computed(self):
        """Presence barrier of the three above: the fourth declared set is the one the rule applies to."""
        sets = ca_plugin().test_sample_sets
        assert sets[3] == {ROLE_SECURITIES: [EARLY_SECURITIES.name], ROLE_ACCOUNT: [EARLY_ACCOUNT_CSV.name, EARLY_ACCOUNT_XLSX.name]}


# =============================================================================
# IP-9 (15/12/2026) — A PAIR THAT STRADDLES THE OPENING MOVES THE OPENING TO ITS OPERATION DATE
# =============================================================================
#
# The defect (any opening, stated or computed): a PAIR whose securities operation date is BEFORE the opening point (the ``as_of`` of the
# opening) and whose account operation date is AFTER it. The BUY is on the ledger on its own day, before the opening correction; the
# correction is exactly the stated balance, dated at ``as_of``, so a broker without overdraft is negative from the pair's day to the
# opening's. The rule: the opening MOVES to the OLDEST operation date of the pairs that straddle it. A pair dated on the opening point,
# or after it, or with both dates on one side of it, does not straddle and changes nothing. The hole checkpoints are untouched.
#
# Every figure below is worked by hand from the rows of the case (the correction is the stated balance: the truth at the opening is
# ``stated + in_flight``, and the ledger already holds the recorded half of every pair in flight). The balances are the END of each day.

IP9_CASH = Tuple[str, str, str]  # (stated, in_flight, amount) of the opening truth, as text
IP9_BOND_C = "BTP TRANSFER 1/3/2034 2.00%"


def ip9_files(work: Work, spec: Dict[str, Any]) -> List[Path]:
    """The account files of a case: an Excel stating ``opening`` on 02-28 (period 03-01 .. 03-31), after a CSV of ``csv`` rows when given."""
    if spec.get("csv"):
        return [work.acc(spec["csv"]), early_excel(work, opening=spec["opening"])]
    return [account_xlsx(work, spec["rows"], opening=spec["opening"], date_from="2026-03-01", date_to="2026-03-31")]


def ip9_analysis(work: Work, spec: Dict[str, Any]) -> Analysis:
    return work.analysis(sec=[work.sec(spec["secs"])], acc=ip9_files(work, spec))


def ip9_balances(flow: FirstImport, days: Sequence[str]) -> Dict[str, Decimal]:
    """The cash of the broker at the END of each day, on the ledger of the first import plus the gap-fix's corrections."""
    movements = TestNoAccountCashNeverGoesNegative._movements(TestTheComputedOpeningOnTheRealPath._ledger(flow))
    return {day: native_balances(movements, as_of=d(day)).get(BROKER_ID, {}).get("EUR", Decimal(0)) for day in days}


def ip9_never_negative(flow: FirstImport) -> Any:
    return first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(TestTheComputedOpeningOnTheRealPath._ledger(flow)))


# The cases. ``opening`` is the day the opening must have (ISO), ``cash`` its (stated, in_flight, amount), ``correction`` the one DEPOSIT the
# gap-fix proposes there, ``balances`` the end-of-day cash, ``closing`` the (day, cash) of the last verification, which agrees with the bank.
IP9_STRADDLING = {
    # Stated opening 5000.00 on 02-28 (Excel period 03-01 .. 03-31). The purchase of 02-27 is booked on 03-03: it straddles 02-28.
    "stated_one_pair": {
        "secs": [buy_sec("2026-02-27", "1000.00", qty="1000", value="2026-03-03")],
        "rows": [buy_acc("2026-03-03", "1000.00")],
        "opening": "5000.00",
        "expect": {
            "day": "2026-02-27",
            "cash": ("5000.00", "-1000.00", "4000.00"),
            "correction": ("2026-02-27", "5000.00"),
            "balances": {"2026-02-26": "0", "2026-02-27": "4000.00", "2026-02-28": "4000.00", "2026-03-03": "4000.00", "2026-03-31": "4000.00"},
            "closing": ("2026-03-31", "4000.00"),
        },
    },
    # Two pairs straddle (02-25 booked 03-02, 02-27 booked 03-03): the oldest operation date wins; the later pair is a row after the opening.
    "stated_two_pairs": {
        "secs": [buy_sec("2026-02-25", "1000.00", qty="1000", value="2026-03-02"), buy_sec("2026-02-27", "500.00", qty="500", value="2026-03-03")],
        "rows": [buy_acc("2026-03-02", "1000.00"), buy_acc("2026-03-03", "500.00")],
        "opening": "5000.00",
        "expect": {
            "day": "2026-02-25",
            "cash": ("5000.00", "-1000.00", "4000.00"),
            "correction": ("2026-02-25", "5000.00"),
            "balances": {"2026-02-24": "0", "2026-02-25": "4000.00", "2026-02-26": "4000.00", "2026-02-27": "3500.00", "2026-02-28": "3500.00", "2026-03-02": "3500.00", "2026-03-31": "3500.00"},
            "closing": ("2026-03-31", "3500.00"),
        },
    },
    # A second pair purchased on 02-28 (the old opening day, booked 03-04) is after the new opening 02-27: it keeps the opening at 02-27.
    "stated_pair_on_the_old_day_stays_after": {
        "secs": [buy_sec("2026-02-27", "1000.00", qty="1000", value="2026-03-03"), buy_sec("2026-02-28", "300.00", qty="300", value="2026-03-04")],
        "rows": [buy_acc("2026-03-03", "1000.00"), buy_acc("2026-03-04", "300.00")],
        "opening": "5000.00",
        "expect": {
            "day": "2026-02-27",
            "cash": ("5000.00", "-1000.00", "4000.00"),
            "correction": ("2026-02-27", "5000.00"),
            "balances": {"2026-02-26": "0", "2026-02-27": "4000.00", "2026-02-28": "3700.00", "2026-03-03": "3700.00", "2026-03-04": "3700.00", "2026-03-31": "3700.00"},
            "closing": ("2026-03-31", "3700.00"),
        },
    },
    # Computed opening (IP-2): CSV rows 01-05 -300.00, 01-12 -400.00 (the pair's debit), 01-20 +2000.00; the Excel states 2500.00 on 02-28.
    # First covered day 01-05, so E = 01-04 and stated(E) = 2500.00 - (-300 - 400 + 2000) = 1200.00. The purchase of 01-02 (booked 01-12) straddles E.
    "computed_one_pair": {
        "secs": [buy_sec("2026-01-02", "400.00", qty="400", value="2026-01-12")],
        "csv": [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-12", "400.00"), salary_acc("2026-01-20", "2000.00")],
        "opening": "2500.00",
        "expect": {
            "day": "2026-01-02",
            "cash": ("1200.00", "-400.00", "800.00"),
            "correction": ("2026-01-02", "1200.00"),
            "balances": {"2026-01-01": "0", "2026-01-02": "800.00", "2026-01-05": "500.00", "2026-01-12": "500.00", "2026-01-20": "2500.00", "2026-02-28": "2500.00", "2026-03-05": "4500.00"},
            "closing": ("2026-03-31", "4500.00"),
        },
    },
    # Two pairs straddle E (01-02 booked 01-12, 01-03 booked 01-15): the rows between sum to -300 - 400 - 200 + 2000 = 1100, stated = 1400.00.
    "computed_two_pairs": {
        "secs": [buy_sec("2026-01-02", "400.00", qty="400", value="2026-01-12"), buy_sec("2026-01-03", "200.00", qty="200", value="2026-01-15")],
        "csv": [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-12", "400.00"), buy_acc("2026-01-15", "200.00"), salary_acc("2026-01-20", "2000.00")],
        "opening": "2500.00",
        "expect": {
            "day": "2026-01-02",
            "cash": ("1400.00", "-400.00", "1000.00"),
            "correction": ("2026-01-02", "1400.00"),
            "balances": {"2026-01-01": "0", "2026-01-02": "1000.00", "2026-01-03": "800.00", "2026-01-05": "500.00", "2026-01-12": "500.00", "2026-01-15": "500.00", "2026-01-20": "2500.00", "2026-02-28": "2500.00", "2026-03-05": "4500.00"},
            "closing": ("2026-03-31", "4500.00"),
        },
    },
}

# No straddling pair: the opening stays where it was, as before the rule (characterization).
IP9_NOT_STRADDLING = {
    # The pair is dated ON the opening day (02-28): not before it.
    "stated_pair_on_the_opening_day": {
        "secs": [buy_sec("2026-02-28", "1000.00", qty="1000", value="2026-03-03")],
        "rows": [buy_acc("2026-03-03", "1000.00")],
        "opening": "5000.00",
        "expect": {
            "day": "2026-02-28",
            "cash": ("5000.00", "-1000.00", "4000.00"),
            "correction": ("2026-02-28", "5000.00"),
            "balances": {"2026-02-27": "0", "2026-02-28": "4000.00", "2026-03-03": "4000.00", "2026-03-31": "4000.00"},
            "closing": ("2026-03-31", "4000.00"),
        },
    },
    # Both dates after the opening (03-02, booked 03-04).
    "stated_pair_after_the_opening": {
        "secs": [buy_sec("2026-03-02", "1000.00", qty="1000", value="2026-03-04")],
        "rows": [buy_acc("2026-03-04", "1000.00")],
        "opening": "5000.00",
        "expect": {
            "day": "2026-02-28",
            "cash": ("5000.00", "0", "5000.00"),
            "correction": ("2026-02-28", "5000.00"),
            "balances": {"2026-02-28": "5000.00", "2026-03-02": "4000.00", "2026-03-04": "4000.00", "2026-03-31": "4000.00"},
            "closing": ("2026-03-31", "4000.00"),
        },
    },
    # Computed: the pair is dated on E (01-04), not before it.
    "computed_pair_on_the_eve": {
        "secs": [buy_sec("2026-01-04", "400.00", qty="400", value="2026-01-12")],
        "csv": [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-12", "400.00"), salary_acc("2026-01-20", "2000.00")],
        "opening": "2500.00",
        "expect": {
            "day": "2026-01-04",
            "cash": ("1200.00", "-400.00", "800.00"),
            "correction": ("2026-01-04", "1200.00"),
            "balances": {"2026-01-03": "0", "2026-01-04": "800.00", "2026-01-05": "500.00", "2026-01-12": "500.00", "2026-01-20": "2500.00", "2026-03-05": "4500.00"},
            "closing": ("2026-03-31", "4500.00"),
        },
    },
    # Computed: the pair is after E (01-06, booked 01-12).
    "computed_pair_after_the_eve": {
        "secs": [buy_sec("2026-01-06", "400.00", qty="400", value="2026-01-12")],
        "csv": [pos_acc("2026-01-05", "-300.00"), buy_acc("2026-01-12", "400.00"), salary_acc("2026-01-20", "2000.00")],
        "opening": "2500.00",
        "expect": {
            "day": "2026-01-04",
            "cash": ("1200.00", "0", "1200.00"),
            "correction": ("2026-01-04", "1200.00"),
            "balances": {"2026-01-04": "1200.00", "2026-01-05": "900.00", "2026-01-06": "500.00", "2026-01-12": "500.00", "2026-01-20": "2500.00", "2026-03-05": "4500.00"},
            "closing": ("2026-03-31", "4500.00"),
        },
    },
}


class _IP9Checks:
    """The two views of a case: the analysis (the opening truth) and the real path (the ledger and the checker of the balance validator)."""

    @staticmethod
    def check_analysis(work: Work, spec: Dict[str, Any]) -> None:
        expect = spec["expect"]
        (opening,) = analysis_openings(ip9_analysis(work, spec))
        assert opening.cash.as_of == d(expect["day"])
        assert (opening.cash.stated, opening.cash.in_flight, opening.cash.amount) == tuple(Decimal(text) for text in expect["cash"])

    @staticmethod
    async def check_real_path(work: Work, spec: Dict[str, Any]) -> None:
        expect = spec["expect"]
        _table, output = parse_members(work, spec["secs"], ip9_files(work, spec))
        flow = await first_import(output)
        day, amount = expect["correction"]
        assert [checkpoint.as_of for checkpoint in flow.kept] == [d(expect["day"])]
        assert gf_proposals(gf_checkpoint(flow.response, expect["day"])) == [("DEPOSIT", Decimal(amount), d(day))]
        assert ip9_balances(flow, list(expect["balances"])) == {key: Decimal(value) for key, value in expect["balances"].items()}
        assert ip9_never_negative(flow) is None
        closing_day, closing_cash = expect["closing"]
        closing = gf_verification(flow.response, closing_day)
        assert (closing.ok, gf_cash(closing)) == (True, {"EUR": money(closing_cash)})


class TestAPairThatStraddlesTheOpeningMovesIt(_IP9Checks):
    """The opening is dated at the oldest operation date of the pairs that straddle it, whatever the kind of opening."""

    @pytest.mark.parametrize("name", sorted(IP9_STRADDLING))
    def test_the_opening_truth_is_dated_at_the_oldest_straddling_operation_date(self, work, name):
        self.check_analysis(work, IP9_STRADDLING[name])

    @pytest.mark.asyncio
    @pytest.mark.parametrize("name", sorted(IP9_STRADDLING))
    async def test_the_correction_is_dated_there_and_the_cash_never_goes_below_zero(self, work, name):
        await self.check_real_path(work, IP9_STRADDLING[name])


class TestWithoutAStraddlingPairTheOpeningStaysWhereItWas(_IP9Checks):
    """A pair dated on the opening point or after it does not straddle: the same dates and the same figures as before the rule.

    A pair with both dates BEFORE the opening point cannot be built: an account row on or before it would be covered by a file, and the
    first covered stretch would then move the opening (IP-2) to the eve of that row, so the row is after the opening by construction."""

    @pytest.mark.parametrize("name", sorted(IP9_NOT_STRADDLING))
    def test_the_opening_truth_keeps_its_date_and_its_figures(self, work, name):
        self.check_analysis(work, IP9_NOT_STRADDLING[name])

    @pytest.mark.asyncio
    @pytest.mark.parametrize("name", sorted(IP9_NOT_STRADDLING))
    async def test_the_correction_keeps_its_date_and_the_cash_never_goes_below_zero(self, work, name):
        await self.check_real_path(work, IP9_NOT_STRADDLING[name])


class TestATransferInAfterTheMovedOpeningIsAnOrdinaryRow:
    """A transfer in (GIRO ALTRO DOSSIER) dated between the new opening day and the old ``as_of`` is no longer an opening position: it is
    an ADJUSTMENT after the opening. One dated on the new opening day, or before it, is still in the opening positions."""

    @staticmethod
    def _spec(day: str) -> Dict[str, Any]:
        """Stated opening 5000.00 on 02-28; the purchase of 02-25 (booked 03-02) moves the opening to 02-25; a transfer of 700 on ``day``."""
        return {
            "secs": [buy_sec("2026-02-25", "1000.00", qty="1000", value="2026-03-02"), transfer_sec(day, IP9_BOND_C, "700")],
            "rows": [buy_acc("2026-03-02", "1000.00")],
            "opening": "5000.00",
        }

    @pytest.mark.parametrize("day", ["2026-02-26", "2026-02-27", "2026-02-28"])
    def test_a_transfer_after_the_new_opening_day_is_not_an_opening_position(self, work, day):
        analysis = ip9_analysis(work, self._spec(day))
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == d("2026-02-25"), "premise: the straddling pair moved the opening"
        assert [(position.name, position.quantity) for position in opening.positions] == []

    @pytest.mark.parametrize("day", ["2026-02-24", "2026-02-25"])
    def test_a_transfer_on_or_before_the_new_opening_day_is_an_opening_position(self, work, day):
        analysis = ip9_analysis(work, self._spec(day))
        (opening,) = analysis_openings(analysis)
        assert opening.cash.as_of == d("2026-02-25"), "premise: the straddling pair moved the opening"
        assert [(position.name, position.quantity) for position in opening.positions] == [(IP9_BOND_C, Decimal("700"))]

    @pytest.mark.asyncio
    async def test_the_transfer_stays_a_normal_adjustment_and_the_opening_proves_no_position(self, work):
        spec = self._spec("2026-02-26")
        _table, output = parse_members(work, spec["secs"], ip9_files(work, spec))
        transfer = one_tx(output, type="ADJUSTMENT")
        assert (transfer.date, transfer.quantity) == (d("2026-02-26"), Decimal("700"))
        flow = await first_import(output)
        assert [checkpoint.as_of for checkpoint in flow.kept] == [d("2026-02-25")]
        assert gf_positions(gf_checkpoint(flow.response, "2026-02-25"), flow.titles) == {}
        assert gf_proposals(gf_checkpoint(flow.response, "2026-02-25")) == [("DEPOSIT", Decimal("5000.00"), d("2026-02-25"))]


# IP-9b (15/12/2026) — THE GAP CHECKPOINT OF A HOLE MOVES BACK TO A STRADDLING PAIR TOO
#
# The correction of each corrected hole (a ``gap`` checkpoint at the end of the hole, the eve of the next file's opening) goes through the
# same rule as the opening: it moves back to the OLDEST securities date of the pairs with ``sec.op < hole.end < acc.op``, but only if that
# day is strictly AFTER the last covered day of the previous account file (``hole.start``, whose Saldo Finale is a verification). A new
# day on or before it moves NOTHING: the gap stays at the end of the hole. The stated and the in-flight cash follow the new day as for the
# opening (no account row lies in a hole, so the stated figure is the next file's opening, and only the pair is in flight).
#
# The example: January (opening 0 on 12-31, one salary on 01-05, closes on 01-31), a hole (February), March (opens 1500.00 on 02-28 and holds
# the 03-03 debit of the pair). The bank moved 1400.00 into the account (or 500.00, see ``salary``) in the hole that no file shows; the
# purchase of 300.00 is recorded on ``buy`` and booked on 03-03.

HOLE_SECURITIES_QTY = "300"


def ip9b_hole_set(work: Work, buy_day: str, salary: str) -> Tuple[List[Sec], List[Path]]:
    """The two account exports around the hole and the purchase of 300.00 on ``buy_day`` (booked on 03-03)."""
    secs = [buy_sec(buy_day, "300.00", qty=HOLE_SECURITIES_QTY, value="2026-03-03")]
    january = account_xlsx(work, [salary_acc("2026-01-05", salary)], opening="0", date_from="2026-01-01", date_to="2026-01-31")
    march = account_xlsx(work, [buy_acc("2026-03-03", "300.00")], opening="1500.00", date_from="2026-03-01", date_to="2026-03-31")
    return secs, [january, march]


# name -> (buy day, January's salary, gap day, correction, balances at the END of the listed days, cash of the 01-31 verification).
# Whatever the day, the gap's truth is the bank's 1500.00 plus the 300.00 in flight: stated 1500.00, in flight -300.00, amount 1200.00.
HOLE_MOVES = {
    "last_but_one_day_of_the_hole": ("2026-02-27", "100.00", "2026-02-27", "1400.00", {"2026-01-31": "100.00", "2026-02-26": "100.00", "2026-02-27": "1200.00", "2026-02-28": "1200.00", "2026-03-03": "1200.00", "2026-03-31": "1200.00"}, "100.00"),
    "middle_of_the_hole": ("2026-02-15", "100.00", "2026-02-15", "1400.00", {"2026-01-31": "100.00", "2026-02-14": "100.00", "2026-02-15": "1200.00", "2026-02-28": "1200.00", "2026-03-31": "1200.00"}, "100.00"),
    "the_day_after_the_previous_files_last_day": ("2026-02-01", "100.00", "2026-02-01", "1400.00", {"2026-01-31": "100.00", "2026-02-01": "1200.00", "2026-02-28": "1200.00", "2026-03-31": "1200.00"}, "100.00"),
}
HOLE_STAYS = {
    # The pair is dated on the hole's last day: not before it, it does not straddle.
    "pair_on_the_holes_last_day": ("2026-02-28", "100.00", "2026-02-28", "1400.00", {"2026-01-31": "100.00", "2026-02-27": "100.00", "2026-02-28": "1200.00", "2026-03-31": "1200.00"}, "100.00"),
    # The pair is dated on the previous file's last covered day, or before it: the new day would not be after it, nothing moves.
    "pair_on_the_previous_files_last_day": ("2026-01-31", "1000.00", "2026-02-28", "500.00", {"2026-01-30": "1000.00", "2026-01-31": "700.00", "2026-02-27": "700.00", "2026-02-28": "1200.00", "2026-03-31": "1200.00"}, "700.00"),
    "pair_before_the_previous_files_last_day": ("2026-01-30", "1000.00", "2026-02-28", "500.00", {"2026-01-29": "1000.00", "2026-01-30": "700.00", "2026-01-31": "700.00", "2026-02-27": "700.00", "2026-02-28": "1200.00", "2026-03-31": "1200.00"}, "700.00"),
}


class _HoleChecks:
    @staticmethod
    def check_analysis(work: Work, case: Tuple[Any, ...]) -> None:
        buy_day, salary, gap_day = case[0], case[1], case[2]
        secs, accounts = ip9b_hole_set(work, buy_day, salary)
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert [(item.kind, item.cash.as_of, item.cash.stated, item.cash.in_flight, item.cash.amount) for item in analysis.checkpoints] == [
            ("opening", d("2025-12-31"), Decimal("0"), Decimal(0), Decimal("0")),
            ("gap", d(gap_day), Decimal("1500.00"), Decimal("-300.00"), Decimal("1200.00")),
        ]

    @staticmethod
    async def check_real_path(work: Work, case: Tuple[Any, ...]) -> None:
        buy_day, salary, gap_day, correction, balances, january = case
        secs, accounts = ip9b_hole_set(work, buy_day, salary)
        _table, output = parse_members(work, secs, accounts)
        flow = await first_import(output)
        assert [(checkpoint.as_of, checkpoint.kind) for checkpoint in flow.kept] == [(d("2025-12-31"), "opening"), (d(gap_day), "gap")]
        assert gf_proposals(gf_checkpoint(flow.response, "2025-12-31")) == []
        assert gf_proposals(gf_checkpoint(flow.response, gap_day)) == [("DEPOSIT", Decimal(correction), d(gap_day))]
        assert ip9_balances(flow, list(balances)) == {day: Decimal(value) for day, value in balances.items()}
        assert ip9_never_negative(flow) is None
        verified = gf_verification(flow.response, "2026-01-31")
        assert (verified.ok, gf_cash(verified)) == (True, {"EUR": money(january)})
        closing = gf_verification(flow.response, "2026-03-31")
        assert (closing.ok, gf_cash(closing)) == (True, {"EUR": money("1200.00")})


class TestAPairThatStraddlesAHoleMovesItsGapCheckpoint(_HoleChecks):
    """The gap is dated at the oldest straddling securities day that is after the previous file's last covered day (01-31)."""

    @pytest.mark.parametrize("name", sorted(HOLE_MOVES))
    def test_the_gap_truth_is_dated_at_the_purchase(self, work, name):
        self.check_analysis(work, HOLE_MOVES[name])

    @pytest.mark.asyncio
    @pytest.mark.parametrize("name", sorted(HOLE_MOVES))
    async def test_the_correction_is_dated_there_and_the_cash_never_goes_below_zero(self, work, name):
        await self.check_real_path(work, HOLE_MOVES[name])

    @pytest.mark.asyncio
    async def test_negative_control_with_the_correction_at_the_end_of_the_hole_the_cash_is_below_zero_on_the_purchase_day(self, work):
        """The defect the rule removes, on the same checker: January closes at 100.00, the purchase of 02-27 takes 300.00 and the correction
        (+1400.00) is dated 02-28, so the end of 02-27 is -200.00."""
        secs, accounts = ip9b_hole_set(work, "2026-02-27", "100.00")
        _table, output = parse_members(work, secs, accounts)
        flow = await first_import(output)
        moved = [tx.model_copy(update={"date": d("2026-02-28")}) if tx.type == TransactionType.DEPOSIT and tx.date == d("2026-02-27") else tx for tx in TestTheComputedOpeningOnTheRealPath._ledger(flow)]
        assert any(tx.type == TransactionType.DEPOSIT and tx.date == d("2026-02-28") for tx in moved), "premise: a correction is on 02-28"

        hit = first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(moved))

        assert hit is not None and (hit.day, hit.currency, hit.balance) == (d("2026-02-27"), "EUR", Decimal("-200.00"))


class TestAGapCheckpointStaysWhereItWas(_HoleChecks):
    """A pair dated on the hole's last day, or on or before the previous file's last covered day, moves nothing: the gap stays at 02-28."""

    @pytest.mark.parametrize("name", sorted(HOLE_STAYS))
    def test_the_gap_truth_keeps_its_date(self, work, name):
        self.check_analysis(work, HOLE_STAYS[name])

    @pytest.mark.asyncio
    @pytest.mark.parametrize("name", sorted(HOLE_STAYS))
    async def test_the_correction_keeps_its_date_and_the_cash_never_goes_below_zero(self, work, name):
        await self.check_real_path(work, HOLE_STAYS[name])

    def test_an_account_export_without_balances_inside_the_hole_leaves_no_gap_to_move(self, work):
        """Nothing is dated back when an account row lies between the purchase (02-05) and the end of the hole: an export of February with
        a row on 02-12 and no balances breaks the chain, so the analysis proposes no gap checkpoint at all (and so none to move)."""
        secs = [buy_sec("2026-02-05", "300.00", qty=HOLE_SECURITIES_QTY, value="2026-03-03")]
        january = account_xlsx(work, [salary_acc("2026-01-05", "100.00")], opening="0", date_from="2026-01-01", date_to="2026-01-31")
        february = work.acc([pos_acc("2026-02-12", "-50.00")], "xlsx", date_from="2026-02-01", date_to="2026-02-28")
        march = account_xlsx(work, [buy_acc("2026-03-03", "300.00")], opening="1500.00", date_from="2026-03-01", date_to="2026-03-31")
        analysis = work.analysis(sec=[work.sec(secs)], acc=[january, february, march])
        assert [(item.kind, item.cash.as_of) for item in analysis.checkpoints] == [("opening", d("2025-12-31"))]


# =============================================================================
# IP-2 FOLLOW-UP — A STATED BALANCE INSIDE THE COMPUTED STRETCH, AND THE CASE OF THE CURRENCY CODE
# =============================================================================
#
# B. When any statement has ``E <= as_of < D`` (D the declared opening day) NOTHING is computed: the bank has stated a balance inside the
#    stretch the computation would walk over, and the computed figure would silently replace it. Everything is as before: the checkpoint
#    on D, no proof, no warning, and the bank's own earlier balance stays a verification.
# C. The currency of a row is compared with the statement's without regard to case: a cell written ``Eur`` is euros.


def broken_january_then_closed_february(work: Work) -> List[Path]:
    """Excel 1: 2026-01-01 .. 01-31, 1000.00 on the eve (12-31), rows +300.00 on 01-01 and +200.00 on 01-31, 1600.00 at the end: 1000 + 500
    is not 1600, so the stretch is ``broken`` and it covers its rows, 01-01 .. 01-31. Excel 2: 02-01 .. 02-28, opens at 1600.00 (01-31),
    closed: it opens the history, D = 2026-01-31. The first covered day is 01-01, so E would be 2025-12-31: the very day Excel 1 states."""
    first = work.acc([salary_acc("2026-01-01", "300.00"), Acc("2026-01-31", "ACCREDITO EMOLUMENTI", "STIPENDIO SAMPLE z", "200.00")], "xlsx", opening="1000.00", closing="1600.00", date_from="2026-01-01", date_to="2026-01-31")
    second = account_xlsx(work, [pos_acc("2026-02-10", "-100.00")], opening="1600.00", date_from="2026-02-01", date_to="2026-02-28")
    return [first, second]


def conflicting_december_then_closed_january(work: Work) -> List[Path]:
    """A CSV 12-02 .. 12-09 (first covered day 12-02, E = 12-01), Excel P 12-10 .. 12-20 (100.00 -> 150.00, adds up), Excel Q 12-21 ..
    12-31 that opens at 160.00 on 12-20 (P says 150.00 that day: a conflicting day inside the stretch), then Excel R 01-01 .. 01-31 opening
    at 200.00 on 12-31 (closed): D = 2025-12-31. Everything is contiguous, so the stretch qualifies."""
    csv_file = work.acc([pos_acc("2025-12-02", "-10.00"), pos_acc("2025-12-09", "-10.00", "b")])
    p = account_xlsx(work, [salary_acc("2025-12-15", "50.00")], opening="100.00", date_from="2025-12-10", date_to="2025-12-20")
    q = account_xlsx(work, [salary_acc("2025-12-25", "40.00")], opening="160.00", date_from="2025-12-21", date_to="2025-12-31")
    r = account_xlsx(work, [salary_acc("2026-01-10", "40.00")], opening="200.00", date_from="2026-01-01", date_to="2026-01-31")
    return [csv_file, p, q, r]


class TestAStatedBalanceInsideTheStretchStopsTheComputation:
    def test_a_broken_file_that_states_the_eve_keeps_its_own_balance(self, work):
        analysis = work.analysis(sec=[work.sec([transfer_sec("2025-12-20", BOND_B, "1000")])], acc=broken_january_then_closed_february(work))
        assert analysis.cash_spans == [(d("2026-01-01"), d("2026-02-28"))], "premise: one stretch from the first file's first row"
        assert analysis.opening_statement is not None and analysis.opening_statement.as_of == d("2026-01-31"), "premise: D is the second Excel's opening"
        assert [(interval.start.as_of, interval.kind) for interval in analysis.intervals][0] == (d("2025-12-31"), "broken"), "premise: the first file does not add up"
        (opening,) = analysis_openings(analysis)
        assert (opening.cash.as_of, opening.cash.stated, opening.cash.computed_from) == (d("2026-01-31"), Decimal("1600.00"), None)
        assert (d("2025-12-31"), Decimal("1000.00")) in [(item.as_of, item.amount) for item in analysis.verifications], "the bank's own figure is still compared"

    def test_the_parse_has_no_proof_no_warning_and_the_verification_line(self, work):
        secs = [transfer_sec("2025-12-20", BOND_B, "1000")]
        table, output = parse_members(work, secs, broken_january_then_closed_february(work))
        (line,) = truths(records_of(table), "truth_cash")
        assert (line["lf_checkpoint"], line["lf_proof"], Decimal(line["lf_value"])) == ("2026-01-31", "", Decimal("1600.00"))
        assert computed_notices(output) == []
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [d("2026-01-31")]
        assert (d("2025-12-31"), {"EUR": Decimal("1000.00")}) in [(item.as_of, cash_of(item.cash)) for item in output.verifications]
        assert "2025-12-31" in {record["lf_checkpoint"] for record in truths(records_of(table), "verification")}

    def test_a_conflicting_day_inside_the_stretch_computes_nothing(self, work):
        """Two files state different balances for 12-20 (150.00 and 160.00). The conflict lies between E and D: the bank contradicts itself
        there, so no figure is worked out across it. (The statements P and Q state inside the stretch are enough to stop the computation;
        a conflicting day cannot be built without them, since only statements make one.)"""
        secs = [transfer_sec("2025-11-20", BOND_B, "1000")]
        accounts = conflicting_december_then_closed_january(work)
        analysis = work.analysis(sec=[work.sec(secs)], acc=accounts)
        assert analysis.conflicting_days == [d("2025-12-20")], "premise"
        assert analysis.opening_statement is not None and analysis.opening_statement.as_of == d("2025-12-31"), "premise"
        assert analysis.cash_spans[0][0] <= analysis.opening_statement.as_of <= analysis.cash_spans[0][1], "premise: the stretch would qualify"
        table, output = parse_members(work, secs, accounts)
        (opening,) = analysis_openings(analysis)
        assert (opening.cash.as_of, opening.cash.computed_from) == (d("2025-12-31"), None)
        assert computed_notices(output) == []
        assert [record["lf_proof"] for record in truths(records_of(table), "truth_cash")] == [""]


class TestTheCurrencyCodeOfARowIsNotCaseSensitive:
    def test_a_row_written_eur_is_summed_like_eur(self, work):
        """The cell says ``Eur`` (the reader keeps the case of a row's code; the statement's is upper-cased). 2500.00 - (1600.00 - 50.00)
        = 950.00: the mixed-case row counts as euros."""
        mixed = Acc("2026-01-10", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 mixed", "-50.00", currency="Eur")
        secs = [transfer_sec("2026-01-02", BOND_B, "1000")]
        analysis = work.analysis(sec=[work.sec(secs)], acc=[work.acc(early_csv_rows(mixed)), early_excel(work)])
        assert [row.currency for row in analysis.account if row.op == d("2026-01-10")] == ["Eur"], "premise: the code is read as written"
        (opening,) = analysis_openings(analysis)
        assert (opening.cash.as_of, opening.cash.stated, opening.cash.currency) == (EARLY_EVE, Decimal("950.00"), "EUR")


# =============================================================================
# IP-3 (15/12/2026, developer decision D2) — A SECURITIES EXPORT ALONE IS A REPORT SET
# =============================================================================
#
# The account role is optional, the securities role is required. The original of either export still raises BRIMSetRequiredError (a
# member is never imported outside its set), but its ``missing_roles`` names only the REQUIRED roles other than its own: a securities
# original -> [], an account original -> ["securities"]. The preview of a set of securities only is complete and shows the account
# role as missing and not required; a set of the account only is incomplete. A set with no account row at all says so once
# (``ca_no_account_export``, info), next to ``ca_no_account_neutral``.
#
# Hand figures, from the securities rows of the history sample (read with the module's reader): the transfer in of 2025-02-03 and SIX rows
# with a Controvalore and no account export (the 2026-04-15 coupon, 87.50, is no longer paired with the account's: it is a ``no_account``
# row of its own, net, no TAX): 03-10 purchase 5000.00, 06-20 fund subscription 4000.00, 09-15 coupon 100.00, 2026-02-02 redemption
# 4400.00, 03-15 coupon 100.00, 04-15 coupon 87.50. Cash at the end of each day: 03-10 0, 06-20 0, 09-15 100.00, 2026-02-02 100.00,
# 03-15 200.00, 04-15 287.50 (the neutral legs are the two DEPOSITs and the WITHDRAWAL).

NO_ACCOUNT_EXPORT = "ca_no_account_export"
NO_ACCOUNT_NEUTRAL = "ca_no_account_neutral"
SECURITIES_ALONE_CASH = {"2025-03-10": "0", "2025-06-20": "0", "2025-09-15": "100.00", "2026-02-02": "100.00", "2026-03-15": "200.00", "2026-04-15": "287.50"}


@builder("securities_alone")
def _securities_alone(work: Work) -> Dict[str, List[Path]]:
    """The securities export of the history sample set and nothing else: the account role is absent."""
    return set_of([HISTORY_SECURITIES], [])


@builder("securities_and_an_account_with_a_period_only")
def _securities_and_an_account_with_a_period_only(work: Work) -> Dict[str, List[Path]]:
    """The same securities, and an account export that declares a period (May 2026) and states NO balance and NO row: nothing of it
    reaches the combined table (no account row, no truth line)."""
    return set_of([HISTORY_SECURITIES], [work.acc([], "xlsx", date_from="2026-05-01", date_to="2026-05-31")])


@builder("securities_and_an_account_with_balances_only")
def _securities_and_an_account_with_balances_only(work: Work) -> Dict[str, List[Path]]:
    """The same securities, and an account export with a period (May 2026), its opening and closing balance (1000.00 both) and no row:
    no account row in the table, but the bank's balances are in it as truth lines (an opening checkpoint, a verification)."""
    return set_of([HISTORY_SECURITIES], [work.acc([], "xlsx", opening="1000.00", closing="1000.00", date_from="2026-05-01", date_to="2026-05-31")])


def preview_of(work: Work, monkeypatch: pytest.MonkeyPatch, files: Sequence[Path]) -> Any:
    """``build_preview`` of the files uploaded together (the real storage, in a temporary folder)."""
    return TestAccountMayStartLate._preview(work, monkeypatch, files)


def account_rows_of(records: Sequence[Dict[str, str]]) -> List[Dict[str, str]]:
    """The data rows of a combined table that come from an account export (``account:13``, ``account#2:5``, alone or in a pair)."""
    return [record for record in by_kind(records, *DATA_KINDS) if any(part.startswith("account") for part in record["lf_source"].split(" + "))]


def notices_of(output: BRIMParseOutput, code: str) -> List[Any]:
    return [notice for notice in output.warnings if notice.code == code]


class TestTheRolesOfAnOriginalAndOfTheSet:
    def test_the_fifth_sample_set_is_the_history_securities_alone(self):
        sets = ca_plugin().test_sample_sets
        assert len(sets) == 5, "four sets with an account export, then one without"
        assert sets[4] == {ROLE_SECURITIES: [HISTORY_SECURITIES.name]}
        assert ca_plugin().detect_role(SAMPLE_DIR / sets[4][ROLE_SECURITIES][0]) == ROLE_SECURITIES

    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_guard_an_account_export_alone_is_refused_and_asks_for_the_securities(self, work, kind):
        with pytest.raises(BRIMSetRequiredError) as raised:
            ca_plugin().parse(work.acc([pos_acc("2026-02-05", "-1.00")], kind), broker_id=BROKER_ID)
        assert raised.value.missing_roles == [ROLE_SECURITIES]

    def test_the_original_of_the_securities_history_sample_is_refused_with_nothing_missing(self):
        with pytest.raises(BRIMSetRequiredError) as raised:
            ca_plugin().parse(HISTORY_SECURITIES, broker_id=BROKER_ID)
        assert raised.value.missing_roles == []

    def test_the_core_guard_still_names_every_required_role(self):
        """``ensure_parseable`` is unchanged: with the real plugin the required roles are the securities one only."""
        info = BRIMFileInfo(file_id="f-1", filename="securities.xlsx", size_bytes=10, status=BRIMFileStatus.UPLOADED, uploaded_at=datetime(2026, 9, 30, 12, 0, tzinfo=UTC), compatible_plugins=[PLUGIN_CODE], target_broker_id=BROKER_ID, kind="original")
        with pytest.raises(BRIMSetRequiredError) as raised:
            brim_report_sets.ensure_parseable(ca_plugin(), info)
        assert raised.value.missing_roles == [ROLE_SECURITIES]


class TestThePreviewOfASetWithoutAnAccountExport:
    def test_a_securities_export_alone_is_a_complete_set(self, work, monkeypatch):
        preview = preview_of(work, monkeypatch, [HISTORY_SECURITIES])
        roles = {role.code: role for role in preview.roles}
        assert preview.complete is True
        assert preview.missing == []
        assert (roles[ROLE_SECURITIES].status, roles[ROLE_SECURITIES].required) == ("present", True)
        assert (roles[ROLE_ACCOUNT].status, roles[ROLE_ACCOUNT].required, roles[ROLE_ACCOUNT].file_ids) == ("missing", False, [])
        assert not [notice.code for notice in preview.warnings if notice.code.startswith("coverage_")], "no coverage warning for an export that is not there"
        assert not [notice.code for notice in preview.warnings if (notice.context or {}).get("role") == ROLE_ACCOUNT]
        assert [(segment.start, segment.end) for segment in preview.segments] == [(d("2025-02-03"), d("2026-04-15"))], "the set is described like any other"
        assert preview.gaps == []

    def test_guard_an_account_export_alone_is_incomplete_and_names_the_securities(self, work, monkeypatch):
        preview = preview_of(work, monkeypatch, [HISTORY_ACCOUNT])
        roles = {role.code: role for role in preview.roles}
        assert preview.complete is False
        assert [item.role for item in preview.missing] == [ROLE_SECURITIES]
        assert (roles[ROLE_SECURITIES].status, roles[ROLE_SECURITIES].required) == ("missing", True)
        assert roles[ROLE_ACCOUNT].status == "present"

    def test_no_file_at_all_misses_the_securities_only(self, work, monkeypatch):
        preview = preview_of(work, monkeypatch, [])
        assert preview.complete is False
        assert [item.role for item in preview.missing] == [ROLE_SECURITIES]

    def test_guard_the_two_exports_together_are_still_complete(self, work, monkeypatch):
        preview = preview_of(work, monkeypatch, [HISTORY_SECURITIES, HISTORY_ACCOUNT])
        assert (preview.complete, preview.missing) == (True, [])
        assert {role.code: role.status for role in preview.roles} == {ROLE_SECURITIES: "present", ROLE_ACCOUNT: "present"}


class TestASecuritiesOnlySetImports:
    def test_the_rows_are_standalone_no_account_rows(self, tmp_path_factory):
        run = run_of("securities_alone", tmp_path_factory)
        data = by_kind(run.records, *DATA_KINDS)
        assert [record["lf_row_kind"] for record in data] == ["standalone"] * 7
        assert sorted(record["lf_reason"] for record in data) == ["", *["no_account"] * 6], "the transfer in has no reason; the six rows with a Controvalore are no_account"
        assert [record for record in run.records if record["lf_row_kind"] not in DATA_KINDS] == [], "no truth line of any kind"

    def test_the_transactions_are_the_hand_figures(self, tmp_path_factory):
        assert tx_tuples(run_of("securities_alone", tmp_path_factory).output) == expected(
            ("ADJUSTMENT", "2025-02-03", "1000", None, BOND_B),
            ("DEPOSIT", "2025-03-10", "0", "5000.00", None),
            ("BUY", "2025-03-10", "5000", "-5000.00", BOND_B),
            ("DEPOSIT", "2025-06-20", "0", "4000.00", None),
            ("BUY", "2025-06-20", "1867.178", "-4000.00", FUND_X),
            ("INTEREST", "2025-09-15", "0", "100.00", BOND_B),
            ("SELL", "2026-02-02", "-100", "4400.00", FUND_X),
            ("WITHDRAWAL", "2026-02-02", "0", "-4400.00", None),
            ("INTEREST", "2026-03-15", "0", "100.00", BOND_B),
            ("INTEREST", "2026-04-15", "0", "87.50", BOND_B),
        )

    def test_the_legs_are_the_neutral_legs_of_the_no_account_rows(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        legs = legs_of(output)
        assert sorted((leg.type.value, leg.date.isoformat()) for leg in legs) == [("DEPOSIT", "2025-03-10"), ("DEPOSIT", "2025-06-20"), ("WITHDRAWAL", "2026-02-02")]
        assert all("no_account_cover" in (leg.tags or []) for leg in legs)

    def test_there_is_no_checkpoint_no_verification_and_no_computed_opening(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        assert output.checkpoints == [] and output.verifications == []
        assert computed_notices(output) == []

    def test_the_neutral_notice_counts_the_six_rows(self, tmp_path_factory):
        (notice,) = notices_of(run_of("securities_alone", tmp_path_factory).output, NO_ACCOUNT_NEUTRAL)
        assert notice.severity == "info" and notice.context == {"count": 6} and notice.evidence

    @pytest.mark.asyncio
    async def test_the_cash_never_goes_below_zero_and_the_balances_are_the_hand_figures(self, tmp_path_factory):
        """The real path: ``apply_history`` and the gap-fix have nothing to correct (no checkpoint), the ledger is the parse itself."""
        flow = await first_import(run_of("securities_alone", tmp_path_factory).output)
        assert flow.kept == [] and flow.response.checkpoints == [] and flow.response.verifications == []
        movements = TestNoAccountCashNeverGoesNegative._movements(flow.selection)

        assert first_negative_cash(movements) is None
        assert {day: native_balances(movements, as_of=d(day))[BROKER_ID]["EUR"] for day in SECURITIES_ALONE_CASH} == {day: Decimal(amount) for day, amount in SECURITIES_ALONE_CASH.items()}

    @pytest.mark.asyncio
    async def test_negative_control_without_the_legs_the_first_purchase_goes_below_zero(self, tmp_path_factory):
        flow = await first_import(run_of("securities_alone", tmp_path_factory).output)
        legless = [tx for tx in flow.selection if not (tx.description or "").startswith("Cassa neutra")]
        assert len(legless) == len(flow.selection) - 3, "premise: three legs"
        hit = first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(legless))
        assert hit is not None and (hit.day, hit.balance) == (d("2025-03-10"), Decimal("-5000.00"))


class TestTheNoAccountExportNotice:
    """``ca_no_account_export``: info, no parameters, once, when the combined table holds no account row at all."""

    def test_a_securities_only_set_gets_it_once_next_to_the_neutral_one(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        (notice,) = notices_of(output, NO_ACCOUNT_EXPORT)
        assert notice.severity == "info"
        assert not notice.context, "no parameters"
        assert len(notices_of(output, NO_ACCOUNT_NEUTRAL)) == 1

    def test_an_account_export_with_a_period_only_gets_it_too(self, tmp_path_factory):
        """No rows and no balances: the table is the same as with no account export (no account row, no truth line), so the notice stays.
        It is a statement about the table."""
        run = run_of("securities_and_an_account_with_a_period_only", tmp_path_factory)
        assert account_rows_of(run.records) == [], "premise: no account row in the table"
        assert [record for record in run.records if record["lf_row_kind"] not in DATA_KINDS] == [], "premise: no truth line either"
        (notice,) = notices_of(run.output, NO_ACCOUNT_EXPORT)
        assert notice.severity == "info" and not notice.context

    def test_an_account_export_that_states_its_balances_does_not_get_it(self, tmp_path_factory):
        """The export has no row, but it is there and the bank's balances are compared with the ledger (truth lines): saying that no
        account export was given would be false. The table holds no account row (premise) and does hold truth lines."""
        run = run_of("securities_and_an_account_with_balances_only", tmp_path_factory)
        assert account_rows_of(run.records) == [], "premise: no account row in the table"
        assert {record["lf_row_kind"] for record in run.records} >= {"truth_cash", "verification"}, "premise: the balances are truth lines"
        assert [checkpoint.as_of for checkpoint in run.output.checkpoints] == [d("2026-04-30")], "premise: an opening checkpoint on the eve of the period"
        assert [verification.as_of for verification in run.output.verifications] == [d("2026-05-31")], "premise: a verification on its last day"
        assert notices_of(run.output, NO_ACCOUNT_EXPORT) == []
        assert len(notices_of(run.output, NO_ACCOUNT_NEUTRAL)) == 1, "the rows before the account are still no_account rows"

    @pytest.mark.parametrize("name", ["sample_set_0", "sample_set_1", "sample_set_2", "early", "kinds"])
    def test_a_set_with_account_rows_never_gets_it(self, tmp_path_factory, name):
        run = run_of("no_account_kinds" if name == "kinds" else name, tmp_path_factory)
        assert account_rows_of(run.records), "premise: the table holds account rows"
        assert notices_of(run.output, NO_ACCOUNT_EXPORT) == []


# =============================================================================
# IP-2b PART 1 — THE COMPUTED OPENING NO LONGER NEEDS THE ACCOUNT FILES TO BE CONTINUOUS
# =============================================================================
#
# The eve E of the first covered day is computed whenever the first covered day is not after the stated opening day D: the days
# between the covered stretches (or after the last row of a CSV up to D) that no account file covers are treated as empty days. The
# two blockers stay (a bank balance in [E, D); a row in (E, D] whose amount cannot be read). The notice carries three more keys: the
# first and the last uncovered day in [first, D] (ISO text, ``""`` when every day is covered) and how many there are (int).
#
# Hand figures (all share the Excel of ``early_excel``: period 03-01 .. 03-31, 2500.00 on 02-28, one transfer in of 1000 on 01-02):
#   weekend  CSV 01-05 -300.00, 01-20 +2000.00, 02-26 -100.00 (sum 1600.00): stated at E 900.00; uncovered 02-27 .. 02-28, 2 days;
#   hole     CSV 01-05 -300.00, 01-20 +2000.00, 02-10 -100.00 | CSV 02-20 -50.00, 02-28 -50.00 (sum 1500.00): stated 1000.00;
#            uncovered 02-11 .. 02-19, 9 days (the second CSV ends on 02-28 and the Excel starts on 03-01: one stretch from 02-20);
#   tail     CSV 01-05 -300.00, 01-20 +2000.00, 02-20 -100.00 (sum 1600.00): stated 900.00; uncovered 02-21 .. 02-28, 8 days.


def weekend_set(work: Work) -> List[Path]:
    return [work.acc([pos_acc("2026-01-05", "-300.00"), salary_acc("2026-01-20", "2000.00"), pos_acc("2026-02-26", "-100.00", "b")]), early_excel(work)]


def hole_set(work: Work) -> List[Path]:
    first = work.acc([pos_acc("2026-01-05", "-300.00"), salary_acc("2026-01-20", "2000.00"), pos_acc("2026-02-10", "-100.00", "b")])
    second = work.acc([pos_acc("2026-02-20", "-50.00", "c"), pos_acc("2026-02-28", "-50.00", "d")])
    return [first, second, early_excel(work)]


def tail_set(work: Work) -> List[Path]:
    return [work.acc([pos_acc("2026-01-05", "-300.00"), salary_acc("2026-01-20", "2000.00"), pos_acc("2026-02-20", "-100.00", "b")]), early_excel(work)]


UNCOVERED_CASES = [
    pytest.param(weekend_set, "900.00", ("2026-02-27", "2026-02-28", 2), id="weekend"),
    pytest.param(hole_set, "1000.00", ("2026-02-11", "2026-02-19", 9), id="hole"),
    pytest.param(tail_set, "900.00", ("2026-02-21", "2026-02-28", 8), id="tail"),
]
UNCOVERED_SECURITIES = [transfer_sec("2026-01-02", BOND_B, "1000")]


class TestTheOpeningIsComputedAcrossUncoveredDays:
    @pytest.mark.parametrize(("make", "stated", "uncovered"), UNCOVERED_CASES)
    def test_the_opening_is_computed_at_the_eve_of_the_first_covered_day(self, work, make, stated, uncovered):
        analysis = work.analysis(sec=[work.sec(UNCOVERED_SECURITIES)], acc=make(work))
        assert analysis.cash_spans[0][0] == d("2026-01-05") and analysis.cash_spans[0][1] < EARLY_DECLARED, "premise: the first stretch stops before the stated day"
        (opening,) = analysis_openings(analysis)
        assert (opening.cash.as_of, opening.cash.stated, opening.cash.computed_from) == (EARLY_EVE, Decimal(stated), EARLY_DECLARED)

    @pytest.mark.parametrize(("make", "stated", "uncovered"), UNCOVERED_CASES)
    def test_the_notice_names_the_uncovered_days(self, work, make, stated, uncovered):
        table, output = parse_members(work, UNCOVERED_SECURITIES, make(work))
        (notice,) = computed_notices(output)
        assert notice.context == {"date": "2026-01-04", "amount": stated, "currency": "EUR", "statement_date": "2026-02-28", "uncovered_from": uncovered[0], "uncovered_to": uncovered[1], "uncovered_days": uncovered[2]}
        assert isinstance(notice.context["uncovered_days"], int)
        (line,) = truths(records_of(table), "truth_cash")
        assert (line["lf_checkpoint"], line["lf_proof"], Decimal(line["lf_value"])) == ("2026-01-04", f"computed:2026-02-28:{stated}", Decimal(stated))

    def test_a_fully_covered_set_has_empty_uncovered_keys(self, tmp_path_factory):
        """The early sample set: the CSV ends on 02-28 and the Excel starts on 03-01, no day is missing."""
        (notice,) = computed_notices(run_of("early", tmp_path_factory).output)
        assert (notice.context["uncovered_from"], notice.context["uncovered_to"], notice.context["uncovered_days"]) == ("", "", 0)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(("make", "stated", "uncovered"), UNCOVERED_CASES)
    async def test_the_real_path_agrees_with_the_bank_on_the_stated_day_and_never_goes_below_zero(self, work, make, stated, uncovered):
        _table, output = parse_members(work, UNCOVERED_SECURITIES, make(work))
        flow = await first_import(output)
        opening = gf_checkpoint(flow.response, "2026-01-04")
        assert gf_proposals(opening) == [("DEPOSIT", Decimal(stated), EARLY_EVE)]
        declared = gf_verification(flow.response, "2026-02-28")
        assert (declared.ok, gf_cash(declared)) == (True, {"EUR": money("2500.00")})
        ledger = [*flow.selection, *[tx for result in flow.response.checkpoints for tx in result.proposals]]
        assert first_negative_cash(TestNoAccountCashNeverGoesNegative._movements(ledger)) is None


class TestASecuritiesRowInAnUncoveredDay:
    """A BUY with a Controvalore on 2026-02-27, a day inside [first, D] that no account file covers (the weekend set): it has no account
    to be paired with, so it is a ``no_account`` row with its neutral leg (IP-1). Its money really moved at the bank on a day the files
    do not show, so the computed opening is NOT worked out (IP-2b, blocker B1): the opening stays at D (02-28) and the CSV rows run
    before it, exactly as before the computed opening existed. The cash is therefore not pinned here (it goes below zero until D)."""

    SECURITIES = [*UNCOVERED_SECURITIES, buy_sec("2026-02-27", "250.00", name=BOND_B, qty="5000")]

    def test_the_row_is_a_no_account_row(self, work):
        analysis = work.analysis(sec=[work.sec(self.SECURITIES)], acc=weekend_set(work))
        row = next(item for item in analysis.securities if item.op == d("2026-02-27"))
        assert outcome_of(row) == ("standalone", "no_account")

    def test_it_has_its_neutral_leg_and_the_opening_stays_at_the_stated_day(self, work):
        table, output = parse_members(work, self.SECURITIES, weekend_set(work))
        assert sorted((leg.type.value, leg.date.isoformat(), leg.cash.amount) for leg in legs_of(output)) == [("DEPOSIT", "2026-02-27", Decimal("250.00"))]
        assert computed_notices(output) == []
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [EARLY_DECLARED]
        assert [record["lf_proof"] for record in truths(records_of(table), "truth_cash")] == [""]


class TestTheBlockersStillBlockWhenDaysAreUncovered:
    def test_an_unreadable_amount_in_the_stretch_stops_the_computation(self, work):
        bad = Acc("2026-01-10", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 bad", "abc")
        accounts = [work.acc([pos_acc("2026-01-05", "-300.00"), bad, pos_acc("2026-02-26", "-100.00", "b")]), early_excel(work)]
        analysis = work.analysis(sec=[work.sec(UNCOVERED_SECURITIES)], acc=accounts)
        assert [row.amount for row in analysis.account if row.op == d("2026-01-10")] == [None], "premise: the amount is unreadable"
        _table, output = parse_members(work, UNCOVERED_SECURITIES, accounts)
        assert computed_notices(output) == []
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [EARLY_DECLARED]

    def test_a_bank_balance_inside_the_stretch_stops_the_computation(self, work):
        """The broken January of the B case, with the second Excel moved to start on 02-03 (it states 1600.00 on 02-02): 02-01 and 02-02
        are no file's, so D = 2026-02-02 lies beyond the first stretch (01-01 .. 01-31). Excel 1 states 1000.00 on 2025-12-31 (that is E)
        and 1600.00 on 01-31: balances the bank states inside [E, D). Nothing is computed."""
        securities = [transfer_sec("2025-12-20", BOND_B, "1000")]
        first, _second = broken_january_then_closed_february(work)
        later = account_xlsx(work, [pos_acc("2026-02-10", "-100.00")], opening="1600.00", date_from="2026-02-03", date_to="2026-02-28")
        analysis = work.analysis(sec=[work.sec(securities)], acc=[first, later])
        assert analysis.opening_statement is not None and analysis.opening_statement.as_of == d("2026-02-02"), "premise: D is the second Excel's opening"
        assert analysis.cash_spans[0][0] == d("2026-01-01") and analysis.cash_spans[0][1] == d("2026-01-31"), "premise: the first stretch stops before D"
        _table, output = parse_members(work, securities, [first, later])
        assert computed_notices(output) == []
        assert [checkpoint.as_of for checkpoint in output.checkpoints] == [d("2026-02-02")]


# =============================================================================
# IP-2b PART 2 — THE VERIFICATION OF THE STATED DAY REPLACES THE OPENING A LATER IMPORT DROPS
# =============================================================================
#
# When the opening is computed (at E), the bank's figure on D is also a correction a later import older than the history still needs:
# E lies before the eve of H0 and its checkpoint is dropped, so the declared balance of D would only be compared. The verification
# line of D then carries ``lf_proof == "replaces_opening"`` and the parse reads it back into ``corrects_if_opening_dropped``. No other
# verification carries it, and the output of every set whose opening is not computed is unchanged.

LATER_HISTORY = [(d("2026-02-01"), "import,credit_agricole")]  # an earlier import: one tagged DEPOSIT of 2000.00 on 2026-02-01 (H0 = 02-01)


def verification_flags(output: BRIMParseOutput) -> Dict[str, bool]:
    return {item.as_of.isoformat(): item.corrects_if_opening_dropped for item in output.verifications}


def verification_proofs(records: Sequence[Dict[str, str]]) -> Dict[str, str]:
    return {record["lf_checkpoint"]: record["lf_proof"] for record in truths(records, "verification")}


class TestOnlyTheOpeningDayVerificationOfAComputedOpeningReplacesIt:
    def test_the_early_set_marks_the_verification_of_the_stated_day_only(self, tmp_path_factory):
        run = run_of("early", tmp_path_factory)
        assert verification_proofs(run.records) == {"2026-02-28": REPLACES_OPENING, "2026-03-31": ""}
        assert verification_flags(run.output) == {"2026-02-28": True, "2026-03-31": False}

    @pytest.mark.parametrize(("make", "stated", "uncovered"), UNCOVERED_CASES)
    def test_a_computed_opening_across_uncovered_days_marks_it_too(self, work, make, stated, uncovered):
        table, output = parse_members(work, UNCOVERED_SECURITIES, make(work))
        assert verification_proofs(records_of(table)) == {"2026-02-28": REPLACES_OPENING, "2026-03-31": ""}
        assert verification_flags(output) == {"2026-02-28": True, "2026-03-31": False}

    @pytest.mark.parametrize("position", [0, 1, 2], ids=["main", "gap", "history"])
    def test_the_old_sample_sets_mark_nothing(self, tmp_path_factory, position):
        run = run_of(f"sample_set_{position}", tmp_path_factory)
        assert run.output.verifications, "premise: the set has verifications"
        assert set(verification_proofs(run.records).values()) == {""}
        assert not any(verification_flags(run.output).values())

    def test_an_opening_that_is_not_computed_marks_nothing(self, work):
        """The unreadable amount keeps the opening on the declared day (D): its verification is the same as before."""
        bad = Acc("2026-01-10", "PAGAMENTO TRAMITE POS", "POS CARTA 00000000 bad", "abc")
        table, output = parse_members(work, [transfer_sec("2026-01-02", BOND_B, "1000")], [work.acc(early_csv_rows(bad)), early_excel(work)])
        assert computed_notices(output) == [] and output.verifications, "premise: not computed, with verifications"
        assert set(verification_proofs(records_of(table)).values()) == {""}
        assert not any(verification_flags(output).values())

    def test_a_bank_balance_inside_the_stretch_marks_nothing(self, work):
        securities = [transfer_sec("2025-12-20", BOND_B, "1000")]
        table, output = parse_members(work, securities, broken_january_then_closed_february(work))
        assert computed_notices(output) == [] and output.verifications, "premise"
        assert set(verification_proofs(records_of(table)).values()) == {""}
        assert not any(verification_flags(output).values())

    def test_a_securities_only_set_has_nothing_to_mark(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        assert output.verifications == [] and verification_flags(output) == {}


class TestALaterImportOlderThanTheHistoryKeepsTheCorrectionAtTheStatedDay:
    """LibreFolio holds tagged history from 2026-02-01 (H0), so the early set (E = 2026-01-04) is older than the eve of H0 (01-31): the
    opening checkpoint at E is dropped and the declared balance of 02-28 must correct instead. Hand figures: the bank states 2500.00
    on 02-28; the ledger there holds the seeded 2000.00, the coupon of 02-10 (+87.50) and the payment of 02-28 (-100.00) = 1987.50;
    the correction is a DEPOSIT of 512.50 dated 02-28. The set's own rows before 02-01 are already represented, and are not imported."""

    @pytest.mark.asyncio
    async def test_the_opening_is_dropped_and_the_stated_day_becomes_a_gap_correction(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output, seeded=LATER_HISTORY)
        assert flow.history_start == d("2026-02-01")
        assert [(checkpoint.as_of, checkpoint.kind) for checkpoint in flow.kept] == [(EARLY_DECLARED, "gap")]
        assert [result.as_of for result in flow.response.checkpoints] == [EARLY_DECLARED], "no checkpoint at E any more"
        correction = gf_checkpoint(flow.response, "2026-02-28")
        assert (correction.kind, gf_cash(correction)) == ("gap", {"EUR": (Decimal("2500.00"), Decimal("1987.50"), Decimal("512.50"))})
        assert gf_proposals(correction) == [("DEPOSIT", Decimal("512.50"), EARLY_DECLARED)]
        assert gf_positions(correction, flow.titles) == {}, "cash only: the verification states no position"

    @pytest.mark.asyncio
    async def test_the_stated_day_is_no_longer_a_verification_and_the_end_balance_still_agrees(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output, seeded=LATER_HISTORY)
        assert [result.as_of for result in flow.response.verifications] == [d("2026-03-31")]
        closing = gf_verification(flow.response, "2026-03-31")
        assert (closing.ok, gf_cash(closing)) == (True, {"EUR": money("4587.50")})

    @pytest.mark.asyncio
    async def test_the_proposal_is_what_a_declared_opening_at_the_stated_day_proposed_before_the_computed_opening_existed(self, tmp_path_factory):
        """The same later import of the same set, the output rewritten as the code before IP-2 wrote it: an ``opening`` checkpoint on
        02-28 with the bank's cash, and no verification there. The correction is the same."""
        output = run_of("early", tmp_path_factory).output
        before = output.model_copy(update={"checkpoints": [BRIMCheckpoint(as_of=EARLY_DECLARED, kind="opening", cash=[BRIMTruthCash(currency="EUR", amount=Decimal("2500.00"))])], "verifications": [item for item in output.verifications if item.as_of != EARLY_DECLARED]})
        old_flow = await first_import(before, seeded=LATER_HISTORY)
        new_flow = await first_import(output, seeded=LATER_HISTORY)
        old, new = gf_checkpoint(old_flow.response, "2026-02-28"), gf_checkpoint(new_flow.response, "2026-02-28")
        assert (gf_cash(new), gf_proposals(new)) == (gf_cash(old), gf_proposals(old))

    @pytest.mark.asyncio
    async def test_guard_a_first_import_keeps_the_opening_at_e_and_the_verification_of_the_stated_day(self, tmp_path_factory):
        flow = await first_import(run_of("early", tmp_path_factory).output)
        assert [(checkpoint.as_of, checkpoint.kind) for checkpoint in flow.kept] == [(EARLY_EVE, "opening")]
        assert [result.as_of for result in flow.response.verifications] == [EARLY_DECLARED, d("2026-03-31")]

    @pytest.mark.asyncio
    async def test_guard_a_later_import_that_does_not_drop_the_opening_keeps_the_verification(self, tmp_path_factory):
        """H0 = 2026-01-05, so the eve of H0 is E: the opening checkpoint stays and nothing is converted."""
        flow = await first_import(run_of("early", tmp_path_factory).output, seeded=[(d("2026-01-05"), "import,credit_agricole")])
        assert [checkpoint.as_of for checkpoint in flow.kept] == [EARLY_EVE]
        assert EARLY_DECLARED in [result.as_of for result in flow.response.verifications]


# =============================================================================
# IP-2b FOLLOW-UP — B1: A SECURITIES ROW WITH MONEY IN A DAY NO FILE COVERS BLOCKS THE COMPUTATION; THE MESSAGE; THE COMMENTS
# =============================================================================
#
# The computed opening assumes that nothing moved on the days no account file covers. A securities row with a Controvalore whose
# operation day OR value day (whichever is not None) lies in (E, D] on such a day moved real money there: the assumption is false and
# the computed balance would be wrong, even negative. The opening then stays as before (checkpoint at D, no proof, no notice, no
# ``replaces_opening``). Rows without a Controvalore, rows dated up to E, rows whose days are all covered and rows after D do not block.
#
# Base set: CSV 2026-01-02 .. 01-31 (-10.00 on 01-02, +3000.00 salary on 01-10, -10.00 on 01-31; sum 2980.00), no file for 02-01 .. 02-28
# (28 days), Excel from 03-01 stating 0.00 on 02-28 (D). E = 2026-01-01. Computed, the cash at E would be 0.00 - 2980.00 = -2980.00.

B1_BASE_ROWS = [pos_acc("2026-01-02", "-10.00"), salary_acc("2026-01-10", "3000.00"), pos_acc("2026-01-31", "-10.00", "b")]
B1_EVE = d("2026-01-01")


def b1_accounts(work: Work, *extra: Acc) -> List[Path]:
    return [work.acc([*B1_BASE_ROWS, *extra]), early_excel(work, opening="0.00")]


def b1_assert_not_computed(work: Work, securities: Sequence[Sec], accounts: Sequence[Path]) -> None:
    analysis = work.analysis(sec=[work.sec(securities)], acc=accounts)
    assert analysis.cash_spans[0][0] == d("2026-01-02") and analysis.opening_statement.as_of == EARLY_DECLARED, "premise: first covered day 01-02, D = 02-28"
    table, output = parse_members(work, securities, accounts)
    TestTheOpeningIsNotComputed._assert_as_before(analysis, table, output, EARLY_DECLARED)
    assert REPLACES_OPENING not in verification_proofs(records_of(table)).values()
    assert not any(verification_flags(output).values())


class TestASecuritiesRowWithMoneyInAnUncoveredDayBlocks:
    def test_1_a_purchase_in_the_hole_blocks(self, work):
        b1_assert_not_computed(work, [buy_sec("2026-02-12", "3000.00", name=BOND_B, qty="5000")], b1_accounts(work))

    def test_2_a_purchase_ordered_on_a_covered_day_but_valued_in_the_hole_blocks(self, work):
        """Ordered on 01-15 (a CSV row exists that day), valued 02-12: the money leaves the account on the value day, in the hole."""
        row = [buy_sec("2026-01-15", "3000.00", name=BOND_B, qty="5000", value="2026-02-12")]
        accounts = b1_accounts(work, pos_acc("2026-01-15", "-20.00", "c"))
        analysis = work.analysis(sec=[work.sec(row)], acc=accounts)
        assert analysis.cash_spans[0][0] == d("2026-01-02") and analysis.cash_spans[0][1] == d("2026-01-31"), "premise: the operation day is covered"
        b1_assert_not_computed(work, row, accounts)

    def test_3_a_row_without_a_controvalore_in_the_hole_does_not_block(self, work):
        securities = [sec_without_ctv("coupon", "2026-02-12")]
        analysis = work.analysis(sec=[work.sec(securities)], acc=b1_accounts(work))
        assert [row.ctv for row in analysis.securities] == [None], "premise: no Controvalore"
        _table, output = parse_members(work, securities, b1_accounts(work))
        (notice,) = computed_notices(output)
        assert (notice.context["amount"], notice.context["uncovered_from"], notice.context["uncovered_to"], notice.context["uncovered_days"]) == ("-2980.00", "2026-02-01", "2026-02-28", 28)

    @pytest.mark.parametrize("day", ["2025-12-15", "2026-01-01"], ids=["before-the-eve", "on-the-eve"])
    def test_4_a_row_with_money_up_to_the_eve_does_not_block(self, work, day):
        """A purchase dated up to E (2026-01-01) is no movement of the stretch: it is before it (on E, the IP-1 rule gives it its leg)."""
        securities = [buy_sec(day, "300.00", name=BOND_B, qty="500")]
        _table, output = parse_members(work, securities, b1_accounts(work))
        (notice,) = computed_notices(output)
        assert (notice.context["date"], notice.context["uncovered_days"]) == ("2026-01-01", 28)

    def test_5_a_paired_row_does_not_block(self, work):
        """A coupon of 01-20 with its account row the same day: both days are covered."""
        securities = [coupon_sec("2026-01-20", "93.75")]
        accounts = b1_accounts(work, coupon_acc("2026-01-20", "93.75"))
        analysis = work.analysis(sec=[work.sec(securities)], acc=accounts)
        assert outcome_of(analysis.securities[0])[0] == "pair", "premise: the row is paired"
        _table, output = parse_members(work, securities, accounts)
        (notice,) = computed_notices(output)
        assert (notice.context["amount"], notice.context["uncovered_days"]) == ("-3073.75", 28)

    def test_a_row_after_the_stated_day_does_not_block(self, work):
        """A purchase on 03-02 is after D: nothing to do with the stretch (the Excel covers that day anyway)."""
        _table, output = parse_members(work, [buy_sec("2026-03-02", "300.00", name=BOND_B, qty="500")], b1_accounts(work))
        assert len(computed_notices(output)) == 1


class TestTheNoticeMessageDoesNotClaimAContinuousStretch:
    MULTI = [
        [pos_acc("2026-01-02", "-10.00"), salary_acc("2026-01-10", "3000.00"), pos_acc("2026-01-20", "-10.00", "b")],
        [pos_acc("2026-02-01", "-10.00", "c"), pos_acc("2026-02-25", "-10.00", "d")],
    ]

    def test_two_uncovered_stretches_are_counted_in_the_message(self, work):
        """CSV A 01-02 .. 01-20, CSV B 02-01 .. 02-25, Excel from 03-01: uncovered 01-21 .. 01-31 (11 days) and 02-26 .. 02-28 (3 days)."""
        accounts = [work.acc(self.MULTI[0]), work.acc(self.MULTI[1]), early_excel(work, opening="0.00")]
        _table, output = parse_members(work, [transfer_sec("2025-12-20", BOND_B, "1000")], accounts)
        (notice,) = computed_notices(output)
        assert (notice.context["uncovered_from"], notice.context["uncovered_to"], notice.context["uncovered_days"]) == ("2026-01-21", "2026-02-28", 14)
        assert re.search(r"\b14\b", notice.message), "the message says how many days, not a range that suggests one stretch"

    def test_the_weekend_message_counts_two_days(self, work):
        _table, output = parse_members(work, UNCOVERED_SECURITIES, weekend_set(work))
        (notice,) = computed_notices(output)
        assert re.search(r"\b2\b", notice.message)


class TestTheVerificationThatReplacesTheOpeningSaysSo:
    def test_its_evidence_comment_differs_from_the_plain_verification_comment(self, tmp_path_factory):
        output = run_of("early", tmp_path_factory).output
        comments = {item.as_of.isoformat(): [table.comment for table in item.evidence] for item in output.verifications}
        assert set(comments) == {"2026-02-28", "2026-03-31"}
        assert all(comment and comment.strip() for found in comments.values() for comment in found), "premise: both carry a comment"
        assert comments["2026-02-28"] != comments["2026-03-31"]


# =============================================================================
# IP-10 — STABLE CODES FOR THE TABLES A PLUGIN BUILDS (``title_code``, ``header_codes``)
# =============================================================================
#
# The wizard translates the title and the columns of a table by code. A column copied from the broker's file has no code (an empty entry,
# or ``header_codes`` empty for a table made only of file columns) and is never translated. ``title`` and ``headers`` stay as written.

STATEMENT_COLUMNS = ["source", "date", "balance"]
#: The Italian title of every table the plugin builds, and the codes the wizard receives for it.
TITLE_CODES: Dict[str, Tuple[str, List[str]]] = {
    "Saldo della banca": ("bank_balance", STATEMENT_COLUMNS),
    "Titoli": ("securities", []),
    "Conto": ("account", []),
    "Riga del file": ("file_row", []),
    "Riga di acquisto": ("buy_row", []),
    "Riga di vendita": ("sell_row", []),
    "Cedola che ha fornito il nominale": ("nominal_coupon", []),
    "Righe di trasferimento": ("transfer_rows", []),
    "Righe con causale non prevista": ("unknown_causale_rows", []),
}

#: The comment code of the tables of ``ca_account_trade_bundled_amount``, by title; every other table has none.
BUNDLED_COMMENT_CODES: Dict[str, set] = {
    "Riga di vendita": {"bundled_sell_net"},
    "Riga di acquisto": {"bundled_buy_difference", "bundled_buy_par"},
    "Cedola che ha fornito il nominale": {"bundled_coupon"},
}

ACCOUNT_TRADE_HEAD = "COMPRAVENDITA TITOLI/FONDI/OPZIONI"
COUPON_CAUSALE = "CEDOLE, DIVIDENDI, PREMI ESTRATTI"


def account_only(work: Work, rows: Sequence[Acc]) -> Dict[str, List[Path]]:
    """A set that holds one account export (its rows as given): the arm that books an account row on its own."""
    return set_of([], [work.acc(rows)])


def named_coupon(day: str, isin: str, name: str, nominal: str, amount: str) -> Acc:
    return Acc(day, COUPON_CAUSALE, f"CEDOLA:{name} {isin} DOS:00000/00000000 NOMINALE: {nominal}", amount)


def evidences_of(output: BRIMParseOutput) -> List[Tuple[str, BRIMEvidence]]:
    """Every table of a parse: notices, field todos, checkpoints and verifications, each with where it was found."""
    found: List[Tuple[str, BRIMEvidence]] = []
    found += [(f"notice {notice.code}", item) for notice in output.warnings for item in notice.evidence]
    found += [(f"todo {todo.reason_code}", item) for todo in output.field_todos for item in todo.evidence]
    found += [(f"checkpoint {checkpoint.as_of}", item) for checkpoint in output.checkpoints for item in checkpoint.evidence]
    found += [(f"verification {verification.as_of}", item) for verification in output.verifications for item in verification.evidence]
    return found


@builder("acct_unknown_causale")
def _acct_unknown_causale(work: Work) -> Dict[str, List[Path]]:
    return account_only(work, [Acc("2026-05-21", "OPERAZIONE MAI VISTA", "DESCRIZIONE SAMPLE", "10.00")])


@builder("acct_ambiguous_name")
def _acct_ambiguous_name(work: Work) -> Dict[str, List[Path]]:
    """Two bonds whose names both start with the trade's (truncated) name BTP SAMPLE."""
    rows = [
        named_coupon("2026-06-01", "IT0000000001", "BTP SAMPLE 1/12/2026", "40.000,00", "218.75"),
        named_coupon("2026-06-01", "IT0000000009", "BTP SAMPLE 1/9/2030", "10.000,00", "100.00"),
        Acc("2026-05-21", ACCOUNT_TRADE_HEAD, "NOTA INF. ACQ. TIT:BTP SAMPLE DOSS:00000/00000000", "-15000.00"),
    ]
    return account_only(work, rows)


@builder("acct_ambiguous_nominal")
def _acct_ambiguous_nominal(work: Work) -> Dict[str, List[Path]]:
    """The same bond with two nominals (40.000 then 25.000): the quantity of the trade cannot be told."""
    rows = [
        named_coupon("2026-06-01", "IT0000000001", "BTP SAMPLE 1/12/2026", "40.000,00", "218.75"),
        named_coupon("2026-12-01", "IT0000000001", "BTP SAMPLE 1/12/2026", "25.000,00", "136.72"),
        Acc("2026-05-21", ACCOUNT_TRADE_HEAD, "NOTA INF. ACQ. TIT:BTP SAMPLE DOSS:00000/00000000", "-15000.00"),
    ]
    return account_only(work, rows)


DELTA_BONDS = {  # isin -> (name, nominal text as the coupon writes it)
    "IT0000000011": ("BTP ALFA 1/1/2030", "40.000,00"),
    "IT0000000012": ("BTP BETA 1/2/2031", "10.000,00"),
    "IT0000000013": ("BTP GAMMA 1/3/2032", "20.000,00"),
    "IT0000000014": ("BTP DELTA 1/4/2033", "30.000,00"),
    "IT0000000015": ("BTP EPSILON 1/5/2034", "15.000,00"),
}


@builder("acct_delta")
def _acct_delta(work: Work) -> Dict[str, List[Path]]:
    """Five invented bonds, each with one coupon (it gives the nominal) and one trade, to read the gap between the cash and the nominal.

    ALFA   nominal 40000.00, purchase 39000.00 (the nominal is LARGER than the cash)
    BETA   nominal 10000.00, purchase 10250.50 (the nominal is smaller)
    GAMMA  nominal 20000.00, purchase 20000.00 (at par)
    DELTA  nominal 30000.00, sale 29500.00 (the nominal is larger than the cash)
    EPSILON nominal 15000.00, sale 15180.00 (the nominal is smaller)"""
    rows = [named_coupon("2026-06-01", isin, name, nominal, "100.00") for isin, (name, nominal) in DELTA_BONDS.items()]
    trades = {"IT0000000011": "-39000.00", "IT0000000012": "-10250.50", "IT0000000013": "-20000.00"}
    sales = {"IT0000000014": "29500.00", "IT0000000015": "15180.00"}
    rows += [Acc("2026-06-10", ACCOUNT_TRADE_HEAD, f"NOTA INF. ACQ. TIT:{DELTA_BONDS[isin][0]} DOSS:00000/00000000", amount) for isin, amount in trades.items()]
    rows += [Acc("2026-06-11", ACCOUNT_TRADE_HEAD, f"NOTA INF. VEND. TIT:{DELTA_BONDS[isin][0]} DOSS:00000/00000000", amount) for isin, amount in sales.items()]
    return account_only(work, rows)


@builder("acct_no_name")
def _acct_no_name(work: Work) -> Dict[str, List[Path]]:
    """A purchase whose description names nothing after ``TIT:``."""
    return account_only(work, [Acc("2026-05-21", ACCOUNT_TRADE_HEAD, "NOTA INF. ACQ. TIT: :", "-15000.00")])


@builder("acct_no_quantity")
def _acct_no_quantity(work: Work) -> Dict[str, List[Path]]:
    """A purchase of a fund: it is named, and no coupon can give its quantity."""
    return account_only(work, [Acc("2026-05-21", ACCOUNT_TRADE_HEAD, "NOTA INF. ACQ. TIT:SAMPLE GLOB EQ FUND DOSS:00000/00000000", "-5000.00")])


@builder("acct_maturity_named")
def _acct_maturity_named(work: Work) -> Dict[str, List[Path]]:
    """A maturity in the shape ``RIMB.TIT. <name> (<code>)``, with no coupon the same day to give its nominal."""
    return account_only(work, [Acc("2026-06-10", MATURITY_CAUSALE, "RIMB.TIT. BTP SAMPLE 1/12/2026 (IT0000000001) DOS:00000", "40000.00")])


@builder("acct_maturity_plain")
def _acct_maturity_plain(work: Work) -> Dict[str, List[Path]]:
    """A maturity whose description has no name and no code: the whole description is the name."""
    return account_only(work, [Acc("2026-06-10", MATURITY_CAUSALE, "SCADENZA SAMPLE SENZA CODICE", "40000.00")])


@builder("acct_invalid_amount")
def _acct_invalid_amount(work: Work) -> Dict[str, List[Path]]:
    return set_of([work.sec([coupon_sec("2026-05-01", "10.00")])], [work.acc([pos_acc("2026-05-20", "abc"), pos_acc("2026-05-21", "-1.00", "b")])])


@builder("sec_unknown_causale")
def _sec_unknown_causale(work: Work) -> Dict[str, List[Path]]:
    return set_of([work.sec([Sec("2026-05-10", "NAME X", "CAUSALE SCONOSCIUTA", "1", "10.00", SAME)])], [])


@builder("name_mismatch")
def _name_mismatch(work: Work) -> Dict[str, List[Path]]:
    """A coupon paired by day, amount and type whose name differs between the two files."""
    return set_of([work.sec([coupon_sec("2026-05-10", "100.00")])], [work.acc([coupon_acc("2026-05-10", "100.00", name="BTP ALTRO NOME 1/1/2030")])])


for _sample in sorted(SAMPLE_DIR.glob("credit_agricole-*")):
    _role = detect_role(_sample)
    if _role is not None:
        builder(f"alone_{_sample.stem}")(lambda work, _role=_role, _sample=_sample: {_role: [_sample]})


class TestEveryTableOfAScenarioCarriesCodes:
    """The sweep: every table the suite's scenarios produce (the registered builders, the old and new sample sets, every shipped sample
    as a set of one export, and the scenarios of the notices and todos below) carries a title code and header codes of the right length,
    and the codes are the ones of its title."""

    def test_every_table_has_a_title_code_and_header_codes_of_the_right_length(self, tmp_path_factory):
        seen: Dict[str, int] = {}
        for name in sorted(BUILDERS):
            for where, evidence in evidences_of(run_of(name, tmp_path_factory).output):
                label = f"{name} / {where} / {evidence.title!r}"
                assert evidence.title_code, f"{label}: no title_code"
                assert evidence.header_codes == [] or len(evidence.header_codes) == len(evidence.headers), f"{label}: {len(evidence.header_codes)} codes for {len(evidence.headers)} headers"
                assert evidence.title in TITLE_CODES, f"{label}: a title the sweep does not know (add it to TITLE_CODES, with its code)"
                assert (evidence.title_code, evidence.header_codes) == TITLE_CODES[evidence.title], label
                allowed = BUNDLED_COMMENT_CODES.get(evidence.title)
                if allowed is None:
                    assert evidence.comment_code is None, f"{label}: only the tables of the bundled-amount todo carry a comment_code"
                else:
                    assert where == "todo ca_account_trade_bundled_amount" and evidence.comment_code in allowed, f"{label}: comment_code {evidence.comment_code!r}, expected one of {sorted(allowed)}"
                seen[evidence.title] = seen.get(evidence.title, 0) + 1
        assert set(seen) == set(TITLE_CODES), f"presence barrier: the scenarios never produced {sorted(set(TITLE_CODES) - set(seen))}"


class TestTheCodesOfEachKindOfTable:
    def test_the_statement_table_of_a_checkpoint_a_verification_and_the_computed_opening(self, tmp_path_factory):
        output = run_of("early", tmp_path_factory).output
        (notice,) = computed_notices(output)
        tables = [*[item for checkpoint in output.checkpoints for item in checkpoint.evidence], *[item for verification in output.verifications for item in verification.evidence], *notice.evidence]
        assert len(tables) >= 4, "premise: a checkpoint, two verifications and the notice carry one"
        assert all(item.title == "Saldo della banca" for item in tables)
        assert [(item.title_code, item.header_codes) for item in tables] == [("bank_balance", ["source", "date", "balance"])] * len(tables)

    def test_the_securities_table_of_the_no_account_notice(self, tmp_path_factory):
        (notice,) = notices_of(run_of("securities_alone", tmp_path_factory).output, NO_ACCOUNT_NEUTRAL)
        assert [(item.title, item.title_code, item.header_codes) for item in notice.evidence] == [("Titoli", "securities", [])]

    def test_the_securities_and_the_account_tables_of_the_notices_that_list_rows(self, tmp_path_factory):
        """``_row_evidence`` builds a securities table for the securities entries and an account table for the account ones."""
        (mismatch,) = notices_of(run_of("name_mismatch", tmp_path_factory).output, "name_mismatch")
        assert [(item.title, item.title_code, item.header_codes) for item in mismatch.evidence] == [("Titoli", "securities", []), ("Conto", "account", [])]
        (unknown,) = notices_of(run_of("sec_unknown_causale", tmp_path_factory).output, "ca_securities_unknown_causale")
        assert [(item.title_code, item.header_codes) for item in unknown.evidence] == [("securities", [])]
        (invalid,) = notices_of(run_of("acct_invalid_amount", tmp_path_factory).output, "ca_account_invalid_amount")
        assert [(item.title, item.title_code, item.header_codes) for item in invalid.evidence] == [("Conto", "account", [])]

    def test_the_default_row_table_is_the_file_row(self, tmp_path_factory):
        output = run_of("alone_credit_agricole-conti", tmp_path_factory).output
        unresolved = [todo for todo in output.field_todos if todo.reason_code == "ca_account_trade_unresolved"]
        assert unresolved, "premise"
        assert all([(item.title, item.title_code, item.header_codes) for item in todo.evidence] == [("Riga del file", "file_row", [])] for todo in unresolved)
        (unlinked,) = notices_of(run_of("acct_maturity_plain", tmp_path_factory).output, "ca_account_maturity_unlinked")
        assert [(item.title_code, item.header_codes) for item in unlinked.evidence] == [("file_row", [])]

    def test_the_buy_row_the_sell_row_and_the_coupon_that_gave_the_nominal(self, tmp_path_factory):
        bundled = [todo for todo in run_of("alone_credit_agricole-conti", tmp_path_factory).output.field_todos if todo.reason_code == "ca_account_trade_bundled_amount"]
        found = {(todo.evidence[0].title, todo.evidence[0].title_code) for todo in bundled}
        assert found == {("Riga di acquisto", "buy_row"), ("Riga di vendita", "sell_row")}
        for todo in bundled:
            assert todo.evidence[0].header_codes == []
            assert (todo.evidence[1].title, todo.evidence[1].title_code, todo.evidence[1].header_codes) == ("Cedola che ha fornito il nominale", "nominal_coupon", [])

    def test_the_succession_rows_and_the_unknown_causali(self, tmp_path_factory):
        (succession,) = notices_of(run_of("securities_alone", tmp_path_factory).output, "ca_succession_transfer_in")
        assert [(item.title, item.title_code, item.header_codes) for item in succession.evidence] == [("Righe di trasferimento", "transfer_rows", [])]
        (unknown,) = notices_of(run_of("acct_unknown_causale", tmp_path_factory).output, "ca_unknown_causale")
        assert [(item.title, item.title_code, item.header_codes) for item in unknown.evidence] == [("Righe con causale non prevista", "unknown_causale_rows", [])]


def todos_of(output: BRIMParseOutput, code: str) -> List[Any]:
    return [todo for todo in output.field_todos if todo.reason_code == code]


class TestTheCodeOfTheSecurityIsInTheContext:
    """The wizard writes the message from the code and the context, so the security's name travels in the context."""

    def test_the_presumed_sale_names_the_security(self, tmp_path_factory):
        (todo,) = todos_of(run_of("alone_credit_agricole-conti", tmp_path_factory).output, "ca_account_trade_sell_quantity_presumed")
        assert {"causale", "row", "isin", "nominale"} <= set(todo.context)
        assert todo.context["name"] == "BTP OTHER 1/9/2030"

    def test_the_bundled_amount_names_the_security_of_each_trade(self, tmp_path_factory):
        todos = todos_of(run_of("alone_credit_agricole-conti", tmp_path_factory).output, "ca_account_trade_bundled_amount")
        assert {"causale", "row", "isin", "cash", "nominale", "delta", "delta_abs", "currency", "nominale_row", "compare_nominal", "split_hint", "split_suggestions"} <= set(todos[0].context)
        assert {(todo.context["isin"], todo.context["name"]) for todo in todos} == {("IT0000000001", "BTP SAMPLE 1/12/2026"), ("IT0000000003", "BTP OTHER 1/9/2030")}

    def test_an_unresolved_trade_with_two_candidates_names_the_trade_and_the_candidates_without_isin(self, tmp_path_factory):
        (todo,) = todos_of(run_of("acct_ambiguous_name", tmp_path_factory).output, "ca_account_trade_unresolved")
        assert todo.context["reason"] == "ambiguous_name"
        assert todo.context["name"] == "BTP SAMPLE"
        assert sorted(todo.context["candidates"].split(", ")) == ["BTP SAMPLE 1/12/2026", "BTP SAMPLE 1/9/2030"]
        assert "IT0000" not in todo.context["candidates"]

    def test_an_unresolved_trade_with_two_nominals_names_the_trade_and_its_one_candidate(self, tmp_path_factory):
        (todo,) = todos_of(run_of("acct_ambiguous_nominal", tmp_path_factory).output, "ca_account_trade_unresolved")
        assert todo.context["reason"] == "ambiguous_nominal"
        assert (todo.context["name"], todo.context["candidates"]) == ("BTP SAMPLE", "BTP SAMPLE 1/12/2026")

    def test_an_unresolved_trade_with_no_quantity_has_a_name_and_no_candidates(self, tmp_path_factory):
        (todo,) = todos_of(run_of("acct_no_quantity", tmp_path_factory).output, "ca_account_trade_unresolved")
        assert todo.context["reason"] == "no_quantity"
        assert (todo.context["name"], todo.context["candidates"]) == ("SAMPLE GLOB EQ FUND", "")

    def test_an_unresolved_trade_with_no_name_has_empty_name_and_candidates(self, tmp_path_factory):
        (todo,) = todos_of(run_of("acct_no_name", tmp_path_factory).output, "ca_account_trade_unresolved")
        assert todo.context["reason"] == "no_name"
        assert (todo.context["name"], todo.context["candidates"]) == ("", "")

    def test_every_unresolved_trade_of_the_sample_has_both_keys_as_text(self, tmp_path_factory):
        todos = todos_of(run_of("alone_credit_agricole-conti", tmp_path_factory).output, "ca_account_trade_unresolved")
        assert todos, "premise"
        assert all(isinstance(todo.context.get("name"), str) and isinstance(todo.context.get("candidates"), str) for todo in todos)

    def test_a_derived_quantity_names_the_expired_bond(self, tmp_path_factory):
        (todo,) = todos_of(run_of("no_account_derived", tmp_path_factory).output, "derived_quantity")
        assert {"causale", "ctv", "price"} <= set(todo.context)
        assert todo.context["name"] == BOND_A

    def test_an_unlinked_maturity_names_its_security(self, tmp_path_factory):
        """``RIMB.TIT. <name> (<code>)``: the name is the part between the two (the message prints the whole description)."""
        (named,) = notices_of(run_of("acct_maturity_named", tmp_path_factory).output, "ca_account_maturity_unlinked")
        assert {"causale", "row"} <= set(named.context)
        assert named.context["name"] == "BTP SAMPLE 1/12/2026"

    def test_an_unlinked_maturity_without_a_name_in_its_description_gives_the_description(self, tmp_path_factory):
        (plain,) = notices_of(run_of("acct_maturity_plain", tmp_path_factory).output, "ca_account_maturity_unlinked")
        assert plain.context["name"] == "SCADENZA SAMPLE SENZA CODICE"


class TestTheBundledAmountCarriesTheUnsignedGap:
    """``delta`` is the cash less the nominal, signed; ``delta_abs`` is the same figure without its sign, written the same way (a plain
    text of the decimal), so the wizard can print the size of the gap without branching on its direction."""

    @staticmethod
    def _by_isin(tmp_path_factory) -> Dict[str, Any]:
        todos = todos_of(run_of("acct_delta", tmp_path_factory).output, "ca_account_trade_bundled_amount")
        found = {todo.context["isin"]: todo for todo in todos}
        assert set(found) == set(DELTA_BONDS) and len(found) == len(todos), "premise: one bundled-amount todo per trade"
        return found

    @pytest.mark.parametrize(
        ("isin", "compare_nominal", "delta", "delta_abs"),
        [
            ("IT0000000011", True, "-1000.00", "1000.00"),  # purchase: nominal 40000.00 larger than the cash 39000.00
            ("IT0000000012", True, "250.50", "250.50"),  # purchase: nominal 10000.00 smaller than the cash 10250.50
            ("IT0000000013", True, "0.00", "0.00"),  # purchase at par
            ("IT0000000014", False, "-500.00", "500.00"),  # sale: nominal 30000.00 larger than the cash 29500.00
            ("IT0000000015", False, "180.00", "180.00"),  # sale: nominal 15000.00 smaller than the cash 15180.00
        ],
        ids=["buy_nominal_larger", "buy_nominal_smaller", "buy_par", "sell_nominal_larger", "sell_nominal_smaller"],
    )
    def test_the_gap_and_its_size(self, tmp_path_factory, isin, compare_nominal, delta, delta_abs):
        context = self._by_isin(tmp_path_factory)[isin].context
        assert context["compare_nominal"] is compare_nominal
        assert (context["delta"], context["delta_abs"]) == (delta, delta_abs)

    def test_the_size_never_carries_a_sign_and_agrees_with_the_gap_in_the_sample_set(self, tmp_path_factory):
        for todo in todos_of(run_of("alone_credit_agricole-conti", tmp_path_factory).output, "ca_account_trade_bundled_amount"):
            assert not todo.context["delta_abs"].startswith("-")
            assert Decimal(todo.context["delta_abs"]) == abs(Decimal(todo.context["delta"])), f"row {todo.context['row']}"


CA_MATURITY_REASON = "Rilevata almeno una transazione di scadenza/rimborso (es. «TITOLI SCADUTI» o «FONDI: RIMBORSO»)."


class TestTheMaturityNoticeCarriesAStableCode:
    """Every asset notice of the maturity kind says ``reason_code == "maturity_detected"``; the ``reason`` text, the plugin-language
    fallback, is exactly what it was."""

    @pytest.mark.parametrize(
        ("name", "titles"),
        [
            ("full", {BOND_A, FUND_R_SEC}),  # a maturity and a fund redemption, both with their account row
            ("acct_maturity_named", {"BTP SAMPLE 1/12/2026"}),  # an account row alone
            ("alone_credit_agricole-conti", {"BTP SAMPLE"}),  # the account sample alone
            ("no_account_kinds", {BOND_A, FUND_R_SEC, "BTP LONE 1/1/2031"}),  # rows with no account export
            ("sample_set_0", {BOND_A, FUND_R_SEC}),  # the first declared sample set
        ],
    )
    def test_every_maturity_notice_has_the_code_and_the_unchanged_text(self, tmp_path_factory, name, titles):
        output = run_of(name, tmp_path_factory).output
        noticed = {info.extracted_name: info.notices for info in output.extracted_assets.values() if info.notices}
        assert set(noticed) == titles, "premise: the assets that carry a notice"
        for title, notices in noticed.items():
            assert [notice.kind for notice in notices] == ["maturity_suspected"], title
            assert [(notice.reason_code, notice.reason) for notice in notices] == [("maturity_detected", CA_MATURITY_REASON)], title

    def test_a_parse_without_a_maturity_has_no_notice_at_all(self, tmp_path_factory):
        output = run_of("coupons", tmp_path_factory).output
        assert output.extracted_assets, "premise: the parse names securities"
        assert [info.notices for info in output.extracted_assets.values()] == [[]] * len(output.extracted_assets)

    def test_the_code_survives_the_json_of_the_parse(self, tmp_path_factory):
        output = run_of("full", tmp_path_factory).output
        again = BRIMParseOutput.model_validate_json(output.model_dump_json())
        assert {(notice.kind, notice.reason_code) for info in again.extracted_assets.values() for notice in info.notices} == {("maturity_suspected", "maturity_detected")}


class TestTheCommentOfTheBundledAmountTablesHasACode:
    """``comment_code``: the three comments of the row table of ``ca_account_trade_bundled_amount`` (a net sale, a purchase that differs
    from the nominal of its coupon, a purchase exactly at it) and the one of the coupon table, each with its own code. The variant is
    read from the todo's own context (``compare_nominal`` False for a sale, ``delta`` for a purchase), and the conti sample holds all three."""

    @staticmethod
    def _variant(todo: Any) -> str:
        if not todo.context["compare_nominal"]:
            return "sale"
        return "buy_par" if Decimal(todo.context["delta"]) == 0 else "buy_difference"

    def _todos(self, tmp_path_factory) -> List[Any]:
        todos = todos_of(run_of("alone_credit_agricole-conti", tmp_path_factory).output, "ca_account_trade_bundled_amount")
        assert {self._variant(todo) for todo in todos} == {"sale", "buy_par", "buy_difference"}, "premise: the sample holds the three variants"
        return todos

    def test_the_row_table_has_one_code_per_variant(self, tmp_path_factory):
        expected_codes = {"sale": ("sell_row", "bundled_sell_net"), "buy_difference": ("buy_row", "bundled_buy_difference"), "buy_par": ("buy_row", "bundled_buy_par")}
        for todo in self._todos(tmp_path_factory):
            row = todo.evidence[0]
            assert (row.title_code, row.comment_code) == expected_codes[self._variant(todo)], f"row {todo.context['row']}"

    def test_the_coupon_table_has_its_code_in_every_variant(self, tmp_path_factory):
        for todo in self._todos(tmp_path_factory):
            coupon = todo.evidence[1]
            assert (coupon.title_code, coupon.comment_code) == ("nominal_coupon", "bundled_coupon"), f"row {todo.context['row']}"

    def test_a_table_of_another_todo_has_no_comment_code(self, tmp_path_factory):
        output = run_of("alone_credit_agricole-conti", tmp_path_factory).output
        others = [item for todo in output.field_todos if todo.reason_code != "ca_account_trade_bundled_amount" for item in todo.evidence]
        assert others, "premise"
        assert all(item.comment_code is None for item in others)


# =============================================================================
# IP-4 (15/12/2026) — THE WIZARD PAIRS A NEUTRAL LEG WITH ITS ROW; A SECOND IMPORT DOES NOT DUPLICATE THE ROWS WITH NO ACCOUNT EXPORT
# =============================================================================
#
# ``BRIMParseOutput.neutral_leg_of`` maps the index (in ``transactions``) of each neutral leg to the index of the row it was written for:
# a purchase's DEPOSIT (just before its BUY), a redemption's or maturity's WITHDRAWAL (after its SELL; a maturity's premium may stand
# between the two). It is built by identity, never by looking an equal transaction up: two purchases of one day, for one amount, have
# DEPOSITs and BUYs equal field by field. A row the parse refused leaves no leg and no entry; a coupon has no leg. A set in which every
# row has its account row has no leg at all: ``{}``.
#
# The oracle is the shape of the rule and the hand figures of the samples, never the output of the code.

NEUTRAL_LEG_TYPES = {"DEPOSIT", "WITHDRAWAL"}
NEUTRAL_ROW_TYPES = {"BUY", "SELL"}
# The builders that hold rows with no account export, and so legs (the others are swept for the empty case, below).
BUILDERS_WITH_LEGS = ("securities_alone", "history", "no_account_kinds", "no_account_derived", "no_account_refused_buy", "neutral_identical_buys", "neutral_refused_redeem")


@builder("neutral_identical_buys")
def _neutral_identical_buys(work: Work) -> Dict[str, List[Path]]:
    """Two purchases of one day, one title, one quantity, one amount: their DEPOSITs and their BUYs are equal field by field. No account export."""
    rows = [buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000"), buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000")]
    return set_of([work.sec(rows)], [])


@builder("neutral_refused_redeem")
def _neutral_refused_redeem(work: Work) -> Dict[str, List[Path]]:
    """Two redemptions of one day for 150.00: the first complete, the second with an empty ``Quantità`` (a SELL needs a quantity: refused)."""
    rows = [redeem_sec("2026-01-06", "150.00", name=FUND_R_SEC), Sec("2026-01-06", FUND_R_SEC, "FONDI: RIMBORSO", "", "150.00")]
    return set_of([work.sec(rows)], [])


def leg_row_pairs(output: BRIMParseOutput) -> List[Tuple[Any, Any]]:
    """``(leg, row)`` of every entry of ``neutral_leg_of``, read from the output's own list."""
    return [(output.transactions[leg], output.transactions[row]) for leg, row in output.neutral_leg_of.items()]


def leg_positions(output: BRIMParseOutput) -> List[int]:
    """The index of every neutral leg of the output (a description that starts ``Cassa neutra``), by identity."""
    return [position_of(output, leg) for leg in legs_of(output)]


class TestNeutralLegOfOfTheHistorySet:
    """The securities export of the history sample set alone: three rows with money and a neutral leg (two purchases, one redemption)."""

    def test_there_is_one_entry_per_leg_and_the_legs_are_the_keys(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        assert sorted(output.neutral_leg_of) == sorted(leg_positions(output))
        assert len(output.neutral_leg_of) == 3

    def test_each_leg_is_paired_with_its_row_by_hand(self, tmp_path_factory):
        """The two purchases: a DEPOSIT of the amount, the BUY of the same day for the amount the other way. The redemption: a SELL and its WITHDRAWAL."""
        output = run_of("securities_alone", tmp_path_factory).output
        found = {(leg.type.value, leg.date.isoformat(), leg.cash.amount, row.type.value, row.date.isoformat(), row.cash.amount) for leg, row in leg_row_pairs(output)}
        assert found == {
            ("DEPOSIT", "2025-03-10", Decimal("5000.00"), "BUY", "2025-03-10", Decimal("-5000.00")),
            ("DEPOSIT", "2025-06-20", Decimal("4000.00"), "BUY", "2025-06-20", Decimal("-4000.00")),
            ("WITHDRAWAL", "2026-02-02", Decimal("-4400.00"), "SELL", "2026-02-02", Decimal("4400.00")),
        }

    def test_a_deposit_stands_just_before_its_buy_a_withdrawal_after_its_sell(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        for leg_index, row_index in output.neutral_leg_of.items():
            leg = output.transactions[leg_index]
            if leg.type.value == "DEPOSIT":
                assert row_index == leg_index + 1, f"leg {leg_index} must be adjacent to the BUY it funds"
            else:
                assert row_index < leg_index, f"leg {leg_index} must come after the SELL it takes the cash of"

    def test_the_coupons_the_transfer_and_the_rows_themselves_are_in_no_entry(self, tmp_path_factory):
        output = run_of("securities_alone", tmp_path_factory).output
        in_an_entry = set(output.neutral_leg_of) | set(output.neutral_leg_of.values())
        free = [tx for position, tx in enumerate(output.transactions) if position not in in_an_entry]
        assert {tx.type.value for tx in free} == {"ADJUSTMENT", "INTEREST"}
        assert len(free) == 4, "the transfer in and the three coupons"

    def test_the_full_history_set_pairs_the_same_three_legs(self, tmp_path_factory):
        """With the account export of April the rows after it are pairs (no leg): the three legs and their rows are the same."""
        output = run_of("history", tmp_path_factory).output
        assert len(output.neutral_leg_of) == 3
        assert sorted(output.neutral_leg_of) == sorted(leg_positions(output))
        assert sorted((leg.date.isoformat(), row.type.value) for leg, row in leg_row_pairs(output)) == [("2025-03-10", "BUY"), ("2025-06-20", "BUY"), ("2026-02-02", "SELL")]


class TestNeutralLegOfInGeneral:
    @pytest.mark.parametrize("name", BUILDERS_WITH_LEGS)
    def test_every_entry_is_a_tagged_leg_of_a_row_the_other_way(self, tmp_path_factory, name):
        output = run_of(name, tmp_path_factory).output
        assert output.neutral_leg_of, f"premise: {name} holds rows with no account export"
        for leg_index, row_index in output.neutral_leg_of.items():
            leg, row = output.transactions[leg_index], output.transactions[row_index]
            assert NO_ACCOUNT_TAG in (leg.tags or []) and NO_ACCOUNT_TAG in (row.tags or []), (leg_index, row_index)
            assert leg.type.value in NEUTRAL_LEG_TYPES and (leg.description or "").startswith("Cassa neutra"), leg_index
            assert row.type.value in NEUTRAL_ROW_TYPES and not (row.description or "").startswith("Cassa neutra"), row_index
            assert leg.date == row.date and leg.cash.code == row.cash.code
            assert leg.cash.amount == -row.cash.amount, "the leg is the cash of its row the other way (a maturity's premium is another transaction)"
            assert (leg.type.value, row.type.value) in {("DEPOSIT", "BUY"), ("WITHDRAWAL", "SELL")}

    @pytest.mark.parametrize("name", BUILDERS_WITH_LEGS)
    def test_every_leg_has_one_entry_and_no_two_legs_share_a_row(self, tmp_path_factory, name):
        output = run_of(name, tmp_path_factory).output
        assert sorted(output.neutral_leg_of) == sorted(leg_positions(output))
        assert len(set(output.neutral_leg_of.values())) == len(output.neutral_leg_of)

    def test_a_maturity_premium_may_stand_between_the_sell_and_its_withdrawal_and_nothing_else(self, tmp_path_factory):
        """``no_account_kinds``: the maturity of 01-08 books the SELL, the premium INTEREST, then the WITHDRAWAL."""
        output = run_of("no_account_kinds", tmp_path_factory).output
        withdrawals = [(leg_index, row_index) for leg_index, row_index in output.neutral_leg_of.items() if output.transactions[leg_index].type.value == "WITHDRAWAL"]
        assert len(withdrawals) == 3, "premise: the redemption and the two maturities"
        for leg_index, row_index in withdrawals:
            between = output.transactions[row_index + 1 : leg_index]
            assert all(tx.type.value == "INTEREST" and "maturity_premium" in (tx.tags or []) for tx in between), (row_index, leg_index)
        on_the_maturity = [(leg_index, row_index) for leg_index, row_index in withdrawals if output.transactions[row_index].date == d("2026-01-08")]
        [(leg_index, row_index)] = on_the_maturity
        assert leg_index - row_index == 2, "the premium is between"

    def test_the_coupon_and_the_transfer_of_the_kinds_set_are_in_no_entry(self, tmp_path_factory):
        output = run_of("no_account_kinds", tmp_path_factory).output
        in_an_entry = set(output.neutral_leg_of) | set(output.neutral_leg_of.values())
        for kind, day in (("INTEREST", "2026-01-07"), ("ADJUSTMENT", "2026-01-02")):
            assert position_of(output, one_tx(output, type=kind, date=day)) not in in_an_entry

    @pytest.mark.parametrize("position", [0, 1])
    def test_the_old_sample_sets_with_an_account_row_for_every_row_have_no_leg(self, tmp_path_factory, position):
        output = run_of(f"sample_set_{position}", tmp_path_factory).output
        assert [tx for tx in output.transactions if NO_ACCOUNT_TAG in (tx.tags or [])] == [], "premise: no row of this set is without its account row"
        assert output.neutral_leg_of == {}

    def test_the_early_set_has_no_leg(self, tmp_path_factory):
        output = run_of("early", tmp_path_factory).output
        assert [tx for tx in output.transactions if NO_ACCOUNT_TAG in (tx.tags or [])] == [], "premise"
        assert output.neutral_leg_of == {}

    def test_an_account_export_alone_has_no_leg(self, tmp_path_factory):
        output = run_of("alone_credit_agricole-conti", tmp_path_factory).output
        assert output.transactions, "premise"
        assert output.neutral_leg_of == {}


class TestIdenticalPurchasesArePairedByIdentity:
    def test_two_equal_purchases_have_two_entries_each_with_its_own_buy(self, tmp_path_factory):
        output = run_of("neutral_identical_buys", tmp_path_factory).output
        buys = [position for position, tx in enumerate(output.transactions) if tx.type.value == "BUY"]
        deposits = [position for position, tx in enumerate(output.transactions) if tx.type.value == "DEPOSIT"]
        assert (len(buys), len(deposits)) == (2, 2), "premise: two purchases, two legs"
        assert output.transactions[buys[0]] == output.transactions[buys[1]] and output.transactions[deposits[0]] == output.transactions[deposits[1]], "premise: they are equal field by field"
        assert output.neutral_leg_of == {deposits[0]: deposits[0] + 1, deposits[1]: deposits[1] + 1}
        assert sorted(output.neutral_leg_of.values()) == buys, "each BUY is the row of exactly one leg"


class TestARefusedRowLeavesNoEntry:
    def test_a_refused_purchase_has_no_leg_and_no_entry(self, tmp_path_factory):
        """``no_account_refused_buy``: two purchases of one day, the second refused. One DEPOSIT, one BUY, one entry, the adjacent pair."""
        output = run_of("no_account_refused_buy", tmp_path_factory).output
        assert [issue.code for issue in output.validation_issues] == ["qtyPositive"], "premise: one row is refused"
        deposit, buy = (position_of(output, one_tx(output, type=kind, date="2026-01-05")) for kind in ("DEPOSIT", "BUY"))
        assert output.neutral_leg_of == {deposit: buy}
        assert buy == deposit + 1

    def test_a_refused_redemption_has_no_leg_and_no_entry(self, tmp_path_factory):
        output = run_of("neutral_refused_redeem", tmp_path_factory).output
        assert len(output.validation_issues) == 1, "premise: one row is refused"
        sell, leg = (position_of(output, one_tx(output, type=kind, date="2026-01-06")) for kind in ("SELL", "WITHDRAWAL"))
        assert output.neutral_leg_of == {leg: sell}
        assert leg > sell


# --- item 7: the duplicate detection on a second import of the same rows ------------------------------------------------------

LATE_AMOUNT = Decimal("300.00")


@builder("dup_first")
def _dup_first(work: Work) -> Dict[str, List[Path]]:
    """The first import: a purchase of a bond, a purchase of a fund and a redemption, with no account export."""
    return set_of([work.sec(_dup_rows())], [])


@builder("dup_second")
def _dup_second(work: Work) -> Dict[str, List[Path]]:
    """The second import: the same rows, and one the bank lists late, on a day inside the history (01-05, where the first purchase is)."""
    return set_of([work.sec([*_dup_rows(), buy_sec("2026-01-05", "300.00", name=BOND_B, qty="6000")])], [])


def _dup_rows() -> List[Sec]:
    return [buy_sec("2026-01-05", "250.00", name=BOND_B, qty="5000"), fund_buy_sec("2026-01-07", "4000.00"), redeem_sec("2026-01-20", "150.00", name=FUND_R_SEC)]


async def duplicates_after(first: BRIMParseOutput, second: BRIMParseOutput, *, resolved: bool) -> Any:
    """Save ``first`` the way the batch commit does (``TransactionService.execute_batch``: the amount, the currency, the tags and the
    description of each item), then run the duplicate detection on ``second``. ``resolved``: the wizard's mapping has found the real asset
    of each name (the assets the first import created); otherwise the assets stay fake."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            session.add(Broker(id=BROKER_ID, name="Saved broker"))
            real_by_name: Dict[Optional[str], int] = {}
            for _fake, info in sorted(first.extracted_assets.items()):
                asset = Asset(display_name=str(info.extracted_name), currency="EUR", asset_type=AssetType.OTHER)
                session.add(asset)
                await session.flush()
                assert asset.id is not None
                real_by_name[info.extracted_name] = asset.id
            for tx in first.transactions:
                name = first.extracted_assets[tx.asset_id].extracted_name if tx.asset_id is not None else None
                session.add(
                    Transaction(
                        broker_id=tx.broker_id,
                        asset_id=real_by_name.get(name),
                        type=tx.type,
                        date=tx.date,
                        quantity=tx.quantity,
                        amount=tx.get_amount(),
                        currency=tx.get_currency(),
                        tags=tx.get_tags_csv(),
                        description=tx.description,
                    )
                )
            await session.commit()
            mappings = None
            if resolved:
                mappings = [BRIMAssetMapping(fake_asset_id=fake, extracted_name=info.extracted_name, selected_asset_id=real_by_name.get(info.extracted_name)) for fake, info in second.extracted_assets.items()]
            return await detect_tx_duplicates(transactions=second.transactions, broker_id=BROKER_ID, session=session, asset_mappings=mappings)
    finally:
        await engine.dispose()


class TestASecondImportOfTheSameRowsIsRecognised:
    """Guard (may be green already): what the duplicate detection does today with the rows a plugin wrote with no account export.

    Each transaction of the second parse that the first import saved comes back as a LIKELY duplicate, the BUY and its neutral leg both;
    the row the bank lists late, on a day inside the history, is new (its DEPOSIT and its BUY, 300.00, are not what was saved)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("resolved", [False, True], ids=["assets-not-resolved", "assets-resolved"])
    async def test_the_rows_already_saved_are_likely_duplicates_and_the_late_row_is_not(self, tmp_path_factory, resolved):
        first, second = run_of("dup_first", tmp_path_factory).output, run_of("dup_second", tmp_path_factory).output
        assert len(second.transactions) == len(first.transactions) + 2, "premise: the late purchase adds its DEPOSIT and its BUY"

        report = await duplicates_after(first, second, resolved=resolved)

        late = {position for position, tx in enumerate(second.transactions) if tx.cash is not None and abs(tx.cash.amount) == LATE_AMOUNT}
        assert len(late) == 2, "premise: the late purchase's DEPOSIT and BUY"
        likely = {candidate.tx_row_index for candidate in report.tx_likely_duplicates}
        assert likely == set(range(len(second.transactions))) - late, "every saved row, legs included, is a likely duplicate"
        assert set(report.tx_unique_indices) == late, "the late row, DEPOSIT and BUY, is new"
        assert report.tx_possible_duplicates == []

    @pytest.mark.asyncio
    async def test_both_halves_of_a_pair_are_found_whatever_the_order_of_the_second_parse(self, tmp_path_factory):
        """Every entry of ``neutral_leg_of`` of the second parse names two rows that are both likely duplicates, or both new."""
        first, second = run_of("dup_first", tmp_path_factory).output, run_of("dup_second", tmp_path_factory).output

        report = await duplicates_after(first, second, resolved=False)

        likely, unique = {candidate.tx_row_index for candidate in report.tx_likely_duplicates}, set(report.tx_unique_indices)
        assert second.neutral_leg_of, "premise: the second parse has legs"
        for leg_index, row_index in second.neutral_leg_of.items():
            assert ({leg_index, row_index} <= likely) or ({leg_index, row_index} <= unique), (leg_index, row_index)


# =============================================================================
# A CURRENCY CODE THAT IS NO CURRENCY
# =============================================================================


class TestACodeThatIsNoCurrency:
    """The row is left out and listed (``rows_unreadable``), the rest of the set is imported. RED before: ``Currency`` refused the whole set."""

    @staticmethod
    def _parse(work: Work, sec: Sequence[Path] = (), acc: Sequence[Path] = (), edit: Optional[Callable[[Dict[str, str]], None]] = None) -> Tuple[List[Dict[str, str]], BRIMParseOutput]:
        table = ca_plugin().combine({role: list(paths) for role, paths in ((ROLE_SECURITIES, sec), (ROLE_ACCOUNT, acc)) if paths})
        if edit is not None:
            records = records_of(table)
            for record in records:
                edit(record)
            table = table.model_copy(update={"rows": [[record[header] for header in table.headers] for record in records]})
        path = work.folder / "combined.csv"
        write_combined_csv(path, table)
        return records_of(table), ca_plugin().parse(path, broker_id=BROKER_ID)

    @staticmethod
    def _listed(output: BRIMParseOutput) -> List[Tuple[str, str]]:
        """The first cell that names each row listed (the description or the security) with its reason."""
        found = []
        for notice in notices_of(output, "rows_unreadable"):
            assert notice.context == {"count": len(notice.evidence[0].rows), "report_issue": True}
            named = notice.evidence[0].headers.index("Descrizione" if "Descrizione" in notice.evidence[0].headers else "Nome")
            found.extend((row[named], row[-1]) for row in notice.evidence[0].rows)
        return found

    @staticmethod
    def _money(output: BRIMParseOutput) -> List[Tuple[str, Decimal]]:
        return sorted((tx.type.value, tx.cash.amount) for tx in output.transactions if tx.cash is not None)

    @pytest.mark.parametrize("code", ["ZZZ", "NaN", "12", "XXX", "EURO", "978"])  # the last three: RED before the strict rule
    def test_an_account_row_is_listed_and_the_others_imported(self, work, code):
        rows = [pos_acc("2026-05-20", "-1.00", "a"), replace(pos_acc("2026-05-21", "-2.00", "b"), currency=code), pos_acc("2026-05-22", "-4.00", "c")]
        records, output = self._parse(work, acc=[work.acc(rows)])

        assert [(record["lf_row_kind"], record["lf_reason"]) for record in records] == [("standalone", ""), ("excluded", "invalid"), ("standalone", "")]
        assert self._money(output) == [("WITHDRAWAL", Decimal("-4.00")), ("WITHDRAWAL", Decimal("-1.00"))]
        assert self._listed(output) == [(rows[1].desc, f"valuta non valida: '{code.upper()}'")]
        assert notices_of(output, "ca_account_invalid_amount") == []

    @pytest.mark.parametrize("code", ["ZZZ", "NaN", "XXX"])  # XXX: RED before the strict rule; a cell that is not three letters is not read as the row's currency
    @pytest.mark.parametrize(
        "bad",
        [coupon_sec("2026-05-11", "20.00", name=BOND_B), buy_sec("2026-05-11", "20.00"), Sec("2026-05-11", BOND_B, "GIRO ALTRO DOSSIER", "5000", "0")],
        ids=["coupon", "purchase", "transfer with a price"],
    )
    def test_a_securities_row_is_listed_and_the_others_imported(self, work, bad, code):
        good = coupon_sec("2026-05-10", "10.00")
        records, output = self._parse(work, sec=[work.sec([good, replace(bad, currency=code)])])

        assert [(record["lf_row_kind"], record["lf_reason"]) for record in records] == [("standalone", "no_account"), ("excluded", "invalid")]
        assert self._money(output) == [("INTEREST", Decimal("10.00"))]
        assert self._listed(output) == [(BOND_B, f"valuta non valida: '{code.upper()}'")]
        assert [asset.extracted_name for asset in output.extracted_assets.values()] == [BOND_A], "the security of a row left out is not offered"

    @pytest.mark.parametrize("code", ["EURO", "000"])
    @pytest.mark.parametrize("kind", ["csv", "xlsx"])
    def test_a_securities_row_whose_cells_are_no_code_stays_in_euros(self, work, kind, code):
        """A pin, green before and after: the heading of the amounts says the euro («Controvalore in Euro», «Ctv in Eur»), so nothing is guessed."""
        rows = [coupon_sec("2026-05-10", "10.00", currency=code), replace(buy_sec("2026-05-11", "20.00"), currency=code)]
        records, output = self._parse(work, sec=[work.sec(rows, kind)])

        assert [record["lf_row_kind"] for record in records] == ["standalone", "standalone"]
        assert {("INTEREST", "EUR", Decimal("10.00")), ("BUY", "EUR", Decimal("-20.00"))} <= {(tx.type.value, tx.cash.code, tx.cash.amount) for tx in output.transactions if tx.cash is not None}
        assert {tx.cash.code for tx in output.transactions if tx.cash is not None} == {"EUR"}
        assert self._listed(output) == []

    def test_a_transfer_with_no_price_has_no_figure_in_that_currency(self, work):
        path = work.text("transfer.csv", [SECURITIES_CSV_HEADER, f"10/05/2026;{BOND_B};ZZZ;GIRO ALTRO DOSSIER;;ZZZ;1;5000;0,00;10/05/2026"])
        _records, output = self._parse(work, sec=[path])

        assert [(tx.type.value, tx.quantity) for tx in output.transactions] == [("ADJUSTMENT", Decimal("5000"))]
        assert self._listed(output) == []

    def test_a_row_of_an_unknown_causale_keeps_that_reason(self, work):
        _records, output = self._parse(work, sec=[work.sec([coupon_sec("2026-05-10", "10.00"), Sec("2026-05-11", "NAME X", "CAUSALE SCONOSCIUTA", "1", "10.00", SAME, "ZZZ")])])

        assert len(notices_of(output, "ca_securities_unknown_causale")) == 1
        assert self._listed(output) == []

    def test_the_two_halves_of_one_operation_are_both_listed(self, work):
        sec = work.sec([coupon_sec("2026-05-10", "100.00", currency="ZZZ"), coupon_sec("2026-05-12", "50.00")])
        acc = work.acc([coupon_acc("2026-05-10", "100.00", currency="ZZZ"), coupon_acc("2026-05-12", "50.00", ritenuta="")])
        records, output = self._parse(work, [sec], [acc])

        assert sorted(record["lf_row_kind"] for record in records) == ["excluded", "excluded", "pair"]
        assert self._money(output) == [("INTEREST", Decimal("50.00"))]
        assert len(notices_of(output, "rows_unreadable")) == 2, "one for each export: their columns differ"
        assert {reason for _name, reason in self._listed(output)} == {"valuta non valida: 'ZZZ'"}

    def test_the_account_half_of_a_securities_row_left_out_is_still_the_banks_money(self, work):
        sec = work.sec([coupon_sec("2026-05-10", "100.00", currency="ZZZ")])
        acc = work.acc([coupon_acc("2026-05-10", "100.00", ritenuta="")])
        _records, output = self._parse(work, [sec], [acc])

        assert self._money(output) == [("INTEREST", Decimal("100.00"))]
        assert self._listed(output) == [(BOND_A, "valuta non valida: 'ZZZ'")]

    def test_a_row_replaced_by_another_file_is_not_listed(self, work):
        full = [pos_acc("2025-10-01", "-1.00", "a"), pos_acc("2025-10-01", "-2.00", "b")]
        cut = [replace(pos_acc("2025-10-01", "-3.00", "c"), currency="ZZZ"), pos_acc("2025-10-09", "-9.00", "z")]
        records, output = self._parse(work, acc=[work.acc(full), work.acc(cut)])

        assert ("excluded", "superseded") in {(record["lf_row_kind"], record["lf_reason"]) for record in records}
        assert self._listed(output) == []

    @pytest.mark.parametrize("day", ["2026-01-05", "2026-03-10", "2026-04-20"], ids=["in the first file", "alone between the files", "in the second file"])
    def test_the_balances_treat_it_as_a_row_whose_amount_cannot_be_read(self, work, day):
        """Neither row is imported, so no balance may count its money: the stretch that holds it does not add up and is never corrected."""

        def facts(bad: Acc) -> Tuple[Any, ...]:
            first = [pos_acc("2026-01-10", "-10.00", "a"), *([bad] if day < "2026-03-01" else [])]
            second = [pos_acc("2026-04-10", "-10.00", "b"), *([bad] if day > "2026-04-01" else [])]
            files = [
                work.acc(first, "xlsx", opening="1000.00", closing="985.00", date_from="2026-01-01", date_to="2026-01-31"),
                work.acc(second, "xlsx", opening="900.00", closing="885.00", date_from="2026-04-01", date_to="2026-04-30"),
            ]
            if "2026-03-01" < day < "2026-04-01":
                files.append(work.acc([bad]))
            analysis = work.analysis(acc=files)
            _records, output = self._parse(work, acc=files)
            return (
                [(interval.kind, interval.residual) for interval in analysis.intervals],
                analysis.cash_spans,
                [(checkpoint.as_of, checkpoint.kind, checkpoint.cash) for checkpoint in output.checkpoints],
                [(verification.as_of, verification.cash) for verification in output.verifications],
                self._money(output),
            )

        unknown = facts(replace(pos_acc(day, "-5.00", "x"), currency="ZZZ"))
        assert unknown == facts(pos_acc(day, "n/d", "x"))
        assert "broken" in {kind for kind, _residual in unknown[0]}, "premise: the row is inside a stretch between two balances"

    @pytest.mark.parametrize("code", ["ZZZ", "NaN"])
    def test_the_currency_of_the_banks_balance_still_refuses_the_set_and_says_which(self, work, code):
        """The header's currency is the account's, not a row's: there is no row to leave out."""
        path = work.acc([pos_acc("2026-01-10", "-10.00")], "xlsx", opening="1000.00", closing="990.00", date_from="2026-01-01", date_to="2026-01-31")
        book = openpyxl.load_workbook(path)
        for row in book.active.iter_rows(max_row=3):
            for cell in row:
                if isinstance(cell.value, str):
                    cell.value = cell.value.replace(" EUR", f" {code}")
        book.save(path)

        with pytest.raises(BRIMParseError) as refused:
            self._parse(work, acc=[path])
        assert refused.value.details["code"] == "credit_agricole_balance_currency_unknown"
        assert refused.value.details["context"] == {"line": 2, "currency": code.upper()}, "the first line of the combined file is the opening balance"

    def test_a_combined_line_edited_to_no_currency_is_left_out_too(self, work):
        def edit(record: Dict[str, str]) -> None:
            if record["lf_row_kind"] == "pair":
                record["account:Divisa"] = "ZZZ"

        records, output = self._parse(work, [work.sec([coupon_sec("2026-05-10", "100.00")])], [work.acc([coupon_acc("2026-05-10", "100.00"), pos_acc("2026-05-11", "-1.00")])], edit)

        assert [record["lf_row_kind"] for record in records] == ["pair", "standalone"], "premise"
        assert self._money(output) == [("WITHDRAWAL", Decimal("-1.00"))]
        assert [reason for _name, reason in self._listed(output)] == ["valuta non valida: 'ZZZ'"]
