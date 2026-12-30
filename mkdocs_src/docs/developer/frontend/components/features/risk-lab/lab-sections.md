# 🕸️ Lab: Sections

How each section of the Correlation lab draws and discloses its results. What each section asks for, and the shared
window, are in [Lab: Selection and Requests](lab-selection.md#requests).

Paths are relative to `frontend/src/lib/features/risk/` unless stated otherwise.

---

## 🕸️ Correlation Section {: #correlation-section }

- **Triangle.** Only the strict lower triangle is drawn: the first asset has no row and the last has no column
  (`lowerTrianglePoints()` in `correlationHelpers.ts`). Fewer than two assets draw nothing.
- A cell prints ρ with two decimals. The tooltip gives ρ with three, its band, the observations and coverage of the
  pair, and each asset's three largest sectors and countries plus a folded rest. The colour scale runs red at −1,
  neutral at 0 and blue at +1.
- **Bands.** `correlationBand()`: `high` above 0.7, `inverse` at −0.3 or below; `near-identical` at 0.9 or above
  (`NEAR_IDENTICAL`).
- **Lists.** `topPairs()` lists only `high` pairs (*The most alike*) and `inverse` pairs (*The ones that offset*), five
  each. Past `PAIR_LIST_THRESHOLD` (20) assets it lists eight, and the lists move ahead of the matrix on `lg` screens.
- The *opposite* tag starts at `OPPOSITE = −0.7` (`CorrelationPairsList.svelte`); a pair's colour follows the
  heatmap's polarity. A click on a listed pair reveals, highlights and opens its cell, and a second click closes it
  (`selectPair()`, `CorrelationHeatmap.svelte`).
- **Orderings.** `similarity`, the default, is `clusterOrder()`: average-linkage clustering on `1 − |ρ|`, a missing
  pair at distance 1, ties broken by position. `type` follows the asset-type menu order, then the name. `name` sorts by
  name.
- `sector` and `region` use `dominantExposure()`: the key holding at least `DOMINANT_SHARE` (0.5) of the classified
  weight, *Other* left out. `exposureOrder()` then sorts named groups, *Diversified*, *Other* only and *Unclassified*.
- **Offered is not available.** All five modes are drawn always, in that order (`MODES`). One without its data is
  offered but unavailable: `aria-disabled`, not `disabled`, so its reason opens on a click or Enter. It carries a
  stable `data-disabled-reason` (`loading`, `failed`, `no-data`) taken from the read's state (`metadataStatus`).
- A chosen mode whose data goes away stops ordering the matrix (the caller's ordering is drawn and pressed) and
  applies again when the data returns. A type counts only when an asset has one.
- The sector and country distributions come from one bulk `GET /api/v1/assets?asset_ids=…` (`loadMatrixMetadata`),
  whose factory publishes `status` (`loading`, `ready`, `failed`) beside the three maps.
- **Badge rows.** Type, sector and region, in the order of the buttons: each group once with its count, in the order
  its ordering draws it (`typeOrder`, `exposureOrder`). An asset type shows its PNG icon, an asset without a type is
  *Unclassified*. A row too narrow folds to icon and count.

---

## 📉 Loss Table (L1°) {: #loss-table }

- **Columns by horizon**: Bad day, Bad month, Worst fall (with its `lasted N d` line), Below peak now, Rise to peak
  (`AssetSetLossComparisonSection.svelte`). The order is the point: a one-day loss printed beside a multi-year drawdown
  must not read as something to add up.
- **Signs.** The VaR/CVaR contract is positive and the drawdown contract negative. Both are drawn as falls with U+2212
  (`fall()`) and sorted as drawn (`drawnLoss()`), an unmeasured cell last. Every loss uses one red: no per-asset
  colour, no ranking.
- **Rows.** Rows come from the selected ids, so every analysed asset has one, and a blank is a dash whose tooltip
  explains it (`figureCell()`, `assetSetTable.ts`).
- **Widths.** Each figure column opens at its title's measured width, which is also its minimum (`titleWidth()` in the
  section, over `headerWidth()` of `riskReturnLevel.ts`).
- **Mixed outcomes.** `asset_set_drawdown` needs 2 observations and every other per-asset analytic 20. So on a short
  window L1°'s request returns the drawdown `ok` beside the two VaR instances and the move KPI `unavailable` (floors in
  [The Analytics](../../../../backend/risk/architecture/plugin_contract.md#analytics)).

---

## 📈 Move Table {: #move-table }

*How did each one move?* sits between L1° and L3° and is L1°'s positive twin. `AssetSetMoveComparisonSection.svelte`
draws it with the same `DataTable`, the same `figureCell()` and the same title-width rule.

- **One request, one calendar.** It sends nothing of its own: `buildBaseAnalytics()` adds an `asset_set_kpi` under
  `ASSET_SET_MOVE_KPI_INSTANCE` (`base-historical-asset_set_kpi-move`) to L1°'s request, only when the paid levels are
  off — the case of `lossController`. When one request carries both levels, the KPI already in it is on that calendar.
- The table also reads the 30-day `asset_set_var`'s `best_horizon` and `asset_set_drawdown`'s `largest_rally*` and
  `average_drawdown` fields from the same request. So a row never mixes two calendars, and the benchmark, which joins
  only L3°'s request, never moves it.
- **Rows.** `buildAssetSetMoveRows()` (`assetSetLevels.ts`) builds one row per selected id, in the selection's order.
  Each row's figures come from `readMoveFigures()` (`moveFigures.ts`), the reading the Dashboard's *How does it move?*
  block shares, so a field means the same figure on both.
- **Columns**: Best day, Best 30 days, Largest rally (dates and `lasted N d`), Gains / losses (Omega, drawn `1.22×`),
  Positive days, Semi-dev. A rally of 0 is a measured `0.0%` with no dates.
- Four `hiddenByDefault` columns are reached through the `ColumnVisibilityToggle` in the frame's header: Average day ±,
  Positive streak, Below peak, avg. (`asset_set_drawdown`'s `average_drawdown`, ≤ 0; a never-fallen asset prints
  `0.0%`) and Extreme days (the KPI's `extreme_day_ratio`, kurtosis / 3, drawn `2.4×`).
- **Signs.** A return is drawn signed with U+2212, in the gain tone above zero and the loss tone below
  (`SIGN_TEXT.riskTable`): the best 30 days of an asset that only fell are negative. An exact zero has no sign and no
  tone (`0.0%`). Every text a cell draws goes through `escapeHtml`.
- **Blank reasons.** `MOVE_BLANK_REASONS` (`moveFigures.ts`) maps the KPI's warnings that name assets in
  `details.asset_ids` to columns, as below. The dash's tooltip then shows the singular `risk.warnings.<code>`; any
  other blank shows `risk.assetSet.levels.blankNote`.

| Warning | Blank columns |
|---|---|
| `best_realization_undefined` | Best day, Average day ± (`meanUp`), Positive streak |
| `average_loss_undefined` | `meanDown` |
| `omega_undefined` | Gains / losses |
| `extreme_day_ratio_undefined` | Extreme days |

- Average day ± is one cell over `meanUp ?? meanDown`: it is blank only when both halves are. A single missing half is
  an inline dash in a measured cell that still carries the tooltip, worded from the reasons of its blank halves
  (`blankHalves`), or the blank note when the backend named none.
- **Frame.** Its amber alert covers only the move KPI (`degradedResults([moveKpi], MOVE_LABELS)`): a missing 30-day
  VaR or drawdown is already said under L1°. Its calculation details read the KPI, the 30-day VaR and the drawdown.
- It shares L1°'s loading, error, discarded and **Retry** states, because it shares L1°'s controller.

---

## ⚖️ Risk and Return (L3°) {: #risk-return }

- **Over time.** When the catalog offers the `trajectory_*` layers, `AssetSetComparisonLevels.svelte` draws
  `levels/L3Trajectory.svelte` for the selection, with no portfolio and the test-id prefix `risk-asset-set-l3`. The
  bullets below describe the whole-period section, which it keeps for a failed request, under a warning line.
- **Shared level.** `RiskReturnLevel.svelte` also renders the portfolio's L3. The lab declares
  `capabilities={{ratios: true, benchmark: benchmarkApplies}}` and no weight (`AssetSetRiskReturnSection.svelte`), so
  Beta and Correlation exist only with a measured benchmark.
- **Under a year.** The help of «Ann. return» changes when the figures cover less than a year (`underAYear`): it calls
  the return a projection, in place of the usual help. `measuredUnderAYear()` (`riskReturnLevel.ts`) reads the answers'
  own `calendar_days`, a week of tolerance; over time, the window's days decide.
- **Benchmark row.** `withBenchmarkRow()` (`assetSetLevels.ts`) adds a `ref-<id>` row for a benchmark outside the
  selection; a selected benchmark keeps its own row. `referenceRowsFirst()` (`riskReturnLevel.ts`) opens the table with
  it.
- **Chart and line.** The chart needs two placeable points. `capitalMarketLineAnchor()`
  (`frontend/src/lib/components/charts/scatterChartHelpers.ts`) anchors the line on a benchmark that carries one
  (`RiskReturnPoint.line`), else on the portfolio, which a selection never has: no benchmark, no line.
- The notes come from `riskReturnNotes()` (`riskReturnLevel.ts`): `above` and `line` only with a line, `return` and
  `priceOnly` always.
- The line is read, never computed: its slope is the answer's `capital_market_line_slope` and it starts at that same
  answer's `metadata.risk_free.annual_rate` (`publishedLine()`, `riskFreeRate.ts`). A selected benchmark takes its
  item's pair from `asset_set_risk_return`, asked with the reader's rate alone; another takes the pair of
  `asset_set_comparison`.
- Sharpe's and Sortino's helps take their `…WithRate` sisters when the rate the answers were charged
  (`usedRiskFreeRate()` of the comparison, else of the KPI) is not 0.
- **Period line.** `assetSetCalculationWindow()` (`assetSetLevels.ts`) reads the first result with metadata — from
  `end − calendar_days + 1` to `end`. It sets `narrowed` when that start is more than `NARROWED_AFTER_DAYS` (7) after
  the toolbar's start, or that end more than 7 days before the toolbar's end.
- The length is spelled in calendar units by `calendarLength()`.
- **Selection.** Rows and dots share the table's single selection. A selected asset's dot is drawn larger in the
  selection green, while the benchmark keeps its colour (`scatterChartHelpers.ts`).

---

## ⏮️ Replay (L4°) {: #replay }

- **One rung.** `AssetSetReplaySection.svelte` hands `L4WhatIf` the `replay` snippet only: no hypothetical shock and
  no simulation on an unweighted scope. The frame is `collapsible`, loads the scenario catalogue on first open, and
  passes `showMoney={false}`.
- **Controls.** `L4Replay.svelte` puts *No preset* first. A preset sets the dates; a quick range or a typed date drops
  the preset; both reset the answer. The quick ranges exclude `MAX`.
- The composition total is withheld when `portfolio_return` is null, as it is on every unweighted scope.
  `TornadoChart` drops the weight, contribution and amount columns when no row carries them
  (`levels/l4/TornadoChart.svelte`).
- **Lifetime.** A finished replay is discarded when the base signature moves, i.e. the selection or the dates
  ([The Panel Controller](../../../../backend/risk/architecture/frontend.md#panel-controller)), and after an accepted sync.
- Coverage, exclusion reasons and the suggested replay period are in
  [Replay Coverage](../../../../backend/risk/architecture/data_quality.md#replay-coverage).

---

## 🚩 Notices and Frames {: #notices }

- **One notice.** `partialNotice()` (`levels/partialNotice.ts`) runs over the results of the correlation section and
  the comparison levels, read through each section's `qualitySource()`. The replay hands it no results and keeps its
  own status.
- The levels' `qualitySource()` hands over, in page order, the daily VaR, the monthly VaR, the drawdown, the move KPI,
  the risk/return pair, L3°'s KPI and the comparison. Only `partial` results become badges.
- The two VaR instances are labelled *Bad day* and *Bad month* (`VAR_LABELS`, `AssetSetComparisonLevels.svelte`), and
  the move KPI by its table's title (`MOVE_LABELS`), since L3°'s KPI shares its code.
- The notice is blue, titled *Holdings without prices…*, only when every reason is `no_price_source`, and titled
  *Worth knowing…* when nothing is partial (`levels/RiskPartialNotice.svelte`).
- **One banner.** The sections' `dataQualityIssues` are merged by `mergeQualityIssues()` and rendered by
  [DataQualityBanner](../../../data-quality-banner/index.md) in `grouped` mode.
- `labQualityAction()` (`syncTargets.ts`) maps any `sync_*` action to the lab's own sync, `navigate_asset` and
  `navigate_fx` to navigation, and `add_fx_pair` to the panel's own `FxPairAddModal`, opened on the chip's pair
  (`addPairSides()`). The Dashboard's header reads the same function.
- **Frames.** `RiskLevelSection` keeps under each section only what did not come back (`levelErrorHealth()`,
  `levels/partialNotice.ts`), in an amber alert. It adds `answer_discarded` (`ANSWER_DISCARDED_CODE`,
  `frontend/src/lib/features/risk/riskPanelController.svelte.ts`) once the controller's re-asks are exhausted.
- The bound and the wording are in
  [The Panel Controller](../../../../backend/risk/architecture/frontend.md#panel-controller). The section bodies offer
  **Retry** (`loadBase(true)`) when they have no figure to show, for example `AssetSetCorrelationSection.svelte`.
- **Calculation details.** The frame's `<details>` (`levels/RiskLevelSection.svelte`) lists the observations,
  coverage, annualization factor and return basis. `levelMetadata()` (`levels/levelMetadata.ts`) collapses analytics
  that agree into one row, and leaves out `method`.
- **Manual links.** Each frame's book icon (`docsPath`) opens the theory: the correlation page, the risk metrics index
  for L1°, the move table and L3°, the historical replay page for L4°.
