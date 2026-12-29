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

**Skipped rows:** Send and Receive (internal crypto transfers) are skipped, not imported (``SKIP_TYPES``). Convert (one
coin swapped for another, no cash) is not imported either: it is reported as a row not recognized.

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
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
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

#: The cells a row must reach: one that ends before any of them (a «Total» line, a cut file) is listed.
READ_COLUMNS = (COL_TIMESTAMP, COL_TYPE, COL_ASSET, COL_QUANTITY, COL_CURRENCY, COL_SUBTOTAL, COL_TOTAL, COL_FEES)

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy": TransactionType.BUY,
    "sell": TransactionType.SELL,
    # Rewards in kind (project 79, STK-4a): before 1.1.0 an ADJUSTMENT at no cost, the value only in the description
    "staking income": TransactionType.REWARD,
    "rewards income": TransactionType.REWARD,
    "learning reward": TransactionType.REWARD,
}

# Types to skip
SKIP_TYPES = [
    "send",  # Internal crypto transfers
    "receive",  # Internal crypto transfers
]


def _parse_coinbase_datetime(value: str) -> Optional[date_type]:
    """Parse Coinbase datetime format (YYYY-MM-DD HH:MM:SS UTC)."""
    return io.read_date(value.strip().replace(" UTC", ""), ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_coinbase_amount(value: str) -> Optional[Decimal]:
    """Parse Coinbase amount (may have € symbol)."""
    return io.read_decimal(value, comma="groups", drop="€$£")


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
        # 1.3.0 — a row with an amount, a fee or a reward value and no currency is left out with a notice, never read in a guessed currency. The rows it leaves out are reported with the shared notices (``RowSkips``).
        #         A Convert row (one coin swapped for another, no cash) is left out too, no longer imported as a buy that takes cash.
        #         The fee of a staking or rewards row is linked to its REWARD, as to a trade (IP-7a).
        # 1.1.0 — staking, rewards and learning income are REWARD rows at the Subtotal's value (project 79, STK-4a).
        # 1.2.0 — a trade's cash is the total without its fee, and the fee is linked to the trade.
        # 1.3.0, also — a fee that cannot be read stays inside the amount, with a ``charge_unreadable`` notice; a row whose amount does not hold it is left out whole.
        # 1.3.0, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        # 1.3.0, also — a row that ends too early is listed, no longer the reason the whole file is refused.
        return "1.3.0"

    @property
    def icon_url(self) -> str:
        return "https://www.coinbase.com/favicon.ico"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Coinbase format by checking for distinctive headers."""
        return io.first_line_has(file_path, ("timestamp", "transaction type", "asset", "quantity transacted", "price currency"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Coinbase CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []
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

                    type_cell = row.get(COL_TYPE, "")  # None when the row ends before it
                    tx_type_raw = (type_cell or "").strip().lower()
                    if type_cell is not None and not tx_type_raw:
                        continue

                    # Skip certain types
                    if any(skip in tx_type_raw for skip in SKIP_TYPES):
                        continue

                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue

                    # A swap of one coin for another moves no cash: left out, before its coin becomes an extracted asset.
                    if "convert" in tx_type_raw:
                        skips.unknown(row_num, row, "convert between assets not imported")
                        continue

                    # Map transaction type
                    tx_type = None
                    for pattern, mapped_type in TYPE_MAPPINGS.items():
                        if pattern in tx_type_raw:
                            tx_type = mapped_type
                            break

                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    # Parse date
                    tx_date = _parse_coinbase_datetime(row.get(COL_TIMESTAMP, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Get asset
                    asset = row.get(COL_ASSET, "").strip().upper()

                    # The Total holds the fee: a fee that cannot be read stays inside it, with a notice once the row is booked. A row with no
                    # cash of its own (a reward, an empty Total) would lose it, so it is left out whole.
                    fees = _parse_coinbase_amount(row.get(COL_FEES, ""))
                    fee_unreadable = io.fee_is_unreadable(row.get(COL_FEES), fees, None)
                    if fee_unreadable and (tx_type == TransactionType.REWARD or not _parse_coinbase_amount(row.get(COL_TOTAL, ""))):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue

                    # Parse amount
                    amount = _parse_coinbase_amount(row.get(COL_TOTAL, ""))
                    currency = row.get(COL_CURRENCY, "").strip().upper()

                    # Parse quantity
                    quantity = _parse_coinbase_amount(row.get(COL_QUANTITY, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # The figures the row's currency is for. A reward's Total is none (it moves no cash); its Subtotal, a fee and a cash
                    # amount are. Without any, the currency cell is not read.
                    figure = reward_unit_value(_parse_coinbase_amount(row.get(COL_SUBTOTAL, "")), quantity) is not None if tx_type == TransactionType.REWARD else bool(amount)
                    has_money = figure or bool(fees and fees > 0)
                    if has_money and skips.invalid_currency(row_num, row, currency):
                        continue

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

                    # A money figure without its currency is never guessed: the row is left out.
                    if not currency and has_money:
                        skips.unreadable(row_num, row, "missing currency")
                        continue

                    # Adjust signs per project rules
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and amount and amount > 0:
                        amount = -amount

                    # A reward in kind (REWARD): units with no cash, its value on receipt per unit from the Subtotal (decision
                    # S4-Q1), in the Price Currency. An empty Subtotal leaves the row to the user, with a blocking todo.
                    reward_value = None
                    if tx_type == TransactionType.REWARD:
                        unit_value = reward_unit_value(_parse_coinbase_amount(row.get(COL_SUBTOTAL, "")), quantity)
                        reward_value = Currency(code=currency, amount=unit_value) if unit_value is not None else None
                        amount = None  # a REWARD moves no cash

                    # The total includes the fee, which has its own row below.
                    if fees and fees > 0 and amount:
                        amount = cash_without_charge(amount, fees) or amount

                    tx_desc = f"{tx_type_raw}: {asset}" if asset else tx_type_raw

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

                    if fee_unreadable and created is not None:
                        warnings.append(io.charge_unreadable(row_num))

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
            "Coinbase file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=[*warnings, *skips.notices()],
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
