# 🏭 Registries & Caches

The client-side caches for data the frontend loads in pieces and reuses across pages: the daily prices of each asset,
the daily rates of each FX pair, the backend signal results the detail pages already received, and the object URLs of
image previews.

A **registry** is a module-level `Map` of many independent stores, one per key. It creates a key's store on the first
request and returns that same instance on every later one.

## 🗂️ Stores

| Store | Location | Holds |
|:------|:---------|:------|
| **`assetPriceStoreRegistry`** | `assetPriceStoreRegistry.ts` | One `TimeSeriesStore<AssetPricePoint>` per asset **and currency**, keyed `"{assetId}:{CURRENCY}"` (e.g. `"42:EUR"`). Prices converted to another currency (`target_currency`) are cached apart from the native ones. |
| **`fxStoreRegistry`** | `features/fx/fxStoreRegistry.ts` (`getFxStore()`, `getFxStoreByPair()`) | One `TimeSeriesStore<FxDataPoint>` per pair, keyed by the pair slug in alphabetical order (`"EUR-USD"`, see `createPairSlug`). The FX list and the FX detail page share these stores. Each point holds both directions, `rate` and the backend's `inverseRate`; `displayFxRate(point, inverted)` picks one and never divides, and an answer read in the other direction is cached with the two swapped (`orientedFxPoint`, DF-8h-7). |
| **`reducedPrices`** (class `ReducedPriceCache`) | `features/assets/reducedPriceCache.ts` | The series each card of the Assets grid draws, sampled by the backend: one entry per asset and range, with its step (`resolution`), the point on the fill's first day (`derived.base`) and the fill's day and week counts. The comparison targets read for a card (`sample_like`) are kept apart, by card. |
| **`signalResultCache`** | `signalResultCache.ts` | The backend signal results of the asset and FX detail pages, under the exact request they answered: [Signal result cache](#signal-result-cache). |
| **`imagePreviewCache`** | `stores/files/imagePreviewCache.ts` | A plain `Map` from file ID to the object URL of the largest preview fetched. `LazyImage` reuses it for the same or a smaller size; a larger size replaces the entry and revokes the old URL. Emptied, every URL revoked, when the signed-in account changes. |

`reducedPrices` answers a width only if the step that width asks is the entry's own, so a resize that changes the
step reads again from the backend. It marks everything stale on `{kind: 'prices'}`, and `invalidateAsset()` drops what
an asset's sync touched. It never touches `assetPriceStoreRegistry`, which holds every day.

## 📐 Architecture & Flow (The Registry Pattern)

The stores outlive the page components and remember both their points and the ranges already fetched: a range already
loaded, on any page that shows the series, is answered from memory; only a range with gaps costs a request.

```mermaid
---
config:
  layout: elk
---
graph TD
    Page["📄 Page: assets list, asset detail, FX list, FX detail"]
    Bus["📣 portfolioMutation.ts: end of a price catch-up (notifyPricesCaughtUp)"]

    subgraph Registries ["🏭 Registries: module-level Maps"]
        AP["assetPriceStoreRegistry: 42:EUR, 42:USD, …"]
        FX["fxStoreRegistry: EUR-USD, CHF-EUR, …"]
    end

    Store["📈 TimeSeriesStore of the key: points by date, ranges fetched"]
    Gaps{"getMissingIntervals(start, end)"}
    Read["getRange(start, end).data"]
    API["🐍 POST /api/v1/assets/prices/query or POST /api/v1/fx/currencies/convert"]
    State["Page $state: chart, cards, table"]

    Page -->|"getAssetPriceStore(assetId, currency)"| AP
    Page -->|"getFxStore(slug)"| FX
    AP -->|"created on the first request, same instance afterwards"| Store
    FX -->|"created on the first request, same instance afterwards"| Store
    Bus -->|"kind: prices only, markStale() on every store"| Store
    Store --> Gaps
    Gaps -->|"no gap: read from memory"| Read
    Read --> State
    Gaps -->|"gaps"| API
    API -->|"answer"| State
    API -->|"merge(points), markFetched(start, end)"| Store
```

The portfolio figures do not come from these stores: the backend computes the portfolio report, and `portfolioStore`
keeps it as a session cache — see [Domain & Feature State](domain-state.md).

### 🧠 How it Works {: #how-it-works }

1. **Getting a store**: `getAssetPriceStore(assetId, currency)` upper-cases the currency into the key; `getFxStore(slug)`
   takes a slug, which `getFxStoreByPair(base, quote)` builds first. The first request creates an empty
   `TimeSeriesStore` (`stores/core/TimeSeriesStore.ts`); every later one returns the same instance.
2. **Finding the gaps**: `store.getMissingIntervals(start, end)` lists the intervals of the range that hold no point
   and were never marked fetched. With no gap the page reads `store.getRange(start, end).data` and asks for no prices
   or rates (events and backend signals are still requested).
3. **Fetching and merging**: otherwise the page asks; `store.merge(points)` upserts the answer by date and
   `store.markFetched(start, end)` records the range (the asset pages only when the answer holds points). Asset prices
   are asked for the whole range: one `date_range` per item of `POST /api/v1/assets/prices/query`. FX rates come from
   `POST /api/v1/fx/currencies/convert`, one item per gap, or one for the whole range when signals are asked too.
4. **Invalidating** (explicit): after a sync or a refresh, `invalidateAssetPriceStore(assetId)` empties every currency
   store of the asset. The FX pages empty every FX store with `invalidateAllFxStores()` or one range of a pair with
   `store.invalidateRange(start, end)`; `removeFxStore(slug)` drops the store of a deleted pair.
5. **Going stale after a price catch-up**: `notifyPricesCaughtUp()` sends `{kind: 'prices'}` on the portfolio bus
   (`stores/portfolio/portfolioMutation.ts`, see [Updating prices…](../components/features/live-ticker/price-refresh.md#price-refresh)).
   Each registry registers a listener when imported, under its own name
   (`registerPortfolioMutationListener('assetPriceStoreRegistry', …)`, `'fxStoreRegistry'`), and on that kind alone
   calls `markStale()` on every store it holds: the points stay readable, the next read of a range asks the server
   again, once ([Going stale, then reloading](#stale-reload)).
    - Other kinds leave the stores alone: `kind: 'mutation'` (among others the live-price poll writing today's candle,
      every 30 s on an asset's page) and `kind: 'refresh'` (the portfolio's **Refresh**).
6. **Lifetime**: nothing is evicted. `TimeSeriesStore` is a plain class, not a Svelte store: each page copies what it
   reads into its own `$state`. A page reload clears the stores, a logout does not.
   `removeAssetPriceStore(assetId)` exists for asset deletion, but nothing calls it.

#### 🧰 Load helpers

| Helper | What it does | Called by |
|:-------|:-------------|:----------|
| `ensureAssetPriceRangeLoaded(assetId, currency, start, end, {targetCurrency})` | Finding the gaps and fetching, in one call; returns the cached points of the range | Its unit tests only |
| `ensureFxRangeLoaded(slug, start, end)` | The same for one pair | The FX overlays of the FX detail page, the FX data of the asset pages |
| `ensureFxRangeLoadedBulk` | The same for several pairs, in one request | Its unit tests only |
| `loadFxRatesAndSignalsBulk` | Rates and signals of the FX list cards, in one request or in batches | FX list |
| `lookupFxRate(base, quote, date)` | One day's rate, reading the cache first (`lookupFxRateSync`) | Transaction modals |

The three `ensure…` helpers mark a range fetched even on an empty answer or a 404; any other error (network, 5xx)
leaves it unmarked for the next call. Of the three, the pages call only `ensureFxRangeLoaded`.

The asset pages run steps 2 and 3 inline: the assets list asks prices for every asset that misses them or needs backend
signals ([Bulk requests in batches](#bulk-requests-in-batches)); the asset detail page asks events and signals in the
same request.

### 🔔 Going stale, then reloading {: #stale-reload }

A stale store keeps its points and drops its fetched marks.

- **Reads**: `get`, `has`, `size`, `getRange` and `getAllSorted` answer unchanged. `getMissingIntervals(start, end)`
  returns the parts of the range no `markFetched` after the mark covers, points or not; those fetches add up.
- **Why a mark, not `invalidateAll()`**: the price and rate answers fill the days without a value backward
  (`backward_fill_info`), so a loaded store holds a point for every day and the days a catch-up filled are not gaps.
  And many reads are synchronous (`getRange`, `getAllSorted`, `lookupFxRateSync`): an emptied store would leave them
  blank, with nobody to reload them.
- **The flag**: the read-only getter `store.isStale` stays set until `invalidateAll()`, which ends the stale state;
  `invalidateRange()` does not, and a fetch clears the gaps, not the flag.
- **Generation**: `markStale()` renews `generation`, so what was computed from the data misses too
  ([Signal result cache](#signal-result-cache)).
- **One day's rate**: `lookupFxRate` takes a stale cached day for a miss, asks the server for that day and marks it
  fetched; `lookupFxRateSync` stays a pure cache read.

A page on screen during the catch-up reloads by itself, in silence: it calls `onPricesCaughtUp()`
([Updating prices…](../components/features/live-ticker/price-refresh-reload.md#price-refresh-reload)), which runs its loader without `force`
after the dispatch, once every store has been marked. A later visit, or a change of range, takes the same path:

```mermaid
flowchart TD
    Bus["portfolio bus: kind prices"] -->|"markStale() on every store"| Store["TimeSeriesStore: points kept, fetched marks dropped, isStale true"]
    Bus -->|"after the dispatch (onPricesCaughtUp)"| Page["page on screen: assets list, asset page, FX list, FX pair page"]
    Page --> Gaps{"getMissingIntervals(start, end)"}
    Gaps -->|"no gap"| Memory["read from memory"]
    Gaps -->|"gaps, store isStale, points held"| Shown["points on screen at once, no loading state"]
    Gaps -->|"gaps, no points"| Load["loading state, as on a first visit"]
    Shown --> Ask["ask the server in background"]
    Load --> Ask
    Ask -->|"merge(points), markFetched(start, end)"| Store
```

A store that still holds points for the range (`isStale` and a non-empty `getRange`) shows them at once while the page
asks in background, with no loading state. The reduced cache of the Assets grid
(`reducedPriceCache`) is marked stale by the same signal and read through the same reload.

## 🧮 Signal result cache {: #signal-result-cache }

`lib/stores/signalResultCache.ts` keeps each answer of the detail pages' **backend signals** (SMA, RSI…, the calendar
rolling returns) under the exact request that produced it, and gives it back while the data it was computed from is
unchanged: a mode, window, period or currency already seen asks nothing.

- **Key**: `canonicalCacheKey(value)` is the JSON text of a request body with the keys of every object sorted at every
  depth; arrays keep their order. Only the exact request matches, with no merge by intervals: a signal on
  [start, end] depends on its warm-up before `start`.
- **Generations**: when the request starts, the caller reads `TimeSeriesStore.generation`
  ([Core Infrastructure](core-infrastructure.md)) of the stores the answer comes from and passes them to
  `get(key, generations)` and `set(key, generations, value)`. Other generations, or another store order, miss and drop
  the entry.
- **Bounded and isolated**: `SignalResultCache<T>` is an LRU of 32 entries (a hit becomes the most recent, a `set` past
  32 drops the oldest), with `clear()` and `size`. Values are deep copies (`structuredClone`) both ways, so no caller
  changes what another reads.
- **Account change**: the three singletons are emptied (`registerClientSessionReset('signalResultCache', …)`,
  `stores/app/clientSession.ts`).

| Singleton | Page | What it keeps | Generations checked | Key |
|:----------|:-----|:--------------|:--------------------|:----|
| **`assetChartAnswers`** | Asset detail | The answer of `POST /api/v1/assets/prices/query` **without the prices**, which the price store holds: events, backend signals and calendar returns, the comparison peers' included (`assetChartAnswerForCache(answer)` drops each item's `prices`). | The price store of the asset and of each comparison peer, in the displayed currency. | `assetChartAnswerKey(body)`: the canonical body without each item's `include_price`, since the answer is the same either way. |
| **`fxSignalAnswers`** | FX detail | The validated backend signal results (`BackendSignalResult[]`) of the pair's convert request. | The pair's store. | `canonicalCacheKey(requestBody)` of that request. |
| **`comparisonSeriesAnswers`** | Asset detail and FX detail | The series the price-view comparisons draw, as `loadComparisonAssetsData` answered them (`ComparisonAssetsLoadResult`: prices in the displayed currency, and events, per peer). | Each peer's price store in the displayed currency (the peer's own on the FX page): `comparisonAnswerGenerations(ids, allAssets, targetCurrency)`, `null` (nothing kept) when a peer is unknown to the page. | `comparisonAnswerKey(ids, range, targetCurrency)`: the distinct peer ids ascending, the range and the target currency. |

A hit also needs the range's prices or rates in cache: the asset page checks `pricesFromCache` and skips the cache on
a forced load; the FX page checks that `getMissingIntervals` has no gap. On a miss the page asks, applies, then writes.

Only answers the page could apply are written: signal results that parse, a calendar return that is not an error (the
peers' too), never a failed request or an invalid answer.

### 🔒 Invalidation, by construction {: #signal-result-cache-invalidation }

No call invalidates an entry: it goes stale on its own. `TimeSeriesStore.generation` is renewed by `invalidateAll()`,
`invalidateRange()` and `markStale()`, never by `merge()`, `markFetched()` or a read. So:

- **Refresh, a sync, an editor save, a currency change, a price catch-up** renew the generations of the stores they
  touch: the next load with the same request misses and stores the new answer.
- **Loading more points** (a wider range, a gap filled) renews nothing: a signal answer on a range does not depend on
  days outside it.
- A generation is never given twice in the app (a module-level counter), not even to a store made anew after
  `removeAssetPriceStore()`.

Where a kept answer may rest on data the stores do not all show, the asset page calls `clearAssetPageAnswers()`
(empties `assetChartAnswers` and `comparisonSeriesAnswers`): in `handleRefresh()` (everything is asked again, the
peers' calendar returns included), `runSyncAsset()` (a sync may change this asset, a peer or a pair the converted prices
use) and `handleSyncPair()` (the rates may have changed under a converted answer). The two syncs clear even when their
response finds the page moved on.

The FX page relies on the generation for its signals, and empties `comparisonSeriesAnswers` in `handleRefresh()` and
`runSyncAsset()` (the latter in `lib/features/fx/detail/fxDetailSync.svelte.ts`).

The comparison series come from the backend already converted, not from a store, so a peer's generation shows only the
invalidations that go through the store (an editor save of the peer, a price catch-up, a currency change); a sync of
the peer or of a pair is the explicit clear above.

`maybeLoadComparison()` of both pages keeps its fingerprint memo (`comparisonAppliedFingerprint`: the same request twice
in a row; the FX page's lives in `lib/features/fx/detail/fxDetailComparisons.svelte.ts`); past it, a load not forced by a refresh or a sync asks `comparisonSeriesAnswers.get(key, generations)`, and
a period seen before comes back in the same tick. A miss loads, and `comparisonAnswerIsCacheable(loaded)` refuses to keep an answer with a price
the backend could not convert (`_conversionFailed`).

### ⏳ Cache hits and the busy token {: #signal-result-cache-busy }

A load the cache answers shows no spinner and leaves the Refresh button still ([Page busy](app-state/page-busy.md#page-busy)): on
both detail pages the `pageBusy` token is taken **only when a load asks the server**.

- `loadChartData()` and `maybeLoadComparison()` set `lastChartLoadAskedServer` and `lastComparisonLoadAskedServer` (on the FX page, the flags of
  `fxDetailChartLoad.svelte.ts` and `fxDetailComparisons.svelte.ts`) as soon as they know: `true` when a request goes out or joins one in flight, `false` when the cache, the memo or a
  store answers.
- `trackChartLoad()`, `trackComparisonLoad()` and `trackChartAndComparison()` start the load, read the flag right
  after the call, and wrap the promise in `pageBusy.track()` only if it is `true`. `trackChartAndComparison()` holds one
  token for both if either asks.
- So the load decides before its first `await`: on the asset page `const response = cachedAnswer ?? (await …)` skips
  the `await` on a hit, the load completes synchronously, and the flag is final when the caller reads it.

## 📦 Bulk requests in batches {: #bulk-requests-in-batches }

`POST /api/v1/assets/prices/query` and `POST /api/v1/fx/currencies/convert` refuse more than 1,000 items or more than
1,000,000 item-days (422 `bulk_too_many_items`, `bulk_too_many_days`: see
[Bulk request limits](../../backend/assets/architecture/price-query.md#bulk-request-limits)), and the assets list and the FX list
send one item per asset or pair. `frontend/src/lib/api/bulkBatches.ts` keeps their requests under both caps:

- **Caps**: `BULK_MAX_ITEMS` (1,000) mirrors the backend's `MAX_BULK_ITEMS`. `BULK_ITEM_DAYS_BUDGET` (800,000) is 80 %
  of its `MAX_BULK_ITEM_DAYS`, a margin because the web app only estimates the days: it sees neither an asset's first
  stored price nor a signal's real warm-up.
- **Estimate**: `bulkRangeDays(start, end, today)` counts the days of a range cut as the backend cuts it, at tomorrow
  and 100 years back from its end (`BULK_RANGE_SPAN_DAYS`, 36,525); 0 when empty. Each caller adds what its items build
  beyond the range.
- **Plan**: `planBulkBatches()` cuts the items, in order, into consecutive batches: an item joins the current batch
  unless either cap would pass; one whose estimate alone passes the budget gets a batch of its own. When everything
  fits there is one batch, one request.
- **Groups**: `groupOf(item)` names an item's group, whose consecutive members are never separated, by the plan or by
  a split. A group's estimate is the sum of its items', and a batch of one group fails like a batch of one item. The Assets list groups a card's item with its
  comparison targets' items, which name its `key` in `sample_like`.
- **Send**: `sendBulkBatches()` sends the batches one after the other (production runs one backend process). A batch
  refused with `bulk_too_many_days` is split by the refusal's own numbers into `max(2, ceil(item_days / max_item_days) + 1)`
  consecutive parts (never more than its items), sent next, at most `BULK_SPLIT_MAX_DEPTH` (4) levels deep.
- **Stop**: any other error, or a refused batch of one item or at the last level, stops the sending. The outcome keeps
  the answers already received, each with its batch, plus the error and the batch that failed.

Batching bounds each request, not the total.

### 📞 Callers

The prices and rates callers apply nothing until every batch has settled; then they apply what the batches before a
failure answered (the prices and signals of those assets, the rates of those pairs).

- **Assets list**: `fetchPriceSeries()` (`routes/(app)/assets/+page.svelte`) estimates an item (`estimateEntryDays()`,
  `utils/reducedPriceQuery.ts`) as its range's days, plus `BULK_SIGNAL_MARGIN_DAYS` (400) when it asks for backend
  signals. A card's item that only gives its step to its targets (`include_price: false`, no signals) counts nothing.
    - Each batch's answer goes through the worker pool (`processPriceItemsInParallel()`) before the next is sent.
    - Assets left without an answer keep their cached prices and signals, reported as not updated, the error in the
      console. «All» resolves its start date only from a complete load.
    - The cards ask for the points their plot takes, not a full daily history
      ([Sampled Price Series](../../backend/assets/architecture/sampling.md#price-query-sampling)).
- **FX list**: `loadFxRatesAndSignalsBulk()` estimates an entry as its range's days, or twice that plus the same margin
  when it carries signals (its daily items, then its signal items with their warm-up).
    - A `signal_results[].request_index` points into its own batch (`batch.items[request_index]`).
    - The rates of the answered batches are merged and marked fetched. After a failure, a 404 also marks the failed
      batch's entries fetched, and the error is re-thrown to the FX page.
    - The cards load their daily rates for the whole range, from the first day on «All».

The other two callers hit endpoints with only the item cap, so they call `sendBulkBatches(items, () => 0, send)`: only
`BULK_MAX_ITEMS` cuts the batches, none is split again, and the answers merge as if one request had answered. They are
all or nothing: a failed batch rejects the call with its own error, and nothing after it is sent.

- **Δ columns of both lists**: `fetchAssetPeriodChanges()` and `fetchFxPeriodChanges()` (`lib/utils/periodChanges.ts`)
  send one item per asset or pair, all up to the same `as_of`, through `inBatches()` to
  `POST /api/v1/assets/prices/period-changes` and `POST /api/v1/fx/currencies/period-changes`.
    - The periods are taken from the first item that has any.
    - On a failure the answers of the batches before it are dropped; what stays on screen follows the list's
      `PeriodChangesLedger` ([Assets](../../backend/assets/architecture/period-changes.md#fixed-period-changes),
      [FX](../../backend/fx/architecture/period-changes.md#fixed-period-changes)).
- **Live poll of the Assets list**: `fetchCurrentPrices()` (`lib/services/livePriceService.ts`) sends the poll's ids to
  `POST /api/v1/assets/prices/current`, which refuses more than 1,000, through `sendBulkBatches(ids, () => 0, send)`.
    - The results of every batch are mapped in order.
    - On a failure the error is the one axios raised, so `livePollFailure()` still reads its `Retry-After`; the list
      keeps its previous poll's prices.
    - The batches answered before have still written: each persists today's candles and counts as a portfolio mutation
      ([Still a write](../components/features/live-ticker/polling.md#still-a-write)).

### 🚫 Size refusals

A size refusal that still comes back (`bulk_too_many_items`, or a `bulk_too_many_days` on a batch of one item or at the
last level) is shown to the user. `bulkRefusalMessage(error, t)` (`frontend/src/lib/api/bulkRefusal.ts`) turns it into
one sentence in the interface language; any other error gives `null` and is handled as usual.

- `common.bulkRefusal.tooManyItems` carries the cap and the count.
- `common.bulkRefusal.tooManyDays` carries the cap only (for the FX conversions `item_days` is a lower bound) and a
  hint to choose a shorter period.

The Assets list (`fetchPriceSeries()`, when `outcome.failed`) and the FX list (the catches of `fetchAllPairSeries()` and
`fetchPairSeries()`) show it as an error toast and log it in the console.

`loadFxRatesAndSignalsBulk()` re-throws on a failure, by choice: a size refusal can only come from a mismatch between
the web app's caps and the backend's. The rates of the batches answered before it stay merged and marked fetched; their
signals are lost.
