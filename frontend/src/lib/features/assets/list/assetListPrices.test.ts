/**
 * `assetListPrices.ts` — what the asset list page asks for the prices of its cards, and what it does with the answers.
 *
 * The page's state is a plain object here (the page hands getters and setters); the network is a stand-in, so the subject
 * is the module's own rules: the card on screen from a sampled series, the flags a request raises and lowers, and the
 * compared FX pairs of cards that are not in the rolling-return view.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {watchConsole} from '$test/consoleSecrets';

const boundary = vi.hoisted(() => ({post: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {}, axiosInstance: {post: boundary.post}}));
vi.mock('$lib/workers/priceProcessingPool', () => ({processPriceItemsInParallel: vi.fn(async () => ({results: []}))}));

import {MIN_START} from '$lib/api/bulkBatches';
import {SignalResultState} from '$lib/features/signals';
import {reducedPrices, type ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import {processPriceItemsInParallel} from '$lib/workers/priceProcessingPool';
import type {ProcessedAssetResult} from '$lib/workers/priceProcessing.worker';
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

describe('assetListPrices — an item that fails its schema', () => {
    // A schema message quotes the value it refused. Invented value.
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('is reported by the paths and codes of its issues, never by a value it holds', async () => {
        const {processPriceRequest} = await vi.importActual<typeof import('$lib/workers/priceProcessing.worker')>('$lib/workers/priceProcessing.worker');
        vi.mocked(processPriceItemsInParallel).mockImplementationOnce(async (items) => processPriceRequest({items}));
        boundary.post.mockImplementationOnce(async () => ({data: {items: [{asset_id: 101, resolution: 'invented-held-value'}]}}));
        const browserConsole = watchConsole();
        const {prices} = setup([card(101)]);

        await prices.fetchPriceSeries();

        expect(browserConsole.leaked(['invented-held-value'])).toEqual([]);
        expect(browserConsole.calls()).toContainEqual(['error', 'Some price-query items failed validation:', ['resolution: invalid_enum_value']]);
    });
});

describe('assetListPrices — «All»', () => {
    it('read while pending, the list asks nothing more once «All» is settled on the oldest first day, not even for a later asset', async () => {
        reducedPrices.clear();
        const oldest = '2026-02-27';
        const later = '2026-03-03';
        const firstDays = new Map([
            [101, oldest],
            [102, later],
        ]);
        const seriesOf = (first: string) => [
            {date: first, value: 10},
            {date: '2026-03-05', value: 11},
        ];
        // The server answers each item in its place, from that asset's own first day; a few days long, so one point a day
        boundary.post.mockImplementation(async (_url: string, items: unknown[]) => ({data: {items}}));
        vi.mocked(processPriceItemsInParallel).mockImplementationOnce(async (items) => ({
            results: (items as unknown as Array<{asset_id: number}>).map((item, requestIndex) => {
                const chartData = seriesOf(firstDays.get(item.asset_id)!);
                return {requestIndex, resolution: 'daily', derived: {chartData, lastPrice: 11, base: chartData[0]}, signals: []} as unknown as ProcessedAssetResult;
            }),
            invalidItemErrors: [],
        }));
        const {input, prices} = setup([card(101), card(102)]);
        Object.assign(input, {isMaxPending: true});

        await prices.fetchPriceSeries();

        expect(boundary.post).toHaveBeenCalledTimes(1);
        const asked = boundary.post.mock.calls[0][1] as Array<{asset_id: number; date_range: {start: string}}>;
        expect(asked.map((item) => [item.asset_id, item.date_range.start])).toEqual([
            [101, MIN_START],
            [102, MIN_START],
        ]);
        boundary.post.mockClear();

        // What the page does next: «All» settles on the oldest first day of the listed assets, the end unchanged.
        // The cards are blank again, so what they draw below can only come from what the first read filed
        Object.assign(input, {isMaxPending: false, dateStart: oldest, assets: [card(101), card(102)]});
        await prices.fetchPriceSeries();

        expect(boundary.post).not.toHaveBeenCalled();
        for (const [id, first] of firstDays) {
            expect(
                input.assets.find((asset) => asset.id === id),
                `card ${id}`,
            ).toMatchObject({chartData: seriesOf(first), loadingPrices: false});
        }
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
