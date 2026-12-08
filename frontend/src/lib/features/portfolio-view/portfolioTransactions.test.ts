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
 * Stand-ins: the API client, the two loaders beside the list, and `pageBusy.track` where a list read fails. The cache,
 * the freshness mark, the portfolio bus and the client session are the real ones.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({query: vi.fn(), partners: vi.fn(), tooltips: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {query_transactions_api_v1_transactions_get: mocks.query}}));
vi.mock('$lib/features/transactions/loadTransactionRows', () => ({fetchPartnerRows: mocks.partners, fetchEventTooltipMap: mocks.tooltips}));

import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {isPortfolioAffectingMutation, notifyPortfolioMutation, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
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
