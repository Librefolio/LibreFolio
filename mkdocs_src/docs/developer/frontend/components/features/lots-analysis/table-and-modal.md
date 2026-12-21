# 📋 Lots Analysis — Table and Modal

`UnifiedLotsTable` lists the visible lots and is the entry point of the custody modal; `LotCustodyModal` is the deep
audit view of one lot. Both, and the two charts, read transfers across the scope's edge and write quantities and prices
the same way.

## 📋 `UnifiedLotsTable` {: #unified-lots-table }

The table is the **inspection and action hub**.

- It mirrors the parent-filtered `visibleLots` set.
- It supports multi-selection and propagates row selection back to the parent.
- It exposes custody cells as clickable drill-down entry points.
- It offers row actions for lot detail, Gantt focus, opening transaction navigation, and lot-id copy.

**Reward groups.** The lots a `REWARD` opened at one broker show as one **reward group row** when there
are at least two (`reward-group-head`). A lot that received merged rewards unfolds its **reward entries**
(`reward-entries-toggle`, one `reward-entry` per reward with `reward-entry-units` and a `reward-lot-tag`). The grouping
logic is in `rewardLotGroups.ts`. Which lots make a group, their order and the group's figures are the backend's (`reward_lot_groups`, one variant
per «Open | Closed» choice); the table sums nothing for the group row, and its totals count each lot once.

**Net columns.** Four columns (`allocated_fees`, `allocated_taxes`, `net P&L`, `net return`) are shown by default only
when **any visible row** carries allocated FEE/TAX or a fee or tax the API could not value — `null`, shown as `—`
(`hasNetCosts`, through `isUnknownOrNonZero()`); otherwise they stay hidden.

Visibility follows the `DataTable` override policy: the dynamic default applies until the user explicitly toggles a
column, and **Reset layout** clears that override and re-applies the dynamic default.

**Where the code lives.** `UnifiedLotsTable.svelte` holds the state, the wiring of `DataTable` and the markup:

| File | Holds |
|:--|:--|
| `unifiedLotsRows.ts` | One row per lot, the group row of a broker's reward lots, the entries under a lot. |
| `unifiedLotsCells.ts` | The cells that need the component's state (brokers, currency, what is open) and the footer. |
| `unifiedLotsColumns.ts` | The column definitions. |
| `unifiedLotsTableHelpers.ts` | The pure functions: states, quantities, sums and returns. |

## 🪟 `LotCustodyModal` {: #lot-custody-modal }

The modal is the **deep audit view** for one lot. It shows summary metrics, current custody fragments, and a clickable
chronology built from `EVENT_HISTORY`, with navigation to the active transaction when available.

**The closure label.** A closure row labels its value with `closureValueLabelKey(kind)` (`lotCustodyModalHelpers.ts`):

- "Value handed over" (`brokers.lots.modal.historyDetail.handedOver`) on an `ADJUSTMENT_OUT` row. Nothing was sold:
  the units left at 0, an `ADJUSTMENT` having no value, or, for a transfer leg leaving the lots' scope, at that day's
  market value or at their own FIFO cost on a day without a price
  ([Transfers Across the Scope's Edge](../../../../backend/transactions/lots_analysis_service/transfers.md#scope-edge-transfers)).
- "Proceeds" (`brokers.lots.modal.historyDetail.proceeds`) on every other closure.

**The net breakdown.** When the lot carries allocated FEE/TAX — or its fees or taxes could not be valued (`null`, shown
as `—`) — the modal also renders a **net breakdown** block: gross total P&L → `− fees` → `− taxes` → **net total P&L**
and **net return**. The net figures show as `—` when `net_metrics_status` is `UNAVAILABLE`.

The modal shows only the numeric breakdown: the cost provenance (pool / rule / source transactions) that the answer
carries is not shown.

## ↔️ Transfers across the scope's edge {: #scope-edge-transfers }

A transfer leg whose partner sits at a broker outside the analysis scope arrives as an `ADJUSTMENT_IN` or
`ADJUSTMENT_OUT` row with `scope_boundary` set to `IN` or `OUT`
([Transfers Across the Scope's Edge](../../../../backend/transactions/lots_analysis_service/transfers.md#scope-edge-transfers)).

Two helpers of `lotChartShared.ts` read it:

- `scopeBoundaryOf(event)` returns `IN`, `OUT` or `null`, unwrapping the generated client's scalar-or-array shape;
- `eventLabelKind(event)` returns `TRANSFER_IN` or `TRANSFER_OUT` for such a row, the event's own `kind` otherwise.

The three views use them for the label and the marker category only:

- `LotCustodyModal` labels the History row with `brokers.lots.modal.event.TRANSFER_IN` / `TRANSFER_OUT`
  («TRANSFER+» / «TRANSFER-»), and `eventMarkerKind()` (`lotCustodyModalHelpers.ts`) gives it the `transfer` marker;
- `LotGanttChart` draws it as a ◆ `TRANSFER` marker (`eventMarkerKind(kind, boundary)`, `lotGanttChartHelpers.ts`),
  whose label `eventMarkerLabelKey()` takes from `brokers.lots.chartMarkers.eventType.TRANSFER_IN` / `TRANSFER_OUT`
  («Transfer In» / «Transfer Out»), read through `markerLabelKind()` in place of `eventLabelKind()`
  ([Marker tooltips](charts.md#gantt-marker-tooltips));
- `LotWacPriceChart` puts it in the transfer marker series (`eventCategory(kind, boundary)`,
  `lotWacPriceChartHelpers.ts`); its tooltip header reads the transfer label, without the «Adjustment type» row.

The economics stay on `kind`: the modal's detail chips and every quantity and price branch read it. The lot's quantity and unit cost
around the row are the backend's, on the row itself (`lot_quantity_*`, `lot_unit_cost_*`); the chart replays nothing.
No view names the partner broker.

## 🔢 Quantities and prices {: #quantities-and-prices }

**Quantities.** Every lot quantity on screen is written with `LOT_QUANTITY_FRACTION_DIGITS` (`lotChartShared.ts`), up
to 10 decimals, through `Intl`, so a lot of 10 satoshis reads `0.0000001`, never `1e-7` or `0`. The lot views do not
use the [compact table numbers](../../../i18n/numbers-and-dates.md#compact-table-numbers) of the transactions' tables.

- `formatLotQuantity` (`unifiedLotsTableHelpers.ts`) writes the quantities of the table, of the WAC chart
  (`formatQuantityValue`) and of the custody modal.
- The Gantt's `formatQuantity` (`lotGanttChartHelpers.ts`) writes the same digits.
- `quantityPluralCount` counts those same digits, so a tooltip's noun follows the figure it shows: «1.0000001 shares»,
  «1 share».
- `LotAnalysisFailedNotice` writes the backend's decimal string without a float (`formatExactDecimal`), cut after 10
  decimals, never rounded.

**Prices per unit.** These are public: the modal's opening and closing price, and the unit, sale, previous and next
prices of the WAC chart's transaction markers. Each keeps the decimals its first 4 significant digits need, and never
fewer than 2 (`priceFractionDigits`, `lib/utils/core/formatFixed.ts`), so a price of 0.000003457 is not `0.00`.

**Other figures.** Totals stay money (`formatCurrencyAmountPlain`, masked under privacy), split ratios keep up to 8
decimals, and axis labels stay compact.
