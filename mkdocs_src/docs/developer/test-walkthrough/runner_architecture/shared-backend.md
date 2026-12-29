# 🖥️ Shared Test Backend

`SharedTestServer` (`scripts/test_runner/_server.py`) is one test backend for the whole run: pytest modules and
Playwright attach to it instead of starting their own. `--no-shared-server` turns it off, and each test module then
starts its own backend (slower; an escape hatch).

---

## 🚦 When it starts

`_cli.py` opens it (`shared_backend_for()`) before the parallel and consolidated passes, when the invocation needs a
server: `api`, `e2e`, the `all`, `all-backend` and `all-frontend` suites, a whole frontend category, or a frontend
action that runs Playwright specs (`_requires_shared_backend()`).

It sets `LIBREFOLIO_TEST_SHARED_SERVER=1`, the variable pytest modules (`test_server_helper.py`) and
`playwright.config.ts` read to attach to it. Playwright may reuse a running server only in that case
(`reuseExistingServer: SHARED_SERVER`).

```mermaid
flowchart LR
    P{"Lane port free?"} -->|no| R["refuse: another lane"]
    P -->|yes| B["build: dev.py server<br/>--test --build-only"]
    B -->|failed| X["no server"]
    B -->|ok| S["spawn: dev.py server --test<br/>--no-reload --no-scheduler"]
    S --> H{"healthy within<br/>STARTUP_TIMEOUT?"}
    H -->|yes| OK["run the passes"]
    H -->|no| T["print the last log lines"]
```

---

## ▶️ Start

**The run's build comes first.** Before its setups and its server, `_run_passes()` makes the run's one frontend build
(`ensure_run_build()`), of the kind the run needs:

- instrumented, when the run collects JS coverage ([JS coverage collection](../coverage-model/js-collection.md));
- debug, otherwise.

A build of the other kind, left by an earlier run, is replaced there. The build-only step below then finds it up to
date, and so does every category after it. A build that fails ends the run with exit code 1, before any test.

1. **The port.** `start()` refuses a port that another process holds: it never reuses or kills a server that may
   belong to another lane.
2. **The builds.** `build_server_prerequisites()` runs `dev.py server --test --build-only` in the foreground, its
   output on the terminal. That rebuilds the debug frontend and the MkDocs site when they are missing or stale and
   refreshes the JS cache. A failed build starts no server, the documentation's too: half a site is never served to
   the tests, and the next run builds it again.
3. **The server.** `dev.py server --test --no-reload --no-scheduler --workers N`, plus `--coverage` under Python
   coverage, in its own process group. N comes from `--workers`
   ([`--workers` on a frontend category](scheduler-executor.md#-workers-reaches-playwright-too)).
4. **The wait.** `STARTUP_TIMEOUT` is 300 s (`LIBREFOLIO_TEST_STARTUP_TIMEOUT` overrides it, in whole seconds). The
   builds are already done, so it measures the server's start alone.

The build step runs with the runner's environment but without the coverage wiring the server gets: the tooling is
not measured.

### Why `--no-reload` and `--no-scheduler`

- **No reloader.** Under `--reload` uvicorn watches the repository root: one saved file restarts the backend mid-run,
  and every test logging in at that moment dies at 20 s. The signature is a burst of `login()` timeouts scattered
  across unrelated files. It reads like a concurrency bug and is not one.
- **No scheduler.** `populate_mock_data` makes every scheduled job due at once: a test server with the scheduler
  would start refreshing prices against live providers a few seconds in, moving coverage and pulling the network
  into the suite.

### A slow worker is waited for, not killed

With several workers, uvicorn's supervisor kills a worker that does not answer its healthcheck in time: 5 s by
default. A loaded box stalls a test server longer than that, and the killed worker takes its requests with it: a page
waits for an answer that never comes, and under coverage the worker's data is lost. So `dev.py server --test` with
several workers passes `--timeout-worker-healthcheck 60`; a production server keeps uvicorn's 5 s.

??? info "The signature: a page busy for 20 s, and «Child process … died» in `shared-backend.log`"

    A killed worker leaves «Waiting for child process», «Child process … died» and a new «Started server process» in
    the log, after a gap of 10–30 s with no line of the app. A test that was loading a page then waits on a busy flag
    that never clears, such as the FX detail page's `data-busy`, and fails at its timeout.

`playwright.config.ts` passes the same two flags when Playwright starts its own backend (with `--no-shared-server`,
for the gallery, or with `npx playwright test` by hand).

---

## 📝 The log

The server's stdout and stderr (dev.py, uvicorn, the app's console log) go to one file for the whole run:
`shared-backend.log`, in the run's log directory (`--log-dir`, `.testLog` by default), next to the per-unit logs.

- The file is emptied when the run's backend first starts and appended to when it restarts mid-run, so it keeps
  every start's output. The next run archives it with the per-unit logs (`prepare_log_dir()`, `00_archive/`).
- It is a file, not a pipe, so a server that writes a lot never blocks. The spawn sets `PYTHONUNBUFFERED=1` for the
  whole exec chain, so dev.py's own lines come out in order among uvicorn's.
- When a start fails (the process exits during startup, or `STARTUP_TIMEOUT` passes), the runner prints the file's
  path and the last 30 lines written by **that** start, or `(no output)`. It reads at most the file's last 64 KiB.
- With `--log-dir ""` there is no file and the output is discarded.

---

## ⏹️ Pause and stop

**`db create` owns the database file.** It deletes `app.db` and rebuilds it from the migrations, so the shared
backend steps aside while it runs (`database_file_owned_exclusively()`) and starts again afterwards.

**Stop** is SIGTERM to the process group, then a grace period: 30 s under coverage (flushing coverage takes time,
and a SIGKILL during it loses everything), 10 s otherwise. The 10 s are the server's own shutdown budget
(`LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, 8 s by default) plus a margin, so outside coverage a `Shared backend ignored
SIGTERM` warning means the server broke that budget.

!!! warning "A foreign process on the lane's port stops a backend run"

    `db create` checks the lane's test port (`TEST_PORT`, 6041 by default) **before** it deletes anything: when
    something holds it, it aborts and leaves the database untouched, and `SharedTestServer` refuses to start. The
    units after it then fail for a reason they do not name. Before a backend run, check that
    `lsof -ti:6041` (or your lane's port) is empty.

!!! tip "A wedged test server looks exactly like a hung test suite"

    An aborted run can leave uvicorn half shut down yet still **listening**: it accepts connections and answers
    nothing, `/docs` included, so it is the event loop and not a database lock. Both `globalSetup` fetches carry a
    20 s `AbortSignal.timeout` and say what to look for. The cure: kill the process holding the port, or restart
    with `./dev.py server --test --force`.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 🧮 **[Scheduler, executor and `--workers`](scheduler-executor.md)** — how many uvicorn workers it gets
- 📊 **[Python Coverage Data](../coverage-model/python-data.md)** — where the server's coverage parts go
