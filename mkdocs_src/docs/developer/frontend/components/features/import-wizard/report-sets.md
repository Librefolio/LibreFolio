# 🧺 Report sets {: #report-sets }

A **report-set plugin** (non-empty `report_roles`; Danske Bank and Crédit Agricole) imports several exports of one bank
as one. The files uploaded together for a broker and recognised by the plugin form a **set**, the backend combines them
into one **combined file**, and the [Import Wizard](../import-wizard.md) parses that file.

The user can read a set another way — with another report-set plugin, or some or all of its files alone — and the
wizard remembers how each file was read at the last analysis ([How a set is read](set-reading.md#set-read-as)).

The backend half — roles, `/sets/preview`, `/sets/combine` and the originals they leave out (`exclude_file_ids`),
truth points, the history start (H0) and `/gap-fix` — is in
[BRIM Plugin Guide → Multi-report plugins](../../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets).

```mermaid
flowchart LR
    U[upload: missing export] --> S[select: set card]
    S --> A[analyze: combine, parse]
    A --> R[review: rows before H0]
    R --> G[gapFix: align with the bank]
```

| Step | Page |
|---|---|
| `upload` | [The missing export](#step-upload-the-missing-export) |
| `select` | [The report set card](report-set-card.md), [How a set is read](set-reading.md) |
| `analyze` | [Combine, then parse](#set-analysis) |
| `review` | [Rows before H0](#rows-before-history) |
| `gapFix` | [Step `gapFix`](gap-fix.md) |
| Files page | [Badges in `FilesTable`](#report-set-badges) |

---

## 🧠 The pure modules

The decisions live in two pure modules, tested without the component (`./dev.py test front-transaction tx-unit`); the
wizard keeps the reactive state and the server calls:

- `lib/features/transactions/import/importReportSets.ts` — grouping, how a set is read (the choices the card offers,
  the memory of the last analysis, the set request), selection, analysis units, the card's timeline and the FilesTable
  badges;
- `lib/features/transactions/import/gapFixModel.ts` — the gap-fix requests and the view of the `gapFix` step
  ([Step `gapFix`](gap-fix.md#gapfix-step)).

The choices are `PluginChoice` objects, `{code, name}`: the name comes from the catalogue, else the code.

### 🧩 Grouping and selection

- **`setPluginFor(file, plugins, override?)`** — the report-set plugin a file joins: the first plugin of its
  `compatible_plugins` (already in priority order) that declares roles, even when a generic plugin could read the file
  too.
    - An override wins: a report-set plugin puts the file in that set, any other plugin makes it a single file, and
      `''` a single file with no plugin (removed from its set); `null` and `undefined` mean no choice.
    - `null` for a combined file, for a file without `batch_id` and for a failed original (`status === 'failed'`),
      whatever the override: a failed original is never a member, as in `collect_members` on the server.
- **`groupBrokerFiles(brokerId, files, plugins, overrides?)`** — `{sets, singles}` of one broker: one
  `ReportSetGroup` per plugin and `batch_id` (key `set:<broker>:<plugin>:<batch>`), newest first; combined files are in
  neither list. `overrides` maps a file id to its choice, read by `setPluginFor` (the wizard passes
  `choicesFor(brokerId)`).
- **`setSelectionState(set, selectedIds)`** — `all`, `some` or `none`.
- **`buildParseUnits(selected, sets)`** — the analysis units: the selected files of a set, read with the set's plugin,
  become **one** `set` unit; every other file is a `file` unit.
- **`setBlocksAnalysis(set, selectedIds, state?)`** — whether a set holds the analysis back:
    - `false` when none of its files is selected;
    - `true` when only some are, whatever the preview says
      ([A set selected only in part blocks](report-set-card.md#partly-selected-set));
    - when all are, `true` until the preview is ready and says `complete: true` — while it is still loading, failed,
      or says `complete: false`.
- **`combinedFileForSet(set, files)`** — the newest combined file of the same broker, batch and plugin whose live
  originals (its `derived_from` refs not marked `deleted`) are exactly the set's members, or `null`. A combined file
  built before a member was left out, or before one was added, belongs to another membership; an original deleted
  after the combine keeps the set analysed.

### 🕰️ The card's timeline {: #set-timeline-model }

**`buildSetTimeline(preview, roleOrder)`** builds the card's timeline ([The timeline](report-set-card.md#timeline)),
`null` when no member has a coverage:

- `rows` — one per role that has bars, in `roleOrder`, with a bar per coverage entry, ordered by start then end and
  carrying the file's `rows` (`null` when unknown);
- each row's `gaps` — walking the bars by start and keeping the furthest end reached `e`, a bar starting after `e + 1`
  opens a gap from `e + 1` to the eve of its start; never before the first bar or after the last;
- `history` — from H0 to the later of H0 and `history_end` (an opening correction, dated the eve of H0, may be the
  history's last transaction), with `count` (`history_count`, else 0); `null` without H0;
- the span (`start`, `end`) includes the history's end; every bar, gap and history is placed in percentages of it.

### 🔀 Reading choices and requests

- **`rememberedChoices(files, plugins)`** — the memory of the last analysis: file id → choice, for the originals an
  analysis spoke about ([The memory of the last analysis](set-reading.md#set-memory)).
- **`setPluginChoices(set, plugins)`** — **Read as**: the report-set plugins that read every member (in each member's
  `compatible_plugins`), the set's own first.
- **`readAlonePlugins(file, plugins, brokerDefault?)`** — **Read alone with**: the file's single-file plugins (its
  `compatible_plugins` that declare no roles) in that order, the broker's default first when it is one of them; `[]`
  for a file only report-set plugins read.
- **`otherSetPlugins(file, setPluginCode, plugins)`** — the other report-set plugins that read the file (the
  *also recognised* note).
- **`defaultPluginNote(set, brokerDefault, plugins)`** — the broker's default plugin when it is not the set's plugin
  and reads at least one member (the *default plugin* note), else `null`.
- **`setRequest(set, files)`** — the body of `/sets/preview` and `/sets/combine`:
  `{broker_id, plugin_code, batch_id, exclude_file_ids}`. `exclude_file_ids` are the originals of the same broker and
  batch that the set's plugin reads, that are not failed and not members: read alone, or removed from the set. The
  wizard sends it for the preview and the combine, `FilesTable` for the preview.
- **`setsOfFiles(files, plugins)`, `fileSetBadges(file, ctx)`** — the FilesTable badges
  ([below](#report-set-badges)); `setsOfFiles` groups with the memory, `rememberedChoices`.

---

## ⬆️ Step `upload`: the missing export {: #step-upload-the-missing-export }

The wizard uploads its files only on **Next** (`goNext` → `uploadAllPendingFiles`), so a file's role is unknown before
that. One `batch_id` per wizard session (`uploadBatchId`, regenerated in `resetState`) lets a file dropped later in the
session join the same set. It comes from `generateUUID()` rather than `crypto.randomUUID()`, which only exists in a
secure context, and a self-hosted LibreFolio may be served over plain HTTP.

After the upload and the [default-plugin check](broker-mismatch.md#broker-mismatch), `collectStep1SetWarnings()`
groups the session's uploaded files with `groupBrokerFiles` and runs `POST /sets/preview` for each set.

- When a set is incomplete, the wizard **stays on `upload`** with one `import-wizard-step1-set-warning` per missing
  role (`data-plugin-code`, `data-role`): plugin, role, extensions, the period from `missing`, and the plugin's
  `docs_url`.
- A file dropped now joins the same set.
- A second **Next** without new files goes on to `select`, where the set shows as incomplete.

## 🧠 Step `analyze`: combine, then parse {: #set-analysis }

`initParseResults()` turns each unit into one row. A set's row (`ParsedFileResult.set`) is labelled
*Set of ‹date› · combined (N files)*, with the member names below it (`parse-row-set`).

`parseResultInPlace()` first calls `POST /sets/combine` with the unit's `excludeFileIds` — the backend reuses a combined
file of exactly these members — then parses the combined file with the set's plugin. The row's `fileId` starts as the
set key and becomes the combined file's id. A combine or parse error lands on that row only; the other rows go on.

`ParseDetailModal` ([Per-file parse stats](parse-stats.md)) adds, for a set, the **Matching securities ↔ cash**
section (`parse-detail-pairing`, whose `data-pair` … `data-excluded` attributes keep the counts of `summary.outcomes`):

- the member names;
- the five outcomes as chips `parse-detail-pairing-outcome` (`data-outcome`, `data-count`), always in the order
  `pair`, `standalone`, `summarized`, `deferred`, `excluded`, those at zero dimmed;
- when `summary.reasons` has entries, the table `parse-detail-pairing-reasons` (Reason, Rows), one row
  `parse-detail-pairing-reason` (`data-reason`, `data-count`) per reason, labelled through
  `importWizard.reportSet.reason.<code>`;
- **Preview the combined file** (`parse-detail-preview-combined`), a button present only when the modal gets
  `onPreview`: the wizard passes one that opens the file preview on the row's `fileId`, which for a set is the combined
  file;
- **Download the combined file** (`parse-detail-download-combined`), a link to
  `/api/v1/brokers/import/files/{file_id}/download`.

## 👀 Step `review`: rows before H0 {: #rows-before-history }

The parse of a combined file returns `history_start` (H0). `isBeforeHistory()` (`importRowState.ts`) is true for a row
dated **strictly** before it: a row dated H0 is inside the history, and the duplicate check judges it. Earlier rows are
already represented in LibreFolio:

- `buildMergedTransactions` creates them deselected, an `$effect` keeps them so, and `shouldAutoSelectOnRecheck` never
  selects them again;
- they stay out of the Corrections step and of the cross-file duplicate groups: with two sets of one broker imported
  together, the hidden rows of one set repeat rows of the other;
- the review hides them behind `import-wizard-before-history-count` (`data-count`) and its toggle
  `import-wizard-before-history-toggle`;
- shown, they are dimmed, with the *Already in LibreFolio* badge and a disabled checkbox; they never count in the
  totals nor reach `buildFinalTxList()`.

Their status, `before_history`, sits in the [status reference](duplicates.md#status-reference) beside the duplicate
statuses.

## 🏷️ Badges in `FilesTable` {: #report-set-badges }

`FilesTable.svelte` serves both the Files page and a broker's **Uploaded Reports** modal
(`BrokerImportFilesModal.svelte`). For `type === 'brim'` it adds the **Report set** column (`reportSet`), rendered by
`FileSetBadges.svelte` (`file-set-badge`, `data-kind`). The logic is pure:

- `setsOfFiles(files, plugins)` maps each member to its set, running `groupBrokerFiles` broker by broker with that
  broker's `rememberedChoices` as overrides (a file without a broker belongs to none). A file left out of an analysed
  set, or analysed alone, gets no `set` badge.
- `fileSetBadges(file, {sets, files, previews})` returns, in a fixed order, `combined` (with the names in
  `derived_from` and the deleted ones), `stale` (`combine_is_stale`), `usedInCombined` (a non-empty `combined_into`),
  `set` (with the set's date) and `incomplete` (with the missing roles).
- `incomplete` needs the set's preview ready and saying `complete: false`: it never shows while the preview loads,
  after it failed, or when the set has an up-to-date combined file (`combinedFileForSet`: of exactly its members).

The plugin catalogue is read once (the cache shared with `ImportPluginSelect`), and each set's preview is requested
once per list of members, with `setRequest`, so the server leaves out the same originals as the memory. A failed
request only leaves the `incomplete` badge out.

The table's other columns and actions, among them the `can_delete` gate on **Delete** (both types) and the
**Visibility** column of `type === 'static'`, are in [FilesTable](../../core-ui/file-upload.md#filestable).
