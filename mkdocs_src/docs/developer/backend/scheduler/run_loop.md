# 🔄 The Run Loop

`scheduler_loop()` (`backend/app/services/platform/scheduler/scheduler.py`) is an `asyncio.Task` of the server
process. Every run of the jobs goes through `run_due_jobs(reason)`, in the same module: the loop calls it, and so does
the scheduled wake-up route (`backend/app/api/v1/system/wake.py`).

```mermaid
flowchart TD
    Start["🚀 Lifespan startup"] --> FirstWait["⏳ Wait 5 s or a nudge"]
    FirstWait -->|startup| Run["⚙️ run_due_jobs(reason)"]
    Wake["⏰ POST /system/wake-sync"] -.->|wake| Run
    Run -->|"return, wake: settle 2 s"| Lock["🔒 Run lock of the process"]
    Lock --> Checks{"🚦 May it run?"}
    Checks -->|"No: disabled, blocked, not_leader"| Report["📋 RunReport"]
    Checks -->|Yes| FileLock["🗝️ Lock across processes (with fcntl)"]
    FileLock --> Jobs["⚡ Each due job in turn"]
    Lock -.->|"wait limit: not_leader"| Report
    FileLock -.->|"wait limit: not_leader"| Report
    Jobs --> Report
    Report -->|"startup, tick, return"| Wait["💤 Wait 60 s, a nudge or the shutdown"]
    Wait -->|"60 s: tick"| Run
    Wait -->|"nudge: return"| Run
    Wait -->|shutdown| Stop["🛑 Loop stopped"]
```

---

## 🧵 The Loop's Life

- **Start.** The `scheduler` step of `STARTUP_STEPS` (`backend/app/services/platform/app_lifespan.py`), followed only by
  `idle-monitor`, starts the loop with `asyncio.create_task()`. The step is skipped on an instance that serves no data:
  one awaiting its restore, or whose restore stopped half way (`_serving_no_data()`).
- **Stop.** The `scheduler` step of `SHUTDOWN_STEPS`, right after `idle-monitor` at its head, sets
  `shutdown_event` and awaits the task before the providers are shut down. When the shutdown deadline cuts the step, the
  task is cancelled ([lifecycle contract](../../architecture/overview/startup.md#lifecycle-contract)).
- **The shutdown event.** The loop waits on `shutdown_event`, its timer and the return nudge at once, so a shutdown ends
  a wait at once. It does not interrupt a run: the loop stops once the run in progress is over.
- **Clean exit.** As it stops, the loop removes its return listener and its response header, and resets the
  [catch-up tracker](catch_up_progress.md#price-refresh-tracker).
- **Turned off.** Any non-empty `LIBREFOLIO_NO_SCHEDULER` keeps the loop from starting and from registering its
  listener and header; a run asked for anyway answers `disabled`. `./dev.py server --no-scheduler` sets it to `1`, as
  the test runner's server and the gallery screenshots do.

---

## ⏰ When a Run Happens {: #run-reasons }

Each run has a reason (`RunReason`), which its log line carries. Any other value is refused with `ValueError` before
anything happens.

| Reason | When |
|---|---|
| `startup` | The first run, `FIRST_RUN_DELAY_SECONDS` (5 s) after the loop starts. A nudge brings it forward; a shutdown in the meantime ends the loop without it. |
| `tick` | `TICK_SECONDS` (60 s) after the end of the previous run. |
| `return` | At once, when a user's request comes after at least `CATCH_UP_AFTER_SECONDS` (60 s) of silence. |
| `wake` | A call to `POST /api/v1/system/wake-sync`, which streams the run's report back to its caller. |

**The nudge on return.** The loop registers a return listener, `scheduler-catch-up` (`CATCH_UP_LISTENER`), on the
process's activity record (`current_activity()`, `backend/app/services/platform/sleep_wake/activity.py`). The record
calls it at the start of a user's request after at least 60 seconds without one. The probes, the wake-up and the
hosting panel's routes are not a user's requests.

The listener does two things:

1. it announces the catch-up (`PRICE_REFRESH.announce("return")`, [Catch-up Progress](catch_up_progress.md#price-refresh));
2. it sets the loop's nudge with `loop.call_soon_threadsafe()`, so it works from any thread: the waiting loop runs
   `return` at once.

**Why a nudge.** The record measures silence on the wall clock, so time spent suspended counts. The loop's timer runs
on the monotonic clock, which does not count it: after a resume, the next tick could still be a minute away.

The nudge is cleared when a run starts: nudges that arrive during a run make one `return` run right after it.

---

## 🔒 One Run at a Time {: #run-lock }

- **Run lock.** `run_due_jobs()` takes an `asyncio.Lock`, one per event loop, for its checks and its jobs, so two runs
  of the process never overlap. The second one waits, then loads the state the first one saved, and does not run again
  what it just ran. Past the [wait limit](workers.md#cross-process-lock), ten minutes, it gives up.
- **Across processes.** Where Python has `fcntl`, runs of different workers take turns the same way, on a lock file
  taken after the [checks](#run-checks) ([Several Workers](workers.md#leader-election)).
- **Busy work.** From start to end — the clock settle and both lock waits included, whether the run returns, raises or
  is cancelled — the run is busy work on the activity record (`current_activity().busy("scheduler")`). The idle
  monitor never suspends the machine in the middle of a run.
- **Clock settle.** A `return` or `wake` run first waits `CLOCK_SETTLE_SECONDS` (2 s), before the locks and before it
  reads the time; `startup` and `tick` never wait. After a Fly.io resume the wall clock is corrected within a few
  hundred milliseconds, and a request may be served before that.

---

## 🚦 Inside a Run {: #run-checks }

Under the run lock of its process, a run goes through these checks, in this order. The first that stops it gives the
run's status: no job runs, and the state is not loaded.

1. The scheduler is off, `LIBREFOLIO_NO_SCHEDULER` (`scheduler_disabled()`): `disabled`.
2. The instance is blocked, `LIBREFOLIO_BLOCKED` (`instance_blocked()`): `blocked`. A blocked instance updates no
   price and no exchange rate. Once the block is lifted (a restart), the first run catches up the
   [missed history-sync slot](jobs.md#history-sync).
3. Only where Python has no `fcntl` (Windows): this process is not the leader (`am_i_leader()`,
   [Leader Election](workers.md#leader-election-fallback)): `not_leader`. With `fcntl` (Linux, macOS) this check does
   not exist: any worker may run the jobs.
4. The `scheduler_enabled` setting is off: `disabled`. The settings are read from the database
   (`load_scheduler_settings()`) at each run that gets this far.

A run that waits longer than `LOCK_WAIT_SECONDS` (ten minutes, counted after the clock settle) for either lock stops the
same way, with `not_leader` ([wait limit](workers.md#cross-process-lock)).

**The jobs.** Where Python has `fcntl`, the run takes the [lock across processes](workers.md#cross-process-lock)
(`scheduler_run_lock()`), waiting while another worker's run holds it. Then it:

1. loads the state (`load_state()`);
2. reads the wall clock once (`utc_now()`) for every due check;
3. takes the jobs of `JOBS` in order: `current_price`, `history_sync`, `profile_read`. A job not due is reported
   `not_due`; a due job runs on the loaded state, which is saved right after it (`save_state()`).

So a run that waited for another worker's run reads the state that run saved, and the time after the wait: what that
run just did is `not_due`. `am_i_leader()`, each attempt at the lock across processes, `load_state()` and
`save_state()` touch the process table or the disk, so they run off the event loop (`asyncio.to_thread()`).

**Backup clean-up.** After the run, still inside its busy span, `run_due_jobs()` applies the clean-up of the kept
backups (`_clean_up_kept_backups()`, which calls `retention.apply_cleanup()` on the data directory). It is
housekeeping, not a job: it appears in no `RunReport`, runs on a worker thread at most once an hour in the process
(`BACKUP_CLEANUP_INTERVAL_SECONDS`, 3600 s, on the wall clock: the hours asleep count), and an error in it is only logged.

### 💥 When a Job Fails {: #run-job-errors }

Each job runs in its own `try`:

- **A job that raises**, or whose save after it raises, is reported `error` with the exception's class name only. The
  message and traceback stay in the server log (`Scheduler job failed`, with `job` and `reason`), never in the outcome,
  which a caller may pass on. The next job still runs.
- **Its failure is recorded** in the job's state at once: the job keeps the `last_run_at` of its last run that ended,
  so its regular rule still finds it due, but it waits first, longer at each failure in a row
  ([Provider Pauses and Failures](pauses_and_failures.md#pauses-and-failures)).
- **A cancellation** is not caught: the run releases its locks, the one across processes included, and its busy span.
  It records no failure, so no wait. A job it cuts before its state is saved stays due, so the next start runs it again.
- **An exception outside the jobs** — settings or state unreadable, a lock across processes that cannot be taken (a
  symlink in its place, a permission problem) — leaves `run_due_jobs()`. The loop logs it (`Scheduler run failed`) and
  goes on; the scheduled wake-up answers `status: "error"` with its class name.

---

## 📋 The Run Report {: #run-report }

Each run returns a `RunReport(reason, status, started_at, finished_at, jobs)`. It is generic: a future job —
notifications, say — is one more entry of `JOBS`, and one more outcome.

**`status`:**

- `ok` when no job ran or every job that ran is `ok`;
- `error` when every job that ran is `error`;
- `partial` otherwise;
- with `jobs` empty, the check that stopped the run: `disabled`, `blocked` or, without `fcntl` only, `not_leader`;
- `not_leader` too, with or without `fcntl`, for a run that gave up at the [wait limit](workers.md#cross-process-lock).

**`started_at` and `finished_at`** are in UTC, from the moment the run holds the run lock of its process, before its
checks: a wait for another worker's run falls between them. A run that gave up waiting for the run lock of its process
has both at the moment it gave up; one that gave up at the lock across processes has them as any run.

**`jobs`** holds one `JobOutcome(name, status, started_at, duration_s, items_ok, items_err, error, items_deferred, retry_at)` per job, in order, with `status` `ok`, `partial`, `error` or `not_due`:

| The job | Its outcome |
|---|---|
| ran | what its `JobState` holds after it: status (`ok` when it wrote none), duration, item counts (the deferred ones in `items_deferred`), error, `retry_at` |
| raised | `error`, its duration, the exception's class name in `error`, and the end of its wait (`next_attempt_at`) in `retry_at` |
| was not due | `not_due` and, in `retry_at`, the end of a wait after a failure if still ahead, else a deferred retry still ahead, else `None` |

`retry_at` is a `datetime` in UTC ([Provider Pauses and Failures](pauses_and_failures.md#pauses-and-failures)).

**In the log.** `run_due_jobs()` logs each report, `Scheduler run finished`, with the reason, the status and the jobs that ran:
at INFO when a job ran, at DEBUG otherwise, so runs with nothing due stay out of an INFO log.
