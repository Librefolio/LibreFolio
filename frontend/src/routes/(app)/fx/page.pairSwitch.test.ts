// @vitest-environment jsdom
/**
 * The FX pair page when it goes from one pair to another without being mounted again.
 *
 * «Detail» on a compared pair of the signals panel navigates to that pair on the same route, so SvelteKit keeps the page
 * and only `data` changes. What the page holds about the pair it showed must not follow it: its providers (the Sync
 * button), the first day «All» had resolved, its saved view, the measures drawn on it and the data editor opened on it.
 *
 * How it is tested: the real page, mounted once, then given the `data` of another pair. Stand-ins are the API client, the
 * reads the page makes at start (routes, currencies, assets, signal catalogue, AI Export catalogue, Δ of the range) and
 * the children that draw a canvas or open a dialog.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const boundary = vi.hoisted(() => ({
    convert: vi.fn(),
    clearMeasures: vi.fn(),
}));
const stub = vi.hoisted(() => () => ({default: () => {}}));

vi.mock('$lib/api', async () => {
    // The generated Zod schemas are read at module load (AI Export): the real ones.
    const {schemas} = await vi.importActual<typeof import('$lib/api/generated')>('$lib/api/generated');
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (!cache.has(alias))
                    cache.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return cache.get(alias);
            },
        },
    );
    return {schemas, zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.convert}};
});
vi.mock('$lib/stores/reference/fxRoutesStore', async (importOriginal) => ({
    ...(await importOriginal<object>()),
    fetchFxRoutes: vi.fn(async () => ({
        items: [
            {base: 'EUR', quote: 'USD', priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: 'EUR', to: 'USD'}]},
            {base: 'GBP', quote: 'USD', priority: 1, is_chain: false, chain_steps: [{provider: 'MANUAL', from: 'GBP', to: 'USD'}]},
        ],
    })),
}));
vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => ({...(await importOriginal<object>()), ensureCurrenciesLoaded: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({...(await importOriginal<object>()), loadAssetCatalogue: vi.fn(async () => [])}));
vi.mock('$lib/features/signals/signalCatalogStore.svelte', () => ({signalCatalogStore: {load: vi.fn(async () => [])}}));
vi.mock('$lib/features/ai-export/catalog/compatibility', async (importOriginal) => {
    const original = await importOriginal<typeof import('$lib/features/ai-export/catalog/compatibility')>();
    return {...original, aiExportCatalogLoader: {load: vi.fn(async () => original.emptyAiExportCompatibility())}};
});
vi.mock('$lib/utils/periodChanges', async (importOriginal) => ({...(await importOriginal<object>()), fetchFxPeriodChanges: vi.fn(async () => ({periods: [], deltasByPair: new Map(), rangeDeltasByPair: new Map()}))}));
vi.mock('$lib/components/charts/PriceChartFull.svelte', stub);
vi.mock('$lib/features/fx/FxDataEditorSection.svelte', stub);
vi.mock('$lib/features/fx/FxPairAddModal.svelte', stub);
vi.mock('$lib/components/ui/modals/PageSyncModal.svelte', stub);
vi.mock('$lib/features/signals/components/MeasurePanel.svelte', () => ({
    default: () => ({clearMeasures: boundary.clearMeasures, stopMeasureMode: () => {}, addPoint: () => {}, updatePendingEnd: () => {}}),
}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {resetDateRange, setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {forgetAllFirstDates} from '$lib/stores/firstSeriesDates';
import {removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import FxPairPage from './[pair]/+page.svelte';

const pairData = (base: string, quote: string) => ({urlBase: base, urlQuote: quote, canonicalBase: base, canonicalQuote: quote, canonicalSlug: `${base}-${quote}`, inverted: false});
const EUR_USD = pairData('EUR', 'USD');
const GBP_USD = pairData('GBP', 'USD');

/** EUR/USD starts in 2020, GBP/USD ten years before: «All» on the second must reach further back than on the first. */
const FIRST_DAY: Record<string, string> = {EUR: '2020-01-02', GBP: '2010-01-04'};

type ConvertBody = Array<{from_amount: {code: string}; to: string; date_range: {start: string; end: string}}>;

function answerConvert(body: ConvertBody) {
    const from = body[0].from_amount.code;
    const rate = (date: string) => ({from_amount: {code: from, amount: '1'}, to_amount: {code: body[0].to, amount: '1.1'}, conversion_date: date, rate: '1.1'});
    // The pair's first day, and the last day asked: whatever period the page shows, it holds a rate.
    return {data: {results: [rate(FIRST_DAY[from]), rate(body[0].date_range.end)], success_count: 2}};
}

/** The rate requests made for a pair, by the currency they convert from. */
const requestsFrom = (currency: string) => boundary.convert.mock.calls.map((call) => call[1] as ConvertBody).filter((body) => body[0].from_amount.code === currency);

const page = () => screen.getByTestId('fx-detail-page');
const syncButton = () => screen.getByTestId('fx-detail-sync-btn');
const primaryMode = () => screen.getByTestId('fx-detail-chart').getAttribute('data-primary-mode');
const settled = (slug: string) =>
    waitFor(() => {
        expect(page()).toHaveAttribute('data-chart-pair', slug);
        expect(page()).toHaveAttribute('data-busy', 'false');
        expect(page()).toHaveAttribute('data-chart-last-rate', '1.1');
    });

/** EUR/USD on screen and settled, then the same page handed GBP/USD. */
async function openThenSwitch() {
    const view = render(FxPairPage, {props: {data: EUR_USD}});
    await settled('EUR-USD');
    await waitFor(() => expect(syncButton(), 'precondition: EUR/USD has a provider, its Sync is on').not.toHaveAttribute('data-disabled-reason'));
    await view.rerender({data: GBP_USD});
    await waitFor(() => expect(requestsFrom('GBP').length, 'precondition: the second pair’s rates were asked').toBeGreaterThan(0));
    await settled('GBP-USD');
}

let session = 0;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(String(++session));
    // The chart settings outlive a test: the view one test saves for GBP/USD must not open it in the next.
    setPairSettings('GBP-USD', {...getSettingsForPair('GBP-USD', 'fx'), primaryView: 'absolute', signals: []});
    forgetAllFirstDates();
    removeFxStore('EUR-USD');
    removeFxStore('GBP-USD');
    boundary.convert.mockReset().mockImplementation(async (_url: string, body: ConvertBody) => answerConvert(body));
    boundary.clearMeasures.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    resetDateRange();
    vi.restoreAllMocks();
});

describe('FX pair page — switching pair on the same page', () => {
    it('asks the providers of the new pair: a manual pair has its Sync off', async () => {
        await openThenSwitch();

        await waitFor(() => expect(syncButton()).toHaveAttribute('data-disabled-reason', 'manual-only'));
    });

    it('with «All», asks the new pair from its own first day, not from the one of the pair before', async () => {
        setDateRange('min', 'max');

        await openThenSwitch();

        expect(requestsFrom('GBP')[0][0].date_range.start).toBe('min');
    });

    it('opens the new pair in the view saved for it', async () => {
        setPairSettings('GBP-USD', {...getSettingsForPair('GBP-USD', 'fx'), primaryView: 'calendar-return', signals: []});

        await openThenSwitch();

        expect(primaryMode()).toBe('calendar-return');
    });

    it('drops the measures drawn on the pair before', async () => {
        await openThenSwitch();

        expect(boundary.clearMeasures).toHaveBeenCalled();
    });

    it('closes the data editor opened on the pair before, and puts its panel back', async () => {
        const view = render(FxPairPage, {props: {data: EUR_USD}});
        await settled('EUR-USD');
        const aesthetics = () => screen.getByTestId('fx-detail-aesthetics-toggle');
        await fireEvent.click(aesthetics());
        await fireEvent.click(screen.getByTestId('fx-detail-edit-btn'));
        expect(screen.getByTestId('fx-detail-editor-panel'), 'precondition: the editor is open').toBeInTheDocument();
        expect(aesthetics(), 'precondition: the editor folds the panel').toHaveAttribute('aria-expanded', 'false');

        await view.rerender({data: GBP_USD});
        await settled('GBP-USD');

        expect(screen.queryByTestId('fx-detail-editor-panel')).not.toBeInTheDocument();
        expect(screen.getByTestId('fx-detail-edit-btn')).toHaveAttribute('aria-pressed', 'false');
        expect(aesthetics()).toHaveAttribute('aria-expanded', 'true');
    });

    it('keeps the measures when the direction is swapped: the pair is the same', async () => {
        const view = render(FxPairPage, {props: {data: EUR_USD}});
        await settled('EUR-USD');

        await view.rerender({data: {...EUR_USD, urlBase: 'USD', urlQuote: 'EUR', inverted: true}});

        await waitFor(() => expect(page()).toHaveAttribute('data-busy', 'false'));
        expect(boundary.clearMeasures).not.toHaveBeenCalled();
    });
});
