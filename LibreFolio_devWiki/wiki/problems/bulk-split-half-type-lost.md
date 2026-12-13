---
title: "Bulk editor: a half of a split pair lost or flipped its type before the save"
category: problem
status: resolved
date: 2026-11-21
tags: [frontend, bulk-editor, transactions, pairs, split, cash-transfer, sign, payload]
related: [concepts/bulk-queue-matches-the-grid, problems/bulk-reset-left-queued-pair-operations, decisions/cash-transfer-split-promote, decisions/batch-only-split-promote, sources/project66-linked-charges-2026-11]
---

# Problem: the type of a split half was guessed from its sign, and never sent

## Symptom

After «Split pair» on a saved transfer or currency exchange in the transactions bulk editor (symptoms 1 and 2 were
in the released 1.3.0, per the lane and the CHANGELOG's Fixed lines; symptom 2 checked on the tag: the update of a
split half dropped `type`):

1. Editing the withdrawal half twice turned it into a **deposit with a positive amount**; «Save All» failed.
2. Swapping a half's type in its form (a deposit made a withdrawal, or the reverse) was not saved: «Save All» failed.
3. (Project 66, not released) «Link» was missing on a split half not yet touched, so a fee could not be linked to it.

Found by project 66 on 21/11/2026 (lots C22d and C22e), while making «Link» work on split halves.

## Root cause

- A split half keeps `fields.type` equal to the **pair's** type (for example CASH_TRANSFER) until its form gives it a
  type of its own. Every reader then derived the half's type from the sign of its amount: sender (≤ 0) → the first type
  of `SPLIT_TYPE_MAP`, receiver → the second. That rule existed in **five copies** (type cell, form, issue rows, two
  local splits of a new pair).
- The form writes amounts as magnitudes (+50 on a WITHDRAWAL). After an edit through the form, the sign rule read +50 as the receiver
  and showed a DEPOSIT: symptom 1.
- `resolveOps` deleted `type` from every update of a split half («the split handles the type change»). The backend
  splits first (`apply_splits`, the type from the saved side), then applies the update: the swapped half became a
  DEPOSIT with the signed cash −50, and the cash rule refused the batch: symptom 2.
- CASH_TRANSFER has no `charge_role`, so «Link» read the half as a pair type and hid itself: symptom 3.

## Solution

`bulk/splitTypes.ts`, one computation for every reader:

- `splitHalfType(originalType, fields)`: the sender/receiver rule, mirror of the backend's `SPLIT_TYPE_MAP`.
- `postSplitType(op, splits)`: the type the row will have after the save. **A type the user chose wins** (`fields.type`
  different from the pair's type); otherwise the split's rule. The type cell, the form and «Link» (`bulkLinkSelection`
  receives a `typeOf`) all read it. Commit `95c27a926` (C22d).
- `splitTypeToSend(op, splits, saved)`: the update of a split half carries `type` only when the final type differs from
  the one the server's split will give, **read on the saved row** (after a swap the draft's amount is a magnitude and
  says nothing about the side). Otherwise `type` stays out, as before. Commit `2f30171d5` (C22e). The backend did not
  change: updates run after splits, and DEPOSIT↔WITHDRAWAL is an allowed swap.

## Prevention

- One function per derived notion ([[concepts/bulk-queue-matches-the-grid]]): a rule copied five times drifted in
  one copy.
- Never infer a side from a draft's sign once a form has written magnitudes; read it on the saved row.
- A payload test for a swapped half (both halves, and a swap plus a linked FEE in one batch), and a service test that a
  split + typed update + link in one commit is accepted.

## Impact

A user who corrected a split pair in the bulk editor could not save it; the batch was refused as a whole. Two Fixed
lines in the CHANGELOG.

## Source files

| Role | Path |
|------|------|
| The split type rules | `frontend/src/lib/features/transactions/bulk/splitTypes.ts` |
| `resolveOps`, split queue | `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` |
| «Link» rule with `typeOf` | `frontend/src/lib/features/transactions/bulk/bulkCharges.ts` |
| Backend split and swap groups | `backend/app/services/transactions/batch_edits.py` |
| Service test of split + link in one batch | `backend/test_scripts/test_services/test_transaction_charge_edits.py` |
