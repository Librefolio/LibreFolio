// @vitest-environment jsdom
/**
 * PortfolioTransactionsTab — the Transactions tab of the Dashboard and of a broker's page, around the rows of
 * `PortfolioTransactions` (PERF-5a/5c; Vitest + jsdom).
 *
 * What the tab draws of the state of its rows:
 *   - the container of the table, `<testId>-list` (but for the failed read below): `data-stale="true|false"`, and `inert` while
 *     `transactions.stale` (the rows come from an entry that is old, or their read failed): seen, not acted on;
 *   - while `transactions.stale && !transactions.refreshing` (nothing on the way will replace them): a notice,
 *     `<testId>-stale-notice`, an `InfoBanner` with the sentence `transactions.reloadFailed`, naming the button of this page, outside the locked
 *     container;
 *   - `transactions.loading && no rows`: the spinner, and no table, as before;
 *   - `transactions.failed` (the read failed with no rows to show): in place of the list, `<testId>-load-failed`, the
 *     sentence `dashboard.reportLoadFailed` with «Retry» (`<testId>-load-retry`);
 *   - the bar (`bar` snippet) stays outside the locked container: its buttons work on old rows too;
 *   - the existing `tableTestId` stays on a `div` around the table.
 *
 * How it is tested: the real tab and the real `PortfolioTransactions` (a class of runes, whose fields the cases set). The
 * table is a stand-in (`$test/TransactionsTableStub.svelte`, which draws its row count) and the modal of a row is nothing:
 * they have their own specs. jsdom has no `inert`: it neither reflects the property nor blocks a click. The cases read
 * that the tab sets it.
 *
 * RED until `PortfolioTransactionsTab.svelte` draws `<testId>-list` and the notice.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, tick} from 'svelte';
import {get} from 'svelte/store';
import {_} from 'svelte-i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

vi.mock('$lib/api', () => ({zodiosApi: {}, ApiError: class ApiError extends Error {}, axiosInstance: {}}));
vi.mock('$lib/features/transactions/TransactionsTable.svelte', async () => ({default: (await import('$test/TransactionsTableStub.svelte')).default}));
vi.mock('$lib/features/transactions/form/TransactionFormModal.svelte', () => ({default: () => undefined}));

import {PortfolioTransactions} from './portfolioTransactions.svelte';
import PortfolioTransactionsTab from './PortfolioTransactionsTab.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

const ID = 'perf5-tab';
const TABLE_ID = 'perf5-table';
const row = (id: number) => ({id}) as unknown as TXReadItem;

interface State {
    stale: boolean;
    refreshing: boolean;
    loading: boolean;
    rows: number;
    failed: boolean;
}

/** The fields the tab reads, as `PortfolioTransactions` publishes them; `stale` and `refreshing` are new there. */
type Fields = PortfolioTransactions & {stale: boolean; refreshing: boolean};

function transactions(state: Partial<State> = {}): Fields {
    const ctl = new PortfolioTransactions({ownedBrokerIds: () => [1], brokerIds: () => [1], period: () => ({historyStart: '2026-01-01', start: '2026-01-01', end: '2026-06-30', isMaxPending: false})}) as Fields;
    apply(ctl, state);
    return ctl;
}

function apply(ctl: Fields, state: Partial<State>) {
    const {rows = 3, stale = false, refreshing = false, loading = false, failed = false} = state;
    ctl.failed = failed;
    ctl.mainRows = Array.from({length: rows}, (_unused, index) => row(index + 1));
    ctl.stale = stale;
    ctl.refreshing = refreshing;
    ctl.loading = loading;
}

const bar = createRawSnippet(() => ({render: () => '<div data-testid="perf5-bar"><button data-testid="perf5-bar-button">x</button></div>'}));

function mount(ctl: Fields) {
    return render(PortfolioTransactionsTab, {transactions: ctl, brokers: [], testId: ID, tableTestId: TABLE_ID, period: {start: '2026-01-01', end: '2026-06-30'}, bar});
}

const list = () => screen.getByTestId(`${ID}-list`);
const notice = () => screen.queryByTestId(`${ID}-stale-notice`);
const isInert = (element: HTMLElement) => element.hasAttribute('inert') || (element as HTMLElement & {inert?: unknown}).inert === true;
const tableStub = () => screen.queryByTestId('stub-transactions-table');

describe('PortfolioTransactionsTab · rows that are current', () => {
    it('draws the table inside the container, not locked, with no notice', async () => {
        mount(transactions({rows: 3}));

        const container = await screen.findByTestId(`${ID}-list`);
        expect(container).toHaveAttribute('data-stale', 'false');
        expect(isInert(container), 'the rows can be acted on').toBe(false);
        expect(within(container).getByTestId('stub-transactions-table')).toHaveAttribute('data-rows', '3');
        expect(notice()).toBeNull();
    });

    it('keeps the test id of the table on a div that holds it', async () => {
        mount(transactions());

        const table = await screen.findByTestId(TABLE_ID);
        expect(table.tagName).toBe('DIV');
        expect(table).toContainElement(screen.getByTestId('stub-transactions-table'));
    });

    it('the root holds the bar and the list', async () => {
        mount(transactions());

        const root = await screen.findByTestId(ID);
        expect(root).toContainElement(screen.getByTestId('perf5-bar'));
        expect(root).toContainElement(list());
    });
});

describe('PortfolioTransactionsTab · rows that are old', () => {
    it('with a read on the way: locked, no notice', async () => {
        mount(transactions({stale: true, refreshing: true}));

        const container = await screen.findByTestId(`${ID}-list`);
        expect(container).toHaveAttribute('data-stale', 'true');
        expect(isInert(container), 'old rows are seen, not acted on').toBe(true);
        expect(within(container).getByTestId('stub-transactions-table')).toHaveAttribute('data-rows', '3');
        expect(notice(), 'something on the way will replace them').toBeNull();
    });

    it('with no read on the way: locked, and a notice with the sentence of the failed update, outside the locked container', async () => {
        mount(transactions({stale: true, refreshing: false}));

        const container = await screen.findByTestId(`${ID}-list`);
        expect(container).toHaveAttribute('data-stale', 'true');
        expect(isInert(container)).toBe(true);
        const banner = await screen.findByTestId(`${ID}-stale-notice`);
        expect(container.contains(banner), 'the notice is outside the locked container').toBe(false);
        expect(banner.closest('[inert]'), 'and under no locked ancestor').toBeNull();
        expect(banner.querySelector('[data-testid^="info-banner-"]'), 'it is an InfoBanner').not.toBeNull();
        const button = get(_)('dashboard.syncData');
        const sentence = get(_)('transactions.reloadFailed', {values: {button}});
        expect(sentence, 'precondition: the catalogue holds the sentence').not.toBe('transactions.reloadFailed');
        expect(sentence, 'the sentence names the button of the toolbar').toContain(button);
        expect(banner).toHaveTextContent(sentence);
    });

    it.each(['en', 'it', 'fr', 'es'])('the sentence names the button of this page, not the one of the Transactions page (%s)', async (language) => {
        await setupI18n(language);
        try {
            mount(transactions({stale: true}));
            const banner = await screen.findByTestId(`${ID}-stale-notice`);
            expect(banner.textContent).toMatch(new RegExp(`«\\s?${get(_)('dashboard.syncData')}\\s?»`));
            expect(banner).not.toHaveTextContent(get(_)('transactions.refresh'));
        } finally {
            await setupI18n('en');
        }
    });

    it('the notice is in the root of the tab', async () => {
        mount(transactions({stale: true}));

        expect(await screen.findByTestId(ID)).toContainElement(await screen.findByTestId(`${ID}-stale-notice`));
    });

    it('the table is still drawn with the rows it has', async () => {
        mount(transactions({rows: 5, stale: true}));

        expect(await screen.findByTestId('stub-transactions-table')).toHaveAttribute('data-rows', '5');
    });
});

describe('PortfolioTransactionsTab · the state moves while it is on screen', () => {
    it('a read in background that ends well frees the rows and takes the notice away', async () => {
        const ctl = transactions({stale: true, refreshing: true});
        mount(ctl);
        await screen.findByTestId(`${ID}-list`);

        ctl.refreshing = false;
        await tick();
        await waitFor(() => expect(notice()).not.toBeNull());

        ctl.stale = false;
        await tick();
        await waitFor(() => expect(notice()).toBeNull());
        expect(list()).toHaveAttribute('data-stale', 'false');
        expect(isInert(list())).toBe(false);
    });

    it('a read that starts again takes the notice away and keeps the rows locked', async () => {
        const ctl = transactions({stale: true, refreshing: false});
        mount(ctl);
        await screen.findByTestId(`${ID}-stale-notice`);

        ctl.refreshing = true;
        await tick();

        await waitFor(() => expect(notice()).toBeNull());
        expect(list()).toHaveAttribute('data-stale', 'true');
        expect(isInert(list())).toBe(true);
    });

    it('new rows replace the old ones in the same table', async () => {
        const ctl = transactions({rows: 3, stale: true, refreshing: true});
        mount(ctl);
        await screen.findByTestId(`${ID}-list`);

        apply(ctl, {rows: 4, stale: false, refreshing: false});
        await tick();

        await waitFor(() => expect(tableStub()).toHaveAttribute('data-rows', '4'));
        expect(list()).toHaveAttribute('data-stale', 'false');
    });
});

describe('PortfolioTransactionsTab · the bar', () => {
    it.each([
        {what: 'current rows', state: {stale: false}},
        {what: 'old rows with a read on the way', state: {stale: true, refreshing: true}},
        {what: 'old rows that stay old', state: {stale: true, refreshing: false}},
    ])('stays outside the locked container, and reachable, with $what', async ({state}) => {
        mount(transactions(state));

        const container = await screen.findByTestId(`${ID}-list`);
        const bar = screen.getByTestId('perf5-bar');
        expect(container.contains(bar)).toBe(false);
        expect(bar.closest('[inert]'), 'no locked ancestor').toBeNull();
        expect(screen.getByTestId('perf5-bar-button').closest('[inert]')).toBeNull();
    });
});

describe('PortfolioTransactionsTab · the spinner', () => {
    it('loading with nothing to show: the spinner and no table, as before', async () => {
        mount(transactions({rows: 0, loading: true}));

        const root = await screen.findByTestId(ID);
        expect(tableStub()).toBeNull();
        expect(root.querySelector('svg.animate-spin'), 'the spinner').not.toBeNull();
        expect(notice()).toBeNull();
    });

    it('loading with rows on screen: the rows, no spinner', async () => {
        mount(transactions({rows: 2, loading: true}));

        await screen.findByTestId(ID);
        expect(tableStub()).toHaveAttribute('data-rows', '2');
        expect((await screen.findByTestId(ID)).querySelector('svg.animate-spin')).toBeNull();
    });

    it('not loading, no rows, not old: the empty table, no spinner', async () => {
        mount(transactions({rows: 0, loading: false}));

        const root = await screen.findByTestId(ID);
        expect(tableStub()).toHaveAttribute('data-rows', '0');
        expect(root.querySelector('svg.animate-spin')).toBeNull();
    });

    it('old rows are never covered by a spinner: stale with rows and loading false', async () => {
        mount(transactions({rows: 3, stale: true, refreshing: true, loading: false}));

        const root = await screen.findByTestId(ID);
        expect(tableStub()).toHaveAttribute('data-rows', '3');
        expect(root.querySelector('svg.animate-spin')).toBeNull();
    });
});

describe('PortfolioTransactionsTab · a read that failed with no rows to show', () => {
    it('says so with «Retry», in place of the table and of its empty-list message; the bar stays', async () => {
        const ctl = transactions({rows: 0, failed: true});
        const retry = vi.spyOn(ctl, 'retry').mockResolvedValue(undefined);
        mount(ctl);

        const said = await screen.findByTestId(`${ID}-load-failed`);
        const sentence = get(_)('dashboard.reportLoadFailed');
        expect(sentence, 'precondition: the catalogue holds the sentence').not.toBe('dashboard.reportLoadFailed');
        expect(said).toHaveTextContent(sentence);
        expect(screen.queryByTestId(`${ID}-list`)).toBeNull();
        expect(tableStub()).toBeNull();
        expect(notice()).toBeNull();
        expect(screen.getByTestId('perf5-bar')).toBeInTheDocument();

        await fireEvent.click(within(said).getByTestId(`${ID}-load-retry`));
        expect(retry).toHaveBeenCalledTimes(1);
    });
});
