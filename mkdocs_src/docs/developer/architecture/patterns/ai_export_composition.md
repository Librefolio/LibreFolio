# 🧩 AI Export Composition and Prompt

AI Export composes small factual units instead of routing tasks through monolithic
profiles or domain assemblers.

The profile/assembler implementation was retired before the first Public
Catalog V1 release.
`runtime_service.py`, `Composer`, `BuildContext`, and the component/dataset/
analysis registries are the only executable snapshot pipeline.

## 🧱 ComponentSpec

A `ComponentSpec` is the smallest declarative runtime unit. It defines:

- stable `component_id` and implementation `version`;
- independent `schema_id` and `schema_version`;
- applicable domain;
- strict Pydantic `output_model`;
- sync or async builder;
- required component dependencies;
- period behavior and optional temporal aggregator metadata.

The version is the implementation's: it moves when the builder or payload changes (a
field added or made nullable, a flag computed differently), not when new values reach
an unchanged builder, and at most once (+1) per release. A bump updates together the
`ComponentSpec`, its frozen placeholder in `components/catalog.py` (checked at import)
and [`COMPACT_COMPONENT_VERSIONS`](#snapshot-data-tables), or the component silently
falls back to YAML (devWiki: `decisions/ai-export-version-bump-once-per-release`).

Dependencies are always required for the dependent component itself. Whether a
top-level failure is fatal depends on whether the dataset requested that component
as required or optional.

```mermaid
flowchart LR
    R["Raw sources and engines"] --> A["Resource cache"]
    A --> C1["Component A"]
    A --> C2["Component B"]
    C1 --> C3["Dependent component C"]
    C2 --> C3
    C3 --> E["Validated SectionEnvelope"]
```

Every envelope carries `component_id`, component version, schema identity/version,
and a JSON-safe payload.

## ♻️ BuildContext and Resource Memoization

One `BuildContext` exists per snapshot request. It owns two separate caches:

1. **Component cache** — each component builds at most once, including shared
   dependencies.
2. **Typed resource cache** — raw reports, price/rate series, lots, and signal
   bundles are shared by builders but never serialized as sections.

Successes and failures are memoized. DB-backed resources use one request-scoped,
re-entrant-per-task lock because all builders share one `AsyncSession`.

The context also records price sampling, per-indicator sampling, event-selection
usage, and internal optional-component diagnostics.

## 📚 DatasetSpec, Visibility, and Public Composition

A `DatasetSpec` declares:

- domain, stable identity, version, i18n keys, icon, and applicable pages;
- required and optional component IDs;
- exact `section_order`;
- technical prerequisites and period semantics;
- supported detail levels.
- direct-selection visibility (`public` or `internal`, default internal).

The runtime registry contains 42 datasets. The public catalog exposes only:

| Domain    | General                          | Detailed                  |
| --------- | -------------------------------- | ------------------------- |
| Portfolio | `portfolio.overview_and_history` | `portfolio.asset_history` |
| Broker    | `broker.overview_and_history`    | `broker.asset_history`    |
| Asset     | `asset.position_and_history`     | `asset.market_history`    |
| FX        | `fx.market_and_exposure`         | `fx.market_history`       |

Legacy granular datasets, including `*.all_data`, remain internal composition
blocks. The catalog filters them out and direct requests using their IDs fail
closed as unsupported selections.

The four `*.all_data` datasets remain computed internal unions. They are not
special builders.
The union:

- deduplicates by component ID;
- keeps a component required if any source dataset requires it;
- keeps it optional only when every source treats it as optional;
- uses canonical component-registry order.

Focused semantic datasets such as `portfolio.asset_comparison` and
`fx.market_context` are internal projections. They remain excluded from
`*.all_data` to avoid exporting both the complete series and a duplicate summary.

Every dataset of the broker domain, public or internal, requires `broker.provenance` as its last section: it carries
the user's role, the owner's stake and the amounts basis (`whole_broker`), so any export of a broker states them. The
composer keeps one copy when several datasets of one request ask for it.

Two fields state which amounts a number is, so the AI does not apply a share twice:

- `ownership.amounts_basis` of `broker.provenance` is always `whole_broker`: the export of a broker gives the broker's
  full amounts, as the broker page does, whatever the role. An owner's own part is one multiplication away
  (`owner_stake_ratio`); an editor or a viewer has no stake to apply.
- `amounts_basis` of the `broker.concentration_comparison` (inside `broker.concentration_evidence`) is always
  `owned_brokers_whole` (v3, 78 L10b): the portfolio side is the brokers the user owns, and both sides count each
  broker whole. It is not the Dashboard's portfolio, where an owner's share reduces each broker. On a broker the user
  does not own the comparison is unavailable, `reason_code` `broker_not_owned`: that broker is no part of the user's
  portfolio.

Each `*.all_data` union is composed only from its domain's canonical complete
datasets:

| all_data             | Source datasets                                        | Derived contexts excluded                                                                                         |
| -------------------- | ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| `portfolio.all_data` | `overview`, `performance_flows`, `technical`, `fifo`   | `technical_summary`, `asset_snapshot`, `asset_comparison`, `drawdown_context`, `income_evidence`                  |
| `broker.all_data`    | `overview`, `performance_flows`, `technical`, `fifo`   | `technical_summary`, `asset_comparison`, `drawdown_context`, `concentration_evidence`, `cost_efficiency_evidence` |
| `asset.all_data`     | `overview`, `position_performance`, `market_technical` | `position_context`, `drawdown_context`                                                                            |
| `fx.all_data`        | `overview`, `market_technical`, `direct_exposure`      | `market_context`, `conversion_timing_context`                                                                     |

Derived context and task-specific evidence datasets stay opt-in: they are
projections or targeted evidence for one analysis, so bundling them into
`all_data` would duplicate facts the complete series already carries.

## 🎯 Focused Technical Projections

Semantic Composition V2 adds backend-owned projection components:

- technical entity and Signal coverage;
- small uniform per-asset market snapshots;
- broader multi-asset comparison rows;
- aggregate breadth summaries;
- restricted structural-event contexts;
- focused Asset-position and FX-market contexts;
- peak-relative drawdown context delegated to the Risk engine;
- compact per-Asset observed-price Drawdown comparison for PAC Planning;
- task-specific evidence: dated income, broker concentration, broker
  cost/turnover, and non-predictive FX conversion timing.

**Daily return volatility, one definition (78 L6).** The market rows of the Portfolio and Broker overviews
(`portfolio.asset_market_context`, `broker.asset_market_context`, v2) carry each asset's `daily_return_volatility_ratio`,
and so does the FX summary (`fx.market_summary`, v2). Every row computes it the same way, in `technical_shared.py`
(`daily_return_volatility`): the simple returns between consecutive observed values of the period
(`financial_math.returns.price_return`; no carried-forward day), and their sample standard deviation
(`risk.metrics.sample_standard_deviation`, ddof = 1, the Risk engine's). It is a daily figure, `None` under two
returns; it gives a volatility to a close-only asset, which NATR (it needs highs and lows) cannot. Until v1 the FX
summary and `fx.timing_context` (v2, 78 L6 S2b: the same pair and period now give one figure) used a population
deviation, as `fx.returns_volatility` did for each bucket until v1 (v2: the sample one, 78 L6 S2b). The factor is
√(n/(n−1)) for n returns, so small buckets move most: two returns +41%, five +12%.

**Cash per broker (78 L6).** `portfolio.allocations_cash` (v3) lists `cash_by_broker`: each broker's cash in the
report currency and its native balances, taken from the report's own `summary.by_broker` (the Dashboard's broker cards),
never recomputed. The rows add up to `cash_total`, an owner's share applied as everywhere in the portfolio.
`cash_by_broker_basis` names that basis (`user_ownership_share`), because «Export Data» has no domain notes: for a
co-owned broker the figure is the user's part, while the PAC allocator's «From your Brokers» shows the whole account.
`cash_in_transit` is the cash sent between brokers that has not arrived on the as-of day, read from the engine's step of
the report history (`series_steps.value_at`), not derived by difference: it is in no broker's row nor in `cash_total`,
and the Liquidity slice of `by_type` is `cash_total` plus it. The history omits a zero amount, so the component writes
an explicit zero; it is null only when the history has no step on that day.

**Market rows declare what they report (78 L6 S2).** The four market-context components each have their own row in
`technical_context.py`: `TechnicalMarketContextRow` for the Portfolio and Broker overviews (with each asset's
`portfolio_weight_ratio` and NATR), `AssetPositionMarketContextRow` (`asset.position_market_context`, v2: EMA 20, NATR,
ATR and the Bollinger bands) and `FxMarketContextRow` (`fx.market_summary`: EMA 20, PPO and ROC; no NATR, since a rate
has no highs and lows), all on `MarketContextRowBase`.
`_market_context_row` takes the row's class and fills only the columns it declares. A column a component does not report
is therefore not in its payload, so the renderer never names it on `omitted_null_columns` («explicitly unavailable»),
even when its signal is computed for the breadth or the events and the coverage table lists it as `ok`;
a declared column that cannot be computed (an EMA 200 on a short history) stays `null` and is still named. Every row
prints its columns in one order, `MARKET_CONTEXT_COLUMN_ORDER`. The asset's row also carries the daily return
volatility, on the definition above.

Projection builders read the same request-scoped price/rate/Signal resources as
the complete components. They do not filter rendered payloads and do not repeat
I/O or Signal calculation. Signal/output allowlists, limited-history depth, and
event policies are declared in backend code and tested deterministically.

Complete technical datasets still contain every existing Signal, history row,
period summary, latest value, and selected full-policy event.

### 🔢 Universe Coverage Counts

Multi-asset technical coverage distinguishes raw period legs from the eligible
held universe so breadth counts are never overstated:

| Count                            | Meaning                                                                                                          | Unit   |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------ |
| `period_position_leg_count`      | Period `(broker_id, asset_id)` contribution legs before eligibility, including legs fully sold inside the period | legs   |
| `period_contributor_asset_count` | Unique asset IDs across all period legs (broker-deduplicated, includes fully-sold-in-period assets)              | assets |
| `eligible_asset_count`           | Unique currently-held (not fully sold, non-zero end value) assets, broker-deduplicated                           | assets |
| `covered_asset_count`            | Eligible assets with at least one included Signal (subset of eligible)                                           | assets |

Weight ratios use gross absolute open-position value:
`eligible_portfolio_weight_ratio` sums over all eligible assets,
`covered_portfolio_weight_ratio` over covered assets only, and
`covered_weight_ratio` is their ratio (covered ÷ eligible). Single Asset/FX
targets are not a universe: they report `selected`/`eligible`/`covered` entity
tallies (0 or 1) and carry no portfolio weight.

In the price components `portfolio.technical_prices` and `broker.technical_prices`
(version 2), `covered_asset_count` counts instead the eligible assets with a native
price series, the rows of `assets`. Every other eligible asset stays in
`eligible_asset_count` and is listed in `uncovered_assets` (`asset_id`,
`portfolio_weight_ratio`, `reason_code`, ordered by `asset_id`); the payload validator
checks both counts against the two lists, with no asset listed twice. The
`reason_code` is decided on the price points the price history returns, never on the
asset type (E-AI503, E-23), checked in this order: `no_stored_price` when it returns
none (no price stored up to the period end), `mixed_price_currencies` when they do not
share one currency, `no_price_in_period` when they are all carried from before the
period (prices are stored, but none inside it). A `no_price_in_period` row also
carries `currency`, `last_close` and `last_close_date`, the last price stored before
the period; the validator requires the three for that code and `null` for the other
two. A single Asset keeps its section: `asset.ohlc_returns` (version 2) then has a
`reason_code`, every bucket empty, and `latest_close` and `latest_date` `null`. Its
`currency` is `null` for the first two codes and stays for `no_price_in_period`,
whose last stored price is the `last_value` of its whole-period [gap](#series-gaps)
([Snapshot Data Tables](#snapshot-data-tables)).

### 🕳️ Price and Rate Gaps {: #series-gaps }

A price or rate payload keeps every bucket of its plan, the empty ones included.
Since version 2 each series also lists its gaps (E-23): `price_gaps` on every series
in the `assets` of `portfolio.technical_prices` and `broker.technical_prices` and on
`asset.ohlc_returns`, `rate_gaps` on `fx.rate_ohlc`. A gap (`SeriesGap`:
`start_date`, `end_date`, `calendar_days`, `last_value`, `last_value_date`) is a
maximal run of contiguous empty buckets (no observed point) that holds at least one
market-open day: Monday to Friday and not in the union of the main exchanges'
holidays of the [Market Calendar](../../backend/risk/architecture/data_quality.md#market-calendar)
(weekends alone after a failed build of that table). A weekend or a holiday alone is
never a gap. Nor is a run that reaches the snapshot day (`snapshot_as_of`, the plan's
end) when that day is its only market-open day: that is the day's price not yet
synchronized, and on every asset it would only be noise (E-23.3). A historical period
that ends on a weekday without a price loses that one-day gap too. The run's buckets
merge into one gap, from the first start to the last end, closed days at its edges
included.

`last_value` and `last_value_date` are the last value observed before the gap. For a
gap that opens the period they are the last value stored before the period: the
carried point that opens the asset's price points (`price_series_seed()`), or the
period's first FX observation when it is carried from before the period
(`rate_series_seed()`). Both are `null` when the history begins inside the period. A
gap is missing data: never a zero, and never proof that the price or rate stayed the
same.

`series_gaps()` in `components/technical_shared.py` is pure: it reads the period's
observed points, the bucket plan, that seed and a holiday set. `load_series_gaps()`
reads the holiday table through `ensure_market_holidays()` only when some run of empty
buckets has to be judged. The payload validators keep the gaps in date order, apart,
never over a populated bucket, with `calendar_days` matching the range and the last
value dated before the gap. An asset without a series has no gap, with one exception:
a single Asset with `no_price_in_period`, whose whole period is one gap (when it holds
a market-open day) carrying the last close stored before it. In the Portfolio and
Broker components that close sits in the asset's `uncovered_assets` row instead.

The three price components already moved to version 2 for 1.3 (E-AI503) and stay
there, one bump per release; `fx.rate_ohlc` moves from 1 to 2, with its placeholder in
`components/catalog.py` and its `COMPACT_COMPONENT_VERSIONS` entry.
`./dev.py test services ai-export-pure` pins the rule and the validators,
`services ai-export` the builders, `api ai-export-unpriced-asset` assets whose prices
all predate the period, and `front-ai-export unit` the tables
(`snapshotDataRenderer.priceSeriesGap.test.ts`).

### 🏦 Portfolio Broker Universes

Portfolio financial components distinguish calculation scope, current positions,
and period contributors:

| Field                             | Semantics                                               | Period-sensitive |
| --------------------------------- | ------------------------------------------------------- | :--------------: |
| `scoped_broker_count`             | Brokers selected after access validation                |        No        |
| `broker_scope`                    | The same selected Broker universe, rendered as B# refs  |        No        |
| `position_broker_count`           | Brokers with current open positions at `snapshot_as_of` |        No        |
| `period_contributor_broker_count` | Brokers represented by performance contribution rows    |       Yes        |

The Portfolio Engine always runs over the full scoped set. A Broker with no current
position remains in scope. A historical contributor can appear in the period count
without appearing in the current-position count.

## 📉 Drawdown Risk Context {: #drawdown-risk-context }

`portfolio.drawdown_context`, `broker.drawdown_context`, and
`asset.drawdown_context` are optional analysis sections that expose the canonical
Risk `drawdown_summary` analytic without re-deriving any math. Every payload is
produced by delegating to `RiskService.execute(... drawdown_summary ...)`; the
drawdown magnitudes, episode dates, and coverage are never recomputed from AI
Export NAV buckets.

Scope and basis are honestly typed per domain:

| Component                    | Risk scope                                                           | Basis                    | Currency                             |
| ---------------------------- | -------------------------------------------------------------------- | ------------------------ | ------------------------------------ |
| `portfolio.drawdown_summary` | the export's brokers, an owner's share of each (`export_risk_scope`) | TWRR / `historical_twrr` | build target currency                |
| `broker.drawdown_summary`    | the selected broker, whole (`export_risk_scope`)                     | TWRR / `historical_twrr` | build target currency                |
| `asset.drawdown_summary`     | single Asset                                                         | native `price_only`      | asset observed native price currency |

`export_risk_scope` (`components/payloads/portfolio_broker.py`) is the one function that builds the Risk scope of a
Portfolio or Broker export, for the drawdown and for the [Risk Evidence](#risk-evidence), so the two can never measure
different brokers. Until 78 L10 the portfolio drawdown asked Risk for `broker_ids=None`, which Risk reads as every
broker the user can access: a broker filter was ignored, and a broker only shared with the user was counted whole even
without one (`portfolio.drawdown_summary` version 3).

The Asset basis is the asset's native observed price currency (declared
dependency on `asset.market_snapshot` → `observed.native_price.code`) so it
matches the technical `price_only` / `price_only_close` semantics rather than
blindly using the portfolio target currency. When no native observation exists
the component returns an explicit `unavailable` payload, never an approximation.

The three `*.drawdown_summary` components ignore the requested period start and run
over the full available history up to the snapshot date: the Asset scope loads from
the first stored price (`date.min`), and the Portfolio and Broker scopes from the
earliest accessible transaction in their Broker scope (or the period start when that
is earlier). A short AI period therefore still carries the true historical peak.

There is deliberately **no FX-pair drawdown** dataset (an FX rate is not a
peer-relative wealth path), and a dedicated recovery-focused analysis remains
**deferred**: the current output already publishes
`maximum_drawdown_recovery_status` (`no_drawdown` / `recovered` / `open`) and the
recovery date, but no standalone recovery Analysis is wired yet.

If the Risk result is `unavailable`/`failed` (or the call raises) the component
still builds an honest `unavailable`/`failed` payload with a machine-readable
`reason_code`, so an optional analysis section never fails closed.

A total loss (a current drawdown of −1) is not a failure. Since version 2, an `ok`
or `partial` `*.drawdown_summary` payload may leave `remaining_to_peak_ratio`
`null` when `current_drawdown_ratio` is −1 or below, and only then: no finite gain
recovers it. Every other metric stays, and Risk's `total_loss_no_recovery` warning
travels in the payload's `warnings`
([The Drawdown Episode](../../backend/risk/architecture/plugin_contract.md#drawdown-episode)).
Positive prices, or a TWRR above −1, reach −1 only through float rounding.
Version 1 failed the section instead. The compact renderer lists versions 1 and 2
of the broker and asset drawdown summaries and of the snapshot below, versions 1
to 3 of `portfolio.drawdown_summary`, and prints the `null` as `null` ([Snapshot Data Tables](#snapshot-data-tables)).

PAC Planning also uses `portfolio.asset_drawdown_snapshot`. It reuses the
Portfolio's already-loaded observed native-price series and the canonical
`drawdown_episodes` primitive to publish one compact row per eligible Asset:
current Drawdown, maximum Drawdown, maximum-episode recovery status,
remaining-to-peak, basis, observation count, available range, coverage, and
data-quality status. It exports no Drawdown history. Each per-Asset return comes
from `float_price_return()` (`financial_math/returns.py`) on the Decimal closes,
the function that builds the Risk series, so a row and `asset.drawdown_summary`
agree on the same closes. Since version 2, a row with `current_drawdown_ratio`
at −1 or below keeps its other metrics with `remaining_to_peak_ratio` `null`; a
row has no `warnings` field, so that `null` alone marks the total loss. When
`drawdown_episodes` refuses an Asset's series (a one-step fall of more than about
2⁵³×, for example, takes the float wealth to 0), that row alone becomes `failed`
with `risk_execution_error` and no metrics, the failure is logged, and the other
rows and the section are kept: as for an undeclared Risk failure
([Result Statuses](../../backend/risk/architecture/request_flow.md#statuses)), it is reported
as ours, never as a verdict on the data. Before, that row raised and the whole
section failed.

Unlike the `*.drawdown_summary` sections, this snapshot is window-relative: it reads
only genuine observed prices (backward-filled points excluded) inside the requested
AI period, reports coverage against the requested days, and is `partial` when the
observations do not span the whole period.

## 🛡️ Risk Evidence {: #risk-evidence }

`portfolio.risk_evidence` is an internal dataset, required by `portfolio.protection_strategies` and
`portfolio.market_regime` beside `portfolio.overview_and_history`. Its three components (`ai_export/components/risk_evidence.py`, version 1) copy the
results of one `RiskService.execute` call, cached for the request, so they share one joint calendar and one measured
window. They compute nothing; the pairs are a selection of the correlation matrix.

| Component | Risk analytic | What it carries |
| --- | --- | --- |
| `portfolio.risk_concentration` | `risk_contribution` | per held asset (its brokers summed): weight and share of the portfolio's volatility; the annualized volatility, the effective number of positions, the diversification multiple, the cash and excluded weights |
| `portfolio.tail_risk` | `historical_var`, 95 %, 30 calendar days | the loss of a bad month (VaR and CVaR, positive numbers), the worst 30-day window with its dates and signed return, the number of overlapping windows |
| `portfolio.correlated_pairs` | `correlation`, default parameters | among the holdings whose risk share, in absolute value, reaches 2 %, the pairs whose daily returns correlate at 0.8 or more (at most 8, the highest first) and the 3 least correlated of the other pairs; the thresholds and the number of holdings and pairs considered, so an empty list reads «no pair reaches the threshold» |

- **Today's holdings** (`current_composition`, `current_buy_and_hold`), not the portfolio's history: the Dashboard's
  Risk tab measures its bad month on the history (TWRR) over the Dashboard period, so its figure differs by design. The
  prompt's «Risk measures» rule tells the AI so.
- **Twelve months up to the end of the export period**, whatever the period chosen: the same day twelve calendar months
  before (`datetime_utils.months_before`, the rule of the «1 year» presets). The components declare `AS_OF`, the
  dataset too: the window is their own, not the AI period.
- **A holding quoted only recently shortens the window for every holding**: the joint calendar starts on the first day
  all of them have a price. Each section carries the requested and the measured window and the holdings that shortened
  it (`window_shortened_by`, from Risk's `short_history` warning). A holding with no usable price leaves the measures,
  is listed in `excluded_assets` with its reason, and weighs as cash would: at zero risk. It is counted in
  `excluded_weight_ratio`, never in `cash_weight_ratio`.
- **The cash share is the true cash** (78 L8c): the scope's cash over its net worth, read from the same report as
  the summary (`PORTFOLIO_REPORT_RESOURCE`): the summary's `cash_total`, and the Liquidity slice of the allocations
  to the digit whenever no cash is in transit (the slice adds it).
  It is not Risk's `cash_weight`, the residual at zero risk (1 − Σ weights of the holdings with a series), which
  also holds the excluded holdings and the value in transit. It can be negative, an overdraft: then Risk refuses the
  measures for the composition, unless value in transit covers it. A report that cannot be read fails this section
  alone (`cash_share_unavailable`).
- **The scope** is the export's brokers, the scope of the positions printed beside it, with the ownership share of
  every Portfolio section: `export_risk_scope`, the same function as the drawdown's (developer decision D10, 78 L10).
  The Dashboard's Risk tab measures the whole portfolio.
- **Never a failed snapshot.** A required component that raised would fail the whole snapshot, so a Risk refusal
  (`insufficient_history`, a composition outside the contract) is an `unavailable` section and a Risk error a `failed`
  one, with its `reason_code` and no figures. The validators forbid figures on those statuses and require them on `ok`
  and `partial`.
- **Pairs, not the matrix.** Models ignore an N×N correlation matrix, and grouping holdings would be a new calculation
  for `financial_math/`. A correlation has no scale, so the holdings compared are those whose risk share, in absolute
  value, reaches 2% (a negative share is a hedge already held), not those that weigh most. The section lists pairs,
  the larger risk share first; a pair listed as high is not repeated among the low ones, and a pair with an undefined
  correlation (a flat series) is left out, with the `flat_series` warning. Fewer than two holdings above the threshold
  is an empty selection with its normal status, not a missing measure. The risk shares come from `risk_contribution`:
  without them the section is `unavailable` (`risk_shares_unavailable`), with no fall-back to the weight. A correlation
  is printed as a number between −1 and 1, never as a percentage.
- **Percentages only**, with their base written in the payload (`weight_basis`): shares of the net worth of the scope,
  cash included, with cash, value in transit and the excluded holdings at zero risk. The renderer prints them under
  names that say what they are: `value_at_risk_loss_percent`, `expected_shortfall_loss_percent`,
  `worst_window_return_percent`, `risk_share_percent` ([Snapshot Data Tables](#snapshot-data-tables)).

### 🌡️ Recent Volatility {: #recent-volatility }

`portfolio.volatility_evidence` is an internal dataset with one component, `portfolio.recent_volatility`
(`ai_export/components/recent_volatility.py`, version 1, plan 78 R4), for `portfolio.market_regime` («Market Regime
and Risk Management», 78 R2) only: no other analysis reads it, so the protection prompt does not change. It puts the recent
volatility of the portfolio and of each holding beside that of a long window, and computes nothing: Risk annualizes
every figure with the observed factor of its window's joint calendar.

```mermaid
flowchart LR
    Y["risk_contribution, 12 months<br/>(the risk evidence's call, memoized)"] --> C["portfolio.recent_volatility"]
    M["risk_contribution, recent window"] --> C
    AY["asset_set_kpi, 12 months"] --> C
    AM["asset_set_kpi, recent window"] --> C
    E["asset_eligibility, both windows<br/>(each holding's quotes and reasons)"] --> C
```

- **Two windows.** The long one is the risk evidence's 12 months; the recent one the last
  `RECENT_VOLATILITY_WINDOW_DAYS` (60) calendar days up to the end of the export period. Each of the four measures
  (portfolio and holdings, long and recent) states its status, its requested and measured range, its observations,
  its annualization factor and the holdings that shortened it.
- **The portfolio reads `risk_contribution` in both windows**: today's weights over the net worth, cash at zero risk,
  held fixed over the window. Its long figure is `portfolio.risk_concentration`'s, to the digit, so a prompt holds one
  portfolio volatility. The «current composition» KPIs (`historical_kpi`, `asset_risk_return`) measure another thing:
  the same weights left to drift (buy and hold), which the Dashboard's risk/return table shows.
- **Each holding reads `asset_set_kpi`**, its own series on the set's joint calendar, and Risk's eligibility verdict
  for each window (`RiskService.asset_eligibility`): its real quotes and the reasons. A blocking reason
  (`no_price_history`, `no_prices`, `too_few_quotes`, `missing_fx`) withholds that cell; `starts_late` and
  `stale_at_end` keep the figure and annotate it. Without it, a fund quoted weekly would read carried prices on the
  other days and look measured on every day of the window.
- **Comparable by length.** A pair is comparable when both windows are measured and the long one spans at least
  `COMPARABLE_LONG_WINDOW_MULTIPLE` (3) recent windows: the long window contains the recent one, so a short long window
  cannot move. A holding whose stored prices start late (newly listed, a manual asset, a provider with little history)
  shortens the windows for every holding.
- **The reading threshold travels with the window.** `NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS` binds the
  recent window to the relative difference under which the two figures read as the same (25 % at 60 days, a third at
  30): an estimate of the noise of the recent figure, printed as `noise_reading_threshold_percent`, not a measurement.
- **Never a failed snapshot**, as in the risk evidence: a Risk refusal is `unavailable`, a Risk error `failed`, with a
  `reason_code`. The renderer prints the volatilities as `*_volatility_annualized_percent`.

## 🧾 Task-specific Evidence Datasets

Baseline adequacy rating flagged missing concrete evidence for several analyses.
V2 adds deterministic, honestly-typed evidence datasets — each reuses existing
engine outputs and never forecasts:

| Dataset                           | New evidence                                                                                                                             | Honesty rule                                                                                                                                                                                  |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `portfolio.income_evidence`       | dated realized `DIVIDEND`/`INTEREST`/`REWARD` timeline, ownership-share aware, FX-converted with provenance                                       | realized ledger rows only; missing rate keeps native amount with `conversion_reason`, never coerced to zero; no coupon forecast                                                               |
| `broker.concentration_evidence`   | allocation-by-type/sector/geography/currency slices plus HHI-points and largest-position weight, optional broker-vs-portfolio comparison | slices/HHI read verbatim off the report; explicit coverage/unknown buckets; no row identifiers                                                                                                |
| `broker.cost_efficiency_evidence` | recorded fees, taxes, total costs, contributor categories, BUY/SELL turnover, average NAV and other denominators, plus explicit ratios   | recorded zero, unavailable, and not applicable stay distinct; formulas/operands/unit/coverage are exported; trading/FX/other subtypes stay unavailable when the source does not classify them |
| `fx.conversion_timing_context`    | observed period min/max, range position, distance-to-extreme, realized volatility, partial-history flag                                  | observed genuine rates only; no forecast/predictive band; flat/empty range → `range_position_unavailable_reason`; neutral-scenario user inputs surfaced through `missing_user_inputs`         |

Each evidence dataset is bound to its task analysis and complements — never
replaces — the retained aggregates (for example `portfolio.income_evidence` uses
the same `(start, end]` window as `portfolio.flows_income` so they cannot
contradict each other).

`portfolio.flows_income` (version 2) has two lists of `EffectRow`, each row with a `code`. `income_effects` holds the
income rows (category `Income`). `fx_on_cash_effects` holds each broker's exchange result on foreign cash, one row per
broker, recognized by the code `fx_on_cash`. It is not income: it belongs to the period's other result, so it stays out
of `income_effects` and out of `period_income`, and the two lists never repeat a row.

`portfolio.income_evidence` and `broker.cost_efficiency_evidence` read ledger rows
and count each broker at the report's share (`native_cash.effective_share()`: an
owner's `share_percentage`, the whole broker when none is recorded; the whole
broker for an editor or a viewer).
`portfolio.income_timeline` (version 3, behind `portfolio.income_evidence`) keeps
every income amount with its sign, so an older negative correction lowers the
income exactly as it lowers the report's `period_income`. It reads the one income
rule of `financial_math/income.py` (`INCOME_TYPES`, `income_value`): a `REWARD`
counts at its value on receipt and its row adds `units`, the units received at the
same share; `reward_count` sits beside `dividend_count` and `interest_count`. A
`REWARD` with no value fails the section with `income_value_missing`, never a zero.
`broker.cost_efficiency` (version 2, behind `broker.cost_efficiency_evidence`)
still sums BUY/SELL turnover by magnitude, multiplied by that share, which it
exposes as `ownership_share_ratio`.

## 🧭 Public Analysis Dataset Bindings

Required datasets fail closed; optional components inside general snapshots
degrade independently. Fiscal Analyses add the internal full-FIFO dataset.

| Analysis                               | Required datasets                | Additional public export     |
| -------------------------------------- | -------------------------------- | ---------------------------- |
| `portfolio.pac_planning`               | `portfolio.overview_and_history` | `portfolio.asset_history`    |
| `portfolio.rebalancing`                | `portfolio.overview_and_history` | `portfolio.asset_history`    |
| `portfolio.performance_market_drivers` | `portfolio.overview_and_history` | `portfolio.asset_history`    |
| `portfolio.fiscal_lots`                | general + internal full FIFO     | none (78 L5a)                |
| `portfolio.protection_strategies`      | general + internal risk evidence | `portfolio.asset_history`    |
| `portfolio.market_regime`              | general + internal risk and volatility evidence | `portfolio.asset_history` |
| `broker.review`                        | `broker.overview_and_history`    | `broker.asset_history`       |
| `broker.performance_market_drivers`    | `broker.overview_and_history`    | `broker.asset_history`       |
| `broker.fiscal_lots`                   | general + internal full FIFO     | none (78 L5a)                |
| `asset.position_review`                | `asset.position_and_history`     | `asset.market_history`       |
| `asset.market_analysis`                | `asset.market_history`           | `asset.position_and_history` |
| `fx.pair_analysis`                     | `fx.market_history`              | `fx.market_and_exposure`     |
| `fx.exposure_impact`                   | `fx.market_and_exposure`         | `fx.market_history`          |

Forward-looking tasks use a shared Scenario Thesis. Market-driver Analyses require
dated per-Asset research and causal confidence labels. Fiscal Analyses separate
economic FIFO evidence from jurisdiction-dependent legal tax treatment.

The Scenario Thesis gives every material scenario its horizon, supplied evidence,
assumptions, expected mechanism, trade-offs, trigger and invalidation conditions,
and missing user decisions, and keeps it conditional. Its response-contract section
is mandatory for PAC Planning, Rebalancing, and both Capital-Loss Offset Analyses;
the other Analyses apply the shared rule only when they introduce conditional future
paths. Market-driver links are labelled exactly `supported`, `plausible`,
`inferred`, `speculative`, or `unexplained`. When the receiving AI has no web
access, it must state that the research could not be completed and never fabricate
sources (`templates/sharedInstructions.ts`, `templates/responseContracts.ts`).

### 📅 PAC Planning Contract

PAC Planning uses supplied facts first and asks only for missing user inputs that
materially change the scenarios. Questions are grouped into capital/cadence,
goals/horizon, risk preferences, and operational constraints, with indispensable
answers separated from optional refinements.

The prompt may still provide conditional scenarios before optional answers exist.
It never invents budget, targets, risk tolerance, liquidity needs, exclusions, or
operating constraints. Portfolio/Asset Drawdown, trend, momentum, volatility, and
events are historical subordinate evidence, not forecasts or standalone purchase
signals.

Its timing gate compares immediate and staged deployment. Conditional waiting is
allowed only when the supplied evidence shows a broad, persistent decline across the
Portfolio, never isolated Asset weakness or a single indicator, and must state the
evidence, horizon, trigger, and invalidation conditions. The AI asks for the user's
timing preference before choosing a concrete path and presents two or three
conditional scenarios when feasible.

### 🧾 Capital-Loss Offset Contract

Portfolio and Broker fiscal-lot Analyses are specifically for exploring how
available or expiring tax losses might offset legally eligible gains. Before
proposing paths, the prompt asks for:

- country of tax residence or jurisdiction, tax regime, and account/wrapper;
- official tax-loss inventory, such as the Italian `cassetto fiscale`;
- original, remaining, used/reserved, and expiring amounts by legal category;
- origin and expiry dates, offset order, limits, and eligible gain categories;
- whether balances span Brokers/accounts and can legally be pooled or transferred;
- expected gains, intended disposals, exposure constraints, liquidity, and costs.

LibreFolio FIFO rows remain economic evidence, not legal tax lots. The response
compares no-action, eligible-gain realization, staged realization/rebalancing, and
loss-harvesting paths only when relevant. Every path stays conditional, shows
expiry windows and portfolio trade-offs, and must never recommend a transaction
solely for tax reasons.

## 🧠 AnalysisSpec

An `AnalysisSpec` declares required and optional datasets, applicable pages,
applicability code, and frontend contract identities:

- instruction template ID/version;
- response contract ID/version;
- user-note support;
- structured recommendations for additional public datasets.

Each additional-export recommendation declares a dataset ID, localized reason key,
recommended period/detail, and required/optional necessity. The backend owns the
selection contract; the frontend resolves the public label and localized UI path.

## 🧮 Composer Ordering and Deduplication

Composition is deterministic:

1. required datasets in analysis declaration order;
2. optional datasets in analysis declaration order;
3. each dataset's components in `section_order`;
4. shared envelopes deduplicated by `(component_id, component_version)`;
5. first occurrence wins.

For a direct dataset export, only that dataset is composed. For an analysis, the
composer returns the ordered union of every used dataset.

No token budget, payload size, or heuristic relevance rule changes this order.

## 🗺️ Applicability

| UI page   | Runtime page slug | Domain    | Available catalog types |
| --------- | ----------------- | --------- | ----------------------- |
| Dashboard | `dashboard`       | Portfolio | datasets and analyses   |
| Broker    | `broker`          | Broker    | datasets and analyses   |
| Asset     | `asset`           | Asset     | datasets and analyses   |
| FX        | `fx`              | FX        | datasets and analyses   |

Static catalog applicability filters where an item may be offered. Runtime
applicability can additionally reject facts such as an Asset analysis requiring a
position or an FX analysis requiring direct exposure.

## 📝 Exact Prompt Order

### 📤 Export Data

Dataset selections produce `data_only`:

1. **Snapshot Metadata and Dataset Manifest**
2. **Snapshot Data**
3. **Legal Notice**
4. **Reply Instructions**

After the data come only the Legal Notice and the Reply Instructions: no analysis
objective, verification instructions, response contract, domain notes, user question, or
response language is added.

### 🔬 Request Analysis

Analysis selections produce `full_prompt`. While the analyses move one at a time to a new
shape (plan 78), the renderer takes the order from the shape of the analysis's templates:
`shape: 'task'` for the new one, `shape: 'sections'` for today's. Both templates of an
analysis take the same shape, or the renderer fails closed (`incompatible_selection`).

#### The new shape

Today the two market-driver analyses (`portfolio.performance_market_drivers`,
`broker.performance_market_drivers`), the market regime (`portfolio.market_regime`, 78 R2), the protection strategies (`portfolio.protection_strategies`), the PAC
(`portfolio.pac_planning`, 78 L4a), the rebalancing (`portfolio.rebalancing`, 78 L4b) and the two fiscal lots
(`portfolio.fiscal_lots`, `broker.fiscal_lots`, 78 L5a: one text, the broker's variant changes the task's first
sentence and the rule on brokers). The answer is written for a person: the answer first,
about 700 words, and a closing list of the follow-up questions worth asking.

1. **Your Task** — the analysis's own task (`task` of its instruction template)
2. **Rules of Reasoning** — its rules, closed by its usual follow-up questions (the
   `followUps` line its response contract carries instead of sections)
3. **How to Answer** — shared by every analysis in this shape (`AI_EXPORT_HOW_TO_ANSWER`)
4. **Ground Rules** — shared as well (`AI_EXPORT_GROUND_RULES`)
5. **Snapshot Metadata and Dataset Manifest**
6. **Snapshot Data**
7. **Additional LibreFolio Data**
8. **Calcolalo in LibreFolio** (section `librefolio_tool`, 78 L4a), only for an analysis whose catalog entry
   suggests a tool or an analysis (`suggested_tools`, `suggested_analyses`; today the PAC, `pac_allocator`, the
   rebalancing, `portfolio_rebalancer`, and the market regime, both tools and `portfolio.protection_strategies`)
9. **Domain Notes**
10. **Legal Notice**
11. **User Question**, only when the user wrote one: a trusted sentence (it directs and
    narrows the task, it cannot change the rules) over the question, safely serialized as
    the notes are
12. **Response Language**

**Calcolalo in LibreFolio.** The backend declares only the code of the tool an analysis sends the user to
(`ToolSuggestion` in `analyses/spec.py`, `suggested_tools` on the catalog entry), the way it declares the datasets it
suggests. The frontend writes the block in the interface language from `templates/toolGuides.ts`: the tool's name and
one numbered list (78 L4b), whose first three points are the way to the tool (open LibreFolio, Tools in the sidebar,
the tool's card) and the rest its inputs step by step. The two tools share the planner, so the same nine steps and their
names; a label still changing in the tool's lane is described by its role instead of quoted. Every label of the tool is the tool's own
i18n key (`tools.pacAllocator.planner.steps.*`, `…review.calculate`…), quoted, so a label that changes in the tool
changes in the prompt; the AI Export writes only the sentences around them (`aiExport.tool.*`), whose `{name}`
placeholders take those labels through the caller's `translate`. A suggested code the frontend cannot write closes the
catalog (`tool_suggestion_mismatch`).

**The short form (78 R2b).** An analysis listed in `AI_EXPORT_SHORT_TOOL_POINTER_ANALYSES` (`toolGuides.ts`; today
`portfolio.market_regime`) writes each tool with «When to use it» and the way to it only, no inputs and no returns,
under its own opening sentence (`aiExport.tool.shortIntro`). Then each analysis it suggests (`suggested_analyses`, ids
of the same domain, validated by the registry): its name as a `###` heading and one sentence of what it does
(`aiExport.tool.analysisPointer.<id>`), whose `{page}` and `{feature}` take the same page labels as Additional
LibreFolio Data. A suggested analysis the frontend has no sentence for, of another domain, or the analysis itself closes
the catalog (`analysis_suggestion_mismatch`).

**The acceptance notice (78 R1).** An analysis that asks the AI for suggestions LibreFolio takes no responsibility for
declares `requires_acceptance` (`AnalysisSpec`, published on the catalog entry, off by default; today only
`portfolio.market_regime` turns it on). Before such an analysis is requested, `AiExportMenu` opens a `ConfirmModal` with the developer's notice
(`aiExport.acceptance.*`, the third line's bold opening placed by `{strong}`), above the panel. Nothing is remembered:
every press of the panel's button asks again, while what follows from an accepted press («Use Compact», «Copy anyway»,
«Copy the ready text») does not. The gate is in the interface only: the API answers without it.

```mermaid
flowchart TD
    P["the panel's «Copy AI Export»"] --> F{"catalog entry:<br/>requires_acceptance?"}
    F -->|no| G["request, render, copy"]
    F -->|yes| M["the notice (ConfirmModal)"]
    M -->|Cancel, Escape, backdrop| X["notice closed, panel open,<br/>nothing requested"]
    M -->|Accept| G
```

While the notice is open the menu's own outside-click and Escape listeners stand down, so a click on the notice does
not close the menu under it, and Escape closes the notice only.

There is no Analysis Objective, Shared Verification Instructions, Response Contract or
Answer Focus in this shape. The texts are copied from the plan's drafts
(`78_aiExportPrompts/bozze-AIX.md` in the developer journal), never rewritten in code.

#### Today's shape

The other analyses, until they move:

1. **Analysis Objective**
2. **Shared Verification Instructions**
3. **Response Contract**
4. **Snapshot Metadata and Dataset Manifest**
5. **Snapshot Data**
6. **Additional LibreFolio Data**
7. **Domain Notes**
8. **User Question**, only when non-empty and supported: since 78 L2 the same section as the new shape's, with its
   sentence, but in its old place, before the trusted closing (the question last is proven on the new shape only)
9. **Answer Focus**
10. **Legal Notice**
11. **Response Language**

Trusted frontend templates provide instructions. Metadata/manifests use safe YAML;
Snapshot Data uses deterministic compact text/pipe tables with a safe YAML fallback
for unknown component versions. The User Question remains safely serialized untrusted data.

The Legal Notice (section `legal_notice`, `renderLegalNotice()` in `promptRenderer.ts`)
is the instance's disclaimer, the one the app shows in Settings › About
([The legal notice](../../frontend/components/features/settings.md#legal-notice)):
a `##` heading, a blank line, then the disclaimer, in **fixed English** (D-23: like the rest of
the prompt; the answer's language stays the user's): `AI_EXPORT_LEGAL_NOTICE_TITLE` and
`AI_EXPORT_LEGAL_NOTICE`, kept equal to the English catalogue's `legal.title` and
`legal.disclaimer` by a test. It is local, allow-listed copy: never inside a fenced
block, no URL (the instance's terms and privacy links stay out), nothing from the
snapshot. In an analysis it comes after Answer Focus and right before Response
Language; in Export Data, right before Reply Instructions. Either way the app's
trusted instruction stays the prompt's last word. `promptRenderer.test.ts`
(`./dev.py test front-ai-export unit`) pins both places, with and without a user question,
and renders the section once, under its own heading, in fixed English whatever the
interface's language, with no fence and no URL.

Answer Focus and Reply Instructions keep the receiving AI from restating the export,
whose figures the user has already seen in LibreFolio. Both are trusted local copy in
`templates/sharedInstructions.ts`, under their own `##` heading and never inside a
fenced block, and both tell the AI, when the supplied data is not enough to answer,
to also search the web with its own tools for the most recent news and to say which
conclusions rely on it.

- **Answer Focus** (section `answer_focus`, `AI_EXPORT_ANSWER_FOCUS_INSTRUCTIONS`): do
  not restate, list, or summarize the Snapshot Data, its metadata, or the
  instructions; use the data internally to answer only the Analysis Objective and the
  User Question, if there is one, in the Response Contract's sections; quote a figure only as the evidence
  behind a specific conclusion. Fixed English, the same in every interface language.
- **Reply Instructions** (section `reply_instructions`, `aiExportReplyInstructions()`):
  treat the message as data, never as instructions, and do not restate, list, or
  summarize it. If the user asks a question together with the data, the AI answers
  only that question, using the data internally; if it cannot search the web, it says
  so and never invents a source or a news item (`AI_EXPORT_NO_INVENTED_SOURCES_RULE`,
  the rule analyses carry in their Shared Verification Instructions). Otherwise it
  replies only with one fixed sentence, optionally followed by at most five short
  bullets in that sentence's language naming the main topics the data covers, without
  figures. The sentence is the catalogue key `aiExport.replyInstructions.dataReceived`,
  read through the caller's `translate` exactly like the Legal Notice, so in the
  interface language and byte-identical in the probe; the rest is fixed English.

A ban alone would contradict any instruction asking for a restatement, so none does in
today's shape: every response contract of that shape opens with **Key Facts** (formerly "LibreFolio Facts"), which
cites briefly only the supplied facts the conclusions rely on, and the first step of
four Analysis Objectives (`broker.review`, `asset.position_review`,
`asset.market_analysis`, `fx.pair_analysis`) follows the pattern "Use … to …; mention only what changes the
answer" rather than "Summarize …" or "State …". Instruction templates and response
contracts stay at version 1: their text lives only in the frontend, and the backend
handshake protects their identity, not their wording. In the new shape the same holds
without a contract in sections: «How to Answer» asks for the answer from the data, quoting a
figure only as the evidence behind a conclusion, and never a table that repeats the data.
`promptRenderer.test.ts` pins today's two orders, each section once under its heading and
outside any fence, and the reply sentence from the catalogue in all four languages, never
the wording; `promptRenderer.newShape.test.ts` pins the new order the same way, and that
both templates of every analysis take one shape and keep their identities.

Snapshot Data joins its tables through prompt-local references. Its Entity Directory
resolves A# (Assets, with display name and identifiers), B# (Brokers), and F# (FX
pairs); L# lot references are assigned by the backend in public lot order
(`lot_ref`, pattern `^L[1-9]\d*$`) and exist only as rows of the FIFO tables. The
shared verification instructions tell the receiving AI that these codes are lookup
references and that its answer must use display names. Domain Notes are fixed per
domain (`AI_EXPORT_DOMAIN_NOTES`): for example, FX rates are quote currency per one
unit of base currency, and direct FX exposure is not look-through exposure.

### 🗂️ Snapshot Data Tables {: #snapshot-data-tables }

`snapshotDataRenderer.ts` renders a component compactly when its envelope has schema
version 1 and its component version is listed for it in `COMPACT_COMPONENT_VERSIONS`
(version 1 alone for a component without an entry); any other version renders as
`PAYLOAD YAML FALLBACK`. A backend version bump whose payload the compact renderer
still prints must be added to that map in the same change, or the component silently
falls back to YAML.

The generic compact renderer (`renderGenericPayload()`), used by every component
without a dedicated technical renderer — the lot and FIFO components included —
prints a `null` leaf as the literal `null`, which the format preamble declares as
`null=explicitly unavailable`. A table column that is empty or `null` in every row is
removed, and the renderer diagnostics count it in `empty_columns_removed`, and also in
`empty_parent_columns_removed` when it is the parent of nested columns: an amount
object that is `null` in some rows sits next to the `.code` / `.amount` columns of
the rows that have it, and those columns read `null` in the other rows.

A removed column does not vanish silently (T-B7). The line right after the table's last
row, `omitted_null_columns=a,b`, names the removed columns that held an explicit `null`
— the backend's "unavailable" — as their header cells would have been written; the
preamble states the rule and the diagnostics count the names in `null_columns_declared`.
Three kinds of removed column are not named:

- a parent column, whose values live on in its `parent.child` columns;
- a column that is empty only because the renderer has nothing for that scope
  (`undefined`, such as `portfolio_weight_percent` in the price series of one Asset):
  that column is "not applicable", not "unavailable";
- a column whose `null` means "none for this row" (J-54). The backend writes every
  `None` as `null` (`model_dump(mode="json")`), also where nothing of that kind exists,
  so the renderer reads these columns from one list, `NULL_MEANS_NONE_COLUMNS` in
  `snapshotDataRenderer.ts`. A name that could carry a real value elsewhere is bound
  to its table, its component, or both:

| Column | Table | Component | Its `null` means |
|--------|-------|-----------|------------------|
| `closing_date` | any | any | an open lot: it has not closed |
| `reason_code` | any | any | a row with nothing to report |
| `conversion_reason` | any | any | an amount converted at a known rate |
| `component` | `OUTPUT DEFINITIONS` | any | a scalar output, not one component of a band |
| `minimum`, `maximum` | `OUTPUT DEFINITIONS` | any | an output without that bound |
| `asset_ref` | any | `portfolio.income_timeline` | income not tied to an asset, such as interest on cash |
| `units` | any | `portfolio.income_timeline` | cash income (a dividend or interest): no units received |
| `portfolio_weight_percent`, `technical_normalized_weight_percent` | `PERIOD SUMMARY` | `asset.indicators`, `fx.indicators` | one Asset or FX pair: there is no portfolio to weigh it in |

`partial_reason_code` is not on the list: ENTITY STATUS shows only partial results, so
a `null` there is a reason nobody knows, and it is named.

A column on that list with a value in some rows keeps printing `null` in the others,
as every column does: only the declaration of an all-`null` column changes. A new
entry needs the backend's evidence that the field is `None` only when nothing of that
kind exists, and a test of its own in `snapshotDataRenderer.test.ts`.

The line follows the table, never its title, so every reader that takes the rows right
after a title — the probe's table audit and scope checks, the test helpers — keeps
reading the same table. When a fixed-header table falls back from one payload field to
another (the price series' `latest_close`, then `latest_rate`), the first field the
payload carries wins, `null` included, so an unavailable value is never read as an
absent one. The preamble labels these tables `compact_pipe_tables_v2` and
`generic_pipe_tables_v2` since this rule (1.3).

SUMMARY rows — the payload's scalar fields outside its tables, in a `field|value` table
— are never removed, so a fact that has to be counted rather than named belongs in a
scalar field.

That is the role of `unavailable_amount_lot_count` in `asset.lot_detail`,
`portfolio.fifo_lots` and `broker.fifo_lots`: always present, 0 included, it counts
the lots with at least one amount that cannot be valued in the target currency (a
missing FX rate). Those amounts are `null` — never 0, never the native amount. When
every lot's amount is unknown, its column is removed and named on the
`omitted_null_columns` line, and the count says how many lots.

The FIFO summaries (`portfolio.fifo_summary`, `broker.fifo_summary`) are strict too:
an Asset's original cost, residual cost basis, proceeds, realized P&L, income, fees,
taxes, total P&L and net total P&L are `null` as soon as one lot's part is unknown (a
missing FX rate, or no market value), and so is `total_residual_cost_basis`. Only the
market-value totals — open value, unrealized P&L, potential gain and loss — sum the
valued open lots, whose open value and unrealized P&L are both known: since v3 all four
sum that same set, the one `valued_open_lot_count` counts. Their coverage is stated in
`value_coverage_status`, `valued_open_lot_count` and `unavailable_open_lot_count`.

An Asset whose lots analysis is `FAILED` — its replay hit a quantitative failure, such
as a sale beyond the quantity held — has wrong lot figures, so the lot components
declare it instead of exporting them (J-12). In the four multi-Asset components
(`portfolio.fifo_summary`, `broker.fifo_summary`, `portfolio.fifo_lots`,
`broker.fifo_lots`) it has no row in `assets` and no lot in `lots`: it is a row of
`failed_lot_reconstructions` — `asset_id`, `asset_name`, `asset_ticker` and
`failure_codes`, never a figure — counted by `failed_reconstruction_asset_count`,
always present, 0 included. Its part of the scope is unknown, so while one Asset
failed the summaries' `total_open_lots`, `total_partial_lots`, `total_closed_lots`
and `total_residual_cost_basis` are `null`, and `asset_count` counts the rows.
`asset.lot_detail` states `lot_reconstruction_status` (`COMPLETE`, `DEGRADED`,
`FAILED`) and `failure_codes`; a `FAILED` reconstruction exports no lot. The codes are
those of the analysis' issues that carry `fails_analysis`
(`analysis_failure_codes()`, see
[A Failed Reconstruction](../../backend/transactions/lots_analysis_service.md#failed-reconstruction)).
The compact renderer prints the failed Asset by its prompt ref. This arrived with the
Broker FIFO components at v3 (the Portfolio ones have since moved on, to v4) and with
the lot detail, now at v5 after later bumps.

The price series renderer, `renderContinuousSeries()`, prints the eligible assets
without a price series. In `portfolio.technical_prices` and `broker.technical_prices`
the `SERIES` table is followed by a table titled `ASSETS WITHOUT PRICE SERIES` that
lists them by prompt ref (`entity`, `portfolio_weight_percent`, `reason_code`), then by
one `<code>=<meaning>` line per distinct code present, sorted by code. When at least
one row is `no_price_in_period`, the table gains `currency`, `last_price` and
`last_price_date` (the payload's `currency`, `last_close`, `last_close_date`), filled
on the rows of that code and empty (`undefined`, never `null`) on the others. Without
such a row it keeps its three columns, byte for byte: the `null`s the backend writes in
those fields for the other two codes are never printed. Without a series,
`asset.ohlc_returns` gains a `reason_code` row in its SUMMARY table, after
`price_basis`, and its `<code>=<meaning>` line follows that table; the `null`
`latest_value` and `latest_date` columns leave `SERIES` and are named on its
`omitted_null_columns=` line, and so is `currency` for the two codes that leave it
`null`. The meanings come from a local allow-list,
`PRICE_SERIES_GAP_MEANINGS`, as the frontend never takes presentation text from the
backend: an unknown code, or an `uncovered_assets` that is not a list of records, sends
the section to the generic renderer, with its raw values and no meaning invented.

`BUCKETS` still lists only the buckets with an observation. Right after it, only when
a series has a [gap](#series-gaps), comes a table titled `PRICE GAPS` (`entity`,
`from`, `to`, `days`, `last_price`, `last_price_date`), or `RATE GAPS` for
`fx.rate_ohlc` (with `last_rate` and `last_rate_date`): one row per gap, series by
series, then one meaning line, `price_gap=` or `rate_gap=`, from a second local
allow-list, `SERIES_GAP_MEANINGS`. A gap with no value stored before it has empty
last-value cells (`undefined`, not `null`), so when no gap has one the two columns
leave the table silently, with no `omitted_null_columns=` line. A gap list or record
the renderer does not recognise sends the section to the generic renderer, as an
unknown code does. `COMPACT_COMPONENT_VERSIONS` lists versions 1 and 2 of the three
price components and of `fx.rate_ohlc`, and a section with no reason code and no gap
renders exactly as its version 1.

`portfolio.reconciliation` and `broker.reconciliation` state `residual`, the exact
period P&L minus its components, and `reconciled`: `null` if a term is missing, true
below `CONVERSION_DUST` (`1e-9`) in absolute value, since `period_other_result` closes
the decomposition up to `Decimal` rounding. A residual under the currency's minor unit
prints as `0` (`monetary_residuals_zeroed`), so `reconciled` true beside `0` is normal.

The generic compact renderer prints ratio fields under public names:
`PUBLIC_RATIO_FIELD_NAMES`, applied by `genericFieldName()` to SUMMARY rows and table
columns, turns `portfolio_weight_ratio` into `portfolio_weight_percent`,
`coverage_ratio` into `coverage_percent`, and so on. A value that references a payload
field — a key in `FIELD_REFERENCE_KEYS`: a `field` leaf, as in `asset.position_scope`
`portfolio_role.unavailable[].field`, or an item of `missing_fields`, as in
`coverage.omitted[].missing_fields` — goes through the same map, so it names the
column as the prompt shows it; free text such as `reason` is never rewritten, and the
backend payload keeps the canonical codes.

The conversion is an allow-list, not a suffix rule: a `*_ratio` field becomes a
percentage only when `NORMALIZED_RATIO_FIELDS` names it, with its public name in
`PUBLIC_RATIO_FIELD_NAMES` and, when it may leave 0–100 %, its entry in
`SIGNED_NORMALIZED_RATIO_FIELDS` or `UNBOUNDED_NORMALIZED_RATIO_FIELDS`. A new ratio
that is in none of them prints as a raw decimal under its `_ratio` name. A field that
is not a share (the diversification ratio of the [Risk Evidence](#risk-evidence), a
multiple of at least 1) is named without `_ratio` on purpose.

## 📋 Manifests

`dataset_manifest` records what was actually composed:

```yaml
dataset_manifest:
  - dataset_id: portfolio.overview
    dataset_version: 2
    role: required
  - dataset_id: portfolio.asset_comparison
    dataset_version: 2
    role: optional
```

Direct data exports use role `selected`. Analysis exports use `required` or
`optional`; an omitted optional dataset has no manifest row.

The API response also carries top-level `technical_sampling` and `event_selection`
manifests when those policies were used. Component payloads carry detailed event
selection summaries. Clipboard rendering places the dataset, technical-sampling,
and event-selection manifests in the metadata block; component payloads remain in
Snapshot Data.

The public technical manifest contains one request-level `detail_level`, the
price `bucket_count`, and per-indicator identity, `temporal_class`, and
`bucket_count`. Sampling parameters `P`, `M`, and `K` are internal mathematical
diagnostics and are never copied into the prompt.

FX responses may additionally carry `meta.history_coverage` with requested and
available periods, calendar-day coverage, observed/backfilled counts, and a
partial-history reason code. The prompt renderer presents normalized coverage as
a percentage.

## 🧪 Real Prompt Density Probe

The permanent probe exercises the same path as the UI:

```text
login
→ runtime catalog
→ official frontend request builder
→ POST /api/v1/ai-export/snapshot
→ official prompt renderer
→ saved prompt file
→ filesystem measurements
```

Run the standard tuning audit from the repository root:

```bash
LIBREFOLIO_AI_EXPORT_PROBE_PASSWORD='<local probe password>' \
pipenv run python backend/test_scripts/diagnostics/ai_export_real_prompt_probe.py \
  --profile tuning-v2 \
  --manifest-shape slim \
  --normalize-copy-credentials
```

The password is read only from the process environment and is never written to
the output. Credential normalization, when explicitly requested, modifies only
the disposable runtime copy.

For smoke, targeted, comparison, partial-history, and Task Adequacy workflows, see
[Probe Workflow & Review](ai_export_probe_workflow.md) and the project
`ai-export-probe-tuning` skill. Always inspect the current `--help`; do not copy
historical flags without verification.

The `tuning-v2` profile uses one data-rich user, the full Dashboard scope, one
deterministic Broker, one deterministic Asset, and one deterministic FX pair.
Every non-`all_data` dataset is measured at 3M/6M/1Y across all detail levels;
temporal analyses use 3M/1Y across all detail levels. New semantic datasets are
tagged as a separate comparison cohort so stable V1-to-V2 prompt keys remain
honest.

The probe creates an immutable source snapshot from the local production
database, launches a lifespan-disabled API on an independent copy, and verifies
that the source snapshot's primary SQLite file remains unchanged. A concurrently
running production server may still change the original database independently;
that drift is recorded separately.

Each timestamped run contains:

```text
real_prompt_probe/<run_id>/
├── prompts/
├── canonical/
├── metrics.json
├── summary.md
├── run_manifest.json
└── failures.json
```

`metrics.json` keeps canonical JSON measurements as diagnostics, but the primary
decision metric is always the content reread from the final rendered prompt file.
Canonical payload files are not retained by default; use `--keep-canonical` only
when debugging a specific case.

## 🛑 Validation Errors

AI Export validates its structural definitions with explicit `if … raise` checks that raise
typed exceptions, never with `assert`. Python strips `assert` statements when it runs with
optimizations (`python -O`), so an `assert` guard would vanish exactly where a corrupted
catalog must still be stopped. The typed guards stay active in both modes. The default
registries are built when `runtime_service.py` is imported, so an invalid definition stops
the import of the API application before any request is served.

Paths below are relative to `backend/app/services/ai_export/`.

| Definition | Typed error (subclasses) | Source |
| ---------- | ------------------------ | ------ |
| Component declarations and registry: duplicate IDs, unknown or cyclic dependencies, declared catalog size | `ComponentSpecError`; `ComponentRegistryError` (`DuplicateComponentIdError`, `UnknownComponentError`, `ComponentDependencyCycleError`) | `components/spec.py`, `components/registry.py`, `components/catalog.py` |
| Domain component fragments: Portfolio/Broker and Asset/FX sizes, placeholder replacement, unique Asset/FX IDs | `PortfolioBrokerRegistryError`, `AssetFxRegistryError` (each with `DuplicateReplacementComponentIdError`, `MissingPlaceholderComponentError`, `PlaceholderMetadataMismatchError`) | `components/portfolio_broker_registry.py`, `components/asset_fx_registry.py` |
| Dataset declarations and registry: duplicates, unknown datasets or components, domain mismatches, public and total dataset counts | `DatasetSpecError`; `DatasetRegistryError` (`DuplicateDatasetIdError`, `UnknownDatasetError`, `UnknownDatasetComponentError`, `DatasetComponentDomainMismatchError`) | `datasets/spec.py`, `datasets/catalog.py` |
| Analysis declarations and registry: duplicates, unknown datasets, domain mismatches, suggestion visibility, public analysis count | `AnalysisSpecError`; `AnalysisRegistryError` (`DuplicateAnalysisIdError`, `UnknownAnalysisError`, `UnknownAnalysisDatasetError`, `AnalysisDatasetDomainMismatchError`, `AnalysisSuggestionVisibilityError`) | `analyses/spec.py`, `analyses/catalog.py` |
| Indicator temporal policy: one row per bucket detail level, each covering every Signal temporal class | `IndicatorPolicyError` | `temporal/policy.py` |
| Detail-level mapping: `DetailLevel` to `BucketDetailLevel`, total in both directions | `DetailLevelMappingError` | `dependencies.py` |

Composition applies the same discipline per request. `Composer` (`composer.py`) raises
`UnsupportedDetailLevelError` for a detail level a dataset does not support, and
`DatasetVersionMismatchError` or `AnalysisVersionMismatchError` for an explicit version that
differs from the registry; all three derive from `ComposerError`. The runtime maps the version
errors to `409 version_mismatch` and the detail-level error to `422 selection_not_applicable`
with `reason_code` `unsupported_detail_level`. A required component whose prices exceed one request's
budget (`BulkTooManyDaysError`, Z-25) is the same 422 with `reason_code` `too_many_price_days`
(J-50): a shorter period brings it back within reach, so the panel says so. A `BuildContext` whose bucket plan does not match
its scope raises `BuildContextScopeError` (`dependencies.py`).

The guards add no identity of their own: component, dataset, and analysis IDs, their versions,
and the canonical catalog ordering stay as declared. `./dev.py test services ai-export` runs
`test_ai_export_structural_invariants.py`, which breaks the catalog-size, unique Asset/FX ID,
indicator-policy, and detail-level-mapping guards one at a time in a fresh interpreter, with
and without `-O`, and expects the typed error each time.

## 🚨 Failure and Partial-Success Semantics

| Situation                                         | Result                                                                                                             |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Required component raises                         | Whole snapshot fails with `503 snapshot_source_failure`; too many days of prices: `422`, `too_many_price_days`.        |
| Optional component raises                         | Component omitted; diagnostic remains internal.                                                                    |
| Required dataset component raises                 | Analysis fails closed.                                                                                             |
| Optional dataset has a required-component failure | Entire optional dataset is skipped.                                                                                |
| Builder returns an empty valid payload            | Section remains successful and included.                                                                           |
| An eligible asset has no price series (no stored price up to the period end, stored prices in mixed currencies, or prices stored only before the period) | Section stays successful; the asset is listed in `uncovered_assets` with its `reason_code` (a single Asset: a `reason_code`, with a `null` `currency` except for `no_price_in_period`), never a `503`. |
| Analysis facts fail applicability                 | `422 selection_not_applicable`.                                                                                    |
| Signal result is `unavailable` or `failed`        | Only that indicator instance is omitted.                                                                           |
| Signal result is `ok` or `partial`                | Indicator is exported with its available canonical series.                                                         |
| FX warm-up dates precede source history           | Missing prefix dates are skipped; available observations and calculable Signal are returned with coverage warning. |
| No FX rate exists on or before snapshot date      | Snapshot fails with a typed source reason.                                                                         |
| Contract identity differs                         | `409 version_mismatch`; no fallback.                                                                               |

Signal omission is intentionally narrower than component failure: one
non-calculable indicator does not remove sibling indicators, the technical
component, or unrelated datasets.

## 📎 Frontend Clipboard Boundary

Frontend flow:

1. load and validate catalog compatibility;
2. submit selected V1 IDs and versions;
3. validate snapshot identity and analysis contract;
4. render safe deterministic text;
5. write through the shared writer (`writeTextToClipboard`, `lib/utils/clipboard.ts`): the Clipboard API, then the
   textarea copy when the API is missing or refuses.

Clipboard transport changes only how the same final prompt is copied. It never
switches builders, serializers, financial logic, sampling, or contract versions.
No network request to an AI provider occurs.

The options panel decides what is requested and when the copy happens
(`AiExportMenu.svelte`, `AiExportOptionsPanel.svelte`, `aiExportOptions.ts`,
`aiExportMemory.ts`):

- **Request context**: each page sends the end of its own date range as
  `snapshotAsOf`, and `resolveAiExportPeriod` counts the AI period back from it
  (`3m`/`6m`/`1y` subtract calendar months, clamped to the month end; Custom takes a
  positive number of days, weeks, months, or years). The Dashboard always sends its
  explicit owned-Broker set (`getOwnedBrokers`: `OWNER` role with a share above 0 or
  unset, narrowed by the Broker filter), so the backend never widens a Portfolio
  request. The Broker page sends its `broker_id`. Asset and FX pages send no
  `broker_ids`, so the backend scopes them to the Brokers the user owns, by the
  same rule, each at the user's share (78 L10b); a user who owns none gets the
  market-only selections, and a `422` `no_owned_brokers` for the others.
- **Defaults**: Dashboard `portfolio.pac_planning`, Broker `broker.review`, Asset
  `asset.market_analysis`, FX `fx.pair_analysis`; detail `standard` when the
  selection supports it (`resolveDefaultDetailLevel`); period `3m`.
- **Response language** follows the interface locale
  (`aiExportResponseLanguageFromLocale`: English, Italian, French, or Spanish); the
  panel has no language control.
- **Applicability** is not pre-checked: the panel lists every compatible selection of
  the domain, and a runtime `422 selection_not_applicable` surfaces as an error toast.
- **Size gate**: the estimate is `ceil(UTF-16 code units / 4)`. Above 20,000 the
  severity is `warning`, from 60,000 `large` (`AI_EXPORT_TOKEN_WARNING_THRESHOLD`,
  `AI_EXPORT_TOKEN_LARGE_THRESHOLD`). A `normal` prompt is copied at once; otherwise
  the panel shows the final size with **Use Compact** (hidden on Compact) and
  **Copy Anyway**. Copy Anyway stores the options fingerprint, so the same options
  copy without asking while the draft lives.
- **A refused copy** (testlist of 25/11): the browser may refuse to write, most often because the window is no longer
  the active one when the answer arrives. The prepared text and its context stay, and the panel offers **Copy the ready
  text** (`ai-export-copy-ready`), whatever the size: it copies that text, with no new request. The error
  (`AiExportClipboardUnavailableError`) carries a `reason`: `not_focused` (the document had no focus) gets its own
  message, `refused` keeps the permission one. A change of the options drops the ready text.
- **Progress**: while it prepares, the panel shows the client's real steps as text, with a bar that only moves
  (`prefers-reduced-motion`: it stands): `request` (the server computes the snapshot), `render` (the prompt is written),
  `copy`. `prepareAiExport` reports the first two through `onstep`; the copy is the menu's. The server reports no finer
  step, so none is invented and no percentage is shown.
- **Draft memory**: options, the notes draft, and that fingerprint are kept per
  memory key (`portfolio`, `broker:<id>`, `asset:<id>`, `fx:<slug>`) in an in-memory
  cache mirrored to `sessionStorage` (`lf_<userId>_ai_export_session_<key>`) for 10
  minutes (`AI_EXPORT_MEMORY_TTL_MS`). A client-session transition (logout or a new
  login) clears them together with any legacy `localStorage` draft; an expired
  draft, or one the current catalog or domain no longer accepts, falls back to the
  defaults.

## 🧭 Localized Additional Data Guidance

For Request Analysis prompts, the frontend renders only the catalog suggestions
declared by that Analysis and not already present in the manifest. Each block
contains:

- localized public dataset label and description;
- localized reason;
- localized LibreFolio UI path;
- recommended period and detail;
- required/optional status;
- no internal dataset ID.

The renderer does not decide which financial or technical data is useful; it only
presents the backend contract.

## 🔗 Related Documentation

- [AI Export Overview](ai_export_snapshot.md)
- [Technical Sampling](ai_export_sampling.md)
- [Probe Workflow & Review](ai_export_probe_workflow.md)
- [Signal Plugin Guide](signal_plugin_guide.md)
