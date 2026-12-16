import {describe, expect, it} from 'vitest';
import {importedWeightFraction, weightFraction, weightPercent, weightText, weightsComplete, weightsExceed, weightsShort, weightsTotal} from './distributionWeights';

describe('the weights of a distribution (F-2)', () => {
    it('a typed percentage is its share, to four decimals', () => {
        expect(weightFraction(72.15)).toBe(0.7215);
        expect(weightFraction(33.333333)).toBe(0.3333);
        expect(weightFraction(100)).toBe(1);
        expect(weightText(0.3333333)).toBe('0.3333');
        expect(weightText(1)).toBe('1.0000');
    });

    it('an imported percentage is its share as written, not rounded', () => {
        // The same division as before, unrounded: not the literal 0.33333333 in binary floating point
        expect(importedWeightFraction(33.333333)).toBe(33.333333 / 100);
    });

    it('a share is shown as its percentage, and percentages are added as they are', () => {
        expect(weightPercent(0.25)).toBe(25);
        expect(weightsTotal([60, 39.5, 0.5])).toBe(100);
        expect(weightsTotal([])).toBe(0);
    });

    it('a distribution is complete at 100 %, within half a hundredth, and exceeds it past that', () => {
        for (const total of [100, 99.996, 100.004]) expect(weightsComplete(total), String(total)).toBe(true);
        for (const total of [0, 99.99, 100.01]) expect(weightsComplete(total), String(total)).toBe(false);
        expect(weightsExceed(100.01)).toBe(true);
        expect(weightsExceed(100.004)).toBe(false);
        expect(weightsExceed(99)).toBe(false);
        expect(weightsShort(99.99)).toBe(true);
        expect(weightsShort(99.996)).toBe(false);
        expect(weightsShort(100.01)).toBe(false);
    });
});
