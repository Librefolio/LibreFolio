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
    import type {BulkAction, ColumnDef, CellContent, CellContext, FilterValue, HeaderAction, RowAction, SortState} from '$lib/components/table/types';
    import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';

    import {assetStoreVersion, ensureAssetsLoaded, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {ensureCurrenciesLoaded, currencyStoreVersion} from '$lib/stores/reference/currencyStore';
    import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
    import {getBrokerIconCandidates} from '$lib/utils/broker/brokerHelpers';
    import {getStringBadgeStyle, getStringColor} from '$lib/utils/colors';
    import {formatCompactCurrencyAmountHtml, formatCompactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatTxQuantityHtml} from './txDisplayHelpers';
    import {getTransactionTypeIconUrl, getTxTypeDocUrl, TX_TYPES, getEventTypeEmoji, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {unitPriceCellHtml} from './unitPriceCell';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import {getBrokerRole, canEditBroker, getPairedAccessLevel, getBrokerInfo, brokerStoreVersion} from '$lib/stores/reference/brokerStore';
    import {getRoleShortLabel} from '$lib/utils/broker/brokerRoleHelpers';
    import TxTooltipCell from './cells/TxTooltipCell.svelte';
    import TxLinksCell from './cells/TxLinksCell.svelte';
    import TxTypeIconCell from './cells/TxTypeIconCell.svelte';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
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
    import {escapeHtml} from '$lib/utils/core/escapeHtml';

    /** Display row = TXReadItem + decoration metadata for adjacency rendering (`txTableRows.ts`). */
    export type {DisplayRow} from './txTableRows';
    import {countsOnPage, foldCharges, paginateRows, type DisplayRow} from './txTableRows';
    import {formatCellDate, matchesColumnFilter} from '$lib/components/table/dataTableLogic';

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
    // Always-pair-adjacent algorithm
    // =========================================================================

    /** Determine which row of a pair is the giver (rendered above receiver). */
    function isGiver(tx: TXReadItem): boolean {
        // TRANSFER: qty<0 = giver. FX_CONVERSION / DEPOSIT-WITHDRAWAL: cash<0 = giver.
        const q = Number(tx.quantity);
        if (Number.isFinite(q) && q !== 0) return q < 0;
        const c = tx.cash ? Number(tx.cash.amount) : 0;
        return c < 0;
    }

    /** Build the partner lookup: id → tx (from main + ghost partner rows). */
    let partnerLookup = $derived.by(() => {
        const m = new Map<number, TXReadItem>();
        for (const r of mainRows) m.set(r.id, r);
        for (const r of partnerRows) m.set(r.id, r);
        return m;
    });

    /**
     * Build display rows.
     *
     * **Grouped mode** (no filter + no sort, `isGrouped === true`): always
     * pair-adjacent semantics — for each main row with a partner, emit
     * giver+receiver in order; missing partners surface as ghost rows. This
     * is the "browse" experience: linked TX stay glued together.
     *
     * **Flat mode** (any filter or sort active, `isGrouped === false`): each
     * `mainRows` entry becomes an independent row. Ghost partners are not
     * synthesized — if the partner doesn't match the active filters the
     * server didn't return it, so it stays out (consistent with the rest of
     * the table). The ⬆/⬇ arrow is still rendered when the row has a
     * partner, so direction is recognizable even out of context — the
     * tooltip resolves any ambiguity at distance.
     */
    let displayRows = $derived.by(() => {
        if (!isGrouped) {
            // Bug7-fix: build flat rows with sortIndex that keeps paired rows
            // adjacent (giver then receiver) while maintaining date-desc order.
            const mainIdSet = new Set(mainRows.map((r) => r.id));
            const processed = new Set<number>();
            const out: DisplayRow[] = [];
            let idx = 0;

            for (const r of mainRows) {
                if (processed.has(r.id)) continue;
                const hasPartner = r.related_transaction_id != null;
                const partnerId = r.related_transaction_id;
                const partnerInMain = partnerId != null && mainIdSet.has(partnerId) && !processed.has(partnerId);

                if (hasPartner && partnerInMain) {
                    // Paired: emit giver then receiver with consecutive sortIndex
                    const partner = mainRows.find((p) => p.id === partnerId)!;
                    const rIsGiverFlag = isGiver(r);
                    const giver = rIsGiverFlag ? r : partner;
                    const receiver = rIsGiverFlag ? partner : r;
                    out.push({
                        tx: giver,
                        isGhost: false,
                        isReceiver: false,
                        pairAnchorId: giver.related_transaction_id ?? null,
                        sortIndex: idx,
                    });
                    out.push({
                        tx: receiver,
                        isGhost: false,
                        isReceiver: true,
                        pairAnchorId: receiver.related_transaction_id ?? null,
                        sortIndex: idx + 0.5,
                    });
                    processed.add(giver.id);
                    processed.add(receiver.id);
                    idx += 1;
                } else {
                    out.push({
                        tx: r,
                        isGhost: false,
                        isReceiver: hasPartner ? !isGiver(r) : false,
                        pairAnchorId: hasPartner ? (partnerId ?? null) : null,
                        sortIndex: idx,
                    });
                    processed.add(r.id);
                    idx += 1;
                }
            }
            // Sort by sortIndex to ensure paired adjacency
            out.sort((a, b) => a.sortIndex - b.sortIndex);
            return out;
        }

        // Grouped mode — original always-pair-adjacent algorithm.
        const mainIds = new Set(mainRows.map((r) => r.id));
        const rendered = new Set<number>();
        const out: DisplayRow[] = [];
        let gIdx = 0;

        for (const r of mainRows) {
            if (rendered.has(r.id)) continue;
            const partnerId = r.related_transaction_id ?? null;
            if (partnerId == null || !partnerLookup.has(partnerId)) {
                // Stand-alone row.
                out.push({tx: r, isGhost: false, isReceiver: false, pairAnchorId: null, sortIndex: gIdx++});
                rendered.add(r.id);
                continue;
            }
            const partner = partnerLookup.get(partnerId)!;
            const partnerIsGhost = !mainIds.has(partner.id);

            // Determine giver / receiver order.
            const rIsGiver = isGiver(r);
            const partnerIsGiverFlag = isGiver(partner);
            // If both report the same role (data quirk) prefer the one with neg qty
            // as giver; fallback: keep `r` as giver.
            const giver: TXReadItem = rIsGiver || !partnerIsGiverFlag ? r : partner;
            const receiver: TXReadItem = giver.id === r.id ? partner : r;
            const giverIsGhost = !mainIds.has(giver.id);
            const receiverIsGhost = !mainIds.has(receiver.id);

            out.push({tx: giver, isGhost: giverIsGhost, isReceiver: false, pairAnchorId: giver.id, sortIndex: gIdx});
            out.push({tx: receiver, isGhost: receiverIsGhost, isReceiver: true, pairAnchorId: giver.id, sortIndex: gIdx + 0.5});
            gIdx += 1;
            rendered.add(giver.id);
            rendered.add(receiver.id);

            // Mark partner ghost-id as rendered too (defensive — ghost rows are
            // never in mainRows so they wouldn't be revisited anyway).
            if (partnerIsGhost) rendered.add(partner.id);
        }
        return out;
    });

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

    function brokerName(brokerId: number): string {
        return brokers.find((b) => b.id === brokerId)?.name ?? `#${brokerId}`;
    }

    function brokerStyle(brokerId: number): string {
        const c = getBrokerColor(brokerId, brokers);
        // Inject CSS custom properties for row tint, broker badge, and dot.
        // --broker-vivid is hsl(hue, 75%, 50%) for dark-mode row tints.
        // --broker-vivid-light is hsl(hue, 60%, 80%) for light-mode row tints.
        return `--broker-bg:${c.bg};--broker-text:${c.text};--broker-dark-bg:${c.darkBg};--broker-dark-text:${c.darkText};--broker-vivid:${c.vivid};--broker-vivid-light:${c.vividLight};`;
    }

    /** DF-8 (Q2): compact, the whole quantity in `data-copy-text` for «Copy cell» and «Copy row»; its decimals lined up
     *  with the column on its page (DF-8h-4b, `ctx`). */
    function formatQty(q: string, ctx?: CellContext): {type: 'html'; html: string} {
        return {type: 'html', html: formatTxQuantityHtml(q, {alignTo: ctx?.fractionDigits})};
    }

    function eventTooltipText(eventId: number): string {
        const ev = eventTooltipMap.get(eventId);
        if (!ev) return $t('common.linkedEvent') || 'Linked event';
        const emoji = getEventTypeEmoji(ev.type);
        const typeName = $t(`assetDetail.eventType.${ev.type}`) || ev.type;
        const amount = Number(ev.value);
        // An asset event describes the asset, not this portfolio: its value is public (D5′-c). Compact, as every number
        // of the table (DF-8, Q2).
        const currText = Number.isFinite(amount) ? formatCompactCurrencyAmountPlain(String(ev.value), ev.currency, {sensitivity: 'public'}) : `${ev.value} ${ev.currency}`;
        // Line 1: emoji + translated type name + date
        const line1 = `${emoji} ${typeName} · ${ev.date}`;
        // Line 2: formatted amount
        const line2 = currText + (ev.is_auto ? '  ⚙ auto' : '');
        // Line 3+: notes (if any)
        const lines = [line1, line2];
        if (ev.notes) lines.push(ev.notes);
        return lines.join('\n');
    }

    /** The partner broker's name, plain: the 🔗's `help` is plain text (85 BTN-3, G4). */
    /** The partner broker in the 🔗's help: its name and, in words, the user's role on it (85 BTN-3: the help is plain
     *  text, so the role icon and the lock of a broker the user cannot open become a word). */
    function brokerLabelText(brokerId: number | null): string {
        if (brokerId == null) return '?';
        const name = getBrokerInfo(brokerId)?.name ?? brokerName(brokerId);
        const role = getBrokerRole(brokerId);
        const access = role ? getRoleShortLabel(role, (key) => $t(key)) : $t('transactions.linkTooltip.noAccess');
        return `${name} (${access})`;
    }

    /** The 🔗's long text, plain (the Button's `help`, escaped by the tooltip). */
    function linkedPairTooltip(d: DisplayRow): string {
        const type = d.tx.type;
        const partner = d.tx.related_transaction_id != null ? partnerLookup.get(d.tx.related_transaction_id) : null;
        // Bug5-fix: use partner_broker_id when partner row is inaccessible
        const partnerBrokerId = partner?.broker_id ?? d.tx.partner_broker_id ?? null;
        const partnerBrokerLabel = brokerLabelText(partnerBrokerId);
        const thisBroker = brokerName(d.tx.broker_id);
        const currency = d.tx.cash?.code ?? '?';

        /** Format a cash amount as plain text for tooltips. */
        // DF-8 (Q2): compact, as the cash cell shows it.
        const fmtCash = (code: string, amount: string | undefined): string => {
            const n = Number(amount ?? 0);
            if (!Number.isFinite(n)) return `${amount} ${code}`;
            return formatCompactCurrencyAmountPlain(String(amount ?? '0').replace(/^[-+]/, ''), code);
        };

        if (type === 'TRANSFER') {
            if (d.isReceiver) {
                return `📥 ${$t('transactions.linkTooltip.transferIn') || `Received from ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel);
            }
            return `📤 ${$t('transactions.linkTooltip.transferOut') || `Sent to ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel);
        }
        if (type === 'FX_CONVERSION') {
            const thisAmount = fmtCash(currency, d.tx.cash?.amount);
            const partnerCurr = partner?.cash?.code ?? '?';
            const partnerAmount = fmtCash(partnerCurr, partner?.cash?.amount);
            // Show both sides: "Converting 1,000.00 € EUR → 1,090.00 $ USD"
            if (d.isReceiver) {
                return `💱 ${$t('transactions.linkTooltip.fxReceive') || `Converted from ${partnerAmount}`}`.replace('{amount}', `${partnerAmount} → ${thisAmount}`);
            }
            return `💱 ${$t('transactions.linkTooltip.fxSend') || `Converting to ${partnerAmount}`}`.replace('{amount}', `${thisAmount} → ${partnerAmount}`);
        }
        // Cash transfers between brokers (DEPOSIT↔WITHDRAWAL, or same-type linked)
        if (type === 'DEPOSIT' && partner) {
            return `🏦 ${$t('transactions.linkTooltip.depositFrom') || `Cash in from ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel).replace('{currency}', currency);
        }
        if (type === 'WITHDRAWAL' && partner) {
            return `🏦 ${$t('transactions.linkTooltip.withdrawalTo') || `Cash out to ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel).replace('{currency}', currency);
        }
        // Generic fallback — cash transfer / linked pair
        return `🏦 ${$t('transactions.linkTooltip.generic') || 'Cash transfer'} — ${thisBroker} ↔ ${partnerBrokerLabel}`;
    }

    /** F5: «Charge of: <type> · <date>» — the parent of a charge row. */
    function chargeOfTooltip(d: DisplayRow): string {
        const parent = partnerLookup.get(d.tx.parent_transaction_id ?? 0);
        if (!parent) return $t('transactions.linkTooltip.chargeOfOther') || 'Charge of another transaction';
        const type = $t(`transactions.types.${parent.type}`) || parent.type;
        return $t('transactions.linkTooltip.chargeOf', {values: {type, date: formatCellDate(parent.date)}}) || `Charge of: ${type} · ${parent.date}`;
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

    /** Escape a string for safe inclusion in an HTML attribute / text node. */
    let allColumns = $derived<ColumnDef<DisplayRow>[]>([
        {
            id: 'date',
            header: () => $t('common.date'),
            type: 'date',
            width: 110,
            urlKey: 'date',
            getValue: (d) => (d.followTx ?? d.tx).date,
            cell: (d) => ({type: 'date', value: d.tx.date}),
        },
        {
            id: 'typeIcon',
            header: () => $t('common.type'),
            headerAction: () => chargesHeaderAction,
            type: 'enum',
            width: 150,
            sortable: true,
            filterable: true,
            urlKey: 'types',
            enumOptions: TX_TYPES.filter((tt) => mainRows.some((r) => r.type === tt)).map((tt) => ({value: tt, label: $t(`transactions.types.${tt}`) || tt, iconUrl: getTransactionTypeIconUrl(tt)})),
            getValue: (d) => d.tx.type,
            cell: (d) => {
                const label = $t(`transactions.types.${d.tx.type}`) || d.tx.type;
                const url = getTransactionTypeIconUrl(d.tx.type);
                const docUrl = getTxTypeDocUrl(d.tx.type, $locale ?? 'en');
                const count = d.chargeCount ?? 0;
                return {
                    type: 'custom',
                    component: TxTypeIconCell,
                    props: {
                        iconUrl: url,
                        label,
                        docUrl,
                        txId: d.tx.id,
                        isCharge: d.isChargeRow === true,
                        charges: count > 0 ? {label: $t('transactions.table.chargesN', {values: {n: count}}) || `${count} charges`, expanded: expandedIds.has(d.tx.id), interactive: chargesFolded} : null,
                    },
                };
            },
        },
        {
            id: 'quantity',
            header: () => $t('transactions.table.quantity'),
            type: 'number',
            width: 110,
            align: 'right',
            urlKey: 'qty',
            filterable: true,
            getValue: (d) => Number((d.followTx ?? d.tx).quantity),
            cell: (d, ctx) => formatQty(d.tx.quantity, ctx),
            // DF-8h-4b: a transaction's quantity is not masked (D5′), so every non-zero one counts.
            alignDecimals: (d) => (d.tx.quantity && Number(d.tx.quantity) !== 0 ? d.tx.quantity : null),
        },
        {
            id: 'cash',
            header: () => $t('transactions.table.cash'),
            type: 'currency-stack',
            width: 160,
            align: 'right',
            urlKey: 'cash',
            currencyOptions: [...new Set(mainRows.filter((r) => r.cash).map((r) => r.cash!.code))].sort(),
            getValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.cash ? Number(tx.cash.amount) : 0;
            },
            getCurrencyValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.cash ? {code: tx.cash.code, amount: Number(tx.cash.amount)} : null;
            },
            cell: (d) => {
                void $currencyStoreVersion;
                if (!d.tx.cash) return '—';
                const code = d.tx.cash.code;
                // DF-8 (Q2): compact (2 decimals, or the first 2 significant digits of a smaller amount); the whole
                // value is what «Copy cell» and «Copy row» copy.
                const inner = formatCompactCurrencyAmountHtml(d.tx.cash.amount, code, {showSign: true});
                return {
                    type: 'html',
                    html: `<span class="tx-cash-cell" data-testid="tx-cash-cell-${d.tx.id}">${inner}</span>`,
                };
            },
        },
        {
            id: 'unitPrice',
            header: () => $t('transactions.table.unitPrice'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 120,
            align: 'right',
            cell: (d) => {
                void $currencyStoreVersion;
                void $assetStoreVersion;
                void $typesVersion;
                return {type: 'html', html: unitPriceCellHtml(d.tx, {testId: `tx-unit-price-cell-${d.tx.id}`, isPairLeg: d.tx.related_transaction_id != null})};
            },
        },
        {
            id: 'links',
            header: () => $t('transactions.table.links') || 'Links',
            type: 'custom',
            sortable: false,
            filterable: false,
            resizable: false,
            width: 80,
            cell: (d) => {
                // `void`s here keep the cell reactive on async store loads
                // (eventTooltipText/linkedPairTooltip read currency info).
                void $currencyStoreVersion;
                void $assetStoreVersion;
                void $brokerStoreVersion;
                const hasEvent = d.tx.asset_event_id != null;
                const hasLink = d.tx.related_transaction_id != null;
                const chargesToggle = chargesFolded && (d.chargeCount ?? 0) > 0;
                const isCharge = d.isChargeRow === true;
                if (!hasEvent && !hasLink && !chargesToggle && !isCharge) return '';
                // 85 BTN-3 (G4): TxLinksCell draws standard icon Buttons from these fields: a short name, the long
                // text as `help` (plain), the same `data-*` the click delegation below reads.
                let event: {txId: number; label: string; help?: string} | null = null;
                let link: {kind: 'pair' | 'charge-of' | 'charges-toggle'; txId: number; label: string; help?: string; arrow?: 'up' | 'down' | null; expanded?: boolean} | null = null;
                if (hasEvent) {
                    const label = $t('common.linkedEvent') || 'Linked event';
                    const help = eventTooltipText(d.tx.asset_event_id!);
                    event = {txId: d.tx.id, label, help: help !== label ? help : undefined};
                }
                const goToLinked = $t('transactions.linkTooltip.goToLinked') || 'Go to the linked transaction';
                if (hasLink) {
                    // Direction arrow: giver ⬇, receiver ⬆
                    link = {kind: 'pair', txId: d.tx.id, label: goToLinked, help: linkedPairTooltip(d), arrow: d.pairAnchorId != null ? (d.isReceiver ? 'up' : 'down') : null};
                } else if (isCharge) {
                    // F5: a charge's 🔗 leads to its parent.
                    link = {kind: 'charge-of', txId: d.tx.id, label: goToLinked, help: chargeOfTooltip(d)};
                } else if (chargesToggle) {
                    // F5: a parent's 🔗 opens or closes its charges, like its badge.
                    link = {kind: 'charges-toggle', txId: d.tx.id, label: $t('transactions.linkTooltip.chargesToggle') || 'Show or hide its charges', expanded: expandedIds.has(d.tx.id)};
                }
                return {
                    type: 'custom',
                    component: TxLinksCell,
                    props: {event, link},
                };
            },
        },
        {
            id: 'asset',
            header: () => $t('common.asset'),
            type: 'enum',
            width: 220,
            urlKey: 'asset_id',
            enumOptions: (() => {
                void $assetStoreVersion;
                const assetIds = new Set<number | null>();
                for (const r of mainRows) assetIds.add(r.asset_id ?? null);
                const opts: {value: string; label: string; iconUrl?: string}[] = [];
                if (assetIds.has(null)) {
                    opts.push({value: '__null__', label: $t('transactions.noAsset') || '(No asset)'});
                }
                for (const aid of assetIds) {
                    if (aid == null) continue;
                    const info = getAssetInfo(aid);
                    const name = info?.display_name ?? `#${aid}`;
                    const iconSrc = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : undefined);
                    const searchText = [info?.identifier_ticker, info?.identifier_isin].filter(Boolean).join(' ');
                    opts.push({value: String(aid), label: name, iconUrl: iconSrc ?? undefined, ...(searchText ? {searchText} : {})});
                }
                return opts.sort((a, b) => {
                    if (a.value === '__null__') return -1;
                    if (b.value === '__null__') return 1;
                    return a.label.localeCompare(b.label);
                });
            })(),
            getValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.asset_id ? String(tx.asset_id) : '__null__';
            },
            cell: (d) => {
                void $assetStoreVersion;
                if (!d.tx.asset_id) return '—';
                const info = getAssetInfo(d.tx.asset_id);
                const nameHtml = escapeHtml(info?.display_name ?? `#${d.tx.asset_id}`);
                const iconSrc = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : null);
                const iconHtml = iconSrc ? `<img src="${escapeHtml(iconSrc)}" alt="" width="20" height="20" loading="lazy" class="inline-block mr-1 align-middle" data-hide-on-error="display" />` : '';
                return {
                    type: 'html',
                    html: `<span role="link" tabindex="0" data-asset-navigate="${d.tx.asset_id}" class="inline-flex items-center gap-1 min-w-0 cursor-pointer group" data-testid="tx-asset-link-${d.tx.asset_id}">${iconHtml}<span class="min-w-0 ${overflowScrollTextClass}">${nameHtml}</span><span class="shrink-0 opacity-0 group-hover:opacity-60 transition-opacity text-lf-muted text-[10px] ml-0.5">↗</span></span>`,
                };
            },
        },
        {
            id: 'broker',
            header: () => $t('transactions.table.broker'),
            type: 'enum',
            width: 160,
            urlKey: 'broker_id',
            enumOptions: brokers.map((b) => {
                const color = getBrokerColor(b.id, brokers);
                return {
                    value: String(b.id),
                    label: b.name ?? `#${b.id}`,
                    iconCandidates: getBrokerIconCandidates(b),
                    dotColor: color.bg,
                };
            }),
            getValue: (d) => String((d.followTx ?? d.tx).broker_id),
            cell: (d) => {
                const name = brokerName(d.tx.broker_id);
                const role = getBrokerRole(d.tx.broker_id);
                return {
                    type: 'custom',
                    component: BrokerBadge,
                    props: {
                        broker: getBrokerInfo(d.tx.broker_id) ?? brokers.find((b) => b.id === d.tx.broker_id) ?? {id: d.tx.broker_id, name},
                        size: 16,
                        showName: true,
                        showRole: true,
                        role,
                        tooltip: name,
                        rootClass: 'tx-broker-cell',
                        nameClass: 'tx-broker-name',
                    },
                };
            },
        },
        {
            id: 'tags',
            header: () => $t('common.tags'),
            type: 'multi-enum',
            width: 200,
            urlKey: 'tags',
            enumOptions: (() => {
                const tagSet = new Set<string>();
                for (const r of mainRows) {
                    if (r.tags) for (const tag of r.tags) tagSet.add(tag);
                }
                return [...tagSet].sort().map((tag) => ({value: tag, label: tag, dotColor: getStringColor(tag).bg}));
            })(),
            getValue: (d) => ((d.followTx ?? d.tx).tags ?? []).join(','),
            getMultiValue: (d) => (d.followTx ?? d.tx).tags ?? [],
            cell: (d) => {
                const tags = d.tx.tags ?? [];
                if (tags.length === 0) return '—';
                const html = tags
                    .map((tag) => {
                        const badgeStyle = getStringBadgeStyle(tag);
                        return `<span class="tx-tag-badge" style="${badgeStyle}">${escapeHtml(tag)}</span>`;
                    })
                    .join('');
                return {type: 'html', html: `<span class="tx-tag-list" data-testid="tx-tag-list-${d.tx.id}">${html}</span>`};
            },
        },
        {
            id: 'id',
            header: 'ID',
            type: 'number',
            width: 60,
            urlKey: 'id',
            sortable: true,
            filterable: true,
            integerOnly: true,
            hiddenByDefault: false,
            getValue: (d) => (d.followTx ?? d.tx).id,
            // TODO: filtro composito multi-range per ID (come currency-stack con range multipli)
            // 66 TL-2: a row of the Bulk offered by a picker names itself (`_rowRef`, «row N» for a new one).
            cell: (d) => ({type: 'html', html: `<span class="font-mono text-xs text-lf-muted" data-testid="tx-id-${d.tx.id}">${escapeHtml((d.tx as TXReadItem & {_rowRef?: string})._rowRef ?? `#${d.tx.id}`)}</span>`}),
        },
        {
            id: 'description',
            header: $t('common.description') || 'Description',
            type: 'text',
            width: 180,
            urlKey: 'description',
            sortable: true,
            filterable: true,
            hiddenByDefault: false,
            getValue: (d) => (d.followTx ?? d.tx).description ?? '',
            cell: (d) => {
                const desc = d.tx.description ?? '';
                if (!desc) return {type: 'html', html: ''};
                const escaped = escapeHtml(desc);
                const cell: CellContent = {
                    type: 'html',
                    html: `<span class="block truncate w-full text-xs text-lf-secondary" data-testid="tx-desc-${d.tx.id}">${escaped}</span>`,
                };
                // Show tooltip only if text is long enough to potentially truncate
                if (desc.length > 20) {
                    cell.tooltip = {text: desc, position: 'top', maxWidth: '300px'};
                }
                return cell;
            },
        },
    ]);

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

<style>
    /* All selectors target HTML injected by DataTable's HtmlCell / row APIs;
       they are not statically visible to Svelte, hence the single :global block. */
    :global {
        /* Whole-row tint: broker color recognition.
           ── TUNE THESE VALUES to adjust row saturation ──
           Light: --broker-vivid-light (hsl hue, 60%, 80%), dark: --broker-vivid (hsl hue, 75%, 50%), each mixed
           with the card surface (--lf-surface-card): the broker colours are categorical, the base is a role. */
        .tx-table-wrap tr.tx-row-tinted > td {
            background: color-mix(in srgb, var(--broker-vivid-light, transparent) 30%, var(--lf-surface-card));
        }
        .dark .tx-table-wrap tr.tx-row-tinted > td {
            background: color-mix(in srgb, var(--broker-vivid, transparent) 15%, var(--lf-surface-card));
        }
        .tx-table-wrap tr.tx-row-tinted:hover > td {
            background: color-mix(in srgb, var(--broker-vivid-light, transparent) 75%, var(--lf-surface-card));
        }
        .dark .tx-table-wrap tr.tx-row-tinted:hover > td {
            background: color-mix(in srgb, var(--broker-vivid, transparent) 22%, var(--lf-surface-card));
        }
        /* Type-icon column: clickable button (opens mkdocs doc page). */
        .tx-table-wrap .tx-type-icon-link {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            padding: 0;
            margin: 0;
            background: transparent;
            border: 0;
            border-radius: 4px;
            cursor: pointer;
            line-height: 1;
            text-decoration: none;
            transition:
                transform 0.12s ease,
                background-color 0.12s ease;
        }
        .tx-table-wrap .tx-type-icon-link:hover {
            background: color-mix(in oklab, var(--lf-text-primary) 7%, transparent);
            transform: translateY(-1px);
        }
        .tx-table-wrap .tx-type-icon {
            width: 1.75rem;
            height: 1.75rem;
            object-fit: contain;
            pointer-events: none;
        }
        /* Cash cell: amount + symbol + flag emoji + ISO3 code. */
        .tx-table-wrap .tx-cash-cell {
            display: inline-flex;
            align-items: center;
            gap: 0.25rem;
            font-size: 0.8125rem;
        }
        .tx-table-wrap .currency-amount {
            font-variant-numeric: tabular-nums;
            font-weight: 600;
            color: var(--lf-text-primary);
        }
        .tx-table-wrap .currency-symbol {
            font-size: 0.75rem;
            color: var(--lf-text-secondary);
        }
        .tx-table-wrap .tx-cash-cell .emoji-flag {
            line-height: 1;
        }
        .tx-table-wrap .currency-code {
            font-weight: 500;
            color: var(--lf-text-secondary);
        }
        /* Links column: event dot + chain icon side by side. */
        .tx-table-wrap .tx-links-cell {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 0.375rem;
            width: 100%;
        }
        .tx-table-wrap .tx-event-dot {
            display: inline-block;
            width: 0.625rem;
            height: 0.625rem;
            border-radius: 9999px;
            background: var(--lf-info);
            border: 0;
            cursor: pointer;
            box-shadow: 0 0 0 2px color-mix(in oklab, var(--lf-info) 20%, transparent);
            transition: transform 0.12s ease;
        }
        .tx-table-wrap .tx-event-dot:hover {
            transform: scale(1.25);
        }
        /* Link chain icon: clickable button for linked pair navigation. */
        .tx-table-wrap .tx-link-icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 1.25rem;
            height: 1.25rem;
            padding: 0;
            margin: 0;
            background: transparent;
            border: 0;
            border-radius: 4px;
            cursor: pointer;
            font-size: 0.875rem;
            line-height: 1;
            transition: transform 0.12s ease;
        }
        .tx-table-wrap .tx-link-icon:hover {
            transform: scale(1.2);
        }
        /* Tag badges: colored chips, one per tag, deterministic palette. */
        .tx-table-wrap .tx-tag-list {
            display: inline-flex;
            flex-wrap: wrap;
            gap: 0.25rem;
            align-items: center;
        }
        .tx-table-wrap .tx-tag-badge {
            display: inline-flex;
            align-items: center;
            padding: 0.05rem 0.45rem;
            border-radius: 9999px;
            font-size: 0.6875rem;
            font-weight: 500;
            line-height: 1.4;
            background: var(--badge-bg, var(--lf-surface-neutral));
            color: var(--badge-text, var(--lf-text-secondary));
            box-shadow: 0 0 0 1px color-mix(in srgb, var(--badge-text, var(--lf-text-secondary)) 18%, transparent);
        }
        .dark .tx-table-wrap .tx-tag-badge {
            background: var(--badge-dark-bg, var(--lf-surface-neutral));
            color: var(--badge-dark-text, var(--lf-text-secondary));
            box-shadow: 0 0 0 1px color-mix(in srgb, var(--badge-dark-text, var(--lf-text-secondary)) 22%, transparent);
        }
        /* Pair direction arrows: ⬇ (giver) / ⬆ (receiver) in Links column. */
        .tx-table-wrap .tx-pair-arrow {
            font-size: 0.75rem;
            line-height: 1;
            opacity: 0.55;
            pointer-events: none;
        }
        /* Ghost rows: subtle opacity to distinguish context-only partner rows
           while keeping the broker tint uniform with other rows. */
        .tx-table-wrap tr.tx-row-ghost > td {
            opacity: 0.7;
        }
        /* Pulse highlight: applied via direct DOM classList.add('tx-row-highlight').
           Targets <td> because <tr> box-shadow is unreliable across browsers. */
        .tx-table-wrap tr.tx-row-highlight > td {
            animation: txPulse 1.4s ease-in-out 1;
        }
        /* The row opened by a highlight keeps a bar on its first cell after the pulse (W-B76): the colour is the design system's role, as the pulse's. */
        .tx-table-wrap tr[data-highlighted='true'] > td:first-child {
            box-shadow: inset 3px 0 0 0 var(--lf-checked);
        }
        @keyframes txPulse {
            0% {
                box-shadow: inset 0 0 0 0 transparent;
            }
            40% {
                box-shadow: inset 0 0 0 9999px color-mix(in oklab, var(--lf-checked) 20%, transparent);
            }
            100% {
                box-shadow: inset 0 0 0 0 transparent;
            }
        }
    }
</style>
