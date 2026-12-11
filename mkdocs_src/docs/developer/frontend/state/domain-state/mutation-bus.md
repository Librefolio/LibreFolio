# 📣 The Signal Bus: `portfolioMutation`

`portfolioMutation` (`$lib/stores/portfolio/portfolioMutation.ts`) tells the portfolio caches that their answers may be
out of date. It carries three kinds of signal, and every listener registered with
`registerPortfolioMutationListener()` receives them.

| Kind | Sent by | When |
|---|---|---|
| `{kind: 'mutation', method, path}` | the axios response interceptor (`frontend/src/lib/api/zodios-client.ts`) → `notifyPortfolioMutation()` | a **successful** write that `isPortfolioAffectingMutation()` keeps |
| `{kind: 'refresh'}` | the **Refresh** button → `requestPortfolioRefresh()` | the user asks |
| `{kind: 'prices'}` | the **Updating prices…** tracker (`frontend/src/lib/features/price-refresh/priceRefresh.ts`) → `notifyPricesCaughtUp()` | a catch-up is over, the tracker saw one of its jobs running, and it brought something up to date (`last_refreshed`): see [Updating prices…](../../components/features/live-ticker/price-refresh.md#price-refresh) |

Who reacts to what:

- The report, risk, lots and allocation caches mark their answers stale on any kind.
- The asset price and FX registries mark their stores stale on `prices` alone ([The other listeners](#the-other-listeners)).
- The Dashboard and the broker detail page (both `PortfolioView`), while on screen, also reload on `prices`
  ([How a page uses the cache](page-cache.md#how-a-page-uses-the-cache)).
- The bus never spins the **Refresh** button: it waits only for the requests its page tracks in `pageBusy`, and a
  reload on `prices` tracks none ([Page busy](../app-state/page-busy.md#page-busy)).

---

## ✍️ Which writes count {: #writes }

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

- Reads and failed requests count as nothing.
- An answer the rules cannot read (a sync without `results`, a merge without `dry_run`) counts as a write: a stale view
  nobody refreshes is worse than one request too many.
- `isPortfolioAffectingMutation()` is the source of truth: a new endpoint that changes portfolio figures belongs there.

### 💹 Live quotes

`POST /assets/prices/current` persists today's candle only when a provider's quote for today differs from the stored
close. So it is a write only when its answer changed a number:

- `notifyPortfolioMutation` compares each quote with the last one seen, in a map kept per session in
  `currentPriceChange.ts`.
- The map is dropped at the account change and at every other signal of the bus, since a sync or a manual price may
  have moved the stored close.
- A fallback to the stored price (`source: db:*`), an error, a paused provider (`RATE_LIMITED`) or an unchanged quote
  sends no signal. So the live-price polls of the Dashboard (every 60 s) and of the Assets and asset pages do not mark
  every portfolio view stale while the prices stand still.
- The comparison sees answers, not what the server wrote: the day's first candle depends on the server's own `today`, so
  the same quote and date across a server midnight can write a candle with no signal.

!!! note "Known limit: a question can be born stale"

    The Assets page starts its live-price poll as soon as it mounts, when its period ends today
    (`startActivePolling()` runs the first poll with no delay). So does an asset's page when the asset has a price
    provider. A question the page sends before that first answer lands is asked under the older mark: its answer is
    stored already stale, and the same question is sent again the next time it is asked.

    In the asset laboratory this concerns the two eligibility questions, one about the catalogue and one about the
    selection. On a return to the laboratory, from the list tab or from another page, between zero and two eligibility requests leave, depending on which
    questions had left before the last answer of a poll; the laboratory waits for them (`queryEligibility()` hands out
    no stale verdict).

    The limit is accepted: the poll does write today's candle, so the rule stays. With a period that ends in the past
    neither page polls, and this mark does not happen.

---

## 👂 The other listeners {: #the-other-listeners }

| Store | On any signal: a mutation, a refresh, a price catch-up | On a session change |
|:------|:---------------------------|:--------------------|
| `riskStore.svelte.ts` | `markRiskStale()`: query and eligibility answers are marked stale and kept, a remembered failure is dropped, nothing in flight is discarded. The catalogs describe the engine, not the portfolio, and are left alone. | `invalidateRisk()`, the hard reset: forgets everything, catalogs included, and discards every answer in flight. |
| `lotsAnalysisStore.svelte.ts` | Moves its own mark: every lots analysis is stale and kept, so `peekLotsAnalysis()` still returns it while `fetchLotsAnalysis()` asks again. | `resetLotsAnalysisCache()` |
| `allocationCache.ts` | Moves its own mark: every allocation answer is stale and kept, so `peekAllocation()` still returns it while `fetchAllocation()` asks again. | `resetAllocationCache()` |

All three follow the report's rules: one request per key, an answer stored under the mark it was asked in and never
over a newer one. The differences:

- `queryRisk()`, `fetchLotsAnalysis()` and `fetchAllocation()` **reject** on failure, leaving the previous answer
  cached.
- `getRiskQuerySnapshot()` is the risk counterpart of `peekReport()`: `{key, status, response, error, stale}`.
- A lots key is the user plus the request, with its object keys sorted and its `broker_ids`, `requested_analyses` and
  `selected_lot_ids` lists sorted: the same question in any order shares one entry.
- An allocation key is the user plus the tab's question (scope, dimension, filters, with or without the history).
- A question without the history is also answered by the entry with it, the fresher of the two; never the other way
  round.
- The **Allocation** tab marks the cache stale itself when the page's `refreshVersion` moves; opening the tab again
  marks nothing.

### 🏭 The price registries

`assetPriceStoreRegistry.ts` and `fxStoreRegistry.ts` register when they are imported, under their own names, and listen
on `prices` alone:

- On `{kind: 'prices'}` they call `markStale()` on every `TimeSeriesStore` they hold. The points stay readable, and the
  next read of a range asks the server again, once.
- So a price or FX page loaded after the catch-up shows the prices and rates it brought.
- A `mutation` or a `refresh` leaves them alone. The live-price poll writes today's candle, a mutation, every 30 s on an
  asset's page, and would otherwise turn every cached series stale each time.

See [Registries & Caches](../registries.md#how-it-works).

### 🗓️ The Linked Event picker

`AssetEventPicker.svelte`, the **Linked Event** field of the
[transaction form](../../components/features/transaction-form/linked-event.md), listens too:

- It registers under a key of its own instance (`asset-event-picker:<uid>`, the uid random per picker, so two pickers
  never replace each other's listener) and unregisters in `onDestroy`.
- It reacts only to a `mutation` on `/api/v1/assets/events…` (a new event or **Edit this** from the form's mini modal,
  a data editor save) and ignores `refresh` and `prices`.
- It then clears its fetch key and reads the events around the transaction date again. `fetchEvents()` returns early on
  the same asset, date and range, so without this the field would keep showing an edited event's old values.

### 🖥️ Not on the bus: `dashboardViewStore`

`dashboardViewStore.ts` keeps the Dashboard's `targetCurrency` and `brokerIds` per user in `sessionStorage`
(`librefolio_dashboardView:<userId>`), through `readDashboardView()` and `writeDashboardView()`. A return asks the key it
left, so the cache can serve it.

`resetDashboardView()` forgets every user's view on logout or account change. The period already lasts the session in
`dateRangeStore`.

---

## 🔗 Related

- 🧠 **[Domain & Feature State](../domain-state.md)** — the stores and the stale-while-revalidate rule
- 🧮 **[How a Page Uses the Cache](page-cache.md)** — what a page does with the marks
