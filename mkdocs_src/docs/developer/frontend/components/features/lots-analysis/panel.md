# 🧭 Lots Analysis — The Panel

`LotsAnalysisPanel` is the parent of the feature group: intentionally thin in business logic and heavy in
orchestration. This page covers what it owns, the reward allocation, how it handles a `FAILED` analysis, and the
data-quality banner it renders.

## 🧭 `LotsAnalysisPanel` {: #lots-analysis-panel }

The panel:

- loads the initial payload and the selection payload in two separate `$effect`-driven requests
  ([Data flow](data-flow.md));
- resets `selectedLotIds`, shared zoom, and computed range when a new panel instance opens;
- keeps Gantt and Block 1 zoom synchronized through `sharedZoomStart` / `sharedZoomEnd`;
- bridges cross-component navigation (`table → Gantt`, `Gantt → table`, event marker → multi-lot selection);
- owns the custody modal lifecycle;
- owns the **reward allocation** — see [Reward allocation](#lots-reward-allocation).

### ⚖️ The matching method on screen

The panel owns `activeMethod`: a selector in its header, `lots-method-FIFO` / `lots-method-LIFO` (`aria-pressed`),
FIFO when the panel opens on an asset, never saved.

- `applyMain(response)` takes the common parts of a new answer — the market price line, the WAC lines, the range,
  `quote_base_quantity` — and hands the rest to `applyMethod(response, method)`.
- `applyMethod` takes the method's status, lots, Gantt, events, income markers, report and `stale_fx_pairs`.
- A switch runs `applyMethod` alone on the answer on screen: nothing is asked, and the common parts are not touched.
- The panel publishes the method whose block is on screen as `data-matching-method`.

The panel names the method in the labels it passes down (`matchingMethod`): the title (`brokers.lots.detailTitle`),
the table hint (`unifiedLotsHint`), the realized P&L of the modal and of the comparison tooltip (`fifoPnl`, a key whose
name says FIFO but whose text takes the method).

### 🎁 Reward allocation {: #lots-reward-allocation }

A second header selector, `lots-reward-allocation-selector` (a `ButtonGroup`, `data-state` = the current value), with
two buttons `lots-reward-allocation-OWN_LOT` and `lots-reward-allocation-MERGED`:

- `rewardAllocation` is `OWN_LOT` when the panel opens, never saved. `MERGED` is the «spread rewards across lots» mode;
- the selector shows only while the scope holds a `REWARD` / `REWARD_MERGE` lot event or a `REWARD` income event
  (`scopeHasRewards`), or while `MERGED` is on, so the user can always go back;
- it resets to `OWN_LOT` when the asset, the brokers or the panel's open state change the scope;
- in `MERGED` both POSTs (main and selection) add `reward_allocation: 'MERGED'`; in `OWN_LOT` the field is omitted.

## ⛔ A FAILED analysis {: #failed-analysis }

When `calculation_status === 'FAILED'`, the replay of the quantities broke on some transactions, so no lot is
reliable. The panel **explains and hides**.

**What `applyMain` keeps.** It takes no lot-derived section: `lots`, `gantt_segments`, `lot_events` and
`income_events` become `[]` whatever the answer holds (`lotSection()`). The backend sends them `null` (its half of the
contract is in [Lots Analysis Service](../../../../backend/transactions/lots_analysis_service/index.md)), but a cached answer
may still carry them.

- It keeps `market_price_history` — the asset's price, independent of the lots, read with `asArray` like the WAC lines
  and never through `lotSection()`.
- It keeps `broker_wac_history`, `cumulative_wac_history`, `quote_base_quantity`, the computed range and
  `data_quality`.
- The selection prunes to empty and, with no visible lot, `effectiveSelectionIds` is empty: no selection fetch is
  sent.

**What is drawn.** `LotWacPriceChart` draws only the WAC lines and the market price line (no bubbles or markers);
`LotGanttChart`, `UnifiedLotsTable` and `LotComparisonChart` are not rendered.

**The issues split.** `partitionLotIssues(issues, failed)` (`lotDataQualityHelpers.ts`) sends the issues flagged
`message_params.fails_analysis === true` to `LotAnalysisFailedNotice` (the `failure` half), rendered first, and leaves
the others to `LotDataQualityBanner` (the `banner` half), rendered after it. On a `FAILED` answer these are the gaps of
the WAC lines (missing rates, `MISSING_COST_BASIS`) and of the market price line (missing rates). The backend flag
decides: the frontend keeps no copy of `_QUANTITATIVE_FAILURE_CODES`.

### 🚨 `LotAnalysisFailedNotice`

The notice (red, `role="alert"`, `lots-analysis-panel-failed`) explains the failure (`brokers.lots.analysisFailed`),
then lists the rows of `buildFailureRows` (`lotDataQualityHelpers.ts`) under `brokers.lots.analysisFailedFix`:

- one row per (code, `transaction_id`), the first occurrence winning;
- ordered by `transaction_date` (undated last), then transaction id (none last), then code — all read from
  `message_params`.

A row shows:

- the day;
- the broker, named from the panel's `brokers` through `resolveBrokerName`, whose `#<id>` default only covers a broker
  outside that list;
- the message. `missing_quantity` is written as a lot quantity (`formatExactDecimal` on the backend's decimal string,
  up to the 10 decimals of its column) and masked under privacy (`maskableQuantity`), following the toggle in place.
  `dataQuality.shortTransferNotSupported`, `shortAdjustmentNotSupported` and `fifoSourceQuantityMissing` print no
  broker id;
- a **Go to transaction** button to `/transactions?highlight=<id>` (`handleGotoTransaction`) when the issue names a
  transaction. `related_transaction_id` is never offered: it may name a partner leg the user cannot see.

## 🩺 The data-quality banner {: #data-quality-banner }

`LotDataQualityBanner` shows the issues `partitionLotIssues` leaves to it, folded when it mounts:

- the header (`lot-data-quality-toggle`, `aria-expanded`) counts **categories** — issue codes — not issues:
  `dataQuality.headerErrors` and/or `dataQuality.headerWarnings`, or `dataQuality.headerInfoOnly` when every category
  is info;
- unfolded, it draws one block per code (`lot-data-quality-issue-{code}`), errors first, then warnings, then info;
- the banner adds no total: two pools may be stated in different currencies, and each has its own day.

### 🔗 The Dashboard's pair actions

On an issue whose `cta_action` is `add_fx_pair`, `sync_fx_pair` or `sync_stale_fx` (`LOT_BANNER_ACTIONS`), the action
hangs on that issue's own line, drawn by the Dashboard banner's `DataQualityIssueActions`: the sync button above the
line, one «add» chip per pair under it, the same `data-testid`s as on the Dashboard.

- A click goes to the panel's own `PortfolioBannerActions` (see [Data-Quality Banner](../../../data-quality-banner/index.md)),
  built on the panel's report with `origin: 'lots-banner'`.
- Its forced reload asks the panel's analyses again and tells the host (`onRatesChanged`), whose report is asked again
  too.
- Other actions draw nothing here: `navigate_asset` would open the asset the panel is already on.

### 💬 Message lines

`buildIssueGroups()` (`lotDataQualityHelpers.ts`, beside `partitionLotIssues` and `buildFailureRows`) gives each block
its message lines: `IssueGroup.messages`, each `{key, messageKey, params}` and drawn as a `lot-data-quality-message`, in
the order their issues came.

- The code's issues **on a lot** — a finite `message_params.lot_id`, the lot visible or not — share **one** line, the
  first one's: they say the same thing of different lots, and the visible ones are the chips.
- Each issue **without a lot** — `lot_id` null, absent or not a number — gets a line of its own, with its own params.
- The same message key with the same params makes one line.

The issues without a lot are:

- each orphan income or cost pool (`ASSET_INCOME_NO_ELIGIBLE_LOTS` / `ASSET_COST_NO_ELIGIBLE_LOTS`, one issue per
  pool) with its amount, currency and day;
- each linked charge waiting for a parent after the end of the analysis (`ASSET_COST_LINKED_PARENT_AFTER_RANGE`, one
  issue per charge, with the parent's day as `parent_date`);
- each charge linked to an income no lot earned (`ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`, one issue per charge,
  with the income's day as `parent_date`);
- each `MISSING_FX_RATES` notice: `dataQuality.missingFxRates` for the pairs with a provider, with their date range;
  `dataQuality.missingFxRatesManual` for the manual pairs.

### 🏷️ Lot chips

The code's visible lots become chips (`lot-data-quality-chip-{lotId}`, labelled `brokers.lots.lotLabel` with the
opening date) after `dataQuality.affectedLots`.

- They are ordered by opening date then id, with a `#index` when several share an opening day.
- A lot hidden by the **Open / Closed** filter has no chip.
- A click emits `onLotClick(lotId)`, and the panel pulses that lot's bubble in `LotWacPriceChart` (`pulseLot`).
