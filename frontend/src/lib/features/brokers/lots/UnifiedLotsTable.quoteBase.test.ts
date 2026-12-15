// @vitest-environment jsdom
/**
 * UnifiedLotsTable: the «Opening price» column is written on the asset's quote scale, as the price chart's axis reads it.
 *
 * The lots analysis sends `opening_unit_price` per single unit (cost ÷ quantity) with the asset's `quote_base_quantity`: a
 * bond quoted per 100 nominal bought at 98.70 arrives as 0.987. The column (and its footer, the mean weighted by value)
 * wrote it as it arrived. The column is hidden by default: the test shows it as the user does, through the column menu.
 *
 * Fixtures are parsed by the generated client's schema. Rows and footer are read by their test ids; no translated text.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import type {z} from 'zod';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {schemas} from '$lib/api';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import UnifiedLotsTable from './UnifiedLotsTable.svelte';

type LotSummary = z.infer<typeof schemas.LotSummarySchema>;

const CURRENCY = 'EUR';

/** An open lot worth 100, bought at `openingUnitPrice` a unit. */
function lot(id: number, openingUnitPrice: string): LotSummary {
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
    });
}

const price = (amount: number) => formatCurrencyAmountPlain(amount, CURRENCY, {sensitivity: 'public'});
const footerText = (columnId: string) => (screen.getByTestId(`dt-footer-${columnId}`).textContent ?? '').trim();

async function mountWithOpeningPrice(openingUnitPrice: string, quoteBaseQuantity: number) {
    render(UnifiedLotsTable, {lots: [lot(1, openingUnitPrice)], currency: CURRENCY, brokers: [], quoteBaseQuantity});
    await fireEvent.click(screen.getByTestId('column-visibility-toggle'));
    await fireEvent.click(await screen.findByTestId('column-visibility-item-opening-price'));
    await waitFor(() => expect(screen.getByTestId('dt-footer-opening-price')).toBeInTheDocument());
}

const rowText = () => (document.querySelector('tbody tr[data-row-id="1"]')?.textContent ?? '').replace(/\s+/g, ' ');

beforeAll(async () => {
    await setupI18n('en');
});
afterEach(() => cleanup());

describe('a bond quoted per 100', () => {
    it('writes the opening price of a lot per 100', async () => {
        await mountWithOpeningPrice('0.987', 100);
        expect(rowText()).toContain(price(98.7));
    });

    it('writes the footer mean per 100', async () => {
        await mountWithOpeningPrice('0.987', 100);
        expect(footerText('opening-price')).toBe(price(98.7));
    });
});

describe('an asset quoted per unit', () => {
    it('writes the opening price as it arrives', async () => {
        await mountWithOpeningPrice('1.25', 1);
        expect(rowText()).toContain(price(1.25));
        expect(footerText('opening-price')).toBe(price(1.25));
    });
});
