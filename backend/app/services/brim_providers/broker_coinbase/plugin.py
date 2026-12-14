"""
Coinbase Broker Report Import Plugin.

This plugin parses CSV exports from Coinbase (crypto exchange).

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- ISO datetime format with timezone
- EUR as primary currency (with € symbol in some columns)
- Crypto assets (BTC, ETH, etc.)

**Supported Transaction Types:**
- Buy → BUY
- Sell → SELL
- Staking Income / Rewards Income / Learning Reward → REWARD (income in kind, at the Subtotal's value)
- Convert → BUY (of target asset)

**Skipped rows:** Send and Receive (internal crypto transfers) are skipped, not imported (``SKIP_TYPES``).

**Fees:** a ``FEE`` row linked to its buy or sell. The total includes it, so the trade's cash is the total without
the fee.

**Columns:**
- Timestamp: ISO datetime with UTC
- Transaction Type: Type of transaction
- Asset: Crypto symbol
- Quantity Transacted: Amount
- Price Currency: Currency code
- Subtotal: value of the row before fees (a reward's value on receipt)
- Total (inclusive of fees and/or spread): What moved, fees included
- Fees and/or Spread: Transaction fees
"""

from __future__ import annotations

import csv
import re
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import cash_without_charge, reward_unit_value, reward_value_todo
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

# =============================================================================
# CONSTANTS
# =============================================================================

COL_TIMESTAMP = "Timestamp"
COL_TYPE = "Transaction Type"
COL_ASSET = "Asset"
COL_QUANTITY = "Quantity Transacted"
COL_CURRENCY = "Price Currency"
COL_SUBTOTAL = "Subtotal"
COL_TOTAL = "Total (inclusive of fees and/or spread)"
COL_FEES = "Fees and/or Spread"

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy": TransactionType.BUY,
    "sell": TransactionType.SELL,
    # Rewards in kind (project 79, STK-4a): before 1.1.0 an ADJUSTMENT at no cost, the value only in the description
    "staking income": TransactionType.REWARD,
    "rewards income": TransactionType.REWARD,
    "learning reward": TransactionType.REWARD,
    "convert": TransactionType.BUY,  # Treat as buy of target
}

# Types to skip
SKIP_TYPES = [
    "send",  # Internal crypto transfers
    "receive",  # Internal crypto transfers
]


def _parse_coinbase_datetime(value: str) -> Optional[date_type]:
    """Parse Coinbase datetime format (YYYY-MM-DD HH:MM:SS UTC)."""
    value = value.strip().replace(" UTC", "")
    if not value:
        return None

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def _parse_coinbase_amount(value: str) -> Optional[Decimal]:
    """Parse Coinbase amount (may have € symbol)."""
    value = value.strip()
    if not value:
        return None

    # Remove currency symbols
    value = re.sub(r"[€$£]", "", value).strip()

    # Handle comma as thousands separator
    value = value.replace(",", "")

    try:
        return Decimal(value)
    except InvalidOperation:
        return None


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class CoinbaseBrokerProvider(BRIMProvider):
    """Coinbase crypto exchange CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_coinbase"

    @property
    def provider_name(self) -> str:
        return "Coinbase"

    @property
    def description(self) -> str:
        return "Import transactions from Coinbase CSV export. Supports crypto buys, sells, and staking rewards."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — staking, rewards and learning income are REWARD rows at the Subtotal's value (project 79, STK-4a).
        # 1.2.0 — a trade's cash is the total without its fee, and the fee is linked to the trade.
        return "1.2.0"

    @property
    def icon_url(self) -> str:
        return "https://www.coinbase.com/favicon.ico"

    def can_parse(self, file_path: Path) -> bool:
        """Detect Coinbase format by checking for distinctive headers."""
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=3)
            first_line = content.split("\n")[0].lower() if content else ""

            # Coinbase specific columns
            required = [
                "timestamp",
                "transaction type",
                "asset",
                "quantity transacted",
                "price currency",
            ]
            return all(col in first_line for col in required)

        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Coinbase CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                row_num = 1

                for row in reader:
                    row_num += 1

                    tx_type_raw = row.get(COL_TYPE, "").strip().lower()
                    if not tx_type_raw:
                        continue

                    # Skip certain types
                    if any(skip in tx_type_raw for skip in SKIP_TYPES):
                        continue

                    # Map transaction type
                    tx_type = None
                    for pattern, mapped_type in TYPE_MAPPINGS.items():
                        if pattern in tx_type_raw:
                            tx_type = mapped_type
                            break

                    if tx_type is None:
                        warnings.append(f"Row {row_num}: unknown type '{tx_type_raw}', skipping")
                        continue

                    # Parse date
                    tx_date = _parse_coinbase_datetime(row.get(COL_TIMESTAMP, ""))
                    if not tx_date:
                        warnings.append(f"Row {row_num}: invalid date, skipping")
                        continue

                    # Get asset
                    asset = row.get(COL_ASSET, "").strip().upper()

                    # Get or create fake asset ID
                    asset_id = None
                    if asset:
                        if asset in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset] = asset_id

                            extracted_assets[asset_id] = {
                                "extracted_symbol": asset,
                                "extracted_isin": None,
                                "extracted_name": f"{asset} (Crypto)",
                            }

                            next_fake_id -= 1

                    # Parse amount
                    amount = _parse_coinbase_amount(row.get(COL_TOTAL, ""))
                    currency = row.get(COL_CURRENCY, "EUR").strip().upper() or "EUR"

                    # Parse quantity
                    quantity = _parse_coinbase_amount(row.get(COL_QUANTITY, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # Adjust signs per project rules
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and amount and amount > 0:
                        amount = -amount

                    # A reward in kind (REWARD): units with no cash, its value on receipt per unit from the Subtotal (decision
                    # S4-Q1), in the Price Currency. An empty Subtotal leaves the row to the user, with a blocking todo.
                    desc_extra = ""
                    reward_value = None
                    if tx_type == TransactionType.REWARD:
                        unit_value = reward_unit_value(_parse_coinbase_amount(row.get(COL_SUBTOTAL, "")), quantity)
                        reward_value = Currency(code=currency, amount=unit_value) if unit_value is not None else None
                        amount = None  # a REWARD moves no cash

                    # The total includes the fee, which has its own row below.
                    fees = _parse_coinbase_amount(row.get(COL_FEES, ""))
                    if fees and fees > 0 and amount:
                        amount = cash_without_charge(amount, fees) or amount

                    # INTEREST/DIVIDEND are pure cash — no quantity.
                    orig_quantity = quantity
                    if tx_type in (TransactionType.INTEREST, TransactionType.DIVIDEND):
                        if quantity != Decimal("0"):
                            warnings.append(f"Row {row_num}: {tx_type_raw} had quantity={quantity} {asset} — recorded as cash-only INTEREST (token qty discarded, cash preserved)")
                        quantity = Decimal("0")

                    if tx_type in (TransactionType.INTEREST, TransactionType.DIVIDEND) and orig_quantity and orig_quantity != Decimal("0"):
                        desc_extra = f" (Original quantity: {orig_quantity} {asset})"

                    desc_str = f"{tx_type_raw}: {asset}" if asset else tx_type_raw
                    tx_desc = f"{desc_str}{desc_extra}"

                    # Create transaction
                    created = self._create_transaction(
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
                        cost_basis_override=reward_value,
                        description=tx_desc,
                        tags=["import", "coinbase", "crypto"],
                    )
                    if created is not None and tx_type == TransactionType.REWARD and reward_value is None:
                        field_todos.append(reward_value_todo(len(transactions) - 1, row_num, asset))

                    # Handle fees as separate transaction
                    if fees and fees > 0:
                        self._create_charge_of(
                            created,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"Fee: {asset}" if asset else "Fee",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-fees),
                            description=f"Fee: {asset}" if asset else "Fee",
                            tags=["import", "coinbase", "fee"],
                        )

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append("No valid transactions found in file")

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
            "Coinbase file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=warnings,
            validation_issues=validation_issues,
            extracted_assets=extracted_assets_typed,
            field_todos=field_todos,
        )

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/coinbase/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "coinbase"
