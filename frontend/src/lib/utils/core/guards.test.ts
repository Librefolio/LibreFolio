import {describe, expect, it} from 'vitest';
import {asRecord, isFiniteNumber, isRecord, recordOrEmpty} from './guards';

describe('isFiniteNumber', () => {
    it('takes a number that is finite, and nothing else', () => {
        for (const value of [0, -2.5, 1e300]) expect(isFiniteNumber(value), String(value)).toBe(true);
        for (const other of [Number.NaN, Number.POSITIVE_INFINITY, '1', null, undefined, [1]]) expect(isFiniteNumber(other), String(other)).toBe(false);
    });
});

describe('recordOrEmpty', () => {
    it('gives the record itself, an empty one for anything else', () => {
        const value = {a: 1};
        expect(recordOrEmpty(value)).toBe(value);
        for (const other of [null, undefined, 1, 'a', [value]]) expect(recordOrEmpty(other), JSON.stringify(other)).toEqual({});
    });
});

describe('isRecord and asRecord', () => {
    it('take an object with keys, and nothing else', () => {
        const value = {a: 1};
        expect(isRecord(value)).toBe(true);
        expect(asRecord(value)).toBe(value);
        for (const other of [null, undefined, 0, 1, '', 'a', true, false, [], [value]]) {
            expect(isRecord(other), JSON.stringify(other)).toBe(false);
            expect(asRecord(other), JSON.stringify(other)).toBeNull();
        }
    });
});
