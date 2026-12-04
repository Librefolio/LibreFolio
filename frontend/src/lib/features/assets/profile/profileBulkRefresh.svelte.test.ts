/**
 * profileBulkRefresh — the run of the «Arricchitori» section (87 A5, B7; RA-1), as the «Riallinea» window needs it:
 *
 *   - after `open`, `codes` is the union of the enrichers of its assets, in the order of their bindings, each once;
 *     none for assets without enrichers, or when who has some cannot be read;
 *   - the request limit given to `start` reaches `refreshProfiles`, also when Start comes while `open` is still
 *     finding who has enrichers; a Start without one gives none, whatever an earlier run had.
 *
 * What a run does with its answer is pinned through the windows (`ProfileRealignModal`, `AssetSyncModal`).
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({readAssets: vi.fn(), refreshProfiles: vi.fn(), refreshProfile: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {read_assets_bulk_api_v1_assets_get: mocks.readAssets}}));
vi.mock('./profileRefresh', () => ({refreshProfiles: mocks.refreshProfiles, refreshProfile: mocks.refreshProfile}));

import {createProfileBulkRefresh} from './profileBulkRefresh.svelte';

const translate = (key: string) => key;
const bound = (id: number, ...codes: string[]) => ({asset_id: id, enrichers: {config: Object.fromEntries(codes.map((code) => [code, {identifier_type: 'ISIN', identifier: 'X'}]))}});
/** The request limit `refreshProfiles` was given on its n-th call; `undefined`: none. */
const limitOf = (call: number): unknown => (mocks.refreshProfiles.mock.calls[call][2] as {timeoutMs?: number} | undefined)?.timeoutMs;

function deferred<T>() {
    let resolve!: (value: T) => void;
    const promise = new Promise<T>((done) => (resolve = done));
    return {promise, resolve};
}

beforeEach(() => {
    mocks.readAssets.mockReset().mockResolvedValue([bound(1, 'justetf')]);
    mocks.refreshProfiles.mockReset().mockResolvedValue({kind: 'done', results: []});
});

describe('the enrichers of the run (RA-1)', () => {
    it('are the union of those of its assets, in the order of their bindings, each once', async () => {
        mocks.readAssets.mockResolvedValue([bound(1, 'justetf', 'borsa_italiana'), bound(2, 'esma', 'justetf'), {asset_id: 3, enrichers: null}]);
        const run = createProfileBulkRefresh();
        expect(run.codes).toEqual([]);

        await run.open([1, 2, 3]);

        expect(run.codes).toEqual(['justetf', 'borsa_italiana', 'esma']);
        expect(run.assetIds).toEqual([1, 2]);
        expect(mocks.refreshProfiles, 'opening reads nothing from them').not.toHaveBeenCalled();
    });

    it('are none after opening on an asset without any', async () => {
        const run = createProfileBulkRefresh();
        await run.open([1]);
        expect(run.codes).toEqual(['justetf']);

        mocks.readAssets.mockResolvedValue([{asset_id: 2, enrichers: {config: {}}}]);
        await run.open([2]);

        expect(run.status).toBe('ready');
        expect(run.codes).toEqual([]);
    });

    it('are none when who has some cannot be read', async () => {
        mocks.readAssets.mockRejectedValue(new Error('invented: the read failed'));
        const run = createProfileBulkRefresh();

        await run.open([1]);

        expect(run.status).toBe('unknown');
        expect(run.codes).toEqual([]);
    });
});

describe('the request limit of a Start (RA-1)', () => {
    it('reaches the refresh', async () => {
        const run = createProfileBulkRefresh();
        await run.open([1]);

        await run.start(translate, {timeoutMs: 305_000});

        expect(mocks.refreshProfiles).toHaveBeenCalledTimes(1);
        expect(mocks.refreshProfiles.mock.calls[0][0]).toEqual([1]);
        expect(limitOf(0)).toBe(305_000);
    });

    it('is kept for a Start that came while it was still finding who has enrichers', async () => {
        const who = deferred<unknown>();
        mocks.readAssets.mockReturnValue(who.promise);
        const run = createProfileBulkRefresh();
        const opening = run.open([1]);
        const starting = run.start(translate, {timeoutMs: 605_000});
        expect(mocks.refreshProfiles).not.toHaveBeenCalled();

        who.resolve([bound(1, 'justetf')]);
        await Promise.all([opening, starting]);

        expect(mocks.refreshProfiles).toHaveBeenCalledTimes(1);
        expect(limitOf(0)).toBe(605_000);
        expect(run.run).toBe('done');
    });

    it('is its own: a later Start without one gives none', async () => {
        const run = createProfileBulkRefresh();
        await run.open([1]);
        await run.start(translate, {timeoutMs: 305_000});

        await run.open([1]);
        await run.start(translate);

        expect(mocks.refreshProfiles).toHaveBeenCalledTimes(2);
        expect(limitOf(1)).toBeUndefined();
    });
});
