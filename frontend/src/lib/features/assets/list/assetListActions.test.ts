// @vitest-environment jsdom
/**
 * What the Assets list does to its assets, without the page: the delete of an asset its transactions keep, an edit that is
 * overtaken while its data is still read, a sync that asks before replacing stored prices, and the selection's actions.
 * Invented data.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import type {AssetRow} from '$lib/features/assets/AssetTable.svelte';
import {createAssetListActions, type AssetListActionsDeps} from './assetListActions.svelte';
import type {AssetState} from './assetListPrices';

const {api, loadEditData, toasts, invalidate} = vi.hoisted(() => ({
    api: {
        delete_assets_bulk_api_v1_assets_delete: vi.fn(),
        count_stored_prices_api_v1_assets_prices_stored_count_post: vi.fn(),
        sync_prices_bulk_api_v1_assets_prices_sync_post: vi.fn(),
    },
    loadEditData: vi.fn(),
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn()},
    invalidate: vi.fn(),
}));

vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), zodiosApi: api}));
vi.mock('$lib/features/assets/assetEditData', () => ({loadAssetEditData: loadEditData}));
vi.mock('$lib/features/assets/profile/profileEnrichers', () => ({refreshIfEnriched: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()), invalidateAfterMutation: invalidate}));

const ASSETS = [
    {id: 1, display_name: 'Alpha', tx_count: 0, provider_code: 'yfinance'},
    {id: 2, display_name: 'Beta', tx_count: 3, provider_code: null},
] as unknown as AssetState[];

const row = (id: number) => ASSETS.find((asset) => asset.id === id) as unknown as AssetRow;

function mount(selected: AssetRow[] = []) {
    const page = {
        removeAssets: vi.fn<(ids: number[]) => void>(),
        clearSelection: vi.fn(),
        loadAssets: vi.fn(async () => undefined),
        fetchAllPriceData: vi.fn(async () => undefined),
        invalidateAssetPrices: vi.fn(),
        rearmFirstDays: vi.fn(),
        refreshLivePrices: vi.fn(),
    };
    const deps: AssetListActionsDeps = {
        ...page,
        assets: () => ASSETS,
        selectedRows: () => selected,
        syncRange: () => ({start: 'min', end: '2030-06-30'}),
        t: () => ((key: string) => key) as never,
    };
    return {page, actions: createAssetListActions(deps)};
}

beforeEach(() => {
    vi.clearAllMocks();
});

describe('delete of one asset', () => {
    it('opens already blocked for an asset its transactions keep, with the link to them', () => {
        const {actions} = mount();
        actions.handleDeleteAsset(row(2));
        expect(actions.deleteDialogOpen).toBe(true);
        expect(actions.singleDeleteResults).toEqual([expect.objectContaining({success: false, action: expect.objectContaining({testId: 'asset-delete-transactions-link'})})]);
        expect(api.delete_assets_bulk_api_v1_assets_delete).not.toHaveBeenCalled();
    });

    it('takes a deleted asset out of the list and closes', async () => {
        const {actions, page} = mount();
        api.delete_assets_bulk_api_v1_assets_delete.mockResolvedValue({results: [{asset_id: 1, success: true}]});
        actions.handleDeleteAsset(row(1));
        await actions.confirmDeleteAsset();
        expect(page.removeAssets).toHaveBeenCalledWith([1]);
        expect(invalidate).toHaveBeenCalledWith(1);
        expect(actions.deleteDialogOpen).toBe(false);
    });

    it('stays open with the reason when the backend finds transactions', async () => {
        const {actions, page} = mount();
        api.delete_assets_bulk_api_v1_assets_delete.mockResolvedValue({results: [{asset_id: 1, success: false, error_code: 'HAS_TRANSACTIONS', transaction_count: 2}]});
        actions.handleDeleteAsset(row(1));
        await actions.confirmDeleteAsset();
        expect(actions.deleteDialogOpen).toBe(true);
        expect(actions.singleDeleteResults).toHaveLength(1);
        expect(page.removeAssets).not.toHaveBeenCalled();
    });
});

describe('edit', () => {
    it.each(['a new asset is started', 'the page leaves'])('opens no edit window once %s while the data is still read', async (overtaken) => {
        const {actions} = mount();
        let answer: (data: unknown) => void = () => undefined;
        loadEditData.mockReturnValue(new Promise((resolve) => (answer = resolve)));
        const edit = actions.handleEditAsset({id: 1});
        expect(actions.assetEditLoading).toBe(true);
        if (overtaken === 'the page leaves') actions.dispose();
        else actions.handleAddAsset();
        answer({id: 1});
        await edit;
        expect(actions.assetModalEditData).toBeNull();
        expect(actions.assetModalEditMode).toBe(false);
    });
});

describe('sync of one asset', () => {
    it('asks first when the period holds stored prices, then syncs that period', async () => {
        const {actions, page} = mount();
        api.count_stored_prices_api_v1_assets_prices_stored_count_post.mockResolvedValue({items: [{stored_count: 4, manual_count: 1}]});
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue({results: [{points_fetched: 2, errors: []}]});
        await actions.handleSyncAsset(row(1));
        expect(actions.syncConfirm, 'the count alone: the prices entered by hand are not told apart').toEqual({asset: expect.anything(), stored: 4});
        expect(api.sync_prices_bulk_api_v1_assets_prices_sync_post).not.toHaveBeenCalled();

        await actions.confirmSyncAsset();
        expect(actions.syncConfirm).toBeNull();
        expect(api.sync_prices_bulk_api_v1_assets_prices_sync_post).toHaveBeenCalledWith([{asset_id: 1, date_range: {start: 'min', end: '2030-06-30'}}]);
        expect(page.invalidateAssetPrices).toHaveBeenCalledWith(1);
        expect(actions.syncingAssetIds.size).toBe(0);
    });
});

describe('the selection', () => {
    it('offers sync for the assets with a provider only', () => {
        const withOne = mount([row(1), row(2)]).actions.toolbarActions;
        expect(withOne.map((action) => action.id)).toEqual(['edit', 'sync', 'refresh', 'delete']);
        const withNone = mount([row(2)]).actions.toolbarActions;
        expect(withNone.map((action) => action.id)).toEqual(['edit', 'refresh', 'delete']);
    });
});
