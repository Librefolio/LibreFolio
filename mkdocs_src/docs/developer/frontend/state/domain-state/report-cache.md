# 🧠 The Report Cache: `portfolioStore`

`portfolioStore` (`$lib/stores/portfolio/portfolioStore.svelte.ts`) is the session cache of the unified portfolio
report, `POST /api/v1/portfolio/report`. The backend engine computes holdings, performance and allocations; the store
keeps one answer per question, shares the requests in flight, and refreshes stale answers in background.

---

## 🔑 One key per question

`reportKey` is `user | broker ids sorted | dateFrom | dateTo | targetCurrency`, followed by one suffix per include flag:
contribution, breakdown, history, allocation history, broker P&L history, P&L candles, income, cost, deposit, and
acquisition-funding series. `fetchReport()` and `peekReport()` build it the same way.

## 📖 Read and ask

- **`invalidate()`** moves the mark: every cached report becomes stale and **stays** in the cache.
- **`peekReport(...)`** reads synchronously the key that `fetchReport()` would ask with the same arguments (without
  `force`): `{report, stale}`, or `null` when that question was never answered.

**`fetchReport(...)`**:

- serves a fresh entry without asking, unless `force` is set;
- asks a stale, missing, or forced key **once per key**: a caller joins the request in flight, unless that request left
  before the last mark;
- never discards an answer because of a mark — only a session change or `resetPortfolioCache()` does, and the promise
  then resolves `null`;
- stores an answer asked before the last mark still stale, and never over a newer one;
- resolves `null` when the request fails, with the message in `portfolioError()`, and keeps the stale entry for
  `peekReport()`.

!!! example "Two callers ask the same question"

    Two callers ask the report for 2025 in EUR with the same flags. The second call joins the first request: one
    `POST` leaves. A write lands while it is in flight: its answer is stored, but already stale, and the next ask
    sends a new request.

## 🧹 The hard reset

**`resetPortfolioCache()`** is the hard clear. Registered as a client-session reset, it forgets every report and every
request in flight on logout or account change, so a page never shows another account's figures.

---

## 🔗 Related

- 🧠 **[Domain & Feature State](../domain-state.md)** — the stores and the stale-while-revalidate rule
- 📣 **[The Signal Bus](mutation-bus.md)** — what marks the cache stale
