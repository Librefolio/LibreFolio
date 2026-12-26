"""
Disnat Broker Report Import Plugin.

Parses comma-delimited CSV exports from Disnat (Desjardins, Canada).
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

COL_TRADE_DATE = "Date de transaction"
COL_SETTLEMENT_DATE = "Date de règlement"
COL_TYPE = "Type de transaction"
COL_SYMBOL = "Symbole"
COL_DESCRIPTION = "Description"
COL_QUANTITY = "Quantité"
COL_AMOUNT = "Montant de l'opération"
COL_CURRENCY = "Devise du compte"

CURRENCY_ALIASES = {"CAN": "CAD"}


def _clean_cell(value: Optional[str]) -> str:
    value = (value or "").strip()
    return "" if value == "-" else value


def _parse_disnat_date(value: str) -> Optional[date_type]:
    return io.read_date(_clean_cell(value), ("%Y-%m-%d",))


def _parse_disnat_number(value: str) -> Optional[Decimal]:
    return io.read_decimal(_clean_cell(value), comma="decimal", drop=" ")


def _map_transaction_type(value: str) -> Optional[TransactionType]:
    normalized = io.fold_accents(value)
    if normalized.startswith("achat"):
        return TransactionType.BUY
    if normalized.startswith("vente"):
        return TransactionType.SELL
    if normalized.startswith("dividende"):
        return TransactionType.DIVIDEND
    if normalized.startswith("taxe") or normalized.startswith("retenue"):
        return TransactionType.TAX
    if normalized.startswith("depot"):
        return TransactionType.DEPOSIT
    if normalized.startswith("retrait"):
        return TransactionType.WITHDRAWAL
    if normalized.startswith("frais") or normalized.startswith("commission"):
        return TransactionType.FEE
    if normalized.startswith("interet"):
        return TransactionType.INTEREST
    return None


def _normalize_currency(value: str) -> str:
    code = _clean_cell(value).upper() or "CAD"
    return CURRENCY_ALIASES.get(code, code)


@register_provider(BRIMProviderRegistry)
class DisnatBrokerProvider(BRIMProvider):
    """Disnat CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_disnat"

    @property
    def provider_name(self) -> str:
        return "Disnat"

    @property
    def description(self) -> str:
        return "Import transactions from Disnat CSV export. Supports trades, dividends, taxes, cash movements, fees, and interest."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://disnat.com/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/disnat/"

    @property
    def plugin_version(self) -> str:
        # 1.0.2 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta).
        # 1.0.1 — the warnings carry a code and their values (``io.coded``), their text unchanged.
        # 1.0.2, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.0.2"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Disnat format by checking distinctive French/Canadian CSV headers."""
        return io.first_line_has(file_path, ("date de transaction", "date de règlement", "type de transaction", "classe d'actif", "montant de l'opération", "devise du compte"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Disnat CSV export file."""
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
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift

                    tx_type_raw = _clean_cell(row.get(COL_TYPE))
                    if not tx_type_raw:
                        skips.unreadable(row_num, row, "empty transaction type")
                        continue

                    tx_type = _map_transaction_type(tx_type_raw)
                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    tx_date = _parse_disnat_date(row.get(COL_TRADE_DATE) or "") or _parse_disnat_date(row.get(COL_SETTLEMENT_DATE) or "")
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    amount = io.normalize_cash_sign(tx_type, _parse_disnat_number(row.get(COL_AMOUNT) or ""))
                    if amount is None or amount == 0:
                        skips.unreadable(row_num, row, f"missing cash amount for '{tx_type_raw}'")
                        continue

                    quantity = _parse_disnat_number(row.get(COL_QUANTITY) or "") or Decimal("0")
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type not in (TransactionType.BUY, TransactionType.SELL):
                        if tx_type in (TransactionType.DIVIDEND, TransactionType.INTEREST) and quantity != 0:
                            warnings.append(io.coded("row_discarded_quantity", f"Row {row_num}: discarded quantity for {tx_type.value}", row=row_num, type=tx_type.value))
                        quantity = Decimal("0")

                    currency = _normalize_currency(row.get(COL_CURRENCY) or "")
                    if skips.invalid_currency(row_num, row, currency):
                        continue
                    symbol = _clean_cell(row.get(COL_SYMBOL))
                    description_text = _clean_cell(row.get(COL_DESCRIPTION))

                    asset_id = None
                    if io.requires_asset(tx_type) or (io.may_link_asset(tx_type) and symbol):
                        if not symbol:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset symbol")
                            continue
                        if symbol in asset_to_fake_id:
                            asset_id = asset_to_fake_id[symbol]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[symbol] = asset_id
                            extracted_assets_raw[asset_id] = {
                                "extracted_symbol": symbol,
                                "extracted_isin": None,
                                "extracted_name": description_text if description_text else None,
                            }
                            next_fake_id -= 1

                    description = f"{tx_type_raw}: {description_text}" if description_text else tx_type_raw
                    self._create_transaction(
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
                        tags=["import", "disnat"],
                    )
        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        extracted_assets = {
            fake_id: BRIMExtractedAssetInfo(
                extracted_symbol=info.get("extracted_symbol"),
                extracted_isin=info.get("extracted_isin"),
                extracted_name=info.get("extracted_name"),
            )
            for fake_id, info in extracted_assets_raw.items()
        }

        logger.info("Disnat file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))
        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets)

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "disnat"
