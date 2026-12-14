// @vitest-environment jsdom
/**
 * DataTable — the methods it offers to its owner (`bind:this`).
 *
 * The component's script is split across modules; what a caller reaches through the instance must stay the same
 * list. A method that drops out fails here, by name, instead of in the one caller that used it.
 */
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {render, setupI18n} from '$test/component';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';

const PUBLIC_METHODS = ['navigateToRowId', 'getColumnsForVisibility', 'toggleColumnVisibilityById', 'setColumnOrder', 'resetColumnLayout', 'setColumnWidth', 'clearSelection', 'clearFilters', 'toggleRowSelectionById', 'getPageRowIds', 'getSortedRowIds'];

interface Row {
    id: string;
}

const COLUMNS: ColumnDef<Row>[] = [{id: 'id', header: 'Id', type: 'text', cell: (r) => r.id, getValue: (r) => r.id}];

beforeEach(async () => {
    await setupI18n();
});

afterEach(() => {
    document.body.innerHTML = '';
});

describe('DataTable — public methods', () => {
    it('offers every method its owners call', () => {
        const {component} = render(DataTable, {
            data: [{id: 'r1'}],
            columns: COLUMNS as ColumnDef<unknown>[],
            getRowId: ((r: Row) => r.id) as (row: unknown) => string,
            storageKey: 'surface',
        });
        const api = component as unknown as Record<string, unknown>;

        expect(PUBLIC_METHODS.filter((name) => typeof api[name] !== 'function')).toEqual([]);
    });
});
