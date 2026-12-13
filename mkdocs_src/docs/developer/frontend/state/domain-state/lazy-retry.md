# 🔁 Lazy Sections After a Failure {: #lazy-report-retry }

Two sections of the report are left out of the page's main request and asked apart: the P&L candles of the growth chart
(`includePnlCandles`, the expensive OHLC work) and the contribution of the Period view.

While its view is on screen without the section, an `$effect` of the panel asks for it:

- `GrowthChart.svelte` (`viewMode === 'pnl'` on the candles) calls `onRequestPnlCandles`;
- `PositionsPanel.svelte` (`needsContribution`) calls `onRequestContribution`;
- both live in `frontend/src/lib/features/dashboard/`. `PortfolioView` wires them to its loaders, `loadPnlCandles()`
  and `loadContribution()`, through `pageBusy.join()`
  ([Page busy](../app-state/page-busy.md#page-busy-triggers)).

Without a bound, a failed report would start that loop again at once: `fetchReport()` resolves `null`, the loader's
`finally` sets its loading flag back to false, and the effect, which read the flag, asks again — an endless stream of
full report requests. `createLazyReportRetry()` (`frontend/src/lib/features/portfolio-view/lazyReportRetry.svelte.ts`)
bounds it, one instance per section and per `PortfolioView`, both made in `portfolioData.ts`.

---

## ⏱️ Four requests at most per scope

The delays are `LAZY_REPORT_RETRY_DELAYS_MS`, `[2_000, 4_000, 8_000]`, each counted from the failure before it.

- A scope may be asked again 2 s after its first failure, 4 s after the second, 8 s after the third. After the fourth,
  no more, until the scope changes or `reset()`.
- One scope is recorded at a time: the string `scopeKey()` builds (`portfolioDataScope.ts`).
- `canAsk(scope)` lets any other scope ask; a failure of another scope starts over, and `succeeded()` forgets.

!!! example "A report that keeps failing"

    The first request for the candles fails at 10:00:00. The second leaves at 10:00:02 and fails, the third at
    10:00:06, the fourth at 10:00:14. After the fourth failure the candles are not asked again until the period, the
    currency or the brokers change, or the user presses Refresh.

## 🔔 A reactive read, no clock

- `canAsk` reads a `$state` tick that moves only when a retry falls due and on `reset()`. So the effect that called the
  loader runs again by itself, and the page needs no timer of its own.
- No clock is read: only the timer says that a retry is due.
- `reset()` also cancels the pending timer; `dispose()` cancels it and wakes no reader afterwards.

## 📥 The loader's side

- Its guard reads `canAsk(askedScope)` before the first `await`, which makes it a dependency of the panel's effect.
- An answer that lands after the scope changed is dropped, neither applied nor counted.
- Otherwise the loader records `failed()` or `succeeded()` before its `finally` lets the loading flag go, so the effect
  that the flag wakes already sees the failure.

## 🧩 One shared implementation

`portfolioData.ts`, used by `PortfolioView.svelte` on both pages, holds `candlesRetry` and `contributionRetry`, disposed
with the controller (`dispose()`).

- The scope is `scopeKey()` of the request: the broker ids (`all` when none), start, end, currency and the share flag.
  On the broker page the scope carries the broker id.
- `loadContribution()` checks it whoever calls it, `loadAll()` refreshing a stale cached contribution included.
- The Refresh, `handleSync()`, calls `data.resetRetries()` first, which calls `reset()` on both.

The retry adds nothing on screen: there is no indicator and no error state for the candles.

---

## 🧪 Tests

- `frontend/src/lib/features/portfolio-view/lazyReportRetry.svelte.test.ts` (Vitest in `jsdom`,
  `./dev.py test front-portfolio store-unit`) pins the schedule, the scope, `succeeded`, `reset`, `dispose`, an effect
  woken when a retry falls due, and that no clock is read.
- `frontend/e2e/portfolio/lazy-report-retry.spec.ts` (`./dev.py test front-portfolio lazy-report-retry`) drives
  Playwright's page clock while the section under test is answered 500. On both pages the candles and the contribution
  are asked four times at most, a retry that succeeds draws its candles, and a period change or the Refresh asks again.

---

## 🔗 Related

- 🧮 **[How a Page Uses the Cache](page-cache.md)** — the loaders the retry guards
- ⏳ **[Page busy](../app-state/page-busy.md)** — `track` and `join`
