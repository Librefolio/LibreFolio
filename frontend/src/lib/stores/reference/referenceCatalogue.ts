/**
 * referenceCatalogue.ts — a list the server holds for everybody on screen (the plugins of a family, the configured FX
 * routes, the users' names): asked once per session, shared by every reader, asked again only when it changes
 * (performance rule E1, 04/12/2026). No time limit.
 *
 * - concurrent readers share one request; a failed read is not kept, and the next reader asks again;
 * - `invalidate()` marks the answer old and keeps it for the readers on screen (`peek()`); a request that was out
 *   hands its waiters the answer of a request made after the change, never the older one;
 * - «Aggiorna» invalidates;
 * - an account change forgets everything: a request that was out rejects (`isCatalogueSessionChange`), so one account
 *   never receives another's answer.
 */
import {writable, type Readable} from 'svelte/store';

import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

export interface ReferenceCatalogue<T> {
    /** The session's answer: asked once, shared by concurrent callers; rejects when the read fails. */
    load(): Promise<T>;
    /** Ask again, whatever is held. */
    refresh(): Promise<T>;
    /** The last answer of this session, even once invalidated; `undefined` before the first one. */
    peek(): T | undefined;
    /** Something changed: the next `load()` asks again. */
    invalidate(): void;
    /** Forget everything, as an account change does. */
    reset(): void;
    /** Moves on a new answer, on `invalidate()` and on `reset()`. */
    readonly version: Readable<number>;
}

class CatalogueSessionChange extends Error {
    constructor(key: string) {
        super(`The account changed while "${key}" was being read`);
        this.name = 'CatalogueSessionChange';
    }
}

/** Whether a read failed only because the account changed under it: nothing to tell anybody. */
export function isCatalogueSessionChange(error: unknown): boolean {
    return error instanceof CatalogueSessionChange;
}

export function createReferenceCatalogue<T>(key: string, fetch: () => Promise<T>): ReferenceCatalogue<T> {
    let answer: {value: T} | null = null;
    let fresh = false;
    let pending: Promise<T> | null = null;
    /** Moves whenever what a request out would bring is no longer wanted. */
    let epoch = 0;
    const version = writable(0);
    const bump = () => version.update((value) => value + 1);

    function load(): Promise<T> {
        if (fresh && answer) return Promise.resolve(answer.value);
        if (pending) return pending;
        const generation = getClientSessionGeneration();
        const asked = epoch;
        /** What a settled request means: its own end, or the end of the request that replaced it. */
        const settle = (own: () => T): T | Promise<T> => {
            if (asked === epoch) pending = null;
            if (!isClientSessionCurrent(generation)) throw new CatalogueSessionChange(key);
            if (asked !== epoch) return load();
            return own();
        };
        const request: Promise<T> = new Promise<T>((resolve) => resolve(fetch())).then(
            (value) =>
                settle(() => {
                    answer = {value};
                    fresh = true;
                    bump();
                    return value;
                }),
            (error: unknown) =>
                settle(() => {
                    throw error;
                }),
        );
        pending = request;
        return request;
    }

    function invalidate(): void {
        epoch += 1;
        fresh = false;
        pending = null;
        bump();
    }

    function reset(): void {
        answer = null;
        invalidate();
    }

    registerClientSessionReset(`referenceCatalogue:${key}`, reset);
    registerPortfolioMutationListener(`referenceCatalogue:${key}`, (signal) => {
        if (signal.kind === 'refresh') invalidate();
    });

    return {
        load,
        refresh: () => {
            invalidate();
            return load();
        },
        peek: () => answer?.value,
        invalidate,
        reset,
        version: {subscribe: version.subscribe},
    };
}
