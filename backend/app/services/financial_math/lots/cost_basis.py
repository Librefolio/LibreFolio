"""What a lot's cost is: a real cost, the value of a free reward, or not known (EX-L1, DEC-2 of release 1.5).

The engine opens a lot of a reward without a value, or of an adjustment in without a cost, at cost 0. That 0 means «not
known», not «free»: the lot's gain and every ratio on its cost are unknown. A reward that arrived where nothing of the
asset was held the day before (an airdrop) has a real value but cost nothing: its gain is real, a return on it means
nothing. The engine's cost stays as it is; the lot summary and the histories read this classification.

- ``UNKNOWN``: the rule of the average cost (``average_cost.acquisition_cost_unknown``) on the row that opened the lot,
  as stored: never «cost = 0». A known zero cost is a cost; a split's adjustment opens no lot.
- ``FREE_REWARD``: the engine's own signals, in each view: the reward's income on the lot itself (``REWARD_OWN_LOT``,
  the normal view) or the reward with no lot to join (``REWARD_NOT_MERGED_NO_OPEN_LOT``, the «spread» view).
  ``UNKNOWN`` wins: a reward without a value is never a free one.
- ``KNOWN``: every other lot.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from enum import StrEnum
from typing import Any

from backend.app.services.financial_math.average_cost import acquisition_cost_unknown
from backend.app.services.financial_math.fifo.models import FifoEngineResult

# The kinds of opening the engine prices from a row's cost basis, never from cash paid
_OPENED_WITHOUT_PAYMENT = frozenset({"REWARD", "REWARD_MERGE", "ADJUSTMENT_IN"})


class LotCostBasis(StrEnum):
    """What a lot's cost is (EX-L1)."""

    KNOWN = "KNOWN"
    FREE_REWARD = "FREE_REWARD"
    UNKNOWN = "UNKNOWN"


def lot_cost_bases(engine_result: FifoEngineResult, transactions: Sequence[Any], *, asset_currency: str, split_linked_ids: Collection[int] = ()) -> dict[int, LotCostBasis]:
    """Each lot's cost basis, by lot id. ``transactions`` are the rows the replay read, as stored (the «spread» view's
    average-cost lines rewrite a reward's cost to 0: never pass those)."""
    rows = {tx.id: tx for tx in transactions if getattr(tx, "id", None) is not None}
    opened_by: dict[int, str] = {}
    for event in engine_result.classified_events:
        opened_by.setdefault(event.transaction_id, event.kind)
    free = {transaction_id for group in engine_result.economic_allocation_groups if group.rule == "REWARD_OWN_LOT" for transaction_id in group.source_transaction_ids}
    free |= {issue.transaction_id for issue in engine_result.issues if issue.code == "REWARD_NOT_MERGED_NO_OPEN_LOT" and issue.transaction_id is not None}
    bases: dict[int, LotCostBasis] = {}
    for lot in engine_result.lots:
        opening = lot.opening_transaction_id
        row = rows.get(opening)
        if lot.direction != "LONG":
            bases[lot.lot_id] = LotCostBasis.KNOWN
        elif opened_by.get(opening) in _OPENED_WITHOUT_PAYMENT and row is not None and acquisition_cost_unknown(row, asset_currency=asset_currency, split_linked=opening in split_linked_ids):
            bases[lot.lot_id] = LotCostBasis.UNKNOWN
        elif opening in free:
            bases[lot.lot_id] = LotCostBasis.FREE_REWARD
        else:
            bases[lot.lot_id] = LotCostBasis.KNOWN
    return bases
