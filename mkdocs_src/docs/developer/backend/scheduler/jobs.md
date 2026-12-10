# 💼 Jobs and Execution Logs

The scheduler runs three jobs, defined in `backend/app/services/platform/scheduler/jobs.py` and listed, in their order,
in `JOBS` (`scheduler.py`).

| Job | What it does |
|---|---|
| `current_price` | Current prices of the active assets, every few minutes |
| `history_sync` | Price histories of the assets, and FX rates, on configured days and times |
| `profile_read` | Asset profiles from their enrichers, weekly |

Each job ends `ok`, `partial` or `error` from its item counts, a [deferred](pauses_and_failures.md#deferred-items)
item counting as neither ok nor failed.

---

## ⏱️ Current Price Refresh {: #current-price-refresh }

- **Purpose.** Keeps the current prices of every active asset with a price provider up to date. This feeds the
  web app's [live prices](../../frontend/components/features/live-ticker/polling.md#polling) on the Assets list and the asset
  detail page.
- **Frequency.** `scheduler_current_price_frequency_minutes` (default: every 10 minutes), after the
  [retry rule](pauses_and_failures.md#due-rules). Without a readable last run, it is due at once.
- **Execution.** `AssetSourceManager.get_current_prices_bulk()` (concurrency 3) on every active asset that has a
  provider assignment. With no such asset, the job still writes its state and its log entry.

---

## 📅 History Sync {: #history-sync }

- **Purpose.** Syncs the historical price series (closing prices) of the assets and the FX rates.
- **Frequency.** Days of the week (e.g. `mon,tue,wed,thu,fri,sat`) and times of the day (e.g. `06:00` and `23:00`), as
  local wall-clock values in `scheduler_timezone` ([Configuration Integration](index.md#configuration-integration)).
- **Execution.** `AssetSourceManager.bulk_refresh_prices()` (concurrency 3) for the same assets as the current price,
  one `FARefreshItem` per asset with its own window. Then `sync_pairs_bulk()` once, for the pairs of every FX conversion
  route without a `MANUAL` step. Every window ends today.
- **Busy pairs.** A pair that a user's sync is already syncing is left to it (`claim_free_pairs()`,
  `backend/app/services/fx/sync_claims.py`): the job logs `Scheduler: FX pairs skipped, a sync of each is already running`
  and syncs the others.

### 🕳️ Missed Slots {: #missed-slots }

After a previous run, the most recent slot of a configured day — today or up to `MISSED_SLOT_LOOKBACK_DAYS` (7) days
back, in `scheduler_timezone` — is due when it fell after that run. A week holds every configured day, so the most
recent slot is always found.

- A slot missed while the server was off, asleep or [blocked](run_loop.md#run-checks) runs at the next run — startup,
  tick, return or wake-up — instead of at the next slot; after a failure, once its
  [wait](pauses_and_failures.md#pauses-and-failures) is over.
- Several missed slots make one run.
- Without a previous run (no `last_run_at`, or one that cannot be read), only today's slots count.
- An always-on instance, which runs every minute, sees no difference.

!!! example "A weekend off"

    Slots `06:00` and `23:00`, days Monday to Saturday. The history sync last ran on Saturday at 06:00, and the server
    was off from Saturday 20:00 to Sunday 10:00. When it starts on Sunday, the `startup` run syncs the history, because
    Saturday's 23:00 slot fell after the last run. With today's slots only, it would wait for Monday 06:00, Sunday not
    being a configured day.

### 🪟 The Window {: #history-sync-window }

`_history_sync_start(today, horizon_days, last_saved)` is the one place a window's start is decided. The window always
covers the horizon, `scheduler_history_sync_horizon_days` (1–365, default 14: the **Lookback horizon** of the
[schedule](../../../admin/settings/scheduler.md#market-data-scheduler)).

| The item's last saved value | The window starts |
|---|---|
| Inside the horizon | `today − horizon` |
| Older than the horizon | The day after it, but not before `today − HISTORY_CATCH_UP_MAX_DAYS` (365 days, the horizon's own maximum) |
| None, or dated in the future | `today − horizon`: the scheduler never fetches a whole history |

!!! example "A month asleep"

    Horizon 14 days, today 31 March. An asset whose last saved price is 1 March starts on 2 March, so its gap is filled.
    One whose last price is 25 March starts on 17 March, the horizon.

A whole history stays with the syncs a user starts: with `start="resume"`, `backend/app/services/assets/refresh.py`
falls back to the provider's full history when nothing is saved.

An instance that was off, asleep, suspended or blocked for longer than the horizon fills its gap at its first history
sync, whichever [run](run_loop.md#run-reasons) brings it (`JOBS` calls `run_history_sync()` with the settings'
horizon). The reach back, `HISTORY_CATCH_UP_MAX_DAYS`, is a constant of `jobs.py`, with no setting or environment variable.

**Last saved values.** `_last_price_dates()` reads `max(PriceHistory.date)` per asset, and `_last_fx_dates()`
`max(FxRate.date)` per pair, one grouped `SELECT` each. `FxRate` stores a pair in alphabetical order (`base < quote`), so
the lookup sorts the pair first: `USD-EUR` reads the rows of `EUR-USD`.

**FX pairs share one window.** Each asset gets its own window; the FX pairs share their single `sync_pairs_bulk()`
call, which starts at the earliest of their starts. The providers fetch by currency, so a pair behind widens the days of
the call, not the number of requests, and every pair of the call gets the wider window.

**In the server log.** When an asset or a pair starts before the horizon, the job logs
`Scheduler: history sync reaches back` at INFO, just before its closing `Scheduler: history sync` line, with:

- `assets_behind` and `fx_pairs_behind`: how many assets and pairs start before the horizon;
- `earliest_start`: the earliest start of all, an ISO date.

Nothing else records the window, neither the [job log entry](#execution-logs) nor `scheduler_state.json`, so the admin
panel does not show it.

An item that stays behind — an asset its provider does not quote, a pair it does not serve — is
asked again for its gap, up to a year, at every history sync, and the line comes back each time. A pair behind also
widens the window of every other pair.

---

## 📖 Profile Read {: #profile-read }

- **Purpose.** The weekly read of the asset profiles (costs, countries, sectors and the like) from their enrichers, for
  every active asset with at least one enricher binding (`run_profile_read()`, which calls `refresh_assets()` of
  `backend/app/services/enrichers/refresh.py`). It is not a price job: it never shows **Updating prices…** and does not
  touch the [catch-up tracker](catch_up_progress.md#price-refresh-tracker).
- **Frequency.** `scheduler_profile_read_days` (default `sat`) and `scheduler_profile_read_times` (default `03:00`),
  local wall-clock values in `scheduler_timezone`.
- **Due rule.** `due_profile_read()` applies the [retry rule](pauses_and_failures.md#due-rules) first, then the
  [missed-slot rule](#missed-slots) of the history sync on its own days and times.
- **Retry round.** A read that an enricher refused for too many requests is deferred, and the voices that enricher
  declares are held until then. The job's `retry_at` is the end of the shortest pause, or
  `PROFILE_READ_DEFAULT_RETRY_SECONDS` (15 minutes) when no pause says.
- **One retry at most.** `round_started_at` in its `JobState` marks the start of the round. The retry continues it: it
  does not read again the bindings read since, holds nothing, and sets no further retry.
- **Failures.** A profile read that raises waits like the history sync, up to `FAILURE_BACKOFF_MAX_SECONDS`
  ([Failures](pauses_and_failures.md#job-failures)).

---

## 📜 Execution Logs (`joblog.py`) {: #execution-logs }

Every job run that ends is appended to `logs/scheduler_jobs.jsonl` in the data directory, one JSON object per run.

| Part | Content |
|---|---|
| Header | `ts` (ISO timestamp with offset), `job` (`current_price`, `history_sync` or `profile_read`), `duration_s`, `status` (`ok`, `partial` or `error`), `retry_at` (when the [deferred](pauses_and_failures.md#pauses-and-failures) items are retried, ISO 8601 in UTC; `null` when there is none) |
| `summary`, current price | `ok`, `err`, `deferred` |
| `summary`, history sync | `assets_ok`, `assets_err`, `assets_deferred`, `fx_ok`, `fx_err`, `fx_deferred` |
| `summary`, profile read | `ok`, `err`, `deferred`, counted per asset |
| Items, current price | `items`: asset, `ok`, `error` |
| Items, history sync | `assets` and `fx`: status, `provider`, `errors`, and `prices_changed`/`events_changed` or `points_changed` |
| Items, profile read | `items`, one per asset: `asset_id`, `name`, `status` (`ok`, `error` or `deferred`), `voices_written`, `error`, and `icon_url` when it has one |

A deferred item counts in neither `ok` nor `err`. In the price jobs it adds `deferred: true`, and `retry_after`
(seconds) when it knows its wait: a history item keeps its `status`, a current-price item has `ok` set to `false`.

**Rotation.** After each append, the file is trimmed to its last 500 entries (`MAX_ENTRIES`).

**What is not there.** A job that raises appends no entry: its failure is in the server log, `Scheduler job failed`
([When a Job Fails](run_loop.md#run-job-errors)), and in its state ([Failures](pauses_and_failures.md#job-failures)). An entry
does not say which days a history sync covered: a run that reached back past the horizon says so only in the server log
([The Window](#history-sync-window)).

### 🖥️ In the Admin Panel

The state of each job — its last run that ended, the deferred retry and the wait after a failure — is kept in
`scheduler_state.json` at the root of the data directory (`state.py`, atomic write-then-rename). The admin UI reads
both files through admin-only endpoints:

- `GET /api/v1/settings/scheduler/state`: the state of `current_price`, `history_sync` and `profile_read`, each with its
  `last_items_deferred`, `retry_at`, `consecutive_failures` and `next_attempt_at` (`SchedulerJobStateInfo`), plus
  `scheduler_timezone` and the server's UTC clock;
- `GET /api/v1/settings/scheduler/log?since=ISO`: the entries, newest first, with every field listed above
  (`SchedulerLog*`).

Both response models are in `backend/app/schemas/settings.py`. A state file or a log entry without some of these fields
gives their defaults: `0`, `false` or `null`.

The panel shows them ([Market Data Scheduler](../../../admin/settings/scheduler.md#market-data-scheduler)):

- the **Scheduler Status** row adds a line with the current-price job's `next_attempt_at` if it is still ahead as the
  tab loads the state, else its `retry_at` if that one is (`pendingSchedulerRetry()`);
- the log marks each deferred item with a pause icon, counts them with ⏸ in the entry's summary, and shows the entry's
  `retry_at` (**Retry at**) in its header.

The code is in `frontend/src/lib/features/settings/`: `tabs/GlobalSettingsTab.svelte` and `schedulerRetry.ts` for the
row, `SchedulerLogModal.svelte` for the log.
