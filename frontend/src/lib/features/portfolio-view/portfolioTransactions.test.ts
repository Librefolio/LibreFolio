/**
 * The Transactions tab's rows of the portfolio view (Y6-7, delivery 2; moved out of the Dashboard page, behaviour kept).
 *
 * What the old inline code did and a browser spec reaches only through a whole page: nothing is asked while the tab is not
 * the active one; the rows are asked once per broker/period key and again when the key moves (back on page 1); a broker
 * subset is asked one broker at a time and the answers merged by transaction id; no filter asks once without `broker_id`;
 * a pending "All" sends no start date; and a user who owns nothing gets no rows and no request (F2).
 *
 * PERF-5c: what a key answered is kept for the session (`portfolioTransactionsCache.ts`), so a return to the Dashboard
 * or to a broker's page draws the tab at once and asks nothing while nothing may have changed the rows
 * (`transactionsFreshness.ts`). The partners and the events are read with the loaders that say they failed: an answer
 * without them is drawn, and not kept.
 *
 * PERF-5a/5c, the ten minutes: a kept entry is current while its mark has not moved AND its request left no more than ten
 * minutes ago. An old entry (the mark moved, or the ten minutes ran out) is not asked again behind a spinner: its rows are
 * drawn at once and locked (`stale`), read again in background (`refreshing`, tracked by `pageBusy`, `loading` never
 * raised), and the new rows arrive in one go with the whole answer. `onLoaded` is told only about rows that are current:
 * old ones reach neither the writer's table nor `txStore`. A failed read in background keeps the old rows locked and calls
 * `onReloadFailed` once. Only `Date` is faked, so promises, `pageBusy` and the bus run as they do.
 *
 * Stand-ins: the API client, the two loaders beside the list, and `pageBusy.track` where a list read fails. The cache,
 * the freshness mark, the portfolio bus and the client session are the real ones.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({query: vi.fn(), partners: vi.fn(), tooltips: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {query_transactions_api_v1_transactions_get: mocks.query}}));
vi.mock('$lib/features/transactions/loadTransactionRows', () => ({fetchPartnerRows: mocks.partners, fetchEventTooltipMap: mocks.tooltips}));

import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {isPortfolioAffectingMutation, notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ageTransactions} from '$lib/features/transactions/transactionsFreshness';
import {PortfolioTransactions, type PortfolioTransactionsInputs} from './portfolioTransactions.svelte';
import {resetPortfolioTransactionsCacheForTests} from './portfolioTransactionsCache';
import type {AssetEvent, TXReadItem} from '$lib/features/transactions/types';

const tx = (id: number) => ({id}) as unknown as TXReadItem;

interface Knobs {
    owned: number[];
    brokerIds: number[] | undefined;
    period: {historyStart: string; start: string; end: string; isMaxPending: boolean};
}

function make(overrides: Partial<Knobs> = {}, extra: Partial<PortfolioTransactionsInputs> = {}) {
    const knobs: Knobs = {owned: [1, 2], brokerIds: [1, 2], period: {historyStart: '2026-01-01', start: '2026-01-01', end: '2026-06-30', isMaxPending: false}, ...overrides};
    const inputs: PortfolioTransactionsInputs = {ownedBrokerIds: () => knobs.owned, brokerIds: () => knobs.brokerIds, period: () => knobs.period, ...extra};
    return {knobs, ctl: new PortfolioTransactions(inputs)};
}

const loaded = (ctl: PortfolioTransactions) => vi.waitFor(() => expect(ctl.loading).toBe(false));
const askedQueries = () => mocks.query.mock.calls.map((call) => (call[0] as {queries: Record<string, unknown>}).queries);

let session = 0;
const newSession = () => transitionClientSession(`perf5c-tab-${(session += 1)}`);

beforeAll(() => {
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    resetPortfolioTransactionsCacheForTests();
    mocks.query.mockReset();
    mocks.partners.mockReset().mockResolvedValue([]);
    mocks.tooltips.mockReset().mockResolvedValue(new Map());
    mocks.query.mockImplementation(async ({queries}: {queries: {broker_id?: number}}) => (queries.broker_id === 2 ? [tx(20), tx(21)] : [tx(10), tx(21)]));
});

describe('PortfolioTransactions', () => {
    it('asks nothing while the tab is not the active one', async () => {
        const {ctl} = make();
        ctl.sync(false);
        expect(mocks.query).not.toHaveBeenCalled();
        expect(ctl.mainRows).toEqual([]);
    });

    it('loads once per key: a second sync with nothing moved asks nothing', async () => {
        const {ctl} = make();
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBeGreaterThan(0));
        await loaded(ctl);
        const asked = mocks.query.mock.calls.length;
        ctl.sync(true);
        ctl.sync(false);
        ctl.sync(true);
        expect(mocks.query.mock.calls.length).toBe(asked);
    });

    it('asks again, from page 1, when the period moves', async () => {
        const {ctl, knobs} = make();
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBeGreaterThan(0));
        await loaded(ctl);
        ctl.currentPage = 3;
        const asked = mocks.query.mock.calls.length;
        knobs.period = {...knobs.period, end: '2026-07-31'};
        ctl.sync(true);
        expect(ctl.currentPage).toBe(1);
        await vi.waitFor(() => expect(mocks.query.mock.calls.length).toBeGreaterThan(asked));
    });

    it('asks a broker subset one broker at a time and merges the answers by transaction id', async () => {
        const {ctl} = make({brokerIds: [1, 2]});
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBe(3));
        await loaded(ctl);
        expect(
            askedQueries()
                .map((queries) => queries.broker_id)
                .sort(),
        ).toEqual([1, 2]);
        expect(ctl.mainRows.map((row) => row.id).sort((a, b) => a - b)).toEqual([10, 20, 21]);
    });

    it('asks once, without a broker, when no filter is set', async () => {
        const {ctl} = make({brokerIds: undefined});
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBeGreaterThan(0));
        expect(askedQueries()).toEqual([{date_start: '2026-01-01', date_end: '2026-06-30'}]);
    });

    it('sends no start date while "All" is pending', async () => {
        const {ctl} = make({brokerIds: undefined, period: {historyStart: 'min', start: '2000-01-01', end: '2026-06-30', isMaxPending: true}});
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalled());
        expect(askedQueries()).toEqual([{date_end: '2026-06-30'}]);
    });

    it('shows nothing, and asks nothing, for a user who owns no broker', async () => {
        const {ctl} = make({owned: [], brokerIds: undefined});
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.loading).toBe(false));
        expect(mocks.query).not.toHaveBeenCalled();
        expect(ctl.mainRows).toEqual([]);
        expect(ctl.partnerRows).toEqual([]);
    });
});

describe('PortfolioTransactions · a broker page (delivery 3)', () => {
    const pageInputs = {busyKey: 'broker-transactions'};

    it('asks the broker alone, for the period on screen, as the Dashboard does', async () => {
        const {ctl} = make({owned: [7], brokerIds: [7]}, pageInputs);
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBeGreaterThan(0));
        await loaded(ctl);
        expect(askedQueries()).toEqual([{broker_id: 7, date_start: '2026-01-01', date_end: '2026-06-30'}]);
    });

    it('tells the page what it loaded, once the partners and the tooltips are in', async () => {
        const onLoaded = vi.fn();
        mocks.partners.mockResolvedValue([tx(99)]);
        const {ctl} = make({owned: [7], brokerIds: [7]}, {...pageInputs, onLoaded});
        ctl.sync(true);
        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        const [main, partners] = onLoaded.mock.calls[0];
        expect((main as TXReadItem[]).map((row) => row.id).sort((a, b) => a - b)).toEqual([10, 21]);
        expect((partners as TXReadItem[]).map((row) => row.id)).toEqual([99]);
    });

    it('asks again on request, only when the tab was opened before (Refresh and the bulk workspace)', async () => {
        const {ctl} = make({owned: [7], brokerIds: [7]}, pageInputs);
        await ctl.reload();
        expect(mocks.query).not.toHaveBeenCalled();
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.mainRows.length).toBeGreaterThan(0));
        await loaded(ctl);
        const asked = mocks.query.mock.calls.length;
        await ctl.reload();
        expect(mocks.query.mock.calls.length).toBe(asked + 1);
    });

    it("is tracked under the page's own busy key", async () => {
        const track = vi.spyOn(pageBusy, 'track');
        const {ctl} = make({owned: [7], brokerIds: [7]}, pageInputs);
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalled());
        expect(track.mock.calls.map((call) => call[0])).toContain('broker-transactions');
        track.mockRestore();
    });
});

// ---------------------------------------------------------------------------
// PERF-5c — the session cache per key
// ---------------------------------------------------------------------------

interface Gate {
    answer: () => void;
    fail: () => void;
    wait: Promise<void>;
}

/** The fake server: rows of the second half of the year carry +1000, and `version` what was written since. */
const server = {gates: [] as Gate[], down: false, version: 0};
const openGates: Gate[] = [];

function holdNext(): Gate {
    let answer!: () => void;
    let fail!: () => void;
    const wait = new Promise<void>((resolve, reject) => {
        answer = () => resolve();
        fail = () => reject(new Error('server-down'));
    });
    wait.catch(() => undefined);
    const gate = {answer, fail, wait};
    server.gates.push(gate);
    openGates.push(gate);
    return gate;
}

const H1 = {historyStart: '2026-01-01', start: '2026-01-01', end: '2026-06-30', isMaxPending: false};
const H2 = {...H1, end: '2026-07-31'};
const EVENT = {id: 501, asset_id: 7, type: 'DIVIDEND', date: '2026-03-09', value: '3.00', currency: 'EUR', is_auto: false, notes: null} as AssetEvent;

/** The rows the fake server answers for a period, at its current version. */
const rowsFor = (end: string) => [10, 21].map((id) => id + (end === H2.end ? 1000 : 0) + server.version * 100);
const ids = (rows: TXReadItem[]) => rows.map((row) => row.id).sort((a, b) => a - b);

/** A broker's page on broker 7: one request per load. */
function tab(period = H1, extra: Partial<PortfolioTransactionsInputs> & {owned?: number[]} = {}) {
    const onLoaded = vi.fn();
    const {owned = [7], ...inputs} = extra;
    const made = make({owned, brokerIds: [7], period}, {busyKey: 'broker-transactions', onLoaded, ...inputs});
    return {...made, onLoaded};
}

/** Opens a tab on the period and waits until its answer is in. */
async function opened(period = H1) {
    const made = tab(period);
    made.ctl.sync(true);
    await vi.waitFor(() => expect(made.onLoaded).toHaveBeenCalledTimes(1));
    await loaded(made.ctl);
    return made;
}

const flush = async () => {
    for (let turn = 0; turn < 6; turn += 1) await new Promise((resolve) => setTimeout(resolve, 0));
};

function forgetCalls() {
    mocks.query.mockClear();
    mocks.partners.mockClear();
    mocks.tooltips.mockClear();
}

function expectNothingAsked() {
    expect(mocks.query, 'no list request').not.toHaveBeenCalled();
    expect(mocks.partners, 'no partner request').not.toHaveBeenCalled();
    expect(mocks.tooltips, 'no event request').not.toHaveBeenCalled();
}

/** A load whose list read fails throws out of `pageBusy.track`: the stand-in takes it, as the void caller cannot. */
function swallowFailedLoads() {
    return vi.spyOn(pageBusy, 'track').mockImplementation(async (_label, work) => {
        try {
            return await work();
        } catch {
            return undefined as never;
        }
    });
}

describe('PortfolioTransactions · the rows kept for the session (PERF-5c)', () => {
    beforeEach(() => {
        Object.assign(server, {gates: [], down: false, version: 0});
        mocks.query.mockImplementation(async ({queries}: {queries: {date_end?: string}}) => {
            const rows = rowsFor(queries.date_end ?? '');
            const gate = server.gates.shift();
            if (gate) await gate.wait;
            if (server.down) throw new Error('list-down');
            return rows.map(tx);
        });
        mocks.partners.mockResolvedValue([tx(99)]);
        mocks.tooltips.mockResolvedValue(new Map([[EVENT.id, EVENT]]));
    });

    afterEach(async () => {
        for (const gate of openGates.splice(0)) gate.answer();
        await flush();
        vi.restoreAllMocks();
    });

    it('a return to the page draws the kept rows at once, asking nothing', async () => {
        await opened();
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        // At once: no await between the sync and these reads.
        expect(ids(ctl.mainRows)).toEqual([10, 21]);
        expect(ids(ctl.partnerRows)).toEqual([99]);
        expect(ctl.eventTooltipMap.get(EVENT.id)).toEqual(EVENT);
        expect(ctl.loading).toBe(false);
        expect(ctl.currentPage).toBe(1);
        expect(onLoaded).toHaveBeenCalledTimes(1);
        expect(ids(onLoaded.mock.calls[0][0])).toEqual([10, 21]);
        expect(ids(onLoaded.mock.calls[0][1])).toEqual([99]);
        await flush();
        expectNothingAsked();
    });

    it('the same tab, back on a key it answered, draws it at once from page 1', async () => {
        const {ctl, knobs, onLoaded} = await opened();
        knobs.period = H2;
        ctl.sync(true);
        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(2));
        await loaded(ctl);
        ctl.currentPage = 3;
        forgetCalls();

        knobs.period = H1;
        ctl.sync(true);

        expect(ids(ctl.mainRows)).toEqual([10, 21]);
        expect(ctl.currentPage).toBe(1);
        expect(ctl.loading).toBe(false);
        expect(onLoaded).toHaveBeenCalledTimes(3);
        await flush();
        expectNothingAsked();
    });

    it.each([
        {what: '«Aggiorna» elsewhere', age: () => requestPortfolioRefresh()},
        {
            what: 'a saved transaction',
            age: () => {
                expect(isPortfolioAffectingMutation('POST', '/api/v1/transactions/commit'), 'precondition: the save is on the bus').toBe(true);
                notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
            },
        },
    ])('after $what, a return asks again and shows the new rows', async ({age}) => {
        await opened();
        age();
        server.version = 1;
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(mocks.query).toHaveBeenCalledTimes(1);
        expect(ids(ctl.mainRows)).toEqual([110, 121]);
    });

    it.each([
        {what: 'the live quote', path: '/api/v1/assets/prices/current'},
        {what: 'a rate written', path: '/api/v1/fx/currencies/rate'},
    ])('$what does not age the kept rows', async ({path}) => {
        await opened();
        expect(isPortfolioAffectingMutation('POST', path), 'precondition: it is on the bus').toBe(true);
        notifyPortfolioMutation('POST', path);
        forgetCalls();
        const {ctl} = tab();

        ctl.sync(true);

        expect(ids(ctl.mainRows)).toEqual([10, 21]);
        await flush();
        expectNothingAsked();
    });

    it.each([
        {what: 'partner', fail: () => mocks.partners.mockRejectedValueOnce(new Error('partners-down')), check: (ctl: PortfolioTransactions) => expect(ctl.partnerRows).toEqual([])},
        {what: 'event', fail: () => mocks.tooltips.mockRejectedValueOnce(new Error('events-down')), check: (ctl: PortfolioTransactions) => expect(ctl.eventTooltipMap.size).toBe(0)},
    ])('a failed $what read: the rows are drawn, and the next visit asks again', async ({fail, check}) => {
        fail();
        const first = tab();
        first.ctl.sync(true);
        await vi.waitFor(() => expect(ids(first.ctl.mainRows)).toEqual([10, 21]));
        await loaded(first.ctl);
        await flush();
        check(first.ctl);
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(mocks.query).toHaveBeenCalledTimes(1);
        expect(ids(ctl.partnerRows)).toEqual([99]);
        expect(ctl.eventTooltipMap.get(EVENT.id)).toEqual(EVENT);
    });

    it('a failed list read keeps nothing: the next visit asks again', async () => {
        await opened();
        requestPortfolioRefresh();
        swallowFailedLoads();
        server.down = true;
        const failing = tab();
        failing.ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(2));
        await loaded(failing.ctl);
        await flush();
        server.down = false;
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(mocks.query).toHaveBeenCalledTimes(1);
    });

    it('reload() asks even when the kept rows are current, and keeps its answer', async () => {
        await opened();
        const {ctl} = tab();
        ctl.sync(true);
        forgetCalls();
        server.version = 1;

        await ctl.reload();

        expect(mocks.query).toHaveBeenCalledTimes(1);
        expect(ids(ctl.mainRows)).toEqual([110, 121]);
        forgetCalls();
        const again = tab();
        again.ctl.sync(true);
        expect(ids(again.ctl.mainRows)).toEqual([110, 121]);
        await flush();
        expectNothingAsked();
    });

    it('an answer for a key the tab left lands in the cache, not on screen', async () => {
        await opened(H2);
        const {ctl, knobs, onLoaded} = tab(H1);
        const late = holdNext();
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(2));
        expect(ctl.loading).toBe(true);

        knobs.period = H2;
        ctl.sync(true);
        expect(ids(ctl.mainRows)).toEqual([1010, 1021]);
        expect(ctl.loading).toBe(false);
        expect(onLoaded).toHaveBeenCalledTimes(1);

        late.answer();
        await vi.waitFor(() => expect(mocks.tooltips).toHaveBeenCalledTimes(2));
        await flush();

        expect(ids(ctl.mainRows), 'the rows of the key on screen stay').toEqual([1010, 1021]);
        expect(onLoaded, 'nothing is told about the key left').toHaveBeenCalledTimes(1);
        expect(ctl.loading).toBe(false);
        forgetCalls();
        const back = tab(H1);
        back.ctl.sync(true);
        expect(ids(back.ctl.mainRows), 'the late answer was kept under its own key').toEqual([10, 21]);
        await flush();
        expectNothingAsked();
    });

    it('an older answer landing while the newer request runs leaves the tab loading, and its rows alone', async () => {
        const {ctl, knobs, onLoaded} = tab(H1);
        const older = holdNext();
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(1));
        const newer = holdNext();
        knobs.period = H2;
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(2));

        older.answer();
        await vi.waitFor(() => expect(mocks.tooltips).toHaveBeenCalledTimes(1));
        await flush();

        expect(ctl.loading, 'the newer request is still on the way').toBe(true);
        expect(ctl.mainRows).toEqual([]);
        expect(onLoaded).not.toHaveBeenCalled();
        newer.answer();
        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        await loaded(ctl);
        expect(ids(ctl.mainRows)).toEqual([1010, 1021]);
    });

    it('a write while the request is on the way: the answer is drawn, and the next visit asks again', async () => {
        const first = tab();
        const late = holdNext();
        first.ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(1));

        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        late.answer();
        await vi.waitFor(() => expect(first.onLoaded).toHaveBeenCalledTimes(1));
        await loaded(first.ctl);
        expect(ids(first.ctl.mainRows)).toEqual([10, 21]);
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(mocks.query).toHaveBeenCalledTimes(1);
    });

    it('after dispose(), an answer that lands touches nothing', async () => {
        const {ctl, onLoaded} = tab();
        const late = holdNext();
        ctl.sync(true);
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(1));

        ctl.dispose();
        late.answer();
        await flush();

        expect(ctl.mainRows).toEqual([]);
        expect(ctl.partnerRows).toEqual([]);
        expect(onLoaded).not.toHaveBeenCalled();
    });

    it('a user who owns no broker gets no rows, even with rows kept under the key', async () => {
        await opened();
        forgetCalls();
        const {ctl} = tab(H1, {owned: []});

        ctl.sync(true);
        await flush();

        expect(mocks.query).not.toHaveBeenCalled();
        expect(ctl.mainRows).toEqual([]);
        expect(ctl.partnerRows).toEqual([]);
    });

    it('a pending «All» is a key of its own: the true start date asks again', async () => {
        const pending = {historyStart: 'min', start: '2000-01-01', end: H1.end, isMaxPending: true};
        await opened(pending);
        forgetCalls();
        const {ctl, onLoaded} = tab({historyStart: '2019-04-02', start: '2019-04-02', end: H1.end, isMaxPending: false});

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(askedQueries()).toEqual([{broker_id: 7, date_start: '2019-04-02', date_end: H1.end}]);
        forgetCalls();
        const again = tab(pending);
        again.ctl.sync(true);
        expect(ids(again.ctl.mainRows)).toEqual([10, 21]);
        await flush();
        expectNothingAsked();
    });

    it('another account asks again', async () => {
        await opened();
        newSession();
        forgetCalls();
        const {ctl, onLoaded} = tab();

        ctl.sync(true);

        await vi.waitFor(() => expect(onLoaded).toHaveBeenCalledTimes(1));
        expect(mocks.query).toHaveBeenCalledTimes(1);
    });
});

// ---------------------------------------------------------------------------
// PERF-5a/5c — the ten minutes, the old rows shown locked, the read in background
// ---------------------------------------------------------------------------

/** The fields the tab adds (`stale`, `refreshing`) and the input `onReloadFailed`: read through this view. */
type WithOldRows = PortfolioTransactions & {stale: boolean; refreshing: boolean};
const old = (ctl: PortfolioTransactions) => ctl as WithOldRows;

describe('PortfolioTransactions · old rows, shown locked and read again in background', () => {
    const T0 = new Date('2026-12-09T10:00:00.000Z').getTime();
    const MINUTE = 60_000;
    const TEN_MINUTES = 10 * MINUTE;
    /** Just past the ten minutes. */
    const PAST = T0 + TEN_MINUTES + 1;

    beforeEach(() => {
        vi.useFakeTimers({toFake: ['Date']});
        vi.setSystemTime(T0);
        Object.assign(server, {gates: [], down: false, version: 0});
        mocks.query.mockImplementation(async ({queries}: {queries: {date_end?: string}}) => {
            const rows = rowsFor(queries.date_end ?? '');
            const gate = server.gates.shift();
            if (gate) await gate.wait;
            if (server.down) throw new Error('list-down');
            return rows.map(tx);
        });
        mocks.partners.mockResolvedValue([tx(99)]);
        mocks.tooltips.mockResolvedValue(new Map([[EVENT.id, EVENT]]));
    });

    afterEach(async () => {
        for (const gate of openGates.splice(0)) gate.answer();
        await flush();
        vi.restoreAllMocks();
        vi.useRealTimers();
    });

    /** `vi.waitFor` advances a fake clock by its interval: here the clock is the subject, so the cases poll on their own. */
    async function until(check: () => void): Promise<void> {
        let last: unknown;
        for (let turn = 0; turn < 400; turn += 1) {
            try {
                check();
                return;
            } catch (error) {
                last = error;
            }
            await new Promise((resolve) => setTimeout(resolve, 0));
        }
        throw last;
    }

    type Made = ReturnType<typeof tab> & {onReloadFailed: ReturnType<typeof vi.fn>};
    function oldTab(period = H1, extra: Partial<PortfolioTransactionsInputs> & {owned?: number[]} = {}): Made {
        const onReloadFailed = vi.fn();
        return {...tab(period, {...extra, onReloadFailed} as Partial<PortfolioTransactionsInputs>), onReloadFailed};
    }

    /** A first visit that answers at `T0` (the clock does not move while it runs), then leaves. */
    async function visited(period = H1) {
        const made = oldTab(period);
        made.ctl.sync(true);
        await until(() => expect(made.onLoaded).toHaveBeenCalledTimes(1));
        await until(() => expect(made.ctl.loading).toBe(false));
        return made;
    }

    const snapshot = (ctl: PortfolioTransactions) => ({rows: ids(ctl.mainRows), partners: ids(ctl.partnerRows), loading: ctl.loading, stale: old(ctl).stale, refreshing: old(ctl).refreshing});

    /** The tab came back after the ten minutes, and its read in background is held. */
    async function returnedAfterTen(extra: Partial<PortfolioTransactionsInputs> & {owned?: number[]} = {}) {
        await visited();
        vi.setSystemTime(PAST);
        forgetCalls();
        const held = holdNext();
        const made = oldTab(H1, extra);
        made.ctl.sync(true);
        return {...made, held};
    }

    describe('a return within ten minutes', () => {
        it('draws the rows as they are: current, not locked, nothing asked', async () => {
            await visited();
            vi.setSystemTime(T0 + TEN_MINUTES);
            forgetCalls();
            const {ctl, onLoaded} = oldTab();

            ctl.sync(true);

            expect(ids(ctl.mainRows)).toEqual([10, 21]);
            expect(ids(ctl.partnerRows)).toEqual([99]);
            expect(ctl.loading).toBe(false);
            expect(old(ctl).stale, 'exactly ten minutes is current').toBe(false);
            expect(old(ctl).refreshing).toBe(false);
            expect(onLoaded).toHaveBeenCalledTimes(1);
            await flush();
            expectNothingAsked();
        });

        it('a signal that cannot touch a row leaves it current (the live quote, a rate)', async () => {
            await visited();
            notifyPortfolioMutation('POST', '/api/v1/assets/prices/current');
            notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate');
            forgetCalls();
            const {ctl} = oldTab();

            ctl.sync(true);

            expect(old(ctl).stale).toBe(false);
            expect(old(ctl).refreshing).toBe(false);
            await flush();
            expectNothingAsked();
        });
    });

    describe('a return after the ten minutes', () => {
        it('draws the held rows at once, locked, with a read on the way; nothing is told to onLoaded', async () => {
            const {ctl, onLoaded} = await returnedAfterTen();

            // At once: no await between the sync and these reads.
            expect(ids(ctl.mainRows)).toEqual([10, 21]);
            expect(ids(ctl.partnerRows)).toEqual([99]);
            expect(ctl.eventTooltipMap.get(EVENT.id)).toEqual(EVENT);
            expect(ctl.loading, 'rows to show: no spinner').toBe(false);
            expect(old(ctl).stale).toBe(true);
            expect(old(ctl).refreshing).toBe(true);
            expect(ctl.currentPage).toBe(1);
            expect(onLoaded, 'old rows reach neither the writer table nor txStore').not.toHaveBeenCalled();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
            expect(askedQueries()).toEqual([{broker_id: 7, date_start: H1.start, date_end: H1.end}]);
            expect(onLoaded).not.toHaveBeenCalled();
            expect(ctl.loading).toBe(false);
        });

        it('one millisecond earlier it was current', async () => {
            await visited();
            vi.setSystemTime(PAST - 1);
            forgetCalls();
            const {ctl} = oldTab();

            ctl.sync(true);

            expect(old(ctl).stale).toBe(false);
            await flush();
            expectNothingAsked();
        });

        it('the read in background is tracked under the busy key of the page', async () => {
            await visited();
            vi.setSystemTime(PAST);
            const track = vi.spyOn(pageBusy, 'track');
            holdNext();
            const {ctl} = oldTab();

            ctl.sync(true);

            expect(track.mock.calls.map((call) => call[0])).toEqual(['broker-transactions']);
            expect(old(ctl).refreshing).toBe(true);
        });

        it('the Dashboard tab tracks it under its own default key', async () => {
            const first = make({owned: [7], brokerIds: [7]}, {onLoaded: vi.fn()});
            first.ctl.sync(true);
            await until(() => expect(first.ctl.mainRows.length).toBeGreaterThan(0));
            await until(() => expect(first.ctl.loading).toBe(false));
            vi.setSystemTime(PAST);
            const track = vi.spyOn(pageBusy, 'track');
            holdNext();
            const back = make({owned: [7], brokerIds: [7]});

            back.ctl.sync(true);

            expect(track.mock.calls.map((call) => call[0])).toEqual(['dashboard-transactions']);
        });

        it('asks once, whatever the number of syncs while it runs', async () => {
            const {ctl} = await returnedAfterTen();

            ctl.sync(true);
            ctl.sync(false);
            ctl.sync(true);
            await flush();

            expect(mocks.query).toHaveBeenCalledTimes(1);
        });

        it('keeps the rows untouched, and never raises loading, until the whole answer is in', async () => {
            await visited();
            vi.setSystemTime(PAST);
            server.version = 1;
            forgetCalls();
            const list = holdNext();
            let releasePartners!: () => void;
            mocks.partners.mockImplementationOnce(() => new Promise<TXReadItem[]>((resolve) => (releasePartners = () => resolve([tx(199)]))));
            const {ctl, onLoaded} = oldTab();
            ctl.sync(true);
            const before = snapshot(ctl);

            list.answer();
            await until(() => expect(mocks.partners).toHaveBeenCalledTimes(1));
            await flush();

            expect(snapshot(ctl), 'the list is in, the partners are not: nothing moved').toEqual(before);
            expect(before).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: true});
            expect(onLoaded).not.toHaveBeenCalled();

            releasePartners();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));

            expect(snapshot(ctl), 'the new rows arrive in one go').toEqual({rows: [110, 121], partners: [199], loading: false, stale: false, refreshing: false});
            expect(ids(onLoaded.mock.calls[0][0])).toEqual([110, 121]);
            expect(ids(onLoaded.mock.calls[0][1])).toEqual([199]);
        });

        it('the new rows are drawn with their events, and the page stays at 1', async () => {
            const {ctl, held, onLoaded} = await returnedAfterTen();
            ctl.currentPage = 3;
            server.version = 1;

            held.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));

            expect(ctl.eventTooltipMap.get(EVENT.id)).toEqual(EVENT);
            expect(ctl.loading).toBe(false);
        });

        it('keeps the answer again, with the stamp of the read: current for ten minutes from it', async () => {
            const {held, onLoaded} = await returnedAfterTen();
            held.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));

            vi.setSystemTime(PAST + TEN_MINUTES);
            forgetCalls();
            const current = oldTab();
            current.ctl.sync(true);
            expect(old(current.ctl).stale, 'ten minutes from the read in background').toBe(false);
            await flush();
            expectNothingAsked();

            vi.setSystemTime(PAST + TEN_MINUTES + 1);
            const stale = oldTab();
            stale.ctl.sync(true);
            expect(old(stale.ctl).stale, 'and old one millisecond later').toBe(true);
        });

        it('the stamp is the one of the departure, not of the landing', async () => {
            const {held, onLoaded} = await returnedAfterTen();
            vi.setSystemTime(PAST + TEN_MINUTES + 5);
            held.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));

            holdNext();
            forgetCalls();
            const back = oldTab();
            back.ctl.sync(true);

            expect(old(back.ctl).stale, 'a read that took more than ten minutes lands old').toBe(true);
            expect(old(back.ctl).refreshing).toBe(true);
        });
    });

    describe('a return after the mark moved, within the ten minutes', () => {
        const SIGNALS = [
            {what: 'ageTransactions', age: () => ageTransactions()},
            {what: '«Aggiorna» elsewhere', age: () => requestPortfolioRefresh()},
            {what: 'a price catch-up', age: () => notifyPricesCaughtUp()},
            {what: 'a saved transaction', age: () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')},
        ];

        it.each(SIGNALS)('after $what: the old rows locked, a read on the way, then the new rows', async ({age}) => {
            await visited();
            vi.setSystemTime(T0 + MINUTE);
            age();
            server.version = 1;
            forgetCalls();
            const list = holdNext();
            const {ctl, onLoaded} = oldTab();

            ctl.sync(true);

            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: true});
            expect(onLoaded).not.toHaveBeenCalled();
            list.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));
            expect(snapshot(ctl)).toEqual({rows: [110, 121], partners: [99], loading: false, stale: false, refreshing: false});
            expect(mocks.query).toHaveBeenCalledTimes(1);
        });
    });

    describe('what shows a spinner', () => {
        it('a key never read: the spinner, no old rows, nothing locked', async () => {
            const {ctl, onLoaded} = oldTab();
            const list = holdNext();

            ctl.sync(true);

            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: true, stale: false, refreshing: false});
            list.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(1));
            await until(() => expect(ctl.loading).toBe(false));
            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: false, refreshing: false});
        });

        it('a new key, with rows of another one on screen: they are not touched before the answer', async () => {
            const {ctl, knobs, onLoaded} = await visited();
            const list = holdNext();

            knobs.period = H2;
            ctl.sync(true);

            expect(ctl.loading).toBe(true);
            expect(ids(ctl.mainRows), 'the rows of the key left stay until the new ones are in').toEqual([10, 21]);
            expect(onLoaded).toHaveBeenCalledTimes(1);
            list.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(2));
            expect(ids(ctl.mainRows)).toEqual([1010, 1021]);
        });

        it('another account: nothing is kept, so a spinner and a read', async () => {
            await visited();
            newSession();
            vi.setSystemTime(T0 + MINUTE);
            forgetCalls();
            const list = holdNext();
            const {ctl} = oldTab();

            ctl.sync(true);

            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: true, stale: false, refreshing: false});
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
            list.answer();
        });

        it('nothing owned wins over what is kept, old or not: no rows, no read, nothing locked', async () => {
            await visited();
            vi.setSystemTime(PAST);
            forgetCalls();
            const {ctl, onLoaded} = oldTab(H1, {owned: []});

            ctl.sync(true);
            await flush();

            expect(mocks.query).not.toHaveBeenCalled();
            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: false, stale: false, refreshing: false});
            expect(onLoaded).not.toHaveBeenCalled();
        });
    });

    describe('a read in background that fails', () => {
        it('keeps the old rows locked, says so once, and raises nothing else', async () => {
            const {ctl, held, onLoaded, onReloadFailed} = await returnedAfterTen();
            const track = vi.spyOn(pageBusy, 'track');
            server.down = true;

            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            await flush();

            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            expect((onReloadFailed.mock.calls[0][0] as Error).message).toBe('list-down');
            expect(onReloadFailed).toHaveBeenCalledTimes(1);
            expect(onLoaded).not.toHaveBeenCalled();
            expect(track).not.toHaveBeenCalled();
        });

        it('the track promise does not reject: nothing is thrown out of the read', async () => {
            await visited();
            vi.setSystemTime(PAST);
            const track = vi.spyOn(pageBusy, 'track');
            const held = holdNext();
            server.down = true;
            const {ctl, onReloadFailed} = oldTab();

            ctl.sync(true);
            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));

            expect(track).toHaveBeenCalledTimes(1);
            await expect(track.mock.results[0].value, 'the void caller of sync could not catch it').resolves.not.toBeInstanceOf(Error);
            expect(old(ctl).refreshing).toBe(false);
        });

        it('works without an onReloadFailed too', async () => {
            await visited();
            vi.setSystemTime(PAST);
            const held = holdNext();
            server.down = true;
            const {ctl, onLoaded} = tab();

            ctl.sync(true);
            held.answer();
            await until(() => expect(old(ctl).refreshing).toBe(false));

            expect(old(ctl).stale).toBe(true);
            expect(onLoaded).not.toHaveBeenCalled();
        });

        it('keeps nothing: the next visit asks again, the old rows locked again', async () => {
            const {held, onReloadFailed} = await returnedAfterTen();
            server.down = true;
            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            server.down = false;
            forgetCalls();
            holdNext();

            const back = oldTab();
            back.ctl.sync(true);

            expect(snapshot(back.ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: true});
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
        });

        it('reload() after it brings the new rows and frees them', async () => {
            const {ctl, held, onLoaded, onReloadFailed} = await returnedAfterTen();
            server.down = true;
            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            server.down = false;
            server.version = 1;

            await ctl.reload();

            expect(snapshot(ctl)).toEqual({rows: [110, 121], partners: [99], loading: false, stale: false, refreshing: false});
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });
    });

    describe('a request that is no longer the latest', () => {
        it('an answer after the key moved touches nothing on screen, and is kept for its own key', async () => {
            const {ctl, knobs, held, onLoaded, onReloadFailed} = await returnedAfterTen();
            const next = holdNext();
            knobs.period = H2;
            ctl.sync(true);
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));
            const before = snapshot(ctl);
            const told = onLoaded.mock.calls.length;

            held.answer();
            await until(() => expect(mocks.tooltips).toHaveBeenCalledTimes(1));
            await flush();

            expect(snapshot(ctl)).toEqual(before);
            expect(onLoaded).toHaveBeenCalledTimes(told);
            expect(onReloadFailed).not.toHaveBeenCalled();
            forgetCalls();
            const back = oldTab(H1);
            back.ctl.sync(true);
            // The entry of the first visit is ten minutes old: only the answer of the read in background can be current.
            expect(snapshot(back.ctl), 'kept under its own key, with the stamp of its own departure').toEqual({rows: [10, 21], partners: [99], loading: false, stale: false, refreshing: false});
            await flush();
            expectNothingAsked();
            next.answer();
        });

        it('an error after the key moved touches nothing on screen and calls nobody', async () => {
            const {ctl, knobs, held, onLoaded, onReloadFailed} = await returnedAfterTen();
            const next = holdNext();
            knobs.period = H2;
            ctl.sync(true);
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));
            const before = snapshot(ctl);
            const told = onLoaded.mock.calls.length;

            server.down = true;
            held.answer();
            await flush();
            server.down = false;

            expect(snapshot(ctl)).toEqual(before);
            expect(onLoaded).toHaveBeenCalledTimes(told);
            expect(onReloadFailed, 'the failed key is not on screen: nobody to tell').not.toHaveBeenCalled();
            next.answer();
        });

        it.each([
            {what: 'a good answer', fail: false},
            {what: 'an error', fail: true},
        ])('after dispose(), $what touches nothing', async ({fail}) => {
            const {ctl, held, onLoaded, onReloadFailed} = await returnedAfterTen();
            const before = snapshot(ctl);

            ctl.dispose();
            server.down = fail;
            held.answer();
            await flush();

            expect(snapshot(ctl)).toEqual(before);
            expect(onLoaded).not.toHaveBeenCalled();
            expect(onReloadFailed).not.toHaveBeenCalled();
        });

        it('a reload() that answers first is not undone by the older read in background', async () => {
            const {ctl, held, onLoaded} = await returnedAfterTen();
            server.version = 1;
            const newer = holdNext();
            const reloading = ctl.reload();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));

            newer.answer();
            await reloading;
            const after = snapshot(ctl);
            held.answer();
            await flush();

            expect(after).toMatchObject({rows: [110, 121], stale: false});
            expect(snapshot(ctl), 'the older answer lands and moves nothing').toEqual(after);
            expect(onLoaded).toHaveBeenCalledTimes(1);
            forgetCalls();
            const back = oldTab();
            back.ctl.sync(true);
            expect(ids(back.ctl.mainRows), 'and the cache keeps the newer one').toEqual([110, 121]);
            expect(old(back.ctl).stale).toBe(false);
        });
    });

    describe('another account during a read', () => {
        it('a read in background that lands under another account is not drawn, nor kept', async () => {
            const {ctl, held, onLoaded} = await returnedAfterTen();
            const before = snapshot(ctl);
            newSession();

            held.answer();
            await flush();

            expect(snapshot(ctl)).toEqual(before);
            expect(onLoaded).not.toHaveBeenCalled();
            forgetCalls();
            holdNext();
            const next = oldTab();
            next.ctl.sync(true);
            expect(next.ctl.loading, 'nothing was kept: a spinner and a read').toBe(true);
            expect(ids(next.ctl.mainRows)).toEqual([]);
        });

        it('a reload() that lands under another account is not drawn, nor kept', async () => {
            const {ctl, onLoaded} = await visited();
            const before = snapshot(ctl);
            const told = onLoaded.mock.calls.length;
            server.version = 1;
            const held = holdNext();
            const reloading = ctl.reload();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));
            newSession();

            held.answer();
            await reloading;

            // `reload()` locked the rows when it left; what `stale` and `refreshing` read after another account is not pinned.
            expect(snapshot(ctl)).toMatchObject({rows: before.rows, partners: before.partners, loading: false});
            expect(onLoaded).toHaveBeenCalledTimes(told);
            forgetCalls();
            holdNext();
            const next = oldTab();
            next.ctl.sync(true);
            expect(next.ctl.loading).toBe(true);
        });
    });

    describe('reload()', () => {
        it('keeps the rows on screen until the new ones land, and a good answer frees them', async () => {
            const {ctl, held, onReloadFailed} = await returnedAfterTen();
            server.down = true;
            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            server.down = false;
            server.version = 1;
            const next = holdNext();

            const reloading = ctl.reload();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));

            expect(ids(ctl.mainRows), 'the old rows stay while the read runs').toEqual([10, 21]);
            expect(old(ctl).stale).toBe(true);
            next.answer();
            await reloading;
            expect(old(ctl).stale).toBe(false);
            expect(ids(ctl.mainRows)).toEqual([110, 121]);
        });

        it('keeps the answer with the stamp of its departure, read before the first await', async () => {
            const {ctl} = await visited();
            const held = holdNext();
            const reloading = ctl.reload();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));
            vi.setSystemTime(T0 + TEN_MINUTES + 5);

            held.answer();
            await reloading;
            holdNext();
            const back = oldTab();
            back.ctl.sync(true);

            expect(old(back.ctl).stale, 'ten minutes and five milliseconds after it left').toBe(true);
        });

        it('a write while it runs: the answer is drawn, and kept as an old entry', async () => {
            const {ctl} = await visited();
            server.version = 1;
            const held = holdNext();
            const reloading = ctl.reload();
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(2));

            notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
            held.answer();
            await reloading;
            holdNext();
            const back = oldTab();
            back.ctl.sync(true);

            expect(ids(ctl.mainRows)).toEqual([110, 121]);
            expect(snapshot(back.ctl), 'the answer replaced the entry, and is old').toEqual({rows: [110, 121], partners: [99], loading: false, stale: true, refreshing: true});
        });

        it('keeps nothing when a partner or an event read fails', async () => {
            const {ctl} = await visited();
            server.version = 1;
            mocks.partners.mockRejectedValueOnce(new Error('partners-down'));

            await ctl.reload();
            expect(ids(ctl.mainRows), 'the rows are drawn').toEqual([110, 121]);
            forgetCalls();
            const back = oldTab();
            back.ctl.sync(true);

            expect(ids(back.ctl.mainRows), 'the incomplete answer was not kept: the entry of the first visit is still there').toEqual([10, 21]);
        });
    });

    describe('reload() on old rows', () => {
        it.each([
            {what: 'an answer', fail: false},
            {what: 'an error', fail: true},
        ])('a reload() that fails while the read in background runs ends it: not refreshing, still locked; $what landing later moves nothing', async ({fail}) => {
            await visited();
            vi.setSystemTime(PAST);
            // The read in background would bring other rows: if its answer touched the table, they would show.
            server.version = 1;
            const background = holdNext();
            const {ctl, onLoaded, onReloadFailed} = oldTab();
            ctl.sync(true);
            expect(snapshot(ctl), 'precondition: old rows, read on the way').toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: true});
            const latest = holdNext();
            const reloading = ctl.reload();
            const refused = expect(reloading, 'reload() rejects as it does today').rejects.toThrow('list-down');

            server.down = true;
            latest.answer();
            await refused;
            server.down = false;

            const after = snapshot(ctl);
            expect(after, 'nothing is on the way any more, and the rows stay old: or they stay locked with no notice for ever').toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            expect(onLoaded).not.toHaveBeenCalled();
            const told = onReloadFailed.mock.calls.length;

            server.down = fail;
            background.answer();
            await flush();

            expect(snapshot(ctl)).toEqual(after);
            expect(onLoaded).not.toHaveBeenCalled();
            expect(onReloadFailed, 'the superseded read tells nobody').toHaveBeenCalledTimes(told);
        });

        it.each([
            {what: 'succeeds: new rows, free', fail: false, rows: [110, 121], stale: false},
            {what: 'fails: the old rows, still locked', fail: true, rows: [10, 21], stale: true},
        ])('after a failed read in background, a reload() is a read on the way until it $what', async ({fail, rows, stale}) => {
            const {ctl, held, onReloadFailed} = await returnedAfterTen();
            server.down = true;
            held.answer();
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            expect(snapshot(ctl), 'precondition: old rows with nothing on the way').toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            server.down = false;
            server.version = 1;
            const next = holdNext();

            // Never rejects on its own: a case that stops at the check below leaves nothing unhandled.
            const outcome = ctl.reload().then(
                () => 'resolved',
                (error: Error) => error.message,
            );

            expect(snapshot(ctl), 'while it runs: refreshing (no notice), the old rows, loading as today').toEqual({rows: [10, 21], partners: [99], loading: true, stale: true, refreshing: true});
            server.down = fail;
            next.answer();
            expect(await outcome, 'reload() resolves, or rejects as it does today').toBe(fail ? 'list-down' : 'resolved');

            expect(snapshot(ctl)).toEqual({rows, partners: [99], loading: false, stale, refreshing: false});
        });
    });

    describe('back to the tab on the same page, same key (sync(false), then sync(true))', () => {
        /** Another tab of the page is chosen, then this one again. */
        const leaveAndReturn = (ctl: PortfolioTransactions) => {
            ctl.sync(false);
            ctl.sync(true);
        };

        /** A tab that answered at `T0` and is on page 3, with nothing left to count. */
        async function onPageThree() {
            const made = await visited();
            made.ctl.currentPage = 3;
            forgetCalls();
            return made;
        }

        it('a current entry: nothing asked, the rows, the page and the state as they were, onLoaded not told again', async () => {
            const {ctl, onLoaded} = await onPageThree();
            vi.setSystemTime(T0 + TEN_MINUTES);
            const rows = ctl.mainRows;
            const before = snapshot(ctl);

            leaveAndReturn(ctl);
            await flush();

            expectNothingAsked();
            expect(snapshot(ctl)).toEqual(before);
            expect(ctl.mainRows).toBe(rows);
            expect(ctl.currentPage).toBe(3);
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });

        it.each([
            {what: 'ten minutes and a millisecond passed', age: () => vi.setSystemTime(PAST)},
            {what: 'ageTransactions moved the mark', age: () => ageTransactions()},
            {what: 'a transaction was saved', age: () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')},
            {what: '«Aggiorna» was pressed elsewhere', age: () => requestPortfolioRefresh()},
        ])('an old entry ($what): the rows locked at once, read again in background, on the same page', async ({age}) => {
            const {ctl, onLoaded} = await onPageThree();
            age();
            server.version = 1;
            const held = holdNext();

            leaveAndReturn(ctl);

            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: true});
            expect(ctl.currentPage, 'the user stays where they were').toBe(3);
            expect(onLoaded, 'old rows are not told again').toHaveBeenCalledTimes(1);
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
            expect(askedQueries()).toEqual([{broker_id: 7, date_start: H1.start, date_end: H1.end}]);

            held.answer();
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(2));

            expect(snapshot(ctl)).toEqual({rows: [110, 121], partners: [99], loading: false, stale: false, refreshing: false});
            expect(ids(onLoaded.mock.calls[1][0])).toEqual([110, 121]);
            expect(ctl.currentPage).toBe(3);
        });

        it('the read of a return is tracked under the busy key of the page', async () => {
            const {ctl} = await onPageThree();
            vi.setSystemTime(PAST);
            const track = vi.spyOn(pageBusy, 'track');
            holdNext();

            leaveAndReturn(ctl);

            expect(track.mock.calls.map((call) => call[0])).toEqual(['broker-transactions']);
        });

        it('after the read of a return, the next return within ten minutes asks nothing', async () => {
            const {ctl, onLoaded} = await onPageThree();
            vi.setSystemTime(PAST);
            leaveAndReturn(ctl);
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(2));
            forgetCalls();

            vi.setSystemTime(PAST + TEN_MINUTES);
            leaveAndReturn(ctl);
            await flush();

            expectNothingAsked();
            expect(old(ctl).stale).toBe(false);
            expect(onLoaded).toHaveBeenCalledTimes(2);
        });

        it('a read that fails on a return leaves the rows locked, and the next return asks again', async () => {
            const {ctl, onLoaded, onReloadFailed} = await onPageThree();
            vi.setSystemTime(PAST);
            server.down = true;
            leaveAndReturn(ctl);
            await until(() => expect(onReloadFailed).toHaveBeenCalledTimes(1));
            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            expect(ctl.currentPage).toBe(3);
            server.down = false;
            server.version = 1;
            forgetCalls();

            leaveAndReturn(ctl);

            expect(old(ctl).refreshing, 'nothing was on the way: a new read leaves').toBe(true);
            await until(() => expect(onLoaded).toHaveBeenCalledTimes(2));
            expect(mocks.query).toHaveBeenCalledTimes(1);
            expect(snapshot(ctl)).toEqual({rows: [110, 121], partners: [99], loading: false, stale: false, refreshing: false});
        });

        it('a read already on the way: a return starts no second one', async () => {
            const {ctl, onLoaded} = await returnedAfterTen();
            expect(old(ctl).refreshing, 'precondition: a read is on the way').toBe(true);
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
            const before = snapshot(ctl);

            leaveAndReturn(ctl);
            vi.setSystemTime(PAST + TEN_MINUTES + 1);
            leaveAndReturn(ctl);
            await flush();

            expect(mocks.query).toHaveBeenCalledTimes(1);
            expect(snapshot(ctl)).toEqual(before);
            expect(onLoaded).not.toHaveBeenCalled();
        });

        it.each([
            {what: 'time passed', age: () => vi.setSystemTime(PAST)},
            {what: 'the mark moved', age: () => ageTransactions()},
        ])('a reload() on an empty kept list is on the way: a return starts no second read, though $what', async ({age}) => {
            mocks.query.mockImplementationOnce(async () => []);
            mocks.partners.mockResolvedValueOnce([]);
            const {ctl, onLoaded} = await visited();
            age();
            forgetCalls();
            const held = holdNext();
            const reloading = ctl.reload();
            expect(ctl.loading, 'precondition: a read in the foreground').toBe(true);

            leaveAndReturn(ctl);
            await flush();

            expect(mocks.query).toHaveBeenCalledTimes(1);
            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: true, stale: false, refreshing: false});
            held.answer();
            await reloading;
            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: false, refreshing: false});
            expect(onLoaded).toHaveBeenCalledTimes(2);
        });

        it('a reload() on rows is on the way: a return after the ten minutes starts no second read', async () => {
            const {ctl} = await onPageThree();
            vi.setSystemTime(PAST);
            holdNext();
            void ctl.reload();

            leaveAndReturn(ctl);
            await flush();

            expect(mocks.query).toHaveBeenCalledTimes(1);
            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: true, stale: true, refreshing: true});
            expect(ctl.currentPage).toBe(3);
        });

        /** A `reload()` that failed with no signal: the rows are locked, nothing is on the way, the kept entry is still current. */
        async function lockedByAFailedReload() {
            const made = await onPageThree();
            server.down = true;
            await expect(made.ctl.reload()).rejects.toThrow('list-down');
            server.down = false;
            expect(snapshot(made.ctl), 'precondition: locked, with nothing on the way').toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            forgetCalls();
            return made;
        }

        it('rows locked by a failed reload(), over an entry still current: a return draws it again, free, and asks nothing', async () => {
            const {ctl, onLoaded} = await lockedByAFailedReload();

            leaveAndReturn(ctl);

            expect(snapshot(ctl), 'as leaving the page and coming back would').toEqual({rows: [10, 21], partners: [99], loading: false, stale: false, refreshing: false});
            expect(ctl.currentPage).toBe(3);
            expect(onLoaded).toHaveBeenCalledTimes(2);
            expect(ids(onLoaded.mock.calls[1][0])).toEqual([10, 21]);
            expect(ids(onLoaded.mock.calls[1][1])).toEqual([99]);
            await flush();
            expectNothingAsked();
        });

        it('the same rows stay locked under a sync(true) repeated with no sync(false)', async () => {
            const {ctl, onLoaded} = await lockedByAFailedReload();

            ctl.sync(true);
            await flush();

            expect(old(ctl).stale).toBe(true);
            expect(onLoaded).toHaveBeenCalledTimes(1);
            expectNothingAsked();
        });

        it('two returns while the read of the first is on the way ask once', async () => {
            const {ctl} = await onPageThree();
            vi.setSystemTime(PAST);
            holdNext();

            leaveAndReturn(ctl);
            leaveAndReturn(ctl);
            await until(() => expect(mocks.query).toHaveBeenCalled());
            await flush();

            expect(old(ctl).refreshing).toBe(true);
            expect(mocks.query).toHaveBeenCalledTimes(1);
        });

        it.each([
            {what: 'a partner read failed', before: () => mocks.partners.mockRejectedValueOnce(new Error('partners-down')), leaveBehind: () => {}},
            {what: 'another account signed in', before: () => {}, leaveBehind: () => void newSession()},
        ])('no kept entry ($what): nothing happens, as today', async ({before, leaveBehind}) => {
            before();
            const {ctl, onLoaded} = await visited();
            ctl.currentPage = 3;
            leaveBehind();
            vi.setSystemTime(PAST);
            forgetCalls();
            const state = snapshot(ctl);

            leaveAndReturn(ctl);
            await flush();

            expectNothingAsked();
            expect(snapshot(ctl)).toEqual(state);
            expect(ctl.currentPage).toBe(3);
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });

        it.each([
            {what: 'past the ten minutes', age: () => vi.setSystemTime(PAST)},
            {what: 'after the mark moved', age: () => ageTransactions()},
        ])('a sync(true) repeated with no sync(false) between (the effect running again) checks nothing, even $what', async ({age}) => {
            const {ctl, onLoaded} = await onPageThree();
            const before = snapshot(ctl);
            age();

            ctl.sync(true);
            ctl.sync(true);
            await flush();

            expectNothingAsked();
            expect(snapshot(ctl)).toEqual(before);
            expect(ctl.currentPage).toBe(3);
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });

        it('only the first sync(true) after a sync(false) checks: the effect running again later does not', async () => {
            const {ctl, onLoaded} = await onPageThree();
            leaveAndReturn(ctl);
            vi.setSystemTime(PAST);

            ctl.sync(true);
            await flush();

            expectNothingAsked();
            expect(old(ctl).stale).toBe(false);
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });
    });

    describe('reload() on rows that are current (a save, «Aggiorna» with the tab open)', () => {
        const OTHER_EVENT = {...EVENT, id: 502, value: '9.00'};

        it('locks them at once: the old rows, loading as today, nothing told to onLoaded', async () => {
            const {ctl, onLoaded} = await visited();
            server.version = 1;
            holdNext();

            void ctl.reload();

            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: true, stale: true, refreshing: true});
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });

        it.each([
            {what: 'the partners', hold: (release: Promise<void>) => mocks.partners.mockImplementationOnce(() => release.then(() => [tx(199)]))},
            {what: 'the events', hold: (release: Promise<void>) => (mocks.partners.mockResolvedValueOnce([tx(199)]), mocks.tooltips.mockImplementationOnce(() => release.then(() => new Map([[OTHER_EVENT.id, OTHER_EVENT]]))))},
        ])('keeps the old rows until the whole answer is there: the list answered, $what still pending', async ({hold}) => {
            const {ctl, onLoaded} = await visited();
            server.version = 1;
            let release!: () => void;
            const released = new Promise<void>((resolve) => (release = () => resolve()));
            hold(released);

            const reloading = ctl.reload();
            await until(() => expect(mocks.tooltips).toHaveBeenCalledTimes(2));
            await flush();

            expect(snapshot(ctl), 'the list is in, the rest is not: nothing moved').toEqual({rows: [10, 21], partners: [99], loading: true, stale: true, refreshing: true});
            expect([...ctl.eventTooltipMap.keys()]).toEqual([EVENT.id]);
            expect(onLoaded).toHaveBeenCalledTimes(1);

            release();
            await reloading;

            expect(snapshot(ctl), 'the new rows arrive together, free').toEqual({rows: [110, 121], partners: [199], loading: false, stale: false, refreshing: false});
            expect(onLoaded).toHaveBeenCalledTimes(2);
            expect(ids(onLoaded.mock.calls[1][0])).toEqual([110, 121]);
            expect(ids(onLoaded.mock.calls[1][1])).toEqual([199]);
        });

        it('a failure: rejects as today, the old rows stay locked, nothing else on the way, onReloadFailed not called', async () => {
            const {ctl, onLoaded, onReloadFailed} = await visited();
            const held = holdNext();
            const reloading = ctl.reload();
            const outcome = reloading.then(
                () => 'resolved',
                (error: Error) => error.message,
            );

            server.down = true;
            held.answer();

            expect(await outcome).toBe('list-down');
            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: false, stale: true, refreshing: false});
            expect(onReloadFailed, 'the caller of reload() has the error').not.toHaveBeenCalled();
            expect(onLoaded).toHaveBeenCalledTimes(1);
        });

        it.each([
            {what: 'succeeds', fail: false},
            {what: 'fails', fail: true},
        ])('with no rows on screen, a reload() that $what locks nothing: a spinner, as today', async ({fail}) => {
            mocks.query.mockImplementationOnce(async () => []);
            mocks.partners.mockResolvedValueOnce([]);
            const {ctl} = await visited();
            const held = holdNext();

            const outcome = ctl.reload().then(
                () => 'resolved',
                (error: Error) => error.message,
            );

            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: true, stale: false, refreshing: false});
            server.down = fail;
            held.answer();
            expect(await outcome).toBe(fail ? 'list-down' : 'resolved');
            expect(snapshot(ctl)).toEqual({rows: fail ? [] : [10, 21], partners: fail ? [] : [99], loading: false, stale: false, refreshing: false});
        });

        it('with no owned broker any more, empties the table and locks nothing', async () => {
            const {ctl, knobs} = await visited();
            knobs.owned = [];
            forgetCalls();

            await ctl.reload();

            expectNothingAsked();
            expect(snapshot(ctl)).toEqual({rows: [], partners: [], loading: false, stale: false, refreshing: false});
        });

        it('a sync to a key never read, from current rows, does not lock them: as today', async () => {
            const {ctl, knobs} = await visited();
            holdNext();

            knobs.period = H2;
            ctl.sync(true);

            expect(snapshot(ctl)).toEqual({rows: [10, 21], partners: [99], loading: true, stale: false, refreshing: false});
        });
    });

    describe('at most eight keys', () => {
        it('the ninth sends the first away: the first asks behind a spinner, the others draw at once', async () => {
            const {ctl, knobs, onLoaded} = oldTab();
            const ends = Array.from({length: 9}, (_, index) => `2026-07-${String(index + 1).padStart(2, '0')}`);
            for (const [index, end] of ends.entries()) {
                knobs.period = {...H1, end};
                ctl.sync(true);
                await until(() => expect(onLoaded).toHaveBeenCalledTimes(index + 1));
                await until(() => expect(ctl.loading).toBe(false));
            }
            forgetCalls();
            holdNext();

            const first = oldTab({...H1, end: ends[0]});
            first.ctl.sync(true);
            expect(snapshot(first.ctl), 'the first key went').toEqual({rows: [], partners: [], loading: true, stale: false, refreshing: false});

            for (const end of ends.slice(1)) {
                const kept = oldTab({...H1, end});
                kept.ctl.sync(true);
                expect(kept.ctl.loading, end).toBe(false);
                expect(kept.ctl.mainRows.length, end).toBeGreaterThan(0);
                expect(old(kept.ctl).stale, end).toBe(false);
            }
            await until(() => expect(mocks.query).toHaveBeenCalledTimes(1));
        });
    });
});

describe('PortfolioTransactions · a read that fails', () => {
    const down = async () => {
        throw new Error('list-down');
    };
    const one = async () => [tx(10)];
    const seen = (ctl: PortfolioTransactions) => ({rows: ids(ctl.mainRows), failed: ctl.failed, stale: ctl.stale, loading: ctl.loading});

    /** A tab whose first answer is in, asked once without a broker. */
    async function answered(rows = [10]) {
        mocks.query.mockImplementation(async () => rows.map(tx));
        const made = make({brokerIds: undefined});
        made.ctl.sync(true);
        await loaded(made.ctl);
        await flush();
        return made;
    }

    it('a first read that fails is marked, and rejects at no one', async () => {
        mocks.query.mockImplementation(down);
        const {ctl} = make({brokerIds: undefined});

        ctl.sync(true);

        await vi.waitFor(() => expect(ctl.failed).toBe(true));
        expect(seen(ctl)).toEqual({rows: [], failed: true, stale: false, loading: false});
    });

    it('retry() keeps the mark until the answer is in, and never rejects', async () => {
        mocks.query.mockImplementation(down);
        const {ctl} = make({brokerIds: undefined});
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.failed).toBe(true));

        await expect(ctl.retry()).resolves.toBeUndefined();
        expect(ctl.failed).toBe(true);

        let answer!: (rows: TXReadItem[]) => void;
        mocks.query.mockImplementation(
            () =>
                new Promise((resolve) => {
                    answer = resolve;
                }),
        );
        const retried = ctl.retry();
        await vi.waitFor(() => expect(mocks.query).toHaveBeenCalledTimes(3));
        expect(seen(ctl)).toEqual({rows: [], failed: true, stale: false, loading: true});

        answer([tx(10)]);
        await retried;
        expect(seen(ctl)).toEqual({rows: [10], failed: false, stale: false, loading: false});
    });

    it('a reload() that fails with rows on screen keeps them, locked, and marks nothing', async () => {
        const {ctl} = await answered();
        mocks.query.mockImplementation(down);

        await expect(ctl.reload()).rejects.toThrow('list-down');

        expect(seen(ctl)).toEqual({rows: [10], failed: false, stale: true, loading: false});
    });

    it('a reload() that fails with an empty answer on screen is marked: no list says «nothing» for it', async () => {
        const {ctl} = await answered([]);
        mocks.query.mockImplementation(down);

        await expect(ctl.reload()).rejects.toThrow('list-down');

        expect(seen(ctl)).toEqual({rows: [], failed: true, stale: false, loading: false});
    });

    it('a new period that fails shows none of the rows of the old one', async () => {
        const {ctl, knobs} = await answered();
        mocks.query.mockImplementation(down);

        knobs.period = {...knobs.period, end: '2026-07-31'};
        ctl.sync(true);

        await vi.waitFor(() => expect(ctl.failed).toBe(true));
        expect(seen(ctl)).toEqual({rows: [], failed: true, stale: false, loading: false});
    });

    it('rows kept for another period take the mark away', async () => {
        const {ctl, knobs} = await answered();
        const first = knobs.period;
        mocks.query.mockImplementation(down);
        knobs.period = {...first, end: '2026-07-31'};
        ctl.sync(true);
        await vi.waitFor(() => expect(ctl.failed).toBe(true));

        knobs.period = first;
        ctl.sync(true);

        expect(seen(ctl)).toEqual({rows: [10], failed: false, stale: false, loading: false});
    });

    it('a failure overtaken by a newer read marks nothing', async () => {
        let fail!: (error: Error) => void;
        mocks.query.mockImplementationOnce(
            () =>
                new Promise((_resolve, reject) => {
                    fail = reject;
                }),
        );
        mocks.query.mockImplementation(one);
        const {ctl, knobs} = make({brokerIds: undefined});
        ctl.sync(true);
        knobs.period = {...knobs.period, end: '2026-07-31'};
        ctl.sync(true);
        await loaded(ctl);

        fail(new Error('list-down'));
        await flush();

        expect(seen(ctl)).toEqual({rows: [10], failed: false, stale: false, loading: false});
    });
});
