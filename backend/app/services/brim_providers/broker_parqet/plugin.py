"""
Parqet Broker Report Import Plugin.

This plugin parses semicolon-delimited CSV exports from Parqet.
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

COL_DATETIME = "datetime"
COL_PRICE = "price"
COL_SHARES = "shares"
COL_AMOUNT = "amount"
COL_TAX = "tax"
COL_FEE = "fee"
COL_TYPE = "type"
COL_BROKER = "broker"
COL_ASSETTYPE = "assettype"
COL_IDENTIFIER = "identifier"
COL_WKN = "wkn"
COL_CURRENCY = "currency"
COL_HOLDINGNAME = "holdingname"

TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "buy": TransactionType.BUY,
    "sell": TransactionType.SELL,
    "dividend": TransactionType.DIVIDEND,
    "transferin": TransactionType.DEPOSIT,
    "deposit": TransactionType.DEPOSIT,
    "transferout": TransactionType.WITHDRAWAL,
    "interest": TransactionType.INTEREST,
}


def _parse_parqet_date(value: str) -> Optional[date_type]:
    """Parse Parqet ISO datetime."""
    return io.read_iso_date(value.strip(), date_z=True)


def _parse_parqet_number(value: str) -> Optional[Decimal]:
    """Parse Parqet comma-decimal number."""
    return io.read_decimal(value, comma="decimal", dot_groups=True)


def _normalize_parqet_header(value: Optional[str]) -> str:
    return (value or "").strip().strip('"').strip()


def _normalize_parqet_row(row: Dict[Optional[str], Optional[str]]) -> Dict[str, str]:
    normalized: Dict[str, str] = {}
    for key, value in row.items():
        normalized_key = _normalize_parqet_header(key)
        if normalized_key:
            normalized[normalized_key] = (value or "").strip()
    return normalized


@register_provider(BRIMProviderRegistry)
class ParqetBrokerProvider(BRIMProvider):
    """Parqet CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_parqet"

    @property
    def provider_name(self) -> str:
        return "Parqet"

    @property
    def description(self) -> str:
        return "Import transactions from Parqet CSV export. Parqet is an aggregator; underlying broker names are kept in transaction descriptions."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://parqet.com/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/parqet/"

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — project 66, P4: a fee or a tax is linked to the booking of its own row.
        # 1.1.1 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta); «no valid transactions» carries a code (``io.coded``).
        # 1.1.1, also — a row whose fee or tax cannot be read is left out whole, no longer imported without it.
        # 1.1.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.1.1"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "parqet"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=1)
            header = content.splitlines()[0].lower() if content else ""
            return all(marker in header for marker in ['"identifier"', '"holdingname"', '"assettype"'])
        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type sign dispatch, no nested logic
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets_raw: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)
                normalized_headers = {_normalize_parqet_header(header) for header in reader.fieldnames or []}
                required_headers = {COL_IDENTIFIER, COL_HOLDINGNAME, COL_ASSETTYPE}
                if not required_headers.issubset(normalized_headers):
                    raise BRIMParseError("Parqet CSV header mismatch", details={"code": "header_mismatch"})

                for raw_row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    row = _normalize_parqet_row(raw_row)

                    type_raw = row.get(COL_TYPE, "").strip()
                    tx_type = TYPE_MAPPINGS.get(type_raw.lower())
                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{type_raw}'")
                        continue

                    tx_date = _parse_parqet_date(row.get(COL_DATETIME, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    amount = _parse_parqet_number(row.get(COL_AMOUNT, ""))
                    if amount is None:
                        skips.unreadable(row_num, row, "invalid amount")
                        continue

                    shares = _parse_parqet_number(row.get(COL_SHARES, "")) or Decimal("0")
                    price = _parse_parqet_number(row.get(COL_PRICE, ""))
                    tax = _parse_parqet_number(row.get(COL_TAX, ""))
                    fee = _parse_parqet_number(row.get(COL_FEE, ""))
                    # Both are money beside the amount: a row whose tax or fee cannot be read is left out whole.
                    if io.fee_is_unreadable(row.get(COL_TAX), tax, None):
                        skips.unreadable(row_num, row, "invalid tax")
                        continue
                    if io.fee_is_unreadable(row.get(COL_FEE), fee, None):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue
                    currency = row.get(COL_CURRENCY, "").strip().upper() or "EUR"
                    if skips.invalid_currency(row_num, row, currency):
                        continue
                    identifier = row.get(COL_IDENTIFIER, "").strip()
                    wkn = row.get(COL_WKN, "").strip()
                    holding_name = row.get(COL_HOLDINGNAME, "").strip()
                    broker_name = row.get(COL_BROKER, "").strip()

                    asset_id = None
                    asset_required = tx_type in (TransactionType.BUY, TransactionType.SELL, TransactionType.DIVIDEND)
                    asset_optional = tx_type == TransactionType.INTEREST

                    if asset_required and not identifier:
                        skips.unreadable(row_num, row, f"{tx_type.value} requires identifier or ISIN")
                        continue

                    if asset_required or (asset_optional and identifier):
                        asset_key = identifier
                        if asset_key in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset_key]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset_key] = asset_id
                            extracted_name = f"{holding_name} (WKN {wkn})" if holding_name and wkn else holding_name or None
                            extracted_assets_raw[asset_id] = {
                                "extracted_symbol": None,
                                "extracted_isin": identifier,
                                "extracted_name": extracted_name,
                            }
                            next_fake_id -= 1

                    if tx_type == TransactionType.BUY:
                        quantity = abs(shares)
                        amount = -abs(amount)
                    elif tx_type == TransactionType.SELL:
                        quantity = -abs(shares)
                        amount = abs(amount)
                    elif tx_type in (TransactionType.DIVIDEND, TransactionType.INTEREST, TransactionType.DEPOSIT):
                        quantity = Decimal("0")
                        amount = abs(amount)
                    else:
                        quantity = Decimal("0")
                        amount = -abs(amount)

                    description_parts = [f"Parqet {type_raw}"]
                    if broker_name:
                        description_parts.append(f"underlying broker: {broker_name}")
                    if holding_name:
                        description_parts.append(holding_name)
                    if wkn:
                        description_parts.append(f"WKN {wkn}")
                    if price is not None:
                        description_parts.append(f"price={price}")
                    description = " | ".join(description_parts)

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
                        tags=["import", "parqet"],
                    )

                    if tax:
                        self._create_charge_of(
                            booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"Parqet tax: {description}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.TAX,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-abs(tax)),
                            description=f"Parqet tax: {description}",
                            tags=["import", "parqet", "tax"],
                        )

                    if fee:
                        self._create_charge_of(
                            booking,  # project 66 P4: linked to the booking of its own row; free when that booking was refused
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"Parqet fee: {description}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-abs(fee)),
                            description=f"Parqet fee: {description}",
                            tags=["import", "parqet", "fee"],
                        )

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except BRIMParseError:
            raise
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        extracted_assets_typed: Dict[int, BRIMExtractedAssetInfo] = {
            fake_id: BRIMExtractedAssetInfo(
                extracted_symbol=info.get("extracted_symbol"),
                extracted_isin=info.get("extracted_isin"),
                extracted_name=info.get("extracted_name"),
            )
            for fake_id, info in extracted_assets_raw.items()
        }

        logger.info(
            "Parqet file parsed",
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
