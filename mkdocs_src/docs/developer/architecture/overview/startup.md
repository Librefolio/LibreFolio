# 🚀 Server Startup and Shutdown

How the backend process builds the app, prepares everything before the first request, and stops cleanly. Part of the
[System Architecture Overview](index.md).

```mermaid
flowchart LR
    M["main.py<br/>builds the app"] --> S["STARTUP_STEPS<br/>in order"]
    S --> R["serving requests"]
    R --> F["FINALLY_STEPS<br/>always"]
    F --> D["SHUTDOWN_STEPS<br/>after a normal end"]
```

---

## 🏗️ Building the App {: #server-startup }

`backend/app/main.py` sets up the test mode and the logging, then builds the app. `backend.app.main:app` is uvicorn's
entry point.

1. `FastAPI(..., lifespan=lifespan)`.
2. `install_middleware(app)`: the [middleware stack](#middleware).
3. `install_validation_error_handler(app)` (`backend/app/api/validation_errors.py`): a `422` that never sends the
   request's input back — see [Validation Errors Without the Input](../security/requests-and-errors.md#validation-errors).
4. `install_response_validation_handler(app)` (`backend/app/api/response_validation.py`): a response that breaks its
   model is logged without its content — see [Request Logs](../security/logs-and-output.md#request-logs).
5. `install_server_error_handler(app)` (`backend/app/api/server_errors.py`): a `5xx` answers with the request id and
   the type of its failure; its cause reaches the log once — see [Error Answers](../security/error-answers.md#error-answers).
6. The API v1 router under `API_V1_PREFIX`.
7. `install_static_site(app)` (`backend/app/services/platform/static_site.py`): the documentation, the web app and
   the SPA catch-all, registered last — see [Static Site and Browser Caching](static_site.md).

---

## 🔢 The Startup Steps {: #startup-steps }

The lifespan (`lifespan()` in `backend/app/services/platform/app_lifespan.py`) runs `STARTUP_STEPS` before the first
request, in this order.

**Early checks and restore**

1. `shutdown-watchdog`: wraps uvicorn's handlers of SIGTERM and SIGINT (`install_shutdown_watchdog()`, in
   `shutdown_budget.py`), only where uvicorn serves from the main thread with its own signal handlers. The first signal
   arms the shutdown watchdog, unless the budget is 0, and ends the open Tool calculations at once
   ([Shutdown](../patterns/tool_plugins/isolated_execution.md#shutdown) of the Tool executor).
2. `announce`: logs `Starting LibreFolio` with the version, the database path and the test mode.
3. `configuration-checks`: runs the [configuration checks](../security/configuration-checks.md#configuration-checks)
   (`log_configuration_audit()`, in a thread). A configured secret that cannot be used stops the server; every other
   finding is logged.
4. `signal-plugins`: checks the signal-plugin runtime (`validate_signal_runtime()`) and discovers the signal plugins.
5. `tool-catalog`: loads the [Tool](../patterns/tool_plugins/index.md) catalogue (`ToolPluginRegistry.get_snapshot()`, in a
   thread).
6. `sqlite-tmp`: creates and empties `.sqlite-tmp/` of the data directory (`prepare_sqlite_tmp_dir()`, in
   `backend/app/config/work_dir.py`), unless the operator set `SQLITE_TMPDIR` to another folder, before the restore's
   steps open a database. The variable itself is set at the top of `backend/app/main.py`, before `sqlite3` is
   imported: SQLite reads it then ([SQLite Temporary Files](../database/data_directory.md#sqlite-tmp)).
7. `work-folders`: checks and creates the [work and cache folders](../database/data_directory.md#outside-folders),
   outside the data directory (`ensure_work_dir()`, `ensure_cache_dir()`, in a thread): one that breaks the rules
   raises `WorkDirError` and stops the start, naming the folder and its variable. It runs before the restore's steps,
   so a misconfigured folder stops a start before a pending restore is applied, never between its replacement and its
   commit.
   Then `sweep_work_folder()` empties the work folder's `jobs/`, skipping what a running backup or check holds, and
   `remove_legacy_cache()` removes `cache/pdf-fonts/` from the data directory when it finds one.
8. `pending-restore`: applies a [restore](../security/backup-restore.md#backup-restore) confirmed for the next start
   (`apply_pending_restore()`, in `backend/app/services/platform/instance_backup/apply.py`, in a thread), before any
   step reads the data. It makes a safety backup of the data, then replaces the folders with the checked copy
   ([The Safety Backup and the Replacement](../security/backup-restore-apply.md#backup-restore-swap)), leaves the
   restore waiting with its reason, or puts back from the safety backup a restore that a killed start left half done. It
   stops the start on [a restore an earlier version left half way](../security/backup-restore-apply.md#backup-restore-earlier),
   as the launcher does before it.
9. `restore-state`: asks whether the state of the restore can be read (`probe_restore_state()`, in
   `backend/app/services/platform/restore_guard.py`, in a thread). It never stops the start; see
   [A process that serves no data](#serving-no-data).

**Data on disk and database**

10. `data-directories`: creates the [data directories](../database/data_directory.md#data-directory) (`ensure_data_dirs()`).
11. `serving-lock`: takes the shared serving lock on the data directory (`hold_serving_lock()`, in a thread), held until
    the process exits. From here on no restore replaces or puts back the data under this process.
12. `risk-scenarios`: loads the [risk](../../backend/risk/architecture/index.md) scenario catalogue
    (`initialize_risk_scenario_catalog()`).
13. `default-avatars`: seeds the default avatars (`seed_default_avatars()`).
14. `database`: creates or [migrates](../database/migrations.md#migrations) the database (`ensure_database_exists()` in
    `database_bootstrap.py`). A failed `alembic upgrade head` stops the server (`sys.exit(1)`).
15. `post-migration-fixes`: runs the [post-migration fixes](../database/post_migration.md#post-migration-fixes) in a thread; they
    never stop the startup.
16. `lone-transfer-legs`: turns the [lone giving legs](../database/post_migration.md#lone-transfer-legs) of `TRANSFER`s, left by
    broker deletions of earlier versions, into `ADJUSTMENT`s that take the units out, without a value
    (`convert_lone_giving_legs_at_startup()`). With something to convert, it first runs `PRAGMA quick_check` and leaves
    a damaged database as it is. It never stops the startup.
17. `global-settings`: seeds the missing [global settings](../settings/index.md) (`_initialize_global_settings()`).

**Accounts and the restore commit**

18. `admin-bootstrap`: applies the variables of the [initial administrator](../access_control/initial_admin.md#initial-admin)
    (`startup_admin_bootstrap()`, in `backend/app/services/accounts/bootstrap_admin_service.py`). On an instance
    without accounts it creates the administrator, inactive, with its setup link. A generated link goes out by email in
    a background task, so the step never waits for the mail server.
19. `restore-commit`: completes a restore this start applied (`finish_pending_restore()`, in a thread): every session
    ends, the backup's one-time links are revoked, and the restore is recorded as committed. A step **before** it that
    raises rolls the restore back at the next start; a step after it does not.
20. `restore-owner`: after a restore from the app on a managed instance, gives the owner the account the administrator
    chose (`assign_restored_owner()`, in `backend/app/services/platform/instance_backup/owner.py`). Then it asks whether
    anything still keeps the owner from it (`probe_owner_assignment()`, in `restore_guard.py`). It never raises; see
    [A process that serves no data](#serving-no-data).
21. `owner-sync`: compares the owner's address with `LIBREFOLIO_ADMIN_EMAIL` (`startup_owner_sync()`, in
    `backend/app/services/accounts/instance_owner.py`). The address is recorded, or a new one is confirmed by a link
    sent by email in a background task. It runs after `restore-commit`, which revokes every live one-time link, and
    never stops the startup.
22. `backup-leftovers`: removes what backup runs killed outright left in clear (`sweep_backup_leftovers()`, in
    `backend/app/services/platform/instance_backup/leftovers.py`, in a thread) — see
    [What a run killed outright leaves](#backup-leftovers).
23. `last-backup`: without a [date of the last backup](../database/data_directory.md#last-backup), writes now as the
    start of the count (`start_counting()`, in `backend/app/services/platform/instance_backup/last_backup.py`, in a
    thread). It never raises.
24. `upload-leftovers`: removes the uploads a run killed outright left half written (`sweep_upload_leftovers()`, in
    `backend/app/services/files/upload_leftovers.py`, in a thread). A file another worker is receiving is locked, and
    stays. It never raises. See [Data Directory on Disk](../database/data_directory.md#uploads).

**Key checks**

25. `instance-key-check`: checks the instance key against its stored check value (`run_instance_key_check_at_start()`).
    The value is written on the first start; a mismatch is said in the log; a deliberate change is accepted with
    `LIBREFOLIO_INSTANCE_KEY_ACCEPT`. It also runs while the instance awaits a restore, and never raises.
26. `plugin-secrets-check`: runs the [plugin secrets check](../security/configuration-checks.md#plugin-secrets-check)
    (`log_plugin_secrets_check()`). Stored system secrets of the plugin settings that the instance key cannot read are
    one error in the log, with their count. It never stops the startup.

**Background work**

27. `stored-currencies`: starts the audit of the stored currency codes in a worker thread and goes on at once
    (`log_stored_currency_audit()` in `backend/app/services/platform/stored_currencies.py`) — see
    [The stored currency audit](#stored-currencies).
28. `provider-prewarm`: starts the provider cache pre-warm in the background (`_prewarm_provider_caches()`).
29. `market-holidays`: starts building the market-holiday table in the background, in its own process
    (`start_market_holiday_prewarm()`).
30. `brim-parse-pool`: starts the BRIM parse pool's forkserver when the warm-up is on — see
    [The BRIM parse-pool warm-up](#brim-parse-pool).
31. `scheduler`: starts the [scheduler](../../backend/scheduler/index.md) task (`scheduler_loop()`).
32. `idle-monitor`: only with `LIBREFOLIO_IDLE_SUSPEND_MODE=fly`. It registers the busy checks `tools`, `backup`
    (a backup or the check of an archive for a restore) and `restore-restart` (a restart the command line asked for) on the activity record and starts the idle monitor
    (`start_idle_monitor()`, in `sleep_wake/idle_monitor.py`). The monitor asks Fly.io to suspend the machine when nothing is busy and no user request has come for
    `LIBREFOLIO_IDLE_SUSPEND_MINUTES`, on a socket the [container's entrypoint](docker.md#fly-api-socket) gives it.
33. `restart-requests`: looks every two seconds for the restart that `dev.py backup restore` asks for
    (`restart_request.start_watching()`; [The Command Line's Request](../security/backup-restore.md#backup-restore-request)).
    Never skipped.
34. `memory-cleanup`: makes Python look for abandoned objects less often (`make_cleanup_rarer()`, in
    `backend/app/services/platform/memory_cleanup.py`), and logs how long it took. Always the last step, and never
    skipped — see [Rarer memory cleaning](#memory-cleanup).

---

## 🔍 Step Details {: #step-details }

### 🚫 A process that serves no data {: #serving-no-data }

Two steps can leave the process up but serving no data (`restore_interrupted()`):

- `restore-state`, when the state of the restore cannot be read: a restore may have stopped half way. The step logs one
  error.
- `restore-owner`, while the owner has no account (`pending`, or the code of a refusal).

From there, the later steps that repair, write or warm up the data or run jobs are skipped, each with a
`Startup step skipped` line. They are `post-migration-fixes`, `lone-transfer-legs`, `admin-bootstrap`, `owner-sync`,
`stored-currencies`, `provider-prewarm`, `market-holidays`, `brim-parse-pool` and `scheduler`, when they come after
the step that tripped.

Every API route but a few answers `423 instance_restore_interrupted` — see
[A Restore Stopped Half Way](../security/instance-block.md#restore-interrupted).

An instance that awaits its restore (`LIBREFOLIO_AWAIT_RESTORE`, `awaiting_restore()`) skips the same steps from
`admin-bootstrap` on (`skip_when=_serving_no_data`): no initial administrator nor `/setup` link, since a backup brings
its own, and no scheduler nor warm-up on an empty database. The two repairs, `post-migration-fixes` and
`lone-transfer-legs`, skip only on an unreadable restore state (`skip_when=restore_interrupted`). The database, the
restore's own steps and the idle monitor always run.

### 🧹 What a run killed outright leaves {: #backup-leftovers }

`backup-leftovers` removes:

- the checks a stopped server left running;
- the jobs of the backups that died with their process, ended `backup_interrupted`, and their work folders;
- the backups past their hour;
- clear files found in the data directory: decrypted archives in the copies, `.decrypt-*` folders of `backups/`.

The work folder itself, where the running jobs write, is emptied earlier, by `work-folders`.

It never touches what a running process holds, nor anything through a link. Details:
[What a Run Killed Outright Leaves](../security/secure-backups-leftovers.md#backup-leftovers). It never raises, because after `restore-commit` a
step that raises would stop every start: a part that fails is logged as an error, and the others still run.

### 💱 The stored currency audit {: #stored-currencies }

It runs once the repairs are done and the restore is settled, because it reports on the data. Read-only, on a
connection with `trusted_schema` off, it logs one warning when the database holds currency codes that are not ISO 4217
codes: names or numbers saved as written by earlier versions.

The reader's side is in the admin guide,
[Command-Line Tools](../../../admin/cli_tools/index.md), «Currency Codes That Are Not ISO Codes». Its scans take about 0.6 s
at a million price rows. It never stops the startup.

### 📥 The BRIM parse-pool warm-up {: #brim-parse-pool }

With the [warm-up](../../backend/brim/architecture/concurrency.md#parse-pool-warm-up) on (`brim_prewarm_enabled()` in
`backend/app/config/brim.py`, from `LIBREFOLIO_BRIM_PREWARM`: off by default, on in test mode), the step starts the BRIM
parse pool's forkserver in a worker thread (`prewarm()` in `backend/app/services/brim/brim_parse_pool.py`). The
forkserver is preloaded with the BRIM module and its plugins, so the first parse after a start forks a ready worker.

- Off: the step does nothing. A value it cannot use is logged as a warning and starts nothing either.
- A failed warm-up is logged and never stops the startup: the first parse starts the forkserver, as with the warm-up
  off.

### ♻️ Rarer memory cleaning {: #memory-cleanup }

Python frees an object as soon as nobody uses it. Only objects that hold each other need a search, which stops the
whole process while it goes through the ones alive. With Python's own thresholds a calculation, which makes millions of
objects, spends a large part of its time there, in pauses that every page waits for. The step does three things:

1. It cleans once (`gc.collect()`).
2. It sets apart what the start leaves (`gc.freeze()`): modules, schemas and catalogues live as long as the process, and
   are never looked at again. That is why the step is the last one.
3. It raises the thresholds (`CLEANUP_THRESHOLDS`). Abandoned objects are still found, later.

| Process | Its cleaning |
|---|---|
| The server | Rarer, from this step |
| The chief of a shared calculation, and its helpers | The same thresholds, which the chief sets by itself (`clean_less_often()`) |
| Risk workers, Tools and their searches, file imports, the holiday table | Python's own: none of them is a copy of the server |

A process that one day forks from the server would take both the thresholds and the objects set apart. The thresholds
are measured on Python 3.13: measure them again before moving to another version, whose search may work in another way.

---

## 🛑 Shutdown {: #shutdown }

1. The lifespan's `finally` runs `FINALLY_STEPS`: `tool-executor` stops the Tool executor, also when serving ended
   with an error.
2. Only after a normal end, it logs `Shutting down LibreFolio` and runs `SHUTDOWN_STEPS`, in this order:

| Step | What it stops |
|---|---|
| `idle-monitor` | Sets the idle monitor's stop event and awaits its task, when it runs |
| `scheduler` | Sets the scheduler's stop event and awaits its task |
| `restart-requests` | Sets the watcher's stop event and awaits its task |
| `providers` | The asset, FX and BRIM providers |
| `brim-parse-pool` | The BRIM parse pool (`blocking=True`) |
| `quant-pools` | The quant worker pools |
| `calculation-pool` | A calculation shared out among processes: the one at work is ended with all of them (`services/platform/calculation_pool.py`) |
| `portfolio-engine` | The portfolio replay's threads: a queued replay is cancelled, never waited for |
| `icons` | The fetches of icons, cancelled; a name being resolved is not waited for ([Icons Served by the Instance](../security/icons.md)) |
| `market-holidays` | Any holiday build, ended at once |
| `caches` | The TTL caches |
| `child-processes` | The child processes still alive (parse, risk, calculation, Tool workers), so none outlives the server; only where the watchdog is installed |

When the shutdown budget runs out, the watchdog logs `Shutdown budget exhausted: ending the process`, ends the child
processes and exits with status 75, whatever still holds the server.

**Exit status.** `SHUTDOWN_TIMEOUT_EXIT_STATUS` (`backend/app/config/sleep_wake.py`) is 75, `EX_TEMPFAIL`, and nothing
else uses it: whoever supervises the server tells a slow stop from a crash. The other codes are in
[Exit Status](../../../admin/configuration_security/shutdown.md#exit-status).

- **A restart in place** that outlasts the budget exits with 75 too: the launcher never gets to start again.
- `./dev.py server` answers 130 or 143 after a signal, but passes a 75 through (`run_server_live()`).
- **78** comes before any start step: the launcher found
  [a restore an earlier version left half way](../security/backup-restore-apply.md#backup-restore-earlier).
  `./dev.py server` ends with 78 too.
- **With `--workers`** the watchdog is in each worker: it ends that worker alone. A restart in place still starts again.

---

## 🧩 Steps and Middleware: the Contract {: #lifecycle-contract }

`backend/app/services/platform/lifecycle.py` runs the steps; it imports nothing of the app.

### ➕ Adding a step

- One line at its place in `STARTUP_STEPS`, `SHUTDOWN_STEPS` or `FINALLY_STEPS`:
  `Step("my-step", lambda: my_function())`.
- A startup step goes before `memory-cleanup`, which stays the last: it sets apart what the others leave in memory.
- `run` returns `None` or an awaitable (a coroutine, a `Task`), which the runner awaits. A blocking startup call goes
  through `asyncio.to_thread()`, as `post-migration-fixes` does.
- The lambda finds `my_function` in `app_lifespan` when the step runs, so a test replaces it with
  `monkeypatch.setattr(app_lifespan, "my_function", ...)`.

### ▶️ Startup and shutdown rules

- **Startup** (`run_startup_steps()`): each step runs to its end, in order. An exception stops the startup, and no
  shutdown step runs.
- **Shutdown order is declared, not derived**: `SHUTDOWN_STEPS` is not the reverse of `STARTUP_STEPS`. A step that
  must also run after a serving error belongs in `FINALLY_STEPS`.
- **Shutdown** (`run_shutdown_steps(steps, deadline)`): a step that raises is logged as an error
  (`Shutdown step failed`) and the next step runs anyway. The runner returns one `StepOutcome` per step.
- **`current_step()`** names the step in progress, `startup:<name>` or `shutdown:<name>`, and is `None` between steps
  and while the app serves. A watchdog thread can read it to name a step that hangs.

### ⏱️ The shutdown deadline {: #shutdown-deadline }

`deadline` is an instant on `time.monotonic()`. The lifespan's `finally` gets it once from `shutdown_deadline()`
(`backend/app/services/platform/shutdown_budget.py`) and gives it to both `FINALLY_STEPS` and `SHUTDOWN_STEPS`.

- **After a SIGTERM or SIGINT** in a process with the watchdog installed: the watchdog's deadline (the signal plus the
  budget) less `CLEANUP_MARGIN_SECONDS` (0.75 s), kept for the last step.
- **Without a signal or without a watchdog**: the current time plus the budget, less uvicorn's drain share
  (`shutdown_drain_seconds()`: 3/8 of the budget, at least 1 s), worked out at each call.
- **The budget** is `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, 8 s by default. `0` means no limit: `shutdown_deadline()`
  returns `None` and no step is ever cut. A value that cannot be used is logged once and the 8 s apply (see *Stopping
  the Server* in [Configuration](../../../admin/configuration/index.md)).
- **Under a deadline**, each step gets the time left, never less than `MIN_STEP_SECONDS` (0.2 s), so the short steps
  still run after an overrun. A step past its time is cut (the coroutine or task it awaits is cancelled) and logged as
  a warning (`Shutdown step cut by the deadline`).
- **`blocking=True`** marks a synchronous call that may block (`brim-parse-pool`). Under a deadline its `run()` is
  called in a worker thread, so the deadline holds; the thread cannot be stopped, and the sequence moves on without it.
  What `run()` returns is awaited as for any step.
  Without a deadline, and at startup, the flag changes nothing. A synchronous step without it runs on the event loop,
  where a deadline cannot cut it.

!!! example "A deadline after SIGTERM"

    The budget is the default 8 s. SIGTERM arrives at t = 100.0 s: the watchdog's deadline is 108.0 s, and the steps'
    deadline is 108.0 − 0.75 = 107.25 s. If `scheduler` hangs until 107.25 s, it is cut there; the next steps still
    get 0.2 s each.

### 🧅 Adding a middleware {: #middleware }

One `MiddlewareEntry(name, cls, options)` at its place in `MIDDLEWARE_STACK`
(`backend/app/services/platform/middleware.py`). The first entry is the outermost: the first to see a request and the
last to see its response. `install_middleware(app)` adds the entries from the last, because Starlette puts each
middleware outside the ones added before it.

| Order | Entry | What it does |
|---|---|---|
| 1 | `activity` | `ActivityMiddleware` (`backend/app/services/platform/sleep_wake/activity.py`): the user's presence and the requests in flight |
| 2 | `request_id` | `RequestIdMiddleware` (`backend/app/services/platform/request_id.py`): an id for every request, in every log line and in the `X-Request-Id` of its response — see [Request Logs](../security/logs-and-output.md#request-logs) |
| 3 | `security_headers` | `SecurityHeadersMiddleware` (`backend/app/services/platform/security_headers.py`) — see [Response Headers](../security/response-headers.md#response-headers) |
| 4 | `gzip` | Response compression |
| 5 | `cors` | CORS |

- **`activity` is outermost** so that it sees every request first and counts the compression of a response as in
  flight. The probes are not counted. The scheduled wake-up `/system/wake-sync` (`WAKE_PATHS`) and the hosting panel's
  routes under `/backup/panel/` and `/panel/` (`PANEL_PATH_PREFIXES`) count as in flight, never as the user's presence.
- **`activity` adds response headers** that a feature registers on the activity record (`register_response_header()`)
  to every `/api/` answer but a probe's, unless the route set that header itself. Today: the scheduler's
  `X-LibreFolio-Price-Refresh`, present while prices catch up (see
  [Catch-up Progress](../../backend/scheduler/catch_up_progress.md#price-refresh-header)).
- **`request_id`** also covers the `500` of an exception nobody handled.
- **`security_headers`** sets `X-Content-Type-Options: nosniff`, `Referrer-Policy` and `Permissions-Policy` on every response. With
  `LIBREFOLIO_FRAME_PROTECTION` on (the default) it adds frame protection; with `LIBREFOLIO_CSP_REPORT_ONLY` on (as in
  the managed profile), a report-only Content-Security-Policy on the web app's pages. Each unless the route set its own.
