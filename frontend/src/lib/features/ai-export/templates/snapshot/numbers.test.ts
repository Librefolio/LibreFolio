/**
 * How the prompt writes a number out of exponential notation, and the minor unit of a currency. These pin today's
 * output (K10): the expansion and the currency's digits each moved to one shared helper, and the prompt must not change.
 */
import {describe, expect, it} from 'vitest';
import {currencyMinorUnit, plainDecimal} from './numbers';

describe('plainDecimal', () => {
    it.each([
        [0, '0'],
        [-0, '0'],
        [1.5, '1.5'],
        [-2500, '-2500'],
        [1e-7, '0.0000001'],
        [1.5e-7, '0.00000015'],
        [-2e-10, '-0.0000000002'],
        [1e21, `1${'0'.repeat(21)}`],
        [-1.234e22, `-1234${'0'.repeat(19)}`],
        // Past the exponent a pasted text may carry (±100): a number is still written whole
        [1e-150, `0.${'0'.repeat(149)}1`],
        // The ends of the number type
        [5e-324, `0.${'0'.repeat(323)}5`],
        [1.7976931348623157e308, `17976931348623157${'0'.repeat(292)}`],
        [Number.NaN, 'NaN'],
        [Number.POSITIVE_INFINITY, 'Infinity'],
    ])('writes %s as %s', (value, written) => {
        expect(plainDecimal(value)).toBe(written);
    });
});

describe('currencyMinorUnit', () => {
    it('is the smallest amount of the currency, a hundredth for a code Intl does not take', () => {
        expect(currencyMinorUnit('EUR')).toBe(0.01);
        expect(currencyMinorUnit('JPY')).toBe(1);
        expect(currencyMinorUnit('KWD')).toBe(0.001);
        expect(currencyMinorUnit('not a code')).toBe(0.01);
    });
});
