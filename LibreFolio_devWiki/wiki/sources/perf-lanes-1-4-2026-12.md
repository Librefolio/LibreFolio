---
title: "Release 1.4 performance lanes PERF-A and PERF-B (04–10/12/2026): repeated reads become session caches"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/
tags: [frontend, cache, performance, stale-while-revalidate, release-1.4, perf, allocation, transactions, signals]
related:
  - concepts/frontend-session-cache-map
  - decisions/transactions-trusted-ten-minutes
  - problems/live-price-poll-aged-every-cache
  - problems/ppo-computed-on-simple-averages
  - concepts/stale-while-revalidate-page-cache
---

# Source: the PERF lanes of release 1.4

## Summary

On 04/12/2026 the developer said «let's work on performance, the UI side is practically there». The coordinator
asked a read-only agent for an inventory of the frontend reads that were repeated with no cache. It found 23 places,
ranked by payload × frequency and inferred from the code, not measured. They are written up in
`00_coordination/PERF-richieste-ripetute-20261204.md` with five proposed lots. Two lanes did the work:

- **PERF-A**: reference catalogues, the asset catalogue, FX routes on the pages, rolling returns, the Transactions
  list and tab, and the live-price filter of the bus (ALLOC-2 b);
- **PERF-B**: risk reuse, FX card signals and period changes, the positions chart memory, and the PPO fix.

The Allocation cache (ALLOC-2) and the shared world-map loader (with ALLOC-3) came from the button lane BTN-R, in the
same days. There was no journal plan: the analyses and checkpoints are lane notes, and four of them were copied into
`00_coordination/`. Most lots were delivered «light» (Vitest one file at a time, gates, no E2E; 5a2 also ran its E2E on the lane). The
trains ran the E2E and the full suites.

## Lots and what they delivered

| Lot | Inventory points | Delivered | Main commits |
|---|---|---|---|
| ALLOC-2 (BTN-R) | — | Allocation answers per question; the bus counts profile writes and stops counting `provider/impact` | `27e9b9556`, `8948193ea` |
| PERF-1 | 8, 9, 10, 11, 16 (in part), 17, 22 | `createReferenceCatalogue`; plugin, FX-route and user lists once per session; About reads the catalogues; user settings reused | `3857b1224` … `c1c13a372` |
| PERF-1b, 1c | — | FX page: a failed «Reload All» keeps the pair list and the cards' rates, with a toast | `25c36eeab`, `b06255a28` |
| PERF-1d | — | the FX provider graph reads the FX provider catalogue | `dd4aaf3c5` |
| PERF-2 | 1, 2 | asset pages, the modal, the browse arrows and the FX pages read `assetStore`; `entityStore.load()` and `markStale()`; an account deletion goes on the bus | `25f6ef567`, `73b83daa8`, `c1b96f5f4`, `426b0131b` |
| PERF-3 | 5, 6, 7 | lab eligibility through `riskStore`; a position value from `portfolioStore`; matrix metadata and bulk profiles kept | `7df8b856f`, `25c7ecb9c`, `cddd3b2db`, `a83d9b4f1` |
| PERF-3b | — | developer-manual note «a question can be born stale» | `a70ad3561` |
| PERF-4a | 13 (in part) | FX card signals and period changes kept per pair | `2996d2725`, `1eb073dbc` |
| PERF-4 (15) | 15 | positions chart series and rolling views kept (`createChartMemory`) | `a5399515a`, `f1b1d44b9` |
| PERF-4 | 13, 14 | rolling returns kept on the FX list, the asset list and the asset page | `fabd9e37f` … `39c6c2018` |
| PERF-5a, 5a2 | 3 | Transactions page list kept; locked rows and a notice when it is old | `e039f3743`, `917c9bef6`, `1706602c5` |
| PERF-5c | 4 | Transactions tab rows per key; one freshness mark | `467d2a513`, `a5fc0b42b` |
| PERF-5 «ten minutes» | 3, 4 | ten-minute limit, locked rows in the tab too | `4f50be005`, `0f66cdfd6`, merge `cd8e08edf` |
| PERF-5b | 19 | **not done** (measured small; freshness needed) | — |
| ALLOC-2 b | — | live-price answers count only when a number changes | `fe94bbb19` |
| ALLOC-3 + loader (BTN-R) | 12 | `world.json` loaded once per visit, shared by every map | `55d4f3d3a`, `c0683cbed` |
| PPO-EMA | — | PPO on exponential averages | `d7ff860ae` |

Points 18, 20, 21 and 23 (Files tabs, AI Export snapshot, broker modals, provider search) were left out as low value.

## Measurements (generic, test database)

Each lot counted requests in a real browser on the lane's test server, before and after. It did not time the
rendering. The test database is small, so server times were a few milliseconds. What the user sees is the loading box
or skeleton that no longer appears.

| Tour | Before → after |
|---|---|
| PERF-1: Files, Settings tabs, About twice, FX, a pair, Assets, an asset, its modal twice | the nine catalogue reads 42 → 10; all API calls 125 → 93. `GET /assets/provider` 8 → 1, `GET /settings/user` 6 → 1 |
| PERF-2: Assets, an asset, next ×2, previous, back, FX, a pair, back | `GET /assets/query` 16 → 1; all API calls 98 → 83 |
| PERF-3: asset lab return; language change; asset Risk tab return | profile and row reads 1 → 0; the position report 1 → 0; eligibility 0–2 depending on the poll race |
| PERF-5a: back to Transactions from Dashboard, Settings, Assets, Brokers | 3 requests (list, partners, events) → 0 per return; after «Refresh» still 3, with the rows on screen |
| PERF-5 ten minutes (`Date.now` moved forward 11 min) | within 10 min: 0 requests; after 11 min: 3, rows `inert` for about 100 ms, then the new ones |
| ALLOC-2 b: Allocation tab, then Overview through 5 polls, then back | `POST /portfolio/allocation` on return 1 → 0; an idle Dashboard still sends 10 requests in 5 min |

## Key takeaways

- One rule (E1) now covers almost every frontend read. The exception is transaction rows, trusted for ten minutes,
  because the commit has no `updated_at` precondition. See [[decisions/transactions-trusted-ten-minutes]].
- The saving depends on what each listener **ignores**. The live poll made every cache useless until it was filtered,
  first per path and then at the bus. See [[problems/live-price-poll-aged-every-cache]].
- Everything that writes on behalf of the user and is not on the bus needs its own invalidation: plugin settings,
  user actions, an account deletion, a profile write.
- A cached answer is never a starting point for a write. «Edit» of an asset reads fresh, and old transaction rows are
  locked and leave `txStore`.
- E2E tests that change data through `page.request` now behave like «another user». They must press «Refresh» or
  load the page again. The full map and the traps are in [[concepts/frontend-session-cache-map]].
- The PPO fix ([[problems/ppo-computed-on-simple-averages]]) is a signal-correctness lot given to PERF-B. It is not a
  performance finding.

## Wiki Pages Updated

- Created: [[concepts/frontend-session-cache-map]], [[decisions/transactions-trusted-ten-minutes]],
  [[problems/live-price-poll-aged-every-cache]], [[problems/ppo-computed-on-simple-averages]].
- Proposed edits (historian): [[concepts/stale-while-revalidate-page-cache]], [[concepts/prices-current-side-effect]],
  [[concepts/entity-store-pattern]].

## Source files

| Role | Path |
|------|------|
| Inventory and lots | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-richieste-ripetute-20261204.md` |
| PERF-5 analysis and checkpoints | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5-analisi.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5a-CHECKPOINT.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5a2-CHECKPOINT.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5c-CHECKPOINT.md` |
| Developer answers of 10/12 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/RECAP-notte-20261210.md` |
| Developer manual (bus, listeners, catalogues) | `mkdocs_src/docs/developer/frontend/state/domain-state.md`, `mkdocs_src/docs/developer/frontend/state/reference-state.md` |
| Bus | `frontend/src/lib/stores/portfolio/portfolioMutation.ts` |
| Catalogue factory | `frontend/src/lib/stores/reference/referenceCatalogue.ts` |
