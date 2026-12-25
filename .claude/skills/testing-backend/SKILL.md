---
name: testing-backend
description: "Use this skill when creating, modifying, or running backend Python tests with pytest, including API tests, service tests, provider tests, coverage analysis, and test database population."
---

# Backend Testing Reference

## Test Structure

```text
backend/test_scripts/
├── test_api/               # REST endpoints via httpx
│   ├── test_transactions_api.py   # TX CRUD, linked pairs, partner_broker_id
│   ├── test_broker_access_api.py  # Broker access/sharing, role hierarchy
│   ├── test_brokers_api.py        # Broker CRUD
│   └── ...
├── test_db/                # Database layer
├── test_services/          # Business logic
├── test_e2e/               # End-to-end backend flows
├── test_external/          # Provider + network tests
├── test_schemas/           # Pydantic validation
├── test_utilities/         # Utility functions
├── test_server_helper.py   # Auto-start server for API tests
└── test_utils.py           # Output formatting, helpers
```

## How to Run

> **Scope of a run (developer decisions, 11/11 and 02/12/2026, restated 16/12/2026).** A lane delivers light
> checkpoints: red-then-green on single files (one pytest file without the server, one Vitest file with
> `--maxWorkers=1`) and the light checks, outside any lock, while the 1-minute load is below 50. The coordinator's
> train runs everything wider (categories, API and E2E suites, `front check`, the gates, the gallery) on its own
> integration branch. The heavy lock (`~/.cache/librefolio-test-tmp/heavy.sh`, never a bare `flock`) is for trains,
> plus one server-backed red-then-green file, one spec being debugged (`--workers 1`), mockup photos, or a run the
> coordinator named; Vitest under it `--maxWorkers=4`, E2E and gallery `--workers 3` at most. Docs runs take their own
> lock through `~/.cache/librefolio-test-tmp/docs.sh`. Full rule: agent `coordinated-workstream`, «Your checkpoint is
> light».


```bash
# All backend tests
./dev.py test all-backend

# Single category
./dev.py test api all
./dev.py test db all
./dev.py test services all
./dev.py test external all    # needs network

# With coverage
./dev.py test --coverage api all

# Dedicated lane for a concurrent worktree (rules: skill devpy-server, «Independent worktree runtimes»)
./dev.py test --test-port 6151 --data-dir /tmp/librefolio-<lane> api all

# Filter external providers (useful when a service is down)
./dev.py test --exclude-providers yfinance external asset-providers 
./dev.py test --exclude-providers yfinance all 

# Single file (bypass dev.py)
pipenv run pytest backend/test_scripts/test_api/test_transactions_api.py -v

# Single test
pipenv run pytest backend/test_scripts/test_api/test_transactions_api.py::test_get_transactions_partner_broker_id -v
```

## API Test Architecture

API tests use `_TestingServerManager` from `test_server_helper.py`:

1. **Server as thread**: uvicorn runs in a thread within pytest process → enables `pytest-cov` coverage tracking
2. **Test port**: `TEST_PORT` (default 6041; set by `--test-port`)
3. **Isolated test DB**: `backend/data/test/sqlite/app.db` by default, or
   `<--data-dir>/sqlite/app.db`
4. **HTTP Client**: `httpx.AsyncClient`

Each active worktree needs its own port and data directory, and an app-managed worktree runs `dev.py` through the
shared venv: skill `devpy-server`, «Independent worktree runtimes». Inside one lane the tests still share the backend
and the database, so unique ids, cleanup and ownership rules stay.

### Pattern for an API test

```python
import httpx
import pytest
from backend.app.config import get_settings
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_utils import print_section, print_success, unique_id

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
TIMEOUT = 30

async def create_user_and_login(client: httpx.AsyncClient) -> None:
    import uuid, time
    username = f"test_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
    await client.post(f"{API_BASE}/auth/register",
        json={"username": username, "email": f"{username}@test.com", "password": "TestPass123!"},
        timeout=TIMEOUT)
    await client.post(f"{API_BASE}/auth/login",
        json={"username": username, "password": "TestPass123!"}, timeout=TIMEOUT)

@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager

@pytest.mark.asyncio
class TestFeatureX:
    async def test_create_something(self, test_server):
        print_section("Create Something")
        async with httpx.AsyncClient() as client:
            await create_user_and_login(client)
            resp = await client.post(f"{API_BASE}/something", json={...}, timeout=TIMEOUT)
            assert resp.status_code == 201
```

## Adding a backend test

Where a test goes and how it is registered: agent `test-author`, «Where a test goes», the one home of the procedure. In
short: a new function in a file already registered runs with that file; a new file gets its own `add_test(...)` in its
category's module (one file per action), then `./dev.py test check-orphans`. A file nobody registered never runs.

## Mock Data

`populate_mock_data.py` creates deterministic data:
- Users: `e2e_test_user` and `e2e_test_admin`
- Brokers: 6+ brokers with shared access (OWNER/EDITOR/VIEWER roles)
- Assets: AAPL (yfinance), iShares MSCI World (JustETF), BTP (CSS Scraper), Scheduled Investment
- FX Pairs: EUR/USD, GBP/EUR, USD/CHF with mock rates
- Transactions: 40+ transactions including 4 asymmetric access pairs (Asym-a through Asym-d)
- Hidden Admin Broker: admin-only broker for testing inaccessible partner scenarios

```bash
./dev.py db create-clean --test
./dev.py test db populate --force
./dev.py test db populate --force --clean --with-static --with-reports  # for gallery
```

## Coverage

```bash
./dev.py test --quotable all                   # the number to quote: clean, measure everything, check, summarise
./dev.py test --coverage api all               # a partial measure: fine for a look, never to quote
./dev.py test coverage show backend
./dev.py test coverage show combined
./dev.py test coverage-report --input <json>   # which functions are untested (ranks, does not quote)
```

### The quotable run and its summary

`--quotable` stands for `--fresh-run --coverage all` and the three `--cov-clean-*`; it needs the category `all`
written and refuses (exit 2, before anything starts) `--resume`, test names, `--fail-fast`, the provider filters,
another `--coverage`, `--list` and `--run-status`. Every coverage run, quotable or not:

- **checks its pieces**: what it launched under coverage (pytest and its database, the shared backend's parts,
  each vitest directory, each Playwright run) must be on disk at the end. A missing or empty piece is a red row of
  the table *piece · where · expected · found*, and the run exits 1 whatever its tests said;
- **writes `.coverage_data/coverage-summary.json`** (`lf-coverage-summary/1`): `quotable` with its `reasons`, the
  commit and the tree, and for each base — backend `pytest`, `server`, `combined`, `financial_math`; frontend
  `unit`, `e2e`, `combined` — `lines` and `branches` apart, `{covered, total, pct}`. Quote those, never
  coverage.py's `TOTAL` or `percent_covered`, which count lines and branches together;
- **writes `.coverage_data/durations.json`**: the seconds per category, spec, test, vitest file and pytest unit,
  named by the invocation's campaign record.

The numbers are a note, not a gate (D6): no threshold. Only an incomplete run is red. The backend HTML is written
once, by the finalizer; no pytest invocation writes a report. In a backend category the shared backend's parts are
folded into `.coverage_data/backend` by that run.

### `--coverage` takes an optional language

`--coverage [py|js|all]`, defaulting to `all` when omitted. Backend suites can only
ever produce Python coverage, so on them `all` and `py` are equivalent and
`--coverage js api all` is rejected with an explicit error rather than producing an
empty report.

Every form below stays valid — the suite name is never mistaken for a language:

```bash
./dev.py test --coverage api all       # language omitted → all → Python here
./dev.py test --coverage py api all    # explicit
```

The `frontend/coverage-js/` reports come from Playwright and vitest runs; see the
`testing-frontend` skill.

### ⚠️ A partial coverage measurement is worthless — and it lies LOW

Coverage accumulates in `.coverage_data/backend` via `--cov-append`. Running only the
*unit* categories reports code as uncovered when it is in fact covered by API or external
tests. Measured on this repo:

| Scope | Reported total | "Actionable" funcs |
|---|---:|---:|
| unit only (`services`+`schemas`+`utils`+`db`) | 75.65 % | 445 (6 406 stmt) |
| **complete** | **90.48 %** | **42 (155 stmt)** |

`api/` read 31.6 % vs the real 87.2 %; `brim_providers/` read 34.8 % vs the real 84.8 %.
Acting on the partial number would have sent weeks of work to the wrong place.

A comparable figure is **`./dev.py test --quotable all`**, nothing less: one run, everything, cleaned before.

Rules:

- **Always state which categories were run** alongside any coverage number. A figure
  without that declaration is not comparable to anything; the summary's `categories` and `quotable` say it.
- Do **not** wrap `api all` in a short `timeout` — it silently truncates the last groups
  and their code then reads as 0 %.
- `coverage-report` needs a JSON report of the database you mean: `pipenv run coverage json
  --data-file=.coverage_data/backend -o .coverage_data/cov_report.json`, then `--input .coverage_data/cov_report.json`.
  It ranks untested functions; it does not give the number to quote.
- The same command analyses the **frontend** with `--lang js`, reading the istanbul JSON the run wrote under
  `frontend/coverage-js/`.
- **Spawn children are covered only because the runner wires them.** Under
  `./dev.py test --coverage`, every spawned interpreter (pytest workers, shared
  backend, Playwright's webServer) gets `COVERAGE_PROCESS_START=<repo>/.coveragerc`
  plus `backend/test_scripts/_coverage_sitecustomize/` prepended to `PYTHONPATH`
  (`_common.apply_subprocess_coverage_env`), so the `multiprocessing` spawn children
  of `services/risk/quant/spawn_worker.py` start their own tracer. If
  `spawn_worker.py` ever reads 0 % again, that wiring regressed — check the env
  reaches the child before believing the number (and never treat those lines as
  dead code: cross-check with `./dev.py lint --dead-code`).

### Coverage as a dead-code cross-check

A symbol at 0 % **and** flagged by vulture is dead with near-certainty: static analysis
can miss dynamic dispatch, but coverage cannot miss code that actually ran. Use the two
together before proposing any removal. See
`../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/05_cleanAudit/12_test_coverage.md`.

- **Exclusion belongs in the report, not in reference collection.** Auditing a subset
  of the tree (e.g. signals+risk without `ai_export/`) is legitimate for *readability*;
  it is a methodology bug for *collection*. Any scanner (vulture, grep-for-callers,
  coverage cross-check) must run on the whole codebase first and filter findings
  afterwards — otherwise a symbol used only by the excluded area reads as dead. It
  happened twice with `resolve_ai_export_temporal_class` (`signals/base.py`,
  called only from `ai_export/components/technical_shared/indicator_tables.py`): both audits excluded
  ai_export up front and both reported the same false positive. Collect wide, report
  narrow.

## Provider Filtering (--providers / --exclude-providers)

```bash
./dev.py test external -h  # shows available provider codes
./dev.py test external asset-providers --exclude-providers yfinance
./dev.py test all --providers justetf ECB
```

## Conventions

- **Naming**: `test_*.py` for files, `test_*` for functions, `Test*` for classes
- **Isolation**: each test creates its own temporary user (`unique_id`)
- **No side effects**: tests must not depend on execution order
- **Whoever commits, cleans up**: see below — this is now enforced by consolidation, not by luck
- **Formatted output**: use `print_section()`, `print_success()`, `print_error()` from `test_utils.py`
- **Timeout**: `TIMEOUT = 30` seconds for API calls
- **Status codes**: check for both 200 and 201 on creation endpoints (`assert resp.status_code in (200, 201)`)

### ⚠️ Whoever commits, cleans up

Most `session` fixtures flush and roll back, so most tests are compliant for free. **The rule only
bites fixtures that deliberately call `commit()`** — and those must undo their writes after `yield`:

```python
@pytest_asyncio.fixture(scope="module")
async def fx_asset_ids():
    ...                          # writes and commits
    yield asset_id
    async with ... as session:   # and now puts it back
        await session.execute(delete(FxRate).where(...))
        await session.execute(delete(Asset).where(Asset.id == asset_id))
        await session.commit()
```

Why it matters now: the runner used to spend one process per action, so leftovers were invisible.
Under `--workers N` units share invocations, and committed rows become the **next** unit's input.
A committed `('2025-02-01','EUR','USD')` FX row made a test fail *in another file* with
`UNIQUE constraint failed` — the expensive kind of bug, because the failure names the victim rather
than the culprit.

## Test Runner Architecture (`scripts/test_runner/`)

`./dev.py test` runs a modular runner, `scripts/test_runner/`, described module by module in the developer guide:
`mkdocs_src/docs/developer/test-walkthrough/runner_architecture/` (`modules.md`, `registry.md`, `inventory.md`,
`scheduler-executor.md`). Its catalogue, `TEST_REGISTRY`, is the single source of truth: what is not registered does
not run, and `./dev.py test check-orphans` lists it.

### Running in parallel

`--workers` goes **before** the category, because it belongs to `test` and not to the action:

```bash
./dev.py test --workers 4 services all
./dev.py test --workers auto all-backend      # auto = cpu_count/2
```

On the shared machine a run that starts the server goes under `heavy.sh`: skill `testing-frontend`, «Shared machine».

`--workers N` never changes *which* tests run — verify that with the count, not with the colour.
See `test-walkthrough/runner_architecture/` (`inventory.md`, `scheduler-executor.md`) for the isolation classes and the scheduler.

What runs in parallel is what the catalogue **declares** safe: PURE always, plus every unit given a
`isolation=` (or a category `default_isolation=`). `api`, `services`, `utils` and `schemas` are all
declared `write-scoped` — each unit creates its own user and addresses its own rows by id — with two
exceptions that carry a written `exclusive_because`.

!!! warning "Do not promote a category by reading it — promote it by running it"
    `--assume-scoped` ignores the catalogue and runs everything concurrently. That is how you find
    out what the catalogue was wrong about, and it belongs to that one experiment, not to daily use.
    Read the reds with the `test-triage` skill *before* writing any declaration: on `api` the
    thirteen reds all pointed at the two files that were failing, and the cause was a third one.

**Reading a red of the parallel pass.** The pass cuts a category into groups of units and runs N of them at a time. It
captures each group's output (it cannot interleave several on one terminal), so the run's own log shows only `group 1
failed (exit 1)` with a count. The detail — the failing test, its assertion, the units the group ran — is in the log
directory, one file per group: `<log-dir>/backend-parallel__group<N>.log` (`_2`, `_3`… for the later parallel passes of the same run). `--log-dir`
defaults to `.testLog` in the checkout that runs; pass it **explicitly** for every long or shared run (a train, a
release coverage, a lane's macro test), pointing at the run's own folder next to its main log, e.g.
`--log-dir ~/.cache/librefolio-test-tmp/<lane>/<run>_testlog`: a later run in the same worktree archives `.testLog`
into `00_archive/`, and the run folder keeps the evidence with the log that refers to it. Never pass
`--log-dir ""` on such a run.

The parallel pass is fast; the ceiling of a whole run is the serial WRITE-GLOBAL remainder, not the balancing.

Compare coverage **per file**, not on the total: the two live-network provider modules (`services/assets/`,
`borsa_italiana/plugin.py`) vary by a handful of statements between runs, depending on what the remote site returns;
every other module is reproducible exactly. A gap larger than that handful has a cause: once it was three frontend
specs dying mid-run and taking their backend E2E coverage with them. **Coverage going quietly down is a symptom, not a
fluctuation.**

A run reports **every** red instead of stopping at the first, across the parallel pass, the
consolidation pass and the serial suite — because several reds in one worker are usually several
symptoms of one cause, and stopping at the first hides that. `--fail-fast` opts back into stopping.
