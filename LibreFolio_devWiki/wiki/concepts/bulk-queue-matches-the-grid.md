---
title: "Bulk editor: nothing queued that the grid does not show, one predicate per notion"
category: concept
status: resolved
date: 2026-11-20
tags: [frontend, bulk-editor, transactions, linked-charges, pairs, state, invariants, audit]
related: [decisions/linked-row-change-asks-in-one-window, decisions/linked-charges-child-to-parent, decisions/batch-only-split-promote, decisions/bulkmodal-mode-removal, problems/bulk-reset-left-queued-pair-operations, problems/bulk-split-half-type-lost, sources/project66-linked-charges-2026-11]
---

# Concept: the bulk editor's queue must match its grid

## Definition

The bulk editor (`TransactionBulkModal`) holds more than its rows (`ops`). Beside them sit **queues** that leave with
«Save All» — the pair merges (`pendingPromotes`) and splits (`pendingSplits`) of [[decisions/batch-only-split-promote]]
— and **markers** on the rows: `chargeOf` (the row is a charge under that parent), `parentUnlink` (send
`parent_transaction_id: 0`), `parentLinkId`, `followsParent`, `clonedFields`. Two rules keep them honest
(consultant, project 66, C22 contract, 20/11/2026):

1. **Nothing queued that the grid does not show.** Every path that changes rows — reset of one row, of the
   selection, of everything, «Undo split», restore, unlink — also undoes the queue entries and markers those rows
   carry. A merge or split the grid no longer shows must not reach the server.
2. **One predicate per notion.** «Is a leg of a pair», «has linked charges», «sits under its parent», «undo this
   link» each have one function, and every path calls it.

## Where it applies

| Notion | The one function (`bulkCharges.ts`) | Before |
|---|---|---|
| Leg of a pair (rule 8: neither parent nor charge) | `isPairLeg` — `pairedWith` on the row, or a row naming it; covers saved pairs, queued merges and merged new rows, since all go through `collapseIntoPaired` | the charge form's parent picker read the database, where a row merged *in this bulk* was still unpaired, and offered it |
| Has linked charges (promote off) | `rowsWithLinkedCharges` — a charge under the row, or saved charges not yet in the bulk, wherever they are now | the promote suggestions offered a DEPOSIT with charges, and the backend refused the save |
| Sits under its parent | `isUnderParent` — never under a leg of a pair | a FEE «del» disappeared under the hidden half of a merged pair |
| Undo a link | `unlinkCharge` (C22c) | each path decided on its own; a reset could leave an «unlink» badge on a FEE that was never linked |
| Type after a queued split | `postSplitType` (`splitTypes.ts`) | five copies of the sender/receiver rule — [[problems/bulk-split-half-type-lost]] |

**A pending link is not a saved link.** `unlinkCharge` is the rule: `parentUnlink` (which sends `0`) only cuts a link
that is **saved**. A link made only in this bulk — «Link», a form's picker, an import — is undone by removing
`chargeOf`: the row comes back as saved, no badge, nothing about a parent in the payload. A charge unlinked from its
saved parent and then linked elsewhere here goes back under the saved parent when the bulk holds it, «as it was
before that link» (consultant, 21/11).

## Examples from project 66

- **The mirror audit** (`66-C22-mirror-audit.md`, 20/11/2026): list every path that *gives* a charge to a row — the
  «Link» action, the parent's form, the charge's form, reset of a row, reset of all, the import, adoption on load —
  with the predicate each uses. Two paths did not hold, one was «to verify». Verifying it found a released defect:
  [[problems/bulk-reset-left-queued-pair-operations]]. The method is reusable: when a rule must hold «on every path»,
  write the table of paths before fixing the one that failed.
- **Context rows** (TL-14; D-12, the coordinator's proposal approved by the developer on 25/11): a saved charge unlinked in the bulk says «was under #id». When
  its parent is not in the bulk, the parent appears as a grey read-only row above the charge (`ctx-<txId>`, read once
  by id). It is **never in `ops`**: no payload, no counts, no selection, no menu. When the parent is in the bulk, its
  row says «loses N charges» instead.
- **Clone keeps the structure** (TL-3, 24/11; reversed in part by TL-10, 01/12). Cloning a parent reads its charges
  first (`parent_ids`, in batches of 100) and clones them linked under the copy, each on its own date; the copy and its
  charges are an all-new group, so a new asset on the copy moves them all
  ([[decisions/linked-row-change-asks-in-one-window]]). Throwing the parent's copy away drops the charge copies nobody
  touched (`isUntouchedClone`; `clonedFields` never reaches the payload). A charge cloned **alone** is a free copy: the
  first rule (P-3, the developer's «already linked» to the same parent, with a toast) was reversed on 25/11 and
  delivered by TL-10 on 01/12.
- **The pickers read the bulk** (TL-2, PARENT-PICK 09/12): «Link an existing charge…» and «Link to a transaction…»
  offer the bulk's new rows by row number and drop saved rows the bulk changed (deleted, paired, retyped, linked
  elsewhere). Before, they read only the database, so a row the bulk had changed could be offered.

## Source files

| Role | Path |
|------|------|
| Predicates and link operations | `frontend/src/lib/features/transactions/bulk/bulkCharges.ts` |
| Split types | `frontend/src/lib/features/transactions/bulk/splitTypes.ts` |
| Queues, resets, context rows, clone | `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` |
| Type cell with «was under» | `frontend/src/lib/features/transactions/bulk/TxBulkTypeCell.svelte` |
| Developer manual | `mkdocs_src/docs/developer/frontend/state/transaction-draft.md` |
