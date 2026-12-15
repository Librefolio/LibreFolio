/**
 * allocationHistoryData: the rows AllocationHistoryChart draws from, the range a zoom shows and the dataZoom of a range.
 * Pure functions: the component's own tests (AllocationHistoryChart.test.ts and its siblings) read the whole chart.
 */
import {describe, expect, it} from 'vitest';
import {bucketCountsForRange, buildAggregatedDataset, buildDailyDataset, buildDataZoomOption, drawableResolution, fullLogicalRange, normalizeAxisDate, sortAllocationSteps, visibleRangeFromDataZoom, type AllocationHistoryPoint} from './allocationHistoryData';

const step = (date: string, through: string, shares: Array<[string, string | null]>): AllocationHistoryPoint => ({
    date,
    through,
    components: shares.map(([name, value]) => ({name, value, amount: '0'})),
});

/** Alpha 60 / Beta 40 to 10 January, Alpha 50 / Beta 30 / Gamma 20 to 19 February. */
const STEPS = [
    step('2025-01-01', '2025-01-10', [
        ['Alpha', '60'],
        ['Beta', '40'],
    ]),
    step('2025-01-11', '2025-02-19', [
        ['Alpha', '50'],
        ['Beta', '30'],
        ['Gamma', '20'],
    ]),
];

describe('sortAllocationSteps and fullLogicalRange', () => {
    it('puts the steps in date order without touching the array it was given', () => {
        const given = [STEPS[1], STEPS[0]];
        expect(sortAllocationSteps(given).map((entry) => entry.date)).toEqual(['2025-01-01', '2025-01-11']);
        expect(given[0]).toBe(STEPS[1]);
    });

    it("covers from the first step to the last step's last day, and nothing without steps", () => {
        expect(fullLogicalRange(STEPS)).toEqual({startDate: '2025-01-01', endDate: '2025-02-19'});
        expect(fullLogicalRange([])).toBeNull();
    });
});

describe('drawableResolution', () => {
    it('leaves the daily resolution as it is', () => {
        expect(drawableResolution(STEPS, 'daily')).toBe('daily');
    });

    it('keeps a weekly or monthly resolution a history can fill', () => {
        expect(drawableResolution(STEPS, 'weekly')).toBe('weekly');
        expect(drawableResolution(STEPS, 'monthly')).toBe('monthly');
    });

    it('falls back to the steps themselves when the history has no coverage', () => {
        expect(drawableResolution([], 'weekly')).toBe('daily');
    });
});

describe('normalizeAxisDate', () => {
    it('reads a day off an ISO string, a timestamp or a Date, and nothing else', () => {
        expect(normalizeAxisDate('2025-03-04T10:00:00Z')).toBe('2025-03-04');
        expect(normalizeAxisDate(Date.UTC(2025, 2, 4))).toBe('2025-03-04');
        expect(normalizeAxisDate(new Date(Date.UTC(2025, 2, 4)))).toBe('2025-03-04');
        expect(normalizeAxisDate(null)).toBeNull();
        expect(normalizeAxisDate({})).toBeNull();
    });
});

describe('the daily dataset', () => {
    const daily = buildDailyDataset(STEPS);

    it('has one row per step and the last day of the range, each holding the shares of the step that holds it', () => {
        expect(daily.resolution).toBe('daily');
        expect(daily.dates).toEqual(['2025-01-01', '2025-01-11', '2025-02-19']);
        expect(daily.rawDataByName.Alpha).toEqual([60, 50, 50]);
        expect(daily.rawDataByName.Gamma).toEqual([0, 20, 20]);
    });

    it('ranks the categories by their average weight, heaviest first', () => {
        expect(daily.sortedNames).toEqual(['Alpha', 'Beta', 'Gamma']);
    });

    it('names no category of a step without percentages', () => {
        const noShares = [...STEPS, step('2025-02-20', '2025-02-28', [['Delta', null]])];
        expect(buildDailyDataset(noShares).categoryNames).toEqual(['Alpha', 'Beta', 'Gamma']);
    });
});

describe('the aggregated dataset', () => {
    it('has a row in every bucket, dated at its end, with the bucket it spans', () => {
        const daily = buildDailyDataset(STEPS);
        const monthly = buildAggregatedDataset(STEPS, daily, 'monthly');
        expect(monthly.resolution).toBe('monthly');
        expect(monthly.rows.length).toBe(2);
        expect(monthly.rows.map((row) => row.bucketStart)).toEqual(['2025-01-01', '2025-02-01']);
        for (const row of monthly.rows) expect(row.valuesByName.Alpha + row.valuesByName.Beta + row.valuesByName.Gamma).toBeCloseTo(100, 6);
    });
});

describe('bucketCountsForRange', () => {
    const daily = buildDailyDataset(STEPS);

    it('counts the rows, the weeks and the months of the whole history without a range', () => {
        expect(bucketCountsForRange(daily, null)).toEqual({dailyCount: 3, weeklyCount: 3, monthlyCount: 2});
    });

    it('counts only the rows inside a range', () => {
        expect(bucketCountsForRange(daily, {startDate: '2025-01-05', endDate: '2025-01-31'})).toEqual({dailyCount: 1, weeklyCount: 1, monthlyCount: 1});
    });
});

describe('visibleRangeFromDataZoom', () => {
    const {rows} = buildAggregatedDataset(STEPS, buildDailyDataset(STEPS), 'monthly');
    const fallback = {startDate: 'fallback-start', endDate: 'fallback-end'};

    it('reads a window held as percentages off the rows by position', () => {
        expect(visibleRangeFromDataZoom(rows, {start: 0, end: 100}, fallback)).toEqual({startDate: rows[0].bucketStart, endDate: rows[1].bucketEnd});
        expect(visibleRangeFromDataZoom(rows, {start: 0, end: 0}, fallback)).toEqual({startDate: rows[0].bucketStart, endDate: rows[0].bucketEnd});
    });

    it('takes the whole axis for a dataZoom that holds neither values nor percentages', () => {
        expect(visibleRangeFromDataZoom(rows, undefined, fallback)).toEqual({startDate: rows[0].bucketStart, endDate: rows[1].bucketEnd});
    });

    it('reads a window held as values off the rows by date', () => {
        const range = visibleRangeFromDataZoom(rows, {startValue: rows[1].date, endValue: rows[1].date}, fallback);
        expect(range).toEqual({startDate: rows[1].bucketStart, endDate: rows[1].bucketEnd});
    });

    it('answers the fallback when the values are not days', () => {
        expect(visibleRangeFromDataZoom(rows, {startValue: {}, endValue: {}}, fallback)).toBe(fallback);
    });
});

describe('buildDataZoomOption', () => {
    const dataset = buildAggregatedDataset(STEPS, buildDailyDataset(STEPS), 'monthly');

    it('shows the whole axis without a range', () => {
        const [zoom] = buildDataZoomOption(dataset, null);
        expect(zoom).toMatchObject({type: 'inside', startValue: dataset.rows[0].date, endValue: dataset.rows[1].date});
    });

    it('shows the rows that touch the range', () => {
        const [zoom] = buildDataZoomOption(dataset, {startDate: '2025-02-01', endDate: '2025-02-19'});
        expect(zoom).toMatchObject({startValue: dataset.rows[1].date, endValue: dataset.rows[1].date});
    });

    it('shows everything when no row touches the range', () => {
        const [zoom] = buildDataZoomOption(dataset, {startDate: '2030-01-01', endDate: '2030-01-02'});
        expect(zoom).toMatchObject({start: 0, end: 100});
    });
});
