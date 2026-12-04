/**
 * Tests for the positions-series controller (Y5-2, #48): the request it builds, when it asks again, and which answer it keeps.
 */
import {get} from 'svelte/store';
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {buildPositionsSeriesQuery, createPositionsSeriesController, positionsSeriesScopeKey, type PositionsSeriesScope} from './positionsSeriesController';
import type {PositionKey, PositionsSeriesResponse} from './positionsSeries';

vi.mock('$lib/api', () => ({zodiosApi: {get_positions_series_api_v1_portfolio_positions_series_post: vi.fn()}}));

const scope: PositionsSeriesScope = {brokerIds: [2, 1], start: '2026-01-01', end: '2026-06-30', currency: 'EUR', ready: true, version: 0};
const key = (asset_id: number, broker_id: number | null = null): PositionKey => ({asset_id, broker_id});
const answer = (currency = 'EUR'): PositionsSeriesResponse => ({currency, date_from: '2026-01-01', date_to: '2026-06-30', range: {start: '2026-01-01', end: '2026-06-30'}, series: [], missing_fx_pairs: []});

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason?: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

// What the controller was answered is kept for the session: a case starts in a session of its own.
let session = 0;
beforeEach(() => {
    transitionClientSession(`positions-series-case-${++session}`);
});

describe('buildPositionsSeriesQuery', () => {
    it('carries the report scope and the positions, a null broker for the asset summed over the brokers', () => {
        expect(buildPositionsSeriesQuery([key(7), key(8, 2)], scope)).toEqual({
            positions: [
                {asset_id: 7, broker_id: null},
                {asset_id: 8, broker_id: 2},
            ],
            broker_ids: [2, 1],
            date_range: {start: '2026-01-01', end: '2026-06-30'},
            target_currency: 'EUR',
        });
    });

    it('leaves out what the scope does not say: no brokers, no period, no currency', () => {
        expect(buildPositionsSeriesQuery([key(7)], {ready: true})).toEqual({positions: [{asset_id: 7, broker_id: null}]});
    });

    it('counts the brokers whole when the page does (MF6-3, D4), and says nothing otherwise', () => {
        expect(buildPositionsSeriesQuery([key(7)], {ready: true, fullShare: true}).apply_ownership_share).toBe(false);
        expect(buildPositionsSeriesQuery([key(7)], {ready: true}).apply_ownership_share).toBeUndefined();
        expect(positionsSeriesScopeKey({ready: true, fullShare: true})).not.toBe(positionsSeriesScopeKey({ready: true}));
    });

    it('sends an open end of the period as the start alone', () => {
        expect(buildPositionsSeriesQuery([key(7)], {ready: true, start: 'min'}).date_range).toEqual({start: 'min'});
    });
});

describe('positionsSeriesScopeKey', () => {
    it('does not depend on the order of the brokers, and follows the version', () => {
        expect(positionsSeriesScopeKey({...scope, brokerIds: [1, 2]})).toBe(positionsSeriesScopeKey(scope));
        expect(positionsSeriesScopeKey({...scope, version: 1})).not.toBe(positionsSeriesScopeKey(scope));
    });
});

describe('createPositionsSeriesController', () => {
    it('asks for the ticked positions and keeps the answer', async () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        expect(get(controller).loading).toBe(true);
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
        expect(fetcher).toHaveBeenCalledTimes(1);
        expect(get(controller).response?.currency).toBe('EUR');
        expect(get(controller).failed).toBe(false);
    });

    it('does not ask while the page cannot ask yet', () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], {...scope, ready: false});
        expect(fetcher).not.toHaveBeenCalled();
        expect(get(controller).loading).toBe(false);
    });

    it('does not ask again for a subset of what it already asked, nor twice while the first is in flight', async () => {
        const first = deferred<PositionsSeriesResponse>();
        const fetcher = vi.fn().mockReturnValueOnce(first.promise);
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7), key(8)], scope);
        controller.request([key(7), key(8)], scope);
        controller.request([key(8)], scope);
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(1);
        first.resolve(answer());
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
    });

    it('asks again, with the whole selection, when a position is added', async () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
        controller.request([key(7), key(9)], scope);
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(fetcher.mock.calls[1][0].positions).toEqual([
            {asset_id: 7, broker_id: null},
            {asset_id: 9, broker_id: null},
        ]);
    });

    it('asks again for the same selection when the scope changes, and not before', async () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(1);
        controller.sync({...scope, currency: 'USD'});
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(fetcher.mock.calls[1][0].target_currency).toBe('USD');
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
    });

    it('does nothing on a scope change when nothing is ticked', () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.sync({...scope, currency: 'USD'});
        expect(fetcher).not.toHaveBeenCalled();
    });

    it('keeps the newest answer when an older one lands late', async () => {
        const older = deferred<PositionsSeriesResponse>();
        const newer = deferred<PositionsSeriesResponse>();
        const fetcher = vi.fn().mockReturnValueOnce(older.promise).mockReturnValueOnce(newer.promise);
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        controller.request([key(7), key(8)], scope);
        newer.resolve(answer('USD'));
        await vi.waitFor(() => expect(get(controller).response?.currency).toBe('USD'));
        older.resolve(answer('GBP'));
        await Promise.resolve();
        await Promise.resolve();
        expect(get(controller).response?.currency).toBe('USD');
        expect(get(controller).loading).toBe(false);
    });

    it('flags a failure, keeps the last answer, and asks again with the next tick or scope change', async () => {
        const fetcher = vi.fn().mockResolvedValueOnce(answer('EUR')).mockRejectedValueOnce(new Error('boom')).mockResolvedValueOnce(answer('USD'));
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await vi.waitFor(() => expect(get(controller).loading).toBe(false));
        controller.request([key(7), key(8)], scope);
        await vi.waitFor(() => expect(get(controller).failed).toBe(true));
        expect(get(controller).loading).toBe(false);
        expect(get(controller).response?.currency).toBe('EUR');
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(3);
        await vi.waitFor(() => expect(get(controller).failed).toBe(false));
        expect(get(controller).response?.currency).toBe('USD');
    });

    it('drops an answer that lands after dispose', async () => {
        const late = deferred<PositionsSeriesResponse>();
        const controller = createPositionsSeriesController(vi.fn().mockReturnValue(late.promise));
        controller.request([key(7)], scope);
        controller.dispose();
        late.resolve(answer());
        await Promise.resolve();
        await Promise.resolve();
        expect(get(controller).response).toBeNull();
    });
});

describe('the series kept for the session (PERF-4, point 15)', () => {
    const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

    /** A page that asked these positions, got `currency` and left. */
    async function pageThatAsked(keys: PositionKey[], currency = 'EUR', asked: PositionsSeriesScope = scope) {
        const controller = createPositionsSeriesController(vi.fn().mockResolvedValue(answer(currency)));
        controller.request(keys, asked);
        await settle();
        controller.dispose();
    }

    it('draws what an earlier page was answered, and asks nothing', async () => {
        await pageThatAsked([key(7), key(8)], 'USD');
        const fetcher = vi.fn().mockResolvedValue(answer('GBP'));
        const controller = createPositionsSeriesController(fetcher);
        controller.sync(scope);
        controller.request([key(8)], scope);
        expect(get(controller).response?.currency).toBe('USD');
        expect(get(controller).loading).toBe(false);
        expect(fetcher).not.toHaveBeenCalled();
    });

    it('asks for a position the kept answer lacks, and for another scope', async () => {
        await pageThatAsked([key(7)]);
        const fetcher = vi.fn().mockResolvedValue(answer('USD'));
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7), key(9)], scope);
        expect(fetcher).toHaveBeenCalledTimes(1);
        expect(get(controller).loading).toBe(true);
        await settle();
        controller.request([key(7)], {...scope, fullShare: true});
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(get(controller).loading).toBe(true);
    });

    it('goes back to a scope it has seen without asking it again', async () => {
        const fetcher = vi.fn().mockResolvedValueOnce(answer('EUR')).mockResolvedValueOnce(answer('USD'));
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await settle();
        controller.sync({...scope, currency: 'USD'});
        await settle();
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(get(controller).response?.currency).toBe('EUR');
        expect(get(controller).loading).toBe(false);
    });

    it('drops the answer of the scope left behind when the page goes back before it lands', async () => {
        const other = deferred<PositionsSeriesResponse>();
        const fetcher = vi.fn().mockResolvedValueOnce(answer('EUR')).mockReturnValueOnce(other.promise);
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await settle();
        controller.sync({...scope, currency: 'USD'});
        controller.sync(scope);
        other.resolve(answer('USD'));
        await settle();
        expect(get(controller).response?.currency).toBe('EUR');
        expect(get(controller).loading).toBe(false);
    });

    it.each([
        ['«Aggiorna»', () => requestPortfolioRefresh()],
        ['a price catch-up', () => notifyPricesCaughtUp()],
        ['a write', () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')],
    ])('after %s draws the kept lines at once and reads them again behind them', async (_name, signal) => {
        await pageThatAsked([key(7)], 'EUR');
        signal();
        const again = deferred<PositionsSeriesResponse>();
        const fetcher = vi.fn().mockReturnValue(again.promise);
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        controller.sync(scope);
        expect(get(controller).response?.currency).toBe('EUR');
        expect(get(controller).loading, 'the lines stay: no skeleton').toBe(false);
        expect(fetcher).toHaveBeenCalledTimes(1);
        again.resolve(answer('USD'));
        await settle();
        expect(get(controller).response?.currency).toBe('USD');
    });

    it('does not read again on the same page just because a signal passed: unticking asks nothing', async () => {
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7), key(8)], scope);
        await settle();
        notifyPricesCaughtUp();
        controller.request([key(7)], scope);
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(1);
    });

    it('asks again when the page asks its figures again, with the lines still on screen', async () => {
        const again = deferred<PositionsSeriesResponse>();
        const fetcher = vi.fn().mockResolvedValueOnce(answer('EUR')).mockReturnValueOnce(again.promise);
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await settle();
        controller.sync({...scope, version: 1});
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(get(controller).loading).toBe(false);
        expect(get(controller).response?.currency).toBe('EUR');
        again.resolve(answer('USD'));
        await settle();
        expect(get(controller).response?.currency).toBe('USD');
    });

    it('keeps the lines, says nothing and asks again at the next call when the reading behind them fails', async () => {
        await pageThatAsked([key(7)], 'EUR');
        requestPortfolioRefresh();
        const fetcher = vi.fn().mockRejectedValueOnce(new Error('boom')).mockResolvedValueOnce(answer('USD'));
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        await settle();
        expect(get(controller).response?.currency).toBe('EUR');
        expect(get(controller).failed).toBe(false);
        expect(get(controller).loading).toBe(false);
        controller.sync(scope);
        expect(fetcher).toHaveBeenCalledTimes(2);
        await settle();
        expect(get(controller).response?.currency).toBe('USD');
    });

    it('does not take as current an answer that a signal overtook on its way, even when it lands after the page left', async () => {
        const slow = deferred<PositionsSeriesResponse>();
        const first = createPositionsSeriesController(vi.fn().mockReturnValue(slow.promise));
        first.request([key(7)], scope);
        notifyPricesCaughtUp();
        first.dispose();
        slow.resolve(answer('EUR'));
        await settle();
        const fetcher = vi.fn().mockResolvedValue(answer('USD'));
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        expect(get(controller).response?.currency).toBe('EUR');
        expect(fetcher).toHaveBeenCalledTimes(1);
    });

    it('does not let an older answer replace a newer one in what it keeps', async () => {
        const older = deferred<PositionsSeriesResponse>();
        const newer = deferred<PositionsSeriesResponse>();
        const first = createPositionsSeriesController(vi.fn().mockReturnValueOnce(older.promise).mockReturnValueOnce(newer.promise));
        first.request([key(7)], scope);
        first.request([key(7), key(8)], scope);
        newer.resolve(answer('USD'));
        await settle();
        older.resolve(answer('GBP'));
        await settle();
        const controller = createPositionsSeriesController(vi.fn().mockResolvedValue(answer()));
        controller.request([key(7), key(8)], scope);
        expect(get(controller).response?.currency).toBe('USD');
    });

    it('forgets everything when the session changes, an answer still on its way included', async () => {
        await pageThatAsked([key(7)]);
        const slow = deferred<PositionsSeriesResponse>();
        const leaving = createPositionsSeriesController(vi.fn().mockReturnValue(slow.promise));
        leaving.request([key(9)], scope);
        transitionClientSession(`positions-series-other-${session}`);
        slow.resolve(answer());
        await settle();
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], scope);
        expect(get(controller).response).toBeNull();
        controller.request([key(9)], scope);
        expect(fetcher).toHaveBeenCalledTimes(2);
        expect(get(controller).response).toBeNull();
    });

    it('does not carry an open-ended period over to another day', async () => {
        vi.useFakeTimers({toFake: ['Date']});
        try {
            vi.setSystemTime(new Date('2026-03-10T12:00:00'));
            const open: PositionsSeriesScope = {start: '2026-01-01', ready: true};
            await pageThatAsked([key(7)], 'EUR', open);
            vi.setSystemTime(new Date('2026-03-11T12:00:00'));
            const fetcher = vi.fn().mockResolvedValue(answer());
            createPositionsSeriesController(fetcher).request([key(7)], open);
            expect(fetcher).toHaveBeenCalledTimes(1);
        } finally {
            vi.useRealTimers();
        }
    });

    it('keeps a bounded number of scopes, the oldest leaving first', async () => {
        const month = (index: number): PositionsSeriesScope => ({...scope, start: `20${String(10 + index)}-01-01`});
        for (let index = 0; index < 25; index += 1) await pageThatAsked([key(7)], 'EUR', month(index));
        const fetcher = vi.fn().mockResolvedValue(answer());
        const controller = createPositionsSeriesController(fetcher);
        controller.request([key(7)], month(24));
        expect(fetcher).not.toHaveBeenCalled();
        controller.request([key(7)], month(0));
        expect(fetcher).toHaveBeenCalledTimes(1);
    });
});
