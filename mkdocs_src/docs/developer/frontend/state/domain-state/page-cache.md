# 🧮 How a Page Uses the Cache {: #how-a-page-uses-the-cache }

The Dashboard and the broker detail page are one component, `PortfolioView.svelte`
(`frontend/src/lib/features/portfolio-view/`). The route pages are thin wrappers around it, and a broker page is the
same code with a `brokerScopeId`. Its data logic (`loadAll()`, the contribution, the candles, the retries) is
`portfolioData.ts` in the same folder.

---

## 🪜 The Dashboard, step by step

### 🚀 1. At init, before the first render

- `readDashboardView()` restores the currency and the broker filter; the period comes from `dateRangeStore`.
- When the broker list is already in memory (any in-app return), the owned brokers are known at once (`brokersReady`).
  `hydrateFromCache()` then puts the `peekReport()` answer, and the cached contribution of the Period view, on screen.
- `setTweenHydration(() => summary !== null)` runs just before it, so a `TweenedValue` that mounts with a known figure
  starts at its value instead of counting up from 0.
- The cards of the Risk tab follow the context that `RiskLevelsPanel` sets itself, the nearest one ([Risk](#risk)).

### 🏦 2. Owned brokers first

- On a cold load the broker list arrives in `onMount` (`ensureBrokersLoaded()`), and nothing is asked before
  `brokersReady`.
- A request without `broker_ids` is widened by the backend to every broker the user can see, Editor and Viewer ones
  included.
- When the user owns at least one broker, the report, contribution and lots requests carry the owned set from
  `getOwnedBrokers()` (role `OWNER`, share unset or above 0), or the filter's subset of it.
- With none, `loadAll()` never runs and the overview stays empty.

### 📥 3. `loadAll()`

- It peeks again, applies the cached report if it is not the one on screen, and calls `fetchReport()` only when the
  entry is missing, stale, or forced.
- The answer replaces the figures and the tweens move from the old values to the new ones.
- When the refresh fails with a cached report on screen, the figures stay and a toast reports the error.
- `loadContribution()` follows the same rule for the Period view: `contributionRefreshing` keeps the rows on screen
  instead of the skeleton of `contributionLoading`.

### 🔄 4. Refresh

**Refresh** (`handleSync`, `data-testid="sync-button"`) calls `requestPortfolioRefresh()`, and every cache marks its
answers stale. It bumps `refreshVersion`, which makes the risk and lots panels ask again with `force`, and runs
`loadAll(true)`.

### ⏳ 5. After a price catch-up

The page reloads by itself
([Updating prices…](../../components/features/live-ticker/price-refresh.md#price-refresh)):

- It registers the bus listener `dashboard-view:all:prices` (`${busy('view')}:${brokerScopeId ?? 'all'}:prices`) in
  `onMount` and removes it on destroy.
- On `{kind: 'prices'}` alone, the listener queues `reloadAfterPriceCatchUp()` with `queueMicrotask()`. The reload runs
  after the dispatch, once every cache has marked its answers stale.
- The reload runs `loadAll(false, false, {background: true})`: without `force`, it asks again for the report the mark
  made stale, while the figures stay on screen.

What the reload does not do:

- It touches neither `refreshVersion` nor `requestPortfolioRefresh()`, the signals of the user's **Refresh**, so no
  spinner turns on. The risk and lots panels reload on their own listener ([Risk](#risk), [Lots](#lots)).
- It is not tracked by `pageBusy` (`frontend/src/lib/stores/app/pageBusy.svelte.ts`), whose `busy` the **Refresh**
  button follows, so the button neither waits nor spins for it.
- With `background` the page does not say it is busy: `reportLoading` does not turn on. A stale cached contribution is
  asked again under `contributionInBackground`, a flag the root does not read, instead of `contributionRefreshing`.
- So the reload turns on neither `aria-busy` nor `data-busy` on the page's root (`data-testid="dashboard-page"`); a load
  the user asks for still does.

---

## 🧩 The panels and the broker page

### 🛡️ Risk {: #risk }

`riskPanelController.svelte.ts`:

- When the store holds every base wave the panel needs (fresh or stale), `loadBase()` puts the `getRiskQuerySnapshot()`
  responses on screen with `initialLoading = false` and `refreshing = true`. It sets `hydratedFromCache` on a first
  load, and refreshes through `queryRisk()`.
- Its own sync (`handleSynced()`) marks the answers stale as well, instead of forgetting them.

**After a price catch-up.** An `$effect` of the controller calls `onPricesCaughtUp()`:

- When a base wave is on screen it runs `loadBase(false, true)`: without `force` (the stale mark is what makes the store
  ask) and `silent`, so `refreshing` stays false, the figures stay as they are, and it is outside `pageBusy`.
- With nothing on screen there is nothing to reload (the first load is its own).
- The on-demand analyses the user ran (comparison, stress, replay, simulation) are left untouched.

**Tweens.** `RiskLevelsPanel` calls `setTweenHydration(() => controller.hydratedFromCache)`, so the tweened L2 cards
(`numericValue` + `formatValue` in `L2Diversification.svelte`) start at their value when the cache served them. It is
the nearest context for the panel's cards: the host page's own getter (`summary !== null` in `PortfolioView.svelte`, on
the Dashboard and on the broker page alike) does not reach them.

**Failed refresh.** `RiskLevelsPanel` wires `onrefreshfailed` to `toasts.error($t('risk.states.loadFailed'))`:

- The controller calls it, and leaves the figures on screen, only when they answer the very question whose refresh
  failed. `shownQuestion` holds the request keys of the two base waves whose answer (fresh or from the cache) is on
  screen.
- When the inputs moved (another period or currency) and the new question fails before any answer to it is on screen,
  the controller sets `loadError` instead, which replaces the levels with the error message.
- So a failure never leaves the figures of the old question under the new inputs. A host that passes no
  `onrefreshfailed` gets `loadError` in both cases.

**Scope.** The Dashboard passes `scope={{kind: 'portfolio', broker_ids}}` over the brokers of the summary on screen,
`appliedBrokerIds` of the portfolio data controller: every owned broker, or the subset the broker filter keeps.

- They move when the filtered report lands, not when the filter does, so the panel's money (`scopeValue`, the summary's
  net worth) and its percentages answer one scope; a subset prints `risk.internalSubset`.
- It mounts the panel only under `{#if canAsk}`, so no risk request leaves without `broker_ids`: the backend would widen
  it to every broker the user can see.
- Once the brokers are known, a user who owns none gets `common.noData` and nothing is asked.

### 📦 Lots {: #lots }

`LotsAnalysisPanel.svelte` shows `peekLotsAnalysis()` at once and calls `fetchLotsAnalysis()` only when the answer is
stale, missing, or forced; a failed refresh keeps the lots on screen with a toast.

- Its `ready` prop holds every request until the host knows the broker scope. The Dashboard passes `canAsk`: the owned
  brokers are known and there is at least one.
- `refreshVersion` forces both analyses again.
- After a price catch-up an `$effect` calls `onPricesCaughtUp()`. While the panel is open with an asset and `ready`, it
  asks the main analysis and the selection histories again, without `force`. The cache answers the stale ones, so the
  lots stay up with no loading state, outside `pageBusy`.

### 🏦 Broker detail page

`frontend/src/routes/(app)/brokers/[id]/+page.svelte` is a wrapper over the same `PortfolioView` with the broker as
scope. The single-broker report goes through the same `peekReport()` then `fetchReport()`, `setTweenHydration()`, and
`requestPortfolioRefresh()` plus `refreshVersion` for the Refresh.

After a price catch-up it reloads like the Dashboard's step 5, under the listener `broker-view:<id>:prices`:
`loadAll(false, false, {background: true})`, and nothing else.

### 🎞️ Tweens

`TweenedValue.svelte` exports the hydration hook from its module script. `setTweenHydration(isHydrated)` sets
`TWEEN_HYDRATION_CONTEXT` during a component's init, and every `TweenedValue` below it that mounts while `isHydrated()` is
true starts at its value; later changes still tween.

---

## 🔔 Views that reload on a price catch-up {: #prices-reload }

The Dashboard and the broker page have their own listener, in `PortfolioView` (step 5). The other views on screen use
one helper, `onPricesCaughtUp(reload)` (`frontend/src/lib/features/price-refresh/onPricesCaughtUp.ts`):

- It listens for `{kind: 'prices'}` alone and calls `reload` in a microtask after the dispatch, so every cache has
  already marked itself stale.
- It never throws, and returns the function that stops it.
- The views: the risk controller and the lots panel (above), the Assets list and an asset's page, the FX list and an FX
  pair's page.

The flow, with the bus and the marks, is drawn in
[Updating prices… — the reload](../../components/features/live-ticker/price-refresh-reload.md#price-refresh-reload).

```mermaid
flowchart LR
    Bus["portfolio bus: kind prices"] --> Marks["caches mark stale and keep:<br/>report, risk, lots, price and FX stores"]
    Bus -->|"microtask, after the dispatch"| Dash["Dashboard, broker page:<br/>reloadAfterPriceCatchUp"]
    Bus -->|"microtask, after the dispatch"| Helper["onPricesCaughtUp"]
    Helper --> Panels["risk controller, lots panel"]
    Helper --> Pages["Assets, asset, FX, FX pair pages"]
    Dash --> Silent["figures stay, no spinner, outside pageBusy"]
    Panels --> Silent
    Pages --> Silent
```

None of them uses `refreshVersion` or `requestPortfolioRefresh()`: those are the user's **Refresh**, which spins the
page's icon and says the page is busy.

On the price and FX pages, a store that a catch-up marked stale and that still holds points for the range
(`TimeSeriesStore.isStale`) shows them at once and asks the server in background, with no loading state
([Registries & Caches](../registries.md#stale-reload)).

---

## 🔗 Related

- 🧠 **[Domain & Feature State](../domain-state.md)** — the stores and the stale-while-revalidate rule
- 📣 **[The Signal Bus](mutation-bus.md)** — the signals a page reacts to
- 🔁 **[Lazy Sections After a Failure](lazy-retry.md)** — the retry of the candles and the contribution
