// @vitest-environment jsdom
/**
 * L3BenchmarkBars — the yearly bars of risk level 3 over the whole life of the portfolio (TJ-F7). Invented names and
 * figures.
 *
 * The bars are always on screen, with or without a benchmark chosen above, and do not follow the page's period. The first
 * three benchmarks are lit when the chart opens, the chosen one first. Each is asked once; the portfolio travels only
 * with the first question and after a write. The canvas has no DOM: the section publishes what it draws (`data-years`,
 * `data-incomplete`, `data-series`, `data-window`) and `echarts` is a recorder, as in `CorrelationHeatmap.test.ts`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        options: Record<string, unknown>[];
        handlers: Record<string, () => void>;
        /** What the reader's gesture left in the zoom: `getOption` answers it. */
        zoom: {startValue: number; endValue: number} | null;
        setOption: (option: Record<string, unknown>) => void;
        getOption: () => Record<string, unknown>;
        getDom: () => unknown;
        on: (event: string, handler: () => void) => void;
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
            handlers: {},
            zoom: null,
            setOption(option) {
                chart.options.push(option);
            },
            getOption: () => ({dataZoom: [chart.zoom ?? {}]}),
            getDom: () => dom,
            on: (event, handler) => {
                chart.handlers[event] = handler;
            },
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

const queryApi = vi.hoisted(() => vi.fn<(request: RiskQueryRequest) => Promise<unknown>>());

vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/api')>();
    return {...actual, zodiosApi: {...(actual.zodiosApi as unknown as Record<string, unknown>), query_risk_api_v1_risk_query_post: queryApi}};
});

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
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {_} from '$lib/i18n';
import type {RiskQueryRequest} from '$lib/features/risk/riskRequest';
import type {RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';
import {resolveDateSentinel} from '$lib/stores/dateRangeStore.svelte';
import {todayIso} from '$lib/utils/dateOnly';
import L3BenchmarkBars from './L3BenchmarkBars.svelte';
import {createYearlyBarsState, type YearlyBarsInputs, type YearlyBarsState} from './l3YearlyBarsState.svelte';

const year = (value: number, periodReturn: number, complete = true) => ({year: value, start_date: `${value}-${complete ? '01-01' : '03-05'}`, end_date: `${value}-12-31`, period_return: periodReturn, complete});

/** 2022 entered in March, 2026 not over. */
const PORTFOLIO_YEARS = [year(2022, 0.03, false), year(2023, 0.12), year(2024, -0.02), year(2025, 0.11), year(2026, 0.04, false)];

/** Benchmark 11 has no price inside the portfolio's life; 9 starts in 2024. */
const BENCHMARK_YEARS: Record<number, ReturnType<typeof year>[]> = {
    7: PORTFOLIO_YEARS.map((item) => ({...item, period_return: item.period_return + 0.01})),
    9: [year(2024, 0.04, false), year(2025, 0.02), year(2026, 0.01, false)],
    12: [year(2023, 0.2), year(2024, 0.07), year(2025, 0.05), year(2026, 0.03, false)],
};

function answerTo(request: RiskQueryRequest) {
    const [{instance_id, analytic_code, parameters = {}}] = request.analytics;
    const sent = parameters as {benchmark_asset_ids: number[]; include_portfolio: boolean};
    const benchmarks = sent.benchmark_asset_ids.map((assetId) => ({asset_id: assetId, years: BENCHMARK_YEARS[assetId] ?? [], unavailable_reason: BENCHMARK_YEARS[assetId] ? null : 'missing_price'}));
    return {items: [{instance_id, analytic_code, status: 'ok', output: {kind: 'yearly_returns', portfolio_years: sent.include_portfolio ? PORTFOLIO_YEARS : [], benchmarks}, warnings: []}]};
}

const CATALOG = {items: [{analytic_code: 'yearly_returns', supported_scopes: ['portfolio'], supported_modes: ['historical']}]} as unknown as RiskCatalogResponse;

function asked() {
    return queryApi.mock.calls.map(([request]) => {
        const sent = request.analytics[0].parameters as {benchmark_asset_ids: number[]; include_portfolio: boolean};
        return {portfolio: sent.include_portfolio, ids: sent.benchmark_asset_ids, start: request.date_range.start, end: request.date_range.end};
    });
}

let user = 0;
let stop: (() => void) | null = null;

/** The state as the panel makes it, and the component over it. */
function open(changes: Partial<YearlyBarsInputs> = {}) {
    const inputs = $state<YearlyBarsInputs>({
        scope: {kind: 'portfolio'},
        dateStart: '2026-01-01',
        currency: 'EUR',
        catalog: CATALOG,
        chosenId: 7,
        flagged: [9, 12, 11, 7].map((id) => ({id, name: assets.find((asset) => asset.id === id)?.display_name ?? ''})),
        reloadMark: 0,
        // The bond index has no price source: its prices are typed by hand
        syncable: (id) => id !== 9,
        ...changes,
    });
    const onrefreshfailed = vi.fn();
    let bars!: YearlyBarsState;
    stop = $effect.root(() => {
        bars = createYearlyBarsState(() => inputs, {onrefreshfailed});
    });
    const onsync = vi.fn();
    const view = render(L3BenchmarkBars, {props: {bars, onsync}});
    return {inputs, bars, onrefreshfailed, onsync, view};
}

async function settle(): Promise<void> {
    for (let round = 0; round < 3; round += 1) {
        flushSync();
        await tick();
    }
}

const section = () => screen.getByTestId('risk-l3-bars');
const badge = (id: number) => screen.getByTestId(`risk-l3-bars-legend-${id}`);
const series = () => section().dataset.series;
const lastOption = () =>
    chartInstances.at(-1)?.options.at(-1) as {
        dataZoom: {startValue: number; endValue: number}[];
        tooltip: {formatter: (params: {dataIndex: number}[]) => string};
        series: {id: string; data: (number | string)[]; label: {show: boolean; formatter: (item: {value: unknown; dataIndex: number}) => string}}[];
    };

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    queryApi.mockReset();
    queryApi.mockImplementation(async (request: RiskQueryRequest) => answerTo(request));
    user += 1;
    transitionClientSession(user);
});

afterEach(() => {
    stop?.();
    stop = null;
    chartInstances.length = 0;
});

describe('L3BenchmarkBars over the whole life', () => {
    it('draws the portfolio and the first three benchmarks without any benchmark chosen above', async () => {
        open({chosenId: null});

        await waitFor(() => expect(series()).toBe('portfolio,benchmark-9,benchmark-12'));
        expect(section().dataset.years).toBe('2022,2023,2024,2025,2026');
        expect(badge(11).dataset.state, 'lit, and the engine had no price for it').toBe('unavailable');
        expect(badge(7).dataset.state).toBe('off');
        expect(asked().filter((request) => request.portfolio)).toHaveLength(1);
        expect(
            asked()
                .flatMap((request) => request.ids)
                .sort((a, b) => a - b),
        ).toEqual([9, 11, 12]);
        expect(asked()[0]).toMatchObject({start: '2026-01-01', end: todayIso()});
    });

    it('puts the benchmark chosen above first', async () => {
        open();

        await waitFor(() => expect(series()).toBe('portfolio,benchmark-7,benchmark-9,benchmark-12'));
        expect(badge(11).dataset.state).toBe('off');
    });

    it('asks nothing when the period, the page’s figures or the choice among lit benchmarks change', async () => {
        const {inputs} = open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        const before = queryApi.mock.calls.length;

        inputs.dateStart = '2020-01-01';
        inputs.reloadMark = 1;
        inputs.chosenId = 9;
        await settle();

        expect(queryApi.mock.calls).toHaveLength(before);
        expect(section().dataset.years).toBe('2022,2023,2024,2025,2026');
    });

    it('asks a benchmark lit later alone, and nothing for one turned off and on again', async () => {
        open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        const before = queryApi.mock.calls.length;

        await fireEvent.click(badge(9));
        await fireEvent.click(badge(9));
        await settle();
        expect(queryApi.mock.calls).toHaveLength(before);

        await fireEvent.click(badge(11));
        await waitFor(() => expect(badge(11).dataset.state).toBe('unavailable'));
        expect(asked().slice(before)).toMatchObject([{portfolio: false, ids: [11]}]);
    });

    it('says why a lit benchmark has no bars, and the generic words for a reason it does not know', async () => {
        const reasons: Record<number, string> = {9: 'no_price_source', 12: 'missing_fx', 11: 'a_reason_from_tomorrow'};
        queryApi.mockImplementation(async (request: RiskQueryRequest) => {
            const answer = answerTo(request);
            answer.items[0].output.benchmarks = answer.items[0].output.benchmarks.map((item) => ({asset_id: item.asset_id, years: [], unavailable_reason: reasons[item.asset_id] ?? null}));
            return answer;
        });
        open({chosenId: null});
        await waitFor(() => expect(badge(11).dataset.state).toBe('unavailable'));

        expect(badge(9)).toHaveAccessibleDescription(get(_)('risk.levels.l3.bars.reason.no_price_source'));
        expect(badge(12)).toHaveAccessibleDescription(get(_)('risk.levels.l3.bars.reason.missing_fx'));
        expect(badge(11)).toHaveAccessibleDescription(get(_)('risk.levels.l3.bars.unavailable'));
    });

    it('draws no bar, never a zero, for a year a benchmark has no prices', async () => {
        open();
        await waitFor(() => expect(series()).toContain('benchmark-9'));
        await settle();

        expect(lastOption().series.find((item) => item.id === 'benchmark-9')?.data).toEqual(['-', '-', 0.04, 0.02, 0.01]);
    });

    it('stars the axis for the portfolio’s partial years, and a benchmark’s partial bar even with the values hidden', async () => {
        open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        await settle();

        expect(section().dataset.incomplete).toBe('2022,2026');
        const nine = lastOption().series.find((item) => item.id === 'benchmark-9');
        expect(nine?.label.show).toBe(true);
        expect(nine?.label.formatter({value: 0.04, dataIndex: 2}), 'four series: no values, only the star').toBe('*');
        expect(nine?.label.formatter({value: 0.02, dataIndex: 3})).toBe('');
        expect(lastOption().series.find((item) => item.id === 'portfolio')?.label.show).toBe(false);
    });

    it('the tooltip of a year gives every lit series’ figure, and from when to when a year is measured when it is not whole', async () => {
        open();
        await waitFor(() => expect(series()).toBe('portfolio,benchmark-7,benchmark-9,benchmark-12'));
        await settle();
        const rows = (index: number) => {
            const box = document.createElement('div');
            box.innerHTML = lastOption().tooltip.formatter([{dataIndex: index}]);
            return [...box.querySelectorAll('[data-tooltip-row]')].map((row) => [row.querySelector('span')?.textContent?.trim(), row.querySelector('b')?.textContent, row.nextElementSibling?.matches('[data-tooltip-row]') === false]);
        };
        const portfolio = get(_)('risk.levels.l3.bars.portfolio');

        expect(rows(3), '2025, whole for everyone').toEqual([
            [portfolio, '+11.0%', false],
            ['World Equity Index', '+12.0%', false],
            ['Bond Index EUR', '+2.0%', false],
            ['Emerging Index', '+5.0%', false],
        ]);
        expect(rows(4), '2026, not over for anyone').toEqual([
            [portfolio, '+4.0%', true],
            ['World Equity Index', '+5.0%', true],
            ['Bond Index EUR', '+1.0%', true],
            ['Emerging Index', '+3.0%', true],
        ]);
        expect(rows(2)[2], '2024, whole but for one benchmark').toEqual(['Bond Index EUR', '+4.0%', true]);
    });

    it('publishes whether the figures stand over the bars: never with no room for them', async () => {
        open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        expect(section().dataset.figures).toBe('false');
    });

    it('opens on the last years that fit, says so, and stops saying it once the reader has moved', async () => {
        open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        await settle();

        // jsdom gives no width: the floor of three years.
        expect(section().dataset.window).toBe('2024-2026');
        expect(lastOption().dataZoom[0]).toMatchObject({startValue: 2, endValue: 4});
        expect(screen.getByTestId('risk-l3-bars-hidden')).toHaveTextContent(get(_)('risk.levels.l3.bars.hidden', {values: {count: 3, total: 5}}));

        const chart = chartInstances.at(-1)!;
        chart.zoom = {startValue: 0, endValue: 2};
        chart.handlers.datazoom?.();
        await settle();

        expect(section().dataset.window).toBe('2022-2024');
        expect(screen.queryByTestId('risk-l3-bars-hidden')).toBeNull();

        await fireEvent.click(badge(9));
        await settle();
        expect(lastOption().dataZoom[0], 'the reader’s window stays through a redraw').toMatchObject({startValue: 0, endValue: 2});
    });

    it('draws and asks nothing when the engine does not offer the analysis', async () => {
        open({catalog: {items: []} as unknown as RiskCatalogResponse});
        await settle();

        expect(screen.queryByTestId('risk-l3-bars')).toBeNull();
        expect(queryApi).not.toHaveBeenCalled();
    });

    it('waits for the real start of «All» before asking', async () => {
        const {inputs} = open({dateStart: resolveDateSentinel('min')});
        await settle();
        expect(queryApi).not.toHaveBeenCalled();
        expect(screen.getByTestId('risk-l3-bars-loading')).toBeInTheDocument();

        inputs.dateStart = '2019-05-06';
        await waitFor(() => expect(section()).toBeInTheDocument());
        expect(asked()[0].start).toBe('2019-05-06');
    });

    it('keeps the bars, faded, while they are asked again after a write', async () => {
        const {inputs} = open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));

        let land!: () => void;
        const gate = new Promise<void>((resolve) => (land = resolve));
        queryApi.mockImplementationOnce(async (request: RiskQueryRequest) => {
            await gate;
            return answerTo(request);
        });
        const before = queryApi.mock.calls.length;
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        inputs.reloadMark = 1;
        await settle();

        expect(section().dataset.state).toBe('refreshing');
        expect(series()).toContain('portfolio');
        expect(asked().slice(before)).toMatchObject([{portfolio: true, ids: [7, 9, 12]}]);
        land();
        await waitFor(() => expect(section().dataset.state).toBe('ready'));
    });

    it('is busy while a question it has no bars for is on its way, and not while they are asked again after a write', async () => {
        let land: () => void = () => {};
        const held = () => async (request: RiskQueryRequest) => {
            await new Promise<void>((resolve) => (land = resolve));
            return answerTo(request);
        };
        queryApi.mockImplementationOnce(held());
        const {inputs, bars} = open();
        await settle();
        expect(bars.busy).toBe(true);
        land();
        await waitFor(() => expect(series()).toContain('benchmark-12'));
        await waitFor(() => expect(bars.busy).toBe(false));

        // The reload after a write is the page's own: the bars stay, faded, and the panel does not say busy (Z-15).
        queryApi.mockImplementationOnce(held());
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        inputs.reloadMark = 1;
        await settle();
        expect(section().dataset.state).toBe('refreshing');
        expect(bars.busy).toBe(false);
        land();
        await waitFor(() => expect(section().dataset.state).toBe('ready'));

        // A benchmark the reader lights has no bars yet: a question of theirs.
        queryApi.mockImplementationOnce(held());
        await fireEvent.click(badge(11));
        await settle();
        expect(bars.busy).toBe(true);
        land();
        await waitFor(() => expect(bars.busy).toBe(false));

        // Another currency is another question, with no bars of its own yet, even with the same benchmarks lit.
        queryApi.mockImplementationOnce(held());
        inputs.currency = 'USD';
        await settle();
        expect(bars.busy).toBe(true);
        land();
        await waitFor(() => expect(bars.busy).toBe(false));
    });

    it('keeps the bars and tells the panel when a refresh fails', async () => {
        const {inputs, onrefreshfailed} = open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));

        queryApi.mockRejectedValueOnce(new Error('down'));
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        inputs.reloadMark = 1;

        await waitFor(() => expect(onrefreshfailed).toHaveBeenCalledOnce());
        expect(series()).toContain('portfolio');
    });

    it('asks a failed refresh once, whatever else changes afterwards', async () => {
        const {inputs, onrefreshfailed} = open();
        await waitFor(() => expect(series()).toContain('benchmark-12'));

        queryApi.mockRejectedValue(new Error('down'));
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        inputs.reloadMark = 1;
        await waitFor(() => expect(onrefreshfailed).toHaveBeenCalledOnce());
        const before = queryApi.mock.calls.length;

        inputs.chosenName = 'another name';
        inputs.flagged = [...(inputs.flagged ?? [])];
        inputs.catalog = {...CATALOG};
        inputs.chosenId = 9;
        await settle();

        expect(queryApi.mock.calls).toHaveLength(before);
        expect(onrefreshfailed).toHaveBeenCalledOnce();
    });

    describe('«Sync» for the bars that are missing', () => {
        const LIT = [7, 12];
        const flagged = LIT.map((id) => ({id, name: `Invented ${id}`}));
        const button = () => screen.queryByTestId('risk-l3-bars-sync');
        const note = () => screen.queryByTestId('risk-l3-bars-sync-note');

        it('is not there while the years on screen have every bar, and comes with the years that lack one', async () => {
            const {onsync} = open({flagged});
            await waitFor(() => expect(series()).toContain('benchmark-12'));
            await settle();
            expect(section().dataset.window).toBe('2024-2026');
            expect(section().dataset.gaps).toBe('');
            expect(button()).toBeNull();
            expect(note()).toBeNull();

            // Back to 2022, where benchmark 12 has no bar.
            const chart = chartInstances.at(-1)!;
            chart.zoom = {startValue: 0, endValue: 2};
            chart.handlers.datazoom?.();
            await settle();
            expect(section().dataset.gaps).toBe('12');
            expect(note()).toHaveTextContent(get(_)('risk.levels.l3.bars.sync.note'));
            expect(onsync, 'nothing starts on its own').not.toHaveBeenCalled();

            await fireEvent.click(button()!);
            expect(onsync).toHaveBeenCalledExactlyOnceWith({assetIds: [12], start: '2022-02-23', end: '2024-12-31'});
        });

        it('goes away with the benchmark turned off, and never comes for one without a price source', async () => {
            open();
            await waitFor(() => expect(series()).toContain('benchmark-12'));
            await settle();
            expect(section().dataset.gaps, '9 is partial in 2024, but nothing can download its prices').toBe('');

            await fireEvent.click(badge(11));
            await waitFor(() => expect(badge(11).dataset.state).toBe('unavailable'));
            expect(section().dataset.gaps).toBe('11');
            expect(button()).toHaveAccessibleName(get(_)('risk.levels.l3.bars.sync.label'));

            await fireEvent.click(badge(11));
            await settle();
            expect(button()).toBeNull();
        });
    });

    it('says the risk data could not be loaded when the first question fails', async () => {
        queryApi.mockRejectedValue(new Error('down'));
        open();

        await waitFor(() => expect(screen.getByTestId('risk-l3-bars-failed')).toHaveTextContent(get(_)('risk.states.loadFailed')));
        expect(screen.queryByTestId('risk-l3-bars')).toBeNull();
    });
});
