# 🪟 The Form's Windows

When a change would break a link that cannot follow ([principle P4](changes.md#principles)), the transaction form asks
in one of two windows. This page covers when each opens, what it shows and how its buttons sit. Part of
[Linked Charges](index.md).

## 🪟 The windows {: #windows }

All the windows live in the transaction form opened from the bulk workspace. Outside the workspace the form is
read-only, so these questions never arise there.

- Nothing they decide is applied before the form's «Apply», and nothing is saved before «Save All».
- One thing shows earlier. While the form is open, the workspace already shows the new rows that «Delete…» will
  remove on «Apply», with the status of a deleted row (`deletePreview` → `onDeletePreview`).
- That is a preview only: closing the form clears it. So the user sees what goes before confirming the form.

| Window | Opens when | Choices |
|---|---|---|
| **1.** «This link cannot stay» (`tx-form-role-break`, `data-case` `charge` \| `parent` and `data-reason` `type` \| `no-asset` on its header) | A new row's type takes it out of its role (C3, C4, M6, M7), or a new charge gets an asset under a parent that has none (C8) | Cancel · Unlink · Delete…, the last only when everything at the other end is new |
| **2.** «Unlink a saved transaction?» (`tx-form-unlink-saved`, `data-shape` `parent` \| `charge` \| `sibling` on its header) | A new row's broker or asset changes, by hand or through a type that drops the asset, and the other end of a link not saved yet is a saved row (shapes below) | Cancel · Unlink. It also says the way out: clone the saved rows with the new values and delete the originals |

The three shapes of window 2:

- `parent`: the saved charges under a new parent (M4);
- `charge`: the saved parent of a new charge (C6);
- `sibling`: saved siblings beside a new charge (C7).

If one change both leaves the role and drops the asset, only «This link cannot stay» opens, with the role's reason.

```mermaid
flowchart LR
    W["This link cannot stay"] --> X[Cancel]
    W --> Y[Unlink]
    W --> Z["Delete… (other end all new)"]
    X --> X1[Type or asset back as before]
    Y --> Y1["The change applies, the link goes, freed rows keep the values they showed"]
    Z --> Z1["The change applies, the new rows at the other end leave the batch"]
```

**Why «Delete» only for new rows.** A new row was never saved: dropping it removes nothing from the ledger. A saved
row is deleted only through «Delete», with its own panel that asks about its charges, never as a side effect of
changing a field of another row (P5). So when the other end is saved, the choices are Cancel and Unlink.

### 🗑️ The finer points of «Delete»

- **From a charge's form**, «Delete the parent» appears only when this is the parent's **only** linked charge
  (`_newParent.otherCharges === 0`). With other charges, deleting the parent would decide their fate too. So the
  window offers Cancel and Unlink, and the user deletes the parent from its own row, where the panel asks.
- **It unlinks first, then deletes** (`_parent_unlink` + `_parent_delete`). Otherwise the charge being changed would
  leave with its parent: deleting a new parent takes along the new charges that follow it (`followsParent`) and the
  untouched copies «Clone» brought.
- **Rows picked in this opening** (a parent chosen with the picker, or a workspace row picked into the parent's
  section) are never deleted from the window. They were not this form's to create, so the window only unlinks them.
- **The button names what it deletes**, with the other row's type: «Delete the buy», «Delete the fee», «Delete the
  charges (2)». One ICU `select` per language on the type.
- **Same type on both rows.** When the row being changed takes the same type as the other row, the row reference is
  added («Delete the buy (row 1)»). Otherwise the button would not say which of the two.

## 🧱 What a window shows {: #window-anatomy }

Both windows are a `ConfirmModal`, 28rem wide (`max-w-md`), with the standard ✕ (`CloseButton`). They read top to
bottom in the same order: what the user did, the group it touches, what each button does. A choice about a link is a
choice about a group: the user can judge what «Unlink» leaves behind only with the whole group in front of them.

1. **«The change»** (`TxChangeBlock`, passed as the modal's `lead`, `tx-link-change`). The row's name sits beside the
   label as a badge when the row has one.
    - A type change shows the two types, logo and name, with an arrow (`data-kind="type"`).
    - A broker or asset change shows the row's type, then the field with the value before and, under it, the new one
      (`data-kind="field"`, `data-field`, `data-from`, `data-to`). An absent value reads «none».
    - A type change that drops the asset (M4) shows the two types, because that is what the user did.
2. **The sentence.** Window 1 says why the link cannot stay (`roleBreak.chargeMessage`, `parentMessage`,
   `noAssetMessage`). Window 2 says that a saved transaction keeps its broker and asset (`savedLinks.keep`).
3. **«The group»** (`tx-link-group`, a `TxGroupTree`, see [The group tree](group.md#group-tree)): the parent first,
   its charges indented under it.
    - The row being changed carries «this row»; the rows at the other end of the link carry `data-affected`.
    - Saved rows carry «already saved», because in the workspace new and saved rows mix.
    - When the other charges of a saved parent could not be read, a line says so (`tx-link-load-failed`) and the tree
      shows the rows it has.
4. **«After»** (`tx-link-after`): one line per button, saying what it does.
    - Window 1: `tx-link-after-unlink` and, when «Delete…» is offered, `tx-link-after-delete` (`roleBreak.after.*`).
    - Window 2: one line for «Unlink». Either who leaves the group and stays as it is, then who follows the change
      (`tx-link-after-leave`, `tx-link-after-follow`), or, when a new charge leaves its saved parent, this row leaving
      alone while the group stays (`tx-link-after-selfLeaves`).
5. **The last line.** Window 1 says why «Delete…» is missing, when it is (`tx-link-why`: the parent is saved, it has
   other charges, a charge is saved, or a charge was picked in this opening). Window 2 gives the way out
   (`tx-form-unlink-saved-way-out`).

**A missing value is never named.** The sentences of window 2 (`savedLinks.after.leave`, `follow`, `selfLeaves`)
take two ICU selects, `hasOld` and `hasNew`. With no new value a row «is left without an asset» instead of «moving to
none»; with no old value the «, on …» part drops. «Moves to none» would read as an asset called «none».

**The view follows the data, the buttons do not.**

- What the window draws (`roleBreakView`, `savedLinksView`) is derived from the form's data as it is now. A saved
  parent's group that arrives while the window is open fills the tree in.
- What the buttons send is fixed when the window opens (`pendingRoleBreak.found`, `deleteLabel`, `pendingChange`).
- A late read can therefore change the picture, never the choice.

Where the group's rows come from is on [The group](group.md#group-data).

## 🔘 The buttons {: #window-buttons }

A `ConfirmModal` with a third button (`extraAction`) lays its footer out with `buttonsFit` (`lib/actions/buttonsFit.ts`).

- **The rule is «fit or not», never a screen width.** The footer's buttons at their natural width, plus the gaps,
  against the room they have (one pixel of tolerance). The same three buttons can fit in English and not in French.
  It is measured at mount, when the footer is resized, and when a label changes.
- **On one row** (`data-layout="row"`): «Delete…» apart on the left, then «Cancel» and «Unlink».
- **In a column** (`data-layout="column"`): every button as wide as the window; «Cancel» first, then from the least to
  the most destructive (`columnOrder`): Cancel, Unlink, Delete….
- **The order changes in the DOM**, never with CSS `order`, so Tab follows what is seen, and a focused button keeps
  the focus.
- **Two buttons** (window 2, or window 1 without «Delete…»): the plain footer, no layout.
- The confirm button carries an icon (`confirmIcon`, `Unlink`) and its tone in `data-tone` (`warning`).

The selection bar's delete panel follows the same rule on its three buttons (`tx-charges-modal-footer`), whose order
is already the column's: Cancel, Keep the charges, Delete all.
