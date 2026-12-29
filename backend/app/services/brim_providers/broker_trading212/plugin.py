"""
Trading212 Broker Report Import Plugin.

This plugin parses CSV exports from Trading212 (UK/EU broker).

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- English column names
- ISO datetime format with timezone (YYYY-MM-DD HH:MM:SS.mmm)
- Multi-currency support

**Supported Transaction Types:**
- Market buy → BUY
- Market sell → SELL
- Dividend (Dividend) → DIVIDEND
- Deposit → DEPOSIT
- Withdrawal → WITHDRAWAL
- Interest on cash → INTEREST
- Withholding tax (in separate column) → TAX

**Columns:**
- Action: Transaction type
- Time: Timestamp (ISO format)
- ISIN: Asset ISIN
- Ticker: Asset symbol
- Name: Asset name
- No. of shares: Quantity
- Total: Total amount
- Currency (Total): Currency code
- Withholding tax: Tax withheld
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
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMParseOutput, BRIMValidationIssue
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

# Column names
COL_ACTION = "Action"
COL_TIME = "Time"
COL_ISIN = "ISIN"
COL_TICKER = "Ticker"
COL_NAME = "Name"
COL_SHARES = "No. of shares"
COL_TOTAL = "Total"
COL_CURRENCY = "Currency (Total)"
COL_TAX = "Withholding tax"
COL_TAX_CURRENCY = "Currency (Withholding tax)"

# Type mapping (lowercase)
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "market buy": TransactionType.BUY,
    "limit buy": TransactionType.BUY,
    "stop buy": TransactionType.BUY,
    "market sell": TransactionType.SELL,
    "limit sell": TransactionType.SELL,
    "stop sell": TransactionType.SELL,
    "deposit": TransactionType.DEPOSIT,
    "withdrawal": TransactionType.WITHDRAWAL,
    "dividend": TransactionType.DIVIDEND,
    "interest on cash": TransactionType.INTEREST,
}

# Types left out quietly: no economic effect (W-B86: a log line only).
SKIP_TYPES = [
    "transfer",
]

# Types left out that change the quantity, the shares or the cash: the plugin does not import them yet, so a notice with the link to
# open an issue lists them (W-B87, D-W85-4).
NOT_IMPORTED_TYPES = [
    "stock distribution",
    "currency conversion",
]


# A stock split is two rows, ``Stock split close`` (the old shares leave) and ``Stock split open`` (the new ones arrive), with the same
# ISIN and a ``Time`` a few milliseconds apart. More shares after than before is a multiplicative split: it enters as an incoming
# ADJUSTMENT of the difference at no cost, flagged ``possible_split`` (W-B87). Fewer shares (a reverse split), as many, or a row
# without its partner is not imported: it is listed.
SPLIT_CLOSE = "stock split close"
SPLIT_OPEN = "stock split open"
SPLIT_PAIR_SECONDS = 2.0


def _parse_trading212_timestamp(value: str) -> Optional[datetime]:
    """The ``Time`` of a row to the microsecond, ``None`` when it cannot be read."""
    return io.read_datetime(value.strip()[:26], ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"))


def _split_shares(row: Dict[str, str]) -> Optional[Decimal]:
    """The shares of a split row: ``No. of shares``, or, in the layout the real export has for these rows (one cell shifted to the
    right: the order id sits in ``Price / share``), the cell after it."""
    shares = _parse_trading212_number(row.get(COL_SHARES, "") or "")
    if shares is None:
        shares = _parse_trading212_number(row.get("Currency (Price / share)", "") or "")
    return shares


def _parse_trading212_datetime(value: str) -> Optional[date_type]:
    """Parse Trading212 datetime format."""
    # 26 characters keep the microseconds and drop what follows.
    return io.read_date(value.strip()[:26], ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_trading212_number(value: str) -> Optional[Decimal]:
    """Parse Trading212 number."""
    return io.read_decimal(value, comma="groups", drop='€$£"')


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


def _split_currency(row: Dict[str, str]) -> str:
    """The currency of a split's zero cost: the total's, else the price's, else EUR (a cell that is not three letters says nothing)."""
    for column in (COL_CURRENCY, "Currency (Price / share)"):
        code = (row.get(column, "") or "").strip().upper()
        if code.isalpha() and len(code) == 3:
            return code
    return "EUR"


@register_provider(BRIMProviderRegistry)
class Trading212BrokerProvider(BRIMProvider):
    """
    Trading212 (UK/EU broker) CSV export import plugin.
    """

    @property
    def provider_code(self) -> str:
        return "broker_trading212"

    @property
    def provider_name(self) -> str:
        return "Trading212"

    @property
    def description(self) -> str:
        return "Import transactions from Trading212 CSV export. Supports stocks, ETFs, dividends, and interest."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> str:
        """Trading212 logo (the bare favicon.ico is behind Cloudflare and 403s for non-browsers)."""
        return "https://www.trading212.com/favicon-32x32.png"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Trading212 format by checking for distinctive headers."""
        return io.first_line_has(file_path, ("action", "time", "isin", "ticker", "no. of shares"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Trading212 CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        skips = io.RowSkips()
        field_todos: List[BRIMFieldTodo] = []
        split_rows: List[Tuple[int, Dict[str, str], str]] = []
        quiet = 0

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift

                    action = row.get(COL_ACTION, "").strip().lower()
                    if not action:
                        continue

                    if action in (SPLIT_CLOSE, SPLIT_OPEN):
                        split_rows.append((row_num, row, action))
                        continue

                    if any(skip in action for skip in NOT_IMPORTED_TYPES) or "stock split" in action:
                        skips.unknown(row_num, row, f"not imported yet: {action}")
                        continue

                    # Known and without economic effect: left out quietly
                    if any(skip in action for skip in SKIP_TYPES):
                        quiet += 1
                        continue

                    # Map transaction type
                    tx_type = None
                    for pattern, mapped_type in TYPE_MAPPINGS.items():
                        if pattern in action:
                            tx_type = mapped_type
                            break

                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown action: '{action}'")
                        continue

                    # Parse date
                    tx_date = _parse_trading212_datetime(row.get(COL_TIME, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Parse amount
                    amount = _parse_trading212_number(row.get(COL_TOTAL, ""))
                    currency = row.get(COL_CURRENCY, "EUR").strip().upper()
                    if not currency:
                        currency = "EUR"

                    # The withholding tax is booked beside the total: a row whose tax cannot be read is left out whole.
                    tax_amount = _parse_trading212_number(row.get(COL_TAX, ""))
                    tax_currency = row.get(COL_TAX_CURRENCY, "").strip().upper() or currency
                    if amount and skips.invalid_currency(row_num, row, currency):
                        continue
                    if io.fee_is_unreadable(row.get(COL_TAX), tax_amount, tax_currency):
                        skips.unreadable(row_num, row, "invalid tax")
                        continue

                    # Get asset info
                    isin = row.get(COL_ISIN, "").strip()
                    ticker = row.get(COL_TICKER, "").strip()
                    name = row.get(COL_NAME, "").strip()

                    # Asset required for some types
                    asset_id = None
                    asset_required = tx_type in [
                        TransactionType.BUY,
                        TransactionType.SELL,
                        TransactionType.DIVIDEND,
                    ]

                    if asset_required:
                        if not isin and not ticker:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset")
                            continue

                        asset_key = isin if isin else ticker

                        if asset_key in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset_key]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset_key] = asset_id

                            extracted_assets[asset_id] = {
                                "extracted_symbol": ticker if ticker else None,
                                "extracted_isin": isin if isin else None,
                                "extracted_name": name if name else None,
                            }

                            next_fake_id -= 1

                    # Parse quantity
                    quantity = _parse_trading212_number(row.get(COL_SHARES, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # Adjust signs per project rules
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and amount and amount > 0:
                        amount = -amount
                    # DIVIDEND/INTEREST are pure cash — CSV may include a shares quantity
                    orig_quantity = quantity
                    if tx_type in (TransactionType.DIVIDEND, TransactionType.INTEREST):
                        quantity = Decimal("0")

                    desc_extra = ""
                    if tx_type == TransactionType.DIVIDEND and orig_quantity and orig_quantity != Decimal("0"):
                        if amount:
                            per_share = abs(amount) / orig_quantity
                            desc_extra = f" (At the time of the dividend, {orig_quantity} shares were present on the broker, yielding {per_share:.6g} {currency} per share)"
                        else:
                            desc_extra = f" (At the time of the dividend, {orig_quantity} shares were present on the broker)"

                    desc_str = f"{action}: {name}" if name else action
                    tx_desc = f"{desc_str}{desc_extra}"

                    # Create main transaction
                    booking = self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=tx_desc,
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code=currency, amount=amount) if amount else None,
                        description=tx_desc,
                        tags=["import", "trading212"],
                    )

                    # Handle withholding tax as separate transaction
                    if tax_amount and tax_amount != 0:
                        # Tax is usually positive in the file, make it negative
                        if tax_amount > 0:
                            tax_amount = -tax_amount

                        self._create_charge_of(
                            booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"Withholding tax: {name}" if name else "Withholding tax",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.TAX,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=tax_currency, amount=tax_amount),
                            description=f"Withholding tax: {name}" if name else "Withholding tax",
                            tags=["import", "trading212", "tax"],
                        )

            self._import_splits(split_rows, reader.fieldnames or [], broker_id, transactions, validation_issues, field_todos, extracted_assets, asset_to_fake_id, skips)

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        # Rows left out with a notice are an answer of their own: the generic refusal would hide it.
        if not transactions and not skips:
            raise BRIMParseError("No valid transactions found in file", details={"code": "no_valid_transactions"})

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
            logger.info("Trading212 rows left out without a notice", count=quiet)
        logger.info(
            "Trading212 file parsed",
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

    def _import_splits(
        self,
        split_rows: List[Tuple[int, Dict[str, str], str]],
        headers: List[str],
        broker_id: int,
        transactions: List[TXCreateItem],
        validation_issues: List[BRIMValidationIssue],
        field_todos: List[BRIMFieldTodo],
        extracted_assets: Dict[int, Dict[str, Optional[str]]],
        asset_to_fake_id: Dict[str, int],
        skips: io.RowSkips,
    ) -> None:
        """Pair the ``close`` and ``open`` rows of each split; a multiplicative one becomes an incoming ADJUSTMENT at no cost."""
        by_key: Dict[str, Tuple[List[Tuple[int, Dict[str, str], datetime, Decimal]], List[Tuple[int, Dict[str, str], datetime, Decimal]]]] = {}
        unreadable: List[Tuple[int, Dict[str, str], str]] = []
        for row_num, row, action in split_rows:
            moment = _parse_trading212_timestamp(row.get(COL_TIME, ""))
            shares = _split_shares(row)
            key = row.get(COL_ISIN, "").strip() or row.get(COL_TICKER, "").strip()
            if moment is None or shares is None or not key:
                unreadable.append((row_num, row, action))
                continue
            closes, opens = by_key.setdefault(key, ([], []))
            (closes if action == SPLIT_CLOSE else opens).append((row_num, row, moment, shares))

        listed: List[Tuple[int, Dict[str, str], str]] = list(unreadable)
        for key, (closes, opens) in by_key.items():
            free_opens = list(opens)
            for close in closes:
                partner = min(((abs((o[2] - close[2]).total_seconds()), o) for o in free_opens), default=None, key=lambda pair: pair[0])
                if partner is None or partner[0] > SPLIT_PAIR_SECONDS:
                    listed.append((close[0], close[1], SPLIT_CLOSE))
                    continue
                free_opens.remove(partner[1])
                added = partner[1][3] - close[3]
                if added <= 0:
                    listed.extend([(close[0], close[1], SPLIT_CLOSE), (partner[1][0], partner[1][1], SPLIT_OPEN)])
                    continue
                currency = _split_currency(partner[1][1])
                if io.unknown_currency(currency):
                    for leg in sorted((close, partner[1]), key=lambda item: item[0]):
                        skips.invalid_currency(leg[0], leg[1], currency)
                    continue
                self._emit_split(partner[1][0], partner[1][1], added, close[3], currency, headers, broker_id, transactions, validation_issues, field_todos, extracted_assets, asset_to_fake_id, key)
            listed.extend((o[0], o[1], SPLIT_OPEN) for o in free_opens)

        for row_num, row, action in sorted(listed, key=lambda item: item[0]):
            skips.unknown(row_num, row, f"not imported yet: {action}")

    def _emit_split(
        self,
        row_num: int,
        row: Dict[str, str],
        added: Decimal,
        held_before: Decimal,
        currency: str,
        headers: List[str],
        broker_id: int,
        transactions: List[TXCreateItem],
        validation_issues: List[BRIMValidationIssue],
        field_todos: List[BRIMFieldTodo],
        extracted_assets: Dict[int, Dict[str, Optional[str]]],
        asset_to_fake_id: Dict[str, int],
        key: str,
    ) -> None:
        """The incoming ADJUSTMENT of one multiplicative split, on the asset of ``key`` (ISIN, else ticker), and its todo."""
        isin = row.get(COL_ISIN, "").strip()
        ticker = row.get(COL_TICKER, "").strip()
        if key in asset_to_fake_id:
            asset_id = asset_to_fake_id[key]
        else:
            asset_id = min([FAKE_ASSET_ID_BASE + 1, *extracted_assets.keys(), *asset_to_fake_id.values()]) - 1
            asset_to_fake_id[key] = asset_id
            extracted_assets[asset_id] = {"extracted_symbol": ticker or None, "extracted_isin": isin or None, "extracted_name": row.get(COL_NAME, "").strip() or None}
        name = row.get(COL_NAME, "").strip()
        description = f"stock split: {name}" if name else "stock split"
        created = self._create_transaction(
            row_num=row_num,
            transactions=transactions,
            validation_issues=validation_issues,
            context=description,
            broker_id=broker_id,
            asset_id=asset_id,
            type=TransactionType.ADJUSTMENT,
            date=_parse_trading212_datetime(row.get(COL_TIME, "")),
            quantity=added,
            cash=None,
            cost_basis_override=Currency(code=currency, amount=Decimal("0")),
            description=description,
            tags=["import", "trading212"],
        )
        if created is not None:
            field_todos.append(io.possible_split_todo(len(transactions) - 1, row_num, headers, row, ticker=ticker or key, added_quantity=added, isin=isin or None, held_before=held_before))

    @property
    def plugin_version(self) -> str:
        # 1.2.0 — a multiplicative stock split (``Stock split close`` + ``open``) becomes an incoming ADJUSTMENT at no cost, flagged ``possible_split`` (W-B87).
        # 1.1.0 — a split, a share distribution or a currency conversion is listed in a notice with the link to open an issue (W-B87).
        # 1.3.0 — project 66, P4: a fee or a tax is linked to the booking of its own row.
        # 1.3.1 — every row it leaves out (unknown action, unreadable date, missing asset) is in the shared notices (``RowSkips``), with the invitation to open an issue (beta).
        # 1.3.1, also — a row whose fee or tax cannot be read is left out whole, no longer imported without it.
        # 1.3.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        # 1.3.1, also — a file whose rows are all listed in a notice gives that notice, no longer refused as «no valid transactions».
        return "1.3.1"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/trading212/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "trading212"
