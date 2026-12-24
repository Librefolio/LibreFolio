---
title: "Emptying a note or the tags did nothing: null was read as «not sent»"
category: problem
status: resolved
date: 2026-12-22
tags: [backend, frontend, transactions, api, pydantic, patch, breaking-change, release-1.5]
related:
  - entities/transaction-batch-pipeline
  - features/F-048
  - decisions/pair-description-tags-validation
  - sources/release15-imports-and-transactions
---

# Problem: the old note came back after saving

## Symptom

Delete the description or the tags of a saved transaction, save, reopen: the old values are there. No error.

## Root cause

An update carries only the changed fields, and the service applied `description` and `tags` with
`if item.description is not None`. With a Pydantic model a field left out and a field sent as `null` both read as
`None`, so «clear it» and «do not touch it» were the same request. The form was right in sending `null`.

## Solution

The service looks at `item.model_fields_set`, the names really present in the request:

| Sent | Result |
|---|---|
| field left out | unchanged |
| `null`, an empty list, a text of spaces | cleared |
| a value | replaced |

Pairs needed the same care twice: the check «the two rows of a pair have the same note and tags» now runs also when the
field was sent empty, and the pair form sends the emptied value for both rows.

This changes the meaning of an API request that was accepted before, so it is a line under ⚠️ Breaking changes: a client
that sent `null` for the fields it did not know now clears them.

## Prevention

In an update model, an optional field that can be cleared is always read through `model_fields_set`. `cost_basis_override`
already followed this rule; the two text fields did not.

## Source files

| Role | Path |
|------|------|
| Applying an update | `backend/app/services/transactions/batch_edits.py` |
| Update model | `backend/app/schemas/transactions/transactions.py` |
| The form's draft | `frontend/src/lib/features/transactions/form/txFormDraft.ts` |
| Tests | `backend/test_scripts/test_services/test_transaction_clear_notes.py`, `frontend/e2e/transactions/tx-clear-note.spec.ts` |
