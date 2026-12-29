# ⚙️ The Portfolio Engine {: #portfolio-package }

`PortfolioCalculationEngine` (`portfolio/engine.py`) replays a scope's transactions into one portfolio state per day:
NAV, capital, P&L, per-broker contributions. Its cost side is in [WAC & Cost Basis](../transactions/wac/callers.md#portfolio-engine),
its valuation in [Price Resolver](../transactions/price_resolver.md), and its model in the theory page
[Portfolio Engine — Mathematical Model](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/index.md).

```mermaid
flowchart LR
    Call["calculate()"] --> Scope["1–2. currency, scope,<br/>transactions"]
    Scope --> Cache{"3. blob cache<br/>hit?"}
    Cache -- yes --> Result["PortfolioCalculationResult"]
    Cache -- no --> Load["4–5. prices, rates,<br/>costs, cash"]
    Load --> Build["6. DailyStateBuilder<br/>worker thread"]
    Build --> Result
    Result --> Views["DerivedViewsBuilder<br/>period · data_quality"]
```

---

## 🔁 One Call of the Engine {: #one-call }

One call of `calculate()`:

1. **Currency and scope.** It resolves the target currency (by default `get_effective_base_currency()`) and the broker
   scope, each broker at the share `native_cash.broker_shares()` gives it: its `effective_share()`, or the whole
   broker with `apply_ownership_share=False` ([the whole broker](#whole-broker)).
2. **Transactions.** It loads the scope's transactions and their split links (`load_split_links()`, `splits.py`), and
   classifies them (`ScopeAwareTransactionClassifier`, `classifier.py`). It fixes the range of daily states (below).
3. **Cache.** It returns the cached `PortfolioCalculationResult` when the `portfolio_blob` cache holds one for the same
   key — scope, currency, options, data fingerprints and the day of `position_states_start` — that starts on or before
   the requested start and ends on the requested end date.
4. **Inputs.** It loads the prices, `quote_base_quantity`, currencies, types and classifications of the held assets,
   and preloads the FX rates in one `unit_rate_steps()` call (`_preload_fx_rates()`: each currency's windows of days,
   read as steps; the map answers on the asked days only). The prices load [from each asset's anchor](#price-anchor).
5. **Costs and cash.** It computes the average cost of every position (`compute_average_costs()` over
   `build_cost_positions()`), one `AssetPriceSeries` per held asset (`build_asset_price_series()`) and the native cash
   (`compute_native_cash()`).
6. **Replay.** It runs `DailyStateBuilder` (`daily_state.py`) in a worker thread, [off the event loop](#off-the-event-loop),
   and stores its result in the cache.

**The range of daily states.**

- It starts no earlier than the first transaction and ends no later than `latest_range_end()` (tomorrow,
  `utils/datetime_utils.py`): the replay walks the range, and an end far in the future would hold the instance.
- It has no date floor at the start: `actual_from` is `max(date_from, first_tx_date)`
  ([No Date Floor](recomputed_days.md#no-date-floor)).
- A range that ends before the first transaction gives an empty result.

**An unusable split ratio.** A split whose stored ratio fails `is_valid_split_ratio()` (missing, not finite, or not
above 0) counts as missing, never an exception. Its linked rows stay in `split_linked_tx_ids`, the split's rescale with
their cost kept. Only the ratio is dropped: the event adds no `SplitRecord` to `split_history`, and goes once into
`PortfolioCalculationResult.invalid_split_events` (`InvalidSplitEvent`, sorted by event id). The data-quality report
turns it into `INVALID_SPLIT_RATIO`.

**Two outputs of the run.**

- `position_states_start` holds the positions at the end of `calculate(period_start=…)`, or of `date_from` when it is
  not named. The app does not ask it any more ([one run per page](#one-run-per-page)): the tests compare the position
  frames with it.
- `internal_asset_transfers` lists each linked TRANSFER of a security between two brokers of the scope, with its value
  on arrival and the cost the sender moved: the Performance table's transfer split (`contributions.py`).

### ⚓ The Price Anchor {: #price-anchor }

`_load_price_rows()` reads an asset's prices from its anchor up to the end of
the range: the last close on or before the day before the asset's first movement, in the scope or on the outside leg of
a transfer. No reading of the replay is older. An asset is valued from its first movement on, and the oldest reading is
the day before a position's day (the one-day change of the summary). A row without a close is no observation, so the
anchor is the close behind it. An asset with no close before that day loads from that day.

- One query per `OR_TERMS_PER_QUERY` assets, each with its anchor as a scalar subquery on the `(asset_id, date)` index,
  plain columns (open, high and low only with the candles).
- The cache fingerprint of the prices still reads every row (`compute_price_fingerprint()`): an edit to an old price
  is a new key.
- The price API (`assets/price_query.py`: charts, exports, «MAX») reads its own rows and keeps the whole history.
- `AssetMarks` answers an asset's price from the day before its first movement: an earlier day may have none, and no
  position is held then.
- The anchor's row makes no day dirty: an asset's quotes count from its first movement on
  ([Dirty Days](recomputed_days.md#dirty-days)).

!!! example "An asset bought years after its first quote"

    An ETF is quoted every working day from 2015, and the user buys it on 5 March 2024. The engine reads its rows from
    4 March 2024, the anchor, whatever period the page asks: the nine years of quotes before the purchase are never read.

### 🪟 Views over a Window {: #views-window }

Callers derive their views from the result with `DerivedViewsBuilder` (`derived_views.py`), and the data-quality
report with `build_data_quality_report()` (`data_quality.py`).

The daily states always start at t=0, so one cached result serves every window; the views take the window and build
only its days, found by bisection on the states' dates.

| View | Window |
|---|---|
| `build_history()`, `build_broker_pnl_history()`, `build_pnl_candles()` | `[date_from, date_to]` |
| `build_acquisition_funding()` | `(date_from, date_to]`: a flow series, so a BUY dated `date_from` belongs to the period before |
| `build_performance_inputs(date_from)` | only what `rebase_to_period()` keeps: the snapshots from the period's opening state on, and the flows after it |

The rebased period is the same as from the whole history. On a history of tens of thousands of days, the views of a
one-year report do not pay for the days before it (the engine's daily states still do); the numbers are identical.

---

## 🧵 Off the Event Loop {: #off-the-event-loop }

`DailyStateBuilder.build()` is pure CPU, and a wide range makes it long: on the event loop, one user's wide report would
hold every other request until it ended. `calculate()` hands it to a worker thread instead:

```python
await loop.run_in_executor(_engine_executor(), contextvars.copy_context().run, builder.build)
```

**A dedicated executor.** `_engine_executor()` gives the module's
`ThreadPoolExecutor(max_workers=2, thread_name_prefix="portfolio-engine")`, created on first use, not the default
executor every `asyncio.to_thread()` call of the backend shares.

- Its two workers bound how many replays run at once; a third waits in its queue.
- The GIL still runs one replay at a time, but the loop gets its turn in between: the interpreter switches threads
  every 5 ms (`sys.getswitchinterval()`, which the backend leaves at its default).
- The shutdown step `portfolio-engine` (`app_lifespan.SHUTDOWN_STEPS`, after `quant-pools`) calls
  `shutdown_engine_executor()`: a queued replay is cancelled, nothing is waited for, and a later start in the same
  process makes a new executor.

**The copied context.** Unlike `asyncio.to_thread()`, `run_in_executor()` does not copy the context variables:
`copy_context().run` runs the replay in a copy of the request's context. That copy carries the secrets
`secrets_in_flight()` masks in log lines, and the `decimal` context, so the replay computes with the precision and
rounding of the request that started it. No code binds a structlog context (`merge_contextvars` in
`logging_config.py` merges nothing); one bound later reaches the replay too.

**What crosses the thread.**

- The maps the earlier steps built, and the column attributes of the `Transaction` rows: `id`, `date`, `type`,
  `broker_id`, `asset_id`, `quantity`, `amount`, `currency`, `cost_basis_currency`, `cost_basis_override`.
- No relationship: `related_transaction` loads lazily, and the builder never touches it.
- No reload: `Transaction` defers no column, and the builder reads only rows that `calculate()`'s own queries loaded,
  which never commits, rolls back or expires.
- No session: every query of `calculate()` runs before the await, and no caller runs another task on the engine's
  session meanwhile. The replay's modules hold only constants and a logger; the `portfolio_blob` cache is written on
  the loop, after the await.

**Cancellation.** A thread cannot be cancelled. A request cancelled while its replay runs (its client gone) lets the
replay end and drops the result: the cache write comes after the await. A replay still queued is cancelled before it
starts. The range bounds above bound the work.

!!! warning "A new builder input must be loaded data"

    Give the builder a column already read, or a value an earlier step computed — never a lazy relationship or an
    expired attribute. The worker thread would try to load it outside the event loop, and the replay would fail with
    `MissingGreenlet`.

`test_engine_off_the_loop.py` (`test_financial/test_portfolio_engine/`) pins the worker thread, the loop running
meanwhile, the parity with a replay on the loop, the copied context, and a guard that fails on any lazy load during
the replay.

---

## 🚦 One Build per Key {: #single-flight }

Two identical requests can miss the cache together: the same user in two tabs, a refresh during a cold build, the PAC
planner's allocation source beside the report. `calculate()` keeps the builds in flight in `_IN_FLIGHT`, by blob key
and exact range (`(blob_key, actual_from, actual_to)`), so they pay the reads and a worker once.

- **The first request builds** (`_compute_uncached()`: steps 4–6 above), stores the result in the cache and hands it to
  the requests that arrived meanwhile, which `await asyncio.shield()` it. They get the same object, as a cache hit
  does, read-only.
- **A failed build** gives every waiting request the same error at once: the same data fails the same way, and
  retrying one request after another would make the k-th wait k builds.
- **A cancelled build.** If the building request is cancelled, the `finally` settles the entry with `_LeaderGone`
  **before** it removes it, so no request waits on a build nobody will finish. The first waiting request to resume
  builds for itself; the others wait for it.
- **A cancelled waiter** leaves the build alone (`shield`). Other keys or ranges never wait for each other.

The cache also answers a request whose start is later than a stored blob's, but a flight does not: an identical
request with a later start builds on its own. The map is per process, like the cache.

A full cache refuses most newcomers, but the last one stays until another arrives: the next request for it still finds
it. When another portfolio is asked in between, the result is built again: time spent, never another number.

---

## 📄 One Run per Page {: #one-run-per-page }

The Portfolio page asks the report (with the Performance table) and the positions chart. Their requests share one blob
key, so the page builds the engine once. The key has no start of the period: another period up to the same day reads
the same run.

`PortfolioService._engine_run()` (`services/portfolio/data_access.py`) is the one engine call of `get_report()`,
`get_positions_contribution()`, `get_positions_series()`, `get_acquisition_funding_history()` and `get_allocation()`
(the «Allocazione» tab, `POST /portfolio/allocation`: a change of its filters replays nothing). The risk of a portfolio
reads it too (`risk/scope.py`, `risk/portfolio_track.py`), so an AI export that asks the report and the drawdown
builds the engine once.

- It runs always from t=0, with `include_positions` and `include_acquisition_funding`. The first request builds; the others read
  the cache or wait on the [flight](#single-flight).
- Each caller still serializes only what its query asks: a report without `include_acquisition_funding` has no funding
  series. The extra outputs cost little, pure bookkeeping during the same replay.
- The candles stay a flag of their own (`include_candles`), so their OHLC work stays off the ordinary reports.
- The Performance table needs the positions at the start of its period: `held_spans.positions_held_on(result, day)`
  reads them from the position frames, for any day of the run.

### 📖 One Set of Reads {: #one-set-of-reads }

The report, the engine it runs and each of its sections need the same rows. `PortfolioReads`
(`portfolio/scope_reads.py`) reads them once for one request:

| Method | What it keeps | By |
|---|---|---|
| `rights()` | the user's broker rights | user |
| `movements()` | every transaction, by date then id | broker |
| `price_print()`, `fx_print()`, `profile_print()` | the fingerprints of the two cache keys | everything they depend on: assets or brokers, currency, last day, voices |
| `yield_on_cost_print()` | the fingerprint of Yield on Cost, which follows a holding on every broker | user, assets, last day |

- **It holds reads, never results.** A result depends on the period too: two periods share the rows, and each report
  names its own data-quality issues.
- **It lives as long as one request.** An AI export makes one with its `BuildContext` (`portfolio_reads`) and gives it
  to every `PortfolioService` and `RiskService`: the report and each risk question, whatever its period, read the same
  rows.
- **Without the caller's, a call makes its own.** A public method of `PortfolioService` carries `@one_set_of_reads`
  (`services/portfolio/data_access.py`), and `RiskService.execute()` does the same: those reads end with the call. So a
  transaction written, or a broker taken away from the user, counts from the next call.
- **It hands out new lists.** A caller may sort or cut its list, and the next one still gets every row.
- The price rows stay out: only a run that is built needs them.

!!! warning "A new public method of the service"

    Put `@one_set_of_reads` on it, and take the user's rights and the movements from `_get_user_broker_access()` and
    `_get_transactions()`, never from a query of its own.

---

## 🏦 The Whole Broker {: #whole-broker }

The ownership scaling is one function, `native_cash.broker_shares(accesses, *, apply_ownership_share=True)`. By broker
id it gives `effective_share(role, share)` — an `OWNER` counts its `share_percentage` (None = the whole broker), an
`EDITOR` or `VIEWER` the whole broker — or 1 for every broker when `apply_ownership_share` is False.

**In the engine.** `calculate(apply_ownership_share=…)` (default True) puts the flag in the blob-cache key, so the two
views never answer for each other, and leaves the shares it counted in `PortfolioCalculationResult.broker_shares`.
`get_summary()` and `get_positions_contribution()` read their lot quantities at those shares, so their figures follow
the run. `_engine_run()` passes the flag on: False is a run of its own, under its own key.

**In the API.** These requests take it, all defaulting to True, so a caller that does not send it keeps the owner's
share:

| Request | Field |
|---|---|
| `POST /api/v1/portfolio/report` | `PortfolioReportQuery.apply_ownership_share`, also in the report's L2 cache key |
| `POST /api/v1/portfolio/positions-series` | `PositionsSeriesQuery.apply_ownership_share` |
| `POST /api/v1/portfolio/allocation` | `PortfolioAllocationQuery.apply_ownership_share` |
| risk queries | `PortfolioRiskScope.apply_ownership_share`, passed by `risk/scope.py` to the report |

False is for the broker page, which shows the broker's whole amounts, as an editor sees them; the Dashboard keeps the
owner's share.

!!! example "A broker owned at 30 %"

    A broker worth 10 000 € owned at 30 % is 3 000 € by default and 10 000 € with False; owned at 0 %, 0 € and
    10 000 €. TWRR, MWRR, simple ROI, weights and period percentages are the same either way: every flow and every
    value is multiplied by the same constant, so only the amounts change
    ([Portfolio Aggregation](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/portfolio-aggregation.md#5-portfolio-aggregation)).

- With False every broker counts 1, so no pair links brokers owned at different shares and the run reports no
  `TRANSFER_SHARE_MISMATCH`.
- The lots analysis has no flag: it already counts whole amounts.
- The risk of a broker follows its page: with False the scope value and the asset values the analytics read (the
  stress impacts among them) are the whole broker's, and an owner at 0 % still gets a risk.

Tests: `test_broker_shares.py` (`test_financial_math/`) and `test_ownership_share_option.py` (`test_financial/`).
