# 📊 Data Flow: Price Query

`POST /assets/prices/query` is the **main read endpoint** for prices. `AssetSourceManager.get_prices_bulk()` reads the
database only, never a provider, and fills the gaps backwards. Provider acquisition belongs to `refresh.py`, behind
`POST /assets/prices/sync` ([Sync Pipeline](sync.md)).

```mermaid
graph LR
    FE["Frontend"] -- "POST /assets/prices/query" --> API["API Endpoint"]
    API --> Manager["AssetSourceManager.get_prices_bulk()"]
    Manager -- "DB-only reads" --> DB[(Database)]
    DB -- "Raw prices" --> Manager
    Manager -- "Backward-fill gaps" --> Manager
    Manager -- "FAPriceQueryResponse" --> FE
```

Each query item can ask for:

- `include_price: true` — the price history, backward-filled;
- `include_events: true` — the asset's events in the range;
- `max_points`, `resolution` or `sample_like`, at most one — the series sampled daily, weekly or monthly for a compact
  chart, its `signals` reduced to the same dates; `key` names an item for another item's `sample_like`
  ([Sampled Price Series](sampling.md)).

The method runs warm-up, event, FX-conversion, signal and final slicing passes.
`POST /assets/prices/query`, the risk preparation and AI Export all read through it.

## 🧱 The range ceiling {: #price-query-range-ceiling }

Before any pass, `get_prices_bulk()` cuts each item's range to end no later than tomorrow by the server's calendar
(`datetime_utils.latest_range_end()`, also used by the
[portfolio engine](../../financial_math/portfolio_engine.md#portfolio-package)): a day of margin for a user whose today
is already the server's tomorrow.

- The series, comparison series, signals and events all see the cut range.
- An item that starts after the ceiling gets an empty result (its `asset_id`, no price, event, error or signal); the
  other items are unaffected.
- Without a seed price (none stored before the range), the series starts at the first stored price of the range, not at
  its start. The points emitted are the same; the days before cost nothing.

`backend/app/utils/date_range_limits.py` also keeps the span limit: `RANGE_SPAN_LIMIT_DAYS` (36,525 days, 100 years)
back from an end (`range_span_floor()`). It bounds the [history-cache walk](sync.md#history-cache-walk) of a sync and
the [FX conversion ranges](../../fx/architecture/conversion.md#convert-range-ceiling).

!!! example "A range past tomorrow"

    A request asks an asset from 2026-01-01 to 9999-12-31. Without the ceiling, the last price would be carried forward
    one point per day, about 2.9 million points, ending in an `OverflowError`. With it, the series stops tomorrow.

## 🚧 Request limits {: #bulk-request-limits }

The ceiling bounds each range, but not how many ranges a request holds: 1,000 FX conversions of 100 years would build
about 36.5 million daily conversions. So a request has two caps, in `backend/app/utils/date_range_limits.py` with the
builders of their 422 `detail` (`bulk_too_many_items_detail()`, `bulk_too_many_days_detail()`). Modules import them by
name, so `test_bulk_limits.py` can lower the budget. The
[conversion endpoint](../../fx/architecture/conversion.md#convert-request-limits) has the same two caps.

### 🔢 Items

More than `MAX_BULK_ITEMS` (1,000) items get a 422 `{"code": "bulk_too_many_items", "message", "max_items", "items"}`
from the route, before any database read. Exactly 1,000 pass.

### 🗑️ Writes

`DELETE /assets/prices` takes at most `MAX_BULK_WRITE_ITEMS` (10,000) date ranges, all assets together, with the same
422 and that `max_items`.

- Each asset's ranges, from every item naming it, are merged into disjoint day intervals (inclusive bounds, `end`
  defaulting to `start`).
- They are counted with one `COUNT … GROUP BY asset_id` and deleted with one `DELETE` per chunk of
  `OR_TERMS_PER_QUERY` (500) intervals (`utils/sql_chunks.py`), in one transaction.
- Each result's `deleted_count` is the rows its asset lost, each row counted once, an asset named by two items counted
  over both. The counts add up to `total_deleted`. An empty request answers an empty result.

A failure of `POST` or `DELETE /assets/prices`, or of `POST /assets/prices/sync`, answers 500 with a fixed message, the
error in the log.

### 📏 Item-days {: #item-days }

Once the prices and seeds are read, before the events query and the fills, `get_prices_bulk()` sums the points each
item's fill will emit. `_fill_span()` mirrors the native builder `_build_backward_filled_series()` without building
anything:

- with a seed (a stored one, or a price before the load start), one point per day of the load range;
- without one, one per day from the first stored price to the end;
- none when the fill emits nothing (no price, or a first price after the end); zero for an item past the ceiling.

The comparison series of a signal that needs a prepared asset series (a rolling beta against another asset) count too;
a comparison against the item's own asset is not counted twice. [Sampled](sampling.md) items count as their page says.

Over `MAX_BULK_ITEM_DAYS` (1,000,000) the method raises `BulkTooManyDaysError`, its `item_days` the request's exact
total. The route answers 422 `{"code": "bulk_too_many_days", "message", "max_item_days", "item_days"}`.

**The count follows the fill, not the range.** A full-history signal (`RISK_DRAWDOWN`) loads from the earlier of
`FULL_HISTORY_LOAD_START` (1900-01-01) and the start of the item's point-derived warm-up. The fill starts at the first
stored price, or at the load start when an older row seeds it.

!!! example "A one-day range with a full-history signal"

    An asset priced since 2000-01-01, asked for today only with `RISK_DRAWDOWN`, counts about 9,800 days. With one more
    row stored in 1800, about 46,300.

### ⚖️ Why one million

A point costs about 25.5 µs to fill, about as much to serialize, and about 1.9 KB: a million is close to a minute of the
event loop and a few GB. The item cap is the route's; the budget is `get_prices_bulk()`'s.

The risk preparation and AI Export call the method directly, once for their whole scope, so they reach the budget too:
about 100 assets from 2000-01-01, or about 550 over five years. Each turns `BulkTooManyDaysError` into a coded refusal:

- **Risk**: `unavailable` · `resource_limit`, `metric` `price_item_days`, remedy `period_or_assets`
  ([Budgets](../../risk/architecture/quant_workers.md#budgets)).
- **AI Export**, when a required component's prices pass the budget: 422 `selection_not_applicable`, `reason_code`
  `too_many_price_days` ([AI Export](../../../architecture/patterns/ai_export_snapshot.md)).

## 📦 The web app sends batches

The web app keeps its lists under both caps by sending them in batches
([Bulk requests in batches](../../../frontend/state/registries.md#bulk-requests-in-batches)).

- **Who**: the Assets list (`fetchPriceSeries()` in `frontend/src/routes/(app)/assets/+page.svelte`) builds one item per
  card that needs prices or has backend signals, sampled to the card's plot ([The web app](sampling.md#the-web-app)), and
  hands them to `sendBulkBatches()` (`frontend/src/lib/api/bulkBatches.ts`).
- **How**: one request when they fit; otherwise consecutive batches under an estimate with a margin, sent one after the
  other, never cutting a card from its comparison targets. A batch refused with `bulk_too_many_days` is split again by
  the numbers of its refusal.
- **A batch that still fails** stops the sending. The cards of the batches answered before it get their prices, the
  others none. The error goes to the browser console; a 422 `bulk_too_many_items` or `bulk_too_many_days` is also shown
  as a toast (`bulkRefusalMessage()` in `frontend/src/lib/api/bulkRefusal.ts`). A card with backend signals that got no
  answer shows *Technical signals could not be updated* in its chart settings.

## 💱 Converted series

With `target_currency`, every close not already in that currency is converted at the rate of its day, once for each
stretch of days under the same price row and rate row ([Series Read by Observation](#price-query-observation)).

- Open, high and low are scaled by the same factor; the native values stay in the `original_*` fields.
- The rate's date goes to `backward_fill_info.fx_rate_date` / `fx_days_back`.
- A point whose rate cannot be found keeps its native price and currency. The result's `errors` lists the failures,
  deduplicated, capped at ten plus one «… and N more» line.
- Events are converted through `convert_bulk()`; an event that fails stays native, with no converted value.

The query never registers an FX pair. The asset page reports a missing pair through its `requiredFxPairs` banners, and
its comparison loader drops those points
([Chart internals](../../../frontend/components/charts/detail-charts.md#asset-detail-page-sync-and-comparison-sync)).

## 📊 Backward Fill Logic

Markets are closed on weekends and holidays. To give charts a continuous series, a day without a stored price takes the
most recent earlier one (a Sunday takes Friday's close). `backward_fill_info` in `FAPricePoint` gives the actual date
and the staleness (`days_back`). The fill stops at the [range ceiling](#price-query-range-ceiling).

Backward fill reuses stored market prices only. Valuation adds no last-purchase-price fallback here: the portfolio
engine values each holding through the [Price Resolver](../../transactions/price_resolver.md#the-daily-model) alone.

- **No market price, a trade is the latest observation**: the resolver uses the asset's own `BUY` or `SELL` (never an
  `ADJUSTMENT`; an incoming `TRANSFER`'s cost only as an
  [estimate](../../transactions/price_resolver.md#transfer-cost-estimate) while the asset has nothing else), as for a
  fund with no published NAV. The holding reports `valuation_source = LAST_TRADE_PRICE`.
- **Neither a quote nor a trade**: a holding with a known cost counts at that book cost, `ESTIMATED_AT_COST`
  ([No observation: valued at cost](../../transactions/price_resolver.md#valued-at-cost)); with its cost unknown it stays
  `MISSING`.

## 👁️ Series Read by Observation {: #price-query-observation }

The public series is one point for every calendar day of the load range: the last stored row on or before the day,
converted (with `target_currency`) at that day's rate. A row changes only on the days a price is stored, and a rate only
on the days a rate is stored. So `backend/app/services/assets/observed_prices.py` resolves each day to its two rows and
converts each distinct pair once:

```mermaid
flowchart LR
    R["Stored rows<br/>(+ seed before start)"] --> D["resolve_days()<br/>last row on or before each day"]
    S["fx.conversion.unit_rate_steps()<br/>rate of each day"] --> D
    D -- "one (price row, rate row) pair,<br/>on its first day" --> C["_converted()<br/>row × unit rate"]
    C --> P["point_of()<br/>copies the answer to every day of the stretch"]
    D -- "no target, same currency,<br/>close 0" --> P
    P --> O["ObservedPrices<br/>/ list of FAPricePoint"]
```

- **The conversion.** A stretch is its stored row's prices times the day's unit rate, read from
  `fx.conversion.unit_rate_steps()`: the portfolio engine's formula. `convert_bulk()` is not called for prices.
- **Entry points.** `observe()` returns an `ObservedPrices`; `observe_together()` returns those of many assets over one
  range, reading each currency's rates once and building the days off the event loop; `series_points()` returns the points and conversion errors
  for a list of dates (how a [sampled series](sampling.md) converts its few dates). All go through `resolve_picked()` and
  `point_of()`. `fill_point()`, also reached by `PriceQueryOperations._fill_point()`, is the one rule for a day's point.
- **What stays per day.** Each day keeps its own date, `days_back`, `fx_rate_date` / `fx_days_back` and
  `backward_fill_info`. A failed conversion keeps the native price with the price staleness and no FX data; a close of 0
  stays native; a day with no usable rate on or before it gets the «rate not found» error.
- **The reference builder.** `_build_backward_filled_series()` builds no answer: it stays the native reference the
  parity tests compare against, and `_fill_span()` mirrors it.

**`ObservedPrices`** is the object the risk engine reads. `read_observed_prices()` (`risk/scope.py`) takes the rows and the
seeds of all its assets from `read_price_rows()` (`assets/price_rows.py`, two statements), checks the day budget in the
order asked, before any day is built, and hands them to `observe_together()`.

- `first_point_date`: the range start when a row precedes it, else the first row inside, `None` for no point.
- `observation_dates`: the days a row is stored on inside the range.
- `point_on(day)`: the point the public series has that day; `None` before `first_point_date`, `ValueError` after the
  range `end` (those rows were not read).

**Signals.** The load window is the visible start minus the signal warm-up; signals read the points `observe()`
returns. A full-history item (`RISK_DRAWDOWN`) loads back to `FULL_HISTORY_LOAD_START` and stays dense, because the
prepared series (`market_series.py`) reads it.

!!! example "Ten years of a USD asset in EUR"

    3,650 daily points with a rate on every weekday resolve to about 2,600 stretches: one conversion per stretch instead
    of one per day, with identical points.

Tests: `./dev.py test services price-query-observations`
(`backend/test_scripts/test_services/test_price_query_observations.py`, isolation `pure`): the public points and
conversion errors against the day-by-day pipeline, `convert_bulk()` never asked, `point_on()` against the public series,
the signal results, and a converted point equal to its original times the unit rate.

## 🔗 Related

- 🗜️ [Sampled Price Series](sampling.md) — one point a week or a month
- 📅 [Fixed-Period Changes](period-changes.md) — the 1D … 5Y changes on stored prices
