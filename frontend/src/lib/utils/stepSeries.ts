/**
 * The one reader of the step series (Y5-3, D-P4 cure B).
 *
 * A series of the report, the lots and the positions is no longer one point per calendar day: it is one point per stretch
 * without news, and the point holds from its `date` to its `through`, both included. A day's value is the point whose
 * `date ≤ day ≤ through`. This module reads that shape for the charts, and is the only place that does.
 *
 * - `valueAt`, `alignAt`, `indexHoldingDay`, `nearestPoint`, `coveredRange`: find points by date. A binary search over the
 *   text of the dates, which the backend writes as `YYYY-MM-DD` with four digits for the year, so the text sorts as the
 *   calendar does (`0024-03-01` before `2024-03-01`).
 *
 * **The rule: never build an array of all the days of a range.** A date typed in the year 1 makes that array 740 000 long.
 * Every function here costs the steps (and the days it is given), never the days of the range.
 *
 * No financial quantity is computed here: a value is found, picked and handed over, never calculated. The only arithmetic
 * is on calendar days (`dateOnly`).
 *
 * @module utils/stepSeries
 */

import {addDays, daysBetween, localIso} from '$lib/utils/dateOnly';

/** The two days a point of a step series holds for. `through` ≥ `date`, and the next point's `date` is `through` + 1. */
export interface StepSpan {
    date: string;
    through: string;
}

/** A point of a line of true values, such as the history's MWRR (`mwrr_line`): no steps, the points as they arrive. */
export interface LinePoint {
    date: string;
    cumulative?: string | null;
}

/** The index of the last point whose `date` is on or before `day`, or -1. */
function lastStartingOnOrBefore<T extends {date: string}>(points: readonly T[], day: string): number {
    let low = 0;
    let high = points.length - 1;
    let found = -1;
    while (low <= high) {
        const middle = (low + high) >> 1;
        if (points[middle].date <= day) {
            found = middle;
            low = middle + 1;
        } else {
            high = middle - 1;
        }
    }
    return found;
}

/** The index of the last item whose `date` is on or before `day`; the first item when the day is before them all. For a chart's rows (one per date), whatever the steps behind them. */
export function indexHoldingDay(items: ReadonlyArray<{date: string}>, day: string): number {
    return Math.max(lastStartingOnOrBefore(items, day), 0);
}

/** The point holding `day` (`date ≤ day ≤ through`), or null before the series, after it and in a hole. */
export function valueAt<T extends StepSpan>(points: readonly T[], day: string): T | null {
    const index = lastStartingOnOrBefore(points, day);
    if (index < 0) return null;
    return points[index].through >= day ? points[index] : null;
}

/**
 * What `pick` reads from the point holding each of the given days, null where the series does not hold the day. The days
 * must be in ascending order. One walk over the points and the days (cost: their number, never the days between), the way
 * a chart that keeps arrays «one value per date» gets them from steps.
 */
export function alignAt<T extends StepSpan, V>(points: readonly T[], days: readonly string[], pick: (point: T) => V): Array<V | null> {
    const aligned: Array<V | null> = [];
    let index = 0;
    for (const day of days) {
        while (index < points.length && points[index].through < day) index += 1;
        aligned.push(index < points.length && points[index].date <= day ? pick(points[index]) : null);
    }
    return aligned;
}

/** The first day of the first point and the last day of the last: the days the series spans, holes included. */
export function coveredRange(points: readonly StepSpan[]): {start: string; end: string} | null {
    if (points.length === 0) return null;
    return {start: points[0].date, end: points[points.length - 1].through};
}

/**
 * The true point nearest to `day`, with its own date (the history's MWRR shows it as «MWRR at 31/03»). Halfway between two
 * points the earlier wins. Outside the line, the first or the last point. Null for an empty line.
 */
export function nearestPoint<T extends {date: string}>(line: readonly T[], day: string): T | null {
    if (line.length === 0) return null;
    const before = lastStartingOnOrBefore(line, day);
    if (before < 0) return line[0];
    if (before === line.length - 1 || line[before].date === day) return line[before];
    const after = line[before + 1];
    return daysBetween(line[before].date, day) <= daysBetween(day, after.date) ? line[before] : after;
}

/**
 * The calendar day a time axis value stands for. ECharts reads a `YYYY-MM-DD` as local midnight and hands its pointer
 * back as milliseconds, so the day is read on the local calendar, never through `toISOString()` (a day behind east of
 * Greenwich).
 *
 * **The tooltip of a step line needs it.** On a time axis ECharts shows the data point nearest to the pointer, so the
 * right half of a step shows the next step's value while the line says another. Measured with ECharts 6.0.0:
 * `xAxis.axisPointer.snap: false` makes the `updateAxisPointer` event carry the pointed day exactly, before the tooltip
 * formatter runs, while `params[0].axisValue` stays the nearest point's. A chart sets that option, keeps
 * `dayOfAxisValue(event.axesInfo[0].value)` and has its formatter read `valueAt` on that day.
 */
export function dayOfAxisValue(axisValue: number): string {
    return localIso(new Date(axisValue));
}

/**
 * Where the pointer of a step chart sits: the calendar day NEAREST to a time-axis millisecond (noon is the turning point), with the
 * millisecond of that day's local midnight, where the pointer line is drawn. The pointer never rests between two days (Y2 FB-2).
 */
export function snapToDay(axisValue: number): {day: string; ms: number} {
    const floor = dayOfAxisValue(axisValue);
    const floorMs = localMidnightMs(floor);
    const nextDay = addDays(floor, 1);
    const nextMs = localMidnightMs(nextDay);
    return axisValue - floorMs < nextMs - axisValue ? {day: floor, ms: floorMs} : {day: nextDay, ms: nextMs};
}

function localMidnightMs(day: string): number {
    const [year, month, date] = day.split('-').map(Number);
    return new Date(year, month - 1, date).getTime();
}
