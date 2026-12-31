// @vitest-environment jsdom
/**
 * A portfolio report that cannot be loaded is said on screen, with «Retry»: the Dashboard and a broker's page.
 *
 * With no report the body drew the figures of an empty account (net worth 0, no holdings) and nothing said that a
 * request had failed. Now the notice stands, under the toolbar, in place of the tabs that draw the report: Overview,
 * Positions and Risk. Allocation, Transactions and Info ask their own, and stay.
 *
 * An answer with nothing in it is not a failure: the growth chart then waits for no operation either.
 *
 * The Transactions tab says a failed read of its own in the same words, and a failed «Refresh» over figures says why.
 *
 * The real view, the real controller, the real stores: only the Broker list, the report request, the two lists of the
 * currency selector and the Transactions read (an empty one) are answered here. The other requests fail as with the server off (`__tests__/noNetwork.ts`) and are not this file's subject.
 *
 * States are read from test ids and attributes, never from a translation.
 */
import {createRawSnippet} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';
import {_} from 'svelte-i18n';
import {get} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {resetBrokerStore} from '$lib/stores/reference/brokerStore';
import PortfolioView from './PortfolioView.svelte';

// Node's own `localStorage` global shadows jsdom's and answers undefined.
vi.hoisted(() => {
    for (const name of ['localStorage', 'sessionStorage']) {
        const values = new Map<string, string>();
        Object.defineProperty(globalThis, name, {
            configurable: true,
            writable: true,
            value: {
                getItem: (key: string) => values.get(key) ?? null,
                setItem: (key: string, value: string) => void values.set(key, String(value)),
                removeItem: (key: string) => void values.delete(key),
                clear: () => values.clear(),
                key: (index: number) => [...values.keys()][index] ?? null,
                get length() {
                    return values.size;
                },
            },
        });
    }
});

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', () => {
    const value = () => ({url: new URL('http://localhost/page'), params: {}, route: {id: '/(app)'}, status: 200, error: null, data: {}, form: null, state: {}});
    const page = {
        subscribe(run: (v: unknown) => void) {
            run(value());
            return () => undefined;
        },
    };
    return {page, navigating: page, updated: {subscribe: page.subscribe, check: async () => false}};
});
vi.mock('$app/navigation', () => ({
    goto: vi.fn(async () => undefined),
    replaceState: vi.fn(),
    afterNavigate: () => undefined,
    beforeNavigate: () => undefined,
    onNavigate: () => undefined,
    invalidate: async () => undefined,
    invalidateAll: async () => undefined,
}));

const OWNED = {id: 7, name: 'Broker probe', user_role: 'OWNER', user_share_percentage: '1'};

/** The requests as the spies see them: the generated client's types are too deep for `vi.spyOn` to instantiate. */
type Read = (...args: unknown[]) => Promise<unknown>;
const client = zodiosApi as unknown as {
    list_brokers_api_v1_brokers_get: Read;
    get_portfolio_report_api_v1_portfolio_report_post: Read;
    list_currencies_api_v1_utilities_currencies_get: Read;
    list_routes_api_v1_fx_providers_routes_get: Read;
    query_transactions_api_v1_transactions_get: Read;
};
/** The report request. It fails until a test answers it. */
let reportRead: MockInstance<Read>;
/** The Transactions read. It answers an empty list until a test fails it. */
let transactionsRead: MockInstance<Read>;
let nextUser = 2100;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(++nextUser);
    resetBrokerStore();
    localStorage.clear();
    sessionStorage.clear();
    // The API client writes each failed request; that is its job, not this file's subject.
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    vi.spyOn(client, 'list_brokers_api_v1_brokers_get').mockResolvedValue({items: [OWNED], inaccessible: []});
    // What the toolbar's currency selector offers: the currencies of a configured exchange route.
    vi.spyOn(client, 'list_currencies_api_v1_utilities_currencies_get').mockResolvedValue({items: ['EUR', 'USD'].map((code) => ({code, name: code, symbol: code}))});
    vi.spyOn(client, 'list_routes_api_v1_fx_providers_routes_get').mockResolvedValue({items: [{base: 'EUR', quote: 'USD'}]});
    transactionsRead = vi.spyOn(client, 'query_transactions_api_v1_transactions_get').mockResolvedValue([]);
    reportRead = vi.spyOn(client, 'get_portfolio_report_api_v1_portfolio_report_post').mockRejectedValue(new Error('fake report failure'));
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

const WAIT = {timeout: 3_000};
const notice = () => screen.findByTestId('report-load-failed', undefined, WAIT);
const retryButton = () => within(screen.getByTestId('report-load-failed')).getByTestId('report-load-retry');
const idle = (root: string) => waitFor(() => expect(screen.getByTestId(root)).toHaveAttribute('data-busy', 'false'), WAIT);

const PAGES = [
    {name: 'the Dashboard', props: {}, root: 'dashboard-page', toolbar: 'dashboard-controls', body: 'dashboard-overview-tab', refresh: 'sync-button', currency: 'dashboard-target-currency', transactionsTab: 'dashboard-tab-transazioni', transactions: 'dashboard-transactions-tab'},
    {
        name: 'a broker page',
        props: {scope: {kind: 'broker' as const, brokerId: OWNED.id}},
        root: 'broker-detail-page',
        toolbar: 'broker-controls',
        body: 'broker-overview-tab',
        refresh: 'broker-refresh',
        currency: 'broker-detail-target-currency',
        transactionsTab: 'broker-tab-transazioni',
        transactions: 'broker-transactions-tab',
    },
];

describe.each(PAGES)('a report that cannot be loaded, on $name', ({props, root, toolbar, body, refresh, currency}) => {
    it('says so under the toolbar, and draws none of the figures of an empty account', async () => {
        render(PortfolioView, {props});
        await notice();
        await idle(root);
        expect(screen.getByTestId(toolbar)).toBeInTheDocument();
        expect(screen.queryByTestId(body)).toBeNull();
    });

    it('«Retry» keeps the notice until the answer is in, then draws the page', async () => {
        render(PortfolioView, {props});
        await notice();
        await idle(root);
        let answer!: (value: unknown) => void;
        reportRead.mockImplementation(
            () =>
                new Promise((resolve) => {
                    answer = resolve;
                }),
        );
        const asked = reportRead.mock.calls.length;
        await fireEvent.click(retryButton());
        await waitFor(() => expect(reportRead.mock.calls.length).toBeGreaterThan(asked), WAIT);
        expect(retryButton()).toHaveAttribute('aria-busy', 'true');
        expect(screen.queryByTestId(body)).toBeNull();

        answer({history: []});
        await waitFor(() => expect(screen.queryByTestId('report-load-failed')).toBeNull(), WAIT);
        expect(screen.getByTestId(body)).toBeInTheDocument();
    });

    it('the toolbar stays the way out: back to a currency that answers, the figures are back', async () => {
        reportRead.mockImplementation((question) => ((question as {target_currency?: string}).target_currency === 'USD' ? Promise.reject(new Error('fake report failure')) : Promise.resolve({history: []})));
        render(PortfolioView, {props});
        await screen.findByTestId(body, undefined, WAIT);
        await idle(root);
        const choose = async (code: string) => {
            await fireEvent.click(screen.getByTestId(`${currency}-trigger`));
            await fireEvent.click(await screen.findByTestId(`search-select-option-${code}`, undefined, WAIT));
        };

        await choose('USD');
        await notice();
        await idle(root);
        expect(screen.queryByTestId(body)).toBeNull();

        await choose('EUR');
        await waitFor(() => expect(screen.queryByTestId('report-load-failed')).toBeNull(), WAIT);
        expect(screen.getByTestId(body)).toBeInTheDocument();
    });

    it('a «Refresh» of the toolbar that fails again leaves the notice', async () => {
        render(PortfolioView, {props});
        await notice();
        await idle(root);
        const asked = reportRead.mock.calls.length;
        await fireEvent.click(screen.getByTestId(refresh));
        await waitFor(() => expect(reportRead.mock.calls.length).toBeGreaterThan(asked), WAIT);
        await idle(root);
        expect(screen.getByTestId('report-load-failed')).toBeInTheDocument();
        expect(screen.queryByTestId(body)).toBeNull();
    });
});

/** What a broker's page gives its Info tab: here only something to find. */
const infoTab = createRawSnippet(() => ({render: () => '<div data-testid="broker-info-probe"></div>'}));

const BROKER_TABS = [
    {tab: 'broker-tab-panoramica', body: 'broker-overview-tab', drawsReport: true},
    {tab: 'broker-tab-posizioni', body: 'broker-holdings', drawsReport: true},
    {tab: 'broker-tab-risk', body: 'broker-risk-tab', drawsReport: true},
    {tab: 'broker-tab-allocazione', body: 'broker-allocation-tab', drawsReport: false},
    {tab: 'broker-tab-transazioni', body: 'broker-transactions-tab', drawsReport: false},
    {tab: 'broker-tab-info', body: 'broker-info-probe', drawsReport: false},
];

describe.each(BROKER_TABS)('a report that cannot be loaded, on the tab $tab', ({tab, body, drawsReport}) => {
    it(drawsReport ? 'shows the notice in place of the tab' : 'leaves the tab as it is, with no notice', async () => {
        render(PortfolioView, {props: {scope: {kind: 'broker' as const, brokerId: OWNED.id}, infoTab}});
        await notice();
        await fireEvent.click(screen.getByTestId(tab));
        await waitFor(() => expect(screen.getByTestId(tab)).toHaveAttribute('aria-selected', 'true'), WAIT);
        if (drawsReport) {
            expect(screen.getByTestId('report-load-failed')).toBeInTheDocument();
            expect(screen.queryByTestId(body)).toBeNull();
        } else {
            expect(await screen.findByTestId(body, undefined, WAIT)).toBeInTheDocument();
            expect(screen.queryByTestId('report-load-failed')).toBeNull();
        }
    });
});

describe.each(PAGES)('a Transactions list that cannot be loaded, on $name', ({props, root, refresh, transactionsTab, transactions}) => {
    const said = () => screen.findByTestId(`${transactions}-load-failed`, undefined, WAIT);

    /** The page with its report, and the Transactions tab open on a read that fails. */
    async function openFailing() {
        reportRead.mockResolvedValue({history: []});
        transactionsRead.mockRejectedValue(new Error('fake list failure'));
        render(PortfolioView, {props});
        await idle(root);
        await fireEvent.click(await screen.findByTestId(transactionsTab, undefined, WAIT));
        await said();
        await idle(root);
    }

    it('says so in the tab, with no empty list under it', async () => {
        await openFailing();
        expect(screen.queryByTestId(`${transactions}-list`)).toBeNull();
    });

    it('a «Refresh» of the toolbar that fails again leaves the notice', async () => {
        await openFailing();
        const asked = transactionsRead.mock.calls.length;
        await fireEvent.click(screen.getByTestId(refresh));
        await waitFor(() => expect(transactionsRead.mock.calls.length).toBeGreaterThan(asked), WAIT);
        await idle(root);
        expect(screen.getByTestId(`${transactions}-load-failed`)).toBeInTheDocument();
    });

    it('«Retry» that answers draws the list', async () => {
        await openFailing();
        transactionsRead.mockResolvedValue([]);
        await fireEvent.click(within(screen.getByTestId(`${transactions}-load-failed`)).getByTestId(`${transactions}-load-retry`));
        await waitFor(() => expect(screen.queryByTestId(`${transactions}-load-failed`)).toBeNull(), WAIT);
        expect(screen.getByTestId(`${transactions}-list`)).toBeInTheDocument();
    });
});

describe.each(PAGES)('a portfolio with nothing in it yet, on $name', ({props, root}) => {
    it('the growth chart stops waiting for its operations when the report comes after them', async () => {
        let answer!: (value: unknown) => void;
        reportRead.mockImplementation(
            () =>
                new Promise((resolve) => {
                    answer = resolve;
                }),
        );
        render(PortfolioView, {props});
        const chart = await screen.findByTestId('growth-chart', undefined, WAIT);
        await waitFor(() => expect(transactionsRead).toHaveBeenCalled(), WAIT);
        await waitFor(() => expect(reportRead).toHaveBeenCalled(), WAIT);
        // The operations are in, and drawn as far as they can be, before the report answers.
        await new Promise((resolve) => setTimeout(resolve, 50));
        expect(chart).toHaveAttribute('data-operations', 'loading');

        answer({history: []});
        await idle(root);
        await waitFor(() => expect(chart).toHaveAttribute('data-operations', 'drawn'));
        expect(chart).toHaveAttribute('data-operations-marks', '0');
    });

    it('nor does it wait on «All», which no first day will ever resolve', async () => {
        setDateRange('min', 'max');
        reportRead.mockResolvedValue({history: []});
        render(PortfolioView, {props});
        const chart = await screen.findByTestId('growth-chart', undefined, WAIT);
        await idle(root);
        await waitFor(() => expect(chart).toHaveAttribute('data-operations', 'drawn'));
        expect(transactionsRead, 'no question without a start').not.toHaveBeenCalled();
    });
});

describe.each(PAGES)('a «Refresh» that fails with figures on screen, on $name', ({props, root, body, refresh}) => {
    it('says the reason the server gave, not the words of the transport', async () => {
        reportRead.mockResolvedValue({history: []});
        const toast = vi.spyOn(toasts, 'error');
        render(PortfolioView, {props});
        await screen.findByTestId(body, undefined, WAIT);
        await idle(root);

        reportRead.mockRejectedValue(Object.assign(new Error('Request failed with status code 500'), {response: {status: 500, statusText: 'Internal Server Error', data: {detail: 'fake reason of the server'}}}));
        await fireEvent.click(screen.getByTestId(refresh));

        // Other toasts of the page may stand beside it (the AI Export's list, not answered here).
        const said = () => toast.mock.calls.map((call) => String(call[0]));
        await waitFor(() => expect(said()).toContainEqual(expect.stringContaining('fake reason of the server')), WAIT);
        expect(said()).not.toContainEqual(expect.stringContaining('status code'));
        // It opens with the word of the button that was pressed, not with another one for the same thing.
        const button = get(_)('dashboard.syncData');
        expect(button, 'the two words differ in this language').not.toBe(get(_)('common.refresh'));
        expect(said()).toContainEqual(expect.stringMatching(new RegExp(`^${button} — .*fake reason of the server`)));
    });
});
