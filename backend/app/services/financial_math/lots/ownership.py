"""A FIFO replay at the user's share of each broker: every piece at the share of the broker that holds it (78 Q).

The positions count an owner's share of each broker, each leg at its own broker's share (J-43, D-MF4 = a); the lots
say the same thing here. The engine replays the whole quantities — scaling the transactions first would break a
transfer between brokers owned at different shares, whose two legs would no longer match — and the result is read at
the share afterwards, piece by piece:

- an open fragment at the share of the broker that holds it; one in transit at the share of the broker it left, as the
  positions value it (F2);
- a closure at the share of the broker of the fragment it closed;
- a lot's base (original quantity, original cost, a short's opening proceeds) at the lot's **effective share**: its
  scaled pieces over its whole ones. Without a transfer across shares that is the one share of its broker; across
  shares the base follows the pieces, so the lot's market and realized P&L are the positions', and the gap a transfer
  between two shares opens stays where the positions report it (``ShareMismatch``), never inside the lot;
- an income or cost event at the share of the broker that paid or charged it, before the engine allocates it: its pools
  are per broker, so the allocation's proportions do not change.

Unit prices, dates, states and ids never change. A lot whose every piece is at share 0 is left out: the user owns none
of it. The shares come from ``financial_math.native_cash.broker_shares``: an owner's share, any other role the whole
broker. A broker a piece names and the shares do not is an error, never a silent whole broker.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from decimal import Decimal

from backend.app.services.financial_math.fifo.models import EconomicEvent, FifoEngineResult, FifoLot, FragmentInterval, LotClosure

_ZERO = Decimal("0")


def piece_broker_id(fragment: FragmentInterval) -> int:
    """The broker whose share a fragment counts at: the one holding it, or for a fragment in transit the one it left."""
    broker_id = fragment.broker_id if fragment.broker_id is not None else fragment.source_broker_id
    if broker_id is None:
        raise ValueError(f"Fragment {fragment.fragment_id} names no broker: its share cannot be read")
    return broker_id


def _share(shares: Mapping[int, Decimal], broker_id: int) -> Decimal:
    try:
        return shares[broker_id]
    except KeyError:
        raise ValueError(f"Broker {broker_id} has no share: every broker of the replay must be in the shares") from None


def shared_economic_events(events: Iterable[EconomicEvent], shares: Mapping[int, Decimal]) -> list[EconomicEvent]:
    """Each income or cost event at the share of the broker that paid or charged it, native and target amounts alike."""
    out: list[EconomicEvent] = []
    for event in events:
        share = _share(shares, event.broker_id)
        out.append(replace(event, native_amount=event.native_amount * share, target_amount=event.target_amount * share))
    return out


def _closure_brokers(fragments: Sequence[FragmentInterval]) -> dict[str, int]:
    """The broker of each fragment id; one id held by two brokers is an error, never a guess."""
    brokers: dict[str, int] = {}
    for fragment in fragments:
        broker_id = piece_broker_id(fragment)
        known = brokers.setdefault(fragment.fragment_id, broker_id)
        if known != broker_id:
            raise ValueError(f"Fragment {fragment.fragment_id} is held by brokers {known} and {broker_id}: a closure of it has no one share")
    return brokers


def _sum_or_none(values: Iterable[Decimal | None]) -> Decimal | None:
    total = _ZERO
    for value in values:
        if value is None:
            return None
        total += value
    return total


def _shared_lot(lot: FifoLot, open_pieces: Sequence[FragmentInterval], closures: Sequence[LotClosure], whole_open: Sequence[FragmentInterval], whole_closures: Sequence[LotClosure], opening_share: Decimal) -> FifoLot:
    whole = sum((abs(piece.quantity) for piece in whole_open), _ZERO) + sum((abs(closure.quantity) for closure in whole_closures), _ZERO)
    scaled = sum((abs(piece.quantity) for piece in open_pieces), _ZERO) + sum((abs(closure.quantity) for closure in closures), _ZERO)
    effective = scaled / whole if whole != 0 else opening_share
    realized_pnl = _sum_or_none(closure.realized_pnl for closure in closures) if lot.realized_pnl is not None else None
    if lot.direction == "LONG":
        proceeds = _sum_or_none(closure.proceeds for closure in closures) if lot.cumulative_proceeds is not None else None
    else:
        proceeds = lot.cumulative_proceeds * effective if lot.cumulative_proceeds is not None else None
    return replace(
        lot,
        original_quantity=lot.original_quantity * effective,
        original_cost=lot.original_cost * effective,
        open_quantity=sum((piece.quantity for piece in open_pieces), _ZERO),
        realized_quantity=sum((closure.quantity for closure in closures), _ZERO),
        realized_pnl=realized_pnl,
        cumulative_proceeds=proceeds,
    )


def shared_engine_result(result: FifoEngineResult, shares: Mapping[int, Decimal]) -> FifoEngineResult:
    """``result`` read at the user's share of each broker, piece by piece (module docstring).

    Fragments, closures and lots are scaled; the economic allocation is already at the share when its events were
    (:func:`shared_economic_events`). A lot whose every piece is at share 0 leaves the result, with its fragments and
    closures.
    """
    closure_brokers = _closure_brokers(result.fragment_intervals)
    fragments = [replace(fragment, quantity=fragment.quantity * _share(shares, piece_broker_id(fragment))) for fragment in result.fragment_intervals]
    closures: list[LotClosure] = []
    for closure in result.closures:
        try:
            broker_id = closure_brokers[closure.fragment_id]
        except KeyError:
            raise ValueError(f"Closure of transaction {closure.transaction_id} names fragment {closure.fragment_id}, which the replay does not hold") from None
        share = _share(shares, broker_id)
        closures.append(
            replace(
                closure,
                quantity=closure.quantity * share,
                proceeds=closure.proceeds * share,
                realized_pnl=closure.realized_pnl * share if closure.realized_pnl is not None else None,
            )
        )

    lots: list[FifoLot] = []
    dropped: set[int] = set()
    for lot in result.lots:
        whole_open = [fragment for fragment in result.fragment_intervals if fragment.lot_id == lot.lot_id and fragment.end_date is None]
        open_pieces = [fragment for fragment in fragments if fragment.lot_id == lot.lot_id and fragment.end_date is None]
        whole_closures = [closure for closure in result.closures if closure.lot_id == lot.lot_id]
        lot_closures = [closure for closure in closures if closure.lot_id == lot.lot_id]
        shared = _shared_lot(lot, open_pieces, lot_closures, whole_open, whole_closures, _share(shares, lot.opening_broker_id))
        if shared.original_quantity == 0 and lot.original_quantity != 0:
            dropped.add(lot.lot_id)
            continue
        lots.append(shared)
    return replace(
        result,
        lots=lots,
        fragment_intervals=[fragment for fragment in fragments if fragment.lot_id not in dropped],
        closures=[closure for closure in closures if closure.lot_id not in dropped],
    )
