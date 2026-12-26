# 🧮 Scheduler, Executor and `--workers`

`--workers N` runs the isolation-safe backend units in N processes before the serial pass. The scheduler
(`_scheduler.py`) decides what runs with what; the executor (`_executor.py`) runs it. On a frontend category the
same flag sets Playwright's browser workers.

---

## 🚀 Use `--workers`

The flag belongs to `./dev.py test`, so it goes **before** the category:

```bash
./dev.py test --workers 4 services all
./dev.py test --workers auto --coverage py all-backend
```

- `--workers 1` (the default) is the serial path: the plan has one group and nothing runs in parallel.
- `--workers N` runs the units whose class allows it in parallel and leaves the rest serial: a WRITE-GLOBAL unit
  stays serial even at `--workers 8`.
- `--workers auto` resolves to half the cores (`resolve_workers()`): a development machine is not dedicated to
  tests, and timing-sensitive tests degrade under load.

The parallel pass runs only for a whole backend category (`<category> all`) or a whole suite (`all`,
`all-backend`). Naming one action, or filtering by test name (pytest `-k`), keeps the serial path. The check is
`_parallel_prepass_applies()`, the same scope rule as the consolidated passes (`_backend_consolidation_scope()`).

On `all` and `all-backend` the pass walks the categories one by one (`services`, `utils`, `schemas`, `api`, `e2e`),
each after its own setup: the suite changes the database on purpose between categories, so no single moment suits
them all.

---

## 🗓️ The scheduler

`plan()` turns the inventory plus `--workers N` into groups. It decides from the isolation class alone, never from a
test name or a directory shape. Which classes qualify is decided by the caller: PURE always, READ and WRITE-SCOPED
too on a backend category with the shared backend up (see [the four classes](inventory.md#the-four-classes)).

**More groups than workers.** A pytest process keeps what its tests loaded until it ends: under coverage a third of the
services held 0.9 GB. So `group_count()` cuts a large category into up to four groups per worker, never below about
twenty units each, and a worker that is free takes the next one.

**Balancing is longest-processing-time first**: the longest unit goes to the currently shortest group. Round-robin
was measured losing about half the gain, because the run is only as fast as its slowest group (32 s for one group,
84 s for another).

Durations come from the workers' JUnit reports (`read_unit_durations()`) and are kept in
`.coverage_data/unit_durations.json`. A unit never measured is assumed to cost the median, so the first run does not
pile every unknown into one group.

!!! info "An action is lifted out of the serial pass only as a whole"

    An action counts as covered only when **every** path it launches runs in the parallel pass: a mixed action
    would otherwise lose its WRITE-GLOBAL half in silence. A path that an action left serial also runs is kept out
    of the parallel pass, or it would run twice (aggregate actions overlap the individual ones). `plan()` applies
    both rules until they agree.

---

## ⚙️ The executor {: #the-executor }

`run_groups()` starts each group as one pytest process, N at a time, with an environment of its own
(`_worker_env()`):

| Resource | Serial path | Per group |
|---|---|---|
| `COVERAGE_FILE` | `.coverage`, swapped in and out of `.coverage_data/<source>` | `.coverage_data/parts/run-<YYYYMMDD-HHMMSS>-<pid>/.coverage.p<pass>.wN` |
| `DATABASE_URL` | the lane's test database | the same test database, shared |
| JUnit report | — | `.coverage_data/parts/junit.wN.xml` |

So the only resource of its own is the coverage file. Groups that share the database are safe because the plan
puts together only units whose class allows it. After the pass, `combine_coverage()` folds the groups' files into
the accumulated database ([Coverage swap and worker parts](coverage-swap.md)).

Workers run with `-p no:cacheprovider` and without `--cov-report`: a shared `.pytest_cache` and a shared
`htmlcov-backend/` would be written by every worker at once. With `--log-dir`, each group's captured output goes
to its own log file, `backend-parallel__group<N>.log`.

---

## 🚦 On failure

By default every unit runs and every failure is reported, across the parallel pass, the consolidated passes **and**
the serial suite. Reds arrive in clusters: nine failures in one worker are usually nine symptoms of one cause, a
list you cannot see if the run stops at the first.

`--fail-fast` stops handing out work: no pass starts after a failed one, and the serial pass stops at the failing
action. Workers already running are still left to finish. Killing a worker mid-flight would discard its coverage,
and coverage that disappears without a red is the most expensive defect this project has met.

A unit that failed in the parallel pass is named from the JUnit reports (`read_failed_units()`), so its category
turns red even though the serial pass skips it. A group that dies without a report fails every action it covered.

**A group the system killed runs once more.** Exit by SIGKILL means the machine ran out of memory, not that a test
failed: the run says so in yellow and repeats that group, whole. Killed twice, it is red. A red group never runs again.

!!! note "Compare coverage per file, not on the total"

    A tool that can lose data in silence is checked by comparing the coverage of the serial and the parallel run
    **file by file**. The total has a noise floor of a few statements: the modules that talk to the live internet
    (the asset pricing service in `backend/app/services/assets/`, `asset_source_providers/borsa_italiana/plugin.py`)
    take a different branch depending on what the site returns that day. On the total that noise looks like a real
    loss; per file it is attributable at once.

---

## 🎭 `--workers` on a frontend category {: #-workers-reaches-playwright-too }

The frontend has **two** worker counts, both derived from the same flag:

```text
./dev.py test front-transaction --workers 4
        │
        ├─ shared_backend_for → SharedTestServer: max(1, ⌈4 / 2⌉) = 2      (uvicorn processes)
        │                         └─ playwright.config.ts reuses it instead of starting its own
        │
        └─ _apply_parallel  → _common._E2E_WORKERS = 4
                                └─ apply_e2e_workers: min(4, max(1, ⌊logical cores / 2⌋)) → E2E_WORKERS
                                     └─ playwright.config.ts: workers: E2E_WORKERS   (browser contexts)
```

**Browser workers.** `apply_e2e_workers()`, which both Playwright launches call (per unit and consolidated), caps
them at half the logical cores, never below one. It exports `E2E_WORKERS` only when the result is above 1 and the
variable is not already set; otherwise `playwright.config.ts` uses the environment's value, or 1.

**Uvicorn workers.** The shared backend is sized from `--workers` itself, before that cap: one uvicorn worker per
two clients, rounded up (`server_workers_for()`, `CLIENTS_PER_SERVER_WORKER = 2` in `_server.py`). API and E2E
workers hit the backend hard; a suite that never makes the backend queue is not testing concurrency.

!!! example "Eight workers on ten logical cores"

    `--workers 8` gives min(8, 10 / 2) = **5** browser workers against ⌈8 / 2⌉ = **4** uvicorn workers.

When Playwright starts a backend itself (with `--no-shared-server`, for the gallery, or with `npx playwright test`
by hand), `playwright.config.ts` sizes it from the browser count: `SERVER_WORKERS = max(1, ⌈E2E_WORKERS / 2⌉)`,
unless `LIBREFOLIO_SERVER_WORKERS` or, failing that, `GALLERY_SERVER_WORKERS` sets it. The gallery uses one per four
(`CLIENTS_PER_SERVER_WORKER_GALLERY`): its browser workers spend most of their time rendering.

!!! warning "`E2E_WORKERS` in your shell wins, uncapped"

    The runner never overwrites a value you chose: with `E2E_WORKERS` set, `--workers` does not change the browser
    count. The shared backend is still sized from `--workers`. Use the flag; set the variable only for a probe.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 🧭 **[Inventory and isolation classes](inventory.md)** — the classes the plan reads
- 🖥️ **[Shared test backend](shared-backend.md)** — the server the workers talk to
- 📊 **[Coverage swap and worker parts](coverage-swap.md)** — how worker coverage is combined
- 🚦 **[Run Options](../running.md)** — every flag of `./dev.py test`
