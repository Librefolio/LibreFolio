/**
 * portfolioTransactionsCache — the rows of the Transactions tab of the Dashboard and of a broker's page, kept for the
 * session per broker/period key (PERF-5c).
 *
 * An entry is handed back only while it is current: the mark of the transaction rows (`transactionsMark()`) has not
 * moved since its request left. An older request never replaces a newer one of the same key; an answer whose request
 * left under another account is not kept. At most eight keys are kept, the oldest kept first to go. Another account
 * starts empty.
 *
 * How it is tested: the real module, freshness mark, portfolio bus and client session; nothing is a stand-in.
 */
import {beforeAll, beforeEach, describe, expect, it} from 'vitest';

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ageTransactions, transactionsMark} from '$lib/features/transactions/transactionsFreshness';
import type {AssetEvent, TXReadItem} from '$lib/features/transactions/types';
import {heldPortfolioTransactions, keepPortfolioTransactions, resetPortfolioTransactionsCacheForTests} from './portfolioTransactionsCache';

const tx = (id: number) => ({id}) as unknown as TXReadItem;
const EVENT = {id: 501, asset_id: 7, type: 'DIVIDEND', date: '2026-03-09', value: '3.00', currency: 'EUR', is_auto: false, notes: null} as AssetEvent;

/** A list whose rows say which answer it is. */
const list = (id: number) => ({main: [tx(id), tx(id + 1)], partners: [tx(id + 50)], eventTooltipMap: new Map([[EVENT.id, EVENT]])});
const KEY = '2026-01-01|2026-06-30|1,2';

let order = 0;
/** Keeps `answer` under `key` as a request that left now, with the next order. */
const keepNow = (key: string, answer: ReturnType<typeof list>) => keepPortfolioTransactions(key, answer, transactionsMark(), ++order);

let session = 0;
const newSession = () => transitionClientSession(`perf5c-cache-${(session += 1)}`);

beforeAll(() => {
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    resetPortfolioTransactionsCacheForTests();
});

describe('what is held', () => {
    it('nothing for a key never kept', () => {
        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it('the list kept under the key, whole', () => {
        const answer = list(10);

        keepNow(KEY, answer);

        expect(heldPortfolioTransactions(KEY)).toEqual(answer);
    });

    it('one list per key', () => {
        keepNow(KEY, list(10));
        keepNow('2026-01-01|2026-07-31|1,2', list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(list(10));
        expect(heldPortfolioTransactions('2026-01-01|2026-07-31|1,2')).toEqual(list(20));
        expect(heldPortfolioTransactions('2026-01-01|2026-06-30|1')).toBeNull();
    });

    it('a newer request of the key replaces the older one', () => {
        keepNow(KEY, list(10));
        keepNow(KEY, list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(list(20));
    });

    it('an older request landing later does not replace a newer one', () => {
        const mark = transactionsMark();
        keepPortfolioTransactions(KEY, list(20), mark, 2);

        keepPortfolioTransactions(KEY, list(10), mark, 1);

        expect(heldPortfolioTransactions(KEY)).toEqual(list(20));
    });

    it('the order of one key does not hold back another key', () => {
        const mark = transactionsMark();
        keepPortfolioTransactions(KEY, list(20), mark, 2);

        keepPortfolioTransactions('other', list(10), mark, 1);

        expect(heldPortfolioTransactions('other')).toEqual(list(10));
    });
});

describe('only while current', () => {
    it.each([
        {what: 'ageTransactions', age: () => ageTransactions()},
        {what: '«Aggiorna» elsewhere', age: () => requestPortfolioRefresh()},
        {what: 'a saved transaction', age: () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')},
    ])('$what: nothing is handed back', ({age}) => {
        keepNow(KEY, list(10));

        age();

        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it.each([
        {what: 'the live quote', path: '/api/v1/assets/prices/current'},
        {what: 'a rate written', path: '/api/v1/fx/currencies/rate'},
    ])('$what leaves it current', ({path}) => {
        keepNow(KEY, list(10));

        notifyPortfolioMutation('POST', path);

        expect(heldPortfolioTransactions(KEY)).toEqual(list(10));
    });

    it('an answer whose request left before a signal is kept old: nothing is handed back', () => {
        const sentMark = transactionsMark();
        requestPortfolioRefresh();

        keepPortfolioTransactions(KEY, list(10), sentMark, ++order);

        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it('a newer answer after the signal is current again', () => {
        keepNow(KEY, list(10));
        requestPortfolioRefresh();

        keepNow(KEY, list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(list(20));
    });
});

describe('at most eight keys', () => {
    const keyOf = (index: number) => `key-${index}`;

    it('a ninth key sends the oldest kept away, and only it', () => {
        for (let index = 1; index <= 9; index += 1) keepNow(keyOf(index), list(index * 10));

        expect(heldPortfolioTransactions(keyOf(1))).toBeNull();
        for (let index = 2; index <= 9; index += 1) expect(heldPortfolioTransactions(keyOf(index)), keyOf(index)).toEqual(list(index * 10));
    });

    it('eight keys stay all', () => {
        for (let index = 1; index <= 8; index += 1) keepNow(keyOf(index), list(index * 10));

        for (let index = 1; index <= 8; index += 1) expect(heldPortfolioTransactions(keyOf(index)), keyOf(index)).toEqual(list(index * 10));
    });
});

describe('another account', () => {
    it('starts empty, and keeps what it reads', () => {
        keepNow(KEY, list(10));

        newSession();

        expect(heldPortfolioTransactions(KEY)).toBeNull();
        keepNow(KEY, list(20));
        expect(heldPortfolioTransactions(KEY)).toEqual(list(20));
    });

    it('does not keep the answer of a request the previous account sent', () => {
        const sentMark = transactionsMark();
        const sentOrder = ++order;
        newSession();

        keepPortfolioTransactions(KEY, list(10), sentMark, sentOrder);

        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it('that answer takes no place among the eight', () => {
        // Seven keys of the new account, then the late answer of the old one, then an eighth key.
        const sentMark = transactionsMark();
        const sentOrder = ++order;
        newSession();
        for (let index = 1; index <= 7; index += 1) keepNow(`key-${index}`, list(index * 10));

        keepPortfolioTransactions('late', list(90), sentMark, sentOrder);
        keepNow('key-8', list(80));

        for (let index = 1; index <= 8; index += 1) expect(heldPortfolioTransactions(`key-${index}`), `key-${index}`).toEqual(list(index * 10));
    });
});

describe('the reset for tests', () => {
    it('empties every key', () => {
        keepNow(KEY, list(10));
        keepNow('other', list(20));

        resetPortfolioTransactionsCacheForTests();

        expect(heldPortfolioTransactions(KEY)).toBeNull();
        expect(heldPortfolioTransactions('other')).toBeNull();
    });
});
