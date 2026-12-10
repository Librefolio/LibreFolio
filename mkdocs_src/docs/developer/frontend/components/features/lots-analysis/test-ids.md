# 🧪 Lots Analysis — `data-testid` Reference

The list below reflects the literal `data-testid` strings present in the component source files. Dynamic ids are
shown with placeholders.

## 🧭 Panel, notice and banner

| Component | `data-testid` values |
|---|---|
| `LotsAnalysisPanel` | `lots-analysis-panel` (with `data-matching-method`), `lots-method-selector`, `lots-method-FIFO`, `lots-method-LIFO`, `lots-analysis-panel-title`, `lots-analysis-panel-asset-link`, `lots-analysis-panel-close`, `lots-analysis-panel-error`, `lots-analysis-panel-loading`, `lots-reward-allocation-selector`, `lots-reward-allocation-{allocation}` (`OWN_LOT` / `MERGED`) |
| `LotAnalysisFailedNotice` | `lots-analysis-panel-failed`, `lots-analysis-failed-explanation`, `lots-analysis-failed-list`, `lots-analysis-failed-row-{code}-{transactionId}` (`none` in place of `{transactionId}` when the issue names no transaction), `lots-analysis-failed-date`, `lots-analysis-failed-broker`, `lots-analysis-failed-message`, `lots-analysis-failed-goto-{transactionId}` |
| `LotDataQualityBanner` | `lot-data-quality-banner`, `lot-data-quality-toggle`, `lot-data-quality-issue-{code}`, `lot-data-quality-message` (one per message line of a block), `lot-data-quality-chip-{lotId}`; the pair actions of `DataQualityIssueActions`: `data-quality-cta-{code}`, `data-quality-fx-pairs-{code}`, `data-quality-fx-pair-{slug}` |

## 📈 Charts

| Component | `data-testid` values |
|---|---|
| `LotWacPriceChart` | `lot-wac-price-chart`, `lot-wac-yaxis-toggle`, `lot-wac-yaxis-auto`, `lot-wac-yaxis-zero`, `lot-wac-toggle-absolute`, `lot-wac-toggle-percentage` |
| `LotGanttChart` | `lot-gantt-chart`, `lot-gantt-state-filter`, `lot-gantt-filter-open`, `lot-gantt-filter-closed`, `lot-gantt-scroll`, `lot-gantt-echart`, `lot-gantt-segment-{lotId}`, `lot-gantt-marker-{lotId}` (with `data-date` and `data-kinds`), `lot-gantt-sticky-axis`, `lot-gantt-legend`, `lot-gantt-legend-broker-{brokerId}`, `lot-gantt-legend-transit` |
| `LotComparisonChart` | `lot-comparison-chart`, `lot-comparison-value-yaxis-toggle`, `lot-comparison-value-yaxis-auto`, `lot-comparison-value-yaxis-zero`, `lot-comparison-mode-toggle`, `lot-comparison-mode-value`, `lot-comparison-mode-return`, `lot-comparison-empty`, `lot-comparison-echart`, `lot-comparison-estimated-at-cost-legend`, `lot-comparison-estimated-at-cost-swatch`, `lot-comparison-return-abs`, `lot-comparison-return-pct`, `lot-comparison-return-abs-pct-toggle`, `lot-comparison-return-yaxis-toggle`, `lot-comparison-return-yaxis-auto`, `lot-comparison-return-yaxis-zero` |

`lot-wac-price-chart` carries two state attributes:

- `data-state` is `drawn` when the chart draws, `empty` when it shows «No data available» instead;
- `data-price-line` is `drawn` when it also draws the market price line — out of «No data available», with a point of
  the line valued in the current **Abs** / **%** mode, the condition its series is pushed on — and `absent` otherwise.

## 📋 Table and modal

| Component | `data-testid` values |
|---|---|
| `UnifiedLotsTable` | `unified-lots-table`, `unified-lots-title`, `unified-lots-count`, `unified-lots-custody-{lotId}`, `reward-group-head`, `reward-entries-toggle`, `reward-entry`, `reward-entry-units`, `reward-lot-tag` |
| `LotCustodyModal` | `lot-custody-modal-title`, `lot-custody-modal-lot-id`, `lot-custody-modal-close`, `lot-custody-modal-summary`, `lot-custody-modal-opening-value`, `lot-custody-modal-value-source`, `lot-custody-modal-asset-income`, `lot-custody-modal-market-pnl`, `lot-custody-modal-total-pnl`, `lot-custody-modal-total-return`, `lot-custody-modal-net-breakdown`, `lot-custody-modal-allocated-fees`, `lot-custody-modal-allocated-taxes`, `lot-custody-modal-net-total-pnl`, `lot-custody-modal-net-total-return`, `lot-custody-modal-cash-yield`, `lot-custody-modal-states`, `lot-custody-modal-current-custody`, `lot-custody-modal-absolute-quantity-info`, `lot-custody-modal-custody-summary`, `lot-custody-modal-custody-summary-row-{index}`, `lot-custody-modal-custody-fragments-label`, `lot-custody-modal-custody-row-{index}`, `lot-custody-modal-current-custody-empty`, `lot-custody-modal-history`, `lot-custody-modal-history-row-{index}`, `lot-custody-modal-history-details-{index}`, `lot-custody-modal-history-empty`, `lot-custody-modal-footer-close`, `lot-custody-modal-footer-goto-transaction` |

!!! note "`lot-custody-modal` is the ModalBase's id"

    `LotCustodyModal` also passes `testId="lot-custody-modal"` to `ModalBase`, but that string is not a literal
    `data-testid` attribute inside `LotCustodyModal.svelte` itself.
