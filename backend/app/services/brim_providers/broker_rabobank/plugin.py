"""
Rabobank Broker Report Import Plugin.

Parses semicolon-separated Dutch CSV exports from Rabobank.

``Bedrag`` keeps the sign the file gives it: a row whose sign its type does not explain is left out with a warning. A negative
``Rente`` is interest charged: a ``FEE``. ``Dividendbelasting`` is a ``TAX``, linked to the one dividend of its day and ISIN.
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency, is_fiat_currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_PORTFOLIO = "Portefeuille"
COL_NAME = "Naam"
COL_DATE = "Datum"
COL_TYPE = "Type mutatie"
COL_MUTATION_CURRENCY = "Valuta mutatie"
COL_VOLUME = "Volume"
COL_PRICE = "Koers"
COL_PRICE_CURRENCY = "Valuta koers"
COL_COSTS = "Valuta kosten €"
COL_VALUE = "Waarde"
COL_AMOUNT = "Bedrag"
COL_ISIN = "Isin code"
COL_TIME = "Tijd"
COL_EXCHANGE = "Beurs"

EXPECTED_HEADER = [
    COL_PORTFOLIO,
    COL_NAME,
    COL_DATE,
    COL_TYPE,
    COL_MUTATION_CURRENCY,
    COL_VOLUME,
    COL_PRICE,
    COL_PRICE_CURRENCY,
    COL_COSTS,
    COL_VALUE,
    COL_AMOUNT,
    COL_ISIN,
    COL_TIME,
    COL_EXCHANGE,
]

#: The columns the plugin reads: a row that ends before one of them cannot be read.
READ_COLUMNS = (COL_NAME, COL_DATE, COL_TYPE, COL_MUTATION_CURRENCY, COL_VOLUME, COL_AMOUNT, COL_ISIN)


def _parse_rabobank_date(value: str) -> Optional[date_type]:
    """Parse Rabobank date (DD-MM-YYYY)."""
    return io.read_date(value.strip(), ("%d-%m-%Y",))


def _parse_rabobank_number(value: str) -> Optional[Decimal]:
    """Parse Rabobank Dutch decimal format."""
    return io.finite(io.read_decimal(value, comma="decimal", drop=r"€\s", dot_groups=True))


def _map_rabobank_type(value: str, amount: Decimal) -> Optional[TransactionType]:
    """Map Rabobank Dutch transaction type."""
    value_lower = value.lower().strip()
    if "verkoop fondsen" in value_lower or value_lower == "verkoop":
        return TransactionType.SELL
    if "koop fondsen" in value_lower or value_lower == "koop":
        return TransactionType.BUY
    if "dividendbelasting" in value_lower:  # before «dividend», which is inside it
        return TransactionType.TAX
    if "dividend" in value_lower:
        return TransactionType.DIVIDEND
    if "storting" in value_lower and "opname" in value_lower:
        return TransactionType.DEPOSIT if amount >= Decimal("0") else TransactionType.WITHDRAWAL
    if "storting" in value_lower:
        return TransactionType.DEPOSIT
    if "opname" in value_lower:
        return TransactionType.WITHDRAWAL
    if "kosten" in value_lower or "tarieven" in value_lower or "services" in value_lower:
        return TransactionType.FEE
    if "rente" in value_lower:
        # Interest charged is a cost: an INTEREST can only be money in.
        return TransactionType.FEE if amount < 0 else TransactionType.INTEREST
    return None


@register_provider(BRIMProviderRegistry)
class RabobankBrokerProvider(BRIMProvider):
    """Rabobank CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_rabobank"

    @property
    def provider_name(self) -> str:
        return "Rabobank"

    @property
    def description(self) -> str:
        return "Import transactions from Rabobank Dutch CSV export. Supports funds, dividends, deposits, withdrawals, fees, and interest."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://www.rabobank.com/static/msp/global-sites/rds/favicons/favicon-svg.svg"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/rabobank/"

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta); «no valid transactions» carries a code (``io.coded``);
        #   a sign the type does not explain is no longer turned round: the row is left out; interest charged is a FEE; the dividend tax is a TAX, linked to its dividend;
        #   a short row, a «NaN» or a currency that is none leaves out its row, no longer refuses the file.
        return "1.1.0"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Rabobank export via exact semicolon header."""
        if file_path.suffix.lower() != ".csv":
            return False
        try:
            with self._open_head(file_path, newline="") as f:
                header = next(csv.reader(f, delimiter=";"), [])
            return header == EXPECTED_HEADER
        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type sign rules, no nested logic
        """Parse Rabobank CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE
        dividends: Dict[Tuple[date_type, str], List[TXCreateItem]] = {}
        dividend_taxes: List[Tuple[int, str, TXCreateItem]] = []  # (row, ISIN, TAX), linked once every row is read

        try:
            with self._open_text(file_path, newline="") as f:
                reader = csv.DictReader(f, delimiter=";")
                skips.set_headers(reader.fieldnames)

                if reader.fieldnames != EXPECTED_HEADER:
                    raise BRIMParseError("Unexpected Rabobank CSV header", details={"code": "header_mismatch"})

                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue

                    amount = _parse_rabobank_number(row.get(COL_AMOUNT, ""))
                    if amount is None:
                        skips.unreadable(row_num, row, "invalid amount")
                        continue

                    tx_type_raw = row.get(COL_TYPE, "").strip()
                    tx_type = _map_rabobank_type(tx_type_raw, amount)
                    if not tx_type:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    tx_date = _parse_rabobank_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    # A sign the type does not explain is never turned round (question 8, 15/12/2026).
                    if not io.cash_sign_fits(tx_type, amount):
                        skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                        continue

                    name = row.get(COL_NAME, "").strip()
                    isin = row.get(COL_ISIN, "").strip()
                    quantity = _parse_rabobank_number(row.get(COL_VOLUME, ""))
                    if quantity is None:
                        if tx_type in (TransactionType.BUY, TransactionType.SELL):
                            skips.unreadable(row_num, row, "invalid volume")
                            continue
                        quantity = Decimal("0")
                    currency = row.get(COL_MUTATION_CURRENCY, "EUR").strip().upper() or "EUR"
                    if not is_fiat_currency(currency):
                        skips.unreadable(row_num, row, f"invalid currency: '{currency}'")
                        continue

                    asset_id = None
                    if io.requires_asset(tx_type) or (tx_type == TransactionType.TAX and isin):
                        if not isin:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires ISIN")
                            continue

                        if isin in asset_to_fake_id:
                            asset_id = asset_to_fake_id[isin]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[isin] = asset_id
                            extracted_assets[asset_id] = {
                                "extracted_symbol": None,
                                "extracted_isin": isin,
                                "extracted_name": name if name else None,
                            }
                            next_fake_id -= 1

                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity  # the word gives the direction
                    if tx_type not in (TransactionType.BUY, TransactionType.SELL):
                        quantity = Decimal("0")

                    description = f"{tx_type_raw}: {name}" if name else tx_type_raw
                    created = self._create_transaction(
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
                        tags=["import", "rabobank"],
                    )
                    if created is not None and tx_type == TransactionType.DIVIDEND:
                        dividends.setdefault((tx_date, isin), []).append(created)
                    if created is not None and tx_type == TransactionType.TAX:
                        dividend_taxes.append((row_num, isin, created))

                # The file names no order nor dividend on a tax: its day and ISIN prove it, and only with a single dividend.
                for tax_row, isin, tax in dividend_taxes:
                    candidates = dividends.get((tax.date, isin), [])
                    if len(candidates) == 1:
                        self._link_existing_charge(tax, candidates[0], transactions, row_num=tax_row)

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
            for fake_id, info in extracted_assets.items()
        }

        logger.info(
            "Rabobank file parsed",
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
    def test_file_pattern(self) -> Optional[str]:
        return "rabobank"
