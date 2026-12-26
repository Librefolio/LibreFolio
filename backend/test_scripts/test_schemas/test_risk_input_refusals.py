"""What the risk models around the outputs refuse: a scenario file, the prepared series an analytic reads, a request, a result.

One table per validator of ``schemas/risk/scenarios.py``, ``series.py``, ``scope.py`` and ``results.py``. The rules with a
test of their own next to the feature they came with are in ``test_risk_schemas.py``.
"""

import pytest

from backend.app.schemas.risk.results import RiskAnalyticResult, RiskHistoricalReplayAudit, RiskResultMetadata
from backend.app.schemas.risk.scenarios import (
    RiskGeographyGroupFile,
    RiskHistoricalReplayDefaults,
    RiskHistoricalReplayLimits,
    RiskHistoricalReplayScenarioFile,
    RiskHypotheticalShockDefaults,
    RiskHypotheticalShockLimits,
    RiskHypotheticalShockScenarioFile,
    RiskScenarioCatalogStatus,
    RiskScenarioLocalizedText,
)
from backend.app.schemas.risk.scope import PortfolioRiskScope, RiskCatalogDefinition, RiskQueryRequest
from backend.app.schemas.risk.series import AssetReturnPoint, AssetReturnSeries, AssetValuationPoint, AssetValuationSeries, PreparedAssetSeries, PreparedAssetSeriesSet
from backend.test_scripts.refusal_tables import Refusal, RefusalTable, assert_refused, refusal_cases

# --- Scenario files ---------------------------------------------------------------------------------------------------

_TEXT = {"en": "A fall", "it": "Un calo"}
_REPLAY_FILE = {
    "schema_version": 1,
    "id": "sample_fall",
    "kind": "historical_replay",
    "tags": ["equity", "rates"],
    "name": _TEXT,
    "description": _TEXT,
    "defaults": {"start": "2020-02-19", "end": "2020-03-23"},
}
_SHOCK_FILE = {
    "schema_version": 1,
    "id": "sample_shock",
    "kind": "hypothetical_shock",
    "name": _TEXT,
    "description": _TEXT,
    "allowed_dimensions": ["asset_class"],
    "defaults": {"dimension": "asset_class", "bucket_shocks": {"stock": -0.3, "bond": -0.1}},
}
_LANGUAGES = [f"a{chr(ord('a') + at)}" for at in range(21)]

SCENARIO_TABLES = [
    RefusalTable(
        "validate_language_map",
        RiskScenarioLocalizedText.model_validate,
        _TEXT,
        [
            Refusal("a-bare-text", {"": "A fall"}),
            Refusal("no-language", {"": {}}),
            Refusal("too-many-languages", {"": dict.fromkeys(_LANGUAGES, "A fall")}),
            Refusal("a-language-that-is-no-text", {"": {1: "A fall"}}),
            Refusal("a-text-that-is-a-number", {"en": 1}),
            Refusal("a-language-name-for-its-code", {"english": "A fall"}),
            Refusal("an-empty-text", {"it": "  "}),
            Refusal("a-text-too-long", {"it": "x" * 2001}),
            Refusal("a-language-twice", {" EN ": "A drop"}),
        ],
    ),
    RefusalTable(
        "validate_period",
        RiskHistoricalReplayDefaults.model_validate,
        _REPLAY_FILE["defaults"],
        [Refusal("no-end", {"end": None}), Refusal("no-start", {"start": None}), Refusal("ends-before-it-starts", {"end": "2020-02-18"})],
    ),
    RefusalTable("validate_calendar_bounds", RiskHistoricalReplayLimits.model_validate, {"minimum_calendar_days": 5, "maximum_calendar_days": 5}, [Refusal("longest-under-the-shortest", {"maximum_calendar_days": 4})]),
    RefusalTable(
        "normalize_bucket_shocks",
        RiskHypotheticalShockDefaults.model_validate,
        _SHOCK_FILE["defaults"],
        [Refusal("a-bucket-with-no-name", {"bucket_shocks. ": -0.1}), Refusal("a-name-too-long", {f"bucket_shocks.{'x' * 81}": -0.1}), Refusal("a-bucket-twice", {"bucket_shocks. stock": -0.1})],
        loc=("bucket_shocks",),
    ),
    RefusalTable("validate_shock_bounds", RiskHypotheticalShockLimits.model_validate, {"minimum_shock": -0.5, "maximum_shock": 0.5}, [Refusal("no-room-between-the-bounds", {"maximum_shock": -0.5})]),
    RefusalTable(
        "validate_id",
        RiskHistoricalReplayScenarioFile.model_validate,
        _REPLAY_FILE,
        [Refusal("upper-case", {"id": "Sample_fall"}), Refusal("a-space-around", {"id": " sample_fall"}), Refusal("a-hyphen", {"id": "sample-fall"})],
        "scenario",
        loc=("id",),
    ),
    RefusalTable("validate_tags", RiskHistoricalReplayScenarioFile.model_validate, _REPLAY_FILE, [Refusal("a-tag-twice", {"tags": ["equity", "equity"]})], loc=("tags",)),
    RefusalTable("validate_localized_lengths", RiskHistoricalReplayScenarioFile.model_validate, _REPLAY_FILE, [Refusal("a-name-too-long", {"name.it": "x" * 161})]),
    RefusalTable("validate_allowed_dimensions", RiskHypotheticalShockScenarioFile.model_validate, _SHOCK_FILE, [Refusal("a-dimension-twice", {"allowed_dimensions": ["asset_class", "asset_class"]})], loc=("allowed_dimensions",)),
    RefusalTable(
        "validate_hypothetical_defaults",
        RiskHypotheticalShockScenarioFile.model_validate,
        _SHOCK_FILE,
        [
            Refusal("the-default-dimension-not-allowed", {"defaults.dimension": "sector"}),
            Refusal("more-buckets-than-allowed", {"limits": {"maximum_buckets": 1}}),
            Refusal("a-shock-under-the-lowest", {"limits": {"minimum_shock": -0.2}}),
            Refusal("a-shock-over-the-highest", {"limits": {"maximum_shock": -0.2}}),
            Refusal("a-choice-between-one-dimension", {"editable": {"dimension": True}}),
        ],
    ),
    RefusalTable(
        "validate_id",
        RiskGeographyGroupFile.model_validate,
        {"schema_version": 1, "id": "sample_group", "name": _TEXT, "members": ["ITA", "FRA"]},
        [Refusal("a-hyphen", {"id": "sample-group"})],
        "geography",
        loc=("id",),
    ),
    RefusalTable(
        "validate_members",
        RiskGeographyGroupFile.model_validate,
        {"schema_version": 1, "id": "sample_group", "name": _TEXT, "members": ["ITA", "FRA"]},
        [Refusal("a-two-letter-country", {"members.0": "IT"}), Refusal("a-country-twice", {"members.0": "fra"})],
        loc=("members",),
    ),
    RefusalTable(
        "validate_loaded_at",
        RiskScenarioCatalogStatus.model_validate,
        {"loaded_at": "2026-01-01T00:00:00Z", "built_in_count": 1, "host_count": 0, "warning_count": 0},
        [Refusal("no-timezone", {"loaded_at": "2026-01-01T00:00:00"})],
        loc=("loaded_at",),
    ),
]

# --- Prepared series --------------------------------------------------------------------------------------------------

_D0, _D1, _D2, _D3 = (f"2026-01-0{day}" for day in range(1, 5))


def _valuation(day, currency="EUR"):
    return {"valuation_date": day, "effective_price_date": day, "is_price_carried_forward": False, "native_close": "100", "native_currency": currency, "target_close": "100", "target_currency": currency}


def _return(day, previous):
    return {"date": day, "previous_valuation_date": previous, "value": 0.01}


def _prepared(asset_id):
    return {
        "valuations": {"asset_id": asset_id, "target_currency": "EUR", "points": [_valuation(day) for day in (_D0, _D1, _D2)]},
        "returns": {"asset_id": asset_id, "target_currency": "EUR", "points": [_return(_D1, _D0), _return(_D2, _D1)]},
    }


_CONVERTED = {**_valuation(_D1), "native_currency": "USD", "fx_rate": "0.9", "fx_rate_date": _D1}
_SET = {
    "requested_range": {"start": _D1, "end": _D2},
    "baseline_date": _D0,
    "effective_range": {"start": _D1, "end": _D2},
    "target_currency": "EUR",
    "series": [_prepared(1), _prepared(2)],
    "joint_valuation_dates": [_D0, _D1, _D2],
    "joint_return_dates": [_D1, _D2],
    "n_observations": 2,
    "calendar_days": 2,
    "annualization_factor": 365.0,
    "fx_fingerprint": "0" * 64,
}
_EMPTY_SET = {"requested_range": {"start": _D1, "end": _D2}, "target_currency": "EUR", "fx_fingerprint": "0" * 64}

SERIES_TABLES = [
    RefusalTable(
        "validate_provenance",
        AssetValuationPoint.model_validate,
        _CONVERTED,
        [
            Refusal("a-price-of-the-day-after", {"effective_price_date": _D2}),
            Refusal("converted-without-a-rate", {"fx_rate": None}),
            Refusal("converted-without-the-day-of-its-rate", {"fx_rate_date": None}),
            Refusal("a-rate-carried-from-the-same-day", {"is_fx_carried_forward": True}),
            Refusal("a-rate-carried-from-no-day", {"native_currency": "EUR", "fx_rate": None, "fx_rate_date": None, "is_fx_carried_forward": True}),
        ],
    ),
    RefusalTable("validate_dates", AssetReturnPoint.model_validate, _return(_D1, _D0), [Refusal("from-the-same-day", {"previous_valuation_date": _D1})]),
    RefusalTable(
        "validate_points",
        AssetValuationSeries.model_validate,
        _prepared(1)["valuations"],
        [
            Refusal("days-out-of-order", {"points": lambda points: points[::-1]}),
            Refusal("a-day-twice", {"points": lambda points: [points[0], *points]}),
            Refusal("a-point-in-another-currency", {"points.1": _valuation(_D1, "USD")}),
        ],
        "valuations",
    ),
    RefusalTable(
        "validate_points",
        AssetReturnSeries.model_validate,
        _prepared(1)["returns"],
        [Refusal("days-out-of-order", {"points": lambda points: points[::-1]}), Refusal("a-day-twice", {"points": lambda points: [points[0], *points]})],
        "returns",
    ),
    RefusalTable(
        "validate_alignment",
        PreparedAssetSeries.model_validate,
        _prepared(1),
        [
            Refusal("the-returns-of-another-asset", {"returns.asset_id": 2}),
            Refusal("the-returns-in-another-currency", {"returns.target_currency": "USD"}),
            Refusal("a-return-missing", {"returns.points": lambda points: points[:1]}),
            Refusal("a-return-over-two-days", {"returns.points.1.previous_valuation_date": _D0}),
        ],
        "one-asset",
    ),
    RefusalTable(
        "validate_alignment",
        PreparedAssetSeriesSet.model_validate,
        _SET,
        [
            Refusal("an-asset-twice", {"series.1": _prepared(1)}),
            Refusal("valuation-days-out-of-order", {"series": [], "joint_valuation_dates": [_D1, _D0, _D2], "joint_return_dates": [_D0, _D2], "effective_range.start": _D0}),
            Refusal("a-return-day-missing", {"series": [], "joint_return_dates": [_D1], "n_observations": 1, "effective_range.end": _D1, "calendar_days": 1}),
            Refusal("observations-that-are-not-the-returns", {"n_observations": 1, "annualization_factor": 182.5}),
            Refusal("series-in-another-currency", {"target_currency": "USD"}),
            Refusal("series-on-another-calendar", {"joint_valuation_dates.2": _D3, "joint_return_dates.1": _D3, "effective_range.end": _D3, "calendar_days": 3, "annualization_factor": 2 * 365 / 3}),
            Refusal("no-baseline", {"baseline_date": None}),
            Refusal("a-start-after-the-first-common-day", {"baseline_date": _D1, "calendar_days": 1, "annualization_factor": 730.0}),
            Refusal("no-range", {"effective_range": None}),
            Refusal("a-range-that-starts-before", {"effective_range.start": _D0}),
            Refusal("a-range-that-ends-after", {"effective_range.end": _D3}),
            Refusal("more-days-than-the-span", {"calendar_days": 3, "annualization_factor": 2 * 365 / 3}),
        ],
        "asset-set",
    ),
    RefusalTable(
        "validate_alignment",
        PreparedAssetSeriesSet.model_validate,
        _EMPTY_SET,
        [Refusal("days", {"calendar_days": 1}), Refusal("a-factor", {"annualization_factor": 365.0}), Refusal("a-range", {"effective_range": {"start": _D1, "end": _D2}}), Refusal("a-start-without-a-common-day", {"baseline_date": _D1})],
        "empty-set",
    ),
    RefusalTable(
        "validate_alignment",
        PreparedAssetSeriesSet.model_validate,
        {**_EMPTY_SET, "baseline_date": _D1, "joint_valuation_dates": [_D1]},  # one common day: a start, and no return yet
        [Refusal("a-start-that-is-not-the-common-day", {"baseline_date": _D0})],
        "one-common-day",
    ),
]

# --- Requests, catalogue and results ----------------------------------------------------------------------------------

_QUERY = {
    "scope": {"kind": "asset", "asset_id": 1},
    "date_range": {"start": _D1, "end": _D2},
    "target_currency": "EUR",
    "mode": "historical",
    "analytics": [{"instance_id": "kpi", "analytic_code": "kpi"}],
}
_AUDIT = {
    "proxy_count": 2,
    "proxy_assets": [{"asset_id": 1, "proxy_asset_id": 11}, {"asset_id": 2, "proxy_asset_id": 12}],
    "excluded_count": 2,
    "excluded_assets": [{"asset_id": 3, "weight": 0.25, "treatment": "omitted_from_replay"}, {"asset_id": 4, "weight": 0.5, "treatment": "omitted_from_replay"}],
    "excluded_weight_total": 0.75,
    "composition_policy": "current_buy_and_hold",
}
_METADATA = {
    "analyzed_range": {"start": _D1, "end": _D2},
    "n_observations": 2,
    "calendar_days": 2,
    "annualization_factor": 365.0,
    "coverage": 1.0,
    "currency": "EUR",
    "scope": "portfolio",
    "mode": "historical",
    "return_basis": "twrr",
    "algorithm_version": "1",
    "computed_at": "2026-01-04T00:00:00Z",
}
_ASSET_METADATA = {**_METADATA, "scope": "asset", "return_basis": "price_only"}
_SAMPLED = {**_METADATA, "sampling_method": "mc", "path_count": 1024, "random_seed": 7}
_RESULT = {"instance_id": "contribution", "analytic_code": "contribution", "status": "ok", "output": {"kind": "contribution", "portfolio_volatility": 0.1}, "metadata": _METADATA, "data_quality": {}}
_ERROR = {"code": "execution_failed", "message": "stopped"}

RESULT_TABLES = [
    RefusalTable("validate_query", RiskQueryRequest.model_validate, _QUERY, [Refusal("a-composition-policy-on-history", {"composition_policy": "current_buy_and_hold"})]),
    *(
        RefusalTable(
            "validate_unique_capabilities",
            RiskCatalogDefinition.model_validate,
            {"analytic_code": "kpi", "supported_scopes": ["asset"], "supported_modes": ["historical"]},
            [Refusal("twice", {field: lambda values: values * 2})],
            field,
            loc=(field,),
        )
        for field in ("supported_scopes", "supported_modes")
    ),
    RefusalTable(
        "validate_audit",
        RiskHistoricalReplayAudit.model_validate,
        _AUDIT,
        [
            Refusal("exclusions-miscounted", {"excluded_count": 1}),
            Refusal("proxies-out-of-order", {"proxy_assets": lambda rows: rows[::-1]}),
            Refusal("a-proxied-asset-twice", {"proxy_assets.1.asset_id": 1}),
            Refusal("exclusions-out-of-order", {"excluded_assets": lambda rows: rows[::-1]}),
            Refusal("an-excluded-asset-twice", {"excluded_assets.1.asset_id": 3}),
            Refusal("proxied-and-excluded", {"proxy_assets.1.asset_id": 3}),
            Refusal("a-weight-left-out-is-not-the-sum", {"excluded_weight_total": 0.5}),
        ],
    ),
    RefusalTable("normalize_broker_ids", RiskResultMetadata.model_validate, _METADATA, [Refusal("a-broker-twice", {"broker_ids": [1, 1]})], loc=("broker_ids",)),
    RefusalTable(
        "validate_context",
        RiskResultMetadata.model_validate,
        {**_METADATA, "n_observations": 0, "calendar_days": 0, "annualization_factor": None},
        [Refusal("days", {"calendar_days": 2}), Refusal("a-factor", {"annualization_factor": 365.0})],
        "empty",
    ),
    RefusalTable(
        "validate_context",
        RiskResultMetadata.model_validate,
        _METADATA,
        [
            Refusal("observations-over-no-days", {"calendar_days": 0}),
            Refusal("history-with-a-composition-policy", {"composition_policy": "current_buy_and_hold"}),
            Refusal("today's-composition-without-a-policy", {"mode": "current_composition"}),
            Refusal("paths-without-sampling", {"path_count": 1024}),
            Refusal("a-random-seed-without-sampling", {"random_seed": 7}),
            Refusal("a-sobol-start-without-sampling", {"sobol_start_index": 1}),
            Refusal("a-bootstrap-seed-without-sampling", {"bootstrap_seed": 7}),
        ],
        "portfolio",
    ),
    RefusalTable("validate_context", RiskResultMetadata.model_validate, _ASSET_METADATA, [Refusal("brokers", {"broker_ids": [1]}), Refusal("a-composition-day", {"composition_as_of": _D2})], "asset"),
    RefusalTable(
        "validate_context",
        RiskResultMetadata.model_validate,
        _SAMPLED,
        [
            Refusal("no-paths", {"path_count": None}),
            Refusal("a-sobol-start-on-pseudo-random-draws", {"sobol_start_index": 1}),
            Refusal("two-seeds", {"bootstrap_seed": 7}),
            Refusal("no-seed", {"random_seed": None}),
        ],
        "sampled",
    ),
    RefusalTable(
        "validate_context",
        RiskResultMetadata.model_validate,
        {**_METADATA, "sampling_method": "qmc", "path_count": 1024, "sobol_start_index": 1},
        [Refusal("no-start", {"sobol_start_index": None}), Refusal("a-random-seed", {"random_seed": 7}), Refusal("a-bootstrap-seed", {"bootstrap_seed": 7})],
        "quasi-random",
    ),
    RefusalTable("validate_status_payload", RiskAnalyticResult.model_validate, _RESULT, [Refusal("a-success-with-an-error", {"error": _ERROR})], "success"),
    RefusalTable("validate_status_payload", RiskAnalyticResult.model_validate, {"instance_id": "kpi", "analytic_code": "kpi", "status": "failed", "error": _ERROR}, [Refusal("a-failure-with-an-output", {"output": _RESULT["output"]})], "failure"),
]


@pytest.mark.parametrize(("table", "case"), refusal_cases([*SCENARIO_TABLES, *SERIES_TABLES, *RESULT_TABLES]))
def test_a_contradictory_payload_is_refused(table, case):
    assert_refused(table, case)


def test_a_text_already_read_is_taken_as_it_is():
    """A scenario model built from another one's texts: the language map is not read a second time."""
    text = RiskScenarioLocalizedText.model_validate({" EN ": " A fall "})
    assert RiskScenarioLocalizedText.model_validate(text).root == {"en": "A fall"}


def test_a_portfolio_scope_written_with_no_asset_filter_has_none():
    assert PortfolioRiskScope.model_validate({"kind": "portfolio", "asset_ids": None}).asset_ids is None
