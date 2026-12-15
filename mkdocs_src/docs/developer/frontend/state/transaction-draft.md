# 📝 Transaction Staging State

How the frontend stages transactions before committing them in bulk to the database.

---

## 🏗️ Architecture Overview

The bulk workspace is an in-memory sandbox where the user adds, edits, clones, splits, promotes and deletes
transactions. Nothing is saved at once: each change is a staged operation in `TransactionBulkModal.svelte`, which owns
the staging state, the validation and the commit. It renders its banners, toolbar and confirmation dialogs through
`TxBulkBanners`, `TxBulkToolbar` and `BulkConfirmDialogs` (`frontend/src/lib/features/transactions/bulk/`), which read
that state as props, write back only what they bind, and call the modal's handlers.

```mermaid
---
config:
  layout: elk
---
graph TD
    Store["📝 txStore (Master Ledger)"]
    BulkModal["🖥️ TransactionBulkModal<br/><small>Holds ops: PendingOp[]</small>"]
    FormModal["✏️ TransactionFormModal<br/><small>Edits op.fields: DraftFields</small>"]

    API_Val["⚡ POST /transactions/validate"]
    API_Com["💾 POST /transactions/commit"]

    Store -->|Zero-Copy Read| BulkModal
    BulkModal -->|Opens with op| FormModal
    FormModal -->|Returns edited fields| BulkModal

    BulkModal -->|Validates staged ops| API_Val
    API_Val -->|Highlights validation issues| BulkModal

    BulkModal -->|Commits batch| API_Com
    API_Com -->|Clears staging & refreshes| Store
```

---

## 📚 Pages

- 🏷️ **[Pending Operations and Row Status](transaction-draft/pending-ops.md)** — the `PendingOp` union, the sign
  convention, the derived status, the close guard
- 🗺️ **[Opening the Workspace: `WorkspaceIntent`](transaction-draft/workspace-intent.md)** — how pages open the
  workspace, and the Transactions page's selection
- ✂️ **[Split, Promote and Promote Suggestions](transaction-draft/split-promote.md)** — pairs in the workspace, the
  green banner, the 💡, **Merge all**
- 📤 **[Validation, Import Todos and Commit](transaction-draft/validation-commit.md)** — auto-validation, the gates of
  **Save All**, `ImportTodo`, the batch
- 🧾 **[Linked Charges in the Workspace](transaction-draft/charges.md)** — charges as operations, reads on entry, the
  grouped grid
- 🔗 **[Charge Actions in the Workspace](transaction-draft/charge-actions.md)** — group sync, clone, delete a parent,
  «Open», «Link»

---

## 🗺️ The `WorkspaceIntent` Pattern {: #workspace-intent }

Pages open the workspace with a `WorkspaceIntent`:
[Opening the Workspace](transaction-draft/workspace-intent.md#workspace-intent). Charges as workspace operations are in
[Linked Charges in the Workspace](transaction-draft/charges.md); deleting a parent and keeping its charges is in
[Charge Actions](transaction-draft/charge-actions.md#delete-parent-keep-charges).

---

## 🔗 Related

- ⚖️ **[Backend Transactions Service](../../backend/transactions/service/index.md)** — Batch commit endpoint and execution pipeline
- ✂️ **[Backend Split & Promote](../../backend/transactions/split_promote.md)** — Split and promote rules
- 🔒 **[Backend Balance Validation](../../backend/transactions/balance_validation.md)** — Balance walk validation rules
- ✏️ **[Transaction Form Feature](../components/features/transaction-form.md)** — Single item editor modal and form schemas
