# 🛡️ Dashboard Risk Tab {: #dashboard-risk-tab }

The **Risk** tab of the Dashboard and of Broker Detail mounts `levels/RiskLevelsPanel.svelte`: one
`createRiskPanelController`, a header (`levels/RiskPanelHeader.svelte`), the shared notice and the levels L1–L4, with
the *How does it move?* block between L1 and L2. What users see is in the
[Risk Tab](../../../../../user/dashboard/risk/index.md) user page; which analytics each level asks for is in
[By Level](../../../../backend/risk/architecture/plugin_contract.md#by-level).

Paths are relative to `frontend/src/lib/features/risk/` unless stated otherwise.

---

## 🏠 Hosts and Waves {: #dashboard-hosts }

Both pages reach the panel through one host, `frontend/src/lib/features/portfolio-view/PortfolioRiskTab.svelte`,
mounted by `PortfolioView.svelte`. The two branches pass the same props with a different scope.

| Page | Scope | What differs |
|---|---|---|
| Dashboard | `broker_ids`: the brokers of the report on screen (`appliedBrokerIds`): the owned ones with a share above 0 (`getOwnedBrokers()`, `frontend/src/lib/stores/reference/brokerStore.ts`) or the subset the broker filter keeps | A subset of the owned brokers sets `internalSubset`, which prints `risk.internalSubset`. `scopeValue` is the summary's net worth, which belongs to the same brokers; `assetIds` are the summary's holdings. |
| Broker Detail (the `broker` branch) | `broker_ids: [broker.id]` | `scopeValue` is that broker's net worth; `internalSubset` is always `true`, and `wholeBroker` asks the broker whole. |

- **No owned broker, no request.** The Dashboard branch mounts the panel only when `canAsk` (derived in
  `PortfolioView.svelte`). Otherwise the host shows `common.noData`, or a spinner while the brokers load.
- **Asset Detail** mounts the same panel through `AssetRiskTab.svelte` with `{kind: "asset", asset_id}`
  (`oneAsset`): no L2 and no L3, no **Sync** in the header (the page's toolbar holds the one Refresh), and the
  risk-free rate field under the period line. On a phone its label is on the left and its field at the row's right
  edge.
- **Waves.** The controller opts into `includeDrawdownSummary`, `includeMonthlyVar`, `includeRateShock` and, except on
  one asset, `includeRiskReturn` (options in
  [The Panel Controller](../../../../backend/risk/architecture/frontend.md#panel-controller)).
- The historical wave reads the portfolio's TWRR
  ([The Primary Series](../../../../backend/risk/architecture/request_flow.md#primary-series)), which is why deposits and
  withdrawals are neither gains nor losses here.

---

## 📉 How Much Can It Hurt? {: #dashboard-hurt }

`levels/L1HowMuchItHurts.svelte`, over `historical_var` (two instances), `drawdown_summary` and `historical_kpi`
(`L1_CODES`, `levels/RiskLevelsPanel.svelte`).

- **Cards.** `buildHurtRows()` (`levels/levelHelpers.ts`) builds day → month → worst. The day and month cards lead
  with the CVaR at 95 %; the VaR stands in only when the CVaR is absent, and is drawn as the histogram's cut.
- The 30-day horizon is the lab's: see [Requests](lab-selection.md#requests), *Bad month*. The month card also names
  its worst observed 30-day stretch (`worst_horizon`) when it lost. A rung whose analytic failed is omitted, never
  zero-filled.
- **Worst fall.** The depth comes from `drawdown_summary`, falling back to `historical_kpi`; the duration follows the
  depth's source, so the two never come from different analytics.
- The *recovery needed* line is computed by the backend, not here: `drawdown_summary`'s
  `maximum_drawdown_trough_to_peak_ratio` (`required_recovery_return()`,
  `backend/app/services/financial_math/returns.py`: −50 % needs +100 %), read as it comes.
- It shows only on the summary's own depth (`summaryDepth`) for a fall above 0. No fallback: a depth from
  `historical_kpi` has no recovery. A `null` omits the line, as L1 omits every absent sub-measure.
- A total loss has no recovery either: the backend leaves the ratio `null` and states the `total_loss_no_recovery`
  warning, which does not degrade the result
  ([The Drawdown Episode](../../../../backend/risk/architecture/plugin_contract.md#drawdown-episode)).
- **Current drawdown.** `buildCurrentDrawdown()` returns `null` at a peak, so the card exists only below one. Its
  *recovery needed* line is the backend's `remaining_to_peak_ratio`, read as it comes; it is `null` for a total loss,
  and the line is then omitted.
- **Tail measures as second rows** (`buildTailMeasures()`, `levels/l1/l1Helpers.ts`). The worst realization sits under
  the day card. Drawdown at risk, conditional drawdown at risk and the ulcer index sit under the worst fall, above the
  underwater chart (`levels/l1/UnderwaterChart.svelte`).
- **Histogram.** `buildReturnHistogram()` (`l1Helpers.ts`) flags the bin holding the VaR cut (`holdsCut`), drawn
  amber, and the bins wholly beyond it (`belowCut`), drawn red.
- The straddling bin is the amber `holdsCut` one and is never counted as tail: its `belowCut` is false, as stated in
  `levels/l1/ReturnHistogram.svelte` and applied by `barClass()`. A bar's `title` gives its range.
- **Money.** `lossMoney()` is `scopeValue` × loss (`L1HowMuchItHurts.svelte`), shown only for a positive
  `scopeValue`: the net worth of the brokers the filter keeps on the Dashboard, that broker's own on Broker Detail.
- **Labels and links.** Each card prints a `technicalName` line
  (`frontend/src/lib/components/ui/display/RiskMetricCard.svelte`, keys `risk.levels.l1.technical.*`) and links its
  own metric page (`DOC_PATHS` and `TAIL_DOCS`).
- **How does it move?** `levels/HowItMoves.svelte`, under L1, reads L1's own answers through `readMoveFigures()`,
  as the lab's [Move Table](lab-sections.md#move-table) does. It asks nothing and has no alert of its own: what failed
  is said once, in L1's frame.

---

## 🧩 Diversification {: #dashboard-diversification }

`levels/L2Diversification.svelte`, over `risk_contribution` (current composition, portfolio scope only:
[The Analytics](../../../../backend/risk/architecture/plugin_contract.md#analytics)) and `correlation` (historical wave).

- **Rows.** `buildDivergenceRows()` (`levels/levelHelpers.ts`) drops a row without weight, contribution or gap and
  sorts on the signed gap the backend publishes (`divergence`, contribution less weight). Eight rows show before
  *Show all* (`visibleRows`).
- **Lead.** `leadDivergence()` returns the top row only when its gap reaches 5 points (`minimumGap`);
  `levels/RiskLevelsPanel.svelte` words it.
- **Cards.** `buildConcentration()` returns the effective number of assets and the diversification ratio together or
  not at all. The first card's caption compares the index with the measured rows — above, below or equal
  (`effectiveAssetsReading`). The ratio's example and ceiling are the backend's `volatility_reduction` and
  `diversification_ceiling`.
- `uncoveredWeight()` reads `cash_weight` and its two published parts, `held_cash_weight` and `excluded_weight`, worded
  by `uncoveredCaption`. A card whose metric the scope lacks is not drawn.
- **Matrix.** The shared heatmap ([Correlation Section](lab-sections.md#correlation-section)) gets its types, sectors,
  regions and read status from its own `createMatrixMetadata()`, so it offers the five orderings and the badge rows as
  in the lab. When no pair reaches `NEAR_IDENTICAL`, a line says so (`hasRedundantPair`).

---

## ⚖️ Being Paid {: #dashboard-being-paid }

`levels/L3Benchmark.svelte` (the picker) and `levels/L3RiskAdjusted.svelte` (table and chart), over the
historical `historical_kpi`, `asset_risk_return` in both waves and the on-demand `comparison`.

- **Perimeter.** The KPI and the comparison read the portfolio's own series (`historical` mode). `kpiPerimeter()`
  (`levels/l3Helpers.ts`) reads the KPI's `metadata.mode`, and the title appends `risk.levels.l3.perimeter.*` from it.
- **Benchmark.** Picker and store are in
  [Benchmark and Eligibility](../../../../backend/risk/architecture/frontend.md#benchmark). Instead of the lab's
  `labL3Waits()`, `measuredAssetIds={[]}`, so a held asset may be the benchmark.
- An effect asks the comparison once per `baseEpoch|benchmark` when the picker reports `set` and the catalogue is
  `ready`. It asks also when the answer on screen is `comparisonStale`, kept across a change of the risk-free rate
  alone. Any other state bumps the generation and drops the answer.
- **Rates.** The comparison runs on `historical` with the reader's risk-free rate as both parameters
  (`riskFreeParameters()` in `L3Benchmark.svelte`), the value `RiskLevelsPanel` reads from the shared store. It is the
  same rate as the lab's ([Requests](lab-selection.md#requests), *Rates*); its field sits beside the picker.
- **Table and chart.** The shared `RiskReturnLevel` ([Risk and Return (L3°)](lab-sections.md#risk-return)), with
  `capabilities={{weight: true, ratios: true, benchmark: benchmarkApplies}}`. `benchmarkApplies` is a measured beta or
  a benchmark row, not the lab's `status === 'ok'`.
- **One basis per row.** The holdings, their weights and what is outside come from the current-composition
  `asset_risk_return`. The portfolio's row and dot come from the KPI and from the historical `asset_risk_return`, on
  its real series (`levels/l3Helpers.ts`). With no measured benchmark the line runs through the portfolio.
- **A portfolio younger than the analytic's minimum** has its historical answer refused: the holdings stay, the
  portfolio's row is dashes, with no dot and no line, and the level says why.
- **The line.** Slope and intercept come from the answer that placed the anchor's dot (`capital_market_line_slope`,
  `metadata.risk_free`): the historical `asset_risk_return` for the portfolio, the current-composition one for a held
  benchmark, `comparison` for one not held.
- `weight: true` adds the weight column and the dot-size note (`riskReturnLevel.ts`). Widths and visible columns
  persist under `storageKey="risk-l3"`, and the column menu sits in the level's header. Only a click on a column title
  sorts.
- **Dashes.** A blank figure has the `blankNote` tooltip, an uncalculated ratio a bare dash, the benchmark's own beta
  and correlation `referenceItself`, and a benchmark nobody holds `notHeld` under the weight.
- **Moving figures.** A measured figure is the tables' shared `TweenedCell` (`components/table/`): it starts at its
  value, so a table drawn, sorted or paged never counts up. It moves from the old value to the new one only when a new
  answer changes the figure of the same row (a new risk-free rate); another row's, column's or time-bar instant's figure
  jumps (its `jumpKey`), and so does every cell under `prefers-reduced-motion` or with more than 50 rows in view.

---

## 🔮 What If…? {: #dashboard-what-if }

`levels/L4WhatIf.svelte` takes three snippets — `L4Replay`, `L4Shock`, `L4Simulation` — and a fourth tool, the rates
scenario (`L4Rates`). That one is passed as the `rates` snippet when `rate_shock` answers `ok`, or as a `notes` snippet
pointing to the profile tab when a bond's duration is missing (`rateShockAvailability()`, `levels/l4/scenarioHelpers.ts`).
The catalogue offers `rate_shock` on one asset only, so the Dashboard and Broker Detail show three tools. The frame is collapsible and loads the
[scenario catalogue](../../../../backend/risk/architecture/data_quality.md#scenario-catalog) on first open.

- **Tool selector.** With more than one snippet the level is `selectable`: one *Add:* button per tool, always in
  `L4_TOOLS` order (replay, shock, rates, simulation).
- The open set is read at mount from `risk.l4.openTools` in user storage, so the Dashboard and every broker page share
  it, and written by `add()` and `close()`; `close()` also resets that tool's analysis. Folding the frame unmounts the
  body (`levels/RiskLevelSection.svelte`) and keeps the controller's answers.
- **Replay.** Controls and lifetime are the lab's ([Replay (L4°)](lab-sections.md#replay)); coverage, exclusions and
  the suggested period are in [Replay Coverage](../../../../backend/risk/architecture/data_quality.md#replay-coverage).
- On a weighted scope the excluded weight becomes a zero-return residual
  (`backend/app/services/risk_plugins/stress/plugin.py`), worded by `excludedHeader()` (`levels/l4/L4Replay.svelte`).
  `showMoney` follows the result's scope (`scopeKind === 'portfolio'`) unless the parent passes it, so the total
  sentence and the amounts show here.
- **Shock.** A preset click adopts the scenario's dimension and bucket shocks and runs it (`levels/l4/L4Shock.svelte`).
  Nothing runs without buckets; editing a bucket clears the preset and the answer. A note shows when
  `classification_coverage < 1`.
- **Simulation.** Defaults and the five modes are in
  [Simulation Parameters](../../../../backend/risk/architecture/quant_workers.md#simulation-parameters). In the UI the sampling
  select exists for GBM only (`levels/l4/L4Simulation.svelte`), the seed input is hidden on QMC, and
  `SOBOL_START_INDEX` is fixed at 0.
- The answer shows the terminal mean, the probability of loss and the P5–P95 band, the drift-uncertainty note and
  `SimulationProvenance`. The model warning is drawn in the simulation box only (`L4WhatIf`).
- **Disclosure.** L4 keeps its own: every degraded status, named per step (`L4_STEP_LABELS`,
  `RiskLevelsPanel.svelte`), its reasons, its errors with discarded runs and its metadata. The replay enters through
  `replaySectionView()`, so its warnings are read in the replay block alone.

---

## 🚩 Notices and Refresh {: #dashboard-notices }

- **Header.** `levels/RiskPanelHeader.svelte` draws the title and subtitle, the period line, **Sync** (not on one
  asset) and the guide's icon. Under it come the load error and the [DataQualityBanner](../../../data-quality-banner/index.md)
  in `grouped` mode over the controller's merged issues.
- Its `handleQualityAction()` goes through the lab's `labQualityAction()`
  ([Notices and Frames](lab-sections.md#notices)): any `sync_*` opens the header's own `PageSyncModal`, `navigate_asset`
  and `navigate_fx` navigate, and `add_fx_pair` opens its `FxPairAddModal`.
- **Sync targets.** `buildSyncTargets()` over the host's `assetIds` — on the Dashboard the summary's holdings, which
  follow the broker filter — and the configured pairs between their currencies and the target. The button is disabled
  when both are empty.
- After a sync, the controller's `handleSynced()` marks the answers stale, drops the on-demand ones and reloads the
  base; then the host's `onsynced` reloads its own data (`handleRiskSynced()` in `PortfolioView.svelte`).
- **Notice.** The shared notice is described in [Notices and Frames](lab-sections.md#notices). Here it reads the L1
  results, `risk_contribution`, `correlation` and the L3 results (`levels/RiskLevelsPanel.svelte`).
- It groups each partial badge under the first level that renders it (`levelOf`), so the KPI that L1 and L3 both show
  is named under L1. It names the two VaR instances as the levels show them (`L1_LABELS`).
- The L1–L3 frames keep only `unavailable` and `failed` (`levelErrorHealth`); L4 keeps its own (above). Calculation
  details are per level, as in [Notices and Frames](lab-sections.md#notices).
- **Refresh and retry.** No level has a **Retry** button. The page's Refresh (`handleSync()` in
  `PortfolioView.svelte`) bumps `refreshVersion`, which the controller turns into `loadBase(true)`
  (`frontend/src/lib/features/risk/riskPanelController.svelte.ts`).
- Re-asks, `answer_discarded`, the page cache and `loadError` are in
  [The Panel Controller](../../../../backend/risk/architecture/frontend.md#panel-controller). A price catch-up reloads the base
  waves on screen by itself, in silence (`loadBase(false, true)`), not through `refreshVersion`; the on-demand analyses
  are left alone.
- Here `onrefreshfailed` toasts `risk.states.loadFailed`, `setTweenHydration()` stops cached cards from counting up,
  and `loadError` replaces the notice and the levels.
- **Signature.** A new period, currency or scope discards the on-demand answers and relaunches only those in flight
  ([The Panel Controller](../../../../backend/risk/architecture/frontend.md#panel-controller)). L3's comparison is asked again
  by its own effect (`levels/L3Benchmark.svelte`).
- **Manual links.** Every level's book icon opens the risk-metrics index without an anchor, which would break on the
  translated sites (`levels/RiskLevelsPanel.svelte`). Cards and second rows link their own metric pages
  (`levels/L1HowMuchItHurts.svelte`, `levels/L2Diversification.svelte`).
