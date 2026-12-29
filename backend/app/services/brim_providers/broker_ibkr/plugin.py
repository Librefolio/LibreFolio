"""
Interactive Brokers (IBKR) Report Import Plugin.

This plugin parses CSV exports from Interactive Brokers.

**File Format Characteristics:**
- First line: column headers (quoted)
- All values are quoted
- Separator: comma
- Date format: YYYYMMDD
- Multi-currency support

**Supported Transaction Types:**
- BUY → BUY
- SELL → SELL
- Commission tracked in IBCommission column → FEE

**Columns:**
- Buy/Sell: Transaction direction
- TradeDate: Date (YYYYMMDD)
- ISIN: Asset ISIN
- Quantity: Number of shares (negative for sell)
- TradeMoney: Total trade value
- CurrencyPrimary: Currency
- IBCommission: Broker commission
- IBCommissionCurrency: Commission currency
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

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

COL_DIRECTION = "Buy/Sell"
COL_DATE = "TradeDate"
COL_ISIN = "ISIN"
COL_QUANTITY = "Quantity"
COL_TRADE_MONEY = "TradeMoney"
COL_CURRENCY = "CurrencyPrimary"
COL_COMMISSION = "IBCommission"
COL_COMMISSION_CURRENCY = "IBCommissionCurrency"


def _parse_ibkr_date(value: str) -> Optional[date_type]:
    """Parse IBKR date format (YYYYMMDD)."""
    return io.read_date(value.strip().replace('"', ""), ("%Y%m%d",))


def _parse_ibkr_number(value: str) -> Optional[Decimal]:
    """Parse IBKR number (quoted, US format)."""
    return io.read_decimal(value, comma="unreadable", drop='"')


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class IBKRBrokerProvider(BRIMProvider):
    """
    Interactive Brokers (IBKR) CSV export import plugin.
    """

    @property
    def provider_code(self) -> str:
        return "broker_ibkr"

    @property
    def provider_name(self) -> str:
        return "Interactive Brokers"

    @property
    def description(self) -> str:
        return "Import trades from Interactive Brokers CSV export. Supports stocks, ETFs, and FX trades with commissions."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> str:
        """Interactive Brokers logo."""
        return "https://www.interactivebrokers.com/favicon.ico"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect IBKR format by checking for distinctive quoted headers."""
        # IBKR quotes its headers: the quotes are part of what is looked for.
        return io.first_line_has(file_path, ('"buy/sell"', '"tradedate"', '"isin"', '"ibcommission"'))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse IBKR CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        skips = io.RowSkips()

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift

                    direction = row.get(COL_DIRECTION, "").strip().upper().replace('"', "")
                    if not direction:
                        continue

                    # Map direction to type
                    if direction == "BUY":
                        tx_type = TransactionType.BUY
                    elif direction == "SELL":
                        tx_type = TransactionType.SELL
                    else:
                        skips.unknown(row_num, row, f"unknown direction: '{direction}'")
                        continue

                    # Parse date
                    tx_date = _parse_ibkr_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Get ISIN
                    isin = row.get(COL_ISIN, "").strip().replace('"', "")

                    # Handle FX trades (no ISIN, negative large quantity)
                    quantity = _parse_ibkr_number(row.get(COL_QUANTITY, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    if not isin:
                        # This might be an FX trade, which the plugin does not import yet (W-B87): listed, so the user adds it by hand.
                        skips.unknown(row_num, row, "no ISIN (likely a currency trade): not imported")
                        continue

                    # Parse amount
                    trade_money = _parse_ibkr_number(row.get(COL_TRADE_MONEY, ""))
                    currency = row.get(COL_CURRENCY, "USD").strip().upper().replace('"', "")
                    if not currency:
                        currency = "USD"

                    # The commission is money beside TradeMoney: a row whose commission cannot be read is left out whole.
                    commission = _parse_ibkr_number(row.get(COL_COMMISSION, ""))
                    comm_currency = row.get(COL_COMMISSION_CURRENCY, "").strip().upper().replace('"', "") or currency
                    if trade_money and skips.invalid_currency(row_num, row, currency):
                        continue
                    if io.fee_is_unreadable(row.get(COL_COMMISSION), commission, comm_currency):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue

                    # Get or create fake asset ID
                    if isin in asset_to_fake_id:
                        asset_id = asset_to_fake_id[isin]
                    else:
                        asset_id = next_fake_id
                        asset_to_fake_id[isin] = asset_id

                        extracted_assets[asset_id] = {
                            "extracted_symbol": None,
                            "extracted_isin": isin,
                            "extracted_name": None,
                        }

                        next_fake_id -= 1

                    # Adjust signs
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type == TransactionType.BUY and trade_money and trade_money > 0:
                        trade_money = -trade_money

                    # Create main transaction
                    booking = self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"IBKR {direction}: {isin}",
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code=currency, amount=trade_money) if trade_money else None,
                        description=f"IBKR {direction}: {isin}",
                        tags=["import", "ibkr"],
                    )

                    # Handle commission as separate FEE transaction
                    if commission and commission != 0:
                        self._create_charge_of(
                            booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"IBKR commission: {isin}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=comm_currency, amount=commission),
                            description=f"IBKR commission: {isin}",
                            tags=["import", "ibkr", "commission"],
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
            "IBKR file parsed",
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
    def plugin_version(self) -> str:
        # 1.1.0 — the rows left out (no ISIN, unknown direction, unreadable date) are listed in shared notices with the link to open an issue (W-B87).
        # 1.2.0 — project 66, P4: a fee or a tax is linked to the booking of its own row.
        # 1.2.1 — «no valid transactions» carries a code (``io.coded``), its text unchanged.
        # 1.2.1, also — a row whose fee or tax cannot be read is left out whole, no longer imported without it.
        # 1.2.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.2.1"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/ibkr/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "ibkr"
