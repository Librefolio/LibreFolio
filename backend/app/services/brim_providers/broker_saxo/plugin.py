"""
Saxo Broker Report Import Plugin.

This plugin parses Saxo CSV exports with comma-separated columns.

**File Format Characteristics:**
- First line: column headers
- Separator: comma
- Date format: DD-Mon-YYYY (e.g. 02-Apr-2025)
- Amounts may use comma or dot decimals, in the same row too: a dot in ``Event`` beside a comma in ``Amount``
- Saxo ticker suffixes such as ``:xams`` are kept as exported

**Supported Transaction Types:**
- Trade rows with Event ``Buy <qty> @ <price> <currency>`` → BUY
- Trade rows with Event ``Sell <qty> @ <price> <currency>`` → SELL
  (localized verbs are supported, e.g. Dutch ``Koop``/``Verkoop``)
- Corporate action rows with Event ``Dividend`` → DIVIDEND
- Cash Transfer rows with Event ``Deposit`` → DEPOSIT
- Cash Transfer rows with Event ``Withdrawal`` → WITHDRAWAL
- Cash amount rows (e.g. ``Custody Fee``) → FEE

``Amount`` keeps the sign the file gives it: a row whose sign its type does not explain is left out with a warning.

**Limitations:**
- Localized trade verbs beyond the mapped set and unknown type/event
  combinations are skipped with warnings instead of emitting schema-invalid
  transactions.
"""

from __future__ import annotations

import csv
import re
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency, is_fiat_currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)


COL_CLIENT_ID = "Client ID"
COL_TRADE_DATE = "Trade Date"
COL_VALUE_DATE = "Value Date"
COL_TYPE = "Type"
COL_INSTRUMENT = "Instrument"
COL_ISIN = "Instrument ISIN"
COL_CURRENCY = "Instrument currency"
COL_EXCHANGE = "Exchange Description"
COL_SYMBOL = "Instrument Symbol"
COL_EVENT = "Event"
COL_AMOUNT = "Amount"
COL_ORDER_ID = "Order ID"
COL_CONVERSION_RATE = "Conversion Rate"

SAXO_HEADER = [
    COL_CLIENT_ID,
    COL_TRADE_DATE,
    COL_VALUE_DATE,
    COL_TYPE,
    COL_INSTRUMENT,
    COL_ISIN,
    COL_CURRENCY,
    COL_EXCHANGE,
    COL_SYMBOL,
    COL_EVENT,
    COL_AMOUNT,
    COL_ORDER_ID,
    COL_CONVERSION_RATE,
]

#: The columns the plugin reads: a row that ends before one of them cannot be read.
READ_COLUMNS = (COL_TRADE_DATE, COL_TYPE, COL_INSTRUMENT, COL_ISIN, COL_CURRENCY, COL_SYMBOL, COL_EVENT, COL_AMOUNT)


def _parse_saxo_date(value: str) -> Optional[date_type]:
    """Parse Saxo DD-Mon-YYYY dates."""
    return io.read_date(value.strip(), ("%d-%b-%Y", "%d-%B-%Y"))


def _parse_saxo_number(value: str) -> Optional[Decimal]:
    """Parse Saxo decimal values with comma or dot decimal separators."""
    return io.read_decimal(value, comma="decimal", drop='" ')


#: One to three digits, no zero in front, then groups of three: the comma may group thousands, or be the mark of three decimals.
_COMMA_MAY_GROUP = re.compile(r"[1-9]\d{0,2}(?:,\d{3})+")
_DOT_MAY_GROUP = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+")


def _writes_a_dot_decimal(number: str) -> bool:
    """Whether the ``.`` of ``number`` can only be its decimal mark (``2.00``, ``1,234.50``)."""
    return number.rfind(".") > number.rfind(",") and not _DOT_MAY_GROUP.fullmatch(number)


class _TradeEvent(NamedTuple):
    """What ``Event`` says of a trade; ``quantity`` is None when its comma may be a thousands or a decimal mark and nothing says which."""

    type: TransactionType
    quantity: Optional[Decimal]
    quantity_text: str
    price: Decimal
    currency: str
    comma_groups: bool


def _parse_trade_event(event: str) -> Optional[_TradeEvent]:
    """Parse Event values like 'Sell 3 @ 139.74 USD' (localized verbs supported).

    In ``Buy 1,250 @ 2.00 EUR`` the price's dot is the decimal mark, so the quantity's comma groups thousands. Without that proof the
    quantity is not known. Only the event is read for it: Saxo writes ``Amount`` with a decimal comma beside an event with a dot.
    """
    parts = event.strip().split()
    if len(parts) != 5 or parts[2] != "@":
        return None

    verb = parts[0].lower()
    # English + localized buy/sell verbs (e.g. Dutch Koop/Verkoop)
    buy_verbs = {"buy", "koop", "kaufen", "achat", "acquisto", "compra"}
    sell_verbs = {"sell", "verkoop", "verkauf", "vente", "vendita", "venta"}
    if verb in buy_verbs:
        tx_type = TransactionType.BUY
    elif verb in sell_verbs:
        tx_type = TransactionType.SELL
    else:
        return None

    price = _parse_saxo_number(parts[3])
    currency = parts[4].upper().strip()
    if price is None or not currency:
        return None

    comma_groups = "," in parts[1] and _writes_a_dot_decimal(parts[1])
    if _COMMA_MAY_GROUP.fullmatch(parts[1]):
        if not _writes_a_dot_decimal(parts[3]):
            return _TradeEvent(tx_type, None, parts[1], price, currency, False)
        comma_groups = True
    quantity = _parse_saxo_number(parts[1].replace(",", "") if comma_groups else parts[1])
    if quantity is None or quantity <= 0:
        return None

    return _TradeEvent(tx_type, quantity, parts[1], price, currency, comma_groups)


@register_provider(BRIMProviderRegistry)
class SaxoBrokerProvider(BRIMProvider):
    """Saxo CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_saxo"

    @property
    def provider_name(self) -> str:
        return "Saxo"

    @property
    def description(self) -> str:
        return "Import Saxo CSV exports: equity trades, dividends, cash deposits/withdrawals and custody fees."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://home.saxo/favicon.ico"

    @property
    def plugin_version(self) -> str:
        # 1.2.0 — the rows it leaves out are reported with the shared notices (``RowSkips``), with the invitation to open an issue (beta);
        #   a trade whose event currency differs from the instrument currency is left out, no longer booked in the instrument currency (D2);
        #   a sign the type does not explain is no longer turned round: the row is left out;
        #   a short row, a «NaN» or a currency that is none leaves out its row, no longer refuses the file;
        #   a space beside a column's name is forgiven;
        #   a quantity such as «1,250» is read in thousands when the event's price has a dot («2.00»), else its row is left out: it was 1.25.
        return "1.2.0"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Saxo format by checking the exact distinctive header."""
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=3)
            first_line = content.split("\n")[0].strip()
            header = next(csv.reader([first_line], delimiter=","))
            return [name.strip() for name in header] == SAXO_HEADER
        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row-variant dispatch (if/elif over type/event), no nested decisions
        """Parse Saxo CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        extracted_assets_raw: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path, newline="") as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
                skips.set_headers(reader.fieldnames)
                if reader.fieldnames != SAXO_HEADER:
                    raise BRIMParseError("Unexpected Saxo CSV header", details={"code": "header_mismatch"})

                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue
                    row_type = row.get(COL_TYPE, "").strip()
                    event = row.get(COL_EVENT, "").strip()
                    context = f"{row_type}: {event}" if event else row_type

                    tx_date = _parse_saxo_date(row.get(COL_TRADE_DATE, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid trade date")
                        continue

                    amount_text = row.get(COL_AMOUNT, "").strip('" ')
                    trade = _parse_trade_event(event) if row_type in ("Trade", "Transactie") else None
                    if trade is not None and trade.comma_groups and _COMMA_MAY_GROUP.fullmatch(amount_text.lstrip("-")):
                        amount_text = amount_text.replace(",", "")  # the comma groups thousands in the row's quantity, so here too
                    amount = _parse_saxo_number(amount_text)
                    if amount is None or amount == 0:
                        skips.unreadable(row_num, row, "missing or zero amount")
                        continue

                    currency = row.get(COL_CURRENCY, "").strip().upper()
                    if not currency:
                        skips.unreadable(row_num, row, "missing instrument currency")
                        continue
                    if not is_fiat_currency(currency):
                        skips.unreadable(row_num, row, f"invalid currency: '{currency}'")
                        continue

                    tx_type: Optional[TransactionType] = None
                    quantity = Decimal("0")
                    price: Optional[Decimal] = None
                    asset_required = False

                    if row_type in ("Trade", "Transactie"):
                        if trade is None:
                            skips.unknown(row_num, row, f"unknown trade event: '{event}'")
                            continue
                        if trade.quantity is None:
                            skips.unreadable(row_num, row, f"ambiguous quantity: '{trade.quantity_text}'")
                            continue
                        tx_type, quantity, price = trade.type, trade.quantity, trade.price
                        asset_required = True
                        event_currency = trade.currency
                        if event_currency != currency:
                            # The price is written in one currency and the row would be booked in another: the currency is never guessed (D2, 15/12/2026)
                            skips.unknown(row_num, row, f"event currency '{event_currency}' differs from instrument currency '{currency}'")
                            continue
                        if tx_type == TransactionType.SELL:
                            quantity = -quantity
                    elif row_type == "Corporate action" and event.lower() == "dividend":
                        tx_type = TransactionType.DIVIDEND
                        asset_required = True
                    elif row_type == "Cash Transfer":
                        event_lower = event.lower()
                        if event_lower == "deposit":
                            tx_type = TransactionType.DEPOSIT
                        elif event_lower == "withdrawal":
                            tx_type = TransactionType.WITHDRAWAL
                        else:
                            skips.unknown(row_num, row, f"unknown cash transfer event: '{event}'")
                            continue
                    elif row_type == "Cash amount":
                        # Cash-account charges such as 'Custody Fee'.
                        tx_type = TransactionType.FEE
                    else:
                        skips.unknown(row_num, row, f"unknown type: '{context}'")
                        continue

                    # A sign the type does not explain is never turned round (question 8, 15/12/2026).
                    if not io.cash_sign_fits(tx_type, amount):
                        skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                        continue

                    asset_id: Optional[int] = None
                    if asset_required:
                        ticker = row.get(COL_SYMBOL, "").strip()
                        isin = row.get(COL_ISIN, "").strip()
                        name = row.get(COL_INSTRUMENT, "").strip()
                        asset_key = isin or ticker
                        if not asset_key:
                            skips.unreadable(row_num, row, f"{tx_type.value} requires ISIN or ticker")
                            continue

                        if asset_key in asset_to_fake_id:
                            asset_id = asset_to_fake_id[asset_key]
                        else:
                            asset_id = next_fake_id
                            asset_to_fake_id[asset_key] = asset_id
                            extracted_assets_raw[asset_id] = {
                                "extracted_symbol": ticker if ticker else None,
                                "extracted_isin": isin if isin else None,
                                "extracted_name": name if name else None,
                            }
                            next_fake_id -= 1

                    description = context
                    if price is not None:
                        description = f"{context}; price {currency} {price}"

                    self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=context,
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=tx_type,
                        date=tx_date,
                        quantity=quantity,
                        cash=Currency(code=currency, amount=amount),
                        description=description,
                        tags=["import", "saxo"],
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
            "Saxo file parsed",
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
        return "/mkdocs/user/transactions/import/saxo/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "saxo"
