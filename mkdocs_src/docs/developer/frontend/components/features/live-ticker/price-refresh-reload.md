# 🔁 The Reload of the Views on Screen {: #price-refresh-reload }

Once a catch-up that updated something is over, [Updating prices…](price-refresh.md) calls `notifyPricesCaughtUp()`.
Every cache marks itself stale on the signal, and the views on screen reload by themselves, in silence: the figures
stay until the new ones land.

```mermaid
---
config:
  layout: elk
---
flowchart LR
    Done["priceRefresh.ts: the catch-up is over and updated something"] --> Notify["notifyPricesCaughtUp()"]
    Notify --> Bus["portfolio bus: kind prices"]
    Bus --> Marks["caches mark themselves stale and keep their answers:<br/>report, risk, lots, price and FX stores, reduced cache"]
    Bus -->|"queueMicrotask, after the dispatch"| Views["views on screen reload without force"]
    Marks -.->|"the mark is already there"| Views
    Views --> Silent["the figures stay, no spinner, no aria-busy, outside pageBusy"]
    Silent --> New["the new figures land"]
```

Two helpers do the second half:

- **Dashboard and broker page** (`PortfolioView`) keep their own listener, `reloadAfterPriceCatchUp()`
  ([below](#portfolio-view-reload)).
- **Every other view** calls `onPricesCaughtUp(reload)` ([next section](#on-prices-caught-up)).

## 🧩 `onPricesCaughtUp` {: #on-prices-caught-up }

A view calls `onPricesCaughtUp(reload)` (`lib/features/price-refresh/onPricesCaughtUp.ts`) once per call, in its
lifecycle, and keeps the function it returns to stop it.

- It ignores `mutation` and `refresh`.
- On `{kind: 'prices'}` it queues `reload` with `queueMicrotask()`, so the reload runs after the dispatch, when every
  cache has already marked itself stale.
- A `reload` that throws or rejects is logged and never rethrown: the view's own request code reports its failures,
  and one view must not stop another's reload.

The views that call it, and what each reloads:

| View | Reloads, without `force` |
|:-----|:-------------------------|
| Risk panels (`riskPanelController.svelte.ts`) | `loadBase(false, true)`, only when a base wave is on screen. The on-demand analyses the user ran (comparison, stress, replay, simulation) are left as they are |
| Lots panel (`LotsAnalysisPanel.svelte`) | The main analysis and the selection histories, only while the panel is open, with an asset and `ready` |
| Assets list (`assets/+page.svelte`) | The cards' prices and signals, the Δ columns and the compared pairs' rates |
| Asset page (`assets/[id]/+page.svelte`) | `loadChartData(…, silent)` and the price-view comparisons |
| FX list (`fx/+page.svelte`) | The rates, the Δ columns, the rolling returns and the compared assets |
| FX pair page (`fx/[pair]/+page.svelte`) | `loadChartData(…, silent)` (`lib/features/fx/detail/fxDetailChartLoad.svelte.ts`), the comparisons and the signal pairs |

**In silence** means a `silent` argument down the page's own request code: the `loading`, `signalsLoading` and
calendar `loading` flags stay off, and the risk controller keeps `refreshing` false, so nothing spins and nothing is
dimmed.

**Stale stores show their points.** A price or FX store that a catch-up marked stale and that still holds points for
the range (`TimeSeriesStore.isStale`) shows them at once, and the page asks the server in background with no loading
state. A store with no points for the range loads as on a first visit. `isStale` is read-only and stays set until
`invalidateAll()`: a fetch covering the range clears the gaps, not the flag.

## 💼 Dashboard and broker page {: #portfolio-view-reload }

Both routes (`routes/(app)/dashboard/+page.svelte`, `routes/(app)/brokers/[id]/+page.svelte`) are thin shells around
`lib/features/portfolio-view/PortfolioView.svelte`, which holds the one listener.

1. It is registered in `onMount` under the key `` `${busy('view')}:${brokerScopeId ?? 'all'}:prices` `` and removed
   on destroy.
2. On `{kind: 'prices'}`, and on no other kind, it queues `reloadAfterPriceCatchUp()` with `queueMicrotask()`: the
   reload runs once the dispatch is over, when every cache has marked its answers stale, whatever the order of the
   listeners.
3. The reload calls the page's report loader without `force`, in background:
   `loadAll(false, false, {background: true})`, for both scopes. The mark has made the report on screen stale, so the
   loader asks that question again; the figures stay until the new ones land.

**Not a Refresh.** The reload touches neither `refreshVersion` nor `requestPortfolioRefresh()`, the signals of the
user's **Refresh** (they spin the icon and say the page is busy): the caches are already marked, and the risk and lots
panels on screen reload on their own `onPricesCaughtUp`.

**The Refresh button stays idle.** The button of each page, `sync-button` on the Dashboard and `broker-refresh` on the
broker page (the `testIds` profile of `portfolioScopeProfile.ts`), follows `pageBusy.busy`
(`lib/stores/app/pageBusy.svelte.ts`). It spins, disabled, while one of the page's big requests is pending:

- a load the page starts on a trigger (the first load, a **Refresh**, a change of period or currency), wrapped there in
  `pageBusy.track()`;
- a panel's own load, which `pageBusy.join()` counts only while one of those is pending.

The reload is wrapped in neither, so no **Refresh** button waits or spins while it runs.

**The root does not say busy.** The `background` option keeps the page from saying it is busy: a screen reader would
announce «busy» for a price refresh nobody asked for. The one `PortfolioView` root (`data-testid="dashboard-page"` on
the Dashboard, `broker-detail-page` on the broker page) binds `aria-busy` and `data-busy` to
`reportLoading || contributionLoading || contributionRefreshing || refreshing || banners.syncLoading` (`refreshing` is
the user's **Refresh**), and publishes `data-live-updates` from the poller's state.

- With `background`, `loadAll()` does not turn `reportLoading` on.
- `loadContribution({background})` asks a stale cached contribution again under `contributionInBackground` instead of
  `contributionRefreshing`: a flag of the page's data that, like `contributionRefreshing`, keeps a second request from
  leaving, but that the root does not read.
- The reload thus turns neither attribute on, while a load the user asks for still does; and it does nothing once the
  page is destroyed (`pageAlive`).

The two pages differ only by that `testIds` profile; whatever else the broker page asks beside the report is left as it
is.

## 🗂️ Pages that do not listen

- The broker list (`routes/(app)/brokers/+page.svelte`) reads the caches the signal marked stale, so it asks again the
  next time it loads.
- The live prices of the Assets list and of an asset's page keep their own polling
  ([The three polls](polling.md#polling)).

**Session caches.** The price and rate series that the asset pages and the FX pages keep in their session caches
(`lib/stores/assetPriceStoreRegistry.ts`, `lib/features/fx/fxStoreRegistry.ts`) go stale too, on `prices` and on no
other kind. Each registry listens on the bus from its import and marks every store stale, keeping its points
([Registries & Caches](../../../state/registries.md#how-it-works)).

- The next visit of a price or FX page, or its next change of range, asks the server again, once, and puts on screen
  the points the store still holds (`isStale`), asking in background, instead of the loading state of a first visit.
- The market rate a transaction modal compares an exchange with (`lookupFxRate`) is asked again for its day.
- A page already open during the catch-up reloads by itself, as described [above](#on-prices-caught-up).
