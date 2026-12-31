# 📈 Lots Analysis — The Charts

Three charts read the panel's state: `LotWacPriceChart` (Block 1, price and cost basis), `LotGanttChart` (Block 2, lot
life and custody) and `LotComparisonChart` (Block 3, value and return of the selection). Block 1 and Block 2 share the
panel's zoom.

Each component keeps its state, its ECharts instances and its axis; data, series and tooltips sit in modules beside it
(`lotWac*.ts`, `lotGantt*.ts`, `lotComparison*.ts`). What the three do the same way (the line shape the user chose, the time axis' plan) is in
`lotChartResolution.ts`, and the debounce after a zoom is `components/charts/resolutionSyncTimer.ts`; a price per unit is written on the asset's quote scale
through `quoteBaseScale` (`lib/utils/core/quoteBaseScale.ts`) and `scaleUnitPrice` (`lotWacPriceChartHelpers.ts`).
The income markers (the «|» on the day a distribution was paid, its tooltip and its event type) are in `lotIncomeMarkers.ts`:
the WAC chart and the comparison chart read alike (one colour per type, the growth chart's `INCOME_EVENT_COLORS`; the date with its year;
the amount with its sign) and each decides only where its markers sit. A lot's name, «Lot 15/03/24» or «Short 15/03/24», is one
function, `lotNameLabel(date, direction, t)` in `lotChartShared.ts`, for the tooltips and legends of all three charts, with the lot translator type.

## 📈 `LotWacPriceChart` {: #lot-wac-price-chart }

This chart is the **price / cost-basis** view of the selected asset.

- It draws broker WAC lines, cumulative WAC, market price, transaction markers, income markers, and lot performance
  bubbles.
- It draws the cumulative line (**Combined**, dashed) only when `broker_wac_history` spans two or more brokers and
  `cumulative_wac_history` is not empty.
- It applies `quoteBaseQuantity` scaling so WAC and opening-unit-price values align with market quotes on bond-like
  assets.
- It supports **Abs / %** mode and **Auto / From 0** Y-axis behavior in absolute mode. The toggle labels come from
  `chart.viewAbsoluteShort` (`Abs`) and `chart.viewPercentageShort` (`%`); the uppercase `ABS` in the source is only the fallback for a
  missing key.
- It uses bubble click for lot selection and marker double-click for cross-component selection jumps.

### 💹 The market price line

The line reads `marketPriceHistory`, the analysis' `market_price_history`: the asset's price, as steps, whatever lots
are open. So the line runs across the days with no open lot and stays with a `FAILED` analysis.

- `marketPriceLine()` (`lotWacPriceChartHelpers.ts`) turns the points it receives (the witness days of the steps, see
  [Histories are steps](data-flow.md#histories-are-steps)) into one point a date, in date order.
- A repeated date keeps its first point, and a price it cannot read keeps its date with a `null` value, a gap in the
  line.
- Those points draw the line — a segment that ends on an `estimated` point is dashed — and count in the axis dates and
  in the point count that decides «No data available».
- Their prices, read at or before a date, anchor each bubble's connector on its lot's opening day and set the height of
  an income marker.

A new `marketPriceHistory`, like new WAC histories, resets the resolution.

### 🫧 Bubble size

Each bubble is sized by a mode-dependent metric: in **Abs** the lot's `open_quantity`, or its `original_quantity` once
closed; in **%** its opening value (`original_cost`).

`lotBubbleRadius()` maps the square root of that metric, between the smallest and the largest rendered bubble, onto
`LOT_BUBBLE_MIN_RADIUS`–`LOT_BUBBLE_MAX_RADIUS` (7–22 px), and uses the midpoint when every bubble has the same metric.

## 🗂️ `LotGanttChart` {: #lot-gantt-chart }

This chart is the **custody topology** and **life-cycle** view.

- It renders each lot as one or more custody lanes using custom ECharts series.
- It creates child lanes for transfer branches and connects them with elbow lines.
- It exposes invisible DOM hit targets (`lot-gantt-segment-{lotId}`) over canvas bars for accessibility and E2E
  interaction.
- It gives every event marker a tooltip — see [Marker tooltips](#gantt-marker-tooltips).
- It keeps its time window synchronized with Block 1, but owns the **Open / Closed** toggle UI.

### 💬 Marker tooltips {: #gantt-marker-tooltips }

Every marker (▲ `BUY`, ▼ `SELL`, ◆ `TRANSFER`, + `ADJUSTMENT_IN`, × `ADJUSTMENT_OUT`, │ `SPLIT`) shows a tooltip on
hover, tap or keyboard focus: what happened (the event's label), the date, the quantity (masked by `maskableQuantity`
in privacy mode) and the broker.

**Pure helpers** (`lotGanttChartHelpers.ts`, Vitest in `lotGanttChartHelpers.test.ts`):

- `markerLabelKind(event)` gives the label kind of a `lot_events` row: `TRANSFER_IN` / `TRANSFER_OUT` at the scope's
  edge, the row's own `TRANSFER_DEPART` / `TRANSFER_ARRIVE` for an internal leg — an arrival has its own label key,
  not the departure's —, else `null` (the marker kind's own label, through `eventMarkerLabelKey()`).
- `ganttMarkerEvent(row)` turns a row into a `GanttMarkerEvent`. A row at the scope's edge keeps only its own broker:
  its source and destination ids are dropped, so the partner broker is never named.
- `ganttMarkerTooltipBlocks(events, deps)` builds one block per event — the label as title, then **Date**,
  **Quantity** (unsigned: the title says which way the units went) and the broker rows (below).
- `groupMarkerEvents(entries)` keeps one glyph per kind, lane and day, in first-appearance order, and gives each the
  events of its whole point (same lane, same day, any kind), so two events on one point are listed together instead of
  the second being dropped.
- `markerTooltipHtml(blocks, theme)` writes the tooltip, every text escaped, blocks apart by a divider.

**The broker rows.** An internal transfer reads **From** / **To**; the side a row does not carry is left out, never
guessed, so an arrival row that names no origin shows only **To**. A transfer that left and arrived on one day has both
rows, each with both ids (see [A Transfer That Leaves and Arrives the Same Day](../../../../backend/transactions/lots_analysis_service/transfers.md#same-day-transfer)).
Anything else reads **Broker**.

**Hit targets.** `computeMarkerOverlayRects()` draws one invisible, focusable button per marker point
(`lot-gantt-marker-{lotId}`, with `data-date` and `data-kinds`), rendered after the segment targets so it sits above
them. The segment targets (`OverlayRect`) cover the markers on their edges, so without it the canvas never sees their
hover.

**Tooltip wiring.**

- `showMarkerTooltip()` dispatches `showTip` on the `__event-markers` series, whose `tooltip.show` is `true`.
- The chart's formatter tells that series from `__segments` by `params.seriesName`, and `activeTooltipSeries` tells
  `reassertActiveTooltip()` which of the two to re-show.
- The markers come from the response's `lot_events` only (`buildExplicitEventMarkers()`): kind, ratio and quantities
  are the backend's, and nothing is deduced from the segments.

**Clicks.** As on a bar: a click selects the marker's lot (`toggleLotSelection`), a double-click goes through
`onRowDoubleClick`.

## 📊 `LotComparisonChart` {: #lot-comparison-chart }

This chart is the **selection-dependent economic comparison** view.

- `value` mode shows only the aggregated economic stack (`openValue`, `proceeds`, `income`, comprehensive total,
  opening value).
- `return` mode shows aggregate return plus per-lot lines when at least two lots are plotted.
- It consumes only the second fetch (`VALUE_HISTORY`, `RETURN_HISTORY`), which keeps the heavy history payload scoped
  to the current lot set ([Data flow](data-flow.md#selection-fetch)).
- It reuses income `|` markers in both modes.

### ➖ The net line {: #net-line }

Each mode has one more line for the lots together, dashed: what is left after the fees and taxes the backend allocates to
each lot (`allocated_fees`, `allocated_taxes` of a `VALUE_HISTORY` point). No single lot has one.

- `aggregateNetPoints()` (`lotComparisonChartHelpers.ts`) sums the costs of the lots per day, and their value, P&L and
  return after them. The return is `selectionReturn` over the net gains, as in the table's footer, never a mean of the
  lots' `net_total_return`.
- `drawnNetPoints()` (`lotComparisonData.ts`) decides whether there is a line, and with it the legend entry and the
  tooltip rows: some day has a fee or a tax (one that cannot be valued counts), and some net figure is known.
- **An unknown day is a gap.** The other lines drop a point they do not know, so ECharts joins its neighbours; the net
  line keeps the day with a `null`. `evesOfUnknownNet()` adds the day before to the witness days, or a step line would
  stop at its last step, days too early.
- The legend writes the short `brokers.lots.netLine`, so it fits a phone; the tooltip writes the full name, after the
  fees and the taxes, always in money.
- When a lot is estimated at cost the comprehensive value is dashed already, and its net line is dotted.
