/**
 * profileRealign.svelte.ts — «Riallinea», the run that reads one asset's enrichers again and saves what changed (87 B4,
 * D-19, D-20): the header's button on the «Profilo» tab, and the one entry point for any other start of the same read.
 *
 * - `run(assetId, translate)`: `refreshProfile` (which tells the user how it went, with its toast and event), then the
 *   page's follow-up (`after`: read the tab and the enrichers' last read again), even when the refresh failed;
 * - `running(assetId)`: true for that asset until both are done; never for another asset, and the end of one asset's run
 *   leaves another asset's run running (several assets at once, 87 B7);
 * - a second `run` for an asset already running starts nothing (null);
 * - `profileRealign` (87 B7): the one run of the app, for the reads nobody watches in a window — after a save of the
 *   enrichers, from the asset page or from the list. A page hears its end through `onRealigned` and sees it `running`;
 * - `afterSave` (87 B5): the run the page starts right after a save of the enrichers. The server joins it to its own read
 *   after the save when that read is still running in the same process, and serves it from the read cache otherwise; so
 *   its notice never counts the voices written (`refreshProfile`).
 */
import {refreshProfile, type ProfileRefreshOutcome} from './profileRefresh';

type Translate = (key: string, values?: Record<string, string | number>) => string;

export function createProfileRealign(after: (assetId: number) => Promise<unknown>) {
    /** The assets whose run is under way: one run per asset, several assets at once (87 B7, saves from the list). */
    let runningFor = $state<number[]>([]);

    async function run(assetId: number, translate: Translate, {afterSave = false}: {afterSave?: boolean} = {}): Promise<ProfileRefreshOutcome | null> {
        if (runningFor.includes(assetId)) return null;
        runningFor = [...runningFor, assetId];
        try {
            const outcome = await refreshProfile(assetId, translate, {afterSave});
            await after(assetId);
            return outcome;
        } finally {
            runningFor = runningFor.filter((id) => id !== assetId);
        }
    }

    return {
        running: (assetId: number) => runningFor.includes(assetId),
        run,
    };
}

export type ProfileRealign = ReturnType<typeof createProfileRealign>;

type RealignListener = (assetId: number) => unknown;
const listeners = new Set<RealignListener>();

/** Hear the end of every run of `profileRealign`, with its asset; the cleanup stops hearing. */
export function onRealigned(listener: RealignListener): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
}

/** The one run of the app (87 B7): every page that listens reads again when it ends. */
export const profileRealign = createProfileRealign(async (assetId) => {
    await Promise.all([...listeners].map((listener) => listener(assetId)));
});
