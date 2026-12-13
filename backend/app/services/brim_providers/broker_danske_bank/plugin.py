"""
Danske Bank (Finland) report-set import plugin.

An equity savings account (osakesäästötili) at Danske Bank is exported as two files, and
neither is enough on its own:

- the custody transactions (XLSX, at most one year): trades with quantity and price,
  income (``Tuotto``) and demergers (``Jakautuminen``), but no deposit and no balance;
- the cash statement (CSV, at most five years): every cash movement with the running
  balance, but no quantity.

This is a report-set plugin: the exports uploaded together are combined into one derived
file (``combine``), and that file is what ``parse`` imports. The combined file pairs each
trade with its cash movement, states where every row goes and why (the ``lf_*`` columns),
and carries the truth points the bank's files prove: the balance on the eve of each
custody period, the positions some rows reveal, and a final balance to compare.

Design: ``LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/26_brimDanskeBank/design-phase00BrimReportSets.md``
(sections 3.4 and 7.1); implementation choices in
``plan-phase00BrimDanskeBankStep4Implementation.prompt.md`` (section 4, B0).
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from itertools import groupby
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import (
    FAKE_ASSET_ID_BASE,
    BRIMAbsorbed,
    BRIMAbsorbedRow,
    BRIMCheckpoint,
    BRIMCombinedTable,
    BRIMCoverage,
    BRIMEvidence,
    BRIMExtractedAssetInfo,
    BRIMFieldTodo,
    BRIMMemberSummary,
    BRIMNotice,
    BRIMParseOutput,
    BRIMReportRole,
    BRIMSetShape,
    BRIMTruthCash,
    BRIMTruthPosition,
    BRIMValidationIssue,
    BRIMVerification,
)
from backend.app.schemas.common import Currency, DateRangeModel
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider, BRIMSetRequiredError
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.platform.provider_registry import register_provider
from backend.app.utils.day_spans import merged_spans

logger = structlog.get_logger(__name__)

HISTORY_TAG = "danske_bank"
# The equity savings cash account is in euro, and the cash statement has no currency column.
CURRENCY = "EUR"
LAG_BUSINESS_DAYS = 5
PROOF_WINDOW_DAYS = 30
MAX_MATCH_CANDIDATES = 8
CENT = core.CENT
ZERO = Decimal("0")

CUSTODY_COLUMNS = ("Kauppapäivä", "Arvopäivä", "Sijoituskohde", "Määrä", "Kurssi", "Palkkio<br/>sis. Alv", "Summa", "H", "Tila", "Toimeksiantotyyppi")
CASH_COLUMNS = ("Pvm", "Saaja/Maksaja", "Määrä", "Saldo", "Tila", "Tarkastus")
LF_COLUMNS = ("lf_row_kind", "lf_zone", "lf_reason", "lf_checkpoint", "lf_source", "lf_match_key", "lf_value", "lf_currency", "lf_proof")
COMBINED_HEADERS = [*LF_COLUMNS, *(f"custody:{column}" for column in CUSTODY_COLUMNS), *(f"cash:{column}" for column in CASH_COLUMNS)]
_COMBINED_MARKERS = ("lf_row_kind", "lf_source", "custody:Toimeksiantotyyppi", "cash:Saaja/Maksaja")

# Normalised header -> column name in the combined file. The account column is read for
# the account check only and is never copied (it is an account number).
_ACCOUNT = "Säilytystili"
_CUSTODY_HEADERS = {
    "kauppapäivä": "Kauppapäivä",
    "arvopäivä": "Arvopäivä",
    "sijoituskohde": "Sijoituskohde",
    "määrä": "Määrä",
    "kurssi": "Kurssi",
    "palkkio sis. alv": "Palkkio<br/>sis. Alv",
    "summa": "Summa",
    "valuutta": "H",
    "tila": "Tila",
    "toimeksiantotyyppi": "Toimeksiantotyyppi",
    "säilytystili": _ACCOUNT,
}
_CUSTODY_REQUIRED = {"Kauppapäivä", "Arvopäivä", "Sijoituskohde", "Määrä", "Kurssi", "Summa", "Tila", "Toimeksiantotyyppi"}
_CASH_HEADERS = {"pvm": "Pvm", "saaja/maksaja": "Saaja/Maksaja", "määrä": "Määrä", "saldo": "Saldo", "tila": "Tila", "tarkastus": "Tarkastus"}
_CASH_REQUIRED = {"Pvm", "Saaja/Maksaja", "Määrä", "Saldo", "Tila"}
_HEADER_SCAN_ROWS = 20

_CUSTODY_BOOKED = "toteutettu"
_CASH_BOOKED = "toteutunut"
_RESERVATION = "varaus"
_ORDER_TYPES = {"rajakurssi", "päivän kurssi", "pikakauppa"}
_INCOME = "tuotto"
_DEMERGER_OLD = "jakautuminen, vanha"
_DEMERGER_NEW = "jakautuminen, uusi"

# First word of a standalone cash label -> (class, sign the amount must have).
_CASH_FAMILIES = {"nosto": ("withdrawal", -1), "vero": ("tax", -1), "korko": ("interest", 1), "hyvityskorko": ("interest", 1)}
_FEE_PREFIX = "palvelumaksu"
_STANDALONE_TYPES = {
    "deposit": TransactionType.DEPOSIT,
    "withdrawal": TransactionType.WITHDRAWAL,
    "tax": TransactionType.TAX,
    "fee": TransactionType.FEE,
    "interest": TransactionType.INTEREST,
}
_PAIRED = ("buy", "sell", "income")
_MOVEMENTS = ("buy", "sell", "demerger_old", "demerger_new")
_TRUTH_KINDS = ("truth_cash", "truth_position", "verification")
_EXCLUDED_ORDER = ("no_counterpart", "ambiguous", "not_yet_settled", "outside_cash_coverage", "status", "reservation", "unknown_type", "invalid", "superseded")
# W-B85, the developer's principle for BRIM plugins (19/10): a row the plugin knows it may leave out goes silently, with a log
# line, and stays in the set's accounting; a row it does not know goes with a warning that asks the user to open an issue
# (`context.report_issue`), so that the plugin learns the case.
_SILENT_EXCLUSIONS = frozenset({"reservation"})
_REPORTED_EXCLUSIONS = frozenset({"status"})
# The cash classes that are no booked movement: the balance chain leaves them out.
_UNBOOKED_CLASSES = frozenset({"status", "reservation", "invalid"})

_SPACES_RE = re.compile(r"\s+")
_DATE_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")
_REFERENCE_RE = re.compile(r"^(?P<name>.*\S)\s+(?P<ref>\d{10})$")


# =============================================================================
# TEXT, NUMBERS AND DATES
# =============================================================================


def _cell_text(value: Any) -> str:
    """A spreadsheet cell as text: dates as ``dd.mm.yyyy``, numbers in their shortest decimal form."""
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, float):
        return core.plain(Decimal(repr(value)))
    if isinstance(value, Decimal):
        return core.plain(value)
    return str(value).strip()


def _to_date(text: str) -> Optional[date]:
    match = _DATE_RE.match(text.strip())
    if match is None:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _to_decimal(text: str) -> Optional[Decimal]:
    """A Finnish or plain number: spaces (also NBSP) as thousands, comma or dot as decimal, Unicode minus."""
    cleaned = text.strip().replace("\u2212", "-")
    for space in (" ", "\u00a0", "\u202f"):
        cleaned = cleaned.replace(space, "")
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    if not cleaned:
        return None
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


# =============================================================================
# SOURCE ROWS
# =============================================================================


@dataclass(eq=False)
class _Outcome:
    kind: str = ""
    zone: str = ""
    reason: str = ""
    checkpoint: Optional[date] = None


@dataclass(eq=False)
class _CustodyRow:
    file_index: int
    file_count: int
    row: int
    cells: Dict[str, str]
    account: str
    trade: Optional[date]
    value: Optional[date]
    name: str
    qty: Optional[Decimal]
    price: Optional[Decimal]
    summa: Optional[Decimal]
    currency: str
    klass: str = ""
    outcome: _Outcome = field(default_factory=_Outcome)

    @property
    def source(self) -> str:
        return core.source("custody", self.file_index, self.file_count, self.row)

    @property
    def signature(self) -> Tuple[str, ...]:
        return tuple(self.cells[column] for column in CUSTODY_COLUMNS)

    @property
    def title(self) -> str:
        return core.norm(self.name)

    @property
    def order_type(self) -> str:
        return self.cells["Toimeksiantotyyppi"]

    @property
    def trade_signature(self) -> Tuple[Any, ...]:
        return (self.title, self.qty, self.price, self.trade, core.norm(self.order_type))

    @property
    def day(self) -> Optional[date]:
        return self.value or self.trade


@dataclass(eq=False)
class _CashRow:
    file_index: int
    file_count: int
    row: int
    cells: Dict[str, str]
    value: Optional[date]
    label: str
    amount: Optional[Decimal]
    saldo: Optional[Decimal]
    status: str
    klass: str = ""
    name: str = ""
    outcome: _Outcome = field(default_factory=_Outcome)

    @property
    def source(self) -> str:
        return core.source("cash", self.file_index, self.file_count, self.row)

    @property
    def signature(self) -> Tuple[str, ...]:
        return tuple(self.cells[column] for column in CASH_COLUMNS)

    @property
    def day(self) -> Optional[date]:
        return self.value


def _custody_layout(header: Sequence[Any]) -> Optional[Dict[str, int]]:
    columns = core.layout(header, _CUSTODY_HEADERS, _CUSTODY_REQUIRED)
    if columns is None:
        return None
    # The currency of Summa sits in the column right after it, with no header.
    after = columns["Summa"] + 1
    if "H" not in columns and after < len(header) and core.norm(header[after]) == "":
        columns["H"] = after
    return columns


def _cash_layout(header: Sequence[Any]) -> Optional[Dict[str, int]]:
    return core.layout(header, _CASH_HEADERS, _CASH_REQUIRED)


def _find_layout(rows: Sequence[Sequence[Any]], layout: Callable[[Sequence[Any]], Optional[Dict[str, int]]]) -> Optional[Tuple[int, Dict[str, int]]]:
    return core.find_layout(rows, layout, _HEADER_SCAN_ROWS)


def _read_custody(path: Path, file_index: int, file_count: int) -> List[_CustodyRow]:
    rows = core.xlsx_rows(path)
    found = _find_layout(rows, _custody_layout)
    if found is None:
        raise BRIMParseError("Not a Danske Bank custody export: the transaction columns are missing", details={"code": "danske_custody_columns_missing"})
    header_index, columns = found
    result = []
    for index in range(header_index + 1, len(rows)):
        raw = rows[index]
        if all(_cell_text(cell) == "" for cell in raw):
            continue
        cells = {name: _cell_text(raw[position]) if position < len(raw) else "" for name, position in columns.items()}
        result.append(_custody_row(cells, file_index, file_count, index + 1))
    return result


def _custody_row(cells: Dict[str, str], file_index: int, file_count: int, row: int) -> _CustodyRow:
    account = cells.pop(_ACCOUNT, "")
    for column in CUSTODY_COLUMNS:
        cells.setdefault(column, "")
    return _CustodyRow(
        file_index=file_index,
        file_count=file_count,
        row=row,
        cells=cells,
        account=account,
        trade=_to_date(cells["Kauppapäivä"]),
        value=_to_date(cells["Arvopäivä"]),
        name=cells["Sijoituskohde"],
        qty=_to_decimal(cells["Määrä"]),
        price=_to_decimal(cells["Kurssi"]),
        summa=_to_decimal(cells["Summa"]),
        currency=(cells["H"] or CURRENCY).upper(),
    )


def _read_cash(path: Path, file_index: int, file_count: int) -> List[_CashRow]:
    rows = core.csv_rows(path)
    found = _find_layout(rows, _cash_layout)
    if found is None:
        raise BRIMParseError("Not a Danske Bank cash statement: the account columns are missing", details={"code": "danske_cash_columns_missing"})
    header_index, columns = found
    result = []
    for index in range(header_index + 1, len(rows)):
        raw = rows[index]
        if all(cell.strip() == "" for cell in raw):
            continue
        cells = {name: raw[position].strip() if position < len(raw) else "" for name, position in columns.items()}
        for column in CASH_COLUMNS:
            cells.setdefault(column, "")
        result.append(
            _CashRow(
                file_index=file_index,
                file_count=file_count,
                row=index + 1,
                cells=cells,
                value=_to_date(cells["Pvm"]),
                label=cells["Saaja/Maksaja"],
                amount=_to_decimal(cells["Määrä"]),
                saldo=_to_decimal(cells["Saldo"]),
                status=cells["Tila"],
            )
        )
    return result


def _csv_kind(path: Path) -> Optional[str]:
    head = BRIMProvider._read_file_head(path, num_lines=_HEADER_SCAN_ROWS)
    rows = list(csv.reader(io.StringIO(head), delimiter=";"))
    if rows and all(marker in [cell.strip().lstrip("\ufeff") for cell in rows[0]] for marker in _COMBINED_MARKERS):
        return "combined"
    return "cash" if _find_layout(rows, _cash_layout) is not None else None


def _file_kind(path: Path) -> Optional[str]:
    """``custody``, ``cash``, ``combined`` or None; an unreadable file is simply not ours."""
    suffix = path.suffix.lower()
    try:
        if suffix in (".xlsx", ".xlsm"):
            return "custody" if _find_layout(core.xlsx_rows(path, limit=_HEADER_SCAN_ROWS), _custody_layout) is not None else None
        if suffix == ".csv":
            return _csv_kind(path)
    except Exception as exc:  # any read error means "not a Danske export"
        logger.debug("Danske Bank detection failed", error=type(exc).__name__)
        return None
    return None


# =============================================================================
# CLASSES (S1)
# =============================================================================


def _trade_class(row: _CustodyRow) -> str:
    if row.summa is None or row.price is None:
        return "invalid"
    if row.qty > 0 and row.summa < 0:
        return "buy"
    if row.qty < 0 and row.summa > 0:
        return "sell"
    return "invalid"


def _income_class(row: _CustodyRow) -> str:
    return "income" if row.qty > 0 and row.summa is not None and row.summa > 0 else "invalid"


def _old_line_class(row: _CustodyRow) -> str:
    return "demerger_old" if row.qty < 0 and row.summa is None else "invalid"


def _new_line_class(row: _CustodyRow) -> str:
    return "demerger_new" if row.qty > 0 and row.summa is None else "invalid"


_EVENT_CLASSES: Dict[str, Callable[[_CustodyRow], str]] = {_INCOME: _income_class, _DEMERGER_OLD: _old_line_class, _DEMERGER_NEW: _new_line_class}


def _classify_custody(row: _CustodyRow) -> str:
    if core.norm(row.cells["Tila"]) != _CUSTODY_BOOKED:
        return "status"
    if row.trade is None or row.value is None or not row.name or not row.qty or row.value < row.trade:
        return "invalid"
    order_type = core.norm(row.order_type)
    if order_type in _ORDER_TYPES:
        return _trade_class(row)
    classify = _EVENT_CLASSES.get(order_type)
    return classify(row) if classify is not None else "unknown_type"


def _standalone_class(word: str, amount: Decimal) -> Tuple[str, str]:
    family = _CASH_FAMILIES.get(word)
    if family is None and word.startswith(_FEE_PREFIX):
        family = ("fee", -1)
    if family is not None:
        klass, sign = family
        return (klass, "") if (amount > 0) == (sign > 0) else ("unknown_type", "")
    # Only the holder can pay money into an equity savings account.
    return ("deposit", "") if amount > 0 else ("unknown_type", "")


def _cash_label_class(label: str, amount: Decimal) -> Tuple[str, str]:
    """Class and security name of a booked cash row, from its label and its sign."""
    text = _SPACES_RE.sub(" ", label).strip()
    first, _, rest = text.partition(" ")
    word = first.casefold()
    if word == "osto" and rest:
        return ("buy", rest) if amount < 0 else ("unknown_type", "")
    if word == "myynti" and rest:
        return ("sell", rest) if amount > 0 else ("unknown_type", "")
    match = _REFERENCE_RE.match(text)
    if match is not None and amount > 0:
        return "income", match.group("name")
    return _standalone_class(word, amount)


def _classify_cash(row: _CashRow) -> Tuple[str, str]:
    # A reservation is a hold the bank replaces with the booked movement: known, so left out without a notice (W-B85).
    if core.norm(row.label) == _RESERVATION:
        return "reservation", ""
    if core.norm(row.status) != _CASH_BOOKED:
        return "status", ""
    if row.value is None or not row.amount:
        return "invalid", ""
    return _cash_label_class(row.label, row.amount)


# =============================================================================
# PAIRING (S2-S4)
# =============================================================================
#
# Rule M (several files of one role) and the one-to-one assignment without a guess are shared with the other
# report-set plugins: ``brim_report_set_core``.


def _custody_key(row: _CustodyRow) -> Tuple[Any, ...]:
    return (row.value, row.summa.quantize(CENT), row.currency, row.klass)


def _cash_key(row: _CashRow) -> Tuple[Any, ...]:
    return (row.value, row.amount.quantize(CENT), CURRENCY, row.klass)


def _assign(custody: List[_CustodyRow], cash: List[_CashRow]) -> Optional[List[Tuple[_CustodyRow, _CashRow]]]:
    """Pairs for one key (value date, amount, currency, direction); None when ambiguous."""
    return core.assign(
        custody,
        cash,
        max_candidates=MAX_MATCH_CANDIDATES,
        same_name=lambda custody_row, cash_row: core.compatible(custody_row.name, cash_row.name),
        outcome_of=lambda custody_row: custody_row.trade_signature,
        label_of=lambda cash_row: cash_row.label,
    )


def _pair_rows(custody_rows: List[_CustodyRow], cash_rows: List[_CashRow]) -> Tuple[List[Tuple[_CustodyRow, _CashRow]], List[Any]]:
    return core.pair_by_key(
        (row for row in custody_rows if row.klass in _PAIRED),
        (row for row in cash_rows if row.klass in _PAIRED),
        left_key=_custody_key,
        right_key=_cash_key,
        assign_group=_assign,
    )


# =============================================================================
# SEGMENTS, ZONES AND THE BALANCE CHAIN
# =============================================================================


def _raw_segments(custody_files: List[List[_CustodyRow]]) -> List[Tuple[date, date]]:
    return merged_spans(span for span in (core.coverage(rows, lambda row: row.trade) for rows in custody_files) if span)


def _cash_spans(cash_files: List[List[_CashRow]]) -> List[Tuple[date, date]]:
    return merged_spans(span for span in (core.coverage(rows, lambda row: row.value) for rows in cash_files) if span)


def _proven_segments(raw: List[Tuple[date, date]], unpaired_cash: List[_CashRow]) -> List[Tuple[date, date]]:
    """Merge two custody periods unless a cash trade without counterpart proves trades in between."""
    segments = raw[:1]
    for start, end in raw[1:]:
        previous_end = segments[-1][1]
        limit = core.add_business_days(start - timedelta(days=1), LAG_BUSINESS_DAYS)
        if any(previous_end < row.value <= limit for row in unpaired_cash):
            segments.append((start, end))
        else:
            segments[-1] = (segments[-1][0], end)
    return segments


@dataclass
class _Chain:
    """The running balance of the cash statement, checked day by day."""

    opening: Optional[Decimal] = None
    days: List[date] = field(default_factory=list)
    day_end: Dict[date, Decimal] = field(default_factory=dict)
    last_row: Dict[date, _CashRow] = field(default_factory=dict)
    first_row: Optional[_CashRow] = None
    breaks: List[date] = field(default_factory=list)

    def balance_at(self, day: date) -> Optional[Decimal]:
        index = bisect_right(self.days, day)
        return self.opening if index == 0 else self.day_end[self.days[index - 1]]

    def source_at(self, day: date) -> Optional[_CashRow]:
        index = bisect_right(self.days, day)
        return self.first_row if index == 0 else self.last_row[self.days[index - 1]]

    def covers(self, day: date) -> bool:
        return bool(self.days) and self.days[0] - timedelta(days=1) <= day <= self.days[-1]


def _day_consistent(balance: Decimal, group: List[_CashRow], total: Decimal) -> bool:
    """The rows of one day add up, in file order or at least as a day total."""
    running = balance
    for row in group:
        running += row.amount
        if row.saldo is None or row.saldo != running:
            return total in {row.saldo for row in group}
    return True


def _chain(rows: List[_CashRow]) -> _Chain:
    booked = sorted((row for row in rows if row.klass not in _UNBOOKED_CLASSES), key=lambda row: (row.value, row.file_index, -row.row))
    if not booked:
        return _Chain()
    first = booked[0]
    chain = _Chain(opening=first.saldo - first.amount if first.saldo is not None else None, first_row=first)
    balance = chain.opening
    for day, grouped in groupby(booked, key=lambda row: row.value):
        group = list(grouped)
        total = (balance if balance is not None else ZERO) + sum((row.amount for row in group), ZERO)
        if balance is None or not _day_consistent(balance, group, total):
            chain.breaks.append(day)
            total = group[-1].saldo if group[-1].saldo is not None else total
        chain.days.append(day)
        chain.day_end[day] = total
        chain.last_row[day] = group[-1]
        balance = total
    return chain


# =============================================================================
# POSITION PROOFS (E1-E4)
# =============================================================================


@dataclass
class _Proof:
    row: _CustodyRow
    rule: str
    quantity: Optional[Decimal] = None
    exactness: str = "exact"
    reason: str = ""

    @property
    def proof_text(self) -> str:
        if self.reason:
            return f"discarded:{self.rule}:{self.reason}"
        return f"{self.exactness}:{self.rule}"


@dataclass
class _Movement:
    day: date
    trade: date
    order: Tuple[int, int]
    qty: Decimal
    row: _CustodyRow


# =============================================================================
# THE ANALYSIS
# =============================================================================


class _Analysis:
    """Everything the plugin knows about a set: classes, pairs, zones, truth points."""

    def __init__(self, members: Dict[str, List[Path]]):
        custody_paths = list(members.get("custody", []))
        cash_paths = list(members.get("cash", []))
        self.custody_files = [_read_custody(path, index + 1, len(custody_paths)) for index, path in enumerate(custody_paths)]
        self.cash_files = [_read_cash(path, index + 1, len(cash_paths)) for index, path in enumerate(cash_paths)]
        custody_merge = core.RoleMerge(self.custody_files, lambda row: row.trade)
        cash_merge = core.RoleMerge(self.cash_files, lambda row: row.value)
        self.custody: List[_CustodyRow] = custody_merge.kept
        self.cash: List[_CashRow] = cash_merge.kept
        self.superseded: List[Any] = [*custody_merge.superseded, *cash_merge.superseded]
        self.mismatch = {"custody": custody_merge.mismatch_days, "cash": cash_merge.mismatch_days}
        for row in [*self.custody, *custody_merge.superseded]:
            row.klass = _classify_custody(row)
        for row in [*self.cash, *cash_merge.superseded]:
            row.klass, row.name = _classify_cash(row)
        self.pairs, ambiguous = _pair_rows(self.custody, self.cash)
        self.ambiguous = {id(row) for row in ambiguous}
        paired = {id(row) for pair in self.pairs for row in pair}
        unpaired_cash = [row for row in self.cash if row.klass in _PAIRED and id(row) not in paired and id(row) not in self.ambiguous]
        self.segments = _proven_segments(_raw_segments(self.custody_files), unpaired_cash)
        self.chain = _chain(self.cash)
        self.first_cash = self.chain.days[0] if self.chain.days else None
        self.cash_spans = _cash_spans(self.cash_files)
        self.timeline = core.build_timeline(self.segments, LAG_BUSINESS_DAYS)
        if self.timeline:
            self._settle()

    # ----------------------------------------------------------------- outcomes

    def _absorbing(self, zone: str) -> Optional[date]:
        return self.timeline[0].checkpoint if zone == "before" else None

    def _settle(self) -> None:
        for custody, cash in self.pairs:
            zone, _ = core.zone(self.timeline, cash.value)
            custody.outcome = _Outcome("pair", zone)
            cash.outcome = _Outcome("pair", zone)
        for row in self.custody:
            if not row.outcome.kind:
                self._settle_custody(row)
        for row in self.cash:
            if not row.outcome.kind:
                self._settle_cash(row)
        for row in self.superseded:
            row.outcome = _Outcome("excluded", core.zone(self.timeline, row.day)[0], "superseded")

    def _settle_custody(self, row: _CustodyRow) -> None:
        zone, _ = core.zone(self.timeline, row.day)
        if id(row) in self.ambiguous:
            row.outcome = _Outcome("excluded", zone, "ambiguous")
        elif row.klass in _PAIRED:
            row.outcome = _Outcome("excluded", zone, self._unpaired_custody_reason(row))
        elif row.klass in ("demerger_old", "demerger_new"):
            row.outcome = _Outcome("standalone", zone)
        else:
            row.outcome = _Outcome("excluded", zone, row.klass)

    def _unpaired_custody_reason(self, row: _CustodyRow) -> str:
        if not self.cash_spans:
            return "outside_cash_coverage"
        if row.value > self.cash_spans[-1][1]:
            return "not_yet_settled"
        if not any(start <= row.value <= end for start, end in self.cash_spans):
            return "outside_cash_coverage"
        return "no_counterpart"

    def _settle_cash(self, row: _CashRow) -> None:
        zone, index = core.zone(self.timeline, row.value)
        if id(row) in self.ambiguous:
            row.outcome = _Outcome("excluded", zone, "ambiguous", self._absorbing(zone))
        elif row.klass in _PAIRED:
            row.outcome = self._unpaired_cash_outcome(row, zone, index)
        elif row.klass in _STANDALONE_TYPES:
            row.outcome = _Outcome("standalone", zone, checkpoint=self._absorbing(zone))
        elif row.klass == "unknown_type":
            row.outcome = _Outcome("excluded", zone, "unknown_type", self._absorbing(zone))
        else:
            row.outcome = _Outcome("excluded", zone, row.klass)

    def _unpaired_cash_outcome(self, row: _CashRow, zone: str, index: int) -> _Outcome:
        """Design 3.4.2, row "cash that pairs, without counterpart"."""
        segment = self.timeline[index]
        if zone in ("before", "gap"):
            return _Outcome("summarized", zone, checkpoint=segment.checkpoint)
        if zone == "after":
            return _Outcome("deferred", "after")
        if row.value <= segment.border_end:
            return _Outcome("summarized", "window", checkpoint=segment.checkpoint)
        if row.value > segment.end:
            # A trade made after the custody export ends: it belongs to the next zone.
            if index + 1 < len(self.timeline):
                return _Outcome("summarized", "gap", checkpoint=self.timeline[index + 1].checkpoint)
            return _Outcome("deferred", "after")
        return _Outcome("excluded", "window", "no_counterpart")

    # ----------------------------------------------------------------- movements and proofs

    def _custody_rows_of(self, title: str) -> List[_CustodyRow]:
        return [row for row in self.custody if row.title == title]

    def _movements(self, title: str) -> List[_Movement]:
        moves = []
        for row in self._custody_rows_of(title):
            imported = row.outcome.kind == "pair" or row.outcome.kind == "standalone"
            if imported and row.klass in _MOVEMENTS:
                moves.append(_Movement(day=row.value, trade=row.trade, order=(row.file_index, row.row), qty=row.qty, row=row))
        return sorted(moves, key=lambda move: (move.day, move.trade, move.order))

    def _moved(self, title: str, after: date, until: date, inclusive: bool) -> Decimal:
        return sum((move.qty for move in self._movements(title) if after < move.day and (move.day <= until if inclusive else move.day < until)), ZERO)

    def _excluded_between(self, title: str, after: date, until: date, proof_row: Optional[_CustodyRow]) -> bool:
        for row in self._custody_rows_of(title):
            if row is proof_row or row.outcome.kind != "excluded" or self._absorbed_by_opening(row):
                continue
            if any(day is not None and after < day <= until for day in (row.trade, row.value)):
                return True
        return False

    def _absorbed_by_opening(self, row: _CustodyRow) -> bool:
        """A trade settled before the cash statement starts (A13): its cash is in the statement's first balance, the opening's
        truth, and its units in the holding a later proof states. It belongs to the opening (B-52, the developer, 20/10/2026:
        it lands there a few days early), so it never makes a proof uncertain."""
        return row.outcome.reason == "outside_cash_coverage" and self.first_cash is not None and row.value is not None and row.value < self.first_cash

    def _recent_trades(self, title: str, start: date, end: date, proof_row: _CustodyRow) -> bool:
        for row in self._custody_rows_of(title):
            if row is not proof_row and row.klass in _MOVEMENTS and row.trade is not None and start <= row.trade <= end:
                return True
        for row in self.cash:
            if row.klass in ("buy", "sell") and row.outcome.kind != "pair" and core.compatible(row.name, title) and start <= row.value <= end:
                return True
        return False

    def _proof_e1(self, segment: core.Segment, row: _CustodyRow) -> _Proof:
        day = row.trade
        start = day - timedelta(days=PROOF_WINDOW_DAYS)
        if self._recent_trades(row.title, start, day, row):
            return _Proof(row, "E1", reason="recent_trades")
        if start < segment.start and (self.first_cash is None or self.first_cash > start):
            return _Proof(row, "E1", reason="window_not_covered")
        if self._excluded_between(row.title, segment.checkpoint, day, row):
            return _Proof(row, "E1", reason="excluded_rows")
        return _Proof(row, "E1", quantity=row.qty - self._moved(row.title, segment.checkpoint, day, inclusive=True))

    def _proof_e2(self, segment: core.Segment, row: _CustodyRow) -> _Proof:
        day = row.value
        same_day = [other for other in self._custody_rows_of(row.title) if other is not row and other.klass in _MOVEMENTS and day in (other.trade, other.value)]
        if same_day:
            return _Proof(row, "E2", reason="same_day_movement")
        if self._excluded_between(row.title, segment.checkpoint, day, row):
            return _Proof(row, "E2", reason="excluded_rows")
        return _Proof(row, "E2", quantity=-row.qty - self._moved(row.title, segment.checkpoint, day, inclusive=False))

    def _proof_e3(self, segment: core.Segment, title: str) -> Optional[_Proof]:
        running, lowest, at = ZERO, ZERO, None
        for move in self._movements(title):
            if not segment.checkpoint < move.day <= segment.window_end:
                continue
            running += move.qty
            if running < lowest:
                lowest, at = running, move
        if at is None:
            return None
        if self._excluded_between(title, segment.checkpoint, at.day, None):
            return _Proof(at.row, "E3", exactness="at_least", reason="excluded_rows")
        return _Proof(at.row, "E3", quantity=-lowest, exactness="at_least")

    def _exact_proofs(self, segment: core.Segment, title: str) -> List[_Proof]:
        proofs = []
        for row in self._custody_rows_of(title):
            if row.value is None or not segment.checkpoint < row.value <= segment.window_end:
                continue
            if row.klass == "income":
                proofs.append(self._proof_e1(segment, row))
            elif row.klass == "demerger_old":
                proofs.append(self._proof_e2(segment, row))
        return proofs

    def _title_proofs(self, segment: core.Segment, title: str) -> List[_Proof]:
        """The accepted proof first (at most one), then the discarded ones."""
        proofs = self._exact_proofs(segment, title)
        discarded = [proof for proof in proofs if proof.reason]
        accepted = [proof for proof in proofs if not proof.reason]
        if len({proof.quantity for proof in accepted}) > 1 or any(proof.quantity < 0 for proof in accepted):
            discarded += [replace(proof, reason="conflict") for proof in accepted]
            accepted = []
        if accepted:
            return [accepted[0], *discarded]
        fallback = self._proof_e3(segment, title)
        return ([fallback] if fallback else []) + discarded

    def proofs(self, segment: core.Segment) -> List[_Proof]:
        titles = sorted({row.title for row in self.custody if row.value is not None and segment.checkpoint < row.value <= segment.window_end})
        return [proof for title in titles for proof in self._title_proofs(segment, title)]

    # ----------------------------------------------------------------- cash truth

    def border_cash(self, segment: core.Segment) -> Decimal:
        rows = [row for row in self.cash if row.outcome.kind == "summarized" and row.outcome.checkpoint == segment.checkpoint and row.value > segment.checkpoint]
        return sum((row.amount for row in rows), ZERO)

    def in_flight(self, day: date) -> Tuple[Decimal, Dict[str, Decimal]]:
        """What the import records by ``day`` and the bank books after it (B-52): the paired trades, dated with their trade
        date, whose cash the bank moves on their value date (trade date <= ``day`` < value date). Their cash and, per title,
        their quantity: a truth on ``day`` adds both, so that it compares in operation-date terms."""
        cash = ZERO
        quantities: Dict[str, Decimal] = defaultdict(lambda: ZERO)
        for custody, cash_row in self.pairs:
            if custody.klass not in ("buy", "sell") or custody.trade is None or custody.value is None:
                continue
            if custody.trade <= day < custody.value:
                cash += cash_row.amount or ZERO
                quantities[custody.title] += custody.qty or ZERO
        return cash, dict(quantities)

    def verification_day(self) -> Optional[date]:
        if not self.chain.days:
            return None
        day = min(self.timeline[-1].end, self.chain.days[-1])
        return day if self.chain.covers(day) else None

    # ----------------------------------------------------------------- notices for the preview

    def set_notices(self) -> List[BRIMNotice]:
        notices = []
        for role, files in (("custody", self.custody_files), ("cash", self.cash_files)):
            for index, rows in enumerate(files, start=1):
                if not rows:
                    notices.append(BRIMNotice(severity="warning", code="empty_member", message=f"A {role} export has no rows", context={"role": role, "file": index}))
        for index, rows in enumerate(self.custody_files, start=1):
            if len({row.account for row in rows if row.account}) > 1:
                notices.append(BRIMNotice(severity="warning", code="mixed_accounts_in_file", message="A custody export contains several custody accounts", context={"file": index}))
        for role, days in self.mismatch.items():
            if days:
                message = f"Two {role} exports disagree on {len(days)} day(s) they both cover: the newer export is used for those days"
                notices.append(BRIMNotice(severity="warning", code="overlap_mismatch", message=message, context={"role": role, "days": len(days), "first": days[0].isoformat(), "last": days[-1].isoformat()}))
        for gap in self.gaps():
            message = f"No custody export covers {gap.start.isoformat()} to {gap.end.isoformat()}: the trades of that period are summarised. Export the custody transactions for it if the bank still has them"
            notices.append(BRIMNotice(severity="warning", code="gap", message=message, context={"start": gap.start.isoformat(), "end": gap.end.isoformat()}))
        if self.chain.breaks:
            message = f"The running balance of the cash statement does not add up from {self.chain.breaks[0].isoformat()}: the balances are only compared, not used for corrections"
            notices.append(BRIMNotice(severity="warning", code="balance_chain_broken", message=message, context={"date": self.chain.breaks[0].isoformat()}))
        return notices

    def gaps(self) -> List[DateRangeModel]:
        return [DateRangeModel(start=before.end + timedelta(days=1), end=after.start - timedelta(days=1)) for before, after in zip(self.timeline, self.timeline[1:], strict=False)]


# =============================================================================
# THE COMBINED TABLE
# =============================================================================


def _line(kind: str, *, zone: str = "", reason: str = "", checkpoint: Optional[date] = None, source: str = "", match_key: str = "", value: str = "", currency: str = "", proof: str = "", custody: Optional[_CustodyRow] = None, cash: Optional[_CashRow] = None) -> List[str]:
    values = {
        "lf_row_kind": kind,
        "lf_zone": zone,
        "lf_reason": reason,
        "lf_checkpoint": checkpoint.isoformat() if checkpoint else "",
        "lf_source": source,
        "lf_match_key": match_key,
        "lf_value": value,
        "lf_currency": currency,
        "lf_proof": proof,
    }
    for column in CUSTODY_COLUMNS:
        values[f"custody:{column}"] = custody.cells.get(column, "") if custody else ""
    for column in CASH_COLUMNS:
        values[f"cash:{column}"] = cash.cells.get(column, "") if cash else ""
    return [values[header] for header in COMBINED_HEADERS]


def _data_key(day: Optional[date], role_rank: int, file_index: int, row: int) -> Tuple[Any, ...]:
    return (day or date.min, 0, role_rank, file_index, row, "")


def _truth_key(day: date, rank: int, detail: str) -> Tuple[Any, ...]:
    return (day, 1, rank, 0, 0, detail)


class _TableBuilder:
    """Writes the analysis as the combined table: one line per source row, plus the truth rows."""

    def __init__(self, analysis: _Analysis):
        self.analysis = analysis
        self.lines: List[Tuple[Tuple[Any, ...], List[str]]] = []
        self.summary_checkpoints: List[Dict[str, Any]] = []
        self.summary_verifications: List[Dict[str, Any]] = []

    def build(self) -> BRIMCombinedTable:
        self._data_lines()
        for segment in self.analysis.timeline:
            self._checkpoint_lines(segment)
        self._final_verification()
        rows = [line for _, line in sorted(self.lines, key=lambda item: item[0])]
        return BRIMCombinedTable(headers=list(COMBINED_HEADERS), rows=rows, summary=self._summary())

    def _add(self, key: Tuple[Any, ...], line: List[str]) -> None:
        self.lines.append((key, line))

    def _data_lines(self) -> None:
        analysis = self.analysis
        for custody, cash in analysis.pairs:
            key = _data_key(cash.value, 0, custody.file_index, custody.row)
            match = core.match_key_text(cash.value, cash.amount, CURRENCY)
            self._add(key, _line("pair", zone=cash.outcome.zone, source=f"{custody.source} + {cash.source}", match_key=match, custody=custody, cash=cash))
        paired = {id(row) for pair in analysis.pairs for row in pair}
        for row in [*analysis.custody, *(item for item in analysis.superseded if isinstance(item, _CustodyRow))]:
            if id(row) not in paired:
                self._add(_data_key(row.day, 0, row.file_index, row.row), self._custody_line(row))
        for row in [*analysis.cash, *(item for item in analysis.superseded if isinstance(item, _CashRow))]:
            if id(row) not in paired:
                self._add(_data_key(row.value, 1, row.file_index, row.row), self._cash_line(row))

    @staticmethod
    def _custody_line(row: _CustodyRow) -> List[str]:
        outcome = row.outcome
        match = core.match_key_text(row.value, row.summa, row.currency) if row.klass in _PAIRED else ""
        return _line(outcome.kind, zone=outcome.zone, reason=outcome.reason, checkpoint=outcome.checkpoint, source=row.source, match_key=match, custody=row)

    @staticmethod
    def _cash_line(row: _CashRow) -> List[str]:
        outcome = row.outcome
        match = core.match_key_text(row.value, row.amount, CURRENCY) if row.klass in _PAIRED else ""
        return _line(outcome.kind, zone=outcome.zone, reason=outcome.reason, checkpoint=outcome.checkpoint, source=row.source, match_key=match, cash=row)

    def _checkpoint_lines(self, segment: core.Segment) -> None:
        analysis = self.analysis
        chain = analysis.chain
        day = segment.checkpoint
        if segment.kind == "opening" and chain.days and day < chain.days[0] - timedelta(days=1):
            # B-52, A13: the opening precedes the cash statement. Its truth is the statement's first balance, in value-date
            # terms (the developer, 20/10/2026): what settled between the opening and that day is inside it, and lands in the
            # opening a few days early.
            day = chain.days[0] - timedelta(days=1)
        balance = chain.balance_at(day) if chain.covers(day) else None
        source = chain.source_at(day) if balance is not None else None
        amount, reason = None, ""
        # B-52: the trades in flight on the checkpoint, already recorded on their trade date, not yet booked by the bank.
        flight_cash, flight_quantities = analysis.in_flight(segment.checkpoint)
        if balance is None:
            reason = "not_covered"
        elif chain.breaks:
            reason = "balance_chain_broken"
            self._verification_line(segment.checkpoint, segment.zone, balance + flight_cash, source)
        else:
            amount = balance + analysis.border_cash(segment) + flight_cash
        self._add(
            _truth_key(segment.checkpoint, 0, ""),
            _line("truth_cash", zone=segment.zone, reason=reason, checkpoint=segment.checkpoint, source=source.source if source else "", value=core.money(amount) if amount is not None else "", currency=CURRENCY if amount is not None else "", cash=source),
        )
        proofs = analysis.proofs(segment)
        for proof in proofs:
            quantity = core.plain(proof.quantity + flight_quantities.get(proof.row.title, ZERO)) if proof.quantity is not None and not proof.reason else ""
            self._add(_truth_key(segment.checkpoint, 1, proof.row.title), _line("truth_position", zone=segment.zone, checkpoint=segment.checkpoint, source=proof.row.source, value=quantity, proof=proof.proof_text, custody=proof.row))
        self.summary_checkpoints.append(
            {
                "as_of": segment.checkpoint.isoformat(),
                "kind": segment.kind,
                "cash": core.money(amount) if amount is not None else None,
                "positions": sum(1 for proof in proofs if not proof.reason),
                "absorbed": self._absorbed_count(segment.checkpoint),
            }
        )

    def _absorbed_count(self, checkpoint: date) -> int:
        return sum(1 for row in self.analysis.cash if row.outcome.checkpoint == checkpoint and row.amount is not None and row.value is not None)

    def _verification_line(self, day: date, zone: str, balance: Decimal, source: Optional[_CashRow]) -> None:
        self._add(
            _truth_key(day, 2, ""),
            _line("verification", zone=zone, checkpoint=day, source=source.source if source else "", value=core.money(balance), currency=CURRENCY, cash=source),
        )
        self.summary_verifications.append({"as_of": day.isoformat(), "cash": core.money(balance)})

    def _final_verification(self) -> None:
        day = self.analysis.verification_day()
        if day is None:
            return
        chain = self.analysis.chain
        self._verification_line(day, core.zone(self.analysis.timeline, day)[0], chain.balance_at(day) + self.analysis.in_flight(day)[0], chain.source_at(day))

    def _summary(self) -> Dict[str, Any]:
        analysis = self.analysis
        kinds: Counter = Counter()
        zones: Counter = Counter()
        reasons: Counter = Counter()
        for _, line in self.lines:
            kind = line[0]
            if kind in _TRUTH_KINDS:
                continue
            kinds[kind] += 1
            zones[line[1] or "none"] += 1
            if line[2]:
                reasons[line[2]] += 1
        return {
            "rows": {"custody": sum(len(rows) for rows in analysis.custody_files), "cash": sum(len(rows) for rows in analysis.cash_files)},
            "outcomes": dict(sorted(kinds.items())),
            "zones": dict(sorted(zones.items())),
            "reasons": dict(sorted(reasons.items())),
            "segments": [{"start": segment.start.isoformat(), "end": segment.end.isoformat()} for segment in analysis.timeline],
            "gaps": [{"start": gap.start.isoformat(), "end": gap.end.isoformat()} for gap in analysis.gaps()],
            "checkpoints": self.summary_checkpoints,
            "verifications": self.summary_verifications,
            "balance_chain": "broken" if analysis.chain.breaks else "ok",
            "overlap_mismatch_days": sum(len(days) for days in analysis.mismatch.values()),
        }


# =============================================================================
# PARSE OF THE COMBINED FILE
# =============================================================================

_CUSTODY_EVIDENCE = (
    ("Kauppapäivä", "custody:Kauppapäivä"),
    ("Arvopäivä", "custody:Arvopäivä"),
    ("Sijoituskohde", "custody:Sijoituskohde"),
    ("Määrä", "custody:Määrä"),
    ("Kurssi", "custody:Kurssi"),
    ("Summa", "custody:Summa"),
    ("Valuutta", "custody:H"),
    ("Toimeksiantotyyppi", "custody:Toimeksiantotyyppi"),
)
_CASH_EVIDENCE = (("Pvm", "cash:Pvm"), ("Saaja/Maksaja", "cash:Saaja/Maksaja"), ("Määrä", "cash:Määrä"), ("Saldo", "cash:Saldo"))

Row = Dict[str, str]
Line = Tuple[int, Row]

_EXCLUDED_MESSAGES = {
    "no_counterpart": "{n} riviä ilman vastinetta toisessa tiedostossa: niitä ei tuoda.",
    "ambiguous": "{n} riviä, joita ei voitu yhdistää yksiselitteisesti: niitä ei tuoda.",
    "not_yet_settled": "{n} kauppaa maksetaan tilitiedoston viimeisen päivän jälkeen: ne tulevat seuraavassa tuonnissa.",
    "outside_cash_coverage": "{n} kauppaa maksettiin ennen tilitiedoston ensimmäistä päivää: niitä ei tuoda.",
    "status": "{n} riviä ei ole toteutunut tai kirjattu, eikä niiden tilaa tunneta: niitä ei tuoda. Jos ne ovat oikeita tapahtumia, avaa issue GitHubissa, jotta tapaus voidaan käsitellä:",
    "unknown_type": "{n} riviä on tuntematonta tyyppiä: niitä ei tuoda.",
    "invalid": "{n} riviä on virheellisiä: niitä ei tuoda.",
    "superseded": "{n} riviä korvattiin uudemmalla tiedostolla, joka kattaa samat päivät.",
}
_EXCLUDED_COMMENT = "Nämä rivit eivät tule tuontiin. Jos jokin niistä pitää paikkansa, lisää se käsin."


def _evidence(title: str, comment: str, lines: Sequence[Line], columns: Sequence[Tuple[str, str]]) -> BRIMEvidence:
    return BRIMEvidence(
        title=title,
        headers=[header for header, _ in columns],
        rows=[[row.get(column, "") for _, column in columns] for _, row in lines],
        row_numbers=[number for number, _ in lines],
        comment=comment,
    )


def _row_evidence(lines: Sequence[Line], comment: str) -> List[BRIMEvidence]:
    """One table for the custody side and one for the cash side, as far as the rows have them."""
    custody = [line for line in lines if line[1].get("custody:Toimeksiantotyyppi")]
    cash = [line for line in lines if line[1].get("cash:Saaja/Maksaja")]
    tables = []
    if custody:
        tables.append(_evidence("Arvopaperitapahtumat", comment, custody, _CUSTODY_EVIDENCE))
    if cash:
        tables.append(_evidence("Tilitapahtumat", comment, cash, _CASH_EVIDENCE))
    return tables


def _read_combined(path: Path) -> List[Line]:
    with BRIMProvider._open_text(path, newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = [cell.strip().lstrip("\ufeff") for cell in next(reader, [])]
        missing = [name for name in COMBINED_HEADERS if name not in header]
        if missing:
            raise BRIMParseError(
                "Not a Danske Bank combined file: columns are missing",
                details={
                    "missing": missing,
                    "code": "danske_combined_columns_missing",
                    "context": {"missing": ", ".join(str(c) for c in missing)},
                },
            )
        positions = {name: header.index(name) for name in COMBINED_HEADERS}
        lines: List[Line] = []
        for cells in reader:
            if not any(cell.strip() for cell in cells):
                continue
            lines.append((reader.line_num, {name: cells[position] if position < len(cells) else "" for name, position in positions.items()}))
        return lines


@dataclass
class _TruthCash:
    zone: str
    amount: Optional[Decimal]
    reason: str
    evidence: List[BRIMEvidence]


class _CombinedParser:
    """Rebuilds transactions, todos, notices and truth points from the combined file."""

    def __init__(self, provider: BRIMProvider, broker_id: int):
        self.provider = provider
        self.broker_id = broker_id
        self.transactions: List[TXCreateItem] = []
        self.issues: List[BRIMValidationIssue] = []
        self.todos: List[BRIMFieldTodo] = []
        self.assets: Dict[int, BRIMExtractedAssetInfo] = {}
        self.fake_ids: Dict[str, int] = {}
        self.excluded: Dict[str, List[Line]] = defaultdict(list)
        self.deferred: List[Line] = []
        self.deposits: List[Line] = []
        self.mismatched: List[Line] = []
        self.discarded: List[Line] = []
        #: The trades whose commission was split from the sum paid (project 66, P2c): the info note lists them.
        self.split_trades: List[Line] = []
        #: The standalone taxes and withdrawals: a tax is linked to the one withdrawal of its day once every row is read.
        self.cash_taxes: List[Tuple[int, TXCreateItem]] = []
        self.cash_withdrawals: Dict[date, List[TXCreateItem]] = defaultdict(list)
        self.absorbed: Dict[date, List[BRIMAbsorbedRow]] = defaultdict(list)
        self.truth_cash: Dict[date, _TruthCash] = {}
        self.positions: Dict[date, List[BRIMTruthPosition]] = defaultdict(list)
        self.verifications: List[BRIMVerification] = []
        self.handlers: Dict[str, Callable[[int, Row], None]] = {
            "pair": self._pair,
            "standalone": self._standalone,
            "excluded": self._excluded,
            "summarized": self._nothing,
            "deferred": self._deferred,
            "truth_cash": self._truth_cash,
            "truth_position": self._truth_position,
            "verification": self._verification,
        }

    # ----------------------------------------------------------------- dispatch

    def add(self, line: int, row: Row) -> None:
        handler = self.handlers.get(row["lf_row_kind"])
        if handler is None:
            raise BRIMParseError(
                f"Line {line} of the combined file has an unknown kind",
                details={
                    "line": line,
                    "kind": row["lf_row_kind"],
                    "code": "danske_combined_line_unknown_kind",
                    "context": {"line": line, "kind": row["lf_row_kind"]},
                },
            )
        if row["lf_checkpoint"] and row["lf_row_kind"] not in _TRUTH_KINDS:
            self._absorb(line, row)
        handler(line, row)

    def _absorb(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["cash:Määrä"])
        day = _to_date(row["cash:Pvm"])
        if amount is None or day is None:
            return
        self.absorbed[date.fromisoformat(row["lf_checkpoint"])].append(BRIMAbsorbedRow(as_of=day, currency=CURRENCY, amount=amount, label=row["cash:Saaja/Maksaja"] or None))

    def _nothing(self, line: int, row: Row) -> None:
        return None

    def _fake_id(self, name: str) -> int:
        key = core.norm(name)
        if key not in self.fake_ids:
            fake_id = FAKE_ASSET_ID_BASE - len(self.fake_ids)
            self.fake_ids[key] = fake_id
            self.assets[fake_id] = BRIMExtractedAssetInfo(extracted_name=name.strip())
        return self.fake_ids[key]

    def _create(self, line: int, context: str, **fields: Any) -> Optional[TXCreateItem]:
        return self.provider._create_transaction(row_num=line, transactions=self.transactions, validation_issues=self.issues, context=context, broker_id=self.broker_id, **fields)

    @staticmethod
    def _required(line: int, *values: Any) -> None:
        if any(value is None for value in values):
            raise BRIMParseError(
                f"Line {line} of the combined file is incomplete",
                details={"line": line, "code": "danske_combined_line_incomplete", "context": {"line": line}},
            )

    # ----------------------------------------------------------------- rows

    def _pair(self, line: int, row: Row) -> None:
        quantity = _to_decimal(row["custody:Määrä"])
        amount = _to_decimal(row["cash:Määrä"])
        # B-52: the operation date, Kauppapäivä; the bank moves the cash on the value date (the cash row's Pvm), which the
        # truths account for (_Analysis.in_flight).
        day = _to_date(row["custody:Kauppapäivä"])
        self._required(line, quantity, amount, day)
        name = row["custody:Sijoituskohde"]
        label = row["cash:Saaja/Maksaja"]
        order_type = row["custody:Toimeksiantotyyppi"]
        if core.norm(order_type) == _INCOME:
            tx_type, delta = TransactionType.DIVIDEND, ZERO
        else:
            tx_type, delta = (TransactionType.BUY if quantity > 0 else TransactionType.SELL), quantity
        # Project 66, P2c (the developer's decision of 16/11): a trade whose sum paid quantity × price explains is booked at
        # quantity × price, and the difference becomes its commission, a FEE linked to it. A sum it does not explain (a
        # price in another currency) keeps today's proposal; a difference of zero has nothing to split.
        split = _trade_split(tx_type, quantity, row, amount)
        trade_amount = amount if split is None else (-split.gross if tx_type == TransactionType.BUY else split.gross)
        asset_id = self._fake_id(name)
        created = self._create(
            line,
            label,
            asset_id=asset_id,
            type=tx_type,
            date=day,
            quantity=delta,
            cash=Currency(code=CURRENCY, amount=trade_amount),
            description=f"{label} ({order_type})"[:500],
            tags=["import", HISTORY_TAG],
        )
        if created is None:
            return
        if tx_type != TransactionType.DIVIDEND and split is None:
            self.todos.append(_charges_todo(len(self.transactions) - 1, line, row, tx_type, quantity, amount))
        elif split is not None and split.charges > ZERO:
            self.provider._create_linked_charge(
                line,
                self.transactions,
                self.issues,
                created,
                context=f"Palkkio: {label}",
                broker_id=self.broker_id,
                asset_id=asset_id,
                type=TransactionType.FEE,
                date=day,
                quantity=ZERO,
                cash=Currency(code=CURRENCY, amount=-split.charges),
                description=f"Palkkio: {label} ({order_type})"[:500],
                tags=["import", HISTORY_TAG],
            )
            self.split_trades.append((line, row))
        if not core.compatible(name, _cash_label_class(label, amount)[1]):
            self.mismatched.append((line, row))

    def _standalone(self, line: int, row: Row) -> None:
        if row["custody:Toimeksiantotyyppi"]:
            self._demerger(line, row)
        else:
            self._cash_row(line, row)

    def _demerger(self, line: int, row: Row) -> None:
        quantity = _to_decimal(row["custody:Määrä"])
        day = _to_date(row["custody:Kauppapäivä"])  # B-52: the operation date (an event has both dates equal)
        self._required(line, quantity, day)
        name = row["custody:Sijoituskohde"]
        order_type = row["custody:Toimeksiantotyyppi"]
        created = self._create(
            line,
            order_type,
            asset_id=self._fake_id(name),
            type=TransactionType.ADJUSTMENT,
            date=day,
            quantity=quantity,
            description=f"{order_type}: {name}"[:500],
            tags=["import", HISTORY_TAG, "demerger"],
        )
        if created is not None:
            self.todos.append(_demerger_todo(len(self.transactions) - 1, line, row, new_line=core.norm(order_type) == _DEMERGER_NEW))

    def _cash_row(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["cash:Määrä"])
        day = _to_date(row["cash:Pvm"])
        self._required(line, amount, day)
        label = row["cash:Saaja/Maksaja"]
        klass, _ = _cash_label_class(label, amount)
        tx_type = _STANDALONE_TYPES.get(klass)
        if tx_type is None:
            raise BRIMParseError(
                f"Line {line} of the combined file is not a standalone cash row",
                details={"line": line, "code": "danske_combined_line_not_cash", "context": {"line": line}},
            )
        created = self._create(line, label, type=tx_type, date=day, cash=Currency(code=CURRENCY, amount=amount), description=label[:500], tags=["import", HISTORY_TAG])
        if created is not None and created.type == TransactionType.TAX:
            self.cash_taxes.append((line, created))
        elif created is not None and created.type == TransactionType.WITHDRAWAL:
            self.cash_withdrawals[day].append(created)
        if klass == "deposit":
            self.deposits.append((line, row))

    def _excluded(self, line: int, row: Row) -> None:
        self.excluded[row["lf_reason"] or "invalid"].append((line, row))

    def _deferred(self, line: int, row: Row) -> None:
        self.deferred.append((line, row))

    # ----------------------------------------------------------------- truth rows

    def _truth_cash(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["lf_value"]) if row["lf_value"] else None
        comment = "Pankin ilmoittama saldo päivän lopussa, ennen arvopaperitiedoston jaksoa."
        evidence = _row_evidence([(line, row)], comment) if row["cash:Saaja/Maksaja"] else []
        self.truth_cash[date.fromisoformat(row["lf_checkpoint"])] = _TruthCash(zone=row["lf_zone"], amount=amount, reason=row["lf_reason"], evidence=evidence)

    def _truth_position(self, line: int, row: Row) -> None:
        proof = row["lf_proof"]
        if proof.startswith("discarded:") or not row["lf_value"]:
            self.discarded.append((line, row))
            return
        exactness = proof.split(":", 1)[0]
        quantity = _to_decimal(row["lf_value"])
        self._required(line, quantity)
        position = BRIMTruthPosition(asset_id=self._fake_id(row["custody:Sijoituskohde"]), quantity=quantity, exactness=exactness)
        self.positions[date.fromisoformat(row["lf_checkpoint"])].append(position)

    def _verification(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["lf_value"])
        self._required(line, amount)
        comment = "Pankin ilmoittama saldo päivän lopussa: sitä verrataan LibreFolioon, mutta sen perusteella ei korjata."
        evidence = _row_evidence([(line, row)], comment) if row["cash:Saaja/Maksaja"] else []
        self.verifications.append(BRIMVerification(as_of=date.fromisoformat(row["lf_checkpoint"]), cash=[BRIMTruthCash(currency=row["lf_currency"] or CURRENCY, amount=amount)], evidence=evidence))

    # ----------------------------------------------------------------- output

    def _checkpoint(self, day: date) -> BRIMCheckpoint:
        truth = self.truth_cash[day]
        kind = "opening" if truth.zone == "before" else "gap"
        rows = self.absorbed.get(day, [])
        sums: Dict[str, Decimal] = defaultdict(lambda: ZERO)
        for item in rows:
            sums[item.currency] += item.amount
        cash = [BRIMTruthCash(currency=CURRENCY, amount=truth.amount)] if truth.amount is not None else []
        opening = [BRIMTruthCash(currency=CURRENCY, amount=truth.amount - sums[CURRENCY])] if kind == "opening" and truth.amount is not None else []
        absorbed = BRIMAbsorbed(count=len(rows), cash=[BRIMTruthCash(currency=code, amount=amount) for code, amount in sorted(sums.items())], rows=rows, opening_cash=opening)
        return BRIMCheckpoint(as_of=day, kind=kind, cash=cash, positions=self.positions.get(day, []), absorbed=absorbed, evidence=truth.evidence)

    def _link_cash_taxes(self) -> None:
        """Each tax of the account («vero osakesäästötililtä») → the one withdrawal of its day (project 66, P2c): the tax the
        bank withholds on a withdrawal from the equity savings account. With none, or several, it stays free. Linked once
        every row is read, because the statement lists the newest first and the output keeps its order."""
        for line, tax in self.cash_taxes:
            withdrawals = self.cash_withdrawals.get(tax.date, [])
            if len(withdrawals) == 1:
                self.provider._link_existing_charge(tax, withdrawals[0], self.transactions, row_num=line)

    def output(self) -> BRIMParseOutput:
        self._link_cash_taxes()
        return BRIMParseOutput(
            transactions=self.transactions,
            warnings=self._notices(),
            validation_issues=self.issues,
            field_todos=self.todos,
            extracted_assets=self.assets,
            checkpoints=[self._checkpoint(day) for day in sorted(self.truth_cash)],
            verifications=sorted(self.verifications, key=lambda item: item.as_of),
        )

    def _notices(self) -> List[BRIMNotice]:
        notices = []
        for reason in sorted(self.excluded, key=lambda item: (_EXCLUDED_ORDER.index(item) if item in _EXCLUDED_ORDER else len(_EXCLUDED_ORDER), item)):
            lines = self.excluded[reason]
            if reason in _SILENT_EXCLUSIONS:
                # Known and safe to leave out (W-B85): no notice, a log line; the rows stay in the set's accounting.
                logger.info("Danske Bank rows left out without a notice", reason=reason, count=len(lines))
                continue
            message = _EXCLUDED_MESSAGES.get(reason, "{n} riviä jätettiin pois.").format(n=len(lines))
            # A trade not settled yet is no problem: it arrives with the next import (only settled rows, N74): a note. The other
            # reasons ask the user to look.
            severity = "info" if reason == "not_yet_settled" else "warning"
            context: Dict[str, Any] = {"count": len(lines), "reason": reason}
            if reason in _REPORTED_EXCLUSIONS:
                # Unknown (W-B85): the wizard shows the link «open an issue on GitHub» under this warning.
                context["report_issue"] = True
            notices.append(BRIMNotice(severity=severity, code=f"excluded_{reason}", message=message, evidence=_row_evidence(lines, _EXCLUDED_COMMENT), context=context))
        notices.extend(self._info_notices())
        return notices

    def _info_notices(self) -> List[BRIMNotice]:
        notices = []
        if self.deferred:
            message = f"{len(self.deferred)} tilitapahtumaa on arvopaperitiedoston viimeisen päivän jälkeen: ne tulevat seuraavassa tuonnissa."
            notices.append(BRIMNotice(severity="info", code="deferred_rows", message=message, evidence=_row_evidence(self.deferred, "Näiden kauppojen arvopaperirivit ovat seuraavassa arvopaperitiedostossa."), context={"count": len(self.deferred)}))
        if self.mismatched:
            message = f"{len(self.mismatched)} yhdistetyssä kaupassa nimi ei täsmää tilitapahtuman nimeen: tarkista ne."
            comment = "Päivä, summa ja suunta täsmäävät, joten rivit yhdistettiin. Nimi on kuitenkin eri, joten tarkista, että kyse on samasta kaupasta."
            notices.append(BRIMNotice(severity="warning", code="name_mismatch", message=message, evidence=_row_evidence(self.mismatched, comment), context={"count": len(self.mismatched)}))
        if self.discarded:
            message = f"{len(self.discarded)} omistusmäärää ei voitu päätellä luotettavasti tiedostoista: niitä ei käytetä täsmäytyksessä."
            comment = "Rivi olisi kertonut omistuksen määrän, mutta lähellä on muita kauppoja tai pois jätettyjä rivejä samalla arvopaperilla."
            proofs = sorted({row["lf_proof"] for _, row in self.discarded})
            notices.append(BRIMNotice(severity="info", code="proof_discarded", message=message, evidence=_row_evidence(self.discarded, comment), context={"count": len(self.discarded), "proofs": proofs}))
        broken = sorted(day for day, truth in self.truth_cash.items() if truth.reason == "balance_chain_broken")
        if broken:
            message = "Tilitiedoston saldot eivät täsmää tapahtumien kanssa: saldoja käytetään vain vertailuun, ei korjauksiin."
            notices.append(BRIMNotice(severity="warning", code="balance_chain_broken", message=message, context={"dates": [day.isoformat() for day in broken]}))
        if self.split_trades:
            message = f"{len(self.split_trades)} kaupan summasta erotettiin palkkio omaksi kulukseen, joka on liitetty kauppaan."
            comment = "Määrä × kurssi selittää summan: kauppa kirjattiin määrä × kurssi -arvoon ja erotus palkkioksi. Kassa ei muutu."
            notices.append(BRIMNotice(severity="info", code="danske_trade_charges_split", message=message, evidence=_row_evidence(self.split_trades, comment), context={"count": len(self.split_trades)}))
        if self.deposits:
            message = f"{len(self.deposits)} hyvitystä kirjattiin talletuksiksi, koska osakesäästötilille voi tallettaa vain rahaa: tarkista ne."
            notices.append(BRIMNotice(severity="info", code="deposit_assumed", message=message, evidence=_row_evidence(self.deposits, "Maksajan nimi ei ole tunnettu tapahtumatyyppi, joten rivi on tulkittu talletukseksi."), context={"count": len(self.deposits)}))
        return notices


@dataclass(frozen=True)
class _Split:
    """A trade's sum paid as quantity × price (``gross``) and the commission inside it (``charges``, ≥ 0)."""

    gross: Decimal
    charges: Decimal


def _trade_split(tx_type: TransactionType, quantity: Decimal, row: Row, amount: Decimal) -> Optional[_Split]:
    """The split of a trade's sum paid when quantity × price explains it (project 66, P2c); ``None`` when it does not.

    The bank gives only Summa (the fee column is always 0). The commission is the difference from quantity × price when
    it is not negative and at most ``max(15 €, 1 % of the gross)``; outside that the price is not in euros and the file
    says nothing. A price of zero explains nothing. A dividend has no commission.
    """
    if tx_type == TransactionType.DIVIDEND:
        return None
    price = _to_decimal(row["custody:Kurssi"]) or ZERO
    gross = (abs(quantity) * price).quantize(CENT)
    if gross <= ZERO:
        return None
    charges = abs(amount) - gross if tx_type == TransactionType.BUY else gross - abs(amount)
    return _Split(gross=gross, charges=charges) if ZERO <= charges <= max(Decimal("15"), gross / 100) else None


def _charges_todo(tx_index: int, line: int, row: Row, tx_type: TransactionType, quantity: Decimal, amount: Decimal) -> BRIMFieldTodo:
    """A trade whose sum paid quantity × price does not explain (``_trade_split`` is ``None``): Summa includes the
    commission (the fee column is always 0), and only the trade confirmation can split it."""
    name = row["custody:Sijoituskohde"]
    # Quantity × price does not explain the sum (``_trade_split``): the price is not in euros, or it is zero. The file
    # cannot say the commission, so the todo proposes no amount (project 66, P2c).
    suggestions = [
        "Kurssi voi olla muussa valuutassa kuin euroissa, joten palkkiota ei voi laskea tiedostosta.",
        "Tarkat luvut ovat kauppavahvistuksessa: avaa tapahtuma verkkopankissa.",
    ]
    context: Dict[str, Any] = {
        "row": line,
        "cash": core.money(abs(amount)),
        "currency": CURRENCY,
        "compare_nominal": False,
        "split_hint": "trade_charges",
        "split_suggestions": suggestions,
        # What the UI's wording reads (``importWizard.brimNotice.danske_trade_charges_included``, project 66): the
        # security and the direction of the trade, so the note shows in the user's language instead of Finnish.
        "name": name,
        "type": tx_type.value,
    }
    verb = "osto" if tx_type == TransactionType.BUY else "myynti"
    comment = "Pankki ilmoittaa vain kokonaissumman: palkkiosarake on aina 0, joten palkkio sisältyy summaan. Kassa on oikein; jos haluat seurata palkkioita erikseen, jaa rivi."
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="cash",
        severity="warning",
        reason_code="danske_trade_charges_included",
        message=f"Rivi {line}: {verb} {name} — summa sisältää palkkion.",
        context=context,
        evidence=_row_evidence([(line, row)], comment),
    )


def _demerger_todo(tx_index: int, line: int, row: Row, *, new_line: bool) -> BRIMFieldTodo:
    name = row["custody:Sijoituskohde"]
    if new_line:
        comment = "Jakautuminen on verotuksessa neutraali: vanhan osakkeen hankintameno jaetaan uusille osakkeille Verohallinnon ilmoittamassa suhteessa. Tiedosto ei kerro hankintamenoa."
        return BRIMFieldTodo(
            tx_index=tx_index,
            field="cost_basis_override",
            severity="blocker",
            reason_code="demerger",
            message=f"Rivi {line}: jakautumisessa saatu {name} — anna hankintameno kappaletta kohden.",
            context={"row": line},
            evidence=_row_evidence([(line, row)], comment),
        )
    comment = "Vanha rivi poistaa koko omistuksen. LibreFolio ei siirrä sen hankintamenoa uusille riveille: anna uusien rivien hankintameno."
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="quantity",
        severity="warning",
        reason_code="demerger_old_leg",
        message=f"Rivi {line}: {name} poistuu jakautumisessa — sijoitettu pääoma ei pienene automaattisesti.",
        context={"row": line},
        evidence=_row_evidence([(line, row)], comment),
    )


# =============================================================================
# THE PLUGIN
# =============================================================================


@register_provider(BRIMProviderRegistry)
class DanskeBankBrokerProvider(BRIMProvider):
    """Danske Bank Finland equity savings account: custody XLSX + cash CSV, combined into one import."""

    @property
    def provider_code(self) -> str:
        return "broker_danske_bank"

    @property
    def provider_name(self) -> str:
        return "Danske Bank"

    @property
    def description(self) -> str:
        return "Import a Danske Bank (Finland) equity savings account: the custody transactions (XLSX) and the cash statement (CSV), uploaded together and combined into one import."

    @property
    def supported_extensions(self) -> List[str]:
        return [".xlsx", ".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://danskebank.fi/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/danske-bank/"

    @property
    def plugin_version(self) -> str:
        # 1.0.1 — excluded_not_yet_settled is an info note, no longer a warning (N74: only settled rows).
        # 1.0.2 — a reservation («Varaus») is left out without a notice; excluded_status asks for an issue (W-B85).
        # 1.1.0 — trades dated with the trade date, Kauppapäivä; truths in operation-date terms (B-52).
        # 1.2.0 — a trade whose sum quantity × price explains is booked at quantity × price with its commission as a linked FEE;
        #         the tax of a withdrawal is linked to it (project 66, P2c).
        return "1.2.0"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "danske_bank"

    @property
    def test_sample_sets(self) -> List[Dict[str, List[str]]]:
        return [
            {"custody": ["danske_bank-custody.xlsx"], "cash": ["danske_bank-cash.csv"]},
            {"custody": ["danske_bank-gap-custody-1.xlsx", "danske_bank-gap-custody-2.xlsx"], "cash": ["danske_bank-gap-cash.csv"]},
        ]

    # ----------------------------------------------------------------- report set contract

    @property
    def report_roles(self) -> List[BRIMReportRole]:
        return [
            BRIMReportRole(
                code="custody",
                required=True,
                multiple=True,
                extensions=[".xlsx"],
                description="Custody transactions (Sijoitukset → Tapahtumat), exported as Excel: trades, income and demergers, dated by trade date",
                max_history="P1Y",
            ),
            BRIMReportRole(
                code="cash",
                required=True,
                multiple=True,
                extensions=[".csv"],
                description="Cash account statement of the equity savings account, exported as CSV: every cash movement with the running balance",
                max_history="P5Y",
                must_cover="custody",
            ),
        ]

    @property
    def settlement_lag_business_days(self) -> int:
        return LAG_BUSINESS_DAYS

    @property
    def pre_checkpoint_policy(self) -> str:
        return "summarize"

    def can_parse(self, file_path: Path) -> bool:
        return _file_kind(file_path) is not None

    def detect_role(self, file_path: Path) -> Optional[str]:
        kind = _file_kind(file_path)
        return kind if kind in ("custody", "cash") else None

    def describe_member(self, file_path: Path) -> BRIMMemberSummary:
        role = self.detect_role(file_path)
        if role == "custody":
            rows = _read_custody(file_path, 1, 1)
            span = core.coverage(rows, lambda row: row.trade)
            accounts = sorted({row.account for row in rows if row.account})
            fingerprint = hashlib.sha256("\n".join(accounts).encode("utf-8")).hexdigest() if accounts else None
            coverage = [BRIMCoverage(axis="trade", start=span[0], end=span[1])] if span else []
            return BRIMMemberSummary(role=role, rows=len(rows), coverage=coverage, account_fingerprint=fingerprint)
        if role == "cash":
            rows = _read_cash(file_path, 1, 1)
            span = core.coverage(rows, lambda row: row.value)
            coverage = [BRIMCoverage(axis="value", start=span[0], end=span[1])] if span else []
            return BRIMMemberSummary(role=role, rows=len(rows), coverage=coverage)
        return BRIMMemberSummary(role=None, rows=0)

    def describe_set(self, members: Dict[str, List[Path]]) -> BRIMSetShape:
        analysis = _Analysis(members)
        segments = [DateRangeModel(start=segment.start, end=segment.end) for segment in analysis.timeline]
        return BRIMSetShape(segments=segments, gaps=analysis.gaps(), notices=analysis.set_notices())

    def combine(self, members: Dict[str, List[Path]]) -> BRIMCombinedTable:
        analysis = _Analysis(members)
        if not analysis.timeline:
            raise BRIMParseError("The custody exports have no dated rows: there is nothing to combine", details={"code": "danske_no_dated_rows"})
        return _TableBuilder(analysis).build()

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        kind = _file_kind(file_path)
        if kind in ("custody", "cash"):
            raise BRIMSetRequiredError(
                "This Danske Bank export is one file of a report set: upload the custody transactions (XLSX) and the cash statement (CSV) together, and import the set",
                missing_roles=[role.code for role in self.report_roles if role.code != kind],
            )
        if kind != "combined":
            raise BRIMParseError("Not a Danske Bank combined file", details={"code": "danske_not_combined_file"})
        parser = _CombinedParser(self, broker_id)
        for line, row in _read_combined(file_path):
            parser.add(line, row)
        return parser.output()
