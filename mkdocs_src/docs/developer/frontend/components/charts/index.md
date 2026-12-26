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

## 🧱 Two modules every chart goes through {: #chart-modules }

Under `lib/components/charts/`:

- **`echarts.ts`** is the only module that imports ECharts' values. It registers the series types and the components the
  charts use, and gives ECharts the interface language. A chart imports `echarts` and its types from here; the gate
  `src/echartsImport.gate.test.ts` refuses a value import from `'echarts'` anywhere else.
- **`echartHost.svelte.ts`** exports `createEChartHost`, the life of one chart: its creation, the ready signal for the
  E2E tests, the resize, the theme and colour changes, the pin of the details box, and the disposal. The component
  only builds its options.

```svelte
<script lang="ts">
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';

    let {values}: {values: number[]} = $props();
    let container = $state<HTMLDivElement>();

    // While the component initialises: the host registers its own `onMount`.
    const host = createEChartHost({name: 'MyChart'});

    $effect(() => {
        // `host.dark` and `host.colorsRevision` are reactive: read in the option, they redraw the chart.
        const option = buildOption(values, host.dark, host.colorsRevision);
        host.draw(container, (chart) => chart.setOption(option));
    });
</script>

<div bind:this={container} class="h-64 w-full"></div>
```

- `draw()` creates the chart the first time. Its callback returns `false` when it drew nothing, such as an empty state.
- A chart whose element may have no size yet, in a hidden tab or a modal still opening, calls `watch()` and draws from
  `onResizeBeforeChart`.
- `setup` runs once per chart, for its `chart.on(…)` handlers; the function it returns runs when the chart goes away.
- A new chart is added to the list in `tooltipPinCharts.gate.test.ts`, which fails until it is there.

!!! warning "A series type or component missing from `echarts.ts` draws an empty chart"

    Nothing fails: Vitest runs on the whole library. Add the new part to the list in `echarts.ts`, then look at the
    chart in the gallery or in an E2E test.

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
