/**
 * transactionsListCache — what the Transactions page asks for its list, kept for the session (PERF-5, rule E1).
 *
 * The cache holds the rows, the partners that fell outside them and the linked asset events. It is current while no
 * signal of the portfolio bus has passed since the request left, the live quote and the writes under `/fx/` left out,
 * and while the page's «Aggiorna» has not aged it (`ageTransactionsList`). Only a complete answer is current, an older
 * answer landing late never replaces a newer one, a failed list read keeps what was held, and another account starts
 * empty.
 *
 * Ten minutes (PERF-5a/5c): the list is current only while its stamp is (`isCurrentStamp`: the mark has not moved and
 * the request left no more than `TRANSACTIONS_FRESH_MS` ago). The stamp is taken when the request leaves, not when the
 * answer lands, and the latest read refreshes it. Only `Date` is faked in those cases.
 *
 * The same file pins the two readers the cache needs: `fetchPartnerRows` and `fetchEventTooltipMap` say that a read
 * failed, while `loadPartnerRows` and `loadEventTooltipMap`, which the other tables use, keep answering empty.
 *
 * How it is tested: the real module, the real loaders, the real portfolio bus and client session. The only stand-in is
 * the API client, a fake server behind `zodiosApi`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';

const boundary = vi.hoisted(() => ({query: vi.fn(), events: vi.fn()}));
vi.mock('$lib/api', () => ({
    zodiosApi: {query_transactions_api_v1_transactions_get: boundary.query, get_events_by_ids_api_v1_assets_events_get: boundary.events},
    axiosInstance: {},
    ApiError: class ApiError extends Error {},
}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {isPortfolioAffectingMutation, notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {fetchEventTooltipMap, fetchPartnerRows, loadEventTooltipMap, loadPartnerRows} from './loadTransactionRows';
import {ageTransactionsList, heldTransactionsList, readTransactionsList} from './transactionsListCache';
import type {TXReadItem} from './types';

const row = (id: number, extra: Partial<TXReadItem> = {}): TXReadItem => ({id, broker_id: 41, asset_id: null, type: 'DEPOSIT', date: '2026-03-10', quantity: '0', cash: {code: 'EUR', amount: '25.00'}, asset_event_id: null, related_transaction_id: null, tags: [], description: null, ...extra});

/** The partner of `PAIRED`, not among the rows of the list. */
const OUTSIDE = row(109, {related_transaction_id: 103});
const PLAIN = row(101);
const PAIRED = row(103, {related_transaction_id: 109});
/** A row linked to an asset event. */
const LINKED = row(104, {asset_id: 7, asset_event_id: 501});

const EVENTS_ANSWER = {items: [{asset_id: 7, events: [{id: 501, type: 'DIVIDEND', date: '2026-03-09', value: {code: 'EUR', amount: '3.00'}, is_auto: false, notes: 'perf5-event-note'}]}]};
const EVENT = {id: 501, asset_id: 7, type: 'DIVIDEND', date: '2026-03-09', value: '3.00', currency: 'EUR', is_auto: false, notes: 'perf5-event-note'};

interface Gate {
    answer: () => void;
    fail: (error?: Error) => void;
    wait: Promise<void>;
}

function gate(): Gate {
    let answer!: () => void;
    let fail!: (error?: Error) => void;
    const wait = new Promise<void>((resolve, reject) => {
        answer = () => resolve();
        fail = (error = new Error('server-down')) => reject(error);
    });
    wait.catch(() => undefined);
    return {answer, fail, wait};
}

/** The fake server. A list answer holds the rows as they were when the request arrived. */
const server = {rows: [] as TXReadItem[], listGates: [] as Gate[], listDown: null as Error | null, partnersDown: null as Error | null, eventsDown: null as Error | null, partnerHidden: false};

async function query(options?: {queries?: {ids?: number[]}}): Promise<TXReadItem[]> {
    const ids = options?.queries?.ids;
    if (ids) {
        if (server.partnersDown) throw server.partnersDown;
        return structuredClone([...server.rows, ...(server.partnerHidden ? [] : [OUTSIDE])].filter((item) => ids.includes(item.id)));
    }
    const snapshot = structuredClone(server.rows);
    const held = server.listGates.shift();
    if (held) await held.wait;
    if (server.listDown) throw server.listDown;
    return snapshot;
}

/** Holds the next list request until the test answers or fails it. */
function holdList(): Gate {
    const held = gate();
    server.listGates.push(held);
    return held;
}

const listCalls = () => boundary.query.mock.calls.filter(([options]) => !(options as {queries?: {ids?: number[]}} | undefined)?.queries?.ids);
const partnerCalls = () => boundary.query.mock.calls.map(([options]) => (options as {queries?: {ids?: number[]}} | undefined)?.queries?.ids).filter(Boolean);
const eventCalls = () => boundary.events.mock.calls.map(([options]) => (options as {queries: {ids: number[]}}).queries.ids);

const idsOf = (rows: TXReadItem[]) => rows.map((item) => item.id);
const heldIds = () => idsOf(heldTransactionsList()!.list.main);

let session = 0;
const newSession = () => transitionClientSession(`perf5-cache-${(session += 1)}`);

let warn: MockInstance<typeof console.warn>;

beforeAll(() => {
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    newSession();
    Object.assign(server, {rows: [PLAIN, PAIRED, LINKED], listGates: [], listDown: null, partnersDown: null, eventsDown: null, partnerHidden: false});
    boundary.query.mockReset().mockImplementation(query);
    boundary.events.mockReset().mockImplementation(async () => {
        if (server.eventsDown) throw server.eventsDown;
        return structuredClone(EVENTS_ANSWER);
    });
    warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
});

afterEach(() => {
    warn.mockRestore();
});

describe('the readers beside the list', () => {
    it('asks the partners that are not among the rows, once each', async () => {
        const rows = [PLAIN, PAIRED, row(105, {related_transaction_id: 109}), row(106, {related_transaction_id: 101})];
        await expect(fetchPartnerRows(rows)).resolves.toEqual([OUTSIDE]);
        expect(partnerCalls()).toEqual([[109]]);
    });

    it('asks nothing when every partner is already there, and nothing for events when no row has one', async () => {
        await expect(fetchPartnerRows([PLAIN])).resolves.toEqual([]);
        await expect(fetchEventTooltipMap([PLAIN])).resolves.toEqual(new Map());
        expect(boundary.query).not.toHaveBeenCalled();
        expect(boundary.events).not.toHaveBeenCalled();
    });

    it('builds the map of the linked events', async () => {
        await expect(fetchEventTooltipMap([PLAIN, LINKED, row(107, {asset_id: 7, asset_event_id: 501})])).resolves.toEqual(new Map([[501, EVENT]]));
        expect(eventCalls()).toEqual([[501]]);
    });

    it('fetchPartnerRows says that its read failed', async () => {
        server.partnersDown = new Error('partners-down');
        await expect(fetchPartnerRows([PAIRED])).rejects.toBe(server.partnersDown);
    });

    it('fetchEventTooltipMap says that its read failed', async () => {
        server.eventsDown = new Error('events-down');
        await expect(fetchEventTooltipMap([LINKED])).rejects.toBe(server.eventsDown);
    });

    it('loadPartnerRows still answers empty, with a warning', async () => {
        server.partnersDown = new Error('partners-down');
        await expect(loadPartnerRows([PAIRED])).resolves.toEqual([]);
        expect(warn).toHaveBeenCalled();
    });

    it('loadEventTooltipMap still answers empty, with a warning', async () => {
        server.eventsDown = new Error('events-down');
        await expect(loadEventTooltipMap([LINKED])).resolves.toEqual(new Map());
        expect(warn).toHaveBeenCalled();
    });
});

describe('what the session holds', () => {
    it('holds nothing before the first read', () => {
        expect(heldTransactionsList()).toBeNull();
    });

    it('reads the whole list with its partners and events, and holds it as current', async () => {
        const list = await readTransactionsList();

        expect(listCalls(), 'one list request').toHaveLength(1);
        expect((listCalls()[0][0] as {queries?: object} | undefined)?.queries ?? {}, 'the list is asked without a filter').toEqual({});
        expect(partnerCalls()).toEqual([[109]]);
        expect(eventCalls()).toEqual([[501]]);
        expect(list).toEqual({main: [PLAIN, PAIRED, LINKED], partners: [OUTSIDE], eventTooltipMap: new Map([[501, EVENT]])});
        expect(heldTransactionsList()).toEqual({list, current: true});
    });

    it('a partner the account cannot see: the empty partner answer is complete, and held as current', async () => {
        server.partnerHidden = true;

        const list = await readTransactionsList();

        expect(partnerCalls(), 'precondition: the partner was asked').toEqual([[109]]);
        expect(list.partners).toEqual([]);
        expect(heldTransactionsList()).toEqual({list, current: true});
    });

    it('asks nothing to say what it holds', async () => {
        await readTransactionsList();
        boundary.query.mockClear();
        boundary.events.mockClear();

        heldTransactionsList();

        expect(boundary.query).not.toHaveBeenCalled();
        expect(boundary.events).not.toHaveBeenCalled();
    });
});

const write = (method: string, path: string, data?: unknown) => ({method, path, data});

/** Writes that count for the portfolio views and may change what the list shows. */
const WRITES = [
    write('POST', '/api/v1/transactions/commit'),
    write('DELETE', '/api/v1/brokers'),
    write('PATCH', '/api/v1/assets'),
    write('POST', '/api/v1/assets/events'),
    write('POST', '/api/v1/assets/prices'),
    write('POST', '/api/v1/assets/prices/sync', {results: [{points_changed: 0, events_changed: 1}]}),
    write('DELETE', '/api/v1/assets/provider'),
];

/** Writes that count for the portfolio views and cannot touch what the list keeps. */
const LEFT_OUT = [write('POST', '/api/v1/assets/prices/current'), write('POST', '/api/v1/fx/currencies/rate'), write('DELETE', '/api/v1/fx/currencies/rate'), write('POST', '/api/v1/fx/providers/routes'), write('POST', '/api/v1/fx/currencies/sync', {total_points_changed: 4})];

const signal = ({method, path, data}: {method: string; path: string; data?: unknown}) => {
    expect(isPortfolioAffectingMutation(method, path, data), `precondition: ${method} ${path} is on the bus`).toBe(true);
    notifyPortfolioMutation(method, path, data);
};

describe('when what is held stops being current', () => {
    it.each(WRITES)('$method $path marks it old and keeps it', async (mutation) => {
        const list = await readTransactionsList();

        signal(mutation);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it.each([
        {what: '«Aggiorna»', send: requestPortfolioRefresh},
        {what: 'a price catch-up', send: notifyPricesCaughtUp},
    ])('$what marks it old and keeps it', async ({send}) => {
        const list = await readTransactionsList();

        send();

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it.each(LEFT_OUT)('$method $path leaves it current', async (mutation) => {
        const list = await readTransactionsList();

        signal(mutation);

        expect(heldTransactionsList()).toEqual({list, current: true});
    });

    it('«Aggiorna» on the page ages it with no signal, and the next read makes it current', async () => {
        const list = await readTransactionsList();

        ageTransactionsList();

        expect(heldTransactionsList()).toEqual({list, current: false});
        const next = await readTransactionsList();
        expect(heldTransactionsList()).toEqual({list: next, current: true});
    });

    it('a read after the signal makes it current again', async () => {
        await readTransactionsList();
        signal(WRITES[0]);
        server.rows = [PLAIN];

        await readTransactionsList();

        expect(heldTransactionsList()!.current).toBe(true);
        expect(heldIds()).toEqual([101]);
    });

    it('a write that arrives while the list is in flight: the answer is held, born old', async () => {
        const held = holdList();
        const reading = readTransactionsList();

        signal(WRITES[0]);
        held.answer();
        await reading;

        expect(heldIds()).toEqual([101, 103, 104]);
        expect(heldTransactionsList()!.current).toBe(false);
    });

    it('a left-out write in flight does not age the answer', async () => {
        const held = holdList();
        const reading = readTransactionsList();

        signal(LEFT_OUT[0]);
        held.answer();
        await reading;

        expect(heldTransactionsList()!.current).toBe(true);
    });

    it('listens under the key «transactionsList»', async () => {
        vi.resetModules();
        const bus = await import('$lib/stores/portfolio/portfolioMutation');
        const cache = await import('./transactionsListCache');
        await cache.readTransactionsList();
        bus.requestPortfolioRefresh();
        expect(cache.heldTransactionsList()!.current, 'precondition: a signal ages the list').toBe(false);
        await cache.readTransactionsList();

        // Whoever takes the key replaces the cache's own listener.
        bus.registerPortfolioMutationListener('transactionsList', () => undefined);
        bus.requestPortfolioRefresh();

        expect(cache.heldTransactionsList()!.current).toBe(true);
    });
});

describe('two reads at once', () => {
    it('an older answer landing later does not replace the newer one; each caller gets its own', async () => {
        const first = holdList();
        const older = readTransactionsList();
        server.rows = [PLAIN];
        const second = holdList();
        const newer = readTransactionsList();

        second.answer();
        expect(idsOf((await newer).main)).toEqual([101]);
        first.answer();
        expect(idsOf((await older).main)).toEqual([101, 103, 104]);

        expect(heldIds()).toEqual([101]);
        expect(heldTransactionsList()!.current).toBe(true);
    });

    it('answers in order: the later one is held', async () => {
        const first = holdList();
        const older = readTransactionsList();
        server.rows = [PLAIN];
        const second = holdList();
        const newer = readTransactionsList();

        first.answer();
        await older;
        second.answer();
        await newer;

        expect(heldIds()).toEqual([101]);
    });
});

describe('failures', () => {
    it('a failed first read throws and holds nothing', async () => {
        server.listDown = new Error('list-down');

        await expect(readTransactionsList()).rejects.toBe(server.listDown);

        expect(heldTransactionsList()).toBeNull();
    });

    it('a failed read throws and keeps what was held, as current as it was', async () => {
        const list = await readTransactionsList();
        server.listDown = new Error('list-down');

        await expect(readTransactionsList()).rejects.toBe(server.listDown);
        expect(heldTransactionsList(), 'no signal passed: still current').toEqual({list, current: true});

        signal(WRITES[0]);
        await expect(readTransactionsList()).rejects.toBe(server.listDown);
        expect(heldTransactionsList(), 'old stays old').toEqual({list, current: false});
    });

    it.each([
        {what: 'partner', down: 'partnersDown' as const, partners: [] as TXReadItem[], events: new Map([[501, EVENT]])},
        {what: 'event', down: 'eventsDown' as const, partners: [OUTSIDE], events: new Map()},
    ])('a failed $what read: the list is answered and held, but never as current', async ({down, partners, events}) => {
        server[down] = new Error(`${down}`);

        const list = await readTransactionsList();

        expect(list).toEqual({main: [PLAIN, PAIRED, LINKED], partners, eventTooltipMap: events});
        expect(heldTransactionsList()).toEqual({list, current: false});
        expect(warn, 'the failure is not silent').toHaveBeenCalled();

        server[down] = null;
        const complete = await readTransactionsList();
        expect(heldTransactionsList()).toEqual({list: complete, current: true});
    });
});

describe('another account', () => {
    it('starts empty', async () => {
        await readTransactionsList();

        newSession();

        expect(heldTransactionsList()).toBeNull();
    });

    it('never receives the answer of a read the previous account sent', async () => {
        const held = holdList();
        const reading = readTransactionsList();

        newSession();
        held.answer();
        await reading;

        expect(heldTransactionsList()).toBeNull();
    });
});

describe('ten minutes from the request', () => {
    const T0 = new Date('2026-12-09T10:00:00.000Z').getTime();
    const MINUTE = 60_000;
    const TEN_MINUTES = 10 * MINUTE;

    beforeEach(() => {
        vi.useFakeTimers({toFake: ['Date']});
        vi.setSystemTime(T0);
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it('is current while nothing moved and the read is no more than ten minutes old: guard of what stays', async () => {
        const list = await readTransactionsList();

        vi.setSystemTime(T0 + TEN_MINUTES);

        expect(heldTransactionsList(), 'exactly ten minutes is current').toEqual({list, current: true});
    });

    it('is old ten minutes and a millisecond after the read, and keeps the list', async () => {
        const list = await readTransactionsList();

        vi.setSystemTime(T0 + TEN_MINUTES + 1);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it('stays old later, and asks nothing to say it', async () => {
        const list = await readTransactionsList();
        boundary.query.mockClear();
        boundary.events.mockClear();

        vi.setSystemTime(T0 + 3_600_000);

        expect(heldTransactionsList()).toEqual({list, current: false});
        expect(boundary.query).not.toHaveBeenCalled();
        expect(boundary.events).not.toHaveBeenCalled();
    });

    it('the stamp leaves with the request: a slow read landing nine minutes later is already near its limit', async () => {
        const held = holdList();
        const reading = readTransactionsList();
        vi.setSystemTime(T0 + 9 * MINUTE);
        held.answer();
        const list = await reading;

        expect(heldTransactionsList(), 'nine minutes after it left').toEqual({list, current: true});
        vi.setSystemTime(T0 + TEN_MINUTES);
        expect(heldTransactionsList()!.current, 'ten minutes after it left, one minute after it landed').toBe(true);
        vi.setSystemTime(T0 + TEN_MINUTES + 1);
        expect(heldTransactionsList(), 'counted from the departure, not from the landing').toEqual({list, current: false});
    });

    it('a read that lands already past its ten minutes is held, born old', async () => {
        const held = holdList();
        const reading = readTransactionsList();
        vi.setSystemTime(T0 + TEN_MINUTES + 5);
        held.answer();
        const list = await reading;

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it('a newer read refreshes the stamp', async () => {
        await readTransactionsList();
        vi.setSystemTime(T0 + 8 * MINUTE);
        const next = await readTransactionsList();

        vi.setSystemTime(T0 + 12 * MINUTE);

        expect(heldTransactionsList(), 'four minutes after the second read').toEqual({list: next, current: true});
        vi.setSystemTime(T0 + 8 * MINUTE + TEN_MINUTES + 1);
        expect(heldTransactionsList()!.current, 'and old ten minutes after it').toBe(false);
    });

    it('a read after the ten minutes makes it current again', async () => {
        await readTransactionsList();
        vi.setSystemTime(T0 + TEN_MINUTES + 1);
        expect(heldTransactionsList()!.current, 'precondition: it is old').toBe(false);

        const next = await readTransactionsList();

        expect(heldTransactionsList()).toEqual({list: next, current: true});
    });

    it('a failed read does not refresh the stamp: what was held stays old', async () => {
        const list = await readTransactionsList();
        vi.setSystemTime(T0 + TEN_MINUTES + 1);
        server.listDown = new Error('list-down');

        await expect(readTransactionsList()).rejects.toBe(server.listDown);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it('a signal makes it old within the ten minutes', async () => {
        const list = await readTransactionsList();
        vi.setSystemTime(T0 + MINUTE);

        signal(WRITES[0]);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it('a left-out write does not, and does not give the time back either', async () => {
        const list = await readTransactionsList();
        vi.setSystemTime(T0 + 5 * MINUTE);

        signal(LEFT_OUT[0]);
        expect(heldTransactionsList()).toEqual({list, current: true});

        vi.setSystemTime(T0 + TEN_MINUTES + 1);
        signal(LEFT_OUT[0]);
        expect(heldTransactionsList()!.current).toBe(false);
    });

    it('a clock set back makes it old: an age below zero is not current', async () => {
        const list = await readTransactionsList();

        vi.setSystemTime(T0 - 1);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });

    it('«Aggiorna» on the page ages it within the ten minutes, and the next read makes it current', async () => {
        const list = await readTransactionsList();
        vi.setSystemTime(T0 + MINUTE);

        ageTransactionsList();
        expect(heldTransactionsList()).toEqual({list, current: false});

        const next = await readTransactionsList();
        expect(heldTransactionsList()).toEqual({list: next, current: true});
    });

    it('an incomplete list is never current, young or not', async () => {
        server.partnersDown = new Error('partners-down');
        server.rows = [PLAIN, PAIRED];

        const list = await readTransactionsList();
        vi.setSystemTime(T0 + MINUTE);

        expect(heldTransactionsList()).toEqual({list, current: false});
    });
});
