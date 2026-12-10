# 🕐 Market Data Scheduler

LibreFolio keeps current prices, price histories, exchange rates and asset profiles up to date with a background loop
of its own, inside the server process: no crontab, no Celery.

The code is in `backend/app/services/platform/scheduler/`: the loop and the runs in `scheduler.py`, the jobs in
`jobs.py`, the job log in `joblog.py`, the saved state in `state.py`, the settings in `settings.py`, and the worker
coordination in `run_lock.py` and `leader.py`.

---

## 🗺️ Who Calls Whom

Every run goes through one function, `run_due_jobs(reason)`, which runs the jobs that are due and returns a `RunReport`.
The loop calls it at startup, every 60 seconds and when a user comes back; a hosting panel or a cron job calls it
through `POST /api/v1/system/wake-sync` ([When a Run Happens](run_loop.md#run-reasons)).

```mermaid
flowchart LR
    Life["app_lifespan.py<br/>step scheduler"] --> Loop["scheduler_loop()"]
    Act["Activity record<br/>(user returns)"] -.->|nudge| Loop
    Loop -->|"startup, tick, return"| Run["run_due_jobs(reason)"]
    Wake["POST /system/wake-sync"] -->|wake| Run
    Run --> Jobs["JOBS<br/>current_price, history_sync, profile_read"]
    Jobs --> State["scheduler_state.json"]
    Jobs --> Log["logs/scheduler_jobs.jsonl"]
    Run --> Tracker["PRICE_REFRESH"]
    Tracker --> Header["X-LibreFolio-Price-Refresh"]
    Tracker --> Route["GET /system/price-refresh"]
```

A run at startup, on a return or for a wake-up is a [catch-up](catch_up_progress.md#price-refresh), which the web app
shows as **Updating prices…**.

---

## ⚙️ Configuration Integration {: #configuration-integration }

The scheduler's options are global settings, stored in the `GlobalSetting` table. An administrator changes them in the
admin panel ([Market Data Scheduler](../../../admin/settings/scheduler.md#market-data-scheduler)), which saves them with
`PATCH /api/v1/settings/global/bulk`. A run reads them again (`load_scheduler_settings()`) once it passes its
[first checks](run_loop.md#run-checks), so a change applies at the next run, within a minute, without a restart.

| Setting | Default | Used by |
|---|---|---|
| `scheduler_enabled` | `true` | every run |
| `scheduler_current_price_frequency_minutes` | `10` | [current price](jobs.md#current-price-refresh) |
| `scheduler_history_sync_times`, `scheduler_history_sync_days` | `06:00,23:00`, `mon,tue,wed,thu,fri,sat` | [history sync](jobs.md#history-sync) |
| `scheduler_history_sync_horizon_days` | `14` | history sync window |
| `scheduler_profile_read_days`, `scheduler_profile_read_times` | `sat`, `03:00` | [profile read](jobs.md#profile-read) |
| `scheduler_timezone` | `UTC` | every day and time above |

**Local wall-clock slots.** Days and times are local values in `scheduler_timezone`. The due check builds each slot in
that zone, on its own local date, and turns it into a UTC instant only to compare it, so the slots follow daylight
saving time. [History Sync](jobs.md#history-sync) says which slots count.

**Checked on save.** `PATCH /api/v1/settings/global/bulk` checks each value with `validate_global_setting_value()`
against `GLOBAL_SETTINGS_CONSTRAINTS` (`backend/app/schemas/settings.py`): 1–1440 minutes, 1–365 days, at least one
`HH:MM` time and one day, a time zone the server knows. One refusal answers 422, listing every refused value, and
writes nothing.

**Fallbacks at read time**, for a stored value that skipped that check (written to the database by hand, say):

- a time zone that `zoneinfo` cannot load counts as UTC (`_scheduler_zoneinfo()`, through `zoneinfo_or_utc()`);
- an empty or invalid day list counts as Monday to Saturday.

`zoneinfo` reads the system's time zone database first. The Docker image installs Debian's `tzdata` and
`tzdata-legacy`, which holds old names such as `Asia/Calcutta` and `US/Eastern`
([Docker Image](../../architecture/overview/docker.md#docker-image)).

---

## 📚 In this guide

- 🔄 **[The Run Loop](run_loop.md)** — the loop's life, when a run happens, one run at a time, the checks, the run
  report
- ⏸️ **[Provider Pauses and Failures](pauses_and_failures.md)** — deferred items, the retry and the wait after a failure
- ⏳ **[Catch-up Progress](catch_up_progress.md)** — the tracker, the response header and the route behind
  **Updating prices…**
- 🔐 **[Several Workers](workers.md)** — the lock across processes and the leader election
- 💼 **[Jobs and Execution Logs](jobs.md)** — the three jobs, their windows and their log

---

## 🔗 Related

- 📡 **[Live Prices](../../frontend/components/features/live-ticker.md)** — how the Assets list and the asset detail
  page poll current prices
- ⏳ **[Updating prices…](../../frontend/components/features/live-ticker/price-refresh.md#price-refresh)** — how the web app follows a
  catch-up, and its notice
- 💰 **[Asset Architecture](../assets/architecture/index.md)** — pricing provider pipelines and sync steps
- ⚙️ **[Settings System](../../architecture/settings/index.md)** — dynamic global configuration
