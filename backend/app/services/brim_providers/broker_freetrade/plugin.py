"""
Freetrade Broker Report Import Plugin.

This plugin parses CSV exports from Freetrade (UK broker).

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- ISO datetime format
- GBP as primary currency
- ISIN provided

**Supported Transaction Types:**
- ORDER (Buy/Sell) → BUY/SELL
- DIVIDEND → DIVIDEND
- TOP_UP → DEPOSIT
- WITHDRAWAL → WITHDRAWAL
- INTEREST_FROM_CASH → INTEREST
- FREESHARE_ORDER → REWARD (a free share: no cash, valued at its Price per Share in Account Currency)

**Dividend tax:** a dividend paid in the account currency, with tax withheld that the gross and ``Total Amount``
prove, is the gross amount with a ``TAX`` row linked to it. Any other dividend is its ``Total Amount``.

**Order charges:** on a buy or sell, ``Total Amount`` is the shares (in the account currency) plus ``Stamp Duty`` plus
``FX Fee Amount``. A charge above zero is its own row linked to the trade: ``Stamp Duty`` a ``TAX``, ``FX Fee Amount`` a
``FEE``, both in the account currency; the trade's cash is ``Total Amount`` without them. A zero, empty or unreadable cell
gives no row, and a total that cannot hold the charges leaves the trade as the file writes it.

**Columns:**
- Title: Asset name
- Type: Transaction type
- Timestamp: ISO datetime
- Account Currency: Currency code
- Total Amount: Transaction value
- Buy / Sell: Direction for orders
- Ticker: Asset symbol
- ISIN: Asset ISIN
- Quantity: Number of shares
- Price per Share in Account Currency: a free share's value on receipt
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
from backend.app.services.brim_providers._brim_io import charge_adds_up, reward_value_todo
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

# =============================================================================
# CONSTANTS
# =============================================================================

COL_TITLE = "Title"
COL_TYPE = "Type"
COL_TIMESTAMP = "Timestamp"
COL_CURRENCY = "Account Currency"
COL_AMOUNT = "Total Amount"
COL_DIRECTION = "Buy / Sell"
COL_TICKER = "Ticker"
COL_ISIN = "ISIN"
COL_QUANTITY = "Quantity"
COL_PRICE_ACCOUNT = "Price per Share in Account Currency"
COL_INSTRUMENT_CURRENCY = "Instrument Currency"
COL_STAMP_DUTY = "Stamp Duty"
COL_FX_FEE = "FX Fee Amount"
COL_DIVIDEND_GROSS = "Dividend Gross Distribution Amount"
COL_DIVIDEND_TAX = "Dividend Withheld Tax Amount"

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "order": None,  # Determined by Buy/Sell column
    # A free share is a reward in kind (project 79, STK-4a; decision S4-Q6): before 1.1.0 a BUY that took cash never spent
    "freeshare_order": TransactionType.REWARD,
    "dividend": TransactionType.DIVIDEND,
    "top_up": TransactionType.DEPOSIT,
    "withdrawal": TransactionType.WITHDRAWAL,
    "interest_from_cash": TransactionType.INTEREST,
}

# Types to skip
SKIP_TYPES = [
    "monthly_statement",
    "property",  # Stock property changes
]


def _parse_freetrade_datetime(value: str) -> Optional[date_type]:
    """Parse Freetrade ISO datetime format."""
    return io.read_date(value.strip().replace("Z", "")[:26], ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"))


def _parse_freetrade_number(value: str) -> Optional[Decimal]:
    """Parse Freetrade number."""
    return io.read_decimal(value, comma="unreadable")


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class FreetradeBrokerProvider(BRIMProvider):
    """Freetrade (UK broker) CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_freetrade"

    @property
    def provider_name(self) -> str:
        return "Freetrade"

    @property
    def description(self) -> str:
        return "Import transactions from Freetrade CSV export. Supports UK stocks, ETFs, dividends, and interest."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.4.0 — a row with an amount and no currency is left out with a notice, never read in a guessed currency. The rows it leaves out are reported with the shared notices (``RowSkips``).
        #         On a buy or sell, the Stamp Duty is a TAX and the FX Fee Amount a FEE, each linked to the trade; the trade no longer holds them.
        # 1.3.0 — a dividend withheld in full is imported; a negative one is never split.
        # 1.2.0 — a dividend in the account currency with tax withheld is gross, with a TAX linked to it.
        # 1.1.0 — a free share is a REWARD at its price per share, with no cash (project 79, STK-4a).
        # 1.4.0, also — a fee or a tax that cannot be read stays inside the amount, with a ``charge_unreadable`` notice.
        # 1.4.0, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.4.0"

    @property
    def icon_url(self) -> str:
        return "https://cdn.prod.website-files.com/66289cd2c30bc8d40bd60733/66f526a076ad61485c78771c_favicon.png"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Freetrade format by checking for distinctive headers."""
        return io.first_line_has(file_path, ("title", "type", "timestamp", "account currency", "buy / sell", "isin", "stamp duty"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Freetrade CSV export file."""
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

                    tx_type_raw = row.get(COL_TYPE, "").strip().lower()
                    if not tx_type_raw:
                        continue

                    # Skip certain types
                    if any(skip in tx_type_raw for skip in SKIP_TYPES):
                        continue

                    # Map transaction type
                    tx_type = TYPE_MAPPINGS.get(tx_type_raw)

                    # For ORDER type, determine from Buy/Sell column
                    if tx_type_raw == "order":
                        direction = row.get(COL_DIRECTION, "").strip().upper()
                        if direction == "BUY":
                            tx_type = TransactionType.BUY
                        elif direction == "SELL":
                            tx_type = TransactionType.SELL
                        else:
                            skips.unknown(row_num, row, f"unknown order direction: '{direction}'")
                            continue

                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    # Parse date
                    tx_date = _parse_freetrade_datetime(row.get(COL_TIMESTAMP, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Get asset info
                    ticker = row.get(COL_TICKER, "").strip()
                    isin = row.get(COL_ISIN, "").strip()
                    title = row.get(COL_TITLE, "").strip()

                    # Parse amount
                    amount = _parse_freetrade_number(row.get(COL_AMOUNT, ""))
                    currency = row.get(COL_CURRENCY, "").strip().upper()
                    # A free share's Total Amount is no figure (it moves no cash), its price is; a dividend of 0 is one withheld in full.
                    figure = _parse_freetrade_number(row.get(COL_PRICE_ACCOUNT, "")) if tx_type == TransactionType.REWARD else amount
                    has_money = figure is not None and (bool(figure) or tx_type in (TransactionType.REWARD, TransactionType.DIVIDEND))

                    # Asset required for some types
                    asset_id = None
                    asset_required = tx_type in [
                        TransactionType.BUY,
                        TransactionType.REWARD,
                        TransactionType.SELL,
                        TransactionType.DIVIDEND,
                    ]

                    if asset_required:
                        if not isin and not ticker:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset identifier")
                            continue
                    if has_money and skips.invalid_currency(row_num, row, currency):
                        continue
                    if asset_required:
                        asset_key = isin if isin else ticker

                        if asset_key in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset_key]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset_key] = asset_id

                            extracted_assets[asset_id] = {
                                "extracted_symbol": ticker if ticker else None,
                                "extracted_isin": isin if isin else None,
                                "extracted_name": title if title else None,
                            }

                            next_fake_id -= 1

                    if not currency and (amount is not None or (tx_type == TransactionType.REWARD and _parse_freetrade_number(row.get(COL_PRICE_ACCOUNT, "")) is not None)):
                        skips.unreadable(row_num, row, "missing currency")  # a money figure without its currency: the account's is never guessed
                        continue

                    # Parse quantity
                    quantity = _parse_freetrade_number(row.get(COL_QUANTITY, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # Adjust signs per project rules
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and amount and amount > 0:
                        amount = -amount
                    if tx_type == TransactionType.WITHDRAWAL and amount and amount > 0:
                        amount = -amount
                    # A free share (REWARD) moves no cash: its value on receipt is the file's price per share, per unit and
                    # verbatim, in the account currency. An empty price leaves the value to the user, with a blocking todo.
                    reward_value = None
                    if tx_type == TransactionType.REWARD:
                        unit_price = _parse_freetrade_number(row.get(COL_PRICE_ACCOUNT, ""))
                        reward_value = Currency(code=currency, amount=unit_price) if unit_price is not None else None
                        amount = None

                    # The dividend columns are in the instrument's currency: they split only a cash of that same currency.
                    # A cash of 0 is a dividend withheld in full; a negative one is left as it is.
                    withheld = None
                    charge_unreadable = False  # a charge the amount holds and the file does not let the plugin read
                    if tx_type == TransactionType.DIVIDEND and amount is not None and amount >= 0 and row.get(COL_INSTRUMENT_CURRENCY, "").strip().upper() == currency:
                        gross = _parse_freetrade_number(row.get(COL_DIVIDEND_GROSS, ""))
                        tax = _parse_freetrade_number(row.get(COL_DIVIDEND_TAX, ""))
                        if gross is not None and tax is not None and tax > 0 and charge_adds_up(gross, tax, amount):
                            amount, withheld = gross, tax
                        charge_unreadable = io.fee_is_unreadable(row.get(COL_DIVIDEND_TAX), tax, None) or (bool(tax) and io.fee_is_unreadable(row.get(COL_DIVIDEND_GROSS), gross, None))
                    elif tx_type == TransactionType.DIVIDEND and io.unknown_currency(row.get(COL_INSTRUMENT_CURRENCY)):
                        # Whether the tax is in the account's currency cannot be known: a tax the file writes stays inside the cash.
                        charge_unreadable = io.fee_is_unreadable(row.get(COL_DIVIDEND_TAX), _parse_freetrade_number(row.get(COL_DIVIDEND_TAX, "")), row.get(COL_INSTRUMENT_CURRENCY))

                    # A buy or sell: «Total Amount» holds the stamp duty and the FX fee (shares + both = total). Each one above zero
                    # is a row of its own, in the account currency; the trade keeps the rest. A figure that cannot hold them
                    # (``None``), or a cell that is empty or zero, leaves the row as the file writes it; so does an unreadable cell, with a notice.
                    order_charges: List[tuple] = []
                    if tx_type_raw == "order" and amount:
                        for column, charge_type, label, tag in ((COL_STAMP_DUTY, TransactionType.TAX, "Stamp Duty", "tax"), (COL_FX_FEE, TransactionType.FEE, "FX Fee", "fee")):
                            charge = _parse_freetrade_number(row.get(column, ""))
                            charge_unreadable = charge_unreadable or io.fee_is_unreadable(row.get(column), charge, None)
                            if charge is not None and charge > 0:
                                order_charges.append((charge, charge_type, label, tag))
                        if order_charges:
                            own = io.cash_without_charge(amount, sum((c[0] for c in order_charges), Decimal("0")))
                            if own is None:
                                order_charges = []
                            else:
                                amount = own

                    # DIVIDEND/INTEREST are pure cash — CSV may include a residual quantity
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

                    desc_str = f"{tx_type_raw}: {title}" if title else tx_type_raw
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
                        tags=["import", "freetrade"],
                    )
                    if created is not None and tx_type == TransactionType.REWARD and reward_value is None:
                        field_todos.append(reward_value_todo(len(transactions) - 1, row_num, ticker or isin))
                    if charge_unreadable and created is not None:
                        warnings.append(io.coded("charge_unreadable", f"Row {row_num}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement", row=row_num))
                    for charge, charge_type, label, tag in order_charges:
                        charge_description = f"{label}: {title}" if title else label
                        self._create_charge_of(
                            created,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=charge_description,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=charge_type,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-charge),
                            description=charge_description,
                            tags=["import", "freetrade", tag],
                        )
                    if withheld is not None:
                        tax_description = f"Dividend tax: {title}" if title else "Dividend tax"
                        self._create_charge_of(
                            created,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=tax_description,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.TAX,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-withheld),
                            description=tax_description,
                            tags=["import", "freetrade", "tax"],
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
            "Freetrade file parsed",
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
        return "/mkdocs/user/transactions/import/freetrade/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "freetrade"
