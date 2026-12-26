# 🗺️ Source Map {: #source-map }

Where each part of the [risk engine](index.md) lives.

## 🐍 Backend

| Source | Responsibility |
|---|---|
| `backend/app/api/v1/risk.py` | The four routes; maps scope errors to 403 and 404. |
| `backend/app/schemas/risk/` | Request, scope, result, metadata and output contracts, and every enum (`RiskMode`, `RiskResultStatus`, `RiskErrorCode`, `RiskOutputKind`, …). |
| `backend/app/schemas/risk/scenarios.py` | Typed scenario catalogue contracts. |
| `backend/app/services/risk/service.py` | `RiskService`: `execute()` orchestrates a query through the modules below (pre-flight, gates, per-analytic isolation, the `failed` envelope); `asset_eligibility()` gives the eligibility verdicts; `catalog()` lists the analytics. |
| `backend/app/services/risk/plan.py` | `AnalyticPlan` — a requested analytic with its plugin and validated parameters — and the predicates on the kind of calculation it asks for (`is_historical_replay_plan()`, `is_hypothetical_plan()`, `is_geography_hypothetical_plan()`, `is_trajectory_plan()`, `reads_days_of_its_own()`, `reads_the_twrr_alone()`, `reads_asset_profile()`). |
| `backend/app/services/risk/scope.py` | The scope: access, holdings and weights (`load_scope_inputs()` into `ScopeInputs`), the asset lookups, the range bound (`bounded_range()`), the bulk price load (`read_observed_prices()`, `prepare_asset_series()`), an asset's last price on days it is not quoted (`last_prices_on()`), when the portfolio held each asset, the ones sold since included, with the portfolio's own daily returns ([`perimeter_returns()`](../../financial_math/returns.md#perimeter-returns)), skipped when only the trajectory's layers or the returns by year are asked (`load_held_history()`), the exclusions (`scope_exclusions()`); `RiskScopeAccessError` and `RiskScopeNotFoundError`, which the API maps to 403 and 404. |
| `backend/app/services/risk/replay.py` | A historical replay's own window and series (`prepare_historical_replay_context()`), and the shorter window it may suggest (`verified_replay_range()`). |
| `backend/app/services/risk/simulation_window.py` | The simulation's own window, its participants and the period the user draws from (`simulation_window()`, `simulation_participants()`, `_chosen_window()`, `prepare_simulation_context()`): see [The Simulation Window](quant_workers.md#simulation-window). |
| `backend/app/services/risk/trajectory.py` | The trajectory: its instants and window (`trajectory_instants()`, `trajectory_window_days()`), each asset read through its windows (`build_trajectory()`), the layers' own contexts (`TrajectoryContexts`) and what the plugins share: see [The Trajectory](plugin_contract.md#trajectory). |
| `backend/app/services/risk/portfolio_track.py` | The portfolio's own track: its engine run (`load_portfolio_run()`), what it held (`load_portfolio_reading()`) and its windows (`build_portfolio_track()`): see [The Portfolio's Own Track](plugin_contract.md#trajectory-portfolio). |
| `backend/app/services/risk/level_chain.py` | The portfolio's daily returns as levels that never reach zero, with the lost and the unknown days apart (`level_chain()`): the trajectory and the returns by year read it. The day that closes a period (`closing_move()`): see [The Closing Day](request_flow.md#closing-day). |
| `backend/app/services/risk/benchmark_days.py` | The days a benchmark stands at its last price beside a portfolio's real history, for a period and for the trajectory: see [Its Last Price, on the Portfolio's Days](request_flow.md#benchmark-last-price). |
| `backend/app/services/risk/yearly.py` | The returns by year: the portfolio's whole life in stretches with a value (`portfolio_spans()`), each benchmark inside it (`benchmark_windows()`) and their context (`yearly_context()`): see [The Returns by Year](plugin_contract.md#yearly-returns). |
| `backend/app/services/risk/results.py` | The execution context (`build_execution_context()`), the gate rules (`available_observations()`, `requires_valid_composition()`), the result envelopes and their metadata (`success_result()`, `unavailable_result()`, `result_metadata()`), the portfolio TWRR as period returns (`portfolio_twrr_returns()`) and the days it is read on (`observation_days()`, for any set of assets; `held_quote_dates()`, for the portfolio's), the warnings and their asset names (`with_warning_asset_names()`). |
| `backend/app/services/risk/data_quality.py` | The data-quality report a result is judged on (`plan_data_quality()`), its warnings (`data_quality_warnings()`), and the banner issues of an `asset_set` scope (`with_asset_set_quality_issues()`). |
| `backend/app/services/risk/base.py` | The plugin contract: `RiskAnalytic`, `RiskExecutionContext`, `RiskComputation`, `RiskUnavailableError`, `RiskSeriesInputs`; the size refusal `resource_limit_error()` and `REMEDY_BY_METRIC`. |
| `backend/app/services/risk/eligibility.py` | Per-asset window facts, the quote days of many assets in one reading (`quote_days()`), an asset's first useful day (`first_useful_day()`), analysis eligibility, replay coverage, common and suggested periods. |
| `backend/app/services/risk/metrics.py` | Pure numeric primitives: volatility, Sharpe and Sortino, drawdown episodes, VaR/CVaR, correlation, risk contributions, buy-and-hold replay. |
| `backend/app/services/risk/rolling.py` | The statistics of `metrics.py` over rolling windows, all windows in one pass: windows counted in observations for the rolling signals, windows counted in calendar days up to a list of instants. |
| `backend/app/services/risk/acquired.py` | Measures re-implemented from the Riskfolio-Lib catalogue in the project's sign conventions; the library is their test oracle, never a runtime dependency. |
| `backend/app/services/risk/analytic_helpers.py` | Extraction helpers that turn a missing input into a declared refusal (`require_primary_returns`, `prepared_scope_series`, …). |
| `backend/app/services/signals/risk_adapters.py` | Adapters reused by the six risk-family [signal plugins](../../../architecture/patterns/signal_plugin_guide/index.md) that read the prepared series (drawdown, rolling volatility, Sharpe, beta, downside deviation and Omega). |
| `backend/app/services/risk/quant/` | The simulation and optimization boundary: engine request and result models, content-keyed caches, spawn worker pools, the QuantLib and Riskfolio workers, the NumPy block bootstrap. |
| `backend/app/services/risk/scenario_catalog/` | Built-in YAML scenarios and the loader that runs at startup. |
| `backend/app/services/risk_plugins/` | The analytics, one folder each: the code in `<analytic_code>/plugin.py`, the `risk.analytics.*` name and description in its `i18n/` fragment. |
| `backend/app/services/risk/registry.py` | `RiskAnalyticRegistry`. |
| `backend/app/services/platform/provider_registry.py` | The `register_plugin` decorator and the folder discovery shared by every plugin registry. |
| `backend/app/services/market_series.py` | Joint and union calendars, target-currency conversion, carried points (note below). |
| `backend/app/services/assets/market_calendar.py` | The market holiday table and the rule that tells a stored carry from a quote. |
| `backend/app/services/platform/data_quality_thresholds.py` | Thresholds shared with the portfolio's data-quality banner. |
| `backend/app/config/__init__.py` | `RISK_SIMULATION_*` and `RISK_OPTIMIZATION_*` worker settings. |

**`market_series.py`.** `prepare_asset_series_set()` reads one point per calendar day.
`prepare_asset_series_set_from_readings()` gives the same `PreparedAssetSeriesSet` from readings
that hold only an asset's observations (`first_point_date`, `observation_dates`, `point_on(day)`).
It builds points only on the days the preparation uses: the baseline day, the days some asset
quotes, the first day of each asset's rate, and the stored rows with the day before each.

`prepare_union_calendar_series()` prepares the same readings without waiting for the youngest
asset. Its calendar holds every day some asset quotes, and each asset starts on its own
`first_price_day`. `calendar_id` is a short code of those days: two answers with the same code can
be joined by date. `reference_days` are days the assets are valued on without entering the calendar.

`series_from_the_beginning()` prolongs some assets of a joint set over the days before its calendar, on
that same union ([its one use](request_flow.md#benchmark-from-the-beginning)).

The simple returns (`float_price_return()`) and the observed annualization factor
(`observed_annualization()`) come from `financial_math/returns.py`
([Financial Math Layer](../../financial_math/package_map.md#package-map)).

## 🎨 Frontend Sources

| Source | Responsibility |
|---|---|
| `frontend/src/lib/features/risk/riskRequest.ts` | Request builders and canonicalization. |
| `frontend/src/lib/features/risk/` | `riskStore` (session cache), `trajectoryStore` and `trajectoryLayers` (the memory of the tracks, layer by layer), `riskPanelController` (the plumbing behind every panel), `riskBenchmarkStore` (the shared benchmark); panels, levels, the lab, `BenchmarkSelect`, eligibility wording. |

How they fit: [Frontend Contract](frontend.md#frontend).
