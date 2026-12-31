/** demoClock: a `Date` that is late by whole calendar days when asked the time, and the real one for everything else. */
import {describe, expect, it} from 'vitest';
import {addDays, localIso} from '$lib/utils/dateOnly';
import {lagMs, lateDate} from './demoClock';

const HOUR_MS = 3_600_000;
const DAY_MS = 24 * HOUR_MS;

/** A real `Date` whose clock stands still. */
function frozenAt(instant: number): DateConstructor {
    return class extends Date {
        constructor(...args: unknown[]) {
            super(...((args.length === 0 ? [instant] : args) as [number]));
        }
        static override now() {
            return instant;
        }
    } as unknown as DateConstructor;
}

/** Node re-reads the zone when `process.env.TZ` is assigned; the premises prove it took. */
function inEuropeRome<T>(read: () => T): T {
    const previous = process.env.TZ;
    process.env.TZ = 'Europe/Rome';
    try {
        const hours = (month: number, day: number) => (new Date(2027, month, day + 1).getTime() - new Date(2027, month, day).getTime()) / HOUR_MS;
        expect(hours(2, 28), 'premise: in Europe/Rome, 28 March 2027 lasts 23 hours').toBe(23);
        expect(hours(9, 31), 'premise: in Europe/Rome, 31 October 2027 lasts 25 hours').toBe(25);
        return read();
    } finally {
        if (previous === undefined) delete process.env.TZ;
        else process.env.TZ = previous;
    }
}

describe('lagMs', () => {
    it.each([0, 1, 2, 3, 4, 5, 6])('%i calendar days late, at the same time of day, in the zone of the machine', (days) => {
        // Noon: no zone changes its legal hour there.
        const now = new Date(2027, 5, 16, 12, 0, 0).getTime();
        const late = new Date(now - lagMs(frozenAt(now), days));
        expect(localIso(late)).toBe(addDays('2027-06-16', -days));
        expect([late.getHours(), late.getMinutes()]).toEqual([12, 0]);
    });

    it('runs early when the visitor is before the recording', () => {
        const now = new Date(2027, 5, 16, 12, 0, 0).getTime();
        expect(localIso(new Date(now - lagMs(frozenAt(now), -2)))).toBe('2027-06-18');
    });

    // 72 hours would fall on the day before (March) or the day after (October).
    it.each([
        {change: 'forward', now: [2027, 2, 29, 0, 30], late: '2027-03-26', hours: 71},
        {change: 'back', now: [2027, 10, 1, 23, 30], late: '2027-10-29', hours: 73},
    ] as const)('three days across the night the clocks go $change are $hours hours', ({now, late, hours}) => {
        inEuropeRome(() => {
            const [year, month, day, hour, minute] = now;
            const instant = new Date(year, month, day, hour, minute).getTime();
            const lag = lagMs(frozenAt(instant), 3);
            expect(lag).toBe(hours * HOUR_MS);
            const read = new Date(instant - lag);
            expect(localIso(read)).toBe(late);
            expect([read.getHours(), read.getMinutes()]).toEqual([hour, minute]);
        });
    });
});

describe('lateDate', () => {
    // Six days late, with no change of the legal hour in between.
    const NOW = new Date(2027, 5, 16, 10, 20, 30, 400).getTime();
    const LAG = 6 * DAY_MS;
    const DAY = '2027-06-10';
    const Late = lateDate(frozenAt(NOW), LAG, DAY);

    it('is late when it is asked what time it is', () => {
        expect(Late.now()).toBe(NOW - LAG);
        expect(new Late().getTime()).toBe(NOW - LAG);
        expect(localIso(new Late())).toBe(DAY);
    });

    it('called without «new» gives the late time as text', () => {
        const text = Late();
        expect(typeof text).toBe('string');
        expect(text).toBe(new Date(NOW - LAG).toString());
    });

    it('`now` works when it is taken off the constructor', () => {
        const {now} = Late;
        expect(now()).toBe(NOW - LAG);
    });

    it('as a number it follows the real clock, late by the same amount', () => {
        const before = Date.now();
        const read = lateDate(Date, LAG, DAY).now();
        const after = Date.now();
        expect(read).toBeGreaterThanOrEqual(before - LAG);
        expect(read).toBeLessThanOrEqual(after - LAG);
    });

    it.each(['2024-02-29', '2027-03-28', '2027-10-31', '2027-12-31'])('as a date it is %s at any hour of any day', (day) => {
        inEuropeRome(() => {
            for (const visit of [new Date(2027, 2, 28, 0, 0), new Date(2027, 2, 28, 3, 30), new Date(2027, 9, 31, 2, 30), new Date(2028, 1, 29, 23, 59, 59, 999)]) {
                expect(localIso(new (lateDate(frozenAt(visit.getTime()), 0, day))()), String(visit)).toBe(day);
            }
        });
    });

    it('makes real dates, and knows the ones made before it', () => {
        const LateNow = lateDate(Date, LAG, DAY);
        expect(new LateNow()).toBeInstanceOf(Date);
        expect(new LateNow()).toBeInstanceOf(LateNow);
        expect(new LateNow(0)).toBeInstanceOf(LateNow);
        expect(new Date(0)).toBeInstanceOf(LateNow);
        expect(Object.prototype.toString.call(new LateNow())).toBe('[object Date]');
    });

    it('leaves a date built from arguments as it is', () => {
        expect(new Late(0).getTime()).toBe(0);
        expect(new Late('2027-02-11').getTime()).toBe(Date.UTC(2027, 1, 11));
        expect(new Late('2027-02-11T10:00:00+01:00').getTime()).toBe(Date.UTC(2027, 1, 11, 9));
        expect(new Late(2027, 1, 11, 10, 30).getTime()).toBe(new Date(2027, 1, 11, 10, 30).getTime());
        expect(new Late(new Date(5)).getTime()).toBe(5);
        expect(new Late(undefined as unknown as number).getTime()).toBeNaN();
    });

    it('leaves UTC and parse as they are', () => {
        expect(Late.UTC(2027, 1, 11, 10)).toBe(Date.UTC(2027, 1, 11, 10));
        expect(Late.parse('2027-02-11T10:00:00Z')).toBe(Date.UTC(2027, 1, 11, 10));
    });
});
