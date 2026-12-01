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
    import {getAllContexts, mount, onDestroy, onMount, tick, unmount, untrack, type Component, type Snippet} from 'svelte';
    import {t} from '$lib/i18n';
    import {getUserStorageKey} from '$lib/utils/storage';
    import {Ban, Check, CheckSquare, ClipboardCopy, ClipboardList, Copy, Filter, Square} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import DataTablePagination from './DataTablePagination.svelte';
    import SelectionPanel from './SelectionPanel.svelte';
    import {selectionToolbarActions, type SelectionToolbarAction} from './selectionActions';
    import DataTableColumnHeader from './DataTableColumnHeader.svelte';
    import DataTableCellContent from './DataTableCellContent.svelte';
    import DataTableOffscreenRows from './DataTableOffscreenRows.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import ContextMenu from '$lib/components/ui/ContextMenu.svelte';
    import type {ContextMenuItem} from '$lib/components/ui/ContextMenu.svelte';
    import type {BulkAction, ColumnDef, ColumnWidthsState, FilterValue, FooterCellContent, FooterCells, PaginationState, RowAction, RowActions, SelectionState, SortState, VisibilityState} from './types';
    import {compareRowsByColumn, holdRowOrder, matchesColumnFilter, paginateFlat, reorderKeepingAbsent, withNewColumns} from './dataTableLogic';
    import {clearTimer} from '$lib/utils/core/clearTimer';
    import {writeTextToClipboard} from '$lib/utils/clipboard';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {cellScreenText, rowScreenText} from './rowCopyText';
    import {createRowTouch, isOnNativeMenuField, isOnRowControl, textSelectionTouches, type RowPress} from './rowTouch';

    interface Props {
        data: T[];
        columns: ColumnDef<T>[];
        getRowId: (row: T) => string;
        storageKey: string;
        enableSelection?: boolean;
        selectionMode?: 'multi' | 'single' | 'none';
        selectionColumnWidth?: string;
        /** Pre-selected row IDs when the table mounts. Useful when navigating back to a step. */
        initialSelectedIds?: string[];
        onSelectionChange?: (selectedIds: string[]) => void;
        selectedRowId?: string | null;
        onRowClick?: (row: T) => void;
        onRowDoubleClick?: (row: T) => void;
        enableActions?: boolean;
        actionsColumnWidth?: string;
        actionsLabel?: string;
        rowActions?: RowActions<T>;
        bulkActions?: BulkAction<T>[];
        enableSorting?: boolean;
        enableColumnFilters?: boolean;
        enableColumnResize?: boolean;
        enablePagination?: boolean;
        enableColumnVisibility?: boolean;
        defaultPageSize?: number;
        pageSizeOptions?: number[];
        emptyMessage?: string;
        isLoading?: boolean;
        getRowDisplayName?: (row: T) => string;
        /** Called when column filters change (for URL sync) */
        onFiltersChange?: (filters: Record<string, FilterValue>) => void;
        /** Initial filters to apply (from URL params) */
        initialFilters?: Record<string, FilterValue>;
        /** Optional function to add CSS classes to a row based on its data */
        getRowClass?: (row: T) => string;
        /** Optional function to add inline styles to a row (e.g. CSS custom properties) */
        getRowStyle?: (row: T) => string;
        /** Table layout mode: 'fixed' (default) or 'auto' (columns expand to fill space) */
        tableLayout?: 'fixed' | 'auto';
        /** Optional predicate: if returns false, row checkbox is hidden and row is excluded from bulk select */
        isRowSelectable?: (row: T) => boolean;
        /**
         * Optional (79 STK-2c): 'partial' draws an unselected row's checkbox in the mixed state, as the header's — a row that
         * stands for others, part of which are selected (the reward lots group). Selection itself is unchanged; null or
         * absent: the usual checked / unchecked.
         */
        getRowSelectionState?: (row: T) => 'partial' | null;
        /** Tooltip text for non-selectable rows (⊘ icon shown instead of checkbox). */
        disabledRowTooltip?: (row: T) => string | null;
        /** Whether the actions column is sticky (default: true) */
        stickyActions?: boolean;
        /** Whether the header sticks to the top of the vertical scroll viewport (default: true) */
        stickyHeader?: boolean;
        /** Offer the row's actions and its selection in the row menu (default: true). Off, a finger's long press still
         *  opens the menu, with the copies alone, and a mouse right click is the browser's. */
        enableContextMenu?: boolean;
        /**
         * Called whenever the sort state changes (column click on a sortable
         * header, or sort cleared). Consumers can use this to synchronize
         * external state (e.g. enabling/disabling row-grouping logic when no
         * sort is active).
         */
        onSortChange?: (state: SortState | null) => void;
        /**
         * Called with the row ids in display order — after "show selected only", the column
         * filters and the sort, across every page — once after mount and again whenever that
         * order changes (not on a page change, a resize, or new data in the same order).
         */
        onRowOrderChange?: (rowIds: string[]) => void;
        /**
         * Called whenever the internal "show selected only" toggle changes.
         * Consumers with external pagination can react to this to adjust
         * their displayed total count.
         */
        onShowSelectedOnlyChange?: (active: boolean) => void;
        /**
         * Optional: full unfiltered dataset for computing filter boundaries
         * (min/max sliders, currency ranges). When provided, filter boundaries
         * use this instead of `data`. Useful when `data` is a pre-paginated
         * slice and boundaries should reflect the whole dataset.
         */
        fullData?: T[];
        /** Called when a column is resized (for syncing across tables) */
        onColumnResize?: (columnId: string, width: number) => void;
        /**
         * Optional: if provided, middle-clicking (aux button) a row opens
         * the returned URL in a new tab. Use for rows that represent navigable
         * entities (e.g. assets, transactions).
         */
        getRowHref?: (row: T) => string | undefined;
        /** When true, show the pagination bar whenever there is at least 1 item,
         *  even if all items fit on the current page. Default: false (hide when
         *  all items fit on the smallest non-zero page size). */
        alwaysShowPagination?: boolean;
        /** Optional aggregate footer. Receives selected rows, or filtered rows when nothing is selected. */
        footerCells?: FooterCells<T>;
        /**
         * Optional (66 F7-c1): whether a row may start a page. With it the pages come from `paginateFlat` — fixed size,
         * but a row for which it is false joins the page of the row before it, overflowing it (a parent's charges stay
         * on its page) — and `navigateToRowId`, `getPageRowIds` and the pager follow those pages. Without it the pages
         * are the fixed slices they always were.
         */
        opensPage?: (row: T) => boolean;
        /**
         * Optional (66 TL-4): the rows a selected id is read from, when a selected row can be out of `data` and still
         * count (a closed group's ticked charges in the Bulk, which keep their tick as a row of another page does).
         * Absent: `data`.
         */
        selectionData?: readonly T[];
        /**
         * 77 SEL-A: the table draws its `bulkActions` itself, through the rule of `resolveSelectionAction` (hidden, off
         * with its reason, or on, always with the number of rows each one takes). The bar sits at the top of the table,
         * empty while nothing is selected; the actions come down into the dock at the bottom — above the
         * pagination, when the table pages — while that top is out of view (Q-SEL-8, Q-SEL-13). Off by default: tables
         * that pass `bulkActions` today without drawing them stay as they are until their lot.
         */
        selectionPanel?: boolean;
        /**
         * 77 SEL-D (Q-SEL-8): a section's head — its title and its own buttons — drawn by the table in place of the bar
         * at the top, with the bar placed where the head renders the snippet it is given. Drawn also when the selection
         * or the panel is off (then with no bar), so the section keeps one head.
         */
        selectionHead?: Snippet<[Snippet]>;
        /**
         * 77 SEL-B: the caller's pager, for a table whose pages are cut outside it (`enablePagination` off: the
         * transactions grouped with their charges). The table hosts it where its own pager would be — in the dock, under
         * the actions, when the selection panel is on — and passes `docked`. Drawn whenever given.
         */
        pager?: Snippet<[boolean]>;
        /**
         * 87 B3: content drawn under a row, across every column, while `open(row)` says so (a chart under the row the
         * user asked it for). The caller owns the open state and the control that toggles it (a row action or a button
         * in a cell): the table adds no event of its own.
         */
        rowDetail?: {open: (row: T) => boolean; content: Snippet<[T]>};
    }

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
    }: Props = $props();

    /** Dataset used for computing filter boundaries (min/max, currency ranges). */
    let boundaryData = $derived(fullData ?? data);

    // Derived: effective selection mode
    let effectiveSelectionMode = $derived(!enableSelection ? 'none' : selectionMode);

    // ============ State ============

    // Helper to get initial page size (avoids warning about capturing props in $state)
    function getInitialPageSize(): number {
        return defaultPageSize;
    }

    // Sorting
    let sortState = $state<SortState | null>(null);

    // Context menu
    let contextMenuRow = $state<T | null>(null);
    let contextMenuPos = $state<{x: number; y: number} | null>(null);
    /** What opened the row menu, taken when it opens: a finger's long
     *  press places it to the left of the finger and above (85 BTN-0); a mouse, a key and the ⋮ keep today's placement. */
    let contextMenuOrigin = $state<'pointer' | 'finger'>('pointer');
    /** The row and, when there is one (never from the ⋮), the data cell the menu opened on: the copies read them. */
    let contextMenuRowElement: HTMLElement | null = null;
    let contextMenuCell: HTMLElement | null = null;
    let contextMenuAnchor = $state<HTMLElement | null>(null);

    // Pagination
    let pagination = $state<PaginationState>({
        pageIndex: 0,
        pageSize: getInitialPageSize(),
    });

    // Column visibility — persist only EXPLICIT user overrides, never the full map. This
    // way a column's dynamic `hiddenByDefault` (which can flip once data loads, e.g. the
    // lots table's net-cost columns that appear only when an asset has FEE/TAX) is always
    // honored as the live default, and a stale persisted value can't keep a should-be-visible
    // column hidden. Reset clears the overrides and re-applies the current dynamic default.
    let columnVisibilityOverrides = $state<VisibilityState>({});
    let columnVisibility = $derived<VisibilityState>(Object.fromEntries(columns.map((c) => [c.id, c.id in columnVisibilityOverrides ? columnVisibilityOverrides[c.id] : !c.hiddenByDefault])));

    // Column widths
    let columnWidths = $state<ColumnWidthsState>({});

    // Column order
    let columnOrder = $state<string[]>([]);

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

    // Delete confirmation modal
    let showDeleteModal = $state(false);
    let pendingBulkAction = $state<BulkAction<T> | null>(null);
    /** The rows the pending bulk action acts on: its own part of the selection (77 SEL-A), listed and counted by the confirm. */
    let pendingBulkRows = $state<T[]>([]);

    // Row action confirmation modal
    let showRowActionModal = $state(false);
    let pendingRowAction = $state<{action: RowAction<T>; row: T} | null>(null);

    // Resize state
    let resizing = $state<{columnId: string; pointerId: number; startX: number; startWidth: number} | null>(null);

    // Highlighted row (set by navigateToRowId, cleared on user interaction)
    let highlightedRowId = $state<string | null>(null);

    /** A finger rests on a row (and for 100 ms after it lifts): the class `dt-touching` on the body of the table, so its
     *  text cannot be selected and iOS shows no callout — the long press opens the menu only, and the copies are in it
     *  (85 BTN-0, the developer's choice). A mouse never sets it. */
    let touchOnMenuRow = $state(false);

    /** The finger's one gesture on a row (85 BTN-0d): the long press opens the row menu. */
    const rowTouch = createRowTouch<T>({
        hasMenu: (row, rowElement) => hasFingerMenu(row, rowElement),
        openMenu: (press) => openRowMenu(press, 'finger'),
        setTouching: (on) => (touchOnMenuRow = on),
    });

    /** Bound on the root `.datatable-container` so `navigateToRowId` can scope
     *  its DOM lookup to this instance only (Bugfix-4 §C15). */
    let containerEl: HTMLDivElement | null = null;

    // ============ Storage Helpers ============

    function getStorageKey(suffix: string): string {
        return getUserStorageKey(`dataTable_${storageKey}_${suffix}`);
    }

    function loadFromStorage<V>(key: string, defaultValue: V): V {
        if (typeof window === 'undefined') return defaultValue;
        try {
            const stored = localStorage.getItem(key);
            return stored ? JSON.parse(stored) : defaultValue;
        } catch {
            return defaultValue;
        }
    }

    function saveToStorage(key: string, value: unknown): void {
        if (typeof window === 'undefined') return;
        try {
            localStorage.setItem(key, JSON.stringify(value));
        } catch {}
    }

    // ============ Derived State ============

    // Default column order
    let defaultColumnOrder = $derived(columns.map((c) => c.id));

    // Default column widths
    let defaultColumnWidths = $derived(Object.fromEntries(columns.map((c) => [c.id, c.width ?? 150])));

    // All columns in current order (for toolbar dropdown)
    let orderedColumns = $derived(columnOrder.map((id) => columns.find((c) => c.id === id)).filter((c): c is ColumnDef<T> => c !== undefined));

    // Visible and ordered columns (for table rendering)
    let visibleColumns = $derived(orderedColumns.filter((c) => columnVisibility[c.id] !== false));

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

    // Selected rows
    let selectedRows = $derived(
        Object.keys(rowSelection)
            .filter((id) => rowSelection[id])
            .map((id) => (selectionData ?? data).find((row) => getRowId(row) === id))
            .filter((r): r is T => r !== undefined),
    );

    let footerSourceRows = $derived(selectedRows.length > 0 ? selectedRows : filteredData);

    // ============ The selection panel (77 SEL-A) ============

    let panelOn = $derived(selectionPanel && effectiveSelectionMode === 'multi');
    /** The selected rows of every page, in the order of the table (85 BTN-0d): what «Copy rows» copies and what the bar
     *  counts. The ones a page outside the table keeps (`fullData`), the ones a selected id is read from out of `data`
     *  (`selectionData`: a closed group's ticked charges in the Bulk, 66 TL-4) and the ones a filter hides included; the
     *  table's own actions take `selectedRows`, and each says how many. */
    let rowsToCopy = $derived.by<T[]>(() => {
        if (!panelOn) return [];
        const chosen = (fullData ?? selectionData ?? data).filter((row) => rowSelection[getRowId(row)]);
        const column = sortState && enableSorting ? columns.find((c) => c.id === sortState!.columnId) : undefined;
        return column ? chosen.sort((a, b) => compareRowsByColumn(column, a, b, sortState!.direction)) : chosen;
    });
    let copyingRows = $state(false);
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
                      busy: copyingRows,
                      testid: 'selection-copy',
                      onClick: () => undefined,
                      menu: [
                          {id: 'rows', label: $t('table.copyRowsN', {values: {count: rowsToCopy.length}}), icon: ClipboardCopy, testid: 'selection-copy-rows', onClick: () => void copySelectedRows(false)},
                          {id: 'rows-header', label: $t('table.copyRowsWithHeaderN', {values: {count: rowsToCopy.length}}), icon: ClipboardList, testid: 'selection-copy-rows-header', onClick: () => void copySelectedRows(true)},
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

    let headerTooltipLongPressTimer: ReturnType<typeof setTimeout> | null = null;
    let suppressHeaderTooltipClick = false;

    function openHeaderTooltipDoc(url: string) {
        window.open(url, '_blank', 'noopener,noreferrer');
    }

    function handleHeaderTooltipDblClick(event: MouseEvent, url: string) {
        event.preventDefault();
        event.stopPropagation();
        openHeaderTooltipDoc(url);
    }

    function handleHeaderTooltipKeydown(event: KeyboardEvent, url: string) {
        if (event.key !== 'Enter' || !event.shiftKey) return;
        event.preventDefault();
        event.stopPropagation();
        openHeaderTooltipDoc(url);
    }

    function handleHeaderTooltipTouchStart(url: string) {
        suppressHeaderTooltipClick = false;
        headerTooltipLongPressTimer = clearTimer(headerTooltipLongPressTimer);
        headerTooltipLongPressTimer = setTimeout(() => {
            headerTooltipLongPressTimer = null;
            suppressHeaderTooltipClick = true;
            openHeaderTooltipDoc(url);
        }, 500);
    }

    function cancelHeaderTooltipLongPress() {
        headerTooltipLongPressTimer = clearTimer(headerTooltipLongPressTimer);
    }

    function handleHeaderTooltipGestureClick(event: MouseEvent) {
        if (!suppressHeaderTooltipClick) return;
        event.preventDefault();
        event.stopPropagation();
        suppressHeaderTooltipClick = false;
    }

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
        if (action.requireConfirm) {
            pendingBulkAction = action;
            pendingBulkRows = rows;
            showDeleteModal = true;
        } else {
            action.onClick(rows);
        }
    }

    function confirmBulkAction() {
        if (pendingBulkAction) {
            pendingBulkAction.onClick(pendingBulkRows);
            rowSelection = {};
            onSelectionChange?.([]);
        }
        showDeleteModal = false;
        pendingBulkAction = null;
        pendingBulkRows = [];
    }

    function cancelBulkAction() {
        showDeleteModal = false;
        pendingBulkAction = null;
        pendingBulkRows = [];
    }

    // Row action handlers
    function handleRowAction(action: RowAction<T>, row: T) {
        // A blocked action runs on no path (77 SEL-M): its item only says why.
        if (action.blocked?.(row)) return;
        if (action.requireConfirm) {
            pendingRowAction = {action, row};
            showRowActionModal = true;
        } else {
            action.onClick(row);
        }
    }

    function getVisibleRowActions(row: T): RowAction<T>[] {
        const actions = typeof rowActions === 'function' ? rowActions(row) : rowActions;
        return actions.filter((action) => !action.visible || action.visible(row));
    }

    function rowActionsToMenuItems(actions: RowAction<T>[], row: T): ContextMenuItem[] {
        return actions.map((action) => {
            const block = action.blocked?.(row) ?? null;
            return {
                id: action.id,
                label: typeof action.label === 'function' ? action.label(row) : action.label,
                icon: action.icon,
                variant: action.variant,
                blocked: block ? {hint: typeof block.hint === 'function' ? block.hint() : block.hint, reason: block.reason} : undefined,
                title: typeof action.title === 'function' ? action.title(row) : action.title,
                testid: typeof action.testid === 'function' ? action.testid(row) : action.testid,
                iconClass: action.iconClass?.(row),
                labelClass: typeof action.labelClass === 'function' ? action.labelClass(row) : action.labelClass,
            };
        });
    }

    /** The row menu opened by the ⋮ (or by the keyboard on it): the row's, with no cell. */
    function openRowActionsMenu(row: T, button: HTMLButtonElement): void {
        const rect = button.getBoundingClientRect();
        contextMenuRow = row;
        contextMenuAnchor = button;
        contextMenuOrigin = 'pointer';
        contextMenuRowElement = button.closest('tr');
        contextMenuCell = null;
        contextMenuPos = {x: rect.left, y: rect.bottom + 4};
    }

    function openRowMenu(press: RowPress<T>, origin: 'pointer' | 'finger'): void {
        contextMenuRow = press.row;
        contextMenuAnchor = null;
        contextMenuOrigin = origin;
        contextMenuRowElement = press.rowElement;
        contextMenuCell = press.target?.closest<HTMLElement>('td.td-data') ?? null;
        contextMenuPos = {x: press.x, y: press.y};
    }

    function closeContextMenu(): void {
        contextMenuRow = null;
        contextMenuPos = null;
        contextMenuAnchor = null;
        contextMenuRowElement = null;
        contextMenuCell = null;
    }

    /** Whether the row menu offers the selection of `row`. A single choice is made from the menu, never undone. */
    function offersSelection(row: T): boolean {
        if (!enableContextMenu || effectiveSelectionMode === 'none') return false;
        if (isRowSelectable && !isRowSelectable(row)) return false;
        return effectiveSelectionMode === 'multi' || !rowSelection[getRowId(row)];
    }

    /** Whether a mouse right click (or the keyboard) opens the row menu: it needs something of the row's own. A menu of the
     *  copies alone is a finger's: the mouse selects the text, and the browser's menu copies it. */
    function hasPointerMenu(row: T): boolean {
        return enableContextMenu && (getVisibleRowActions(row).length > 0 || offersSelection(row));
    }

    /** Whether a finger's long press opens the menu: a row with nothing to do, to select or to copy has none. */
    function hasFingerMenu(row: T, rowElement: HTMLElement): boolean {
        return hasPointerMenu(row) || rowScreenText(rowElement).trim() !== '';
    }

    /** A text selection already touched the row when the right button went down; null: no press seen (the keyboard). Read
     *  at the press because some systems select the word under a right click, before `contextmenu`. */
    let textSelectedAtPress: boolean | null = null;

    function handleRowMouseDown(event: MouseEvent): void {
        // The right button (or Ctrl+click on a Mac) alone: any other press says nothing of the menu that may follow.
        textSelectedAtPress = event.button === 2 || event.ctrlKey ? textSelectionTouches(event.currentTarget as HTMLElement) : null;
    }

    function handleRowContextMenu(row: T, event: MouseEvent): void {
        const finger = rowTouch.isFinger();
        const rowElement = event.currentTarget as HTMLElement;
        const textSelected = textSelectedAtPress ?? textSelectionTouches(rowElement);
        textSelectedAtPress = null;
        // The menu of a finger's long press on a standard button of the row (Android): neither the row's menu nor the
        // browser's opens over the button's name (85 D6).
        if (finger && isOnRowControl(event.target)) {
            event.preventDefault();
            return;
        }
        // A field inside the row keeps the browser's own menu, so «Paste» still works there (81 U15).
        if (isOnNativeMenuField(event.target)) return;
        if (finger) {
            if (!hasFingerMenu(row, rowElement)) return;
            event.preventDefault();
            // The timer opened this press's menu already: one menu, not two.
            if (rowTouch.opened()) return;
            rowTouch.claim();
        } else {
            // Selected text keeps the browser's menu: copy, search, translate (85 BTN-0d, Q-b).
            if (textSelected) return;
            if (!hasPointerMenu(row)) return;
            event.preventDefault();
        }
        const target = event.target instanceof Element ? event.target : null;
        // From the keyboard (Shift+F10, the Menu key) the event comes from the ⋮: open the menu on it, so Esc gives the
        // focus back to it.
        const actionsButton = finger ? null : target?.closest<HTMLButtonElement>('button.row-actions-btn');
        if (actionsButton) {
            openRowActionsMenu(row, actionsButton);
            return;
        }
        openRowMenu({row, rowElement, target, x: event.clientX, y: event.clientY}, finger ? 'finger' : 'pointer');
    }

    /** The table's own items of the row menu (85 BTN-0, BTN-0d), the same however it opened, after the row's actions:
     *  the selection, the cell, the row. An item that would copy nothing is not offered. */
    const SELECT_ID = '__lf-select';
    const COPY_CELL_ID = '__lf-copy-cell';
    const COPY_ROW_ID = '__lf-copy-row';
    const COPY_ROWS_ID = '__lf-copy-rows';

    function rowMenuItems(row: T): ContextMenuItem[] {
        const items = enableContextMenu ? rowActionsToMenuItems(getVisibleRowActions(row), row) : [];
        const own: ContextMenuItem[] = [];
        if (offersSelection(row)) {
            const selected = !!rowSelection[getRowId(row)];
            own.push({id: SELECT_ID, label: selected ? $t('common.deselect') : $t('common.select'), icon: (selected ? Square : CheckSquare) as unknown as Component, testid: 'context-menu-select'});
        }
        if (contextMenuCell && cellScreenText(contextMenuCell) !== '') own.push({id: COPY_CELL_ID, label: $t('table.copyCell'), icon: Copy as unknown as Component, testid: 'context-menu-copy-cell'});
        if (contextMenuRowElement && rowScreenText(contextMenuRowElement).trim() !== '') own.push({id: COPY_ROW_ID, label: $t('table.copyRow'), icon: ClipboardCopy as unknown as Component, testid: 'context-menu-copy-row'});
        // On a selected row with others: the selected rows too (the bar's «Copy ▾» is out of a phone's bar at the top).
        if (rowSelection[getRowId(row)] && rowsToCopy.length >= 2) own.push({id: COPY_ROWS_ID, label: $t('table.copyRowsN', {values: {count: rowsToCopy.length}}), icon: ClipboardList as unknown as Component, testid: 'context-menu-copy-rows'});
        if (own.length === 0) return items;
        return items.length > 0 ? [...items, {type: 'separator'}, ...own] : own;
    }

    /** Copies what the screen shows (privacy masks included), started inside the tap that chose the item. */
    function copyFromRow(kind: 'cell' | 'row'): void {
        const source = kind === 'cell' ? contextMenuCell : contextMenuRowElement;
        if (!source) return;
        const text = kind === 'cell' ? cellScreenText(source) : rowScreenText(source);
        let writing: Promise<void>;
        try {
            writing = writeTextToClipboard(text);
        } catch (refusal) {
            writing = Promise.reject(refusal);
        }
        writing.then(
            () => notify({name: `table.${kind}.copied`, detail: {chars: text.length}, toast: {variant: 'success', message: $t(kind === 'cell' ? 'table.cellCopied' : 'table.rowCopied'), duration: 2000}}),
            () => notify({name: 'table.copy.failed', detail: {kind}, toast: {variant: 'error', message: $t('table.copyFailed')}}),
        );
    }

    /** Rows drawn at a time off screen: a selection of hundreds never blocks the page. */
    const OFFSCREEN_ROWS = 50;
    const cellContexts = getAllContexts();

    /** The text of rows the table does not draw now (other pages, hidden by a filter), from the same cells (Q-c). */
    async function offscreenRowTexts(rows: T[]): Promise<Map<string, string>> {
        const texts = new Map<string, string>();
        for (let start = 0; start < rows.length; start += OFFSCREEN_ROWS) {
            if (!containerEl) break;
            const drawn = mount(DataTableOffscreenRows, {
                target: containerEl,
                props: {rows: rows.slice(start, start + OFFSCREEN_ROWS), columns: visibleColumns as ColumnDef<unknown>[], getRowId: getRowId as (row: unknown) => string},
                context: cellContexts,
            });
            try {
                // The cells settle: their effects first, then a turn of the page between one block and the next.
                await tick();
                await new Promise((resolve) => setTimeout(resolve, 0));
                for (const element of containerEl?.querySelectorAll<HTMLElement>('tr[data-copy-row-id]') ?? []) texts.set(element.dataset.copyRowId ?? '', rowScreenText(element));
            } finally {
                await unmount(drawn);
            }
        }
        return texts;
    }

    async function copySelectedRows(withHeader: boolean): Promise<void> {
        if (copyingRows) return;
        const rows = rowsToCopy;
        copyingRows = true;
        try {
            const onScreen = new Map([...(containerEl?.querySelectorAll<HTMLElement>('tr[data-row-id]') ?? [])].map((element) => [element.dataset.rowId ?? '', element]));
            const missing = rows.filter((row) => !onScreen.has(getRowId(row)));
            // With every row on screen the write starts inside the tap, before anything is awaited: on plain HTTP the
            // browser copies only there. Rows of other pages are drawn first, a short wait (`clipboard.ts`).
            const drawn = missing.length > 0 ? await offscreenRowTexts(missing) : new Map<string, string>();
            if (destroyed) return;
            const lines = rows.map((row) => {
                const element = onScreen.get(getRowId(row));
                return element ? rowScreenText(element) : (drawn.get(getRowId(row)) ?? '');
            });
            if (withHeader) lines.unshift([...(containerEl?.querySelectorAll('thead th.th-data') ?? [])].map((head) => cellScreenText(head.querySelector('.header-text') ?? head)).join('\t'));
            const text = lines.join('\n');
            await writeTextToClipboard(text);
            notify({name: 'table.rows.copied', detail: {rows: rows.length, header: withHeader, chars: text.length}, toast: {variant: 'success', message: $t('table.rowsCopied', {values: {count: rows.length}}), duration: 2000}});
        } catch {
            notify({name: 'table.copy.failed', detail: {kind: 'rows'}, toast: {variant: 'error', message: $t('table.copyFailed')}});
        } finally {
            copyingRows = false;
        }
    }

    function handleContextMenuAction(actionId: string, row: T): void {
        if (actionId === SELECT_ID) {
            closeContextMenu();
            // A single choice goes through the row's click: its caller chooses there (`onRowClick`).
            if (effectiveSelectionMode === 'single') handleRowClick(row);
            else toggleRowSelection(getRowId(row));
            return;
        }
        if (actionId === COPY_ROWS_ID) {
            closeContextMenu();
            void copySelectedRows(false);
            return;
        }
        if (actionId === COPY_CELL_ID || actionId === COPY_ROW_ID) {
            copyFromRow(actionId === COPY_CELL_ID ? 'cell' : 'row');
            closeContextMenu();
            return;
        }
        const action = getVisibleRowActions(row).find((candidate) => candidate.id === actionId);
        closeContextMenu();
        if (action) handleRowAction(action, row);
    }

    function confirmRowAction() {
        if (pendingRowAction) {
            pendingRowAction.action.onClick(pendingRowAction.row);
        }
        showRowActionModal = false;
        pendingRowAction = null;
    }

    function cancelRowAction() {
        showRowActionModal = false;
        pendingRowAction = null;
    }

    function handlePageChange(pageIndex: number) {
        pagination = {...pagination, pageIndex};
    }

    function handlePageSizeChange(pageSize: number) {
        pagination = {pageIndex: 0, pageSize};
        saveToStorage(getStorageKey('pageSize'), pageSize >= 999999 ? 0 : pageSize);
    }

    function toggleColumnVisibility(columnId: string) {
        const current = columnVisibility[columnId] ?? true;
        columnVisibilityOverrides = {...columnVisibilityOverrides, [columnId]: !current};
        saveToStorage(getStorageKey('columnVisibilityOverrides'), columnVisibilityOverrides);
    }

    function resetColumns() {
        columnVisibilityOverrides = {};
        columnWidths = {...defaultColumnWidths};
        columnOrder = [...defaultColumnOrder];
        columnFilters = {};
        saveToStorage(getStorageKey('columnVisibilityOverrides'), {});
        saveToStorage(getStorageKey('columnWidths'), defaultColumnWidths);
        saveToStorage(getStorageKey('columnOrder'), defaultColumnOrder);
    }

    function reorderColumns(newOrder: string[]) {
        // The chooser lists only the columns on screen: a column away now keeps its place after the one it followed (Y-27).
        const order = reorderKeepingAbsent(columnOrder, newOrder, defaultColumnOrder);
        columnOrder = order;
        saveToStorage(getStorageKey('columnOrder'), order);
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

    // ============ Resize ============
    // A handle answers Pointer Events, so a finger or a pen resizes a column like a mouse (D-Y18). The drag starts from
    // the width the column is drawn at, and the drawn width follows the pointer (C-62): a table that shares its spare
    // width among its columns (`tableLayout="auto"`, or a fixed table narrower than its box) draws a column wider than
    // the width it is given, so the width written is corrected on the cell until the drawn one matches.

    /** The header cell being resized: a plain variable, read only while dragging. */
    let resizeCell: HTMLElement | null = null;

    function startResize(columnId: string, event: PointerEvent) {
        if (event.pointerType === 'mouse' && event.button !== 0) return;
        event.preventDefault();
        event.stopPropagation();
        const handle = event.currentTarget instanceof HTMLElement ? event.currentTarget : null;
        try {
            handle?.setPointerCapture?.(event.pointerId);
        } catch {
            // A pointer the browser no longer tracks: the document listeners below still see its moves.
        }
        resizeCell = handle?.closest('th') ?? null;
        resizing = {
            columnId,
            pointerId: event.pointerId,
            startX: event.clientX,
            startWidth: resizeCell?.getBoundingClientRect().width || columnWidths[columnId] || columns.find((c) => c.id === columnId)?.width || 150,
        };
        document.addEventListener('pointermove', handleResize);
        document.addEventListener('pointerup', stopResize);
        document.addEventListener('pointercancel', stopResize);
    }

    function handleResize(event: PointerEvent) {
        if (!resizing || event.pointerId !== resizing.pointerId) return;
        const {columnId, startWidth, startX} = resizing;
        const col = columns.find((c) => c.id === columnId);
        const minWidth = col?.minWidth ?? 50;
        const maxWidth = col?.maxWidth ?? 600;
        const target = Math.min(maxWidth, Math.max(minWidth, startWidth + event.clientX - startX));
        columnWidths = {...columnWidths, [columnId]: fitDrawnWidth(target, columnWidths[columnId] ?? target, minWidth, maxWidth)};
    }

    /**
     * The width to give the header cell being resized so that it is drawn `target` px wide. The cell is measured after
     * each guess: the first scales the given width by drawn/given, the next ones are secant steps. On a table that draws
     * every column at its given width (fixed, wider than its box) the first guess is exact.
     */
    function fitDrawnWidth(target: number, given: number, minWidth: number, maxWidth: number): number {
        const cell = resizeCell;
        if (!cell) return target;
        const clamp = (width: number) => Math.min(maxWidth, Math.max(minWidth, width));
        const draw = (width: number) => {
            cell.style.width = `${width}px`;
            cell.style.minWidth = `${width}px`;
            return cell.getBoundingClientRect().width;
        };
        let previous = {width: given, drawn: cell.getBoundingClientRect().width};
        let width = clamp(previous.drawn > 0 ? (given * target) / previous.drawn : target);
        for (let step = 0; step < 4; step++) {
            const drawn = draw(width);
            if (Math.abs(drawn - target) < 0.5) break;
            const slope = (drawn - previous.drawn) / (width - previous.width);
            const next = clamp(Number.isFinite(slope) && slope > 0 ? width + (target - drawn) / slope : width + target - drawn);
            previous = {width, drawn};
            if (Math.abs(next - width) < 0.1) break;
            width = next;
        }
        return Math.round(width * 10) / 10;
    }

    function stopResize(event?: PointerEvent) {
        if (event && resizing && event.pointerId !== resizing.pointerId) return;
        if (resizing) {
            const finalWidth = columnWidths[resizing.columnId];
            saveToStorage(getStorageKey('columnWidths'), columnWidths);
            if (finalWidth != null) onColumnResize?.(resizing.columnId, finalWidth);
        }
        endResize();
    }

    function endResize() {
        resizing = null;
        resizeCell = null;
        document.removeEventListener('pointermove', handleResize);
        document.removeEventListener('pointerup', stopResize);
        document.removeEventListener('pointercancel', stopResize);
    }

    /** A column's minimum width: the user's width once they resized it (its width differs from the default), so a table
     *  laid out `auto` keeps it (C-62); otherwise the column's own minimum. */
    function columnMinWidth(column: ColumnDef<T>): number {
        const width = columnWidths[column.id];
        return width != null && width !== defaultColumnWidths[column.id] ? width : column.minWidth || 60;
    }

    // ============ Lifecycle ============

    onMount(() => {
        // Load preferences
        const storedPageSize = loadFromStorage<number>(getStorageKey('pageSize'), defaultPageSize);
        pagination = {...pagination, pageSize: storedPageSize === 0 ? 999999 : storedPageSize};

        // Load only explicit user overrides; effective visibility is derived from the
        // live `hiddenByDefault` default merged with these overrides (see declaration).
        // Every stored override is kept, a column absent now included: the Δ period columns
        // arrive after the first render, and their choice must hold when they do (Y-27).
        const storedOverrides = loadFromStorage<VisibilityState | null>(getStorageKey('columnVisibilityOverrides'), null);
        if (storedOverrides) {
            columnVisibilityOverrides = {...storedOverrides};
        }

        columnWidths = loadFromStorage(getStorageKey('columnWidths'), defaultColumnWidths);
        columnOrder = loadFromStorage(getStorageKey('columnOrder'), defaultColumnOrder);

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

    onDestroy(cancelHeaderTooltipLongPress);
    onDestroy(endResize);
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

    // Sync column order/widths when columns change dynamically (e.g. the Δ period columns, which
    // arrive once the backend lists them and change with the date range). A column absent now
    // keeps its place, its visibility override and its width, so they hold when it comes back:
    // only a column never seen is added, at its natural place, and nothing is pruned (Y-27).
    // Visibility needs no handling: it is derived from each column's live `hiddenByDefault`
    // plus the user's overrides.
    $effect(() => {
        const nextOrder = withNewColumns(columnOrder, defaultColumnOrder);
        if (nextOrder.length !== columnOrder.length) {
            const newIds = nextOrder.filter((id) => !columnOrder.includes(id));
            columnOrder = nextOrder;
            saveToStorage(getStorageKey('columnOrder'), columnOrder);

            // A width for the new columns only: a column that comes back keeps the one it had.
            const updatedWidths = {...columnWidths};
            for (const id of newIds) {
                if (updatedWidths[id] === undefined) updatedWidths[id] = columns.find((c) => c.id === id)?.width ?? 150;
            }
            columnWidths = updatedWidths;
        }

        // Initial fallback (first mount before localStorage loads)
        if (columnOrder.length === 0) {
            columnOrder = [...defaultColumnOrder];
        }
        if (Object.keys(columnWidths).length === 0) {
            columnWidths = {...defaultColumnWidths};
        }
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
        columnWidths = {...columnWidths, [columnId]: width};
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
                                         observed without reading the icon's CSS class. -->
                                    <button type="button" class="checkbox-btn" data-testid="dt-select-all" data-state={isAllPageSelected ? 'checked' : isSomePageSelected ? 'partial' : 'unchecked'} onclick={toggleAllPageRows}>
                                        {#if isAllPageSelected}
                                            <Check size={16} class="check-icon checked" />
                                        {:else if isSomePageSelected}
                                            <Check size={16} class="check-icon partial" />
                                        {:else}
                                            <span class="check-box"></span>
                                        {/if}
                                    </button>
                                    <button
                                        type="button"
                                        class="filter-btn"
                                        class:active={showSelectedOnly}
                                        data-testid="dt-show-selected-only"
                                        data-state={showSelectedOnly ? 'on' : 'off'}
                                        onclick={() => {
                                            showSelectedOnly = !showSelectedOnly;
                                        }}
                                        title={$t('table.showSelectedOnly')}
                                        aria-label={$t('table.showSelectedOnly')}
                                    >
                                        <Filter size={12} />
                                    </button>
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
                                class:sortable={column.sortable !== false && enableSorting}
                                class:th-fixed={column.pinned != null}
                                class:th-pinned-right={column.pinned === 'right'}
                                style="width: {columnWidths[column.id] || column.width || 150}px; min-width: {columnMinWidth(column)}px;{column.pinned === 'left' ? ' left: 0;' : column.pinned === 'right' ? ' right: 0;' : ''}{column.align ? ` text-align: ${column.align};` : ''}"
                            >
                                <DataTableColumnHeader
                                    {column}
                                    {sortDir}
                                    {hasFilter}
                                    {enableSorting}
                                    {enableColumnFilters}
                                    {enableColumnResize}
                                    {resizing}
                                    {columnFilters}
                                    {data}
                                    {boundaryData}
                                    bind:openFilterColumnId
                                    {toggleSort}
                                    {applyColumnFilter}
                                    {startResize}
                                    {handleHeaderTooltipGestureClick}
                                    {handleHeaderTooltipDblClick}
                                    {handleHeaderTooltipKeydown}
                                    {handleHeaderTooltipTouchStart}
                                    {cancelHeaderTooltipLongPress}
                                />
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
                        {#each paginatedData as row}
                            {@const rowId = getRowId(row)}
                            {@const isSelected = rowSelection[rowId]}
                            {@const visibleRowActions = getVisibleRowActions(row)}
                            <tr
                                data-row-id={rowId}
                                data-selected={isSelected ? 'true' : 'false'}
                                data-highlighted={rowId === highlightedRowId ? 'true' : 'false'}
                                class="{isSelected ? 'selected' : ''} {effectiveSelectionMode === 'single' || onRowClick ? 'clickable' : ''} {rowId === highlightedRowId ? 'highlighted' : ''} {getRowClass?.(row) ?? ''}"
                                style={getRowStyle?.(row) ?? ''}
                                onclick={() => {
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
                                                    class="checkbox-btn"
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
                                                    <Tooltip html={dTooltip} position="right" maxWidth="280px">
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

                                <!-- Data cells -->
                                {#each visibleColumns as column}
                                    {@const cellContent = column.cell(row)}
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
                                                <button
                                                    type="button"
                                                    class="row-actions-btn"
                                                    data-testid="row-actions-{rowId}"
                                                    aria-label={resolvedActionsLabel}
                                                    title={resolvedActionsLabel}
                                                    onclick={(e) => {
                                                        e.preventDefault();
                                                        e.stopPropagation();
                                                        openRowActionsMenu(row, e.currentTarget);
                                                    }}
                                                >
                                                    ⋮
                                                </button>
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

<!-- Confirm modal for bulk actions -->
<ConfirmModal
    danger={pendingBulkAction?.variant === 'danger'}
    items={pendingBulkRows.map((row) => (getRowDisplayName ? getRowDisplayName(row) : String(getRowId(row))))}
    itemsLabel={`${pendingBulkRows.length} ${$t('table.items')}`}
    message={pendingBulkAction?.confirmMessage ? (typeof pendingBulkAction.confirmMessage === 'function' ? pendingBulkAction.confirmMessage(pendingBulkRows.length) : pendingBulkAction.confirmMessage) : `${$t('table.confirmBulkAction')} ${pendingBulkRows.length} ${$t('table.items')}?`}
    confirmText={pendingBulkAction?.confirmText ? (typeof pendingBulkAction.confirmText === 'function' ? pendingBulkAction.confirmText() : pendingBulkAction.confirmText) : undefined}
    onCancel={cancelBulkAction}
    onConfirm={confirmBulkAction}
    open={showDeleteModal}
    title={$t('common.confirm')}
/>

<!-- Confirm modal for single row actions -->
<ConfirmModal
    danger={pendingRowAction?.action.variant === 'danger'}
    items={pendingRowAction ? [getRowDisplayName ? getRowDisplayName(pendingRowAction.row) : String(getRowId(pendingRowAction.row))] : []}
    message={pendingRowAction?.action.confirmMessage ? (typeof pendingRowAction.action.confirmMessage === 'function' ? pendingRowAction.action.confirmMessage(pendingRowAction.row) : pendingRowAction.action.confirmMessage) : $t('common.confirmDelete')}
    onCancel={cancelRowAction}
    onConfirm={confirmRowAction}
    open={showRowActionModal}
    title={$t('common.confirm')}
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

    /* The "show selected only" button of the selection header; the column headers carry their own copy (DataTableColumnHeader.svelte). */
    .filter-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        border: none;
        border-radius: 4px;
        background: transparent;
        color: var(--lf-text-muted);
        cursor: pointer;
        transition: all 0.15s;
    }

    .filter-btn:hover {
        background: var(--lf-surface-neutral);
        color: var(--lf-text-primary);
    }

    .filter-btn.active {
        background: var(--lf-checked);
        color: var(--lf-on-checked);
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

    .row-actions-btn {
        display: inline-flex;
        height: 1.75rem;
        width: 1.75rem;
        align-items: center;
        justify-content: center;
        border: 0;
        border-radius: 9999px;
        background: transparent;
        color: var(--lf-text-muted);
        cursor: pointer;
        font-size: 1.25rem;
        line-height: 1;
        transition:
            background-color 0.15s,
            color 0.15s;
    }

    .row-actions-btn:hover,
    .row-actions-btn:focus-visible {
        background: var(--lf-surface-neutral);
        color: var(--lf-text-primary);
        outline: none;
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
