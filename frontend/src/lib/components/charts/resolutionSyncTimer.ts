/**
 * The wait that follows a zoom: a chart redraws at the resolution that fits its window once the gesture has settled, not at
 * every tick of it. The lot charts and the dashboard's history charts each wrote this timer by hand.
 *
 * @module components/charts/resolutionSyncTimer
 */
import {debounce} from '$lib/utils/core/debounce';

/** How long after the last zoom event the chart looks again for the resolution that fits its window. */
export const RESOLUTION_SYNC_DELAY_MS = 200;

export interface ResolutionSyncTimer {
    /** (Re)start the wait: only the last call within the delay runs `sync`. */
    schedule(): void;
    /** Drop a wait that has not run yet (the chart is going away, or its data was replaced). */
    cancel(): void;
}

/** A debounce for `sync`: a burst of zoom events runs it once, `delayMs` after the last one. */
export function createResolutionSyncTimer(sync: () => void, delayMs: number = RESOLUTION_SYNC_DELAY_MS): ResolutionSyncTimer {
    const run = debounce(() => sync(), delayMs);
    return {schedule: () => run(), cancel: run.cancel};
}
