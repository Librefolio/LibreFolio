/**
 * brokerStore — `ensureBrokerIconFieldsLoaded`: the broker LIST answers for every broker, so the store
 * never asks `GET /brokers/{id}` for icon fields.
 *
 * The defect this pins (measured by an E2E probe on the test server): `BrokerIcon` asked the backend by
 * id for every broker with none of `icon_url`, `portal_url`, `default_import_plugin`. On /transactions,
 * with the list already loaded, that meant a useless 200 per own broker without icon fields; on
 * /brokers, a 404 per broker of another user (the list returns those through `include_inaccessible`,
 * with only id/name/icon_url and `user_role: null`), each one followed by a `[brokerStore]`
 * console.error — and the whole batch again after a broker delete (`invalidateBroker`).
 *
 * The contract:
 *   - the list (`GET /brokers?include_inaccessible=true`) is the whole answer: an accessible broker
 *     carries the three icon fields, an inaccessible one its `icon_url`, and an id the list lacks is
 *     deleted or not visible. So no by-id request is ever made, whatever the id;
 *   - if the list is not loaded, the call waits for it — sharing the in-flight list request, or
 *     starting one — then settles the id: one list request at most, never one request per broker;
 *   - the store writes nothing to the console; a failed list load is the entityStore's business, and
 *     its own `[entityStore]` line is out of scope here;
 *   - a broker whose cached entry already has an icon field makes no request at all;
 *   - concurrent calls for one id share one in-flight promise; a settled id is not asked again in the
 *     same cache generation;
 *   - the settled set belongs to the cache generation: `resetBrokerStore()` (also run by a
 *     client-session change) and `refreshAllBrokers()` clear it, `invalidateBroker(idOrIds)` releases
 *     exactly those ids (and unloads the list when one of them was cached);
 *   - a list answer that lands after a client-session change neither merges nor settles anything.
 *
 * A settled id is observed through the LIST count: once the list is unloaded again (by invalidating
 * ANOTHER cached broker), a settled id sends nothing, a released one waits for a new list request.
 *
 * A file of its own on purpose: `brokerStore.test.ts` promises "network is not expected" and
 * mocks the API with a Proxy that throws. Here the network *is* the subject, so the two endpoints
 * the store may reach are counted `vi.fn()`s, and any other endpoint is recorded as a stray and
 * fails the test. The by-id endpoint stays mocked — answering as the backend would — only so that a
 * call to it is counted rather than thrown. `ensureBrokersLoaded()`/`refreshAllBrokers()` also fire
 * `ensurePluginIconsLoaded()`: that one is mocked so the plugin catalogue never becomes a stray
 * request, while the real `normalizeBrokerIconField` is kept — it decides what counts as an icon field.
 *
 * No DOM: node env. The store's state (cache, in-flight map, client session) lives at module level
 * and is shared by the whole file, so every test claims a fresh account and broker ids of its own.
 */

import {afterEach, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';

const api = vi.hoisted(() => ({
    getBroker: vi.fn(),
    listBrokers: vi.fn(),
    ensurePluginIcons: vi.fn(),
    /** Endpoints the store reached that this file does not own. Must stay empty. */
    stray: [] as string[],
}));

// vi.mock is hoisted — the factories run before the imports below.
vi.mock('$lib/api', () => {
    const endpoints: Record<string, unknown> = {
        get_broker_api_v1_brokers__broker_id__get: api.getBroker,
        list_brokers_api_v1_brokers_get: api.listBrokers,
    };
    return {
        zodiosApi: new Proxy(endpoints, {
            get(target, key) {
                if (typeof key !== 'string') return undefined;
                if (key in target) return target[key];
                api.stray.push(key);
                return () => Promise.reject(new Error(`unexpected request in brokerStore icon-hydration tests: ${key}`));
            },
        }),
    };
});

vi.mock('$lib/utils/broker/brokerHelpers', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/utils/broker/brokerHelpers')>();
    return {...actual, ensurePluginIconsLoaded: api.ensurePluginIcons};
});

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {ensureBrokerIconFieldsLoaded, ensureBrokersLoaded, getBrokerInfo, invalidateBroker, mergeBrokers, refreshAllBrokers, resetBrokerStore} from './brokerStore';

let nextId = 7_000;
let accountSequence = 0;
let consoleError: MockInstance<typeof console.error>;

type Raw = Record<string, unknown>;

/** A broker as a transaction row carries it: id and name, none of the three icon fields. */
function bare(id: number): Raw {
    return {id, name: `No icons ${id}`};
}

/** An accessible list item that genuinely has no icon: the three fields, all null. */
function accessibleWithoutIcons(id: number, overrides: Raw = {}): Raw {
    return {id, name: `No icons ${id}`, icon_url: null, portal_url: null, default_import_plugin: null, user_role: 'OWNER', ...overrides};
}

/**
 * An accessible list item with icon fields. The `description` is a value only the LIST answer carries:
 * finding it in the cache proves the list — not some other source — answered for this broker.
 */
function accessibleWithIcons(id: number): Raw {
    return {
        id,
        name: `With icons ${id}`,
        description: `listed ${id}`,
        icon_url: `/api/v1/files/static/broker-${id}.png`,
        portal_url: `https://broker-${id}.example.invalid`,
        default_import_plugin: 'broker_generic_csv',
        user_role: 'OWNER',
    };
}

/** An inaccessible entry as `include_inaccessible` returns it: id, name and icon_url only. */
function inaccessible(id: number): Raw {
    return {id, name: `Hidden ${id}`, icon_url: null};
}

/** The body of `GET /brokers?include_inaccessible=true`. */
function listResponse(items: Raw[], hidden: Raw[] = []) {
    return {items, inaccessible: hidden};
}

/** What `GET /brokers/{id}` rejects with for a broker that is absent or not accessible: the backend's 404. */
function notFound(): Error {
    return Object.assign(new Error('Request failed with status code 404'), {isAxiosError: true, response: {status: 404, data: {detail: 'Broker not found'}}});
}

/** A by-id request these tests must never see, answered as the backend would for an unknown id. */
function rejectAsNotFound(): Promise<never> {
    return Promise.reject(notFound());
}

/** A by-id request answered from a fixed set of brokers (a 200), 404 for any other id. */
function serveById(...brokers: Raw[]) {
    return ({params}: {params: {broker_id: number}}) => {
        const found = brokers.find((b) => b.id === params.broker_id);
        return found ? Promise.resolve(found) : rejectAsNotFound();
    };
}

/** Lines the store itself wrote to console.error. The entityStore's `[entityStore]` line is out of scope. */
function brokerStoreConsoleErrors(): unknown[][] {
    return consoleError.mock.calls.filter(([first]) => typeof first === 'string' && first.startsWith('[brokerStore]'));
}

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((onResolve, onReject) => {
        resolve = onResolve;
        reject = onReject;
    });
    return {promise, resolve, reject};
}

/**
 * Claim a fresh account. The very first transition only resolves the identity; every later one is
 * a real session change and runs the registered resetters, `resetBrokerStore` among them. Claiming
 * one before each test is what makes the session change of the stale-answer tests a real one.
 */
function freshAccount(): void {
    transitionClientSession(`broker-icon-hydration-${++accountSequence}`);
}

/**
 * Unload the list by invalidating ANOTHER broker. `invalidate` resets `loaded` only when the id was
 * cached, so that is checked before and after: without it, "the list is unloaded" would be assumed.
 */
function unloadListByInvalidating(other: number): void {
    expect(getBrokerInfo(other), 'precondition: the broker to invalidate is cached, so invalidating it unloads the list').not.toBeNull();
    invalidateBroker(other);
    expect(getBrokerInfo(other), 'precondition: the invalidated broker left the cache').toBeNull();
}

beforeEach(() => {
    freshAccount();
    resetBrokerStore();
    api.getBroker.mockReset().mockImplementation(rejectAsNotFound);
    // No default list answer on purpose: each test that loads the list says what it answers, so a test
    // cannot run the failed-list path by accident (an `undefined` body makes the loader throw).
    api.listBrokers.mockReset().mockRejectedValue(new Error('listBrokers: no answer configured by this test'));
    api.ensurePluginIcons.mockReset().mockResolvedValue(undefined);
    api.stray.length = 0;
    // Silenced and recorded: the entityStore logs a failed list load; the store must log nothing.
    consoleError = vi.spyOn(console, 'error').mockImplementation(() => undefined);
});

afterEach(() => {
    vi.restoreAllMocks();
    expect(api.stray, 'the store reached an endpoint these tests do not own').toEqual([]);
});

describe('ensureBrokerIconFieldsLoaded — list not loaded: wait for the list, never ask by id', () => {
    it('1 · one id → exactly one list request, no by-id request; once the list answers the store has its fields; a second call sends nothing', async () => {
        const id = nextId++;
        const listed = accessibleWithIcons(id);
        api.listBrokers.mockResolvedValue(listResponse([listed]));
        api.getBroker.mockImplementation(serveById(listed));

        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id), 'the list answered for the broker: its fields are in the cache').toMatchObject({
            description: listed.description,
            icon_url: listed.icon_url,
            portal_url: listed.portal_url,
            default_import_plugin: listed.default_import_plugin,
        });
        expect.soft(api.getBroker, 'no by-id request: the list is the whole answer').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'the call waited for the list').toHaveBeenCalledTimes(1);

        await ensureBrokerIconFieldsLoaded(id);
        expect(api.listBrokers, 'a settled id is not asked again').toHaveBeenCalledTimes(1);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it('2 · N different ids at once → one list request, no by-id request', async () => {
        const ids = [nextId++, nextId++, nextId++, nextId++];
        const items = ids.map((id, i) => (i % 2 === 0 ? accessibleWithIcons(id) : accessibleWithoutIcons(id, {description: `listed ${id}`})));
        api.listBrokers.mockResolvedValue(listResponse(items));
        api.getBroker.mockImplementation(serveById(...items));

        await Promise.all(ids.map((id) => ensureBrokerIconFieldsLoaded(id)));

        for (const id of ids) {
            expect(getBrokerInfo(id), `the list answered for broker ${id}`).toMatchObject({id, description: `listed ${id}`});
        }
        expect.soft(api.getBroker, 'no by-id request for any of the N brokers').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'the N calls shared one list request').toHaveBeenCalledTimes(1);
    });

    it('2b · a call made while the list request is already in flight shares it', async () => {
        const id = nextId++;
        const listed = accessibleWithIcons(id);
        const answer = deferred<ReturnType<typeof listResponse>>();
        api.listBrokers.mockReturnValueOnce(answer.promise);
        api.getBroker.mockImplementation(serveById(listed));

        const listLoad = ensureBrokersLoaded();
        expect(api.listBrokers, 'precondition: the list request is in flight').toHaveBeenCalledTimes(1);
        const iconCall = ensureBrokerIconFieldsLoaded(id);
        answer.resolve(listResponse([listed]));
        await Promise.all([listLoad, iconCall]);

        expect(getBrokerInfo(id), 'the in-flight list answered for the broker').toMatchObject({description: listed.description});
        expect.soft(api.getBroker).not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'no second list request').toHaveBeenCalledTimes(1);
    });

    it('1b · concurrent calls for one id → one list request (request counts cannot tell per-id sharing from list sharing)', async () => {
        const id = nextId++;
        const listed = accessibleWithIcons(id);
        const answer = deferred<ReturnType<typeof listResponse>>();
        api.listBrokers.mockReturnValueOnce(answer.promise);
        api.getBroker.mockImplementation(serveById(listed));

        const first = ensureBrokerIconFieldsLoaded(id);
        const second = ensureBrokerIconFieldsLoaded(id);
        answer.resolve(listResponse([listed]));
        await Promise.all([first, second]);

        expect(getBrokerInfo(id), 'the list answered for the broker').toMatchObject({description: listed.description});
        expect.soft(api.getBroker).not.toHaveBeenCalled();
        expect.soft(api.listBrokers).toHaveBeenCalledTimes(1);
    });

    it.each([
        ['icon_url', {icon_url: '/api/v1/files/static/broker-icon.png'}],
        ['portal_icon_url', {portal_icon_url: '/api/v1/files/static/portal-icon.png'}],
        ['default_import_plugin', {default_import_plugin: 'broker_generic_csv'}],
    ])('A · makes no request at all when the cached entry already has %s', async (_field, iconField) => {
        const id = nextId++;
        mergeBrokers([{...bare(id), ...iconField}]);
        expect(getBrokerInfo(id), 'precondition: the icon field is in the cache').toMatchObject(iconField);

        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id), 'the cached entry is untouched').toMatchObject({id, ...iconField});
        expect(api.getBroker).not.toHaveBeenCalled();
        expect(api.listBrokers).not.toHaveBeenCalled();
    });
});

/**
 * With the list loaded, `BrokerIcon` used to ask `GET /brokers/{id}` for a broker the list does not
 * hold (deleted) or holds without access (inaccessible): the backend answers 404 to both, and the store
 * printed an error per broker. For a listed broker without icon fields it asked for a 200 that could add
 * nothing. Each fixture has NONE of the three icon fields, else the test would pass through test A's path.
 */
describe('ensureBrokerIconFieldsLoaded — a loaded list answers by itself', () => {
    it('3 · an id absent from the loaded list (a deleted broker) → no request of either kind', async () => {
        const listed = nextId++;
        const absent = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithIcons(listed)]));
        await ensureBrokersLoaded();
        expect(api.listBrokers, 'precondition: the list was loaded').toHaveBeenCalledTimes(1);
        expect(getBrokerInfo(listed), 'precondition: the list is in the cache').toMatchObject({id: listed});
        expect(getBrokerInfo(absent), 'precondition: the id is not in the list').toBeNull();

        await ensureBrokerIconFieldsLoaded(absent);

        expect(getBrokerInfo(absent), 'nothing invented for the absent id').toBeNull();
        expect(getBrokerInfo(listed), 'the list is still in the cache').toMatchObject({id: listed, description: `listed ${listed}`});
        expect.soft(api.getBroker, 'no by-id request for a deleted broker').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'no second list request').toHaveBeenCalledTimes(1);
    });

    it('4 · an inaccessible broker (user_role null, icon_url null) → no request, nothing on the console', async () => {
        const hidden = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([], [inaccessible(hidden)]));
        await ensureBrokersLoaded();
        expect(api.listBrokers, 'precondition: the list was loaded').toHaveBeenCalledTimes(1);
        expect(getBrokerInfo(hidden), 'precondition: cached without access and without icon').toMatchObject({id: hidden, user_role: null, icon_url: null});

        await ensureBrokerIconFieldsLoaded(hidden);

        expect(getBrokerInfo(hidden), 'the cached entry is untouched').toMatchObject({id: hidden, name: `Hidden ${hidden}`, user_role: null, icon_url: null});
        expect.soft(api.getBroker, 'no by-id request for another user broker (the backend answers 404)').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'no second list request').toHaveBeenCalledTimes(1);
        expect.soft(brokerStoreConsoleErrors(), 'the store writes nothing to the console').toEqual([]);
    });

    it('5 · an accessible broker whose three icon fields are null → no request of either kind', async () => {
        const id = nextId++;
        const listed = accessibleWithoutIcons(id);
        api.listBrokers.mockResolvedValue(listResponse([listed]));
        api.getBroker.mockImplementation(serveById(listed));
        await ensureBrokersLoaded();
        expect(api.listBrokers, 'precondition: the list was loaded').toHaveBeenCalledTimes(1);
        expect(getBrokerInfo(id), 'precondition: listed, with none of the icon fields').toMatchObject({id, icon_url: null, portal_url: null, default_import_plugin: null});

        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id), 'the cached entry is untouched').toMatchObject({id, user_role: 'OWNER', icon_url: null, portal_url: null, default_import_plugin: null});
        expect.soft(api.getBroker, 'no by-id request: it could add nothing the list did not say').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'no second list request').toHaveBeenCalledTimes(1);
    });
});

describe('ensureBrokerIconFieldsLoaded — cache generations', () => {
    it('6 · after invalidateBroker(another id) unloads the list, a call for a new id waits for a new list request, never by id', async () => {
        const other = nextId++;
        const fresh = nextId++;
        api.listBrokers.mockResolvedValueOnce(listResponse([accessibleWithIcons(other)]));
        await ensureBrokersLoaded();
        expect(api.listBrokers, 'precondition: the list was loaded').toHaveBeenCalledTimes(1);
        unloadListByInvalidating(other);

        // A broker created meanwhile: the reloaded list carries it, with none of the icon fields.
        const created = accessibleWithoutIcons(fresh, {description: `listed ${fresh}`});
        api.listBrokers.mockResolvedValueOnce(listResponse([created]));
        api.getBroker.mockImplementation(serveById(created));
        await ensureBrokerIconFieldsLoaded(fresh);

        expect(getBrokerInfo(fresh), 'the reloaded list answered for the new broker').toMatchObject({id: fresh, description: `listed ${fresh}`});
        expect.soft(api.getBroker, 'no by-id request after an invalidation').not.toHaveBeenCalled();
        expect.soft(api.listBrokers, 'one new list request').toHaveBeenCalledTimes(2);
    });

    it('G1 · invalidating another broker does not re-open a settled one', async () => {
        const invalidated = nextId++;
        const untouched = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithoutIcons(invalidated), accessibleWithoutIcons(untouched)]));
        // Both settled on the path the contract names: list not loaded → wait for it → settle.
        await Promise.all([ensureBrokerIconFieldsLoaded(invalidated), ensureBrokerIconFieldsLoaded(untouched)]);
        expect(api.listBrokers, 'precondition: both ids settled by one list request').toHaveBeenCalledTimes(1);

        unloadListByInvalidating(invalidated);
        await ensureBrokerIconFieldsLoaded(untouched);
        expect(getBrokerInfo(untouched), 'the settled broker is still cached').toMatchObject({id: untouched});
        expect.soft(api.listBrokers, 'a broker nobody invalidated stays settled: no list request').toHaveBeenCalledTimes(1);

        await ensureBrokerIconFieldsLoaded(invalidated);
        expect(getBrokerInfo(invalidated), 'the released broker came back with the list').toMatchObject({id: invalidated});
        expect.soft(api.listBrokers, 'the invalidated broker waits for a new list request').toHaveBeenCalledTimes(2);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it('G2 · invalidateBroker(id) re-opens a settled broker: the next call waits for a new list request', async () => {
        const id = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithoutIcons(id)]));
        await ensureBrokerIconFieldsLoaded(id);
        expect(api.listBrokers, 'precondition: the id is settled by one list request').toHaveBeenCalledTimes(1);

        unloadListByInvalidating(id);
        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id), 'the reloaded list answered for the broker').toMatchObject({id});
        expect.soft(api.listBrokers).toHaveBeenCalledTimes(2);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it('G3 · invalidateBroker([ids]) re-opens every listed broker, with one list request for all', async () => {
        const first = nextId++;
        const second = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithoutIcons(first), accessibleWithoutIcons(second)]));
        await Promise.all([ensureBrokerIconFieldsLoaded(first), ensureBrokerIconFieldsLoaded(second)]);
        expect(api.listBrokers, 'precondition: both ids settled by one list request').toHaveBeenCalledTimes(1);

        invalidateBroker([first, second]);
        expect(getBrokerInfo(first), 'precondition: the invalidated brokers left the cache').toBeNull();
        await Promise.all([ensureBrokerIconFieldsLoaded(first), ensureBrokerIconFieldsLoaded(second)]);

        expect(getBrokerInfo(first)).toMatchObject({id: first});
        expect(getBrokerInfo(second)).toMatchObject({id: second});
        expect.soft(api.listBrokers, 'both released, one shared list request').toHaveBeenCalledTimes(2);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it('G4 · refreshAllBrokers() starts a new cache generation: a settled id is released', async () => {
        // Settle `id`, refresh, then unload the list by invalidating ANOTHER broker — which does not
        // release `id` (G1). Only the refresh can have released it.
        const id = nextId++;
        const other = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithoutIcons(id), accessibleWithIcons(other)]));
        await ensureBrokerIconFieldsLoaded(id);
        expect(api.listBrokers, 'precondition: the id is settled by one list request').toHaveBeenCalledTimes(1);

        await refreshAllBrokers();
        expect(api.listBrokers, 'precondition: the refresh reloaded the list').toHaveBeenCalledTimes(2);
        unloadListByInvalidating(other);
        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id)).toMatchObject({id});
        expect.soft(api.listBrokers, 'the refresh released the id: it waits for a new list request').toHaveBeenCalledTimes(3);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it('G5 · resetBrokerStore() starts a new cache generation: the next call waits for a new list request', async () => {
        const id = nextId++;
        api.listBrokers.mockResolvedValue(listResponse([accessibleWithoutIcons(id)]));
        await ensureBrokerIconFieldsLoaded(id);
        expect(api.listBrokers, 'precondition: the id is settled by one list request').toHaveBeenCalledTimes(1);

        resetBrokerStore();
        expect(getBrokerInfo(id), 'precondition: the reset emptied the cache').toBeNull();
        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id)).toMatchObject({id});
        expect.soft(api.listBrokers).toHaveBeenCalledTimes(2);
        expect(api.getBroker).not.toHaveBeenCalled();
    });
});

describe('ensureBrokerIconFieldsLoaded — failures and stale answers', () => {
    it('7 · a failed list load → no by-id request, no [brokerStore] line, and the id is settled', async () => {
        const id = nextId++;
        api.listBrokers.mockRejectedValue(new Error('synthetic failure of GET /brokers'));

        await expect(ensureBrokerIconFieldsLoaded(id)).resolves.toBeUndefined();

        expect(api.listBrokers, 'the call waited for the list, which failed').toHaveBeenCalledTimes(1);
        expect(getBrokerInfo(id), 'nothing was cached').toBeNull();
        expect.soft(api.getBroker, 'a failed list is no reason to ask by id').not.toHaveBeenCalled();
        expect.soft(brokerStoreConsoleErrors(), 'the store writes nothing to the console').toEqual([]);

        await expect(ensureBrokerIconFieldsLoaded(id)).resolves.toBeUndefined();
        expect.soft(api.listBrokers, 'the failed answer settled the id: no second list request').toHaveBeenCalledTimes(1);
        expect(api.getBroker).not.toHaveBeenCalled();
    });

    it.each(['resolves', 'rejects'] as const)('8 · a list answer that %s after a client-session change settles nothing and writes nothing', async (outcome) => {
        const id = nextId++;
        const stale = deferred<ReturnType<typeof listResponse>>();
        api.listBrokers.mockReturnValueOnce(stale.promise);
        const staleCall = ensureBrokerIconFieldsLoaded(id);
        await vi.waitFor(() => expect(api.listBrokers, 'precondition: the list request is in flight').toHaveBeenCalledTimes(1));

        // Another account signs in while the list request is in flight.
        freshAccount();
        expect(getBrokerInfo(id), 'precondition: the session change reset the broker cache').toBeNull();

        if (outcome === 'resolves') stale.resolve(listResponse([accessibleWithIcons(id)]));
        else stale.reject(new Error('synthetic failure of the previous account list request'));
        await staleCall;

        expect(getBrokerInfo(id), 'the stale answer must not be merged').toBeNull();
        expect.soft(brokerStoreConsoleErrors(), 'the stale answer writes nothing to the console').toEqual([]);

        const current = accessibleWithoutIcons(id, {description: 'current account answer'});
        api.listBrokers.mockResolvedValueOnce(listResponse([current]));
        await ensureBrokerIconFieldsLoaded(id);

        expect(getBrokerInfo(id), 'the current answer is merged').toMatchObject({id, description: 'current account answer'});
        expect.soft(api.listBrokers, 'the stale answer did not settle the id: a new list request').toHaveBeenCalledTimes(2);
        expect(api.getBroker).not.toHaveBeenCalled();
    });
});
