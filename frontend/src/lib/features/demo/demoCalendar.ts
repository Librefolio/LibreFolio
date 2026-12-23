/**
 * The days of the static demo: how far a recording moves forward, and which recorded period a day stands for.
 *
 * A recording moves by whole weeks, so a weekday stays that weekday and the days without prices stay on the weekend. What
 * is left, 0 to 6 days, is taken off the app's clock instead (`demoClock.ts`): «today», in the demo, is the last recorded
 * day, moved. Pure: no clock is read here.
 *
 * @module features/demo/demoCalendar
 */

import {addDays, daysBetween} from '$lib/utils/dateOnly';

/**
 * How far a period's first day may be from the recorded one when the app counts it from «today»: a month has 28 to 31 days.
 * Only the SD-0 proof allows it (`DemoFrame.startTolerance`). In the demo a period starts on its recorded day, moved, and a
 * start one day off is another question.
 */
export const PERIOD_DRIFT_DAYS = 3;

/** Fields whose days are those of a past crisis: they do not move, neither in a question nor in an answer. */
export const HISTORIC_FIELDS: ReadonlySet<string> = new Set(['replay_range', 'suggested_range']);

/** A recorded period: its name and its first day, as recorded. Every period ends on the day of the recording. */
export interface DemoPeriod {
    name: string;
    start: string;
}

export interface DemoShift {
    /** How many days every recorded date moves forward: a multiple of 7. */
    shiftDays: number;
    /** How many days the app's clock runs late: 0 to 6. Below zero when the visitor's clock is before the recording. */
    clockLagDays: number;
    /** «Today» in the demo: the day of the recording, moved. */
    today: string;
}

export function planShift(recordedOn: string, visitorToday: string): DemoShift {
    const elapsed = daysBetween(recordedOn, visitorToday);
    const shiftDays = elapsed > 0 ? elapsed - (elapsed % 7) : 0;
    return {shiftDays, clockLagDays: elapsed - shiftDays, today: addDays(recordedOn, shiftDays)};
}

/** A text that is a date and nothing else, with or without a time after it. */
const WHOLE_DATE = /^(\d{4}-\d{2}-\d{2})((?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?)$/;

/** The calendar day a text starts with, when the text is a date; null otherwise. A day that does not exist is not one. */
export function dayOf(text: string): string | null {
    const day = WHOLE_DATE.exec(text)?.[1];
    if (!day) return null;
    try {
        return addDays(day, 0);
    } catch {
        return null;
    }
}

export function shiftText(text: string, days: number): string {
    const day = dayOf(text);
    return day === null ? text : addDays(day, days) + text.slice(day.length);
}

/** First and last day of a past crisis. */
export interface HistoricWindow {
    start: string;
    end: string;
}

/**
 * A copy of `value` with every date moved by `days`: values and keys, at any depth. A date inside a sentence stays: a
 * phrase is not a date, and `datesInsideText` lists those. So do the days of the past crises the question named: those of
 * `HISTORIC_FIELDS`, and any day inside `historic`.
 */
export function shiftDates<T>(value: T, days: number, historic: readonly HistoricWindow[] = []): T {
    if (days === 0) return value;
    const text = (node: string): string => {
        const day = historic.length === 0 ? null : dayOf(node);
        return day !== null && historic.some(({start, end}) => day >= start && day <= end) ? node : shiftText(node, days);
    };
    const move = (node: unknown): unknown => {
        if (typeof node === 'string') return text(node);
        if (Array.isArray(node)) return node.map(move);
        if (node !== null && typeof node === 'object') return Object.fromEntries(Object.entries(node).map(([key, entry]) => [text(key), HISTORIC_FIELDS.has(key) ? entry : move(entry)]));
        return node;
    };
    return move(value) as T;
}

/** The texts that hold a date among other words, which `shiftDates` leaves where they are. */
export function datesInsideText(value: unknown): string[] {
    const found: string[] = [];
    const look = (node: unknown): void => {
        if (typeof node === 'string') {
            if (dayOf(node) === null && /\d{4}-\d{2}-\d{2}/.test(node)) found.push(node);
        } else if (Array.isArray(node)) {
            node.forEach(look);
        } else if (node !== null && typeof node === 'object') {
            for (const [key, entry] of Object.entries(node)) [key, entry].forEach(look);
        }
    };
    look(value);
    return found;
}

/** Fields that say a month or a year as a number, and the texts that say one without a day: `2027-02`. */
const NUMERIC_CALENDAR = /(?:^|_)(?:year|quarter|month|week)$/;
const DAYLESS = /^\d{4}-(?:\d{2}|W\d{2}|Q\d)$/;

/**
 * The months and years written as numbers, which `shiftDates` cannot move: each field's path, `[]` for any entry of a
 * list, with how many times it is there. The figures beside them are sums of a month or a year, so they would change too.
 */
export function numericCalendarFields(value: unknown): Record<string, number> {
    const found: Record<string, number> = {};
    const look = (node: unknown, path: string, field: string): void => {
        if (Array.isArray(node)) node.forEach((entry) => look(entry, `${path}[]`, field));
        else if (node !== null && typeof node === 'object') for (const [key, entry] of Object.entries(node)) look(entry, path === '' ? key : `${path}.${key}`, key);
        else if ((typeof node === 'number' && NUMERIC_CALENDAR.test(field)) || (typeof node === 'string' && DAYLESS.test(node))) found[path] = (found[path] ?? 0) + 1;
    };
    look(value, '', '');
    return found;
}

/** The recorded period a day is the start of, and how many days it is away from the recorded one, `tolerance` at most; null for any other day. */
export function periodDrift(day: string, shiftDays: number, recordedOn: string, periods: readonly DemoPeriod[], tolerance = 0): {period: string; days: number} | null {
    const recorded = addDays(day, -shiftDays);
    if (recorded === recordedOn) return null;
    const near = periods.map((period) => ({period: period.name, days: daysBetween(period.start, recorded)})).sort((a, b) => Math.abs(a.days) - Math.abs(b.days))[0];
    return near && Math.abs(near.days) <= tolerance ? near : null;
}

/**
 * What a day asked by the app means in the recording: `end`, `start:<period>`, or the recorded day itself.
 * `shiftDays` is 0 while recording, so the two sides name a day the same way.
 */
export function dayLabel(day: string, shiftDays: number, recordedOn: string, periods: readonly DemoPeriod[], tolerance = 0): string {
    const recorded = addDays(day, -shiftDays);
    if (recorded === recordedOn) return 'end';
    const near = periodDrift(day, shiftDays, recordedOn, periods, tolerance);
    return near ? `start:${near.period}` : recorded;
}

/** The recorded day a label stands for. */
export function labelDay(label: string, recordedOn: string, periods: readonly DemoPeriod[]): string {
    if (label === 'end') return recordedOn;
    return periods.find((period) => label === `start:${period.name}`)?.start ?? label;
}
