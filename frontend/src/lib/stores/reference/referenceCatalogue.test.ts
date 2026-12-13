/**
 * referenceCatalogue — a reference list lasts the session and is asked again only when it changed (PERF-1).
 *
 * The contract of `createReferenceCatalogue(key, fetch)`:
 *   - `load()` asks once and concurrent callers share the request; later calls get the same answer with no request;
 *   - `peek()` is the last answer of this session, kept (stale) after `invalidate()`;
 *   - a failure rejects every waiter, is not kept, moves no version and leaves `peek()` as it was;
 *   - `invalidate()` makes the next `load()` ask again; a request that is out when it happens is superseded: its
 *     waiters get the answer of a request made after the invalidation, never the older one;
 *   - `refresh()` is `invalidate()` then `load()`; `reset()` forgets everything;
 *   - an account change forgets the answer; waiters of a request that is out reject with an error for which
 *     `isCatalogueSessionChange` is true, and the old account's answer is never stored;
 *   - «Aggiorna» (`requestPortfolioRefresh`) invalidates; a portfolio mutation and a price catch-up do not.
 *
 * Node environment, no API: the fetch is the test's own function. `clientSession` and the mutation bus are the real
 * ones. Each case builds a catalogue under a key of its own and starts on an account of its own; the first transition
 * of the file only resolves the identity (it runs no resetter), which `beforeAll` consumes.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, registerPortfolioMutationListener, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {createReferenceCatalogue, isCatalogueSessionChange} from './referenceCatalogue';

let accounts = 0;
const nextAccount = () => transitionClientSession(`reference-catalogue-${++accounts}`);
let keys = 0;

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

/** A catalogue of its own over a fetch of its own. Each answer is queued by the case that expects it. */
function catalogue() {
    const fetch = vi.fn<() => Promise<string>>(() => Promise.reject(new Error('unplanned catalogue read')));
    return {fetch, store: createReferenceCatalogue(`perf1.referenceCatalogue.${++keys}`, fetch)};
}

/** The next read of `fetch`, held until the case answers it. */
function queue(fetch: ReturnType<typeof catalogue>['fetch']) {
    const reply = deferred<string>();
    fetch.mockImplementationOnce(() => reply.promise);
    return reply;
}

/** How a load ended, observed at once so that a rejection is never left unhandled. */
function outcome<T>(promise: Promise<T>): Promise<{value: T} | {error: unknown}> {
    return promise.then(
        (value) => ({value}),
        (error: unknown) => ({error}),
    );
}

beforeAll(() => {
    nextAccount();
});

beforeEach(() => {
    nextAccount();
});

describe('referenceCatalogue — one request for the session’s answer', () => {
    it('asks once: concurrent callers share the request, and a later load asks nothing', async () => {
        const {fetch, store} = catalogue();
        const reply = queue(fetch);

        const first = store.load();
        const second = store.load();
        reply.resolve('answer');

        await expect(Promise.all([first, second])).resolves.toEqual(['answer', 'answer']);
        await expect(store.load()).resolves.toBe('answer');
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it('peek is undefined until the answer is in, then the answer; the version moves with it', async () => {
        const {fetch, store} = catalogue();
        const reply = queue(fetch);
        const before = get(store.version);

        const loading = store.load();
        expect(store.peek()).toBeUndefined();
        reply.resolve('answer');
        await loading;

        expect(store.peek()).toBe('answer');
        expect(get(store.version)).not.toBe(before);
    });
});

describe('referenceCatalogue — a failure is not an answer', () => {
    it('rejects every waiter, keeps nothing, moves no version, and the next load asks again', async () => {
        const {fetch, store} = catalogue();
        const failing = queue(fetch);
        const before = get(store.version);
        const first = outcome(store.load());
        const second = outcome(store.load());
        const failure = new Error('offline');

        failing.reject(failure);

        await expect(first).resolves.toEqual({error: failure});
        await expect(second).resolves.toEqual({error: failure});
        expect(isCatalogueSessionChange(failure), 'an ordinary failure is no session change').toBe(false);
        expect(store.peek()).toBeUndefined();
        expect(get(store.version)).toBe(before);
        expect(fetch).toHaveBeenCalledTimes(1);

        queue(fetch).resolve('answer');
        await expect(store.load()).resolves.toBe('answer');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('after an invalidation, a failed read keeps the previous answer in peek and asks again at the next load', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        store.invalidate();
        const failing = queue(fetch);
        const before = get(store.version);

        const failed = outcome(store.load());
        failing.reject(new Error('offline'));

        await expect(failed).resolves.toHaveProperty('error');
        expect(store.peek()).toBe('first');
        expect(get(store.version)).toBe(before);
        queue(fetch).resolve('second');
        await expect(store.load()).resolves.toBe('second');
        expect(fetch).toHaveBeenCalledTimes(3);
    });
});

describe('referenceCatalogue — invalidation', () => {
    it('invalidate keeps the last answer in peek, moves the version, and the next load asks again', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        const before = get(store.version);
        const reply = queue(fetch);

        store.invalidate();

        expect(store.peek()).toBe('first');
        expect(get(store.version)).not.toBe(before);
        const loading = store.load();
        reply.resolve('second');
        await expect(loading).resolves.toBe('second');
        expect(store.peek()).toBe('second');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('refresh asks again and resolves to the new answer', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        queue(fetch).resolve('second');

        await expect(store.refresh()).resolves.toBe('second');

        expect(store.peek()).toBe('second');
        await expect(store.load()).resolves.toBe('second');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('invalidated while a request is out: a new load starts a new one at once and shares it, and every waiter gets its answer', async () => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const newer = queue(fetch);
        const before = store.load();

        store.invalidate();
        const after = store.load();
        const shared = store.load();

        expect(fetch, 'the new request is out without waiting for the older one').toHaveBeenCalledTimes(2);
        older.resolve('older');
        newer.resolve('newer');
        await expect(Promise.all([before, after, shared])).resolves.toEqual(['newer', 'newer', 'newer']);
        expect(store.peek()).toBe('newer');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('the older answer arriving last is never stored', async () => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const newer = queue(fetch);
        const before = store.load();
        store.invalidate();
        const after = store.load();

        newer.resolve('newer');
        await expect(after).resolves.toBe('newer');
        older.resolve('older');

        await expect(before).resolves.toBe('newer');
        expect(store.peek()).toBe('newer');
        await expect(store.load()).resolves.toBe('newer');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('invalidated while a request is out with nobody loading again: its waiter still gets an answer asked after it', async () => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const newer = queue(fetch);
        const waiting = store.load();

        store.invalidate();
        older.resolve('older');

        await vi.waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
        newer.resolve('newer');
        await expect(waiting).resolves.toBe('newer');
        expect(store.peek()).toBe('newer');
    });

    it('a failure of the newer request rejects the waiters of the superseded one too', async () => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const newer = queue(fetch);
        const before = outcome(store.load());
        store.invalidate();
        const after = outcome(store.load());
        const failure = new Error('offline');

        older.resolve('older');
        newer.reject(failure);

        await expect(before).resolves.toEqual({error: failure});
        await expect(after).resolves.toEqual({error: failure});
        expect(store.peek()).toBeUndefined();
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('reset forgets everything: no answer left to peek, the version moves, the next load asks', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        const before = get(store.version);

        store.reset();

        expect(store.peek()).toBeUndefined();
        expect(get(store.version)).not.toBe(before);
        queue(fetch).resolve('second');
        await expect(store.load()).resolves.toBe('second');
        expect(fetch).toHaveBeenCalledTimes(2);
    });
});

describe('referenceCatalogue — another account never sees this one’s answer', () => {
    it('an account change forgets the answer and moves the version, and the next load asks for the new account', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('for the first account');
        await store.load();
        const before = get(store.version);

        nextAccount();

        expect(store.peek()).toBeUndefined();
        expect(get(store.version)).not.toBe(before);
        queue(fetch).resolve('for the second account');
        await expect(store.load()).resolves.toBe('for the second account');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it.each(['answers', 'fails'] as const)('a request out across an account change that then %s: its waiters reject as a session change, nothing is stored', async (end) => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const first = outcome(store.load());
        const second = outcome(store.load());

        nextAccount();
        if (end === 'answers') older.resolve('for the first account');
        else older.reject(new Error('offline'));

        for (const waiter of [await first, await second]) {
            expect(waiter).toHaveProperty('error');
            expect(isCatalogueSessionChange((waiter as {error: unknown}).error)).toBe(true);
        }
        expect(store.peek()).toBeUndefined();
        expect(fetch, 'nothing is asked on the old waiters’ behalf').toHaveBeenCalledTimes(1);
        queue(fetch).resolve('for the second account');
        await expect(store.load()).resolves.toBe('for the second account');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('the new account asks at once, without waiting for the old request, whose late answer changes nothing', async () => {
        const {fetch, store} = catalogue();
        const older = queue(fetch);
        const newer = queue(fetch);
        const first = outcome(store.load());

        nextAccount();
        const second = store.load();
        expect(fetch).toHaveBeenCalledTimes(2);
        newer.resolve('for the second account');
        await expect(second).resolves.toBe('for the second account');
        older.resolve('for the first account');

        const old = await first;
        expect(old).toHaveProperty('error');
        expect(isCatalogueSessionChange((old as {error: unknown}).error)).toBe(true);
        expect(store.peek()).toBe('for the second account');
        await expect(store.load()).resolves.toBe('for the second account');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('isCatalogueSessionChange is false for what is not one', () => {
        expect(isCatalogueSessionChange(new Error('offline'))).toBe(false);
        expect(isCatalogueSessionChange(undefined)).toBe(false);
        expect(isCatalogueSessionChange(null)).toBe(false);
        expect(isCatalogueSessionChange('session changed')).toBe(false);
    });
});

describe('referenceCatalogue — the portfolio bus', () => {
    it('«Aggiorna» invalidates: peek keeps the answer, the next load asks again', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        const reply = queue(fetch);

        requestPortfolioRefresh();

        expect(store.peek()).toBe('first');
        const loading = store.load();
        reply.resolve('second');
        await expect(loading).resolves.toBe('second');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('a portfolio mutation and a price catch-up invalidate nothing', async () => {
        const {fetch, store} = catalogue();
        queue(fetch).resolve('first');
        await store.load();
        const heard: string[] = [];
        const stop = registerPortfolioMutationListener('perf1.referenceCatalogue.control', (signal) => heard.push(signal.kind));

        try {
            notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
            notifyPricesCaughtUp();
        } finally {
            stop();
        }

        expect(heard, 'precondition: both signals did go out').toEqual(['mutation', 'prices']);
        await expect(store.load()).resolves.toBe('first');
        expect(fetch).toHaveBeenCalledTimes(1);
    });
});
