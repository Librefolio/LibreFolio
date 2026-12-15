# 🎯 Focused Technical Projections

Projection components give an analysis a focused, backend-owned view of the technical data, beside the complete
series. This page lists them, then the counts, gaps and broker universes their payloads declare.

The projection components cover:

- technical entity and Signal coverage;
- small uniform per-asset market snapshots;
- broader multi-asset comparison rows;
- aggregate breadth summaries;
- restricted structural-event contexts;
- focused Asset-position and FX-market contexts;
- peak-relative drawdown context delegated to the Risk engine ([Drawdown and Risk Evidence](risk_evidence.md));
- compact per-Asset observed-price Drawdown comparison for PAC Planning;
- task-specific evidence: dated income, broker concentration, broker cost/turnover, and non-predictive FX conversion
  timing.

## 🧮 How Projections Are Built

Projection builders read the same request-scoped price/rate/Signal resources as the complete components. They do not
filter rendered payloads and do not repeat I/O or Signal calculation. Signal/output allowlists, limited-history depth,
and event policies are declared in backend code and tested deterministically.

Complete technical datasets still contain every existing Signal, history row, period summary, latest value, and
selected full-policy event.

## 📈 Daily Return Volatility {: #daily-return-volatility }

Every component that reports a daily return volatility computes it one way, `daily_return_volatility` in
`technical_shared/price_series.py`:

1. the simple returns between consecutive observed values of the period (`financial_math.returns.price_return`; no
   carried-forward day);
2. their sample standard deviation (`risk.metrics.sample_standard_deviation`, ddof = 1, the Risk engine's).

| Component | Version | Field |
| --- | --- | --- |
| `portfolio.asset_market_context`, `broker.asset_market_context` | 2 | each asset's `daily_return_volatility_ratio` |
| `asset.position_market_context` | 2 | the asset's row |
| `fx.market_summary` | 2 | the pair's row |
| `fx.timing_context` | 2 | the same pair and period give the summary's figure |
| `fx.returns_volatility` | 2 | each bucket, same sample definition |

It is a daily figure, `None` under two returns. It gives a volatility to a close-only asset, which NATR (it needs
highs and lows) cannot.

!!! example "Sample against population deviation"

    The sample deviation is √(n/(n−1)) times the population one for n returns, so small buckets move most: with two
    returns it is 41% higher, with five 12% higher.

## 💶 Cash per Broker

`portfolio.allocations_cash` (version 3) lists `cash_by_broker`: each broker's cash in the report currency and its
native balances.

- **Source.** The rows are read from the report's own `summary.by_broker` (the Dashboard's broker cards), never
  recomputed. They add up to `cash_total`, an owner's share applied as everywhere in the portfolio.
- **Basis.** `cash_by_broker_basis` names that basis (`user_ownership_share`), because «Export Data» has no domain
  notes. For a co-owned broker the figure is the user's part, while the PAC allocator's «From your Brokers» shows the
  whole account.
- **Cash in transit.** `cash_in_transit` is the cash sent between brokers that has not arrived on the as-of day, read
  from the engine's step of the report history (`series_steps.value_at`), not derived by difference.
- **Where it counts.** It is in no broker's row nor in `cash_total`; the Liquidity slice of `by_type` is `cash_total`
  plus it.
- **Zero or null.** The history omits a zero amount, so the component writes an explicit zero; it is null only when
  the history has no step on that day.

## 📊 Market Rows Declare Their Columns

The four market-context components each have their own row class in `technical_context.py`, all on
`MarketContextRowBase`:

| Row class | Component | Columns |
| --- | --- | --- |
| `TechnicalMarketContextRow` | Portfolio and Broker overviews | each asset's `portfolio_weight_ratio` and NATR |
| `AssetPositionMarketContextRow` | `asset.position_market_context` (version 2) | EMA 20, NATR, ATR and the Bollinger bands |
| `FxMarketContextRow` | `fx.market_summary` | EMA 20, PPO and ROC; no NATR, since a rate has no highs and lows |

Every row also carries the [daily return volatility](#daily-return-volatility), declared on the base.

`_market_context_row` takes the row's class and fills only the columns it declares:

- A column a component does not report is not in its payload, so the renderer never names it on
  `omitted_null_columns` («explicitly unavailable»). This holds even when its signal is computed for the breadth or the
  events and the coverage table lists it as `ok`.
- A declared column that cannot be computed (an EMA 200 on a short history) stays `null` and is still named.
- Every row prints its columns in one order, `MARKET_CONTEXT_COLUMN_ORDER`.

## 🔢 Universe Coverage Counts

Multi-asset technical coverage distinguishes raw period legs from the eligible held universe, so breadth counts are
never overstated:

| Count                            | Meaning                                                                                                          | Unit   |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------ |
| `period_position_leg_count`      | Period `(broker_id, asset_id)` contribution legs before eligibility, including legs fully sold inside the period | legs   |
| `period_contributor_asset_count` | Unique asset IDs across all period legs (broker-deduplicated, includes fully-sold-in-period assets)              | assets |
| `eligible_asset_count`           | Unique currently-held (not fully sold, non-zero end value) assets, broker-deduplicated                           | assets |
| `covered_asset_count`            | Eligible assets with at least one included Signal (subset of eligible)                                           | assets |

Weight ratios use gross absolute open-position value:

- `eligible_portfolio_weight_ratio` sums over all eligible assets;
- `covered_portfolio_weight_ratio` sums over covered assets only;
- `covered_weight_ratio` is their ratio (covered ÷ eligible), and `null` when no weight is eligible: a share of a zero
  total is not 0. A breadth state's `technical_normalized_weight_ratio` is `null` for the same reason.

Single Asset/FX targets are not a universe: they report `selected`/`eligible`/`covered` entity tallies (0 or 1) and
carry no portfolio weight.

### 🚫 Assets Without a Price Series {: #assets-without-a-price-series }

In the price components `portfolio.technical_prices` and `broker.technical_prices` (version 2), `covered_asset_count`
counts instead the eligible assets with a native price series, the rows of `assets`.

- Every other eligible asset stays in `eligible_asset_count` and is listed in `uncovered_assets` (`asset_id`,
  `portfolio_weight_ratio`, `reason_code`, ordered by `asset_id`).
- The payload validator checks both counts against the two lists, with no asset listed twice.

The `reason_code` is decided on the price points the price history returns, never on the asset type, checked in this
order:

| Code | When |
| --- | --- |
| `no_stored_price` | the history returns no point (no price stored up to the period end) |
| `mixed_price_currencies` | the points do not share one currency |
| `no_price_in_period` | every point is carried from before the period (prices are stored, but none inside it) |

A `no_price_in_period` row also carries `currency`, `last_close` and `last_close_date`, the last price stored before
the period. The validator requires the three for that code and `null` for the other two.

A single Asset keeps its section: `asset.ohlc_returns` (version 2) then has a `reason_code`, every bucket empty, and
`latest_close` and `latest_date` `null`. Its `currency` is `null` for the first two codes and stays for
`no_price_in_period`, whose last stored price is the `last_value` of its whole-period [gap](#series-gaps). How these
rows print: [Snapshot Data Tables](snapshot_tables.md#snapshot-data-tables).

## 🕳️ Price and Rate Gaps {: #series-gaps }

A price or rate payload keeps every bucket of its plan, the empty ones included, and each series lists its gaps:

| Field | Where |
| --- | --- |
| `price_gaps` | every series in the `assets` of `portfolio.technical_prices` and `broker.technical_prices`; `asset.ohlc_returns` |
| `rate_gaps` | `fx.rate_ohlc` |

### 📏 What Counts as a Gap

A gap (`SeriesGap`: `start_date`, `end_date`, `calendar_days`, `last_value`, `last_value_date`) is a maximal run of
contiguous empty buckets (no observed point) that holds at least one market-open day.

- **Market-open day.** Monday to Friday and not in the union of the main exchanges' holidays of the
  [Market Calendar](../../../backend/risk/architecture/data_quality.md#market-calendar) (weekends alone after a failed build of that
  table). A weekend or a holiday alone is never a gap.
- **The snapshot day.** A run that reaches the snapshot day (`snapshot_as_of`, the plan's end) is no gap when that day
  is its only market-open day: that is the day's price not yet synchronized, noise on every asset. A historical period
  that ends on a weekday without a price loses that one-day gap too.
- **Merging.** The run's buckets merge into one gap, from the first start to the last end, closed days at its edges
  included.

!!! example "A gap over a holiday weekend"

    Buckets for Friday 1, Saturday 2, Sunday 3 and Monday 4 are empty, and Monday 4 is an exchange holiday. Friday is a
    market-open day, so the run is one gap from the 1st to the 4th, `calendar_days` 4. Had only Saturday to Monday
    been empty, there would be no gap.

### 💾 The Last Value Before a Gap

`last_value` and `last_value_date` are the last value observed before the gap.

- For a gap that opens the period, they are the last value stored before the period: the carried point that opens the
  asset's price points (`price_series_seed()`), or the period's first FX observation when it is carried from before
  the period (`rate_series_seed()`).
- Both are `null` when the history begins inside the period.

A gap is missing data: never a zero, and never proof that the price or rate stayed the same.

### 🧰 Code and Tests

- `series_gaps()` in `components/technical_shared/price_series.py` is pure: it reads the period's observed points, the bucket plan,
  that seed and a holiday set.
- `load_series_gaps()` reads the holiday table through `ensure_market_holidays()` only when some run of empty buckets
  has to be judged.
- The payload validators keep the gaps in date order, apart, never over a populated bucket, with `calendar_days`
  matching the range and the last value dated before the gap.

An asset without a series has no gap, with one exception: a single Asset with `no_price_in_period`, whose whole period
is one gap (when it holds a market-open day) carrying the last close stored before it. In the Portfolio and Broker
components that close sits in the asset's `uncovered_assets` row instead.

The three price components and `fx.rate_ohlc` are at version 2, each with its placeholder in `components/catalog.py`
and its `COMPACT_COMPONENT_VERSIONS` entry. The tests:

| Command | Pins |
| --- | --- |
| `./dev.py test services ai-export-pure` | the rule and the validators |
| `services ai-export` | the builders |
| `api ai-export-unpriced-asset` | assets whose prices all predate the period |
| `front-ai-export unit` | the tables (`snapshotDataRenderer.priceSeriesGap.test.ts`) |

## 🏦 Portfolio Broker Universes

Portfolio financial components distinguish calculation scope, current positions, and period contributors:

| Field                             | Semantics                                               | Period-sensitive |
| --------------------------------- | ------------------------------------------------------- | :--------------: |
| `scoped_broker_count`             | Brokers selected after access validation                |        No        |
| `broker_scope`                    | The same selected Broker universe, rendered as B# refs  |        No        |
| `position_broker_count`           | Brokers with current open positions at `snapshot_as_of` |        No        |
| `period_contributor_broker_count` | Brokers represented by performance contribution rows    |       Yes        |

The Portfolio Engine always runs over the full scoped set. A Broker with no current position remains in scope. A
historical contributor can appear in the period count without appearing in the current-position count.
