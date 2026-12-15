# 📅 Responsive date axis {: #responsive-date-axis }

`lib/components/charts/responsiveXAxis.ts` (`buildResponsiveXAxisPolicy()`) decides how many date labels fit and how
they read, in the interface locale (`uiLocale()`) unless a `locale` is passed. Two neighbouring labels never read the
same (pinned in `chartCoreHelpers.test.ts`).

---

## 🧭 Which charts use it {: #date-axis-consumers }

| Axis | Charts |
|---|---|
| Category | `PriceChartFull` (asset and FX detail, with its `CandlestickChart`) and `LineChart` (the **Chart Settings** preview and the risk charts; the asset and FX cards draw it through `PriceChartCompact`, date axis hidden) |
| Time | `GrowthChart` in its time-axis views (the Candles and Income ladders plan their own labels: [The ladder axis](pnl-ladder.md#the-ladder)), `AllocationHistoryChart` and the broker lots charts (`LotWacPriceChart`, `LotComparisonChart` and `LotGanttChart`, which pass their own padding) |

When a chart goes back from compact to wide, its consumer rebuilds the whole option, or merges
`categoryAxisLabelPatch()` on a zoom, so compact-only keys such as `alignMaxLabel` do not linger.

## 📏 Compact or wide {: #compact-or-wide }

- **The test.** The usable width is the chart width minus `horizontalPadding`, 64 px by default. The axis turns compact
  when that width is under 480 px, or leaves fewer than 24 px per point.
- **How many labels.** A compact axis keeps 2 to 12 labels, one per 48 px on a time axis or per 56 px on a category
  axis. A time axis gets that count as `splitNumber`; a category axis with more points gets an `interval` that spreads
  them.
- **Compact labels.** `axisLabel` turns on `hideOverlap`, `showMinLabel` and `showMaxLabel`, sets `rotate: 0` and
  carries the formatter.
- A category axis also gets `alignMaxLabel: 'right'`: the forced last label ends at its tick instead of spilling past
  the chart's right edge on a phone.
- A time axis does not: ECharts ranks time labels by tick level before hiding overlaps, so a month or year tick next to
  the edge would win, and the end label, pulled inward, would be the one hidden. Its charts make room for the label
  instead ([Right inset](#right-inset)).
- The first label needs no alignment: it spills at most into the y-axis labels, inside the chart.
- **Wide labels.** No `axisLabel` overrides, only the `formatter`, which the consumers apply in both modes: ECharts' own
  labels are English on a time axis and raw ISO dates on a category one.

## 🔍 Zoom on a category axis {: #category-zoom }

- An optional `visibleCount`, how many points a zoom leaves visible, replaces `values.length` in the compactness test
  and the `interval`. Without it, every value counts.
- `visiblePointCountFromZoom()` reads the count from a `dataZoom` event or a `{start, end}` window, never from
  `getOption()`, which deep-clones the whole option.
- `categoryAxisLabelPatch()`, the `axisLabel` merged with `setOption`, puts `interval: 'auto'` first, so no merge keeps
  the previous window's step. It gives the compact keys back their ECharts defaults once the window is wide.
- `LineChart` and `CandlestickChart` merge it when a gesture pauses for `ZOOM_LABEL_SETTLE_MS` (120 ms),
  `PriceChartFull` in its 200 ms `scheduleResolutionRecompute()`. Resizes and full renders count the visible window too.
- `zoomedAxisLabels.ts` writes the patch: `respaceCategoryLabels(chart, {width, dates, visibleCount})` builds the category
  policy, merges it lazily and returns whether it is compact. The three charts keep what differs (when it runs, how the
  window is counted) and call it.
- Time axes need none of it: ECharts spreads their `splitNumber` ticks over the visible extent.

!!! example "Counting the zoomed window"

    On the whole series, 365 daily points in 800 px get `interval` 33, which leaves a 34-point zoom only its edge
    labels. Counted on that window, `interval` is 2.

## ➡️ Arrow markers {: #arrow-markers }

On a category axis an overlay signal may end in an arrow (`markerStart`/`markerEnd: 'arrow'`), aimed along the line's
on-screen slope, which a zoom, a pan or a resize can change.

- `updateArrowRotations()` (`lineChartHelpers.ts`) reads `getOption()`, so it re-aims the arrows once a gesture or a
  resize pauses, in the settle that re-spaces the labels; a `dataZoom` event or a `ResizeObserver` callback re-arms
  that settle instead.
- A full render re-aims them at once, after restoring the zoom.
- It writes the series back only when an arrow turns by more than `ARROW_ROTATE_EPSILON_DEG` (0.01°), so the stability
  pass after a first draw and the settle after a redraw write nothing if no arrow moved.
- `noteArrowMarkers()`, called right after each full render (`setOption(option, true)`), records whether that option
  draws an arrow. On a chart without one (most charts), `updateArrowRotations()` returns before `getOption()`.
- It reads the option afresh on every call, so its write-back, which carries every series' colours, never brings back
  those from before a theme switch or a chart-colour change.

Pinned in `LineChart.test.ts`, `PriceChartFull.test.ts`, `lineChartHelpers.test.ts` and `chartCoreHelpers.test.ts`.

## 📐 Right inset {: #right-inset }

On a time axis, compact or wide, the axis ends on the last day of the data or of the zoom, and ECharts centres that
day's label on its tick, so half of it overhangs the plot's right edge. `grid.containLabel: true` reserves the labels'
height, never that overhang: on a phone the last label would be cut.

- `timeAxisGridRight()` takes the chart's `width`, the axis `values`, the `locale`, the grid's `base` right edge and a
  `measure` function, and returns the grid's `right`.
- That is half the widest label the axis can draw, rounded up, plus 2 px, when that is wider than `base` (px, or a
  percentage of `width` as ECharts reads it). Otherwise it is `base` itself, so a desktop keeps its percentage and
  follows its own width.
- `containLabel: true` stays.
- **Not `outerBounds*`.** ECharts 6's `outerBoundsMode: 'same'` with `outerBoundsContain: 'axisLabel'` is not used: it
  estimates the label room once, before `hideOverlap` picks the ticks that survive. On a narrower plot it cuts labels
  that are whole and loses first labels, and `containLabel: true` ignores the `outerBounds*` keys.
- **The price** is a narrower plot on a phone (about 13–15 px in the dashboard charts, 4–5 px in `LotComparisonChart`),
  so sometimes one label fewer. `hideOverlap` may still hide the end label when the previous tick sits too close: a
  missing label, never a cut one.

### 🔤 Inset candidates

`timeAxisLabelCandidates` (cached for up to 16 locale-and-range keys) takes the widest label over every text
`buildTimeAxisFormatter` ([below](#time-axis-labels)) can write, compact or wide, on an axis whose data runs from the
first to the last of `values`:

- the two end days in the endpoint format (day and month, plus the two-digit year when the range crosses a calendar
  year);
- the label of each local midnight from the day before the first to the day after the last, since zoom can put the
  axis edge on any day of the data and ECharts widens a one-day extent by a day on each side;
- past 366 days, every day of a leap year (2024) stands in for the calendar, except 1 January, which adds the year of
  each real one in range.

In `en-GB`: *15 Jul* on a day other than the 1st, *2026* on 1 January, both *Aug* and *1 Aug* on another 1st. Measured
before the render, the inset is conservative: equal to, or a few px wider than, what ECharts draws.

### 📏 Measuring

- `axisLabelMeasure(chart, fontSize)` gives the `measure`: the width `echarts.format.getTextRect()` returns in the font
  of `axisLabelFont(chart, fontSize)`.
- That font is the chart model's `textStyle.fontFamily` or, before a first option, ECharts 6's own default
  (`sans-serif`, `Microsoft YaHei` on Windows).
- It is lazy on purpose: the font is resolved at the first measure and `echarts.format` read only inside the call, so a
  test that mocks ECharts without `format` still mounts a chart that measures nothing.

### 🧭 Who takes the inset

Three of the time-axis charts take the right inset.

- **`GrowthChart`** (`base: '4%'`, 14 px labels) computes it in its time-axis views only; the ladders keep `'4%'`, as
  their plan keeps the outermost labels inside the canvas.
- It computes it in the full option, in the partial update (new dates are new labels, so the inset travels with the
  axis they are drawn on) and on resize, since `'4%'` stands for other pixels at another width.
- The resize applies it at once, not lazily, because `syncPlotGeometry()` reads the grid that call lays out.
- **`AllocationHistoryChart`** (`'4%'`, 14 px) computes it with every option it builds and on resize (`lazyUpdate`).
- **`LotComparisonChart`** (`base: 18` px, 12 px labels) computes it on its axis date range (`xAxisRange`, else the
  series' own) only when it builds the option: a px base does not follow the width.
- `LotWacPriceChart` and `LotGanttChart` keep a fixed 18 px (`GRID_RIGHT_PX`).

## 🏷️ Label text {: #label-text }

### ⏰ Time axis {: #time-axis-labels }

`buildTimeAxisFormatter`:

- A label names the tick ECharts places, not the length of the period, so ticks a week apart read *8 Aug*, *15 Aug*
  (in `en-GB`), never *Aug Aug*.
- A day tick reads *15 Jul*, and 1 January *2026*. The 1st of another month reads *Aug* when the ticks are months (tick
  level 0), *1 Aug* when it is a month boundary among day ticks.
- A tick off local midnight gets no label: it would repeat a day already on the axis.
- When compact, with the end labels forced on, the first and last data points keep their day, plus a two-digit year
  when the range crosses a calendar year. The midnight of a last day that ends mid-day gets no label.

### 🗂️ Category axis {: #category-axis-labels }

`buildCategoryAxisFormatter`:

- A compact axis labels one point every `interval + 1`.
- Month names stand alone only when every two neighbouring labels fall in different months; otherwise a label reads day
  and month.
- The two-digit year appears where it changes from the previous label, and on the first and last point when the data
  crosses a year.
- A label off the regular grid (the last point, or one moved by zoom) keeps its day.
- A wide axis has no `interval`: ECharts picks the labels, so each carries what it needs: the month for monthly data,
  the day otherwise, the year whenever the data crosses one.
