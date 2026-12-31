"""Pydantic payload models for the Asset-core `ComponentSpec` builders.

Deliberately independent from the public wire schemas and from
`backend.app.services.ai_export.components.catalog` (the fail-closed foundation
metadata this module implements). Every model here is `extra="forbid"`,
Decimal-safe (via
`backend.app.schemas.common.SafeDecimal`, which always serializes in plain
decimal notation - never scientific notation - see that module) and
JSON-safe, so `backend.app.services.ai_export.components.envelope.
build_envelope` can validate/serialize it deterministically.

Covers the eight non-technical Asset components (workstream E2, "Asset
core" wave): `asset.identity`, `asset.market_snapshot`,
`asset.position_scope`, `asset.provenance`, `asset.positions_by_broker`,
`asset.cost_value_pl`, `asset.performance`, `asset.lot_detail`. The three
technical Asset components (`asset.ohlc_returns`, `asset.indicators`,
`asset.states_events`) belong to the sibling technical-shared wave and are
not defined here.

Money fields fall into two categories:
- `Currency` (code + amount) is used only where the amount's currency can
  differ from `target_currency` at the row level - i.e. the native-currency
  price observation in `asset.market_snapshot`.
- Plain `SafeDecimal` is used everywhere else, because those values come
  straight from `PortfolioHolding`/`AssetPeriodContribution`/
  `LotSummarySchema` (all already expressed in the report/analysis's single
  `target_currency`) - the payload's own `target_currency` field is the one
  and only currency code for every such amount, so wrapping each row value
  in a redundant `Currency` would duplicate that code without adding
  information.
"""

from __future__ import annotations

from datetime import date as Date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import Field

from backend.app.schemas.common import Currency, CurrencyCode, DateRangeModel, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.lots import LotAnalysisStatus
from backend.app.schemas.portfolio.summary import PositionDirection
from backend.app.services.ai_export.components.payloads.lot_methods import MethodPair


class AssetComponentModel(StrictModel):
    """Shared strict-shape base for every Asset-core component payload."""


# =============================================================================
# asset.identity
# =============================================================================


class AssetIdentifiers(AssetComponentModel):
    """Every identifier column recorded for this asset - factual data, never a link-out."""

    isin: str | None = None
    ticker: str | None = None
    cusip: str | None = None
    sedol: str | None = None
    figi: str | None = None
    other: tuple[str, ...] = ()


class AssetIdentityPayload(AssetComponentModel):
    """`asset.identity` payload: point-in-time identity and currency facts.

    Version 2 (plan 68, D5): no classification any more. The description, countries and sectors are voices of the
    asset's profile, exported with their dates by `asset.profile`.
    """

    asset_id: int
    display_name: str
    currency: CurrencyCode
    asset_type: str
    quote_base_quantity: int
    active: bool
    identifiers: AssetIdentifiers


# =============================================================================
# asset.profile
# =============================================================================


#: What a row's ``source`` says (plan 68, D5): without it «legacy» would read like a stale source.
PROFILE_SOURCE_SEMANTICS = "source legacy = the asset's value before the profile existed, copied when the profile was introduced; " "source user = written by hand; any other source = the code of the data source (enricher) that read it."


class AssetProfilePercentageRow(AssetComponentModel):
    """One step of a percentage voice (TER, yields, coupon rate…): ``value_ratio`` is a fraction (0.0022 = 0.22 %)."""

    voice: str
    date: Date
    through: Date
    source: str
    value_ratio: SafeDecimal


class AssetProfileAmountRow(AssetComponentModel):
    """One step of an amount voice (fund size, market cap…), in the currency the source gave."""

    voice: str
    date: Date
    through: Date
    source: str
    amount: SafeDecimal
    currency: str


class AssetProfileValueRow(AssetComponentModel):
    """One step of a number, date, text, choice, country or currency voice, as its stored text.

    A text (the description) is carried through verbatim, even if it contains markup or script-like content: this
    component only describes data, it never renders or executes it.
    """

    voice: str
    date: Date
    through: Date
    source: str
    value: str
    unit: str | None = None


class AssetProfileWeightRow(AssetComponentModel):
    """One key of a map voice (countries, sectors) in one step: its weight, a fraction of 1."""

    voice: str
    date: Date
    through: Date
    source: str
    key: str
    weight: SafeDecimal


class AssetProfileCouponRow(AssetComponentModel):
    """One row of the coupon schedule in one step: the rate (a fraction) from ``from_date`` to ``to_date``."""

    voice: str
    date: Date
    through: Date
    source: str
    from_date: Date
    to_date: Date
    rate_ratio: SafeDecimal


class AssetProfileEmptiedRow(AssetComponentModel):
    """A step whose value was emptied on purpose by the user: distinct from a voice with no rows (absent)."""

    voice: str
    date: Date
    through: Date
    source: str


class AssetProfileThinnedVoice(AssetComponentModel):
    """A voice whose rows were thinned to its first and last step of the window: one that changes at every read (the
    catalogue's ``volatile``) or a map (countries, sectors, refreshed with every holdings report). ``changes_in_window``
    is how many times it changed inside the window (its steps there, minus one)."""

    voice: str
    changes_in_window: int


class AssetProfileFreshnessRow(AssetComponentModel):
    """How fresh «now» is for a voice that changes at every read, when its last step in the window holds «now» (plan 68,
    D1d):
    ``confirmed_on`` the day it was last confirmed (its source last gave it; else the day it was read or written by
    hand), ``stale`` that day is more than 30 days ago («non aggiornato»)."""

    voice: str
    confirmed_on: Date
    stale: bool


class AssetProfilePayload(AssetComponentModel):
    """`asset.profile` payload (plan 68, D5): the asset's profile voices as facts, one row per step in the period.

    Steps hold from ``date`` to ``through`` (both included), never carried back before the first row: a window before
    ``history_starts_on`` has no row. ``no_profile_data`` says the asset has no profile row at all. One table per shape
    of value; a voice the asset has no row of is absent. ``freshness`` (D1d): for the volatile voices whose last step
    holds «now», when it was last confirmed and whether that is stale; none for a window that ends before «now» was read.
    """

    asset_id: int
    no_profile_data: bool
    history_starts_on: Date | None = None
    source_semantics: str = PROFILE_SOURCE_SEMANTICS
    percentages: tuple[AssetProfilePercentageRow, ...] = ()
    amounts: tuple[AssetProfileAmountRow, ...] = ()
    values: tuple[AssetProfileValueRow, ...] = ()
    weights: tuple[AssetProfileWeightRow, ...] = ()
    coupon_schedule: tuple[AssetProfileCouponRow, ...] = ()
    emptied: tuple[AssetProfileEmptiedRow, ...] = ()
    thinned: tuple[AssetProfileThinnedVoice, ...] = ()
    freshness: tuple[AssetProfileFreshnessRow, ...] = ()


# =============================================================================
# asset.market_snapshot
# =============================================================================


class AssetFxConversionDirection(StrEnum):
    """How the observed native price was converted to the target currency."""

    IDENTITY = "identity"  # native currency == target currency, no conversion
    DIRECT = "direct"  # native currency is the alphabetically-first (base) leg
    INVERSE = "inverse"  # native currency is the alphabetically-second (quote) leg


class AssetPriceObservation(AssetComponentModel):
    """One observed daily close, in its native currency, with source provenance."""

    date: Date
    native_price: Currency
    source_plugin_key: str


class AssetFxConversionProvenance(AssetComponentModel):
    """Provenance of the native -> target currency conversion applied to `AssetPriceObservation`."""

    rate_date: Date
    direction: AssetFxConversionDirection
    backward_fill_applied: bool


class AssetMarketSnapshotPayload(AssetComponentModel):
    """`asset.market_snapshot` payload: current observed market price, never WAC/cost-derived.

    `observed`/`converted_price`/`conversion` are all `None` together when no
    priced observation exists at or before `as_of_date` - a valid, empty
    snapshot (e.g. a newly-added asset with no price history yet), never a
    build failure by itself. This is deliberately the *observed* market
    price with FX provenance, never the Portfolio Engine's WAC/cost basis
    masquerading as a market price - see `asset.cost_value_pl` for WAC.
    """

    asset_id: int
    as_of_date: Date
    target_currency: CurrencyCode
    observed: AssetPriceObservation | None = None
    converted_price: Currency | None = None
    conversion: AssetFxConversionProvenance | None = None


# =============================================================================
# asset.position_scope
# =============================================================================


class AssetPositionScopeBroker(AssetComponentModel):
    """One broker currently holding this asset."""

    broker_id: int
    broker_name: str
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    quantity: SafeDecimal


class AssetPortfolioRoleUnavailable(AssetComponentModel):
    """One factual reason a `portfolio_role` numerator/denominator/ratio is `None`.

    Deterministic, machine-stable `field` code plus a human-readable
    `reason`. Present only when the corresponding value could not be
    computed from valued open-position legs - never a stand-in for a
    silent `0` (requirement 2: missing valuation yields an explicit
    unavailable field/reason, not a zero).
    """

    field: str
    reason: str


class AssetPortfolioRoleBasis(AssetComponentModel):
    """Deterministic, purely quantitative portfolio-weight/role basis for this asset.

    Data-backs the `asset.position_review` contract's "FIFO and Portfolio
    Role" section WITHOUT interpreting core/satellite: it exposes only the
    factual denominators/counts an interpreting model needs, never a
    subjective role label.

    Valuation basis (both numerator and denominator): current mark-to-market
    open-position value at `as_of_date`, expressed in `target_currency` (the
    same single currency as every other value in this payload - see the
    module docstring). The portfolio denominator is *gross absolute*: the sum
    of `abs(current_value)` across every accessible open-position leg, so a
    short/negative leg contributes its magnitude (never a partial or negative
    cancellation) - this is what makes `portfolio_weight_ratio` a stable
    concentration weight even with short positions.

    `broker_scope_mode` says where the brokers of the denominator come from
    (78 L10b, version 2): `OWNED_BROKERS`, the request named none, so the
    brokers the user owns, each at the user's share; `REQUESTED_BROKERS`, the
    request named them. Until version 1 it read `WHOLE_ACCESSIBLE_PORTFOLIO`
    or `SCOPED_BROKERS`, and said `SCOPED_BROKERS` for every request.

    Every value is `None`-with-reason (see `unavailable`) rather than a
    silent `0` whenever a contributing leg lacks a valuation, so a partial
    price/FX gap can never masquerade as a real concentration figure.
    """

    target_currency: CurrencyCode
    valuation_basis: Literal["current_market_value"] = "current_market_value"
    denominator_basis: Literal["gross_absolute_open_position_value"] = "gross_absolute_open_position_value"
    broker_scope_mode: Literal["OWNED_BROKERS", "REQUESTED_BROKERS"]
    asset_market_value: SafeDecimal | None = None
    asset_gross_absolute_value: SafeDecimal | None = None
    portfolio_gross_absolute_value: SafeDecimal | None = None
    portfolio_weight_ratio: SafeDecimal | None = None
    position_leg_count: int = 0
    broker_count: int = 0
    unavailable: tuple[AssetPortfolioRoleUnavailable, ...] = ()


class AssetPositionScopePayload(AssetComponentModel):
    """`asset.position_scope` payload: which brokers hold this asset, plus aggregate context.

    Retains one row per broker at every detail level (compact/standard/
    full never truncate this list) in deterministic `broker_id` order. An
    asset with no current holdings in scope is a valid, empty result
    (`brokers=()`, `broker_count=0`), never a build failure.

    `portfolio_role` adds a deterministic, non-interpretive portfolio-weight
    basis (this asset's aggregate value vs the scoped portfolio's gross
    absolute open-position value) for the `asset.position_review` contract -
    see `AssetPortfolioRoleBasis`.
    """

    asset_id: int
    as_of_date: Date
    target_currency: CurrencyCode
    brokers: tuple[AssetPositionScopeBroker, ...] = ()
    total_quantity: SafeDecimal = Decimal("0")
    broker_count: int = 0
    portfolio_role: AssetPortfolioRoleBasis | None = None
    short_positions_semantics: str | None = None


# =============================================================================
# asset.provenance
# =============================================================================


class AssetProviderAssignmentInfo(AssetComponentModel):
    """Factual pricing-provider assignment for this asset, when one exists."""

    provider_code: str
    identifier_type: str
    identifier: str | None = None
    last_fetch_date: Date | None = None


class AssetValuationSourceSemantic(AssetComponentModel):
    """One stable code -> description pair documenting a `valuation_source` value.

    `code`/`description` are static runtime methodology text (not user/
    provider content): they describe what the Portfolio Engine's
    `valuation_source` values mean, never data about a specific asset.
    """

    code: str
    description: str


class AssetProvenancePayload(AssetComponentModel):
    """`asset.provenance` payload: semantics/methodology, independent of the AI Export period."""

    asset_id: int
    provider: AssetProviderAssignmentInfo | None = None
    valuation_source_semantics: tuple[AssetValuationSourceSemantic, ...]
    price_provenance_note: str


# =============================================================================
# asset.positions_by_broker
# =============================================================================


class AssetPositionValuationSource(StrEnum):
    """Mirrors `backend.app.schemas.portfolio.PortfolioHolding.valuation_source`."""

    MARKET_PRICE = "MARKET_PRICE"
    LAST_TRADE_PRICE = "LAST_TRADE_PRICE"
    ESTIMATED_AT_COST = "ESTIMATED_AT_COST"
    MISSING = "MISSING"


class AssetBrokerPosition(AssetComponentModel):
    """One broker's current position in this asset - engine-derived, never recomputed here."""

    broker_id: int
    broker_name: str
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    quantity: SafeDecimal
    valuation_source: AssetPositionValuationSource | None = None
    wac_per_unit: SafeDecimal | None = None
    unit_price: SafeDecimal | None = None  # the price as quoted, per the asset's quote_base_quantity units (EX-B2)
    current_value: SafeDecimal | None = None
    unrealized_gain_loss: SafeDecimal | None = None
    unrealized_gain_loss_percent: SafeDecimal | None = None


class AssetPositionsByBrokerPayload(AssetComponentModel):
    """`asset.positions_by_broker` payload: per-broker position rows for this asset.

    Retains one row per broker at every detail level, same `broker_id`
    universe/order as `asset.position_scope` (both are derived from the
    same memoized `PortfolioReportResponse.summary` resource).
    """

    asset_id: int
    as_of_date: Date
    target_currency: CurrencyCode
    positions: tuple[AssetBrokerPosition, ...] = ()


# =============================================================================
# Shared aggregate-coverage metadata (asset.cost_value_pl, asset.performance)
# =============================================================================


class AssetCoverageOmission(AssetComponentModel):
    """One broker row excluded from an aggregate total, and which required field(s) were missing."""

    broker_id: int
    missing_fields: tuple[str, ...]


class AssetAggregateCoverage(AssetComponentModel):
    """Coverage/completeness metadata for an aggregate total computed over a subset of broker rows.

    Aggregate totals are only ever summed over the "valued" subset - broker
    rows carrying every field required for reconciliation. `is_complete` is
    `True` only when `valued_broker_count == total_broker_count`; otherwise
    the aggregate is a partial figure and must never be presented as a
    complete portfolio total. `omitted` lists exactly which broker(s) were
    excluded from the aggregate and why, never silently dropped.
    """

    total_broker_count: int
    valued_broker_count: int
    omitted: tuple[AssetCoverageOmission, ...] = ()
    is_complete: bool


# =============================================================================
# asset.cost_value_pl
# =============================================================================


class AssetBrokerCostValuePl(AssetComponentModel):
    """One broker's cost/value/P&L breakdown for this asset - engine-derived."""

    broker_id: int
    broker_name: str
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    quantity: SafeDecimal
    wac_per_unit: SafeDecimal | None = None
    cost_basis: SafeDecimal | None = None
    current_value: SafeDecimal | None = None
    unrealized_gain_loss: SafeDecimal | None = None
    unrealized_gain_loss_percent: SafeDecimal | None = None


class AssetCostValuePlPayload(AssetComponentModel):
    """`asset.cost_value_pl` payload: WAC vs current valuation, per broker and aggregated.

    `cost_basis` is the engine's (`PortfolioHolding.cost_basis`, EX-B4), never
    `wac_per_unit * quantity`: 100 over 3 units stays 100; None when the cost is
    incomplete (a missing FX rate, a lot without a cost). Every per-broker row is always
    retained (see `coverage.total_broker_count`); aggregate totals sum only
    the "valued" subset - rows carrying `cost_basis`, `current_value` AND
    `unrealized_gain_loss` (the engine's own `gain_loss`, never recomputed
    as `current_value - cost_basis`, which could silently reconcile
    incoherent subsets) - see `coverage`. When no broker row is fully
    valued, totals are `None` rather than a misleading `0`.
    """

    asset_id: int
    as_of_date: Date
    target_currency: CurrencyCode
    brokers: tuple[AssetBrokerCostValuePl, ...] = ()
    coverage: AssetAggregateCoverage
    total_cost_basis: SafeDecimal | None = None
    total_current_value: SafeDecimal | None = None
    total_unrealized_gain_loss: SafeDecimal | None = None


# =============================================================================
# asset.performance
# =============================================================================


class AssetBrokerPeriodPerformance(AssetComponentModel):
    """One broker's period performance contribution for this asset - engine-derived passthrough."""

    broker_id: int
    broker_name: str
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    start_value: SafeDecimal | None = None
    end_value: SafeDecimal | None = None
    period_pnl: SafeDecimal | None = None
    period_pnl_percent: SafeDecimal | None = None
    period_realized_gain_loss: SafeDecimal | None = None
    period_unrealized_delta: SafeDecimal | None = None
    period_income: SafeDecimal | None = None
    period_fees_taxes: SafeDecimal | None = None
    is_fully_sold: bool = False


class AssetPerformancePayload(AssetComponentModel):
    """`asset.performance` payload: engine period-contribution outputs over the unified scope period.

    Every per-broker row is always retained (see
    `coverage.total_broker_count`). No return formula is recomputed here
    beyond simple aggregation over the "valued" subset - rows carrying
    `start_value`, `end_value` AND `period_pnl` together, so the totals are of
    the same rows (see `coverage`). `total_start_value` keeps its sign.
    `total_period_pnl_percent` is the asset's return over the scope's brokers
    (4 decimals), the one «Global» shows on the Dashboard: on the sum of the bases the
    engine gives the rows (`new_money_base`), the sizes of the brokers' start values
    plus what entered the asset in the period, where a transfer between two of them
    counts nothing. It is never on `total_start_value`, and `None` while
    `coverage.is_complete` is false (a percentage of a part would read as the asset's)
    or one row's base is unknown. When no broker row is fully valued, totals (and the percent)
    are `None` rather than a misleading `0`.
    """

    asset_id: int
    period: DateRangeModel
    target_currency: CurrencyCode
    zero_semantics: str
    brokers: tuple[AssetBrokerPeriodPerformance, ...] = ()
    coverage: AssetAggregateCoverage
    total_start_value: SafeDecimal | None = None
    total_end_value: SafeDecimal | None = None
    total_period_pnl: SafeDecimal | None = None
    total_period_pnl_percent: SafeDecimal | None = None


# =============================================================================
# asset.lot_detail
# =============================================================================


class AssetLotCustodyRow(AssetComponentModel):
    """One current custody slice of a lot's still-open quantity. No transaction/lot identifiers.

    `broker_id` is `None` for in-transit slices (mirrors
    `LotCustodySummarySchema.broker_id`), never omitted/defaulted to a
    sentinel broker.
    """

    broker_id: int | None = None
    custody_type: Literal["BROKER", "IN_TRANSIT"]
    quantity: SafeDecimal


class AssetLotDetailRow(AssetComponentModel):
    """One lot in both matching methods (EX-B1), with a prompt-local audit reference, never a database identifier.

    The fields no method can change appear once (`ASSET_LOT_COMMON_FIELDS`); every other field is a FIFO/LIFO pair.
    An amount that cannot be valued in the target currency (a missing FX rate) is `None` on its side, never zero and
    never the unconverted native amount.
    """

    lot_ref: str
    opening_broker_id: int
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    opening_date: Date
    opening_unit_price: SafeDecimal | None
    original_quantity: SafeDecimal
    original_cost: SafeDecimal | None
    # F6 — market context at lot open: the reference unit price at opening_date
    # (a lot opened by a BUY: its own price; by an ADJUSTMENT: the home's mark on
    # that day — a market quote or a BUY/SELL price, carried forward — else its own
    # price) and the resulting market value of the original quantity at open.
    # Needed by analyses to reason about entry conditions (e.g. recovery value),
    # not only by cost.
    opening_reference_unit_price: SafeDecimal | None = None
    opening_reference_price_source: str | None = None
    opening_market_value: SafeDecimal | None = None
    open_quantity: MethodPair[SafeDecimal]
    realized_quantity: MethodPair[SafeDecimal]
    cumulative_proceeds: MethodPair[SafeDecimal | None]
    realized_pnl: MethodPair[SafeDecimal | None]
    open_value: MethodPair[SafeDecimal | None]
    unrealized_pnl: MethodPair[SafeDecimal | None]
    total_pnl: MethodPair[SafeDecimal | None]
    net_total_pnl: MethodPair[SafeDecimal | None]
    income: MethodPair[SafeDecimal | None]
    allocated_fees: MethodPair[SafeDecimal | None]
    allocated_taxes: MethodPair[SafeDecimal | None]
    value_source: MethodPair[str | None]
    net_metrics_status: MethodPair[str]
    states: MethodPair[tuple[str, ...]]
    closing_date: MethodPair[Date | None]
    current_custody: MethodPair[tuple[AssetLotCustodyRow, ...]]


ASSET_LOT_COMMON_FIELDS: frozenset[str] = frozenset(
    {
        "lot_ref",
        "opening_broker_id",
        "direction",
        "opening_date",
        "opening_unit_price",
        "original_quantity",
        "original_cost",
        "opening_reference_unit_price",
        "opening_reference_price_source",
        "opening_market_value",
    }
)
"""The fields of an `asset.lot_detail` row that no matching method can change: the lot is born the same in both."""


class AssetLotDetailPayload(AssetComponentModel):
    """`asset.lot_detail` payload: open/partial lots, plus lots closed within the period.

    Includes every lot with `open_quantity != 0` (open or partially closed -
    mirrors `FifoEngineResult.get_lot_states()`'s OPEN/PARTIALLY_CLOSED
    semantics, never `closing_date` alone) or with `open_quantity == 0` AND
    an authoritative `closing_date >= period_start`; never a top-N/7+3 style
    truncation, and never a standalone full-FIFO export. `lots=()` is a
    valid, empty result (e.g. an asset with no lots at all in scope), never
    a build failure by itself.

    A lot reported as fully closed (`open_quantity == 0`) but missing its
    authoritative `closing_date` is a data-quality problem, not an open lot:
    it is omitted from `lots` rather than silently treated as open, and
    counted in `omitted_degraded_lot_count` (no lot/transaction identifiers
    are ever exposed, per this component's no-ID contract).

    `unavailable_amount_lot_count` states how many exported lots have an amount
    that cannot be valued in the target currency (a missing FX rate), or whose
    cost is not known (an acquisition recorded without a cost basis). It is
    always present, 0 included: a compact table drops a column that is null in
    every row, so the count is the trace that those amounts are unavailable.

    `lot_reconstruction_status` is the status of the lots analysis (COMPLETE,
    DEGRADED, FAILED), the worst of its matching methods, and `failure_codes`
    the sorted unique codes that failed either. A FAILED reconstruction exports
    no lot: every lot figure of its replay would be wrong (J-12, N81).

    Each lot gives both matching methods, FIFO and LIFO, named in
    `matching_methods` (EX-B1). A lot closed before the period in both methods
    stays out; closed in one method only, it stays in.
    """

    asset_id: int
    period: DateRangeModel
    target_currency: CurrencyCode
    matching_methods: tuple[str, ...]
    cost_allocation_semantics: str
    short_lots_semantics: str | None = None
    lot_reconstruction_status: LotAnalysisStatus
    failure_codes: tuple[str, ...] = ()
    lots: tuple[AssetLotDetailRow, ...] = ()
    # 66 M3 (EX-B3): what the asset recorded when no lot was open to carry it, in each method (`ORPHAN_AMOUNT_FIELDS`);
    # a side is null when its pool has no rate; the whole field is null when the reconstruction FAILED.
    orphan_income: MethodPair[SafeDecimal | None] | None = None
    orphan_fees: MethodPair[SafeDecimal | None] | None = None
    orphan_taxes: MethodPair[SafeDecimal | None] | None = None
    omitted_degraded_lot_count: int = 0
    unavailable_amount_lot_count: int = Field(..., ge=0)


__all__ = [
    "ASSET_LOT_COMMON_FIELDS",
    "AssetAggregateCoverage",
    "AssetBrokerCostValuePl",
    "AssetBrokerPeriodPerformance",
    "AssetBrokerPosition",
    "AssetComponentModel",
    "AssetCostValuePlPayload",
    "AssetCoverageOmission",
    "AssetFxConversionDirection",
    "AssetFxConversionProvenance",
    "AssetIdentifiers",
    "AssetIdentityPayload",
    "AssetLotCustodyRow",
    "AssetLotDetailPayload",
    "AssetLotDetailRow",
    "AssetMarketSnapshotPayload",
    "AssetPerformancePayload",
    "AssetPositionScopeBroker",
    "AssetPositionScopePayload",
    "AssetPositionValuationSource",
    "AssetPositionsByBrokerPayload",
    "AssetPriceObservation",
    "AssetProfileAmountRow",
    "AssetProfileCouponRow",
    "AssetProfileEmptiedRow",
    "AssetProfilePayload",
    "AssetProfilePercentageRow",
    "AssetProfileThinnedVoice",
    "AssetProfileValueRow",
    "AssetProfileWeightRow",
    "AssetProvenancePayload",
    "AssetProviderAssignmentInfo",
    "AssetValuationSourceSemantic",
]
