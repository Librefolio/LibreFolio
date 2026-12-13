# 📖 Reading the Reports

A coverage report is a map of the code the tests reached, not a grade. This page says what the numbers can and
cannot tell you, and how `coverage-report` ranks the untested code worth a test.

---

## 🗺️ What the numbers mean

!!! tip "Coverage is a map, not a grade"

    There are **no blocking thresholds**. Svelte 5 compiles templates into closures: the remap is reliable about
    *"was this component reached"* and much less so about *"is line X covered"*.

    On the defects found during beta testing, coverage would have flagged roughly half — the ones caused by code
    that never ran. It says nothing about code that runs and is simply wrong.

### 🎭 What the E2E level counts, and what it misses

- **Only what runs while the test runs.** The fixture reads the page at the end of the test. Work the page goes on
  doing in the background after that — such as the second wave of the Assets page or the price processing pool — is
  not counted. The number stays close to what the tests exercise.
- **Counts before a full navigation are lost.** `window.__coverage__` lives in the document: a full navigation
  (`page.goto`; `login()` itself navigates) starts the counters again, and the fixture reads them once, at the end.
  The hits of a page before its last full navigation are never counted twice, but sometimes not at all; another test
  often covers the same lines.

The second limit is accepted: without a floor the number is a note, and «a little below the truth» does no harm. It
is the first thing to fix the day the frontend's percentage becomes a target.

!!! example "A test that navigates twice"

    A test opens the FX page, which runs 100 lines, then calls `page.goto` to the Assets page, which runs 60 lines.
    The fixture reads 60 lines: the FX page's 100 are counted only if another test ends on that page.

!!! tip "Running under coverage doubles as a slow-environment stress test"

    Python instrumentation slows the backend down enough to turn latent races into deterministic failures. A spec
    that passes without `--coverage` and fails with it is worth investigating: it has usually found a real timing
    bug, not a measurement artefact.

---

## 🕳️ Finding the gaps

An HTML report tells you the percentage. It does not tell you *which* untested code is worth a test.
`coverage-report` does — for a percentage, read [the summary](quotable-run.md#the-numbers) instead.

Run these from the checkout root:

```bash
./dev.py test coverage-report --lang js --summary            # counts by category
./dev.py test coverage-report --lang js --category js_store  # the detail of one category
./dev.py test coverage-report --lang js --priority high --json
```

- **One analyser, two languages.** With `--lang py`, or without `--lang` on a backend JSON, it analyses the
  **backend** with the same filters and output modes.
- **The JS input** is picked automatically: `combined`, then `e2e`, then `unit-combined`, whichever exists. `--input`
  points elsewhere.
- **The backend input** is a JSON report of the database you want:

```bash
pipenv run coverage json --data-file=.coverage_data/backend -o .coverage_data/cov_report.json
./dev.py test coverage-report --input .coverage_data/cov_report.json
```

### 🏷️ JS categories

A file takes the first category whose rule matches, in this order (`classify_category_js()` in
`scripts/coverage_js.py`):

| Category | Covers |
|---|---|
| `JS_INFRA` | `src/lib/workers/`, `src/lib/types/`, and any path holding `debug` |
| `JS_CHART` | `src/lib/features/signals/` — signal overlays and chart building |
| `JS_FEATURE` | the rest of `src/lib/features/` — AI export, import wizard, risk, asset grouping |
| `JS_STORE` | `src/lib/stores/` — shared client state |
| `JS_API` | `src/lib/api/`, `src/lib/services/` |
| `JS_ACTION` | `src/lib/actions/` |
| `JS_I18N` | `src/lib/i18n/` |
| `JS_UTILITY` | `src/lib/utils/` — pure functions, the cheapest to test |
| `JS_ROUTE` | `src/routes/` — pages and layouts |
| `SVELTE_UI` | any other `.svelte` file — component blocks |
| `JS_OTHER` | everything else |

!!! warning "Two things to know about the JS numbers"

    **Svelte components have no function names.** The compiler turns markup into closures, so entries appear as
    `block@142` — the line, which is what you need to find the code anyway. `.ts` files keep their real names, which
    is why the `JS_UTILITY` and `JS_STORE` sections are the most readable and the best place to start.

    **Statements are attributed by line range.** istanbul does not record which statement belongs to which function,
    so a nested closure is counted both for itself and for its parent. Use the numbers to *rank* untested code by
    weight, not to quote a percentage.

---

## 🔗 Related

- 🧾 **[The Quotable Run](quotable-run.md)** — the numbers to quote
- 🎭 **[The Playwright Coverage Fixture](playwright-fixture.md)** — how the E2E level is read
- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
