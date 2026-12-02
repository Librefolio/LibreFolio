// @vitest-environment jsdom
/**
 * DataTable — `rowDetail` (87 B3): content drawn under a row, across every column, while the caller says it is open
 * (the chart of a change of «Ultime variazioni», under its row).
 *
 *   - closed rows draw nothing more; an open one draws one row under it, spanning the selection, the columns and the
 *     actions;
 *   - the caller owns the open state: a new answer of `open` redraws the detail;
 *   - without the prop, no detail row at all.
 *
 * Kept out of `DataTable.test.ts` on purpose: other workstreams edit that file. Rows addressed by `tr[data-row-id]`.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {createRawSnippet} from 'svelte';
import {Trash2} from 'lucide-svelte';
import {cleanup, render, screen, setupI18n} from '$test/component';
import DataTable from './DataTable.svelte';
import type {ColumnDef, RowAction} from './types';

interface Row {
    id: string;
    name: string;
}

const COLUMNS: ColumnDef<Row>[] = [
    {id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name},
    {id: 'id', header: 'Id', type: 'text', cell: (r) => r.id, getValue: (r) => r.id},
];
const ROWS: Row[] = [
    {id: 'r1', name: 'One'},
    {id: 'r2', name: 'Two'},
];
const ACTIONS: RowAction<Row>[] = [{id: 'noop', icon: Trash2, label: () => 'Noop', onClick: () => {}}];
const content = createRawSnippet((row: () => unknown) => ({render: () => `<p data-testid="probe-detail-${(row() as Row).id}">detail</p>`}));
/** `render` cannot carry the component generic: the rows go in as `unknown` (as in `DataTable.rowOrder.test.ts`). */
const getRowId = (row: unknown) => (row as Row).id;
const opens = (test: (row: Row) => boolean) => (row: unknown) => test(row as Row);

function mount(open: (row: Row) => boolean, extra: Record<string, unknown> = {}) {
    return render(DataTable, {data: ROWS, columns: COLUMNS as ColumnDef<unknown>[], getRowId, storageKey: 'row-detail', enablePagination: false, rowDetail: {open: opens(open), content}, ...extra});
}

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => cleanup());

describe('DataTable — rowDetail (87 B3)', () => {
    it('draws the detail under the open row only, across every column', () => {
        mount((row) => row.id === 'r2', {selectionMode: 'multi', rowActions: ACTIONS});
        expect(screen.queryByTestId('dt-row-detail-r1')).toBeNull();
        const detail = screen.getByTestId('dt-row-detail-r2');
        expect(detail.previousElementSibling).toHaveAttribute('data-row-id', 'r2');
        expect(screen.getByTestId('probe-detail-r2')).toBeInTheDocument();
        const header = detail.closest('table')?.querySelector('thead tr');
        expect(detail.querySelector('td')).toHaveAttribute('colspan', String(header?.children.length));
    });

    it('follows the caller: a new answer of `open` shows or hides it', async () => {
        const {rerender} = mount(() => false);
        expect(screen.queryByTestId('dt-row-detail-r1')).toBeNull();
        await rerender({rowDetail: {open: opens((row) => row.id === 'r1'), content}});
        expect(screen.getByTestId('dt-row-detail-r1')).toBeInTheDocument();
    });

    it('without the prop, no detail row', () => {
        render(DataTable, {data: ROWS, columns: COLUMNS as ColumnDef<unknown>[], getRowId, storageKey: 'row-detail-none', enablePagination: false});
        expect(document.querySelectorAll('tr.dt-row-detail')).toHaveLength(0);
    });
});
