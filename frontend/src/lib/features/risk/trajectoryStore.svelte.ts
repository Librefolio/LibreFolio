/**
 * Session-scoped memory of the trajectory's tracks, layer by layer.
 *
 * `riskStore` remembers a whole answer for a whole question. Here each layer is remembered under what it reads, so a page
 * asks only for what it lacks: a new risk-free rate asks the ratios, a window seen before asks nothing, and moving the time
 * bar never does. Whatever is asked travels in ONE request: the backend prepares the series once per request, and that is
 * nearly all it costs.
 *
 * The rules are `riskStore`'s: the user is in the key, a session change forgets everything, and a write marks old, never
 * deletes. A mark by itself asks nothing and redraws nothing: the live prices mark every minute, a request takes seconds,
 * so the page asks again when it reloads («Aggiorna», a sync, the server's price catch-up).
 */
import {zodiosApi} from '$lib/api';
import {serializeCanonicalRiskRequest} from '$lib/features/risk/riskRequest';
import {releaseWhenSettled, RISK_DISCARD_ATTEMPTS, type RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {joinTracks, layerSlot, mutationReach, portfolioAssets, readsHoldings, trajectoryHead, trajectoryRequest, type MutationReach, type TrajectoryLayer, type TrajectoryQuestion, type TrajectoryResults, type TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import {getClientSessionGeneration, getClientSessionUserId, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

/** A layer's answer, and the tick of the clock its question was asked at. */
interface Held {
    result: RiskAnalyticResult;
    askedAt: number;
}

/** The layers of one group — same user, scope, period, currency, window and benchmark — by `layerSlot`. */
type Group = ReadonlyMap<string, Held>;

/** `moved`: the answer was measured on other days or other assets than the layers held, so it was not kept. */
type Outcome = 'kept' | 'moved' | 'discarded';

interface Flight {
    promise: Promise<Outcome>;
    askedAt: number;
}

export interface TrajectorySnapshot {
    tracks: TrajectoryTracks | null;
    /** Each layer's own result: its warnings, the assets it left out, the rate it was charged, why it refused. */
    results: TrajectoryResults;
    /** Some layer shown is older than the last write that concerns it. */
    stale: boolean;
    /** Layers of the question never answered. */
    missing: readonly TrajectoryLayer[];
}

/** Older than any question: a layer to ask again whatever the marks say. */
const OUTDATED = -1;

let groups = $state(new Map<string, Group>());
// Not reactive: nothing renders them, the callers await their question.
const flights = new Map<string, Flight>();
/** By whole question: another rate or window after a failure is a new question, and is asked. */
let failures = new Map<string, unknown>();
/** Moves at every mark: a layer asked before the mark that concerns it is old. */
let clock = 0;
const marks: Record<MutationReach, number> = {holdings: 0, prices: 0};
/** Bumped by `invalidateTrajectory()`: an answer asked before it is discarded. */
let generation = 0;

/** The last join of each set of answers, filed under its positions (or, without them, its portfolio): the same tracks object while nothing changed. */
let joins = new WeakMap<RiskAnalyticResult, {results: TrajectoryResults; tracks: TrajectoryTracks | null}>();

function groupKey(question: TrajectoryQuestion): string {
    // The positions read exactly what a group shares: their canonical request names it.
    return `${getClientSessionUserId() ?? 'anonymous'}|${serializeCanonicalRiskRequest(trajectoryRequest(question, ['positions']))}`;
}

function flightKey(group: string, question: TrajectoryQuestion, layer: TrajectoryLayer): string {
    return `${group}|${layerSlot(question, layer)}`;
}

/** The tick a layer must have been asked at, or after, to be fresh. */
function freshSince(question: TrajectoryQuestion, layer: TrajectoryLayer): number {
    return readsHoldings(question, layer) ? Math.max(marks.holdings, marks.prices) : marks.prices;
}

function joinedOnce(results: TrajectoryResults): TrajectoryTracks | null {
    const filedUnder = results.positions ?? results.portfolio;
    if (!filedUnder) return null;
    const last = joins.get(filedUnder);
    if (last && (['positions', 'ratios', 'benchmark', 'portfolio'] as const).every((layer) => last.results[layer] === results[layer])) return last.tracks;
    const tracks = joinTracks(results);
    joins.set(filedUnder, {results, tracks});
    return tracks;
}

function snapshotOf(group: Group | undefined, question: TrajectoryQuestion): TrajectorySnapshot {
    const results: TrajectoryResults = {};
    const missing: TrajectoryLayer[] = [];
    let stale = false;
    for (const layer of question.layers) {
        const entry = group?.get(layerSlot(question, layer));
        if (!entry) {
            missing.push(layer);
            continue;
        }
        results[layer] = entry.result;
        if (entry.askedAt < freshSince(question, layer)) stale = true;
    }
    return {tracks: joinedOnce(results), results, stale, missing};
}

/**
 * What the memory holds for a question; it asks nothing. Like every risk request, the question must be settled: a scope, a
 * period and a currency, or the request schema refuses it. In a `$derived`, `stale` is read again when an answer lands, not
 * when a write marks it.
 */
export function getTrajectorySnapshot(question: TrajectoryQuestion): TrajectorySnapshot {
    return snapshotOf(groups.get(groupKey(question)), question);
}

/** The assets the group's newest portfolio answer speaks of, whatever its rate: null while each was refused, undefined before any. */
function lastPortfolioAssets(group: Group): string | null | undefined {
    let last: {assets: string; askedAt: number} | null | undefined;
    for (const [slot, entry] of group) {
        if (!slot.startsWith('portfolio@')) continue;
        const assets = portfolioAssets(entry.result);
        if (assets === null) last ??= null;
        else if (!last || entry.askedAt > last.askedAt) last = {assets, askedAt: entry.askedAt};
    }
    return last && last.assets;
}

/** Whether some layers just answered no longer go with the ones held: other days, or other assets in the portfolio. */
function hasMoved(group: Group, answers: ReadonlyMap<TrajectoryLayer, RiskAnalyticResult>): boolean {
    const head = trajectoryHead(group.get('positions')?.result);
    if (head) {
        for (const result of answers.values()) {
            const answered = trajectoryHead(result);
            if (answered && answered !== head) return true;
        }
    }
    const assets = portfolioAssets(answers.get('portfolio'));
    const before = lastPortfolioAssets(group);
    return assets !== null && before !== undefined && assets !== before;
}

function setGroup(key: string, group: Group): void {
    groups = new Map(groups).set(key, group);
}

function keep(key: string, question: TrajectoryQuestion, answers: ReadonlyMap<TrajectoryLayer, RiskAnalyticResult>, askedAt: number): void {
    const group = new Map(groups.get(key));
    const answered = new Set<string>();
    for (const [layer, result] of answers) {
        const slot = layerSlot(question, layer);
        answered.add(slot);
        if ((group.get(slot)?.askedAt ?? OUTDATED) <= askedAt) group.set(slot, {result, askedAt});
    }
    // New positions on other days: a layer held from before, at another rate, can no longer be joined to them.
    const head = trajectoryHead(group.get('positions')?.result);
    for (const [slot, entry] of group) {
        const held = trajectoryHead(entry.result);
        if (!answered.has(slot) && head && held && held !== head) group.set(slot, {...entry, askedAt: OUTDATED});
    }
    setGroup(key, group);
}

function outdate(key: string): void {
    const group = groups.get(key);
    if (group) setGroup(key, new Map([...group].map(([slot, entry]) => [slot, {...entry, askedAt: OUTDATED}])));
}

/** One request for `layers`, shared by whoever asks one of them meanwhile. */
function ask(key: string, question: TrajectoryQuestion, layers: readonly TrajectoryLayer[]): Promise<Outcome> {
    const askedAt = clock;
    const requestSession = getClientSessionGeneration();
    const requestGeneration = generation;
    const discarded = () => !isClientSessionCurrent(requestSession) || requestGeneration !== generation;
    const whole = question.layers.every((layer) => layers.includes(layer));
    const positionsOnTheirWay = layers.includes('positions') ? undefined : flights.get(flightKey(key, question, 'positions'))?.promise;

    const promise = (async (): Promise<Outcome> => {
        try {
            const response = await zodiosApi.query_risk_api_v1_risk_query_post(trajectoryRequest(question, layers));
            // The positions these layers will be joined to: their own caller hears of a failure.
            await positionsOnTheirWay?.catch(() => undefined);
            if (discarded()) return 'discarded';
            const answers = new Map<TrajectoryLayer, RiskAnalyticResult>();
            for (const layer of layers) {
                const result = response.items?.find((item) => item.instance_id === layer);
                if (result) answers.set(layer, result);
            }
            if (!whole && hasMoved(groups.get(key) ?? new Map(), answers)) {
                outdate(key);
                return 'moved';
            }
            keep(key, question, answers, askedAt);
            return 'kept';
        } catch (error) {
            if (discarded()) return 'discarded';
            throw error;
        }
    })();

    const flight: Flight = {promise, askedAt};
    for (const layer of layers) flights.set(flightKey(key, question, layer), flight);
    releaseWhenSettled(promise, () => {
        for (const layer of layers) {
            const name = flightKey(key, question, layer);
            if (flights.get(name) === flight) flights.delete(name);
        }
    });
    return promise;
}

/**
 * The tracks of a question: from memory when every layer is fresh, else after one request for the layers that are not.
 *
 * A layer already on its way is awaited, not asked twice. When the answer shows that the layers held were measured on other
 * days, or that an asset came into the portfolio or left it, every layer is asked again, in one request: nothing could tell
 * before that answer. What was held stays meanwhile (`getTrajectorySnapshot`), old. An answer asked before a mark is kept,
 * still old.
 *
 * Resolves null only when a session change or `invalidateTrajectory()` discarded it. A failure rejects; when it leaves a
 * layer with nothing to fall back on it is remembered, and the same question throws it again without asking, until the next
 * mark or `force`.
 */
export async function queryTrajectory(question: TrajectoryQuestion, force = false): Promise<TrajectorySnapshot | null> {
    const key = groupKey(question);
    const failureKey = `${key}|${question.layers.map((layer) => layerSlot(question, layer)).join('|')}`;
    if (force) failures.delete(failureKey);
    if (failures.has(failureKey)) throw failures.get(failureKey);
    try {
        for (let pass = 0; pass < RISK_DISCARD_ATTEMPTS; pass += 1) {
            const waits = new Set<Promise<Outcome>>();
            const toAsk: TrajectoryLayer[] = [];
            for (const layer of question.layers) {
                const since = freshSince(question, layer);
                const held = groups.get(key)?.get(layerSlot(question, layer));
                if (held && held.askedAt >= since && !(force && pass === 0)) continue;
                const flight = flights.get(flightKey(key, question, layer));
                if (flight && flight.askedAt >= since) waits.add(flight.promise);
                else toAsk.push(layer);
            }
            if (toAsk.length > 0) waits.add(ask(key, question, toAsk));
            if (waits.size === 0) break;
            const outcomes = await Promise.all(waits);
            if (outcomes.includes('discarded')) return null;
            if (!outcomes.includes('moved')) break;
        }
    } catch (error) {
        if (snapshotOf(groups.get(key), question).missing.length > 0) failures.set(failureKey, error);
        throw error;
    }
    return snapshotOf(groups.get(key), question);
}

/** Mark the layers a write concerns old, and keep them. A remembered failure is dropped: the next question asks again. */
export function markTrajectoryStale(reach: MutationReach = 'prices'): void {
    clock += 1;
    marks[reach] = clock;
    failures = new Map();
}

/** Forget everything and discard every answer still on its way: a session change. */
export function invalidateTrajectory(): void {
    generation += 1;
    groups = new Map();
    flights.clear();
    failures = new Map();
    joins = new WeakMap();
}

registerClientSessionReset('trajectoryStore', invalidateTrajectory);
registerPortfolioMutationListener('trajectoryStore', (mutation) => markTrajectoryStale(mutationReach(mutation)));
