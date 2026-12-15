// @vitest-environment jsdom
/**
 * LotCustodyModal: the unit prices are written on the asset's quote scale, as the price chart's axis reads them.
 *
 * The lots analysis sends unit prices per single unit (cost ÷ quantity) with the asset's `quote_base_quantity`: a bond quoted
 * per 100 nominal bought at 98.70 arrives as 0.987. The modal's summary «Opening price» and the opening and closing prices of
 * its history wrote it as it arrived, 0.987, beside charts that read 98.70. Totals (cost, proceeds, P&L) are not prices per
 * unit and stay as they are.
 *
 * Fixtures are parsed by the generated client's schemas, as the app receives them. The expected figures are two-decimal
 * amounts that are unambiguous on both scales (0.987 ↔ 98.70, 1.25 ↔ 125.00), through the formatter the modal calls.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {schemas} from '$lib/api';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import LotCustodyModal from './LotCustodyModal.svelte';

const BROKER = {id: 61, name: 'Broker Alfa'} satisfies BrokerLike;
const CURRENCY = 'EUR';
const LOT_ID = 7_510;

/** A price as the modal writes it: a public figure with two decimals for these prices. */
const price = (amount: number) => formatCurrencyAmountPlain(amount, CURRENCY, {sensitivity: 'public'});

/** A closed lot: bought at `bought` a unit, sold at 1.25 a unit. */
function mount(quoteBaseQuantity: number, {bought = '0.987', withHistory = true}: {bought?: string; withHistory?: boolean} = {}): void {
    const lot = schemas.LotSummarySchema.parse({
        lot_id: LOT_ID,
        opening_transaction_id: LOT_ID,
        asset_id: 9_031,
        direction: 'LONG',
        opening_broker_id: BROKER.id,
        opening_date: '2025-02-03',
        closing_date: '2025-09-15',
        opening_unit_price: bought,
        original_quantity: '10',
        original_cost: '9.87',
        open_quantity: '0',
        realized_quantity: '10',
        realized_pnl: '2.63',
        cumulative_proceeds: '12.5',
        states: ['LONG', 'CLOSED'],
        current_custody: [],
    });
    const history = withHistory
        ? [
              schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, broker_id: BROKER.id, quantity: '10', unit_price: bought, opening_value: '9.87'}),
              schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, date: '2025-09-15', kind: 'SELL', transaction_id: 7_530, broker_id: BROKER.id, quantity: '10', unit_price: '1.25', open_unit_price: bought, close_unit_price: '1.25', proceeds: '12.5', realized_pnl: '2.63'}),
          ]
        : [];
    render(LotCustodyModal, {open: true, lot, history, brokers: [BROKER], currency: CURRENCY, quoteBaseQuantity, onClose: vi.fn()});
}

const textOf = (testId: string) => (within(screen.getByTestId('lot-custody-modal')).getByTestId(testId).textContent ?? '').replace(/\s+/g, ' ');

beforeAll(async () => {
    await setupI18n('en');
});
afterEach(() => cleanup());

describe('a bond quoted per 100', () => {
    it('writes the summary opening price per 100', () => {
        mount(100, {withHistory: false});
        expect(textOf('lot-custody-modal-opening-price')).toContain(price(98.7));
    });

    it('writes the history opening and closing prices per 100', () => {
        mount(100);
        expect(textOf('lot-custody-modal-history-details-0')).toContain(price(98.7));
        expect(textOf('lot-custody-modal-history-details-1')).toContain(price(125));
    });
});

describe('an asset quoted per unit', () => {
    it('writes every price as it arrives', () => {
        mount(1, {bought: '98.7'});
        expect(textOf('lot-custody-modal-opening-price')).toContain(price(98.7));
        expect(textOf('lot-custody-modal-history-details-0')).toContain(price(98.7));
        expect(textOf('lot-custody-modal-history-details-1')).toContain(price(1.25));
    });
});
