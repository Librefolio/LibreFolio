// @vitest-environment jsdom
/**
 * resolutionSyncTimer: the debounce every chart puts between a zoom and the redraw at the resolution that fits.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {createResolutionSyncTimer, RESOLUTION_SYNC_DELAY_MS} from './resolutionSyncTimer';

describe('createResolutionSyncTimer', () => {
    beforeEach(() => vi.useFakeTimers());
    afterEach(() => vi.useRealTimers());

    it('runs the sync once, after the delay of the last call', () => {
        const sync = vi.fn();
        const timer = createResolutionSyncTimer(sync);
        timer.schedule();
        vi.advanceTimersByTime(RESOLUTION_SYNC_DELAY_MS - 1);
        timer.schedule();
        vi.advanceTimersByTime(RESOLUTION_SYNC_DELAY_MS - 1);
        expect(sync).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1);
        expect(sync).toHaveBeenCalledTimes(1);
    });

    it('waits again after it has run', () => {
        const sync = vi.fn();
        const timer = createResolutionSyncTimer(sync, 50);
        timer.schedule();
        vi.advanceTimersByTime(50);
        timer.schedule();
        vi.advanceTimersByTime(50);
        expect(sync).toHaveBeenCalledTimes(2);
    });

    it('drops a wait that has not run when cancelled, and a cancel with nothing waiting is harmless', () => {
        const sync = vi.fn();
        const timer = createResolutionSyncTimer(sync);
        timer.cancel();
        timer.schedule();
        timer.cancel();
        vi.advanceTimersByTime(RESOLUTION_SYNC_DELAY_MS * 2);
        expect(sync).not.toHaveBeenCalled();
    });

    it('keeps the 200 ms the charts have always waited', () => {
        expect(RESOLUTION_SYNC_DELAY_MS).toBe(200);
    });
});
