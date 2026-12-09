# 🧠 Domain & Feature State

*Status: Implemented (Feb 2026) · portfolio page cache: Oct 2026*

The **Domain & Feature State** houses the heavy computational stores that implement core business logic, such as the portfolio report cache, transaction ledgers, and foreign exchange (FX) graph routing. These stores often consume data from both Reference State and Registries.

## 🗂️ Stores

| Store | Location | Purpose |
|:------|:---------|:--------|
| **`portfolioStore`** | `$lib/stores/portfolio/portfolioStore.svelte.ts` | Session cache of the unified portfolio report (`POST /api/v1/portfolio/report`). The backend engine computes holdings, performance, and allocations; the store keeps one answer per question, shares the requests in flight, and refreshes stale answers in background (stale-while-revalidate). |
| **`portfolioMutation`** | `$lib/stores/portfolio/portfolioMutation.ts` | The signal bus: tells the portfolio caches that a write changed what they show, that the user asked for a refresh, or that the server caught up on prices. |
| **`lazyReportRetry`** | `$lib/features/portfolio-view/lazyReportRetry.svelte.ts` | When a page may ask again for a lazy section of the report — the P&L candles, the contribution — after a failure: 2, 4 and 8 s later, then not until the scope changes or the user's Refresh. One per section and per `PortfolioView`, from `createLazyReportRetry()`: see [Lazy sections after a failure](#lazy-report-retry). |
| **`lotsAnalysisStore`** | `$lib/features/brokers/lots/lotsAnalysisStore.svelte.ts` | Session cache of `POST /api/v1/portfolio/lots/analysis` (the FIFO lots panel), under the same stale-while-revalidate rule. |
| **`allocationCache`** | `$lib/features/allocation/allocationCache.ts` | Session cache of `POST /api/v1/portfolio/allocation` (the **Allocation** tab), under the same stale-while-revalidate rule. |
| **`dashboardViewStore`** | `$lib/features/dashboard/dashboardViewStore.ts` | The Dashboard's target currency and broker filter, per user, in `sessionStorage`. |
| **`riskStore`** | `$lib/features/risk/riskStore.svelte.ts` | Session cache of the risk catalogs, of `POST /api/v1/risk/query`, and of the `POST /api/v1/risk/eligibility` verdicts. |
| **`txStore`** | `$lib/features/transactions/txStore.svelte.ts` | The master ledger of user transactions. Supports infinite scrolling, complex filtering, and bulk operations. |
| **`currencyGraphStore`** | `currencyGraphStore.ts` | Caches the multi-directed currency graph used by the DFS algorithm to find conversion routes (FX Chain Algorithm). |
| **`fxCardInversionStore`** | `$lib/features/fx/fxCardInversionStore.ts` | UI-specific domain state tracking which FX pairs the user has "flipped" visually (e.g., viewing USD/EUR instead of EUR/USD). |

## 📐 Architecture & Flow (Portfolio Page Cache)

The frontend does not compute the portfolio. One `POST /api/v1/portfolio/report` runs the backend engine and returns the summary, the daily history, the allocation history, the data-quality report, and whichever optional series the caller asked for. What the frontend decides is **when to ask again**. Every portfolio view keeps its answers for the session and follows one rule, *stale-while-revalidate*: a write marks the cached answers stale and keeps them; a page shows what it has at once, asks again in background, and moves to the fresh figures when they land. There is no time-based TTL.

```mermaid
---
config:
  layout: elk
---
graph TD
    subgraph Signals ["Signals"]
        Axios["🌐 axios response interceptor (zodios-client.ts)"]
        Refresh["🔄 Refresh button (requestPortfolioRefresh)"]
        Prices["⏳ End of a price catch-up (notifyPricesCaughtUp)"]
    end

    Bus["📣 portfolioMutation.ts (isPortfolioAffectingMutation, dispatch)"]

    subgraph Caches ["Session caches: mark stale, keep the answer"]
        Report["🧠 portfolioStore (invalidate)"]
        Risk["🛡️ riskStore (markRiskStale)"]
        Lots["📦 lotsAnalysisStore (own mark)"]
        Allocation["🥧 allocationCache (own mark)"]
        PriceStores["🏭 asset price and FX registries (markStale on every store)"]
    end

    subgraph Page ["Dashboard page"]
        Peek["peekReport: synchronous, at init"]
        Render["Render the cached report: no skeleton, tweens start at their value"]
        Fetch["fetchReport in background: only if stale, missing or forced"]
        Update["Apply the fresh report: tweens move from old to new"]
    end

    API["🐍 POST /api/v1/portfolio/report"]

    Axios -->|"method, URL, response body"| Bus
    Refresh -->|"kind: refresh"| Bus
    Prices -->|"kind: prices"| Bus
    Bus --> Report
    Bus --> Risk
    Bus --> Lots
    Bus --> Allocation
    Bus -->|"kind: prices only"| PriceStores
    Bus -->|"kind: prices, after the dispatch"| Fetch
    Report -.->|"report + stale flag"| Peek
    Peek --> Render
    Render --> Fetch
    Fetch -->|"one request per key"| API
    API -->|"stored under the mark it was asked in"| Report
    Fetch --> Update
```

### 🧠 `portfolioStore`: the report cache

- **One key per question** (`reportKey`): `user | broker ids sorted | dateFrom | dateTo | targetCurrency`, followed by one suffix per include flag (contribution, breakdown, history, allocation history, broker P&L history, P&L candles, income, cost, deposit, and acquisition-funding series). `fetchReport()` and `peekReport()` build it the same way.
- **`invalidate()`** moves the mark: every cached report becomes stale and **stays** in the cache.
- **`peekReport(...)`** reads synchronously the key that `fetchReport()` would ask with the same arguments (without `force`): `{report, stale}`, or `null` when that question was never answered.
- **`fetchReport(...)`**:
    - serves a fresh entry without asking, unless `force` is set;
    - asks a stale, missing, or forced key **once per key**: a caller joins the request in flight, unless that request left before the last mark;
    - never discards an answer because of a mark — only a session change or `resetPortfolioCache()` does, and the promise then resolves `null`;
    - stores an answer asked before the last mark still stale, and never over a newer one;
    - resolves `null` when the request fails, with the message in `portfolioError()`, and keeps the stale entry for `peekReport()`.
- **`resetPortfolioCache()`** is the hard clear. Registered as a client-session reset, it forgets every report and every request in flight on logout or account change, so a page never shows another account's figures.

### 📣 `portfolioMutation`: the signal bus

The axios response interceptor (`frontend/src/lib/api/zodios-client.ts`) passes the method, the URL, and the response body of every **successful** response to `notifyPortfolioMutation()`. `isPortfolioAffectingMutation()` keeps the writes that change what a portfolio view shows, and the bus dispatches `{kind: 'mutation', method, path}` to every listener registered with `registerPortfolioMutationListener()`. The **Refresh** button goes through the same bus: `requestPortfolioRefresh()` dispatches `{kind: 'refresh'}`. So does the end of a price catch-up, with a signal of its own: `notifyPricesCaughtUp()` dispatches `{kind: 'prices'}`. The **Updating prices…** tracker (`frontend/src/lib/features/price-refresh/priceRefresh.ts`) sends it when a catch-up is over, if it saw one of the catch-up's jobs running and the catch-up brought something up to date (`last_refreshed`): see [Updating prices…](../components/features/live-ticker.md#price-refresh). The report, risk, lots and allocation caches mark their answers stale on any kind; the asset price and FX registries mark their stores stale on `prices` alone ([The other listeners](#the-other-listeners)); the Dashboard and the broker detail page (both `PortfolioView`), while on screen, also reload on `prices` ([How a page uses the cache](#how-a-page-uses-the-cache)).
The bus never spins the **Refresh** button: it waits only for the requests its page tracks in `pageBusy`, and a reload on `prices` tracks none ([Page busy](app-state.md#page-busy)).

| Write (under `/api/v1`) | Counts as a change |
|:------------------------|:-------------------|
| `POST /transactions/commit` | Always |
| `POST`/`DELETE /brokers`, `PATCH /brokers/{id}`, `PUT /brokers/{id}/access`, `PATCH`/`DELETE /brokers/{id}/access/me` | Always |
| `POST`/`PATCH`/`DELETE /assets` | Always |
| `POST /assets/merge` | Unless the answer says `dry_run: true` |
| `POST /assets/prices/sync` | When a result has `points_changed > 0` or `events_changed > 0` |
| `POST`/`DELETE` on the other `/assets/prices…` paths | Always, except `/prices/query` and `/prices/period-changes` (reads) |
| `POST /assets/prices/current` | When an item carries a quote (a number, no error, `source` not `db:*`) whose value or `as_of_date` differs from the last one seen for that asset, or is the first one seen (`currentPriceChange.ts`); `DELETE` always |
| `POST`/`DELETE` on `/assets/events…` | Always, except `/events/query` |
| `POST`/`DELETE` on `/assets/provider…` | Always, except `/provider/probe` and `/provider/impact` (dry runs) |
| `POST /assets/profile/refresh` | When a result has a non-empty `written` |
| `DELETE /assets/profile` | When `total_deleted > 0` |
| `POST /fx/currencies/sync` | When `total_points_changed > 0`; without a total, when a result has `points_changed > 0` |
| `POST`/`DELETE /fx/currencies/rate`, `POST`/`DELETE /fx/providers/routes` | Always |

Reads and failed requests count as nothing. An answer the rules cannot read (a sync without `results`, a merge without `dry_run`) counts as a write: a stale view nobody refreshes is worse than one request too many. `POST /assets/prices/current` persists today's candle, but only when a provider's quote for today differs from the stored close, so it is a write only when its answer changed a number: `notifyPortfolioMutation` compares each quote with the last one seen (a map kept per session in `currentPriceChange.ts`, dropped at the account change and at every other signal of the bus, since a sync or a manual price may have moved the stored close). A fallback to the stored price (`source: db:*`), an error, a paused provider (`RATE_LIMITED`) or an unchanged quote sends no signal, so the live-price polls of the Dashboard (every 60 s) and of the Assets and asset pages no longer mark every portfolio view stale while the prices stand still. The comparison sees answers, not what the server wrote: the day's first candle depends on the server's own `today`, so the same quote and date across a server midnight can write a candle with no signal. `isPortfolioAffectingMutation()` is the source of truth: a new endpoint that changes portfolio figures belongs there.

!!! note "Known limit: a question can be born stale"

    The Assets page starts its live-price poll as soon as it mounts, when its period ends today (`startActivePolling()` runs the first poll with no delay), and so does an asset's page when the asset has a price provider. A question the page sends before that first answer lands is asked under the older mark: its answer is stored already stale, and the same question is sent again the next time it is asked.

    In the asset laboratory this concerns the two eligibility questions, one about the catalogue and one about the selection: on a return to the laboratory, from the list tab or from another page, between zero and two eligibility requests leave, depending on which questions had left before the last answer of a poll, and the laboratory waits for them (`queryEligibility()` hands out no stale verdict). The limit is accepted: the poll does write today's candle, so the rule stays. With a period that ends in the past neither page polls, and this mark does not happen.

### 👂 The other listeners

| Store | On any signal: a mutation, a refresh, a price catch-up | On a session change |
|:------|:---------------------------|:--------------------|
| `riskStore.svelte.ts` | `markRiskStale()`: query and eligibility answers are marked stale and kept, a remembered failure is dropped, nothing in flight is discarded. The catalogs describe the engine, not the portfolio, and are left alone. | `invalidateRisk()`, the hard reset: forgets everything, catalogs included, and discards every answer in flight. |
| `lotsAnalysisStore.svelte.ts` | Moves its own mark: every lots analysis is stale and kept, so `peekLotsAnalysis()` still returns it while `fetchLotsAnalysis()` asks again. | `resetLotsAnalysisCache()` |
| `allocationCache.ts` | Moves its own mark: every allocation answer is stale and kept, so `peekAllocation()` still returns it while `fetchAllocation()` asks again. | `resetAllocationCache()` |

All three follow the report's rules — one request per key, an answer stored under the mark it was asked in and never over a newer one — with these differences. `queryRisk()`, `fetchLotsAnalysis()` and `fetchAllocation()` **reject** on failure, leaving the previous answer cached. And a lots key is the user plus the request with its object keys sorted and its `broker_ids`, `requested_analyses`, and `selected_lot_ids` lists sorted, so the same question in any order shares one entry. `getRiskQuerySnapshot()` is the risk counterpart of `peekReport()`: `{key, status, response, error, stale}`.

An allocation key is the user plus the tab's question (scope, dimension, filters, with or without the history). A question without the history is also answered by the entry with it, the fresher of the two; never the other way round. The **Allocation** tab marks the cache stale itself when the page's `refreshVersion` moves, and opening the tab again marks nothing.

The two price registries listen on `prices` alone. `assetPriceStoreRegistry.ts` and `fxStoreRegistry.ts` register when they are imported, under their own names, and on `{kind: 'prices'}` call `markStale()` on every `TimeSeriesStore` they hold: the points stay readable, and the next read of a range asks the server again, once, so a price or FX page loaded after the catch-up shows the prices and rates it brought. A `mutation` or a `refresh` leaves them alone: the live-price poll writes today's candle, a mutation, every 30 s on an asset's page, and would otherwise turn every cached series stale each time. See [Registries & Caches](registries.md#how-it-works).

One component listens too. `AssetEventPicker.svelte`, the **Linked Event** field of the [transaction form](../components/features/transaction-form.md), registers with `registerPortfolioMutationListener()` under a key of its own instance (`asset-event-picker:<uid>`, the uid random per picker, so two pickers never replace each other's listener) and unregisters in `onDestroy`. It reacts only to a `mutation` on `/api/v1/assets/events…` — a new event or **Edit this** from the form's mini modal, a data editor save — and ignores `refresh` and `prices`. It then clears its fetch key and reads the events around the transaction date again: `fetchEvents()` returns early on the same asset, date and range, so without this the field would keep showing an edited event's old values.

`dashboardViewStore.ts` is not on the bus. It keeps the Dashboard's `targetCurrency` and `brokerIds` per user in `sessionStorage` (`librefolio_dashboardView:<userId>`) through `readDashboardView()` and `writeDashboardView()`, so a return asks the key it left and the cache can serve it; `resetDashboardView()` forgets every user's view on logout or account change. The period already lasts the session in `dateRangeStore`.

### 🧮 How a page uses the cache

The Dashboard and the broker detail page are one component, `PortfolioView.svelte` (`frontend/src/lib/features/portfolio-view/`); the route pages are thin wrappers around it, and a broker page is the same code with a `brokerScopeId`. Its data logic (`loadAll()`, the contribution, the candles, the retries) is `portfolioData.ts` in the same folder. The steps below are the Dashboard's:

1. **At init, before the first render.** `readDashboardView()` restores the currency and the broker filter; the period comes from `dateRangeStore`. When the broker list is already in memory — any in-app return — the owned brokers are known at once (`brokersReady`), and `hydrateFromCache()` puts the `peekReport()` answer, and the cached contribution of the Period view, on screen. `setTweenHydration(() => summary !== null)` runs just before it, so a `TweenedValue` that mounts with a known figure starts at its value instead of counting up from 0. The cards of the Risk tab follow the context that `RiskLevelsPanel` sets itself, the nearest one (see **Risk** below).
2. **Owned brokers first.** On a cold load the broker list arrives in `onMount` (`ensureBrokersLoaded()`), and nothing is asked before `brokersReady`: a request without `broker_ids` is widened by the backend to every broker the user can see, Editor and Viewer ones included. When the user owns at least one broker, the report, contribution, and lots requests then carry the owned set from `getOwnedBrokers()` (role `OWNER`, share unset or above 0), or the filter's subset of it; with none, `loadAll()` never runs and the overview stays empty.
3. **`loadAll()`** peeks again, applies the cached report if it is not the one on screen, and calls `fetchReport()` only when the entry is missing, stale, or forced. The answer replaces the figures and the tweens move from the old values to the new ones. When the refresh fails with a cached report on screen, the figures stay and a toast reports the error. `loadContribution()` follows the same rule for the Period view: `contributionRefreshing` keeps the rows on screen instead of the skeleton of `contributionLoading`.
4. **Refresh** (`handleSync`, `data-testid="sync-button"`) calls `requestPortfolioRefresh()` — every cache marks its answers stale — bumps `refreshVersion`, which makes the risk and lots panels ask again with `force`, and runs `loadAll(true)`.
5. **After a price catch-up** the page reloads by itself ([Updating prices…](../components/features/live-ticker.md#price-refresh)). It registers the bus listener `dashboard-view:all:prices` (`${busy('view')}:${brokerScopeId ?? 'all'}:prices`) in `onMount` and removes it on destroy. On `{kind: 'prices'}` alone, the listener queues `reloadAfterPriceCatchUp()` with `queueMicrotask()`, so the reload runs after the dispatch, once every cache has marked its answers stale. The reload runs `loadAll(false, false, {background: true})`: without `force`, it asks again for the report the mark made stale, while the figures stay on screen. It touches neither `refreshVersion` nor `requestPortfolioRefresh()`, the signals of the user's **Refresh**, so no spinner turns on for it; the risk and lots panels reload on their own listener (see **Risk** and **Lots** below). Nor is it tracked by `pageBusy` (`frontend/src/lib/stores/app/pageBusy.svelte.ts`), whose `busy` the **Refresh** button follows (Y11), so the button neither waits nor spins for it. And with `background` the page does not say it is busy (Z-18): `reportLoading` does not turn on, and a stale cached contribution is asked again under `contributionInBackground`, a flag the root does not read, instead of `contributionRefreshing`, so the reload turns on neither `aria-busy` nor `data-busy` on the page's root (`data-testid="dashboard-page"`); a load the user asks for still does.

The panels and the broker detail page reuse the same pieces:

- **Risk** — `riskPanelController.svelte.ts`: when the store holds every base wave the panel needs (fresh or stale), `loadBase()` puts the `getRiskQuerySnapshot()` responses on screen with `initialLoading = false` and `refreshing = true`, sets `hydratedFromCache` on a first load, and refreshes through `queryRisk()`. Its own sync (`handleSynced()`) marks the answers stale as well, instead of forgetting them.
    - **After a price catch-up.** An `$effect` of the controller calls `onPricesCaughtUp()`: when a base wave is on screen it runs `loadBase(false, true)`, without `force` (the stale mark is what makes the store ask) and `silent`, so `refreshing` stays false and the figures stay as they are, outside `pageBusy`. With nothing on screen there is nothing to reload (the first load is its own), and the on-demand analyses the user ran (comparison, stress, replay, simulation) are left untouched.
    - **Tweens.** `RiskLevelsPanel` calls `setTweenHydration(() => controller.hydratedFromCache)`, so the tweened L2 cards (`numericValue` + `formatValue` in `L2Diversification.svelte`) start at their value when the cache served them. It is the nearest context for the panel's cards: the host page's own getter (`summary !== null` of `PortfolioView`, on the Dashboard and on the broker page alike, `PortfolioView.svelte:503`) does not reach them.
    - **Failed refresh.** `RiskLevelsPanel` wires `onrefreshfailed` to `toasts.error($t('risk.states.loadFailed'))`. The controller calls it, and leaves the figures on screen, only when they answer the very question whose refresh failed: `shownQuestion` holds the request keys of the two base waves whose answer — fresh or from the cache — is on screen. When the inputs moved (another period or currency) and the new question fails before any answer to it is on screen, the controller sets `loadError` instead, which replaces the levels with the error message: a failure never leaves the figures of the old question under the new inputs. A host that passes no `onrefreshfailed` gets `loadError` in both cases.
    - **Scope.** The Dashboard passes `scope={{kind: 'portfolio', broker_ids}}` over the brokers of the summary on screen, `appliedBrokerIds` of the portfolio data controller: every owned broker, or the subset the broker filter keeps (RSK-F). They move when the filtered report lands, not when the filter does, so the panel's money (`scopeValue`, the summary's net worth) and its percentages answer one scope; a subset prints `risk.internalSubset`. It mounts the panel only under `{#if canAsk}`, so no risk request leaves without `broker_ids` — the backend would widen it to every broker the user can see, Editor and Viewer ones included. Once the brokers are known, a user who owns none gets `common.noData` and nothing is asked.
- **Lots** — `LotsAnalysisPanel.svelte` shows `peekLotsAnalysis()` at once and calls `fetchLotsAnalysis()` only when the answer is stale, missing, or forced; a failed refresh keeps the lots on screen with a toast. Its `ready` prop holds every request until the host knows the broker scope (the Dashboard passes `canAsk`: the owned brokers are known and there is at least one), and `refreshVersion` forces both analyses again. After a price catch-up an `$effect` calls `onPricesCaughtUp()`: while the panel is open with an asset and `ready`, it asks the main analysis and the selection histories again, without `force`; the cache answers the stale ones, so the lots stay up with no loading state, and it is outside `pageBusy`.
- **Broker detail page** — `frontend/src/routes/(app)/brokers/[id]/+page.svelte` is a wrapper over the same `PortfolioView` with the broker as scope, so the single-broker report goes through the same `peekReport()` then `fetchReport()`, `setTweenHydration()`, and `requestPortfolioRefresh()` plus `refreshVersion` for the Refresh. After a price catch-up it reloads like the Dashboard's step 5, under the listener `broker-view:<id>:prices`: `loadAll(false, false, {background: true})`, and nothing else.

`TweenedValue.svelte` exports the hydration hook from its module script: `setTweenHydration(isHydrated)` sets `TWEEN_HYDRATION_CONTEXT` during a component's init, and every `TweenedValue` below it that mounts while `isHydrated()` is true starts at its value; later changes still tween.

### 🔔 Views that reload on a price catch-up {: #prices-reload }

The Dashboard and the broker page have their own listener, in `PortfolioView` (step 5). The other views on screen use one helper, `onPricesCaughtUp(reload)` (`frontend/src/lib/features/price-refresh/onPricesCaughtUp.ts`): it listens for `{kind: 'prices'}` alone and calls `reload` in a microtask after the dispatch, so every cache has already marked itself stale. It never throws, and returns the function that stops it. The views: the risk controller and the lots panel (above), the Assets list and an asset's page, the FX list and an FX pair's page. The flow, with the bus and the marks, is drawn in [Updating prices… — the reload](../components/features/live-ticker.md#price-refresh-reload).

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

None of them uses `refreshVersion` or `requestPortfolioRefresh()`: those are the user's **Refresh**, which spins the page's icon and says the page is busy. On the price and FX pages a store that a catch-up marked stale and that still holds points for the range (`TimeSeriesStore.isStale`) shows them at once and asks the server in background, with no loading state (rule D3; [Registries & Caches](registries.md#stale-reload)).

### 🔁 Lazy sections after a failure {: #lazy-report-retry }

Two sections of the report are left out of the page's main request and asked apart: the P&L candles of the growth chart (`includePnlCandles`, the expensive OHLC work) and the contribution of the Period view. While its view is on screen without the section, an `$effect` of the panel — `GrowthChart.svelte` (`viewMode === 'pnl'` on the candles) or `PositionsPanel.svelte` (`needsContribution`), both in `frontend/src/lib/features/dashboard/` — calls `onRequestPnlCandles` or `onRequestContribution`, which `PortfolioView` wires to its loader, `loadPnlCandles()` or `loadContribution()`, through `pageBusy.join()` ([Page busy](app-state.md#page-busy-triggers)). Before Y-24, a failed report started that loop again at once: `fetchReport()` resolved `null`, the loader's `finally` set its loading flag back to false, and the effect, which had read the flag, asked again — an endless stream of full report requests. `createLazyReportRetry()` (`frontend/src/lib/features/portfolio-view/lazyReportRetry.svelte.ts`) bounds it, one instance per section and per `PortfolioView`, both made in `portfolioData.ts`:

- **Four requests at most per scope.** The delays are `LAZY_REPORT_RETRY_DELAYS_MS`, `[2_000, 4_000, 8_000]`, each counted from the failure before it: a scope may be asked again 2 s after its first failure, 4 s after the second, 8 s after the third, and after the fourth no more, until the scope changes or `reset()`. The scope is the string `scopeKey()` builds (`portfolioDataScope.ts`). One scope is recorded at a time: `canAsk(scope)` lets any other scope ask, a failure of another scope starts over, and `succeeded()` forgets.
- **A reactive read, no clock.** `canAsk` reads a `$state` tick that moves only when a retry falls due and on `reset()`, so the effect that called the loader runs again by itself, and the page needs no timer of its own. No clock is read: only the timer says that a retry is due. `reset()` also cancels the pending timer; `dispose()` cancels it and wakes no reader afterwards.
- **The loader's side.** Its guard reads `canAsk(askedScope)` before the first `await`, which makes it a dependency of the panel's effect. An answer that lands after the scope changed is dropped, neither applied nor counted; otherwise the loader records `failed()` or `succeeded()` before its `finally` lets the loading flag go, so the effect that the flag wakes already sees the failure.
- **One shared implementation** (`portfolioData.ts`, used by `PortfolioView.svelte` on both pages): `candlesRetry` and `contributionRetry`, disposed with the controller (`dispose()`); the scope is `scopeKey()` of the request: the broker ids (`all` when none), start, end, currency and the share flag. `loadContribution()` checks it whoever calls it, `loadAll()` refreshing a stale cached contribution included. The Refresh, `handleSync()`, calls `data.resetRetries()` first, which calls `reset()` on both. On the broker page the scope carries the broker id.

The retry adds nothing on screen (an indicator and an error state for the candles are backlog Y-18). Its tests: `frontend/src/lib/features/portfolio-view/lazyReportRetry.svelte.test.ts` (Vitest in `jsdom`, `./dev.py test front-portfolio store-unit`) pins the schedule, the scope, `succeeded`, `reset`, `dispose`, an effect woken when a retry falls due, and that no clock is read; `frontend/e2e/portfolio/lazy-report-retry.spec.ts` (`./dev.py test front-portfolio lazy-report-retry`) drives Playwright's page clock while the section under test is answered 500: on both pages the candles and the contribution are asked four times at most, a retry that succeeds draws its candles, and a period change or the Refresh asks again.
