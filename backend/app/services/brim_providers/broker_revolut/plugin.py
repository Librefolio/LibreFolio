"""
Revolut Broker Report Import Plugin.

This plugin parses CSV exports from Revolut Trading / Crypto, and Revolut X's account statement, which has the columns
of the Crypto export.

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- ISO datetime format with timezone (YYYY-MM-DDTHH:MM:SS.ffffffZ)
- Multi-currency support (USD, EUR, GBP)
- Amount includes currency symbol ($, €, £)

**Supported Transaction Types:**
- BUY - MARKET / BUY - LIMIT → BUY
- SELL - MARKET / SELL - LIMIT → SELL
- DIVIDEND → DIVIDEND
- CASH TOP-UP → DEPOSIT
- CASH WITHDRAWAL → WITHDRAWAL
- CUSTODY FEE → FEE

**Invest columns:**
- Date: ISO timestamp
- Ticker: Asset symbol
- Type: Transaction type
- Quantity: Number of shares
- Price per share: Unit price
- Total Amount: Total value (with currency symbol)
- Currency: Currency code

**Crypto columns:**
- Symbol: Crypto symbol
- Type: Transaction type
- Quantity: Crypto quantity
- Price: Unit price with currency
- Value: Cash value with currency
- Fees: Fee with currency
- Date: Human-readable timestamp, in the user's local time: «May 5, 2020, 10:10:57 PM» (Revolut's app) or
  «22 Nov 2026, 01:12:50» (Revolut X, 24-hour). The file names no time zone: each row takes the day written there, never
  converted; a row within two hours of midnight is listed in an info note (another zone may put it on another day).

**Crypto types:** Buy → BUY, Sell → SELL, Staking reward → REWARD (units received, no cash: the file gives no value, so
the row asks for it, as Bitvavo's), Stake and Unstake → left out with an info note (coins moved into or out of staking
stay the user's: no effect on the lots). Any other type (Send, Receive…) is listed as unsupported.
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMEvidence, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

# =============================================================================
# CONSTANTS
# =============================================================================

COL_DATE = "Date"
COL_TICKER = "Ticker"
COL_TYPE = "Type"
COL_QUANTITY = "Quantity"
COL_TOTAL = "Total Amount"
COL_CURRENCY = "Currency"

#: The columns of an Invest row the plugin reads: a row that ends before one of them cannot be read.
INVEST_READ_COLUMNS = (COL_DATE, COL_TICKER, COL_TYPE, COL_QUANTITY, COL_TOTAL, COL_CURRENCY)

COL_SYMBOL = "Symbol"
COL_PRICE = "Price"
COL_VALUE = "Value"
COL_FEES = "Fees"

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy - market": TransactionType.BUY,
    "buy - limit": TransactionType.BUY,
    "sell - market": TransactionType.SELL,
    "sell - limit": TransactionType.SELL,
    "dividend": TransactionType.DIVIDEND,
    "cash top-up": TransactionType.DEPOSIT,
    "cash withdrawal": TransactionType.WITHDRAWAL,
    "custody fee": TransactionType.FEE,
}

# Types left out quietly: no economic effect (W-B86: a log line only).
SKIP_TYPES = [
    "transfer",
]

# A multiplicative stock split: ``Quantity`` is the number of shares ADDED (the sample's TSLA 3 for 1: 0.0822 held, 0.1643 added,
# 0.2465 after). It enters as an incoming ADJUSTMENT at no cost, flagged ``possible_split`` for the Bulk editor (W-B87). A split
# with no readable positive quantity (a reverse split, if the file ever has one) is not imported: it is listed.
SPLIT_TYPE = "stock split"

CRYPTO_TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy": TransactionType.BUY,
    "sell": TransactionType.SELL,
    # Units received, no cash (Revolut X, #90): the value on receipt is asked for, never invented
    "staking reward": TransactionType.REWARD,
}

# Coins moved into or out of staking: they stay the user's, so no lot changes. Left out, listed in one info note.
CRYPTO_STAKING_MOVES = frozenset({"stake", "unstake"})

# The info notes of the crypto layout (their wording in the four languages: importWizard.brimNotice.<code>)
STAKING_MOVES_CODE = "revolut_staking_moves"
STAKING_MOVES_MESSAGE = "Stake or Unstake rows not imported: {n}. Coins moved into or out of staking stay yours, so your holdings do not change. The staking rewards are imported on their own rows."
STAKING_MOVES_COMMENT = "Stake and Unstake move coins into and out of staking: no coin is bought, sold or received."
LOCAL_TIME_CODE = "revolut_local_time"
LOCAL_TIME_MESSAGE = "Rows dated within two hours of midnight: {n}. Revolut writes the time in your local time zone without naming it, and LibreFolio uses the day written in the file: if your Revolut account is set to another time zone, check them."
LOCAL_TIME_COMMENT = "In another time zone these rows could fall on the day before or after."
# A row is listed in the local-time note when its time is this close to midnight
_NEAR_MIDNIGHT_HOURS = 2

CURRENCY_SYMBOLS = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
}


def _parse_revolut_datetime(value: str) -> Optional[date_type]:
    """Parse Revolut ISO datetime format."""
    # Remove timezone Z and truncate microseconds
    value = value.strip().replace("Z", "")
    if "." in value:
        value = value[:26]  # Keep up to 6 decimal places
    return io.read_date(value, ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"))


def _parse_revolut_amount(value: str) -> Tuple[Optional[Decimal], Optional[str]]:
    """
    Parse Revolut amount with currency symbol.

    Handles both positive and negative values:
      $30.93, -$30.93, €30, -€30, £30, -£30

    Returns: (amount, currency_code); the code is None without a symbol (never guessed)
    """
    value = value.strip()
    if not value:
        return None, None

    # Extract optional leading minus
    negative = value.startswith("-")
    if negative:
        value = value[1:]

    # Detect currency from symbol
    currency: Optional[str] = None
    if value.startswith("$"):
        currency = "USD"
        value = value[1:]
    elif value.startswith("€"):
        currency = "EUR"
        value = value[1:]
    elif value.startswith("£"):
        currency = "GBP"
        value = value[1:]

    result = io.read_decimal(value, comma="decimal")
    if result is None:
        return None, currency
    return (-result if negative else result), currency


def _parse_revolut_quantity(value: str) -> Optional[Decimal]:
    """Parse Revolut quantity (may use comma as decimal)."""
    value = value.strip()
    if not value:
        return None

    return io.read_decimal(value, comma="decimal")


_CRYPTO_DATETIME_FORMATS = (
    # Revolut's app: US, 12-hour
    "%b %d, %Y, %I:%M:%S %p",
    "%B %d, %Y, %I:%M:%S %p",
    # Revolut X: day first, 24-hour («22 Nov 2026, 01:12:50»)
    "%d %b %Y, %H:%M:%S",
    "%d %B %Y, %H:%M:%S",
)


def _parse_revolut_crypto_moment(value: str) -> Optional[datetime]:
    """The local date and time of a crypto row, as written (no time zone: the file names none); None when unreadable."""
    value = " ".join(value.strip().strip('"').split())
    if not value:
        return None
    value = value.replace("Sept ", "Sep ")  # the British abbreviation, which strptime does not know
    return io.read_datetime(value, _CRYPTO_DATETIME_FORMATS)


def _parse_revolut_crypto_datetime(value: str) -> Optional[date_type]:
    """The day of a crypto row, as written in the file."""
    moment = _parse_revolut_crypto_moment(value)
    return moment.date() if moment else None


def _near_midnight(moment: datetime) -> bool:
    """Whether another time zone could put this local time on another day (within two hours of midnight)."""
    return moment.hour < _NEAR_MIDNIGHT_HOURS or moment.hour >= 24 - _NEAR_MIDNIGHT_HOURS


def _parse_revolut_money_with_currency(value: str) -> Tuple[Optional[Decimal], Optional[str]]:
    """Parse crypto money values like '89,162.28 SEK', '€10.00', '$10.00'."""
    value = value.strip().strip('"').replace("\u00a0", " ")
    if not value:
        return None, None

    negative = value.startswith("-")
    if negative:
        value = value[1:].strip()

    currency: Optional[str] = None
    for symbol, code in CURRENCY_SYMBOLS.items():
        if value.startswith(symbol):
            currency = code
            value = value[len(symbol) :].strip()
            break

    parts = value.rsplit(" ", 1)
    if len(parts) == 2 and len(parts[1]) == 3 and parts[1].isalpha():
        currency = parts[1].upper()
        value = parts[0].strip()

    amount = io.read_decimal(value, comma="decimal")
    if amount is None:
        return None, currency
    return (-amount if negative else amount), currency


def _header_set(fieldnames: Optional[List[str]]) -> set[str]:
    """Normalise CSV headers for variant detection."""
    return {field.strip().lower() for field in (fieldnames or [])}


def _is_invest_header(fieldnames: Optional[List[str]]) -> bool:
    headers = _header_set(fieldnames)
    return {"date", "ticker", "type", "quantity", "price per share", "total amount", "fx rate"}.issubset(headers)


def _is_crypto_header(fieldnames: Optional[List[str]]) -> bool:
    headers = _header_set(fieldnames)
    return {"symbol", "type", "quantity", "price", "value", "fees", "date"}.issubset(headers)


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


def _info_note(code: str, message: str, comment: str, header: List[str], rows: List[Tuple[int, List[str]]]) -> BRIMNotice:
    """An info note of the crypto layout, with its rows as evidence (an empty title: the wizard gives its own)."""
    evidence = BRIMEvidence(title="", headers=list(header), rows=[cells for _, cells in rows], row_numbers=[line for line, _ in rows], comment=comment)
    return BRIMNotice(severity="info", code=code, message=message.format(n=len(rows)), evidence=[evidence], context={"count": len(rows)})


def _most_frequent_currency(rows: List[Dict[str, str]]) -> Optional[str]:
    """The currency most rows of the file name in their ``Currency`` column, None when none does."""
    counts: Dict[str, int] = {}
    for row in rows:
        code = (row.get(COL_CURRENCY) or "").strip().upper()
        if len(code) == 3 and code.isalpha() and not io.unknown_currency(code):
            counts[code] = counts.get(code, 0) + 1
    return max(counts, key=lambda code: counts[code]) if counts else None


@register_provider(BRIMProviderRegistry)
class RevolutBrokerProvider(BRIMProvider):
    """Revolut Trading CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_revolut"

    @property
    def provider_name(self) -> str:
        return "Revolut"

    @property
    def description(self) -> str:
        return "Import transactions from Revolut CSV exports. Supports investments, crypto, dividends, and cash movements."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> str:
        return "https://assets.revolut.com/assets/favicons/favicon-32x32.png"

    @property
    def plugin_version(self) -> str:
        # 1.3.0 — a stock split in an Invest file becomes an incoming ADJUSTMENT at no cost, flagged ``possible_split`` (W-B87).
        # 1.2.0 — a stock split in an Invest file is listed in a notice with the link to open an issue (W-B87).
        # 1.4.0 — project 66, P4: a fee or a tax is linked to the booking of its own row.
        # 1.5.0 — Revolut X (#90): its day-first 24-hour dates, «Staking reward» as a REWARD that asks for its value, «Stake» and
        #   «Unstake» left out with an info note, rows near midnight listed in an info note (the file's time zone is unknown).
        # 1.5.1 — every row it leaves out (Invest and Crypto) is in the shared notices (``RowSkips``) with the link to open an issue;
        #   «no valid transactions» carries a code. Replaces D-W85-4's plain strings (D4, 15/12/2026).
        # 1.5.1, also — a crypto row whose fee or tax cannot be read is left out whole, no longer imported without it.
        # 1.5.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        # 1.5.1, also — an Invest row cut short is listed, no longer the reason the whole file is refused; a row whose amount has no
        #   currency, neither in its column nor as a symbol, is listed too, no longer imported in dollars.
        return "1.5.1"

    def can_parse(self, file_path: Path) -> bool:
        """Detect Revolut invest or crypto format by checking distinctive headers."""
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=3)
            first_line = content.split("\n")[0] if content else ""
            header = next(csv.reader([first_line]))

            # Revolut specific columns - must NOT have Freetrade-specific columns
            first_line_lower = first_line.lower()
            if "stamp duty" in first_line_lower or "title" in first_line_lower:
                return False

            return _is_invest_header(header) or _is_crypto_header(header)

        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        """Parse Revolut CSV export file."""
        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                if _is_invest_header(reader.fieldnames):
                    return self._parse_invest(reader, broker_id)
                if _is_crypto_header(reader.fieldnames):
                    return self._parse_crypto(reader, broker_id)
                raise BRIMParseError("Unsupported Revolut CSV header", details={"code": "header_mismatch"})

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except BRIMParseError:
            raise
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

    def _parse_invest(self, reader: csv.DictReader, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Revolut Invest rows."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        skips = io.RowSkips(reader.fieldnames)
        field_todos: List[BRIMFieldTodo] = []
        quiet = 0
        numbered_rows = [(reader.line_num, row) for row in reader]  # the file's line: DictReader skips blank lines, a counter would drift
        file_currency = _most_frequent_currency([row for _, row in numbered_rows])
        held: Dict[str, Decimal] = {}  # shares per ticker, from the rows above: what a split row multiplies

        for row_num, row in numbered_rows:
            if io.lacks_a_cell(row, INVEST_READ_COLUMNS):
                skips.unreadable(row_num, row, "insufficient columns")
                continue
            tx_type_raw = row.get(COL_TYPE, "").strip().lower()
            if not tx_type_raw:
                continue

            is_split = SPLIT_TYPE in tx_type_raw
            split_quantity = _parse_revolut_quantity(row.get(COL_QUANTITY, "")) if is_split else None
            if is_split and (split_quantity is None or split_quantity <= 0 or not row.get(COL_TICKER, "").strip()):
                skips.unknown(row_num, row, f"not imported yet: {tx_type_raw}")
                continue

            if any(skip in tx_type_raw for skip in SKIP_TYPES):
                quiet += 1
                continue

            tx_type = TransactionType.ADJUSTMENT if is_split else None
            for pattern, mapped_type in TYPE_MAPPINGS.items():
                if tx_type is None and pattern in tx_type_raw:
                    tx_type = mapped_type
                    break

            if tx_type is None:
                skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                continue

            tx_date = _parse_revolut_datetime(row.get(COL_DATE, ""))
            if not tx_date:
                skips.unreadable(row_num, row, "invalid date")
                continue

            ticker = row.get(COL_TICKER, "").strip()

            amount, amount_currency = _parse_revolut_amount(row.get(COL_TOTAL, ""))
            row_currency = row.get(COL_CURRENCY, "").strip().upper()
            currency = row_currency or amount_currency
            # A split's zero cost needs a currency but no rate: the row's own, else the file's usual one, else the symbol's.
            cost_currency = row_currency or file_currency or currency
            if is_split or amount:
                needed = cost_currency if is_split else currency
                if not needed:
                    skips.unreadable(row_num, row, "missing currency")
                    continue
                if skips.invalid_currency(row_num, row, needed):
                    continue

            asset_id = None
            asset_required = tx_type in [
                TransactionType.BUY,
                TransactionType.SELL,
                TransactionType.DIVIDEND,
                TransactionType.ADJUSTMENT,
            ]
            asset_optional = tx_type in [TransactionType.FEE, TransactionType.TAX]

            if asset_required or (asset_optional and ticker):
                if not ticker:
                    skips.unreadable(row_num, row, f"{tx_type.value} requires asset")
                    continue

                if ticker in asset_to_fake_id:
                    asset_id = asset_to_fake_id[ticker]
                else:
                    asset_id = next_fake_id
                    asset_to_fake_id[ticker] = asset_id

                    extracted_assets[asset_id] = {
                        "extracted_symbol": ticker,
                        "extracted_isin": None,
                        "extracted_name": None,
                    }

                    next_fake_id -= 1

            quantity = _parse_revolut_quantity(row.get(COL_QUANTITY, ""))
            if quantity is None:
                quantity = Decimal("0")

            if tx_type == TransactionType.SELL and quantity > 0:
                quantity = -quantity
            if tx_type == TransactionType.BUY and amount and amount > 0:
                amount = -amount

            if is_split:
                quantity = split_quantity  # the shares added, as the file wrote them
            held_before = held.get(ticker) if ticker else None
            created = self._create_transaction(
                row_num=row_num,
                transactions=transactions,
                validation_issues=validation_issues,
                context=f"{tx_type_raw}: {ticker}" if ticker else tx_type_raw,
                broker_id=broker_id,
                asset_id=asset_id,
                type=tx_type,
                date=tx_date,
                quantity=quantity,
                cash=None if is_split else (Currency(code=currency, amount=amount) if amount else None),
                cost_basis_override=Currency(code=cost_currency, amount=Decimal("0")) if is_split else None,
                description=f"{tx_type_raw}: {ticker}" if ticker else tx_type_raw,
                tags=["import", "revolut"],
            )
            if created is not None and asset_id is not None and quantity:
                held[ticker] = held.get(ticker, Decimal("0")) + quantity
            if is_split and created is not None:
                field_todos.append(io.possible_split_todo(len(transactions) - 1, row_num, reader.fieldnames or [], row, ticker=ticker, added_quantity=quantity, held_before=held_before))

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        # Convert raw dict to BRIMExtractedAssetInfo
        extracted_assets_typed: Dict[int, BRIMExtractedAssetInfo] = {
            fake_id: BRIMExtractedAssetInfo(
                extracted_symbol=info.get("extracted_symbol"),
                extracted_isin=info.get("extracted_isin"),
                extracted_name=info.get("extracted_name"),
            )
            for fake_id, info in extracted_assets.items()
        }

        if quiet:
            logger.info("Revolut rows left out without a notice", count=quiet)
        logger.info(
            "Revolut file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=[*warnings, *skips.notices()],
            validation_issues=validation_issues,
            field_todos=field_todos,
            extracted_assets=extracted_assets_typed,
        )

    def _parse_crypto(self, reader: csv.DictReader, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type sign rules, no nested logic
        """Parse Revolut Crypto rows (Revolut's app and Revolut X)."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        field_todos: List[BRIMFieldTodo] = []
        header = list(reader.fieldnames or [])
        skips = io.RowSkips(header)
        staking_moves: List[Tuple[int, List[str]]] = []
        near_midnight: List[Tuple[int, List[str]]] = []
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, BRIMExtractedAssetInfo] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        for row in reader:
            row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift

            tx_type_raw = row.get(COL_TYPE, "").strip()
            tx_type_key = tx_type_raw.lower()
            if not tx_type_key:
                continue

            if tx_type_key in CRYPTO_STAKING_MOVES:
                staking_moves.append((row_num, [row.get(column) or "" for column in header]))
                continue

            tx_type = CRYPTO_TYPE_MAPPINGS.get(tx_type_key)
            if tx_type is None:
                skips.unknown(row_num, row, f"unknown crypto type: '{tx_type_raw}'")
                continue

            moment = _parse_revolut_crypto_moment(row.get(COL_DATE, ""))
            if not moment:
                skips.unreadable(row_num, row, "invalid date")
                continue
            tx_date = moment.date()

            symbol = row.get(COL_SYMBOL, "").strip().upper()
            if not symbol:
                skips.unreadable(row_num, row, f"{tx_type.value} requires symbol")
                continue

            if tx_type == TransactionType.REWARD:
                # Units received, no cash: Price, Value and Fees are empty, so the row asks for its value on receipt
                # («Fill from price history» proposes the day's close), never an invented one
                quantity = _parse_revolut_quantity(row.get(COL_QUANTITY, ""))
                if quantity is None or quantity <= 0:
                    skips.unreadable(row_num, row, "staking reward without a positive quantity")
                    continue
                asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                created = self._create_transaction(
                    row_num=row_num,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"staking reward: {symbol}",
                    broker_id=broker_id,
                    asset_id=asset_id,
                    type=TransactionType.REWARD,
                    date=tx_date,
                    quantity=quantity,
                    cash=None,
                    description=f"staking reward: {symbol}",
                    tags=["import", "revolut", "staking"],
                )
                if created is not None:
                    field_todos.append(io.reward_value_todo(len(transactions) - 1, row_num, symbol))
                    if _near_midnight(moment):
                        near_midnight.append((row_num, [row.get(column) or "" for column in header]))
                continue

            quantity = _parse_revolut_quantity(row.get(COL_QUANTITY, "")) or Decimal("0")
            amount, value_currency = _parse_revolut_money_with_currency(row.get(COL_VALUE, ""))
            _price, price_currency = _parse_revolut_money_with_currency(row.get(COL_PRICE, ""))
            currency = value_currency or price_currency
            if amount is None or not currency:
                skips.unreadable(row_num, row, "invalid cash value")
                continue
            if skips.invalid_currency(row_num, row, currency):
                continue
            # The value is without the fee: a row whose fee cannot be read is left out whole.
            fee_amount, fee_currency = _parse_revolut_money_with_currency(row.get(COL_FEES, ""))
            if io.fee_is_unreadable(row.get(COL_FEES), fee_amount, fee_currency):
                skips.unreadable(row_num, row, "invalid fee")
                continue

            if tx_type == TransactionType.BUY:
                quantity = abs(quantity)
                amount = -abs(amount)
            elif tx_type == TransactionType.SELL:
                quantity = -abs(quantity)
                amount = abs(amount)

            asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
            description = f"{tx_type_key}: {symbol}"
            booking = self._create_transaction(
                row_num=row_num,
                transactions=transactions,
                validation_issues=validation_issues,
                context=description,
                broker_id=broker_id,
                asset_id=asset_id,
                type=tx_type,
                date=tx_date,
                quantity=quantity,
                cash=Currency(code=currency, amount=amount),
                description=description,
                tags=["import", "revolut"],
            )
            if booking is not None and _near_midnight(moment):
                near_midnight.append((row_num, [row.get(column) or "" for column in header]))

            if fee_amount and fee_amount != 0:
                self._create_charge_of(
                    booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                    row_num=row_num,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"fee: {symbol}",
                    broker_id=broker_id,
                    asset_id=None,
                    type=TransactionType.FEE,
                    date=tx_date,
                    quantity=Decimal("0"),
                    cash=Currency(code=fee_currency or currency, amount=-abs(fee_amount)),
                    description=f"fee: {symbol}",
                    tags=["import", "revolut"],
                )

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))
        if staking_moves:
            logger.info("Revolut crypto rows left out", reason="staking_move", count=len(staking_moves))
            warnings.append(_info_note(STAKING_MOVES_CODE, STAKING_MOVES_MESSAGE, STAKING_MOVES_COMMENT, header, staking_moves))
        if near_midnight:
            warnings.append(_info_note(LOCAL_TIME_CODE, LOCAL_TIME_MESSAGE, LOCAL_TIME_COMMENT, header, near_midnight))

        logger.info(
            "Revolut crypto file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=[*warnings, *skips.notices()],
            validation_issues=validation_issues,
            extracted_assets=extracted_assets,
            field_todos=field_todos,
        )

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/revolut/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "revolut"

    @property
    def test_file_patterns(self) -> List[str]:
        """Filename patterns for all Revolut export variants."""
        return ["revolut-invest", "revolut-crypto", "revolut-x"]
