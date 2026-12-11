# 💰 Cost Basis (WAC State) {: #wac-state }

The cost-basis editor is `WacPreviewSection` (`frontend/src/lib/features/transactions/wac/WacPreviewSection.svelte`).
The form shows it only where units come in (`showCostBasisField` in `TransactionFormModal.svelte`):

| Where | Modes |
|---|---|
| The receiving side of a paired `TRANSFER` | Auto or Manual |
| An `ADJUSTMENT` with a positive quantity | Auto or Manual |
| A `REWARD` with a positive quantity | Manual only: its cost basis is its value on receipt (the type's `cost_basis_auto` is false, `rule.costBasisAuto`) |

BUY and SELL do not show it. An `ADJUSTMENT` taking units out has no value: the form shows no cost basis for it, and the
bulk editor gives such a saved row no `cbMode` (`TransactionBulkModal.svelte`).

---

## ⚙️ Auto mode

`costBasisMode` is `'auto'` (the backend computes the weighted average cost) or `'manual'` (the user's
`cost_basis_override`).

- In Auto mode the item is sent with `cost_basis_mode: 'auto'`.
- Once `wacCurrencyHint` holds a currency (the user's pick, the first WAC result's, or the one in the row's sentinel),
  the item also carries the hint `{code, amount: '0'}` as override.

The backend writes the WAC into `cost_basis_override` (`TransactionService._compute_wac_for_auto_items()` →
`compute_wac_iterative()`):

- For the receiving side of a `TRANSFER` pair: the WAC of the partner's broker as of the partner's date, without the
  partner's outgoing leg.
- Otherwise: the WAC of the row's own broker as of the row's date, without the row.
- The batch's other Auto rows not yet costed are left out too, and the rows are costed in date order (see
  [Inline Batch Auto Modes](../../../../backend/transactions/wac/auto_modes.md#inline-batch-auto-modes)).

When that broker has no other row of the asset up to that date (the transfer's own outgoing leg aside), the WAC is `0`
and the row is saved with a zero cost basis. That is by design: the user corrects that transaction later if needed.

Auto rows skip the required-cost-basis check (`_auto_mode_indices()`). Split-linked adjustments and missing FX are
covered in [WAC & Cost Basis](../../../../backend/transactions/wac/index.md).

!!! example "A transfer of 10 shares"

    Broker A bought 10 shares at 100.00 EUR and 10 at 120.00 EUR. A transfer of 10 shares to broker B in Auto mode
    gets a cost basis at the WAC of broker A, 110.00 EUR per share.

---

## ✍️ Manual mode

- A `TRANSFER`, `ADJUSTMENT` or `REWARD` with a positive quantity and no `cost_basis_override` gets a
  `costBasisRequired` issue (`validate_cost_basis()`).
- The check runs on a create, and on an update that changes its type, quantity, cost basis or asset event link.
- `TransactionService._requires_cost_basis()` reads which rows need one from `TX_TYPE_METADATA`, the table
  `GET /transactions/types` serves (`cost_basis_required()` in `backend/app/schemas/transactions/type_metadata.py`).
- Like any issue, it makes the batch `committed=False`, and `POST /transactions/commit` rolls the whole batch back: the
  row is not saved. A free acquisition is entered as `0`.

??? info "Known mismatch: the warning on an older row"

    With a positive quantity, not in Auto mode and with an empty manual field, the form shows a warning
    (`tx-form-cost-basis-warning`: `transactions.costBasisOverride.warningAdjustment`, or `warningReward` for a
    `REWARD`) that says the transaction cannot be saved without a cost basis.

    That holds for a create. It does not hold for an update that leaves the type, quantity, cost basis and asset event
    link alone: editing only the notes, tags or date of an older row stored without a cost basis gets no
    `costBasisRequired`, and the row stays without one.

---

## 🔍 The WAC preview

- For validation, `upgradeAutoToDetail()` turns `'auto'` into `'auto-detail'`, so the response's `wac_results`
  carries the WAC with its qualifying transactions.
- Standalone, the form keeps that result in `formWacResult`. Inside the bulk workspace it first reads the workspace's
  own result (`getWacResult(editingTempId)`).
- A `wacFxUnavailable` issue comes with a link that opens `FxSyncModal` on the missing pairs and dates
  (`handleSyncFx`).

---

## 🔗 Related

- 📝 **[Transaction Form](../transaction-form.md)** — the modal and its fields
- ⚖️ **[Backend WAC & Cost Basis](../../../../backend/transactions/wac/index.md)** — Cost basis computation engine
