# 🔗 Charge Actions in the Workspace

What the workspace does when the user edits, clones, deletes, opens or links a parent and its charges. The model these
actions work on — ownership, `unlinkCharge`, the grid — is in [Linked Charges in the Workspace](charges.md).

---

## 🚚 An All-New Group Moves Together {: #group-sync }

A group is a parent and the charges still linked under it (`newGroupOf`, `bulk/bulkCharges.ts`: neither «unlink» nor a
saved «del»). While every row of it is a create, its broker and asset are shared, both ways: `handleFormPushed` reads the
edited row's broker and asset as shown (`followedFields`) before the patch, and after `applyChargePayload`
`syncNewGroup` writes the one that changed on every row of the group.

- **Only a changed field moves**, so a group already divergent stays flagged until one of its rows is rewritten. The
  date never moves: a create that follows its parent takes it one way.
- **The asset** moves only when it is not empty and the parent's type takes one (not a Deposit or a Withdrawal), and only
  onto rows whose type takes one. An asset cleared by hand on a type that takes one does not move.
- **Exception**: a parent turned into a type with no asset (a Buy that becomes a Deposit), after having one, drops it
  with its charges, which become `null` too, the ones that stopped following it included.
- **The event link** goes with the asset: a row the sync takes off its asset, for another one or for none, loses
  `asset_event_id`. A first asset keeps it. The Form follows the same rule (`eventAfterAssetChange`,
  `lib/features/transactions/assetEventLink.ts`).
- **Import todos.** A row the sync writes loses the import todos its new values answer (`remainingTodos`), as the row of
  the Form does; a todo on another field stays. An imported group whose rows came without an asset is unblocked by the
  asset set on any one of them.
- **A follower applied in its own Form** loses `followsParent` before the patch, so `syncFollowers` (which shows a
  follower's broker, asset and date in the grid) keeps the values that Form gives it.
- The Form of a row of such a group gets `groupSync`: a line under the broker says the group moves together.

**A group holding a saved row does not move**: a saved row cannot. Its Form asks before a change that would break such
a link (`changeContext`), so after «Confirm» only new rows are left and they follow. The same window asks:

- before a new charge leaves its saved parent;
- before a new charge of a new parent changes broker or asset while saved charges sit beside it. `newParentOf` hands
  them on `_newParent.savedSiblings`; «Confirm» sends `_sibling_unlink` and `handleFormPushed` unlinks them
  (`unlinkSiblings`, after `applyChargePayload`, before `syncNewGroup`), so the group is all new again and follows.

The batch's `chargeBrokerMismatch` / `chargeAssetMismatch` stay the guard for what reaches it another way.

---

## 📑 «Clone» Carries the Structure {: #clone }

A copy keeps its original's date.

- **A parent** brings a copy of each charge still linked under it (`cloneChargesUnder`: neither «del» nor «unlink»),
  owned by the parent's copy, whose group opens. Each charge copy holds the values it was born with (`clonedFields`).
  While its values still equal them, broker and asset aside (`isUntouchedClone`), it leaves with the parent's copy
  (`withoutRows`). `clonedFields` goes with the link (`unlinkCharge`, `linkInBulk`, «unlink» in the parent's Form) and
  is never sent.
- **From the pages** (the `clone` intent): a cloned parent with `charges_count` reads its charges first
  (`GET ?parent_ids`, in batches), then `wireClonedRows` builds the rows. A charge selected with its parent sits under
  the parent's copy; a charge cloned alone is a free copy; the charges read become copies under their parent's copy. A
  failed read copies the parents alone (`tx.bulk.clone.charges-read-failed`, a warning).
- **«Clone row» in the workspace**, offered on a charge under its parent too: a saved parent whose charges are not all
  read is read first. A charge's copy is free, under its parent or not: by design no copy is linked to the parent, and
  the parent is not cloned.

---

## 🗑️ Delete a Parent, Keep Its Charges {: #delete-parent-keep-charges }

One panel, `TxChargesActionModal` («Keep the charges» / «Delete all» / «Cancel»), asks on the Transactions page, on a
broker's Transactions tab and inside the workspace.

### 📄 From the pages

The two pages share one flow, `createChargesDeleteFlow` in `lib/features/transactions/chargesDeleteFlow.svelte.ts`,
each with its own panel bound to the flow's `panel`, `counts`, `choose` and `cancel`:

- `start(rows)` opens the workspace at once when no row has `charges_count > 0`. Otherwise it reads the parents'
  charges (`GET /transactions?parent_ids=…`) and adds them to the store (`txStoreAddExtras`), so the workspace resolves
  them even when the list does not show them. `deletePlan` (`chargeLinkRules.ts`) keeps the parents whose charges are
  not all selected: with none, the workspace opens on the selection, otherwise the panel opens. A failed read calls
  `onReadFailed` (the page's error toast) and opens nothing.
- `choose(choice)` closes the panel and opens the workspace on `deleteIntent(ids, plan, choice)`. «Delete all» adds the
  plan's other charges to `txIds`, «Keep» lists them in `unlinkIds`, and both name them in `chargeIds`. A charge the
  user selected stays in `txIds` only and is deleted as asked.
- `cancel()` closes the panel; nothing opens.

`buildInitialOps` reads the intent. A charge of `unlinkIds` not marked for deletion is a row with `parentUnlink`,
indented under its parent «del» with the state `unlink`. A charge of `chargeIds` that is unlinked or marked for deletion
also carries `byParentChoice`. An intent without `chargeIds` takes `unlinkIds` as the parent's choice.

### 🧰 Inside the workspace

«Delete» on a row and «Delete selected» go through one plan, `planBulkDelete` in `bulk/bulkCharges.ts`, decided on the
state before anything changes:

- a saved row flips («del» or restored), and a new row leaves;
- a parent going «del» that still has linked charges (`linkedChargesOf`, new ones included) waits for the panel. One
  panel asks for every such parent, its counts from the plan;
- a parent whose charges are still being read is waited for; a reset, «Reset all» or closing the workspace cancels the
  wait;
- a parent whose read failed is skipped, and a warning toast (`transactions.bulk.deleteSkippedUnread`) says how many.

`applyDeleteChoice` then applies the plan and the choice:

| Choice | Effect |
|---|---|
| «Keep» | each charge goes through `unlinkCharge`: one saved under this parent gets `parentUnlink`, one linked only here loses its local link; new charges become rows of their own, with the broker, asset and date they followed |
| «Delete all» | saved charges are «del», new ones leave |
| «Cancel» or Esc | nothing changes; the selection stays |

Every mark the choice sets carries `byParentChoice`, as do the pages' «Keep» and «Delete all» (`chargeIds`). «Restore»
on the parent (or a row reset) takes back only those marks, so a charge unlinked or deleted by hand stays as it is. A
charge restored under a parent still «del» is unlinked, never linked to it.

**One delete request per row.** `requestDelete` holds the rows of the requests still waiting for a read in
`deleteHeld`, by `tempId`. A new request leaves those rows out and goes on with the others; when all of its rows are
held it changes nothing, since the earlier request decides. Each request releases its own rows in a `finally`, so a
wait cut by a reset, «Reset all» or closing frees them too. The plan itself is `planAndAskDelete`.

---

## 🔍 «Open» in the Workspace {: #open }

The Form's «Open» (on a charge in the parent's section, or on the parent in «Linked to») calls
`handleFormOpenTransaction(id)`:

1. The row with that `txId` is looked up on screen (`findSavedRow`: its own, or the visible half of its pair). An
   absent row is read from the store, else from the server (`GET /transactions?ids=…`, then `txStoreAddExtras`), and
   joins as the picker adds rows: `addSavedRows`, shared with `handlePickerAdd`, which collapses the pairs, adopts the
   charges, opens the group of a charge brought in and reads the charges of a saved parent.
2. The rows added are navigation, not a change: `joinBaseline` adds them, adopted, to `baselineOps` and recomputes
   `initialOpsKey`, so a workspace nobody edited still closes without asking.
3. A target under a closed group opens it (`openGroup`), so the row is on screen when the Form closes. The Form then
   moves by the double-click's entry, `handleEditRowClick`: a row «del» asks «restore and edit» first. The row the user
   came from is passed as `highlightTxId` (`formHighlightTxId`, carried across that question).

A failed read gives the `tx.form.open.failed` toast; a late answer (the workspace or the Form closed, or the Form moved
to another row) does nothing. The Form is open only while the workspace is (`open && formOpen`).

On a new row, which has no id, the Form calls `handleFormOpenRow(tempId)`: the row is in the workspace already, so
nothing is read or added; a closed group opens, and the row the user came from is highlighted by its id, or by its key
(`formHighlightKey`) when it is new too. `newParentOf` hands the Form of a charge its parent when that is a new row
(`_newParent`); a saved parent travels as `parent_transaction_id` (`effectiveParentId`).

---

## 🔗 «Link» in the Workspace {: #link }

The toolbar's «Link» (`tx-bulk-link-charges` in `TxBulkToolbar`) joins one parent and its charges among the selected
rows, new ones included. `bulkLinkSelection` (`bulk/bulkCharges.ts`) applies the page's rules, `linkSelection` of
`chargeLinkRules.ts`, to mirror rows built from the operations:

- each mirror takes the operation's broker, asset, type and date. A create gets a synthetic id, positive and far above
  any saved one: `linkSelection` reads a parent only when its id is above 0;
- its parent is its owner in the workspace (`chargeOf`), else `parentLinkId`, else the saved one; none after
  `parentUnlink`, so a charge unlinked here is free to link;
- a pair is read from the saved row's `related_transaction_id` (a new pair has no saved partner).

**Reasons, in order.** Every `hidden` outcome of `linkSelection` wins; then a selected row marked for deletion turns
«Link» off with the reason `deleted` (restore the row first); then the page's reasons. A disabled «Link» follows the
selection bar's pattern: `aria-disabled`, the reason in a `Tooltip` reachable by tap and keyboard, `data-reason`.

**Confirmation.** The same `TxChargesActionModal`, in `link` mode. `confirmLinkPanel` applies `linkInBulk`, which sets
each charge's `chargeOf` to the parent and drops `parentUnlink`, `parentLinkId`, `byParentChoice` and `clonedFields`
(keeping `followsParent` as it is), then opens the group and empties the selection. The save needs nothing else:
`chargeParentFields` already turns `chargeOf` into `parent_ref` (a new parent) or `parent_transaction_id` (a saved one).

A row of the workspace picked in a parent's Form («Link an existing charge…», candidates from `bulkChargeCandidates`)
comes back through `applyChargeDrafts`, which gives it the same operation.

---

## 🏷️ Naming a Row: `txRowRef`

One helper in `chargeLinkRules.ts` names a row in the texts of the charges: `#123` for a saved row, `row N`
(`transactions.bulk.rowRef`, no `#`, which in the workspace's banners already means a row) for a new one with a label,
«new» without one. It builds:

- the disabled reasons of «Link» on the page and in the workspace (`bulkRowRef`, from `visualRowLabels`, which do not
  depend on the grid's filters);
- the panel's title and the reference badge of each row of its group trees (`parentRefs` / `chargeRefs`, which the
  workspace passes for both of its panels, and `linkedRefs` for «Link»);
- the names the workspace hands the Form for its windows (`_rowRef`, `ChargeDraft.ref`,
  [Linked Charges](../../../backend/transactions/linked_charges/group.md#group-data)).
