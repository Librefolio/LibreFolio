/**
 * The session cache of the «Allocazione» answers (ALLOC-2): the rule of the report's cache (`portfolioStore`, page cache
 * phase 1, decision E1).
 *
 * - **One entry per question and user** (`allocationAskKey`). No time limit.
 * - **A write marks, it does not delete.** A portfolio mutation, «Aggiorna» and a price catch-up (every signal of
 *   `portfolioMutation`) mark every entry stale and keep it: the tab shows it at once and asks again.
 * - **One request per question.** A caller joins the one in flight unless it left before the last mark. An answer is
 *   stored under the mark its question left with, never over a newer one; a failure stores nothing.
 * - **A question without the history may be served by the answer with it**, which holds everything the other one does:
 *   the fresher of the two entries. A question with the history is never served by an answer without it.
 * - **A session change forgets everything**, requests in flight included: no account ever reads another's answer.
 *
 * @module features/allocation/allocationCache
 */
import {getClientSessionGeneration, getClientSessionUserId, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {allocationAskKey, type AllocationAsk, type AllocationResponse} from './allocationQuery';

interface Entry {
    response: AllocationResponse;
    /** The mark its question left with: below the current one = stale. */
    seq: number;
}

interface Inflight {
    promise: Promise<AllocationResponse | null>;
    seq: number;
}

export interface HeldAllocation {
    response: AllocationResponse;
    stale: boolean;
}

function keyOf(ask: AllocationAsk): string {
    return `${getClientSessionUserId() ?? 'anonymous'}|${allocationAskKey(ask)}`;
}

const entries = new Map<string, Entry>();
const inflight = new Map<string, Inflight>();
/** Bumped by `resetAllocationCache()`: an answer to a question asked before it is dropped. */
let cacheGeneration = 0;
/** Bumped by `invalidateAllocationCache()`: entries and requests from before it are stale, and kept. */
let markSeq = 0;

/** What the cache holds for this question, read synchronously, stale or not; `null` when nothing answers it yet. */
export function peekAllocation(ask: AllocationAsk): HeldAllocation | null {
    const own = entries.get(keyOf(ask));
    const withHistory = ask.includeHistory ? undefined : entries.get(keyOf({...ask, includeHistory: true}));
    const entry = withHistory && (!own || withHistory.seq > own.seq) ? withHistory : own;
    return entry ? {response: entry.response, stale: entry.seq < markSeq} : null;
}

/**
 * The answer to a question: the fresh one held, or the one `request` brings, asked once however many callers. Resolves
 * `null` when a session change discarded it; rejects when the request fails (the stale entry, if any, stays).
 */
export function fetchAllocation(ask: AllocationAsk, request: () => Promise<AllocationResponse>): Promise<AllocationResponse | null> {
    const held = peekAllocation(ask);
    if (held && !held.stale) return Promise.resolve(held.response);
    const key = keyOf(ask);
    const existing = inflight.get(key);
    if (existing && existing.seq >= markSeq) return existing.promise;
    const slot = {seq: markSeq} as Inflight;
    inflight.set(key, slot);
    slot.promise = send(key, request, slot);
    return slot.promise;
}

async function send(key: string, request: () => Promise<AllocationResponse>, slot: Inflight): Promise<AllocationResponse | null> {
    const session = getClientSessionGeneration();
    const generation = cacheGeneration;
    const discarded = () => !isClientSessionCurrent(session) || generation !== cacheGeneration;
    try {
        const response = await request();
        if (discarded()) return null;
        const stored = entries.get(key);
        if (!stored || stored.seq <= slot.seq) entries.set(key, {response, seq: slot.seq});
        return response;
    } catch (error) {
        if (discarded()) return null;
        throw error;
    } finally {
        if (inflight.get(key) === slot) inflight.delete(key);
    }
}

/** Marks every answer stale, and keeps it. */
export function invalidateAllocationCache(): void {
    markSeq += 1;
}

/** Forgets everything, requests in flight included. */
export function resetAllocationCache(): void {
    cacheGeneration += 1;
    entries.clear();
    inflight.clear();
}

registerClientSessionReset('allocationCache', resetAllocationCache);
registerPortfolioMutationListener('allocationCache', invalidateAllocationCache);
