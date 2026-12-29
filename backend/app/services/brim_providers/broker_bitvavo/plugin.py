"""
Bitvavo Broker Report Import Plugin.

This plugin parses CSV exports from Bitvavo (crypto exchange).

**Supported Transaction Types:**
- buy → BUY
- sell → SELL
- deposit/withdrawal of fiat → DEPOSIT/WITHDRAWAL
- deposit/withdrawal of crypto → ADJUSTMENT
- staking → REWARD (units received, no cash; the file gives no value, so each row asks for it: the wizard can fill it
  from the asset's price history)

Only ``Status=Completed`` rows are imported, and staking rows with
``Status=Distributed``: Bitvavo's own word for a reward paid out (every staking
row of its export has it). Rows with other statuses are reported as warnings
and skipped.

A fee in fiat money is a ``FEE`` row linked to the row's operation. The paid or received amount of a buy or a sell
includes it, so the trade's cash is that amount without the fee. A fee in crypto is an outgoing ``ADJUSTMENT``.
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
from backend.app.services.brim_providers._brim_io import cash_without_charge, reward_value_todo
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_DATE = "Date"
COL_TIME = "Time"
COL_TYPE = "Type"
COL_CURRENCY = "Currency"
COL_AMOUNT = "Amount"
COL_QUOTE_CURRENCY = "Quote Currency"
COL_PAID_CURRENCY = "Received / Paid Currency"
COL_PAID_AMOUNT = "Received / Paid Amount"
COL_FEE_CURRENCY = "Fee currency"
COL_FEE_AMOUNT = "Fee amount"
COL_STATUS = "Status"
COL_TX_ID = "Transaction ID"

#: The columns the plugin reads: a row that ends before one of them cannot be read.
READ_COLUMNS = (COL_DATE, COL_TIME, COL_TYPE, COL_CURRENCY, COL_AMOUNT, COL_QUOTE_CURRENCY, COL_PAID_CURRENCY, COL_PAID_AMOUNT, COL_FEE_CURRENCY, COL_FEE_AMOUNT, COL_STATUS, COL_TX_ID)


def _parse_bitvavo_datetime(date_value: str, time_value: str) -> Optional[date_type]:
    """Parse Bitvavo date + time columns."""
    date_value = date_value.strip()
    time_value = time_value.strip()
    if not date_value:
        return None
    combined = f"{date_value} {time_value}" if time_value else date_value
    return io.read_date(combined, ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_bitvavo_number(value: str) -> Optional[Decimal]:
    """Parse Bitvavo decimal numbers."""
    return io.to_decimal_symbols(value)


# The settled status of a row: «Completed», and «Distributed» for a staking reward, the only status its rows carry
_SETTLED_STATUS = "completed"
_SETTLED_STAKING_STATUS = "distributed"


def _is_settled(tx_type_raw: str, status: str) -> bool:
    """Whether a row is booked: Completed, or a staking reward Distributed (paid out to the account)."""
    status_lower = status.lower()
    return status_lower == _SETTLED_STATUS or (tx_type_raw == "staking" and status_lower == _SETTLED_STAKING_STATUS)


@register_provider(BRIMProviderRegistry)
class BitvavoBrokerProvider(BRIMProvider):
    """Bitvavo crypto exchange CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_bitvavo"

    @property
    def provider_name(self) -> str:
        return "Bitvavo"

    @property
    def description(self) -> str:
        return "Import transactions from Bitvavo CSV export. Supports crypto buys, sells, staking rewards, cash deposits/withdrawals, and crypto balance adjustments."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — a staking reward is a REWARD whose value the row asks for, and its «Distributed» status is a settled one
        # (project 79, STK-4b).
        # 1.2.0 — a buy's or a sell's cash is the amount without its fee, and a fiat fee is linked to its operation.
        # 1.3.0 — a sell whose fee exceeds its proceeds keeps its own figure: the two rows sum to the paid amount.
        #         A cash figure whose sign neither its type nor its fee explains is left out (``rows_not_recognized``), never turned
        #         round; every row left out is in the shared notices (``RowSkips``), with the invitation to open an issue (beta).
        #         A short row, a «NaN» or a trade paid in no currency leaves out its row, no longer refuses the file.
        #         A row with no type is listed, unless it is empty.
        #         SOL is Solana, no longer the old Peruvian sol: its rows are imported, no longer refused.
        return "1.3.0"

    @property
    def icon_url(self) -> Optional[str]:
        return "https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/bitvavo/"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Bitvavo format by distinctive headers."""
        return io.first_line_has(file_path, ("timezone", "date", "time", "type", "currency", "amount", "quote currency", "received / paid amount"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row-variant dispatch (if/elif over tx types), no nested decisions
        """Parse Bitvavo CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []
        extracted_assets: Dict[int, BRIMExtractedAssetInfo] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)

                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue
                    status = row.get(COL_STATUS, "").strip()
                    tx_type_raw = row.get(COL_TYPE, "").strip().lower()
                    if not tx_type_raw:
                        if any(io.cell_str(cell) for column, cell in row.items() if column):  # DictReader keeps the cells past the header under None
                            skips.unreadable(row_num, row, "empty transaction type")
                        continue
                    if not _is_settled(tx_type_raw, status):
                        skips.unknown(row_num, row, f"status not settled: '{status}'")
                        continue

                    tx_date = _parse_bitvavo_datetime(row.get(COL_DATE, ""), row.get(COL_TIME, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    symbol = io.read_code(row.get(COL_CURRENCY, ""))
                    quantity = _parse_bitvavo_number(row.get(COL_AMOUNT, ""))
                    if quantity is None:
                        if row.get(COL_AMOUNT, "").strip():
                            skips.unreadable(row_num, row, "invalid amount")
                            continue
                        quantity = Decimal("0")
                    cash_currency = row.get(COL_PAID_CURRENCY, "").strip().upper() or row.get(COL_QUOTE_CURRENCY, "").strip().upper()
                    cash_amount = _parse_bitvavo_number(row.get(COL_PAID_AMOUNT, ""))
                    tx_id = row.get(COL_TX_ID, "").strip()
                    desc_suffix = f" ({tx_id})" if tx_id else ""
                    fee_amount = _parse_bitvavo_number(row.get(COL_FEE_AMOUNT, ""))
                    fee_currency = io.read_code(row.get(COL_FEE_CURRENCY, ""))
                    if io.fee_is_unreadable(row.get(COL_FEE_AMOUNT), fee_amount, row.get(COL_FEE_CURRENCY), coins=True):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue
                    operation: Optional[TXCreateItem] = None

                    if tx_type_raw in ("buy", "sell"):
                        if not symbol:
                            skips.unreadable(row_num, row, f"{tx_type_raw} without a coin")
                            continue
                        if not cash_currency or cash_amount is None or cash_amount == 0:
                            skips.unreadable(row_num, row, f"{tx_type_raw} without its cash amount")
                            continue
                        if not io.is_money(cash_currency):
                            skips.unreadable(row_num, row, f"invalid currency: '{cash_currency}'")
                            continue
                        tx_type = TransactionType.BUY if tx_type_raw == "buy" else TransactionType.SELL
                        paid_amount = cash_amount  # as the file signs it
                        # «Received / Paid Amount» has the fee in it; a fee in another currency cannot be taken out of it.
                        inner_fee = fee_amount if fee_amount and fee_amount > 0 and fee_currency == cash_currency else None
                        # A sign that neither the type nor the fee explains is never turned round (question 8, 15/12/2026).
                        if not io.cash_sign_fits(tx_type, paid_amount, inner_fee):
                            skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                            continue
                        asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                        quantity = abs(quantity) if tx_type == TransactionType.BUY else -abs(quantity)
                        cash_amount = -abs(cash_amount) if tx_type == TransactionType.BUY else abs(cash_amount)
                        if inner_fee:
                            cash_amount = cash_without_charge(cash_amount, inner_fee, file_cash=paid_amount) or cash_amount
                        operation = self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"{tx_type_raw}: {symbol}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=tx_type,
                            date=tx_date,
                            quantity=quantity,
                            cash=Currency(code=cash_currency, amount=cash_amount),
                            description=f"{tx_type_raw}: {symbol}{desc_suffix}",
                            tags=["import", "bitvavo", "crypto"],
                        )

                    elif tx_type_raw in ("deposit", "withdrawal"):
                        if not symbol:
                            skips.unreadable(row_num, row, f"{tx_type_raw} without a currency")
                            continue
                        if skips.invalid_symbol(row_num, row, symbol):
                            continue
                        if io.is_money(symbol):
                            tx_type = TransactionType.DEPOSIT if tx_type_raw == "deposit" else TransactionType.WITHDRAWAL
                            cash_amount_for_type = abs(quantity) if tx_type == TransactionType.DEPOSIT else -abs(quantity)
                            if cash_amount_for_type == 0:
                                skips.unreadable(row_num, row, f"{tx_type_raw} of zero")
                                continue
                            # Its «Amount» is the cash: a sign that does not fit the type is never turned round (question 8).
                            if not io.cash_sign_fits(tx_type, quantity):
                                skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                                continue
                            operation = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"{tx_type_raw}: {symbol}",
                                broker_id=broker_id,
                                asset_id=None,
                                type=tx_type,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=symbol, amount=cash_amount_for_type),
                                description=f"{tx_type_raw}: {symbol}{desc_suffix}",
                                tags=["import", "bitvavo", "cash"],
                            )
                        else:
                            quantity = abs(quantity) if tx_type_raw == "deposit" else -abs(quantity)
                            if quantity == 0:
                                skips.unreadable(row_num, row, f"{tx_type_raw} of zero")
                                continue
                            asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                            operation = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"{tx_type_raw}: {symbol}",
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=quantity,
                                cash=None,
                                description=f"{tx_type_raw}: {symbol}{desc_suffix}",
                                tags=["import", "bitvavo", "crypto"],
                            )

                    elif tx_type_raw == "staking":
                        if not symbol:
                            skips.unreadable(row_num, row, "staking without a coin")
                            continue
                        if quantity == 0:
                            skips.unreadable(row_num, row, "staking of zero")
                            continue
                        asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                        # A staking reward is a REWARD (project 79, STK-4b): the file gives no value, so the row asks for
                        # it (decision S4-Q4). Units taken back (a negative amount) stay an outgoing ADJUSTMENT.
                        is_reward = quantity > 0
                        created = self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"staking: {symbol}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.REWARD if is_reward else TransactionType.ADJUSTMENT,
                            date=tx_date,
                            quantity=quantity,
                            cash=None,
                            description=f"staking: {symbol}{desc_suffix}",
                            tags=["import", "bitvavo", "staking", "crypto"],
                        )
                        if created is not None and is_reward:
                            field_todos.append(reward_value_todo(len(transactions) - 1, row_num, symbol))
                    else:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    if fee_amount and fee_amount > 0 and fee_currency:
                        if io.is_money(fee_currency):
                            # A crypto movement (ADJUSTMENT) cannot have charges: its fee stays free. A staking reward can since
                            # IP-7a (15/12/2026): its fee is linked to it, as to a buy.
                            self._create_charge_of(
                                operation,
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"Fee: {fee_currency}",
                                broker_id=broker_id,
                                asset_id=None,
                                type=TransactionType.FEE,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=fee_currency, amount=-abs(fee_amount)),
                                description=f"Fee: {fee_currency}{desc_suffix}",
                                tags=["import", "bitvavo", "fee"],
                            )
                        else:
                            fee_asset_id, next_fake_id = io.crypto_asset_id(fee_currency, asset_to_fake_id, extracted_assets, next_fake_id)
                            self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"Crypto fee: {fee_currency}",
                                broker_id=broker_id,
                                asset_id=fee_asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=-abs(fee_amount),
                                cash=None,
                                description=f"Crypto fee: {fee_currency}{desc_suffix}",
                                tags=["import", "bitvavo", "fee", "crypto"],
                            )

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        logger.info("Bitvavo file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))

        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets, field_todos=field_todos)

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "bitvavo"
