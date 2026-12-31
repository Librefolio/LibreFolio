# ⚙️ Chart settings and axis scales

The FX and Asset charts (list cards, detail pages, and the **Chart Settings** modal's preview) share one settings store
and one set of axis controls. How a chart turns its saved signals into lines is on
[Signals and comparison series](signal-rendering.md).

---

## 💾 Where settings live {: #where-settings-live }

`lib/stores/chartSettingsStore.svelte.ts` keeps the settings in `localStorage`, per user
(`lf_<userId>_chartSettingsStore`, written 250 ms after the last change). Each chart reads, in order:

1. its own override, keyed by the pair slug for FX and `asset-<id>` for an asset: a card's ⚙️ and the detail page's
   aesthetics and Signals panels all write this one;
2. its scope's default, `__global_fx__` or `__global_assets__`, written by **Settings** in the list toolbar;
3. the base defaults (`DEFAULT_CHART_SETTINGS`): area fill, baseline colours, grid lines and stale gradient on, the
   price axis on Auto and the percentage axis on Include 0, no signals.

- Saving a scope default (`setGlobalSettings(settings, scope)`) deletes every override of that scope, detail pages
  included, and leaves the other scope alone.
- The period is not a chart setting: `dateRangeStore.svelte.ts` keeps it, with the badge it was chosen with, in
  `sessionStorage` (`librefolio_dateRange`), shared by the Dashboard, broker, asset and FX pages of the tab.
- The stored document carries a `version`, `STORAGE_VERSION` (3). A document of a version the store does not know is
  ignored, and the defaults apply.

??? info "Data from an earlier version: documents of version 1 or 2"

    When the store reads a version 1 or 2 document, `migratePersistedChartSettings()` brings it to version 3, in the
    global settings and in every override. Version 3 has one Rolling Return, measured in calendar days, and no
    observation-count `RISK_ROLLING_RETURN` plugin:

    - every saved `risk-rolling-return` config becomes an `asset-calendar-rolling-return` one;
    - its `window` param becomes `window_days`, with the same number;
    - the style of its `rolling_return` output moves to `calendar_return` in `componentStyles`;
    - the secondary-axis scale saved under `independent:risk_return` moves to `independent:calendar_return`, unless
      that key already holds one.

    Every other field and every other signal stay as they are. A window of N observations becomes N calendar days: 30
    observations of an exchange-traded asset, about 42 calendar days, become 30 days, while a crypto-asset, quoted
    every day, sees no change. The store writes the migrated document back to `localStorage` at once;
    `chartSettingsStore.migration.test.ts` covers both the function and that rewrite.

## 📐 Axis rows and ranges {: #axis-rows-and-ranges }

`axisScales` holds one setting per axis: `absolute` and `percentage` for the primary axis, `secondary[key]` for the
others. The detail pages and the modal build their axis rows from the primary row of the active view plus
`collectConfigurableSecondaryAxes()` (`chartCoreHelpers.ts`). It lists one row per secondary axis that the overlays on
screen use, keyed `independent:<axisKey>`, `volume:<axisKey>` or `legacy:<index>`.

Each row has three modes, resolved by `buildPriceYAxis()` for the primary axis and `resolveSecondaryAxisScale()` for
the others:

- **Auto**: the range of the data shown;
- **Include 0**: the same range, stretched to zero;
- **Custom**: the **Min** and **Max** typed in, swapped if inverted; an empty field leaves that end to the data.

No plugin bound is applied. The `minimum` and `maximum` a backend signal declares on its axis (RSI's 0–100, for
example) reach the row descriptor as `defaultMin` / `defaultMax`, but no range reads them: Auto fits the data.

**Min and Max inputs.**

- They are `type="number"` inputs with `use:numericArrows` (`lib/actions/numericArrows.ts`: ↑/↓ step by 1, a held key
  speeds up by powers of ten at round values, within the field's `min`/`max` when set).
- They carry the `.lf-compact-number-input` class (`app.css`: 0.75rem tabular figures).
- Below 768 px the iOS zoom guard ([Mobile CSS](../../pwa.md#mobile-css)) sets every input without
  `.zoom-guard-exempt` to 16 px; the class then only resets the line height.

## 🖼️ Preview chart in the modal {: #settings-preview-chart }

The preview in `ChartSettingsModal` is `PriceChartFull`, the chart of the detail pages, not a bespoke `LineChart`. It
is configured as follows:

| Prop | Value |
|------|-------|
| `data` | the **absolute** series: the card's real data in `pair` mode, a synthetic curve in `global` mode |
| `externalViewMode` | the modal's view selector (**Abs** / **%** / **Rolling Return**, see [Three views](#primary-views)): the chart takes the percentage view itself |
| `externalChartType` | `'line'` (no candlesticks) |
| `hideToolbar` | `true` |
| `chartHeight` | `'220px'` |
| `areaFill`, `colorByBaseline`, `showGridLines`, `showGradient` | the aesthetics being edited, not the saved ones |
| `yAxisMode` / `yAxisMin` / `yAxisMax`, `secondaryAxisScales` | the axis scales being edited, for the primary scale of the active view and for the secondary axes |
| `overlaySignals`, `overlaySignalInfoMap` | the preview signals and `buildOverlaySignalInfoMap()` of them, so a comparison shows its asset's icon and type in the tooltip like on the detail page |

The modal passes no events, measure or edit props, so none of them is drawn. The mouse-wheel zoom is the chart's own
`inside` dataZoom.

## 🎨 Baseline colour on cards {: #cards-baseline-colour }

The list cards (`AssetCard`, `FxCard`) pass `colorByBaseline` from the chart settings to `PriceChartCompact`, which
forwards it to `LineChart`. The series is green from the baseline up and red below it, with a dashed baseline line. The
base is:

- **absolute view**: the `baselineValue` prop when a page gives one, else the first non-missing point of the `data` the
  chart received. A card thins a dense series to weekly or monthly points *inside* `LineChart`, after this base is
  taken;
- **percentage view**: always 0, whatever `baselineValue` says.

`baselineValue` is an optional prop of `LineChart`, forwarded by `PriceChartCompact`, for a page that knows a better
base than the first point of the data it hands over. The Assets list gives it: a series the backend sampled opens on
the end of its first bucket, so `AssetCard` passes its `baseValue` (the value on the first day of the series,
`asset.base` of the list's answer) outside the rolling-return view. `FxCard` passes none.

## 🔀 Three views: Abs, % and Rolling Return {: #primary-views }

A chart's saved view is `ChartSettings.primaryView`, next to `calendarReturnWindow` and `calendarReturnWindowAuto`. Its
type is `ChartPrimaryView`: `'absolute' | 'percentage' | 'calendar-return'`, default `'percentage'`.

- The Assets list and the FX list use all three. The FX list opens on `'absolute'` (`scopeDefaultView('fx')` in the
  store), every other chart on `'percentage'`.
- `ChartSettingsModal` offers the third view only when the page passes `calendarPreviewResolver`; otherwise it falls
  back to `'percentage'` when a chart opens on `'calendar-return'`. Both lists pass it.
- A document without these fields (same `STORAGE_VERSION`) is filled by the sanitiser: `primaryView` =
  `'percentage'`; `calendarReturnWindowAuto` = `true` only when the stored window is the default one.

| Function | Role |
|----------|------|
| `setScopePrimaryView(view, scope)` | the list's top bar: sets the scope default (`__global_<scope>__`) and resets every override of the scope to `view`, keeping their other fields; the other scope is untouched |
| `setItemPrimaryView(slug, view, scope?)` | one chart (a card's button, the detail page); an override it creates starts from the scope's settings |
| `nextCardPrimaryView(view)` | the card button's order: `'percentage'` → `'calendar-return'` → `'absolute'` → `'percentage'`; the button shows the view it goes to |
| `effectiveCalendarReturnWindow(settings, rangeDays)` | the window in force: the saved one, or, while `calendarReturnWindowAuto` is `true`, the preset chosen by `largestCalendarReturnPresetFor(rangeDays)` (`calendarReturnWindow.ts`: the largest preset whose days fit the range, the smallest when none does) |
| `detailModesForPrimaryView(view)` / `primaryViewForDetailModes(mode, viewMode)` | the mapping with the detail page's `primaryMode` and `viewMode` ([below](#detail-page-view)) |

`calendarReturnWindowAuto` stays `true` until the user chooses a window. The rule is in the store: any save through
`setPairSettings` or `setGlobalSettings` whose `calendarReturnWindow` differs from the one stored before sets it to
`false`, whoever saves (modal, detail page). From then on the saved window is used as it is, whatever the period.

## 🃏 Rolling return on the list cards {: #cards-rolling-return }

### 📈 Assets list

- For a card whose view is `'calendar-return'`, the list (`routes/(app)/assets/+page.svelte`) sends the card's item with
  a calendar signal (`ASSET_CALENDAR_ROLLING_RETURN`, `window_days` from `effectiveCalendarReturnWindow()` over the
  list's range) instead of the card's backend signals.
- `buildReducedQuery()` (`lib/utils/reducedPriceQuery.ts`), given the card's `calendar` option, adds one item for every
  comparison target, cached or not: `sample_like` the card's item, with the same signal, `include_price: false` and
  `target_currency` = the card's currency. So every line has one window and one currency.
- The list keeps the answers per card in `calendarByCard` (the card's own view and its targets'), read with
  `extractCalendarReturnView()`.
- A card in this view draws its own points and the comparisons of `chartSignalRendering.ts`:
  `renderCalendarComparisons(configs, views, target, fallbackName, selfAssetId)`. They are the asset-comparison configs
  whose target view is `ready` or `partial`, each as a percentage line with the config's style, in the asset's name and
  icon.
- A comparison with the chart's own asset, or without a ready view, draws nothing. The other signals stay saved and are
  not requested.
- With no points, `AssetCard` shows the problem message (for example, less history than the window) instead of the
  chart.

### 💱 FX list

The FX list (`routes/(app)/fx/+page.svelte`) works the same way, with `buildFxCalendarQuery()`
(`lib/utils/reducedFxQuery.ts`) over `POST /fx/currencies/convert` (sampling:
[backend FX architecture](../../../backend/fx/architecture/sampling.md#convert-sampling)).

- For each card in the view it builds one conversion of 1 unit in the direction the card shows the pair (a flipped card
  asks the flipped rate), with the calendar signal, `key` `fx:<slug>` and `max_points` from the card's plot width.
- Every compared `fx-pair` signal adds a conversion of 1 unit in the direction its signal shows its pair, with the same
  signal and `sample_like` the card's key. The members of a card share a group, so `bulkBatches.ts` never cuts between
  them.
- The page reads the signals from `signal_results`, matched to its entries by `request_index` (local to the batch),
  into `calendarBySlug` (`extractCalendarReturnView()`; the list's state is in `lib/features/fx/list/fxListCalendar.svelte.ts`).
- The rates of these conversions are never merged into the FX stores; the cards' daily rates stay the stores' (not
  sampled).
- A card draws its own points and `renderCalendarPairComparisons(configs, views)` (`chartSignalRendering.ts`): each
  `fx-pair` signal whose view is `ready` or `partial`, as a percentage line with the signal's style.
- An asset comparison stays saved and is not drawn in this view: it is a percentage-return view of the pairs, and the
  asset's line belongs to Abs and % ([Series for comparisons](signal-rendering.md#comparison-series)).
- The modal's preview (`resolveCalendarPreview`) for one pair converts the same way; for all charts it posts the demo
  points to `/signals/preview`.

## 🔍 The detail page's view {: #detail-page-view }

- The asset detail page opens in the view of its card: it reads `primaryView` with
  `detailModesForPrimaryView(settings.primaryView)`. `'calendar-return'` gives
  `{primaryMode: 'calendar-return', viewMode: 'percentage'}`; the two others give `{primaryMode: 'price', viewMode: view}`.
- It saves the user's change of mode or view as the card's view, `primaryViewForDetailModes(primaryMode, viewMode)`.
- `persistPrimaryView()` saves it with `setPairSettings()` and the settings it holds, its signals included, not with
  `setItemPrimaryView()`. That one rebuilds the override from the store's copy and would drop what the page writes into
  its signal configs (a comparison's `_resolvedData`).
- Its window is `effectiveCalendarReturnWindow(settings, rangeDays)`, so the asset detail page uses the same window as
  the list. A window chosen there is saved through the settings, which marks it as chosen.
