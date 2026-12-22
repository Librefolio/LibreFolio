import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, AxiosHeaders, CanceledError, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {ZodiosError} from '@zodios/core';
import {get} from 'svelte/store';

import {createEntityStore, type EntityStore} from './entityStore';

interface Item {
    id: number;
    name: string;
}

function normalize(raw: Record<string, unknown>): Item {
    return {
        id: Number(raw.id),
        name: String(raw.name),
    };
}

describe('createEntityStore session reset', () => {
    it('clears loaded entries without starting another request', async () => {
        const loader = vi.fn().mockResolvedValue([{id: 1, name: 'User A broker'}]);
        const store = createEntityStore<Item, number>({
            loader,
            getId: (item) => item.id,
            normalize,
        });

        await store.ensureLoaded();
        expect(store.getAll()).toEqual([{id: 1, name: 'User A broker'}]);

        store.reset();
        expect(store.getAll()).toEqual([]);
        expect(store.isLoaded()).toBe(false);
        expect(loader).toHaveBeenCalledOnce();
    });

    it('discards a load that resolves after reset', async () => {
        let resolveFirst: (items: unknown[]) => void = () => undefined;
        const loader = vi
            .fn()
            .mockImplementationOnce(
                () =>
                    new Promise<unknown[]>((resolve) => {
                        resolveFirst = resolve;
                    }),
            )
            .mockResolvedValueOnce([{id: 2, name: 'User B broker'}]);
        const store = createEntityStore<Item, number>({
            loader,
            getId: (item) => item.id,
            normalize,
        });

        const staleLoad = store.ensureLoaded();
        store.reset();
        resolveFirst([{id: 1, name: 'User A broker'}]);
        await staleLoad;

        expect(store.getAll()).toEqual([]);
        await store.ensureLoaded();
        expect(store.getAll()).toEqual([{id: 2, name: 'User B broker'}]);
    });
});

/**
 * A failed load and the console (frontend rules, «API errors in the console»). The API client already writes every
 * unexpected API failure, one safe line (`lib/api/apiErrorConsole.ts`): the store adds nothing of its own for one, and
 * never prints an error object whole — an Axios error holds the request's body and configuration, a `ZodiosError`
 * message embeds the whole answer it refused. A failure that is not the API's (a defect in a loader or in `normalize`)
 * is written once, as text. Either way the load still fails quietly for the caller: `get()` is null, `loaded` stays
 * false, and the next `ensureLoaded()` asks again.
 *
 * Every console method is watched, not only `error`: a line moved to `warn` is still a line. The secret is a string
 * this test planted in the request body, the answer and the message: no argument of any call may carry it.
 */
describe('createEntityStore — a failed load and the console', () => {
    const SECRET = 'secret-0f9c-do-not-print';
    const METHODS = ['error', 'warn', 'log', 'info', 'debug'] as const;
    type Line = {method: (typeof METHODS)[number]; args: unknown[]};

    let lines: Line[] = [];

    beforeEach(() => {
        lines = [];
        for (const method of METHODS) {
            vi.spyOn(console, method).mockImplementation((...args: unknown[]) => {
                lines.push({method, args});
            });
        }
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    /** What a line holds, for a red's message: the type of each argument, and whether one carries the secret. */
    function describeLines(): string {
        return JSON.stringify(lines.map(({method, args}) => ({method, args: args.map((arg) => (typeof arg === 'string' ? arg : `<${arg === null ? 'null' : typeof arg}${arg instanceof Error ? ` ${arg.name}` : ''}>`))})));
    }

    /** Does any argument of any line carry the secret? An object is searched through its own text and its JSON. */
    function secretPrinted(): boolean {
        return lines.some(({args}) =>
            args.some((arg) => {
                if (typeof arg === 'string') return arg.includes(SECRET);
                let text = String(arg);
                try {
                    text += JSON.stringify(arg);
                } catch {
                    // A circular object: its text is all there is to search.
                }
                if (arg instanceof Error) text += arg.message;
                return text.includes(SECRET);
            }),
        );
    }

    function storeWith(loader: () => Promise<unknown[]>, normalizeItem: (raw: Record<string, unknown>) => Item = normalize) {
        return createEntityStore<Item, number>({loader, getId: (item) => item.id, normalize: normalizeItem});
    }

    /** A 404 as axios rejects with it (lib/core/settle.js): the request body and the answer both carry the secret. */
    function axios404(): AxiosError {
        const config = {headers: new AxiosHeaders(), method: 'get', url: '/api/v1/brokers', data: JSON.stringify({token: SECRET})} as InternalAxiosRequestConfig;
        const response: AxiosResponse = {status: 404, statusText: 'Not Found', headers: {}, config, request: {}, data: {detail: `nothing here for ${SECRET}`}};
        return new AxiosError('Request failed with status code 404', AxiosError.ERR_BAD_REQUEST, config, {}, response);
    }

    /**
     * A request canceled as axios rejects it. At run time `CanceledError` takes `(message, config, request)` and sets
     * `ERR_CANCELED` itself (lib/cancel/CanceledError.js); its declaration only inherits AxiosError's constructor, hence
     * the cast to the real signature.
     */
    function canceled(): AxiosError {
        const Canceled = CanceledError as unknown as new (message: string, config: InternalAxiosRequestConfig, request: unknown) => AxiosError;
        const error = new Canceled(`canceled while sending ${SECRET}`, {headers: new AxiosHeaders(), data: JSON.stringify({token: SECRET})} as InternalAxiosRequestConfig, {});
        expect(error.code, 'premise: the error is a cancellation').toBe(AxiosError.ERR_CANCELED);
        return error;
    }

    /** The API's failures: what the API client has already written its own line for (a cancellation: none is owed). */
    const apiFailures: Array<[string, () => Error]> = [
        ['an AxiosError carrying a 404 answer', axios404],
        ['a canceled request (CanceledError, ERR_CANCELED)', canceled],
        ['a ZodiosError whose message embeds the refused answer', () => new ZodiosError(`Zodios: Invalid response from endpoint 'get /api/v1/brokers' received: {"name":"${SECRET}"}`, undefined, {name: SECRET})],
        ['an Error whose cause is an AxiosError', () => new Error(`could not load: ${SECRET}`, {cause: axios404()})],
        ['an Error whose originalError is an AxiosError', () => Object.assign(new Error(`could not load: ${SECRET}`), {originalError: axios404()})],
    ];

    for (const [what, failure] of apiFailures) {
        it(`${what}: the store writes nothing to the console, and the load fails quietly`, async () => {
            const loader = vi.fn(() => Promise.reject(failure()));
            const store = storeWith(loader);

            // The barrier: the load has run to its end, catch included, before the absence is read.
            await expect(store.ensureLoaded()).resolves.toBeUndefined();
            expect(loader, 'the loader was asked').toHaveBeenCalledOnce();
            expect(store.isLoaded(), 'a failed load leaves the store not loaded').toBe(false);
            expect(store.get(1)).toBeNull();

            expect(secretPrinted(), `no console argument carries the secret: ${describeLines()}`).toBe(false);
            expect(
                lines.every(({args}) => args.every((arg) => typeof arg === 'string')),
                `no error object is printed whole: ${describeLines()}`,
            ).toBe(true);
            expect(lines, `the API client already wrote this failure: the store adds no line of its own: ${describeLines()}`).toEqual([]);
        });
    }

    const defects: Array<[string, string, () => ReturnType<typeof storeWith>]> = [
        [
            'the loader throws a TypeError',
            'boom from the loader',
            () =>
                storeWith(() => {
                    throw new TypeError('boom from the loader');
                }),
        ],
        [
            'normalize throws',
            'boom from normalize',
            () =>
                storeWith(
                    () => Promise.resolve([{id: 1, name: 'A broker'}]),
                    () => {
                        throw new TypeError('boom from normalize');
                    },
                ),
        ],
    ];

    for (const [what, message, build] of defects) {
        it(`${what} (not the API's failure): one console line, every argument a string, the message in it`, async () => {
            const store = build();

            await expect(store.ensureLoaded()).resolves.toBeUndefined();
            expect(store.isLoaded()).toBe(false);

            const mine = lines.filter(({args}) => typeof args[0] === 'string' && args[0].startsWith('[entityStore]'));
            expect(mine, `exactly one [entityStore] line: ${describeLines()}`).toHaveLength(1);
            expect(lines, `and no other console line: ${describeLines()}`).toHaveLength(1);
            const [line] = mine;
            expect(line.method, 'the line is an error').toBe('error');
            expect(
                line.args.every((arg) => typeof arg === 'string'),
                `every argument is a string, never the error object: ${describeLines()}`,
            ).toBe(true);
            expect(
                line.args.some((arg) => typeof arg === 'string' && arg.includes(message)),
                `the error's message is in the line: ${describeLines()}`,
            ).toBe(true);
        });
    }

    it('after a failure, the next ensureLoaded asks the loader again, and a success loads', async () => {
        const loader = vi
            .fn<() => Promise<unknown[]>>()
            .mockImplementationOnce(() => Promise.reject(axios404()))
            .mockResolvedValueOnce([{id: 1, name: 'A broker'}]);
        const store = storeWith(loader);

        await store.ensureLoaded();
        expect(store.isLoaded()).toBe(false);
        expect(store.get(1)).toBeNull();

        await store.ensureLoaded();
        expect(loader, 'the second ensureLoaded asked again').toHaveBeenCalledTimes(2);
        expect(store.isLoaded()).toBe(true);
        expect(store.get(1)).toEqual({id: 1, name: 'A broker'});
    });
});

/**
 * `load()` and `markStale()` — what a session cache needs of the store (the asset catalogue is asked once per session and
 * again only after a change).
 *
 * `load()` is `ensureLoaded()` for a caller that must know the answer failed: it rejects with the loader's failure, where
 * `ensureLoaded()` keeps swallowing it; the two share one request in flight.
 *
 * `markStale()` says «what you hold is old», without throwing it away: `get`/`getAll` keep answering, `version` does not
 * move, `isLoaded()` turns false and the next call asks again. A request already in flight was asked before the change:
 * its answer is not applied, a caller arriving after the mark does not settle on it, and the callers who were already
 * waiting resolve only once an answer asked after the mark is applied.
 *
 * No clock: every request is answered by hand, and `flush()` is one macrotask turn, which runs every queued promise
 * continuation. The cases hold whether the request asked after a mark leaves at once or when the old one has answered.
 */
type SessionStore = EntityStore<Item, number> & {load: () => Promise<void>; markStale: () => void};
type Method = 'load' | 'ensureLoaded';

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((done, fail) => {
        resolve = done;
        reject = fail;
    });
    return {promise, resolve, reject};
}

/** What a promise has done so far. The handlers are attached at once, so a rejection is never left unhandled. */
function track(promise: Promise<unknown>) {
    const state: {status: 'pending' | 'fulfilled' | 'rejected'; reason?: unknown} = {status: 'pending'};
    void promise.then(
        () => {
            state.status = 'fulfilled';
        },
        (reason: unknown) => {
            state.status = 'rejected';
            state.reason = reason;
        },
    );
    return state;
}

const flush = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

/** A store whose every request the test answers by hand, in `requests`, oldest first. */
function handAnswered() {
    const requests: Array<ReturnType<typeof deferred<unknown[]>>> = [];
    const loader = vi.fn(() => {
        const request = deferred<unknown[]>();
        requests.push(request);
        return request.promise;
    });
    const store = createEntityStore<Item, number>({loader, getId: (item) => item.id, normalize}) as SessionStore;
    expect(typeof store.load, 'createEntityStore exposes no load(): a caller cannot tell a failed load from an empty one').toBe('function');
    expect(typeof store.markStale, 'createEntityStore exposes no markStale(): it can only throw entries away, or keep serving old ones').toBe('function');
    return {store, loader, requests};
}

const OLD: Item[] = [{id: 1, name: 'before the change'}];
const NEW: Item[] = [
    {id: 2, name: 'added by the change'},
    {id: 1, name: 'after the change'},
];

/** A store that has loaded `OLD` with one request. */
async function loadedStore() {
    const handle = handAnswered();
    const first = handle.store.load();
    handle.requests[0].resolve(OLD);
    await first;
    expect(handle.store.getAll(), 'premise: the store holds the first answer').toEqual(OLD);
    return handle;
}

describe('createEntityStore — load()', () => {
    beforeEach(() => {
        // A loader's own failure (not the API's) is written by `ensureLoaded`: its line is not these cases' subject.
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('loads once, resolves when the entries are in, and asks nothing more while they are fresh', async () => {
        const {store, loader, requests} = handAnswered();
        const before = get(store.version);

        const first = store.load();
        const state = track(first);
        await flush();
        expect(state.status, 'load() resolved before the loader answered').toBe('pending');
        requests[0].resolve(OLD);
        await first;

        expect(store.getAll()).toEqual(OLD);
        expect(store.isLoaded()).toBe(true);
        expect(get(store.version)).toBeGreaterThan(before);
        await store.load();
        await store.ensureLoaded();
        expect(loader).toHaveBeenCalledOnce();
    });

    it('rejects with the loader’s failure, leaves the store not loaded, and the next load asks again', async () => {
        const {store, loader, requests} = handAnswered();
        const failure = new Error('synthetic: network down');

        const first = store.load();
        requests[0].reject(failure);

        await expect(first).rejects.toBe(failure);
        expect(store.isLoaded()).toBe(false);
        expect(store.getAll()).toEqual([]);

        const second = store.load();
        expect(loader, 'the next load() asked again').toHaveBeenCalledTimes(2);
        requests[1].resolve(NEW);
        await second;
        expect(store.getAll()).toEqual(NEW);
    });

    it.each<[Method, Method]>([
        ['load', 'ensureLoaded'],
        ['ensureLoaded', 'load'],
        ['load', 'load'],
    ])('%s() then %s() share one request in flight, and both resolve on its answer', async (first, second) => {
        const {store, loader, requests} = handAnswered();

        const a = store[first]();
        const b = store[second]();
        expect(loader).toHaveBeenCalledOnce();
        requests[0].resolve(OLD);
        await Promise.all([a, b]);

        expect(store.getAll()).toEqual(OLD);
        expect(loader).toHaveBeenCalledOnce();
    });

    it.each<[Method, Method]>([
        ['load', 'ensureLoaded'],
        ['ensureLoaded', 'load'],
    ])('a shared request that fails: %s() then %s() — load() rejects, ensureLoaded() still resolves', async (first, second) => {
        const {store, loader, requests} = handAnswered();
        const failure = new Error('synthetic: network down');

        const states = {[first]: track(store[first]()), [second]: track(store[second]())} as Record<Method, ReturnType<typeof track>>;
        expect(loader).toHaveBeenCalledOnce();
        requests[0].reject(failure);
        await flush();

        expect(states.ensureLoaded.status, 'ensureLoaded keeps swallowing').toBe('fulfilled');
        expect(states.load.status).toBe('rejected');
        expect(states.load.reason).toBe(failure);
    });
});

describe('createEntityStore — markStale()', () => {
    beforeEach(() => {
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    it.each<[Method]>([['load'], ['ensureLoaded']])('keeps the entries and the version, asks nothing by itself; the next %s() asks again and replaces them', async (method) => {
        const {store, loader, requests} = await loadedStore();
        const version = get(store.version);

        store.markStale();
        await flush();

        expect(store.isLoaded()).toBe(false);
        expect(store.get(1), 'get() still answers with what it holds').toEqual(OLD[0]);
        expect(store.getAll()).toEqual(OLD);
        expect(get(store.version), 'nothing a view shows changed: the version stays').toBe(version);
        expect(loader, 'a mark is not a request').toHaveBeenCalledOnce();

        const next = store[method]();
        expect(loader).toHaveBeenCalledTimes(2);
        expect(store.getAll(), 'the old entries answer while the new request is in flight').toEqual(OLD);
        requests[1].resolve(NEW);
        await next;

        expect(store.getAll(), 'the new answer replaces the entries and their order').toEqual(NEW);
        expect(store.isLoaded()).toBe(true);
        expect(get(store.version)).toBeGreaterThan(version);
    });

    it('a refresh that fails after a mark keeps the old entries, rejects load(), and the next call asks again', async () => {
        const {store, loader, requests} = await loadedStore();
        store.markStale();

        const refresh = store.load();
        requests[1].reject(new Error('synthetic: network down'));

        await expect(refresh).rejects.toThrow('synthetic: network down');
        expect(store.getAll()).toEqual(OLD);
        expect(store.isLoaded()).toBe(false);
        const again = store.load();
        expect(loader).toHaveBeenCalledTimes(3);
        requests[2].resolve(NEW);
        await again;
        expect(store.getAll()).toEqual(NEW);
    });

    it.each<[Method, Method]>([
        ['load', 'load'],
        ['ensureLoaded', 'ensureLoaded'],
        ['load', 'ensureLoaded'],
        ['ensureLoaded', 'load'],
    ])('a request in flight at the mark is not applied: %s() before it and %s() after it both wait for a newer answer', async (before, after) => {
        const {store, loader, requests} = handAnswered();
        const earlier = track(store[before]());
        store.markStale();
        const later = track(store[after]());

        requests[0].resolve(OLD);
        await flush();

        expect(store.getAll(), 'an answer asked before the change was applied').toEqual([]);
        expect(store.isLoaded()).toBe(false);
        expect(earlier.status, 'the caller who was waiting settled on the old answer').toBe('pending');
        expect(later.status, 'the caller who came after the mark settled on the old answer').toBe('pending');
        expect(loader, 'one new request, for both').toHaveBeenCalledTimes(2);

        requests[1].resolve(NEW);
        await flush();
        expect(earlier.status).toBe('fulfilled');
        expect(later.status).toBe('fulfilled');
        expect(store.getAll()).toEqual(NEW);
        expect(store.isLoaded()).toBe(true);
        expect(loader).toHaveBeenCalledTimes(2);
    });

    it.each<[Method]>([['load'], ['ensureLoaded']])('with nobody arriving after the mark, a waiting %s() still gets an answer asked after it', async (method) => {
        const {store, loader, requests} = handAnswered();
        const waiting = track(store[method]());
        store.markStale();

        requests[0].resolve(OLD);
        await flush();

        expect(store.getAll()).toEqual([]);
        expect(waiting.status).toBe('pending');
        expect(loader, 'nobody else will ask: the store does, or this caller never resolves').toHaveBeenCalledTimes(2);
        requests[1].resolve(NEW);
        await flush();
        expect(waiting.status).toBe('fulfilled');
        expect(store.getAll()).toEqual(NEW);
    });

    it('the old answer arriving last does not overwrite the newer one', async () => {
        const {store, loader, requests} = handAnswered();
        const earlier = track(store.load());
        store.markStale();
        const later = track(store.load());
        await flush();

        // Two designs are allowed: the new request leaves at once, or once the old one has answered. Only the first lets
        // the old answer arrive last; the second is answered in the only order it can be.
        if (loader.mock.calls.length === 2) {
            requests[1].resolve(NEW);
            await flush();
            requests[0].resolve(OLD);
        } else {
            requests[0].resolve(OLD);
            await flush();
            expect(loader).toHaveBeenCalledTimes(2);
            requests[1].resolve(NEW);
        }
        await flush();

        expect(store.getAll()).toEqual(NEW);
        expect(store.isLoaded()).toBe(true);
        expect([earlier.status, later.status]).toEqual(['fulfilled', 'fulfilled']);
    });

    it('a second mark, on a refresh already in flight, discards that refresh too, and the shown entries stay until a newer answer', async () => {
        const {store, loader, requests} = await loadedStore();
        store.markStale();
        const waiting = track(store.load());
        expect(loader).toHaveBeenCalledTimes(2);
        store.markStale();

        requests[1].resolve([{id: 3, name: 'asked between the two changes'}]);
        await flush();

        expect(store.getAll()).toEqual(OLD);
        expect(waiting.status).toBe('pending');
        expect(loader).toHaveBeenCalledTimes(3);
        requests[2].resolve(NEW);
        await flush();
        expect(waiting.status).toBe('fulfilled');
        expect(store.getAll()).toEqual(NEW);
    });

    it('when the request asked after the mark fails, a waiting load() rejects, a waiting ensureLoaded() resolves, and nothing old is applied', async () => {
        const {store, loader, requests} = handAnswered();
        const quiet = track(store.ensureLoaded());
        const loud = track(store.load());
        store.markStale();
        requests[0].resolve(OLD);
        await flush();
        expect(loader).toHaveBeenCalledTimes(2);

        const failure = new Error('synthetic: network down');
        requests[1].reject(failure);
        await flush();

        expect(quiet.status).toBe('fulfilled');
        expect(loud.status).toBe('rejected');
        expect(loud.reason).toBe(failure);
        expect(store.getAll()).toEqual([]);
        expect(store.isLoaded()).toBe(false);
        const again = store.load();
        expect(loader).toHaveBeenCalledTimes(3);
        requests[2].resolve(NEW);
        await again;
        expect(store.getAll()).toEqual(NEW);
    });
});

/**
 * `refreshAll()` («Aggiorna») throws the entries away and asks again. A caller already waiting on the request it replaces
 * must not be told «done» over an empty store: it waits for the refreshed answer, and neither the old answer nor the old
 * request's failure reaches it. `reset()` alone (the account changed) keeps releasing its waiters, and asks nothing.
 */
describe('createEntityStore — refreshAll() and reset() while a request is in flight', () => {
    beforeEach(() => {
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    /** How the replaced request ends. */
    const endings: Array<[string, (request: ReturnType<typeof deferred<unknown[]>>) => void]> = [
        ['answers', (request) => request.resolve(OLD)],
        ['fails', (request) => request.reject(new Error('synthetic: the replaced request failed'))],
    ];

    describe.each<[Method]>([['load'], ['ensureLoaded']])('a %s() waiting when refreshAll() is called', (method) => {
        it.each(endings)('stays waiting when the old request %s, and resolves on the refreshed answer', async (_how, end) => {
            const {store, loader, requests} = handAnswered();
            const waiting = track(store[method]());
            const refresh = track(store.refreshAll());
            expect(loader).toHaveBeenCalledTimes(2);

            end(requests[0]);
            await flush();

            expect(waiting.status, 'the waiting caller was released over an empty store').toBe('pending');
            expect(store.getAll()).toEqual([]);
            expect(store.isLoaded()).toBe(false);
            expect(loader, 'it waits for the refresh already asked').toHaveBeenCalledTimes(2);

            requests[1].resolve(NEW);
            await flush();
            expect(waiting.status).toBe('fulfilled');
            expect(refresh.status).toBe('fulfilled');
            expect(store.getAll()).toEqual(NEW);
            expect(loader).toHaveBeenCalledTimes(2);
        });
    });

    it('when the refreshed request fails, the waiting load() rejects with that failure, the waiting ensureLoaded() resolves', async () => {
        const {store, loader, requests} = handAnswered();
        const quiet = track(store.ensureLoaded());
        const loud = track(store.load());
        const refresh = track(store.refreshAll());
        requests[0].resolve(OLD);
        await flush();

        const failure = new Error('synthetic: the refresh failed');
        requests[1].reject(failure);
        await flush();

        expect(loud.status).toBe('rejected');
        expect(loud.reason).toBe(failure);
        expect([quiet.status, refresh.status]).toEqual(['fulfilled', 'fulfilled']);
        expect(store.getAll()).toEqual([]);
        expect(loader).toHaveBeenCalledTimes(2);
    });

    it('a second refreshAll() replaces the first: the waiting load() resolves only on the last answer', async () => {
        const {store, loader, requests} = handAnswered();
        const waiting = track(store.load());
        void store.refreshAll();
        void store.refreshAll();
        expect(loader).toHaveBeenCalledTimes(3);

        requests[0].resolve(OLD);
        requests[1].resolve([{id: 3, name: 'the refresh that was replaced'}]);
        await flush();

        expect(waiting.status).toBe('pending');
        expect(store.getAll()).toEqual([]);
        requests[2].resolve(NEW);
        await flush();
        expect(waiting.status).toBe('fulfilled');
        expect(store.getAll()).toEqual(NEW);
        expect(loader).toHaveBeenCalledTimes(3);
    });

    it('guard — the old answer arriving after the refreshed one changes nothing', async () => {
        const {store, loader, requests} = handAnswered();
        const waiting = track(store.load());
        void store.refreshAll();

        requests[1].resolve(NEW);
        await flush();
        requests[0].resolve(OLD);
        await flush();

        expect(waiting.status).toBe('fulfilled');
        expect(store.getAll()).toEqual(NEW);
        expect(loader).toHaveBeenCalledTimes(2);
    });

    describe.each<[Method]>([['load'], ['ensureLoaded']])('guard — a %s() waiting when reset() alone is called', (method) => {
        it.each(endings)('resolves when the old request %s, with nothing applied and no new request', async (_how, end) => {
            const {store, loader, requests} = handAnswered();
            const waiting = track(store[method]());

            store.reset();
            end(requests[0]);
            await flush();

            expect(waiting.status).toBe('fulfilled');
            expect(store.getAll()).toEqual([]);
            expect(store.isLoaded()).toBe(false);
            expect(loader).toHaveBeenCalledOnce();
        });
    });

    it('guard — reset() after a refreshAll() still releases every waiter, applies nothing and asks nothing more', async () => {
        const {store, loader, requests} = handAnswered();
        const waiting = track(store.load());
        const refresh = track(store.refreshAll());
        store.reset();

        requests[0].resolve(OLD);
        requests[1].resolve(NEW);
        await flush();

        expect([waiting.status, refresh.status]).toEqual(['fulfilled', 'fulfilled']);
        expect(store.getAll()).toEqual([]);
        expect(store.isLoaded()).toBe(false);
        expect(loader).toHaveBeenCalledTimes(2);
    });
});
