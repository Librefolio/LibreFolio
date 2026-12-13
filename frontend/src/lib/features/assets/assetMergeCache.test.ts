/**
 * assetMergeCache (87 B6): after a merge the browser forgets both assets — the source is gone, the survivor changed
 * identity and received the source's profile voices (the server moves them) — from the shared asset cache and from the
 * profile memory, so the survivor's «Profilo» tab reads again.
 *
 * Pinned:
 * - both ids leave the shared asset cache (`invalidateAfterMutation`);
 * - both ids' profile reads are forgotten: the next read asks the server again;
 * - a third asset's profile reads are left alone.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({
    api: {
        query_profile_api_v1_assets_profile_query_post: vi.fn(),
    },
    invalidateAfterMutation: vi.fn(),
}));
vi.mock('$lib/api', () => ({zodiosApi: mocks.api}));
vi.mock('$lib/stores/reference/assetStore', () => ({invalidateAfterMutation: mocks.invalidateAfterMutation}));

import {clearProfileMemory, readAssetProfile} from './profile/profileStore';
import {forgetMergedAssets} from './assetMergeCache';

const queryCall = mocks.api.query_profile_api_v1_assets_profile_query_post;
const RANGE = {start: '2026-01-01', end: '2026-12-02'};

function asked(assetId: number): number {
    return queryCall.mock.calls.filter(([items]) => (items as Array<{asset_id: number}>)[0]?.asset_id === assetId).length;
}

beforeEach(() => {
    clearProfileMemory();
    vi.clearAllMocks();
    queryCall.mockImplementation(async (items: Array<{asset_id: number}>) => ({as_of: '2026-12-02T08:00:00Z', items: [{asset_id: items[0].asset_id, voices: {}, changes: null, error: null}]}));
});

describe('after a merge', () => {
    it('drops both assets from the shared asset cache', () => {
        forgetMergedAssets(3, 5);

        expect(mocks.invalidateAfterMutation).toHaveBeenCalledWith(3);
        expect(mocks.invalidateAfterMutation).toHaveBeenCalledWith(5);
    });

    it('forgets both assets’ profile reads and leaves the others', async () => {
        for (const id of [3, 5, 9]) await readAssetProfile(id, RANGE);

        forgetMergedAssets(3, 5);
        for (const id of [3, 5, 9]) await readAssetProfile(id, RANGE);

        expect(asked(3)).toBe(2);
        expect(asked(5)).toBe(2);
        expect(asked(9)).toBe(1);
    });
});
