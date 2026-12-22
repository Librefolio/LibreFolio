# 🧪 How It Is Tested {: #testing }

The live prices and **Updating prices…** are pinned by Vitest files (node or jsdom) and three Playwright specs. Each
section names the runner action that runs the file.

## ⏱️ The poller and the tracker

`./dev.py test front-utility core-unit`:

- `lib/features/live-updates/activePolling.test.ts` (Vitest, node, fake timers) — every rule of
  [`startActivePolling`](active-polling.md#active-polling) on a clock and a tracker the test owns,
  [failures and provider pauses](active-polling.md#backoff) included, and the numbers of `cadence.ts`.
- `lib/features/live-updates/activityTracker.test.ts` (Vitest, node, fake clock) — the five input events, `hidden` and
  `visible`, `touch()`, the subscribers, and no listener left after `dispose()`.

`./dev.py test front-utility component-unit`:

- `lib/features/live-updates/LiveUpdatesStatus.test.ts` (Vitest, jsdom) — the pill only in `paused-idle`, with a label
  and a hint, and no button.

## 🧩 The shared service

`lib/services/livePriceService.test.ts` (Vitest, node), `./dev.py test front-utility core-unit`:

- `toLivePriceResult`, `livePollOutcome`, `livePollFailure` and `computeDirection`;
- `fetchCurrentPrices` on a faked axios adapter, its batches included:
    - LPS-14: 1,001 ids go as two requests, 1,000 then 1, in the order given, the results of both mapped as if one
      request had answered;
    - LPS-15: exactly 1,000 as one request;
    - LPS-16: a 429 with `Retry-After` on the second of three batches reaches the caller as axios raised it, nothing is
      sent after it, and `livePollFailure` still reads the header.

## 🔎 The asset detail poll

`lib/features/assets/detail/assetDetailLive.svelte.test.ts` (Vitest, jsdom, fake clock around the flash),
`./dev.py test front-utility core-unit` — the [asset detail poll](asset-detail.md):

- what its effect reads;
- when it starts and stops the poller: none without a provider code (none assigned, no code, an empty code), one as
  soon as the code arrives alone, stopped when it goes, and no restart when the assignment is reloaded with the same
  code or another one;
- the outcome it hands back, the answers it drops, the price summary with its conversion and fallback;
- the [flash](asset-detail.md#price-flash) and its decay, put out by the effect's cleanup too;
- the [chart head](asset-detail.md#chart-head): the merge, the same-close guard on the native close, and the silent
  reload.

## 🔄 Updating prices…

`lib/features/price-refresh/priceRefresh.test.ts` (Vitest, node), `./dev.py test front-utility core-unit` —
[Updating prices…](price-refresh.md):

- `readPriceRefreshHeader`; the tracking that a header starts, one at a time; the notice;
- the ends of a tracking (`idle`, ten `starting`, five failures); a `4xx`, after which the headers are ignored until
  `reset()`;
- the portfolio refresh, only after a job seen running and with `last_refreshed`; `stop()`, and `reset()` at a change
  of account;
- the defaults, the `fetch` of the status route included, and the refresh of the app's tracker:
  `notifyPricesCaughtUp()` once a catch-up that updated something is over, never `requestPortfolioRefresh()`, and
  neither signal when nothing was updated or no job was seen running;
- the default `notices`: importing the module or building a tracker loads no `instanceNotices.svelte.ts`, the first
  notice loads it, once, and a `show()` and a `hide()` issued while it is loading reach it in their order.

`lib/api/apiClientRuneFree.gate.test.ts` (Vitest, node), `./dev.py test front-utility core-unit` — the rule behind the
lazy `notices` ([the probe's frontend bridge](../../../../architecture/patterns/ai_export_probe_workflow.md#frontend-bridge)):

- from `lib/api/index.ts` and from `frontend/scripts/ai-export-render-prompt-probe.ts`, no static import reaches a
  `.svelte.ts` module or a `.svelte` component, each one reported with the chain of imports that reaches it, and
  `lib/api/zodios-client.ts` imports none directly;
- imports are read on TypeScript's syntax tree: `import type` and `export type` are erased, `import {type X}` counts,
  since `verbatimModuleSyntax` keeps it, and a dynamic `import()` is not followed;
- it reads the generated client (`lib/api/generated.ts`, from `./dev.py api sync`): a local import that names no file
  fails it instead of being skipped;
- synthetic graphs, and a real site that imports the instance block's face (`lib/features/email/verificationApi.ts`),
  check that the scanner reports what it must.

## 🔁 The reload and the caches

`lib/features/price-refresh/onPricesCaughtUp.test.ts` (Vitest, node), `./dev.py test front-utility core-unit` —
[the reload](price-refresh-reload.md) helper: one reload per `{kind: 'prices'}`; `mutation` and `refresh` ignored; the
reload runs after the dispatch, not inside it; one listener per call; the stop function, harmless twice; a reload that
throws or rejects is swallowed and the others still run.

`lib/stores/portfolio/portfolioMutation.test.ts`, `lib/stores/portfolio/portfolioStore.test.ts`,
`lib/features/brokers/lots/lotsAnalysisStore.test.ts` (Vitest, node), `./dev.py test front-portfolio store-unit`:

- `notifyPricesCaughtUp()` gives every listener exactly `{kind: 'prices'}`, once, kept apart from `refresh` and
  `mutation`;
- a listener that throws keeps none of the others from hearing it and is logged; a removed listener hears nothing;
- the report and lots caches mark their answers stale on it, keep them and ask nothing; the next report fetch without
  `force` asks the stale one again.

`lib/features/risk/riskStore.test.ts` (Vitest, node), `./dev.py test front-portfolio risk-unit` — the risk answers
marked stale on `{kind: 'prices'}`, kept, and nothing asked.

`lib/stores/__tests__/TimeSeriesStore.test.ts`, `lib/features/fx/fxStoreRegistry.test.ts` (Vitest, node),
`./dev.py test front-fx fx-unit` — the stale price and rate caches:

- `markStale()` keeps every point readable (`get`, `has`, `size`, `getRange().data`, `getAllSorted()`) and reports a
  loaded range missing whole, points or not; a merge covers nothing, only `markFetched` does;
- the fetches made after the mark add up, and what they leave uncovered comes back as contiguous intervals in date
  order; a fetch of the whole range makes the store fresh, a second mark stale again;
- `invalidateAll()` ends the state, and `invalidateRange()` still works in it; without a mark the gaps are the usual
  ones;
- on `{kind: 'prices'}` the FX registry marks every pair stale: `ensureFxRangeLoaded` and
  `loadFxRatesAndSignalsBulk` without signals ask a range loaded before again, in one interval for the whole range,
  then answer from the cache;
- `lookupFxRate` takes a stale day for a miss, asks it once and makes only that day fresh; `lookupFxRateSync` still
  returns the stale point and asks nothing;
- a `mutation` (the live poll's `POST /assets/prices/current`, a commit) or a `refresh` changes nothing.

`lib/stores/__tests__/assetPriceStoreRegistry.test.ts` (Vitest, node), `./dev.py test front-asset asset-unit` — the
same for the asset prices:

- on `{kind: 'prices'}` every store is stale, every asset in every currency, converted prices included;
- the comparisons' loader (`ensureComparisonSeries`, `lib/features/signals/comparisonSeries.ts`) asks a range loaded
  before again, once, in one query for the whole range, then answers from the cache; the old points stay readable while
  the answer is in flight;
- a `mutation` or a `refresh` changes nothing.

## 🎭 `asset-live-pause.spec.ts` {: #live-pause-e2e }

`frontend/e2e/assets/asset-live-pause.spec.ts` (Playwright), `./dev.py test front-asset live-pause`:

- (a)–(c) the list asks every 60 s, pauses after 2 minutes without input, shows the pill and asks at once on the next
  pointer move; it pauses in a hidden tab and asks at once on the return;
- (d)–(f) the detail asks exactly once per 30 s, pauses after 2 minutes without input, shows the pill and asks at once
  on the next pointer move; it asks nothing on a range in the past;
- (g) on the detail page, an endpoint that answers 500 spaces the requests 60, 120, 240, 480, 600 and 600 s apart;
- (h) on the list, an answer where every asset is `RATE_LIMITED` with `retry_after` 300 holds the next request for
  300 s after the answer. In (g) and (h) the state stays `running` and the pill hidden;
- (i) on the list and (j) on the detail page, today on the user's calendar: at 21:00 in New York, already the next day
  in UTC, a range ending today (`end=max`) asks when the page opens and again one interval later, and the detail's
  summary shows the polled quote, not the chart's last close;
- (k) on the list and (l) on the detail page: at 00:30 in Rome, still the day before in UTC, a range that ended
  yesterday asks nothing over the load and 65 s more, and the page is `stopped`.

**How it runs.** The spec drives time with `page.clock`, since minutes of cadence can be neither waited for nor
guessed. It answers `POST /assets/prices/current` in the browser and counts it: an empty, schema-valid result — or, in
(g) and (h), a failure or a provider pause, and in (j) a provider quote. Nothing reaches a provider and nothing is
written.

- (i)–(l) set the browser's time zone (`timezoneId`) and install the clock at a chosen instant of that zone's evening or
  night. They read the page's calendar — its time zone, its local date, its UTC date — before counting anything, since
  the two dates agree for most of the day.
- A hidden tab has no Playwright API, so the spec redefines `document.visibilityState` and dispatches
  `visibilitychange`, which is exactly what the tracker listens to.

## 🎭 `price-refresh-reload.spec.ts` {: #price-refresh-e2e }

`frontend/e2e/portfolio/price-refresh-reload.spec.ts` (Playwright), `./dev.py test front-portfolio price-refresh` —
[Updating prices…](price-refresh.md) on a stubbed catch-up: the notice while a job runs, gone at `idle`.

- (a) Once a catch-up that updated something is over, the Dashboard asks for its main report again, once, the very
  question on screen, with no navigation.
- (b) A broker's page, the same on its overview report.
- (c) On the Dashboard, no reload after a catch-up whose job the page never saw run (`starting` → `idle`, no notice at
  any moment, even with `last_refreshed` true), nor after one that updated nothing (the notice comes and goes). Then
  the control in the same page, a catch-up that updated something, reloads it once.
- (d) On the Dashboard, from the end of a catch-up that updated something to the user's next click, the whole reload
  in it, neither the root (`dashboard-page`) nor `sync-button` takes `data-busy="true"`. It reads a record in the page
  of every value `data-busy` takes on `dashboard-page`, `sync-button` and `broker-refresh`. The control, a **Refresh**
  the user asks for in the same page, makes both say busy, then idle again.
- (e) A broker's page, the same for `broker-refresh`, with the same control.
- (f) The Dashboard on its Positions tab with the Performance view saved, the same as (d): the cached contribution,
  turned stale by the catch-up, is asked again by the reload beside the main report.
- (g) An asset's page and (h) an FX pair's page without backend signals, on a range ending today: left for the
  Dashboard through the sidebar and found again with the browser's Back, an in-app navigation the session caches
  survive (the document's time origin is checked at every return).
    - On the Dashboard both round trips press its **Refresh**, which starts the tracker on the case's header (its main
      report must come back first: a premise) and which the caches ignore.
    - Back without a catch-up, the cache answers: the asset page's `POST /assets/prices/query` item carries
      `include_price: false` though the live poll ran on the way, and the pair's page sends no
      `POST /fx/currencies/convert`.
    - Back after a catch-up that updated something, ended on the Dashboard, the asset page asks its prices again
      (`include_price: true`) and the pair's page asks again rates that cover its whole range.

**How it runs.** The spec, desktop only, never waits on a real catch-up of the shared backend.

- One route on `**/api/v1/**`, installed after the sign-in, answers the status route in the browser with what the case
  scripts, and passes every other request to the backend (`route.fetch()`), giving the page the real answer with the
  case's header, or with none. Time runs on real timers.
- An init script records in the page every report request and every status answer read, the latter one task later, so
  a reload that answer caused is already recorded and an absence is read exactly. For (g) and (h) it also records each
  price or rate query a chart sends, with its body and what its answer held.
- The one write on their path, the asset page's live poll, is answered in the browser with an empty result, as in the
  live-pause E2E. Nothing is written.

## 🎭 `page-busy.spec.ts` {: #page-busy-e2e }

`frontend/e2e/portfolio/page-busy.spec.ts` (Playwright), `./dev.py test front-portfolio page-busy` — its two cases of
[Updating prices…](price-refresh.md), on a stubbed catch-up that updated something. The reload is held by `page.route`
until the case lets it through, and every value of the button's `data-busy` is recorded in the page.

- **Dashboard**: from the reload's send to its landing, `sync-button` stays idle and enabled, and the root
  (`dashboard-page`) keeps `data-busy="false"` while the reload is held. The control, a change of period to 6M in the
  same page, keeps the button busy until the new report is back.
- **Broker detail**: the same for `broker-refresh` and the broker's overview.
