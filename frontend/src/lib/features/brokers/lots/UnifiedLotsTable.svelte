<script lang="ts">
    import {tick, untrack} from 'svelte';
    import {_} from '$lib/i18n';
    import {translateOr} from '$lib/utils/core/translateOr';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import type {ColumnDef, EnumOption, RowAction, SortState} from '$lib/components/table/types';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {brokerColorVars, getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
    import {getBrokerIconCandidates} from '$lib/utils/broker/brokerHelpers';
    import {BarChart3, Copy, ExternalLink, Eye} from 'lucide-svelte';
    import {writeTextToClipboard} from '$lib/utils/clipboard';
    import {safeDecimal} from '$lib/types';
    import {sameIdSet} from './unifiedLotsTableHelpers';
    import {isUnknownOrNonZero, resolveBrokerName} from './lotChartShared';
    import {compareRowsByColumn} from '$lib/components/table/dataTableLogic';
    import {arrangeRows, groupSelection, lotRowsOf, lotsAfterTableSelection, rewardEntriesByLot, rewardGroupId, rewardGroupRows, tableRowIdsFor, withRewardEntries, type RewardEventRow} from './rewardLotGroups';
    import {buildLotRows, entryRowsOf, groupHeadRow, IN_TRANSIT_FILTER_VALUE, STATUS_FILTER_VALUES, topLevelRows, type DisplayRow, type LotSummarySchema, type RewardLotGroupSchema} from './unifiedLotsRows';
    import {createLotCells} from './unifiedLotsCells';
    import {buildLotColumns} from './unifiedLotsColumns';

    interface Props {
        lots: ReadonlyArray<LotSummarySchema>;
        currency: string;
        /** Asset quote_base_quantity (e.g. 100 for bonds priced per 100 nominal): unit prices arrive per single
         * unit and are written per this many, as the price chart's axis reads them. */
        quoteBaseQuantity?: number;
        brokers: ReadonlyArray<BrokerLike>;
        selectedLotIds?: number[];
        onSelectionChange?: (lotIds: number[]) => void;
        onCustodyCellClick?: (lot: LotSummarySchema) => void;
        onViewGanttLot?: (lotId: number) => void;
        onGotoOpeningTransaction?: (lot: LotSummarySchema) => void;
        onRowDoubleClick?: (lotId: number) => void;
        /** The matching method on screen (project 69): the hint names it. */
        matchingMethod?: string;
        /** The lots' events: the rewards that entered a lot (`REWARD_MERGE`, the «Rewards in lots» view) are listed under it (86, D-22). */
        lotEvents?: ReadonlyArray<RewardEventRow>;
        /** The reward lots groups of the «Open | Closed» choice on screen (`reward_lot_groups`): their lots and sums. */
        rewardLotGroups?: ReadonlyArray<RewardLotGroupSchema>;
    }

    let {lots = [], currency, quoteBaseQuantity = 1, brokers = [], selectedLotIds = undefined, onSelectionChange, onCustodyCellClick, onViewGanttLot, onGotoOpeningTransaction, onRowDoubleClick, matchingMethod = 'FIFO', lotEvents = [], rewardLotGroups = []}: Props = $props();

    let tableRef: DataTable<DisplayRow> | undefined = $state(undefined);
    let internalSelectedLotIds = $state<number[]>(untrack(() => selectedLotIds ?? []));
    let syncingSelection = $state(false);
    let appliedSelectionRowIds = $state<string[]>([]);

    export function navigateToRowId(rowId: string): void {
        // A lot inside a closed reward group has no row until the group opens (STK-2c)
        const group = [...rewardGroups.entries()].find(([, members]) => members.some((row) => row.rowId === rowId))?.[0];
        if (group && !expandedGroups.has(group)) {
            expandedGroups = new Set([...expandedGroups, group]);
            void tick().then(() => tableRef?.navigateToRowId(rowId));
            return;
        }
        tableRef?.navigateToRowId(rowId);
    }

    const label = (key: string, fallback: string): string => translateOr((k) => $_(k), key, fallback);

    function getRowClass(row: DisplayRow): string {
        if (row.groupHead) return 'reward-group-row';
        if (row.entry) return 'lot-row-tinted reward-group-child reward-entry-row';
        return row.groupChildOf ? 'lot-row-tinted reward-group-child' : 'lot-row-tinted';
    }

    function getBrokerName(brokerId: number | null | undefined): string {
        return resolveBrokerName(brokerId ?? null, brokers, {missing: label('brokers.lots.states.IN_TRANSIT', 'In transit')});
    }

    const cells = createLotCells({
        label,
        translate: () => $_,
        currency: () => currency,
        quoteBaseQuantity: () => quoteBaseQuantity,
        brokers: () => brokers,
        brokerName: getBrokerName,
        isGroupOpen: (rowId) => expandedGroups.has(rowId),
        isEntryListOpen: (rowId) => expandedEntries.has(rowId),
        toggleGroup,
        toggleEntries,
        openCustody: (lot) => onCustodyCellClick?.(lot),
    });
    const {stateLabel, directionLabel} = cells;

    // 86, D-22: the rewards that entered each lot (the rows count them), and below the lots whose list is open
    let entriesByLot = $derived(rewardEntriesByLot(lotEvents, safeDecimal));
    let rows = $derived(buildLotRows(lots, {brokerName: getBrokerName, inTransitLabel: () => label('brokers.lots.states.IN_TRANSIT', 'In transit'), entriesByLot}));

    // STK-2c: the reward lots of one broker as one row, open or closed (rewardLotGroups.ts). Without groups the table
    // is exactly what it was: the rows as given, sorted by the table itself.
    let rewardGroups = $derived(rewardGroupRows(rows, rewardLotGroups));
    let expandedGroups = $state<Set<string>>(new Set());
    let expandedEntries = $state<Set<string>>(new Set());

    function toggleEntries(rowId: string): void {
        const next = new Set(expandedEntries);
        if (next.has(rowId)) next.delete(rowId);
        else next.add(rowId);
        expandedEntries = next;
    }

    let sortState = $state<SortState | null>(null);

    function toggleGroup(groupId: string): void {
        const next = new Set(expandedGroups);
        if (next.has(groupId)) next.delete(groupId);
        else next.add(groupId);
        expandedGroups = next;
    }

    let groupHeads = $derived(
        rewardLotGroups.flatMap((figures) => {
            const groupId = rewardGroupId(figures.opening_broker_id);
            const members = rewardGroups.get(groupId);
            return members ? [groupHeadRow(groupId, members, figures)] : [];
        }),
    );
    let childRows = $derived(new Map([...rewardGroups.entries()].map(([groupId, members]) => [groupId, members.map((row) => ({...row, groupChildOf: groupId}))])));
    let sortComparator = $derived.by<((a: DisplayRow, b: DisplayRow) => number) | undefined>(() => {
        const state = sortState;
        const column = state ? baseColumns.find((candidate) => candidate.id === state.columnId) : undefined;
        return state && column ? (a, b) => compareRowsByColumn(column, a, b, state.direction) : undefined;
    });
    // Rows the table must not order by itself: a group's lots and a lot's rewards stay under it
    let ordered = $derived(rewardGroups.size > 0 || entriesByLot.size > 0);
    let visibleRows = $derived(ordered ? withRewardEntries(arrangeRows(topLevelRows(rows, groupHeads, rewardGroups), childRows, expandedGroups, sortComparator), (row) => entryRowsOf(row, entriesByLot), expandedEntries) : rows);

    let statusEnumOptions = $derived.by<EnumOption[]>(() =>
        STATUS_FILTER_VALUES.map((state) => ({
            value: state,
            label: stateLabel(state),
        })),
    );

    let brokerEnumOptions = $derived.by<EnumOption[]>(() => [
        ...brokers.map((broker) => ({
            value: String(broker.id),
            label: broker.name ?? `#${broker.id}`,
            iconCandidates: getBrokerIconCandidates(broker),
            dotColor: getBrokerColor(broker.id, brokers).bg,
        })),
        {
            value: IN_TRANSIT_FILTER_VALUE,
            label: label('brokers.lots.states.IN_TRANSIT', 'In transit'),
        },
    ]);

    let rowActions = $derived.by<RowAction<DisplayRow>[]>(() => [
        {
            id: 'lot-view-details-action',
            icon: Eye,
            label: () => label('brokers.lots.viewLotDetail', 'View lot detail'),
            onClick: (row) => onCustodyCellClick?.(row.lot),
            // A page that cannot open it does not offer it (77 SEL-M, Q-SEL-12)
            visible: (row) => onCustodyCellClick != null && !row.groupHead && !row.entry,
        },
        {
            id: 'lot-view-gantt-action',
            icon: BarChart3,
            label: () => label('brokers.lots.viewGanttLot', 'Go to lot in Gantt'),
            onClick: (row) => onViewGanttLot?.(row.lotId),
            visible: (row) => onViewGanttLot != null && !row.groupHead && !row.entry,
        },
        {
            id: 'lot-goto-opening-transaction-action',
            icon: ExternalLink,
            label: () => label('brokers.lots.goToOpeningTransaction', 'Go to opening transaction'),
            onClick: (row) => onGotoOpeningTransaction?.(row.lot),
            visible: (row) => onGotoOpeningTransaction != null && !row.groupHead && !row.entry,
        },
        {
            id: 'lot-copy-id-action',
            icon: Copy,
            visible: (row) => !row.groupHead && !row.entry,
            label: () => label('brokers.lots.copyLotIdentifier', 'Copy lot identifier'),
            onClick: async (row) => {
                try {
                    await writeTextToClipboard(String(row.lotId));
                } catch {
                    toasts.error($_('support.clipboardUnavailable'));
                    return;
                }
                toasts.success(`${label('brokers.lots.lotIdentifierCopied', 'Lot identifier copied')}: ${row.lotId}. ${label('brokers.lots.lotIdentifierHelp', 'Stable technical identifier derived from the opening transaction, used for audit, support and API correlation.')}`);
            },
        },
    ]);

    let hasDifferingStates = $derived.by(() => new Set(rows.map((row) => row.filterStates.join('|'))).size > 1);
    let hasMixedDirections = $derived.by(() => new Set(rows.map((row) => row.direction)).size > 1);
    // A column stays visible when one of its values is unknown (null, shown as «—»): hiding it would read as zero.
    let hasPositiveAssetIncome = $derived.by(() => rows.some((row) => row.assetIncome == null || row.assetIncome > 0));
    let hasNetCosts = $derived.by(() => rows.some((row) => isUnknownOrNonZero(row.allocatedFees) || isUnknownOrNonZero(row.allocatedTaxes)));

    let baseColumns = $derived(
        buildLotColumns({
            cells,
            label,
            brokerEnumOptions,
            statusEnumOptions,
            wideDateColumn: entriesByLot.size > 0 || rows.some((row) => row.lot.opening_kind === 'REWARD'),
            hasPositiveAssetIncome,
            hasNetCosts,
            hasDifferingStates,
            hasMixedDirections,
        }),
    );

    // With groups the rows reach the table already in order: its own sort keeps them (stable), the header still shows it.
    // A reward that entered a lot has its first cell only: the figures are its lot's, and one row shows them.
    let columns = $derived(!ordered ? baseColumns : baseColumns.map((column): ColumnDef<DisplayRow> => ({...column, ...(column.sortable === false ? {} : {sortFn: () => 0}), cell: (row) => (row.entry && column.id !== 'opening-date' ? '' : column.cell(row))})));

    let effectiveSelectedLotIds = $derived(selectedLotIds ?? internalSelectedLotIds);
    // STK-2c: the selection is the set of lot ids; the table's rows show it (a group row when all its lots are selected)
    let effectiveSelectedRowIds = $derived(tableRowIdsFor(effectiveSelectedLotIds, visibleRows, rewardGroups));
    let emptyMessage = $derived(label('brokers.lots.noUnifiedLots', 'No lots match current filters'));

    function handleTableSelectionChange(selectedIds: string[]): void {
        // A group row checked or unchecked takes all its lots; the lots no row shows (a closed group's) keep their state
        const lotIds = lotsAfterTableSelection(effectiveSelectedLotIds, appliedSelectionRowIds, selectedIds, rewardGroups);
        appliedSelectionRowIds = [...selectedIds];
        if (!syncingSelection && selectedLotIds === undefined) {
            internalSelectedLotIds = lotIds;
        }
        if (!syncingSelection) {
            onSelectionChange?.(lotIds);
        }
    }

    async function syncTableSelection(nextRowIds: string[]): Promise<void> {
        if (!tableRef) return;
        const validRowIds = nextRowIds.filter((rowId) => visibleRows.some((row) => row.rowId === rowId));
        if (sameIdSet(validRowIds, appliedSelectionRowIds)) {
            return;
        }
        syncingSelection = true;
        tableRef.clearSelection();
        for (const rowId of validRowIds) {
            tableRef.toggleRowSelectionById(rowId);
        }
        appliedSelectionRowIds = [...validRowIds];
        await tick();
        syncingSelection = false;
    }

    $effect(() => {
        void visibleRows;
        if (!tableRef) return;
        void syncTableSelection(effectiveSelectedRowIds);
    });

    $effect(() => {
        if (selectedLotIds !== undefined) return;
        const visibleLotIds = new Set(rows.map((row) => row.lotId));
        const pruned = internalSelectedLotIds.filter((lotId) => visibleLotIds.has(lotId));
        if (pruned.length !== internalSelectedLotIds.length) {
            internalSelectedLotIds = pruned;
            onSelectionChange?.(pruned);
        }
    });
</script>

<section class="rounded-lg border border-lf-subtle/80 bg-lf-panel/80 text-lf-primary" data-testid="unified-lots-table">
    <div class="flex flex-wrap items-center justify-between gap-3 border-b border-lf-subtle/80 px-4 py-3">
        <div class="flex min-w-0 items-center gap-3">
            <div>
                <div class="flex items-center gap-2">
                    <div class="text-base font-semibold text-lf-primary" data-testid="unified-lots-title">{label('brokers.lots.unifiedLots', 'Lots')}</div>
                    <span class="inline-flex min-w-7 items-center justify-center rounded-full bg-lf-neutral px-2 py-0.5 text-xs font-semibold tabular-nums text-lf-secondary" data-testid="unified-lots-count">
                        {lots.length}
                    </span>
                </div>
                <div class="text-xs text-lf-muted">{translateOr((key) => $_(key, {values: {method: matchingMethod}}), 'brokers.lots.unifiedLotsHint', `Unified lots view (${matchingMethod}) with multi-selection and custody drill-down.`)}</div>
            </div>
        </div>
        <div class="flex flex-wrap items-center gap-2">
            <ColumnVisibilityToggle {tableRef} />
        </div>
    </div>

    <div class="unified-lots-table-wrap px-4 py-3">
        <DataTable
            bind:this={tableRef}
            data={visibleRows}
            {columns}
            getRowId={(row) => row.rowId}
            getRowDisplayName={(row) => `${directionLabel(row.direction)} · ${row.openingDate}`}
            {getRowClass}
            getRowStyle={(row) => brokerColorVars(row.openingBrokerId, brokers)}
            storageKey="broker-unified-lots-v3"
            initialSelectedIds={effectiveSelectedRowIds}
            enableSelection={true}
            selectionMode="multi"
            enableActions={true}
            actionsLabel={label('brokers.lots.actions', 'Actions')}
            actionsColumnWidth="72px"
            enablePagination={true}
            enableColumnVisibility={false}
            enableColumnFilters={true}
            enableSorting={true}
            enableColumnResize={true}
            enableContextMenu={true}
            {rowActions}
            tableLayout="fixed"
            defaultPageSize={25}
            {emptyMessage}
            footerCells={(footerRows: DisplayRow[]) =>
                cells.buildFooterCells(
                    lotRowsOf(
                        footerRows.filter((row) => !row.entry),
                        rewardGroups,
                    ),
                )}
            getRowSelectionState={(row: DisplayRow) => (row.groupHead && groupSelection(rewardGroups.get(row.rowId) ?? [], new Set(effectiveSelectedLotIds)) === 'partial' ? 'partial' : null)}
            opensPage={(row: DisplayRow) => !row.groupChildOf && !row.entry}
            isRowSelectable={(row: DisplayRow) => !row.entry}
            onSortChange={(state) => (sortState = state)}
            onSelectionChange={handleTableSelectionChange}
            onRowClick={(row) => (row.groupHead ? toggleGroup(row.rowId) : tableRef?.toggleRowSelectionById(row.rowId))}
            onRowDoubleClick={(row) => {
                if (!row.groupHead) onRowDoubleClick?.(row.lotId);
            }}
        />
    </div>
</section>

<style>
    @keyframes tinted-lot-highlight-pulse {
        0%,
        100% {
            background: var(--lot-highlight-base) !important;
        }
        50% {
            background: var(--lot-highlight-peak) !important;
        }
    }

    :global {
        .unified-lots-table-wrap tr.lot-row-tinted > td {
            background: color-mix(in srgb, var(--broker-vivid-light, transparent) 26%, var(--lf-surface-card));
        }
        .dark .unified-lots-table-wrap tr.lot-row-tinted > td {
            background: color-mix(in srgb, var(--broker-vivid, transparent) 14%, var(--lf-surface-card));
        }
        .unified-lots-table-wrap tr.lot-row-tinted.highlighted > td {
            /* A highlighted row is the selection tint (palette, `--lf-selected`); the pulse peaks on a deeper one. */
            --lot-highlight-base: var(--lf-selected);
            --lot-highlight-peak: color-mix(in oklab, var(--lf-checked) 20%, transparent);
            background: var(--lot-highlight-base) !important;
            animation: tinted-lot-highlight-pulse 0.6s ease-in-out 3;
        }
        /* On the selection tint the muted text falls under 4.5:1 (design system, rule 5; TC-15). */
        .unified-lots-table-wrap tr.lot-row-tinted.highlighted > td .text-lf-muted {
            color: var(--lf-text-secondary);
        }
        /* STK-2c: the reward lots group — the rewards colour of the charts (--lf-cat-index), as in the approved mockup */
        .unified-lots-table-wrap tr.reward-group-row > td {
            background: var(--lf-cat-index-soft);
            cursor: pointer;
        }
        .unified-lots-table-wrap tr.reward-group-row > td:first-child {
            box-shadow: inset 3px 0 0 var(--lf-cat-index);
        }
        .unified-lots-table-wrap tr.reward-group-child > td:first-child {
            box-shadow: inset 3px 0 0 color-mix(in srgb, var(--lf-cat-index) 45%, transparent);
        }
        .unified-lots-table-wrap tr.reward-group-child > td:nth-child(2) {
            padding-left: 2rem;
        }
        /* A reward that entered a lot is its lot's detail, one step quieter. */
        .unified-lots-table-wrap tr.reward-entry-row > td {
            cursor: default;
        }
        .unified-lots-table-wrap .reward-group-dot {
            background: var(--lf-cat-index);
        }
        .unified-lots-table-wrap tr.lot-row-tinted:hover > td {
            background: color-mix(in srgb, var(--broker-vivid-light, transparent) 68%, var(--lf-surface-card));
        }
        .dark .unified-lots-table-wrap tr.lot-row-tinted:hover > td {
            background: color-mix(in srgb, var(--broker-vivid, transparent) 22%, var(--lf-surface-card));
        }
    }
</style>
