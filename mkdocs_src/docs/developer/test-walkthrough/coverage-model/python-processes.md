# 🧬 Python Coverage in Child Processes

Python code that runs outside the pytest process — the backend Playwright drives, and the interpreters it spawns —
writes its coverage only if its own tracer starts and is allowed to stop cleanly. This page covers both chains.

---

## 🎭 The E2E server: a signal chain {: #frontend-coverage-architecture }

This is **Python** coverage driven by the E2E suite. For the frontend's own JS/Svelte code, see
[JS Coverage Collection](js-collection.md).

The backend under Playwright runs as `coverage run -m uvicorn`. It writes its `.coverage.<pid>` data only when it
receives SIGTERM (not SIGKILL) and has time to flush. Four elements make that happen:

1. **`gracefulShutdown`** in `frontend/playwright.config.ts` — sends SIGTERM instead of SIGKILL.
2. **`exec`** in the `webServer` shell command — the shell replaces itself with `dev.py`.
3. **`os.execvpe()`** in `dev.py` — replaces itself with `pipenv run coverage run`, and pipenv replaces itself in turn.
4. **`sigterm = true`** in `.coveragerc` — coverage catches SIGTERM and writes its data.

```mermaid
graph LR
    PW["Playwright<br/><small>gracefulShutdown<br/>sends SIGTERM</small>"]
    SH["/bin/sh<br/><small>exec (level 1)</small>"]
    DP["dev.py<br/><small>os.execvpe (level 2)</small>"]
    PP["pipenv<br/><small>os.execvpe (level 3)</small>"]
    CR["coverage run<br/><small>-m uvicorn</small>"]

    PW -->|SIGTERM| SH
    SH -->|"replaces itself"| DP
    DP -->|"replaces itself"| PP
    PP -->|"replaces itself"| CR

    style CR fill:#4caf50,color:#ffffff
```

All four steps share the **same PID**. When Playwright sends SIGTERM, it reaches `coverage run` directly, which writes
its data before the process exits.

!!! danger "Without `gracefulShutdown`"

    By default, Playwright sends **SIGKILL** to terminate the `webServer`. SIGKILL cannot be caught: the process dies
    at once and no coverage data is ever written. This is the most common cause of a missing `htmlcov-backend-e2e/`.

!!! warning "Without `exec` at any level"

    If any level uses `subprocess.run()` instead of exec, SIGTERM only reaches the parent process. The child
    (`coverage run`) becomes an **orphan** and no coverage data is written.

### ⏱️ The grace window

Playwright falls back to **SIGKILL** once `gracefulShutdown.timeout` expires, and flushing the data file takes real
time. When the window is too short, the run loses **all** backend coverage and reports only a terse
`No .coverage.* files found!` at the end, which looks like a configuration problem rather than a race.

| | `webServer` (`frontend/playwright.config.ts`) | Shared backend (`scripts/test_runner/_server.py`) |
|---|---|---|
| Under backend coverage (`COVERAGE_BACKEND` set) | 30 s | 30 s (`SHUTDOWN_GRACE_COVERAGE`) |
| Otherwise | 10 s | 10 s (`SHUTDOWN_GRACE_PLAIN`) |

The server has its own shutdown budget (`LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, 8 s by default); the window gives it
that plus a margin. So outside coverage, the runner's `Shared backend ignored SIGTERM` warning means the server broke
its own budget.

### 👥 Several uvicorn workers

`uvicorn --workers N` forks its workers. `.coveragerc` declares `concurrency = multiprocessing,thread,gevent`, so a
running tracer follows those forked children; `dev.py` also passes the same `--concurrency` on the `coverage run`
command line when it starts more than one worker.

---

## 🧬 Spawned children {: #how-python-coverage-reaches-spawned-children }

`concurrency = multiprocessing` follows **forked** children only. A **spawned** child starts a fresh interpreter that
inherits the environment but no tracer: `backend/app/services/risk/quant/spawn_worker.py` is one. Without help, the
quant workers would measure 0 % while running.

The runner wires coverage.py's documented subprocess recipe:

1. `backend/test_scripts/_coverage_sitecustomize/sitecustomize.py` calls `coverage.process_startup()` at interpreter
   startup.
2. Whenever a run collects coverage, `apply_subprocess_coverage_env()` (`scripts/test_runner/_common.py`) sets
   `COVERAGE_PROCESS_START=<repo>/.coveragerc` and **prepends** that directory to `PYTHONPATH` on every child it
   spawns: pytest workers, the shared backend, Playwright and its `webServer`.
3. Python's `site` module then imports the sitecustomize in *every* interpreter of the process tree. Each child reads
   the repo `.coveragerc` (`parallel = true`), starts its own tracer, and writes `.coverage.<host>.<pid>.<rand>` next
   to its parent's data file, where the combine steps pick it up.

```mermaid
flowchart LR
    R["test runner"] -->|"COVERAGE_PROCESS_START<br/>PYTHONPATH"| C["child interpreter"]
    C -->|"site imports"| SC["sitecustomize.py"]
    SC -->|"process_startup()"| T["own tracer"]
    T --> D[".coverage.host.pid.rand"]
```

### 🔩 Three load-bearing details

- **The guard is the feature.** Outside a coverage run `COVERAGE_PROCESS_START` is unset and the module does
  nothing: production interpreters pay nothing. When the variable *is* set, a failure to start coverage must crash
  the spawn bootstrap (a test failure) instead of silently dropping data.
- **It coexists with coverage's own hook.** `coverage.process_startup()` is idempotent, so the `a1_coverage.pth` that
  coverage 7.14 installs in the virtualenv does no harm.
- **Not every interpreter has coverage installed.** Along the spawn/exec chain some interpreters never run measured
  code, such as the Homebrew Python hosting the `pipenv` launcher. A `ModuleNotFoundError` on `import coverage` is
  tolerated for exactly those.

!!! warning "Do not remove the chain-exec block of the sitecustomize"

    Python imports only **one** `sitecustomize` — the first found — so prepending ours **shadows** the interpreter's
    own. Homebrew Python ships one that rewrites `sys.prefix` to the opt prefix and exposes its `site-packages`;
    shadowed, it leaves `pipenv` unimportable, and every `pipenv run …` child of the server and test flow dies at
    import. So the file finds and `exec`s the next sitecustomize down `sys.path`. The full analysis is in the devWiki,
    `LibreFolio_devWiki/wiki/problems/sitecustomize-shadows-homebrew-python.md`.

---

## 🔗 Related

- 🐍 **[Python Coverage Data](python-data.md)** — where those data files end up
- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
- 🛠️ **[Developer Workflow & Tools](../../dev_workflow.md)** — signals and exit codes of `dev.py`
