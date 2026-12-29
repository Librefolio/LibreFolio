# 🔄 Request Flow {: #request-flow }

From a panel's question to its results: the range bound, the steps of `RiskService.execute()`,
the result statuses.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    subgraph UI["🎨 Frontend"]
        Panel["Risk panel<br/>levels L1–L4 · lab sections"]
        Ctrl["riskPanelController<br/>base waves · on-demand runs"]
        Picker["BenchmarkSelect · lab picker"]
        Store["riskStore<br/>canonical key · cache · one flight per key"]
    end

    subgraph API["📡 /api/v1/risk"]
        Catalog["GET /catalog<br/>GET /scenario-catalog"]
        Query["POST /query"]
        EligApi["POST /eligibility"]
    end

    subgraph SVC["🐍 RiskService"]
        Preflight{"Registry · scope · mode · params"}
        ScopeIn["Scope inputs<br/>report · weights · slice"]
        Prep["One series preparation<br/>market holidays · joint calendar"]
        Replay["Replay window<br/>replay_coverage auto-exclusions"]
        Gate{"Observation gate<br/>min_observations"}
        Plugin["RiskAnalytic.execute()<br/>worker thread or spawn pool"]
        Result["RiskAnalyticResult<br/>ok · partial · unavailable · failed"]
    end

    Verdicts["analysis_eligibility()<br/>eligible · warning · ineligible"]

    Panel --> Ctrl --> Store
    Picker --> Store
    Store --> Catalog
    Store --> Query --> Preflight
    Store --> EligApi --> Verdicts
    Preflight -->|"refused"| Result
    Preflight --> ScopeIn --> Prep --> Gate
    Prep -.->|"stress · historical_replay"| Replay --> Gate
    Gate -->|"too few observations"| Result
    Gate --> Plugin --> Result
    Result --> Store
```

## 📏 The Range First {: #range-first }

The request's `date_range`, and a historical replay's `replay_range`, are walked day by day over
prices, so `bounded_range()` (`risk/scope.py`) bounds them before anything reads them.

- The range ends by `latest_range_end()` (tomorrow, `utils/datetime_utils.py`).
- It starts no earlier than `range_span_floor()` of that end (`utils/date_range_limits.py`),
  `RANGE_SPAN_LIMIT_DAYS` (100 years) before it: the span limit of the
  [price query](../../assets/architecture/price-query.md#price-query-range-ceiling).
- A start after that end moves to it; a range already within bounds is left as it is.

The price query bounds only the end, and backward-fills a range from its start: without this
bound, a price stored long ago would let a range starting just after it walk every day since.

`execute()` bounds the request's range on entry, so the prices, the report, the context and the
labels all read one range; nothing in the response echoes the request's own range. A replay
bounds its window itself ([Replay Coverage](data_quality.md#replay-coverage)).

## 🪜 The Steps of a Query

`RiskService.execute()` runs these steps for every `POST /query`:

1. **Pre-flight, per analytic.** Each requested `analytic_code` is looked up in the registry and
   checked against the plugin's `supported_scopes`, `supported_modes` and `params_model`. A miss is
   not an HTTP error: that item comes back `unavailable` with `analytic_not_found`,
   `incompatible_scope`, `incompatible_mode` or `invalid_parameters` (the Pydantic messages in
   `details.validation_errors`), and the other analytics still run.
2. **Scope inputs** (`load_scope_inputs()` in `risk/scope.py`). An `asset` or `asset_set` scope is
   just its ids, with no weights. A `portfolio` scope checks a requested `broker_ids` subset
   against the user's access rows (an inaccessible broker → **403**), then reads one
   `PortfolioService.get_report()` for the holdings, today's weights and the zero-return cash
   residual.
3. **A slice.** `asset_ids` narrows a portfolio to a *slice*: weights are renormalized to 100 % of
   the slice and no cash residual remains. Requested assets not held at the end of the range get no
   weight and a `slice_assets_not_held` warning; a slice that holds none of them → **404**.
   In historical mode `load_held_history()` also reads the slice's past, with the assets sold since.
4. **Composition errors.** An asset sold short on balance, one worth less than zero, a scope value that is not
   positive, or holdings worth more than the scope (negative cash) are recorded as a composition error. A short comes
   first, whatever else is wrong, and names its assets. An asset owned at one broker and short at another counts as their net. The weights
   keep their sign: a short's is below zero.
5. **Existence check.** A scope asset id that does not exist → **404**. A benchmark named by
   `comparison_asset_id` or `benchmark_asset_ids` that does not exist only makes its own analytic `invalid_parameters`.
6. **One preparation.** The market holiday table is awaited once. The prices of the scope assets
   **plus every comparison benchmark of the request** are read together as observed prices
   (`read_observed_prices()`, from the day before the start: two statements for the rows and one for the
   exchange rates, whatever the number of assets) and handed to
   `prepare_asset_series_set_from_readings()` (`prepare_asset_series_set()` only for an empty
   scope), which converts them to the target currency and aligns them on one joint calendar.
   A request that asks only for trajectory layers or `yearly_returns` skips this reading: they never use it.
7. **One set for all.** Every analytic reads that set, benchmark included, so their figures are
   commensurable. One exception, [the benchmark of a portfolio's real history](#benchmark-from-the-beginning).
8. **Execution context** (`build_execution_context()` in `risk/results.py`). A frozen, DB-free
   `RiskExecutionContext` carries the prepared set, the scope's *primary* series and its basis
   ([table below](#primary-series)), the observed annualization factor, coverage, data quality,
   exclusions, weights and cash weight.
9. **Per-analytic gates.** A current-composition portfolio analytic that needs valid weights
   (`asset_risk_return`, `risk_contribution`, `stress`, `comparison`, `historical_kpi`, `historical_var`,
   `simulation`) is refused when the composition is invalid: with `short_position_open` and `details.asset_ids` for a
   short, else with `data_unavailable`. The measures of the real history do not need them.
10. **Own windows.** A historical replay prepares its own window
    ([Replay Coverage](data_quality.md#replay-coverage)), and so does the simulation
    ([The Simulation Window](quant_workers.md#simulation-window)). The trajectory layers get a
    context of their own from `TrajectoryContexts` (`risk/trajectory.py`), one preparation for all
    the layers with the same window and assets; the portfolio's own layer also reads what was held,
    from one window before the period. `yearly_returns` gets its own from `yearly_context()`
    (`risk/yearly.py`), over the portfolio's whole life. Then the observation gate refuses with
    `insufficient_history` any analytic below its `min_observations`.
11. **Execution.** `await analytic.execute(params, context)`: `compute()` in a worker thread, or
    a job in a spawn worker pool ([Compute or Execute](plugin_contract.md#compute-or-execute)).
12. **Result assembly** (`success_result()` in `risk/results.py`). Context and plugin warnings are
    merged and deduplicated, data-quality warnings are added, the status is chosen and the
    metadata built.
13. **Names and banner.** The service names the assets every warning mentions
    (`with_warning_asset_names()`) and, for an `asset_set` scope, builds the lab's data-quality
    banner issues (`with_asset_set_quality_issues()` in `risk/data_quality.py`).

### 📈 The Primary Series {: #primary-series }

| Scope · mode | Primary series in the context | `return_basis` |
|---|---|---|
| `portfolio` · `historical` | The TWRR of what was held day by day — the whole portfolio, its brokers or a slice — kept on the days some held asset has a quote of its own and chain-linked across the days dropped | `twrr` |
| `portfolio` · `current_composition` | Today's weights replayed buy-and-hold over the assets' returns | `current_composition_backtest` |
| `asset` | The asset's own returns | `price_only` |
| `asset_set` | None: a selection has no weights, so there is no whole; analytics read each prepared series | `price_only` |

The TWRR comes from `perimeter_returns()` ([The Series of a Perimeter](../../financial_math/returns.md#perimeter-returns)).
A held asset the preparation leaves out (no exchange rate, a price of zero) is still part of it: its
quote days are read apart, by `quote_days()`, as those of an asset sold since. For a slice:

- An asset sold during the range is part of the series until its sale. Each result names the assets it
  read in `sliced_asset_ids` and `scope_reference`: with the sold ones for a reader of the series, today's
  holdings for `correlation` and `portfolio_optimization`.
- `slice_assets_not_held` follows the same line: a reader of the series gets it only for an asset never
  held in the range.
- A day on which the slice's value is not known makes the series undefined, as it does for the whole portfolio
  ([when a day is not known](../../financial_math/returns.md#unknown-days)): its readers answer
  `undefined_metric`, with the day in `details.first_unknown_day`.
- The data-quality report is still the whole portfolio's: an old price on an asset outside the slice
  makes the slice's figures `partial`.

Each analytic declares the series it reads in `series_inputs`: `PRIMARY` (`historical_kpi`,
`historical_var`, `drawdown_summary`), `PRIMARY_AND_BENCHMARK` (`comparison`) or the default
`SCOPE_ASSETS`. `series_inputs_of()`, in `risk/plan.py`, is what the runtime asks: it reads `asset_risk_return` as
`PRIMARY` on a portfolio in historical mode, where it publishes the whole alone. On the TWRR basis the first two lose nothing when a holding has no series of its
own (the TWRR already values every holding). So they do not inherit the scope's exclusions, and
their data-quality report is the one of the series they actually consumed.

### 🔚 The Closing Day {: #closing-day }

A portfolio's returns are read on its observation days, those on which something it held was quoted. What moves the value on
another day (a sale, interest, a fee, an exchange rate) is told by the next observation. After the last one there is none, so
`closing_move()`, in `risk/level_chain.py`, adds a day: **the last one on which the value moved**, up to the end.

- It adds one day at most, and only at the end. When nothing moved, it adds nothing.
- One function serves the measures of a period, each window of the trajectory and each year of the returns by year. The returns
  therefore compound to the Dashboard's TWRR.
- In a comparison it is one of the days [the benchmark stands at its last price](#benchmark-last-price).

!!! example "A sale after the last quote"

    A bond is quoted for the last time on 4 November and sold on the 9th, at another price; the cash stays to the end of the
    year. The last return is dated 9 November. The weeks of still cash after it add no observation.

!!! info "Another move takes the day with it"

    One cent of interest on 15 December makes that the closing day: the return hardly changes, but it now spans the months
    before it too, and the annualized measures with it.

### 🏁 The Benchmark of a Portfolio's Real History {: #benchmark-from-the-beginning }

The joint calendar starts on the first day every asset has a price. The TWRR does not wait for it, so
`comparison` reads its benchmark on the days before that one too.

Example: a period from 1 January to 30 June, and an ETF first quoted on 1 March. The comparison is
measured from 1 January; `items`, one row per holding, from 1 March.

- `series_from_the_beginning()` (`market_series.py`) values the benchmark on every day some asset of
  the set is quoted, as the trajectory does. From the joint calendar on, the series is the set's own.
- Only the benchmark is read again, and only when the joint calendar starts inside the period. The
  report of those days is merged with the set's.
- A holding with fewer pairs than `min_observations` has no row.
- Every other scope and mode keeps the joint calendar, where the primary series lives too.

#### Its Last Price, on the Portfolio's Days {: #benchmark-last-price }

The portfolio is read on the days something it held **that day** was quoted. The benchmark's prepared series has a value on
the days it is quoted, or an asset held **at the end** of the period is. So on a day quoted only by an asset sold since, one
side has a value and the other has none.

There the benchmark stands at its last price, with the exchange rate of the day (`risk/benchmark_days.py`):

| Day | How old the price may be |
|---|---|
| The one the portfolio's returns start from | any age |
| Every observation day (`observation_days()`): above all, a day something held that day was quoted | any age, as beside an asset still held |
| The first day the value moved, when it is no observation day and it comes before every shared day | any age |
| The last day the value moved, when it is no observation day and it comes after every shared day | at most 7 days |

- **A sale changes nothing before it.** Beta, correlation and the information ratio of the earlier months are the same,
  whether the asset is sold on the last day or kept.
- The portfolio's return inside the comparison is the Dashboard's TWRR. The exception is a last move after a benchmark's
  price went stale: the comparison ends before it.
- The last two rows matter to a portfolio of cash alone, whose returns are read on every calendar day: a value on each would
  add weekends on which neither side moved.
- A benchmark first quoted inside the period enters from its first price.
- The service reads these prices once per benchmark (`last_prices_on()`, in `risk/scope.py`), and the trajectory does the same
  for its windows. `items` keeps the joint calendar.

!!! example "Sold on a Saturday"

    A crypto-asset is sold on Saturday and the period ends on Sunday. The benchmark, an index, is last quoted on Friday: it
    stands at that price on the Saturday, and the comparison tells what the sale made.

### 🚦 The Observation Gate {: #observation-gate }

`available_observations()`, in `risk/results.py`, decides what is counted against `min_observations`:

- `correlation` is gated only on a scope with no usable series, which counts zero observations.
  With a series, the plugin applies its own floor (`min_observations`, which marks the cells
  `insufficient`) and judges the common calendar's coverage against `min_coverage` (the
  `low_pair_coverage` warning: every pair lives on that one calendar);
- `rate_shock` is not gated: it reads no return series;
- the `trajectory_*` analytics are not gated here: the floor holds for each window
  ([The Trajectory](plugin_contract.md#trajectory));
- `yearly_returns` is not gated here: one return is enough for a bar
  ([The Returns by Year](plugin_contract.md#yearly-returns));
- `risk_contribution`, `portfolio_optimization` and the five `asset_set_*` analytics count the
  prepared set's observations. On a scope with no usable series, `risk_contribution` counts zero:
  the set may still hold the series of a benchmark in the same request;
- `stress` is not gated for a hypothetical shock, and counts the replay window's observations for
  a historical replay;
- every other analytic counts the primary series.

---

## 📊 Result Statuses {: #statuses }

Every item of `RiskQueryResponse.items` is one `RiskAnalyticResult`, in request order.

| Status | When | Payload |
|---|---|---|
| `ok` | The analytic computed and nothing degraded it. | `output`, `metadata`, `data_quality`, `warnings` |
| `partial` | It computed, but a warning has `degrades_result: true`, an asset was excluded (by the scope or by the plugin), or the data-quality status is not `ok`. | Same as `ok` |
| `unavailable` | It was refused with a **declared** code: a pre-flight or service gate, or the plugin raised `RiskUnavailableError`. | `error`, usually `metadata` and `data_quality`; never `output` |
| `failed` | The plugin raised an exception it did not declare. | `error.code = execution_failed`, a generic message, `details.error_type` only |

The `RiskAnalyticResult` validator enforces the pairing: a successful status requires `output`,
`metadata` and `data_quality` and forbids `error`; the other two require `error` and forbid
`output`.

!!! note "Undefined is a value, not a failure"

    A metric that is genuinely undefined for well-formed data is never raised. A Sharpe ratio over
    a series with zero volatility comes back as `None` with a `sharpe_undefined` warning
    (`historical_kpi`). A correlation cell over a flat series is marked
    `RiskValueStatus.UNDEFINED` (`correlation`). The rest of the result stays usable.

    The gain that would recover a total loss is `None` too, with a warning that does not degrade
    the result ([The Drawdown Episode](plugin_contract.md#drawdown-episode)).

    The generic `except Exception` branch of `RiskService.execute()` exists for bugs. It logs the
    exception with `logger.exception` (analytic code and error type) and answers `failed` /
    `execution_failed`. It does **not** put `str(exc)` on the wire: the detail belongs in the log,
    and only the code reaches the client.

    `undefined_metric` is in the enum for a plugin that declares it through
    `RiskUnavailableError`; no shipped analytic raises it.

### 🧾 Error Codes

| `error.code` | Typical origin |
|---|---|
| `analytic_not_found`, `incompatible_scope`, `incompatible_mode` | Pre-flight: an unknown code, or a scope or mode the plugin does not declare. |
| `invalid_parameters` | `params_model` rejects the parameters; a benchmark or replay proxy that does not exist; replay options naming assets outside the scope; a bootstrap block longer than the history. |
| `insufficient_history` | The observation gate, or a plugin (for example an optimization with fewer than two usable assets). |
| `data_unavailable` | No usable series, or an invalid current composition. |
| `short_position_open` | An analytic on today's weights, with an asset sold short: `details.asset_ids` names each one. |
| `invalid_covariance` | The GBM simulation worker rejected the estimated covariance. |
| `resource_limit` | A size limit of `simulation` or `portfolio_optimization`, or the scope's price budget: see [Budgets](quant_workers.md#budgets). |
| `worker_busy`, `execution_timeout` | The spawn pool and its queue are full; the job exceeded the pool's timeout. |
| `optimization_infeasible` | Riskfolio-Lib found no feasible portfolio. |
| `execution_failed` | Status `failed` for an undeclared exception. `simulation` and `portfolio_optimization` also return it, as `unavailable`, when the worker's handler raised an unexpected exception type. |

### 🌐 HTTP Statuses

The HTTP status is reserved for what concerns the whole request:

| HTTP | When |
|---|---|
| 401 | No authenticated user: every route depends on `get_current_user`. |
| 403 | `POST /query`: the requested `broker_ids` include a broker the user cannot access. |
| 404 | `POST /query`: a scope asset id does not exist, or a slice holds none of its assets. |
| 422 | Request validation, before the service runs: an unknown scope `kind`, duplicate `instance_id`s, a `composition_policy` inconsistent with `mode`, … |
| 503 | `GET /scenario-catalog` before the catalogue is loaded. |
