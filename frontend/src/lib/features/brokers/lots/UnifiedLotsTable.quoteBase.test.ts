// @vitest-environment jsdom
/**
 * UnifiedLotsTable: the «Opening price» column is written on the asset's quote scale, as the price chart's axis reads it;
 * and every number of the table reads in DF-8's compact form.
 *
 * The lots analysis sends `opening_unit_price` per single unit (cost ÷ quantity) with the asset's `quote_base_quantity`: a
 * bond quoted per 100 nominal bought at 98.70 arrives as 0.987. The column (and its footer, the mean weighted by value)
 * wrote it as it arrived. The column is hidden by default: the test shows it as the user does, through the column menu.
 *
 * DF-8 (the developer, 15/12/2026; DF-8h-1/4/4b/5): a table cell is compact — `max(2, the decimals that give 2
 * significant digits)`, half-up on the decimal text, trailing zeros trimmed to 0 for a quantity and to 2 for a price or an
 * amount — and when the compact form drops digits, the number's span carries the whole value in `data-copy-text`, what
 * «Copy cell» and «Copy row» copy, unless privacy masks the number. A unit price is public, so its copy text stays under
 * privacy; a quantity (D5′) and an amount are personal, so theirs goes. The two quantity columns line up their decimals on
 * the visible page (`alignDecimals`, DF-8h-4b): numbers of 1 or more share the most compact fraction digits among them;
 * one under 1 keeps its own compact form.
 *
 * Fixtures are parsed by the generated client's schema. Cells are read by their row and column ids, the footer by its test
 * id; a cell's text is read with whitespace runs collapsed, as the screen and «Copy» read it (the HTML amount leaves two
 * spaces before a currency without a flag). No translated text.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it} from 'vitest';
import type {z} from 'zod';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {schemas} from '$lib/api';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {formatCompactCurrencyAmountPlain, formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import UnifiedLotsTable from './UnifiedLotsTable.svelte';

type LotSummary = z.infer<typeof schemas.LotSummarySchema>;

const CURRENCY = 'EUR';

/** An open lot worth 100, bought at `openingUnitPrice` a unit; `overrides` replace any field. */
function lot(id: number, openingUnitPrice: string, overrides: Record<string, unknown> = {}): LotSummary {
    return schemas.LotSummarySchema.parse({
        lot_id: id,
        opening_transaction_id: id,
        opening_kind: 'BUY',
        asset_id: 6,
        direction: 'LONG',
        opening_broker_id: 1,
        opening_date: '2024-01-10',
        opening_unit_price: openingUnitPrice,
        original_quantity: '100',
        original_cost: '100',
        open_quantity: '100',
        realized_quantity: '0',
        states: ['OPEN'],
        current_custody: [],
        open_value: '100',
        total_pnl: '0',
        total_return: '0',
        ...overrides,
    });
}

/** A price per unit as its cell writes it: compact, public (DF-8h-1). */
const price = (text: string) => formatCompactCurrencyAmountPlain(text, CURRENCY, {sensitivity: 'public'});
const collapsed = (text: string | null | undefined) => (text ?? '').replace(/\s+/g, ' ').trim();
const footerText = (columnId: string) => collapsed(screen.getByTestId(`dt-footer-${columnId}`).textContent);

/** The cell of lot `lotId` in column `columnId`. */
function cellOf(lotId: number, columnId: string): HTMLElement {
    const cell = document.querySelector<HTMLElement>(`tbody tr[data-row-id="${lotId}"] td[data-column-id="${columnId}"]`);
    expect(cell, `the cell of lot ${lotId} in ${columnId}`).not.toBeNull();
    return cell!;
}

/** The whole values a cell carries for «Copy», one per number span. */
const copyTexts = (cell: HTMLElement) => Array.from(cell.querySelectorAll('[data-copy-text]'), (node) => node.getAttribute('data-copy-text'));

async function showColumn(columnId: string) {
    await fireEvent.click(screen.getByTestId('column-visibility-toggle'));
    await fireEvent.click(await screen.findByTestId(`column-visibility-item-${columnId}`));
    await waitFor(() => expect(screen.getByTestId(`dt-footer-${columnId}`)).toBeInTheDocument());
}

async function mountWithOpeningPrice(openingUnitPrice: string, quoteBaseQuantity: number) {
    render(UnifiedLotsTable, {lots: [lot(1, openingUnitPrice)], currency: CURRENCY, brokers: [], quoteBaseQuantity});
    await showColumn('opening-price');
}

/** Mount the table on `lots`, priced per unit, and wait for their rows. */
async function mountLots(lots: LotSummary[]) {
    render(UnifiedLotsTable, {lots, currency: CURRENCY, brokers: [], quoteBaseQuantity: 1});
    await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]').length).toBe(lots.length));
}

beforeAll(async () => {
    await setupI18n('en');
});
beforeEach(() => setPrivacyEnabled(false));
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

describe('a bond quoted per 100', () => {
    it('writes the opening price of a lot per 100', async () => {
        await mountWithOpeningPrice('0.987', 100);
        expect(collapsed(cellOf(1, 'opening-price').textContent)).toBe(price('98.7'));
    });

    it('writes the footer mean per 100', async () => {
        await mountWithOpeningPrice('0.987', 100);
        expect(footerText('opening-price')).toBe(price('98.7'));
    });
});

describe('an asset quoted per unit', () => {
    it('writes the opening price as it arrives', async () => {
        await mountWithOpeningPrice('1.25', 1);
        expect(collapsed(cellOf(1, 'opening-price').textContent)).toBe(price('1.25'));
        expect(footerText('opening-price')).toBe(price('1.25'));
    });
});

describe('the unit price is compact, public, with its whole value to copy (DF-8h-1)', () => {
    it('0.0012345 a unit reads 0.0012 and copies 0.0012345, where it showed 4 significant digits', async () => {
        await mountWithOpeningPrice('0.0012345', 1);
        const cell = cellOf(1, 'opening-price');

        expect(collapsed(cell.textContent)).toBe(price('0.0012345'));
        expect(collapsed(cell.textContent)).toMatch(/(?<![\d.,])0\.0012(?![.,]?\d)/);
        expect(copyTexts(cell)).toEqual(['0.0012345']);
    });

    it('98.7 a unit reads 98.70 and carries no copy text: the compact form is the whole value', async () => {
        await mountWithOpeningPrice('98.7', 1);
        const cell = cellOf(1, 'opening-price');

        expect(collapsed(cell.textContent)).toBe(price('98.7'));
        expect(copyTexts(cell)).toEqual([]);
    });

    it('under privacy a unit price stays in the clear, its copy text too: a price is public', async () => {
        setPrivacyEnabled(true);
        await mountWithOpeningPrice('0.0012345', 1);
        const cell = cellOf(1, 'opening-price');

        expect(cell.textContent).not.toContain(PRIVACY_PLACEHOLDER);
        expect(copyTexts(cell)).toEqual(['0.0012345']);
    });
});

describe('the quantity columns: compact, aligned on the page, the whole value to copy (DF-8h-4, DF-8h-4b)', () => {
    it('open quantities 12.5 and 10 read 12.5 and 10.0: numbers of 1 or more share the column’s decimals', async () => {
        await mountLots([lot(1, '1', {original_quantity: '12.5', open_quantity: '12.5'}), lot(2, '1', {original_quantity: '10', open_quantity: '10'})]);

        expect(collapsed(cellOf(1, 'open-quantity').textContent)).toBe('12.5');
        expect(collapsed(cellOf(2, 'open-quantity').textContent)).toBe('10.0');
    });

    it('a quantity under 1 keeps its own compact form and does not widen the column', async () => {
        await mountLots([lot(1, '1', {original_quantity: '0.12345', open_quantity: '0.12345'}), lot(2, '1', {original_quantity: '10', open_quantity: '10'})]);

        expect(collapsed(cellOf(1, 'open-quantity').textContent)).toBe('0.12');
        expect(collapsed(cellOf(2, 'open-quantity').textContent), 'the 2 decimals of 0.12 do not count').toBe('10');
    });

    it('a long open quantity reads compact and copies whole, the original quantity too', async () => {
        await mountLots([lot(1, '1', {original_quantity: '0.12345678912', open_quantity: '0.12345678912'})]);
        await showColumn('original-quantity');

        for (const columnId of ['open-quantity', 'original-quantity']) {
            const cell = cellOf(1, columnId);
            expect(collapsed(cell.textContent), columnId).toBe('0.12');
            expect(copyTexts(cell), columnId).toEqual(['0.12345678912']);
        }
    });

    it('a partially closed lot reads open / original, each number with its own copy text', async () => {
        await mountLots([lot(1, '1', {original_quantity: '0.98765432198', open_quantity: '0.12345678912', realized_quantity: '0.86419753286', states: ['PARTIALLY_CLOSED']})]);
        const cell = cellOf(1, 'open-quantity');

        expect(collapsed(cell.textContent)).toBe('0.12 / 0.99');
        expect(copyTexts(cell)).toEqual(['0.12345678912', '0.98765432198']);
    });

    it('under privacy a quantity is masked and carries no copy text, which would give it away', async () => {
        setPrivacyEnabled(true);
        await mountLots([lot(1, '1', {original_quantity: '0.12345678912', open_quantity: '0.12345678912'})]);
        const cell = cellOf(1, 'open-quantity');

        expect(collapsed(cell.textContent)).toBe(PRIVACY_PLACEHOLDER);
        expect(copyTexts(cell)).toEqual([]);
        expect(cell.innerHTML).not.toContain('12345');
    });

    it('the footer’s open-quantity sum is compact with its whole value to copy', async () => {
        await mountLots([lot(1, '1', {original_quantity: '0.12345678912', open_quantity: '0.12345678912'})]);
        const footer = screen.getByTestId('dt-footer-open-quantity');

        expect(collapsed(footer.textContent)).toBe('0.12');
        expect(copyTexts(footer)).toEqual(['0.12345678912']);
    });
});

describe('the amount cells are compact, personal, with the whole value to copy (DF-8h-5)', () => {
    it('a normal amount reads as before: 1234.5 reads 1,234.50, no copy text', async () => {
        await mountLots([lot(1, '1', {open_value: '1234.5'})]);
        const cell = cellOf(1, 'current-value');

        expect(collapsed(cell.textContent)).toBe(formatCurrencyAmountPlain(1234.5, CURRENCY));
        expect(copyTexts(cell)).toEqual([]);
    });

    it('a small P&L of 0.0123456 reads +0.012 and copies +0.0123456, where it read +0.01', async () => {
        await mountLots([lot(1, '1', {total_pnl: '0.0123456'})]);
        const cell = cellOf(1, 'total-pnl');

        expect(collapsed(cell.textContent)).toBe(formatCompactCurrencyAmountPlain('0.0123456', CURRENCY, {showSign: true}));
        expect(collapsed(cell.textContent), 'control: not the old 2-decimal form').not.toBe(formatCurrencyAmountPlain(0.0123456, CURRENCY, {showSign: true}));
        expect(copyTexts(cell)).toEqual(['+0.0123456']);
    });

    it('under privacy an amount is masked and carries no copy text', async () => {
        setPrivacyEnabled(true);
        await mountLots([lot(1, '1', {total_pnl: '0.0123456'})]);
        const cell = cellOf(1, 'total-pnl');

        expect(cell.textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(copyTexts(cell)).toEqual([]);
        expect(cell.innerHTML).not.toContain('0123');
    });
});
