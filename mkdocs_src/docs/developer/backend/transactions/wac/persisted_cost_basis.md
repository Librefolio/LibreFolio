# 🧾 Persisted Cost Basis

`transactions.cost_basis_override` is a **per-unit** amount, not a total acquisition cost. Its currency is stored in
`cost_basis_currency`; the transaction flows write and clear the two values together.

| Field | Meaning |
|-------|---------|
| `cost_basis_override` | Frozen WAC for one unit |
| `cost_basis_currency` | ISO currency code for that per-unit amount |

What an acquisition costs in the [average cost](average_cost.md#adapters):

- a `BUY` costs the absolute cash amount, in its cash currency; a `BUY` without amount is a free acquisition;
- a `TRANSFER`, `ADJUSTMENT` or `REWARD` adding quantity costs `cost_basis_override × quantity`, in
  `cost_basis_currency`, converted at its own date like any other acquisition;
- the same row without an override has an unknown cost (see [Diagnostics](callers.md#diagnostics)).

---

## 📋 Which rows take one

Both questions are read from `TX_TYPE_METADATA`, the table `GET /transactions/types` serves. `_cost_basis_rule()`
picks the rule of the row's side at call time:

- a paired type reads its `cost_basis_pair`: `[1]` for a positive quantity, the receiving side, `[0]` otherwise;
- any other type reads its `cost_basis_mode`.

| Question | Function (`backend/app/schemas/transactions/type_metadata.py`) | Answer |
|----------|----------------------------------------------------------------|--------|
| Is a cost basis required? | `cost_basis_required()`, called by `TransactionService._requires_cost_basis()` | Yes when the rule is `required_qty_pos` and the quantity is positive |
| May the row carry one? | `cost_basis_allowed()` | Yes unless the rule is `forbidden`, or `required_qty_pos` without a positive quantity |

With today's table both answers are yes for exactly three rows: a received `TRANSFER`, an `ADJUSTMENT` adding
quantity, and a `REWARD`. The frontend makes the same test before sending a cost basis (`cbAllowed` in
`frontend/src/lib/features/transactions/txPayloadHelpers.ts`).

Rules 12, 12b and 12c of `validate_transaction_business_rules()` apply the second answer: a `cost_basis_mode`, or a
cost basis sent without one, where the row takes none is refused, and a `REWARD` refuses the Auto modes. Their codes
and limits are in [Per-type rules](../service/type_rules.md#per-type-rules).

---

## 🛑 The batch's required-cost check

The batch refuses a row that requires a cost basis and has none (`costBasisRequired`):

- when it is created;
- when it becomes the receiving side of a promoted pair (see [Promote boundary](#promote-boundary));
- when an update changes its type, quantity, cost basis or its asset event link, or names a `cost_basis_mode`.

A row in Auto is given the computed WAC instead.

The update check, `_check_update_cost_basis()`, compares the row's `cost_fields()` (type, quantity,
`cost_basis_override`, `cost_basis_currency`, `asset_event_id`) with `stored_cost_fields`, which
`_load_existing_transactions()` takes when the batch loads its rows. So an update of only the notes, tags or date of a
row stored without an override passes, and the row keeps its unknown cost.

### 🔒 A split that keeps its adjustments' cost

Auto stores no cost on a split-linked row (see
[Split-linked adjustment skip](auto_modes.md#split-linked-adjustment-skip)): without the split, its units would have
an unknown cost. So the app refuses to take a split away while such an adjustment has no cost:

| Action | Answer |
|--------|--------|
| Retype of the `SPLIT` event | 409 `EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST` |
| New parameters for a Scheduled Investment plan, or leaving the plan for another provider, when the split is one the plan generated (see [Parametric Provider Change](../../assets/events/provider_change.md#parametric-provider-change)) | 409 `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST` |
| **No Provider** (`DELETE /api/v1/assets/provider`) while a split the provider generated has such an adjustment (see [Provider Removal](../../assets/events/provider_change.md#provider-removal)) | The same 409 `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST` |

Once the adjustment has a cost, 0 included, all of them go through. The market-data wipe of a currency change needs no
such refusal: it never deletes a `SPLIT`, so the adjustments keep their link and their cost (see
[Market-Data Wipe](../../assets/events/currency_change.md#market-data-wipe)).

Any other transaction linked to an event the provider generated is only disconnected (`asset_event_id` to `NULL`) and
kept. The asset form counts what a change or removal deletes before it is sent, with the dry run
[`POST /assets/provider/impact`](../../assets/events/provider_change.md#provider-change-impact).

Tests, in `backend/test_scripts/`:

- `test_api/test_lots_wac_history.py`,
  `test_forward_split_whose_adjustment_has_no_cost_is_retyped_only_once_the_adjustment_has_one`: the retype;
- `test_services/test_provider_wipe_split_guard.py`: the provider change;
- `test_services/test_provider_removal_link_guard.py`: the provider removal;
- `test_services/test_market_data_wipe_keeps_splits.py`: the currency change.

??? info "Data from an earlier version"

    An acquisition of unknown cost can come from data the batch never checked: rows written outside it, or a pair
    promoted by an earlier version, which did not check promoted pairs. It can also be an `ADJUSTMENT` whose `SPLIT`
    event an earlier version retyped. How each caller treats such a row is in [Diagnostics](callers.md#diagnostics).

---

## 🧹 An explicit `null` in an update

An update that leaves out `cost_basis_override` changes nothing. One that sends it as `null` removes the cost basis
stored on the row, `cost_basis_override` and `cost_basis_currency` together, where the row (with the update's type and
quantity applied) takes one: `cost_basis_allowed()`. `_apply_update_values()` (`batch_edits.py`) tells the `null` from
a missing key by `model_fields_set`.

- **Where a cost basis is required** (on today's table, every side that takes one), the removal changes the row's
  `cost_fields()`. The update check above refuses it with `costBasisRequired` (operation `update`, `field`
  `cost_basis_override`), and the stored cost stays.
- **Elsewhere** the `null` is ignored.
- **With `cost_basis_mode` `auto` or `auto-detail`** the `null` is ignored too: those modes compute their own (see
  [Inline Batch Auto Modes](auto_modes.md#inline-batch-auto-modes)). The frontend sends a `null` with an Auto row that
  has no currency hint yet (`buildUpdateDiff()` in `frontend/src/lib/features/transactions/txPayloadHelpers.ts`).

Run the tests from the repository root (`TestDecisionP5AnExplicitNullEmptiesTheCost`):

```bash
./dev.py test services transaction-cost-basis-rule
```

---

## 🔗 Promote boundary {: #promote-boundary }

`TXPromoteBatchItem` has no `cost_basis_mode`, and `apply_promotes()` performs no automatic WAC calculation. Rows also
present in `creates[]` or `updates[]` enter Auto only because that create or update item asked for an auto mode, never
because of the promote item itself.

**The resolved cost basis.** A promote-specific value arrives as `resolved_fields.cost_basis_override`, from an API
client only: the merge dialogs send `description` and `tags` (see
[Request shape](../split_promote.md#promote-request-shape)).

- The promote stage applies it to the positive-quantity transfer leg and clears it from the sender.
- Without that key, the receiver keeps the cost basis it already has.
- A cash pair (`CASH_TRANSFER`, `FX_CONVERSION`) has no leg that takes one: a non-null value refuses the promote with
  `costBasisNotAllowed` (`_resolved_cost_issues()`); a `null` passes.

**The sender ends without one.** Before it applies `resolved_fields`, `apply_promotes()` clears
`cost_basis_override` and `cost_basis_currency` on a side whose new type takes none (`cost_basis_allowed()`), such as
an `ADJUSTMENT` taking units out that an earlier version left with a cost.

**The receiving side is checked** by `validate_cost_basis()` like any other row:

- a new row is checked as a create, unless it is in Auto: `costBasisRequired` on operation `create`, with its index;
- a saved row also present in `updates[]` is checked as that update, unless it is in Auto. The promote changes its
  type, so even an update of its notes alone is checked;
- any other saved row without a cost basis gets `costBasisRequired` on operation `promote`, with the promote's index
  and `ref_id` set to that row (`_check_promoted_saved_cost_basis()`).
