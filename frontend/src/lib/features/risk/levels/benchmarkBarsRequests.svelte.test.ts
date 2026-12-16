/**
 * createBenchmarkBarsRequests — the comparison of each lit benchmark, asked in parallel (CF-6c).
 *
 * Each benchmark has a request of its own. Turned off while its answer is in flight, the answer is ignored when it
 * lands; asked again, only the newest answer counts; cleared (a new period, a new scope), nothing in flight lands.
 */
import {describe, expect, it} from 'vitest';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {createBenchmarkBarsRequests, type BarsOutcome} from './benchmarkBarsRequests.svelte';

function answer(assetId: number): RiskAnalyticResult {
    return {analytic_code: 'comparison', instance_id: `single-comparison-${assetId}`, status: 'ok', output: {comparison_asset_id: assetId}} as unknown as RiskAnalyticResult;
}

/** A run whose answers the test releases by hand, one pending promise per call. */
function manualRun() {
    const pending: {assetId: number; resolve: (outcome: BarsOutcome) => void}[] = [];
    const run = (assetId: number) => new Promise<BarsOutcome>((resolve) => pending.push({assetId, resolve}));
    return {run, pending};
}

describe('createBenchmarkBarsRequests', () => {
    it('asks every lit benchmark at once, and keeps each answer under its own benchmark', async () => {
        const {run, pending} = manualRun();
        const requests = createBenchmarkBarsRequests(run);

        const nine = requests.ask(9);
        const eleven = requests.ask(11);
        expect(
            pending.map((item) => item.assetId),
            'both requests leave before either answers',
        ).toEqual([9, 11]);
        expect(requests.loading(9) && requests.loading(11)).toBe(true);

        pending[1].resolve({kind: 'answered', result: answer(11)});
        pending[0].resolve({kind: 'answered', result: answer(9)});
        await Promise.all([nine, eleven]);

        expect(requests.result(9)).toEqual(answer(9));
        expect(requests.result(11)).toEqual(answer(11));
        expect(requests.loading(9) || requests.loading(11)).toBe(false);
    });

    it('ignores the answer of a benchmark turned off while it was in flight', async () => {
        const {run, pending} = manualRun();
        const requests = createBenchmarkBarsRequests(run);

        const nine = requests.ask(9);
        requests.drop(9);
        pending[0].resolve({kind: 'answered', result: answer(9)});
        await nine;

        expect(requests.result(9), 'a badge turned off draws nothing, even when its answer lands later').toBeUndefined();
        expect(requests.loading(9)).toBe(false);
    });

    it('keeps only the newest answer when a benchmark is asked twice', async () => {
        const {run, pending} = manualRun();
        const requests = createBenchmarkBarsRequests(run);
        const older = answer(9);
        const newer = {...answer(9), instance_id: 'newer'} as RiskAnalyticResult;

        const first = requests.ask(9);
        const second = requests.ask(9);
        pending[1].resolve({kind: 'answered', result: newer});
        pending[0].resolve({kind: 'answered', result: older});
        await Promise.all([first, second]);

        expect(requests.result(9)).toBe(newer);
    });

    it('lands nothing still in flight after a clear', async () => {
        const {run, pending} = manualRun();
        const requests = createBenchmarkBarsRequests(run);
        const done = requests.ask(9);
        pending[0].resolve({kind: 'answered', result: answer(9)});
        await done;

        const inFlight = requests.ask(11);
        requests.clear();
        pending[1].resolve({kind: 'answered', result: answer(11)});
        await inFlight;

        expect(requests.result(9)).toBeUndefined();
        expect(requests.result(11)).toBeUndefined();
        expect(requests.asked(9) || requests.asked(11)).toBe(false);
    });

    it('holds null for a request that did not answer, and logs a failure without throwing', async () => {
        const requests = createBenchmarkBarsRequests(async (assetId) => {
            if (assetId === 9) return {kind: 'discarded'};
            throw new Error('network');
        });
        const original = console.error;
        console.error = () => undefined;
        try {
            await requests.ask(9);
            await requests.ask(11);
        } finally {
            console.error = original;
        }

        expect(requests.result(9)).toBeNull();
        expect(requests.result(11)).toBeNull();
        expect(requests.asked(9) && requests.asked(11)).toBe(true);
    });
});
