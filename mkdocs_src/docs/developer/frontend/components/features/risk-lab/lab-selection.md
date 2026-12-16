# 🧺 Lab: Selection and Requests

The **Correlation** tab of the Assets page runs the risk engine on a hand-picked selection of assets. This page covers
how the selection is built and kept, how the engine's eligibility verdicts are used and which request each section
sends. How the sections draw their answers is in [Lab: Sections](lab-sections.md).

Paths are relative to `frontend/src/lib/features/risk/` unless stated otherwise.

---

## 🗺️ Source Map {: #source-map }

| Source | Responsibility |
|---|---|
| `frontend/src/routes/(app)/assets/+page.svelte` | Mounts the lab on the Correlation tab with the page's full asset list and hides the list filters there. Its toolbar's **Sync selection** and **Reload All** call the lab's `openSync()` and `reload()`; `onfitperiod` moves the toolbar range; `targetCurrency` is `defaultDisplayCurrency`, the user's Default Currency (the instance's as fallback). |
| `AssetSetRiskPanel.svelte` | The lab: selection card, eligibility, holdings command, benchmark picker snippet, banner and notice, and the sections. |
| `assetSetSelection.ts` | Opening selection, persistence, bulk actions, `labBenchmarkId()`, `labL3Waits()`. |
| `eligibility.ts` | Reads and words the engine's verdicts; batches; `fitPeriodOffer()`. |
| `LabAssetPicker.svelte` | The **+**: `AssetPickerPanel` in multi mode. |
| `AssetSetCorrelationSection.svelte`, `CorrelationHeatmap.svelte`, `CorrelationPairsList.svelte`, `correlationHelpers.ts`, `matrixMetadata.svelte.ts` | Correlation section. |
| `AssetSetComparisonLevels.svelte`, `AssetSetLossComparisonSection.svelte`, `AssetSetMoveComparisonSection.svelte`, `AssetSetRiskReturnSection.svelte`, `RiskReturnLevel.svelte`, `assetSetLevels.ts`, `assetSetTable.ts` | L1° (losses), the move table (best moments) and L3° (risk and return). |
| `AssetSetReplaySection.svelte`, `levels/l4/L4Replay.svelte`, `levels/l4/TornadoChart.svelte` | L4° (historical replay). |
| `levels/RiskLevelSection.svelte`, `levels/RiskPartialNotice.svelte`, `levels/partialNotice.ts`, `levels/levelMetadata.ts`, `syncTargets.ts` | Section frames, the shared notice, banner actions. |

The UI strings live under `risk.assetSet.*` (lab-only) and `risk.levels.*` (shared with the Dashboard).

---

## 🧺 Selection {: #selection }

### 🚪 Opening Selection {: #opening-selection }

`resolveInitialSelectionWithSource()` (`assetSetSelection.ts`) picks the first rung that yields ids, and the card
publishes it as `data-selection-source`:

1. **`persisted`** — the last selection, stored in `localStorage` under `lf_<userId>_assetGlobal.riskSelection.v1`,
   intersected with the page's list, so deleted or merged ids drop out.
2. **`mine`** — the assets held on `dateEnd` in every accessible broker. `heldAssetIds()` reads a light
   `fetchReport()` without the daily and allocation histories, asks once more when it answers `null`, and keeps only
   ids of the page's list.
3. **`fallback`** — the `FALLBACK_SELECTION_SIZE` (6) active assets with the most transactions, ties by id.

Every rung is capped at `MAX_SELECTED_ASSETS` (100), the API's limit for the scope. A change the user makes while rung
2 is loading wins: the late seed is dropped (`selectionTouched`). Every later change is written back.

### 🧰 Bulk Actions and Holdings {: #bulk-actions }

- `applyBulkAction()` acts on `candidates`: the page's list minus the `ineligible` assets. Neither the **+** filters
  nor the Assets-tab filters narrow it. `all` adds every candidate, inactive ones included, up to 100; `none` empties
  the selection, parked assets included; `invert` swaps the candidates and leaves parked assets where they are.
- **My assets** runs `runHoldingsPreset(brokerId | null)`. It **replaces** the selection with the assets held on
  `dateEnd` (all accessible brokers, or one), sliced to 100, ineligible ones included. It is a command, not a filter: a
  date change does not run it again.
- A failed report shows `risk.states.loadFailed`; nothing held leaves the selection as it was and shows
  `risk.assetSet.preset.noneHeld`.
- The **+** is `LabAssetPicker.svelte`, a thin wrapper around
  [AssetPickerPanel](../../core-ui/select/asset-picker-panel.md#assetpickerpanel) in multi mode. Rows come in name order, the search runs
  over the name, the currency and the type label (`searchText`), and `room = 100 − selection size`. The panel's own
  behaviour (Select visible, filters, blocked section) is documented there.

### ✅ Eligibility in the Lab {: #eligibility }

The rules behind `POST /api/v1/risk/eligibility` — the reasons, the 20-quote floor, the seven-day lateness,
`common_range` and `suggested_range` — are in
[Analysis Eligibility](../../../../backend/risk/architecture/data_quality.md#eligibility). The lab uses the verdicts in three ways:

- **The whole list is asked**, in batches of `ELIGIBILITY_BATCH` (500, `eligibility.ts`), after a 300 ms debounce
  (`ELIGIBILITY_DEBOUNCE_MS`). It is asked again when the list, the period or the currency changes; a superseded
  answer is dropped. A failed call leaves no verdict: every asset stays selectable and the card shows
  `risk.assetSet.eligibilityFailed`.
- **An `ineligible` asset is parked.** It stays in `selectedAssetIds` as a dashed chip, with the reasons in its
  tooltip, but only `analysedIds` reach the sections. The counter shows `analysedIds.length` of `candidates.length`.
  A warning chip is analysed.
- **The selection is asked again on its own** (`selectionVerdicts`), so that unselected assets cannot narrow the
  period offered. `fitPeriodOffer()` returns the answer's `suggested_range` when at least one selected asset is
  neither `eligible` nor `no_price_history`.

The ranges survive only a single-batch answer, which a selection of at most 100 ids always is. The strip's button calls
`onfitperiod`; the page clears its preset badge and applies the range to the toolbar.

---

## 🔌 Requests and the Shared Window {: #requests }

Each section owns a controller (`createRiskPanelController`). The sections mount only under
`{#if analysedIds.length > 0 && eligibilityKnown}`, so an empty selection never reaches the API. Which analytics each
section asks for is the table in [By Level](../../../../backend/risk/architecture/plugin_contract.md#by-level).

| Section | Controller | Benchmark |
|---|---|---|
| Correlation | `AssetSetCorrelationSection.svelte` | Never |
| L1° *How much did each of these hurt?* | `lossController`, `includeAssetSetLossLevels` (`AssetSetComparisonLevels.svelte`) | Never |
| *How did each one move?* | `lossController`: the same request as L1°; `AssetSetMoveComparisonSection.svelte` reads its KPI by instance (`ASSET_SET_MOVE_KPI_INSTANCE`) | Never |
| L3° *What did each of these pay for its risk?* | `RiskControllerHost`, `includeAssetSetPaidLevels` | `assetSetBenchmarkId` |
| L4° *What if…?* | `AssetSetReplaySection.svelte`, replay on demand | Never |

- **Rates.** The reader's risk-free rate is one value for every risk page, in percent, kept per user in the browser
  (`riskFreeRateStore.svelte.ts`, 0 % until set). It is set from `RiskFreeRateField.svelte`, beside «Compare with» in
  the lab's benchmark row.
- **Who reads it.** L1° and L3° read the rate (`AssetSetComparisonLevels.svelte`); correlation and replay keep
  `appliedRiskFreePercent: 0`, since nothing they ask reads a rate and a change would only re-ask them.
- **Both parameters.** Every analytic that declares the two rate parameters gets the same annual fraction for both (`riskFreeParameters()`,
  `riskFreeRate.ts`): the Sharpe's rate is the threshold of Sortino, Omega and the semi-deviation. `asset_set_risk_return`, which
  has no target, takes the rate alone (a target is refused there).
- **Bad month.** `MONTHLY_VAR_HORIZON_DAYS = 30` calendar days (`riskAnalysisHelpers.ts`). The engine turns them into
  observations at the observed frequency — about 21 on a trading-day calendar, 30 on an every-day one — as explained in
  [Value at Risk](../../../../../financial-theory/technical-analysis/risk-metrics/value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length).
- **One calendar per request.** The engine prepares one joint calendar per request from the scope, the window and the
  currency ([Request Flow](../../../../backend/risk/architecture/request_flow.md#request-flow), step 6). Requests that agree on
  those three share it, so a matrix cell, an L1° row and an L3° dot cover the same dates.
- **The benchmark's window.** A benchmark joins only L3°'s request, so only L3°'s window can move with it; its period line says so. How a short
  history narrows the calendar is in
  [Alignment](../../../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs).
- **L3° waits.** `labBenchmarkId()` passes a benchmark only in state `set`. `labL3Waits()` keeps L3°'s controller
  unmounted while the picker is `pending`, or while a chosen benchmark waits for the lab's verdicts. So L3° asks once
  and never tries a benchmark that turns out `blocked`.
- **Beta and Correlation** columns follow the answer, not the choice:
  `benchmarkApplies = benchmarkId !== null && comparison.status === 'ok'` (`AssetSetComparisonLevels.svelte`).
- **Sync and reload.** `openSync()` opens a `PageSyncModal` on the selection's prices and the configured FX pairs that
  convert them (`buildSyncTargets()`, `syncTargets.ts`).
- **After a sync or a reload** (an accepted sync, or `reload()`), the panel calls `invalidateRisk()` and bumps the `refreshVersion` it hands
  every section (`syncGeneration`). The replay also forgets its answer (`AssetSetReplaySection.svelte`).
