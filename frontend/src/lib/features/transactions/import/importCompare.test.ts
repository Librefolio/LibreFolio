// @vitest-environment node
import {describe, it, expect} from 'vitest';
import type {TransactionCreateItem} from '$lib/types';
import type {TXReadItem} from '$lib/features/transactions/types';
import {compareTypeCellHtml, cmpSourceFromTx, cmpSourceFromExisting, compareAmountCell} from './importCompare';
import {formatExactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';

const tx = (t: Record<string, unknown>): TransactionCreateItem => t as unknown as TransactionCreateItem;
const existing = (t: Record<string, unknown>): TXReadItem => t as unknown as TXReadItem;

describe('compareTypeCellHtml', () => {
    it('derives the icon slug from the type (lowercased, underscores to dashes)', () => {
        const html = compareTypeCellHtml('CASH_IN', 'Contante');
        expect(html).toContain('/icons/transactions/cash-in.png');
    });

    it('renders the label the caller passed, HTML-escaped', () => {
        // The label is the caller's already-translated value, not something this fn invents.
        expect(compareTypeCellHtml('BUY', 'Acquisto')).toContain('<span>Acquisto</span>');
        expect(compareTypeCellHtml('BUY', '<b>x</b>')).toContain('<span>&lt;b&gt;x&lt;/b&gt;</span>');
    });
});

describe('cmpSourceFromTx', () => {
    it('unwraps an array-wrapped cash leg and asset id', () => {
        const s = cmpSourceFromTx(tx({date: '2024-05-01', type: 'BUY', cash: [{code: 'EUR', amount: '12.5'}], asset_id: [7], description: 'x'}));
        expect(s).toEqual({date: '2024-05-01', type: 'BUY', cashAmount: '12.5', cashCode: 'EUR', brokerId: null, assetId: 7, description: 'x'});
    });

    it('reads a plain object cash leg', () => {
        const s = cmpSourceFromTx(tx({type: 'SELL', cash: {code: 'USD', amount: -3}}));
        expect(s.cashAmount).toBe('-3');
        expect(s.cashCode).toBe('USD');
    });

    it('uses the fallback broker only when the row has none of its own', () => {
        expect(cmpSourceFromTx(tx({}), 9).brokerId).toBe(9);
        expect(cmpSourceFromTx(tx({broker_id: 3}), 9).brokerId).toBe(3);
    });

    it('nulls out an absent cash leg, a non-numeric asset id, and coerces missing fields', () => {
        const s = cmpSourceFromTx(tx({asset_id: 'not-a-number'}));
        expect(s.cashAmount).toBeNull();
        expect(s.cashCode).toBeNull();
        expect(s.assetId).toBeNull();
        expect(s.date).toBe('');
        expect(s.type).toBe('');
        expect(s.description).toBe('');
    });
});

describe('cmpSourceFromExisting', () => {
    it('collapses a stored transaction into the same neutral shape', () => {
        const s = cmpSourceFromExisting(existing({date: '2024-04-04', type: 'DIVIDEND', cash: {code: 'EUR', amount: '4.2'}, broker_id: 2, asset_id: 55, description: 'coupon'}));
        expect(s).toEqual({date: '2024-04-04', type: 'DIVIDEND', cashAmount: '4.2', cashCode: 'EUR', brokerId: 2, assetId: 55, description: 'coupon'});
    });

    it('nulls the amount when the stored row carries no cash', () => {
        const s = cmpSourceFromExisting(existing({date: '2024-04-04', type: 'ADJUSTMENT', cash: null, asset_id: 55}));
        expect(s.cashAmount).toBeNull();
        expect(s.cashCode).toBeNull();
        expect(s.brokerId).toBeNull();
    });

    it('blanks the date and type and nulls a non-numeric asset id on a sparse stored row', () => {
        // A stored row with empty date/type and no asset (e.g. a bare cash movement) must
        // still map cleanly rather than stringifying undefined.
        const s = cmpSourceFromExisting(existing({cash: {code: 'USD', amount: '1'}}));
        expect(s.date).toBe('');
        expect(s.type).toBe('');
        expect(s.assetId).toBeNull();
    });
});

describe('compareAmountCell — a detail surface: every digit, compared as the text', () => {
    it('shows the amount whole (the table shows it compact, this is where the rest is read)', () => {
        const cell = compareAmountCell({cashAmount: '-0.026009961', cashCode: 'USD'});
        expect(cell.display).toBe(formatExactCurrencyAmountHtml('-0.026009961', 'USD', {showSign: true}));
        expect(cell.html).toBe(true);
    });

    it('two spellings of one amount compare equal, two amounts that differ past the second decimal do not', () => {
        const cmp = (amount: string) => compareAmountCell({cashAmount: amount, cashCode: 'EUR'}).cmp;
        expect(cmp('100.5')).toBe(cmp('100.500000'));
        expect(cmp('-0.026')).not.toBe(cmp('-0.03'));
    });

    it('a row with no cash is a dash that compares as nothing', () => {
        expect(compareAmountCell({cashAmount: null, cashCode: null})).toEqual({display: '—', cmp: ''});
    });
});
