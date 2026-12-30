/**
 * The demo's clock: the page's `Date`, whose day is always the one of the recording.
 *
 * About a hundred lines of the app read the time directly (`new Date()`, `Date.now()`), so the clock itself is replaced,
 * before the app starts. The app reads it in two ways, and the demo answers each in its own:
 *
 * - `new Date()` is a calendar: the recording's day at the visitor's hour. A tab left open past midnight, or shown again
 *   days later, is still on that day: any other has no answers recorded.
 * - `Date.now()` is a stopwatch: late by one constant for the page's life. Put back at midnight, it would say that the
 *   last tap is yet to come, and the next one would be ignored.
 *
 * They part at the first midnight. The few charts that draw «now» from `Date.now()` go on by the days passed.
 *
 * @module features/demo/demoClock
 */

/** The lag as milliseconds, taken on the visitor's calendar: across a change of the legal hour the day is still the right one. */
export function lagMs(RealDate: DateConstructor, lagDays: number): number {
    const now = RealDate.now();
    const late = new RealDate(now);
    late.setDate(late.getDate() - lagDays);
    return now - late.getTime();
}

/** A `Date` that differs from the real one only when it is asked what time it is: `day` is «today», as YYYY-MM-DD. */
export function lateDate(RealDate: DateConstructor, lag: number, day: string): DateConstructor {
    const now = () => RealDate.now() - lag;
    const [year, month, date] = day.split('-').map(Number);
    const today = () => new RealDate(RealDate.now()).setFullYear(year, month - 1, date);
    return new Proxy(RealDate, {
        construct: (target, args, newTarget) => Reflect.construct(target, args.length === 0 ? [today()] : args, newTarget) as Date,
        apply: (target) => new target(today()).toString(),
        get: (target, key, receiver) => (key === 'now' ? now : Reflect.get(target, key, receiver)),
    });
}
