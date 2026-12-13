# 🔄 Updating Prices… {: #price-refresh }

When the server catches up on prices — at its start, at the first request after a minute of silence, at a scheduled
wake-up — the web app:

1. shows the instance notice **Updating prices…** while one of the catch-up's jobs runs;
2. once the catch-up has brought something up to date, marks the portfolio views stale and reloads, by itself and in
   silence, the views already on screen: the Dashboard, a broker's page, the Assets and FX pages, the risk and lots
   panels ([The reload](price-refresh-reload.md)).

`lib/features/price-refresh/priceRefresh.ts` does it, on the [`startActivePolling()`](active-polling.md#active-polling)
of the live prices. The server's side — what a catch-up is, the header, the route — is in
[Catch-up Progress](../../../../backend/scheduler/catch_up_progress.md#price-refresh).

```mermaid
flowchart LR
    Header["answer with the header"] --> Observe["priceRefresh.observe()"]
    Observe --> Check["GET /system/price-refresh every 3 s"]
    Check -->|running| Notice["notice shown"]
    Check -->|idle| End["notice hidden"]
    End -->|"job seen running, last_refreshed"| Bus["notifyPricesCaughtUp()"]
```

## 📥 The header {: #price-refresh-header }

The response interceptor of `lib/api/zodios-client.ts` hands the headers of every successful answer to
`priceRefresh.observe(response.headers)`, right after `notifyPortfolioMutation()`; a failed answer goes to the error
interceptor and is not read.

`observeFetchAnswer(url, answer)` does the same for a `POST` made with `fetch` instead of Axios (the Tool stream): on a
2xx answer it calls `priceRefresh.observe(headers)`, and on a failure it runs the error handling and returns the
`AxiosError` an Axios call would have raised.

- `readPriceRefreshHeader(headers)` reads `x-librefolio-price-refresh` (`PRICE_REFRESH_HEADER`, in lower case, as axios
  exposes it) through the `get()` of axios's `AxiosHeaders`, or as a key of a plain object. It trims and lower-cases
  the value, and returns `starting`, `running` or `null` (no header, or any other value).
- `observe()` does nothing while the tracker ignores the headers after a `4xx` ([After a 4xx](#price-refresh-4xx)),
  and nothing on `null`. On `running` it shows the notice at once.
- On either value, when no tracking is under way, `observe()` starts one:
  `startActivePolling({run: check, intervalMs: PRICE_REFRESH_POLL_MS})`, with its counters at 0.

**Public pages hear it too.** Every successful answer includes the public ones: the sign-in page, whose `LoginCard`
loads the instance configuration, and the invitation, password-reset, email-verification and setup pages, which send
the token of their link through the API client. Opening one on a quiet instance starts a catch-up by itself. Such a
page starts a tracking like any other, and its first question settles it ([After a 4xx](#price-refresh-4xx)).

**Why a header.** It reaches the web app on the answers it gets anyway, at load or later, from the moment the server
announces a catch-up: a status asked only at load would miss one that starts later, such as a scheduled wake-up while
the app is open. And without the header the web app asks nothing, so an instance with nothing to catch up can still
sleep.

## ⏱️ The questions {: #price-refresh-questions }

`check()` asks `GET /api/v1/system/price-refresh` every 3 s (`PRICE_REFRESH_POLL_MS`) with
`fetch(PRICE_REFRESH_STATUS_PATH, {credentials: 'same-origin', headers: {Accept: 'application/json'}})`.

**Why `fetch`, not the API client.** On the pages without a session the question gets a `401`. Through the client,
that `401` would reach its error interceptor, whose way to the sign-in page would leave the invitation,
password-reset, email-verification and setup pages without the token of their link, already out of the address.

The interceptor spares those pages ([A 401 on a Link Page](../auth/link-pages.md#link-page-401)), but the poll does not depend on that
list. A `fetch` answer goes through none of the client's interceptors, nor through its Zod validation; one that is not
ok throws `PriceRefreshStatusError`, which carries its `status`.

The poller is [`startActivePolling()`](active-polling.md#active-polling), for the same reasons as the live prices:

- the first question goes at once, from a timer; in a background tab, none goes until the tab is visible;
- the questions pause in a background tab and after two minutes without input: each one is a user's request for the
  server's idle suspension, and a tab nobody uses must not keep the instance awake. Meanwhile the notice stays as it
  was, and the question of the resume settles it;
- after a failed question the next one waits twice as long: 6, 12, 24, then 48 s
  ([Failures and provider pauses](active-polling.md#backoff)).

| Answer | What the tracker does |
|---|---|
| `running` | Shows the notice, if it is not shown yet, and sets the `starting` count back to 0 |
| `starting` | Counts it. The tenth `starting` answer since the tracking began, or since the last `running` (`PRICE_REFRESH_MAX_STARTING_POLLS`), ends the tracking: the run never came |
| `idle`, or any state but those two | Ends the tracking, the notice hidden; then asks the portfolio views to refresh, when a job of this catch-up was seen running and `last_refreshed` is true |
| A `4xx` | Ends the tracking at once, the notice hidden, without a refresh, and the headers are ignored from then on: see [After a 4xx](#price-refresh-4xx). It is not a failure |
| A `5xx`, a network error, or a body that is not JSON | A failure: the poller waits longer. The fifth failure in a row (`PRICE_REFRESH_MAX_FAILURES`) ends the tracking, the notice hidden |

Any answer sets the failure count back to 0, and an answer that lands after its tracking has ended changes nothing.
Once a tracking has ended, the next answer that carries the header starts a new one.

**Seen running** means a `running` header or answer during this tracking. A catch-up with nothing due never shows one,
and the `last_refreshed` read at `idle` would then be an older catch-up's.

**The portfolio refresh** is `notifyPricesCaughtUp()` (`lib/stores/portfolio/portfolioMutation.ts`), which dispatches
`{kind: 'prices'}` on the portfolio bus. It is a signal of its own, so that a page on screen can tell the end of a
catch-up from a write (`{kind: 'mutation', …}`) and from its own **Refresh** button (`requestPortfolioRefresh()`,
`{kind: 'refresh'}`), which already reloads the page, with `force`.

The report, risk and lots caches mark their answers stale on any signal and keep them, showing what they have while
the view asks again ([Domain state](../../../state/domain-state.md)). The views on screen ask again at once:
[The reload](price-refresh-reload.md).

## 🚫 After a 4xx {: #price-refresh-4xx }

A `4xx` is a status from 400 to 499: the `status` of a `PriceRefreshStatusError`, or the axios-like
`response.status` of an error that an injected `fetchStatus` throws. It means this page cannot follow the catch-up: it
has no session (`401`), or the instance is [blocked](../../../state/app-state/instance-block.md#instance-block) (`423`).

- The tracker ends the tracking at once, hides the notice and asks no refresh; the answer does not count as a failure.
- Then it stops listening (its `suspended` flag): `observe()` ignores every header until `reset()`, at the next change
  of the signed-in account — for a page without a session, the sign-in — or until the next page load.
- `stop()` alone does not lift it.

A sign-in page left open thus asks once at most, then nothing more.

## 📢 The notice and the session {: #price-refresh-notice }

The notice is
`{id: 'liveUpdates.priceRefresh', severity: 'info', messageKey: 'liveUpdates.priceRefresh.running'}`
(`PRICE_REFRESH_NOTICE_ID`, `PRICE_REFRESH_MESSAGE_KEY`), shown with `instanceNotices.show()` and removed with `hide()`:
see [Instance notices](../../../state/app-state/instance-notices.md#instance-notices).

- It is not dismissible: it goes away by itself, when the tracking ends.
- `InstanceNotices.svelte` draws it above every page of the app shell, with `role="status"`,
  `data-testid="instance-notice"`, `data-notice-id="liveUpdates.priceRefresh"` and `data-severity="info"`: no markup of
  its own, and the colours are the notice component's.
- Its text, **Updating prices…**, belongs to the `liveUpdates` subsystem of the
  [translation sources](../../../i18n/index.md).

**Stop and reset.** `stop()` ends the tracking: no more questions, the notice hidden if shown, the counters at 0.
`reset()` does the same, and also lets the headers through again after a `4xx`. The app calls it through
`registerClientSessionReset('priceRefresh', …)` when the signed-in account changes, a sign-in or a sign-out, so no
tracking and no notice outlive the account that saw them.

**The collaborators.** `createPriceRefresh(deps)` builds a tracker with its collaborators — `fetchStatus`, `notices`,
`refreshPortfolio` and `startPolling` — so a test can pass its own. The module exports the app's tracker,
`priceRefresh`, built with the defaults: the `fetch` above, `instanceNotices`, `notifyPricesCaughtUp()` and
`startActivePolling()`.

The defaults reach those modules when they are called, not when the module loads. The API client imports this module,
and a test that mocks one of them only in part, such as the client's own tests, must still load it.

**The notices load lazily.** The default `notices` loads the registry on first use:

- `instanceNotices.svelte.ts` holds runes, so `priceRefresh.ts` imports only its `InstanceNotice` type
  (`import type`);
- the first `show()` or `hide()` loads the module with `import()`, through one promise that every later call shares,
  which keeps a `hide()` from overtaking its `show()`.

The reason: the API client imports `priceRefresh`, and the client must stay free of runes. The AI Export probe loads it
without Svelte's compiler, and a gate checks it
([the probe's frontend bridge](../../../../architecture/patterns/ai_export_probe_workflow.md#frontend-bridge)). The
notice thus reaches `instanceNotices` a few microtasks after the tracker shows or hides it, which nothing visible
depends on; a tracker built with `deps.notices`, as the tests build theirs, calls its sink at once.
