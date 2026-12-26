"""
Finpension Broker Report Import Plugin.

This plugin parses CSV exports from Finpension (Swiss pension platform).

**File Format Characteristics:**
- First line: column headers
- Separator: semicolon (;)
- Swiss format
- CHF as primary currency
- ISIN provided

**Supported Transaction Types:**
- Buy → BUY
- Sell → SELL
- Interests → INTEREST
- Dividend → DIVIDEND
- Flat-rate administrative fee → FEE
- Deposit → DEPOSIT

**Columns:**
- Date: YYYY-MM-DD
- Category: Transaction type
- Asset Name: Full asset name
- ISIN: Asset ISIN
- Number of Shares: Quantity
- Cash Flow: Amount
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

COL_DATE = "Date"
COL_CATEGORY = "Category"
COL_ASSET_NAME = "Asset Name"
COL_ISIN = "ISIN"
COL_SHARES = "Number of Shares"
COL_CASH_FLOW = "Cash Flow"

# Type mapping
TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy": TransactionType.BUY,
    "sell": TransactionType.SELL,
    "interests": TransactionType.INTEREST,
    "dividend": TransactionType.DIVIDEND,
    "dividend and interest distributions": TransactionType.DIVIDEND,
    "flat-rate administrative fee": TransactionType.FEE,
    "flat-rate administration fee": TransactionType.FEE,
    "deposit": TransactionType.DEPOSIT,
    "portfolio transaction": TransactionType.BUY,
    "transfer vested benefits": TransactionType.DEPOSIT,
    "withdrawal": TransactionType.WITHDRAWAL,
}


def _parse_finpension_date(value: str) -> Optional[date_type]:
    """Parse Finpension date format (YYYY-MM-DD)."""
    return io.read_date(value.strip(), ("%Y-%m-%d",))


def _parse_finpension_number(value: str) -> Optional[Decimal]:
    """Parse Finpension number."""
    return io.read_decimal(value, comma="unreadable")


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class FinpensionBrokerProvider(BRIMProvider):
    """Finpension (Swiss pension) CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_finpension"

    @property
    def provider_name(self) -> str:
        return "Finpension"

    @property
    def description(self) -> str:
        return "Import transactions from Finpension CSV export. Supports Swiss pension fund investments."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> str:
        return "https://www.finpension.ch/favicon.ico"

    @property
    def plugin_version(self) -> str:
        # 1.1.1 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta); «no valid transactions» carries a code (``io.coded``).
        return "1.1.1"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Finpension format by checking for distinctive headers."""
        # The semicolon is part of the recognition: the export is semicolon-separated.
        return io.first_line_has(file_path, (";", "date", "category", "asset name", "isin", "number of shares", "cash flow"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Finpension CSV export file."""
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

                    category = row.get(COL_CATEGORY, "").strip().lower()
                    if not category:
                        continue

                    # Map transaction type
                    tx_type = TYPE_MAPPINGS.get(category)

                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown category: '{category}'")
                        continue

                    # Parse date
                    tx_date = _parse_finpension_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # Get asset info
                    asset_name = row.get(COL_ASSET_NAME, "").strip()
                    isin = row.get(COL_ISIN, "").strip()

                    # Asset required for some types
                    asset_id = None
                    asset_required = tx_type in [
                        TransactionType.BUY,
                        TransactionType.SELL,
                        TransactionType.DIVIDEND,
                    ]
                    # FEE rows ("flat-rate administrative fee") are normally
                    # account-level with no asset info, but link when the
                    # source row does carry an ISIN/asset name.
                    asset_optional = tx_type in [TransactionType.FEE, TransactionType.TAX]

                    if asset_required or (asset_optional and (isin or asset_name)):
                        if not isin and not asset_name:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset")
                            continue

                        asset_key = isin if isin else asset_name

                        if asset_key in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset_key]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset_key] = asset_id

                            extracted_assets[asset_id] = {
                                "extracted_symbol": None,
                                "extracted_isin": isin if isin else None,
                                "extracted_name": asset_name if asset_name else None,
                            }

                            next_fake_id -= 1

                    # Parse amount
                    amount = _parse_finpension_number(row.get(COL_CASH_FLOW, ""))

                    # Parse quantity
                    quantity = _parse_finpension_number(row.get(COL_SHARES, ""))
                    if quantity is None:
                        quantity = Decimal("0")

                    # Finpension already has correct signs

                    # Create transaction
                    self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"{category}: {asset_name}" if asset_name else category,
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code="CHF", amount=amount) if amount else None,
                        description=f"{category}: {asset_name}" if asset_name else category,
                        tags=["import", "finpension"],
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
            "Finpension file parsed",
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
        return "/mkdocs/user/transactions/import/finpension/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "finpension"

    @property
    def test_file_patterns(self) -> List[str]:
        """Filename patterns for all Finpension export variants."""
        return ["finpension", "finpension-bvg"]
