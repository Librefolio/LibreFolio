"""Portfolio-domain financial `ComponentSpec` builders (Phase 0 AI Export refinement, workstream E1).

Real replacement builders for the ten frozen non-technical Portfolio component
IDs (`portfolio.summary`, `portfolio.positions`, `portfolio.allocations_cash`,
`portfolio.provenance`, `portfolio.performance`, `portfolio.flows_income`,
`portfolio.fees_taxes`, `portfolio.reconciliation`, `portfolio.fifo_summary`,
`portfolio.fifo_lots`) - see `backend.app.services.ai_export.components.catalog`
for the frozen `component_id`/domain/dependency/period-behavior wiring these
mirror exactly (same IDs, same declared dependencies), and
`backend.app.services.ai_export.components.payloads.portfolio_broker` for the
shared payload row models, pure mapping helpers and domain-neutral
`BuildContext` resource-loading helpers this module builds on.

This module deliberately does **not** touch `components/catalog.py`: it is a
standalone, importable set of real `ComponentSpec`s ready to replace the
fail-closed placeholders there once a later integration step wires them in.

Every builder here:
- reads `BuildContext.scope`/`bucket_plan` (never re-derives its own period or
  bucketing logic - see `backend.app.services.ai_export.dependencies.
  build_bucket_plan_for_scope` and `backend.app.services.ai_export.temporal.
  plan.BucketPlan`);
- loads its data through `BuildContext.db_resource`, so the underlying
  `PortfolioService.get_report`/`LotsAnalysisService.get_lots_analysis` calls
  are memoized once per request even though several components need the same
  report or lots data;
- lets any loader/service exception propagate (no broad `except Exception:
  return success` fallback) so `BuildContext.resolve` can apply the
  required/optional semantics documented in `backend.app.services.ai_export.
  dependencies`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date as Date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from backend.app.db.models import Asset
from backend.app.schemas.common import Currency, CurrencyCode, PeriodBoundedModel, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.history import PortfolioHistoryPoint
from backend.app.schemas.portfolio.summary import OtherPeriodEffectCode
from backend.app.services.ai_export.components.broker_concentration_context import (
    ConcentrationCoverage,
    CurrencyAllocationSlice,
    build_currency_allocation,
    concentration_metrics,
)
from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.payloads.portfolio_broker import (
    AllocationSlice,
    ContributionRow,
    EffectRow,
    FifoAssetSummaryRow,
    FifoFailedReconstructionRow,
    FifoLotRow,
    PerformanceBucketRow,
    PositionRow,
    UnallocatedRow,
    build_fifo_lot_refs,
    build_performance_bucket_rows,
    build_uniform_performance_buckets,
    count_unavailable_amount_lots,
    fifo_scope_totals,
    load_lots_results,
    load_portfolio_report,
    lot_is_eligible,
    map_allocation_slice,
    map_contribution_row,
    map_effect_row,
    map_fifo_lot_row,
    map_position_row,
    map_unallocated_row,
    performance_path_bucket_count,
    sort_contributions,
    sort_effects,
    sort_fifo_lots,
    sort_positions,
    sort_unallocated,
    split_failed_reconstructions,
    summarize_fifo_asset_rows,
)
from backend.app.services.ai_export.components.payloads.portfolio_broker import (
    load_asset_metadata as _load_asset_metadata,
)
from backend.app.services.ai_export.components.resources import PORTFOLIO_LOTS_RESULTS_RESOURCE, PORTFOLIO_REPORT_RESOURCE
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import BuildScope, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.dependencies import BuildContext
from backend.app.services.financial_math.portfolio.period import is_reconciled, period_identity_residual
from backend.app.services.financial_math.series_steps import value_at

_PORTFOLIO_FIFO_ASSET_METADATA_RESOURCE: ResourceKey[Mapping[int, Asset]] = ResourceKey("portfolio.fifo_asset_metadata", Mapping)


class PortfolioComponentScopeError(RuntimeError):
    """Raised when a Portfolio financial component builder is invoked without a matching `BuildScope`."""


def _require_portfolio_scope(context: BuildContext) -> BuildScope:
    scope = context.scope
    if scope is None:
        raise PortfolioComponentScopeError("portfolio financial components require BuildContext.scope")
    if scope.domain is not Domain.PORTFOLIO:
        raise PortfolioComponentScopeError(f"expected Domain.PORTFOLIO scope, got {scope.domain!r}")
    return scope


async def _load_portfolio_asset_metadata(context: BuildContext, asset_ids: Sequence[int]) -> Mapping[int, Asset]:
    async def _loader(session):
        return await _load_asset_metadata(session, asset_ids)

    return await context.db_resource(_PORTFOLIO_FIFO_ASSET_METADATA_RESOURCE, _loader)


# =============================================================================
# portfolio.summary
# =============================================================================


class PortfolioSummaryPayload(StrictModel):
    as_of: Date
    period_start: Date
    target_currency: CurrencyCode
    position_count: int
    position_broker_count: int
    net_worth: Currency
    total_invested: Currency
    total_gain_loss: Currency
    total_gain_loss_percent: SafeDecimal
    cash_total: Currency
    cash_balances: list[Currency] = Field(default_factory=list)
    market_value: Currency | None = None
    open_cost_basis: Currency | None = None
    unrealized_gain_loss: Currency | None = None
    total_deposited: Currency | None = None
    total_withdrawn: Currency | None = None
    net_deposited_capital: Currency | None = None
    simple_roi_percent: SafeDecimal
    twrr_percent: SafeDecimal | None = None
    mwrr_annualized_percent: SafeDecimal | None = None
    mwrr_cumulative_percent: SafeDecimal | None = None


async def _build_portfolio_summary(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioSummaryPayload:
    scope = _require_portfolio_scope(context)
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    if summary is None:
        raise RuntimeError("portfolio.summary: PortfolioReportResponse.summary missing despite include_summary=True")
    return PortfolioSummaryPayload(
        as_of=scope.snapshot_as_of,
        period_start=scope.period_start,
        target_currency=scope.target_currency,
        position_count=len(summary.holdings),
        position_broker_count=len({holding.broker_id for holding in summary.holdings if holding.broker_id is not None}),
        net_worth=summary.net_worth,
        total_invested=summary.total_invested,
        total_gain_loss=summary.total_gain_loss,
        total_gain_loss_percent=summary.total_gain_loss_percent,
        cash_total=summary.cash_total,
        cash_balances=list(summary.cash_balances),
        market_value=summary.market_value,
        open_cost_basis=summary.open_cost_basis,
        unrealized_gain_loss=summary.unrealized_gain_loss,
        total_deposited=summary.total_deposited,
        total_withdrawn=summary.total_withdrawn,
        net_deposited_capital=summary.net_deposited_capital,
        simple_roi_percent=summary.simple_roi_percent,
        twrr_percent=summary.twrr_percent,
        mwrr_annualized_percent=summary.mwrr_annualized_percent,
        mwrr_cumulative_percent=summary.mwrr_cumulative_percent,
    )


# =============================================================================
# portfolio.positions
# =============================================================================


class PortfolioPositionsPayload(StrictModel):
    as_of: Date
    target_currency: CurrencyCode
    position_count: int
    positions: list[PositionRow] = Field(default_factory=list)


async def _build_portfolio_positions(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioPositionsPayload:
    scope = _require_portfolio_scope(context)
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    rows = [] if summary is None else [map_position_row(holding, currency_code=scope.target_currency) for holding in summary.holdings]
    rows = sort_positions(rows)
    return PortfolioPositionsPayload(as_of=scope.snapshot_as_of, target_currency=scope.target_currency, position_count=len(rows), positions=rows)


# =============================================================================
# portfolio.allocations_cash (depends on portfolio.positions)
# =============================================================================


class BrokerCashRow(StrictModel):
    """One broker's cash (78 L6 S7): the report's own per-broker slice, never recomputed here."""

    broker_id: int
    cash_total: Currency = Field(..., description="The broker's cash in the report currency, at the as-of day's rates; the brokers' rows add up to cash_total")
    cash_balances: list[Currency] = Field(default_factory=list, description="The broker's cash balance per currency, native (unconverted)")


class PortfolioAllocationsCashPayload(StrictModel):
    as_of: Date
    target_currency: CurrencyCode
    by_type: list[AllocationSlice] = Field(default_factory=list)
    by_sector: list[AllocationSlice] = Field(default_factory=list)
    by_geography: list[AllocationSlice] = Field(default_factory=list)
    by_currency: list[CurrencyAllocationSlice] = Field(default_factory=list)
    currency_coverage: ConcentrationCoverage
    position_count: int = Field(..., ge=0)
    largest_position_weight_percent: SafeDecimal | None = None
    herfindahl_index_points: SafeDecimal | None = Field(
        None,
        description="Sum of squared nav_weight_percent across all positions. 10000 is fully concentrated in one position.",
    )
    allocation_dimension_semantics: str
    currency_allocation_semantics: str
    concentration_semantics: str
    cash_total: Currency
    cash_balances: list[Currency] = Field(default_factory=list)
    cash_by_broker: list[BrokerCashRow] = Field(
        default_factory=list,
        description="78 L6 S7: the cash of each broker in scope, from the report's per-broker breakdown (the Dashboard's broker cards); the rows add up to cash_total",
    )
    cash_by_broker_basis: Literal["user_ownership_share"] = Field(
        "user_ownership_share",
        description="78 L6: every broker's cash counts at the user's ownership share, as the whole portfolio does: for a co-owned broker it is the user's part, not the whole account (the PAC allocator's «From your Brokers» shows the whole account)",
    )
    cash_in_transit: Currency | None = Field(
        None,
        description="78 L6: cash sent between brokers that has not arrived on the as-of day, from the engine's daily state; it is in no broker's cash nor in cash_total, and the Liquidity slice of by_type is cash_total plus this",
    )
    market_value: Currency | None = None


def _cash_in_transit(history: list[PortfolioHistoryPoint], as_of: Date, currency_code: CurrencyCode) -> Currency | None:
    """The engine's cash in transit on the as-of day, read from its step of the history.

    The history leaves the amount out when it is zero, so a step without it is an explicit zero: the prompt then shows
    that nothing is in flight. None only when the history has no step on that day.
    """
    point = value_at(history, as_of)
    if point is None:
        return None
    return point.in_transit_cash_value or Currency(code=currency_code, amount=Decimal("0"))


async def _build_portfolio_allocations_cash(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioAllocationsCashPayload:
    scope = _require_portfolio_scope(context)
    # `dependencies["portfolio.positions"]` is guaranteed already-built by the frozen
    # catalog wiring; allocations are recomputed from the same shared (memoized)
    # PortfolioReportResponse resource rather than re-parsing the dependency envelope.
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    currency_code = scope.target_currency
    if summary is None:
        by_currency, coverage = build_currency_allocation(None, currency_code=currency_code)
        return PortfolioAllocationsCashPayload(
            as_of=scope.snapshot_as_of,
            target_currency=currency_code,
            by_currency=by_currency,
            currency_coverage=coverage,
            position_count=0,
            allocation_dimension_semantics="Asset type, sector, and geography are engine allocation slices; an explicit Liquidity slice may include cash.",
            currency_allocation_semantics="Currency allocation groups current position market value by native valuation currency. Cash balances are excluded and listed separately.",
            concentration_semantics="Largest-position weight and HHI use position nav_weight_percent: current position value / total NAV. Cash is included in the denominator but is not itself an HHI term.",
            cash_total=Currency(code=currency_code, amount=Decimal("0")),
        )
    largest, herfindahl, position_count = concentration_metrics(summary)
    by_currency, coverage = build_currency_allocation(summary, currency_code=currency_code)
    return PortfolioAllocationsCashPayload(
        as_of=scope.snapshot_as_of,
        target_currency=currency_code,
        by_type=[map_allocation_slice(item, currency_code=currency_code) for item in summary.allocation_by_type],
        by_sector=[map_allocation_slice(item, currency_code=currency_code) for item in summary.allocation_by_sector],
        by_geography=[map_allocation_slice(item, currency_code=currency_code) for item in summary.allocation_by_geography],
        by_currency=by_currency,
        currency_coverage=coverage,
        position_count=position_count,
        largest_position_weight_percent=largest,
        herfindahl_index_points=herfindahl,
        allocation_dimension_semantics="Asset type, sector, and geography are engine allocation slices; an explicit Liquidity slice may include cash.",
        currency_allocation_semantics="Currency allocation groups current position market value by native valuation currency. Cash balances are excluded and listed separately.",
        concentration_semantics="Largest-position weight and HHI use position nav_weight_percent: current position value / total NAV. Cash is included in the denominator but is not itself an HHI term.",
        cash_total=summary.cash_total,
        cash_balances=list(summary.cash_balances),
        cash_by_broker=[BrokerCashRow(broker_id=row.broker_id, cash_total=row.cash_total, cash_balances=list(row.cash_balances)) for row in summary.by_broker or ()],
        cash_in_transit=_cash_in_transit(report.history or [], scope.snapshot_as_of, currency_code),
        market_value=summary.market_value,
    )


# =============================================================================
# portfolio.provenance
# =============================================================================


class ProvenanceNote(StrictModel):
    subject: str
    text: str


class PortfolioProvenancePayload(PeriodBoundedModel):
    domain: str
    target_currency: CurrencyCode
    scoped_broker_count: int
    broker_scope: list[int] = Field(default_factory=list)
    engine_source: str
    fifo_methodology: str
    valuation_semantics: str
    notes: list[ProvenanceNote] = Field(default_factory=list)


def _build_portfolio_provenance(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioProvenancePayload:
    scope = _require_portfolio_scope(context)
    return PortfolioProvenancePayload(
        domain="portfolio",
        target_currency=scope.target_currency,
        period_start=scope.period_start,
        period_end=scope.period_end,
        scoped_broker_count=len(scope.broker_scope),
        broker_scope=list(scope.broker_scope),
        engine_source="PortfolioCalculationEngine via a single PortfolioService.get_report call per request",
        fifo_methodology="FIFO lots are computed at runtime by FifoLotEngine via LotsAnalysisService; never persisted. Their quantities and amounts count the user's share of each broker, as the positions do: each piece of a lot at the share of the broker that holds it.",
        valuation_semantics="wac_per_unit and open_cost_basis are the historical Weighted Average Cost in the target currency: each acquisition is converted at the exchange rate of its own date, so the cost does not move with later rates, and an acquisition recorded without a cost basis adds quantity at zero cost; a REWARD (tokens received in kind, e.g. staking) is an acquisition at its value on receipt, also counted as income, and moves no cash; realized P&L compares each sale's proceeds, or the value an outgoing ADJUSTMENT hands over at its cost basis, converted at its date, with that cost. FIFO lot original_cost/residual_cost_basis are converted at the lot opening date. current_value/current_price/open_value are mark-to-market via the valuation hierarchy (MARKET_PRICE > LAST_TRADE_PRICE > ESTIMATED_AT_COST > MISSING) at the valuation date's rate, so unrealized P&L includes the exchange-rate effect; ESTIMATED_AT_COST (no market quote, no BUY or SELL) counts the book cost instead, with no current_price or unit_price and no unrealized P&L. An ADJUSTMENT is never a price.",
        notes=[
            ProvenanceNote(subject="currency", text=f"All monetary amounts are expressed in {scope.target_currency}."),
            ProvenanceNote(subject="period", text=f"Period is inclusive [{scope.period_start.isoformat()}, {scope.period_end.isoformat()}]; snapshot_as_of == period_end."),
            ProvenanceNote(subject="empty_data", text="An empty portfolio (no holdings, no lots, no transactions) is valid successfully-built data, not a source failure."),
        ],
    )


# =============================================================================
# portfolio.performance
# =============================================================================


class PortfolioPerformancePayload(PeriodBoundedModel):
    target_currency: CurrencyCode
    twrr_percent: SafeDecimal | None = None
    mwrr_annualized_percent: SafeDecimal | None = None
    mwrr_cumulative_percent: SafeDecimal | None = None
    simple_roi_percent: SafeDecimal | None = None
    period_pnl: Currency | None = None
    gross_gains: Currency
    gross_losses: Currency
    path_policy_code: str
    path_value_basis: str
    path_return_basis: str
    target_bucket_count: int
    bucket_count: int
    buckets: list[PerformanceBucketRow] = Field(default_factory=list)
    contributor_count: int
    period_contributor_broker_count: int
    contributors: list[ContributionRow] = Field(default_factory=list)


def _build_performance_buckets(scope: BuildScope, history: Sequence[PortfolioHistoryPoint]) -> list[PerformanceBucketRow]:
    return list(
        build_performance_bucket_rows(
            history,
            build_uniform_performance_buckets(scope),
            currency_code=scope.target_currency,
        )
    )


async def _build_portfolio_performance(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioPerformancePayload:
    scope = _require_portfolio_scope(context)
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    contribution = report.positions_contribution
    buckets = _build_performance_buckets(scope, report.history or [])
    contributors = sort_contributions([map_contribution_row(item, currency_code=scope.target_currency) for item in contribution.positions]) if contribution is not None else []
    currency_code = scope.target_currency
    return PortfolioPerformancePayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        twrr_percent=summary.twrr_percent if summary else None,
        mwrr_annualized_percent=summary.mwrr_annualized_percent if summary else None,
        mwrr_cumulative_percent=summary.mwrr_cumulative_percent if summary else None,
        simple_roi_percent=summary.simple_roi_percent if summary else None,
        period_pnl=summary.period_pnl if summary else None,
        gross_gains=Currency(code=currency_code, amount=contribution.gross_gains if contribution else Decimal("0")),
        gross_losses=Currency(code=currency_code, amount=contribution.gross_losses if contribution else Decimal("0")),
        path_policy_code="uniform_calendar_path_v1",
        path_value_basis="nav_value_including_external_flows",
        path_return_basis="historical_twrr",
        target_bucket_count=performance_path_bucket_count(scope.detail_level),
        bucket_count=len(buckets),
        buckets=buckets,
        contributor_count=len(contributors),
        period_contributor_broker_count=(len({item.broker_id for item in contribution.positions}) if contribution is not None else 0),
        contributors=contributors,
    )


# =============================================================================
# portfolio.flows_income
# =============================================================================


class PortfolioFlowsIncomePayload(PeriodBoundedModel):
    target_currency: CurrencyCode
    total_deposited: Currency | None = None
    total_withdrawn: Currency | None = None
    net_deposited_capital: Currency | None = None
    period_net_flows: Currency | None = None
    period_income: Currency | None = None
    unallocated: list[UnallocatedRow] = Field(default_factory=list)
    income_effects: list[EffectRow] = Field(default_factory=list)
    fx_on_cash_effects: list[EffectRow] = Field(
        default_factory=list,
        description="Each broker's exchange result on foreign cash, one row per broker, recognized by its `code` (`fx_on_cash`). Not income: it is part of the period's other result and stays out of `income_effects`.",
    )


async def _build_portfolio_flows_income(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioFlowsIncomePayload:
    scope = _require_portfolio_scope(context)
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    contribution = report.positions_contribution
    currency_code = scope.target_currency
    unallocated = sort_unallocated([map_unallocated_row(item, currency_code=currency_code) for item in contribution.unallocated]) if contribution is not None else []
    income_effects = sort_effects([map_effect_row(item, currency_code=currency_code) for item in contribution.other_effects if item.category == "Income"]) if contribution is not None else []
    fx_on_cash_effects = sort_effects([map_effect_row(item, currency_code=currency_code) for item in contribution.other_effects if item.code == OtherPeriodEffectCode.FX_ON_CASH]) if contribution is not None else []
    return PortfolioFlowsIncomePayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        total_deposited=summary.total_deposited if summary else None,
        total_withdrawn=summary.total_withdrawn if summary else None,
        net_deposited_capital=summary.net_deposited_capital if summary else None,
        period_net_flows=summary.period_net_flows if summary else None,
        period_income=summary.period_income if summary else None,
        unallocated=unallocated,
        income_effects=income_effects,
        fx_on_cash_effects=fx_on_cash_effects,
    )


# =============================================================================
# portfolio.fees_taxes
# =============================================================================


class PortfolioFeesTaxesPayload(PeriodBoundedModel):
    target_currency: CurrencyCode
    period_fees: Currency | None = None
    period_taxes: Currency | None = None
    period_fees_taxes: Currency | None = None
    unallocated: list[UnallocatedRow] = Field(default_factory=list)
    cost_effects: list[EffectRow] = Field(default_factory=list)


async def _build_portfolio_fees_taxes(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioFeesTaxesPayload:
    scope = _require_portfolio_scope(context)
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    contribution = report.positions_contribution
    currency_code = scope.target_currency
    unallocated = sort_unallocated([map_unallocated_row(item, currency_code=currency_code) for item in contribution.unallocated]) if contribution is not None else []
    cost_effects = sort_effects([map_effect_row(item, currency_code=currency_code) for item in contribution.other_effects if item.category == "Cost"]) if contribution is not None else []
    return PortfolioFeesTaxesPayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        period_fees=summary.period_fees if summary else None,
        period_taxes=summary.period_taxes if summary else None,
        period_fees_taxes=summary.period_fees_taxes if summary else None,
        unallocated=unallocated,
        cost_effects=cost_effects,
    )


# =============================================================================
# portfolio.reconciliation (depends on portfolio.flows_income)
# =============================================================================


class PortfolioReconciliationPayload(PeriodBoundedModel):
    target_currency: CurrencyCode
    period_pnl: Currency | None = None
    period_unrealized_gain_loss_delta: Currency | None = None
    period_realized_gain_loss: Currency | None = None
    period_income: Currency | None = None
    period_fees_taxes: Currency | None = None
    period_other_result: Currency | None = None
    reconciled: bool | None = None
    residual: Currency | None = None


async def _build_portfolio_reconciliation(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioReconciliationPayload:
    scope = _require_portfolio_scope(context)
    # `dependencies["portfolio.flows_income"]` is guaranteed already-built by the
    # frozen catalog wiring; reconciliation is validated straight from the shared
    # (memoized) PortfolioReportResponse resource's own engine fields.
    report = await load_portfolio_report(context, scope, PORTFOLIO_REPORT_RESOURCE)
    summary = report.summary
    currency_code = scope.target_currency
    reconciled: bool | None = None
    residual: Currency | None = None
    if summary is not None:
        components = (
            summary.period_unrealized_gain_loss_delta,
            summary.period_realized_gain_loss,
            summary.period_income,
            summary.period_fees_taxes,
            summary.period_other_result,
        )
        if summary.period_pnl is not None and all(component is not None for component in components):
            # J-14: the identity and its tolerance live in financial_math.portfolio.period; the summary closes the
            # decomposition with period_other_result, so the residual is the rounding of converted amounts.
            residual_amount = period_identity_residual(
                summary.period_pnl.amount,
                summary.period_unrealized_gain_loss_delta.amount,
                summary.period_realized_gain_loss.amount,
                summary.period_income.amount,
                summary.period_fees_taxes.amount,
                summary.period_other_result.amount,
            )
            residual = Currency(code=currency_code, amount=residual_amount)
            reconciled = is_reconciled(residual_amount)
    return PortfolioReconciliationPayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        period_pnl=summary.period_pnl if summary else None,
        period_unrealized_gain_loss_delta=summary.period_unrealized_gain_loss_delta if summary else None,
        period_realized_gain_loss=summary.period_realized_gain_loss if summary else None,
        period_income=summary.period_income if summary else None,
        period_fees_taxes=summary.period_fees_taxes if summary else None,
        period_other_result=summary.period_other_result if summary else None,
        reconciled=reconciled,
        residual=residual,
    )


# =============================================================================
# portfolio.fifo_summary
# =============================================================================


class PortfolioFifoSummaryPayload(PeriodBoundedModel):
    """`asset_count` counts the Asset rows. An Asset whose lot reconstruction FAILED has no row: it is declared in
    `failed_lot_reconstructions`, and the scope totals are `None` while one is (`fifo_scope_totals`)."""

    target_currency: CurrencyCode
    cost_allocation_semantics: str
    asset_count: int
    total_open_lots: int | None
    total_partial_lots: int | None
    total_closed_lots: int | None
    total_residual_cost_basis: Currency | None
    # Always present, 0 included, like `unavailable_amount_lot_count`: the trace a reader needs to know the scope is whole.
    failed_reconstruction_asset_count: int = Field(..., ge=0)
    failed_lot_reconstructions: list[FifoFailedReconstructionRow] = Field(default_factory=list)
    assets: list[FifoAssetSummaryRow] = Field(default_factory=list)


async def _build_portfolio_fifo_summary(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioFifoSummaryPayload:
    scope = _require_portfolio_scope(context)
    currency_code = scope.target_currency
    lots_resource = await load_lots_results(context, scope, PORTFOLIO_LOTS_RESULTS_RESOURCE)
    assets_meta = await _load_portfolio_asset_metadata(context, sorted(lots_resource.by_asset_id))
    asset_ids, failed_rows = split_failed_reconstructions(lots_resource, assets_meta)
    cutoff = scope.period_start

    eligible_by_asset = {asset_id: [lot for lot in (lots_resource.by_asset_id[asset_id].lots or []) if lot_is_eligible(lot, cutoff=cutoff)] for asset_id in asset_ids}
    lot_refs = build_fifo_lot_refs(eligible_by_asset)
    rows: list[FifoAssetSummaryRow] = []
    for asset_id in asset_ids:
        asset = assets_meta.get(asset_id)
        asset_name = str(getattr(asset, "display_name", None) or f"Asset {asset_id}")
        asset_ticker = getattr(asset, "identifier_ticker", None)
        lot_rows = [
            map_fifo_lot_row(
                lot,
                lot_ref=lot_refs[lot.lot_id],
                asset_id=asset_id,
                currency_code=currency_code,
                asset_name=asset_name,
                asset_ticker=asset_ticker,
            )
            for lot in eligible_by_asset[asset_id]
        ]
        if lot_rows:
            rows.append(summarize_fifo_asset_rows(lot_rows))
    return PortfolioFifoSummaryPayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        cost_allocation_semantics="Fees and taxes are amounts deterministically allocated to FIFO lots. Broker-level unallocated costs are excluded and must be read from the portfolio fee/tax sections.",
        asset_count=len(rows),
        **fifo_scope_totals(rows, currency_code, failed_asset_count=len(failed_rows)),
        failed_reconstruction_asset_count=len(failed_rows),
        failed_lot_reconstructions=failed_rows,
        assets=rows,
    )


# =============================================================================
# portfolio.fifo_lots (depends on portfolio.fifo_summary)
# =============================================================================


class PortfolioFifoLotsPayload(PeriodBoundedModel):
    target_currency: CurrencyCode
    cost_allocation_semantics: str
    lot_count: int
    # Always present, 0 included: a compact table drops a column that is null in every row,
    # so this count is the trace that those amounts are unavailable (a missing FX rate).
    unavailable_amount_lot_count: int = Field(..., ge=0)
    # An Asset whose lot reconstruction FAILED exports no lot row: declared here, always present (J-12).
    failed_reconstruction_asset_count: int = Field(..., ge=0)
    failed_lot_reconstructions: list[FifoFailedReconstructionRow] = Field(default_factory=list)
    lots: list[FifoLotRow] = Field(default_factory=list)


async def _build_portfolio_fifo_lots(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioFifoLotsPayload:
    scope = _require_portfolio_scope(context)
    currency_code = scope.target_currency
    # `dependencies["portfolio.fifo_summary"]` is guaranteed already-built by the
    # frozen catalog wiring; lots are (re)read from the same memoized
    # PORTFOLIO_LOTS_RESULTS_RESOURCE rather than reparsed from that envelope.
    lots_resource = await load_lots_results(context, scope, PORTFOLIO_LOTS_RESULTS_RESOURCE)
    assets_meta = await _load_portfolio_asset_metadata(context, sorted(lots_resource.by_asset_id))
    asset_ids, failed_rows = split_failed_reconstructions(lots_resource, assets_meta)
    cutoff = scope.period_start

    eligible_by_asset: dict[int, list] = {}
    for asset_id in asset_ids:
        response = lots_resource.by_asset_id[asset_id]
        lots = [lot for lot in (response.lots or []) if lot_is_eligible(lot, cutoff=cutoff)]
        eligible_by_asset[asset_id] = lots
    lot_refs = build_fifo_lot_refs(eligible_by_asset)

    candidate_pairs: list[tuple[int, FifoLotRow]] = []
    for asset_id in asset_ids:
        asset = assets_meta.get(asset_id)
        asset_name = str(getattr(asset, "display_name", None) or f"Asset {asset_id}")
        asset_ticker = getattr(asset, "identifier_ticker", None)
        for lot in eligible_by_asset[asset_id]:
            row = map_fifo_lot_row(
                lot,
                lot_ref=lot_refs[lot.lot_id],
                asset_id=asset_id,
                currency_code=currency_code,
                asset_name=asset_name,
                asset_ticker=asset_ticker,
            )
            candidate_pairs.append((lot.lot_id, row))
    rows = sort_fifo_lots(candidate_pairs)
    return PortfolioFifoLotsPayload(
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        cost_allocation_semantics="Lot fees and taxes include only deterministically allocated costs. Portfolio or Broker unallocated costs are excluded and must not be interpreted as recorded zero.",
        lot_count=len(rows),
        unavailable_amount_lot_count=count_unavailable_amount_lots(rows),
        failed_reconstruction_asset_count=len(failed_rows),
        failed_lot_reconstructions=failed_rows,
        lots=rows,
    )


# =============================================================================
# ComponentSpec wiring (mirrors backend.app.services.ai_export.components.catalog exactly)
# =============================================================================

PORTFOLIO_SUMMARY_COMPONENT = ComponentSpec(
    component_id="portfolio.summary",
    version=1,
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioSummaryPayload,
    builder=_build_portfolio_summary,
    period_behavior=PeriodBehavior.AS_OF,
)

PORTFOLIO_POSITIONS_COMPONENT = ComponentSpec(
    component_id="portfolio.positions",
    version=2,  # v2 (J-17): a holding valued at cost has no unit_price
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioPositionsPayload,
    builder=_build_portfolio_positions,
    period_behavior=PeriodBehavior.AS_OF,
)

PORTFOLIO_ALLOCATIONS_CASH_COMPONENT = ComponentSpec(
    component_id="portfolio.allocations_cash",
    version=3,  # v2 (MF-C2): slice percents are null when the slices sum to zero or less; v3 (78 L6 S7): the cash per broker
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioAllocationsCashPayload,
    builder=_build_portfolio_allocations_cash,
    dependencies=("portfolio.positions",),
    period_behavior=PeriodBehavior.AS_OF,
)

PORTFOLIO_PROVENANCE_COMPONENT = ComponentSpec(
    component_id="portfolio.provenance",
    version=4,  # v3 (J-17): the valuation hierarchy includes ESTIMATED_AT_COST; v4 (79 STK-5): a REWARD is an acquisition at its value on receipt
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioProvenancePayload,
    builder=_build_portfolio_provenance,
    period_behavior=PeriodBehavior.NONE,
)

PORTFOLIO_PERFORMANCE_COMPONENT = ComponentSpec(
    component_id="portfolio.performance",
    version=1,
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioPerformancePayload,
    builder=_build_portfolio_performance,
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_FLOWS_INCOME_COMPONENT = ComponentSpec(
    component_id="portfolio.flows_income",
    version=2,  # v2 (F-AI b): `fx_on_cash_effects`, and a `code` on every effect row
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioFlowsIncomePayload,
    builder=_build_portfolio_flows_income,
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_FEES_TAXES_COMPONENT = ComponentSpec(
    component_id="portfolio.fees_taxes",
    version=2,  # v2 (F-AI b): a `code` on every effect row
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioFeesTaxesPayload,
    builder=_build_portfolio_fees_taxes,
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_RECONCILIATION_COMPONENT = ComponentSpec(
    component_id="portfolio.reconciliation",
    version=2,  # v2 (C-53): reconciled tolerates conversion dust
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioReconciliationPayload,
    builder=_build_portfolio_reconciliation,
    dependencies=("portfolio.flows_income",),
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_FIFO_SUMMARY_COMPONENT = ComponentSpec(
    component_id="portfolio.fifo_summary",
    # v2 (B3b): unvalued lot amounts are null; v3 (MF-E, T-B8): open value and unrealized P&L sum the same lots, and
    # (J-12) a FAILED lot reconstruction is declared, never summed — still v3, at most +1 over v1.2.1; v4 (78 Q): the lots
    # count the owner's share of each broker, as the positions
    version=4,
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioFifoSummaryPayload,
    builder=_build_portfolio_fifo_summary,
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_FIFO_LOTS_COMPONENT = ComponentSpec(
    component_id="portfolio.fifo_lots",
    # v2 (B3b): unvalued lot amounts are null; v3 (J-12): a FAILED lot reconstruction is declared, no lot row; v4 (78 Q):
    # the lots count the owner's share of each broker, as the positions
    version=4,
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioFifoLotsPayload,
    builder=_build_portfolio_fifo_lots,
    dependencies=("portfolio.fifo_summary",),
    period_behavior=PeriodBehavior.WINDOWED,
)

PORTFOLIO_FINANCIAL_COMPONENTS: tuple[ComponentSpec, ...] = (
    PORTFOLIO_SUMMARY_COMPONENT,
    PORTFOLIO_POSITIONS_COMPONENT,
    PORTFOLIO_ALLOCATIONS_CASH_COMPONENT,
    PORTFOLIO_PROVENANCE_COMPONENT,
    PORTFOLIO_PERFORMANCE_COMPONENT,
    PORTFOLIO_FLOWS_INCOME_COMPONENT,
    PORTFOLIO_FEES_TAXES_COMPONENT,
    PORTFOLIO_RECONCILIATION_COMPONENT,
    PORTFOLIO_FIFO_SUMMARY_COMPONENT,
    PORTFOLIO_FIFO_LOTS_COMPONENT,
)

__all__ = [
    "PORTFOLIO_ALLOCATIONS_CASH_COMPONENT",
    "PORTFOLIO_FEES_TAXES_COMPONENT",
    "PORTFOLIO_FIFO_LOTS_COMPONENT",
    "PORTFOLIO_FIFO_SUMMARY_COMPONENT",
    "PORTFOLIO_FINANCIAL_COMPONENTS",
    "PORTFOLIO_FLOWS_INCOME_COMPONENT",
    "PORTFOLIO_PERFORMANCE_COMPONENT",
    "PORTFOLIO_POSITIONS_COMPONENT",
    "PORTFOLIO_PROVENANCE_COMPONENT",
    "PORTFOLIO_RECONCILIATION_COMPONENT",
    "PORTFOLIO_SUMMARY_COMPONENT",
    "PortfolioAllocationsCashPayload",
    "PortfolioComponentScopeError",
    "PortfolioFeesTaxesPayload",
    "PortfolioFifoLotsPayload",
    "PortfolioFifoSummaryPayload",
    "PortfolioFlowsIncomePayload",
    "PortfolioPerformancePayload",
    "PortfolioPositionsPayload",
    "PortfolioProvenancePayload",
    "PortfolioReconciliationPayload",
    "PortfolioSummaryPayload",
    "ProvenanceNote",
]
