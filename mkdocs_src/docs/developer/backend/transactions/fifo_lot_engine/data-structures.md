# 🧱 Core Data Structures

The types of `backend/app/services/financial_math/fifo/models.py` and the runner of `engine.py`. A lot is the unit of
cost; a fragment is where part of it sits on a given stretch of days; a closure is one piece of a lot closed by an
outflow.

```mermaid
flowchart LR
  L[FifoLot] --> F[FragmentInterval<br/>BROKER or IN_TRANSIT]
  F --> C[LotClosure]
  L & F & C --> R[FifoEngineResult]
```

---

## 📦 `FifoLot`

One lot, opened by a `BUY`, a `REWARD`, the remainder of an `ADJUSTMENT_IN`, or a short-opening `SELL`.

| Field | Meaning |
|------|---------|
| `lot_id` | Stable lot id; in practice the opening transaction's id. |
| `asset_id` | The asset this engine instance handles. |
| `direction` | `"LONG"` or `"SHORT"`. |
| `opening_transaction_id` | The transaction that opened the lot. |
| `opening_broker_id` | The broker where the lot started. |
| `opening_date` | The opening date. |
| `original_quantity` | The original quantity, adjusted by splits. |
| `opening_unit_price` | The per-unit opening cost currently attached to the lot. |
| `original_cost` | The economic cost basis, invariant across splits and transfers. |
| `currency` | The currency of the opening price, fixed at opening (see below). |
| `open_quantity` | The quantity still open. |
| `realized_quantity` | The quantity already closed. |
| `realized_pnl` | Cumulative native realized P&L, in the lot's currency; `None` from the first closure in another currency on (see [Closure currency](matching.md#closure-currency)). |
| `cumulative_proceeds` | Native, in the lot's currency (see below). |
| `reference_unit_price` | Optional reference price, resolved when an `ADJUSTMENT_IN` opens a LONG lot; read by the lots analysis. |
| `reference_price_source` | `"exact"`, `"fallback"`, `"unavailable"` or `None`. |

**`currency`** is:

- the opening row's `currency` for a `BUY` or a short-opening `SELL`;
- for an `ADJUSTMENT_IN` priced by its `cost_basis_override`, `cost_basis_currency`, or the row's `currency` when that
  is empty. An adjustment moves no cash, so its own `currency` is often empty;
- for an `ADJUSTMENT_IN` without a cost basis, the row's `currency`.

**`cumulative_proceeds`** on a LONG lot sums the closures' `proceeds`: a `SELL`'s cash, plus the value a transfer leg
read at the scope's edge hands over. An `ADJUSTMENT_OUT` read from the database adds 0. It is `None` from the first
closure in another currency on. On a SHORT lot it holds the opening proceeds, which closures never change.

**`reference_unit_price`** lives on the market × `quote_base_quantity` axis, as the resolver's marks do. A lot without
one falls back, in `opening_reference_price()` (`financial_math/lots/prices.py`), to
`opening_unit_price * quote_base_quantity`: the engine itself does not know `quote_base_quantity`.

---

## 🧩 `FragmentInterval`

The custody of part of a lot over a stretch of days: what draws the Gantt lanes and the custody history.

| Field | Meaning |
|------|---------|
| `fragment_id` | Stable key: the origin, or an id derived from a transfer. |
| `lot_id` | The owning lot. |
| `direction` | The lot's direction. |
| `custody_type` | `"BROKER"` or `"IN_TRANSIT"`. |
| `quantity` | The quantity in this fragment. |
| `unit_price` | The cost per unit it carries. |
| `start_date` | Inclusive start. |
| `broker_id` | The broker, for a broker fragment. |
| `end_date` | `None` while the fragment is active. |
| `source_broker_id` | The transfer's source, for a transit fragment. |
| `destination_broker_id` | The transfer's destination, for a transit fragment. |

---

## 🔚 `LotClosure`

One close of one fragment, in native amounts. The lots analysis converts it, each leg at its own date (see
[Closures: each leg at its own date](../lots_analysis_service/fx-conversion.md#closure-conversion)).

| Field | Meaning |
|------|---------|
| `lot_id` | The closed lot. |
| `transaction_id` | The transaction that closes it. |
| `quantity` | The quantity matched in this step. |
| `close_date` | The closure date. |
| `close_reason` | `"SELL"`, `"BUY"` or `"ADJUSTMENT_OUT"`. |
| `fragment_id` | The fragment consumed. |
| `open_unit_price` | The fragment's cost per unit, in the lot's currency. |
| `close_unit_price` | The price the piece closed at, in `close_currency` (table below). |
| `realized_pnl` | Native realized P&L of the piece, in the lot's currency; `None` when `close_currency` is not the lot's. |
| `proceeds` | `quantity × close_unit_price` in `close_currency` on LONG closures; 0 on every SHORT closure. |
| `close_currency` | The currency of `close_unit_price` and `proceeds`; `None` counts as the report currency. |

| Closed by | `close_unit_price` | `close_currency` |
|---|---|---|
| `SELL` / `BUY` | The row's unit price | The row's `currency` |
| `ADJUSTMENT_IN` closing a SHORT | Its `cost_basis_override`, 0 without one | `cost_basis_currency` (the row's `currency` when empty) with a cost basis, else the row's `currency` |
| `ADJUSTMENT_OUT` read from the database | 0: it never carries a cost basis | The lot's currency |
| Transfer leg read at the scope's edge, on a day with a price | Its copy's `cost_basis_override`, the same for every fragment | `cost_basis_currency`, the lot's when empty |
| The same leg flagged `hands_over_at_own_cost` | Each fragment's own unit cost | The lot's currency |

The last three rows are chosen by `_handover_currency()` (see
[An `ADJUSTMENT_OUT` has no value](matching.md#handover-at-cost)).

---

## 📊 `FifoEngineResult`

The snapshot a run returns.

| Field | Meaning |
|------|---------|
| `asset_id` | The asset processed. |
| `classified_events` | The normalized event stream, after transfer and split classification. |
| `lots` | Final lots, sorted by `(opening_date, lot_id)`. |
| `fragment_intervals` | Every custody interval, sorted by start date. |
| `closures` | Every closure, in the replay's method, sorted by close date. |
| `issues` | Data-quality and unsupported-scenario issues. |
| `split_quantities_by_transaction_id` | Per split transaction, the quantity in its scope before the split (`SplitQuantitySnapshot`). |
| `economic_allocation_groups` | The three-level economic audit (income and FEE / TAX): source rows, rule, weights, native and target amounts. |
| `economic_accumulators_by_lot` | Per lot, in the target currency: `gross_income` (signed: a negative correction lowers it), `allocated_fees`, `allocated_taxes` (positive magnitudes). |
| `asset_orphan_income` / `asset_orphan_fees` / `asset_orphan_taxes` | Amounts with no eligible lot, kept at asset level. |
| `reward_allocation`, `reward_merges` | The reward view used and, in `MERGED`, one `RewardMerge` per lot a reward joined. |
| `lot_state_changes` | Each lot's state before and after each event that touched it, in the replay's order (see [Lot states](#lot-states)). |

Helpers on the result:

- `analysis_status`: leaves out the informational codes of `_INFORMATIONAL_CODES` (`REWARD_NOT_MERGED_NO_OPEN_LOT`),
  then gives `"FAILED"` when an issue fails the replay (`fails_the_replay(code)`, a code of
  `_QUANTITATIVE_FAILURE_CODES`), `"DEGRADED"` when any issue is left, `"COMPLETE"` otherwise;
- `get_lot_states(lot_id)`: `LONG` / `SHORT`, `OPEN` / `PARTIALLY_CLOSED` / `CLOSED`, plus `IN_TRANSIT`,
  `DISTRIBUTED` (active fragments in more than one place) and `DEGRADED` (an issue names the lot);
- `active_fragments(...)`: the live fragments, filtered by lot, broker or custody type.

### 📏 Lot states {: #lot-states }

A `LotState` is a lot's open units, wherever they are (at a broker, in transit, or between the two legs of a same-day
transfer), and their `cost` in the lot's currency. `lot_state_changes` maps `(id, lot_id, leg)` to a `LotStateChange`
(`before`, `after`):

- `id` is what the event's rows carry: the transaction's id, or the pair's for a transfer, whose `leg` is
  `TRANSFER_DEPART` or `TRANSFER_ARRIVE` (None for every other event);
- `before` is taken when the event first touches the lot (`_apply_recorded()`, `_touch_lot()`), so the record follows
  the day's phases and a departure that waited for the day's inflows; it is None when the event opened the lot;
- a transaction that touches a lot in several pieces (a sale over two fragments) has one change, from before its first
  piece to after its last.

!!! example "A split and a sale on one day"

    A lot holds 10 units at 100. On one day a sale of 4 (the lower id) and a 2:1 split: the split runs first (phase 2),
    10 at 100 → 20 at 50, then the sale, 20 → 16 at 50.

---

## 🧠 `FifoLotEngine`

The mutable runner around the pure input and output.

| Member | Purpose |
|------|---------|
| `__init__(...)` | Validates a non-empty, single-asset input and stores the run's configuration. |
| `classify_events()` | Turns raw transactions into `FifoEvent`s (see [Event Handling](events.md)). |
| `run()` | Applies each event, then the economic stage, and returns `FifoEngineResult`. |
| `signed_quantity_for_broker()` | The broker's signed exposure, from its active broker fragments. |

`run()` dispatches by event kind:

```python
for event in events:
    if event.kind == "BUY":
        self._apply_buy(event)
    elif event.kind == "SELL":
        self._apply_sell(event)
    elif event.kind == "ADJUSTMENT_IN":
        self._apply_adjustment_in(event)
    # ... REWARD / REWARD_MERGE / ADJUSTMENT_OUT / TRANSFER_DEPART / TRANSFER_ARRIVE / SPLIT
```
