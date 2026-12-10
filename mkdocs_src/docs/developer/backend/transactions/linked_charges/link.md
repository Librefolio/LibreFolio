# 🔗 How a Charge Points to Its Parent

One column carries the link, and one batch writes it. This page covers both. Part of
[Linked Charges](index.md).

## 🔗 The link {: #the-link }

`transactions.parent_transaction_id` points from a charge to its parent. It is a separate column from
`related_transaction_id`, which stays the link of the three pair types (TRANSFER, FX_CONVERSION, CASH_TRANSFER).

- **One way.** The parent holds nothing. To know a parent's charges you read them (`charge_ids_by_parent`,
  `charge_counts`, through the partial index `idx_transactions_parent`). `TXReadItem.charges_count` carries the count
  for the list.
- **Many charges, one parent.** A parent can have any number of charges, of both types.
- **Deferred foreign key** (`DEFERRABLE INITIALLY DEFERRED`), like the pairs. A batch that deletes a parent and its
  charges does not depend on their order.
- **Who is what** is a column of the type table, `charge_role`:

```mermaid
flowchart LR
    subgraph C["charge_role = charge"]
        FEE
        TAX
    end
    subgraph P["charge_role = parent"]
        BUY
        SELL
        DIVIDEND
        INTEREST
        DEPOSIT
        WITHDRAWAL
    end
    subgraph N["charge_role = None"]
        ADJUSTMENT
        REWARD
        PAIRS["TRANSFER · FX_CONVERSION · CASH_TRANSFER"]
    end
    C -- parent_transaction_id --> P
```

Because the role is one field per type, a type cannot be both a charge and a parent. So a chain (a charge of a charge)
cannot be expressed at all, and no code has to forbid it.

### 🎯 What the link buys

- **Charges on the right lots.** The lots engine allocates a charge linked to a BUY or SELL to the lots that trade
  opened and closed. A charge linked to a DIVIDEND or INTEREST goes to the lots that earned that income. The charge's
  date does not matter.
- **Without a link**, the engine pools the day's charges and spreads them over the day's operations. The details,
  orphan cases included, are on the [FIFO Lot Engine](../fifo_lot_engine/economic-allocation.md#fee-tax) page.
- **Never in the purchase cost.** The cost basis is what was bought. A linked charge goes into the lot's allocated
  fees or taxes (`allocated_fees`, `allocated_taxes`), seen in the net figures.
- **Every amount is only itself.** The form shows the total of a parent with its charges («Total charged» / «Net
  received») as a read-only sum per currency (`form/txTradeAmount.ts`).

## 📦 How a batch writes it {: #how-a-batch-writes-it }

`POST /transactions/validate` and `/commit` are the only entry points.

- A create can carry `ref`, a name of its row inside the batch.
- A charge names its parent with `parent_ref` (a create of the same batch) or with `parent_transaction_id` (a saved
  row), never both.
- The backend resolves the names after it inserts the rows, as it does for `link_uuid`.

!!! example "A buy with its fee, then changed in later batches"

    A buy of 10 units for 1 000 EUR with a 5 EUR fee, saved at the same time.

| Gesture | What the client sends | What the service does |
|---|---|---|
| Add the buy and its fee | `creates: [BUY ref=r1, FEE parent_ref=r1]` | inserts both, resolves `r1`, checks the rules, writes the link |
| Add a tax to a saved buy #10 | `creates: [TAX parent_transaction_id=10]` | checks the rules, writes the link |
| Change the fee's amount | `updates: [{id: 11, cash: …}]` | an ordinary update; the link does not change |
| Unlink the fee | `updates: [{id: 11, parent_transaction_id: 0}]` | the fee stays, as a row of its own |
| Link a saved fee | `updates: [{id: 11, parent_transaction_id: 10}]` | checks the rules, writes the link |
| Delete the buy | `deletes: [10, 11]`, or `deletes: [10]` + `updates: [{id: 11, parent_transaction_id: 0}]` | accepts. `deletes: [10]` alone is refused (`chargesDeleteIncomplete`) |
| Delete only the fee | `deletes: [11]` | accepts: a charge can always be deleted alone |

An update can also carry `parent_ref`: a saved charge linked to a parent created in the same batch. This is the
form of a new parent that takes an existing charge.

The rules each link must pass are on [Rules and refusals](rules.md).
