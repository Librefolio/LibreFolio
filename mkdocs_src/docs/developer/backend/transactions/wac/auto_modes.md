# 🔄 Inline Batch Auto Modes

`cost_basis_mode` is a request-only instruction on `TXCreateItem` and `TXUpdateItem`; it is not a database column.

| Mode | Batch behavior |
|------|----------------|
| `auto` | Compute and persist the per-unit WAC; return a compact WAC result |
| `auto-detail` | Compute the same value and also return qualifying transactions and price detail |
| `manual` | Use the submitted `cost_basis_override`; do not add the row to the auto-WAC worklist |

The Auto modes are accepted only on a received `TRANSFER` and an `ADJUSTMENT` adding quantity (rules 12 and 12c, see
[Persisted Cost Basis](persisted_cost_basis.md#which-rows-take-one)). So a `TRANSFER` in Auto is always the receiving
side.

```mermaid
flowchart LR
    C["create"] --> P["promote"] --> L["link resolution"] --> W["compute_wac_and_fx_issues()"]
    W --> V["validate required<br/>cost basis"] --> B["balance replay"]
```

`compute_wac_and_fx_issues()` (`batch_costs.py`) calls `TransactionService._compute_wac_for_auto_items()`
(`auto_cost.py`) only when no non-balance issue already exists. The create stage has already flushed the new rows, so
they have their ids. All of this work stays in the caller's session: neither the WAC helper nor the batch stages
around it commit.

---

## 🎯 Which rows, which pool

`_compute_wac_for_auto_items()` scans only `parsed_creates` and `parsed_updates` for `auto` or `auto-detail`, and
costs each item on its own row:

- a create on the row `apply_creates()` flushed for it, read by create index from `context.created_by_index` (its
  `created_rows` argument);
- an update on the row its `id` names.

For each selected row, `_auto_cost_source()` chooses the pool to average:

- **the receiving side of a `TRANSFER`** (a `TRANSFER` row with `related_transaction_id`) averages its partner's
  broker as of the partner's date, when the units left, leaving out the partner's outgoing leg and the row itself;
- **any other row** (an incoming `ADJUSTMENT`) averages its own broker as of its own date, leaving itself out.

`related_transaction_id` is in place before the WAC step whatever the origin of the pair:

- `resolve_create_links()` sets it for a pair created in the same batch;
- `apply_promotes()` sets it for a pair formed by a promote;
- a saved pair being updated brings it from the database (`TXUpdateItem` has no `link_uuid`).

Reading the source pool as it was when the units left keeps their cost:

- a transfer of the whole position keeps the source's average, where counting the outgoing leg would empty the pool
  and give 0;
- a partial transfer gets the same value with or without that leg, since a reduction does not move the unit cost;
- purchases made on the source broker while the units are in transit stay out.

Then, for each row:

1. the batch's other Auto rows whose cost is not written yet, split-linked ones aside, join the excluded ids;
2. `_auto_cost()` checks that every row of the pool can be read (see [Unreadable pool](#unreadable-pool)), then
   averages it with `compute_wac_iterative()`, the excluded ids passed on;
3. a supplied `cost_basis_override.code` acts as the target-currency hint;
4. `_write_auto_cost()` writes a calculated `wac` to `cost_basis_override` and `cost_basis_currency` on the staged ORM
   row.

---

## 📅 Order: as if saved one at a time

Each Auto row gets the cost it would get were the rows saved one at a time in date order.

- The rows are costed in the order of their pool's date, the `as_of` date `_auto_cost_source()` returns; on one date
  in the order they came: the creates by index, then the updates by index.
- An Auto row of the batch stays out of the others' pools until its cost is written.

Three cases follow from it:

- a split-linked `ADJUSTMENT` in Auto is never left out: it only rescales the pool, and it gets no cost (see
  [Split-linked adjustment skip](#split-linked-adjustment-skip));
- a row whose cost could not be written (an unreadable pool, a missing conversion, a pool with nothing to average)
  stays out of the later pools, never counted at zero, and the batch refuses it anyway (`autoCostUnreadable`,
  `wacFxUnavailable`, `autoCostEmptyPool`, `autoCostUnknownPool`);
- an update in Auto counts as not costed yet: the cost its row holds is the one the Auto step replaces.

!!! example "Two Auto rows on the same day"

    A broker holds 10 units bought at 100 EUR. One batch adds two Auto `ADJUSTMENT`s of +5 on the same later day.
    The first is averaged without the second: 1,000 / 10 = 100 EUR. The second's pool then holds the first at
    100 EUR: 1,500 / 15 = 100 EUR. Both get 100 EUR, as if saved one at a time.

`wac_results` keeps the order of the items (the creates, then the updates), not the order they were costed in. Each
item carries the value written on its own row.

The excluded ids are part of the facade's cache key (see [The WAC Facade](facade.md#wac-facade)), so no Auto row reads
a result cached for another's pool. A cost the batch writes changes no row's `updated_at`, and the fingerprint alone
would not tell the pools apart.

Run the tests from the repository root (`TestWB67EachAutoCreateCostsItsOwnRow`, `TestWB67AutoRowsAreCostedInDateOrder`,
`TestWB67GuardsWhereTodaysSearchFindsTheRow`):

```bash
./dev.py test services transaction-cost-basis-rule WB67
```

The giving leg of each `TRANSFER` pair the batch splits takes no cost: it becomes an `ADJUSTMENT` without a value (see
[Split & Promote](../split_promote.md#transfer-giving-leg)). So does a giving leg a broker deletion leaves without its
partner (see [Broker Deletion](../service/broker_deletion.md#broker-deletion)).

---

## 🧬 Split-linked adjustment skip {: #split-linked-adjustment-skip }

If the selected row references an `AssetEvent` of type `SPLIT`, Auto clears both stored cost-basis fields and emits a
batch WAC result with `wac=None` and no missing pairs.

The average cost rescales the live pool when it meets the split-linked adjustment. Storing the pre-split WAC would
double the cost basis of a forward split, or halve it for a reverse split.

---

## 💱 Missing FX behavior

If `compute_wac_iterative()` returns no WAC and reports missing FX pairs, the batch stage appends a
`TXValidationIssue` with:

- code `wacFxUnavailable`;
- the originating create or update operation and index;
- field `cost_basis_override`;
- pair names plus required dates in `params`.

The response may still include `wac_results`, but the issue makes `committed=False`; the route that owns the session
then rolls back.

---

## 🚫 Unreadable pool {: #unreadable-pool }

A stored decimal that is no number (a text, or a REAL ±inf that an older version or another tool left) reads back as
`None` (`RealDecimal`, see [Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)). The
facade does not stop on such a row:

- `cost_movement_from_transaction()` skips a row whose quantity reads `None`;
- it takes a `BUY` whose amount reads `None` for a free purchase;
- it takes an acquisition whose cost basis reads `None` for one of unknown cost, counted at zero.

An Auto cost averaged from that pool would be written on the row, wrong for good.

So `_auto_cost()` (`auto_cost.py`) first counts the unreadable rows of the pool with `_unreadable_pool_rows()`,
through `count_unreadable_rows()` (`unreadable_rows.py`), the count the balance replay makes too. It counts, among the
rows `compute_wac_iterative()` loads (same broker and asset, a date up to the pool's date, a quantity not `NULL` and
not zero) minus the excluded ids, those:

- whose quantity or amount reads `None`;
- whose `cost_basis_override` is stored (not `NULL` in SQL) but reads `None`. A `NULL` cost basis is a row without
  one, such as a `BUY`, and is not counted.

When there is any, `_auto_cost()` raises `UnreadablePoolError(count)` before averaging. The error carries the count
only, never a transaction id: the pool can be another user's broker, since the receiving side of a `TRANSFER` averages
its partner's.

The guard is `_auto_cost()`'s, so it covers the costs written on rows: Auto rows, and the Auto cost a broker deletion
writes on a received leg. The PAC planner calls `compute_wac_iterative()` directly, without it. Where it raises,
nothing averaged from that pool is written:

| Caller | On `UnreadablePoolError` |
|--------|--------------------------|
| `_compute_wac_for_auto_items(..., unreadable=None)` | With a list passed as `unreadable`, the item gets no cost and no `WACPreviewResultItem`, `(operation, index, count)` is appended to the list, and the other items go on. Without a list, the error raises |
| `delete_by_broker()` | The deletion of that broker fails whole (see [Broker Deletion](../service/broker_deletion.md#broker-deletion)) |

`compute_wac_and_fx_issues()` (`batch_costs.py`) passes a list. Each item in it becomes the issue
`autoCostUnreadable` on its row: field `cost_basis_override`, `params` `{"count": N}`, no transaction id, since the
pool can be another user's. The batch is not saved.

---

## 🈳 Nothing to average {: #nothing-to-average }

An average of 0 is not always a cost. The facade gives 0 in two cases:

- **a pool that holds no units on its date**: the broker never held the asset, or sold all of it before, and the
  engine resets a pool that empties;
- **a pool whose units all entered at an unknown cost**, which the engine counts at zero (`ADD_UNKNOWN_COST`) while
  marking the cost incomplete.

Written on an incoming row, either 0 would make it a free acquisition, silently: the form starts in Auto.

So when the average it gets is 0, `_compute_wac_for_auto_items()` asks `_nothing_to_average()` why. It reads the
engine's own state through `wac_pool_holding()` (`portfolio/wac.py`): the quantity and the cost completeness of the
pool `compute_wac_iterative()` averaged, same rows, same exclusions, uncached.

| The pool holds | Answer |
|----------------|--------|
| No units | Refused with `autoCostEmptyPool` |
| Units, none at a known cost | Refused with `autoCostUnknownPool` |
| Free units, at a known cost of 0 | Units with a complete cost: the average of 0 stands |

A refused item gets no cost and no `WACPreviewResultItem`. `(operation, index, code)` is appended to the list passed
as `nothing_to_average`; without a list, `NothingToAverageError` raises. `compute_wac_and_fx_issues()` turns each into
the issue `code` on its row: field `cost_basis_override`, no `params`, no transaction id, since the pool can be
another user's. The batch is not saved.

- The user can still enter 0 by hand, for units that really came free.
- Only the batch's Auto rows are checked: `delete_by_broker()` and the PAC planner keep the facade's 0.
- A pool whose cost is only partly unknown gives an understated average, and it is written: a deliberate choice.

Run the tests from the repository root:

```bash
./dev.py test services transaction-cost-basis-rule N88
```
