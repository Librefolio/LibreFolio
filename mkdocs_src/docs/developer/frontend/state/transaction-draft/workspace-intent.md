# 🗺️ Opening the Workspace: `WorkspaceIntent`

A page opens the bulk workspace by setting a reactive `intent` prop on `TransactionBulkModal`, never by passing copies
of transaction objects: the components stay decoupled and the workspace never works on stale arrays.

---

## 🗺️ The `WorkspaceIntent` Pattern {: #workspace-intent }

```typescript
export type WorkspaceIntent =
  | { action: 'create'; }                      // Open empty grid to add new rows
  | { action: 'import'; }                      // Mount BRIM wizard to parse files
  | { action: 'edit'; txIds: number[]; }       // Edit specific existing rows
  | { action: 'delete'; txIds: number[]; unlinkIds?: number[]; chargeIds?: number[]; } // Pre-mark rows for deletion
  | { action: 'clone'; txIds: number[]; };     // Copy existing rows, keeping their dates
```

On an intent, `TransactionBulkModal` resolves the row data from `txStore` (the single source of truth) by the given
ids, so it always works on the current ledger state.

- An id that `txStore` does not hold is left out.
- A caller that needs rows the page did not load adds them first with `txStoreAddExtras(rows)`: a row already in the
  store is kept, and the next `txStoreSetAll` drops the extras.
- `buildInitialOps` turns the intent into the first `PendingOp` rows; their charges are adopted at once
  ([Linked Charges in the Workspace](charges.md)).

Two intents carry linked charges with them:

- `delete` — `unlinkIds` and `chargeIds` say what happens to the charges of a deleted parent:
  [Delete a parent, keep its charges](charge-actions.md#delete-parent-keep-charges).
- `clone` — a cloned parent brings copies of its charges: [«Clone» carries the structure](charge-actions.md#clone).

---

## 🧹 Selection on the Transactions page {: #transactions-selection }

The Transactions page (`routes/(app)/transactions/+page.svelte`) empties its selection — the table's checkboxes and the
toolbar's `selectedRows` — with `clearSelection()` after every operation that ran, because the rows it pointed at may
have changed or gone:

- any save from the bulk workspace (add, edit, clone, delete, import), through `handleBulkCommitted`;
- a successful link (promote) or unlink (split) of a pair;
- a successful link or unlink of charges from the selection bar (`createChargesLinkFlow`, `createChargesUnlinkFlow`);
- the **Refresh** button, together with the filters.

Cancelling — closing the workspace without saving, or dismissing a confirmation — keeps the selection.
