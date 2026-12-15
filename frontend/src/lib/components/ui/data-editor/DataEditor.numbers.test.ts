// @vitest-environment jsdom
/**
 * DF-8h-6: the numbers of the data editor (prices, rates, event amounts).
 *   - a read-only cell (a provider's event, a column the caller does not let edit) is a table cell: compact, at least
 *     2 decimals, the whole value in `data-copy-text` when digits were dropped;
 *   - an editable cell is a field: it holds the whole value as a plain decimal, never in exponent form (`1e-7`).
 * English UI on an en-US browser: the digits are typed.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

vi.mock('$lib/stores/reference/countryStore', () => ({
    ensureCountriesLoaded: vi.fn(async () => {}),
    getAllCountries: vi.fn(() => []),
}));

vi.mock('$lib/stores/reference/sectorStore', () => ({
    ensureSectorsLoaded: vi.fn(async () => {}),
    getSectorKeys: vi.fn(() => []),
    getSectorEmoji: vi.fn(() => '🏷️'),
}));

import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import DataEditor from './DataEditor.svelte';
import type {ColumnDef, DataRow} from './DataEditorTypes';
import type {ParsedRow} from './CsvEditor.svelte';
import DataEditorImportHarness from '$test/harness/DataEditorImportHarness.svelte';

beforeAll(async () => {
    await setupI18n();
});

function row(date: string, rate: number | string | null, extra: Partial<DataRow> = {}): DataRow {
    return {rowId: date, date, status: 'original', originalStatus: 'original', values: {rate}, selected: false, ...extra};
}

function mount(columns: ColumnDef[], rows: DataRow[]) {
    const onchange = vi.fn();
    render(DataEditor, {props: {columns, rows, onchange}});
    return onchange;
}

/** The value the last dirty row of the editor's last change carries. */
function lastRate(onchange: ReturnType<typeof vi.fn>): unknown {
    return (onchange.mock.calls.at(-1)?.[0] as DataRow[] | undefined)?.at(-1)?.values.rate;
}

/** The rendered row of `rowId`. */
function tr(rowId: string): HTMLElement {
    const el = screen.getByTestId('data-editor-root').querySelector<HTMLElement>(`tr[data-row-id="${rowId}"]`);
    if (!el) throw new Error(`no row ${rowId}`);
    return el;
}

/** The number in a row's cell that carries the copy text, or the row's text when none does. */
function copyOf(rowId: string): string | null {
    return tr(rowId).querySelector('[data-copy-text]')?.getAttribute('data-copy-text') ?? null;
}

const EDITABLE: ColumnDef[] = [{key: 'rate', label: 'Rate', type: 'number', editable: true, required: false}];
const ERASABLE: ColumnDef[] = [{key: 'rate', label: 'Rate', type: 'number', editable: true, required: false, erasable: true}];
const FIXED: ColumnDef[] = [{key: 'rate', label: 'Rate', type: 'number', editable: false, required: false}];

describe('DataEditor — a read-only number is a table cell: compact, the whole value to copy (DF-8h-6)', () => {
    it('a read-only row of an editable column: 1.23456 reads 1.23 and copies 1.23456; 0.000001234 reads 0.0000012', () => {
        mount(EDITABLE, [row('2024-06-10', 1.23456, {readonly: true}), row('2024-06-11', 0.000001234, {readonly: true})]);
        expect(tr('2024-06-10').textContent).toContain('1.23');
        expect(tr('2024-06-10').textContent).not.toContain('1.2346');
        expect(copyOf('2024-06-10')).toBe('1.23456');
        expect(tr('2024-06-11').textContent).toContain('0.0000012');
        expect(copyOf('2024-06-11')).toBe('0.000001234');
    });

    it('a column the caller does not let edit: 1e-7 reads 0.0000001, never 1e-7', () => {
        mount(FIXED, [row('2024-06-10', 1e-7), row('2024-06-11', 1.23456)]);
        expect(tr('2024-06-10').textContent).toContain('0.0000001');
        expect(tr('2024-06-10').textContent).not.toMatch(/e-7/);
        expect(copyOf('2024-06-11')).toBe('1.23456');
    });
});

describe('DataEditor — a read-only count of whole units keeps no padding (DF-8h-6)', () => {
    it('a column whose step is whole (a volume): 1500000 reads 1,500,000, a price column 1,500,000.00', () => {
        const columns: ColumnDef[] = [
            {key: 'rate', label: 'Close', type: 'number', editable: false, required: false, step: 0.01},
            {key: 'volume', label: 'Volume', type: 'number', editable: false, required: false, step: 1},
        ];
        mount(columns, [{rowId: '2024-06-10', date: '2024-06-10', status: 'original', originalStatus: 'original', values: {rate: 1500000, volume: 1500000}, selected: false}]);
        const text = (tr('2024-06-10').textContent ?? '').replace(/\s+/g, ' ');
        expect(text).toContain('1,500,000.00');
        expect(text).toMatch(/1,500,000(?![.\d])/);
    });
});

describe('DataEditor — an editable number holds the whole value, never an exponent (DF-8h-6)', () => {
    it('the plain editable cell shows 1e-7 as 0.0000001 and 1.234567890123 whole', () => {
        mount(EDITABLE, [row('2024-06-10', 1e-7), row('2024-06-11', 1.234567890123)]);
        expect(tr('2024-06-10').querySelector<HTMLInputElement>('input.cell-editable-number')?.value).toBe('0.0000001');
        expect(tr('2024-06-11').querySelector<HTMLInputElement>('input.cell-editable-number')?.value).toBe('1.234567890123');
    });

    it('the erasable cell shows 1e-7 as 0.0000001', () => {
        mount(ERASABLE, [row('2024-06-10', 1e-7)]);
        const cell = within(tr('2024-06-10')).getByTestId('erasable-number-cell');
        expect((within(cell).getByRole('textbox') as HTMLInputElement).value).toBe('0.0000001');
    });
});

describe('DataEditor — the whole value survives an edit and an import (DF-8h-6)', () => {
    it('typing 0.00000012 in the plain cell hands the parent 1.2e-7, and the field still reads 0.00000012', async () => {
        const onchange = mount(EDITABLE, [row('2024-06-10', 1)]);
        const input = tr('2024-06-10').querySelector<HTMLInputElement>('input.cell-editable-number')!;
        await fireEvent.input(input, {target: {value: '0.00000012'}});
        expect(lastRate(onchange)).toBe(1.2e-7);
        expect(tr('2024-06-10').querySelector<HTMLInputElement>('input.cell-editable-number')?.value).toBe('0.00000012');
    });

    it('the erasable cell, typed then left (blur): it reads 0.0000001 again, never 1e-7', async () => {
        const onchange = mount(ERASABLE, [row('2024-06-10', 1)]);
        const box = within(within(tr('2024-06-10')).getByTestId('erasable-number-cell')).getByRole('textbox') as HTMLInputElement;
        await fireEvent.focus(box);
        await fireEvent.input(box, {target: {value: '0.0000001'}});
        await fireEvent.blur(box);
        expect(lastRate(onchange)).toBe(1e-7);
        const after = within(within(tr('2024-06-10')).getByTestId('erasable-number-cell')).getByRole('textbox') as HTMLInputElement;
        expect(after.value).toBe('0.0000001');
    });

    it('a CSV import of 0.0000001 reads 0.0000001 in the imported row, never 1e-7', async () => {
        const importedRows: ParsedRow[] = [{kind: 'dated', date: '2024-06-11', values: {rate: 1e-7}, lineNumber: 2}];
        render(DataEditorImportHarness, {columns: EDITABLE, rows: [row('2024-06-10', 1)], importedRows, onchange: vi.fn()});
        await fireEvent.click(screen.getByTestId('fx-data-import-btn'));
        await fireEvent.click(await screen.findByTestId('data-editor-test-import'));
        expect(tr('2024-06-11').querySelector<HTMLInputElement>('input.cell-editable-number')?.value).toBe('0.0000001');
    });
});
