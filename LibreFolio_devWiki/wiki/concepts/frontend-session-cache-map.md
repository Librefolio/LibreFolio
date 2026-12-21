---
title: "Frontend session caches (1.4): one set of mechanics, and the map of who keeps what"
category: concept
date: 2026-12-10
tags: [frontend, stores, cache, performance, stale-while-revalidate, portfolio-bus, release-1.4, perf]
related:
  - concepts/stale-while-revalidate-page-cache
  - decisions/transactions-trusted-ten-minutes
  - problems/live-price-poll-aged-every-cache
  - concepts/entity-store-pattern
  - concepts/discard-the-answer-not-the-question
  - concepts/prices-current-side-effect
  - problems/spa-logout-cross-user-cache-leak
  - sources/perf-lanes-1-4-2026-12
---

# Concept: the frontend session caches of 1.4

## Definition

Between 04/12 and 10/12/2026 two performance lanes (PERF-A, PERF-B) and the button lane BTN-R (ALLOC-2) gave a session cache to
almost every read the SPA repeated on each visit: plugin lists, FX routes, users, the asset catalogue, asset profiles,
risk answers, Allocation answers, the positions chart, FX signals and period changes, rolling returns, the
Transactions rows and the world map. Before that the rule E1 of
[[concepts/stale-while-revalidate-page-cache]] covered only the portfolio report, risk and lots.

They all follow E1: an answer is kept for the session, a change marks it old, and the page shows it while it asks
again. There is one exception: transaction rows are trusted for **ten minutes** at most
([[decisions/transactions-trusted-ten-minutes]]). The work started from a read-only inventory of 23 places that asked
the server again on every mount. That inventory is in the coordinator paper `PERF-richieste-ripetute-20261204.md`.

## The mechanics every cache shares

1. **The account is part of the key, or the session reset empties it.** Every module registers
   `registerClientSessionReset()` (`stores/app/clientSession.ts`). A request still out when the account changes is
   dropped or rejects. One account never receives another's answer (see [[problems/spa-logout-cross-user-cache-leak]]).
2. **An answer is filed under the mark its request left with.** Each cache keeps a counter: a mark, an epoch or a
   generation. A signal moves it. An answer that left before the signal is stored as old, or asked again, and never
   over a newer answer (an `order` number). This is [[concepts/discard-the-answer-not-the-question]] applied to caches.
3. **A failure is never kept.** The next reader asks again. A stale entry that was already there stays.
4. **Concurrent readers share one request** (a pending promise per key).
5. **Three things age an entry:**
   - the portfolio bus (`registerPortfolioMutationListener`, kinds `mutation`, `refresh`, `prices`);
   - the module's own `invalidate…()`, for writes the bus does not classify (plugin settings, users, the profile);
   - a page's own «Reload» button.
6. **Each listener decides which writes it ignores.** This is where the savings come from. `POST /assets/prices/current`
   is the live poll, so a cache that does not depend on today's price must skip it. Otherwise the cache is useless
   (see [[problems/live-price-poll-aged-every-cache]]). FX writes do not touch the asset catalogue, and price and event
   writes do not touch a profile.
7. **Two kinds of invalidation.** Most caches *mark old and keep* (SWR): the page draws the old answer and reads again.
   The FX answers and the rolling-return answers are *forgotten*: they are cheap, keyed per pair, and the page reads only
   the ones that are missing.
8. **The spinner shows only for a key never seen.** A read in background keeps `loading` false, otherwise the chart
   falls back to its skeleton.

## The map (code at `b807ad21c`)

Paths are under `frontend/src/lib/`.

| Cache | Module | Key | Aged by | Ignores | Commit |
|---|---|---|---|---|---|
| Enrichers, asset providers, import plugins, FX providers | `stores/reference/pluginCatalogues.ts` on `referenceCatalogue.ts` | one per session | `savePluginSettings` (even when it fails halfway), «Refresh» | every bus mutation | `3857b1224`, `87e3e1439` |
| FX routes | `stores/reference/fxRoutesStore.ts` | one per session | POST/DELETE `fx/providers/routes` (bus), `invalidateFxRoutes`, page «Reload», «Refresh» | — | `2ebe832bd`, `21d15e622` |
| FX provider graph | `stores/currencyGraphStore.ts` | reads `fxProviderCatalogue` | as the plugin catalogues (`savePluginSettings`, «Refresh»); the graph itself is never invalidated | — | `dd4aaf3c5` |
| User directory (`users/search q:''`) | `stores/reference/userDirectory.ts` | one per session | own profile and avatar, `UsersTab` actions, welcome page, `DELETE /users/{id}`, «Refresh»; an unknown uploader asks again once per id | — | `1670cfc54` |
| User settings | `stores/app/settings.ts` (`current()`) | one per session | «Refresh» ages them | — | `d74255e6f` |
| Asset catalogue (`GET /assets/query`) | `stores/reference/assetStore.ts` on `entityStore.markStale()` | one per session | `transactions/commit`, `/assets` writes, merge, provider, brokers, users, «Refresh», page «Reload» | prices, events, FX | `73b83daa8` |
| Asset profiles and matrix rows | `features/assets/profile/profileStore.ts` (`readAssetProfiles`), `features/risk/matrixMetadata.svelte.ts` | per asset | `/assets…` writes, «Refresh» | `/assets/prices*`, `/assets/events*` | `a83d9b4f1`, `7df8b856f` |
| Lab eligibility, position value | `riskStore.queryEligibility`, `portfolioStore.fetchReport` | the question | every signal (`markRiskStale`) | — | `25c7ecb9c`, `cddd3b2db` |
| Allocation answers | `features/allocation/allocationCache.ts` | user + `allocationAskKey` | every signal; the tab's `refreshVersion` | — | `27e9b9556` |
| Positions chart: series and rolling views | `createChartMemory` in `features/dashboard/positionsSeriesController.ts` | scope **without** the page's `version`; 24 and 500 entries | every signal; the page's `version` moving | — | `a5399515a`, `f1b1d44b9` |
| FX card signals, FX period changes | `stores/signalResultCache.ts` (`fxCardSignalAnswers` 256, `fxPeriodChangeAnswers` 1000, `fxAnswerGenerations`) | per pair, day and range start, plus the pair store's generation | FX writes, «Refresh», price catch-up; forgotten, not kept | non-FX mutations | `2996d2725`, `1eb073dbc` |
| Rolling returns (FX list, asset list, compared pairs on an asset page) | `features/signals/calendarReturnAnswers.ts` | the exact request | conversions: FX writes, «Refresh», catch-up, «Reload»; compared assets: `/assets…` writes; forgotten | `prices/current` | `fabd9e37f` |
| Transactions page list; Transactions tab of Dashboard and broker | `features/transactions/transactionsFreshness.ts`, `transactionsListCache.ts`, `features/portfolio-view/portfolioTransactionsCache.ts` (8 keys) | page: one list; tab: period + brokers | every signal, own «Reload», **ten minutes** | `prices/current`, `/fx/` | `e039f3743`, `a5fc0b42b`, `4f50be005`, `0f66cdfd6` |
| World map (`static/data/world.json`, about 1 MB) | `components/charts/worldMap.ts` | one per visit, not per account | never; a failure is not kept | — | `55d4f3d3a`, `c0683cbed` |
| Live-price filter of the bus | `stores/portfolio/currentPriceChange.ts` | per asset | any other signal; session | — | `fe94bbb19` |

## What stays fresh on purpose

- **«Edit» of an asset reads from the server.** The PATCH sends every field, so editing from the cache could overwrite
  someone else's newer change (`assetEditData.ts`).
- The admin's **global settings editor**, `system/info` and the diagnostics in About (people copy a bug report from
  there), and the Changelog's «check now».
- The **by-id reads of the transaction form and Bulk** (inventory point 19, lot 5b). They were measured at under 3 KB and
  8 ms each. The two pickers cannot be rebuilt from a kept list without redoing the server's filter. And «Delete» of a
  parent must see charges added by someone else. Closed as «not doing» on 05/12.
- Not touched, rated low value: the Files page tabs, broker modals, the AI Export snapshot per «Copy», and provider
  search on a retyped query (points 18, 20, 21, 23).
- `TimeSeriesStore.invalidateAll()` still clears. Only `markStale()` keeps the points (see
  [[concepts/timeseries-store-pattern]]).

## Traps found on the way

- **`txStore` cannot be the cache.** The Transactions tab replaces it with a subset per broker and period, and Bulk and
  `?highlight=` add rows to it. The page keeps its own list and fills `txStore` again when it draws a list it still
  trusts. When the list is old, it empties `txStore` instead.
- **A per-page counter cannot enter a module-level key.** The positions chart's `version` starts again on every mount.
  It now moves the mark inside the page (`pageWatch()`) instead.
- **The bus first missed two cases.**
  - An admin deleting an account (`c1b96f5f4`): the brokers it last owned go away with their transactions.
  - `POST /assets/provider/impact`, a dry run, was counted as a write (`8948193ea`).
- **E2E tests: a write through `page.request` comes from «someone else».** The SPA does not hear it until «Refresh»,
  «Reload» or a full `page.goto`. `fx-list` FB-7c now presses the Brokers page's «Refresh» (`806c68f61`).
- **E2E tests: a route held after the page has loaded misses the read made at mount.** The Transactions page reads the
  import plugins when it mounts. `tx-import-upload` now holds the route before a full load (`49cc9a0a1`).
- **Module state survives between Vitest cases.** Reset the cache, or start a new client session
  (`transitionClientSession`), in every case.
- **Tests that read a source with a regex** break on a harmless rewrite (`.filter(…).map(` on two lines, train 19).
  The light checks of a lane now include every test that reads the source of a touched file.

## Source files

| Role | Path |
|------|------|
| Session catalogue factory | `frontend/src/lib/stores/reference/referenceCatalogue.ts` |
| Plugin catalogues | `frontend/src/lib/stores/reference/pluginCatalogues.ts` |
| FX routes, user directory | `frontend/src/lib/stores/reference/fxRoutesStore.ts`, `frontend/src/lib/stores/reference/userDirectory.ts` |
| Asset catalogue, entity store `markStale` | `frontend/src/lib/stores/reference/assetStore.ts`, `frontend/src/lib/stores/core/entityStore.ts` |
| Profiles and matrix metadata | `frontend/src/lib/features/assets/profile/profileStore.ts`, `frontend/src/lib/features/risk/matrixMetadata.svelte.ts` |
| Allocation answers | `frontend/src/lib/features/allocation/allocationCache.ts` |
| Positions chart memory | `frontend/src/lib/features/dashboard/positionsSeriesController.ts`, `frontend/src/lib/features/dashboard/positionsRolling.ts` |
| FX answers, rolling returns | `frontend/src/lib/stores/signalResultCache.ts`, `frontend/src/lib/features/signals/calendarReturnAnswers.ts` |
| Transaction rows | `frontend/src/lib/features/transactions/transactionsFreshness.ts`, `frontend/src/lib/features/transactions/transactionsListCache.ts`, `frontend/src/lib/features/portfolio-view/portfolioTransactionsCache.ts` |
| World map | `frontend/src/lib/components/charts/worldMap.ts` |
| Bus and live-price filter | `frontend/src/lib/stores/portfolio/portfolioMutation.ts`, `frontend/src/lib/stores/portfolio/currentPriceChange.ts` |
| Developer manual | `mkdocs_src/docs/developer/frontend/state/domain-state.md`, `mkdocs_src/docs/developer/frontend/state/reference-state.md` |
| Inventory | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-richieste-ripetute-20261204.md` |
