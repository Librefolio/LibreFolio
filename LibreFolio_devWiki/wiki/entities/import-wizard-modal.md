---
title: "ImportWizardModal"
category: entity
type: component
tags: [frontend, brim, import, wizard, modal, multi-file, asset-matching, duplicates, bulk]
related:
  - decisions/brim-broker-scoped
  - decisions/brim-parser-only
  - decisions/import-wizard-v5-paradigm
  - concepts/large-modal-split-into-state-modules
  - problems/import-undo-restored-row-of-previous-merge
  - concepts/import-todo-signals
  - features/F-012
  - features/F-048
  - features/F-049
  - features/F-083
  - features/F-105
  - decisions/onboarding-guide-observes-never-acts
  - workflows/brim-import-flow
mkdocs: "developer/frontend/components/features/import-wizard.md"
---

# ImportWizardModal

## Role

`ImportWizardModal` is the primary frontend workflow for turning one or more broker
reports into reviewed transaction drafts. It does not write transactions itself. It
uploads and selects files, requests BRIM previews, unifies extracted asset identities,
collects explicit corrections, rechecks duplicates on the corrected data, and hands the
selected rows to `TransactionBulkModal`.

The modal is still presented as four numbered product stages, but the implementation is
a conditional state machine (`StepId` in `wizardTypes.ts`):

```text
upload → select → analyze → [assets] → [fix] → [duplicates] → review → [gapFix]
```

`assets`, `fix`, and `duplicates` appear only when their predicates require user work. `gapFix` («Align with the
bank») opens after review only when a report set brings truth points with something to show
(`gapFixHasSomethingToShow()`); otherwise review hands off to the editor directly (`handOffToEditor()`).
(2026-11-07 lint: the diagram showed seven states; the eighth, `gapFix`, exists since 2026-10-01.)

## Location

`frontend/src/lib/features/transactions/import/ImportWizardModal.svelte` (one component per step beside it:
`UploadStep`, `SelectFilesStep`, `AnalyzeStep`, `AssetGroupStep`, `FixFlaggedStep`, `DuplicatesStep`, `ReviewStep`,
`GapFixStep`), opened by `TransactionBulkModal.svelte`.

## Key Interfaces

### Input and output

```typescript
defaultBrokerId?: number | null
pendingCreateTransactions?: TransactionCreateItem[]
pendingDeleteTxIds?: number[]
onImportBatch: (creates: Array<{
    tx: TransactionCreateItem
    todos: ImportTodo[]
}>, guideProgress?: {current: number; total: number}) => void
```

`defaultBrokerId` is only a preselection; the user can still assign a different broker
per file. Pending creates participate in frontend duplicate detection, while pending
deletes suppress database matches that are already scheduled to disappear.

### Data flow

```text
PendingFileEntry[]
  → FileSelection[]
  → ParsedFileResult[]
  → MergedTx[] + AssetResolution[]
  → selected TransactionCreateItem + ImportTodo drafts
```

Each merged row retains a stable wizard index and source-file id. Each bulk-editor row
then receives its own stable `tempId`; display sorting never replaces either identity.

## Release 1.5: where the state lives, and what the wizard now says

The modal's script went from more than five thousand lines to about a thousand. `ImportWizardModal.svelte` keeps the
merged rows and the merge; every other job has a module beside it, listed in the developer guide «Where the wizard's
state lives». The method: [[concepts/large-modal-split-into-state-modules]].

- **Import is off, and the footer says why**: unresolved assets, every row before the broker's opening or
  before the history already held, nothing selected, or duplicates. A button that was off without a word probably explains a report
  that «the import freezes»: the freeze itself was never reproduced.
- **A row and its neutral leg are ticked together** (`importNeutralLegs.ts`), and rows an earlier import already holds
  are listed as such and not offered ([[decisions/import-computed-opening-balance]]).
- **A failed file explains itself**: the reason is saved with the file and shown by the files list too
  ([[concepts/brim-texts-translated-by-code]]).
- Quantities and amounts are compact in the review and in the duplicates, whole in the compare window
  ([[concepts/compact-numbers-in-tables-full-in-copy]]).
- An asset is chosen with the same picker as elsewhere, with its filters by type and currency.

## File and Parser Contract

- Step 1 accepts multiple files and gives every file exactly one `brokerId`.
- Upload uses multipart `POST /api/v1/brokers/import/upload` with `file`, required
  `broker_id`, and optional `custom_filename`.
- Step 2 lists accessible reports with `GET /api/v1/brokers/import/files` and repeated
  `broker_ids` query parameters, then selects a plugin per file.
- Step 3 parses each selected file through
  `POST /api/v1/brokers/import/files/{file_id}/parse` with JSON
  `{ plugin_code, broker_id }`.
- A single wizard session may therefore span several files and brokers. A flat Generic
  CSV file still belongs to exactly one broker; several currencies inside that broker
  file remain valid.
- The Generic CSV parser preserves supplied transaction values and row currencies,
  subject to schema/sign validation. It does not generate FX transactions.
- Since plan 37 (2026-10-09), when step 1 continues, a file whose broker's default plugin cannot read it opens
  `ImportBrokerMismatchModal`, with the plugin's reason and the brokers that would read it: Move, Keep here or Remove
  — [[decisions/import-wizard-default-plugin-check]].
- Since plan 44 (2026-10-12), «Next» on step 1 stays disabled, and step 1 `data-busy`, until every broker load has
  finished — the one at opening and the refresh after a broker created there (`trackBrokerLoad`) —
  [[problems/import-wizard-next-before-brokers-loaded]].

## Asset Identity and Resolution

BRIM parsers use temporary **positive high IDs** beginning at
`FAKE_ASSET_ID_BASE = 2**31 - 1` and decrementing. `is_fake_asset_id()` recognizes the
reserved high range. Because every file starts from the same base, the merge layer
remaps each file's placeholders into a wizard-global sequence before grouping or
resolution.

Asset creation and linking on a first import are intentionally explicit:

- Backend candidate search combines a primary ISIN match with matches in
  `identifier_other`, deduplicating by asset id and retaining the strongest confidence.
- Ticker and name fallbacks run only when stronger identifier evidence produced no
  candidates.
- Exactly one distinct current candidate may be selected automatically.
- Multiple distinct candidates remain unresolved for manual choice or merge.
- Creating a missing asset is a user action. The parser does not create assets or choose
  a price provider.
- After an asset or identifier edit, the wizard refreshes the asset catalog and candidate
  results without rewriting cached parser facts or the user's manual selection.

This is the intended first-import workflow, not a generic-parser matching failure.

With several files, the merge gives each file's fake asset ids a globally unique id (`importMerge.ts`), so two
files cannot share one resolution — [[problems/import-wizard-fake-id-collision]].

## Full Asset Inspection and Nested Modals

Opening an asset from the review step uses `loadAssetEditData()`, which combines the asset
list record, the bulk metadata read, and provider assignments. The inspector therefore
opens with full identifiers, classification, currency, provider configuration, and
provider URLs instead of treating a summary projection as complete edit data.

Classification edits preserve PATCH intent:

- an omitted `classification_params` field means no classification change *(2026-12-10: since 1.4 the wizard writes
  no `classification_params`, and no file names into a new asset's description — they stay generic identifiers)*;
- an explicit top-level `null` clears all classification;
- inside a partial classification patch, omitted blocks remain unchanged and explicit
  `null` clears only that block;
- sector and geographic distributions are atomic blocks rather than deep-merged maps.

The form computes a per-field classification diff before PATCH, and the backend preserves
explicit nested nulls while shallow-merging only supplied blocks. Consequently, clearing
one classification field cannot erase unrelated description, sector, or geography.

Inspector children use z-indexes relative to their parent. Currency-change,
provider-comparison, identifier, image, and other confirmation surfaces therefore stack
above an inspector opened from the wizard instead of appearing underneath it.

## Duplicate Recheck and Bulk Handoff

The duplicate verdict returned by `/parse` describes raw plugin output. It is not final
after asset grouping or row correction. Before the review can advance or import:

1. Candidate data is refreshed.
2. Corrected rows are grouped by broker.
3. Resolved fake IDs are substituted for the duplicate request; unresolved
   asset-required rows are omitted, while valid cash-only rows remain eligible.
4. `POST /api/v1/brokers/import/duplicates` recomputes database matches.
5. Cross-file and pending-editor duplicates are rebuilt from the current rows.

If the final recheck changes the selected set, the wizard stays on review and warns the
user. If it creates an actionable cross-file duplicate group, the wizard returns to that
resolver. Handoff occurs only after a completed recheck, with at least one eligible row
selected and no selected row carrying an unresolved required asset.

`buildFinalTxList()` includes only selected rows that pass the broker-opening gate,
replaces resolved placeholders with real asset ids, and preserves `ImportTodo`s.
`onImportBatch()` converts those items to bulk-editor `PendingOp`s, restores
`link_uuid` pairing, appends them to the existing draft workspace, and triggers
validation. The later **Save All** action builds and commits the standard bulk
transaction payload; the wizard never commits directly.

### Cross-file groups against the database (2026-09-24/28, workstream K step 9)

- **C1 — a firm outside collision is never the default keeper.** The resolver used to keep the primary member of
  every cross-file partition by default, overriding the database verdict: a row already in the DB ("likely
  duplicate") could be preselected and imported again. `MergedTx` now carries `dbDuplicateStatus` and
  `pendingMatchStatus`, written at parse/recheck and never overwritten by the batch logic;
  `hasFirmOutsideCollision()` (DB `likely` or editor `pending_duplicate`) excludes a row from being the default
  keeper — if every member collides there is none; manual choices stay; weak verdicts (`possible`) still do not
  block. `compareTargetFor(row)` opens the comparison the badge announces (DB, editor or batch).
- **C2 — resolver choices survive a recheck.** Changing an asset resolution forced a recheck that wiped the
  resolver's choices, and any cross-file group then sent the user back to the duplicates step without a word.
  `carryResolverChoices()` carries choices onto groups with **the same member set** (not the same key — the key
  changes when an asset goes from an extracted ISIN to a real id); only new or changed groups send the user back,
  with a toast (`importWizard.duplicatesChangedReview`).
- **C6** removed the write-only fields `dupKeeperIndex` and `dupKeeperFileName`.

## Downstream Bulk Workspace Invariants (Group E7/E8)

- Every draft keeps a stable `tempId`. API operation indices are mapped back to those
  identities from the exact payload emitted for validation or commit.
- A balance issue is resolved against its full broker/date/currency-or-asset scope, so
  every affected workspace row is highlighted. Navigation chooses the first affected row
  in the current filtered and sorted display; hidden matches do not cause filters to be
  rewritten.
- The table displays transaction groups chronologically. Paired legs stay together and
  are ordered by the group's earliest date, latest date, then stable identity.
- Sorting changes only `visibleOps`. It does not reorder `ops`, mutate pairing, alter
  selection, change payload array order, or redefine backend checker rules.

## History

| Date | Change |
|------|--------|
| 2026-06-08 | v5 introduced a wide multi-file, multi-broker wizard and four numbered product stages. |
| 2026-06-25 | Identifier handling and modal-layer problems were recorded for follow-up. |
| 2026-09-09 | Group E reconciliation: full asset edit loading, omission/null-safe classification PATCH, parent-relative nested modals, explicit first-asset resolution, refreshed final duplicate checks, guarded bulk handoff, and stable E7/E8 bulk diagnostics/display ordering. |
| 2026-09-14 | The contextual Import guide (`import_guide`, step-managed, [[features/F-105]]): the wizard reports its step (`startImportAt()`, then `setStep()`) and anchors each step's forward button; the hand-off to the editor (today `handOffToEditor()`, also reached from the gap-fix step since 2026-10-01) arms `import.bulk` in the bulk editor, where only **Save All** is highlighted and the user's save stays independent of **Finish guide** — [[decisions/onboarding-guide-observes-never-acts]]. The first-mount CTA was measured mid-transition until Round 4 — [[problems/coachmark-measured-mid-modal-transition]]. |
| 2026-09-28 | Workstream K step 9: DB-colliding rows never default keepers (C1), resolver choices carried across rechecks (C2) — [[sources/phase00-taxonomy-select-2026-10]]. |
| 2026-12-24 | Release 1.5 in preparation: state split into modules, reasons shown when Import is off, linked neutral legs, saved refusals; an undo after a new merge no longer restores another row — [[problems/import-undo-restored-row-of-previous-merge]]. Source: [[sources/release15-imports-and-transactions]]. |

## Source files

| Role | Path |
|------|------|
| Wizard orchestration | `frontend/src/lib/features/transactions/import/ImportWizardModal.svelte` |
| Step markup (upload, select, analyze, duplicates, review, footer) and the types the steps share | `frontend/src/lib/features/transactions/import/` |
| Parse-to-merge and placeholder remapping | `frontend/src/lib/features/transactions/import/importMerge.ts` |
| Wizard transaction and resolution types | `frontend/src/lib/features/transactions/import/importTypes.ts` |
| Final duplicate request shaping | `frontend/src/lib/features/transactions/import/duplicateRecheckPayload.ts` |
| Firm collision rule, compare target | `frontend/src/lib/features/transactions/import/importDedup.ts` |
| Carrying resolver choices | `frontend/src/lib/features/transactions/import/importDuplicateResolver.ts` |
| Full asset edit loader | `frontend/src/lib/features/assets/assetEditData.ts` |
| Classification PATCH diff | `frontend/src/lib/features/assets/assetPayload.ts` |
| Asset create/edit and nested modal orchestration | `frontend/src/lib/features/assets/AssetModal.svelte` |
| Backend classification PATCH semantics | `backend/app/services/assets/crud.py` |
| BRIM routes and final duplicate endpoint | `backend/app/api/v1/brokers/` |
| BRIM DTOs and positive fake-ID range | `backend/app/schemas/brim.py` |
| Local candidate matching | `backend/app/services/brim/brim_provider.py` |
| Generic CSV parser | `backend/app/services/brim_providers/broker_generic_csv/plugin.py` |
| Bulk handoff, stable drafts, and display sorting | `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` |
| Bulk issue mapping and chronological comparator | `frontend/src/lib/features/transactions/bulk/bulkDisplay.ts` |
| Sorted visible-row navigation | `frontend/src/lib/components/table/DataTable.svelte` |
| Where the state lives, notices, rows not offered (developer guide) | `mkdocs_src/docs/developer/frontend/components/features/import-wizard/modules.md`, `mkdocs_src/docs/developer/frontend/components/features/import-wizard/notices.md`, `mkdocs_src/docs/developer/frontend/components/features/import-wizard/review-rows.md` |
| Import wizard developer guide | `mkdocs_src/docs/developer/frontend/components/features/import-wizard.md` |
| Generic CSV developer guide | `mkdocs_src/docs/developer/backend/brim/generic_csv.md` |
