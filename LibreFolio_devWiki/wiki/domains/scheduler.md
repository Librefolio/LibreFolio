---
title: "Domain: SCHEDULER"
category: domain
features: [F-052, F-053]
status: implemented
mkdocs: "developer/backend/scheduler/index.md"
---

# Domain: SCHEDULER

> **Corrected 2026-10-09 (checked at `b0635b0cf`).** This page was written as a design ("under active development").
> The scheduler shipped in Phase 08 ([[sources/phase08-scheduler-backend]], [[entities/market-data-scheduler]]): code in
> `backend/app/services/platform/scheduler/`, admin endpoints `GET /api/v1/settings/scheduler/state` and `/log`, configuration
> in the admin Global settings (`SchedulerConfigModal.svelte`). History-sync times are in the configured **scheduler
> timezone**, not server time ([[decisions/scheduler-converts-at-decision]]). The narrative below is kept.

> Automated market data maintenance — keeps asset prices and FX rates current in the background so users never have to manually trigger syncs.

## What it does

LibreFolio's manual sync model (user clicks "Sync" on an asset or FX pair) is sufficient during initial setup but impractical for a live portfolio. The Scheduler domain adds a background daemon that automatically keeps data current: a configurable interval for current-price refresh (default 10 minutes, suitable for near-real-time monitoring) and a once-daily history sync at a configurable time (default 23:00 server time, suitable for end-of-day close prices).

The scheduler is embedded in the FastAPI process rather than being a separate service. It uses the asyncio native event loop — a 1-minute tick that checks the current time and configured schedules, then dispatches to the existing asset sync and FX sync service methods. Settings are read from `GlobalSetting` on every tick, meaning an admin can change the sync frequency or disable the scheduler without restarting the application.

Multi-worker deployment (multiple uvicorn workers) requires leader election to avoid duplicate syncs. The design uses `psutil` to enumerate running workers, elects the lowest-PID process as leader, and re-evaluates leadership on every tick. This is self-healing: if the leader process dies, the next tick's election promotes a new leader. No locks, no Redis, no external coordination.

> 2026-11-07 lint: superseded on POSIX by a lock. Since `3bcef3cf4` (2026-10-17, Z-11, decision N71) every worker has
> its own loop and a run takes `<data_dir>/.scheduler.lock` with `flock` before it reads the state, so a second worker
> waits and finds the jobs not due; the psutil election (`leader.py`) is only the fallback where `fcntl` is missing
> (Windows). See `backend/app/services/platform/scheduler/run_lock.py` and [[entities/market-data-scheduler]].

The admin can configure and monitor the scheduler via the Scheduler Settings UI (F-053): toggle enabled/disabled, set frequencies, see the last-run time and next scheduled run for each job type. The scheduler state is written atomically to `scheduler_state.json` (write-then-rename) and survives application restarts.

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-052]] | Market Data Scheduler (asyncio daemon) | backend | core — background tick dispatcher, leader election | documented |
| [[F-053]] | Scheduler Settings UI (admin-managed cron config) | frontend | display — admin panel to configure and monitor scheduler | documented |

## Architecture at a glance

```mermaid
graph TD
    FastAPI[FastAPI startup] -->|start| Scheduler[Scheduler daemon<br/>asyncio 1-min tick]
    Scheduler -->|read on every tick| GlobalSettings[(GlobalSetting DB<br/>scheduler_enabled, frequencies, time)]
    Scheduler -->|psutil leader election| Leader{Lowest PID?}
    Leader -->|yes| Dispatch[Dispatch jobs]
    Leader -->|no| Skip[Skip — not leader]
    Dispatch -->|current price interval| AssetSync[F-027 Asset Sync<br/>asset_current_fetch]
    Dispatch -->|daily at configured time| HistSync[F-027 Asset Sync<br/>full history]
    Dispatch -->|daily| FXSync[F-017 FX Rate Sync]
    AssetSync -->|skip if inactive| ActiveFilter[Asset.active = True]
    FXSync -->|skip if inactive| FXActiveFilter[FxPair.active = True]
    Dispatch -->|atomic write| StateFile[scheduler_state.json<br/>last_run, next_run]
    AdminUI[F-053 Scheduler Settings UI] -->|PATCH /settings/global/bulk| GlobalSettings
    AdminUI -->|GET /settings/scheduler/state| StateFile
```

## Key decisions that shaped this domain

- **APScheduler rejected** — the design evaluated APScheduler but rejected it due to overhead for just two job types and the complexity of `reschedule_job()` when settings change dynamically. A simple asyncio tick with DB-read on every cycle is sufficient and more transparent.
- **Embedded in FastAPI process** — running the scheduler as a separate service (cron job, Celery worker) would require inter-process communication for settings. Embedding in the FastAPI process means settings changes take effect on the next tick without any infrastructure.
- **psutil leader election** — the lowest-PID heuristic is deterministic, self-healing, and requires no shared state beyond the process list. It is correct for the single-host Docker deployment model.

## Known problems / limitations

No open problems — this domain is not yet implemented. The design is fully specified and waiting for Phase 8 capacity.
*2026-11-07 lint: stale since Phase 08 — implemented (see the banner at the top).*

## What comes next

This entire domain is Phase 8. The implementation order will be:
1. F-052: scheduler daemon + leader election + state file
2. Backend endpoint `GET /api/v1/admin/scheduler/state`
3. F-053: Scheduler Settings UI in the admin settings page

*2026-11-07 lint: all three shipped in Phase 08; the endpoint is `GET /api/v1/settings/scheduler/state` (plus `/log`),
not `/admin/...`, and the UI is `frontend/src/lib/features/settings/SchedulerConfigModal.svelte`.*

Once the scheduler is running, [[F-091]] Multi-Worker Cache Server (planned idea) will be re-evaluated: the current in-process cache works for single-instance deployments, but a shared cache (Redis) may be needed if multiple hosts are added.

## Source files

| Role | Path |
|------|------|
| Global settings API (scheduler config) | `backend/app/api/v1/settings.py` |
| Global settings service | `backend/app/services/accounts/global_settings_service.py` |
| Asset sync service (called by scheduler) | `backend/app/services/assets/refresh.py` |
| FX sync service (called by scheduler) | `backend/app/services/fx/sync.py` |
| Scheduler module | `backend/app/services/platform/scheduler/scheduler.py` |
| Run lock across workers (primary since 2026-10-17) | `backend/app/services/platform/scheduler/run_lock.py` |
| Leader election (fallback without `fcntl`) | `backend/app/services/platform/scheduler/leader.py` |
| Scheduler configuration modal | `frontend/src/lib/features/settings/SchedulerConfigModal.svelte` |
| Settings page (admin) | `frontend/src/routes/(app)/settings/[...path]/+page.svelte` |
