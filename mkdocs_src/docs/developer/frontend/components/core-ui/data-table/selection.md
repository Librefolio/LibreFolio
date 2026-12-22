# ☑️ DataTable — Selection and row menu

Rows are selected with checkboxes ("Select All" on the current page, a "show selected only" filter in the checkbox
header) and acted on through the selection bar. Each row also has a menu.

## 🧰 The selection bar {: #selection-bar }

The bar is `DataTableToolbar` (`lib/components/table/`). With `selectionPanel` the table draws its `bulkActions` in it
itself; otherwise the page places the bar.

- **Test ids.** One `toolbar-action-<id>` per action (with `-count` and `-label`), or the action's own `testid` when a
  table keeps the ids its tests already read (the Bulk).
- **A disabled action with a `hint`** says why in the shared `Tooltip`, in both variants of the bar. Its button carries
  `aria-disabled="true"` instead of the native `disabled`, so it keeps the focus, the tap and the click that open the
  reason (a phone shows no `title`).
- **Its click never runs the action.** The label stays the action's name, and the `reason` code is published as
  `data-disabled-reason` for the tests. A disabled action without a `hint` keeps the native `disabled`.
- **Confirmation.** Actions with `requireConfirm` go through a [ConfirmModal](../modals.md#confirmmodal).
- **Empty.** While nothing is selected the bar draws nothing.

### 📋 Copy rows {: #copy-rows }

With `selectionPanel` the safe actions of the bar end with **Copy ▾** (`selection-copy`, a menu with no number of its
own):

| Item | Test id | Copies |
|:--|:--|:--|
| **Copy N rows** | `selection-copy-rows` | every selected row, tab-separated |
| **Copy N rows with header** | `selection-copy-rows-header` | the same, under a header line of the visible columns |

The rows are every selected one, other pages and `fullData` included, in the table's order. The bar counts those rows,
and the table's own actions take the same rows, each with its number.

**Copy ▾** is left out of a narrow section head (the `dt-head` container) and of the bar at the top below 640 px. There
the dock keeps it, and the row menu of a selected row offers **Copy N rows** (`context-menu-copy-rows`) while two or
more rows are selected.

## 🖱️ The row menu {: #row-menu }

A right-click on a row, a finger's long press and the **⋮** open the same menu:

1. the row's actions (`rowActions`);
2. a separator;
3. the table's own items: **Select** / **Deselect** (`context-menu-select`, on a row that can be selected), **Copy
   cell** (not from the ⋮) and **Copy row**.

The copies read what the screen shows, privacy masks included (`rowCopyText.ts`). One exception: an element with
`data-copy-text` gives that text instead of its own. A compact number of the transactions' tables carries its whole
value there ([Compact table numbers](../../../i18n/numbers-and-dates.md#compact-table-numbers)), so every copy, **Copy N
rows** included, keeps all its digits. The formatters never write the attribute while privacy masks the value.
An animated figure (`TweenedCell`) writes it too while it moves, with the figure it is moving to, so a copy never takes
a number seen only during the movement.

!!! example "A compact amount copied"

    An amount of `0.02600996` shows *0.026* in its cell. **Copy cell** copies *0.02600996*, with the currency as the
    cell writes it. With privacy on, the cell shows *•••* and the copy is *•••* too.

| Input | Behaviour |
|:--|:--|
| **Finger** (`rowTouch.ts`) | 500 ms within 10 px open the menu, from a timer and not from the browser's `contextmenu`, in every table — with the copies alone where there are no actions and no selection, or with `enableContextMenu={false}`. The click of the release is dropped. |
| **Mouse** | Keeps the browser's menu when a text selection touches the row, and where the menu would hold only the copies. `onRowDoubleClick` is the mouse's: an action a finger needs is a row action. |
| **Keyboard** (WAI-ARIA menu) | The first item takes the focus. ↑ ↓ Home End move through every item, the blocked ones too; Enter and Space run; Escape and Tab close and give the focus back to the ⋮ (or to what held it before a right-click). Escape is consumed, so a modal under the menu stays open. |

- **Fields keep their own menu.** A right-click on an `input`, `textarea`, `select` or `contenteditable` inside the row
  keeps the browser's menu, so «Paste» works there. A standard button of the row keeps its own long press, and a field
  the browser's.
- **From the ⋮.** A `contextmenu` that comes from the ⋮ itself (Shift+F10, the Menu key) opens the menu anchored to the
  ⋮, and Escape gives the focus back to it.
- **The gate.** A table that passes `rowActions` does not switch the menu off: `rowMenuCoverage.gate.test.ts` fails on
  `enableContextMenu={false}` or on a value that follows the phone.

### 🚫 Hidden or blocked actions {: #blocked-row-actions }

- **Hidden.** An action that makes no sense on a row is hidden with `visible`.
- **Blocked.** One that makes sense but is blocked returns its reason from `blocked(row)` (`{hint, reason}`, as the bulk
  actions do). Its item is `aria-disabled`, reachable, with an ⓘ.
- **The reason.** A hover, a tap, a click or the keyboard focus opens it in the shared `Tooltip`, placed against the
  whole menu. The click runs nothing and leaves the menu open; the item carries `data-disabled-reason` (the code).
- An action is never off without a reason: there is no `disabled(row)`.
