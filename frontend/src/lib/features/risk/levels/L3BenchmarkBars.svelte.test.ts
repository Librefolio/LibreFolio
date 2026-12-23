// @vitest-environment jsdom
/**
 * L3BenchmarkBars — the yearly bars of risk level 3 (CF-6c). Invented names and figures.
 *
 * The chart opens with the chosen benchmark and the next two lit; each benchmark that is not the chosen one is asked
 * in a request of its own, all at once. A badge turned off while its answer is in flight draws nothing when it lands;
 * a new base epoch (period, scope, rate) asks the lit ones again. The canvas has no DOM: the section publishes what it
 * draws (`data-years`, `data-incomplete`, `data-series`) and `echarts` is a recorder, as in `CorrelationHeatmap.test.ts`.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        options: Record<string, unknown>[];
        setOption: (option: Record<string, unknown>) => void;
        getDom: () => unknown;
        on: () => void;
        off: () => void;
        dispatchAction: () => void;
        clear: () => void;
        resize: () => void;
        isDisposed: () => boolean;
        dispose: () => void;
    }
    const chartInstances: FakeChart[] = [];
    function createFakeChart(dom: unknown): FakeChart {
        let disposed = false;
        const chart: FakeChart = {
            options: [],
            setOption(option) {
                chart.options.push(option);
            },
            getDom: () => dom,
            on: () => {},
            off: () => {},
            dispatchAction: () => {},
            clear: () => {},
            resize: () => {},
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
            },
        };
        chartInstances.push(chart);
        return chart;
    }
    return {chartInstances, echartsModule: {init: (dom: unknown) => createFakeChart(dom)}};
});

vi.mock('echarts', () => echartsModule);

const assets = vi.hoisted(() => [
    {id: 7, display_name: 'World Equity Index', active: true, is_benchmark: true},
    {id: 9, display_name: 'Bond Index EUR', active: true, is_benchmark: true},
    {id: 11, display_name: 'Gold Spot', active: true, is_benchmark: true},
    {id: 12, display_name: 'Emerging Index', active: true, is_benchmark: true},
    {id: 20, display_name: 'A Held Fund', active: true, is_benchmark: false},
]);

vi.mock('$lib/stores/reference/assetStore', async () => {
    const {readable} = await import('svelte/store');
    return {
        assetStoreVersion: readable(1),
        ensureAssetsLoaded: async () => undefined,
        getAllAssets: () => assets,
        getAssetInfo: (id: number) => assets.find((asset) => asset.id === id),
    };
});

import {flushSync, tick} from 'svelte';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import type {RiskPanelController} from '$lib/features/risk/riskPanelController.svelte';
import type {BarsOutcome} from './benchmarkBarsRequests.svelte';
import L3BenchmarkBars from './L3BenchmarkBars.svelte';

function comparison(assetId: number, years: [number, number, number, boolean][]): RiskAnalyticResult {
    return {
        analytic_code: 'comparison',
        instance_id: `comparison-${assetId}`,
        status: 'ok',
        output: {
            kind: 'comparison',
            comparison_asset_id: assetId,
            calendar_years: years.map(([year, primary, other, complete]) => ({year, start_date: `${year - 1}-12-31`, end_date: `${year}-12-${complete ? 31 : 14}`, primary_return: primary, comparison_return: other, complete})),
        },
    } as unknown as RiskAnalyticResult;
}

const CHOSEN = comparison(7, [
    [2024, 0.081, 0.175, true],
    [2025, 0.054, 0.042, true],
    [2026, 0.04, 0.015, false],
]);

/** The controller's surface the chart reads, reactive, with `runSingle` answered by hand. */
function fakeController() {
    const state = $state({comparisonResult: CHOSEN as RiskAnalyticResult | null, baseEpoch: 1, catalogState: 'ready'});
    const calls: {assetId: number; mode: string; resolve: (outcome: BarsOutcome) => void}[] = [];
    const controller = {
        get comparisonResult() {
            return state.comparisonResult;
        },
        get baseEpoch() {
            return state.baseEpoch;
        },
        get catalogState() {
            return state.catalogState;
        },
        runSingle: (_code: string, mode: string, parameters: {comparison_asset_id: number}) => new Promise<BarsOutcome>((resolve) => calls.push({assetId: parameters.comparison_asset_id, mode, resolve})),
    } as unknown as RiskPanelController;
    return {controller, state, calls};
}

async function settle(): Promise<void> {
    flushSync();
    await tick();
    flushSync();
}

describe('L3BenchmarkBars', () => {
    beforeAll(async () => {
        await setupI18n();
    });

    afterEach(() => {
        chartInstances.length = 0;
    });

    it("lights the chosen benchmark and the next two in the picker's order, asking the two others at once", async () => {
        const {controller, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();

        // The picker's order: the chosen one first, then by name — Bond (9), Emerging (12), Gold (11).
        expect(
            calls.map((call) => call.assetId).sort((a, b) => a - b),
            'the chosen one is never asked: its comparison is L3',
        ).toEqual([9, 12]);
        expect(screen.getByTestId('risk-l3-bars-legend-7').dataset.state).toBe('ready');
        expect(screen.getByTestId('risk-l3-bars-legend-11').dataset.state, 'the fourth stays off').toBe('off');
        expect(screen.getByTestId('risk-l3-bars').dataset.series).toBe('portfolio,benchmark-7');

        calls
            .find((call) => call.assetId === 9)
            ?.resolve({
                kind: 'answered',
                result: comparison(9, [
                    [2025, 0.05, 0.019, false],
                    [2026, 0.041, 0.031, false],
                ]),
            });
        calls
            .find((call) => call.assetId === 12)
            ?.resolve({
                kind: 'answered',
                result: comparison(12, [
                    [2024, 0.07, 0.2, true],
                    [2025, 0.05, 0.12, true],
                    [2026, 0.04, 0.3, false],
                ]),
            });
        await waitFor(() => expect(screen.getByTestId('risk-l3-bars').dataset.series).toBe('portfolio,benchmark-7,benchmark-9,benchmark-12'));
        expect(screen.getByTestId('risk-l3-bars').dataset.years).toBe('2024,2025,2026');
        expect(screen.getByTestId('risk-l3-bars').dataset.incomplete, '2025 is starred by the benchmark quoted from March').toBe('2025,2026');
    });

    it("asks each benchmark against the portfolio's own series, not today's composition", async () => {
        const {controller, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();

        expect(calls.map((call) => call.mode)).toEqual(['historical', 'historical']);
    });

    it('draws nothing of a benchmark turned off while its answer was in flight', async () => {
        const {controller, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();

        await fireEvent.click(screen.getByTestId('risk-l3-bars-legend-9'));
        await settle();
        calls.find((call) => call.assetId === 9)?.resolve({kind: 'answered', result: comparison(9, [[2025, 0.05, 0.019, true]])});
        await settle();

        expect(screen.getByTestId('risk-l3-bars-legend-9').dataset.state).toBe('off');
        expect(screen.getByTestId('risk-l3-bars').dataset.series).not.toContain('benchmark-9');
        expect(
            calls.filter((call) => call.assetId === 9),
            'turned off, it is not asked again',
        ).toHaveLength(1);
    });

    it('lets the reader turn the chosen benchmark off, keeping the portfolio', async () => {
        const {controller} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();

        await fireEvent.click(screen.getByTestId('risk-l3-bars-legend-7'));
        await settle();

        expect(screen.getByTestId('risk-l3-bars-legend-7').dataset.state).toBe('off');
        expect(screen.getByTestId('risk-l3-bars').dataset.series).toBe('portfolio');
    });

    it('marks a benchmark the engine could not measure, and asks one turned on', async () => {
        const {controller, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();

        calls.find((call) => call.assetId === 9)?.resolve({kind: 'answered', result: {analytic_code: 'comparison', instance_id: 'x', status: 'unavailable', output: null} as unknown as RiskAnalyticResult});
        await waitFor(() => expect(screen.getByTestId('risk-l3-bars-legend-9').dataset.state).toBe('unavailable'));

        await fireEvent.click(screen.getByTestId('risk-l3-bars-legend-11'));
        await settle();
        expect(calls.map((call) => call.assetId)).toContain(11);
    });

    it('asks the others again once the chosen comparison comes back after being forgotten (a sync, a new period)', async () => {
        const {controller, state, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();
        const first = calls.slice();
        // The controller forgets the chosen comparison (`discardOnDemand`) while one answer is still in flight.
        first.find((call) => call.assetId === 12)?.resolve({kind: 'answered', result: comparison(12, [[2025, 0.05, 0.01, true]])});
        await settle();
        state.comparisonResult = null;
        await settle();
        first.find((call) => call.assetId === 9)?.resolve({kind: 'answered', result: comparison(9, [[2025, 0.05, 0.01, true]])});
        await settle();
        expect(calls, 'nothing is asked while the chosen comparison is missing').toHaveLength(2);

        state.comparisonResult = CHOSEN;
        await settle();

        expect(calls.map((call) => call.assetId).sort((a, b) => a - b)).toEqual([9, 9, 12, 12]);
        expect(screen.getByTestId('risk-l3-bars-legend-9').dataset.state, 'the answer to the forgotten question is not drawn').toBe('loading');
    });

    it('keeps the others when only the risk-free rate moved: the chosen comparison stays, and no bar reads the rate', async () => {
        const {controller, state, calls} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();
        for (const call of calls) call.resolve({kind: 'answered', result: comparison(call.assetId, [[2025, 0.05, 0.01, true]])});
        await settle();

        state.baseEpoch = 2;
        await settle();

        expect(calls).toHaveLength(2);
        expect(screen.getByTestId('risk-l3-bars-legend-9').dataset.state).toBe('ready');
    });

    it('stars the year in course on the axis, and draws nothing without the chosen comparison', async () => {
        const {controller, state} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();
        await waitFor(() => expect(chartInstances.at(-1)?.options.length ?? 0).toBeGreaterThan(0));
        const option = chartInstances.at(-1)?.options.at(-1) as {xAxis: {data: string[]}; series: {id: string; label: {formatter: (item: {value: number; dataIndex: number}) => string}}[]};
        expect(option.xAxis.data).toEqual(['2024', '2025', '2026*']);
        // The bar of a year that is not whole says so in its own label too (CF, 15/12); a whole one does not.
        const portfolio = option.series.find((series) => series.id === 'portfolio');
        expect(portfolio?.label.formatter({value: 0.04, dataIndex: 2}).endsWith('*')).toBe(true);
        expect(portfolio?.label.formatter({value: 0.054, dataIndex: 1}).endsWith('*')).toBe(false);

        state.comparisonResult = null;
        await settle();
        expect(screen.queryByTestId('risk-l3-bars')).toBeNull();
    });
});

describe('L3BenchmarkBars — the chart host (FS-C6)', () => {
    beforeAll(async () => {
        await setupI18n();
    });

    afterEach(() => {
        document.documentElement.classList.remove('dark');
        chartInstances.length = 0;
    });

    /** Mounts the bars and waits for their first option; the chart that drew it. */
    async function drawn() {
        const {controller} = fakeController();
        render(L3BenchmarkBars, {props: {controller}});
        await settle();
        await waitFor(() => expect(chartInstances.at(-1)?.options.length ?? 0).toBeGreaterThan(0));
        return chartInstances.at(-1)!;
    }

    it('builds the option again on the same chart when the page turns dark, and when a chart colour changes', async () => {
        const chart = await drawn();
        const beforeDark = chart.options.length;
        document.documentElement.classList.add('dark');
        await waitFor(() => expect(chart.options.length, 'a new option after the switch to dark').toBeGreaterThan(beforeDark));

        const {notifyChartColorsChange} = await import('$lib/theme/themeMode');
        const beforeColours = chart.options.length;
        notifyChartColorsChange();
        await waitFor(() => expect(chart.options.length, 'a new option after a chart colour change').toBeGreaterThan(beforeColours));
        expect(chartInstances.at(-1), 'the same instance throughout').toBe(chart);
    });

    it('makes no chart that outlives it when unmounted before its first drawing', async () => {
        const {controller} = fakeController();
        const view = render(L3BenchmarkBars, {props: {controller}});
        flushSync();
        view.unmount();
        await tick();
        await tick();
        expect(
            chartInstances.filter((chart) => !chart.isDisposed()),
            'no live chart is left behind',
        ).toHaveLength(0);
    });
});
