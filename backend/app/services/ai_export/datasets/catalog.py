"""The AI Export dataset catalog: the 8 public datasets and the 4 internal ones an analysis adds.

The public datasets (`PUBLIC_DATASETS`) are the ones a user selects: one general and one detailed dataset per domain.
The internal datasets are pieces of a catalog analysis, never selectable on their own (`runtime_service` refuses a
direct request): `portfolio.fifo` and `broker.fifo` (the lot rows of the fiscal lots), `portfolio.risk_evidence` (the
protection strategies and the market regime) and `portfolio.volatility_evidence` (the market regime). EX-P1 (developer,
15/12/2026) removed the 30 internal datasets of the old granular catalog: every component they carried that a user can
reach is in a public dataset.

All datasets support Compact/Standard/Full. Requiredness follows the approved architecture review: provenance and
semantics sections are required, reconciliation is required for every performance block, technical breadth and
states/events are required, and FX exposure provenance is required. Empty results from any of these remain a valid
success (see `backend.app.services.ai_export.dependencies` module docstring) - they are never promoted to errors.
"""

from __future__ import annotations

from backend.app.schemas.ai_export_runtime import AI_EXPORT_SELECTION_VERSION
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.types import ALL_DETAIL_LEVELS, Domain, PeriodBehavior
from backend.app.services.ai_export.datasets.spec import DatasetRegistry, DatasetRegistryError, DatasetSpec

EXPECTED_DATASET_COUNT = 12
EXPECTED_PUBLIC_DATASET_COUNT = 8

# -- Internal: the pieces an analysis adds ---------------------------------------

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

# Every dataset of the broker domain ends with `broker.provenance`: it carries the user's role, stake and the amounts
# basis (AIX-TOP, developer 04/11/2026). Last, not first - it only has to be there. A composition that asks for several
# of them keeps one copy (the composer dedups by component id and version).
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


def build_dataset_registry(component_registry: ComponentRegistry | None = None) -> DatasetRegistry:
    """Build the AI Export dataset registry: the 8 public datasets and the 4 internal ones an analysis adds."""
    registry = component_registry or build_component_registry()
    specs = (
        *PUBLIC_DATASETS,
        PORTFOLIO_RISK_EVIDENCE,
        PORTFOLIO_VOLATILITY_EVIDENCE,
        PORTFOLIO_FIFO,
        BROKER_FIFO,
    )
    if len(specs) != EXPECTED_DATASET_COUNT:
        raise DatasetRegistryError(f"dataset registry must contain exactly {EXPECTED_DATASET_COUNT} datasets, got {len(specs)}")
    return DatasetRegistry(specs, component_registry=registry)
