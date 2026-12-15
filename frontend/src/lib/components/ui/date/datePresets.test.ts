/**
 * datePresets — where each quick period of DateRangePicker starts, and which one a range stands for.
 * The component's own test drives the same rules through the DOM; this one holds the calendar arithmetic.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {computeCustomStart, computeStartDate, matchPreset} from './datePresets';

beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2024, 5, 14, 12, 0, 0)); // Friday 14 June 2024, the user's own clock
});

afterEach(() => {
    vi.useRealTimers();
});

describe('computeStartDate', () => {
    it('goes back from today by calendar steps', () => {
        expect(computeStartDate('1W')).toBe('2024-06-07');
        expect(computeStartDate('1M')).toBe('2024-05-14');
        expect(computeStartDate('1Y')).toBe('2023-06-14');
        expect(computeStartDate('10Y')).toBe('2014-06-14');
    });

    it('keeps «MAX» as the sentinel the caller resolves', () => {
        expect(computeStartDate('MAX')).toBe('min');
    });

    it('gives a period just begun a minimum window: 14 days, 6 for the week', () => {
        vi.setSystemTime(new Date(2024, 0, 2, 12, 0, 0)); // Tuesday 2 January
        expect(computeStartDate('YTD')).toBe('2023-12-19');
        expect(computeStartDate('MTD')).toBe('2023-12-19');
        expect(computeStartDate('WTD')).toBe('2023-12-27');
    });
});

describe('computeCustomStart', () => {
    it('counts the amount in the chosen unit', () => {
        expect(computeCustomStart(10, 'days')).toBe('2024-06-04');
        expect(computeCustomStart(2, 'weeks')).toBe('2024-05-31');
        expect(computeCustomStart(3, 'months')).toBe('2024-03-14');
        expect(computeCustomStart(2, 'years')).toBe('2022-06-14');
    });
});

describe('matchPreset', () => {
    it('names the preset of a range ending today, one day of tolerance included', () => {
        expect(matchPreset('2024-05-14', '2024-06-14')).toBe('1M');
        expect(matchPreset('2024-05-15', '2024-06-14')).toBe('1M');
    });

    it('names «MAX» for the sentinel, and nothing for a range that does not end today', () => {
        expect(matchPreset('min', '')).toBe('MAX');
        expect(matchPreset('2024-05-13', '2024-06-13')).toBeNull();
        expect(matchPreset('', '2024-06-14')).toBeNull();
    });
});
