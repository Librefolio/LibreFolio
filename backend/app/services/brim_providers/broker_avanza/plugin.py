"""
Avanza Broker Report Import Plugin.

Parses semicolon-delimited CSV exports from Avanza (Sweden).

``Courtage (SEK)`` on a row in SEK is a ``FEE`` row linked to the row's operation. ``Belopp`` includes it, so the
operation's cash is ``Belopp`` without the courtage. A row in another currency keeps its ``Belopp`` whole.

A negative ``Ränta`` is interest charged: a ``FEE``.

A fee the file declares given back (an ``Övrigt`` row whose description starts with «Återbetalning» and names an «avgift»,
with a positive ``Belopp``) is an ``INTEREST`` «Fee refund», listed in an info notice (IP-8; the rule of a tax given back,
brim-plugin rule 6). Any other ``Övrigt`` row, and a fee of money in without that sign, is left out for a report.
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMEvidence, BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.schemas.transactions.type_metadata import charge_parent_types
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.brim_providers._brim_io import cash_without_charge
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_DATE = "Datum"
COL_TYPE = "Typ av transaktion"
COL_NAME = "Värdepapper/beskrivning"
COL_QUANTITY = "Antal"
COL_AMOUNT = "Belopp"
COL_CURRENCY = "Transaktionsvaluta"
COL_ISIN = "ISIN"
COL_COURTAGE = "Courtage (SEK)"

TYPE_MAPPINGS: Dict[str, TransactionType] = {
    "köp": TransactionType.BUY,
    "sälj": TransactionType.SELL,
    "insättning": TransactionType.DEPOSIT,
    "uttag": TransactionType.WITHDRAWAL,
    "utdelning": TransactionType.DIVIDEND,
    "ränta": TransactionType.INTEREST,
    "källskatt": TransactionType.TAX,
    "skatt": TransactionType.TAX,
    "courtage": TransactionType.FEE,
    "avgift": TransactionType.FEE,
}

FEE_REFUND_CODE = "fee_refunds_as_interest"
FEE_REFUND_MESSAGE = "{n} fee refunds were imported as interest («Fee refund»): money given back from a fee, so it counts in the P&L."
FEE_REFUND_COMMENT = "The file declares these fees given back («Återbetalning … avgift»): each is an interest «Fee refund»."


def _is_fee_refund(type_raw: str, name: str, belopp: Optional[Decimal]) -> bool:
    """An «Övrigt» row the file declares a fee given back: «Återbetalning …», naming an «avgift», money in (IP-8)."""
    text = name.strip().lower()
    return type_raw.strip().lower() == "övrigt" and text.startswith("återbetalning") and "avgift" in text and belopp is not None and belopp > 0


def _parse_avanza_date(value: str) -> Optional[date_type]:
    return io.read_date(value.strip(), ("%Y-%m-%d",))


def _parse_avanza_number(value: str) -> Optional[Decimal]:
    return io.read_decimal(value, comma="decimal", drop=" ")


def _map_transaction_type(value: str) -> Optional[TransactionType]:
    value_lower = value.strip().lower()
    for pattern, tx_type in TYPE_MAPPINGS.items():
        if pattern in value_lower:
            return tx_type
    return None


@register_provider(BRIMProviderRegistry)
class AvanzaBrokerProvider(BRIMProvider):
    """Avanza CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_avanza"

    @property
    def provider_name(self) -> str:
        return "Avanza"

    @property
    def description(self) -> str:
        return "Import transactions from Avanza CSV export. Supports trades, cash movements, dividends, interest, taxes, and fees."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.4.0 — a row with an amount and no currency is left out with a notice, never read in a guessed currency.
        #         A Belopp whose sign neither its type nor its courtage explains is left out too (``rows_not_recognized``), never turned round.
        #         A fee the file declares given back («Övrigt», «Återbetalning … avgift») is an INTEREST «Fee refund», with an info notice.
        # 1.3.2 — the rows it leaves out are reported with the shared notices (``RowSkips``), grouped by reason, with the invitation to open an issue (beta).
        # 1.3.1 — the warnings carry a code and their values (``io.coded``), their text unchanged.
        # 1.3.0 — a sale whose courtage exceeds its proceeds keeps its own figure: the two rows sum to ``Belopp``.
        # 1.2.0 — interest charged (a negative ``Ränta``) is a FEE, not an INTEREST received.
        # 1.1.0 — the courtage of a SEK row is a FEE linked to its operation, and the operation's cash is without it.
        # 1.4.0, also — a fee or a tax that cannot be read stays inside the amount, with a ``charge_unreadable`` notice.
        # 1.4.0, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.4.0"

    @property
    def icon_url(self) -> Optional[str]:
        return "https://avanza.se/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/avanza/"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Avanza format by checking distinctive Swedish CSV headers."""
        return io.first_line_has(file_path, ("datum", "typ av transaktion", "värdepapper/beskrivning", "transaktionsvaluta", "courtage (sek)", "isin"))

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards and per-type field mapping, no nested logic
        """Parse Avanza CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        skips = io.RowSkips()
        fee_refunds: List[tuple[int, Dict[str, str]]] = []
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
                    if not tx_type_raw:
                        skips.unreadable(row_num, row, "empty transaction type")
                        continue

                    tx_type = _map_transaction_type(tx_type_raw)
                    fee_refund = tx_type is None and _is_fee_refund(tx_type_raw, row.get(COL_NAME) or "", _parse_avanza_number(row.get(COL_AMOUNT) or ""))
                    if fee_refund:
                        tx_type = TransactionType.INTEREST
                    if tx_type is None:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    tx_date = _parse_avanza_date(row.get(COL_DATE) or "")
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    amount = _parse_avanza_number(row.get(COL_AMOUNT) or "")
                    # Interest charged is a cost: an INTEREST can only be money in.
                    if tx_type == TransactionType.INTEREST and amount is not None and amount < 0:
                        tx_type = TransactionType.FEE
                    belopp = amount  # as the file signs it; the type sets the sign of ``amount``
                    amount = io.normalize_cash_sign(tx_type, amount)
                    if amount is None or amount == 0:
                        skips.unreadable(row_num, row, f"missing cash amount for '{tx_type_raw}'")
                        continue

                    quantity = _parse_avanza_number(row.get(COL_QUANTITY) or "") or Decimal("0")
                    if tx_type == TransactionType.SELL and quantity > 0:
                        quantity = -quantity
                    if tx_type not in (TransactionType.BUY, TransactionType.SELL):
                        if tx_type in (TransactionType.DIVIDEND, TransactionType.INTEREST) and quantity != 0:
                            warnings.append(io.coded("row_discarded_quantity", f"Row {row_num}: discarded quantity for {tx_type.value}", row=row_num, type=tx_type.value))
                        quantity = Decimal("0")

                    currency = (row.get(COL_CURRENCY) or "").strip().upper()
                    if not currency:
                        skips.unreadable(row_num, row, "missing currency")  # the file's own currency is never guessed
                        continue
                    # «Belopp» has the courtage in it. The courtage is in SEK: only a SEK row can be split.
                    splits_courtage = currency == "SEK" and tx_type in charge_parent_types() and not fee_refund
                    courtage = _parse_avanza_number(row.get(COL_COURTAGE) or "") if splits_courtage else None
                    # A sign that neither the type nor the courtage explains is never turned round (question 8, 15/12/2026).
                    if not io.cash_sign_fits(tx_type, belopp, courtage):
                        skips.unknown(row_num, row, f"{tx_type.value} with an unexpected sign")
                        continue
                    if skips.invalid_currency(row_num, row, currency):
                        continue
                    isin = (row.get(COL_ISIN) or "").strip()
                    name = (row.get(COL_NAME) or "").strip()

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

                    if courtage:
                        amount = cash_without_charge(amount, courtage, file_cash=belopp) or amount

                    description = f"Fee refund: {name}" if fee_refund else (f"{tx_type_raw}: {name}" if name else tx_type_raw)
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
                        tags=["import", "avanza"],
                    )
                    if fee_refund and operation is not None:
                        fee_refunds.append((row_num, row))
                    if splits_courtage and operation is not None and io.fee_is_unreadable(row.get(COL_COURTAGE), courtage, None):
                        warnings.append(io.coded("charge_unreadable", f"Row {row_num}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement", row=row_num))
                    if courtage:
                        fee_description = f"Courtage: {name}" if name else "Courtage"
                        self._create_charge_of(
                            operation,
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=fee_description,
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.FEE,
                            date=tx_date,
                            quantity=Decimal("0"),
                            cash=Currency(code=currency, amount=-abs(courtage)),
                            description=fee_description,
                            tags=["import", "avanza", "fee"],
                        )
        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))
        if fee_refunds:
            headers = list(reader.fieldnames or [])
            evidence = BRIMEvidence(title="", headers=headers, rows=[[(row.get(header) or "") for header in headers] for _, row in fee_refunds], row_numbers=[number for number, _ in fee_refunds], comment=FEE_REFUND_COMMENT)
            warnings.append(BRIMNotice(severity="info", code=FEE_REFUND_CODE, message=FEE_REFUND_MESSAGE.format(n=len(fee_refunds)), evidence=[evidence], context={"count": len(fee_refunds)}))

        extracted_assets = {
            fake_id: BRIMExtractedAssetInfo(
                extracted_symbol=info.get("extracted_symbol"),
                extracted_isin=info.get("extracted_isin"),
                extracted_name=info.get("extracted_name"),
            )
            for fake_id, info in extracted_assets_raw.items()
        }

        logger.info("Avanza file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))
        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets)

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "avanza"
