---
title: "A click or a tap keeps a chart's details box in place"
category: decision
status: resolved
date: 2026-12-22
tags: [frontend, charts, echarts, tooltip, touch, accessibility, release-1.5]
related: [concepts/one-echarts-host-and-one-echarts-module, concepts/echarts-chart-gotchas, problems/tooltip-click-pins-over-modal, problems/modal-layers-escape-and-backdrop, sources/release15-frontend-2026-12]
---

# Decision: the pinned details box

## Context

A chart's tooltip follows the pointer, so its content could not be read at ease, compared or scrolled; on a phone it went
away with the finger. The developer asked for a click that keeps it (2026-12-22).

## Options Considered

1. **ECharts' `triggerOn: 'click'`** — rejected: it takes the hover away.
2. **Switching `triggerOn: 'none'` and `alwaysShowContent` while pinned** — rejected from reading the code: a chart that
   redraws from scratch loses the setting, and the pinned content stops updating, so amounts would stay readable after the
   privacy mode is turned on.
3. **Holding the events back before they reach ECharts** — chosen. The chart's option is never touched, so redraws, new
   data and the theme work as before.

## Decision

`attachTooltipPin` listens on the chart's element in the capture phase. While a box is pinned, pointer moves stop there.
The host attaches it to every chart ([[concepts/one-echarts-host-and-one-echarts-module]]); a gate checks that no chart is
left out.

- **Pin**: click or tap on a point. The box gets a green outline; there is no ✕.
- **Move**: click another point.
- **Release**: click the same point again (within 8 px), an empty spot, outside the chart, or `Esc`, which stops there and
  closes nothing else. A drag, a zoom, two fingers, a resize or a legend change release it too, because the point moves
  from under the box. The wheel releases it only where it zooms the chart.
- **Never in measure mode**, where a click already has a meaning.
- Hit targets drawn in HTML over a chart, such as the bars of the lots timeline, use the same rule through `hit()`.

## Consequences

- The pin reads two private parts of ECharts, the tooltip's element and its view. A test on the real library guards them:
  an ECharts update that moves them turns it red.
- ECharts' canvas layer listens to mouse and touch events, not pointer events: both families must be held, and the mouse
  events a browser makes up after a touch must be ignored for a moment.
- `isTooltipPinned(element)` tells the timer that hides a tooltip after a touch to leave a pinned one alone.
- «A click elsewhere moves the box» is a constant (`CLICK_ELSEWHERE_MOVES`): the developer's answer did not word that case.

## Links

- [[problems/modal-layers-escape-and-backdrop]] — one Escape closes one layer

## Source files

| Role | Path |
|------|------|
| The pin | `frontend/src/lib/components/charts/echartsTooltipPin.ts` |
| The outline | `frontend/src/lib/components/charts/echartsTooltipPin.css` |
| Its tests, on the real library | `frontend/src/lib/components/charts/echartsTooltipPin.test.ts` |
| Every chart has it (gate) | `frontend/src/lib/components/charts/tooltipPinCharts.gate.test.ts` |
| Where it is attached | `frontend/src/lib/components/charts/echartHost.svelte.ts` |
| HTML hit targets | `frontend/src/lib/features/brokers/lots/LotGanttChart.svelte` |
