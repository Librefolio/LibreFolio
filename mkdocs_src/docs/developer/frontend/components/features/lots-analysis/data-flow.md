# 🔄 Lots Analysis — Data Flow

`LotsAnalysisPanel` asks `POST /portfolio/lots/analysis` twice: a main fetch for the whole scope, and a selection fetch
for the lots the user is comparing. Both go through `lotsAnalysisStore` (page cache).

```mermaid
flowchart LR
    Open["panel opens, scope changes"] --> Main["main fetch: FIFO + LIFO"]
    Main --> Lots["lots, Gantt, Block 1, banner"]
    Lots --> Sel["effectiveSelectionIds"]
    Sel --> Second["selection fetch: method on screen"]
    Second --> Compare["LotComparisonChart"]
```

## 📥 Main analysis fetch {: #main-fetch }

When the panel opens or the asset / broker / date-range scope changes, `LotsAnalysisPanel` sends a first
`POST /portfolio/lots/analysis` request with:

- `LOT_SUMMARY`
- `GANTT_TOPOLOGY`
- `EVENT_HISTORY`
- `MARKET_PRICE_HISTORY` — the asset's price, whatever lots are open, as steps
- `BROKER_WAC_HISTORY`
- `CUMULATIVE_WAC_HISTORY`
- `INCOME_EVENTS`

and `matching_methods: ['FIFO', 'LIFO']`: both methods in one answer, the common parts once and one block per method
under `methods` (see [Response Shape](../../../../backend/transactions/lots_analysis_service/api.md#response-shape)).

When the reward allocation is **MERGED**, the body also carries `reward_allocation: 'MERGED'`
(see [Reward allocation](panel.md#lots-reward-allocation)); with `OWN_LOT` the field is left out.

This populates the shared lot list, the Gantt topology, Block 1 overlays, and the data-quality banner. A `FAILED`
answer populates only the WAC lines, the market price line and the issues, and no selection fetch follows
([A FAILED analysis](panel.md#failed-analysis)).

### 📶 Histories are steps {: #histories-are-steps }

Every history of the answer (WAC lines, market price, and the value and return of the second fetch) is a list of
**steps**, not of days: a point holds from its `date` to its `through`, both included (`StepSpan`,
`backend/app/schemas/portfolio/lots.py`).

The charts read points with one date each, so `lotStepRows.ts` turns the steps into the points of their *witness
days* (`lotWitnessDays()` then `expandAtDays()`): the first day of every step, the last day each series holds, the ends
of the range and, for a coarser resolution, of its weeks and months. The cost follows the steps, not the days of the
range.

## 🎯 Selection-scoped comparison fetch {: #selection-fetch }

A second `POST /portfolio/lots/analysis` request is triggered by the derived `effectiveSelectionIds`. It requests:

- `VALUE_HISTORY`
- `RETURN_HISTORY`

with `matching_methods: [<the method on screen>]`. This fetch is scoped to the current effective lot set and the method
on screen, and feeds **only** `LotComparisonChart`, which keeps the heavy history payload scoped to the current lot
set. It carries the same `reward_allocation: 'MERGED'` as the main fetch while MERGED is on.

The key of `lotsAnalysisStore` reads `matching_methods` as a list without order, like `broker_ids` and the analyses.

## ☑️ Shared selection model {: #shared-selection }

`selectedLotIds` is lifted to the parent and shared across the feature group.

- `selectedLotIds.length > 0` → use the explicit selection.
- `selectedLotIds.length === 0` → interpret as **all visible lots**, not “none”.

This is encoded in:

- `effectiveSelectionIds = selectedLotIds.length > 0 ? selectedLotIds : visibleLots.map(...)`
- `effectiveSelectedLots = selectedLotIds.length > 0 ? selectedLots : visibleLots`

**One selection for both methods.** The lots are the same in FIFO and in LIFO — a lot is born of a purchase — so the
selection stays when the method changes. Every new answer and every switch passes it through
`keepSelection(selected, lots)` (`lotsAnalysisHelpers.ts`): the ids still among the answer's lots, in the user's
order, and the very same array when none drops.

It prunes on the **answer's** lots, never on the visible ones. A lot closed in one method and open in the other, hidden
by the **Open** filter, stays picked across a switch and the histories are asked for it (E2E `LIFO-2`).

**The open/closed filter** is also parent-owned. `LotGanttChart` renders the **Open / Closed** toggle, but
`LotsAnalysisPanel` derives `visibleLots` so the WAC chart, table, and comparison chart stay consistent.

## 🪟 Custody modal drill-down {: #custody-modal-drill-down }

`UnifiedLotsTable` defines a row kebab action with id `lot-view-details-action`. That action calls the
`onCustodyCellClick` prop, which is bound in the parent to `handleCustodyCellClick(lot)`. The handler sets:

- `modalLot = lot`
- `modalOpen = true`

Then `LotCustodyModal` is rendered with the chosen lot and
`history={lotEvents.filter((event) => event.lot_id === modalLot?.lot_id)}` ([The modal](table-and-modal.md#lot-custody-modal)).
