"""
Generic CSV Broker Report Import Plugin.

This plugin provides a flexible CSV importer with auto-detection of columns.
It uses header mapping to identify columns regardless of language or naming convention.

**Features:**
- Auto-detection of column mappings via header matching
- Support for common date formats (ISO, DD/MM/YYYY, MM/DD/YYYY, etc.)
- Mapping of transaction type keywords to TransactionType enum
- Warnings for skipped or problematic rows
- Graceful handling of missing optional columns

**Supported Columns (auto-detected via header mapping):**
- date: Transaction date (required)
- type: Transaction type (required)
- quantity: Asset quantity (optional, default 0)
- amount: Cash amount (optional)
- currency: Currency code (optional, default EUR)
- description: Transaction notes (optional)
- asset: Asset identifier (optional, for asset transactions)
- fee, tax: Costs of the row's operation (optional), each imported as a linked FEE or TAX
- ref, parent_ref: A name for an operation, and the name a FEE or TAX row points to (optional)
- link: The same text on the two FX_CONVERSION rows of one currency exchange (optional)
- tags: Tags of the row, separated by | (optional)
- cost_basis, cost_basis_currency, cost_basis_mode: The per-unit cost of an incoming ADJUSTMENT or of a REWARD (optional)
- asset_isin, asset_symbol, asset_name: The identifiers of the asset, read as written, no guessing (optional)

**Usage:**
    plugin = BRIMProviderRegistry.get_provider_instance('broker_generic_csv')
    transactions, warnings = plugin.parse(file_path, broker_id=1)
"""

from __future__ import annotations

import csv
import re
import uuid
from bisect import bisect_left
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import structlog
from pydantic import ValidationError

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMNotice, BRIMParseOutput, BRIMRefusal, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.schemas.transactions.type_metadata import charge_types
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.brim_providers._brim_io import reward_value_todo
from backend.app.services.platform.provider_registry import register_provider
from backend.app.services.plugin_settings.fields import PluginSettingField, SettingOption, SettingScope, SettingType

logger = structlog.get_logger(__name__)

# =============================================================================
# COLUMN MAPPINGS
# =============================================================================

# Maps normalized header names to standard column names
# Each list contains possible header variations (lowercase)
HEADER_MAPPINGS: Dict[str, List[str]] = {
    "date": [
        "date",
        "data",
        "settlement_date",
        "value_date",
        "trade_date",
        "fecha",
        "datum",
        "transaction_date",
        "exec_date",
    ],
    "type": [
        "type",
        "tipo",
        "transaction_type",
        "operation",
        "operazione",
        "action",
        "azione",
        "trans_type",
        "op_type",
    ],
    "quantity": [
        "quantity",
        "quantità",
        "qty",
        "shares",
        "azioni",
        "units",
        "unità",
        "amount_shares",
        "num_shares",
    ],
    "amount": [
        "amount",
        "importo",
        "value",
        "cash",
        "cash_amount",
        "total",
        "totale",
        "net_amount",
        "gross_amount",
        "price",
    ],
    "currency": ["currency", "valuta", "ccy", "curr", "currency_code", "divisa", "währung"],
    "description": [
        "description",
        "descrizione",
        "notes",
        "memo",
        "note",
        "details",
        "dettagli",
        "comment",
        "commento",
    ],
    "asset": [
        "asset",
        "symbol",
        "ticker",
        "isin",
        "asset_id",
        "instrument",
        "strumento",
        "security",
        "titolo",
        "name",
        "nome",
    ],
    # The linked charges. No synonym: a column of a file imported before is not read by chance.
    "fee": ["fee"],
    "tax": ["tax"],
    "ref": ["ref"],
    "parent_ref": ["parent_ref"],
    # The columns the other plugins pass. No synonym either: `isin`, `symbol`, `ticker` and `name` stay aliases of `asset`.
    "link": ["link"],
    "tags": ["tags"],
    "cost_basis": ["cost_basis"],
    "cost_basis_currency": ["cost_basis_currency"],
    "cost_basis_mode": ["cost_basis_mode"],
    "asset_isin": ["asset_isin"],
    "asset_symbol": ["asset_symbol"],
    "asset_name": ["asset_name"],
}

#: The cost columns of an operation row, in the order their transactions follow it.
COST_COLUMNS: Tuple[Tuple[str, TransactionType], ...] = (("fee", TransactionType.FEE), ("tax", TransactionType.TAX))

# =============================================================================
# TYPE MAPPINGS
# =============================================================================

# Maps lowercase keywords to TransactionType enum
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    # BUY
    "buy": TransactionType.BUY,
    "acquisto": TransactionType.BUY,
    "purchase": TransactionType.BUY,
    "compra": TransactionType.BUY,
    "bought": TransactionType.BUY,
    "b": TransactionType.BUY,
    # SELL
    "sell": TransactionType.SELL,
    "vendita": TransactionType.SELL,
    "sale": TransactionType.SELL,
    "vendi": TransactionType.SELL,
    "sold": TransactionType.SELL,
    "s": TransactionType.SELL,
    # DIVIDEND
    "dividend": TransactionType.DIVIDEND,
    "dividendo": TransactionType.DIVIDEND,
    "div": TransactionType.DIVIDEND,
    "dividends": TransactionType.DIVIDEND,
    # INTEREST
    "interest": TransactionType.INTEREST,
    "interesse": TransactionType.INTEREST,
    "interessi": TransactionType.INTEREST,
    "int": TransactionType.INTEREST,
    # DEPOSIT
    "deposit": TransactionType.DEPOSIT,
    "deposito": TransactionType.DEPOSIT,
    "versamento": TransactionType.DEPOSIT,
    "dep": TransactionType.DEPOSIT,
    "cash_in": TransactionType.DEPOSIT,
    # WITHDRAWAL
    "withdrawal": TransactionType.WITHDRAWAL,
    "prelievo": TransactionType.WITHDRAWAL,
    "ritiro": TransactionType.WITHDRAWAL,
    "withdraw": TransactionType.WITHDRAWAL,
    "cash_out": TransactionType.WITHDRAWAL,
    # FEE
    "fee": TransactionType.FEE,
    "commissione": TransactionType.FEE,
    "fees": TransactionType.FEE,
    "commissioni": TransactionType.FEE,
    "charge": TransactionType.FEE,
    # TAX
    "tax": TransactionType.TAX,
    "tassa": TransactionType.TAX,
    "imposta": TransactionType.TAX,
    "taxes": TransactionType.TAX,
    "withholding": TransactionType.TAX,
    # TRANSFER (requires link_uuid - rarely from CSV)
    "transfer": TransactionType.TRANSFER,
    "trasferimento": TransactionType.TRANSFER,
    "transfer_in": TransactionType.TRANSFER,
    "transfer_out": TransactionType.TRANSFER,
    # CASH_TRANSFER: a pair between two brokers like TRANSFER, known only to be refused with its message
    "cash_transfer": TransactionType.CASH_TRANSFER,
    "cash transfer": TransactionType.CASH_TRANSFER,
    "trasferimento di contanti": TransactionType.CASH_TRANSFER,
    "transfert d'espèces": TransactionType.CASH_TRANSFER,
    "transferencia de efectivo": TransactionType.CASH_TRANSFER,
    # FX_CONVERSION: two rows with the same `link`
    "fx_conversion": TransactionType.FX_CONVERSION,
    "fx conversion": TransactionType.FX_CONVERSION,
    "currency exchange": TransactionType.FX_CONVERSION,
    "cambio valuta": TransactionType.FX_CONVERSION,
    "conversion de devises": TransactionType.FX_CONVERSION,
    "cambio de divisas": TransactionType.FX_CONVERSION,
    # ADJUSTMENT
    "adjustment": TransactionType.ADJUSTMENT,
    "rettifica": TransactionType.ADJUSTMENT,
    "aggiustamento": TransactionType.ADJUSTMENT,
    "correction": TransactionType.ADJUSTMENT,
    # REWARD (project 79, STK-4a): units received in kind, its per-unit value on receipt typed in the editor (blocking todo)
    "reward": TransactionType.REWARD,
    "rewards": TransactionType.REWARD,
    "staking": TransactionType.REWARD,
    "staking reward": TransactionType.REWARD,
    "staking_reward": TransactionType.REWARD,
    "airdrop": TransactionType.REWARD,
    "premio": TransactionType.REWARD,
}

# =============================================================================
# DATE PARSING
# =============================================================================

# Date formats to try, in order of preference
DATE_FORMATS = [
    "%Y-%m-%d",  # ISO: 2025-01-03
    "%d/%m/%Y",  # European: 03/01/2025
    "%m/%d/%Y",  # US: 01/03/2025
    "%d-%m-%Y",  # European dash: 03-01-2025
    "%Y/%m/%d",  # ISO slash: 2025/01/03
    "%d.%m.%Y",  # German: 03.01.2025
    "%Y%m%d",  # Compact: 20250103
    "%d %b %Y",  # Text: 03 Jan 2025
    "%d %B %Y",  # Full text: 03 January 2025
]

#: ``date_order`` setting: how a date such as 03/04/2025 is read. ``day_first`` is the behaviour before the field existed.
DAY_FIRST = "day_first"
MONTH_FIRST = "month_first"

#: ``month_first``: for the slash, the dash and the dot the month is tried first and the day order is the fallback, so a value the
#: first cannot read (25/12/2025) is still read. ISO, compact and text dates have one reading and do not move.
MONTH_FIRST_DATE_FORMATS = [
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%m.%d.%Y",
    "%d.%m.%Y",
    "%Y%m%d",
    "%d %b %Y",
    "%d %B %Y",
]


#: The orders that name the shape of the date, FB-18: each tries its own formats first and then the whole list of the order it
#: belongs to, so a value written with a four-digit year still reads. A two-digit year is Python's ``%y``: 00-68 are 2000-2068,
#: 69-99 are 1969-1999. ``DAY_FIRST`` and ``MONTH_FIRST`` above are untouched, bit for bit.
DAY_FIRST_SHORT = "day_first_short"  # dd/mm/yy: 03/04/26 is 3 April 2026
MONTH_FIRST_SHORT = "month_first_short"  # mm/dd/yy: 03/04/26 is 4 March 2026
YEAR_FIRST_SHORT = "year_first_short"  # yy/mm/dd: 26/04/03 is 3 April 2026
YEAR_FIRST = "year_first"  # yyyy-mm-dd: 2026-04-03 is 3 April 2026


def _joined(*lists: List[str]) -> List[str]:
    """The lists joined in order, a format kept at its first place only."""
    joined: List[str] = []
    for formats in lists:
        joined.extend(fmt for fmt in formats if fmt not in joined)
    return joined


_ORDER_FORMATS = {
    MONTH_FIRST: MONTH_FIRST_DATE_FORMATS,
    DAY_FIRST_SHORT: _joined(["%Y-%m-%d", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y"], DATE_FORMATS),
    MONTH_FIRST_SHORT: _joined(["%Y-%m-%d", "%m/%d/%y", "%m-%d-%y", "%m.%d.%y"], MONTH_FIRST_DATE_FORMATS),
    YEAR_FIRST_SHORT: _joined(["%Y-%m-%d", "%y/%m/%d", "%y-%m-%d", "%y.%m.%d"], DATE_FORMATS),
    YEAR_FIRST: _joined(["%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d"], DATE_FORMATS),
}


def _date_formats(order: str) -> List[str]:
    """The formats of ``order``: ``DATE_FORMATS`` untouched for ``day_first`` (and for a value the plugin does not know)."""
    return _ORDER_FORMATS.get(order, DATE_FORMATS)


def parse_date(value: str, order: str = DAY_FIRST) -> Optional[date]:
    """
    Parse a date string using multiple format patterns.

    Args:
        value: Date string to parse
        order: ``day_first`` (default), ``month_first`` or one of the short and year-first orders (FB-18): which reading wins when more than one fits

    Returns:
        date object or None if parsing fails
    """
    return io.read_date(value.strip(), _date_formats(order))


# =============================================================================
# NUMBER PARSING
# =============================================================================


def parse_decimal(value: str) -> Optional[Decimal]:
    """
    Parse a decimal number from various formats.

    Handles:
    - Standard decimal: 123.45
    - European decimal: 123,45
    - Thousands separator: 1,234.56 or 1.234,56
    - Negative: -123.45 or (123.45)
    - Currency symbols: $123.45, €123.45

    Args:
        value: String to parse

    Returns:
        Decimal or None if parsing fails
    """
    if not value:
        return None

    # Remove whitespace and common non-numeric chars
    value = value.strip()
    value = value.replace("$", "").replace("€", "").replace("£", "")
    value = value.replace(" ", "").replace("\u00a0", "")  # Regular and non-breaking space

    # Handle parentheses as negative: (123.45) -> -123.45
    if value.startswith("(") and value.endswith(")"):
        value = "-" + value[1:-1]

    # A lone comma with exactly three digits after it groups thousands, else it is the decimal mark.
    return io.read_decimal(value, comma="groups_before_three")


# =============================================================================
# CELLS
# =============================================================================


#: A text an export of the app wrote with one apostrophe more, so that a spreadsheet does not run it as a formula
#: (``platform/series_export.py``). The events import reads it the same way (``unescapeFormulaText`` of the frontend).
_ESCAPED_FORMULA = re.compile(r"^'(?='*[=+\-@\t\r])")


def _unescaped(text: str) -> str:
    """``text`` without the one apostrophe an export puts before a formula-like text: ``'=1+1`` is ``=1+1``, ``'hello`` stays."""
    return _ESCAPED_FORMULA.sub("", text)


def _cell(row: Dict[str, str], column_map: Dict[str, str], name: str) -> str:
    """The stripped text of the column ``name`` maps to, without an export's apostrophe; ``""`` when the file has no such column."""
    column = column_map.get(name)
    return _unescaped((row.get(column) or "").strip()) if column else ""


def _cost_notice(code: str, message: str, **context: object) -> BRIMNotice:
    """A warning on a cost of the file, with the code and the values the interface words it from."""
    return BRIMNotice(severity="warning", code=code, message=message, context=context)


def _row_costs(row: Dict[str, str], column_map: Dict[str, str], tx_type: TransactionType, row_num: int, warnings: List[str | BRIMNotice]) -> List[Tuple[TransactionType, Decimal]]:
    """The costs written in the ``fee`` and ``tax`` cells of an operation row, each as money paid (negative).

    The sign in the cell is not read. A ``fee`` or ``tax`` row does not read them (the cost would count twice), and a
    cell that is not a number gives no transaction: both are said with a warning.
    """
    costs: List[Tuple[TransactionType, Decimal]] = []
    for column, cost_type in COST_COLUMNS:
        written = _cell(row, column_map, column)
        if not written:
            continue
        value = parse_decimal(written)
        if value is None or not value.is_finite():
            message = f"Row {row_num}: the {column} '{written}' is not a number, no {column} imported"
            warnings.append(_cost_notice("cost_unreadable", message, row=row_num, column=column, value=written))
        elif value and tx_type in charge_types():
            message = f"Row {row_num}: the {column} column is not read on a {tx_type.value} row"
            warnings.append(_cost_notice("cost_column_not_read", message, row=row_num, column=column))
        elif value:
            costs.append((cost_type, -abs(value)))
    return costs


# =============================================================================
# THE COLUMNS OF THE OTHER PLUGINS
# =============================================================================

#: The namespace of the ``link_uuid`` of an FX_CONVERSION pair: one ``link`` text is always the same uuid (DEGIRO does the same).
_LINK_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "librefolio:brim:broker_generic_csv:fx-pair")

#: The tags every row of the plugin carries; the ``tags`` column adds to them.
BASE_TAGS = ("import", "csv")

#: The values of the ``cost_basis_mode`` column.
COST_BASIS_MODES = ("auto", "auto-detail", "manual")

#: The types that are a pair between two brokers: refused, the notice says how to import them.
PAIR_BETWEEN_BROKERS_TYPES = (TransactionType.TRANSFER, TransactionType.CASH_TRANSFER)


class CodedRowRefusal(ValueError):
    """A row left out for a reason the wizard words in the user's language: it carries its notice, which becomes the warning."""

    def __init__(self, notice: BRIMNotice) -> None:
        super().__init__(notice.message)
        self.notice = notice


def _refusal_reason(error: Exception) -> str:
    """The reason a row the plugin cannot read is left out, as the notice's ``value``: a schema error gives its own sentences (one per error,
    without the field names and the documentation link of its ``str``), any other error its text."""
    if isinstance(error, ValidationError):
        return "; ".join(str(detail["msg"]) for detail in error.errors())
    return str(error)


def _row_tags(cell: str) -> List[str]:
    """``import`` and ``csv``, then the tags of the cell (split on ``|`` and on a comma), each once, in the order written."""
    tags = list(BASE_TAGS)
    for piece in cell.replace(",", "|").split("|"):
        tag = piece.strip()
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def _merged_asset_info(first: BRIMExtractedAssetInfo, second: BRIMExtractedAssetInfo) -> BRIMExtractedAssetInfo:
    """``first`` with each field it lacks taken from ``second``."""
    return BRIMExtractedAssetInfo(
        extracted_symbol=first.extracted_symbol or second.extracted_symbol,
        extracted_isin=first.extracted_isin or second.extracted_isin,
        extracted_name=first.extracted_name or second.extracted_name,
    )


# =============================================================================
# COST BASIS TODO
# =============================================================================


def needs_cost_basis_todo(transaction: TXCreateItem) -> bool:
    """Whether a parsed row gets the blocking «inherited cost» todo: an incoming ADJUSTMENT with no cost.

    A cost of 0 written by the user is a cost (a gift is received at 0): only a missing one asks for it (W6-5, J-64; the
    decision Q-J57-3, «0 is a true cost»). An outgoing ADJUSTMENT takes no cost (N78-1), so it never asks. A REWARD has
    its own todo, ``needs_reward_value_todo``.
    """
    if transaction.type != TransactionType.ADJUSTMENT or transaction.quantity <= 0:
        return False
    return transaction.cost_basis_override is None


def needs_reward_value_todo(transaction: TXCreateItem) -> bool:
    """Whether a parsed row gets the blocking «value on receipt» todo: a REWARD with no value (project 79, STK-4a).

    The generic CSV reads no value column, so every REWARD asks for it: the user types the value of one unit on the day it
    was received (decision S4-Q4 (a)).
    """
    return transaction.type == TransactionType.REWARD and transaction.cost_basis_override is None


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


#: How many rows with an unreadable date get a notice of their own (FB-18b): past them one notice counts the rest.
MAX_UNREADABLE_DATE_NOTICES = 20

#: The shape of each ``date_order``, in English letters, for the notice's own ``message`` (the interface translates it).
_DATE_ORDER_PATTERNS = {
    DAY_FIRST: "dd/mm/yyyy",
    MONTH_FIRST: "mm/dd/yyyy",
    DAY_FIRST_SHORT: "dd/mm/yy",
    MONTH_FIRST_SHORT: "mm/dd/yy",
    YEAR_FIRST_SHORT: "yy/mm/dd",
    YEAR_FIRST: "yyyy-mm-dd",
}


class UnreadableDateError(ValueError):
    """A row whose date cell holds text no format of the chosen ``date_order`` reads: a date that does not exist (31/02/2026) or is
    written another way. The row is left out and the parse says why (FB-18b)."""

    def __init__(self, value: str) -> None:
        super().__init__(f"Invalid date format: '{value}'")
        self.value = value


def _unreadable_date_notice(row_num: int, value: str, order: str) -> BRIMNotice:
    """The notice of one row whose date cannot be read; the interface writes it in its language from ``code`` and ``context``."""
    pattern = _DATE_ORDER_PATTERNS.get(order, _DATE_ORDER_PATTERNS[DAY_FIRST])
    return BRIMNotice(
        severity="warning",
        code="date_unreadable",
        message=(f"Row {row_num}: {value} is not a valid date in the format {pattern}. Fix the date in the file, or change the date format in the plugin settings (Settings > Plugins > Broker imports > Generic CSV > Date format), then re-parse."),
        context={"row": row_num, "value": value, "order": order},
    )


@register_provider(BRIMProviderRegistry)
class GenericCSVBrokerProvider(BRIMProvider):
    """
    Generic CSV import plugin with auto-detection of columns.

    This plugin can parse most simple CSV files exported from brokers.
    It auto-detects columns based on header names and handles common
    variations in date formats, number formats, and transaction types.

    Detection priority is 0 (lowest) - used as fallback when no broker-specific
    plugin matches the file.
    """

    # The order of day and month is the user's: each one imports files of their own country's format. The default is the
    # behaviour before the field existed, so nobody who never opened the setting sees a different date.
    settings_fields = (
        PluginSettingField(
            key="date_order",
            type=SettingType.SELECT,
            scope=SettingScope.USER,
            label="Date format",
            description="How the dates of the file are written: the order of day, month and year, with a four-digit or a two-digit year.",
            default=DAY_FIRST,
            options=(
                SettingOption(DAY_FIRST, "dd/mm/yyyy: 03/04/2025 = 3 April 2025", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.day_first"),
                SettingOption(MONTH_FIRST, "mm/dd/yyyy: 03/04/2025 = 4 March 2025", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.month_first"),
                SettingOption(DAY_FIRST_SHORT, "dd/mm/yy: 03/04/26 = 3 April 2026", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.day_first_short"),
                SettingOption(MONTH_FIRST_SHORT, "mm/dd/yy: 03/04/26 = 4 March 2026", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.month_first_short"),
                SettingOption(YEAR_FIRST_SHORT, "yy/mm/dd: 26/04/03 = 3 April 2026", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.year_first_short"),
                SettingOption(YEAR_FIRST, "yyyy-mm-dd: 2026-04-03 = 3 April 2026", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.year_first"),
            ),
            label_key="pluginSettings.brim.broker_generic_csv.label.date_order",
            description_key="pluginSettings.brim.broker_generic_csv.description.date_order",
        ),
    )

    @property
    def provider_code(self) -> str:
        return "broker_generic_csv"

    @property
    def provider_name(self) -> str:
        return "Generic CSV"

    @property
    def description(self) -> str:
        return "Import transactions from a generic CSV file. Auto-detects columns based on header names. Supports various date and number formats."

    @property
    def icon_url(self) -> str:
        return "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgd2lkdGg9IjI0IiBoZWlnaHQ9IjI0IiBmaWxsPSIjMjJjNTVlIj48cGF0aCBkPSJNMTQgMkg2YTIgMiAwIDAgMC0yIDJ2MTZhMiAyIDAgMCAwIDIgMmgxMmEyIDIgMCAwIDAgMi0yVjhsLTYtNm0xLjggMThIMTR2LTJoMS44djJtMC0zSDE0di0yaDEuOHYybTAtM0gxNFY5LjhoMS44djQuMk0xMyA5VjMuNUwxOC41IDlIMTNNNiAyMFY0aDV2N2g3djlINnoiLz48L3N2Zz4="

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        """Lowest priority - used as fallback when no specific plugin matches."""
        return 0

    @property
    def plugin_version(self) -> str:
        # 1.2.0 — linked charges: the ``fee`` / ``tax`` columns, and ``ref`` / ``parent_ref`` rows. The columns of the other plugins: ``link`` (the two rows of an
        # FX_CONVERSION), ``tags``, ``cost_basis`` / ``cost_basis_currency`` / ``cost_basis_mode``, ``asset_isin`` / ``asset_symbol`` / ``asset_name``; a TRANSFER
        # or CASH_TRANSFER row is refused with a message that says what to do. The release of 1.5.0 is this one version: it has not been published before.
        # Lane K3b-L, inside 1.2.0 (one bump per release, P5a): no plain string is left: an empty date, an empty type, an unknown type and any other
        # row it cannot read are coded notices (``generic_*``), and so is «No valid transactions found in file». Not ``RowSkips``: the user writes this file.
        # PV-X1, inside 1.2.0 too: the one apostrophe the app's own exports put before a formula-like text is taken away.
        # 1.1.0 — REWARD rows (reward, staking, airdrop…), each with a blocking «value on receipt» todo (project 79, STK-4a).
        return "1.2.0"

    def can_parse(self, file_path: Path) -> bool:
        """
        Check if this plugin can parse the file.

        True for a .csv file whose header row names both required columns, ``date`` and ``type``,
        in any of the header variations the plugin knows (``HEADER_MAPPINGS``). Any other CSV would
        only fail at parse time, so the plugin does not offer itself for it. True exactly when
        ``cannot_parse_reason`` has nothing to say.
        """
        return self.cannot_parse_reason(file_path) is None

    def cannot_parse_detail(self, file_path: Path) -> Optional[BRIMRefusal]:
        """Why ``can_parse`` refuses the file — the extension, an unreadable or empty file, or the required columns the header misses.

        Each refusal carries a code the import wizard translates (``importWizard.parseRefusal.<code>``); the codes
        ``file_unreadable``, ``no_header_row`` and ``missing_columns`` are shared with other plugins.
        """
        if file_path.suffix.lower() != ".csv":
            return BRIMRefusal(code="csv_only", message="the Generic CSV reads only .csv files", context={"plugin_code": self.provider_code})

        try:
            with self._open_head(file_path) as f:
                reader = csv.reader(f, delimiter=self.detect_csv_delimiter(file_path))
                header = next(reader, None)
        except Exception:
            return BRIMRefusal(code="file_unreadable", message="the file could not be read")
        if not header:
            return BRIMRefusal(code="no_header_row", message="the file has no header row")
        column_map = self._detect_columns(header)
        missing = [column for column in ("date", "type") if column not in column_map]
        if not missing:
            return None
        if len(missing) == 1:
            message = f"required column '{missing[0]}' not found in the CSV header"
        else:
            message = "required columns " + " and ".join(f"'{column}'" for column in missing) + " not found in the CSV header"
        return BRIMRefusal(code="missing_columns", message=message, context={"columns": ", ".join(missing), "count": len(missing)})

    def cannot_parse_reason(self, file_path: Path) -> Optional[str]:
        """The English sentence of ``cannot_parse_detail``: ``None`` exactly when ``can_parse`` accepts the file."""
        detail = self.cannot_parse_detail(file_path)
        return detail.message if detail else None

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: header validation and per-row error handling, no nested logic
        """
        Parse CSV file and return transactions, warnings, and extracted assets.

        Process:
        1. Read CSV and detect column mappings from header
        2. Validate required columns (date, type) are present
        3. Parse each row into TXCreateItem
        4. Assign fake asset IDs for asset-based transactions
        5. Collect warnings for skipped/problematic rows
        6. Return (transactions, warnings, extracted_assets)

        Asset Handling:
        - Extracts asset identifier from 'asset' column (symbol, ISIN, or name)
        - Groups transactions by asset identifier
        - Assigns consistent fake IDs (same asset = same fake ID)
        """
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        unreadable_dates = 0
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []

        # ``ref`` / ``parent_ref``: matched once every row is read (a cost may be listed before its operation).
        ref_rows: Counter[str] = Counter()  # every row of the file with that name, also one left out
        operations: Dict[str, TXCreateItem] = {}
        pointing: List[Tuple[str, TXCreateItem, int]] = []
        # The legs of the FX_CONVERSION rows by their ``link`` text, with the row they came from: a pair is exactly two.
        fx_legs: Dict[str, List[Tuple[int, TXCreateItem]]] = {}

        # Track asset identifiers to assign consistent fake IDs
        # Maps extracted identifier -> fake_asset_id
        self._asset_id_map: Dict[Any, int] = {}
        self._next_fake_id = FAKE_ASSET_ID_BASE

        # Track extracted asset info (BRIMExtractedAssetInfo objects)
        self._extracted_assets_raw: Dict[int, BRIMExtractedAssetInfo] = {}

        # Read here, never in __init__: only the parse receives the values (detection and report sets run without them)
        date_order = self.settings.get("date_order", DAY_FIRST)

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)

                # Map header columns to standard names
                column_map = self._detect_columns(reader.fieldnames or [])

                # Validate required columns
                if "date" not in column_map:
                    raise BRIMParseError(
                        "Required column 'date' not found in CSV header",
                        details={"headers": reader.fieldnames, "code": "missing_columns", "context": {"columns": "date", "count": 1}},
                    )
                if "type" not in column_map:
                    raise BRIMParseError(
                        "Required column 'type' not found in CSV header",
                        details={"headers": reader.fieldnames, "code": "missing_columns", "context": {"columns": "type", "count": 1}},
                    )

                # Parse rows
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    tx_count_before = len(transactions)
                    ref = _cell(row, column_map, "ref")
                    if ref:
                        ref_rows[ref] += 1
                    try:
                        operation = self._parse_row(
                            row=row,
                            column_map=column_map,
                            broker_id=broker_id,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            date_order=date_order,
                            warnings=warnings,
                        )
                    except CodedRowRefusal as e:
                        warnings.append(e.notice)
                        continue
                    except UnreadableDateError as e:
                        unreadable_dates += 1
                        if unreadable_dates <= MAX_UNREADABLE_DATE_NOTICES:
                            warnings.append(_unreadable_date_notice(row_num, e.value, date_order))
                        continue
                    except Exception as e:
                        # Isolation boundary of one row: whatever the row's cells make fail (a schema error on its cash, a value no
                        # reader expected) leaves this row out and the parse goes on; the reason reaches the user as the notice's value.
                        logger.warning("Generic CSV row refused", row=row_num, exc_info=e)
                        reason = _refusal_reason(e)
                        warnings.append(io.coded("generic_row_refused", f"Row {row_num}: the row cannot be read ({reason}), so it is not imported.", row=row_num, value=reason))
                        continue

                    if operation is None:
                        continue
                    if ref:
                        operations[ref] = operation
                    if operation.type == TransactionType.FX_CONVERSION:
                        fx_legs.setdefault(_cell(row, column_map, "link"), []).append((row_num, operation))
                    parent_ref = _cell(row, column_map, "parent_ref")
                    if parent_ref and operation.type in charge_types():
                        pointing.append((parent_ref, operation, row_num))

                    # Emit field_todo for incoming ADJUSTMENT rows missing cost_basis_override (an outgoing one has no
                    # value, N78-1). The row's own transaction comes first; its costs follow it.
                    if needs_reward_value_todo(operation):
                        field_todos.append(reward_value_todo(tx_count_before, row_num))
                    elif needs_cost_basis_todo(operation):
                        field_todos.append(
                            BRIMFieldTodo(
                                tx_index=tx_count_before,
                                field="cost_basis_override",
                                severity="blocker",
                                reason_code="corporate_action",
                                message="Missing inherited per-unit cost basis (WAC). Enter the cost per single unit (not the total) to import.",
                            )
                        )

        except BRIMParseError:
            raise
        except Exception as e:
            raise BRIMParseError(f"Error reading CSV file: {e!s}", details={"file": file_path.name, "code": "file_unreadable", "context": {"error": str(e)}}) from e

        self._drop_unpaired_fx_legs(fx_legs, transactions, field_todos, operations, warnings)

        # One certain operation only: a name on several rows, or on a row left out, leaves the cost free, and says so.
        for parent_ref, charge, charge_row in pointing:
            operation = operations.get(parent_ref) if ref_rows[parent_ref] == 1 else None
            if operation is None or not self._link_existing_charge(charge, operation, transactions, row_num=charge_row):
                message = f"Row {charge_row}: parent_ref '{parent_ref}' does not link this cost to an operation, it is imported on its own"
                warnings.append(_cost_notice("cost_ref_unlinked", message, row=charge_row, value=parent_ref))

        if unreadable_dates > MAX_UNREADABLE_DATE_NOTICES:
            warnings.append(
                BRIMNotice(
                    severity="warning",
                    code="date_unreadable_more",
                    message=f"{unreadable_dates - MAX_UNREADABLE_DATE_NOTICES} more rows have a date that is not valid in this format: the same fix applies.",
                    context={"n": unreadable_dates - MAX_UNREADABLE_DATE_NOTICES},
                )
            )

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        return BRIMParseOutput(
            transactions=transactions,
            warnings=warnings,
            validation_issues=validation_issues,
            field_todos=field_todos,
            extracted_assets=self._extracted_assets_raw,
        )

    @staticmethod
    def _drop_unpaired_fx_legs(
        fx_legs: Dict[str, List[Tuple[int, TXCreateItem]]],
        transactions: List[TXCreateItem],
        field_todos: List[BRIMFieldTodo],
        operations: Dict[str, TXCreateItem],
        warnings: List[str | BRIMNotice],
    ) -> None:
        """Take out the FX_CONVERSION rows of every ``link`` that does not name exactly two of them, and say so once per link.

        The count is of the legs that were created: a leg that failed validation has its own issue, and its partner is left
        alone, so it goes too. The rows that follow move up: the position of each todo is moved with them, and a ``ref`` that
        named a removed leg names nothing, so a cost that points at it stays free.
        """
        removed: List[TXCreateItem] = []
        for link, legs in fx_legs.items():
            if len(legs) == 2:
                continue
            rows = ", ".join(str(row_num) for row_num, _ in legs)
            warnings.append(
                io.coded(
                    "generic_fx_link_not_a_pair",
                    f"Rows {rows}: the link '{link}' does not name exactly two FX_CONVERSION rows, so none of them is imported. Give the same link to the two rows of one conversion.",
                    link=link,
                    count=len(legs),
                    rows=rows,
                )
            )
            removed.extend(tx for _, tx in legs)
        if not removed:
            return
        gone = {id(tx) for tx in removed}
        positions = [index for index, tx in enumerate(transactions) if id(tx) in gone]
        transactions[:] = [tx for tx in transactions if id(tx) not in gone]
        for todo in field_todos:
            todo.tx_index -= bisect_left(positions, todo.tx_index)
        for ref in [name for name, tx in operations.items() if id(tx) in gone]:
            del operations[ref]

    def _detect_columns(self, fieldnames: List[str]) -> Dict[str, str]:
        """
        Detect which CSV columns map to standard fields.

        Args:
            fieldnames: List of CSV header column names

        Returns:
            Dict mapping standard field names to CSV column names
        """
        column_map: Dict[str, str] = {}

        for csv_col in fieldnames:
            csv_col_lower = csv_col.lower().strip()

            for std_name, variations in HEADER_MAPPINGS.items():
                if std_name in column_map:
                    continue  # Already mapped

                if csv_col_lower in variations:
                    column_map[std_name] = csv_col
                    break

        return column_map

    def _parse_row(  # noqa: C901 — flat field mapping with validation raises, no nested logic
        self,
        row: Dict[str, str],
        column_map: Dict[str, str],
        broker_id: int,
        row_num: int,
        transactions: List[TXCreateItem],
        validation_issues: List[BRIMValidationIssue],
        date_order: str,
        warnings: List[str | BRIMNotice],
    ) -> Optional[TXCreateItem]:
        """
        Parse a single CSV row into a TXCreateItem.

        Args:
            row: Dict of column name -> value
            column_map: Mapping of standard names to CSV column names
            broker_id: Target broker ID
            row_num: Row number for error messages
            transactions: Parsed transactions accumulator
            validation_issues: Structured validation issues accumulator
            date_order: How the dates of the file are written
            warnings: Warnings accumulator (the cost cells that are not read)

        Returns:
            TXCreateItem or None if row should be skipped or validation fails

        Raises:
            Exception with descriptive message if row is invalid
        """

        # Helper to get value from row using mapping
        def get_val(std_name: str, default: str = "") -> str:
            csv_col = column_map.get(std_name)
            if csv_col:
                return _unescaped(row.get(csv_col, default).strip())
            return default

        # Parse date (required)
        date_str = get_val("date")
        if not date_str:
            raise CodedRowRefusal(io.coded("generic_date_empty", f"Row {row_num}: the date is empty, so the row is not imported.", row=row_num))

        tx_date = parse_date(date_str, date_order)
        if not tx_date:
            raise UnreadableDateError(date_str.strip())

        # Parse type (required)
        type_str = get_val("type")
        if not type_str:
            raise CodedRowRefusal(io.coded("generic_type_empty", f"Row {row_num}: the type is empty, so the row is not imported.", row=row_num))

        tx_type = TYPE_MAPPINGS.get(type_str.lower())
        if not tx_type:
            raise CodedRowRefusal(io.coded("generic_type_unknown", f"Row {row_num}: the type '{type_str}' is not one the Generic CSV knows, so the row is not imported.", row=row_num, value=type_str))

        # Parse quantity (optional, default 0)
        quantity = Decimal("0")
        quantity_str = get_val("quantity")
        if quantity_str:
            parsed_qty = parse_decimal(quantity_str)
            if parsed_qty is not None:
                quantity = parsed_qty

        # Parse amount and currency (optional)
        cash: Optional[Currency] = None
        amount_str = get_val("amount")
        if amount_str:
            amount = parse_decimal(amount_str)
            if amount is not None:
                currency_code = get_val("currency", "EUR")
                cash = Currency(code=currency_code.upper(), amount=amount)

        # Parse description (optional)
        description = get_val("description") or None

        # A pair between two brokers is refused below, after the asset: it is read as before. Every other row reads its link,
        # its tags and its cost basis now, so a row left out for them leaves no asset in the review.
        pair_between_brokers = tx_type in PAIR_BETWEEN_BROKERS_TYPES
        link_uuid: Optional[str] = None
        link_text = get_val("link")
        if tx_type == TransactionType.FX_CONVERSION:
            if not link_text:
                raise CodedRowRefusal(io.coded("generic_fx_link_missing", f"Row {row_num}: an FX_CONVERSION row needs a link. Write the same link on its two rows.", row=row_num))
            link_uuid = str(uuid.uuid5(_LINK_NAMESPACE, link_text))
        elif link_text and not pair_between_brokers:
            warnings.append(
                io.coded(
                    "generic_link_ignored",
                    f"Row {row_num}: the link column is read only on an FX_CONVERSION row, not on a {tx_type.value} row; it is ignored.",
                    row=row_num,
                    type=tx_type.value,
                )
            )
        tags = _row_tags(get_val("tags"))
        cost_basis: Optional[Currency] = None
        cost_basis_mode: Optional[str] = None
        if not pair_between_brokers:
            cost_basis, cost_basis_mode = self._read_cost_basis(get_val, row_num)

        # Parse asset identifier (optional)
        # This could be a symbol, ISIN, or name
        asset_identifier = get_val("asset")
        direct_asset = self._direct_asset_info(get_val("asset_isin"), get_val("asset_symbol"), get_val("asset_name"))

        # Determine if this transaction type requires an asset
        asset_required_types = {
            TransactionType.BUY,
            TransactionType.SELL,
            TransactionType.DIVIDEND,
            TransactionType.TRANSFER,
            TransactionType.ADJUSTMENT,
            TransactionType.REWARD,
        }

        # Assign fake asset ID if asset info is present OR if type requires asset
        asset_id: Optional[int] = None

        # If no asset identifier but type requires asset, use row-based placeholder
        # This allows user to manually map the asset in the UI
        if not asset_identifier and direct_asset is None and tx_type in asset_required_types:
            asset_identifier = f"UNKNOWN_ROW_{row_num}"

        if direct_asset is not None:
            asset_id = self._direct_asset_id(direct_asset, asset_identifier)
        elif asset_identifier:
            # Check if we've seen this asset before
            if asset_identifier in self._asset_id_map:
                asset_id = self._asset_id_map[asset_identifier]
            else:
                # Assign new fake ID
                asset_id = self._next_fake_id
                self._asset_id_map[asset_identifier] = asset_id
                self._next_fake_id -= 1

                # Store extracted asset info for later candidate search
                extracted_info = self._classify_asset_identifier(asset_identifier)
                self._extracted_assets_raw[asset_id] = extracted_info

        # A TRANSFER or a CASH_TRANSFER is a pair between two brokers, and one file is one broker: the user imports its two
        # sides as single rows, one in each broker, and links them afterwards.
        if pair_between_brokers:
            raise CodedRowRefusal(
                io.coded(
                    "generic_pair_between_brokers",
                    f"Row {row_num}: a {tx_type.value} is a pair between two brokers, which the Generic CSV does not read. Import it as two single rows (ADJUSTMENT, or WITHDRAWAL and DEPOSIT), one in each broker, and link them afterwards with the suggestions of the bulk transactions.",
                    row=row_num,
                    type=tx_type.value,
                )
            )

        costs = _row_costs(row, column_map, tx_type, row_num, warnings)
        paid = [(cost_type, Currency(code=get_val("currency", "EUR").upper(), amount=value)) for cost_type, value in costs]

        # Build transaction - parent handles validation issues:
        # - Asset-required types now always have a fake_id assigned
        # - TRANSFER/FX_CONVERSION are rejected above (require link_uuid)
        operation = self._create_transaction(
            row_num=row_num,
            transactions=transactions,
            validation_issues=validation_issues,
            context=description or type_str,
            broker_id=broker_id,
            asset_id=asset_id,
            type=tx_type,
            date=tx_date,
            quantity=quantity,
            cash=cash,
            link_uuid=link_uuid,
            description=description,
            tags=tags,
            cost_basis_override=cost_basis,
            cost_basis_mode=cost_basis_mode,
        )
        # The costs of the operation, linked to it (created free when it was refused or cannot have charges).
        for cost_type, cost in paid:
            self._create_charge_of(
                operation,
                row_num,
                transactions,
                validation_issues,
                context=description or type_str,
                broker_id=broker_id,
                asset_id=asset_id,
                type=cost_type,
                date=tx_date,
                quantity=Decimal("0"),
                cash=cost,
                link_uuid=None,
                description=description,
                tags=tags,
            )
        return operation

    @staticmethod
    def _read_cost_basis(get_val, row_num: int) -> Tuple[Optional[Currency], Optional[str]]:
        """The per-unit cost basis of the row and its mode: the ``cost_basis``, ``cost_basis_currency`` and ``cost_basis_mode`` cells.

        The currency is the cell's, else the row's own (``EUR`` without a currency column). A cost of 0 is a cost: only an empty
        cell means none. A cell that is not a number, or a mode that is not one of ``COST_BASIS_MODES``, leaves the row out.
        """
        mode_text = get_val("cost_basis_mode")
        mode = mode_text.lower() or None
        if mode is not None and mode not in COST_BASIS_MODES:
            raise CodedRowRefusal(
                io.coded(
                    "generic_cost_basis_mode_unknown",
                    f"Row {row_num}: the cost_basis_mode '{mode_text}' is not auto, auto-detail or manual, so the row is not imported.",
                    row=row_num,
                    value=mode_text,
                )
            )
        cost_text = get_val("cost_basis")
        if not cost_text:
            return None, mode
        amount = parse_decimal(cost_text)
        if amount is None or not amount.is_finite():
            raise CodedRowRefusal(
                io.coded(
                    "generic_cost_basis_unreadable",
                    f"Row {row_num}: the cost_basis '{cost_text}' is not a number, so the row is not imported.",
                    row=row_num,
                    value=cost_text,
                )
            )
        code = (get_val("cost_basis_currency") or get_val("currency", "EUR")).upper()
        return Currency(code=code, amount=amount), mode

    @staticmethod
    def _direct_asset_info(isin: str, symbol: str, name: str) -> Optional[BRIMExtractedAssetInfo]:
        """The identifiers the ``asset_isin``, ``asset_symbol`` and ``asset_name`` cells give, as written (ISIN and symbol in capitals); ``None`` when all three are empty."""
        if not (isin or symbol or name):
            return None
        return BRIMExtractedAssetInfo(extracted_isin=isin.upper() or None, extracted_symbol=symbol.upper() or None, extracted_name=name or None)

    def _direct_asset_id(self, direct: BRIMExtractedAssetInfo, asset_text: str) -> int:
        """The fake id of an asset named by the direct columns: the same ISIN, else the same symbol, else the same name is one asset.

        The ``asset`` cell of the row, guessed as ever, fills the fields the direct columns leave empty. A later row of the same
        asset fills the fields still empty in what was stored; it never changes one.
        """
        if direct.extracted_isin:
            key: Tuple[str, str] = ("isin", direct.extracted_isin)
        elif direct.extracted_symbol:
            key = ("symbol", direct.extracted_symbol)
        else:
            key = ("name", direct.extracted_name or "")
        info = _merged_asset_info(direct, self._classify_asset_identifier(asset_text)) if asset_text else direct
        asset_id = self._asset_id_map.get(key)
        if asset_id is None:
            asset_id = self._next_fake_id
            self._asset_id_map[key] = asset_id
            self._next_fake_id -= 1
            self._extracted_assets_raw[asset_id] = info
        else:
            self._extracted_assets_raw[asset_id] = _merged_asset_info(self._extracted_assets_raw[asset_id], info)
        return asset_id

    def _classify_asset_identifier(self, identifier: str) -> BRIMExtractedAssetInfo:
        """
        Try to classify what type of identifier we have.

        ISIN format: 2 letters + 9 alphanumeric + 1 check digit (12 chars total)
        Symbol: Usually 1-5 uppercase letters
        Otherwise: Treat as name

        Returns BRIMExtractedAssetInfo with extracted_symbol, extracted_isin, extracted_name
        """
        identifier = identifier.strip()

        # Check if it looks like an ISIN
        if len(identifier) == 12 and identifier[:2].isalpha() and identifier[2:].isalnum():
            return BRIMExtractedAssetInfo(extracted_symbol=None, extracted_isin=identifier.upper(), extracted_name=None)

        # Check if it looks like a ticker symbol (1-6 chars, alphanumeric with dots/dashes)
        if 1 <= len(identifier) <= 6 and identifier.replace(".", "").replace("-", "").isalnum():
            return BRIMExtractedAssetInfo(extracted_symbol=identifier.upper(), extracted_isin=None, extracted_name=None)

        # Otherwise treat as name
        return BRIMExtractedAssetInfo(extracted_symbol=None, extracted_isin=None, extracted_name=identifier)

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/generic-csv/"
