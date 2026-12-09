# 🏦 Step `gapFix`: align with the bank {: #gapfix-step }

For a [report set](report-sets.md#report-sets) that brings the bank's truth points (checkpoints and verifications), the
last step of the [Import Wizard](../import-wizard.md) compares them with what LibreFolio will hold and proposes the
`gap_fix` corrections that close the difference. The backend side (`/gap-fix`) is in
[BRIM Plugin Guide → Multi-report plugins](../../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets); the
requests and the view are built by the pure module `gapFixModel.ts`.

```mermaid
flowchart TD
    I[Import N transactions] --> T{truth points?}
    T -- no --> E[hand off to the editor]
    T -- yes --> Q[POST /gap-fix per broker + plugin]
    Q --> S{something to show?}
    S -- no --> E
    S -- yes --> G[gapFix step] -- Continue --> E
```

---

## ⏱️ When it opens

`handleImport()` runs its usual checks first (asset candidates, the final duplicate recheck, the selection guard).
Then `truthSourcesOf(parseResults)` collects the parse results that carry checkpoints or verifications. With none, the
rows go straight to the editor, and `POST /gap-fix` is **never** called.

Otherwise `computeGapFixView()` sends one request per broker and plugin, one after the other, and stops if meanwhile
the wizard closed or its data or session changed.

When `gapFixHasSomethingToShow(view)` — a proposal, a verification with `ok: false`, or a failed request; notes alone,
such as `unresolved_asset`, do not count — the wizard opens `gapFix` with every proposal selected
(`defaultGapFixSelection`). Otherwise it hands off directly.

## 📨 The requests

`buildGapFixRequests` makes one request per broker and plugin, in the order of their first source. Two sources of one
broker and plugin — two sets imported together — make one request with the union of their truth points.

- `selection` is `buildFinalTxList()`, filtered on the request's broker;
- `pending_creates` is the editor's unsaved rows, filtered on the request's broker;
- `pending_delete_tx_ids` goes whole to every request.

## 🪪 The assets of the truth positions

`resolveTruthAssetId` maps each position's asset:

1. a real id stays as it is;
2. a plugin fake id goes to the global fake id of its file (`MergeResult.fakeRemapByFile`, which the wizard keeps after
   every merge);
3. then to the survivor of the asset unification (`representativeMap(assetGroups)`);
4. then to the `resolvedAssetId` of the user's resolution when there is one; otherwise the survivor stays, still fake.

A plugin fake id that **none of its file's rows used** is missing from the remap and comes back unchanged. Plugin and
global fake ids share one range, so looking it up among the globals could bind the position to another instrument. It
stays fake, and the backend leaves it out with an `unresolved_asset` note.

## 🗺️ The view

`buildGapFixView` makes one group per request (key `<broker>:<plugin>`), with its checkpoints (`<group>:cp:<i>`) and
their proposals (`<checkpoint>:p:<j>`), then its verifications (`<group>:v:<i>`).

- Each todo of the answer becomes an `ImportTodo` of its proposal (`tx_index` counts within the checkpoint), its
  message localised through `importWizard.reportSet.gapFix.todo.<reason_code>` because the backend writes it in
  English.
- `needsCost` marks a proposal with a blocker on `cost_basis_override`.
- A failed request is a group with its `error` and no rows.

---

## 🧩 `GapFixStep.svelte`

The step is controlled: the wizard owns `gapFixSelected`, and the step only asks. Its props:

- `view`, `selected`;
- `onToggle(key)` — flip one correction;
- `onSetSelected(keys, selected)` — keep or drop several in one update: the wizard passes `setGapFixProposals`, which
  assigns `gapFixSelected` once;
- `assetName` and `brokerName`.

The root `import-wizard-gapfix` carries `data-proposal-count` and `data-selected-count`, and ends with
`gapfix-info-hidden-titles` (a security that never moved cannot be seen).

Each group (`gapfix-group`, `data-broker-id`, `data-plugin-code`) is headed by its broker's name. A failed request
shows `gapfix-error` and nothing else; otherwise the group shows, top to bottom, the summary cards, the active point,
the commands and the table.

### 🃏 The summary cards

One button `gapfix-summary` per truth point (`data-key`, `data-kind` `opening` | `gap` | `verification`,
`data-as-of`, `aria-pressed`), in date order — on a shared date the checkpoint first — under a hint on what a click
does.

- **A checkpoint card** (also `data-proposals`, `data-positions` — the positions with a non-zero difference — and
  `data-notes`) shows its title (*Starting point · date* or *After the gap · date*), its non-zero cash differences
  through `CurrencyAmount` (masked by the privacy mode), and how many positions (when any), corrections and notes
  (when any).
- **A verification card** (also `data-ok`) shows its title (*End-of-period check · date*) and reads *Matches*, or
  *Does not match* with its non-zero differences.

### 🎯 The active point

A click makes a card the group's active point (one per group, none when the step opens), and a second click clears it.
The active point opens `gapfix-point-details` (`data-key`) with its full comparison.

- **A checkpoint** renders `gapfix-checkpoint` (`data-as-of`, `data-kind`): the LibreFolio / Bank / Difference table —
  `gapfix-cash-row` (`data-currency`, `data-difference`) through `CurrencyAmount`, `gapfix-position-row`
  (`data-asset-id`, `data-exactness`) with quantities through `maskableQuantity`, *at least* for `at_least` — then the
  explanation (`gapfix-explanation`) and its notes (`gapfix-note`, `data-code`, localised by code).
- **A verification** renders `gapfix-verification` (`data-as-of`, `data-ok`) and, when it does not hold, its
  `gapfix-verification-cash-row`s.
- An active checkpoint narrows the table to its own corrections (none: *This point needs no correction*).
- An active verification opens its comparison and leaves the table whole: a verification corrects nothing, and an
  empty table would look like lost corrections.

### 📋 The table

`gapfix-table` exists once per group, and only when the group proposes corrections. It is a shared `DataTable`,
sortable by point, date, type and asset, 10 rows a page by default, with rows `tr[data-row-id=<proposal key>]`, the
unselected ones dimmed. Columns:

- the selection;
- **Point** (*Starting point* or *After the gap*);
- **Date**;
- **Type**, with its icon through the DataTable's `image` cell (no new HTML);
- **Asset**;
- **Quantity**, visible because a correction is a transaction (the holdings in the comparison stay masked);
- **Cash** through `CurrencyAmount`;
- **Tags**: `gap_fix`, or *cost to enter* when the correction needs a cost.

The selection switch is `GapFixToggle.svelte`, a `custom` cell: the button `gapfix-proposal-toggle` (`aria-pressed`,
`data-key`, `data-type`, `data-date`, `data-point` — its checkpoint's key) calls `onToggle`. The shared
`editable-checkbox` cell draws the same switch, but without a testid or the row's facts, so the shared DataTable stays
untouched.

### 🎛️ The commands

The review's commands sit above the table, next to the group's selected count:

- `gapfix-select-all` and `gapfix-deselect-all` act on every correction of the group, whatever the active point;
- `gapfix-select-visible` selects the rows on the table's current page (`getPageRowIds()`) — with a checkpoint active,
  only that point's — and leaves the others as they are.

Everything is plain Svelte text, no `{@html}`: asset names, notes and errors are data.

---

## ➡️ The footer

**Back** (`import-wizard-back`), the count `import-wizard-gapfix-count` (`data-count`) and **Continue**
(`import-wizard-gapfix-continue`, guide anchor `import.action.gapFix`).

**Continue** (`handleGapFixContinue()`) hands the editor the review's rows plus the selected corrections with their
todos, `[...buildFinalTxList(), ...selectedGapFixCreates(view, selected)]`. A failed group does not block it: the user
goes on without that group's corrections, and the other groups' corrections still go.

## 🔄 Recomputing

The view and its selection are dropped on **Back**, on `goToStep()` to an earlier step, in `resetDownstreamState()`
and `resetState()`, and on every `mergeAllTransactions()`. The next **Import N transactions** computes them again on
the current selection.
