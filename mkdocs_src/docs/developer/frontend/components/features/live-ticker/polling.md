# 🔁 Where Prices Are Polled

Three screens poll live prices: the Assets list, the asset detail page and the portfolio view. The Assets list and
the portfolio view fetch through a small service, `livePriceService`; the asset detail page posts its one id itself,
through the generated API client, and uses only the service's helpers to read the answer
([Asset detail](asset-detail.md)).

## 🧩 The shared service {: #live-price-service }

`lib/services/livePriceService.ts` holds the helpers the three screens share:

| Export | Used by | Description |
|---|---|---|
| `fetchCurrentPrices(ids, options)` | Assets list, portfolio view | Wraps `POST /api/v1/assets/prices/current` and returns `LivePriceResult[]` (below). An empty `ids` list sends nothing |
| `toLivePriceResult(raw)` | all three | One item of the answer as a `LivePriceResult`; `fetchCurrentPrices` maps every item through it |
| `livePollOutcome(results, now?)` | all three | The [outcome](active-polling.md#backoff) of a poll that got an answer |
| `livePollFailure(error, now?)` | all three | The [outcome](active-polling.md#backoff) of a request that failed |
| `computeDirection(current, prev)` | Assets list, asset detail | `'up'`, `'down'` or `'neutral'` — neutral when either value is missing or both are equal |

**The result.** A `LivePriceResult` is `{assetId, value, currency, source, error, errorCode, retryAfter, rangeChange}`:

- `value` is parsed to a number, `null` when the asset has no price.
- `errorCode` is the item's `error_code`: `RATE_LIMITED` while the asset's provider is paused.
- `retryAfter` is its `retry_after`, the seconds until that pause ends, `null` when absent or not a number.
- `rangeChange` is the Δ from the range's reference to the quote, `null` when absent. `options` is `{rangeStart?}`:
  with it every request carries the `range_start` query parameter.

**Batches of 1,000.** The endpoint refuses more than 1,000 ids (422 `bulk_too_many_items`), so the ids go through
`sendBulkBatches(ids, () => 0, send)` (`lib/api/bulkBatches.ts`): consecutive batches of at most 1,000, in the order
given, one request after the other, with no day estimate. The items of every batch are mapped in that order, as if one
request had answered; up to 1,000 ids it is one request.

**All or nothing.** A failed batch rejects the call with its own error, as axios raised it, so `livePollFailure` still
reads its `Retry-After`, and nothing is sent after it.

**The two outcomes.**

- `livePollOutcome(…)`: `{ok: true, notBefore}` at the end of the shortest pause when every result is `RATE_LIMITED`
  with a `retryAfter`; `{ok: false}` when every result is `RATE_LIMITED` and one has no `retryAfter`; `{ok: true}`
  otherwise, an empty list included.
- `livePollFailure(…)`: `{ok: false}`, with `notBefore` when the answer is a 429 or a 503 that carries a usable
  `Retry-After`, in seconds or as an HTTP date.

Callers never block on the service: they fire the request, keep what they show until the answer arrives, and on an
error keep the last known value. Each poll then returns its outcome to the poller, and the outcome spaces the next poll.

## 🔁 The three polls {: #polling }

| Poll | Interval | Runs while | Asks for | Feeds |
|---|---|---|---|---|
| Assets list (`routes/(app)/assets/+page.svelte`) | at once, then every 60 s | the date range ends today or later, and the list is not empty | every asset of the list, with `range_start` ([below](#assets-list-polling)) | `livePriceMap` → `AssetCard`, `AssetTable` |
| Asset detail (`routes/(app)/assets/[id]/+page.svelte`) | at once, then every 30 s | the date range ends today or later, the asset is loaded, and it has a provider | the asset, with `range_start` and, when the summary converts, `target_currency` ([Asset detail](asset-detail.md)) | `AssetPriceSummary` (price and range Δ), then today's point of the price chart |
| Portfolio view (`lib/features/portfolio-view/portfolioData.ts`; Dashboard and broker page) | every `PORTFOLIO_LIVE_INTERVAL_MS` (60 s), the first poll after one interval | the period ends today or later, and the page can ask ([below](#portfolio-view-polling)) | the held assets (`fetchCurrentPrices(held)`, no range) | the light summary of the scope, asked again after the prices |

All three run on `startActivePolling()`: they pause while the tab is hidden and after two minutes without input, resume
by themselves, and wait longer after a failed poll or while every provider they ask about is paused
([Pause, resume and backoff](active-polling.md)).

**The numbers** are the constants of `lib/features/live-updates/cadence.ts`:

| Constant | Value | Meaning |
|---|---|---|
| `ASSET_LIST_LIVE_INTERVAL_MS` | 60 s | The Assets list |
| `ASSET_DETAIL_LIVE_INTERVAL_MS` | 30 s | The asset detail page: the page where a fresh price matters, so the faster one |
| `PORTFOLIO_LIVE_INTERVAL_MS` | 60 s | The portfolio view |
| `LIVE_UPDATES_IDLE_MS` | 2 min | No input for this long pauses the polls |
| `LIVE_UPDATES_MAX_BACKOFF_MS` | 10 min | The longest wait after failures |

**"The date range ends today or later"** is the `isHeadToday` flag of the list and the detail page: `dateEnd` compared
with today on the user's calendar, `todayIso()` (`lib/utils/dateOnly.ts`), the calendar `dateEnd` is resolved in
(`resolveDateSentinel('max')` returns `todayIso()`). When the flag is false, both pages show the last close of the
selected range instead, start no poller and ask for nothing.

??? info "Why the user's calendar, not the UTC date"

    The UTC date is a day off for part of every day. In the evening west of Greenwich it is already tomorrow, so a
    range ending today would read as past: no live price, and the detail summary would show the chart's last close.
    Just after midnight east of Greenwich it is still yesterday, so a range that ended yesterday would read as live
    and poll.

## 📋 Assets list: one poll per set of assets {: #assets-list-polling }

The polling `$effect` does not read the `assets` array. It depends on `isHeadToday` and on `liveAssetIdsKey` — the
asset ids, sorted and joined into one string — so it restarts only when the **set** of assets changes. An asset
created or deleted starts a new poller (one poll at once, then every 60 s); the price reloads, which reassign the same
assets, do not.

This matters because every poll is a write ([Still a write](#still-a-write)): an effect that read `assets` would fire
an extra request, and an extra portfolio mutation (`isPortfolioAffectingMutation`), on every reassignment of the list — several per refresh.

**Explicit refreshes.** **Reload All** on the Assets tab and the end of a sync in `AssetSyncModal` call
`refreshLivePricesNow()`, which is `pollNow()` on the current poller: one poll at once per user action, and the cadence
restarts from it, so a refresh is never followed by a tick a few seconds later. With no poller (the range does not end
today, or the list is empty) it does nothing.

**The range change.** Each request carries `range_start` (`rangeStartFor(dateStart, todayIso())`, none while «All» is
still to resolve), so that each result carries `range_change`.

**What a poll shows.** Each poll rebuilds `livePriceMap` (`Map<assetId, {value, direction}>`), the direction comparing
the new value with the previous poll's:

- `AssetCard` shows the live price (or the asset's last price) with emerald or red text and border while the last tick
  went up or down; the tint lasts until the next poll.
- `AssetTable` uses the live value in the **Last price** column, coloured the same way. A market quote is formatted
  with `sensitivity: 'public'`: the same figure for every user, it is not hidden by the privacy toggle.

**The outcome.** `fetchLivePrices` returns `livePollOutcome(results)` once `livePriceMap` is rebuilt, and
`livePollFailure(e)` from its `catch`. That `try` wraps the whole poll, so an error of the page's own code counts as a
failure too.

## 💼 Portfolio view: prices, then the summary {: #portfolio-view-polling }

The Dashboard and the broker page are both `lib/features/portfolio-view/PortfolioView.svelte`; the route files are
thin shells. Its data layer, `portfolioData.ts`, runs a third caller of `startActivePolling()` (`livePoll`, with
`initialDelayMs` equal to the interval, so the first poll comes one interval after the load).

Each poll:

1. asks the prices of the assets held in the summary on screen (`fetchCurrentPrices(held)`, a write like the others);
2. asks the light summary of the scope again, forced, in background — and, while the positions are grouped by asset,
   the grouped summary too. It asks even if the prices were not had: the stored ones may have moved.

The page is not busy meanwhile, nothing is retried and a failure is silent. The poll's outcome goes through
`livePollOutcome(…)` or `livePollFailure(…)`; a summary that does not come back makes it a failure. No poller runs for
a period that ended before today, or while the page cannot ask. The poller's state is published as
`data-live-updates` on the page's root.

## ✍️ Still a write {: #still-a-write }

Every poll is `POST /assets/prices/current`, which persists today's candle ([Backend](backend.md)). So every
successful call is a portfolio mutation (`isPortfolioAffectingMutation()`, `lib/stores/portfolio/portfolioMutation.ts`)
that marks the report, risk and lots caches stale, to be refreshed in the background
([Domain state](../../../state/domain-state.md)). Pausing does not turn the poll into a read: a poll that runs is that
user's active update of today's price.

On the list, a poll over more than 1,000 assets is one request per batch ([The shared service](#live-price-service)).
Each batch that succeeds persists today's candles of its assets and counts as a mutation: the views hear it once per
batch, which only marks them stale for a background refresh, nothing thrown away.

How often a poll writes:

| Screen | Requests |
|---|---|
| Asset detail, asset with a provider | two a minute |
| Asset detail, asset without a provider | none |
| Assets list | one poll a minute, one request per batch of at most 1,000 assets |
| Portfolio view | one poll a minute |
| A range in the past, or a tab nobody uses | none |
| After failed polls, or while every provider asked about is paused | fewer ([backoff](active-polling.md#backoff)) |

Today's candle does not depend on an open tab: the scheduler's current-price refresh calls the same service on its
own schedule ([Scheduler](../../../../backend/scheduler/index.md)).
