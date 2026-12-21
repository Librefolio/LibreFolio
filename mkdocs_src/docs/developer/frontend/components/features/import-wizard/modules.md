# 🧱 Where the wizard's state lives

`ImportWizardModal.svelte` keeps the merged rows and the merge, and wires everything else to them. The rest sits in a
module next to it, under `lib/features/transactions/import/`: a **flow** keeps the state of one step or one job, a
**pure module** decides without touching the screen, a **column factory** builds the columns of one table.

The pattern is the same for every flow: `createXxx(deps)` returns an object of getters and functions, the modal passes
it what it owns as functions (`rows: () => mergedTransactions`), and the flow never imports the modal.

---

## 🧭 The flows

| Module | It keeps |
|---|---|
| `wizardSteps.svelte.ts` | The step machine: which steps are in the bar, Next, Back, a click on the bar, and the question before a close that would lose work |
| `wizardGuide.svelte.ts` | The wizard's side of the onboarding guide, which follows its steps until the rows are handed over |
| `uploadFlow.svelte.ts` | Step `upload`: the files picked, the broker of each, their upload, and the question asked when a broker's default plugin cannot read a file |
| `reportSetFlow.svelte.ts` | Step `select`: the files of each broker, which are ticked and with which plugin, and the [report sets](report-sets.md) they form |
| `parseEngine.svelte.ts` | Step `analyze`: one parse per file or set, in parallel, and the outcome of the whole analysis |
| `features/files/filePreview.svelte.ts` | The preview of a stored file, and its failure (shared with the Files page and a broker's import files) |
| `brokerEditing.svelte.ts` | The brokers as the wizard sees them, and the opening date that keeps rows out of an import |
| `assetGroupingState.svelte.ts` | Step `assets`: one resolution per security across the files, the user's partition of them, and the list the corrections step offers |
| `assetInspector.svelte.ts` | The asset opened for inspection from the `assets` or `review` step, and what a saved change refreshes |
| `assetResolution.svelte.ts` | Which archive asset each extracted security is: the choice by hand, the candidates, the merge of two archive assets |
| `identifierPrompt.svelte.ts` | The questions about the codes of a security: which leads on a new asset, whether a picked asset learns the report's identifier |
| `fixStep.svelte.ts` | Step `fix`: how each flagged row was settled, the snapshots that undo a correction, the rows the step lists |
| `duplicatesState.svelte.ts` | The duplicate groups, the resolver (which copy is kept) and the recheck against the database |
| `compareFlow.svelte.ts` | The side-by-side comparison: lot members, a pending duplicate, a parsed row against the stored one |
| `gapFixFlow.svelte.ts` | Step `gapFix`: the view of the last preparation, the corrections the user keeps, the call that builds them |
| `reviewState.svelte.ts` | Step `review`: the rows it shows and the ones a hand-over takes, why a row is left out, the counts, the columns and the ticks |
| `importHandOver.svelte.ts` | The review's **Import**: the last checks, then the `gapFix` step or the bulk editor |

!!! warning "A flow that keeps a snapshot resets it with the merge"

    A merge gives every row a new `index`. A flow that remembers rows by index (`fixStep`'s snapshots) must be reset
    when the files are merged again, or an undo puts the old merge's row on a row of the new one.

## 🧮 The pure modules

| Module | It decides |
|---|---|
| `importMerge.ts` | The parse results → one list of rows: each row's `index` (global) and `sourceIndex` (in its file), duplicate status, and the default selection |
| `importRowState.ts` | Whether a row is before its broker's opening, before the history a set holds, or [already represented](review-rows.md) |
| `importNeutralLegs.ts` | The rows paired with a neutral cash leg, and the selection that moves them together |
| `importPairs.ts` | The two legs of a currency conversion that the review shows as one row |
| `importDedup.ts`, `importDuplicateResolver.ts` | When two rows are the same movement, and which copy of a group is kept |
| `importChargeNames.ts`, `splitRowCharges.ts` | The charges tied to a row, and the split of one amount into a trade and its charges |
| `importReportSets.ts`, `gapFixModel.ts` | Which files form a set, and the pure half of the gap fix |
| `fixRowLifecycle.ts` | Which flagged rows the correction step owns |
| `importNotices.ts`, `parseFailure.ts` | The notices of a parse counted and grouped by severity, and a refusal worded in the UI language |
| `duplicateViews.ts` | How the duplicates step shows its groups: the panels by overlap tier, a group's title, colour and label |
| `defaultPluginCheck.ts` | Whether a file fits its broker's default plugin, and where it belongs if not |
| `requestConcurrency.ts` | A bounded number of requests at a time |

## 📋 The column factories

`uploadColumns.ts`, `brokerFileColumns.ts`, `analyzeColumns.ts`, `duplicateColumns.ts` and `reviewColumns.ts` receive
the translator and the state they read **as functions** and return the `ColumnDef`s of one table. The review's columns
read a context of sets and counters (`beforeHistoryIndices`, `representedNoAccountIndices`…) that `reviewState.svelte.ts`
builds, and write a tick back through `setRowSelected`.

## 🔗 Related

- 🧭 **[Import Wizard](../import-wizard.md)** — the steps and when each appears.
- 📋 **[Rows the review does not offer](review-rows.md)** and 🗣️ **[Notices and evidence tables](notices.md)**.
