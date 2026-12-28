// @vitest-environment jsdom
/**
 * The operations the Growth chart marks (CO-1): the reader of their rows.
 *
 * Asked by the chart while its toggle is on (never in Income), so what is pinned here is when a request leaves: one per
 * broker/period key, none while the shared cache of the Transactions tab holds current rows, none for a user who owns no
 * broker (F2) nor before the brokers are known (Y-16), none while «All» has no first day yet; again after a write; not again
 * by itself after a failure, only when pressed or at the next signal. The shared cache is read, never written: an entry of
 * its own needs the partner legs and the events, which this reader does not ask.
 *
 * Stand-in: the API client. The cache, the freshness mark, the portfolio bus and the client session are the real ones.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';

const mocks = vi.hoisted(() => ({query: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {query_transactions_api_v1_transactions_get: mocks.query}}));

import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {TRANSACTIONS_FRESH_MS, transactionsStamp} from '$lib/features/transactions/transactionsFreshness';
import type {TXReadItem} from '$lib/features/transactions/types';
import {heldPortfolioTransactions, keepPortfolioTransactions, resetPortfolioTransactionsCacheForTests} from './portfolioTransactionsCache';
import {portfolioTransactionsKey} from './portfolioTransactionsQuery';
import {PortfolioOperations, resetPortfolioOperationsForTests} from './portfolioOperations.svelte';

const tx = (id: number) => ({id, date: '2026-02-01', type: 'BUY'}) as unknown as TXReadItem;
const PERIOD = {historyStart: '2026-01-01', start: '2026-01-01', end: '2026-06-30', isMaxPending: false};
const KEY = portfolioTransactionsKey([1, 2], PERIOD);

const live: PortfolioOperations[] = [];
function make(overrides: Partial<{owned: number[]; brokerIds: number[] | undefined; period: typeof PERIOD; canAsk: boolean}> = {}) {
    const knobs = $state({owned: [1, 2], brokerIds: [1, 2] as number[] | undefined, period: PERIOD, canAsk: true, ...overrides});
    const ctl = new PortfolioOperations({canAsk: () => knobs.canAsk, ownedBrokerIds: () => knobs.owned, brokerIds: () => knobs.brokerIds, period: () => knobs.period});
    live.push(ctl);
    return {knobs, ctl};
}

/** Runs `request` from an effect, as the chart does: what it reads on the way wakes it again. */
function watched(ctl: PortfolioOperations): () => void {
    const stop = $effect.root(() => {
        $effect(() => void ctl.request());
    });
    flushSync();
    return stop;
}

const ids = (ctl: PortfolioOperations) => ctl.rows?.map((row) => row.id) ?? null;
const idle = (ctl: PortfolioOperations) => vi.waitFor(() => expect(ctl.loading).toBe(false));
const write = () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
/** How many times each broker was asked. */
const asked = (brokerId: number) => mocks.query.mock.calls.filter((call) => (call[0] as {queries: {broker_id?: number}}).queries.broker_id === brokerId).length;

/** An answer the test lets go by hand. */
function deferred() {
    let resolve!: (rows: TXReadItem[]) => void;
    let reject!: (error: Error) => void;
    const promise = new Promise<TXReadItem[]>((yes, no) => ([resolve, reject] = [yes, no]));
    return {promise, resolve, reject};
}

let session = 0;
beforeAll(() => {
    transitionClientSession('co1-operations');
});
beforeEach(() => {
    resetPortfolioTransactionsCacheForTests();
    resetPortfolioOperationsForTests();
    mocks.query.mockReset();
    mocks.query.mockImplementation(async ({queries}: {queries: {broker_id?: number}}) => (queries.broker_id === 2 ? [tx(20), tx(21)] : [tx(10), tx(21)]));
});
afterEach(() => {
    vi.useRealTimers();
    for (const ctl of live.splice(0)) ctl.dispose();
});

describe('PortfolioOperations — when a request leaves', () => {
    it('asks the tab’s own question: a broker at a time, the period, the rows once each', async () => {
        const {ctl} = make();
        ctl.request();
        expect(ctl.loading).toBe(true);
        await idle(ctl);
        expect(ids(ctl)?.sort()).toEqual([10, 20, 21]);
        expect(mocks.query.mock.calls.map((call) => (call[0] as {queries: unknown}).queries)).toEqual([
            {broker_id: 1, date_start: '2026-01-01', date_end: '2026-06-30'},
            {broker_id: 2, date_start: '2026-01-01', date_end: '2026-06-30'},
        ]);
    });

    it('asks once per key, however often the chart asks, and again when the period moves', async () => {
        const {ctl, knobs} = make();
        ctl.request();
        ctl.request();
        await idle(ctl);
        ctl.request();
        expect(asked(1)).toBe(1);
        knobs.period = {...PERIOD, end: '2026-07-31'};
        ctl.request();
        // The rows of another period are not this one's marks.
        expect(ctl.rows).toBeNull();
        await idle(ctl);
        expect(asked(1)).toBe(2);
    });

    it('through the page’s busy mark, a period that moves while the first answer is on its way is asked too', async () => {
        const first = deferred();
        mocks.query.mockImplementationOnce(() => first.promise).mockImplementationOnce(() => first.promise);
        const {ctl, knobs} = make();
        // As PortfolioView passes it, from the chart's effect, while the page is loading.
        const page = pageBusy.begin('page');
        const stop = $effect.root(() => {
            $effect(() => void pageBusy.join('operations', async () => ctl.request()));
        });
        flushSync();
        expect(asked(1)).toBe(1);
        knobs.period = {...PERIOD, end: '2026-07-31'};
        flushSync();
        expect(asked(1), 'the second period does not wait for the first').toBe(2);
        await idle(ctl);
        first.resolve([tx(99)]);
        await Promise.resolve();
        expect(ids(ctl)?.sort()).toEqual([10, 20, 21]);
        stop();
        pageBusy.end(page);
    });

    it('a current entry of the Transactions tab answers without a request, and nothing is written there', async () => {
        keepPortfolioTransactions(KEY, {main: [tx(7)], partners: [], eventTooltipMap: new Map()}, transactionsStamp(), 1, getClientSessionGeneration());
        const {ctl, knobs} = make();
        ctl.request();
        expect(ids(ctl)).toEqual([7]);
        expect(mocks.query).not.toHaveBeenCalled();

        knobs.period = {...PERIOD, end: '2026-07-31'};
        ctl.request();
        await idle(ctl);
        expect(heldPortfolioTransactions(portfolioTransactionsKey([1, 2], knobs.period)), 'the shared cache is only read').toBeNull();
    });

    it('rows it read itself answer the next visit of the page', async () => {
        const first = make().ctl;
        first.request();
        await idle(first);
        first.dispose();
        const {ctl} = make();
        ctl.request();
        expect(ids(ctl)?.sort()).toEqual([10, 20, 21]);
        expect(asked(1)).toBe(1);
    });

    it('rows older than ten minutes are shown while they are read again', async () => {
        vi.useFakeTimers({toFake: ['Date'], now: Date.UTC(2026, 5, 30)});
        const first = make().ctl;
        first.request();
        await idle(first);
        vi.setSystemTime(Date.now() + TRANSACTIONS_FRESH_MS + 1);
        const {ctl} = make();
        ctl.request();
        expect(ids(ctl)?.sort()).toEqual([10, 20, 21]);
        expect(ctl.loading).toBe(true);
        await idle(ctl);
        expect(asked(1)).toBe(2);
    });

    it('nobody who owns no broker asks (F2)', () => {
        const {ctl} = make({owned: [], brokerIds: undefined});
        ctl.request();
        expect(mocks.query).not.toHaveBeenCalled();
        expect(ctl.rows).toEqual([]);
        expect(ctl.loading).toBe(false);
    });

    it('waits for the brokers, then asks exactly once', async () => {
        const {ctl, knobs} = make({canAsk: false, owned: [], brokerIds: undefined});
        const stop = watched(ctl);
        expect(mocks.query).not.toHaveBeenCalled();
        Object.assign(knobs, {owned: [1], brokerIds: [1], canAsk: true});
        flushSync();
        await idle(ctl);
        flushSync();
        expect(mocks.query).toHaveBeenCalledTimes(1);
        stop();
    });

    it('waits for the first day of «All»: never a question without a start', async () => {
        const {ctl, knobs} = make({period: {...PERIOD, historyStart: 'min', isMaxPending: true}});
        const stop = watched(ctl);
        expect(mocks.query).not.toHaveBeenCalled();
        knobs.period = {historyStart: '2024-03-01', start: '2024-03-01', end: '2026-06-30', isMaxPending: false};
        flushSync();
        await idle(ctl);
        expect(asked(1)).toBe(1);
        expect((mocks.query.mock.calls[0][0] as {queries: {date_start: string}}).queries.date_start).toBe('2024-03-01');
        stop();
    });
});

describe('PortfolioOperations — writes, late answers, failures', () => {
    it('a write is read again by itself, the old rows staying meanwhile', async () => {
        const {ctl} = make();
        const stop = watched(ctl);
        await idle(ctl);
        mocks.query.mockImplementation(async () => [tx(99)]);
        write();
        flushSync();
        expect(ctl.loading).toBe(true);
        expect(ids(ctl)).toHaveLength(3);
        await idle(ctl);
        expect(ids(ctl)).toEqual([99]);
        expect(asked(1)).toBe(2);
        stop();
    });

    it('a signal that cannot touch a transaction asks nothing', async () => {
        const {ctl} = make();
        const stop = watched(ctl);
        await idle(ctl);
        notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate');
        flushSync();
        expect(asked(1)).toBe(1);
        stop();
    });

    it('drops an answer of the period before that lands late', async () => {
        const slow = deferred();
        mocks.query.mockImplementationOnce(() => slow.promise);
        const {ctl, knobs} = make({brokerIds: [1]});
        ctl.request();
        knobs.period = {...PERIOD, end: '2026-07-31'};
        ctl.request();
        await idle(ctl);
        slow.resolve([tx(500)]);
        await slow.promise;
        await Promise.resolve();
        expect(ids(ctl)).toEqual([10, 21]);
        expect(ctl.loading).toBe(false);
    });

    it('a write while the rows are on their way asks again, and the first answer is not drawn', async () => {
        const slow = deferred();
        mocks.query.mockImplementationOnce(() => slow.promise);
        const {ctl} = make({brokerIds: [1]});
        const stop = watched(ctl);
        write();
        flushSync();
        slow.resolve([tx(500)]);
        await idle(ctl);
        expect(ids(ctl)).toEqual([10, 21]);
        stop();
    });

    it('a failure is said, not retried by itself; pressing again asks, and so does the next signal', async () => {
        mocks.query.mockRejectedValue(new Error('down'));
        const {ctl} = make({brokerIds: [1]});
        const stop = watched(ctl);
        await idle(ctl);
        flushSync();
        expect(ctl.failed).toBe(true);
        expect(ctl.rows).toBeNull();
        ctl.request();
        expect(asked(1)).toBe(1);

        ctl.request(true);
        await idle(ctl);
        expect(asked(1)).toBe(2);
        expect(ctl.failed).toBe(true);

        mocks.query.mockImplementation(async () => [tx(10)]);
        requestPortfolioRefresh();
        flushSync();
        await idle(ctl);
        expect(ctl.failed).toBe(false);
        expect(ids(ctl)).toEqual([10]);
        stop();
    });

    it('a failed rereading keeps the rows on screen and says so', async () => {
        const {ctl} = make({brokerIds: [1]});
        const stop = watched(ctl);
        await idle(ctl);
        mocks.query.mockRejectedValue(new Error('down'));
        write();
        flushSync();
        await idle(ctl);
        expect(ctl.failed).toBe(true);
        expect(ids(ctl)).toEqual([10, 21]);
        stop();
    });

    it('another account starts empty, and an answer of the old one is dropped', async () => {
        const slow = deferred();
        mocks.query.mockImplementationOnce(() => slow.promise);
        const first = make({brokerIds: [1]}).ctl;
        first.request();
        transitionClientSession(`co1-other-${(session += 1)}`);
        slow.resolve([tx(500)]);
        await slow.promise;
        await Promise.resolve();
        expect(first.rows).toBeNull();
        const {ctl} = make({brokerIds: [1]});
        ctl.request();
        await idle(ctl);
        expect(ids(ctl)).toEqual([10, 21]);
    });

    it('after the page is gone nothing is drawn and no signal is heard', async () => {
        const slow = deferred();
        mocks.query.mockImplementationOnce(() => slow.promise);
        const {ctl} = make({brokerIds: [1]});
        ctl.request();
        ctl.dispose();
        slow.resolve([tx(500)]);
        await slow.promise;
        await Promise.resolve();
        expect(ctl.rows).toBeNull();
    });
});
