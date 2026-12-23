# 🔍 Detail page charts — instant rendering

`LineChart`, `CandlestickChart` and `PriceChartFull` draw the asset and FX detail pages. They use **instant rendering**
(`animation: false`), because:

- complex segmented series (baseline colouring, stale gradient) create N sub-series, whose count varies between
  renders;
- ECharts cannot reliably match segments across period changes;
- the visual priority is precision, not animation.

The UX pattern is: **keep the old data visible until the new data arrives** (stale-while-revalidate at the store
level), then swap instantly. Measuring on these charts has its own page: [Measure mode](measure-mode.md).

---

## 📈 Asset detail: Prices and Rolling Return {: #asset-detail-prices-and-rolling-return }

`routes/(app)/assets/[id]/+page.svelte` keeps the primary series in `primaryMode`, `'price'` or `'calendar-return'`
(the **Prices** and **Rolling Return** buttons).

- It opens in the asset's saved view (`primaryView`, the one the asset's list card reads) on every load of the asset,
  and saves a change of mode or view back to it: [The detail page's view](chart-settings.md#detail-page-view).
- `setPrimaryMode()` stops the measure mode of the panel it leaves.

| | `'price'` | `'calendar-return'` |
|---|---|---|
| Main series | the resolved closes (`chartData`) | the `ASSET_CALENDAR_ROLLING_RETURN` points (`calendarReturnView`) |
| Signals panel | every definition | `allowedSignalTypes = ['asset-comparison']`: the other configs stay saved, only hidden; no backend indicator is requested |
| `PriceChartFull` | line or candlestick, Abs/% toggle, event markers, `editMode` | `valueUnit="percentage"`, `disableCandlestick`, `hideViewModeToggle`, no event markers |
| Measures | `MeasurePanel` | a second `MeasurePanel`, `measurementUnit="percentage-points"`: **Δ pp** and **Days** replace **Δ %** and **Δ%/yr** |
| Data editor | its button and panel | button hidden, panel hidden and `inert` |

### 📨 The request

The rolling return is a backend signal. `loadChartData()` sends one `POST /api/v1/assets/prices/query`:

- the main asset's item carries `{signal_code: 'ASSET_CALENDAR_ROLLING_RETURN', params: {window_days}}`, with
  `target_currency` when the chart is converted;
- each Asset comparison gets an item of its own (`include_price: false`, `include_events: true`, `target_currency` set
  to the chart currency) with the same signal request, so every line uses one window and one currency.

### 🛡️ One bad signal does not sink the prices

- The page's `queryAssetPricesBulkWithSignalIsolation()` sends the request, and
  `parseAssetPriceQueryWithSignalIsolation()` (`lib/features/assets/detail/assetDetailPriceQuery.ts`) validates each
  signal result on its own, so one malformed result does not discard the response.
- The page reads the signal results inside a `try` of their own. A malformed one fails the signals only, with the
  panel's notice «Technical signals could not be updated».
- The prices still reach the chart, the price cache and the **All** start.
- The FX detail page reads `POST /api/v1/fx/currencies/convert` the same way, through
  `parseFxConvertWithSignalIsolation()` (`lib/features/fx/fxDetailConvertQuery.ts`), so its rates survive a malformed
  signal result too.

### 🧯 A failed load

`assetDetailChartLoad.svelte.ts` remembers the period and currency its prices, events and signals were asked for.

- **The same period and currency**: what is on screen stays.
- **Another period or currency**: nothing of the old one stays. The chart draws the points the price store holds for the
  range asked. When they miss some of its days, or there are none, the page also says `assetDetail.pricesLoadFailed`.
- **All** counts as one period, so a Refresh that fails keeps the chart. While its first day is unknown, no held point can
  stand for it.

### 📉 Rolling Return as an overlay

The same plugin is also in the signal catalog (see
[Plugin Contract](../../../architecture/patterns/signal_plugin_guide/contract.md#plugin-contract)).

- In `'price'` mode the Signals panel offers it in its Risk group as **Rolling Return**: a config of `signalType`
  `asset-calendar-rolling-return`, whose card edits `window_days` (30 by default, at least 1).
- `buildBackendSignalRequestPlan()` requests it like any other backend indicator. Its `calendar_return` line is drawn
  over the prices on a secondary axis of its own, `independent:calendar_return`.
- Overlay and mode compute the same metric, the price return against the resolved close `window_days` calendar days
  earlier, but never in the same request.
- `loadChartData()` requests the overlay only in `'price'` mode, with its card's window, and the mode's series only in
  `'calendar-return'` mode, with the **Window** control's days.
- In `'calendar-return'` mode the overlay config stays saved and hidden, like every config but the Asset comparisons.

### 🪟 The Window control

`calendarReturnWindow.ts` turns the **Window** control into days: presets `1w`, `1m`, `3m`, `1y` are 7, 30, 90 and 365
days, and a custom amount is multiplied by 7, 30 or 365 (weeks, months, years). The default is `1m`. The selection is
saved in the asset's chart settings (`calendarReturnWindow`, see [Three views](chart-settings.md#primary-views)).

### 🧾 Provenance of each point

Each point of the answer carries a `provenance`: its status, `reference_target_date`, and the price and FX dates
actually used, each with its `days_back`. `PriceChartFull` reads it through `mainPointContext` and adds up to three
tooltip rows to the main line:

- `↩` the reference target date (followed by `chart.tooltip.valueAt` when the reference price is older);
- `📅` the current price date, when it is older than the point;
- `💱` the current and reference FX dates.

The plugin leaves a point empty (`missing_reference`, `invalid_current_price`, `invalid_reference_price`) rather than
estimating it, and trims the leading empty points, so each line starts on its own first computable date. With some
empty points the result is `partial` (`undefined_metric_window` warning); with no computable point it is `unavailable`
(`undefined_metric`).

## 🧩 Price chart: where each part lives {: #price-chart-parts }

`PriceChartFull` keeps the state, the caches, the observers and the translator; what it draws is built in modules that
receive a view and touch no component state.

| Module | What it holds |
|---|---|
| `priceChartHelpers.ts` | the rebase to a percentage (`toDisplaySeries`), the ghost series of the original currency, the buckets, the delta text |
| `priceChartTooltip.ts` | the header of the day or period, the axis tooltip, the item tooltip of an event marker |
| `zoomedAxisLabels.ts` | the category labels re-spaced on the zoomed window (see [the date axis](date-axis.md#category-zoom)) |

`buildAxisTooltip(params, view)` reads values fixed at draw time and `view.chartWidth()`, which only the hover can
read. The translator is a function of the component that reads the store at each call, so a language change reaches a
tooltip already built.

!!! note "A first value of 0 has no percentage"

    The one rule of the charts is `changePct()`: a start of 0 gives no change, written «—» in a tooltip. The percentage
    view follows it. `toDisplaySeries()` leaves every day of such a series empty, at every resolution, and
    `computeGhostSeries()` keeps the ghost's label (the main row's currency badge reads from it that the data was
    converted) with no point, instead of drawing the absolute values on a % axis or a flat 0 %. The absolute view is
    unaffected. The candles follow it too: `toPercent()` (`candlestickChartHelpers.ts`) gives `null` on a zero base,
    `buildOhlcQuad()` gives `null` and `buildCandleSeriesData()` gives ECharts' empty value, a gap, never `null`
    (a `null` item crashes a candlestick series on a category axis). The overlay signals' percentage view
    (`ChartSignal`, the asset and FX comparisons, the backend renderer) reads `rebasePoint()` of
    `utils/core/changePct.ts`: over a base of 0 a point is `missing`, and a backend series is not drawn.

## 💱 FX detail: Prices and Rolling Return {: #fx-detail-prices-and-rolling-return }

`routes/(app)/fx/[pair]/+page.svelte` has the same two modes, with the same `AssetChartPrimaryMode` type. Tests:
`frontend/e2e/fx/fx-detail-rolling-return.spec.ts`, `lib/features/signals/__tests__/fxDetailCalendar.test.ts` and
`fxDetailRollingReturn.wiring.test.ts`.

The page creates the mode with `createFxDetailRollingReturn()` (`lib/features/fx/detail/fxDetailRollingReturn.svelte.ts`)
and draws it on its chart card, `lib/features/fx/detail/FxDetailChartSection.svelte`. The module holds the mode, the
views the server answered and the window, and owns every function named below that asks or saves. What differs from the asset page:

### 💾 State and persistence

- `primaryMode` opens from `openingMode()`, which reads `primaryView` of the pair's chart settings
  (`getSettingsForPair(canonicalSlug, 'fx')`). `'calendar-return'` opens the rolling return; any other view opens
  prices and is remembered as `priceViewBeforeCalendar`.
- `persistPrimaryView()` writes `calendar-return`, or that remembered price view, back with `setPairSettings()`.
- The key is the *canonical* slug and the value is the one the pair's card in the list reads, so a card in the rolling
  return opens the detail in it.
- The window is the shared `calendarReturnWindow` / `calendarReturnWindowAuto` of the same settings
  (`effectiveCalendarReturnWindow()`).

### 🛠️ Request builder

`lib/features/signals/fxDetailCalendar.ts` (pure) builds the body of `POST /api/v1/fx/currencies/convert`.

- `buildFxDetailCalendarQuery()` returns a conversion of 1 unit of the page's base into its quote, in the direction the
  page shows (`data.urlBase` / `data.urlQuote`), daily over `dateStart`..`dateEnd`, with one signal: the calendar
  rolling return (`fxCalendarRequest(windowDays)`).
- Then one more conversion per saved `fx-pair` signal, in that signal's own direction (`_inverted`). A compared pair
  equal to the page's own is skipped.
- Unlike the list cards (`utils/reducedFxQuery.ts`) it sets no `key`, `max_points` or `sample_like`.
- `fxDetailCalendarViews()` reads `signal_results` by `request_index` into the page's `CalendarReturnView` and a `Map`
  by `fx-pair` config id.

### ⏱️ When it is asked

- `loadCalendarReturn()` runs only in the rolling return, under a generation counter that drops a stale answer, and
  never throws: a failure is the view's `error` state.
- It runs on the first load, on a session change, with the chart load that follows a period change, on a window change
  (`setCalendarPreset()` / `setCalendarCustom()`), on a change of the compared pairs (`handleSignalsChange()`) and on
  Refresh.
- Going back to prices asks nothing: the rates are in the FX store, and the mode switch only bumps the generation.
- The comparison lines come from `renderCalendarPairComparisons()`.

### 🧱 Shared components and test ids

- The page reuses `AssetChartModeToggle` and `AssetCalendarWindowControls` with their optional `idPrefix` prop (default
  `asset`, `fx` here), which prefixes their test ids: `fx-chart-primary-price`, `fx-chart-primary-calendar-return`,
  `fx-calendar-window-*`, `fx-calendar-return-docs`.
- The states use `fx-calendar-return-loading`, `-unavailable` and `-error`.
- The chart card `fx-detail-chart` publishes `data-primary-mode` and, in the rolling return, `data-window-days`,
  `data-series-state` and `data-calendar-comparison-ready` / `-partial` / `-unavailable` / `-error` (the `fx-pair`
  config ids by state).

### 🔘 Signals and buttons

- The Signals panel gets `allowedSignalTypes = ['fx-pair']`: the other configs stay saved, hidden.
- `PriceChartFull` gets `valueUnit="percentage"` and `hideViewModeToggle`.
- The measure and edit buttons are not rendered (`measureMode`, `editMode` are forced off, `setPrimaryMode()` stops a
  running measure). The Measures panel itself stays on the page: its data are the rates.

## 🗄️ Asset detail: where the chart state lives {: #asset-detail-where-the-chart-state-lives }

| Layer | Holds |
|---|---|
| Backend database | Asset prices and events, FX rates: the only persisted sources |
| Chart settings in `localStorage` ([Where settings live](chart-settings.md#where-settings-live)) | The asset's override `asset-<id>`, including its `calendarReturnWindow` and its `signals` (indicator and comparison configs with their params, order and styles) |
| The period in `sessionStorage` | The start and end shared by the pages of the tab |
| Page runtime | Signal results, the rolling-return series and their provenance, comparison series, synthetic benchmarks, measures: a reload discards them |

Measure rows and their endpoint results are runtime-only. Each measure's summary `DataTable` keeps only its own layout
(page size, column widths, order and visibility) under its `storageKey` (`measure-summary-<id>`,
`asset-calendar-measure-summary-<id>`).

## 🔄 Asset detail: page sync and comparison sync {: #asset-detail-page-sync-and-comparison-sync }

### 🧭 Page sync

- `requiredFxPairs` (built by `buildRequiredFxPairs()`, `lib/features/assets/detail/assetDetailFxRequirements.ts`) lists
  the FX pairs the page needs to convert into the chart currency: the asset's, each Asset comparison's, and those of
  their events' currencies.
- Each pair has a status (`ok`, `missing`, `no-data`, `partial-gap`) that drives the data-quality banners.
- The toolbar **Sync** (`handleSync()`) opens the page sync modal with the main asset (when it has a provider), the
  comparison assets, and every listed pair except the `missing` ones: a pair is never registered implicitly.
- The button is disabled for an asset without a provider and for an archived one.

### 🔁 Comparison sync

- A comparison card's **Sync** (`handleSyncAsset()` → `runSyncAsset()`) sends, in parallel,
  `POST /api/v1/assets/prices/sync` for the peer and `POST /api/v1/fx/currencies/sync` for
  `collectConfiguredComparisonFxSlugs()`: the configured pairs between the chart currency and the peer's currency or
  its events' currencies.
- Both use `buildComparisonSyncRange()` (`lib/features/signals/loadComparisonData.ts`): the chart range, extended back
  by the window in `'calendar-return'` mode, then widened by `padSyncRange()` (7 days either side, the end capped at
  today).
- In `'price'` mode, comparison points the backend could not convert stay in their native currency (see
  [Price Query](../../../backend/assets/architecture/price-query.md#data-flow-price-query)).
- `loadComparisonAssetsData()` (same file) drops them and flags the card with `_conversionFailed`, so a comparison line
  never mixes currencies.
