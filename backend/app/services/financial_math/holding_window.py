"""Holding windows: how long a position has been held, read from its quantity stream at one broker.

The window an annualized return of a position runs over starts at the opening date of its oldest lot still open (an
open position) or at its first opening, and ends at the date the last lot closed (a closed one). Lots are first in,
first out on quantity alone, each at its own broker: an incoming TRANSFER or ADJUSTMENT opens a lot dated at its arrival
there (D-MF2), an outgoing one consumes the oldest lots.

A stock split is neither: its ADJUSTMENT rescales every open lot by the same factor and keeps their dates, so a split
never makes a position look younger (T-B4) — the same rule the average cost applies to the pool
(``average_cost.CostEffect.SPLIT_RESCALE``).

A position sold short is the mirror: units going out open its lots, units coming in close the oldest first, and one move
can close a position and open the opposite one. The stretches and quantities a coupon is paid on
(:func:`quantity_at_start_of`, :func:`lowest_quantity_between`, :func:`holding_spans`) know the owned units only.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal
from itertools import accumulate, groupby
from typing import Any

from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

_ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class QuantityMove:
    """One signed quantity change of a position at one broker; ``split`` marks a stock split's ADJUSTMENT."""

    date: date_type
    order: int
    quantity: Decimal
    split: bool = False


def quantity_moves(transactions: Iterable[Any], split_linked_ids: Collection[int], share: Decimal = Decimal("1")) -> list[QuantityMove]:
    """The quantity stream of a position's transactions, in replay order (date, then id). On a day whose sales, in that
    order, would go past the units owned, what came in that day goes first, as the engine's replay counts it: a sale
    entered before the purchase of the same day is no short sale.

    ``split_linked_ids`` are the transactions linked to a SPLIT asset event (``splits.split_linked_ids``). ``share`` is
    the owner's share of the broker (``native_cash.effective_share``): each quantity is scaled by it, as the engine
    scales its own (MF-A10), so the dust threshold the windows apply is the one the rows apply to the engine's quantity.
    """
    moves = [QuantityMove(date=tx.date, order=tx.id or 0, quantity=(tx.quantity or _ZERO) * share, split=tx.id is not None and tx.id in split_linked_ids) for tx in transactions]
    return _arrivals_first_where_needed(sorted(moves, key=lambda move: (move.date, move.order)))


def arrivals_first(quantity: Decimal) -> int:
    """The rank of a move inside its day in the cost replay (``average_cost``): what comes in, then what goes out."""
    return 0 if quantity > 0 else 1


def _arrivals_first_where_needed(moves: list[QuantityMove]) -> list[QuantityMove]:
    ordered: list[QuantityMove] = []
    running = _ZERO
    for _day, group in groupby(moves, key=lambda move: move.date):
        day_moves = list(group)
        if running >= 0 and min(accumulate((move.quantity for move in day_moves), initial=running)) < 0:
            day_moves.sort(key=lambda move: arrivals_first(move.quantity))
        ordered.extend(day_moves)
        running += sum((move.quantity for move in day_moves), _ZERO)
    return ordered


def oldest_open_lot_date(moves: Sequence[QuantityMove], dust: Decimal = QUANTITY_DUST_THRESHOLD) -> date_type | None:
    """Opening date of the oldest lot still open, or None when nothing is open.

    A move opens a lot, one the other way consumes the oldest lots first, and a split rescales the open lots
    (``moves`` in replay order, as :func:`quantity_moves` gives them). This is the FIFO opening date, later than the
    first ever once sales have consumed the first lots.

    MF-A7: the oldest lots that together hold ``dust`` or less — the residual a sale leaves — are set aside, as
    :func:`closed_position_window` counts such a residual as closed: the date is that of the first lot past which more
    than ``dust`` is open, and None when the whole position holds ``dust`` or less.
    """
    held = _ZERO
    for day, quantity in _open_lots(moves):
        held += abs(quantity)
        if held > dust:
            return day
    return None


def _open_lots(moves: Sequence[QuantityMove]) -> deque[list]:
    """The FIFO lots still open after ``moves``, oldest first, as ``[opening date, remaining quantity]``: all above zero for
    a position owned, all below for one sold short."""
    open_lots: deque[list] = deque()
    for move in moves:
        if move.split:
            held = sum((quantity for _day, quantity in open_lots), _ZERO)
            if held == 0:
                continue
            after = held + move.quantity
            if after == 0 or (after > 0) != (held > 0):
                open_lots.clear()
                continue
            factor = after / held
            for lot in open_lots:
                lot[1] *= factor
            continue
        remaining = move.quantity
        while remaining and open_lots and (open_lots[0][1] > 0) != (remaining > 0):
            lot = open_lots[0]
            if abs(lot[1]) > abs(remaining):
                lot[1] += remaining
                remaining = _ZERO
            else:
                remaining += lot[1]
                open_lots.popleft()
        if remaining:
            open_lots.append([move.date, remaining])
    return open_lots


def closed_position_window(moves: Sequence[QuantityMove], dust: Decimal = QUANTITY_DUST_THRESHOLD) -> tuple[date_type | None, date_type | None]:
    """The flight time of a position: ``(first opening, last close)``.

    The last close is the date the running quantity last fell to ``dust`` or below — a residual the platform leaves
    after redemptions in tranches counts as closed; for a short, rose to it. ``(opening, None)`` while it never closes,
    ``(None, None)`` when it never opens. A split moves the quantity but never opens nor closes a position.
    """
    open_date = next((move.date for move in moves if not move.split and move.quantity != 0), None)
    closing = closing_move(moves, dust)
    return open_date, closing.date if closing is not None else None


def closing_move(moves: Sequence[QuantityMove], dust: Decimal = QUANTITY_DUST_THRESHOLD) -> QuantityMove | None:
    """The move that last closed the position: the one after which the running quantity fell from above ``dust`` to
    ``dust`` or below, or rose from a short to it, for the last time — the last close :func:`closed_position_window` dates (MF-CB: the row's
    ``closed_by`` is its transaction's type). None when it never closes; a split never closes. A position closed and
    then reopened keeps its earlier close: read it for a position that is closed at the end.
    """
    closing: QuantityMove | None = None
    running = _ZERO
    for move in moves:
        previous = running
        running += move.quantity
        if not move.split and ((move.quantity < 0 and previous > dust and running <= dust) or (move.quantity > 0 and previous < -dust and running >= -dust)):
            closing = move
    return closing


def exits_in(moves: Sequence[QuantityMove], date_from: date_type | None, end: date_type) -> int:
    """How many times open units left the position in ``(date_from, end]`` (MF-A5: a closed position's result must cover every
    one of them): the outgoing moves of units owned and the incoming ones that buy back a short, a split's aside. A move that
    only opens a position, or adds to it, is none."""
    exits = 0
    running = _ZERO
    for move in moves:
        closes = (move.quantity < 0 < running) or (running < 0 < move.quantity)
        running += move.quantity
        if closes and not move.split and (date_from is None or move.date > date_from) and move.date <= end:
            exits += 1
    return exits


def quantity_at_start_of(moves: Iterable[QuantityMove], day: date_type) -> Decimal:
    """The quantity held at the start of ``day`` (PF-D50): every move of the days before it, none of ``day`` itself.

    Bought on ``day``: not held yet at its start. Sold on ``day``: still held. ``moves`` may come from several brokers,
    each already at its owner's share (:func:`quantity_moves`); a split's ADJUSTMENT is a quantity change like the others.
    """
    return sum((move.quantity for move in moves if move.date < day), _ZERO)


def lowest_quantity_between(moves: Iterable[QuantityMove], start: date_type, end: date_type) -> Decimal:
    """The quantity held without a break from ``start`` to ``end``, both included (PF-C8): the lowest one at the end of
    any of those days, never below zero.

    A day counts for its closing balance: its moves, of every broker, are summed first, so a transfer between two brokers
    on one day changes nothing, and a purchase dated ``start`` counts (:func:`quantity_at_start_of` would leave it out). A
    sale takes first what was bought later. With ``end`` before ``start`` it is the quantity at the end of ``end``.
    """
    by_day: dict[date_type, Decimal] = {}
    for move in moves:
        if move.date <= end:
            by_day[move.date] = by_day.get(move.date, _ZERO) + move.quantity
    running = sum((quantity for day, quantity in by_day.items() if day <= start), _ZERO)
    lowest = running
    for day in sorted(day for day in by_day if day > start):
        running += by_day[day]
        lowest = min(lowest, running)
    return max(lowest, _ZERO)


@dataclass(frozen=True, slots=True)
class HoldingSpan:
    """A stretch of days the position is held, both days included: from the day of the move that set ``quantity`` to
    ``through`` (None while it is still held after the last move)."""

    start: date_type
    through: date_type | None
    quantity: Decimal


def holding_spans(moves: Sequence[QuantityMove], dust: Decimal = QUANTITY_DUST_THRESHOLD) -> list[HoldingSpan]:
    """The stretches the position is held above ``dust`` (PF-D56), in date order, never overlapping; for a chart only,
    the state of a day is read at its start (:func:`quantity_at_start_of`).

    A stretch opened from zero starts on the day of that move (the day of the purchase), with the quantity at the end
    of that day. A day the quantity changes while held stays with the stretch before it (its start still holds the old
    quantity, PF-D50); the next stretch starts the day after, with the new quantity. The day the quantity falls to
    ``dust`` or below (a sale, a redemption) is the last day of its stretch. Several moves on one day count as one
    change. Example: bought 10/01, half sold 10/06, the rest 10/09 → 10/01–10/06 whole, 11/06–10/09 half.
    ``moves`` in replay order (:func:`quantity_moves`).
    """
    by_day: dict[date_type, Decimal] = {}
    for move in moves:
        by_day[move.date] = by_day.get(move.date, _ZERO) + move.quantity
    spans: list[HoldingSpan] = []
    running = _ZERO
    start: date_type | None = None
    for day in sorted(by_day):
        before, running = running, running + by_day[day]
        if start is None:
            if running > dust:  # opened from zero: the day of the purchase is held
                start = day
        elif running <= dust:  # closed: the day of the sale is the stretch's last
            spans.append(HoldingSpan(start=start, through=day, quantity=before))
            start = None
        elif running != before:  # changed while held: the day stays with the old quantity (PF-D50)
            spans.append(HoldingSpan(start=start, through=day, quantity=before))
            start = day + timedelta(days=1)
    if start is not None:
        spans.append(HoldingSpan(start=start, through=None, quantity=running))
    return spans
