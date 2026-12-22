import {describe, expect, it} from 'vitest';
import {alignAt, coveredRange, dayOfAxisValue, indexHoldingDay, nearestPoint, valueAt, type LinePoint, type StepSpan} from '../stepSeries';
import {dailyFromSteps, stepsFromDaily} from './stepSeriesTestKit';

type Step = StepSpan & {nav: number | null};

const step = (date: string, through: string, nav: number | null): Step => ({date, through, nav});
const nav = (point: Step): number | null => point.nav;

/** Fri 23 – Sun 25 Oct held at 100, Mon 26 at 110, then a hole, then 28–30 at 120. */
const SERIES: Step[] = [step('2026-10-23', '2026-10-25', 100), step('2026-10-26', '2026-10-26', 110), step('2026-10-28', '2026-10-30', 120)];

describe('valueAt', () => {
    it('finds the step holding the day, edges included', () => {
        expect(valueAt(SERIES, '2026-10-23')?.nav).toBe(100);
        expect(valueAt(SERIES, '2026-10-24')?.nav).toBe(100);
        expect(valueAt(SERIES, '2026-10-25')?.nav).toBe(100);
        expect(valueAt(SERIES, '2026-10-26')?.nav).toBe(110);
        expect(valueAt(SERIES, '2026-10-30')?.nav).toBe(120);
    });

    it('is null before the first step, after the last and in a hole', () => {
        expect(valueAt(SERIES, '2026-10-22')).toBeNull();
        expect(valueAt(SERIES, '2026-10-27')).toBeNull();
        expect(valueAt(SERIES, '2026-10-31')).toBeNull();
    });

    it('is null for no steps and works for one', () => {
        expect(valueAt([], '2026-10-23')).toBeNull();
        expect(valueAt([step('2026-01-01', '2026-01-01', 1)], '2026-01-01')?.nav).toBe(1);
        expect(valueAt([step('2026-01-01', '2026-01-01', 1)], '2026-01-02')).toBeNull();
    });

    it('returns the very point, not a copy', () => {
        expect(valueAt(SERIES, '2026-10-26')).toBe(SERIES[1]);
    });

    it('reads a year before 1000 by its zero-padded text', () => {
        const typo = [step('0001-01-01', '0001-01-01', 5), step('0001-01-02', '2026-10-25', 7)];
        expect(valueAt(typo, '0024-03-01')?.nav).toBe(7);
        expect(valueAt(typo, '0001-01-01')?.nav).toBe(5);
    });

    it('agrees with the day-by-day series the steps stand for', () => {
        const days = [
            {date: '2026-01-01', nav: 1},
            {date: '2026-01-02', nav: 1},
            {date: '2026-01-03', nav: 2},
            {date: '2026-01-04', nav: 2},
            {date: '2026-01-05', nav: 1},
        ];
        const steps = stepsFromDaily(days);
        expect(steps).toHaveLength(3);
        for (const day of days) expect(valueAt(steps, day.date)?.nav).toBe(day.nav);
    });
});

describe('coveredRange', () => {
    it('spans the first date to the last through, holes included', () => {
        expect(coveredRange(SERIES)).toEqual({start: '2026-10-23', end: '2026-10-30'});
        expect(coveredRange([])).toBeNull();
    });
});

describe('nearestPoint', () => {
    const line: LinePoint[] = [
        {date: '2026-01-01', cumulative: '0'},
        {date: '2026-01-11', cumulative: '0'},
        {date: '2026-01-31', cumulative: '0'},
    ];

    it('gives the true point nearest to the day, with its own date', () => {
        expect(nearestPoint(line, '2026-01-03')?.date).toBe('2026-01-01');
        expect(nearestPoint(line, '2026-01-09')?.date).toBe('2026-01-11');
        expect(nearestPoint(line, '2026-01-11')?.date).toBe('2026-01-11');
        expect(nearestPoint(line, '2026-01-25')?.date).toBe('2026-01-31');
    });

    it('takes the earlier point when the day is in the middle', () => {
        expect(nearestPoint(line, '2026-01-06')?.date).toBe('2026-01-01');
    });

    it('gives the first or the last point outside the line', () => {
        expect(nearestPoint(line, '2025-06-01')?.date).toBe('2026-01-01');
        expect(nearestPoint(line, '2027-06-01')?.date).toBe('2026-01-31');
    });

    it('is null for no points', () => {
        expect(nearestPoint([], '2026-01-01')).toBeNull();
    });
});

describe('alignAt', () => {
    it('gives the value of each given day, null where the series does not cover it', () => {
        const days = ['2026-10-22', '2026-10-23', '2026-10-25', '2026-10-26', '2026-10-27', '2026-10-28', '2026-10-31'];
        expect(alignAt(SERIES, days, nav)).toEqual([null, 100, 100, 110, null, 120, null]);
    });

    it('agrees with valueAt on every day', () => {
        const days = dailyFromSteps(SERIES).map(({date}) => date);
        const every = ['2026-10-20', ...days, '2026-10-27', '2026-11-02'];
        expect(alignAt(SERIES, every, nav)).toEqual(every.map((day) => valueAt(SERIES, day)?.nav ?? null));
    });

    it('keeps an unknown value null and does not mistake it for a hole', () => {
        const unknown = [step('2026-01-01', '2026-01-03', null), step('2026-01-04', '2026-01-04', 7)];
        expect(alignAt(unknown, ['2026-01-02', '2026-01-04'], nav)).toEqual([null, 7]);
    });

    it('is empty for no days and all null for no steps', () => {
        expect(alignAt(SERIES, [], nav)).toEqual([]);
        expect(alignAt([], ['2026-01-01', '2026-01-02'], nav)).toEqual([null, null]);
    });

    it('costs the steps and the days given, not the days of the range', () => {
        const typo = [step('0001-01-01', '2026-10-25', 5)];
        const started = performance.now();
        expect(alignAt(typo, ['0001-01-01', '1500-06-01', '2026-10-25'], nav)).toEqual([5, 5, 5]);
        expect(performance.now() - started).toBeLessThan(200);
    });
});

describe('indexHoldingDay', () => {
    const rows = [{date: '2026-01-01'}, {date: '2026-01-11'}, {date: '2026-01-21'}];

    it('is the last date on or before the day', () => {
        expect(indexHoldingDay(rows, '2026-01-01')).toBe(0);
        expect(indexHoldingDay(rows, '2026-01-10')).toBe(0);
        expect(indexHoldingDay(rows, '2026-01-11')).toBe(1);
        expect(indexHoldingDay(rows, '2026-01-19')).toBe(1);
        expect(indexHoldingDay(rows, '2026-01-21')).toBe(2);
        expect(indexHoldingDay(rows, '2030-01-01')).toBe(2);
    });

    it('is the first row before the first date, and 0 for no rows', () => {
        expect(indexHoldingDay(rows, '2025-12-30')).toBe(0);
        expect(indexHoldingDay([], '2026-01-01')).toBe(0);
    });
});

describe('dayOfAxisValue', () => {
    it('reads the calendar day of a time axis value on the local calendar, as the axis draws it', () => {
        expect(dayOfAxisValue(new Date(2026, 0, 9).getTime())).toBe('2026-01-09');
        expect(dayOfAxisValue(new Date(2026, 0, 9, 23, 59).getTime())).toBe('2026-01-09');
        expect(dayOfAxisValue(new Date(2026, 11, 31).getTime())).toBe('2026-12-31');
    });
});

describe('the test kit', () => {
    it('gives the days back after a round trip', () => {
        const days = [
            {date: '2026-02-27', nav: 1},
            {date: '2026-02-28', nav: 1},
            {date: '2026-03-01', nav: 1},
            {date: '2026-03-02', nav: 2},
            {date: '2026-03-04', nav: 2},
        ];
        const steps = stepsFromDaily(days);
        expect(steps).toEqual([
            {date: '2026-02-27', through: '2026-03-01', nav: 1},
            {date: '2026-03-02', through: '2026-03-02', nav: 2},
            {date: '2026-03-04', through: '2026-03-04', nav: 2},
        ]);
        expect(dailyFromSteps(steps)).toEqual(days);
    });
});
