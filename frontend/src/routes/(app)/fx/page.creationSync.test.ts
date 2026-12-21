// @vitest-environment jsdom
/**
 * The FX pair page opened on a pair just created, before its first sync has written any rate.
 *
 * A new pair syncs its history in the background (`finishFxPairCreation`, `$lib/services/fxCreationSync`), and its page can be
 * opened meanwhile. When that sync ends, the page must load what its first load loads: the chart, then the saved comparisons
 * (asked again even when already applied), the rates of the pairs its `fx-pair` signals compare that the sync has written, and
 * the rolling return when the page is in it.
 *
 * How it is tested: the real page, and the real creation service, which syncs, invalidates the FX stores of the synced pairs
 * and tells its listeners. The server is a fake that holds no rate of a pair until the sync of that pair has run, and answers
 * a conversion with no rate with 404, as `POST /fx/currencies/convert` does. The other stand-ins are those of
 * `page.pairSwitch.test.ts`: the reads the page makes at start and the children that draw a canvas or open a dialog. The
 * price chart's stand-in keeps the props it was handed, so a case reads the lines the page draws.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {render, screen, setupI18n, waitFor} from '$test/component';

const boundary = vi.hoisted(() => ({
    /** The chart's own conversion (`axiosInstance.post`). */
    chartConvert: vi.fn(),
    /** The conversions of the generated client: a compared pair's rates, and the rolling return. */
    pairConvert: vi.fn(),
    prices: vi.fn(),
    sync: vi.fn(),
    catalogue: vi.fn(),
    /** The props the price chart was handed: getters, read as the page is now. */
    chart: {props: null as null | {overlaySignals?: Array<{label: string; currency?: string}>}},
}));
const stub = vi.hoisted(() => () => ({default: () => {}}));

vi.mock('$lib/api', async () => {
    // The generated Zod schemas are read at module load (AI Export): the real ones.
    const {schemas} = await vi.importActual<typeof import('$lib/api/generated')>('$lib/api/generated');
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.pairConvert,
        query_prices_bulk_api_v1_assets_prices_query_post: boundary.prices,
        sync_rates_api_v1_fx_currencies_sync_post: boundary.sync,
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
    return {schemas, zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.chartConvert}};
});
vi.mock('$lib/stores/reference/fxRoutesStore', async (importOriginal) => ({
    ...(await importOriginal<object>()),
    fetchFxRoutes: vi.fn(async () => ({
        items: [
            {
                base: 'EUR',
                quote: 'GBP',
                priority: 1,
                is_chain: true,
                chain_steps: [
                    {provider: 'ECB', from: 'EUR', to: 'USD'},
                    {provider: 'FED', from: 'USD', to: 'GBP'},
                ],
            },
            {base: 'EUR', quote: 'USD', priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: 'EUR', to: 'USD'}]},
        ],
    })),
}));
vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => ({...(await importOriginal<object>()), ensureCurrenciesLoaded: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({...(await importOriginal<object>()), loadAssetCatalogue: boundary.catalogue}));
// The catalogue as it holds the frontend's own signals: a saved comparison is drawn only with its definition.
vi.mock('$lib/features/signals/signalCatalogStore.svelte', () => ({signalCatalogStore: {load: vi.fn(async () => (await import('$lib/features/signals')).getLocalSignalDefinitions())}}));
vi.mock('$lib/features/ai-export/catalog/compatibility', async (importOriginal) => {
    const original = await importOriginal<typeof import('$lib/features/ai-export/catalog/compatibility')>();
    return {...original, aiExportCatalogLoader: {load: vi.fn(async () => original.emptyAiExportCompatibility())}};
});
vi.mock('$lib/utils/periodChanges', async (importOriginal) => ({...(await importOriginal<object>()), fetchFxPeriodChanges: vi.fn(async () => ({periods: [], deltasByPair: new Map(), rangeDeltasByPair: new Map()}))}));
vi.mock('$lib/components/charts/PriceChartFull.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.chart.props>) => {
        boundary.chart.props = props;
    },
}));
vi.mock('$lib/features/fx/FxDataEditorSection.svelte', stub);
vi.mock('$lib/features/fx/FxPairAddModal.svelte', stub);
vi.mock('$lib/components/ui/modals/PageSyncModal.svelte', stub);
vi.mock('$lib/features/signals/components/MeasurePanel.svelte', () => ({
    default: () => ({clearMeasures: () => {}, stopMeasureMode: () => {}, addPoint: () => {}, updatePendingEnd: () => {}}),
}));

import {createSignal} from '$lib/features/signals';
import {createPairSlug, removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import {finishFxPairCreation} from '$lib/services/fxCreationSync';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {getSettingsForPair, setPairSettings, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';
import {resetDateRange} from '$lib/stores/dateRangeStore.svelte';
import {forgetAllFirstDates} from '$lib/stores/firstSeriesDates';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import FxPairPage from './[pair]/+page.svelte';

/** The pair just created, through a chain over USD, and one of the legs written with it. */
const PAIR = 'EUR-GBP';
const LEG = 'EUR-USD';
const COMPARED_ASSET = 7;
/** The compared asset, as the asset list holds it. */
const CATALOGUE = [{id: COMPARED_ASSET, display_name: 'Compared asset', active: true, currency: 'USD', asset_type: 'ETF'}];
const EUR_GBP = {urlBase: 'EUR', urlQuote: 'GBP', canonicalBase: 'EUR', canonicalQuote: 'GBP', canonicalSlug: PAIR, inverted: false};

/** The pairs the server holds rates of. */
const stored = new Set<string>();

interface ConvertItem {
    from_amount: {code: string};
    to: string;
    date_range: {start: string; end: string};
    signals?: unknown[];
}
interface PriceItem {
    asset_id: number;
    date_range: {start: string; end: string};
    include_events?: boolean;
}

/** One rate per asked range, on its last day; no rate of any pair asked: the 404 of the endpoint. */
function convert(items: ConvertItem[]) {
    const results = items.filter((item) => stored.has(createPairSlug(item.from_amount.code, item.to))).map((item) => ({from_amount: {code: item.from_amount.code, amount: '1'}, to_amount: {code: item.to, amount: '1.1'}, conversion_date: item.date_range.end, rate: '1.1'}));
    if (results.length === 0) throw Object.assign(new Error('All conversions failed'), {response: {status: 404}});
    return {results, success_count: results.length, errors: [], signal_results: []};
}

const conversions = () => boundary.pairConvert.mock.calls.flatMap((call) => call[0] as ConvertItem[]);
/** The saved asset comparison, asked: its prices and events (the rolling return asks no events). */
const comparisonRequests = () => boundary.prices.mock.calls.flatMap((call) => call[0] as PriceItem[]).filter((item) => item.asset_id === COMPARED_ASSET && item.include_events === true);
/** The compared leg's rates, asked: a conversion with no signal. */
const legRateRequests = () => conversions().filter((item) => !item.signals && createPairSlug(item.from_amount.code, item.to) === LEG);
/** The pair's own rolling return, asked: a conversion with its signal. */
const rollingReturnRequests = () => conversions().filter((item) => item.signals && createPairSlug(item.from_amount.code, item.to) === PAIR);

/** A saved comparison, as the signals panel stores it. */
function comparison(type: 'asset-comparison' | 'fx-pair', params: Record<string, unknown>) {
    const config = createSignal(type, 0)!.toConfig();
    return {...config, params: {...config.params, ...params}};
}

function saveView(primaryView: ChartPrimaryView, signals: ReturnType<typeof comparison>[]) {
    setPairSettings(PAIR, {...getSettingsForPair(PAIR, 'fx'), primaryView, signals});
}

const page = () => screen.getByTestId('fx-detail-page');

/** The page opened, and its first load over to the last step: rates, comparisons, compared pairs, rolling return. */
async function openPage() {
    render(FxPairPage, {props: {data: EUR_GBP}});
    await waitFor(() => expect(boundary.chartConvert, 'precondition: the page asked its rates').toHaveBeenCalled());
    await waitFor(() => expect(pageBusy.labels, 'precondition: the first load is over').not.toContain('fx-detail-first-load'));
    expect(boundary.catalogue, 'precondition: the page knows the compared asset').toHaveBeenCalled();
}

/** The background sync of the creation ends: the real service syncs, invalidates the stores and tells the page. */
async function finishCreationSync(pairs: string[]) {
    await finishFxPairCreation({
        detail: {base: 'EUR', quote: 'GBP', slug: PAIR, hasRealProvider: true, autoSyncStarted: true},
        pairs,
        sessionGeneration: getClientSessionGeneration(),
    });
    expect(boundary.sync, 'precondition: the creation synced its pairs').toHaveBeenCalledTimes(1);
    await waitFor(() => expect(page(), 'precondition: the page heard the sync and reloaded its chart').toHaveAttribute('data-chart-last-rate', '1.1'));
}

let session = 0;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(String(++session));
    stored.clear();
    forgetAllFirstDates();
    comparisonSeriesAnswers.clear();
    removeFxStore(PAIR);
    removeFxStore(LEG);
    saveView('absolute', []);
    boundary.catalogue.mockReset().mockImplementation(async () => CATALOGUE);
    boundary.chart.props = null;
    boundary.chartConvert.mockReset().mockImplementation(async (_url: string, body: ConvertItem[]) => ({data: convert(body)}));
    boundary.pairConvert.mockReset().mockImplementation(async (body: ConvertItem[]) => convert(body));
    boundary.prices.mockReset().mockImplementation(async (body: PriceItem[]) => ({
        items: body.map((item) => ({asset_id: item.asset_id, prices: [{date: item.date_range.end, close: '100', currency: 'USD'}], events: []})),
    }));
    boundary.sync.mockReset().mockImplementation(async (body: {pairs: string[]; start: string; end: string}) => {
        for (const pair of body.pairs) stored.add(pair);
        return {
            results: body.pairs.map((pair) => ({pair, status: 'ok', points_fetched: 1, points_changed: 1, provider_used: 'ECB'})),
            success_count: body.pairs.length,
            date_range: {start: body.start, end: body.end},
            total_points_changed: body.pairs.length,
            errors: [],
        };
    });
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    resetDateRange();
    vi.restoreAllMocks();
});

describe('FX pair page — the creation sync ends with the page already open', () => {
    it('control: with rates at opening, the saved comparison is asked by the first load', async () => {
        stored.add(PAIR);
        saveView('absolute', [comparison('asset-comparison', {assetId: COMPARED_ASSET})]);

        await openPage();

        expect(comparisonRequests()).toHaveLength(1);
    });

    it('asks the saved comparison that had no rates to be drawn over at opening', async () => {
        saveView('absolute', [comparison('asset-comparison', {assetId: COMPARED_ASSET})]);
        await openPage();
        expect(comparisonRequests(), 'precondition: no rate of the pair, nothing to compare with').toHaveLength(0);

        await finishCreationSync([PAIR]);

        await waitFor(() => expect(comparisonRequests().length, 'comparison requests once the sync has written the rates').toBe(1));
    });

    it('leaves the comparison to the first load while that one still waits for the asset list', async () => {
        let listArrives: (() => void) | undefined;
        boundary.catalogue.mockImplementation(() => new Promise((resolve) => (listArrives = () => resolve(CATALOGUE))));
        saveView('absolute', [comparison('asset-comparison', {assetId: COMPARED_ASSET})]);
        render(FxPairPage, {props: {data: EUR_GBP}});
        await waitFor(() => expect(boundary.chartConvert, 'precondition: the first load asked its rates').toHaveBeenCalled());
        await waitFor(() => expect(listArrives, 'precondition: the first load asked the asset list').toBeDefined());

        await finishCreationSync([PAIR]);

        expect(pageBusy.labels, 'precondition: the first load is still waiting for the asset list').toContain('fx-detail-first-load');
        expect.soft(comparisonRequests(), 'no comparison is asked before the asset list is in').toHaveLength(0);
        listArrives!();
        await waitFor(() => expect(pageBusy.labels).not.toContain('fx-detail-first-load'));
        expect(comparisonRequests(), 'the first load asks the comparison, once').toHaveLength(1);
        // Asked knowing its asset: the line has the name and the currency the asset list gives it.
        await waitFor(() => expect(boundary.chart.props?.overlaySignals?.map(({label, currency}) => ({label, currency}))).toEqual([{label: 'Compared asset', currency: 'USD'}]));
    });

    it('asks again the saved comparison it had already applied', async () => {
        stored.add(PAIR);
        saveView('absolute', [comparison('asset-comparison', {assetId: COMPARED_ASSET})]);
        await openPage();
        expect(comparisonRequests(), 'precondition: the comparison is applied').toHaveLength(1);

        await finishCreationSync([PAIR]);

        await waitFor(() => expect(comparisonRequests().length, 'comparison requests after the sync, the one at opening included').toBe(2));
    });

    it('asks again the rates of a compared pair the sync has written', async () => {
        saveView('absolute', [comparison('fx-pair', {pairSlug: LEG})]);
        await openPage();
        expect(legRateRequests(), 'precondition: the compared leg was asked at opening, and had no rate').toHaveLength(1);

        await finishCreationSync([PAIR, LEG]);

        await waitFor(() => expect(legRateRequests().length, 'rate requests of the compared leg, the one at opening included').toBe(2));
    });

    it('asks the rolling return again when the page is in it', async () => {
        saveView('calendar-return', []);
        await openPage();
        expect(screen.getByTestId('fx-detail-chart'), 'precondition: the saved view').toHaveAttribute('data-primary-mode', 'calendar-return');
        expect(rollingReturnRequests(), 'precondition: the rolling return was asked at opening, over no rate').toHaveLength(1);

        await finishCreationSync([PAIR]);

        await waitFor(() => expect(rollingReturnRequests().length, 'rolling return requests, the one at opening included').toBe(2));
    });
});
