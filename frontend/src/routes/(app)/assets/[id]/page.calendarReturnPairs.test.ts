// @vitest-environment jsdom
/**
 * The asset detail page and the rolling returns of the FX pairs its chart compares (PERF-4).
 *
 * In the rolling-return view the page asks `POST /fx/currencies/convert` for the compared pairs. What was answered is not
 * asked again when the page is opened again, when the view is left and taken back, or when a live quote makes the chart
 * reload; the user's Refresh, a price catch-up, a rate written elsewhere and a failed call ask the server again.
 *
 * How it is tested: the real page with its chart settings, FX stores, signal caches, portfolio bus and request builders.
 * The API client is a fake server behind `zodiosApi` and `axiosInstance`. The chart is a stand-in of which only the
 * props are kept; its rolling returns carry the server's `epoch`, so a line says which answer drew it. The other
 * stand-ins are the currency graph and `notify`. The asset's own prices and return are not the subject.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

interface CalendarSignal {
    instance_id: string;
    signal_code: string;
    params: {window_days: number};
}
interface ConvertItem {
    from_amount: {code: string};
    to: string;
    date_range: {start: string; end: string};
    signals?: CalendarSignal[];
}

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    routes: vi.fn(),
    convert: vi.fn(),
    prices: vi.fn(),
    provider: vi.fn(),
    quote: vi.fn(),
    chart: {props: null as null | {overlaySignals?: Array<{data: Array<{date: string; value: number}>}>}},
}));
vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
        get_provider_assignments_api_v1_assets_provider_assignments_get: boundary.provider,
        get_current_prices_bulk_api_v1_assets_prices_current_post: boundary.quote,
        read_assets_bulk_api_v1_assets_get: vi.fn(async () => []),
    };
    const others = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (programmed[alias]) return programmed[alias];
                if (!others.has(alias))
                    others.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return others.get(alias);
            },
        },
    );
    return {zodiosApi, schemas, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.prices, get: vi.fn(async () => ({data: {}}))}};
});
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/components/charts/PriceChartFull.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.chart.props>) => {
        boundary.chart.props = props;
    },
}));

import {CALENDAR_RETURN_SIGNAL_CODE} from '$lib/features/signals/calendarReturn';
import {getRegisteredPairs, removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import {createSignalConfig, getLocalSignalDefinitions} from '$lib/features/signals/registry';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import AssetDetailPage from './+page.svelte';

/** Days long past: no live poll runs on them. */
const RANGE = {start: '2026-03-01', end: '2026-03-05'};
/** An end no clock reaches: the range includes today, so a page with a price provider polls the live quote. */
const OPEN_END = '2099-12-31';
const DAYS = ['2026-03-02', '2026-03-03'];
const ASSET = {id: 1, display_name: 'Alpha', currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1};
const PAIRS = ['EUR-USD', 'GBP-USD'];

const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});

/** The fake server: `epoch` is the state of its data, carried by every rolling return it answers. */
const server = {epoch: 1, down: false, routes: {items: [] as unknown[]}};

const isCalendar = (item: {signals?: CalendarSignal[]}) => item.signals?.some((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE) ?? false;
const windowOf = (item: ConvertItem) => item.signals!.find((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE)!.params.window_days;
const conversionName = (item: ConvertItem) => `${item.from_amount.code}>${item.to} ${windowOf(item)}d`;

const SUBJECT_VALUE: Record<string, number> = {EUR: 100, USD: 300};
const returnsOf = (from: string, epoch: number): Array<[string, number]> => DAYS.map((day, index) => [day, epoch * 1000 + SUBJECT_VALUE[from] + 7 + index / 2]);

function calendarSignal(signal: CalendarSignal, from: string) {
    const points = returnsOf(from, server.epoch).map(([date, value]) => ({
        date,
        value,
        provenance: {status: 'available', reference_target_date: '2026-02-23', current_price_date: date, current_price_days_back: 0, reference_price_date: '2026-02-23', reference_price_days_back: 0},
    }));
    return {instance_id: signal.instance_id, signal_code: signal.signal_code, status: 'ok', series: [{key: 'calendar_return', points}]};
}

async function convert(items: ConvertItem[]) {
    if (server.down && items.some(isCalendar)) throw Object.assign(new Error('conversions-down'), {response: {status: 503, headers: {}, data: {}}});
    const results = items.flatMap((item) => (isCalendar(item) ? [] : DAYS.map((day) => ({from_amount: {code: item.from_amount.code}, to_amount: {code: item.to}, conversion_date: day, rate: '1.1', backward_fill_info: null}))));
    const signalResults = items.flatMap((item, index) => (isCalendar(item) ? [{request_index: index, signals: item.signals!.map((signal) => calendarSignal(signal, item.from_amount.code))}] : []));
    return {results, signal_results: signalResults};
}

const asked = () =>
    boundary.convert.mock.calls
        .flatMap(([items]) => (items as ConvertItem[]).filter(isCalendar))
        .map(conversionName)
        .sort();
const EVERYTHING = ['EUR>USD 7d', 'USD>GBP 7d'];

const pairSignal = (pairSlug: string, inverted = false) => {
    const config = createSignalConfig(getLocalSignalDefinitions().find((candidate) => candidate.type === 'fx-pair')!, 0);
    return {...config, params: {...config.params, pairSlug, _inverted: inverted}};
};

let signals: ReturnType<typeof pairSignal>[] = [];

function saveCalendarAsset() {
    setPairSettings('asset-1', {...getSettingsForPair('asset-1', 'assets'), primaryView: 'calendar-return', calendarReturnWindow: {kind: 'custom', preset: '1m', customAmount: 1, customUnit: 'weeks'}, calendarReturnWindowAuto: false, signals});
}

const pageRoot = () => screen.getByTestId('asset-detail-page');
const chartBox = () => screen.getByTestId('asset-detail-chart');
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    for (let turn = 0; turn < 3; turn += 1) {
        await waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
        await flush();
    }
}

/** The compared pairs the chart says it has drawn, by signal id. */
const readyPairs = () => (chartBox().getAttribute('data-calendar-pair-comparison-ready') ?? '').split(',').filter(Boolean).sort();
const allPairs = () => signals.map((signal) => signal.id).sort();
/** The lines of the compared pairs, as the chart was handed them. */
const lines = () => (boundary.chart.props?.overlaySignals ?? []).map((signal) => signal.data.map((point) => [point.date, point.value]));
const expectedLines = (epoch: number) => [returnsOf('EUR', epoch), returnsOf('USD', epoch)];

async function open() {
    boundary.chart.props = null;
    const page = render(AssetDetailPage, {props: {data: {assetId: 1}}});
    await waitFor(() => expect(chartBox()).toHaveAttribute('data-primary-mode', 'calendar-return'));
    await settled();
    return page;
}

async function openWithLines(epoch: number) {
    const page = await open();
    await waitFor(() => expect(readyPairs()).toEqual(allPairs()));
    await waitFor(() => expect(lines()).toEqual(expectedLines(epoch)));
    await settled();
    return page;
}

/** Comes back to the page: waits for the chart to say it drew both pairs, says what was asked to draw them, then checks the lines. */
async function revisit({asking, epoch}: {asking: string[]; epoch: number}) {
    await open();
    await waitFor(() => expect(readyPairs()).toEqual(allPairs()));
    await settled();
    expect(asked(), 'what the page asked').toEqual(asking);
    expect(lines()).toEqual(expectedLines(epoch));
}

function forgetCalls() {
    boundary.convert.mockClear();
    boundary.prices.mockClear();
}

async function visitAndLeave() {
    const page = await openWithLines(1);
    expect(asked(), 'precondition: the first visit asks every compared pair').toEqual(EVERYTHING);
    page.unmount();
    forgetCalls();
}

const refresh = () => fireEvent.click(screen.getByTestId('asset-detail-refresh-btn'));

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    session += 1;
    transitionClientSession(`perf4-detail-${session}`);
    requestPortfolioRefresh();
    for (const slug of PAIRS) removeFxStore(slug);
    invalidateFxRoutes();
    setDateRange(RANGE.start, RANGE.end);
    signals = [pairSignal('EUR-USD'), pairSignal('GBP-USD', true)];
    saveCalendarAsset();
    Object.assign(server, {epoch: 1, down: false, routes: {items: [route('EUR', 'USD'), route('GBP', 'USD')]}});
    boundary.assets.mockReset().mockImplementation(async () => [ASSET]);
    boundary.routes.mockReset().mockImplementation(async () => server.routes);
    boundary.provider.mockReset().mockImplementation(async () => []);
    boundary.quote.mockReset().mockImplementation(async () => ({results: []}));
    boundary.convert.mockReset().mockImplementation(convert);
    boundary.prices.mockReset().mockImplementation(async (_url: string, items: Array<{asset_id: number; signals?: CalendarSignal[]}>) => ({
        data: {items: items.map((item) => ({asset_id: item.asset_id, prices: [], signals: (item.signals ?? []).map((signal) => calendarSignal(signal, 'EUR'))}))},
    }));
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('asset detail — coming back to the compared pairs it holds (PERF-4)', () => {
    it('opened again, it asks no compared pair and draws the same lines', async () => {
        await visitAndLeave();
        server.epoch = 2;

        await revisit({asking: [], epoch: 1});
    });

    it('comparing pairs that have no configured route, it asks nothing when opened again, and registers no store for them', async () => {
        server.routes = {items: []};
        await visitAndLeave();
        expect(getRegisteredPairs(), 'precondition: the «Add pair» dialog sees no pair').toEqual([]);
        server.epoch = 2;

        await revisit({asking: [], epoch: 1});
        expect(getRegisteredPairs()).toEqual([]);
    });

    it('leaving the rolling-return view and coming back asks nothing', async () => {
        await openWithLines(1);
        forgetCalls();
        server.epoch = 2;

        await fireEvent.click(screen.getByTestId('asset-chart-primary-price'));
        await waitFor(() => expect(chartBox()).toHaveAttribute('data-primary-mode', 'price'));
        await settled();
        await fireEvent.click(screen.getByTestId('asset-chart-primary-calendar-return'));
        await waitFor(() => expect(chartBox()).toHaveAttribute('data-primary-mode', 'calendar-return'));
        await waitFor(() => expect(readyPairs()).toEqual(allPairs()));
        await settled();

        expect(asked()).toEqual([]);
        await waitFor(() => expect(lines()).toEqual(expectedLines(1)));
    });
});

describe('asset detail — when the compared pairs are asked again (PERF-4)', () => {
    it('Refresh asks the compared pairs again, and draws the new answer', async () => {
        server.routes = {items: []};
        await openWithLines(1);
        forgetCalls();
        server.epoch = 2;

        await refresh();

        await waitFor(() => expect(asked()).toEqual(EVERYTHING));
        await waitFor(() => expect(lines()).toEqual(expectedLines(2)));
    });

    it('after Refresh, the page opened again holds the new answer', async () => {
        server.routes = {items: []};
        const page = await openWithLines(1);
        forgetCalls();
        server.epoch = 2;
        await refresh();
        await waitFor(() => expect(asked(), 'precondition: the pairs were asked again').toEqual(EVERYTHING));
        await waitFor(() => expect(lines()).toEqual(expectedLines(2)));
        await settled();
        page.unmount();
        forgetCalls();
        server.epoch = 3;

        await revisit({asking: [], epoch: 2});
    });

    it('a price catch-up asks the server for them', async () => {
        await openWithLines(1);
        forgetCalls();
        server.epoch = 2;

        notifyPricesCaughtUp();

        await waitFor(() => expect(lines()).toEqual(expectedLines(2)));
        expect(asked()).toEqual(EVERYTHING);
    });

    it.each([
        {trigger: 'a rate written elsewhere', act: () => notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate')},
        {trigger: 'a price catch-up while the page was away', act: () => notifyPricesCaughtUp()},
    ])('after $trigger, the next visit asks them', async ({act}) => {
        await visitAndLeave();
        act();
        server.epoch = 2;

        await openWithLines(2);

        expect(asked()).toEqual(EVERYTHING);
    });

    it('a call that failed is asked again at the next visit', async () => {
        server.down = true;
        const page = await open();
        await waitFor(() => expect(chartBox().getAttribute('data-calendar-pair-comparison-error'), 'precondition: both pairs say they failed').not.toBe(''));
        expect(asked(), 'precondition: the pairs were asked').toEqual(EVERYTHING);
        page.unmount();
        forgetCalls();
        server.down = false;

        await openWithLines(1);

        expect(asked()).toEqual(EVERYTHING);
    });
});

describe('asset detail — the live quote (PERF-4)', () => {
    it('the chart reload a live quote sets off asks no compared pair again, and the page opened again holds them', async () => {
        setDateRange(RANGE.start, OPEN_END);
        boundary.provider.mockImplementation(async () => [{asset_id: 1, provider_code: 'mockprov', identifier: 'ALPHA', identifier_type: 'TICKER'}]);
        // Each quote waits for the case, so that it lands on a page that has finished loading.
        const quotes: Array<() => void> = [];
        boundary.quote.mockImplementation(
            () =>
                new Promise((resolve) => {
                    quotes.push(() => {
                        // The API client's interceptor puts every live quote on the portfolio bus.
                        notifyPortfolioMutation('POST', '/api/v1/assets/prices/current');
                        resolve({results: [{asset_id: 1, value: '123.4', currency: 'USD', as_of_date: DAYS[1]}]});
                    });
                }),
        );
        const page = await openWithLines(1);
        await waitFor(() => expect(quotes, 'precondition: the page polls the live quote').not.toEqual([]));
        forgetCalls();
        server.epoch = 2;

        quotes[quotes.length - 1]();

        await waitFor(() => expect(boundary.prices, 'precondition: the quote made the chart reload from the server').toHaveBeenCalled());
        await settled();
        await waitFor(() => expect(readyPairs()).toEqual(allPairs()));
        expect(asked(), 'the reload asked no compared pair').toEqual([]);
        expect(lines()).toEqual(expectedLines(1));
        page.unmount();
        forgetCalls();

        await revisit({asking: [], epoch: 1});
    });
});
