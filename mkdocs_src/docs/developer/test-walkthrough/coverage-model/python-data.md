# 🐍 Python Coverage Data

Python coverage is kept in coverage.py SQLite databases under `.coverage_data/`, one for the backend tests and one
for the E2E server, and turned into three HTML reports at the end of a run. This page says which file holds what,
how the runner keeps the two apart, and how to add to them run after run.

---

## 🗂️ Which file holds what

| File | Updated by | Contains |
|------|-----------|----------|
| `.coverage` | pytest-cov (working copy) | Temporary — swapped in before pytest, swapped out after |
| `.coverage_data/backend` | `run_command()` after pytest, `_finalize_coverage()` at the end | Accumulated backend-test coverage, growing with each backend run |
| `.coverage_data/frontend` | `_finalize_coverage()` | Coverage of the server Playwright drives |
| `.coverage_data/parts/server/` | Each test backend under coverage | Its data files, until the end of the run combines them |
| `htmlcov-backend/` | `_finalize_coverage()` | HTML report from `.coverage_data/backend` |
| `htmlcov-backend-e2e/` | `_finalize_coverage()` | HTML report from `.coverage_data/frontend` |
| `htmlcov/` | `_finalize_coverage()` | HTML report from backend + frontend merged |

`run_command()` is in `scripts/test_runner/_common.py`, `_finalize_coverage()` in `scripts/test_runner/_coverage.py`.

---

## 🔀 Keeping backend and E2E data apart

`.coveragerc` sets `parallel = true`, which the server and every child process need to write their own data file.
With it, `coverage combine` picks up **every** `.coverage.*` file in the directory and deletes it. So the runner keeps
its databases in a subfolder and swaps them in and out around each pytest run:

```mermaid
flowchart TD
    A[".coverage_data/backend"] -->|"copy, before pytest"| B[".coverage"]
    B -->|"pytest-cov --cov-append"| B
    B -->|"copy, after pytest"| A
    S["test backends"] -->|"data files"| P[".coverage_data/parts/server/"]
    P -->|"end of run: backend category"| A
    P -->|"end of run: frontend or all"| F[".coverage_data/frontend"]
    A --> H1["htmlcov-backend/"]
    F --> H2["htmlcov-backend-e2e/"]
    A --> H3["htmlcov/"]
    F --> H3
```

- **Before pytest** (`run_command()`): `.coverage_data/backend` is copied to `.coverage`.
- **During pytest**: pytest-cov runs with `--cov-append` and appends to `.coverage`.
- **After pytest**: `.coverage` is copied back to `.coverage_data/backend`.
- **The test backends** — the runner's shared backend and Playwright's own `webServer` — write their data files into
  `.coverage_data/parts/server/` (`apply_server_coverage_env()` in `scripts/test_runner/_common.py`). There they are
  out of reach of pytest-cov, whose session-end combine takes every `.coverage.*` beside its `.coverage`.
- **At the end** (`_finalize_coverage()`): after a backend category (the shared backend of `api` and `e2e`), the
  server's parts are folded into `.coverage_data/backend`. After a frontend category or `all`, they become
  `.coverage_data/frontend`. Then the HTML reports are written.

!!! tip "Why `.coverage_data/` instead of `.coverage.backend`?"

    With `parallel = true`, `coverage combine` picks up **all** files matching `.coverage.*` in the current
    directory. A file named `.coverage.backend` would be consumed and deleted. Files in a subdirectory are safe.

---

## ➕ Incremental runs

After a full run, run single actions: their coverage **accumulates** in `.coverage_data/backend` through
`--cov-append`, and `htmlcov-backend/` is regenerated after each run.

Run these from the checkout root:

```bash
./dev.py test --coverage all all              # 1. a baseline, once
./dev.py test --coverage services fx-core     # 2. only the tests you wrote: added to the database
./dev.py test coverage show backend           # 3. the updated report
```

!!! example "Adding one action to a baseline"

    The baseline run leaves `.coverage_data/backend` with 10,000 of 20,000 lines covered (50 %). You write tests for a
    service and run its action alone with `--coverage`. Its 400 newly reached lines are appended: the report shows
    10,400 of 20,000 (52 %), without running the whole suite again.

---

## 📦 Archives

`.coverage_data/00_archive/` keeps earlier databases, compressed by `scripts/test_runner/_archive.py`. An archive is
named `<label>_<YYYYMMDD_HHMMSS>.tar.xz` (`.tar.bz2`, `.tar.gz` or plain `.tar` when the Python build lacks `lzma`).

| Label | When |
|-------|------|
| `backend`, `frontend` | The end of a coverage run, for the database it is about to overwrite |
| `backend_clean`, `frontend_clean` | `--cov-clean-backend` and `--cov-clean-backend-e2e`, for the database they remove |
| `backend_mode_change`, `frontend_mode_change`, `root_mode_change` | Before a coverage run, for a database (`root` is `.coverage`) that cannot be read or was recorded in the other mode — statement instead of branch, or the reverse |

---

## 🔗 Related

- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
- 🧬 **[Python Coverage in Child Processes](python-processes.md)** — how the server and spawned interpreters write their data
- 🧾 **[The Quotable Run](quotable-run.md)** — the check that every database is there
