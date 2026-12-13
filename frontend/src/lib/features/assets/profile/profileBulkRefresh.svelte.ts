/**
 * profileBulkRefresh.svelte.ts — the state of the «Arricchitori» section (87 A5, B7): which of the assets handed over
 * have enrichers, and how their one refresh goes. It outlives the window's content: closing the window leaves the read
 * going, and opening it again finds it where it is.
 *
 * - `status`: `idle`, `loading` (who has enrichers), `ready`, `unknown` (that read failed);
 * - `run`: `idle`, `running`, `done` (with `results`), `serverRunning` (the wait ended first), `failed`;
 * - `start` while it is still finding who has enrichers waits for the answer and starts then (87 B7: the window's one
 *   Start may come first);
 * - `after` (87 B7): called when a run ends, whatever its end, so the page that shows the profile reads it again;
 * - `codes` (RA-1): the enrichers of those assets, each once, in the order of their bindings;
 * - `start`'s `timeoutMs` (RA-1): the wait for that read's answer, else the store's own.
 */
import {refreshProfiles} from './profileRefresh';
import {enrichersByAsset} from './profileEnrichers';
import type {ProfileRefreshResult} from './profileStore';

type Translate = (key: string, values?: Record<string, string | number>) => string;

export interface ProfileBulkRefreshStart {
    timeoutMs?: number;
}

/** A Start that has to wait, as it was asked. */
type PendingStart = {translate: Translate; options?: ProfileBulkRefreshStart};

export interface ProfileBulkRefreshOptions {
    /** Called when a run ends, with the assets it read. */
    after?: (assetIds: number[]) => unknown;
}

export function createProfileBulkRefresh({after}: ProfileBulkRefreshOptions = {}) {
    let status = $state<'idle' | 'loading' | 'ready' | 'unknown'>('idle');
    let withEnrichers = $state<number[]>([]);
    let codes = $state<string[]>([]);
    let run = $state<'idle' | 'running' | 'done' | 'serverRunning' | 'failed'>('idle');
    let results = $state<ProfileRefreshResult[]>([]);
    let generation = 0;
    /** A Start that came while the section was still finding who has enrichers: it starts once that is known. */
    let pending: PendingStart | null = null;

    /** The waiting Start, handed over once. A function of its own: `open` empties `pending` itself, and a Start fills it
     * while `open` is still reading. */
    function takePending(): PendingStart | null {
        const waiting = pending;
        pending = null;
        return waiting;
    }

    /** The window opened on these assets: find those with enrichers. A read under way is left alone, and shown. */
    async function open(assetIds: number[]): Promise<void> {
        if (run === 'running') return;
        const mine = ++generation;
        run = 'idle';
        results = [];
        pending = null;
        status = 'loading';
        try {
            const found = await enrichersByAsset(assetIds);
            if (mine !== generation) return;
            withEnrichers = found.map((asset) => asset.id);
            codes = [...new Set(found.flatMap((asset) => asset.codes))];
            status = 'ready';
        } catch {
            if (mine !== generation) return;
            withEnrichers = [];
            codes = [];
            status = 'unknown';
        }
        const waiting = takePending();
        if (waiting) await start(waiting.translate, waiting.options);
    }

    async function start(translate: Translate, options?: ProfileBulkRefreshStart): Promise<void> {
        if (status === 'loading') {
            pending = {translate, options};
            return;
        }
        if (run === 'running' || status !== 'ready' || !withEnrichers.length) return;
        run = 'running';
        results = [];
        const ids = [...withEnrichers];
        const answer = await refreshProfiles(ids, translate, options);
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
        get codes() {
            return codes;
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
