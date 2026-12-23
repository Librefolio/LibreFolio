/**
 * The demo's clock: the page's `Date`, late by a fixed number of whole days.
 *
 * About a hundred lines of the app read the time directly (`new Date()`, `Date.now()`), so the clock itself is replaced,
 * before the app starts. The lag is one constant for the page's life: durations and animations do not change.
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

/** A `Date` that differs from the real one only when it is asked what time it is. */
export function lateDate(RealDate: DateConstructor, lag: number): DateConstructor {
    const now = () => RealDate.now() - lag;
    return new Proxy(RealDate, {
        construct: (target, args, newTarget) => Reflect.construct(target, args.length === 0 ? [now()] : args, newTarget) as Date,
        apply: (target) => new target(now()).toString(),
        get: (target, key, receiver) => (key === 'now' ? now : Reflect.get(target, key, receiver)),
    });
}
