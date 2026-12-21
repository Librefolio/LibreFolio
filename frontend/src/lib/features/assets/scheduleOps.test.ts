/**
 * What only a direct call can show of the period algebra: inputs stay untouched, refusals, the bulk plan, the payload.
 * The case tables of dates and frequencies are pinned through the component (`ScheduledInvestmentEditor*.test.ts`).
 */
import {describe, expect, it} from 'vitest';

import {addPeriod, changePeriodRange, deletePeriod, deletePeriods, deletionBoundary, mergePeriods, planBulkDelete, schedulePayload, splitBoundary, splitPeriod} from './scheduleOps';
import {serializeSchedule, type AssetEventRow, type ScheduleRow} from './scheduleSerialization';

// DAILY is valid on any length, so no operation rewrites a frequency behind the assertions.
function period(id: string, start_date: string, end_date: string, over: Partial<ScheduleRow> = {}): ScheduleRow {
    return {id, start_date, end_date, annual_rate: 1, maturation_frequency: 'DAILY', generate_interest: false, isLate: false, grace_period_days: 0, enabled: true, lateInterestType: 'COMPOUND', ...over};
}

function deepFreeze<T>(value: T): T {
    if (value && typeof value === 'object') {
        Object.values(value).forEach(deepFreeze);
        Object.freeze(value);
    }
    return value;
}

/** Five contiguous periods, frozen, each with its own rate. */
const rows = deepFreeze([
    period('p0', '2031-01-01', '2031-01-31', {annual_rate: 1}),
    period('p1', '2031-02-01', '2031-02-28', {annual_rate: 2}),
    period('p2', '2031-03-01', '2031-03-31', {annual_rate: 3}),
    period('p3', '2031-04-01', '2031-04-30', {annual_rate: 4}),
    period('p4', '2031-05-01', '2031-05-31', {annual_rate: 5}),
]);

const settings = deepFreeze({initialValue: 1500.5, currency: 'CHF', interestType: 'SIMPLE', dayCount: 'ACT/365'});
const events: AssetEventRow[] = deepFreeze([
    {id: 'e1', date: '2031-02-15', type: 'INTEREST', value: '', currency: 'USD', notes: ''},
    {id: 'e2', date: '2031-03-15', type: 'PRICE_ADJUSTMENT', value: '-12.50', currency: 'USD', notes: 'synthetic note'},
]);

const ids = (list: ScheduleRow[] | null) => list?.map((r) => r.id);
const dates = (list: ScheduleRow[] | null) => list?.map((r) => [r.start_date, r.end_date]);

describe('scheduleOps: no operation changes what it is given', () => {
    // A write on a frozen object throws in a module; the comparison with the copy also catches anything freezing cannot.
    const indices = deepFreeze([0, 2, 4]);
    const plan = deepFreeze(planBulkDelete(rows, indices));
    const boundaries = deepFreeze(['2031-03-10']);
    const operations: [string, () => unknown][] = [
        // Swallows a neighbour on each side, so both contiguity walks run.
        ['changePeriodRange', () => changePeriodRange(rows, 2, '2031-01-20', '2031-05-10')],
        ['addPeriod', () => addPeriod(rows, '2040-01-01')],
        ['deletePeriod', () => deletePeriod(rows, 2, '2031-03-10')],
        ['splitPeriod', () => splitPeriod(rows, 2, '2031-03-10')],
        ['mergePeriods', () => mergePeriods(rows, deepFreeze([1, 2]))],
        ['planBulkDelete', () => planBulkDelete(rows, indices)],
        ['deletePeriods', () => deletePeriods(rows, plan, boundaries)],
        ['schedulePayload', () => schedulePayload(rows, settings, events)],
    ];

    it.each(operations)('%s', (_name, run) => {
        const before = structuredClone({rows, indices, plan, boundaries, settings, events});
        const result = run();
        expect(result).not.toBeNull();
        expect(result).not.toEqual(rows);
        expect({rows, indices, plan, boundaries, settings, events}).toEqual(before);
    });
});

describe('scheduleOps: refusals', () => {
    const refused: [string, () => unknown][] = [
        ['changePeriodRange past the last period', () => changePeriodRange(rows, rows.length, '2031-01-01', '2031-01-31')],
        ['changePeriodRange before the first period', () => changePeriodRange(rows, -1, '2031-01-01', '2031-01-31')],
        ['changePeriodRange with an end before the start', () => changePeriodRange(rows, 1, '2031-02-10', '2031-02-09')],
        ['deletePeriod before the first period', () => deletePeriod(rows, -1, '2031-03-10')],
        ['deletePeriod past the last period', () => deletePeriod(rows, rows.length, '2031-03-10')],
        ['splitPeriod past the last period', () => splitPeriod(rows, rows.length, '2031-03-10')],
        ['deletionBoundary of the only period', () => deletionBoundary([rows[0]], 0)],
        ['splitBoundary of a period of two days', () => splitBoundary(period('short', '2031-06-01', '2031-06-02'))],
    ];

    it.each(refused)('%s gives null', (_name, run) => {
        expect(run()).toBeNull();
    });

    it('splitBoundary of three days, the shortest it accepts, offers only the middle day', () => {
        expect(splitBoundary(period('short', '2031-06-01', '2031-06-03'))).toEqual({minDate: '2031-06-02', maxDate: '2031-06-02', defaultDate: '2031-06-02'});
    });
});

describe('scheduleOps: deleting several periods', () => {
    it('sorts the blocks into head, tail and gaps, and applies that plan', () => {
        const plan = planBulkDelete(rows, [0, 2, 4]);
        expect(plan).toEqual({
            indices: [0, 2, 4],
            headIndices: [0],
            tailIndices: [4],
            gaps: [{prevIdx: 1, nextIdx: 3, minDate: '2031-03-01', maxDate: '2031-03-31', defaultDate: '2031-03-16'}],
        });

        const next = deletePeriods(rows, plan, ['2031-03-10']);
        expect(ids(next)).toEqual(['p1', 'p3']);
        expect(dates(next)).toEqual([
            ['2031-01-01', '2031-03-10'],
            ['2031-03-11', '2031-05-31'],
        ]);
    });

    it('keeps each block whole, and needs no seam when only the ends go', () => {
        const plan = planBulkDelete(rows, [0, 1, 3, 4]);
        expect(plan).toMatchObject({headIndices: [0, 1], tailIndices: [3, 4], gaps: []});
        expect(dates(deletePeriods(rows, plan, []))).toEqual([['2031-01-01', '2031-05-31']]);
    });
});

describe('scheduleOps: mergePeriods', () => {
    it('makes one new period from the first start to the last end, with the terms of the first', () => {
        const next = mergePeriods(rows, [1, 2, 3]);
        expect(next).toHaveLength(3);
        expect(next[1]).toEqual({...rows[1], id: expect.any(String), end_date: '2031-04-30'});
        expect(ids([...rows])).not.toContain(next[1].id);
        expect(next[0]).toBe(rows[0]);
        expect(next[2]).toBe(rows[4]);
    });
});

describe('scheduleOps: schedulePayload', () => {
    const late = period('late-interest', '2031-06-01', '', {annual_rate: 9, isLate: true, grace_period_days: 5});
    const all = [...rows, late];
    // Read as it travels: a key left `undefined` is not sent.
    const sent = JSON.parse(JSON.stringify(schedulePayload(all, settings, events)));

    it('maps the settings and takes both halves of the schedule from the serializer', () => {
        expect(sent).toEqual({
            initial_value: {code: 'CHF', amount: '1500.5'},
            interest_type: 'SIMPLE',
            day_count: 'ACT/365',
            ...serializeSchedule(all),
            asset_events: expect.any(Array),
        });
        expect(sent.schedule).toHaveLength(rows.length);
        expect(sent.late_interest).toMatchObject({grace_period_days: 5});
    });

    it('sends an empty value as 0 and omits blank notes, in the currency of the settings', () => {
        expect(sent.asset_events).toStrictEqual([
            {date: '2031-02-15', type: 'INTEREST', value: {code: 'CHF', amount: '0'}},
            {date: '2031-03-15', type: 'PRICE_ADJUSTMENT', value: {code: 'CHF', amount: '-12.50'}, notes: 'synthetic note'},
        ]);
    });
});
