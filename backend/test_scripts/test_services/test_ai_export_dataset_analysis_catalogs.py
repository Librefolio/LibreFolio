"""Focused tests for the component registry and public AI Export V1 catalog.

Covers exact dataset visibility, the public-only analysis registry,
analysis-to-dataset mapping, registry validation, and declarative
``*.all_data`` expansion.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from backend.app.schemas.ai_export_runtime import (
    AI_EXPORT_CATALOG_VERSION,
    AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION,
    AI_EXPORT_RESPONSE_CONTRACT_VERSION,
    AI_EXPORT_SELECTION_VERSION,
)
from backend.app.services.ai_export.analyses.catalog import (
    EXPECTED_ANALYSIS_COUNT,
    EXPECTED_PUBLIC_ANALYSIS_COUNT,
    PUBLIC_ANALYSES,
    build_analysis_registry,
)
from backend.app.services.ai_export.analyses.spec import (
    AdditionalExportPeriod,
    AdditionalExportSuggestion,
    AnalysisDatasetDomainMismatchError,
    AnalysisRegistry,
    AnalysisSpec,
    AnalysisSpecError,
    AnalysisSuggestionVisibilityError,
    DuplicateAnalysisIdError,
    UnknownAnalysisDatasetError,
    UnknownAnalysisError,
)
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.components.asset_fx_registry import ASSET_FX_COMPONENTS
from backend.app.services.ai_export.components.asset_fx_registry import (
    validate_replacements_against_placeholders as validate_asset_fx_replacements,
)
from backend.app.services.ai_export.components.catalog import (
    ALL_COMPONENTS,
    ALL_FOUNDATION_COMPONENTS,
    ALL_REAL_COMPONENTS,
    FoundationComponentPayload,
    build_component_registry,
)
from backend.app.services.ai_export.components.portfolio_broker_registry import PORTFOLIO_BROKER_COMPONENTS
from backend.app.services.ai_export.components.portfolio_broker_registry import (
    validate_replacements_against_placeholders as validate_portfolio_broker_replacements,
)
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import ALL_DETAIL_LEVELS, DetailLevel, Domain, PeriodBehavior
from backend.app.services.ai_export.datasets.catalog import EXPECTED_DATASET_COUNT, EXPECTED_PUBLIC_DATASET_COUNT, PUBLIC_DATASETS, build_dataset_registry
from backend.app.services.ai_export.datasets.spec import (
    DatasetComponentDomainMismatchError,
    DatasetRegistry,
    DatasetSpec,
    DatasetSpecError,
    DuplicateDatasetIdError,
    UnknownDatasetComponentError,
    UnknownDatasetError,
    build_all_data_dataset,
)
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService

EXPECTED_INTERNAL_DATASET_IDS = (
    "portfolio.overview",
    "portfolio.performance_flows",
    "portfolio.technical_summary",
    "portfolio.asset_snapshot",
    "portfolio.asset_comparison",
    "portfolio.drawdown_context",
    "portfolio.risk_evidence",  # 78 L8a
    "portfolio.volatility_evidence",  # 78 R4
    "portfolio.income_evidence",
    "portfolio.technical",
    "portfolio.fifo",
    "portfolio.all_data",
    "broker.overview",
    "broker.performance_flows",
    "broker.technical_summary",
    "broker.asset_comparison",
    "broker.drawdown_context",
    "broker.concentration_evidence",
    "broker.cost_efficiency_evidence",
    "broker.technical",
    "broker.fifo",
    "broker.all_data",
    "asset.overview",
    "asset.position_performance",
    "asset.position_context",
    "asset.drawdown_context",
    "asset.market_technical",
    "asset.all_data",
    "fx.overview",
    "fx.market_context",
    "fx.conversion_timing_context",
    "fx.market_technical",
    "fx.direct_exposure",
    "fx.all_data",
)

EXPECTED_PUBLIC_DATASET_IDS = (
    "portfolio.overview_and_history",
    "portfolio.asset_history",
    "broker.overview_and_history",
    "broker.asset_history",
    "asset.position_and_history",
    "asset.market_history",
    "fx.market_and_exposure",
    "fx.market_history",
)

EXPECTED_PUBLIC_ANALYSIS_MAPPING = {
    "portfolio.pac_planning": (("portfolio.overview_and_history",), ()),
    "portfolio.rebalancing": (("portfolio.overview_and_history",), ()),
    "portfolio.performance_market_drivers": (("portfolio.overview_and_history",), ()),
    "portfolio.fiscal_lots": (("portfolio.overview_and_history", "portfolio.fifo"), ()),
    "portfolio.protection_strategies": (("portfolio.overview_and_history", "portfolio.risk_evidence"), ()),
    "portfolio.market_regime": (("portfolio.overview_and_history", "portfolio.risk_evidence", "portfolio.volatility_evidence"), ()),
    "broker.review": (("broker.overview_and_history",), ()),
    "broker.performance_market_drivers": (("broker.overview_and_history",), ()),
    "broker.fiscal_lots": (("broker.overview_and_history", "broker.fifo"), ()),
    "asset.position_review": (("asset.position_and_history",), ()),
    "asset.market_analysis": (("asset.market_history",), ()),
    "fx.pair_analysis": (("fx.market_history",), ()),
    "fx.exposure_impact": (("fx.market_and_exposure",), ()),
}


def _dummy_model():
    class _M(BaseModel):
        pass

    return _M


@pytest.fixture(scope="module")
def component_registry() -> ComponentRegistry:
    return build_component_registry()


@pytest.fixture(scope="module")
def dataset_registry(component_registry: ComponentRegistry) -> DatasetRegistry:
    return build_dataset_registry(component_registry)


@pytest.fixture(scope="module")
def analysis_registry(dataset_registry: DatasetRegistry) -> AnalysisRegistry:
    return build_analysis_registry(dataset_registry)


class TestDatasetCatalog:
    def test_expected_dataset_counts(self):
        assert EXPECTED_DATASET_COUNT == 42
        assert EXPECTED_PUBLIC_DATASET_COUNT == 8
        assert len(PUBLIC_DATASETS) == 8

    def test_dataset_registry_has_public_and_internal_entries(self, dataset_registry: DatasetRegistry):
        assert len(dataset_registry) == 42
        assert len(dataset_registry.for_visibility(CatalogVisibility.PUBLIC)) == 8
        assert len(dataset_registry.for_visibility(CatalogVisibility.INTERNAL)) == 34

    def test_dataset_ids_and_visibility_match_v1_contract(self, dataset_registry: DatasetRegistry):
        actual_ids = {spec.dataset_id for spec in dataset_registry}
        assert actual_ids == set(EXPECTED_INTERNAL_DATASET_IDS) | set(EXPECTED_PUBLIC_DATASET_IDS)
        assert {spec.dataset_id for spec in dataset_registry.for_visibility(CatalogVisibility.PUBLIC)} == set(EXPECTED_PUBLIC_DATASET_IDS)
        assert {spec.dataset_id for spec in dataset_registry.for_visibility(CatalogVisibility.INTERNAL)} == set(EXPECTED_INTERNAL_DATASET_IDS)

    def test_every_dataset_supports_all_three_detail_levels(self, dataset_registry: DatasetRegistry):
        for spec in dataset_registry:
            assert spec.supported_detail_levels == ALL_DETAIL_LEVELS, f"{spec.dataset_id} does not support Compact/Standard/Full"

    def test_all_data_datasets_are_present_per_domain(self, dataset_registry: DatasetRegistry):
        for domain in Domain:
            assert f"{domain.value}.all_data" in dataset_registry

    def test_selection_versions_follow_visibility(self, dataset_registry: DatasetRegistry):
        assert all(spec.version == AI_EXPORT_SELECTION_VERSION for spec in dataset_registry.for_visibility(CatalogVisibility.PUBLIC))
        assert all(spec.version == 2 for spec in dataset_registry.for_visibility(CatalogVisibility.INTERNAL))


class TestIntegratedComponentCatalog:
    def test_production_registry_has_all_72_real_components_in_frozen_order(
        self,
        component_registry: ComponentRegistry,
    ):
        """D5 (plan 68): asset.profile is the 68th component (before D5: 67); 78 L8a adds two risk evidence components, L8b the third, R4 the recent volatility."""
        expected_order = tuple(spec.component_id for spec in ALL_FOUNDATION_COMPONENTS)

        assert len(ALL_FOUNDATION_COMPONENTS) == 72
        assert len(ALL_REAL_COMPONENTS) == 72
        assert len(ALL_COMPONENTS) == 72
        assert component_registry.canonical_order == expected_order
        assert tuple(spec.component_id for spec in ALL_COMPONENTS) == expected_order
        assert all(spec.output_model is not FoundationComponentPayload for spec in component_registry)

    def test_integrated_components_preserve_frozen_metadata(
        self,
        component_registry: ComponentRegistry,
    ):
        placeholders = {spec.component_id: spec for spec in ALL_FOUNDATION_COMPONENTS}

        for real in component_registry:
            placeholder = placeholders[real.component_id]
            assert real.version == placeholder.version
            assert real.domains == placeholder.domains
            assert real.dependencies == placeholder.dependencies
            assert real.period_behavior == placeholder.period_behavior
            assert real.aggregator == placeholder.aggregator
            assert real.builder is not placeholder.builder

    @pytest.mark.parametrize("component_id", ["portfolio.provenance", "broker.provenance"])
    def test_provenance_components_are_version_4_on_both_sides_of_the_catalog(
        self,
        component_registry: ComponentRegistry,
        component_id: str,
    ):
        """D12(a), issue #32: the provenance semantics moved to the single average cost (version 2);
        J-17: the valuation hierarchy names ESTIMATED_AT_COST and an ADJUSTMENT is never a price
        (version 3); 79 STK-5: a REWARD is an acquisition at its value on receipt, also income, moving no
        cash (version 4) — on the real spec AND on its frozen placeholder, which the replacement validation
        requires to be equal. The payload shape does not change: schema_version stays 1. Pins the
        numbers, so a bump on one side only cannot stay green.

        Before J-17: version 2 on the three sides; before 79 STK-5: version 3."""
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == component_id)
        registered = component_registry.get(component_id)

        # The integrated catalog still validates with the new numbers.
        validate_portfolio_broker_replacements(PORTFOLIO_BROKER_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {
            "placeholder version": placeholder.version,
            "real version": real.version,
            "registered version": registered.version,
            "schema_version": real.schema_version,
        } == {
            "placeholder version": 4,
            "real version": 4,
            "registered version": 4,
            "schema_version": 1,
        }

    @pytest.mark.parametrize("component_id", ["portfolio.positions", "broker.positions"])
    def test_positions_components_are_version_2_on_both_sides_of_the_catalog(
        self,
        component_registry: ComponentRegistry,
        component_id: str,
    ):
        """J-17: a holding valued at cost has no price, so its position row exports no unit_price; the
        positions components move to version 2 — on the real spec AND on its frozen placeholder, which the
        replacement validation requires to be equal. The payload shape does not change: schema_version
        stays 1. Pins the numbers, so a bump on one side only cannot stay green.

        Before J-17: version 1 on the three sides."""
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == component_id)
        registered = component_registry.get(component_id)

        # The integrated catalog still validates with the new numbers.
        validate_portfolio_broker_replacements(PORTFOLIO_BROKER_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {
            "placeholder version": placeholder.version,
            "real version": real.version,
            "registered version": registered.version,
            "schema_version": real.schema_version,
        } == {
            "placeholder version": 2,
            "real version": 2,
            "registered version": 2,
            "schema_version": 1,
        }

    @pytest.mark.parametrize(("component_id", "version"), [("portfolio.fifo_summary", 4), ("broker.fifo_summary", 3)])
    def test_fifo_summary_components_are_versioned_on_both_sides_of_the_catalog(
        self,
        component_registry: ComponentRegistry,
        component_id: str,
        version: int,
    ):
        """MF-E1 (T-B8): an asset's open value and unrealized P&L sum the same open lots, those valued in
        full, so the FIFO summary components move to version 3 — on the real spec AND on its frozen
        placeholder, which the replacement validation requires to be equal. The payload shape does not
        change: schema_version stays 1. Pins the numbers, so a bump on one side only cannot stay green.

        Before MF-E1: version 2 on the three sides. 78 Q: the portfolio's counts the user's share of each broker
        in its lots, version 4; the broker's keeps the whole broker, version 3."""
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == component_id)
        registered = component_registry.get(component_id)

        # The integrated catalog still validates with the new numbers.
        validate_portfolio_broker_replacements(PORTFOLIO_BROKER_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {
            "placeholder version": placeholder.version,
            "real version": real.version,
            "registered version": registered.version,
            "schema_version": real.schema_version,
        } == {
            "placeholder version": version,
            "real version": version,
            "registered version": version,
            "schema_version": 1,
        }

    @pytest.mark.parametrize(
        "component_id",
        ["portfolio.drawdown_summary", "portfolio.asset_drawdown_snapshot", "broker.drawdown_summary", "asset.drawdown_summary"],
    )
    def test_drawdown_components_versions_on_both_sides_of_the_catalog(
        self,
        component_registry: ComponentRegistry,
        component_id: str,
    ):
        """MF-D2: a total loss keeps its drawdown section with `remaining_to_peak_ratio` null instead of failing
        validation, so the four drawdown components move to version 2 — on the real spec AND on its frozen
        placeholder, which the replacement validation requires to be equal. The payload shape does not change:
        schema_version stays 1. Pins the numbers, so a bump on one side only cannot stay green.

        Before MF-D2: version 1 on the three sides. 78 L10: `portfolio.drawdown_summary` measures the export's brokers
        instead of every accessible one, a builder change: version 3, the one bump of release 1.4 (1.3.0 shipped 2)."""
        expected_version = 3 if component_id == "portfolio.drawdown_summary" else 2
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == component_id)
        registered = component_registry.get(component_id)

        # The integrated catalog still validates with the new numbers: three components live in the Portfolio/Broker
        # fragment, asset.drawdown_summary in the Asset/FX one.
        validate_portfolio_broker_replacements(PORTFOLIO_BROKER_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        validate_asset_fx_replacements(ASSET_FX_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {
            "placeholder version": placeholder.version,
            "real version": real.version,
            "registered version": registered.version,
            "schema_version": real.schema_version,
        } == {
            "placeholder version": expected_version,
            "real version": expected_version,
            "registered version": expected_version,
            "schema_version": 1,
        }

    @pytest.mark.parametrize(
        "component_id",
        ["portfolio.allocations_cash", "broker.concentration_context", "broker.concentration_comparison", "portfolio.flows_income", "portfolio.fees_taxes", "broker.flows_income_costs"],
    )
    def test_wave6_components_are_version_2_on_both_sides_of_the_catalog(
        self,
        component_registry: ComponentRegistry,
        component_id: str,
    ):
        """T-U9 + MF-C2 + F-AI (b) (wave 6): the allocation, concentration and effect-row components move to version 2 — on the real spec AND on
        its frozen placeholder, which the replacement validation requires to be equal. The payload shape does not change:
        schema_version stays 1. `broker.allocation_concentration` carries no slice and stays at version 1. 78 L10b: the
        comparison's portfolio side becomes the owned brokers, whole, and a broker not owned is unavailable: a builder
        change, so `broker.concentration_comparison` is at version 3, the one bump of release 1.4 (1.3.0 shipped 2). 78 L6 S7:
        `portfolio.allocations_cash` adds the cash per broker, version 3 likewise."""
        expected_version = 3 if component_id in {"broker.concentration_comparison", "portfolio.allocations_cash"} else 2
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == component_id)
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == component_id)
        registered = component_registry.get(component_id)

        validate_portfolio_broker_replacements(PORTFOLIO_BROKER_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {"placeholder": placeholder.version, "real": real.version, "registered": registered.version, "schema_version": real.schema_version} == {
            "placeholder": expected_version,
            "real": expected_version,
            "registered": expected_version,
            "schema_version": 1,
        }
        untouched = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == "broker.allocation_concentration")
        assert untouched.version == 1


class TestAssetProfileWiring:
    """D5 (plan 68): `asset.identity` moves to version 2 (no classification) and the new `asset.profile` v1 joins the
    catalog — its placeholder and its real spec equal, required by the three asset datasets right after identity.
    Dataset versions do not change (public ones stay at `AI_EXPORT_SELECTION_VERSION`, pinned above)."""

    def test_identity_is_version_2_on_both_sides_of_the_catalog(self, component_registry: ComponentRegistry):
        placeholder = next(spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == "asset.identity")
        real = next(spec for spec in ALL_REAL_COMPONENTS if spec.component_id == "asset.identity")
        registered = component_registry.get("asset.identity")

        validate_asset_fx_replacements(ASSET_FX_COMPONENTS, placeholders=ALL_FOUNDATION_COMPONENTS)
        assert registered is real
        assert {"placeholder": placeholder.version, "real": real.version, "registered": registered.version} == {"placeholder": 2, "real": 2, "registered": 2}

    def test_profile_is_registered_and_its_real_spec_equals_its_placeholder(self, component_registry: ComponentRegistry):
        placeholder = next((spec for spec in ALL_FOUNDATION_COMPONENTS if spec.component_id == "asset.profile"), None)
        real = next((spec for spec in ALL_REAL_COMPONENTS if spec.component_id == "asset.profile"), None)
        assert placeholder is not None, "components.catalog has no asset.profile placeholder"
        assert real is not None, "no real asset.profile spec among the real components"
        assert "asset.profile" in component_registry
        registered = component_registry.get("asset.profile")

        assert registered is real
        assert real.output_model is not FoundationComponentPayload
        expected = (1, frozenset({Domain.ASSET}), (), PeriodBehavior.WINDOWED, None)
        assert (placeholder.version, placeholder.domains, placeholder.dependencies, placeholder.period_behavior, placeholder.aggregator) == expected
        assert (real.version, real.domains, real.dependencies, real.period_behavior, real.aggregator) == expected

    @pytest.mark.parametrize("dataset_id", ["asset.overview", "asset.position_and_history", "asset.market_history"])
    def test_profile_is_required_right_after_identity(self, dataset_registry: DatasetRegistry, dataset_id: str):
        spec = dataset_registry.get(dataset_id)

        assert "asset.profile" in spec.required_component_ids
        assert "asset.profile" not in spec.optional_component_ids
        order = list(spec.section_order)
        assert "asset.profile" in order
        assert order.index("asset.profile") == order.index("asset.identity") + 1

    def test_profile_reaches_asset_all_data_as_required(self, dataset_registry: DatasetRegistry):
        assert "asset.profile" in dataset_registry.get("asset.all_data").required_component_ids


class TestAnalysisCatalog:
    def test_expected_analysis_counts(self):
        assert EXPECTED_ANALYSIS_COUNT == 13
        assert EXPECTED_PUBLIC_ANALYSIS_COUNT == 13
        assert len(PUBLIC_ANALYSES) == 13

    def test_analysis_registry_is_public_only(self, analysis_registry: AnalysisRegistry):
        assert len(analysis_registry) == 13
        assert len(analysis_registry.for_visibility(CatalogVisibility.PUBLIC)) == 13
        assert analysis_registry.for_visibility(CatalogVisibility.INTERNAL) == ()

    def test_analysis_ids_match_public_mapping(self, analysis_registry: AnalysisRegistry):
        assert {spec.analysis_id for spec in analysis_registry.for_visibility(CatalogVisibility.PUBLIC)} == set(EXPECTED_PUBLIC_ANALYSIS_MAPPING)

    def test_required_optional_mapping_matches_catalog(self, analysis_registry: AnalysisRegistry):
        for analysis_id, (expected_required, expected_optional) in EXPECTED_PUBLIC_ANALYSIS_MAPPING.items():
            spec = analysis_registry.get(analysis_id)
            assert spec.required_dataset_ids == expected_required, analysis_id
            assert spec.optional_dataset_ids == expected_optional, analysis_id

    def test_analysis_versions_are_v1(self, analysis_registry: AnalysisRegistry):
        for spec in analysis_registry:
            assert spec.version == AI_EXPORT_SELECTION_VERSION
            assert spec.instruction_template_version == AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION
            assert spec.response_contract_version == AI_EXPORT_RESPONSE_CONTRACT_VERSION

    def test_no_required_optional_overlap_in_any_analysis(self, analysis_registry: AnalysisRegistry):
        for spec in analysis_registry:
            assert not (set(spec.required_dataset_ids) & set(spec.optional_dataset_ids))

    def test_dataset_order_is_deterministic_required_then_optional(self, analysis_registry: AnalysisRegistry):
        assert analysis_registry.get("broker.review").dataset_order == ("broker.overview_and_history",)
        assert analysis_registry.get("portfolio.fiscal_lots").dataset_order == ("portfolio.overview_and_history", "portfolio.fifo")

    def test_fiscal_lots_suggest_no_additional_export(self, analysis_registry: AnalysisRegistry):
        """78 L5a: a tax answer does not change with the technical history, so neither fiscal analysis suggests one."""
        for analysis_id in ("portfolio.fiscal_lots", "broker.fiscal_lots"):
            assert analysis_registry.get(analysis_id).additional_export_suggestions == ()

    def test_analyses_with_suggestions_have_valid_same_domain_dataset_ids(self, analysis_registry: AnalysisRegistry, dataset_registry: DatasetRegistry):
        for spec in analysis_registry:
            suggestions = spec.additional_export_suggestions
            if not suggestions:
                continue
            seen_ids: set[str] = set()
            for suggestion in suggestions:
                assert suggestion.dataset_id in dataset_registry, f"{spec.analysis_id} suggestion {suggestion.dataset_id!r} not in dataset registry"
                suggested = dataset_registry.get(suggestion.dataset_id)
                assert suggested.domain == spec.domain, f"{spec.analysis_id} suggestion {suggestion.dataset_id!r} domain mismatch"
                if spec.visibility is CatalogVisibility.PUBLIC:
                    assert suggested.visibility is CatalogVisibility.PUBLIC
                assert suggestion.dataset_id not in seen_ids, f"{spec.analysis_id} duplicate suggestion dataset_id {suggestion.dataset_id!r}"
                seen_ids.add(suggestion.dataset_id)
                assert "." in suggestion.reason_i18n_key, f"{spec.analysis_id} reason_i18n_key {suggestion.reason_i18n_key!r} must be a dotted key"

    def test_public_catalog_serializes_only_v1_entries(self, analysis_registry: AnalysisRegistry):
        catalog = AiExportSnapshotService.get_catalog()
        assert catalog.catalog_version == AI_EXPORT_CATALOG_VERSION
        assert len(catalog.datasets) == 8
        assert len(catalog.analyses) == 13
        assert {entry.id for entry in catalog.datasets} == set(EXPECTED_PUBLIC_DATASET_IDS)
        assert {entry.id for entry in catalog.analyses} == set(EXPECTED_PUBLIC_ANALYSIS_MAPPING)
        for entry in catalog.analyses:
            assert entry.version == AI_EXPORT_SELECTION_VERSION
            assert entry.instruction_template_version == AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION
            assert entry.response_contract_version == AI_EXPORT_RESPONSE_CONTRACT_VERSION
        assert any(entry.additional_export_suggestions for entry in catalog.analyses)

    def test_legacy_derived_datasets_remain_internal(self, dataset_registry: DatasetRegistry):
        legacy_derived = {
            "portfolio.technical_summary",
            "portfolio.asset_snapshot",
            "portfolio.asset_comparison",
            "broker.technical_summary",
            "broker.asset_comparison",
            "asset.position_context",
            "fx.market_context",
            "portfolio.income_evidence",
            "broker.concentration_evidence",
            "broker.cost_efficiency_evidence",
            "fx.conversion_timing_context",
        }
        for dataset_id in legacy_derived:
            assert dataset_registry.get(dataset_id).visibility is CatalogVisibility.INTERNAL

    def test_v2_new_public_datasets_excluded_from_all_data_source_unions(self, dataset_registry: DatasetRegistry):
        """The 11 new derived datasets must NOT appear as source inputs to *.all_data.
        Their components may still appear in all_data if shared with a core dataset,
        but the derived datasets themselves are never sources."""
        _CONTEXT_SUMMARY_DATASET_IDS = frozenset(
            {
                "portfolio.technical_summary",
                "portfolio.asset_snapshot",
                "portfolio.asset_comparison",
                "broker.technical_summary",
                "broker.asset_comparison",
                "asset.position_context",
                "fx.market_context",
                "portfolio.income_evidence",
                "broker.concentration_evidence",
                "broker.cost_efficiency_evidence",
                "fx.conversion_timing_context",
            }
        )
        # Verify that none of the new derived datasets' EXCLUSIVE components
        # appear only via those derived datasets in any all_data union.
        # (i.e. all_data component sets do not grow by including derived datasets)
        _ALL_DATA_SOURCES: dict[str, frozenset[str]] = {
            "portfolio": frozenset({"portfolio.overview", "portfolio.performance_flows", "portfolio.technical", "portfolio.fifo"}),
            "broker": frozenset({"broker.overview", "broker.performance_flows", "broker.technical", "broker.fifo"}),
            "asset": frozenset({"asset.overview", "asset.position_performance", "asset.market_technical"}),
            "fx": frozenset({"fx.overview", "fx.market_technical", "fx.direct_exposure"}),
        }
        for domain_str, source_ids in _ALL_DATA_SOURCES.items():
            all_data = dataset_registry.get(f"{domain_str}.all_data")
            all_data_components = set(all_data.required_component_ids) | set(all_data.optional_component_ids)
            # Components from source datasets
            source_components: set[str] = set()
            for sid in source_ids:
                s = dataset_registry.get(sid)
                source_components.update(s.required_component_ids)
                source_components.update(s.optional_component_ids)
            # all_data must equal the source union (no extra components from derived datasets)
            assert all_data_components == source_components, f"{domain_str}.all_data component mismatch: all_data has {all_data_components - source_components} " f"extra vs source union"


class TestRegistryValidationErrors:
    def test_duplicate_dataset_id_raises(self, component_registry: ComponentRegistry):
        spec = DatasetSpec(
            dataset_id="portfolio.overview",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.summary",),
            optional_component_ids=(),
            section_order=("portfolio.summary",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        with pytest.raises(DuplicateDatasetIdError):
            DatasetRegistry([spec, spec], component_registry=component_registry)

    def test_unknown_component_reference_raises(self, component_registry: ComponentRegistry):
        spec = DatasetSpec(
            dataset_id="portfolio.custom",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.does_not_exist",),
            optional_component_ids=(),
            section_order=("portfolio.does_not_exist",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        with pytest.raises(UnknownDatasetComponentError):
            DatasetRegistry([spec], component_registry=component_registry)

    def test_domain_mismatch_between_dataset_and_component_raises(self):
        registry = ComponentRegistry(
            [
                ComponentSpec(
                    component_id="broker.summary",
                    version=1,
                    domains=frozenset({Domain.BROKER}),
                    output_model=_dummy_model(),
                    builder=lambda context, deps: {},
                )
            ]
        )
        spec = DatasetSpec(
            dataset_id="portfolio.mismatch",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("broker.summary",),
            optional_component_ids=(),
            section_order=("broker.summary",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        with pytest.raises(DatasetComponentDomainMismatchError):
            DatasetRegistry([spec], component_registry=registry)

    def test_dataset_spec_rejects_incomplete_section_order(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(
                dataset_id="portfolio.bad_order",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="k.display",
                description_i18n_key="k.description",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                required_component_ids=("portfolio.summary", "portfolio.positions"),
                optional_component_ids=(),
                section_order=("portfolio.summary",),  # missing portfolio.positions
                technical_requirements=(),
                period_semantics=PeriodBehavior.AS_OF,
                supported_detail_levels=ALL_DETAIL_LEVELS,
            )

    def test_dataset_spec_rejects_literal_text_as_display_i18n_key(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(
                dataset_id="portfolio.bad_i18n",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="Portfolio Overview",  # literal text, not a dotted i18n key
                description_i18n_key="k.description",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                required_component_ids=("portfolio.summary",),
                optional_component_ids=(),
                section_order=("portfolio.summary",),
                technical_requirements=(),
                period_semantics=PeriodBehavior.AS_OF,
                supported_detail_levels=ALL_DETAIL_LEVELS,
            )

    def test_dataset_spec_rejects_literal_text_as_description_i18n_key(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(
                dataset_id="portfolio.bad_i18n",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="k.display",
                description_i18n_key="A human readable sentence.",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                required_component_ids=("portfolio.summary",),
                optional_component_ids=(),
                section_order=("portfolio.summary",),
                technical_requirements=(),
                period_semantics=PeriodBehavior.AS_OF,
                supported_detail_levels=ALL_DETAIL_LEVELS,
            )

    def test_real_catalog_i18n_keys_are_dotted_keys_not_literal_text(self, dataset_registry: DatasetRegistry):
        # Catalog specs carry keys only, never literal localized text.
        for dataset in dataset_registry:
            assert " " not in dataset.display_i18n_key, dataset.dataset_id
            assert " " not in dataset.description_i18n_key, dataset.dataset_id
            assert "." in dataset.display_i18n_key, dataset.dataset_id
            assert "." in dataset.description_i18n_key, dataset.dataset_id

    def test_get_unknown_dataset_raises(self, dataset_registry: DatasetRegistry):
        with pytest.raises(UnknownDatasetError):
            dataset_registry.get("portfolio.does_not_exist")

    def test_public_analysis_cannot_suggest_internal_dataset(self, dataset_registry: DatasetRegistry):
        spec = AnalysisSpec(
            analysis_id="portfolio.public_analysis",
            version=AI_EXPORT_SELECTION_VERSION,
            domain=Domain.PORTFOLIO,
            display_i18n_key="test.analysis.display",
            description_i18n_key="test.analysis.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_dataset_ids=("portfolio.overview_and_history",),
            optional_dataset_ids=(),
            instruction_template_id="portfolio.public_analysis.instructions",
            instruction_template_version=AI_EXPORT_INSTRUCTION_TEMPLATE_VERSION,
            response_contract_id="portfolio.public_analysis.response",
            response_contract_version=AI_EXPORT_RESPONSE_CONTRACT_VERSION,
            additional_export_suggestions=(
                AdditionalExportSuggestion(
                    dataset_id="portfolio.overview",
                    reason_i18n_key="aiExport.additionalData.reason.test",
                    recommended_period=AdditionalExportPeriod.THREE_MONTHS,
                    recommended_detail=DetailLevel.COMPACT,
                ),
            ),
            visibility=CatalogVisibility.PUBLIC,
        )

        with pytest.raises(AnalysisSuggestionVisibilityError):
            AnalysisRegistry([spec], dataset_registry=dataset_registry)

    def test_duplicate_analysis_id_raises(self, dataset_registry: DatasetRegistry):
        spec = AnalysisSpec(
            analysis_id="portfolio.pac_planning",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="test.analysis.display",
            description_i18n_key="test.analysis.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_dataset_ids=("portfolio.overview",),
            optional_dataset_ids=(),
            instruction_template_id="t",
            instruction_template_version=1,
            response_contract_id="r",
            response_contract_version=1,
        )
        with pytest.raises(DuplicateAnalysisIdError):
            AnalysisRegistry([spec, spec], dataset_registry=dataset_registry)

    def test_unknown_analysis_dataset_reference_raises(self, dataset_registry: DatasetRegistry):
        spec = AnalysisSpec(
            analysis_id="portfolio.custom_analysis",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="test.analysis.display",
            description_i18n_key="test.analysis.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_dataset_ids=("portfolio.does_not_exist",),
            optional_dataset_ids=(),
            instruction_template_id="t",
            instruction_template_version=1,
            response_contract_id="r",
            response_contract_version=1,
        )
        with pytest.raises(UnknownAnalysisDatasetError):
            AnalysisRegistry([spec], dataset_registry=dataset_registry)

    def test_analysis_domain_mismatch_raises(self, dataset_registry: DatasetRegistry):
        spec = AnalysisSpec(
            analysis_id="portfolio.wrong_domain",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="test.analysis.display",
            description_i18n_key="test.analysis.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_dataset_ids=("broker.overview",),
            optional_dataset_ids=(),
            instruction_template_id="t",
            instruction_template_version=1,
            response_contract_id="r",
            response_contract_version=1,
        )
        with pytest.raises(AnalysisDatasetDomainMismatchError):
            AnalysisRegistry([spec], dataset_registry=dataset_registry)

    def test_get_unknown_analysis_raises(self, analysis_registry: AnalysisRegistry):
        with pytest.raises(UnknownAnalysisError):
            analysis_registry.get("portfolio.does_not_exist")

    def test_analysis_spec_rejects_required_optional_overlap(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(
                analysis_id="portfolio.overlap",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="test.analysis.display",
                description_i18n_key="test.analysis.description",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                required_dataset_ids=("portfolio.overview",),
                optional_dataset_ids=("portfolio.overview",),
                instruction_template_id="t",
                instruction_template_version=1,
                response_contract_id="r",
                response_contract_version=1,
            )


class TestAllDataExpansion:
    def test_expands_deduplicates_and_orders_by_canonical_registration_order(self):
        registry = ComponentRegistry(
            [
                ComponentSpec(component_id="portfolio.c1", version=1, domains=frozenset({Domain.PORTFOLIO}), output_model=_dummy_model(), builder=lambda context, deps: {}),
                ComponentSpec(component_id="portfolio.c2", version=1, domains=frozenset({Domain.PORTFOLIO}), output_model=_dummy_model(), builder=lambda context, deps: {}),
                ComponentSpec(component_id="portfolio.c3", version=1, domains=frozenset({Domain.PORTFOLIO}), output_model=_dummy_model(), builder=lambda context, deps: {}),
            ]
        )
        dataset_a = DatasetSpec(
            dataset_id="portfolio.a",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.c2", "portfolio.c1"),  # declared out of canonical order
            optional_component_ids=(),
            section_order=("portfolio.c2", "portfolio.c1"),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        dataset_b = DatasetSpec(
            dataset_id="portfolio.b",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.c1",),  # overlaps with dataset_a -> must be deduped
            optional_component_ids=("portfolio.c3",),
            section_order=("portfolio.c1", "portfolio.c3"),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        all_data = build_all_data_dataset(
            dataset_id="portfolio.all_data",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
            source_specs=(dataset_a, dataset_b),
            component_registry=registry,
        )
        # canonical registration order is c1, c2, c3 - regardless of dataset declaration order.
        # requiredness is preserved, not promoted: c1/c2 are required by dataset_a (or dataset_b),
        # c3 is only ever optional (in dataset_b) so it stays optional in the union.
        assert all_data.required_component_ids == ("portfolio.c1", "portfolio.c2")
        assert all_data.optional_component_ids == ("portfolio.c3",)
        assert all_data.section_order == ("portfolio.c1", "portfolio.c2", "portfolio.c3")
        # dedup: c1 appears in both source datasets but only once in the union
        assert len(all_data.required_component_ids) == len(set(all_data.required_component_ids))

    def test_component_required_by_any_source_is_required_in_union(self):
        # A component that is optional in one source dataset but required in another
        # must be promoted to required in the union (never demoted).
        registry = ComponentRegistry(
            [
                ComponentSpec(component_id="portfolio.c1", version=1, domains=frozenset({Domain.PORTFOLIO}), output_model=_dummy_model(), builder=lambda context, deps: {}),
                ComponentSpec(component_id="portfolio.c2", version=1, domains=frozenset({Domain.PORTFOLIO}), output_model=_dummy_model(), builder=lambda context, deps: {}),
            ]
        )
        dataset_a = DatasetSpec(
            dataset_id="portfolio.a",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=(),
            optional_component_ids=("portfolio.c1",),
            section_order=("portfolio.c1",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        dataset_b = DatasetSpec(
            dataset_id="portfolio.b",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.c1", "portfolio.c2"),
            optional_component_ids=(),
            section_order=("portfolio.c1", "portfolio.c2"),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        all_data = build_all_data_dataset(
            dataset_id="portfolio.all_data",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
            source_specs=(dataset_a, dataset_b),
            component_registry=registry,
        )
        assert all_data.required_component_ids == ("portfolio.c1", "portfolio.c2")
        assert all_data.optional_component_ids == ()

    def test_rejects_self_as_source(self, component_registry: ComponentRegistry):
        overview = DatasetSpec(
            dataset_id="portfolio.overview",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.summary",),
            optional_component_ids=(),
            section_order=("portfolio.summary",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        with pytest.raises(DatasetSpecError):
            build_all_data_dataset(
                dataset_id="portfolio.overview",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="k.display",
                description_i18n_key="k.description",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                technical_requirements=(),
                period_semantics=PeriodBehavior.AS_OF,
                supported_detail_levels=ALL_DETAIL_LEVELS,
                source_specs=(overview,),
                component_registry=component_registry,
            )

    def test_rejects_another_all_data_as_source(self, component_registry: ComponentRegistry):
        nested_all_data = DatasetSpec(
            dataset_id="portfolio.all_data",
            version=1,
            domain=Domain.PORTFOLIO,
            display_i18n_key="k.display",
            description_i18n_key="k.description",
            icon="icon",
            applicability_code="test.always_applicable",
            applicable_pages=("dashboard",),
            required_component_ids=("portfolio.summary",),
            optional_component_ids=(),
            section_order=("portfolio.summary",),
            technical_requirements=(),
            period_semantics=PeriodBehavior.AS_OF,
            supported_detail_levels=ALL_DETAIL_LEVELS,
        )
        with pytest.raises(DatasetSpecError):
            build_all_data_dataset(
                dataset_id="portfolio.all_data_v2",
                version=1,
                domain=Domain.PORTFOLIO,
                display_i18n_key="k.display",
                description_i18n_key="k.description",
                icon="icon",
                applicability_code="test.always_applicable",
                applicable_pages=("dashboard",),
                technical_requirements=(),
                period_semantics=PeriodBehavior.AS_OF,
                supported_detail_levels=ALL_DETAIL_LEVELS,
                source_specs=(nested_all_data,),
                component_registry=component_registry,
            )

    def test_real_catalog_all_data_matches_union_of_siblings(self, component_registry: ComponentRegistry, dataset_registry: DatasetRegistry):
        # V2: *.all_data is the union of the *core* sibling datasets only, NOT
        # every sibling. The context/summary/snapshot derived datasets
        # (portfolio.technical_summary, portfolio.asset_snapshot,
        # portfolio.asset_comparison, broker.technical_summary,
        # broker.asset_comparison, asset.position_context, fx.market_context)
        # are selectable public datasets but deliberately excluded from the
        # *.all_data source unions. This test validates that all_data is the
        # exact union of its declared source_specs, which are the 4/4/3/3 core
        # datasets per domain.
        _ALL_DATA_SOURCES: dict[str, frozenset[str]] = {
            "portfolio": frozenset(
                {
                    "portfolio.overview",
                    "portfolio.performance_flows",
                    "portfolio.technical",
                    "portfolio.fifo",
                }
            ),
            "broker": frozenset(
                {
                    "broker.overview",
                    "broker.performance_flows",
                    "broker.technical",
                    "broker.fifo",
                }
            ),
            "asset": frozenset(
                {
                    "asset.overview",
                    "asset.position_performance",
                    "asset.market_technical",
                }
            ),
            "fx": frozenset(
                {
                    "fx.overview",
                    "fx.market_technical",
                    "fx.direct_exposure",
                }
            ),
        }
        for domain in Domain:
            all_data = dataset_registry.get(f"{domain.value}.all_data")
            source_ids = _ALL_DATA_SOURCES[domain.value]
            source_specs = [dataset_registry.get(sid) for sid in source_ids]
            expected_required: set[str] = set()
            expected_optional_all: set[str] = set()
            for spec in source_specs:
                expected_required.update(spec.required_component_ids)
                expected_optional_all.update(spec.optional_component_ids)
            expected_optional_only = expected_optional_all - expected_required
            # requiredness is preserved: required by any source → required in all_data
            assert set(all_data.required_component_ids) == expected_required
            assert set(all_data.optional_component_ids) == expected_optional_only
            assert len(all_data.required_component_ids) == len(set(all_data.required_component_ids))
            assert len(all_data.optional_component_ids) == len(set(all_data.optional_component_ids))
            assert set(all_data.section_order) == expected_required | expected_optional_only
            # order follows canonical component registration order, for both partitions
            required_positions = [component_registry.canonical_order.index(cid) for cid in all_data.required_component_ids]
            assert required_positions == sorted(required_positions)
            optional_positions = [component_registry.canonical_order.index(cid) for cid in all_data.optional_component_ids]
            assert optional_positions == sorted(optional_positions)
            section_order_positions = [component_registry.canonical_order.index(cid) for cid in all_data.section_order]
            assert section_order_positions == sorted(section_order_positions)

    def test_optional_components_match_v1_auxiliary_degradation_contract(self, dataset_registry: DatasetRegistry):
        all_optional_ids: set[str] = set()
        for spec in dataset_registry:
            if spec.dataset_id.endswith(".all_data"):
                continue
            all_optional_ids.update(spec.optional_component_ids)
        assert all_optional_ids == {
            "asset.drawdown_summary",
            "asset.lot_detail",
            "asset.position_market_context",
            "asset.technical_coverage",
            "broker.asset_market_context",
            "broker.concentration_comparison",
            "broker.drawdown_summary",
            "broker.fifo_summary",
            "broker.technical_coverage",
            "portfolio.asset_drawdown_snapshot",
            "portfolio.asset_market_context",
            "portfolio.drawdown_summary",
            "portfolio.fifo_summary",
            "portfolio.income_timeline",
            "portfolio.technical_coverage",
        }


class TestCatalogPresentationFields:
    """Item 4 (architecture review round 2): datasets/analyses expose catalog
    presentation/applicability fields the API/UI needs, populated for every
    frozen entry, i18n-keys-only (never literal text)."""

    def test_every_dataset_has_a_populated_applicability_code(self, dataset_registry: DatasetRegistry):
        for spec in dataset_registry:
            assert spec.applicability_code, spec.dataset_id
            assert " " not in spec.applicability_code, spec.dataset_id

    def test_every_dataset_has_non_empty_applicable_pages_and_icon(self, dataset_registry: DatasetRegistry):
        for spec in dataset_registry:
            assert spec.applicable_pages, spec.dataset_id
            assert spec.icon, spec.dataset_id

    def test_every_analysis_has_populated_presentation_fields(self, analysis_registry: AnalysisRegistry):
        for spec in analysis_registry:
            assert spec.display_i18n_key, spec.analysis_id
            assert "." in spec.display_i18n_key, spec.analysis_id
            assert " " not in spec.display_i18n_key, spec.analysis_id
            assert spec.description_i18n_key, spec.analysis_id
            assert "." in spec.description_i18n_key, spec.analysis_id
            assert " " not in spec.description_i18n_key, spec.analysis_id
            assert spec.icon, spec.analysis_id
            assert spec.applicable_pages, spec.analysis_id
            assert spec.applicability_code, spec.analysis_id
            assert " " not in spec.applicability_code, spec.analysis_id


class TestInvalidTypeValidationDatasetSpec:
    """Item 5 (architecture review round 2): hardened validation must reject
    bool/non-int versions and raw strings passed where enum members are
    required - equality with a StrEnum member is not sufficient."""

    def _kwargs(self, **overrides: object) -> dict[str, object]:
        base: dict[str, object] = {
            "dataset_id": "portfolio.invalid",
            "version": 1,
            "domain": Domain.PORTFOLIO,
            "display_i18n_key": "k.display",
            "description_i18n_key": "k.description",
            "icon": "icon",
            "applicability_code": "test.always_applicable",
            "applicable_pages": ("dashboard",),
            "required_component_ids": ("portfolio.summary",),
            "optional_component_ids": (),
            "section_order": ("portfolio.summary",),
            "technical_requirements": (),
            "period_semantics": PeriodBehavior.AS_OF,
            "supported_detail_levels": ALL_DETAIL_LEVELS,
        }
        base.update(overrides)
        return base

    def test_rejects_bool_version(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(version=True))

    def test_rejects_non_int_version(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(version="1"))

    def test_rejects_raw_string_domain(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(domain="portfolio"))

    def test_rejects_raw_string_period_semantics(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(period_semantics="as_of"))

    def test_rejects_non_detail_level_member_in_supported_detail_levels(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(supported_detail_levels=frozenset({"standard"})))

    def test_rejects_empty_applicability_code(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(applicability_code=""))

    def test_rejects_literal_text_applicability_code(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(applicability_code="Always applicable!"))

    def test_rejects_duplicate_applicable_pages(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(applicable_pages=("dashboard", "dashboard")))

    def test_rejects_invalid_page_slug_format(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(applicable_pages=("Dashboard Page",)))

    def test_rejects_duplicate_technical_requirements(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(technical_requirements=("requires_price_history", "requires_price_history")))

    def test_rejects_invalid_technical_requirement_format(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(technical_requirements=("Requires Price History!",)))

    def test_rejects_invalid_scope_requirement_code_format(self):
        with pytest.raises(DatasetSpecError):
            DatasetSpec(**self._kwargs(scope_requirement_codes=("Not A Code",)))

    def test_accepts_empty_scope_requirement_codes_by_default(self):
        spec = DatasetSpec(**self._kwargs())
        assert spec.scope_requirement_codes == ()


class TestInvalidTypeValidationAnalysisSpec:
    """Item 5 (architecture review round 2): equivalent hardening for AnalysisSpec."""

    def _kwargs(self, **overrides: object) -> dict[str, object]:
        base: dict[str, object] = {
            "analysis_id": "portfolio.invalid",
            "version": 1,
            "domain": Domain.PORTFOLIO,
            "display_i18n_key": "test.analysis.display",
            "description_i18n_key": "test.analysis.description",
            "icon": "icon",
            "applicability_code": "test.always_applicable",
            "applicable_pages": ("dashboard",),
            "required_dataset_ids": ("portfolio.overview",),
            "optional_dataset_ids": (),
            "instruction_template_id": "t",
            "instruction_template_version": 1,
            "response_contract_id": "r",
            "response_contract_version": 1,
        }
        base.update(overrides)
        return base

    def test_rejects_bool_version(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(version=True))

    def test_rejects_non_int_instruction_template_version(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(instruction_template_version="1"))

    def test_rejects_bool_response_contract_version(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(response_contract_version=True))

    def test_rejects_raw_string_domain(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(domain="portfolio"))

    def test_rejects_literal_text_display_i18n_key(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(display_i18n_key="Portfolio Analysis"))

    def test_rejects_literal_text_description_i18n_key(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(description_i18n_key="A human readable sentence."))

    def test_rejects_empty_applicability_code(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(applicability_code=""))

    def test_rejects_literal_text_applicability_code(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(applicability_code="Always applicable!"))

    def test_rejects_duplicate_applicable_pages(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(applicable_pages=("dashboard", "dashboard")))

    def test_rejects_empty_applicable_pages(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(applicable_pages=()))

    def test_rejects_invalid_page_slug_format(self):
        with pytest.raises(AnalysisSpecError):
            AnalysisSpec(**self._kwargs(applicable_pages=("Dashboard Page",)))
