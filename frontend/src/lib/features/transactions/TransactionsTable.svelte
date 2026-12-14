<!--
  TransactionsTable.svelte — read-view of /transactions list.

  Step 5 of plan-phase07-transaction-Part4.prompt.md.

  Responsibilities:
  - Always-pair-adjacent rendering: linked TX (TRANSFER, FX_CONVERSION) are always
    rendered as adjacent rows; giver (out, qty<0 or cash<0) above, receiver (in)
    below. When the partner is filtered out of `mainRows`, it is shown as a
    "ghost row" with reduced opacity (taken from `partnerRows`). Broker tint is
    uniform across all rows (ghost or not). Direction arrows (⬇/⬆) appear in
    the Links column for each half of a pair.
  - Pair-never-split paginator: pairs are kept on the same page; if a pair would
    cross a page boundary it is pushed entirely to the next page.
  - Columns: date, type-icon, quantity (📈/📉), cash, links (event dot + pair
    arrows + 🔗), asset, broker, tags. Selection + actions managed by DataTable.
  - GoTo / row actions are emitted via callbacks; this component does not
    perform navigation or open modals on its own.
  - Linked charges (project 66, F5): with no sort and no filter on the type, a parent's FEE/TAX fold under it (badge
    «N charges», 🔗 on both); open, they follow it, pages never split the group. Rules in `txTableRows.ts`.

  Pattern: Svelte 5 runes, dark mode, `data-testid` everywhere.
-->
<script lang="ts">
    import {_ as t, locale} from '$lib/i18n';
    import {untrack, onMount} from 'svelte';
    import {goto} from '$app/navigation';
    import {BookOpen, Eye, FoldVertical, Pencil, Copy, Trash2, UnfoldVertical, Unlink} from 'lucide-svelte';

    import DataTable from '$lib/components/table/DataTable.svelte';
    import DataTablePagination from '$lib/components/table/DataTablePagination.svelte';
    import type {BulkAction, FilterValue, HeaderAction, RowAction, SortState} from '$lib/components/table/types';

    import {assetStoreVersion, ensureAssetsLoaded} from '$lib/stores/reference/assetStore';
    import {ensureCurrenciesLoaded, currencyStoreVersion} from '$lib/stores/reference/currencyStore';
    import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
    import {getTxTypeDocUrl, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {canEditBroker, getPairedAccessLevel, brokerStoreVersion} from '$lib/stores/reference/brokerStore';
    import {buildTxColumns} from './table/txTableColumns';
    import './table/TransactionsTable.css';
    import {attachOverflowMarqueeToDescendants} from '$lib/actions/scrollOnOverflow';

    // Sentinel keep-imports (used in reactive expressions but not statically referenced).
    void $currencyStoreVersion;

    // Hydrate stores used by the cell renderers.
    void ensureAssetsLoaded();
    ensureCurrenciesLoaded($locale ?? 'en');

    // =========================================================================
    // Types (re-exported from shared)
    // =========================================================================

    export type {TXReadItem, AssetEvent} from './types';
    import type {TXReadItem, AssetEvent} from './types';

    /** Display row = TXReadItem + decoration metadata for adjacency rendering (`txTableRows.ts`). */
    export type {DisplayRow} from './txTableRows';
    import {buildDisplayRows, countsOnPage, foldCharges, paginateRows, partnerLookupOf, type DisplayRow} from './txTableRows';
    import {matchesColumnFilter} from '$lib/components/table/dataTableLogic';

    interface Props {
        mainRows: TXReadItem[];
        partnerRows: TXReadItem[];
        brokers: BrokerLike[];
        eventTooltipMap: Map<number, AssetEvent>;
        /** 1-based current page (default 1). */
        currentPage?: number;
        /** Target page size — pairs may push effective size to N±1. Default 50. */
        pageSize?: number;
        onSelectionChange?: (rows: TXReadItem[]) => void;
        onLinkedPairClick?: (row: TXReadItem) => void;
        onEditRow?: (row: TXReadItem) => void;
        onCloneRow?: (row: TXReadItem) => void;
        onDeleteRow?: (row: TXReadItem) => void;
        onViewRow?: (row: TXReadItem) => void;
        onSplitRow?: (row: TXReadItem) => void;
        onPageChange?: (page: number) => void;
        onPageSizeChange?: (pageSize: number) => void;
        /** Bidirectional URL filter sync. When provided, header column filters
         *  are emitted (keyed by `urlKey` or column id). The parent serializes
         *  to URL query params and passes them back via `initialFilters`. */
        onFiltersChange?: (filters: Record<string, FilterValue>) => void;
        initialFilters?: Record<string, FilterValue>;
        /** IDs of rows that cannot be selected (shown as ⊘ with tooltip). */
        disabledIds?: Set<number>;
        /** Tooltip function for disabled rows. Receives broker_id. */
        disabledRowTooltipFn?: (brokerId: number) => string;
        /** Override double-click handler (default: view row). */
        onRowDoubleClickOverride?: (row: TXReadItem) => void;
        /** No ⋮ column and no action that changes a row (the picker, the read-only lists): the row menu keeps «View», where
         *  the page gave it, and the guide of the type. */
        hideActions?: boolean;
        /** Column IDs to exclude from the table (e.g. ['links', 'tags', 'id']). */
        hiddenColumns?: string[];
        /** Override localStorage key for column preferences (default: "transactions-list"). */
        storageKeyOverride?: string;
        /** Compact/embedded mode: disables selection, pagination, filters, sorting,
         *  column visibility toggle, and row actions. Used by dashboard home. */
        compact?: boolean;
        /** 77 SEL-B: no checkboxes where nothing can act on a selection (the dashboard's tab, a broker the reader cannot edit). */
        selectable?: boolean;
        /**
         * 77 SEL-B: the bulk actions of the shared selection panel (the bar at the top of the table, the dock at its
         * bottom), on the transactions. Given, the table draws them through the rule of `resolveSelectionAction` (each
         * action on its own rows, with their number); absent, the page draws its own bar.
         */
        selectionActions?: BulkAction<TXReadItem>[];
        /** 66 TL-19: the «open all / close all» button in the Type column's head, on the grouped list. Off where the table
         *  is not a page of its own (the Bulk's picker). */
        chargesToggleAll?: boolean;
    }

    let {
        mainRows = [],
        partnerRows = [],
        brokers = [],
        eventTooltipMap = new Map(),
        currentPage = 1,
        pageSize = 50,
        onSelectionChange,
        onLinkedPairClick,
        onEditRow,
        onCloneRow,
        onDeleteRow,
        onViewRow,
        onSplitRow,
        onPageChange,
        onPageSizeChange,
        onFiltersChange,
        initialFilters,
        disabledIds,
        disabledRowTooltipFn,
        onRowDoubleClickOverride,
        hideActions = false,
        hiddenColumns,
        storageKeyOverride,
        compact = false,
        selectable = true,
        selectionActions,
        chargesToggleAll = true,
    }: Props = $props();

    /** The panel's actions on the rows the table shows: each one reads the transaction of its row. */
    let tableSelectionActions = $derived<BulkAction<DisplayRow>[] | undefined>(
        selectionActions?.map((action) => ({
            ...action,
            appliesTo: action.appliesTo ? (d: DisplayRow) => action.appliesTo!(d.tx) : undefined,
            pointless: action.pointless ? (rows: DisplayRow[]) => action.pointless!(rows.map((d) => d.tx)) : undefined,
            blocked: action.blocked ? (rows: DisplayRow[]) => action.blocked!(rows.map((d) => d.tx)) : undefined,
            onClick: (rows: DisplayRow[]) => action.onClick(rows.map((d) => d.tx)),
        })),
    );

    /** Exposed DataTable ref for ColumnVisibilityToggle / external selection control. */
    let tableRef: DataTable<DisplayRow> | undefined = $state(undefined);
    let tableWrapperEl: HTMLDivElement | undefined = $state(undefined);

    // Several cells (asset name, tags, description, ...) are rendered as raw HTML strings, so
    // `use:` actions can't attach to them directly — scan the wrapper for overflow-marquee
    // candidates instead, re-attaching automatically whenever rows are re-rendered
    // (sort/filter/pagination/refresh).
    onMount(() => {
        if (!tableWrapperEl) return;
        return attachOverflowMarqueeToDescendants(tableWrapperEl);
    });

    /** Track active column filters so we can pre-filter displayRows before
     *  the pair-never-split paginator. Initialized from `initialFilters`. */
    let activeColumnFilters: Record<string, FilterValue> = $state(untrack(() => (initialFilters ? {...initialFilters} : {})));
    /** F5: the first filter records only bring back `initialFilters`; a change after that resets the page. */
    let filtersSettled = untrack(() => !initialFilters || Object.values(initialFilters).every((value) => value == null));

    /** Intercept filter changes: update local state and forward to parent. */
    function handleFiltersChangeInternal(record: Record<string, FilterValue>) {
        // Called from the DataTable's effect: read our state untracked, or the effect would depend on what it writes.
        const changed = untrack(() => !sameFilters(record, activeColumnFilters));
        // The DataTable may first emit an empty record, before `initialFilters` apply: no page reset until the record the
        // table opened with has come back.
        const settled = filtersSettled;
        if (!filtersSettled && sameFilters(record, untrack(() => initialFilters) ?? {})) filtersSettled = true;
        activeColumnFilters = {...record};
        // F5: the table pages the rows itself while the charges fold, so a new filter starts again from page 1.
        if (settled && changed && untrack(() => chargesFolded && currentPage > 1)) onPageChange?.(1);
        onFiltersChange?.(record);
    }

    /** Two filter records hold the same filters (key order aside). */
    function sameFilters(a: Record<string, FilterValue>, b: Record<string, FilterValue>): boolean {
        const keys = Object.keys(a).filter((key) => a[key] != null);
        if (keys.length !== Object.keys(b).filter((key) => b[key] != null).length) return false;
        return keys.every((key) => JSON.stringify(a[key]) === JSON.stringify(b[key]));
    }

    /** Mirror of DataTable's internal `sortState`, exposed via `onSortChange`.
     *  Used together with `activeColumnFilters` to decide whether linked-pair
     *  rows must be kept adjacent (pair-grouping ON) or treated as ordinary
     *  independent rows (pair-grouping OFF). */
    let activeSort = $state<SortState | null>(null);

    /** Mirror of DataTable's "show selected only" toggle. Used to adjust the
     *  external paginator totalItems in grouped mode. */
    let showSelectedOnlyActive = $state(false);

    /** Set of currently selected row IDs (DataTable string keys). Kept in sync
     *  via `onSelectionChange` so the external paginator can filter by selection
     *  when `showSelectedOnly` is active. */
    let selectedIdSet = $state<Set<string>>(new Set());

    /** True when the user has neither active filters nor active sort:
     *  the natural "browse" mode where giver+receiver pairs stay glued
     *  together and ghost partners are surfaced. As soon as a filter or
     *  sort is applied, pairs become regular rows so they participate in
     *  the user's ordering/filtering on equal footing. */
    let isGrouped = $derived(Object.keys(activeColumnFilters).length === 0 && activeSort == null);

    /** F5: a filter on the type is active (it unfolds the charges: each one is a row of its own, `↳`). */
    let typeFilterActive = $derived(activeColumnFilters.types != null || activeColumnFilters.typeIcon != null);
    /** F5: the charges fold under their parent — no sort, no filter on the type. The table then pages the rows itself, so a
     *  group never crosses a page. */
    let chargesFolded = $derived(activeSort == null && !typeFilterActive);
    /** F5: the parents shown open; all closed at first, not kept across a reload. */
    let expandedIds = $state<Set<number>>(new Set());

    function toggleCharges(parentId: number) {
        const next = new Set(expandedIds);
        if (next.has(parentId)) next.delete(parentId);
        else next.add(parentId);
        expandedIds = next;
    }

    export function getTableRef() {
        return tableRef;
    }

    /** Total number of transactions in the current dataset (excluding ghost partners). */
    export function getTotalCount(): number {
        return mainRows.length;
    }

    /** Clear all column filters (called by parent on refresh). */
    export function resetFilters(): void {
        activeColumnFilters = {};
        tableRef?.clearFilters();
    }

    /** Toggle selection for a specific row by its tx.id (for Picker dblclick sync). */
    export function toggleSelectionByTxId(txId: number): void {
        const rowId = `tx-${txId}`;
        tableRef?.toggleRowSelectionById(rowId);
    }

    /**
     * Navigate to the page containing a linked partner row, wait for the DOM
     * to update, then return. The caller is responsible for pulsing the row.
     *
     * - **Flat mode**: delegates to DataTable's `navigateToRowId` which
     *   handles internal pagination + scroll.
     * - **Grouped mode**: finds the page containing the partner in the
     *   pair-never-split paginator and emits `onPageChange`.
     */
    export async function navigateToPartner(partnerId: number): Promise<void> {
        const rowId = `tx-${partnerId}`;
        const ghostId = `ghost-${partnerId}`;

        if (!chargesFolded) {
            // Flat mode — DataTable handles pagination internally.
            tableRef?.navigateToRowId(rowId);
        } else {
            // Grouped mode — find the page containing the partner.
            const pageIdx = pages.findIndex((p) => p.some((d) => getRowId(d) === rowId || getRowId(d) === ghostId));
            if (pageIdx >= 0 && pageIdx !== safePage - 1) {
                onPageChange?.(pageIdx + 1);
            }
        }

        // Wait for DOM update after page change.
        const {tick} = await import('svelte');
        await tick();
        await new Promise((r) => requestAnimationFrame(r));
    }

    // =========================================================================
    // Display rows (`txTableRows.ts`): pairs adjacent, ghost partners
    // =========================================================================

    /** Partner lookup: id → tx (from main + ghost partner rows). */
    let partnerLookup = $derived(partnerLookupOf(mainRows, partnerRows));

    let displayRows = $derived(buildDisplayRows(mainRows, partnerLookup, isGrouped));

    // =========================================================================
    // Pre-filter displayRows by active column filters (so pagination reflects
    // the filtered count, not the full dataset). DataTable also applies
    // filters internally — but since data is already filtered, it's a no-op.
    // =========================================================================

    /** The active column filters, read with the DataTable's own predicate (`matchesColumnFilter`). */
    function rowPasses(d: DisplayRow): boolean {
        for (const [urlKeyOrId, fv] of Object.entries(activeColumnFilters)) {
            if (!fv) continue;
            const col = columns.find((c) => (c.urlKey ?? c.id) === urlKeyOrId || c.id === urlKeyOrId);
            if (col && !matchesColumnFilter(col, d, fv)) return false;
        }
        return true;
    }

    /** The rows shown (F5): folded, the filters applied here (a charge follows its parent); flat, every row, the DataTable
     *  filters and sorts them. */
    let filteredDisplayRows = $derived.by<DisplayRow[]>(() => foldCharges(displayRows, {folded: chargesFolded, expandedIds, passes: rowPasses}));

    /** Every row, whatever the filters, the pages and the parents left closed: the charges under their parents, as the list
     *  shows them open. What the table copies from its other pages (85 BTN-0d) and reads its filters' ranges from. */
    let allRows = $derived<DisplayRow[]>(foldCharges(displayRows, {folded: chargesFolded, expandedIds: new Set(displayRows.map((row) => row.tx.id)), passes: () => true}));

    // =========================================================================
    // Paginator
    // =========================================================================

    /**
     * Slice `filteredDisplayRows` into pages.
     *  - Grouped mode (`isGrouped`): pair-never-split — pairs never cross a
     *    page boundary; effective page size may be `pageSize ± 1` to preserve
     *    adjacency.
     *  - Flat mode: standard fixed-size pagination — every row is independent
     *    and ordering wins over pair coupling. `pageSize === 0` ⇒ single page.
     */
    let pages = $derived.by<DisplayRow[][]>(() => paginateRows(filteredDisplayRows, pageSize, isGrouped));

    let totalPages = $derived(pages.length);
    let safePage = $derived(Math.min(Math.max(1, currentPage), totalPages));
    /** In grouped mode: page slice from custom paginator (pre-filtered).
     *  In flat mode: ALL displayRows — DataTable handles sort+filter+pagination internally. */
    let visibleRows = $derived(chargesFolded ? (pages[safePage - 1] ?? []) : filteredDisplayRows);

    /** Total items for the external paginator in grouped mode.
     *  When "show selected only" is active inside DataTable, filter the count
     *  to match only selected rows — otherwise the paginator shows a stale total. */
    let externalPaginatorTotal = $derived.by(() => {
        // 66 TL-19: the rows a page counts, not the charges open under their parent.
        const counted = filteredDisplayRows.filter(countsOnPage);
        if (!showSelectedOnlyActive || selectedIdSet.size === 0) return counted.length;
        return counted.filter((d) => selectedIdSet.has(getRowId(d))).length;
    });

    /** 66 TL-19: the parents of the page in view — the rows the «open all / close all» button acts on. */
    let pageParentIds = $derived(chargesFolded ? visibleRows.filter((d) => !d.isChargeRow && (d.chargeCount ?? 0) > 0).map((d) => d.tx.id) : []);
    let pageParentsAllOpen = $derived(pageParentIds.length > 0 && pageParentIds.every((id) => expandedIds.has(id)));

    /** Open every parent of the page in view, or close them all when they are all open already. */
    function toggleAllCharges() {
        const next = new Set(expandedIds);
        for (const id of pageParentIds) {
            if (pageParentsAllOpen) next.delete(id);
            else next.add(id);
        }
        expandedIds = next;
    }

    /** The button in the Type column's head: only on the grouped list, with a parent on the page in view. */
    let chargesHeaderAction = $derived<HeaderAction | null>(
        chargesToggleAll && !compact && chargesFolded && pageParentIds.length > 0
            ? {
                  label: pageParentsAllOpen ? $t('transactions.table.closeAllCharges') : $t('transactions.table.openAllCharges'),
                  // 66 TL-19b: unfold / fold, never the sort's two-way arrows beside it.
                  icon: pageParentsAllOpen ? FoldVertical : UnfoldVertical,
                  onClick: toggleAllCharges,
                  state: pageParentsAllOpen ? 'close-all' : 'open-all',
              }
            : null,
    );

    // =========================================================================
    // Helpers
    // =========================================================================

    function brokerStyle(brokerId: number): string {
        const c = getBrokerColor(brokerId, brokers);
        // Inject CSS custom properties for row tint, broker badge, and dot.
        // --broker-vivid is hsl(hue, 75%, 50%) for dark-mode row tints.
        // --broker-vivid-light is hsl(hue, 60%, 80%) for light-mode row tints.
        return `--broker-bg:${c.bg};--broker-text:${c.text};--broker-dark-bg:${c.darkBg};--broker-dark-text:${c.darkText};--broker-vivid:${c.vivid};--broker-vivid-light:${c.vividLight};`;
    }

    // =========================================================================
    // DataTable wiring
    // =========================================================================

    function getRowId(d: DisplayRow): string {
        // Ghost rows share id-space with main rows; prefix to keep them unique
        // in DataTable selection state.
        return d.isGhost ? `ghost-${d.tx.id}` : `tx-${d.tx.id}`;
    }

    function getRowClass(d: DisplayRow): string {
        const cls: string[] = ['tx-row-tinted'];
        if (d.isGhost) cls.push('tx-row-ghost');
        if (d.chargeOfId != null) cls.push('tx-row-charge');
        if (d.isReceiver) cls.push('tx-row-receiver');
        return cls.join(' ');
    }

    function getRowStyle(d: DisplayRow): string {
        return brokerStyle(d.tx.broker_id);
    }

    function isRowSelectable(d: DisplayRow): boolean {
        // Disabled rows (e.g. non-editable broker in picker mode) are not selectable.
        if (disabledIds && disabledIds.has(d.tx.id)) return false;
        // Ghost rows are selectable (legitimate operations on the partner).
        return !!d;
    }

    /** Tooltip for non-selectable rows (⊘ icon). */
    function disabledRowTooltip(d: DisplayRow): string | null {
        if (!disabledIds || !disabledIds.has(d.tx.id)) return null;
        return disabledRowTooltipFn?.(d.tx.broker_id) ?? null;
    }

    function handleSelectionChange(ids: string[]) {
        selectedIdSet = new Set(ids);
        // Map back to TXReadItem from displayRows (giver/receiver/ghost).
        const out: TXReadItem[] = [];
        for (const d of displayRows) {
            if (selectedIdSet.has(getRowId(d))) out.push(d.tx);
        }
        onSelectionChange?.(out);
    }

    let allColumns = $derived(
        buildTxColumns({
            t: (key, options) => $t(key, options),
            locale: () => $locale,
            mainRows,
            brokers,
            isExpanded: (id) => expandedIds.has(id),
            chargesFolded: () => chargesFolded,
            typeHeaderAction: () => chargesHeaderAction,
            tooltips: () => ({t: (key, options) => $t(key, options), brokers, partnerLookup, eventTooltipMap}),
            // Read inside a cell, so the cell repaints when the store changes.
            watch: {currency: () => void $currencyStoreVersion, assets: () => void $assetStoreVersion, brokers: () => void $brokerStoreVersion, types: () => void $typesVersion},
        }),
    );

    /** Columns visible in this instance — filters out hiddenColumns IDs. */
    let columns = $derived(hiddenColumns?.length ? allColumns.filter((c) => !hiddenColumns.includes(c.id)) : allColumns);

    /** Get the partner's broker_id for a given display row (null if standalone/not found). */
    function getPartnerBrokerId(d: DisplayRow): number | null | undefined {
        const partnerId = d.tx.related_transaction_id;
        if (partnerId == null) return null;
        const partner = partnerLookup.get(partnerId);
        return partner?.broker_id ?? undefined; // undefined = partner not accessible
    }

    /** Check paired access level for a display row. */
    function rowAccessLevel(d: DisplayRow): 'full' | 'viewer' | 'none' {
        const partnerBid = getPartnerBrokerId(d);
        // undefined → partner not found → 'none'
        if (partnerBid === undefined) return d.tx.related_transaction_id != null ? 'none' : getPairedAccessLevel(d.tx.broker_id, null);
        return getPairedAccessLevel(d.tx.broker_id, partnerBid);
    }

    /**
     * The row actions. An action is offered only when the page gave it a handler (FB-17): a button that does nothing is not shown.
     * The Transactions page passes all of them; the broker page's tab passes the ones it wires.
     */
    let viewAction = $derived<RowAction<DisplayRow>>({
        id: 'view',
        icon: Eye,
        label: () => $t('transactions.actions.view') || 'View',
        onClick: (d: DisplayRow) => onViewRow?.(d.tx),
        // In a picker a double click does something else, and nothing opens the view.
        visible: () => onViewRow !== undefined && onRowDoubleClickOverride === undefined,
    });

    /** The guide of the row's type (85 BTN-0d, Q-f): what a finger's long press on the type icon opened. */
    let typeGuideAction = $derived<RowAction<DisplayRow>>({
        id: 'type-guide',
        icon: BookOpen,
        label: (d: DisplayRow) => $t('transactions.actions.typeGuide', {values: {type: $t(`transactions.types.${d.tx.type}`) || d.tx.type}}),
        testid: 'context-menu-type-guide',
        onClick: (d: DisplayRow) => void window.open(getTxTypeDocUrl(d.tx.type, $locale ?? 'en'), '_blank', 'noopener,noreferrer'),
    });

    /** A read-only list and a picker change nothing from a row (`hideActions`): they view, and explain the type. */
    let readOnlyActions = $derived<RowAction<DisplayRow>[]>([viewAction, typeGuideAction]);

    let rowActions = $derived<RowAction<DisplayRow>[]>([
        viewAction,
        {
            id: 'edit',
            icon: Pencil,
            label: () => $t('common.edit') || 'Edit',
            onClick: (d: DisplayRow) => onEditRow?.(d.tx),
            visible: (d: DisplayRow) => onEditRow !== undefined && rowAccessLevel(d) === 'full',
        },
        {
            id: 'clone',
            icon: Copy,
            label: () => $t('transactions.actions.clone') || 'Clone',
            onClick: (d: DisplayRow) => onCloneRow?.(d.tx),
            visible: (d: DisplayRow) => {
                if (onCloneRow === undefined) return false;
                const level = rowAccessLevel(d);
                // Standalone: clone allowed if user can edit the broker
                if (d.tx.related_transaction_id == null) return canEditBroker(d.tx.broker_id);
                // Paired: clone only if full access on both brokers
                return level === 'full';
            },
        },
        {
            id: 'split',
            icon: Unlink,
            label: () => $t('transactions.actions.split') || 'Split pair',
            onClick: (d: DisplayRow) => onSplitRow?.(d.tx),
            visible: (d: DisplayRow) => onSplitRow !== undefined && d.tx.related_transaction_id != null && rowAccessLevel(d) === 'full',
        },
        typeGuideAction,
        {
            id: 'delete',
            icon: Trash2,
            label: () => $t('common.delete') || 'Delete',
            variant: 'danger' as const,
            onClick: (d: DisplayRow) => onDeleteRow?.(d.tx),
            visible: (d: DisplayRow) => onDeleteRow !== undefined && rowAccessLevel(d) === 'full',
        },
    ] satisfies RowAction<DisplayRow>[]);

    /**
     * Click delegation for inline buttons rendered by HtmlCell:
     * - `data-tx-event` → open event popover (Round 2)
     * - `data-tx-link`  → go to linked pair (scroll + pulse)
     * Type-icon navigation is now handled via native <a> tags (no delegation needed).
     */

    function handleTableClick(ev: MouseEvent) {
        const target = ev.target as HTMLElement | null;
        if (!target) return;
        // Asset name click → SPA navigate to /assets/:id
        const assetLink = target.closest('[data-asset-navigate]') as HTMLElement | null;
        if (assetLink) {
            ev.preventDefault();
            ev.stopPropagation();
            const assetId = assetLink.getAttribute('data-asset-navigate');
            if (assetId) void goto(`/assets/${assetId}`);
            return;
        }
        const eventBtn = target.closest('[data-tx-event]') as HTMLElement | null;
        if (eventBtn) {
            ev.preventDefault();
            ev.stopPropagation();
            // Event badge is a visual indicator only — no navigation action
            return;
        }
        const toggle = target.closest('[data-tx-charges-toggle], [data-tx-charges-badge]') as HTMLElement | null;
        if (toggle) {
            ev.preventDefault();
            ev.stopPropagation();
            const id = Number(toggle.getAttribute('data-tx-charges-toggle') ?? toggle.getAttribute('data-tx-charges-badge'));
            if (id > 0) toggleCharges(id);
            return;
        }
        const linkBtn = target.closest('[data-tx-link]') as HTMLElement | null;
        if (linkBtn) {
            ev.preventDefault();
            ev.stopPropagation();
            const id = Number(linkBtn.getAttribute('data-tx-link'));
            const tx = displayRows.find((d) => d.tx.id === id)?.tx;
            if (tx) onLinkedPairClick?.(tx);
            return;
        }
    }

    /** Svelte action: attach click handler in capture phase so we intercept
     *  clicks on injected HTML buttons before DataTable's <tr onclick>. */
    /** F5: a quick open-and-close of a group is two clicks, not a double-click on the row (which opens the view). */
    function handleTableDblClick(ev: MouseEvent) {
        const target = ev.target as HTMLElement | null;
        if (target?.closest('[data-tx-charges-toggle], [data-tx-charges-badge]')) ev.stopPropagation();
    }

    function captureClick(node: HTMLElement) {
        node.addEventListener('click', handleTableClick, true);
        node.addEventListener('dblclick', handleTableDblClick, true);
        return {
            destroy() {
                node.removeEventListener('click', handleTableClick, true);
                node.removeEventListener('dblclick', handleTableDblClick, true);
            },
        };
    }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<!-- svelte-ignore a11y_click_events_have_key_events -->
<div class="tx-table-wrap text-lf-primary" data-testid="tx-table" use:captureClick bind:this={tableWrapperEl}>
    <DataTable
        bind:this={tableRef}
        data={visibleRows}
        fullData={allRows}
        {columns}
        {getRowId}
        storageKey={storageKeyOverride ?? 'transactions-list'}
        enableSelection={!compact && selectable}
        selectionMode={compact || !selectable ? 'none' : 'multi'}
        bulkActions={tableSelectionActions ?? []}
        selectionPanel={tableSelectionActions !== undefined}
        enableActions={!compact && !hideActions}
        rowActions={compact ? [] : hideActions ? readOnlyActions : rowActions}
        enablePagination={!compact && !chargesFolded}
        enableColumnVisibility={!compact}
        enableColumnFilters={!compact}
        enableSorting={!compact}
        enableContextMenu={!compact}
        stickyActions={false}
        actionsColumnWidth="64px"
        emptyMessage={$t('transactions.empty') || 'No transactions yet'}
        {getRowClass}
        {getRowStyle}
        {isRowSelectable}
        {disabledRowTooltip}
        onFiltersChange={handleFiltersChangeInternal}
        onSortChange={(s) => (activeSort = s)}
        onShowSelectedOnlyChange={(v) => (showSelectedOnlyActive = v)}
        {initialFilters}
        onSelectionChange={handleSelectionChange}
        getRowDisplayName={(d) => `${(d.tx as TXReadItem & {_rowRef?: string})._rowRef ?? `#${d.tx.id}`} ${d.tx.type}`}
        onRowDoubleClick={(d) => (onRowDoubleClickOverride ? onRowDoubleClickOverride(d.tx) : onViewRow?.(d.tx))}
        pager={!compact && chargesFolded && externalPaginatorTotal > 0 ? groupedPager : undefined}
    />
</div>

<!-- The pages of the grouped list are cut here, not by the table: the table hosts this pager in its dock (77 SEL-B). -->
{#snippet groupedPager(docked: boolean)}
    <DataTablePagination pageIndex={safePage - 1} {pageSize} totalItems={externalPaginatorTotal} pageSizeOptions={[10, 25, 50, 100, 0]} onPageChange={(idx) => onPageChange?.(idx + 1)} onPageSizeChange={(s) => onPageSizeChange?.(s)} {docked} />
{/snippet}
