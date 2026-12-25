---
title: "Vitest red only when it measures the coverage: a namespace that became undefined, a console line written after the end"
category: problem
status: resolved
date: 2026-12-25
tags: [testing, vitest, coverage, istanbul, echarts, mocks, release-1.5]
related:
  - problems/jscoverage-teardown-spends-the-test-budget
---

# Problem: the unit tests are green, and red with `COVERAGE_JS=1`

Two causes, found on 25/12/2026 while preparing the release coverage. Neither was a defect of the app.

## 1. `import * as X` with `export {X}` gives `undefined`

**Symptom.** 21 tests of the chart helpers red, always, and only when measured: `echarts` was `undefined`.

**Cause.** The charts' module imported the library as a namespace, called `use(…)` on it, and exported the same name. Under istanbul's
instrumentation in Vitest that export is left undefined. The production build was never touched.

**Solution** (`99e2e14ae0`). One re-export, and the named import for what the module itself calls:

```ts
import {use} from 'echarts/core';
export * as echarts from 'echarts/core';
```

The weight of the bundle does not change (+489 bytes compressed over the whole app).

## 2. Every test green, and the run ends in error

**Symptom.** 37,325 tests passed, exit code 1: «Closing rpc while "onUserConsoleLog" was pending», under a file of the risk panel.

**Cause.** The test mounted a panel and stood in for one of its four reads. The other three went to a server that is not there, failed after
the test had ended, and the app wrote the failure to the console while Vitest was closing the worker. It takes a loaded
machine to see it: alone, the file is green and silent.

**Solution.** Two steps:

1. `cfdf606831`: the test stands in for the whole API client, so nothing is left in flight.
2. One rule for every test, because about twenty other files let a request out: a setup file makes a request that no test stands in for
   fail at once, as with the server off. It cannot end after its test any more.

The rule found a defect of the app within minutes. `ensureBrokersLoaded()` resolves also when its request fails, so a menu that caught
the error never saw one, and told the user that they own no broker. A test had passed only because it was faster than the failure.

## Prevention

- A component test answers **every** read of what it mounts, not only the one it checks.
- After an `ensure…Loaded()` of a shared store, an empty list is not «none»: ask the store whether it was read.
- To see what a test leaves in flight: wait a few seconds in `afterEach`, after `cleanup()`, and print the console calls.
- Before a coverage run of hours, run the whole Vitest once with `COVERAGE_JS=1`: 15 minutes that show both kinds of red.

## Source files

| Role | Path |
|------|------|
| The charts' module | `frontend/src/lib/components/charts/echarts.ts` |
| The library in the tests (`vi.mock` reaches it) | `frontend/src/__mocks__/echartsCore.ts` |
| The rule: no request leaves a unit test | `frontend/src/__tests__/noNetwork.ts` |
| The test that asked the network | `frontend/src/lib/features/risk/riskWholeBroker.test.ts` |
| Coverage settings | `frontend/vitest.config.ts` |
