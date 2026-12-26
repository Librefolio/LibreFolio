"""Shared Portfolio/Broker financial payload models and domain-neutral build helpers.

This module hosts everything the Portfolio (`backend.app.services.ai_export.
components.portfolio_financial`) and Broker (`backend.app.services.ai_export.
components.broker_financial`) component builder modules need in common, so
neither financial formulas nor payload shapes are duplicated between the two
domains:

- Currency-safe, `extra="forbid"` Pydantic row/payload models (reusing
  `backend.app.schemas.common.Currency`/`SafeDecimal` for stable, non-scientific
  JSON output) for every frozen `portfolio.*`/`broker.*` non-technical
  component ID.
- Pure mapping helpers from `PortfolioService`/`LotsAnalysisService` output
  models to the payload rows above - no financial formulas are recomputed
  here, every number is read straight off the already-computed engine output.
- Domain-neutral `BuildContext` resource-loading helpers (`load_portfolio_report`,
  `load_lots_results`) that both domains call with their own
  `PORTFOLIO_REPORT_RESOURCE`/`BROKER_REPORT_RESOURCE` and
  `PORTFOLIO_LOTS_RESULTS_RESOURCE`/`BROKER_LOTS_RESULTS_RESOURCE` keys (see
  `backend.app.services.ai_export.components.resources`), guaranteeing exactly
  one `PortfolioService.get_report` call per request regardless of how many
  components need it.

FIFO lot status/residual-cost-basis classification and transacted-asset discovery
live here with the shared Portfolio/Broker payload mapping. They are plain
bookkeeping helpers around authoritative Lots Analysis output, not a second
financial engine.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import date as Date
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any, cast

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, Broker, BrokerUserAccess, Transaction
from backend.app.schemas.common import Currency, OpenDateRangeModel, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.history import PortfolioHistoryPoint
from backend.app.schemas.portfolio.lots import LotAnalysisType, LotsAnalysisMethodsResponse, LotSummarySchema
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.schemas.portfolio.summary import AllocationItem, AssetPeriodContribution, OtherPeriodEffect, OtherPeriodEffectCode, PortfolioHolding, PositionDirection, UnallocatedContribution
from backend.app.schemas.risk.scope import PortfolioRiskScope
from backend.app.schemas.risk.vocabulary import RiskScopeKind
from backend.app.services.ai_export.components.broker_scope import scope_broker_ids
from backend.app.services.ai_export.components.payloads.lot_methods import (
    LOT_MATCHING_METHODS,
    ORPHAN_AMOUNT_FIELDS,
    MethodPair,
    MoneyPair,
    any_side_none,
    eligible_lot_methods,
    method_readings,
    pair_fields,
    reconstruction_failure_codes,
    reconstruction_status,
)
from backend.app.services.ai_export.components.payloads.short_positions import SHORT_LOTS_SEMANTICS, holds_short
from backend.app.services.ai_export.components.resources import LotsResultsResource
from backend.app.services.ai_export.components.types import BuildScope, DetailLevel, Domain, ResourceKey
from backend.app.services.ai_export.temporal.plan import Bucket, BucketPlan
from backend.app.services.ai_export.temporal.uniform import uniform_calendar_buckets
from backend.app.services.financial_math.fifo.models import LotMatchingMethod
from backend.app.services.financial_math.lots.summary import residual_cost
from backend.app.services.financial_math.returns import base_100_of_return, price_return
from backend.app.services.financial_math.series_steps import points_between
from backend.app.services.financial_math.weights import sum_or_none
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.app.services.portfolio.portfolio_service import PortfolioService

if TYPE_CHECKING:
    from backend.app.services.ai_export.dependencies import BuildContext

# R7 (EX-B3): what the allocation slices are, one sentence for every component that gives them. The Liquidity slice
# is what BC-03 pins: the brokers' cash plus the cash in transit between brokers.
ALLOCATION_DIMENSION_SEMANTICS = "Asset type, sector, and geography are engine allocation slices; the Liquidity slice is the brokers' cash plus the cash in transit between brokers on the snapshot date."

__all__ = [
    "ALLOCATION_DIMENSION_SEMANTICS",
    "AllocationSlice",
    "ContributionRow",
    "EffectRow",
    "FifoAssetSummaryRow",
    "FifoCustodyRow",
    "FifoFailedReconstructionRow",
    "FifoLotRow",
    "PerformanceBucketRow",
    "PositionRow",
    "UnallocatedRow",
    "build_fifo_lot_refs",
    "build_performance_bucket_rows",
    "build_uniform_performance_buckets",
    "count_unavailable_amount_lots",
    "counts_ownership_share",
    "discover_transacted_asset_ids",
    "fifo_scope_totals",
    "has_nonzero_open_lot",
    "load_lots_results",
    "load_portfolio_report",
    "lot_is_eligible",
    "lot_residual_cost_basis",
    "lot_status",
    "map_allocation_slice",
    "map_contribution_row",
    "map_contribution_rows",
    "map_effect_row",
    "map_fifo_lot_row",
    "map_position_row",
    "map_position_rows",
    "map_unallocated_row",
    "performance_path_bucket_count",
    "resolve_accessible_broker_ids",
    "split_failed_reconstructions",
    "summarize_fifo_asset_rows",
    "total_fifo_residual_cost_basis",
]


# =============================================================================
# Currency-safe helpers
# =============================================================================


class _FifoLotStatus(StrEnum):
    OPEN = "open"
    PARTIAL = "partial"
    CLOSED = "closed"


TransactionAssetIdsLoader = Callable[
    [AsyncSession, Sequence[int], Date],
    Awaitable[set[int]],
]


async def default_transaction_asset_ids_loader(
    session: AsyncSession,
    broker_ids: Sequence[int],
    snapshot_as_of: Date,
) -> set[int]:
    """Discover every transacted Asset in scope through ``snapshot_as_of``."""

    if not broker_ids:
        return set()
    result = await session.execute(
        select(Transaction.asset_id)
        .where(
            Transaction.broker_id.in_(sorted(set(broker_ids))),
            Transaction.date <= snapshot_as_of,
            Transaction.asset_id.is_not(None),
        )
        .distinct()
    )
    return {int(asset_id) for asset_id in result.scalars().all() if asset_id is not None}


def _lot_decimal(value: Any) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def lot_status(lot: Any) -> _FifoLotStatus:
    open_quantity = _lot_decimal(getattr(lot, "open_quantity", None))
    realized_quantity = _lot_decimal(getattr(lot, "realized_quantity", None))
    if open_quantity.is_zero():
        return _FifoLotStatus.CLOSED
    if realized_quantity.is_zero():
        return _FifoLotStatus.OPEN
    return _FifoLotStatus.PARTIAL


def lot_residual_cost_basis(lot: Any) -> Decimal | None:
    """Return original cost attributable to the still-open quantity (``financial_math.lots.summary.residual_cost``).

    `None` when the lot is still open and its original cost is unknown (a missing FX rate);
    a closed lot has no residual cost, so it is 0 whatever its cost.
    """

    original_cost = getattr(lot, "original_cost", None)
    return residual_cost(
        _lot_decimal(original_cost) if original_cost is not None else None,
        _lot_decimal(getattr(lot, "open_quantity", None)),
        _lot_decimal(getattr(lot, "original_quantity", None)),
    )


def has_nonzero_open_lot(lots: Sequence[Any]) -> bool:
    return any(not _lot_decimal(getattr(lot, "open_quantity", None)).is_zero() for lot in lots)


def lot_is_eligible(lot: Any, *, cutoff: Date) -> bool:
    """Keep open/partial lots and closed lots inside the requested period."""

    if lot_status(lot) is not _FifoLotStatus.CLOSED:
        return True
    closing_date = getattr(lot, "closing_date", None)
    return closing_date is not None and closing_date >= cutoff


def _currency(currency_code: str, value: Decimal | None) -> Currency | None:
    """Wraps a plain `Decimal`/`SafeDecimal` amount as a `Currency` in `currency_code`, preserving `None`."""
    if value is None:
        return None
    return Currency(code=currency_code, amount=value)


def _currency_required(currency_code: str, value: Decimal) -> Currency:
    return Currency(code=currency_code, amount=value)


# =============================================================================
# Row models
# =============================================================================


class PositionRow(StrictModel):
    """One open holding snapshot at `snapshot_as_of`, currency-safe and self-describing."""

    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    asset_type: str
    broker_id: int | None = None
    broker_name: str | None = None
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    quantity: SafeDecimal
    wac_per_unit: Currency | None = None
    unit_price: Currency | None = None  # the price as quoted, per the asset's quote_base_quantity units (EX-B2)
    current_value: Currency | None = None
    valuation_source: str | None = None
    gain_loss: Currency | None = None
    gain_loss_percent: SafeDecimal | None = None
    allocation_percent: SafeDecimal | None = None
    nav_weight_percent: SafeDecimal | None = None


class AllocationSlice(StrictModel):
    """One allocation category slice (type/sector/geography)."""

    name: str
    #: None for every slice when the slices' sum is zero or negative (MF-C2); the amounts stay.
    percent: SafeDecimal | None
    amount: Currency
    emoji: str | None = None


class ContributionRow(StrictModel):
    """Per-asset period P&L contribution, mirroring `AssetPeriodContribution` currency-safe."""

    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    asset_type: str
    broker_id: int
    broker_name: str
    direction: PositionDirection | None = None  # None on every row of a table without a short (`holds_short`)
    period_unrealized_delta: Currency | None = None
    period_realized_gain_loss: Currency | None = None
    period_income: Currency | None = None
    period_fees_taxes: Currency | None = None
    period_pnl: Currency | None = None
    period_pnl_percent: SafeDecimal | None = None
    start_value: Currency | None = None
    end_value: Currency | None = None
    is_fully_sold: bool = False


class UnallocatedRow(StrictModel):
    """Broker-level fees/income not attributed to a specific asset, mirroring `UnallocatedContribution`."""

    broker_id: int
    broker_name: str
    unallocated_income: Currency | None = None
    unallocated_fees_taxes: Currency | None = None


class EffectRow(StrictModel):
    """Non-position period P&L row, mirroring `OtherPeriodEffect`."""

    description: str
    #: Fixed code of the rows a reader recognizes by it, never by `description` (`fx_on_cash`); None for every other row.
    code: OtherPeriodEffectCode | None = None
    category: str
    period_pnl: Currency
    broker_id: int | None = None
    broker_name: str | None = None


class PerformanceBucketRow(StrictModel):
    """One bucket's internal NAV statistics plus inter-bucket performance.

    `has_data=False` (all other fields `None`) is an explicit, valid outcome for a
    bucket with no daily history points (e.g. a bucket entirely before the first
    transaction) - never fabricated as zero.

    `start_value`/`end_value` are the first/last observations inside the bucket.
    Variation fields use the previous non-empty bucket close, exposed separately
    as `variation_start_*`. The first populated bucket therefore has null
    variation fields unless a deterministic pre-period observation was loaded.
    """

    index: int
    start_date: Date
    end_date: Date
    has_data: bool
    start_value: Currency | None = None
    end_value: Currency | None = None
    min_value: Currency | None = None
    max_value: Currency | None = None
    min_date: Date | None = None
    max_date: Date | None = None
    variation_start_date: Date | None = None
    variation_start_value: Currency | None = None
    net_external_flow: Currency | None = None
    period_pnl: Currency | None = None
    return_percent: SafeDecimal | None = None
    normalized_index_base_100: SafeDecimal | None = None
    return_from_first_ratio: SafeDecimal | None = None
    reconciliation_diff: Currency | None = None


_PERFORMANCE_PATH_BUCKET_COUNTS = {
    DetailLevel.COMPACT: 8,
    DetailLevel.STANDARD: 16,
    DetailLevel.FULL: 30,
}


def performance_path_bucket_count(detail_level: DetailLevel) -> int:
    return _PERFORMANCE_PATH_BUCKET_COUNTS[detail_level]


def build_uniform_performance_buckets(scope: BuildScope) -> tuple[Bucket, ...]:
    return uniform_calendar_buckets(scope.period_start, scope.period_end, performance_path_bucket_count(scope.detail_level))


def build_performance_bucket_rows(
    history: Sequence[PortfolioHistoryPoint],
    bucket_plan: BucketPlan | Sequence[Bucket],
    *,
    currency_code: str,
) -> tuple[PerformanceBucketRow, ...]:
    """Map engine history to flow-aware inter-bucket returns and P&L.

    ``history`` is in steps (D-P4): a point holds from its ``date`` to its ``through``. A bucket reads the steps that touch
    it, clipped to it (``points_between``); every date a row reports is a DAY: the first day a value is reached inside the
    bucket (``max(step.date, bucket.start_date)``, the earliest on a tie) and the last day of the bucket's data for the
    close, never the ``date`` of a step.
    """
    ordered_history = tuple(sorted(history, key=lambda point: point.date))
    previous_close: PortfolioHistoryPoint | None = None
    previous_close_day: Date | None = None
    rows: list[PerformanceBucketRow] = []

    buckets = bucket_plan.buckets if isinstance(bucket_plan, BucketPlan) else tuple(bucket_plan)
    for bucket in buckets:
        bucket_points = points_between(ordered_history, bucket.start_date, bucket.end_date)
        if not bucket_points:
            rows.append(
                PerformanceBucketRow(
                    index=bucket.index,
                    start_date=bucket.start_date,
                    end_date=bucket.end_date,
                    has_data=False,
                )
            )
            continue

        first_point = bucket_points[0]
        end_point = bucket_points[-1]
        # The TWRR counts from the period's opening, 0: the first point of the history already holds its first day's return
        twrr_since_start = Decimal(end_point.twrr) if end_point.twrr is not None else None
        # The first step to reach the lowest and the highest NAV: strict comparisons keep the earliest on a tie.
        min_point = max_point = first_point
        for point in bucket_points[1:]:
            if point.nav_value.amount < min_point.nav_value.amount:
                min_point = point
            if point.nav_value.amount > max_point.nav_value.amount:
                max_point = point

        net_external_flow = None
        period_pnl = None
        return_percent = None
        reconciliation_diff = None
        if previous_close is not None:
            net_external_flow = Currency(
                code=currency_code,
                amount=(end_point.capital_baseline.amount - previous_close.capital_baseline.amount),
            )
            period_pnl = Currency(
                code=currency_code,
                amount=end_point.total_pnl.amount - previous_close.total_pnl.amount,
            )
            reconciliation_diff = Currency(
                code=currency_code,
                amount=(end_point.nav_value.amount - previous_close.nav_value.amount - net_external_flow.amount - period_pnl.amount),
            )
            if previous_close.twrr is not None and end_point.twrr is not None:
                # The return between two cumulative TWRRs is the return between their wealth levels, 1 + TWRR.
                return_percent = price_return(Decimal(1) + Decimal(previous_close.twrr), Decimal(1) + Decimal(end_point.twrr))

        rows.append(
            PerformanceBucketRow(
                index=bucket.index,
                start_date=bucket.start_date,
                end_date=bucket.end_date,
                has_data=True,
                start_value=first_point.nav_value,
                end_value=end_point.nav_value,
                min_value=min_point.nav_value,
                max_value=max_point.nav_value,
                min_date=min_point.date,
                max_date=max_point.date,
                variation_start_date=previous_close_day,
                variation_start_value=(previous_close.nav_value if previous_close is not None else None),
                net_external_flow=net_external_flow,
                period_pnl=period_pnl,
                return_percent=return_percent,
                normalized_index_base_100=base_100_of_return(twrr_since_start),
                return_from_first_ratio=twrr_since_start,
                reconciliation_diff=reconciliation_diff,
            )
        )
        previous_close = end_point
        previous_close_day = end_point.through

    return tuple(rows)


class FifoAssetSummaryRow(StrictModel):
    """Per-asset economic FIFO summary derived from authoritative lot rows, of the lots in one direction.

    The amounts of a short's lots are sizes, never negative, so they never sum with those of the owned ones. A summed amount with an unknown lot part (a missing FX rate) is `None`, never a partial sum.
    """

    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    direction: PositionDirection
    open_lot_count: int
    partial_lot_count: int
    closed_lot_count: int
    has_open_position: bool
    original_quantity: SafeDecimal
    open_quantity: SafeDecimal
    realized_quantity: SafeDecimal
    original_cost: Currency | None
    residual_cost_basis: Currency | None
    cumulative_proceeds: Currency | None
    realized_pnl: Currency | None
    open_value: Currency | None = None
    unrealized_pnl: Currency | None = None
    potential_gain: Currency | None = None
    potential_loss: Currency | None = None
    total_pnl: Currency | None = None
    net_total_pnl: Currency | None = None
    income: Currency | None
    fees: Currency | None
    taxes: Currency | None
    # 66 M3 (EX-B3): what the asset recorded when no lot was open to carry it (`asset_orphan_*` of the method's
    # analysis), in no lot row; null when its pool has no rate. Set from the analysis, never from the lot rows.
    orphan_income: Currency | None = None
    orphan_fees: Currency | None = None
    orphan_taxes: Currency | None = None
    valued_open_lot_count: int = Field(..., ge=0)
    unavailable_open_lot_count: int = Field(..., ge=0)
    value_coverage_status: str
    net_metrics_status: str
    broker_ids: list[int] = Field(default_factory=list)
    custody_types: list[str] = Field(default_factory=list)
    states: list[str] = Field(default_factory=list)
    has_in_transit_custody: bool = False


class FifoFailedReconstructionRow(StrictModel):
    """An Asset whose lot reconstruction FAILED (J-12, N81): its identity and failure codes, never a figure.

    The replay hit a quantitative failure, so every lot figure of the Asset would be wrong: it has no summary row and
    no lot row, and its part of the scope totals is unknown. `failure_codes`: the sorted unique codes that failed it.
    """

    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    failure_codes: list[str] = Field(default_factory=list)


class FifoCustodyRow(StrictModel):
    """Current broker or in-transit custody slice for a public FIFO lot."""

    broker_id: int | None = None
    custody_type: str
    quantity: SafeDecimal


class FifoLotRow(StrictModel):
    """One FIFO lot row with a prompt-local audit reference, never a database ID.

    An amount that cannot be valued in the target currency (a missing FX rate) is `None`,
    never zero and never the unconverted native amount.
    """

    lot_ref: str = Field(..., pattern=r"^L[1-9]\d*$")
    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    opening_broker_id: int
    direction: str
    status: str
    opening_date: Date
    closing_date: Date | None = None
    opening_unit_price: Currency | None
    original_quantity: SafeDecimal
    open_quantity: SafeDecimal
    realized_quantity: SafeDecimal
    original_cost: Currency | None
    residual_cost_basis: Currency | None
    cumulative_proceeds: Currency | None
    open_value: Currency | None = None
    realized_pnl: Currency | None
    unrealized_pnl: Currency | None = None
    total_pnl: Currency | None = None
    net_total_pnl: Currency | None = None
    income: Currency | None
    fees: Currency | None
    taxes: Currency | None
    value_source: str | None = None
    net_metrics_status: str
    states: list[str] = Field(default_factory=list)
    current_custody: list[FifoCustodyRow] = Field(default_factory=list)


class PairedFifoLotRow(StrictModel):
    """One public lot row in both matching methods (EX-B1): the lot's reading in each method (`FifoLotRow`), paired.

    The fields no method can change appear once (`LOT_COMMON_FIELDS`); every other field is a FIFO/LIFO pair, an
    amount a `MoneyPair` whose side is `None` when that method cannot value it (a missing FX rate). The row carries a
    prompt-local audit reference, never a database ID.
    """

    lot_ref: str = Field(..., pattern=r"^L[1-9]\d*$")
    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    opening_broker_id: int
    direction: str
    opening_date: Date
    opening_unit_price: Currency | None
    original_quantity: SafeDecimal
    original_cost: Currency | None
    status: MethodPair[str]
    closing_date: MethodPair[Date | None]
    open_quantity: MethodPair[SafeDecimal]
    realized_quantity: MethodPair[SafeDecimal]
    residual_cost_basis: MoneyPair
    cumulative_proceeds: MoneyPair
    open_value: MoneyPair
    realized_pnl: MoneyPair
    unrealized_pnl: MoneyPair
    total_pnl: MoneyPair
    net_total_pnl: MoneyPair
    income: MoneyPair
    fees: MoneyPair
    taxes: MoneyPair
    value_source: MethodPair[str | None]
    net_metrics_status: MethodPair[str]
    states: MethodPair[list[str]]
    current_custody: MethodPair[list[FifoCustodyRow]]


LOT_COMMON_FIELDS: frozenset[str] = frozenset({"lot_ref", "asset_id", "asset_name", "asset_ticker", "opening_broker_id", "direction", "opening_date", "opening_unit_price", "original_quantity", "original_cost"})
"""The fields of a lot row that no matching method can change: the lot is born the same in both (EX-B1)."""


class PairedFifoAssetSummaryRow(StrictModel):
    """One Asset's lot summary in both matching methods (EX-B1), one row for each direction of its lots: its summary in
    each method (`FifoAssetSummaryRow`), paired. The original quantity and cost are the same lots' in both methods, so they appear once."""

    asset_id: int
    asset_name: str
    asset_ticker: str | None = None
    direction: PositionDirection | None = None  # None on every row of a table without a short lot (`holds_short`)
    original_quantity: SafeDecimal
    original_cost: Currency | None
    open_lot_count: MethodPair[int]
    partial_lot_count: MethodPair[int]
    closed_lot_count: MethodPair[int]
    has_open_position: MethodPair[bool]
    open_quantity: MethodPair[SafeDecimal]
    realized_quantity: MethodPair[SafeDecimal]
    residual_cost_basis: MoneyPair
    cumulative_proceeds: MoneyPair
    realized_pnl: MoneyPair
    open_value: MoneyPair
    unrealized_pnl: MoneyPair
    potential_gain: MoneyPair
    potential_loss: MoneyPair
    total_pnl: MoneyPair
    net_total_pnl: MoneyPair
    income: MoneyPair
    fees: MoneyPair
    taxes: MoneyPair
    orphan_income: MoneyPair
    orphan_fees: MoneyPair
    orphan_taxes: MoneyPair
    valued_open_lot_count: MethodPair[int]
    unavailable_open_lot_count: MethodPair[int]
    value_coverage_status: MethodPair[str]
    net_metrics_status: MethodPair[str]
    broker_ids: MethodPair[list[int]]
    custody_types: MethodPair[list[str]]
    states: MethodPair[list[str]]
    has_in_transit_custody: MethodPair[bool]


_SUMMARY_COMMON_FIELDS: frozenset[str] = frozenset({"asset_id", "asset_name", "asset_ticker", "direction", "original_quantity", "original_cost"})
_SUMMARY_MONEY_FIELDS: frozenset[str] = frozenset({"residual_cost_basis", "cumulative_proceeds", "realized_pnl", "open_value", "unrealized_pnl", "potential_gain", "potential_loss", "total_pnl", "net_total_pnl", "income", "fees", "taxes", "orphan_income", "orphan_fees", "orphan_taxes"})


_FIFO_ROW_CURRENCY_FIELDS: tuple[str, ...] = (
    "opening_unit_price",
    "original_cost",
    "residual_cost_basis",
    "cumulative_proceeds",
    "open_value",
    "realized_pnl",
    "unrealized_pnl",
    "total_pnl",
    "net_total_pnl",
    "income",
    "fees",
    "taxes",
)


def _fifo_rows_currency(rows: Sequence[FifoLotRow]) -> str | None:
    """The one currency of the rows' known amounts; `None` when every amount is unknown.

    Every known amount names it: a lot can have all of its cost figures unknown and still a
    known market value.
    """

    currency_codes = {value.code for row in rows for field_name in _FIFO_ROW_CURRENCY_FIELDS if (value := getattr(row, field_name)) is not None}
    if len(currency_codes) > 1:
        raise ValueError("FIFO Asset summary rows must use one target currency")
    return next(iter(currency_codes), None)


def _fifo_value_coverage_status(open_rows: Sequence[FifoLotRow], valued_open_rows: Sequence[FifoLotRow]) -> str:
    if not open_rows:
        return "not_applicable"
    if not valued_open_rows:
        return "unavailable"
    if len(valued_open_rows) == len(open_rows):
        return "complete"
    return "partial"


def _sum_complete_amounts(values: Sequence[Currency | None], currency_code: str | None) -> Currency | None:
    """The sum, or `None` as soon as one part is unknown: a partial sum would read as the total."""

    total = sum_or_none(None if value is None else value.amount for value in values)
    return None if total is None else Currency(code=cast(str, currency_code), amount=total)


def summarize_fifo_asset_rows(rows: Sequence[FifoLotRow]) -> FifoAssetSummaryRow:
    """Aggregate one Asset's public lot rows in one direction without re-deriving lot economics.

    The cost, proceeds, realized, income/fee/tax, total and net totals are `None` as soon as one lot's
    part is unknown (a missing FX rate, or no market value). Market-value totals (open value, unrealized
    P&L, potential gain and loss) sum the same lots — the valued open lots, whose value and unrealized P&L
    are both known (v3, T-B8) — with their coverage stated in `value_coverage_status` and the
    valued/unavailable open lot counts.
    """

    rows = tuple(rows)
    if not rows:
        raise ValueError("FIFO Asset summary requires at least one lot row")
    asset_ids = {row.asset_id for row in rows}
    if len(asset_ids) != 1:
        raise ValueError("FIFO Asset summary rows must belong to one asset")
    if len({row.direction for row in rows}) != 1:
        raise ValueError("FIFO Asset summary rows must have one direction")
    currency_code = _fifo_rows_currency(rows)
    open_rows = tuple(row for row in rows if row.open_quantity != 0)
    valued_open_rows = tuple(row for row in open_rows if row.open_value is not None and row.unrealized_pnl is not None)
    value_coverage_status = _fifo_value_coverage_status(open_rows, valued_open_rows)

    def _sum_complete(field_name: str) -> Currency | None:
        return _sum_complete_amounts([getattr(row, field_name) for row in rows], currency_code)

    def _sum_valued(amounts: Sequence[Currency | None]) -> Currency | None:
        # Over the valued open lots, every part known (their coverage is stated apart): None when no lot is valued
        return _sum_complete_amounts(amounts, currency_code) if amounts else None

    def _sum_optional(field_name: str, selected_rows: Sequence[FifoLotRow] = rows) -> Currency | None:
        return _sum_valued([getattr(row, field_name) for row in selected_rows])

    unrealized_amounts = [row.unrealized_pnl for row in valued_open_rows if row.unrealized_pnl is not None]
    potential_gain = _sum_valued([Currency(code=amount.code, amount=max(amount.amount, Decimal("0"))) for amount in unrealized_amounts])
    potential_loss = _sum_valued([Currency(code=amount.code, amount=max(-amount.amount, Decimal("0"))) for amount in unrealized_amounts])
    net_statuses = {row.net_metrics_status for row in rows}
    net_metrics_status = next(iter(net_statuses)) if len(net_statuses) == 1 else "PARTIAL"
    broker_ids = {
        broker_id
        for row in rows
        for broker_id in (
            row.opening_broker_id,
            *(custody.broker_id for custody in row.current_custody if custody.broker_id is not None),
        )
    }
    custody_types = {custody.custody_type for row in rows for custody in row.current_custody}
    first = rows[0]
    return FifoAssetSummaryRow(
        asset_id=first.asset_id,
        asset_name=first.asset_name,
        asset_ticker=first.asset_ticker,
        direction=cast(PositionDirection, first.direction),
        open_lot_count=sum(row.status == "OPEN" for row in rows),
        partial_lot_count=sum(row.status == "PARTIAL" for row in rows),
        closed_lot_count=sum(row.status == "CLOSED" for row in rows),
        has_open_position=bool(open_rows),
        original_quantity=sum((row.original_quantity for row in rows), Decimal("0")),
        open_quantity=sum((row.open_quantity for row in rows), Decimal("0")),
        realized_quantity=sum((row.realized_quantity for row in rows), Decimal("0")),
        original_cost=_sum_complete("original_cost"),
        residual_cost_basis=_sum_complete("residual_cost_basis"),
        cumulative_proceeds=_sum_complete("cumulative_proceeds"),
        realized_pnl=_sum_complete("realized_pnl"),
        open_value=_sum_optional("open_value", valued_open_rows),
        unrealized_pnl=_sum_optional("unrealized_pnl", valued_open_rows),
        potential_gain=potential_gain,
        potential_loss=potential_loss,
        total_pnl=_sum_complete("total_pnl"),
        net_total_pnl=_sum_complete("net_total_pnl"),
        income=_sum_complete("income"),
        fees=_sum_complete("fees"),
        taxes=_sum_complete("taxes"),
        valued_open_lot_count=len(valued_open_rows),
        unavailable_open_lot_count=len(open_rows) - len(valued_open_rows),
        value_coverage_status=value_coverage_status,
        net_metrics_status=net_metrics_status,
        broker_ids=sorted(broker_ids),
        custody_types=sorted(custody_types),
        states=sorted({state for row in rows for state in row.states}),
        has_in_transit_custody="IN_TRANSIT" in custody_types,
    )


# The lot amounts a missing FX rate leaves unknown (B3b), and those of a lot whose cost is not known (EX-L1: its cost,
# unit cost, residual cost and realized P&L are null). Amounts already optional before them
# (market value and P&L) have their own coverage and are not counted.
_FIFO_LOT_CONVERTED_AMOUNTS: tuple[str, ...] = (
    "opening_unit_price",
    "original_cost",
    "residual_cost_basis",
    "cumulative_proceeds",
    "realized_pnl",
    "income",
    "fees",
    "taxes",
)


def count_unavailable_amount_lots(rows: Sequence[PairedFifoLotRow]) -> int:
    """Lots with at least one amount that cannot be valued in the target currency (a missing FX rate), or whose cost is not
    known (EX-L1), in either method. A lot only without a market price is not counted: its coverage is stated elsewhere."""

    return sum(1 for row in rows if any_side_none([getattr(row, field_name) for field_name in _FIFO_LOT_CONVERTED_AMOUNTS]))


def total_fifo_residual_cost_basis(rows: Sequence[FifoAssetSummaryRow], currency_code: str) -> Currency | None:
    """Total residual cost basis across Asset rows: `None` as soon as one Asset's part is unknown.

    What the open shorts brought in is taken off, as in the engine's `open_cost_basis`: a short row gives it as a size.
    """

    signed = [row.residual_cost_basis if row.direction == "LONG" or row.residual_cost_basis is None else Currency(code=row.residual_cost_basis.code, amount=-row.residual_cost_basis.amount) for row in rows]
    return _sum_complete_amounts(signed, currency_code)


def fifo_scope_totals(rows: Sequence[FifoAssetSummaryRow], currency_code: str, *, failed_asset_count: int) -> dict[str, Any]:
    """The four scope totals of a FIFO summary, over its Asset rows.

    An Asset whose lot reconstruction FAILED is an unknown part of the scope, so every total is `None`, never a sum of
    the reliable Assets alone (J-12, N81).
    """

    if failed_asset_count:
        return dict.fromkeys(("total_open_lots", "total_partial_lots", "total_closed_lots", "total_residual_cost_basis"))
    return {
        "total_open_lots": sum(row.open_lot_count for row in rows),
        "total_partial_lots": sum(row.partial_lot_count for row in rows),
        "total_closed_lots": sum(row.closed_lot_count for row in rows),
        "total_residual_cost_basis": total_fifo_residual_cost_basis(rows, currency_code),
    }


def paired_fifo_scope_totals(rows_by_method: Mapping[LotMatchingMethod, Sequence[FifoAssetSummaryRow]], currency_code: str, *, failed_asset_count: int) -> dict[str, Any]:
    """The four scope totals of a lot summary (`fifo_scope_totals`) in both matching methods, as pairs (EX-B1); every
    total `None` while an Asset's reconstruction FAILED."""

    if failed_asset_count:
        return dict.fromkeys(("total_open_lots", "total_partial_lots", "total_closed_lots", "total_residual_cost_basis"))
    totals = {method: fifo_scope_totals(rows_by_method[method], currency_code, failed_asset_count=0) for method in LOT_MATCHING_METHODS}
    return pair_fields(totals, common=(), money=("total_residual_cost_basis",), currency_code=currency_code)


def asset_orphan_amounts(reading: Any, currency_code: str) -> dict[str, Currency | None]:
    """66 M3: one method's orphan amounts of an Asset (`ORPHAN_AMOUNT_FIELDS`), in `currency_code`; null when unknown."""

    return {public: _currency(currency_code, getattr(reading, source)) for public, source in ORPHAN_AMOUNT_FIELDS.items()}


def pair_fifo_asset_summaries(rows_by_method: Mapping[LotMatchingMethod, FifoAssetSummaryRow], currency_code: str) -> PairedFifoAssetSummaryRow:
    """One Asset's summary in both matching methods, from its summary in each (`summarize_fifo_asset_rows`)."""

    readings = {method: dict(rows_by_method[method]) for method in LOT_MATCHING_METHODS}
    return PairedFifoAssetSummaryRow.model_validate(pair_fields(readings, common=_SUMMARY_COMMON_FIELDS, money=_SUMMARY_MONEY_FIELDS, currency_code=currency_code))


def pair_fifo_lot_rows(rows_by_method: Mapping[LotMatchingMethod, FifoLotRow], currency_code: str) -> PairedFifoLotRow:
    """One lot in both matching methods, from its row in each (`map_fifo_lot_row`)."""

    readings = {method: dict(rows_by_method[method]) for method in LOT_MATCHING_METHODS}
    money = set(_FIFO_ROW_CURRENCY_FIELDS) - LOT_COMMON_FIELDS
    return PairedFifoLotRow.model_validate(pair_fields(readings, common=LOT_COMMON_FIELDS, money=money, currency_code=currency_code))


class MethodLotRows(StrictModel):
    """One exported lot, read in each matching method (`map_fifo_lot_row`); `lot_id` orders it, never exported."""

    lot_id: int
    rows: dict[LotMatchingMethod, FifoLotRow]


def map_method_lot_rows(
    lots_resource: LotsResultsResource,
    asset_ids: Sequence[int],
    assets_meta: Mapping[int, Any],
    *,
    cutoff: Date,
    currency_code: str,
) -> dict[int, list[MethodLotRows]]:
    """The exported lots of each Asset in `asset_ids`, each read in every matching method (EX-B1).

    A lot is exported when it is eligible (`lot_is_eligible`) in at least one method: closed before `cutoff` in both,
    it stays out. Its L# reference is one, common to both methods (`build_fifo_lot_refs`).
    """

    eligible = {asset_id: eligible_lot_methods(method_readings(lots_resource.by_asset_id[asset_id]), lambda lot: lot_is_eligible(lot, cutoff=cutoff)) for asset_id in asset_ids}
    lot_refs = build_fifo_lot_refs({asset_id: [lot[LOT_MATCHING_METHODS[0]] for lot in lots] for asset_id, lots in eligible.items()})
    rows: dict[int, list[MethodLotRows]] = {}
    for asset_id in asset_ids:
        asset = assets_meta.get(asset_id)
        asset_name = str(getattr(asset, "display_name", None) or f"Asset {asset_id}")
        asset_ticker = getattr(asset, "identifier_ticker", None)
        rows[asset_id] = [
            MethodLotRows(
                lot_id=lot[LOT_MATCHING_METHODS[0]].lot_id,
                rows={
                    method: map_fifo_lot_row(
                        lot[method],
                        lot_ref=lot_refs[lot[method].lot_id],
                        asset_id=asset_id,
                        currency_code=currency_code,
                        asset_name=asset_name,
                        asset_ticker=asset_ticker,
                    )
                    for method in LOT_MATCHING_METHODS
                },
            )
            for lot in eligible[asset_id]
        ]
    return rows


class LotTables(StrictModel):
    """The lot tables of a Portfolio or Broker export in both matching methods (EX-B1): the lots, sorted; one summary row
    per Asset and direction with exported lots; the scope totals; the Assets whose lot reconstruction FAILED (J-12)."""

    lots: list[PairedFifoLotRow]
    assets: list[PairedFifoAssetSummaryRow]
    scope_totals: dict[str, Any]
    failed_rows: list[FifoFailedReconstructionRow]

    @property
    def asset_count(self) -> int:
        """The Assets with exported lots: one with lots in both directions has two rows and counts once."""
        return len({row.asset_id for row in self.assets})

    @property
    def short_lots_semantics(self) -> str | None:
        """The text on short lots, when the export holds one."""
        return SHORT_LOTS_SEMANTICS if holds_short(self.lots) else None


def _direction_summaries(lots: Sequence[MethodLotRows], readings: Mapping[LotMatchingMethod, Any], currency_code: str) -> list[dict[LotMatchingMethod, FifoAssetSummaryRow]]:
    """One Asset's summaries in each method, one for each direction of its lots, the owned ones first.

    What the Asset recorded when no lot was open to carry it (`orphan_*`) belongs to no direction: it is on the first
    row, and the other says zero, never null, which would mean «not known».
    """

    summaries: list[dict[LotMatchingMethod, FifoAssetSummaryRow]] = []
    none_here = {public: Currency(code=currency_code, amount=Decimal("0")) for public in ORPHAN_AMOUNT_FIELDS}
    for direction in ("LONG", "SHORT"):
        # The same in both methods: a lot is opened by the same movement (`LOT_COMMON_FIELDS`).
        rows = [lot.rows for lot in lots if lot.rows[LOT_MATCHING_METHODS[0]].direction == direction]
        if rows:
            summaries.append({method: summarize_fifo_asset_rows([row[method] for row in rows]).model_copy(update=none_here if summaries else asset_orphan_amounts(readings[method], currency_code)) for method in LOT_MATCHING_METHODS})
    return summaries


def build_lot_tables(lots_resource: LotsResultsResource, assets_meta: Mapping[int, Any], *, cutoff: Date, currency_code: str) -> LotTables:
    """Every lot table a Portfolio or Broker export gives, from its lots read in both methods: each lot and each Asset
    summary mapped per method first (`map_fifo_lot_row`, `summarize_fifo_asset_rows`), then paired."""

    asset_ids, failed_rows = split_failed_reconstructions(lots_resource, assets_meta)
    method_rows = map_method_lot_rows(lots_resource, asset_ids, assets_meta, cutoff=cutoff, currency_code=currency_code)
    lot_pairs = [(lot.lot_id, pair_fifo_lot_rows(lot.rows, currency_code)) for asset_id in asset_ids for lot in method_rows[asset_id]]
    summaries_by_method: dict[LotMatchingMethod, list[FifoAssetSummaryRow]] = {method: [] for method in LOT_MATCHING_METHODS}
    assets: list[PairedFifoAssetSummaryRow] = []
    for asset_id in asset_ids:
        lots = method_rows[asset_id]
        if not lots:
            continue
        readings = method_readings(lots_resource.by_asset_id[asset_id])
        for per_method in _direction_summaries(lots, readings, currency_code):
            for method, summary in per_method.items():
                summaries_by_method[method].append(summary)
            assets.append(pair_fifo_asset_summaries(per_method, currency_code))
    if not holds_short(assets):
        assets = [row.model_copy(update={"direction": None}) for row in assets]
    return LotTables(
        lots=sort_fifo_lots(lot_pairs),
        assets=assets,
        scope_totals=paired_fifo_scope_totals(summaries_by_method, currency_code, failed_asset_count=len(failed_rows)),
        failed_rows=failed_rows,
    )


def split_failed_reconstructions(lots_resource: LotsResultsResource, assets_meta: Mapping[int, Any]) -> tuple[list[int], list[FifoFailedReconstructionRow]]:
    """The Assets whose lots can be exported, sorted, and one row for each Asset whose lot reconstruction FAILED.

    An Asset fails when either matching method FAILED, or when the two do not return the same lots (EX-B1): its codes
    are those of both methods (`reconstruction_failure_codes`)."""

    exportable: list[int] = []
    failed: list[FifoFailedReconstructionRow] = []
    for asset_id in sorted(lots_resource.by_asset_id):
        readings = method_readings(lots_resource.by_asset_id[asset_id])
        if reconstruction_status(readings) != "FAILED":
            exportable.append(asset_id)
            continue
        asset = assets_meta.get(asset_id)
        failed.append(
            FifoFailedReconstructionRow(
                asset_id=asset_id,
                asset_name=str(getattr(asset, "display_name", None) or f"Asset {asset_id}"),
                asset_ticker=getattr(asset, "identifier_ticker", None),
                failure_codes=reconstruction_failure_codes(readings),
            )
        )
    return exportable, failed


# =============================================================================
# Pure mapping helpers (no I/O, no recomputed formulas)
# =============================================================================


def map_position_row(
    holding: PortfolioHolding,
    *,
    currency_code: str,
    with_direction: bool = False,
) -> PositionRow:
    # EX-B2 (DEC-3): the price as quoted, per quote_base_quantity units (a bond 98.70 per 100, never its value per
    # unit 0.987), as the engine marked it. A holding valued at cost has no price (J-17).
    unit_price = holding.current_price if holding.valuation_source != "ESTIMATED_AT_COST" else None
    return PositionRow(
        asset_id=holding.asset_id,
        asset_name=holding.asset_name,
        asset_ticker=holding.asset_ticker,
        asset_type=holding.asset_type,
        broker_id=holding.broker_id,
        broker_name=holding.broker_name,
        direction=holding.direction if with_direction else None,
        quantity=holding.quantity,
        wac_per_unit=_currency(currency_code, holding.wac_per_unit),
        unit_price=_currency(currency_code, unit_price),
        current_value=_currency(currency_code, holding.current_value),
        valuation_source=holding.valuation_source,
        gain_loss=_currency(currency_code, holding.gain_loss),
        gain_loss_percent=holding.gain_loss_percent,
        allocation_percent=holding.allocation_percent,
        nav_weight_percent=holding.nav_weight_percent,
    )


def map_position_rows(holdings: Sequence[PortfolioHolding], *, currency_code: str) -> list[PositionRow]:
    """The table of the positions, sorted, each with its direction when one is short."""
    with_direction = holds_short(holdings)
    return sort_positions([map_position_row(holding, currency_code=currency_code, with_direction=with_direction) for holding in holdings])


def sort_positions(rows: Sequence[PositionRow]) -> list[PositionRow]:
    """Deterministic order independent of upstream ordering: (broker_id, asset_id)."""
    return sorted(rows, key=lambda row: (row.broker_id if row.broker_id is not None else -1, row.asset_id))


def map_allocation_slice(item: AllocationItem, *, currency_code: str) -> AllocationSlice:
    return AllocationSlice(name=item.name, percent=item.value, amount=_currency_required(currency_code, item.amount), emoji=item.emoji)


def map_contribution_row(item: AssetPeriodContribution, *, currency_code: str, with_direction: bool = False) -> ContributionRow:
    return ContributionRow(
        asset_id=item.asset_id,
        asset_name=item.asset_name,
        asset_ticker=item.asset_ticker,
        asset_type=item.asset_type,
        broker_id=item.broker_id,
        broker_name=item.broker_name,
        direction=item.direction if with_direction else None,
        period_unrealized_delta=_currency(currency_code, item.period_unrealized_delta),
        period_realized_gain_loss=_currency(currency_code, item.period_realized_gain_loss),
        period_income=_currency(currency_code, item.period_income),
        period_fees_taxes=_currency(currency_code, item.period_fees_taxes),
        period_pnl=_currency(currency_code, item.period_pnl),
        period_pnl_percent=item.period_pnl_percent,
        start_value=_currency(currency_code, item.start_value),
        end_value=_currency(currency_code, item.end_value),
        is_fully_sold=item.is_fully_sold,
    )


def map_contribution_rows(items: Sequence[AssetPeriodContribution], *, currency_code: str) -> list[ContributionRow]:
    """The table of the period rows, sorted, each with its direction when one is short."""
    with_direction = holds_short(items)
    return sort_contributions([map_contribution_row(item, currency_code=currency_code, with_direction=with_direction) for item in items])


def sort_contributions(rows: Sequence[ContributionRow]) -> list[ContributionRow]:
    return sorted(rows, key=lambda row: (row.broker_id, row.asset_id))


def map_unallocated_row(item: UnallocatedContribution, *, currency_code: str) -> UnallocatedRow:
    return UnallocatedRow(
        broker_id=item.broker_id,
        broker_name=item.broker_name,
        unallocated_income=_currency(currency_code, item.unallocated_income),
        unallocated_fees_taxes=_currency(currency_code, item.unallocated_fees_taxes),
    )


def sort_unallocated(rows: Sequence[UnallocatedRow]) -> list[UnallocatedRow]:
    return sorted(rows, key=lambda row: row.broker_id)


def map_effect_row(item: OtherPeriodEffect, *, currency_code: str) -> EffectRow:
    return EffectRow(
        description=item.description,
        code=item.code,
        category=item.category,
        period_pnl=_currency_required(currency_code, item.period_pnl),
        broker_id=item.broker_id,
        broker_name=item.broker_name,
    )


def sort_effects(rows: Sequence[EffectRow]) -> list[EffectRow]:
    return sorted(rows, key=lambda row: (row.broker_id if row.broker_id is not None else -1, row.category, row.description))


def map_fifo_lot_row(
    lot: LotSummarySchema,
    *,
    lot_ref: str,
    asset_id: int,
    currency_code: str,
    asset_name: str,
    asset_ticker: str | None,
) -> FifoLotRow:
    """Maps one authoritative lot to a public row without database identifiers."""
    status = lot_status(lot)
    residual_cost_basis = lot_residual_cost_basis(lot)
    closing_date = lot.closing_date if status.value == "closed" else None
    return FifoLotRow(
        lot_ref=lot_ref,
        asset_id=asset_id,
        asset_name=asset_name,
        asset_ticker=asset_ticker,
        opening_broker_id=lot.opening_broker_id,
        direction=str(lot.direction),
        status=status.value.upper(),
        opening_date=lot.opening_date,
        closing_date=closing_date,
        opening_unit_price=_currency(currency_code, lot.opening_unit_price),
        original_quantity=lot.original_quantity,
        open_quantity=lot.open_quantity,
        realized_quantity=lot.realized_quantity,
        original_cost=_currency(currency_code, lot.original_cost),
        residual_cost_basis=_currency(currency_code, residual_cost_basis),
        cumulative_proceeds=_currency(currency_code, lot.cumulative_proceeds),
        open_value=_currency(currency_code, lot.open_value),
        realized_pnl=_currency(currency_code, lot.realized_pnl),
        unrealized_pnl=_currency(currency_code, lot.market_pnl),
        total_pnl=_currency(currency_code, lot.total_pnl),
        net_total_pnl=_currency(currency_code, lot.net_total_pnl),
        income=_currency(currency_code, lot.asset_income),
        fees=_currency(currency_code, lot.allocated_fees),
        taxes=_currency(currency_code, lot.allocated_taxes),
        value_source=lot.value_source,
        net_metrics_status=lot.net_metrics_status,
        states=list(lot.states),
        current_custody=[
            FifoCustodyRow(
                broker_id=custody.broker_id,
                custody_type=str(custody.custody_type),
                quantity=custody.quantity,
            )
            for custody in sorted(
                lot.current_custody,
                key=lambda custody: (
                    str(custody.custody_type),
                    custody.broker_id if custody.broker_id is not None else -1,
                    custody.quantity,
                ),
            )
        ],
    )


def build_fifo_lot_refs(
    lots_by_asset: Mapping[int, Sequence[LotSummarySchema]],
) -> dict[int, str]:
    """Assign deterministic prompt-local L# references in public lot order."""
    ordered = sorted(
        ((asset_id, lot.opening_date, lot.lot_id) for asset_id, lots in lots_by_asset.items() for lot in lots),
        key=lambda item: item,
    )
    lot_ids = [lot_id for _asset_id, _opening_date, lot_id in ordered]
    if len(lot_ids) != len(set(lot_ids)):
        raise ValueError("FIFO lot IDs must be unique before public lot_ref assignment")
    return {
        lot_id: f"L{index}"
        for index, (_asset_id, _opening_date, lot_id) in enumerate(
            ordered,
            start=1,
        )
    }


def sort_fifo_lots(rows: Sequence[tuple[int, PairedFifoLotRow]]) -> list[PairedFifoLotRow]:
    """Sort `(lot_id, row)` pairs by `(asset_id, opening_date, lot_id)`.

    `lot_id` remains an internal tie-breaker only; returned rows expose `lot_ref`.
    """
    ordered = sorted(rows, key=lambda pair: (pair[1].asset_id, pair[1].opening_date, pair[0]))
    return [row for _lot_id, row in ordered]


# =============================================================================
# Domain-neutral BuildContext resource-loading helpers
# =============================================================================


async def resolve_accessible_broker_ids(session: AsyncSession, user_id: int) -> list[int]:
    """Every broker_id `user_id` has any access role on, sorted ascending.

    The permission check of `portfolio.income_timeline`, which intersects the scope with it. Never a stand-in for an
    empty scope: since 78 L10b an empty scope holds no broker (`broker_scope.scope_broker_ids`).
    """
    result = await session.execute(select(BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id))
    return sorted({int(broker_id) for broker_id in result.scalars().all()})


def export_risk_scope(scope: BuildScope) -> PortfolioRiskScope:
    """The Risk scope of a Portfolio or Broker export: the export's own brokers, counted as the export counts them (78 L10).

    The one place that builds it, for the drawdown (`drawdown_context.py`) and the risk evidence (`risk_evidence.py`),
    so the two can never measure different brokers. It is the scope the positions and the cash read. `broker_ids=None`
    reads in Risk as every accessible broker, so it would count the brokers the export left out: the scope always
    passes its brokers, and an empty scope (no broker, 78 L10b) is refused by `scope_broker_ids`.
    """
    return PortfolioRiskScope(kind=RiskScopeKind.PORTFOLIO, broker_ids=scope_broker_ids(scope, reader="risk scope"), apply_ownership_share=counts_ownership_share(scope))


def counts_ownership_share(scope: BuildScope) -> bool:
    """Whether an export of `scope` counts an owner's share of each broker.

    False for a Broker scope (R11, developer 30/10): the export opened from the broker page gives the broker's whole
    amounts, as the page does, and a note says who the user is for it (`broker.provenance`). True for every other
    domain: the portfolio, asset and FX pages count the user's own part. The share rule itself stays in
    `native_cash.broker_shares`.
    """
    return scope.domain is not Domain.BROKER


async def load_portfolio_report(
    context: BuildContext,
    scope: BuildScope,
    resource_key: ResourceKey[PortfolioReportResponse],
    *,
    apply_ownership_share: bool | None = None,
) -> PortfolioReportResponse:
    """Loads the single `PortfolioReportResponse` for this request, memoized under `resource_key`.

    `apply_ownership_share` None follows the scope's domain (`counts_ownership_share`); a caller that needs another
    basis for a different resource key passes it (the broker-vs-portfolio comparison loads the whole portfolio whole).

    Every `portfolio.*`/`broker.*` financial component builder calls this with
    the *same* `PORTFOLIO_REPORT_RESOURCE`/`BROKER_REPORT_RESOURCE` key for its
    domain, so `BuildContext.db_resource` guarantees exactly one
    `PortfolioService.get_report` call per request regardless of how many
    components need it. Includes summary + history + breakdown +
    positions-contribution for the inclusive `[scope.period_start,
    scope.period_end]` period - an empty portfolio/broker is a valid,
    successfully-built (empty) result, never a source failure.
    """

    async def _loader(session: AsyncSession) -> PortfolioReportResponse:
        query = PortfolioReportQuery(
            broker_ids=scope_broker_ids(scope, reader="portfolio report"),
            date_range=OpenDateRangeModel(start=scope.period_start, end=scope.period_end),
            target_currency=scope.target_currency,
            include_summary=True,
            include_history=True,
            include_allocation_history=False,
            include_breakdown=True,
            include_positions_contribution=True,
            apply_ownership_share=counts_ownership_share(scope) if apply_ownership_share is None else apply_ownership_share,
        )
        return await PortfolioService(session).get_report(scope.user_id, query)

    return await context.db_resource(resource_key, _loader)


async def discover_transacted_asset_ids(session: AsyncSession, scope: BuildScope) -> set[int]:
    """Every distinct asset_id ever transacted within `scope`'s broker access, through `snapshot_as_of`."""
    return await default_transaction_asset_ids_loader(session, scope_broker_ids(scope, reader="transacted assets"), scope.snapshot_as_of)


async def load_lots_results(
    context: BuildContext,
    scope: BuildScope,
    resource_key: ResourceKey[LotsResultsResource],
) -> LotsResultsResource:
    """Loads one `LotsAnalysisMethodsResponse` (LOT_SUMMARY, FIFO and LIFO) per historical asset, memoized under `resource_key`.

    Historical assets are discovered from transactions (never a fixed/limited
    universe), scoped to `scope`'s accessible brokers. An empty transacted-asset
    universe is a valid, successfully-built empty result. The lots count the owner's
    share of each broker as the positions do (`counts_ownership_share`, 78 Q).
    """

    async def _loader(session: AsyncSession) -> LotsResultsResource:
        broker_ids = scope_broker_ids(scope, reader="portfolio lots")
        asset_ids = await discover_transacted_asset_ids(session, scope)
        service = LotsAnalysisService(session)
        results: dict[int, LotsAnalysisMethodsResponse] = {}
        for asset_id in sorted(asset_ids):
            results[asset_id] = await service.get_lots_analysis_methods(
                user_id=scope.user_id,
                asset_id=asset_id,
                broker_ids=broker_ids,
                date_from=None,
                date_to=scope.snapshot_as_of,
                target_currency=scope.target_currency,
                selected_lot_ids=None,
                requested_analyses=[LotAnalysisType.LOT_SUMMARY],
                # EX-B1 (J-10): every lot table gives FIFO and LIFO side by side; one replay request answers both.
                matching_methods=LOT_MATCHING_METHODS,
                # 78 Q: the lots at the owner's share, as the positions; the broker page reads its broker whole (R11)
                apply_ownership_share=counts_ownership_share(scope),
            )
        return LotsResultsResource.from_mapping(results)

    return await context.db_resource(resource_key, _loader)


async def load_asset_metadata(session: AsyncSession, asset_ids: Sequence[int]) -> Mapping[int, Asset]:
    """Bulk asset metadata lookup (name/ticker), used only by FIFO lot row mapping."""
    if not asset_ids:
        return {}
    result = await session.execute(select(Asset).where(Asset.id.in_(sorted(set(asset_ids)))))
    return {asset.id: asset for asset in result.scalars().all() if asset.id is not None}


async def load_broker_metadata(session: AsyncSession, broker_ids: Sequence[int]) -> Mapping[int, Broker]:
    """Bulk broker metadata lookup (name), used only by FIFO lot row mapping."""
    if not broker_ids:
        return {}
    result = await session.execute(select(Broker).where(Broker.id.in_(sorted(set(broker_ids)))))
    return {broker.id: broker for broker in result.scalars().all() if broker.id is not None}
