---
title: "Selection bar and row menu: an action is hidden, off with its reason, or on with its count"
category: decision
status: resolved
date: 2026-12-04
tags: [frontend, datatable, selection, bulk-actions, context-menu, accessibility, keyboard, release-1.4, project-77]
related: [decisions/context-menu-all-tables, decisions/standard-button-tap-acts-long-press-names, concepts/dual-view-pattern, features/F-047, features/F-048, problems/bulk-modal-sticky-z-index, sources/project85-77-ui-standards-2026-12]
---

# Decision: one rule for every action on rows

## Context

On 19/11/2026 the developer found that the «Relink events» window showed both «Create» and «Link» with only «create
event» rows ticked, and asked for the multi-row panel of the Assets page to become a generic component. The UI
consultant's inventory (project 77, executed by lane 70) found 18 tables with a selection and as many hand-written
bars: a dead `bulkActions` prop on `DataTable`, actions that appeared and then warned after the click («some rows are
read-only»), checkboxes on read-only views, and row menus whose disabled items said nothing to a finger or a keyboard.

## Decision

### The rule (Q-SEL-1, Q-SEL-9, Q-SEL-12, Q-SEL-16, Q-SEL-17; `selectionActions.ts`, 70 SEL-A `800e3e7ae`)

For each `BulkAction` and the selected rows:

- **hidden** when no selected row can take it (`appliesTo`), when it takes fewer than `minSelection`, or when on those
  rows it makes no sense (`pointless`: «Balance» on a sum already right, «Sync» with no provider);
- **off with its reason** when it could act but is blocked (`blocked` → `{hint, reason}`): the hint is read on hover,
  focus, tap and a click attempt;
- **on** otherwise.

In every shown state the action carries **the number of rows it acts on**, and acts **on those rows only**: a mixed
selection may show two actions, each on its own part. The helper is pure; the bar and the dock only draw it.

So **Edit and Delete skip the rows you may not edit** and show their count before the click, instead of a warning
after it: on the Transactions page and the broker tab, `appliesTo: (row) => txStoreCanEdit(row.id)`
(`transactionsWriter.svelte.ts`; the old `filterEditableRows` toast is gone). **Read-only views have no checkboxes**
(the Dashboard's Transactions tab without a writer, a broker you only view).

### Where the bar sits (`SelectionPanel.svelte`, `DataTableToolbar.svelte`, `selectionDock.ts`)

- **At the top of the table** (`variant="top"`), on the table's **right edge** (81 U20, `7cb81be5c`). Its slot keeps
  its height, so the table does not jump at the first tick. In a section, the section's head takes the bar inside it
  (70 SEL-D1).
- **The dock** at the bottom of the table, above the pager: the actions come down into it **only while the top is out
  of view** (`IntersectionObserver` on the element that really scrolls — a dialog body, a section, or the page). The
  same actions are never on screen twice, so `toolbar-action-<id>` stays unique. Without `IntersectionObserver` the top
  counts as in view.
- **Pages** (Assets, Transactions, FX, a broker's Transactions): a `floating` card fixed at the bottom of the content
  while rows are selected; it reserves room with `--lf-selbar-space` on the root so the last row is never hidden, is a
  `role="toolbar"`, and **Escape clears the selection only while the focus is inside it**. Assets keeps a page-level
  fixed panel and no top bar (Q-SEL-7, Q-SEL-13), its three tables sharing one selection.
- In narrow sections the words hide behind icons with their numbers, naming themselves through the standard button.
- **«Copy ▾»** in the bar (85 BTN-0d, `4651b9243`): the ticked rows as tab-separated text, with or without headers,
  with values as drawn on screen (privacy masks included).
- The hint «Select one or more rows…» of Q-SEL-15 was **removed** by 85 BTN-0d (`e7d81b693`).
- In Files, deleting or downloading several files asks for confirmation first (81 U21).

### The row menu (`ContextMenu.svelte`, 70 SEL-M `be08a692a`, `38f65f47b`)

- A `RowAction` that makes no sense on a row is **hidden** (`visible`); one that applies but is blocked stays, greyed
  with an ⓘ, `aria-disabled` (never native `disabled`: it keeps focus, tap and click), and its reason opens in a
  `Tooltip` **anchored to the whole menu**, never over its items (`Tooltip anchor`, `3e3b16ec8`). Its click runs
  nothing and leaves the menu open. **An item is never off without a reason**: `ContextMenuItem` has no `disabled`.
- Keyboard (WAI-ARIA menu): the focus goes to the first item, ↑ ↓ Home End move through every item (blocked ones
  too), Enter and Space run, Escape and Tab close and give the focus back to the opener (the ⋮).
- The same menu opens by ⋮, right click and a finger's long press
  ([[decisions/context-menu-all-tables]], 85 BTN-0d): the actions, then **Select**, **Copy cell**, **Copy row**. A
  long-press menu opens to the left of the finger and above it (`contextMenuPlacement.ts`). A right click inside an
  input keeps the browser's menu, for Paste (81 U15).
- **Gate** `rowMenuCoverage.gate.test.ts` (81 U15, `da2a5a2e0`): a `<DataTable>` with `rowActions` may not pass
  `enableContextMenu={false}` or a value that names `phone`; its exception list is empty. It was born because the
  planner's Targets step had `enableContextMenu={phone.current}`, so the desktop had no right click there.

## Consequences

- One mapping (`selectionToolbarActions`) serves a table's panel and a page's own fixed panel.
- Test ids: the old `SelectionBar` published `selection-bar-action-<id>`; everything now publishes
  `toolbar-action-<id>` and `toolbar-action-<id>-count`, with `data-disabled-reason` on an action off with a reason.
- Tables with bulk actions: Transactions (and its own pager when grouped), the broker's Transactions tab, FX, Files,
  the import's file list, the broker's import files, Identifiers, sectors and countries, Interest Schedule, the
  data editor, «Relink events» (three `DataTable`s by state sharing one selection), the profile's latest changes, the
  bulk editor.

## Source files

| Role | Path |
|------|------|
| The rule | `frontend/src/lib/components/table/selectionActions.ts` |
| Top bar and dock | `frontend/src/lib/components/table/SelectionPanel.svelte`, `frontend/src/lib/components/table/selectionDock.ts` |
| The bar's variants | `frontend/src/lib/components/table/DataTableToolbar.svelte` |
| Action types (`BulkAction`, `RowAction.blocked`) | `frontend/src/lib/components/table/types.ts` |
| Row menu | `frontend/src/lib/components/ui/ContextMenu.svelte`, `frontend/src/lib/components/ui/contextMenuPlacement.ts` |
| Copy text | `frontend/src/lib/components/table/rowCopyText.ts` |
| Right-click gate | `frontend/src/lib/components/table/rowMenuCoverage.gate.test.ts` |
| Transactions bar | `frontend/src/lib/features/portfolio-view/transactionsWriter.svelte.ts` |
| Tests | `frontend/src/lib/components/table/selectionActions.test.ts`, `frontend/src/lib/components/table/DataTable.selectionPanel.test.ts`, `frontend/src/lib/components/table/DataTable.rowMenu.test.ts` |
| Developer manual | `mkdocs_src/docs/developer/frontend/components/core-ui/data-table/selection.md` |

Journal: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/77_selectionPanel/plan-phase02SelectionPanel.prompt.md`.
