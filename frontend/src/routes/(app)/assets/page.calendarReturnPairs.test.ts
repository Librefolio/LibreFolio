// @vitest-environment jsdom
/**
 * The asset list and the rolling returns of the FX pairs its cards compare (PERF-4).
 *
 * In the rolling-return view the list asks `POST /fx/currencies/convert` for the pairs the cards compare. What was
 * answered is not asked again when the list is opened again or when a card leaves the view and comes back; only a pair
 * that is missing is asked. A refresh the user asks for, a price catch-up, a rate written elsewhere and a failed call
 * ask the server again; the live quote poll does not.
 *
 * How it is tested: the real page with its chart settings, FX stores, signal caches, portfolio bus and request builders.
 * The API client is a fake server behind `zodiosApi` and `axiosInstance`; its rolling returns carry the server's
 * `epoch`, so a line says which answer drew it. The asset card is a stand-in of which only the props are kept: the case
 * reads the lines the page hands each card and calls its callbacks. The other stand-ins are the price worker pool (run
 * in place), the currency graph and `notify`. The cards' own prices and returns are not the subject, and the server
 * answers them with nothing.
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
interface CardProps {
    asset: {id: number};
    calendarOverlaySignals?: Array<{data: Array<{date: string; value: number}>}>;
    livePrice?: number | null;
    onprimaryviewchange: (assetId: number, view: string) => void;
    onrefresh: (asset: {id: number}) => unknown;
}

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    routes: vi.fn(),
    convert: vi.fn(),
    prices: vi.fn(),
    quote: vi.fn(),
    cards: new Map<number, unknown>(),
}));
vi.mock('$lib/api', () => {
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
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
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.prices, get: vi.fn(async () => ({data: {}}))}};
});
vi.mock('$lib/workers/priceProcessingPool', async () => {
    const {processPriceRequest} = await import('$lib/workers/priceProcessing.worker');
    return {processPriceItemsInParallel: async (items: unknown[]) => processPriceRequest({items})};
});
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/features/assets/AssetCard.svelte', () => ({
    default: (_anchor: unknown, props: CardProps) => {
        boundary.cards.set(props.asset.id, props);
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
import AssetListPage from './+page.svelte';

/** Days long past: no live poll runs on them. */
const RANGE = {start: '2026-03-01', end: '2026-03-05'};
/** An end no clock reaches: the range includes today, so the list polls the live quotes. */
const OPEN_END = '2099-12-31';
const DAYS = ['2026-03-02', '2026-03-03'];
const PAIRS = ['EUR-USD', 'GBP-USD'];

const asset = (id: number, name: string) => ({id, display_name: name, currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1});
const ASSETS = [asset(1, 'Alpha'), asset(2, 'Beta')];
const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});
const ROUTES = {items: [route('EUR', 'USD'), route('GBP', 'USD')]};

/** The fake server: `epoch` is the state of its data, carried by every rolling return it answers. */
const server = {epoch: 1, down: false, routes: ROUTES as {items: unknown[]}};

const isCalendar = (item: {signals?: CalendarSignal[]}) => item.signals?.some((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE) ?? false;
const windowOf = (item: ConvertItem) => item.signals!.find((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE)!.params.window_days;
const conversionName = (item: ConvertItem) => `${item.from_amount.code}>${item.to} ${windowOf(item)}d`;

/** The return of the pair asked from `from`, as the server holds it at `epoch`. */
const SUBJECT_VALUE: Record<string, number> = {EUR: 100, GBP: 200, USD: 300};
const returnsOf = (from: string, epoch: number): Array<[string, number]> => DAYS.map((day, index) => [day, epoch * 1000 + SUBJECT_VALUE[from] + 7 + index / 2]);

async function convert(items: ConvertItem[]) {
    if (server.down && items.some(isCalendar)) throw Object.assign(new Error('conversions-down'), {response: {status: 503, headers: {}, data: {}}});
    const results = items.flatMap((item) => (isCalendar(item) ? [] : DAYS.map((day) => ({from_amount: {code: item.from_amount.code}, to_amount: {code: item.to}, conversion_date: day, rate: '1.1', backward_fill_info: null}))));
    const signalResults = items.flatMap((item, index) => {
        if (!isCalendar(item)) return [];
        const points = returnsOf(item.from_amount.code, server.epoch).map(([date, value]) => ({
            date,
            value,
            provenance: {status: 'available', reference_target_date: '2026-02-23', current_price_date: date, current_price_days_back: 0, reference_price_date: '2026-02-23', reference_price_days_back: 0},
        }));
        return [{request_index: index, signals: item.signals!.map((signal) => ({instance_id: signal.instance_id, signal_code: signal.signal_code, status: 'ok', series: [{key: 'calendar_return', points}]}))}];
    });
    return {results, signal_results: signalResults};
}

/** The rolling returns asked of the conversions, by name, over all the calls made since the calls were last forgotten. */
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

/** The saved settings of a card: the rolling-return view over one week, chosen by the user, with the pairs it compares. */
function saveCalendarCard(assetId: number, signals: ReturnType<typeof pairSignal>[]) {
    const key = `asset-${assetId}`;
    setPairSettings(key, {...getSettingsForPair(key, 'assets'), primaryView: 'calendar-return', calendarReturnWindow: {kind: 'custom', preset: '1m', customAmount: 1, customUnit: 'weeks'}, calendarReturnWindowAuto: false, signals});
}

const card = (assetId: number) => boundary.cards.get(assetId) as CardProps;
const linesOf = (assetId: number) => (card(assetId).calendarOverlaySignals ?? []).map((signal) => signal.data.map((point) => [point.date, point.value]));

/** Card 1 compares EUR-USD; card 2 the same, and GBP-USD turned. */
function expectLines(epoch: number) {
    expect(linesOf(1), 'the lines of the first card').toEqual([returnsOf('EUR', epoch)]);
    expect(linesOf(2), 'the lines of the second card').toEqual([returnsOf('EUR', epoch), returnsOf('USD', epoch)]);
}

const pageRoot = () => screen.getByTestId('assets-page');
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    for (let turn = 0; turn < 3; turn += 1) {
        await waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
        await flush();
    }
}

function forgetCalls() {
    boundary.convert.mockClear();
    boundary.prices.mockClear();
}

/** Opens the list and waits until both cards drew their compared pairs and nothing is in flight. */
async function open() {
    boundary.cards.clear();
    const page = render(AssetListPage);
    await waitFor(() => {
        expect(card(1), 'the first card is on screen').toBeDefined();
        expect(card(2), 'the second card is on screen').toBeDefined();
    });
    await settled();
    return page;
}

async function openWithLines(epoch: number) {
    const page = await open();
    await waitFor(() => expectLines(epoch));
    await settled();
    return page;
}

/** Comes back to the list: waits for both cards to draw their pairs, says what was asked to draw them, then checks the lines. */
async function revisit({asking, drawing}: {asking: string[]; drawing: () => void}) {
    await open();
    await waitFor(() =>
        expect(
            [linesOf(1).length, linesOf(2).length].every((count) => count > 0),
            'both cards drew their compared pairs',
        ).toBe(true),
    );
    await settled();
    expect(asked(), 'what the list asked').toEqual(asking);
    drawing();
}

/** The first visit, which fills whatever the page keeps; then the list is left. */
async function visitAndLeave() {
    const page = await openWithLines(1);
    expect(asked(), 'precondition: the first visit asks every compared pair').toEqual(EVERYTHING);
    page.unmount();
    forgetCalls();
}

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    // A session of its own, no FX store, and «Aggiorna» on the real bus: no case may find what another one left.
    session += 1;
    transitionClientSession(`perf4-assets-${session}`);
    requestPortfolioRefresh();
    for (const slug of PAIRS) removeFxStore(slug);
    invalidateFxRoutes();
    setDateRange(RANGE.start, RANGE.end);
    saveCalendarCard(1, [pairSignal('EUR-USD')]);
    saveCalendarCard(2, [pairSignal('EUR-USD'), pairSignal('GBP-USD', true)]);
    Object.assign(server, {epoch: 1, down: false, routes: ROUTES});
    boundary.assets.mockReset().mockImplementation(async () => ASSETS);
    boundary.routes.mockReset().mockImplementation(async () => server.routes);
    boundary.convert.mockReset().mockImplementation(convert);
    boundary.quote.mockReset().mockImplementation(async () => ({data: {results: []}}));
    boundary.prices.mockReset().mockImplementation(async (url: string, items: Array<{asset_id: number}>) => (url === '/api/v1/assets/prices/current' ? boundary.quote() : {data: {items: items.map((item) => ({asset_id: item.asset_id}))}}));
    // The page logs the failures these cases make, and the stand-in API's empty answers.
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('asset list — coming back to the compared pairs it holds (PERF-4)', () => {
    it('opened again, it asks no compared pair and draws the same lines', async () => {
        await visitAndLeave();
        expect(getRegisteredPairs().sort(), 'precondition: the configured pairs got their store during the first visit, after the compared pairs were asked').toEqual(PAIRS);
        // Had it asked again, the lines would carry the new epoch.
        server.epoch = 2;

        await revisit({asking: [], drawing: () => expectLines(1)});
    });

    it('comparing pairs that have no configured route, it asks nothing when opened again, and registers no store for them', async () => {
        server.routes = {items: []};
        await visitAndLeave();
        expect(getRegisteredPairs(), 'precondition: the «Add pair» dialog sees no pair').toEqual([]);
        server.epoch = 2;

        await revisit({asking: [], drawing: () => expectLines(1)});
        expect(getRegisteredPairs()).toEqual([]);
    });

    it('a card leaving the rolling-return view and coming back asks nothing', async () => {
        await openWithLines(1);
        // Away and back once before measuring: by then every configured pair has its store, so only the switch is measured.
        card(2).onprimaryviewchange(2, 'percentage');
        await settled();
        card(2).onprimaryviewchange(2, 'calendar-return');
        await settled();
        forgetCalls();
        server.epoch = 2;

        card(2).onprimaryviewchange(2, 'percentage');
        await waitFor(() => expect(linesOf(2)).toEqual([]));
        await settled();
        card(2).onprimaryviewchange(2, 'calendar-return');
        await waitFor(() => expect(linesOf(2)).toHaveLength(2));
        await settled();

        expect(asked()).toEqual([]);
    });

    it('after a card compares one pair more, only that pair is asked', async () => {
        server.routes = {items: []};
        await visitAndLeave();
        saveCalendarCard(1, [...getSettingsForPair('asset-1', 'assets').signals, pairSignal('GBP-USD')] as ReturnType<typeof pairSignal>[]);
        server.epoch = 2;

        await revisit({asking: ['GBP>USD 7d'], drawing: () => expect(linesOf(1)).toEqual([returnsOf('EUR', 1), returnsOf('GBP', 2)])});
    });
});

describe('asset list — when the compared pairs are asked again (PERF-4)', () => {
    const GESTURES = [
        {gesture: 'the Refresh button', act: () => fireEvent.click(screen.getByTestId('assets-refresh-button'))},
        {gesture: 'a card’s own Refresh', act: () => void card(1).onrefresh({id: 1})},
    ];

    it.each(GESTURES)('$gesture asks the compared pairs again', async ({act}) => {
        // The compared pairs with no configured route: no store invalidation can stand in for the page's gesture.
        server.routes = {items: []};
        await openWithLines(1);
        forgetCalls();
        server.epoch = 2;

        await act();

        await waitFor(() => expect(asked()).toContain('EUR>USD 7d'));
        await waitFor(() => expect(linesOf(1)).toEqual([returnsOf('EUR', 2)]));
    });

    it('after the Refresh button, the list opened again holds the new answer', async () => {
        server.routes = {items: []};
        await openWithLines(1).then(async (page) => {
            forgetCalls();
            server.epoch = 2;
            await fireEvent.click(screen.getByTestId('assets-refresh-button'));
            await waitFor(() => expect(asked(), 'precondition: the pairs were asked again').toEqual(EVERYTHING));
            await waitFor(() => expectLines(2));
            await settled();
            page.unmount();
        });
        forgetCalls();
        server.epoch = 3;

        await revisit({asking: [], drawing: () => expectLines(2)});
    });

    it('a price catch-up asks the server for them', async () => {
        await openWithLines(1);
        forgetCalls();
        server.epoch = 2;

        notifyPricesCaughtUp();

        await waitFor(() => expectLines(2));
        expect(asked()).toEqual(EVERYTHING);
    });

    it.each([
        {trigger: 'a rate written elsewhere', act: () => notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate')},
        {trigger: 'a price catch-up while the list was away', act: () => notifyPricesCaughtUp()},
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
        expect(asked(), 'precondition: the pairs were asked').toEqual(EVERYTHING);
        expect(linesOf(1), 'precondition: no line was drawn').toEqual([]);
        page.unmount();
        forgetCalls();
        server.down = false;

        await openWithLines(1);

        expect(asked()).toEqual(EVERYTHING);
    });
});

describe('asset list — the live quote poll (PERF-4)', () => {
    it('a live quote asks no compared pair again, and the list opened again holds them', async () => {
        setDateRange(RANGE.start, OPEN_END);
        // Each poll waits for the case, so that its quote lands on a list that has finished loading.
        const quotes: Array<() => void> = [];
        boundary.quote.mockImplementation(
            () =>
                new Promise((resolve) => {
                    quotes.push(() => {
                        // The API client's interceptor puts every live quote on the portfolio bus.
                        notifyPortfolioMutation('POST', '/api/v1/assets/prices/current');
                        resolve({data: {results: ASSETS.map(({id}) => ({asset_id: id, value: '123.4', currency: 'USD', as_of_date: DAYS[1]}))}});
                    });
                }),
        );
        const page = await openWithLines(1);
        await waitFor(() => expect(quotes, 'precondition: the list polls the live quotes').not.toEqual([]));
        forgetCalls();
        server.epoch = 2;

        quotes[quotes.length - 1]();

        await waitFor(() => expect(card(1).livePrice, 'precondition: the quote reached the card').toBe(123.4));
        await settled();
        expect(asked(), 'the poll asked no compared pair').toEqual([]);
        expectLines(1);
        page.unmount();
        forgetCalls();

        await revisit({asking: [], drawing: () => expectLines(1)});
    });
});
