"""Danske Bank importer: the parse of the combined file: transactions, todos, notices and truth points."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMAbsorbed, BRIMAbsorbedRow, BRIMCheckpoint, BRIMEvidence, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMNotice, BRIMParseOutput, BRIMTruthCash, BRIMTruthPosition, BRIMValidationIssue, BRIMVerification
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim_providers.broker_danske_bank._classify import _cash_label_class
from backend.app.services.brim_providers.broker_danske_bank._common import _DEMERGER_NEW, _EXCLUDED_ORDER, _INCOME, _REPORTED_EXCLUSIONS, _SILENT_EXCLUSIONS, _STANDALONE_TYPES, _TRUTH_KINDS, COMBINED_HEADERS, CURRENCY, HISTORY_TAG, ZERO, _to_date, _to_decimal, logger
from backend.app.services.financial_math.trade_amount import amount_from_unit_price

# =============================================================================
# PARSE OF THE COMBINED FILE
# =============================================================================

_CUSTODY_EVIDENCE = (
    ("Kauppapäivä", "custody:Kauppapäivä"),
    ("Arvopäivä", "custody:Arvopäivä"),
    ("Sijoituskohde", "custody:Sijoituskohde"),
    ("Määrä", "custody:Määrä"),
    ("Kurssi", "custody:Kurssi"),
    ("Summa", "custody:Summa"),
    ("Valuutta", "custody:H"),
    ("Toimeksiantotyyppi", "custody:Toimeksiantotyyppi"),
)
_CASH_EVIDENCE = (("Pvm", "cash:Pvm"), ("Saaja/Maksaja", "cash:Saaja/Maksaja"), ("Määrä", "cash:Määrä"), ("Saldo", "cash:Saldo"))

Row = Dict[str, str]
Line = Tuple[int, Row]

_EXCLUDED_MESSAGES = {
    "no_counterpart": "Rows with no counterpart in the other file, not imported: {n}.",
    "ambiguous": "Rows that match no single row of the other file, not imported: {n}.",
    "not_yet_settled": "Trades paid after the last day of the cash statement: {n}. They come with the next import.",
    "outside_cash_coverage": "Trades paid before the first day of the cash statement, not imported: {n}.",
    "status": "Rows that are not executed or booked, with a status the importer does not know, not imported: {n}. If they are real movements, open an issue on GitHub so that the case can be handled:",
    "unknown_type": "Rows of an unknown type, not imported: {n}.",
    "invalid": "Invalid rows, not imported: {n}.",
    "superseded": "Rows replaced by a newer file that covers the same days: {n}.",
}
_EXCLUDED_COMMENT = "These rows are not imported. If one of them is a real movement, add it by hand."
# Where adding a row by hand would double it: it comes with a later import, or another file already holds its days.
_EXCLUDED_COMMENTS = {
    "not_yet_settled": "These trades come with the next import, once the cash statement shows their payment. Do not add them by hand.",
    "superseded": "A newer file covers the same days and is used instead. There is nothing to add.",
}


def _evidence(title: str, comment: str, lines: Sequence[Line], columns: Sequence[Tuple[str, str]]) -> BRIMEvidence:
    return BRIMEvidence(
        title=title,
        headers=[header for header, _ in columns],
        rows=[[row.get(column, "") for _, column in columns] for _, row in lines],
        row_numbers=[number for number, _ in lines],
        comment=comment,
    )


def _row_evidence(lines: Sequence[Line], comment: str) -> List[BRIMEvidence]:
    """One table for the custody side and one for the cash side, as far as the rows have them."""
    custody = [line for line in lines if line[1].get("custody:Toimeksiantotyyppi")]
    cash = [line for line in lines if line[1].get("cash:Saaja/Maksaja")]
    tables = []
    if custody:
        tables.append(_evidence("Securities transactions", comment, custody, _CUSTODY_EVIDENCE))
    if cash:
        tables.append(_evidence("Cash transactions", comment, cash, _CASH_EVIDENCE))
    return tables


def _read_combined(path: Path) -> List[Line]:
    return core.read_combined_lines(path, COMBINED_HEADERS, message="Not a Danske Bank combined file: columns are missing", code="danske_combined_columns_missing")


@dataclass
class _TruthCash:
    zone: str
    amount: Optional[Decimal]
    reason: str
    evidence: List[BRIMEvidence]


class _CombinedParser:
    """Rebuilds transactions, todos, notices and truth points from the combined file."""

    def __init__(self, provider: BRIMProvider, broker_id: int):
        self.provider = provider
        self.broker_id = broker_id
        self.transactions: List[TXCreateItem] = []
        self.issues: List[BRIMValidationIssue] = []
        self.todos: List[BRIMFieldTodo] = []
        self.assets: Dict[int, BRIMExtractedAssetInfo] = {}
        self.fake_ids: Dict[str, int] = {}
        self.excluded: Dict[str, List[Line]] = defaultdict(list)
        self.deferred: List[Line] = []
        self.deposits: List[Line] = []
        self.mismatched: List[Line] = []
        self.discarded: List[Line] = []
        #: The trades whose commission was split from the sum paid (project 66, P2c): the info note lists them.
        self.split_trades: List[Line] = []
        #: The standalone taxes and withdrawals: a tax is linked to the one withdrawal of its day once every row is read.
        self.cash_taxes: List[Tuple[int, TXCreateItem]] = []
        self.cash_withdrawals: Dict[date, List[TXCreateItem]] = defaultdict(list)
        self.absorbed: Dict[date, List[BRIMAbsorbedRow]] = defaultdict(list)
        self.truth_cash: Dict[date, _TruthCash] = {}
        self.positions: Dict[date, List[BRIMTruthPosition]] = defaultdict(list)
        self.verifications: List[BRIMVerification] = []
        self.handlers: Dict[str, Callable[[int, Row], None]] = {
            "pair": self._pair,
            "standalone": self._standalone,
            "excluded": self._excluded,
            "summarized": self._nothing,
            "deferred": self._deferred,
            "truth_cash": self._truth_cash,
            "truth_position": self._truth_position,
            "verification": self._verification,
        }

    # ----------------------------------------------------------------- dispatch

    def add(self, line: int, row: Row) -> None:
        handler = self.handlers.get(row["lf_row_kind"])
        if handler is None:
            raise BRIMParseError(
                f"Line {line} of the combined file has an unknown kind",
                details={
                    "line": line,
                    "kind": row["lf_row_kind"],
                    "code": "danske_combined_line_unknown_kind",
                    "context": {"line": line, "kind": row["lf_row_kind"]},
                },
            )
        if row["lf_checkpoint"] and row["lf_row_kind"] not in _TRUTH_KINDS:
            self._absorb(line, row)
        handler(line, row)

    def _absorb(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["cash:Määrä"])
        day = _to_date(row["cash:Pvm"])
        if amount is None or day is None:
            return
        self.absorbed[date.fromisoformat(row["lf_checkpoint"])].append(BRIMAbsorbedRow(as_of=day, currency=CURRENCY, amount=amount, label=row["cash:Saaja/Maksaja"] or None))

    def _nothing(self, line: int, row: Row) -> None:
        return None

    def _fake_id(self, name: str) -> int:
        key = core.norm(name)
        if key not in self.fake_ids:
            fake_id = FAKE_ASSET_ID_BASE - len(self.fake_ids)
            self.fake_ids[key] = fake_id
            self.assets[fake_id] = BRIMExtractedAssetInfo(extracted_name=name.strip())
        return self.fake_ids[key]

    def _create(self, line: int, context: str, **fields: Any) -> Optional[TXCreateItem]:
        return self.provider._create_transaction(row_num=line, transactions=self.transactions, validation_issues=self.issues, context=context, broker_id=self.broker_id, **fields)

    @staticmethod
    def _required(line: int, *values: Any) -> None:
        if any(value is None for value in values):
            raise BRIMParseError(
                f"Line {line} of the combined file is incomplete",
                details={"line": line, "code": "danske_combined_line_incomplete", "context": {"line": line}},
            )

    # ----------------------------------------------------------------- rows

    def _pair(self, line: int, row: Row) -> None:
        quantity = _to_decimal(row["custody:Määrä"])
        amount = _to_decimal(row["cash:Määrä"])
        # B-52: the operation date, Kauppapäivä; the bank moves the cash on the value date (the cash row's Pvm), which the
        # truths account for (_Analysis.in_flight).
        day = _to_date(row["custody:Kauppapäivä"])
        self._required(line, quantity, amount, day)
        name = row["custody:Sijoituskohde"]
        label = row["cash:Saaja/Maksaja"]
        order_type = row["custody:Toimeksiantotyyppi"]
        if core.norm(order_type) == _INCOME:
            tx_type, delta = TransactionType.DIVIDEND, ZERO
        else:
            tx_type, delta = (TransactionType.BUY if quantity > 0 else TransactionType.SELL), quantity
        # Project 66, P2c (the developer's decision of 16/11): a trade whose sum paid quantity × price explains is booked at
        # quantity × price, and the difference becomes its commission, a FEE linked to it. A sum it does not explain (a
        # price in another currency) keeps today's proposal; a difference of zero has nothing to split.
        split = _trade_split(tx_type, quantity, row, amount)
        trade_amount = amount if split is None else (-split.gross if tx_type == TransactionType.BUY else split.gross)
        asset_id = self._fake_id(name)
        created = self._create(
            line,
            label,
            asset_id=asset_id,
            type=tx_type,
            date=day,
            quantity=delta,
            cash=Currency(code=CURRENCY, amount=trade_amount),
            description=f"{label} ({order_type})"[:500],
            tags=["import", HISTORY_TAG],
        )
        if created is None:
            return
        if tx_type != TransactionType.DIVIDEND and split is None:
            self.todos.append(_charges_todo(len(self.transactions) - 1, line, row, tx_type, quantity, amount))
        elif split is not None and split.charges > ZERO:
            self.provider._create_linked_charge(
                line,
                self.transactions,
                self.issues,
                created,
                context=f"Fee: {label}",
                broker_id=self.broker_id,
                asset_id=asset_id,
                type=TransactionType.FEE,
                date=day,
                quantity=ZERO,
                cash=Currency(code=CURRENCY, amount=-split.charges),
                description=f"Palkkio: {label} ({order_type})"[:500],
                tags=["import", HISTORY_TAG],
            )
            self.split_trades.append((line, row))
        if not core.compatible(name, _cash_label_class(label, amount)[1]):
            self.mismatched.append((line, row))

    def _standalone(self, line: int, row: Row) -> None:
        if row["custody:Toimeksiantotyyppi"]:
            self._demerger(line, row)
        else:
            self._cash_row(line, row)

    def _demerger(self, line: int, row: Row) -> None:
        quantity = _to_decimal(row["custody:Määrä"])
        day = _to_date(row["custody:Kauppapäivä"])  # B-52: the operation date (an event has both dates equal)
        self._required(line, quantity, day)
        name = row["custody:Sijoituskohde"]
        order_type = row["custody:Toimeksiantotyyppi"]
        created = self._create(
            line,
            order_type,
            asset_id=self._fake_id(name),
            type=TransactionType.ADJUSTMENT,
            date=day,
            quantity=quantity,
            description=f"{order_type}: {name}"[:500],
            tags=["import", HISTORY_TAG, "demerger"],
        )
        if created is not None:
            self.todos.append(_demerger_todo(len(self.transactions) - 1, line, row, new_line=core.norm(order_type) == _DEMERGER_NEW))

    def _cash_row(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["cash:Määrä"])
        day = _to_date(row["cash:Pvm"])
        self._required(line, amount, day)
        label = row["cash:Saaja/Maksaja"]
        klass, _ = _cash_label_class(label, amount)
        tx_type = _STANDALONE_TYPES.get(klass)
        if tx_type is None:
            raise BRIMParseError(
                f"Line {line} of the combined file is not a standalone cash row",
                details={"line": line, "code": "danske_combined_line_not_cash", "context": {"line": line}},
            )
        created = self._create(line, label, type=tx_type, date=day, cash=Currency(code=CURRENCY, amount=amount), description=label[:500], tags=["import", HISTORY_TAG])
        if created is not None and created.type == TransactionType.TAX:
            self.cash_taxes.append((line, created))
        elif created is not None and created.type == TransactionType.WITHDRAWAL:
            self.cash_withdrawals[day].append(created)
        if klass == "deposit":
            self.deposits.append((line, row))

    def _excluded(self, line: int, row: Row) -> None:
        self.excluded[row["lf_reason"] or "invalid"].append((line, row))

    def _deferred(self, line: int, row: Row) -> None:
        self.deferred.append((line, row))

    # ----------------------------------------------------------------- truth rows

    def _truth_cash(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["lf_value"]) if row["lf_value"] else None
        comment = "The balance the bank states at the end of the day, before the period of the securities file."
        evidence = _row_evidence([(line, row)], comment) if row["cash:Saaja/Maksaja"] else []
        self.truth_cash[date.fromisoformat(row["lf_checkpoint"])] = _TruthCash(zone=row["lf_zone"], amount=amount, reason=row["lf_reason"], evidence=evidence)

    def _truth_position(self, line: int, row: Row) -> None:
        proof = row["lf_proof"]
        if proof.startswith("discarded:") or not row["lf_value"]:
            self.discarded.append((line, row))
            return
        exactness = proof.split(":", 1)[0]
        quantity = _to_decimal(row["lf_value"])
        self._required(line, quantity)
        position = BRIMTruthPosition(asset_id=self._fake_id(row["custody:Sijoituskohde"]), quantity=quantity, exactness=exactness)
        self.positions[date.fromisoformat(row["lf_checkpoint"])].append(position)

    def _verification(self, line: int, row: Row) -> None:
        amount = _to_decimal(row["lf_value"])
        self._required(line, amount)
        comment = "The balance the bank states at the end of the day: it is compared with LibreFolio, and nothing is corrected from it."
        evidence = _row_evidence([(line, row)], comment) if row["cash:Saaja/Maksaja"] else []
        self.verifications.append(BRIMVerification(as_of=date.fromisoformat(row["lf_checkpoint"]), cash=[BRIMTruthCash(currency=row["lf_currency"] or CURRENCY, amount=amount)], evidence=evidence))

    # ----------------------------------------------------------------- output

    def _checkpoint(self, day: date) -> BRIMCheckpoint:
        truth = self.truth_cash[day]
        kind = "opening" if truth.zone == "before" else "gap"
        rows = self.absorbed.get(day, [])
        sums: Dict[str, Decimal] = defaultdict(lambda: ZERO)
        for item in rows:
            sums[item.currency] += item.amount
        cash = [BRIMTruthCash(currency=CURRENCY, amount=truth.amount)] if truth.amount is not None else []
        opening = [BRIMTruthCash(currency=CURRENCY, amount=truth.amount - sums[CURRENCY])] if kind == "opening" and truth.amount is not None else []
        absorbed = BRIMAbsorbed(count=len(rows), cash=[BRIMTruthCash(currency=code, amount=amount) for code, amount in sorted(sums.items())], rows=rows, opening_cash=opening)
        return BRIMCheckpoint(as_of=day, kind=kind, cash=cash, positions=self.positions.get(day, []), absorbed=absorbed, evidence=truth.evidence)

    def _link_cash_taxes(self) -> None:
        """Each tax of the account («vero osakesäästötililtä») → the one withdrawal of its day (project 66, P2c): the tax the
        bank withholds on a withdrawal from the equity savings account. With none, or several, it stays free. Linked once
        every row is read, because the statement lists the newest first and the output keeps its order."""
        for line, tax in self.cash_taxes:
            withdrawals = self.cash_withdrawals.get(tax.date, [])
            if len(withdrawals) == 1:
                self.provider._link_existing_charge(tax, withdrawals[0], self.transactions, row_num=line)

    def output(self) -> BRIMParseOutput:
        self._link_cash_taxes()
        return BRIMParseOutput(
            transactions=self.transactions,
            warnings=self._notices(),
            validation_issues=self.issues,
            field_todos=self.todos,
            extracted_assets=self.assets,
            checkpoints=[self._checkpoint(day) for day in sorted(self.truth_cash)],
            verifications=sorted(self.verifications, key=lambda item: item.as_of),
        )

    def _notices(self) -> List[BRIMNotice]:
        notices = []
        for reason in sorted(self.excluded, key=lambda item: (_EXCLUDED_ORDER.index(item) if item in _EXCLUDED_ORDER else len(_EXCLUDED_ORDER), item)):
            lines = self.excluded[reason]
            if reason in _SILENT_EXCLUSIONS:
                # Known and safe to leave out (W-B85): no notice, a log line; the rows stay in the set's accounting.
                logger.info("Danske Bank rows left out without a notice", reason=reason, count=len(lines))
                continue
            message = _EXCLUDED_MESSAGES.get(reason, "Rows left out: {n}.").format(n=len(lines))
            # A trade not settled yet is no problem: it arrives with the next import (only settled rows, N74): a note. The other
            # reasons ask the user to look.
            severity = "info" if reason == "not_yet_settled" else "warning"
            context: Dict[str, Any] = {"count": len(lines), "reason": reason}
            if reason in _REPORTED_EXCLUSIONS:
                # Unknown (W-B85): the wizard shows the link «open an issue on GitHub» under this warning.
                context["report_issue"] = True
            notices.append(BRIMNotice(severity=severity, code=f"excluded_{reason}", message=message, evidence=_row_evidence(lines, _EXCLUDED_COMMENTS.get(reason, _EXCLUDED_COMMENT)), context=context))
        notices.extend(self._info_notices())
        return notices

    def _info_notices(self) -> List[BRIMNotice]:
        notices = []
        if self.deferred:
            message = f"Cash movements after the last day of the securities file: {len(self.deferred)}. They come with the next import."
            notices.append(BRIMNotice(severity="info", code="deferred_rows", message=message, evidence=_row_evidence(self.deferred, "The securities rows of these trades are in the next securities file."), context={"count": len(self.deferred)}))
        if self.mismatched:
            message = f"Matched trades whose names differ: {len(self.mismatched)}. Check them."
            comment = "Date, amount and direction match, so the rows were matched. The names differ, though: check that it is the same trade."
            notices.append(BRIMNotice(severity="warning", code="name_mismatch", message=message, evidence=_row_evidence(self.mismatched, comment), context={"count": len(self.mismatched)}))
        if self.discarded:
            message = f"Holding quantities the files cannot prove reliably, not used to check the holdings: {len(self.discarded)}."
            comment = "The row would have stated the quantity held, but the same security has other trades, or rows left out, close by."
            proofs = sorted({row["lf_proof"] for _, row in self.discarded})
            notices.append(BRIMNotice(severity="info", code="proof_discarded", message=message, evidence=_row_evidence(self.discarded, comment), context={"count": len(self.discarded), "proofs": proofs}))
        broken = sorted(day for day, truth in self.truth_cash.items() if truth.reason == "balance_chain_broken")
        if broken:
            message = "The balances of the cash statement do not add up with its movements: they are only compared, never used for a correction."
            notices.append(BRIMNotice(severity="warning", code="balance_chain_broken", message=message, context={"dates": [day.isoformat() for day in broken]}))
        if self.split_trades:
            count = len(self.split_trades)
            subject = "1 trade: the commission inside its amount became a Fee of its own, linked to the trade." if count == 1 else f"{count} trades: the commission inside their amount became a Fee of its own, linked to each trade."
            comment = "Quantity × price explains the amount: the trade is recorded at quantity × price, and the difference is its commission."
            notices.append(BRIMNotice(severity="info", code="danske_trade_charges_split", message=f"{subject} Your cash does not change.", evidence=_row_evidence(self.split_trades, comment), context={"count": count}))
        if self.deposits:
            message = f"Credits recorded as deposits, because only money can be paid into an equity savings account: {len(self.deposits)}. Check them."
            notices.append(BRIMNotice(severity="info", code="deposit_assumed", message=message, evidence=_row_evidence(self.deposits, "The payer's name is not a known kind of movement, so the row was read as a deposit."), context={"count": len(self.deposits)}))
        return notices


@dataclass(frozen=True)
class _Split:
    """A trade's sum paid as quantity × price (``gross``) and the commission inside it (``charges``, ≥ 0)."""

    gross: Decimal
    charges: Decimal


def _trade_split(tx_type: TransactionType, quantity: Decimal, row: Row, amount: Decimal) -> Optional[_Split]:
    """The split of a trade's sum paid when quantity × price explains it (project 66, P2c); ``None`` when it does not.

    The bank gives only Summa (the fee column is always 0). The commission is the difference from quantity × price when
    it is not negative and at most ``max(15 €, 1 % of the gross)``; outside that the price is not in euros and the file
    says nothing. A price of zero explains nothing. A dividend has no commission.
    """
    if tx_type == TransactionType.DIVIDEND:
        return None
    price = _to_decimal(row["custody:Kurssi"]) or ZERO
    # The bank's Summa is in cents: the gross it is compared with is quantity × price to the cent, half to even.
    gross = amount_from_unit_price(abs(quantity), price, None).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    if gross <= ZERO:
        return None
    charges = abs(amount) - gross if tx_type == TransactionType.BUY else gross - abs(amount)
    return _Split(gross=gross, charges=charges) if ZERO <= charges <= max(Decimal("15"), gross / 100) else None


def _charges_todo(tx_index: int, line: int, row: Row, tx_type: TransactionType, quantity: Decimal, amount: Decimal) -> BRIMFieldTodo:
    """A trade whose sum paid quantity × price does not explain (``_trade_split`` is ``None``): Summa includes the
    commission (the fee column is always 0), and only the trade confirmation can split it."""
    name = row["custody:Sijoituskohde"]
    # Quantity × price does not explain the sum (``_trade_split``): the price is not in euros, or it is zero. The file
    # cannot say the commission, so the todo proposes no amount (project 66, P2c).
    suggestions = [
        "The price may be in a currency other than the euro, so the file cannot say the commission.",
        "The exact figures are on the trade confirmation: open the transaction in your online bank.",
    ]
    context: Dict[str, Any] = {
        "row": line,
        "cash": core.money(abs(amount)),
        "currency": CURRENCY,
        "compare_nominal": False,
        "split_hint": "trade_charges",
        "split_suggestions": suggestions,
        "split_suggestion_codes": ["price_currency_unknown", "trade_confirmation"],
        # What the UI's wording reads (``importWizard.brimNotice.danske_trade_charges_included``, project 66): the
        # security and the direction of the trade, so the note shows in the user's language.
        "name": name,
        "type": tx_type.value,
    }
    subject = "purchase" if tx_type == TransactionType.BUY else "sale"
    comment = "The bank states only the total: the fee column is always 0, so the commission is inside the amount. The cash is right; to track fees separately, split the row."
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="cash",
        severity="warning",
        reason_code="danske_trade_charges_included",
        message=f"Row {line}: {subject} of {name} — the amount includes the commission.",
        context=context,
        evidence=_row_evidence([(line, row)], comment),
    )


def _demerger_todo(tx_index: int, line: int, row: Row, *, new_line: bool) -> BRIMFieldTodo:
    name = row["custody:Sijoituskohde"]
    if new_line:
        comment = "A demerger is tax neutral: the cost of the old share is divided among the new ones in the ratio the Finnish Tax Administration announces. The file does not state the cost."
        return BRIMFieldTodo(
            tx_index=tx_index,
            field="cost_basis_override",
            severity="blocker",
            reason_code="demerger",
            message=f"Row {line}: {name} received in a demerger — enter the cost per unit.",
            context={"row": line, "name": name},
            evidence=_row_evidence([(line, row)], comment),
        )
    comment = "The old row removes the whole holding. LibreFolio does not move its cost to the new rows: enter the cost of the new rows."
    return BRIMFieldTodo(
        tx_index=tx_index,
        field="quantity",
        severity="warning",
        reason_code="demerger_old_leg",
        message=f"Row {line}: {name} leaves in a demerger — the invested capital does not go down by itself.",
        context={"row": line, "name": name},
        evidence=_row_evidence([(line, row)], comment),
    )
