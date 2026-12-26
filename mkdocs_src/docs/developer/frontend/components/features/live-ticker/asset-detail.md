# 🔎 Asset Detail: One Poll for the Summary and the Chart {: #asset-detail }

The asset detail page runs one live poll, in `AssetDetailLive`
(`lib/features/assets/detail/assetDetailLive.svelte.ts`). The page creates it while it initialises, and the instance
reads the page's state through getters. Every 30 s it sends a single `POST /assets/prices/current` for the asset
(`#pollLivePriceOnce`), whose answer feeds the price summary (`#applyLiveSummary`) and then the chart's last point
(`#applyLiveChartHead`).

```mermaid
flowchart LR
    Poll["#pollLivePriceOnce"] --> Summary["#applyLiveSummary"]
    Summary --> Head["#applyLiveChartHead"]
    Summary --> Flash["direction + flashToken"]
    Head --> Chart["today's chart point"]
```

## ▶️ When the poll runs

The instance's effect reads `assetInfo`, `displayCurrency`, `fxConversionMissing`, `isHeadToday`, `rangeStart` and,
through a `$derived` boolean, `providerAssignment` — nothing else from the page. It re-runs when one of the first five
changes or when a provider code appears or goes. Each run that finds the range reaching today, an asset and a provider
code starts a new poller, so one poll at once.

**Answers that arrive late.** An answer that lands after the effect re-ran — another asset, another currency, the
provider code gone — changes nothing on the page. Each run hands the poll its own `isCurrent()` check, read after the
price request, after the conversion and before the chart head; the poll also checks that the asset is still the
page's.

**No provider, no poll.** Without a provider code — a manual asset, or any asset until its assignment has loaded — no
poller starts, `updatesState` (the page's `data-live-updates`) is `stopped` and nothing is asked. Without a provider,
`POST /assets/prices/current` only echoes the stored price, and every answer would still count as a portfolio mutation
([Still a write](polling.md#still-a-write)).

**The provider boolean.** The effect reads the code through `hasProvider` (`!!providerAssignment?.provider_code`), a
`$derived` declared in the constructor and lazy, so building the instance reads nothing from the page.

Through the boolean, an assignment reloaded with the same code, or with another one, does not re-run the effect: the poll asks the
backend, which reads the assignment of the moment. `reloadMetadata()` reassigns the assignment with a new object after
a sync or an edit; it also reassigns `assetInfo`, which does re-run the effect.

## 📐 The range change

The same request carries the **range change**:

- `rangeStartFor(rangeStart, todayIso())` gives the `range_start` query parameter;
- `target_currency` goes with it when the summary converts: the display currency differs from the asset's and
  `fxConversionMissing` is false;
- the item's `range_change` is read by `assetRangeDelta` and written to `AssetDetailLive.rangeDelta` by
  `#writeRangeDelta` — none beside a price left native because its conversion failed — so the price summary's Δ agrees
  with the polled price.

With no usable range start, the request has no query and the Δ is empty. Each run of the effect resets `rangeDelta`
first (the change belonged to the context that just changed), as does `resetPrice()` when the page reloads everything.

## 🔙 The outcome

`#pollLivePriceOnce` returns the poll's [outcome](active-polling.md#backoff):

- `livePollFailure(error)` when the request fails;
- otherwise `livePollOutcome([toLivePriceResult(item)])`, of an empty list when the answer has no item. It is worked out
  before the `isCurrent()` checks and returned on every path after them.

An error of `#applyLiveSummary` or `#applyLiveChartHead` is not caught: the poller counts the throw as a failure.

## 💲 The price summary

`#applyLiveSummary` sets `currentPrice`, which the page shows in `AssetPriceSummary` instead of the last chart close.

The currency beside the price is the price's own: `priceCurrency` of the live quote, or the `currency` of the last chart
point. While another currency or period is loading, the old price
keeps its old currency, and the Δ over the range is hidden.

When the display currency differs from the asset's, the price is converted for today through
`POST /api/v1/fx/currencies/convert`. It asks with the UTC date on purpose: the lookup fills backward, so either
calendar gives the latest stored rate. If the conversion fails, the native price is shown with the asset's currency and
a ⚠ tooltip (`conversionFailed`, passed as `livePriceConversionFailed`).

The direction compares the **native** values of two consecutive polls, so switching the display currency never fakes
a tick, and the first poll after a (re)mount is neutral.

## ✨ Price flash {: #price-flash }

On an up or down tick the instance sets `direction` and increments `flashToken`, which the page passes to
`AssetPriceSummary` as `livePriceDirection` and `livePriceFlashToken`.

- `AssetPriceSummary` re-keys the price element on the token (`{#key}`), so the animation restarts even on two ticks in
  the same direction.
- It applies `.lf-price-flash-up` or `.lf-price-flash-down` (`src/app.css`): the number jumps to emerald or red and
  eases back to its resting colour in 1.3 s.
- `LIVE_PRICE_FLASH_DECAY_MS` (1300 ms, exported by the module) then resets the direction to neutral. Under
  `prefers-reduced-motion` the colour swaps without the animation and the same timer clears it.

When the effect re-runs (another asset, display currency or FX gap, the range not reaching today, a provider code that
comes or goes) or the page goes away, its cleanup stops that timer and puts the direction back to neutral too, so a
flash cut short never stays lit.

Test hooks: `data-testid="asset-detail-live-price"` and `data-live-price-direction`.

## 📈 Chart head {: #chart-head }

`#applyLiveChartHead` merges the polled close into today's point of the page's `chartData`, through the input's setter
(`mergeChartPointsIncremental`), when it changed — no reload, no flicker. The fields the answer does not carry
(`original_close`, `backward_fill_info`…) stay on the point, and the signals, derived from `chartData`, recompute.

**What it skips.**

- An answer that arrives while the chart, or the calendar of returns, is reloading.
- An answer with an `error` or no `as_of_date`.
- A close equal to the one already charted for that date.

**The comparison** is made in the asset's own currency, the poll's: the point's native close,
`original_close ?? close`, since in a converted chart `close` is in the display currency and `original_close` holds the
native one.

**Reload instead of merge.** In a chart converted to another currency (the polled close is in the asset's own
currency) or in calendar-return mode, a close that changed reloads the chart silently (`loadChartData(true)`) instead
of merging.

**No provider check.** The chart head does not check the provider: no poll runs for an asset without one
([above](#asset-detail)), and an answer still in flight when the code goes is dropped by `isCurrent()`.
