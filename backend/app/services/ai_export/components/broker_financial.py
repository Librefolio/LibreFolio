"""Broker-domain financial `ComponentSpec` builders (Phase 0 AI Export refinement, workstream E1).

Real replacement builders for the eight frozen non-technical Broker component
IDs (`broker.summary`, `broker.positions`, `broker.allocation_concentration`,
`broker.provenance`, `broker.performance`, `broker.flows_income_costs`,
`broker.reconciliation`, `broker.fifo_lots`) - see `backend.app.services.
ai_export.components.catalog` for the frozen `component_id`/domain/dependency/
period-behavior wiring these mirror exactly, and `backend.app.services.
ai_export.components.payloads.portfolio_broker` for the shared payload row
models, pure mapping helpers and domain-neutral `BuildContext` resource-loading
helpers this module builds on (shared 1:1 with
`backend.app.services.ai_export.components.portfolio_financial` so no
financial formula or payload shape is duplicated between the two domains).

This module deliberately does **not** touch `components/catalog.py`: it is a
standalone, importable set of real `ComponentSpec`s ready to replace the
fail-closed placeholders there once a later integration step wires them in.

A Broker `BuildScope` always carries exactly one `broker_id` with
`broker_scope == (broker_id,)` (enforced by `BuildScope.__post_init__`), so
every builder here is inherently single-broker scoped - no additional broker
filtering logic is needed beyond what `BuildScope` already guarantees.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date as Date
from decimal import Decimal
from typing import Literal

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, BrokerUserAccess
from backend.app.schemas.common import Currency, CurrencyCode, PeriodBoundedModel, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.history import PortfolioHistoryPoint
from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.payloads.lot_methods import ORPHAN_AMOUNTS_SEMANTICS, MethodPair, MoneyPair, matching_method_names
from backend.app.services.ai_export.components.payloads.portfolio_broker import (
    ContributionRow,
    EffectRow,
    FifoFailedReconstructionRow,
    LotTables,
    PairedFifoAssetSummaryRow,
    PairedFifoLotRow,
    PerformanceBucketRow,
    PositionRow,
    UnallocatedRow,
    build_lot_tables,
    build_performance_bucket_rows,
    build_uniform_performance_buckets,
    count_unavailable_amount_lots,
    load_lots_results,
    load_portfolio_report,
    map_contribution_rows,
    map_effect_row,
    map_position_row,
    map_position_rows,
    map_unallocated_row,
    performance_path_bucket_count,
    sort_effects,
    sort_positions,
    sort_unallocated,
)
from backend.app.services.ai_export.components.payloads.portfolio_broker import (
    load_asset_metadata as _load_asset_metadata,
)
from backend.app.services.ai_export.components.resources import BROKER_LOTS_RESULTS_RESOURCE, BROKER_REPORT_RESOURCE
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import BuildScope, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.dependencies import BuildContext, BuildContextScopeError, require_scope
from backend.app.services.financial_math.native_cash import effective_share
from backend.app.services.financial_math.portfolio.period import is_reconciled, period_identity_residual
from backend.app.services.financial_math.weights import concentration

_BROKER_FIFO_ASSET_METADATA_RESOURCE: ResourceKey[Mapping[int, Asset]] = ResourceKey("broker.fifo_asset_metadata", Mapping)


def _require_broker_scope(context: BuildContext) -> BuildScope:
    scope = require_scope(context, Domain.BROKER, owner="broker financial components")
    if scope.broker_id is None:
        raise BuildContextScopeError("broker financial components require BuildScope.broker_id")
    return scope


async def _load_broker_asset_metadata(context: BuildContext, asset_ids: Sequence[int]) -> Mapping[int, Asset]:
    async def _loader(session):
        return await _load_asset_metadata(session, asset_ids)

    return await context.db_resource(_BROKER_FIFO_ASSET_METADATA_RESOURCE, _loader)


# =============================================================================
# broker.summary
# =============================================================================


class BrokerSummaryPayload(StrictModel):
    broker_id: int
    as_of: Date
    period_start: Date
    target_currency: CurrencyCode
    position_count: int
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


async def _build_broker_summary(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerSummaryPayload:
    scope = _require_broker_scope(context)
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    if summary is None:
        raise RuntimeError("broker.summary: PortfolioReportResponse.summary missing despite include_summary=True")
    return BrokerSummaryPayload(
        broker_id=scope.broker_id,
        as_of=scope.snapshot_as_of,
        period_start=scope.period_start,
        target_currency=scope.target_currency,
        position_count=len(summary.holdings),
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
# broker.positions
# =============================================================================


class BrokerPositionsPayload(StrictModel):
    broker_id: int
    as_of: Date
    target_currency: CurrencyCode
    position_count: int
    positions: list[PositionRow] = Field(default_factory=list)


async def _build_broker_positions(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerPositionsPayload:
    scope = _require_broker_scope(context)
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    rows = [] if summary is None else map_position_rows(summary.holdings, currency_code=scope.target_currency)
    return BrokerPositionsPayload(broker_id=scope.broker_id, as_of=scope.snapshot_as_of, target_currency=scope.target_currency, position_count=len(rows), positions=rows)


# =============================================================================
# broker.allocation_concentration (depends on broker.positions)
# =============================================================================


class BrokerAllocationConcentrationPayload(StrictModel):
    broker_id: int
    as_of: Date
    target_currency: CurrencyCode
    position_count: int
    market_value: Currency | None = None
    cash_total: Currency
    cash_balances: list[Currency] = Field(default_factory=list)
    largest_position_weight_percent: SafeDecimal | None = None
    herfindahl_index_points: SafeDecimal | None = Field(
        None,
        description="Sum of squared nav_weight_percent across ALL positions (no top-N truncation); higher = more concentrated. 10000 == fully concentrated in one position.",
    )


def _concentration_metrics(positions: Sequence[PositionRow]) -> tuple[Decimal | None, Decimal | None]:
    """Computes concentration metrics over the *entire* position set - never a top-N subset."""
    return concentration(position.nav_weight_percent for position in positions if position.nav_weight_percent is not None)


async def _build_broker_allocation_concentration(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerAllocationConcentrationPayload:
    scope = _require_broker_scope(context)
    # `dependencies["broker.positions"]` is guaranteed already-built by the frozen
    # catalog wiring; positions are recomputed from the same shared (memoized)
    # PortfolioReportResponse resource rather than reparsed from that envelope.
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    currency_code = scope.target_currency
    if summary is None:
        return BrokerAllocationConcentrationPayload(broker_id=scope.broker_id, as_of=scope.snapshot_as_of, target_currency=currency_code, position_count=0, cash_total=Currency(code=currency_code, amount=Decimal("0")))
    positions = sort_positions([map_position_row(holding, currency_code=currency_code) for holding in summary.holdings])
    largest, herfindahl = _concentration_metrics(positions)
    return BrokerAllocationConcentrationPayload(
        broker_id=scope.broker_id,
        as_of=scope.snapshot_as_of,
        target_currency=currency_code,
        position_count=len(positions),
        market_value=summary.market_value,
        cash_total=summary.cash_total,
        cash_balances=list(summary.cash_balances),
        largest_position_weight_percent=largest,
        herfindahl_index_points=herfindahl,
    )


# =============================================================================
# broker.provenance
# =============================================================================


class ProvenanceNote(StrictModel):
    subject: str
    text: str


class BrokerOwnershipNote(StrictModel):
    """Who the user is for this broker, and what basis its amounts are on (R11, developer 30/10).

    The export opened from the broker page gives the broker's whole amounts, as the page does, whatever the role and
    the stake: the AI can then compare them with what it finds online. The user's own part is one multiplication away
    for an owner (`owner_stake_ratio`); an editor or a viewer has no stake of their own to apply.
    """

    role: str = Field(description="The user's role on this broker: OWNER, EDITOR or VIEWER.")
    owner_stake_ratio: SafeDecimal | None = Field(None, description="OWNER only: the recorded stake, 0..1 (an owner with no recorded stake owns all of it: 1). None for an editor or a viewer.")
    amounts_basis: Literal["whole_broker"] = Field(description="Every amount of this export is the broker's full amount, not reduced by any ownership share.")
    explanation: str


_OWNERSHIP_EXPLANATIONS = {
    "OWNER": "The user owns this broker; owner_stake_ratio is the stake recorded for the user (0..1). The portfolio page counts only that stake of each amount. This export shows the broker's FULL amounts, as the broker page does, so they can be compared with figures found online or at the broker; the user's own part is the amount times owner_stake_ratio.",
    "EDITOR": "The user can edit this broker but does not own a stake of it. The broker page and this export show the broker's FULL amounts, so they can be compared with figures found online or at the broker.",
    "VIEWER": "The user can only read this broker (read-only access) and does not own a stake of it. The broker page and this export show the broker's FULL amounts, so they can be compared with figures found online or at the broker.",
}


class BrokerProvenancePayload(PeriodBoundedModel):
    domain: str
    broker_id: int
    target_currency: CurrencyCode
    engine_source: str
    fifo_methodology: str
    valuation_semantics: str
    ownership: BrokerOwnershipNote
    notes: list[ProvenanceNote] = Field(default_factory=list)


_BROKER_ACCESS_RESOURCE: ResourceKey[tuple] = ResourceKey("broker.provenance_access", tuple)


async def _query_broker_access(session: AsyncSession, *, user_id: int, broker_id: int) -> tuple[str, Decimal | None] | None:
    """The scoped user's `(role, share_percentage)` on `broker_id`, or None when no access row exists."""
    stmt = select(BrokerUserAccess.role, BrokerUserAccess.share_percentage).where(BrokerUserAccess.user_id == user_id).where(BrokerUserAccess.broker_id == broker_id)
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    role, share = row
    return str(getattr(role, "value", role)), None if share is None else Decimal(str(share))


async def _build_ownership_note(context: BuildContext, scope: BuildScope) -> BrokerOwnershipNote:
    async def _loader(session: AsyncSession) -> tuple:
        access = await _query_broker_access(session, user_id=scope.user_id, broker_id=scope.broker_id)  # type: ignore[arg-type]
        if access is None:
            raise ValueError(f"user {scope.user_id} has no BrokerUserAccess for broker {scope.broker_id}; cannot say who the user is for it")
        return access

    role, share = await context.db_resource(_BROKER_ACCESS_RESOURCE, _loader)
    stake = effective_share(role, share) if role == "OWNER" else None
    return BrokerOwnershipNote(role=role, owner_stake_ratio=stake, amounts_basis="whole_broker", explanation=_OWNERSHIP_EXPLANATIONS[role])


async def _build_broker_provenance(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerProvenancePayload:
    scope = _require_broker_scope(context)
    return BrokerProvenancePayload(
        domain="broker",
        broker_id=scope.broker_id,
        target_currency=scope.target_currency,
        period_start=scope.period_start,
        period_end=scope.period_end,
        engine_source="PortfolioCalculationEngine via a single PortfolioService.get_report call per request, scoped to this broker",
        fifo_methodology="Lots are computed at runtime from the transactions, never stored, in two matching methods: first in, first out (FIFO) and last in, first out (LIFO). Each lot table gives both side by side, one row per lot, identified by the transaction that opened it; = in a lifo column means the same value as its fifo column. An asset with no exits (no sale, no transfer out, no downward adjustment) has the same lots in both. Which method, if either, the user's tax rules use depends on the country and the regime. A transfer in opens a lot at this broker on the transfer date, at the cost the transfer carries: the original purchase date is not shown here.",
        valuation_semantics="wac_per_unit and open_cost_basis are the historical Weighted Average Cost in the target currency: each acquisition is converted at the exchange rate of its own date, so the cost does not move with later rates, and an acquisition recorded without a cost basis adds quantity at zero cost; a REWARD (tokens received in kind, e.g. staking) is an acquisition at its value on receipt, also counted as income, and moves no cash; realized P&L compares each sale's proceeds, or the value an outgoing ADJUSTMENT hands over at its cost basis, converted at its date, with that cost. Lot original_cost/residual_cost_basis are converted at the lot opening date. A lot opened by an acquisition recorded without a cost basis has an unknown cost: its cost and gain figures are null, while the weighted average cost counts its quantity at zero cost. current_value/current_price/open_value are mark-to-market via the valuation hierarchy (MARKET_PRICE > LAST_TRADE_PRICE > ESTIMATED_AT_COST > MISSING) at the valuation date's rate, so unrealized P&L includes the exchange-rate effect; ESTIMATED_AT_COST (no market quote, no BUY or SELL) counts the book cost instead, with no current_price or unit_price and no unrealized P&L. An ADJUSTMENT is never a price.",
        ownership=await _build_ownership_note(context, scope),
        notes=[
            ProvenanceNote(subject="currency", text=f"All monetary amounts are expressed in {scope.target_currency}."),
            ProvenanceNote(subject="period", text=f"Period is inclusive [{scope.period_start.isoformat()}, {scope.period_end.isoformat()}]; snapshot_as_of == period_end."),
            ProvenanceNote(subject="scope", text="Scoped to the selected broker only."),
            ProvenanceNote(subject="empty_data", text="An empty broker (no holdings, no lots, no transactions) is valid successfully-built data, not a source failure."),
        ],
    )


# =============================================================================
# broker.performance
# =============================================================================


class BrokerPerformancePayload(PeriodBoundedModel):
    broker_id: int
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
    contributors: list[ContributionRow] = Field(default_factory=list)


def _build_performance_buckets(scope: BuildScope, history: Sequence[PortfolioHistoryPoint]) -> list[PerformanceBucketRow]:
    return list(
        build_performance_bucket_rows(
            history,
            build_uniform_performance_buckets(scope),
            currency_code=scope.target_currency,
        )
    )


async def _build_broker_performance(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerPerformancePayload:
    scope = _require_broker_scope(context)
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    contribution = report.positions_contribution
    buckets = _build_performance_buckets(scope, report.history or [])
    contributors = map_contribution_rows(contribution.positions, currency_code=scope.target_currency) if contribution is not None else []
    currency_code = scope.target_currency
    return BrokerPerformancePayload(
        broker_id=scope.broker_id,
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
        contributors=contributors,
    )


# =============================================================================
# broker.flows_income_costs
# =============================================================================


class BrokerFlowsIncomeCostsPayload(PeriodBoundedModel):
    broker_id: int
    target_currency: CurrencyCode
    total_deposited: Currency | None = None
    total_withdrawn: Currency | None = None
    net_deposited_capital: Currency | None = None
    period_net_flows: Currency | None = None
    period_income: Currency | None = None
    period_fees: Currency | None = None
    period_taxes: Currency | None = None
    period_fees_taxes: Currency | None = None
    unallocated: list[UnallocatedRow] = Field(default_factory=list)
    effects: list[EffectRow] = Field(default_factory=list, description="Income and cost non-position period effects, combined (broker view keeps them together, unlike the split Portfolio flows_income/fees_taxes pair).")


async def _build_broker_flows_income_costs(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerFlowsIncomeCostsPayload:
    scope = _require_broker_scope(context)
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    contribution = report.positions_contribution
    currency_code = scope.target_currency
    unallocated = sort_unallocated([map_unallocated_row(item, currency_code=currency_code) for item in contribution.unallocated]) if contribution is not None else []
    effects = sort_effects([map_effect_row(item, currency_code=currency_code) for item in contribution.other_effects]) if contribution is not None else []
    return BrokerFlowsIncomeCostsPayload(
        broker_id=scope.broker_id,
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=currency_code,
        total_deposited=summary.total_deposited if summary else None,
        total_withdrawn=summary.total_withdrawn if summary else None,
        net_deposited_capital=summary.net_deposited_capital if summary else None,
        period_net_flows=summary.period_net_flows if summary else None,
        period_income=summary.period_income if summary else None,
        period_fees=summary.period_fees if summary else None,
        period_taxes=summary.period_taxes if summary else None,
        period_fees_taxes=summary.period_fees_taxes if summary else None,
        unallocated=unallocated,
        effects=effects,
    )


# =============================================================================
# broker.reconciliation (depends on broker.flows_income_costs)
# =============================================================================


class BrokerReconciliationPayload(PeriodBoundedModel):
    broker_id: int
    target_currency: CurrencyCode
    period_pnl: Currency | None = None
    period_unrealized_gain_loss_delta: Currency | None = None
    period_realized_gain_loss: Currency | None = None
    period_income: Currency | None = None
    period_fees_taxes: Currency | None = None
    period_other_result: Currency | None = None
    reconciled: bool | None = None
    residual: Currency | None = None


async def _build_broker_reconciliation(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerReconciliationPayload:
    scope = _require_broker_scope(context)
    # `dependencies["broker.flows_income_costs"]` is guaranteed already-built by
    # the frozen catalog wiring; reconciliation is validated straight from the
    # shared (memoized) PortfolioReportResponse resource's own engine fields.
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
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
    return BrokerReconciliationPayload(
        broker_id=scope.broker_id,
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
# broker.fifo_summary / broker.fifo_lots
# =============================================================================


async def _broker_lot_tables(context: BuildContext, scope: BuildScope) -> LotTables:
    """The broker's lot tables in both matching methods (EX-B1), and the Assets whose lot reconstruction FAILED (J-12)."""
    lots_resource = await load_lots_results(context, scope, BROKER_LOTS_RESULTS_RESOURCE)
    assets_meta = await _load_broker_asset_metadata(context, sorted(lots_resource.by_asset_id))
    return build_lot_tables(lots_resource, assets_meta, cutoff=scope.period_start, currency_code=scope.target_currency)


class BrokerFifoSummaryPayload(PeriodBoundedModel):
    """`asset_count` counts the Assets, one with owned and short lots once though it has two rows. An Asset whose lot reconstruction FAILED has no row: it is declared in
    `failed_lot_reconstructions`, and the scope totals are `None` while one is (`paired_fifo_scope_totals`). Every
    method-dependent figure is a FIFO/LIFO pair; `matching_methods` names the methods (EX-B1)."""

    broker_id: int
    target_currency: CurrencyCode
    matching_methods: list[str]
    cost_allocation_semantics: str
    short_lots_semantics: str | None = None
    asset_count: int
    total_open_lots: MethodPair[int] | None
    total_partial_lots: MethodPair[int] | None
    total_closed_lots: MethodPair[int] | None
    total_residual_cost_basis: MoneyPair | None
    # Always present, 0 included, like `unavailable_amount_lot_count`: the trace a reader needs to know the scope is whole.
    failed_reconstruction_asset_count: int = Field(..., ge=0)
    failed_lot_reconstructions: list[FifoFailedReconstructionRow] = Field(default_factory=list)
    assets: list[PairedFifoAssetSummaryRow] = Field(default_factory=list)


async def _build_broker_fifo_summary(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerFifoSummaryPayload:
    scope = _require_broker_scope(context)
    tables = await _broker_lot_tables(context, scope)
    return BrokerFifoSummaryPayload(
        broker_id=scope.broker_id,
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=scope.target_currency,
        matching_methods=matching_method_names(),
        cost_allocation_semantics="Fees and taxes are amounts deterministically allocated to lots, in each matching method. Broker-level unallocated costs are excluded and must be read from broker flows/cost-efficiency evidence. " + ORPHAN_AMOUNTS_SEMANTICS,
        short_lots_semantics=tables.short_lots_semantics,
        asset_count=tables.asset_count,
        **tables.scope_totals,
        failed_reconstruction_asset_count=len(tables.failed_rows),
        failed_lot_reconstructions=tables.failed_rows,
        assets=tables.assets,
    )


class BrokerFifoLotsPayload(PeriodBoundedModel):
    broker_id: int
    target_currency: CurrencyCode
    matching_methods: list[str]
    cost_allocation_semantics: str
    lot_count: int
    # Always present, 0 included: a compact table drops a column that is null in every row,
    # so this count is the trace that those amounts are unavailable (a missing FX rate), in either method.
    unavailable_amount_lot_count: int = Field(..., ge=0)
    # An Asset whose lot reconstruction FAILED exports no lot row: declared here, always present (J-12).
    failed_reconstruction_asset_count: int = Field(..., ge=0)
    failed_lot_reconstructions: list[FifoFailedReconstructionRow] = Field(default_factory=list)
    lots: list[PairedFifoLotRow] = Field(default_factory=list)


async def _build_broker_fifo_lots(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerFifoLotsPayload:
    scope = _require_broker_scope(context)
    tables = await _broker_lot_tables(context, scope)
    return BrokerFifoLotsPayload(
        broker_id=scope.broker_id,
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=scope.target_currency,
        matching_methods=matching_method_names(),
        cost_allocation_semantics="Lot fees and taxes include only deterministically allocated costs. Broker-level unallocated costs are excluded and must not be interpreted as recorded zero.",
        lot_count=len(tables.lots),
        unavailable_amount_lot_count=count_unavailable_amount_lots(tables.lots),
        failed_reconstruction_asset_count=len(tables.failed_rows),
        failed_lot_reconstructions=tables.failed_rows,
        lots=tables.lots,
    )


# =============================================================================
# ComponentSpec wiring (mirrors backend.app.services.ai_export.components.catalog exactly)
# =============================================================================

BROKER_SUMMARY_COMPONENT = ComponentSpec(
    component_id="broker.summary",
    version=1,
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerSummaryPayload,
    builder=_build_broker_summary,
    period_behavior=PeriodBehavior.AS_OF,
)

BROKER_POSITIONS_COMPONENT = ComponentSpec(
    component_id="broker.positions",
    version=3,  # v2 (J-17): a holding valued at cost has no unit_price; v3 (EX-B2): unit_price is the quoted price; v3 too (SH-6): direction
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerPositionsPayload,
    builder=_build_broker_positions,
    period_behavior=PeriodBehavior.AS_OF,
)

BROKER_ALLOCATION_CONCENTRATION_COMPONENT = ComponentSpec(
    component_id="broker.allocation_concentration",
    version=1,
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerAllocationConcentrationPayload,
    builder=_build_broker_allocation_concentration,
    dependencies=("broker.positions",),
    period_behavior=PeriodBehavior.AS_OF,
)

BROKER_PROVENANCE_COMPONENT = ComponentSpec(
    component_id="broker.provenance",
    # v3 (J-17): the valuation hierarchy includes ESTIMATED_AT_COST; v4 (79 STK-5): a REWARD is an acquisition at its value
    # on receipt; v5 (EX-B1): the lot methodology names FIFO and LIFO side by side
    version=5,
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerProvenancePayload,
    builder=_build_broker_provenance,
    period_behavior=PeriodBehavior.NONE,
)

BROKER_PERFORMANCE_COMPONENT = ComponentSpec(
    component_id="broker.performance",
    version=2,  # v2 (TJ-P0b): the index and the return start from the period's opening, 0, not from its first point; v2 too (SH-6): direction
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerPerformancePayload,
    builder=_build_broker_performance,
    period_behavior=PeriodBehavior.WINDOWED,
)

BROKER_FLOWS_INCOME_COSTS_COMPONENT = ComponentSpec(
    component_id="broker.flows_income_costs",
    version=2,  # v2 (F-AI b): a `code` on every effect row, `fx_on_cash` for the exchange result on foreign cash
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerFlowsIncomeCostsPayload,
    builder=_build_broker_flows_income_costs,
    period_behavior=PeriodBehavior.WINDOWED,
)

BROKER_RECONCILIATION_COMPONENT = ComponentSpec(
    component_id="broker.reconciliation",
    version=2,  # v2 (C-53): reconciled tolerates conversion dust
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerReconciliationPayload,
    builder=_build_broker_reconciliation,
    dependencies=("broker.flows_income_costs",),
    period_behavior=PeriodBehavior.WINDOWED,
)

BROKER_FIFO_SUMMARY_COMPONENT = ComponentSpec(
    component_id="broker.fifo_summary",
    # v2 (B3b): unvalued lot amounts are null; v3 (MF-E, T-B8): open value and unrealized P&L sum the same lots, and
    # (J-12) a FAILED lot reconstruction is declared, never summed — still v3, at most +1 over v1.2.1; v4 (EX-B1): FIFO and
    # LIFO side by side, matching_methods; v4 too (SH-6): a row per direction
    version=4,
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerFifoSummaryPayload,
    builder=_build_broker_fifo_summary,
    period_behavior=PeriodBehavior.WINDOWED,
)

BROKER_FIFO_LOTS_COMPONENT = ComponentSpec(
    component_id="broker.fifo_lots",
    # v2 (B3b): unvalued lot amounts are null; v3 (J-12): a FAILED lot reconstruction is declared, no lot row; v4 (EX-B1):
    # FIFO and LIFO side by side
    version=4,
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerFifoLotsPayload,
    builder=_build_broker_fifo_lots,
    dependencies=("broker.fifo_summary",),
    period_behavior=PeriodBehavior.WINDOWED,
)

BROKER_FINANCIAL_COMPONENTS: tuple[ComponentSpec, ...] = (
    BROKER_SUMMARY_COMPONENT,
    BROKER_POSITIONS_COMPONENT,
    BROKER_ALLOCATION_CONCENTRATION_COMPONENT,
    BROKER_PROVENANCE_COMPONENT,
    BROKER_PERFORMANCE_COMPONENT,
    BROKER_FLOWS_INCOME_COSTS_COMPONENT,
    BROKER_RECONCILIATION_COMPONENT,
    BROKER_FIFO_SUMMARY_COMPONENT,
    BROKER_FIFO_LOTS_COMPONENT,
)

__all__ = [
    "BROKER_ALLOCATION_CONCENTRATION_COMPONENT",
    "BROKER_FIFO_LOTS_COMPONENT",
    "BROKER_FIFO_SUMMARY_COMPONENT",
    "BROKER_FINANCIAL_COMPONENTS",
    "BROKER_FLOWS_INCOME_COSTS_COMPONENT",
    "BROKER_PERFORMANCE_COMPONENT",
    "BROKER_POSITIONS_COMPONENT",
    "BROKER_PROVENANCE_COMPONENT",
    "BROKER_RECONCILIATION_COMPONENT",
    "BROKER_SUMMARY_COMPONENT",
    "BrokerAllocationConcentrationPayload",
    "BrokerFifoLotsPayload",
    "BrokerFifoSummaryPayload",
    "BrokerFlowsIncomeCostsPayload",
    "BrokerPerformancePayload",
    "BrokerPositionsPayload",
    "BrokerProvenancePayload",
    "BrokerReconciliationPayload",
    "BrokerSummaryPayload",
    "ProvenanceNote",
]
