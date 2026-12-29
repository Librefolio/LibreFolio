<!--
  FxTable — Table view for FX pairs list using DataTable.
  Columns: Swap ⇄, Pair (flag+code), Rate, Δ 1D, Δ Abs, Δ %, Δ multi-period, Provider(s), Manual-Only badge, Actions.
  The Δ columns read as AssetTable's (FS-B9): headed from the catalogues, a missing value last, a percent column 100 px
  wide (92 at least).
  Swap button uses fxCardInversionStore.
  Svelte 5 runes, dark mode.
  Used by: /fx list page (table/list view)
-->
<script lang="ts">
    import {goto} from '$app/navigation';
    import {_ as t} from '$lib/i18n';
    import {deltaPeriodLabel} from '$lib/features/assets/assetPriceDerived';
    import {isFxPairSyncing} from '$lib/features/fx/fxSyncGuard.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {BulkAction, ColumnDef} from '$lib/components/table/types';
    import {ArrowLeftRight, RefreshCw, RotateCw, Trash2} from 'lucide-svelte';
    import {isCardInverted, setCardInverted} from '$lib/features/fx/fxCardInversionStore';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {currencyFlag} from '$lib/utils/currency/currencyFlag.svelte';
    import {fxProviderBadgeHtml} from '$lib/utils/providerHelpers';
    import {currentLanguage} from '$lib/stores/app/language';
    import {displayFxRate, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import type {RangeDelta} from '$lib/utils/rangeChange';
    import {fxProvidersVersion} from '$lib/stores/currencyGraphStore';
    import {floatDecimalText} from '$lib/utils/core/formatFixed';
    import {formatCompactNumberHtml} from '$lib/utils/core/quantityHtml';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {marketDeltaClass} from '$lib/theme/toneClasses';

    // =========================================================================
    // Types
    // =========================================================================

    export interface FxRow {
        slug: string;
        base: string;
        quote: string;
        data: FxDataPoint[];
        manualOnly: boolean;
        providers: Array<{providerCode: string; priority: number; chainSteps?: Array<{from: string; to: string; provider: string}>}>;
        deltas?: Record<string, number | null>;
        /** The pair's Δ over the range on screen, both ways, from the backend (X-R59): the Δ Abs and Δ % columns. */
        rangeDeltas?: {direct: RangeDelta; inverse: RangeDelta} | null;
    }

    interface Props {
        data: FxRow[];
        loading?: boolean;
        visiblePeriods?: ReadonlyArray<{key: string; days: number}>;
        /** Date range start (passed to detail page on row click) */
        dateStart?: string;
        /** Date range end (passed to detail page on row click) */
        dateEnd?: string;
        onsync?: (info: {base: string; quote: string; slug: string}) => void;
        onrefresh?: (info: {base: string; quote: string; slug: string}) => void;
        ondelete?: (info: {base: string; quote: string; slug: string}) => void;
        onselectionchange?: (rows: FxRow[]) => void;
        oninversionchange?: () => void;
        /** 77 SEL-B: the bulk actions of the table's selection panel (the bar at its top, the dock at its bottom). */
        selectionActions?: BulkAction<FxRow>[];
    }

    let {data = [], loading = false, visiblePeriods = [], dateStart, dateEnd, onsync, onrefresh, ondelete, onselectionchange, oninversionchange, selectionActions}: Props = $props();

    ensureCurrenciesLoaded($currentLanguage);

    /** Exposed DataTable ref for ColumnVisibilityToggle */
    let tableRef: DataTable<FxRow> | undefined = $state(undefined);

    export function getTableRef() {
        return tableRef;
    }

    /** Track rows currently being refreshed/synced for spin animation */
    let refreshingRowIds = $state(new Set<string>());
    let syncingRowIds = $state(new Set<string>());

    // =========================================================================
    // Helpers
    // =========================================================================

    // We need reactivity for inversion — use a version counter
    let inversionVersion = $state(0);

    function toggleInversion(slug: string) {
        const current = isCardInverted(slug);
        setCardInverted(slug, !current);
        inversionVersion++;
        oninversionchange?.();
    }

    /** Bulk-toggle inversion for multiple slugs (called by parent for bulk actions). */
    export function bulkToggleInversion(slugs: string[]) {
        for (const slug of slugs) {
            const current = isCardInverted(slug);
            setCardInverted(slug, !current);
        }
        inversionVersion++;
        oninversionchange?.();
    }

    function getDisplayBase(row: FxRow): string {
        void inversionVersion; // register reactivity
        return isCardInverted(row.slug) ? row.quote : row.base;
    }

    function getDisplayQuote(row: FxRow): string {
        void inversionVersion;
        return isCardInverted(row.slug) ? row.base : row.quote;
    }

    function getRate(row: FxRow): number | null {
        void inversionVersion;
        if (row.data.length === 0) return null;
        const last = row.data[row.data.length - 1];
        return displayFxRate(last, isCardInverted(row.slug));
    }

    /** The backend's Δ over the range (X-R59), the way the row shows the pair. */
    function getDelta(row: FxRow): RangeDelta {
        void inversionVersion;
        const deltas = row.rangeDeltas;
        if (!deltas) return {abs: null, pct: null};
        return isCardInverted(row.slug) ? deltas.inverse : deltas.direct;
    }

    /** DF-8h-3: a table's number, compact (2 decimals, or 2 significant digits under 1), its whole value to copy; «—» for none. */
    function compactNumberHtml(value: number | null, showSign = false): string {
        const text = value === null ? null : floatDecimalText(value);
        return text === null ? '—' : formatCompactNumberHtml(text, {showSign});
    }

    /**
     * A change over the range as a cell, naming the day it is measured from to a mouse resting on it: a `title`, so
     * that a click or a tap stays the row's and opens the pair. No day without a change to explain.
     */
    function rangeChangeHtml(delta: RangeDelta, value: number | null, text: string): string {
        const day = value === null ? undefined : delta.referenceDate;
        const since = day ? ` title="${escapeHtml($t('assets.rangeChangeSince', {values: {date: formatDay(day)}}))}" data-reference-date="${escapeHtml(day)}"` : '';
        return `<span class="font-mono ${marketDeltaClass(value)}"${since}>${text}</span>`;
    }

    // Provider chain rendering — constants & helpers from $lib/utils/fxSync

    function providerChainHtml(row: FxRow): string {
        const prov = row.providers[0]; // Primary provider (highest priority)
        if (!prov) return '—';
        const steps = prov.chainSteps;
        if (steps && steps.length > 0) {
            // Chain route: flag FROM → [icon PROVIDER] → flag TO for each step
            const parts: string[] = [];
            for (let i = 0; i < steps.length; i++) {
                const step = steps[i];
                const fromFlag = currencyFlag(step.from);
                const toFlag = currencyFlag(step.to);
                if (i === 0) {
                    parts.push(`<span class="emoji-flag text-[10px]">${fromFlag}</span>`);
                }
                parts.push(`<span class="text-lf-muted text-[8px]">⇆</span>`);
                parts.push(fxProviderBadgeHtml(step.provider));
                parts.push(`<span class="text-lf-muted text-[8px]">⇆</span>`);
                parts.push(`<span class="emoji-flag text-[10px]">${toFlag}</span>`);
            }
            return `<div class="flex items-center gap-0.5 flex-wrap">${parts.join('')}</div>`;
        }
        // Single provider, no steps detail
        return fxProviderBadgeHtml(prov.providerCode);
    }

    // =========================================================================
    // Columns
    // =========================================================================

    let columns = $derived<ColumnDef<FxRow>[]>(
        (void $fxProvidersVersion, // trigger re-derive when FX provider icons are cached
        [
            {
                id: 'pair',
                header: () => $t('fx.filter.filterCurrency'),
                cell: (row) => {
                    const db = getDisplayBase(row);
                    const dq = getDisplayQuote(row);
                    const bFlag = currencyFlag(db);
                    const qFlag = currencyFlag(dq);
                    const manualBadge = row.manualOnly ? ' <span class="inline-flex items-center px-1 py-0.5 text-[9px] font-medium rounded bg-lf-warning-soft text-lf-warning-on-soft ml-1">✏️</span>' : '';
                    return {
                        type: 'html',
                        html: `<span class="emoji-flag">${bFlag}</span> <span class="font-semibold">${db}</span> <span class="text-lf-muted">→</span> <span class="emoji-flag">${qFlag}</span> <span class="font-semibold">${dq}</span>${manualBadge}`,
                    };
                },
                type: 'text',
                getValue: (row) => `${getDisplayBase(row)}-${getDisplayQuote(row)}`,
                width: 180,
                minWidth: 140,
            },
            {
                id: 'rate',
                header: $t('fx.rate'),
                cell: (row) => {
                    const r = getRate(row);
                    return r !== null ? {type: 'html', html: `<span class="font-mono font-bold">${compactNumberHtml(r)}</span>`} : {type: 'html', html: `<span data-fx-rate-state="missing" class="text-lf-muted">${$t('fx.rateNotAvailable')}</span>`};
                },
                type: 'number',
                getValue: (row) => getRate(row),
                width: 110,
                minWidth: 80,
            },
            {
                id: 'delta_1D',
                header: () => `Δ ${deltaPeriodLabel('1D', $t)}`,
                cell: (row) => {
                    const val = row.deltas?.['1D'] ?? null;
                    return {type: 'html', html: `<span class="font-mono ${marketDeltaClass(val)}">${formatPercent(val)}</span>`};
                },
                type: 'number',
                getValue: (row) => row.deltas?.['1D'] ?? null,
                // 81 U33: «+423,30 %» (French, with its space) needs 92 px, as in the asset table.
                width: 100,
                minWidth: 92,
            },
            {
                id: 'deltaAbs',
                header: () => $t('measure.table.deltaAbs'),
                cell: (row) => {
                    const d = getDelta(row);
                    return {type: 'html', html: rangeChangeHtml(d, d.abs, compactNumberHtml(d.abs, true))};
                },
                type: 'number',
                getValue: (row) => getDelta(row).abs,
                width: 110,
                minWidth: 80,
            },
            {
                id: 'deltaPct',
                header: () => $t('measure.table.deltaPct'),
                cell: (row) => {
                    const d = getDelta(row);
                    return {type: 'html', html: rangeChangeHtml(d, d.pct, formatPercent(d.pct))};
                },
                type: 'number',
                getValue: (row) => getDelta(row).pct,
                // 81 U33: «+423,30 %» (French, with its space) needs 92 px, as in the asset table.
                width: 100,
                minWidth: 92,
            },
            // Dynamic delta period columns
            ...visiblePeriods.map((p) => ({
                id: `delta_${p.key}`,
                header: () => `Δ ${deltaPeriodLabel(p.key, $t)}`,
                cell: (row: FxRow) => {
                    const val = row.deltas?.[p.key] ?? null;
                    return {type: 'html' as const, html: `<span class="font-mono ${marketDeltaClass(val)}">${formatPercent(val)}</span>`};
                },
                type: 'number' as const,
                getValue: (row: FxRow) => row.deltas?.[p.key] ?? null,
                // 81 U33: «+423,30 %» (French, with its space) needs 92 px, as in the asset table.
                width: 100,
                minWidth: 92,
            })),
            {
                id: 'providers',
                header: () => $t('common.providers'),
                cell: (row) => ({type: 'html', html: providerChainHtml(row)}),
                type: 'text',
                getValue: (row) => row.providers.map((p) => p.providerCode).join(', '),
                width: 160,
                minWidth: 100,
                hiddenByDefault: true,
                filterable: false,
            },
        ]),
    );
</script>

<DataTable
    bind:this={tableRef}
    {columns}
    {data}
    defaultPageSize={25}
    emptyMessage={$t('fx.empty.noPairsDesc')}
    enableActions={true}
    enableColumnFilters={true}
    enablePagination={true}
    enableSorting={true}
    getRowId={(row) => row.slug}
    isLoading={loading}
    onRowClick={(row) => {
        const inv = isCardInverted(row.slug);
        const target = inv ? `${row.quote}-${row.base}` : row.slug;
        const params = dateStart && dateEnd ? `?start=${dateStart}&end=${dateEnd}` : '';
        goto(`/fx/${target}${params}`);
    }}
    onSelectionChange={(ids) => onselectionchange?.(data.filter((row) => ids.includes(row.slug)))}
    bulkActions={selectionActions ?? []}
    selectionPanel={selectionActions !== undefined}
    rowActions={[
        {
            id: 'swap',
            label: () => $t('common.swapDirection'),
            icon: ArrowLeftRight,
            onClick: (row) => toggleInversion(row.slug),
        },
        {
            id: 'sync',
            label: () => $t('common.sync'),
            icon: RotateCw,
            onClick: async (row) => {
                syncingRowIds = new Set([...syncingRowIds, row.slug]);
                try {
                    await onsync?.({base: row.base, quote: row.quote, slug: row.slug});
                } finally {
                    syncingRowIds = new Set([...syncingRowIds].filter((id) => id !== row.slug));
                }
            },
            // A pair with no provider has nothing to sync: not offered (77 SEL-M, Q-SEL-17)
            visible: (row) => !row.manualOnly,
            // A pair that is syncing: off, reachable, and the menu says why (81 U35, one sync per pair at a time)
            blocked: (row) => (isFxPairSyncing(row.slug) ? {hint: () => $t('fx.sync.alreadyRunning', {values: {pairs: `${row.base}/${row.quote}`}}), reason: 'syncing'} : null),
            iconClass: (row) => (syncingRowIds.has(row.slug) ? 'animate-spin' : ''),
        },
        {
            id: 'refresh',
            label: () => $t('common.refresh'),
            icon: RefreshCw,
            onClick: async (row) => {
                refreshingRowIds = new Set([...refreshingRowIds, row.slug]);
                try {
                    await onrefresh?.({base: row.base, quote: row.quote, slug: row.slug});
                } finally {
                    refreshingRowIds = new Set([...refreshingRowIds].filter((id) => id !== row.slug));
                }
            },
            iconClass: (row) => (refreshingRowIds.has(row.slug) ? 'animate-spin' : ''),
        },
        {
            id: 'delete',
            label: () => $t('common.delete'),
            icon: Trash2,
            onClick: (row) => ondelete?.({base: row.base, quote: row.quote, slug: row.slug}),
            variant: 'danger',
        },
    ]}
    storageKey="fxTable"
/>
