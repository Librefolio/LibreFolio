# 🧾 Linked Charges in the Workspace

A charge (a `FEE` or a `TAX`) brought into the workspace is a `PendingOp` of its own, owned by its parent through
`chargeOf`, the parent's `tempId`. It never uses `pairedWith`, so the pairs' code is untouched. The pure half lives in
`bulk/bulkCharges.ts`. What the user does with charges — group sync, clone, delete, open, link — is in
[Charge Actions in the Workspace](charge-actions.md); the backend's rules are in
[Linked Charges](../../../backend/transactions/linked_charges/index.md).

---

## 🧩 The Model

- **Ownership.** `adoptCharges` gives a present parent its saved charges, from their `parent_transaction_id`. It runs
  after every `collapsePairedOps`: an intent, a reset, the picker. A reset that regenerates the parent's `tempId`
  remaps its charges (`remapChargeOf`), so `chargeOf` never names a missing operation.
- **The link that changes lives on the charge.** `parentUnlink` sends `parent_transaction_id: 0`; `parentLinkId` names
  a saved parent absent from the workspace.
- **Followers.** A new charge typed in its parent's Form carries `followsParent`: at batch time it takes the parent's
  broker, asset and date.
- **The payload.** `chargeParentFields` gives `parent_ref` (the parent's `tempId`, sent as its create's `ref`) or
  `parent_transaction_id`, merged in `collectCreate` / `collectUpdate`. The three places that build a payload — the
  nested Form's context, «Validate now» and «Save all» — see the same thing.
- **The parent's Form.** It receives its charges as drafts (`chargeDraftsFor`, as `_charges`, with
  `allowChargeEdits`). Its answer goes back onto the operations (`applyChargeDrafts`), one way: nothing typed is lost.

### ↩️ Undoing a link: one rule {: #unlink-charge }

Every path that unlinks a charge goes through `unlinkCharge` (`bulkCharges.ts`): a reset or **Undo split** that makes
its parent a leg again, a restore under a parent still «del», «unlink» in its own Form or its parent's, «Keep» on a
parent's delete, an intent's `unlinkIds`, a charge read under a parent already «del».

Undoing a link brings the charge back to what it was before that link:

| The charge | After `unlinkCharge` |
|---|---|
| Its saved parent is its owner | keeps the owner, gets `parentUnlink` |
| Has a saved parent but another owner (unlinked from it, then linked here) | gets `parentUnlink`, goes back under its saved parent if the workspace holds it |
| Linked only here (no saved parent, or a new charge) | the local link is dropped: back as saved, no «unlink» badge, nothing sent about a parent |

---

## 📖 Reading the Charges on Entry

A saved parent whose `charges_count` is higher than the charges the workspace holds has them read
(`GET /transactions?parent_ids=…`, batched) when it enters: with the intent, from the picker or a suggestion, and after
a row reset or «Reset all».

```mermaid
flowchart LR
    E[Saved parent enters] --> M{charges_count above<br/>the charges held?}
    M -- no --> D[Done]
    M -- yes --> R[Read parent_ids]
    R -- answer, same generation --> A[Add as loadedWithParent edits,<br/>adopt; into baselineOps too]
    R -- stale generation --> X[Dropped]
    R -- failure --> F[Error toast;<br/>«del» on the parent off]
```

- The charges read join as unchanged edit rows marked `loadedWithParent`, adopted by their parent. Under a parent
  already «del» they are unlinked.
- Each read carries a generation number, bumped on every open, reset and «Reset all»; a stale answer is dropped.
- While a read is in flight «Save all» is off. The parent's Form waits for the same read rather than asking again.
- On failure an error toast names the parents and says that «Reset row» reads again; «del» on that parent is off, with
  the reason in its menu, and «Reset row» shows on it even untouched.
- **The close guard's baseline.** `initialOpsKey` is the key of `baselineOps`, the rows the editor opened on. The
  charges read are added to both, so an editor nobody changed closes without asking
  ([The Close Guard](pending-ops.md)).

---

## 🗂️ The Grid Groups Charges Under Their Parent

`visibleOps` still holds every row and feeds the labels. The title counts the top-level rows, as a pair counts as one.
The grid draws `gridRows`, built in three steps:

1. The top-level rows are `visibleOps` without the charges that sit under their parent (`isUnderParent`).
2. `foldBulkCharges` puts each open parent's charges right after it, in the order of the operations.
3. The date column sorts with a constant, so the table keeps this order in both directions; the header only sets
   `dateSortDirection`.

`DataTable` gets `opensPage`, so a charge never starts a page.

- **The chip.** The parent's Type cell carries «N charges» (`tx-bulk-charges-toggle-<tempId>`), with the markup and
  label of the transactions table's chip. A click, caught in the capture phase, opens and closes the group. The chip
  marks the group as changed when one of its charges is not unchanged; the parent's own status stays its own.
- **The indented row** shows `↳` with `data-charge-of`, and keeps its `#id`. Its Status cell holds one chip: «🔴 del»
  for a charge «del», «Unlink» in place of «edit» for a charge «unlink», the row's status with 🔗 beside it for a linked
  one. The state (`linked` / `unlink` / `del`) rides on a wrapper, `tx-bulk-charge-state`, that draws nothing.
- **Its actions.** It has its own checkbox: ticking the parent never ticks its charges, nor the reverse. Its menu offers
  «Edit row», «Delete» and «Restore» (no clone, split, remove or reset) and keeps the ⋮ button. A double-click opens its
  own Form; a long press on touch opens the row menu.
- **A charge unlinked from a parent that stays** is a top-level row, with the chip «Unlink».
- **Labels.** A charge under its parent takes no number: its label is `<parent>·k` (`buildBulkRowLabels`), so an issue
  on it names a row in the banner. The highlight and the jump use `rowAnchor`; a jump to a charge in a closed group
  opens the group first.

**When a group opens by itself.** The parent is «del»; the charges came in the intent with their parent; a charge was
created or linked in the parent's Form; a parent was picked after its charges were already rows; «Link» on the
selection; «Open» onto a charge in a closed group (`openGroup`). Charges the workspace read itself start closed. A group
never closes by itself.

---

## 👻 The Saved Parent a Saved Charge Leaves

`lostCharges(ops, get)` (`bulkCharges.ts`, pure) groups the `edit` operations that send «unlink» (`parentUnlink`, not
«del») by their **saved** parent, with or without `chargeOf`. A charge linked here to another parent is not lost while
that link holds («Link» drops the unlink). The editor reads the groups three ways:

- **The parent is a row of the workspace** (a hidden half of a pair too): its visible row says «loses N»
  (`tx-bulk-parent-lost[data-count]`), stays `original` and sends nothing. A parent «del» shows nothing new.
- **The parent is not**: a **context row** `ctx-<txId>` (`gridRowsShown`, added after `foldBulkCharges`) sits right
  above the first of its lost charges, the others right after it.
    - It is never an operation and never in `ops`. Its values are the saved parent's: the store, else one read by id
      per open (`contextParentReads`); a failed read draws no row.
    - Its status is `data-status="context"`, «loses N» is `tx-bulk-context-lost`, grey through `--dt-row-tint`.
    - Not selectable, no row action, a double-click opens nothing. It is out of the title, the counters, the
      validation, «Save all» and the selection (`selectionData` stays `visibleOps`).
    - It opens a page; the charges it leads do not (`opensGridPage`).
- **Each lost charge** shows the badge «Unlink» even with no `chargeOf`, and «was under #id» (`tx-bulk-was-under`,
  `data-parent-id`, `data-parent-state` `loading|ready|error`). That is the standard `Button`, so the row's Type cell
  is the custom cell `TxBulkTypeCell` (its HTML, then the button), caught in capture; it jumps to the parent's row as
  the banners do (`jumpToTodoRow`).

Everything is derived from the operations: bringing the parent in, removing it, resetting, relinking or deleting the
charge moves or removes the context with no state of its own.

---

## ☑️ Selection, Removal and «Unlink»

- **Selection.** A ticked charge keeps its tick when its group closes, or when it goes under its parent: `DataTable`
  reads the selected rows from `selectionData` (`visibleOps`), not only from the rows drawn. Only the half a merge hides
  is never selectable (`isGridRowSelectable`) and is dropped. Select-all ticks the rows of the page as drawn: an open
  group's charges, not a closed one's.
- **A row leaving the workspace** — «Remove from batch», or «Mark for deletion» / «Delete selected» on a new row — goes
  through `withoutRows` (`bulk/bulkCharges.ts`), the one removal of the workspace. The row leaves with its pair's hidden
  half. A parent, new or saved, takes along only the creates born in its Form that still follow it (`followsParent`)
  and the untouched «Clone» copies it brought (`isUntouchedClone`).
- **What stays.** Any other new charge stays as a row of its own, owned by nobody, as every saved charge does: one
  applied in its own Form, which drops `followsParent` (`applyChargePayload`), or one joined with «Link», which never
  followed (`linkInBulk` leaves the flag as it is).
- **«Remove from batch»** on a parent also takes along the charges read with it that are still unchanged.
- **«Unlink» on the selection bar** (`tx-bulk-unlink-charges`) takes the ticked charges still linked under their parent
  (`unlinkableCharges`) and says how many; without one it is not there. `unlinkSelectedCharges` unlinks each as «Unlink»
  in its Form does (`unlinkCharge`). A charge marked «del» stops being «del» and loses the parent's choice, so restoring
  the parent later does not link it back.
    - A ticked parent drags none of its charges. No panel: nothing is saved before «Save all». The selection empties,
      as after «Link».
    - «Reset» links back only a saved charge whose saved parent it was cut from. A new charge has no reset, and a link
      made only here leaves nothing to reset: «Link» joins those again.
- **«Delete selected» on a parent and a charge of it already «del».** When the parent goes «del» (or a new one leaves)
  in the same action, the charge stays «del»; ticked alone, it still toggles back.
