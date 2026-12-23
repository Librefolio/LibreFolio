# 🧩 The Plugin Contract {: #plugin-contract }

An analytic is one class, in `backend/app/services/risk_plugins/<analytic_code>/plugin.py`, that extends `RiskAnalytic`
(`backend/app/services/risk/base.py`). It receives validated parameters and a prepared,
**DB-free** `RiskExecutionContext`, and returns a `RiskComputation`. It does not open a database
session or fetch prices: the service did that before calling it
([Request Flow](request_flow.md#request-flow)). The recipe: [Adding a Risk Analytic](adding_an_analytic.md#adding-an-analytic).

## 🏷️ Class Attributes {: #class-attributes }

| Attribute | Meaning |
|---|---|
| `analytic_code` | Stable id matching `^[a-z][a-z0-9_]*$`: the registry key and the `analytic_code` of requests and results. |
| `algorithm_version` | Non-empty string copied into every result's `metadata.algorithm_version`; the simulation and optimization caches key on it. Bump it when the numbers change. |
| `name_i18n_key`, `description_i18n_key` | Frontend catalogue keys of the declaration (by convention `risk.analytics.<name>.name` and `.description`); their texts live in the analytic's `i18n/` fragment. |
| `output_kind` | The `RiskOutputKind` of the output model it returns. |
| `supported_scopes`, `supported_modes` | Non-empty, unique tuples of `RiskScopeKind` and `RiskMode`; the service refuses any other combination before running. |
| `params_model` | A Pydantic model with `ConfigDict(extra="forbid")`; its JSON Schema is the definition's `parameters_schema`, kept on the server. |
| `min_observations` | Positive integer, the observation gate's floor. Statistical analytics use `RISK_MIN_OBSERVATIONS`. |
| `series_inputs` | Which series it reads ([The Primary Series](request_flow.md#primary-series)); defaults to `SCOPE_ASSETS`. |

## ⚙️ Compute or Execute {: #compute-or-execute }

- Implement `compute(params, context) -> RiskComputation` for anything light. The default
  `execute()` runs it with `asyncio.to_thread`, so it never blocks the event loop.
- Override `async execute(params, context)` for work that must leave the process, as `simulation`
  and `portfolio_optimization` do.

To refuse, raise `RiskUnavailableError(message, code=RiskErrorCode..., details={...})`. The message
stays in English for the payload and the logs; the client words the result from `error.code`.

`RiskComputation` carries:

- the `output`, one member of the `RiskAnalyticOutput` union, discriminated on `kind`;
- a free-form `method` label, copied to `metadata.method`;
- the plugin's own `warnings` and `excluded_assets`;
- optional metadata fields: `analyzed_range`, `n_observations`, `calendar_days`,
  `annualization_factor`, `coverage`, `return_basis`, `comparison_asset_id`, `risk_free`, the
  simulation's sampling fields, `historical_replay_audit`. The first six fall back to the
  context's values when left at `None`.

## 🔌 Registration and Discovery {: #registry }

`RiskAnalyticRegistry` (`backend/app/services/risk/registry.py`) specializes the shared plugin
registry described in [Registry Pattern](../../../architecture/patterns/registry_pattern.md):

- **Discovery** loads every analytic folder's `plugin.py`, as
  `backend.app.services.risk_plugins.<analytic_code>.plugin`, once, on first use, under the
  registry's lock; names starting with `_` and the name `base` are skipped.
- **Registration** is the `@register_plugin(RiskAnalyticRegistry)` decorator. It runs
  `validate_definition()`, so an incomplete declaration fails when the module is imported.
- **What it checks:** every attribute present, a canonical lowercase code, non-empty version and
  i18n keys, enum-typed kind, scopes and modes, `extra="forbid"` parameters, a positive integer
  floor, `compute()` or `execute()` implemented, a class instantiable without arguments.
- **Strict.** A duplicate `analytic_code` raises `DuplicatePluginCodeError`, and a plugin module
  that fails to import makes the registry raise `PluginDiscoveryError` instead of serving a partial
  catalogue.
- **Lookup** strips and lower-cases the code. `list_definitions()` returns the catalogue sorted by
  code; that list is `GET /api/v1/risk/catalog`.

## 📚 The Analytics {: #analytics }

| `analytic_code` | Output kind | Scopes | Modes | Floor | Reads |
|---|---|---|---|---|---|
| `historical_kpi` | `kpi` | asset, portfolio | historical, current_composition | 20 | primary |
| `historical_var` | `var_cvar` | asset, portfolio | historical, current_composition | 20 | primary |
| `drawdown_summary` | `drawdown` | asset, portfolio | historical | 2 | primary |
| `correlation` | `matrix` | asset_set, portfolio | historical, current_composition | per pair, 20 by default | scope assets |
| `risk_contribution` | `contribution` | portfolio | current_composition | 20 | scope assets |
| `asset_risk_return` | `risk_return` | asset, portfolio | historical, current_composition | 20 | scope assets; a portfolio in `historical`: primary |
| `comparison` | `comparison` | asset, portfolio | historical, current_composition | 20 | primary + benchmark |
| `stress` | `stress` | asset, asset_set, portfolio | current_composition | 1 | scope assets |
| `simulation` | `simulation` | asset, portfolio | current_composition | 30 | scope assets |
| `portfolio_optimization` | `optimization` | asset_set, portfolio | historical | 30 | scope assets |
| `asset_set_kpi` | `kpi_set` | asset_set | historical | 20 | scope assets |
| `asset_set_var` | `var_cvar_set` | asset_set | historical | 20 | scope assets |
| `asset_set_drawdown` | `drawdown_set` | asset_set | historical | 2 | scope assets |
| `asset_set_risk_return` | `risk_return_set` | asset_set | historical | 20 | scope assets |
| `asset_set_comparison` | `comparison_set` | asset_set | historical | 20 | scope assets |
| `rate_shock` | `rate_shock` | asset | current_composition | 1, never gated (no series read) | the profile's modified duration |
| `trajectory_positions` | `trajectory_positions` | asset, asset_set, portfolio | historical | 20 per window | the tracks |
| `trajectory_ratios` | `trajectory_ratios` | asset, asset_set, portfolio | historical | 20 per window | the tracks |
| `trajectory_benchmark` | `trajectory_benchmark` | asset, asset_set, portfolio | historical | 20 per window | the tracks |
| `trajectory_portfolio` | `trajectory_portfolio` | portfolio | historical | 20 per window | the tracks |
| `yearly_returns` | `yearly_returns` | portfolio | historical | one return | the portfolio's whole life |

"20" is `RISK_MIN_OBSERVATIONS`. `stress` covers two methods: `hypothetical` (bucket shocks along
one dimension) and `historical_replay` (a crisis window, with proxies and exclusions). The five
`*_set` output kinds are lists of per-asset rows with no set-level figure: a selection has no
weights, so there is nothing to aggregate.

`asset_risk_return` publishes a point per holding in `current_composition`. On a portfolio in `historical` it
publishes the whole alone (`items` empty), measured on the real series. On one asset both modes give the same numbers.

### 📈 The Rates Scenario

`rate_shock` is the rates scenario of an asset. For each parallel move of the yield it is asked
(`yield_changes`, decimal ratios, up and down alike, within two points), it gives the price change
−modified duration × Δy (`duration_price_change()` in `financial_math/bond_duration.py`): a
first-order estimate with no convexity.

- **The duration** is the asset profile's `modified_duration`, read by
  `load_asset_classifications()` with the day its value was read and its source: the step holding
  the analysis day, or the first reading when the day comes before it.
- **The profile** is loaded by the scope as for the hypothetical stress (`reads_asset_profile()`
  in `risk/plan.py`). No return series is read, so no observation gate applies
  (`available_observations()` answers `None`).
- **Without a duration** the answer is `data_unavailable` with
  `details.reason = "no_modified_duration"`, never a zero.

### 📊 The Returns by Year {: #yearly-returns }

`yearly_returns` gives the return of each calendar year, for the portfolio (all of it, some brokers or a slice) and for up to
20 benchmarks beside it. `risk/yearly.py` reads the series; `calendar_year_returns()` in `risk/metrics.py` compounds them.

| Parameter | What it does | Default |
|---|---|---|
| `benchmark_asset_ids` | the benchmarks, each read alone on its own prices | none |
| `include_portfolio` | `false` leaves `portfolio_years` empty: for a benchmark added to bars already on screen | `true` |

- **`date_range.start` never changes the answer.** The portfolio is read from its first day with a value. Send the start of the
  period on screen: the engine then finds the run it already has, instead of computing another one.
- **`date_range.end`** is the last day a bar can reach. The bar ends on the last day that tells something of its year.
- **Each series has its own years.** A year runs from the last close of the year before, or from where the series starts.
  `complete` is false for a year entered after its first week, left before its last one, or not over yet; and for one that
  runs from an older close, because the series was silent at the end of the year before.
- **A year without a return is absent**, never a zero. So is a slice's year with a day whose value is not known.
- **A day that loses everything** makes its own year −100 %; the years after it are measured.
- **After a time without a value** the bar starts from the day the portfolio has one again.

!!! example "Emptied and started again"

    You sell everything in November 2022 and buy again on 4 March 2024. 2022 ends in November, 2023 has no bar, 2024 runs from
    4 March: 2022 and 2024 are partial.

**A benchmark is measured on the same span as the portfolio.** `benchmark_windows()` is the one place that decides it:

- In a year the portfolio's bar starts late or ends early, the benchmark's bar has the same start or end. In the example above
  it runs from 4 March in 2024.
- A gap in the middle of a year cuts nothing. In a year without a bar of the portfolio, the benchmark has its whole year.
- It has no year before the portfolio's first one or after its last one, and it ends at its own last price.

A benchmark has either its `years` or an `unavailable_reason`, the word a risk result uses for an excluded
asset; the others still answer. Prices or rates that start late only leave the years before them without a bar; one price of
zero in the days it is measured on refuses it.

The bars compounded give the portfolio's TWRR since its first day. A year's bar is the return of a period that starts on
31 December of the year before: a period that starts on 1 January opens on that day's close, and leaves its return out.
Both close the same way ([The Closing Day](request_flow.md#closing-day)). They differ in one case: a portfolio emptied on the
day of a sale, after the last quote, and funded again the year after. The bar knows the return of that day, the period does not.

### 🛤️ The Trajectory {: #trajectory }

Three analytics follow each asset through the period: on every *instant* it stands where its last
`window_days` calendar days put it. A fourth follows the portfolio. They are the layers of one picture, joined by subject
(`asset:<id>`) and date, so a page asks again only for the one that changed.

| Layer | Each point | Asked again when |
|---|---|---|
| `trajectory_positions` | `x` (annualized volatility), `y` (expected annual return), their standard errors `x_err` and `y_err`, `window_return` | the window changes |
| `trajectory_ratios` | `sharpe`, `sortino`, `capital_market_line_slope` | the rate changes |
| `trajectory_benchmark` | `beta`, `correlation`, `active_return`, `tracking_error`, `information_ratio` | the benchmark changes, together with the others |
| `trajectory_portfolio` | the portfolio's own point, with every measure above, and the weights that made it | the rate, or what is held, changes |

The calculation is in `risk/trajectory.py`; the plugins only lay out their layer.

- **The window** is `window_days`, from 91 to 1095. Without it, it is the period's own length
  between those limits, and the answer says which one it used.
- **The instants** are the first day of the period, the Fridays between, and the last day: at most
  160. A long period takes one Friday every `step_weeks` weeks, on a grid that does not depend on
  where the period starts.
- **The prices** are read from one window before the period, on the union calendar of the scope
  and the benchmark ([Source Map](source_map.md)). `calendar_id` is its fingerprint: two answers
  with the same one can be joined.
- **A missing point.** An asset has one when it has a price at the start of the window, no price of
  zero from there to its end, and 20 quotes of its own inside it. Otherwise the date is not among
  its `points`, and the positions say why in `absent`: `no_full_window`, `zero_price` or
  `too_few_observations`.
- **An undefined measure** is `null`. The warnings name the assets for which it is undefined on
  the last instant.
- **`x_err`** counts the days the asset itself was quoted, not the ones another asset added to the
  calendar.
- **The benchmark** is a subject with `role: "benchmark"` in the first two layers, unless the scope
  already holds it. It is never compared with itself.
- **The numbers** have six decimals, and the metadata describe the window of the last instant.

On the period's own window the last instant gives the numbers of `asset_set_risk_return` and
`asset_set_comparison`, when every asset has a price before the period.

#### The Portfolio's Own Track {: #trajectory-portfolio }

`trajectory_portfolio` measures the portfolio, a broker or a slice on its own daily returns
([`perimeter_returns()`](../../financial_math/returns.md#perimeter-returns)), never rebuilt from
the assets and today's weights: a purchase from cash moves the weights, not the point. The
calculation is in `risk/portfolio_track.py`.

**Every point is the historical measures of the period its window covers**: the same first day,
the same observation days, the same [closing day](request_flow.md#closing-day) and the same returns as
`historical_kpi` on that period. `beta` and the
other comparison measures are those of `comparison`: neither waits for the first price of every asset
([The Benchmark](request_flow.md#benchmark-from-the-beginning)).
Two cases differ:

- when the benchmark's own first price falls inside the window, the point has no comparison, while
  `comparison` starts from that price;
- in a window with months of cash alone, the point also reads the days on which an asset bought after
  the window was quoted. Its measures can differ slightly from the period's.

- **Its days are its own**: those on which something held was quoted (`observation_days()`), not
  the union calendar. `calendar_id` is still that of the assets, so that the layers can be joined.
- **Its window opens on the close of its first day**, as the portfolio's period does; an asset's
  opens on the eve. When that day starts from zero, its return counts.
- **Its points** exist from the first full window on. `appears_on` is that day, `first_day` the
  portfolio's first, `longest_window_days` the longest window it fills on the last instant.
- **The weights** are of the assets held at the end, under `subjects`. A date in neither `weights`
  nor `unvalued` is one on which the asset was not held. `cash_weights` and `sold_weights` (assets
  sold since) are the rest of the 100 %, `null` when there is nothing to take a share of.
- **A slice** names in `sliced_asset_ids` the assets its windows read, the ones sold since included;
  `slice_assets_not_held` is only for one never held in them.

Beyond the two reasons of an asset, a point may be missing (`absent`) for three more:

| Reason | What happened |
|---|---|
| `no_value` | the portfolio is worth nothing on that date |
| `unknown_value` | a day of the window has a value nobody knows: only in a slice |
| `total_loss` | a day of the window lost everything, and nothing compounds on zero |

A day that lost everything, or is not known, costs only the windows that hold it.

### 📉 The Drawdown Episode {: #drawdown-episode }

`drawdown_summary` (`RiskDrawdownOutput`) and `asset_set_drawdown` (one `RiskAssetSetDrawdownItem`
per asset) publish the same episode, built by `drawdown_episodes()` in
`backend/app/services/risk/metrics.py`: the current drawdown with its running peak and duration,
and the maximum drawdown with its dates, recovery status (`no_drawdown`, `recovered` or `open`),
duration and recovered fraction.

Two of its fields are the gain back to the peak, `-d / (1 + d)` for a drawdown `d` ≤ 0 (−20 %
needs +25 %, −50 % needs +100 %), from `required_recovery_return()` in
`backend/app/services/financial_math/returns.py` ([Financial Math Layer](../../financial_math/index.md)).
Both are `ge=0` and `null` for a total loss (a drawdown of −100 %):

- `remaining_to_peak_ratio` — from the **current** value to the running peak. Required but
  nullable; `0` when the current drawdown is within `ZERO_TOLERANCE` of zero.
- `maximum_drawdown_trough_to_peak_ratio` — from the **maximum** drawdown's trough to the peak
  before it, open or recovered alike: the depth of the fall, not its recovery. Optional (default
  `null`); `0` with `no_drawdown`, where the episode validator rejects a positive value.

A `null` ratio is an undefined value, not a failure ([Result Statuses](request_flow.md#statuses)).
The result also carries one `total_loss_no_recovery` warning (key
`risk.warnings.total_loss_no_recovery`, in the shared vocabulary:
[Warnings, Errors and Localization](api.md#localization)).

- It sets `degrades_result=False`: the drawdown is exact, so on its own it leaves the result `ok`.
- `asset_set_drawdown` emits one warning for the whole set,
  `risk.warnings.total_loss_no_recovery_assets`, listing the assets in `details.asset_ids`; the
  service turns them into the sentence's `count` and `names`.
- AI Export's drawdown sections carry the `null` and the warning instead of failing
  ([AI Export Composition](../../../architecture/patterns/ai_export_composition/risk_evidence.md#drawdown-risk-context)).

---

## 🔢 By Level {: #by-level }

The frontend asks the four questions of the Dashboard and Broker Detail as levels L1–L4, and the
lab on the Assets page as its own sections. On one asset, the Asset Detail asks L1 and L4 only:
one asset has nothing to diversify (no L2) and draws no benchmark level (no L3).

Which component renders which result is presentation and may move; the request side is the
contract: `buildBaseAnalytics()` in `frontend/src/lib/features/risk/riskAnalysisHelpers.ts` (the
base waves) and `LEVEL_ON_DEMAND_ANALYSES` in `riskPanelController.svelte.ts` (L3: `comparison`;
L4: `stress`, `replay`, `simulation`).

| Surface | Level | Analytics | How it is asked |
|---|---|---|---|
| Dashboard, Broker Detail (`portfolio`) | L1 *How much can it hurt?* | `historical_var` (1-day and 30-day instances), `drawdown_summary`, `historical_kpi` | Historical base wave |
| | *How does it move?* (the positive twins) | L1's own answers: the KPI's positive fields, the 30-day `historical_var`'s `best_horizon`, `drawdown_summary`'s largest rally and average drawdown; the daily instance's `gain_threshold` and `gain_bin_edge` colour L1's histogram | Nothing of its own: L1's historical base wave |
| | L2 *Am I as diversified as I think?* | `risk_contribution`, `correlation` | Current-composition and historical base waves |
| | L3 *Am I being paid for this risk?* | `historical_kpi` on the real history, `asset_risk_return` on it and on the current composition; `comparison` against the shared benchmark | Base waves; comparison on demand |
| | L4 *What if…?* | `stress` (historical replay and hypothetical shock), `simulation` | On demand |
| Assets, **Correlation** tab (`asset_set`) | Correlation | `correlation` | Historical base wave |
| | L1° *How much did each of these hurt?* | `asset_set_var` (1-day and 30-day), `asset_set_drawdown` | Historical base wave, never with the benchmark |
| | *How did each one move?* | `asset_set_kpi` under instance `base-historical-asset_set_kpi-move`; it also reads the 30-day `asset_set_var`'s `best_horizon` and `asset_set_drawdown`'s `largest_rally*` and `average_drawdown` fields | L1°'s historical base wave (same request), never with the benchmark |
| | L3° *What did each of these pay for its risk?* | `asset_set_kpi`, `asset_set_risk_return`, and `asset_set_comparison` when a benchmark is chosen | Historical base wave |
| | L4° *What if…?* | `stress`, historical replay only | On demand |
| Asset Detail (`asset`) | L1 *How much can it hurt?* | As on the Dashboard | Historical base wave |
| | *How does it move?* | As on the Dashboard | Nothing of its own |
| | L4 *What if…?* | `stress` (historical replay; hypothetical shock by sector or region, never by asset type), `simulation`; `rate_shock`, the rates scenario (`levels/l4/L4Rates.svelte`) | `stress` and `simulation` on demand; `rate_shock` in the current-composition base wave |
| None | — | `portfolio_optimization` | API only: no panel requests it |
