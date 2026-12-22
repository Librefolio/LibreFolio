# 🧠 Domain & Feature State

The **Domain & Feature State** houses the stores that hold the app's business data: the portfolio report cache,
the transaction ledger, the foreign exchange (FX) graph. These stores often consume data from both Reference State and
Registries.

## 🗂️ Stores

| Store | Location | Purpose |
|:------|:---------|:--------|
| **`portfolioStore`** | `$lib/stores/portfolio/portfolioStore.svelte.ts` | Session cache of the unified portfolio report (`POST /api/v1/portfolio/report`): see [The Report Cache](domain-state/report-cache.md). |
| **`portfolioMutation`** | `$lib/stores/portfolio/portfolioMutation.ts` | The signal bus: tells the portfolio caches that a write changed what they show, that the user asked for a refresh, or that the server caught up on prices. See [The Signal Bus](domain-state/mutation-bus.md). |
| **`lazyReportRetry`** | `$lib/features/portfolio-view/lazyReportRetry.svelte.ts` | When a page may ask again for a lazy section of the report after a failure: see [Lazy Sections After a Failure](domain-state/lazy-retry.md). |
| **`lotsAnalysisStore`** | `$lib/features/brokers/lots/lotsAnalysisStore.svelte.ts` | Session cache of `POST /api/v1/portfolio/lots/analysis` (the FIFO lots panel), under the same stale-while-revalidate rule. |
| **`allocationCache`** | `$lib/features/allocation/allocationCache.ts` | Session cache of `POST /api/v1/portfolio/allocation` (the **Allocation** tab), under the same stale-while-revalidate rule. |
| **`dashboardViewStore`** | `$lib/features/dashboard/dashboardViewStore.ts` | The Dashboard's target currency and broker filter, per user, in `sessionStorage`. |
| **`riskStore`** | `$lib/features/risk/riskStore.svelte.ts` | Session cache of the risk catalogs, of `POST /api/v1/risk/query`, and of the `POST /api/v1/risk/eligibility` verdicts. |
| **`trajectoryStore`** | `$lib/features/risk/trajectoryStore.svelte.ts` | Session memory of the risk/return tracks, layer by layer: see [The Memory of the Tracks](../../backend/risk/architecture/frontend.md#trajectory-store). |
| **`txStore`** | `$lib/features/transactions/txStore.svelte.ts` | The master ledger of user transactions. Supports infinite scrolling, complex filtering, and bulk operations. |
| **`currencyGraphStore`** | `currencyGraphStore.ts` | Caches the multi-directed currency graph used by the DFS algorithm to find conversion routes (FX Chain Algorithm). |
| **`fxCardInversionStore`** | `$lib/features/fx/fxCardInversionStore.ts` | UI-specific domain state tracking which FX pairs the user has "flipped" visually (e.g., viewing USD/EUR instead of EUR/USD). |

## 📐 Architecture & Flow (Portfolio Page Cache)

The frontend does not compute the portfolio. One `POST /api/v1/portfolio/report` runs the backend engine and returns
the summary, the daily history, the allocation history, the data-quality report, and whichever optional series the
caller asked for.

What the frontend decides is **when to ask again**. Every portfolio view keeps its answers for the session and follows
one rule, *stale-while-revalidate*:

- a write marks the cached answers stale and keeps them;
- a page shows what it has at once, asks again in background, and moves to the fresh figures when they land;
- there is no time-based TTL.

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
        Tracks["📍 trajectoryStore (markTrajectoryStale)"]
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
    Bus --> Tracks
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

| Page | What it covers |
|---|---|
| 🧠 **[The Report Cache](domain-state/report-cache.md)** | `portfolioStore`: one key per question, `peekReport`, `fetchReport`, the hard reset |
| 📣 **[The Signal Bus](domain-state/mutation-bus.md)** | `portfolioMutation`: which writes count, the other listeners and how each one marks itself |
| 🧮 **[How a Page Uses the Cache](domain-state/page-cache.md)** | The Dashboard's steps, the risk and lots panels, the views that reload after a price catch-up |
| 🔁 **[Lazy Sections After a Failure](domain-state/lazy-retry.md)** | The bounded retry of the P&L candles and the contribution |

---

## 🔗 Related

- 📚 **[Registries & Caches](registries.md)** — the price and FX time-series stores
- ⏳ **[Page busy](app-state/page-busy.md)** — the requests the page's Refresh button waits for
- 🔄 **[Updating prices…](../components/features/live-ticker/price-refresh.md)** — the catch-up that sends `prices`
