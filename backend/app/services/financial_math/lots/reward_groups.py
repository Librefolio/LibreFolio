"""The REWARD lots of one broker as one row of the Lots table: which lots, their column sums and the returns of the sums.

The table groups a broker's REWARD lots when there are at least two, under its «Open | Closed» toggle. The toggle
leaves three sets in view, so a broker has up to three fixed variants of its group: every lot (ALL), the lots still
open (OPEN: a quantity still open, or the OPEN state, as the toggle reads them) and the others (CLOSED).

A sum is None as soon as one lot's amount is (:func:`~backend.app.services.financial_math.weights.sum_or_none`); the
returns follow what each lot's cost is (EX-L1, :func:`~backend.app.services.financial_math.lots.summary.selection_return`):
Σ P&L ÷ Σ opening cost of the lots with a real cost, a free reward's gain apart, none with a lot whose cost is not known,
and none on a cost at or below zero, as a lot's own.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from decimal import Decimal

from backend.app.schemas.portfolio.lots import LotSummarySchema, LotTimelineEventKind, LotVisibility, RewardLotGroupSchema
from backend.app.services.financial_math.lots.summary import group_cost_basis, selection_return
from backend.app.services.financial_math.weights import sum_or_none

_ZERO = Decimal("0")
_MIN_GROUP = 2
_VISIBILITIES: tuple[tuple[LotVisibility, Callable[[LotSummarySchema], bool]], ...] = (
    ("ALL", lambda _lot: True),
    ("OPEN", lambda lot: lot_is_open(lot)),
    ("CLOSED", lambda lot: not lot_is_open(lot)),
)


def lot_is_open(lot: LotSummarySchema) -> bool:
    """True when the lot is on the «Open» side of the Lots table's toggle: a quantity still open, or the OPEN state."""
    return lot.open_quantity > 0 or "OPEN" in lot.states


def _group(broker_id: int, visibility: LotVisibility, members: list[LotSummarySchema]) -> RewardLotGroupSchema:
    original_cost = sum_or_none(lot.original_cost for lot in members)
    total_pnl = sum_or_none(lot.total_pnl for lot in members)
    net_total_pnl = sum_or_none(lot.net_total_pnl for lot in members)
    gross = selection_return([(lot.total_pnl, lot.original_cost, lot.cost_basis) for lot in members])
    net = selection_return([(lot.net_total_pnl, lot.original_cost, lot.cost_basis) for lot in members])
    return RewardLotGroupSchema(
        opening_broker_id=broker_id,
        visibility=visibility,
        lot_ids=[lot.lot_id for lot in members],
        first_date=members[0].opening_date,
        last_date=members[-1].opening_date,
        original_quantity=sum((lot.original_quantity for lot in members), _ZERO),
        open_quantity=sum((lot.open_quantity for lot in members), _ZERO),
        original_cost=original_cost,
        open_value=sum_or_none(lot.open_value for lot in members),
        asset_income=sum_or_none(lot.asset_income for lot in members),
        total_pnl=total_pnl,
        total_return=gross.ratio,
        allocated_fees=sum_or_none(lot.allocated_fees for lot in members),
        allocated_taxes=sum_or_none(lot.allocated_taxes for lot in members),
        net_total_pnl=net_total_pnl,
        net_total_return=net.ratio,
        cost_basis=group_cost_basis([lot.cost_basis for lot in members]),
        free_reward_gain=gross.free_reward_gain,
        net_metrics_status="UNAVAILABLE" if any(lot.net_metrics_status == "UNAVAILABLE" for lot in members) else "AVAILABLE",
    )


def reward_lot_groups(lots: Sequence[LotSummarySchema]) -> list[RewardLotGroupSchema]:
    """Every broker's group of REWARD lots (two at least), in each variant of the toggle that holds one: by broker id,
    then ALL, OPEN, CLOSED; the lots of a group by opening date, then lot id (the table's order)."""
    rewards = sorted((lot for lot in lots if lot.opening_kind == LotTimelineEventKind.REWARD), key=lambda lot: (lot.opening_date, lot.lot_id))
    by_broker: dict[int, list[LotSummarySchema]] = {}
    for lot in rewards:
        by_broker.setdefault(lot.opening_broker_id, []).append(lot)
    groups: list[RewardLotGroupSchema] = []
    for broker_id in sorted(by_broker):
        for visibility, keeps in _VISIBILITIES:
            members = [lot for lot in by_broker[broker_id] if keeps(lot)]
            if len(members) >= _MIN_GROUP:
                groups.append(_group(broker_id, visibility, members))
    return groups
