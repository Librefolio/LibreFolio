# 🏗️ Architecture

The engine has no I/O and no market data:

- no database queries;
- no FX conversion;
- no `quote_base_quantity` scaling;
- no current-price fetch, no asset price feed.

It takes already-loaded transactions plus a few pure helpers and returns a `FifoEngineResult`. Cost matching and
realized P&L come from real transaction prices (`amount / quantity`, cost-basis overrides, split and transfer replay).
Open-position valuation is added later by the [Lots Analysis Service](../lots_analysis_service/index.md), through
`build_asset_price_series()`.

```mermaid
flowchart LR
  T[transactions<br/>one asset] --> C[classify_events]
  C --> R[run: apply each event]
  R --> E[economic allocation]
  E --> O[FifoEngineResult]
```

```python
def run_fifo_lot_engine(
    transactions: Sequence[TransactionLike | FifoInputTransaction],
    broker_shorting: dict[int, bool],
    *,
    split_ratios_by_tx_id: dict[int, Decimal] | None = None,
    split_event_ids_by_tx_id: dict[int, int] | None = None,
    reference_price_lookup: ReferencePriceLookup | None = None,
    economic_events: Sequence[EconomicEvent] = (),
    target_currency: str = "",
    replay_until: date | None = None,
    matching_method: LotMatchingMethod = LotMatchingMethod.FIFO,
    reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
) -> FifoEngineResult:
```

---

## ⚙️ Inputs

| Input | Meaning |
|------|---------|
| `transactions` | Chronological transactions of **one asset only**. |
| `broker_shorting` | Per broker: may a `SELL` remainder open a `SHORT` lot. |
| `split_ratios_by_tx_id` | Split transaction id → ratio, used to synthesize `SPLIT` events. |
| `split_event_ids_by_tx_id` | Split transaction id → its `SPLIT` `AssetEvent` id, carried as `asset_event_id`. Yield on Cost passes it; the lots analysis does not. |
| `reference_price_lookup` | Optional pure lookup, read when an `ADJUSTMENT_IN` opens a LONG lot (see [Reference Price](../lots_analysis_service/prices.md#reference-price)). Without one, or when it returns `None`, the lot gets `reference_price_source = "unavailable"`. |
| `economic_events` | Asset-linked `DIVIDEND` / `INTEREST` / `REWARD` / `FEE` / `TAX`, each with its native amount and the target amount its caller resolved (see [Economic Allocation](economic-allocation.md)). |
| `target_currency` | The report currency; each `EconomicEvent` also carries its own `target_currency`. A lot or a closing price without a currency counts in it when a closure's currency is compared with its lot's (see [Closure currency](matching.md#closure-currency)). |
| `matching_method` | `FIFO` (default) or `LIFO`: which open lot of a broker an outflow takes first (see [Matching](matching.md)). One method per replay. |
| `reward_allocation` | `OWN_LOT` (default) or `MERGED`: where a `REWARD`'s units go (see the table below). |
| `replay_until` | The last day replayed; `None` reaches every event. A later event is neither applied nor returned. The pairing still reads both legs of a transfer. |

| `reward_allocation` | Where the units go |
|---|---|
| `OWN_LOT` | A dated lot of their own, opened at the value on receipt. |
| `MERGED` | The lots the broker held at the close of the day before, pro rata to their open quantity, at no cost and with no date of their own. No income is booked. |

The lots analysis passes its `date_to` as `replay_until`: a transfer whose arriving leg is dated later departs and stays
`IN_TRANSIT` (see [Transfers In Transit at the End](../lots_analysis_service/transfers.md#in-transit-at-date-to)).

---

## 📤 Output

`FifoEngineResult` holds:

- the normalized `classified_events`;
- the final `lots`;
- the custody `fragment_intervals`;
- the `closures`;
- the `issues`;
- `reward_allocation` (the view used) and `reward_merges` (one `RewardMerge` per lot a `REWARD` joined in `MERGED`);
- `lot_state_changes`: each lot's units and cost before and after each event that touched it;
- the derived `analysis_status`: `COMPLETE`, `DEGRADED` or `FAILED`.

Every field is in [Core Data Structures](data-structures.md#fifoengineresult).

!!! warning "The engine does not compute market valuation"

    `FifoEngineResult` has **no** market-valuation helper. Market value
    (`open_quantity / quote_base_quantity * market_price`), FX and the estimated-at-cost fallback belong to the lots
    analysis (`LotsAnalysisService` and `financial_math/lots/`). Keeping them out avoids a ×`quote_base_quantity`
    valuation bug.
