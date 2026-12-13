# 🧭 Changing a Linked Row

The service's [rules](rules.md) say what cannot exist. This page says what the interface does when a change would
make a link invalid, *before* the service sees it. Part of [Linked Charges](index.md).

## 🧭 Changing a linked row: the six principles {: #principles }

A row in the bulk workspace is either **saved** (an `edit` operation) or **new** (a `create`).

| # | Principle | What follows |
|---|---|---|
| P1 | **A saved row never breaks a link by changing a field** | Its broker and asset cannot change: `TXUpdateItem` has neither field, and the form disables them (`rowSaved`, `brokerImmutable`). Its type changes only inside its swap group, and every group is on one side of the roles (`TX-S-112`). Date, currency and amount are free (rule 4) |
| P2 | **A new row is free** | It can take any type, broker and asset |
| P3 | **The link follows only when it can** | It follows when the broker or the asset changes and the other end is new too (the all-new group). It cannot follow when the other end is saved, or when the type changes and the row leaves its role |
| P4 | **When the link cannot follow, the program asks at once, in one window** | At the moment of the change, not at save time. The window shows the change, draws the whole group with the rows at the other end marked, says why, says what each choice does, and says the way out ([What a window shows](windows.md#window-anatomy)). «Cancel» restores the value of before |
| P5 | **The window's choices depend on the other end** | Other end saved: Cancel · Unlink. Other end new: Cancel · Unlink · Delete. A saved row never leaves the batch from a side window |
| P6 | **A gesture that is not a field stays off, with its reason** | «Promote pair» on a row with charges is off before the user presses it. A field, by contrast, has already changed when the program notices, so it can only ask |

```mermaid
flowchart TD
    A[A field of a linked row changes] --> B{Row saved?}
    B -- yes --> C[The form allows only changes that keep the link]
    B -- no, new --> D{What changes?}
    D -- date, currency, amount --> E[The link stays]
    D -- type, same role --> E
    D -- broker or asset --> F{Whole group new?}
    F -- yes --> G[The group follows, both ways]
    F -- no --> H[Window: the group, saved rows marked]
    D -- type, out of role --> I[Window: the link cannot stay]
    H --> J{Choice}
    I --> J
    J -- Cancel --> K[The value of before]
    J -- Unlink --> L[Rows of their own]
    J -- Delete, new rows only --> M[The new rows leave the batch]
```

## 🗺️ The matrix of starting states {: #matrix }

Every case below is what the code does. The ids in the first column (S1, C3, M4…) name the cases on these pages.

**A saved row** (parent or charge, whatever the other end):

| # | Change | Outcome |
|---|---|---|
| S1 | Type inside its swap group | Allowed, the link stays (rule 6, P1) |
| S2 | Broker or asset | Not possible: the fields are disabled, and the update cannot carry them. Correct it with [Clone](clone.md#clone) |
| S3 | Date, currency, amount | Allowed, the link stays (rule 4) |
| S4 | «Promote pair» with charges | Off, with the reason `hasCharges` (P6) |
| S5 | «Delete» on a parent with charges | The delete panel ([The selection bar](selection_bar.md#selection-bar)) |

**A new charge** (`roleBreak` and `changeContext` in the form, only in `create` mode):

| # | Change | Other end | Outcome |
|---|---|---|---|
| C1 | FEE ↔ TAX | any | The link stays |
| C2 | Date, currency, amount | any | The link stays |
| C3 | A type that is not a charge, pair types included | new parent, this is its only linked charge | «This link cannot stay»: Cancel · Unlink · Delete the parent |
| C3b | as C3 | new parent with other linked charges | Cancel · Unlink |
| C4 | as C3 | saved parent, or one picked in this opening | Cancel · Unlink |
| C5 | Broker or asset | all-new group | The group follows ([below](#all-new-group)) |
| C6 | Broker or asset | saved parent | «Unlink a saved transaction?», the saved parent marked in the group: Cancel · Unlink |
| C7 | Broker or asset | new parent with a saved charge beside this one | The same window, the saved sibling marked. Unlink: it leaves the group, the parent and the new charges follow |
| C8 | An asset | new parent whose type has none (DEPOSIT, WITHDRAWAL) | «This link cannot stay», reason «no asset»: Cancel · Unlink · Delete the parent when this is its only charge |

**A new parent:**

| # | Change | Its charges | Outcome |
|---|---|---|---|
| M1 | Another parent type | any | The link stays |
| M2 | Date, currency, amount | any | The link stays (charges written in its form take the new date) |
| M3 | Broker or asset | all new | The group follows |
| M4 | Broker or asset, or a parent type without an asset | at least one saved | «Unlink a saved transaction?», the saved ones marked (for a type, «The change» shows the two types). Unlink: they leave, the new ones follow |
| M5 | A parent type without an asset (BUY → DEPOSIT) | all new | No window: the new charges lose the asset with the parent (`syncNewGroup`, rule 3) |
| M6 | A type that cannot have charges (FEE, TAX, ADJUSTMENT, REWARD, a pair type) | all new | «This link cannot stay»: Cancel · Unlink · «Delete the fee» or «Delete the charges (N)» |
| M7 | as M6 | at least one saved, or one picked in this opening | Cancel · Unlink |
| M8 | «Promote pair» with charges | any | Off, with the reason (P6) |

**The import**, before the workspace. The wizard's corrections step can change a row's type.

- The workspace links an imported charge only when its own «Link» rule accepts the pair (`linkImportedCharges` →
  `bulkLinkSelection`).
- Otherwise the charge arrives as a row of its own, without a warning.
- There the rows do not exist yet and the link was never made, so the principles start at the workspace.

## 🧩 The all-new group {: #all-new-group }

A **group** is a parent with the charges linked under it in the workspace. When every row of the group is new
(`newGroupOf`), broker and asset are **synchronised both ways** before saving (`syncNewGroup`). Change them on the
parent or on any charge, and the whole group takes the new value. The form shows a line under the broker that says so.

- **Who counts.** The rows that will still be linked at save time, including those in a folded group or hidden by a
  filter. A charge marked «unlink», or a saved one marked «del», does not count. A group with fewer than two rows, or
  whose parent is a leg of a pair, is no group.
- **It propagates changes, it does not straighten.** Only a field that changed moves. A group that already disagrees
  stays flagged until the user rewrites broker or asset on one of its rows.
- **The asset** moves only when it is not empty and the parent's type takes one, and only onto rows whose type takes
  one. One exception: a parent whose new type has no asset drops it with its charges (M5).
- **The date never moves** (rule 4). The one exception is a charge written in its parent's form (`followsParent`),
  which takes the parent's broker, asset and date in one direction.
- **The group changes kind when its members change.** Link a saved charge to a new parent: no sync. Unlink it: the
  group is all new again.
- **Unlink** frees a charge with the broker, asset and date it shows at that moment. It does not go back to the values
  it had before it was linked.

**Why a saved row never moves them.**

- A saved row's broker and asset are fixed (`TXUpdateItem` has neither field). The service never cascades a change
  from a parent to its charges (rule 5, «no magic»).
- The sync is therefore a convenience of the workspace before saving. Each row still leaves with its own explicit
  values, and the service sees an ordinary batch.
- As soon as one row of the group is saved, a change that the saved row cannot follow becomes a question (P4) instead
  of a silent move.

!!! example "A new buy with its new fee"

    A new BUY of asset A with a new FEE under it. Set asset B on the fee: the buy takes B too, and both leave in
    the batch with B. Had the buy been saved, the same change would open «Unlink a saved transaction?» (C6).
