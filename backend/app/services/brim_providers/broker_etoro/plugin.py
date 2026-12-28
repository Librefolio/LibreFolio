"""
eToro Broker Report Import Plugin.

This plugin parses CSV exports from eToro (social trading platform).

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- Date format: DD/MM/YYYY HH:MM:SS
- Details column contains ticker (e.g., NKE/USD)
- Multi-currency inferred from ticker

**Supported Transaction Types:**
- Open Position → BUY
- Position closed → SELL
- Dividend → DIVIDEND
- Interest Payment → INTEREST
- Withdraw Request → WITHDRAWAL
- Deposit → DEPOSIT
- Non-zero Withdraw Fee / Withdrawal Conversion Fee → FEE

**Linked charges:** a FEE or a TAX with the Position ID of one Open Position row is linked to that BUY. A withdrawal fee
(Withdraw Fee, Withdrawal Conversion Fee) is linked to the Withdraw Request row with exactly the same Date cell (it carries
the second), when that is the only Withdraw Request of the file with it and the two have the same currency.

**Columns:**
- Date: Transaction date
- Type: Transaction type
- Details: Contains ticker (SYMBOL/CURRENCY)
- Amount: Cash amount
- Units: Quantity
- Position ID: The number of the position a row belongs to
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMParseOutput, BRIMValidationIssue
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
COL_TYPE = "Type"
COL_DETAILS = "Details"
COL_AMOUNT = "Amount"
COL_UNITS = "Units"
COL_POSITION_ID = "Position ID"

#: The cells a row must reach: one that ends before any of them (a «Total» line, a cut file) is listed.
READ_COLUMNS = (COL_DATE, COL_TYPE, COL_DETAILS, COL_AMOUNT, COL_UNITS)

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "open position": TransactionType.BUY,
    "position closed": TransactionType.SELL,
    "dividend": TransactionType.DIVIDEND,
    "interest payment": TransactionType.INTEREST,
    "withdraw request": TransactionType.WITHDRAWAL,
    "deposit": TransactionType.DEPOSIT,
    "sdrt": TransactionType.TAX,  # UK stamp duty reserve tax, on the asset of the row (Details: SYMBOL/CURRENCY)
    "overnight refund": TransactionType.INTEREST,  # money given back for an overnight fee: income with no asset (developer decision D1, 24/10/2026)
}

FEE_TYPES = ("withdraw fee", "withdrawal conversion fee", "conversion fee", "overnight fee")


#: Money movements: their Details are free text («Bank/Wire»), not an instrument and its currency.
_TYPES_WITH_FREE_DETAILS = (TransactionType.DEPOSIT, TransactionType.WITHDRAWAL, TransactionType.INTEREST)


def _parse_etoro_date(value: str) -> Optional[date_type]:
    """Parse eToro date format (DD/MM/YYYY HH:MM:SS)."""
    return io.read_date(value.strip(), ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y"))


def _parse_etoro_number(value: str) -> Optional[Decimal]:
    """Parse eToro number (may have parentheses for negative, spaces, commas)."""
    value = value.strip()
    # Parentheses mark a negative value.
    negative = value.startswith("(") and value.endswith(")")
    if negative:
        value = value[1:-1]
    result = io.read_decimal(value, comma="decimal_up_to_two", drop=r"\s€$£")
    if result is None:
        return None
    return -result if negative else result


def _parse_ticker_from_details(details: str) -> Tuple[Optional[str], str]:
    """
    Extract ticker and currency from eToro details field.

    Format: SYMBOL/CURRENCY (e.g., NKE/USD, KER/EUR). What follows the slash is returned as written, also when it is no
    currency (SYN/EURO): the caller lists the row, it is never read in dollars. Without a slash, dollars.

    Returns:
        Tuple of (ticker, currency)
    """
    if not details or details == "-":
        return None, "USD"

    match = re.match(r"^([A-Z0-9]+)/(\S+)$", details.strip())
    if match:
        return match.group(1), match.group(2).upper()

    return details.strip(), "USD"


def _position_id(row: Dict[str, str]) -> str:
    """The row's position number; ``""`` when the file gives none (no column, empty or ``-``)."""
    value = (row.get(COL_POSITION_ID) or "").strip()
    return "" if value == "-" else value


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class EtoroBrokerProvider(BRIMProvider):
    """
    eToro (social trading platform) CSV export import plugin.
    """

    @property
    def provider_code(self) -> str:
        return "broker_etoro"

    @property
    def provider_name(self) -> str:
        return "eToro"

    @property
    def description(self) -> str:
        return "Import eToro's account activity CSV: positions opened and closed (a CFD is read like any other position), dividends, interest, deposits, withdrawals, and withdrawal and conversion fees."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> str:
        """eToro logo."""
        return "https://www.etoro.com/favicon.ico"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect eToro format by checking for distinctive headers."""
        return io.first_line_has(file_path, ("date", "type", "details", "amount", "units", "realized equity"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse eToro CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        skips = io.RowSkips()
        # Charges and the position that paid them, matched once every row is read (a fee may come before its opening).
        opening_rows: Counter[str] = Counter()  # every Open Position row, also one left out below
        buys: Dict[str, TXCreateItem] = {}
        charges: List[Tuple[str, TXCreateItem, int]] = []
        withdrawal_requests: Counter[str] = Counter()  # every Withdraw Request row by its raw Date cell, also one left out
        withdrawals: Dict[str, TXCreateItem] = {}
        withdrawal_fees: List[Tuple[str, TXCreateItem, int]] = []

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift

                    type_cell = row.get(COL_TYPE, "")  # None when the row ends before it
                    tx_type_raw = (type_cell or "").strip().lower()
                    if type_cell is not None and not tx_type_raw:
                        continue

                    raw_date = (row.get(COL_DATE) or "").strip()
                    if "withdraw request" in tx_type_raw:
                        withdrawal_requests[raw_date] += 1
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue

                    amount = _parse_etoro_number(row.get(COL_AMOUNT, ""))
                    if any(fee_type in tx_type_raw for fee_type in FEE_TYPES):
                        if io.fee_is_unreadable(row.get(COL_AMOUNT), amount, None):
                            skips.unreadable(row_num, row, "invalid fee")
                            continue
                        if amount is None or amount == 0:
                            continue
                        tx_type = TransactionType.FEE
                    else:
                        tx_type = None
                        for pattern, mapped_type in TYPE_MAPPINGS.items():
                            if pattern in tx_type_raw:
                                tx_type = mapped_type
                                break

                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    position_id = _position_id(row)
                    if tx_type == TransactionType.BUY and position_id:
                        opening_rows[position_id] += 1

                    # Parse date
                    tx_date = _parse_etoro_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Get ticker and currency from details
                    details = row.get(COL_DETAILS, "")
                    ticker, currency = _parse_ticker_from_details(details)
                    if tx_type in _TYPES_WITH_FREE_DETAILS and len(currency) != 3:
                        ticker, currency = details.strip(), "USD"
                    if amount and skips.invalid_currency(row_num, row, currency):
                        continue

                    # Asset required for some types
                    asset_id = None
                    asset_required = tx_type in [
                        TransactionType.BUY,
                        TransactionType.SELL,
                        TransactionType.DIVIDEND,
                    ]

                    if asset_required or (tx_type == TransactionType.TAX and ticker):
                        if not ticker:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset identifier")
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

                    # Parse quantity
                    quantity = Decimal("0") if tx_type == TransactionType.FEE else _parse_etoro_number(row.get(COL_UNITS, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # Adjust signs
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and amount and amount > 0:
                        amount = -amount
                    if tx_type in (TransactionType.FEE, TransactionType.TAX) and amount and amount > 0:
                        amount = -amount
                    if "overnight refund" in tx_type_raw and amount and amount < 0:
                        amount = -amount  # money given back: the type decides the sign, as for the fees

                    # Create transaction
                    created = self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"{tx_type_raw}: {details}" if details else tx_type_raw,
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code=currency, amount=amount) if amount else None,
                        description=f"{tx_type_raw}: {details}" if details else tx_type_raw,
                        tags=["import", "etoro"],
                    )
                    if created is not None and position_id:
                        if tx_type == TransactionType.BUY:
                            buys[position_id] = created
                        elif tx_type in (TransactionType.FEE, TransactionType.TAX):
                            charges.append((position_id, created, row_num))
                    if created is not None:
                        if tx_type == TransactionType.WITHDRAWAL:
                            withdrawals[raw_date] = created
                        elif tx_type == TransactionType.FEE and not position_id and "withdraw" in tx_type_raw:
                            withdrawal_fees.append((raw_date, created, row_num))

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        # One certain parent only: with two openings of a number the charge stays free.
        for position_id, charge, charge_row in charges:
            if opening_rows[position_id] == 1 and position_id in buys:
                self._link_existing_charge(charge, buys[position_id], transactions, row_num=charge_row)

        # The fee of a withdrawal: the one Withdraw Request written at the same second, in the same currency.
        for raw_date, fee, fee_row in withdrawal_fees:
            request = withdrawals.get(raw_date)
            if withdrawal_requests[raw_date] == 1 and request is not None and request.cash and fee.cash and request.cash.code == fee.cash.code:
                self._link_existing_charge(fee, request, transactions, row_num=fee_row)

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

        logger.info(
            "eToro file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=[*warnings, *skips.notices()],
            validation_issues=validation_issues,
            extracted_assets=extracted_assets_typed,
        )

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/etoro/"

    @property
    def plugin_version(self) -> str:
        # 1.5.0 — a fee or a tax is linked to the opening of its Position ID; an overnight fee takes that asset.
        #         A withdrawal fee is linked to the one Withdraw Request of the same second and currency.
        #         The rows it leaves out (unknown type, invalid date, missing asset) are the two shared RowSkips notices, not free text.
        # 1.4.0 — overnight refunds become INTEREST (money given back, no asset): nothing is listed in the eToro notice any more (W-B87, D1).
        # 1.3.0 — overnight fees become FEE and SDRT becomes TAX; only the overnight refunds are still listed (W-B87).
        # 1.2.0 — overnight fees, their refunds and SDRT are listed in a notice with the link to open an issue (W-B87).
        # 1.5.0, also — a fee row whose amount cannot be read is listed.
        # 1.5.0, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        # 1.5.0, also — so is a row that ends too early. What follows the slash of Details is read as the currency also when it is none
        #         (``SYN/EURO``): the row is listed, no longer an instrument of that name in dollars.
        return "1.5.0"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "etoro"
