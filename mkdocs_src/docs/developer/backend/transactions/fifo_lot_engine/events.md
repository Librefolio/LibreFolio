# 🔁 Event Handling

`classify_events()` turns the raw transactions into `FifoEvent`s, sorts them, and `run()` applies them one by one.
`EventKind` is:

```python
EventKind = Literal[
    "BUY",
    "SELL",
    "REWARD",
    "REWARD_MERGE",
    "ADJUSTMENT_IN",
    "ADJUSTMENT_OUT",
    "SPLIT",
    "TRANSFER_DEPART",
    "TRANSFER_ARRIVE",
]
```

---

## 🗂️ Classification rules

| Transaction | Event | `unit_price` |
|---|---|---|
| `BUY` | `BUY` | The row's price |
| `SELL` | `SELL` | The row's price |
| Positive `REWARD` | `REWARD` in `OWN_LOT`, `REWARD_MERGE` in `MERGED` | The row's `cost_basis_override` (0 without one); always 0 for `REWARD_MERGE` |
| Positive `ADJUSTMENT` | `ADJUSTMENT_IN` | The row's `cost_basis_override`, 0 without one |
| Negative `ADJUSTMENT` | `ADJUSTMENT_OUT` | 0 for a row read from the database (see below) |
| A transaction id in `split_ratios_by_tx_id` | `SPLIT` | — |
| A paired `TRANSFER` | `TRANSFER_DEPART` + `TRANSFER_ARRIVE` | — |

- **Negative adjustment.** `FifoInputTransaction.from_transaction()` drops the cost basis of a negative `ADJUSTMENT`
  read from the database: such a row has no value, so every fragment closes at 0 (see
  [An `ADJUSTMENT_OUT` has no value](matching.md#handover-at-cost)).
- **Unusable split ratio.** A split whose ratio fails `is_valid_split_ratio()` is skipped: never an `ADJUSTMENT_IN` /
  `ADJUSTMENT_OUT`, no rescale, no exception.
- **Transfers.** Only a valid pair becomes two events (see [Pair normalization](splits-and-transfers.md#pair-normalization)).

---

## 📋 Inventory effects

| Event | Effect on inventory |
|-----------|---------------------|
| `BUY` | Closes the broker's `SHORT` fragments first (`close_reason="BUY"`); the remainder opens a `LONG` lot. |
| `SELL` | Closes the broker's `LONG` fragments in the replay's order (FIFO or LIFO). The remainder opens a `SHORT` lot only if `broker_shorting[broker_id]` is true; otherwise `FIFO_SOURCE_QUANTITY_MISSING`. |
| `REWARD` | Income in kind, treated as a `BUY` at the value on receipt: closes `SHORT` fragments first, the remainder opens a `LONG` lot. |
| `REWARD_MERGE` | `MERGED` view only: the units join the broker's `LONG` lots in custody at the close of the day before (see below). |
| `ADJUSTMENT_IN` | Closes `SHORT` fragments first (`close_reason="BUY"`) at its `unit_price`; the remainder opens a `LONG` lot at that price and resolves its reference price. |
| `ADJUSTMENT_OUT` | Closes `LONG` fragments in the replay's order (`close_reason="ADJUSTMENT_OUT"`), at the price of its kind (see [An `ADJUSTMENT_OUT` has no value](matching.md#handover-at-cost)). |
| `TRANSFER_DEPART` | Takes `LONG` broker fragments in the replay's order from the source, may open `IN_TRANSIT` fragments, realizes **no P&L** (see [Depart](splits-and-transfers.md#depart)). |
| `TRANSFER_ARRIVE` | Closes the transit fragments and reopens custody at the destination, same quantity and unit price. |
| `SPLIT` | Multiplies active fragment quantities by the ratio and divides unit prices by it, keeping the cost (see [Split Handling](splits-and-transfers.md#split-handling)). |

**`ADJUSTMENT_IN` price and currency.** The price is the row's `cost_basis_override`, 0 without one. Its currency is
`cost_basis_currency` (else the row's `currency`) when the row carries a cost basis, and the row's `currency` otherwise.

**`REWARD_MERGE`.** The units join pro rata to the lots' open quantity, at no cost: each lot keeps its cost and its unit
cost falls, a partial split of those lots. Each growth is a `RewardMerge`. Units in transit take no part. With no lot
to join, the reward opens a lot of its own at cost 0 and records the informational issue
`REWARD_NOT_MERGED_NO_OPEN_LOT`.

**Missing quantity.** An `ADJUSTMENT_OUT` that finds too little records an issue. It never opens or consumes SHORT
inventory: `SHORT_ADJUSTMENT_NOT_SUPPORTED` on a broker with SHORT exposure, `FIFO_SOURCE_QUANTITY_MISSING` otherwise.

---

## 📅 Event ordering on the same date {: #event-ordering-on-the-same-date }

`classify_events()` sorts by date, then by phase (`_EVENT_PHASES` in `fifo/events.py`), then by transaction id:

```mermaid
flowchart LR
  D[TRANSFER_DEPART] --> A[TRANSFER_ARRIVE] --> S[SPLIT] --> M[REWARD_MERGE]
  M --> I[inflows<br/>BUY, REWARD,<br/>ADJUSTMENT_IN] --> O[outflows<br/>SELL,<br/>ADJUSTMENT_OUT]
```

- **Transfers first** keep the transit intervals half-open, and a same-day split sees the custody after the transfer.
- **Inflows before outflows**, in both methods. A sale recorded before the purchase of its day does not fail a broker
  without shorting. This matches the balance check at saving time, which reads the quantity at the end of the day.
- On a broker with shorting, selling and buying back on the same day opens a LONG lot closed that day. Its realized
  P&L equals the one a short would give; a long lot is the preferred reading.

!!! example "A sale typed before its purchase"

    On one day a broker without shorting records a `SELL` of 5 (id 11) and a `BUY` of 5 (id 12). The `BUY` runs first
    and opens a lot of 5; the `SELL` closes it. No `FIFO_SOURCE_QUANTITY_MISSING`.
