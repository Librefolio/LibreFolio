---
title: "One host for the life of a chart, one module that imports ECharts"
category: concept
status: stable
date: 2026-12-24
tags: [frontend, charts, echarts, svelte, runes, bundle, gates, release-1.5]
related: [concepts/echarts-chart-gotchas, decisions/chart-details-box-pinned-on-click, decisions/first-load-weight-lazy-parts, concepts/page-logic-in-state-factories, concepts/premise-gate-keyed-by-content, sources/release15-frontend-2026-12]
---

# Concept: one ECharts host, one ECharts module

## Definition

Until 1.5 each chart component wrote its own 25–30 lines around ECharts: create, observe the size, follow the theme,
signal «ready», dispose. Two shared pieces hold that now.

**The host**, `createEChartHost(options)` in `echartHost.svelte.ts`, owns the life of one chart. Call it while the component
initialises: it registers its own `onMount`. The component keeps only its option and calls `host.draw(element, apply)`.

- It creates the chart at the first drawing, with the shared theme, pixel density and language, and creates it again if the
  element was replaced.
- `host.dark` and `host.colorsRevision` are runes: a `$derived` or an `$effect` that reads them redraws.
- `setup` runs once per instance for the chart's own handlers, and what it returns runs when the instance is disposed.
- `apply` returns `false` when it drew nothing (an empty state): the first-render stability pass then waits for the first
  real drawing.
- `host.watch(element)` is for a chart that cannot draw yet, because its tab is hidden or its dialog is still opening.
- Every chart gets the pinned details box without asking ([[decisions/chart-details-box-pinned-on-click]]).

**The module**, `components/charts/echarts.ts`, is the only file that imports ECharts' values. It registers `echarts/core`
with just the series, components and renderer the charts use, and passes the interface language to each new chart.

## Traps

- **A part not registered draws an empty chart, and Vitest cannot see it**: the unit tests run on the whole library
  (`src/__mocks__/echartsCore.ts`). Whoever uses a new series type or option component adds it to the list; the gallery
  and the browser tests are the check.
- `grid.containLabel` lives outside the core in ECharts 6: it needs `LegacyGridContainLabel`, or the axis labels are cut.
- With `verbatimModuleSyntax`, `import {type X} from 'echarts'` keeps an empty import of the whole library. The form is
  `import type {X} from 'echarts'`; the gate refuses the other.
- The language is read when a chart is created: a chart already on screen keeps its own month names until it is created
  again. The texts the app writes (axis formatters, tooltips) follow a language switch at once.
- Three registered components (`GraphicComponent`, `DatasetComponent`, `AriaComponent`) are used by no chart: their removal
  is left for a later release.

## Where It Applies

Every chart component of the app: price, dashboard, lots, risk, planner, maps. A new chart starts from the host, never from
`echarts.init`.

## Examples

`PriceChartFull.svelte` (options, `setup`, measure mode that turns the pin off) and `GeographyMap.svelte` (redraws by hand).

## Source files

| Role | Path |
|------|------|
| The host | `frontend/src/lib/components/charts/echartHost.svelte.ts` |
| The one importer of ECharts, with the registered parts | `frontend/src/lib/components/charts/echarts.ts` |
| Import gate | `frontend/src/echartsImport.gate.test.ts` |
| The whole library for Vitest | `frontend/src/__mocks__/echartsCore.ts` |
| Examples | `frontend/src/lib/components/charts/PriceChartFull.svelte`, `frontend/src/lib/components/charts/GeographyMap.svelte` |
