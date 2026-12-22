# 💸 Linked Charges in the Form {: #linked-charges }

A FEE or a TAX can point at the transaction it belongs to. The backend side is in
[Transaction Service, «Linked Charges»](../../../../backend/transactions/service/charges.md#linked-charges); the whole
subsystem, with the reasons behind each window, is in
[Linked Charges](../../../../backend/transactions/linked_charges/index.md).

Two windows guard a link, both described on
[The Form's Windows](../../../../backend/transactions/linked_charges/windows.md#windows):

- «This link cannot stay» (`tx-form-role-break`);
- «Unlink a saved transaction?» (`tx-form-unlink-saved`).

---

## 🧩 The model

`form/txCharges.ts` is pure:

- a `ChargeDraft` per row, with a state `linked`, `unlink` or `delete`;
- the rows from the API (`GET /transactions?parent_ids=…`, only the rows whose `parent_transaction_id` is the parent),
  and the new rows;
- the total (`tradeTotalWithCharges` of `form/txTradeAmount.ts`: exact, per currency, never across currencies) and the
  rows without an amount.

What is sent is not the model's job: the bulk workspace turns the drafts into its rows
(`bulk/bulkChargeDrafts.ts`) and builds the payload from them (`bulk/bulkPayloads.ts`).

## ✏️ Where it can be edited

In the app the form never saves by itself: the page opens it read-only, and an edit goes through the bulk workspace,
where the form hands its rows back.

- The section is read-only unless the host passes `allowChargeEdits`. The bulk workspace turns it on, since it saves
  the charges.
- With it, the section adds, changes, unlinks and deletes rows. «Apply» hands every draft over as `_charges`; a charge's
  own form hands `_parent_unlink`.

---

## 🔗 Linking what already exists

Also behind `allowChargeEdits`. Both pickers reuse `bulk/TransactionPickerModal.svelte` with the rows the form fetched
(`rows`, plus `title`, `filterLabel`, `addLabel`, `maxSelect` and a `zIndex` above the form). A failed fetch shows a
toast and opens no picker.

### ➕ Link an existing charge

«Link an existing charge…», in the parent's section, offers the FEE and TAX rows that:

- belong to the same broker and have no parent (`GET /transactions?without_parent=true&broker_id=…`);
- are on the parent's asset (`null` with `null`);
- are not already in the section.

Each picked row becomes a `ChargeDraft` with `linkNew` (`chargeFromPicked`), and the batch always sends its link.
Unlinking or trashing a picked row only takes it back out of the section: it was never linked, and the picker offers it
again.

**Inside the bulk workspace** the host's prop `bulkCandidates('charges', probe)` adds the workspace's own rows. They are
read on its state by the selection's «Link» rule (`bulkChargeCandidates` in `bulk/bulkCharges.ts`); the probe is the
form's broker, asset and type.

- A row in both sources is the workspace's; `exclude` drops the saved rows the workspace marked «del» or linked
  elsewhere.
- A new row carries a negative id, its key `_bulkKey` (`op-<tempId>`) and its name `_rowRef`, which the picker's ID cell
  shows.
- `chargeFromPicked` turns it into the draft of that very row, which `applyChargeDrafts` links as `linkInBulk` does.

### 🔗 Link to a transaction

«Link to a transaction…», in the form of a FEE or TAX with no parent, offers the rows of the same broker whose type has
`charge_role` `parent`, on the charge's asset and not paired. One row; it shows as pending, with «Undo», and «Apply»
hands `_parent_link`.

**Inside the bulk workspace** `bulkCandidates('parent', probe)` adds the workspace's rows the same way
(`bulkParentCandidates`; the probe is the charge as the form shows it, free of its own links). A new parent carries
`_bulkKey`, `_rowRef` and its group as the workspace hands it (`_bulkHanded`, the shape of `_newParent`). Once picked:

- the section names it by its row (`data-parent-key`), and its group needs no read;
- «Apply» hands `_parent_link_key`;
- the form treats it as the charge's new parent (`linkedNewParent`): the windows of
  [a change of type](#role-break) and of [a group that cannot follow](#group-cannot-follow) draw its group, and
  `brokenSavedLinks` does not see it as saved.

The workspace links it as «Link» does, and the group then follows the charge's broker and asset (`syncNewGroup`).

### 🧲 A group that moves together

- `groupSync`: the workspace sets it on the form of a row of an all-new group (`newGroupOf`), whose broker and asset move
  together.
- `TxFormSingleSection` then shows a line under the broker (`tx-form-group-sync-hint`), never in a read-only form.
- A new charge that picks a new parent with no saved charge beside it is an all-new group too: the line shows from the
  pick on (`pickedGroupSync`).

---

## ↗️ Open the other transaction

«Open» (`onOpenTransaction`): the host shows the other transaction in the same modal, in the same mode. It passes
`highlightTxId`, so the charge the user came from is highlighted in its parent's section.

- With unsaved changes the discard confirmation comes first.
- In the bulk workspace it also offers «Apply and go» (`tx-form-apply-and-open`, `applyAndOpen`): the row goes to the
  workspace as «Apply» takes it, then the other row opens. A form that cannot apply stays open with its cells marked.
- The transactions page and the portfolio views wire it in read-only. The bulk workspace wires it too, and brings the
  target into the batch as a row
  ([«Open» in the workspace](../../../state/transaction-draft/workspace-intent.md#workspace-intent)).

## 🆕 New rows of the bulk workspace

They have no id, so the form reaches them by key (`op-<tempId>`):

- A charge under a new parent is handed that parent (`_newParent`: key, row reference, values). «Linked to» shows it
  without a read, with no «Link to a transaction…».
- In the parent's section a row the workspace holds (`op-`) has «Open» and «Unlink»; one typed in this opening (`new-`)
  has only the bin. An `op-` row picked in this opening is only taken back out (`pickedKeys`).
- «Open» on them is `onOpenRow(tempId)`, behind the same discard confirmation, with `highlightKey` for a row that has no
  id.

---

## 🔀 A change of broker or asset that breaks a saved link {: #unlink-saved }

A change of broker or asset can break a link not saved yet with a saved transaction: the saved charges picked or handed
under a new parent, or the saved parent of a new charge (`brokenSavedLinks`). It goes through `changeContext`:

- `ConfirmModal` `tx-form-unlink-saved` draws the group with them marked (`tx-group-row` with `data-affected`).
- «Unlink» (`roleBreak.unlink`) unlinks them as the row's «Unlink» does, and applies the change.
- «Cancel» writes nothing and redraws the selects (`revertSeq`: they keep a value of their own).

## ✂️ A change of type that ends the role {: #role-break }

On a new row of the workspace (`mode: 'create'`), `setType` first asks `roleBreak` (`txCharges.ts`). Two changes end
the role:

- a charge with a parent becomes a type with another `chargeRole`;
- a parent with linked charges becomes a type that cannot have them (pair types included).

Then `ConfirmModal` `tx-form-role-break` draws the group with the other end marked, and the «Unlink a saved
transaction?» window never opens for the same change.

- Its header carries `data-case` `charge` | `parent`.
- Each marked row is a `tx-group-row` with `data-affected`: `data-tx-id` for a saved row, `data-row-ref` (its name) and
  `data-row-key` (its key) for a new one.

The answers:

- **«Unlink»**: a charge sets `parentUnlinked` (or drops its pick); a parent puts its linked drafts in state `unlink`.
- **«Delete…»** (`extraAction`, `tx-form-role-break-delete`) shows only when the other end is all new.
- A charge under a new parent of which it is the last (`_newParent.otherCharges === 0`) adds `_parent_delete`. A
  parent's `op-` drafts go `delete`; its `new-` ones leave the list.

What the payload carries:

- `linkChoices()` puts `_parent_unlink`, `_parent_delete` and, after the parent's window, `_charges` on every payload,
  the `_dual` one included, even when the new type hides the sections.
- The workspace unlinks the charge, then removes the parent. A new charge set free keeps the parent's broker, asset and
  date of before that «Apply» (`parentBefore`).
- With no workspace row edited («+ Add row»), those values come from the form: `_parent_before` holds the row's broker,
  asset and date when «Unlink» freed the charges, before the new type could drop the asset.

## 🧷 A new charge in a group that cannot follow it {: #group-cannot-follow }

`changeContext` asks two more questions before the «Unlink a saved transaction?» one. Both apply only to a new charge
still linked under a new parent of the workspace (`linkedNewParent()`).

### 🚫 An asset under a parent that has none

An asset given to the charge while the parent's type has none (a Deposit, a Withdrawal) opens «This link cannot stay».
Its header carries `data-reason="no-asset"` (`type` for a change of type), with the message `roleBreak.noAssetMessage`.

- The same three answers: «Unlink» sets `parentUnlinked`, «Delete…» (last charge only) adds `_parent_delete`, and in
  both cases the asset applies. «Cancel» redraws the select.
- `pendingRoleBreak` carries the change waiting (`apply`), not a type.

### 👥 Saved charges beside it

A broker or asset changed while saved charges sit beside it under that parent (`_newParent.savedSiblings`) opens
«Unlink a saved transaction?» with them marked in the group.

- Its header carries `data-shape="sibling"`; «After» says they leave the group and the rest follows.
- «Unlink» keeps this charge's link, applies the change and adds their ids to `_sibling_unlink`.
- The workspace unlinks them; then the group, all new, moves together.

---

## 🪟 What the two windows draw

Both are a `ConfirmModal` with the same blocks: «The change» (`TxChangeBlock` as `lead`), the sentence, «The group»
(`TxGroupTree`), «After» with one line per button, and the reason «Delete…» is missing or the way out.

To draw the group the form needs more than its row:

- The workspace hands the row's name (`_rowRef`, only a real one), the new parent's other charges
  (`_newParent.charges`), its drafts' names (`ChargeDraft.ref`) and its say on a saved parent's group
  (`bulkSavedGroup`).
- The form reads a saved parent's charges itself (`parent_ids`), only when `groupReads`: the workspace's form of a new
  row.

The blocks, the test ids, the footer rule and the reasons are in
[Linked Charges, «What a window shows»](../../../../backend/transactions/linked_charges/windows.md#window-anatomy).

## 🧮 Unsaved changes

The unsaved-changes baseline (`baselineKey()`) includes the charges. A charge row without an amount is a local error
that blocks «Apply».

---

## 🔗 Related

- 📝 **[Transaction Form](../transaction-form.md)** — the modal and its fields
- 💸 **[Linked Charges](../../../../backend/transactions/linked_charges/index.md)** — the whole subsystem
- 🗂️ **[Staging: Linked Charges](../../../state/transaction-draft/charges.md)** — how the workspace holds them
