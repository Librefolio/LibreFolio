# 🗂️ Step `select`: `ReportSetCard.svelte`

In step `select` of the [Import Wizard](../import-wizard.md), each broker panel shows one `ReportSetCard` per
[report set](report-sets.md#report-sets) above its table, which keeps only the single files. When the broker has at
least one set, that table is headed **Other files of this broker** (`import-wizard-other-files-<brokerId>`, absent for
a broker without sets).

The sets uploaded in this session are selected and open; older sets stay listed, unselected. Every set's preview runs
in the background. Which plugin reads a set, and which files it holds, is the user's choice:
[How a set is read](set-reading.md#set-read-as).

---

## 📂 Panels and paging

`loadBrokerFiles()`, run when the wizard enters `select`, decides which broker panels start expanded
(`expandedBrokers`):

- after an upload in this session, only the brokers that received one of the uploaded files;
- when the user went on without uploading anything, every broker that has stored files.

The other panels stay collapsed behind their header (`import-wizard-broker-toggle-<brokerId>`, `toggleBrokerExpand`),
which still shows how many sets and files they hold.

Each broker's table of single files pages at five rows (`defaultPageSize={5}`, page sizes 5 / 10 / 25 / 50 / 100 /
All). Its pager appears only when the broker has more than five single files (`enablePagination` and
`alwaysShowPagination` are both `singles.length > 5`). The page size the user picks is remembered per broker through
the table's `storageKey` (`import-wizard-files-<brokerId>`).

## ✅ Selecting sets and files

**A set is selected or deselected as a whole** (`toggleSetSelection`). When it selects a set whose preview was asked
for other members, it previews it again. Its members take the set's plugin.

**`pickBestPlugin`** returns the choice in force first, then asks `setPluginFor`. For a single file it then takes:

1. the broker's `default_import_plugin` when the file's `compatible_plugins` include it;
2. else the first of them (the backend sorts them by `detection_priority`, best first);
3. when no plugin recognised the file, the broker's default anyway, `''` when the broker has none.

**The single files** are ticked one by one in the broker's `DataTable`. `handleSelectionChange` drops from
`selectedFiles` the single files the table has unticked (a set's members are not in the table, and keep their
selection) and adds a file the user just ticked with `pickBestPlugin`.

**The Plugin column** shows `—` for a file that is not selected. A selected file gets an `ImportPluginSelect` that
holds its `pluginCode` (*Select plugin…*, `importWizard.selectPlugin`, while it is `''`) and offers its
`compatible_plugins`, report-set plugins included (the whole catalogue when the list is empty). A choice goes through
`updateFilePlugin`.

**Parse needs a plugin on every selected file** (`step2CanParse`): until then it is disabled, with the
`importWizard.pluginRequired` hint — or the `import-wizard-set-blocks` hint, which comes first while a selected set
blocks ([Blocking the analysis](#blocking-the-analysis)).

!!! note "The table remounts when its files change"

    The table reads the selection only when it mounts (`initialSelectedIds`, read in `untrack`), so it sits in a
    `{#key}` on its files' ids and remounts whenever a file joins or leaves it. A file arriving from a set keeps its
    tick, and a click on another row cannot drop it.

    Without the remount, such a file would be selected with its box clear, and the next click on another box would
    emit a selection without it. `DataTable` emits `onSelectionChange` only on user actions, never when it mounts, so
    the remount leaves the wizard's selection as it is.

**Parse (n)** counts analysis units: a set counts once.

## 🃏 The card

The card is `report-set-card`, with:

- `data-set-key`, `data-batch-id`, `data-plugin-code`;
- `data-set-status`: `loading`, `complete`, `incomplete` or `error`;
- `data-selected`, and `data-analysed`, true when `combinedFileForSet` finds a parsed combined file of exactly its
  members.

It has the **Read as** select in its header and, in its body, the reading notes (both in
[How a set is read](set-reading.md#set-read-as)). Then, top to bottom:

- **per role**: its localised name (`importWizard.reportSet.roleName.<code>`, else the plugin's `description`), its
  extensions and `max_history`, then the role's files in a table ([The role tables](#role-tables));
- **per missing role**: the period and **Upload the missing file** (`report-set-upload-missing`);
- **the files no role recognises**, apart (`report-set-unrecognised`, `data-file-id`);
- **the timeline** ([The timeline](#timeline));
- **the preview's warnings** (`report-set-warning`, `data-code`);
- **the history note** (`report-set-history`, `data-kind` `first` or `later`).

**Upload the missing file** uploads with the same broker and `batch_id`, then re-reads the broker's files and the
preview of the set as it now stands: the set before the upload would name the new file as left out. It selects the new
file when the set was selected.

Everything is plain Svelte text: file names and plugin notices are data.

## 📋 The role tables {: #role-tables }

Each role with files gets a shared `DataTable` inside `report-set-role-table` (`data-role`), with body rows
`tr[data-row-id=<file_id>]` and the columns **File**, **Period** (the earliest start → the latest end of the file's
coverage entries) and **Rows**. The rows are ordered by that start, then by filename in natural order; files without
coverage come last.

The row menu (⋮ `row-actions-<file_id>`) holds `context-menu-action-preview`, the reading actions
`context-menu-action-read-alone-<code>` and `context-menu-action-remove-from-set`
([How a set is read](set-reading.md#set-read-as)), and `context-menu-action-delete`; a double click previews the file.

Sorting, filters, pagination and row selection are off: the set is chosen whole with `report-set-select`, and its
files keep their period order.

## 🕰️ The timeline {: #timeline }

`report-set-timeline` is built by `buildSetTimeline` ([The card's timeline](report-sets.md#set-timeline-model)):

- one row per role, where each coverage entry is a bar `report-set-timeline-bar` (`data-role`, `data-file-id`,
  `data-start`, `data-end`, `data-rows` — empty when unknown);
- the days no file of the role covers between two of its files are a dashed gap `report-set-timeline-gap`
  (`data-role`, `data-start`, `data-end`);
- the last row, labelled *LibreFolio* and present only with an H0, is the history LibreFolio already holds:
  `report-set-timeline-history` (`data-start` = H0, `data-end` = the history's last day, `data-count`).

Each bar, gap and history sits in a `Tooltip` — after 200 ms of hover, or at once on a click — with its period and:

- for a file, its role, name and rows (when known);
- for a gap, that no export of the role covers those days;
- for the history, how many transactions LibreFolio holds.

The legend `report-set-timeline-legend` has a `report-set-timeline-legend-item` per kind: `data-kind="file"` always,
`history` and `gap` only when the timeline has some.

**The grid** has three columns — role label | bars | period — shared by every row, so the bars of all rows start and
end at the same point.

- The label column is `fit-content(40%)`: as wide as the longest role name, it wraps only past 40% of the timeline's
  width, so a long name such as *Securities transactions* is shown whole on desktop.
- Each label is a `report-set-timeline-label` with `data-role`: the role code, `history` for the LibreFolio row.
- The bars take `minmax(0,1fr)`, and the period column (`max-content`) holds each row's overall span — first start →
  furthest end — or the history's.
- The date header (the span's first and last day) sits in the bar column, and the legend starts there too, spanning
  the period column.

## 🚧 Blocking the analysis {: #blocking-the-analysis }

While a selected set blocks (`blockingSets`: the sets for which `setBlocksAnalysis` is true), **Parse**
(`import-wizard-parse`) is disabled (`step2CanParse`). The `import-wizard-set-blocks` hint gives the reason in
`data-reason`:

- `partly-selected` (`importWizard.reportSet.partlySelectedBlocks`) while at least one set is selected only in part
  (`partlySelectedSets`); this reason comes first;
- else `incomplete` (`importWizard.reportSet.incompleteBlocks`): a wholly selected set whose preview is not ready and
  complete (still loading, failed, or `complete: false`).

The card has no command of its own to leave a set out: the user deselects it with its checkbox, `report-set-select` —
what the `incomplete` hint asks for, beside uploading the missing file — and the other files go on.

### ➗ A set selected only in part blocks {: #partly-selected-set }

`setBlocksAnalysis` is true for `some`, whatever the preview says. `buildParseUnits` would put only the selected
members in the set's unit, but `setRequest` leaves out only the files that are not members, so the preview and the
combine would read the whole set, its deselected members included.

The set's checkbox resolves it. `toggleSetSelection` deselects every member from `all` or `some` and selects them all
from `none`. So from `some`, where the box shows a dash, one click deselects the set and a second one selects it whole.

The card's `selectionState` action writes both `checked` and `indeterminate` on every change of `selection`. A plain
`checked={selection === 'all'}` would not do: from `some` to `none` its value stays `false`, Svelte does not write it
again, and the tick the browser draws on the click would outlive the wizard's answer.

Nothing selects the set for the user: no command ticks or unticks a file ([How a set is read](set-reading.md#set-read-as)).

!!! example "How a set ends up selected in part"

    A selected file goes back into a deselected set. `removeFileFromSet` on a member (the file keeps its tick), then
    the set deselected with `report-set-select`, then the set's plugin chosen again in that file's
    `ImportPluginSelect`: the card reads `data-selected="some"`.
