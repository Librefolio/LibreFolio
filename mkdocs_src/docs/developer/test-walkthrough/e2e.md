# 🎯 End-to-End Tests

End-to-end tests run a whole flow on a live application. This page covers two kinds:

- the backend **`e2e` category**: Python tests that drive complete workflows through the REST API;
- the **browser specs** of the `front-*` categories (Playwright): the rules every spec follows, how they run in
  parallel, and the CSP collector they all carry.

## 🐍 The `e2e` category: API workflows {: #e2e-category }

| Action | The flow |
|--------|----------|
| `search-to-prices` | Search an asset, create it from the result, assign the provider, refresh its metadata and prices, all through the API |
| `brim-e2e` | A broker report uploaded, parsed, its assets mapped, imported |
| `planner-engine` | A portfolio built through the API (broker, assets, prices, transactions), read back with `POST /portfolio/allocation-source`, planned through `POST /tools/compute`, the numbers checked by hand |
| `backup-roundtrip` | A populated instance backed up, restored on an empty instance with `backup_cli.py restore --yes`, started again: the same totals |
| `backup-roundtrip-l3` | A sealed backup for the hosting panel, restored through the panel's upload, stage, confirm and restart |
| `backup-restore-from-kept` | A restore from a backup the server keeps, clear and secure, up to the restart and the verified password |
| `backup-roundtrip-owner` | A backup restored on a managed instance, with the owner's link |
| `backup-roundtrip-over-limit` | A backup holding more active accounts than the target's `LIBREFOLIO_MAX_USERS` |

The files are in `backend/test_scripts/test_e2e/`. The backup actions never touch the lane: each builds its own
data directories under `tmp_path` and runs its own child processes on them (the servers on Unix sockets).

**Prerequisites**:

- The runner starts the shared test backend, as for `api` (`_SERVER_BACKED_CATEGORIES` in
  `scripts/test_runner/_cli.py`). The run's test port must be free: with the default port, `lsof -ti:6041` must come
  back empty.
- The category does not reseed the database. `search-to-prices` and `brim-e2e` need a created test database,
  `planner-engine` a populated one (it reads a saved EUR/USD rate): `./dev.py test db populate --force` prepares it.

```bash
./dev.py test e2e all                    # the API workflows
./dev.py test front-transaction all      # the browser specs of one domain
./dev.py test all-frontend               # every browser spec
```

## ⛔ Browser specs: verify, never assume

Every spec shares **one database and one backend** with every other spec, at the same time. A spec that assumes it
is alone is not simpler: it is broken, and a run on one worker only hides it. The normative form of the rules is in
`.github/instructions/frontend-testing.instructions.md`; what follows is why they exist.

### 📍 Position

Never `.first()` on an unfiltered locator, never `.nth(0)`, never "the first row". Filter to something **the spec
itself created**, a name carrying a timestamp, and if the table pages, walk the pages until you find it.
`.first()` on an already-filtered locator is fine: it resolves to one element by construction.

### 🔢 Count

`toHaveCount(4)` is a claim about everyone else's data. `toHaveCount(1)` on a locator filtered to your own row is a
claim about yours.

### ⏱️ Time

`waitForTimeout()` is forbidden. It is a bet on machine speed that concurrency loses, and it is the largest source of
dead time in a suite. Wait for the condition that matters, not for the clock:

```ts
// ✘ waits for the field to exist, not to be filled
await page.waitForTimeout(2000);
await expect(input).toBeVisible();

// ✔
await expect(input).not.toHaveValue('');
```

### 📢 When there is nothing to wait for

That is **not** a prompt to find a cleverer selector. If no observable signal says the operation finished, the
**user** cannot tell either: the sleep is the symptom, and the diagnosis is a state of the system that is invisible.

The fix serves both at once: publish the state the component already has.

```svelte
<!-- the list loads in two waves: rows first, then prices per row -->
<div data-testid="assets-page" aria-busy={busy} data-busy={busy ? 'true' : 'false'}>
```

```ts
await page.waitForSelector('[data-testid="assets-page"][data-busy="false"]');
```

**Charts** have the same contract. ECharts emits `finished` when a render pass, animations included, completes, but
nothing in the DOM says so. `attachChartReady()` (`frontend/src/lib/utils/chartReady.ts`) publishes it on the chart
container:

- `data-chart-ready` turns `'true'` after the first render;
- `data-chart-renders` counts completed passes, so a *re*-render (new range, new series) can be awaited without a
  stale `true` letting the reader through too early.

On the spec side, `expectChartCanvas(page, testId)` (`frontend/e2e/fixtures/charts.ts`) asserts the container holds
a **rendered** chart: container and `<canvas>` visible, a non-zero CSS box *and* a non-zero bitmap. Both size checks
run under `expect.poll`, because ECharts attaches and sizes the canvas after mount. A check of the container alone
stays green while ECharts never draws inside it.

!!! warning "A signal can exist and still be lying"

    `ImageEditModal` sets `data-cropper-ready` as soon as the cropper can paint, but the modal keeps **discarding
    change events for another ~500 ms** while it runs its own reset pass. Edits made in that window disappear, for
    the spec and for the user. The state that decides is `data-edit-ready`: wait on it, never on a longer sleep.

    When you write *"extra settle time"*, *"let it load"*, *"wait for X to finish"* in a comment, you have just
    named a state the product does not expose.

### ❓ Questions that hold only at one worker

A red under parallel runs is almost never a write conflict between two specs. It is a spec asking a question whose
answer happens to be stable at one worker:

- *"is it on the first page?"* asked as if it meant *"does it exist?"*: the tables paginate client-side over the
  whole dataset, so a neighbour's row changes the answer.
- *"has it finished?"* asked with `waitForTimeout`: a bet on machine speed that four workers lose.
- *"did the write succeed?"* asked as `response.ok()`: `POST /transactions/commit` answers **200 with a rolled-back
  batch** when a business rule fails, with the ids the rows *would* have had. Check `committed`, and treat a
  per-item `status: "simulated"` as "this row does not exist".
- *"is the row still gone?"* asked by id: in a table without `AUTOINCREMENT`, SQLite reuses the highest rowid as
  soon as it is deleted, so a freed id may already be someone else's row. Assert absence on a marker **you**
  generated.
- *"do I still own this position?"* asked by selling a fixture holding: a neighbour may have consumed it. A test that
  needs a precondition creates it, for example a batch that deposits, buys and sells in one commit.
- *"is this feature supported?"* asked by looking for a section that a capability catalogue gates: the section is
  absent while the catalogue is in flight too. The risk panels publish `data-catalog` (`pending` or `ready`); wait on
  it.

!!! danger "A conditional render driven by a fetch must publish that the fetch landed"

    This is a product defect, not a test defect. Whenever `{#if someCapability}` depends on data that arrives
    asynchronously, **absence has two meanings**, "not supported" and "not loaded yet", and nothing in the DOM
    separates them. Every observer, test or human, then measures network latency and calls it functionality.
    Publish the distinction (`data-catalog`, `data-busy`, a skeleton) and the ambiguity disappears for everyone.

## 🧵 Parallelism

Playwright runs with `fullyParallel: true`: the unit of parallelism is the *test*, not the file. One worker
interleaves tests from many spec files against one backend and one database.

```bash
./dev.py test --workers 4 front-fx all      # the runner sets E2E_WORKERS for Playwright
```

| What | Means |
|------|-------|
| `--workers N` | How many browsers; 1 by default. The backend follows: **one uvicorn worker per two browsers**, never fewer than one (`frontend/playwright.config.ts`) |
| `fullyParallel: true` | Tests are distributed individually; a worker does not own a file |
| `test.describe.configure({mode: 'serial'})` | This block opts **out**, **and says why in a comment** |

For a new area the order is: run it parallel, read the reds, fix them, and only then declare an exception. A
declaration without a run behind it is a guess with better syntax.

Playwright gives the config no way to override a `mode: 'serial'` block. To re-test an exception, comment its
declaration out, run the category, and decide with the result in hand. The variable `E2E_FORCE_PARALLEL` does
nothing but print a warning that says so.

### 🧹 Cleanup under interleaving

A fixture that deletes "everything created since I opened this file" is wrong once workers interleave files: the
same sentence describes **another worker's in-flight rows**, and a repopulate would wipe the database under running
tests. So `e2e/fixtures/playwright.ts` turns transaction hygiene off above one worker. Any new cleanup must do the
same, or delete only ids the test itself created.

### 🔒 When a block stays serial

Staying serial is a legitimate answer, but the second-best one. Each serial block says why in a comment above the
declaration, the frontend twin of the backend catalogue's `exclusive_because`. For example:

- `brokers/multi-user.spec.ts` shares two browser contexts across its tests;
- `transactions/tx-brim-import.spec.ts` parses the same two sample files in every test, and parsing rewrites the
  file's metadata JSON;
- `settings/backup.spec.ts`, `files-backup.spec.ts` and `files-storage.spec.ts` make backups, and the instance builds
  one at a time;
- `files-destructive.spec.ts` and `fx/fx-destructive.spec.ts` hand their disposable rows down the sequence (created
  in one test, deleted in another), with a clean-up net in `afterAll`.

A test that consumes fixture data has an expiry date. Declaring it serial buys time; making it create what it needs
removes the problem. `assets/asset-event-delete.spec.ts` shows the shape: each scenario creates the asset and the
events it deletes, so it runs in parallel and never runs out of rows.

## 🛡️ The CSP collector {: #csp-collector }

Every lane enforces a Content-Security-Policy on the web app's pages, and a managed one also sends a report-only
policy. The browser lists each violation in its console, where nobody reads it. The **collector** turns them into
reds.

`cspViolations` is an automatic, test-scoped fixture of `e2e/fixtures/playwright.ts`, which every spec imports. It
records the violations of the test's pages and fails the test on any that the baseline does not know. Its pure logic
is in `e2e/fixtures/csp.ts` (`cspCollectorEnabled`, `isKnown`, `loadBaseline`).

### 🧾 What it records

- **Every page of the test's context.** Before the test, the fixture adds to the context an init script, which
  listens for `securitypolicyviolation` on `document` in the capture phase, and a binding, `__lfCspViolation`, which
  the listener calls. Every page, frame and navigation of the context is covered; a context the test creates itself
  (`browser.newContext()`) is not.
- **Each violation as the page saw it**, with the URL of its page: `directive` (the effective one),
  `violatedDirective`, `blockedURI`, `sourceFile`, `lineNumber`, `columnNumber`, `sample`, `disposition` (`enforce`
  or `report`), `documentURI` and `page`.
- **At teardown**, one round trip through each open page lets a report still on its way land. Anything recorded is
  attached to the test as `csp-violations` (JSON).
- **The failure**: while the option `cspFailOnUnknown` is on (the default), each violation the baseline does not know
  fails the test, one readable line each: directive, blocked URI, source file and line, page, disposition.
- **Readable by the test.** A test that asks for the fixture gets `cspViolations.list()`, every violation so far,
  and `cspViolations.unknown()`, those the baseline does not know.

### 🛣️ What there is to record, per lane

- **Every lane, self-hosted or managed**, sends the enforced policy on the web app's pages (`web_app_policy()` in
  `backend/app/services/platform/security_headers.py`, see
  [The Content-Security-Policy and Frame Protection](../architecture/security/response-headers.md#managed-headers)). It allows the
  build's inline scripts by their hashes. What the collector records there has disposition `enforce`: what the
  browser really blocked.
- **Where `LIBREFOLIO_CSP_REPORT_ONLY` is on** (the managed profile's default; a self-hosted lane can set it with
  `--lane-setting`, see [Lane Settings](lanes.md#lane-settings)), the pages also carry
  `Content-Security-Policy-Report-Only` with `CSP_REPORT_ONLY_POLICY`, the stricter policy the app aims at. Its
  violations, disposition `report`, are what that policy would block.
- Only `layout/csp-collector.spec.ts` serves documents under a policy of its own: synthetic pages that never reach
  the server.

### 🔌 The kill switch

`E2E_CSP_COLLECTOR=0` in the environment of a run turns the collector off for the whole run: no binding, nothing
recorded, nothing failed. Give it to one run, on its command line:

```bash
E2E_CSP_COLLECTOR=0 ./dev.py test front-utility csp-collector   # the run where the kill-switch test runs
```

Never put it in `.env.example`: a lane's cleanup removes every variable that file documents, so the switch would not
reach Playwright.

The collector's own tests and the cloud smoke, the main specs on a managed lane, are actions of `front-utility`: see
[CSP Collector](front-utility.md#csp-collector) and [Cloud Smoke](front-utility.md#cloud-smoke).

## 📒 The CSP baseline {: #csp-baseline }

`frontend/e2e/csp-baseline.json` lists the violations already known. Each entry has an `id`, a `directive`, the
blocked resource, an optional `sample`, a `reason` and an `owner`. An entry knows a violation of its directive
through these keys:

- `blockedURI`: the violation's blocked URI, equal (`inline`, `eval`, an address);
- `blockedPath`: the path of the blocked address, whole, whatever its origin and query. A blocked URI that is not an
  absolute URL (`inline`, `eval`) never matches it;
- `sample`, optional: the violation's sample, equal. The policy has `'report-sample'`, so Chromium reports the first
  40 characters of a blocked script or `eval`. An entry without `sample` knows the violation whatever its sample.

An entry has exactly one of `blockedURI` and `blockedPath`. The app's own inline scripts need no entry: the policy
allows them by their hashes.

The baseline holds one entry:

| `id` | Matches | The violation |
|------|---------|---------------|
| `cheetah-grid-global-probe` | `script-src`, `eval`, `sample` `(function anonymous(\n) {\nreturn this\n})` (`\n` a line break) | cheetah-grid's bundled webpack probe of the global object, `new Function("return this")()`, inside a `try`/`catch` that falls back to `window`: harmless under the enforced policy, which blocks it. Seen in the BRIM table preview (`files.spec.ts`) |

- **The sample** is the source Chromium reports for `new Function("return this")`: any other `eval` fails a test.
- **Coverage builds** add nothing here: istanbul reaches the global object through `globalThis`, not through
  `new Function`.
- **Its owner**: the entry goes when cheetah-grid stops probing the global object with `eval` (an upgrade, or a
  bundler that rewrites the probe).

The address check of a link needs no entry: it loads an image (`GET /api/v1/auth/address-probe.png`), and `img-src`
is not enforced, see [The Address Check Is an Image](../architecture/security/response-headers.md#csp-address-probe).

The baseline is a ratchet: an entry is added only by a recorded decision, with its reason and its owner, never to
silence a red, and removed by the work that cures it.

### 🚨 When the collector fails a test

1. Read the test's `csp-violations` attachment in the report: each violation with its directive, blocked URI, source
   file, line and page, and for a blocked script or `eval` its sample, the first 40 characters of the code.
2. Fix the page. A real fix changes what the app does (a script moved to a file, a resource served from the app's
   own origin), and the violation is gone.
3. An inline `<script>` in a page of the build is allowed by its hash. The server reads the hashes again whenever the
   build changes (`_BuildScriptHashes` in `security_headers.py`), so a new build needs no restart.
4. An inline event handler (`onclick="…"`) is `script-src-attr`, which no hash covers: listen from the page's script
   instead, as `frontend/static/offline.html` does.
5. The gate `frontend/src/noInlineEventHandlers.gate.test.ts` (Vitest) fails on any inline `on…="…"` attribute in the
   source, `src/app.html` included. Icon fallbacks go through the attributes `data-hide-on-error`,
   `data-fallback-text` and `data-fallbacks`, handled by `frontend/src/lib/features/security/imageErrorFallback.ts`.
6. Add a baseline entry only by a recorded decision: the violation understood, its `reason` written, its `owner` the
   work that will cure it.

`test.use({cspFailOnUnknown: false})` belongs only to a test whose subject is the violations themselves, never to
silence a red. The collector still records and attaches what such a test raises. Three specs use it:

- `e2e/layout/csp-collector.spec.ts`, for its tests that record an unknown violation without failing on it;
- `e2e/layout/page-policy.spec.ts`, in a nested `describe`, for its positive-control test, which raises three
  enforced violations on purpose (`base-uri`, `object-src`, `form-action`) and checks them itself;
- `e2e/files-pdf-offline.spec.ts`, in its own `describe`, for its positive control, which fetches jsDelivr and raises
  an enforced `connect-src` violation.

## 🔍 When a spec fails

Use the **`test-triage`** skill. Its first hypothesis is *"was it the shape of the response?"*: the data was there
but elsewhere, the page held something else, the count differed. **`flaky` is not a verdict.**
