"""Bulk lots analysis (``POST /portfolio/lots/analysis``): the query, the lots, their timelines and histories, and the economic allocation of a position, in one or more matching methods."""

from __future__ import annotations

from datetime import date as date_type
from decimal import Decimal
from enum import StrEnum
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from backend.app.schemas.common import Currency, DateSpan, OpenDateRangeModel, SafeDecimal, StepSpan, StrictModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.services.financial_math.fifo.models import LotMatchingMethod, RewardAllocation  # plain enums of the layer, no service
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis  # a plain enum of the layer, no service

LotDirection = Literal["LONG", "SHORT"]


LotCustodyType = Literal["BROKER", "IN_TRANSIT"]


ReferencePriceSource = Literal["exact", "fallback", "unavailable"]


# Global analysis status (1:1 with FifoEngineResult.analysis_status). COMPLETE = fully reliable;
# DEGRADED = isolable economic issue (orphan income/cost, FX gap, local pool failure) with gross
# metrics intact; FAILED = non-isolable quantitative failure (unreliable replay).
LotAnalysisStatus = Literal["COMPLETE", "DEGRADED", "FAILED"]


# Per-lot net-metrics reliability, orthogonal to the global status.
LotNetMetricsStatus = Literal["AVAILABLE", "UNAVAILABLE"]


LotValueSource = Literal["MARKET_PRICE", "ESTIMATED_AT_COST"]
#: The lots the Lots table's «Open | Closed» toggle leaves in view: every lot, those with a quantity still open (or in
#: the OPEN state), the others.
LotVisibility = Literal["ALL", "OPEN", "CLOSED"]


class LotAnalysisType(StrEnum):
    """Selectable sections for POST /portfolio/lots/analysis."""

    LOT_SUMMARY = "LOT_SUMMARY"
    GANTT_TOPOLOGY = "GANTT_TOPOLOGY"
    EVENT_HISTORY = "EVENT_HISTORY"
    VALUE_HISTORY = "VALUE_HISTORY"
    RETURN_HISTORY = "RETURN_HISTORY"
    MARKET_PRICE_HISTORY = "MARKET_PRICE_HISTORY"
    BROKER_WAC_HISTORY = "BROKER_WAC_HISTORY"
    CUMULATIVE_WAC_HISTORY = "CUMULATIVE_WAC_HISTORY"
    INCOME_EVENTS = "INCOME_EVENTS"


class LotsAnalysisQuery(BaseModel):
    """Request body for POST /portfolio/lots/analysis."""

    asset_id: int = Field(..., description="Asset to analyze.")
    broker_ids: Optional[List[int]] = Field(None, description="Optional broker filter. None = all accessible brokers.")
    date_range: Optional[OpenDateRangeModel] = Field(None, description="Optional date range filter for histories and visible intervals.")
    target_currency: Optional[str] = Field(None, description="Override base currency (ISO 4217).")
    selected_lot_ids: Optional[List[int]] = Field(None, description="Optional subset of lot_ids to project in lot-scoped analyses.")
    requested_analyses: List[LotAnalysisType] = Field(..., description="Non-empty list of analyses to compute.")
    matching_methods: List[LotMatchingMethod] = Field(
        default_factory=lambda: [LotMatchingMethod.FIFO],
        description="The orders in which outflows close lots, each answered in its own block of methods: FIFO (oldest lot first), LIFO (most recent first). Default FIFO.",
    )
    reward_allocation: RewardAllocation = Field(
        RewardAllocation.OWN_LOT,
        description="Where a REWARD's units go: OWN_LOT (default), a lot of its own at the value on receipt; MERGED, spread over the lots its broker held the day before, at no cost and with no income booked.",
    )

    @field_validator("target_currency")
    @classmethod
    def validate_target_currency(cls, v: Optional[str]) -> Optional[str]:
        return Currency.validate_code(v) if v else None

    @field_validator("requested_analyses")
    @classmethod
    def validate_requested_analyses(cls, v: List[LotAnalysisType]) -> List[LotAnalysisType]:
        if not v:
            raise ValueError("requested_analyses must contain at least one analysis type")
        deduped = list(dict.fromkeys(v))
        if len(deduped) != len(v):
            raise ValueError("requested_analyses must not contain duplicates")
        return v

    @field_validator("matching_methods")
    @classmethod
    def validate_matching_methods(cls, v: List[LotMatchingMethod]) -> List[LotMatchingMethod]:
        if not v:
            raise ValueError("matching_methods must contain at least one method")
        if len(set(v)) != len(v):
            raise ValueError("matching_methods must not repeat a method")
        return v


class LotCustodySummarySchema(StrictModel):
    """Current custody slice for a lot."""

    broker_id: Optional[int] = Field(None, description="Broker currently holding this fragment. None for in-transit slices.")
    custody_type: LotCustodyType
    quantity: SafeDecimal


class LotSummarySchema(StrictModel):
    """Direction-neutral lot row used by table, selection sync, and custody modal."""

    lot_id: int = Field(..., description="Stable lot identifier. Equals opening_transaction_id.")
    opening_transaction_id: int = Field(..., description="Transaction that opened the lot. Equals lot_id.")
    opening_kind: Optional[LotTimelineEventKind] = Field(None, description="The kind of the event that opened the lot: BUY, REWARD, ADJUSTMENT_IN (SELL for a short lot); None when unknown.")
    asset_id: int
    direction: LotDirection
    opening_broker_id: int
    opening_date: date_type
    closing_date: Optional[date_type] = Field(None, description="Authoritative closing date (max LotClosure.close_date) when fully closed (open_quantity == 0). None otherwise.")
    opening_unit_price: Optional[SafeDecimal] = Field(None, description="Opening unit price converted to response target_currency; None when the rate at the opening date is missing.")
    original_quantity: SafeDecimal
    original_cost: Optional[SafeDecimal] = Field(None, description="Original lot cost in response target_currency; None when the rate at the opening date is missing.")
    currency: Optional[str] = Field(None, description="Original transaction currency preserved from FifoLot.currency.")
    open_quantity: SafeDecimal
    realized_quantity: SafeDecimal
    realized_pnl: Optional[SafeDecimal] = Field(None, description="Realized FIFO P&L in response target_currency; None when the rate of one of its closures is missing.")
    cumulative_proceeds: Optional[SafeDecimal] = Field(None, description="Cumulative proceeds in response target_currency; None when a rate they need is missing.")
    reference_unit_price: Optional[SafeDecimal] = Field(None, description="Reference unit price used for relative return, in target_currency.")
    reference_price_source: Optional[ReferencePriceSource] = None
    states: List[str] = Field(default_factory=list, description="Combinable derived state tags from FifoEngineResult.get_lot_states().")
    current_custody: List[LotCustodySummarySchema] = Field(default_factory=list, description="Active custody slices for unified table and modal summary.")
    open_value: Optional[SafeDecimal] = Field(None, description="Current open mark-to-market value in response target_currency.")
    total_value: Optional[SafeDecimal] = Field(None, description="Current total lot value (open_value + realized cash logic) in response target_currency.")
    pnl: Optional[SafeDecimal] = Field(None, description="Market+realized lot P&L in target_currency (excludes asset income). = market_pnl + realized_pnl.")
    relative_return: Optional[SafeDecimal] = Field(None, description="Open Return: relative return vs reference_unit_price, when computable.")
    asset_income: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative asset-linked dividends+interest allocated to this lot, in target_currency; None when an income pool reaching the lot has no rate.")
    market_pnl: Optional[SafeDecimal] = Field(None, description="Price-only P&L: OpenValue - open cost basis. 0 when value_source=ESTIMATED_AT_COST. = pnl - realized_pnl.")
    total_pnl: Optional[SafeDecimal] = Field(None, description="market_pnl + realized_pnl + asset_income, in target_currency.")
    cash_yield: Optional[SafeDecimal] = Field(None, description="asset_income / opening_value, when opening_value > 0.")
    total_return: Optional[SafeDecimal] = Field(None, description="total_pnl / opening_value (opening_value = original_cost), when > 0.")
    annualized_return: Optional[SafeDecimal] = Field(None, description="Net annualized return (CAGR) of net_total_return over the lot holding window (opening_date -> closing_date if closed, else analysis end): (1+net_total_return)^(365/days)-1. Fraction. None if net metrics unavailable / <30 days.")
    value_source: Optional[LotValueSource] = Field(
        None, description="MARKET_PRICE when the asset has a current price — a market quote or a BUY/SELL price, carried forward; ESTIMATED_AT_COST when it has no observation at all (open value assumed at cost, market_pnl=0); null when the current price cannot be converted."
    )
    allocated_fees: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative FEE allocated to this lot, target_currency (positive magnitude); None when a FEE pool reaching the lot cannot be valued in target_currency.")
    allocated_taxes: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative TAX allocated to this lot, target_currency (positive magnitude); None when a TAX pool reaching the lot cannot be valued in target_currency.")
    net_total_pnl: Optional[SafeDecimal] = Field(None, description="total_pnl - allocated_fees - allocated_taxes, in target_currency.")
    net_total_return: Optional[SafeDecimal] = Field(None, description="net_total_pnl / opening_value, when opening_value > 0.")
    total_unit_value: Optional[SafeDecimal] = Field(
        None,
        description="The lot's value per unit with all its P&L: opening_unit_price × (1 + total_return), i.e. (original_cost + total_pnl) / original_quantity, per single unit in target_currency like opening_unit_price — the height of the lot's bubble on the price chart. None when either is unknown.",
    )
    net_metrics_status: LotNetMetricsStatus = Field("AVAILABLE", description="AVAILABLE when net metrics are reliable; UNAVAILABLE when the lot belongs to a degraded economic pool.")
    cost_basis: LotCostBasis = Field(
        LotCostBasis.KNOWN,
        description="What the lot's cost is. KNOWN: a cost paid or a known value. FREE_REWARD: a reward that arrived where nothing of the asset was held the day before (an airdrop): every amount, no return (cash_yield, total_return, net_total_return, annualized_return are null). UNKNOWN: opened by a reward without a value or an adjustment in without a cost: original_cost, opening_unit_price, realized_pnl, every P&L and every return are null; the value is known.",
    )

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: Optional[str]) -> Optional[str]:
        return Currency.validate_code(v) if v else None


class GanttSegmentSchema(StrictModel):
    """Serializable projection of one FragmentInterval."""

    fragment_id: str
    lot_id: int
    direction: LotDirection
    custody_type: LotCustodyType
    broker_id: Optional[int] = None
    source_broker_id: Optional[int] = None
    destination_broker_id: Optional[int] = None
    quantity: SafeDecimal
    unit_price: Optional[SafeDecimal] = Field(None, description="Fragment unit price converted to response target_currency; None when the rate at the fragment start is missing.")
    start_date: date_type
    end_date: Optional[date_type] = Field(None, description="None when fragment is still active.")


class LotTimelineEventKind(StrEnum):
    """Presentation-level lot chronology events derived from engine events/closures."""

    BUY = "BUY"
    REWARD = "REWARD"
    #: A reward merged into the lot in the MERGED view (STK-3): quantity times ``ratio``, cost unchanged
    REWARD_MERGE = "REWARD_MERGE"
    SELL = "SELL"
    ADJUSTMENT_IN = "ADJUSTMENT_IN"
    ADJUSTMENT_OUT = "ADJUSTMENT_OUT"
    SPLIT = "SPLIT"
    TRANSFER_DEPART = "TRANSFER_DEPART"
    TRANSFER_ARRIVE = "TRANSFER_ARRIVE"


class LotTimelineEventSchema(StrictModel):
    """Flat lot timeline row.

    The rows of lot_events. Flat list + lot_id keeps response shape consistent with the point-based history DTOs and
    simplifies multi-select UI.
    """

    lot_id: int
    date: date_type
    kind: LotTimelineEventKind
    transaction_id: int
    related_transaction_id: Optional[int] = Field(None, description="Paired transaction id for transfer events, when available.")
    broker_id: Optional[int] = Field(None, description="Broker directly associated with this event, when singular.")
    source_broker_id: Optional[int] = None
    destination_broker_id: Optional[int] = None
    fragment_id: Optional[str] = Field(None, description="Affected custody fragment, when event is fragment-specific.")
    quantity: SafeDecimal
    unit_price: Optional[SafeDecimal] = Field(None, description="Event unit price in response target_currency.")
    open_unit_price: Optional[SafeDecimal] = Field(None, description="Opening unit price for closure rows, in target_currency.")
    close_unit_price: Optional[SafeDecimal] = Field(None, description="Closing unit price for closure rows, in target_currency.")
    realized_pnl: Optional[SafeDecimal] = Field(None, description="Closure realized P&L in target_currency.")
    proceeds: Optional[SafeDecimal] = Field(None, description="Closure proceeds in target_currency.")
    ratio: Optional[SafeDecimal] = Field(None, description="Split ratio for SPLIT events.")
    opening_value: Optional[SafeDecimal] = Field(
        None,
        description="For the event that opens a lot (BUY, ADJUSTMENT_IN): the lot's original cost in target_currency, converted at the opening date — the lot summary's original_cost, in the currency of unit_price. None on every other kind and when the conversion is missing.",
    )
    scope_boundary: Optional[Literal["IN", "OUT"]] = Field(
        None,
        description="For a row of a TRANSFER leg whose partner sits at a broker outside the scope, read as an adjustment: IN when its units came into the scope, OUT when they left it. A label only, the economics follow kind; the partner broker is never named. None on every other row.",
    )
    lot_quantity_before: Optional[SafeDecimal] = Field(
        None,
        description="The lot's open units before this row's transaction (every piece of the lot, in transit included), as the replay applied it: its day's phases, not the order of the list. None on the row that opens the lot. Every row of one transaction and lot carries the state of the whole transaction; a TRANSFER leaves it unchanged.",
    )
    lot_quantity_after: Optional[SafeDecimal] = Field(None, description="The lot's open units after this row's transaction: 0 once it is closed.")
    lot_unit_cost_before: Optional[SafeDecimal] = Field(
        None,
        description="The cost of one unit of the lot's open units before this row's transaction (their cost ÷ lot_quantity_before), per single unit, in target_currency at the rate of the lot's opening date, like the lot summary's opening_unit_price. None on the opening row, with no units, or when that rate is missing.",
    )
    lot_unit_cost_after: Optional[SafeDecimal] = Field(None, description="The same unit cost after this row's transaction: None once the lot is closed or when the rate is missing.")


class LotValueHistoryPoint(StepSpan):
    """Per-lot value history point."""

    lot_id: int
    open_value: SafeDecimal
    proceeds: SafeDecimal
    total_value: SafeDecimal
    original_cost: Optional[SafeDecimal] = Field(..., description="The lot's cost in target_currency; null when the cost is not known (the lot's cost_basis is UNKNOWN).")
    pnl: Optional[SafeDecimal] = Field(..., description="total_value - original_cost (a short's total value); null when the cost is not known.")
    income: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative asset-linked income (dividends+interest) allocated to this lot up to date, in target_currency; None from the date of an income pool without a rate.")
    allocated_fees: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative FEE allocated to this lot up to date, in target_currency (positive magnitude); None from the date of a FEE pool that cannot be valued.")
    allocated_taxes: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative TAX allocated to this lot up to date, in target_currency (positive magnitude); None from the date of a TAX pool that cannot be valued.")
    # CF-5b: the fields marked `exclude=True` stay on the model for the backend and the AI Export; no client reads them, so the answers leave them out.
    net_pnl: Optional[SafeDecimal] = Field(default=Decimal("0"), description="pnl - allocated_fees - allocated_taxes up to date, in target_currency; None when fees or taxes are unknown.", exclude=True)


class LotReturnHistoryPoint(StepSpan):
    """Per-lot relative return point."""

    lot_id: int
    total_return: Optional[SafeDecimal] = Field(
        None,
        description="(OpenValue(t)+Proceeds(t)+Income(t))/OriginalCost - 1. Includes asset-linked income. Computable when original_cost != 0.",
    )
    relative_return: Optional[SafeDecimal] = Field(None, description="None when reference price is unavailable or zero.")
    # CF-5b: the fields marked `exclude=True` stay on the model for the backend and the AI Export; no client reads them, so the answers leave them out.
    reference_price_source: Optional[ReferencePriceSource] = Field(None, description="Reference price resolution echoed for chart/tooltips.", exclude=True)
    income: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Cumulative asset-linked income allocated to this lot up to date, in target_currency; None from the date of an income pool without a rate.")
    net_total_return: Optional[SafeDecimal] = Field(None, description="(total_value + income - allocated_fees - allocated_taxes)/original_cost - 1, when original_cost != 0.")


class MarketPriceHistoryPoint(StepSpan):
    """The asset's market price on one day, whatever lots are open (Y-30)."""

    market_price: SafeDecimal
    currency: str = Field(..., description="Currency of market_price: the response target_currency.")
    estimated: bool = Field(default=False, description="True when market_price is estimated from the last-known trade (no real market quote on/before this date), False for an actual price-history quote, exact or carried forward.")
    change_ratio: Optional[SafeDecimal] = Field(None, description="market_price as a return from the first non-zero market_price of the response (end / start - 1, unrounded): the line's percentage view. None without such a price.")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return Currency.validate_code(v)


class BrokerWACHistoryPoint(StepSpan):
    """Broker-scoped WAC time-series point for selected asset."""

    broker_id: int
    wac: SafeDecimal
    pool_qty: SafeDecimal
    change_ratio: Optional[SafeDecimal] = Field(
        None, description="wac as a return from this broker's first point of the response with a non-zero wac and pool_qty (end / start - 1, unrounded): the line's percentage view. None where wac or pool_qty is 0 (an empty pool has no average cost) or without such a point."
    )


class CumulativeWACHistoryPoint(StepSpan):
    """Combined WAC time-series point across requested brokers."""

    wac: SafeDecimal
    pool_qty: SafeDecimal
    change_ratio: Optional[SafeDecimal] = Field(None, description="wac as a return from the first point of the response with a non-zero wac and pool_qty (end / start - 1, unrounded): the line's percentage view. None where wac or pool_qty is 0 or without such a point.")


class LotIncomeEventKind(StrEnum):
    """Asset-linked income transaction kinds allocated to LONG lots (plan v3 §11 markers). REWARD is income in kind: its
    value on receipt, allocated to the lots held the day before (project 79)."""

    DIVIDEND = "DIVIDEND"
    INTEREST = "INTEREST"
    REWARD = "REWARD"


class LotIncomeEventSchema(StrictModel):
    """A single asset-linked DIVIDEND/INTEREST/REWARD transaction allocated pro-rata across open LONG lots.

    Powers the dashed income markers on the WAC/Value/Return charts (plan v3 §11): one entry per
    income transaction that had at least one open LONG lot on its date. ``amount`` is the whole
    transaction total in target_currency (pre-split); ``lot_ids`` are the lots it was allocated to.
    """

    type: LotIncomeEventKind
    date: date_type
    broker_id: Optional[int] = Field(None, description="Broker of the income transaction.")
    transaction_id: Optional[int] = Field(None, description="Source transaction id.")
    amount: Optional[SafeDecimal] = Field(None, description="Total income in target_currency (before pro-rata allocation); None when its rate is missing.")
    lot_ids: List[int] = Field(default_factory=list, description="LONG lots the income was allocated to at transaction.date.")


EconomicTypeLiteral = Literal["FEE", "TAX", "DIVIDEND", "INTEREST", "REWARD"]


AllocationContextLiteral = Literal["OPENING", "CLOSURE", "INCOME", "HOLDING"]


AllocationRuleLiteral = Literal[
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


class EconomicLotAllocationSchema(StrictModel):
    """Audit leaf: share of a target operation assigned to a single lot."""

    lot_id: int
    weight: SafeDecimal
    native_amount: Optional[SafeDecimal] = Field(None, description="Native share of the pool; None when the split of the pool is unknown (weighting trades in different currencies, one without a rate).")
    target_amount: Optional[SafeDecimal] = Field(None, description="Target-currency share; None when the pool or its split cannot be valued in target_currency.")


class TargetOperationAllocationSchema(StrictModel):
    """Audit mid-level: one target operation (opening/closure/income/holding).

    The allocation context lives on the operation, not the group, so the same lot
    can appear under multiple contexts (e.g. OPENING and CLOSURE) with its
    breakdown preserved.
    """

    context: AllocationContextLiteral
    operation_transaction_id: Optional[int] = Field(None, description="Trade/income transaction the pool was matched against; None for HOLDING fallback.")
    weight: Optional[SafeDecimal] = Field(None, description="Share of the pool assigned to this operation; None when the weighting trades are in different currencies and one has no rate.")
    lot_allocations: List[EconomicLotAllocationSchema] = Field(default_factory=list)


class EconomicAllocationGroupSchema(StrictModel):
    """Audit top-level: a pooled economic group (FEE/TAX/income) and its allocations."""

    economic_type: EconomicTypeLiteral
    asset_id: int
    broker_id: int
    date: date_type
    native_currency: Optional[str] = None
    target_currency: str
    rule: AllocationRuleLiteral
    source_transaction_ids: List[int] = Field(default_factory=list)
    native_pool_total: SafeDecimal
    target_pool_total: Optional[SafeDecimal] = Field(None, description="Pool total in target_currency; None when one of its events has no rate.")
    operation_allocations: List[TargetOperationAllocationSchema] = Field(default_factory=list)
    native_orphan: SafeDecimal = Field(default=0, description="Unallocated native residual (orphan pool).")
    target_orphan: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Unallocated target residual (orphan pool); None when one of its events has no rate.")


class LotsAnalysisMetadata(StrictModel):
    """Metadata describing bulk lots-analysis computation."""

    broker_ids: Optional[List[int]] = None
    selected_lot_ids: Optional[List[int]] = None
    requested_analyses: List[LotAnalysisType]
    matching_methods: List[LotMatchingMethod] = Field(default_factory=lambda: [LotMatchingMethod.FIFO], description="The matching methods computed, in the order asked: the keys of methods.")
    # CF-5b: the fields marked `exclude=True` stay on the model for the backend and the AI Export; no client reads them, so the answers leave them out.
    reward_allocation: RewardAllocation = Field(RewardAllocation.OWN_LOT, description="Where the REWARD units went in this answer: OWN_LOT or MERGED.", exclude=True)
    requested_date_from: Optional[date_type] = Field(None, exclude=True)
    requested_date_to: Optional[date_type] = Field(None, exclude=True)
    computed_date_from: Optional[date_type] = None
    computed_date_to: Optional[date_type] = None
    generated_at: date_type = Field(..., exclude=True)


class RewardLotGroupSchema(StrictModel):
    """The REWARD lots of one broker as one row of the Lots table (two at least), in one variant of the «Open | Closed»
    toggle: the lots, their column sums and the returns of those sums. Amounts in target_currency; an amount is None
    as soon as one lot's is, since a partial sum would read as the total."""

    opening_broker_id: int
    visibility: LotVisibility = Field(..., description="The lots of the toggle this group is read from: ALL, OPEN or CLOSED.")
    lot_ids: List[int] = Field(..., description="The group's lots in the table's order: opening date, then lot id.")
    first_date: date_type = Field(..., description="The opening date of the group's first lot.")
    last_date: date_type = Field(..., description="The opening date of the group's last lot.")
    original_quantity: SafeDecimal = Field(..., description="Σ original_quantity.")
    open_quantity: SafeDecimal = Field(..., description="Σ open_quantity.")
    original_cost: Optional[SafeDecimal] = Field(None, description="Σ original_cost, the opening value.")
    open_value: Optional[SafeDecimal] = Field(None, description="Σ open_value.")
    asset_income: Optional[SafeDecimal] = Field(None, description="Σ asset_income.")
    total_pnl: Optional[SafeDecimal] = Field(None, description="Σ total_pnl.")
    total_return: Optional[SafeDecimal] = Field(
        None,
        description="Σ total_pnl / Σ original_cost of the lots with a real cost (cost_basis KNOWN), when that cost is above zero; null with a lot whose cost is not known, or with no lot of real cost. A free reward's gain is free_reward_gain.",
    )
    allocated_fees: Optional[SafeDecimal] = Field(None, description="Σ allocated_fees.")
    allocated_taxes: Optional[SafeDecimal] = Field(None, description="Σ allocated_taxes.")
    net_total_pnl: Optional[SafeDecimal] = Field(None, description="Σ net_total_pnl.")
    net_total_return: Optional[SafeDecimal] = Field(None, description="Σ net_total_pnl / Σ original_cost of the lots with a real cost, by the rule of total_return.")
    net_metrics_status: LotNetMetricsStatus = Field("AVAILABLE", description="UNAVAILABLE when one of the group's lots is.")
    cost_basis: LotCostBasis = Field(LotCostBasis.KNOWN, description="What the group's cost is: UNKNOWN with one lot whose cost is not known, FREE_REWARD when every lot is a free reward, else KNOWN.")
    free_reward_gain: Optional[SafeDecimal] = Field(None, description="Σ total_pnl of the group's free rewards, out of its return; null without one, or when one is unknown.")


class LotsAnalysisCommon(StrictModel):
    """The parts of a lots analysis that the matching method does not change (project 69, D11): the scope, the window
    and the three replay-free analyses (market price line, average-cost lines). Sections are None unless requested."""

    asset_id: int
    target_currency: str
    quote_base_quantity: int = Field(
        1,
        description="Asset quote_base_quantity (e.g. 100 for bonds priced per 100 nominal). Lets the frontend rescale per-quote unit prices (opening_unit_price) to the per-unit axis used by WAC/value lines.",
    )
    calculation_metadata: LotsAnalysisMetadata
    range: Optional[DateSpan] = Field(
        None,
        description="The days the histories cover: the first day of the window with data (the later of the requested start and the scope's first transaction) to its last day. None when the window holds no day. Every history point holds from its `date` to its `through`, both inside it.",
    )
    market_price_history: Optional[List[MarketPriceHistoryPoint]] = Field(
        None,
        description="MARKET_PRICE_HISTORY payload — the asset's market price on each day of the window that has a mark convertible to target_currency, independent of the lots and of selected_lot_ids; kept with FAILED.",
    )
    broker_wac_history: Optional[List[BrokerWACHistoryPoint]] = Field(None, description="BROKER_WAC_HISTORY payload.")
    cumulative_wac_history: Optional[List[CumulativeWACHistoryPoint]] = Field(None, description="CUMULATIVE_WAC_HISTORY payload.")

    @field_validator("target_currency")
    @classmethod
    def validate_target_currency(cls, v: str) -> str:
        return Currency.validate_code(v)


class LotsMethodAnalysis(StrictModel):
    """What one matching method's replay decides (project 69, D11): its status, its complete data quality (the replay's
    issues, its conversion gaps and those of the common parts), the lots and every section read from them."""

    calculation_status: LotAnalysisStatus
    data_quality: Optional[DataQualityReport] = None
    lots: Optional[List[LotSummarySchema]] = Field(None, description="LOT_SUMMARY payload.")
    gantt_segments: Optional[List[GanttSegmentSchema]] = Field(None, description="GANTT_TOPOLOGY payload.")
    lot_events: Optional[List[LotTimelineEventSchema]] = Field(None, description="EVENT_HISTORY payload.")
    value_history: Optional[List[LotValueHistoryPoint]] = Field(None, description="Flat per-lot VALUE_HISTORY points.")
    return_history: Optional[List[LotReturnHistoryPoint]] = Field(None, description="Flat per-lot RETURN_HISTORY points.")
    income_events: Optional[List[LotIncomeEventSchema]] = Field(
        None,
        description="INCOME_EVENTS payload — asset-linked DIVIDEND/INTEREST allocated to LONG lots, for chart markers.",
    )
    reward_lot_groups: Optional[List[RewardLotGroupSchema]] = Field(
        None,
        description="With LOT_SUMMARY: the REWARD lots of each broker that has two at least, as one row of the Lots table, in the three variants of the «Open | Closed» toggle (by broker, then ALL, OPEN, CLOSED).",
    )
    # CF-5b: the fields marked `exclude=True` stay on the model for the backend and the AI Export; no client reads them, so the answers leave them out.
    economic_allocation_groups: Optional[List[EconomicAllocationGroupSchema]] = Field(
        None,
        description="Inline one-shot economic audit (FEE/TAX/income pooling + allocations). Present with LOT_SUMMARY.",
        exclude=True,
    )
    asset_orphan_income: Optional[SafeDecimal] = Field(default=Decimal("0"), description="Income with no eligible lot, in target_currency; None when an orphan income pool has no rate.", exclude=True)
    asset_orphan_fees: Optional[SafeDecimal] = Field(default=Decimal("0"), description="FEE with no eligible lot, in target_currency; None when an orphan FEE pool has no rate.", exclude=True)
    asset_orphan_taxes: Optional[SafeDecimal] = Field(default=Decimal("0"), description="TAX with no eligible lot, in target_currency; None when an orphan TAX pool has no rate.", exclude=True)


class LotsAnalysisResponse(LotsAnalysisCommon, LotsMethodAnalysis):
    """One matching method's lots analysis, read flat: the common parts and that method's block, each field once.

    Not an API response since project 69 (D11): it is the reading the Python callers keep (AI Export stays FIFO, D7),
    derived from the response with ``LotsAnalysisMethodsResponse.reading``, never built by hand.
    """


class LotsAnalysisMethodsResponse(LotsAnalysisCommon):
    """Response for POST /portfolio/lots/analysis (project 69, D11): the common parts once, then ``methods``, one block
    per matching method asked, in the order asked."""

    methods: Dict[LotMatchingMethod, LotsMethodAnalysis] = Field(..., description="One block per matching method asked, in the order of matching_methods.")

    def reading(self, method: LotMatchingMethod) -> LotsAnalysisResponse:
        """The analysis in ``method`` read flat: the common parts and that method's block (KeyError when not asked)."""
        block = self.methods[method]
        common = {name: getattr(self, name) for name in LotsAnalysisCommon.model_fields if name in self.model_fields_set}
        own = {name: getattr(block, name) for name in LotsMethodAnalysis.model_fields if name in block.model_fields_set}
        return LotsAnalysisResponse(**common, **own)
