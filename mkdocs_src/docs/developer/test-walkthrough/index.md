# 🧪 Test Walkthrough

This section guides you through the LibreFolio test suite. Understanding the tests is one of the best ways to
understand the codebase.

Every test runs through `./dev.py test`, which hands it to the test orchestrator in `scripts/test_runner/`: it
registers the suites, starts the shared test backend and keeps coverage apart. How it is built and how to extend it:
[Test Runner Architecture](runner_architecture/index.md).

---

## 🚀 Running Tests

Run these from the checkout root:

```bash
./dev.py test all                            # everything
./dev.py test api all                        # one category
./dev.py test api auth                       # one action (backend/test_scripts/test_api/test_auth_api.py)
./dev.py test api auth test_register_success # only the tests whose name matches (pytest -k)
./dev.py test api all --list                 # list the tests, without running them
```

| Page | What it covers |
|------|----------------|
| 🚦 [Run Options](running.md) | Every flag of `./dev.py test`: test names and `--list`, logs, `--workers`, coverage flags, run cache, provider and frontend flags |
| 🛣️ [Runtime Lanes](lanes.md) | One port and one data directory per active run, and the lane settings (`--lane-setting`) |
| 📊 [Coverage Model](coverage-model/index.md) | What `--coverage` measures, the six reports, and how each is built |
| 🏗️ [Test Runner Architecture](runner_architecture/index.md) | The orchestrator package and how to add a suite |

---

## 📋 Test Categories

LibreFolio organizes tests into **16 categories** — seven backend, nine frontend. Each category runs with
`./dev.py test <category> all`; `./dev.py test <category> -h` lists its actions.

### 🔧 Backend categories

| Category | What it tests |
|----------|---------------|
| [`external`](external.md) | Provider plugins, without the backend server. FX and asset providers call the real external APIs, so they need an internet connection; BRIM import plugins run on the local samples of `backend/app/services/brim_providers/sample_reports/`, with no network |
| [`db`](db.md) | The database layer directly: schema, migrations, constraints, persistence, on an isolated test SQLite file. No server |
| [`services`](services.md) | Business logic of the service layer, often with mocked dependencies |
| [`utils`](utils.md) | Utility modules and helper functions |
| [`schemas`](schemas.md) | Pydantic model validation, serialization and edge cases |
| [`api`](api.md) | FastAPI endpoints, against a test server it starts when needed |
| [`e2e`](e2e.md) | Backend end to end, with real API interaction and database state |

### 🎭 Frontend categories

Every frontend category runs Playwright specs and the Vitest unit files next to them.

| Category | What it tests (Playwright + Vitest) |
|----------|-------------------------------------|
| [`front-utility`](front-utility.md) | Authentication, settings tabs, files, search selects, image crop, onboarding tour and guides, layout, scheduler settings + core and component units |
| `front-broker` | Broker list and CRUD, detail page, deletion recovery, creation feedback + broker helpers |
| [`front-user`](front-user.md) | Data isolation between users, broker sharing with RBAC + auth and client-session stores |
| [`front-fx`](front-fx.md) | Pair list, detail chart, add-pair modal, data editor, CSV import, sync, bulk actions, FX API calls + EditBuffer, TimeSeriesStore, fxStoreRegistry |
| `front-asset` | Asset list, detail page, create/edit modal, data editor, merge, classification + price store, chart aggregation |
| `front-transaction` | Bulk and form modals, transactions table, split and promote, WAC, import wizard + payload and commit helpers |
| `front-portfolio` | Dashboard charts, data-quality banners, page cache, privacy masking, risk analysis + portfolio and risk stores |
| `front-ai-export` | AI Export panel, catalog, session memory, public contracts + AI Export and signal units |
| `front-designer-lab` | The debug-only [Designer Lab](../frontend/designer-lab/index.md): live preview in another tab, element picker, neutrality of the idle client + Lab units |

The frontend categories shared by several pages are introduced in the [Frontend Tests Overview](front-overview.md).

!!! info "Frontend tests run against a test backend that serves the build"

    Before its Playwright specs, a frontend category builds the frontend when its sources changed, or when the build is
    not of the kind the run needs (instrumented for JS coverage, or plain). The runner or Playwright's `globalSetup`
    repopulates the test database and creates the E2E users. The specs then run against the run's shared backend or,
    with `--no-shared-server`, the one Playwright starts itself.

### 🏃 Meta categories

```mermaid
flowchart TD
    ALL["./dev.py test all"] --> BE["all-backend<br/><small>external → e2e</small>"]
    ALL --> FE["all-frontend<br/><small>front-utility → front-designer-lab</small>"]
```

| Meta category | Command | What it runs |
|---------------|---------|--------------|
| **All** | `./dev.py test all` | All backend + frontend tests |
| **All Backend** | `./dev.py test all-backend` | The seven backend categories, `external` to `e2e` |
| **All Frontend** | `./dev.py test all-frontend` | The nine frontend categories, `front-utility` to `front-designer-lab` |

---

## 📊 Coverage

`./dev.py test --coverage all all` measures Python and JS/Svelte across the whole suite; the reports open with
`./dev.py test coverage show <report>`. What each report holds and how it is built: [Coverage Model](coverage-model/index.md).
