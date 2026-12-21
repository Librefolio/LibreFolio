# 🔁 Changing or Removing a Provider

Changing a parametric provider's parameters, leaving it, or removing any provider deletes the events the assignment
generated. This page covers the three operations: the change, the removal, and the dry run the asset form asks first.
Part of [Asset Events](index.md).

```mermaid
flowchart LR
    F[Asset form saveEdit] -->|advice| I[POST /assets/provider/impact]
    F -->|change| A[POST /assets/provider]
    F -->|No Provider| R[DELETE /assets/provider]
    A --> G[split_guard]
    R --> G
    G -->|costless split| X[409, nothing written]
```

## 🔁 Parametric Provider Change {: #parametric-provider-change }

`POST /api/v1/assets/provider` (`assign_providers_bulk()` in `api/v1/assets/providers.py`, `bulk_assign_providers()`
in `assets/provider_management.py`) saves its items in order and commits once, after the last.

**What it wipes.** An item can wipe the asset's market data when the asset already has an assignment and the item
gives a parametric provider (`FAProviderKind.PARAMETRIC_GENERATION`: today only Scheduled Investment) new
`provider_params`, or moves the asset away from one.

- It deletes every price of the asset, manual ones included.
- It deletes every event of the assignment (`provider_assignment_id` its id), after unlinking their transactions
  (`asset_event_id = NULL`).
- It drops the cache entries of the old parameters.
- Manual events (`provider_assignment_id IS NULL`) survive, and new parameters of an online provider wipe nothing.

`_wipe_reason()` decides, one answer for the write loop and for the check below: `"params changed"`,
`"provider changed"`, or `""` for no wipe. The dry run [`POST /assets/provider/impact`](#provider-change-impact)
counts what such an item would delete before it is sent.

### ✂️ The split guard

Among those events can be a `SPLIT`. The plan editor's events table (`ScheduleEventsTable.svelte`) offers only Interest,
Price Adjustment and Maturity Settlement events. But the schema (`FAScheduledInvestmentSchedule.asset_events`) accepts a
`SPLIT`, so a plan's split comes through the API, and the sync stores it under the assignment.

- Its linked incoming `ADJUSTMENT`s (quantity above 0) without a `cost_basis_override` (a cost of 0 is a cost) would
  be acquisitions of unknown cost once the wipe deletes it.
- That rule is enforced here and in the retype of a split, not in the [currency change](currency_change.md#market-data-wipe),
  which keeps the splits.
- Before the request's first write, `_reject_wipes_of_costless_split_adjustments()` follows the items in order, as
  the write loop does. An asset named twice is compared with its previous item.
- For each item that would wipe, it reads the events of that assignment and passes them to
  `split_guard.splits_with_costless_adjustments()`. Manual events are not read: they survive the wipe.

When a `SPLIT` among them has such adjustments, the whole request is refused and nothing of it is written, the items
before the refused one included. The route answers HTTP 409 with `detail = {error_code, message, params}`:

- `error_code`: `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST`;
- `params.asset_id` and `params.item_index`: the refused item's asset and its position in the request, from 0;
- `params.splits`: one `{event_id, date, transaction_ids, hidden_transactions_count}` per such split, ordered by
  date, then id. `transaction_ids` lists, sorted, only the adjustments the caller can see (a `BrokerUserAccess` row
  for the transaction's broker), and `hidden_transactions_count` counts the others;
- the route passes `current_user_id=_current_user.id`; the service called without `current_user_id` names none and
  counts them all;
- `message`: the English text, which starts with the code and gives only the totals, how many splits and how many
  adjustments.

Any other error of the endpoint keeps its answer, a 500 with a string `detail`.

### 🖥️ In the asset form {: #parametric-change-in-the-form }

In the asset form (`AssetModal.svelte`, in `frontend/src/lib/features/assets/`), `saveEdit()` saves through
`updateAsset()` (`assetModalSave.ts`), which first PATCHes the asset's fields (step 1), then assigns the provider
(step 2).

- **A step-2 refusal with this code** is shown inline, in the form's error banner (`formError`, `data-form-error`).
- **The sentence** is one sentence in the interface language, built by `wipeRefusalMessage()`
  (`currencyChangeErrors.ts`): the first split's date, its adjustments without a cost, the hidden ones among them, and
  how many more splits have some.
- **The codes it maps**: `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST` to
  `assets.modal.planSplitAdjustmentsWithoutCost`, `PROVIDER_REMOVAL_CONFLICT` to `assets.modal.providerRemovalConflict`.
  It maps no code of the currency change, which never refuses.
- **Then it stops**: no toast, no automatic sync, the form stays open, and the next save asks its confirmation again.
- **What step 1 saved stays saved**: only the provider and its parameters are unchanged, as the sentence says.
- **The `catch` sits in `writeProvider()`** (`assetModalSave.ts`), so the sentence is the same on every way in: after the
  [impact confirmation](#provider-change-impact) (new parameters or another provider) and on the plain save, where
  `doSave()` would read the 409 as a duplicate name. Any other error keeps its handling.

Tests: `backend/test_scripts/test_services/test_provider_wipe_split_guard.py`
(`./dev.py test services provider-wipe-split-guard`); in the frontend, `currencyChangeErrors.test.ts` and
`AssetModal.providerLifecycle.test.ts`, in the same folder.

## 🗑️ Provider Removal {: #provider-removal }

`DELETE /api/v1/assets/provider?asset_ids=…` (`remove_providers_bulk()` in `api/v1/assets/providers.py`,
`bulk_remove_providers()` in `assets/provider_management.py`) is what the asset form's **No Provider** calls. It
deletes the assignments of the listed assets in one `DELETE`, then commits.

- `asset_events.provider_assignment_id` is `ON DELETE CASCADE` (`db/models/market_data.py`), so the events each assignment
  generated go with it, whatever their type: a market provider's dividends and splits, a Scheduled Investment plan's
  coupons (`INTEREST` events).
- Manual events (`provider_assignment_id IS NULL`) stay, with their links. So do the prices: the removal never
  touches `prices`, unlike a [parametric change](#parametric-provider-change).

**It unlinks first.** `transactions.asset_event_id` is `ON DELETE RESTRICT`, so the removal does what a change of
provider does.

- In the same transaction as the `DELETE`, `bulk_remove_providers()` sets `transactions.asset_event_id` to `NULL` for
  every transaction linked to an event of the removed assignments (`_unlink_transactions_of()`, one `UPDATE`),
  whoever owns the broker. Only then does it delete the assignments.
- The transactions are kept; only the link is lost.
- Every asset of the request is answered a success, one without an assignment included.

### ✂️ The same split guard {: #removal-split-guard }

The one refusal is the parametric change's, here for the removal too.

- Before the request's only write, `_reject_removals_of_costless_splits()` follows `asset_ids` in order. An asset
  named twice is read once, at its first position; an asset without an assignment is skipped.
- It reads the events of the asset's assignment (`_assignment_event_rows()`) and passes them to
  `split_guard.splits_with_costless_adjustments()`, as the [parametric change](#parametric-provider-change) does.
- With the generated `SPLIT` gone, its linked incoming adjustments without a purchase cost would be acquisitions of
  unknown cost. So when such a split exists the whole request is refused and nothing of it is removed, the assets
  before the refused one included.

The route answers the same HTTP 409 as the [parametric change](#the-split-guard), with two differences:

- `error_code` is `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST`, the code of the change, not a code of its own;
- `params.item_index` is the refused asset's first position in `asset_ids`, from 0.

**A link made meanwhile.** The check, the unlinking and the `DELETE` are separate statements. A transaction linked to
one of those events after the service read their ids can still make the `DELETE` fail.

- `bulk_remove_providers()` then rolls the session back, logs a server-side warning and raises
  `PROVIDER_REMOVAL_CONFLICT`.
- The route answers it HTTP 409, with empty `params` and a `message` without SQL: nothing was removed.
- Any other error of the service keeps its answer, a 500 with a string `detail`.

### 🖥️ In the asset form {: #removal-in-the-form }

In the asset form (`AssetModal.svelte`, in `frontend/src/lib/features/assets/`), `writeProvider()` (`assetModalSave.ts`)
removes the provider in step 2, when the form says **No Provider**, once step 1 has PATCHed the asset's fields.

- Before step 1 it asks the [dry run](#provider-change-impact) what the removal deletes and, when something goes,
  shows one confirmation.
- Removal and assignment share one `catch`: a refusal with either code becomes one sentence in the form's error
  banner, built by `wipeRefusalMessage()` ([In the asset form](#parametric-change-in-the-form)).
- For `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST`, read from `params.splits` as for a change, the sentence says the
  provider was not changed *or removed*.
- `assets.modal.providerRemovalConflict` takes no values and names nothing: the provider was not removed, some data
  still refers to the events it generated; reload the page and try again.

**Then the save stops there.** `pendingSaveAssetId` is reset and the banner scrolled into view. No toast is shown, and
the form stays open on the draft, still set to **No Provider**, so the save can be tried again. What step 1 saved stays
saved, and any other error is thrown on and keeps its handling (`trySave()`).

Tests: `backend/test_scripts/test_services/test_provider_removal_link_guard.py`
(`./dev.py test services provider-removal-link-guard`); in the frontend, `currencyChangeErrors.test.ts` and
`AssetModal.providerLifecycle.test.ts`, in the same folder.

## 🔎 Provider Change Impact (Dry Run) {: #provider-change-impact }

`POST /api/v1/assets/provider/impact` (`provider_change_impact()` in `api/v1/assets/providers.py`,
`AssetSourceManager.provider_change_impact()` in `assets/provider_management.py`) tells, before anything is done,
what the [change](#parametric-provider-change) or the [removal](#provider-removal) would delete.

- It writes nothing and needs a signed-in user: the caller's view decides which transactions are named, as in the
  refusals.
- The body is `FAProviderImpactRequest` (`schemas/provider.py`): `assignments`, the items `POST /assets/provider`
  takes (`FAProviderAssignmentItem`), and `removals`, the asset ids `DELETE /assets/provider` takes. Both default to
  an empty list, and unknown keys are a 422.
- The answer holds one `FAProviderImpactResult` per assignment, then one per removal, in the order of the request:

| Field | Meaning |
|-------|---------|
| `asset_id`, `action` | The asset, and `assign` or `remove` |
| `reason` | `none`: nothing is lost (a change between market providers, the same provider and parameters, an asset without an assignment). `params_changed`: a parametric provider with new parameters. `provider_changed`: the asset leaves a parametric provider. `provider_removed`: a removal of an existing assignment |
| `prices_deleted` | Every price of the asset for `params_changed` and `provider_changed` (manual ones included); always 0 for a removal, which keeps the prices |
| `events_deleted` | The events the stored assignment generated; manual events are not counted |
| `transactions_unlinked` | The transactions linked to those events, in total: the ones on brokers the caller cannot see are counted too, and none is ever named |
| `blocking_splits` | The `SPLIT`s among those events with linked incoming adjustments without a purchase cost, as the refusals name them, each with its `date`, `transaction_ids` and `hidden_transactions_count`. Not empty: the real operation is refused |

**The same rule as the operations.** `_wipe_reason()` decides `reason` for an assignment, as it decides the write
loop's wipe, and a removal measures the events of the assignment it would delete.

- `reason` follows the items in order, as the write does: an asset named twice is compared with its previous item.
- The counts are always read from what is stored now.
- A removal of an asset without an assignment answers `none` with zeros.

**Parity rule.** The dry run's numbers are what the operation then does.

- The prices, events and transactions it counts are the ones the real change or removal deletes and unlinks, and a
  non-empty `blocking_splits` is the 409 the real call answers.
- A new way for either operation to delete or unlink something must change both together.
- `test_parity_the_dry_runs_numbers_are_what_the_operation_then_does` and
  `test_parity_a_blocking_split_is_the_refusal_the_operation_answers` in
  `backend/test_scripts/test_services/test_provider_change_impact.py` pin it
  (`./dev.py test services provider-change-impact`).

### 🖥️ The confirmation in the asset form {: #impact-in-the-form }

The asset form (`AssetModal.svelte`) is the only client. Its save (`updateAsset()`, `assetModalSave.ts`) asks it
through `loadProviderImpact()` of `providerImpact.ts`, for an existing asset that had a provider when the modal opened, in two cases: the user chose
**No Provider** (one removal), or kept a provider whose code or parameters changed (one assignment).

**`loadProviderImpact()` is advice, never a gate.** It returns nothing, and the save goes on without a dialog, when:

- the request fails (a warning in the console);
- `reason` is `none`, or every count is 0;
- `blocking_splits` is not empty: the real call is then made and refused, and the refusal is shown inline as above.

**Otherwise `saveEdit()` opens one `ConfirmModal`** that states the server's counts: the prices and the provider
events that go (`impactValues()`), and how many transactions lose their link (they are kept).

- The `reason` picks the dialog (`IMPACT_DIALOG`): `params_changed` the regenerate dialog, `provider_changed` the
  switch one, `provider_removed` the removal one.
- Each has its own `data-testid`: `asset-scheduled-regen-confirm`, `asset-parametric-switch-confirm`,
  `asset-provider-remove-confirm`.
- Confirming re-enters `saveEdit()` with `pendingSaveAssetId` set, which skips the question; cancelling resets it and
  saves nothing.
- The keys live under `assets.modal.providerImpact.*`.

!!! example "A plan's rate changed"

    A Scheduled Investment asset has 120 generated prices and 8 coupons, 2 of them linked to transactions. The user
    changes the rate and saves: the dry run answers `params_changed`, 120 prices, 8 events, 2 transactions. The
    regenerate dialog shows those counts; on confirm the plan is saved and the next sync regenerates the series.

Tests: `backend/test_scripts/test_services/test_provider_change_impact.py`; in the frontend, `providerImpact.test.ts`
and `AssetModal.providerLifecycle.test.ts`, in the same folder.
