"""What the AI Export contracts refuse: an export whose parts disagree never reaches the prompt.

One table per validator of ``schemas/ai_export_runtime.py``. The rules with a test of their own next to the feature they
came with are in ``test_ai_export_runtime_schemas.py``.
"""

import pytest

from backend.app.schemas.ai_export_runtime import (
    AiExportAnalysisCatalogEntry,
    AiExportCatalogResponse,
    AiExportDatasetCatalogEntry,
    AiExportEntityDirectory,
    AiExportExportScope,
    AiExportFxSnapshotRequest,
    AiExportHistoryCoverage,
    AiExportPeriod,
    AiExportPortfolioSnapshotRequest,
    AiExportSnapshotMeta,
    AiExportSnapshotResponse,
    AiExportTechnicalSamplingManifest,
)
from backend.test_scripts.refusal_tables import ABSENT, Refusal, RefusalTable, assert_refused, refusal_cases
from backend.test_scripts.test_schemas.test_ai_export_runtime_schemas import _analysis_selection, _dataset_selection, _request_payload

_ENTRY = {
    "version": 1,
    "domain": "portfolio",
    "display_i18n_key": "sample.display",
    "description_i18n_key": "sample.description",
    "icon": "activity",
    "applicable_pages": ["dashboard"],
    "supported_detail_levels": ["compact", "full"],
    "reads_brokers": True,
}
_DATASET = {
    **_ENTRY,
    "kind": "dataset",
    "id": "portfolio.overview_and_history",
    "period_semantics": "as_of",
    "required_component_ids": ["portfolio.summary"],
    "optional_component_ids": ["portfolio.positions"],
}
_SUGGESTION = {"dataset_id": "portfolio.overview_and_history", "reason_i18n_key": "sample.reason", "recommended_period": "1y", "recommended_detail": "full", "necessity": "optional"}
_ANALYSIS = {
    **_ENTRY,
    **_analysis_selection("portfolio"),
    "required_dataset_ids": ["portfolio.overview_and_history"],
    "optional_dataset_ids": ["portfolio.asset_history"],
    "additional_export_suggestions": [_SUGGESTION],
    "suggested_analyses": ["portfolio.risk_analysis"],
}
_CONTRACT = {name: value for name, value in _analysis_selection("portfolio").items() if name not in ("kind", "id", "version")}

_PERIOD = {"start": "2026-01-01", "end": "2026-01-10"}
_COVERAGE = {
    "requested_period": _PERIOD,
    "available_period": {"start": "2026-01-06", "end": "2026-01-10"},
    "requested_calendar_days": 10,
    "covered_calendar_days": 5,
    "coverage_ratio": 0.5,
    "complete": False,
    "reason_code": "insufficient_source_history",
    "observed_count": 3,
    "backward_filled_count": 2,
    "earliest_source_date": "2026-01-06",
}
_NO_HISTORY = {**_COVERAGE, "available_period": None, "covered_calendar_days": 0, "coverage_ratio": 0, "observed_count": 0, "backward_filled_count": 0, "earliest_source_date": None}
_META = {"request_id": "sample", "generated_at": "2026-01-10T12:00:00Z", "snapshot_as_of": "2026-01-10", "exported_period": _PERIOD, "calculation_range": {"start": "2025-12-01", "end": "2026-01-10"}, "target_currency": "EUR"}

_BROKERS = [{"broker_id": 1, "display_name": "Sample one"}, {"broker_id": 2, "display_name": "Sample two"}]
_DIRECTORY = {
    "brokers": _BROKERS,
    "fx_pairs": [{"base_currency": "EUR", "quote_currency": "USD"}, {"base_currency": "GBP", "quote_currency": "USD"}],
}
_SCOPE = {"included_broker_ids": [1, 2], "excluded_brokers": [{"broker_id": 3, "display_name": "Sample three"}, {"broker_id": 4, "display_name": "Sample four"}]}
_RESPONSE = {
    "domain": "portfolio",
    "selection": _dataset_selection("portfolio"),
    "detail_level": "full",
    "target": {"kind": "portfolio"},
    "entity_directory": _DIRECTORY,
    "meta": _META,
    "dataset_manifest": [{"dataset_id": "portfolio.overview_and_history", "dataset_version": 1, "role": "selected"}],
    "sections": [{"component_id": "portfolio.summary", "component_version": 1, "schema_id": "portfolio.summary", "schema_version": 1, "payload": {}}],
}
_BROKER_RESPONSE = {**_RESPONSE, "domain": "broker", "selection": _dataset_selection("broker"), "target": {"kind": "broker", "broker_id": 1}}

_INDICATORS = [{"signal_instance_id": name, "signal_code": "ema", "temporal_class": "fast", "bucket_count": 4} for name in ("a", "b")]


def _twice(rows):
    return [rows[0], *rows]


def _backwards(rows):
    return rows[::-1]


TABLES = [
    RefusalTable("validate_order", AiExportPeriod.model_validate, _PERIOD, [Refusal("ends-before-it-starts", {"end": "2025-12-31"})]),
    RefusalTable("_normalize_broker_ids", AiExportPortfolioSnapshotRequest.model_validate, {**_request_payload("portfolio"), "broker_ids": [1, 2]}, [Refusal("a-broker-twice", {"broker_ids": [1, 1]})], loc=("broker_ids",)),
    RefusalTable("validate_pair", AiExportFxSnapshotRequest.model_validate, _request_payload("fx"), [Refusal("a-currency-with-itself", {"quote_currency": "USD"})]),
    RefusalTable(
        "validate_entry",
        AiExportDatasetCatalogEntry.model_validate,
        _DATASET,
        [
            Refusal("the-name-of-another-domain", {"id": "asset.position_and_history"}),
            Refusal("a-detail-twice", {"supported_detail_levels": _twice}),
            Refusal("a-component-required-and-optional", {"optional_component_ids": _DATASET["required_component_ids"]}),
        ],
        "dataset",
    ),
    RefusalTable(
        "validate_entry",
        AiExportAnalysisCatalogEntry.model_validate,
        _ANALYSIS,
        [
            Refusal("the-name-of-another-domain", {"id": "asset.trend_analysis"}),
            Refusal("a-dataset-required-and-optional", {"optional_dataset_ids": _ANALYSIS["required_dataset_ids"]}),
            Refusal("a-dataset-suggested-twice", {"additional_export_suggestions": _twice}),
            Refusal("a-dataset-of-another-domain-suggested", {"additional_export_suggestions.0.dataset_id": "asset.position_and_history"}),
            Refusal("an-analysis-suggested-twice", {"suggested_analyses": _twice}),
            Refusal("itself-suggested", {"suggested_analyses": [_ANALYSIS["id"]]}),
            Refusal("an-analysis-of-another-domain-suggested", {"suggested_analyses": ["asset.trend_analysis"]}),
        ],
        "analysis",
    ),
    RefusalTable(
        "validate_catalog",
        AiExportCatalogResponse.model_validate,
        {"datasets": [_DATASET], "analyses": [_ANALYSIS]},
        [
            Refusal("a-dataset-twice", {"datasets": _twice}),
            Refusal("an-analysis-twice", {"analyses": _twice}),
            Refusal("one-name-for-a-dataset-and-an-analysis", {"analyses.0.id": _DATASET["id"]}),
        ],
    ),
    RefusalTable(
        "validate_directory",
        AiExportEntityDirectory.model_validate,
        _DIRECTORY,
        [
            Refusal("brokers-out-of-order", {"brokers": _backwards}),
            Refusal("a-broker-twice", {"brokers": _twice}),
            Refusal("pairs-out-of-order", {"fx_pairs": _backwards}),
            Refusal("a-pair-twice", {"fx_pairs": _twice}),
        ],
    ),
    RefusalTable(
        "validate_coverage",
        AiExportHistoryCoverage.model_validate,
        _COVERAGE,
        [
            Refusal("days-that-are-not-the-period", {"requested_calendar_days": 20, "coverage_ratio": 0.25}),
            Refusal("history-that-starts-before-the-period", {"available_period": {"start": "2025-12-30", "end": "2026-01-03"}}),
            Refusal("history-that-ends-after-the-period", {"available_period": {"start": "2026-01-08", "end": "2026-01-12"}}),
            Refusal("covered-days-that-are-not-the-history", {"covered_calendar_days": 4, "coverage_ratio": 0.4}),
            Refusal("a-share-that-is-not-the-days", {"coverage_ratio": 0.6}),
            Refusal("complete-on-half-the-days", {"complete": True, "reason_code": None}),
            Refusal("quotes-from-no-day", {"earliest_source_date": None}),
        ],
        "some-history",
    ),
    RefusalTable(
        "validate_coverage",
        AiExportHistoryCoverage.model_validate,
        _NO_HISTORY,
        [
            Refusal("days-without-a-history", {"covered_calendar_days": 5, "coverage_ratio": 0.5}),
            Refusal("carried-prices-from-no-day", {"backward_filled_count": 2}),
        ],
        "no-history",
    ),
    RefusalTable(
        "validate_ranges",
        AiExportSnapshotMeta.model_validate,
        _META,
        [Refusal("another-day-than-the-end-of-the-period", {"snapshot_as_of": "2026-01-09"}), Refusal("a-calculation-that-starts-after-the-period", {"calculation_range.start": "2026-01-02"})],
    ),
    RefusalTable(
        "validate_manifest",
        AiExportTechnicalSamplingManifest.model_validate,
        {"detail_level": "full", "indicator_policies": _INDICATORS, "indicator_history_row_limit": None},
        [Refusal("indicators-out-of-order", {"indicator_policies": _backwards})],
    ),
    RefusalTable(
        "validate_export_scope",
        AiExportExportScope.model_validate,
        _SCOPE,
        [
            Refusal("included-out-of-order", {"included_broker_ids": _backwards}),
            Refusal("included-twice", {"included_broker_ids": _twice}),
            Refusal("excluded-out-of-order", {"excluded_brokers": _backwards}),
            Refusal("excluded-twice", {"excluded_brokers": _twice}),
            Refusal("included-and-excluded", {"included_broker_ids": [1, 3]}),
        ],
    ),
    RefusalTable(
        "validate_response",
        AiExportSnapshotResponse.model_validate,
        _RESPONSE,
        [
            Refusal("a-dataset-with-the-contract-of-an-analysis", {"analysis_contract": _CONTRACT}),
            Refusal("a-dataset-twice", {"dataset_manifest": _twice}),
            Refusal("the-target-of-another-domain", {"target": {"kind": "asset", "asset_id": 1}}),
        ],
        "dataset",
    ),
    RefusalTable(
        "validate_response",
        AiExportSnapshotResponse.model_validate,
        {**_RESPONSE, "selection": _analysis_selection("portfolio"), "analysis_contract": _CONTRACT},
        [Refusal("no-contract", {"analysis_contract": ABSENT})],
        "analysis",
    ),
    RefusalTable("validate_export_scope_fact", AiExportSnapshotResponse.model_validate, _BROKER_RESPONSE, [Refusal("brokers-left-out-of-one-brokers-export", {"export_scope": _SCOPE})], "broker"),
    RefusalTable(
        "validate_export_scope_fact",
        AiExportSnapshotResponse.model_validate,
        {**_RESPONSE, "export_scope": _SCOPE},
        [Refusal("a-broker-nobody-names", {"entity_directory.brokers": _BROKERS[:1]})],
        "portfolio",
    ),
]


@pytest.mark.parametrize(("table", "case"), refusal_cases(TABLES))
def test_an_export_whose_parts_disagree_is_refused(table, case):
    assert_refused(table, case)
