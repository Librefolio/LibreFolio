# 🔤 Chart text and tooltips {: #chart-text-and-tooltips }

ECharts reads none of the app's CSS: it draws legends, labels and axes on a canvas, and writes its tooltip as HTML with
an inline `font`. Four rules follow: the font of that text, its colour, the pixel density of the canvas, and the escaping
of the tooltip's HTML.

---

## 🏳️ Flags in chart text {: #chart-flag-font }

The app draws flags (the regional indicator symbols U+1F1E6–1F1FF) with the `'LF Flags'` face that starts its CSS font
stacks ([Fonts](../../styling.md#fonts)). That CSS never reaches chart text: in ECharts' own default family, a flag in a
legend, a label, an axis or a tooltip falls back to the system, which prints two letters where it has no flag glyphs
(Windows among them).

`lib/components/charts/chartFont.ts` exports the charts' font:

- `CHART_FONT_FAMILY`: `'LF Flags'`, then ECharts' own default family (`sans-serif`, or `'Microsoft YaHei'` on Windows,
  chosen the way ECharts chooses it). The face covers the flags and nothing else, so every other character falls
  through to that default and keeps its font.
- `CHART_INIT_THEME`: `{textStyle: {fontFamily: CHART_FONT_FAMILY}}`.

[`createEChartHost`](index.md#chart-modules) creates every chart with that theme, and with the options of
[`chartInitOptions`](#chart-pixel-density):

```typescript
chart = echarts.init(target, CHART_INIT_THEME, chartInitOptions(target));
```

### 🎭 Why a theme

- A theme's `textStyle` is ECharts' global font: the canvas text and the tooltip's inline `font` use it unless a
  component sets its own `fontFamily`.
- It is a theme rather than a `textStyle` in each option because ECharts merges the theme again on every `setOption`, a
  `notMerge` one included, so no option builder has to repeat it.
- A component that sets its own family uses `CHART_FONT_FAMILY`, as `CorrelationHeatmap` does on its axis labels, which
  it measures with a canvas context in that same font.
- The code that measures chart text from the chart model (`axisLabelFont`, see
  [Responsive date axis](date-axis.md#responsive-date-axis), and `GrowthChart`'s ladder labels) reads its
  `textStyle.fontFamily`, which is this family too.
- The chart colours stay in `lib/theme/chartTheme.ts`, and the font is kept out of it on purpose: that module holds
  colours only, and `chartTheme.test.ts` requires every string it exports to be a colour.

### ⏳ Loading the face

A canvas paints its text once, with the faces loaded at that moment, and the browser fetches a `unicode-range` face
only for page text that needs it: canvas text does not count. Two steps cover this:

1. `chartFont.ts` asks for the face when the first chart module loads, before any chart can paint. `chartFontReady()`
   calls `document.fonts.load()` once, with a flag as sample text (other text would load nothing), and never rejects,
   so a face that fails to load leaves the system fallback. Without `document.fonts`, in a test or on the server, it
   resolves at once.
2. `scheduleFirstRenderStabilityFix` (`echartsTooltipHelpers.ts`), which `createEChartHost` calls once after a chart's
   first drawing, checks `chartFontLoaded()`. When the face is not in yet, it repaints the chart (`resize()`) once the
   request of `chartFontReady()` settles.

## 🎨 Colour of drawn text and legends {: #chart-drawn-text }

ECharts' own labels take their colour from `color` and their font from the theme above. A text drawn by hand, in a custom
series' `renderItem`, does neither: zrender reads `fill`, ignores `color` without a warning, and knows nothing of the
charts' font. The text comes out black in both themes.

- **A drawn text** is written with `drawnText(style, element)` (`lib/components/charts/drawnText.ts`): its type asks for
  the `fill`, it adds `CHART_FONT_FAMILY`, and it turns the `color` of a `rich` table into `fill`, so one table serves a
  label and a drawn text.
- **A legend** spreads `legendColours(neutrals, fontSize)` (`lib/components/charts/legendColours.ts`). ECharts has colours
  of its own for an entry switched off and for the arrows and the counter of a paged legend, the same in both themes: on
  the dark card, a name switched off is brighter than one in use, and the arrow that goes nowhere than the one to press.
  One pair for every legend: the names in use in the primary text, a name switched off in the muted one.
- **A text over a coloured fill** takes `chartRoles(dark, element).readableText(fill)`, one colour per fill: white alone was
  unreadable on the light greens and reds of the dark theme's positions map (`treemapTileLabel`).
- **An axis pointer** names the colour of its line, its shadow, or its cross and the labels at the ends of it.

```typescript
renderItem: (params, api) => drawnText({text: '−12.50', fill: neutrals.performance.axisName, fontSize: 11}, {x, y, silent: true})
```

## 🔍 Pixel density {: #chart-pixel-density }

A chart's canvases hold its CSS size times a pixel density. zrender reads the screen's density once, when its module
loads, and fixes it for a chart at `init`. Left at that, a tab opened on a 1× screen draws every chart at 1×, the ones
opened later too, and blurs them once the window moves to a Retina screen or the browser zooms in.
`lib/components/charts/chartPixelRatio.ts` handles both moments:

- **At creation:** `chartInitOptions(element)` gives `echarts.init` the canvas renderer and the screen's density at
  that moment (`devicePixelRatio`, never under 1, zrender's own rule).
- **When the density changes:** one `matchMedia` resolution query for the whole app, armed by the first chart and
  re-armed at each change. Every chart created through `chartInitOptions` and still alive is brought to the new density
  in place (`setChartPixelRatio`).
- In place, its zoom, legend, selection and handlers stay, and nothing is drawn again from its options.

In place means the members of zrender 6's canvas painter that its own `resize()` uses (`painter.dpr`, `getLayers()`,
each layer's `dpr`, `ctx.dpr` and `resize()`, then `refresh(true)`). They are checked before anything is touched: when
one is not there, the chart keeps its density, with a warning in debug builds.

## 🛡️ Tooltip HTML {: #chart-tooltip-escaping }

ECharts sets what a tooltip formatter returns as `innerHTML`.

- Every value a formatter takes from the data or from currency metadata (names, captions, currency codes, flags, event
  types) goes through the shared `escapeHtml` (`lib/utils/core/escapeHtml.ts`) where it is interpolated. A flag is such
  a value, read from `getCurrencyInfo(code).flag_emoji`.
- A series label with its icon goes through `signalLabelToHtml` (`lib/components/charts/signalLabel.ts`), which escapes
  it.
- The frontend sources hold one HTML escaper: write no local copy. `escapeHtml` escapes `&`, `<`, `>`, `"` and `'`, so
  its output is also safe inside an attribute, whichever quote the call site uses. A copy that escapes fewer characters
  is the defect this rule prevents.
- One file is exempt: `lib/utils/inlineMath.ts`, whose KaTeX variant keeps the apostrophe on purpose (`f'(x)` is prime
  notation).

The rule for every hand-built HTML string, and its other gates, is in
[Output Escaping](../../../architecture/security/logs-and-output.md#output-escaping).

## 🚧 Guards {: #chart-text-guards }

`./dev.py test front-portfolio chart-safety-unit` runs them:

| Test | Checks |
|---|---|
| `lib/components/charts/chartFlagFont.test.ts` | With the real ECharts, rendered server-side to SVG: a chart created with `CHART_INIT_THEME` draws its legend, axis and pie labels with `'LF Flags'` first, also after `setOption(option, true)`. A static scan of the production sources: every `echarts.init(` passes exactly `CHART_INIT_THEME` as its second argument and `chartInitOptions(<its element>)` as its third, every chart included. `PIXEL_RATIO_PENDING` is kept, empty, for a chart that cannot migrate at once: a listed file that passes it, has no call or is gone fails the gate. And no module reaches ECharts' `init` under another name. The scan skips `lib/dev/designer-lab/`, whose engine creates a 1×1 probe that never paints. |
| `lib/components/charts/drawnText.test.ts`, `legendColours.test.ts` | With the real ECharts: what is painted of a drawn text, and of a legend with an entry switched off and more than one page. |
| `lib/components/charts/chartFont.load.test.ts` | The face is requested before the first paint, and a chart that painted before it arrived paints again once it is in. |
| `lib/components/charts/chartPixelRatio.test.ts` | A chart is created at the density of that moment; a change of density re-arms the query and brings every live chart to it; the update in place runs on the real zrender, so an upgrade that moves its painter's members fails here. What it does not recognise, an SVG chart or a disposed one, it leaves alone, never throwing. |
| `*.tooltipEscape.test.ts`: `AllocationPieChart`, `CandlestickChart` and `PriceChartFull` beside the charts, `CorrelationHeatmap` in `lib/features/risk/` | Fed a value that carries markup, the tooltip injects no element and shows the value as text; the heatmap's also requires the shared `escapeHtml`'s output, quotes included. |
| `lib/utils/core/escapeHtml.single.test.ts` | No production source holds an HTML escaper (`&` mapped to `&amp;`) outside `escapeHtml.ts` and the exempt `inlineMath.ts`; an exempt file that holds none fails too, so an exemption cannot go stale. |

Beside them:

- `src/drawnChartText.gate.test.ts` (`./dev.py test front-utility core-unit`) reads the sources: no text drawn without
  `drawnText`, no legend without `legendColours`, no font family of a chart's own, no label or axis pointer that leaves
  its colour to ECharts.
- `SemiDonutChart.test.ts` checks that a chart's `init` receives the canvas renderer and the screen's density.
- `./dev.py test front-portfolio chart-pixel-ratio` (`e2e/portfolio/chart-pixel-ratio.spec.ts`) changes the density of
  a live Dashboard through Chromium's device metrics: its charts follow in place, the same instances and canvases, and a
  chart opened after the change is born at the new density.
