# 📊 DataTable Component

`DataTable` (`lib/components/table/DataTable.svelte`) is the generic table of the app, built with Svelte 5 Runes: sort,
Excel-style filters, pagination, selection with bulk actions, a row menu, resizable and sticky columns, and preferences
saved per user.

<div class="lf-screenshot-carousel" data-carousel="datatable" data-carousel-interval="3000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="list" data-title="Transactions" alt="Transactions Table">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="list-table" data-title="Assets" alt="Assets Table">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="list-table" data-title="FX Rates" alt="FX Rates Table">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="files" data-name="static-tab" data-title="Files" alt="Files Table">
</div>

## 🗺️ Pages of this section

| Page | What it covers |
|:--|:--|
| 📋 [Props and public methods](props.md) | Every prop, the methods of a bound table |
| 🔧 [Columns, cells and filters](columns.md) | `ColumnDef<T>`, the cell content types, the date filter |
| ☑️ [Selection and row menu](selection.md) | The selection bar, **Copy ▾**, the row menu |
| 📌 [Sticky columns and resize](layout.md) | What sticks, the phone layout, the resize drag |
| 📄 [Pagination and persistence](pagination.md) | The pager, groups that never split, saved preferences |

## 💻 Usage

```svelte
<script lang="ts">
  import { DataTable } from '$lib/components/table';
  import type { ColumnDef, RowAction } from '$lib/components/table/types';
  import { Pencil, Trash2 } from 'lucide-svelte';

  // Define your data type
  type User = { id: string; name: string; role: string; };

  // Define columns
  const columns: ColumnDef<User>[] = [
    {
      id: 'name',
      header: 'Name',
      // Simple text cell
      cell: (row) => row.name,
      sortable: true,
      filterable: true,
      type: 'text'
    },
    {
      id: 'role',
      header: 'Role',
      // Badge cell
      cell: (row) => ({
        type: 'badge',
        text: row.role,
        variant: row.role === 'admin' ? 'success' : 'default'
      }),
      type: 'enum',
      enumOptions: [
        { value: 'admin', label: 'Admin' },
        { value: 'user', label: 'User' }
      ]
    }
  ];

  // Define row actions
  const rowActions: RowAction<User>[] = [
    {
      id: 'edit',
      icon: Pencil,
      label: 'Edit',
      onClick: (row) => console.log('Edit', row)
    },
    {
      id: 'delete',
      icon: Trash2,
      label: 'Delete',
      variant: 'danger',
      requireConfirm: true,
      onClick: (row) => console.log('Delete', row)
    }
  ];
</script>

<DataTable
  data={users}
  columns={columns}
  rowActions={rowActions}
  getRowId={(row) => row.id}
  storageKey="users-table"
/>
```

## 📦 Where the code lives

Consumers use `DataTable.svelte` only; `table/index.ts` does not export its internal children.

```mermaid
flowchart LR
    DT["DataTable.svelte<br/>state + structure"] --> H["DataTableColumnHeader"]
    DT --> C["DataTableCellContent"]
    DT --> O["DataTableOffscreenRows"]
    DT --> K["DataTableConfirms"]
    H --> F["DataTableColumnFilter"]
    DT -.-> M["columnPreferences, columnResize,<br/>rowMenu, rowCopy (.svelte.ts)"]
    DT -.-> L["dataTableLogic.ts<br/>pure rules"]
    H -.-> L
    C -.-> L
```

| File | Holds |
|:--|:--|
| `DataTable.svelte` | The public API (the public methods, and the props typed by `DataTableProps` in `types.ts`), the state of sorting, filters, pagination and selection with its effects and handlers, and the structure: `table`, `thead`, `tbody`, `tfoot`, every `th` and `td` with classes, sticky offsets and test ids, the loading and empty rows, the pagination and the context menu. |
| `columnPreferences.svelte.ts` | Column visibility, order, widths and the page size, and their saving in `localStorage`. |
| `columnResize.svelte.ts` | The drag of a column's resize handle. |
| `rowMenu.svelte.ts` | What opens the row menu (right click, keyboard, ⋮, a long press), its items and what choosing one does. |
| `rowCopy.svelte.ts` | **Copy rows**: the selected rows as text. |
| `DataTableConfirms.svelte` | The two confirm modals, of a bulk action and of a row action. |
| `DataTableColumnHeader.svelte` | One data-column header (`div.header-content` inside `th.th-data`): the sort button with `header` or `headerHtml` and the `headerTooltip` through `pressable` (`explainOnly`, `guide`, `onlongpress`); the filter button and its `DataTableColumnFilter` popover; the resize handle. Its only `$state` is `filterBtn`; `openFilterColumnId` is bound to the parent. |
| `DataTableColumnFilter.svelte` | The filter popover: its place, the outside click, the header with its reset, the `date` filter, and the styles the filters share. |
| `filters/` | One filter each: `TextFilter`, `NumberRangeFilter`, `SizeRangeFilter`, `EnumFilter` (`enum` and `multi-enum`), `CurrencyStackFilter`; `rangeControls.ts` is the slider scale they share. Each builds its own `FilterValue` and exposes `reset()`. |
| `DataTableCellContent.svelte` | The switch over the kinds of `CellContent`, with the input handling of the editable kinds. Footer cells render through it too (`FooterCellContent` is a subset), so a clickable `html` footer cell with a `testId` carries its `data-testid`. |
| `rowTouch.ts` | The finger's gesture on a row: timer, tolerance, second finger, the dropped click of the release. |
| `rowCopyText.ts` | The text of a cell or a row as the screen shows it, for the copies: hidden and `aria-hidden` text left out, a field's value, `data-copy-text` in place of an element's own text. |
| `DataTableOffscreenRows.svelte` | The selected rows the table does not draw, drawn out of view through the same cells, so **Copy rows** reads them as the screen shows them. |
| `dataTableLogic.ts` | The pure rules: cell value extraction, filter predicates, typed comparison, min/max, enum options, `formatCellDate`, the column-order rules (`withNewColumns`, `reorderKeepingAbsent`), `paginateFlat`. Unit-tested in `dataTableLogic.test.ts`; `DataTable.test.ts` covers the wiring and the public methods. |

**State.** In `DataTable.svelte`, `$state` holds sorting, pagination, filters and selection, and `$derived` computes the
filtered, sorted and paginated rows. The `.svelte.ts` modules keep their own `$state` (the column layout, the drag, the
open menu, the copy running), which the component reads through getters.

**Styles across the boundary.** Each component imports `$lib/theme/components/table.css`, the area file of the
`--lf-cmp-datatable-*` tokens: the gate `frontend/src/themeComponentTokens.gate.test.ts` requires it wherever a token is
read. Svelte scopes styles per component, so crossing selectors use `:global`. Svelte checks them against neither
side's markup, so a rename breaks them silently.

- The parent's `:has(:global(.cell-editable-select-wrapper))`, on the `td` and the `tbody tr` that hold an editable
  select.
- The header's `:global(th:hover) .resize-handle`.
- The filter popover's `.filter-popover :global(:where(…))` rules: the fields and sliders the components of `filters/`
  share. `:where()` keeps them as specific as a single scoped class.
- The `.filter-btn` rules, the same in both files: the parent's for the "show selected only" toggle of the selection
  header, the header's for the column filter.
