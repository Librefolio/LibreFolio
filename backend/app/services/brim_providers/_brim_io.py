"""Shared IO and number/date parsing helpers for Italian-broker BRIM plugins.

This module is intentionally **not** a provider: its filename starts with ``_``,
so ``BRIMProviderRegistry.auto_discover`` skips it (see
``backend/app/services/platform/provider_registry.py``). It is imported directly by the
plugins that need it (Intesa Sanpaolo, Crédit Agricole), both of which
must read the *same* logical export from either **CSV** or **XLSX**.

Responsibilities:
- Read a tabular file (CSV or XLSX) into a uniform ``list[list[cell]]``.
  * CSV cells are always ``str``. CSV text is decoded by the base class
    (``BRIMProvider._read_text``: UTF-8, then Windows-1252, then Latin-1), so every
    plugin shares one encoding fallback and one delimiter sniffer.
  * XLSX cells keep their native openpyxl type (``str`` / ``int`` / ``float`` /
    ``datetime`` / ``None``) because different exports store numbers either as
    native floats (Intesa *lista*) or as Italian-formatted text (Intesa
    *patrimonio*, Crédit Agricole).
- Locate a header row dynamically and map header labels to column indexes, so a
  plugin never hardcodes a fixed column offset (the same logical export has the
  data starting at column A in CSV but column C in the XLSX variant).
- Read a number written as text by each broker's rules (``read_decimal``, the one
  text-to-``Decimal`` reading every plugin uses), with Italian (``1.234,56``) and
  plain/Anglo (``1867.178``) shortcuts, and multi-format dates.
- Collect the rows a plugin leaves out and turn them into the two shared notices (``RowSkips``): *known rows quietly,
  unknown rows loudly* (the plugin guide's rule 10, W-B86).

None of these helpers touch the FX subsystem or recompute any figure; they only
transcribe and normalise what the broker reported (BRIM verbatim rule).
"""

from __future__ import annotations

import csv
import re
import unicodedata
import warnings
from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal, InvalidOperation
from itertools import islice
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Mapping, Optional, Sequence, Union

from backend.app.db.models import Transaction, TransactionType
from backend.app.db.precision import round_computed_value
from backend.app.schemas.brim import BRIMEvidence, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMNotice
from backend.app.schemas.common import Currency, is_fiat_currency, iso_currency_candidates
from backend.app.schemas.transactions.type_metadata import TX_TYPE_METADATA
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.financial_math.splits import exact_split_ratio
from backend.app.services.financial_math.trade_amount import quantity_for_amount, unit_price_on_quote_axis
from backend.app.services.financial_math.valuation import compute_holding_value
from backend.app.utils.datetime_utils import from_iso_text

try:
    import openpyxl
except ImportError as exc:
    raise ImportError("openpyxl is required for XLSX broker imports — ensure it is in Pipfile [packages] and reinstall dependencies") from exc

XLSX_EXTENSIONS = {".xlsx", ".xlsm"}
CSV_EXTENSIONS = {".csv", ".txt"}

# Symbols stripped before numeric parsing.
_CURRENCY_SYMBOLS = ("€", "$", "£", "%", "'")


def is_xlsx(file_path: Path) -> bool:
    """True when the file extension denotes an Excel workbook we can read."""
    return file_path.suffix.lower() in XLSX_EXTENSIONS


# ---------------------------------------------------------------------------
# File reading (CSV or XLSX -> list[list[cell]])
# ---------------------------------------------------------------------------


def read_rows(file_path: Path, *, delimiter: Optional[str] = None) -> List[List[Any]]:
    """Read a CSV or XLSX file into a list of rows (each a list of raw cells).

    For CSV the delimiter is auto-detected when not supplied. For XLSX the first
    worksheet that contains any data is read with ``data_only=True`` (so formula
    results, not formulas, are returned).
    """
    if is_xlsx(file_path):
        return _read_xlsx_rows(file_path)
    return _read_csv_rows(file_path, delimiter=delimiter)


def read_head_rows(file_path: Path, limit: int) -> List[List[Any]]:
    """The first ``limit`` rows ``read_rows`` gives, without reading the whole file: for ``can_parse``.

    A CSV gives fewer rows when they do not fit in ``HEAD_SIZE``. An Excel file is read one row at a time, from the same
    sheet as ``read_rows``.
    """
    if is_xlsx(file_path):
        return core.xlsx_rows(file_path, limit)
    with BRIMProvider._open_head(file_path, newline="") as f:
        return [list(row) for row in islice(csv.reader(f, delimiter=detect_delimiter(file_path)), limit)]


def _read_csv_rows(file_path: Path, *, delimiter: Optional[str]) -> List[List[Any]]:
    if delimiter is None:
        delimiter = detect_delimiter(file_path)
    # newline="" keeps line endings verbatim, as the csv module requires, so a CRLF
    # inside a quoted cell survives unchanged.
    with BRIMProvider._open_text(file_path, newline="") as f:
        return [list(row) for row in csv.reader(f, delimiter=delimiter)]


def _read_xlsx_rows(file_path: Path) -> List[List[Any]]:
    with warnings.catch_warnings():
        # openpyxl emits harmless UserWarnings for some broker exports
        # (missing default style, unsupported print areas).
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(file_path, data_only=True, read_only=False)
        try:
            worksheet = _pick_worksheet(wb)
            if worksheet is None:
                return []
            return [list(row) for row in worksheet.iter_rows(values_only=True)]
        finally:
            wb.close()


def _pick_worksheet(workbook: Any) -> Any:
    """Return the first worksheet that holds at least one non-empty cell."""
    for ws in workbook.worksheets:
        for row in ws.iter_rows(values_only=True):
            if any(cell not in (None, "") for cell in row):
                return ws
    return workbook.active


def detect_delimiter(file_path: Path, lines_to_read: int = 15) -> str:
    """Sniff the CSV delimiter (``,`` / ``;`` / tab) with a safe fallback.

    Delegates to ``BRIMProvider.detect_csv_delimiter``: one implementation, one
    encoding fallback for every plugin.
    """
    return BRIMProvider.detect_csv_delimiter(file_path, lines_to_read=lines_to_read)


# ---------------------------------------------------------------------------
# Header location and column mapping
# ---------------------------------------------------------------------------


def cell_str(value: Any) -> str:
    """Stringify a raw cell for label comparison (``None`` -> empty string)."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def fold_accents(text: str) -> str:
    """``text`` lowercased and trimmed, without accents (NFKD, combining marks dropped): what a plugin's word table
    matches against (``"Dépôt "`` -> ``"depot"``)."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower().strip()


def find_header_row(
    rows: Sequence[Sequence[Any]],
    required_labels: Sequence[str],
    *,
    max_scan: Optional[int] = 60,
    exact: bool = False,
) -> Optional[int]:
    """Index of the first row containing *all* ``required_labels``, among the first ``max_scan`` rows (all with None).

    By default matching is case-insensitive substring against each stringified cell, so a header cell ``"Categoria "``
    still matches the label ``"categoria"``. With ``exact=True`` a label must be a whole cell, trimmed, case kept: a file
    whose headers hold one label inside another needs it, or a data row could pass for the header — XTB's ``"Time"``
    is inside ``"Open time"`` and ``"Type"`` inside ``"Transaction type"``.
    """
    if exact:
        wanted = {label.strip() for label in required_labels}
    else:
        req = [r.strip().lower() for r in required_labels]
    for i, row in enumerate(rows):
        if max_scan is not None and i >= max_scan:
            break
        if exact:
            if wanted <= {cell_str(c) for c in row}:
                return i
            continue
        cells = [cell_str(c).lower() for c in row]
        if all(any(r in c for c in cells) for r in req):
            return i
    return None


def label_index(header_row: Sequence[Any], *, fold_case: bool = False) -> Dict[str, int]:
    """Each non-empty header label (trimmed; lowercased with ``fold_case``) → its column. When a label appears more than
    once the **first** column wins: the one a plugin wants when, say, ``Divisa`` is repeated."""
    index: Dict[str, int] = {}
    for position, cell in enumerate(header_row):
        label = cell_str(cell)
        if fold_case:
            label = label.lower()
        if label and label not in index:
            index[label] = position
    return index


def build_col_index(header_row: Sequence[Any], mapping: Dict[str, Sequence[str]]) -> Dict[str, int]:
    """Map logical keys to column indexes using the real header labels.

    ``mapping`` is ``{logical_key: [candidate labels]}``. The first exact
    (case-insensitive) label match wins, and the first matching column is kept
    (important when a label such as ``Divisa`` appears more than once and the
    first occurrence is the one we want).
    """
    labels = label_index(header_row, fold_case=True)
    result: Dict[str, int] = {}
    for key, candidates in mapping.items():
        for cand in candidates:
            column = labels.get(cand.strip().lower())
            if column is not None:
                result[key] = column
                break
    return result


def row_get(row: Sequence[Any], col_index: Dict[str, int], key: str) -> Any:
    """Safely fetch ``row[col_index[key]]``; ``None`` when missing/out of range."""
    idx = col_index.get(key)
    if idx is None or idx >= len(row):
        return None
    return row[idx]


def is_blank_row(row: Sequence[Any]) -> bool:
    """True when every cell in the row is empty/blank."""
    return all(cell_str(c) == "" for c in row)


# ---------------------------------------------------------------------------
# Recognising a file, and the rules several plugins share
# ---------------------------------------------------------------------------


def lacks_a_cell(row: Mapping[str, Any], columns: Sequence[str]) -> bool:
    """Whether a ``csv.DictReader`` row ends before a cell of ``columns``, those the plugin reads (a «Total» line, a cut file).

    The reader gives ``None`` for a cell that is not there; an empty cell is there, and so is nothing to miss in a column the
    file does not have. A row that lacks only cells nobody reads is whole.
    """
    return any(column in row and row[column] is None for column in columns)


def unknown_currency(code: Optional[str]) -> bool:
    """Whether a cell names no currency: a code that does not exist (``ZZZ``), a name or a number in its place (``EURO``, ``978``),
    ``XXX`` («no currency»). Never stored as written nor corrected: the row is left out.

    Ask it about the code a figure is about to take, after the plugin's own default and aliases, and only when the row has that
    figure. An empty cell is not an unknown currency: what it means is each plugin's own rule.
    """
    return bool(cell_str(code)) and not is_fiat_currency(cell_str(code))


def money(code: str, amount: Decimal) -> Currency:
    """An amount in the currency a cell names. ``ValueError`` when the cell names none (``unknown_currency``): for a plugin that lists such
    a row with a notice of its own, not with ``RowSkips.invalid_currency``."""
    read = Currency(code=code, amount=amount)
    if unknown_currency(code):
        raise ValueError(f"invalid currency: '{cell_str(code).upper()}'")
    return read


def fee_is_unreadable(amount_cell: Optional[str], amount: Optional[Decimal], currency_cell: Optional[str], *, coins: bool = False) -> bool:
    """Whether the row writes a fee the plugin cannot read: an amount that is no number, or a currency that is none. Such a row is
    left out: importing it without its fee would lose money in silence. A dash alone says «no fee», as an empty cell does.

    ``coins``: the broker may take the fee in a coin, so any code that is a coin or a currency can be read.
    """
    if amount is None:
        return bool(cell_str(amount_cell).strip("-–—"))
    if not amount or not cell_str(currency_cell):
        return False
    code = read_code(currency_cell)
    return not (is_coin(code) or is_money(code)) if coins else unknown_currency(currency_cell)


def first_line_has(file_path: Path, labels: Sequence[str]) -> bool:
    """A ``.csv`` whose first line holds every one of ``labels`` (lower case, found anywhere in the line).

    ``False`` for another suffix and for a file that cannot be read.
    """
    if file_path.suffix.lower() != ".csv":
        return False
    try:
        content = BRIMProvider._read_file_head(file_path, num_lines=1)
        first_line = content.split("\n")[0].lower() if content else ""
        return all(label in first_line for label in labels)
    except Exception:
        return False


def header_has(file_path: Path, columns: Sequence[str]) -> bool:
    """A ``.csv`` whose first line, read as CSV, holds every one of ``columns`` exactly as written."""
    if file_path.suffix.lower() != ".csv":
        return False
    try:
        content = BRIMProvider._read_file_head(file_path, num_lines=1)
        first_line = content.splitlines()[0] if content else ""
        header = next(csv.reader([first_line]))
        return all(column in header for column in columns)
    except Exception:
        return False


def normalize_cash_sign(tx_type: TransactionType, amount: Optional[Decimal]) -> Optional[Decimal]:
    """``amount`` signed by the row's type: money out for a purchase, a withdrawal, a fee or a tax; in for a sale, a
    dividend, interest or a deposit. Any other type, zero and no amount stay as they are."""
    if amount is None or amount == 0:
        return amount
    if tx_type in (TransactionType.BUY, TransactionType.WITHDRAWAL, TransactionType.FEE, TransactionType.TAX):
        return -abs(amount)
    if tx_type in (TransactionType.SELL, TransactionType.DIVIDEND, TransactionType.INTEREST, TransactionType.DEPOSIT):
        return abs(amount)
    return amount


def requires_asset(tx_type: TransactionType) -> bool:
    """A purchase, a sale and a dividend are always about an asset."""
    return tx_type in (TransactionType.BUY, TransactionType.SELL, TransactionType.DIVIDEND)


def may_link_asset(tx_type: TransactionType) -> bool:
    """Interest, a fee and a tax may be about an asset, and may stand alone."""
    return tx_type in (TransactionType.INTEREST, TransactionType.FEE, TransactionType.TAX)


#: Coin tickers that are also a currency's name in ISO 4217: in a crypto report SOL is Solana, not the Peruvian sol (PEN).
_COINS_WITH_AN_ISO_CODE = frozenset({"SOL"})


def is_money(code: str) -> bool:
    """Whether a crypto report's ``code``, trimmed and in capitals, is a currency (or a metal: XAU, XAG… are ISO 4217 codes)."""
    return code not in _COINS_WITH_AN_ISO_CODE and is_fiat_currency(code)


def is_coin(code: str) -> bool:
    """Whether a crypto report's ``code``, trimmed and in capitals, is a coin: any code that is no currency.

    ``EURO``, ``978`` and ``XXX`` are neither a coin nor money: they stand for a currency without being its code, and a coin of that name
    would be an asset nobody holds. ``RowSkips.invalid_symbol`` lists their row.
    """
    return bool(code) and (code in _COINS_WITH_AN_ISO_CODE or not iso_currency_candidates(code))


def crypto_asset_id(symbol: str, asset_to_fake_id: Dict[str, int], extracted_assets: Dict[int, BRIMExtractedAssetInfo], next_fake_id: int) -> tuple[int, int]:
    """The fake asset ID of a coin, created on first sight. Returns ``(asset_id, next_fake_id)``."""
    if symbol in asset_to_fake_id:
        return asset_to_fake_id[symbol], next_fake_id

    asset_id = next_fake_id
    asset_to_fake_id[symbol] = asset_id
    extracted_assets[asset_id] = BRIMExtractedAssetInfo(
        extracted_symbol=symbol,
        extracted_isin=None,
        extracted_name=f"{symbol} (Crypto)",
    )
    return asset_id, next_fake_id - 1


# ---------------------------------------------------------------------------
# Number and date parsing
# ---------------------------------------------------------------------------


def _coerce_number(value: Any, *, comma: LoneComma, dot_groups: bool = False) -> Optional[Decimal]:  # noqa: C901 — flat type/normalization dispatch, early returns only
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return finite(value)
    if isinstance(value, (int, float)):
        try:
            return finite(Decimal(str(value)))
        except InvalidOperation:
            return None
    s = str(value).strip()
    for sym in _CURRENCY_SYMBOLS:
        s = s.replace(sym, "")
    s = s.replace("\xa0", "").replace(" ", "").strip()
    if s in ("", "-", "–", "—"):
        return None
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]
    result = read_decimal(s, comma=comma, dot_groups=dot_groups)
    if result is None:
        return None
    return -result if negative else result


def resolve_both_separators(text: str) -> str:
    """``text`` ready for ``Decimal`` when it carries both ``,`` and ``.``: the last of the two is the decimal mark.

    The other one groups thousands and is dropped, so ``1.234,56`` and ``1,234.56`` both give ``1234.56``. A text
    with one kind of mark, or none, comes back unchanged: what a lone mark means is each broker's own.
    """
    if "," not in text or "." not in text:
        return text
    if text.rfind(",") > text.rfind("."):
        return text.replace(".", "").replace(",", ".")
    return text.replace(",", "")


#: What a ``,`` means in a broker's numbers when no ``.`` stands beside it.
LoneComma = Literal["decimal", "groups", "unreadable", "decimal_up_to_two", "groups_before_three"]


def _up_to_two_decimals(text: str) -> str:
    parts = text.split(",")
    return text.replace(",", ".") if len(parts) == 2 and len(parts[1]) <= 2 else text.replace(",", "")


def _three_digits_group(text: str) -> str:
    parts = text.split(",")
    return text.replace(",", "") if len(parts) == 2 and len(parts[1]) == 3 and parts[1].isdigit() else text.replace(",", ".")


_LONE_COMMA: Dict[str, Callable[[str], str]] = {
    "decimal": lambda text: text.replace(",", "."),
    "groups": lambda text: text.replace(",", ""),
    "unreadable": lambda text: text,
    "decimal_up_to_two": _up_to_two_decimals,
    "groups_before_three": _three_digits_group,
}


def read_decimal(text: str, *, comma: LoneComma, drop: str = "", dot_groups: bool = False) -> Optional[Decimal]:
    """A number written as text, read by one broker's rules; ``None`` when it is not one, «NaN» and «Infinity» included.

    With both ``,`` and ``.`` the last one is the decimal mark, for every broker. The rest is the broker's own:
    ``drop`` holds the characters it writes around or inside a number (the inside of a regex character class,
    so ``]``, ``^``, ``-`` and ``\\`` need escaping), ``comma`` says what a lone comma means, ``dot_groups`` that a
    dot with no comma groups thousands.
    """
    cleaned = re.sub(f"[{drop}]", "", text.strip()) if drop else text.strip()
    if "," in cleaned and "." in cleaned:
        cleaned = resolve_both_separators(cleaned)
    elif "," in cleaned:
        cleaned = _LONE_COMMA[comma](cleaned)
    elif dot_groups:
        cleaned = cleaned.replace(".", "")
    try:
        return finite(Decimal(cleaned))
    except InvalidOperation:
        return None


def finite(number: Optional[Decimal]) -> Optional[Decimal]:
    """``number``, or ``None`` when it is «NaN» or infinite: ``Decimal`` reads both from a cell, and no broker writes one as an amount."""
    return number if number is not None and number.is_finite() else None


def read_code(text: Optional[str]) -> str:
    """The code of a coin or a currency, trimmed and in capitals; empty for an empty cell and for «NaN», which names nothing."""
    code = cell_str(text).upper()
    return "" if code == "NAN" else code


def cash_without_charge(cash: Decimal, charge: Decimal, file_cash: Optional[Decimal] = None) -> Optional[Decimal]:
    """The operation's own cash, when the broker's figure already has its fee or tax in it.

    ``cash`` is signed as the row moves it (money out is negative), ``charge`` is what the broker took on it, read as a
    magnitude: the result plus the charge's own row (``-charge``) is the broker's figure. A computed value, so rounded
    to what the column keeps. ``None`` when the result would be zero or change direction: that figure cannot hold the
    charge, and the row stays as the file writes it.

    ``file_cash`` is the broker's figure with its own sign, for a plugin that sets the sign of ``cash`` by the row's
    type. Money out in the file on a row that brings money in, with a charge larger than it, is a charge above what
    came in: the own cash is counted from the file's figure, and the charge's row takes the total back below zero.
    A figure the charge cannot explain changes nothing here.
    """
    figure = cash
    if file_cash is not None and file_cash < 0 < cash and abs(charge) > abs(file_cash):
        figure = file_cash
    own = round_computed_value(figure + abs(charge), Transaction, "amount")
    if own == 0 or (own > 0) != (cash > 0):
        return None
    return own


def charge_adds_up(gross: Decimal, charge: Decimal, net: Decimal) -> bool:
    """Whether the file proves the split of ``net``: its ``gross`` less its ``charge`` gives exactly it, so the two rows
    that replace ``net`` still sum to the figure the file prints (rule 11)."""
    return abs(gross) - abs(charge) == abs(net)


def to_decimal_it(value: Any) -> Optional[Decimal]:
    """Parse an Italian-formatted number: ``.`` = thousands, ``,`` = decimal.

    Accepts native ``int``/``float``/``Decimal`` unchanged and tolerates trailing
    currency symbols/spaces (``"50.683,13"`` -> ``50683.13``,
    ``"107,7662 €"`` -> ``107.7662``, ``"9.991"`` -> ``9991``). With both marks the last one is the decimal
    mark, whatever it is (``read_decimal``).
    """
    return _coerce_number(value, comma="decimal", dot_groups=True)


def to_decimal_symbols(value: str) -> Optional[Decimal]:
    """A number of a crypto exchange's CSV (Bitvavo, Crypto.com, Relai): a lone ``,`` is the decimal mark, and the
    symbols ``€ $ £`` and the spaces around the figure are dropped (``"€ 1,5"`` -> ``1.5``)."""
    return read_decimal(value, comma="decimal", drop=r"€$£\s")


def to_decimal_plain(value: Any) -> Optional[Decimal]:
    """Parse a plain/Anglo number: ``.`` = decimal, optional ``,`` thousands.

    Used for columns that use dotted decimals even in an otherwise Italian file
    (e.g. Crédit Agricole fund ``Quantità`` such as ``"1867.178"``; integer
    bond nominals such as ``"50000"`` parse unchanged). With both marks the last one is the decimal mark.
    """
    return _coerce_number(value, comma="groups")


_DATE_FORMATS = ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y", "%d.%m.%y")


def read_datetime(text: str, formats: Sequence[str]) -> Optional[datetime]:
    """``text`` read by the first of ``formats`` that takes it whole; ``None`` when none does (an empty text too).

    The text is read as it is given: what a broker writes around its dates is the plugin's to remove.
    """
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def read_date(text: str, formats: Sequence[str]) -> Optional[date_type]:
    """The day ``read_datetime`` reads in ``text``, as written there."""
    moment = read_datetime(text, formats)
    return None if moment is None else moment.date()


def read_iso_date(text: str, *, date_z: bool = False) -> Optional[date_type]:
    """The day of an ISO 8601 text, in the offset it names; ``None`` when ``fromisoformat`` does not take it.

    ``date_z`` also reads a ``Z`` after a date alone (``"2024-03-05Z"``, ``from_iso_text``), as Parqet and Relai do;
    Delta does not, and refuses that form."""
    try:
        return (from_iso_text(text) if date_z else datetime.fromisoformat(text)).date()
    except ValueError:
        return None


def to_date(value: Any, formats: Sequence[str] = _DATE_FORMATS) -> Optional[date_type]:
    """Parse a date from a native datetime/date or a string in common IT formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date_type):
        return value
    return read_date(str(value).strip(), formats)


# Bond redemption mechanics are shared across Italian-broker plugins: a bond is
# quoted per 100 of nominal and redeemed at par, whereas a fund is priced per unit.
# ``looks_like_bond`` is the single heuristic used to decide whether the maturity /
# redemption "at par + surplus-as-INTEREST" model applies (see ``model_bond_maturity``).
_BOND_KEYWORDS = ("BTP", "BOT", "CCT", "CTZ", "BUND", "OAT", "OBBLIG", "CCTEU", "BOND")


def looks_like_bond(name: Optional[str], isin: Optional[str] = None) -> bool:
    """Heuristic: does this security follow bond price conventions (quoted per 100)?

    Matches common Italian / European government-bond mnemonics in the security name
    (``BTP``, ``BOT``, ``CCT``, ``BUND`` …). ``isin`` is accepted for future refinement
    but is not required — the name keywords are sufficient for the current exports.
    """
    if name:
        upper = name.upper()
        if any(kw in upper for kw in _BOND_KEYWORDS):
            return True
    return False


@dataclass(frozen=True)
class BondMaturityModel:
    """Result of modelling a bond redeemed at maturity (``TITOLI SCADUTI`` etc.).

    A bond is always redeemed **at par** (100). Any amount the bank credits *above*
    par is a *premio fedeltà* / inflation revaluation (e.g. a BTP Italia ``FOI``
    indexation) which is reddito di capitale, and must be booked as INTEREST rather
    than folded into the sale price. Splitting keeps the SELL leg exactly at par so
    the position closes cleanly and the realised gain reflects price-vs-cost only.
    """

    nominal: Decimal
    """Face value to redeem — the magnitude of the SELL quantity (always ``>= 0``)."""
    principal_cash: Decimal
    """Cash attributable to the par redemption (``nominal`` valued at ``par``)."""
    surplus_cash: Decimal
    """Amount credited above par (``>= 0``) — to be booked as INTEREST income."""
    par_price: Decimal
    """Unit price of the SELL leg (par, e.g. 100 for a bond quoted per 100)."""
    source: str
    """``"position"`` when ``nominal`` came from the held position, ``"derived"``
    when it had to be inferred from ``ctv / price`` (the export reported quantity 0
    and no prior position was found — the caller should then attach a *verify*
    field-todo, because the SELL is the only carrier of the nominal)."""


def model_bond_maturity(
    *,
    ctv: Decimal,
    price: Optional[Decimal],
    held_qty: Optional[Decimal] = None,
    par: Decimal = Decimal(100),
) -> BondMaturityModel:
    """Model a bond redemption at maturity, splitting par principal from surplus.

    ``ctv`` is the total cash the bank credited for the redemption; ``price`` is the
    reported redemption price per ``par`` of nominal (it may embed the premio /
    revaluation, e.g. ``100.40``); ``held_qty`` is the net nominal currently held for
    the security (from prior BUY / succession / seed rows).

    Working assumption (documented per-plugin): a redeemed security is a bond quoted
    **at par (100)**, so anything credited above par is income. Rules:

    * ``held_qty > 0`` -> ``nominal = held_qty`` (exact position close),
      ``source = "position"``. This is preferred: the true nominal lives in the
      position, never in the maturity row (whose quantity is 0).
    * otherwise -> ``nominal = ctv / price * par`` (best-effort derivation),
      ``source = "derived"``. The caller should flag such a row for the user to
      verify, since the SELL is then the only carrier of the nominal.
    * ``principal_cash = nominal * par / 100`` (the par redemption value).
    * ``surplus_cash = ctv - principal_cash`` (``>= 0``). A price below par (rare)
      yields no surplus: everything stays principal so no negative income is invented.
    """
    ctv = abs(ctv)
    if held_qty is not None and held_qty > 0:
        nominal = held_qty
        source = "position"
    elif price:
        nominal = quantity_for_amount(ctv, price, int(par))
        source = "derived"
    else:
        # No position and no usable price: cannot model a split. Return a zero
        # nominal so the caller falls back to its own (verbatim) handling.
        return BondMaturityModel(nominal=Decimal(0), principal_cash=ctv, surplus_cash=Decimal(0), par_price=par, source="derived")

    nominal = nominal.quantize(Decimal("0.001"))
    principal = compute_holding_value(nominal, par, 100).quantize(Decimal("0.01"))
    surplus = ctv - principal
    if surplus < 0:
        principal = ctv
        surplus = Decimal(0)
    return BondMaturityModel(nominal=nominal, principal_cash=principal, surplus_cash=surplus, par_price=par, source=source)


# ---------------------------------------------------------------------------
# Maturity / redemption detection (drives BRIMAssetNotice on extracted assets)
# ---------------------------------------------------------------------------

MATURITY_NOTICE_KIND = "maturity_suspected"

MATURITY_REASON_CODE = "maturity_detected"
"""``BRIMAssetNotice.reason_code`` of the maturity notice: the wizard translates it, ``reason`` stays the plugin-language fallback."""
"""``BRIMAssetNotice.kind`` used when a maturity/redemption movement is detected.

Kept here (shared) so every Italian-broker plugin emits the *same* category key and the
frontend can group and label these notices consistently."""

_MATURITY_KEYWORDS = ("scadut", "scaden", "rimbors", "estinzion", "redemption", "matured", "maturity")
"""Substrings (matched case-insensitively) that flag a redeemed / matured security.

Grounded on the real Italian exports: ``TITOLI SCADUTI`` (-> ``scadut``) and
``FONDI: RIMBORSO`` (-> ``rimbors``). The English terms are for robustness/future exports."""


def looks_like_maturity(text: Optional[str]) -> bool:
    """Heuristic: does this free-text (a causale / operazione / description) imply a redemption?"""
    if not text:
        return False
    lowered = text.lower()
    return any(kw in lowered for kw in _MATURITY_KEYWORDS)


def detect_maturity_hits(transactions: Sequence[Any]) -> Dict[int, List[int]]:
    """Scan parsed transactions and group, per asset, the indexes whose description looks
    like a maturity/redemption.

    Returns ``{asset_id: [tx_index, ...]}`` (only assets with at least one hit). Decoupled
    from the schema types on purpose (uses ``getattr``) so this IO module keeps no schema
    imports. Callers turn each entry into a ``BRIMAssetNotice`` with a provider-localized reason.
    """
    hits: Dict[int, List[int]] = {}
    for idx, tx in enumerate(transactions):
        asset_id = getattr(tx, "asset_id", None)
        if asset_id is None:
            continue
        if looks_like_maturity(getattr(tx, "description", None)):
            hits.setdefault(asset_id, []).append(idx)
    return hits


# =============================================================================
# ROWS LEFT OUT — "known rows quietly, unknown rows loudly" (W-B86)
# =============================================================================

#: A row whose type, status or description the plugin does not recognise, or recognises but does not import yet.
ROWS_NOT_RECOGNIZED = "rows_not_recognized"
#: A row the plugin cannot read: a date, an amount, a currency or a required field is missing or unusable.
ROWS_UNREADABLE = "rows_unreadable"

_SKIP_DETAIL_HEADER = "Reason"
_SKIP_COMMENTS = {
    ROWS_NOT_RECOGNIZED: "The last column says what each row is, or what of it was not imported: the importer does not know it, or does not import it yet.",
    ROWS_UNREADABLE: "The last column says what could not be read on each row.",
}
_SKIP_MESSAGES = {
    ROWS_NOT_RECOGNIZED: "{n} rows were left out, or only partly imported, because the importer does not recognise them or does not import them yet. If they change your shares or cash, report them so the case can be handled.",
    ROWS_UNREADABLE: "{n} rows were left out because a value they need cannot be read. Check them and, if the file is right, report them so the case can be handled.",
}


# The managed todo of a share change that may be a stock split (W-B87): the Bulk editor answers it with a SPLIT event.
POSSIBLE_SPLIT = "possible_split"


def possible_split_todo(
    tx_index: int,
    row_number: int,
    headers: Sequence[Any],
    row: Union[Sequence[Any], Mapping[str, Any]],
    *,
    ticker: str,
    added_quantity: Decimal,
    isin: Optional[str] = None,
    held_before: Optional[Decimal] = None,
) -> BRIMFieldTodo:
    """The todo of an incoming ADJUSTMENT that a broker's multiplicative split row became.

    The shares enter without cost, which is right for a split, and wrong for a gift or a spin-off: the broker's file does not say
    which. The row stays flagged until the user links a SPLIT event (the todo is on ``asset_event_id``), which makes the cost
    follow the old shares. ``context`` gives the ticker, the shares added (a string, as the file wrote it) and the ISIN when
    the file has one; with the shares held just before the split (``held_before``, when the plugin can read them) it also gives
    the ratio they imply, exact to 15 significant digits (``exact_split_ratio``), as ``ratio`` and ``suggested_ratio`` (the same). The evidence is the source row.
    """
    names = [cell_str(header) for header in headers]
    cells = [cell_str(row.get(name)) for name in names] if isinstance(row, Mapping) else [cell_str(cell) for cell in row]
    context: Dict[str, Any] = {"ticker": ticker, "added_quantity": core.plain(added_quantity)}
    if isin:
        context["isin"] = isin
    if held_before is not None:
        ratio = exact_split_ratio(held_before, added_quantity)
        if ratio is not None:
            context.update({"held_before": core.plain(held_before), "ratio": core.plain(ratio), "suggested_ratio": core.plain(ratio)})
    evidence = BRIMEvidence(title="Source row", headers=names, rows=[cells], row_numbers=[row_number], comment="The broker reports a stock split. The new shares enter at no cost; link a SPLIT event so the cost follows the old shares.")
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="asset_event_id",
        severity="warning",
        reason_code=POSSIBLE_SPLIT,
        message=f"Line {row_number}: {ticker} may be a stock split of {core.plain(added_quantity)} new shares — link a SPLIT event.",
        context=context,
        evidence=[evidence],
    )


# The blocking todo of a REWARD whose file gives no value on receipt (project 79, STK-4a; decision S4-Q4 (a)): the row
# waits for the per-unit value the user writes. The wizard words it from ``importWizard.brimNotice.reward_value``.
REWARD_VALUE = "reward_value"


def reward_unit_value(total: Optional[Decimal], quantity: Decimal) -> Optional[Decimal]:
    """The per-unit value on receipt of a reward from the total the file states (decision S4-Q1), or None.

    ``cost_basis_override`` is per unit (rule 7): the total is divided by the units received and the quotient rounded to
    what the column keeps (``round_computed_value``, C-97 D6). A missing total or no units received → None, and the row
    gets ``reward_value_todo``; a total of 0 written in the file is a value (an airdrop of no worth), never a missing one.
    """
    if total is None or not total.is_finite() or quantity <= 0:
        return None
    return round_computed_value(unit_price_on_quote_axis(quantity, abs(total), None), Transaction, "cost_basis_override")


def reward_value_todo(tx_index: int, row_number: int, symbol: Optional[str] = None) -> BRIMFieldTodo:
    """The blocking todo of a REWARD with no value in the file: the user writes its per-unit value on receipt."""
    what = f"this {symbol} reward" if symbol else "this reward"
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="cost_basis_override",
        severity="blocker",
        reason_code=REWARD_VALUE,
        message=f"Line {row_number}: the file gives no value for {what}. Enter the value of a single unit on the day it was received, not the total, to import it.",
    )


def coded(code: str, message: str, **context: Any) -> BRIMNotice:
    """A ``warning`` that carries a stable ``code`` and the values its wording interpolates; ``message`` stays the English fallback.

    The wizard looks the wording up as ``importWizard.brimNotice.<code>`` and fills it with ``context``: one code, one set of keys,
    so a translation can name them. A plugin wraps the text it always wrote (``warnings.append(io.coded("row_invalid_date", f"Row
    {row_num}: invalid date, skipping", row=row_num))``): without a key the user reads the same text as before. Use ``row`` for a
    1-based line number, ``value`` for a cell as read, ``type`` for a transaction or row type; never the names the wizard formats as
    figures (``amount``, ``cash``, ``charges``, ``price``, ``quantity``, ``delta``), which would be read as money. Values are plain
    ``int`` (a ``bool`` stays a ``bool``) or ``str`` (a ``None`` is an empty string), so the context is JSON as it is.
    """
    plain = {key: value if isinstance(value, int) else ("" if value is None else str(value)) for key, value in context.items()}
    return BRIMNotice(severity="warning", code=code, message=message, context=plain or None)


def charge_unreadable(row: int) -> BRIMNotice:
    """The notice of a row imported with its whole amount, because the fee or the tax the amount holds cannot be read (``fee_is_unreadable``)."""
    return coded(
        "charge_unreadable",
        f"Row {row}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement",
        row=row,
    )


class RowSkips:
    """The rows a plugin leaves out for a reason it cannot call safe, grouped into the two shared notices (W-B86).

    A plugin calls ``unknown`` for a row it does not recognise (a type, a status, a description) and ``unreadable`` for a row it
    cannot read (a date, an amount, a required field), then returns ``notices()`` with its warnings. Each notice is a
    ``warning`` with the rows as evidence (the file's header, one last column naming the reason, the 1-based line numbers) and
    ``context`` ``{"count": n, "report_issue": True}``: the wizard shows «open an issue on GitHub» under it, so the users
    become the canaries of a broker whose export changes. A row the plugin knows it may drop (a blank, a header or a total
    row, a reservation, a cancelled order) is not collected here: it is dropped silently, with at most a log line.

    The two codes are shared, and so are their i18n keys (``importWizard.brimNotice.<code>`` and
    ``importWizard.brimEvidence.<code>``); the message here is the English fallback.
    """

    def __init__(self, headers: Optional[Sequence[Any]] = None) -> None:
        self._headers = [cell_str(cell) for cell in (headers or [])]
        self._rows: Dict[str, List[tuple[int, List[str], str]]] = {ROWS_NOT_RECOGNIZED: [], ROWS_UNREADABLE: []}

    def set_headers(self, headers: Optional[Sequence[Any]]) -> None:
        """Give the header row once the reader has it (a ``csv.DictReader`` knows its field names only when it starts)."""
        self._headers = [cell_str(cell) for cell in (headers or [])]

    def _cells(self, row: Union[Sequence[Any], Mapping[str, Any]]) -> List[str]:
        """The row's cells as strings; a ``csv.DictReader`` row is read in the order of the headers the helper was given."""
        if isinstance(row, Mapping):
            return [cell_str(row.get(header)) for header in self._headers]
        return [cell_str(cell) for cell in row]

    def unknown(self, row_number: int, row: Union[Sequence[Any], Mapping[str, Any]], reason: str) -> None:
        """A row the plugin does not recognise or does not import yet; ``reason`` names it (the unknown type, the status)."""
        self._rows[ROWS_NOT_RECOGNIZED].append((row_number, self._cells(row), reason))

    def unreadable(self, row_number: int, row: Union[Sequence[Any], Mapping[str, Any]], reason: str) -> None:
        """A row whose date, amount or required field cannot be read; ``reason`` names the field."""
        self._rows[ROWS_UNREADABLE].append((row_number, self._cells(row), reason))

    def invalid_currency(self, row_number: int, row: Union[Sequence[Any], Mapping[str, Any]], code: Optional[str], reason: str = "invalid currency") -> bool:
        """List the row as unreadable when ``code`` is no currency (``unknown_currency``), and say whether it did: the caller skips it."""
        if not unknown_currency(code):
            return False
        self.unreadable(row_number, row, f"{reason}: '{cell_str(code).upper()}'")
        return True

    def invalid_symbol(self, row_number: int, row: Union[Sequence[Any], Mapping[str, Any]], code: Optional[str]) -> bool:
        """``invalid_currency`` for a cell of a crypto report that holds a coin or a currency: list the row when ``code`` is neither."""
        symbol = cell_str(code).upper()
        if not symbol or is_coin(symbol) or is_money(symbol):
            return False
        self.unreadable(row_number, row, f"invalid currency: '{symbol}'")
        return True

    def __bool__(self) -> bool:
        return any(self._rows.values())

    def count(self, code: Optional[str] = None) -> int:
        """The rows collected, for one code or for both."""
        return len(self._rows[code]) if code else sum(len(rows) for rows in self._rows.values())

    def notices(self) -> List[BRIMNotice]:
        """At most two notices, one for each code that collected rows (unknown first)."""
        notices: List[BRIMNotice] = []
        for code in (ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE):
            rows = self._rows[code]
            if not rows:
                continue
            width = max([len(self._headers), *(len(cells) for _, cells, _ in rows)])
            headers = [*self._headers, *[f"#{index + 1}" for index in range(len(self._headers), width)]]
            evidence = BRIMEvidence(
                title="",
                headers=[*headers, _SKIP_DETAIL_HEADER],
                rows=[[*(cells + [""] * width)[:width], reason] for _, cells, reason in rows],
                row_numbers=[number for number, _, _ in rows],
                comment=_SKIP_COMMENTS[code],
            )
            notices.append(BRIMNotice(severity="warning", code=code, message=_SKIP_MESSAGES[code].format(n=len(rows)), evidence=[evidence], context={"count": len(rows), "report_issue": True}))
        return notices


def cash_sign_fits(tx_type: TransactionType, file_cash: Optional[Decimal], charge: Optional[Decimal] = None) -> bool:
    """Whether the broker's figure ``file_cash``, with the sign the file gives it, has the sign the cash of ``tx_type`` must have.

    The sign comes from ``TX_TYPE_METADATA[tx_type].cash_sign``: money out for a purchase, a withdrawal, a fee or a tax; in for
    a sale, a dividend, interest or a deposit. ``charge`` is what the broker took on the row, read as a magnitude, when its
    figure has the charge in it: money out on a row that brings money in, with a charge larger than it, is a charge above what
    came in, and the sign is explained (``cash_without_charge`` splits it). No figure, zero, and a type whose cash may have
    either sign always fit.

    A figure that does not fit is never turned round: the row is left out with ``RowSkips.unknown`` (decision of 15/12/2026,
    question 8), so money the file says went out never comes in.
    """
    meta = TX_TYPE_METADATA.get(tx_type)
    if file_cash is None or file_cash == 0 or meta is None or meta.cash_sign not in ("positive", "negative"):
        return True
    if meta.cash_sign == "negative":
        return file_cash < 0
    return file_cash > 0 or (charge is not None and abs(charge) > abs(file_cash))
