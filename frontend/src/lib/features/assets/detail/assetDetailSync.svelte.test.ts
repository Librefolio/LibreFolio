// @vitest-environment jsdom
/**
 * assetDetailSync — the sync actions of the asset detail page, moved out of it verbatim: one asset (the page's own or a
 * compared one) and one FX pair.
 *
 * The contract under test:
 *   - **One press at a time per asset.** A second press on an asset whose sync runs is ignored (no second request), and
 *     `syncingComparisonAssetIds` names the asset until its sync ends, whatever way it ends.
 *   - **What an accepted asset sync does.** The page's own asset takes a small delta in place and then reloads once; with
 *     no delta, or a delta over a converted chart, it invalidates the price store and reloads at once. A compared asset
 *     is never merged into the page's chart. In the calendar mode the comparison answer is asked again by the page, not
 *     here. The page's answer caches are emptied after every sync answer, even one the page has moved on from.
 *   - **A page that moved on** (another route) while the request was in flight receives nothing: no toast, no reload,
 *     no write.
 *   - **A refused request** says so, unless the press was silent; nothing is reloaded.
 *   - **One press at a time per FX pair.** A press on a pair already syncing is said as that, and sends nothing. An accepted
 *     pair sync invalidates the pair's rates, loads them again, invalidates the asset's prices and reloads the chart, then
 *     the comparisons (the price mode) or empties them (the calendar mode); a pair that did not sync reloads nothing.
 *
 * The network, the toasts and the stores are local spies; the sync guard, the toast builders and the range builder are the
 * real ones. The page is a plain object the case owns, handed over as the page hands it over: every read happens at the
 * moment the action reads it, so a case changes a field in flight to move the page on.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const {api, toastSpies, ensureFxRangeLoaded, invalidateAll, invalidateAssetPriceStore, clearAssetPageAnswers} = vi.hoisted(() => ({
    api: {
        sync_prices_bulk_api_v1_assets_prices_sync_post: vi.fn<(items: unknown[]) => Promise<unknown>>(),
        sync_rates_api_v1_fx_currencies_sync_post: vi.fn<(body: {pairs: string[]; start: string; end: string}) => Promise<unknown>>(),
    },
    toastSpies: {success: vi.fn(), warning: vi.fn(), info: vi.fn(), error: vi.fn()},
    ensureFxRangeLoaded: vi.fn<(slug: string, start: string, end: string) => Promise<void>>(),
    invalidateAll: vi.fn(),
    invalidateAssetPriceStore: vi.fn<(assetId: number) => void>(),
    clearAssetPageAnswers: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: api, axiosInstance: {get: vi.fn(), post: vi.fn()}}));
// The translator hands the key back: nothing here asserts a translated text.
vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    return {...(await importOriginal<Record<string, unknown>>()), _: readable((key: string) => key)};
});
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: toastSpies}));
vi.mock('$lib/features/fx/fxStoreRegistry', () => ({ensureFxRangeLoaded, getFxStore: () => ({invalidateAll})}));
vi.mock('$lib/stores/assetPriceStoreRegistry', () => ({invalidateAssetPriceStore}));
vi.mock('$lib/stores/signalResultCache', () => ({clearAssetPageAnswers}));

import {createAssetDetailSync, type AssetDetailSyncInput} from './assetDetailSync.svelte';

const ASSET_ID = 7;
const PEER_ID = 8;
const START = '2026-03-02';
const END = '2026-03-10';
/** A pair nobody else syncs in this file: the guard is shared by every case. */
const PAIR = 'EUR-USD';

/** One answer of the asset sync endpoint. */
const assetAnswer = (assetId: number, extra: Record<string, unknown> = {}) => ({results: [{asset_id: assetId, status: 'ok', points_fetched: 3, points_changed: 1, ...extra}]});
const pairAnswer = (status: string) => ({results: [{pair: PAIR, status, points_fetched: 3, points_changed: 1}]});

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((done, fail) => {
        resolve = done;
        reject = fail;
    });
    return {promise, resolve, reject};
}

/** The page the actions read through getters is a plain object here: a case may change a field. */
type Mutable<T> = {-readonly [K in keyof T]: T[K]};

/** The page: the state the actions read and write, plus spies for the page's own loads. */
function mountPage(overrides: Partial<AssetDetailSyncInput> = {}) {
    const loadChartData = vi.fn<(force?: boolean, requestedSignalConfigs?: unknown[]) => Promise<void>>(async () => {});
    const maybeLoadComparison = vi.fn<(requestedSignalConfigs?: unknown[], force?: boolean) => Promise<void>>(async () => {});
    const cancelComparisons = vi.fn<() => void>();
    const forgetComparisons = vi.fn<() => void>();
    const rearmMaxPendingBeforeReload = vi.fn();
    const input: Mutable<AssetDetailSyncInput> = {
        pageAlive: true,
        pageAssetId: ASSET_ID,
        syncDateStart: START,
        dateStart: START,
        dateEnd: END,
        displayCurrency: 'USD',
        primaryMode: 'price',
        calendarWindowDays: 30,
        signals: [],
        allAssets: [
            {id: ASSET_ID, currency: 'USD'},
            {id: PEER_ID, currency: 'USD'},
        ],
        comparisonEvents: new Map(),
        allConfiguredFxSlugs: [],
        assetInfo: {currency: 'USD'},
        chartData: [{date: '2026-03-09', close: 10}],
        chartRequestGeneration: 0,
        overlayDataVersion: 0,
        loadChartData,
        maybeLoadComparison,
        cancelComparisons,
        forgetComparisons,
        rearmMaxPendingBeforeReload,
        ...overrides,
    };
    return {input, sync: createAssetDetailSync(input), loadChartData, maybeLoadComparison, cancelComparisons, forgetComparisons, rearmMaxPendingBeforeReload};
}

beforeEach(() => {
    for (const spy of [...Object.values(api), ...Object.values(toastSpies), ensureFxRangeLoaded, invalidateAll, invalidateAssetPriceStore, clearAssetPageAnswers]) spy.mockReset();
    ensureFxRangeLoaded.mockResolvedValue(undefined);
});

describe('handleSyncAsset — the page’s own asset', () => {
    it('merges a small delta in place, then reloads the chart once and asks the comparisons again', async () => {
        const {input, sync, loadChartData, maybeLoadComparison, rearmMaxPendingBeforeReload} = mountPage();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue(assetAnswer(ASSET_ID, {changed_points: [{date: '2026-03-10', close: 11}]}));

        await sync.handleSyncAsset(ASSET_ID);

        expect(input.chartData.map((point) => point.date)).toEqual(['2026-03-09', '2026-03-10']);
        expect(invalidateAssetPriceStore).not.toHaveBeenCalled();
        expect(rearmMaxPendingBeforeReload).not.toHaveBeenCalled();
        expect(loadChartData.mock.calls).toEqual([[false, input.signals]]);
        expect(maybeLoadComparison.mock.calls).toEqual([[input.signals, true]]);
        expect(input.overlayDataVersion).toBe(1);
        expect(clearAssetPageAnswers).toHaveBeenCalledTimes(1);
        expect(toastSpies.success).toHaveBeenCalledTimes(1);
    });

    it('with no delta, invalidates the price store and reloads at once, before the usual reload', async () => {
        const {input, sync, loadChartData, rearmMaxPendingBeforeReload} = mountPage();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue(assetAnswer(ASSET_ID));

        await sync.handleSyncAsset(ASSET_ID);

        expect(invalidateAssetPriceStore).toHaveBeenCalledWith(ASSET_ID);
        expect(rearmMaxPendingBeforeReload).toHaveBeenCalledTimes(1);
        expect(loadChartData.mock.calls.map((call) => call[0])).toEqual([true, false]);
        expect(input.chartData).toHaveLength(1);
    });

    it('takes no delta over a converted chart: the delta holds raw values, so the chart is reloaded', async () => {
        const {input, sync, loadChartData} = mountPage({displayCurrency: 'EUR'});
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue(assetAnswer(ASSET_ID, {changed_points: [{date: '2026-03-10', close: 11}]}));

        await sync.handleSyncAsset(ASSET_ID);

        expect(input.chartData).toEqual([{date: '2026-03-09', close: 10}]);
        expect(loadChartData.mock.calls[0][0]).toBe(true);
    });

    it('in the calendar mode reloads the chart and empties the comparison answer, leaving the comparisons to the page', async () => {
        const {input, sync, loadChartData, maybeLoadComparison, forgetComparisons} = mountPage({primaryMode: 'calendar-return'});
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue(assetAnswer(ASSET_ID));

        await sync.handleSyncAsset(ASSET_ID);

        expect(loadChartData).toHaveBeenCalled();
        expect(maybeLoadComparison).not.toHaveBeenCalled();
        expect(forgetComparisons).toHaveBeenCalledTimes(1);
        expect(input.overlayDataVersion).toBe(1);
    });
});

describe('handleSyncAsset — who is syncing, and who is still there to hear it', () => {
    it('ignores a second press while one runs, and names the asset as syncing until the sync ends', async () => {
        const {sync} = mountPage();
        const request = deferred<unknown>();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockReturnValue(request.promise);

        const first = sync.handleSyncAsset(PEER_ID);
        await sync.handleSyncAsset(PEER_ID);

        expect(api.sync_prices_bulk_api_v1_assets_prices_sync_post).toHaveBeenCalledTimes(1);
        expect([...sync.syncingComparisonAssetIds]).toEqual([PEER_ID]);

        request.resolve(assetAnswer(PEER_ID));
        await first;
        expect([...sync.syncingComparisonAssetIds]).toEqual([]);
    });

    it('does not merge a compared asset into the page’s chart, and still reloads it', async () => {
        const {input, sync, loadChartData, maybeLoadComparison} = mountPage();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockResolvedValue(assetAnswer(PEER_ID, {changed_points: [{date: '2026-03-10', close: 11}]}));

        await sync.handleSyncAsset(PEER_ID);

        expect(input.chartData).toEqual([{date: '2026-03-09', close: 10}]);
        expect(loadChartData.mock.calls).toEqual([[false, input.signals]]);
        expect(maybeLoadComparison).toHaveBeenCalledTimes(1);
    });

    it('tells a page that moved on nothing and writes nothing, but still empties the page’s answer caches', async () => {
        const {input, sync, loadChartData} = mountPage();
        const request = deferred<unknown>();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockReturnValue(request.promise);

        const pending = sync.handleSyncAsset(ASSET_ID);
        input.pageAssetId = 99;
        request.resolve(assetAnswer(ASSET_ID, {changed_points: [{date: '2026-03-10', close: 11}]}));
        await pending;

        expect(clearAssetPageAnswers).toHaveBeenCalledTimes(1);
        expect(Object.values(toastSpies).flatMap((spy) => spy.mock.calls)).toEqual([]);
        expect(loadChartData).not.toHaveBeenCalled();
        expect(input.chartData).toEqual([{date: '2026-03-09', close: 10}]);
        expect(input.overlayDataVersion).toBe(0);
    });

    it('says a refused request failed, unless the press was silent, and reloads nothing', async () => {
        const {sync, loadChartData} = mountPage();
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockRejectedValue(new Error('provider down'));

        await sync.handleSyncAsset(ASSET_ID);
        expect(toastSpies.error).toHaveBeenCalledTimes(1);

        await sync.handleSyncAsset(ASSET_ID, {silent: true});
        expect(toastSpies.error).toHaveBeenCalledTimes(1);
        expect(loadChartData).not.toHaveBeenCalled();
        expect([...sync.syncingComparisonAssetIds]).toEqual([]);
    });
});

describe('handleSyncPair', () => {
    it('refreshes the pair’s rates, then the chart, then the comparisons, in the price mode', async () => {
        const {input, sync, loadChartData, maybeLoadComparison, cancelComparisons} = mountPage();
        api.sync_rates_api_v1_fx_currencies_sync_post.mockResolvedValue(pairAnswer('ok'));

        await sync.handleSyncPair(PAIR);

        expect(api.sync_rates_api_v1_fx_currencies_sync_post).toHaveBeenCalledWith({pairs: [PAIR], start: START, end: END});
        expect(invalidateAll).toHaveBeenCalledTimes(1);
        expect(ensureFxRangeLoaded).toHaveBeenCalledWith(PAIR, START, END);
        expect(invalidateAssetPriceStore).toHaveBeenCalledWith(ASSET_ID);
        expect(loadChartData.mock.calls).toEqual([[true, input.signals]]);
        expect(maybeLoadComparison.mock.calls).toEqual([[input.signals, true]]);
        expect(input.chartRequestGeneration).toBe(1);
        expect(cancelComparisons).toHaveBeenCalledTimes(1);
        expect(input.overlayDataVersion).toBe(1);
        expect(clearAssetPageAnswers).toHaveBeenCalledTimes(1);
    });

    it('in the calendar mode empties the comparison answer instead of asking the comparisons', async () => {
        const {input, sync, maybeLoadComparison, forgetComparisons} = mountPage({primaryMode: 'calendar-return'});
        api.sync_rates_api_v1_fx_currencies_sync_post.mockResolvedValue(pairAnswer('partial'));

        await sync.handleSyncPair(PAIR);

        expect(maybeLoadComparison).not.toHaveBeenCalled();
        expect(forgetComparisons).toHaveBeenCalledTimes(1);
        expect(input.overlayDataVersion).toBe(2);
    });

    it('reloads nothing for a pair that did not sync, and says so', async () => {
        const {input, sync, loadChartData, cancelComparisons} = mountPage();
        api.sync_rates_api_v1_fx_currencies_sync_post.mockResolvedValue(pairAnswer('error'));

        await sync.handleSyncPair(PAIR);

        expect(toastSpies.error).toHaveBeenCalledTimes(1);
        expect(loadChartData).not.toHaveBeenCalled();
        expect(invalidateAll).not.toHaveBeenCalled();
        expect(input.chartRequestGeneration).toBe(0);
        expect(cancelComparisons).not.toHaveBeenCalled();
    });

    it('refuses a second press on a pair that is syncing, with a warning and no request', async () => {
        const {sync} = mountPage();
        const request = deferred<unknown>();
        api.sync_rates_api_v1_fx_currencies_sync_post.mockReturnValue(request.promise);

        const first = sync.handleSyncPair(PAIR);
        await sync.handleSyncPair(PAIR);

        expect(api.sync_rates_api_v1_fx_currencies_sync_post).toHaveBeenCalledTimes(1);
        expect(toastSpies.warning).toHaveBeenCalledTimes(1);

        request.resolve(pairAnswer('ok'));
        await first;
    });

    it('tells a page that moved on nothing, but still empties the page’s answer caches', async () => {
        const {input, sync, loadChartData} = mountPage();
        const request = deferred<unknown>();
        api.sync_rates_api_v1_fx_currencies_sync_post.mockReturnValue(request.promise);

        const pending = sync.handleSyncPair(PAIR);
        input.pageAssetId = 99;
        request.resolve(pairAnswer('ok'));
        await pending;

        expect(clearAssetPageAnswers).toHaveBeenCalledTimes(1);
        expect(Object.values(toastSpies).flatMap((spy) => spy.mock.calls)).toEqual([]);
        expect(loadChartData).not.toHaveBeenCalled();
        expect(invalidateAll).not.toHaveBeenCalled();
    });
});
