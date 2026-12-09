# 🔄 Syncing Rates

A sync fetches a pair's rates from its providers and stores them. This page covers who starts a sync, why only one
sync of a pair runs at a time, and how a new pair gets its whole history. How the routes of a pair are walked is in
[FX Configuration & Routing](../configuration/index.md).

## 🔢 One rate per pair and day {: #priority-system }

`fx_rates` holds **one rate per pair and date**, so the choice between providers is made when the rate is fetched,
not when it is read. Each pair has one or more **routes** in `fx_conversion_routes`, ranked by `priority`
(1 = primary).

`sync_pairs_bulk()` (`backend/app/services/fx/sync.py`) is the live sync path. `POST /api/v1/fx/currencies/sync` and
the scheduler's history-sync job call it. It walks a pair's routes in priority order and falls back to the next one
when a route fails ([Auto-sync](../configuration/auto-sync.md)).

`ensure_rates_multi_source()`, in the same module, is a single-provider orchestrator with no production caller. It is
kept, unwired, as the extension point for future multi-base providers.

## 🔒 One sync per pair at a time

`backend/app/services/fx/sync_claims.py` keeps an in-process registry of the pairs being synced.

- `POST /api/v1/fx/currencies/sync` claims the request's pairs (alphabetical keys) before `sync_pairs_bulk()` and
  releases them when it ends, however it ends.
- A request touching a pair that is already syncing is refused whole with **409**, `detail`
  `{"code": "fx_sync_in_progress", "pairs": [{"pair", "started_at"}]}`: no pair of it is synced, none claimed.
- The scheduler's history-sync job takes the free pairs (`claim_free_pairs()`) and logs the busy ones.

The registry is per process: with several workers each has its own. The browser keeps its own registry too
(`frontend/src/lib/features/fx/fxSyncGuard.svelte.ts`): buttons are off with the reason, and `FxSyncBusyError`
carries the 409.

## 🆕 A new pair syncs its full history

Saving a new pair does not sync it on the server: the frontend does it right after the save.

```mermaid
flowchart LR
    S["Pair saved"] --> Q{"non-MANUAL<br/>provider?"}
    Q -- "no" --> T["'Created' toast"]
    Q -- "yes" --> R["POST /fx/currencies/sync<br/>start: 'min', end: today"]
    R --> O["classifyFxSyncOutcome()"]
    O --> K["toast"]
```

- `finishFxPairCreation()` (`frontend/src/lib/services/fxCreationSync.ts`) sends `start: "min"` and `end` = today.
  The request carries the new pair and the intermediate pairs saved with **Also create intermediate pairs**.
- `"min"` means "everything the provider publishes". The request's `start` is a `SyncStartDate`
  (`date | Literal["min"]`, `backend/app/schemas/refresh.py`), passed to the providers as an `FXProviderStartDate`.
  The whole history, rather than the period of the page that opened the dialog, gives older transactions a rate.
- A pair saved with no route (the `MANUAL` sentinel only) starts no sync and gets a `Created` success toast. Saving
  the routes of an existing pair (edit mode) starts none either.

**Timeouts.** A full history can outlast the client's default timeout, so this request waits up to 120 s
(`FX_SYNC_TIMEOUT_MS`), like the Dashboard's rate sync. The sync windows (`FxSyncModal`, `AssetSyncModal`,
`PageSyncModal`) instead use their **Timeout** field (`SyncModalBase`, default `max(20, item count)` s):
`syncRequestTimeoutMs()` (`frontend/src/lib/utils/sync/syncHelpers.ts`) returns `max(120 s, field + 5 s)`.

After the sync, `classifyFxSyncOutcome()` grades the response:

| Outcome | When | Toast |
|:--------|:-----|:------|
| `failed` / `transport-error` | The request failed, a requested pair is missing from the response, the response has operation errors, or any pair is `failed` | error |
| `skipped` | Every pair is `skipped` | info |
| `partial` | Any pair is not `ok` | warning |
| `ok` | Every pair is `ok` | success |

A refresh callback that fails turns a success or info toast into a warning. Both toasts link the pair name to its
detail page (`fxPairHtml(…, {linkToDetail: true})`).

!!! example "A pair with a chain"

    You add RON/USD with a 2-step chain through EUR and tick **Also create intermediate pairs**. One sync request
    carries RON/USD, EUR/RON and EUR/USD, from `"min"` to today. If EUR/USD comes back `partial` and the others `ok`,
    the toast is a warning.

## 🔗 Related

- 🔀 **[Auto-sync](../configuration/auto-sync.md)** — the route walk, chain dates and the sync statuses
- 🗃️ **[Storing rates](storage.md)** — the dates a sync keeps
