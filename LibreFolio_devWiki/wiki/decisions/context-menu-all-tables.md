---
title: "ContextMenu default ON on all DataTables"
category: decision
status: resolved
date: 2026-05-05
tags: [frontend, datatable, context-menu, ux, mobile]
related:
  - features/F-047
  - features/F-048
---

# Decision: ContextMenu Default ON on All DataTables

## Context
Transaction rows had many actions (edit, clone, delete, view, promote, split) but only small icon buttons at the row end. On mobile, these were cramped. Users expected right-click context menus on desktop.

## Options Considered
1. **Per-table opt-in** — each table consumer passes `enableContextMenu={true}` → forgotten, inconsistent
2. **Default ON** (chosen) — DataTable enables ContextMenu automatically when `rowActions.length > 0`

## Decision
**Default ON** with `enableContextMenu: boolean = true` prop on DataTable. Zero changes needed in consumer components (Transactions, FX, Assets, Brokers).

### Implementation
- New `ContextMenu.svelte`: floating panel at `{x,y}`, `z-index: 50`, `role="menu"`, viewport clamping, separator support, `data-testid="context-menu"`
- Desktop: native `contextmenu` event (right-click)
- Mobile: native `contextmenu` fires on long-press (~400ms, browser-native — no custom touchstart/touchend timers). **Superseded by 85 BTN-0d**, below
- Actions filtered by same `visible?.(row)` and `disabled?.(row)` predicates as action column
- Click outside (window `pointerdown`) or Escape → closes

## Consequences
- Every DataTable in the app immediately gains right-click actions with zero code changes
- Consistent UX across all pages
- Mobile long-press works out of the box via browser native behavior (until BTN-0d)

## Update — 85 BTN-0d (2026-11-25): one finger gesture for every table

The developer asked for one logic («nelle tabelle il longpress deve aprire l'action menù»). Before, a 500 ms timer and the
browser's `contextmenu` ran side by side: the timer ticked the row (`enableTouchSelection`) or ran the double click, and
the menu opened as well.

- The menu opens from **our timer** (500 ms, 10 px), in every table. Android's `contextmenu` before it opens the same menu
  and stops the timer; after it, it opens nothing. Reason: iOS sends no `contextmenu` (not verified on a device: the
  developer has none).
- Same menu by finger, right click and ⋮: actions, then Select, Copy cell, Copy row. `enableTouchSelection` is gone;
  `onRowDoubleClick` is the mouse's.
- The row listens in the **capture** phase: a cell's `Tooltip` stops its `touchstart`, and the row under it saw no finger.
- A mouse with text selected over the row gets the browser's menu. The selection is read at `mousedown`: some systems
  select the word under a right click before `contextmenu`.
- **Copy rows** draws the rows of other pages off screen with the same cells, so privacy masks hold with no second
  formatter.

## Update — 70 SEL-M and 81 U15 (2026-11-20 … 2026-11-24)

- An action that makes no sense on a row is hidden (`visible`); one that applies but is blocked stays, greyed with an
  ⓘ, `aria-disabled` (`RowAction.blocked` → `{hint, reason}`, `data-disabled-reason`), its reason in a `Tooltip`
  anchored to the whole menu. `ContextMenuItem` has no `disabled`: an item is never off without a reason.
- Keyboard: focus on the first item, ↑ ↓ Home End, Enter/Space; Escape and Tab give the focus back to the ⋮.
- 81 U15: the planner's Targets step passed `enableContextMenu={phone.current}` (no right click on desktop). Gate
  `frontend/src/lib/components/table/rowMenuCoverage.gate.test.ts`: a table with `rowActions` may not pass `false` or a
  value naming `phone`. A right click inside an input keeps the browser's menu (Paste).
- See [[decisions/bulk-and-row-actions-hidden-or-off-with-reason]].

## Source files

| Role | Path |
|------|------|
| ContextMenu component | `frontend/src/lib/components/ui/ContextMenu.svelte` |
| DataTable integration | `frontend/src/lib/components/table/DataTable.svelte` |
| The finger's gesture | `frontend/src/lib/components/table/rowTouch.ts` |
| Rows drawn off screen for the copy | `frontend/src/lib/components/table/DataTableOffscreenRows.svelte` |
| The finger's placement of the menu | `frontend/src/lib/components/ui/contextMenuPlacement.ts` |
| Gate: tables with row actions keep the menu | `frontend/src/lib/components/table/rowMenuCoverage.gate.test.ts` |

