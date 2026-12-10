# ⏸️ Provider Pauses and Failures {: #pauses-and-failures }

Two things move a job's next run, in opposite directions:

- a price provider that pauses after «too many requests» **defers** some of the job's items, and the job is retried as
  soon as the first pause is over, unless its regular round comes first;
- a job that **raises** is held back, for a wait that doubles at each failure in a row.

---

## 🐢 Deferred Items {: #deferred-items }

The provider-call boundaries, `call_provider()` for the assets and `call_fx_provider()` for the exchange rates, pause a
provider after it answers «too many requests» (HTTP 429). Until the pause ends they refuse every call to it at once,
without reaching the provider.

- **Length.** 60 s by default, doubling at each refusal in a row, up to 1 h. A `Retry-After` sent by the provider is
  honoured, up to one day.
- **Tuning.** `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` and `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` (`.env.example`,
  section «Sleep and Wake»; for administrators, [Provider Pauses](../../../admin/settings/provider_pauses.md#provider-pauses)).
- **The rest** is in [Provider Pauses](../assets/architecture/provider-calls.md#provider-pauses) and
  [Paused Providers](../fx/configuration/paused-providers.md#paused-providers).

An item refused that way comes back with `error_code="RATE_LIMITED"` and `retry_after`, the seconds until the provider
may be called again. The jobs (`jobs.py`) count it as **deferred**, whatever its status or value: neither ok nor failed.

- A current price that fell back on the last stored price is deferred.
- A history item that saved some prices anyway is deferred, even one marked `ok`.
- An FX pair carries `RATE_LIMITED` only when it ended `failed` or `partial`, not when another route served it.

**Status.** `_classify_job_status(ok, total, deferred)` gives `ok` when every item succeeded (or there was none),
`error` when none did and none was deferred, and `partial` otherwise. A job with deferred items is `partial`, even
when all of them were deferred.

**`retry_at`.** At its end, the job records when to retry: now, in UTC, plus the shortest `retry_after` among its
deferred items. An item that does not know its wait (pauses turned off, a refusal without `Retry-After`) does not count;
when none knows it, `retry_at` stays `null` and the deferred items wait for the regular round. The profile read has a
[rule of its own](jobs.md#profile-read).

!!! example "Two deferred items"

    The current-price job ends at 10:00:00 UTC with two deferred items: one with `retry_after` 120, one with 300.
    `retry_at` is 10:02:00. At the first run from then on, within a tick, the job is due again, unless its regular
    round came first.

---

## 📐 The Due Rules {: #due-rules }

`_retry_rule()` comes first in `due_current_price()`, `due_history_sync()` and `due_profile_read()`, each on its own
job's state:

1. A `next_attempt_at` still ahead holds the job back: it is not due, whatever the reason of the run, a wake-up
   included.
2. A `retry_at` that has come makes it due. It brings the job forward, never later than the regular round: when the
   regular round comes first, the job runs then, and the items whose provider is still paused are deferred again,
   without a call.
3. Otherwise the regular rule applies: the frequency for the current price, the slots for the
   [history sync](jobs.md#history-sync) and the profile read.

A timestamp that cannot be read counts as none. No timer waits for these moments: the loop sees them at its next run,
within a tick (60 s). A machine that sleeps runs nothing, so the answer of the scheduled wake-up reports `retry_at`, for
a hosting panel to plan its next wake-up.

---

## 💥 Failures {: #job-failures }

A job that raises, or whose state cannot be saved after it, goes through `_record_failure()`:

- `consecutive_failures` grows by one;
- `next_attempt_at` is now, in UTC, plus 60 s × 2^(failures − 1) (`FAILURE_BACKOFF_BASE_SECONDS`), capped per job;
- `last_status` becomes `"error"` and `last_error` the exception's class name; the rest of the state is kept, a pending
  `retry_at` included;
- `last_run_at` and `last_duration_s` stay those of the last run that ended, so a missed slot stays due: the job is
  normally due again as soon as its wait is over;
- the state is saved at once; a save that fails again is only logged (`Scheduler state not saved after a failed job`).

| Job | Cap of the wait | With the default settings |
|---|---|---|
| `current_price` | its own frequency, `scheduler_current_price_frequency_minutes` × 60: never tried less often than its schedule asks | 60, 120, 240, 480 s, then 10 minutes |
| `history_sync` | `FAILURE_BACKOFF_MAX_SECONDS`, 3600 s | 60 s doubling up to 1920 s, then an hour |
| `profile_read` | `FAILURE_BACKOFF_MAX_SECONDS`, 3600 s | as the history sync |

A job that **ends** — returns instead of raising — writes a new `JobState`, whatever its status, `error` included, with
`consecutive_failures` back to 0 and no `next_attempt_at`. Only a job that raises waits: items that fail do not hold a
job back.

---

## 👁️ Where It Shows

| Where | Fields |
|---|---|
| `scheduler_state.json` (`JobState`, `state.py`) | `last_items_deferred` and `retry_at`, written by the job at its end; `consecutive_failures` and `next_attempt_at`, written by `_record_failure()` and reset by a job that ends. `retry_at` and `next_attempt_at` are ISO 8601 in UTC |
| Job log (`joblog.py`) | The deferred items, their counts in `summary` and `retry_at` on the entry: see [Execution Logs](jobs.md#execution-logs) |
| Run report (`JobOutcome`) | `items_deferred`, and `retry_at` as a `datetime` in UTC: see [The Run Report](run_loop.md#run-report). The scheduled wake-up passes both on to its caller (`WakeSyncJob`) |

`load_state()` ignores the keys it does not know, so a state file written by a newer version does not reset the state,
and a file without some keys loads with their defaults.
