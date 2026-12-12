# 🗑️ Broker Deletion {: #broker-deletion }

`delete_by_broker(broker_id)` deletes every transaction of a broker and returns how many it deleted. It checks
neither access nor balances. Its callers are in `BrokerService`:

| Caller | When |
|--------|------|
| `delete_bulk()` | `DELETE /brokers?ids=…&force=true` on a broker that still has transactions; it requires `OWNER` on the broker. An administrator may pass `as_user_id` (403 for anyone else): `all` skips the role check, `<id>` checks that user's role instead |
| `leave_broker()` | The last `OWNER` leaves (`DELETE /brokers/{broker_id}/access/me`): it calls `delete_bulk()` with `force`. Account deletion (`delete_user()`, `accounts/user_service.py`) calls `leave_broker()` on every broker of the account |

---

## 🔗 Pairs that lose a half

The broker's own pairs, both halves on it (an intra-broker `FX_CONVERSION`), go whole: their links are cleared, then
every row of the broker is deleted.

A pair with **another** broker loses one half. The other half, on that broker, whatever the caller's role there,
becomes the standalone row a split of the pair leaves. A linked type without its partner would break the FIFO lots,
which refuse a `TRANSFER` alone (`TRANSFER_PAIR_MISSING`). One case only loses the link: a link no split knows.

```mermaid
flowchart TD
    S["surviving half<br/>on another broker"] --> T{"type"}
    T -->|"TRANSFER, qty > 0"| R["ADJUSTMENT in<br/>(Auto cost if none)"]
    T -->|"TRANSFER, qty < 0"| G["ADJUSTMENT out<br/>without cost basis"]
    T -->|"CASH_TRANSFER,<br/>FX_CONVERSION"| C["WITHDRAWAL or DEPOSIT<br/>by sign"]
    T -->|"other"| O["same type,<br/>link removed"]
```

| Surviving half | Becomes |
|----------------|---------|
| Received `TRANSFER` (quantity > 0) | `ADJUSTMENT` with the same quantity, asset, cost basis and its currency, cash currency, date, description and tags; first given its sender's Auto cost when it has no cost basis (below) |
| `CASH_TRANSFER`, `FX_CONVERSION` | `WITHDRAWAL` when its amount is negative, `DEPOSIT` otherwise, without asset |
| Giving `TRANSFER` (quantity < 0) | `ADJUSTMENT` with the same quantity, asset, cash currency, date, description and tags, without a cost basis: an `ADJUSTMENT` taking units out has no value (below) |
| Any other type carrying a link | The same type, without its link. An `ADJUSTMENT` can carry one in older data; a new batch refuses to link two (`pairAdjustmentNotAllowed`) |

Each of these rows loses its `related_transaction_id` and gets a new `updated_at`, so the caches fingerprinted on it
compute again: the portfolio engine's (`compute_tx_fingerprint()`) and the WAC facade's (`compute_wac_iterative()`).
No quantity or amount changes: the other broker's balances stay as they were.

The side rule and the per-half conversion are the split's own helpers in `batch_edits.py`, shared with
`apply_splits()`:

- `pair_sides()` returns the giving and the receiving half, by quantity for a `TRANSFER`, by amount otherwise;
- `make_standalone()` re-types one half in place, clears its link (and its asset, unless it becomes an `ADJUSTMENT`),
  and sets `updated_at`.

---

## 📥 A received `TRANSFER` without a cost basis

One is required: a batch that creates such a leg without it is refused with `costBasisRequired` (see
[Persisted Cost Basis](../wac/persisted_cost_basis.md#persisted-cost-basis)). Older data can lack it. Such a leg first
gets its sender's **Auto cost**, computed while the sender's rows still exist:

1. `_auto_cost_source()` names the pool: the sender's broker up to the date the units left, without the outgoing leg;
2. `_auto_cost()` runs `compute_wac_iterative()` on it;
3. `_write_auto_cost()` writes `cost_basis_override` and `cost_basis_currency` together.

All three helpers come from `_compute_wac_for_auto_items()` (`auto_cost.py`), which uses them too. Every cost is
computed before any row changes, so a computation that fails leaves every row as it was (`delete_bulk()` reports that
broker as failed).

- An empty pool gives what Auto's facade gives, a zero cost.
- A missing conversion writes nothing, and the `ADJUSTMENT` stays without a cost basis (see
  [WAC & Cost Basis — Diagnostics](../wac/callers.md#diagnostics)).

**An unreadable pool.** The Auto cost raises `UnreadablePoolError` when its pool, the deleted broker's, holds a row
whose quantity, amount or cost basis cannot be read (see [Unreadable pool](../wac/auto_modes.md#unreadable-pool)).
The deletion of that broker then fails whole: `delete_bulk()` rolls back its savepoint and reports it failed with the
error's message, which gives the number of such rows and never an id. Nothing of that broker changes, and the other
brokers of the request go on.

---

## 📤 The giving leg of a `TRANSFER`

The outgoing side of a `TRANSFER` takes no cost basis (`cost_basis_pair` in `TX_TYPE_METADATA` marks it
`forbidden`), and an `ADJUSTMENT` taking units out has no value: its units only leave the quantity, at 0 in the FIFO
lots, and their cost is realized as a loss (see
[An `ADJUSTMENT_OUT` has no value](../fifo_lot_engine/matching.md#handover-at-cost)).

So `make_standalone()` turns the leg into an `ADJUSTMENT`, and `delete_by_broker()` clears `cost_basis_override` and
`cost_basis_currency`. No cost is computed for it, so it needs no rate and is always converted.

A giving leg leaves its pair the same way wherever else it does: on a split of the pair (see
[Split & Promote](../split_promote.md#transfer-giving-leg)).

??? info "Data from an earlier version"

    A deletion made by an earlier version could leave a giving leg as a `TRANSFER` without its partner. The
    `lone-transfer-legs` step, which runs right after the post-migration fixes, converts it the same way (see
    [Lone giving legs](../../../architecture/database/post_migration.md#lone-transfer-legs)).

Tests: `./dev.py test services broker` (`TestDeleteBulkCrossBrokerPair`) and
`./dev.py test services orphan-transfer-numbers` (`TestOrphanOutgoingTransfer`: the sending broker's lots and
Dashboard once the receiver is deleted).

---

## 📊 What the conversion changes in the figures

- **Received asset, lots.** The receiving broker's lots open a **new** lot on the transfer date, at the cost basis
  (`ADJUSTMENT_IN` in `financial_math/fifo/engine.py`): the holding period restarts, since the sender's lots cannot
  move there with their own dates.
- **Received asset, Dashboard.** The receiving broker's capital takes the units at their cost, as for any priced
  in-kind `ADJUSTMENT` (`_is_capital_adjustment()`), instead of their market value at arrival
  (`DailyStateBuilder._transfer_leg_capital()`): its gain also counts what the units gained before the transfer.
- **Given asset, lots.** The sending broker's lots do not fail on `TRANSFER_PAIR_MISSING`: the `ADJUSTMENT_OUT`
  closes its FIFO lots at 0, realizing their cost as a loss, and the asset's performance history counts no money out
  (see [Lots Analysis Service](../lots_analysis_service/histories.md#history-builders)).
- **Given asset, Dashboard.** The sending broker's capital does not move, instead of losing the units' market value on
  the transfer date (`_transfer_leg_capital()`): the units leave its NAV, and the average cost they give up is
  realized as a loss (`DailyStateBuilder`, see [WAC & Cost Basis — Portfolio engine](../wac/callers.md#portfolio-engine)).
- **Cash halves.** Capital and P&L do not change: an unlinked `CASH_TRANSFER` or `FX_CONVERSION` counts as an
  external cash flow (`ScopeAwareTransactionClassifier`), as the `DEPOSIT` or `WITHDRAWAL` it becomes does. The cash
  pools that fund purchases from new capital or from reinvested returns (`K_b`, `R_b`, `W` of the
  [Three-Pool Cash Model](../../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w))
  move for the unlinked leg exactly as for that `DEPOSIT` or `WITHDRAWAL`.

What reads the type counts the converted row: the portfolio summary's `total_deposited`, `total_withdrawn` and
`net_deposited_capital`, and the deposits series of `get_deposit_history()` (`DEPOSIT` only).

---

## 🧱 One savepoint per broker

`delete_bulk()` deletes each broker of a request in a savepoint of its own (`self.session.begin_nested()`) through
`_delete_one()`. It flushes its writes, the broker's own delete included, while the savepoint is open, so a write
error surfaces before the savepoint is released.

A broker whose deletion fails at any point leaves every row as it was, its own and the other halves on other brokers,
even after `delete_by_broker()` wrote an Auto cost on a surviving half or unlinked the broker's own pairs. Its result
has `success=False` and the error as `message`; the brokers before and after it in the request are still deleted.

`delete_bulk()` never commits; its caller does:

- `DELETE /brokers` commits when `response.errors` is empty, which `delete_bulk()` never fills: a broker that fails is
  reported in `results`;
- `DELETE /brokers/{broker_id}/access/me` commits when `leave_broker()` succeeds;
- account deletion (`delete_user()`) is all or nothing: it rolls everything back when a broker cannot be released, and
  the savepoints nest inside its transaction.

### 🔓 Open the transaction before the savepoints

Nesting needs an open transaction, and pysqlite defers `BEGIN` until the first write. A savepoint opened after reads
alone is SQLite's outermost transaction, and its `RELEASE` commits: the caller's later rollback cannot bring
that broker back.

So `delete_bulk()` first calls `begin_writes(self.session, Broker)` (`backend/app/db/session.py`), which runs an
`UPDATE` of that table matching no row (`where(false())`). pysqlite emits `BEGIN` before it, and inside an open
transaction it changes nothing.

- A write path that opens per-item savepoints after reads must call `begin_writes()` first.
- `AssetCRUDService.delete_assets_bulk()` (`assets/crud.py`) runs its own no-op `UPDATE` for the same reason.
- A global SQLAlchemy `begin` listener emitting `BEGIN` up front is ruled out: a session that reads, sees another
  writer commit, then writes, fails at once with `SQLITE_BUSY_SNAPSHOT`.

Tests: `./dev.py test services broker` (`TestDeleteBulkOneSavepointPerBroker`, BR-U-081…085) and
`./dev.py test services user-profile` (`TestDeleteUser`, the two `test_delete_user_is_all_or_nothing_*` cases);
BR-U-082 and those two fail without `begin_writes()`.
