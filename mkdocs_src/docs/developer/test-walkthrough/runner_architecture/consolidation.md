# 📦 Consolidated Passes

When a whole category runs, the runner groups its units into a few invocations instead of one per action:
`_consolidate.py` for the frontend, `_consolidate_backend.py` for the backend. Each pass reads the reports back, so
the summary and `--resume` still name the single spec or file.

---

## 🎯 When it applies

Consolidation applies to a whole category (`<category> all`) and to a whole suite (`all`, `all-backend`,
`all-frontend`): the cases where the actions would have run back to back anyway.

- `./dev.py test front-fx fx-list` still means one invocation for one spec, and `./dev.py test api auth` one file.
- `--no-consolidate` returns to one invocation per action, backend and frontend.
- On the frontend, test names, `--ui`, `--headed` and `--debug` also keep the one-to-one shape.
- A category's `all` takes no test names: a name after it stops the command with exit code 2
  (`_refused_test_names()`). `all-frontend` takes none either.

---

## 🎭 The frontend pass

`group_frontend_units()` collects a category's units and `run_consolidated()` runs them as **one Vitest
invocation** and **one Playwright invocation per project selection**.

A per-spec invocation pays, before any assertion, a database populate, the E2E users, Playwright's `globalSetup` and
a backend start and stop. Measured on `front-fx`: seven invocations ran 42 tests in 502.6 s, while one invocation ran
those 42 plus 21 more in 218.6 s.

Consolidation is also what makes Playwright's parallelism work: **an invocation can only distribute the tests it was
given**. With one spec per invocation, `--workers 4` leaves three browsers idle; with the category in one invocation,
`fullyParallel: true` spreads it.

### 📱 Projects are grouped too

`frontend/playwright.config.ts` declares two projects: `desktop` (Desktop Chrome, 1280×720) and `mobile` (the iPhone
14 Pro Max descriptor, run in Chromium). Outside `--ui`, `_run_playwright` passes `--project desktop` unless the
action says otherwise.

An action that passes `project=""` gets no `--project` and runs on both projects:

| Category | Actions on both projects |
|---|---|
| `front-utility` | `files-uploader`, `support-copy-and-go`, `header-scroll`, `document-title`, `theme-roles`, `connection-security`, `docs-shared-nav`, `button-lab`, `onboarding-tour`, `onboarding-guides` |
| `front-asset` | `asset-provider-not-configured`, `provider-attribution` |
| `front-broker` | `broker-create-feedback` |
| `front-portfolio` | `allocation-tab`, `privacy-masking` |
| `front-transaction` | `tx-import-report-set`, `tx-import-report-set-guide` |

`front-ai-export` and `front-designer-lab` pass `project="desktop"` explicitly.

The inventory records the project selector of each Playwright unit (`ALL_PROJECTS` for `project=""`), and the pass
runs one Playwright invocation per `(category, project)` group, without `--project` for the both-projects group.
Folding those specs into the desktop group would drop their mobile run, and nothing would say so.

### 🔂 The setup runs once

The Python side populates the database (with `--with-reports`, the sample BRIM files) and creates the eight E2E
users, then sets `LF_SETUP_DONE=1`. `frontend/e2e/global-setup.ts` then skips its own populate and users, and only
checks through the API that the global settings exist (`initGlobalSettings()`): `populate_mock_data` seeds the
missing rows itself, with `registration_mode` set to `open`.

The variable is set only after *both* the populate and the users have succeeded, and cleared by any repopulate.
`npx playwright test` by hand never has it, so that path does its own setup.

!!! warning "Deduplicate only what is genuinely duplicated"

    Skipping a setup step is safe only when the step that remains is a superset. The Python populate passes
    `--with-reports` like `global-setup.ts` does; without it, skipping the JS populate would remove the fixtures
    the broker import-history specs depend on, and turn an unrelated category red.

### 🧾 Per-unit outcomes

Playwright and Vitest both write a JSON report, and each is folded into a per-spec verdict before anything is
printed. The action-level summary stays as detailed as with one invocation per action.

An action registered `in_all=False` (such as the per-spec actions of `front-ai-export`, which `cutover` runs in one
invocation) is still a claimant: it gets its verdict from the run that covers its files. An action registered
`named_only=True` is left out of this pass ([Registry entry shape](registry.md#registry-entry-shape)).

!!! warning "A unit missing from the report counts as failed"

    Silence must never read as success. That is how a run can drop units without anything turning red.

### 🧠 A long-lived worker keeps what a short one dropped

A process per spec file freed everything when it exited. A consolidated worker lives for the whole category, so
anything that accumulates per test grows until the worker dies. The rule for any fixture: **hold per-worker state
deliberately, and release per-test state explicitly.**

Under JS coverage the consolidated pass raises Node's heap (`NODE_OPTIONS --max-old-space-size`, `NODE_HEAP_MB` in
`scripts/cli_base.py`): one worker keeps one coverage map for the whole category. How JS coverage is collected:
[Coverage Model](../coverage-model/index.md).

!!! danger "An out-of-memory worker names the wrong test"

    Playwright reports it as `worker process exited unexpectedly (code=null, signal=SIGABRT)` against whichever
    test was running, with a duration of `0ms`. The real message is further up the log: `FATAL ERROR: Ineffective
    mark-compacts near heap limit`. A `0ms` failure is never an assertion.

    Raising the heap defers the crash, it does not fix it: bound the process lifetime first, for example by
    splitting a category into smaller Playwright runs. A worker that dies also takes its backend coverage with it,
    so the symptom can be a *slightly lower coverage* rather than a red: compare the numbers, never the colour.

---

## 🐍 The backend pass {: #the-backend-pass }

`run_backend_consolidated()` runs one pytest invocation per category: `services`, `utils`, `schemas`, `api`, `e2e`,
in that order (`CONSOLIDATABLE`). The JUnit report is read back into a per-file verdict, so the summary and
`--resume` stay per unit.

Not consolidated:

- **`db`** is a lifecycle, not a batch: its actions create, validate and populate the schema, in that order.
- **`external`** filters its units by provider (`--providers`, `--exclude-providers`); one invocation would ignore
  the filter.
- Units the parallel pass already ran.

One pytest session means the session-scoped fixtures of `conftest.py` run once, which is safe only while no unit
destroys shared state a later one needs: [Shared state](shared-state.md).

---

## 🚪 The serial suite steps aside

Once the consolidated pass has run every action of a category, that category's `all` returns at once instead of
running the serial route. Otherwise it would still build the frontend, repopulate the database and create the E2E
users before finding nothing to run, and the log would show the database wiped *after* the tests that used it.

The check is `nothing_left_to_run(category)` in `_common.py`, all-or-nothing: if one action was left to the serial
path, the normal route with its full setup applies.

!!! danger "Stepping aside must not launder a red"

    The skipped suite returns `consolidated_verdict(category)`, which reports what the consolidated pass found. A
    plain `True` would print "ALL TESTS PASSED" twenty lines below a red. `_SKIP_ACTIONS` and `_FAILED_ACTIONS`
    stay two separate sets: "was it already run?" and "did it pass?" are different questions.

---

## ⏯️ Resuming a consolidated pass {: #resuming-a-consolidated-pass }

`--resume` skips units a previous run already passed. The consolidated frontend pass keeps its own run-cache
namespace, `consolidated:<category>`: the serial suites are indexed by a title written by hand inside each `*_all`
function ("Frontend User Tests"), which cannot be derived from the registry. The namespace is exact and shows in
`--run-status`.

Resumed units still count as covered: the serial pass does not re-run them either.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 🧹 **[Shared state: whoever commits, cleans up](shared-state.md)** — the precondition of every shared invocation
- 🧮 **[Scheduler, executor and `--workers`](scheduler-executor.md)** — browser workers and uvicorn workers
