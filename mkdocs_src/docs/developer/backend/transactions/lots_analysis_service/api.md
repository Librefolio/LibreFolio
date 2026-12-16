# 🔌 API Contract

One request asks for one asset, a broker scope, a date window and a list of analyses, in one or more matching methods.
The answer gives what no method changes once, and one block per method.

---

## 🛣️ Endpoint

```text
POST /portfolio/lots/analysis
```

The router (`api/v1/portfolio_api.py`) resolves the min / max sentinels of `date_range`, then calls the service:

```python
@portfolio_router.post("/lots/analysis", response_model=LotsAnalysisMethodsResponse)
async def get_lots_analysis(body: LotsAnalysisQuery, ...):
    ...
    return await service.get_lots_analysis_methods(
        user_id=current_user.id,
        asset_id=body.asset_id,
        broker_ids=body.broker_ids,
        date_from=date_from,
        date_to=date_to,
        target_currency=body.target_currency,
        selected_lot_ids=body.selected_lot_ids,
        requested_analyses=body.requested_analyses,
        matching_methods=body.matching_methods,
        reward_allocation=body.reward_allocation,
    )
```

---

## 🧾 Request Body — `LotsAnalysisQuery`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `asset_id` | `int` | Yes | The asset to analyse |
| `broker_ids` | `list[int] \| None` | No | `None` = every accessible broker |
| `date_range` | `OpenDateRangeModel \| None` | No | Limits the emitted histories and visible intervals, not the engine's starting state |
| `target_currency` | `str \| None` | No | Defaults to the global base currency |
| `selected_lot_ids` | `list[int] \| None` | No | A subset of lots for the lot-scoped analyses (see [Selection Model](#selection-model)) |
| `requested_analyses` | `list[LotAnalysisType]` | Yes | Non-empty, no duplicates; a value outside the table below is a 422 |
| `matching_methods` | `list[LotMatchingMethod]` | No | `FIFO`, `LIFO`; default `["FIFO"]`. An unknown, repeated or empty list is a 422. One block per method in `methods`, in the order asked |
| `reward_allocation` | `RewardAllocation` | No | `OWN_LOT` (default) or `MERGED` (see [Rewards in the Lots Analysis](economics.md#reward-allocation)) |

---

## 🧩 `LotAnalysisType`

| Enum member | Response field | Meaning |
|-------------|----------------|---------|
| `LOT_SUMMARY` | `lots` | One row per lot: scalar metrics, states, custody, current valuation |
| `GANTT_TOPOLOGY` | `gantt_segments` | Custody fragments for the Gantt lanes |
| `EVENT_HISTORY` | `lot_events` | The full lot chronology: openings, splits, transfers, closures; each row with the lot's units and unit cost before and after it (`lot_quantity_before` … `lot_unit_cost_after`, see [FX Conversion](fx-conversion.md#what-the-service-converts)) |
| `VALUE_HISTORY` | `value_history` | Per lot: `open_value`, `proceeds`, `total_value`, `pnl`, `income` |
| `RETURN_HISTORY` | `return_history` | Per lot: `total_return`, `relative_return`, `income` |
| `MARKET_PRICE_HISTORY` | `market_price_history` | The asset's market price, one point a day whatever lots are open (`MarketPriceHistoryPoint`: `date`, `market_price`, `currency`, `estimated`); ignores the selection |
| `BROKER_WAC_HISTORY` | `broker_wac_history` | Average cost per broker |
| `CUMULATIVE_WAC_HISTORY` | `cumulative_wac_history` | Average cost of the scope's brokers pooled |
| `INCOME_EVENTS` | `income_events` | Dividend and interest markers allocated to open LONG lots |

---

## 📦 Response Shape — `LotsAnalysisMethodsResponse` {: #response-shape }

The answer is **symmetric**: what no matching method changes comes once, at the top; everything read from a replay comes
in `methods[<method>]`, one block per method asked.

**Common parts** (`LotsAnalysisCommon`):

| Field | Meaning |
|-------|---------|
| `asset_id` | The requested asset |
| `target_currency` | The response currency |
| `quote_base_quantity` | The asset's quote base quantity, for the frontend's price and WAC axis |
| `calculation_metadata` | Broker scope, selection (one for every method: the lots are the same), computed date bounds, `matching_methods` |
| `range` | The days the histories cover |
| `market_price_history`, `broker_wac_history`, `cumulative_wac_history` | The three replay-free analyses (`_REPLAY_FREE_ANALYSES`), kept with `FAILED` |

**A method's block** (`LotsMethodAnalysis`, in `methods["FIFO"]` / `methods["LIFO"]`):

| Field | Meaning |
|-------|---------|
| `calculation_status` | `COMPLETE`, `DEGRADED` or `FAILED` for that method's replay; an empty but valid analysis is `COMPLETE` (see below) |
| `data_quality` | The method's **complete** report: its replay's issues, its conversion gaps, and those of the common parts (price assumed at cost, the WAC lines' gaps, the market price's gaps). `stale_fx_pairs` covers every currency either method asked |
| `lots`, `gantt_segments`, `lot_events`, `value_history`, `return_history`, `income_events` | The lot sections, as requested |
| `reward_lot_groups` | With `LOT_SUMMARY`: the REWARD lots of each broker that has two at least, as the one row the Lots table shows them in (`RewardLotGroupSchema`): the lots in the table's order, their column sums and the returns of those sums: Σ P&L ÷ Σ opening cost of the lots with a real cost, a free reward's gain apart (`free_reward_gain`), none with a lot whose cost is not known; the group's `cost_basis` says which (`summary.selection_return`). One entry per variant of the «Open \| Closed» toggle that holds a group: `ALL`, `OPEN`, `CLOSED`, by broker. Built by `financial_math/lots/reward_groups.py` |

No client reads some fields, so the models keep them for the backend and mark them `exclude=True`: the answer leaves
them out. In `calculation_metadata`, the requested date bounds, `reward_allocation` and the generation date. In a
method's block, `economic_allocation_groups` (the three-level economic audit, with `LOT_SUMMARY`) and the orphan totals
`asset_orphan_income` / `asset_orphan_fees` / `asset_orphan_taxes`. In the histories, the value history's `net_pnl` and
the return history's `reference_price_source`.

- A `COMPLETE` run becomes `DEGRADED` when a conversion is missing — in a WAC line or in any other figure of the
  method — or a WAC line misses a cost basis (see [FX Conversion](fx-conversion.md) and
  [WAC Lines](histories.md#wac-lines)).
- With `FAILED` the lot figures are withheld (see [A Failed Reconstruction](pipeline.md#failed-reconstruction)).
- Every payload section is `None` unless requested — and, with `FAILED`, every section but the WAC lines and the
  market price series.

**The flat reading for Python callers.** `LotsAnalysisResponse(LotsAnalysisCommon, LotsMethodAnalysis)` is one method
read flat: the common fields and one block's. It is not an API response: `LotsAnalysisMethodsResponse.reading(method)`
derives it, never built by hand.

`LotsAnalysisService.get_lots_analysis(..., matching_method=FIFO)` returns it. The AI Export reads the lots through it,
in FIFO, at the owner's share outside the broker page (`apply_ownership_share`, see
[At the owner's share](pipeline.md#owner-share)); so do the Python tests.

---

## 🎯 Selection Model

```python
def _resolve_selected_lot_ids(self, selected_lot_ids: list[int] | None, lots_by_id: dict[int, FifoLot]) -> list[int]:
    if selected_lot_ids is None:
        return list(lots_by_id)
    ...
    return list(dict.fromkeys(selected_lot_ids))
```

At the API level:

- `selected_lot_ids = None` → every lot in the backend scope;
- an explicit non-empty list → exactly those lots, duplicates dropped;
- an unknown id → `ValueError`.

`MARKET_PRICE_HISTORY` and the two WAC lines ignore the selection.

!!! note "The frontend's empty selection means all visible lots"

    In the UI an empty selection means **all visible lots**, not none. `LotsAnalysisPanel.svelte` expands it into
    `effectiveSelectionIds = visibleLots.map((lot) => lot.lot_id)` before the lot-scoped requests.

    Calling the API directly, send `null` (or omit the field) for all lots, or the explicit visible ids for the lots
    left after a frontend filter. Do **not** assume that `[]` means all.
