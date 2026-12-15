# ✏️ Asset Patch: All or Nothing {: #asset-patch }

`PATCH /api/v1/assets` takes a list of `FAAssetPatchItem`, each with its own `asset_id` and fields, so one request can
give every asset a different configuration. A single asset's edit is a batch of one item.

The batch is **all or nothing**: if any item has an issue, nothing is saved. `POST /api/v1/assets/validate` runs the
very same service and always rolls back, as `POST /transactions/validate` and `/transactions/commit` do for
transactions.

```mermaid
flowchart TD
    V["POST /assets/validate"] --> S
    P["PATCH /assets"] --> S
    S["AssetCRUDService.patch_assets_bulk(patches, session, commit)"] --> K["1 · check every item, nothing written"]
    K --> D{"any issue?"}
    D -- yes --> R["rollback · committed=false · every result failed"]
    D -- no --> X["2 · apply: setattr + flush per item, then the currency wipe"]
    X -- "exception" --> R
    X -- "commit=False" --> R2["rollback · committed=false · results as if saved"]
    X -- "commit=True" --> C["3 · one commit · drop provider caches · committed=true"]
```

## 🔎 The check step {: #asset-patch-checks }

`_check_patch_items()` judges **every** item against the stored assets before any `setattr`. It loads the assets in one
query, and counts transactions in one more only when an item makes an asset an `INDEX`. It never stops at the first
problem: the answer lists them all.

| Code | Kind | When | `params`, `field` |
|---|---|---|---|
| `assetNotFound` | issue | The `asset_id` does not exist | none |
| `indexWithTransactions` | issue | The type becomes `INDEX` on an asset that has transactions. An asset already `INDEX` is never blocked and never cleaned up | `tx_count`; `field="asset_type"` |
| `assetNameTaken` | issue | The new `display_name` is held by another asset (`uq_assets_display_name`) | `name`; `field="display_name"` |
| `assetFamilyChange` | warning | The type moves to another family (`asset_type_family(old) != asset_type_family(new)`). It never blocks and corrects nothing; an asset already blocked does not also get it | `from`, `to`; `field="asset_type"` |
| `patchFailed` | issue | An exception while **applying** (below): the one failure only the database reveals | none |

Two rules shape the checks:

- **Names are judged in batch order**, as the apply step meets them, since each item is flushed before the next. A name
  an earlier item has just left is free for a later one; a name still held, in the batch or outside it, is not; an asset
  keeping its own name is no clash; of two items taking the same new name, the second is the issue.
- **The type is projected item after item**, so a batch that patches the same asset twice judges the second change
  against the first.

The family and the `INDEX` rule live in `type_rules.py`, not in `crud_patch.py`. `services/transactions/batch_creates.py`
imports them too (the refusal *Cannot create transactions for INDEX assets*), so the rule is written once.

!!! example "Swapping two names"

    Asset 1 is «Gold», asset 2 «Silver». A batch renames 1 to «Old gold», then 2 to «Gold»: both pass, because «Gold» is
    free once item 1 is flushed. In the opposite order, item 1 («Gold» for asset 2) gets `assetNameTaken`.

## ⚙️ Apply, commit and rollback {: #asset-patch-apply }

- **Any issue**: the session is rolled back and the answer is `committed=false` with **every** `results[i].success`
  false. The item with an issue carries its message; the others say another asset of the batch has an issue. So a
  caller reading only `results[0].success` never announces a save that did not happen.
- **No issue**: `_apply_patch_item()` applies each item, then flushes. An explicit `null` clears the icon, the user URL
  and an identifier (`CLEARED_BY_NULL`); for any other field `null` is ignored. `identifier_other` is replaced whole. The
  item's `profile` and `enrichers` are written beside it, in the same transaction: the one place a feature hooks its own
  write into this transaction.
- **Currency change**: it follows the *result*. The assets whose stored currency now differs lose their prices and
  non-`SPLIT` events in the same transaction ([Market-Data Wipe](../events/currency_change.md#market-data-wipe)). The provider cache
  keys are read **only for a real save**.
- **An exception while applying** becomes the issue `patchFailed`, with a rollback that undoes the items already
  flushed.
- **One commit** ends a real save. Only **after** it are the provider caches of the assets whose currency changed
  dropped: never on `/validate`, never after a rollback.

## 📤 The answer {: #asset-patch-response }

`FABulkAssetPatchResponse` carries `results`, `success_count` and `errors` (`updated_fields` lists every field sent,
even one whose value does not change), plus:

| Field | Meaning |
|---|---|
| `committed` | `true` only when every item was saved. Always `false` from `/validate` |
| `issues` | Blocking problems, each an `FAAssetPatchIssue` (`asset_id`, `index` of the item, `code`, an English `message` for logs and API clients, `params`, `field`). The interface translates from `code` |
| `warnings` | The same shape, never blocking |

Both routes answer **200** also when `committed` is `false`, like `/transactions/commit`; a malformed body is a
Pydantic 422. A request without issues on `/validate` answers `committed=false` with the `results` it **would** have
saved.

A client reads `committed`, never a partial save. In the application every caller reads it through
`assetPatchResult.ts`: the asset form, the currency change dialog, the profile editor, the identifier saves of the
import wizard, and the bulk edit.

## 🧺 The bulk edit of the interface {: #asset-bulk-edit }

The «Edit selected» window of the Assets table (`frontend/src/lib/features/assets/bulk/`) is the second client of this
service:

| File | Role |
|---|---|
| `assetBulkEdit.ts` | Pure: counts of what the selected assets hold, the `PATCH` payload with **only the fields that change for each asset** (no `null` is ever sent), the summary rows |
| `assetBulkVerify.ts` | Pure: the answer of `/validate` organised for the banners, blocks before warnings, grouped by `code` |
| `AssetBulkEditModal.svelte`, `AssetBulkSummary.svelte` | The two steps: «Continue» runs `/validate`, «Save» runs `PATCH` with the same payload; a `committed=false` answer keeps the modal on the summary with the issues |

The type rules are the backend's alone: the frontend shows the `issues` and `warnings` it receives and computes none.
