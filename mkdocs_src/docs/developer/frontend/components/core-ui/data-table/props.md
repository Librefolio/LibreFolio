# 📋 DataTable — Props and public methods

The source of truth is the `Props` interface of `lib/components/table/DataTable.svelte`.

## 🧩 Props

**Data and identity**

| Prop | Type | Default | Description |
|:--|:--|:--|:--|
| `data` | `T[]` | **Required** | Rows to show. |
| `columns` | `ColumnDef<T>[]` | **Required** | Column definitions ([Columns](columns.md)). |
| `getRowId` | `(row: T) => string` | **Required** | Unique id of a row. |
| `storageKey` | `string` | **Required** | Key of the persisted preferences. |
| `fullData` | `T[]` | — | Full dataset when `data` is a pre-paginated slice: the filter boundaries (min/max, currencies), and the selected rows the bar counts, copies and hands to its actions. |
| `isLoading` | `boolean` | `false` | Shows a loading row (`dt-loading`). |
| `emptyMessage` | `string` | `common.noData` | Text of the empty table. |
| `tableLayout` | `'fixed' \| 'auto'` | `'fixed'` | `fixed` sizes the columns from their header cells' widths; `auto` from their content as well, so a width becomes a preference — see [Column resize](layout.md#column-resize). |

**Selection**

| Prop | Type | Default | Description |
|:--|:--|:--|:--|
| `enableSelection` | `boolean` | `true` | `false` is the same as `selectionMode="none"`. |
| `selectionMode` | `'multi' \| 'single' \| 'none'` | `'multi'` | Checkboxes, single-row click selection, or none. |
| `selectionColumnWidth` | `string` | `'48px'` | Width of the checkbox column. |
| `initialSelectedIds` | `string[]` | — | Rows selected at mount (e.g. returning to a wizard step). |
| `selectedRowId` | `string \| null` | `null` | Controlled selection in `single` mode. |
| `onSelectionChange` | `(ids: string[]) => void` | — | Called when the selection changes. |
| `isRowSelectable` | `(row: T) => boolean` | — | `false` hides the checkbox (⊘ instead) and excludes the row from bulk selection. |
| `disabledRowTooltip` | `(row: T) => string \| null` | — | Tooltip of the ⊘ icon. |
| `getRowSelectionState` | `(row: T) => 'partial' \| null` | — | `'partial'` draws an unselected row's checkbox mixed: a row standing for others, some selected. |
| `onShowSelectedOnlyChange` | `(active: boolean) => void` | — | The "show selected only" toggle changed. |
| `selectionData` | `readonly T[]` | `data` | The rows a selected id is read from. Pass it when a ticked row can be out of `data` and must still count and reach the bulk actions (a closed group's charges in the transaction workspace). |
| `selectionPanel` | `boolean` | `false` | The table draws its `bulkActions` in its own selection bar — see [Selection](selection.md). |
| `selectionHead` | `Snippet<[Snippet]>` | — | A section's head drawn in place of the bar at the top; it renders the bar snippet it receives. Drawn even with the panel off. |

**Rows and actions**

| Prop | Type | Default | Description |
|:--|:--|:--|:--|
| `onRowClick` | `(row: T) => void` | — | Row click. |
| `onRowDoubleClick` | `(row: T) => void` | — | Row double-click (mouse only). |
| `getRowHref` | `(row: T) => string \| undefined` | — | Middle-click opens the URL in a new tab. |
| `getRowClass`, `getRowStyle` | `(row: T) => string` | — | Extra classes / inline style per row. |
| `getRowDisplayName` | `(row: T) => string` | — | Name of a row in the confirmation lists (falls back to the id). |
| `rowDetail` | `{open, content}` | — | Content drawn under a row, across every column, while `open(row)` is true; the caller owns that state. |
| `enableActions` | `boolean` | `true` | Shows the actions column when `rowActions` is given. |
| `rowActions` | `RowAction<T>[] \| (row: T) => RowAction<T>[]` | `[]` | Actions of each row (⋮ menu and context menu). |
| `bulkActions` | `BulkAction<T>[]` | `[]` | Actions on the selected rows. |
| `actionsColumnWidth` | `string` | `'64px'` | Width of the actions column. |
| `actionsLabel` | `string` | `table.actions` | Header and ⋮ label of the actions column. |
| `stickyActions` | `boolean` | `true` | Whether the actions column sticks to the right edge, above 768 px — see [Sticky columns](layout.md#sticky-columns). |
| `enableContextMenu` | `boolean` | `true` | Right-click menu on rows. Keep it on wherever `rowActions` is not empty (gate). |

**Columns, sorting, filters**

| Prop | Type | Default | Description |
|:--|:--|:--|:--|
| `enableSorting` | `boolean` | `true` | Column sorting. |
| `onSortChange` | `(state: SortState \| null) => void` | — | Sort changed or cleared. |
| `onRowOrderChange` | `(rowIds: string[]) => void` | — | Row ids in display order (after filters and sort, across all pages); called after mount and whenever that order changes. |
| `enableColumnFilters` | `boolean` | `true` | Column filters. |
| `initialFilters` | `Record<string, FilterValue>` | — | Filters applied at mount (from the URL). |
| `onFiltersChange` | `(filters) => void` | — | Filters changed (for URL sync). |
| `enableColumnResize` | `boolean` | `true` | Resize handles on the data columns (a column opts out with `resizable: false`). |
| `onColumnResize` | `(columnId: string, width: number) => void` | — | Called at the end of a resize with the width written, to mirror it on other tables through `setColumnWidth`. |
| `stickyHeader` | `boolean` | `true` | Whether the header row sticks to the top of the table's own scroll area, not the page. |
| `footerCells` | `FooterCells<T>` | — | Aggregate footer, computed on the selected rows, or on the filtered rows when nothing is selected. |

`enableColumnVisibility` is accepted but not read: column visibility is driven from outside, through
`ColumnVisibilityToggle` and the [public methods](#public-methods).

**Pagination**

| Prop | Type | Default | Description |
|:--|:--|:--|:--|
| `enablePagination` | `boolean` | `true` | Client-side pagination. |
| `defaultPageSize` | `number` | `10` | Page size until the user picks one (the stored choice wins). |
| `pageSizeOptions` | `number[]` | `[10, 25, 50, 100, 0]` | Choices of the page-size menu; `0` means "all" (shown as ∞). |
| `alwaysShowPagination` | `boolean` | `false` | Show the bar whenever there is at least one row. |
| `opensPage` | `(row: T) => boolean` | — | Whether a row may start a page; a row that returns `false` joins the page before it ([Pagination](pagination.md#pagination)). |
| `pager` | `Snippet<[boolean]>` | — | The caller's pager, for pages cut outside the table (`enablePagination` off), drawn where the table's own would be; receives `docked`. |

## 🧭 Public methods {: #public-methods }

Bind the component (`bind:this={tableRef}`) to call them.

| Method | Description |
|:--|:--|
| `navigateToRowId(rowId, {scroll, highlight})` | Moves to the page that holds the row (with the current filters and sort), highlights it with a short pulse and scrolls it into view (smooth, centred); both options default to `true`. Unknown ids are ignored. The highlight clears on the next row click or key press in the table. |
| `getSortedRowIds()` | Ids of all matching rows in display order, before pagination — check it first to tell a hidden row from a missing one. |
| `getPageRowIds()` | Ids of the rows on the current page. |
| `clearSelection()`, `toggleRowSelectionById(id)` | Selection control. |
| `clearFilters()` | Removes every column filter (and reports it through `onFiltersChange`). |
| `getColumnsForVisibility()`, `toggleColumnVisibilityById(id)`, `setColumnOrder(ids)`, `resetColumnLayout()`, `setColumnWidth(id, width)` | Column layout, for `ColumnVisibilityToggle` and for syncing widths across tables. |

`ColumnVisibilityToggle` is the show/hide and drag-to-reorder menu: the caller places it in its own toolbar and hands
it the table instance (`tableRef`, plus `additionalTableRefs` to drive several tables at once).

`navigateToRowId` is how a banner or a list sends the user to a row. The bulk transaction editor jumps to the row of a
validation issue or of a todo (`getSortedRowIds()` first, and a warning toast when the row is filtered out). The lots
panel, `DataEditor` ("Add row", chart point click) and `TransactionsTable` use it too. The highlighted row carries
`data-highlighted="true"`.
