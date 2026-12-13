/**
 * portfolioTransactionsCache — the rows of the Transactions tab of the Dashboard and of a broker's page, kept for the
 * session per broker/period key (PERF-5c; the ten minutes and the old entry, PERF-5a/5c).
 *
 * An entry is always handed back once it was kept, with `current` saying whether it can be shown as it is: `current` is
 * the stamp its request left with (`isCurrentStamp`: the mark of the transaction rows has not moved, and no more than
 * ten minutes passed since the request left). An old entry (the mark moved, or the ten minutes ran out) is handed back
 * with `current: false`: the tab draws it locked and reads again. Only a key never kept answers null.
 *
 * `keepPortfolioTransactions(key, list, stamp, order, session)` keeps ALWAYS, even an answer whose request left before
 * a signal (it is an old entry), except in two cases: its `session` is not the current one (it left under another
 * account), and an older `order` never replaces a newer one of the key. At most eight keys are kept, the oldest kept
 * first to go. Another account starts empty.
 *
 * How it is tested: the real module, freshness mark, portfolio bus and client session; nothing is a stand-in. Only
 * `Date` is faked, for the ten minutes.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ageTransactions, transactionsStamp} from '$lib/features/transactions/transactionsFreshness';
import type {AssetEvent, TXReadItem} from '$lib/features/transactions/types';
import {heldPortfolioTransactions, keepPortfolioTransactions, resetPortfolioTransactionsCacheForTests} from './portfolioTransactionsCache';

const tx = (id: number) => ({id}) as unknown as TXReadItem;
const EVENT = {id: 501, asset_id: 7, type: 'DIVIDEND', date: '2026-03-09', value: '3.00', currency: 'EUR', is_auto: false, notes: null} as AssetEvent;

/** A list whose rows say which answer it is. */
const list = (id: number) => ({main: [tx(id), tx(id + 1)], partners: [tx(id + 50)], eventTooltipMap: new Map([[EVENT.id, EVENT]])});
const KEY = '2026-01-01|2026-06-30|1,2';

const T0 = new Date('2026-12-09T10:00:00.000Z').getTime();
const MINUTE = 60_000;
const TEN_MINUTES = 10 * MINUTE;

/** What a kept key hands back. */
const current = (answer: ReturnType<typeof list>) => ({list: answer, current: true});
const old = (answer: ReturnType<typeof list>) => ({list: answer, current: false});

let order = 0;
/** Keeps `answer` under `key` as a request that left now, under this account, with the next order. */
const keepNow = (key: string, answer: ReturnType<typeof list>) => keepPortfolioTransactions(key, answer, transactionsStamp(), ++order, getClientSessionGeneration());

let session = 0;
const newSession = () => transitionClientSession(`perf5c-cache-${(session += 1)}`);

beforeAll(() => {
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    vi.useFakeTimers({toFake: ['Date']});
    vi.setSystemTime(T0);
    resetPortfolioTransactionsCacheForTests();
});

afterEach(() => {
    vi.useRealTimers();
});

describe('what is held', () => {
    it('nothing for a key never kept', () => {
        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it('the list kept under the key, whole, as current', () => {
        const answer = list(10);

        keepNow(KEY, answer);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(answer));
    });

    it('one list per key', () => {
        keepNow(KEY, list(10));
        keepNow('2026-01-01|2026-07-31|1,2', list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(10)));
        expect(heldPortfolioTransactions('2026-01-01|2026-07-31|1,2')).toEqual(current(list(20)));
        expect(heldPortfolioTransactions('2026-01-01|2026-06-30|1')).toBeNull();
    });

    it('a newer request of the key replaces the older one', () => {
        keepNow(KEY, list(10));
        keepNow(KEY, list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('an older request landing later does not replace a newer one', () => {
        const stamp = transactionsStamp();
        const generation = getClientSessionGeneration();
        keepPortfolioTransactions(KEY, list(20), stamp, 2, generation);

        keepPortfolioTransactions(KEY, list(10), stamp, 1, generation);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('the order of one key does not hold back another key', () => {
        const stamp = transactionsStamp();
        const generation = getClientSessionGeneration();
        keepPortfolioTransactions(KEY, list(20), stamp, 2, generation);

        keepPortfolioTransactions('other', list(10), stamp, 1, generation);

        expect(heldPortfolioTransactions('other')).toEqual(current(list(10)));
    });

    it('asking what is held moves nothing: the same answer twice', () => {
        keepNow(KEY, list(10));

        expect(heldPortfolioTransactions(KEY)).toEqual(heldPortfolioTransactions(KEY));
        expect(heldPortfolioTransactions(KEY)!.list).toBe(heldPortfolioTransactions(KEY)!.list);
    });
});

describe('an old entry is handed back, not dropped', () => {
    it.each([
        {what: 'ageTransactions', age: () => ageTransactions()},
        {what: '«Aggiorna» elsewhere', age: () => requestPortfolioRefresh()},
        {what: 'a price catch-up', age: () => notifyPricesCaughtUp()},
        {what: 'a saved transaction', age: () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')},
    ])('$what: the list is still there, and no longer current', ({age}) => {
        keepNow(KEY, list(10));

        age();

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
    });

    it.each([
        {what: 'the live quote', path: '/api/v1/assets/prices/current'},
        {what: 'a rate written', path: '/api/v1/fx/currencies/rate'},
    ])('$what leaves it current', ({path}) => {
        keepNow(KEY, list(10));

        notifyPortfolioMutation('POST', path);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(10)));
    });

    it('an answer whose request left before a signal is kept, as an old entry (it was not kept before)', () => {
        const stamp = transactionsStamp();
        requestPortfolioRefresh();

        keepPortfolioTransactions(KEY, list(10), stamp, ++order, getClientSessionGeneration());

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
    });

    it('a newer answer after the signal is current again', () => {
        keepNow(KEY, list(10));
        requestPortfolioRefresh();

        keepNow(KEY, list(20));

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('an answer of a newer order replaces the entry even when its own stamp is old', () => {
        keepNow(KEY, list(10));
        const stamp = transactionsStamp();
        ageTransactions();

        keepPortfolioTransactions(KEY, list(20), stamp, ++order, getClientSessionGeneration());

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(20)));
    });

    it('an older order with a younger stamp still does not replace a newer one', () => {
        const generation = getClientSessionGeneration();
        const oldStamp = transactionsStamp();
        ageTransactions();
        const youngStamp = transactionsStamp();
        keepPortfolioTransactions(KEY, list(20), oldStamp, 2, generation);

        keepPortfolioTransactions(KEY, list(10), youngStamp, 1, generation);

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(20)));
    });
});

describe('ten minutes from the request', () => {
    it('is current for ten minutes, exactly', () => {
        keepNow(KEY, list(10));

        vi.setSystemTime(T0 + TEN_MINUTES);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(10)));
    });

    it('is old ten minutes and a millisecond after, and the list is still there', () => {
        keepNow(KEY, list(10));

        vi.setSystemTime(T0 + TEN_MINUTES + 1);

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
    });

    it('each key has its own clock', () => {
        keepNow(KEY, list(10));
        vi.setSystemTime(T0 + 6 * MINUTE);
        keepNow('other', list(20));

        vi.setSystemTime(T0 + TEN_MINUTES + 1);

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
        expect(heldPortfolioTransactions('other')).toEqual(current(list(20)));
    });

    it('counts from the stamp it is kept with, not from when it is kept', () => {
        const stamp = transactionsStamp();
        vi.setSystemTime(T0 + 9 * MINUTE);
        keepPortfolioTransactions(KEY, list(10), stamp, ++order, getClientSessionGeneration());

        expect(heldPortfolioTransactions(KEY), 'nine minutes after it left').toEqual(current(list(10)));
        vi.setSystemTime(T0 + TEN_MINUTES + 1);
        expect(heldPortfolioTransactions(KEY), 'one minute after it was kept, ten and a millisecond after it left').toEqual(old(list(10)));
    });

    it('a request that left more than ten minutes before it is kept lands as an old entry', () => {
        const stamp = transactionsStamp();
        vi.setSystemTime(T0 + TEN_MINUTES + 10);

        keepPortfolioTransactions(KEY, list(10), stamp, ++order, getClientSessionGeneration());

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
    });

    it('a newer answer refreshes the stamp of the key', () => {
        keepNow(KEY, list(10));
        vi.setSystemTime(T0 + 8 * MINUTE);
        keepNow(KEY, list(20));

        vi.setSystemTime(T0 + 12 * MINUTE);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('a clock set back is not current', () => {
        keepNow(KEY, list(10));

        vi.setSystemTime(T0 - 1);

        expect(heldPortfolioTransactions(KEY)).toEqual(old(list(10)));
    });
});

describe('at most eight keys', () => {
    const keyOf = (index: number) => `key-${index}`;

    it('a ninth key sends the oldest kept away, and only it', () => {
        for (let index = 1; index <= 9; index += 1) keepNow(keyOf(index), list(index * 10));

        expect(heldPortfolioTransactions(keyOf(1))).toBeNull();
        for (let index = 2; index <= 9; index += 1) expect(heldPortfolioTransactions(keyOf(index)), keyOf(index)).toEqual(current(list(index * 10)));
    });

    it('eight keys stay all', () => {
        for (let index = 1; index <= 8; index += 1) keepNow(keyOf(index), list(index * 10));

        for (let index = 1; index <= 8; index += 1) expect(heldPortfolioTransactions(keyOf(index)), keyOf(index)).toEqual(current(list(index * 10)));
    });

    it('an old entry takes its place among the eight like any other', () => {
        keepNow(keyOf(1), list(10));
        ageTransactions();
        for (let index = 2; index <= 9; index += 1) keepNow(keyOf(index), list(index * 10));

        expect(heldPortfolioTransactions(keyOf(1)), 'the oldest kept goes first, old or not').toBeNull();
        expect(heldPortfolioTransactions(keyOf(2))).toEqual(current(list(20)));
    });

    it('an answer kept as old counts as kept now: it is not the first to go', () => {
        const stamp = transactionsStamp();
        ageTransactions();
        for (let index = 1; index <= 7; index += 1) keepNow(keyOf(index), list(index * 10));
        keepPortfolioTransactions('late-old', list(99), stamp, ++order, getClientSessionGeneration());

        keepNow(keyOf(8), list(80));

        expect(heldPortfolioTransactions(keyOf(1)), 'the first kept went').toBeNull();
        expect(heldPortfolioTransactions('late-old')).toEqual(old(list(99)));
    });
});

describe('another account', () => {
    it('starts empty, and keeps what it reads', () => {
        keepNow(KEY, list(10));

        newSession();

        expect(heldPortfolioTransactions(KEY)).toBeNull();
        keepNow(KEY, list(20));
        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('does not keep the answer of a request the previous account sent', () => {
        const stamp = transactionsStamp();
        const sentOrder = ++order;
        const sentSession = getClientSessionGeneration();
        newSession();

        keepPortfolioTransactions(KEY, list(10), stamp, sentOrder, sentSession);

        expect(heldPortfolioTransactions(KEY)).toBeNull();
    });

    it('keeps an answer whose session is the current one', () => {
        const stamp = transactionsStamp();
        newSession();

        keepPortfolioTransactions(KEY, list(10), stamp, ++order, getClientSessionGeneration());

        expect(heldPortfolioTransactions(KEY)).not.toBeNull();
    });

    it('does not replace what the new account holds with the late answer of the previous one', () => {
        const stamp = transactionsStamp();
        const sentOrder = ++order;
        const sentSession = getClientSessionGeneration();
        newSession();
        keepNow(KEY, list(20));

        keepPortfolioTransactions(KEY, list(10), stamp, sentOrder, sentSession);

        expect(heldPortfolioTransactions(KEY)).toEqual(current(list(20)));
    });

    it('that answer takes no place among the eight', () => {
        // Seven keys of the new account, then the late answer of the old one, then an eighth key.
        const stamp = transactionsStamp();
        const sentOrder = ++order;
        const sentSession = getClientSessionGeneration();
        newSession();
        for (let index = 1; index <= 7; index += 1) keepNow(`key-${index}`, list(index * 10));

        keepPortfolioTransactions('late', list(90), stamp, sentOrder, sentSession);
        keepNow('key-8', list(80));

        for (let index = 1; index <= 8; index += 1) expect(heldPortfolioTransactions(`key-${index}`), `key-${index}`).toEqual(current(list(index * 10)));
        expect(heldPortfolioTransactions('late')).toBeNull();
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
