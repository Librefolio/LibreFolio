// @vitest-environment jsdom
/**
 * The FX list and the rolling returns it already holds (PERF-4).
 *
 * A card in the rolling-return view asks `POST /fx/currencies/convert` for its return and its compared FX pairs', and
 * `POST /assets/prices/query` for its compared assets'. What was answered is not asked again when the page is opened
 * again, when a card leaves the view and comes back, or when the settings preview is drawn again; only what is missing
 * is asked. «Reload All», a price catch-up and another account ask the server again, and a failed call, a failed signal
 * or an answer that lacks a signal is never kept.
 *
 * How it is tested: the real page with its real cards, FX stores, chart settings, signal caches, portfolio bus and
 * request builders. The API client is a fake server behind `zodiosApi` that answers a rolling return from the request
 * body: its values carry the server's `epoch`, the currency or asset, the window and whether the pair is a compared one,
 * so a return on screen says which answer drew it. The other stand-ins are the currency graph, `notify`, the mini chart
 * (`LineChartStub`, with the props it was handed kept) and the chart settings dialog, of which only the props are kept,
 * so a case can ask the preview what the page hands it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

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
    key?: string;
    sample_like?: string;
}
interface PriceItem {
    asset_id: number;
    date_range: {start: string; end: string};
    signals?: CalendarSignal[];
}
type DrawnPoint = [string, number];
type ChartProps = {data: Array<{date: string; value: number}>; overlaySignals?: Array<{data: Array<{date: string; value: number}>}>};
type PreviewResolver = (windowDays: number, configs: unknown[], points: unknown[]) => Promise<{points: unknown[]; overlays: unknown[]} | null>;

const boundary = vi.hoisted(() => ({
    routes: vi.fn(),
    convert: vi.fn(),
    prices: vi.fn(),
    periodChanges: vi.fn(),
    catalog: vi.fn(),
    settingsDialog: {props: null as null | Record<string, unknown>},
    charts: new WeakMap<Element, unknown>(),
}));
vi.mock('$lib/api', () => {
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        query_prices_bulk_api_v1_assets_prices_query_post: boundary.prices,
        list_fx_signal_catalog_api_v1_fx_currencies_signals_get: boundary.catalog,
        // The Δ columns' period changes go through the untyped `post`.
        post: boundary.periodChanges,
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
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/components/charts/PriceChartCompact.svelte', async () => {
    const {default: LineChartStub} = await import('$test/LineChartStub.svelte');
    const draw = LineChartStub as unknown as (anchor: ChildNode, props: object) => unknown;
    return {
        default: (anchor: ChildNode, props: object) => {
            const drawn = draw(anchor, props);
            boundary.charts.set(anchor.previousSibling as Element, props);
            return drawn;
        },
    };
});
vi.mock('$lib/features/signals/components/ChartSettingsModal.svelte', () => ({
    default: (_anchor: unknown, props: Record<string, unknown>) => {
        boundary.settingsDialog.props = props;
    },
}));

import {CALENDAR_RETURN_SIGNAL_CODE} from '$lib/features/signals/calendarReturn';
import {splitHeldComparedPairs} from '$lib/features/signals/calendarReturnAnswers';
import {buildListFxPairComparisonQuery, type ListFxPairEntry} from '$lib/features/signals/crossTypeCalendar';
import {removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import {createSignalConfig, getLocalSignalDefinitions} from '$lib/features/signals/registry';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import FxListPage from './+page.svelte';

const SLUGS = ['EUR-USD', 'GBP-USD'] as const;
type Slug = (typeof SLUGS)[number];

const RANGE = {start: '2026-03-01', end: '2026-03-05'};
const DAYS = ['2026-03-02', '2026-03-03'];
/** The asset the GBP-USD card compares. */
const ASSET_ID = 7;

const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});
const ROUTES = {items: [route('EUR', 'USD'), route('GBP', 'USD')]};

/**
 * The fake server. `epoch` is the state of its data: every rolling return it answers carries it. The rest says how the
 * next reads go, until a case changes it: a call that fails, or one signal that `fails` or is `missing` from the answer
 * (named as `conversionName` or `assetName` name it).
 */
const server = {epoch: 1, conversionsDown: false, assetsDown: false, failed: new Set<string>(), missing: new Set<string>()};

const isCalendar = (item: {signals?: CalendarSignal[]}) => item.signals?.some((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE) ?? false;
const windowOf = (item: {signals?: CalendarSignal[]}) => item.signals!.find((signal) => signal.signal_code === CALENDAR_RETURN_SIGNAL_CODE)!.params.window_days;

/** What a calendar conversion asks, in words: its direction, window, and the card it is or is sampled like. */
const conversionName = (item: ConvertItem) => `${item.from_amount.code}>${item.to} ${windowOf(item)}d ${item.sample_like ? `like ${item.sample_like}` : `as ${item.key}`}`;
const assetName = (item: PriceItem) => `asset ${item.asset_id} ${windowOf(item)}d`;

/** The return of one subject as the server holds it at `epoch`: two days, values that name the answer. */
type Subject = 'EUR' | 'GBP' | 'GBP compared' | 'asset';
const SUBJECT_VALUE: Record<Subject, number> = {EUR: 100, GBP: 200, 'GBP compared': 250, asset: 700};
function returnsOf(subject: Subject, epoch: number, windowDays: number): DrawnPoint[] {
    const value = epoch * 1000 + SUBJECT_VALUE[subject] + windowDays;
    return DAYS.map((day, index) => [day, value + index / 2]);
}

function signalAnswer(signal: CalendarSignal, subject: Subject, failed: boolean) {
    if (failed) return {instance_id: signal.instance_id, signal_code: signal.signal_code, status: 'failed'};
    const points = returnsOf(subject, server.epoch, signal.params.window_days).map(([date, value]) => ({
        date,
        value,
        provenance: {status: 'available', reference_target_date: '2026-02-20', current_price_date: date, current_price_days_back: 0, reference_price_date: '2026-02-20', reference_price_days_back: 0},
    }));
    return {instance_id: signal.instance_id, signal_code: signal.signal_code, status: 'ok', series: [{key: 'calendar_return', points}]};
}

async function convert(items: ConvertItem[]) {
    if (server.conversionsDown && items.some(isCalendar)) throw Object.assign(new Error('conversions-down'), {response: {status: 503, headers: {}, data: {}}});
    const results = items.flatMap((item) => (isCalendar(item) ? [] : DAYS.map((day) => ({from_amount: {code: item.from_amount.code}, to_amount: {code: item.to}, conversion_date: day, rate: item.from_amount.code === 'EUR' ? '1.1' : '1.3', backward_fill_info: null}))));
    const signalResults = items.flatMap((item, index) => {
        if (!isCalendar(item) || server.missing.has(conversionName(item))) return [];
        const subject: Subject = item.sample_like ? 'GBP compared' : (item.from_amount.code as 'EUR' | 'GBP');
        return [{request_index: index, signals: item.signals!.map((signal) => signalAnswer(signal, subject, server.failed.has(conversionName(item))))}];
    });
    return {results, signal_results: signalResults};
}

async function queryPrices(items: PriceItem[]) {
    if (server.assetsDown && items.some(isCalendar)) throw Object.assign(new Error('assets-down'), {response: {status: 503, headers: {}, data: {}}});
    return {items: items.filter(isCalendar).map((item) => ({asset_id: item.asset_id, signals: item.signals!.map((signal) => signalAnswer(signal, 'asset', server.failed.has(assetName(item))))}))};
}

/** The calls that asked a rolling return, each as the names of what it asked, sorted. */
const calendarConversions = () =>
    boundary.convert.mock.calls
        .map(([items]) => (items as ConvertItem[]).filter(isCalendar))
        .filter((items) => items.length > 0)
        .map((items) => items.map(conversionName).sort());
const calendarAssetQueries = () =>
    boundary.prices.mock.calls
        .map(([items]) => (items as PriceItem[]).filter(isCalendar))
        .filter((items) => items.length > 0)
        .map((items) => items.map(assetName).sort());

/** Everything the two cards ask between them, with their saved windows. */
const eurGroup = (days = 7) => [`EUR>USD ${days}d as fx:EUR-USD`, `GBP>USD ${days}d like fx:EUR-USD`];
const gbpGroup = (days = 7) => [`GBP>USD ${days}d as fx:GBP-USD`];
const assetItem = (days = 7) => `asset ${ASSET_ID} ${days}d`;
const asked = () => ({conversions: calendarConversions().flat().sort(), assets: calendarAssetQueries().flat().sort()});
const EVERYTHING = {conversions: [...eurGroup(), ...gbpGroup()].sort(), assets: [assetItem()]};
const NOTHING = {conversions: [] as string[], assets: [] as string[]};

const comparison = (type: 'fx-pair' | 'asset-comparison', params: Record<string, unknown>) => {
    const definition = getLocalSignalDefinitions().find((candidate) => candidate.type === type)!;
    const config = createSignalConfig(definition, 0);
    return {...config, params: {...config.params, ...params}};
};

/** The saved settings of a card: the rolling-return view over a window of `weeks`, chosen by the user, with its comparison. */
function saveCalendarCard(slug: Slug, weeks: number, signals = getSettingsForPair(slug, 'fx').signals) {
    setPairSettings(slug, {...getSettingsForPair(slug, 'fx'), primaryView: 'calendar-return', calendarReturnWindow: {kind: 'custom', preset: '1m', customAmount: weeks, customUnit: 'weeks'}, calendarReturnWindowAuto: false, signals});
}

/** Both cards in the rolling-return view over one week, one comparing a pair, the other an asset. */
function saveBothCards() {
    saveCalendarCard('EUR-USD', 1, [comparison('fx-pair', {pairSlug: 'GBP-USD'})]);
    saveCalendarCard('GBP-USD', 1, [comparison('asset-comparison', {assetId: ASSET_ID})]);
}

const card = (slug: Slug) => screen.getByTestId(`fx-card-${slug}`);

/** What a card draws in the rolling-return view: its own return and the lines it compares; null without a chart. */
function drawn(slug: Slug): {own: DrawnPoint[]; compared: DrawnPoint[][]} | null {
    const chart = within(card(slug)).queryByTestId('stub-line-chart');
    if (!chart) return null;
    const props = boundary.charts.get(chart) as ChartProps | undefined;
    expect(props, 'control: the chart on screen is the stand-in whose props were kept').toBeDefined();
    const points = (series: Array<{date: string; value: number}>): DrawnPoint[] => series.map((point) => [point.date, point.value]);
    return {own: points(props!.data), compared: (props!.overlaySignals ?? []).map((signal) => points(signal.data))};
}

interface Shown {
    /** The epoch and window each card's returns come from. */
    eur?: [number, number];
    gbp?: [number, number];
    /** The compared asset's, when it differs from the GBP-USD card's own. */
    asset?: [number, number];
}

function expectReturns({eur = [1, 7], gbp = [1, 7], asset = gbp}: Shown = {}) {
    expect(drawn('EUR-USD'), 'the EUR-USD card: its return and the compared pair’s').toEqual({own: returnsOf('EUR', ...eur), compared: [returnsOf('GBP compared', ...eur)]});
    expect(drawn('GBP-USD'), 'the GBP-USD card: its return and the compared asset’s').toEqual({own: returnsOf('GBP', ...gbp), compared: [returnsOf('asset', ...asset)]});
}

const pageRoot = () => screen.getByTestId('fx-page');
const idle = () => waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
/** A macrotask boundary: what a settled promise sets off has run, and the page has drawn it. */
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    await idle();
    await flush();
    await idle();
}

function forgetCalls() {
    boundary.convert.mockClear();
    boundary.prices.mockClear();
}

/** Opens the page and waits until both cards are in the rolling-return view with nothing in flight. */
async function open() {
    const page = render(FxListPage);
    await screen.findByTestId('fx-card-EUR-USD');
    await waitFor(() => {
        for (const slug of SLUGS) expect(['ready', 'error'], `the return of ${slug} is settled`).toContain(card(slug).getAttribute('data-calendar-state'));
    });
    await settled();
    return page;
}

/** The first visit, which fills whatever the page keeps: everything is asked, over real days. Then the page is left. */
async function visitAndLeave({expecting = EVERYTHING} = {}) {
    const page = await open();
    expect(asked(), 'precondition: the first visit asks every rolling return').toEqual(expecting);
    const starts = boundary.convert.mock.calls.flatMap(([items]) => (items as ConvertItem[]).filter(isCalendar).map((item) => item.date_range.start));
    expect(new Set(starts), 'precondition: asked over the days on screen, never from `min`').toEqual(new Set([RANGE.start]));
    page.unmount();
    forgetCalls();
}

/** Comes back to the page and waits for what it asks and draws. */
async function revisit() {
    const page = await open();
    await waitFor(() => {
        for (const slug of SLUGS) expect(drawn(slug), `${slug} draws its return`).not.toBeNull();
    });
    return page;
}

/** Waits for `act` to have asked the daily rates again and the page to have settled. */
async function reloaded(act: () => unknown) {
    await act();
    await waitFor(() => expect(boundary.convert, 'precondition: the page reloaded').toHaveBeenCalled());
    await settled();
}

const reloadAll = () => fireEvent.click(screen.getByTestId('fx-refresh-all-button'));

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    // A session of its own, empty stores, and «Aggiorna» on the real bus: no case may find what another one left.
    session += 1;
    transitionClientSession(`perf4-${session}`);
    requestPortfolioRefresh();
    for (const slug of SLUGS) removeFxStore(slug);
    setDateRange(RANGE.start, RANGE.end);
    saveBothCards();
    Object.assign(server, {epoch: 1, conversionsDown: false, assetsDown: false});
    server.failed.clear();
    server.missing.clear();
    boundary.settingsDialog.props = null;
    boundary.routes.mockReset().mockImplementation(async () => ROUTES);
    boundary.convert.mockReset().mockImplementation(convert);
    boundary.prices.mockReset().mockImplementation(queryPrices);
    boundary.periodChanges.mockReset().mockImplementation(async () => ({items: []}));
    boundary.catalog.mockReset().mockImplementation(async () => ({items: []}));
    // The page logs the failures these cases make, and the stand-in API's empty answers.
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('FX list — coming back to the rolling returns it holds (PERF-4)', () => {
    it('opened again, it asks no rolling return, of pairs or of assets, and draws the same ones', async () => {
        await visitAndLeave();
        // Had it asked again, the returns on screen would carry the new epoch.
        server.epoch = 2;

        await revisit();

        expect(asked()).toEqual(NOTHING);
        expectReturns();
        expect(pageRoot()).toHaveAttribute('data-busy', 'false');
        expect(screen.queryByTestId('fx-card-calendar-loading')).toBeNull();
    });

    it('opened again, no card ever shows its return loading', async () => {
        await visitAndLeave();
        let sawLoading = false;
        const look = () => {
            sawLoading ||= document.querySelector('[data-testid="fx-card-calendar-loading"], [data-calendar-state="loading"]') !== null;
        };
        const observer = new MutationObserver(look);
        observer.observe(document.body, {subtree: true, childList: true, attributes: true, attributeFilter: ['data-calendar-state']});
        try {
            await revisit();
            look();
        } finally {
            observer.disconnect();
        }

        expect(sawLoading).toBe(false);
    });

    it.each(SLUGS)('%s leaving the rolling-return view and coming back asks nothing', async (slug) => {
        await open();
        expectReturns();
        forgetCalls();
        server.epoch = 2;
        const toggle = () => within(card(slug)).getByTestId('fx-card-view-toggle');

        for (const view of ['absolute', 'percentage', 'calendar-return']) {
            await fireEvent.click(toggle());
            await waitFor(() => expect(getSettingsForPair(slug, 'fx').primaryView).toBe(view));
            await settled();
        }
        await waitFor(() => expect(card(slug)).toHaveAttribute('data-calendar-state', 'ready'));

        expect(asked()).toEqual(NOTHING);
        expectReturns();
    });

    it('the settings preview drawn a second time asks nothing', async () => {
        await open();
        await fireEvent.click(within(card('GBP-USD')).getByTestId('fx-card-settings'));
        await waitFor(() => expect(boundary.settingsDialog.props?.calendarPreviewResolver, 'precondition: the page handed its dialog a preview').toBeDefined());
        const preview = boundary.settingsDialog.props!.calendarPreviewResolver as PreviewResolver;
        const configs = getSettingsForPair('GBP-USD', 'fx').signals;
        forgetCalls();
        const first = await preview(14, configs, []);
        expect(first, 'precondition: the preview drew the return').not.toBeNull();
        expect(asked(), 'precondition: the first preview asked for it').toEqual({conversions: gbpGroup(14), assets: [assetItem(14)]});
        forgetCalls();
        server.epoch = 2;

        const second = await preview(14, configs, []);

        expect(asked()).toEqual(NOTHING);
        expect(second).toEqual(first);
    });
});

describe('FX list — only what is missing is asked (PERF-4)', () => {
    it('after the window of the card that compares a pair changed, only that card and its pair are asked', async () => {
        await visitAndLeave();
        saveCalendarCard('EUR-USD', 2);
        server.epoch = 2;

        await revisit();

        expect(calendarConversions(), 'one request, the group of the changed card').toEqual([eurGroup(14)]);
        expect(calendarAssetQueries()).toEqual([]);
        // The answer's request_index is local to what was asked: each return lands on its own card.
        expectReturns({eur: [2, 14], gbp: [1, 7]});
    });

    it('after the window of the card that compares an asset changed, only that card and its asset are asked', async () => {
        await visitAndLeave();
        saveCalendarCard('GBP-USD', 2);
        server.epoch = 2;

        await revisit();

        expect(calendarConversions()).toEqual([gbpGroup(14)]);
        expect(calendarAssetQueries()).toEqual([[assetItem(14)]]);
        expectReturns({eur: [1, 7], gbp: [2, 14]});
    });
});

describe('FX list — when the rolling returns are asked again (PERF-4)', () => {
    const SERVER_AGAIN = [
        {trigger: '«Reload All»', act: reloadAll},
        {trigger: 'a price catch-up', act: () => notifyPricesCaughtUp()},
    ];

    it.each(SERVER_AGAIN)('$trigger asks the server for all of them, and draws its new answer', async ({act}) => {
        await open();
        expectReturns();
        forgetCalls();
        server.epoch = 2;

        await reloaded(act);

        await waitFor(() => expect(asked()).toEqual(EVERYTHING));
        await waitFor(() => expectReturns({eur: [2, 7], gbp: [2, 7]}));
    });

    it.each(SERVER_AGAIN)('after $trigger, the page opened again holds the new answer', async ({act}) => {
        const page = await open();
        forgetCalls();
        server.epoch = 2;
        await reloaded(act);
        await waitFor(() => expect(asked(), 'precondition: the server was asked again').toEqual(EVERYTHING));
        await waitFor(() => expectReturns({eur: [2, 7], gbp: [2, 7]}));
        await settled();
        page.unmount();
        forgetCalls();
        server.epoch = 3;

        await revisit();

        expect(asked()).toEqual(NOTHING);
        expectReturns({eur: [2, 7], gbp: [2, 7]});
    });

    it.each([
        {trigger: 'a price catch-up while the page was away', act: () => notifyPricesCaughtUp()},
        {trigger: '«Aggiorna» while the page was away', act: () => requestPortfolioRefresh()},
        {trigger: 'another account signing in', act: () => transitionClientSession(`perf4-other-${session}`)},
    ])('after $trigger, the next visit asks all of them', async ({act}) => {
        await visitAndLeave();
        act();
        // Another account starts from its own period and settings: the same ones are set for it, so it would ask the very same.
        setDateRange(RANGE.start, RANGE.end);
        saveBothCards();
        server.epoch = 2;

        await revisit();

        expect(asked()).toEqual(EVERYTHING);
        expect(new Set(boundary.convert.mock.calls.flatMap(([items]) => (items as ConvertItem[]).filter(isCalendar).map((item) => item.date_range.start))), 'control: over the same period').toEqual(new Set([RANGE.start]));
        expectReturns({eur: [2, 7], gbp: [2, 7]});
    });
});

describe('FX list — what «Reload All» forgets of the asset pages (PERF-4)', () => {
    /** The split an asset page makes for one pair its chart compares, over the period on screen. */
    const assetPagePair = () => splitHeldComparedPairs(buildListFxPairComparisonQuery([{cardKey: 'asset', ...RANGE, windowDays: 7, pairTargets: [{configId: 'eur', pairSlug: 'EUR-USD', inverted: false}]}]), (entry: ListFxPairEntry) => entry.request);

    it('«Reload All» also forgets the compared pairs the asset pages hold', async () => {
        await open();
        const asking = assetPagePair();
        asking.keep([{entries: asking.missing, answer: {results: [], signal_results: asking.missing.map((entry, index) => ({request_index: index, signals: entry.request.signals.map((signal) => signalAnswer(signal, 'EUR', false))}))}}]);
        expect(assetPagePair().missing, 'precondition: the asset pages hold their pair').toEqual([]);
        forgetCalls();

        await reloaded(reloadAll);

        expect(assetPagePair().missing, 'the asset pages ask their pair again').toHaveLength(1);
    });
});

describe('FX list — what is never kept (PERF-4)', () => {
    it('a conversion call that failed is asked again at the next visit', async () => {
        server.conversionsDown = true;
        const page = await open();
        for (const slug of SLUGS) expect(card(slug)).toHaveAttribute('data-calendar-state', 'error');
        page.unmount();
        forgetCalls();
        server.conversionsDown = false;

        await revisit();

        expect(asked().conversions).toEqual(EVERYTHING.conversions);
        await waitFor(() => expectReturns());
    });

    it('a call for the compared assets that failed is asked again at the next visit', async () => {
        server.assetsDown = true;
        const page = await open();
        await waitFor(() => expect(drawn('GBP-USD')?.compared, 'precondition: no line for the asset').toEqual([]));
        page.unmount();
        forgetCalls();
        server.assetsDown = false;

        await revisit();

        expect(asked().assets).toEqual(EVERYTHING.assets);
        await waitFor(() => expectReturns());
    });

    it.each([
        {what: 'a compared pair’s signal failed', spoil: () => server.failed.add(`GBP>USD 7d like fx:EUR-USD`)},
        {what: 'the answer lacked a compared pair’s signal', spoil: () => server.missing.add(`GBP>USD 7d like fx:EUR-USD`)},
        {what: 'a card’s own signal failed', spoil: () => server.failed.add(`EUR>USD 7d as fx:EUR-USD`)},
    ])('when $what, the next visit asks that card’s whole group again, and nothing else', async ({spoil}) => {
        spoil();
        const page = await open();
        page.unmount();
        forgetCalls();
        server.failed.clear();
        server.missing.clear();
        server.epoch = 2;

        await revisit();

        expect(asked()).toEqual({conversions: eurGroup(), assets: []});
        await waitFor(() => expectReturns({eur: [2, 7], gbp: [1, 7]}));
    });

    it('when a compared asset’s signal failed, the next visit asks that asset again, and nothing else', async () => {
        server.failed.add(assetItem());
        const page = await open();
        await waitFor(() => expect(drawn('GBP-USD')?.compared, 'precondition: no line for the asset').toEqual([]));
        page.unmount();
        forgetCalls();
        server.failed.clear();
        server.epoch = 2;

        await revisit();

        expect(asked()).toEqual({conversions: [], assets: [assetItem()]});
        await waitFor(() => expectReturns({eur: [1, 7], gbp: [1, 7], asset: [2, 7]}));
    });
});
