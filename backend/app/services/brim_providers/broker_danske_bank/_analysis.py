"""Danske Bank importer: the analysis of the exports, from which the combined table is written."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.app.schemas.brim import BRIMNotice
from backend.app.schemas.common import DateRangeModel
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim_providers.broker_danske_bank._classify import _classify_cash, _classify_custody
from backend.app.services.brim_providers.broker_danske_bank._common import _MOVEMENTS, _PAIRED, _STANDALONE_TYPES, LAG_BUSINESS_DAYS, PROOF_WINDOW_DAYS, ZERO
from backend.app.services.brim_providers.broker_danske_bank._pairing import _cash_spans, _chain, _Movement, _pair_rows, _Proof, _proven_segments, _raw_segments
from backend.app.services.brim_providers.broker_danske_bank._rows import _CashRow, _CustodyRow, _Outcome, _read_cash, _read_custody

# =============================================================================
# THE ANALYSIS
# =============================================================================


class _Analysis:
    """Everything the plugin knows about a set: classes, pairs, zones, truth points."""

    def __init__(self, members: Dict[str, List[Path]]):
        custody_paths = list(members.get("custody", []))
        cash_paths = list(members.get("cash", []))
        self.custody_files = [_read_custody(path, index + 1, len(custody_paths)) for index, path in enumerate(custody_paths)]
        self.cash_files = [_read_cash(path, index + 1, len(cash_paths)) for index, path in enumerate(cash_paths)]
        custody_merge = core.RoleMerge(self.custody_files, lambda row: row.trade)
        cash_merge = core.RoleMerge(self.cash_files, lambda row: row.value)
        self.custody: List[_CustodyRow] = custody_merge.kept
        self.cash: List[_CashRow] = cash_merge.kept
        self.superseded: List[Any] = [*custody_merge.superseded, *cash_merge.superseded]
        self.mismatch = {"custody": custody_merge.mismatch_days, "cash": cash_merge.mismatch_days}
        for row in [*self.custody, *custody_merge.superseded]:
            row.klass = _classify_custody(row)
        for row in [*self.cash, *cash_merge.superseded]:
            row.klass, row.name = _classify_cash(row)
        self.pairs, ambiguous = _pair_rows(self.custody, self.cash)
        self.ambiguous = {id(row) for row in ambiguous}
        paired = {id(row) for pair in self.pairs for row in pair}
        unpaired_cash = [row for row in self.cash if row.klass in _PAIRED and id(row) not in paired and id(row) not in self.ambiguous]
        self.segments = _proven_segments(_raw_segments(self.custody_files), unpaired_cash)
        self.chain = _chain(self.cash)
        self.first_cash = self.chain.days[0] if self.chain.days else None
        self.cash_spans = _cash_spans(self.cash_files)
        self.timeline = core.build_timeline(self.segments, LAG_BUSINESS_DAYS)
        if self.timeline:
            self._settle()

    # ----------------------------------------------------------------- outcomes

    def _absorbing(self, zone: str) -> Optional[date]:
        return self.timeline[0].checkpoint if zone == "before" else None

    def _settle(self) -> None:
        for custody, cash in self.pairs:
            zone, _ = core.zone(self.timeline, cash.value)
            custody.outcome = _Outcome("pair", zone)
            cash.outcome = _Outcome("pair", zone)
        for row in self.custody:
            if not row.outcome.kind:
                self._settle_custody(row)
        for row in self.cash:
            if not row.outcome.kind:
                self._settle_cash(row)
        for row in self.superseded:
            row.outcome = _Outcome("excluded", core.zone(self.timeline, row.day)[0], "superseded")

    def _settle_custody(self, row: _CustodyRow) -> None:
        zone, _ = core.zone(self.timeline, row.day)
        if id(row) in self.ambiguous:
            row.outcome = _Outcome("excluded", zone, "ambiguous")
        elif row.klass in _PAIRED:
            row.outcome = _Outcome("excluded", zone, self._unpaired_custody_reason(row))
        elif row.klass in ("demerger_old", "demerger_new"):
            row.outcome = _Outcome("standalone", zone)
        else:
            row.outcome = _Outcome("excluded", zone, row.klass)

    def _unpaired_custody_reason(self, row: _CustodyRow) -> str:
        if not self.cash_spans:
            return "outside_cash_coverage"
        if row.value > self.cash_spans[-1][1]:
            return "not_yet_settled"
        if not any(start <= row.value <= end for start, end in self.cash_spans):
            return "outside_cash_coverage"
        return "no_counterpart"

    def _settle_cash(self, row: _CashRow) -> None:
        zone, index = core.zone(self.timeline, row.value)
        if id(row) in self.ambiguous:
            row.outcome = _Outcome("excluded", zone, "ambiguous", self._absorbing(zone))
        elif row.klass in _PAIRED:
            row.outcome = self._unpaired_cash_outcome(row, zone, index)
        elif row.klass in _STANDALONE_TYPES:
            row.outcome = _Outcome("standalone", zone, checkpoint=self._absorbing(zone))
        elif row.klass == "unknown_type":
            row.outcome = _Outcome("excluded", zone, "unknown_type", self._absorbing(zone))
        else:
            row.outcome = _Outcome("excluded", zone, row.klass)

    def _unpaired_cash_outcome(self, row: _CashRow, zone: str, index: int) -> _Outcome:
        """Design 3.4.2, row "cash that pairs, without counterpart"."""
        segment = self.timeline[index]
        if zone in ("before", "gap"):
            return _Outcome("summarized", zone, checkpoint=segment.checkpoint)
        if zone == "after":
            return _Outcome("deferred", "after")
        if row.value <= segment.border_end:
            return _Outcome("summarized", "window", checkpoint=segment.checkpoint)
        if row.value > segment.end:
            # A trade made after the custody export ends: it belongs to the next zone.
            if index + 1 < len(self.timeline):
                return _Outcome("summarized", "gap", checkpoint=self.timeline[index + 1].checkpoint)
            return _Outcome("deferred", "after")
        return _Outcome("excluded", "window", "no_counterpart")

    # ----------------------------------------------------------------- movements and proofs

    def _custody_rows_of(self, title: str) -> List[_CustodyRow]:
        return [row for row in self.custody if row.title == title]

    def _movements(self, title: str) -> List[_Movement]:
        moves = []
        for row in self._custody_rows_of(title):
            imported = row.outcome.kind == "pair" or row.outcome.kind == "standalone"
            if imported and row.klass in _MOVEMENTS:
                moves.append(_Movement(day=row.value, trade=row.trade, order=(row.file_index, row.row), qty=row.qty, row=row))
        return sorted(moves, key=lambda move: (move.day, move.trade, move.order))

    def _moved(self, title: str, after: date, until: date, inclusive: bool) -> Decimal:
        return sum((move.qty for move in self._movements(title) if after < move.day and (move.day <= until if inclusive else move.day < until)), ZERO)

    def _excluded_between(self, title: str, after: date, until: date, proof_row: Optional[_CustodyRow]) -> bool:
        for row in self._custody_rows_of(title):
            if row is proof_row or row.outcome.kind != "excluded" or self._absorbed_by_opening(row):
                continue
            if any(day is not None and after < day <= until for day in (row.trade, row.value)):
                return True
        return False

    def _absorbed_by_opening(self, row: _CustodyRow) -> bool:
        """A trade settled before the cash statement starts (A13): its cash is in the statement's first balance, the opening's
        truth, and its units in the holding a later proof states. It belongs to the opening (B-52, the developer, 20/10/2026:
        it lands there a few days early), so it never makes a proof uncertain."""
        return row.outcome.reason == "outside_cash_coverage" and self.first_cash is not None and row.value is not None and row.value < self.first_cash

    def _recent_trades(self, title: str, start: date, end: date, proof_row: _CustodyRow) -> bool:
        for row in self._custody_rows_of(title):
            if row is not proof_row and row.klass in _MOVEMENTS and row.trade is not None and start <= row.trade <= end:
                return True
        for row in self.cash:
            if row.klass in ("buy", "sell") and row.outcome.kind != "pair" and core.compatible(row.name, title) and start <= row.value <= end:
                return True
        return False

    def _proof_e1(self, segment: core.Segment, row: _CustodyRow) -> _Proof:
        day = row.trade
        start = day - timedelta(days=PROOF_WINDOW_DAYS)
        if self._recent_trades(row.title, start, day, row):
            return _Proof(row, "E1", reason="recent_trades")
        if start < segment.start and (self.first_cash is None or self.first_cash > start):
            return _Proof(row, "E1", reason="window_not_covered")
        if self._excluded_between(row.title, segment.checkpoint, day, row):
            return _Proof(row, "E1", reason="excluded_rows")
        return _Proof(row, "E1", quantity=row.qty - self._moved(row.title, segment.checkpoint, day, inclusive=True))

    def _proof_e2(self, segment: core.Segment, row: _CustodyRow) -> _Proof:
        day = row.value
        same_day = [other for other in self._custody_rows_of(row.title) if other is not row and other.klass in _MOVEMENTS and day in (other.trade, other.value)]
        if same_day:
            return _Proof(row, "E2", reason="same_day_movement")
        if self._excluded_between(row.title, segment.checkpoint, day, row):
            return _Proof(row, "E2", reason="excluded_rows")
        return _Proof(row, "E2", quantity=-row.qty - self._moved(row.title, segment.checkpoint, day, inclusive=False))

    def _proof_e3(self, segment: core.Segment, title: str) -> Optional[_Proof]:
        running, lowest, at = ZERO, ZERO, None
        for move in self._movements(title):
            if not segment.checkpoint < move.day <= segment.window_end:
                continue
            running += move.qty
            if running < lowest:
                lowest, at = running, move
        if at is None:
            return None
        if self._excluded_between(title, segment.checkpoint, at.day, None):
            return _Proof(at.row, "E3", exactness="at_least", reason="excluded_rows")
        return _Proof(at.row, "E3", quantity=-lowest, exactness="at_least")

    def _exact_proofs(self, segment: core.Segment, title: str) -> List[_Proof]:
        proofs = []
        for row in self._custody_rows_of(title):
            if row.value is None or not segment.checkpoint < row.value <= segment.window_end:
                continue
            if row.klass == "income":
                proofs.append(self._proof_e1(segment, row))
            elif row.klass == "demerger_old":
                proofs.append(self._proof_e2(segment, row))
        return proofs

    def _title_proofs(self, segment: core.Segment, title: str) -> List[_Proof]:
        """The accepted proof first (at most one), then the discarded ones."""
        proofs = self._exact_proofs(segment, title)
        discarded = [proof for proof in proofs if proof.reason]
        accepted = [proof for proof in proofs if not proof.reason]
        if len({proof.quantity for proof in accepted}) > 1 or any(proof.quantity < 0 for proof in accepted):
            discarded += [replace(proof, reason="conflict") for proof in accepted]
            accepted = []
        if accepted:
            return [accepted[0], *discarded]
        fallback = self._proof_e3(segment, title)
        return ([fallback] if fallback else []) + discarded

    def proofs(self, segment: core.Segment) -> List[_Proof]:
        titles = sorted({row.title for row in self.custody if row.value is not None and segment.checkpoint < row.value <= segment.window_end})
        return [proof for title in titles for proof in self._title_proofs(segment, title)]

    # ----------------------------------------------------------------- cash truth

    def border_cash(self, segment: core.Segment) -> Decimal:
        rows = [row for row in self.cash if row.outcome.kind == "summarized" and row.outcome.checkpoint == segment.checkpoint and row.value > segment.checkpoint]
        return sum((row.amount for row in rows), ZERO)

    def in_flight(self, day: date) -> Tuple[Decimal, Dict[str, Decimal]]:
        """What the import records by ``day`` and the bank books after it (B-52): the paired trades, dated with their trade
        date, whose cash the bank moves on their value date (trade date <= ``day`` < value date). Their cash and, per title,
        their quantity: a truth on ``day`` adds both, so that it compares in operation-date terms."""
        cash = ZERO
        quantities: Dict[str, Decimal] = defaultdict(lambda: ZERO)
        for custody, cash_row in self.pairs:
            if custody.klass not in ("buy", "sell") or custody.trade is None or custody.value is None:
                continue
            if custody.trade <= day < custody.value:
                cash += cash_row.amount or ZERO
                quantities[custody.title] += custody.qty or ZERO
        return cash, dict(quantities)

    def verification_day(self) -> Optional[date]:
        if not self.chain.days:
            return None
        day = min(self.timeline[-1].end, self.chain.days[-1])
        return day if self.chain.covers(day) else None

    # ----------------------------------------------------------------- notices for the preview

    def set_notices(self) -> List[BRIMNotice]:
        notices = []
        for role, files in (("custody", self.custody_files), ("cash", self.cash_files)):
            for index, rows in enumerate(files, start=1):
                if not rows:
                    notices.append(BRIMNotice(severity="warning", code="empty_member", message=f"A {role} export has no rows", context={"role": role, "file": index}))
        for index, rows in enumerate(self.custody_files, start=1):
            if len({row.account for row in rows if row.account}) > 1:
                notices.append(BRIMNotice(severity="warning", code="mixed_accounts_in_file", message="A custody export contains several custody accounts", context={"file": index}))
        for role, days in self.mismatch.items():
            if days:
                message = f"Two {role} exports disagree on {len(days)} day(s) they both cover: the newer export is used for those days"
                notices.append(BRIMNotice(severity="warning", code="overlap_mismatch", message=message, context={"role": role, "days": len(days), "first": days[0].isoformat(), "last": days[-1].isoformat()}))
        for gap in self.gaps():
            message = f"No custody export covers {gap.start.isoformat()} to {gap.end.isoformat()}: the trades of that period are summarised. Export the custody transactions for it if the bank still has them"
            notices.append(BRIMNotice(severity="warning", code="gap", message=message, context={"start": gap.start.isoformat(), "end": gap.end.isoformat()}))
        if self.chain.breaks:
            message = f"The running balance of the cash statement does not add up from {self.chain.breaks[0].isoformat()}: the balances are only compared, not used for corrections"
            notices.append(BRIMNotice(severity="warning", code="balance_chain_broken", message=message, context={"date": self.chain.breaks[0].isoformat()}))
        return notices

    def gaps(self) -> List[DateRangeModel]:
        return [DateRangeModel(start=before.end + timedelta(days=1), end=after.start - timedelta(days=1)) for before, after in zip(self.timeline, self.timeline[1:], strict=False)]
