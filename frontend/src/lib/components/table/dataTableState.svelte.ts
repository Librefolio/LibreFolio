/**
 * The state of a DataTable's rows: the column filters (and their sync with the URL), the order, the pages and the
 * selection. The component creates it once, while it initialises, and reads the rows to draw from it.
 *
 * Its effects and its `onMount` are created in the order the component had them before the split (FS-E11), and that
 * order is behaviour: the filters read from the URL are applied when the table mounts, before the effect that reports
 * the filters to the caller runs for the first time, so the caller's URL never sees an empty set first.
 */
import {onMount, untrack} from 'svelte';
import {compareRowsByColumn, holdRowOrder, matchesColumnFilter, paginateFlat, uniqueRowKeys} from './dataTableLogic';
import type {ColumnDef, DataTableProps, FilterValue, PaginationState, SelectionState, SortState} from './types';

/** A prop of the table, as the component received it. */
type Prop<T, K extends keyof DataTableProps<T>> = () => DataTableProps<T>[K];

interface DataTableStateInput<T> {
    data: () => T[];
    columns: () => ColumnDef<T>[];
    getRowId: (row: T) => string;
    /** The selection mode after `enableSelection`: `none` without it. */
    selectionMode: () => 'multi' | 'single' | 'none';
    enableSorting: () => boolean;
    enablePagination: () => boolean;
    opensPage: Prop<T, 'opensPage'>;
    defaultPageSize: () => number;
    /** The rows a page outside the table keeps (`fullData`), and the ones a selected id is read from (`selectionData`). */
    fullData: Prop<T, 'fullData'>;
    selectionData: Prop<T, 'selectionData'>;
    isRowSelectable: Prop<T, 'isRowSelectable'>;
    initialSelectedIds: Prop<T, 'initialSelectedIds'>;
    selectedRowId: Prop<T, 'selectedRowId'>;
    initialFilters: Prop<T, 'initialFilters'>;
    onSelectionChange: Prop<T, 'onSelectionChange'>;
    onSortChange: Prop<T, 'onSortChange'>;
    onRowOrderChange: Prop<T, 'onRowOrderChange'>;
    onShowSelectedOnlyChange: Prop<T, 'onShowSelectedOnlyChange'>;
    onFiltersChange: Prop<T, 'onFiltersChange'>;
    /** The saved page size, read when the table mounts (`columnPreferences.svelte.ts`). */
    loadPageSize: () => number;
    savePageSize: (pageSize: number) => void;
}

/** A field the user types into, inside the rows. */
const EDIT_FIELDS = 'input, textarea, select, [contenteditable]:not([contenteditable="false"])';

export function createDataTableState<T>(input: DataTableStateInput<T>) {
    const getRowId = input.getRowId;

    // ============ State ============

    let sortState = $state<SortState | null>(null);
    let pagination = $state<PaginationState>({pageIndex: 0, pageSize: input.defaultPageSize()});

    // Row selection — pre-populate from initialSelectedIds if provided (set synchronously to avoid flicker)
    let rowSelection = $state<SelectionState>({});
    untrack(() => {
        const ids = input.initialSelectedIds();
        if (ids && ids.length > 0) {
            rowSelection = Object.fromEntries(ids.map((id) => [id, true]));
        }
    });

    // Show selected only filter
    let showSelectedOnly = $state(false);

    // Column filters
    let columnFilters = $state<Record<string, FilterValue>>({});

    // ============ Derived State ============

    // Filtered data
    let filteredData = $derived.by(() => {
        let result = [...input.data()];

        // Apply "show selected only" filter
        if (showSelectedOnly) {
            result = result.filter((row) => rowSelection[getRowId(row)]);
        }

        // Apply column filters
        for (const [columnId, filterValue] of Object.entries(columnFilters)) {
            if (!filterValue) continue;

            const column = input.columns().find((c) => c.id === columnId);
            if (!column) continue;

            result = result.filter((row) => matchesColumnFilter(column, row, filterValue));
        }

        return result;
    });

    // The display order held while a field in the table is being edited: the ids in the order the rows had when the field was
    // entered, or null. A sorted table re-sorts at every keystroke otherwise, and the row under the cursor runs away from it;
    // it sorts again when the focus leaves the table's fields (blur, Enter).
    let heldOrder = $state<string[] | null>(null);

    function holdOrderOnFocus(event: FocusEvent): void {
        const target = event.target instanceof Element ? event.target : null;
        if (!target?.closest(EDIT_FIELDS) || heldOrder || !sortState || !input.enableSorting()) return;
        heldOrder = sortedData.map((row) => getRowId(row));
    }

    function releaseOrderOnBlur(event: FocusEvent): void {
        if (!heldOrder) return;
        const next = event.relatedTarget instanceof Element ? event.relatedTarget : null;
        // Moving to another field of the table keeps the order held: re-sorting then would move the field being entered.
        if (next?.closest(EDIT_FIELDS) && event.currentTarget instanceof Element && event.currentTarget.contains(next)) return;
        heldOrder = null;
    }

    // Sorted data
    let sortedData = $derived.by(() => {
        if (!sortState || !input.enableSorting()) return filteredData;

        const column = input.columns().find((c) => c.id === sortState!.columnId);
        if (!column) return filteredData;

        const sorted = [...filteredData].sort((a, b) => compareRowsByColumn(column, a, b, sortState!.direction));
        // While a field of the table is being edited the order it had at the first focus holds (81 U48, issue #89).
        return heldOrder ? holdRowOrder(sorted, heldOrder, getRowId) : sorted;
    });

    // The pages cut by `opensPage` (66 F7-c1); null without it, when the pages are fixed slices.
    let flatPages = $derived.by(() => {
        const opensPage = input.enablePagination() ? input.opensPage() : undefined;
        return opensPage ? paginateFlat(sortedData, pagination.pageSize, opensPage) : null;
    });

    // Paginated data
    let paginatedData = $derived.by(() => {
        if (!input.enablePagination()) return sortedData;
        if (flatPages) return flatPages[Math.min(pagination.pageIndex, flatPages.length - 1)];
        const start = pagination.pageIndex * pagination.pageSize;
        return sortedData.slice(start, start + pagination.pageSize);
    });

    /** The rows drawn with their keys: the row's id, or the id with its rank for a second row with the same id. */
    let keyedRows = $derived.by(() => {
        const keys = uniqueRowKeys(paginatedData.map((row) => String(getRowId(row))));
        return paginatedData.map((row, index) => ({row, key: keys[index]}));
    });

    // Report the display order (every page) when it changes. The last report is a plain variable:
    // it is only compared, never rendered, and must not make this effect depend on itself.
    let lastReportedRowOrder: string | null = null;
    $effect(() => {
        const onRowOrderChange = input.onRowOrderChange();
        if (!onRowOrderChange) return;
        const rowIds = sortedData.map((row) => getRowId(row));
        const key = JSON.stringify(rowIds);
        if (key === lastReportedRowOrder) return;
        lastReportedRowOrder = key;
        const report = onRowOrderChange;
        untrack(() => report(rowIds));
    });

    /** The selected rows of every page, in the order of their source: what the bar's actions take and count. The ones a
     *  page outside the table keeps (`fullData`: the grouped Transactions list, 66 BULK-SEL) and the ones a selected id is
     *  read from out of `data` (`selectionData`) included, as the bar's counter counts them. */
    let selectedRows = $derived((input.fullData() ?? input.selectionData() ?? input.data()).filter((row) => rowSelection[getRowId(row)]));

    // Check if all rows on current page are selected
    let isAllPageSelected = $derived.by(() => {
        if (paginatedData.length === 0) return false;
        return paginatedData.every((row) => rowSelection[getRowId(row)]);
    });

    let isSomePageSelected = $derived(paginatedData.some((row) => rowSelection[getRowId(row)]) && !isAllPageSelected);

    // ============ Actions ============

    function notifySelection(): void {
        input.onSelectionChange()?.(Object.keys(rowSelection).filter((id) => rowSelection[id]));
    }

    function toggleSort(columnId: string) {
        if (!input.enableSorting()) return;
        const column = input.columns().find((c) => c.id === columnId);
        if (!column || column.sortable === false) return;

        if (sortState?.columnId === columnId) {
            if (sortState.direction === 'asc') {
                sortState = {columnId, direction: 'desc'};
            } else {
                sortState = null;
            }
        } else {
            sortState = {columnId, direction: 'asc'};
        }
        heldOrder = null;
        input.onSortChange()?.(sortState);
    }

    function toggleAllPageRows() {
        const isRowSelectable = input.isRowSelectable();
        const selectableRows = isRowSelectable ? paginatedData.filter((row) => isRowSelectable(row)) : paginatedData;
        if (isAllPageSelected) {
            // Deselect all on current page
            const newSelection = {...rowSelection};
            selectableRows.forEach((row) => delete newSelection[getRowId(row)]);
            rowSelection = newSelection;
        } else {
            // Select all on current page (clear previous selection)
            const newSelection: SelectionState = {};
            selectableRows.forEach((row) => (newSelection[getRowId(row)] = true));
            rowSelection = newSelection;
        }
        notifySelection();
    }

    function toggleRowSelection(rowId: string) {
        if (input.selectionMode() === 'single') {
            // Single select: toggle or replace
            const wasSelected = rowSelection[rowId];
            rowSelection = wasSelected ? {} : {[rowId]: true};
        } else {
            // Multi select: toggle individual
            const newSelection = {...rowSelection};
            if (newSelection[rowId]) {
                delete newSelection[rowId];
            } else {
                newSelection[rowId] = true;
            }
            rowSelection = newSelection;
        }
        notifySelection();
    }

    // Sync external selectedRowId prop (for single mode controlled by parent)
    $effect(() => {
        if (input.selectionMode() !== 'single') return;
        const selectedRowId = input.selectedRowId();
        if (selectedRowId !== undefined && selectedRowId !== null) {
            const currentSelected = Object.keys(rowSelection).find((id) => rowSelection[id]);
            if (currentSelected !== selectedRowId) {
                rowSelection = {[selectedRowId]: true};
            }
        }
    });

    // Auto-deactivate "show selected only" when selection becomes empty
    $effect(() => {
        const selectedCount = Object.keys(rowSelection).filter((id) => rowSelection[id]).length;
        if (selectedCount === 0 && showSelectedOnly) {
            showSelectedOnly = false;
        }
    });

    // Notify parent when "show selected only" toggles (for external pagination sync)
    $effect(() => {
        input.onShowSelectedOnlyChange()?.(showSelectedOnly);
    });

    function clearSelection() {
        rowSelection = {};
        input.onSelectionChange()?.([]);
    }

    function setPageIndex(pageIndex: number) {
        pagination = {...pagination, pageIndex};
    }

    function setPageSize(pageSize: number) {
        pagination = {pageIndex: 0, pageSize};
        input.savePageSize(pageSize);
    }

    function applyColumnFilter(columnId: string, filter: FilterValue | null) {
        if (filter) {
            columnFilters = {...columnFilters, [columnId]: filter};
        } else {
            const {[columnId]: _, ...rest} = columnFilters;
            columnFilters = rest;
        }
        // Don't close the filter popover here - let the user close it manually
        // or by clicking outside
        pagination = {...pagination, pageIndex: 0};
    }

    /** Every column filter off; the effect below reports it. */
    function resetFilters() {
        columnFilters = {};
    }

    /** Every column filter off, reported to the caller at once (for an external reset). */
    function clearFilters() {
        columnFilters = {};
        input.onFiltersChange()?.({});
    }

    /**
     * The page that holds the row `rowId`, made the current one. Returns where the row is in the sorted rows, and
     * whether the pages are cut by `opensPage`; null when no row has that id.
     */
    function goToRow(rowId: string): {index: number; flat: boolean} | null {
        const index = sortedData.findIndex((row) => getRowId(row) === rowId);
        if (index < 0) return null;
        if (flatPages) {
            const targetPage = flatPages.findIndex((page) => page.some((row) => getRowId(row) === rowId));
            if (targetPage >= 0 && pagination.pageIndex !== targetPage) pagination = {...pagination, pageIndex: targetPage};
            return {index, flat: true};
        }
        if (input.enablePagination()) {
            const targetPage = Math.floor(index / pagination.pageSize);
            if (pagination.pageIndex !== targetPage) {
                pagination = {...pagination, pageIndex: targetPage};
            }
        }
        return {index, flat: false};
    }

    // ============ Lifecycle ============

    onMount(() => {
        // Load preferences
        const pageSize = input.loadPageSize();
        pagination = {...pagination, pageSize};

        // Apply initial filters from URL (if provided)
        const initialFilters = input.initialFilters();
        if (initialFilters && Object.keys(initialFilters).length > 0) {
            // Map URL keys to column IDs
            const filtersByColumnId: Record<string, FilterValue> = {};
            for (const [urlKey, value] of Object.entries(initialFilters)) {
                // Find column by urlKey or id
                const col = input.columns().find((c) => (c.urlKey ?? c.id) === urlKey);
                if (col) {
                    filtersByColumnId[col.id] = value;
                }
            }
            columnFilters = filtersByColumnId;
        }
    });

    // Notify parent when filters change (for URL sync)
    $effect(() => {
        // Only call if handler provided and we have some filter activity
        const onFiltersChange = input.onFiltersChange();
        if (onFiltersChange) {
            // Build filters with URL keys
            const filtersWithUrlKeys: Record<string, FilterValue> = {};
            for (const [columnId, value] of Object.entries(columnFilters)) {
                if (!value) continue;
                const col = input.columns().find((c) => c.id === columnId);
                const urlKey = col?.urlKey ?? columnId;
                filtersWithUrlKeys[urlKey] = value;
            }
            onFiltersChange(filtersWithUrlKeys);
        }
    });

    return {
        get sortState() {
            return sortState;
        },
        get pagination() {
            return pagination;
        },
        get rowSelection() {
            return rowSelection;
        },
        get showSelectedOnly() {
            return showSelectedOnly;
        },
        set showSelectedOnly(on: boolean) {
            showSelectedOnly = on;
        },
        get columnFilters() {
            return columnFilters;
        },
        get filteredData() {
            return filteredData;
        },
        get sortedData() {
            return sortedData;
        },
        get flatPages() {
            return flatPages;
        },
        get paginatedData() {
            return paginatedData;
        },
        get keyedRows() {
            return keyedRows;
        },
        get selectedRows() {
            return selectedRows;
        },
        get isAllPageSelected() {
            return isAllPageSelected;
        },
        get isSomePageSelected() {
            return isSomePageSelected;
        },
        holdOrderOnFocus,
        releaseOrderOnBlur,
        toggleSort,
        toggleAllPageRows,
        toggleRowSelection,
        clearSelection,
        setPageIndex,
        setPageSize,
        applyColumnFilter,
        resetFilters,
        clearFilters,
        goToRow,
    };
}
