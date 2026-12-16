# 📊 Dashboard charts — shift animation

`GrowthChart` and `AllocationHistoryChart` use **shift animation**: when the period changes, the dates the old and the
new data share slide to their new positions, and new dates appear or disappear smoothly. `GrowthChart`
(`lib/features/dashboard/GrowthChart.svelte`) serves the Dashboard and Broker detail.

The P&L submodes and their ladder axis have a page of their own: [P&L submodes and the ladder](pnl-ladder.md).

---

## 🧩 Requirements {: #shift-animation }

- `xAxis: { type: 'time' }`: ECharts understands temporal coordinates.
- Data as `namedPoint(date, value)` → `{name: date, value: [date, val]}`.
- Partial `setOption` on data-only updates: each series is sent as `{name, data}` only, with no full option rebuild.
- Full `setOption` only when something the partial update cannot express has changed (table below).

ECharts performs a shift animation when it recognises part of the old data in the new data, and it matches the points
by the `name` property of each one (the ECharts developers' explanation).

```typescript
// echartsAnimationConfig.ts
export function namedPoint(date: string, value: number | null) {
    return {name: date, value: [date, value]};
}
```

## 🔀 Partial or full update

`renderChart(forceFullXAxisRebuild = false)` in `GrowthChart.svelte` picks one of the two paths:

```typescript
// GrowthChart.svelte — renderChart(forceFullXAxisRebuild = false)
const renderedModeKey = viewMode === 'pnl' ? `pnl:${pnlSubmode}` : viewMode;
const masked = shouldMaskAmount();
const seriesData = buildChartUpdateSeries(isDark, activeData, logicalRange.startDate);
const seriesKey = seriesData.map((series) => series.name).join('\u0000');
const shape = shapeOf(activeData);
const needsFullInit =
    forceFullXAxisRebuild ||
    lastRenderedMode !== renderedModeKey ||
    lastRenderedDark !== isDark ||
    lastRenderedMasked !== masked ||
    lastRenderedSeriesKey !== seriesKey ||
    lastRenderedShape !== shape;

if (needsFullInit) {
    // Axes, tooltip, legend, series: setOption(option, CHART_FULL_UPDATE_OPTS)
    applyFullOption(isDark, buildFullSeries(isDark, seriesData), zoomWindow);
} else {
    // Data only, {name, data} per series: setOption({...}, CHART_SERIES_UPDATE_OPTS)
    updateChartData(activeData, isDark, zoomWindow, false, logicalRange.startDate);
}
```

| Full rebuild trigger | Why the partial update is not enough |
|---|---|
| `renderedModeKey` | The mode (`eur`, `pct`, `pnl`) and, in `pnl`, the submode: the series *type* changes (line, candlestick, bar), which `{name, data}` cannot express. |
| `isDark` | Colours are set once, in the full option. |
| `masked` | The privacy toggle: ECharts caches the axis labels, so the tick formatter has to run again. The tooltip formatter reads the flag on every hover. |
| `seriesKey` | The names of the series last drawn, in order. A broker that joins, leaves or is swapped under the P&L line changes the list; from `{name, data}` alone ECharts would keep the old series and their legend entries. |
| `shape` | The line shape, `shapeOf(entry)` = `effectiveLineShape(getGlobalLineShape(), isStepData(entry))`: the global shape (`segments`, `steps`, `spline`), with `steps` drawn as `segments` on data that is not step data. `step` and `smooth` are set when a series is created, so going from steps to a coarser resolution, or back, rebuilds the series; `updateChartData` does the same check. |
| `forceFullXAxisRebuild` | The x-axis leaves its compact layout (a narrow container widening on resize). |

The two flag sets differ on purpose:

- `CHART_SERIES_UPDATE_OPTS = {notMerge: false, replaceMerge: ['dataZoom']}`. `series` must **not** be in
  `replaceMerge` here: the partial update sends only `{name, data}`, and replacing the matched series would drop the
  type and styles set by the full option, leaving a blank chart.
- `CHART_FULL_UPDATE_OPTS = {...CHART_SET_OPTION_OPTS, replaceMerge: ['series', 'xAxis']}`.

A resolution switch (daily ↔ weekly/monthly, chosen from the zoom) goes through the partial path without animation,
after hiding the tooltip, unless the line shape changes with it: then `updateChartData` applies the full option.

## 🗂️ Where GrowthChart's code lives

The component keeps everything reactive. What it computes lives in modules of the same folder, which hold no state and
see the component only through their arguments:

| File | Holds |
|---|---|
| `GrowthChart.svelte` | Props, state, the `$derived` inputs and the memo of each aggregation, zoom handling, the ECharts lifecycle (`renderChart`, `updateChartData`, `applyFullOption`, which works out the axis policy and the ladder plan and has `buildGrowthFullOption` build the option) and the template. `buildChartUpdateSeries` and `buildFullSeries` are thin wrappers that pass the view on screen to the series module. |
| `growthChartData.ts` | The `AggregationInputs` type and `alignFlowToDates` (flows aligned to the days); the buckets (`buildBucketInfos` for the cascade of Abs, % and the P&L line, `buildLadderBuckets` for the ladder of Candles and Income); their reductions (`aggregateMetric`, `aggregateFlowMetric`, `aggregateCandleMetric` and their `ladder*` counterparts); one entry per resolution or rung (`buildResolutionData`, `buildLadderData`); the zoom-window geometry (`buildZoomWindow`, `cascadeIndicesAt`, `ladderIndicesAt`). |
| `growthStepInputs.ts` | `buildAggregationInputs`, which maps the raw sources to one value per day (the private `eurValuesOf`, `pctValuesOf`, `brokerSeriesOf`, `candlesOf`), and the witness-day helpers (`witnessDays`, `bucketEndDays`, `rungWitnessDays`). |
| `growthChartOption.ts` | `buildGrowthFullOption`, the full option: the grid, the tooltip (its formatter asks the view for the entry on screen at hover time), the legend (the reference slot left out), the zoom, the time axis or the ladder's category axis, the value axis and the series. The component works out the axis policy, the grid inset and the ladder plan, and hands them in with the `scope` the colour roles are read in. |
| `growthCandleLadder.ts` | The rules of the candle-width ladder: the rungs (`CANDLE_WIDTH_ORDER`) and where Income opens, `offeredCandleWidths` (which rungs the measured plot can draw), `nearestOfferedWidth` and `reconcileCandleWidth`, which takes the state the component keeps (the pressed rung and its two pending flags) and returns the next one. |
| `growthChartRange.ts` | `clampGrowthLogicalRange`, which clamps the logical zoom range to the dates. |
| `growthChartSeries.ts` | What each view draws: `buildGrowthUpdateSeries` (the `{name, data}` of the partial update) and `buildGrowthFullSeries` (every series with its type and style, for the full option), with `splitBySign`, `toCandlestickPoint` (the `'-'` gap), `findReferenceTotalPnl` and `PNL_REFERENCE_SERIES_NAME`. |
| `growthChartTooltip.ts` | `buildGrowthTooltip`, the HTML ECharts shows on hover, built from a `GrowthTooltipView` the formatter assembles on every hover (entry on screen, mode, labels, translator, currency); amounts are masked under privacy. |

## 🗂️ Where AllocationHistoryChart's code lives

The same split: the component keeps the state (the caches of the datasets, the sorted steps, the zoom, the observers) and the
ECharts lifecycle; two modules of the folder hold what it computes.

| File | Holds |
|---|---|
| `allocationHistoryData.ts` | The rows per resolution (`buildDailyDataset`, `buildAggregatedDataset`), the range a zoom shows (`visibleRangeFromDataZoom`, `bucketCountsForRange`) and the dataZoom of a range (`buildDataZoomOption`). The steps come in as arguments. |
| `allocationHistoryOption.ts` | The option: one stacked area per category (per family on the type dimension), colours, labels, the tooltip of a day, the axes. It reads a view the component builds at each render; what a tooltip reads when it is shown (the resolution, the line shape, the pointed day) is a getter in it. The colour roles are read on the chart's own element (`scope`). |

The zoom debounce all the charts use (the lot charts, the Growth chart and this one) is `components/charts/resolutionSyncTimer.ts`; the sum of a tooltip's members and the
«Remaining (N)» row are `sumOf` and `buildRemainderRow` of `echartsTooltipHelpers.ts`.

**The one rule: an aggregation reads its data only through `AggregationInputs`.**

- Each memo (`resolutionCache`, `ladderCache`) is keyed on the identity of the `aggregationInputs` `$derived` object,
  which Svelte rebuilds whenever one of its members changes.
- So a new input is added to that object and to the `AggregationInputs` type, never passed as one more argument. The
  other arguments are the memo's keys: the resolution or rung, and `today` for the ladder.
- An input that bypasses the object does not invalidate the memo, which keeps returning entries computed before it
  changed.

## 🗂️ Where PerformanceChart's code lives

The component keeps the state (the narrow layout, the hovered row on a narrow screen, the context menu), the observers and the
ECharts lifecycle; five modules of the folder hold what it computes. They read a view the component builds
(`optionView()`): values as they stand when the option is built, and getters for what changes while ECharts paints.

| File | Holds |
|---|---|
| `performanceChartRows.ts` | The row types, how a position or an effect becomes a row (largest mover first, a section row between them), the two slots of a row on a narrow screen, the x axis bound, the outermost component of a stack side. |
| `performanceChartLabels.ts` | The money and tick formats, the net label (with its return only when it fits), the captions, the colours of a signed amount and of a category, the rich-text label of an axis row. |
| `performanceChartTooltip.ts` | The tooltip of a row, and its position (above the point, inside the view, above the bottom of the scrolling window). |
| `performanceChartSeries.ts` | The stacked bars and the four custom series (hovered row, section divider, net labels, mobile row header). |
| `performanceChartOption.ts` | The whole option: grid, axis pointer, tooltip, both axes and the series. |

Every colour read passes the chart's container (`scope`), so a colour role keeps the scope of the chart it is drawn in.

## 📆 Weekly and monthly points {: #weekly-and-monthly-points }

The code calls the daily, weekly and monthly resolutions of the time-axis views (Abs, % and the P&L `line` submode) the
*cascade*.

- **Where a point stands.** `buildBucketInfos` stands each weekly or monthly point on the last day of its bucket that the
  history holds, the day its aggregated value comes from (`aggregateLineSeries` keeps a bucket's last point): the
  calendar end of a whole period, the last day with data of the period still running.
- So the line reaches the latest data and the axis ends on that day, never on a Sunday or a month end still to come.
- **Why the window is kept in time.** On a time axis ECharts maps a dataZoom percent linearly to time over the drawn
  extent, not to a point index. The two agree only while the points are evenly spaced, which the running period's
  point, or a gap in the history, breaks.
- **Reading the window.** `getLogicalRangeFromChart` turns the percents into days from the first point
  (`cascadeDayOffsetsOf`) and widens the window to the points at or outside its edges (`cascadeIndicesAt`), so a partly
  visible period is never lost.
- An edge within 0.1 day of a point (`ZOOM_EDGE_SNAP_DAYS`) stands on it, which absorbs float and DST error.
- **Writing the window.** `buildZoomWindow` writes the percents the same way, in days over the drawn span. The ladder
  keeps index percents on its category axis, each edge rounded to the nearest bucket as ECharts snaps it
  (`ladderIndicesAt`).

## 🗓️ Tooltip dates {: #tooltip-dates }

The tooltip headers of `GrowthChart`, `AllocationHistoryChart` and the broker lots' `LotComparisonChart` write every day
in the interface locale, never as a raw ISO date.

- All three write the day with the shared formatters of `lib/utils/core/formatAxisDate.ts` (*1 Oct 2026* in `en-GB`,
  *Oct 1, 2026* in `en-US`).
- On their time axes, `chart.tooltip.valueAt` under a weekly or monthly point prints the point's own day.
- A weekly header (`chart.tooltip.weekRange`) runs from the bucket's first day up to that day (`bucketSpanUpTo`,
  `priceChartHelpers.ts`, as in `PriceChartFull` and `CandlestickChart`).
- A whole week or month ends on its bucket end; the one still running, or the one the series stops inside, ends on its
  last day with data, never on a day still to come.
- `LotComparisonChart` reads that day from the hovered point (`tooltipBucketInfo`, `lotComparisonChartHelpers.ts`).
- The ladder header names the whole calendar period instead ([Edges of the series](pnl-ladder.md#ladder-edges)).

## 🙈 Privacy redraw {: #privacy-redraw }

- The render runs inside `tick().then(…)`, where reading a store registers no dependency. So the render `$effect` reads
  `shouldMaskAmount()` itself: toggling privacy re-runs it, and the changed `masked` value forces the full rebuild.
- The y-axis ticks mask the digits and keep the sign outside the mask and the compact suffix inside it.
- The value axes of the Dashboard charts, the lot charts and the coupon calendar write their ticks through
  `lib/components/charts/valueAxisTicks.ts`: the compact form of the interface language with exact digits, and a
  blank label on an edge computed from the data.
- The price axis of the asset and FX charts (`formatPriceAxisTick`) takes that compact form from a thousand on; below it
  it writes two decimals, and up to four under one.
- Tooltip amounts go through the chart's own `fmtCurrency` (the currency code, then `maskFormattedNumber`), so the code
  and the sign stay readable.
- The Abs composition rows (assets at cost, returns, capital) print `—` at zero, masked or not.

The general rule is in [ECharts formatters](../../state/app-state/privacy-masking.md#privacy-echarts).
