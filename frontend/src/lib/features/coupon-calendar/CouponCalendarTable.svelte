<!--
  CouponCalendarTable — the payment days of a coupon calendar in a `DataTable` with its pagination (plan PF, PF-C4): date
  (with «next» beside it), period, days from «a», amount per 100 (the parts of a day with a coupon and a bonus, each with
  its amount). The rows of the page's period lie on the background the period has in the chart (GR-D36). A click on a row (or Enter on it) chooses it; the chosen row is the selection's colour.

  - It opens on the page of the «next» row; `navigate(id)` takes it to the page of a row chosen elsewhere (a tick).
  - The choice is the parent's (`selected`): the table's own single selection only follows it.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {type ColumnDef, DataTable} from '$lib/components/table';
    import CouponCalendarCell from './CouponCalendarCell.svelte';
    import {periodRowClass, type CouponRow} from './couponCalendar';

    interface Props {
        rows: readonly CouponRow[];
        /** The chosen rows' ids. */
        selected: readonly string[];
        /** A click on a row: its id. */
        onpick?: (id: string) => void;
        /** «a» is today: zero days read «today», not «that day». */
        referenceIsToday: boolean;
        testId?: string;
    }

    let {rows, selected, onpick, referenceIsToday, testId = 'coupon-calendar-table'}: Props = $props();

    let table = $state<ReturnType<typeof DataTable> | null>(null);

    const cell = (column: 'date' | 'days' | 'period' | 'per100') => (row: CouponRow) => ({type: 'custom' as const, component: CouponCalendarCell, props: {row, column, referenceIsToday}});

    // Each column is as wide as what it draws (the style below), `minWidth` its floor; the table scrolls inside its card.
    const column = (id: 'date' | 'days' | 'period' | 'per100', header: () => string, minWidth: number, align?: 'right'): ColumnDef<CouponRow> => ({id, header, type: 'custom', sortable: false, filterable: false, minWidth, align, cell: cell(id)});
    const columns: ColumnDef<CouponRow>[] = $derived([
        column('date', () => $t('common.date'), 130),
        column('period', () => $t('couponCalendar.columns.period'), 150),
        column('days', () => $t('couponCalendar.columns.days'), 100),
        column('per100', () => $t('couponCalendar.columns.per100'), 100, 'right'),
    ]);

    const chosen = $derived(selected.length === 1 ? selected[0] : null);

    // The table's single selection follows the parent's choice, both ways: a tick chosen, or nothing chosen.
    $effect(() => {
        if (chosen === null) table?.clearSelection();
    });

    onMount(() => {
        const next = rows.find((row) => row.isNext);
        if (next) void tick().then(() => table?.navigateToRowId(next.id, {scroll: false, highlight: false}));
    });

    /** Takes the table to the page holding `id`, without moving the view. */
    export function navigate(id: string): void {
        table?.navigateToRowId(id, {scroll: false, highlight: false});
    }
</script>

<div class="coupon-table" data-testid={testId}>
    <DataTable
        bind:this={table}
        data={[...rows]}
        {columns}
        getRowId={(row) => row.id}
        getRowClass={periodRowClass}
        storageKey="coupon-calendar-table"
        tableLayout="auto"
        selectionMode="single"
        selectedRowId={chosen}
        onRowClick={(row) => onpick?.(row.id)}
        focusableRows
        enableSorting={false}
        enableColumnFilters={false}
        enableColumnVisibility={false}
        defaultPageSize={10}
    />
</div>

<style>
    /* A `DataTable` cell counts nothing towards its column's width (`max-width: 0`): here every column is as wide as its
       content, so nothing is cut on a phone. */
    .coupon-table :global(td[data-column-id]) {
        max-width: none;
    }
</style>
