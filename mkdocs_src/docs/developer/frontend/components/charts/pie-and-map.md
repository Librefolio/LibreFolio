# 🥧 Pie charts and the world map

`AllocationPieChart` draws the allocation pies, `GeographyMap` the world map; both can be pointed at from a table.

---

## 🥧 Pie charts (AllocationPieChart) {: #pie-charts }

`lib/components/charts/AllocationPieChart.svelte` draws the allocation pies of the Dashboard and Broker detail
(`AllocationPanel`, type and sector tabs), the sector distribution of the asset detail page (`ProfileClassification`)
and the pies of the allocation results (`AllocationResults`). It uses **segment morph** animation.

### 🔄 Updates

- Data-only updates send the slices' `data` and `CHART_ANIMATION_CONFIG`; ECharts matches slices by `name` and animates
  the arcs.
- The animation settings must go with the data: the full build on resize runs without animation, a `ResizeObserver`
  reports once right after it starts observing, and the instance keeps that setting.
- A full option is built on init, on a dark-mode change, on resize (without animation), and when the set of asset types
  on screen, the ring layout included, differs from the last full build.
- `setOption` merges series by index. When the layout switches between one ring and two (`rings !== lastRings`), the
  full option is applied with `replaceMerge: ['series']`, so the old ring series do not stay on screen. Every other full
  build merges with `notMerge: false` alone.

### ⭕ Two rings {: #two-rings }

- `mode="type"` groups asset types by family (`assetTypeFamily`, through `allocationHierarchy.ts`).
- As soon as one family on screen contains a subtype, the chart draws **two rings** (`buildAllocationRings`,
  `allocationRings.ts`). The inner ring holds one arc per family. The outer ring splits the families that have subtypes
  into their members and gives the others a filler drawn invisibly, so the two rings stay aligned.
- An inner arc **spans** its members, but the share and the amount it **says** are the backend's
  (`allocation_by_type_family`, passed as `families`): three slices of a third can draw 66.66 and say 66.67. Both
  callers of the `type` mode (the Dashboard panel and the Allocation view) pass the list; a family it does not name
  shows «—», and the pie never sums the members.
- Without subtypes it draws a single ring; `mode="sector"` always draws one ring.
- With two rings, a data-only update refreshes both series by id (`alloc-base`, `alloc-outer`): updating only the first
  would leave the outer ring on the previous numbers, with no error.
- Every arc of both rings takes its family's label as its `name`, so the legend lists families only and one click hides
  a family's arcs on both rings.
- The inner ring shows the family icon only on arcs of at least 18° (`minShowLabelAngle`). The outer ring captions each
  member outside with its share, the generic member as `dashboard.allocationGeneric` ("Generic ETF"), and its tooltip
  adds a `↳ <family> <share>%` line.

### 🎨 Colours and shades

- The family's colour is `categoryColor('type', family, …)` of `lib/theme/chartCategories.ts`, one fixed colour per key
  (asset types read the roles `--lf-cat-*` of `tokens.css`). The generic member keeps it.
- Each subtype is the shade `familyShade` of `lib/theme/chartShades.ts` gives for its rank among the subtypes
  (`allocationRings.ts` counts the rank, `AllocationPieChart.svelte` passes the function in).
- Ranks 1-3 mix toward the near pole, 4-6 toward the far one (the poles come from `shadePoles(isDark, card)`, the card
  read as a role), and the cycle restarts after the sixth. The mix is done in OKLab (`mixOklab`).
- The chart rebuilds on a theme change (`onThemeClassChange`) and on a Designer Lab colour edit
  (`onChartColorsChange`), both from `lib/theme/themeMode.ts`.

### 🗂️ AllocationPanel and its History view

- `AllocationPanel` persists its view and tab per user (`dashboard-allocation-view`, `dashboard-allocation-tab`), shared
  with Broker detail. A restored History requests its data on mount, as the click does.
- Its History view, `AllocationHistoryChart`, groups types by the same families but draws one area per family, without
  shades (it passes `shade: (base) => base`). The tooltip lists each family's members, the generic one as
  `dashboard.allocationGeneric`.

## 🗺️ World map {: #world-map }

`lib/components/charts/worldMap.ts` fetches `static/data/world.json` (about 1 MB) and registers it with ECharts once
per visit.

- `loadWorldMap()` shares one request among the maps that ask, resolves to the ISO A3 ↔ feature-name maps, and forgets
  a failure, so that the next map asks again.
- `registeredWorldMap()` answers at once for a map mounted later.
- `GeographyMap` and the planner's `ExposureMaps` use it.

## 👉 Pointing from a table {: #pointing }

`GeographyMap` and `AllocationPieChart` can be linked with a table, through optional props that change nothing when
absent:

| Prop | `GeographyMap` | `AllocationPieChart` |
|------|----------------|----------------------|
| `pointed` | an ISO A3 code | an entry's `name` and, in `asset` mode, its `id` |
| Effect | the country is highlighted, as under the mouse | the arc is highlighted and its tooltip shown |
| Double click or double tap | `onCountryDoubleClick(iso3)` | `onSliceDoubleClick({name, id})` |

- Pointing dispatches ECharts actions only (`highlight`, `downplay`, `showTip`, `hideTip`): it never calls `setOption`,
  so nothing is redrawn or animated again. A redraw puts the highlight back.
- A double press is two ECharts `click`s on the same thing within `DOUBLE_PRESS_MS` (`doublePress.ts`): ECharts sends a
  `click` for a mouse and for a finger alike.
- On the two-ring type pie, a family's inner arc that no entry names stands for the family's heaviest entry, and the
  empty space of the outer ring (a filler) is not a slice.
- `pointed` matches an arc's name without case: the rings file a family under its upper-case key (the cash:
  `LIQUIDITY`).
- On the **Allocation** tab, `AllocationTable` reports the bucket of the row under the mouse (`onPoint`, mouse only) and
  opens, scrolls to and flashes a bucket's row (`reveal(bucket)`).
