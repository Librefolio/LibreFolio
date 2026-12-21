// @vitest-environment jsdom
/**
 * comparisonLoader — the comparison loading both detail pages share, driven with the dependencies the asset page gives it:
 * a view that does not always draw comparisons, a target currency, its own say on whether the events held still answer,
 * a failure it wants to hear of, and events another load may write. What the FX pair page asks of it (the memo, the cache,
 * the joined request, the answer dropped after a cancel or a change of signals) is pinned in
 * `features/fx/detail/fxDetailComparisons.test.ts`.
 *
 * The network, the store generations and the FX stores are local spies; the answer key, the cache, the fingerprint of the
 * page and the writing of an answer into the signals are the real ones. Invented data.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {SignalConfig} from '$lib/features/signals';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import {createComparisonLoader, type ComparisonLoaderDeps} from './comparisonLoader.svelte';

const {loadAssets, generations, ensurePairs} = vi.hoisted(() => ({
    loadAssets: vi.fn(),
    generations: vi.fn<(assetIds: readonly number[], assets: unknown, targetCurrency?: string) => number[] | null>(),
    ensurePairs: vi.fn<(configs: unknown, ownSlug: string | undefined, range: {start: string; end: string}, fromFirstDay?: boolean) => Promise<void>>(),
}));

vi.mock('$lib/features/signals/loadComparisonData', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/signals/loadComparisonData')>()),
    loadComparisonAssetsData: loadAssets,
    comparisonAnswerGenerations: generations,
}));
vi.mock('$lib/features/signals/comparisonSeries', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/signals/comparisonSeries')>()), ensureSignalFxPairs: ensurePairs}));

const assetSignal = (id: string, assetId: number): SignalConfig => ({id, signalType: 'asset-comparison', params: {assetId}}) as unknown as SignalConfig;
const pairSignal = (id: string, pairSlug: string): SignalConfig => ({id, signalType: 'fx-pair', params: {pairSlug}}) as unknown as SignalConfig;

/** One answer of a comparison load: a price and an event of one asset. */
const answer = (assetId: number) => ({items: [{assetId, runtimeParams: {_resolvedData: [{date: '2030-01-02', value: 10}]}, events: [{date: '2030-01-02'}]}]});

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((done, fail) => {
        resolve = done;
        reject = fail;
    });
    return {promise, resolve, reject};
}

/**
 * A page as the asset page hands itself over: every dependency reads it at the moment of the call. The asset page gives
 * neither `orientation` nor `ownPairSlug`: each is among the dependencies only when a case names one.
 */
function mount(overrides: Partial<{signals: SignalConfig[]; orientation: string; ownPairSlug: string}> = {}) {
    const page = {
        subject: '3',
        orientation: overrides.orientation ?? '',
        draws: true,
        held: true,
        isMax: false,
        targetCurrency: undefined as string | undefined,
        // The comparisons are asked over one range, the period on screen is another (the asset page's lookback).
        range: {start: '2029-12-01', end: '2030-03-31'},
        period: {start: '2030-01-01', end: '2030-03-31'},
        signals: overrides.signals ?? [assetSignal('a', 7)],
        assets: [{id: 7, display_name: 'Peer', currency: 'CHF'}],
    };
    const showEarliestStart = vi.fn();
    const refreshOverlays = vi.fn();
    const isHeld = vi.fn<NonNullable<ComparisonLoaderDeps['isHeld']>>(() => page.held);
    const loader = createComparisonLoader({
        mounted: () => true,
        drawsComparisons: () => page.draws,
        subject: () => page.subject,
        ...(overrides.orientation === undefined ? {} : {orientation: () => page.orientation}),
        signals: () => page.signals,
        range: () => page.range,
        period: () => ({...page.period, isMax: page.isMax}),
        assets: () => page.assets,
        peerIds: (configs) => configs.filter((config) => config.signalType === 'asset-comparison').map((config) => Number(config.params.assetId)),
        fingerprint: (configs) => JSON.stringify([configs.map((config) => config.params.assetId ?? config.params.pairSlug), page.targetCurrency ?? '']),
        isHeld,
        hasOwnData: () => true,
        targetCurrency: () => page.targetCurrency,
        ...(overrides.ownPairSlug === undefined ? {} : {ownPairSlug: () => overrides.ownPairSlug}),
        showEarliestStart,
        refreshOverlays,
    });
    return {page, loader, showEarliestStart, refreshOverlays, isHeld};
}

beforeEach(() => {
    loadAssets.mockReset();
    loadAssets.mockResolvedValue(answer(7));
    generations.mockReset();
    generations.mockReturnValue([1]);
    ensurePairs.mockReset();
    ensurePairs.mockResolvedValue(undefined);
    comparisonSeriesAnswers.clear();
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('a view that draws no comparisons', () => {
    it('asks nothing and touches nothing', async () => {
        const {page, loader, showEarliestStart, refreshOverlays} = mount();
        page.draws = false;

        await loader.maybeLoadComparison();

        expect(loadAssets).not.toHaveBeenCalled();
        expect(loader.lastLoadAskedServer).toBe(false);
        expect(showEarliestStart).not.toHaveBeenCalled();
        expect(refreshOverlays).not.toHaveBeenCalled();
    });

    it('drops the answer of a view left while it loaded, and keeps it out of the cache', async () => {
        const {page, loader, showEarliestStart, refreshOverlays} = mount();
        const request = deferred<unknown>();
        loadAssets.mockReturnValueOnce(request.promise);

        const loading = loader.maybeLoadComparison();
        refreshOverlays.mockClear();
        page.draws = false;
        request.resolve(answer(7));
        await loading;

        expect(loader.events.size).toBe(0);
        expect(page.signals[0].params._resolvedData).toBeUndefined();
        expect(showEarliestStart).not.toHaveBeenCalled();
        expect(refreshOverlays).not.toHaveBeenCalled();

        page.draws = true;
        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(loader.lastLoadAskedServer).toBe(true);
    });

    it('asks for no rates of the fx-pair signals', async () => {
        const {page, loader, refreshOverlays} = mount({signals: [pairSignal('p', 'EUR-USD')]});
        page.draws = false;

        await loader.loadSignalFxPairs();

        expect(ensurePairs).not.toHaveBeenCalled();
        expect(refreshOverlays).not.toHaveBeenCalled();
    });
});

describe('the target currency', () => {
    it('is not named when the comparisons keep their own', async () => {
        const {page, loader} = mount();

        await loader.maybeLoadComparison();

        expect(loadAssets.mock.calls).toEqual([[[7], page.range, page.assets, undefined, undefined]]);
        expect(generations.mock.calls).toEqual([[[7], page.assets, undefined]]);
    });

    it('goes to the load and to the store generations, and keys the cached answer', async () => {
        const {page, loader} = mount();
        page.targetCurrency = 'EUR';
        await loader.maybeLoadComparison();
        expect(loadAssets.mock.calls[0]).toEqual([[7], page.range, page.assets, undefined, 'EUR']);
        expect(generations.mock.calls[0]).toEqual([[7], page.assets, 'EUR']);

        // Another currency is another answer: the one in the cache does not serve it.
        page.targetCurrency = 'SEK';
        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(loadAssets.mock.calls[1][4]).toBe('SEK');

        // Control: back to the first one, its answer comes from the cache.
        page.targetCurrency = 'EUR';
        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(loader.lastLoadAskedServer).toBe(false);
    });
});

describe('the events held no longer answer the applied request (isHeld)', () => {
    it('asks nothing while they do, and is handed the requested signals and the events held', async () => {
        const {page, loader, isHeld, showEarliestStart} = mount();
        await loader.maybeLoadComparison();

        await loader.maybeLoadComparison();

        expect(isHeld).toHaveBeenLastCalledWith(page.signals, loader.events);
        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(showEarliestStart).toHaveBeenCalledTimes(1);
    });

    it('asks the server again when they do not and no cache keeps the answer', async () => {
        generations.mockReturnValue(null);
        const {page, loader} = mount();
        await loader.maybeLoadComparison();
        page.held = false;

        await loader.maybeLoadComparison();

        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(loader.lastLoadAskedServer).toBe(true);
    });

    it('applies the request again from the cache when the cache still answers it', async () => {
        const {page, loader, showEarliestStart} = mount();
        await loader.maybeLoadComparison();
        loader.events = new Map();
        page.held = false;

        await loader.maybeLoadComparison();

        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(loader.lastLoadAskedServer).toBe(false);
        expect(loader.events.get(7)).toHaveLength(1);
        expect(showEarliestStart).toHaveBeenCalledTimes(2);
    });
});

describe('a failed load', () => {
    it('rejects for a caller that asked to hear of it, and the next call asks again', async () => {
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        const {loader} = mount();
        const failure = new Error('no answer');
        loadAssets.mockRejectedValueOnce(failure);

        await expect(loader.maybeLoadComparison(undefined, true, true)).rejects.toBe(failure);
        expect(logged).toHaveBeenCalledTimes(1);

        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(loader.events.get(7)).toHaveLength(1);
    });

    it('resolves for a caller that did not ask to', async () => {
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        const {loader} = mount();
        loadAssets.mockRejectedValueOnce(new Error('no answer'));

        await expect(loader.maybeLoadComparison()).resolves.toBeUndefined();

        expect(logged).toHaveBeenCalledTimes(1);
        expect(loader.events.size).toBe(0);
    });

    it('is nobody’s once the page has moved past it, even for a caller that asked to hear of it', async () => {
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        const {page, loader} = mount();
        const request = deferred<unknown>();
        loadAssets.mockReturnValueOnce(request.promise);

        const loading = loader.maybeLoadComparison(undefined, false, true);
        page.subject = '4';
        request.reject(new Error('no answer'));

        await expect(loading).resolves.toBeUndefined();
        expect(logged).not.toHaveBeenCalled();
    });
});

describe('what the page can tell the loader', () => {
    it('cancel: a request on its way is not joined, so the same request asks again', async () => {
        const {loader} = mount();
        const first = deferred<unknown>();
        const second = deferred<unknown>();
        loadAssets.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);

        const dropped = loader.maybeLoadComparison();
        loader.cancel();
        const asked = loader.maybeLoadComparison();

        expect(loadAssets).toHaveBeenCalledTimes(2);
        first.resolve(answer(7));
        second.resolve(answer(7));
        await Promise.all([dropped, asked]);
    });

    it('cancel: what was applied stays applied', async () => {
        generations.mockReturnValue(null);
        const {loader} = mount();
        await loader.maybeLoadComparison();

        loader.cancel();
        await loader.maybeLoadComparison();

        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(loader.events.get(7)).toHaveLength(1);
    });

    it('forgetApplied: nothing is emptied or redrawn, and the same request is asked again', async () => {
        generations.mockReturnValue(null);
        const {page, loader, refreshOverlays} = mount();
        await loader.maybeLoadComparison();
        refreshOverlays.mockClear();

        loader.forgetApplied();

        expect(loader.events.get(7)).toHaveLength(1);
        expect(page.signals[0].params._resolvedData).toHaveLength(1);
        expect(refreshOverlays).not.toHaveBeenCalled();

        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
    });

    it('forgetApplied: a request on its way is still wanted and still joined', async () => {
        const {loader} = mount();
        const request = deferred<unknown>();
        loadAssets.mockReturnValueOnce(request.promise);

        const first = loader.maybeLoadComparison();
        loader.forgetApplied();
        const second = loader.maybeLoadComparison();
        request.resolve(answer(7));
        await Promise.all([first, second]);

        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(loader.events.get(7)).toHaveLength(1);
    });

    it('invalidate: the events and what the loads wrote into the signals are emptied, the overlays drawn again, and the applied request forgotten', async () => {
        generations.mockReturnValue(null);
        const pair = pairSignal('p', 'EUR-USD');
        // A key a comparison load writes, on a signal that is no comparison of an asset: it is not the loader's to empty.
        pair.params._resolvedData = 'of another signal';
        const {page, loader, refreshOverlays} = mount({signals: [assetSignal('a', 7), pair]});
        await loader.maybeLoadComparison();
        expect(page.signals[0].params._resolvedData).toHaveLength(1);
        refreshOverlays.mockClear();

        loader.invalidate();

        expect(loader.events.size).toBe(0);
        expect(page.signals[0].params).toEqual({assetId: 7});
        expect(page.signals[1].params).toEqual({pairSlug: 'EUR-USD', _resolvedData: 'of another signal'});
        expect(refreshOverlays).toHaveBeenCalledTimes(1);

        await loader.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(2);
    });

    it('events: what another load writes is what the loader holds and hands to isHeld, until its next answer', async () => {
        const {page, loader, isHeld} = mount();
        await loader.maybeLoadComparison();
        const written = new Map<number, any[]>([[9, [{date: '2030-02-02'}]]]);

        loader.events = written;

        expect([...loader.events.keys()]).toEqual([9]);
        await loader.maybeLoadComparison();
        expect([...isHeld.mock.calls[0][1].keys()]).toEqual([9]);

        await loader.maybeLoadComparison(page.signals, true);
        expect([...loader.events.keys()]).toEqual([7]);
    });
});

describe('a late answer for something the page no longer shows', () => {
    it.each(['subject', 'orientation'] as const)('is dropped when the %s alone changed', async (field) => {
        const {page, loader, showEarliestStart, refreshOverlays} = mount({orientation: 'straight'});
        const request = deferred<unknown>();
        loadAssets.mockReturnValueOnce(request.promise);

        const loading = loader.maybeLoadComparison();
        refreshOverlays.mockClear();
        page[field] = 'other';
        request.resolve(answer(7));
        await loading;

        expect(loader.events.size).toBe(0);
        expect(page.signals[0].params._resolvedData).toBeUndefined();
        expect(showEarliestStart).not.toHaveBeenCalled();
        expect(refreshOverlays).not.toHaveBeenCalled();
    });
});

describe('the rates of the fx-pair signals', () => {
    it.each([
        {page: 'that draws no pair', ownPairSlug: undefined},
        {page: 'that draws another pair', ownPairSlug: 'EUR-USD'},
    ])('on a page $page: the pair is asked over the period on screen, with the pair the page draws left to the store loader', async ({ownPairSlug}) => {
        const {page, loader, refreshOverlays} = mount({signals: [pairSignal('p', 'CHF-SEK')], ownPairSlug});

        await loader.loadSignalFxPairs();

        // The period on screen, not the range the comparisons are asked over.
        expect(ensurePairs.mock.calls).toEqual([[page.signals, ownPairSlug, page.period, false]]);
        expect(refreshOverlays).toHaveBeenCalledTimes(1);
    });

    it('asks from each pair’s first day with «All»', async () => {
        const {page, loader} = mount({signals: [pairSignal('p', 'CHF-SEK')]});
        page.isMax = true;

        await loader.loadSignalFxPairs();

        expect(ensurePairs.mock.calls[0][3]).toBe(true);
    });

    it('does not redraw when the page moved to another subject while they loaded', async () => {
        const {page, loader, refreshOverlays} = mount({signals: [pairSignal('p', 'CHF-SEK')]});
        ensurePairs.mockImplementationOnce(async () => {
            page.subject = '4';
        });

        await loader.loadSignalFxPairs();

        expect(refreshOverlays).not.toHaveBeenCalled();
    });
});
