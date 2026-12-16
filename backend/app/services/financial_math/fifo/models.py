"""FIFO lot engine data: input transactions, events, lots, fragments, closures, economic allocations, and the engine result."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Callable, Literal, Protocol


class LotMatchingMethod(StrEnum):
    """The order in which a replay matches an outflow to the open lots of its broker (project 69, D2, D3).

    ``FIFO`` takes the oldest lot first, ``LIFO`` the most recent: by the lot's opening date, then its id. A transferred
    lot keeps its purchase date in the arrival broker's queue (D10). The queue is per broker in both methods.
    """

    FIFO = "FIFO"
    LIFO = "LIFO"


class RewardAllocation(StrEnum):
    """Where a REWARD's units go in the lots analysis (project 79, STK-3)."""

    # One-line docstring: OpenAPI copies it into the generated client, which cannot carry line breaks (lot E2b).
    # OWN_LOT (the default, and the only one outside the lots panel): a dated lot at the value on receipt, the income
    # to the lots held the day before. MERGED («rewards spread over the lots», a view the user switches on): the units
    # join, pro rata, the lots the broker held at the close of the day before, at no cost and with no date of their
    # own, and no income is booked for them.

    OWN_LOT = "OWN_LOT"
    MERGED = "MERGED"


Direction = Literal["LONG", "SHORT"]
CustodyType = Literal["BROKER", "IN_TRANSIT"]
ReferencePriceSource = Literal["exact", "fallback", "unavailable"]
IssueCode = Literal[
    "REFERENCE_PRICE_FALLBACK",
    "REFERENCE_PRICE_UNAVAILABLE",
    "SHORT_TRANSFER_NOT_SUPPORTED",
    "SHORT_ADJUSTMENT_NOT_SUPPORTED",
    "FIFO_SOURCE_QUANTITY_MISSING",
    "TRANSFER_PAIR_MISSING",
    "ASSET_INCOME_NO_ELIGIBLE_LOTS",
    "ASSET_COST_NO_ELIGIBLE_LOTS",
    "ASSET_COST_LINKED_PARENT_AFTER_RANGE",
    "ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS",
    "REWARD_NOT_MERGED_NO_OPEN_LOT",
]
# Issue codes that indicate a non-isolable quantitative replay failure (incoherent
# quantities, invalid fragment topology, or unreconstructable transfers). Their
# presence makes the whole FIFO reconstruction unreliable -> analysis_status FAILED.
# Economic issues (orphan income/cost, reference-price, FX) stay DEGRADED: they are
# isolable to a single pool/lot and never invalidate the quantitative replay.
_QUANTITATIVE_FAILURE_CODES: frozenset[str] = frozenset(
    {
        "SHORT_TRANSFER_NOT_SUPPORTED",
        "SHORT_ADJUSTMENT_NOT_SUPPORTED",
        "FIFO_SOURCE_QUANTITY_MISSING",
        "TRANSFER_PAIR_MISSING",
    }
)


# Issue codes that only inform: a consequence of a view the user chose, not a data error. They leave the analysis COMPLETE.
_INFORMATIONAL_CODES: frozenset[str] = frozenset({"REWARD_NOT_MERGED_NO_OPEN_LOT"})


def fails_the_replay(code: str) -> bool:
    """Whether an issue of this code makes the whole replay unreliable: the analysis is FAILED (J-12 withholds its lots)."""
    return code in _QUANTITATIVE_FAILURE_CODES


EventKind = Literal[
    "BUY",
    "SELL",
    "REWARD",
    "REWARD_MERGE",
    "ADJUSTMENT_IN",
    "ADJUSTMENT_OUT",
    "SPLIT",
    "TRANSFER_DEPART",
    "TRANSFER_ARRIVE",
]

# --- Economic stage contract (FEE/TAX/income allocation, target-currency aware) ---
# Following the module convention (Direction/CustodyType/EventKind), economic
# taxonomies are Literal aliases rather than Enum classes.
EconomicType = Literal["FEE", "TAX", "DIVIDEND", "INTEREST", "REWARD"]
AllocationContext = Literal["OPENING", "CLOSURE", "INCOME", "HOLDING"]
AllocationRule = Literal[
    "ASSET_INCOME_HOLDINGS",
    "ASSET_INCOME_LAST_HOLDINGS",
    "SAME_DAY_MIXED_TRADES",
    "SAME_DAY_TRADES",
    "SAME_DAY_INCOME",
    "PREVIOUS_DAY_TRADES",
    "PREVIOUS_DAY_INCOME",
    "OPEN_LOTS_FALLBACK",
    "LINKED_TRADE",
    "LINKED_INCOME",
    "REWARD_OWN_LOT",
]


class TransactionLike(Protocol):
    id: int | None
    broker_id: int
    asset_id: int | None
    date: date
    type: object
    quantity: Decimal
    amount: Decimal | None
    currency: str | None
    cost_basis_override: Decimal | None
    cost_basis_currency: str | None
    related_transaction_id: int | None


@dataclass(frozen=True, slots=True)
class RewardMerge:
    """The part of a REWARD one lot took in the MERGED view (STK-3): ``added_quantity`` units at no cost, so the lot's
    quantity grew by ``ratio`` (after / before) and its unit cost fell by it."""

    transaction_id: int
    date: date
    broker_id: int
    lot_id: int
    added_quantity: Decimal
    ratio: Decimal


@dataclass(frozen=True, slots=True)
class FifoInputTransaction:
    id: int
    broker_id: int
    asset_id: int
    date: date
    type: str
    quantity: Decimal
    amount: Decimal = Decimal("0")
    currency: str | None = None
    cost_basis_override: Decimal | None = None
    cost_basis_currency: str | None = None
    related_transaction_id: int | None = None
    target_amount: Decimal | None = None
    target_currency: str | None = None
    # An ADJUSTMENT-out that hands each fragment over at its own FIFO cost (realized 0): a transfer leg leaving the scope
    # on a day without any price (``financial_math/lots/scope_boundary.py``, J-10).
    hands_over_at_own_cost: bool = False

    @classmethod
    def from_transaction(cls, tx: TransactionLike | FifoInputTransaction) -> FifoInputTransaction:
        if isinstance(tx, FifoInputTransaction):
            return tx
        tx_type = getattr(tx.type, "value", tx.type)
        # N78-1 (the developer's decision, 21/10/2026): an ADJUSTMENT-out has no value, whatever cost basis the row holds.
        # Its units leave at 0. The scope-boundary readings of J-10 build their own copies and keep their value.
        outgoing_adjustment = str(tx_type) == "ADJUSTMENT" and tx.quantity is not None and tx.quantity < 0
        return cls(
            id=_require_id(tx.id),
            broker_id=tx.broker_id,
            asset_id=_require_id(tx.asset_id),
            date=tx.date,
            type=str(tx_type),
            quantity=tx.quantity,
            amount=tx.amount or Decimal("0"),
            currency=tx.currency,
            cost_basis_override=None if outgoing_adjustment else tx.cost_basis_override,
            cost_basis_currency=None if outgoing_adjustment else tx.cost_basis_currency,
            related_transaction_id=tx.related_transaction_id,
        )


@dataclass(frozen=True, slots=True)
class ReferencePriceResolution:
    price: Decimal | None
    source: ReferencePriceSource


ReferencePriceLookup = Callable[[int, date], ReferencePriceResolution | None]


@dataclass(frozen=True, slots=True)
class FifoEvent:
    kind: EventKind
    date: date
    transaction_id: int
    broker_id: int | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    ratio: Decimal | None = None
    asset_event_id: int | None = None
    pair_id: int | None = None
    source_broker_id: int | None = None
    destination_broker_id: int | None = None
    transit_start: date | None = None
    transit_end: date | None = None
    raw_transaction_ids: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class SplitQuantitySnapshot:
    """Signed quantities visible to one split row before its global event."""

    scoped_quantity: Decimal
    broker_custody_quantity: Decimal


@dataclass(slots=True)
class FifoDataQualityIssue:
    code: IssueCode
    transaction_id: int | None
    lot_id: int | None = None
    broker_id: int | None = None
    related_transaction_id: int | None = None
    message: str = ""
    params: dict[str, str | int | Decimal | None] = field(default_factory=dict)


@dataclass(slots=True)
class FragmentInterval:
    fragment_id: str
    lot_id: int
    direction: Direction
    custody_type: CustodyType
    quantity: Decimal
    unit_price: Decimal
    start_date: date
    broker_id: int | None = None
    end_date: date | None = None
    source_broker_id: int | None = None
    destination_broker_id: int | None = None


@dataclass(frozen=True, slots=True)
class LotClosure:
    """A piece of a lot closed by one transaction, in native amounts.

    ``open_unit_price`` is in the lot's currency; ``close_unit_price`` and ``proceeds`` are in
    ``close_currency``, the currency of the closing price (None counts as the report currency, as the
    lots analysis reads it). ``realized_pnl`` is native too, so it is None when the two currencies
    differ: the engine has no rates. The report-currency figures come from
    ``financial_math.lots.conversions.convert_closure``, each leg at its own date (decision 26).
    """

    lot_id: int
    transaction_id: int
    quantity: Decimal
    close_date: date
    close_reason: Literal["SELL", "BUY", "ADJUSTMENT_OUT"]
    fragment_id: str
    open_unit_price: Decimal
    close_unit_price: Decimal
    realized_pnl: Decimal | None
    proceeds: Decimal
    close_currency: str | None = None


@dataclass(slots=True)
class FifoLot:
    lot_id: int
    asset_id: int
    direction: Direction
    opening_transaction_id: int
    opening_broker_id: int
    opening_date: date
    original_quantity: Decimal
    opening_unit_price: Decimal
    original_cost: Decimal
    currency: str | None
    open_quantity: Decimal
    realized_quantity: Decimal = Decimal("0")
    # Native sums in the lot's currency: None once a closure is in another currency (see LotClosure). A short
    # lot's cumulative proceeds are its opening proceeds, which its closures never change.
    realized_pnl: Decimal | None = Decimal("0")
    cumulative_proceeds: Decimal | None = Decimal("0")
    reference_unit_price: Decimal | None = None
    reference_price_source: ReferencePriceSource | None = None


@dataclass(frozen=True, slots=True)
class LinkedParent:
    """Project 66 (M1b, M2b): the facts of a charge's parent, read by the service even where the engine never sees the
    parent: after the end of the analysis, or an income of amount 0, which the income loader leaves out. ``type`` is
    the transaction type's value (``"BUY"``, ``"SELL"``…)."""

    date: date
    type: str
    broker_id: int


@dataclass(frozen=True, slots=True)
class EconomicEvent:
    """Non-quantitative economic input (FEE/TAX/DIVIDEND/INTEREST) fed to the engine.

    Carries both the native amount (as stored on the source transaction) and the
    target-currency amount pre-resolved by the service (Option B: engine is
    target-value aware, FX-mechanism agnostic). The engine never performs FX I/O.
    """

    transaction_id: int
    broker_id: int
    asset_id: int
    date: date
    economic_type: EconomicType
    native_amount: Decimal
    native_currency: str | None
    target_amount: Decimal
    target_currency: str
    #: Project 66 (M1): a FEE/TAX linked by the user to the transaction it was paid for. ``None`` for an unlinked
    #: charge and for every income event.
    parent_transaction_id: int | None = None
    #: Project 66 (M1b, M2b): the parent's facts, when the service read them. The engine reads them only for a parent
    #: it has no event of: after ``replay_until`` the charge waits, orphan, until the analysis reaches it (M1b); an
    #: income of amount 0 not after the end sends it to the lots held the day before that income (M2b).
    parent: LinkedParent | None = None


@dataclass(frozen=True, slots=True)
class EconomicLotAllocation:
    """Audit leaf: share of a target operation assigned to a single lot."""

    lot_id: int
    weight: Decimal
    native_amount: Decimal
    target_amount: Decimal


@dataclass(frozen=True, slots=True)
class TargetOperationAllocation:
    """Audit mid-level: one target operation (opening/closure/income/holding).

    The allocation context lives on the target operation, not the group, so the
    same lot can appear under multiple contexts (e.g. OPENING and CLOSURE) with
    its breakdown preserved.
    """

    context: AllocationContext
    operation_transaction_id: int | None
    weight: Decimal
    lot_allocations: tuple[EconomicLotAllocation, ...] = ()


@dataclass(frozen=True, slots=True)
class EconomicAllocationGroup:
    """Audit top-level: a pooled economic group and its resolved allocations."""

    economic_type: EconomicType
    asset_id: int
    broker_id: int
    date: date
    native_currency: str | None
    target_currency: str
    rule: AllocationRule
    source_transaction_ids: tuple[int, ...]
    native_pool_total: Decimal
    target_pool_total: Decimal
    operation_allocations: tuple[TargetOperationAllocation, ...] = ()
    native_orphan: Decimal = Decimal("0")
    target_orphan: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class LotEconomicAccumulators:
    """Per-lot economic accumulators (gross + allocated costs), target currency.

    Kept separate from the quantitative lot structures: economic values never
    mutate quantities, fragments or closures.
    """

    lot_id: int
    original_cost: Decimal = Decimal("0")
    sale_proceeds: Decimal = Decimal("0")
    gross_income: Decimal = Decimal("0")
    allocated_fees: Decimal = Decimal("0")
    allocated_taxes: Decimal = Decimal("0")
    open_value: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class LotState:
    """A lot's open units, everywhere it is (at its brokers and in transit), and their cost in the lot's currency."""

    quantity: Decimal
    cost: Decimal


@dataclass(frozen=True, slots=True)
class LotStateChange:
    """A lot's state before and after one event of the replay, as the replay applied it.

    ``before`` is None when the event opened the lot. A transaction that touches the lot in several pieces (a sale over
    two fragments) has one change, from before its first piece to after its last.
    """

    before: LotState | None
    after: LotState


TransferLeg = Literal["TRANSFER_DEPART", "TRANSFER_ARRIVE"]
#: The key of a ``LotStateChange``: the id the event's rows carry (the transaction's, or the pair's for a transfer), the
#: lot, and the transfer's leg (None for every other event).
LotStateKey = tuple[int, int, TransferLeg | None]


@dataclass(slots=True)
class FifoEngineResult:
    asset_id: int
    classified_events: list[FifoEvent]
    lots: list[FifoLot]
    fragment_intervals: list[FragmentInterval]
    closures: list[LotClosure]
    issues: list[FifoDataQualityIssue]
    split_quantities_by_transaction_id: dict[int, SplitQuantitySnapshot] = field(default_factory=dict)
    economic_allocation_groups: list[EconomicAllocationGroup] = field(default_factory=list)
    economic_accumulators_by_lot: dict[int, LotEconomicAccumulators] = field(default_factory=dict)
    asset_orphan_income: Decimal = Decimal("0")
    asset_orphan_fees: Decimal = Decimal("0")
    asset_orphan_taxes: Decimal = Decimal("0")
    reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT
    #: The lots each REWARD joined in the MERGED view, one row per lot (STK-3); empty in OWN_LOT.
    reward_merges: list[RewardMerge] = field(default_factory=list)
    #: Each lot's state before and after each event that touched it, in the order of the replay (the WAC of the lots
    #: chart's markers).
    lot_state_changes: dict[LotStateKey, LotStateChange] = field(default_factory=dict)

    @property
    def analysis_status(self) -> Literal["COMPLETE", "DEGRADED", "FAILED"]:
        issues = [issue for issue in self.issues if issue.code not in _INFORMATIONAL_CODES]
        if not issues:
            return "COMPLETE"
        if any(issue.code in _QUANTITATIVE_FAILURE_CODES for issue in issues):
            return "FAILED"
        return "DEGRADED"

    def get_lot(self, lot_id: int) -> FifoLot:
        for lot in self.lots:
            if lot.lot_id == lot_id:
                return lot
        raise KeyError(f"Lot {lot_id} not found")

    def get_lot_states(self, lot_id: int) -> set[str]:
        lot = self.get_lot(lot_id)
        active = [fragment for fragment in self.fragment_intervals if fragment.lot_id == lot_id and fragment.end_date is None]
        states = {lot.direction}
        if lot.open_quantity == Decimal("0"):
            states.add("CLOSED")
        elif lot.realized_quantity > Decimal("0"):
            states.add("PARTIALLY_CLOSED")
        else:
            states.add("OPEN")
        if any(fragment.custody_type == "IN_TRANSIT" for fragment in active):
            states.add("IN_TRANSIT")
        custody_locations = {(fragment.custody_type, fragment.broker_id) for fragment in active}
        if len(custody_locations) > 1:
            states.add("DISTRIBUTED")
        if any(issue.lot_id == lot_id for issue in self.issues):
            states.add("DEGRADED")
        return states

    def active_fragments(self, *, lot_id: int | None = None, broker_id: int | None = None, custody_type: CustodyType | None = None) -> list[FragmentInterval]:
        active = [fragment for fragment in self.fragment_intervals if fragment.end_date is None]
        if lot_id is not None:
            active = [fragment for fragment in active if fragment.lot_id == lot_id]
        if broker_id is not None:
            active = [fragment for fragment in active if fragment.broker_id == broker_id]
        if custody_type is not None:
            active = [fragment for fragment in active if fragment.custody_type == custody_type]
        return sorted(active, key=lambda fragment: (fragment.start_date, fragment.fragment_id))


def _require_id(value: int | None) -> int:
    if value is None:
        raise ValueError("Expected non-null identifier")
    return value


def _require_decimal(value: Decimal | None) -> Decimal:
    if value is None:
        raise ValueError("Expected Decimal value")
    return value


def _require_date(value: date | None) -> date:
    if value is None:
        raise ValueError("Expected date value")
    return value
