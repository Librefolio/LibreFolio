# 📤 Validation, Import Todos and Commit

Staged rows pass a local check in the Form, a server-side validation, and the gates of **Save All** before one atomic
batch commit.

```mermaid
sequenceDiagram
    autonumber
    actor User as User / UI
    participant BulkModal as TransactionBulkModal
    participant FormModal as TransactionFormModal
    participant Backend as Backend API

    %% Phase 1: Local & Staging Validation
    Note over User, FormModal: Phase 1: Editing & Local Validation
    User->>FormModal: Edit transaction fields
    FormModal->>FormModal: Local checks (required fields, exact quantity, sign rules)
    FormModal->>BulkModal: Push the row on Apply (onPushDraft)

    %% Phase 2: Server-Side Validation
    Note over BulkModal, Backend: Phase 2: Server-Side Validation
    BulkModal->>Backend: POST /transactions/validate (Staged Ops)
    Backend->>Backend: Run Access Checks & Balance Walk
    Backend-->>BulkModal: Return Validation Issues & WAC Previews
    BulkModal->>User: Display inline warnings & WAC indicators

    %% Phase 3: Commit Batch
    Note over User, Backend: Phase 3: Atomic Batch Commit
    User->>BulkModal: Click Save All
    BulkModal->>Backend: POST /transactions/commit (creates, updates, deletes, splits, promotes)
    Backend->>Backend: Access Check & execute_batch() inside DB Transaction
    Backend-->>BulkModal: Return Commit Result (Success)
    BulkModal->>BulkModal: onCommitted(response), then close
    BulkModal->>User: Host page reloads its data
```

---

## ✅ 1. Local Sanity Checks

Before a row reaches the workspace, the single-row form checks what it can know locally: the fields its type requires,
the exact quantity and the sign rules (see
[Client-Side Validation](../../components/features/transaction-form/validation.md#client-side-validation)).

## ⚡ 2. Server-Side Validation (`/transactions/validate`)

All deep ledger validation (a sale that would make a cash or asset balance negative) is the backend's.

- **Auto-validation**: while the workspace holds at most 50 operations (`AUTO_VALIDATE_THRESHOLD`, hidden partners
  included) and at least one row is ready, every edit schedules a run, debounced by `createValidateScheduler` (500 ms by
  default); an idle run also fires after 60 s without changes.
- **Manual validation**: above that threshold the automatic runs stop, and once more than 50 rows are visible the
  toolbar says so (*Auto-validate is OFF … press ⚡️ Validate now before commit*). **⚡ Validate now** works at any size.
- **Import hand-over**: the rows the Import Wizard hands over (`onImportBatch`) are validated once right away, whatever
  their number (`scheduler.trigger('manual')`). Later edits follow the two rules above.

## 💾 3. Batch Commit (`/transactions/commit`)

**Save All** passes two gates first (`requestCommit`): the
[suggestions nobody looked at](split-promote.md#promote-suggestions), then the warning todos
([below](#validation-resolution-lifecycle)).

Then `resolveOps()` (`bulk/bulkPayloads.ts`) turns `PendingOp[]` into create, update and delete operations, and
`buildBatchPayload()` assembles them, with the queued splits and promotes, into one atomic batch:

| List | Holds |
|---|---|
| **Creates** | brand-new transaction data (a pair contributes both legs) |
| **Updates** | diffs with only the fields changed against the `txStore` original |
| **Deletes** | the ids marked for deletion |
| **Splits** / **Promotes** | the pairs queued in `pendingSplits` and `pendingPromotes` |

Empty lists are left out. When the server refuses the batch (`committed: false`), the workspace stays open with the
issues; on success it calls `onCommitted` and closes.

---

## 📥 `ImportTodo` (BRIM Staging Integration)

A BRIM parser plugin may accept a transaction of a file import (`action: 'import'`) but leave fields it cannot compute
(e.g. the cost basis of a complex corporate merger). It returns them as `field_todos` (`BRIMFieldTodo` schema), which
the workspace holds on the row as `ImportTodo` objects (`lib/features/transactions/txPayloadHelpers.ts`):

```typescript
export interface ImportTodo {
    field: string;                  // The field requiring manual input (e.g. 'cost_basis_override')
    severity: 'blocker' | 'warning'; // blocker = prevents saving; warning = to verify before saving
    reasonCode: string;             // Machine-readable code (e.g., 'stock_merger')
    message: string;                // Human-readable fallback message
    evidence?: BrimEvidence[];      // Source-data tables backing the todo (raw rows + plugin comment)
    context?: Record<string, unknown>; // Numbers behind the todo
}
```

### 🔁 Validation & Resolution Lifecycle {: #validation-resolution-lifecycle }

1. **Highlighting.** A row with a blocker todo gets the `row-todo-blocker` row class. Above the grid, two folded
   banners list the open todos — the blockers in red, each with its evidence tables, and the warnings (*auto-derived
   fields to verify*) — each entry with the row number and the todo's message.
2. **Going to the row.** Clicking an entry calls `jumpToTodoRow()`, which pages the grid to the row and highlights it
   through `DataTable.navigateToRowId()`, as a validation issue does; the next row click or key press clears it. A
   hidden partner's todo leads to its visible row (`pairedWith`); a row filtered out gives a warning toast (*The
   affected rows are hidden by the table filters.*).
3. **Blocker prevention.** While any row has a `severity: 'blocker'` todo, **Save All** is disabled, its tooltip
   *Complete all required fields before saving*.
4. **Warnings gate.** With open warning todos left, **Save All** — once past the
   [suggestions gate](split-promote.md#promote-suggestions) — opens *Verify auto-derived fields?*, listing them, with
   **Save anyway** and **Review**.
5. **Resolution.** The user opens the row in the nested `TransactionFormModal` (double-click or the row action) and
   applies it. Applying re-checks the todos with `remainingTodos()` (`lib/features/transactions/bulk/bulkTodos.ts`): a
   todo is resolved, and leaves the row, when its field holds a value.

The [possible split](../../../architecture/patterns/brim_plugin_guide/wizard.md#possible-split) todo is the exception:
it stays on its row, and is open while the row holds no event (`isOpenTodo`). So it comes back if the link is lost.

A missing cost basis has a second answer: Auto (WAC) mode, where the backend computes the cost. Applying the Form with
**Auto** selected clears the "enter the cost" todo (`cost_basis_override`) even when Auto was already the mode, because
`remainingTodos()` looks only at the row's resulting `cost_basis_mode`. A row whose last blocker is resolved stops
holding **Save All** back.
