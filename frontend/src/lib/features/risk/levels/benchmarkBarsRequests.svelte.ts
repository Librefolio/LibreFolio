/**
 * CF-6c: the comparison of each lit benchmark of the yearly bars, one request each, asked in parallel.
 *
 * A request per benchmark, not one request with all of them: the engine reads every asset of a request on one joint
 * calendar, so a benchmark with a short history would narrow the portfolio and every other benchmark with it.
 *
 * Each benchmark has its own generation. Turning a badge off bumps it, so its answer still in flight is ignored when
 * it lands; asking again bumps it, so only the newest answer counts; `clear` (a new period or scope, the panel's base
 * epoch) bumps them all. The chosen benchmark is not asked here: its comparison is the one L3 already holds.
 */
import {SvelteMap} from 'svelte/reactivity';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';

/** What one run came back with: the controller's `runSingle`, whose answer may be discarded by a session change. */
export type BarsOutcome = {kind: 'answered'; result: RiskAnalyticResult | null} | {kind: 'unsupported'} | {kind: 'discarded'};

export function createBenchmarkBarsRequests(run: (assetId: number) => Promise<BarsOutcome>) {
    /** The answer of each benchmark asked: a result, or null for one that did not answer. Absent: not asked. */
    const results = new SvelteMap<number, RiskAnalyticResult | null>();
    const inFlight = new SvelteMap<number, true>();
    const generations = new Map<number, number>();

    function bump(assetId: number): number {
        const next = (generations.get(assetId) ?? 0) + 1;
        generations.set(assetId, next);
        return next;
    }

    async function ask(assetId: number): Promise<void> {
        const generation = bump(assetId);
        inFlight.set(assetId, true);
        try {
            const outcome = await run(assetId);
            if (generation !== generations.get(assetId)) return;
            results.set(assetId, outcome.kind === 'answered' ? outcome.result : null);
        } catch (error) {
            console.error(`[Risk] benchmark bars ${assetId} failed:`, error);
            if (generation === generations.get(assetId)) results.set(assetId, null);
        } finally {
            if (generation === generations.get(assetId)) inFlight.delete(assetId);
        }
    }

    /** Forget one benchmark: its answer, its spinner, and whatever of it is still in flight. */
    function drop(assetId: number): void {
        bump(assetId);
        results.delete(assetId);
        inFlight.delete(assetId);
    }

    /** Forget them all: a new period or scope makes every answer the answer to another question. */
    function clear(): void {
        for (const assetId of new Set([...generations.keys()])) drop(assetId);
    }

    return {
        ask,
        drop,
        clear,
        result: (assetId: number): RiskAnalyticResult | null | undefined => results.get(assetId),
        loading: (assetId: number): boolean => inFlight.has(assetId),
        /** Asked and answered, or still being asked: a benchmark the effect must not ask again. */
        asked: (assetId: number): boolean => results.has(assetId) || inFlight.has(assetId),
        /** Every answer held, for the chart's model. */
        get answers(): ReadonlyMap<number, RiskAnalyticResult | null> {
            return results;
        },
    };
}

export type BenchmarkBarsRequests = ReturnType<typeof createBenchmarkBarsRequests>;
