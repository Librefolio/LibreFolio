# 📄 DataTable — Pagination and persistence

The floating pager, and the preferences kept per user.

## 📄 Pagination {: #pagination }

The pagination bar (`DataTablePagination.svelte`) floats in a balloon that sticks to the bottom of the scroll area.

- **When it shows.** Pagination is on and the filtered rows outnumber the smallest non-zero entry of
  `pageSizeOptions` — or, with `alwaysShowPagination`, as soon as there is one row.
- **Page size.** Changing it returns to the first page and is saved under the table's `storageKey`. Short tables can
  offer smaller steps: the bulk editor and the import wizard pass `pageSizeOptions={[5, 10, 25, 50, 0]}`-style lists.
- **A single option.** With one entry in `pageSizeOptions` there is nothing to choose: the pager draws no page-size
  selector (nor its «per page»), only the number of items and the pages (`pagination-total`). The profile's «Latest
  changes», which the server pages by 20, is such a pager.
- **Below 480 px** the words «per page» leave the balloon and stay in the selector's accessible name («25 per page»).
  The balloon is then a row that wraps, so with few pages the size, the total and the pages share one line.

**The page-size menu** is positioned with **fixed** coordinates computed from its trigger (`placeAgainst`,
`lib/utils/layout/anchoredPanel.ts`, with the `FIXED_DROPDOWN` preset). It opens below the trigger, or above it when there is no room, stays inside
the viewport, scrolls internally when taller than the screen, and follows the trigger on resize and on any scroll. So
in a short table inside a scrollable modal the menu is not clipped, and every option stays reachable.

### 🔗 Groups that never split (`opensPage`) {: #opens-page }

Without `opensPage`, pages are fixed slices of the sorted rows. With it they come from `paginateFlat`
(`dataTableLogic.ts`):

- a page still closes at the page size, but never before a row for which `opensPage` returns `false`;
- that row joins the page of the row before it, which then holds more rows than the page size;
- `navigateToRowId`, `getPageRowIds` and the pager (`DataTablePagination`'s optional `pageCount`) follow those pages.

The bulk editor passes it so a parent's linked charges stay on the parent's page. `paginateFlat` takes a `fill`
argument: `'rows'` (the default, the bulk editor's) counts every row toward the page size; `'openers'` counts only the
rows that open a page. The transactions table pages its flat mode with `fill: 'openers'`, so an open group takes no
room.

!!! example "A page size of 10 with linked charges"

    Transaction 1 has five linked charges, followed by transactions 2–20. With `'rows'` the first page holds
    transaction 1, its five charges and transactions 2–5 (10 rows). With `'openers'` it holds transactions 1–10 and
    the five charges (15 rows).

## 💾 Persistence {: #persistence }

Page size, column order, widths and visibility overrides are saved to `localStorage` under per-user keys
(`lf_{userId}_dataTable_{storageKey}_{suffix}`). Sorting and filters are not persisted; filters round-trip through the
URL (`initialFilters`, `onFiltersChange`).

**Columns absent for a while.** A column can be missing from `columns` for a time: the Assets and FX tables' Δ period
columns until the backend lists the periods, or those longer than a short date range. Such a column keeps its saved
place, visibility and width.

- **New columns.** The table adds only the columns it has never seen, at their natural place: right after the last
  column that precedes them in `columns` (`withNewColumns`).
- **Reordering.** `ColumnVisibilityToggle` lists only the columns present; a reorder there puts an absent column back
  right after the one it followed (`reorderKeepingAbsent`, through `setColumnOrder`).
- **Reset.** `resetColumnLayout()` returns to the defaults of the columns present and forgets the absent ones.
