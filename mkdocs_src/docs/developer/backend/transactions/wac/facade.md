# 🧾 The WAC Facade {: #wac-facade }

`compute_wac_iterative()` in `backend/app/services/portfolio/wac.py` serves the callers that need one position's WAC
with its qualifying rows: the batch's Auto cost basis and the PAC planner. It is a thin layer over
[`compute_average_costs()`](average_cost.md#compute-average-costs).

```python
async def compute_wac_iterative(
    session: AsyncSession,
    broker_id: int,
    asset_id: int,
    as_of_date: date,
    asset_currency: str,
    excluded_tx_ids: list[int] | None = None,
    target_currency_override: str | None = None,
    use_cache: bool = True,
) -> WACPreviewResultItem:
```

---

## 🪜 What it does

1. It queries the non-zero-quantity transactions of the broker and asset through `as_of_date`.
2. It identifies the `ADJUSTMENT` rows linked to a `SPLIT` `AssetEvent`.
3. It fingerprints the rows (id and `updated_at`) and the split linkage for the WAC cache. The key also holds the
   broker, asset, date, asset currency, override and excluded ids; `use_cache=False` bypasses the cache.
4. It drops the excluded ids and sorts the rest by `(date, id)`. With no rows left it returns a zero WAC in the asset
   currency, which the batch's Auto step refuses (see [Nothing to average](auto_modes.md#nothing-to-average)).
5. It maps the rows with `cost_movement_from_transaction()`.
6. It chooses the target currency: `target_currency_override`, or `determine_target_currency()`, the currency of the
   last acquisition.
7. It calls `compute_average_costs()` for that one position, with `asset_leg=False`.
8. When a report-leg conversion is missing, it returns `wac=None`, no qualifying rows and the missing pairs with their
   dates. That result is not cached.
9. Otherwise it returns the WAC and one `WACQualifyingTX` per step, and caches the result.

The WAC is `unit_cost_report` in the target currency, rounded with `round_computed_value()` to what
`Transaction.cost_basis_override` keeps: half-even at the 15th significant digit. The preview is frozen into a manual cost and the Auto cost is written on the
row, so a periodic quotient must fit the column. The average itself stays exact in `average_cost`.

---

## 🧾 Qualifying rows

Each step becomes a qualifying row:

| `CostEffect` | `WACQualifyingTX.effect` | `unit_cost` |
|--------------|--------------------------|-------------|
| `ADD` | `add` | Cost added ÷ quantity, in the target currency |
| `ADD_ZERO_COST` | `add_zero_cost` | `0` |
| `ADD_UNKNOWN_COST` | `add_zero_cost` | `0`: the preview counts an unknown cost at zero |
| `REDUCE` | `reduce` | The running WAC before the reduction |
| `SPLIT_RESCALE` | `split_rescale` | The running WAC after the split |

`running_wac` is the WAC after the step. A converted acquisition also carries its provenance: `fx_info` (rate date and
days back), `original_unit_cost`, `original_currency` and `fx_rate_used`.

---

## 📞 Its callers

| Caller | `as_of_date` | Target currency |
|--------|--------------|-----------------|
| Batch auto modes (`TransactionService._compute_wac_for_auto_items()`) | The row's date; the partner's date for the receiving side of a `TRANSFER`. The batch costs its Auto rows in the order of this date (see [Inline Batch Auto Modes](auto_modes.md#inline-batch-auto-modes)) | The `cost_basis_override.code` sent as a hint, or the last acquisition's currency |
| PAC planner (`build_planner_wac_contexts()`, `pac_allocator/source/wac.py`) | The planner's date | The planner's target currency, as override, with `use_cache=False` |

!!! note "Two target-currency rules"

    *WAC target currency = last acquisition's currency* (devWiki: `decisions/wac-target-currency-last-acquisition`)
    holds for the transaction preview and the automatic cost basis. The Dashboard and everything the portfolio engine
    produces use the report currency.

---

## 🔍 Preview and Response Data

The committed WAC series is read through `POST /portfolio/lots/analysis`, by asking for two components:

- `BROKER_WAC_HISTORY`: one `BrokerWACHistoryPoint` per step and broker, with `wac`, `pool_qty` and `change_ratio`
  (the line's percentage view, see [WAC Lines](../lots_analysis_service/histories.md#wac-lines));
- `CUMULATIVE_WAC_HISTORY`: one `CumulativeWACHistoryPoint` per step across the requested brokers.

See [Lots Analysis Service](../lots_analysis_service/index.md). There is no stand-alone WAC route.

Inline batch results use the same `WACPreviewResultItem` schema and also fill `operation`, `index`, and
`source_broker_id`. The main fields are:

```python
class WACPreviewResultItem:
    wac: Currency | None
    wac_qualifying_txs: list[WACQualifyingTX]
    wac_missing_pairs: list[WACMissingPairInfo]
    asset_price: Currency | None
    asset_price_stale: BackwardFillInfo | None
    asset_price_missing: bool
    operation: Literal["create", "update"] | None
    index: int | None
    source_broker_id: int | None
```
