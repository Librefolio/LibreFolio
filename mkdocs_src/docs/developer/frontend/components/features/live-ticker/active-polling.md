# ⏸️ Pause, Resume and Backoff

A live poll runs only while someone is using the page. A tab in the background, or one left open with nobody at it,
sends nothing: it costs no requests to the server or to the price providers, and does not keep a cloud instance
awake. Every poller — the three live prices and the [Updating prices…](price-refresh.md) tracker — gets this from
`lib/features/live-updates/`.

## ⏸️ Pause and resume {: #pause-and-resume }

| File | Role |
|---|---|
| `cadence.ts` | The intervals of the live prices, the idle threshold and the cap of the wait after failures ([The three polls](polling.md#polling)) |
| `activityTracker.ts` | Whether someone is using the page: the time of the last input, and whether the tab is visible |
| `activePolling.ts` | `startActivePolling()`: the cadence, the wait after failures, the pause and the resume |
| `LiveUpdatesStatus.svelte` | The «Updates paused» pill |

```mermaid
stateDiagram-v2
    state "paused-idle" as pausedIdle
    state "paused-hidden" as pausedHidden
    [*] --> running: start in a visible tab
    [*] --> pausedHidden: start in a hidden tab
    running --> pausedIdle: no input for idleMs
    running --> pausedHidden: tab hidden
    pausedIdle --> pausedHidden: tab hidden
    pausedIdle --> running: input, or pollNow()
    pausedHidden --> running: tab visible again
    running --> stopped: stop()
    pausedIdle --> stopped: stop()
    pausedHidden --> stopped: stop()
```

A pause keeps what the page shows: the first poll after a resume compares its value with the last one before the
pause, so it can tint a card or flash the price.

## 👀 The activity tracker {: #activity-tracker }

`getActivityTracker()` returns the tracker of the browser tab: created on first use, shared by every poller, and kept
across route changes. It adds its listeners once, at creation:

- on `window`, in the capture phase and passive, to `pointermove`, `pointerdown`, `keydown`, `wheel` and `touchstart`
  (`ACTIVITY_EVENTS`). An input only stores a timestamp — `pointermove` fires many times a second — and signals
  `activity` only while a poller is subscribed;
- on `document`, to `visibilitychange`: the tab going to the background signals `hidden`; coming back counts as input
  and signals `visible`.

**Scroll is not an input**: the app scrolls the page itself (guides, `scrollIntoView`), and a user's scroll already
shows as `wheel` or `touchstart`.

**`touch()`** marks activity now. A poller calls it when it starts in a visible tab, since a page that starts to poll
follows a user's navigation, and on `pollNow()`.

The tracker is built by `createActivityTracker({target, document, now})`: `getActivityTracker()` passes `window`,
`document` and `Date.now`, the unit tests their own; `dispose()` removes its listeners.

## ⏱️ `startActivePolling` {: #active-polling }

```ts
const poller = startActivePolling({
    run: fetchLivePrices,                    // one poll, which returns its outcome
    intervalMs: ASSET_LIST_LIVE_INTERVAL_MS, // between the starts of two polls
    onstatechange: (state) => (liveUpdatesState = state),
});
poller.pollNow(); // a refresh the user asked for
poller.stop();    // in the effect's cleanup
```

| Option | Default | Meaning |
|---|---|---|
| `run` | — | One poll. It may return a [`PollOutcome`](#backoff), `{ok?, notBefore?}`. A throw or a rejected promise is caught and is a failure, like `{ok: false}`: the state stays, and the next poll waits longer |
| `intervalMs` | — | Between the starts of two polls |
| `idleMs` | `LIVE_UPDATES_IDLE_MS` (2 min) | No input for this long pauses the polls; `0` never pauses for inactivity, but a hidden tab still does |
| `initialDelayMs` | `0` | Delay of the first poll, which always starts from a timer |
| `maxBackoffMs` | `LIVE_UPDATES_MAX_BACKOFF_MS` (10 min) | The longest wait after failures in a row; the wait never drops below `intervalMs` |
| `onstatechange` | — | The initial state, then every change, each reported once |
| `tracker` | the tab's tracker | Injected by the unit tests |

It returns `{state, pollNow(), stop()}`, the state being `running`, `paused-idle`, `paused-hidden` or `stopped`.

- **Start** — in a visible tab: `running`, `touch()`, and the first poll after `initialDelayMs`. In a hidden tab:
  `paused-hidden`, and no poll until the tab is visible.
- **Cadence** — a poll starts every `intervalMs`, counted from the start of the previous one. After failures the wait
  is longer, and the next poll never starts before `notBefore` ([Failures and provider pauses](#backoff)).
- **Overlap** — a poll still in flight when the next is due makes that tick skip: two polls never overlap. When it
  lands, the next one starts at the following step of the same cadence, so landing late buys no extra poll.
- **Pause on a hidden tab** — at once: the timers are cleared, a poll in flight still lands (its outcome still counts),
  none starts.
- **Pause on idle** — at `lastActivity + idleMs`. A single timer waits for that threshold; inputs in between only move
  the timestamp, and the timer re-arms on the newer one when it fires. So the pause comes at the threshold itself, even
  between two ticks.
- **Resume** — on the first input while `paused-idle`, or on the return to the tab: `running`. One poll goes at once
  if the next one is already due — the wait has passed since the start of the last poll (or there was none), and so has
  `notBefore` — otherwise at the time it is due.
- **`pollNow()`** — marks activity, ends a pause and polls at once; the cadence restarts from that poll. It skips the
  visibility and idle checks, the wait after failures and `notBefore`, since this poll was asked for; its outcome
  counts like any other. With a poll still in flight it starts none, and the next poll follows that one's start and
  outcome.
- **`stop()`** — no poll and no listener afterwards, and a second call is harmless; it does not abort a poll in
  flight.

## 🐢 Failures and provider pauses {: #backoff }

`run` tells the poller how the poll went by what it returns, a `PollOutcome` (`activePolling.ts`):

```ts
export interface PollOutcome {
    ok?: boolean;       // false: the poll failed, and the next one waits longer
    notBefore?: number; // a Date.now() time before which the next poll does not start
}
```

- **A failure** is a `run` that throws, rejects or returns `{ok: false}`. Anything else is a success, `undefined`
  included.
- **The wait**, from the start of one poll to the start of the next, is `intervalMs` until a poll fails. After `k`
  failures in a row it is `intervalMs × 2^k`, capped at `maxBackoffMs` and never shorter than `intervalMs`. The first
  success brings back `intervalMs`.
- **`notBefore`** is a floor: the next poll starts at the later of the end of the wait and `notBefore`. Only the latest
  outcome counts: an outcome without `notBefore` clears it.
- **A resume** waits for both; **`pollNow()`** ignores both, and its outcome counts.
- **A slower cadence is not a state**: the poller stays `running`, the «Updates paused» pill does not show, and the
  page keeps what it shows. The idle and hidden pauses apply as usual.

!!! example "Waits after failures in a row, with the default cap"

    | Failures in a row | Assets list (60 s) | Asset detail (30 s) |
    |---|---|---|
    | 1 | 2 min | 1 min |
    | 2 | 4 min | 2 min |
    | 3 | 8 min | 4 min |
    | 4 | 10 min | 8 min |
    | 5 or more | 10 min | 10 min |

The live prices build their outcome with `livePriceService` ([The shared service](polling.md#live-price-service)).

**An answer** goes through `livePollOutcome(results)`. An asset whose provider is paused after «too many requests»
comes back `RATE_LIMITED`, with the last stored price, if any, and `retry_after` ([Backend](backend.md)).

- Every asset `RATE_LIMITED`, each with its `retryAfter`: a success with `notBefore` at the end of the shortest pause.
  The wait is known, so it does not double.
- Every asset `RATE_LIMITED`, one without `retryAfter`: the pause has no known end, so the outcome is a failure and the
  wait doubles.
- One result not `RATE_LIMITED`: a plain success, and the cadence goes on. Such a poll costs little, since the backend
  does not call the paused providers. On the list, one asset without a provider is enough.

**A failed request** goes through `livePollFailure(error)`: a failure, with `notBefore` when the answer is a 429 or a
503 that carries a usable `Retry-After`, in seconds or as an HTTP date. The backend sends no `Retry-After` on this
endpoint; a proxy in front of the server can.

Nothing new shows during a provider's pause: the page keeps showing the last stored price that the answer carries,
with no new text.

## 🧵 Why every poll starts from a timer {: #from-a-timer }

A page creates its poller inside an `$effect`. A poll started synchronously by `startActivePolling()` would run inside
that effect, and the effect would subscribe to everything the poll's synchronous head reads. On the Assets list,
`fetchLivePrices` reads `assets`: the effect would re-run on every reassignment of the list, and every re-run would send
one more write ([Assets list](polling.md#assets-list-polling)).

So the helper never calls `run` inside the call that starts or nudges it: the first poll, every tick, the poll of a
resume and the one of `pollNow()` all start from `setTimeout` — 0 ms for "at once". The rule holds for every page.

## 🏷️ The published state and the pill {: #live-updates-status }

The list keeps the poller's state in `liveUpdatesState`, the detail page in `live.updatesState` (`AssetDetailLive`,
handed to `AssetDetailHeader` as its `liveUpdatesState` prop), through `onstatechange`, and `stopped` while there is no
poller. Each publishes it twice:

- as `data-live-updates` on its root, `data-testid="assets-page"` or `data-testid="asset-detail-page"` — what the E2E
  reads;
- through `<LiveUpdatesStatus state={liveUpdatesState} />`: beside the title on the list, at the end of the header's
  chips row on the detail page.

The portfolio view publishes only `data-live-updates` ([Portfolio view](polling.md#portfolio-view-polling)).

**The pill.** `LiveUpdatesStatus` draws only in `paused-idle`: a pill with a pause icon and **Updates paused**
(`liveUpdates.paused`). Its `title` reads *Live prices refresh again as soon as you use the page.*
(`liveUpdates.pausedHint`), with `role="status"`, `data-testid="live-updates-status"` and `data-state`.

- It is a signal, not a command: it holds no button, because the next input resumes the polls and the pill goes away
  by itself.
- It draws nothing in the other states — running, stopped, or `paused-hidden`, where nobody would see it.
- Its colours are colour roles, `STATUS_TONES.liveUpdates.paused` in `lib/theme/toneClasses.ts`, which follow the theme
  by themselves; its strings belong to the `liveUpdates` subsystem of the [translation sources](../../../i18n/index.md).
