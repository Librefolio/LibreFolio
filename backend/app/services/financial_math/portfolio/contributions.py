"""A position's figures in the Dashboard's Performance table, from its values at the period's boundaries (R4, MF-A).

The boundary values themselves are the engine's (``DailyPositionState`` at the end of the period's start day and at its
end): the same valuation as the portfolio — trade marks, split adjustment, estimate at cost, the boundary day's rate —
so the rows' unrealized changes add up to the period's ``ugl_delta``. This module holds the rules that turn them into a
row: the period's result, the base its return stands on, the annualized return, and how an internal transfer splits the
result between the two brokers (P22).

**One base** (developer, 31/12/2026): the size of the value at the start + everything that entered the position in the
period (:func:`base_entries`, :func:`period_base`). Sales are never taken off, so money put in late or taken out never
shrinks what the result is measured on. The period's percentage, each of its parts and the annualized return stand on it,
and so do the asset summed over its brokers (``asset_groups``) and the daily chart (``position_series``). Two limits come
with it: money counts alike on the first day and on the last, and money sold and invested again counts twice.

A position sold short is the mirror of one owned: its base is what its sale brought in instead of what a purchase cost,
always as a size. It can lose more than that base; the annualized return of such a loss does not exist
(:func:`returns.cumulative_to_annualized`).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from backend.app.services.financial_math.average_cost import AverageCost, CostEffect, CostMovementKind
from backend.app.services.financial_math.portfolio.models import InternalAssetTransfer, RealizedSale
from backend.app.services.financial_math.returns import annualizes, cumulative_to_annualized
from backend.app.services.financial_math.weights import sum_or_none

_RATIO_QUANTUM = Decimal("0.0001")
_ZERO = Decimal("0")

#: ``(broker_id, asset_id)``: a position at one broker.
PositionKey = tuple[int, int]


def left_after_start(transfer: InternalAssetTransfer, date_from: date_type | None) -> bool:
    """Whether ``transfer`` leaves its sender after the period's start (or the period has none): the sender then holds the units
    on the start day. One that left on or before it is in transit at the start, and no broker's start value holds its units.
    The one place of the rule: :func:`counted_tract` and the base of the asset summed over its brokers (:func:`base_entries`)
    both read it."""
    return date_from is None or transfer.departure > date_from


def counted_tract(transfer: InternalAssetTransfer, date_from: date_type | None, end: date_type) -> bool:
    """Whether the period's rows split ``transfer``'s result between its two brokers (P22): it leaves after the period's
    start and arrives by its end, its value on arrival and the cost moved both known. The one rule of the tract
    adjustments, of the value the units enter the receiver's base at (:func:`base_entries`) and of the departures the
    sender's result covers (:func:`counted_departures`)."""
    return left_after_start(transfer, date_from) and transfer.arrival <= end and transfer.value_at_arrival is not None and transfer.cost_moved is not None


def transfer_tract(transfer: InternalAssetTransfer, broker_id: int) -> Decimal:
    """What a counted transfer (:func:`counted_tract`) adds to the unrealized change of one of its two brokers: ``V − C`` to
    the sender, ``−(V − C)`` to the receiver. The one place of the rule; :func:`transfer_tract_adjustments` and the daily
    series of a position (``position_series``) both read it."""
    tract = transfer.value_at_arrival - transfer.cost_moved
    return tract if transfer.sender_broker_id == broker_id else -tract


def transfer_tract_adjustments(transfers: Iterable[InternalAssetTransfer], date_from: date_type | None, end: date_type) -> dict[tuple[int, int], Decimal]:
    """What each ``(broker_id, asset_id)`` row adds to its unrealized change for the internal transfers of the period.

    P22, «each broker answers for its own tract; the total is unchanged»: a transfer that both leaves and arrives
    inside the period closes the sender's tract at the moved units' value on arrival (V) and opens the receiver's at
    the same V. The sender's row gains V − C, the receiver's loses it (C, the cost moved): what the units did while at
    the sender — and in transit, which stays the sender's — is the sender's. A transfer already in transit at the
    period's start, still in transit at its end, or with V or C unknown keeps the plain boundary values.
    """
    adjustments: dict[tuple[int, int], Decimal] = defaultdict(lambda: _ZERO)
    for transfer in transfers:
        if not counted_tract(transfer, date_from, end):
            continue
        adjustments[(transfer.sender_broker_id, transfer.asset_id)] += transfer_tract(transfer, transfer.sender_broker_id)
        adjustments[(transfer.receiver_broker_id, transfer.asset_id)] += transfer_tract(transfer, transfer.receiver_broker_id)
    return dict(adjustments)


def counted_departures(transfers: Iterable[InternalAssetTransfer], date_from: date_type | None, end: date_type) -> Counter[PositionKey]:
    """How many counted tracts (:func:`counted_tract`) took units each sender ``(broker_id, asset_id)`` owned. Units the sender
    did not own opened a short there: they are no exit."""
    return Counter((transfer.sender_broker_id, transfer.asset_id) for transfer in transfers if counted_tract(transfer, date_from, end) and transfer.shorted_share != 1)


def counted_sales(sales: Iterable[RealizedSale], *, carried_cost_ids: Collection[int | None], transfers: Iterable[InternalAssetTransfer], date_from: date_type | None, end: date_type) -> Counter[PositionKey]:
    """How many of the period's ``sales`` (``period.period_realized_sales``) measured the units that left each ``(broker_id,
    asset_id)`` at what they were worth. A sale did, and a short bought back by a purchase or a reward. One
    bought back by a movement that arrives at the cost it carries (``carried_cost_ids``: the TRANSFERs and the ADJUSTMENTs)
    did only on the arrival of a counted tract (:func:`counted_tract`): with units from outside the scope, or in transit at
    the start, what the short gained or lost is not in its result."""
    arrivals = {(transfer.receiver_broker_id, transfer.asset_id, transfer.arrival) for transfer in transfers if counted_tract(transfer, date_from, end)}
    return Counter((sale.broker_id, sale.asset_id) for sale in sales if not sale.buy_back or sale.transaction_id not in carried_cost_ids or (sale.broker_id, sale.asset_id, sale.date) in arrivals)


def exits_covered(exits: int, *, sales: int, departures: int) -> bool:
    """Whether a position's result in the period counts every unit that left it (MF-A5): its ``exits``
    (``holding_window.exits_in``) are the ``sales`` and buy-backs of :func:`counted_sales` and the :func:`counted_departures`.

    A unit that left another way — moved outside the scope, a short bought back with units from there, still in transit at the
    end, sold or moved for a value or a cost nobody knows — took its unrealized gain out of the result, which is then not
    the whole one."""
    return exits == sales + departures


def shorted_value(transfer: InternalAssetTransfer) -> Decimal:
    """The value on arrival of the units of a counted tract the sender did not own."""
    return transfer.value_at_arrival if transfer.shorted_share == 1 else transfer.value_at_arrival * transfer.shorted_share


def kept_by_receiver(transfer: InternalAssetTransfer, amount: Decimal) -> Decimal:
    """The part of ``amount`` of the units the receiver keeps, those that buy back a short of its aside."""
    return amount if not transfer.covering_share else amount * (1 - transfer.covering_share)


@dataclass(frozen=True, slots=True)
class BaseEntry:
    """What entered a position's base on a day; None when it is not known.

    ``new_money`` is the part of it no other broker's base holds: all of it, unless an internal transfer brought it in.
    """

    day: date_type
    amount: Decimal | None
    new_money: Decimal | None


def acquisitions_from_average_costs(average_costs: Mapping[tuple[int, int], AverageCost], transfers: Iterable[InternalAssetTransfer]) -> dict[PositionKey, list[tuple[date_type, Decimal | None]]]:
    """What entered each ``(broker_id, asset_id)`` over its whole life, internal transfers aside: ``(day, amount in the report currency)``.

    A purchase enters at its cost, a reward at its value on receipt, units received from outside the scope at the cost they
    carry: the cost the position's result is measured from. Units known to be free bring nothing in. A sale that opens a short
    enters at what it brought in; what buys a short back, a sale and a split bring nothing in. None where the cost, or its
    rate, is not known. The costs are the engine's: at the owner's share, each converted at its own date.

    The arrival of an internal transfer is not here (a TRANSFER step on a day one arrives at that broker is left out):
    :func:`base_entries` reads it from ``transfers``.
    """
    arrivals = {(transfer.receiver_broker_id, transfer.asset_id, transfer.arrival) for transfer in transfers}
    entered: dict[PositionKey, list[tuple[date_type, Decimal | None]]] = {}
    for (asset_id, broker_id), average_cost in average_costs.items():
        for step in average_cost.steps:
            movement = step.movement
            amounts: list[Decimal | None] = []
            if step.short_opened is not None:
                amounts.append(step.short_opened.proceeds_report)
            arrives = movement.transaction_type == "TRANSFER" and (broker_id, asset_id, movement.date) in arrivals
            if movement.kind is CostMovementKind.ACQUISITION and not arrives:
                covered = step.short_covered.quantity if step.short_covered is not None else _ZERO
                unknown = step.effect in (CostEffect.ADD_UNKNOWN_COST, CostEffect.ADD_MISSING_FX) and movement.quantity > covered
                amounts.append(None if unknown else step.cost_report_change)
            for amount in amounts:
                if amount != _ZERO:
                    entered.setdefault((broker_id, asset_id), []).append((movement.date, amount))
    return entered


def base_entries(
    key: PositionKey,
    *,
    acquisitions: Iterable[tuple[date_type, Decimal | None]],
    transfers: Iterable[InternalAssetTransfer],
    date_from: date_type | None,
    end: date_type,
) -> list[BaseEntry]:
    """What entered the position ``key`` in ``(date_from, end]``, in date order: ``acquisitions``
    (:func:`acquisitions_from_average_costs`) and what the internal transfers brought in.

    What entered up to the end of ``date_from`` is in the start value already. An internal transfer enters the receiver's
    base on arrival: at the units' value that day when the period splits its result (:func:`counted_tract`), else at the cost
    moved, as the receiver's result measures them (MF-A8). Units that buy back a short of the receiver bring nothing in.
    Units the sender did not own opened a short there at what they had cost; on arrival its result starts from their value,
    and so does its base.

    An arrival is new money only for the part the sender did not own, or when the units left on or before ``date_from``: they
    were in transit at the start, in no broker's start value. Otherwise the sender's base holds them, whatever they are worth.
    """
    broker_id, asset_id = key
    entries = [BaseEntry(day, amount, amount) for day, amount in acquisitions]
    for transfer in transfers:
        if transfer.asset_id != asset_id:
            continue
        counted = counted_tract(transfer, date_from, end)
        if transfer.receiver_broker_id == broker_id and transfer.covering_share != 1:
            moved = transfer.value_at_arrival if counted else transfer.cost_moved
            amount = None if moved is None else kept_by_receiver(transfer, moved)
            new_money = amount
            if left_after_start(transfer, date_from):
                new_money = _ZERO if not transfer.shorted_share else None if amount is None else amount * transfer.shorted_share
            entries.append(BaseEntry(transfer.arrival, amount, new_money))
        if transfer.sender_broker_id == broker_id and transfer.shorted_share and counted:
            gain = shorted_value(transfer) - transfer.shorted_cost
            entries.append(BaseEntry(transfer.arrival, gain, gain))
    return sorted((entry for entry in entries if (date_from is None or entry.day > date_from) and entry.day <= end), key=lambda entry: entry.day)


def period_base(start_value: Decimal | None, entered: Iterable[Decimal | None]) -> Decimal | None:
    """The base of a position's return in a period: the size of its value at the start + what ``entered`` it since
    (:func:`base_entries`). None when a part of it is not known: never a base that hides the missing part."""
    return sum_or_none([None if start_value is None else abs(start_value), *entered])


@dataclass(frozen=True, slots=True)
class PositionPeriodPnl:
    """A position's P&L over a period: the change of its unrealized result, and the whole (unrealized + realized + income
    - fees); None where a part is unknown."""

    unrealized_delta: Decimal | None
    period_pnl: Decimal | None


def position_period_pnl(
    *,
    held_at_start: bool,
    held_at_end: bool,
    unrealized_start: Decimal | None,
    unrealized_end: Decimal | None,
    transfer_adjustment: Decimal | None,
    realized: Decimal | None,
    income: Decimal | None,
    fees: Decimal | None,
) -> PositionPeriodPnl:
    """A position's period P&L from its boundaries and the period's realized result, income and fees (R4).

    Not held at a boundary counts as zero; held there with an unknown unrealized result (no rate, incomplete cost) makes
    the change unknown — never a figure that hides the missing part. ``transfer_adjustment`` is the internal-transfer
    tract adjustment of the position (``transfer_tract_adjustments``). The P&L adds the parts that are known, fees
    subtracted; None when none is.
    """
    unknown_boundary = (held_at_start and unrealized_start is None) or (held_at_end and unrealized_end is None)
    unrealized_delta = None
    if not unknown_boundary and (unrealized_end is not None or unrealized_start is not None or transfer_adjustment is not None):
        unrealized_delta = (unrealized_end or _ZERO) - (unrealized_start or _ZERO) + (transfer_adjustment or _ZERO)
    parts = [unrealized_delta, realized, income, _ZERO - fees if fees else None]
    known = [part for part in parts if part is not None]
    return PositionPeriodPnl(unrealized_delta=unrealized_delta, period_pnl=sum(known, _ZERO) if known else None)


def return_on_base(amount: Decimal | None, base: Decimal | None) -> Decimal | None:
    """The period's P&L — or one of its components — as a fraction of the period's base (:func:`period_base`), to 4
    decimals; None without a base."""
    if amount is None or not base:
        return None
    return (amount / base).quantize(_RATIO_QUANTUM)


def annualization_window(
    date_from: date_type | None,
    end: date_type,
    *,
    is_closed: bool,
    result_covers_exits: bool = True,
    held_at_start: bool = True,
    oldest_open_lot: date_type | None = None,
    opened: date_type | None = None,
    closed: date_type | None = None,
) -> tuple[date_type | None, date_type | None]:
    """The days a position's return is annualized over, never before the period's start.

    Held at the end: from its oldest open lot to the period's end. Closed in the period: its flight time, from its first
    opening to its last close (``holding_window.closed_position_window``) — never the whole period, which would spread ten days
    held over a year.

    Closed with a result that does not cover every exit (``result_covers_exits``, :func:`exits_covered`): the whole period.
    The gain of the units not covered is missing from that result, and the days held would multiply what is missing too. A
    flight too short to annualize keeps its own days, so it has no annualized return whatever way the units left (MF-A3).
    Opened in the period (not ``held_at_start``; for an asset over several brokers, held by none of them at the start), such
    a position has no window at all: the whole period would count days before it existed.
    """

    def from_start(first: date_type | None) -> date_type | None:
        return first if first is not None and (date_from is None or first > date_from) else date_from

    if is_closed:
        flight = from_start(opened), closed
        too_short = opened is not None and closed is not None and not annualizes((closed - flight[0]).days)
        if result_covers_exits or too_short:
            return flight
        if not held_at_start:
            return None, None
    return from_start(oldest_open_lot), end


def annualized_on_base(period_pnl: Decimal | None, base: Decimal | None, window: tuple[date_type | None, date_type | None]) -> Decimal | None:
    """The period's return on its base, annualized over ``window`` (:func:`annualization_window`). None without a base, a
    window, or the days :func:`returns.cumulative_to_annualized` needs."""
    first, last = window
    ratio = return_on_base(period_pnl, base)
    if ratio is None or first is None or last is None:
        return None
    return cumulative_to_annualized(ratio, (last - first).days)
