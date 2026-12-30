/**
 * Tells an open page when the day may have changed: at local midnight, and when the page is seen again after a while.
 *
 * It does not say that the day changed: who listens compares its own dates with today's, which costs nothing.
 *
 * No timer is trusted for hours: a machine that sleeps stops them, and wakes with the time still to run. The clock is
 * looked at every minute, and at midnight. A page nobody sees asks for nothing: it is told when it is seen.
 *
 * @module utils/dayWatch
 */

const LOOK_EVERY_MS = 60_000;

const listeners = new Set<() => void>();
let timer: ReturnType<typeof setTimeout> | undefined;

function untilMidnight(): number {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1).getTime() - now.getTime();
}

function arm(): void {
    timer = setTimeout(
        () => {
            arm();
            look();
        },
        Math.min(LOOK_EVERY_MS, untilMidnight()),
    );
}

function look(): void {
    if (document.visibilityState === 'hidden') return;
    for (const listener of [...listeners]) listener();
}

/** Calls `listener` whenever the day may have changed under the page; returns the function that stops it. Browser only. */
export function onDayCheck(listener: () => void): () => void {
    if (listeners.size === 0) {
        document.addEventListener('visibilitychange', look);
        window.addEventListener('focus', look);
        arm();
    }
    listeners.add(listener);
    return () => {
        if (!listeners.delete(listener) || listeners.size > 0) return;
        document.removeEventListener('visibilitychange', look);
        window.removeEventListener('focus', look);
        clearTimeout(timer);
    };
}
