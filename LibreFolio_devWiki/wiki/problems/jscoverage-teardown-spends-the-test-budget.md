---
title: "Under coverage and load, collecting the JS coverage at teardown ran out the after-hooks slot: the fixture had no budget of its own (V-28)"
category: problem
status: resolved
date: 2026-10-13
tags: [testing, e2e, playwright, coverage, fixtures, timeout, load, workstream-r, workstream-v, release-1.2, release-1.5]
related:
  - sources/r-full-run-coverage-2026-10-12
  - problems/vitest-red-only-when-measured
---

# Problem: the coverage collection inside the test's budget

## Symptom

In R's full run with coverage ([[sources/r-full-run-coverage-2026-10-12]]), 15 of the 29 E2E reds were tests that had passed their steps and timed
out while their JS coverage was being collected. They exist only with `--coverage js` and under load; run alone, they
pass.

## Root Cause

The `jsCoverage` fixture collects the coverage in its teardown and has no `timeout` of its own. *Corrected on
2026-10-13* (V, checked in Playwright 1.61's source): such a teardown does not count against the 30 s of the test's
body, but against the after-hooks slot — also 30 s, and shared with `afterEach`. That is why R's failing durations
read as the body plus 30 s. Under load, the collection runs that slot out.

The slot is also shared with the other fixtures' teardowns.

## Solution

V-28 (`69b9c3cd0`, 2026-10-13, train 87): the fixture declares its own budget, `{scope: 'test', auto: true,
timeout: JS_COVERAGE_TIMEOUT_MS}` with `JS_COVERAGE_TIMEOUT_MS = 120_000`. Its teardown now has a slot of its own: a
collection that is really too slow fails by name, «Fixture "jsCoverage" timeout of 120000ms», instead of eating the
after-hooks.

The proof, at one worker with a delay injected into the collection and then removed: without the cure
«Tearing down "jsCoverage" exceeded the test timeout of 30000ms»; with it, green, and the delay ran its full 35.0 s.
Under load, `--fresh-run --coverage js --workers 4 front-fx all` was green: 103 E2E, no teardown timeout, the longest
test 9.6 s.

*Note (2026-10-14, R's final run on `2a48d6529`)*: 0 reds, but at an average load of 8.9 against 37.9 on 12/10 —
the cure is proven at normal load only; a run under high load is backlog C-82.

## The second time (release 1.5, 25/12/2026): the read itself was slow

The full measured run gave timeouts at the 30 s of the test's body, in tests that take 22–25 s there. Measured on one spec: 68 s
per test with three workers against 16.5 s without the measure, and 41–44 of them were the read of the counters alone.

- **Cause.** The page returned `window.__coverage__` as an object. Playwright copies a returned object value by value, and checks each
  value against its `SerializedValue` schema twice, when it sends it and when it receives it: 33 MB of counters took 25 s and about
  1.6 GB in the worker. The same data as **one string of JSON** took 2 s (`daf4d400a6`): `readCoverageInPage` returns the text,
  `parsePageRead` reads it.
- **The test's own time** still grows under coverage (instrumented bundle, server under Python coverage), so a measured run gives
  each browser test 90 s more, and only a measured run (`COVERAGE_EXTRA_TIME_MS`, `b0a32ff82a`).
- **Not done:** the browser's cache on during the tests, 1.5x on a test's second page load. The guard of the update check
  installs a route, and a route turns the cache off.

**Proved on the whole measured run** (25/12/2026, 14:30-20:00, 2,186 browser tests, three workers): no test ran out of time in the
read or in the fixture's teardown. One page read took 0.2 s at the median and 0.5 s at the 95th percentile. The run had reds of other
causes, the slower server under Python coverage among them; each is green in the measured reruns of 26/12, group by group. The
whole run has not been repeated since.

## Prevention

A fixture that does slow work in its teardown needs its own `timeout`: without one it borrows a slot that belongs to
every after-hook of the test, and fails in someone else's name.

Big data leaves a page as one string, parsed on this side: never as an object handed back by `page.evaluate`.

## Source files

| Role | Path |
|------|------|
| The `jsCoverage` fixture | `frontend/e2e/fixtures/playwright.ts` |
| The read of the counters | `frontend/e2e/fixtures/js-coverage-sink.ts` |
| The test timeout | `frontend/playwright.config.ts` |
| R's report (§3.2) | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/38_postReleaseBacklog/report-R-full-run-coverage-20261012.md` |
| V's lot (V-28) | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/46_dataQualityE2E/plan-phase00DataQualityE2E.prompt.md` |
| Developer docs | `mkdocs_src/docs/developer/test-walkthrough/coverage-model/playwright-fixture.md` |
