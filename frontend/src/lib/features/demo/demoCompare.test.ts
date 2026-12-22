/** The recorder's comparison (`scripts/demo/compare.mjs`): only the time of the computation may differ, and only where it is written. */
import {describe, expect, it} from 'vitest';
import {countValues, differences} from '../../../../scripts/demo/compare.mjs';

const PROFILE = 'POST /api/v1/assets/profile/query';
const ALLOCATION = 'POST /api/v1/portfolio/allocation';
const EARLIER = '2026-12-22T21:49:34.266403Z';
const LATER = '2026-12-22T21:50:09.896122Z';

describe('differences', () => {
    it('lets the profile say another time of the read', () => {
        expect(differences({as_of: EARLIER, items: []}, {as_of: LATER, items: []}, {route: PROFILE})).toEqual([]);
    });

    it.each([ALLOCATION, 'GET /api/v1/assets/profile/query', ''])('still reads as_of of %j, a day of the data', (route) => {
        expect(differences({as_of: '2026-12-22'}, {as_of: '2026-12-21'}, {route})).toEqual(['.as_of: "2026-12-22" ≠ "2026-12-21"']);
    });

    it('still reads the profile itself, an as_of inside it included', () => {
        const answer = (weight: string, day: string) => ({as_of: EARLIER, items: [{asset_id: 1, as_of: day, voices: {sector: weight}}]});
        expect(differences(answer('0.4', '2026-12-22'), answer('0.5', '2026-12-21'), {route: PROFILE})).toEqual(['.items.0.as_of: "2026-12-22" ≠ "2026-12-21"', '.items.0.voices.sector: "0.4" ≠ "0.5"']);
    });

    it('reports a time that is missing on one side', () => {
        expect(differences({items: []}, {as_of: LATER, items: []}, {route: PROFILE})).toHaveLength(1);
    });

    it('ignores computed_at everywhere, at any depth', () => {
        expect(differences({metadata: {computed_at: EARLIER}}, {metadata: {computed_at: LATER}}, {route: ALLOCATION})).toEqual([]);
    });

    it('names lists of different length and stops at the limit', () => {
        expect(differences({days: [1, 2]}, {days: [1]})).toEqual(['.days: 2 ≠ 1 entries']);
        expect(differences([1, 2, 3], [4, 5, 6], {limit: 2})).toEqual(['.0: 1 ≠ 4', '.1: 2 ≠ 5']);
    });
});

describe('countValues', () => {
    it('counts the leaves, a null included', () => {
        expect(countValues({a: 1, b: [null, 'x'], c: {}})).toBe(3);
    });
});
