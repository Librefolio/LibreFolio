# 🧪 JS Coverage Collection

The frontend's own code is measured with **istanbul** at both levels: Vitest's istanbul provider for the unit tests,
and an istanbul-instrumented build for Playwright. This page follows the data from the tests to the three reports.

---

## 🔁 From the tests to the reports

```mermaid
flowchart LR
    V["Vitest<br/><small>istanbul provider</small>"] --> U["unit/category-n/<br/>coverage-final.json"]
    P["Playwright<br/><small>window.__coverage__</small>"] --> R["e2e-raw/<br/>worker-slot-pid.json"]
    U --> UC["unit-combined/"]
    R --> E["e2e/"]
    UC --> C["combined/"]
    E --> C
```

Paths are relative to `frontend/coverage-js/`.

- **While the tests run**, each level only writes JSON files: one per Vitest process, one per Playwright worker
  holding the sum of that worker's tests. They play the role `.coverage.<pid>` files play for Python before
  `coverage combine`.
- **After the run**, `_finalize_js_coverage()` (`scripts/test_runner/_coverage.py`) calls
  `frontend/scripts/js-coverage-report.js` once per arrow into a report.
- **The script** merges its inputs with `istanbul-lib-coverage` — same file, same statement map, hit counts summed.
  It writes a `coverage-final.json`, an HTML report, a console summary and a `summary.json`.
- **`summary.json`** holds lines, branches, statements and functions as covered / total, and the input files it read
  and the ones it could not parse. The run's summary reads it.
- **`combined/`** is built from the two level reports, and only when both exist; with a single level, that level's
  report is the final one.

### 🧩 The moving parts

| File | Role |
|------|------|
| `frontend/vite.config.ts` | E2E level — `vite-plugin-istanbul` instruments the build when `COVERAGE_INSTRUMENT=1` |
| `frontend/vitest.config.ts` | Unit level — Vitest's istanbul provider (`@vitest/coverage-istanbul`), on when `COVERAGE_JS=1` |
| `frontend/e2e/fixtures/playwright.ts` | The `jsCoverage` fixture — reads `window.__coverage__` after every test |
| `frontend/e2e/fixtures/js-coverage-sink.ts` | The worker's running sum of those reads, written to one JSON per worker |
| `frontend/scripts/js-coverage-report.js` | Merges, remaps and filters its inputs into one report |
| `scripts/test_runner/_frontend_common.py` | `_ensure_frontend_build()` — builds the instrumented frontend, and checks that it is |
| `scripts/test_runner/_coverage.py` | Wipes `frontend/coverage-js/` before the run, builds the three reports after it, checks every piece and writes the summary (see [The Quotable Run](quotable-run.md)) |
| `frontend/scripts/js-coverage-probe.mjs` | Test infrastructure, no report: `timing` reads the collection's stopwatches, `compare` holds two directories of worker files to each other |

The Playwright side has a page of its own: [The Playwright Coverage Fixture](playwright-fixture.md).

---

## 🧹 Nothing survives from one run to the next

`_clean_js_coverage_dirs()` deletes the whole `frontend/coverage-js/` at the start of every run that collects JS
coverage (`--coverage js` or `all` on a `front-*`, `all-frontend` or `all` suite).

- **Why.** The counters belong to the build that produced them: istanbul's statement maps follow that build's
  instrumented sources, so data kept across a rebuild would add old counts onto statements that have since moved.
- **When it cannot.** A directory that still cannot be deleted after three attempts stops the run, rather than let it
  report stale data.

---

## 🧭 Why istanbul at both levels

Chromium's V8 coverage reports an **empty branch map** for a Svelte template: on a component with a single `{#if}`
exercised from both sides, V8 sees no branch where istanbul sees two. istanbul instruments the source before the
Svelte compiler rewrites it, so every `{#if}`, `{:else}` and `{#each}` is in the count, not only the `<script>`
blocks.

With istanbul at both levels, the unit and E2E numbers count the same thing, so the combined report means one
question, not an average of two.

---

## 🧪 The unit level: one report per Vitest process

- **Switched on by the environment.** `provider: 'istanbul'` in `frontend/vitest.config.ts`, with
  `enabled: process.env.COVERAGE_JS === '1'`. The runner exports the variable once and every Vitest it launches
  inherits it, so no command line carries `--coverage`.
- **What it measures.** `src/**/*.{js,ts,svelte}` minus the test files, `__tests__/`, `__mocks__/` and `app.d.ts`.
- **When it writes.** A `json` report at the end of every process, of a process with a red test too
  (`reportOnFailure: true`).
- **More time.** With `COVERAGE_JS=1` a hook has 60 s and a test 30 s (`hookTimeout`, `testTimeout`), 10 s and 5 s
  otherwise: a hook that loads a component compiles and instruments everything it imports.
- **One directory per launch.** A run launches Vitest once per frontend category, or once per action with
  `--no-consolidate`; in a shared directory each process would delete the previous one's report. So the runner names
  a directory per launch, `coverage-js/unit/<category>-<n>/`, through `LF_VITEST_COVERAGE_DIR` (`vitest_env()` in
  `scripts/test_runner/_coverage.py`).
- **Recorded.** The run's ledger records each directory, so the end of the run can tell a group that wrote nothing
  from one that never ran.

---

## 🔍 Four non-obvious details

### 1. The build must really be instrumented — and the runner checks

`vite-plugin-istanbul` installs itself only for `vite serve` unless told otherwise, so `vite.config.ts` sets
`forceBuildInstrument: true` (and `checkProd: false`). Without it, `vite build` produces an ordinary bundle and the run
measures nothing while still reporting success.

So `_ensure_frontend_build()` does not trust the flag. It builds with `COVERAGE_INSTRUMENT=1` and Node's heap raised
to 8 GB — instrumenting all of `src` with sourcemaps does not fit the default. Then it looks for the `__coverage__`
global in the chunks under `frontend/build/_app/immutable/`, and stops the run when it is missing. A build that
failed is not tried again by the next category of the same run: the sources have not changed, so it would fail the
same way.

The run makes this build once, at its start, like every run with a server
([the run's build](../runner_architecture/shared-backend.md)). The categories after it build nothing, and a
build that fails ends the run before any test.

!!! note "The coverage data is written as one JSON string"

    The plugin puts each file's coverage data — one location per statement, function and branch arm, plus the
    `inputSourceMap` — at the top of the module as an object literal. That literal is most of the instrumented text,
    and Rollup keeps every module's syntax tree until the bundle is written: as a literal, the client build does not
    fit in the 8 GB heap.

    `withCoverageDataAsJson` (`frontend/scripts/coverage/coverage-data-as-json.mjs`) rewrites it as
    `JSON.parse("…")`: the same data, in one node. The positions inside the data belong to the source and do not move.
    The module's own lines do, so the instrumented build writes no bundle sourcemaps; the reports never read them.

### 2. The kind of build is recorded beside it

The frontend auto-build reuses any build whose sources have not changed, and timestamps cannot tell an instrumented
build from a plain one. So a verified instrumented build gets a sentinel, `frontend/build/.coverage-instrumented`.

- **A mismatch forces a rebuild, in both directions.** A coverage run never measures a plain build, and a normal run
  never tests an instrumented one (the sentinel goes with it).
- **The test server rebuilds the same kind.** Under `COVERAGE_JS=1`, `playwright.config.ts` also passes
  `COVERAGE_INSTRUMENT=1` and the larger heap to its `webServer`.
- **Never shipped.** `scripts/docker/check_frontend_build.sh` fails the image build when it finds the sentinel.

### 3. Each level is remapped before the levels meet {: #remap-before-merge }

`vite-plugin-istanbul` runs after the rest of the Vite pipeline (`enforce: 'post'`), so its counters are positioned in
the *transformed* module. Vitest's provider remaps before writing. istanbul matches statements by position; two
coordinate systems do not line up, so it **appends** instead of merging.

`js-coverage-report.js` therefore, for each input on its own:

1. follows the `inputSourceMap` its entries carry (a no-op for the unit level, already remapped);
2. re-keys every file to its frontend-relative `src/…` path — the remapper returns absolute paths, the unit level
   relative ones, and two keys for one file merge into neither;
3. drops the followed map, so that a report can be fed back in.

Only then do the levels meet. `combined/` is built from the two level reports rather than from the raw data again:
re-reading it would repeat minutes of sourcemap work.

!!! example "One file, two positions"

    A utility file has a docblock of 30 lines. The E2E level puts its first statement at line 2, in the transformed
    module; the unit level puts it at line 32, where it is in the source. Unremapped, the combined report holds both,
    and the file has twice its statements.

!!! danger "How a broken merge looks"

    The report still generates, lists every file and shows plausible percentages. The symptom is in the denominator:
    with a unit level of 80,000 statements and an E2E level of 30,000, a combined total of exactly 110,000 means
    files are being appended, not merged — every file both levels measured counted twice, and a percentage lower
    than the truth. If you change the merge, compare the totals the script prints.

### 4. A file nobody loaded counts once {: #never-loaded }

Every category of unit tests lists all the sources, also the ones it never loads, at zero. Vitest compiles those
apart, and a Svelte component then has other branches than the copy that ran.

- **Loaded by at least one category**: the script leaves out the copies at zero. Merged, they would add branches no test
  can run (2,173 on nine categories, on 25/12/2026).
- **Loaded by none**: one copy counts, all at zero. The file stays in the denominator.

### 5. Only `src/` carries counters

- **The build.** The plugin instruments `src/**/*` with the `.js`, `.ts` and `.svelte` extensions, skips
  `node_modules`, and leaves out the debug-only Designer Lab (`src/lib/dev/designer-lab/**`,
  `src/routes/designer-lab/**`).
- **Vitest.** It measures `src/**/*.{js,ts,svelte}`, by extension, so a stray file in `src/` such as a `.DS_Store` is
  never instrumented: it would end the run on a `SyntaxError`.
- **The report script.** It still filters every input: only keys that normalise to `src/…` are kept, and test files,
  `__tests__/`, `__mocks__/` and the generated API client `src/lib/api/generated.ts` are dropped.

The generated client is crossed on every call, so it is covered by construction: it would lift the percentage without
anyone having tested anything.

---

## 🔗 Related

- 🎭 **[The Playwright Coverage Fixture](playwright-fixture.md)** — how the E2E level reads and sums its counters
- 📖 **[Reading the Reports](reading.md)** — what the JS numbers mean
- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
