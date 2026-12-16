# 💸 Economic Allocation Stage

After the replay loop, `run()` calls `_allocate_economics()`. The stage is **read-only** on inventory: quantities,
fragments and closures never change. It reads `economic_events` — `DIVIDEND`, `INTEREST`, `REWARD`, `FEE`, `TAX`, each
with a `native_amount` and a `target_amount` — and produces:

- per-lot accumulators (`economic_accumulators_by_lot`);
- an audit trail (`economic_allocation_groups`);
- asset-level orphans (`asset_orphan_income`, `asset_orphan_fees`, `asset_orphan_taxes`).

!!! info "Costs without an asset are out of scope here"

    A `FEE` / `TAX` with `asset_id = null` never reaches `economic_events`: the Portfolio Engine accounts for it.

---

## 💵 Income (`DIVIDEND` / `INTEREST` / `REWARD`)

`_allocate_income_pools()` groups income by pool key `(broker, date, economic_type, native_currency, target_currency)`
and shares each pool among the eligible lots.

- **Eligibility is D-1.** A lot is eligible if it has open **LONG** quantity at the end of `date - 1`, at the paying
  broker, quantity that left it `IN_TRANSIT` included (`eligible_income_quantity()`, `eligibility.py`). A `BUY` on the
  income date is not eligible; a lot closed by the end of `date - 1` is not either.
- **One eligibility rule.** Yield on Cost (`backend/app/services/financial_math/yield_on_cost.py`) counts eligible
  quantity with the same public function, on the day before only: it has no last-day rule for an income paid after
  the position closed (below).
- **Weights.** `w_i = EligibleQty_i / Σ EligibleQty_j`, shared with a running remainder so the pool total is kept
  exactly.
- **Signed amounts.** A pool sums its amounts with their sign, as the Dashboard does (`NativeCash.flows()` keeps income
  signed): a negative correction lowers the lots' income, and an orphan pool can be negative.
- **Paid after the position closed.** A `DIVIDEND` or `INTEREST` with no lot held the day before goes to the lots the
  broker held at the end of the **last day it held any**, by the same weights, when the payment is at most 90 days
  after that day (`income_cutoff()`, `INCOME_AFTER_CLOSE_DAYS`, `eligibility.py`): audit rule
  `ASSET_INCOME_LAST_HOLDINGS`. The right to it came at an ex-date before the sale. Further back is more often a data
  error (a wrong asset) than a late payment. A lot opened and closed within one day is held at no day's end.
- **No eligible lot.** The whole pool becomes `asset_orphan_income`, with an `ASSET_INCOME_NO_ELIGIBLE_LOTS` issue and
  an audit group tagged `ASSET_INCOME_HOLDINGS`.
- **`REWARD`.** Its income is its value on receipt, shared like a dividend among the lots held the day before. With
  none (an airdrop, a learning reward) it goes to the `LONG` lot the reward opened, audit rule `REWARD_OWN_LOT`, never
  to orphan income.

!!! example "A dividend over two lots"

    At the end of 9 May an older lot holds 30 units and a newer one 10 at the paying broker. A dividend of 40.00 on
    10 May gives 30.00 to the first and 10.00 to the second. A lot bought on 10 May gets nothing.

!!! example "A dividend paid after the sale"

    Ex-date 10 March, everything sold on 20 March, 40.00 paid on 5 April. On 4 April no lot is held; at the end of
    19 March lot A held 10 units and lot B 30: A gets 10.00, B 30.00, under `ASSET_INCOME_LAST_HOLDINGS`. Paid on
    18 June (91 days after 19 March) the dividend would be orphan.

---

## 💸 FEE / TAX

`_allocate_cost_pools()` first serves the **linked charges** (a `FEE` or `TAX` with a `parent_transaction_id`), then
pools the rest.

```mermaid
flowchart TD
  C[FEE / TAX] --> W{parent dated after<br/>replay_until?}
  W -->|yes| O1[orphan:<br/>PARENT_AFTER_RANGE]
  W -->|no| P{parent kind}
  P -->|replayed BUY / SELL| T[LINKED_TRADE]
  P -->|DIVIDEND / INTEREST| I[LINKED_INCOME<br/>or orphan]
  P -->|replayed REWARD| R[LINKED_INCOME:<br/>where its income goes]
  P -->|none of these| L[day's pool:<br/>the ladder]
```

### 🔗 A charge linked to a trade

A charge whose parent is a `BUY` / `SELL` of its broker that the engine replayed goes, alone, to `_split_trade_cost` of
that trade, whatever the charge's date. That trade's lots are those it opened and those it closed, in the run's
matching order. The audit group has rule `LINKED_TRADE` and the charge's date (`_linked_trade_operations`).

### 💰 A charge linked to an income

A charge whose parent is a `DIVIDEND` / `INTEREST` of its broker, not after `replay_until` (`_linked_income_parent`),
goes alone to the lots that earned that income.

- **Lots and weights.** `_holding_operations(income broker, _cash_income_cutoff(…), …, "INCOME")`: the same day and
  quantity weights as the income's own group (the day before, or the last day held for an income paid after the
  position closed) and as a `SAME_DAY_INCOME` tax.
- **Audit.** Rule `LINKED_INCOME`, the charge's date; its `INCOME` operation carries the income's id as
  `operation_transaction_id`. A same-day tax linked to its income takes this branch too.
- **No lot earned the income.** The charge is an orphan with it: an empty `LINKED_INCOME` group, the whole charge as
  `native_orphan` / `target_orphan`, and `ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`, dated on the charge, with
  `parent_transaction_id` and `parent_date` in its params.

**An income of amount 0** has no engine event: the service's income loader keeps `amount != 0` only, while the API
accepts one (a dividend whose tax was withheld with nothing paid out). A charge linked to it reads the parent's facts
instead: `event.parent`, loaded by `_load_linked_parents` with no amount filter. The same branch then applies; the
income's amount plays no part in the weights. When the engine has an event for the parent, the event wins.

### 🎁 A charge linked to a reward {: #charge-linked-to-a-reward }

A charge whose parent is a `REWARD` of its broker that the engine replayed, not after `replay_until`
(`_linked_reward`), goes where that reward's income goes (`_reward_charge_operations`). The charge's date, and the trades
or income of its day, play no part.

| View | The charge goes on |
|------|--------------------|
| `OWN_LOT` | The lots of the reward's income: those held the day before, with the income's weights; with none, the lot the reward opened (`REWARD_OWN_LOT`, an `OPENING` operation). A reward of unknown value has no income group: the charge goes where its income would |
| `MERGED` | The lots that took its units (`reward_merges`), by the units each took; with none, the lot of its own the reward keeps at no cost |

- **Audit.** Rule `LINKED_INCOME`, the charge's date; every operation carries the reward's id as
  `operation_transaction_id`.
- **The income is orphan** (no lot held the day before, and the reward's units covered a short): the charge is an
  orphan with it, as for a cash income.
- The reward is read from the replayed rows, not from the income events: in the `MERGED` view it books no income.

!!! example "A staking reward with its tax"

    Lot A holds 100 units and lot B 300 at the end of 3 March. A reward of 4 units worth 10.00 on 4 March gives its
    income 2.50 to A and 7.50 to B; its linked tax of 2.00 goes 0.50 to A and 1.50 to B. With no lot held on 3 March
    the income and the tax both go on the reward's own lot.

### ⏳ A charge waiting for its parent

With `replay_until` set, a charge whose parent of its broker — a `BUY` / `SELL`, or an income: a `DIVIDEND`,
`INTEREST` or `REWARD` — is dated after it goes on no lot (`_waiting_parent`). The parent is found in the replayed rows,
then in the income events, then in the event's `parent` facts (`LinkedParent`: date, type, broker).

- It is an orphan with its own group, `LINKED_TRADE` or `LINKED_INCOME` by the parent's kind, no operations, the
  whole charge as `native_orphan` / `target_orphan`.
- Its issue is `ASSET_COST_LINKED_PARENT_AFTER_RANGE`, with `parent_transaction_id` and `parent_date`.
- It stays so until the analysis reaches the parent.

**Joins the day's pool instead:** a charge linked to a parent the engine knows nothing about (no event, no facts), to
another broker's row, or to a trade that opened and closed nothing; and a trade parent after the last replayed
transaction when `replay_until` is `None`.

### 🪜 The pool ladder

The rest is pooled and matched to operations by `_match_cost_operations`, weighting by `target_amount`. The weights
keep every same-day trade, also one a linked charge already served, so an unlinked charge lands where it would without
the link. A cost pool sums its amounts in absolute value, as the Dashboard counts fees and taxes.

| Cost | Matching order (the first non-empty wins) |
|------|----------------------------------------|
| `FEE` | same-day trades → previous-day trades → holdings fallback → orphan |
| `TAX` | same-day income → same-day trades → previous-day income → previous-day trades → holdings fallback → orphan |

- **Income, for a `TAX`** (`_income_day_operations`): a cash income event, or a `REWARD` the engine replayed at that
  broker, in either view (`financial_math/income.py`). A cash income sends the tax to its own lots: those held the day
  before, or on the last day held when it was paid after the position closed. A
  reward sends it where the reward's income goes, as a charge linked to it would
  ([A charge linked to a reward](#charge-linked-to-a-reward)). Several rewards share the tax by the units each brought,
  one operation per reward.
- **The income is orphan:** the whole `TAX` pool is orphan with it, under the income rule. On a day of a dividend and a
  reward, a dividend that reached no lot leaves the tax to the reward's lots.
- **Rule per group:** `LINKED_TRADE`, `LINKED_INCOME`, `SAME_DAY_MIXED_TRADES`, `SAME_DAY_TRADES`,
  `PREVIOUS_DAY_TRADES`, `OPEN_LOTS_FALLBACK`, and the income variants (`SAME_DAY_INCOME`, `PREVIOUS_DAY_INCOME`).
- **Order:** within each cost type the linked groups (`LINKED_TRADE` and `LINKED_INCOME` in one list) come first, by
  charge date and id.
- **Crossing to lots:** a cost on a matched trade goes to the lots that trade touched — the lot a `BUY` opened, the lots
  a `SELL` consumed — so it follows the lots the matching already chose.
- **No target:** the cost becomes `asset_orphan_fees` / `asset_orphan_taxes`, with `ASSET_COST_NO_ELIGIBLE_LOTS`.

!!! tip "Per-pool conservation (locked by tests)"

    For every pool: `Σ allocated_to_lots + orphan == converted pool total`. `TestEconomicConservation` asserts it, so
    income, fees and taxes are never lost or counted twice.

---

## 🔎 Three-level audit

Each pool emits:

1. an `EconomicAllocationGroup`;
2. its `operation_allocations`, one per matched `BUY` / `SELL` / income;
3. their `lot_allocations`, one per lot.

Each level carries `source_transaction_ids`, `rule`, `weight`, and both `native_*` and `target_*` amounts. The service
maps them to `economic_allocation_groups`, kept on the model and left out of the answer: the frontend does not draw this
provenance, it shows the net breakdown only.

---

## 📈 Net annualization handoff

The engine returns realized P&L and the economic accumulators. `lot_summary_figures()`
(`financial_math/lots/summary.py`), called by `LotsAnalysisService._build_lot_summaries()`:

1. derives `total_pnl`;
2. subtracts the allocated FEE / TAX into `net_total_pnl`;
3. computes `net_total_return`;
4. annualizes **that net figure** over `opening_date → closing_date` (closed lots) or `opening_date → analysis_end`
   (open lots).

So `LotSummarySchema.annualized_return` annualizes `net_total_return`, not the gross `total_return`.
