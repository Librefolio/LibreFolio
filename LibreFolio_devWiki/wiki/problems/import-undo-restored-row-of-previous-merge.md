---
title: "Import wizard: undoing a fix put back a row of the previous merge"
category: problem
status: resolved
date: 2026-12-15
tags: [frontend, import, wizard, undo, identity, release-1.5]
related:
  - concepts/large-modal-split-into-state-modules
  - concepts/import-todo-signals
  - entities/import-wizard-modal
  - sources/release15-imports-and-transactions
---

# Problem: an undo restored the wrong row

## Symptom

In the import wizard: correct a flagged row, go back, add or remove a file, continue, and undo a correction. The row
shown after the undo was sometimes another transaction, with another date and amount.

## Root cause

The step that corrects flagged rows keeps a snapshot of each row as the plugin read it, keyed by the row's `index`.
Every merge of the files gives the rows **new** indexes. Going back called a partial reset, `resetDownstream()`, that
cleared the decisions but kept the snapshots on purpose, as «the rows as the plugin read them». They were true for the
old merge; after the next one the same number belonged to another row.

The partial reset was written as a list of what to clear, with the exception explained in a comment. Only when the
state was moved into a module of its own did the two resets stand one under the other, and the difference show.

## Solution

One `reset()` that clears everything, called whenever the files are merged again (`ef1e488eb`).

## Prevention

- State keyed by a number that another step hands out lives exactly as long as that hand-out. Reset the two together,
  or key by something that survives, such as the file and the row's index inside it (`sourceIndex`).
- Two resets that differ by one field are a question to answer, not a detail to keep.

## Source files

| Role | Path |
|------|------|
| Snapshots and reset | `frontend/src/lib/features/transactions/import/fixStep.svelte.ts` |
| The merge that gives the indexes | `frontend/src/lib/features/transactions/import/importMerge.ts` |
| Test | `frontend/src/lib/features/transactions/import/fixStep.svelte.test.ts` |
