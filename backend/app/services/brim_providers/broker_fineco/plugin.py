"""
Fineco Broker Report Import Plugin.

This plugin parses CSV exports from FinecoBank (Italian bank/broker),
specifically the "Movimenti Dossier Titoli" (securities dossier movements) report.

**Rows it cannot import (W-B86, 1.5.0).** A row too short, with no readable date or with an empty ``Descrizione`` is left out
and listed in the shared notice ``rows_unreadable``; a row whose ``Descrizione`` it does not map, in ``rows_not_recognized``
(``_brim_io.RowSkips``): each carries ``context.report_issue``, so the wizard shows the link to open an issue. Fineco left the
beta in 1.3 (W-B92), and leaving the beta means adopting ``RowSkips``.

**Language.** The notices are worded by the wizard from their codes, in the user's language. The remaining plain warning (no
valid transaction in the file) is an English string, while the BRIM guide wants it in the language of the export (Italian here).
FinecoBank also operates in the UK; if a UK (or other) export layout — different columns and language — is added later, its
warnings should follow that layout's language.

**The operation date (B-52).** Every transaction is dated with ``Operazione``, the day of the operation (``Data valuta``
when it is empty): the developer's principle, 19/10/2026. ``Data valuta`` only decides whether the row has settled.

**Only settled rows (N74).** A row whose date — its value date, or its trade date when the value date is empty — comes
after the server's today has not settled yet: it is left out whole (its fee and its maturity premium too), and an info
note (``fineco_not_yet_settled``) lists it. It arrives with the next export, once settled.

**Rows with a required number missing (W-B83).** When a column a row's transaction is built from
(``Quantita`` for buys, sells, redemptions and capital increases; ``Controvalore`` for buys, sells, dividends and coupons)
gives no number, the row is imported as before, and an info note (``fineco_incomplete_rows``, ``context.report_issue``)
names it and asks the user to open an issue if the file is right.

**The commission is inside the Controvalore (W-B92).** In a Fineco trade (``Compravendita titoli``) the Controvalore of a
purchase already includes the commission and the Controvalore of a sale has it already taken off (the real export of
discussion #49). So with commission columns the BUY is booked for ``Controvalore - commissions`` and the SELL for
``Controvalore + commissions``, each with a separate FEE of the commissions: together they are the Controvalore. Dividends,
coupons, capital increases, ``Rimborso`` rows, rows with no commission and the layout without commission columns are untouched.

**Import philosophy (verbatim / no forex):**
This plugin is a faithful transcriber, not a re-calculator. Numbers are imported
exactly as they appear in the report. The currency of every monetary figure in a
row is taken from that row's ``Divisa`` column. The forex subsystem is never
involved and the report's ``Cambio`` (exchange rate) column is deliberately
ignored — no conversion of any kind is performed.

**File Format Characteristics:**
- A few metadata lines at the top (``Dossier:``, ``Intestatario:``, ``Titoli e operazioni``)
- A header row whose first cell is ``Operazione`` (located dynamically)
- Data rows below the header
- Separator: auto-detected via ``detect_csv_delimiter`` (never hardcoded)
- Italian column names and transaction descriptions

**Two export layout variants (auto-detected):**
- Variant A — 11 columns, no commission columns.
- Variant B — 15 columns, with 4 trailing commission columns.

**Columns (0-based):**
- 0  Operazione: Trade date (DD/MM/YYYY) — the transaction date (B-52); Data valuta when it is empty
- 1  Data valuta: Value/settlement date (DD/MM/YYYY) — decides whether the row has settled: after today, it is left out
- 2  Descrizione: Operation description (drives type mapping)
- 3  Titolo: Asset name
- 4  Isin: Asset ISIN
- 5  Segno: A = buy, V = sell, blank = cash payout
- 6  Quantita: Quantity
- 7  Divisa: Currency of the row's monetary figures
- 8  Prezzo: Price (in Divisa)
- 9  Cambio: Exchange rate — IGNORED
- 10 Controvalore: Settled cash figure (tagged with Divisa). In a trade it already holds the commission (W-B92)
- 11 Commissioni Fondi Sw/Ingr/Uscita       (Variant B only)
- 12 Commissioni Fondi Banca Corrispondente  (Variant B only)
- 13 Spese Fondi Sgr                          (Variant B only)
- 14 Commissioni amministrato                 (Variant B only)

**Supported Transaction Types (from Descrizione, using Segno for trades):**
- Compravendita titoli + A → BUY
- Compravendita titoli + V → SELL
- Dividendo → DIVIDEND
- Stacco Cedole → INTEREST (bond coupon)
- Rimborso → SELL (redemption / maturity)
- Aumento capitale → ADJUSTMENT (quantity change, no cash)
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMEvidence, BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.platform.provider_registry import register_provider
from backend.app.utils.datetime_utils import server_today

logger = structlog.get_logger(__name__)

# =============================================================================
# CONSTANTS
# =============================================================================

# Fineco uses DD/MM/YYYY format
DATE_FORMAT = "%d/%m/%Y"

# Column indices (0-based), shared by both layout variants
COL_TRADE_DATE = 0  # Operazione
COL_VALUE_DATE = 1  # Data valuta
COL_DESC = 2  # Descrizione
COL_TITOLO = 3  # Titolo
COL_ISIN = 4  # Isin
COL_SEGNO = 5  # Segno (A/V)
COL_QUANTITY = 6  # Quantita
COL_CURRENCY = 7  # Divisa
COL_PRICE = 8  # Prezzo
COL_FX = 9  # Cambio (IGNORED)
COL_CONTROVALORE = 10  # Controvalore

# Commission columns (Variant B only)
COMMISSION_COLS = [11, 12, 13, 14]

# Minimum columns required for a usable data row (up to Controvalore)
MIN_COLUMNS = COL_CONTROVALORE + 1

# Fees are always charged/settled in EUR by Fineco; the per-row Divisa governs
# the trade figures, while commission columns are account-currency (EUR).
FEE_CURRENCY = "EUR"

# W-B83: the columns a row's transaction is built from, by type. When one gives no number, the row is still imported as
# before, and a note names it. Divisa (EUR when empty) and Prezzo (no transaction field) are not here.
REQUIRED_NUMBER_COLUMNS: Dict[TransactionType, Tuple[int, ...]] = {
    TransactionType.BUY: (COL_QUANTITY, COL_CONTROVALORE),
    TransactionType.SELL: (COL_QUANTITY, COL_CONTROVALORE),
    TransactionType.DIVIDEND: (COL_CONTROVALORE,),
    TransactionType.INTEREST: (COL_CONTROVALORE,),
    TransactionType.ADJUSTMENT: (COL_QUANTITY,),
}

# The notes' texts, in the export's language (the wizard shows the translation of each code, importWizard.brimNotice.*).
NOT_SETTLED_MESSAGE = "Righe non ancora regolate (data valuta dopo oggi): {n}. Non sono state importate e arriveranno con il prossimo export."
NOT_SETTLED_COMMENT = "La data valuta di queste righe è dopo oggi: non sono ancora regolate."
INCOMPLETE_MESSAGE = "Questo import potrebbe essere sbagliato: righe senza un numero necessario (quantità o controvalore): {n}. Controlla le righe; se il file è giusto, è probabilmente un errore del plugin: apri una issue su GitHub per analizzarlo e risolverlo."
INCOMPLETE_COMMENT = "L'ultima colonna nomina il campo senza numero; la riga è importata così com'è."
INCOMPLETE_COLUMN = "Campo vuoto"


def _parse_fineco_date(value: str) -> Optional[date_type]:
    """Parse Fineco date format (DD/MM/YYYY)."""
    return io.read_date(value.strip(), (DATE_FORMAT,))


def _parse_fineco_number(value: str) -> Optional[Decimal]:
    """Parse a Fineco number.

    Tolerates both dot-decimal (e.g. ``105.71``) and Italian comma-decimal /
    thousands-separator formats (e.g. ``1.990,00``).
    """
    return io.read_decimal(value, comma="decimal")


# =============================================================================
# PLUGIN IMPLEMENTATION
# =============================================================================


@register_provider(BRIMProviderRegistry)
class FinecoBrokerProvider(BRIMProvider):
    """
    FinecoBank (Italian bank/broker) CSV export import plugin.

    Handles the "Movimenti Dossier Titoli" report in both layout variants
    (with and without commission columns), following the verbatim / no-forex
    import philosophy documented at module level.
    """

    @property
    def provider_code(self) -> str:
        return "broker_fineco"

    @property
    def provider_name(self) -> str:
        return "Fineco"

    @property
    def description(self) -> str:
        return (
            "Import transactions from FinecoBank 'Movimenti Dossier Titoli' CSV export. "
            "Supports both export layouts (with and without commissions), buys, sells, "
            "dividends, bond coupons, redemptions and capital increases. Amounts are "
            "imported verbatim in the currency reported by the broker (no FX conversion)."
        )

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — bond redeemed above par split into par SELL + INTEREST surplus.
        # 1.2.0 — only settled rows (N74); a note for rows with a required number missing (W-B83).
        # 1.3.0 — dated with the operation date, Operazione; the value date only decides whether a row has settled (B-52).
        # 1.4.0 — a trade's Controvalore already holds its commission, so the BUY/SELL are net of it (W-B92).
        # 1.5.0 — the rows it cannot read or recognise are listed in the two shared notices, with the link to open an issue (W-B86).
        # 1.6.0 — the commission of a row is linked to the operation of that row (project 66, P2a).
        # 1.6.1 — «no valid transactions» carries a code (``io.coded``), its text unchanged.
        # 1.6.1, also — a fee that cannot be read stays inside the amount, with a ``charge_unreadable`` notice; a row whose amount does not hold it is left out whole.
        # 1.6.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        return "1.6.1"

    @property
    def detection_priority(self) -> int:
        """High priority - specific broker plugin."""
        return 100

    @property
    def icon_url(self) -> str:
        """FinecoBank logo."""
        return "https://finecobank.com/favicon.ico"

    def can_parse(self, file_path: Path) -> bool:
        """
        Detect Fineco format by checking for distinctive patterns.

        Checks:
        - File has .csv extension
        - Contains the "Dossier" metadata marker
        - Contains the distinctive header columns (Operazione, Data valuta,
          Isin, Controvalore) within the first lines
        """
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=15)
            content_lower = content.lower()

            required_patterns = ["operazione", "data valuta", "isin", "controvalore"]
            if not all(p in content_lower for p in required_patterns):
                return False

            # Fineco-specific metadata marker at the top of the report
            if "dossier" not in content_lower:
                return False

            return True

        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row loop: validation guards, maturity split and fee rules, no nested logic
        """
        Parse a Fineco CSV export file.

        Returns:
            BRIMParseOutput with transactions, warnings, validation issues and
            extracted assets (fake IDs).
        """
        transactions: List[TXCreateItem] = []
        warnings: List[str] = []
        validation_issues: List[BRIMValidationIssue] = []
        # N74 and W-B83: the rows left out because not settled yet, and the rows imported with a required number missing.
        not_settled: List[Tuple[int, List[str]]] = []
        incomplete: List[Tuple[int, List[str], List[str]]] = []
        header: List[str] = []
        today = server_today()
        extracted_assets_raw: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        def _resolve_asset_id(isin: str, ticker: str, name: str, row_num: int) -> int:
            """Assign (or reuse) a fake asset ID keyed by ISIN/ticker/name."""
            nonlocal next_fake_id
            asset_key = isin if isin else ticker if ticker else f"UNKNOWN_ROW_{row_num}"
            if asset_key in asset_to_fake_id:
                return asset_to_fake_id[asset_key]
            fake_id = next_fake_id
            asset_to_fake_id[asset_key] = fake_id
            extracted_assets_raw[fake_id] = {
                "extracted_symbol": ticker if ticker else None,
                "extracted_isin": isin if isin else None,
                "extracted_name": name if name else None,
            }
            next_fake_id -= 1
            return fake_id

        try:
            with self._open_text(file_path) as f:
                reader = csv.reader(f, delimiter=detected_delim)
                rows = list(reader)

            # Locate the header row dynamically (first cell == "Operazione").
            # This tolerates a variable number of metadata lines and both variants.
            header_idx = None
            for idx, row in enumerate(rows):
                if row and row[0].strip().lower() == "operazione":
                    header_idx = idx
                    break

            if header_idx is None:
                raise BRIMParseError("Could not locate the 'Operazione' header row", details={"code": "header_row_not_found"})

            header = [cell.strip() for cell in rows[header_idx]]
            # W-B86: a row the plugin cannot read or does not recognise is left out with the shared notices and the link to open an issue.
            skips = io.RowSkips(rows[header_idx])
            has_commissions = len(rows[header_idx]) > COL_CONTROVALORE + 1

            for offset, row in enumerate(rows[header_idx + 1 :]):
                row_num = header_idx + 2 + offset  # 1-based row number for reporting

                # Skip empty rows
                if not row or all(not cell.strip() for cell in row):
                    continue

                if len(row) < MIN_COLUMNS:
                    skips.unreadable(row_num, row, "too few columns")
                    continue

                # B-52: the operation date records the row (Operazione; Data valuta when it is missing), the value date
                # decides whether it has settled (Data valuta; Operazione when it is missing).
                trade_day = _parse_fineco_date(row[COL_TRADE_DATE])
                value_day = _parse_fineco_date(row[COL_VALUE_DATE])
                tx_date = trade_day or value_day
                settle_day = value_day or trade_day
                if not tx_date or not settle_day:
                    skips.unreadable(row_num, row, "date not readable")
                    continue

                # N74: only settled rows. A value date after the server's today is a movement not settled yet: the whole row
                # (its fee and its maturity premium too) waits for the next export, with a note and no warning.
                if settle_day > today:
                    not_settled.append((row_num, row))
                    continue

                descrizione = row[COL_DESC].strip()
                if not descrizione:
                    skips.unreadable(row_num, row, "empty description")
                    continue

                segno = row[COL_SEGNO].strip().upper()

                tx_type = self._map_transaction_type(descrizione, segno)
                if tx_type is None:
                    skips.unknown(row_num, row, f"unknown operation: '{descrizione}'")
                    continue

                # A trade's Controvalore holds the commission: one that cannot be read stays inside it, with a notice once the row is booked.
                # On any other row, or without a Controvalore, the commission is money of its own, so the row is left out whole.
                fee_unreadable = has_commissions and self._commission_unreadable(row)
                fee_inside = "compravendita" in descrizione.lower() and _parse_fineco_number(row[COL_CONTROVALORE]) is not None
                if fee_unreadable and not fee_inside:
                    skips.unreadable(row_num, row, "invalid fee")
                    continue

                # Verbatim currency from the Divisa column (no FX involvement)
                currency = row[COL_CURRENCY].strip() or "EUR"
                if tx_type != TransactionType.ADJUSTMENT and skips.invalid_currency(row_num, row, currency):
                    continue

                # W-B83: a column the transaction is built from that gives no number. The row is imported as before (an
                # empty Controvalore reads 0, an empty Quantita stays the validation refusal it was); a note names it.
                missing = [header[col] if col < len(header) and header[col] else str(col) for col in REQUIRED_NUMBER_COLUMNS.get(tx_type, ()) if _parse_fineco_number(row[col]) is None]
                if missing:
                    incomplete.append((row_num, row, missing))

                quantity = _parse_fineco_number(row[COL_QUANTITY]) or Decimal("0")
                controvalore = _parse_fineco_number(row[COL_CONTROVALORE]) or Decimal("0")

                ticker = ""  # Fineco reports do not include a ticker column
                isin = row[COL_ISIN].strip()
                name = row[COL_TITOLO].strip()

                # Bond redeemed above par at maturity: split the credited amount into a
                # par-value SELL plus a separate INTEREST leg for the surplus (premio /
                # revaluation = reddito di capitale). The row already carries the nominal
                # in Quantità, so the position is exact (no verify flag needed). Simple
                # redemptions at/below par are left untouched (pass-through).
                maturity_surplus: Optional[Decimal] = None
                if tx_type == TransactionType.SELL and "rimborso" in descrizione.lower() and io.looks_like_bond(name, isin):
                    price = _parse_fineco_number(row[COL_PRICE])
                    if price and price > Decimal("100") and quantity and controvalore:
                        model = io.model_bond_maturity(ctv=controvalore, price=price, held_qty=abs(quantity))
                        if model.nominal > 0 and model.surplus_cash > 0:
                            controvalore = model.principal_cash
                            maturity_surplus = model.surplus_cash

                # W-B92: in a Fineco trade the Controvalore already holds the commission (a purchase) or has it taken off (a
                # sale). The BUY/SELL is booked net of it, and the commission is its own FEE below, so the two together are
                # exactly the Controvalore.
                fee_total = self._sum_commissions(row) if has_commissions else Decimal("0")
                if fee_total > 0 and fee_inside:
                    controvalore = self._net_of_commission(tx_type, controvalore, fee_total)

                # Apply per-type sign conventions (verbatim magnitude from source)
                quantity, cash = self._apply_sign_rules(tx_type, quantity, controvalore, currency)

                # Resolve asset link for asset-bearing types
                asset_id = _resolve_asset_id(isin, ticker, name, row_num)

                operation = self._create_transaction(
                    row_num=row_num,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"{descrizione}: {name}" if name else descrizione,
                    broker_id=broker_id,
                    asset_id=asset_id,
                    type=tx_type,
                    date=tx_date,
                    quantity=quantity,
                    cash=cash,
                    description=f"{descrizione}: {name}" if name else descrizione,
                    tags=["import", "fineco"],
                )

                # Surplus over par at maturity = premio / revaluation → INTEREST income.
                if maturity_surplus is not None and maturity_surplus > 0:
                    self._create_transaction(
                        row_num=row_num,
                        transactions=transactions,
                        validation_issues=validation_issues,
                        context=f"Maturity premium: {name}" if name else "Maturity premium",
                        broker_id=broker_id,
                        asset_id=asset_id,
                        type=TransactionType.INTEREST,
                        date=tx_date,
                        quantity=Decimal("0"),
                        cash=Currency(code=currency, amount=abs(maturity_surplus)),
                        description=f"Rimborso a scadenza — premio/rivalutazione oltre la pari: {name}" if name else "Premio/rivalutazione a scadenza",
                        tags=["import", "fineco", "maturity_premium"],
                    )

                if fee_unreadable and operation is not None:
                    warnings.append(io.coded("charge_unreadable", f"Row {row_num}: a fee or a tax cannot be told apart from the amount, because a number cannot be read. The cash total is right, but that charge is not imported on its own: check it against your statement", row=row_num))

                # Variant B: emit a separate FEE transaction for total commissions, linked to the operation of its row
                # (project 66). A row refused above leaves its commission free, as before.
                if fee_total > 0:
                    fee_fields = {
                        "row_num": row_num,
                        "transactions": transactions,
                        "validation_issues": validation_issues,
                        "context": f"Fineco commissions: {name}" if name else "Fineco commissions",
                        "broker_id": broker_id,
                        "asset_id": asset_id,
                        "type": TransactionType.FEE,
                        "date": tx_date,
                        "quantity": Decimal("0"),
                        "cash": Currency(code=FEE_CURRENCY, amount=-fee_total),
                        "description": f"Commissioni: {name}" if name else "Commissioni",
                        "tags": ["import", "fineco", "fee"],
                    }
                    if operation is None:
                        self._create_transaction(**fee_fields)
                    else:
                        self._create_linked_charge(parent=operation, **fee_fields)

        except BRIMParseError:
            raise
        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions and not not_settled:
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
            "Fineco file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(
            transactions=transactions,
            warnings=[*warnings, *skips.notices(), *self._notes(header, not_settled, incomplete)],
            validation_issues=validation_issues,
            extracted_assets=extracted_assets_typed,
        )

    # -------------------------------------------------------------------------
    # HELPERS
    # -------------------------------------------------------------------------

    @staticmethod
    def _notes(header: List[str], not_settled: List[Tuple[int, List[str]]], incomplete: List[Tuple[int, List[str], List[str]]]) -> List[BRIMNotice]:
        """The info notes of N74 (rows left out, not settled yet) and W-B83 (rows imported with a required number missing),
        each with its source rows as evidence (an empty title: the wizard gives its own)."""
        width = len(header)
        notes: List[BRIMNotice] = []
        if not_settled:
            evidence = BRIMEvidence(title="", headers=list(header), rows=[(cells + [""] * width)[:width] for _, cells in not_settled], row_numbers=[line for line, _ in not_settled], comment=NOT_SETTLED_COMMENT)
            notes.append(BRIMNotice(severity="info", code="fineco_not_yet_settled", message=NOT_SETTLED_MESSAGE.format(n=len(not_settled)), evidence=[evidence], context={"count": len(not_settled)}))
        if incomplete:
            evidence = BRIMEvidence(
                title="",
                headers=[*header, INCOMPLETE_COLUMN],
                rows=[[*(cells + [""] * width)[:width], ", ".join(missing)] for _, cells, missing in incomplete],
                row_numbers=[line for line, _, _ in incomplete],
                comment=INCOMPLETE_COMMENT,
            )
            notes.append(BRIMNotice(severity="info", code="fineco_incomplete_rows", message=INCOMPLETE_MESSAGE.format(n=len(incomplete)), evidence=[evidence], context={"count": len(incomplete), "report_issue": True}))
        return notes

    @staticmethod
    def _map_transaction_type(descrizione: str, segno: str) -> Optional[TransactionType]:
        """Map a Fineco operation description (+ Segno for trades) to a TransactionType."""
        desc = descrizione.lower()

        if "compravendita" in desc:
            if segno == "A":
                return TransactionType.BUY
            if segno == "V":
                return TransactionType.SELL
            return None
        if "dividendo" in desc:
            return TransactionType.DIVIDEND
        if "cedol" in desc:  # "Stacco Cedole"
            return TransactionType.INTEREST
        if "rimborso" in desc:
            return TransactionType.SELL
        if "aumento capitale" in desc:
            return TransactionType.ADJUSTMENT
        return None

    @staticmethod
    def _apply_sign_rules(tx_type: TransactionType, quantity: Decimal, controvalore: Decimal, currency: str):
        """Apply per-type sign conventions, returning (quantity, cash).

        Magnitudes come verbatim from the report; only the sign is set here.
        """
        qty = abs(quantity)
        amount = abs(controvalore)

        if tx_type == TransactionType.BUY:
            return qty, Currency(code=currency, amount=-amount)
        if tx_type == TransactionType.SELL:
            return -qty, Currency(code=currency, amount=amount)
        if tx_type in (TransactionType.DIVIDEND, TransactionType.INTEREST):
            return Decimal("0"), Currency(code=currency, amount=amount)
        if tx_type == TransactionType.ADJUSTMENT:
            # Quantity change, no cash movement
            return qty, None
        # Fallback (should not happen given _map_transaction_type)
        return quantity, Currency(code=currency, amount=amount) if amount else None

    @staticmethod
    def _net_of_commission(tx_type: TransactionType, controvalore: Decimal, fee: Decimal) -> Decimal:
        """The trade's amount without its commission (W-B92): a purchase's Controvalore holds the commission, a sale's has it
        taken off. A purchase whose commission exceeds its Controvalore is inconsistent: it is left as printed, never inverted."""
        if tx_type == TransactionType.BUY:
            return controvalore - fee if controvalore >= fee else controvalore
        if tx_type == TransactionType.SELL:
            return controvalore + fee
        return controvalore

    @staticmethod
    def _commission_unreadable(row: List[str]) -> bool:
        """Whether a Variant-B commission column holds something that is no number."""
        return any(io.fee_is_unreadable(row[col], _parse_fineco_number(row[col]), None) for col in COMMISSION_COLS if col < len(row))

    @staticmethod
    def _sum_commissions(row: List[str]) -> Decimal:
        """Sum the Variant-B commission columns (absolute value)."""
        total = Decimal("0")
        for col in COMMISSION_COLS:
            if col < len(row):
                val = _parse_fineco_number(row[col])
                if val is not None:
                    total += abs(val)
        return total

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/fineco/"

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "fineco"
