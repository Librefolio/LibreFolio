/**
 * loadAssetEditData — an edit starts from a fresh answer.
 *
 * The edit form's PATCH sends every field, so a row read from an old catalogue would write old values back. The asset
 * catalogue is cached for the session, so an edit marks it stale and loads it anew (through `assetStore`, which then
 * holds that answer for everyone), and still fails when the asset, its metadata or the catalogue cannot be had.
 *
 * The store is real; `$lib/api` is the only mock. No clock: `flush()` is one macrotask turn, which runs every queued
 * promise continuation.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({list: vi.fn(), read: vi.fn(), assignments: vi.fn()}));
vi.mock('$lib/api', () => ({
    zodiosApi: {
        list_assets_api_v1_assets_query_get: mocks.list,
        read_assets_bulk_api_v1_assets_get: mocks.read,
        get_provider_assignments_api_v1_assets_provider_assignments_get: mocks.assignments,
    },
}));

import {ensureAssetsLoaded, getAssetInfo, resetAssetStore} from '$lib/stores/reference/assetStore';
import {loadAssetEditData} from './assetEditData';

const ASSET = 7;

const OLD_ROW = {id: ASSET, display_name: 'Synthetic old name', currency: 'EUR', asset_type: 'STOCK', active: true, identifier_isin: 'XS0000000001'};

/** Every column the edit form carries, each with a value of its own. */
const FRESH_ROW = {
    id: ASSET,
    display_name: 'Synthetic fresh name',
    currency: 'USD',
    asset_type: 'BOND',
    icon_url: 'https://assets.invalid/icon.png',
    quote_base_quantity: 100,
    active: false,
    is_benchmark: true,
    user_url: 'https://assets.invalid/notes',
    identifier_isin: null,
    identifier_ticker: 'SYNTH',
    identifier_cusip: 'SYNCUSIP1',
    identifier_sedol: 'SYNSED1',
    identifier_figi: 'SYNFIGI00001',
    identifier_uuid: '00000000-0000-4000-8000-000000000007',
    identifier_other: ['SYN-OTHER-1', 'SYN-OTHER-2'],
};

const ASSIGNMENT = {asset_id: ASSET, provider_code: 'synthprov', identifier: 'SYNTH.X', identifier_type: 'TICKER', provider_params: {mic: 'XSYN'}, provider_url: 'https://provider.invalid/SYNTH', last_fetch_at: '2026-01-02T09:00:00+00:00'};

const flush = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

/** The catalogue already loaded, with the old row, as any page of the session may have left it. */
async function loadOldCatalogue() {
    mocks.list.mockResolvedValueOnce([OLD_ROW]);
    await ensureAssetsLoaded();
    expect(getAssetInfo(ASSET)?.display_name, 'premise: the old row is held').toBe(OLD_ROW.display_name);
    expect(mocks.list).toHaveBeenCalledTimes(1);
}

beforeEach(() => {
    resetAssetStore();
    mocks.list.mockReset().mockResolvedValue([FRESH_ROW]);
    mocks.read.mockReset().mockResolvedValue([{asset_id: ASSET, enrichers: null}]);
    mocks.assignments.mockReset().mockResolvedValue([ASSIGNMENT]);
});

describe('loadAssetEditData — a fresh answer, through the store', () => {
    it('asks the catalogue anew though it is already loaded, and leaves the store updated', async () => {
        await loadOldCatalogue();

        const data = await loadAssetEditData(ASSET);

        expect(data.display_name).toBe(FRESH_ROW.display_name);
        expect(data.identifier_isin, 'a column cleared since is not brought back from the old row').toBeNull();
        expect(mocks.list).toHaveBeenCalledTimes(2);
        expect(mocks.list.mock.calls[1], 'the catalogue is the store’s request, with no argument').toEqual([]);
        expect(getAssetInfo(ASSET)?.display_name, 'the store holds the answer the edit asked for').toBe(FRESH_ROW.display_name);
        await ensureAssetsLoaded();
        expect(mocks.list, 'and it is fresh: nobody asks again').toHaveBeenCalledTimes(2);
    });

    it('with nothing loaded yet, sends one catalogue request and the store keeps its answer', async () => {
        await loadAssetEditData(ASSET);
        await ensureAssetsLoaded();

        expect(mocks.list.mock.calls).toEqual([[]]);
        expect(getAssetInfo(ASSET)?.display_name).toBe(FRESH_ROW.display_name);
    });

    it('does not settle on a catalogue request that was already in flight when the edit was asked', async () => {
        const answers: Array<(rows: unknown[]) => void> = [];
        mocks.list.mockImplementation(() => new Promise<unknown[]>((resolve) => answers.push(resolve)));
        const background = ensureAssetsLoaded();
        const editing = loadAssetEditData(ASSET);
        let edited: Awaited<typeof editing> | undefined;
        void editing.then(
            (value) => (edited = value),
            () => undefined,
        );
        await flush();

        answers[0]([OLD_ROW]);
        await flush();
        expect(edited, 'the edit was filled from a request sent before it').toBeUndefined();
        expect(mocks.list).toHaveBeenCalledTimes(2);
        answers[1]([FRESH_ROW]);
        await Promise.all([background, editing]);

        expect((await editing).display_name).toBe(FRESH_ROW.display_name);
        expect(getAssetInfo(ASSET)?.display_name).toBe(FRESH_ROW.display_name);
    });

    it('guard — hands the form every column of the row, the assignment and no enricher, and asks the two other reads for this asset', async () => {
        await expect(loadAssetEditData(ASSET)).resolves.toEqual({
            id: ASSET,
            display_name: FRESH_ROW.display_name,
            currency: 'USD',
            asset_type: 'BOND',
            icon_url: FRESH_ROW.icon_url,
            quote_base_quantity: 100,
            active: false,
            is_benchmark: true,
            identifier_isin: null,
            identifier_ticker: 'SYNTH',
            identifier_cusip: 'SYNCUSIP1',
            identifier_sedol: 'SYNSED1',
            identifier_figi: 'SYNFIGI00001',
            identifier_uuid: FRESH_ROW.identifier_uuid,
            identifier_other: ['SYN-OTHER-1', 'SYN-OTHER-2'],
            provider_code: 'synthprov',
            provider_identifier: 'SYNTH.X',
            provider_identifier_type: 'TICKER',
            provider_params: {mic: 'XSYN'},
            provider_user_url: FRESH_ROW.user_url,
            provider_url: ASSIGNMENT.provider_url,
            provider_last_fetch_at: ASSIGNMENT.last_fetch_at,
            enrichers: null,
        });
        expect(mocks.read.mock.calls).toEqual([[{queries: {asset_ids: [ASSET]}}]]);
        expect(mocks.assignments.mock.calls).toEqual([[{queries: {asset_ids: [ASSET]}}]]);
    });
});

describe('loadAssetEditData — guards: an edit that cannot be filled whole fails', () => {
    it('rejects when the catalogue request fails, even with the row held from before', async () => {
        await loadOldCatalogue();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        mocks.list.mockRejectedValue(new Error('synthetic: network down'));

        await expect(loadAssetEditData(ASSET)).rejects.toThrow('synthetic: network down');
        vi.restoreAllMocks();
    });

    it('rejects when the fresh catalogue no longer lists the asset, though the old one did', async () => {
        await loadOldCatalogue();
        mocks.list.mockResolvedValue([{...FRESH_ROW, id: ASSET + 1}]);

        await expect(loadAssetEditData(ASSET)).rejects.toThrow();
    });

    it('rejects when the metadata of the asset is missing', async () => {
        mocks.read.mockResolvedValue([]);

        await expect(loadAssetEditData(ASSET)).rejects.toThrow();
    });
});
