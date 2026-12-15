/**
 * assetStore — the asset catalogue (`GET /assets/query`) is asked once per session, and again only after a change.
 *
 * The rule: a session cache with no time limit. `loadAssetCatalogue()` answers the rows in the API's order and sends no
 * request while they are fresh. They turn old on the portfolio mutation bus — «Aggiorna», and the successful writes that
 * change what the catalogue says (assets, their providers, a merge, brokers and who may see them, committed transactions)
 * — and are thrown away when the account changes. A price poll, a price, event or FX write, the dry run of a provider
 * change and the end of a price catch-up change no row of it, and must not make it ask again.
 *
 * `loadCatalogueAsset(id)` answers one row. Rows answered from the cache that lack the id may predate the asset, so the
 * catalogue is asked once more before saying it is not there; a call that had to ask anyway takes that answer as final.
 *
 * Driven through the real bus (`notifyPortfolioMutation`, as the axios interceptor calls it) and the real client
 * session. `$lib/api` is the only mock: the list endpoint, answered by each case. No clock: `flush()` is one macrotask
 * turn, which runs every queued promise continuation.
 */
import {afterEach, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';

const mocks = vi.hoisted(() => ({list: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {list_assets_api_v1_assets_query_get: mocks.list}}));

import {schemas} from '$lib/api/generated';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, registerPortfolioMutationListener, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import * as assetStore from './assetStore';
import {ensureAssetsLoaded, getAllAssets, getAssetInfo, mergeAssets, resetAssetStore, type AssetInfo} from './assetStore';

/** The three new exports, read by name so that their absence fails each case with the contract in the message. */
function catalogue() {
    const {loadAssetCatalogue, markAssetCatalogueStale, isAssetCatalogueFresh} = assetStore as unknown as {
        loadAssetCatalogue: () => Promise<AssetInfo[]>;
        markAssetCatalogueStale: () => void;
        isAssetCatalogueFresh: () => boolean;
    };
    expect(typeof loadAssetCatalogue, 'assetStore exports no loadAssetCatalogue(): every reader of the catalogue calls the endpoint itself').toBe('function');
    expect(typeof markAssetCatalogueStale, 'assetStore exports no markAssetCatalogueStale()').toBe('function');
    expect(typeof isAssetCatalogueFresh, 'assetStore exports no isAssetCatalogueFresh()').toBe('function');
    return {load: loadAssetCatalogue, markStale: markAssetCatalogueStale, isFresh: isAssetCatalogueFresh};
}

function row(id: number, name: string) {
    return {id, display_name: name, currency: 'EUR', active: true};
}

/** Ids out of numeric order: «the API's order» cannot be mistaken for a sort. */
const BEFORE = [row(30, 'Synthetic C'), row(10, 'Synthetic A'), row(20, 'Synthetic B')];
const AFTER = [row(20, 'Synthetic B renamed'), row(40, 'Synthetic D'), row(30, 'Synthetic C')];

const ids = (rows: ReadonlyArray<{id: number}>) => rows.map((entry) => entry.id);
const flush = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

function deferred<T>() {
    let resolve!: (value: T) => void;
    const promise = new Promise<T>((done) => {
        resolve = done;
    });
    return {promise, resolve};
}

/** Every request from now on is answered by hand, oldest first. */
function answerByHand() {
    const requests: Array<ReturnType<typeof deferred<unknown[]>>> = [];
    mocks.list.mockImplementation(() => {
        const request = deferred<unknown[]>();
        requests.push(request);
        return request.promise;
    });
    return requests;
}

/** What a promise has done so far. The handlers are attached at once, so a rejection is never left unhandled. */
function track<T>(promise: Promise<T>) {
    const state: {status: 'pending' | 'fulfilled' | 'rejected'; value?: T} = {status: 'pending'};
    void promise.then(
        (value) => {
            state.status = 'fulfilled';
            state.value = value;
        },
        () => {
            state.status = 'rejected';
        },
    );
    return state;
}

/** The catalogue loaded with `BEFORE` and fresh, the next request answered `AFTER`. */
async function loadedCatalogue() {
    const api = catalogue();
    mocks.list.mockResolvedValue(BEFORE);
    await api.load();
    expect(api.isFresh(), 'premise: just loaded').toBe(true);
    expect(mocks.list).toHaveBeenCalledOnce();
    mocks.list.mockResolvedValue(AFTER);
    return api;
}

/** A probe on the bus, removed with the case. */
function listen() {
    const listener = vi.fn();
    onTestFinished(registerPortfolioMutationListener('assetStore.cache.test:probe', listener));
    return listener;
}

beforeEach(() => {
    resetAssetStore();
    mocks.list.mockReset();
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('loadAssetCatalogue — asked once', () => {
    it('asks the endpoint once, with no argument, and answers the rows in the API’s order', async () => {
        const api = catalogue();
        mocks.list.mockResolvedValue(BEFORE);
        expect(api.isFresh(), 'nothing was loaded yet').toBe(false);

        const rows = await api.load();

        expect(ids(rows)).toEqual([30, 10, 20]);
        expect(rows[0]).toMatchObject({id: 30, display_name: 'Synthetic C', currency: 'EUR', active: true});
        expect(mocks.list.mock.calls).toEqual([[]]);
        expect(api.isFresh()).toBe(true);
        expect(getAssetInfo(10)?.display_name).toBe('Synthetic A');
    });

    it('sends no request while the rows are fresh, for itself or for ensureAssetsLoaded', async () => {
        const api = await loadedCatalogue();

        expect(ids(await api.load())).toEqual([30, 10, 20]);
        await ensureAssetsLoaded();

        expect(mocks.list).toHaveBeenCalledOnce();
    });

    it('concurrent callers, ensureAssetsLoaded among them, share one request', async () => {
        const api = catalogue();
        const requests = answerByHand();

        const first = api.load();
        const quiet = ensureAssetsLoaded();
        const second = api.load();
        expect(mocks.list).toHaveBeenCalledOnce();
        requests[0].resolve(BEFORE);

        const [a, , b] = await Promise.all([first, quiet, second]);
        expect(ids(a)).toEqual([30, 10, 20]);
        expect(ids(b)).toEqual([30, 10, 20]);
        expect(mocks.list).toHaveBeenCalledOnce();
    });

    it('rejects when the request fails, is not fresh, and the next call asks again', async () => {
        const api = catalogue();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        const failure = new Error('synthetic: network down');
        mocks.list.mockRejectedValueOnce(failure).mockResolvedValue(BEFORE);

        await expect(api.load()).rejects.toBe(failure);
        expect(api.isFresh()).toBe(false);

        expect(ids(await api.load())).toEqual([30, 10, 20]);
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it('a refresh that fails rejects, though old rows are held, and they stay readable', async () => {
        const api = await loadedCatalogue();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        api.markStale();
        mocks.list.mockRejectedValueOnce(new Error('synthetic: network down'));

        await expect(api.load()).rejects.toThrow('synthetic: network down');

        expect(api.isFresh()).toBe(false);
        expect(ids(getAllAssets())).toEqual([30, 10, 20]);
        expect(ids(await api.load()), 'the next call asks again').toEqual([20, 40, 30]);
    });
});

describe('markAssetCatalogueStale — the next answer replaces the rows', () => {
    it('keeps what is held readable, asks nothing by itself, and asks on the next load', async () => {
        const api = await loadedCatalogue();

        api.markStale();
        await flush();

        expect(api.isFresh()).toBe(false);
        expect(getAssetInfo(10)?.display_name, 'the old rows keep answering').toBe('Synthetic A');
        expect(mocks.list).toHaveBeenCalledOnce();
        expect(ids(await api.load())).toEqual([20, 40, 30]);
        expect(mocks.list.mock.calls).toEqual([[], []]);
        expect(getAssetInfo(10), 'a row the new answer does not list is gone').toBeNull();
        expect(api.isFresh()).toBe(true);
    });

    it('replaces the rows and their order, even when mergeAssets appended one meanwhile', async () => {
        const api = await loadedCatalogue();
        api.markStale();
        mergeAssets([row(99, 'Synthetic appended'), {id: 20, display_name: 'Synthetic B patched'}]);
        expect(ids(getAllAssets()), 'premise: the merged row was appended').toEqual([30, 10, 20, 99]);
        mocks.list.mockResolvedValue([row(99, 'Synthetic appended'), ...AFTER]);

        const rows = await api.load();

        expect(ids(rows), 'the API’s order, not the order the rows entered the cache').toEqual([99, 20, 40, 30]);
        expect(ids(getAllAssets())).toEqual([99, 20, 40, 30]);
        expect(getAssetInfo(20)?.display_name).toBe('Synthetic B renamed');
    });
});

describe('the portfolio mutation bus — what makes the catalogue old', () => {
    const writes: Array<[string, string, unknown?]> = [
        ['POST', '/api/v1/transactions/commit'],
        ['POST', '/api/v1/brokers'],
        ['DELETE', '/api/v1/brokers'],
        ['PATCH', '/api/v1/brokers/7'],
        ['PUT', '/api/v1/brokers/7/access'],
        ['PATCH', '/api/v1/brokers/7/access/me'],
        ['DELETE', '/api/v1/brokers/7/access/me'],
        ['POST', '/api/v1/assets'],
        ['PATCH', '/api/v1/assets'],
        ['DELETE', '/api/v1/assets'],
        ['POST', '/api/v1/assets/merge', {success: true, dry_run: false}],
        ['POST', '/api/v1/assets/provider'],
        ['DELETE', '/api/v1/assets/provider'],
        // An admin deleting an account: its brokers and their transactions may go, and «held by others» with them.
        ['DELETE', '/api/v1/users/5'],
    ];

    it.each(writes)('%s %s: the rows turn old, and the next load asks once', async (method, url, body) => {
        const api = await loadedCatalogue();

        notifyPortfolioMutation(method, url, body);
        await flush();

        expect(api.isFresh(), `${method} ${url} changed the catalogue`).toBe(false);
        expect(getAssetInfo(10), 'old rows stay readable until the new answer').not.toBeNull();
        expect(mocks.list, 'the signal itself asks nothing').toHaveBeenCalledOnce();
        const [a, b] = await Promise.all([api.load(), api.load()]);
        expect(ids(a)).toEqual([20, 40, 30]);
        expect(ids(b)).toEqual([20, 40, 30]);
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it('«Aggiorna» (requestPortfolioRefresh): the rows turn old, and the next load asks', async () => {
        const api = await loadedCatalogue();

        requestPortfolioRefresh();

        expect(api.isFresh()).toBe(false);
        expect(ids(await api.load())).toEqual([20, 40, 30]);
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    /** `reachesTheBus`: the classifier calls it a portfolio write, so staying fresh is the catalogue's own rule. */
    const notWrites: Array<[string, () => void, {reachesTheBus: boolean}]> = [
        ['the 30 s live poll, POST /assets/prices/current', () => notifyPortfolioMutation('POST', '/api/v1/assets/prices/current'), {reachesTheBus: true}],
        ['POST /assets/prices', () => notifyPortfolioMutation('POST', '/api/v1/assets/prices'), {reachesTheBus: true}],
        ['DELETE /assets/prices', () => notifyPortfolioMutation('DELETE', '/api/v1/assets/prices'), {reachesTheBus: true}],
        ['a price sync that wrote points', () => notifyPortfolioMutation('POST', '/api/v1/assets/prices/sync', {results: [{asset_id: 10, points_changed: 4, events_changed: 1}]}), {reachesTheBus: true}],
        // Whether the dry run reaches the bus at all is the classifier's business: either way no row changed.
        ['the dry run of a provider change, POST /assets/provider/impact', () => notifyPortfolioMutation('POST', '/api/v1/assets/provider/impact', {results: []}), {reachesTheBus: false}],
        ['POST /assets/events', () => notifyPortfolioMutation('POST', '/api/v1/assets/events'), {reachesTheBus: true}],
        ['an FX sync that wrote rates', () => notifyPortfolioMutation('POST', '/api/v1/fx/currencies/sync', {total_points_changed: 3}), {reachesTheBus: true}],
        ['POST /fx/currencies/rate', () => notifyPortfolioMutation('POST', '/api/v1/fx/currencies/rate'), {reachesTheBus: true}],
        ['DELETE /fx/currencies/rate', () => notifyPortfolioMutation('DELETE', '/api/v1/fx/currencies/rate'), {reachesTheBus: true}],
        ['POST /fx/providers/routes', () => notifyPortfolioMutation('POST', '/api/v1/fx/providers/routes'), {reachesTheBus: true}],
        ['DELETE /fx/providers/routes', () => notifyPortfolioMutation('DELETE', '/api/v1/fx/providers/routes'), {reachesTheBus: true}],
        ['the end of a price catch-up ({kind: "prices"})', () => notifyPricesCaughtUp(), {reachesTheBus: true}],
        ['a merge’s dry run', () => notifyPortfolioMutation('POST', '/api/v1/assets/merge', {success: true, dry_run: true}), {reachesTheBus: false}],
    ];

    it.each(notWrites)('%s leaves the rows fresh: no new request', async (_what, signal, {reachesTheBus}) => {
        const api = await loadedCatalogue();
        const probe = listen();

        signal();
        await flush();

        if (reachesTheBus) expect(probe, 'premise: the signal was dispatched').toHaveBeenCalledOnce();
        expect(api.isFresh()).toBe(true);
        expect(ids(await api.load())).toEqual([30, 10, 20]);
        expect(mocks.list).toHaveBeenCalledOnce();
        // The control: the same store does hear a catalogue write, so the silence above is its rule.
        notifyPortfolioMutation('PATCH', '/api/v1/assets');
        expect(api.isFresh()).toBe(false);
    });

    it('a write while the catalogue is on its way: the answer asked before it is served to nobody', async () => {
        const api = catalogue();
        const requests = answerByHand();
        const earlier = track(api.load());

        notifyPortfolioMutation('POST', '/api/v1/assets');
        const later = track(api.load());
        requests[0].resolve(BEFORE);
        await flush();

        expect(getAllAssets()).toEqual([]);
        expect(api.isFresh()).toBe(false);
        expect([earlier.status, later.status]).toEqual(['pending', 'pending']);
        expect(mocks.list).toHaveBeenCalledTimes(2);

        requests[1].resolve(AFTER);
        await flush();
        expect([earlier.status, later.status]).toEqual(['fulfilled', 'fulfilled']);
        expect(ids(earlier.value ?? [])).toEqual([20, 40, 30]);
        expect(ids(later.value ?? [])).toEqual([20, 40, 30]);
        expect(api.isFresh()).toBe(true);
    });
});

describe('the client session — nothing of the previous account', () => {
    const THEIRS = [row(201, 'Synthetic of user 2')];
    const MINE = [row(101, 'Synthetic of user 1'), row(102, 'Synthetic of user 1 too')];

    /** Sign in as user 1, with an empty catalogue. */
    function asUserOne() {
        transitionClientSession(1);
        resetAssetStore();
    }

    it('a loaded catalogue of user 1 is gone for user 2, who gets a request of their own', async () => {
        const api = catalogue();
        asUserOne();
        mocks.list.mockResolvedValue(MINE);
        await api.load();

        expect(transitionClientSession(2), 'premise: the account changed').toBe(true);

        expect(api.isFresh()).toBe(false);
        expect(getAllAssets()).toEqual([]);
        expect(getAssetInfo(101)).toBeNull();
        mocks.list.mockResolvedValue(THEIRS);
        expect(ids(await api.load())).toEqual([201]);
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it.each(['before', 'after'] as const)('an answer of user 1 still in flight, arriving %s user 2’s, is never served', async (order) => {
        const api = catalogue();
        asUserOne();
        const requests = answerByHand();
        const mine = track(api.load());

        expect(transitionClientSession(2), 'premise: the account changed').toBe(true);
        const theirs = track(api.load());
        expect(mocks.list, 'user 2 does not wait on the request of user 1').toHaveBeenCalledTimes(2);

        if (order === 'before') {
            requests[0].resolve(MINE);
            await flush();
            expect(getAllAssets()).toEqual([]);
            expect(api.isFresh()).toBe(false);
            expect(theirs.status).toBe('pending');
            requests[1].resolve(THEIRS);
        } else {
            requests[1].resolve(THEIRS);
            await flush();
            requests[0].resolve(MINE);
        }
        await flush();

        expect(theirs.status).toBe('fulfilled');
        expect(ids(theirs.value ?? [])).toEqual([201]);
        expect(ids(getAllAssets())).toEqual([201]);
        expect(getAssetInfo(101)).toBeNull();
        // What user 1's own promise does is free (pending, rejected, empty, or the new rows): never user 1's rows.
        expect(ids(mine.value ?? []).filter((id) => id === 101 || id === 102)).toEqual([]);
    });
});

describe('loadCatalogueAsset — one asset’s row', () => {
    /** The export, read by name so that its absence fails each case with the contract in the message. */
    function oneAsset() {
        const {loadCatalogueAsset} = assetStore as unknown as {loadCatalogueAsset: (id: number) => Promise<AssetInfo | null>};
        expect(typeof loadCatalogueAsset, 'assetStore exports no loadCatalogueAsset()').toBe('function');
        return loadCatalogueAsset;
    }

    /** No row of `BEFORE` or `AFTER`. */
    const UNKNOWN = 999;

    it('with nothing loaded, asks the catalogue once, with no argument, and answers the row', async () => {
        const load = oneAsset();
        mocks.list.mockResolvedValue(BEFORE);

        await expect(load(10)).resolves.toMatchObject({id: 10, display_name: 'Synthetic A'});

        expect(mocks.list.mock.calls).toEqual([[]]);
        expect(catalogue().isFresh()).toBe(true);
    });

    it('answers a row the fresh cache holds without a request', async () => {
        const load = oneAsset();
        const api = await loadedCatalogue();

        await expect(load(10)).resolves.toMatchObject({id: 10, display_name: 'Synthetic A'});

        expect(mocks.list).toHaveBeenCalledOnce();
        expect(api.isFresh()).toBe(true);
    });

    it('an id the fresh cache lacks: the catalogue is asked once more, and the row found there is answered and kept', async () => {
        const load = oneAsset();
        const api = await loadedCatalogue();
        expect(getAssetInfo(40), 'premise: the cache lacks it').toBeNull();

        await expect(load(40)).resolves.toMatchObject({id: 40, display_name: 'Synthetic D'});

        expect(mocks.list.mock.calls).toEqual([[], []]);
        expect(api.isFresh()).toBe(true);
        expect(ids(getAllAssets())).toEqual([20, 40, 30]);
    });

    it('an id neither the fresh cache nor the new answer has: null after exactly one more request', async () => {
        const load = oneAsset();
        const api = await loadedCatalogue();

        await expect(load(UNKNOWN)).resolves.toBeNull();
        await flush();

        expect(mocks.list).toHaveBeenCalledTimes(2);
        expect(api.isFresh(), 'the answer just asked is kept').toBe(true);
    });

    it('with nothing loaded, an id the answer lacks is null with no second request', async () => {
        const load = oneAsset();
        mocks.list.mockResolvedValue(BEFORE);

        await expect(load(UNKNOWN)).resolves.toBeNull();
        await flush();

        expect(mocks.list).toHaveBeenCalledOnce();
    });

    const turnOld: Array<[string, () => void]> = [
        ['markAssetCatalogueStale()', () => catalogue().markStale()],
        ['a catalogue write on the bus', () => notifyPortfolioMutation('DELETE', '/api/v1/assets')],
    ];

    it.each(turnOld)('rows turned old by %s: asked once, and an id the new answer lacks is null, though the old rows held it', async (_how, age) => {
        const load = oneAsset();
        await loadedCatalogue();
        age();
        expect(getAssetInfo(10), 'premise: the old row is still held').not.toBeNull();

        await expect(load(10)).resolves.toBeNull();
        await flush();

        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it.each(turnOld)('rows turned old by %s: the row answered is the new one, not the one held', async (_how, age) => {
        const load = oneAsset();
        await loadedCatalogue();
        age();

        await expect(load(20)).resolves.toMatchObject({display_name: 'Synthetic B renamed'});

        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it('a call that joins a request already on its way had to ask: a missing id is null with no second request', async () => {
        const load = oneAsset();
        const requests = answerByHand();
        const background = ensureAssetsLoaded();
        const missing = track(load(UNKNOWN));

        requests[0].resolve(BEFORE);
        await background;
        await flush();

        expect(missing.status).toBe('fulfilled');
        expect(missing.value).toBeNull();
        expect(mocks.list).toHaveBeenCalledOnce();
    });

    it('rejects when the first request fails, and the next call asks again', async () => {
        const load = oneAsset();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        const failure = new Error('synthetic: network down');
        mocks.list.mockRejectedValueOnce(failure).mockResolvedValue(BEFORE);

        await expect(load(10)).rejects.toBe(failure);

        await expect(load(10)).resolves.toMatchObject({id: 10});
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it('rejects when the refresh of old rows fails, though they hold the id', async () => {
        const load = oneAsset();
        const api = await loadedCatalogue();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        api.markStale();
        mocks.list.mockRejectedValueOnce(new Error('synthetic: network down'));

        await expect(load(10)).rejects.toThrow('synthetic: network down');
        expect(mocks.list).toHaveBeenCalledTimes(2);
    });

    it('rejects, rather than answering null, when the second request for a missing id fails; the held rows stay and the next call asks', async () => {
        const load = oneAsset();
        const api = await loadedCatalogue();
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        const failure = new Error('synthetic: network down');
        mocks.list.mockRejectedValueOnce(failure);

        await expect(load(40)).rejects.toBe(failure);

        expect(mocks.list).toHaveBeenCalledTimes(2);
        expect(api.isFresh()).toBe(false);
        expect(ids(getAllAssets())).toEqual([30, 10, 20]);
        await expect(load(40)).resolves.toMatchObject({id: 40});
        expect(mocks.list).toHaveBeenCalledTimes(3);
    });

    it.each([
        ['two', [40, UNKNOWN]],
        ['three', [40, UNKNOWN, 40]],
    ])('%s concurrent misses on a fresh cache send one more request between them, and all resolve from it', async (_count, wanted) => {
        const load = oneAsset();
        const api = await loadedCatalogue();
        const requests = answerByHand();

        const calls = wanted.map((id) => track(load(id)));
        await flush();

        expect(mocks.list, 'one more request for all the misses').toHaveBeenCalledTimes(2);
        expect(calls.map((call) => call.status)).toEqual(wanted.map(() => 'pending'));

        requests[0].resolve(AFTER);
        await flush();

        expect(calls.map((call) => call.status)).toEqual(wanted.map(() => 'fulfilled'));
        expect(calls.map((call) => call.value?.display_name ?? null)).toEqual(wanted.map((id) => (id === 40 ? 'Synthetic D' : null)));
        expect(mocks.list, 'no caller discarded the shared request and asked again').toHaveBeenCalledTimes(2);
        expect(api.isFresh()).toBe(true);
    });
});

/**
 * The pages read the asset from the catalogue, so a field of the list endpoint that the store's normalizer does not copy
 * is gone from the screen. The field list is the generated schema's: a field added in the backend turns the first case
 * red until it has a sample here, and the second until the catalogue keeps it.
 */
describe('the catalogue row — every field the list endpoint sends', () => {
    /** One sample per field of `FAinfoResponse`, none of them a default or an empty value. */
    const FULL_ROW = {
        id: 501,
        display_name: 'Synthetic full row',
        currency: 'USD',
        icon_url: 'https://assets.invalid/icon.png',
        asset_type: 'BOND',
        quote_base_quantity: 100,
        active: true,
        is_benchmark: true,
        user_url: 'https://assets.invalid/notes',
        provider_code: 'synthprov',
        tx_count: 7,
        tx_count_own: 4,
        tx_count_visible: 5,
        held_by_me: true,
        held_by_others: true,
        identifier_isin: 'XS0000000501',
        identifier_ticker: 'SYNTH',
        identifier_cusip: 'SYNCUSIP1',
        identifier_sedol: 'SYNSED1',
        identifier_figi: 'SYNFIGI00501',
        identifier_uuid: '00000000-0000-4000-8000-000000000501',
        identifier_other: ['SYN-OTHER-1', 'SYN-OTHER-2'],
        identifier: 'SYNTH.X',
        identifier_type: 'TICKER',
    };
    const sentFields = () => Object.keys((schemas.FAinfoResponse as unknown as {shape: Record<string, unknown>}).shape);

    it('premise — the sample row has every field of schemas.FAinfoResponse, and is a valid one', () => {
        expect(Object.keys(FULL_ROW).sort()).toEqual(sentFields().sort());
        expect(schemas.FAinfoResponse.parse(FULL_ROW)).toEqual(FULL_ROW);
    });

    it('loadAssetCatalogue keeps them all, as sent', async () => {
        mocks.list.mockResolvedValue([FULL_ROW]);

        const [loaded] = await catalogue().load();

        expect(
            sentFields().filter((field) => !(field in loaded)),
            'fields the list endpoint sends and the catalogue row drops',
        ).toEqual([]);
        expect(loaded).toEqual(FULL_ROW);
        expect(getAssetInfo(FULL_ROW.id)).toEqual(FULL_ROW);
    });
});
