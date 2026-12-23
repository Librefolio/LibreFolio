/**
 * The name of a question: the same words on the day of the recording and on any day after it.
 *
 * «Today» moves, so the days of a request become labels (`demoCalendar.dayLabel`), its keys and its lists of ids are
 * sorted, and what only says how the page draws is left out. Nothing else is: a field written tomorrow is part of the name,
 * so a request that carries it is a question nobody recorded.
 *
 * @module features/demo/demoKey
 */

import {dayLabel, dayOf, HISTORIC_FIELDS, labelDay, periodDrift, type DemoPeriod} from './demoCalendar';

export type Json = Record<string, unknown>;

export interface DemoRequest {
    method: string;
    /** Path and query, without the origin. */
    url: string;
    /** The JSON body, or null. */
    body: unknown;
}

/** What a question is read against: the recording's day and periods, and how far the demo has moved them. */
export interface DemoFrame {
    recordedOn: string;
    periods: readonly DemoPeriod[];
    shiftDays: number;
    /** How many days a period's start may be off and still be that period (`demoCalendar.PERIOD_DRIFT_DAYS`). None, unless the SD-0 proof asks it. */
    startTolerance?: number;
}

/** Names that say how the page draws, not what it asks. */
export const DRAWING_ONLY: ReadonlySet<string> = new Set(['max_points']);

/** The text with its day, if it is one, as a label. */
export function labelText(text: string, frame: DemoFrame): string {
    const day = dayOf(text);
    return day === null ? text : dayLabel(day, frame.shiftDays, frame.recordedOn, frame.periods, frame.startTolerance) + text.slice(day.length);
}

/** The text with its day, if it is one, as the recording's. */
export function recordedText(text: string, frame: DemoFrame): string {
    const day = dayOf(text);
    return day === null ? text : labelDay(dayLabel(day, frame.shiftDays, frame.recordedOn, frame.periods, frame.startTolerance), frame.recordedOn, frame.periods) + text.slice(day.length);
}

/** The value with every day on the recording's calendar. The days of a past crisis are already there. */
export function recordedDays<T>(value: T, frame: DemoFrame): T {
    const move = (node: unknown): unknown => {
        if (typeof node === 'string') return recordedText(node, frame);
        if (Array.isArray(node)) return node.map(move);
        if (node !== null && typeof node === 'object') return Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, HISTORIC_FIELDS.has(name) ? entry : move(entry)]));
        return node;
    };
    return move(value) as T;
}

/** The body with its days as labels, its object keys sorted and its lists of ids (`…_ids`) sorted: in any other list the order counts. */
function meaning(value: unknown, frame: DemoFrame, field = ''): unknown {
    if (typeof value === 'string') return labelText(value, frame);
    if (Array.isArray(value)) return field.endsWith('_ids') && value.every((entry) => typeof entry === 'number') ? [...value].sort((a, b) => a - b) : value.map((entry) => meaning(entry, frame));
    if (value !== null && typeof value === 'object') {
        return Object.fromEntries(
            Object.entries(value)
                .filter(([name, entry]) => entry !== undefined && !DRAWING_ONLY.has(name))
                .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
                .map(([name, entry]) => [name, HISTORIC_FIELDS.has(name) ? entry : meaning(entry, frame, name)]),
        );
    }
    return value;
}

/** The name of the answer to a request. */
export function questionKey(request: DemoRequest, frame: DemoFrame): string {
    const {pathname, searchParams} = new URL(request.url, 'http://demo.invalid');
    const query = [...searchParams.entries()].filter(([name]) => !DRAWING_ONLY.has(name)).map(([name, value]) => `${name}=${labelText(value, frame)}`);
    return `${request.method.toUpperCase()} ${pathname} ${JSON.stringify([query.sort(), meaning(request.body ?? null, frame)])}`;
}

/** The days taken for a period's start without being the recorded one: `<field>: <period> <days>`. None without a tolerance. */
export function requestDrifts(request: DemoRequest, frame: DemoFrame): string[] {
    const look = (value: unknown, field = ''): string[] => {
        if (typeof value === 'string') {
            const day = dayOf(value);
            const drift = day === null ? null : periodDrift(day, frame.shiftDays, frame.recordedOn, frame.periods, frame.startTolerance);
            return drift === null || drift.days === 0 ? [] : [`${field}: ${drift.period} ${drift.days > 0 ? '+' : ''}${drift.days}`];
        }
        if (Array.isArray(value)) return value.flatMap((entry) => look(entry, field));
        if (value !== null && typeof value === 'object') return Object.entries(value).flatMap(([name, entry]) => (HISTORIC_FIELDS.has(name) ? [] : look(entry, name)));
        return [];
    };
    const {searchParams} = new URL(request.url, 'http://demo.invalid');
    return [...new Set([...[...searchParams.entries()].flatMap(([name, value]) => look(value, name)), ...look(request.body)])];
}
