/**
 * transactionsFreshness — what ages the transaction rows a page keeps (PERF-5c), taken out of `transactionsListCache.ts`
 * with its behaviour unchanged.
 *
 * One counter, `transactionsMark()`, that a kept answer files when its request leaves: the answer is current while the
 * counter has not moved. It moves at every signal of the portfolio bus but two that cannot touch a transaction row (the
 * live quote, `POST /assets/prices/current`, and the writes under `/fx/`), at the page's «Aggiorna»
 * (`ageTransactions`), and when the account changes.
 *
 * The Transactions page's list keeps reading the same counter: what ages one cache ages the other.
 *
 * How it is tested: the real module, portfolio bus, client session and list cache. The only stand-in is the API client,
 * behind `zodiosApi`, for the list cache's read.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const boundary = vi.hoisted(() => ({query: vi.fn(), events: vi.fn()}));
vi.mock('$lib/api', () => ({
    zodiosApi: {query_transactions_api_v1_transactions_get: boundary.query, get_events_by_ids_api_v1_assets_events_get: boundary.events},
    axiosInstance: {},
    ApiError: class ApiError extends Error {},
}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {isPortfolioAffectingMutation, notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ageTransactions, transactionsMark} from './transactionsFreshness';
import {ageTransactionsList, heldTransactionsList, readTransactionsList} from './transactionsListCache';

const write = (method: string, path: string, data?: unknown) => ({method, path, data});

/** Writes that count for the portfolio views and may change a transaction row. */
const WRITES = [
    write('POST', '/api/v1/transactions/commit'),
    write('DELETE', '/api/v1/brokers'),
    write('PATCH', '/api/v1/assets'),
    write('POST', '/api/v1/assets/events'),
    write('POST', '/api/v1/assets/prices'),
    write('POST', '/api/v1/assets/prices/sync', {results: [{points_changed: 0, events_changed: 1}]}),
    write('DELETE', '/api/v1/assets/provider'),
];

/** Writes that count for the portfolio views and cannot touch a transaction row. */
const LEFT_OUT = [write('POST', '/api/v1/assets/prices/current'), write('POST', '/api/v1/fx/currencies/rate'), write('DELETE', '/api/v1/fx/currencies/rate'), write('POST', '/api/v1/fx/providers/routes'), write('POST', '/api/v1/fx/currencies/sync', {total_points_changed: 4})];

const signal = ({method, path, data}: {method: string; path: string; data?: unknown}) => {
    expect(isPortfolioAffectingMutation(method, path, data), `precondition: ${method} ${path} is on the bus`).toBe(true);
    notifyPortfolioMutation(method, path, data);
};

let session = 0;
const newSession = () => transitionClientSession(`perf5c-freshness-${(session += 1)}`);

beforeAll(() => {
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    boundary.query.mockReset().mockResolvedValue([]);
    boundary.events.mockReset().mockResolvedValue({items: []});
});

describe('the mark', () => {
    it('is a number, and reading it moves nothing', () => {
        const mark = transactionsMark();

        expect(typeof mark).toBe('number');
        expect(transactionsMark()).toBe(mark);
    });

    it('ageTransactions moves it', () => {
        const before = transactionsMark();

        ageTransactions();

        expect(transactionsMark()).not.toBe(before);
    });

    it.each(WRITES)('$method $path moves it', (mutation) => {
        const before = transactionsMark();

        signal(mutation);

        expect(transactionsMark()).not.toBe(before);
    });

    it.each([
        {what: '«Aggiorna» elsewhere', send: requestPortfolioRefresh},
        {what: 'a price catch-up', send: notifyPricesCaughtUp},
    ])('$what moves it', ({send}) => {
        const before = transactionsMark();

        send();

        expect(transactionsMark()).not.toBe(before);
    });

    it.each(LEFT_OUT)('$method $path leaves it where it is', (mutation) => {
        const before = transactionsMark();

        signal(mutation);

        expect(transactionsMark()).toBe(before);
    });

    it('a write that does not count for the portfolio leaves it where it is', () => {
        const before = transactionsMark();

        notifyPortfolioMutation('POST', '/api/v1/assets/prices/query');

        expect(transactionsMark()).toBe(before);
    });

    it('another account moves it', () => {
        const before = transactionsMark();

        newSession();

        expect(transactionsMark()).not.toBe(before);
    });
});

describe('the Transactions page list reads the same mark', () => {
    it('ageTransactions ages the list the page holds', async () => {
        await readTransactionsList();
        expect(heldTransactionsList()!.current, 'precondition: the list is current').toBe(true);

        ageTransactions();

        expect(heldTransactionsList()!.current).toBe(false);
    });

    it("the page's «Aggiorna» (ageTransactionsList) moves the mark", () => {
        const before = transactionsMark();

        ageTransactionsList();

        expect(transactionsMark()).not.toBe(before);
    });
});
