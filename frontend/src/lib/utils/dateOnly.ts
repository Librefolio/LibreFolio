/**
 * Calendar-day arithmetic for `YYYY-MM-DD` strings.
 *
 * ## Why this exists
 *
 * A date-only value has **no time zone**. `2024-12-31` is a day on a calendar, not
 * an instant, and the moment it is treated as one the answer starts depending on
 * where the user is sitting.
 *
 * That is exactly what went wrong in `ScheduledInvestmentEditor`, which did:
 *
 * ```ts
 * const d = new Date(iso + 'T00:00:00');   // midnight LOCAL
 * d.setDate(d.getDate() + days);
 * return d.toISOString().slice(0, 10);     // ...re-projected into UTC
 * ```
 *
 * East of Greenwich, local midnight is the *previous* day in UTC, so the final
 * `slice` hands back a day that is one behind. Measured under `TZ=Europe/Rome`:
 *
 * | call | returned | expected |
 * |---|---|---|
 * | `addDays('2024-12-31', +1)` | `2024-12-31` | `2025-01-01` |
 * | `addDays('2024-03-15', -1)` | `2024-03-13` | `2024-03-14` |
 *
 * The second row is the nastier one: a single step backwards moved **two** days,
 * because the DST-free offset and the projection stack. Under `TZ=UTC` — which is
 * what a CI container usually runs — every one of these is correct, so the bug is
 * invisible to a test suite that never leaves Greenwich.
 *
 * ## The rule
 *
 * Stay inside the calendar-day domain from beginning to end. These helpers do the
 * arithmetic in UTC, where a "day" is exactly 24 hours and no offset is ever
 * applied, and never mix in a local-time reading.
 *
 * The one function that *must* read local time is {@link todayIso}: "today" is a
 * question about the user's calendar, not Greenwich's. `new Date().toISOString()`
 * gets that wrong too — at 00:30 in Rome it answers *yesterday*.
 */

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** Parse `YYYY-MM-DD` into a UTC-midnight Date. Throws on anything else. */
function parseUtc(isoDate: string): Date {
    if (!ISO_DATE.test(isoDate)) {
        throw new RangeError(`expected a YYYY-MM-DD date, got ${JSON.stringify(isoDate)}`);
    }
    const d = new Date(`${isoDate}T00:00:00Z`);
    if (Number.isNaN(d.getTime())) {
        throw new RangeError(`not a real calendar date: ${isoDate}`);
    }
    // `Date` silently normalises a day that does not exist — 2023-02-30 becomes
    // 2 March — which would turn a typo into a plausible-looking wrong answer
    // instead of an error. The round trip is the only way to tell them apart.
    if (formatUtc(d) !== isoDate) {
        throw new RangeError(`not a real calendar date: ${isoDate}`);
    }
    return d;
}

/** Format a UTC Date back to `YYYY-MM-DD`. */
function formatUtc(d: Date): string {
    return d.toISOString().slice(0, 10);
}

/**
 * Format a Date as `YYYY-MM-DD` on the *user's* calendar, not in UTC.
 *
 * `toISOString().slice(0, 10)` is the tempting one-liner and it is wrong for
 * anyone east of Greenwich: at 00:30 in Rome it still answers with yesterday.
 * The two readings agree for 22 hours a day, which is exactly what makes the
 * bug survive — it is invisible unless you look at the wrong hour, or freeze
 * the clock on purpose.
 */
export function localIso(d: Date): string {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

/** Today, on the *user's* calendar. */
export function todayIso(): string {
    return localIso(new Date());
}

/** `isoDate` shifted by `days`, which may be negative. */
export function addDays(isoDate: string, days: number): string {
    const d = parseUtc(isoDate);
    d.setUTCDate(d.getUTCDate() + days);
    return formatUtc(d);
}

/**
 * `isoDate` shifted by `months`, which may be negative.
 *
 * Overflow follows the platform's own rule and is left deliberately unsmoothed:
 * 31 January plus one month is 2 or 3 March, not 28/29 February. Callers that
 * need clamping should say so at the call site, where the intent is visible —
 * silently clamping here would make "add a month twice" and "add two months"
 * disagree.
 */
export function addMonths(isoDate: string, months: number): string {
    const d = parseUtc(isoDate);
    d.setUTCMonth(d.getUTCMonth() + months);
    return formatUtc(d);
}

/**
 * Milliseconds of UTC midnight of a year, a month index (0 = January) and a day, rolling over as `Date.UTC` does. `Date.UTC`
 * reads a year from 0 to 99 as 1900 to 1999, so a date typed in the year 24 would sit a century off in any chart that does
 * calendar arithmetic on it; setting the year on its own takes it as it is.
 */
export function utcMs(year: number, monthIndex: number, day: number): number {
    const date = new Date(0);
    date.setUTCFullYear(year, monthIndex, day);
    return date.getTime();
}

const DAY_MS = 86_400_000;

/**
 * UTC-midnight milliseconds of the day written `YYYY-MM-DD`. A part that is not a number gives `NaN`, never the epoch,
 * so the caller can test it. Unlike {@link addDays}, nothing is validated or thrown: this is for chart arithmetic on
 * days the backend sent.
 */
export function isoToUtcMs(isoDate: string): number {
    const [year, month, day] = isoDate.split('-').map(Number);
    if (!Number.isFinite(year) || !Number.isFinite(month) || !Number.isFinite(day)) return Number.NaN;
    return utcMs(year, month - 1, day);
}

/** The `YYYY-MM-DD` of a UTC-midnight millisecond, the inverse of {@link isoToUtcMs}; the year is written on four digits. */
export function utcMsToIso(ms: number): string {
    const date = new Date(ms);
    const year = String(date.getUTCFullYear()).padStart(4, '0');
    const month = String(date.getUTCMonth() + 1).padStart(2, '0');
    const day = String(date.getUTCDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

/** The UTC-midnight `Date` of a day written `YYYY-MM-DD`, unvalidated like {@link isoToUtcMs}: for chart and cache loops. */
export function utcDate(isoDate: string): Date {
    return new Date(isoToUtcMs(isoDate));
}

/** The `YYYY-MM-DD` of the UTC day of a `Date`, the inverse of {@link utcDate}. */
export function utcDateToIso(date: Date): string {
    return utcMsToIso(date.getTime());
}

/** A new `Date`, `days` UTC days after `date`; the `Date` form of {@link addDays}. */
export function addUtcDays(date: Date, days: number): Date {
    const result = new Date(date.getTime());
    result.setUTCDate(result.getUTCDate() + days);
    return result;
}

/** Whole days since 1970-01-01 of an ISO date; the time of a datetime is ignored. */
export function isoDayNumber(isoDate: string): number {
    return Math.round(isoToUtcMs(isoDate.slice(0, 10)) / DAY_MS);
}

/** The `YYYY-MM-DD` of a day number, the inverse of {@link isoDayNumber}. */
export function isoOfDayNumber(day: number): string {
    return utcMsToIso(day * DAY_MS);
}

/** Whole days from `start` to `end`; negative when `end` precedes `start`. */
export function daysBetween(start: string, end: string): number {
    const ms = parseUtc(end).getTime() - parseUtc(start).getTime();
    return Math.round(ms / 86_400_000);
}

/** The day halfway between the two, rounded down towards `start`. */
export function midpointDate(start: string, end: string): string {
    return addDays(start, Math.floor(daysBetween(start, end) / 2));
}
