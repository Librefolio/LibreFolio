"""Danske Bank importer: pairing custody and cash rows, segments, zones, the balance chain and the position proofs."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from itertools import groupby
from typing import Any, Dict, List, Optional, Tuple

from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim_providers.broker_danske_bank._common import _PAIRED, _UNBOOKED_CLASSES, CENT, CURRENCY, LAG_BUSINESS_DAYS, MAX_MATCH_CANDIDATES, ZERO
from backend.app.services.brim_providers.broker_danske_bank._rows import _CashRow, _CustodyRow
from backend.app.utils.day_spans import merged_spans

# =============================================================================
# PAIRING (S2-S4)
# =============================================================================
#
# Rule M (several files of one role) and the one-to-one assignment without a guess are shared with the other
# report-set plugins: ``brim_report_set_core``.


def _custody_key(row: _CustodyRow) -> Tuple[Any, ...]:
    return (row.value, row.summa.quantize(CENT), row.currency, row.klass)


def _cash_key(row: _CashRow) -> Tuple[Any, ...]:
    return (row.value, row.amount.quantize(CENT), CURRENCY, row.klass)


def _assign(custody: List[_CustodyRow], cash: List[_CashRow]) -> Optional[List[Tuple[_CustodyRow, _CashRow]]]:
    """Pairs for one key (value date, amount, currency, direction); None when ambiguous."""
    return core.assign(
        custody,
        cash,
        max_candidates=MAX_MATCH_CANDIDATES,
        same_name=lambda custody_row, cash_row: core.compatible(custody_row.name, cash_row.name),
        outcome_of=lambda custody_row: custody_row.trade_signature,
        label_of=lambda cash_row: cash_row.label,
    )


def _pair_rows(custody_rows: List[_CustodyRow], cash_rows: List[_CashRow]) -> Tuple[List[Tuple[_CustodyRow, _CashRow]], List[Any]]:
    return core.pair_by_key(
        (row for row in custody_rows if row.klass in _PAIRED),
        (row for row in cash_rows if row.klass in _PAIRED),
        left_key=_custody_key,
        right_key=_cash_key,
        assign_group=_assign,
    )


# =============================================================================
# SEGMENTS, ZONES AND THE BALANCE CHAIN
# =============================================================================


def _raw_segments(custody_files: List[List[_CustodyRow]]) -> List[Tuple[date, date]]:
    return merged_spans(span for span in (core.coverage(rows, lambda row: row.trade) for rows in custody_files) if span)


def _cash_spans(cash_files: List[List[_CashRow]]) -> List[Tuple[date, date]]:
    return merged_spans(span for span in (core.coverage(rows, lambda row: row.value) for rows in cash_files) if span)


def _proven_segments(raw: List[Tuple[date, date]], unpaired_cash: List[_CashRow]) -> List[Tuple[date, date]]:
    """Merge two custody periods unless a cash trade without counterpart proves trades in between."""
    segments = raw[:1]
    for start, end in raw[1:]:
        previous_end = segments[-1][1]
        limit = core.add_business_days(start - timedelta(days=1), LAG_BUSINESS_DAYS)
        if any(previous_end < row.value <= limit for row in unpaired_cash):
            segments.append((start, end))
        else:
            segments[-1] = (segments[-1][0], end)
    return segments


@dataclass
class _Chain:
    """The running balance of the cash statement, checked day by day."""

    opening: Optional[Decimal] = None
    days: List[date] = field(default_factory=list)
    day_end: Dict[date, Decimal] = field(default_factory=dict)
    last_row: Dict[date, _CashRow] = field(default_factory=dict)
    first_row: Optional[_CashRow] = None
    breaks: List[date] = field(default_factory=list)

    def balance_at(self, day: date) -> Optional[Decimal]:
        index = bisect_right(self.days, day)
        return self.opening if index == 0 else self.day_end[self.days[index - 1]]

    def source_at(self, day: date) -> Optional[_CashRow]:
        index = bisect_right(self.days, day)
        return self.first_row if index == 0 else self.last_row[self.days[index - 1]]

    def covers(self, day: date) -> bool:
        return bool(self.days) and self.days[0] - timedelta(days=1) <= day <= self.days[-1]


def _day_consistent(balance: Decimal, group: List[_CashRow], total: Decimal) -> bool:
    """The rows of one day add up, in file order or at least as a day total."""
    running = balance
    for row in group:
        running += row.amount
        if row.saldo is None or row.saldo != running:
            return total in {row.saldo for row in group}
    return True


def _chain(rows: List[_CashRow]) -> _Chain:
    booked = sorted((row for row in rows if row.klass not in _UNBOOKED_CLASSES), key=lambda row: (row.value, row.file_index, -row.row))
    if not booked:
        return _Chain()
    first = booked[0]
    chain = _Chain(opening=first.saldo - first.amount if first.saldo is not None else None, first_row=first)
    balance = chain.opening
    for day, grouped in groupby(booked, key=lambda row: row.value):
        group = list(grouped)
        total = (balance if balance is not None else ZERO) + sum((row.amount for row in group), ZERO)
        if balance is None or not _day_consistent(balance, group, total):
            chain.breaks.append(day)
            total = group[-1].saldo if group[-1].saldo is not None else total
        chain.days.append(day)
        chain.day_end[day] = total
        chain.last_row[day] = group[-1]
        balance = total
    return chain


# =============================================================================
# POSITION PROOFS (E1-E4)
# =============================================================================


@dataclass
class _Proof:
    row: _CustodyRow
    rule: str
    quantity: Optional[Decimal] = None
    exactness: str = "exact"
    reason: str = ""

    @property
    def proof_text(self) -> str:
        if self.reason:
            return f"discarded:{self.rule}:{self.reason}"
        return f"{self.exactness}:{self.rule}"


@dataclass
class _Movement:
    day: date
    trade: date
    order: Tuple[int, int]
    qty: Decimal
    row: _CustodyRow
