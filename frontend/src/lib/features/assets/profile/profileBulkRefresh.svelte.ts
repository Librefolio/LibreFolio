/**
 * profileBulkRefresh.svelte.ts — the state of the «Arricchitori» section (87 A5, B7): which of the assets handed over
 * have enrichers, and how their one refresh goes. It outlives the window's content: closing the window leaves the read
 * going, and opening it again finds it where it is.
 *
 * - `status`: `idle`, `loading` (who has enrichers), `ready`, `unknown` (that read failed);
 * - `run`: `idle`, `running`, `done` (with `results`), `serverRunning` (the wait ended first), `failed`;
 * - `start` while it is still finding who has enrichers waits for the answer and starts then (87 B7: the window's one
 *   Start may come first);
 * - `after` (87 B7): called when a run ends, whatever its end, so the page that shows the profile reads it again.
 */
import {refreshProfiles} from './profileRefresh';
import {assetsWithEnrichers} from './profileEnrichers';
import type {ProfileRefreshResult} from './profileStore';

type Translate = (key: string, values?: Record<string, string | number>) => string;

export interface ProfileBulkRefreshOptions {
    /** Called when a run ends, with the assets it read. */
    after?: (assetIds: number[]) => unknown;
}

export function createProfileBulkRefresh({after}: ProfileBulkRefreshOptions = {}) {
    let status = $state<'idle' | 'loading' | 'ready' | 'unknown'>('idle');
    let withEnrichers = $state<number[]>([]);
    let run = $state<'idle' | 'running' | 'done' | 'serverRunning' | 'failed'>('idle');
    let results = $state<ProfileRefreshResult[]>([]);
    let generation = 0;
    /** A Start that came while the section was still finding who has enrichers: it starts once that is known. */
    let pending: Translate | null = null;

    /** The window opened on these assets: find those with enrichers. A read under way is left alone, and shown. */
    async function open(assetIds: number[]): Promise<void> {
        if (run === 'running') return;
        const mine = ++generation;
        run = 'idle';
        results = [];
        pending = null;
        status = 'loading';
        try {
            const found = await assetsWithEnrichers(assetIds);
            if (mine !== generation) return;
            withEnrichers = found;
            status = 'ready';
        } catch {
            if (mine === generation) status = 'unknown';
        }
        if (mine !== generation) return;
        const waiting = pending;
        pending = null;
        if (waiting) await start(waiting);
    }

    async function start(translate: Translate): Promise<void> {
        if (status === 'loading') {
            pending = translate;
            return;
        }
        if (run === 'running' || status !== 'ready' || !withEnrichers.length) return;
        run = 'running';
        results = [];
        const ids = [...withEnrichers];
        const answer = await refreshProfiles(ids, translate);
        if (answer.kind === 'done') results = answer.results;
        run = answer.kind === 'done' ? 'done' : answer.kind === 'running' ? 'serverRunning' : 'failed';
        await after?.(ids);
    }

    return {
        get status() {
            return status;
        },
        get assetIds() {
            return withEnrichers;
        },
        get run() {
            return run;
        },
        get results() {
            return results;
        },
        open,
        start,
    };
}

export type ProfileBulkRefresh = ReturnType<typeof createProfileBulkRefresh>;
