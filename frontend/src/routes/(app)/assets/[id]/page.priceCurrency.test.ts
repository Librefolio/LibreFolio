// @vitest-environment jsdom
/**
 * The price in the header of the asset detail page, when the reader picks another currency.
 *
 * The header writes a price, its currency and its change over the period. The three come from different answers: the chart's
 * prices or the live quote, and the change asked apart. While the prices of the new currency are on their way, and when they
 * cannot be read, no price may stand beside a currency it is not in, and no change beside a price in another currency.
 *
 * How it is tested: the real page, with its header, its currency selector, its chart load, its live updates and its price
 * stores. The API client is a fake server behind `zodiosApi` and `axiosInstance`; the chart, the currency graph and `notify`
 * are stand-ins. Invented prices: 10 in dollars, 9 in euro, so a figure says which currency it is in; the change is 1 in
 * dollars and 2 in euro, 3 and 4 beside a live quote.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

interface PriceItem {
    asset_id: number;
    target_currency?: string;
    include_price?: boolean;
}
interface ConvertItem {
    from_amount: {code: string; amount: string};
    to: string;
    date_range: {start: string; end: string};
}

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    routes: vi.fn(),
    prices: vi.fn(),
    changes: vi.fn(),
    provider: vi.fn(),
    quote: vi.fn(),
    convert: vi.fn(),
}));
vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const currency = (code: string) => ({code, name: code, symbol: code, flag_emoji: '', country_codes: [], country_names: []});
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        list_currencies_api_v1_utilities_currencies_get: vi.fn(async () => ({items: ['EUR', 'GBP', 'USD'].map(currency)})),
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
        get_provider_assignments_api_v1_assets_provider_assignments_get: boundary.provider,
        get_current_prices_bulk_api_v1_assets_prices_current_post: boundary.quote,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        read_assets_bulk_api_v1_assets_get: vi.fn(async () => []),
        post: boundary.changes,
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
vi.mock('$lib/components/charts/PriceChartFull.svelte', () => ({default: () => {}}));

import {_} from '$lib/i18n';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getAssetPriceStore, invalidateAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
import AssetDetailPage from './+page.svelte';

const DAYS = ['2026-03-02', '2026-03-03'];
/** Days long past: no live poll runs on them. */
const RANGE = {start: '2026-03-01', end: '2026-03-05'};
/** An end no clock reaches: the range includes today, so a page with a price provider polls the live quote. */
const OPEN_END = '2099-12-31';
const ALPHA = {id: 1, display_name: 'Alpha', currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1};

const CLOSE: Record<string, string> = {USD: '10', EUR: '9'};
const pricesIn = (currency: string) => DAYS.map((date) => ({date, close: CLOSE[currency], currency, ...(currency === 'USD' ? {} : {original_close: CLOSE.USD, original_currency: 'USD'})}));
const priceAnswer = (items: PriceItem[]) => ({data: {items: items.map((item) => ({asset_id: item.asset_id, prices: item.include_price === false ? [] : pricesIn(item.target_currency ?? 'USD'), events: [], signals: []}))}});
const change = (amount: string) => ({reference_date: DAYS[0], change_abs: amount, change_ratio: '0.1'});
const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});

/** What the header writes: the price, the currency beside it and the change in brackets (`null`: not written). */
function header() {
    const text = (testId: string) => screen.queryByTestId(testId)?.textContent?.trim() ?? null;
    return {price: text('asset-detail-live-price'), currency: text('asset-price-summary-currency'), change: text('asset-price-summary-range-delta-abs')};
}
const chartState = () => screen.getByTestId('asset-detail-chart').getAttribute('data-series-state');
/** The page's banner, `null` when it says nothing. */
const banner = () => screen.queryByTestId('asset-detail-error-banner')?.textContent ?? null;
const failureSentence = () => get(_)('assetDetail.pricesLoadFailed');

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    for (let turn = 0; turn < 3; turn += 1) {
        await waitFor(() => expect(screen.getByTestId('asset-detail-page')).toHaveAttribute('data-busy', 'false'));
        await flush();
    }
}

async function open() {
    render(AssetDetailPage, {props: {data: {assetId: ALPHA.id}}});
    await settled();
}

const selector = () => within(screen.getByTestId('asset-detail-filter-bar')).getByRole('combobox');

/** Picks the currency in the header, as the reader does. */
async function pick(currency: string) {
    await fireEvent.click(selector());
    await fireEvent.click(await screen.findByTestId(`search-select-option-${currency}`));
    await waitFor(() => expect(selector(), 'precondition: the selector shows the currency picked').toHaveTextContent(currency));
}

/** The next price request waits for the case. */
function holdPrices() {
    let settle!: {resolve: (value: unknown) => void; reject: (reason: unknown) => void};
    const answer = new Promise((resolve, reject) => (settle = {resolve, reject}));
    boundary.prices.mockImplementationOnce(() => answer);
    return settle;
}

/** Every quote and every conversion of a quote waits for the case, the last one asked settled by `next…`. */
function holdQuotes() {
    const quotes: Array<(value: unknown) => void> = [];
    const conversions: Array<(value: unknown) => void> = [];
    boundary.provider.mockImplementation(async () => [{asset_id: ALPHA.id, provider_code: 'mockprov', identifier: 'ALPHA', identifier_type: 'TICKER'}]);
    boundary.quote.mockImplementation(() => new Promise((resolve) => quotes.push(resolve)));
    boundary.convert.mockImplementation((items: ConvertItem[]) => (items[0]?.from_amount.amount === '123.4' ? new Promise((resolve) => conversions.push(resolve)) : Promise.resolve({results: []})));
    const last = async (waiting: Array<(value: unknown) => void>, count: number) => {
        await waitFor(() => expect(waiting.length, 'precondition: the page asked').toBeGreaterThanOrEqual(count));
        return waiting[waiting.length - 1];
    };
    return {
        quotesAsked: () => quotes.length,
        /** The quote of the poll that started last, dated on the chart's last day: 123.4 dollars. */
        landQuote: async (atLeast: number, amount: string) => (await last(quotes, atLeast))({results: [{asset_id: ALPHA.id, value: '123.4', currency: 'USD', as_of_date: DAYS[1], range_change: change(amount)}]}),
        landConversion: async (amount: string | null) => (await last(conversions, 1))({results: amount === null ? [] : [{to_amount: {code: 'EUR', amount}}]}),
    };
}

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    session += 1;
    transitionClientSession(`price-currency-${session}`);
    requestPortfolioRefresh();
    invalidateAssetPriceStore(ALPHA.id);
    invalidateFxRoutes();
    setDateRange(RANGE.start, RANGE.end);
    setPairSettings('asset-1', {...getSettingsForPair('asset-1', 'assets'), primaryView: 'absolute', signals: []});
    boundary.assets.mockReset().mockImplementation(async () => [ALPHA]);
    boundary.routes.mockReset().mockImplementation(async () => ({items: [route('EUR', 'USD')]}));
    boundary.provider.mockReset().mockImplementation(async () => []);
    boundary.quote.mockReset().mockImplementation(async () => ({results: []}));
    boundary.convert.mockReset().mockImplementation(async () => ({results: []}));
    boundary.prices.mockReset().mockImplementation(async (_url: string, items: PriceItem[]) => priceAnswer(items));
    boundary.changes.mockReset().mockImplementation(async (_path: string, items: PriceItem[]) => ({items: items.map((item) => ({asset_id: item.asset_id, range_change: change(item.target_currency === 'EUR' ? '2' : '1')}))}));
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

const IN_DOLLARS = {price: '10.00', currency: 'USD', change: '(+1.00)'};
const IN_EURO = {price: '9.00', currency: 'EUR', change: '(+2.00)'};

describe('asset detail — the price in the header and its currency', () => {
    it('while the prices of the new currency are on their way, the price keeps its own currency, with no change beside it', async () => {
        await open();
        await waitFor(() => expect(header(), 'precondition: the dollar price and its change').toEqual(IN_DOLLARS));

        const request = holdPrices();
        await pick('EUR');
        // The change in euro is answered before the prices: it must not stand beside the dollar one
        await waitFor(() => expect(boundary.changes.mock.lastCall![1][0], 'precondition: the change was asked in euro').toMatchObject({target_currency: 'EUR'}));
        await flush();
        expect(header()).toEqual({price: '10.00', currency: 'USD', change: null});

        request.resolve(priceAnswer([{asset_id: ALPHA.id, target_currency: 'EUR'}]));
        await settled();
        await waitFor(() => expect(header()).toEqual(IN_EURO));
    });

    it('when the prices of the new currency cannot be read, no price is left, and the page says so; the first currency brings it back', async () => {
        await open();
        const request = holdPrices();
        await pick('EUR');
        request.reject(new Error('no answer'));
        await settled();

        expect(header()).toEqual({price: null, currency: null, change: null});
        expect(banner()).toContain(failureSentence());
        expect(chartState()).toBe('error');

        await pick('USD');
        await settled();
        await waitFor(() => expect(header()).toEqual(IN_DOLLARS));
        expect(banner()).toBeNull();
        expect(chartState()).toBe('ready');
    });

    it('when they cannot be read but some are held, shows the held one in its currency, with no change, and the page says so', async () => {
        await open();
        const store = getAssetPriceStore(ALPHA.id, 'EUR');
        store.merge([{date: DAYS[0], close: 9, currency: 'EUR'}] as Parameters<typeof store.merge>[0]);
        const request = holdPrices();
        await pick('EUR');
        request.reject(new Error('no answer'));
        await settled();

        expect(boundary.changes.mock.lastCall![1][0], 'precondition: the change was asked in euro').toMatchObject({target_currency: 'EUR'});
        expect(header()).toEqual({...IN_EURO, change: null});
        expect(banner()).toContain(failureSentence());
        expect(chartState()).toBe('ready');
    });

    it('while another period loads, no change of the new period stands beside the price of the old one', async () => {
        await open();
        await waitFor(() => expect(header(), 'precondition: the price and its change').toEqual(IN_DOLLARS));
        const request = holdPrices();
        boundary.changes.mockClear();
        boundary.changes.mockImplementation(async (_path: string, items: PriceItem[]) => ({items: items.map((item) => ({asset_id: item.asset_id, range_change: change('7')}))}));
        await fireEvent.click(screen.getByTestId('date-preset-1m'));
        await waitFor(() => expect(boundary.changes, 'precondition: the change of the new period was asked').toHaveBeenCalled());
        await flush();
        expect(header()).toEqual({price: '10.00', currency: 'USD', change: null});

        request.resolve(priceAnswer([{asset_id: ALPHA.id}]));
        await settled();
        await waitFor(() => expect(header()).toEqual({price: '10.00', currency: 'USD', change: '(+7.00)'}));
    });

    it('a Refresh of the same period leaves the price and its change on screen while it loads, and when it fails', async () => {
        await open();
        await waitFor(() => expect(header(), 'precondition: the price and its change').toEqual(IN_DOLLARS));
        boundary.prices.mockClear();
        const request = holdPrices();
        await fireEvent.click(screen.getByTestId('asset-detail-refresh-btn'));
        await waitFor(() => expect(boundary.prices, 'precondition: the prices were asked again').toHaveBeenCalled());
        await flush();
        expect(header()).toEqual(IN_DOLLARS);

        request.reject(new Error('no answer'));
        await settled();
        expect(header()).toEqual(IN_DOLLARS);
        expect(banner()).toBeNull();
    });

    it('a last price left in dollars for want of a rate says dollars, with no change in euro beside it', async () => {
        await open();
        const [first, last] = [pricesIn('EUR')[0], pricesIn('USD')[1]];
        boundary.prices.mockImplementationOnce(async () => ({data: {items: [{asset_id: ALPHA.id, prices: [first, last], events: [], signals: []}]}}));
        await pick('EUR');
        await settled();
        await waitFor(() => expect(boundary.changes.mock.lastCall![1][0], 'precondition: the change was asked in euro').toMatchObject({target_currency: 'EUR'}));
        await flush();

        expect(header()).toEqual({price: '10.00', currency: 'USD', change: null});
    });

    it('prices that name no currency are read in the one they were asked in', async () => {
        await open();
        boundary.prices.mockImplementationOnce(async () => ({data: {items: [{asset_id: ALPHA.id, prices: DAYS.map((date) => ({date, close: '9'})), events: [], signals: []}]}}));
        await pick('EUR');
        await settled();
        await waitFor(() => expect(header()).toEqual(IN_EURO));
    });

    it('with no pair between the two currencies, the price stays in dollars with its dollar change', async () => {
        // The euro can be picked for its pair with the pound; no pair joins it to the dollar
        boundary.routes.mockImplementation(async () => ({items: [route('EUR', 'GBP')]}));
        await open();
        boundary.prices.mockImplementation(async (_url: string, items: PriceItem[]) => priceAnswer(items.map((item) => ({...item, target_currency: undefined}))));
        boundary.changes.mockClear();
        await pick('EUR');
        await settled();

        await waitFor(() => expect(header()).toEqual(IN_DOLLARS));
    });
});

describe('asset detail — the live quote in the header and its currency', () => {
    beforeEach(() => setDateRange(RANGE.start, OPEN_END));

    it('after the switch the quote on screen keeps its currency, with no change, until the next one is converted', async () => {
        const server = holdQuotes();
        await open();
        await server.landQuote(1, '3');
        await waitFor(() => expect(header(), 'precondition: the quote in dollars and its change').toEqual({price: '123.40', currency: 'USD', change: '(+3.00)'}));

        const asked = server.quotesAsked();
        await pick('EUR');
        await settled();
        expect(chartState(), 'precondition: the chart is already in euro').toBe('ready');
        expect(header()).toEqual({price: '123.40', currency: 'USD', change: null});

        await server.landQuote(asked + 1, '4');
        await flush();
        expect(header()).toEqual({price: '123.40', currency: 'USD', change: null});

        await server.landConversion('110');
        await waitFor(() => expect(header()).toEqual({price: '110.00', currency: 'EUR', change: '(+4.00)'}));
    });

    it('a quote that cannot be converted is written in dollars, with no change', async () => {
        const server = holdQuotes();
        await open();
        await server.landQuote(1, '3');
        const asked = server.quotesAsked();
        await pick('EUR');
        await server.landQuote(asked + 1, '4');
        await server.landConversion(null);
        await settled();

        expect(header()).toEqual({price: '123.40', currency: 'USD', change: null});
    });

    it('keeps the quote, in its currency, when the prices of the new currency cannot be read', async () => {
        const server = holdQuotes();
        await open();
        await server.landQuote(1, '3');
        await waitFor(() => expect(header().price, 'precondition: the quote is on screen').toBe('123.40'));
        const request = holdPrices();
        await pick('EUR');
        request.reject(new Error('no answer'));
        await settled();

        expect(chartState()).toBe('error');
        expect(header()).toEqual({price: '123.40', currency: 'USD', change: null});
    });

    it('keeps its change while the stored prices are only a part of the new currency', async () => {
        const server = holdQuotes();
        await open();
        await server.landQuote(1, '3');
        const asked = server.quotesAsked();
        const store = getAssetPriceStore(ALPHA.id, 'EUR');
        store.merge([{date: DAYS[0], close: 9, currency: 'EUR'}] as Parameters<typeof store.merge>[0]);
        // Every price request fails from here on, the reload a landed quote sets off included
        boundary.prices.mockImplementation(async () => {
            throw new Error('no answer');
        });
        await pick('EUR');
        await settled();
        expect(banner(), 'precondition: the stored prices are partial').toContain(failureSentence());
        await server.landQuote(asked + 1, '4');
        await server.landConversion('110');
        await waitFor(() => expect(header()).toEqual({price: '110.00', currency: 'EUR', change: '(+4.00)'}));
        await settled();
        expect(header().change).toBe('(+4.00)');
        expect(banner(), 'the stored prices are still partial').toContain(failureSentence());
    });
});
