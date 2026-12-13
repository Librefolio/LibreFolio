"""Internal granular datasets plus the compact public AI Export V1 catalog.

Dataset IDs and domains are frozen per the refinement plan
(`plan-phase00AiExportRefinementImplementation.prompt.md`, section 4):

    portfolio.overview, portfolio.performance_flows, portfolio.technical,
    portfolio.fifo, portfolio.all_data,
    broker.overview, broker.performance_flows, broker.technical, broker.fifo,
    broker.all_data,
    asset.overview, asset.position_performance, asset.market_technical,
    asset.all_data,
    fx.overview, fx.market_technical, fx.direct_exposure, fx.all_data

All 18 datasets support Compact/Standard/Full. Every `*.all_data` dataset is
computed from its domain's non-`all_data` siblings via `build_all_data_dataset`
(declarative union, never a bespoke builder).

Component composition (required/optional component IDs) is this workstream's own
foundation design choice - only the dataset IDs/domains/detail-level support are
frozen by the plan; the component-level breakdown will be extended by workstreams
E1 (Portfolio/Broker) and E2 (Asset/FX) without changing dataset IDs.

Requiredness follows the approved architecture review: provenance/semantics
sections are required for every overview dataset, reconciliation is required for
every performance dataset, portfolio/broker technical breadth is required, FX/Asset
technical states/events are required, and FX exposure provenance is required.
Empty results from any of these remain a valid success (see
`backend.app.services.ai_export.dependencies` module docstring) - they are never
promoted to errors. The single deliberately-optional exception is
`asset.lot_detail` ("if useful" lot-level detail on top of aggregate position
performance).
"""

from __future__ import annotations

from backend.app.schemas.ai_export_runtime import AI_EXPORT_SELECTION_VERSION
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.types import ALL_DETAIL_LEVELS, Domain, PeriodBehavior
from backend.app.services.ai_export.datasets.spec import DatasetRegistry, DatasetRegistryError, DatasetSpec, build_all_data_dataset

EXPECTED_DATASET_COUNT = 42
EXPECTED_PUBLIC_DATASET_COUNT = 8

# -- Portfolio ------------------------------------------------------------------

PORTFOLIO_OVERVIEW = DatasetSpec(
    dataset_id="portfolio.overview",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.overview.display",
    description_i18n_key="aiExport.dataset.portfolio.overview.description",
    icon="layout-dashboard",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.summary", "portfolio.positions", "portfolio.allocations_cash", "portfolio.provenance"),
    optional_component_ids=(),
    section_order=("portfolio.summary", "portfolio.positions", "portfolio.allocations_cash", "portfolio.provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_PERFORMANCE_FLOWS = DatasetSpec(
    dataset_id="portfolio.performance_flows",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.performance_flows.display",
    description_i18n_key="aiExport.dataset.portfolio.performance_flows.description",
    icon="trending-up",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.performance", "portfolio.flows_income", "portfolio.fees_taxes", "portfolio.reconciliation"),
    optional_component_ids=(),
    section_order=("portfolio.performance", "portfolio.flows_income", "portfolio.fees_taxes", "portfolio.reconciliation"),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_TECHNICAL = DatasetSpec(
    dataset_id="portfolio.technical",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.technical.display",
    description_i18n_key="aiExport.dataset.portfolio.technical.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.technical_coverage", "portfolio.technical_prices", "portfolio.technical_indicators", "portfolio.technical_events", "portfolio.technical_breadth"),
    optional_component_ids=(),
    section_order=("portfolio.technical_coverage", "portfolio.technical_prices", "portfolio.technical_indicators", "portfolio.technical_events", "portfolio.technical_breadth"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_FIFO = DatasetSpec(
    dataset_id="portfolio.fifo",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.fifo.display",
    description_i18n_key="aiExport.dataset.portfolio.fifo.description",
    icon="list-ordered",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.fifo_summary", "portfolio.fifo_lots"),
    optional_component_ids=(),
    section_order=("portfolio.fifo_summary", "portfolio.fifo_lots"),
    technical_requirements=("requires_lots_analysis_service",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_TECHNICAL_SUMMARY = DatasetSpec(
    dataset_id="portfolio.technical_summary",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.technical_summary.display",
    description_i18n_key="aiExport.dataset.portfolio.technical_summary.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.technical_coverage", "portfolio.technical_breadth", "portfolio.event_digest"),
    optional_component_ids=(),
    section_order=("portfolio.technical_coverage", "portfolio.technical_breadth", "portfolio.event_digest"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_ASSET_SNAPSHOT = DatasetSpec(
    dataset_id="portfolio.asset_snapshot",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.asset_snapshot.display",
    description_i18n_key="aiExport.dataset.portfolio.asset_snapshot.description",
    icon="coins",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.technical_coverage", "portfolio.asset_market_context", "portfolio.asset_drawdown_snapshot"),
    optional_component_ids=(),
    section_order=("portfolio.technical_coverage", "portfolio.asset_market_context", "portfolio.asset_drawdown_snapshot"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_ASSET_COMPARISON = DatasetSpec(
    dataset_id="portfolio.asset_comparison",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.asset_comparison.display",
    description_i18n_key="aiExport.dataset.portfolio.asset_comparison.description",
    icon="scale",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.technical_coverage", "portfolio.asset_market_context", "portfolio.technical_breadth", "portfolio.context_events"),
    optional_component_ids=(),
    section_order=("portfolio.technical_coverage", "portfolio.asset_market_context", "portfolio.technical_breadth", "portfolio.context_events"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_DRAWDOWN_CONTEXT = DatasetSpec(
    dataset_id="portfolio.drawdown_context",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.drawdown_context.display",
    description_i18n_key="aiExport.dataset.portfolio.drawdown_context.description",
    icon="trending-down",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.drawdown_summary",),
    optional_component_ids=(),
    section_order=("portfolio.drawdown_summary",),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

# 78 L8a: the risk evidence of today's holdings, required by portfolio.protection_strategies. AS_OF: the measures
# have their own 12-month window up to the snapshot date, whatever the AI period (`components/risk_evidence.py`).
PORTFOLIO_RISK_EVIDENCE = DatasetSpec(
    dataset_id="portfolio.risk_evidence",
    version=2,  # every internal dataset of the V2 catalog is at version 2
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.risk_evidence.display",
    description_i18n_key="aiExport.dataset.portfolio.risk_evidence.description",
    icon="shield",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.risk_concentration", "portfolio.tail_risk", "portfolio.correlated_pairs"),
    optional_component_ids=(),
    section_order=("portfolio.risk_concentration", "portfolio.tail_risk", "portfolio.correlated_pairs"),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

# 78 R4: the recent volatility beside the long one, for «Market regime and risk management» (78 R2) only. AS_OF, like
# the risk evidence: its windows end at the snapshot date, whatever the AI period (`components/recent_volatility.py`).
PORTFOLIO_VOLATILITY_EVIDENCE = DatasetSpec(
    dataset_id="portfolio.volatility_evidence",
    version=2,  # every internal dataset of the V2 catalog is at version 2
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.volatility_evidence.display",
    description_i18n_key="aiExport.dataset.portfolio.volatility_evidence.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.recent_volatility",),
    optional_component_ids=(),
    section_order=("portfolio.recent_volatility",),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

PORTFOLIO_INCOME_EVIDENCE = DatasetSpec(
    dataset_id="portfolio.income_evidence",
    version=2,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.income_evidence.display",
    description_i18n_key="aiExport.dataset.portfolio.income_evidence.description",
    icon="banknote",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=("portfolio.income_timeline",),
    optional_component_ids=(),
    section_order=("portfolio.income_timeline",),
    technical_requirements=(),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

# -- Broker -----------------------------------------------------------------------
# Every dataset of the broker domain ends with `broker.provenance`: it carries the user's role, stake and the amounts
# basis (AIX-TOP, developer 04/11/2026). Last, not first - it only has to be there. A composition that asks for several
# of them keeps one copy (the composer dedups by component id and version).


BROKER_OVERVIEW = DatasetSpec(
    dataset_id="broker.overview",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.overview.display",
    description_i18n_key="aiExport.dataset.broker.overview.description",
    icon="landmark",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.summary", "broker.positions", "broker.allocation_concentration", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.summary", "broker.positions", "broker.allocation_concentration", "broker.provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_PERFORMANCE_FLOWS = DatasetSpec(
    dataset_id="broker.performance_flows",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.performance_flows.display",
    description_i18n_key="aiExport.dataset.broker.performance_flows.description",
    icon="trending-up",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.performance", "broker.flows_income_costs", "broker.reconciliation", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.performance", "broker.flows_income_costs", "broker.reconciliation", "broker.provenance"),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_TECHNICAL = DatasetSpec(
    dataset_id="broker.technical",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.technical.display",
    description_i18n_key="aiExport.dataset.broker.technical.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.technical_coverage", "broker.technical_indicators", "broker.technical_events", "broker.technical_breadth", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.technical_coverage", "broker.technical_indicators", "broker.technical_events", "broker.technical_breadth", "broker.provenance"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_FIFO = DatasetSpec(
    dataset_id="broker.fifo",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.fifo.display",
    description_i18n_key="aiExport.dataset.broker.fifo.description",
    icon="list-ordered",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.fifo_summary", "broker.fifo_lots", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.fifo_summary", "broker.fifo_lots", "broker.provenance"),
    technical_requirements=("requires_lots_analysis_service",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_TECHNICAL_SUMMARY = DatasetSpec(
    dataset_id="broker.technical_summary",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.technical_summary.display",
    description_i18n_key="aiExport.dataset.broker.technical_summary.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.technical_coverage", "broker.technical_breadth", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.technical_coverage", "broker.technical_breadth", "broker.provenance"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_ASSET_COMPARISON = DatasetSpec(
    dataset_id="broker.asset_comparison",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.asset_comparison.display",
    description_i18n_key="aiExport.dataset.broker.asset_comparison.description",
    icon="scale",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.technical_coverage", "broker.asset_market_context", "broker.technical_breadth", "broker.context_events", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.technical_coverage", "broker.asset_market_context", "broker.technical_breadth", "broker.context_events", "broker.provenance"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_DRAWDOWN_CONTEXT = DatasetSpec(
    dataset_id="broker.drawdown_context",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.drawdown_context.display",
    description_i18n_key="aiExport.dataset.broker.drawdown_context.description",
    icon="trending-down",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.drawdown_summary", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.drawdown_summary", "broker.provenance"),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_CONCENTRATION_EVIDENCE = DatasetSpec(
    dataset_id="broker.concentration_evidence",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.concentration_evidence.display",
    description_i18n_key="aiExport.dataset.broker.concentration_evidence.description",
    icon="target",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.concentration_context", "broker.provenance"),
    optional_component_ids=("broker.concentration_comparison",),
    section_order=("broker.concentration_context", "broker.concentration_comparison", "broker.provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

BROKER_COST_EFFICIENCY_EVIDENCE = DatasetSpec(
    dataset_id="broker.cost_efficiency_evidence",
    version=2,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.cost_efficiency_evidence.display",
    description_i18n_key="aiExport.dataset.broker.cost_efficiency_evidence.description",
    icon="receipt",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=("broker.cost_efficiency", "broker.provenance"),
    optional_component_ids=(),
    section_order=("broker.cost_efficiency", "broker.provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

# -- Asset ----------------------------------------------------------------------

ASSET_OVERVIEW = DatasetSpec(
    dataset_id="asset.overview",
    version=2,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.overview.display",
    description_i18n_key="aiExport.dataset.asset.overview.description",
    icon="coins",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=("asset.identity", "asset.profile", "asset.market_snapshot", "asset.position_scope", "asset.provenance"),
    optional_component_ids=(),
    section_order=("asset.identity", "asset.profile", "asset.market_snapshot", "asset.position_scope", "asset.provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

ASSET_POSITION_PERFORMANCE = DatasetSpec(
    dataset_id="asset.position_performance",
    version=2,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.position_performance.display",
    description_i18n_key="aiExport.dataset.asset.position_performance.description",
    icon="wallet",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=("asset.positions_by_broker", "asset.cost_value_pl", "asset.performance"),
    # asset.lot_detail is deliberately the sole optional component in this catalog
    # (per architecture review: lot-level detail is "if useful" on top of the
    # required aggregate cost/value/P&L/performance sections).
    optional_component_ids=("asset.lot_detail",),
    section_order=("asset.positions_by_broker", "asset.cost_value_pl", "asset.performance", "asset.lot_detail"),
    technical_requirements=("requires_lots_analysis_service",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

ASSET_MARKET_TECHNICAL = DatasetSpec(
    dataset_id="asset.market_technical",
    version=2,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.market_technical.display",
    description_i18n_key="aiExport.dataset.asset.market_technical.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=("asset.technical_coverage", "asset.ohlc_returns", "asset.indicators", "asset.states_events"),
    optional_component_ids=(),
    section_order=("asset.technical_coverage", "asset.ohlc_returns", "asset.indicators", "asset.states_events"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

ASSET_POSITION_CONTEXT = DatasetSpec(
    dataset_id="asset.position_context",
    version=2,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.position_context.display",
    description_i18n_key="aiExport.dataset.asset.position_context.description",
    icon="wallet",
    applicability_code="requires_position",
    applicable_pages=("asset",),
    required_component_ids=("asset.technical_coverage", "asset.position_market_context"),
    optional_component_ids=(),
    section_order=("asset.technical_coverage", "asset.position_market_context"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

ASSET_DRAWDOWN_CONTEXT = DatasetSpec(
    dataset_id="asset.drawdown_context",
    version=2,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.drawdown_context.display",
    description_i18n_key="aiExport.dataset.asset.drawdown_context.description",
    icon="trending-down",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=("asset.drawdown_summary",),
    optional_component_ids=(),
    section_order=("asset.drawdown_summary",),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

# -- FX ---------------------------------------------------------------------------

FX_OVERVIEW = DatasetSpec(
    dataset_id="fx.overview",
    version=2,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.overview.display",
    description_i18n_key="aiExport.dataset.fx.overview.description",
    icon="arrow-left-right",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=("fx.pair_identity", "fx.current_rate", "fx.conversion_provenance"),
    optional_component_ids=(),
    section_order=("fx.pair_identity", "fx.current_rate", "fx.conversion_provenance"),
    technical_requirements=(),
    period_semantics=PeriodBehavior.AS_OF,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

FX_MARKET_TECHNICAL = DatasetSpec(
    dataset_id="fx.market_technical",
    version=2,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.market_technical.display",
    description_i18n_key="aiExport.dataset.fx.market_technical.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=("fx.technical_coverage", "fx.rate_ohlc", "fx.returns_volatility", "fx.indicators", "fx.states_events"),
    optional_component_ids=(),
    section_order=("fx.technical_coverage", "fx.rate_ohlc", "fx.returns_volatility", "fx.indicators", "fx.states_events"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

FX_DIRECT_EXPOSURE = DatasetSpec(
    dataset_id="fx.direct_exposure",
    version=2,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.direct_exposure.display",
    description_i18n_key="aiExport.dataset.fx.direct_exposure.description",
    icon="scale",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    # Binding semantics: this capability is statically declared in the catalog
    # regardless of whether any given request actually has FX exposure. A request
    # for a portfolio with no foreign-currency positions must still succeed with an
    # empty payload (component build succeeds, data is simply empty) - it must
    # never surface as an error/503; that is a build *failure*, not an *absence of
    # exposure*. Whether "no exposure" makes an analysis inapplicable is a separate,
    # higher-level applicability concern (future 422), not decided here.
    required_component_ids=("fx.exposure_base_quote", "fx.exposure_provenance"),
    optional_component_ids=(),
    section_order=("fx.exposure_base_quote", "fx.exposure_provenance"),
    technical_requirements=("requires_fx_conversions",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

FX_MARKET_CONTEXT = DatasetSpec(
    dataset_id="fx.market_context",
    version=2,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.market_context.display",
    description_i18n_key="aiExport.dataset.fx.market_context.description",
    icon="arrow-left-right",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=("fx.technical_coverage", "fx.market_summary"),
    optional_component_ids=(),
    section_order=("fx.technical_coverage", "fx.market_summary"),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)

FX_CONVERSION_TIMING_CONTEXT = DatasetSpec(
    dataset_id="fx.conversion_timing_context",
    version=2,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.conversion_timing_context.display",
    description_i18n_key="aiExport.dataset.fx.conversion_timing_context.description",
    icon="clock",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=("fx.timing_context",),
    optional_component_ids=(),
    section_order=("fx.timing_context",),
    technical_requirements=("requires_price_history",),
    period_semantics=PeriodBehavior.WINDOWED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
)


# -- Public Catalog V1 -----------------------------------------------------------

PORTFOLIO_OVERVIEW_AND_HISTORY = DatasetSpec(
    dataset_id="portfolio.overview_and_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.overview_and_history.display",
    description_i18n_key="aiExport.dataset.portfolio.overview_and_history.description",
    icon="layout-dashboard",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=(
        "portfolio.summary",
        "portfolio.positions",
        "portfolio.allocations_cash",
        "portfolio.performance",
        "portfolio.flows_income",
        "portfolio.fees_taxes",
        "portfolio.reconciliation",
        "portfolio.provenance",
    ),
    optional_component_ids=(
        "portfolio.income_timeline",
        "portfolio.fifo_summary",
        "portfolio.technical_coverage",
        "portfolio.asset_market_context",
        "portfolio.asset_drawdown_snapshot",
        "portfolio.drawdown_summary",
    ),
    section_order=(
        "portfolio.summary",
        "portfolio.positions",
        "portfolio.allocations_cash",
        "portfolio.performance",
        "portfolio.flows_income",
        "portfolio.fees_taxes",
        "portfolio.reconciliation",
        "portfolio.income_timeline",
        "portfolio.fifo_summary",
        "portfolio.technical_coverage",
        "portfolio.asset_market_context",
        "portfolio.asset_drawdown_snapshot",
        "portfolio.drawdown_summary",
        "portfolio.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

PORTFOLIO_ASSET_HISTORY = DatasetSpec(
    dataset_id="portfolio.asset_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.PORTFOLIO,
    display_i18n_key="aiExport.dataset.portfolio.asset_history.display",
    description_i18n_key="aiExport.dataset.portfolio.asset_history.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("dashboard",),
    required_component_ids=(
        "portfolio.technical_coverage",
        "portfolio.technical_prices",
        "portfolio.technical_indicators",
        "portfolio.technical_events",
        "portfolio.technical_breadth",
        "portfolio.provenance",
    ),
    optional_component_ids=(),
    section_order=(
        "portfolio.technical_coverage",
        "portfolio.technical_prices",
        "portfolio.technical_indicators",
        "portfolio.technical_events",
        "portfolio.technical_breadth",
        "portfolio.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

BROKER_OVERVIEW_AND_HISTORY = DatasetSpec(
    dataset_id="broker.overview_and_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.overview_and_history.display",
    description_i18n_key="aiExport.dataset.broker.overview_and_history.description",
    icon="landmark",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=(
        "broker.summary",
        "broker.positions",
        "broker.allocation_concentration",
        "broker.performance",
        "broker.flows_income_costs",
        "broker.reconciliation",
        "broker.concentration_context",
        "broker.cost_efficiency",
        "broker.provenance",
    ),
    optional_component_ids=(
        "broker.concentration_comparison",
        "broker.fifo_summary",
        "broker.technical_coverage",
        "broker.asset_market_context",
        "broker.drawdown_summary",
    ),
    section_order=(
        "broker.summary",
        "broker.positions",
        "broker.allocation_concentration",
        "broker.performance",
        "broker.flows_income_costs",
        "broker.reconciliation",
        "broker.concentration_context",
        "broker.concentration_comparison",
        "broker.cost_efficiency",
        "broker.fifo_summary",
        "broker.technical_coverage",
        "broker.asset_market_context",
        "broker.drawdown_summary",
        "broker.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

BROKER_ASSET_HISTORY = DatasetSpec(
    dataset_id="broker.asset_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.BROKER,
    display_i18n_key="aiExport.dataset.broker.asset_history.display",
    description_i18n_key="aiExport.dataset.broker.asset_history.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("broker",),
    required_component_ids=(
        "broker.technical_coverage",
        "broker.technical_prices",
        "broker.technical_indicators",
        "broker.technical_events",
        "broker.technical_breadth",
        "broker.provenance",
    ),
    optional_component_ids=(),
    section_order=(
        "broker.technical_coverage",
        "broker.technical_prices",
        "broker.technical_indicators",
        "broker.technical_events",
        "broker.technical_breadth",
        "broker.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

ASSET_POSITION_AND_HISTORY = DatasetSpec(
    dataset_id="asset.position_and_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.position_and_history.display",
    description_i18n_key="aiExport.dataset.asset.position_and_history.description",
    icon="wallet",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=(
        "asset.identity",
        "asset.profile",
        "asset.market_snapshot",
        "asset.position_scope",
        "asset.positions_by_broker",
        "asset.cost_value_pl",
        "asset.performance",
        "asset.provenance",
    ),
    optional_component_ids=(
        "asset.technical_coverage",
        "asset.position_market_context",
        "asset.drawdown_summary",
        "asset.lot_detail",
    ),
    section_order=(
        "asset.identity",
        "asset.profile",
        "asset.market_snapshot",
        "asset.position_scope",
        "asset.positions_by_broker",
        "asset.cost_value_pl",
        "asset.performance",
        "asset.lot_detail",
        "asset.technical_coverage",
        "asset.position_market_context",
        "asset.drawdown_summary",
        "asset.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

ASSET_MARKET_HISTORY = DatasetSpec(
    dataset_id="asset.market_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.ASSET,
    display_i18n_key="aiExport.dataset.asset.market_history.display",
    description_i18n_key="aiExport.dataset.asset.market_history.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("asset",),
    required_component_ids=(
        "asset.identity",
        "asset.profile",
        "asset.market_snapshot",
        "asset.technical_coverage",
        "asset.ohlc_returns",
        "asset.indicators",
        "asset.states_events",
        "asset.drawdown_summary",
        "asset.provenance",
    ),
    optional_component_ids=(),
    section_order=(
        "asset.identity",
        "asset.profile",
        "asset.market_snapshot",
        "asset.technical_coverage",
        "asset.ohlc_returns",
        "asset.indicators",
        "asset.states_events",
        "asset.drawdown_summary",
        "asset.provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

FX_MARKET_AND_EXPOSURE = DatasetSpec(
    dataset_id="fx.market_and_exposure",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.market_and_exposure.display",
    description_i18n_key="aiExport.dataset.fx.market_and_exposure.description",
    icon="arrow-left-right",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=(
        "fx.pair_identity",
        "fx.current_rate",
        "fx.conversion_provenance",
        "fx.technical_coverage",
        "fx.market_summary",
        "fx.timing_context",
        "fx.exposure_base_quote",
        "fx.exposure_provenance",
    ),
    optional_component_ids=(),
    section_order=(
        "fx.pair_identity",
        "fx.current_rate",
        "fx.conversion_provenance",
        "fx.technical_coverage",
        "fx.market_summary",
        "fx.timing_context",
        "fx.exposure_base_quote",
        "fx.exposure_provenance",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_fx_conversions"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

FX_MARKET_HISTORY = DatasetSpec(
    dataset_id="fx.market_history",
    version=AI_EXPORT_SELECTION_VERSION,
    domain=Domain.FX,
    display_i18n_key="aiExport.dataset.fx.market_history.display",
    description_i18n_key="aiExport.dataset.fx.market_history.description",
    icon="activity",
    applicability_code="always_applicable",
    applicable_pages=("fx",),
    required_component_ids=(
        "fx.pair_identity",
        "fx.current_rate",
        "fx.conversion_provenance",
        "fx.technical_coverage",
        "fx.rate_ohlc",
        "fx.returns_volatility",
        "fx.indicators",
        "fx.states_events",
    ),
    optional_component_ids=(),
    section_order=(
        "fx.pair_identity",
        "fx.current_rate",
        "fx.conversion_provenance",
        "fx.technical_coverage",
        "fx.rate_ohlc",
        "fx.returns_volatility",
        "fx.indicators",
        "fx.states_events",
    ),
    technical_requirements=("requires_price_history", "requires_signal_plugins"),
    period_semantics=PeriodBehavior.AGGREGATED,
    supported_detail_levels=ALL_DETAIL_LEVELS,
    visibility=CatalogVisibility.PUBLIC,
)

PUBLIC_DATASETS: tuple[DatasetSpec, ...] = (
    PORTFOLIO_OVERVIEW_AND_HISTORY,
    PORTFOLIO_ASSET_HISTORY,
    BROKER_OVERVIEW_AND_HISTORY,
    BROKER_ASSET_HISTORY,
    ASSET_POSITION_AND_HISTORY,
    ASSET_MARKET_HISTORY,
    FX_MARKET_AND_EXPOSURE,
    FX_MARKET_HISTORY,
)

if len(PUBLIC_DATASETS) != EXPECTED_PUBLIC_DATASET_COUNT:
    raise DatasetRegistryError(f"PUBLIC_DATASETS must contain exactly {EXPECTED_PUBLIC_DATASET_COUNT} datasets, got {len(PUBLIC_DATASETS)}")


def _build_all_data_specs(component_registry: ComponentRegistry) -> tuple[DatasetSpec, DatasetSpec, DatasetSpec, DatasetSpec]:
    portfolio_all_data = build_all_data_dataset(
        dataset_id="portfolio.all_data",
        version=2,
        domain=Domain.PORTFOLIO,
        display_i18n_key="aiExport.dataset.portfolio.all_data.display",
        description_i18n_key="aiExport.dataset.portfolio.all_data.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=("dashboard",),
        technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
        period_semantics=PeriodBehavior.AGGREGATED,
        supported_detail_levels=ALL_DETAIL_LEVELS,
        source_specs=(PORTFOLIO_OVERVIEW, PORTFOLIO_PERFORMANCE_FLOWS, PORTFOLIO_TECHNICAL, PORTFOLIO_FIFO),
        component_registry=component_registry,
    )
    broker_all_data = build_all_data_dataset(
        dataset_id="broker.all_data",
        version=2,
        domain=Domain.BROKER,
        display_i18n_key="aiExport.dataset.broker.all_data.display",
        description_i18n_key="aiExport.dataset.broker.all_data.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=("broker",),
        technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
        period_semantics=PeriodBehavior.AGGREGATED,
        supported_detail_levels=ALL_DETAIL_LEVELS,
        source_specs=(BROKER_OVERVIEW, BROKER_PERFORMANCE_FLOWS, BROKER_TECHNICAL, BROKER_FIFO),
        component_registry=component_registry,
    )
    asset_all_data = build_all_data_dataset(
        dataset_id="asset.all_data",
        version=2,
        domain=Domain.ASSET,
        display_i18n_key="aiExport.dataset.asset.all_data.display",
        description_i18n_key="aiExport.dataset.asset.all_data.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=("asset",),
        technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_lots_analysis_service"),
        period_semantics=PeriodBehavior.AGGREGATED,
        supported_detail_levels=ALL_DETAIL_LEVELS,
        source_specs=(ASSET_OVERVIEW, ASSET_POSITION_PERFORMANCE, ASSET_MARKET_TECHNICAL),
        component_registry=component_registry,
    )
    fx_all_data = build_all_data_dataset(
        dataset_id="fx.all_data",
        version=2,
        domain=Domain.FX,
        display_i18n_key="aiExport.dataset.fx.all_data.display",
        description_i18n_key="aiExport.dataset.fx.all_data.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=("fx",),
        technical_requirements=("requires_price_history", "requires_signal_plugins", "requires_fx_conversions"),
        period_semantics=PeriodBehavior.AGGREGATED,
        supported_detail_levels=ALL_DETAIL_LEVELS,
        source_specs=(FX_OVERVIEW, FX_MARKET_TECHNICAL, FX_DIRECT_EXPOSURE),
        component_registry=component_registry,
    )
    return portfolio_all_data, broker_all_data, asset_all_data, fx_all_data


def build_dataset_registry(component_registry: ComponentRegistry | None = None) -> DatasetRegistry:
    """Build the V1 public and internal AI Export dataset registry."""
    registry = component_registry or build_component_registry()
    portfolio_all_data, broker_all_data, asset_all_data, fx_all_data = _build_all_data_specs(registry)
    specs = (
        *PUBLIC_DATASETS,
        PORTFOLIO_OVERVIEW,
        PORTFOLIO_PERFORMANCE_FLOWS,
        PORTFOLIO_TECHNICAL_SUMMARY,
        PORTFOLIO_ASSET_SNAPSHOT,
        PORTFOLIO_ASSET_COMPARISON,
        PORTFOLIO_DRAWDOWN_CONTEXT,
        PORTFOLIO_RISK_EVIDENCE,
        PORTFOLIO_VOLATILITY_EVIDENCE,
        PORTFOLIO_INCOME_EVIDENCE,
        PORTFOLIO_TECHNICAL,
        PORTFOLIO_FIFO,
        portfolio_all_data,
        BROKER_OVERVIEW,
        BROKER_PERFORMANCE_FLOWS,
        BROKER_TECHNICAL_SUMMARY,
        BROKER_ASSET_COMPARISON,
        BROKER_DRAWDOWN_CONTEXT,
        BROKER_CONCENTRATION_EVIDENCE,
        BROKER_COST_EFFICIENCY_EVIDENCE,
        BROKER_TECHNICAL,
        BROKER_FIFO,
        broker_all_data,
        ASSET_OVERVIEW,
        ASSET_POSITION_PERFORMANCE,
        ASSET_POSITION_CONTEXT,
        ASSET_DRAWDOWN_CONTEXT,
        ASSET_MARKET_TECHNICAL,
        asset_all_data,
        FX_OVERVIEW,
        FX_MARKET_CONTEXT,
        FX_CONVERSION_TIMING_CONTEXT,
        FX_MARKET_TECHNICAL,
        FX_DIRECT_EXPOSURE,
        fx_all_data,
    )
    if len(specs) != EXPECTED_DATASET_COUNT:
        raise DatasetRegistryError(f"dataset registry must contain exactly {EXPECTED_DATASET_COUNT} datasets, got {len(specs)}")
    return DatasetRegistry(specs, component_registry=registry)
