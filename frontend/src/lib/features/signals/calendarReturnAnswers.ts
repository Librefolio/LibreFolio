/**
 * The rolling-return answers the session already received (PERF-4, rule E1): the lists and the asset detail used to ask
 * them again at every return and view switch. An answer is kept as the backend gave it (its signals, not the drawn
 * view), under the exact requests it answered, and a page asks only for what is not held.
 *
 * - Conversions (`POST /fx/currencies/convert`): given back while `fxAnswerGenerations` (FX writes, «Aggiorna», price
 *   catch-up, account) has not moved. A «Ricarica» of the asset pages and «Ricarica Tutto» of the FX page forget them.
 *   The FX list also follows the stores of the asked pairs (its own reload and sync of one card); the asset pages do
 *   not: they create those stores only after their first question, so a store's number says nothing about their answer.
 * - Compared assets (`POST /assets/prices/query`): while no asset write (the live quote's `prices/current` aside),
 *   «Aggiorna», price catch-up or account change has passed. The FX page's «Ricarica Tutto» forgets them.
 *
 * Never kept: a failed call, a group with an unanswered or unreadable signal, a request from `min`.
 *
 * @module features/signals/calendarReturnAnswers
 */

import {MIN_START} from '$lib/api/bulkBatches';
import {createPairSlug, getFxStore, getRegisteredPairs} from '$lib/features/fx/fxStoreRegistry';
import {CALENDAR_RETURN_INSTANCE_ID, extractCalendarReturnView} from '$lib/features/signals/calendarReturn';
import type {ListAssetEntry} from '$lib/features/signals/crossTypeCalendar';
import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {canonicalCacheKey, fxAnswerGenerations, SignalResultCache} from '$lib/stores/signalResultCache';
import type {FxCalendarRequest} from '$lib/utils/reducedFxQuery';

/** The signals of each request of a group, in the requests' order: the FX list's cards, and the asset pages' pairs. */
const conversionAnswers = new SignalResultCache<unknown[]>(512);
const comparedPairAnswers = new SignalResultCache<unknown[]>(512);
/** The item of one compared asset. */
const comparedAssetAnswers = new SignalResultCache<unknown>(512);
/**
 * Renewed by a page's «Ricarica» (both kinds of conversions) and by whatever may change an asset's prices (compared assets); read when
 * a request leaves and filed with its answer, so one asked before never comes back, not even if it lands after.
 */
let conversionEpoch = 0;
let comparedAssetEpoch = 0;

export interface HeldSplit<E, A> {
    /** What is held, shaped as the answer of a call that carried `entries`. */
    held: Array<{entries: E[]; answer: A}>;
    /** What must be asked. */
    missing: E[];
    /** Keeps what the calls that carried `missing` answered. Call it only with an answer the page still wants. */
    keep(answers: ReadonlyArray<{entries: readonly E[]; answer: unknown}>): void;
}

export type HeldConversions<E> = HeldSplit<E, {signal_results: Array<{request_index: number; signals: unknown}>}>;
export type HeldComparedAssets<E> = HeldSplit<E, {items: unknown[]}>;

const readable = (signals: unknown) => extractCalendarReturnView(signals, CALENDAR_RETURN_INSTANCE_ID).state !== 'error';

/** The generation of a pair's store, 0 without one: reading it never registers a pair (the «Add pair» dialog lists those). */
function pairGeneration(request: FxCalendarRequest): number {
    const slug = createPairSlug(request.from_amount.code, request.to);
    return getRegisteredPairs().includes(slug) ? getFxStore(slug).generation : 0;
}

function conversionGenerations(requests: readonly FxCalendarRequest[]): number[] {
    const [first = 0, ...others] = requests.map(pairGeneration);
    return [conversionEpoch, ...fxAnswerGenerations(first), ...others];
}

/**
 * What of the FX list's conversions is held. A group (by default each entry alone) is held or asked whole: the compared
 * pairs are sampled like their card, so their answers depend on the card's request.
 */
export function splitHeldConversions<E>(entries: readonly E[], requestOf: (entry: E) => FxCalendarRequest, groupOf?: (entry: E) => string): HeldConversions<E> {
    return splitConversions(conversionAnswers, conversionGenerations, entries, requestOf, groupOf);
}

/** What of the pairs an asset page compares is held, pair by pair. It reads and registers no pair store. */
export function splitHeldComparedPairs<E>(entries: readonly E[], requestOf: (entry: E) => FxCalendarRequest): HeldConversions<E> {
    return splitConversions(comparedPairAnswers, () => [conversionEpoch, ...fxAnswerGenerations(0)], entries, requestOf);
}

function splitConversions<E>(cache: SignalResultCache<unknown[]>, generationsOf: (requests: readonly FxCalendarRequest[]) => number[], entries: readonly E[], requestOf: (entry: E) => FxCalendarRequest, groupOf?: (entry: E) => string): HeldConversions<E> {
    const groups = new Map<string | E, E[]>();
    for (const entry of entries) {
        const group = groupOf ? groupOf(entry) : entry;
        groups.set(group, [...(groups.get(group) ?? []), entry]);
    }
    const held: HeldConversions<E>['held'] = [];
    const missing: E[] = [];
    const asked: Array<{entries: E[]; key: string; generations: number[]}> = [];
    for (const members of groups.values()) {
        const requests = members.map(requestOf);
        const key = canonicalCacheKey(requests);
        const generations = generationsOf(requests);
        const kept = cache.get(key, generations);
        if (kept) {
            held.push({entries: members, answer: {signal_results: kept.map((signals, index) => ({request_index: index, signals}))}});
            continue;
        }
        missing.push(...members);
        if (requests.every((request) => request.date_range.start !== MIN_START)) asked.push({entries: members, key, generations});
    }
    return {
        held,
        missing,
        keep(answers) {
            const answered = new Map<E, unknown>();
            for (const {entries: carried, answer} of answers) {
                const results = (answer as {signal_results?: unknown} | null)?.signal_results;
                for (const result of Array.isArray(results) ? results : []) {
                    const {request_index: index, signals} = result as {request_index?: unknown; signals?: unknown};
                    const entry = typeof index === 'number' ? carried[index] : undefined;
                    if (entry !== undefined) answered.set(entry, signals);
                }
            }
            for (const group of asked) {
                if (group.entries.every((entry) => answered.has(entry) && readable(answered.get(entry)))) {
                    cache.set(
                        group.key,
                        group.generations,
                        group.entries.map((entry) => answered.get(entry)),
                    );
                }
            }
        },
    };
}

/** What of the compared assets of a list is held, item by item. */
export function splitHeldComparedAssets<E extends ListAssetEntry>(entries: readonly E[]): HeldComparedAssets<E> {
    const held: HeldComparedAssets<E>['held'] = [];
    const missing: E[] = [];
    const asked: Array<{entry: E; key: string; generations: number[]}> = [];
    for (const entry of entries) {
        const key = canonicalCacheKey(entry.item);
        const generations = [comparedAssetEpoch];
        const kept = comparedAssetAnswers.get(key, generations);
        if (kept) {
            held.push({entries: [entry], answer: {items: [kept]}});
            continue;
        }
        missing.push(entry);
        if (entry.item.date_range.start !== MIN_START) asked.push({entry, key, generations});
    }
    return {
        held,
        missing,
        keep(answers) {
            for (const {entry, key, generations} of asked) {
                for (const {entries: carried, answer} of answers) {
                    if (!carried.includes(entry)) continue;
                    const items = (answer as {items?: unknown} | null)?.items;
                    const item = (Array.isArray(items) ? items : []).find((candidate) => (candidate as {asset_id?: unknown} | null)?.asset_id === entry.assetId) as {signals?: unknown} | undefined;
                    if (item && readable(item.signals)) comparedAssetAnswers.set(key, generations, item);
                }
            }
        },
    };
}

/**
 * The answers of a list a page asks in one call: what is held, then the call for the rest, kept if the page still
 * wants it. A failed call is thrown to the caller.
 */
export async function askMissing<E>(split: HeldSplit<E, unknown>, ask: (missing: E[]) => Promise<unknown>, wanted: () => boolean): Promise<Array<{entries: readonly E[]; answer: unknown}>> {
    if (split.missing.length === 0) return split.held;
    const asked = [{entries: split.missing, answer: await ask(split.missing)}];
    if (wanted()) split.keep(asked);
    return [...split.held, ...asked];
}

export function forgetCalendarConversions(): void {
    conversionEpoch += 1;
    conversionAnswers.clear();
    comparedPairAnswers.clear();
}

export function forgetComparedAssetReturns(): void {
    comparedAssetEpoch += 1;
    comparedAssetAnswers.clear();
}

registerPortfolioMutationListener('comparedAssetReturns', (signal) => {
    // The live quote is written at every poll: it moves today's point only, and «Ricarica» asks it.
    if (signal.kind === 'mutation' && (!signal.path.startsWith('/api/v1/assets') || signal.path === '/api/v1/assets/prices/current')) return;
    forgetComparedAssetReturns();
});

// An answer is the signed-in account's data: another account starts empty.
registerClientSessionReset('calendarReturnAnswers', () => {
    forgetCalendarConversions();
    forgetComparedAssetReturns();
});
