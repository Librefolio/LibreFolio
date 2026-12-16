"""
Event suggestions (used by ``GET /transactions/event-reconciliation``): the request, the candidate asset event and the result.
Event reconciliation (``GET /transactions/event-reconciliation``): a transaction without its event and the events it could link.
"""

from __future__ import annotations

from datetime import date as date_type
from typing import List, Literal, Optional

from pydantic import Field

from backend.app.db.models import TransactionType
from backend.app.schemas.common import (
    SafeDecimal,
    StrictModel,
)

# =============================================================================
# EVENTS SUGGEST (Block C.2)
# =============================================================================


class TXEventSuggestRequestItem(StrictModel):
    """
    Single suggest request: given (asset_id, date, type), find candidate
    AssetEvent rows of the same day whose type maps to the tx type.
    """

    asset_id: int = Field(..., gt=0)
    date: date_type
    type: TransactionType


class TXEventSuggestCandidate(StrictModel):
    """Lean AssetEvent projection returned as a candidate."""

    id: int
    asset_id: int
    date: date_type
    type: str
    value: SafeDecimal
    currency: str
    is_auto: bool
    distance_days: int = Field(..., ge=0, description="abs(event.date - request.date)")


class TXEventSuggestResultItem(StrictModel):
    """Result for one request — candidates sorted by ascending distance."""

    asset_id: int
    date: date_type
    type: TransactionType
    candidates: List[TXEventSuggestCandidate] = Field(default_factory=list)
    skipped_reason: Optional[Literal["type_not_event_compatible"]] = None


# =============================================================================
# EVENT RECONCILIATION (N68)
# =============================================================================


class TXEventReconciliationItem(StrictModel):
    """A transaction that could link an asset event and has none, with the events it could be linked to.

    ``status`` is ``unique`` for exactly one candidate (the one to propose), ``none`` for no event the same day, ``several`` for
    more than one (all listed: the interface proposes nothing and says why).
    """

    transaction_id: int
    broker_id: int
    asset_id: int
    date: date_type
    type: TransactionType
    status: Literal["unique", "none", "several"]
    candidates: List[TXEventSuggestCandidate] = Field(default_factory=list)
    # FB-19: the transaction's own cash and quantity, so that the window can suggest the value of the event it offers to create
    amount: SafeDecimal = Field(..., description="The transaction's cash delta (positive = received); 0 when it has none")
    currency: Optional[str] = Field(None, description="The currency of ``amount``; None when the transaction has no cash")
    quantity: SafeDecimal = Field(..., description="The transaction's asset delta; 0 when it has none")
    # PF-E1: what the interface needs to propose the value of the event it offers to create (income / held quantity × quote base)
    held_quantity: SafeDecimal = Field(..., description="The quantity held at this broker at the START of the transaction's day (PF-D50), 0 when none")
    quote_base_quantity: int = Field(..., ge=1, description="The asset's quote base (units a quote is for), 1 when the asset has none")


# =============================================================================
# EVENT VALUE BASIS (PF-E1)
# =============================================================================


class TXEventValueBasisRequestItem(StrictModel):
    """One (broker, asset, day) the transaction form asks the value basis of, before its transaction is saved."""

    broker_id: int = Field(..., gt=0)
    asset_id: int = Field(..., gt=0)
    date: date_type


class TXEventValueBasisItem(StrictModel):
    """The two numbers the value proposed for a new dividend or interest event is made of (PF-D49), for one request item.

    The interface divides the income by ``held_quantity`` and multiplies by ``quote_base_quantity`` (the one exception
    to «the frontend does not calculate»: the field fills at once). A broker the caller cannot see is not answered.
    """

    broker_id: int
    asset_id: int
    date: date_type
    held_quantity: SafeDecimal = Field(..., description="The quantity held at this broker at the START of the day (PF-D50), 0 when none")
    quote_base_quantity: int = Field(..., ge=1, description="The asset's quote base (units a quote is for), 1 when the asset has none")
