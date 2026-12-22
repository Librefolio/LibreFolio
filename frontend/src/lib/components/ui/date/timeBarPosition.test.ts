/**
 * timeBarPosition — the arithmetic of the time bar: where the head is, how a key or a frame moves it, where a date and a tick
 * sit. Pure: no DOM, no clock.
 */
import {describe, expect, it} from 'vitest';
import {clampPosition, playPosition, positionOfDate, stepPosition, timeTicks, TIME_BAR_PLAY_MS, timeMonthLabel} from './timeBarPosition';

/** Every Friday from 03/01/2025 to 25/12/2026, then a last day: a two-year period as the plan cuts it. */
function weeklyDates(weeks: number): string[] {
    const dates: string[] = [];
    const day = new Date(Date.UTC(2025, 0, 3));
    for (let i = 0; i < weeks; i++) {
        dates.push(day.toISOString().slice(0, 10));
        day.setUTCDate(day.getUTCDate() + 7);
    }
    return dates;
}

describe('clampPosition', () => {
    it('keeps a position inside the list, and reads a missing one as the last', () => {
        expect(clampPosition(2.5, 10)).toBe(2.5);
        expect(clampPosition(-3, 10)).toBe(0);
        expect(clampPosition(12, 10)).toBe(9);
        expect(clampPosition(Number.NaN, 10)).toBe(9);
        expect(clampPosition(undefined, 10)).toBe(9);
        expect(clampPosition(undefined, 0)).toBe(0);
    });

    it('snaps to the exact last instant when a slider answers a hair short of it', () => {
        expect(clampPosition(8.9999999, 10)).toBe(9);
    });
});

describe('stepPosition', () => {
    it('moves one instant, from an instant or from between two', () => {
        expect(stepPosition(3, 1, 10)).toBe(4);
        expect(stepPosition(3, -1, 10)).toBe(2);
        expect(stepPosition(3.4, 1, 10)).toBe(4);
        expect(stepPosition(3.4, -1, 10)).toBe(3);
    });

    it('stops at the two ends', () => {
        expect(stepPosition(9, 1, 10)).toBe(9);
        expect(stepPosition(0, -1, 10)).toBe(0);
    });
});

describe('playPosition', () => {
    it('crosses the whole list in the play duration, and never passes the end', () => {
        expect(TIME_BAR_PLAY_MS).toBe(16_000);
        expect(playPosition(0, TIME_BAR_PLAY_MS / 2, 101, TIME_BAR_PLAY_MS)).toBeCloseTo(50, 10);
        expect(playPosition(0, TIME_BAR_PLAY_MS, 101, TIME_BAR_PLAY_MS)).toBe(100);
        expect(playPosition(99, TIME_BAR_PLAY_MS, 101, TIME_BAR_PLAY_MS)).toBe(100);
    });
});

describe('positionOfDate', () => {
    const dates = ['2026-01-02', '2026-01-09', '2026-01-23'];

    it('is the index of an instant, and a fraction between two', () => {
        expect(positionOfDate(dates, '2026-01-09')).toBe(1);
        expect(positionOfDate(dates, '2026-01-16')).toBeCloseTo(1.5, 10);
    });

    it('is null outside the list: no mark is drawn off the bar', () => {
        expect(positionOfDate(dates, '2025-12-31')).toBeNull();
        expect(positionOfDate(dates, '2026-02-01')).toBeNull();
        expect(positionOfDate([], '2026-01-09')).toBeNull();
    });
});

describe('timeTicks', () => {
    it('marks the quarters on a two-year list, and keeps every six months for a narrow bar', () => {
        const dates = weeklyDates(104);
        const ticks = timeTicks(dates);
        const months = ticks.map((tick) => Number(tick.date.slice(5, 7)));

        expect(months.every((month) => [1, 4, 7, 10].includes(month))).toBe(true);
        expect(ticks.length).toBeGreaterThanOrEqual(6);
        expect(ticks.length).toBeLessThanOrEqual(10);
        const narrow = ticks.filter((tick) => tick.narrow);
        expect(narrow.length).toBeGreaterThan(0);
        expect(narrow.every((tick) => ['01', '07'].includes(tick.date.slice(5, 7)))).toBe(true);
    });

    it('puts each tick on the first instant of its month, away from the two ends', () => {
        const dates = weeklyDates(104);
        for (const tick of timeTicks(dates)) {
            expect(tick.date).toBe(dates[tick.index]);
            expect(dates[tick.index - 1].slice(0, 7)).not.toBe(tick.date.slice(0, 7));
            expect(tick.index).toBeGreaterThan(1);
            expect(tick.index).toBeLessThan(dates.length - 2);
        }
    });

    it('thins a long list: ten years do not get forty ticks', () => {
        const ticks = timeTicks(weeklyDates(520));
        expect(ticks.length).toBeLessThanOrEqual(10);
        expect(ticks.filter((tick) => tick.narrow).length).toBeLessThanOrEqual(5);
        expect(ticks.length).toBeGreaterThan(2);
    });

    it('has nothing to say about a list too short for a tick', () => {
        expect(timeTicks(['2026-01-02', '2026-01-09'])).toEqual([]);
        expect(timeTicks([])).toEqual([]);
    });
});

describe('timeMonthLabel', () => {
    it('writes a day as its month and year, in the locale handed over', () => {
        expect(timeMonthLabel('2026-03-31', 'en-GB')).toBe('Mar 26');
    });

    it('leaves what is not a date as it came', () => {
        expect(timeMonthLabel('soon', 'en-GB')).toBe('soon');
    });
});
