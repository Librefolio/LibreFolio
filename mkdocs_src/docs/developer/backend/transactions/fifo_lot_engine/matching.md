# ⛏️ Matching: FIFO or LIFO {: #matching-fifo-or-lifo }

The order in which outflows take lots is decided in one place, `_broker_fragments()`: the queue of one broker. Sales,
outgoing adjustments, short covers and transfer departures all take from it. The queue is **per broker** in both
methods.

```python
fragments = [fragment for fragment in self._active_fragments.values() if ...]
in_lot_order = sorted(fragments, key=lambda fragment: (fragment.start_date, fragment.fragment_id))
if self.matching_method is LotMatchingMethod.LIFO:
    return sorted(in_lot_order, key=lambda fragment: (self._lots[fragment.lot_id].opening_date, fragment.lot_id), reverse=True)
return sorted(in_lot_order, key=lambda fragment: (self._lots[fragment.lot_id].opening_date, fragment.lot_id))
```

- **FIFO**: the oldest lot first, by opening date then lot id.
- **LIFO**: the most recent lot first, both keys descending.
- Within one lot, its fragments stay in the order they started, in both methods: the method changes which lot closes,
  never the price a fragment carries.

!!! example "Two lots, one sale"

    A broker holds an older lot (10 units, opened 1 March at 50) and a newer one (10 units, opened 1 June at 60). A sale
    of 4 at 70 closes 4 of the older lot in FIFO (realized +80) and 4 of the newer one in LIFO (realized +40).

---

## 🧭 What the method does not change

- **A transferred lot keeps its purchase date** in the arrival broker's queue.
- **The same lots in both methods.** A lot is born of an inflow, so ids, opening dates, quantities and costs do not
  depend on the method (pinned by `test_lifo_lot_engine.py`). A position closed in full realizes the same total.
- **The same failures.** The four codes that fail a replay read a broker's quantity, which does not depend on which lot
  closes: a book that fails in one method fails in the other with the same issues.

Seen from one broker only, an arriving transfer leg is read at the scope's edge as an `ADJUSTMENT_IN` dated at the
arrival (see [Transfers Across the Scope's Edge](../lots_analysis_service/transfers.md#scope-edge-transfers)). There the
lot is born at its arrival, so the Dashboard and a broker's page may date it differently and close a different lot.

---

## 🔄 Walking the queue

`_consume_broker_fragments()` walks the queue:

1. Select the broker's fragments of one `direction`.
2. Take `matched = min(remaining, fragment.quantity)`.
3. Call `_close_position_piece(...)`.
4. Shrink the fragment, or close it.
5. Go on until the quantity is met or the inventory runs out.

Every fragment closes at the `close_unit_price` the caller passes, in the `close_currency` it passes. Two optional
per-fragment hooks override them:

| Caller | Price | Currency |
|---|---|---|
| `_apply_sell()`, `_apply_buy()` | The row's price | The row's `currency` |
| `_apply_adjustment_in()` | Its cost basis, 0 without one | The currency of that price |
| `_apply_adjustment_out()` | The event's price; `close_unit_price_of=_own_fifo_cost` when flagged `hands_over_at_own_cost` | `close_currency_of`: `_handover_currency()` |

---

## 🧮 Realized P&L math

- **LONG close**: `matched_quantity * (close_unit_price - fragment.unit_price)`
- **SHORT close**: `matched_quantity * (fragment.unit_price - close_unit_price)`

Both are native, in the lot's currency, and computed only when the closure is in that currency (see
[Closure currency](#closure-currency)).

- `SELL` and `ADJUSTMENT_OUT`, the two closures of LONG inventory, create `proceeds = matched_quantity *
  close_unit_price`: a sale's cash, or the value a scope-edge transfer leg hands over.
- An `ADJUSTMENT_OUT` read from the database closes at 0 in the lot's currency: no proceeds, and it realizes
  `-matched_quantity * fragment.unit_price`.
- `BUY` and `ADJUSTMENT_IN` close SHORT inventory and add no proceeds.

---

## 💱 Closure currency {: #closure-currency }

A closure's two prices can be in two currencies: `open_unit_price` in the lot's (`FifoLot.currency`),
`close_unit_price` and `proceeds` in `close_currency`. A lot moved to a broker of another currency and sold there
closes in the sale's currency. A scope-edge transfer leg priced in another currency closes in that price's.

The engine has no rates, so `_close_position_piece()` computes the native realized P&L only when both currencies are
the same. `None` counts as `target_currency` on both sides, as the lots analysis reads an amount without a currency.
Otherwise:

- the closure's `realized_pnl` is `None`;
- the lot's `realized_pnl` is `None` from that closure on, and so is a LONG lot's `cumulative_proceeds`.

The figures in the report currency belong to the lots analysis: `convert_closure()` converts each leg at its own date
and never reads the native `realized_pnl` (see
[Closures: each leg at its own date](../lots_analysis_service/fx-conversion.md#closure-conversion)).

---

## 📤 An `ADJUSTMENT_OUT` has no value {: #handover-at-cost }

A negative `ADJUSTMENT` has no value, whatever `cost_basis_override` the row holds: its units only leave the quantity.

- `FifoInputTransaction.from_transaction()` drops the override and its currency of every such row read from the
  database.
- The event's `unit_price` is 0, and every fragment closes at 0 in its lot's currency: `proceeds = 0`,
  `realized_pnl = -matched_quantity * fragment.unit_price`.
- The Dashboard agrees: no capital leaves, and the average cost the pool gives up is realized as a loss
  (`DailyStateBuilder`, see [WAC & Cost Basis — Portfolio engine](../wac/callers.md#portfolio-engine)).

!!! example "Two units taken out"

    10 units bought at 50. An `ADJUSTMENT_OUT` of 2 closes 2 units at 0: `realized_pnl = -100`, `proceeds = 0`. The 8
    left keep their unit cost of 50.

The API refuses a cost basis on such a row (`costBasisNotAllowed`).

**Priced copies.** The engine keeps the mechanics of a priced `ADJUSTMENT_OUT` for the copies the lots analysis builds
itself (`financial_math/lots/scope_boundary.py`). A transfer leg leaving the analysed brokers is read as an
`ADJUSTMENT_OUT` at the market value of one unit on its day, in the mark's currency. On a day without a price it is
flagged `hands_over_at_own_cost` instead (see
[Transfers Across the Scope's Edge](../lots_analysis_service/transfers.md#scope-edge-transfers)).

`_handover_currency(tx, fragment)` gives each closure its `close_currency`: the copy's `cost_basis_currency`, or the
lot's currency when that is empty or the row carries no cost basis. A price in another currency than the lot's leaves
the native `realized_pnl` `None`; the lots analysis converts each leg at its own date.

??? info "Data from an earlier version"

    A negative `ADJUSTMENT` may still hold a `cost_basis_override` in the database. The engine ignores it: the row
    closes at 0 like any other.
