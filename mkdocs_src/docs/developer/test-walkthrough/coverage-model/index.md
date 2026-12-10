# 📊 Coverage Model

LibreFolio measures coverage on **two independent axes**. Keeping them apart is the most important thing to
understand about the reports.

| Axis | Question it answers | Values |
|------|--------------------|--------|
| **Language** | *Which code is being measured?* | `py` (Python backend) · `js` (JS/Svelte frontend) |
| **Suite** | *Which tests are driving it?* | backend pytest · Playwright E2E · Vitest unit |

The two axes are orthogonal. A Playwright E2E run drives **both** languages at once: it exercises the frontend in the
browser *and* the backend through HTTP.

```mermaid
graph LR
    BE["pytest<br/><small>backend suites</small>"]
    E2E["Playwright<br/><small>E2E suites</small>"]
    UNIT["Vitest<br/><small>unit suites</small>"]

    PY[("Python<br/>coverage")]
    JS[("JS / Svelte<br/>coverage")]

    BE --> PY
    E2E --> PY
    E2E --> JS
    UNIT --> JS

    style PY fill:#3776ab,color:#ffffff
    style JS fill:#f0db4f,color:#1b1b1b
```

| Page | What it covers |
|------|----------------|
| 🐍 [Python Coverage Data](python-data.md) | `.coverage_data/`, the swap that keeps backend and E2E data apart, incremental runs, archives |
| 🧬 [Python Coverage in Child Processes](python-processes.md) | The E2E server's signal chain, and spawned interpreters |
| 🧪 [JS Coverage Collection](js-collection.md) | istanbul at both levels, the instrumented build, the report script |
| 🎭 [The Playwright Coverage Fixture](playwright-fixture.md) | How each worker reads and sums `window.__coverage__` |
| 🧾 [The Quotable Run](quotable-run.md) | `--quotable`, the pieces check, `coverage-summary.json`, durations |
| 📖 [Reading the Reports](reading.md) | What the numbers mean, and `coverage-report` to find untested code |

---

## 📁 The six reports

| Report | Language | Driven by | Opened with |
|--------|----------|-----------|-------------|
| `htmlcov-backend/` | Python | backend pytest | `./dev.py test coverage show backend` |
| `htmlcov-backend-e2e/` | Python | Playwright E2E | `./dev.py test coverage show frontend` |
| `htmlcov/` | Python | both, merged | `./dev.py test coverage show combined` |
| `frontend/coverage-js/unit-combined/` | JS/Svelte | Vitest | `./dev.py test coverage show js-unit` |
| `frontend/coverage-js/e2e/` | JS/Svelte | Playwright E2E | `./dev.py test coverage show js-e2e` |
| `frontend/coverage-js/combined/` | JS/Svelte | both, merged | `./dev.py test coverage show js` |

`htmlcov-backend-e2e/` measures **Python**, driven by the frontend's E2E suite; its HTML title says so («Frontend E2E →
Backend Coverage»). The frontend's own code is measured under `frontend/coverage-js/`.

---

## 🏁 The `--coverage` flag

Run these from the checkout root:

```bash
./dev.py test --coverage all all            # both languages, the whole suite
./dev.py test --coverage py all             # Python only, the whole suite
./dev.py test --coverage js front-asset all # JS only, one frontend category
./dev.py test --coverage api all            # no language given: all
```

- **The language is optional.** When the word after `--coverage` is not `py`, `js` or `all`, the language is `all`
  and that word is the category (`normalize_coverage_argv()` in `scripts/test_runner/_cli.py`).
- **Write the language before the suite `all`.** `all` is both a language and a suite, so `./dev.py test --coverage
  all` reads `all` as the language, is left without a category and stops with *test category required*.

### 🎯 `all` means "everything measurable *in that suite*"

| Suite | What `all` collects |
|-------|--------------------|
| backend (`external`, `db`, `services`, `utils`, `schemas`, `api`, `e2e`, `all-backend`) | Python only |
| frontend (`front-*`, `all-frontend`) and `all` | Python **+** JS |

Asking explicitly for a language a suite cannot produce is an error, not an empty report: `--coverage js` on a backend
category stops the run (`_apply_coverage_mode()` in `scripts/test_runner/_cli.py`).

!!! warning "`./dev.py server --coverage` stays boolean"

    A server process can only measure Python. The argv normaliser that makes `--coverage api all` work is scoped to
    the `test` sub-command, so it cannot change the Playwright `webServer` command line.

---

## 🗂️ Files on disk

```text
LibreFolio/
├── .coveragerc                 # Coverage configuration (parallel, branch, sigterm)
├── .coverage                   # Working copy, swapped in and out by scripts/test_runner/
├── .coverage_data/
│   ├── backend                 # Accumulated Python coverage of backend tests
│   ├── frontend                # Python coverage of the E2E server
│   ├── parts/server/           # Data files the test backends write, combined at the end of a run
│   ├── coverage-summary.json   # The numbers of the last coverage run
│   ├── durations.json          # The times of the last run
│   └── 00_archive/             # Earlier databases, compressed
├── htmlcov-backend/            # HTML report: Python, driven by backend tests
├── htmlcov-backend-e2e/        # HTML report: Python, driven by frontend E2E
├── htmlcov/                    # HTML report: Python, combined
└── frontend/coverage-js/       # JS/Svelte data and reports (unit, e2e, combined)
```

How the Python files move during a run: [Python Coverage Data](python-data.md). The JS directory:
[JS Coverage Collection](js-collection.md).

---

## 🧹 Clean the data

Run these from the checkout root:

```bash
./dev.py test --coverage --cov-clean-backend --cov-clean-backend-e2e all  # Python: both databases and their HTML
./dev.py test --quotable all                                              # the three cleanings, and a fresh campaign
```

JS coverage is wiped by every run that collects it; `--cov-clean-js` cleans it outside a run. The cleaning flags:
[Run Options → Coverage flags](../running.md#coverage-flags).

---

## 🔗 Related

- 🧪 **[Test Walkthrough](../index.md)** — categories and the main commands
- 🚦 **[Run Options](../running.md)** — every flag of `./dev.py test`
- 🏗️ **[Test Runner Architecture](../runner_architecture/index.md)** — how the runner is built
