"""
Delta Broker Report Import Plugin.

Parses Delta CSV exports on a best-effort basis.

Supported mappings:
- BUY/SELL with fiat quote currency → BUY/SELL with cash
- BUY/SELL with crypto quote currency (crypto-to-crypto) → left out whole, with
  its fee, and listed in a warning (D1): LibreFolio cannot express both crypto
  legs as one trade
- WITHDRAW/DEPOSIT crypto → ADJUSTMENT quantity +/-; fiat → WITHDRAWAL/DEPOSIT
- TRANSFER rows are left out and listed in a warning
- DIVIDEND rows are supported when the sample contains stock + fiat proceeds

Known limits:
- Crypto-to-crypto trades cannot be represented as complete two-leg trades in
  LibreFolio BRIM, so they are not imported.
- Crypto-denominated fees are modeled as cashless negative ADJUSTMENT rows when
  possible, with a coded note; ambiguous fees are skipped.
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_DATE = "Date"
COL_WAY = "Way"
COL_BASE_AMOUNT = "Base amount"
COL_BASE_CURRENCY = "Base currency (name)"
COL_BASE_TYPE = "Base type"
COL_QUOTE_AMOUNT = "Quote amount"
COL_QUOTE_CURRENCY = "Quote currency"
COL_EXCHANGE = "Exchange"
COL_FEE_AMOUNT = "Fee amount"
COL_FEE_CURRENCY = "Fee currency (name)"
COL_BROKER = "Broker"
COL_NOTES = "Notes"

REQUIRED_COLUMNS = [
    COL_DATE,
    COL_WAY,
    COL_BASE_AMOUNT,
    COL_BASE_CURRENCY,
    COL_BASE_TYPE,
    COL_QUOTE_AMOUNT,
    COL_QUOTE_CURRENCY,
    COL_FEE_AMOUNT,
    COL_FEE_CURRENCY,
    COL_NOTES,
]

#: The columns the plugin cannot do without: a row that ends before one of them cannot be read.
READ_COLUMNS = (COL_DATE, COL_WAY, COL_BASE_AMOUNT, COL_BASE_CURRENCY, COL_BASE_TYPE, COL_QUOTE_AMOUNT, COL_QUOTE_CURRENCY, COL_FEE_AMOUNT, COL_FEE_CURRENCY)


def _parse_delta_date(value: str) -> Optional[date_type]:
    """Parse Delta ISO date/time, including timezone offsets."""
    value = value.strip()
    return io.read_iso_date(value) or io.read_date(value, ("%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_delta_number(value: str) -> Optional[Decimal]:
    """Parse Delta decimal numbers."""
    return io.read_decimal(value, comma="groups")


def _parse_delta_asset(value: str) -> Dict[str, Optional[str]]:
    """Extract symbol and optional name from strings like 'SOL (Solana)'."""
    value = value.strip()
    if not value:
        return {"symbol": None, "name": None}
    if " (" in value and value.endswith(")"):
        symbol, name = value.split(" (", 1)
        return {"symbol": io.read_code(symbol) or None, "name": name[:-1].strip() or None}
    return {"symbol": io.read_code(value) or None, "name": None}


@register_provider(BRIMProviderRegistry)
class DeltaBrokerProvider(BRIMProvider):
    """Delta CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_delta"

    @property
    def provider_name(self) -> str:
        return "Delta"

    @property
    def description(self) -> str:
        return "Import transactions from Delta CSV exports. Best-effort support for fiat-backed trades, crypto transfers and dividends; crypto-to-crypto trades are listed in a warning, not imported."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://delta.app/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/delta/"

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — the fiat fee of a row is linked to that row's booking (project 66, P4).
        # 1.2.0 — a crypto-to-crypto BUY/SELL is left out whole, no longer half-imported as an ADJUSTMENT of its base leg (D1); so is a
        #   BUY/SELL without a quote currency, or with a fiat quote but no positive quote amount (unreadable, it was an ADJUSTMENT too);
        #   the rows it leaves out are in the shared notices (``RowSkips``), with the invitation to open an issue (beta);
        #   the crypto fee note is coded; the «Summary» lines are gone;
        #   a short row, a «NaN» or a currency that is none leaves out its row, no longer refuses the file;
        #   SOL is Solana, no longer the old Peruvian sol: its rows are imported, no longer refused.
        return "1.2.0"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "delta"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Delta format by its distinctive first-line header."""
        return io.header_has(file_path, REQUIRED_COLUMNS)

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row-variant dispatch (if/elif over ways), no nested decisions
        """Parse Delta CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets_raw: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        def get_asset_id(symbol: str, name: Optional[str] = None, asset_type: Optional[str] = None) -> int:
            nonlocal next_fake_id
            symbol = symbol.strip().upper()
            if symbol in asset_to_fake_id:
                return asset_to_fake_id[symbol]
            asset_id = next_fake_id
            asset_to_fake_id[symbol] = asset_id
            extracted_assets_raw[asset_id] = {
                "extracted_symbol": symbol,
                "extracted_isin": None,
                "extracted_name": name or (f"{symbol} (Crypto)" if asset_type == "CRYPTO" else symbol),
            }
            next_fake_id -= 1
            return asset_id

        def create_fee(row_num: int, tx_date: date_type, fee: Optional[Decimal], fee_currency_raw: str, asset_id: Optional[int], context: str, parent: Optional[TXCreateItem]) -> None:
            """The fee of a row: a fiat FEE linked to the row's booking (``parent``, project 66 P4; an ADJUSTMENT is no
            parent, so the fiat fee of a crypto-to-crypto trade or of a crypto transfer stays free), or a crypto fee as an
            ADJUSTMENT."""
            if fee is None or fee <= 0 or not fee_currency_raw.strip():
                return
            fee_asset = _parse_delta_asset(fee_currency_raw)
            fee_symbol = fee_asset["symbol"]
            if not fee_symbol:
                return
            if io.is_money(fee_symbol):
                self._create_charge_of(
                    parent,
                    row_num=row_num,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"Fee: {context}",
                    broker_id=broker_id,
                    asset_id=asset_id,
                    type=TransactionType.FEE,
                    date=tx_date,
                    quantity=Decimal("0"),
                    cash=Currency(code=fee_symbol, amount=-abs(fee)),
                    description=f"Delta fee: {context}",
                    tags=["import", "delta", "fee"],
                )
                return
            fee_asset_id = get_asset_id(fee_symbol, fee_asset["name"], "CRYPTO")
            warnings.append(io.coded("crypto_fee_as_adjustment", f"Row {row_num}: crypto-denominated fee {fee} {fee_symbol} modeled as ADJUSTMENT", row=row_num, amount=fee, currency=fee_symbol))
            self._create_transaction(
                row_num=row_num,
                transactions=transactions,
                validation_issues=validation_issues,
                context=f"Crypto fee: {context}",
                broker_id=broker_id,
                asset_id=fee_asset_id,
                type=TransactionType.ADJUSTMENT,
                date=tx_date,
                quantity=-abs(fee),
                cash=None,
                description=f"Delta crypto fee: {context}",
                tags=["import", "delta", "fee"],
            )

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                if not reader.fieldnames or not all(col in reader.fieldnames for col in REQUIRED_COLUMNS):
                    raise BRIMParseError("Unexpected Delta header", details={"code": "header_mismatch"})
                skips.set_headers(reader.fieldnames)

                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue
                    way = (row.get(COL_WAY) or "").strip().upper()
                    tx_date = _parse_delta_date(row.get(COL_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    base_amount = _parse_delta_number(row.get(COL_BASE_AMOUNT, ""))
                    quote_amount = _parse_delta_number(row.get(COL_QUOTE_AMOUNT, ""))
                    fee_amount = _parse_delta_number(row.get(COL_FEE_AMOUNT, ""))
                    base_asset = _parse_delta_asset(row.get(COL_BASE_CURRENCY, ""))
                    quote_asset = _parse_delta_asset(row.get(COL_QUOTE_CURRENCY, ""))
                    base_symbol = base_asset["symbol"]
                    quote_symbol = quote_asset["symbol"]
                    base_type = (row.get(COL_BASE_TYPE) or "").strip().upper()
                    notes = (row.get(COL_NOTES) or "").strip()
                    exchange = (row.get(COL_EXCHANGE) or row.get(COL_BROKER) or "").strip()
                    context = f"{way}: {base_symbol or ''}".strip()
                    if exchange:
                        context = f"{context} on {exchange}"

                    parent: Optional[TXCreateItem] = None  # the row's booking, which its fee is linked to
                    if way == "TRANSFER":
                        skips.unknown(row_num, row, "TRANSFER: not imported yet")
                        continue
                    if io.fee_is_unreadable(row.get(COL_FEE_AMOUNT), fee_amount, row.get(COL_FEE_CURRENCY), coins=True):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue

                    if way in ("BUY", "SELL"):
                        if base_amount is None or base_amount <= 0 or not base_symbol:
                            skips.unreadable(row_num, row, f"invalid {way} base asset/amount")
                            continue
                        if not quote_symbol:
                            skips.unreadable(row_num, row, f"{way} without a quote currency")
                            continue
                        if skips.invalid_symbol(row_num, row, quote_symbol):
                            continue
                        if not io.is_money(quote_symbol):
                            # Two crypto legs and no cash: one trade cannot hold them, and half of it would leave a balance wrong.
                            # The row is left out whole, with its fee (D1, 15/12/2026).
                            skips.unknown(row_num, row, f"crypto-to-crypto {way} ({base_symbol}/{quote_symbol}): not imported yet")
                            continue
                        if quote_amount is None or quote_amount <= 0:
                            skips.unreadable(row_num, row, f"{way} without a positive quote amount")
                            continue
                        asset_id = get_asset_id(base_symbol, base_asset["name"], base_type)
                        tx_type = TransactionType.BUY if way == "BUY" else TransactionType.SELL
                        quantity = abs(base_amount) if way == "BUY" else -abs(base_amount)
                        cash_amount = -abs(quote_amount) if way == "BUY" else abs(quote_amount)
                        parent = self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=context,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=tx_type,
                            date=tx_date,
                            quantity=quantity,
                            cash=Currency(code=quote_symbol, amount=cash_amount),
                            description=notes or f"Delta {way.lower()} {base_symbol}",
                            tags=["import", "delta"],
                        )
                        create_fee(row_num, tx_date, fee_amount, row.get(COL_FEE_CURRENCY, ""), asset_id, context, parent)

                    elif way in ("WITHDRAW", "DEPOSIT"):
                        if base_amount is None or base_amount <= 0 or not base_symbol:
                            skips.unreadable(row_num, row, f"invalid {way} base asset/amount")
                            continue
                        if base_type == "FIAT" and not io.is_money(base_symbol):
                            skips.unreadable(row_num, row, f"invalid currency: '{base_symbol}'")
                            continue
                        # A stock's ticker is no currency code: GOLD is a share there, not the metal.
                        if base_type in ("", "CRYPTO") and skips.invalid_symbol(row_num, row, base_symbol):
                            continue
                        if io.is_money(base_symbol):
                            tx_type = TransactionType.DEPOSIT if way == "DEPOSIT" else TransactionType.WITHDRAWAL
                            cash_amount = abs(base_amount) if way == "DEPOSIT" else -abs(base_amount)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=None,
                                type=tx_type,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=base_symbol, amount=cash_amount),
                                description=notes or f"Delta fiat {way.lower()} {base_symbol}",
                                tags=["import", "delta"],
                            )
                            create_fee(row_num, tx_date, fee_amount, row.get(COL_FEE_CURRENCY, ""), None, context, parent)
                        else:
                            asset_id = get_asset_id(base_symbol, base_asset["name"], base_type)
                            quantity = abs(base_amount) if way == "DEPOSIT" else -abs(base_amount)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=quantity,
                                cash=None,
                                description=notes or f"Delta crypto {way.lower()} {base_symbol}",
                                tags=["import", "delta"],
                            )
                            create_fee(row_num, tx_date, fee_amount, row.get(COL_FEE_CURRENCY, ""), asset_id, context, parent)

                    elif way == "DIVIDEND":
                        if not base_symbol or quote_amount is None or quote_amount <= 0 or not quote_symbol or not io.is_money(quote_symbol):
                            skips.unreadable(row_num, row, "invalid dividend")
                            continue
                        asset_id = get_asset_id(base_symbol, base_asset["name"], base_type)
                        parent = self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=context,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.DIVIDEND,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=quote_symbol, amount=abs(quote_amount)),
                            description=notes or f"Delta dividend {base_symbol}",
                            tags=["import", "delta"],
                        )
                        create_fee(row_num, tx_date, fee_amount, row.get(COL_FEE_CURRENCY, ""), asset_id, context, parent)

                    else:
                        skips.unknown(row_num, row, f"unknown way: '{way}'")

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
            "Delta file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets_typed)
