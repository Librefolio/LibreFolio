/**
 * eventValue — the value proposed for «Crea evento» (PF-E1, PF-D49), and the check that stops it inside the Bulk.
 * The numbers are invented; the arithmetic is exact on the decimal text.
 */
import {describe, expect, it} from 'vitest';
import {bulkTouchesPosition, proposedEventValue, type EventValueInput} from './eventValue';

const BASE: EventValueInput = {type: 'INTEREST', income: '12.50', incomeCurrency: 'EUR', assetCurrency: 'EUR', heldQuantity: '2000', quoteBaseQuantity: 100};
const propose = (patch: Partial<EventValueInput> = {}) => proposedEventValue({...BASE, ...patch});

describe('proposedEventValue — income ÷ held quantity × quote base', () => {
    it('a bond: 12.50 on 2 000 of nominal, quote for 100 → 0.625', () => {
        expect(propose()).toBe('0.625');
    });

    it('a share: 5.00 on 20 shares, base 1 → 0.25', () => {
        expect(propose({type: 'DIVIDEND', income: '5.00', heldQuantity: '20', quoteBaseQuantity: 1})).toBe('0.25');
    });

    it('the income is read without its sign', () => {
        expect(propose({income: '-12.50'})).toBe(propose());
        expect(propose({income: '+12.50'})).toBe(propose());
    });

    it('rounds once, half-even, at six decimals', () => {
        expect(propose({income: '1', heldQuantity: '3', quoteBaseQuantity: 1})).toBe('0.333333');
        expect(propose({income: '2', heldQuantity: '3', quoteBaseQuantity: 1})).toBe('0.666667');
        // 0.0000005 is a tie: half-even keeps the even digit (0.000000 → nothing), 0.0000015 goes to 0.000002.
        expect(propose({income: '1', heldQuantity: '2000000', quoteBaseQuantity: 1})).toBe('');
        expect(propose({income: '3', heldQuantity: '2000000', quoteBaseQuantity: 1})).toBe('0.000002');
    });

    it('keeps every digit of a long quantity and a long income, with no float', () => {
        expect(propose({income: '0.000000123456789', heldQuantity: '0.000000001', quoteBaseQuantity: 1})).toBe('123.456789');
        expect(propose({income: '123456789012.34', heldQuantity: '1', quoteBaseQuantity: 1})).toBe('123456789012.34');
    });

    it.each([
        ['another type', {type: 'ADJUSTMENT'}],
        ['no type', {type: null}],
        ['an income in another currency', {incomeCurrency: 'USD'}],
        ['no income currency', {incomeCurrency: null}],
        ['no asset currency', {assetCurrency: undefined}],
        ['a blank income', {income: ''}],
        ['a zero income', {income: '0'}],
        ['no income', {income: undefined}],
        ['no quantity', {heldQuantity: null}],
        ['a zero quantity', {heldQuantity: '0'}],
        ['a negative quantity', {heldQuantity: '-5'}],
        ['a quantity that is not a number', {heldQuantity: 'abc'}],
        ['no base', {quoteBaseQuantity: null}],
        ['a base below one', {quoteBaseQuantity: 0}],
    ] as Array<[string, Partial<EventValueInput>]>)('stays empty for %s', (_name, patch) => {
        expect(propose(patch)).toBe('');
    });
});

describe('bulkTouchesPosition — a draft of the Bulk that may change the quantity held', () => {
    const SAVED: Record<number, {broker_id: number; asset_id: number; quantity: string}> = {
        1: {broker_id: 7, asset_id: 42, quantity: '10'},
        2: {broker_id: 7, asset_id: 99, quantity: '5'},
        3: {broker_id: 7, asset_id: 42, quantity: '0'},
    };
    const saved = (id: number) => SAVED[id];
    const touches = (context: Parameters<typeof bulkTouchesPosition>[0]) => bulkTouchesPosition(context, 7, 42, saved);

    it('is false outside the Bulk and for an empty context', () => {
        expect(touches(null)).toBe(false);
        expect(touches(undefined)).toBe(false);
        expect(touches({creates: [], updates: [], deletes: []})).toBe(false);
    });

    it('a new row of the same broker and asset with a quantity touches', () => {
        expect(touches({creates: [{broker_id: 7, asset_id: 42, quantity: '3'}], updates: [], deletes: []})).toBe(true);
    });

    it('a new row of another asset, another broker, or with no quantity does not', () => {
        expect(
            touches({
                creates: [
                    {broker_id: 7, asset_id: 99, quantity: '3'},
                    {broker_id: 8, asset_id: 42, quantity: '3'},
                    {broker_id: 7, asset_id: 42, quantity: '0'},
                    {broker_id: 7, asset_id: 42},
                ],
                updates: [],
                deletes: [],
            }),
        ).toBe(false);
    });

    it('a changed row of the position that changes its quantity, date, type, broker or asset touches; a changed note does not', () => {
        for (const diff of [{quantity: '4'}, {date: '2026-01-01'}, {type: 'SELL'}, {asset_id: 99}, {broker_id: 8}]) {
            expect(touches({creates: [], updates: [{id: 1, ...diff}], deletes: []}), JSON.stringify(diff)).toBe(true);
        }
        expect(touches({creates: [], updates: [{id: 1, description: 'x'}], deletes: []})).toBe(false);
    });

    it('a row moved into the position touches', () => {
        expect(touches({creates: [], updates: [{id: 2, asset_id: 42, quantity: '5'}], deletes: []})).toBe(true);
    });

    it('a changed row of another position does not', () => {
        expect(touches({creates: [], updates: [{id: 2, quantity: '4'}], deletes: []})).toBe(false);
    });

    it('a deleted row of the position with a quantity touches; one with none, or of another position, does not', () => {
        expect(touches({creates: [], updates: [], deletes: [1]})).toBe(true);
        expect(touches({creates: [], updates: [], deletes: [3, 2]})).toBe(false);
    });

    it('a row it cannot place counts as touching: an empty field is never wrong', () => {
        expect(touches({creates: [], updates: [{id: 404, quantity: '1'}], deletes: []})).toBe(true);
        expect(touches({creates: [], updates: [], deletes: [404]})).toBe(true);
    });
});
