# ✂️ Splits and Transfers

A split rescales the fragments in its scope and keeps their cost. A transfer is a **custody move**, never a disposal:
the lot keeps its identity and its cost, only the place changes.

---

## ✂️ Split Handling

`_apply_split()` transforms the **active fragments in the split's scope**, never past intervals.

### 🎯 Split scope

- A broker fragment matches when `fragment.broker_id` is the split's broker.
- An in-transit fragment matches when its `source_broker_id` **or** its `destination_broker_id` is the split's broker.

### 🔄 Ratio transformation

For each fragment in scope:

- `new_quantity = fragment.quantity * ratio`;
- `new_unit_price = fragment.unit_price / ratio`;
- the fragment's cost stays the same.

Then, for each lot touched:

- recompute `open_quantity`;
- adjust `original_quantity`;
- recompute `opening_unit_price = original_cost / original_quantity`;
- scale `reference_unit_price` by `old_open_qty / new_open_qty`, when there is one.

!!! example "A 2:1 split"

    A fragment of 10 units at 40 (cost 400) becomes 20 units at 20 (cost 400).

!!! warning "The cost invariant uses a tolerance"

    `_COST_INVARIANT_TOLERANCE = Decimal("0.01")`: a ratio such as `3:1` gives non-terminating decimals under the
    default `Decimal` precision. Sub-cent drift is tolerated; a larger drift raises `AssertionError`.

---

## 🚚 Transfer Handling

```mermaid
flowchart LR
  S[source broker<br/>fragments] -->|TRANSFER_DEPART| T[IN_TRANSIT<br/>fragment]
  T -->|TRANSFER_ARRIVE| D[destination broker<br/>fragment]
  S -.->|same day:<br/>no transit| D
```

### 🔗 Pair normalization

`classify_events()` accepts a `TRANSFER` pair only when:

- both rows are `TRANSFER`;
- each points to the other through `related_transaction_id`;
- one leg's quantity is negative, the other's positive;
- the absolute quantities match;
- both legs belong to the same asset.

Otherwise the engine records `TRANSFER_PAIR_MISSING` and skips the pair. The engine sees only the rows it is given.
The lots analysis reads a leg whose partner pairs back from a broker outside its scope as an adjustment before the
replay (see [Transfers Across the Scope's Edge](../lots_analysis_service/transfers.md#scope-edge-transfers)), so that
leg never reaches this rule.

### 🛫 Depart {: #depart }

`TRANSFER_DEPART`:

1. refuses SHORT exposure on the source broker (`SHORT_TRANSFER_NOT_SUPPORTED`);
2. waits for the day's inflows when the source holds fewer units than the leg moves, on a broker without shorting and
   a day with no split at either broker ([Event ordering](events.md#event-ordering-on-the-same-date));
3. takes the source's `LONG` fragments in the replay's order (FIFO or LIFO);
4. shrinks or closes those source fragments;
5. opens an `IN_TRANSIT` fragment when `transfer_date < arrival_date` (a same-day move opens none);
6. keeps a `_PendingTransferPiece` per fragment taken until the arrival.

Both issues a departure can record name the **giving leg**, the row to fix, as `transaction_id`:
`SHORT_TRANSFER_NOT_SUPPORTED`, and `FIFO_SOURCE_QUANTITY_MISSING` when the source holds less than the leg moves. It
is `raw_transaction_ids[0]`, the out leg of the pair. The event's own `transaction_id` is the pair's, which may be the
receiving leg.

### 🛬 Arrive

`TRANSFER_ARRIVE`:

1. pops the pending pieces of `pair_id`;
2. closes the transit fragment on the arrival date, when there is one;
3. opens a destination `BROKER` fragment, `lot:{lot}/transfer:{pair}/to:{broker}`, with the quantity and unit price
   of the transit fragment (a split in transit has rescaled them) or, without transit, of the piece.

The lot id stays the same across brokers, so the frontend draws one lot life with changing custody lanes.

!!! example "A move that takes two days"

    A lot has 10 units at broker A. A transfer leaves A on 3 May and arrives at B on 5 May. From 3 May the units sit in
    an `IN_TRANSIT` fragment (A → B); on 5 May it closes and a fragment of 10 at B opens, at the same unit cost.
