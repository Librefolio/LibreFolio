"""
BUX Broker Report Import Plugin.

Parses comma-delimited CSV exports from BUX.

A dividend whose gross, tax and net columns add up is the gross amount, with a ``TAX`` row linked to it. Any other
dividend is its net amount.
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
from backend.app.services.brim_providers._brim_io import charge_adds_up
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_TIME = "Transaction Time (CET)"
COL_CATEGORY = "Transaction Category"
COL_TYPE = "Transaction Type"
COL_AMOUNT = "Transaction Amount"
COL_CURRENCY = "Transaction Currency"
COL_CASH_BALANCE = "Cash Balance Amount"
COL_ASSET_ID = "Asset Id"
COL_ASSET_NAME = "Asset Name"
COL_QUANTITY = "Asset Quantity"
COL_DIVIDEND_CURRENCY = "Dividend Currency"
COL_DIVIDEND_NET = "Dividend Net Amount"
COL_DIVIDEND_GROSS = "Dividend Gross Amount"
COL_DIVIDEND_TAX = "Dividend Tax Amount"
COL_DESCRIPTION = "Transaction Description"


def _parse_bux_datetime(value: str) -> Optional[date_type]:
    return io.read_date(value.strip()[:26], ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_bux_number(value: str) -> Optional[Decimal]:
    return io.read_decimal(value, comma="groups")


def _is_currency_code(value: str) -> bool:
    value = value.strip()
    return len(value) == 3 and value.isalpha()


def _map_transaction_type(tx_type: str, category: str) -> Optional[TransactionType]:
    text = f"{tx_type} {category}".lower()
    if "buy trade" in text:
        return TransactionType.BUY
    if "sell trade" in text:
        return TransactionType.SELL
    if "sepa deposit" in text or "deposit" in text:
        return TransactionType.DEPOSIT
    if "withdrawal" in text:
        return TransactionType.WITHDRAWAL
    if "dividend" in text:
        return TransactionType.DIVIDEND
    if "fee" in text:
        return TransactionType.FEE
    return None


def _row_amount_currency(row: Dict[str, str], tx_type: TransactionType) -> tuple[Optional[Decimal], Optional[str]]:
    """The row's cash amount and its currency code; the code is ``None`` when the file gives none that reads as a code (never guessed)."""
    if tx_type == TransactionType.DIVIDEND:
        amount = _parse_bux_number(row.get(COL_DIVIDEND_NET, ""))
        currency = (row.get(COL_DIVIDEND_CURRENCY) or "").strip().upper()
        if amount is not None and currency:
            return amount, currency

    amount = _parse_bux_number(row.get(COL_AMOUNT, ""))
    currency = (row.get(COL_CURRENCY) or "").strip().upper()

    if amount is None and not _is_currency_code(currency):
        shifted_amount = _parse_bux_number(currency)
        shifted_currency = (row.get(COL_CASH_BALANCE) or "").strip().upper()
        if shifted_amount is not None and _is_currency_code(shifted_currency):
            return shifted_amount, shifted_currency

    return amount, currency if _is_currency_code(currency) else None


def _gross_and_tax(row: Dict[str, str]) -> Optional[tuple[Decimal, Decimal]]:
    """A dividend's gross amount and tax, both positive, when the row's columns prove them: gross less tax is the net."""
    if not (row.get(COL_DIVIDEND_CURRENCY) or "").strip():
        return None
    gross = _parse_bux_number(row.get(COL_DIVIDEND_GROSS) or "")
    tax = _parse_bux_number(row.get(COL_DIVIDEND_TAX) or "")
    net = _parse_bux_number(row.get(COL_DIVIDEND_NET) or "")
    if gross is None or not tax or net is None or not charge_adds_up(gross, tax, net):
        return None
    return abs(gross), abs(tax)


def _tax_unreadable(row: Dict[str, str]) -> bool:
    """Whether a dividend writes a tax that cannot be split from its net amount because one of its figures is no number."""
    if not (row.get(COL_DIVIDEND_CURRENCY) or "").strip():
        return False
    tax_cell = row.get(COL_DIVIDEND_TAX)
    tax = _parse_bux_number(tax_cell or "")
    if io.fee_is_unreadable(tax_cell, tax, None):
        return True
    return bool(tax) and any(io.fee_is_unreadable(row.get(column), _parse_bux_number(row.get(column) or ""), None) for column in (COL_DIVIDEND_GROSS, COL_DIVIDEND_NET))


@register_provider(BRIMProviderRegistry)
class BUXBrokerProvider(BRIMProvider):
    """BUX CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_bux"

    @property
    def provider_name(self) -> str:
        return "BUX"

    @property
    def description(self) -> str:
        return "Import transactions from BUX CSV export. Supports trades, SEPA deposits/withdrawals, dividends, and fees."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.3.0 — a row with an amount and no currency is left out with a notice, never read in a guessed currency. A currency that is not a code is left out the same way.
        #         An amount whose sign does not fit its type is left out too (``rows_not_recognized``), never turned round.
        # 1.2.2 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta).
        # 1.2.1 — the warnings carry a code and their values (``io.coded``), their text unchanged.
        # 1.2.0 — a dividend withheld in full (net 0) is imported, gross and tax.
        # 1.1.0 — a dividend whose tax the file proves is gross, with a TAX linked to it.
        # 1.3.0, also — a fee or a tax that cannot be read stays inside the amount, with a ``charge_unreadable`` notice.
        # 1.3.0, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.3.0"

    @property
    def icon_url(self) -> Optional[str]:
        return "https://bux.com/it/wp-content/themes/vo-theme/assets/images/favicon/favicon-32x32.png"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/bux/"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect BUX format by checking distinctive CSV headers."""
        return io.first_line_has(file_path, ("transaction time (cet)", "transaction category", "transaction type", "asset id", "asset quantity", "dividend net amount"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse BUX CSV export file."""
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

                    tx_type_raw = (row.get(COL_TYPE) or "").strip()
                    category = (row.get(COL_CATEGORY) or "").strip()
                    if not tx_type_raw:
                        skips.unreadable(row_num, row, "empty transaction type")
                        continue

                    tx_type = _map_transaction_type(tx_type_raw, category)
                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    tx_date = _parse_bux_datetime(row.get(COL_TIME) or "")
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    amount, currency = _row_amount_currency(row, tx_type)
                    file_amount = amount  # as the file signs it; the type sets the sign of ``amount``
                    amount = io.normalize_cash_sign(tx_type, amount)
                    # Before the empty-amount check: a dividend withheld in full has a net of zero and still has two rows.
                    split = _gross_and_tax(row) if tx_type == TransactionType.DIVIDEND else None
                    if split:
                        amount = split[0]
                    if amount is None or amount == 0:
                        skips.unreadable(row_num, row, f"missing cash amount for '{tx_type_raw}'")
                        continue
                    if currency is None:
                        skips.unreadable(row_num, row, "unreadable currency" if (row.get(COL_CURRENCY) or "").strip() else "missing currency")
                        continue
                    # A sign that does not fit the type is never turned round (question 8, 15/12/2026): BUX writes no charge on the row.
                    if not io.cash_sign_fits(tx_type, file_amount):
                        skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                        continue
                    if skips.invalid_currency(row_num, row, currency):
                        continue

                    quantity = _parse_bux_number(row.get(COL_QUANTITY) or "") or Decimal("0")
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type not in (TransactionType.BUY, TransactionType.SELL):
                        if tx_type == TransactionType.DIVIDEND and quantity != 0:
                            warnings.append(io.coded("row_discarded_quantity", f"Row {row_num}: discarded quantity for {tx_type.value}", row=row_num, type=tx_type.value))
                        quantity = Decimal("0")

                    isin = (row.get(COL_ASSET_ID) or "").strip()
                    name = (row.get(COL_ASSET_NAME) or "").strip()

                    asset_id = None
                    if io.requires_asset(tx_type) or (io.may_link_asset(tx_type) and isin):
                        if not isin:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires asset identifier")
                            continue
                        if isin in asset_to_fake_id:
                            asset_id = asset_to_fake_id[isin]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[isin] = asset_id
                            extracted_assets_raw[asset_id] = {
                                "extracted_symbol": None,
                                "extracted_isin": isin,
                                "extracted_name": name if name else None,
                            }
                            next_fake_id -= 1

                    description_parts = [tx_type_raw]
                    if name:
                        description_parts.append(name)
                    extra_desc = (row.get(COL_DESCRIPTION) or "").strip()
                    if extra_desc:
                        description_parts.append(extra_desc)
                    description = ": ".join(description_parts)

                    operation = self._create_transaction(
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
                        tags=["import", "bux"],
                    )
                    if tx_type == TransactionType.DIVIDEND and operation is not None and _tax_unreadable(row):
                        warnings.append(io.coded("charge_unreadable", f"Row {row_num}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement", row=row_num))
                    if split:
                        tax_description = f"Dividend tax: {name}" if name else "Dividend tax"
                        self._create_charge_of(
                            operation,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=tax_description,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.TAX,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-split[1]),
                            description=tax_description,
                            tags=["import", "bux", "tax"],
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

        logger.info("BUX file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))
        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets)

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "bux"
