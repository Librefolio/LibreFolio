---
name: testing-frontend
description: "Use this skill when creating, modifying, or running Playwright E2E tests for the frontend, including gallery screenshot generation, test fixtures, and backend coverage tracking during E2E tests."
---

# Frontend Testing Reference (Playwright E2E)

## Test Structure

```text
frontend/
├── e2e/                        # Playwright E2E specs
│   ├── fixtures/               # Shared helpers (the main ones)
│   │   ├── playwright.ts       # the barrel: test, expect and the auto fixtures — import from here
│   │   ├── auth-helpers.ts     # login(), loginWithForm(), logout(), setLanguage(), navigateTo()
│   │   ├── db-cleanup.ts       # snapshotTransactionIds(), deleteTransactionsCreatedSince()
│   │   ├── unique.ts           # uniqueSuffix(), uniqueToken(): names for the rows a test creates
│   │   ├── test-users.ts       # TEST_USER, TEST_ADMIN, TEST_USER_2, ALICE/BOB/CAROL/DAVE/EVE
│   │   └── i18n-data.ts        # Expected translation data for i18n tests
│   ├── auth.spec.ts            # Login, register, logout
│   ├── settings.spec.ts        # User & global settings
│   ├── files.spec.ts           # File management
│   ├── gallery.spec.ts         # Automatic screenshots for docs
│   ├── fx/                     # FX-specific tests
│   ├── assets/                 # Asset-specific tests
│   ├── brokers/                # Broker + sharing + multi-user tests
│   └── transactions/           # Transaction tests (modular per concern)
│       ├── transactions-modals.spec.ts   # CRUD, BulkModal, FormModal, paired
│       ├── transactions-table.spec.ts    # Read-view: pairs, ghost rows, GoTo
│       ├── tx-broker-access.spec.ts      # Broker dropdown, hidden lock, filters
│       ├── tx-paired-edit.spec.ts        # Clone, paired edit payload, adjacency
│       └── tx-tooltips.spec.ts           # Linked pair tooltip HTML rendering
├── playwright.config.ts        # Config (2 projects: desktop + mobile)
└── playwright-report/          # Generated HTML report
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
# Frontend test categories (via dev.py)
./dev.py test front-utility all         # auth, settings, files, select, image-crop
./dev.py test front-user all            # multi-user isolation, broker sharing, account deletion
./dev.py test front-broker all          # broker list, CRUD, detail page
./dev.py test front-fx all              # unit (Vitest) + E2E fx
./dev.py test front-asset all           # list, detail, modal, classification
./dev.py test front-transaction all     # all transaction E2E tests
./dev.py test front-portfolio all       # dashboard banners, broker icons, asset and FX detail
./dev.py test front-ai-export all       # AI Export unit + E2E
./dev.py test front-designer-lab all    # the debug-only colour lab

# Single sub-category
./dev.py test front-transaction tx-broker-access    # broker access visibility
./dev.py test front-transaction tx-paired-edit      # paired edit/clone
./dev.py test front-transaction tx-tooltips         # tooltip rendering
./dev.py test front-transaction transactions-modals # CRUD flows
./dev.py test front-transaction transactions-table  # read-view table

# With interactive UI
./dev.py test front-transaction tx-broker-access --ui

# With visible browser
./dev.py test front-transaction tx-broker-access --headed

# With coverage tracking — Python + JS/Svelte (default when the language is omitted)
./dev.py test --coverage front-transaction all

# Only one language
./dev.py test --coverage py front-transaction all    # backend Python only
./dev.py test --coverage js front-transaction all    # frontend JS/Svelte only

# Dedicated lane for a concurrent worktree (rules: skill devpy-server, «Independent worktree runtimes»)
./dev.py test --test-port 6152 --data-dir /tmp/librefolio-<lane> front-asset all

# Gallery screenshots
./dev.py mkdocs gallery
./dev.py mkdocs gallery --desktop-only
./dev.py mkdocs gallery -f "assets"
./dev.py mkdocs gallery -l              # list available tests

# The public demo, recorded part by part (skill devpy-mkdocs, «Public Demo»)
./dev.py mkdocs demo                    # list the parts
./dev.py mkdocs demo all
```

### Shared machine

The machine is shared by every lane and has a fixed memory budget, so these caps hold for every run:

- a run that starts the server (Playwright, the gallery, a server-backed pytest file) or Vitest over more than one
  file goes under `~/.cache/librefolio-test-tmp/heavy.sh`; MkDocs builds under `~/.cache/librefolio-test-tmp/docs.sh`;
  never a bare `flock`;
- Vitest always with an explicit worker count, `frontend/node_modules/.bin/vitest run --maxWorkers=N`: 1 for a lane's
  single files, 4 in a train. Without the flag Vitest starts about one fork per core;
- E2E and gallery: `--workers` 3 at most.

Who runs what, lane or train: agent `coordinated-workstream`, «Your checkpoint is light».

### Gallery: a language's shots are taken by a browser of that language

The app formats amounts and many dates with the browser's locale, so an Italian shot needs an Italian browser,
not only the Italian UI. `fixtures/galleryLocale.ts` sets it at runtime through the page's CDP session
(Playwright's `locale` is fixed per context, and a gallery test walks four languages in one page):

- **First thing in every language loop**: `await setBrowserLocale(page, lang);` — before the page of the
  shot is loaded. A language switch redraws no number already on screen, so a page set up once before the
  loop must be loaded again per language (`perLanguage` in `gallery.spec.ts`).
- **The gallery's describe yields no context locale** (`test.use({locale: async ({}, use) => use(undefined)})`):
  `@playwright/test` defaults to `en-US`, and Chromium refuses a second locale override while one is in effect.
  The outer `beforeEach` pins `en-US` itself.
- **The guard**: every document is stamped with the locale it began under, and `screenshot()`/`shootFiles()`
  fail a shot whose page was drawn under another locale (`expectDrawnUnder`). A forgotten switch point is a
  red, not an en-US number in a French picture.

### Consolidation is on by default

A category no longer launches one Playwright process per action. `_consolidate.py` groups every unit
of a category by `(category, project)` and launches **one** invocation per group, one per Playwright project instead of one per action, with the database populated and the users created **once** for
the whole run rather than once per action.

```bash
./dev.py test --no-consolidate front-fx all   # the old one-process-per-action route
./dev.py test --fail-fast all-frontend        # stop at the first red (default: run everything)
```

`--no-consolidate` exists as the escape hatch, not as the recommended path: the consolidated route is
what the categories are verified against.

!!! info "Under `--coverage js` a category is still one Playwright run"
    The batches of 8 specs of the V8 era are gone: with the counter sum and the light read a worker's heap does not
    grow with its life (measured on `front-utility all` whole: every worker under 2 GB, 1 700 MB the highest, at a
    worker's first full read). If a coverage run starts dying of heap again, measure with `LF_COV_TIMING=1` (the
    `heap_mb` column) before changing anything; do **not** raise `--max-old-space-size`, which only postpones the crash.

!!! warning "Never run two Playwright invocations in one lane"
    Consolidation reduces the number of invocations; it does not make them concurrent. Within a lane
    they share one backend, one database and one set of E2E users, so a second invocation corrupts
    both. Separate worktrees may run concurrently only with unique `--test-port` **and**
    `--data-dir` values. Frontend parallelism inside one lane lives in Playwright (`fullyParallel`).

## Playwright Config

- **2 projects**: `desktop` (1280×720, Chrome) + `mobile` (iPhone 14 Pro Max viewport, Chromium)
- **Workers**: 1 by default; `--workers N` (before the category) raises it for one run through `E2E_WORKERS`, 3 at
  most on the shared machine («Shared machine» above)
- **Timeout**: 30 s per test (`playwright.config.ts`); `expect` defaults to 3 s (localhost assertions)
- **Web Server**: owned by `./dev.py test`, started without `--force` on the
  lane `TEST_PORT` (default 6041); an occupied lane fails closed
- **Retry**: 0 local, 2 in CI

## Fixtures

```typescript
import {test, expect} from '../fixtures/playwright';
import {login, loginWithForm, logout, setLanguage, navigateTo} from '../fixtures/auth-helpers';
import {TEST_USER, TEST_ADMIN} from '../fixtures/test-users';

await login(page);                    // Login with default TEST_USER (reuses the worker's session)
await login(page, TEST_ADMIN);        // Login as admin
await loginWithForm(page);            // Only when the sign-in's own answer is under test
await setLanguage(page, 'it');        // Change language
```

## How to Create a Test

### Step 1: Choose the right spec file

Tests are organized **per concern**, not per page. Each spec file covers one functional area:

| File pattern | Scope |
|-------------|-------|
| `transactions-modals.spec.ts` | Core CRUD flow (create, edit, delete, clone) |
| `transactions-table.spec.ts` | Read-view rendering and interactions |
| `tx-{concern}.spec.ts` | Specific bug-fix or feature area |

For a **new concern** (e.g. a new group of bugs or a feature), create a new file: `tx-{concern}.spec.ts`.

### Step 2: Write the test

```typescript
import {test, expect} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';

test.setTimeout(15_000);

test.describe('Feature Name', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/transactions');
        await page.getByTestId('tx-table').waitFor({state: 'visible', timeout: 8_000});
    });

    test('should do something', async ({page}) => {
        await page.getByTestId('some-button').click();
        await expect(page.getByTestId('result-element')).toHaveAttribute('data-state', 'done');
    });
});
```

### Step 3: Register it

A new spec file gets its `add_test(...)` in its `_frontend_{area}.py`, then `./dev.py test check-orphans`; the
category's `all` picks it up from the registry. The procedure has one home: agent `test-author`, «Where a test goes».

## Mock Data Contract

Tests depend on `populate_mock_data.py` for deterministic data. The runner populates the database once per run
(`_ensure_db_populated`, memoised), so a spec never assumes a fresh one: see «Whoever commits, cleans up».

**Key principle: never use `test.skip()` for missing mock data.** If a test needs specific data (e.g. paired transactions, INTEREST type, broker with VIEWER role), that data **must** exist in `populate_mock_data.py`. If a test fails because expected data is missing, fix the seeding — don't skip the test.

When mock data is missing, the test should **throw** with a clear message pointing to `populate_mock_data.py`:
```typescript
throw new Error('Row "Asym-d" not found. Check populate_mock_data.py seeding.');
```

Reserve `test.skip()` only for **infrastructure** conditions (e.g. mobile-only test on desktop project, or a test that requires an external service).

## Backend Coverage during E2E

The SIGTERM chain: Playwright `gracefulShutdown` → `exec` in shell → `os.execvpe()` in dev.py → `coverage run -m uvicorn`. All exec calls replace the process so SIGTERM reaches `coverage run` which writes `.coverage.*`.

Key files:
- `playwright.config.ts`: `gracefulShutdown: {signal: 'SIGTERM', …}` (a longer timeout under backend coverage: the
  values are in the config)
- `dev.py` (cmd_server): `os.execvpe()` in coverage mode
- `.coveragerc`: `sigterm = true`, `parallel = true`

Report: `htmlcov-backend-e2e/` (formerly `htmlcov-frontend/` — the old name suggested
it measured frontend code, which it never did).

## JS/Svelte Coverage during E2E

`--coverage js|all` sets `COVERAGE_JS=1` and builds the frontend instrumented by `vite-plugin-istanbul`
(`COVERAGE_INSTRUMENT=1`; the sentinel `build/.coverage-instrumented` tells that build apart). The counters live in
the page as `window.__coverage__`, keyed by source file — `.svelte` templates included, branch map and all — and each
entry carries the map back to its source, which `js-coverage-report.js` follows; V8 plays no part.

**All specs must import from the barrel, not from `@playwright/test`:**

```typescript
import {test, expect} from '../fixtures/playwright';
import type {Page} from '../fixtures/playwright';
```

`e2e/fixtures/playwright.ts` re-exports the same symbols and adds the `auto` fixture `jsCoverage`, which works only
when the flag is on — at flag off it returns at once and costs nothing. In its teardown it reads every page of the test
with `readCoverageInPage`, handing it the files the worker already holds (`knownHashes()`): those come back as their
counters alone, and only when touched; any other file comes in full, zeros included. A worker therefore reads the
~33 MB of full objects once, then ~0.7 MB per test (`front-fx all`, when this came in: 18.5 s → 0.9 s per test,
66 → 18 min). The page answers one string of JSON (`parsePageRead`), never an object: Playwright checks and copies an
object value by value, 25.7 s for the first read against 1.9 s. The sink,
held by the worker-scoped fixture `jsCoverageSink` (`e2e/fixtures/js-coverage-sink.ts`), keeps each module's fixed
parts once and its counters as arrays, and replays istanbul's merge exactly (items keyed by position, folded from a
file's second slice on). The sum is
written to one file per worker, `frontend/coverage-js/e2e-raw/worker-<parallelIndex>-<pid>.json`, every 20 tests and
at worker teardown, through a `.tmp` file and a rename; a new worker absorbs, then deletes, the files of dead workers
of its `parallelIndex`, so a full run leaves about one file per parallel slot instead of ~30 GB of per-test files. A
worker killed outright loses at most the tests since its last write. The teardown has a budget of its own,
`JS_COVERAGE_TIMEOUT_MS` (120 s): without it the collection was charged to the test's after-hooks slot (30 s) and,
under load, turned green tests red (V-28). A collection that overruns fails as «Fixture "jsCoverage" timeout …
exceeded during teardown», never as a slow test.
Every test also gets 90 s more than its limit (`COVERAGE_EXTRA_TIME_MS`), only when the flag is on, from the fixture
`coverageTime`: the limit of the configuration and the ones a test sets itself alike. The `expect` timeout and the
waits written in a helper stay as they are, with one exception: a `waitForResponse`/`waitForRequest`/`waitForEvent`
with a `timeout` of its own, armed before a `goto`, gets back the time the read of the counters held that call.
A page that leaves its document, by the test's call or by the app's own `location.assign`, has its counters read first
(module comment of `js-coverage-sink.ts`).

Two switches for measuring the collection itself, never needed for a normal run:

- `LF_COV_TIMING=1`: one line per test in `coverage-js/timing/worker-<i>-<pid>.jsonl` (`evaluate_ms`,
  `payload_bytes`, `merge_ms`, `flush_ms`, `rss_mb`, `heap_mb`); read with
  `node scripts/js-coverage-probe.mjs timing coverage-js/timing` (mean, p50, p95, total, max).
- `LF_COV_COMPARE=1`: a second, full sink fed from the same snapshots writes `coverage-js/e2e-raw-full/`;
  `node scripts/js-coverage-probe.mjs compare coverage-js/e2e-raw-full coverage-js/e2e-raw` must say 0 differences.

A run under `--coverage js` of pure specs alone is red at the end: nothing was measured, and the piece check says so.

Key files:
- `frontend/vite.config.ts`: the istanbul instrumentation, on with `COVERAGE_INSTRUMENT=1`
- `frontend/e2e/fixtures/playwright.ts`: the `jsCoverage` and `jsCoverageSink` fixtures
- `frontend/e2e/fixtures/js-coverage-sink.ts`: the worker's running sum, its write policy and the absorbing of dead
  workers' files
- `frontend/scripts/js-coverage-report.js`: merges the worker files (and the vitest `coverage-final.json`) with
  `istanbul-lib-coverage` into a report, and writes its `summary.json` (covered / total, files read and skipped)
- `frontend/scripts/js-coverage-probe.mjs`: `timing` and `compare`, test infrastructure only

Reports: `frontend/coverage-js/e2e/` (Playwright only), `frontend/coverage-js/unit-combined/` (vitest only), and
`frontend/coverage-js/combined/` (both). Open with `./dev.py test coverage show js` (or `js-e2e`, `js-unit`).

### The cleaning flags, and why there are only three

| Flag | What it actually deletes |
|---|---|
| `--cov-clean-backend` | `htmlcov-backend` + `.coverage_data/backend` — Python from backend suites |
| `--cov-clean-backend-e2e` | `htmlcov-backend-e2e` + `.coverage_data/frontend` — **Python** from E2E runs |
| `--cov-clean-js` | `frontend/coverage-js/` — the JS/Svelte data |

`--cov-clean-frontend` still works as a deprecated alias for `--cov-clean-backend-e2e`; it was the
last thing in the system calling a Python measurement "frontend".

`--cov-clean-js` is a **manual convenience only**. During any run with `--coverage js|all` the JS
directories are wiped unconditionally anyway, because the counters belong to one specific build: istanbul's
statement maps follow the sources that build instrumented, and kept across a rebuild old counts would be merged
onto moved statements — the report would lie without failing.
There is no separate flag for vitest — its data lives in `coverage-js/unit/`, under the same roof.

> **No blocking thresholds**: Svelte 5 compiles templates into closures, so the data
> is reliable about *"was this component reached"*, less so per-line.

### Finding the gaps

```bash
./dev.py test coverage-report --lang js --summary            # counts by category
./dev.py test coverage-report --lang js --category js_store  # detail for one area
./dev.py test coverage-report --lang js --priority high --json
```

Same analyser as the backend (`scripts/coverage_analysis.py`); `scripts/coverage_js.py`
reads the istanbul JSON that `scripts/js-coverage-report.js` writes and supplies the frontend categories
(`JS_FEATURE`, `JS_STORE`, `JS_API`, `JS_UTILITY`, `JS_CHART`, `SVELTE_UI`, `JS_ROUTE`, …).

Two caveats when reading it:

- `.svelte` entries are named `block@142` — the compiler leaves closures anonymous. The
  `.ts` sections (`JS_UTILITY`, `JS_STORE`) carry real names and are the best starting point.
- Statements are attributed to functions **by line range**, so a nested closure counts
  twice. Use it to rank untested code, not to quote a percentage.

## Conventions

- **`data-testid` always**: never select by CSS class or text (fragile with i18n)
- **Explicit timeouts**: use `{timeout: N}` on expect/waitFor — keep them tight (localhost is fast)
- **Never skip for missing data**: if mock data is needed, ensure it exists in `populate_mock_data.py`
- **Mobile awareness**: handle hamburger menu with `openMobileMenu()`
- **No hardcoded login**: always use `login()` from `auth-helpers.ts`. It reuses the session this worker already holds for that user (no form, no `POST /auth/login`); a spec about what the sign-in's own answer carries — the saved language and theme, the donation popup, an intercepted `POST /auth/login` — uses `loginWithForm()`
- **Request interception**: use `page.waitForRequest()` to verify commit payloads
- **Whoever commits, cleans up**: see below — a spec that writes must restore what it wrote
- **Never `waitForTimeout()`**: see below — it is a bet on machine speed that concurrency loses
- **Never assert on translated text**: assert the toast *variant* (`toast-success`) or the event, never the message
- **Never let a probe decide whether to act**: a short-timeout `isVisible().catch(() => false)` turns *slow* into *absent* and skips the spec's own setup in silence
- **Verify the precondition, do not infer it**: filtering to the right *kind* of row is not the same as finding one that can still do what you need
- **An enumerating gate is deterministic about its forms, never about the world**: see below — when you add a rule, extend the forms with it

### The contract-fields check: a warning, not a red

`./dev.py test front-utility contract-fields` (in `front-utility all`) lists every response field of the API and of
the Tool contracts that nothing in `frontend/src` reads by name. Type declarations, tests and fixtures do not count. The
routes of the cloud (`/panel/*`, `/backup/panel/*`, `/system/*`) and the schemas no route reaches are left out. Each
field without a reader needs a row in `frontend/scripts/contract/contract-fields.list.tsv`: `source`, `schema`,
`field`, `reason`.

- **It exits 0 whatever it finds** (developer decision, 24/12/2026). Its findings show as `⚠️ WARN` and in the block
  «⚠️ Warnings to look at» at the end of the run summary. It exits non-zero only when the check itself breaks: the
  OpenAPI files missing (`./dev.py api sync`), a source it cannot parse, a malformed list.
- **Reading a warning.** A *new field* has no reader and no row; a *stale row* names a field that is now read, gone, or
  served only to the cloud. For a new field, decide one of three:
  - **remove** it from the answer;
  - **connect** it where the user needs it;
  - **keep** it with a reason.
  For a stale row: delete it.
- **Removing a field is a breaking change** for whoever reads the API: it gets a line under «⚠️ Breaking changes» in
  the CHANGELOG, and the developer is asked first.
- **A field kept only until a later clean-up** (nothing reads it, and nobody needs it yet, but it is not removed now)
  goes in two places: a line in `TODO_FUTURI.md`, section «🧹 Campi da ripulire» (developer decision, 24/12/2026),
  and its row here with the reason «to clean up: TODO_FUTURI.md, Campi da ripulire». The fields already listed there
  have that reason from the start.
- **A reason is mandatory.** For example «read by an API test: `test_fx_api.py`», «read by the AI Export backend»,
  «sent back whole in `POST /brokers/import/gap-fix`». «needed later: <what for>» is valid: a field added now for a
  feature still to come.
- **What it cannot see.** The search is by name: a dead field with a namesake read elsewhere looks read. Scripts
  outside the app do not exist for it.

### ⚠️ A gate that enumerates source sites: extend the forms with the rule

Some tests do not exercise behaviour — they assert that a *premise* still holds. The privacy gate
(`frontend/src/lib/utils/privacy/moneyRenderSites.test.ts`) is the reference: global value masking
works only while every monetary amount is rendered through a known set of formatters, so the gate
scans the source for the observable forms of money rendering and fails when one appears that is not
in its registry.

If you write another gate of this shape, three properties are what make it survive:

- **It enumerates, it does not judge.** A gate that decides whether a new site is *safe* has to be
  right about intent. One that is wrong in an annoying direction gets switched off, and then it
  protects nothing at all. Registering a site is a human decision, recorded once, with its reason —
  an entry without a reason is indistinguishable from an oversight.
- **Key entries by content, not by `file:line`.** An unrelated edit above a site shifts its line and
  turns the gate red for reasons that have nothing to do with the subject. That is the same failure
  as noise: it trains people to update the registry without reading it.
- **It needs a positive control.** *"No unregistered site"* is also true when the scanner reads the
  wrong directory or the regexes match nothing — the assertion that guards the property is exactly
  the one whose failure is silent. Assert that the scan still finds the sites you know about, and
  prove the gate fails by adding a violating file once and watching it go red.

🔴 **The forms are a floor, not a proof.** The privacy gate knows two: `Intl.NumberFormat` with
`style: 'currency'`, and a template literal interpolating a currency identifier **or a rendered
symbol** beside a numeric token. It cannot see an amount assembled across several statements, nor
one rendered with no currency marker at all. So **when the rule the gate protects grows, the
enumerated forms must grow with it** — a gate whose forms lag its rule reports green about a
question it stopped asking. Write the new form into the scanner in the same change that introduces
the new rule, not afterwards.

🔴 **A token heuristic is defeated by a synonym, and the damage is silent.** A form keyed on one token (`currency`)
misses the same amount written with another (`symbol`, `sign`), and a site can look covered only because a matching
line happens to sit beside it. When you widen a token, measure the noise first.

🔴 **What such a gate cannot see.** (1) A *legacy* (non-runes) component that calls a formatter inside its template:
the call compiles into `$.untrack`, the privacy flag is never tracked, and the output freezes at mount — registered,
masked and green, and still not reacting to the toggle. Only a component test that **toggles privacy in place, in both
directions** catches it (`BrokerCard.test.ts`, `CurrencyAmount.test.ts` with its legacy host harness). (2) Axes and
labels with no currency token. (3) A `public` marking: once a site is marked public, only the tests of that site
protect the decision.

> The sites a gate like this finds on the day you write it are not the point; they are already in
> front of you. Its value is failing on the day of the next one — which is also why its registry
> must refuse entries for code that no longer exists: a list nobody trusts makes the next real
> entry look like more of the same.

### ⚠️ Parallelism is the default; serialisation is opted out of

`fullyParallel` is **`true`** and the unit is the *test*, not the file; a block that genuinely shares state opts out
with `test.describe.configure({mode: 'serial'})` and a comment naming what it shares. The exception list, the obsolete
`E2E_FORCE_PARALLEL`, and why cleanup code must check the worker count: rule `.claude/rules/frontend-testing.md`,
«Parallelism», the one home.

### ⚠️ Signals: read state, never an edge

`notify()` (`$lib/stores/app/notify.svelte.ts`) records every notable action into a retained ring
buffer, and raises a toast only when the user is owed one. Helpers in `e2e/fixtures/app-events.ts`:

```ts
const since = await eventSeq(page);
await commitButton.click();
const ev = await waitForEvent(page, 'tx.import.committed', {since});
expect(ev.detail.imported).toBe(47);

await waitForSettled(page);   // reads data-busy: every load wave is in
```

Why not `page.on('console')`: a console message is an **edge** — it must be armed before the action,
so a spec that clicks first has already lost it, which is the exact flakiness we are removing. And
`debug` is compiled out of the production build the E2E suite runs against, so it does not exist in
the binary under test. The ring buffer is a **state**: arriving late costs nothing.

### ⚠️ No clock waits — and what to do when there is nothing to wait for

`waitForTimeout()` is forbidden in new specs, and when nothing observable says an operation finished, the product is
missing a state: publish it (`data-busy`, `aria-busy`) rather than finding a cleverer selector. Rules and examples:
rule `.claude/rules/frontend-testing.md`, §3 and §4.

### ⚠️ Whoever commits, cleans up

Do **not** assume the database was just populated. It used to be true by accident — one Playwright
process per action, and `globalSetup` re-populated before each one — but once specs share an
invocation, what one spec leaves behind becomes the next one's input.

`Transaction` has no `user_id`: a committed transaction is visible to every later spec. Use
`e2e/fixtures/db-cleanup.ts`:

```ts
import {deleteTransactionsCreatedSince, snapshotTransactionIds} from '../fixtures/db-cleanup';

let txBefore: Set<number>;

test.beforeEach(async ({page}) => {
    await login(page, TEST_USER);
    txBefore = await snapshotTransactionIds(page);   // after login: page.request shares the cookie jar
    await goToTransactions(page);
});

test.afterEach(async ({page}) => {
    await deleteTransactionsCreatedSince(page, txBefore);
});
```

Snapshot the ids and delete the difference — don't delete the ids you *think* you created. The
difference also catches rows created indirectly (the other half of a linked pair, a promoted
transfer), and those are the ones that get forgotten.

#### The automatic net, and why it works per file

Under a consolidated run (`LF_TX_HYGIENE=1`, set by `./dev.py test front-transaction all`) the `txHygiene` fixture in
`e2e/fixtures/playwright.ts` does this for every spec without per-spec code — but **between spec files, not between
tests**: state may still accumulate inside a file (one test funds what the next one sells), so the fixture restores
what consolidation removed, the reset between files, and nothing more. The explicit `db-cleanup.ts` recipe above stays
the tool when a spec needs finer control; the automatic fixture is the floor, not a replacement.

#### If a spec *destroys* mock rows, the fixture repopulates

No API call resurrects a seed row with its original id and its original half of a linked pair. So `restore()` compares
against the opening snapshot: if a baseline id has vanished it runs the full `populate_mock_data --force
--with-reports`, replays `initGlobalSettings()` (the one part of `globalSetup` that `populate_mock_data` does not
recreate) and logs the worker API context back in, because the users get new ids. Missing seed rows are not harmless:
with fewer rows a later spec clicks something else, and its error blames the wrong file — row *deflation*, the mirror
of row inflation.

The repopulate costs ~20 s, charged to whichever test triggers it, so the fixture grants `testInfo.setTimeout(+25 s)`
**only when it actually ran** — a blanket increase would mask real slowness. A spec deletes only the rows it creates;
the repopulate is the guard, not the plan.

## Test Runner Architecture (`scripts/test_runner/`)

`./dev.py test` runs a modular runner, `scripts/test_runner/`, described module by module in the developer guide:
`mkdocs_src/docs/developer/test-walkthrough/runner_architecture/` (`modules.md`, `registry.md`, `consolidation.md`,
`shared-backend.md`). Every `{domain}_all()` suite is **derived from the registry**, never written by hand: registering
an action is enough to make it run, and `./dev.py test check-orphans` lists the spec files nobody registered. How to
register: agent `test-author`, «Where a test goes».
