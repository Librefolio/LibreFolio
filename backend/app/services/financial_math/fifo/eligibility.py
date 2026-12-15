"""Income eligibility of FIFO fragments: the quantity a lot held on the record date of an income event, and the day
whose holdings earn a cash income (``income_cutoff``): the day before its payment, or the last day its broker held any
units when the payment comes after the position closed."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Sequence

from backend.app.services.financial_math.fifo.models import FragmentInterval
from backend.app.utils.datetime_utils import day_before

#: How many days after the last day a broker held an asset a cash income can still be paid on its lots (developer,
#: 15/12/2026). The right to a dividend belongs to whoever holds at the ex-date, before the payment, so a broker can pay
#: it after the last units left; further back it is more often a data error (a wrong asset) than a late payment.
INCOME_AFTER_CLOSE_DAYS = 90


def eligible_income_quantity(
    fragments: Sequence[FragmentInterval],
    broker_id: int,
    cutoff: date,
) -> Decimal:
    """Return LONG quantity attributable to a paying broker at end of ``cutoff``.

    Broker-custodied fragments count for their broker. In-transit fragments
    count for their source broker, never the destination before arrival.
    This is the canonical D-1 eligibility seam shared by FIFO allocation and
    transaction-ledger Yield on Cost.
    """
    total = Decimal("0")
    for fragment in fragments:
        if not _counts_for(fragment, broker_id):
            continue
        if not (fragment.start_date <= cutoff and (fragment.end_date is None or cutoff < fragment.end_date)):
            continue
        total += fragment.quantity
    return total


def income_cutoff(fragments: Sequence[FragmentInterval], broker_id: int, payment_date: date) -> tuple[date | None, bool]:
    """The day whose holdings at ``broker_id`` earn a cash income paid on ``payment_date``, and whether it is the last
    day held rather than the day before.

    The day before the payment (D-1), when the broker held LONG units at its end; else the last day it held any, when
    ``payment_date`` is at most ``INCOME_AFTER_CLOSE_DAYS`` after it (an income paid after the position closed);
    else the day before, which finds no lot: the income is orphan. ``None`` on ``date.min``, which has no day before.
    Eligibility as ``eligible_income_quantity``: a fragment opened and closed within one day is held at no day's end.
    """
    cutoff = day_before(payment_date)
    if cutoff is None:
        return None, False
    last_held: date | None = None
    for fragment in fragments:
        if not _counts_for(fragment, broker_id) or fragment.quantity <= Decimal("0"):
            continue
        # Held at the end of every day from its start to the day before it ends, or before the payment: none when it
        # starts on or after either (opened and closed within one day, or opened on the payment day)
        end = payment_date if fragment.end_date is None else min(fragment.end_date, payment_date)
        if end <= fragment.start_date:
            continue
        held_until = end - timedelta(days=1)
        if last_held is None or held_until > last_held:
            last_held = held_until
    if last_held is None or last_held == cutoff or (payment_date - last_held).days > INCOME_AFTER_CLOSE_DAYS:
        return cutoff, False
    return last_held, True


def _counts_for(fragment: FragmentInterval, broker_id: int) -> bool:
    """A LONG fragment the broker holds: in its custody, or in transit from it (never the destination's before arrival)."""
    if fragment.direction != "LONG":
        return False
    if fragment.custody_type == "BROKER":
        return fragment.broker_id == broker_id
    return fragment.custody_type == "IN_TRANSIT" and fragment.source_broker_id == broker_id
