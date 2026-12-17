/**
 * debounce — run a function once a burst of calls has gone quiet.
 *
 * Each call restarts the wait, and the last call's arguments are the ones used:
 *
 *   const save = debounce((value: string) => store(value), 300);
 *   save('a');
 *   save('ab'); // only store('ab') runs, 300 ms later
 *
 * `cancel()` drops the pending call (the component is going away, or there is nothing left to do); `flush()` runs it at
 * once instead of waiting. `after(delayMs, …)` is a call with its own wait that takes the same pending slot, for a
 * caller whose two triggers must replace each other.
 *
 * @module utils/core/debounce
 */
import {clearTimer} from './clearTimer';

export interface Debounced<A extends unknown[]> {
    (...args: A): void;
    /** Like a call, waiting `delayMs` instead of the debounce's own delay. */
    after(delayMs: number, ...args: A): void;
    /** Drop the pending call; no-op with none. */
    cancel(): void;
    /** Run the pending call now; no-op with none. */
    flush(): void;
}

export function debounce<A extends unknown[]>(fn: (...args: A) => void, delayMs: number): Debounced<A> {
    let timer: ReturnType<typeof setTimeout> | null = null;
    let pending: A | null = null;

    function cancel() {
        timer = clearTimer(timer);
        pending = null;
    }

    function flush() {
        const args = pending;
        cancel();
        // Cleared before the run, so `fn` may schedule the next one.
        if (args) fn(...args);
    }

    function after(ms: number, ...args: A) {
        cancel();
        pending = args;
        timer = setTimeout(flush, ms);
    }

    return Object.assign((...args: A) => after(delayMs, ...args), {after, cancel, flush});
}
