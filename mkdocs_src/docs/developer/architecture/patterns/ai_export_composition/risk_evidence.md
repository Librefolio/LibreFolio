# 🛡️ Drawdown and Risk Evidence

The components on this page carry risk facts into a prompt: drawdown, concentration, tail loss, correlated pairs, recent
volatility, and the evidence a single task needs. Each reuses the results or the primitives of the Risk engine and
of the other engines, never a math of its own.

## 📉 Drawdown Risk Context {: #drawdown-risk-context }

The `drawdown_summary` components of the portfolio, the broker and the asset expose the canonical Risk
`drawdown_summary` analytic without re-deriving any math. They are optional in `portfolio.overview_and_history`,
`broker.overview_and_history` and `asset.position_and_history`, and required in `asset.market_history`. Every payload is produced by
delegating to `RiskService.execute(... drawdown_summary ...)`; the drawdown magnitudes, episode dates, and coverage are
never recomputed from AI Export NAV buckets.

Scope and basis are typed per domain:

| Component                    | Risk scope                                                           | Basis                    | Currency                             |
| ---------------------------- | -------------------------------------------------------------------- | ------------------------ | ------------------------------------ |
| `portfolio.drawdown_summary` | the export's brokers, an owner's share of each (`export_risk_scope`) | TWRR / `historical_twrr` | build target currency                |
| `broker.drawdown_summary`    | the selected broker, whole (`export_risk_scope`)                     | TWRR / `historical_twrr` | build target currency                |
| `asset.drawdown_summary`     | single Asset                                                         | native `price_only`      | asset observed native price currency |

### 🎯 One Scope, One Basis

- **One scope function.** `export_risk_scope` (`components/payloads/portfolio_broker.py`) builds the Risk scope of a
  Portfolio or Broker export, for the drawdown and for the [Risk Evidence](#risk-evidence), so the two can never measure
  different brokers. It always passes the export's brokers, never `broker_ids=None` (which Risk reads as every
  accessible broker), and applies the ownership share for a Portfolio export, never for a Broker one.
- **Asset basis.** It is the asset's native observed price currency (declared dependency on `asset.market_snapshot` →
  `observed.native_price.code`), matching the technical `price_only` / `price_only_close` semantics rather than the
  portfolio target currency. With no native observation, the component returns an explicit `unavailable` payload,
  never an approximation.
- **Full history.** The three `*.drawdown_summary` components ignore the requested period start and run over the full
  available history up to the snapshot date. A short AI period therefore still carries the true historical peak.

| Scope | History starts at |
| --- | --- |
| Asset | the first stored price (`date.min`) |
| Portfolio, Broker | the earliest accessible transaction in their Broker scope, or the period start when that is earlier |

There is deliberately **no FX-pair drawdown** component: an FX rate is not a peer-relative wealth path. There is no
standalone recovery analysis either; the output publishes `maximum_drawdown_recovery_status` (`no_drawdown` /
`recovered` / `open`) and the recovery date.

### ⚠️ Failures and Total Loss

If the Risk result is `unavailable`/`failed` (or the call raises), the component still builds an `unavailable`/`failed`
payload with a machine-readable `reason_code`, so an optional analysis section never fails closed.

A total loss (a current drawdown of −1) is not a failure:

- An `ok` or `partial` `*.drawdown_summary` payload may leave `remaining_to_peak_ratio` `null` when
  `current_drawdown_ratio` is −1 or below, and only then: no finite gain recovers it.
- Every other metric stays, and Risk's `total_loss_no_recovery` warning travels in the payload's `warnings`
  ([The Drawdown Episode](../../../backend/risk/architecture/plugin_contract.md#drawdown-episode)).
- Positive prices, or a TWRR above −1, reach −1 only through float rounding.

`COMPACT_COMPONENT_VERSIONS` lists versions 1 and 2 of the broker and asset drawdown summaries and of the snapshot
below, versions 1 to 3 of `portfolio.drawdown_summary`, and the compact renderer prints the `null` as `null`
([Snapshot Data Tables](snapshot_tables.md#snapshot-data-tables)).

### 📋 The Per-Asset Drawdown Snapshot

PAC Planning also uses `portfolio.asset_drawdown_snapshot`. It reuses the Portfolio's already-loaded observed
native-price series and the canonical `drawdown_episodes` primitive to publish one compact row per eligible Asset:

- current Drawdown, maximum Drawdown, maximum-episode recovery status, remaining-to-peak;
- basis, observation count, available range, coverage, and data-quality status.

It exports no Drawdown history. Each per-Asset return comes from `float_price_return()` (`financial_math/returns.py`)
on the Decimal closes, the function that builds the Risk series, so a row and `asset.drawdown_summary` agree on the
same closes.

- **Total loss.** A row with `current_drawdown_ratio` at −1 or below keeps its other metrics with
  `remaining_to_peak_ratio` `null`. A row has no `warnings` field, so that `null` alone marks the total loss.
- **A refused series.** When `drawdown_episodes` refuses an Asset's series (a one-step fall of more than about 2⁵³×,
  for example, takes the float wealth to 0), that row alone becomes `failed` with `risk_execution_error` and no
  metrics. The failure is logged, and the other rows and the section are kept.
- **Our error.** As for an undeclared Risk failure
  ([Result Statuses](../../../backend/risk/architecture/request_flow.md#statuses)), it is reported as ours, never as a verdict on the
  data.

Unlike the `*.drawdown_summary` sections, this snapshot is window-relative: it reads only genuine observed prices
(backward-filled points excluded) inside the requested AI period, reports coverage against the requested days, and is
`partial` when the observations do not span the whole period.

## 🛡️ Risk Evidence {: #risk-evidence }

`portfolio.risk_evidence` is an internal dataset, required by `portfolio.protection_strategies` and
`portfolio.market_regime` beside `portfolio.overview_and_history`. Its three components
(`ai_export/components/risk_evidence.py`) copy the results of two `RiskService.execute` calls, each cached for the
request: one on today's holdings, one on the portfolio's own history. They compute nothing; the pairs are a selection of
the correlation matrix.

| Component | Risk analytic | What it carries |
| --- | --- | --- |
| `portfolio.risk_concentration` (version 2) | `risk_contribution` | per held asset (its brokers summed): weight and share of the volatility of today's holdings; that annualized volatility (`todays_holdings_volatility_ratio`), the effective number of positions, the diversification multiple, the cash and excluded weights |
| `portfolio.tail_risk` (version 2) | `historical_var`, 95 %, 30 calendar days | two rows, `portfolio_history` and `todays_holdings`, each with the loss of a bad month (VaR and CVaR, positive numbers), the worst 30-day window with its dates and signed return, the number of overlapping windows |
| `portfolio.correlated_pairs` (version 1) | `correlation`, default parameters | among the holdings whose absolute risk share reaches 2 %, the pairs correlating at 0.8 or more (at most 8, highest first) and the 3 least correlated other pairs; the thresholds and counts considered, so an empty list reads «no pair reaches the threshold» |

### 👥 The Two Rows of a Portfolio Measure {: #portfolio-rows }

Every measure of the whole portfolio, the bad month here and the [recent volatility](#recent-volatility) below, has one
row per entry of `PORTFOLIO_ROWS`, the one place that lists them. Each row names what it is measured on (`measured_on`)
and has its own status, measured window and observations.

| `measured_on` | Risk mode | The question it answers |
| --- | --- | --- |
| `portfolio_history` | `historical`: the time-weighted return, with the holdings and cash of each day | what the portfolio went through |
| `todays_holdings` | `current_composition`, `current_buy_and_hold`: today's holdings, as if held for the whole window | what could happen now |

- **Why both.** After a large purchase, sale or deposit the two are far apart, and the analyses ask whether to act now.
  The prompt's «Risk measures» rule tells the AI to decide on `todays_holdings`, and to quote each row by its name.
- **Neither stands in for the other.** Cash below zero makes Risk refuse today's holdings while the history is measured;
  a young portfolio can lack the history. The missing row has a `reason_code` and no figures.
- **A portfolio younger than the window** is measured from its own start: no warning says so, the row's
  `analyzed_start` and `n_observations` do. Fewer than 20 thirty-day windows give `insufficient_history`.
- **A loss of 0 is measured.** Risk counts a gain as a loss of zero, so a rising market gives a bad month of 0 %; the
  worst window's signed return says whether any window lost.
- **`window_shortened_by`** names holdings, so the history's row never has it. `composition_as_of`, the day of today's
  weights, stands once in the section.

!!! example "Shares bought two months ago"

    A portfolio almost all in cash buys shares 60 days ago. The bad month is 0.7 % on `portfolio_history` and 5.8 % on
    `todays_holdings`.

### 🗓️ Holdings and Window

- **The risk shares and the pairs are on today's holdings only**: they say where the risk sits now.
- **The Dashboard's Risk tab** measures its bad month on the portfolio's history over the Dashboard period, so its figure
  can differ from both rows; the prompt says so.
- **Twelve months up to the end of the export period**, whatever the period chosen: the same day twelve calendar months
  before (`datetime_utils.months_before`, the rule of the «1 year» presets). The components declare `AS_OF`, the
  dataset too: the window is their own, not the AI period.
- **A holding quoted only recently shortens the window for every holding**: the joint calendar starts on the first day
  all of them have a price. The measures on today's holdings carry the requested and the measured window and the holdings
  that shortened it (`window_shortened_by`, from Risk's `short_history` warning).
- **A holding with no usable price** leaves the measures on today's holdings and is listed in `excluded_assets` with its reason. It weighs
  as cash would, at zero risk, and is counted in `excluded_weight_ratio`, never in `cash_weight_ratio`.

### 💶 Cash and Scope

- **The cash share is the true cash**: the scope's cash over its net worth, read from the same report as the summary
  (`PORTFOLIO_REPORT_RESOURCE`). It equals the summary's `cash_total`, and the Liquidity slice of the allocations to
  the digit whenever no cash is in transit (the slice adds it).
- **Not Risk's residual.** Risk's `cash_weight` is the residual at zero risk (1 − Σ weights of the holdings with a
  series), which also holds the excluded holdings and the value in transit.
- **An overdraft.** The cash share can be negative: then Risk refuses the measures for the composition, unless value in
  transit covers it. A report that cannot be read fails this section alone (`cash_share_unavailable`).
- **The scope** is the export's brokers, the scope of the positions printed beside it, with the ownership share of
  every Portfolio section: `export_risk_scope`, the same function as the drawdown's. The Dashboard's Risk tab measures
  the whole portfolio.

### 🔗 Pairs, Statuses and Units

- **Never a failed snapshot.** A required component that raised would fail the whole snapshot, so a Risk refusal
  (`insufficient_history`, a composition outside the contract) is an `unavailable` section or row and a Risk error a
  `failed` one, with its `reason_code` and no figures. The validators forbid figures on those statuses and require them on `ok`
  and `partial`.
- **Pairs, not the matrix.** Models ignore an N×N correlation matrix, and grouping holdings would be a new calculation
  for `financial_math/`.
- **Holdings compared by risk share.** A correlation has no scale, so the holdings compared are those whose risk share,
  in absolute value, reaches 2% (a negative share is a hedge already held), not those that weigh most.
- **Listing rules.** Pairs are listed with the larger risk share first. A pair listed as high is not repeated among the
  low ones; a pair with an undefined correlation (a flat series) is left out, with the `flat_series` warning.
- **Too few holdings.** Fewer than two holdings above the threshold is an empty selection with its normal status, not
  a missing measure.
- **No fall-back.** The risk shares come from `risk_contribution`: without them the section is `unavailable`
  (`risk_shares_unavailable`), with no fall-back to the weight. A correlation prints as a number between −1 and 1,
  never as a percentage.
- **Percentages only**, with their base written in the payload (`weight_basis`). On today's holdings: shares of the net
  worth of the scope, cash included, with cash, value in transit and the excluded holdings at zero risk. On the history:
  shares of the portfolio's value at the time, never an amount on today's net worth.
- **Printed names.** The renderer prints them under names that say what they are: `value_at_risk_loss_percent`,
  `expected_shortfall_loss_percent`, `worst_window_return_percent`, `risk_share_percent`
  ([Snapshot Data Tables](snapshot_tables.md#snapshot-data-tables)).

## 🌡️ Recent Volatility {: #recent-volatility }

`portfolio.volatility_evidence` is an internal dataset with one component, `portfolio.recent_volatility`
(`ai_export/components/recent_volatility.py`, version 2), for `portfolio.market_regime` («Market Regime and Risk
Management») only: no other analysis reads it, so the protection prompt is unaffected. It puts the recent volatility of
the portfolio and of each holding beside that of a long window, and computes nothing: Risk annualizes every figure with
the observed factor of its window.

```mermaid
flowchart LR
    Y["risk_contribution, 12 months<br/>(the risk evidence's call, memoized)"] --> C["portfolio.recent_volatility"]
    M["risk_contribution, recent window"] --> C
    HY["historical_kpi on the history, 12 months<br/>(the risk evidence's call, memoized)"] --> C
    HM["historical_kpi on the history, recent window"] --> C
    AY["asset_set_kpi, 12 months"] --> C
    AM["asset_set_kpi, recent window"] --> C
    E["asset_eligibility, both windows<br/>(each holding's quotes and reasons)"] --> C
```

- **Two windows.** The long one is the risk evidence's 12 months; the recent one the last
  `RECENT_VOLATILITY_WINDOW_DAYS` (60) calendar days up to the end of the export period. Each of the six measures (the
  portfolio's two rows and the holdings, long and recent) states in `windows` its status, requested and measured range,
  observations and annualization factor.
- **The portfolio has the [two rows](#portfolio-rows)** (`portfolio_rows`), each with its own pair of figures and its own
  verdict on whether they compare.
- **`todays_holdings` reads `risk_contribution` in both windows**: today's weights over the net worth, cash at zero risk,
  held fixed over the window, so a change between the two comes from the prices. Its long figure is
  `todays_holdings_volatility_ratio` of `portfolio.risk_concentration`, to the digit.
- **`portfolio_history` reads `historical_kpi` in `historical` mode**, the Risk tab's volatility. It also moves with
  purchases, sales and deposits, so the prompt tells the AI not to read the market's phase from it.
- **Not the «current composition» KPIs.** In that mode `historical_kpi` and `asset_risk_return` measure another thing:
  the same weights left to drift (buy and hold).
- **Each holding reads `asset_set_kpi`**, its own series on the set's joint calendar, and Risk's eligibility verdict
  for each window (`RiskService.asset_eligibility`): its real quotes and the reasons.
- **Eligibility reasons.** A blocking reason (`no_price_history`, `no_prices`, `too_few_quotes`, `missing_fx`, `zero_price`) withholds
  that cell; `starts_late` and `stale_at_end` keep the figure and annotate it. Without this, a fund quoted weekly would
  read carried prices on the other days and look measured on every day of the window.
- **Comparable by length.** A pair is comparable when both windows are measured and the long one spans at least
  `COMPARABLE_LONG_WINDOW_MULTIPLE` (3) recent windows: the long window contains the recent one, so a short long window
  cannot move. A holding whose stored prices start late (newly listed, a manual asset, a provider with little history)
  shortens the windows for every holding.
- **The reading threshold travels with the window.** `NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS` binds the
  recent window to the relative difference under which the two figures read as the same (25 % at 60 days, a third at
  30). It estimates the noise of the recent figure, printed as `noise_reading_threshold_percent`, not a measurement.
- **Never a failed snapshot**, as in the risk evidence: a Risk refusal is `unavailable`, a Risk error `failed`, with a
  `reason_code`. The renderer prints the volatilities as `*_volatility_annualized_percent`.

!!! example "Reading the threshold"

    The long window gives 10.0 % and the recent 60-day window 12.0 %. The difference, relative to the long figure, is
    20 %, under the 25 % threshold for 60 days, so the two figures read as the same volatility. A recent 13.0 % (30 %
    higher) reads as a rise.

## 🧾 Task-specific Evidence Components

Deterministic evidence components give the analyses concrete evidence; each reuses existing engine outputs and never
forecasts:

| Component (public dataset)                           | Evidence                                                                                                                                 | Honesty rule                                                                                                                                                                                  |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `portfolio.income_timeline` (`portfolio.overview_and_history`, optional) | dated realized `DIVIDEND`/`INTEREST`/`REWARD` timeline, ownership-share aware, FX-converted with provenance                              | realized ledger rows only; missing rate keeps native amount with `conversion_reason`, never coerced to zero; no coupon forecast                                                               |
| `broker.concentration_context`, `broker.concentration_comparison` (`broker.overview_and_history`; the comparison optional) | allocation-by-type/sector/geography/currency slices plus HHI-points and largest-position weight, optional broker-vs-portfolio comparison | slices/HHI read verbatim off the report; explicit coverage/unknown buckets; no row identifiers                                                                                                |
| `broker.cost_efficiency` (`broker.overview_and_history`) | recorded fees, taxes, total costs, contributor categories, BUY/SELL turnover, average NAV and other denominators, plus explicit ratios   | recorded zero, unavailable, and not applicable stay distinct; formulas/operands/unit/coverage are exported; trading/FX/other subtypes stay unavailable when the source does not classify them |
| `fx.timing_context` (`fx.market_and_exposure`) | observed period min/max, range position, distance-to-extreme, realized volatility, partial-history flag                                  | observed genuine rates only; no forecast/predictive band; flat/empty range → `range_position_unavailable_reason`; neutral-scenario user inputs surfaced through `missing_user_inputs`         |

Each evidence component complements — never replaces — the aggregates beside it. For
example, `portfolio.income_timeline` uses the same `(start, end]` window as `portfolio.flows_income`, so they cannot
contradict each other.

### 💰 Income and Costs

`portfolio.flows_income` (version 2) has two lists of `EffectRow`, each row with a `code`:

- `income_effects` holds the income rows (category `Income`);
- `fx_on_cash_effects` holds each broker's exchange result on foreign cash, one row per broker, recognized by the code
  `fx_on_cash`. It is not income: it belongs to the period's other result, so it stays out of `income_effects` and of
  `period_income`. The two lists never repeat a row.

`portfolio.income_timeline` and `broker.cost_efficiency` read ledger rows and count each broker at the
report's share (`native_cash.effective_share()`): an owner's `share_percentage`, the whole broker when none is
recorded, the whole broker for an editor or a viewer.

- **`portfolio.income_timeline`** (version 4) keeps every income amount with its
  sign, so an older negative correction lowers the income exactly as it lowers the report's `period_income`.
- **One income rule.** It reads `financial_math/income.py` (`INCOME_TYPES`, `income_value`): a `REWARD` counts at its
  value on receipt and its row adds `units`, the units received at the same share; `reward_count` sits beside
  `dividend_count` and `interest_count`.
- **No value, no zero.** A `REWARD` with no value fails the section with `income_value_missing`, never a zero.
- **The total is native cash's** (version 4). `summary.target_total` is the sum `native_cash.flows` gives, the
  Dashboard's `period_income` rule, over the same conversions the rows show: each income at the rate of its own day.
  An income with no rate stays out of it, its pair in `missing_fx_pairs`, its row listed in its own currency with
  `conversion_reason`. Example: 10 € and 5 $ with no USD→EUR rate → total 10 €, `missing_fx_pairs` `USD/EUR`.
- **Zero or no total.** A period without income has a total of 0. With income but nothing converted (`UNAVAILABLE`)
  there is no total: a zero would read as «no income».
- **`broker.cost_efficiency`** (version 2) sums BUY/SELL turnover by
  magnitude, multiplied by that share, which it exposes as `ownership_share_ratio`.
