# 🔀 How a set is read {: #set-read-as }

Detection decides first: a file joins the set of the first report-set plugin that recognises it (`setPluginFor`
without override). The user can change that from the [report set card](report-set-card.md). The card only asks: the
[Import Wizard](../import-wizard.md) owns the choices.

```mermaid
flowchart LR
    C[ReportSetCard] -- onReadAs / onReadAlone / onRemoveFromSet --> W[wizard commands]
    W --> O[filePluginOverrides]
    M[rememberedChoices] --> CF[choicesFor]
    O --> CF
    CF --> G[groupBrokerFiles + pickBestPlugin]
```

---

## 🃏 The card

`ReportSetCard` takes, for the reading choices, `plugins` (the catalogue), `brokerDefaultPlugin` (the broker's
`default_import_plugin`, or `null`), `onReadAs(code | null)`, `onReadAlone(fileId, code)` and
`onRemoveFromSet(fileId)`.

**Read as** is LibreFolio's own select — a `compact` `SimpleSelect`, not the browser's native `<select>` — in the
header, so a folded card shows it too. `report-set-read-as` wraps it, its trigger is `report-set-read-as-button` and
its list `report-set-read-as-dropdown`.

- Its value is the set's plugin; its options are `setPluginChoices(set, plugins)`, each
  `report-set-read-as-option-<plugin_code>`, the one detection picks for the set's first member labelled *(detected)*.
- Then *Read the files one by one*, `report-set-read-as-option-one-by-one`, whose value is the sentinel
  `__one_by_one__` (`ONE_BY_ONE`), a value no plugin code can take: to the select, `''` — its default value — means
  «nothing chosen».
- A choice calls `onReadAs(code)`, or `onReadAs(null)` for the sentinel.

**The row menu** of the role tables adds, after Preview:

- one action `read-alone-<code>` per plugin that `readAlonePlugins` gives for at least one member (testid
  `context-menu-action-read-alone-<code>`, label *Read alone with ‹plugin›*), visible only on the rows of the files
  that plugin reads; it calls `onReadAlone(fileId, code)`;
- then `remove-from-set` (`context-menu-action-remove-from-set`, *Remove from the set*), which calls
  `onRemoveFromSet(fileId)`;
- then Delete.

**The notes**, in the body of an open card, as plain text:

- `report-set-default-note` (`data-default-plugin`) when `defaultPluginNote()` is not `null`: the set is read as the
  set, not with the broker's default plugin, and *Read as* or a file's ⋮ menu changes that;
- one `report-set-also-recognised` per member for which `otherSetPlugins` finds plugins (`data-file-id`,
  `data-plugins`: their codes, comma-separated), naming them.

The labels are
`importWizard.reportSet.{readAs, readAsOneByOne, detected, readAloneWith, removeFromSet, defaultPluginNote, alsoRecognisedBy}`.

## 🧭 The wizard's commands

This session's choices live in `filePluginOverrides` (file id → choice), which `resetState()` clears when the wizard
closes.

**`readSetAs(set, code)`** changes how the members are read, never whether they are selected. It records a choice for
every member, and `selectedFiles` keeps the same files, each selected member with its new plugin.

- With a report-set plugin, every member's choice is that plugin, so the set moves to that plugin's key.
- With `null`, each member's choice is its first `readAlonePlugins` entry — the broker's default when it reads the
  file — or `''` when it has none: the members leave the set as single files, ticked or not as they were.
- A selected member with `''` has no plugin: its `ImportPluginSelect` shows *Select plugin…* and still offers its
  `compatible_plugins`, the set's plugin included, and **Parse** waits until it has one (`step2CanParse`).

**`readFileAlone(fileId, code)`**: the file gets `code`, and only its plugin changes. Selected, it stays selected with
`code`; unselected, it stays unselected, and `pickBestPlugin` gives it `code` when it is ticked.

**`removeFileFromSet(fileId)`**: the file gets `''` (out of its set, with no plugin, waiting for a new choice), and
again only its plugin changes.

- Selected, it stays selected with `pluginCode: ''`, like a member that `readSetAs(set, null)` leaves with no plugin
  (*Select plugin…*, its `compatible_plugins` offered, the set's plugin included; **Parse** waits).
- Unselected, it stays unselected, and `pickBestPlugin` gives it `''` when it is ticked.
- No single-file plugin is picked for it, even one that reads the file: taking a file out of a set says «not with this
  plugin», not «not at all», and the next plugin is the user's choice.

**None of these commands changes the selection.** `readSetAs`, `readFileAlone` and `removeFileFromSet`, like a plugin
choice (`updateFilePlugin`), map `selectedFiles`, changing the `pluginCode` of the files they target, and never add or
drop a file. The same rule holds for every report-set plugin
([BRIM Plugin Guide → The set and its API](../../../../architecture/patterns/brim_plugin_guide/report_sets.md#the-set-and-its-api)).

**Back into the set.** A file out of its set is a single file, in the broker's table (headed **Other files of this
broker** while the broker has a set), selected or not as it was.

- Selected, it has its `ImportPluginSelect`; unselected (a file of a set that was not selected, say), its plugin
  column shows `—` until the user ticks it.
- Choosing the set's plugin in the select goes through `updateFilePlugin`, and the file is a member again.
- After `readSetAs(set, null)` the set is re-formed this way, file by file. The first member given the set's plugin
  brings back the set — same broker, plugin and batch, so the same key — and its card, holding that file only and
  incomplete while a role it needs is out; each next member joins it.

## 🧮 Choices, grouping and previews

`choicesFor(brokerId)` lays this session's choices over the memory of the last analysis (`rememberedByBroker`:
`rememberedChoices` per broker, [below](#set-memory)). The grouping (`brokerSetGroups`, through `groupBrokerFiles`) and
`pickBestPlugin` read it: before any detection, `pickBestPlugin` gives a chosen set's plugin, a chosen single-file
plugin, or `''`.

**The previews follow the members.** A preview entry (`SetPreviewEntry`) keeps, beside the set's key, the members it
was asked for (`memberSignature`: the sorted file ids), and `previewSet` sends `setRequest(set, brokerFiles)`, so the
server reads the same membership.

- After each choice, and after a member is deleted, `refreshChangedSetPreviews()` re-reads the previews whose members
  differ from the set's; selecting a set with `toggleSetSelection` does the same for that set.
- A file the set needs, once taken out, makes the set incomplete, and it blocks **Parse** like any incomplete set.
- `initParseResults()` keeps each set unit's `excludeFileIds` (`ParsedSetInfo`), which the combine sends
  ([Step `analyze`](report-sets.md#set-analysis)).

---

## 💾 The memory of the last analysis {: #set-memory }

No field records how a file was read: `rememberedChoices(files, plugins)` reads it back from what the server already
saves at analysis, and nothing is remembered while files are only uploaded.

For each original with a `batch_id`, three kinds of events count; their names are those of the docstring of
`rememberedChoices` in `importReportSets.ts`. The combined files that count are those of the same
broker and batch with `status === 'parsed'`, a report-set `parsed_plugin_code` and a readable `processed_at`.

| Event | When | Choice | At |
|---|---|---|---|
| **E1, member** | a counted combined file lists the file among its live `derived_from` refs (not `deleted`) | its `parsed_plugin_code` | the combined file's `processed_at` |
| **E2, alone** | the file itself has `status === 'parsed'` and a single-file `parsed_plugin_code` | that plugin | the file's `processed_at` |
| **E3, left out** | a counted combined file does not list it, although its plugin is in the file's `compatible_plugins` and the file's `uploaded_at` is not later than the combined file's: the file was there when the combined file was built | `''` | the combined file's `processed_at` |

Which event wins:

1. the newest *member* event, when it is newer than every *alone* and *left out* event;
2. otherwise an *alone* event at least as new as the newest *member* event gives its plugin: a lone parse and a set
   analysis that left the file out agree, both put it out of the set;
3. otherwise a *left out* event gives `''`;
4. with no event the file has no entry, and detection decides.

A reopened wizard therefore shows a set with the files it was analysed with and its plugin, a file analysed alone with
its plugin, and a file left out of an analysed set as a single file with no plugin. The user changes that with the
same commands, and the next analysis becomes the new memory.

`setsOfFiles` applies the memory too, so the FilesTable badges follow it
([Badges in `FilesTable`](report-sets.md#report-set-badges)).

!!! example "A file read alone, then the set analysed again"

    A set of three files is analysed on day 1: each file has a *member* event at day 1. On day 2 the user reads
    file B alone and parses it: B has an *alone* event at day 2, newer than its *member* event. Reopened, the wizard
    shows the set with A and C, and B as a single file with its own plugin.
