/**
 * The memory of the trajectory (TJ-F0): each layer is kept under what it reads, so a change asks only for the layers it
 * touches, and what is held stays on screen until the new answer lands.
 *
 * THE SERVER here answers any layer of any question. Its `revision` grows with every POST and is written in the positions
 * (`x`), in the ratios (`sharpe`) and in the portfolio, so a case can tell which answer it is looking at.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const queryApi = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/api')>();
    return {...actual, zodiosApi: {...(actual.zodiosApi as unknown as Record<string, unknown>), query_risk_api_v1_risk_query_post: queryApi}};
});

import type {RiskQueryRequest} from '$lib/features/risk/riskRequest';
import type {TrajectoryLayer, TrajectoryQuestion} from '$lib/features/risk/trajectoryLayers';

// Bound in `beforeAll`, the store first: the session and the mutation channel are then the instances it registered on
// (the reason is told in `riskStore.test.ts`).
let store: typeof import('./trajectoryStore.svelte');
let transitionClientSession: typeof import('$lib/stores/app/clientSession').transitionClientSession;
let bus: typeof import('$lib/stores/portfolio/portfolioMutation');

const LAYERS: readonly TrajectoryLayer[] = ['positions', 'ratios', 'benchmark', 'portfolio'];
const WITHOUT_PORTFOLIO: readonly TrajectoryLayer[] = ['positions', 'ratios', 'benchmark'];
const DAY = '2026-03-20';

const QUESTION: TrajectoryQuestion = {scope: {kind: 'portfolio'}, dateStart: '2026-01-01', dateEnd: DAY, targetCurrency: 'EUR', windowDays: 91, benchmarkId: 9, riskFreePercent: 2, layers: LAYERS};
const ask = (changes: Partial<TrajectoryQuestion> = {}): TrajectoryQuestion => ({...QUESTION, ...changes});

// ---------------------------------------------------------------------------------------------------------------------
// The server
// ---------------------------------------------------------------------------------------------------------------------

interface World {
    revision: number;
    calendar: string;
    /** The assets the portfolio layer lists. */
    assets: number[];
    refused: TrajectoryLayer[];
}
let world: World;

/** One POST that waits: its answer was written when it was asked, and leaves when the case says so. */
interface Flight {
    land: () => void;
    fail: (error: Error) => void;
}

function answerTo(request: RiskQueryRequest) {
    world.revision += 1;
    const {revision, calendar, assets, refused} = world;
    const items = request.analytics.map(({instance_id, analytic_code, parameters = {}}) => {
        const layer = instance_id as TrajectoryLayer;
        const sent = parameters as {window_days?: number; risk_free_annual_rate?: number};
        if (refused.includes(layer)) return {instance_id, analytic_code, status: 'unavailable', output: null, error: {code: 'data_unavailable', message: 'refused here'}};
        const head = {kind: analytic_code, window_days: sent.window_days ?? 91, step_weeks: 1, calendar_id: calendar, instants: [DAY]};
        const point = {x: revision, y: 0.1, x_err: 0.01, y_err: 0.1, window_return: 0};
        const body = {
            positions: {subjects: {'asset:1': {asset_id: 1, label: 'One', role: 'asset', points: {[DAY]: point}, absent: []}}},
            ratios: {subjects: {'asset:1': {points: {[DAY]: {sharpe: revision, sortino: 1, capital_market_line_slope: 0.5}}}}},
            benchmark: {subjects: {'asset:1': {points: {[DAY]: {beta: 1, correlation: 1, active_return: 0, tracking_error: 0, information_ratio: null}}}}},
            portfolio: {
                portfolio: {first_day: DAY, appears_on: DAY, longest_window_days: 91, points: {[DAY]: point}, absent: []},
                // `revision` is not of the schema: the join drops it, the cases read it on the answer as it came.
                subjects: Object.fromEntries(assets.map((assetId) => [`asset:${assetId}`, {asset_id: assetId, label: `Asset ${assetId}`, weights: {[DAY]: 0.5}, unvalued: [], revision}])),
                cash_weights: {[DAY]: 0},
                sold_weights: {[DAY]: 0},
            },
        }[layer];
        return {instance_id, analytic_code, status: 'ok', output: {...head, ...body}, metadata: {risk_free: sent.risk_free_annual_rate === undefined ? null : {annual_rate: sent.risk_free_annual_rate}}, warnings: []};
    });
    return {items};
}

/** Holds the next POSTs, one flight each, in the order they leave. */
function holdNext(count: number): Flight[] {
    return Array.from({length: count}, () => {
        let land!: () => void;
        let fail!: (error: Error) => void;
        const gate = new Promise<void>((resolve, reject) => {
            land = resolve;
            fail = reject;
        });
        queryApi.mockImplementationOnce(async (request: RiskQueryRequest) => {
            const answer = answerTo(request);
            await gate;
            return answer;
        });
        return {land, fail};
    });
}

/** The layers each POST asked, in the order of `LAYERS`: a repeated or an unknown one stays visible. */
function posts(): string[][] {
    const rank = (layer: string) => LAYERS.indexOf(layer as TrajectoryLayer);
    return (queryApi.mock.calls as [RiskQueryRequest][]).map(([request]) => request.analytics.map((analytic) => analytic.instance_id).sort((left, right) => rank(left) - rank(right)));
}

const sentRequest = (index: number) => (queryApi.mock.calls as [RiskQueryRequest][])[index][0];
const postsReach = (count: number) => vi.waitFor(() => expect(posts()).toHaveLength(count));

/** What a page would draw: the revisions on screen, whether they are old, and what is missing. */
function shown(question: TrajectoryQuestion) {
    const {tracks, stale, missing} = store.getTrajectorySnapshot(question);
    const point = tracks?.subjects['asset:1']?.points[DAY];
    return {positions: point?.x, ratios: point?.sharpe, stale, missing: [...missing]};
}

const portfolioRevision = (question: TrajectoryQuestion) => (store.getTrajectorySnapshot(question).results.portfolio?.output as unknown as {subjects: Record<string, {revision: number}>} | null)?.subjects['asset:1'].revision;
const commitTransaction = () => bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');

let user = 5000;

beforeAll(async () => {
    Object.defineProperty(globalThis, '$state', {configurable: true, value: <T>(value: T): T => value});
    store = await import('./trajectoryStore.svelte');
    ({transitionClientSession} = await import('$lib/stores/app/clientSession'));
    bus = await import('$lib/stores/portfolio/portfolioMutation');
});

beforeEach(() => {
    transitionClientSession(++user);
    store.invalidateTrajectory();
    world = {revision: 0, calendar: 'calendar-1', assets: [1, 2], refused: []};
    queryApi.mockReset().mockImplementation(async (request: RiskQueryRequest) => answerTo(request));
});

describe('what is asked', () => {
    it('asks every layer in one POST, each with what it reads', async () => {
        await store.queryTrajectory(ask({riskFreePercent: 2.5}));

        expect(posts()).toEqual([[...LAYERS]]);
        const request = sentRequest(0);
        expect(request).toMatchObject({scope: {kind: 'portfolio'}, date_range: {start: '2026-01-01', end: DAY}, target_currency: 'EUR', mode: 'historical'});
        const window = {window_days: 91, comparison_asset_id: 9};
        const rate = {risk_free_annual_rate: 0.025, target_annual_return: 0.025};
        expect(Object.fromEntries(request.analytics.map((analytic) => [analytic.instance_id, [analytic.analytic_code, analytic.parameters]]))).toEqual({
            positions: ['trajectory_positions', window],
            ratios: ['trajectory_ratios', {...window, ...rate}],
            benchmark: ['trajectory_benchmark', window],
            portfolio: ['trajectory_portfolio', {...window, ...rate}],
        });
    });

    it('sends no window for «Periodo», and no comparison without a benchmark', async () => {
        await store.queryTrajectory(ask({windowDays: null}));
        await store.queryTrajectory(ask({benchmarkId: null, layers: ['positions', 'ratios', 'portfolio']}));

        const keysOf = (index: number) => sentRequest(index).analytics.map((analytic) => Object.keys(analytic.parameters ?? {}).sort());
        const rate = ['risk_free_annual_rate', 'target_annual_return'];
        expect(posts()).toEqual([[...LAYERS], ['positions', 'ratios', 'portfolio']]);
        expect(new Set(keysOf(0).map(String))).toEqual(new Set([['comparison_asset_id'], ['comparison_asset_id', ...rate]].map(String)));
        expect(new Set(keysOf(1).map(String))).toEqual(new Set([['window_days'], [...rate, 'window_days']].map(String)));
    });

    it.each<[string, TrajectoryQuestion['scope'], TrajectoryQuestion['scope']]>([
        ['asset set', {kind: 'asset_set', asset_ids: [9, 3]}, {kind: 'asset_set', asset_ids: [3, 9]}],
        ['choice of brokers', {kind: 'portfolio', broker_ids: [9, 3]}, {kind: 'portfolio', broker_ids: [3, 9]}],
    ])('takes the same %s in another order as the same question', async (_case, first, second) => {
        await store.queryTrajectory(ask({scope: first, layers: WITHOUT_PORTFOLIO}));
        await store.queryTrajectory(ask({scope: second, layers: WITHOUT_PORTFOLIO}));

        expect(posts()).toHaveLength(1);
        expect(shown(ask({scope: second, layers: WITHOUT_PORTFOLIO}))).toMatchObject({positions: 1, missing: []});
    });
});

describe('one row of the plan each', () => {
    it('reading what is held, any number of times: no request, and the same tracks object', async () => {
        expect(store.getTrajectorySnapshot(QUESTION)).toEqual({tracks: null, results: {}, stale: false, missing: [...LAYERS]});
        expect(posts()).toEqual([]);

        const answer = await store.queryTrajectory(QUESTION);
        const {tracks} = store.getTrajectorySnapshot(QUESTION);
        for (let read = 0; read < 50; read += 1) expect(store.getTrajectorySnapshot(ask()).tracks).toBe(tracks);
        await store.queryTrajectory(ask());

        expect(posts()).toHaveLength(1);
        expect(tracks).not.toBeNull();
        expect(answer).toEqual(store.getTrajectorySnapshot(QUESTION));
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: false, missing: []});
    });

    it('a new window: every layer, once; a window already seen: nothing', async () => {
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(ask({windowDays: 182}));
        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(shown(ask({windowDays: 182}))).toMatchObject({positions: 2, stale: false});

        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(ask({windowDays: 182}));

        expect(posts()).toHaveLength(2);
        expect(shown(QUESTION)).toMatchObject({positions: 1, stale: false});
    });

    it('another rate: ratios and portfolio in one POST, beside the positions held; back to the first rate: nothing', async () => {
        await store.queryTrajectory(QUESTION);
        const dearer = ask({riskFreePercent: 3});
        expect(shown(dearer)).toEqual({positions: 1, ratios: undefined, stale: false, missing: ['ratios', 'portfolio']});

        await store.queryTrajectory(dearer);

        expect(posts()).toEqual([[...LAYERS], ['ratios', 'portfolio']]);
        expect(sentRequest(1).analytics.map((analytic) => (analytic.parameters as {risk_free_annual_rate: number}).risk_free_annual_rate)).toEqual([0.03, 0.03]);
        expect(shown(dearer)).toEqual({positions: 1, ratios: 2, stale: false, missing: []});
        expect(store.getTrajectorySnapshot(dearer).tracks?.subjects['asset:1'].points[DAY].line).toEqual({riskFreeRate: 0.03, slope: 0.5});

        await store.queryTrajectory(QUESTION);
        expect(posts()).toHaveLength(2);
        expect(shown(QUESTION)).toMatchObject({positions: 1, ratios: 1});
    });

    it('another benchmark: every layer, in one POST', async () => {
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(ask({benchmarkId: 8}));

        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(sentRequest(1).analytics.map((analytic) => (analytic.parameters as {comparison_asset_id: number}).comparison_asset_id)).toEqual([8, 8, 8, 8]);
    });

    it('a transaction on the same assets: the portfolio layer alone', async () => {
        await store.queryTrajectory(QUESTION);

        commitTransaction();
        expect(posts(), 'a mark asks nothing by itself').toHaveLength(1);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: true, missing: []});
        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], ['portfolio']]);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: false, missing: []});
        expect(portfolioRevision(QUESTION)).toBe(2);
        expect(store.getTrajectorySnapshot(QUESTION).tracks?.portfolio?.points[DAY].x, 'the tracks are joined again').toBe(2);
    });

    it.each<[string, Partial<World>]>([
        ['brings a new asset', {assets: [1, 2, 3], calendar: 'calendar-2'}],
        ['brings a new asset quoted on the same days', {assets: [1, 2, 3]}],
        ['closes a position', {assets: [1]}],
        ['moves the calendar', {calendar: 'calendar-2'}],
    ])('a transaction that %s: the portfolio layer, then every layer in one POST, with the old tracks shown meanwhile', async (_case, after) => {
        await store.queryTrajectory(QUESTION);
        Object.assign(world, after);
        commitTransaction();
        const [portfolioAlone, everything] = holdNext(2);
        const refreshed = store.queryTrajectory(QUESTION);
        const old = {positions: 1, ratios: 1, stale: true, missing: []};

        await postsReach(2);
        expect(shown(QUESTION)).toEqual(old);
        portfolioAlone.land();
        await postsReach(3);
        expect(shown(QUESTION)).toEqual(old);
        expect(portfolioRevision(QUESTION), 'an answer about other tracks is not kept beside the old ones').toBe(1);
        everything.land();

        expect((await refreshed)?.stale).toBe(false);
        expect(posts()).toEqual([[...LAYERS], ['portfolio'], [...LAYERS]]);
        expect(shown(QUESTION)).toEqual({positions: 3, ratios: 3, stale: false, missing: []});
        expect(portfolioRevision(QUESTION)).toBe(3);
        await store.queryTrajectory(QUESTION);
        expect(posts()).toHaveLength(3);
    });

    it.each<[string, () => void]>([
        ['a price', () => bus.notifyPortfolioMutation('POST', '/api/v1/assets/prices')],
        ['an exchange rate', () => bus.notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate')],
        ['«Aggiorna»', () => bus.requestPortfolioRefresh()],
        ['the price catch-up', () => bus.notifyPricesCaughtUp()],
    ])('%s: every layer in one POST, with the old tracks shown meanwhile', async (_case, signal) => {
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(ask({windowDays: 182}));

        signal();
        expect(posts(), 'a mark asks nothing by itself').toHaveLength(2);
        const [flight] = holdNext(1);
        const refreshed = store.queryTrajectory(QUESTION);
        await postsReach(3);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: true, missing: []});
        flight.land();
        await refreshed;

        expect(posts()[2]).toEqual([...LAYERS]);
        expect(shown(QUESTION)).toEqual({positions: 3, ratios: 3, stale: false, missing: []});
        expect(shown(ask({windowDays: 182})), 'the other window is as old, and still held').toMatchObject({positions: 2, stale: true});
    });

    it.each<[string, Partial<TrajectoryQuestion>]>([
        ['the next day', {dateStart: '2026-01-02', dateEnd: '2026-03-21'}],
        ['another period', {dateStart: '2025-03-20'}],
        ['another currency', {targetCurrency: 'USD'}],
        ['another scope', {scope: {kind: 'portfolio', broker_ids: [3]}}],
    ])('%s: every layer, once', async (_case, changes) => {
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(ask(changes));
        await store.queryTrajectory(ask(changes));

        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(shown(QUESTION)).toMatchObject({positions: 1, stale: false});
    });
});

describe('a transaction where nobody lists the holdings', () => {
    it('ages every layer of a portfolio asked without the portfolio layer: nobody else can tell a new asset', async () => {
        const question = ask({layers: WITHOUT_PORTFOLIO});
        await store.queryTrajectory(question);

        commitTransaction();
        expect(shown(question)).toMatchObject({positions: 1, stale: true});
        await store.queryTrajectory(question);

        expect(posts()).toEqual([[...WITHOUT_PORTFOLIO], [...WITHOUT_PORTFOLIO]]);
        expect(shown(question)).toMatchObject({positions: 2, stale: false});
    });

    it.each<[string, TrajectoryQuestion['scope']]>([
        ['a set of assets', {kind: 'asset_set', asset_ids: [1, 2]}],
        ['one asset', {kind: 'asset', asset_id: 1}],
    ])('leaves %s as it is, and a price ages it', async (_case, scope) => {
        const question = ask({scope, layers: WITHOUT_PORTFOLIO});
        await store.queryTrajectory(question);

        commitTransaction();
        await store.queryTrajectory(question);
        expect(posts()).toHaveLength(1);
        expect(shown(question)).toMatchObject({positions: 1, stale: false});

        bus.requestPortfolioRefresh();
        expect(shown(question).stale).toBe(true);
    });
});

describe('answers in flight', () => {
    const question = ask({layers: WITHOUT_PORTFOLIO});

    it('shares one POST between the same questions asked at once', async () => {
        const [flight] = holdNext(1);
        const both = Promise.all([store.queryTrajectory(question), store.queryTrajectory(ask({layers: WITHOUT_PORTFOLIO}))]);
        await postsReach(1);
        flight.land();

        for (const answer of await both) expect(answer).toMatchObject({stale: false, missing: []});
        expect(posts()).toHaveLength(1);
    });

    it.each([
        ['the first', [0, 1]],
        ['the second', [1, 0]],
    ])('asks the ratios alone when the rate changes while the positions travel, and both questions end whole, %s landing first', async (_case, order) => {
        const flights = holdNext(2);
        const dearer = ask({layers: WITHOUT_PORTFOLIO, riskFreePercent: 3});
        const both = Promise.all([store.queryTrajectory(question), store.queryTrajectory(dearer)]);
        await postsReach(2);
        for (const index of order) flights[index].land();

        const [first, second] = await both;

        expect(posts()).toEqual([[...WITHOUT_PORTFOLIO], ['ratios']]);
        const pointOf = (answer: typeof first) => answer?.tracks?.subjects['asset:1'].points[DAY];
        expect(pointOf(first)).toMatchObject({x: 1, sharpe: 1, beta: 1});
        expect(pointOf(second)).toMatchObject({x: 1, sharpe: 2, beta: 1});
        expect([first?.missing, second?.missing]).toEqual([[], []]);
    });

    it.each([
        ['the first', [0, 1]],
        ['the second', [1, 0]],
    ])('ends both questions whole on one calendar when the calendar moves between their POSTs, %s landing first', async (_case, order) => {
        const flights = holdNext(2);
        const dearer = ask({layers: WITHOUT_PORTFOLIO, riskFreePercent: 3});
        const cheaper = store.queryTrajectory(question);
        await postsReach(1);
        world.calendar = 'calendar-2';
        const both = Promise.all([cheaper, store.queryTrajectory(dearer)]);
        await postsReach(2);
        for (const index of order) flights[index].land();

        const [first, second] = await both;

        // The ratios came on days the positions do not have: everything again, once.
        expect(posts()).toEqual([[...WITHOUT_PORTFOLIO], ['ratios'], [...WITHOUT_PORTFOLIO]]);
        for (const answer of [first, second]) {
            const point = answer?.tracks?.subjects['asset:1'].points[DAY];
            expect(answer?.missing).toEqual([]);
            expect(point?.sharpe, 'positions and ratios of the same answer').toBe(point?.x);
        }
        expect(second?.tracks?.calendarId).toBe('calendar-2');
        expect(shown(dearer)).toEqual({positions: 3, ratios: 3, stale: false, missing: []});

        // The first rate was measured on the calendar that is gone: one more POST, for its ratios.
        expect(shown(question).stale).toBe(true);
        await store.queryTrajectory(question);
        expect(posts()[3]).toEqual(['ratios']);
        expect(shown(question)).toEqual({positions: 3, ratios: 4, stale: false, missing: []});
        expect(posts()).toHaveLength(4);
    });

    it('keeps an answer that was travelling when a price changed, as an old one: the next question asks again', async () => {
        const [flight] = holdNext(1);
        const travelling = store.queryTrajectory(question);
        await postsReach(1);
        store.markTrajectoryStale();
        flight.land();

        expect(await travelling).toMatchObject({stale: true, missing: []});
        expect(shown(question)).toMatchObject({positions: 1, stale: true});
        await store.queryTrajectory(question);

        expect(posts()).toEqual([[...WITHOUT_PORTFOLIO], [...WITHOUT_PORTFOLIO]]);
        expect(shown(question)).toMatchObject({positions: 2, stale: false});
    });

    it('does not hand a question asked after a mark to the POST that left before it, nor let the late answer win', async () => {
        const [before, after] = holdNext(2);
        const early = store.queryTrajectory(question);
        await postsReach(1);
        store.markTrajectoryStale('prices');
        const late = store.queryTrajectory(question);
        await postsReach(2);
        after.land();
        expect(await late).toMatchObject({stale: false});
        before.land();
        await early;

        expect(posts()).toHaveLength(2);
        expect(shown(question)).toMatchObject({positions: 2, ratios: 2, stale: false});
    });

    it('ages only the portfolio layer of an answer that was travelling when a transaction was saved', async () => {
        const [flight] = holdNext(1);
        const travelling = store.queryTrajectory(QUESTION);
        await postsReach(1);
        commitTransaction();
        flight.land();
        expect(await travelling).toMatchObject({stale: true});

        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], ['portfolio']]);
        expect(shown(QUESTION).stale).toBe(false);
    });
});

describe('answers that do not go together', () => {
    it('asks everything again when the new ratios come on another calendar than the positions held', async () => {
        await store.queryTrajectory(QUESTION);
        world.calendar = 'calendar-2';
        const dearer = ask({riskFreePercent: 3});
        const [ratiosAlone, everything] = holdNext(2);
        const refreshed = store.queryTrajectory(dearer);
        ratiosAlone.land();
        await postsReach(3);
        expect(shown(dearer), 'the positions held are of a calendar that is gone').toEqual({positions: 1, ratios: undefined, stale: true, missing: ['ratios', 'portfolio']});
        everything.land();
        await refreshed;

        expect(posts()).toEqual([[...LAYERS], ['ratios', 'portfolio'], [...LAYERS]]);
        expect(shown(dearer)).toEqual({positions: 3, ratios: 3, stale: false, missing: []});
        // The ratios of the first rate are of the old calendar too: kept as fresh, they would never join the new positions again.
        expect(shown(QUESTION).stale).toBe(true);
        await store.queryTrajectory(QUESTION);
        expect(shown(QUESTION)).toEqual({positions: 3, ratios: 4, stale: false, missing: []});
    });

    it('takes a whole answer as it is, even when its layers disagree: asking again would not end', async () => {
        queryApi.mockImplementation(async (request: RiskQueryRequest) => {
            const answer = answerTo(request);
            const ratios = answer.items.find((item) => item.instance_id === 'ratios');
            if (ratios?.output) ratios.output.calendar_id = `calendar of revision ${world.revision}`;
            return answer;
        });

        const answer = await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(QUESTION);

        expect(posts()).toHaveLength(1);
        expect(answer).toMatchObject({stale: false, missing: []});
        expect(shown(QUESTION), 'the ratios of another calendar are not joined').toMatchObject({positions: 1, ratios: undefined});
    });

    it('stops at two POSTs when the server moves its calendar at every answer', async () => {
        await store.queryTrajectory(QUESTION);
        queryApi.mockImplementation(async (request: RiskQueryRequest) => {
            world.calendar = `calendar of revision ${world.revision + 1}`;
            return answerTo(request);
        });
        commitTransaction();

        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], ['portfolio'], [...LAYERS]]);
        expect(shown(QUESTION)).toMatchObject({positions: 3, stale: false});
    });
});

describe('a refused layer', () => {
    it.each<[string, TrajectoryLayer[]]>([
        ['the portfolio layer', ['portfolio']],
        ['every layer', [...LAYERS]],
    ])('at the first purchase, when %s was refused so far: everything is asked again, once', async (_case, refused) => {
        Object.assign(world, {refused, assets: []});
        await store.queryTrajectory(QUESTION);

        // A transaction that buys nothing: still refused, and nothing starts again.
        commitTransaction();
        await store.queryTrajectory(QUESTION);
        expect(posts()).toEqual([[...LAYERS], ['portfolio']]);

        Object.assign(world, {refused: [], assets: [1]});
        commitTransaction();
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(QUESTION);

        expect(posts().slice(2)).toEqual([['portfolio'], [...LAYERS]]);
        expect(shown(QUESTION)).toEqual({positions: 4, ratios: 4, stale: false, missing: []});
        expect(portfolioRevision(QUESTION)).toBe(4);
    });

    it('is an answer: neither missing nor asked again, until something changes', async () => {
        world.refused = ['ratios'];
        await store.queryTrajectory(QUESTION);
        await store.queryTrajectory(QUESTION);

        expect(posts()).toHaveLength(1);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: undefined, stale: false, missing: []});
        expect(store.getTrajectorySnapshot(QUESTION).results.ratios).toMatchObject({status: 'unavailable', output: null});

        world.refused = [];
        store.markTrajectoryStale();
        await store.queryTrajectory(QUESTION);
        expect(shown(QUESTION)).toEqual({positions: 2, ratios: 2, stale: false, missing: []});
    });

    it('is no other calendar: a partial answer that holds one makes nothing start again', async () => {
        await store.queryTrajectory(QUESTION);
        world.refused = ['ratios', 'portfolio'];
        const dearer = ask({riskFreePercent: 3});
        await store.queryTrajectory(dearer);
        commitTransaction();
        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], ['ratios', 'portfolio'], ['portfolio']]);
        expect(shown(dearer)).toMatchObject({positions: 1, ratios: undefined, missing: []});
    });

    it('leaves no tracks when it is the positions and no portfolio layer is asked, and is not asked again', async () => {
        world.refused = ['positions'];
        const without = ask({layers: WITHOUT_PORTFOLIO});
        await store.queryTrajectory(without);
        await store.queryTrajectory(without);

        expect(posts()).toHaveLength(1);
        expect(store.getTrajectorySnapshot(without)).toMatchObject({tracks: null, stale: false, missing: []});
    });

    it('leaves the portfolio alone when it is the positions, and joins it again when it answers anew', async () => {
        world.refused = ['positions'];
        await store.queryTrajectory(QUESTION);
        expect(store.getTrajectorySnapshot(QUESTION).tracks).toMatchObject({subjects: {}, portfolio: {points: {[DAY]: {x: 1}}}});

        commitTransaction();
        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], ['portfolio']]);
        expect(store.getTrajectorySnapshot(QUESTION).tracks).toMatchObject({subjects: {}, portfolio: {points: {[DAY]: {x: 2}}}});
    });
});

describe('a POST that fails', () => {
    const offline = new Error('offline');

    it('leaves what is held on screen, and the next question asks again', async () => {
        await store.queryTrajectory(QUESTION);
        store.markTrajectoryStale();
        queryApi.mockRejectedValueOnce(offline);

        await expect(store.queryTrajectory(QUESTION)).rejects.toBe(offline);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: true, missing: []});
        await store.queryTrajectory(QUESTION);

        expect(posts()).toHaveLength(3);
        expect(shown(QUESTION)).toMatchObject({positions: 2, stale: false});
    });

    it.each<[string, () => Promise<unknown>]>([
        [
            'a mark',
            () => {
                store.markTrajectoryStale();
                return store.queryTrajectory(QUESTION);
            },
        ],
        ['force', () => store.queryTrajectory(QUESTION, true)],
    ])('with nothing held rejects the same question again without asking, until %s', async (_case, retry) => {
        queryApi.mockRejectedValueOnce(offline);
        const both = [store.queryTrajectory(QUESTION), store.queryTrajectory(QUESTION)];
        for (const question of both) await expect(question).rejects.toBe(offline);
        await expect(store.queryTrajectory(QUESTION)).rejects.toBe(offline);
        expect(posts()).toHaveLength(1);
        expect(shown(QUESTION)).toEqual({positions: undefined, ratios: undefined, stale: false, missing: [...LAYERS]});

        await retry();

        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(shown(QUESTION)).toMatchObject({positions: 1, stale: false, missing: []});
        await store.queryTrajectory(QUESTION);
        expect(posts(), 'the failure is forgotten with the answer').toHaveLength(2);
    });

    it('for a new rate keeps the positions on screen, and does not touch the first rate', async () => {
        await store.queryTrajectory(QUESTION);
        const dearer = ask({riskFreePercent: 3});
        queryApi.mockRejectedValueOnce(offline);

        await expect(store.queryTrajectory(dearer)).rejects.toBe(offline);
        await expect(store.queryTrajectory(dearer)).rejects.toBe(offline);
        await store.queryTrajectory(QUESTION);

        expect(posts()).toHaveLength(2);
        expect(shown(dearer)).toEqual({positions: 1, ratios: undefined, stale: false, missing: ['ratios', 'portfolio']});
    });

    it('is remembered by the whole question: another rate is asked, and the first one still is not, until a mark', async () => {
        queryApi.mockRejectedValueOnce(offline);
        await expect(store.queryTrajectory(QUESTION)).rejects.toBe(offline);

        const dearer = ask({riskFreePercent: 3});
        await store.queryTrajectory(dearer);
        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(shown(dearer)).toEqual({positions: 1, ratios: 1, stale: false, missing: []});

        // The positions are held now, the ratios of the first rate are not.
        await expect(store.queryTrajectory(QUESTION)).rejects.toBe(offline);
        expect(posts()).toHaveLength(2);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: undefined, stale: false, missing: ['ratios', 'portfolio']});

        store.markTrajectoryStale('holdings');
        await store.queryTrajectory(QUESTION);
        expect(posts().slice(2)).toEqual([['ratios', 'portfolio']]);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 2, stale: false, missing: []});
    });

    it('while everything is asked again leaves the old tracks, and a later question ends whole', async () => {
        await store.queryTrajectory(QUESTION);
        world.assets = [1, 2, 3];
        commitTransaction();
        const [portfolioAlone, everything] = holdNext(2);
        const refreshed = store.queryTrajectory(QUESTION);
        portfolioAlone.land();
        everything.fail(offline);

        await expect(refreshed).rejects.toBe(offline);
        expect(shown(QUESTION)).toEqual({positions: 1, ratios: 1, stale: true, missing: []});
        await store.queryTrajectory(QUESTION);

        const {positions, ratios, stale} = shown(QUESTION);
        expect([positions === ratios, Number(positions) > 3, stale]).toEqual([true, true, false]);
    });
});

it('force asks every layer again, fresh as they are', async () => {
    await store.queryTrajectory(QUESTION);
    await store.queryTrajectory(QUESTION, true);

    expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
    expect(shown(QUESTION)).toMatchObject({positions: 2, ratios: 2, stale: false});
});

it.each([
    ['nothing is held', false],
    ['fresh tracks are held', true],
])('force joins the same question already on its way when %s: one POST', async (_case, held) => {
    if (held) await store.queryTrajectory(QUESTION);
    const before = posts().length;
    const [flight] = holdNext(1);
    const first = store.queryTrajectory(QUESTION, held);
    await postsReach(before + 1);
    const forced = store.queryTrajectory(QUESTION, true);
    flight.land();

    expect(await forced).toEqual(await first);
    expect(posts()).toHaveLength(before + 1);
    expect(shown(QUESTION)).toEqual({positions: before + 1, ratios: before + 1, stale: false, missing: []});
});

describe('another session', () => {
    const NOTHING = {tracks: null, results: {}, stale: false, missing: [...LAYERS]};

    it.each<[string, () => void]>([
        ['the account changes', () => transitionClientSession(++user)],
        ['the memory is emptied', () => store.invalidateTrajectory()],
    ])('discards what is travelling when %s: null, and nothing is kept', async (_case, leave) => {
        const [lands, fails, current] = holdNext(3);
        const first = store.queryTrajectory(QUESTION);
        const second = store.queryTrajectory(ask({windowDays: 182}));
        await postsReach(2);

        leave();
        const asked = store.queryTrajectory(QUESTION);
        await postsReach(3);
        lands.land();
        fails.fail(new Error('too late'));

        expect([await first, await second]).toEqual([null, null]);
        expect(store.getTrajectorySnapshot(QUESTION)).toEqual(NOTHING);
        expect(store.getTrajectorySnapshot(ask({windowDays: 182}))).toEqual(NOTHING);
        current.land();
        expect(await asked).toMatchObject({stale: false, missing: []});
        expect(shown(QUESTION)).toMatchObject({positions: 3});
    });

    it('discards the second POST too, when the account changes after the first one landed', async () => {
        await store.queryTrajectory(QUESTION);
        world.assets = [1, 2, 3];
        commitTransaction();
        const [portfolioAlone, everything] = holdNext(2);
        const refreshed = store.queryTrajectory(QUESTION);
        portfolioAlone.land();
        await postsReach(3);
        transitionClientSession(++user);
        everything.land();

        expect(await refreshed).toBeNull();
        expect(store.getTrajectorySnapshot(QUESTION)).toEqual(NOTHING);
    });

    it('shows one user nothing of the other, and forgets the first one', async () => {
        const first = user;
        await store.queryTrajectory(QUESTION);
        transitionClientSession(++user);

        expect(store.getTrajectorySnapshot(QUESTION)).toEqual(NOTHING);
        await store.queryTrajectory(QUESTION);

        expect(posts()).toEqual([[...LAYERS], [...LAYERS]]);
        expect(shown(QUESTION)).toMatchObject({positions: 2});
        transitionClientSession(first);
        expect(store.getTrajectorySnapshot(QUESTION)).toEqual(NOTHING);
    });

    it('gives an answer asked before the account was known to nobody', async () => {
        // The first identity of a page resets no memory, because there is no session to leave: only the key keeps the two apart.
        vi.resetModules();
        try {
            const fresh = await import('./trajectoryStore.svelte');
            const session = await import('$lib/stores/app/clientSession');
            await fresh.queryTrajectory(QUESTION);
            expect(fresh.getTrajectorySnapshot(QUESTION).tracks, 'premise: held while nobody is known').not.toBeNull();

            session.transitionClientSession(++user);

            expect(fresh.getTrajectorySnapshot(QUESTION)).toEqual(NOTHING);
        } finally {
            vi.resetModules();
        }
    });
});
