"""Public AI Export V1 analysis catalog.

The component runtime exposes thirteen task-oriented analyses. Granular datasets
remain internal composition blocks, but analyses themselves are public-only:
there is no second legacy analysis registry or profile catalog.
"""

from __future__ import annotations

from backend.app.schemas.ai_export_runtime import (
    AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION,
    AI_EXPORT_RESPONSE_CONTRACT_VERSION,
    AI_EXPORT_SELECTION_VERSION,
)
from backend.app.services.ai_export.analyses.spec import (
    AdditionalExportPeriod,
    AdditionalExportSuggestion,
    AnalysisRegistry,
    AnalysisRegistryError,
    AnalysisSpec,
    ToolSuggestion,
)
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.components.types import DetailLevel, Domain
from backend.app.services.ai_export.datasets.catalog import build_dataset_registry
from backend.app.services.ai_export.datasets.spec import DatasetRegistry

EXPECTED_ANALYSIS_COUNT = 13
EXPECTED_PUBLIC_ANALYSIS_COUNT = 13

_DOMAIN_PAGES: dict[Domain, tuple[str, ...]] = {
    Domain.PORTFOLIO: ("dashboard",),
    Domain.BROKER: ("broker",),
    Domain.ASSET: ("asset",),
    Domain.FX: ("fx",),
}


def _analysis(
    domain: Domain,
    suffix: str,
    *,
    icon: str,
    required: tuple[str, ...],
    optional: tuple[str, ...] = (),
    applicability_code: str = "always_applicable",
    suggestions: tuple[AdditionalExportSuggestion, ...] = (),
    tools: tuple[str, ...] = (),
    analyses: tuple[str, ...] = (),
    requires_acceptance: bool = False,
) -> AnalysisSpec:
    analysis_id = f"{domain.value}.{suffix}"
    return AnalysisSpec(
        analysis_id=analysis_id,
        version=AI_EXPORT_SELECTION_VERSION,
        domain=domain,
        display_i18n_key=f"aiExport.analysis.{analysis_id}.display",
        description_i18n_key=f"aiExport.analysis.{analysis_id}.description",
        icon=icon,
        applicability_code=applicability_code,
        applicable_pages=_DOMAIN_PAGES[domain],
        required_dataset_ids=required,
        optional_dataset_ids=optional,
        instruction_template_id=f"{analysis_id}.instructions",
        instruction_template_version=AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION,
        response_contract_id=f"{analysis_id}.response",
        response_contract_version=AI_EXPORT_RESPONSE_CONTRACT_VERSION,
        additional_export_suggestions=suggestions,
        suggested_tools=tuple(ToolSuggestion(tool_code=tool_code) for tool_code in tools),
        suggested_analyses=analyses,
        visibility=CatalogVisibility.PUBLIC,
        requires_acceptance=requires_acceptance,
    )


def _suggest(
    dataset_id: str,
    reason: str,
    period: AdditionalExportPeriod,
    detail: DetailLevel,
) -> AdditionalExportSuggestion:
    return AdditionalExportSuggestion(
        dataset_id=dataset_id,
        reason_i18n_key=f"aiExport.additionalData.reason.{reason}",
        recommended_period=period,
        recommended_detail=detail,
    )


PUBLIC_ANALYSES: tuple[AnalysisSpec, ...] = (
    _analysis(
        Domain.PORTFOLIO,
        "pac_planning",
        icon="calendar-clock",
        required=("portfolio.overview_and_history",),
        # 78 L4a: the number of units is the PAC allocator's job; the prompt sends the user there, step by step
        tools=("pac_allocator",),
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.PORTFOLIO,
        "rebalancing",
        icon="scale",
        required=("portfolio.overview_and_history",),
        # 78 L4b: the units are the Portfolio rebalancer's job; the prompt sends the user there, step by step
        tools=("portfolio_rebalancer",),
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.COMPACT,
            ),
        ),
    ),
    _analysis(
        Domain.PORTFOLIO,
        "performance_market_drivers",
        icon="newspaper",
        required=("portfolio.overview_and_history",),
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.PORTFOLIO,
        "fiscal_lots",
        icon="list-ordered",
        required=("portfolio.overview_and_history", "portfolio.fifo"),
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.COMPACT,
            ),
        ),
    ),
    # 78 L3: whether protecting the portfolio makes sense now and, only if it does, how; last of the portfolio's menu
    _analysis(
        Domain.PORTFOLIO,
        "protection_strategies",
        icon="shield",
        # 78 L8a: the risk evidence (internal) beside the overview, as fiscal_lots takes portfolio.fifo
        required=("portfolio.overview_and_history", "portfolio.risk_evidence"),
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    # 78 R2: which phase the most exposed group is in and which course fits now; it asks the AI for suggestions, so the
    # interface asks the user to accept the developer's notice first (78 R1). Last of the portfolio's menu.
    _analysis(
        Domain.PORTFOLIO,
        "market_regime",
        icon="compass",
        # the protection's data, plus the recent volatility beside the long one (78 R4)
        required=("portfolio.overview_and_history", "portfolio.risk_evidence", "portfolio.volatility_evidence"),
        # 78 R2b: the short pointers to the tools and to the protection analysis
        tools=("portfolio_rebalancer", "pac_allocator"),
        analyses=("portfolio.protection_strategies",),
        requires_acceptance=True,
        suggestions=(
            _suggest(
                "portfolio.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.BROKER,
        "review",
        icon="landmark",
        required=("broker.overview_and_history",),
        suggestions=(
            _suggest(
                "broker.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.BROKER,
        "performance_market_drivers",
        icon="newspaper",
        required=("broker.overview_and_history",),
        suggestions=(
            _suggest(
                "broker.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.BROKER,
        "fiscal_lots",
        icon="list-ordered",
        required=("broker.overview_and_history", "broker.fifo"),
        suggestions=(
            _suggest(
                "broker.asset_history",
                "deeperTechnical",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.COMPACT,
            ),
        ),
    ),
    _analysis(
        Domain.ASSET,
        "position_review",
        icon="wallet",
        required=("asset.position_and_history",),
        applicability_code="requires_position",
        suggestions=(
            _suggest(
                "asset.market_history",
                "deeperTechnical",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.ASSET,
        "market_analysis",
        icon="trending-up",
        required=("asset.market_history",),
        suggestions=(
            _suggest(
                "asset.position_and_history",
                "positionContext",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.STANDARD,
            ),
        ),
    ),
    _analysis(
        Domain.FX,
        "pair_analysis",
        icon="trending-up",
        required=("fx.market_history",),
        suggestions=(
            _suggest(
                "fx.market_and_exposure",
                "directExposure",
                AdditionalExportPeriod.THREE_MONTHS,
                DetailLevel.COMPACT,
            ),
        ),
    ),
    _analysis(
        Domain.FX,
        "exposure_impact",
        icon="scale",
        required=("fx.market_and_exposure",),
        applicability_code="requires_direct_exposure",
        suggestions=(
            _suggest(
                "fx.market_history",
                "deeperTechnical",
                AdditionalExportPeriod.ONE_YEAR,
                DetailLevel.COMPACT,
            ),
        ),
    ),
)

if len(PUBLIC_ANALYSES) != EXPECTED_ANALYSIS_COUNT:
    raise AnalysisRegistryError(f"PUBLIC_ANALYSES must contain exactly {EXPECTED_ANALYSIS_COUNT} analyses, got {len(PUBLIC_ANALYSES)}")


def build_analysis_registry(
    dataset_registry: DatasetRegistry | None = None,
) -> AnalysisRegistry:
    """Build the thirteen-entry public V1 analysis registry."""

    registry = dataset_registry or build_dataset_registry()
    return AnalysisRegistry(PUBLIC_ANALYSES, dataset_registry=registry)
