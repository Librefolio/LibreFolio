import {describe, expect, it} from 'vitest';

import {changePct, rebasePoint} from '../changePct';

/**
 * The one «change from a base, in %» of the charts (K7a, N65). A start of 0 has no defined change — the
 * move is unknown, not 0 % — so the result is `null` and the caller draws no point (a gap, «—»).
 */
describe('changePct', () => {
    it('is (end − start) ÷ start, in percent', () => {
        expect(changePct(100, 110)).toBeCloseTo(10, 10);
        expect(changePct(200, 150)).toBeCloseTo(-25, 10);
        expect(changePct(100, 100)).toBe(0);
    });

    it('a fall to exactly zero is a known move: −100 %', () => {
        expect(changePct(100, 0)).toBe(-100);
    });

    it('divides by the signed start, not its magnitude: a start below zero reads the other way round from change_ratio', () => {
        // (−50 − −100) ÷ −100 = −50 %: the value rose from −100 to −50, and the sign of the base flips the figure.
        // The backend's `change_ratio` divides by |base| and would give +50 %. The charts' rule is (v − base) ÷ base.
        expect(changePct(-100, -50)).toBeCloseTo(-50, 10);
        expect(changePct(-100, -150)).toBeCloseTo(50, 10);
    });

    it('is null when the start is zero, whatever the end: the move is unknown, never 0 % and never the raw value', () => {
        expect(changePct(0, 5)).toBeNull();
        expect(changePct(0, 0)).toBeNull();
        expect(changePct(0, -5)).toBeNull();
    });
});

describe('rebasePoint', () => {
    it('re-reads the value against the base and keeps every other field', () => {
        expect(rebasePoint({date: '2026-03-02', value: 110, staleDays: 2}, 100)).toEqual({date: '2026-03-02', value: expect.closeTo(10, 10), staleDays: 2});
    });

    it('flags the point missing, with value 0, when the base is zero: the date stays, nothing is drawn', () => {
        expect(rebasePoint({date: '2026-03-02', value: 5, staleDays: 2}, 0)).toEqual({date: '2026-03-02', value: 0, staleDays: 2, missing: true});
    });

    it('does not write into the point it is given', () => {
        const point = {date: '2026-03-02', value: 5};
        rebasePoint(point, 0);
        expect(point).toEqual({date: '2026-03-02', value: 5});
    });
});
