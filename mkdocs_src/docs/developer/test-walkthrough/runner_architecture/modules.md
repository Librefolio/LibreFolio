# 📂 Module Map

Every file of `scripts/test_runner/`, in one line each. The pages linked in the last column explain how the pieces
work together.

---

## 🧠 Core

| File | Purpose | More |
|---|---|---|
| `__init__.py` | Puts the project root first on `sys.path`, makes it the working directory, and re-exports `main`, `register_subparser` (which `dev.py` uses to add `./dev.py test`), `_ensure_test_users` and `TEST_REGISTRY`. | — |
| `__main__.py` | Lets the package run as `python -m scripts.test_runner [category] [action]`: calls `main()` and exits with code 130 on Ctrl-C. | — |
| `_cli.py` | The argparse command tree (`./dev.py test [category] [action]`), `--list`, the order of the passes, and the dispatch to the matched action. | [Overview](index.md) |
| `_registry.py` | Calls the registry hook of every category module to assemble `TEST_REGISTRY`. | [Registry](registry.md) |
| `_common.py` | Shared helpers and run-wide state: `run_command` (launches one unit; for pytest it adds the coverage flags, swaps the coverage database in and out, and points the child at the test database), `_run_test_suite` (the serial loop of a suite, with the run-cache bookkeeping), `tee_output` (behind `--log-file` and the per-unit logs), and the registry helpers `make_category`, `add_test`, `run_category_setup`, `ensure_category_setup`. | [Registry](registry.md) |
| `_suites.py` | Runs whole suites (`all`, `all-backend`, `all-frontend`) and cleans the coverage folders. | — |
| `_run_cache.py` | The run cache behind `--resume`, `--fresh-run` and `--run-status` (`.run_cache.json`: per suite, the tests passed and the last failure), and the campaign timing printed at the end of a run (`.campaign.json`). Both files sit next to the module and are gitignored. | [Consolidated passes](consolidation.md#resuming-a-consolidated-pass) |
| `_archive.py` | Archives test artefacts (the previous `--log-dir` logs, coverage databases before they are replaced or cleaned, the test-DB snapshot taken at the end of a run with a log directory) as `<target>/00_archive/<label>_<YYYYMMDD_HHMMSS>.tar.xz`, with the standard library only, falling back to `.tar.bz2`, `.tar.gz`, then plain `.tar`. It also names the per-unit logs, `<category>__<unit>.log`. | — |

---

## ⚙️ Planning and running

| File | Purpose | More |
|---|---|---|
| `_inventory.py` | Derives the test units from the registry without running them, classifies each by isolation class, and answers the reachability questions of `check-orphans`. | [Inventory](inventory.md) |
| `_scheduler.py` | Turns the inventory plus `--workers N` into an execution plan, balanced longest-processing-time first on measured per-unit durations. | [Scheduler](scheduler-executor.md) |
| `_executor.py` | Runs the plan's groups as concurrent pytest processes, gives each worker its own coverage file, and combines the worker coverage afterwards. | [Executor](scheduler-executor.md#the-executor) |
| `_consolidate.py` | Groups a frontend category's units into one Vitest invocation and one Playwright invocation per project selection, then reads the JSON reports back into a per-spec verdict. | [Consolidated passes](consolidation.md) |
| `_consolidate_backend.py` | The backend counterpart: one pytest invocation per category (`services`, `utils`, `schemas`, `api`, `e2e`, in that order; `db` and `external` keep one per action), with the JUnit report read back into a per-file verdict. | [Consolidated passes](consolidation.md#the-backend-pass) |
| `_server.py` | `SharedTestServer`: one test backend for the whole run, its build step, its log, its shutdown, and `database_file_owned_exclusively()`. | [Shared test backend](shared-backend.md) |
| `_coverage.py` | Python coverage: the swap, the combine of worker and server parts, the HTML reports (`htmlcov-backend/`, `htmlcov-backend-e2e/`, `htmlcov/`); the JS pipeline (`frontend/coverage-js/`); `coverage show`, which opens a report in the browser. | [Coverage swap](coverage-swap.md) |

---

## 🗂️ Categories

| File | Purpose |
|---|---|
| `_backend_*.py` | One module per backend category; `_backend_api.py` registers both `api` and `e2e`. The actions launch pytest, except `db create` and `db populate`, which build and fill the test database. |
| `_frontend_*.py` | One module per frontend category (`utility`, `broker`, `user`, `fx`, `asset`, `transaction`, `portfolio`, `ai_export`, `designer_lab`): its Playwright specs and Vitest files. `_frontend_common.py` matches the pattern but is not a category. |
| `_frontend_common.py` | Shared frontend helpers: the frontend build check, the test-DB population and E2E user creation (each done once per setup scope), the Playwright launcher, and the `--list` output of every category. |

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview and the order of the passes
