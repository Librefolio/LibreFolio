/** demoCalendar: how far a recording moves, which dates move with it, and which recorded period a day stands for. */
import {describe, expect, it} from 'vitest';
import {addDays, daysBetween, localIso} from '$lib/utils/dateOnly';
import {datesInsideText, dayLabel, dayOf, labelDay, numericCalendarFields, PERIOD_DRIFT_DAYS, periodDrift, planShift, shiftDates, type DemoPeriod} from './demoCalendar';

/** A Thursday. */
const RECORDED_ON = '2027-02-11';
const PERIODS: readonly DemoPeriod[] = [
    {name: '1M', start: '2027-01-11'},
    {name: '3M', start: '2026-11-11'},
    {name: '1Y', start: '2026-02-11'},
];

const weekday = (day: string) => new Date(`${day}T00:00:00Z`).getUTCDay();

/** Node re-reads the zone when `process.env.TZ` is assigned; the premise proves it took. */
function inEuropeRome<T>(read: () => T): T {
    const previous = process.env.TZ;
    process.env.TZ = 'Europe/Rome';
    try {
        expect(localIso(new Date('2027-03-28T22:30:00Z')), 'premise: the process is in Europe/Rome').toBe('2027-03-29');
        return read();
    } finally {
        if (previous === undefined) delete process.env.TZ;
        else process.env.TZ = previous;
    }
}

describe('planShift', () => {
    it.each([
        {visitor: '2027-02-11', weeks: 0, lag: 0, today: '2027-02-11'},
        {visitor: '2027-02-12', weeks: 0, lag: 1, today: '2027-02-11'},
        {visitor: '2027-02-17', weeks: 0, lag: 6, today: '2027-02-11'},
        {visitor: '2027-02-18', weeks: 1, lag: 0, today: '2027-02-18'},
        {visitor: '2027-03-31', weeks: 6, lag: 6, today: '2027-03-25'},
        {visitor: '2027-05-30', weeks: 15, lag: 3, today: '2027-05-27'},
        {visitor: '2028-01-10', weeks: 47, lag: 4, today: '2028-01-06'},
    ])('a visit on $visitor moves the recording by $weeks weeks and the clock runs $lag days late', ({visitor, weeks, lag, today}) => {
        expect(planShift(RECORDED_ON, visitor)).toEqual({shiftDays: weeks * 7, clockLagDays: lag, today});
    });

    it('keeps the weekday and a lag of 0 to 6 days on every day of the two years after the recording', () => {
        for (let elapsed = 0; elapsed <= 730; elapsed++) {
            const visitor = addDays(RECORDED_ON, elapsed);
            const {shiftDays, clockLagDays, today} = planShift(RECORDED_ON, visitor);
            expect(weekday(today), visitor).toBe(weekday(RECORDED_ON));
            expect(clockLagDays, visitor).toBeGreaterThanOrEqual(0);
            expect(clockLagDays, visitor).toBeLessThanOrEqual(6);
            expect(addDays(today, clockLagDays), visitor).toBe(visitor);
            expect(daysBetween(RECORDED_ON, today), visitor).toBe(shiftDays);
        }
    });

    it.each(['2027-02-10', '2027-02-01', '2026-12-25'])('a visitor clock before the recording (%s) leaves the recording where it is', (visitor) => {
        const plan = planShift(RECORDED_ON, visitor);
        expect(plan.shiftDays).toBe(0);
        expect(plan.today).toBe(RECORDED_ON);
        expect(addDays(plan.today, plan.clockLagDays)).toBe(visitor);
    });
});

describe('dayOf', () => {
    it.each([
        ['2027-02-11', '2027-02-11'],
        ['2027-02-11T09:30:00Z', '2027-02-11'],
        ['2027-02-11 09:30', '2027-02-11'],
        ['2028-02-29', '2028-02-29'],
        ['2027-02-29', null],
        ['2027-02-30', null],
        ['2027-13-01', null],
        ['on 2027-02-11', null],
        ['2027-02-11 was a Thursday', null],
        ['2027-02', null],
        ['', null],
    ])('%j is the day %j', (text, day) => {
        expect(dayOf(text)).toBe(day);
    });
});

describe('shiftDates', () => {
    it.each([
        {case: 'onto 29 February', from: '2028-02-22', days: 7, to: '2028-02-29'},
        {case: 'over 29 February', from: '2028-02-27', days: 7, to: '2028-03-05'},
        {case: 'off 29 February', from: '2028-02-29', days: 364, to: '2029-02-27'},
        {case: 'over the end of February in a common year', from: '2027-02-25', days: 7, to: '2027-03-04'},
        {case: 'over the night the clocks go forward', from: '2027-03-25', days: 7, to: '2027-04-01'},
        {case: 'onto the day the clocks go forward', from: '2027-03-21', days: 7, to: '2027-03-28'},
        {case: 'over the night the clocks go back', from: '2027-10-28', days: 7, to: '2027-11-04'},
        {case: 'onto the day the clocks go back', from: '2027-10-24', days: 7, to: '2027-10-31'},
    ])('moves a day $case, in the zone of the machine and in Europe/Rome', ({from, days, to}) => {
        expect(shiftDates(from, days)).toBe(to);
        expect(inEuropeRome(() => shiftDates(from, days))).toBe(to);
        expect(weekday(to)).toBe(weekday(from));
    });

    it('moves the day of a date-time and leaves its time as it is written', () => {
        expect(shiftDates(['2027-02-11T23:59:59.123456+01:00', '2027-02-11T00:00:00Z', '2027-02-11 08:05'], 42)).toEqual(['2027-03-25T23:59:59.123456+01:00', '2027-03-25T00:00:00Z', '2027-03-25 08:05']);
    });

    it('moves values and keys at any depth', () => {
        const recorded = {
            range: {start: '2027-01-11', end: '2027-02-11'},
            by_day: {'2027-02-10': {close: '10.50', seen_at: '2027-02-10T18:00:00Z'}, total: 2},
            rows: [
                ['2027-02-10', 1],
                ['2027-02-11', [{date: '2027-02-11'}]],
            ],
        };
        expect(shiftDates(recorded, 7)).toEqual({
            range: {start: '2027-01-18', end: '2027-02-18'},
            by_day: {'2027-02-17': {close: '10.50', seen_at: '2027-02-17T18:00:00Z'}, total: 2},
            rows: [
                ['2027-02-17', 1],
                ['2027-02-18', [{date: '2027-02-18'}]],
            ],
        });
    });

    it('leaves what is not a date', () => {
        const recorded = {sentence: 'Coupon of 2027-02-11 collected', opening: '2027-02-11 is the coupon day', impossible: '2027-02-30', number: 20270211, zero: 0, nothing: null, flag: false, empty: '', isin: 'IT0000000001', month: '2027-02'};
        expect(shiftDates(recorded, 7)).toEqual(recorded);
    });

    it('leaves a sentence that opens with a date and a time', () => {
        const sentence = '2027-02-11 10:30 coupon collected, next on 2027-08-11';
        expect(shiftDates(sentence, 7)).toBe(sentence);
    });

    it('does not change its input', () => {
        const recorded = {day: '2027-02-11', by_day: {'2027-02-10': ['2027-02-09', {at: '2027-02-08T10:00:00Z'}]}};
        const before = structuredClone(recorded);
        const moved = shiftDates(recorded, 14);
        expect(recorded).toEqual(before);
        expect(moved).not.toEqual(before);
        expect(moved.by_day).not.toBe(recorded.by_day);
    });

    it('gives the same content back when nothing moves', () => {
        const recorded = {day: '2027-02-11', rows: ['2027-02-10', null]};
        expect(shiftDates(recorded, 0)).toEqual({day: '2027-02-11', rows: ['2027-02-10', null]});
    });
});

describe('datesInsideText', () => {
    it('lists the sentences that hold a date, at any depth, and nothing else', () => {
        const recorded = {
            day: '2027-02-11',
            at: '2027-02-11T10:00:00Z',
            name: 'Bond 4% 2031',
            note: 'Coupon of 2027-02-11 collected',
            rows: [{text: 'from 2027-01-01 to 2027-02-11'}, ['2027-02-11 is the coupon day'], 20270211, null],
        };
        expect(datesInsideText(recorded)).toEqual(['Coupon of 2027-02-11 collected', 'from 2027-01-01 to 2027-02-11', '2027-02-11 is the coupon day']);
    });

    it.each([null, undefined, 7, '2027-02-11', 'no date here', []])('finds nothing in %j', (value) => {
        expect(datesInsideText(value)).toEqual([]);
    });
});

describe('dayLabel and labelDay', () => {
    const label = (day: string, shiftDays = 0, periods = PERIODS) => dayLabel(day, shiftDays, RECORDED_ON, periods, PERIOD_DRIFT_DAYS);

    it('names the last day «end», while recording and moved', () => {
        expect(label('2027-02-11')).toBe('end');
        expect(label('2027-04-01', 49)).toBe('end');
        expect(labelDay('end', RECORDED_ON, PERIODS)).toBe(RECORDED_ON);
    });

    it.each([-PERIOD_DRIFT_DAYS, -1, 1, PERIOD_DRIFT_DAYS])('without a tolerance, a start %i days off is only a day', (drift) => {
        const day = addDays('2026-11-11', drift);
        expect(dayLabel(day, 0, RECORDED_ON, PERIODS)).toBe(day);
        expect(dayLabel('2026-11-11', 0, RECORDED_ON, PERIODS)).toBe('start:3M');
        expect(dayLabel(addDays('2026-11-11', 49), 49, RECORDED_ON, PERIODS)).toBe('start:3M');
    });

    it.each([-PERIOD_DRIFT_DAYS, -1, 0, 1, PERIOD_DRIFT_DAYS])('names a period by its first day, %i days away from the recorded one', (drift) => {
        const day = addDays('2026-11-11', drift);
        expect(label(day)).toBe('start:3M');
        expect(label(addDays(day, 49), 49)).toBe('start:3M');
    });

    it.each([-4, 4])('a day %i days away is not the period: it comes back as recorded', (drift) => {
        const day = addDays('2026-11-11', drift);
        expect(label(day)).toBe(day);
        expect(label(addDays(day, 49), 49)).toBe(day);
    });

    it('chooses the nearest of two periods, in any order of the list', () => {
        const close: DemoPeriod[] = [
            {name: 'YTD', start: '2027-01-01'},
            {name: '6W', start: '2027-01-04'},
        ];
        for (const periods of [close, [...close].reverse()]) {
            expect(label('2027-01-02', 0, periods)).toBe('start:YTD');
            expect(label('2027-01-03', 0, periods)).toBe('start:6W');
        }
    });

    it('gives an ordinary day back as it was recorded', () => {
        expect(label('2026-12-20')).toBe('2026-12-20');
        expect(label('2027-02-07', 49)).toBe('2026-12-20');
        expect(label('2026-12-20', 0, [])).toBe('2026-12-20');
        expect(labelDay('2026-12-20', RECORDED_ON, PERIODS)).toBe('2026-12-20');
    });

    it('reads a label back as the recorded day, whatever the drift was', () => {
        expect(labelDay(label('2026-11-13'), RECORDED_ON, PERIODS)).toBe('2026-11-11');
        expect(labelDay('start:1Y', RECORDED_ON, PERIODS)).toBe('2026-02-11');
    });
});

describe('numericCalendarFields', () => {
    it('lists the two answers that carry a month or a year as a number, with how many there are', () => {
        const report = {
            coupon_calendar: {
                today: '2027-02-11',
                months: [
                    {year: 2027, month: 2, expected: '10'},
                    {year: 2027, month: 3, expected: '5'},
                ],
            },
        };
        expect(numericCalendarFields(report)).toEqual({'coupon_calendar.months[].year': 2, 'coupon_calendar.months[].month': 2});
        expect(numericCalendarFields({items: [{output: {portfolio_years: [{year: 2026, start_date: '2026-01-01'}]}}]})).toEqual({'items[].output.portfolio_years[].year': 1});
    });

    it('lists a month written without its day, which is not a date to move', () => {
        expect(numericCalendarFields({bucket: '2027-02', list: ['2027-Q1', '2027-W06']})).toEqual({bucket: 1, 'list[]': 2});
        expect(shiftDates('2027-02', 49)).toBe('2027-02');
    });

    it('leaves out dates, durations and counts', () => {
        expect(numericCalendarFields({date: '2027-02-11', window_days: 30, day: 3, next_12_months: 12, months: 4, year: null, month: '2'})).toEqual({});
    });
});

describe('periodDrift', () => {
    it.each([
        ['2026-11-11', 0, {period: '3M', days: 0}],
        ['2026-11-12', 0, {period: '3M', days: 1}],
        ['2026-11-08', 0, {period: '3M', days: -3}],
        ['2026-11-07', 0, null],
        ['2027-02-11', 0, null],
        ['2026-12-31', 49, {period: '3M', days: 1}],
    ])('%s asked %i days later → %j', (day, shiftDays, expected) => {
        expect(periodDrift(day, shiftDays, RECORDED_ON, PERIODS, PERIOD_DRIFT_DAYS)).toEqual(expected);
    });

    it('is none off the recorded day, unless a tolerance is given', () => {
        expect(periodDrift('2026-11-12', 0, RECORDED_ON, PERIODS)).toBeNull();
        expect(periodDrift('2026-11-11', 0, RECORDED_ON, PERIODS)).toEqual({period: '3M', days: 0});
    });
});

describe('the days of a past crisis', () => {
    const CRISIS = {start: '2020-02-19', end: '2020-03-23'};

    it('do not move where a field says they are history', () => {
        const answer = {params: {replay_range: CRISIS}, details: {suggested_range: {start: '2020-02-24', end: '2020-03-23'}}, composition_as_of: '2027-02-11'};
        expect(shiftDates(answer, 42)).toEqual({...answer, composition_as_of: '2027-03-25'});
    });

    it('do not move inside a window the question named, under any name and as keys; the others do', () => {
        const answer = {analyzed_range: CRISIS, '2020-03-01': ['2020-02-18', '2020-02-19', '2020-03-23', '2020-03-24', '2027-02-11']};
        expect(shiftDates(answer, 7, [CRISIS])).toEqual({analyzed_range: CRISIS, '2020-03-01': ['2020-02-25', '2020-02-19', '2020-03-23', '2020-03-31', '2027-02-18']});
    });
});

describe('the four visits of the plan (§3.4), recorded on Thursday 2027-02-11', () => {
    const MONTH: DemoPeriod[] = [{name: '1M', start: '2027-01-11'}];

    it.each([
        {visit: '2027-02-12', weeks: 0, last: '2027-02-11'},
        {visit: '2027-03-31', weeks: 6, last: '2027-03-25'},
        {visit: '2027-05-30', weeks: 15, last: '2027-05-27'},
        {visit: '2028-01-10', weeks: 47, last: '2028-01-06'},
    ])('$visit: $weeks weeks, last day $last, a Thursday', ({visit, weeks, last}) => {
        const shift = planShift('2027-02-11', visit);
        expect(shift.shiftDays).toBe(weeks * 7);
        expect(shift.today).toBe(last);
        expect(shift.clockLagDays).toBeGreaterThanOrEqual(0);
        expect(shift.clockLagDays).toBeLessThan(7);
        expect(new Date(`${last}T12:00:00Z`).getUTCDay()).toBe(4);
        // The month starts on its recorded day, moved: the day before and the day after are not the month.
        const start = addDays('2027-01-11', shift.shiftDays);
        const labels = [-1, 0, 1].map((days) => dayLabel(addDays(start, days), shift.shiftDays, '2027-02-11', MONTH));
        expect(labels).toEqual(['2027-01-10', 'start:1M', '2027-01-12']);
    });
});
