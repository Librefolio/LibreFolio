---
title: "Splitting a large page: state and its functions move together, into a factory"
category: concept
status: stable
date: 2026-12-24
tags: [frontend, svelte, runes, refactor, architecture, testing, release-1.5]
related: [concepts/svelte5-runes, concepts/large-modal-split-into-state-modules, decisions/code-reorder-1-4-pure-moves, concepts/one-echarts-host-and-one-echarts-module, concepts/characterisation-test-latch, sources/release15-frontend-2026-12]
---

# Concept: page logic in state factories

## Definition

The asset, FX, table and transaction components had grown to thousands of lines. Release 1.5 split them along one pattern: a
piece of **state and the functions that write it** move together to a module `x.svelte.ts` that exports `createX(deps)`.

- `deps` are getters and setters of the component's state (`dateStart: () => dateStart`), so the module always reads the
  live value and a `$derived` or `$effect` in it tracks as the component's own would.
- The factory returns getters for what the template shows, and functions the page uses by their bare names.
- Pure calculations go to a plain `.ts` beside it, tested without Svelte.
- When many modules share one large component's state, `createStateContext(fields, helpers)` builds one object of accessor
  properties; each module declares only the part it uses. The transaction form and the bulk editor work this way.

## When not to split

**When the bridge is larger than what moves.** The asset page's chart load and the asset form's save were left in place at
first: about 35 to 40 getters and setters for 215 to 330 lines, on the code whose order of requests, or whose writes,
matter most. The chart load moved later, once its tests existed. A line count is not a goal.

## Traps

- A getter copied into a plain variable or destructured freezes its value. Functions may be destructured, values may not.
- The translator is a dependency read at use (`deps.t()`): taken once, texts stay in the language of the mount.
- **Component CSS is the main risk when markup moves**: a scoped rule stays behind with the old file. The style moves with
  its markup, or becomes `:global(:where(…))` at the same specificity.
- Tests that read a component's **source text** pass on nothing once the text moves: extend them to the new modules.
- Two file names that differ only by case become one on macOS and Windows; a gate refuses them.
- `knip` does not see a dynamic import in a test: an export kept for tests carries the `@readByTests` tag.

## Proving that a split changes nothing

Function bodies stay identical, moves go in commits of their own, and for charts a temporary test mounts the old component
(from Git) beside the new one on a fake ECharts, then compares options, tooltips and DOM after the same gestures. It is
deleted afterwards. A bug found on the way is fixed in a separate commit.

## Where It Applies

Asset and FX pages, list and detail; `AssetModal`; `DataTable` and its filters; the transaction form and bulk editor; the
import wizard. The panels both detail pages share are in `features/detail-chart/`. The work around it is summarised in
[[sources/release15-frontend-2026-12]].

## Examples

`assetDetailChartLoad.svelte.ts`, `fxListRates.svelte.ts`, `dataTableState.svelte.ts`, `stateContext.ts`.

## Source files

| Role | Path |
|------|------|
| Shared context | `frontend/src/lib/utils/core/stateContext.ts` |
| Asset page, chart load | `frontend/src/lib/features/assets/detail/assetDetailChartLoad.svelte.ts` |
| Asset list, live prices | `frontend/src/lib/features/assets/list/assetListLive.svelte.ts` |
| FX list, rates | `frontend/src/lib/features/fx/list/fxListRates.svelte.ts` |
| FX page, sync | `frontend/src/lib/features/fx/detail/fxDetailSync.svelte.ts` |
| Table state | `frontend/src/lib/components/table/dataTableState.svelte.ts` |
| Panels of the two detail pages | `frontend/src/lib/features/detail-chart/DetailChartSection.svelte` |
| Bulk editor, link to the form | `frontend/src/lib/features/transactions/bulk/bulkFormBridge.svelte.ts` |
| Names differing by case (gate) | `frontend/src/caseOnlyNames.gate.test.ts` |
