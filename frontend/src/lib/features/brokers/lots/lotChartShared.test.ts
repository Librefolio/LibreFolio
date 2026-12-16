/**
 * lotChartShared — pure unit tests (node env, no jsdom).
 *
 * These helpers are shared verbatim by the three lot charts. The ticks of their
 * value axes moved to `$lib/components/charts/valueAxisTicks`, tests included.
 *
 * `isUnknownOrNonZero` and `addOrNull` carry the B3b rule for lot amounts that can
 * be unknown (`null`: no FX rate to the target currency). An unknown amount is
 * shown as «—», never hidden as if it were 0, and a sum with an unknown part is
 * unknown.
 *
 * `withAlpha` moved to `$lib/theme/colorAlpha` (colour workstream R, R-4), and
 * its tests moved with it, unchanged: `src/lib/theme/colorAlpha.test.ts`.
 */
import {describe, expect, it, vi} from 'vitest';

// The interface locale is the UI language regionalised by `navigator.language` (M-18). Node's tag
// follows the host's ICU locale, so it is pinned to en-US — jsdom's own — before any import.
vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {addOrNull, clamp, formatLotNameDate, isUnknownOrNonZero, lotNameLabel, normalizeZero, resolveBrokerName, type LotTranslate} from './lotChartShared';

describe('normalizeZero', () => {
    it('collapses negative zero to a plain zero', () => {
        expect(Object.is(normalizeZero(-0), 0)).toBe(true);
        expect(Object.is(normalizeZero(-0), -0)).toBe(false);
    });

    it('passes every other value through untouched', () => {
        expect(normalizeZero(0)).toBe(0);
        expect(normalizeZero(3.14)).toBe(3.14);
        expect(normalizeZero(-5)).toBe(-5);
        expect(Number.isNaN(normalizeZero(Number.NaN))).toBe(true);
    });
});

describe('clamp', () => {
    it('returns the value when already inside the range', () => {
        expect(clamp(5, 0, 10)).toBe(5);
    });

    it('clamps to the bounds on either side', () => {
        expect(clamp(-3, 0, 10)).toBe(0);
        expect(clamp(42, 0, 10)).toBe(10);
    });

    it('honours the bounds at the exact edges', () => {
        expect(clamp(0, 0, 10)).toBe(0);
        expect(clamp(10, 0, 10)).toBe(10);
    });
});

describe('resolveBrokerName', () => {
    const brokers = [
        {id: 1, name: 'Fineco'},
        {id: 2, name: 'Degiro'},
        {id: 3}, // present by id, no name
    ];

    it('returns the matching broker name', () => {
        expect(resolveBrokerName(1, brokers)).toBe('Fineco');
        expect(resolveBrokerName(2, brokers)).toBe('Degiro');
    });

    it('uses the "missing" fallback for a null id', () => {
        expect(resolveBrokerName(null, brokers)).toBe('—');
        expect(resolveBrokerName(null, brokers, {missing: 'Combined'})).toBe('Combined');
    });

    it('uses the default #id fallback for an unknown or nameless broker', () => {
        expect(resolveBrokerName(99, brokers)).toBe('#99'); // not in list
        expect(resolveBrokerName(3, brokers)).toBe('#3'); // in list but no name
    });

    it('routes a custom unknown-fallback (the WAC chart shape)', () => {
        expect(resolveBrokerName(99, brokers, {unknown: (id) => `Broker ${id}`})).toBe('Broker 99');
    });
});

describe('isUnknownOrNonZero', () => {
    // Decides whether an amount row is shown. A row hidden because its amount is zero
    // must not also swallow an amount that is unknown: that would read as a zero.

    it('shows an unknown amount (null or undefined), which renders as «—»', () => {
        expect(isUnknownOrNonZero(null)).toBe(true);
        expect(isUnknownOrNonZero(undefined)).toBe(true);
    });

    it('shows any non-zero amount, positive or negative', () => {
        expect(isUnknownOrNonZero(12.5)).toBe(true);
        expect(isUnknownOrNonZero(-3)).toBe(true);
        expect(isUnknownOrNonZero(0.01)).toBe(true);
    });

    it('hides a known zero, negative zero included', () => {
        expect(isUnknownOrNonZero(0)).toBe(false);
        expect(isUnknownOrNonZero(-0)).toBe(false);
    });
});

describe('addOrNull', () => {
    it('adds two known amounts', () => {
        expect(addOrNull(2.5, 4)).toBe(6.5);
        expect(addOrNull(-10, 4)).toBe(-6);
    });

    it('treats zero as a known amount, not as a missing one', () => {
        expect(addOrNull(0, 5)).toBe(5);
        expect(addOrNull(5, 0)).toBe(5);
        expect(addOrNull(0, 0)).toBe(0);
        expect(addOrNull(5, -0)).toBe(5);
    });

    it('is unknown when either side is unknown', () => {
        // Control: the same amounts, both known, do add up.
        expect(addOrNull(5, 5)).toBe(10);

        expect(addOrNull(null, 5)).toBeNull();
        expect(addOrNull(5, null)).toBeNull();
        expect(addOrNull(null, null)).toBeNull();
    });

    it('does not let a known zero stand in for the unknown side', () => {
        expect(addOrNull(0, null)).toBeNull();
        expect(addOrNull(null, 0)).toBeNull();
    });
});

// The name a lot carries in the comparison chart (with a year) and in the Gantt (without). en-US is pinned above, so
// the day reads month first.
describe('formatLotNameDate', () => {
    it('writes day, month and the two-digit year', () => {
        expect(formatLotNameDate('2024-03-15')).toBe('03/15/24');
    });

    it('does not move a bare day across the date line', () => {
        expect(formatLotNameDate('2024-01-01')).toBe('01/01/24');
    });

    it('returns a value that is not a day as it came', () => {
        expect(formatLotNameDate('not-a-day')).toBe('not-a-day');
    });
});

describe('lotNameLabel', () => {
    const asked: Array<{key: string; date: string | number | undefined}> = [];
    const translate: LotTranslate = (key, options) => {
        asked.push({key, date: options?.values?.date});
        return key === 'brokers.lots.lotLabel' ? `L:${options?.values?.date}` : key === 'brokers.lots.shortLotLabel' ? `S:${options?.values?.date}` : key;
    };

    it('asks the lot key with the date and its year for a long lot', () => {
        expect(lotNameLabel('2024-03-15', 'LONG', translate)).toBe('L:03/15/24');
    });

    it('asks the short key for a short lot', () => {
        expect(lotNameLabel('2024-03-15', 'SHORT', translate)).toBe('S:03/15/24');
    });

    it('falls back to the English word when the key has no message, or an empty one', () => {
        expect(lotNameLabel('2024-03-15', 'LONG', (key) => key)).toBe('Lot 03/15/24');
        expect(lotNameLabel('2024-03-15', 'SHORT', (key) => key)).toBe('Short 03/15/24');
        expect(lotNameLabel('2024-03-15', 'LONG', () => '')).toBe('Lot 03/15/24');
    });
});
