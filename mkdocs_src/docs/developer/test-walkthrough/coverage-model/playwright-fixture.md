# 🎭 The Playwright Coverage Fixture

The E2E level of JS coverage is collected by one Playwright fixture: after every test it reads the instrumented
build's counters from the browser, and each worker keeps their running sum in one file. This page says how it reads,
how it sums, and what it costs.

---

## 🎬 What happens after each test

`frontend/e2e/fixtures/playwright.ts` is a **barrel**: every spec imports `test` and `expect` from it instead of from
`@playwright/test`. It adds an `auto` fixture, `jsCoverage`, that steps aside unless `COVERAGE_JS=1`. The instrumented
build counts by itself, so most of the job happens in the teardown:

1. **Read every page** of the test's browser context with `readCoverageInPage`; a page that has already closed is
   skipped. The fixture hands each page the files the worker already holds (`knownHashes()`: path → the build's
   `hash`).
2. **The page answers** with **counters alone**, as arrays, for the files the worker knows and the test touched. For
   any other file — unknown to the worker, or of another build — it answers the full istanbul object, zeros included:
   a file that never ran still belongs in the denominator. The answer is **one string of JSON**, parsed in the worker:
   Playwright checks and copies a returned object value by value, about fourteen times slower on a first read.
3. **Add to the worker's sum**, held by the worker-scoped fixture `jsCoverageSink`
   (`frontend/e2e/fixtures/js-coverage-sink.ts`). No file is written per test.

```mermaid
sequenceDiagram
    participant T as test teardown
    participant P as page
    participant S as jsCoverageSink
    T->>S: knownHashes()
    T->>P: readCoverageInPage(known)
    P-->>T: one JSON string: counters, full objects for new files
    T->>S: addLight(...)
    S-->>S: write worker file every 20 tests
```

### 🚪 Before a page leaves its document

A full navigation throws the counters away with the document, so they are taken first. Each read sets them to zero, so
no hit counts twice.

| Who navigates | Who reads the counters |
|---|---|
| The test: `goto`, `reload`, `goBack`, `goForward`, `setContent`, `close` | The fixture, before the call goes on |
| The app: `location.assign`, a plain link, a reload of its own | The page itself: a script of the fixture hands them over at `beforeunload` and `pagehide` |

- **The read is not the test's time.** What a call waited is added to the test's limit.
- **Nor a wait's.** A `waitForResponse`, `waitForRequest` or `waitForEvent` armed before the call, with a `timeout` of
  its own, gets the same time back.

### 📦 What a page holds

`window.__coverage__` is keyed by source file, not by bundle chunk, and holds the statement, branch and function maps
of every module the page loaded. Its positions are those of the module as Vite transformed it; each entry carries the
sourcemap back to the source (`inputSourceMap`), which the report script follows
([JS Coverage Collection → detail 3](js-collection.md#remap-before-merge)).

### 🪶 The light read

The full object of a module is mostly what never changes: its statement, function and branch maps and the
`inputSourceMap` with the sources inside. So a worker reads it in full once, on its first test (about 33 MB on the
instrumented build), and after that only counters: about 0.7 MB per test.

When no page exposes `window.__coverage__` and the build has no instrumentation sentinel, the fixture warns once per
worker that nothing will be collected — the case of Playwright launched by hand against a plain build.

---

## 💾 One file per worker

The sum is written to `frontend/coverage-js/e2e-raw/worker-<parallelIndex>-<pid>.json`: every 20 tests that brought
counters (`FLUSH_EVERY_TESTS`), and once more when the worker stops.

- **Atomic writes.** Each write goes to a `.tmp` file renamed over the old one, so a kill mid-write leaves the previous
  sum whole. The report skips a file it cannot parse and counts it in its `summary.json`.
- **What can be lost.** Playwright stops a worker normally after a failed test and after its last one, and both run
  the final write. Only a worker killed outright (out of memory, or force-killed) skips it, and loses at most the
  tests since its last write.

### 🧲 Absorbing dead workers

A new worker **absorbs the files of dead workers** that held its `parallelIndex` before it: it merges them into its sum
and deletes them once its own file, which now contains them, has been written. A file whose pid is still alive is never
touched.

Playwright replaces a worker after every failed test, and a run may launch several Playwright invocations, so a run can
start many worker processes. With absorption it still leaves about one file per parallel slot.

??? info "A kill between the write and the deletion"

    A worker killed in the instant between writing its file and deleting the absorbed ones would count those tests'
    hits twice. Hit counts change; covered and total do not.

---

## 🧮 How the sum equals istanbul's merge

The sink keeps each module's fixed parts once and its counters as arrays, added index by index. It rebuilds full
istanbul objects only when it writes, so the file and the report keep their format.

- **The reference** is istanbul's own `CoverageMap.merge`, which the report still uses. It keys every item by its
  **position**, so two items at one position are one item to it (the last one's count wins), and the keys are
  renumbered — from a file's second slice on, never for a file seen once.
- **The sink replays exactly that fold.** A slice whose layout differs (another build of the module) goes through
  istanbul's merge itself.
- **Held to it by a test.** `frontend/e2e/layout/js-coverage-sink.spec.ts` compares the sink with istanbul's merge on
  the same slices, duplicate positions and two hundred seeded sequences included.
- **Checked on a real run.** `LF_COV_COMPARE=1` runs a second, full sink, fed from the same reads, into
  `coverage-js/e2e-raw-full/`. Then, in `frontend/`, the command below must find 0 differences.

```bash
node scripts/js-coverage-probe.mjs compare coverage-js/e2e-raw-full coverage-js/e2e-raw
```

---

## 🧠 Worker memory

With the counter sum and the light read, a worker's memory does not grow with its life, so a frontend category is one
Playwright run, with or without JS coverage. Measured on a whole coverage run (2,186 tests, 3 workers, 25/12/2026): the
heap peaked at 443 MB and the process at 650 MB. The page read took 0.2 s per test at the median, 0.5 s at the 95th
percentile.

---

## ⏱️ Stopwatches

`LF_COV_TIMING=1` makes the fixture write one line per test into
`coverage-js/timing/worker-<parallelIndex>-<pid>.jsonl`: `evaluate_ms` (the page read), `payload_bytes`, `merge_ms`,
`flush_ms`, `rss_mb` and `heap_mb`. Without the flag nothing is measured and nothing is serialised a second time.

Run this in `frontend/` to print, per field, the mean, the median, the 95th percentile, the total and the maximum:

```bash
node scripts/js-coverage-probe.mjs timing coverage-js/timing
```

---

## ⌛ The collection's own time budget

`jsCoverage` is registered with `timeout: JS_COVERAGE_TIMEOUT_MS` (120 s).

- **Why a slot of its own.** A fixture without a `timeout` has its teardown charged to the slot Playwright gives the
  test's after-hooks: the test timeout again, 30 s, shared with every `afterEach` and every other teardown. Under load
  the collection overruns it, and a passing test goes red with *Tearing down "jsCoverage" exceeded the test timeout of
  30000ms*.
- **What it gives.** The test keeps its whole budget, and a slow collection fails under its own name: *Fixture
  "jsCoverage" timeout of 120000ms exceeded during teardown*.
- **Why 120 s.** Four times the 30 s, and still short enough for a hung `page.evaluate` to fail instead of holding the
  worker.
- **Set unconditionally.** Without `COVERAGE_JS` the teardown returns at once and the slot can never fire, so every run
  exercises the registration the coverage run relies on.

The test gets more time too, only with `COVERAGE_JS=1`: 90 s (`COVERAGE_EXTRA_TIME_MS`) on top of its limit, whether the
limit is the 30 s of the configuration or one the test sets with `test.setTimeout`.

- **Why.** The instrumented app is slow: after the sign-in every page load brings 55 MB of code instead of 13. A limit must
  tell a test that hangs from a slow page.
- **Why a fixture of its own**, `coverageTime`. Playwright applies `setTimeout` to the time slot that is running, and
  `jsCoverage` has its own: set there, the 90 s would lengthen the collection, not the test.

---

## 🔗 Related

- 🧪 **[JS Coverage Collection](js-collection.md)** — the build, the unit level and the report script
- 📖 **[Reading the Reports](reading.md)** — what the E2E level counts, and what it misses
- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
