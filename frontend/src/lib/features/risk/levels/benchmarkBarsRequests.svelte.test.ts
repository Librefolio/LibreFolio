/**
 * The memory of the yearly bars (TJ-F7, B38). Invented figures.
 *
 * The bars are the whole life of the portfolio, so their memory is by perimeter and currency, not by period: a period
 * change asks nothing, a benchmark is asked once, alone once the portfolio is held, and a write marks the answers old
 * without forgetting them.
 *
 * THE SERVER here answers `yearly_returns` for any question; the request goes through the real `riskStore`, whose marks
 * say what is old.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const queryApi = vi.hoisted(() => vi.fn<(request: RiskQueryRequest) => Promise<unknown>>());

vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/api')>();
    return {...actual, zodiosApi: {...(actual.zodiosApi as unknown as Record<string, unknown>), query_risk_api_v1_risk_query_post: queryApi}};
});

import type {RiskQueryRequest} from '$lib/features/risk/riskRequest';
import type {BarsQuestion} from './benchmarkBarsRequests.svelte';

let memory: typeof import('./benchmarkBarsRequests.svelte');
let transitionClientSession: typeof import('$lib/stores/app/clientSession').transitionClientSession;
let bus: typeof import('$lib/stores/portfolio/portfolioMutation');

const PORTFOLIO_YEARS = [{year: 2025, start_date: '2025-03-01', end_date: '2025-12-31', period_return: 0.05, complete: false}];

/** Benchmark 13 has no price inside the portfolio's life. */
function answerTo(request: RiskQueryRequest) {
    const [{instance_id, analytic_code, parameters = {}}] = request.analytics;
    const sent = parameters as {benchmark_asset_ids: number[]; include_portfolio: boolean};
    const benchmarks = sent.benchmark_asset_ids.map((assetId) => (assetId === 13 ? {asset_id: assetId, years: [], unavailable_reason: 'missing_price'} : {asset_id: assetId, years: [{...PORTFOLIO_YEARS[0], period_return: assetId / 100}], unavailable_reason: null}));
    return {items: [{instance_id, analytic_code, status: 'ok', output: {kind: 'yearly_returns', portfolio_years: sent.include_portfolio ? PORTFOLIO_YEARS : [], benchmarks}, warnings: []}]};
}

const QUESTION: BarsQuestion = {scope: {kind: 'portfolio'}, currency: 'EUR', start: '2026-01-01', end: '2026-03-20'};
const ask = (changes: Partial<BarsQuestion> = {}): BarsQuestion => ({...QUESTION, ...changes});

/** What the server was asked, request by request. */
function asked() {
    return queryApi.mock.calls.map(([request]) => {
        const sent = request.analytics[0].parameters as {benchmark_asset_ids: number[]; include_portfolio: boolean};
        return {portfolio: sent.include_portfolio, ids: sent.benchmark_asset_ids, start: request.date_range.start, end: request.date_range.end, code: request.analytics[0].analytic_code, mode: request.mode};
    });
}

beforeAll(async () => {
    memory = await import('./benchmarkBarsRequests.svelte');
    ({transitionClientSession} = await import('$lib/stores/app/clientSession'));
    bus = await import('$lib/stores/portfolio/portfolioMutation');
});

let user = 0;

beforeEach(() => {
    queryApi.mockReset();
    queryApi.mockImplementation(async (request: RiskQueryRequest) => answerTo(request));
    // A new session forgets everything, the risk cache too.
    user += 1;
    transitionClientSession(user);
});

describe('the memory of the yearly bars', () => {
    it('asks the portfolio and the lit benchmarks in one request, and the same question asks nothing', async () => {
        await memory.queryBars(ask(), [9, 7]);
        await memory.queryBars(ask(), [7, 9]);

        expect(asked()).toEqual([{portfolio: true, ids: [7, 9], start: '2026-01-01', end: '2026-03-20', code: 'yearly_returns', mode: 'historical'}]);
        const held = memory.getBarsSnapshot(ask(), [7, 9]);
        expect(held.portfolio?.map((item) => item.periodReturn)).toEqual([0.05]);
        expect(held.benchmarks.get(9)?.years.map((item) => item.periodReturn)).toEqual([0.09]);
        expect(held.stale).toBe(false);
    });

    it('asks nothing when only the period moves, and a benchmark lit later alone', async () => {
        await memory.queryBars(ask(), [7]);
        await memory.queryBars(ask({start: '2020-01-01'}), [7]);
        await memory.queryBars(ask({start: '2020-01-01'}), [7, 13]);

        expect(asked().map(({portfolio, ids, start}) => [portfolio, ids, start])).toEqual([
            [true, [7], '2026-01-01'],
            [false, [13], '2020-01-01'],
        ]);
        expect(memory.getBarsSnapshot(ask(), [13]).benchmarks.get(13)).toEqual({years: [], reason: 'missing_price'});
    });

    it('does not ask twice what is still on its way', async () => {
        let land!: () => void;
        const gate = new Promise<void>((resolve) => (land = resolve));
        queryApi.mockImplementationOnce(async (request: RiskQueryRequest) => {
            await gate;
            return answerTo(request);
        });

        const first = memory.queryBars(ask(), [7]);
        const second = memory.queryBars(ask(), [7, 9]);
        land();
        await Promise.all([first, second]);

        expect(asked().map(({portfolio, ids}) => [portfolio, ids])).toEqual([
            [true, [7]],
            [false, [9]],
        ]);
    });

    it('keeps what a write made old, and asks it again at the next question', async () => {
        await memory.queryBars(ask(), [7]);
        bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');

        const held = memory.getBarsSnapshot(ask(), [7]);
        expect(held.stale).toBe(true);
        expect(held.portfolio, 'old, not gone').not.toBeNull();

        await memory.queryBars(ask(), [7]);
        expect(asked().map(({portfolio, ids}) => [portfolio, ids])).toEqual([
            [true, [7]],
            [true, [7]],
        ]);
        expect(memory.getBarsSnapshot(ask(), [7]).stale).toBe(false);
    });

    it('asks anew for another currency or perimeter, and forgets everything with the session', async () => {
        await memory.queryBars(ask(), [7]);
        await memory.queryBars(ask({currency: 'USD'}), [7]);
        await memory.queryBars(ask({scope: {kind: 'portfolio', broker_ids: [3]}}), [7]);
        expect(asked()).toHaveLength(3);

        transitionClientSession((user += 1));
        expect(memory.getBarsSnapshot(ask(), [7]).portfolio).toBeNull();
    });

    it('keeps what it holds when the engine refuses a question asked again', async () => {
        await memory.queryBars(ask(), [7]);
        bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        queryApi.mockResolvedValueOnce({items: [{instance_id: 'bars', analytic_code: 'yearly_returns', status: 'unavailable', output: null, warnings: []}]});

        await expect(memory.queryBars(ask(), [7])).rejects.toThrow();
        expect(memory.getBarsSnapshot(ask(), [7]).portfolio?.map((item) => item.periodReturn)).toEqual([0.05]);
        expect(memory.getBarsSnapshot(ask(), [7]).benchmarks.get(7)?.years).toHaveLength(1);
    });

    it('asks more than twenty benchmarks in requests of twenty at most, the portfolio once', async () => {
        const ids = Array.from({length: 23}, (_, index) => 100 + index);

        await memory.queryBars(ask(), ids);

        expect(asked().map(({portfolio, ids: sent}) => [portfolio, sent.length])).toEqual([
            [true, 20],
            [false, 3],
        ]);
        expect(memory.getBarsSnapshot(ask(), ids).benchmarks.size).toBe(23);
    });

    it('sends the instance the engine’s shape names', async () => {
        await memory.queryBars(ask(), []);

        expect(queryApi.mock.calls[0][0].analytics[0].instance_id).toBe('bars');
    });

    it('rejects a failed question and holds nothing of it', async () => {
        queryApi.mockRejectedValueOnce(new Error('down'));

        await expect(memory.queryBars(ask(), [7])).rejects.toThrow('down');
        expect(memory.getBarsSnapshot(ask(), [7]).portfolio).toBeNull();
    });
});
