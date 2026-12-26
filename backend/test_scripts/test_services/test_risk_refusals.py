"""What the risk services refuse, one edit of an accepted input at a time: the metrics, the analytics' declarations and
inputs, the simulation engine's request and result, the parameter estimates, the built-in scenario files."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from backend.app.schemas.risk.outputs import RiskKpiOutput
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskOutputKind, RiskScopeKind
from backend.app.services.risk import acquired, metrics
from backend.app.services.risk.analytic_helpers import (
    dated_horizon_window,
    elapsed_calendar_days,
    prepared_asset_returns,
    prepared_scope_series,
    require_joint_baseline,
    require_joint_return_dates,
)
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.quant.estimation import align_simple_returns, estimate_drift_uncertainty, estimate_gbm_parameters
from backend.app.services.risk.quant.models import SimulationEngineRequest, SimulationEngineResult
from backend.app.services.risk.quant.optimization_models import OptimizationEngineRequest, OptimizationEngineResult
from backend.app.services.risk.quant.spawn_worker import SpawnWorkerPool
from backend.app.services.risk.scenario_catalog import (
    RiskScenarioCatalogLoadError,
    get_loaded_risk_scenario_catalog,
    load_risk_scenario_catalog,
    loader,
)
from backend.test_scripts.refusal_tables import ABSENT, Refusal, RefusalTable, assert_refused, refusal_cases
from backend.test_scripts.test_services.test_risk_analytics import make_context
from backend.test_scripts.test_services.test_risk_registry import DemoParams

NAN = float("nan")
INFINITE = float("inf")


def _call(function: Callable[..., Any]) -> Callable[[dict[str, Any]], Any]:
    return lambda arguments: function(**arguments)


def _metric(function: Callable[..., Any], valid: dict[str, Any], cases: list[Refusal], subject: str = "") -> RefusalTable:
    """A function that takes its input by name and refuses it itself with a ``ValueError``."""
    return RefusalTable(function.__name__, _call(function), valid, cases, subject, raises=ValueError)


_RETURNS = [0.01, -0.02, 0.03, 0.01]

METRICS = [
    _metric(metrics.compounded_return, {"returns": _RETURNS}, [Refusal("a-loss-of-more-than-everything", {"returns.1": -1.01})]),
    _metric(
        metrics.sample_covariance,
        {"left": _RETURNS, "right": _RETURNS},
        [Refusal("different-lengths", {"right": _RETURNS[:3]}), Refusal("one-observation", {"left": [0.01], "right": [0.02]})],
    ),
    _metric(metrics.positive_observation_share, {"returns": _RETURNS}, [Refusal("no-observation", {"returns": []})]),
    _metric(metrics.wealth_index, {"returns": _RETURNS}, [Refusal("a-loss-of-more-than-everything", {"returns.1": -1.01})]),
    _metric(metrics.largest_rally, {"wealth": [1.0, 0.9, 1.2]}, [Refusal("a-debt", {"wealth.1": -0.1})]),
    _metric(
        metrics.summarize_drawdown,
        {"returns": _RETURNS, "elapsed_units": [0, 1, 2, 3, 6]},
        [
            Refusal("days-without-the-baseline", {"elapsed_units": [1, 2, 3, 6]}),
            Refusal("a-day-twice", {"elapsed_units.2": 1}),
            Refusal("days-out-of-order", {"elapsed_units": [0, 2, 1, 3, 6]}),
        ],
    ),
    _metric(metrics.period_returns_from_cumulative, {"cumulative_returns": [0.0, 0.1, 0.05]}, [Refusal("everything-lost", {"cumulative_returns.1": -1.0})]),
    _metric(
        metrics.pairwise_correlation,
        {"left": _RETURNS, "right": [0.02, None, 0.01, 0.03]},
        [Refusal("different-lengths", {"right": [0.02, None, 0.01]}), Refusal("not-a-number", {"left.0": NAN})],
    ),
    _metric(
        metrics.risk_contributions_from_covariance,
        {"covariance": [[0.04, 0.01], [0.01, 0.09]], "weights": [0.5, 0.5]},
        [
            Refusal("a-weight-too-many", {"weights": [0.5, 0.25, 0.25]}),
            Refusal("a-row-too-short", {"covariance.1": [0.01]}),
            Refusal("a-short-position", {"weights": [1.5, -0.5]}),
            Refusal("an-asymmetric-matrix", {"covariance.0.1": 0.02}),
            Refusal("a-negative-variance", {"covariance": [[0.01, -0.2], [-0.2, 0.01]]}),
        ],
    ),
    _metric(
        metrics.current_buy_and_hold_returns,
        {"returns_by_asset": {1: _RETURNS, 2: _RETURNS}, "weights": {1: 0.5, 2: 0.25}, "cash_weight": 0.25},
        [
            Refusal("an-asset-without-a-weight", {"weights": {1: 0.75}}),
            Refusal("a-short-position", {"weights": {1: 1.0, 2: -0.25}}),
            Refusal("different-calendars", {"returns_by_asset.2": _RETURNS[:3]}),
            Refusal("a-cash-debt", {"weights.1": 0.8, "cash_weight": -0.05}),
            Refusal("shares-that-do-not-make-one", {"cash_weight": 0.2}),
            Refusal("a-loss-of-more-than-everything", {"returns_by_asset.1.2": -1.01}),
        ],
    ),
    _metric(
        metrics.hypothetical_stress_return,
        {"shocks": {1: -0.2, 2: 0.1}, "weights": {1: 0.5, 2: 0.25}},
        [
            Refusal("an-asset-without-a-shock", {"shocks.2": ABSENT}),
            Refusal("a-shock-of-more-than-everything", {"shocks.1": -1.01}),
            Refusal("a-short-position", {"weights.2": -0.25}),
        ],
    ),
    _metric(
        metrics.comparison_summary,
        {"primary_returns": _RETURNS, "comparison_returns": [0.0, -0.01, 0.02, 0.0], "annualization_factor": 252.0},
        [
            Refusal("different-lengths", {"comparison_returns": [0.0, -0.01, 0.02]}),
            Refusal("one-observation", {"primary_returns": [0.01], "comparison_returns": [0.0]}),
        ],
    ),
    _metric(
        metrics.horizon_compounded_returns,
        {"returns": _RETURNS, "horizon_observations": 2},
        [Refusal("a-horizon-of-nothing", {"horizon_observations": 0}), Refusal("a-flag-for-a-horizon", {"horizon_observations": True})],
    ),
    _metric(
        metrics.historical_var_cvar,
        {"returns": _RETURNS, "confidence_level": 0.95, "horizon_observations": 2},
        [
            Refusal("a-horizon-longer-than-the-history", {"horizon_observations": 5}),
            Refusal("certainty", {"confidence_level": 1.0}, rule="_confidence"),
            Refusal("no-confidence", {"confidence_level": 0.0}, rule="_confidence"),
        ],
    ),
    _metric(
        metrics.gain_threshold,
        {"returns": _RETURNS, "confidence_level": 0.95, "horizon_observations": 2},
        [Refusal("a-horizon-longer-than-the-history", {"horizon_observations": 5})],
    ),
    _metric(
        metrics.return_distribution_histogram,
        {"returns": _RETURNS, "pinned_edge": -0.02, "gain_edge": 0.03},
        [Refusal("an-infinite-gain-cut", {"gain_edge": INFINITE})],
    ),
]

_UNDERWATER = [0.0, -0.05, -0.1, 0.0]

ACQUIRED = [
    RefusalTable("_finite", _call(acquired.worst_realization_index), {"returns": _RETURNS}, [Refusal("not-a-number", {"returns.0": NAN})], raises=ValueError),
    _metric(acquired.worst_realization_index, {"returns": _RETURNS}, [Refusal("no-return", {"returns": []})]),
    _metric(acquired.best_realization_index, {"returns": _RETURNS}, [Refusal("no-return", {"returns": []})]),
    _metric(acquired.maximum_drawdown, {"drawdowns": _UNDERWATER}, [Refusal("no-day", {"drawdowns": []})]),
    _metric(
        acquired.drawdown_at_risk,
        {"drawdowns": _UNDERWATER},
        [Refusal("only-the-baseline", {"drawdowns": [0.0]}), Refusal("not-even-the-baseline", {"drawdowns": []}, rule="_tail_without_baseline")],
    ),
    _metric(acquired.conditional_drawdown_at_risk, {"drawdowns": _UNDERWATER}, [Refusal("only-the-baseline", {"drawdowns": [0.0]})]),
    _metric(
        acquired.diversification_ratio,
        {"covariance": [[0.04, 0.0], [0.0, 0.09]], "weights": [0.5, 0.5], "portfolio_volatility": 0.18},
        [
            Refusal("a-weight-too-many", {"weights": [0.5, 0.25, 0.25]}),
            Refusal("a-short-position", {"weights": [1.5, -0.5]}),
            Refusal("a-negative-volatility", {"portfolio_volatility": -0.18}),
            Refusal("a-negative-variance", {"covariance.0.0": -0.04}),
        ],
    ),
]

_TWO_ASSETS = {1: _RETURNS, 2: [0.0, 0.01, -0.01, 0.02]}
_MISALIGNED = [
    Refusal("different-calendars", {"returns_by_asset.2": _RETURNS[:3]}),
    Refusal("everything-lost", {"returns_by_asset.1.0": -1.0}),
    Refusal("not-a-number", {"returns_by_asset.1.0": NAN}),
]

ESTIMATES = [
    _metric(
        estimate_gbm_parameters,
        {"returns_by_asset": _TWO_ASSETS, "annualization_factor": 252.0},
        [
            Refusal("no-asset", {"returns_by_asset": {}}),
            Refusal("no-factor", {"annualization_factor": 0.0}),
            *_MISALIGNED,
            Refusal("a-factor-past-every-number", {"annualization_factor": 1e308, "returns_by_asset": {1: [1e300, -0.999, 1e300], 2: [1e300, -0.999, 1e300]}}),
        ],
    ),
    _metric(align_simple_returns, {"returns_by_asset": _TWO_ASSETS, "asset_ids": [1, 2]}, [Refusal("no-asset", {"asset_ids": []}), Refusal("one-observation", {"returns_by_asset": {1: [0.01], 2: [0.02]}}), *_MISALIGNED]),
    _metric(
        estimate_drift_uncertainty,
        {"returns_by_asset": _TWO_ASSETS, "asset_ids": [1, 2], "weights": [0.5, 0.25], "horizon_observations": 20},
        [
            Refusal("a-horizon-of-nothing", {"horizon_observations": 0}),
            Refusal("a-weight-too-few", {"weights": [0.5]}),
            Refusal("a-portfolio-that-loses-everything", {"weights": [100.0, 0.0]}),
        ],
    ),
]

_ENGINE = {"asset_ids": [1, 2], "weights": [0.5, 0.25], "cash_weight": 0.25, "horizon_days": 30, "path_count": 256}
_GBM = {
    **_ENGINE,
    "process": "gbm",
    "sampling_method": "mc",
    "random_seed": 7,
    "annual_drifts": [0.05, 0.03],
    "annual_covariance": [[0.04, 0.01], [0.01, 0.09]],
}
_BOOTSTRAP = {
    **_ENGINE,
    "process": "block_bootstrap",
    "sampling_method": "mc",
    "bootstrap_seed": 7,
    "historical_returns": [[0.01, 0.0], [-0.02, 0.01], [0.03, -0.01]],
    "historical_digest": "0" * 64,
    "block_length_days": 2,
}

SIMULATION = [
    RefusalTable(
        "validate_dimensions",
        SimulationEngineRequest.model_validate,
        _GBM,
        [
            Refusal("an-asset-twice", {"asset_ids": [1, 1]}),
            Refusal("a-weight-too-few", {"weights": [0.75]}),
            Refusal("a-short-position", {"weights": [1.0, -0.25]}),
            Refusal("shares-that-do-not-make-one", {"cash_weight": 0.2}),
        ],
    ),
    RefusalTable(
        "_validate_covariance_shape",
        SimulationEngineRequest.model_validate,
        _GBM,
        [
            Refusal("no-drift", {"annual_drifts": None}),
            Refusal("a-drift-too-few", {"annual_drifts": [0.05]}),
            Refusal("a-row-too-short", {"annual_covariance.1": [0.01]}),
            Refusal("a-negative-variance", {"annual_covariance.0.0": -0.04}),
            Refusal("an-asymmetric-matrix", {"annual_covariance.0.1": 0.02}),
        ],
    ),
    RefusalTable(
        "_validate_parametric_contract",
        SimulationEngineRequest.model_validate,
        _GBM,
        [Refusal("a-prescribed-regime", {"regime": "calm"}), Refusal("a-history", {"historical_returns": _BOOTSTRAP["historical_returns"]})],
    ),
    RefusalTable(
        "_validate_bootstrap_contract",
        SimulationEngineRequest.model_validate,
        _BOOTSTRAP,
        [
            Refusal("a-drift", {"annual_drifts": [0.05, 0.03]}),
            Refusal("the-other-process-seed", {"random_seed": 7}),
            Refusal("quasi-random-paths", {"sampling_method": "qmc"}),
            Refusal("no-seed", {"bootstrap_seed": None}),
            Refusal("no-history", {"historical_returns": None}),
            Refusal("a-day-with-an-asset-missing", {"historical_returns.1": [0.01]}),
            Refusal("everything-lost", {"historical_returns.1.0": -1.0}),
            Refusal("a-block-longer-than-the-history", {"block_length_days": 4}),
        ],
    ),
    RefusalTable(
        "validate_percentiles",
        SimulationEngineResult.model_validate,
        {
            "percentile_paths": [[0.0, -0.1], [0.0, 0.02], [0.0, 0.15]],
            "terminal_mean_return": 0.02,
            "terminal_volatility": 0.1,
            "probability_of_loss": 0.4,
            "terminal_asset_log_means": [0.01, 0.02],
            "terminal_asset_log_covariance": [[0.04, 0.01], [0.01, 0.09]],
        },
        [
            Refusal("other-percentiles", {"percentile_levels": [0.1, 0.5, 0.9]}),
            Refusal("a-path-too-short", {"percentile_paths.0": [0.0]}),
            Refusal("no-horizon", {"percentile_paths": [[0.0], [0.0], [0.0]]}),
            Refusal("percentiles-crossed", {"percentile_paths.0.1": 0.05}),
            Refusal("a-path-that-starts-elsewhere", {"percentile_paths.2.0": 0.01}),
            Refusal("an-asset-without-a-row", {"terminal_asset_log_covariance": [[0.04, 0.01]]}),
            Refusal("a-row-too-short", {"terminal_asset_log_covariance.1": [0.01]}),
        ],
    ),
]

OPTIMISATION = [
    RefusalTable(
        "validate_matrix_and_constraints",
        OptimizationEngineRequest.model_validate,
        {"asset_ids": [1, 2], "returns": [[0.01, 0.0], [-0.02, 0.01]], "annualization_factor": 252, "strategy": "min_risk", "covariance_estimator": "historical", "min_weight": 0.1, "max_weight": 0.9},
        [
            Refusal("an-asset-twice", {"asset_ids": [1, 1]}),
            Refusal("a-day-with-an-asset-missing", {"returns.1": [0.01]}),
            Refusal("a-floor-above-the-cap", {"min_weight": 0.5, "max_weight": 0.45}),
            Refusal("floors-above-the-whole", {"min_weight": 0.6}),
            Refusal("caps-below-the-whole", {"max_weight": 0.4}),
        ],
    ),
    RefusalTable(
        "validate_dimensions",
        OptimizationEngineResult.model_validate,
        {
            "strategy": "min_risk",
            "covariance_estimator": "historical",
            "solver": "clarabel",
            "solver_status": "optimal",
            "expected_period_return": 0.001,
            "expected_annual_return": 0.05,
            "annual_volatility": 0.1,
            "weights": [{"asset_id": asset_id, "weight": 0.5, "marginal_risk_contribution": 0.1, "component_risk_contribution": 0.05, "percentage_risk_contribution": 0.5} for asset_id in (1, 2)],
            "period_expected_returns": [0.001, 0.001],
            "period_covariance": [[0.04, 0.01], [0.01, 0.09]],
            "algorithm_version": "1",
        },
        [
            Refusal("an-asset-without-a-return", {"period_expected_returns": [0.001]}),
            Refusal("an-asset-without-a-row", {"period_covariance": [[0.04, 0.01]]}),
            Refusal("a-row-too-short", {"period_covariance.1": [0.01]}),
        ],
    ),
    RefusalTable(
        "__init__",
        _call(SpawnWorkerPool),
        {"name": "idle", "handler_path": "json:dumps", "workers": 1, "queue_capacity": 0, "timeout_seconds": 1.0, "idle_timeout_seconds": 0.0},
        [
            Refusal("no-worker", {"workers": 0}),
            Refusal("a-queue-shorter-than-empty", {"queue_capacity": -1}),
            Refusal("no-time-to-answer", {"timeout_seconds": 0.0}),
            Refusal("a-rest-before-it-starts", {"idle_timeout_seconds": -1.0}),
        ],
        "SpawnWorkerPool",
        raises=ValueError,
    ),
]


class _OpenParams(BaseModel):
    """Parameters that would swallow a misspelt name."""


def _compute(self, params: BaseModel, context: RiskExecutionContext) -> RiskComputation:
    return RiskComputation(output=RiskKpiOutput(volatility=0.1, max_drawdown=0.2, max_drawdown_duration_days=3), method="demo")


def _needs_an_argument(self, engine: object) -> None:
    self.engine = engine


def _declare(attributes: dict[str, Any]) -> None:
    type("DeclaredRisk", (RiskAnalytic,), attributes).validate_definition()


_DECLARATION = {
    "analytic_code": "declared_risk",
    "algorithm_version": "1.0.0",
    "name_i18n_key": "risk.declared.name",
    "description_i18n_key": "risk.declared.description",
    "output_kind": RiskOutputKind.KPI,
    "supported_scopes": (RiskScopeKind.PORTFOLIO,),
    "supported_modes": (RiskMode.HISTORICAL,),
    "params_model": DemoParams,
    "min_observations": 2,
    "compute": _compute,
}

DECLARATIONS = [
    RefusalTable(
        "validate_definition",
        _declare,
        _DECLARATION,
        [
            Refusal("no-parameters-declared", {"params_model": ABSENT}),
            Refusal("a-blank-version", {"algorithm_version": " "}),
            Refusal("a-blank-name", {"name_i18n_key": " "}),
            Refusal("a-blank-description", {"description_i18n_key": " "}),
            Refusal("no-scope", {"supported_scopes": ()}),
            Refusal("a-scope-twice", {"supported_scopes": (RiskScopeKind.PORTFOLIO, RiskScopeKind.PORTFOLIO)}),
            Refusal("no-mode", {"supported_modes": ()}),
            Refusal("parameters-that-swallow-anything", {"params_model": lambda _own: _OpenParams}),
            Refusal("no-observation-needed", {"min_observations": 0}),
        ],
        "value",
        raises=ValueError,
    ),
    RefusalTable(
        "validate_definition",
        _declare,
        _DECLARATION,
        [
            Refusal("an-unknown-output", {"output_kind": "kpi_of_mine"}),
            Refusal("an-unknown-scope", {"supported_scopes": ("planet",)}),
            Refusal("an-unknown-mode", {"supported_modes": ("someday",)}),
            Refusal("parameters-that-are-no-model", {"params_model": lambda _own: dict}),
            Refusal("nothing-to-compute", {"compute": ABSENT}),
            Refusal("a-constructor-with-arguments", {"": lambda declared: {**declared, "__init__": _needs_an_argument}}),
        ],
        "type",
        raises=TypeError,
    ),
]


def _with_context(read: Callable[[RiskExecutionContext], Any]) -> Callable[[dict[str, Any]], Any]:
    """``read`` on a portfolio of two assets, with the case's fields changed."""
    return lambda changes: read(replace(make_context(_TWO_ASSETS), **changes))


_NO_SERIES = Refusal("no-prepared-series", {"prepared_series": None})
_PREPARED = make_context(_TWO_ASSETS).prepared_series
#: Its starting day is the day of its first return.
_LATE_START = _PREPARED.model_copy(update={"baseline_date": _PREPARED.joint_return_dates[0]})

INPUTS = [
    RefusalTable(rule, _with_context(read), {}, cases, raises=RiskUnavailableError)
    for rule, read, cases in (
        ("_prepared_series", lambda context: prepared_asset_returns(context, 1), [_NO_SERIES]),
        ("prepared_scope_series", prepared_scope_series, [Refusal("no-usable-asset", {"scope_asset_ids": ()})]),
        ("require_joint_baseline", require_joint_baseline, [_NO_SERIES, Refusal("a-start-on-the-first-return", {"prepared_series": _LATE_START})]),
        ("require_joint_return_dates", require_joint_return_dates, [_NO_SERIES]),
        ("elapsed_calendar_days", elapsed_calendar_days, [Refusal("no-baseline", {"primary_baseline_date": None})]),
    )
]

TABLES = [*METRICS, *ACQUIRED, *ESTIMATES, *SIMULATION, *OPTIMISATION, *DECLARATIONS, *INPUTS]


@pytest.mark.filterwarnings("ignore:overflow encountered:RuntimeWarning")  # a-factor-past-every-number
@pytest.mark.parametrize(("table", "case"), refusal_cases(TABLES))
def test_a_wrong_input_is_refused(table: RefusalTable, case: Refusal) -> None:
    assert_refused(table, case)


@pytest.mark.parametrize(("table", "case"), refusal_cases(INPUTS))
def test_a_missing_series_is_told_as_missing_data(table: RefusalTable, case: Refusal) -> None:
    with pytest.raises(RiskUnavailableError) as refused:
        table.accept(dict(case.edit))
    assert refused.value.code == RiskErrorCode.DATA_UNAVAILABLE


def test_an_asset_outside_the_prepared_series_is_named() -> None:
    with pytest.raises(RiskUnavailableError) as refused:
        prepared_asset_returns(make_context(_TWO_ASSETS), 3)
    assert refused.value.details == {"asset_id": 3}


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        pytest.param(lambda: metrics.underwater_drawdown([]), [], id="no-wealth-no-drawdown"),
        pytest.param(lambda: metrics.period_returns_from_cumulative([0.1]), [], id="one-level-no-return"),
        pytest.param(lambda: metrics.current_buy_and_hold_returns({}, {}), [], id="no-asset-no-return"),
        pytest.param(lambda: metrics.horizon_compounded_returns(_RETURNS, 5), [], id="a-horizon-longer-than-the-history"),
        pytest.param(lambda: dated_horizon_window(None, []), None, id="no-window-no-dates"),
    ],
)
def test_nothing_to_measure_is_an_empty_answer(answer: Callable[[], Any], expected: Any) -> None:
    assert answer() == expected


def test_the_cash_a_portfolio_does_not_state_is_what_its_weights_leave() -> None:
    assets = ({1: [0.1, -0.05]}, {1: 0.75})
    assert metrics.current_buy_and_hold_returns(*assets) == metrics.current_buy_and_hold_returns(*assets, cash_weight=0.25)


def test_parameters_already_read_by_another_model_are_read_again() -> None:
    class OtherParams(BaseModel):
        risk_free_annual_rate: float

    declared = type("DeclaredRisk", (RiskAnalytic,), dict(_DECLARATION))
    own = DemoParams(risk_free_annual_rate=0.02)
    assert declared.validate_params(own) is own
    assert declared.validate_params(OtherParams(risk_free_annual_rate=0.02)) == own


_NAMES = "{en: One, it: Uno, fr: Un, es: Uno}"
_REPLAY = "schema_version: 1\nid: a_replay\nkind: historical_replay\n" f"name: {_NAMES}\ndescription: {_NAMES}\n" "defaults: {start: 2020-01-01, end: 2020-01-31}\n"
_UNION = f"schema_version: 1\nid: european_union\nname: {_NAMES}\nmembers: [ITA, FRA]\n"
_CATALOGUE = {"historical/a.yml": _REPLAY, "geography/eu.yml": _UNION}


def _load_built_in(directory: Path, files: dict[str, str]) -> Any:
    built_in = directory / "built_in"
    for name, text in files.items():
        path = built_in / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return load_risk_scenario_catalog(built_in_dir=built_in, host_dir=directory / "host")


def test_a_small_built_in_catalogue_loads(tmp_path: Path) -> None:
    catalogue = _load_built_in(tmp_path, _CATALOGUE)
    assert [entry.scenario.id for entry in catalogue.items] == ["a_replay"]
    assert catalogue.geography_members() == {"european_union": frozenset({"ITA", "FRA"})}


@pytest.mark.parametrize(
    ("files", "named"),
    [
        pytest.param({}, "built_in", id="no-directory"),
        pytest.param({"geography/eu.yml": _UNION}, "no scenarios", id="no-scenario"),
        pytest.param({"historical/a.yml": _REPLAY}, "european_union", id="no-european-union"),
        pytest.param({**_CATALOGUE, "historical/b.yml": _REPLAY}, "historical/b.yml: duplicate", id="a-scenario-twice"),
        pytest.param({**_CATALOGUE, "geography/b.yml": _UNION}, "european_union", id="a-group-twice"),
        pytest.param({**_CATALOGUE, "elsewhere/b.yml": _REPLAY}, "elsewhere/b.yml", id="a-file-nobody-reads"),
        pytest.param({**_CATALOGUE, "hypothetical/b.yml": _REPLAY}, "hypothetical/b.yml: directory", id="a-scenario-in-the-other-directory"),
        pytest.param({**_CATALOGUE, "historical/b.yml": _REPLAY + "id: another\n"}, "duplicate key: id", id="a-key-twice"),
        pytest.param({**_CATALOGUE, "historical/b.yml": "- a list\n"}, "historical/b.yml: YAML root", id="a-file-that-is-a-list"),
        pytest.param({**_CATALOGUE, "historical/b.yml": "#" * 1_000_001}, "historical/b.yml: YAML file", id="a-file-too-large"),
        pytest.param({**_CATALOGUE, "geography/b.yml": _UNION.replace(", es: Uno", "")}, "languages: es", id="a-group-without-a-language"),
    ],
)
def test_a_built_in_catalogue_that_cannot_be_trusted_stops_the_start(files: dict[str, str], named: str, tmp_path: Path) -> None:
    """All of them are one error of the loader, so what tells the cases apart is what its text names."""
    with pytest.raises(RiskScenarioCatalogLoadError, match=named):
        _load_built_in(tmp_path, files)


def test_the_catalogue_is_not_read_before_the_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader, "_loaded_catalog", None)
    with pytest.raises(RuntimeError):
        get_loaded_risk_scenario_catalog()
