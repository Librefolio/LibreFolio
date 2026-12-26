"""What the risk outputs refuse: an analytic that contradicts itself never reaches the page.

One table per validator of ``schemas/risk/outputs.py``. The rules with a test of their own next to the feature they came
with (the simulation's disclosures, the rally, the year's twins) are in ``test_risk_schemas.py``.
"""

import pytest

from backend.app.schemas.risk.outputs import (
    RiskAssetSetDrawdownItem,
    RiskAssetSetDrawdownOutput,
    RiskAssetSetKpiItem,
    RiskAssetSetVarCvarItem,
    RiskDrawdownOutput,
    RiskKpiOutput,
    RiskSimulationOutput,
    RiskStressBucketAudit,
    RiskStressImpact,
    RiskStressOutput,
    RiskVarCvarOutput,
    RiskYearlyBenchmark,
    RiskYearlyReturn,
)
from backend.test_scripts.refusal_tables import Refusal, RefusalTable, assert_refused, refusal_cases

_KPI = {"volatility": 0.2, "max_drawdown": -0.3, "max_drawdown_duration_days": 10, "drawdown_at_risk": -0.1, "conditional_drawdown_at_risk": -0.2}
_KPI_CASES = [
    Refusal("tail-mean-above-its-quantile", {"conditional_drawdown_at_risk": -0.05}),
    Refusal("tail-mean-below-the-worst-fall", {"conditional_drawdown_at_risk": -0.4}),
]

_AUDIT = {"exposure_bucket_id": "technology", "exposure": 1.0, "candidate_bucket_ids": ["technology"], "applied_bucket_id": "technology", "bucket_shock": -0.2, "shock_contribution": -0.2, "rule": "direct"}
_ZERO_AUDIT = {**_AUDIT, "applied_bucket_id": None, "bucket_shock": 0.0, "shock_contribution": 0.0, "rule": "unconfigured_zero"}
_IMPACT = {"asset_id": 1, "shock_return": -0.2, "dimension": "sector", "bucket_audit": [_AUDIT]}
_SHOCK = {
    "method": "hypothetical",
    "dimension": "sector",
    "classification_coverage": 1.0,
    "impacts": [_IMPACT],
    "configured_buckets": [{"bucket_id": "energy", "shock": -0.1}, {"bucket_id": "technology", "shock": -0.2}],
}
_REPLAY = {"method": "historical_replay", "impacts": [{"asset_id": 1, "shock_return": -0.2}]}

_TAIL = {"value_at_risk": 0.02, "conditional_value_at_risk": 0.03}
_VAR = {**_TAIL, "confidence_level": 0.95, "horizon_observations": 1, "observations": 100, "var_bin_edge": -0.02, "gain_bin_edge": 0.01}

_BANDS = [{"day": 0, "p05": 0.0, "p50": 0.0, "p95": 0.0}, {"day": 1, "p05": -0.02, "p50": 0.0, "p95": 0.02}, {"day": 2, "p05": -0.03, "p50": 0.0, "p95": 0.03}]
_SIMULATION = {
    "process": "gbm",
    "sampling_method": "mc",
    "horizon_days": 2,
    "path_count": 1024,
    "drift_estimator": "historical_log_mle",
    "covariance_estimator": "sample_log_returns",
    "aggregation_policy": "current_buy_and_hold",
    "percentile_bands": _BANDS,
    "terminal_mean_return": 0.0,
    "probability_of_loss": 0.5,
}

_RECOVERED = {
    "current_drawdown": 0.0,
    "current_peak_date": "2026-03-01",
    "current_drawdown_duration_days": 0,
    "maximum_drawdown": -0.2,
    "maximum_drawdown_peak_date": "2026-01-10",
    "maximum_drawdown_trough_date": "2026-01-20",
    "maximum_drawdown_recovery_status": "recovered",
    "maximum_drawdown_recovery_date": "2026-01-30",
    "maximum_drawdown_duration_days": 20,
    "maximum_drawdown_recovered_ratio": 1.0,
    "maximum_drawdown_trough_to_peak_ratio": 0.25,
    "remaining_to_peak_ratio": 0.0,
}
_OPEN = {**_RECOVERED, "maximum_drawdown_recovery_status": "open", "maximum_drawdown_recovery_date": None, "maximum_drawdown_recovered_ratio": 0.5}
_NO_FALL = {
    **_RECOVERED,
    "maximum_drawdown": 0.0,
    "maximum_drawdown_peak_date": None,
    "maximum_drawdown_trough_date": None,
    "maximum_drawdown_recovery_status": "no_drawdown",
    "maximum_drawdown_recovery_date": None,
    "maximum_drawdown_duration_days": 0,
    "maximum_drawdown_recovered_ratio": None,
    "maximum_drawdown_trough_to_peak_ratio": 0.0,
}
_EPISODES = [
    (
        "recovered",
        _RECOVERED,
        [
            Refusal("no-fall", {"maximum_drawdown": 0.0}),
            Refusal("no-peak-date", {"maximum_drawdown_peak_date": None}),
            Refusal("no-trough-date", {"maximum_drawdown_trough_date": None}),
            Refusal("trough-before-its-peak", {"maximum_drawdown_trough_date": "2026-01-05"}),
            Refusal("no-recovered-ratio", {"maximum_drawdown_recovered_ratio": None}),
            Refusal("no-recovery-date", {"maximum_drawdown_recovery_date": None}),
            Refusal("recovery-before-the-trough", {"maximum_drawdown_recovery_date": "2026-01-15"}),
        ],
    ),
    ("open", _OPEN, [Refusal("a-recovery-date", {"maximum_drawdown_recovery_date": "2026-01-30"})]),
    (
        "no-drawdown",
        _NO_FALL,
        [
            Refusal("a-fall", {"maximum_drawdown": -0.2}),
            Refusal("a-peak-date", {"maximum_drawdown_peak_date": "2026-01-10"}),
            Refusal("a-trough-date", {"maximum_drawdown_trough_date": "2026-01-20"}),
            Refusal("a-recovery-date", {"maximum_drawdown_recovery_date": "2026-01-30"}),
            Refusal("a-recovered-ratio", {"maximum_drawdown_recovered_ratio": 1.0}),
            Refusal("a-climb-back", {"maximum_drawdown_trough_to_peak_ratio": 0.25}),
            Refusal("a-duration", {"maximum_drawdown_duration_days": 20}),
        ],
    ),
]
# One series carries its window and its curve's basis; an item of a set is the same episode under its asset's id.
_SERIES_WINDOW = {"available_start": "2026-01-01", "available_end": "2026-03-01", "n_observations": 40, "coverage": 1.0, "calculation_basis": "close", "return_basis": "price_only"}
_EPISODE_MODELS = [(RiskDrawdownOutput, _SERIES_WINDOW), (RiskAssetSetDrawdownItem, {"asset_id": 1})]

_YEAR = {"year": 2025, "start_date": "2024-12-31", "end_date": "2025-12-31", "period_return": 0.1, "complete": True}

TABLES = [
    *(RefusalTable("validate_drawdown_tail_ordering", model.model_validate, {**_KPI, **own}, _KPI_CASES, model.__name__) for model, own in ((RiskKpiOutput, {}), (RiskAssetSetKpiItem, {"asset_id": 1}))),
    RefusalTable(
        "validate_resolution",
        RiskStressBucketAudit.model_validate,
        _AUDIT,
        [
            Refusal("a-candidate-twice", {"candidate_bucket_ids": ["technology", "technology"]}),
            Refusal("applied-is-no-candidate", {"applied_bucket_id": "energy"}),
            Refusal("nothing-applied", {"applied_bucket_id": None}),
            Refusal("contribution-is-not-exposure-times-shock", {"shock_contribution": -0.1}),
        ],
        "configured",
    ),
    RefusalTable(
        "validate_resolution",
        RiskStressBucketAudit.model_validate,
        _ZERO_AUDIT,
        [Refusal("a-bucket-applied", {"applied_bucket_id": "technology"}), Refusal("a-shock-applied", {"bucket_shock": -0.1, "shock_contribution": -0.1})],
        "unconfigured",
    ),
    RefusalTable(
        "validate_bucket_audit",
        RiskStressImpact.model_validate,
        _IMPACT,
        [
            Refusal("a-dimension-without-audit", {"bucket_audit": []}),
            Refusal("a-fallback-without-audit", {"bucket_audit": [], "dimension": None, "metadata_fallback": True}),
            Refusal("an-audit-without-dimension", {"dimension": None}),
            Refusal("shock-is-not-the-sum-of-its-buckets", {"shock_return": -0.1}),
            Refusal("asset-class-by-fallback", {"dimension": "asset_class", "metadata_fallback": True}),
        ],
    ),
    RefusalTable(
        "validate_method_contract",
        RiskStressOutput.model_validate,
        _SHOCK,
        [
            Refusal("no-dimension", {"dimension": None, "impacts": []}),
            Refusal("a-replay-range", {"replay_range": {"start": "2026-01-01", "end": "2026-02-01"}}),
            Refusal("no-coverage", {"classification_coverage": None}),
            Refusal("an-impact-on-another-dimension", {"impacts.0.dimension": "geography"}),
            Refusal("buckets-out-of-order", {"configured_buckets": lambda buckets: buckets[::-1]}),
            Refusal("a-bucket-twice", {"configured_buckets": lambda buckets: [buckets[0], buckets[0]]}),
        ],
        "hypothetical",
    ),
    RefusalTable(
        "validate_method_contract",
        RiskStressOutput.model_validate,
        _REPLAY,
        [
            Refusal("a-dimension", {"dimension": "sector"}),
            Refusal("a-coverage", {"classification_coverage": 1.0}),
            Refusal("configured-buckets", {"configured_buckets": _SHOCK["configured_buckets"]}),
        ],
        "replay",
    ),
    RefusalTable("validate_green_tail", RiskVarCvarOutput.model_validate, _VAR, [Refusal("green-tail-below-the-red-one", {"gain_bin_edge": -0.05})]),
    RefusalTable("validate_tail_ordering", RiskAssetSetVarCvarItem.model_validate, {**_TAIL, "asset_id": 1}, [Refusal("tail-mean-below-its-quantile", {"conditional_value_at_risk": 0.01})], "RiskAssetSetVarCvarItem"),
    RefusalTable(
        "validate_band_horizon",
        RiskSimulationOutput.model_validate,
        _SIMULATION,
        [
            Refusal("the-last-day-missing", {"percentile_bands": _BANDS[:-1]}),
            Refusal("a-day-skipped-read-back-from-the-wire", {"horizon_days": None, "percentile_bands": [_BANDS[0], _BANDS[2]]}),
            *(Refusal(f"day-zero-with-a-{level}", {"percentile_bands.0": {"day": 0, "p05": -0.01, "p50": 0.0, "p95": 0.01, **others}}) for level, others in (("low-end", {"p95": 0.0}), ("high-end", {"p05": 0.0}))),
        ],
    ),
    *(RefusalTable("validate_episode_contract", model.model_validate, {**episode, **own}, cases, f"{model.__name__}-{name}") for model, own in _EPISODE_MODELS for name, episode, cases in _EPISODES),
    RefusalTable("validate_episode_contract", RiskDrawdownOutput.model_validate, {**_RECOVERED, **_SERIES_WINDOW}, [Refusal("window-ends-before-it-starts", {"available_end": "2025-12-31"})], "RiskDrawdownOutput"),
    RefusalTable(
        "validate_window",
        RiskAssetSetDrawdownOutput.model_validate,
        {"available_start": "2026-01-01", "available_end": "2026-03-01", "return_basis": "price_only", "items": []},
        [Refusal("window-ends-before-it-starts", {"available_end": "2025-12-31"})],
    ),
    RefusalTable(
        "validate_span",
        RiskYearlyReturn.model_validate,
        _YEAR,
        [Refusal("ends-the-day-it-starts", {"start_date": "2025-12-31"}), Refusal("ends-in-another-year", {"end_date": "2026-01-02"})],
    ),
    RefusalTable("validate_reason", RiskYearlyBenchmark.model_validate, {"asset_id": 1, "years": [_YEAR]}, [Refusal("years-and-a-reason", {"unavailable_reason": "no_prices"}), Refusal("neither", {"years": []})]),
]


@pytest.mark.parametrize(("table", "case"), refusal_cases(TABLES))
def test_an_output_that_contradicts_itself_is_refused(table, case):
    assert_refused(table, case)
