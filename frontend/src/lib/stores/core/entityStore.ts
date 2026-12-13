/**
 * Entity Store Factory — Generic session-level cache for "list-bounded" entities.
 *
 * Pattern shared across asset / broker / (future) similar collections that:
 *  - have a finite, user-scoped list fetched once via a single endpoint
 *  - are looked up frequently by id from many components
 *  - mutate via modals (create / edit / delete) that must keep the cache fresh
 *
 * Each instance owns:
 *  - a Map<Id, T> of normalized entries
 *  - a `loaded` flag + in-flight `loadPromise` (concurrent ensureLoaded sharing)
 *  - a reactive `version` writable (subscribe to retrigger derived expressions)
 *
 * **Invariant — `invalidate` resets `loaded`**: when an entry is evicted, the
 * next `ensureLoaded()` MUST re-fetch (otherwise the cache silently keeps a
 * partial view). This was the root cause of the `assetStore` icon-stale bug.
 *
 * **Old but kept**: `markStale` keeps the entries — readers keep answering — and only makes the next
 * load ask again; an answer asked before the mark is never applied.
 *
 * **Merge semantics**: `merge(items)` upserts partial payloads into existing
 * entries (preserving fields not present in the patch) and only enforces the
 * `requiredFields` guard for **new** entries — so it can be safely called
 * with a PATCH request body (FE knows the new field values even when the BE
 * response only carries `{success, id}`).
 *
 * @module stores/entityStore
 */

import {writable, type Readable} from 'svelte/store';
import {isAxiosError} from 'axios';
import {ZodiosError} from '@zodios/core';

/** A failure of an API call (a cancellation included): the API client has already said what can be said of it. */
function isApiError(error: unknown): boolean {
    return isAxiosError(error) || error instanceof ZodiosError;
}

// ============================================================================
// TYPES
// ============================================================================

export interface EntityStoreOptions<T extends object, Id> {
    /** Async loader that returns the full list of raw items. */
    loader: () => Promise<unknown[]>;
    /** Extract the id from a normalized item. */
    getId: (item: T) => Id;
    /** Transform a raw API item into the canonical T shape. */
    normalize: (raw: Record<string, unknown>) => T;
    /**
     * Required fields that MUST be present (truthy / non-empty) for a *new*
     * entry to be merged. Existing entries can be partially upserted.
     */
    requiredFields?: ReadonlyArray<keyof T>;
}

export interface EntityStore<T extends object, Id> {
    /** Lazy load — idempotent, concurrent-safe. Resolves also when the request fails. */
    ensureLoaded: () => Promise<void>;
    /** The same load, for a caller that must know: it rejects when the request fails. */
    load: () => Promise<void>;
    /** The entries turned old: they stay, and the next load asks again. No network call by itself. */
    markStale: () => void;
    /** Force discard + reload. */
    refreshAll: () => Promise<void>;
    /** Clear all entries without triggering a reload. */
    reset: () => void;
    /** Sync lookup. Returns `null` if id is null/undefined or not cached. */
    get: (id: Id | null | undefined) => T | null;
    /** Snapshot of all cached entries. */
    getAll: () => T[];
    /** True after the first successful load. */
    isLoaded: () => boolean;
    /**
     * Upsert items into the cache. Each raw item is normalized; for existing
     * entries the new fields are merged on top of the cached ones. New entries
     * are skipped if they fail the `requiredFields` guard.
     */
    merge: (items: ReadonlyArray<Record<string, unknown> | Partial<T>>) => void;
    /**
     * Remove entries by id and reset `loaded` so the next `ensureLoaded()`
     * re-fetches. No network call by itself.
     */
    invalidate: (idOrIds: Id | ReadonlyArray<Id>) => void;
    /** Reactive version counter — bumped on every cache mutation. */
    version: Readable<number>;
}

// ============================================================================
// FACTORY
// ============================================================================

export function createEntityStore<T extends object, Id = number>(opts: EntityStoreOptions<T, Id>): EntityStore<T, Id> {
    const map = new Map<Id, T>();
    let loaded = false;
    let loadPromise: Promise<void> | null = null;
    let generation = 0;
    /** Moved by `markStale`: a request that left before the move answers with data already old. */
    let staleMark = 0;

    const versionStore = writable(0);
    const bump = (): void => versionStore.update((v) => v + 1);

    async function fetchEntries(requestGeneration: number, requestMark: number): Promise<void> {
        try {
            const items = (await opts.loader()) as Array<Record<string, unknown>>;
            if (requestGeneration !== generation) return;
            // Asked before a mark: dropped, and the callers wait for an answer asked after it.
            if (requestMark !== staleMark) return load();
            map.clear();
            for (const it of items) {
                const info = opts.normalize(it);
                map.set(opts.getId(info), info);
            }
            loaded = true;
            bump();
        } catch (e) {
            if (requestGeneration !== generation) return;
            if (requestMark !== staleMark) return load();
            // A failed API call is already written to the console by the API client, in its own safe words
            // (`apiErrorConsole.ts`): nothing more here. Anything else is a defect of a loader or `normalize`: its
            // message, never the object (it could hold a payload).
            // eslint-disable-next-line no-console
            if (!isApiError(e)) console.error('[entityStore] Failed to load:', e instanceof Error ? e.message : String(e));
            throw e;
        }
    }

    function load(): Promise<void> {
        if (loaded) return Promise.resolve();
        if (loadPromise) return loadPromise;
        const request = fetchEntries(generation, staleMark);
        loadPromise = request;
        const release = (): void => {
            if (loadPromise === request) loadPromise = null;
        };
        request.then(release, release);
        return request;
    }

    /** Fails silently — `get()` returns null for unknown ids. */
    function ensureLoaded(): Promise<void> {
        return load().catch(() => undefined);
    }

    function markStale(): void {
        staleMark += 1;
        loaded = false;
        loadPromise = null;
    }

    function reset(): void {
        generation += 1;
        loaded = false;
        loadPromise = null;
        map.clear();
        bump();
    }

    async function refreshAll(): Promise<void> {
        map.clear();
        // Not a `reset()`: a load in flight is only old, so its caller waits for the new answer, not for an empty store.
        markStale();
        bump();
        return ensureLoaded();
    }

    function get(id: Id | null | undefined): T | null {
        if (id == null) return null;
        return map.get(id) ?? null;
    }

    function getAll(): T[] {
        return Array.from(map.values());
    }

    function isLoaded(): boolean {
        return loaded;
    }

    function merge(items: ReadonlyArray<Record<string, unknown> | Partial<T>>): void {
        let changed = false;
        for (const raw of items) {
            if (raw == null) continue;
            const info = opts.normalize(raw as Record<string, unknown>);
            const id = opts.getId(info);
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            if (id == null || (id as any) === '') continue;

            const existing = map.get(id);
            if (!existing) {
                // New entry — enforce required fields if declared.
                if (opts.requiredFields) {
                    const missing = opts.requiredFields.some((f) => {
                        const v = info[f];
                        return v == null || v === '';
                    });
                    if (missing) continue;
                }
                map.set(id, info);
                changed = true;
            } else {
                // Existing entry — partial upsert: only overwrite keys explicitly
                // set in `info` (skip undefined). `null` is meaningful (clears).
                const merged: T = {...existing};
                for (const k of Object.keys(info) as Array<keyof T>) {
                    const v = info[k];
                    if (v !== undefined) {
                        (merged as Record<string, unknown>)[k as string] = v as unknown;
                    }
                }
                map.set(id, merged);
                changed = true;
            }
        }
        if (changed) bump();
    }

    function invalidate(idOrIds: Id | ReadonlyArray<Id>): void {
        const ids = Array.isArray(idOrIds) ? (idOrIds as ReadonlyArray<Id>) : [idOrIds as Id];
        let changed = false;
        for (const id of ids) {
            if (map.delete(id)) changed = true;
        }
        if (changed) {
            // INVARIANT: invalidate must reset `loaded` so next `ensureLoaded`
            // re-fetches the missing entries (otherwise the cache silently
            // serves a partial view forever).
            loaded = false;
            bump();
        }
    }

    return {
        ensureLoaded,
        load,
        markStale,
        refreshAll,
        reset,
        get,
        getAll,
        isLoaded,
        merge,
        invalidate,
        version: {subscribe: versionStore.subscribe},
    };
}
