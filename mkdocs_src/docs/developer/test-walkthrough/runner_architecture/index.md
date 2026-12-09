# 🏗️ Test Runner Architecture

`./dev.py test` is a Python package, `scripts/test_runner/`, that knows every test action, decides what may run
together, and runs it. These pages describe how it is built and the rules a new test has to follow.

---

## 🧩 The modules

The package keeps three questions apart: **what exists** (the registry and the inventory), **how it is grouped**
(the scheduler and the consolidated passes) and **how it is run** (the executor, the serial suites, the shared
backend).

```mermaid
---
config:
  layout: elk
---
graph TD
    DEV["./dev.py test ..."] -->|1. invokes| CLI["_cli.py"]
    CLI -->|2. imports| REG["_registry.py"]
    REG -->|3. populates| TEST_REG["TEST_REGISTRY"]

    subgraph Categories [Category modules]
        direction LR
        BE["_backend_*.py<br/><small>db, services, api…</small>"]
        FE["_frontend_*.py<br/><small>asset, fx, transaction…</small>"]
    end

    BE -.->|registers| TEST_REG
    FE -.->|registers| TEST_REG

    TEST_REG -->|4. collected without running| INV["_inventory.py<br/><small>units + isolation class</small>"]
    INV -->|5. + --workers N| SCHED["_scheduler.py<br/><small>LPT balancing</small>"]
    INV -->|5b. backend, grouped| CONSB["_consolidate_backend.py<br/><small>one pytest per category</small>"]
    INV -->|5c. frontend, grouped| CONS["_consolidate.py<br/><small>one invocation per category</small>"]
    SCHED -->|6. plan| EXEC["_executor.py<br/><small>one process per group</small>"]
    CLI -->|7. remaining actions| SUITES["_suites.py"]
    CLI -->|opens| SRV["_server.py<br/><small>shared test backend</small>"]
    SUITES -->|8. coverage| COV["_coverage.py"]
    EXEC -->|9. spawns| PYT["pytest / Playwright / Vitest"]
    CONSB -->|9. spawns| PYT
    CONS -->|9. spawns| PYT
    SUITES -->|9. spawns| PYT
```

One line per file: [Module map](modules.md).

---

## ▶️ What one run does

Every invocation goes through the same passes, in this order (`_run_passes()` and `_apply_parallel()` in
`_cli.py`). A pass that does not apply to the scope is a no-op.

```mermaid
flowchart LR
    A["Exclusive setups<br/><small>services: db create</small>"] --> B["Shared backend<br/><small>SharedTestServer</small>"]
    B --> C["Parallel pass<br/><small>--workers N, backend</small>"]
    C --> D["Consolidated backend<br/><small>one pytest per category</small>"]
    D --> E["Consolidated frontend<br/><small>Vitest + Playwright</small>"]
    E --> F["Serial suites<br/><small>what is left</small>"]
    F --> G["Coverage<br/><small>finalize + check</small>"]
```

Each pass records the actions it ran (`_SKIP_ACTIONS`) and those that failed (`_FAILED_ACTIONS`), so a later pass
never runs an action twice and a red in an early pass still turns its category red.

!!! example "A whole backend run at four workers"

    `./dev.py test --workers 4 all-backend` rebuilds the test database for `services`, starts one shared backend,
    runs the isolation-safe pytest units across four processes, runs each category's remaining units in one pytest
    invocation, and leaves only `db` and `external` to the serial suite, one invocation per action.

---

## 📚 The pages

- 🧭 **[Inventory and isolation classes](inventory.md)** — what a test unit is, the four classes, how to declare one, what justifies an exclusive
- 🧹 **[Shared state: whoever commits, cleans up](shared-state.md)** — the rule for every test that writes, backend and E2E
- 🧮 **[Scheduler, executor and `--workers`](scheduler-executor.md)** — the parallel pass, its resources, failure policy, the flag on the frontend
- 📦 **[Consolidated passes](consolidation.md)** — one invocation per category, per-unit verdicts, projects, resume
- 🖥️ **[Shared test backend](shared-backend.md)** — `SharedTestServer`: start, log, shutdown, the port
- 🗃️ **[Registry and adding a test action](registry.md)** — `TEST_REGISTRY`, the entry shape, the steps to add an action
- 📊 **[Coverage swap and worker parts](coverage-swap.md)** — what `_coverage.py` does with the parallel pass's coverage
- 📂 **[Module map](modules.md)** — every file of the package in one line

---

## 🔗 Related

- 🧪 **[Test Walkthrough Overview](../index.md)** — test commands and categories
- 🚦 **[Run Options](../running.md)** — every flag of `./dev.py test`
- 📊 **[Coverage Model](../coverage-model/index.md)** — the reports, the `--coverage` flag, how coverage is collected
- 🖥️ **[Frontend E2E Tests Overview](../front-overview.md)** — running the Playwright suites
- 📦 **[Developer Workflow Guide](../../dev_workflow.md)** — command catalogue of `dev.py`
