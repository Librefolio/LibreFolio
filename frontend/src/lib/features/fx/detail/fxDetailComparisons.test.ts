// @vitest-environment jsdom
/**
 * What the FX pair page compares its pair with, without the page: the comparison loads (what asks the server, what the
 * memo and the cache answer, what is dropped when the user has moved on) and the rates of the pairs of the fx-pair
 * signals. Invented data.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import type {SignalConfig} from '$lib/features/signals';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import {createFxDetailComparisons, type FxDetailComparisonsDeps} from './fxDetailComparisons.svelte';

const {loadAssets, ensurePairs} = vi.hoisted(() => ({loadAssets: vi.fn(), ensurePairs: vi.fn()}));

vi.mock('$lib/features/signals/loadComparisonData', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/signals/loadComparisonData')>()),
    loadComparisonAssetsData: loadAssets,
    applyComparisonAssetsData: (_signals: unknown, loaded: {events: Map<number, unknown[]>}) => new Map(loaded.events),
    clearComparisonAssetsData: () => new Map(),
    comparisonAnswerKey: (ids: number[], range: {start: string; end: string}) => `${ids.join()}|${range.start}|${range.end}`,
    comparisonAnswerGenerations: () => [1],
    comparisonAnswerIsCacheable: () => true,
}));
vi.mock('$lib/features/signals/comparisonSeries', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/signals/comparisonSeries')>()), ensureSignalFxPairs: ensurePairs}));

const assetSignal = (id: string, assetId: number): SignalConfig => ({id, signalType: 'asset-comparison', params: {assetId}}) as unknown as SignalConfig;
const pairSignal = (id: string, pairSlug: string): SignalConfig => ({id, signalType: 'fx-pair', params: {pairSlug}}) as unknown as SignalConfig;

const answer = (assetId: number) => ({events: new Map([[assetId, [{date: '2030-01-02'}]]])});

/** A page with one pair, one period and a list of signals the test changes as the user would. */
function mount(overrides: Partial<{signals: SignalConfig[]; hasChartData: boolean; mounted: boolean}> = {}) {
    const page = {slug: 'CHF-SEK', start: '2030-01-01', end: '2030-03-31', isMax: false, signals: overrides.signals ?? [], hasChartData: overrides.hasChartData ?? true, mounted: overrides.mounted ?? true};
    const showEarliestStart = vi.fn();
    const refreshOverlays = vi.fn();
    const deps: FxDetailComparisonsDeps = {
        pair: () => ({canonicalSlug: page.slug, urlBase: page.slug.split('-')[0], urlQuote: page.slug.split('-')[1]}),
        signals: () => page.signals,
        period: () => ({start: page.start, end: page.end, isMax: page.isMax}),
        assets: () => [],
        mounted: () => page.mounted,
        hasChartData: () => page.hasChartData,
        showEarliestStart,
        refreshOverlays,
    };
    return {page, showEarliestStart, refreshOverlays, comparisons: createFxDetailComparisons(deps)};
}

beforeEach(() => {
    loadAssets.mockReset();
    ensurePairs.mockReset();
    comparisonSeriesAnswers.clear();
});

describe('maybeLoadComparison', () => {
    it('asks nothing when no signal compares an asset, and tells the page there is no comparison', async () => {
        const {comparisons, showEarliestStart} = mount({signals: [pairSignal('p', 'EUR-USD')]});
        await comparisons.maybeLoadComparison();
        expect(loadAssets).not.toHaveBeenCalled();
        expect(showEarliestStart).toHaveBeenCalledWith(null);
        expect(comparisons.lastLoadAskedServer).toBe(false);
    });

    it('asks the server, applies the events and redraws', async () => {
        const {comparisons, showEarliestStart, refreshOverlays} = mount({signals: [assetSignal('a', 7)]});
        loadAssets.mockResolvedValueOnce(answer(7));
        const loading = comparisons.maybeLoadComparison();
        expect(comparisons.lastLoadAskedServer).toBe(true);
        await loading;
        expect(comparisons.events.get(7)).toHaveLength(1);
        expect(showEarliestStart).toHaveBeenCalledTimes(1);
        expect(refreshOverlays).toHaveBeenCalled();
    });

    it('asks the comparison list from the oldest day when the period is «All»', async () => {
        const {comparisons, page} = mount({signals: [assetSignal('a', 7)]});
        page.isMax = true;
        loadAssets.mockResolvedValueOnce(answer(7));
        await comparisons.maybeLoadComparison();
        expect(loadAssets.mock.calls[0][1]).toEqual({start: 'min', end: '2030-03-31'});
    });

    it('follows the period after a first read: «All» turns it to the oldest day', async () => {
        const {comparisons, page} = mount({signals: [assetSignal('a', 7)]});
        loadAssets.mockResolvedValue(answer(7));
        await comparisons.maybeLoadComparison();
        page.isMax = true;
        await comparisons.maybeLoadComparison(undefined, true);
        expect(loadAssets.mock.calls[0][1].start).toBe('2030-01-01');
        expect(loadAssets.mock.calls[1][1].start).toBe('min');
    });

    it('does not ask again for what it already applied, and asks again when forced', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        loadAssets.mockResolvedValue(answer(7));
        await comparisons.maybeLoadComparison();
        await comparisons.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(comparisons.lastLoadAskedServer).toBe(false);
        await comparisons.maybeLoadComparison(undefined, true);
        expect(loadAssets).toHaveBeenCalledTimes(2);
        expect(comparisons.lastLoadAskedServer).toBe(true);
    });

    it('shares one request between two calls made before it answers', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        let settle!: (value: unknown) => void;
        loadAssets.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const first = comparisons.maybeLoadComparison();
        const second = comparisons.maybeLoadComparison();
        expect(comparisons.lastLoadAskedServer).toBe(true);
        settle(answer(7));
        await Promise.all([first, second]);
        expect(loadAssets).toHaveBeenCalledTimes(1);
    });

    it('answers from the cache, without asking, once the page has forgotten what it applied', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        loadAssets.mockResolvedValueOnce(answer(7));
        await comparisons.maybeLoadComparison();
        comparisons.invalidateComparisonState();
        expect(comparisons.events.size).toBe(0);
        await comparisons.maybeLoadComparison();
        expect(loadAssets).toHaveBeenCalledTimes(1);
        expect(comparisons.lastLoadAskedServer).toBe(false);
        expect(comparisons.events.get(7)).toHaveLength(1);
    });

    it('a forced load skips the cache', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        loadAssets.mockResolvedValue(answer(7));
        await comparisons.maybeLoadComparison();
        comparisons.invalidateComparisonState();
        await comparisons.maybeLoadComparison(undefined, true);
        expect(loadAssets).toHaveBeenCalledTimes(2);
    });

    it('waits for the rates of the pair: no chart data, no request', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)], hasChartData: false});
        await comparisons.maybeLoadComparison();
        expect(loadAssets).not.toHaveBeenCalled();
    });

    it('drops an answer that comes after the user chose another pair', async () => {
        const {comparisons, page, refreshOverlays} = mount({signals: [assetSignal('a', 7)]});
        let settle!: (value: unknown) => void;
        loadAssets.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const loading = comparisons.maybeLoadComparison();
        refreshOverlays.mockClear();
        page.slug = 'EUR-USD';
        settle(answer(7));
        await loading;
        expect(comparisons.events.size).toBe(0);
        expect(refreshOverlays).not.toHaveBeenCalled();
    });

    it('drops an answer that comes after the signals changed', async () => {
        const {comparisons, page} = mount({signals: [assetSignal('a', 7)]});
        let settle!: (value: unknown) => void;
        loadAssets.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const loading = comparisons.maybeLoadComparison();
        page.signals = [assetSignal('a', 8)];
        settle(answer(7));
        await loading;
        expect(comparisons.events.size).toBe(0);
    });

    it('drops an answer after the page is left (cancel)', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        let settle!: (value: unknown) => void;
        loadAssets.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const loading = comparisons.maybeLoadComparison();
        comparisons.cancel();
        settle(answer(7));
        await loading;
        expect(comparisons.events.size).toBe(0);
    });

    it('keeps the events it has when a request fails, and says so on the console', async () => {
        const {comparisons} = mount({signals: [assetSignal('a', 7)]});
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        loadAssets.mockRejectedValueOnce(new Error('no answer'));
        await comparisons.maybeLoadComparison();
        expect(comparisons.events.size).toBe(0);
        expect(logged).toHaveBeenCalled();
        logged.mockRestore();
    });
});

describe('comparisonLoadFingerprint', () => {
    it('is the same for the same peers in another order and another signal id order, and differs by period', () => {
        const {comparisons, page} = mount();
        const one = comparisons.comparisonLoadFingerprint([assetSignal('b', 8), assetSignal('a', 7)]);
        expect(comparisons.comparisonLoadFingerprint([assetSignal('a', 7), assetSignal('b', 8)])).toBe(one);
        page.end = '2030-04-30';
        expect(comparisons.comparisonLoadFingerprint([assetSignal('a', 7), assetSignal('b', 8)])).not.toBe(one);
    });
});

describe('loadSignalFxPairs', () => {
    it('asks nothing when no fx-pair signal names another pair', async () => {
        const {comparisons} = mount({signals: [pairSignal('p', 'CHF-SEK'), assetSignal('a', 7)]});
        await comparisons.loadSignalFxPairs();
        expect(ensurePairs).not.toHaveBeenCalled();
    });

    it('loads the other pairs over the period on screen, then redraws', async () => {
        const {comparisons, refreshOverlays} = mount({signals: [pairSignal('p', 'EUR-USD')]});
        ensurePairs.mockResolvedValueOnce(undefined);
        await comparisons.loadSignalFxPairs();
        expect(ensurePairs).toHaveBeenCalledWith(expect.any(Array), 'CHF-SEK', {start: '2030-01-01', end: '2030-03-31'}, false);
        expect(refreshOverlays).toHaveBeenCalledTimes(1);
    });

    it('does not redraw when the period or the pair changed while it loaded', async () => {
        const {comparisons, page, refreshOverlays} = mount({signals: [pairSignal('p', 'EUR-USD')]});
        ensurePairs.mockImplementationOnce(async () => {
            page.start = '2030-02-01';
        });
        await comparisons.loadSignalFxPairs();
        expect(refreshOverlays).not.toHaveBeenCalled();
    });
});
