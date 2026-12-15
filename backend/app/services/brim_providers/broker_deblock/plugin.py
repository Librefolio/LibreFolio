"""
Deblock Broker Report Import Plugin.

Deblock (France) is an account with an IBAN beside a self-custody crypto wallet: for LibreFolio, one broker. This plugin
reads its monthly «crypto transactions» CSV export.

**Columns:** External ID, Transaction Timestamp (ISO 8601 in UTC, ``Z``), Timezone, Transaction Type, Transaction
Description, Amount Sent, Currency Sent, Amount Received, Currency Received, Gas Fee Amount, Gas Fee Currency,
Processing Fee Amount, Processing Fee Currency, Source Address, Transaction Hash.

**What is imported** (only the row types seen in a real export of October 2026, whose header and types the developer transcribed
without its values):

- ``Deposit`` of a coin (``crypto transfer in``: coins received from another wallet) → an incoming ADJUSTMENT of that
  coin, no cash, as Bitvavo's crypto deposits;
- ``Trade`` ``onramp`` (a fiat currency sent, a coin received) → BUY: the quantity is Amount Received, the cash Amount
  Sent, both verbatim; the Processing Fee and a Gas Fee in a fiat currency are FEEs linked to the trade.

Anything else (a withdrawal, a sale back to euro, staking through Kamino, precious metals, a gas fee paid in a coin) has
not been seen yet: the row is left out and listed in the shared «not recognised» warning, with the link to open an issue
(rule 10). A number the plugin cannot read for sure (a comma in it: the decimal separator has not been seen) is listed
as «unreadable».

**The day:** the timestamp is in UTC; the Timezone column names the zone the export was made in. The operation date is
the timestamp's day in that zone (``UTC`` keeps the UTC day); a blank or unknown zone makes the row unreadable, never a
guess. A day after the server's today is not booked yet: the row is unreadable too (the export is monthly and
has no status column).
"""

from __future__ import annotations

import csv
import re
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency, is_fiat_currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider
from backend.app.utils.datetime_utils import server_today

logger = structlog.get_logger(__name__)

COL_EXTERNAL_ID = "External ID"
COL_TIMESTAMP = "Transaction Timestamp"
COL_TIMEZONE = "Timezone"
COL_TYPE = "Transaction Type"
COL_DESCRIPTION = "Transaction Description"
COL_AMOUNT_SENT = "Amount Sent"
COL_CURRENCY_SENT = "Currency Sent"
COL_AMOUNT_RECEIVED = "Amount Received"
COL_CURRENCY_RECEIVED = "Currency Received"
COL_GAS_FEE = "Gas Fee Amount"
COL_GAS_FEE_CURRENCY = "Gas Fee Currency"
COL_PROCESSING_FEE = "Processing Fee Amount"
COL_PROCESSING_FEE_CURRENCY = "Processing Fee Currency"

#: The columns that tell a Deblock crypto export apart (lower case).
_REQUIRED_HEADERS = frozenset(
    {
        "external id",
        "transaction timestamp",
        "timezone",
        "transaction type",
        "transaction description",
        "amount sent",
        "currency sent",
        "amount received",
        "currency received",
        "processing fee amount",
    }
)

#: A plain number: digits, one optional dot, an optional sign. The export's decimal separator has not been seen: a dot
#: is supposed (an ISO timestamp beside it); a comma, a space or a currency sign makes the number unreadable.
_PLAIN_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)")

_TAGS = ["import", "deblock", "crypto"]

#: Coin tickers that are also (historic) ISO 4217 codes: SOL is Solana here, not the old Peruvian sol.
_COINS_WITH_AN_ISO_CODE = frozenset({"SOL"})


def _is_coin(code: str) -> bool:
    """A crypto ticker: not a fiat currency nor a metal (XAU, XAG… are ISO 4217 codes), or a known collision."""
    return bool(code) and (code in _COINS_WITH_AN_ISO_CODE or not is_fiat_currency(code))


def _is_fiat(code: str) -> bool:
    return bool(code) and code not in _COINS_WITH_AN_ISO_CODE and is_fiat_currency(code)


def _number(value: Optional[str]) -> Tuple[Optional[Decimal], bool]:
    """``(number, readable)``: an empty cell is ``(None, True)``; a cell that is not a plain number is ``(None, False)``."""
    text = (value or "").strip()
    if not text:
        return None, True
    if not _PLAIN_NUMBER.fullmatch(text):
        return None, False
    try:
        return Decimal(text), True
    except InvalidOperation:
        return None, False


def _operation_date(timestamp: Optional[str], zone: Optional[str]) -> Optional[date_type]:
    """The timestamp's day in the export's zone; None when either cannot be read."""
    text = (timestamp or "").strip()
    if not text:
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        return None
    name = (zone or "").strip()
    if not name:
        return None  # the export always names its zone: a blank one is not guessed
    try:
        tz = ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None
    return moment.astimezone(tz).date()


def _code(value: Optional[str]) -> str:
    return (value or "").strip().upper()


@register_provider(BRIMProviderRegistry)
class DeblockBrokerProvider(BRIMProvider):
    """Deblock crypto transactions CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_deblock"

    @property
    def provider_name(self) -> str:
        return "Deblock"

    @property
    def description(self) -> str:
        return "Import crypto buys and incoming crypto transfers from Deblock's monthly crypto transactions CSV export."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://www.deblock.com/favicon.ico"

    @property
    def plugin_version(self) -> str:
        # 1.0.1 — «no valid transactions» carries a code (``io.coded``), its text unchanged.
        return "1.0.1"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/deblock/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "deblock"

    def can_parse(self, file_path: Path) -> bool:
        """Detect a Deblock crypto export by its header."""
        if file_path.suffix.lower() != ".csv":
            return False
        try:
            content = self._read_file_head(file_path, num_lines=2)
            first_line = content.split("\n")[0] if content else ""
            delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
            header = {cell.strip().lower() for cell in next(csv.reader([first_line], delimiter=delimiter))}
            return _REQUIRED_HEADERS.issubset(header)
        except Exception:  # noqa: BLE001 — detection probe: a file that cannot be read is not this broker's
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        """Parse a Deblock crypto transactions CSV export."""
        delimiter = self.detect_csv_delimiter(file_path)
        try:
            with self._open_text(file_path) as handle:
                reader = csv.DictReader(handle, delimiter=delimiter)
                return self._parse_rows(reader, broker_id)
        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except BRIMParseError:
            raise
        except Exception as error:
            raise BRIMParseError(f"Error parsing file: {error}", details={"code": "file_unreadable", "context": {"error": str(error)}}) from error

    def _parse_rows(self, reader: csv.DictReader, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and two known row kinds
        transactions: List[TXCreateItem] = []
        validation_issues: List[BRIMValidationIssue] = []
        warnings: List[str | BRIMNotice] = []
        extracted: Dict[str, int] = {}
        skips = io.RowSkips(None)
        skips.set_headers(reader.fieldnames)
        today = server_today()

        def asset_of(symbol: str) -> int:
            if symbol not in extracted:
                extracted[symbol] = FAKE_ASSET_ID_BASE - len(extracted)
            return extracted[symbol]

        for row in reader:
            line = reader.line_num  # the file's line (DictReader skips empty lines, so a counter of its own would drift)
            kind = (row.get(COL_TYPE) or "").strip().lower()
            what = (row.get(COL_DESCRIPTION) or "").strip().lower()
            if not kind and not any((value or "").strip() for value in row.values() if isinstance(value, str)):
                continue  # a blank line

            sent, sent_ok = _number(row.get(COL_AMOUNT_SENT))
            received, received_ok = _number(row.get(COL_AMOUNT_RECEIVED))
            gas, gas_ok = _number(row.get(COL_GAS_FEE))
            processing, processing_ok = _number(row.get(COL_PROCESSING_FEE))
            sent_code, received_code = _code(row.get(COL_CURRENCY_SENT)), _code(row.get(COL_CURRENCY_RECEIVED))
            gas_code, processing_code = _code(row.get(COL_GAS_FEE_CURRENCY)), _code(row.get(COL_PROCESSING_FEE_CURRENCY))

            # Seen: coins received (a metal or a fiat currency received has not been seen), fiat sent on an onramp
            is_deposit = kind == "deposit" and what == "crypto transfer in" and not sent_code and _is_coin(received_code)
            is_onramp = kind == "trade" and what == "onramp" and _is_fiat(sent_code) and _is_coin(received_code)
            if not (is_deposit or is_onramp):
                skips.unknown(line, row, f"{row.get(COL_TYPE, '')} / {row.get(COL_DESCRIPTION, '')}: not seen in a Deblock export yet")
                continue
            # A fee is known only in the fiat currency the onramp paid with (seen: EUR); one paid in a coin, or on a
            # deposit, has not been seen
            fees = [(label, amount, code or sent_code) for label, amount, code in (("processing fee", processing, processing_code), ("gas fee", gas, gas_code)) if amount]
            if any(is_deposit or code != sent_code for _, _, code in fees):
                skips.unknown(line, row, "a fee in another currency than the one paid, or on a deposit: not seen in a Deblock export yet")
                continue

            if not all((sent_ok, received_ok, gas_ok, processing_ok)) or any(amount < 0 for _, amount, _ in fees):
                skips.unreadable(line, row, "an amount is not a plain number with a dot as decimal separator, or a fee is negative")
                continue
            day = _operation_date(row.get(COL_TIMESTAMP), row.get(COL_TIMEZONE))
            if day is None:
                skips.unreadable(line, row, "the timestamp or its time zone cannot be read")
                continue
            if day > today:
                skips.unreadable(line, row, "the date is after today")
                continue
            if received is None or received <= 0:
                skips.unreadable(line, row, "Amount Received is missing or not positive")
                continue
            if is_onramp and (sent is None or sent <= 0):
                skips.unreadable(line, row, "Amount Sent is missing or not positive")
                continue

            external_id = (row.get(COL_EXTERNAL_ID) or "").strip()
            suffix = f" ({external_id})" if external_id else ""
            asset_id = asset_of(received_code)
            if is_deposit:
                self._create_transaction(
                    row_num=line,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"crypto transfer in: {received_code}",
                    broker_id=broker_id,
                    asset_id=asset_id,
                    type=TransactionType.ADJUSTMENT,
                    date=day,
                    quantity=received,
                    cash=None,
                    description=f"crypto transfer in: {received_code}{suffix}",
                    tags=_TAGS,
                )
                continue

            booking = self._create_transaction(
                row_num=line,
                transactions=transactions,
                validation_issues=validation_issues,
                context=f"onramp: {received_code}",
                broker_id=broker_id,
                asset_id=asset_id,
                type=TransactionType.BUY,
                date=day,
                quantity=received,
                cash=Currency(code=sent_code, amount=-sent),
                description=f"onramp: {received_code}{suffix}",
                tags=_TAGS,
            )
            for label, amount, code in fees:
                self._create_charge_of(
                    booking,  # linked to the trade of its own row; free when that trade was refused
                    row_num=line,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"{label}: {received_code}",
                    broker_id=broker_id,
                    asset_id=None,
                    type=TransactionType.FEE,
                    date=day,
                    quantity=Decimal("0"),
                    cash=Currency(code=code, amount=-abs(amount)),
                    description=f"{label}: {received_code}{suffix}",
                    tags=[*_TAGS, "fee"],
                )

        warnings.extend(skips.notices())
        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))
        extracted_assets = {fake_id: BRIMExtractedAssetInfo(extracted_symbol=symbol, extracted_isin=None, extracted_name=None) for symbol, fake_id in extracted.items()}
        logger.info("Deblock file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))
        return BRIMParseOutput(transactions=transactions, warnings=warnings, validation_issues=validation_issues, extracted_assets=extracted_assets)
