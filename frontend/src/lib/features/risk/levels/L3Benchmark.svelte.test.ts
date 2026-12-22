// @vitest-environment jsdom
/**
 * L3Benchmark — the question «how did the portfolio do against the benchmark» is put to the portfolio's own series.
 *
 * The picker is stubbed: it confirms one choice at once, so what is left to see is what L3 asks the engine for.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('../BenchmarkSelect.svelte', () => ({
    default: (_anchor: unknown, props: {value: number | null; state: string}) => {
        props.value = 7;
        props.state = 'set';
    },
}));

import {flushSync, tick} from 'svelte';
import {render, setupI18n} from '$test/component';
import type {RiskPanelController} from '$lib/features/risk/riskPanelController.svelte';
import L3Benchmark from './L3Benchmark.svelte';

type Asked = {code: string; mode: string; parameters: Record<string, unknown>};

describe('L3Benchmark', () => {
    beforeAll(async () => {
        await setupI18n();
    });

    it("asks the comparison against the portfolio's own series, not today's composition", async () => {
        const asked: (Asked | null)[] = [];
        const controller = {
            catalogState: 'ready',
            baseEpoch: 1,
            comparisonResult: null,
            comparisonStale: false,
            registerLauncher: () => {},
            bumpGeneration: () => {},
            resetAnalysis: () => {},
            runGuarded: async (_analysis: string, build: () => Asked | null) => {
                asked.push(build());
            },
        } as unknown as RiskPanelController;

        render(L3Benchmark, {props: {controller, riskFreePercent: 2, period: {start: '2025-01-01', end: '2025-12-31'}, currency: 'EUR'}});
        flushSync();
        await tick();

        expect(asked.map((question) => [question?.code, question?.mode, question?.parameters.comparison_asset_id])).toEqual([['comparison', 'historical', 7]]);
    });
});
