"""
Relai Broker Report Import Plugin.

This plugin parses CSV exports from Relai. Relai reports Bitcoin-only buys and
sells with fiat cash and a separate fee column.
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

COL_DATE = "Date"
COL_TYPE = "Transaction Type"
COL_BTC_AMOUNT = "BTC Amount"
COL_CURRENCY_PAIR = "Currency Pair"
COL_FIAT_AMOUNT = "Fiat Amount (excl. fees)"
COL_FIAT_CURRENCY = "Fiat Currency"
COL_FEE = "Fee"
COL_FEE_CURRENCY = "Fee Currency"
COL_OPERATION_ID = "Operation ID"


def _parse_relai_datetime(value: str) -> Optional[date_type]:
    """Parse Relai ISO-Z datetime."""
    return io.read_iso_date(value.strip(), date_z=True)


@register_provider(BRIMProviderRegistry)
class RelaiBrokerProvider(BRIMProvider):
    """Relai Bitcoin CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_relai"

    @property
    def provider_name(self) -> str:
        return "Relai"

    @property
    def description(self) -> str:
        return "Import Bitcoin buys and sells from Relai CSV export, including separate fee transactions."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://relai.app/app/uploads/2023/06/cropped-App-icon-32x32.png"

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — a fee is linked to the booking of its own row (project 66, P4); 1.0.0 was the base default.
        # 1.1.1 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta); «no valid transactions» carries a code (``io.coded``).
        # 1.1.1, also — a row whose fee or tax cannot be read is left out whole, no longer imported without it.
        # 1.1.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.1.1"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/relai/"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Relai format by distinctive headers."""
        return io.first_line_has(file_path, ("transaction type", "btc amount", "currency pair", "fiat amount (excl. fees)", "fiat currency"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and fee handling, no nested logic
        """Parse Relai CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, BRIMExtractedAssetInfo] = {FAKE_ASSET_ID_BASE: BRIMExtractedAssetInfo(extracted_symbol="BTC", extracted_isin=None, extracted_name="BTC (Crypto)")}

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
                    if tx_type_raw not in ("buy", "sell"):
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    tx_date = _parse_relai_datetime(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    btc_amount = io.to_decimal_symbols(row.get(COL_BTC_AMOUNT, ""))
                    fiat_amount = io.to_decimal_symbols(row.get(COL_FIAT_AMOUNT, ""))
                    fiat_currency = row.get(COL_FIAT_CURRENCY, "").strip().upper()
                    if btc_amount is None or btc_amount == 0:
                        skips.unreadable(row_num, row, "missing BTC amount")
                        continue
                    if fiat_amount is None or fiat_amount == 0 or not fiat_currency:
                        skips.unreadable(row_num, row, "missing fiat amount or currency")
                        continue
                    if skips.invalid_currency(row_num, row, fiat_currency):
                        continue
                    # The fiat amount is without the fee: a row whose fee cannot be read is left out whole.
                    fee_amount = io.to_decimal_symbols(row.get(COL_FEE, ""))
                    if io.fee_is_unreadable(row.get(COL_FEE), fee_amount, row.get(COL_FEE_CURRENCY)):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue

                    operation_id = row.get(COL_OPERATION_ID, "").strip()
                    desc_suffix = f" ({operation_id})" if operation_id else ""
                    tx_type = TransactionType.BUY if tx_type_raw == "buy" else TransactionType.SELL
                    quantity = abs(btc_amount) if tx_type == TransactionType.BUY else -abs(btc_amount)
                    cash_amount = -abs(fiat_amount) if tx_type == TransactionType.BUY else abs(fiat_amount)
                    booking = self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"{tx_type_raw}: BTC",
                        broker_id=broker_id,
                        asset_id=FAKE_ASSET_ID_BASE,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code=fiat_currency, amount=cash_amount),
                        description=f"{tx_type_raw}: BTC{desc_suffix}",
                        tags=["import", "relai", "crypto"],
                    )

                    fee_currency = row.get(COL_FEE_CURRENCY, "").strip().upper() or fiat_currency
                    if fee_amount and fee_amount > 0:
                        self._create_charge_of(
                            booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context="Fee: BTC",
                            broker_id=broker_id,
                            asset_id=FAKE_ASSET_ID_BASE,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=fee_currency, amount=-abs(fee_amount)),
                            description=f"Fee: BTC{desc_suffix}",
                            tags=["import", "relai", "fee"],
                        )

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        logger.info("Relai file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))

        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets)

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "relai"
