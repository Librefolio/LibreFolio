# 🚚 Transfers in the Lots Analysis

The engine pairs the two legs of a transfer and moves the units as custody (see
[Splits and Transfers](../fifo_lot_engine/splits-and-transfers.md)). The service handles three cases the engine
cannot see on its own: a leg whose partner is outside the scope, a leg whose partner is after the window, and a move
that leaves and arrives on one day.

---

## ↔️ Transfers Across the Scope's Edge {: #scope-edge-transfers }

A scope can hold one leg of a transfer and not the other: `broker_ids` names the receiver alone, or a co-owner sees one
of the two brokers. The engine replays the scope's rows only, so it could not pair that leg and would fail the whole
asset (`TRANSFER_PAIR_MISSING`). Instead `read_transfers_at_scope_boundary()` (`financial_math/lots/scope_boundary.py`)
reads the leg as the scope sees it, as the broker-scope Dashboard does:

| Leg | Read as | Effect |
|-----|---------|--------|
| In (quantity > 0) | An `ADJUSTMENT` in, at the leg's own `cost_basis_override` / `cost_basis_currency` (the Auto cost a receiving leg carries) | A lot opens on the arrival day at that cost. A leg without a cost basis is a costless adjustment: `MISSING_COST_BASIS`, `DEGRADED` |
| Out (quantity < 0) | An `ADJUSTMENT` out, at the market value of its day: the resolver's mark brought to one unit (`compute_holding_value`), in the mark's currency | The lots close on the departure day; the scope realizes market − FIFO cost, the gain made while in it |
| Out, no observation on or before its day | An `ADJUSTMENT` out flagged `hands_over_at_own_cost` | Each fragment leaves at its own FIFO cost: realized 0. The day is one the analysis values at cost (`CURRENT_PRICE_ASSUMED_AT_COST`) |

!!! example "One transfer seen from each broker"

    A lot of 10 bought at 50 at broker A moves to broker B, where the price that day is 70. Viewing A alone, the leg out
    closes the lot at 70: A realizes +200. Viewing B alone, a lot of 10 opens on the arrival day at the leg's cost
    basis.

### 🔍 When and what is read

- **When.** Only when the partner (`related_transaction_id`) exists, sits at a broker outside the scope and pairs back:
  a `TRANSFER` linked to the leg, of the same asset, of the opposite sign and the same absolute quantity — the engine's
  own pairing checks. A pair really missing or broken is left as it is, and the engine still fails it.
- **What is read of the partner.** Its pairing columns only (`_read_at_scope_boundary()` selects id, broker, asset, type,
  quantity and link), never an amount or a cost. Nothing of a broker outside the scope reaches the figures.
- **Detached copies.** Each read leg is a `FifoInputTransaction` (type `ADJUSTMENT`, no link, amount 0) in the leg's
  place; the ORM rows never change. The split ratios and the price series come from the rows as loaded, before the
  reading: an `ADJUSTMENT` is never an observation, a `TRANSFER` only as the cost estimate of an asset with nothing
  else yet.
- **Every reader.** The engine, the histories, the conversions and the average-cost lines read the returned list.
  `FifoInputTransaction.from_transaction()` hands a copy back as it is, so the flag survives
  `build_engine_transactions()`.

### 🏷️ Labels

The rows of a read leg keep the adjustment `kind`, which every figure reads, and carry
`LotTimelineEventSchema.scope_boundary` for their label:

- `IN` on the arriving leg's opening row (`ADJUSTMENT_IN`);
- `OUT` on every closure row of the departing leg (`ADJUSTMENT_OUT`);
- `None` on every other row.

`_build_lot_event_rows()` passes `boundary.legs` to `_build_opening_and_split_rows()` and `_build_closure_rows()`, and
`_boundary_direction()` looks each row's `transaction_id` up there. It is a label only: the partner broker is never
named. The lot views show such a row as a transfer (see
[Lots Analysis](../../../frontend/components/features/lots-analysis/table-and-modal.md#scope-edge-transfers)).

### 📈 Performance and yield on cost

- **Performance.** `build_performance_history()` moves a read leg's market value across the scope — money in for a leg
  that arrives, out for one that leaves — through `PerformanceSourceContext.boundary_legs`. It counts it exactly as a
  transfer whose two legs the re-run over the accessible brokers holds; the two paths give the same series.
- The re-run reads the edge of the accessible brokers in turn, for a partner at a broker the user cannot see. On a day
  valued at cost a leg moves the cost of its units instead (see [Estimated-at-Cost Fallback](estimated-at-cost.md)).
- **Yield on cost.** `financial_math/yield_on_cost.py` reads the arrivals alone (`read_arrivals_at_scope_boundary()`):
  an arrival whose partner is at a broker the user cannot see becomes an `ADJUSTMENT` in, and its partner leaves the
  replay, where it would join a broker with no history and fail. A departure keeps its partner, because the yield on cost counts units in transit for the broker they left.
  It needs no price: its cost is the Dashboard's average cost of the position.

**The same rule as the Dashboard.** In a broker's own view the Dashboard counts an incoming leg's cost basis in the
average cost and its market value as capital, and an outgoing leg's market value as the capital that left. Lots and
Dashboard agree broker by broker.

---

## ⏳ Transfers In Transit at the End {: #in-transit-at-date-to }

The analysis reads the rows up to `date_to`. A transfer still on its way that day (departure ≤ `date_to` < arrival, in
either order of the legs' dates) would lose its arriving leg, and the engine would fail the asset
(`TRANSFER_PAIR_MISSING`) even over every broker. The Dashboard keeps such units in transit until the arrival; the lots
do the same:

- `_load_late_transfer_legs()` loads the partners, dated after `date_to`, of the scope's `TRANSFER` legs that sit in the
  scope (same asset, a `TRANSFER`), as detached `FifoInputTransaction` copies. They go to the engine only: no history,
  WAC line or rate reaches past `date_to`.
- The engine replays up to `date_to` (`replay_until`): the arrival is not applied and the fragment stays `IN_TRANSIT`,
  valued at market like any open fragment.
- The lot carries the `IN_TRANSIT` state, the Gantt draws the transit to the end, and the timeline has the
  `TRANSFER_DEPART` row and no `TRANSFER_ARRIVE` (`_build_transfer_rows()` writes no arrival for a fragment still in
  transit).
- The `PERFORMANCE_HISTORY` re-run over the accessible brokers does the same. Its performance counts the transit value
  only when both brokers are in the requested scope (`_fragment_in_scope`), as the Dashboard's combined view.
- A partner outside the scope is read at the scope's edge instead, whatever its date.

---

## 📅 A Transfer That Leaves and Arrives the Same Day {: #same-day-transfer }

A move that takes days leaves an `IN_TRANSIT` fragment, which names its source and destination: `_build_transfer_rows()`
reads a `TRANSFER_DEPART` and a `TRANSFER_ARRIVE` row off it. A same-day move opens no transit, so its only piece is the
destination fragment `lot:{lot}/transfer:{pair}/to:{broker}`, which names neither broker.

The pair's brokers are in the engine's classified `TRANSFER_DEPART` events: `_transfer_brokers()` maps each pair id to
its (source, destination), and the service gives the move the same two rows on that day:

- the `TRANSFER_DEPART` row names no broker of its own and carries both ids, as a move of days does;
- the `TRANSFER_ARRIVE` row keeps the destination as its `broker_id` and carries both ids too;
- both read the destination fragment (`fragment_id`, quantity, price); the departure sorts first, though both share the
  pair id as `transaction_id`.

A piece whose pair the replay did not classify (a leg read at the scope's edge) keeps its one arrival row and names no
origin. No figure changes: the histories read the fragments, not these rows.
