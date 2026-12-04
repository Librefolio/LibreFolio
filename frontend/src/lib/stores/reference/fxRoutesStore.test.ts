/**
 * fxRoutesStore — which currencies a display-currency menu may offer.
 *
 * The dashboard's display currency and the asset detail's «Convert to» list only
 * what `getConfiguredCurrencySet()` returns. A currency belongs there when the user
 * can actually convert to it, and that is true only for the two ENDPOINTS of a
 * configured pair: syncing a chain stores the composed rate of its own pair
 * (`services/fx/sync.py` inserts `FxRate` on `route.base/route.quote`), while the rates of its
 * legs stay in memory. So the currency a chain passes through (GBP in
 * EUR→GBP→USD) is not convertible, and offering it lets the user pick a currency
 * whose every amount then fails to convert. It becomes convertible — and belongs
 * in the menu — only once it is itself an endpoint of a configured pair.
 *
 * Node env. `$lib/api` is mocked: the route list is the whole input, owned by each
 * case. The store keeps module-level state, so every case imports a fresh module
 * (`vi.resetModules()`) instead of trusting a reset helper to clear everything.
 *
 * Importing the store's graph cold (down to the generated API schemas) overran a case's 5 s under load (X-R21):
 * `beforeAll` does it once, on its own budget, and a case's fresh import then only re-evaluates.
 * Each case mocks `$lib/api` with its own `listRoutes` (`vi.doMock`): a late load from an earlier case never counts here.
 * `afterEach` awaits `vi.dynamicImportSettled()`, so no import still in flight binds the next case's mock.
 *
 * PERF-1, the routes as a session-long reference list: `fetchFxRoutes` hands the answer itself to the pages that need
 * the routes, over the same request as `ensureFxRoutesLoaded`; `fresh: true` asks again; the list is asked again after
 * `invalidateFxRoutes()`, «Aggiorna» and a write of the routes on the bus, not after another write; the derived sets
 * keep the old value meanwhile; an account change empties them, and an answer asked before it never fills them. The bus
 * and `clientSession` of a case are those of the same fresh graph as its store.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

type Step = {from: string; to: string; provider: string};

/** One configured route as GET /fx/providers/routes returns it (FXConversionRouteReadItem). */
function route(base: string, quote: string, chain_steps: Step[], priority = 1) {
    return {
        base,
        quote,
        priority,
        chain_steps,
        is_chain: chain_steps.length > 1,
        providers_used: [...new Set(chain_steps.map((step) => step.provider))].sort(),
    };
}

/** EUR-USD is configured, and reached through GBP: GBP is a leg, not an endpoint. */
const EUR_USD_VIA_GBP = route('EUR', 'USD', [
    {from: 'EUR', to: 'GBP', provider: 'ECB'},
    {from: 'GBP', to: 'USD', provider: 'BOE'},
]);
/** A configured pair of its own whose endpoint is the chain's intermediate. */
const GBP_JPY_DIRECT = route('GBP', 'JPY', [{from: 'GBP', to: 'JPY', provider: 'BOE'}]);
/** A MANUAL-only pair: rates are typed in by hand, the pair is still configured. */
const CHF_EUR_MANUAL = route('CHF', 'EUR', [{from: 'CHF', to: 'EUR', provider: 'MANUAL'}], 999);

/**
 * Mocks `$lib/api` for the next fresh graph with a `listRoutes` of its own, answering exactly
 * these routes. A store imported by an earlier case keeps the function it was bound to.
 */
function mockListRoutes(items: unknown[]) {
    const listRoutes = vi.fn().mockResolvedValue({items});
    vi.doMock('$lib/api', () => ({
        zodiosApi: {list_routes_api_v1_fx_providers_routes_get: listRoutes},
    }));
    return listRoutes;
}

/** A fresh store module, loaded once from exactly these routes. */
async function storeLoadedWith(items: unknown[]) {
    const listRoutes = mockListRoutes(items);
    const store = await import('./fxRoutesStore');
    await store.ensureFxRoutesLoaded();
    // Positive control: the sets below come from this response, not from an empty
    // fallback left behind by a load that never happened.
    expect(listRoutes).toHaveBeenCalledTimes(1);
    return store;
}

// The warm-up imports the very graph the cases import (`$lib/api` mocked the same way, so the real
// client is never transformed). 60 s is a budget for the cold transform alone, as in GapFixStep and
// ParseDetailModal. Its mock is never called, and the store it loads is discarded by the first reset.
beforeAll(async () => {
    mockListRoutes([]);
    await import('./fxRoutesStore');
}, 60_000);

beforeEach(() => {
    vi.resetModules();
});

afterEach(async () => {
    await vi.dynamicImportSettled();
});

describe('fxRoutesStore — getConfiguredCurrencySet() lists route endpoints only', () => {
    it('offers both endpoints of a chain route, never the currency it passes through', async () => {
        const store = await storeLoadedWith([EUR_USD_VIA_GBP]);

        expect(store.getConfiguredCurrencySet()).toEqual(new Set(['EUR', 'USD']));
        expect(store.getConfiguredCurrencySet().has('GBP')).toBe(false);
    });

    it('offers the intermediate once it is an endpoint of a configured pair of its own', async () => {
        const store = await storeLoadedWith([EUR_USD_VIA_GBP, GBP_JPY_DIRECT]);

        expect(store.getConfiguredCurrencySet()).toEqual(new Set(['EUR', 'GBP', 'JPY', 'USD']));
    });

    it('offers the endpoints of a MANUAL-only pair', async () => {
        const store = await storeLoadedWith([CHF_EUR_MANUAL]);

        expect(store.getConfiguredCurrencySet()).toEqual(new Set(['CHF', 'EUR']));
    });

    it('upper-cases lower-case codes, in currencies and slugs alike', async () => {
        const store = await storeLoadedWith([route('eur', 'usd', [{from: 'eur', to: 'usd', provider: 'ECB'}])]);

        expect(store.getConfiguredCurrencySet()).toEqual(new Set(['EUR', 'USD']));
        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['EUR-USD']));
    });
});

describe('fxRoutesStore — getConfiguredPairSlugs() lists configured pairs only', () => {
    it('returns the alphabetical slug of each configured pair and none for the legs of a chain', async () => {
        const store = await storeLoadedWith([EUR_USD_VIA_GBP, GBP_JPY_DIRECT]);

        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['EUR-USD', 'GBP-JPY']));
    });
});

// =====================================================================================================================
// PERF-1 — the configured routes as a session-long reference list

const EUR_USD = route('EUR', 'USD', [{from: 'EUR', to: 'USD', provider: 'ECB'}]);

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

/**
 * A fresh store over a `listRoutes` of its own, with the bus and the session of the same graph. The first account
 * transition of a graph resolves the identity and runs no resetter: it is made here, so a case's own one resets.
 */
async function freshRoutes(items: unknown[]) {
    const listRoutes = mockListRoutes(items);
    const session = await import('$lib/stores/app/clientSession');
    session.transitionClientSession('fx-routes-first');
    const store = await import('./fxRoutesStore');
    const bus = await import('$lib/stores/portfolio/portfolioMutation');
    return {listRoutes, session, store, bus};
}

describe('fxRoutesStore — fetchFxRoutes() hands over the answer, from the session’s one request', () => {
    it('shares one request with ensureFxRoutesLoaded, concurrently', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);

        const [answer] = await Promise.all([store.fetchFxRoutes(), store.ensureFxRoutesLoaded(), store.fetchFxRoutes()]);

        expect(answer).toEqual({items: [EUR_USD]});
        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['EUR-USD']));
        expect(listRoutes).toHaveBeenCalledTimes(1);
    });

    it('after ensureFxRoutesLoaded, answers with no request', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);
        await store.ensureFxRoutesLoaded();

        await expect(store.fetchFxRoutes()).resolves.toEqual({items: [EUR_USD]});

        expect(listRoutes).toHaveBeenCalledTimes(1);
    });

    it('asked first, it fills the derived sets: ensureFxRoutesLoaded asks nothing more', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);

        await store.fetchFxRoutes();

        expect(store.getConfiguredCurrencySet()).toEqual(new Set(['EUR', 'USD']));
        await store.ensureFxRoutesLoaded();
        await store.fetchFxRoutes();
        expect(listRoutes).toHaveBeenCalledTimes(1);
    });

    it('rejects when the read fails, keeps nothing, and the next call asks again', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);
        listRoutes.mockRejectedValueOnce(new Error('offline'));

        await expect(store.fetchFxRoutes()).rejects.toThrow('offline');

        await expect(store.fetchFxRoutes()).resolves.toEqual({items: [EUR_USD]});
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });

    it('a failing read shared with ensureFxRoutesLoaded: ensure swallows it, fetch rejects', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);
        listRoutes.mockRejectedValueOnce(new Error('offline'));
        vi.spyOn(console, 'error').mockImplementation(() => {});

        const ensured = store.ensureFxRoutesLoaded();
        const fetched = store.fetchFxRoutes();

        await expect(fetched).rejects.toThrow('offline');
        await expect(ensured).resolves.toBeUndefined();
        expect(listRoutes).toHaveBeenCalledTimes(1);
    });

    it('fresh: true asks again, and the derived sets follow its answer', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);
        await store.ensureFxRoutesLoaded();
        listRoutes.mockResolvedValue({items: [GBP_JPY_DIRECT]});

        await expect(store.fetchFxRoutes({fresh: true})).resolves.toEqual({items: [GBP_JPY_DIRECT]});

        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['GBP-JPY']));
        await expect(store.fetchFxRoutes()).resolves.toEqual({items: [GBP_JPY_DIRECT]});
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });
});

describe('fxRoutesStore — what asks the routes again', () => {
    it.each(['invalidateFxRoutes', '«Aggiorna»', 'a route created', 'a route deleted'] as const)('after %s the sets keep the old value, and the next load asks again', async (change) => {
        const {listRoutes, store, bus} = await freshRoutes([EUR_USD]);
        await store.ensureFxRoutesLoaded();
        listRoutes.mockResolvedValue({items: [GBP_JPY_DIRECT]});

        if (change === 'invalidateFxRoutes') store.invalidateFxRoutes();
        else if (change === '«Aggiorna»') bus.requestPortfolioRefresh();
        else bus.notifyPortfolioMutation(change === 'a route created' ? 'POST' : 'DELETE', '/api/v1/fx/providers/routes');

        expect(store.getConfiguredPairSlugs(), 'the old value stands until the new answer').toEqual(new Set(['EUR-USD']));
        await store.ensureFxRoutesLoaded();
        expect(listRoutes).toHaveBeenCalledTimes(2);
        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['GBP-JPY']));
    });

    it('after invalidateFxRoutes, fetchFxRoutes asks again too', async () => {
        const {listRoutes, store} = await freshRoutes([EUR_USD]);
        await store.fetchFxRoutes();
        listRoutes.mockResolvedValue({items: [GBP_JPY_DIRECT]});

        store.invalidateFxRoutes();

        await expect(store.fetchFxRoutes()).resolves.toEqual({items: [GBP_JPY_DIRECT]});
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });

    it('a transaction commit, a rate write and a price catch-up ask nothing', async () => {
        const {listRoutes, store, bus} = await freshRoutes([EUR_USD]);
        await store.ensureFxRoutesLoaded();

        bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        bus.notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate');
        bus.notifyPricesCaughtUp();
        await store.ensureFxRoutesLoaded();

        expect(listRoutes).toHaveBeenCalledTimes(1);
    });

    it('invalidated while a load is out, the older answer arriving last does not overwrite the newer one', async () => {
        const {listRoutes, store} = await freshRoutes([]);
        const older = deferred<{items: unknown[]}>();
        const newer = deferred<{items: unknown[]}>();
        listRoutes.mockReturnValueOnce(older.promise).mockReturnValueOnce(newer.promise);
        const first = store.ensureFxRoutesLoaded();

        store.invalidateFxRoutes();
        const second = store.ensureFxRoutesLoaded();
        newer.resolve({items: [GBP_JPY_DIRECT]});
        await second;
        older.resolve({items: [EUR_USD]});
        await first;

        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['GBP-JPY']));
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });
});

describe('fxRoutesStore — another account never sees these routes', () => {
    it('an account change empties the derived sets, and the next load asks for the new account', async () => {
        const {listRoutes, session, store} = await freshRoutes([EUR_USD]);
        await store.ensureFxRoutesLoaded();

        session.transitionClientSession('fx-routes-second');

        expect(store.getConfiguredPairSlugs()).toEqual(new Set());
        expect(store.getConfiguredCurrencySet()).toEqual(new Set());
        listRoutes.mockResolvedValue({items: [GBP_JPY_DIRECT]});
        await store.ensureFxRoutesLoaded();
        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['GBP-JPY']));
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });

    it('a load out across an account change never fills the sets with the previous account’s routes', async () => {
        const {listRoutes, session, store} = await freshRoutes([GBP_JPY_DIRECT]);
        const older = deferred<{items: unknown[]}>();
        listRoutes.mockReturnValueOnce(older.promise);
        vi.spyOn(console, 'error').mockImplementation(() => {});
        const waiting = store.ensureFxRoutesLoaded();

        session.transitionClientSession('fx-routes-second');
        older.resolve({items: [EUR_USD]});

        await expect(waiting).resolves.toBeUndefined();
        expect(store.getConfiguredPairSlugs().has('EUR-USD')).toBe(false);
        await store.ensureFxRoutesLoaded();
        expect(store.getConfiguredPairSlugs()).toEqual(new Set(['GBP-JPY']));
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });

    it('fetchFxRoutes waiting across an account change never hands over the previous account’s routes', async () => {
        const {listRoutes, session, store} = await freshRoutes([GBP_JPY_DIRECT]);
        const older = deferred<{items: unknown[]}>();
        listRoutes.mockReturnValueOnce(older.promise);
        const waiting = store.fetchFxRoutes().then(
            (value: unknown) => ({value}),
            (error: unknown) => ({error}),
        );

        session.transitionClientSession('fx-routes-second');
        older.resolve({items: [EUR_USD]});

        const ended = await waiting;
        expect('value' in ended ? ended.value : undefined).not.toEqual({items: [EUR_USD]});
        await expect(store.fetchFxRoutes()).resolves.toEqual({items: [GBP_JPY_DIRECT]});
        expect(listRoutes).toHaveBeenCalledTimes(2);
    });
});
