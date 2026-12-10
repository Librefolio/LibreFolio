# 🔐 Several Workers {: #leader-election }

With several uvicorn workers (`./dev.py server --workers N`), each worker is a process of its own, with its own loop,
its own run lock and its own activity record. Two mechanisms keep their runs from doing the same jobs at once;
`cross_process_lock_available()` (`run_lock.py`) says which one applies: it is true where Python has `fcntl`.

| Platform | Mechanism | Who runs the jobs |
|---|---|---|
| With `fcntl`: Linux, macOS, so the Docker image too | [Lock across processes](#cross-process-lock) | Any worker, one run at a time for the data directory |
| Without `fcntl`: Windows | [Leader election](#leader-election-fallback) | The leader; the others answer `not_leader` |

---

## 🗝️ The Lock Across Processes (`run_lock.py`) {: #cross-process-lock }

`scheduler_run_lock()` (`backend/app/services/platform/scheduler/run_lock.py`), an async context manager, holds an
exclusive `flock` on `.scheduler.lock`, at the root of the data directory next to `scheduler_state.json`
(`run_lock_path()`). `_run_locked()` takes it after its [checks](run_loop.md#run-checks), and holds it while it loads
the state, reads the time and runs the due jobs, each saving the state after it.

**The wait.** Each attempt opens the file and tries the lock without blocking, in a thread (`asyncio.to_thread()`).
While another process holds it, the run tries again every `POLL_SECONDS` (0.2 s), up to the wait limit.

**Cancelling it.** No thread stays blocked on the lock, so the wait can be cancelled — at shutdown, when the deadline
cuts the `scheduler` step — without leaving the lock held: an attempt still running releases the lock if it got it.
The release, in a `finally`, runs in a thread too.

### ⏱️ The Wait Limit

A run waits for other runs ten minutes at most: `LOCK_WAIT_SECONDS` (600 s), a constant of `run_lock.py` with no
environment variable. Without it, a stuck job would hold back for good every run waiting behind it, in its own worker
or another, a `wake-sync` included. The jobs have no limit: a run that holds its locks runs its jobs to the end.

**One deadline for both waits.** After the [clock settle](run_loop.md#run-lock), `_run_within_deadline()` fixes the
run's deadline once, `time.monotonic()` + `LOCK_WAIT_SECONDS`. That instant ends both waits:

1. the wait for the run lock of the process (`acquire()` under `asyncio.timeout()`);
2. the wait for this lock (`scheduler_run_lock(deadline=…)`), with the time spent in the first taken from it.

Without `fcntl` only the first exists.

**Inside `scheduler_run_lock()`.** It always makes at least one attempt, so a free lock is taken even past its
`deadline`. While another process holds the lock, the next attempt comes `min(POLL_SECONDS, time left)` later. An
attempt refused at or past the `deadline` raises `SchedulerRunLockTimeout` (a `TimeoutError`), with no attempt in flight
and its descriptor closed. With `deadline=None`, the default, it waits as long as needed.

**Giving up.** A run that reaches the limit runs no job and neither loads nor saves the state:
`_run_within_deadline()` catches the `TimeoutError` of the first wait, `_run_locked()` the `SchedulerRunLockTimeout`
of the second. `_log_gave_up()` logs a WARNING, `Scheduler run gave up waiting for another run`, with:

- `reason`;
- `lock`: `process` or `data_dir`, the lock it was waiting for;
- `waited_s`: the seconds since its wait began;
- `limit_s`.

The run reports `not_leader`, with no jobs, and closes like any run: its busy span ends, it releases the run lock of
its process if it got it, and a catch-up calls `PRICE_REFRESH.run_finished()`. The run that holds the locks goes on
untouched, and the next tick (60 s) tries again.

!!! info "One worker: only the first wait can reach the limit"

    The Docker image, and so a Fly.io machine, runs one worker ([Per Process, Either Way](#workers-per-process)). There
    only a run behind a stuck run of the same process — a wake-up, say — can reach the limit.

### 🔁 Who Runs What

- **Whoever comes second** finds `not_due` what the first run just did ([Inside a Run](run_loop.md#run-checks)).
- **Where the jobs run.** In any worker: the one whose loop ticks, the one that received `wake-sync`, or the one that
  served a user's return, which runs the catch-up at once (after the clock settle) instead of waiting for another
  worker's tick.
- **A `wake-sync` that meets another worker's run** waits for it, ten minutes at most, then answers, its jobs `not_due`.
  Past that limit it gives up and answers `not_leader`, with no jobs.
- **Its `409` (`wake_in_progress`) is per process.** A second call that reaches another worker is not refused: it waits
  for the run in progress. A call that gave up has ended its wake-up, so the next call to its worker is accepted.

### 📄 The File and Its Failures

- **The file.** Hidden and empty, created with mode `0600` and opened with `O_NOFOLLOW`: a symlink in its place is
  refused with an `OSError`, and nothing behind the link is created or locked.
- **Never deleted.** A worker that opened the file before its removal and another that created it again would hold two
  different locks, and two runs would overlap. Leave it in place, and never delete it while LibreFolio runs
  ([Data Directory on Disk](../../architecture/database/data_directory.md#data-directory)).
- **A crash.** The kernel releases a `flock` when its process dies: a worker killed mid-run leaves no stale lock. The
  next run, in any worker, goes ahead, and runs again a job whose state the dead worker did not save.
- **An error.** A lock that cannot be taken (a symlink, a permission problem) raises like any other error outside the
  jobs: the loop logs it, and `wake-sync` answers `status: "error"` with the class name
  ([When a Job Fails](run_loop.md#run-job-errors)).

---

## 👑 Without `fcntl`: Leader Election (`leader.py`) {: #leader-election-fallback }

Where Python has no `fcntl`, `_run_locked()` asks `am_i_leader()` right after the `blocked` check, and only the leader
runs the jobs; with `fcntl`, `am_i_leader()` is never called. It decides at every run with `psutil`, without any lock
file. It reads the process table, so it runs off the event loop (`asyncio.to_thread()`).

- **The leader.** Among the running, non-zombie children of the uvicorn master, the process with the **lowest PID**. If
  it dies, the next run promotes the new lowest PID.
- **Fast paths return `True`:** no parent process (e.g. PID 1 in a container), a parent started with `--reload` (one
  logical worker), a single sibling, or any introspection error — safe because the jobs are idempotent.
- **Another worker** answers `not_leader` and runs no job. A return nudges only the worker that served the request: when
  that one is not the leader, the catch-up waits for the leader's next tick, within 60 seconds.

---

## 🧩 Per Process, Either Way {: #workers-per-process }

The catch-up tracker (`PRICE_REFRESH`, and its header `X-LibreFolio-Price-Refresh`), the activity record and the idle
monitor stay per process. The notice **Updating prices…** shows on the answers of the worker that runs the jobs
([One Process, Several Workers](catch_up_progress.md#price-refresh-workers)), and each worker counts only its own
requests for the idle suspension.

The Docker image runs a single worker (its `CMD` starts `uvicorn` without `--workers`), and so does a Fly.io machine
that runs it.
