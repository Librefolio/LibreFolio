// @vitest-environment jsdom
/**
 * DataTable — figures that move (86 ANIM step 2, the developer's decision of 01/12/2026, road (a)).
 *
 * - The rows are keyed by `getRowId`, the cells by the column's id: a sort, a filter or a hidden column moves the row and
 *   its cells, so a figure that moves (`TweenedCell`) never travels from another row's or another column's value. The same
 *   holds for every cell with a state (an edited field, a marquee).
 * - Two rows the caller gave the same id are both drawn (the second keeps its own key): never an error.
 * - The table lets its figures move with 50 rows in view at most (`TABLE_MOTION_MAX_ROWS`); with more they jump.
 * - The sign of a row that cannot be selected has a name (85 BTN-9, the entry left to the 86): its tooltip is the description.
 *
 * jsdom has no `matchMedia`, so motion is on; «right after» a change no animation frame has run yet: a figure that reads
 * the value of its own row there did not travel.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {tick} from 'svelte';
import {get} from 'svelte/store';
import {cleanup, render, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import DataTable from './DataTable.svelte';
import TweenedCell, {TABLE_MOTION_MAX_ROWS} from './TweenedCell.svelte';
import type {ColumnDef} from './types';

interface Row {
    id: string;
    a: number;
    b: number;
}

const format = (value: number) => value.toFixed(2);
const figure = (value: number) => ({type: 'custom' as const, component: TweenedCell, props: {value, format}});
const COLUMN_A: ColumnDef<Row> = {id: 'a', header: 'A', type: 'number', cell: (r) => figure(r.a), getValue: (r) => r.a};
const COLUMN_B: ColumnDef<Row> = {id: 'b', header: 'B', type: 'number', cell: (r) => figure(r.b), getValue: (r) => r.b};

function mount(key: string, data: Row[], props: Record<string, unknown> = {}) {
    return render(DataTable, {
        data,
        columns: [COLUMN_A, COLUMN_B] as ColumnDef<unknown>[],
        getRowId: ((r: Row) => r.id) as (row: unknown) => string,
        storageKey: `tween-${key}`,
        enableSelection: false,
        enablePagination: false,
        ...props,
    });
}

/** The text of a row's cell, the row found by its id, the cell by its column. */
function cell(rowId: string, columnId: string): string {
    const element = document.querySelector(`tbody tr[data-row-id="${rowId}"] td[data-column-id="${columnId}"]`);
    if (!element) throw new Error(`no cell ${columnId} in row ${rowId}`);
    return (element.textContent ?? '').trim();
}

const rows = (count: number, value: (index: number) => number) => Array.from({length: count}, (_, index) => ({id: `r${index + 1}`, a: value(index), b: value(index) + 1000}));

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('DataTable — a figure stays with its row and its column (ANIM)', () => {
    it('rows in another order: every figure still reads its own row, with no travel', async () => {
        const first = [
            {id: 'r1', a: 10, b: 1010},
            {id: 'r2', a: 20, b: 1020},
        ];
        const {rerender} = mount('order', first);
        await rerender({data: [first[1], first[0]]});
        await tick();
        expect(cell('r1', 'a')).toBe('10.00');
        expect(cell('r2', 'a')).toBe('20.00');
    });

    it('columns in another order: every figure still reads its own column, with no travel', async () => {
        const data = [{id: 'r1', a: 10, b: 1010}];
        const {component} = mount('columns', data);
        (component as unknown as {setColumnOrder: (order: string[]) => void}).setColumnOrder(['b', 'a']);
        await tick();
        const order = [...document.querySelectorAll('tbody tr[data-row-id="r1"] td[data-column-id]')].map((td) => td.getAttribute('data-column-id'));
        expect(order, 'barrier: the columns changed places').toEqual(['b', 'a']);
        expect(cell('r1', 'a')).toBe('10.00');
        expect(cell('r1', 'b')).toBe('1010.00');
    });

    it('a new value of the same row moves', async () => {
        const {rerender} = mount('moves', [{id: 'r1', a: 10, b: 1010}]);
        await rerender({data: [{id: 'r1', a: 20, b: 1010}]});
        await tick();
        expect(cell('r1', 'a'), 'right after the change the figure is still on its way').not.toBe('20.00');
    });

    it('two rows with the same id are both drawn', () => {
        mount('twins', [
            {id: 'r1', a: 10, b: 1010},
            {id: 'r1', a: 20, b: 1020},
        ]);
        expect(document.querySelectorAll('tbody tr[data-row-id="r1"]')).toHaveLength(2);
    });
});

describe('DataTable — up to 50 rows in view the figures move, beyond they jump (ANIM)', () => {
    it(`${TABLE_MOTION_MAX_ROWS} rows: a new value moves`, async () => {
        const {rerender} = mount(
            'fifty',
            rows(TABLE_MOTION_MAX_ROWS, (index) => index),
        );
        await rerender({data: rows(TABLE_MOTION_MAX_ROWS, (index) => index + 500)});
        await tick();
        expect(cell('r1', 'a')).not.toBe('500.00');
    });

    it(`${TABLE_MOTION_MAX_ROWS + 1} rows: a new value jumps`, async () => {
        const {rerender} = mount(
            'fifty-one',
            rows(TABLE_MOTION_MAX_ROWS + 1, (index) => index),
        );
        await rerender({data: rows(TABLE_MOTION_MAX_ROWS + 1, (index) => index + 500)});
        await tick();
        expect(cell('r1', 'a')).toBe('500.00');
    });
});

describe('DataTable — the sign of a row that cannot be selected has a name (85 BTN-9)', () => {
    it('named «not selectable», its reason read as the description', () => {
        mount('locked', [{id: 'r1', a: 10, b: 1010}], {
            enableSelection: true,
            isRowSelectable: ((r: Row) => r.id !== 'r1') as (row: unknown) => boolean,
            disabledRowTooltip: (() => 'Held by an open import') as (row: unknown) => string,
        });
        const row = document.querySelector<HTMLElement>('tbody tr[data-row-id="r1"]') as HTMLElement;
        const sign = within(row).getByRole('button', {name: get(_)('table.rowNotSelectable')});
        expect(sign).toHaveAccessibleDescription('Held by an open import');
    });
});
