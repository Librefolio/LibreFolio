# 🔬 Lots Analysis

The **Lots Analysis** feature group is the frontend drill-down for the lot engine, in FIFO or LIFO, with an optional
reward allocation. It is mounted from the **Dashboard Positions** tab and the **Broker detail Positions** tab, and
complements the aggregate portfolio and WAC views with a per-lot perspective: **price vs WAC**, **custody topology**,
**tabular inspection**, **value/return comparison**, and **lot-level chronology**.

---

## 🏗️ Architecture

```mermaid
graph LR
    API["🔌 <b>POST /portfolio/lots/analysis</b><br/><small>Main fetch + selection fetch</small>"]
    Panel["🧭 <b>LotsAnalysisPanel</b><br/><small>Shared state, fetch orchestration, modal control</small>"]
    WAC["📈 <b>LotWacPriceChart</b><br/><small>Block 1 · PMC / market price</small>"]
    Gantt["🗂️ <b>LotGanttChart</b><br/><small>Block 2 · lot life & custody</small>"]
    Table["📋 <b>UnifiedLotsTable</b><br/><small>Selection + row actions</small>"]
    Compare["📊 <b>LotComparisonChart</b><br/><small>Block 3 · value / return</small>"]
    Modal["🪟 <b>LotCustodyModal</b><br/><small>Lot detail drill-down</small>"]

    API -->|POST #1<br/>LOT_SUMMARY · GANTT_TOPOLOGY · EVENT_HISTORY · MARKET_PRICE_HISTORY · BROKER_WAC_HISTORY · CUMULATIVE_WAC_HISTORY · INCOME_EVENTS| Panel
    Panel -->|visibleLots + selectedLotIds| WAC
    Panel -->|visibleLots + selectedLotIds| Gantt
    Panel -->|visibleLots + selectedLotIds| Table
    Panel -->|effectiveSelectedLots + POST #2<br/>VALUE_HISTORY · RETURN_HISTORY| Compare
    Table -->|onCustodyCellClick| Panel
    Panel -->|modalLot + modalOpen| Modal

    style API fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style Panel fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style WAC fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style Gantt fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style Table fill:#f3e5f5,color:#1b1b1b,stroke:#6a1b9a
    style Compare fill:#ede7f6,color:#1b1b1b,stroke:#4527a0
    style Modal fill:#fce4ec,color:#1b1b1b,stroke:#ad1457
```

## 🧩 Component composition

| Component | Role | Key inputs / outputs |
|---|---|---|
| `LotsAnalysisPanel` | Orchestrating parent | Owns fetch lifecycle, shared selection, shared zoom, open/closed lot filter, and custody modal state ([The panel](panel.md)) |
| `LotAnalysisFailedNotice` | `FAILED`-analysis notice | Rendered only when `calculation_status === 'FAILED'`. Consumes the blocking `issues` and `brokers`, and emits `onGotoTransaction(transactionId)` ([A FAILED analysis](panel.md#failed-analysis)) |
| `LotDataQualityBanner` | Data-quality banner | Rendered when issues remain for it. Consumes `issues` and `lotDates` (lot id → opening date, for the visible lots), groups the issues with `buildIssueGroups`, and emits `onLotClick(lotId)` ([The banner](panel.md#data-quality-banner)) |
| `LotWacPriceChart` | **Block 1**: PMC / market price | Consumes `visibleLots`, WAC histories, `marketPriceHistory` (the lot-independent `market_price_history`), lot events, income events, `quoteBaseQuantity`, and shared zoom. Emits `onSelectionChange`, `onZoomChange`, and `onEventDoubleClick` |
| `LotGanttChart` | **Block 2**: lot life & custody | Consumes `visibleLots`, `ganttSegments`, lot events, shared zoom, and open/closed toggle state. Emits `onSelectionChange`, `onZoomChange`, and `onRowDoubleClick` |
| `UnifiedLotsTable` | Tabular lot inspection | Consumes `visibleLots`, `selectedLotIds`, brokers, and currency. Emits `onSelectionChange`, `onCustodyCellClick`, `onViewGanttLot`, and `onGotoOpeningTransaction` |
| `LotComparisonChart` | **Block 3**: value / return comparison | Consumes `effectiveSelectedLots`, `valueHistory`, `returnHistory`, `incomeEvents`, `currency`, and `xAxisRange` |
| `LotCustodyModal` | Lot drill-down modal | Always mounted by the panel with `open={modalOpen}`; the modal itself opens its `ModalBase` only when `open && lot != null`. Receives the selected lot plus its filtered `lotEvents` timeline |

### 📐 Render order inside `LotsAnalysisPanel`

The template renders the feature group in this exact order:

1. `LotAnalysisFailedNotice` (only on a `FAILED` analysis)
2. `LotDataQualityBanner` (when issues remain for it; on a `FAILED` analysis, only those that did not break the
   replay): one block per issue code, with its message lines and its lot chips
3. `LotWacPriceChart`
4. `LotGanttChart` (not on a `FAILED` analysis)
5. `UnifiedLotsTable` (not on a `FAILED` analysis)
6. `LotComparisonChart` (not on a `FAILED` analysis)
7. `LotCustodyModal` (always mounted after the main panel block; it shows only while `modalOpen` is true and a lot is
   set)

## 📚 Pages

- 🔄 **[Data flow](data-flow.md)** — the two fetches, the steps of the histories, the shared selection, the custody
  modal drill-down.
- 🧭 **[The panel](panel.md)** — the matching method, the reward allocation, a `FAILED` analysis and the data-quality
  banner.
- 📈 **[The charts](charts.md)** — the WAC and price chart, the Gantt and its marker tooltips, the comparison chart.
- 📋 **[Table and modal](table-and-modal.md)** — the lots table, the custody modal, transfers across the scope's edge,
  quantities and prices.
- 🧪 **[`data-testid` reference](test-ids.md)** — every literal test id of the feature group.

## 🔗 Related

- ⚙️ **[Backend FIFO Lot Engine](../../../../backend/transactions/fifo_lot_engine/index.md)**
- 🧮 **[Backend Lots Analysis Service](../../../../backend/transactions/lots_analysis_service/index.md)**
- 📚 **[FIFO Lot Analysis Theory](../../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)**
