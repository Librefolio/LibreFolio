/**
 * Keeps Svelte's own bookkeeping timer off a fake clock, so `vi.getTimerCount()` counts only the component's timers.
 *
 * Since svelte 5.56.10 a delegated event schedules one zero-delay timer that drops Svelte's reference to that event, so a
 * removed subtree is not kept in memory (`internal/client/dom/elements/events.js`). No component can cancel it, and it
 * is not its deferred work. Call this right after `vi.useFakeTimers()`: that one callback runs on the real clock, as it
 * does in the app; every other timer stays on the fake one. `vi.useRealTimers()` undoes it.
 *
 * The callback is recognised by what it writes. If Svelte changes it, nothing is exempted any more and the timer-count
 * assertions turn red again: this can hide no timer of ours.
 */
const realSetTimeout = globalThis.setTimeout;

export function keepSvelteEventTimerOffTheFakeClock(): void {
    const fakeSetTimeout = globalThis.setTimeout;
    const route = (handler: TimerHandler, delay?: number, ...args: unknown[]) => {
        const isSvelteEventRelease = typeof handler === 'function' && !delay && String(handler).includes('last_propagated_event');
        return (isSvelteEventRelease ? realSetTimeout : fakeSetTimeout)(handler, delay, ...args);
    };
    // The marks of the fake function go with it: `vi.useRealTimers()` reads them to put the real one back, and
    // testing-library reads them to see that the clock is faked.
    globalThis.setTimeout = Object.assign(route, fakeSetTimeout) as unknown as typeof setTimeout;
}
