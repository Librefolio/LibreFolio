# 🎲 Simulation and Optimization Workers {: #quant }

The two heavy analytics, `simulation` and `portfolio_optimization`, never compute in the web
process. QuantLib and Riskfolio-Lib are imported only inside spawned workers, whose handlers are
named by string in `quant/workers.py`. On this page, `quant/` paths are under
`backend/app/services/risk/` and `risk_plugins/` paths under `backend/app/services/`.

## 🎛️ Simulation Parameters {: #simulation-parameters }

`SimulationParams` (`risk_plugins/simulation/plugin.py`):

| Parameter | Default | Rule |
|---|---|---|
| `process` | `block_bootstrap` | Or `gbm`. |
| `regime` | `none` | `calm`, `prolonged_crisis`, `shock_recovery`: block bootstrap only. |
| `sampling_method` | `mc` | `qmc` is GBM only, with a power-of-two `path_count`. |
| `horizon_days` | 365 | 1 to 3 650 calendar days. |
| `path_count` | 8 192 | 256 to 100 000. |
| `bootstrap_seed`, `random_seed`, `sobol_start_index` | 123456 on the one the engine needs | Mutually exclusive by process and sampling. |
| `block_length_days` | Automatic | 1 to 5 000 calendar days; block bootstrap only. |
| `history_start`, `history_end` | None (all the common history) | The period the days are drawn from ([below](#simulation-window)). |

The five modes of the UI are pairs of `process` and `regime` (the block bootstrap with each regime,
then GBM), listed in `frontend/src/lib/features/risk/levels/l4/simulationModes.ts` so that an
invalid pair cannot be built. A payload that names no `process` is read as `gbm` when it uses the
legacy names `sampling`, `paths` or `seed`, asks for `qmc` or carries a parametric seed, and as the
block bootstrap otherwise.

- The **block bootstrap** resamples whole rows of the aligned historical return matrix with NumPy
  (`quant/resampling.py`), so the dependence between assets travels by construction and no
  covariance is estimated.
- **GBM** evolves a correlated geometric Brownian motion with QuantLib from the drift and
  covariance estimated on the same window (`quant/estimation.py`, `quant/quantlib_worker.py`).
- Both run in the `risk-simulation` pool.

The mathematics (calendar days, block length, regimes, drift uncertainty) is in [Simulation Modes](../../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md),
and the refusals users meet are listed in its
[Limits](../../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/limits.md#limits).

### 🪟 The Simulation Window {: #simulation-window }

The simulation reads its own window, never the page's period: all the common history up to today
(`simulation_window()` in `risk/simulation_window.py`).

- **Who takes part** is decided in one place, `simulation_participants()`. A holding whose
  history — from the later of its first price and its first rate, `first_useful_day()` — is shorter
  than the horizon stays out, its weight counted as cash, unless none reaches the horizon.
- **A holding left out** gets a `simulation_asset_shorter_than_horizon` warning naming it, and an
  entry in `excluded_assets` with reason `shorter_than_horizon` and `horizon_days` and
  `first_useful_day` in its `details`.
- **A chosen period** (`history_start`/`history_end`) narrows the days drawn from. A start before
  the common history moves to it with the warning `simulation_history_start_moved`; a period with
  no common day is refused. Who takes part is still decided on all the history (`_chosen_window()`).
- **The context** is rebuilt whole from its series (`prepare_simulation_context()`), which leaves
  the available window in `RiskExecutionContext.simulation_history`. The output reports it as
  `history_available_start`/`_end` and `history_chosen`.

## 📏 Budgets {: #budgets }

The `simulation` rows follow the order of its checks, and the first limit exceeded refuses the
request: every check raises, so the ones after it never run. A scope over two limits is told only
the first: at the defaults, 101 holdings with a usable return series get the remedy `positions`,
not `horizon`.

**Two budgets adapt instead of refusing.**

- Above the path budgets the plugin lowers the path count (`fit_path_count`, `quant/engine.py`) to
  the largest power of two that fits, never below `MIN_SIMULATION_PATHS = 1024`, and declares
  `path_count` against `requested_path_count`.
- A bootstrap history longer than its two ceilings keeps its most recent observations
  (`history_observation_cap`) and declares `history_truncated`.

The builder of the chosen process checks before a request exists; `run_simulation()` then starts
with `validate_resource_budget()`, before its cache lookup. All run after the service's parameter
validation and observation gate ([Request Flow](request_flow.md#request-flow)), which are not size limits.

| Limit | Value | Where | Answer |
|---|---|---|---|
| Assets with a usable return series, both processes (excluded holdings do not count) | `MAX_SIMULATION_ASSETS = 100` | `quant/models.py`, checked by the plugin before the request is built | `unavailable` · `resource_limit` |
| Bootstrap window: aligned observations | `MAX_HISTORY_OBSERVATIONS = 5_000` | `quant/models.py`; `execute()` truncates first | `ok`, `history_truncated` (the builder's defence: `resource_limit`, no remedy) |
| Bootstrap block longer than the window | Block, converted to observations, above the history's count | `risk_plugins/simulation/plugin.py` | `unavailable` · `invalid_parameters` |
| Sobol dimension, QMC only: assets × horizon days | `MAX_SOBOL_DIMENSION = 21_201` | `quant/models.py`, checked by the GBM builder `_build_parametric_request()` | `unavailable` · `resource_limit` |
| Percentile matrix: paths × (horizon + 1) | 20 000 000 | `quant/engine.py` | `ok` with fewer paths; never reached at 1 024 paths |
| Stochastic workload: paths × horizon × assets | 200 000 000 | `quant/engine.py` | `ok` with fewer paths; `unavailable` · `resource_limit` (`horizon`) when 1 024 do not fit |
| Bootstrap history: observations × assets | 250 000 | `quant/engine.py`; `execute()` truncates first | `ok`, `history_truncated` (the engine's defence: `resource_limit`, no remedy) |
| Optimization selection: assets | `MAX_OPTIMIZATION_ASSETS = 100` | `quant/optimization_models.py`, checked by the `portfolio_optimization` plugin before the request is built | `unavailable` · `resource_limit`, metric `assets`, remedy `positions` |
| Optimization returns: observations × assets | 2 000 000 | `quant/optimization_engine.py` | `unavailable` · `resource_limit` |
| Prices of the scope, every analytic: assets × days of the period (or of a replay window) | `MAX_BULK_ITEM_DAYS = 1_000_000` | Defined in `utils/date_range_limits.py`; `risk/scope.py::prepare_asset_series` counts the per-day points of the readings (from each asset's first point) | `unavailable` · `resource_limit`, remedy `period_or_assets`, for every analytic of the request (a replay window: that analytic only) |

### 🩹 Remedies

Every `resource_limit` with a remedy is built by `resource_limit_error()` (`risk/base.py`):
`simulation`'s builders call it directly, and the plugin re-raises through it the
`SimulationResourceLimitError` of the three engine budgets (`quant/engine.py`). Its `details`
carry `metric`, `actual`, `limit` and the `remedy` that `REMEDY_BY_METRIC` maps the metric to:

| `metric` | `remedy` |
|---|---|
| `portfolio_cells`, `stochastic_cells` | `horizon` |
| `assets` | `positions` |
| `sobol_dimension` | `horizon_or_sampling` |
| `price_item_days` | `period_or_assets` |

- A metric missing from the table still answers `resource_limit`, with no `remedy`. So do
  `history_cells` and `observations`: defences no period the user picks can move, because the
  simulation reads [its own history](#simulation-window), never the page's period.
- The scope's price budget is the one limit outside the plugin: `prepare_asset_series()` refuses
  through the same builder, and `RiskService.execute()` answers every planned analytic with it.
- No other module writes a `remedy`, so the remedies the backend can name are exactly the table's
  values: `test_risk_schemas.py` holds them equal to the frontend's `RESOURCE_LIMIT_DISPLAY_CODES`,
  and fails on a `remedy` written anywhere else in the risk packages.

**Why the plugin checks first.** The request's `asset_ids` and `historical_returns` carry the
same ceilings as their `max_length`, but a pydantic `ValidationError` raised while the builder
constructs the request lands outside the plugin's `try`: the service could only log a traceback
and answer `failed` · `execution_failed` ([Result Statuses](request_flow.md#statuses)).

### 🧮 The Optimization Budget

The optimization rows belong to `portfolio_optimization`, a separate analytic.

- `run_optimization()` checks observations × assets against `MAX_OPTIMIZATION_CELLS` as its first
  step, before the cache lookup. For that matrix the plugin answers `resource_limit` with only
  `actual` and `limit` in `details`, copied from `OptimizationResourceLimitError`.
- With no `metric` and no `remedy`, its wording is the generic `risk.errors.resource_limit`.
- The asset count (`MAX_OPTIMIZATION_ASSETS`) is refused earlier, through `resource_limit_error()`.

The engine request models (`SimulationEngineRequest`, `OptimizationEngineRequest`) are
library-neutral and validated again inside the worker. `SimulationEngineRequest` keeps the two
simulation contracts apart: the bootstrap carries the history and its digest and cannot express a
covariance; GBM carries estimated drifts and covariance and cannot carry history.

## 🧵 Pools and Caches {: #pools }

`run_simulation()` and `run_optimization()` check the budget, then:

1. look the request up in a content-keyed TTL cache (`risk_simulation` and `risk_optimization`:
   32 entries, 30 minutes; see [Cache Registry & Admin](../../../architecture/settings_cache.md));
2. let identical concurrent requests share one in-flight job;
3. otherwise submit the job to a `SpawnWorkerPool`.

The cache key covers every input that can change the result (for the bootstrap, the history
through its digest) plus `analytic_code@algorithm_version`. Pools are created lazily on first use
and shut down by the application lifespan.

| Setting (`backend/app/config/__init__.py`, environment variable of the same name) | Default | Effect |
|---|---|---|
| `RISK_SIMULATION_WORKERS`, `RISK_OPTIMIZATION_WORKERS` | 1 (1–8) | Spawned processes per pool. |
| `RISK_SIMULATION_QUEUE_CAPACITY`, `RISK_OPTIMIZATION_QUEUE_CAPACITY` | 2 (0–64) | Jobs that may wait; beyond workers + queue the answer is `worker_busy`. |
| `RISK_SIMULATION_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_TIMEOUT_SECONDS` | 120 / 60 | Hard per-job timeout; beyond it the answer is `execution_timeout`. |
| `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` | 600 (60 in the managed profile, see [`PROFILE_DEFAULTS`](../../../architecture/settings/index.md)) | Idle workers are stopped after this many seconds. |
