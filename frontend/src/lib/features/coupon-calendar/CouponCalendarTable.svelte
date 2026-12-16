<!--
  CouponCalendarTable — the payment days of a coupon calendar in a `DataTable` with its pagination (plan PF, PF-C4): date
  (with «next» beside it), days from «a», period, amount per 100 (the parts of a day with a coupon and a bonus, each with
  its amount), state. A click on a row (or Enter on it) chooses it; the chosen row is the selection's colour.

  - It opens on the page of the «next» row; `navigate(id)` takes it to the page of a row chosen elsewhere (a tick).
  - The choice is the parent's (`selected`): the table's own single selection only follows it.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {type ColumnDef, DataTable} from '$lib/components/table';
    import CouponCalendarCell from './CouponCalendarCell.svelte';
    import type {CouponRow} from './couponCalendar';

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

    const cell = (column: 'date' | 'days' | 'period' | 'per100' | 'state') => (row: CouponRow) => ({type: 'custom' as const, component: CouponCalendarCell, props: {row, column, referenceIsToday}});

    const columns: ColumnDef<CouponRow>[] = $derived([
        {id: 'date', header: () => $t('couponCalendar.columns.date'), type: 'custom', sortable: false, filterable: false, cell: cell('date')},
        {id: 'days', header: () => $t('couponCalendar.columns.days'), type: 'custom', sortable: false, filterable: false, cell: cell('days')},
        {id: 'period', header: () => $t('couponCalendar.columns.period'), type: 'custom', sortable: false, filterable: false, cell: cell('period')},
        {id: 'per100', header: () => $t('couponCalendar.columns.per100'), type: 'custom', sortable: false, filterable: false, align: 'right', cell: cell('per100')},
        {id: 'state', header: () => $t('couponCalendar.columns.state'), type: 'custom', sortable: false, filterable: false, cell: cell('state')},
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

<div data-testid={testId}>
    <DataTable
        bind:this={table}
        data={[...rows]}
        {columns}
        getRowId={(row) => row.id}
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
