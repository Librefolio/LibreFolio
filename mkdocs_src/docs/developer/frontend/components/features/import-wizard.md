# 🧭 Import Wizard

The **Import Wizard** (`ImportWizardModal.svelte`) drives the broker import: the user uploads one or more broker
files, the backend BRIM plugin parses each into draft transactions, and the wizard lets the user review, deduplicate
and stage them before they land in the `TransactionBulkModal` editor.

The modal owns the merged rows and the merge, and wires the rest: the step machine, the review and the hand-over to
the editor each live in a module beside it ([Where the wizard's state lives](import-wizard/modules.md)). Each step's
markup is a component that reads that state as props, writes back only what it binds, and calls the handlers it is given:

- `UploadStep`, `SelectFilesStep`, `AnalyzeStep`, `DuplicatesStep`, `ReviewStep`, and the `WizardFooter` (each step's
  Back, Continue and Import buttons);
- `WizardStepper` (the bar of the steps), `AssetGroupStep` (step `assets`), `FixFlaggedStep` (step `fix`) and
  `GapFixStep` (step `gapFix`)
  ([Step components](import-wizard/step-components.md), [Step `gapFix`](import-wizard/gap-fix.md)).

They all live in `frontend/src/lib/features/transactions/import/`, with the types they share in `wizardTypes.ts`
(`StepId` among them).

---

## 🪜 Wizard flow {: #wizard-flow }

The stepper is a **conditional state machine**, not an index. `StepId` is a union of eight ids and `STEP_DEFS`
(`wizardSteps.svelte.ts`) holds their canonical order. Four of them are skipped when they have nothing to do, so `currentStepId` is never a number and
there is nothing to renumber when a step is added.

```mermaid
flowchart LR
    U[upload] --> S[select] --> A[analyze]
    A --> AS([assets]) --> F([fix]) --> D([duplicates]) --> R[review]
    R -- Import --> G([gapFix]) --> B[Bulk editor]
```

The rounded steps appear only when they have something to do.

| # | `StepId` | Always shown | Purpose |
|---|---|---|---|
| 1 | `upload` | ✅ | Pick the broker, drop one or more files. A file that its broker's default import plugin cannot read raises a [prompt](import-wizard/broker-mismatch.md) right after the upload. |
| 2 | `select` | ✅ | Pick which of the broker's stored files to parse and, per file, which BRIM plugin reads it. A [report set](import-wizard/report-sets.md) is one card, above the table of the broker's other files. |
| 3 | `analyze` | ✅ | Parse each file (backend), show [per-file stats](import-wizard/parse-stats.md) via `ParseDetailModal`. A report set is combined first, then its combined file is parsed. |
| — | `assets` | ⚪ conditional | **Unify assets** — decide how many distinct instruments the files actually describe (`AssetGroupStep`). |
| — | `fix` | ⚪ conditional | **Corrections** — retype rows the plugin flagged as incomplete (`FixFlaggedStep`). |
| — | `duplicates` | ⚪ conditional | **[Batch Duplicate Resolver](import-wizard/duplicates.md#batch-duplicate-resolver)** — arbitrate cross-file twins. |
| 4 | `review` | ✅ | Final grid, asset resolution against the DB, then hand off to `TransactionBulkModal`. |
| — | `gapFix` | ⚪ conditional | **Align with the bank** — report sets only: the bank's truth points against what LibreFolio will hold, and the `gap_fix` corrections that close the difference (`GapFixStep`). |

### 🎚️ What makes a step appear

`stepIsActive(id)` in the step machine is the single source of truth. `enterNextActiveStep()` walks forward and lands on
the first step that returns `true`, so auto-skip is a property of the predicate, not a special case in the navigation.
The modal gives the machine what each conditional step has to show:

```ts
hasContent: {
    assets: () => grouping.groups.some((g) => g.members.length > 1 || g.state === 'proposed'),
    fix: () => fixStepRows.length > 0,
    duplicates: () => duplicateGroups.length > 0,
    gapFix: () => gapFixView !== null,
},
```

`gapFix` is the exception to the walk: `enterNextActiveStep()` never reaches it, because `review` is always active and
comes first. Only `handleImport()` — the review's **Import N transactions** — enters it, and only when the gap-fix has
something to show ([Step `gapFix`](import-wizard/gap-fix.md#gapfix-step)).

!!! warning "Database collisions do **not** open the `duplicates` step"

    That step exists for the one decision only the user can make: which copy to keep when the same movement appears in
    two of the files being imported *together*. A row that collides with something already stored needs no arbitration
    here: it simply reaches `review` deselected.

`visibleSteps` keeps the **current** step in the progress bar even when its reason to exist disappears
mid-interaction: a user who resolves the last flagged row should not watch the step they are standing on vanish from
under them.

### ⚠️ Why `assets` precedes `fix`

This ordering is load-bearing, and the code says so at the top of `wizardSteps.svelte.ts`. `analysisAssets`, the list behind the asset
picker of the correction step, is **derived from `assetResolutions`**. Because `fakeRemap` is per-file, the same bond
read from two files would produce two resolutions: that picker would show **two indistinguishable entries for one
security**, and half the corrected rows would attach to half the instrument, invisibly.

Unifying first makes that choice unambiguous and asks it once. Inverting the order would force every choice made in
`fix` to be migrated or asked again after the merge.

!!! note "The grouping is folded into the merge, not bolted next to it"

    `applyAssetGrouping()` (`assetGroupingState.svelte.ts`) runs inside `mergeAllTransactions()`, after the per-file loop and **before**
    `rebuildDuplicateGroups()`. It rewrites `tx.asset_id` onto the group representative and drops the absorbed
    entries from `assetMap`. Three consequences follow: the correction picker shows one entry per security,
    cross-file duplicates match (the dedup signature includes asset identity), and the final import needs no
    translation table because the links are already rewritten.

---

## 📚 Sub-pages

- 🧭 **[Broker mismatch](import-wizard/broker-mismatch.md)** — the prompt of step `upload` for a file in the wrong
  broker.
- 🧱 **[Where the wizard's state lives](import-wizard/modules.md)** — the flows, the pure modules and the column
  factories next to the modal.
- 🗣️ **[Notices and evidence tables](import-wizard/notices.md)** — how the plugins' notices and tables are worded by code.
- 📋 **[Rows the review does not offer](import-wizard/review-rows.md)** — before opening, before history, represented
  without an account export, neutral legs.
- 🧩 **[Step components](import-wizard/step-components.md)** — `AssetGroupStep`, `FixFlaggedStep`, `ImportAssetPicker`
  and the review's linked charges.
- 🧺 **[Report sets](import-wizard/report-sets.md)** — several exports of one bank imported as one: the pure modules,
  upload, analysis, review and the FilesTable badges.
- 🗂️ **[The report set card](import-wizard/report-set-card.md)** — `ReportSetCard` in step `select`.
- 🔀 **[How a set is read](import-wizard/set-reading.md)** — the reading choices and the memory of the last analysis.
- 🏦 **[Step `gapFix`](import-wizard/gap-fix.md)** — align the import with the bank's truth points.
- 🧬 **[Duplicates](import-wizard/duplicates.md)** — duplicate detection, the Batch Duplicate Resolver and the N-way
  compare.
- 🧾 **[Per-file parse stats](import-wizard/parse-stats.md)** — `ParseDetailModal` and the warning/note counts.
- 🧑‍🏫 **[Onboarding guide](import-wizard/onboarding-guide.md)** — how the wizard drives the contextual import guide.

## 🔗 Linked charges in the review {: #review-linked-charges }

How the review step draws a charge under its parent is in
[Step components → `ReviewStep.svelte`](import-wizard/step-components.md#review-linked-charges).

---

## 🔗 Related

- **[Transaction Form](transaction-form.md)** — the single-item editor the wizard feeds.
- **[Transaction Staging State](../../state/transaction-draft.md)** — how staged rows become `PendingOp`s in the
  editor.
- **[BRIM Plugin Guide](../../../architecture/patterns/brim_plugin_guide/index.md)** — the backend side that parses each file
  and reports DB duplicates.
- **[Asset Identity](asset-identity.md)** — the similarity engine, identifier election and merge.
- **[DataTable](../core-ui/data-table/index.md)** — the grid reused by the resolver.
