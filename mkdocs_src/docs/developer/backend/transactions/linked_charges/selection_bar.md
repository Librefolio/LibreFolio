# ☑️ Link, Unlink and Delete from a Table

Outside the form, the user links, unlinks and deletes charges from a table's selection bar. Part of
[Linked Charges](index.md).

## ☑️ The selection bar {: #selection-bar }

The rules are pure functions in `chargeLinkRules.ts`. The panel is `TxChargesActionModal`. The Transactions page
creates the three flows itself. The broker's Transactions tab and the Dashboard's Transactions tab share them through
`createTransactionsWriter`.

| Flow | Rule | Panel | Saves |
|---|---|---|---|
| **Link** | `linkSelection`: one parent and charges the user can edit. Off with a reason: `twoParents`, `paired`, `linked`, `otherBroker`, `otherAsset`, `noAsset` | `mode="link"`: «Before», the rows apart; «After», in a green box, the group they make, the parent's charges already linked first (`linked`). Cancel · Link | At once, one commit (`linkCommit`) |
| **Unlink** | `isUnlinkable`: a row with a saved parent on a broker the user edits. A ticked parent brings none of its charges. Never off: hidden when nothing qualifies | `mode="unlink"`: «Before», one tree per parent with all its charges, the ones being unlinked «selected»; then how many charges stay as rows of their own. Cancel · Unlink | At once, one commit (`unlinkCommit`, `parent_transaction_id: 0`) |
| **Delete with charges** | `deletePlan`: the parents whose charges are not all selected. Their charges are read first (`parent_ids`) | `mode="deleteParent"`: «The group», one tree per parent («this row» on a single parent, «selected» on each of several); «After», one line per choice. Cancel · Keep the charges · Delete all (N) | Nothing: the bulk workspace opens with the rows marked (`deleteIntent`), and the user saves with «Save All» |

**The frame.** The three panels share the frame of the form's windows: 28rem wide (`maxWidth="md"`), the ✕
(`CloseButton`, `tx-charges-modal-close`), and «The group» drawn with `TxGroupTree`
([The group tree](group.md#group-tree)).

**The names.** A row is named by `txRowRef`: `#id` when saved, otherwise the name the caller passes (`parentRefs`,
`chargeRefs`, `linkedRefs`; the workspace passes its row labels), «new» without one.

**When it saves.**

- Link and Unlink save as soon as the panel is confirmed. A refusal keeps the panel open and shows the reasons in a
  toast.
- Delete never saves from the page: the user sees the marked rows in the workspace and can restore them before saving.
- «Restore» on the parent also brings back the charges marked by its choice (`chargeIds`, `byParentChoice`).

!!! example "Deleting a buy with two fees"

    Tick buy #10 alone, whose fees #11 and #12 are not ticked, and press Delete. The panel asks: **Keep the
    charges** marks #10 deleted and #11, #12 unlinked; **Delete all (3)** marks the three deleted. Nothing is saved
    until «Save All».

## 📥 What each click reads

The selection only holds the rows the user ticked, and a group is more than that, so each flow reads the rest at the
click:

| Flow | Reads | If the read fails |
|---|---|---|
| Link | The parent's charges already saved (`parent_ids`), only when it has some (`charges_count > 0`) | The panel opens with the chosen rows only |
| Unlink | In parallel, the parents of the chosen charges (`ids`) and all their charges (`parent_ids`); the flow exposes them as `parents` and `siblings` | The panel opens with the chosen charges alone, in one flat list, each «selected» |
| Delete | The parents' charges (`parent_ids`), added to the store so the workspace resolves them | Nothing opens: `onReadFailed` tells the user |

Delete stops on a failed read because there the read decides the plan: which charges are not selected, and so
whether the panel must ask at all. For Link and Unlink it only completes the picture, and the commit never depends on
it: Unlink still sends only the chosen charges.

- **The latest gesture wins.** All three flows bump a counter (`clickSeq`) on every click (Delete: every `start`) and
  every cancel, and a read answers only the click that asked for it. A dropped read of Delete does not call
  `onReadFailed` either. Link also drops an answer when the selection has moved to another parent meanwhile.
- **One commit at a time.** While Link or Unlink saves, a second «confirm» sends nothing and «Cancel» does not close
  the panel: the outcome of the commit in flight decides whether it closes.
- **The trees of Unlink** (`unlinkTrees`). A chosen charge the read did not return still sits under its parent. A
  sibling whose parent the read did not return is not drawn: only the chosen charges may stand without a parent.

!!! info "Known limit: no waiting state"

    Between the click and the panel nothing shows that a read is running: the selection bar does not wait on the
    action's promise. On a slow connection the panel appears late, without a spinner before it.

## 📦 Inside the workspace

The same gestures exist on the workspace's own selection bar, and they save nothing until «Save All»:

- `bulkLinkSelection` (the page's reasons plus `deleted`) and `linkInBulk`;
- `unlinkSelectedCharges`;
- `planBulkDelete` with `applyDeleteChoice`, which opens the same `deleteParent` panel and can include new charges.

**There the panels read nothing.** The workspace read the charges of its saved parents when they entered it
([Transaction Staging State](../../../frontend/state/transaction-draft.md)).

- «Link» takes `linked` from its own rows (`linkedOf`).
- The delete panel marks the saved rows «already saved» (`markSaved`), since new and saved rows mix.
- The workspace's «Unlink» has no panel: nothing is saved before «Save All».

**The two pickers of a row's form** read the workspace by the same «Link» rule: «Link an existing charge…» of a
parent (`bulkChargeCandidates`) and «Link to a transaction…» of a charge (`bulkParentCandidates`).

- Both offer the workspace's new rows besides the saved ones.
- Both drop the saved rows the workspace changed (marked «del», paired, retyped, linked elsewhere).
- A new parent picked in a charge's form comes back as `_parent_link_key` (`op-<tempId>`) and is linked as «Link»
  does (`linkInBulk`). From then on the charge and that parent are one all-new group, which moves together.
