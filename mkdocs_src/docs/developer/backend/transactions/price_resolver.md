# 📈 Price Resolver — the single valuation-mark source

`backend/app/services/financial_math/price_marks.py` answers the one question every engine needs — *what is the
per-unit mark of asset X on day D?* — with a single daily model. Charts, valuation (NAV) and metrics (MWRR/TWRR/ROI)
all read the **same** numbers. The module belongs to the [financial math layer](../financial_math/index.md).

The resolver is **the only valuation path**: there is no market-only fallback cascade. A price that reaches a report
came through here. A holding the resolver cannot mark at all is counted at its book cost, never at a price (see
[No observation: valued at cost](#valued-at-cost)).

## 🪜 The daily model

Per asset, per day `D`, `AssetPriceSeries.resolve(D)` returns a `ResolvedMark` whose `source` comes from a four-tier
ladder:

| Tier | `MarkSource` | Meaning |
|------|--------------|---------|
| 1 | `MARKET` | An asset-system price (`price_history.close`) exists on `D` — the exact real quote |
| 2 | `TRADE_AVG` | No quote, but same-day TRADE observations exist — average of their unit prices (`BUY`/`SELL` rows, or [transfer cost estimates](#transfer-cost-estimate)) |
| 3 | `CARRIED` | Otherwise, the last observation ≤ `D` carried forward (LOCF; market- or trade-origin) |
| 4 | `MISSING` | Nothing on or before `D` — `unit_price = 0`, `currency = None` |

Construction collapses the observation stream to **one value per day** first: a MARKET quote wins the day; otherwise
same-day TRADE observations are averaged. Queries are O(log n) via `bisect`.

`MISSING` is the resolver's last word, not the holding's: the portfolio engine counts a held position of known cost at
that cost instead (see [No observation: valued at cost](#valued-at-cost)).

## 📏 Staleness and the `estimated` flag

Two orthogonal flags ride on every mark; do not conflate them:

- **`price_backward_fill`**: `None` for an exact same-day observation, a `BackwardFillInfo` (`actual_rate_date` +
  `days_back`) when the value was carried forward. It is the staleness contract FX and asset pricing share, so the
  frontend draws the "value fades with age" line for free.
- **`estimated`**: `True` whenever the value did **not** come from a real asset-system quote, i.e. it is
  TRADE-derived, *whatever its freshness*. A real quote carried forward is **stale but not estimated**; a fresh trade
  mark is estimated but not stale.

## 🕯️ Intraday range: `open` / `high` / `low`

`PriceObservation` and `ResolvedMark` carry three optional fields, `open`, `high` and `low`, on the same market
×`quote_base_quantity` scale as the close. They are filled only on an **exact `MARKET` day whose `price_history` row
has all three**:

| Mark | `open` / `high` / `low` |
|------|-------------------------|
| `MARKET`, full triple in `price_history` | The row's values |
| `MARKET`, one or two of the three missing | `None` — a partial triple counts as no range; an extremum is never guessed |
| `TRADE_AVG` | `None` — a trade has one unit price, no intraday range |
| `CARRIED` | `None` — nothing traded that day, and the range of an earlier day is never carried forward |
| `MISSING` | `None` |

`latest()` never carries a range either.

**How the range enters.** `build_asset_price_series(ohlc_by_date=…)` takes an optional map `date → (open, high, low)`
for MARKET days already in `price_rows`; a day left out has no range. It is a separate argument, not a wider
`price_rows` tuple, so the other caller (`lots_analysis_service.py`) keeps the `(date, close, currency)` shape.

**Who asks for it.** Only the portfolio engine (`financial_math/portfolio/engine.py`), for a run with
`include_candles=True`, which `POST /api/v1/portfolio/report` requests through `include_pnl_candles`. The engine builds
the map from the `price_history` rows it already loads, with no extra query.

The Growth chart asks for candles lazily, when the user switches to the P&L **Candles** submode and no candles are
loaded yet, on the Dashboard or a broker page ([Portfolio Growth Chart](../../../user/dashboard/charts.md#portfolio-growth-chart)). A failed request is
asked again at most three times, 2, 4 and 8 s later
([Lazy sections after a failure](../../frontend/state/domain-state.md#lazy-report-retry)).

**One synthetic P&L candle per day:**

- each held asset with a range contributes its value at `open`, `high` and `low`; an asset without one contributes a
  flat value (open = high = low = close);
- `offset = total_pnl − Σ close`, and the candle is `offset + Σ open`, `offset + Σ high`, `offset + Σ low`, closing at
  `total_pnl`. The offset absorbs cash, the capital baseline and in-transit value;
- a day on which any held asset is `MISSING` gets no candle at all.

## 🧊 Design contract

- **Two layers.** `AssetPriceSeries` is a *pure, synchronous, immutable* calculator built from pre-normalized
  observations: no I/O, no DB, no async, no FX, so engines can query it and trust it. The async caller acquires the
  data once per calculation and feeds it through `build_asset_price_series()`. It mirrors the load-once / query-sync
  shape of `FxRateResolver` (`financial_math/lots/conversions.py`).
- **Never for realized / cost basis.** The mark is for *open-position valuation* and the price line only. Realized P&L
  and cost basis always come from the actual transaction prices.

### 💱 Native currency, conversion in the engine {: #native-currency }

Every observation stays in its own native currency, and each `ResolvedMark` carries that `currency`. The consuming
engine converts to the reporting currency **at the valuation date**: a carried mark translates at the day it is read,
or a foreign holding would freeze a stale FX.

Trade unit prices are lifted to the qbq axis (`× quote_base_quantity`), so a qbq=100 bond lands on its ~100 par axis
alongside market quotes.

The portfolio engine takes the rates from `fx_rate_map`, preloaded once per calculation by `_preload_fx_rates()`
(`financial_math/portfolio/engine.py`) with a single `unit_rate_steps()` call: the rates of `convert_bulk()` kept as
steps (see [FX Architecture](../fx/architecture/rate-reads.md#unit-rate-steps)).

### 📥 What feeds it {: #what-feeds-it }

`build_asset_price_series` takes:

- MARKET observations from `price_rows` (`(date, close, currency)`; `close` is already per-qbq and is not re-scaled),
  with their optional intraday range from `ohlc_by_date`;
- TRADE observations from `BUY`/`SELL` rows with an amount (`|amount| / |quantity|` in the transaction currency);
- the [transfer cost estimates](#transfer-cost-estimate).

Split-linked rows are skipped.

**An `ADJUSTMENT` is never a price**, incoming or outgoing, with or without a cost basis: its `cost_basis_override` is
a cost, often the position's average cost, not what the asset was worth that day. One that takes units out has no
value at all. Market quotes and `BUY`/`SELL` trades mark an asset; an incoming `TRANSFER` does only as an estimate.

### ✂️ Price units and splits {: #price-units-and-splits }

A market quote is read in the units of its own day; a split moves the quantity. The engine values a holding as
quantity × mark, and the quantity changes at a split only through the `ADJUSTMENT` rows linked to the SPLIT event, on
the split's date.

The split ratio restates only a trade-derived mark (`LAST_TRADE_PRICE`, `_cumulative_split_ratio()` in
`financial_math/portfolio/daily_state.py`), never a market quote. So a provider that stores closes already adjusted
for later splits undervalues every day before a split by its ratio. The day of the split shows a jump that is not a
flow: the TWRR jumps and a false loss appears before it.

!!! example "A split-adjusted provider"

    Yahoo Finance's `Close` is split-adjusted even with `auto_adjust=False`
    ([Yahoo Finance — Limitations](../assets/provider_yahoo_finance.md#limitations)). 10 AAPL on 28 August 2020 count
    10 × 124.8 = 1 248 instead of 4 990; on 31 August, after the 4:1, 40 × 129 = 5 160. From the split on, the numbers
    are right.

This is a known limit. The target is to store as-traded closes, with the readers that need a continuous line (charts,
signals, risk) applying the SPLIT events themselves.

## 🔁 Transfer cost as an estimate {: #transfer-cost-estimate }

`_transfer_cost_estimates()` in `price_marks.py` turns the cost of an incoming `TRANSFER` into a price observation, for
an asset that has nothing else to be priced by yet.

A `TRANSFER` row with `quantity > 0`, a positive `cost_basis_override` and a `cost_basis_currency`, not split-linked,
becomes a TRADE observation at `cost_basis_override × quote_base_quantity`, in `cost_basis_currency` (a `TRANSFER` row
has no amount and no currency of its own). So it is `estimated=True`, `TRADE_AVG` on its day and `CARRIED` after.

**Only before the asset's first real event.** The estimate counts on a day strictly before the earliest of the asset's
market quotes and of every other counted row (non-zero quantity, not split-linked) passed in: `BUY`, `SELL`,
`ADJUSTMENT` and outgoing `TRANSFER`. An `ADJUSTMENT` is never a price, yet it still stops the estimate.

Other incoming legs do not stop it: each one before that day is an observation, and those of one day are averaged like
trades. A quote or a trade is never overridden.

!!! example "A transfer after a quote"

    An ETF quoted 200 up to Friday, bought years ago at 50 and moved between two brokers on Saturday, resolves to the
    carried 200 on Saturday and Sunday, never 50: the old `BUY` and the quote both precede the transfer.

**"First" is computed over the rows the caller passes**, which for both consumers are the scope's: the portfolio
engine's rows of the asset at the brokers in scope, the lots analysis's loaded transactions. An internal transfer
between two brokers of the scope gives no estimate, since its outgoing leg is on or before its incoming one. A leg
from a broker outside the scope does, when nothing of the scope precedes it.

### 📊 What the estimate changes {: #transfer-estimate-effects }

For an asset that arrived only by transfer with a cost basis and has no price source, the estimate replaces the
valuation at cost:

| Reader | At cost (no estimate) | With the estimate |
|--------|-----------------------|-------------------|
| Portfolio valuation (`DailyStateBuilder`) | `ESTIMATED_AT_COST`: book cost, converted at the acquisition day's rate and frozen | `LAST_TRADE_PRICE`: the transfer's unit cost, converted at each day's rate; in `transaction_implied_asset_ids` |
| In-kind capital of the leg (`_transfer_leg_capital()`) | The cost the leg moves in its pool | Its market value on its own day — that same cost, so the transfer stays neutral on its day |
| Dashboard data quality, asset with a provider | `VALUED_AT_COST`, after the 14-day grace from the first acquisition | `TRANSACTION_IMPLIED`, after the same 14-day grace, counted from the transfer's arrival (its first lot movement, as it has no `BUY`/`SELL`; see [Data Quality Banner](../../frontend/data-quality-banner/issue-codes.md#active-issuecodes)) |
| Lots analysis | Days at cost, `CURRENT_PRICE_ASSUMED_AT_COST`, `value_source = ESTIMATED_AT_COST`, no price line | A mark from the transfer day: `value_source = MARKET_PRICE`, price series points with `estimated=True`; a boundary leg's reference resolves `"fallback"` (`REFERENCE_PRICE_FALLBACK`) |

!!! example "Value and P&L follow the rate"

    10 units at 50 USD, report in EUR, USD→EUR 0.9 / 0.8 / 0.7 on three days: value 450 / 400 / 350, P&L 0 / −50 /
    −100, capital 450. Valued at cost, it would read 450 every day.

Tests: `backend/test_scripts/test_services/test_financial_math/test_price_marks_transfer_estimate.py` (pure) and
`backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_transfer_cost_estimate.py` (the engine,
with the example above).

## 🧾 No observation: valued at cost {: #valued-at-cost }

When the series has nothing on or before the day, the portfolio engine does not leave a held position unvalued if its
cost is known. `DailyStateBuilder._value_held_position()` (`financial_math/portfolio/daily_state.py`) asks
`_market_value_for()` first.

On a `MISSING` answer, a position whose average-cost pool is complete in the report currency
(`CostStep.report_complete`) counts at its book cost, `cost_report_for(qty)`: each acquisition converted at its own
date, never at the valuation date. That is a declared estimate, not a price:

| `ValuationResult` field | Value at cost |
|-------------------------|---------------|
| `source` | `ValuationSource.ESTIMATED_AT_COST` |
| `market_value` | The book cost of the held quantity, in the report currency |
| `effective_unit_price` / `effective_currency` | `None` — no price is reported |
| `reference_date` / `reference_unit_price` / `reference_currency` | `None` |
| `stale`, `missing_fx_pair` | `False`, `None` — no price ages and no rate is read |

**Effects.** The position is not missing, so the day's NAV stays complete and its synthetic P&L candle is kept (the
cost counts as a flat value). Its unrealized result is zero: `_add_unrealized_part(..., at_cost=True)` adds nothing to
the unrealized split, neither an asset nor an exchange-rate part (see [WAC & Cost Basis](wac/callers.md#unrealized-split)).

With its cost unknown or incomplete, the position stays `MISSING` and is left out of the NAV. A missing exchange rate
on a mark that exists is not this case: the mark is there, only its conversion fails.

**Day by day, no look-ahead.** The cost stands in only on the days before the asset's first observation. From the
first quote, `BUY`, `SELL` or transfer cost estimate on, the resolver always has a mark, carried forward when old and
flagged stale past `STALE_PRICE_THRESHOLD_DAYS`, and the price wins.

### 🧮 Where a cost stands in {: #cost-stand-ins }

Wherever the engine needs the value of a security with no observation, it takes the book cost, except for units in
transit, which keep the cost recorded on the transfer:

| Where | Value |
|-------|-------|
| Held position, daily and end-date snapshot (`_value_held_position()`) | The book cost of the held quantity |
| Orphan `TRANSFER` leg (`_transfer_leg_capital()`) | The cost the leg moves in its pool (`step.cost_report_change`) |
| Internal `TRANSFER` pair between two brokers (`_internal_pair_value()`) | The book cost the arrival adds to the receiver's pool, rescaled to the sender's share |
| Units in transit (`_compute_in_transit()`) | The cost recorded on the transfer, converted at the arrival date |

**Orphan `TRANSFER` leg.** The capital follows the pool's book cost both ways: the cost the leg adds, or the average
cost it removes, as for an incoming in-kind `ADJUSTMENT` (an outgoing one, which has no value, moves no capital). An
unknown cost counts as zero, the pool's own convention.

- While the pool's cost is complete, the leg is neutral: the holding is valued at that same cost.
- With the pool's cost incomplete, the holding is `MISSING`, yet the leg still moves its known cost, so nothing is left
  in capital once the units are gone.
- An incoming leg with a cost basis reaches this case only when something of the scope precedes it (an `ADJUSTMENT`,
  an outgoing leg). Otherwise its cost is the asset's [estimated mark](#transfer-cost-estimate) on its day, and the
  leg counts at that market value.

**Internal `TRANSFER` pair.** The value is `_movement_cost_step()` of the receiving leg: the cost recorded on that leg,
converted at its date, rescaled from the receiver's share to the sender's, whether or not the receiver's pool is
complete. An arrival of unknown cost adds 0, so there is no flow.

- With the receiver's pool complete, that is what its NAV takes the units at.
- With it incomplete, the receiver's holding is `MISSING`. The receiver's line takes the gap — its own unknown cost,
  with the NAV incomplete — and the sender's line is the same as with a complete pool.

### 🏅 The valuation hierarchy {: #valuation-hierarchy }

A holding is valued at `MARKET_PRICE` (a quote, exact or carried) > `LAST_TRADE_PRICE` (the last `BUY`/`SELL`,
carried) > `ESTIMATED_AT_COST` > `MISSING`.

- The Dashboard warns about the at-cost positions of assets with a provider with `VALUED_AT_COST`, more than 14 days
  after the asset's first acquisition (see
  [Data Quality Banner](../../frontend/data-quality-banner/issue-codes.md#active-issuecodes)).
- The lots analysis follows the same day-by-day rule: it values an open LONG lot at its cost on every day with no
  observation on or before it, and its own warning, `CURRENT_PRICE_ASSUMED_AT_COST`, names those days (see
  [Lots Analysis Service](lots_analysis_service/estimated-at-cost.md#estimated-at-cost-fallback)).

## 🔌 Who consumes it

Two consumers use the resolver:

| Consumer | What it uses it for |
|----------|---------------------|
| Portfolio engine (`financial_math/portfolio/`) | The daily valuation brain: `engine.py` builds one `AssetPriceSeries` per held asset, and `DailyStateBuilder` (`daily_state.py`) reads it to build the daily portfolio states → NAV snapshots → ROI/TWRR/MWRR (`financial_math/returns.py`) and the value/P&L history lines; on request, also the synthetic P&L candles (with `ohlc_by_date`) |
| `lots_analysis_service.py` | One series per analysis, built before the FIFO engine runs: the reference price of a lot opened by an `ADJUSTMENT` (its mark on the opening day), the days valued at cost (`last_day_without_observation()`), then the qbq-aware lot valuations, the `market_prices` / `estimated_market_prices` maps and the performance NAV — see [Lots Analysis Service](lots_analysis_service/prices.md#unified-price-resolver) |

Everything downstream (dashboard KPIs, portfolio/broker reports, AI Export valuation sections) reads numbers these two
produced. That is what makes the resolver the single source: a change here moves every chart and every metric
together.

```mermaid
flowchart LR
    P[price_rows + ohlc_by_date] --> B[build_asset_price_series]
    T[BUY / SELL / TRANSFER rows] --> B
    B --> S[AssetPriceSeries]
    S --> E[Portfolio engine]
    S --> L[lots_analysis_service]
```
