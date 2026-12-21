"""Danske Bank importer: the combined table (the derived file the parse reads)."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional

from backend.app.schemas.brim import BRIMCombinedTable
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim_providers.broker_danske_bank._analysis import _Analysis
from backend.app.services.brim_providers.broker_danske_bank._common import _PAIRED, _TRUTH_KINDS, CASH_COLUMNS, COMBINED_HEADERS, CURRENCY, CUSTODY_COLUMNS, ZERO
from backend.app.services.brim_providers.broker_danske_bank._rows import _CashRow, _CustodyRow

# =============================================================================
# THE COMBINED TABLE
# =============================================================================


def _line(kind: str, *, zone: str = "", reason: str = "", checkpoint: Optional[date] = None, source: str = "", match_key: str = "", value: str = "", currency: str = "", proof: str = "", custody: Optional[_CustodyRow] = None, cash: Optional[_CashRow] = None) -> List[str]:
    values = core.lf_cells(kind, zone=zone, reason=reason, checkpoint=checkpoint, source=source, match_key=match_key, value=value, currency=currency, proof=proof)
    for column in CUSTODY_COLUMNS:
        values[f"custody:{column}"] = custody.cells.get(column, "") if custody else ""
    for column in CASH_COLUMNS:
        values[f"cash:{column}"] = cash.cells.get(column, "") if cash else ""
    return [values[header] for header in COMBINED_HEADERS]


class _TableBuilder(core.CombinedTableBuilder):
    """Writes the analysis as the combined table: one line per source row, plus the truth rows."""

    def __init__(self, analysis: _Analysis):
        super().__init__()
        self.analysis = analysis
        self.summary_checkpoints: List[Dict[str, Any]] = []
        self.summary_verifications: List[Dict[str, Any]] = []

    def build(self) -> BRIMCombinedTable:
        self._data_lines()
        for segment in self.analysis.timeline:
            self._checkpoint_lines(segment)
        self._final_verification()
        return BRIMCombinedTable(headers=list(COMBINED_HEADERS), rows=self._sorted_rows(), summary=self._summary())

    def _data_lines(self) -> None:
        analysis = self.analysis
        for custody, cash in analysis.pairs:
            key = core.data_key(cash.value, 0, custody.file_index, custody.row)
            match = core.match_key_text(cash.value, cash.amount, CURRENCY)
            self._add(key, _line("pair", zone=cash.outcome.zone, source=f"{custody.source} + {cash.source}", match_key=match, custody=custody, cash=cash))
        paired = core.paired_ids(analysis.pairs)
        for row in [*analysis.custody, *(item for item in analysis.superseded if isinstance(item, _CustodyRow))]:
            if id(row) not in paired:
                self._add(core.data_key(row.day, 0, row.file_index, row.row), self._custody_line(row))
        for row in [*analysis.cash, *(item for item in analysis.superseded if isinstance(item, _CashRow))]:
            if id(row) not in paired:
                self._add(core.data_key(row.value, 1, row.file_index, row.row), self._cash_line(row))

    @staticmethod
    def _custody_line(row: _CustodyRow) -> List[str]:
        outcome = row.outcome
        match = core.match_key_text(row.value, row.summa, row.currency) if row.klass in _PAIRED else ""
        return _line(outcome.kind, zone=outcome.zone, reason=outcome.reason, checkpoint=outcome.checkpoint, source=row.source, match_key=match, custody=row)

    @staticmethod
    def _cash_line(row: _CashRow) -> List[str]:
        outcome = row.outcome
        match = core.match_key_text(row.value, row.amount, CURRENCY) if row.klass in _PAIRED else ""
        return _line(outcome.kind, zone=outcome.zone, reason=outcome.reason, checkpoint=outcome.checkpoint, source=row.source, match_key=match, cash=row)

    def _checkpoint_lines(self, segment: core.Segment) -> None:
        analysis = self.analysis
        chain = analysis.chain
        day = segment.checkpoint
        if segment.kind == "opening" and chain.days and day < chain.days[0] - timedelta(days=1):
            # B-52, A13: the opening precedes the cash statement. Its truth is the statement's first balance, in value-date
            # terms (the developer, 20/10/2026): what settled between the opening and that day is inside it, and lands in the
            # opening a few days early.
            day = chain.days[0] - timedelta(days=1)
        balance = chain.balance_at(day) if chain.covers(day) else None
        source = chain.source_at(day) if balance is not None else None
        amount, reason = None, ""
        # B-52: the trades in flight on the checkpoint, already recorded on their trade date, not yet booked by the bank.
        flight_cash, flight_quantities = analysis.in_flight(segment.checkpoint)
        if balance is None:
            reason = "not_covered"
        elif chain.breaks:
            reason = "balance_chain_broken"
            self._verification_line(segment.checkpoint, segment.zone, balance + flight_cash, source)
        else:
            amount = balance + analysis.border_cash(segment) + flight_cash
        self._add(
            core.truth_key(segment.checkpoint, 0, ""),
            _line("truth_cash", zone=segment.zone, reason=reason, checkpoint=segment.checkpoint, source=source.source if source else "", value=core.money(amount) if amount is not None else "", currency=CURRENCY if amount is not None else "", cash=source),
        )
        proofs = analysis.proofs(segment)
        for proof in proofs:
            quantity = core.plain(proof.quantity + flight_quantities.get(proof.row.title, ZERO)) if proof.quantity is not None and not proof.reason else ""
            self._add(core.truth_key(segment.checkpoint, 1, proof.row.title), _line("truth_position", zone=segment.zone, checkpoint=segment.checkpoint, source=proof.row.source, value=quantity, proof=proof.proof_text, custody=proof.row))
        self.summary_checkpoints.append(
            {
                "as_of": segment.checkpoint.isoformat(),
                "kind": segment.kind,
                "cash": core.money(amount) if amount is not None else None,
                "positions": sum(1 for proof in proofs if not proof.reason),
                "absorbed": self._absorbed_count(segment.checkpoint),
            }
        )

    def _absorbed_count(self, checkpoint: date) -> int:
        return sum(1 for row in self.analysis.cash if row.outcome.checkpoint == checkpoint and row.amount is not None and row.value is not None)

    def _verification_line(self, day: date, zone: str, balance: Decimal, source: Optional[_CashRow]) -> None:
        self._add(
            core.truth_key(day, 2, ""),
            _line("verification", zone=zone, checkpoint=day, source=source.source if source else "", value=core.money(balance), currency=CURRENCY, cash=source),
        )
        self.summary_verifications.append({"as_of": day.isoformat(), "cash": core.money(balance)})

    def _final_verification(self) -> None:
        day = self.analysis.verification_day()
        if day is None:
            return
        chain = self.analysis.chain
        self._verification_line(day, core.zone(self.analysis.timeline, day)[0], chain.balance_at(day) + self.analysis.in_flight(day)[0], chain.source_at(day))

    def _summary(self) -> Dict[str, Any]:
        analysis = self.analysis
        return {
            "rows": {"custody": sum(len(rows) for rows in analysis.custody_files), "cash": sum(len(rows) for rows in analysis.cash_files)},
            **core.outcome_counts(self.lines, _TRUTH_KINDS),
            "segments": [{"start": segment.start.isoformat(), "end": segment.end.isoformat()} for segment in analysis.timeline],
            "gaps": [{"start": gap.start.isoformat(), "end": gap.end.isoformat()} for gap in analysis.gaps()],
            "checkpoints": self.summary_checkpoints,
            "verifications": self.summary_verifications,
            "balance_chain": "broken" if analysis.chain.breaks else "ok",
            "overlap_mismatch_days": sum(len(days) for days in analysis.mismatch.values()),
        }
