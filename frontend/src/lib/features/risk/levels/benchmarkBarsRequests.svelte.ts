/**
 * TJ-F7: the session's memory of the yearly bars (`yearly_returns`), by perimeter and currency (B38).
 *
 * The bars are the whole life of the portfolio, so the period is not part of what they answer. The request carries the
 * start on screen all the same: when that period ends today, the report every risk request reads can already be in the
 * backend's memory. One request asks what is missing: the portfolio once, and each benchmark once, alone when the
 * portfolio is held.
 *
 * The requests go through `riskStore`, whose marks (a write, a sync, a price catch-up) say which answers are old: they
 * are kept and shown until the page reloads and they are asked again. A session change forgets everything.
 *
 * The output is read field by field (`parseYears`), not through the client's types.
 */
import {buildRiskAnalyticRequest, buildRiskQueryRequest, canonicalizeScope, type RiskQueryRequest, type RiskScope} from '$lib/features/risk/riskRequest';
import {getRiskQuerySnapshot, queryRisk, releaseWhenSettled, type RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {getClientSessionGeneration, getClientSessionUserId, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {parseYears, type YearReturn} from './benchmarkBars';
import {finite, record} from './levelHelpers';

export const YEARLY_RETURNS_CODE = 'yearly_returns';
const INSTANCE_ID = 'bars';
/** The most benchmarks one request may carry. */
const MAX_BENCHMARKS = 20;

export interface BarsQuestion {
    scope: RiskScope;
    currency: string;
    /** The start of the period on screen; the answer does not depend on it. */
    start: string;
    /** Today: the bars always reach today. */
    end: string;
}

/** One benchmark's answer: its years, or why it has none. */
export interface BenchmarkYears {
    years: YearReturn[];
    reason: string | null;
}

export interface BarsSnapshot {
    /** Null until the portfolio has been answered; empty when the engine could not measure it. */
    portfolio: YearReturn[] | null;
    benchmarks: ReadonlyMap<number, BenchmarkYears>;
    /** Something shown is older than the last write that concerns it. */
    stale: boolean;
}

/** An answer, and the request that got it: its cache entry says whether it is old. */
interface Held<T> {
    value: T;
    request: RiskQueryRequest;
}

interface Group {
    portfolio: Held<YearReturn[]> | null;
    benchmarks: ReadonlyMap<number, Held<BenchmarkYears>>;
}

const EMPTY_GROUP: Group = {portfolio: null, benchmarks: new Map()};

let groups = $state(new Map<string, Group>());
/** By group and slot (`portfolio`, or the asset id). Not reactive: the callers await them. */
const flights = new Map<string, Promise<boolean>>();
let generation = 0;

function groupKey(question: BarsQuestion): string {
    const scope = canonicalizeScope(question.scope) as unknown as Record<string, unknown>;
    const ordered = Object.keys(scope)
        .sort()
        .map((key) => [key, scope[key]]);
    return `${getClientSessionUserId() ?? 'anonymous'}|${JSON.stringify(ordered)}|${question.currency}`;
}

function buildRequest(question: BarsQuestion, benchmarkIds: readonly number[], includePortfolio: boolean): RiskQueryRequest {
    return buildRiskQueryRequest({
        scope: question.scope,
        dateStart: question.start,
        dateEnd: question.end,
        targetCurrency: question.currency,
        mode: 'historical',
        analytics: [buildRiskAnalyticRequest(INSTANCE_ID, YEARLY_RETURNS_CODE, {benchmark_asset_ids: [...benchmarkIds], include_portfolio: includePortfolio})],
    });
}

function fresh(held: Held<unknown> | null | undefined): boolean {
    if (!held) return false;
    const cached = getRiskQuerySnapshot(held.request);
    return cached.response !== null && !cached.stale;
}

/** What the memory holds for a question and these benchmarks; it asks nothing. */
export function getBarsSnapshot(question: BarsQuestion, benchmarkIds: readonly number[]): BarsSnapshot {
    const group = groups.get(groupKey(question)) ?? EMPTY_GROUP;
    let stale = group.portfolio !== null && !fresh(group.portfolio);
    const benchmarks = new Map<number, BenchmarkYears>();
    for (const assetId of benchmarkIds) {
        const held = group.benchmarks.get(assetId);
        if (!held) continue;
        benchmarks.set(assetId, held.value);
        if (!fresh(held)) stale = true;
    }
    return {portfolio: group.portfolio?.value ?? null, benchmarks, stale};
}

/** Keep what one answer says: the portfolio when it was asked, and each benchmark asked. */
function keep(key: string, result: RiskAnalyticResult | null, request: RiskQueryRequest, benchmarkIds: readonly number[], includePortfolio: boolean): void {
    const output = result && (result.status === 'ok' || result.status === 'partial') ? record(result.output) : {};
    const before = groups.get(key) ?? EMPTY_GROUP;
    const benchmarks = new Map(before.benchmarks);
    const answers = Array.isArray(output.benchmarks) ? output.benchmarks : [];
    for (const assetId of benchmarkIds) {
        const answer = record(answers.find((item) => finite(record(item).asset_id) === assetId));
        const reason = typeof answer.unavailable_reason === 'string' ? answer.unavailable_reason : null;
        benchmarks.set(assetId, {value: {years: parseYears(answer.years), reason}, request});
    }
    const portfolio = includePortfolio ? {value: parseYears(output.portfolio_years), request} : before.portfolio;
    groups = new Map(groups).set(key, {portfolio, benchmarks});
}

/** One request for what is missing, shared by whoever asks one of its slots meanwhile. */
function ask(key: string, question: BarsQuestion, benchmarkIds: readonly number[], includePortfolio: boolean): Promise<boolean> {
    const session = getClientSessionGeneration();
    const asked = generation;
    const promise = (async () => {
        const request = buildRequest(question, benchmarkIds, includePortfolio);
        const response = await queryRisk(request);
        if (response === null || !isClientSessionCurrent(session) || asked !== generation) return false;
        const result = response.items?.find((item) => item.instance_id === INSTANCE_ID) ?? null;
        // A refusal of a question asked over bars already on screen is a failed refresh: they stay (B30).
        if (result?.status !== 'ok' && result?.status !== 'partial' && (groups.get(key)?.portfolio?.value.length ?? 0) > 0) throw new Error(`yearly returns refused: ${result?.status ?? 'no answer'}`);
        keep(key, result, request, benchmarkIds, includePortfolio);
        return true;
    })();

    const slots = [...benchmarkIds.map(String), ...(includePortfolio ? ['portfolio'] : [])].map((slot) => `${key}|${slot}`);
    for (const slot of slots) flights.set(slot, promise);
    releaseWhenSettled(promise, () => {
        for (const slot of slots) if (flights.get(slot) === promise) flights.delete(slot);
    });
    return promise;
}

/**
 * Ask what the memory lacks, or holds old, for the portfolio and these benchmarks; what is already on its way is awaited.
 * Resolves false when a session change discarded the answer. A failure rejects, and nothing is kept of it.
 */
export async function queryBars(question: BarsQuestion, benchmarkIds: readonly number[]): Promise<boolean> {
    const key = groupKey(question);
    const group = groups.get(key) ?? EMPTY_GROUP;
    const waits = new Set<Promise<boolean>>();
    const due = (slot: string, held: Held<unknown> | null | undefined): boolean => {
        if (fresh(held)) return false;
        const flight = flights.get(`${key}|${slot}`);
        if (flight) waits.add(flight);
        return !flight;
    };
    const includePortfolio = due('portfolio', group.portfolio);
    const toAsk = [...new Set(benchmarkIds)].sort((left, right) => left - right).filter((assetId) => due(String(assetId), group.benchmarks.get(assetId)));
    if (includePortfolio || toAsk.length > 0) {
        for (let from = 0; from === 0 || from < toAsk.length; from += MAX_BENCHMARKS) {
            waits.add(ask(key, question, toAsk.slice(from, from + MAX_BENCHMARKS), includePortfolio && from === 0));
        }
    }
    const outcomes = await Promise.all(waits);
    return outcomes.every(Boolean);
}

/** Forget everything and discard every answer still on its way: a session change. */
export function invalidateBars(): void {
    generation += 1;
    groups = new Map();
    flights.clear();
}

registerClientSessionReset('yearlyBars', invalidateBars);
