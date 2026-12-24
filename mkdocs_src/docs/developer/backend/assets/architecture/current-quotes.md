# 💹 Current Quotes and Today's OHLC

`POST /assets/prices/current` serves live quotes. `get_current_prices_bulk()` is separate from the DB-only
[price query](price-query.md): for each asset, `_live_quote_item()` reads the core current-price cache, or calls the
assigned provider through `core.call_provider()`, then checks the quote.

```mermaid
flowchart LR
    A["asset id"] --> C{"cached?"}
    C -- yes --> K["quote check"]
    C -- no --> P["call_provider()"]
    P --> K
    K -- kept --> S["served, cached,<br/>today's row written"]
    K -- refused --> F["last stored price<br/>db:last_known"]
    P -- "fails, paused,<br/>no provider" --> F
```

A provider that [reads in bulk](#bulk-current-reads) is called once per group of its assets instead. The Assets list and
the asset page poll this endpoint for their live prices.

## 🚧 Request bounds

- More than `MAX_BULK_ITEMS` (1,000) ids get the 422 `bulk_too_many_items` of the
  [price query](price-query.md#bulk-request-limits), before any read.
- A repeated id is fetched once (one provider call, one write-back); the answer still has one item per requested id, in
  request order.
- At most five provider calls run at once. `_live_quote_item()` reads the cache again once it holds its slot, so the
  requests that waited for the same quote take the one the first cached, instead of each calling the provider into a
  «too many requests» pause.
- A failure past the checks answers 500 with a generic message, the error in the log only.

## ✅ The quote check {: #the-quote-check }

`storable_current_value()` in `price_store.py` is the one check of a live quote; the [sync](sync.md#todays-value-refused)
applies it too, to the value it adds for today. `storable_price()` decides, as for the history
([Values no column keeps](price-writes.md#values-no-column-keeps)):

- **Served as is**: a quote the truncation (15 significant digits, rounded down) leaves unchanged (`101.5` stays
  `101.5`, `0.0000000000001` stays itself).
- **Served truncated**: a quote the truncation changes, as the history keeps it (`65432.1234567890999` →
  `65432.1234567890`), from the provider and from the cache alike.
- **Refused**: a quote no price column can keep (not finite, more than 12 digits before the decimal point, closer to
  zero than `1E-100`), a quote of 0 or less, and a value that is no number at all. It is never served,
  cached or written; the asset falls back as after a provider failure, and the next poll asks again.

Only a quote that passed is cached, once its item is built; a cached one is checked again on a hit, at no cost. The
check never raises.

A refusal is logged at warning level once per process for each asset, provider and value: *Live quote refused: not
above 0 or no price column can keep it, the last stored price stands*, the value cut to about 40 characters
(`_quote_text()`). `_report_unstorable_quote()` remembers what it logged in a `functools.lru_cache(maxsize=1024)`,
bounded so a provider answering a new absurd value at every poll cannot grow it.

!!! example "Why the cut to 40 characters"

    A finite `1E+50000000`, written out in full by `SafeDecimal`, is about 50 MB of digits: it would fill a response and
    the log. Refused and cut, it costs one short log line.

## 🗄️ The database fallback

The fallback is the latest `PriceHistory` row whose close reads a number (`_last_readable_price()`: the latest row
alone, then older ones 32 at a time, `_FALLBACK_PAGE`), answered with `source: "db:last_known"`. With none, the item has
`value: null` and `error: "No price data available"`.

- A close stored as ±inf, or as no number, reads `None` through `RealDecimal`
  ([Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)) and is passed over.
- The fallbacks are read once the live quotes are in: `_last_readable_prices()` reads the latest row of every asset
  without a quote in one grouped query, and looks up alone only an asset whose latest close does not read.
- The quotes run in parallel and never touch the request's session: one `AsyncSession` allows no parallel use.

## 📝 Today's OHLC row

A successful provider quote dated today is written back to today's OHLC row:

- a missing row is created with `open = high = low = close = value` and `volume = None`;
- an existing row keeps its volume, widens `low`/`high`, fills `open` only when missing, and overwrites `close` when the
  quote differs (a numeric comparison: `102.50` after a stored `102.5` is no change);
- the value written is the quote as served, truncated like the history; a refused quote never reaches the write-back;
- a `db:last_known` fallback is never written as a fresh quote.

`fetched_at` is stamped only when one of those columns changes: it is the time of the row's last change, not of the
last read.

It feeds the price fingerprint (`COUNT + MAX(fetched_at)`) of the portfolio engine and the report cache, so
an unchanged poll (the scheduler's every 10 minutes by default, an open asset page's every 30 seconds, the Assets
list's every 60) does not make the next report recompute the whole history. The price-history export
(`GET /api/v1/backup/asset/{asset_id}/prices`) shows the column with this meaning.

!!! example "Polls on an open market"

    Today's row is written at 10:00 with 102. Polls at 10:01, 10:02 and 10:03 read 102: `fetched_at` stays 10:00. A
    quote of 102.5 at 10:04 writes the close and stamps 10:04.

The write-back is best-effort: a commit failure is rolled back and logged without discarding the response.

## 📏 The range change {: #current-quotes-range-change }

With the query parameter `range_start` (`POST /assets/prices/current?range_start=…`), each result also carries
`range_change`, the `FARangeChange` of the [fixed-period changes](period-changes.md#the-whole-range-change): the change
over the range the asset page shows, up to the current price. The live quote may not be stored, so the stored-price
change of `POST /assets/prices/period-changes` would not match it. `live_range_changes()`
(`services/assets/period_changes.py`) values it after the quotes are served.

- **Anchor**: the result's own price, live or `db:last_known`, in its `currency`.
- **Reference**: the last stored price on or before `range_start`, with `reference_date = range_start`; otherwise the
  first stored price after it, up to the price's day, with its own date. Two grouped queries serve the request: a
  `MAX(date)` on `range_start`, then a `MIN(date)` up to the latest price day for the assets without a price there.
- **Change**: the house's `range_change()`: `change_abs = price − reference`, `change_ratio = price / reference − 1`,
  null when either is missing, the reference ≤ 0 or the price negative; −reference and −1 for a price of 0. A
  reference stored in another currency than the price is not converted: `reference_date` is set, both changes null.
- **Converted** (`&target_currency=`, the page's converted view): both ends are converted in one `convert_bulk()`
  batch, the reference at its `reference_date`'s rate, the price at today's (the UTC date). `change_abs` is then in
  `target_currency`, while the quote's `value` and `currency` stay its own. A missing rate leaves `reference_date` set
  and both changes null. Without `range_start` the parameter changes nothing; an invalid code is the standard 422 of the
  parameter.
- **No change**: a result without a price, priced before `range_start`, or with no stored price up to its day, gets a
  `range_change` with every field null. Without `range_start`, `range_change` is null.
- **A failure** while valuing the changes never costs the quotes: it is logged, and every `range_change` has every field
  null.

A `range_start` after tomorrow (`latest_range_end()`) is refused by the parameter itself (`_range_start_in_bounds()`,
the standard 422 with `loc` `["query", "range_start"]`), before any provider call. One after the price's day gives an
empty `range_change`.

**The asset page** sends it with its live poll (`AssetDetailLive`,
`frontend/src/lib/features/assets/detail/assetDetailLive.svelte.ts`). While the range ends today, each request asks
`range_start` (`rangeStartFor()`) and, only when the summary converts the live price, `target_currency`. The answer's
`range_change` becomes `rangeDelta`, the Δ beside the live price: none beside a price left native because its
conversion failed, and none from a change of asset, range start or display currency until the next poll.

## 📦 Current Values Read in Bulk {: #bulk-current-reads }

A provider that declares `supports_bulk_current` prices many assets with one call
([Current Values in Bulk](../../../architecture/patterns/asset_plugin_guide/calls.md#bulk-current)).
`get_current_prices_bulk()` hands those assets to `bulk_current.py`; the others keep one `_live_quote_item()` each, and
both run in the same `gather`.

- **The group.** One provider, one set of its settings (`settings_cache_part()`), one pause scope
  (`cooldown_scope_for()`): what one call can serve. It is read with one `call_provider()` per chunk of
  `bulk_current_max_items`, each with a 30 s timeout (`BULK_CURRENT_TIMEOUT`, against 10 s for one asset).
- **The cache.** Every answer the price columns keep (`storable_current_value()`) goes to the per-asset cache under
  `asset_cache_key()`, so the per-asset readers and the sync find it.
- **Aligned expiry.** A read covers every **active** asset assigned to the provider, plus the assets asked (a detail page
  may ask an inactive one). The readers that ask different sets (the scheduler, the Assets list, a detail page, the
  dashboard) then find their quotes cached, and the whole group expires at once: one call per group per expiry.
- **The interval.** A provider may declare `current_min_refresh_seconds`: its values stay fresh that long, two minutes
  otherwise; less than two minutes is ignored and logged (`core.current_cache_ttl()`, read on the configured instance).
  Every writer of the cache stores with it (`core.remember_current_value()`), and a group's stamp lasts as long.

### 🏷️ The group stamp

Whether a group must be read is decided by its stamp alone. A read leaves `(read at, expiry, members, notes)`: the cache
keys it covered, and the reasons of the quotes the price columns refused, which a sync within the stamp still reports.
Stamps are on the wall clock, like the [cached quotes](../../../architecture/settings_cache.md): the time the computer
sleeps counts. A stamp whose read is still to come, after a clock set back, does not count.

- **Within the stamp**, a member without a cached quote (left out of the answer, answered with its own error, refused by
  the price columns) is served from the database without a call.
- **An asset outside the members** (an assignment newer than the read) reads the group again.
- **A read that fails** for another reason leaves a short stamp, so a broken source is not called at every request.
  A «too many requests» refusal leaves none: the provider's [pause](provider-calls.md#provider-pauses) decides.

### 🔒 Single-flight and writes

- One `asyncio.Lock` per group and event loop, the need checked again once held: two readers finding the same group
  expired make one call. Only the read and the cache fill run under the lock.
- The assets read but not asked go to the cache only, never to today's row of `price_history`: the scheduler asks every
  active asset and writes them then.
- The plan of the reads (`prepare_bulk()`, one statement for the active assignments of the providers to read) uses the
  request's session; the reads never touch it.

| The call | What the requested assets of the group get |
|---|---|
| answers the asset | the quote, `source="provider:<code>"` |
| leaves it out, or answers its own error | the last stored price (`db:last_known`), or the error item |
| refused for too many requests, or the provider paused | the last stored price with `error_code="RATE_LIMITED"` and `retry_after`, as on the per-asset path |
| fails otherwise | the last stored price, without refusal fields |

!!! note "Per process"

    Stamps, locks and the current-value cache live in each uvicorn worker. The Docker image runs one worker and the
    scheduler runs in one process at a time, so only the reads the pages drive multiply with more workers.
