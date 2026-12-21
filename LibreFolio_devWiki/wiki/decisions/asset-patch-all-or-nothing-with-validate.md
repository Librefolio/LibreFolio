---
title: "PATCH /assets is all or nothing, with a dry run (POST /assets/validate) on the same service"
category: decision
status: resolved
date: 2026-11-12
tags: [assets, api, bulk-edit, validation, transactions, breaking-change, release-1.4]
related:
  - decisions/asset-type-two-level-taxonomy
  - decisions/profile-replaces-classification-params
  - decisions/asset-event-saves-all-or-nothing
  - problems/asset-classification-wiped-by-partial-save
  - features/F-024
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Decision: an asset batch saves whole or not at all

## Summary

Project 65 (release 1.4) added «Edit selected» to the Assets table: change the type, benchmark, active state, units
per single price, icon or personal URL of many assets at once. The developer wanted the save **all or nothing**
(«no partial saves: the edit must be consistent», 12/11/2026). Since then:

- `PATCH /api/v1/assets` checks **every** item before writing anything. Any issue → rollback, nothing saved,
  `committed = false`, and **every** `results[i].success = false`. Otherwise one transaction, `committed = true`.
- `POST /api/v1/assets/validate` runs the same service with `commit=False`: it checks, applies inside the
  transaction, and **always rolls back**. Both answer 200, also with `committed = false`; a malformed JSON stays 422.
- The answer carries `issues` (blocking) and `warnings` (never blocking), each `{asset_id, index, code, message,
  params, field}`; the frontend translates `code`.
- Editing one asset is a batch of one: the asset window goes through the same rules.

## Context

- Before, `patch_assets_bulk` looped with `setattr` and `flush`, no savepoint: a missing asset gave `success=False`
  and the loop went on; an exception left the earlier `setattr`s in the session, and the final commit saved them.
  Partial success was the contract.
- The only type rule lived in the transaction batch («Cannot create transactions for INDEX assets»). The PATCH did not
  check it: an ETF with transactions could already become an Index from the asset window, and then take no more
  transactions.
- Copied pattern: `/transactions/validate` and `/transactions/commit`.

## Options considered

- **A `dry_run` flag on the PATCH, or a new endpoint.** The endpoint won (12/11, third round): one service with
  `commit` as a parameter, two routes.
- **Flow A (save, then show the outcome) or B (summary before → after, then save).** B: the summary calls
  `/validate` first.
- **A family change blocks, or warns.** It warns: the backend had no family rule, so blocking would have been a new
  rule with no reason behind it (65 analysis, §5).

## Decision

### The checks (`_check_patch_items`, before any `setattr`)

| Code | Kind | When |
|------|------|------|
| `assetNotFound` | issue | the asset does not exist |
| `indexWithTransactions` | issue | the type becomes INDEX on an asset that has transactions (`params.tx_count`); an asset already INDEX is never blocked nor cleaned up |
| `assetNameTaken` | issue | another asset holds the name, judged item after item (a name an earlier item left is free) |
| `profileValueInvalid` | issue | a profile voice the catalogue refuses (added by project 68) |
| `patchFailed` | issue | an exception while applying, then rollback |
| `assetFamilyChange` | warning | the type moves to another family (`params.from`, `params.to`) |
| `profileSourceChanged` | warning | «use the source's value» found the source now gives another value (project 68) |

- **The family of a type, in one place** (`services/assets/type_rules.py`, `d76f8888c`): `ETF_*` → ETF, `CROWDFUND_*` →
  CROWDFUND, any other type is its own. ETF → ETF_STOCK: no warning; CROWDFUND_REAL_ESTATE → ETF_STOCK, STOCK → BOND:
  warning. A blocked item gets no warning on top. The transaction batch imports the INDEX rule from the same module.
- **Why every `success` is false on a refused batch:** a caller that still reads only `results[0].success` must not
  announce a save that did not happen. The refused item carries its message; the others say «Not saved: another asset
  of the batch has an issue».
- **Side effects wait for a real commit.** A currency change deletes prices and events inside the caller's transaction
  (no savepoint), so `/validate` rolls it back. `drop_provider_caches` runs only after a real commit, never after
  `/validate` or a rollback.
- **Transactions counted in one query**, and only when an item turns an asset into an INDEX; names in one query, and
  only when an item renames.
- Permissions unchanged: any authenticated user edits any asset (assets are shared, with no owner).

## Consequences

- Breaking for API clients: the response gained `committed`, `issues`, `warnings`, and a batch no longer half-saves.
- Four callers adapted (`c2f9ddbae`, `6f0856e92`, `7ddf0404b`, F1): the asset window and the currency-change window
  read `committed` (`assertPatchCommitted`, `patchIssueMessage`); the import wizard no longer shows a success toast
  for an unsaved asset (a defect found on the way).
- The asset window shows the translated issues, including the INDEX block; it shows no warnings (one asset, one
  deliberate choice).
- The bulk window never empties a field by leaving it blank; «Remove icon» and «Remove URL» (13/11) send `null` only
  for the assets that have a value. After a save the window stays on the summary with «Saved» and the selection stays
  (the developer found it better than clearing it).
- Two existing tests pinned partial success and were rewritten on all-or-nothing.

## Source files

| Role | Path |
|------|------|
| Routes PATCH and validate | `backend/app/api/v1/assets/crud.py` |
| The service (`patch_assets_bulk`, `_check_patch_items`) | `backend/app/services/assets/crud.py` |
| Type family and INDEX rule | `backend/app/services/assets/type_rules.py` |
| Codes and response schema | `backend/app/schemas/assets/assets.py` |
| Reading the answer in the frontend | `frontend/src/lib/features/assets/assetPatchResult.ts` |
| The bulk window | `frontend/src/lib/features/assets/bulk/AssetBulkEditModal.svelte` |
| Pure bulk logic (counts, payload, summary) | `frontend/src/lib/features/assets/bulk/assetBulkEdit.ts` |
| The verify step | `frontend/src/lib/features/assets/bulk/assetBulkVerify.ts` |
| E2E | `frontend/e2e/assets/asset-bulk-edit.spec.ts` |
| Developer page | `mkdocs_src/docs/developer/backend/assets/architecture/asset-patch.md` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/65_assetBulkEdit/plan-phase02AssetBulkEdit.prompt.md` |
