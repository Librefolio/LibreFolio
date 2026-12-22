/**
 * The FX rate editor's rows (DF-8h-7): each row holds a rate and the direction it is written in, and nothing here
 * divides. Rates read the other way come from the backend (`inverseRate`); a CSV row written the other way stays as the
 * file writes it, and the backend orients it when it is saved (`upsert_rates_bulk`, row by row).
 *
 * 1. `fxRowsFromPoints(points, base, quote)`: one row per point in the direction the page shows, `base → quote`: the
 *    point's `rate` when that is the stored direction, its `inverseRate` when the page shows the pair inverted.
 * 2. `importedFxRows(rows, from, to)`: the file's rate as the file writes it, with the file's direction, always set.
 * 3. `fxUpsertItems(rows)`: the edited and appended rows with a rate above 0, each with its own pair, the rate as a
 *    decimal text; `invalid` counts the rest.
 * 4. `fxPreviewPoints(rows, base, quote)`: the pending rows the chart can draw: only those in the direction it shows.
 * 5. `exportedFxPairs(text)`: the pairs a file of the pair's own export names, from its `base`/`quote` columns.
 */
import {describe, expect, it} from 'vitest';
import type {DataRow} from '$lib/components/ui/data-editor/DataEditorTypes';
import type {ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';
import type {FxDataPoint} from './fxStoreRegistry';
import {exportedFxPairs, fxDirectionLabel, fxPreviewPoints, fxRowsFromPoints, fxUpsertItems, importedFxRows} from './fxEditorRows';

/** A stored point of EUR-USD: `rate` EUR→USD, `inverseRate` USD→EUR as the backend gives it. 1/0.3 in float is 3.3333333333333335. */
const POINT: FxDataPoint = {date: '2026-03-02', rate: 0.3, inverseRate: 3.33333333333333, backwardFillInfo: null};

function row(date: string, values: Record<string, unknown>, status: DataRow['status'] = 'edited'): DataRow {
    return {rowId: date, date, status, originalStatus: status === 'appended' ? 'appended' : 'original', values, selected: false};
}

describe('fxRowsFromPoints — the rows in the direction the page shows, read and never divided', () => {
    it('shown as stored (EUR → USD): the rate, with its direction', () => {
        const [only] = fxRowsFromPoints([POINT], 'EUR', 'USD');

        expect(only.values).toEqual({rate: 0.3, direction: fxDirectionLabel('EUR', 'USD')});
        expect(only._originalValues, 'not the same values to revert to').toEqual(only.values);
    });

    it('shown inverted (USD → EUR): the backend’s inverse, not the stored rate under the other label nor 1/0.3', () => {
        const [only] = fxRowsFromPoints([POINT], 'USD', 'EUR');

        expect(only.values).toEqual({rate: 3.33333333333333, direction: fxDirectionLabel('USD', 'EUR')});
    });

    it('keeps the date as the row id and the backward-fill days', () => {
        const [only] = fxRowsFromPoints([{...POINT, backwardFillInfo: {actualRateDate: '2026-02-27', daysBack: 3}}], 'EUR', 'USD');

        expect({rowId: only.rowId, date: only.date, status: only.status, staleDays: only.staleDays}).toEqual({rowId: '2026-03-02', date: '2026-03-02', status: 'original', staleDays: 3});
    });
});

describe('importedFxRows — a CSV row keeps the file’s rate and the file’s direction', () => {
    const parsed: ParsedRow[] = [{kind: 'dated', date: '2026-03-03', values: {rate: 0.85}, lineNumber: 2}];

    it('written the other way (USD → EUR on an EUR → USD page): the file’s value, not its inverse, and the file’s direction', () => {
        const [only] = importedFxRows(parsed, 'USD', 'EUR');

        expect(only).toMatchObject({kind: 'dated', date: '2026-03-03', values: {rate: 0.85, direction: fxDirectionLabel('USD', 'EUR')}});
    });

    it('written the page’s way: the direction is set too, so a second import replaces an earlier reversed one whole', () => {
        const [only] = importedFxRows(parsed, 'EUR', 'USD');

        expect(only.values.direction).toBe(fxDirectionLabel('EUR', 'USD'));
    });
});

describe('fxUpsertItems — each row with its own pair, the rate as decimal text', () => {
    it('sends a reversed row with the file’s pair and a row typed in with the pair shown', () => {
        const {items, invalid} = fxUpsertItems([row('2026-03-02', {rate: 0.85, direction: fxDirectionLabel('USD', 'EUR')}), row('2026-03-03', {rate: 1.08, direction: fxDirectionLabel('EUR', 'USD')}, 'appended')]);

        expect(items).toEqual([
            {base: 'USD', quote: 'EUR', date: '2026-03-02', rate: '0.85'},
            {base: 'EUR', quote: 'USD', date: '2026-03-03', rate: '1.08'},
        ]);
        expect(invalid).toBe(0);
    });

    it('sends the decimal text, never a float’s digits: 0.1 + 0.2 typed as a sum reads 0.3, a typed text stays exact', () => {
        const {items} = fxUpsertItems([row('2026-03-02', {rate: 0.1 + 0.2, direction: fxDirectionLabel('EUR', 'USD')}), row('2026-03-03', {rate: '1.23456789012345', direction: fxDirectionLabel('EUR', 'USD')}), row('2026-03-04', {rate: '1,5', direction: fxDirectionLabel('EUR', 'USD')})]);

        expect(items.map((item) => item.rate)).toEqual(['0.3', '1.23456789012345', '1.5']);
    });

    it('leaves out rows with no rate above 0, and counts them; original and deleted rows are not upserts', () => {
        const direction = fxDirectionLabel('EUR', 'USD');
        const {items, invalid} = fxUpsertItems([
            row('2026-03-02', {rate: 0, direction}),
            row('2026-03-03', {rate: '-1', direction}),
            row('2026-03-04', {rate: '', direction}),
            row('2026-03-05', {rate: Number.NaN, direction}),
            row('2026-03-06', {rate: 'abc', direction}),
            row('2026-03-07', {rate: 1.1, direction}, 'original'),
            row('2026-03-08', {rate: 1.2, direction}, 'deleted'),
        ]);

        expect(items).toEqual([]);
        expect(invalid).toBe(5);
    });

    it('sends a rate above 0 past the decimal bound as it is written: the server refuses it and names the day (X-R46)', () => {
        // 1E-101 is below the smallest rate the column keeps; its exponent is past the bound the editor expands
        // (MAX_DECIMAL_EXPONENT). Left out here, the save would never tell which day was refused.
        const direction = fxDirectionLabel('EUR', 'USD');
        const {items, invalid} = fxUpsertItems([row('2026-03-02', {rate: 1e-101, direction}, 'appended'), row('2026-03-03', {rate: '1e-101', direction}), row('2026-03-04', {rate: '2E+150', direction})]);

        expect(items.map((item) => item.rate)).toEqual(['1e-101', '1e-101', '2E+150']);
        expect(invalid).toBe(0);
    });

    it('still leaves out a rate past the bound that is not above 0', () => {
        const direction = fxDirectionLabel('EUR', 'USD');
        const {items, invalid} = fxUpsertItems([row('2026-03-02', {rate: '0e-101', direction}), row('2026-03-03', {rate: '-1e-101', direction})]);

        expect(items).toEqual([]);
        expect(invalid).toBe(2);
    });
});

describe('fxPreviewPoints — the chart draws only the pending rows written its way', () => {
    it('skips a reversed row: drawing it would mean dividing, it shows after the save', () => {
        const points = fxPreviewPoints(
            [
                row('2026-03-04', {rate: 1.1, direction: fxDirectionLabel('EUR', 'USD')}, 'appended'),
                row('2026-03-02', {rate: 0.85, direction: fxDirectionLabel('USD', 'EUR')}),
                row('2026-03-03', {rate: 1.08, direction: fxDirectionLabel('EUR', 'USD')}),
                row('2026-03-05', {rate: 0, direction: fxDirectionLabel('EUR', 'USD')}),
                row('2026-03-06', {rate: 1.2, direction: fxDirectionLabel('EUR', 'USD')}, 'original'),
            ],
            'EUR',
            'USD',
        );

        expect(points).toEqual([
            {date: '2026-03-03', value: 1.08},
            {date: '2026-03-04', value: 1.1},
        ]);
    });
});

describe('exportedFxPairs — the pairs a file of the export names', () => {
    it('the export’s text (`;`, CRLF) names its one pair once', () => {
        const csv = 'date;base;quote;rate;source;fetched_at\r\n2024-06-10;EUR;USD;1.0823;ECB;x\r\n2024-06-12;EUR;USD;1.0845;MANUAL;x\r\n';

        expect(exportedFxPairs(csv)).toEqual(['EUR>USD']);
    });

    it('saved again by a spreadsheet (BOM, commas, quotes, lower case) it reads the same', () => {
        expect(exportedFxPairs('\uFEFF"Date","Base","Quote","Rate"\n"2024-06-10","eur","usd","1.0823"\n')).toEqual(['EUR>USD']);
    });

    it('every pair of the lines is named, and a line without one is named too', () => {
        expect(exportedFxPairs('date;base;quote;rate\n2024-06-10;EUR;USD;1\n2024-06-11;USD;EUR;1\n2024-06-12;;;1')).toEqual(['EUR>USD', 'USD>EUR', '>']);
    });

    it('a header with no lines names no pair', () => {
        expect(exportedFxPairs('date;base;quote;rate\n')).toEqual([]);
    });

    it.each(['', 'date', 'date;EUR>USD\n2024-06-10;1', 'date;rate\n2024-06-10;1', 'date;base;rate\n2024-06-10;EUR;1'])('%j is not an export', (text) => {
        expect(exportedFxPairs(text)).toBeNull();
    });
});
