# 🏷️ Pending Operations and Row Status

Each row of the bulk workspace is a `PendingOp`: a TypeScript **discriminated (tagged) union**, declared with
`DraftFields` in `features/transactions/bulk/txBulkTypes.ts` and held by `TransactionBulkModal.svelte`. It separates
the row's metadata from its transaction data (`DraftFields`).

---

## 🧱 State Schema

```typescript
interface DraftFields {
    broker_id: number;
    asset_id: number | null;
    type: TransactionTypeCode;
    date: string;
    quantity: string;
    cash: { code: string; amount: string; } | null;
    tags: string[];
    description: string;
    asset_event_id: number | null;
    cost_basis_override: { code: string; amount: string; } | null;
    cost_basis_mode: 'auto' | 'manual' | null; // UI-only; null = not applicable to this type/side
}

type PendingOp = (
    | { op: 'create'; } // Brand new row
    | { op: 'edit'; txId: number; markedDelete: boolean; addedViaPicker?: boolean; } // Existing DB row
) & {
    tempId: string;
    createdSeq: number; // Keeps new rows of the same day in the order they were added
    fields: DraftFields;
    pairedWith?: string; // Set on the hidden partner op: the tempId of its visible row
    link_uuid?: string | null; // Shared pairing UUID for transfers & conversions
    inaccessible?: boolean; // Read-only marker for a partner on an inaccessible broker
    promoteFromType?: TransactionTypeCode | null; // Pre-promote type sent to the backend by a mixed promote
    _wacCache?: WacResultEntry | null; // Transient WAC result returned by validate
    wacCurrencyHint?: string | null; // WAC target currency; null = backend decides
    todos?: ImportTodo[]; // Import field todos (see Validation & Commit)
    // Linked charges (see Linked Charges in the Workspace)
    chargeOf?: string; // tempId of the parent that owns this charge
    parentUnlink?: boolean; // sends parent_transaction_id: 0
    parentLinkId?: number; // linked to a saved parent absent from the workspace
    followsParent?: boolean; // a create born in its parent's Form
    loadedWithParent?: true; // a saved charge the workspace read itself
    byParentChoice?: true; // «del» / «unlink» set by the parent's delete choice
    clonedFields?: DraftFields; // the values a charge copy was born with
};
```

A linked pair is two ops: the visible row and a hidden partner whose `pairedWith` points to it.

---

## ➕ The Sign Convention

`quantity` and `cash.amount` are decimal strings held in the workspace's sign convention:

- A value whose type rule demands a negative — a `SELL`'s quantity; the cash of a `BUY`, a `WITHDRAWAL`, a `FEE` or a
  `TAX` — is held as its **magnitude**.
- Every other value is held as given. Under a `nonzero` rule, such as a `TRANSFER` leg's or an `ADJUSTMENT`'s
  quantity, its sign is information.
- `applySignRules()` puts the sign back in every payload built for validate and commit (`buildCreatePayload()` and
  `buildUpdateDiff()`, in `lib/features/transactions/txPayloadHelpers.ts`).

The conversion is `magnitudeForRule(value, rule)` (same file). Under the `negative` rule a negative value becomes its
magnitude, digits exact, trailing zeros dropped, never in exponent notation. Anything else comes back as given: a
magnitude, a zero, a text that is no plain decimal, any value of another rule. It is idempotent, and the inverse of
`applySign()` on the `negative` rule.

!!! example "Two `SELL` quantities"

    `-0.00000001` becomes `0.00000001`; `-0.020000` becomes `0.02`.

Three entries read a row in through it, cash exact: a saved row or a clone of one (`fieldsFromTx`, in
`bulk/bulkRowModel.ts`), an imported row (`txCreateItemToPendingOp`, in `bulk/bulkImportRows.ts`), and the Form's
**Apply**.

On **Apply** the Form pushes back a create-shaped payload, signed as a create is sent (`buildCreatePayload()`, or
`buildDualCreatePayloads()` for a pair). `applyFormPayload()` copies it into the row's `DraftFields`, reads the signed
quantity to derive `cost_basis_mode`, and last brings quantity and cash back to the convention (`magnitudeForRule()`).

Every Apply goes through it — a new row, an edited one, both halves of a pair — so an untouched Apply gives the values
back as the row held them.

---

## ⚡ Core Design Principles

### 1. Zero-Copy Originals

For edits (`op: 'edit'`), the staging state **never** stores a copy of the database row. The single source of truth is
the `txStore`: the original values are read live via `txStoreGet(op.txId)`, so a transaction changed elsewhere never
leaves stale data in the workspace.

### 2. Derived Row Status

The row status is computed at runtime by `deriveStatus(op)` (`bulk/bulkPayloads.ts`), never stored:

| Operation Mode | Condition | Derived Status | Description |
|----------------|-----------|----------------|-------------|
| `op.op === 'create'` | Always | `new` | A row added in the workspace |
| `op.op === 'edit'` | `markedDelete === true` | `delete` | Row marked to be removed |
| `op.op === 'edit'` | `fields` match `txStoreGet(txId)` | `original` | Unchanged row |
| `op.op === 'edit'` | `fields` differ from `txStoreGet(txId)` | `edited` | Row has local modifications |

The comparison goes through `collectUpdate()` → `buildUpdateDiff()`, which signs the draft and the saved row alike
(`applySignRules()`) and compares their decimals exactly (`fieldEq()`). A magnitude held for a `negative` rule matches
the signed value saved, so the sign convention never shows in the status.

---

## 🚪 The Close Guard

Closing the workspace — ✕, **Cancel**, Escape or a click on the backdrop — goes through `requestClose()`. It asks
*Discard Changes?* when `hasUnsavedChanges()` finds that `serializeOps(ops)` differs from `initialOpsKey`, the key taken
when the rows were seeded (`serializeOps()` in `lib/features/transactions/bulk/bulkDisplay.ts`).

- **What the key holds.** The JSON of every op, hidden partners included: its `DraftFields` as held (not through
  `applySignRules()`) and its other keys.
- **What it ignores.** It leaves out `tempId` and `createdSeq`, names `pairedWith` and `link_uuid` by the rows they
  point at, and sorts object keys. So a reset (`resetRow`, `resetAll`), which rebuilds the saved rows under new
  identities, reads no change.
- **Stricter than the status.** It compares values as held: a signed value where the row held a magnitude is a change.
- **Null versus absent.** `JSON.stringify` keeps a key set to `null` but drops an absent one. So an Apply whose payload
  carries no WAC currency (`_wac_currency_hint: null`) deletes the op's `wacCurrencyHint` (`patchRowFromForm`, and the
  partner in `patchDualRowFromForm`) instead of writing `null`. Both mean that the backend decides (`opToTxFields()` uses
  the hint only when it holds a currency), and a row starts without the key.

The baseline grows with rows that join as navigation (charges read on entry, rows opened from the Form): see
[Linked Charges in the Workspace](charges.md).
