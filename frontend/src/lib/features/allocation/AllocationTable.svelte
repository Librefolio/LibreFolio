<!--
  AllocationTable — the slices of the base as a table (lane 80, F3): the slice, its amount, its share of the selection, its share
  of the portfolio and how many assets make it up. What is excluded stays at the bottom, struck, with no share.

  A click on a slice opens it in place: the assets that make it up, each with its amount and its share of the slice (no modal).
  The keyboard does the same (ALF-5b): the rows take the focus, and Enter or Space on a row is its click.
  Everything is the backend's; a share it did not send (base at or below zero) shows as «—». Amounts are personal money:
  masked with the privacy toggle (the columns are built again when it flips, so the cells follow it), the percentages stay.

  Built on `DataTable` (lane 86, C2–C3): no sorting, filters, paging or selection (the order is the backend's, largest first, and a
  detail row sits under its slice), but the columns can be resized, moved and hidden with the table's own tools (the eye above it),
  remembered once for every page. The numbers and their headings line up on the right, at a set width (a wide card shares its spare room among the columns); the names
  scroll when they do not fit. A row of an asset (an asset of a slice, an asset of the Asset dimension, an excluded asset) has
  the row menu with «View Asset».

  The chart above and the table point at each other: with the mouse on a row, `onPoint` says which bucket it is (a slice, an
  asset of a slice, a bucket left out; `null` for any other row and once the mouse leaves; a finger never hovers), and
  `reveal(bucket)` opens a bucket's row, scrolls to it and flashes it.

  Test ids: `{testId}` (root, with `data-dimension`) and `{testId}-hint`; the rows are `DataTable`'s `tr[data-row-id]`, whose id says what
  they are: `slice:<bucket>`, `detail:<bucket>:<asset id>`, `excluded:bucket:<bucket>`, `excluded:asset:<id>`, `excluded:fixed:<reason>`.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import {_} from '$lib/i18n';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import {attachOverflowMarqueeToDescendants} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {assetRowActions} from '$lib/features/dashboard/assetActions';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import TweenedCell from '$lib/components/table/TweenedCell.svelte';
    import {tweenedAmountCell} from '$lib/components/table/tweenedCells';
    import type {CellContent, ColumnDef} from '$lib/components/table/types';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {ensureCountriesLoaded, getCountryInfo} from '$lib/stores/reference/countryStore';
    import {ensureSectorsLoaded, getSectorEmoji, sectorEmojiVersion} from '$lib/stores/reference/sectorStore';
    import type {AllocationResponse} from './allocationQuery';
    import {assetNamesOf, tableRows, type AllocationRow} from './allocationView';
    import {assetLabel, COMPACT_MONEY, sliceLabel, type RowLabel, type Translate} from './allocationLabels';

    interface Props {
        view: AllocationResponse;
        testId: string;
        /** The bucket whose row the mouse is on; `null` when it is on none. */
        onPoint?: (bucket: string | null) => void;
    }

    let {view, testId, onPoint}: Props = $props();

    let expanded = $state<ReadonlySet<string>>(new Set());
    let tableRef: DataTable<AllocationRow> | undefined = $state(undefined);
    let wrapper: HTMLDivElement | undefined = $state(undefined);
    // The names are drawn as HTML cells: the marquee attaches to them as they come and go.
    onMount(() => (wrapper ? attachOverflowMarqueeToDescendants(wrapper) : undefined));
    // The rows are `DataTable`'s: the mouse is followed from here, on the element around them.
    onMount(() => {
        const element = wrapper;
        if (!element) return;
        const over = (event: PointerEvent) => {
            if (event.pointerType === 'mouse') onPoint?.(bucketUnder(event.target));
        };
        const leave = () => onPoint?.(null);
        element.addEventListener('pointerover', over);
        element.addEventListener('pointerleave', leave);
        return () => {
            element.removeEventListener('pointerover', over);
            element.removeEventListener('pointerleave', leave);
        };
    });

    // The country and sector names arrive from the stores: ask for them, and read their version so the labels are drawn again.
    $effect(() => {
        void ensureCountriesLoaded();
        void ensureSectorsLoaded();
    });
    const sectorVersion = $derived(sectorEmojiVersion());

    const rows = $derived(tableRows(view, expanded));
    const names = $derived(assetNamesOf(view));
    const t = (key: string, options?: Parameters<Translate>[1]) => $_(key, options as never);

    function toggle(row: AllocationRow): void {
        if (row.kind !== 'slice' || !row.expandable) return;
        const next = new Set(expanded);
        if (next.has(row.key)) next.delete(row.key);
        else next.add(row.key);
        expanded = next;
    }

    /** The bucket of the row an element sits in: a slice, an asset of a slice, or a bucket left out of the base. */
    function bucketUnder(target: EventTarget | null): string | null {
        const id = target instanceof Element ? target.closest('tr[data-row-id]')?.getAttribute('data-row-id') : null;
        const row = id ? rows.find((candidate) => candidate.id === id) : undefined;
        if (!row || (row.kind === 'excluded' && row.excluded !== 'bucket')) return null;
        return row.key;
    }

    /**
     * Shows a bucket's row, as the chart asks for it: a closed slice opens on its assets (it is never closed), and the table
     * scrolls to the row and flashes it. A bucket left out of the base has its struck row; a bucket with no row, nothing.
     */
    export async function reveal(bucket: string): Promise<void> {
        const row = rows.find((candidate) => candidate.key === bucket && (candidate.kind === 'slice' || candidate.excluded === 'bucket'));
        if (!row) return;
        if (row.expandable && !row.expanded) {
            toggle(row);
            // The table finds the row among those drawn: wait for the new ones.
            await tick();
        }
        tableRef?.navigateToRowId(row.id);
    }

    const percent = (value: string | null | undefined) => (value == null ? '—' : formatPercent(parseFloat(value), {digits: 1, signed: false}));

    function labelOf(row: AllocationRow): RowLabel {
        const deps = {t, assetNames: names, country: getCountryInfo, sectorEmoji: getSectorEmoji};
        if (row.kind === 'detail') return assetLabel(deps, row.assetId as number);
        if (row.kind === 'excluded') {
            if (row.excluded === 'asset') return assetLabel(deps, row.assetId as number);
            if (row.excluded === 'unattributable') return {text: t(`allocation.unattributable.${row.key}`)};
            return sliceLabel(deps, view.dimension === 'asset' ? 'sector' : view.dimension, row.key);
        }
        return sliceLabel(deps, view.dimension, row.key, row.assetId);
    }

    function labelHtml(row: AllocationRow): string {
        const label = labelOf(row);
        const lead = label.iconUrl ? `<img src="${escapeHtml(label.iconUrl)}" alt="" class="inline-block h-4 w-4 shrink-0 object-contain" />` : label.glyph ? `<span class="emoji-flag shrink-0">${escapeHtml(label.glyph)}</span>` : '';
        const caret = row.kind === 'slice' && row.expandable ? `<span aria-hidden="true" class="shrink-0 text-lf-muted">${row.expanded ? '▾' : '▸'}</span>` : row.kind === 'detail' ? '<span aria-hidden="true" class="shrink-0 text-lf-muted">↳</span>' : '';
        const suffix = row.kind === 'excluded' ? `<span class="shrink-0 text-lf-muted">${escapeHtml(t('allocation.table.excluded'))}</span>` : '';
        return `<span class="flex min-w-0 items-center gap-1">${caret}${lead}<span class="${overflowScrollTextClass} flex-1" title="${escapeHtml(label.text)}">${escapeHtml(label.text)}</span>${suffix}</span>`;
    }

    const html = (value: string): CellContent => ({type: 'html', html: value});
    /** A share as the table writes it: one decimal, no sign. */
    const sharePercent = (value: number): string => formatPercent(value, {digits: 1, signed: false});
    /** An excluded row is struck: on the content of each cell, where a decoration always reaches. */
    const strike = (row: AllocationRow): string => (row.kind === 'excluded' ? 'line-through text-lf-muted' : '');

    // Built again when the privacy flag flips (and when the sector names arrive), so that every cell follows both.
    const columns = $derived.by<ColumnDef<AllocationRow>[]>(() => {
        void isPrivacyEnabled();
        void sectorVersion;
        const base = {sortable: false, filterable: false} as const;
        /** A column of numbers: a fixed width, the heading over its numbers, on the right. */
        const numbers = (width: number) => ({...base, type: 'text' as const, align: 'right' as const, width, minWidth: 60});
        const rightClass = (row: AllocationRow, extra: string) => `block whitespace-nowrap tabular-nums ${extra} ${strike(row)}`;
        const right = (row: AllocationRow, extra: string, content: string) => html(`<span class="${rightClass(row, extra)}">${content}</span>`);
        /** A figure that moves to its new value after a new answer (86 ANIM step 2); another currency jumps. */
        const figure = (row: AllocationRow, extra: string, value: number, format: (shown: number) => string, currency?: string): CellContent => ({
            type: 'custom',
            component: TweenedCell,
            props: {value, format, currency, jumpKey: view.currency, class: rightClass(row, extra)},
        });
        /** A share the backend gave, moving; «—» when it sent none. */
        const share = (row: AllocationRow, extra: string, value: string | null, format: (shown: number) => string = sharePercent): CellContent => (value == null ? right(row, extra, '—') : figure(row, extra, parseFloat(value), format));
        return [
            {...base, id: 'label', width: 180, minWidth: 120, header: () => $_(`allocation.dimension.${view.dimension}`), type: 'text', cell: (row) => html(`<span class="${strike(row)}">${labelHtml(row)}</span>`)},
            // The amount, compact, through the one formatter (masked under privacy), the currency's markup after it, its whole
            // value to copy (DF-8h-5).
            {...numbers(120), id: 'amount', header: () => $_('allocation.table.amount'), cell: (row) => tweenedAmountCell(row.amount, view.currency, {sensitivity: 'personal'}, rightClass(row, COMPACT_MONEY), view.currency)},
            {
                ...numbers(140),
                id: 'shareOfSelection',
                header: () => $_('allocation.table.shareOfSelection'),
                cell: (row) =>
                    row.kind === 'excluded'
                        ? right(row, '', '—')
                        : row.kind === 'detail'
                          ? row.shareOfSlice == null
                              ? right(row, '', escapeHtml(t('allocation.table.ofSlice', {values: {share: '—'}})))
                              : figure(row, '', parseFloat(row.shareOfSlice), (shown) => t('allocation.table.ofSlice', {values: {share: sharePercent(shown)}}))
                          : share(row, 'font-semibold', row.shareOfSelection),
            },
            {...numbers(140), id: 'shareOfPortfolio', header: () => $_('allocation.table.shareOfPortfolio'), cell: (row) => (row.kind === 'slice' ? share(row, '', row.shareOfPortfolio) : right(row, '', row.kind === 'excluded' ? '—' : ''))},
            {...numbers(70), id: 'assets', header: () => $_('allocation.table.assets'), cell: (row) => right(row, '', row.assetCount === null ? '' : String(row.assetCount))},
        ];
    });

    /** The asset a row stands for: an asset of a slice, an excluded asset, a slice of the Asset dimension. The cash is none. */
    const assetOf = (row: AllocationRow): number | null => (row.kind === 'detail' || (row.kind === 'excluded' && row.excluded === 'asset') || (row.kind === 'slice' && view.dimension === 'asset') ? (row.assetId ?? null) : null);
    // «View Asset» only: this tab has no lots panel to analyse them in.
    const rowActions = assetRowActions<AllocationRow>({t: (key) => $_(key), assetIdOf: assetOf, onAnalyze: () => undefined})
        .filter((action) => action.id === 'view-asset')
        .map((action) => ({...action, visible: (row: AllocationRow) => assetOf(row) !== null}));

    const rowClass = (row: AllocationRow): string => (row.kind === 'excluded' ? 'text-lf-muted' : row.kind === 'detail' ? 'bg-lf-panel text-lf-secondary' : row.expandable ? 'cursor-pointer' : '');
    // With something sold short the slices' shares divide by the slices plus its total, so the columns alone pass 100.
    const hint = $derived(view.base_share_of_portfolio == null ? $_('allocation.table.hintNoShare') : $_(view.shorts ? 'allocation.table.hintShorts' : 'allocation.table.hint', {values: {share: percent(view.base_share_of_portfolio)}}));
</script>

<div data-testid={testId} data-dimension={view.dimension} aria-label={$_('allocation.table.label')} bind:this={wrapper}>
    <div class="mb-2 flex justify-end">
        <ColumnVisibilityToggle {tableRef} />
    </div>
    <DataTable
        bind:this={tableRef}
        data={rows}
        {columns}
        getRowId={(row) => row.id}
        storageKey="allocation-table"
        enableSelection={false}
        enableActions={true}
        {rowActions}
        actionsColumnWidth="64px"
        enableSorting={false}
        enableColumnFilters={false}
        enableColumnResize={true}
        enablePagination={false}
        enableColumnVisibility={false}
        enableContextMenu={true}
        stickyHeader={false}
        tableLayout="fixed"
        emptyMessage={$_('allocation.table.empty')}
        getRowClass={rowClass}
        onRowClick={toggle}
        focusableRows={true}
    />
    <p class="mt-2 text-center text-xs italic text-lf-muted" data-testid="{testId}-hint">{hint}</p>
</div>
