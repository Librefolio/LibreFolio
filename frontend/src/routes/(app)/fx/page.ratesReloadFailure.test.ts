// @vitest-environment jsdom
/**
 * The FX list and a reload that cannot read the rates (PERF-1c): what is on screen is not thrown away.
 *
 * A reload the user asked for («Reload All», the sync dialog that completes, a card's own Reload or Sync, the «Reload»
 * of the rows selected in the table, a pair added) leaves each card with the rates it showed when the reread fails,
 * keeps the page busy and the lines drawn while it waits, and says the failure once per gesture, however many pairs
 * it covers (`fx.rates.reload-failed`). Nothing more is said when the routes' own message already covers
 * the click, when the existing toast of a bulk refusal has spoken, for a 404, or for a silent price catch-up. A 404 is
 * an answer («no rates here»): it empties the card. A reload that succeeds replaces everything, days the server no
 * longer has included. A change of period that fails shows no rate from outside the new period. The sync of a new
 * pair gets the failure back, and says it itself.
 *
 * How it is tested: the real page with its real cards, the real FX stores, signal cache, signal catalogue and read of
 * the routes. The API client is a fake server behind `zodiosApi`, which answers a conversion from the request body.
 * The other stand-ins are the currency graph, `notify`, the mini chart (`LineChartStub`, with the props it was handed
 * kept, so a case reads the very points drawn), and three controls of which only the props are kept, so a case can call
 * what the page handed them: the period picker (`onchange`), the sync dialog and the add-pair dialog (`onsynced`).
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

interface ConvertItem {
    from_amount: {code: string};
    to: string;
    date_range: {start: string; end: string};
    signals?: Array<{instance_id: string; signal_code: string}>;
}
type DrawnPoint = {date: string; value: number};
type ChartProps = {data: DrawnPoint[]};

const boundary = vi.hoisted(() => ({
    routes: vi.fn(),
    convert: vi.fn(),
    sync: vi.fn(),
    periodChanges: vi.fn(),
    catalog: vi.fn(),
    notify: vi.fn(),
    syncDialog: {props: null as null | {onsynced: () => Promise<void>}},
    addDialog: {props: null as null | {oncreated: (detail: unknown) => Promise<void>; onsynced: (detail: unknown) => Promise<void>}},
    picker: {props: null as null | {onchange: (start: string, end: string) => void}},
    charts: new WeakMap<Element, unknown>(),
}));
vi.mock('$lib/api', () => {
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        sync_rates_api_v1_fx_currencies_sync_post: boundary.sync,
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
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: boundary.notify}));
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
vi.mock('$lib/features/fx/FxPairAddModal.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.addDialog.props>) => {
        boundary.addDialog.props = props;
    },
}));
vi.mock('$lib/features/fx/FxSyncModal.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.syncDialog.props>) => {
        boundary.syncDialog.props = props;
    },
}));
vi.mock('$lib/components/ui/date/DateRangePicker.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.picker.props>) => {
        boundary.picker.props = props;
    },
}));

import {_} from '$lib/i18n';
import {bulkRefusalMessage} from '$lib/api/bulkRefusal';
import {withRequestId} from '$lib/api/requestIdMessage';
import {getFxStore, removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import {invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
import {createSignalConfig} from '$lib/features/signals/registry';
import type {BackendSignalCatalogDefinition} from '$lib/features/signals/backendTypes';
import {mapBackendSignalDefinition} from '$lib/features/signals/catalogMapper';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {notifyPricesCaughtUp} from '$lib/stores/portfolio/portfolioMutation';
import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {formatCompactNumberHtml} from '$lib/utils/core/quantityHtml';
import FxListPage from './+page.svelte';

const SLUGS = ['EUR-USD', 'GBP-USD'] as const;
type Slug = (typeof SLUGS)[number];
type Rates = Record<Slug, Record<string, number>>;

/** What the server holds when the page is opened. */
const BEFORE: Rates = {
    'EUR-USD': {'2026-03-02': 1.1, '2026-03-03': 1.11, '2026-03-04': 1.12},
    'GBP-USD': {'2026-03-02': 1.3, '2026-03-03': 1.31, '2026-03-04': 1.32},
};
/** What it holds later: other values, and no 3 March any more. */
const AFTER: Rates = {
    'EUR-USD': {'2026-03-02': 2.1, '2026-03-04': 2.12},
    'GBP-USD': {'2026-03-02': 2.3, '2026-03-04': 2.32},
};
/** For «All»: one pair has a rate older than the 2000 sentinel the page asks `min` under. */
const WHOLE_HISTORY: Rates = {...BEFORE, 'EUR-USD': {'1999-01-04': 1.01, ...BEFORE['EUR-USD']}};

const points = (rates: Record<string, number>): Array<[string, number]> => Object.entries(rates).sort(([a], [b]) => a.localeCompare(b));

const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});
const ROUTES = {items: [route('EUR', 'USD'), route('GBP', 'USD')]};

const EMA: BackendSignalCatalogDefinition = {
    signal_code: 'EMA',
    implementation_version: '1.0.0',
    category: 'trend',
    display_name_key: 'chartSettings.signals.ema',
    description_key: 'chartSettings.signals.emaDesc',
    semantic_id: 'test.ema',
    semantic_description: 'Canonical description for EMA.',
    icon: 'chart-spline',
    docs_path: 'financial-theory/ema/',
    params_schema: {type: 'object', properties: {period: {type: 'integer', default: 14, minimum: 2, maximum: 500, 'x-i18n-key': 'chartSettings.params.period', 'x-control-order': 1, 'x-step': 1}}},
    default_params: {period: 14},
    input_requirements: {price_fields: ['close'], data_policy: 'strict_contiguous', minimum_coverage: 1},
    output_specs: [{key: 'output', label_key: 'signals.output', semantic_id: 'test.ema.output', semantic_description: 'Canonical output description for EMA.', unit: 'price', axis: {key: 'price', role: 'price'}, kind: 'line', aggregation_profile: 'last_with_range'}],
    compatible_domains: ['asset', 'fx'],
};

/** The fake server: what it holds, and how the next reads of it go. `down`, `downFor` and `routesDown` last until the case ends. */
const server = {rates: BEFORE as Rates, routes: ROUTES, down: null as Error | null, downFor: null as {from: string; failure: Error} | null, routesDown: null as Error | null, hold: null as Promise<void> | null};
let release: () => void = () => {};

function holdConversions() {
    server.hold = new Promise<void>((resolve) => {
        release = resolve;
    });
}

async function convert(items: ConvertItem[]) {
    if (server.hold) await server.hold;
    if (server.down) throw server.down;
    if (server.downFor && items.some((item) => item.from_amount.code === server.downFor!.from)) throw server.downFor.failure;
    const results = items.flatMap((item) => {
        const slug = [item.from_amount.code, item.to].sort().join('-') as Slug;
        const {start, end} = item.date_range;
        return (
            points(server.rates[slug] ?? {})
                .filter(([date]) => (start === 'min' || date >= start) && date <= end)
                // As the backend answers (DF-8h-7): `rate` in the direction asked, `inverse_rate` the other way. The fake plays the
                // backend, so it may divide; the page must not.
                .map(([date, rate]) => {
                    const asked = item.from_amount.code === slug.split('-')[0] ? rate : 1 / rate;
                    return {from_amount: {code: item.from_amount.code}, to_amount: {code: item.to}, conversion_date: date, rate: String(asked), inverse_rate: String(1 / asked), backward_fill_info: null};
                })
        );
    });
    const signalResults = items.flatMap((item, index) => (item.signals?.length ? [{request_index: index, signals: item.signals.map((signal) => ({instance_id: signal.instance_id, signal_code: signal.signal_code, status: 'unavailable'}))}] : []));
    return {results, signal_results: signalResults};
}

const failureOf = (message: string, status: number, data: unknown = {}) => Object.assign(new Error(message), {response: {status, headers: {'x-request-id': 'req-perf1c'}, data}});
/** A server error with a request id: what the user is told then carries the id, never the error's own message. */
const ratesFailure = () => failureOf('rates-server-boom', 503);
const routesFailure = () => failureOf('routes-server-boom', 503);
/** «No rates»: an answer, not a failure. */
const noRates = () => failureOf('rates-none', 404, {detail: 'All conversions failed'});
const tooLarge = () => failureOf('rates-refused', 422, {detail: {code: 'bulk_too_many_items', max_items: 1, items: 2}});

const card = (slug: Slug) => screen.getByTestId(`fx-card-${slug}`);
/** The points the card's mini chart draws now, or null when the card draws no chart. */
function drawn(slug: Slug): Array<[string, number]> | null {
    const chart = within(card(slug)).queryByTestId('stub-line-chart');
    if (!chart) return null;
    const props = boundary.charts.get(chart) as ChartProps | undefined;
    expect(props, 'control: the chart on screen is the stand-in whose props were kept').toBeDefined();
    return props!.data.map((point) => [point.date, point.value]);
}

function expectDrawn(slug: Slug, rates: Record<string, number>) {
    expect(drawn(slug), `the rates ${slug} draws`).toEqual(points(rates));
}

function expectStillShown(rates: Rates = BEFORE) {
    for (const slug of SLUGS) expectDrawn(slug, rates[slug]);
}

function expectNoRates(slug: Slug) {
    expect(drawn(slug), `${slug} still draws rates`).toBeNull();
    expect(within(card(slug)).queryByTestId('fx-card-rate-missing'), `${slug} does not say it has no rate`).not.toBeNull();
}

const pageRoot = () => screen.getByTestId('fx-page');
const idle = () => waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
/** A macrotask boundary: what a settled promise sets off has run, and the page has drawn it. */
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

let directErrors: ReturnType<typeof vi.spyOn>;
let directShows: ReturnType<typeof vi.spyOn>;

function forgetCalls() {
    boundary.routes.mockClear();
    boundary.convert.mockClear();
    boundary.sync.mockClear();
    boundary.notify.mockClear();
    directErrors.mockClear();
    directShows.mockClear();
}

/** The page with its two cards drawing `rates`, nothing in flight; the calls are counted from here. */
async function openShowing(rates: Rates = BEFORE) {
    render(FxListPage);
    await screen.findByTestId('fx-card-EUR-USD');
    await waitFor(() => expectStillShown(rates));
    await idle();
    await flush();
    forgetCalls();
}

/** Waits for the reread that `act` sets off to have been asked and the page to have settled. */
async function reread(act: () => unknown) {
    await act();
    await waitFor(() => expect(boundary.convert, 'precondition: the rates were asked again').toHaveBeenCalled());
    await idle();
    await flush();
}

const reloadAll = () => fireEvent.click(screen.getByTestId('fx-refresh-all-button'));
const cardReload = () => fireEvent.click(within(card('EUR-USD')).getByRole('button', {name: get(_)('common.refresh')}));
const cardSync = () => fireEvent.click(screen.getByTestId('fx-pair-sync-EUR-USD'));
async function syncDialogCompletes() {
    expect(boundary.syncDialog.props, 'precondition: the page mounted its sync dialog').not.toBeNull();
    await boundary.syncDialog.props!.onsynced();
}
function changePeriod(start: string, end: string) {
    expect(boundary.picker.props, 'precondition: the page mounted its period picker').not.toBeNull();
    boundary.picker.props!.onchange(start, end);
}

function expectRatesSaidOnce(failure: Error) {
    const message = withRequestId(get(_), get(_)('fxDetail.loadFailed'), failure);
    expect(message, 'control: the sentence expected carries the code, not the error’s own message').toContain('req-perf1c');
    expect(message).not.toContain(failure.message);
    expect(boundary.notify, 'the failed reread is said once').toHaveBeenCalledTimes(1);
    expect(boundary.notify).toHaveBeenCalledWith(expect.objectContaining({name: 'fx.rates.reload-failed', toast: expect.objectContaining({variant: 'error', message})}));
    expect(directErrors, 'a second error toast beside the notification').not.toHaveBeenCalled();
}

function expectNothingSaid() {
    expect(boundary.notify).not.toHaveBeenCalled();
    expect(directErrors).not.toHaveBeenCalled();
}

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    // A session of its own, and empty stores: no case may find the rates another one left.
    session += 1;
    transitionClientSession(`perf1c-${session}`);
    for (const slug of [...SLUGS, 'CHF-USD']) removeFxStore(slug);
    setDateRange('2026-03-01', '2026-03-05');
    Object.assign(server, {rates: BEFORE, routes: ROUTES, down: null, downFor: null, routesDown: null, hold: null});
    release = () => {};
    boundary.syncDialog.props = null;
    boundary.addDialog.props = null;
    boundary.picker.props = null;
    boundary.routes.mockReset().mockImplementation(async () => {
        if (server.routesDown) throw server.routesDown;
        return server.routes;
    });
    boundary.convert.mockReset().mockImplementation(convert);
    boundary.sync.mockReset().mockImplementation(async () => ({results: []}));
    boundary.periodChanges.mockReset().mockImplementation(async () => ({items: []}));
    boundary.catalog.mockReset().mockImplementation(async () => ({items: [EMA]}));
    boundary.notify.mockReset();
    directErrors = vi.spyOn(toasts, 'error');
    directShows = vi.spyOn(toasts, 'show');
    // The page logs the failures these cases make, and the stand-in API's empty answers.
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    release();
    vi.restoreAllMocks();
});

describe('FX list — «Reload All» and the sync dialog, when the rates cannot be read (PERF-1c)', () => {
    const TRIGGERS = [
        {trigger: '«Reload All»', act: reloadAll},
        {trigger: 'the sync dialog completing', act: syncDialogCompletes},
    ];

    it.each(TRIGGERS)('after $trigger, every card still shows the rates it showed', async ({act}) => {
        await openShowing();
        server.down = ratesFailure();

        await reread(act);

        expectStillShown();
    });

    it.each(TRIGGERS)('after $trigger, it says so once: fx.rates.reload-failed, with the code of the server error', async ({act}) => {
        await openShowing();
        const failure = ratesFailure();
        server.down = failure;

        await reread(act);

        expectRatesSaidOnce(failure);
        expect(directShows).not.toHaveBeenCalled();
    });

    it('with the routes failing too, every card still shows its rates', async () => {
        await openShowing();
        server.routesDown = routesFailure();
        server.down = ratesFailure();

        await reread(reloadAll);

        expect(boundary.routes, 'precondition: the routes were asked again').toHaveBeenCalledTimes(1);
        expectStillShown();
    });

    it('with the routes failing too, the one click is said once, by the routes’ message', async () => {
        await openShowing();
        server.routesDown = routesFailure();
        server.down = ratesFailure();

        await reread(reloadAll);

        expect(boundary.routes, 'precondition: the routes were asked again').toHaveBeenCalledTimes(1);
        expect(boundary.notify).toHaveBeenCalledTimes(1);
        expect(boundary.notify).toHaveBeenCalledWith(expect.objectContaining({name: 'fx.pairs.reload-failed'}));
        expect(directErrors).not.toHaveBeenCalled();
        expect(directShows).not.toHaveBeenCalled();
    });

    it('with the period «All», every card keeps its whole history, days before 2000 included, and it is said once', async () => {
        setDateRange('min', 'max');
        server.rates = WHOLE_HISTORY;
        await openShowing(WHOLE_HISTORY);
        const failure = ratesFailure();
        server.down = failure;

        await reread(reloadAll);

        const asked = boundary.convert.mock.calls.flatMap(([items]) => items as ConvertItem[]);
        expect(
            asked.map((item) => item.date_range.start),
            'precondition: «All» was pending again, the rates asked from `min`',
        ).toContain('min');
        expectStillShown(WHOLE_HISTORY);
        expectRatesSaidOnce(failure);
    });

    it('while the reread is out, the page is busy and every card keeps its line', async () => {
        await openShowing();
        holdConversions();

        await reloadAll();
        await waitFor(() => expect(boundary.convert, 'precondition: the rates are being asked').toHaveBeenCalled());
        await flush();

        expect(pageRoot()).toHaveAttribute('data-busy', 'true');
        expectStillShown();

        release();
        await idle();
    });

    it('a reload that succeeds replaces every value, drops the day the server no longer has, and really asked, signals included', async () => {
        const definition = mapBackendSignalDefinition(EMA);
        setPairSettings('EUR-USD', {...getSettingsForPair('EUR-USD', 'fx'), signals: [createSignalConfig(definition, 0)]});
        render(FxListPage);
        await screen.findByTestId('fx-card-EUR-USD');
        await waitFor(() => expectStillShown());
        await idle();
        await flush();
        const atMount = boundary.convert.mock.calls.flatMap(([items]) => items as ConvertItem[]);
        expect(
            atMount.some((item) => item.from_amount.code === 'EUR' && item.signals?.length === 1),
            'precondition: the configured signal was asked when the page opened',
        ).toBe(true);
        forgetCalls();
        server.rates = AFTER;

        await reread(reloadAll);

        expectStillShown(AFTER);
        const asked = boundary.convert.mock.calls.flatMap(([items]) => items as ConvertItem[]);
        expect(asked.map((item) => ({from: item.from_amount.code, to: item.to, range: item.date_range, signals: item.signals?.length ?? 0})).sort((a, b) => a.from.localeCompare(b.from))).toEqual([
            {from: 'EUR', to: 'USD', range: {start: '2026-03-01', end: '2026-03-05'}, signals: 1},
            {from: 'GBP', to: 'USD', range: {start: '2026-03-01', end: '2026-03-05'}, signals: 0},
        ]);
        expectNothingSaid();
    });
});

describe('FX list — one card’s Reload and Sync, when the rates cannot be read (PERF-1c)', () => {
    it.each([
        {trigger: 'Reload', act: cardReload, syncs: 0},
        {trigger: 'Sync (the sync went through)', act: cardSync, syncs: 1},
    ])('after a card’s $trigger, the card keeps its rates and it is said once', async ({act, syncs}) => {
        await openShowing();
        const failure = ratesFailure();
        server.down = failure;

        await reread(act);

        expect(boundary.sync).toHaveBeenCalledTimes(syncs);
        expectStillShown();
        expectRatesSaidOnce(failure);
    });
});

describe('FX list — the «Reload» of the rows selected in the table is one gesture (PERF-1c)', () => {
    /** The page showing its two pairs, turned to the table. */
    async function openTable() {
        await openShowing();
        await fireEvent.click(screen.getByTestId('view-mode-list'));
        await screen.findByTestId('dt-row-checkbox-EUR-USD');
        forgetCalls();
    }

    /** Both rows selected and their «Reload» pressed; resolves once the whole selection has been gone through. */
    async function reloadSelection() {
        for (const slug of SLUGS) await fireEvent.click(screen.getByTestId(`dt-row-checkbox-${slug}`));
        expect(screen.getByTestId('selection-toolbar'), 'precondition: both rows are selected').toHaveAttribute('data-selected-count', '2');
        await fireEvent.click(screen.getByTestId('toolbar-action-refresh'));
        await waitFor(() =>
            expect(
                boundary.convert.mock.calls
                    .flatMap(([items]) => items as ConvertItem[])
                    .map((item) => item.from_amount.code)
                    .sort(),
                'precondition: the rates of both rows were asked again',
            ).toEqual(['EUR', 'GBP']),
        );
        // The page drops the selection when it has gone through every row.
        await waitFor(() => expect(screen.queryByTestId('selection-toolbar')).toBeNull());
        await idle();
        await flush();
    }

    /** The table still writes each row's last rate, and the cards, back on screen, draw every point. */
    async function expectRowsKept(rates: Rates = BEFORE) {
        for (const slug of SLUGS) {
            const row = document.querySelector<HTMLElement>(`tr[data-row-id="${slug}"]`);
            expect(row, `the row of ${slug}`).not.toBeNull();
            expect(row!.querySelector('[data-fx-rate-state="missing"]'), `the row of ${slug} lost its rate`).toBeNull();
            const [, last] = points(rates[slug]).at(-1)!;
            // The rate cell writes it compact (DF-8h-3), as the table's own formatter does
            const compact = document.createElement('span');
            compact.innerHTML = formatCompactNumberHtml(floatDecimalText(last)!);
            expect(row!.querySelector('td[data-column-id="rate"]')).toHaveTextContent(compact.textContent!);
        }
        await fireEvent.click(screen.getByTestId('view-mode-grid'));
        await screen.findByTestId('fx-card-EUR-USD');
        expectStillShown(rates);
    }

    it('when every reread fails, every row keeps its rates', async () => {
        await openTable();
        server.down = ratesFailure();

        await reloadSelection();

        await expectRowsKept();
    });

    it('when every reread fails, it is said once for the whole selection', async () => {
        await openTable();
        const failure = ratesFailure();
        server.down = failure;

        await reloadSelection();

        expectRatesSaidOnce(failure);
        expect(directShows).not.toHaveBeenCalled();
    });

    it('a second «Reload» of the selection that fails is said again, once', async () => {
        await openTable();
        const failure = ratesFailure();
        server.down = failure;
        await reloadSelection();
        expect(boundary.notify, 'precondition: the first gesture was said').toHaveBeenCalled();
        forgetCalls();

        await reloadSelection();

        expectRatesSaidOnce(failure);
        await expectRowsKept();
    });

    it('when only the second row’s reread fails, it is still said, once', async () => {
        await openTable();
        const failure = ratesFailure();
        server.downFor = {from: 'GBP', failure};

        await reloadSelection();

        expect(
            boundary.convert.mock.calls.map(([items]) => (items as ConvertItem[])[0].from_amount.code),
            'precondition: the row that fails is not the first one gone through',
        ).toEqual(['EUR', 'GBP']);
        expectRatesSaidOnce(failure);
        await expectRowsKept();
    });
});

describe('FX list — a pair added, when its rates cannot be read (PERF-1c)', () => {
    it('is said once, and the pairs already there keep their rates', async () => {
        await openShowing();
        server.routes = {items: [...ROUTES.items, route('CHF', 'USD')]};
        // As the write of the new route does through the bus: the routes held are no longer current.
        invalidateFxRoutes();
        const failure = ratesFailure();
        server.down = failure;
        expect(boundary.addDialog.props, 'precondition: the page mounted its add-pair dialog').not.toBeNull();

        await reread(() => boundary.addDialog.props!.oncreated({base: 'CHF', quote: 'USD', slug: 'CHF-USD', hasRealProvider: true, autoSyncStarted: false}));

        expect(boundary.routes, 'precondition: the routes were read again').toHaveBeenCalledTimes(1);
        expectStillShown();
        expectNoRates('CHF-USD' as Slug);
        expectRatesSaidOnce(failure);
        expect(directShows).not.toHaveBeenCalled();
    });
});

describe('FX list — a reread answered «no rates» (404) is believed (PERF-1c)', () => {
    it.each([
        {trigger: '«Reload All»', act: reloadAll, emptied: SLUGS as readonly Slug[]},
        {trigger: 'a card’s Reload', act: cardReload, emptied: ['EUR-USD'] as readonly Slug[]},
    ])('after $trigger, the cards asked keep no old rate, and nothing is said', async ({act, emptied}) => {
        await openShowing();
        server.down = noRates();

        await reread(act);

        for (const slug of emptied) expectNoRates(slug);
        for (const slug of SLUGS.filter((other) => !emptied.includes(other))) expectDrawn(slug, BEFORE[slug]);
        expectNothingSaid();
    });

    it('under «All» too', async () => {
        setDateRange('min', 'max');
        server.rates = WHOLE_HISTORY;
        await openShowing(WHOLE_HISTORY);
        server.down = noRates();

        await reread(reloadAll);

        for (const slug of SLUGS) expectNoRates(slug);
        expectNothingSaid();
    });
});

describe('FX list — a reread refused as too large keeps the cards, and the refusal toast speaks alone (PERF-1c)', () => {
    const TRIGGERS = [
        {trigger: '«Reload All»', act: reloadAll},
        {trigger: 'a card’s Reload', act: cardReload},
    ];

    it.each(TRIGGERS)('after $trigger, the cards keep their rates', async ({act}) => {
        await openShowing();
        server.down = tooLarge();

        await reread(act);

        expectStillShown();
    });

    it.each(TRIGGERS)('after $trigger, only the existing refusal toast is shown', async ({act}) => {
        await openShowing();
        const failure = tooLarge();
        const sentence = bulkRefusalMessage(failure, get(_));
        expect(sentence, 'control: this failure is a bulk refusal').not.toBeNull();
        server.down = failure;

        await reread(act);

        expect(directErrors).toHaveBeenCalledTimes(1);
        expect(directErrors).toHaveBeenCalledWith(sentence);
        expect(boundary.notify).not.toHaveBeenCalled();
    });
});

describe('FX list — what did not ask to keep the old rates (PERF-1c)', () => {
    it('the sync of a new pair gets the rates failure back, and the page says nothing of its own', async () => {
        await openShowing();
        // As the creation flow does before it hands over: only the new pair's rates are dropped.
        getFxStore('EUR-USD').invalidateAll();
        const failure = ratesFailure();
        server.down = failure;
        expect(boundary.addDialog.props, 'precondition: the page mounted its add-pair dialog').not.toBeNull();

        await expect(boundary.addDialog.props!.onsynced({sessionGeneration: getClientSessionGeneration()})).rejects.toBe(failure);
        await idle();
        await flush();

        expect(boundary.convert, 'precondition: the rates were asked again').toHaveBeenCalled();
        expectNothingSaid();
        expect(directShows).not.toHaveBeenCalled();
    });

    it.each([
        {period: 'sharing two days with the old one', start: '2026-03-03', end: '2026-03-20', left: {'EUR-USD': {'2026-03-03': 1.11, '2026-03-04': 1.12}, 'GBP-USD': {'2026-03-03': 1.31, '2026-03-04': 1.32}} as Rates | null},
        {period: 'sharing none', start: '2026-04-01', end: '2026-04-10', left: null},
    ])('a failed change to a period $period shows no rate from outside it', async ({start, end, left}) => {
        await openShowing();
        server.down = ratesFailure();

        await reread(() => changePeriod(start, end));

        for (const slug of SLUGS) {
            if (left) expectDrawn(slug, left[slug]);
            else expectNoRates(slug);
        }
    });

    it('a price catch-up that cannot read the rates leaves the cards as they are, in silence', async () => {
        await openShowing();
        server.down = ratesFailure();

        await reread(() => notifyPricesCaughtUp());
        await flush();

        expectStillShown();
        expectNothingSaid();
        expect(directShows).not.toHaveBeenCalled();
    });
});
