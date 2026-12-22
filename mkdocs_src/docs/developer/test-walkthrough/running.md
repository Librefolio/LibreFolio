# 🚦 Run Options

Every flag of `./dev.py test`, grouped by what it changes: what runs, how it is reported, how it is spread over
processes, what it measures and where it resumes.

!!! note "Where the flags go"

    They belong to `./dev.py test`, so they come **before** the category:
    `./dev.py test --workers 4 --coverage py services all`. Only `--list`, the provider filters and the frontend
    flags go after the category.

---

## 🎯 Choose what runs {: #choose-what-runs }

The action is required, `--list` included: `all` runs or lists the whole category, an action name narrows it to that
action.

Run these from the checkout root:

```bash
./dev.py test api auth                      # one action: backend/test_scripts/test_api/test_auth_api.py
./dev.py test api auth test_register_success # only the tests whose name matches (pytest -k)
./dev.py test api all --list                # list, without running
```

- **Test names** go only to the actions that take them, which `./dev.py test <category> --help` marks `[TEST_NAME]`.
- **Actions that take none** — `all`, `db create`, `db populate` and most Vitest unit actions (such as
  `front-fx fx-unit`). A name after one of them stops the command with exit code 2 before it does anything, even with
  `--list`. After `all`, name the action instead (`./dev.py test services <action> test_foo`).
- **`--list` on a backend category** runs `pytest --collect-only` and prints the test names grouped by file and class.
  An action name narrows it to the first test file the action runs.
- **`--list` on a frontend category** prints the `test.describe()` and `test()` titles of the category's Playwright
  spec files. Vitest files are not listed.

---

## 📢 Output and logs

| Flag | What it does |
|------|-------------|
| `-q` / `--quiet` | Suppress the detailed test output. Without it, the output is verbose |
| `--log-file PATH` | Tee the full run output (build, pytest and Playwright output included) to `PATH` while still printing it. An existing file is overwritten |
| `--log-dir PATH` | One log file per test unit, plus `shared-backend.log`, the shared test backend's output for the whole run. Defaults to `.testLog`; `--log-dir ""` turns it off |

- **Earlier logs** are moved into `<log dir>/00_archive/<timestamp>.tar.xz` when a run starts, not deleted.
- **A failed start.** When a shared backend fails to start, the runner prints the last 30 lines that start wrote to
  `shared-backend.log`.

---

## ⚡ Parallelism and grouping

| Flag | What it does |
|------|-------------|
| `--workers N\|auto` | Run isolation-safe backend units in parallel. The same number sets the Playwright workers, capped at half the logical cores. Default `1`, the serial path; `auto` is half the cores |
| `--fail-fast` | Stop handing out work after the first red. The default runs everything and reports every failure |
| `--no-consolidate` | Keep one invocation per action, instead of one grouped run per category |
| `--no-shared-server` | Do not start the one test backend the run shares: each pytest process and each Playwright run that needs a server starts its own. Slower — an escape hatch |
| `--assume-scoped` | Experiment for the `--workers` parallel pass of backend categories: every pytest unit counts as parallel-safe, whatever isolation class the catalogue gives it, except the units with a written `exclusive_because`. The reds are the work list, not a regression |

- **`--workers` works on a whole category or suite only.** Naming one action, or filtering by test name, keeps the
  units serial.
- **What a grouped run is.** By default a whole category or suite runs as one pytest invocation per backend category
  (`db` and `external` keep one per action). Per frontend category it runs one Vitest run plus one Playwright run per
  project selection (desktop only, or desktop and mobile), with or without JS coverage.
- **`--no-shared-server` and `--workers`.** Without the shared server, the parallel pass keeps only the units that
  touch neither database nor server.
- **`--assume-scoped` has no effect** at one worker or with `--no-shared-server`.

---

## 📊 Coverage flags {: #coverage-flags }

| Flag | What it does |
|------|-------------|
| `--coverage [py\|js\|all]` | Run with code coverage. The language is optional and defaults to `all` |
| `--cov-clean-backend` | With `--coverage`: clean Python coverage from backend tests (`htmlcov-backend/` + `.coverage_data/backend`) |
| `--cov-clean-backend-e2e` | With `--coverage`: clean Python coverage collected during E2E runs (`htmlcov-backend-e2e/` + `.coverage_data/frontend`). `--cov-clean-frontend` is an alias |
| `--cov-clean-js` | Clean JS/Svelte coverage (`frontend/coverage-js/`), with or without `--coverage` |
| `--quotable` | The run to quote, whole: `--fresh-run --coverage all` and the three cleanings. Needs the category `all` written (`./dev.py test --quotable all`) |

`--coverage` picks **which language** is measured; the suite you run picks **which tests drive it**. What each
report holds, how `--coverage all all` is read and what `--quotable` refuses: [Coverage Model](coverage-model/index.md).

??? info "`--cov-clean-frontend` cleans Python, not JavaScript"

    The alias cleans the **Python** coverage collected while Playwright drives the backend. JS coverage needs no
    cleaning flag in a run: a run that collects it wipes `frontend/coverage-js/` first, so `--cov-clean-js` only cleans
    it outside a run.

---

## 💾 Run cache and timing campaign

| Flag | What it does |
|------|-------------|
| `--resume` | Continue from the last failure: skip the tests the run cache records as passed and run the rest |
| `--fresh-run` | Delete the run cache before starting, and open a new timing campaign. Without a category it only deletes the cache |
| `--run-status` | Print the run cache (per suite, the tests passed and where the last run stopped) and exit without running anything |

- **The run cache.** The serial suites and the grouped runs record their outcomes in
  `scripts/test_runner/.run_cache.json` (gitignored): per suite, the tests that passed and the last one that failed.
- **When an entry goes.** A serial suite that passes in full drops its own entry. The grouped runs keep theirs
  (`consolidated:<category>`) until the next `--fresh-run`.
- **The parallel pass** of `--workers` neither reads nor writes the cache, so a `--resume` runs its units again.
- **The campaign.** `scripts/test_runner/.campaign.json` (gitignored) times the run a `--fresh-run` opens and every
  run after it.
- **The Timing section.** Each run of a category or suite ends with this invocation's duration and the wall-clock time
  since the campaign opened, the gaps where fixes were written included. Once the campaign holds several invocations,
  it adds their count and summed machine time.

---

## 🛣️ Lane flags

| Flag | What it does |
|------|-------------|
| `--test-port PORT` / `--port PORT` | Port of this run's test backend. Defaults to `TEST_PORT`, then `6041` |
| `--data-dir PATH` | Test data root of this run. Defaults to `LIBREFOLIO_TEST_DATA_DIR`, then `backend/data/test` |
| `--lane-setting NAME=VALUE` | A setting of this run's instance, repeatable: only `LIBREFOLIO_PROFILE`, `LIBREFOLIO_FRAME_PROTECTION`, `LIBREFOLIO_FRAME_ANCESTORS` and `LIBREFOLIO_CSP_REPORT_ONLY`. None by default |

How lanes are kept apart and how a lane setting travels: [Runtime Lanes](lanes.md).

---

## 🔍 Provider filter flags (external, all, all-backend)

| Flag | What it does |
|------|-------------|
| `--providers CODE [CODE ...]` | Only test these provider(s) |
| `--exclude-providers CODE [CODE ...]` | Exclude these provider(s) from testing |

Run these from the checkout root:

```bash
# Skip yfinance when Yahoo Finance is down
./dev.py test external asset-providers --exclude-providers yfinance

# The same flags work with all and all-backend
./dev.py test all --exclude-providers yfinance
./dev.py test all-backend --providers ECB justetf
```

!!! tip "See available provider codes"

    Run `./dev.py test external -h` to see all available provider codes (Asset, FX, BRIM), discovered from the
    source tree.

---

## 🖥️ Frontend flags

Frontend categories also take `--headed`, `--debug` and `--ui`, after the category. See the
[Frontend Tests Overview](front-overview.md) for details.

---

## 🔗 Related

- 🧪 **[Test Walkthrough](index.md)** — categories and the main commands
- 🛣️ **[Runtime Lanes](lanes.md)** — port, data directory and lane settings
- 📊 **[Coverage Model](coverage-model/index.md)** — the reports and how they are built
- 🏗️ **[Test Runner Architecture](runner_architecture/index.md)** — how the runner is built
