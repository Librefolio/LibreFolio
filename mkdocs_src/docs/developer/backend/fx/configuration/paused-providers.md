# ⏸️ Paused Providers {: #paused-providers }

A provider that answers «too many requests», or that has used up the instance's call limit, is paused: until the pause
ends, LibreFolio does not call it. The sync then treats its legs as failed and falls back to the pair's next route.

## 🚪 The one boundary

Every call to an FX provider goes through `call_fx_provider()` (`backend/app/services/fx/runtime.py`): the fetches of
`sync_pairs_bulk()`, those of the unwired `ensure_rates_multi_source()`, and the supported-currency catalogue.

- A provider that refused for too many requests is paused, as the asset providers are
  ([Provider Pauses](../../assets/architecture/provider-calls.md#provider-pauses)).
- Until the pause ends, the boundary raises `FXRateLimitedError` (`error_code = "RATE_LIMITED"`, `retry_after` = the
  seconds left) without calling the provider.
- A refusal met during a fetch pauses the provider the same way, and the error carries the pause decided. An answer
  ends a pause.
- Before the pause, a provider with a required setting left empty is refused with `FXNotConfiguredError`; after it,
  the call is counted against the [instance call limit](#instance-call-limit).

```mermaid
flowchart LR
    C["call_fx_provider()"] --> N{"settings<br/>missing?"}
    N -- "yes" --> NC["FXNotConfiguredError"]
    N -- "no" --> P{"paused?"}
    P -- "yes" --> R["FXRateLimitedError"]
    P -- "no" --> L{"call limit<br/>full?"}
    L -- "yes" --> E["FXCallLimitError<br/>+ pause to window end"]
    L -- "no" --> F["provider fetch"]
    F -- "too many requests" --> R
```

## 🔄 In a sync

- **A paused provider is a failed leg.** `_fetch_provider()` records the refusal and fails every leg of that provider
  with its message, logged at INFO with no traceback. The pair goes on to its next route, as after any failed leg; the
  legs of every route were fetched in the same pass, so the next route is not delayed.
- **The cache comes first.** A fetch found in the 5-minute cache of the sync (`_fx_fetch_cache`) is used even while
  its provider is paused.

### 🏷️ The pair result {: #pair-result }

A pair that ended `failed` or `partial` while one of its routes uses a provider that refused or was paused carries
`error_code: "RATE_LIMITED"` and `retry_after`: the shortest wait among those providers, the first moment one of its
routes may work again. A pair that another route served (`ok`), and a `skipped` pair, carry neither.

!!! example "Two routes, both refusing"

    EUR/USD has ECB (paused for 600 s) and FED (paused for 120 s). Both routes fail: the pair is `failed` with
    `retry_after` = 120, when FED may answer again.

## 📚 The catalogue

`GET /fx/providers` answers with the provider's last known currency list, as after any failure, and asks again 5
minutes later (`RETRY_AFTER_FAILURE_S`, `backend/app/services/fx/catalog.py`).

## 🔢 The instance call limit {: #instance-call-limit }

A provider with `calls_external_service` (every real provider; `MANUAL` and the `mockfx` test providers do not) is
counted before each call, the catalogue's included. It is counted on its own row of `plugin_call_counters`, or on the
shared group whose credits it spends (`call_counter.call_owner(provider, "fx")`,
`backend/app/services/platform/call_counter.py`).

A full limit refuses the call without making it: `FXCallLimitError`, an `FXRateLimitedError` whose `details` name the
window and the limit. The sync answers it as a refusal (a failed leg, the next route, the pair's `retry_after`). The
provider is paused exactly until the window ends, on a key of its own that carries the settings fingerprint, as for
the asset providers ([Provider Pauses](../../assets/architecture/provider-calls.md#provider-pauses)).
