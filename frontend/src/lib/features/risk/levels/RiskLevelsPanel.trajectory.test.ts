// @vitest-environment jsdom
/**
 * RiskLevelsPanel and L3 over time (B30): what the portfolio's page does while a question for the tracks is on its way,
 * and when one fails. The panel, its controller and the trajectory's state are the real ones; the memory of the tracks and
 * the risk questions are answered by hand, and the chart is a stand-in. Every figure is invented.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const fetchRiskCatalog = vi.hoisted(() => vi.fn());
const fetchRiskScenarioCatalog = vi.hoisted(() => vi.fn());
const queryRisk = vi.hoisted(() => vi.fn());
const invalidateRisk = vi.hoisted(() => vi.fn());
vi.mock('$lib/features/risk/riskStore.svelte', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/features/risk/riskStore.svelte')>();
    return {...actual, fetchRiskCatalog, fetchRiskScenarioCatalog, queryRisk, invalidateRisk, hasRiskCapability: () => true};
});

const memory = vi.hoisted(() => ({query: vi.fn(), snapshot: vi.fn()}));
vi.mock('$lib/features/risk/trajectoryStore.svelte', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/features/risk/trajectoryStore.svelte')>();
    return {...actual, queryTrajectory: memory.query, getTrajectorySnapshot: memory.snapshot};
});

const chart = vi.hoisted(() => ({
    ScatterChartStandIn(anchor: ChildNode, props: {testId?: string}): void {
        const stand = document.createElement('div');
        stand.setAttribute('data-testid', props.testId ?? 'scatter');
        anchor.before(stand);
    },
}));
vi.mock('$lib/components/charts/ScatterChart.svelte', () => ({default: chart.ScatterChartStandIn}));

// jsdom has no canvas: the yearly bars draw into a stand-in
vi.mock('$lib/components/charts/echarts', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/components/charts/echarts')>()),
    echarts: {init: (dom: unknown) => ({setOption: () => {}, getOption: () => ({}), getDom: () => dom, getZr: () => ({on: () => {}, off: () => {}}), on: () => {}, off: () => {}, dispatchAction: () => {}, clear: () => {}, resize: () => {}, isDisposed: () => false, dispose: () => {}})},
}));

// The yearly bars light the assets marked «benchmark», once the asset list is in: one invented benchmark
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    ensureAssetsLoaded: async () => undefined,
    getAllAssets: () => [{id: 7, display_name: 'Invented 7', active: true, is_benchmark: true}],
    getAssetInfo: (id: number) => (id === 7 ? {id: 7, display_name: 'Invented 7', currency: 'USD', provider_code: 'invented'} : undefined),
}));

// The sync window: a stand-in that keeps what it was opened with, and lets a test say a sync ended
const sync = vi.hoisted(() => ({props: null as null | {open: boolean; dateStart: string; dateEnd: string; assets: {id: number}[]; fxPairs: string[]; onsynced: (detail: {accepted: boolean}) => void}}));
/** What the window was opened with, read now: a test that empties it first would otherwise read it as null for good. */
const opened = () => sync.props;
vi.mock('$lib/components/ui/modals/PageSyncModal.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof sync.props>) => {
        // The bars' window exists only once opened; the header's is always mounted, closed
        if (props.open) sync.props = props;
    },
}));
vi.mock('$lib/stores/reference/fxRoutesStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/fxRoutesStore')>()),
    getConfiguredPairSlugs: () => new Set(['EUR-USD']),
}));

// The picker confirms the benchmark a test chose, and nothing when it chose none
const picker = vi.hoisted(() => ({benchmark: null as number | null}));
vi.mock('$lib/features/risk/BenchmarkSelect.svelte', () => ({
    default: (_anchor: unknown, props: {value: number | null; state: string}) => {
        if (picker.benchmark === null) return;
        props.value = picker.benchmark;
        props.state = 'set';
    },
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {riskBenchmark} from '$lib/features/risk/riskBenchmarkStore.svelte';
import type {RiskScope} from '$lib/features/risk/riskRequest';
import type {TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import RiskLevelsPanel from './RiskLevelsPanel.svelte';

const DAY = '2025-12-26';
const LAYERS = ['trajectory_positions', 'trajectory_ratios', 'trajectory_portfolio'];
const CATALOG = {items: LAYERS.map((analytic_code) => ({analytic_code, supported_scopes: ['portfolio'], supported_modes: ['historical']}))};
const POINT = {x: 0.1, y: 0.05, x_err: 0.01, y_err: 0.1, window_return: 0.02, sharpe: 0.7, sortino: 0.9};
const TRACKS: TrajectoryTracks = {
    windowDays: 365,
    stepWeeks: 1,
    calendarId: 'calendar-1',
    instants: [DAY],
    subjects: {'asset:7': {assetId: 7, label: 'Invented 7', role: 'asset', absent: [], points: {[DAY]: POINT}}},
    portfolio: {firstDay: null, appearsOn: null, longestWindowDays: null, points: {[DAY]: POINT}, absent: [], holdings: {}, cash: {}, sold: {}},
};
const answered = () => ({tracks: TRACKS, results: {}, stale: false, missing: []});
const PROPS = {scope: {kind: 'portfolio'} as RiskScope, dateStart: '2025-01-01', dateEnd: '2025-12-31', targetCurrency: 'EUR', refreshVersion: 0};

/** The comparison of benchmark 7 with the portfolio, over the period it was asked for: one calendar year. */
const comparisonFrom = (start: string) => ({
    analytic_code: 'comparison',
    status: 'ok',
    output: {
        comparison_asset_id: 7,
        active_return: 0.01,
        tracking_error: 0.02,
        information_ratio: 0.5,
        primary_cumulative_return: 0.1,
        comparison_cumulative_return: 0.09,
        period_start: start,
        period_end: '2025-12-31',
        calendar_years: [{year: Number(start.slice(0, 4)), start_date: start, end_date: '2025-12-31', primary_return: 0.1, comparison_return: 0.09, complete: true}],
    },
});

/** The yearly bars' answer: the whole life of the portfolio, whatever the period asked. */
const yearly = (year: number) => ({year, start_date: `${year}-01-01`, end_date: `${year}-12-31`, period_return: 0.05, complete: true});
const YEARLY_ITEM = {
    instance_id: 'bars',
    analytic_code: 'yearly_returns',
    status: 'ok',
    output: {kind: 'yearly_returns', portfolio_years: [2023, 2024, 2025].map(yearly), benchmarks: [{asset_id: 7, years: [2023, 2024, 2025].map(yearly), unavailable_reason: null}]},
};

const panel = () => screen.getByTestId('risk-levels-panel');
const refused = () => Promise.reject(new Error('invented: the request was refused'));

async function mountMoving() {
    const view = render(RiskLevelsPanel, {props: PROPS});
    await waitFor(() => expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-instant', DAY));
    await waitFor(() => expect(panel()).toHaveAttribute('data-busy', 'false'));
    return view;
}

beforeAll(async () => {
    await setupI18n('en');
});

let session = 0;

beforeEach(() => {
    // A new session: the yearly bars keep nothing of the test before.
    transitionClientSession((session += 1));
    fetchRiskCatalog.mockReset().mockResolvedValue(CATALOG);
    fetchRiskScenarioCatalog.mockReset().mockResolvedValue({items: []});
    invalidateRisk.mockReset();
    // A new list at every answer: the trajectory asks again when the page's figures are replaced
    queryRisk.mockReset().mockImplementation(async () => ({items: []}));
    memory.snapshot.mockReset().mockReturnValue({tracks: null, results: {}, stale: false, missing: ['positions']});
    memory.query.mockReset().mockImplementation(async () => answered());
});

afterEach(() => {
    cleanup();
    picker.benchmark = null;
    riskBenchmark.set(null);
    vi.restoreAllMocks();
});

describe('RiskLevelsPanel — L3 over time, while a question is on its way and when it fails', () => {
    it('is busy while a new question for the tracks is on its way', async () => {
        const view = await mountMoving();
        let land: () => void = () => {};
        memory.query.mockImplementation(() => new Promise((resolve) => (land = () => resolve(answered()))));

        await view.rerender({dateStart: '2024-01-01'});

        await waitFor(() => expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-state', 'refreshing'));
        await waitFor(() => expect(queryRisk.mock.calls.length).toBeGreaterThan(2));
        expect(panel()).toHaveAttribute('data-busy', 'true');
        land();
        await waitFor(() => expect(panel()).toHaveAttribute('data-busy', 'false'));
    });

    it('draws the still view, its line and the window commands when a new question fails, without a toast', async () => {
        const toast = vi.spyOn(toasts, 'error');
        const view = await mountMoving();
        memory.query.mockImplementation(refused);

        await view.rerender({dateStart: '2024-01-01'});

        await waitFor(() => expect(screen.getByTestId('risk-l3-trajectory-unavailable')).toBeInTheDocument());
        expect(screen.queryByTestId('risk-l3-time-slider')).toBeNull();
        expect(screen.getByTestId('risk-l3-window')).toBeInTheDocument();
        await waitFor(() => expect(panel()).toHaveAttribute('data-busy', 'false'));
        expect(toast).not.toHaveBeenCalled();
    });

    it('reads the new period’s comparison in the still view, while the yearly bars keep the whole life', async () => {
        picker.benchmark = 7;
        riskBenchmark.set(7);
        type Request = {analytics: {analytic_code: string}[]; date_range: {start: string}};
        queryRisk.mockImplementation(async (request: Request) => {
            const asks = (code: string) => request.analytics.some((analytic) => analytic.analytic_code === code);
            if (asks('yearly_returns')) return {items: [YEARLY_ITEM]};
            return {items: asks('comparison') ? [comparisonFrom(request.date_range.start)] : []};
        });
        const view = await mountMoving();
        await waitFor(() => expect(screen.getByTestId('risk-l3-active')).toBeInTheDocument());
        memory.query.mockImplementation(refused);

        await view.rerender({dateStart: '2024-01-01'});

        await waitFor(() => expect(screen.getByTestId('risk-l3-trajectory-unavailable')).toBeInTheDocument());
        // The answer of the new period in the table and in the difference; the bars read their own, over the whole life
        await waitFor(() => expect(screen.getByTestId('risk-l3-bars')).toHaveAttribute('data-years', '2023,2024,2025'));
        expect(screen.getByTestId('risk-l3-bars')).toHaveAttribute('data-series', 'portfolio,benchmark-7');
        const still = screen.getByTestId('risk-l3');
        const mark = still.querySelector('[data-role-mark="benchmark"]');
        expect(mark?.closest('tr')).toHaveTextContent('Invented 7');
        expect(within(screen.getByTestId('risk-l3-active')).getByTestId('risk-l3-active-period')).toHaveAttribute('data-start', '2024-01-01');
    });

    it.each([
        ['leaves when the sync brought the bars', true],
        ['stays when the bars are still missing', false],
    ])('«Sync» of the yearly bars opens the sync window on the benchmark and its years, asks the bars again and %s', async (_name, cured) => {
        sync.props = null;
        let synced = false;
        type Request = {analytics: {analytic_code: string}[]};
        const short = {...YEARLY_ITEM, output: {...YEARLY_ITEM.output, benchmarks: [{asset_id: 7, years: [2025].map(yearly), unavailable_reason: null}]}};
        const barsAsked = () => queryRisk.mock.calls.filter(([request]) => (request as Request).analytics.some((analytic) => analytic.analytic_code === 'yearly_returns')).length;
        queryRisk.mockImplementation(async (request: Request) => ({items: request.analytics.some((analytic) => analytic.analytic_code === 'yearly_returns') ? [synced && cured ? YEARLY_ITEM : short] : []}));
        await mountMoving();
        const button = await screen.findByTestId('risk-l3-bars-sync');
        expect(sync.props, 'nothing opens on its own').toBeNull();

        await fireEvent.click(button);

        await waitFor(() => expect(sync.props).not.toBeNull());
        expect(sync.props).toMatchObject({dateStart: '2022-12-22', dateEnd: '2025-12-31', fxPairs: ['EUR-USD']});
        expect(opened()?.assets.map((asset) => asset.id)).toEqual([7]);
        const before = barsAsked();
        synced = true;
        opened()?.onsynced({accepted: true});

        await waitFor(() => expect(barsAsked()).toBeGreaterThan(before));
        await waitFor(() => expect(screen.getByTestId('risk-l3-bars')).toHaveAttribute('data-state', 'ready'));
        await waitFor(() => expect(screen.getByTestId('risk-l3-bars')).toHaveAttribute('data-gaps', cured ? '' : '7'));
        expect(screen.queryByTestId('risk-l3-bars-sync') === null).toBe(cured);
        // What the window was opened on stays while it is open, whatever the bars say meanwhile
        expect(opened()?.assets.map((asset) => asset.id)).toEqual([7]);
    });

    it('keeps the tracks and says so when the same question fails on a reload', async () => {
        const toast = vi.spyOn(toasts, 'error');
        const view = await mountMoving();
        memory.query.mockImplementation(refused);

        await view.rerender({refreshVersion: 1});

        await waitFor(() => expect(toast).toHaveBeenCalledTimes(1));
        expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-trajectory', 'true');
        expect(screen.queryByTestId('risk-l3-trajectory-unavailable')).toBeNull();
    });
});
