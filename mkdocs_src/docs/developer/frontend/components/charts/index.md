# 📈 Charts

LibreFolio's charts are ECharts instances wrapped in Svelte components, under `lib/components/charts/` and the feature
folders. These pages explain how they animate, where their settings live, and the rules every chart follows for its
axis, its text and its tooltips.

## 🎞️ Two animation strategies

| Charts | Strategy |
|---|---|
| Dashboard: `GrowthChart`, `AllocationHistoryChart` | **Shift animation**: when the period changes, shared dates slide and new dates appear or disappear |
| Detail pages: `LineChart`, `CandlestickChart`, `PriceChartFull` | **Instant rendering** (`animation: false`), the old data kept on screen until the new arrives |
| `AllocationPieChart` | **Segment morph**: ECharts matches the slices by `name` and animates the arcs |

## 📚 Pages

- 🎞️ **[Animation basics](animation.md)** — the shared animation config, DOM persistence, stale-while-revalidate,
  `TweenedValue` and the KPI bars.
- 📊 **[Dashboard charts](dashboard-charts.md)** — shift animation, `GrowthChart`'s partial and full updates, its
  modules, weekly and monthly points, tooltip dates, the privacy redraw.
- 💹 **[P&L submodes and the ladder](pnl-ladder.md)** — the `line`, `candles` and `income` submodes and the
  category-axis ladder of calendar rungs.
- 🔍 **[Detail page charts](detail-charts.md)** — instant rendering, Prices and Rolling Return on the asset and FX
  pages, where the chart state lives, page and comparison sync.
- 📏 **[Measure mode](measure-mode.md)** — `MeasurePanel` wired to the chart, the single-day rule, the cursor.
- ⚙️ **[Chart settings and axis scales](chart-settings.md)** — the settings store, axis ranges, the modal's preview,
  baseline colour, the three views and the rolling return on the cards.
- 📡 **[Signals and comparison series](signal-rendering.md)** — the one renderer of saved signals and the one loader of
  comparison series.
- 📅 **[Responsive date axis](date-axis.md)** — compact or wide labels, zoom, arrow markers, the right inset, label text.
- 🔤 **[Chart text and tooltips](text-and-tooltips.md)** — the flag font, pixel density, tooltip escaping and their
  guards.
- 🥧 **[Pie charts and the world map](pie-and-map.md)** — the two-ring allocation pie, the shared world map, pointing
  from a table.
