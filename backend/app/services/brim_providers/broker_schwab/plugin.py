"""
Charles Schwab Broker Report Import Plugin.

This plugin parses CSV exports from Charles Schwab.

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- US date format (MM/DD/YYYY)
- USD currency with $ symbol
- Amounts may have thousands separator (comma)

**Supported Transaction Types:**
- Buy / Reinvest Shares / Long Term Cap Gain Reinvest / Prior Year Reinvest → BUY
- Sell → SELL
- Dividend / Reinvest Dividend / Qualified Dividend / Cash Dividend /
  Non-Qualified Div / Special Non-Qual Div / Prior Year Cash Div → DIVIDEND
- Credit Interest → INTEREST
- Wire Funds / MoneyLink Transfer → DEPOSIT/WITHDRAWAL (sign determines direction)
- Wire Sent → WITHDRAWAL
- Advisor Fee / ADR Mgmt Fee → FEE
- Foreign Tax Paid → TAX

**Skipped (no equivalent in project model):**
- Stock Split / Reverse Split / Stock Merger / Name Change / Spin-Off
- Journaled Shares / Conversion / Internal Transfer / Stock Div Dist

**Fees:** a non-zero ``Fees & Comm`` is a ``FEE`` row linked to its operation. ``Amount`` is net of it, so the
operation's cash is ``Amount`` without the fee.

**Columns:**
- Date: MM/DD/YYYY
- Action: Transaction type
- Symbol: Asset ticker
- Description: Asset name
- Quantity: Number of shares
- Amount: Cash that moved, net of fees (with $)
- Fees & Comm: Commission
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import (
    FAKE_ASSET_ID_BASE,
    BRIMExtractedAssetInfo,
    BRIMParseOutput,
    BRIMValidationIssue,
)
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.schemas.transactions.type_metadata import charge_parent_types
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.brim_providers._brim_io import cash_without_charge
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

# =============================================================================
# CONSTANTS
# =============================================================================

COL_DATE = "Date"
COL_ACTION = "Action"
COL_SYMBOL = "Symbol"
COL_DESCRIPTION = "Description"
COL_QUANTITY = "Quantity"
COL_AMOUNT = "Amount"
COL_FEES = "Fees & Comm"

# Type mapping (exact lowercase match via `pattern in action`)
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    # BUY
    "buy": TransactionType.BUY,
    "reinvest shares": TransactionType.BUY,  # shares purchased with reinvested dividend
    # SELL
    "sell": TransactionType.SELL,
    # DIVIDEND — Schwab splits reinvestment into two rows:
    #   "reinvest dividend" (cash received) + "reinvest shares" (shares bought)
    "dividend": TransactionType.DIVIDEND,
    "qualified dividend": TransactionType.DIVIDEND,
    "cash dividend": TransactionType.DIVIDEND,
    "reinvest dividend": TransactionType.DIVIDEND,  # cash portion of reinvested dividend
    "qual div reinvest": TransactionType.DIVIDEND,
    "non-qualified div": TransactionType.DIVIDEND,
    "special non qual div": TransactionType.DIVIDEND,
    "pr yr cash div": TransactionType.DIVIDEND,
    "pr yr div reinvest": TransactionType.DIVIDEND,  # prior year dividend cash portion
    "long term cap gain reinvest": TransactionType.DIVIDEND,  # cap gains distribution
    # INTEREST
    "credit interest": TransactionType.INTEREST,
    # DEPOSIT / WITHDRAWAL (sign of Amount determines direction)
    "wire funds": TransactionType.DEPOSIT,
    "moneylink transfer": TransactionType.DEPOSIT,
    "wire sent": TransactionType.WITHDRAWAL,  # outgoing wire always withdrawal
    "internal transfer": TransactionType.DEPOSIT,  # cash transfer between accounts (sign-corrected below)
    # FEE
    "advisor fee": TransactionType.FEE,
    "adr mgmt fee": TransactionType.FEE,
    # TAX
    "foreign tax paid": TransactionType.TAX,
}

# Corporate actions mapped to ADJUSTMENT
# Note: stock splits and reverse splits are mapped to ADJUSTMENT.
# It is expected that the price provider adjusts the asset historical prices accordingly starting from the action date.
CORPORATE_ACTIONS: frozenset[str] = frozenset(
    {
        "stock split",
        "reverse split",
        "stock merger",
        "name change",
        "spin-off",
        "journaled shares",
        "conversion",
        "stock div dist",  # stock dividend (shares, not cash)
    }
)


def _parse_schwab_date(value: str) -> Optional[date_type]:
    """Parse Schwab US date format (MM/DD/YYYY).

    Also handles the "MM/DD/YYYY as of MM/DD/YYYY" notation Schwab uses
    for corporate actions (trade date as of settlement date) — the trade
    date (first date) is used.
    """
    value = value.strip()
    # Strip " as of MM/DD/YYYY" suffix if present (corporate action settlement date)
    if " as of " in value:
        value = value.split(" as of ")[0].strip()
    return io.read_date(value, ("%m/%d/%Y",))


def _parse_schwab_amount(value: str) -> Optional[Decimal]:
    """Parse Schwab amount ($1,234.56 format)."""
    return io.read_decimal(value, comma="groups", drop='$"')


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class SchwabBrokerProvider(BRIMProvider):
    """Charles Schwab CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_schwab"

    @property
    def provider_name(self) -> str:
        return "Charles Schwab"

    @property
    def description(self) -> str:
        return "Import transactions from Charles Schwab CSV export. Supports stocks, ETFs, dividends, and interest."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # (lane K3c G3: the rows it leaves out go to the shared notices (``RowSkips``), the dividend note and «no valid transactions» carry a code; not bumped again, one bump per release.)
        # 1.2.0 — a dividend with no ticker, read as interest, has no asset (it got one with an empty symbol).
        # 1.1.0 — an operation's cash is «Amount» without «Fees & Comm», and the fee is linked to the operation.
        # 1.2.0, also — a fee that cannot be read stays inside the amount, with a ``charge_unreadable`` notice; a row whose amount does not hold it is left out whole.
        return "1.2.0"

    @property
    def icon_url(self) -> str:
        return "https://www.schwab.com/favicon.ico"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Schwab format by checking for distinctive headers."""
        return io.first_line_has(file_path, ("date", "action", "symbol", "description", "quantity", "fees & comm", "amount"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Charles Schwab CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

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

                    # Map transaction type
                    tx_type = None
                    for pattern, mapped_type in TYPE_MAPPINGS.items():
                        if pattern in action:
                            tx_type = mapped_type
                            break

                    is_corporate = False
                    if tx_type is None:
                        # Check if it's a known corporate action
                        is_corporate = any(ca in action for ca in CORPORATE_ACTIONS)
                        if is_corporate:
                            tx_type = TransactionType.ADJUSTMENT
                        else:
                            skips.unknown(row_num, row, f"unknown action: '{action}'")
                            continue

                    # Parse date
                    tx_date = _parse_schwab_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # «Amount» is net of «Fees & Comm» on an operation with cash: a fee that cannot be read stays inside it, with a notice once
                    # the row is booked. On any other row (a corporate action) the fee is money of its own, so the row is left out whole.
                    fees = _parse_schwab_amount(row.get(COL_FEES, ""))
                    fee_unreadable = io.fee_is_unreadable(row.get(COL_FEES), fees, None)
                    if fee_unreadable and not (tx_type in charge_parent_types() and _parse_schwab_amount(row.get(COL_AMOUNT, ""))):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue

                    # Get symbol and description
                    symbol = row.get(COL_SYMBOL, "").strip()
                    description = row.get(COL_DESCRIPTION, "").strip()

                    # Asset required for some types
                    asset_id = None
                    asset_required = tx_type in [
                        TransactionType.BUY,
                        TransactionType.SELL,
                        TransactionType.DIVIDEND,
                        TransactionType.ADJUSTMENT,
                    ]
                    # FEE/TAX rows sometimes carry the related Symbol (e.g. "ADR
                    # Mgmt Fee", "Foreign Tax Paid" on an ADR holding) — link when
                    # resolvable, but never require it: most FEE/TAX rows (e.g.
                    # "Advisor Fee") are genuinely account-level with no symbol.
                    asset_optional = tx_type in [TransactionType.FEE, TransactionType.TAX]

                    if asset_required or (asset_optional and symbol):
                        if not symbol:
                            if tx_type == TransactionType.DIVIDEND:
                                # Dividend from a cash fund (e.g. money-market) with no ticker
                                # → treat as INTEREST (cash yield, no asset needed)
                                warnings.append(io.coded("dividend_without_ticker_as_interest", f"Row {row_num}: DIVIDEND '{description}' has no ticker — reclassified as INTEREST", row=row_num, name=description))
                                tx_type = TransactionType.INTEREST
                            else:
                                skips.unreadable(row_num, row, f"{tx_type.value} requires asset")
                                continue

                    if symbol and (asset_required or asset_optional):
                        if symbol in asset_to_fake_id:
                            asset_id = asset_to_fake_id[symbol]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[symbol] = asset_id

                            extracted_assets[asset_id] = {
                                "extracted_symbol": symbol,
                                "extracted_isin": None,
                                "extracted_name": description if description else None,
                            }

                            next_fake_id -= 1

                    # Parse amount
                    amount = _parse_schwab_amount(row.get(COL_AMOUNT, ""))

                    # Parse quantity
                    quantity = _parse_schwab_amount(row.get(COL_QUANTITY, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # If it's a corporate action ADJUSTMENT, it must have a non-zero quantity
                    if tx_type == TransactionType.ADJUSTMENT and quantity == Decimal("0"):
                        skips.unreadable(row_num, row, f"corporate action '{action}' has no quantity")
                        continue

                    # Adjust signs (Schwab already has correct signs in Amount)
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity

                    # For cash movements (DEPOSIT/WITHDRAWAL), Schwab uses the Amount sign
                    # to indicate direction. MoneyLink Transfer with -$X is a withdrawal,
                    # with +$X is a deposit. Flip the type to match the actual cash flow.
                    if tx_type == TransactionType.DEPOSIT and amount is not None and amount < 0:
                        tx_type = TransactionType.WITHDRAWAL
                    elif tx_type == TransactionType.WITHDRAWAL and amount is not None and amount > 0:
                        tx_type = TransactionType.DEPOSIT

                    # Create transaction
                    tx_tags = ["import", "schwab"]
                    if is_corporate:
                        tx_tags.append("corporate-action")

                    # «Amount» is net of «Fees & Comm», which has its own row below.
                    if fees and amount and tx_type in charge_parent_types():
                        amount = cash_without_charge(amount, fees) or amount

                    operation = self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"{action}: {description}" if description else action,
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code="USD", amount=amount) if amount else None,
                        description=f"{action}: {description}" if description else action,
                        tags=tx_tags,
                    )

                    if fee_unreadable and operation is not None:
                        warnings.append(io.coded("charge_unreadable", f"Row {row_num}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement", row=row_num))

                    # Handle fees as separate transaction
                    if fees and fees != 0:
                        self._create_charge_of(
                            operation,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"Commission: {symbol}" if symbol else "Commission",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code="USD", amount=-abs(fees)),
                            description=f"Commission: {symbol}" if symbol else "Commission",
                            tags=["import", "schwab", "commission"],
                        )

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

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
            "Schwab file parsed",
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
        return "/mkdocs/user/transactions/import/schwab/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "schwab"
