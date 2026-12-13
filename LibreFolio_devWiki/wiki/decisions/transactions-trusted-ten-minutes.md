---
title: "Kept transaction rows are trusted for ten minutes, and drawn locked while they are read again"
category: decision
status: resolved
date: 2026-12-10
tags: [frontend, transactions, cache, performance, stale-while-revalidate, concurrency, release-1.4, perf]
related:
  - concepts/frontend-session-cache-map
  - concepts/stale-while-revalidate-page-cache
  - problems/live-price-poll-aged-every-cache
  - decisions/batch-only-split-promote
  - sources/perf-lanes-1-4-2026-12
---

# Decision: transaction rows are trusted for ten minutes

## Context

Before 1.4 the Transactions page read the whole list on every mount, then the partners outside the list and the
linked events: three requests and a loading box at every return. The Transactions tab of the Dashboard and of a
broker remembered only its last question. In the PERF inventory (04/12/2026) these were points 3 and 4.

Rule E1 ([[concepts/stale-while-revalidate-page-cache]]) says to keep the answer for the session with no time limit,
because only a write or «Refresh» makes it old. Transaction rows differ from the report in one way: **they can be
edited, and the commit has no precondition on the row.** `TXUpdateItem` carries no `updated_at`, so a kept row edited
here overwrites a newer change made by someone else, such as a shared broker, another tab, another device or the
server's scheduled sync. That change is never heard here, because it does not pass through this browser's bus.

## Options considered

1. **Pure E1, no time limit** (lot 5a as first delivered, 05/12). This saves the most requests. A row kept all session
   long can be older than another person's change, and saving it overwrites that change.
2. **Read again on every return, with the old rows locked on screen.** The loading box goes away, but none of the
   requests are saved.
3. **Add an `updated_at` precondition to the commit.** This is the right fix for concurrent edits, but it is a backend
   and API change outside the performance work. Two open tabs already had the same problem before 1.4.
4. **A ten-minute limit on top of E1** (developer decision, 09/12/2026). It is chosen.

## Decision

- **One mark for every kept transaction row** (`transactionsFreshness.ts`, `467d2a513`). The Transactions page list and
  the tab's rows both read it. Every bus signal moves the mark, except two:
  - `POST /assets/prices/current`, which writes only today's price;
  - writes under `/fx/`, since a transaction row carries no converted value.

  The Transactions page's own reload button also moves it (`ageTransactionsList()`), even when the read that follows
  fails. The tab's «Refresh» moves it through the bus. So does an account change.
- **A stamp `{mark, at}` is taken when the request leaves.** An answer is current when the mark has not moved and the
  request left at most `TRANSACTIONS_FRESH_MS` (ten minutes) ago. A clock set back counts as old (`4f50be005`).
- **What the user sees:**

  | Case | Result |
  |---|---|
  | Return within ten minutes, no signal | the rows show at once, usable, with no request |
  | Older than ten minutes, or after a signal | the old rows show at once but `inert`, the list is read again in background, and the new rows replace them all at once |
  | Key never read | spinner |
  | Background re-read fails | rows stay locked, a notice above the table (`tx-list-stale-notice`, `<testId>-stale-notice`), a toast |

- **No write path may start from an old row.** On an old list:
  - `txStore` is emptied, because the Bulk's «Search and add» and the import comparison read from it;
  - the window opened by `?highlight=` offers no «Edit»;
  - `onLoaded` never receives old rows.
- **The tab keeps at most 8 keys** (period + brokers, the key the request really sends). An answer that left before a
  signal is kept as old. One that left under another account is dropped.
- **Lot 5b is not done:** the by-id reads of the form and the Bulk stay fresh (see [[concepts/frontend-session-cache-map]]).

## Consequences

- Coming back to Transactions without a write costs no request, where before it cost three. The probes measured this
  on a small test database, so the server time saved was a few milliseconds. What the user notices is that the loading
  box is gone.
- Another person's change shows after ten minutes at most, after «Refresh», after one's own write, or after a browser
  reload. On the same field, **the last save wins**, as before 1.4. A row deleted meanwhile answers «Transaction N not
  found» and writes nothing, because the batch is all or nothing.
- **Accepted limit (developer, 10/12/2026: «leave as is»):** on «Refresh» or a save, the rows lock only after the
  forced report (`loadAll(true)`) returns. That took 47 ms in the probe. Until then the rows stay usable, as before
  the lot. Locking from the start of «Refresh» would change its flow. The lane advised doing it only if, on a real
  server, someone is seen clicking a row during «Refresh».
- Other limits:
  - Someone who stays on the view for more than ten minutes sees nothing re-read: the age is checked on return.
  - A superseded read, or one that ends after leaving the page, does not report its failure.
- The `updated_at` precondition (option 3) stays the fix for concurrent edits. It is not scheduled.

## Source files

| Role | Path |
|------|------|
| The mark, the stamp, the ten minutes, the bus exclusions | `frontend/src/lib/features/transactions/transactionsFreshness.ts` |
| Transactions page list | `frontend/src/lib/features/transactions/transactionsListCache.ts` |
| Page: locked list, stale notice, `txStore` emptied | `frontend/src/routes/(app)/transactions/+page.svelte` |
| Tab: rows per key | `frontend/src/lib/features/portfolio-view/portfolioTransactionsCache.ts` |
| Tab controller: `stale`, `refreshing`, `onReloadFailed` | `frontend/src/lib/features/portfolio-view/portfolioTransactions.svelte.ts` |
| Tab: `inert` list and notice | `frontend/src/lib/features/portfolio-view/PortfolioTransactionsTab.svelte` |
| Store the editors read | `frontend/src/lib/features/transactions/txStore.svelte.ts` |
| Analysis, who writes transactions, «before» measure | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5-analisi.md` |
| Lots 5a, 5a2, 5c | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5a-CHECKPOINT.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5a2-CHECKPOINT.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/PERF-A-PERF5c-CHECKPOINT.md` |
| Developer's answer on the late lock (question 6) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/00_coordination/RECAP-notte-20261210.md` |
