/**
 * Unit tests for assetPriceStoreRegistry — the cache of price stores, one per asset and currency.
 * zodiosApi is mocked so no real network calls are made.
 *
 * The block about a price catch-up (Z-14): the registry listens to the portfolio bus from its import, and
 * `notifyPricesCaughtUp()` (`{kind: 'prices'}`) makes every cached range stale. It is driven through the real bus,
 * never through a helper exported for the test (N58), and read back through the live loader of those stores,
 * `ensureComparisonSeries`.
 *
 * The last block (N64): the generation each store carries comes through the registry with no change of its own.
 * A cache of signal answers files an answer with the generations of the price stores it was drawn over, so the
 * registry's operations must move them exactly where the prices may have changed: `invalidateAssetPriceStore(id)` for
 * every currency of that asset and no other, and the bus's `{kind: 'prices'}` for every store.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

// vi.mock is hoisted by Vitest — the factory runs before any imports below
vi.mock('$lib/api', () => ({
    zodiosApi: {
        query_prices_bulk_api_v1_assets_prices_query_post: vi.fn(),
    },
}));

import {zodiosApi} from '$lib/api';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ensureComparisonSeries} from '$lib/features/signals/comparisonSeries';
import {getAssetPriceStore, invalidateAssetPriceStore, apiPricesToAssetPricePoints} from '../assetPriceStoreRegistry';

const mockQuery = vi.mocked(zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post);

beforeEach(() => {
    // Clear all stores between tests by invalidating known test assets
    invalidateAssetPriceStore(1);
    mockQuery.mockReset();
});

describe('invalidateAssetPriceStore', () => {
    it('empties every currency store of the asset, and forgets what each had fetched', () => {
        const storeUSD = getAssetPriceStore(1, 'USD');
        const storeEUR = getAssetPriceStore(1, 'EUR');
        storeUSD.merge(apiPricesToAssetPricePoints([{date: '2024-01-01', close: '100', open: null, high: null, low: null, volume: null, currency: 'USD', backward_fill_info: null}]));
        storeEUR.merge(apiPricesToAssetPricePoints([{date: '2024-01-01', close: '92', open: null, high: null, low: null, volume: null, currency: 'EUR', backward_fill_info: null}]));
        storeUSD.markFetched('2024-01-01', '2024-01-01');
        storeEUR.markFetched('2024-01-01', '2024-01-01');

        invalidateAssetPriceStore(1);

        expect(storeUSD.size).toBe(0);
        expect(storeEUR.size).toBe(0);
        for (const store of [storeUSD, storeEUR]) expect(store.getMissingIntervals('2024-01-01', '2024-01-01'), 'the day is asked again').toEqual([{start: '2024-01-01', end: '2024-01-01'}]);
    });
});

describe('apiPricesToAssetPricePoints', () => {
    it('converts API response to AssetPricePoint format', () => {
        const points = apiPricesToAssetPricePoints([
            {
                date: '2024-01-01',
                close: '100.50',
                open: '99.00',
                high: '101.00',
                low: '98.50',
                volume: '5000',
                currency: 'USD',
                backward_fill_info: {days_back: 2},
            },
        ]);

        expect(points).toHaveLength(1);
        expect(points[0].date).toBe('2024-01-01');
        expect(points[0].close).toBe(100.5);
        expect(points[0].open).toBe(99);
        expect(points[0].high).toBe(101);
        expect(points[0].low).toBe(98.5);
        expect(points[0].volume).toBe(5000);
        expect(points[0].currency).toBe('USD');
        expect(points[0].backwardFillInfo).toEqual({daysBack: 2});
    });
});

// =============================================================================
//  A price catch-up makes every cached range stale (Z-14)
//
//  The answers fill backward the days without a price, so a loaded range holds
//  a point for every day and was never asked again in the session — not even
//  after the server caught up on prices (a cloud instance that woke up, say).
//  The registry listens to the portfolio bus from its import
//  (`registerPortfolioMutationListener('assetPriceStoreRegistry', …)`): on
//  `{kind: 'prices'}` — `notifyPricesCaughtUp()` — it marks every store stale,
//  every asset in every currency. The next `ensureComparisonSeries` of a
//  range loaded before asks it again, once, while the old points stay readable
//  until the answer lands. `{kind: 'mutation'}` — the live poll's
//  `POST /assets/prices/current` every 30 s, a commit — and `{kind: 'refresh'}`
//  («Aggiorna») change nothing.
//
//  The registry and the bus are module singletons: every case takes asset ids
//  of its own and empties their stores afterwards. Red first: until the
//  listener exists the signal reaches nobody, and the range comes from the
//  cache again.
// =============================================================================

describe('assetPriceStoreRegistry after a price catch-up (Z-14)', () => {
    const START = '2026-01-01';
    const END = '2026-01-05';
    const RANGE = {start: START, end: END};
    const DAYS = ['2026-01-01', '2026-01-02', '2026-01-03', '2026-01-04', '2026-01-05'] as const;
    let nextAssetId = 9_000;
    let owned: number[] = [];

    /** An asset id no other case uses; its stores are emptied after the case. */
    function freshAssetId(): number {
        const assetId = ++nextAssetId;
        owned.push(assetId);
        return assetId;
    }

    afterEach(() => {
        for (const assetId of owned) invalidateAssetPriceStore(assetId);
        owned = [];
    });

    /** A `query_prices_bulk` answer with a price for every day — what the backward fill gives —, all closing at `close`. */
    function pricesAt(assetId: number, close: string, currency = 'USD') {
        return {
            items: [
                {
                    asset_id: assetId,
                    prices: DAYS.map((date) => ({date, close, open: null, high: null, low: null, volume: null, currency, backward_fill_info: null})),
                    events: [],
                    errors: [],
                },
            ],
        } as any;
    }

    /** A range loaded the way a page leaves it: a point for every day, the range marked fetched. */
    function loaded(assetId: number, currency: string, close = '100'): void {
        const store = getAssetPriceStore(assetId, currency);
        store.merge(apiPricesToAssetPricePoints(DAYS.map((date) => ({date, close, open: null, high: null, low: null, volume: null, currency, backward_fill_info: null}))));
        store.markFetched(START, END);
    }

    function deferred<T>(): {promise: Promise<T>; resolve: (value: T) => void} {
        let resolve!: (value: T) => void;
        const promise = new Promise<T>((settle) => {
            resolve = settle;
        });
        return {promise, resolve};
    }

    /** The live loader, asked for one asset over the range. */
    const load = (assetId: number, currency = 'USD') => ensureComparisonSeries([{id: assetId, currency}], RANGE);
    const closes = (assetId: number) =>
        getAssetPriceStore(assetId, 'USD')
            .getRange(START, END)
            .data.map((point) => point.close);

    it('asks a range loaded before the catch-up again, once, for the whole range — then serves it from the cache', async () => {
        const assetId = freshAssetId();
        mockQuery.mockResolvedValueOnce(pricesAt(assetId, '100.00'));
        await load(assetId);
        await load(assetId);
        expect(mockQuery, 'premise: a loaded range is served from the cache').toHaveBeenCalledTimes(1);

        notifyPricesCaughtUp();
        expect(mockQuery, 'the mark must not ask anything by itself').toHaveBeenCalledTimes(1);

        mockQuery.mockResolvedValueOnce(pricesAt(assetId, '120.00'));
        await load(assetId);

        expect(mockQuery, 'after a price catch-up the range loaded before came from the cache again: its backward-filled days hide what the server caught up on (Z-14)').toHaveBeenCalledTimes(2);
        const request = mockQuery.mock.calls[1][0] as any[];
        expect(request, 'one query for the whole range: query_prices_bulk takes one range per asset').toHaveLength(1);
        expect(request[0]).toMatchObject({asset_id: assetId, date_range: RANGE});
        expect(closes(assetId), 'the fresh prices replace the stale ones').toEqual([120, 120, 120, 120, 120]);

        await load(assetId);
        expect(mockQuery, 'the fresh answer marks the range fetched: one catch-up, one question').toHaveBeenCalledTimes(2);
    });

    it('asks for the whole range when the store holds only part of it', async () => {
        const assetId = freshAssetId();
        const store = getAssetPriceStore(assetId, 'USD');
        store.merge(apiPricesToAssetPricePoints(DAYS.slice(0, 2).map((date) => ({date, close: '100', open: null, high: null, low: null, volume: null, currency: 'USD', backward_fill_info: null}))));
        store.markFetched(DAYS[0], DAYS[1]);
        mockQuery.mockResolvedValueOnce(pricesAt(assetId, '120.00'));

        await load(assetId);

        expect((mockQuery.mock.calls[0][0] as any[])[0].date_range, 'query_prices_bulk takes one range per asset').toEqual(RANGE);
        expect(closes(assetId)).toHaveLength(DAYS.length);
    });

    it('keeps the stale points readable until the fresh answer lands', async () => {
        const assetId = freshAssetId();
        loaded(assetId, 'USD', '100');
        const store = getAssetPriceStore(assetId, 'USD');

        notifyPricesCaughtUp();
        expect(closes(assetId), 'the catch-up emptied the store: a chart would blank out until the answer lands').toEqual([100, 100, 100, 100, 100]);

        const answer = deferred<unknown>();
        mockQuery.mockReturnValueOnce(answer.promise as any);
        const loading = load(assetId);
        await vi.waitFor(() => expect(mockQuery, 'after a price catch-up the range loaded before was not asked again (Z-14)').toHaveBeenCalledTimes(1));
        expect(store.get('2026-01-03')?.close, 'while the answer is in flight a sync read still gets the old point').toBe(100);
        expect(store.getAllSorted()).toHaveLength(DAYS.length);

        answer.resolve(pricesAt(assetId, '120.00'));
        await loading;
        expect(closes(assetId)).toEqual([120, 120, 120, 120, 120]);
        expect(store.get('2026-01-03')?.close).toBe(120);
    });

    it('marks every store stale: two assets, each in its own currency and converted', () => {
        const [first, second] = [freshAssetId(), freshAssetId()];
        const stores = [first, second].flatMap((assetId) =>
            ['USD', 'EUR'].map((currency) => {
                loaded(assetId, currency);
                return getAssetPriceStore(assetId, currency);
            }),
        );
        expect(
            stores.map((store) => store.getMissingIntervals(START, END)),
            'premise: four loaded ranges, nothing missing',
        ).toEqual(stores.map(() => []));

        notifyPricesCaughtUp();

        expect(
            stores.map((store) => store.getMissingIntervals(START, END)),
            'after a price catch-up a store was left fresh: every asset in every currency holds prices the server may have changed (Z-14)',
        ).toEqual(stores.map(() => [RANGE]));
    });

    it('changes nothing on a portfolio mutation or «Aggiorna»: the cache answers until a price catch-up', async () => {
        const assetId = freshAssetId();
        loaded(assetId, 'USD');

        // The live poll's write (every 30 s on a page that reaches today), a commit, and «Aggiorna».
        notifyPortfolioMutation('POST', '/api/v1/assets/prices/current', {results: [], success_count: 0, errors: []});
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        requestPortfolioRefresh();
        await load(assetId);
        expect(mockQuery, 'a portfolio mutation or «Aggiorna» made the price cache stale: the live poll alone would ask every chart again every 30 s').not.toHaveBeenCalled();

        // The control, in the same store: the catch-up does reach it, so the silence above is the listener's choice.
        notifyPricesCaughtUp();
        mockQuery.mockResolvedValueOnce(pricesAt(assetId, '120.00'));
        await load(assetId);
        expect(mockQuery, 'the control: a price catch-up did not make the range stale either, so the silence above proves nothing (Z-14)').toHaveBeenCalledTimes(1);
    });
});

// =============================================================================
//  The generation of a price store, through the registry (N64)
//
//  The registry adds no state of its own: a store's generation moves because
//  the store's own operations move it (`TimeSeriesStore.test.ts`). What is
//  pinned here is which stores the registry reaches with them.
//
//  - `invalidateAssetPriceStore(id)` reaches every currency store of that asset
//    — native and converted — and no other asset's, not even one whose id starts
//    with the same digits.
//  - `{kind: 'prices'}` on the portfolio bus (`notifyPricesCaughtUp()`) marks
//    every store stale, so it moves every generation; `{kind: 'mutation'}` (the
//    live poll, a commit) and `{kind: 'refresh'}` («Aggiorna») move none.
//
//  `generation` is read by name, and every case asserts it is a number before
//  it compares: red first, for the right reason. The registry is a module
//  singleton: every case takes asset ids of its own and empties their stores
//  afterwards.
// =============================================================================

describe('assetPriceStoreRegistry generations (N64)', () => {
    const CURRENCIES = ['USD', 'EUR', 'GBP'] as const;
    let nextAssetId = 19_000;
    let owned: number[] = [];

    /** An asset id no other case uses; its stores are emptied after the case. */
    function freshAssetId(): number {
        const assetId = ++nextAssetId;
        owned.push(assetId);
        return assetId;
    }

    afterEach(() => {
        for (const assetId of owned) invalidateAssetPriceStore(assetId);
        owned = [];
    });

    type PriceStore = ReturnType<typeof getAssetPriceStore>;

    /** `store.generation`, read by name (see above). */
    function generationOf(store: PriceStore): number {
        const generation = (store as unknown as {generation?: unknown}).generation;
        expect(typeof generation, 'TimeSeriesStore has no numeric generation: a cache of signal answers cannot tell whether the prices an answer was drawn over have changed (N64)').toBe('number');
        return generation as number;
    }

    /** The stores of an asset, one per currency: native and converted are cached apart. */
    function storesOf(assetId: number): PriceStore[] {
        return CURRENCIES.map((currency) => getAssetPriceStore(assetId, currency));
    }

    /** Asserts every store moved to a number nobody had — not its own before, not another store's — and no two share one. */
    function expectAllFresh(stores: readonly PriceStore[], before: readonly number[], also: readonly number[], what: string): void {
        const after = stores.map(generationOf);
        const taken = new Set([...before, ...also]);
        expect(
            after.map((generation) => taken.has(generation)),
            `${what} left a store with a generation it, or another store, already had: an answer drawn over its old prices would still be taken for current (N64)`,
        ).toEqual(after.map(() => false));
        expect(new Set(after).size, `${what} gave two stores the same new generation`).toBe(after.length);
    }

    it('invalidateAssetPriceStore changes the generation of every currency store of the asset, and of no other asset', () => {
        const target = freshAssetId();
        const neighbour = freshAssetId();
        const longer = Number(`${target}0`); // shares the digits of the target's id: «190010» is not «19001»
        owned.push(longer);
        const targetStores = storesOf(target);
        const otherStores = [...storesOf(neighbour), ...storesOf(longer)];
        const targetBefore = targetStores.map(generationOf);
        const otherBefore = otherStores.map(generationOf);

        invalidateAssetPriceStore(target);

        expectAllFresh(targetStores, targetBefore, otherBefore, 'invalidateAssetPriceStore(id)');
        expect(otherStores.map(generationOf), 'the invalidation of one asset moved the generation of another asset’s store: its cached answers would be asked again for nothing (N64)').toEqual(otherBefore);
    });

    it('invalidateAssetPriceStore of an asset with no store changes no generation', () => {
        const held = freshAssetId();
        const never = freshAssetId();
        const stores = storesOf(held);
        const before = stores.map(generationOf);

        invalidateAssetPriceStore(never);

        expect(stores.map(generationOf)).toEqual(before);
    });

    it('a price catch-up on the bus ({kind: prices}) changes the generation of every store, every asset in every currency', () => {
        const assetIds = [freshAssetId(), freshAssetId()];
        const stores = assetIds.flatMap(storesOf);
        const before = stores.map(generationOf);

        notifyPricesCaughtUp();

        expectAllFresh(stores, before, [], 'a price catch-up');
    });

    it('a portfolio mutation and «Aggiorna» change no generation — a price catch-up, the control, changes them all', () => {
        const stores = [...storesOf(freshAssetId()), ...storesOf(freshAssetId())];
        const before = stores.map(generationOf);

        // The live poll's write (every 30 s on a page that reaches today), a commit, and «Aggiorna».
        notifyPortfolioMutation('POST', '/api/v1/assets/prices/current', {results: [], success_count: 0, errors: []});
        expect(stores.map(generationOf), 'the live poll’s write moved the generations: every cached signal answer would be asked again every 30 s (N64)').toEqual(before);
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        expect(stores.map(generationOf), 'a commit moved the generations').toEqual(before);
        requestPortfolioRefresh();
        expect(stores.map(generationOf), '«Aggiorna» moved the generations').toEqual(before);

        // The control, on the same stores: the catch-up does reach them, so the silence above is the listener's choice.
        notifyPricesCaughtUp();
        expectAllFresh(stores, before, [], 'the control: a price catch-up');
    });

    it('asking the registry for a store again returns the same store with the same generation', () => {
        const assetId = freshAssetId();
        const store = getAssetPriceStore(assetId, 'USD');
        const generation = generationOf(store);

        const again = getAssetPriceStore(assetId, 'usd');

        expect(again, 'premise: one store per asset and currency, whatever the case of the code').toBe(store);
        expect(generationOf(again), 'a read of the registry moved a generation').toBe(generation);
    });
});
