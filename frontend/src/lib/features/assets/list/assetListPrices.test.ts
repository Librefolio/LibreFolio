/**
 * `assetListPrices.ts` — what the asset list page asks for the prices of its cards, and what it does with the answers.
 *
 * The page's state is a plain object here (the page hands getters and setters); the network is a stand-in, so the subject
 * is the module's own rules: the card on screen from a sampled series, the flags a request raises and lowers, and the
 * compared FX pairs of cards that are not in the rolling-return view.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const boundary = vi.hoisted(() => ({post: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {}, axiosInstance: {post: boundary.post}}));
vi.mock('$lib/workers/priceProcessingPool', () => ({processPriceItemsInParallel: vi.fn(async () => ({results: []}))}));

import {SignalResultState} from '$lib/features/signals';
import type {ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import {setPairSettings, getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
import {createAssetListPrices, type AssetListPricesInput, type AssetState} from './assetListPrices';

function card(id: number, over: Partial<AssetState> = {}): AssetState {
    return {id, display_name: `Asset ${id}`, currency: 'USD', active: true, lastPrice: null, chartData: [], loadingPrices: true, ...over};
}

function setup(assets: AssetState[]) {
    const calls = {adopt: 0, resolveMax: 0, widthReload: 0};
    const states = new Map<number, SignalResultState>();
    const input: AssetListPricesInput = {
        assets,
        refreshing: false,
        calendarByCard: new Map(),
        calendarPairsByCard: new Map(),
        signalRequestFailed: false,
        signalResultsByAsset: new Map(),
        targetSamples: new Map(),
        dateStart: '2026-03-01',
        dateEnd: '2026-03-05',
        isMaxPending: false,
        plotWidths: new Map(),
        signalDefinitions: [],
        adoptKnownFirstDays: () => void calls.adopt++,
        firstDayOf: () => undefined,
        resolveMaxStartFromAssets: () => void calls.resolveMax++,
        resultStateForAsset: (id) => states.get(id) ?? states.set(id, new SignalResultState()).get(id)!,
        scheduleWidthReload: () => void calls.widthReload++,
    };
    return {input, calls, prices: createAssetListPrices(input)};
}

beforeEach(() => {
    boundary.post.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
});

describe('assetListPrices — the card on screen', () => {
    it('no series: what the card drew stays, only its loading flag clears', () => {
        const {prices} = setup([]);
        const own = card(1, {lastPrice: 5, chartData: [{date: '2026-03-02', value: 5}]});
        expect(prices.assetWithEntry(own, null)).toEqual({...own, loadingPrices: false});
        const empty = {resolution: 'daily', derived: {chartData: []}} as unknown as ReducedEntry;
        expect(prices.assetWithEntry(own, empty)).toEqual({...own, loadingPrices: false});
    });

    it('a series: the card takes it with its step, and stops loading', () => {
        const {prices} = setup([]);
        const points = [{date: '2026-03-02', value: 7}];
        const entry = {resolution: 'weekly', derived: {chartData: points, lastPrice: 7}} as unknown as ReducedEntry;
        expect(prices.assetWithEntry(card(1), entry)).toMatchObject({chartData: points, lastPrice: 7, resolution: 'weekly', loadingPrices: false});
    });
});

describe('assetListPrices — a request for the cards', () => {
    it('an empty list asks nothing and touches nothing', async () => {
        const {prices, calls} = setup([]);
        await prices.fetchPriceSeries();
        expect(boundary.post).not.toHaveBeenCalled();
        expect(calls.adopt).toBe(0);
    });

    it('raises «refreshing» while the request is out, and lowers it when it fails, with the cards no longer loading', async () => {
        const {input, prices, calls} = setup([card(1), card(2)]);
        let during: boolean | null = null;
        boundary.post.mockImplementation(async () => {
            during = input.refreshing;
            throw new Error('offline');
        });

        await prices.fetchPriceSeries();

        expect(boundary.post).toHaveBeenCalled();
        expect(during, 'the page says it is refreshing while the request is out').toBe(true);
        expect(input.refreshing).toBe(false);
        expect(input.assets.every((asset) => asset.loadingPrices === false)).toBe(true);
        expect(calls.adopt, 'the first days the session knows are adopted before the cards are asked').toBe(1);
    });

    it('`only` asks for those cards alone', async () => {
        const {input, prices} = setup([card(1), card(2)]);
        boundary.post.mockRejectedValue(new Error('offline'));

        await prices.fetchPriceSeries(new Set([2]));

        const sent = JSON.stringify(boundary.post.mock.calls);
        expect(sent).toContain('"asset_id":2');
        expect(sent).not.toContain('"asset_id":1');
        expect(input.assets.find((asset) => asset.id === 1)?.loadingPrices, 'a card nobody asked for is left as it was').toBe(true);
    });
});

describe('assetListPrices — the compared FX pairs of the cards', () => {
    it('a card that is not in the rolling-return view drops its pairs, and the others keep theirs', async () => {
        setPairSettings('asset-1', {...getSettingsForPair('asset-1', 'assets'), primaryView: 'absolute'});
        const {input, prices} = setup([card(1), card(2)]);
        input.calendarPairsByCard = new Map([
            [1, new Map()],
            [2, new Map()],
        ]);

        await prices.fetchCalendarPairs(new Set([1]));

        expect([...input.calendarPairsByCard.keys()]).toEqual([2]);
        expect(boundary.post).not.toHaveBeenCalled();
    });
});
