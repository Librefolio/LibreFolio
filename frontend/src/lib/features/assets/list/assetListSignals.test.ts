/**
 * `assetListSignals.ts` — what the asset list page does with signals: where a card reads the series its comparison and
 * FX-pair signals draw, and the FX pairs it asks for.
 *
 * The page's state is a plain object here (getters and setters, as the page hands them); the API, the FX stores and the
 * price worker are stand-ins, so the subject is the module's own rules:
 * - a comparison target is the sample read for the card, or its own series when both are daily, or nothing;
 * - a sampled card's preview asks for a target it has not read yet (once), and a card's list does not;
 * - the FX pairs read from the routes are sorted slugs, a failed read leaves the pairs alone, and filling the stores
 *   bumps `fxRatesVersion` once (they are not reactive).
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const boundary = vi.hoisted(() => ({
    post: vi.fn(),
    fetchFxRoutes: vi.fn(),
    ensureFxRangeLoaded: vi.fn(),
}));
vi.mock('$lib/api', () => ({zodiosApi: {}, axiosInstance: {post: boundary.post}}));
vi.mock('$lib/stores/reference/fxRoutesStore', () => ({fetchFxRoutes: boundary.fetchFxRoutes}));
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<object>()), ensureFxRangeLoaded: boundary.ensureFxRangeLoaded}));
vi.mock('$lib/workers/priceProcessingPool', () => ({processPriceItemsInParallel: vi.fn(async () => ({results: []}))}));

import type {ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import {createAssetListSignals, type AssetListSignalsAsset, type AssetListSignalsInput} from './assetListSignals';

type Mutable<T> = {-readonly [K in keyof T]: T[K]};

const POINTS = [
    {date: '2026-03-02', value: 10},
    {date: '2026-03-03', value: 11},
];

function asset(id: number, over: Partial<AssetListSignalsAsset> = {}): AssetListSignalsAsset {
    return {id, display_name: `Asset ${id}`, currency: 'USD', chartData: POINTS, resolution: 'daily', ...over};
}

function setup(assets: AssetListSignalsAsset[], over: Partial<Mutable<AssetListSignalsInput>> = {}) {
    const input: Mutable<AssetListSignalsInput> = {
        assets,
        dateStart: '2026-03-01',
        dateEnd: '2026-03-05',
        settingsTargetId: null,
        signalDefinitions: [],
        signalDefinitionsByType: new Map(),
        signalResultsByAsset: new Map(),
        plotWidths: new Map(),
        targetSamples: new Map(),
        fxRatesVersion: 0,
        fxPairSlugs: [],
        ...over,
    };
    return {input, signals: createAssetListSignals(input)};
}

beforeEach(() => {
    boundary.post.mockReset().mockResolvedValue({data: {items: []}});
    boundary.fetchFxRoutes.mockReset();
    boundary.ensureFxRangeLoaded.mockReset().mockResolvedValue(undefined);
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

describe('assetListSignals — where a comparison target is read from', () => {
    it('a target the list does not hold is nothing', () => {
        const {signals} = setup([asset(1)]);
        expect(signals.signalSourcesFor(1).comparisonTarget(99)).toBeNull();
    });

    it('both daily: the target is its own series, with its names', () => {
        const {signals} = setup([asset(1), asset(2, {display_name: 'Beta', icon_url: 'beta.png', asset_type: 'ETF'})]);
        const target = signals.signalSourcesFor(1).comparisonTarget(2);
        expect(target).toMatchObject({data: POINTS, displayName: 'Beta', iconUrl: 'beta.png', assetType: 'ETF'});
    });

    it('a sampled card does not take a daily target as it is: nothing until the target is read like the card', () => {
        const {signals} = setup([asset(1, {resolution: 'weekly'}), asset(2)]);
        expect(signals.signalSourcesFor(1).comparisonTarget(2)).toBeNull();
    });

    it('the sample read for the card wins over the target own series', () => {
        const sampled = [{date: '2026-03-02', value: 99}];
        const sample = {resolution: 'weekly', derived: {chartData: sampled, base: null}, counts: {days: 1, weeks: 1}, stale: false} as unknown as ReducedEntry;
        const {signals} = setup([asset(1, {resolution: 'weekly'}), asset(2)], {targetSamples: new Map([['1|2', sample]])});
        expect(signals.signalSourcesFor(1).comparisonTarget(2)).toMatchObject({data: sampled});
    });

    it('the preview of a sampled card asks for the target it has not read, once; the card itself does not', async () => {
        const {signals} = setup([asset(1, {resolution: 'weekly'}), asset(2)]);
        signals.signalSourcesFor(1, false).comparisonTarget(2);
        await Promise.resolve();
        expect(boundary.post, 'a card of the list never asks').not.toHaveBeenCalled();

        const preview = signals.signalSourcesFor(1, true);
        preview.comparisonTarget(2);
        preview.comparisonTarget(2);
        await vi.waitFor(() => expect(boundary.post).toHaveBeenCalledTimes(1));
    });
});

describe('assetListSignals — the FX pairs', () => {
    it('reads the routes into sorted slugs, and asks their rates over the range on screen', async () => {
        boundary.fetchFxRoutes.mockResolvedValue({
            items: [
                {base: 'EUR', quote: 'USD'},
                {base: 'EUR', quote: 'GBP'},
                {base: 'EUR', quote: 'USD'},
            ],
        });
        const {input, signals} = setup([]);

        await signals.loadFxPairSlugs();

        expect(input.fxPairSlugs).toHaveLength(2);
        expect([...input.fxPairSlugs]).toEqual([...input.fxPairSlugs].sort());
        expect(boundary.ensureFxRangeLoaded).toHaveBeenCalledTimes(2);
        for (const call of boundary.ensureFxRangeLoaded.mock.calls) expect(call.slice(1)).toEqual(['2026-03-01', '2026-03-05']);
        expect(input.fxRatesVersion, 'the stores are not reactive: the cards are told once').toBe(1);
    });

    it('a failed read leaves the pairs as they were, and does not throw', async () => {
        boundary.fetchFxRoutes.mockRejectedValue(new Error('offline'));
        const {input, signals} = setup([], {fxPairSlugs: ['EUR-USD']});

        await expect(signals.loadFxPairSlugs()).resolves.toBeUndefined();

        expect(input.fxPairSlugs).toEqual(['EUR-USD']);
        expect(input.fxRatesVersion).toBe(0);
    });
});

describe('assetListSignals — the settings preview', () => {
    it('with no card open the settings preview has no overlays of its own', () => {
        const {signals} = setup([asset(1)]);
        expect(signals.resolveSettingsBackendPreview('absolute')).toEqual([]);
    });
});
