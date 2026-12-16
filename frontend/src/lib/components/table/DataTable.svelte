<!--
  DataTable - Generic reusable table component with all features

  Features:
  - User-defined columns with full control over content
  - Row selection with bulk actions
  - Column sorting, filtering (Excel-style), resizing
  - Sticky header and select/actions columns
  - Pagination with floating balloon
  - The selection panel (plan 77, SEL-A, opt-in with `selectionPanel`): the bulk actions in a bar at the top of the table,
    coming down into a dock at its bottom, above the pagination, while that top is out of view
  - Preferences saved to localStorage
  - Dark mode support
-->
<script generics="T" lang="ts">
    import {getAllContexts, onDestroy, onMount, untrack} from 'svelte';
    import {t} from '$lib/i18n';
    import {Ban, Check, ClipboardCopy, ClipboardList, Filter, MoreVertical} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DataTablePagination from './DataTablePagination.svelte';
    import SelectionPanel from './SelectionPanel.svelte';
    import {selectionToolbarActions, type SelectionToolbarAction} from './selectionActions';
    import DataTableColumnHeader from './DataTableColumnHeader.svelte';
    import DataTableCellContent from './DataTableCellContent.svelte';
    import DataTableConfirms from './DataTableConfirms.svelte';
    import ContextMenu from '$lib/components/ui/ContextMenu.svelte';
    import {alignedFractionDigits} from '$lib/utils/core/formatFixed';
    import type {BulkAction, CellContext, ColumnDef, DataTableProps, FilterValue, FooterCellContent, PaginationState, RowAction, SelectionState, SortState} from './types';
    import {compareRowsByColumn, holdRowOrder, matchesColumnFilter, paginateFlat, uniqueRowKeys} from './dataTableLogic';
    import {setTableMotion, TABLE_MOTION_MAX_ROWS} from './TweenedCell.svelte';
    import {createColumnPreferences} from './columnPreferences.svelte';
    import {createColumnResize} from './columnResize.svelte';
    import {createRowMenu} from './rowMenu.svelte';
    import {createRowsCopy} from './rowCopy.svelte';

    let {
        data,
        columns,
        getRowId,
        storageKey,
        enableSelection = true,
        selectionMode = 'multi',
        selectionColumnWidth = '48px',
        initialSelectedIds,
        onSelectionChange,
        selectedRowId = null,
        onRowClick,
        focusableRows = false,
        highlightedRowIds,
        onRowDoubleClick,
        enableActions = true,
        actionsColumnWidth = '64px',
        actionsLabel,
        rowActions = [],
        bulkActions = [],
        enableSorting = true,
        enableColumnFilters = true,
        enableColumnResize = true,
        enablePagination = true,
        enableColumnVisibility = true,
        defaultPageSize = 10,
        pageSizeOptions = [10, 25, 50, 100, 0],
        emptyMessage,
        isLoading = false,
        getRowDisplayName,
        onFiltersChange,
        initialFilters,
        getRowClass,
        getRowStyle,
        tableLayout = 'fixed',
        isRowSelectable,
        getRowSelectionState,
        disabledRowTooltip,
        stickyActions = true,
        stickyHeader = true,
        enableContextMenu = true,
        onSortChange,
        onRowOrderChange,
        onShowSelectedOnlyChange,
        fullData,
        onColumnResize,
        getRowHref,
        alwaysShowPagination = false,
        footerCells,
        opensPage,
        selectionData,
        selectionPanel = false,
        selectionHead,
        pager: externalPager,
        rowDetail,
    }: DataTableProps<T> = $props();

    /** Dataset used for computing filter boundaries (min/max, currency ranges). */
    let boundaryData = $derived(fullData ?? data);

    // The figures of the cells move to a new value (`TweenedCell`, 86 ANIM step 2) with 50 rows in view at most; beyond
    // they jump: hundreds of animations at once cost more than they show.
    setTableMotion(() => paginatedData.length <= TABLE_MOTION_MAX_ROWS);

    // Derived: effective selection mode
    let effectiveSelectionMode = $derived(!enableSelection ? 'none' : selectionMode);

    // ============ State ============

    // Helper to get initial page size (avoids warning about capturing props in $state)
    function getInitialPageSize(): number {
        return defaultPageSize;
    }

    // Sorting
    let sortState = $state<SortState | null>(null);

    // Pagination
    let pagination = $state<PaginationState>({
        pageIndex: 0,
        pageSize: getInitialPageSize(),
    });

    /** Visibility, order, widths and page size, saved per user (`columnPreferences.svelte.ts`). */
    const prefs = createColumnPreferences<T>({columns: () => columns, storageKey: () => storageKey, defaultPageSize: () => defaultPageSize});
    let columnVisibility = $derived(prefs.visibility);
    let columnWidths = $derived(prefs.widths);
    const columnMinWidth = prefs.minWidth;

    // Row selection — pre-populate from initialSelectedIds if provided (set synchronously to avoid flicker)
    let rowSelection = $state<SelectionState>({});
    untrack(() => {
        const ids = initialSelectedIds;
        if (ids && ids.length > 0) {
            rowSelection = Object.fromEntries(ids.map((id) => [id, true]));
        }
    });

    // Show selected only filter
    let showSelectedOnly = $state(false);

    // Column filters
    let columnFilters = $state<Record<string, FilterValue>>({});

    // UI state
    let openFilterColumnId = $state<string | null>(null);

    /** The confirmations of the bulk and row actions. */
    let confirms: DataTableConfirms<T> | undefined = $state();

    /** Dragging a column's handle (`columnResize.svelte.ts`). */
    const resize = createColumnResize<T>({
        columns: () => columns,
        widthOf: (columnId) => prefs.widths[columnId],
        setWidth: prefs.setWidth,
        onDone: (columnId) => {
            const finalWidth = prefs.widths[columnId];
            prefs.saveWidths();
            if (finalWidth != null) onColumnResize?.(columnId, finalWidth);
        },
    });
    let resizing = $derived(resize.resizing);
    const startResize = resize.start;

    // Highlighted row (set by navigateToRowId, cleared on user interaction)
    let highlightedRowId = $state<string | null>(null);
    /** The rows the caller highlights (`highlightedRowIds`), beside the one of `navigateToRowId`. */
    const callerHighlighted = $derived(new Set(highlightedRowIds ?? []));

    /** Bound on the root `.datatable-container` so `navigateToRowId` can scope
     *  its DOM lookup to this instance only (Bugfix-4 §C15). */
    let containerEl: HTMLDivElement | null = null;

    // ============ Derived State ============

    // All columns in current order (for toolbar dropdown), and the visible ones (for table rendering).
    let orderedColumns = $derived(prefs.ordered);
    let visibleColumns = $derived(prefs.visible);

    let hasRowActionProvider = $derived(typeof rowActions === 'function' || rowActions.length > 0);
    let showActionsColumn = $derived(enableActions && hasRowActionProvider);
    let resolvedActionsLabel = $derived(actionsLabel ?? $t('table.actions') ?? 'Actions');

    // Filtered data
    let filteredData = $derived.by(() => {
        let result = [...data];

        // Apply "show selected only" filter
        if (showSelectedOnly) {
            result = result.filter((row) => rowSelection[getRowId(row)]);
        }

        // Apply column filters
        for (const [columnId, filterValue] of Object.entries(columnFilters)) {
            if (!filterValue) continue;

            const column = columns.find((c) => c.id === columnId);
            if (!column) continue;

            result = result.filter((row) => matchesColumnFilter(column, row, filterValue));
        }

        return result;
    });

    // The display order held while a field in the table is being edited: the ids in the order the rows had when the field was
    // entered, or null. A sorted table re-sorts at every keystroke otherwise, and the row under the cursor runs away from it;
    // it sorts again when the focus leaves the table's fields (blur, Enter).
    let heldOrder = $state<string[] | null>(null);

    /** A field the user types into, inside the rows. */
    const EDIT_FIELDS = 'input, textarea, select, [contenteditable]:not([contenteditable="false"])';

    function holdOrderOnFocus(event: FocusEvent): void {
        const target = event.target instanceof Element ? event.target : null;
        if (!target?.closest(EDIT_FIELDS) || heldOrder || !sortState || !enableSorting) return;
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
        if (!sortState || !enableSorting) return filteredData;

        const column = columns.find((c) => c.id === sortState!.columnId);
        if (!column) return filteredData;

        const sorted = [...filteredData].sort((a, b) => compareRowsByColumn(column, a, b, sortState!.direction));
        // While a field of the table is being edited the order it had at the first focus holds (81 U48, issue #89).
        return heldOrder ? holdRowOrder(sorted, heldOrder, getRowId) : sorted;
    });

    // The pages cut by `opensPage` (66 F7-c1); null without it, when the pages are fixed slices.
    let flatPages = $derived(enablePagination && opensPage ? paginateFlat(sortedData, pagination.pageSize, opensPage) : null);

    // Paginated data
    let paginatedData = $derived.by(() => {
        if (!enablePagination) return sortedData;
        if (flatPages) return flatPages[Math.min(pagination.pageIndex, flatPages.length - 1)];
        const start = pagination.pageIndex * pagination.pageSize;
        return sortedData.slice(start, start + pagination.pageSize);
    });
    /**
     * DF-8h-4b: per column with `alignDecimals`, the decimals its numbers show on this page — counted once on the rows of
     * the page, after the filter, the order and the paging, so it is counted again when any of them changes.
     */
    let alignedDigits = $derived.by(() => {
        const digits = new Map<string, number>();
        for (const column of columns) {
            const read = column.alignDecimals;
            if (read) digits.set(column.id, alignedFractionDigits(paginatedData.flatMap((row) => read(row) ?? [])));
        }
        return digits;
    });
    /** The context a cell of `column` gets: only a column with `alignDecimals` has one. */
    function cellContextOf(column: ColumnDef<T>): CellContext | undefined {
        const digits = alignedDigits.get(column.id);
        return digits === undefined ? undefined : {fractionDigits: digits};
    }

    /** The rows drawn with their keys: the row's id, or the id with its rank for a second row with the same id. */
    let keyedRows = $derived.by(() => {
        const keys = uniqueRowKeys(paginatedData.map((row) => String(getRowId(row))));
        return paginatedData.map((row, index) => ({row, key: keys[index]}));
    });

    // Report the display order (every page) when it changes. The last report is a plain variable:
    // it is only compared, never rendered, and must not make this effect depend on itself.
    let lastReportedRowOrder: string | null = null;
    $effect(() => {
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
    let selectedRows = $derived((fullData ?? selectionData ?? data).filter((row) => rowSelection[getRowId(row)]));

    let footerSourceRows = $derived(selectedRows.length > 0 ? selectedRows : filteredData);

    // ============ The selection panel (77 SEL-A) ============

    let panelOn = $derived(selectionPanel && effectiveSelectionMode === 'multi');
    /** The selected rows of every page, in the order of the table (85 BTN-0d): what «Copy rows» copies and what the bar
     *  counts. The ones a page outside the table keeps (`fullData`), the ones a selected id is read from out of `data`
     *  (`selectionData`: a closed group's ticked charges in the Bulk, 66 TL-4) and the ones a filter hides included; the
     *  table's own actions take the same rows (`selectedRows`, unsorted), and each says how many. */
    let rowsToCopy = $derived.by<T[]>(() => {
        if (!panelOn) return [];
        const chosen = (fullData ?? selectionData ?? data).filter((row) => rowSelection[getRowId(row)]);
        const column = sortState && enableSorting ? columns.find((c) => c.id === sortState!.columnId) : undefined;
        return column ? chosen.sort((a, b) => compareRowsByColumn(column, a, b, sortState!.direction)) : chosen;
    });
    /** «Copy rows» (`rowCopy.svelte.ts`): the selected rows as text. */
    const rowsCopy = createRowsCopy<T>({
        rows: () => rowsToCopy,
        getRowId: (row) => getRowId(row),
        visibleColumns: () => visibleColumns,
        container: () => containerEl,
        contexts: getAllContexts(),
        t: () => $t,
        isDestroyed: () => destroyed,
    });
    /** The last actions of the bar, in every table with the panel: the selected rows as text, with or without the heads. */
    let copyRowsActions = $derived<SelectionToolbarAction[]>(
        rowsToCopy.length === 0
            ? []
            : [
                  {
                      // One button with a menu (the consultant, 26/11): two would not fit a narrow bar. No number of its own:
                      // it takes every selected row, the count beside it; its items say how many.
                      id: 'copy',
                      icon: ClipboardCopy,
                      label: () => $t('table.copy'),
                      count: undefined,
                      disabled: false,
                      busy: rowsCopy.busy,
                      testid: 'selection-copy',
                      onClick: () => undefined,
                      menu: [
                          {id: 'rows', label: $t('table.copyRowsN', {values: {count: rowsToCopy.length}}), icon: ClipboardCopy, testid: 'selection-copy-rows', onClick: () => void rowsCopy.copy(false)},
                          {id: 'rows-header', label: $t('table.copyRowsWithHeaderN', {values: {count: rowsToCopy.length}}), icon: ClipboardList, testid: 'selection-copy-rows-header', onClick: () => void rowsCopy.copy(true)},
                      ],
                  },
              ],
    );
    /** The actions to draw, each with the rows it takes (the count chip and the numbers come from the same rows). */
    let panelActions = $derived(panelOn ? [...selectionToolbarActions(bulkActions, selectedRows, handleBulkAction), ...copyRowsActions] : []);
    /** Whether the table draws its pager: enabled, and more rows than the smallest page (or `alwaysShowPagination`). */
    let showPagination = $derived(!!externalPager || (enablePagination && filteredData.length > 0 && (alwaysShowPagination || filteredData.length > Math.min(...pageSizeOptions.filter((x) => x > 0)))));
    let computedFooterCells = $derived.by<Record<string, FooterCellContent>>(() => {
        if (!footerCells) return {};
        return typeof footerCells === 'function' ? footerCells(footerSourceRows, selectedRows, visibleColumns) : footerCells;
    });
    let hasFooterCells = $derived(Object.keys(computedFooterCells).length > 0);

    // Check if all rows on current page are selected
    let isAllPageSelected = $derived.by(() => {
        if (paginatedData.length === 0) return false;
        return paginatedData.every((row) => rowSelection[getRowId(row)]);
    });

    let isSomePageSelected = $derived(paginatedData.some((row) => rowSelection[getRowId(row)]) && !isAllPageSelected);

    // Total pages
    let totalPages = $derived(Math.ceil(filteredData.length / pagination.pageSize));

    // ============ Helper Functions ============

    // ============ Actions ============

    function toggleSort(columnId: string) {
        if (!enableSorting) return;
        const column = columns.find((c) => c.id === columnId);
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
        onSortChange?.(sortState);
    }

    function toggleAllPageRows() {
        const selectableRows = isRowSelectable ? paginatedData.filter((row) => isRowSelectable!(row)) : paginatedData;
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
        onSelectionChange?.(Object.keys(rowSelection).filter((id) => rowSelection[id]));
    }

    function toggleRowSelection(rowId: string) {
        if (effectiveSelectionMode === 'single') {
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
        onSelectionChange?.(Object.keys(rowSelection).filter((id) => rowSelection[id]));
    }

    // Sync external selectedRowId prop (for single mode controlled by parent)
    $effect(() => {
        if (effectiveSelectionMode === 'single' && selectedRowId !== undefined && selectedRowId !== null) {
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
        onShowSelectedOnlyChange?.(showSelectedOnly);
    });

    function handleRowClick(row: T) {
        if (effectiveSelectionMode === 'single') {
            toggleRowSelection(getRowId(row));
        }
        onRowClick?.(row);
    }

    function handleRowDoubleClick(row: T) {
        onRowDoubleClick?.(row);
    }

    function clearAllSelection() {
        rowSelection = {};
        onSelectionChange?.([]);
    }

    /** Run a bulk action on its own rows (77 SEL-A), through the confirm when it asks for one. */
    function handleBulkAction(action: BulkAction<T>, rows: T[]) {
        if (action.requireConfirm) confirms?.askBulk(action, rows);
        else action.onClick(rows);
    }

    // Row action handlers
    function handleRowAction(action: RowAction<T>, row: T) {
        // A blocked action runs on no path (77 SEL-M): its item only says why.
        if (action.blocked?.(row)) return;
        if (action.requireConfirm) confirms?.askRow(action, row);
        else action.onClick(row);
    }

    // ============ The row menu ============

    /** Right click, keyboard, ⋮ and a finger's long press (`rowMenu.svelte.ts`). */
    const rowMenu = createRowMenu<T>({
        getRowId: (row) => getRowId(row),
        rowActions: () => rowActions,
        enableContextMenu: () => enableContextMenu,
        selectionMode: () => effectiveSelectionMode,
        isRowSelectable: () => isRowSelectable,
        isSelected: (rowId) => !!rowSelection[rowId],
        rowsToCopyCount: () => rowsToCopy.length,
        t: () => $t,
        // A single choice goes through the row's click: its caller chooses there (`onRowClick`).
        onSelect: (row) => (effectiveSelectionMode === 'single' ? handleRowClick(row) : toggleRowSelection(getRowId(row))),
        onCopyRows: () => void rowsCopy.copy(false),
        onRowAction: handleRowAction,
    });
    const rowTouch = rowMenu.touch;
    const getVisibleRowActions = rowMenu.visibleActions;
    const openRowActionsMenu = rowMenu.openFromButton;
    const handleRowMouseDown = rowMenu.handleMouseDown;
    const handleRowContextMenu = rowMenu.handleContextMenu;
    const rowMenuItems = rowMenu.items;
    const handleContextMenuAction = rowMenu.choose;
    const closeContextMenu = rowMenu.close;
    let contextMenuRow = $derived(rowMenu.row);
    let contextMenuPos = $derived(rowMenu.pos);
    let contextMenuOrigin = $derived(rowMenu.origin);
    let contextMenuAnchor = $derived(rowMenu.anchor);
    let touchOnMenuRow = $derived(rowMenu.touching);

    function handlePageChange(pageIndex: number) {
        pagination = {...pagination, pageIndex};
    }

    function handlePageSizeChange(pageSize: number) {
        pagination = {pageIndex: 0, pageSize};
        prefs.savePageSize(pageSize);
    }

    function toggleColumnVisibility(columnId: string) {
        prefs.toggleVisibility(columnId);
    }

    function resetColumns() {
        prefs.reset();
        columnFilters = {};
    }

    function reorderColumns(newOrder: string[]) {
        prefs.reorder(newOrder);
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

    // ============ Lifecycle ============

    onMount(() => {
        // Load preferences
        const pageSize = prefs.load();
        pagination = {...pagination, pageSize};

        // Apply initial filters from URL (if provided)
        if (initialFilters && Object.keys(initialFilters).length > 0) {
            // Map URL keys to column IDs
            const filtersByColumnId: Record<string, FilterValue> = {};
            for (const [urlKey, value] of Object.entries(initialFilters)) {
                // Find column by urlKey or id
                const col = columns.find((c) => (c.urlKey ?? c.id) === urlKey);
                if (col) {
                    filtersByColumnId[col.id] = value;
                }
            }
            columnFilters = filtersByColumnId;
        }
    });

    onDestroy(resize.end);
    onDestroy(rowTouch.destroy);
    /** Gone: a copy still drawing its rows stops, and writes nothing (half a selection is not a copy). */
    let destroyed = false;
    onDestroy(() => (destroyed = true));

    // Notify parent when filters change (for URL sync)
    $effect(() => {
        // Only call if handler provided and we have some filter activity
        if (onFiltersChange) {
            // Build filters with URL keys
            const filtersWithUrlKeys: Record<string, FilterValue> = {};
            for (const [columnId, value] of Object.entries(columnFilters)) {
                if (!value) continue;
                const col = columns.find((c) => c.id === columnId);
                const urlKey = col?.urlKey ?? columnId;
                filtersWithUrlKeys[urlKey] = value;
            }
            onFiltersChange(filtersWithUrlKeys);
        }
    });

    // Sync column order/widths when columns change (`syncColumns` keeps what a column absent now had).
    $effect(() => {
        prefs.syncColumns();
    });

    // ============ Public API ============

    /**
     * Navigate to the page containing the row with the given ID, then scroll it into view.
     * Reusable: called from DataEditor's "Add Row", chart point click, etc.
     *
     * Both effects after the page change are on by default and can be turned off (additive; every existing caller keeps
     * the default): `scroll: false` leaves the view where it is, for a caller whose trigger sits somewhere else on the page (a
     * click on a chart under the table); `highlight: false` marks nothing, for a caller that selects the row and so marks it.
     */
    export function navigateToRowId(rowId: string, {scroll = true, highlight = true}: {scroll?: boolean; highlight?: boolean} = {}) {
        const index = sortedData.findIndex((row) => getRowId(row) === rowId);
        if (index < 0) return;
        if (flatPages) {
            navigateToFlatPage(flatPages, rowId, {scroll, highlight});
            return;
        }
        if (enablePagination) {
            const targetPage = Math.floor(index / pagination.pageSize);
            if (pagination.pageIndex !== targetPage) {
                pagination = {...pagination, pageIndex: targetPage};
            }
        }
        // Set highlight — will be cleared on user interaction
        if (highlight) highlightedRowId = rowId;
        if (!scroll) return;
        // After pagination update, scroll to the row
        import('svelte')
            .then(({tick}) => tick())
            .then(() => {
                // Bugfix-4 §C15: scope the row lookup to THIS datatable's
                // container so a modal-table navigation doesn't accidentally
                // scroll a different datatable mounted elsewhere on the page.
                const root = containerEl ?? document;
                const rows = root.querySelectorAll('.datatable tbody tr');
                const positionInPage = enablePagination ? index % pagination.pageSize : index;
                const targetRow = rows[positionInPage];
                targetRow?.scrollIntoView({behavior: 'smooth', block: 'center'});
            });
    }

    /** `navigateToRowId` over the pages cut by `opensPage`: the page that holds the row, and that row scrolled. */
    function navigateToFlatPage(pages: T[][], rowId: string, {scroll, highlight}: {scroll: boolean; highlight: boolean}) {
        const targetPage = pages.findIndex((page) => page.some((row) => getRowId(row) === rowId));
        if (targetPage >= 0 && pagination.pageIndex !== targetPage) pagination = {...pagination, pageIndex: targetPage};
        if (highlight) highlightedRowId = rowId;
        if (!scroll) return;
        import('svelte')
            .then(({tick}) => tick())
            .then(() => {
                const root = containerEl ?? document;
                const targetRow = [...root.querySelectorAll('.datatable tbody tr[data-row-id]')].find((tr) => tr.getAttribute('data-row-id') === rowId);
                targetRow?.scrollIntoView({behavior: 'smooth', block: 'center'});
            });
    }

    /** Get ordered columns info for external visibility control */
    export function getColumnsForVisibility(): Array<{id: string; header: string | (() => string); displayName?: string | (() => string); visible: boolean}> {
        return orderedColumns
            .filter((c) => {
                // Hide columns with no visible label (e.g. the checkbox selection column)
                const h = typeof c.header === 'function' ? c.header() : c.header;
                const dn = c.displayName ? (typeof c.displayName === 'function' ? c.displayName() : c.displayName) : undefined;
                return h !== '' || (dn !== undefined && dn !== '');
            })
            .map((c) => ({id: c.id, header: c.header, displayName: c.displayName, visible: columnVisibility[c.id] !== false}));
    }

    /** Toggle a column's visibility (external access) */
    export function toggleColumnVisibilityById(columnId: string) {
        toggleColumnVisibility(columnId);
    }

    /** Set column order (reorder columns) */
    export function setColumnOrder(newOrder: string[]) {
        reorderColumns(newOrder);
    }

    /** Reset column visibility, order and widths to defaults */
    export function resetColumnLayout() {
        resetColumns();
    }

    /** Set width for a specific column (for cross-table sync) */
    export function setColumnWidth(columnId: string, width: number) {
        prefs.setWidth(columnId, width);
    }

    /** Clear all selected rows (external access) */
    export function clearSelection() {
        clearAllSelection();
    }

    /** Clear all column filters (for external reset). */
    export function clearFilters() {
        columnFilters = {};
        onFiltersChange?.({});
    }

    /** Toggle selection for a specific row by ID (external access, e.g. Picker dblclick). */
    export function toggleRowSelectionById(rowId: string) {
        toggleRowSelection(rowId);
    }

    /** Row IDs currently rendered on the active page (after filters, sort, and pagination). */
    export function getPageRowIds(): string[] {
        return paginatedData.map((row) => getRowId(row));
    }

    /** All matching row IDs in display order, before pagination. */
    export function getSortedRowIds(): string[] {
        return sortedData.map((row) => getRowId(row));
    }
</script>

<div class="datatable-container" bind:this={containerEl}>
    <!-- The table: drawn inside the selection panel when it is on (77 SEL-A; the panel is its own component since SEL-C). -->
    {#snippet tableBody()}
        <!-- Table -->
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <div
            class="table-wrapper"
            data-testid="dt-scroll"
            onkeydown={() => {
                highlightedRowId = null;
            }}
        >
            <table class="datatable {tableLayout === 'auto' ? 'layout-auto' : ''}">
                <thead class={stickyHeader ? 'sticky-header' : undefined}>
                    <tr>
                        <!-- Selection column (multi mode: checkboxes, single mode: no column header) -->
                        {#if effectiveSelectionMode === 'multi'}
                            <th class="th-fixed th-select" style="width: {selectionColumnWidth};" data-testid="dt-select-header">
                                <div class="flex items-center justify-center gap-1">
                                    <!-- data-state publishes the tri-state of the header checkbox so it can be
                                         observed without reading the icon's CSS class. A checkbox by role (85 BTN-3
                                         D10): aria-checked says the same to a reader, "mixed" for a partial page. -->
                                    <button
                                        type="button"
                                        role="checkbox"
                                        class="checkbox-btn"
                                        aria-checked={isAllPageSelected ? 'true' : isSomePageSelected ? 'mixed' : 'false'}
                                        aria-label={$t('table.selectAllOnPage')}
                                        data-testid="dt-select-all"
                                        data-state={isAllPageSelected ? 'checked' : isSomePageSelected ? 'partial' : 'unchecked'}
                                        onclick={toggleAllPageRows}
                                    >
                                        {#if isAllPageSelected}
                                            <Check size={16} class="check-icon checked" />
                                        {:else if isSomePageSelected}
                                            <Check size={16} class="check-icon partial" />
                                        {:else}
                                            <span class="check-box"></span>
                                        {/if}
                                    </button>
                                    <!-- A toggle: a segment, so it rests on the header's own fill and fills when on.
                                         `filter-btn` is a marker: the column filter's click-outside reads it. -->
                                    <Button
                                        segment
                                        size="xs"
                                        display="icon"
                                        dense
                                        icon={Filter}
                                        pressed={showSelectedOnly}
                                        label={$t('table.showSelectedOnly')}
                                        class="filter-btn"
                                        data-testid="dt-show-selected-only"
                                        data-state={showSelectedOnly ? 'on' : 'off'}
                                        onclick={() => {
                                            showSelectedOnly = !showSelectedOnly;
                                        }}
                                    />
                                </div>
                            </th>
                        {/if}

                        <!-- Data columns -->
                        {#each visibleColumns as column}
                            {@const isSorted = sortState?.columnId === column.id}
                            {@const sortDir = isSorted ? sortState?.direction : null}
                            {@const hasFilter = columnFilters[column.id] !== undefined}
                            <th
                                class="th-data"
                                data-testid="dt-header-{column.id}"
                                data-sort={sortDir ?? 'none'}
                                aria-sort={column.sortable !== false && enableSorting ? (sortDir === 'asc' ? 'ascending' : sortDir === 'desc' ? 'descending' : 'none') : undefined}
                                class:sortable={column.sortable !== false && enableSorting}
                                class:th-fixed={column.pinned != null}
                                class:th-pinned-right={column.pinned === 'right'}
                                style="width: {columnWidths[column.id] || column.width || 150}px; min-width: {columnMinWidth(column)}px;{column.pinned === 'left' ? ' left: 0;' : column.pinned === 'right' ? ' right: 0;' : ''}{column.align ? ` text-align: ${column.align};` : ''}"
                            >
                                <DataTableColumnHeader {column} {sortDir} {hasFilter} {enableSorting} {enableColumnFilters} {enableColumnResize} {resizing} {columnFilters} {data} {boundaryData} bind:openFilterColumnId {toggleSort} {applyColumnFilter} {startResize} />
                            </th>
                        {/each}

                        <!-- Actions column -->
                        {#if showActionsColumn}
                            <th class="{stickyActions ? 'th-fixed' : ''} th-actions" style="width: {actionsColumnWidth};" data-testid="dt-actions-header">
                                {resolvedActionsLabel}
                            </th>
                        {/if}
                    </tr>
                </thead>
                <tbody class:dt-touching={touchOnMenuRow} onfocusin={holdOrderOnFocus} onfocusout={releaseOrderOnBlur}>
                    {#if isLoading}
                        <tr>
                            <td colspan={visibleColumns.length + (effectiveSelectionMode === 'multi' ? 1 : 0) + (showActionsColumn ? 1 : 0)} class="td-loading" data-testid="dt-loading">
                                <div class="loading-spinner"></div>
                                <span>{$t('common.loading') || 'Loading...'}</span>
                            </td>
                        </tr>
                    {:else if paginatedData.length === 0}
                        <tr>
                            <td colspan={visibleColumns.length + (effectiveSelectionMode === 'multi' ? 1 : 0) + (showActionsColumn ? 1 : 0)} class="td-empty" data-testid="dt-empty">
                                {emptyMessage || $t('common.noData') || 'No data available'}
                            </td>
                        </tr>
                    {:else}
                        <!-- Keyed by the row's id (86 ANIM step 2): a row moves with its cells, never hands them to another row. -->
                        {#each keyedRows as entry (entry.key)}
                            {@const row = entry.row}
                            {@const rowId = getRowId(row)}
                            {@const isSelected = rowSelection[rowId]}
                            {@const visibleRowActions = getVisibleRowActions(row)}
                            {@const isHighlighted = rowId === highlightedRowId || callerHighlighted.has(rowId)}
                            <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions (focusableRows: the row is a choice, PF-D24) -->
                            <tr
                                data-row-id={rowId}
                                data-selected={isSelected ? 'true' : 'false'}
                                data-highlighted={isHighlighted ? 'true' : 'false'}
                                class="{isSelected ? 'selected' : ''} {effectiveSelectionMode === 'single' || onRowClick ? 'clickable' : ''} {isHighlighted ? 'highlighted' : ''} {getRowClass?.(row) ?? ''}"
                                style={getRowStyle?.(row) ?? ''}
                                tabindex={focusableRows ? 0 : undefined}
                                onclick={() => {
                                    if (isRowSelectable && !isRowSelectable(row)) return;
                                    highlightedRowId = null;
                                    handleRowClick(row);
                                }}
                                onkeydown={(e) => {
                                    // Only on the row itself: Enter on a button inside it is that button's.
                                    if (!focusableRows || e.target !== e.currentTarget || (e.key !== 'Enter' && e.key !== ' ')) return;
                                    e.preventDefault();
                                    if (isRowSelectable && !isRowSelectable(row)) return;
                                    highlightedRowId = null;
                                    handleRowClick(row);
                                }}
                                ondblclick={() => {
                                    if (isRowSelectable && !isRowSelectable(row)) return;
                                    handleRowDoubleClick(row);
                                }}
                                onauxclick={(e) => {
                                    if (e.button === 1 && getRowHref) {
                                        const href = getRowHref(row);
                                        if (href) window.open(href, '_blank');
                                    }
                                }}
                                onmousedowncapture={handleRowMouseDown}
                                oncontextmenu={(e) => handleRowContextMenu(row, e)}
                                ontouchstartcapture={(e) => rowTouch.start(row, e)}
                                ontouchmovecapture={rowTouch.move}
                                ontouchendcapture={rowTouch.end}
                                ontouchcancelcapture={rowTouch.end}
                            >
                                <!-- Selection cell (multi mode only - shows checkboxes) -->
                                {#if effectiveSelectionMode === 'multi'}
                                    <td class="td-fixed td-select" data-testid="dt-select-cell-{rowId}">
                                        <div class="flex items-center justify-center gap-1">
                                            {#if !isRowSelectable || isRowSelectable(row)}
                                                {@const rowPartial = !isSelected && getRowSelectionState?.(row) === 'partial'}
                                                <button
                                                    type="button"
                                                    role="checkbox"
                                                    class="checkbox-btn"
                                                    aria-checked={isSelected ? 'true' : rowPartial ? 'mixed' : 'false'}
                                                    aria-label={$t('table.selectRow')}
                                                    data-testid="dt-row-checkbox-{rowId}"
                                                    data-state={isSelected ? 'checked' : rowPartial ? 'partial' : 'unchecked'}
                                                    onclick={(e) => {
                                                        e.stopPropagation();
                                                        toggleRowSelection(rowId);
                                                    }}
                                                >
                                                    {#if isSelected}
                                                        <Check size={16} class="check-icon checked" />
                                                    {:else if rowPartial}
                                                        <Check size={16} class="check-icon partial" />
                                                    {:else}
                                                        <span class="check-box"></span>
                                                    {/if}
                                                </button>
                                            {:else}
                                                {@const dTooltip = disabledRowTooltip?.(row) ?? null}
                                                {#if dTooltip}
                                                    <Tooltip html={dTooltip} label={$t('table.rowNotSelectable')} position="right" maxWidth="280px">
                                                        <span class="disabled-select-icon"><Ban size={16} /></span>
                                                    </Tooltip>
                                                {:else}
                                                    <div style="width:28px"></div>
                                                {/if}
                                            {/if}
                                            <!-- Invisible spacer matching filter button width for alignment -->
                                            <div class="invisible" style="width:20px" aria-hidden="true"></div>
                                        </div>
                                    </td>
                                {/if}

                                <!-- Data cells, keyed by the column: a hidden or moved column takes its cells with it. -->
                                {#each visibleColumns as column (column.id)}
                                    {@const cellContent = column.cell(row, cellContextOf(column))}
                                    <td
                                        class="td-data"
                                        class:td-fixed={column.pinned != null}
                                        class:td-pinned-right={column.pinned === 'right'}
                                        style="{column.pinned === 'left' ? 'left: 0;' : column.pinned === 'right' ? 'right: 0;' : ''}{column.align ? ` text-align: ${column.align};` : ''}"
                                        data-column-id={column.id}
                                    >
                                        <DataTableCellContent {cellContent} />
                                    </td>
                                {/each}

                                <!-- Actions cell -->
                                {#if showActionsColumn}
                                    <td class="{stickyActions ? 'td-fixed' : ''} td-actions" data-testid="dt-actions-cell-{rowId}">
                                        <div class="actions-row">
                                            {#if visibleRowActions.length > 0}
                                                <!-- D11: the row's menu. The menu is the table's ContextMenu, so the
                                                     popup is said by hand, `aria-expanded` always defined. `dense`: a
                                                     ⋮ per row, one above the other. `row-actions-btn` is a marker: the
                                                     keyboard's context menu finds the ⋮ by it. -->
                                                <Button
                                                    variant="ghost"
                                                    size="sm"
                                                    display="icon"
                                                    pill
                                                    dense
                                                    icon={MoreVertical}
                                                    label={resolvedActionsLabel}
                                                    class="row-actions-btn"
                                                    aria-haspopup="menu"
                                                    aria-expanded={contextMenuRow !== null && contextMenuAnchor !== null && getRowId(contextMenuRow) === rowId ? 'true' : 'false'}
                                                    data-testid="row-actions-{rowId}"
                                                    onclick={(e) => {
                                                        e.preventDefault();
                                                        e.stopPropagation();
                                                        openRowActionsMenu(row, e.currentTarget as HTMLElement);
                                                    }}
                                                />
                                            {/if}
                                        </div>
                                    </td>
                                {/if}
                            </tr>
                            {#if rowDetail?.open(row)}
                                <tr class="dt-row-detail" data-testid="dt-row-detail-{rowId}">
                                    <td colspan={visibleColumns.length + (effectiveSelectionMode === 'multi' ? 1 : 0) + (showActionsColumn ? 1 : 0)}>{@render rowDetail.content(row)}</td>
                                </tr>
                            {/if}
                        {/each}
                    {/if}
                </tbody>
                {#if hasFooterCells && !isLoading && footerSourceRows.length > 0}
                    <tfoot>
                        <tr>
                            {#if effectiveSelectionMode === 'multi'}
                                <td class="td-fixed td-select td-footer"></td>
                            {/if}
                            {#each visibleColumns as column}
                                {@const footerContent = computedFooterCells[column.id] ?? ''}
                                <td
                                    class="td-data td-footer"
                                    data-testid="dt-footer-{column.id}"
                                    class:td-fixed={column.pinned != null}
                                    class:td-pinned-right={column.pinned === 'right'}
                                    style="{column.pinned === 'left' ? 'left: 0;' : column.pinned === 'right' ? 'right: 0;' : ''}{column.align ? ` text-align: ${column.align};` : ''}"
                                >
                                    <DataTableCellContent cellContent={footerContent} />
                                </td>
                            {/each}
                            {#if showActionsColumn}
                                <td class="{stickyActions ? 'td-fixed' : ''} td-actions td-footer"></td>
                            {/if}
                        </tr>
                    </tfoot>
                {/if}
            </table>
        </div>
    {/snippet}

    <!-- Pagination - show only when enabled and items exceed smallest page size (or alwaysShowPagination) -->
    {#snippet pager(docked: boolean)}
        {#if externalPager}
            {@render externalPager(docked)}
        {:else}
            <DataTablePagination
                pageIndex={flatPages ? Math.min(pagination.pageIndex, flatPages.length - 1) : pagination.pageIndex}
                pageSize={pagination.pageSize}
                totalItems={filteredData.length}
                pageCount={flatPages?.length}
                {pageSizeOptions}
                {docked}
                onPageChange={handlePageChange}
                onPageSizeChange={handlePageSizeChange}
            />
        {/if}
    {/snippet}
    {#snippet noBar()}{/snippet}
    {#if panelOn}
        <SelectionPanel actions={panelActions} selectedCount={rowsToCopy.length} onClearSelection={clearAllSelection} pager={showPagination ? pager : undefined} head={selectionHead}>
            {@render tableBody()}
        </SelectionPanel>
    {:else}
        {#if selectionHead}
            {@render selectionHead(noBar)}
        {/if}
        {@render tableBody()}
        {#if showPagination}
            {@render pager(false)}
        {/if}
    {/if}
</div>

<!-- Context menu for right-click / long-press -->
{#if contextMenuRow != null && contextMenuPos != null}
    {@const cmRow = contextMenuRow}
    <ContextMenu x={contextMenuPos.x} y={contextMenuPos.y} items={rowMenuItems(cmRow)} anchorEl={contextMenuAnchor} origin={contextMenuOrigin} onAction={(id) => handleContextMenuAction(id, cmRow)} onClose={closeContextMenu} />
{/if}

<DataTableConfirms
    bind:this={confirms}
    {getRowId}
    {getRowDisplayName}
    onBulkDone={() => {
        rowSelection = {};
        onSelectionChange?.([]);
    }}
/>

<style>
    .datatable-container {
        width: 100%;
        position: relative;
    }

    .table-wrapper {
        overflow-x: auto;
        overflow-y: visible;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 8px;
        background: var(--lf-surface-card);
    }

    .datatable {
        width: 100%;
        border-collapse: collapse;
        table-layout: fixed;
        background: var(--lf-surface-card);
    }

    .datatable.layout-auto {
        table-layout: auto;
    }

    /* Header */
    thead {
        background: var(--lf-surface-panel);
    }

    th {
        padding: 0.5rem 0.5rem;
        text-align: left;
        font-size: 0.75rem;
        font-weight: 600;
        color: var(--lf-text-muted);
        border-bottom: 1px solid var(--lf-border-subtle);
        white-space: nowrap;
        position: relative;
        text-transform: uppercase;
        letter-spacing: 0.025em;
    }

    thead.sticky-header th {
        position: sticky;
        top: 0;
        z-index: 15;
        background: inherit;
    }

    thead.sticky-header .th-fixed {
        z-index: 25;
        background: var(--lf-surface-panel);
    }

    .th-fixed {
        position: sticky;
        z-index: 10;
        background: var(--lf-surface-panel);
    }

    .th-pinned-right {
        right: 0;
    }

    .td-pinned-right {
        right: 0;
    }

    .th-select {
        left: 0;
        text-align: center;
    }

    .th-actions {
        text-align: center;
        text-transform: none !important;
    }

    .th-actions.th-fixed {
        right: 0;
    }

    .th-data.sortable {
        cursor: pointer;
    }

    .th-data.sortable:hover {
        background: var(--lf-surface-neutral);
        color: var(--lf-text-secondary);
    }

    /* Body. A row paints the card and, over it, the tint of its state, `--dt-row-tint`, as one image layer: whatever
       its tint, the row is opaque, so a fixed cell (`background: inherit`) shows what the other cells of its row show
       and hides what scrolls under it. A translucent tint is the selection's: it is composited by the browser, over the
       card, from the role itself. A list that tints its own rows sets `--dt-row-tint`, never the row's background
       (AssetTable). Registered, so that a change of state fades and the highlight pulses. */
    @property --dt-row-tint {
        syntax: '<color>';
        inherits: true;
        initial-value: transparent;
    }

    /* A finger on a row: no text selection and no iOS callout (see `touchOnMenuRow`); a field keeps both. */
    tbody.dt-touching tr {
        -webkit-user-select: none;
        user-select: none;
        -webkit-touch-callout: none;
    }

    tbody.dt-touching tr :global(:is(input, textarea, [contenteditable]:not([contenteditable='false']))) {
        -webkit-user-select: text;
        user-select: text;
        -webkit-touch-callout: default;
    }

    tbody tr {
        --dt-row-tint: transparent;
        background: linear-gradient(var(--dt-row-tint), var(--dt-row-tint)) var(--lf-surface-card);
        transition: --dt-row-tint 0.15s;
    }

    tfoot tr {
        background: var(--lf-surface-panel);
    }

    .td-footer {
        border-top: 1px solid var(--lf-border-subtle);
        border-bottom: 0;
        font-weight: 700;
        color: var(--lf-text-primary);
    }

    tbody tr:hover {
        --dt-row-tint: var(--lf-surface-hover);
    }

    tbody :global(tr.selected) {
        --dt-row-tint: var(--lf-selected);
    }

    tbody :global(tr.clickable) {
        cursor: pointer;
    }

    tbody :global(tr.clickable):hover {
        --dt-row-tint: color-mix(in oklab, var(--lf-selected) 50%, transparent);
    }

    tbody :global(tr.clickable.selected) {
        --dt-row-tint: var(--lf-selected);
    }

    /* Row whose lot-analysis panel is currently open (F9): the steady selection tint, no pulse (persistent
       state, not a navigation flash) */
    tbody :global(tr.row-analyzed) {
        --dt-row-tint: var(--lf-selected);
    }

    tbody :global(tr.row-analyzed):hover {
        --dt-row-tint: color-mix(in oklab, var(--lf-checked) 20%, transparent);
    }

    @keyframes pulse-highlight {
        0%,
        100% {
            --dt-row-tint: var(--lf-selected);
        }
        50% {
            --dt-row-tint: color-mix(in oklab, var(--lf-checked) 20%, transparent);
        }
    }

    /* Highlighted row (navigateToRowId): the selection tint, pulsing three times on a deeper one. It wins over every
       other state, the pointer included, by coming last at the same specificity: an `!important` beats an animation,
       and stopped this pulse from its introduction (12/07/2026) to 19/10/2026. */
    tbody :global(tr.highlighted),
    tbody :global(tr.highlighted):hover {
        --dt-row-tint: var(--lf-selected);
    }

    tbody :global(tr.highlighted) {
        animation: pulse-highlight 0.6s ease-in-out 3;
    }

    /* A row reached by the keyboard (focusableRows): the focus ring drawn inside the row, meant to stay clear of a fixed
       cell (not checked by eye yet: the coupon tables, its first users, have none). */
    tbody tr:focus-visible {
        outline: 2px solid var(--lf-focus);
        outline-offset: -2px;
    }

    :global(tr.highlighted) td {
        border-bottom-color: color-mix(in oklab, var(--lf-checked) 20%, transparent);
    }

    /* On the selection tint the muted text falls under 4.5:1 (design system, rule 5; TC-15): inside a selected,
       highlighted or analyzed row, a muted caption, a cell's own or one an HtmlCell writes, turns secondary. */
    tbody :global(tr.selected) :global(.text-lf-muted),
    tbody :global(tr.highlighted) :global(.text-lf-muted),
    tbody :global(tr.row-analyzed) :global(.text-lf-muted) {
        color: var(--lf-text-secondary);
    }

    @media (prefers-reduced-motion: reduce) {
        tbody :global(tr.highlighted) {
            animation: none;
        }
    }

    td {
        padding: 0.625rem 0.5rem;
        font-size: 0.875rem;
        color: var(--lf-text-primary);
        border-bottom: 1px solid var(--lf-border-subtle);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 0;
    }

    .td-data {
        word-break: break-word;
    }

    /* Allow SimpleSelect dropdown to overflow outside td */
    td:has(:global(.cell-editable-select-wrapper)) {
        overflow: visible;
    }

    /* Ensure table rows with open SimpleSelect dropdown are on top */
    tbody tr:has(:global(.cell-editable-select-wrapper)) {
        position: relative;
        z-index: 1;
    }

    /* When dropdown is actually open (focus-within), bump z-index above sibling rows */
    tbody tr:focus-within {
        z-index: 10;
    }

    /* The row's two layers, card and tint, so the cell is opaque and the same colour as its row (see «Body»). */
    .td-fixed {
        position: sticky;
        z-index: 5;
        background: inherit;
    }

    .td-select {
        left: 0;
        text-align: center;
        max-width: none;
    }

    .td-actions {
        right: 0;
        max-width: none;
        white-space: normal;
    }

    .td-empty,
    .td-loading {
        text-align: center;
        padding: 3rem 2rem;
        color: var(--lf-text-muted);
        background: var(--lf-surface-card);
        height: 230px;
        vertical-align: middle;
    }

    .loading-spinner {
        display: inline-block;
        width: 1.5rem;
        height: 1.5rem;
        border: 2px solid var(--lf-surface-neutral);
        border-top-color: var(--lf-link);
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
        margin-bottom: 0.5rem;
    }

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    /* Checkbox */
    .disabled-select-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        margin: 0 auto;
        color: var(--lf-danger);
        opacity: 0.7;
    }

    .checkbox-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border: none;
        border-radius: 4px;
        background: transparent;
        cursor: pointer;
        margin: 0 auto;
    }

    .check-box {
        display: block;
        width: 16px;
        height: 16px;
        border: 1px solid var(--lf-border-input);
        border-radius: 3px;
        background: var(--lf-surface-field);
    }

    :global(.check-icon) {
        color: var(--lf-checked);
    }

    :global(.check-icon.checked) {
        color: var(--lf-checked);
    }

    :global(.check-icon.partial) {
        color: var(--lf-text-muted);
    }

    /* Actions */
    .actions-row {
        display: flex;
        justify-content: center;
    }

    /* Phones: the pinned selection and actions columns scroll with the table, header and cells alike (D-Y17, C-38).
       Each selector is one class more specific than the pin it undoes. A header cell keeps `position: sticky` and its
       `top: 0`, so the header row still sticks inside its scroll area: only the horizontal pin goes. */
    @media (max-width: 768px) {
        .datatable .td-select,
        .datatable .td-actions {
            position: static;
        }
        .datatable .th-select,
        .datatable .th-actions.th-fixed {
            left: auto;
            right: auto;
        }
    }

    /* Row status classes (used via getRowClass prop) */
    /* A deleted row fades its content, never its background (TC-21): a translucent cell let the content scrolling under
       a fixed cell show through. The cell is opaque, the danger tint at the strength the old 0.55 opacity gave it over
       the card; a veil of that background at 45 % over the content fades it as before, and lets the pointer through. */
    :global(tr.row-deleted) td {
        --dt-deleted-bg: color-mix(in srgb, var(--lf-danger-soft) 55%, var(--lf-surface-card));
        background: var(--dt-deleted-bg) !important;
    }

    :global(tr.row-deleted) td:not(.td-fixed) {
        position: relative;
    }

    :global(tr.row-deleted) td::after {
        content: '';
        position: absolute;
        inset: 0;
        background: color-mix(in srgb, var(--dt-deleted-bg) 45%, transparent);
        pointer-events: none;
    }

    /* Phones unpin the selection and actions cells (`position: static`): the veil needs its cell positioned there too. */
    @media (max-width: 768px) {
        :global(tr.row-deleted) td.td-fixed {
            position: relative;
        }
    }

    :global(tr.row-edited) td {
        background: var(--lf-info-soft) !important;
    }

    :global(tr.row-appended) td {
        background: var(--lf-success-soft) !important;
    }

    :global(tr.row-todo-blocker) td {
        background: var(--lf-danger-soft) !important;
    }

    :global(tr.row-stale) td {
        /* The warning tint, deeper with the stale days: --stale-opacity runs 0.04–0.4 (DataEditor), so the row
           reaches the whole tint at 0.4. */
        background: color-mix(in oklab, var(--lf-warning-soft) calc(var(--stale-opacity, 0.04) * 250%), transparent) !important;
    }
</style>
