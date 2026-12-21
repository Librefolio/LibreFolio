# 📡 Signals and comparison series

A signal looks the same on a list card, in the **Chart Settings** preview and on a detail page: one module renders the
saved signals, and one module loads the series a comparison draws. The settings they read are on
[Chart settings and axis scales](chart-settings.md).

```mermaid
flowchart LR
    S[saved signal configs] --> R[chartSignalRendering.ts]
    D[SignalDataSources] --> R
    R --> O[RenderedSignal list]
    C[comparisonSeries.ts] -->|fills caches| D
```

---

## 🖌️ Signal rendering shared by cards, preview and detail pages {: #signal-rendering }

`lib/features/signals/chartSignalRendering.ts` is the one place that turns a chart's saved signals into
`RenderedSignal[]`. It is pure (no Svelte state, no store read): the caller says where the series come from.

| Function | Role |
|----------|------|
| `renderLocalSignal(config, baseData, viewMode, sources)` | one saved local signal, rebuilt with `signalFromConfig()`, given its data, rendered on `baseData`; nothing if the type is unknown or the series it reads is missing |
| `renderLocalSignals(configs, definitionsByType, baseData, viewMode, sources)` | a chart's local signals in order; backend-owned and unknown definitions are skipped |
| `renderBackendResults(configs, results, definitionsByType, baseData, viewMode, translate?)` | a chart's backend results in order, each drawn with the current config of its id |
| `SignalDataSources` | `fxPairData(slug, inverted)`, `comparisonTarget(assetId)` and `selfAssetId`: where an FX-pair or comparison signal gets its series; `NO_SIGNAL_SOURCES` is the empty set |

### 🃏 Lists and the preview

The Assets list (`routes/(app)/assets/+page.svelte`), the FX list (`routes/(app)/fx/+page.svelte`) and
`ChartSettingsModal` call these functions with their own `SignalDataSources`. So a signal looks the same on a card and
in its preview:

- a comparison is named after its target;
- a comparison with the chart's own asset (`selfAssetId`) is never drawn;
- an FX pair follows the direction of the card.

### 🔍 Detail pages

The two detail pages (`routes/(app)/assets/[id]/+page.svelte` and `routes/(app)/fx/[pair]/+page.svelte`) use the same
functions: `renderLocalSignals` for their saved local signals, `renderBackendResults` for their backend results and, on
the FX page, the module's `fxPointToLineDataPoint` to turn store points into chart points.

They build their `SignalDataSources` with a pure helper of `lib/features/signals/chartPageSignals.ts`:
`detailPageSignalSources({configs, assets, fxPairPoints, selfAssetId?})`.

- an FX pair reads the points of the FX store in the direction the signal shows (its own `_inverted`): the rate, or
  the backend's `inverseRate`, never divided (DF-8h-7); asked lazily, one pair at a time;
- a comparison reads the series that the comparison load wrote into its config (`params._resolvedData`), named with
  icon and type by the assets the page knows (an unknown asset gets the catalogue fallback name);
- there is no base point, because the detail pages draw daily data;
- the asset detail page passes its own asset as `selfAssetId`.

### 🚧 The gate

`signalRendering.gate.test.ts` keeps one renderer: no file outside the module calls `signalFromConfig()`, and the list
of known copies (`KNOWN_COPIES`) is empty and can only shrink.

## 🔗 Series for comparisons {: #comparison-series }

A saved comparison names its target; it never carries the series. The settings store keeps only the config
(`params.assetId` for an `asset-comparison`, `params.pairSlug` for an `fx-pair`), and the renderers read the series
through `SignalDataSources` (`comparisonTarget(assetId)` and `fxPairData(slug, inverted)`, see [above](#signal-rendering)).

A chart that holds no series of its own (the cards of both lists and the settings preview) gets them from
`lib/features/signals/comparisonSeries.ts`, the one door:

| Function | Role |
|----------|------|
| `comparisonTargetFromStore(asset)` | the asset's cached daily series as a `ComparisonTarget`, named with icon and type; `null` while the cache holds none |
| `ensureComparisonSeries(assets, range)` | loads what the cache lacks for the assets over `range`; never throws |
| `fxPairSlugsOf(configs, ownSlug?)` | the pairs the `fx-pair` signals name, once each, without the chart's own pair and without an empty one |
| `ensureSignalFxPairs(configs, ownSlug, range, fromFirstDay?)` | loads those pairs' rates into the FX stores (`ensureFxRangeLoaded`), or, with `fromFirstDay`, from each pair's own first stored day to `range.end`; one pair failing does not stop the others; never throws |

### 📨 One request for the missing assets

`ensureComparisonSeries` asks `POST /assets/prices/query` once for all the assets whose cache has a gap in the range (in
batches under the backend's caps, `sendBulkBatches()`), daily, `include_events: false`, with no conversion: the series
is in the asset's own currency, as the FX detail page draws it. With nothing missing it sends nothing.

### 🗃️ The cache is shared

The series are filed in `assetPriceStoreRegistry`, the cache of the asset detail page, so a visit there warms the lists
and the reverse. A request that fails marks nothing as fetched, so the next call asks again; a 404 is final for the
assets it carried.

### 🔁 The stores are not reactive

Neither the price stores nor the FX stores trigger a redraw. A page that loads series reads a version counter in its
`SignalDataSources` and bumps it after the load:

- the FX list's `comparisonSeriesVersion`, bumped by `fetchComparisonSeries()`, which runs one load at a time and asks
  the assets of the cards plus the one the open settings window draws (both in `lib/features/fx/list/fxListSignals.svelte.ts`);
- the Assets list's `fxRatesVersion`, bumped by `loadFxRateData()`, which follows a change of period.

Both lists already load every pair's rates, so they do not need `ensureSignalFxPairs()`: it is for a chart that loads
only the pairs its signals name.

### 🔍 The detail pages

Each detail page has a `loadSignalFxPairs()` that calls
`ensureSignalFxPairs(signals, ownSlug, {start, end}, activePreset === 'MAX')`, then bumps its `overlayDataVersion`. The FX page's is
in `lib/features/fx/detail/fxDetailComparisons.svelte.ts`, which the page calls by the same name.

- It runs on load, with the chart load (`trackChartAndComparison()`) and when a pair is chosen
  (`handleSignalsChange()`), so a saved `fx-pair` comparison draws on a clean load too. The asset page also runs it on
  the switch back to prices.
- On «All» (`MAX`) each pair loads from its own first stored day.
- The asset page loads them only in the `'price'` view, the one that draws these signals. The FX page passes its own
  canonical slug as `ownSlug`: the chart loads that pair.

### 🧪 Other rules

- **For all charts there is no asset to draw.** The demo curve of the settings window for all charts has no real
  asset, so a comparison with an asset is not drawn there; the FX pairs are.
- **Tests read the count, not the canvas.** The cards (`AssetCard`, `FxCard`) and the settings preview
  (`chart-settings-preview`) publish `data-overlay-count`, the number of overlay lines they draw.
