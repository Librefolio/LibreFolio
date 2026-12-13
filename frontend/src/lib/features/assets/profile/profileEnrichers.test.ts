/**
 * profileEnrichers (87 B7): which assets have enrichers, asked once for a list, and the read of one asset's enrichers
 * that a price sync of that asset starts with it (the card's and the row's Sync of the Asset page).
 *
 * Pinned:
 * - an asset has enrichers when its binding lists at least one; the ids travel a hundred at a time;
 * - a sync of one asset reads its enrichers only when it has some (`refreshProfile`, with its notice); without, it says
 *   nothing and calls nothing; when it cannot tell, it says nothing either.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({
    readAssets: vi.fn(),
    refreshProfile: vi.fn(),
}));
vi.mock('$lib/api', () => ({zodiosApi: {read_assets_bulk_api_v1_assets_get: mocks.readAssets}}));
vi.mock('./profileRefresh', () => ({refreshProfile: mocks.refreshProfile}));

import {assetsWithEnrichers, refreshIfEnriched} from './profileEnrichers';

const translate = (key: string) => key;
const bound = (id: number) => ({asset_id: id, enrichers: {config: {justetf: {identifier_type: 'ISIN', identifier: 'X'}}}});

beforeEach(() => {
    vi.clearAllMocks();
});

describe('assetsWithEnrichers', () => {
    it('keeps the assets whose binding lists an enricher', async () => {
        mocks.readAssets.mockResolvedValue([bound(1), {asset_id: 2, enrichers: null}, {asset_id: 3, enrichers: {config: {}}}]);
        await expect(assetsWithEnrichers([1, 2, 3, 1])).resolves.toEqual([1]);
        expect(mocks.readAssets).toHaveBeenCalledWith({queries: {asset_ids: [1, 2, 3]}});
    });

    it('asks a hundred ids at a time', async () => {
        const ids = Array.from({length: 150}, (_, index) => index + 1);
        mocks.readAssets.mockImplementation(async ({queries}: {queries: {asset_ids: number[]}}) => queries.asset_ids.map(bound));
        await expect(assetsWithEnrichers(ids)).resolves.toHaveLength(150);
        expect(mocks.readAssets.mock.calls.map(([arg]) => (arg as {queries: {asset_ids: number[]}}).queries.asset_ids.length)).toEqual([100, 50]);
    });

    it('asks nothing for no asset', async () => {
        await expect(assetsWithEnrichers([])).resolves.toEqual([]);
        expect(mocks.readAssets).not.toHaveBeenCalled();
    });
});

describe('refreshIfEnriched', () => {
    it('reads the enrichers of an asset that has some, with its notice', async () => {
        mocks.readAssets.mockResolvedValue([bound(7)]);
        mocks.refreshProfile.mockResolvedValue('written');
        await expect(refreshIfEnriched(7, translate)).resolves.toBe('written');
        expect(mocks.refreshProfile).toHaveBeenCalledWith(7, translate);
    });

    it('calls nothing and says nothing for an asset without enrichers', async () => {
        mocks.readAssets.mockResolvedValue([{asset_id: 7, enrichers: null}]);
        await expect(refreshIfEnriched(7, translate)).resolves.toBeNull();
        expect(mocks.refreshProfile).not.toHaveBeenCalled();
    });

    it('says nothing when it cannot tell whether the asset has enrichers', async () => {
        mocks.readAssets.mockRejectedValue(new Error('down'));
        const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
        await expect(refreshIfEnriched(7, translate)).resolves.toBeNull();
        expect(mocks.refreshProfile).not.toHaveBeenCalled();
        warn.mockRestore();
    });
});
