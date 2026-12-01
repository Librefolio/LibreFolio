/**
 * profileRealign.svelte.ts — «Riallinea», the run that reads one asset's enrichers again and saves what changed (87 B4,
 * D-19, D-20): the header's button on the «Profilo» tab, and the one entry point for any other start of the same read.
 *
 * - `run(assetId, translate)`: `refreshProfile` (which tells the user how it went, with its toast and event), then the
 *   page's follow-up (`after`: read the tab and the enrichers' last read again), even when the refresh failed;
 * - `running(assetId)`: true for that asset until both are done; never for another asset, and the end of one asset's run
 *   leaves another asset's run running;
 * - a second `run` for an asset already running starts nothing (null).
 */
import {refreshProfile, type ProfileRefreshOutcome} from './profileRefresh';

type Translate = (key: string, values?: Record<string, string | number>) => string;

export function createProfileRealign(after: (assetId: number) => Promise<unknown>) {
    let runningFor = $state<number | null>(null);

    async function run(assetId: number, translate: Translate): Promise<ProfileRefreshOutcome | null> {
        if (runningFor === assetId) return null;
        runningFor = assetId;
        try {
            const outcome = await refreshProfile(assetId, translate);
            await after(assetId);
            return outcome;
        } finally {
            if (runningFor === assetId) runningFor = null;
        }
    }

    return {
        running: (assetId: number) => runningFor === assetId,
        run,
    };
}

export type ProfileRealign = ReturnType<typeof createProfileRealign>;
