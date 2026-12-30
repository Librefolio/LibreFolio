// @vitest-environment jsdom
/** dayWatch: who listens is called when the day may have changed under an open page — at midnight, and when it is seen again. */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {onDayCheck} from './dayWatch';

let visibility: DocumentVisibilityState = 'visible';
const stops: Array<() => void> = [];
function listen() {
    const check = vi.fn();
    stops.push(onDayCheck(check));
    return check;
}
function show(state: DocumentVisibilityState) {
    visibility = state;
    document.dispatchEvent(new Event('visibilitychange'));
}

beforeEach(() => {
    vi.useFakeTimers();
    visibility = 'visible';
    vi.spyOn(document, 'visibilityState', 'get').mockImplementation(() => visibility);
});
afterEach(() => {
    for (const stop of stops.splice(0)) stop();
    vi.useRealTimers();
    vi.restoreAllMocks();
});

describe('onDayCheck', () => {
    it('calls at local midnight, not a minute later', () => {
        vi.setSystemTime(new Date(2026, 11, 29, 23, 59, 40));
        const check = listen();
        vi.advanceTimersByTime(19_000);
        expect(check).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1_500);
        expect(check).toHaveBeenCalledTimes(1);
    });

    it('looks at the clock every minute, so a machine that slept through midnight is not waited for', () => {
        vi.setSystemTime(new Date(2026, 11, 29, 14, 0, 0));
        const check = listen();
        vi.setSystemTime(new Date(2026, 11, 30, 9, 0, 0)); // the sleep: hours pass, and no timer runs
        vi.advanceTimersByTime(60_000);
        expect(check).toHaveBeenCalledTimes(1);
    });

    it('calls when the page is seen again, and when its window is chosen', () => {
        const check = listen();
        show('hidden');
        expect(check).not.toHaveBeenCalled();
        show('visible');
        expect(check).toHaveBeenCalledTimes(1);
        window.dispatchEvent(new Event('focus'));
        expect(check).toHaveBeenCalledTimes(2);
    });

    it('a page nobody sees asks for nothing', () => {
        const check = listen();
        show('hidden');
        vi.advanceTimersByTime(48 * 3_600_000);
        expect(check).not.toHaveBeenCalled();
    });

    it('who stops is not called again, and with nobody left no timer runs', () => {
        const first = listen();
        const second = listen();
        stops[0]();
        window.dispatchEvent(new Event('focus'));
        expect(first).not.toHaveBeenCalled();
        expect(second).toHaveBeenCalledTimes(1);
        stops[1]();
        window.dispatchEvent(new Event('focus'));
        expect(second).toHaveBeenCalledTimes(1);
        expect(vi.getTimerCount()).toBe(0);
    });
});
