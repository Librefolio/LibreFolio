// @vitest-environment jsdom
/**
 * DataTable — `focusableRows` (PF-C4, plan PF, PF-D24): the keyboard reaches a table's rows and chooses one.
 *
 * The coupon calendar lets the keyboard do what the chart does with the mouse through its table: the rows are reached
 * with Tab and chosen with Enter (study §11.4, PF-D24). The option is off by default, so every other table keeps its
 * rows out of the tab order.
 *
 * - on: every row has `tabindex="0"`; Enter or Space on a row calls `onRowClick` with that row, once, as a click does;
 * - on: a key that is not Enter or Space calls nothing;
 * - off (absent): no row has a `tabindex`, and Enter on a row calls nothing.
 *
 * `highlightedRowIds` (PF-C6): the rows the caller passes are highlighted, as many as it likes, and stay so after the
 * user's next action; the one row of `navigateToRowId` still goes at that action.
 *
 * Kept in a file of its own, as `DataTable.navigate.test.ts` is, because other workstreams edit `DataTable.test.ts`.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, setupI18n} from '$test/component';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';

interface Row {
    id: string;
    name: string;
}

const COLUMNS: ColumnDef<Row>[] = [{id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name}];
const ROWS: Row[] = [
    {id: 'r1', name: 'Name 1'},
    {id: 'r2', name: 'Name 2'},
    {id: 'r3', name: 'Name 3'},
];

function mount(key: string, onRowClick: (row: Row) => void, focusableRows?: boolean, extra: Record<string, unknown> = {}) {
    return render(DataTable, {
        data: ROWS,
        columns: COLUMNS as ColumnDef<unknown>[],
        getRowId: ((r: Row) => r.id) as (row: unknown) => string,
        storageKey: key,
        onRowClick: onRowClick as (row: unknown) => void,
        ...(focusableRows === undefined ? {} : {focusableRows}),
        ...extra,
    });
}

const row = (id: string) => document.querySelector(`tbody tr[data-row-id="${id}"]`) as HTMLElement;

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    document.body.innerHTML = '';
});

describe('DataTable.focusableRows — on', () => {
    it('puts every row in the tab order', () => {
        mount('focusable-on-tab', vi.fn(), true);
        for (const id of ['r1', 'r2', 'r3']) expect(row(id), `row ${id}`).toHaveAttribute('tabindex', '0');
    });

    it('Enter on a row calls onRowClick with that row, once', async () => {
        const onRowClick = vi.fn();
        mount('focusable-on-enter', onRowClick, true);
        row('r2').focus();
        await fireEvent.keyDown(row('r2'), {key: 'Enter'});
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(onRowClick).toHaveBeenCalledWith(ROWS[1]);
    });

    it('Space on a row calls onRowClick with that row, once', async () => {
        const onRowClick = vi.fn();
        mount('focusable-on-space', onRowClick, true);
        await fireEvent.keyDown(row('r3'), {key: ' '});
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(onRowClick).toHaveBeenCalledWith(ROWS[2]);
    });

    it('another key calls nothing', async () => {
        const onRowClick = vi.fn();
        mount('focusable-on-other', onRowClick, true);
        await fireEvent.keyDown(row('r1'), {key: 'a'});
        await fireEvent.keyDown(row('r1'), {key: 'ArrowDown'});
        expect(onRowClick).not.toHaveBeenCalled();
    });
});

describe('DataTable.focusableRows — off by default', () => {
    it('leaves the rows out of the tab order and Enter calls nothing', async () => {
        const onRowClick = vi.fn();
        mount('focusable-off', onRowClick);
        for (const id of ['r1', 'r2', 'r3']) expect(row(id), `row ${id}`).not.toHaveAttribute('tabindex');
        await fireEvent.keyDown(row('r1'), {key: 'Enter'});
        expect(onRowClick).not.toHaveBeenCalled();
    });
});

describe('DataTable.highlightedRowIds', () => {
    const highlighted = (id: string) => row(id).getAttribute('data-highlighted');

    it('highlights every row the caller passes, and only those', () => {
        mount('highlight-many', vi.fn(), undefined, {highlightedRowIds: ['r1', 'r3']});
        expect(highlighted('r1')).toBe('true');
        expect(highlighted('r2')).toBe('false');
        expect(highlighted('r3')).toBe('true');
    });

    it('keeps them after a click on a row: only the caller takes them away', async () => {
        const view = mount('highlight-click', vi.fn(), undefined, {highlightedRowIds: ['r1', 'r3']});
        await fireEvent.click(row('r2'));
        expect(highlighted('r1')).toBe('true');
        expect(highlighted('r3')).toBe('true');

        await view.rerender({highlightedRowIds: ['r2']});
        expect(highlighted('r1')).toBe('false');
        expect(highlighted('r2')).toBe('true');
        expect(highlighted('r3')).toBe('false');
    });

    it('absent: no row is highlighted', () => {
        mount('highlight-none', vi.fn());
        for (const id of ['r1', 'r2', 'r3']) expect(highlighted(id), `row ${id}`).toBe('false');
    });
});

describe('DataTable.focusableRows — a control inside the row', () => {
    it("Enter on an element inside a row is not the row's Enter", async () => {
        const onRowClick = vi.fn();
        mount('focusable-inner', onRowClick, true);
        const inner = document.createElement('button');
        row('r1').querySelector('td')!.appendChild(inner);
        await fireEvent.keyDown(inner, {key: 'Enter'});
        expect(onRowClick).not.toHaveBeenCalled();
    });
});
