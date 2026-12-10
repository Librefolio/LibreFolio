# ⏳ Catch-up Progress {: #price-refresh }

A run at startup, on a return or for a wake-up is a **catch-up** (`CATCH_UP_REASONS`): the run a user may be waiting
for, after the server started, woke up or went a minute without requests. While one of its jobs runs, the web app shows
the notice **Updating prices…** ([the web app's side](../../frontend/components/features/live-ticker/price-refresh.md#price-refresh)).
A `tick` is never a catch-up: the notice would come back every few minutes.

The server tells the web app in two ways, both read from one tracker, `PRICE_REFRESH`:

- the header `X-LibreFolio-Price-Refresh` (`PRICE_REFRESH_HEADER`), `starting` or `running`, on every `/api/` answer
  while a catch-up is pending;
- `GET /api/v1/system/price-refresh`, which the web app asks every 3 s once it has seen the header, until the answer is
  `idle`.

```mermaid
sequenceDiagram
    participant App as Web app
    participant MW as ActivityMiddleware and routes
    participant Sched as scheduler_loop
    participant Tracker as PRICE_REFRESH

    App->>MW: first request after 60 s of silence
    MW->>Tracker: announce(return), from the return listener
    MW->>Sched: nudge
    MW-->>App: /api/ answers carry X-LibreFolio-Price-Refresh starting
    Sched->>Tracker: run_started(return), in run_due_jobs
    Note over Sched: clock settle (2 s), run lock, checks
    App->>MW: GET /system/price-refresh, every 3 s
    MW-->>App: state starting
    Sched->>Tracker: job_started(current_price)
    App->>MW: GET /system/price-refresh
    MW-->>App: state running, the notice shows
    Sched->>Tracker: job_finished(items_ok), then run_finished()
    App->>MW: GET /system/price-refresh
    MW-->>App: state idle, the notice goes
```

---

## 🧮 The Tracker {: #price-refresh-tracker }

`PRICE_REFRESH` is a `PriceRefreshTracker` (`scheduler.py`): one per process, in memory, behind a `threading.Lock`,
because the loop, the activity record and the route (a plain `def`, run in FastAPI's thread pool) reach it from different
threads. `price_refresh_progress()` returns its state now, a `PriceRefreshProgress(state, reason, job, since, last_finished_at, last_refreshed)`.

**States.**

| State | When |
|---|---|
| `starting` | A catch-up is pending and no job runs: from the announcement through the settle, the [checks](run_loop.md#run-checks) and the lock waits, another worker's run included, and between two jobs |
| `running` | A catch-up is pending and a job runs, with the job's name |
| `idle` | Otherwise |

**Pending.** A catch-up is pending from `announce(reason)` or `run_started(reason)`, whichever comes first, until the
last run counted by `run_started()` has ended (`run_finished()`).

- The loop announces `startup` as it starts, `FIRST_RUN_DELAY_SECONDS` (5 s) before its first run.
- The return listener announces `return` on the request's thread, before the request runs.
- `run_due_jobs()` calls `run_started(reason)` for a catch-up reason before the clock settle, and `run_finished()` in a
  `finally`, also when the run raises or is cancelled. That is how a wake-up begins one.
- Runs overlap: a wake-up during a return run is a second counted run, and the catch-up ends with the last of them.
- A catch-up announced while another is pending changes nothing: the first reason and its start (`since`) stay.

**Jobs.** `_run_job()` calls `job_started(name)` before each job of every run, and `job_finished(items_ok)` after it
(`None` when the job is cancelled); `profile_read` (`price_banner=False`) never touches the tracker.

A job that finishes while a catch-up is pending counts for it, a tick's included: the user waits for the
prices, whatever run brings them. So a user who comes back while a tick's job runs sees `running` at once.

**The end.** When the last counted run ends, the state is `idle`. If a job finished while the catch-up was pending, the
tracker keeps when it ended (`last_finished_at`) and whether a job brought an item up to date (`last_refreshed`: an
`items_ok` above 0).

A job that raised reports 0, and a [deferred](pauses_and_failures.md#deferred-items) item is not up to date. A catch-up
that ran no job — nothing due, or a run stopped by its checks — leaves both as they were.

**Guards.** `announce()` and `run_started()` refuse a reason outside `CATCH_UP_REASONS`, `tick` included, with
`ValueError`; `run_finished()` without a counted run does nothing. `reset()` forgets everything: the loop calls it as it
stops.

---

## 📨 The Header {: #price-refresh-header }

As it starts, the loop registers `PRICE_REFRESH.header_value` for `X-LibreFolio-Price-Refresh` on the activity record,
with `current_activity().register_response_header()`, and removes it as it stops (`remove_response_header()`).
`ActivityMiddleware` (`backend/app/services/platform/sleep_wake/activity.py`) adds every registered header to each
answer whose path starts with `/api/` (`API_PATH_PREFIX`), the probes excepted, the answer of `wake-sync` included.

- **Read when the answer starts**, on its `http.response.start` message, not when the request arrives. The return
  listener runs before the request, so the answer to the request that ended the silence already says `starting`,
  although the run starts at least 2 s later ([clock settle](run_loop.md#run-lock)).
- **Only while a catch-up is pending.** `header_value()` gives `starting` or `running`, and `None` while idle; a provider
  that returns `None` or an empty string adds nothing. Without a catch-up no answer carries the header, so the web app
  asks nothing.
- **The route's own header wins.** A header of the same name already on the answer is kept. Names are compared in any
  case, and the header goes out with its name in lower case.
- **A provider that fails** — it raises, or returns a value a header cannot carry (a line break, a character beyond
  Latin-1) — is skipped while the others still answer. Its first failure in a row is logged as a warning,
  `Response header provider failed`.

The mechanism is generic: `activity.py` imports nothing from the scheduler, and `MIDDLEWARE_STACK` does not change. The
web app is served from the same origin, so it reads the header without any CORS setting.

---

## 🛰️ The Route {: #price-refresh-route }

`GET /api/v1/system/price-refresh` (`backend/app/api/v1/system/price_refresh.py`) answers the tracker's state,
`PriceRefreshResponse` (`backend/app/schemas/sleep_wake.py`). It reads the same tracker as the header, so the two agree.

- **Signed-in users only**, any role: `get_current_user` answers `401` without a valid session, and the answer tells
  nothing about anyone's data. On a blocked instance the route is not on the allow-list: a signed-in user gets the `423`
  of the [Instance Block](../../architecture/security/instance-block.md#instance-block). The web app stops asking at the first `4xx`
  ([After a 4xx](../../frontend/components/features/live-ticker/price-refresh.md#price-refresh-4xx)).
- **A user's request** for the activity record: while the web app asks, the idle suspension sees a user.

| Field | What it holds |
|---|---|
| `state` | `idle`, `starting` or `running` |
| `reason` | Why the pending catch-up runs: `startup`, `return` or `wake`; `null` when idle |
| `job` | The job running now, `current_price` or `history_sync`; only while `running` |
| `since` | When the pending catch-up began, in UTC; `null` when idle |
| `last_finished_at` | When the last catch-up that ran a job ended, in UTC; `null` before the first |
| `last_refreshed` | Whether that catch-up brought at least one item up to date |

The last two describe the last catch-up that ran a job, also while another one is pending: the web app reads them once
the answer is `idle`. An answer during the history sync of a return:

```json
{
  "state": "running",
  "reason": "return",
  "job": "history_sync",
  "since": "2026-10-16T07:12:03.120044Z",
  "last_finished_at": "2026-10-16T05:00:14.611230Z",
  "last_refreshed": true
}
```

---

## 👥 One Process, Several Workers {: #price-refresh-workers }

The tracker belongs to its process, like the loop and the activity record. With several workers, each runs its loop and
announces its own catch-ups, and the jobs run in the worker whose run holds the
[lock across processes](workers.md#cross-process-lock): the notice shows on that worker's answers only.

- **Another worker's catch-up** stays `starting` while its run waits for that lock, ten minutes at most, then finds its
  jobs `not_due`, or gives up, and goes back to `idle` without ever answering `running`.
- **A worker with no catch-up pending** answers `idle`. A question it answers may end the web app's tracking early: the
  notice may be missing, never stuck.
- **Without `fcntl`**, only the [leader](workers.md#leader-election-fallback) runs the jobs, and the other workers' runs
  end `not_leader` within seconds.

The Docker image runs one worker.

**With the scheduler off** there is no notice either:

- with `LIBREFOLIO_NO_SCHEDULER` the loop does not start, so the header is never registered and the web app never asks:
  the test runner's server and the gallery never show the notice;
- with the **Scheduler Enabled** setting off, the loop still announces its catch-ups, whose runs end `disabled` without
  a job: the answers say `starting` for a few seconds, and the notice never shows.

**Tests:** `./dev.py test services scheduler-price-refresh` (the tracker, the wiring of `run_due_jobs()` and of the
loop, the header through `ActivityMiddleware`), `./dev.py test services sleep-wake-activity` (the response headers of
the activity record) and `./dev.py test api system-price-refresh` (the route).
