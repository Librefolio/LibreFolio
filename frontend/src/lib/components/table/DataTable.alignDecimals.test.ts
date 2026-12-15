// @vitest-environment jsdom
/**
 * DF-8h-4b (the developer's decision, 15/12/2026): on the visible page of a table, the numbers of a quantity column whose
 * integer part is not 0 line up — each shows as many decimals as the longest of them, 2 at most — and the count is made
 * again when the page, the filter or the order changes. A column asks for it with `alignDecimals` (the decimal text of a
 * row); `DataTable` counts once per column on the rows of the page and hands the count to `cell(row, ctx)` as
 * `ctx.fractionDigits`. A column without `alignDecimals` gets no context.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {alignedMinFraction, formatCompactDecimal} from '$lib/utils/core/formatFixed';
import {PRIVACY_PLACEHOLDER, shouldMaskAmount} from '$lib/utils/privacy/maskable';
import {flushSync, tick} from 'svelte';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';

interface Row {
    id: string;
    qty: string;
}

/** The context `DataTable` hands to a cell; read loosely, so the test compiles before the cure adds it. */
type LooseCell = (row: Row, ctx?: {fractionDigits?: number}) => string;

const qtyCell: LooseCell = (row, ctx) => formatCompactDecimal(row.qty, {minFraction: alignedMinFraction(row.qty, ctx?.fractionDigits ?? 0), locale: 'en-US'});

const QTY = {
    id: 'qty',
    header: 'Quantity',
    type: 'number',
    cell: qtyCell,
    getValue: (row: Row) => Number(row.qty),
    alignDecimals: (row: Row) => row.qty,
} as unknown as ColumnDef<Row>;

const seen: Array<{fractionDigits?: number} | undefined> = [];
const PLAIN = {
    id: 'plain',
    header: 'Plain',
    type: 'text',
    cell: ((row: Row, ctx?: {fractionDigits?: number}) => {
        seen.push(ctx);
        return row.id;
    }) as LooseCell,
    getValue: (row: Row) => row.id,
    filterable: true,
} as unknown as ColumnDef<Row>;

const rowsOf = (quantities: string[]): Row[] => quantities.map((qty, index) => ({id: `r${index + 1}`, qty}));

function shownQuantities(): string[] {
    return Array.from(document.querySelectorAll('td[data-column-id="qty"]')).map((cell) => (cell.textContent ?? '').trim());
}

function draw(quantities: string[], extra: Record<string, unknown> = {}): void {
    render(DataTable, {props: {data: rowsOf(quantities), columns: [QTY, PLAIN] as ColumnDef<unknown>[], getRowId: (row: unknown) => (row as Row).id, storageKey: 'test-align-decimals', defaultPageSize: 10, ...extra}});
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    seen.length = 0;
    setPrivacyEnabled(false);
});

describe('DataTable — the decimals of a quantity column line up on the visible page (DF-8h-4b)', () => {
    it('the four examples of the decision', () => {
        draw(['10', '25', '7']);
        expect(shownQuantities()).toEqual(['10', '25', '7']);
        cleanup();
        draw(['12.5', '10']);
        expect(shownQuantities()).toEqual(['12.5', '10.0']);
        cleanup();
        draw(['3.14159', '10']);
        expect(shownQuantities()).toEqual(['3.14', '10.00']);
        cleanup();
        draw(['12.5', '10', '0.00012']);
        expect(shownQuantities()).toEqual(['12.5', '10.0', '0.00012']);
    });

    it('counts again on another page: the same column reads 10 on one page and 7.0 beside 12.5 on the next', async () => {
        draw([...Array.from({length: 10}, (_, i) => String(10 + i)), '12.5', '7']);
        expect(shownQuantities().slice(0, 2)).toEqual(['10', '11']);
        await fireEvent.click(screen.getByTestId('pagination-next'));
        expect(shownQuantities()).toEqual(['12.5', '7.0']);
    });

    it('counts again on another order: 12.5 brought onto the first page pads its neighbours', async () => {
        draw([...Array.from({length: 10}, (_, i) => String(i + 1)), '12.5']);
        expect(shownQuantities()).not.toContain('12.5');
        expect(shownQuantities()[0]).toBe('1');
        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        const shown = shownQuantities();
        expect(shown).toContain('12.5');
        expect(
            shown.filter((text) => text !== '12.5').every((text) => text.endsWith('.0')),
            shown.join(' · '),
        ).toBe(true);
    });

    it('counts again on another filter: 12.5 filtered out, 10 reads 10', () => {
        draw(['12.5', '10']);
        expect(shownQuantities()).toEqual(['12.5', '10.0']);
        cleanup();
        draw(['12.5', '10'], {initialFilters: {plain: {type: 'text', value: 'r2', matchMode: 'equals'}}});
        expect(shownQuantities()).toEqual(['10']);
    });

    it('a cell privacy masks is left out of the count, and the count follows the toggle', async () => {
        // r1 is masked under privacy, as a lot's quantity: it shows the placeholder and its column reads null.
        const MASKED = {
            ...QTY,
            cell: ((row: Row, ctx?: {fractionDigits?: number}) => (row.id === 'r1' && shouldMaskAmount('personal') ? PRIVACY_PLACEHOLDER : qtyCell(row, ctx))) as LooseCell,
            alignDecimals: (row: Row) => (row.id === 'r1' && shouldMaskAmount('personal') ? null : row.qty),
        } as unknown as ColumnDef<Row>;
        render(DataTable, {props: {data: rowsOf(['12.5', '10']), columns: [MASKED, PLAIN] as ColumnDef<unknown>[], getRowId: (row: unknown) => (row as Row).id, storageKey: 'test-align-decimals', defaultPageSize: 10}});
        expect(shownQuantities()).toEqual(['12.5', '10.0']);
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(shownQuantities()).toEqual([PRIVACY_PLACEHOLDER, '10']);
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(shownQuantities()).toEqual(['12.5', '10.0']);
    });

    it('a column without alignDecimals gets no context', () => {
        draw(['12.5', '10']);
        expect(seen.length).toBeGreaterThan(0);
        expect(seen.every((ctx) => ctx === undefined)).toBe(true);
    });
});
