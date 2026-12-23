// @vitest-environment jsdom
/**
 * The chart load of the asset detail page, without the page: what it asks for, what it keeps, what it says when there is
 * nothing or the server fails, what it drops when the user has moved on, how «All» finds its first day, and what the
 * signals, the rolling return and its compared assets and FX pairs do then. Invented data; every test uses assets of its
 * own, because the price stores and the answer caches are shared by the whole file.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
import {calendarComparisonFingerprint, calendarDataFingerprint} from '$lib/features/assets/detail/assetDetailChartRequest';
import type {SignalConfig, SignalDefinition} from '$lib/features/signals';
import {CALENDAR_RETURN_INSTANCE_ID, CALENDAR_RETURN_SIGNAL_CODE} from '$lib/features/signals/calendarReturn';
import {forgetCalendarConversions} from '$lib/features/signals/calendarReturnAnswers';
import {signalCatalogStore} from '$lib/features/signals/signalCatalogStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {settleOnDay} from '$lib/stores/allPeriod';
import {getAssetPriceStore, invalidateAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
import {firstDateOf, rememberFirstDate} from '$lib/stores/firstSeriesDates';
import {clearAssetPageAnswers} from '$lib/stores/signalResultCache';
import type {AssetDetail} from '$lib/types';
import {catalogueError, createAssetDetailChartLoad} from './assetDetailChartLoad.svelte';

const {post, convert} = vi.hoisted(() => ({post: vi.fn(), convert: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/api')>()),
    axiosInstance: {post},
    zodiosApi: {convert_currency_bulk_api_v1_fx_currencies_convert_post: convert},
}));

const DAYS = ['2030-02-05', '2030-02-06', '2030-02-07'];

const pricesOn = (days: readonly string[], currency = 'USD', close = '10') => days.map((date) => ({date, close, currency}));
const dividend = (date: string) => ({id: 1, date, type: 'DIVIDEND', value: {code: 'USD', amount: '1'}, is_auto: false});
/** What the server answers for one asset of the request: its prices and one dividend, unless told otherwise. */
const item = (assetId: number, fields: Record<string, unknown> = {}) => ({asset_id: assetId, prices: pricesOn(DAYS), events: [dividend(DAYS[1])], ...fields});
const answer = (...items: unknown[]) => ({data: {items}});
const datesOf = (points: ReadonlyArray<{date: string}>) => points.map((point) => point.date);

const available = (date: string) => ({status: 'available', reference_target_date: '2030-01-29', current_price_date: date, current_price_days_back: 0, reference_price_date: '2030-01-29', reference_price_days_back: 0});
/** A rolling return the server computed, `value` on every day. */
const rollingReturn = (value: number) => ({
    instance_id: CALENDAR_RETURN_INSTANCE_ID,
    signal_code: CALENDAR_RETURN_SIGNAL_CODE,
    status: 'ok',
    series: [
        {
            kind: 'line',
            key: 'calendar_return',
            label_key: 'invented.label',
            semantic_id: 'invented.return',
            semantic_description: 'An invented return',
            unit: 'percentage',
            axis: {key: 'percentage', role: 'independent'},
            points: DAYS.map((date) => ({date, value, provenance: available(date)})),
        },
    ],
});
const rollingReturnWithout = (status: 'failed' | 'unavailable') => ({
    instance_id: CALENDAR_RETURN_INSTANCE_ID,
    signal_code: CALENDAR_RETURN_SIGNAL_CODE,
    status,
    ...(status === 'failed' ? {error: {code: 'compute_error', message: 'invented failure'}} : {}),
});
const valuesOf = (view: {points: ReadonlyArray<{value: number}>} | undefined) => view?.points.map((point) => point.value);

const config = (id: string, signalType: string, params: Record<string, unknown> = {}): SignalConfig => ({id, signalType, params, style: {color: '#3b82f6', lineWidth: 1, lineType: 'solid', markerStart: null, markerEnd: null}});
const comparedAsset = (assetId: number) => config(`peer-${assetId}`, 'asset-comparison', {assetId});
const comparedPair = (pairSlug: string) => config(`pair-${pairSlug}`, 'fx-pair', {pairSlug});

/** An indicator the server computes, as its catalogue gives it. */
const EMA: SignalDefinition = {type: 'ema', displayName: 'EMA', icon: 'chart-spline', category: 'indicator', paramDescriptors: [], source: 'backend', backendSignalCode: 'EMA', compatibleDomains: ['asset']};
const emaResult = (instanceId = 'ema-1') => ({instance_id: instanceId, signal_code: 'EMA', status: 'ok'});

interface PageState {
    assetId: number;
    alive: boolean;
    start: string;
    end: string;
    maxPending: boolean;
    displayCurrency: string;
    nativeCurrency: string;
    mode: AssetChartPrimaryMode;
    signals: SignalConfig[];
    windowDays: number;
}

let counter = 0;
const nextAssetId = () => ++counter;

/** A page on an asset of its own; the test changes `page` as the user would. */
function mount(overrides: Partial<PageState> = {}) {
    const page: PageState = {assetId: nextAssetId(), alive: true, start: DAYS[0], end: DAYS[2], maxPending: false, displayCurrency: 'USD', nativeCurrency: 'USD', mode: 'price', signals: [], windowDays: 7, ...overrides};
    const allPeriod = {
        selected: true,
        get pending() {
            return page.maxPending;
        },
        settle: (day: string) => {
            page.start = day;
            page.maxPending = false;
        },
        wait: () => {
            page.maxPending = true;
        },
    };
    const setComparisonEvents = vi.fn((_events: Map<number, unknown[]>) => {});
    const resolveMaxStart = vi.fn(() => {
        settleOnDay(allPeriod, chartLoad.chartData[0]?.date);
    });
    const chartLoad = createAssetDetailChartLoad({
        assetId: () => page.assetId,
        alive: () => page.alive,
        dateStart: () => page.start,
        dateEnd: () => page.end,
        isMaxPending: () => page.maxPending,
        allPeriod: () => allPeriod,
        displayCurrency: () => page.displayCurrency,
        assetInfo: () => ({id: page.assetId, display_name: 'Alpha', currency: page.nativeCurrency}) as unknown as AssetDetail,
        primaryMode: () => page.mode,
        signals: () => page.signals,
        calendarWindowDays: () => page.windowDays,
        allAssets: () => [],
        setComparisonEvents,
        resolveMaxStart,
        calendarComparisonFingerprint: (configs) => calendarComparisonFingerprint(configs, page.assetId),
        calendarDataFingerprint: (configs, windowDays = page.windowDays) => calendarDataFingerprint(configs, {assetId: page.assetId, urlDateStart: page.start, urlDateEnd: page.end, displayCurrency: page.displayCurrency, nativeCurrency: page.nativeCurrency, windowDays}),
    });
    return {page, chartLoad, setComparisonEvents, resolveMaxStart};
}

/** Makes the next call of `mock` wait until the test settles it. */
function hold(mock: typeof post) {
    let resolve!: (value: unknown) => void;
    let reject!: (reason: unknown) => void;
    mock.mockReturnValueOnce(
        new Promise((onResolve, onReject) => {
            resolve = onResolve;
            reject = onReject;
        }),
    );
    return {resolve, reject};
}

/** The items of the n-th price request (the last one by default). */
const askedItems = (index = -1): any[] => post.mock.calls.at(index)![1];

let logged: ReturnType<typeof vi.spyOn>;
let session = 0;

beforeEach(() => {
    post.mockReset();
    convert.mockReset();
    transitionClientSession(`reader-${++session}`);
    clearAssetPageAnswers();
    forgetCalendarConversions();
    logged = vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('the prices and the events', () => {
    it('asks both over the period, shows them, and stops showing the loading state', async () => {
        const {chartLoad, page, resolveMaxStart} = mount();
        const request = hold(post);
        const loading = chartLoad.loadChartData();
        expect(chartLoad.lastLoadAskedServer).toBe(true);
        expect(chartLoad.loading).toBe(true);
        request.resolve(answer(item(page.assetId)));
        await loading;
        expect(askedItems()).toEqual([{asset_id: page.assetId, date_range: {start: DAYS[0], end: DAYS[2]}, include_price: true, include_events: true, target_currency: undefined, signals: []}]);
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
        expect(datesOf(chartLoad.events)).toEqual([DAYS[1]]);
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.error).toBeNull();
        expect(resolveMaxStart).toHaveBeenCalled();
        expect(logged).not.toHaveBeenCalled();
    });

    it('shows the prices it holds at once, with no loading state, and asks only the events', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        // Another view of the same page, opened after its answers were forgotten: the price store still holds the range
        clearAssetPageAnswers();
        const again = mount({assetId: page.assetId});
        const request = hold(post);
        const loading = again.chartLoad.loadChartData();
        expect(datesOf(again.chartLoad.chartData)).toEqual(DAYS);
        expect(again.chartLoad.loading).toBe(false);
        expect(askedItems()[0]).toMatchObject({include_price: false, include_events: true});
        request.resolve(answer(item(page.assetId, {prices: [], events: [dividend(DAYS[2])]})));
        await loading;
        expect(datesOf(again.chartLoad.chartData)).toEqual(DAYS);
        expect(datesOf(again.chartLoad.events)).toEqual([DAYS[2]]);
    });

    it('asks nothing for the same request over the same prices: the chart and its events are there at once', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        const again = mount({assetId: page.assetId});
        void again.chartLoad.loadChartData();
        expect(again.chartLoad.lastLoadAskedServer).toBe(false);
        expect(datesOf(again.chartLoad.chartData)).toEqual(DAYS);
        expect(datesOf(again.chartLoad.events)).toEqual([DAYS[1]]);
        expect(again.chartLoad.loading).toBe(false);
        expect(post).toHaveBeenCalledTimes(1);
    });

    it('does not ask again the prices of a period the server answered with a day missing', async () => {
        const {chartLoad, page} = mount();
        const twoDays = [DAYS[0], DAYS[2]];
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: pricesOn(twoDays)})));
        await chartLoad.loadChartData();
        clearAssetPageAnswers();
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: []})));
        await chartLoad.loadChartData();
        expect(askedItems()[0].include_price).toBe(false);
        expect(datesOf(chartLoad.chartData)).toEqual(twoDays);
    });

    it('asks the prices again when the load is forced, although it holds them', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: pricesOn(DAYS, 'USD', '20')})));
        await chartLoad.loadChartData(true);
        expect(askedItems()[0].include_price).toBe(true);
        expect(chartLoad.chartData.map((point) => Number(point.close))).toEqual([20, 20, 20]);
    });

    it('asks the prices in the currency on screen, and keeps the two currencies apart', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        page.displayCurrency = 'EUR';
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: pricesOn(DAYS, 'EUR', '9')})));
        await chartLoad.loadChartData();
        expect(askedItems()[0]).toMatchObject({include_price: true, target_currency: 'EUR'});
        expect(chartLoad.chartData.map((point) => Number(point.close))).toEqual([9, 9, 9]);
        page.displayCurrency = 'USD';
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(2);
        expect(chartLoad.chartData.map((point) => Number(point.close))).toEqual([10, 10, 10]);
    });

    it.each([
        ['the server has no price in the period', (assetId: number) => answer(item(assetId, {prices: []})), [DAYS[1]]],
        ['the answer does not hold the asset', () => answer(), []],
    ])('says «no data» when %s', async (_name, answerFor, expectedEvents) => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        post.mockResolvedValueOnce(answerFor(page.assetId));
        await chartLoad.loadChartData(true);
        expect(chartLoad.chartData).toEqual([]);
        expect(datesOf(chartLoad.events)).toEqual(expectedEvents);
        expect(chartLoad.error).toBe(catalogueError('assetDetail.noData'));
        expect(chartLoad.loading).toBe(false);
    });

    it('asks nothing when the page is not on screen', async () => {
        const {chartLoad} = mount({alive: false});
        await chartLoad.loadChartData();
        expect(post).not.toHaveBeenCalled();
        expect(chartLoad.lastLoadAskedServer).toBe(false);
    });
});

describe('a server error', () => {
    it('on the first load says the failure and stops loading; the next load that succeeds takes the message away', async () => {
        const {chartLoad, page} = mount();
        post.mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.loadChartData();
        expect(chartLoad.error).toBe('no answer');
        expect(chartLoad.chartData).toEqual([]);
        expect(chartLoad.loading).toBe(false);
        expect(logged).toHaveBeenCalled();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        expect(chartLoad.error).toBeNull();
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
    });

    it('with no message of its own is said with the page’s sentence', async () => {
        const {chartLoad} = mount();
        post.mockRejectedValueOnce({});
        await chartLoad.loadChartData();
        expect(chartLoad.error).toBe(catalogueError('assetDetail.pricesLoadFailed'));
    });

    it('is rethrown to a caller that asks for it, with the loading state already over', async () => {
        const {chartLoad} = mount();
        post.mockRejectedValueOnce(new Error('no answer'));
        await expect(chartLoad.loadChartData(false, [], true)).rejects.toThrow('no answer');
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.error).toBe('no answer');
    });

    it('on a reload of what is on screen leaves the prices and the events there, and stops loading', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        const request = hold(post);
        const reload = chartLoad.loadChartData(true);
        expect(chartLoad.loading).toBe(true);
        request.reject(new Error('no answer'));
        await reload;
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
        expect(datesOf(chartLoad.events)).toEqual([DAYS[1]]);
        expect(chartLoad.loading).toBe(false);
    });
});

describe('an answer that comes late', () => {
    type Mounted = ReturnType<typeof mount>;
    /** Each one alone, with no newer load: the answer on its way is no longer the page's. */
    const MOVES: Array<[string, (mounted: Mounted) => void]> = [
        ['the start of the period changed', ({page}) => (page.start = '2030-01-01')],
        ['the end of the period changed', ({page}) => (page.end = '2030-02-28')],
        ['the currency on screen changed', ({page}) => (page.displayCurrency = 'EUR')],
        ['the currency of the asset changed', ({page}) => (page.nativeCurrency = 'GBP')],
        ['the asset changed', ({page}) => (page.assetId = nextAssetId())],
        ['the account changed', () => transitionClientSession(`reader-${++session}`)],
        ['the page was closed', ({page}) => (page.alive = false)],
        ['a sync changed the data', ({chartLoad}) => (chartLoad.chartRequestGeneration += 1)],
    ];

    it.each(MOVES)('is dropped when %s', async (_name, move) => {
        const mounted = mount();
        const {chartLoad, page} = mounted;
        const asked = page.assetId;
        const request = hold(post);
        const loading = chartLoad.loadChartData();
        move(mounted);
        request.resolve(answer(item(asked)));
        await loading;
        expect(chartLoad.chartData).toEqual([]);
        expect(chartLoad.events).toEqual([]);
        expect(chartLoad.error).toBeNull();
        expect(getAssetPriceStore(asked, 'USD').size).toBe(0);
    });

    it.each(MOVES)('says nothing and throws nothing if it is an error, when %s', async (_name, move) => {
        const mounted = mount();
        const {chartLoad} = mounted;
        const request = hold(post);
        const loading = chartLoad.loadChartData(false, [], true);
        move(mounted);
        request.reject(new Error('too late'));
        await loading;
        expect(chartLoad.error).toBeNull();
        expect(logged).not.toHaveBeenCalled();
    });

    it.each([
        ['an answer', (request: ReturnType<typeof hold>, assetId: number) => request.resolve(answer(item(assetId)))],
        ['an error', (request: ReturnType<typeof hold>) => request.reject(new Error('too late'))],
    ])('leaves the newer load alone while it runs: %s of the old one takes away neither its loading state nor its place', async (_name, settle) => {
        const {chartLoad, page} = mount({signals: [config('ema-1', 'ema')]});
        vi.spyOn(signalCatalogStore, 'load').mockResolvedValueOnce([EMA]);
        await chartLoad.catalogue.load();
        const old = hold(post);
        const oldLoad = chartLoad.loadChartData();
        page.start = '2030-02-10';
        page.end = '2030-02-12';
        const newer = hold(post);
        const newerLoad = chartLoad.loadChartData();
        settle(old, page.assetId);
        await oldLoad;
        expect(chartLoad.loading).toBe(true);
        expect(chartLoad.signalsLoading).toBe(true);
        expect(chartLoad.signalRequestFailed).toBe(false);
        expect(chartLoad.error).toBeNull();
        expect(chartLoad.chartData).toEqual([]);
        const newDays = ['2030-02-10', '2030-02-11', '2030-02-12'];
        newer.resolve(answer(item(page.assetId, {prices: pricesOn(newDays), events: [], signals: [emaResult()]})));
        await newerLoad;
        expect(datesOf(chartLoad.chartData)).toEqual(newDays);
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.signalsLoading).toBe(false);
    });

    it('does not replace the newer data already on screen', async () => {
        const {chartLoad, page} = mount();
        const old = hold(post);
        const oldLoad = chartLoad.loadChartData();
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: pricesOn(DAYS, 'USD', '20'), events: []})));
        await chartLoad.loadChartData(true);
        old.resolve(answer(item(page.assetId)));
        await oldLoad;
        expect(chartLoad.chartData.map((point) => Number(point.close))).toEqual([20, 20, 20]);
        expect(chartLoad.events).toEqual([]);
    });

    it('does not land on the page emptied for another asset, nor stop its loading state', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        const request = hold(post);
        const loading = chartLoad.loadChartData(true);
        chartLoad.clearForAsset();
        expect(chartLoad.chartData).toEqual([]);
        expect(chartLoad.events).toEqual([]);
        request.resolve(answer(item(page.assetId)));
        await loading;
        expect(chartLoad.chartData).toEqual([]);
        expect(chartLoad.events).toEqual([]);
        expect(chartLoad.loading).toBe(true);
    });
});

describe('a price catch-up on the server', () => {
    it('leaves the known prices on screen while the new ones are asked, with no loading state', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        getAssetPriceStore(page.assetId, 'USD').markStale();
        const again = mount({assetId: page.assetId});
        const request = hold(post);
        const loading = again.chartLoad.loadChartData();
        expect(datesOf(again.chartLoad.chartData)).toEqual(DAYS);
        expect(again.chartLoad.loading).toBe(false);
        expect(again.chartLoad.lastLoadAskedServer).toBe(true);
        expect(askedItems()[0].include_price).toBe(true);
        request.resolve(answer(item(page.assetId, {prices: pricesOn(DAYS, 'USD', '20')})));
        await loading;
        expect(again.chartLoad.chartData.map((point) => Number(point.close))).toEqual([20, 20, 20]);
    });

    it('a silent reload does not touch the chart on screen, today’s live point included, until its answer is there', async () => {
        const {chartLoad, page} = mount();
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        const live = [...chartLoad.chartData.slice(0, 2), {date: DAYS[2], close: 99, currency: 'USD'}];
        chartLoad.chartData = live;
        getAssetPriceStore(page.assetId, 'USD').markStale();
        const request = hold(post);
        const loading = chartLoad.loadChartData(false, [], false, true);
        expect(chartLoad.chartData).toEqual(live);
        request.resolve(answer(item(page.assetId, {prices: pricesOn(DAYS, 'USD', '20')})));
        await loading;
        expect(chartLoad.chartData.map((point) => Number(point.close))).toEqual([20, 20, 20]);
    });

    it('a silent reload never says the page is busy, not even with no price held, and with signals and compared assets to ask', async () => {
        const peerId = nextAssetId();
        const {chartLoad, page} = mount({mode: 'calendar-return', signals: [comparedAsset(peerId)]});
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [rollingReturn(0.1)]}), item(peerId, {signals: [rollingReturn(0.2)]})));
        await chartLoad.loadChartData();
        invalidateAssetPriceStore(page.assetId);
        const request = hold(post);
        const loading = chartLoad.loadChartData(false, page.signals, false, true);
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.signalsLoading).toBe(false);
        expect(chartLoad.calendarReturnView.state).toBe('ready');
        request.resolve(answer(item(page.assetId, {signals: [rollingReturn(0.3)]}), item(peerId, {signals: [rollingReturn(0.4)]})));
        await loading;
        expect(valuesOf(chartLoad.calendarReturnView)).toEqual([0.3, 0.3, 0.3]);
    });
});

describe('«All» and the first day of the asset', () => {
    it('asks from the sentinel `min` while the first day is unknown, remembers the day the server held, and holds the range from it', async () => {
        const {chartLoad, page} = mount({maxPending: true, start: '2000-01-01'});
        post.mockResolvedValueOnce(answer(item(page.assetId)));
        await chartLoad.loadChartData();
        expect(askedItems()[0].date_range).toEqual({start: 'min', end: DAYS[2]});
        expect(firstDateOf('asset', page.assetId)).toBe(DAYS[0]);
        expect(page).toMatchObject({maxPending: false, start: DAYS[0]});
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: []})));
        await chartLoad.loadChartData();
        expect(askedItems()[0]).toMatchObject({date_range: {start: DAYS[0], end: DAYS[2]}, include_price: false});
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
    });

    it('starts from the first day when this session already knows it', async () => {
        const {chartLoad, page} = mount({maxPending: true, start: '2000-01-01'});
        rememberFirstDate('asset', page.assetId, DAYS[1]);
        post.mockResolvedValueOnce(answer(item(page.assetId, {prices: pricesOn(DAYS.slice(1))})));
        await chartLoad.loadChartData();
        expect(page).toMatchObject({maxPending: false, start: DAYS[1]});
        expect(askedItems()[0].date_range.start).toBe(DAYS[1]);
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS.slice(1));
    });
});

describe('the signals the server computes', () => {
    async function mountWithEma() {
        const mounted = mount({signals: [config('ema-1', 'ema')]});
        vi.spyOn(signalCatalogStore, 'load').mockResolvedValueOnce([EMA]);
        await mounted.chartLoad.catalogue.load();
        return mounted;
    }

    it('are asked with the prices, wait with a state of their own, and come back from the cache for the same chart', async () => {
        const {chartLoad, page} = await mountWithEma();
        const request = hold(post);
        const loading = chartLoad.loadChartData();
        expect(askedItems()[0].signals).toEqual([{instance_id: 'ema-1', signal_code: 'EMA', params: {}}]);
        expect(chartLoad.signalsLoading).toBe(true);
        request.resolve(answer(item(page.assetId, {signals: [emaResult()]})));
        await loading;
        expect(chartLoad.signalInstanceResults.map((result) => [result.config.id, result.status])).toEqual([['ema-1', 'ok']]);
        expect(chartLoad.signalsLoading).toBe(false);
        expect(chartLoad.signalRequestFailed).toBe(false);
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(1);
        expect(chartLoad.signalInstanceResults.map((result) => result.status)).toEqual(['ok']);
    });

    it('are said to have failed when their request fails, with the prices still on screen', async () => {
        const {chartLoad, page} = await mountWithEma();
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [emaResult()]})));
        await chartLoad.loadChartData();
        post.mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.loadChartData(true);
        expect(chartLoad.signalRequestFailed).toBe(true);
        expect(chartLoad.signalsLoading).toBe(false);
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
    });

    it('fail alone when one result cannot be read: the prices are shown and held, and the signals are asked again', async () => {
        const {chartLoad, page} = await mountWithEma();
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [{instance_id: 'ema-1', signal_code: 'EMA', status: 'invented'}]})));
        await chartLoad.loadChartData();
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
        expect(chartLoad.error).toBeNull();
        expect(chartLoad.signalRequestFailed).toBe(true);
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [emaResult()]})));
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(2);
        expect(askedItems()[0].include_price).toBe(false);
        expect(chartLoad.signalRequestFailed).toBe(false);
        expect(chartLoad.signalInstanceResults.map((result) => result.status)).toEqual(['ok']);
    });
});

describe('the rolling return and its compared assets', () => {
    /** A page whose rolling return is on screen, with one compared asset. */
    async function mountOnReturn() {
        const peerId = nextAssetId();
        const mounted = mount({mode: 'calendar-return', signals: [comparedAsset(peerId)]});
        post.mockResolvedValueOnce(answer(item(mounted.page.assetId, {signals: [rollingReturn(0.1)]}), item(peerId, {signals: [rollingReturn(0.2)], events: [dividend(DAYS[2])]})));
        await mounted.chartLoad.loadChartData();
        return {...mounted, peerId};
    }

    it('are asked together, and each one lands in its place', async () => {
        const {chartLoad, page, peerId, setComparisonEvents} = await mountOnReturn();
        const signals = [{instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: CALENDAR_RETURN_SIGNAL_CODE, params: {window_days: 7}}];
        expect(askedItems()).toMatchObject([
            {asset_id: page.assetId, include_price: true, signals},
            {asset_id: peerId, include_price: false, target_currency: 'USD', signals},
        ]);
        expect(chartLoad.calendarReturnView.state).toBe('ready');
        expect(valuesOf(chartLoad.calendarReturnView)).toEqual([0.1, 0.1, 0.1]);
        expect(valuesOf(chartLoad.calendarComparisonViews.get(peerId))).toEqual([0.2, 0.2, 0.2]);
        expect(chartLoad.calendarComparisonProblems.size).toBe(0);
        expect([...setComparisonEvents.mock.lastCall![0]].map(([id, events]) => [id, datesOf(events as Array<{date: string}>)])).toEqual([[peerId, [DAYS[2]]]]);
        expect(datesOf(chartLoad.events)).toEqual([DAYS[1]]);
    });

    it('do not ask the indicators, which this view does not draw', async () => {
        const {chartLoad, page} = mount({mode: 'calendar-return', signals: [config('ema-1', 'ema')]});
        vi.spyOn(signalCatalogStore, 'load').mockResolvedValueOnce([EMA]);
        await chartLoad.catalogue.load();
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [rollingReturn(0.1)]})));
        await chartLoad.loadChartData();
        expect(askedItems()[0].signals.map((signal: {signal_code: string}) => signal.signal_code)).toEqual([CALENDAR_RETURN_SIGNAL_CODE]);
    });

    it('keep one compared asset’s failure to that asset, name its problem, and ask again next time', async () => {
        const [failingId, readyId] = [nextAssetId(), nextAssetId()];
        const {chartLoad, page} = mount({mode: 'calendar-return', signals: [comparedAsset(failingId), comparedAsset(readyId)]});
        const partly = answer(item(page.assetId, {signals: [rollingReturn(0.1)]}), item(failingId, {signals: [rollingReturnWithout('failed')]}), item(readyId, {signals: [rollingReturn(0.2)]}));
        post.mockResolvedValue(partly);
        await chartLoad.loadChartData();
        expect(chartLoad.calendarReturnView.state).toBe('ready');
        expect(chartLoad.calendarComparisonViews.get(failingId)?.state).toBe('error');
        expect(chartLoad.calendarComparisonViews.get(readyId)?.state).toBe('ready');
        expect([...chartLoad.calendarComparisonProblems.keys()]).toEqual([failingId]);
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(2);
    });

    it('name the compared asset whose prices could not be converted', async () => {
        const peerId = nextAssetId();
        const {chartLoad, page} = mount({mode: 'calendar-return', signals: [comparedAsset(peerId)]});
        const issue = {code: 'rate_not_found', from_currency: 'GBP', to_currency: 'USD', first_date: DAYS[0], last_date: DAYS[0], count: 1};
        post.mockResolvedValueOnce(answer(item(page.assetId, {signals: [rollingReturn(0.1)]}), item(peerId, {signals: [rollingReturnWithout('failed')], fx_issues: [issue]})));
        await chartLoad.loadChartData();
        expect([...chartLoad.calendarComparisonFxFailures]).toEqual([peerId]);
    });

    it('keep their lines while the same data are asked again, a compared asset’s even when it is now unavailable', async () => {
        const {chartLoad, page, peerId} = await mountOnReturn();
        const request = hold(post);
        const loading = chartLoad.loadChartData(true);
        expect(chartLoad.calendarReturnView.state).toBe('loading');
        expect(valuesOf(chartLoad.calendarReturnView)).toEqual([0.1, 0.1, 0.1]);
        expect(valuesOf(chartLoad.calendarComparisonViews.get(peerId))).toEqual([0.2, 0.2, 0.2]);
        expect(chartLoad.signalsLoading).toBe(true);
        request.resolve(answer(item(page.assetId, {signals: [rollingReturn(0.3)]}), item(peerId, {signals: [rollingReturnWithout('unavailable')]})));
        await loading;
        expect(valuesOf(chartLoad.calendarReturnView)).toEqual([0.3, 0.3, 0.3]);
        expect(valuesOf(chartLoad.calendarComparisonViews.get(peerId))).toEqual([0.2, 0.2, 0.2]);
        expect(chartLoad.signalsLoading).toBe(false);
    });

    it('take the old lines away at once when the window changes, the compared assets’ events included', async () => {
        const {chartLoad, page, setComparisonEvents} = await mountOnReturn();
        page.windowDays = 30;
        const request = hold(post);
        const loading = chartLoad.loadChartData();
        expect(chartLoad.calendarReturnView).toMatchObject({state: 'loading', points: []});
        expect(chartLoad.calendarComparisonViews.size).toBe(0);
        expect(setComparisonEvents.mock.lastCall![0].size).toBe(0);
        // The prices do not depend on the window: they stay, and are not asked
        expect(chartLoad.loading).toBe(false);
        expect(askedItems()[0].include_price).toBe(false);
        request.resolve(answer(item(page.assetId, {signals: [rollingReturn(0.3)]})));
        await loading;
        expect(valuesOf(chartLoad.calendarReturnView)).toEqual([0.3, 0.3, 0.3]);
    });

    it.each([
        ['the request fails', () => Promise.reject(new Error('no answer'))],
        ['the answer does not hold the asset', () => Promise.resolve(answer())],
    ])('say the error and draw nothing when %s', async (_name, respond) => {
        const {chartLoad} = await mountOnReturn();
        post.mockImplementationOnce(respond);
        await chartLoad.loadChartData(true);
        expect(chartLoad.calendarReturnView).toMatchObject({state: 'error', points: []});
        expect(chartLoad.calendarComparisonViews.size).toBe(0);
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.signalsLoading).toBe(false);
    });

    const CHANGES: Array<[string, (page: PageState) => void]> = [
        ['the window', (page) => (page.windowDays = 30)],
        ['the view', (page) => (page.mode = 'price')],
        ['the compared assets', (page) => (page.signals = [comparedAsset(nextAssetId())])],
    ];

    it.each(CHANGES)('are not drawn from an answer that comes after %s changed, while its prices are', async (_name, change) => {
        const peerId = nextAssetId();
        const {chartLoad, page, setComparisonEvents} = mount({mode: 'calendar-return', signals: [comparedAsset(peerId)]});
        const request = hold(post);
        const loading = chartLoad.loadChartData();
        change(page);
        request.resolve(answer(item(page.assetId, {signals: [rollingReturn(0.1)]}), item(peerId, {signals: [rollingReturn(0.2)]})));
        await loading;
        expect(datesOf(chartLoad.chartData)).toEqual(DAYS);
        expect(chartLoad.calendarReturnView.points).toEqual([]);
        expect(chartLoad.calendarComparisonViews.size).toBe(0);
        expect(setComparisonEvents.mock.lastCall![0].size).toBe(0);
    });

    it.each(CHANGES)('do not turn to «error» for a request that fails after %s changed', async (_name, change) => {
        const {chartLoad, page} = await mountOnReturn();
        const request = hold(post);
        const loading = chartLoad.loadChartData(true);
        change(page);
        request.reject(new Error('too late'));
        await loading;
        expect(chartLoad.calendarReturnView.state).toBe('loading');
    });

    it('are emptied when the page moves to another asset', async () => {
        const {chartLoad} = await mountOnReturn();
        chartLoad.clearForAsset();
        expect(chartLoad.calendarReturnView).toMatchObject({state: 'idle', points: []});
        expect(chartLoad.calendarComparisonViews.size).toBe(0);
        expect(chartLoad.calendarSnapshotFingerprint).toBeNull();
    });
});

describe('the rolling return of the compared FX pairs', () => {
    const [EUR_USD, GBP_USD] = [comparedPair('EUR-USD'), comparedPair('GBP-USD')];
    const pairAnswer = (...values: number[]) => ({results: [], signal_results: values.map((value, index) => ({request_index: index, signals: [rollingReturn(value)]}))});
    const mountOnPairs = () => mount({mode: 'calendar-return', signals: [EUR_USD]});

    it('is drawn pair by pair, and goes away with the pair', async () => {
        const {chartLoad, page} = mountOnPairs();
        page.signals = [EUR_USD, GBP_USD];
        convert.mockResolvedValueOnce(pairAnswer(0.1, 0.2));
        await chartLoad.loadCalendarPairComparisons();
        expect(valuesOf(chartLoad.calendarPairViews.get(EUR_USD.id))).toEqual([0.1, 0.1, 0.1]);
        expect(valuesOf(chartLoad.calendarPairViews.get(GBP_USD.id))).toEqual([0.2, 0.2, 0.2]);
        page.signals = [];
        await chartLoad.loadCalendarPairComparisons();
        expect(chartLoad.calendarPairViews.size).toBe(0);
        expect(convert).toHaveBeenCalledTimes(1);
    });

    it('marks only the pair that could not be asked, and keeps the line of the one already held', async () => {
        const {chartLoad, page} = mountOnPairs();
        convert.mockResolvedValueOnce(pairAnswer(0.1));
        await chartLoad.loadCalendarPairComparisons();
        page.signals = [EUR_USD, GBP_USD];
        convert.mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.loadCalendarPairComparisons();
        expect(valuesOf(chartLoad.calendarPairViews.get(EUR_USD.id))).toEqual([0.1, 0.1, 0.1]);
        expect(chartLoad.calendarPairViews.get(GBP_USD.id)?.state).toBe('error');
    });

    const PAIR_MOVES: Array<[string, (mounted: ReturnType<typeof mount>) => void]> = [
        ['the view was left', ({page}) => (page.mode = 'price')],
        ['the asset changed', ({page}) => (page.assetId = nextAssetId())],
        ['the page was closed', ({page}) => (page.alive = false)],
        ['the account changed', () => transitionClientSession(`reader-${++session}`)],
        ['the page was emptied for another asset', ({chartLoad}) => chartLoad.clearForAsset()],
        ['the pairs were asked anew', ({chartLoad}) => void chartLoad.loadCalendarPairComparisons([])],
    ];

    it.each(PAIR_MOVES)('drops an answer that comes after %s', async (_name, move) => {
        const mounted = mountOnPairs();
        const request = hold(convert);
        const loading = mounted.chartLoad.loadCalendarPairComparisons();
        move(mounted);
        request.resolve(pairAnswer(0.1));
        await loading;
        expect(mounted.chartLoad.calendarPairViews.size).toBe(0);
    });

    it.each(PAIR_MOVES)('drops an error that comes after %s', async (_name, move) => {
        const mounted = mountOnPairs();
        const request = hold(convert);
        const loading = mounted.chartLoad.loadCalendarPairComparisons();
        move(mounted);
        request.reject(new Error('too late'));
        await loading;
        expect(mounted.chartLoad.calendarPairViews.size).toBe(0);
        expect(logged).not.toHaveBeenCalled();
    });
});

describe('what the page tells the module', () => {
    it('keeps the page’s own failure on the banner until the reader closes it or the page moves to another asset', () => {
        const {chartLoad} = mount();
        chartLoad.error = 'boom';
        expect(chartLoad.error).toBe('boom');
        chartLoad.error = null;
        expect(chartLoad.error).toBeNull();
        chartLoad.error = 'boom';
        chartLoad.clearForAsset();
        expect(chartLoad.error).toBeNull();
    });
});

describe('the signal catalogue', () => {
    it('keeps the catalogue it was given', async () => {
        const {chartLoad} = mount();
        vi.spyOn(signalCatalogStore, 'load').mockResolvedValueOnce([EMA]);
        await chartLoad.catalogue.load();
        expect(chartLoad.signalDefinitions).toEqual([EMA]);
        expect([...chartLoad.signalDefinitionsByType.keys()]).toEqual(['ema']);
        expect(chartLoad.signalCatalogFailed).toBe(false);
    });

    it('falls back to the local signals and says the catalogue failed', async () => {
        const {chartLoad} = mount();
        vi.spyOn(signalCatalogStore, 'load').mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.catalogue.load(true);
        expect(chartLoad.signalCatalogFailed).toBe(true);
        expect(chartLoad.signalDefinitions.length).toBeGreaterThan(0);
    });
});
