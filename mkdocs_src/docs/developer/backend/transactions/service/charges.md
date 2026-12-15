# 💸 Linked Charges {: #linked-charges }

A `FEE` or a `TAX` (a *charge*) can point at the transaction it belongs to, its *parent*, through
`transactions.parent_transaction_id`. The link is one-way (the parent does not point back) and has nothing to do with
`related_transaction_id`, which stays the link of the three pairs.

Which types are charges and which are parents is `charge_role` in `TX_TYPE_METADATA` (`charge_types()`,
`charge_parent_types()`):

- charges: `FEE` and `TAX`;
- parents: `BUY`, `SELL`, `DIVIDEND`, `INTEREST`, `DEPOSIT` and `WITHDRAWAL`.

The two lists share no type, so a chain cannot exist. Everything about the link lives in
`services/transactions/charges.py`. The whole subsystem (the rules with their reasons, the principles of changing a
linked row, the windows and the selection bar) is mapped in [Linked Charges](../linked_charges/index.md).

---

## 🏷️ Naming the parent in a batch

A create carries `ref`, a name of its row inside the batch (any type). A charge names its parent with one of:

- `parent_ref`, a create of the same batch;
- `parent_transaction_id`, a saved row.

| Case | Code |
|------|------|
| Both given | `chargeParentTwice` |
| A non-positive id | `chargeParentIdInvalid` |
| A `ref` given to two creates (refused on the second) | `chargeRefDuplicate` |
| A `parent_ref` no created row carries | `chargeParentRefNotFound` |

An empty string is no name, and `ref` never matches a `link_uuid`. The backend resolves the names after the rows are
inserted, like `link_uuid`, so `/validate` resolves them too. The ids it inserted never reach the client, so a refusal
names the charge by its row and the parent by `parentRef`.

---

## 📏 The rules

`charge_link_issue()` judges the first violation in this order. `link_charges()` runs it on the final state of the
batch, after updates, creates, promotes and pair links.

| Rule | Code | Params |
|------|------|--------|
| The charge is a `FEE` or a `TAX` | `chargeNotACharge` | `type` |
| The charge is not a leg of a pair (`related_transaction_id` set) | `chargeRowIsPaired` | `role: "charge"` |
| The parent exists, the batch does not delete it, and the user can view its broker | `chargeParentNotFound` | `parentId` |
| The parent is one of the seven parent types | `chargeParentTypeNotAllowed` | `type` |
| The parent is not a leg of a pair | `chargeRowIsPaired` | `role: "parent"` |
| Same broker | `chargeBrokerMismatch` | `brokerId`, `parentBrokerId` |
| A charge without an asset is not linked to a parent with one (clone the charge instead) | `chargeAssetMissing` | `parentAssetId` |
| Same asset, or none when the parent has none | `chargeAssetMismatch` | `assetId`, `parentAssetId` |

Date and currency are free. A saved parent on a broker the user cannot view answers like a missing one, with the same
params, and loading it never adds its broker to the batch's `EDITOR` check. Changing a parent never changes its
charges: the form sends every change in one batch.

**Updates.** An update takes `parent_transaction_id` or `parent_ref`. Their issues go on the update (`ref_id` the
charge).

| Value | Effect |
|-------|--------|
| `parent_transaction_id` absent | The link does not change |
| `parent_transaction_id: 0` | Unlink: the charge stays as a row of its own |
| `parent_transaction_id: n` | Link, or relink, to the saved parent `n` |
| `parent_ref` | Link to a parent created in the same batch (the form of a new parent that takes an existing charge) |

---

## 👪 The parent's side

After the links, on the final state:

- **A deleted parent that keeps charges**, neither deleted nor unlinked or relinked by the same batch, is refused on
  its delete (`chargesDeleteIncomplete`, `id`, `chargeIds`). The backend never deletes or unlinks a charge by itself:
  the client puts the user's choice in the batch. A charge is always deleted alone.
- **Deleting a broker** deletes its charges with their parents (same broker), and the deferred foreign key holds
  whatever the order.
- **A saved row a promote turns into a leg of a pair** is refused while it keeps charges (`chargesBlockParentType`,
  `type`, `chargeIds`, on the promote): the promotion of a `DEPOSIT` or `WITHDRAWAL` with charges into a cash
  transfer. It passes when the same batch unlinks them.

The clients never offer such a promote as available: the workspace and the Transactions page draw it off with the
reason ([Transaction Staging State, «Pairs and Linked Charges»](../../../frontend/state/transaction-draft/split-promote.md#pairs-and-linked-charges)); the refusal stays the defence. Only a promote can take the
role away: type swaps (`BUY`↔`SELL`, `DEPOSIT`↔`WITHDRAWAL`, `DIVIDEND`↔`INTEREST`) keep a parent a parent, and a
split leaves standalone rows.

---

## 📖 Reading

`TXReadItem` carries `parent_transaction_id` and `charges_count`: how many charges point at the row, counted in slices
of 500 ids through the partial index `idx_transactions_parent`.

`GET /transactions` takes two filters, both combined with the other filters and ignored with `ids`:

- `parent_ids`: the charges of those parents;
- `without_parent`: the charges a parent could take, a `FEE` or a `TAX` with no parent and not a leg of a pair.
