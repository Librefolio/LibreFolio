// @vitest-environment jsdom
/**
 * The syncs of the FX pair page, without the page: one pair's rates (the page's own or a signal's) and one compared asset's
 * prices. What each one asks, what it says in a toast, what it tells the page to load again, and what it drops when the
 * user has moved on. Invented data; the toast text is never read, only its variant.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {setupI18n} from '$test/component';
import type {SignalConfig} from '$lib/features/signals';
import {resetFxSyncGuard} from '$lib/features/fx/fxSyncGuard.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import {createFxDetailSync, type FxDetailSyncDeps} from './fxDetailSync.svelte';

const {syncRates, syncPrices, ensureRange, invalidateRange} = vi.hoisted(() => ({syncRates: vi.fn(), syncPrices: vi.fn(), ensureRange: vi.fn(), invalidateRange: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/api')>()),
    zodiosApi: {sync_rates_api_v1_fx_currencies_sync_post: syncRates, sync_prices_bulk_api_v1_assets_prices_sync_post: syncPrices},
}));
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/fx/fxStoreRegistry')>()),
    ensureFxRangeLoaded: ensureRange,
    getFxStore: () => ({invalidateRange}),
}));

const signals = [{id: 'a', signalType: 'asset-comparison', params: {assetId: 7}}] as unknown as SignalConfig[];
const ok = {results: [{status: 'ok', points_fetched: 3, points_changed: 1}]};

/** A page with one pair and one period the test moves as the user would. */
function mount() {
    const page = {slug: 'CHF-SEK', start: '2030-02-01', syncStart: 'min', end: '2030-03-31', mounted: true, signals};
    const refresh = vi.fn(async () => {});
    const refreshOverlays = vi.fn();
    const maybeLoadComparison = vi.fn(async () => {});
    const deps: FxDetailSyncDeps = {
        pair: () => ({canonicalSlug: page.slug, urlBase: page.slug.split('-')[0], urlQuote: page.slug.split('-')[1]}),
        signals: () => page.signals,
        period: () => ({start: page.start, end: page.end, syncStart: page.syncStart}),
        mounted: () => page.mounted,
        comparisonLoadFingerprint: (configs) => JSON.stringify(configs.map((config) => config.id)),
        maybeLoadComparison,
        refresh,
        refreshOverlays,
    };
    return {page, refresh, refreshOverlays, maybeLoadComparison, sync: createFxDetailSync(deps)};
}

/** An answer the test settles when it wants. */
function pending(mock: ReturnType<typeof vi.fn>) {
    let settle!: (value: unknown) => void;
    mock.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
    return (value: unknown) => settle(value);
}

let toast: Record<'success' | 'warning' | 'error' | 'info', ReturnType<typeof vi.spyOn>>;

beforeAll(async () => {
    await setupI18n('en');
});

beforeEach(() => {
    for (const mock of [syncRates, syncPrices, ensureRange, invalidateRange]) mock.mockReset();
    toast = {success: vi.spyOn(toasts, 'success'), warning: vi.spyOn(toasts, 'warning'), error: vi.spyOn(toasts, 'error'), info: vi.spyOn(toasts, 'info')};
    for (const spy of Object.values(toast)) spy.mockImplementation(() => '' as never);
    comparisonSeriesAnswers.clear();
    resetFxSyncGuard();
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('handleSyncPair', () => {
    it('syncs the page’s own pair from the oldest day, says it, and asks the page to load everything again', async () => {
        const {sync, refresh, refreshOverlays} = mount();
        syncRates.mockResolvedValueOnce(ok);
        await sync.handleSyncPair('CHF-SEK');
        expect(syncRates).toHaveBeenCalledWith({pairs: ['CHF-SEK'], start: 'min', end: '2030-03-31'});
        expect(invalidateRange).toHaveBeenCalledWith('2030-02-01', '2030-03-31');
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(refreshOverlays).not.toHaveBeenCalled();
        expect(toast.success).toHaveBeenCalledTimes(1);
    });

    it('syncs another pair, reads its rates again and redraws without a full refresh', async () => {
        const {sync, refresh, refreshOverlays} = mount();
        syncRates.mockResolvedValueOnce(ok);
        await sync.handleSyncPair('EUR-USD');
        expect(ensureRange).toHaveBeenCalledWith('EUR-USD', '2030-02-01', '2030-03-31');
        expect(refreshOverlays).toHaveBeenCalledTimes(1);
        expect(refresh).not.toHaveBeenCalled();
    });

    it('refuses a pair that is already syncing, with a warning and no request', async () => {
        const {sync} = mount();
        const settle = pending(syncRates);
        const first = sync.handleSyncPair('CHF-SEK');
        await sync.handleSyncPair('CHF-SEK');
        expect(syncRates).toHaveBeenCalledTimes(1);
        expect(toast.warning).toHaveBeenCalledTimes(1);
        settle(ok);
        await first;
    });

    it('says an error as an error and loads nothing', async () => {
        const {sync, refresh, refreshOverlays} = mount();
        syncRates.mockRejectedValueOnce(new Error('no answer'));
        await sync.handleSyncPair('CHF-SEK');
        expect(toast.error).toHaveBeenCalledTimes(1);
        expect(refresh).not.toHaveBeenCalled();
        expect(refreshOverlays).not.toHaveBeenCalled();
    });
});

describe('handleSyncAsset', () => {
    it('syncs the asset over the period, empties the comparison cache, says it and loads the comparisons again, forced', async () => {
        const {sync, maybeLoadComparison} = mount();
        const clear = vi.spyOn(comparisonSeriesAnswers, 'clear');
        syncPrices.mockResolvedValueOnce(ok);
        await sync.handleSyncAsset(7);
        expect(syncPrices).toHaveBeenCalledWith([{asset_id: 7, date_range: {start: 'min', end: '2030-03-31'}}]);
        expect(clear).toHaveBeenCalled();
        expect(toast.success).toHaveBeenCalledTimes(1);
        expect(maybeLoadComparison).toHaveBeenCalledWith(signals, true);
    });

    it('lists the asset as syncing until its sync ends, and ignores a second press meanwhile', async () => {
        const {sync} = mount();
        const settle = pending(syncPrices);
        const first = sync.handleSyncAsset(7);
        expect([...sync.syncingAssetIds]).toEqual([7]);
        await sync.handleSyncAsset(7);
        expect(syncPrices).toHaveBeenCalledTimes(1);
        settle(ok);
        await first;
        expect(sync.syncingAssetIds.size).toBe(0);
    });

    it('does not load the comparisons again when the sync found nothing to change', async () => {
        const {sync, maybeLoadComparison} = mount();
        syncPrices.mockResolvedValueOnce({results: [{status: 'error'}]});
        await sync.handleSyncAsset(7);
        expect(maybeLoadComparison).not.toHaveBeenCalled();
        expect(toast.error).toHaveBeenCalledTimes(1);
    });

    it('says «no answer» as an error when the server returns no result', async () => {
        const {sync, maybeLoadComparison} = mount();
        syncPrices.mockResolvedValueOnce({results: []});
        await sync.handleSyncAsset(7);
        expect(toast.error).toHaveBeenCalledTimes(1);
        expect(maybeLoadComparison).not.toHaveBeenCalled();
    });

    it('says a failed request as an error, and lets go of the asset', async () => {
        const {sync} = mount();
        syncPrices.mockRejectedValueOnce(new Error('no answer'));
        await sync.handleSyncAsset(7);
        expect(toast.error).toHaveBeenCalledTimes(1);
        expect(sync.syncingAssetIds.size).toBe(0);
    });

    it('still empties the cache but says and loads nothing when the user chose another pair meanwhile', async () => {
        const {sync, page, maybeLoadComparison} = mount();
        const clear = vi.spyOn(comparisonSeriesAnswers, 'clear');
        const settle = pending(syncPrices);
        const running = sync.handleSyncAsset(7);
        page.slug = 'EUR-USD';
        settle(ok);
        await running;
        expect(clear).toHaveBeenCalled();
        expect(toast.success).not.toHaveBeenCalled();
        expect(maybeLoadComparison).not.toHaveBeenCalled();
    });

    it('says nothing when the signals changed meanwhile', async () => {
        const {sync, page, maybeLoadComparison} = mount();
        const settle = pending(syncPrices);
        const running = sync.handleSyncAsset(7);
        page.signals = [];
        settle(ok);
        await running;
        expect(toast.success).not.toHaveBeenCalled();
        expect(maybeLoadComparison).not.toHaveBeenCalled();
    });
});
