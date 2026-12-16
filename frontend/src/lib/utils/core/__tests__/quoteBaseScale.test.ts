/**
 * quoteBaseScale.test.ts — the one reading of an asset's quote base, shared by the lot charts, the lots panel and the
 * asset save payload.
 */
import {describe, expect, it} from 'vitest';
import {quoteBaseScale} from '../quoteBaseScale';

describe('quoteBaseScale', () => {
    it.each([1, 2.5, 100])('keeps the finite number above zero %s', (value) => {
        expect(quoteBaseScale(value)).toBe(value);
    });

    it('reads a numeric string as its number', () => {
        expect(quoteBaseScale('100')).toBe(100);
    });

    it.each([null, undefined, '', 'abc', 0, -5, NaN, Infinity])('reads %s as 1', (value) => {
        expect(quoteBaseScale(value)).toBe(1);
    });
});
