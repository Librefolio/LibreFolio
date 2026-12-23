/**
 * The value of a position on the Assets step (F3b of project 67, D3): quantity × price ÷ quote base, exact on the decimal
 * text, through the transaction form's product. What the cell does with it is in `PositionsTable.test.ts`.
 */
import {describe, expect, it} from 'vitest';

import {positionValue} from './positionValue';

const price = (amount: string, quoteBaseQuantity = '1') => ({amount, quoteBaseQuantity});

describe('positionValue', () => {
    it('is the quantity × the price ÷ the quote base, exact where floats are not', () => {
        expect(positionValue('20', price('316.16'))).toBe('6323.2');
        expect(positionValue('3', price('0.1'))).toBe('0.3');
        expect(positionValue('5000', price('99.5', '100'))).toBe('4975');
        // A base that is not a whole number: both sides scaled by the same power of ten.
        expect(positionValue('3', price('2', '0.5'))).toBe('12');
        expect(positionValue('1.5', price('10', '2.5'))).toBe('6');
    });

    it('is zero for no units or a price of zero', () => {
        expect(positionValue('0', price('316.16'))).toBe('0');
        expect(positionValue('0', price('316.16', '0.5'))).toBe('0');
        expect(positionValue('20', price('0'))).toBe('0');
    });

    it('reads a figure as it is typed: separators, spaces, leading and trailing zeros', () => {
        expect(positionValue(' 6,5 ', price('10'))).toBe('65');
        expect(positionValue('007', price('1.50'))).toBe('10.5');
    });

    it('is null without a price or with a figure it cannot read', () => {
        expect(positionValue('20', null)).toBeNull();
        expect(positionValue('20', price(''))).toBeNull();
        expect(positionValue('', price('10'))).toBeNull();
        expect(positionValue('abc', price('10'))).toBeNull();
        expect(positionValue('-1', price('10'))).toBeNull();
        expect(positionValue('1', price('-10'))).toBeNull();
        expect(positionValue('1', price('10', '0'))).toBeNull();
        expect(positionValue('1', price('10', '-100'))).toBeNull();
    });
});
