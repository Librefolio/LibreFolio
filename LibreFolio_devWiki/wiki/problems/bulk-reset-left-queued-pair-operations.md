---
title: "Bulk editor: a reset left a pair merge or split queued, and «Save All» sent it"
category: problem
status: resolved
date: 2026-11-20
tags: [frontend, bulk-editor, transactions, pairs, split, promote, reset, state]
related: [concepts/bulk-queue-matches-the-grid, decisions/batch-only-split-promote, decisions/cash-transfer-split-promote, problems/bulk-split-half-type-lost, sources/project66-linked-charges-2026-11]
---

# Problem: a reset undid the rows but not the queued merge or split

## Symptom

In the transactions bulk editor:

- **Merge.** Merge two rows into a transfer or an exchange (not saved yet), then «Reset row», «Reset selected» or
  «Reset All»: the rows came back as before, but «Save All» still sent the merge. With a saved row merged with a new
  one, the new row could be left out of the save.
- **Split.** «Split pair» on a saved pair, then «Reset row» or «Reset selected» on one half: the grid showed the pair
  whole again, but «Save All» split it anyway.

Both were in the released 1.3.0 (checked on the tag: `resetAll` cleared `pendingSplits` only, `resetRow` neither
queue). Found by project 66 while auditing every path that gives a charge to a row (C22, 20/11/2026), not by a user.

## Root cause

Pair operations live in two queues beside the rows, `pendingPromotes` and `pendingSplits`
([[decisions/batch-only-split-promote]]). The reset functions rebuilt the chosen rows from the store
(`editOpFromTx`) and re-collapsed the pairs (`collapsePairedOps`), which made the grid look right, but they did not
remove the queue entries those rows belonged to. An earlier fix (BUG-C2) had added `pendingSplits = []` to
`resetAll` only; no path undid a queued merge. The grid and the payload disagreed.

A second trap sat in «Reset selected»: the toolbar called `resetRow` once per row, so the outcome depended on the
order of the selection. With a merged DEPOSIT and its unlinked FEE both selected, FEE first left the FEE unlinked (its
parent was still a leg); merge first brought it back under the DEPOSIT.

## Solution

- `resetRows(tempIds)` (one call behind «Reset row» and «Reset selected»; `resetRow` is `resetRows([id])`) first
  undoes **every** queued merge among the chosen rows (`undoPendingPromote`, the undo «Split pair» uses on a queued
  merge; the partner is read before the undo, which unnames it), then resets: the result no longer depends on the
  order, and a test runs both orders. It also removes the queued splits touching the chosen rows, resetting both
  halves (consultant, C22 §6: a reset brings a row back to its saved state, and a queued merge is not saved). «Reset All» undoes every queued merge. Commits `f977212d7`
  (C22, merges) and `40bc99800` (C22b, splits), with Fixed lines in the CHANGELOG.
- Linked charges added a second layer. A FEE linked to a half of a split pair, then a reset that rejoins the pair,
  would leave the FEE under a leg (rule 8). The charges of the reset rows now pass through the same check
  (`keepUnlinkedFromUnfitParents`): the FEE stays unlinked, with a notice. «Undo split» had the same gap and now
  undoes a link through the one rule, `unlinkCharge` (C22c, `4f05c8fd4`; never released).

## Prevention

- The rule «nothing queued that the grid does not show» and the mirror audit of every path:
  [[concepts/bulk-queue-matches-the-grid]].
- A red test first, asserting on the **payload** (`splits` / `promotes` still present after a reset), not on the grid:
  the grid was right all along.

## Impact

A user who merged or split by mistake and reset believed the change gone; the save then did it anyway, or refused a
batch the grid did not explain.

## Source files

| Role | Path |
|------|------|
| `resetRows`, `resetAll`, `undoPendingPromote` | `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` |
| `unlinkCharge`, `isPairLeg` | `frontend/src/lib/features/transactions/bulk/bulkCharges.ts` |
| Developer manual | `mkdocs_src/docs/developer/frontend/state/transaction-draft.md` |
