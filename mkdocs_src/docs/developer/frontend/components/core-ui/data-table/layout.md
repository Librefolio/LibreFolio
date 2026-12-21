# 📌 DataTable — Sticky columns and resize

What stays in place while a table scrolls, the phone layout, and the resize drag.

## 📌 Sticky columns {: #sticky-columns }

| Part | Sticks to | Control |
|:--|:--|:--|
| Header row | the top of the table's own scroll area, `div.table-wrapper` (`data-testid="dt-scroll"`), never the page | `stickyHeader` (default on) |
| Selection column (`th-select`/`td-select`) | the left edge, `left: 0` | always |
| Columns with `pinned: 'left' \| 'right'` | their edge, at every width | `pinned` |
| Actions column (`th-actions`/`td-actions`) | the right edge, `right: 0` | `stickyActions` (default on) |

- **The header needs a bounded wrapper.** The wrapper's `overflow-x: auto` makes its `overflow-y` compute to `auto`
  too, so the wrapper is the scroll container its sticky cells stick within. The header sticks only when the wrapper
  itself scrolls vertically; when the page scrolls, the header leaves with the table.
- **`stickyActions={false}`.** The actions column scrolls with the table, and its header stays at the end of the
  table, aligned with its cells. The transactions table, the bulk editor and the import wizard tables turn it off.

### 📱 At 768 px and below

The `@media (max-width: 768px)` blocks of `DataTable.svelte` (header and footer cells) and `DataTableRow.svelte` (body
cells) let the selection and actions columns scroll with the table, header, body and footer cells alike.

- The body and footer cells become `position: static`.
- The header cells drop only their horizontal pin (`left: auto; right: auto`) and keep `position: sticky` — and, with
  `stickyHeader`, `top: 0` — so the header row still sticks inside its scroll area.

!!! note "Undoing a pin takes a more specific selector"

    `thead.sticky-header th` (0,1,2), the rule that makes the header cells sticky, outranks a bare
    `.th-actions` (0,1,0): a plain `.th-actions { position: static }` leaves the **Actions** header
    pinned at the right edge while its **⋮** cells scroll away.

    Each phone override is one class more specific than the pin it undoes — `.datatable .th-select`
    against `.th-select`, `.datatable .th-actions.th-fixed` against `.th-actions.th-fixed`,
    `.datatable .td-select` and `.datatable .td-actions` against `.td-fixed` — and the header cells
    change only `left` and `right`, never `position`. Svelte's scoping class adds the same
    specificity to every rule.

### 🎨 Row tints keep fixed cells opaque

- **A row's tint.** A body row paints the card and, over it, the tint of its state, `--dt-row-tint` (hover, selected,
  highlighted, analyzed), as one image layer: `linear-gradient(tint, tint)` over `--lf-surface-card`.
- **Opaque.** The fixed cells inherit the row's background and hide what scrolls under them. `--dt-row-tint` is
  registered with `@property` (`<color>`), so a change of state fades.
- **Tint through the variable.** A list that tints its rows through `getRowClass` sets `--dt-row-tint` on the row,
  **never the row's `background`**: a translucent background lets the scrolling cells show through the fixed ones.
  Example: `AssetTable`, whose `asset-row-inactive` class sets `--dt-row-tint: var(--lf-warning-soft)`.
- **A deleted row** (`tr.row-deleted`, set through `getRowClass` by the data editor and the transactions bulk editor)
  is not faded with `opacity`. Its cells are opaque (the danger tint at 55 % over the card), and a veil (`td::after`,
  the same background at 45 %, `pointer-events: none`) fades the content.

### 🧪 Phone layout tests

The header and body cells of the two columns carry test ids: `dt-select-header` and `dt-select-cell-{rowId}`,
`dt-actions-header` and `dt-actions-cell-{rowId}` (the footer cells have none).

`frontend/e2e/layout/datatable-mobile.spec.ts`, run by `./dev.py test front-utility datatable-mobile`, checks the phone
layout at 390 px on the transactions table (`stickyActions={false}`) and on the Files static list (sticky actions). It
also guards the header row's stickiness inside a scroll area it bounds to the header and two rows.

## 📏 Column resize {: #column-resize }

A data column's header cell ends in a resize handle: `span.resize-handle` in `DataTableColumnHeader.svelte`, the cell's
last 6 px, with `cursor: col-resize`, transparent until the cell is hovered. It is there when `enableColumnResize` is on
and the column is not `resizable: false`; the selection and actions columns have none. The drag runs in
`columnResize.svelte.ts`.

```mermaid
flowchart LR
    D["pointerdown<br/>startResize"] --> M["pointermove<br/>target width"]
    M --> F["fitDrawnWidth"]
    F --> M
    M --> U["pointerup / cancel<br/>save + onColumnResize"]
```

- **Any pointer.** `startResize`, the handle's `onpointerdown`, captures the pointer, and `pointermove`, `pointerup`
  and `pointercancel` listeners on `document` follow it: a mouse, a finger or a pen resizes the column.
- **Only one pointer drives.** Only the primary mouse button starts a drag; the moves and releases of other pointers
  are ignored. `touch-action: none` on the handle keeps a finger drag from panning the table. The listeners go when the
  drag ends, or when the table unmounts mid-drag.
- **The drawn width follows the pointer.** The drag starts from the width the column is drawn at (the header cell's
  `getBoundingClientRect().width`), not the configured one. It aims at that width plus the pointer's travel, clamped
  to `minWidth` (default 50) and `maxWidth` (default 600).
- **Spare width.** A table that shares spare width among its columns (`tableLayout="auto"`, or a fixed table narrower
  than its box) draws a column wider than its given width. `fitDrawnWidth()` writes a width (and the same `min-width`)
  on the header cell, measures it and corrects the width until the drawn width matches the target.
- **How it corrects.** First it assumes the drawn width is proportional to the given one, then takes a few secant
  steps. On a fixed table wider than its box the first guess is exact.
- **A resized column keeps its width.** A column whose width differs from its default (`width ?? 150`) — resized,
  restored from `localStorage` or set through `setColumnWidth` — also gets that width as its header cell's `min-width`
  (`columnMinWidth()`). So an auto-layout table keeps it on a narrow screen, where `auto` would draw every column at its
  minimum.
- **Other columns** keep `minWidth || 60`; `resetColumnLayout()` restores the default widths, and with them those
  minimums.
- **End of the drag.** On `pointerup` or `pointercancel` the widths are saved to `localStorage`, and
  `onColumnResize(columnId, width)` receives the width written. On a table with spare width it is smaller than the
  drawn one; it is the value `setColumnWidth` takes on the tables that mirror the resize.

### 🧪 Resize tests

E2E specs find the handle by what it is to the pointer — the element under the header cell's right edge whose computed
cursor is `col-resize` — never by its class (`datatable-resize.spec.ts`, `risk-lab.spec.ts`,
`risk-analysis.spec.ts`): keep that cursor on the handle.

`frontend/e2e/layout/datatable-resize.spec.ts`, run by `./dev.py test front-utility datatable-resize`, drags the handle:

- with a mouse on the Files static list (`tableLayout="auto"`) at 1280 px and at 390 px, where the table is wider than
  its box and the table's scroll width must grow with the column;
- with a mouse on the transactions table (fixed, the control);
- with a finger at 390 px on the transactions table, to test the input path alone.

Every drag must change the drawn width by its own length, within 4 px.
