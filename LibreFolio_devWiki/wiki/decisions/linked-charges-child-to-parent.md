---
title: "Linked charges: the link goes from the charge to its parent"
category: decision
date: 2026-12-03
status: resolved
tags: [transactions, fee, tax, linked-charges, lots, brim, issue-25]
related: [decisions/tx-link-uuid-semantics, decisions/cash-transfer-split-promote, decisions/batch-only-split-promote, decisions/linked-charge-lots-step-zero, decisions/linked-charge-import-linking, decisions/linked-row-change-asks-in-one-window, concepts/bulk-queue-matches-the-grid, sources/project66-linked-charges-2026-11]
---

# Decision: a linked charge points at its parent

## Summary

Since 1.4 (issue #25) a Fee or a Tax can belong to the transaction it was paid for. The link is **one column on the
charge**, `parent_transaction_id`, pointing at the parent: never a pair, never a list on the parent. Every row keeps
**only its own amount**: a total «including charges» is a figure the app computes and shows, never one the user
types or a plugin writes. The lots read the link and charge the cost to the lots of **that** parent with certainty,
instead of estimating it over the operations of the day.

## Decisions

### 1. A new column, one way (D1, 16/11/2026)

`transactions.parent_transaction_id`, nullable, on FEE and TAX only, with a partial index. Not `link_uuid` and not
`related_transaction_id`: those are the **pair** of two symmetric legs (a transfer, a cash transfer, a currency
exchange), where each leg points at the other. A charge is not symmetric: it has one parent, the parent can have
many charges, and nothing in the parent changes when a charge is added. One column on the child says exactly that.

### 2. Who can be a parent, who a child (D2)

- Children (`charge_role = "charge"` in `type_metadata.py`): **FEE, TAX**.
- Parents (`charge_role = "parent"`): **BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL**.
  *2026-12-24: **REWARD** is a parent too since 1.5. Staking rewards arrive net or with a fee and a tax of their own, and
  the tax was left without an owner. On the lots the charge follows the reward's income:
  [[decisions/linked-charge-lots-step-zero]].*
- The two lists share no type, so chains cannot happen. A leg of a pair is neither parent nor child
  (`chargeRowIsPaired`): split the pair first.

### 3. Every row is only itself

The developer, on the form's design: each item must be only itself, so the amount of a trade is always the trade
alone. Consequences:

- the form has no «amount including charges» field: the parent shows **Total charged** / **Net received** as a
  result line, one figure per currency;
- the importers follow the same rule: the trade's own amount, and each charge in a row of its own, linked. Where a
  bank gives only the total (Danske Bank), the plugin splits it when quantity × price explains it, and otherwise
  leaves the total and asks;
- the charge stays **out of the cost basis** of the purchase (D3): it is a cost of the lot, listed among its charges.
  Where it lands instead: [[decisions/linked-charge-lots-step-zero]].

### 4. The service is the one guard

The rules live in one place, `services/transactions/charges.py`, and are checked on the **final state of the batch**
(rule 7), so unlinking and relinking in one batch is fine. Every refusal has its code (`chargeBrokerMismatch`,
`chargeAssetMismatch`, `chargeParentTypeNotAllowed`, `chargesDeleteIncomplete`, …). The interface prevents what it
can (a window that asks, a control off with its reason), but never replaces the check.
Two reads use the column without going through it, and copy no rule: the promote suggestions (`promotion.py`, which
skip a row with charges) and `LotsAnalysisService._load_linked_parents` (the parents' facts for the lots).

### 5. No magic on saved rows

Changing a saved parent never changes its charges, and a saved row never breaks a link by changing a field: a
window asks first (Cancel, Unlink; Delete only when the other end is new and so nothing is lost). Before saving, an
**all-new** group keeps broker and asset in step both ways. To change type, asset or broker of a linked saved row,
**Clone** it. The six principles and the matrix of starting states are in the developer manual.
Why each choice, and what it replaced: [[decisions/linked-row-change-asks-in-one-window]].

### 6. Reimport never links saved rows

The link is not part of the duplicate key. A charge whose parent is skipped as a duplicate, or not chosen, arrives
as a row of its own. Where the trade's amount changes with the split (Danske Bank), the old trades are no longer
recognised: the user deletes them once and imports again (the changelog and the issue comment say so).

The import rules in full: [[decisions/linked-charge-import-linking]].

## Rejected

- **A selector «separate / including charges» in the form**, which would split a typed total: rejected by the
  developer (every row is only itself).
- **Several parents for one charge**: nothing in issue #25 needs it.
- **A type change for a saved Reward (staking)**, decided with the same review (01/12/2026): unlike BUY↔SELL or
  FEE↔TAX, a Reward has no type it can turn into. Not a Dividend (it has units and no cash), not an Adjustment (same
  fields, but the income, the cost rule and the link to an event would change). To correct it: **Clone**, the other
  type on the copy, then delete the original.

## Source files

| Role | Path |
|------|------|
| Column and index | `backend/app/db/models/` |
| Migration of the release | `backend/alembic/versions/006_release_1_4_0_schema.py` |
| Parent and child types | `backend/app/schemas/transactions/type_metadata.py` |
| Rules and refusals | `backend/app/services/transactions/charges.py` |
| Refusal codes | `backend/app/schemas/transactions/batch.py` |
| Frontend link rules | `frontend/src/lib/features/transactions/chargeLinkRules.ts` |
| Danske Bank split | `backend/app/services/brim_providers/broker_danske_bank/_parse.py` |
| Developer manual | `mkdocs_src/docs/developer/backend/transactions/linked_charges/index.md` |
