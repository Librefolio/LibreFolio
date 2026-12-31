// @vitest-environment jsdom
/**
 * PositionsPanel — component test (Vitest + jsdom), Y5-2 (#48): the per-position return chart wired under
 * the Holdings table.
 *
 * ## Subject
 *
 * In the Holdings + Table view, and only there, the panel mounts `PositionsReturnChart` under the table:
 *
 * - with NO row selected it draws the portfolio line alone, built from `portfolioHistory`;
 * - selecting rows asks the parent for the series of exactly those positions —
 *   `onRequestPositionsSeries(selectionKeys(rows))`, once per change, never on mount and never for an empty
 *   selection — and the answer (`positionsSeries`) is drawn beside the portfolio line;
 * - the chart's view (absolute / percentage) is panel state kept per user under
 *   `getUserStorageKey('dashboard-positions-chart-view')`, `percentage` by default;
 * - the legend hides and shows lines without asking for anything new.
 *
 * ## What is real, what is replaced
 *
 * The real panel, the real `ExposureTable` (so selection goes through its real checkboxes) and the real
 * `PositionsReturnChart`. Replaced: `echarts` (a recorder: the option is what is read), `$lib/api` (the
 * table's reference-data loads), `localStorage` (a Map, emptied before each case; the product's own
 * `getUserStorageKey` builds the keys) and `getClientRects` (jsdom lays nothing out).
 *
 * Rows are found by their real keys (`dt-row-checkbox-<asset>-<broker>`), lines by `data-line-count` and
 * the legend ids. Nothing translated is asserted.
 */
import {afterAll, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        setOptionCalls: Array<{option: Record<string, unknown>; opts: unknown}>;
        [method: string]: unknown;
    }
    const chartInstances: FakeChart[] = [];

    function createFakeChart(dom: unknown): FakeChart {
        let disposed = false;
        const chart: FakeChart = {
            setOptionCalls: [],
            setOption(option: Record<string, unknown>, opts?: unknown) {
                chart.setOptionCalls.push({option, opts});
            },
            getOption: () => ({}),
            getDom: () => dom,
            getWidth: () => 800,
            getHeight: () => 400,
            on: () => {},
            off: () => {},
            dispatchAction: () => {},
            resize: () => {},
            clear: () => {},
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
            },
        };
        chartInstances.push(chart);
        return chart;
    }

    return {
        chartInstances,
        echartsModule: {
            init: (dom: unknown) => createFakeChart(dom),
            format: {getTextRect: (text: string) => ({x: 0, y: 0, width: text.length * 7, height: 14})},
        },
    };
});

vi.mock('echarts', () => echartsModule);

// The signed-in user, as `utils/storage` reads it: nobody unless a case signs one in.
const session = vi.hoisted(() => ({currentUser: null as null | {set: (user: {id: number} | null) => void}}));
vi.mock('$lib/stores/app/auth', async (importOriginal) => {
    const {writable} = await import('svelte/store');
    const currentUser = writable<{id: number} | null>(null);
    session.currentUser = currentUser;
    return {...(await importOriginal<typeof import('$lib/stores/app/auth')>()), currentUser};
});

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get(_target, property) {
                if (property === 'list_currencies_api_v1_utilities_currencies_get') return vi.fn(async () => ({items: []}));
                if (property === 'list_assets_api_v1_assets_query_get') return vi.fn(async () => []);
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

const storage = new Map<string, string>();
vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => void storage.set(key, value),
    removeItem: (key: string) => void storage.delete(key),
});

import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {getUserStorageKey} from '$lib/utils/storage';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import type {ComponentProps} from 'svelte';
import PositionsPanel from './PositionsPanel.svelte';
import {makePositionKey} from './positionKey';
import {growthBrokerColor} from '$lib/theme/chartPalettes';
import {isDarkTheme} from '$lib/theme/themeMode';
import type {HistoryPointLike, PositionKey, PositionsSeriesResponse, PositionSeries} from './positionsSeries';

// =============================================================================
// Fixtures
// =============================================================================

function holding(assetId: number, brokerId: number | null) {
    return {
        asset_id: assetId,
        asset_name: `Asset ${assetId}`,
        asset_type: 'STOCK',
        broker_id: brokerId,
        broker_name: brokerId == null ? null : `Broker ${brokerId}`,
        quantity: '10',
        current_value: String(assetId * 1000), // distinct, so the table order is deterministic: 33, 22, 11
        yield_on_cost: {
            status: 'no_income',
            value: '0',
            reason: null,
            provenance: {source: 'transactions', window_start: '2025-09-12', window_end: '2026-09-11', first_pair_transaction_date: null, gross_income_per_unit: null, fx: [], issue_date: null, issue_pair: null},
        },
    };
}

/** A summary as the panel reads it; the store's type is the generated one, so the fixture is cast. */
function summaryOf(...holdings: Array<ReturnType<typeof holding>>) {
    return {net_worth: {code: 'EUR', amount: '60000'}, holdings, holding_groups: []} as never;
}

const SUMMARY = () => summaryOf(holding(11, 1), holding(22, 1), holding(33, 2));

/** A period's contribution: the three open positions, and asset 55 at broker 1 sold out inside the period. */
function contributionPosition(assetId: number, brokerId: number, isFullySold: boolean) {
    return {asset_id: assetId, asset_name: isFullySold ? `Sold ${assetId}` : `Asset ${assetId}`, asset_type: 'STOCK', broker_id: brokerId, broker_name: `Broker ${brokerId}`, period_pnl: '10', start_value: '100', end_value: isFullySold ? '0' : '110', is_fully_sold: isFullySold};
}
const CONTRIBUTION = () => ({positions: [contributionPosition(11, 1, false), contributionPosition(22, 1, false), contributionPosition(33, 2, false), contributionPosition(55, 1, true)], unallocated: [], other_effects: [], gross_gains: '10', gross_losses: '0'}) as never;

const HISTORY: HistoryPointLike[] = [
    {date: '2026-01-02', through: '2026-01-02', pnl_from_start: {code: 'EUR', amount: '0'}, twrr_base100: '100'},
    {date: '2026-01-03', through: '2026-01-03', pnl_from_start: {code: 'EUR', amount: '150'}, twrr_base100: '102'},
    {date: '2026-01-04', through: '2026-01-04', pnl_from_start: {code: 'EUR', amount: '-100'}, twrr_base100: '98.5'},
];

function seriesFor(assetId: number, brokerId: number | null, pnls: Array<[string, string]>): PositionSeries {
    return {
        key: {asset_id: assetId, broker_id: brokerId},
        asset_name: `Asset ${assetId}`,
        asset_ticker: null,
        broker_name: brokerId == null ? null : `Broker ${brokerId}`,
        closed_on: null,
        complete: true,
        points: pnls.map(([pnl, pct], i) => ({
            date: `2026-01-0${i + 2}`,
            through: `2026-01-0${i + 2}`,
            quantity: '10',
            market_value: '1000',
            pnl,
            pnl_percent: pct,
            base100: String(100 * (1 + Number(pct))),
            complete: true,
        })),
    };
}

const response = (...list: PositionSeries[]): PositionsSeriesResponse => ({currency: 'EUR', range: {start: '2026-01-02', end: '2026-01-04'}, series: list});

type PanelProps = Record<string, unknown>;

function panelProps(overrides: PanelProps = {}): ComponentProps<typeof PositionsPanel> {
    return {summary: SUMMARY(), contribution: null, portfolioHistory: HISTORY, ...overrides} as unknown as ComponentProps<typeof PositionsPanel>;
}

/** Mounts the panel and waits for the holdings rows. */
async function mountPanel(overrides: PanelProps = {}) {
    const view = render(PositionsPanel, {props: panelProps(overrides)});
    await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]').length).toBeGreaterThan(0));
    return view;
}

const chartRoot = () => screen.getByTestId('positions-return-chart');
const checkbox = (key: string) => screen.getByTestId(`dt-row-checkbox-${key}`);
const keyOf = (assetId: number, brokerId: number | null): PositionKey => ({asset_id: assetId, broker_id: brokerId});

// Reading the option the chart handed ECharts ------------------------------------------------------------------

type Json = Record<string, unknown>;

function lastSeries(): Json[] | undefined {
    for (const chart of [...chartInstances].reverse()) {
        for (let i = chart.setOptionCalls.length - 1; i >= 0; i--) {
            const series = chart.setOptionCalls[i].option.series;
            if (Array.isArray(series)) return series as Json[];
        }
    }
    return undefined;
}

const LINE_IDS = ['portfolio', '11-1', '22-1', '33-2'];
const drawnIds = (): string[] =>
    (lastSeries() ?? [])
        .map((s) => s.id)
        .filter((id): id is string => typeof id === 'string' && LINE_IDS.includes(id))
        .sort();

function datumValue(datum: unknown): unknown {
    if (Array.isArray(datum)) return datum[datum.length - 1];
    if (datum && typeof datum === 'object' && 'value' in (datum as Json)) return datumValue((datum as Json).value);
    return datum;
}

const valuesOfSeries = (id: string): unknown[] => (((lastSeries() ?? []).find((s) => s.id === id)?.data as unknown[]) ?? []).map(datumValue);

const CHART_VIEW_KEY = () => getUserStorageKey('dashboard-positions-chart-view');

let restoreLayout: (() => void) | undefined;

beforeAll(async () => {
    await setupI18n();
    const spy = vi.spyOn(Element.prototype, 'getClientRects').mockImplementation(() => [{x: 0, y: 0, top: 0, left: 0, width: 800, height: 400, right: 800, bottom: 400}] as unknown as DOMRectList);
    restoreLayout = () => spy.mockRestore();
});

afterAll(() => {
    restoreLayout?.();
});

beforeEach(() => {
    storage.clear();
    chartInstances.length = 0;
    session.currentUser?.set(null);
});

// =============================================================================
// Where the chart is mounted
// =============================================================================

describe('PositionsPanel — the return chart is Holdings + Table only', () => {
    it('Holdings + Table (the default): the chart is under the table', async () => {
        await mountPanel();
        expect(chartRoot()).toBeInTheDocument();
        expect(screen.getByTestId('exposure-table')).toBeInTheDocument();
    });

    it('Holdings + Map: no chart', async () => {
        storage.set(getUserStorageKey('dashboard-positions-semantic'), 'holdings');
        storage.set(getUserStorageKey('dashboard-positions-visual'), 'map');
        render(PositionsPanel, {props: panelProps()});
        await waitFor(() => expect(screen.getByTestId('positions-toggle-map')).toHaveAttribute('aria-pressed', 'true'));
        expect(screen.queryByTestId('positions-return-chart')).toBeNull();
    });

    it('switching from the table to the map takes the chart away', async () => {
        await mountPanel();
        expect(chartRoot()).toBeInTheDocument();
        await fireEvent.click(screen.getByTestId('positions-toggle-map'));
        await waitFor(() => expect(screen.queryByTestId('positions-return-chart')).toBeNull());
    });

    it('Performance + Table: the chart is under the table too, beside the allocation (FB-12)', async () => {
        storage.set(getUserStorageKey('dashboard-positions-semantic'), 'performance');
        render(PositionsPanel, {props: panelProps({contribution: CONTRIBUTION()})});
        await waitFor(() => expect(screen.getByTestId('positions-toggle-performance')).toHaveAttribute('aria-pressed', 'true'));
        await waitFor(() => expect(screen.getByTestId('contribution-table')).toBeInTheDocument());
        expect(chartRoot()).toBeInTheDocument();
        expect(within(screen.getByTestId('positions-chart-section')).getByTestId('allocation-panel')).toBeInTheDocument();
    });

    it('Performance + Map: no chart', async () => {
        storage.set(getUserStorageKey('dashboard-positions-semantic'), 'performance');
        storage.set(getUserStorageKey('dashboard-positions-visual'), 'map');
        render(PositionsPanel, {props: panelProps({contribution: CONTRIBUTION()})});
        await waitFor(() => expect(screen.getByTestId('positions-toggle-map')).toHaveAttribute('aria-pressed', 'true'));
        expect(screen.queryByTestId('positions-return-chart')).toBeNull();
    });
});

// =============================================================================
// No selection: the portfolio line alone
// =============================================================================

describe('PositionsPanel — with no row selected', () => {
    it('draws the portfolio line alone, from portfolioHistory', async () => {
        await mountPanel();
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '1'));
        expect(chartRoot()).toHaveAttribute('data-state', 'ready');
        expect(screen.getByTestId('positions-chart-legend-portfolio')).toHaveAttribute('data-kind', 'portfolio');
        await waitFor(() => expect(drawnIds()).toEqual(['portfolio']));
    });

    it('asks for nothing on mount', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries});
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-state', 'ready'));
        expect(onRequestPositionsSeries).not.toHaveBeenCalled();
    });

    it('without a history there is no line to draw: the chart is empty', async () => {
        await mountPanel({portfolioHistory: []});
        expect(chartRoot()).toHaveAttribute('data-line-count', '0');
        expect(chartRoot()).toHaveAttribute('data-state', 'empty');
    });

    it('the portfolio line is the Dashboard’s: base 100 of the TWRR in the percentage view', async () => {
        await mountPanel();
        await waitFor(() => expect(valuesOfSeries('portfolio')).toHaveLength(3));
        const values = valuesOfSeries('portfolio') as number[];
        expect(values[0]).toBe(100);
        expect(values[1]).toBeCloseTo(102, 9);
        expect(values[2]).toBeCloseTo(98.5, 9);
    });
});

// =============================================================================
// Selecting rows
// =============================================================================

describe('PositionsPanel — selecting rows asks for their series', () => {
    it('one row: onRequestPositionsSeries once, with that row’s key', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries});
        await fireEvent.click(checkbox('22-1'));

        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));
        expect(onRequestPositionsSeries).toHaveBeenCalledWith([keyOf(22, 1)]);
    });

    it('a second row: asked again, once, with both keys in table order', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries});
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));

        await fireEvent.click(checkbox('33-2'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(2));
        expect(onRequestPositionsSeries).toHaveBeenLastCalledWith([keyOf(33, 2), keyOf(22, 1)]);
    });

    it('a holding without a broker is asked with broker_id null', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries, summary: summaryOf(holding(11, 1), holding(44, null))});
        await fireEvent.click(checkbox('44-0'));

        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));
        expect(onRequestPositionsSeries).toHaveBeenCalledWith([keyOf(44, null)]);
    });

    it('emptying the selection does not ask: the chart falls back to the portfolio line', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries});
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));

        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(checkbox('22-1')).toHaveAttribute('data-state', 'unchecked'));
        expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1);
    });

    it('works without the callback: the selection is still made, the chart still shows the portfolio', async () => {
        await mountPanel();
        await fireEvent.click(checkbox('22-1'));

        await waitFor(() => expect(checkbox('22-1')).toHaveAttribute('data-state', 'checked'));
        expect(chartRoot()).toHaveAttribute('data-line-count', '1');
        expect(chartRoot()).toHaveAttribute('data-state', 'ready');
    });
});

// =============================================================================
// The answer is drawn
// =============================================================================

describe('PositionsPanel — the series answer is drawn with the portfolio line', () => {
    const answer = () =>
        response(
            seriesFor(22, 1, [
                ['0', '0'],
                ['90', '0.1'],
                ['-45', '-0.05'],
            ]),
            seriesFor(33, 2, [
                ['0', '0'],
                ['10', '0.01'],
                ['20', '0.02'],
            ]),
        );

    it('each series of the response is a line beside the portfolio line', async () => {
        const view = await mountPanel({onRequestPositionsSeries: vi.fn()});
        await fireEvent.click(checkbox('22-1'));
        await fireEvent.click(checkbox('33-2'));

        await view.rerender(panelProps({onRequestPositionsSeries: vi.fn(), positionsSeries: answer()}));

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '3'));
        expect(screen.getByTestId('positions-chart-legend-22-1')).toBeInTheDocument();
        expect(screen.getByTestId('positions-chart-legend-33-2')).toBeInTheDocument();
        await waitFor(() => expect(drawnIds()).toEqual(['22-1', '33-2', 'portfolio']));
    });

    it('the percentage view draws base 100 of each position’s pnl_percent', async () => {
        const view = await mountPanel({onRequestPositionsSeries: vi.fn()});
        await fireEvent.click(checkbox('22-1'));
        await view.rerender(panelProps({onRequestPositionsSeries: vi.fn(), positionsSeries: answer()}));

        await waitFor(() => expect(valuesOfSeries('22-1')).toHaveLength(3));
        const values = valuesOfSeries('22-1') as number[];
        expect(values[0]).toBe(100);
        expect(values[1]).toBeCloseTo(110, 9);
        expect(values[2]).toBeCloseTo(95, 9);
    });

    it('the absolute view draws each position’s pnl and the portfolio’s from 0', async () => {
        storage.set(CHART_VIEW_KEY(), 'absolute');
        const view = await mountPanel({onRequestPositionsSeries: vi.fn()});
        await fireEvent.click(checkbox('22-1'));
        await view.rerender(panelProps({onRequestPositionsSeries: vi.fn(), positionsSeries: answer()}));

        await waitFor(() => expect(valuesOfSeries('22-1')).toHaveLength(3));
        expect(valuesOfSeries('22-1')).toEqual([0, 90, -45]);
        const portfolio = valuesOfSeries('portfolio') as number[];
        expect(portfolio[0]).toBe(0);
        expect(portfolio[1]).toBeCloseTo(150, 9);
        expect(portfolio[2]).toBeCloseTo(-100, 9);
    });

    it('loading: the chart says so', async () => {
        const view = await mountPanel({onRequestPositionsSeries: vi.fn()});
        await fireEvent.click(checkbox('22-1'));
        await view.rerender(panelProps({onRequestPositionsSeries: vi.fn(), positionsSeriesLoading: true}));

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-state', 'loading'));
    });

    it('failed: the chart says so', async () => {
        const view = await mountPanel({onRequestPositionsSeries: vi.fn()});
        await fireEvent.click(checkbox('22-1'));
        await view.rerender(panelProps({onRequestPositionsSeries: vi.fn(), positionsSeriesFailed: true}));

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-state', 'failed'));
    });
});

// =============================================================================
// The legend
// =============================================================================

describe('PositionsPanel — the legend hides and shows lines without a new request', () => {
    async function mountWithAnswer() {
        const onRequestPositionsSeries = vi.fn();
        const view = await mountPanel({onRequestPositionsSeries});
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));
        const props = panelProps({
            onRequestPositionsSeries,
            positionsSeries: response(
                seriesFor(22, 1, [
                    ['0', '0'],
                    ['9', '0.01'],
                    ['18', '0.02'],
                ]),
            ),
        });
        await view.rerender(props);
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '2'));
        return {onRequestPositionsSeries};
    }

    it('hiding a position removes its line; showing it brings it back; nothing is requested', async () => {
        const {onRequestPositionsSeries} = await mountWithAnswer();

        await fireEvent.click(screen.getByTestId('positions-chart-legend-22-1'));
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '1'));
        expect(screen.getByTestId('positions-chart-legend-22-1')).toHaveAttribute('aria-pressed', 'false');
        await waitFor(() => expect(drawnIds()).toEqual(['portfolio']));

        await fireEvent.click(screen.getByTestId('positions-chart-legend-22-1'));
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '2'));
        expect(screen.getByTestId('positions-chart-legend-22-1')).toHaveAttribute('aria-pressed', 'true');
        await waitFor(() => expect(drawnIds()).toEqual(['22-1', 'portfolio']));

        expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1);
    });

    it('the portfolio line can be hidden too', async () => {
        await mountWithAnswer();
        await fireEvent.click(screen.getByTestId('positions-chart-legend-portfolio'));

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '1'));
        await waitFor(() => expect(drawnIds()).toEqual(['22-1']));
    });
});

// =============================================================================
// The view
// =============================================================================

describe('PositionsPanel — the chart view is kept per user', () => {
    it('the default is percentage', async () => {
        await mountPanel();
        expect(chartRoot()).toHaveAttribute('data-view', 'percentage');
        expect(screen.getByTestId('positions-chart-view-percentage')).toHaveAttribute('aria-pressed', 'true');
    });

    it('a stored absolute view is restored at mount', async () => {
        storage.set(CHART_VIEW_KEY(), 'absolute');
        await mountPanel();
        expect(chartRoot()).toHaveAttribute('data-view', 'absolute');
        expect(screen.getByTestId('positions-chart-view-absolute')).toHaveAttribute('aria-pressed', 'true');
    });

    it('choosing a view switches the chart and stores the choice under the per-user key', async () => {
        await mountPanel();
        await fireEvent.click(screen.getByTestId('positions-chart-view-absolute'));

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-view', 'absolute'));
        await waitFor(() => expect(storage.get(CHART_VIEW_KEY())).toBe('absolute'));

        await fireEvent.click(screen.getByTestId('positions-chart-view-percentage'));
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-view', 'percentage'));
        await waitFor(() => expect(storage.get(CHART_VIEW_KEY())).toBe('percentage'));
    });

    it('changing the view asks for nothing new', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({onRequestPositionsSeries});
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1));

        await fireEvent.click(screen.getByTestId('positions-chart-view-absolute'));
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-view', 'absolute'));
        expect(onRequestPositionsSeries).toHaveBeenCalledTimes(1);
    });
});

// =============================================================================
// FB-12 · the layout: the chart beside the allocation by asset
// =============================================================================

describe('PositionsPanel — the chart sits beside the allocation by asset (FB-12)', () => {
    it('the chart section holds the chart and the allocation panel, pie and history, with no dimension tabs', async () => {
        await mountPanel();
        const section = screen.getByTestId('positions-chart-section');
        expect(within(section).getByTestId('positions-return-chart')).toBeInTheDocument();
        const allocation = within(section).getByTestId('allocation-panel');
        expect(within(allocation).getByTestId('allocation-view-now')).toBeInTheDocument();
        expect(within(allocation).getByTestId('allocation-view-history')).toBeInTheDocument();
        expect(within(allocation).queryByTestId('allocation-tab-type'), 'the allocation here is by asset only').toBeNull();
    });

    it('asks the history of the asset dimension when the user opens it', async () => {
        const onRequestAllocationHistory = vi.fn();
        await mountPanel({onRequestAllocationHistory, brokerIds: [4, 5]});
        await fireEvent.click(within(screen.getByTestId('positions-chart-section')).getByTestId('allocation-view-history'));
        await waitFor(() => expect(onRequestAllocationHistory).toHaveBeenCalledWith('asset', [4, 5]));
    });

    it('keeps its own pie / history choice: the Dashboard’s allocation view is not changed', async () => {
        await mountPanel();
        await fireEvent.click(within(screen.getByTestId('positions-chart-section')).getByTestId('allocation-view-history'));
        expect(storage.get(getUserStorageKey('dashboard-allocation-view'))).toBeUndefined();
    });
});

// =============================================================================
// FB-13 · the positions sold inside the period, in the Portfolio table
// =============================================================================

describe('PositionsPanel — the positions sold inside the period (FB-13)', () => {
    it('the Portfolio table lists them last, in italics, and the contribution is asked for them', async () => {
        const onRequestContribution = vi.fn();
        await mountPanel({contribution: CONTRIBUTION(), onRequestContribution});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="55-1"]')).not.toBeNull());
        const ids = [...document.querySelectorAll<HTMLElement>('tbody tr[data-row-id]')].map((row) => row.dataset.rowId);
        expect(ids).toEqual(['33-2', '22-1', '11-1', '55-1']);
        expect(document.querySelector('tbody tr[data-row-id="55-1"]')?.className).toContain('italic');
        // The contribution was already there: nothing to ask.
        expect(onRequestContribution).not.toHaveBeenCalled();
    });

    it('without the contribution the Portfolio table asks for it (the sold rows come with it)', async () => {
        const onRequestContribution = vi.fn();
        await mountPanel({contribution: null, onRequestContribution});
        await waitFor(() => expect(onRequestContribution).toHaveBeenCalled());
    });

    it('a sold position can be ticked and its line asked, like an open one', async () => {
        const onRequestPositionsSeries = vi.fn();
        await mountPanel({contribution: CONTRIBUTION(), onRequestPositionsSeries});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="55-1"]')).not.toBeNull());
        await fireEvent.click(checkbox('55-1'));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenCalledWith([keyOf(55, 1)]));
    });
});

// =============================================================================
// T1 · a position that moved to another broker is not a position that was sold
// =============================================================================

describe('PositionsPanel — closed by a transfer (T1)', () => {
    /** Asset 55 closed at broker 1 by `closedBy`; the contribution otherwise as the FB-13 fixture. */
    const withClosure = (closedBy: 'SELL' | 'TRANSFER' | 'ADJUSTMENT', closedTo: number | null) => {
        const positions = [contributionPosition(11, 1, false), contributionPosition(22, 1, false), contributionPosition(33, 2, false), {...contributionPosition(55, 1, true), closed_by: closedBy, closed_to_broker_id: closedTo}];
        return {positions, unallocated: [], other_effects: [], gross_gains: '10', gross_losses: '0'} as never;
    };
    const rowIds = () => [...document.querySelectorAll<HTMLElement>('tbody tr[data-row-id]')].map((row) => row.dataset.rowId);

    it('moved to a broker in the report that holds it: no sold-out row at the origin, the destination row is a full one', async () => {
        await mountPanel({summary: summaryOf(holding(11, 1), holding(22, 1), holding(33, 2), holding(55, 2)), contribution: withClosure('TRANSFER', 2)});
        await waitFor(() => expect(rowIds()).toContain('55-2'));
        expect(rowIds()).not.toContain('55-1');
        expect(document.querySelector('tbody tr[data-row-id="55-2"]')?.className ?? '').not.toContain('italic');
    });

    it('moved to a broker the report does not hold it in: still a closed row, in italics', async () => {
        await mountPanel({contribution: withClosure('TRANSFER', 2)});
        await waitFor(() => expect(rowIds()).toContain('55-1'));
        expect(document.querySelector('tbody tr[data-row-id="55-1"]')?.className).toContain('italic');
    });

    it('sold while another broker holds the same asset: the sale stays a closed row, in italics', async () => {
        await mountPanel({summary: summaryOf(holding(11, 1), holding(22, 1), holding(33, 2), holding(55, 2)), contribution: withClosure('SELL', null)});
        await waitFor(() => expect(rowIds()).toContain('55-1'));
        expect(document.querySelector('tbody tr[data-row-id="55-1"]')?.className).toContain('italic');
    });

    it('an adjustment to zero stays a closed row, in italics', async () => {
        await mountPanel({contribution: withClosure('ADJUSTMENT', null)});
        await waitFor(() => expect(rowIds()).toContain('55-1'));
        expect(document.querySelector('tbody tr[data-row-id="55-1"]')?.className).toContain('italic');
    });
});

// =============================================================================
// FB-15 · the Rolling view: the percent the asset's price moved over a rolling window
// =============================================================================

describe('PositionsPanel — the Rolling view (FB-15)', () => {
    /** The rolling return of an asset: one view of the signal, two points. */
    const rollingView = (...values: number[]) => ({
        state: 'ready' as const,
        points: values.map((value, i) => ({date: `2026-01-0${i + 2}`, value})),
        contextByDate: new Map(),
        problem: null,
    });
    const rollingState = (entries: Array<[number, ReturnType<typeof rollingView>]>, extra: {loading?: boolean; failed?: boolean} = {}) => ({views: new Map(entries), loading: extra.loading ?? false, failed: extra.failed ?? false});

    async function mountOnRolling(overrides: PanelProps = {}) {
        storage.set(CHART_VIEW_KEY(), 'rolling');
        return mountPanel(overrides);
    }

    it('a stored Rolling view is restored at mount, and it draws no portfolio line', async () => {
        await mountOnRolling();
        expect(screen.getByTestId('positions-chart-view-rolling')).toHaveAttribute('aria-pressed', 'true');
        expect(chartRoot()).toHaveAttribute('data-view', 'rolling');
        expect(screen.queryByTestId('positions-chart-legend-portfolio')).toBeNull();
    });

    it('asks nothing while no row is ticked', async () => {
        const onRequestPositionsRolling = vi.fn();
        await mountOnRolling({onRequestPositionsRolling});
        expect(onRequestPositionsRolling).not.toHaveBeenCalled();
    });

    describe('the window of the view (F-2)', () => {
        const windowControls = () => screen.queryByTestId('positions-calendar-window-controls');
        const preset = (key: string) => screen.getByTestId(`positions-calendar-window-${key}`);

        it('the controls are there in the Rolling view only, with the automatic preset picked at the start', async () => {
            await mountOnRolling({rollingAutoPreset: '3m'});
            expect(windowControls()).not.toBeNull();
            expect(preset('3m')).toHaveAttribute('aria-pressed', 'true');
            for (const other of ['1w', '1m', '1y']) expect(preset(other)).toHaveAttribute('aria-pressed', 'false');

            await fireEvent.click(screen.getByTestId('positions-chart-view-percentage'));
            expect(windowControls()).toBeNull();
        });

        it('another view has no controls from the start', async () => {
            await mountPanel();
            expect(windowControls()).toBeNull();
            await fireEvent.click(screen.getByTestId('positions-chart-view-rolling'));
            expect(windowControls()).not.toBeNull();
        });

        it('picking a preset tells the page the window, and the component stays controlled', async () => {
            const onRollingSelectionChange = vi.fn();
            await mountOnRolling({rollingAutoPreset: '3m', onRollingSelectionChange});
            await fireEvent.click(preset('1y'));
            expect(onRollingSelectionChange).toHaveBeenCalledTimes(1);
            expect(onRollingSelectionChange).toHaveBeenCalledWith(expect.objectContaining({kind: 'preset', preset: '1y'}));
            expect(preset('3m'), 'the page has not answered: the pick shown is still its own').toHaveAttribute('aria-pressed', 'true');
        });

        it('shows the window the page holds, over the automatic one', async () => {
            await mountOnRolling({rollingAutoPreset: '3m', rollingSelection: {kind: 'preset', preset: '1w', customAmount: 3, customUnit: 'years'}});
            expect(preset('1w')).toHaveAttribute('aria-pressed', 'true');
            expect(preset('3m')).toHaveAttribute('aria-pressed', 'false');
        });

        it('a custom window is shown as the custom one, with no preset picked', async () => {
            await mountOnRolling({rollingAutoPreset: '3m', rollingSelection: {kind: 'custom', preset: '3m', customAmount: 2, customUnit: 'months'}});
            expect(screen.getByTestId('positions-calendar-window-custom')).toBeInTheDocument();
            for (const key of ['1w', '1m', '3m', '1y']) expect(preset(key)).toHaveAttribute('aria-pressed', 'false');
        });
    });

    it('ticking positions asks the rolling return of their assets, once each', async () => {
        const onRequestPositionsRolling = vi.fn();
        await mountOnRolling({onRequestPositionsRolling});

        await fireEvent.click(checkbox('22-1'));
        await fireEvent.click(checkbox('11-1'));

        await waitFor(() => expect(onRequestPositionsRolling).toHaveBeenLastCalledWith([22, 11]));
    });

    it('choosing Rolling with positions already ticked asks for them at once', async () => {
        const onRequestPositionsRolling = vi.fn();
        await mountPanel({onRequestPositionsRolling});
        await fireEvent.click(checkbox('22-1'));
        expect(onRequestPositionsRolling, 'the other views ask nothing of the kind').not.toHaveBeenCalled();

        await fireEvent.click(screen.getByTestId('positions-chart-view-rolling'));

        await waitFor(() => expect(onRequestPositionsRolling).toHaveBeenCalledWith([22]));
        expect(storage.get(CHART_VIEW_KEY())).toBe('rolling');
    });

    it('draws one line per ticked position from the views of its asset, with the percentage points as they are', async () => {
        await mountOnRolling({positionsRolling: rollingState([[22, rollingView(1.5, -2)]])});
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(screen.getByTestId('positions-chart-legend-22-1')).toBeInTheDocument());
        await waitFor(() => expect(valuesOfSeries('22-1')).toEqual([1.5, -2]));
        expect(screen.getByTestId('positions-chart-legend-22-1')).toHaveTextContent('Asset 22');
    });

    it('two brokers holding the same asset share its line values', async () => {
        const summary = summaryOf(holding(22, 1), holding(22, 2));
        await mountOnRolling({summary, positionsRolling: rollingState([[22, rollingView(3, 4)]])});
        await fireEvent.click(checkbox('22-1'));
        await fireEvent.click(checkbox('22-2'));
        await waitFor(() => expect(valuesOfSeries('22-2')).toEqual([3, 4]));
        expect(valuesOfSeries('22-1')).toEqual([3, 4]);
    });

    it('says it is loading, or that it failed, only while a row is ticked', async () => {
        const view = await mountOnRolling({positionsRolling: rollingState([], {loading: true})});
        expect(chartRoot()).not.toHaveAttribute('data-state', 'loading');
        await fireEvent.click(checkbox('22-1'));
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-state', 'loading'));
        view.unmount();
    });
});

// =============================================================================
// B8 · one colour per asset, the pie's, whatever is ticked and in whatever order
// =============================================================================

describe('PositionsPanel — a line wears its asset’s colour (B8)', () => {
    /** The weights of the pie: 22 is the heaviest, then 11, then 33 (the table's own order is 33, 22, 11 by value). */
    const WEIGHTS = [
        {name: 'Asset 22', value: 50, amount: '3000', id: 22},
        {name: 'Asset 11', value: 30, amount: '2000', id: 11},
        {name: 'Asset 33', value: 20, amount: '1000', id: 33},
    ];
    const summaryWithPie = (...rows: Array<ReturnType<typeof holding>>) => ({...(summaryOf(...rows) as Record<string, unknown>), allocation_by_asset: WEIGHTS}) as never;
    const answer = () =>
        response(
            seriesFor(11, 1, [
                ['0', '0'],
                ['10', '0.1'],
            ]),
            seriesFor(22, 1, [
                ['0', '0'],
                ['20', '0.2'],
            ]),
            seriesFor(33, 2, [
                ['0', '0'],
                ['30', '0.3'],
            ]),
        );
    /** The lines of the return chart: the allocation pie beside it is a chart of its own, and may have drawn last. */
    function returnChartSeries(): Json[] {
        for (const chart of [...chartInstances].reverse()) {
            for (const call of [...chart.setOptionCalls].reverse()) {
                const series = call.option.series;
                if (Array.isArray(series) && series.some((entry) => typeof (entry as Json).id === 'string' && LINE_IDS.includes((entry as Json).id as string))) return series as Json[];
            }
        }
        return [];
    }
    const drawnLineIds = () => returnChartSeries().map((entry) => entry.id as string);
    const colourOfLine = (id: string): unknown => (returnChartSeries().find((entry) => entry.id === id)?.lineStyle as Json | undefined)?.color;
    const expectedFor = (rank: number) => growthBrokerColor(rank, isDarkTheme());

    async function tickInOrder(order: string[]) {
        const view = await mountPanel({summary: summaryWithPie(holding(11, 1), holding(22, 1), holding(33, 2)), onRequestPositionsSeries: vi.fn()});
        for (const key of order) await fireEvent.click(checkbox(key));
        await view.rerender(panelProps({summary: summaryWithPie(holding(11, 1), holding(22, 1), holding(33, 2)), onRequestPositionsSeries: vi.fn(), positionsSeries: answer()}));
        await waitFor(() => expect(drawnLineIds()).toEqual(expect.arrayContaining(order)));
    }

    it('the colour is the asset’s rank by weight in the pie, not the order the rows were ticked', async () => {
        await tickInOrder(['33-2', '11-1', '22-1']);
        expect(colourOfLine('22-1')).toBe(expectedFor(0));
        expect(colourOfLine('11-1')).toBe(expectedFor(1));
        expect(colourOfLine('33-2')).toBe(expectedFor(2));
    });

    it('another order of ticks gives the same colours', async () => {
        await tickInOrder(['22-1', '33-2', '11-1']);
        expect(colourOfLine('22-1')).toBe(expectedFor(0));
        expect(colourOfLine('11-1')).toBe(expectedFor(1));
        expect(colourOfLine('33-2')).toBe(expectedFor(2));
    });

    it('a single ticked row keeps the colour it has among all', async () => {
        await tickInOrder(['33-2']);
        expect(colourOfLine('33-2')).toBe(expectedFor(2));
    });
});

describe('PositionsPanel — «Globale / Broker» (project 74)', () => {
    const GROUPED = () =>
        ({
            net_worth: {code: 'EUR', amount: '60000'},
            holdings: [
                {...holding(11, null), broker_ids: [1, 2], quantity: '20'},
                {...holding(33, null), broker_ids: [2]},
            ],
            holding_groups: [],
        }) as never;

    it('the switch is not drawn with one broker (or on a broker’s page): the page says it is not available', async () => {
        await mountPanel();
        expect(screen.queryByTestId('positions-grouping-toggle')).toBeNull();
    });

    it('with two brokers or more it is drawn, Broker pressed by default, and a click reports the choice', async () => {
        const onGroupingChange = vi.fn();
        await mountPanel({groupingAvailable: true, onGroupingChange});
        expect(screen.getByTestId('positions-grouping-broker').getAttribute('aria-pressed')).toBe('true');
        await fireEvent.click(screen.getByTestId('positions-grouping-asset'));
        expect(onGroupingChange).toHaveBeenCalledExactlyOnceWith('asset');
    });

    it('in Globale the rows are the grouped question’s: one row per asset, keyed with no broker', async () => {
        await mountPanel({groupingAvailable: true, grouping: 'asset', groupedSummary: GROUPED(), contribution: CONTRIBUTION()});
        expect(screen.getByTestId(`dt-row-checkbox-${makePositionKey(11, null)}`)).toBeTruthy();
        expect(screen.queryByTestId(`dt-row-checkbox-${makePositionKey(11, 1)}`)).toBeNull();
        // every Globale row is keyed by its asset alone, one broker or several: the Period's rows and the series agree
        expect(screen.getByTestId(`dt-row-checkbox-${makePositionKey(33, null)}`)).toBeTruthy();
        expect(screen.queryByTestId(`dt-row-checkbox-${makePositionKey(33, 2)}`)).toBeNull();
    });

    it('in Globale before the grouped rows land the panel says it is busy, and asks the contribution', async () => {
        const onRequestContribution = vi.fn();
        render(PositionsPanel, {props: panelProps({groupingAvailable: true, grouping: 'asset', groupedSummary: null, onRequestContribution})});
        await waitFor(() => expect(screen.getByTestId('positions-panel').getAttribute('data-busy')).toBe('true'));
        expect(onRequestContribution).toHaveBeenCalled();
    });

    it('a ticked row follows the switch: Broker → Globale asks the asset summed over its brokers', async () => {
        const onRequestPositionsSeries = vi.fn();
        const view = await mountPanel({groupingAvailable: true, onRequestPositionsSeries, contribution: CONTRIBUTION()});
        await fireEvent.click(checkbox(makePositionKey(11, 1)));
        expect(onRequestPositionsSeries).toHaveBeenLastCalledWith([keyOf(11, 1)]);
        await view.rerender(panelProps({groupingAvailable: true, onRequestPositionsSeries, contribution: CONTRIBUTION(), grouping: 'asset', groupedSummary: GROUPED()}));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenLastCalledWith([keyOf(11, null)]));
    });

    it('a ticked asset held at one broker stays ticked across the switch: its Globale row has the key the chart asks', async () => {
        const onRequestPositionsSeries = vi.fn();
        const view = await mountPanel({groupingAvailable: true, onRequestPositionsSeries, contribution: CONTRIBUTION()});
        await fireEvent.click(checkbox(makePositionKey(33, 2)));
        await view.rerender(panelProps({groupingAvailable: true, onRequestPositionsSeries, contribution: CONTRIBUTION(), grouping: 'asset', groupedSummary: GROUPED()}));
        await waitFor(() => expect(onRequestPositionsSeries).toHaveBeenLastCalledWith([keyOf(33, null)]));
        await waitFor(() => expect(checkbox(makePositionKey(33, null)).getAttribute('data-state')).toBe('checked'));
    });

    it('«see all» is a badge link to the assets, whatever the grouping', async () => {
        await mountPanel({assetsHref: '/assets?brokers=1'});
        expect(screen.getByTestId('positions-see-all').getAttribute('href')).toBe('/assets?brokers=1');
    });
});

describe('PositionsPanel — the allocation card leads to the Allocation tab (86, C1)', () => {
    it('draws the «Analyze» badge on its allocation card, which calls the view back once', async () => {
        const onAnalyzeAllocation = vi.fn();
        await mountPanel({onAnalyzeAllocation} as PanelProps);
        const badge = await screen.findByTestId('allocation-analyze');
        await fireEvent.click(badge);
        expect(onAnalyzeAllocation).toHaveBeenCalledTimes(1);
    });

    it('draws none when nobody asks for it', async () => {
        await mountPanel();
        expect(screen.queryByTestId('allocation-analyze')).toBeNull();
    });
});

// =============================================================================
// Pointing at a row of the performance table lights its line
// =============================================================================

describe('PositionsPanel — the performance table points at its chart', () => {
    const litLine = () => chartRoot().querySelector('[data-pointed-line]')?.getAttribute('data-pointed-line') ?? null;
    const row = (brokerId: number, assetId: number) => document.querySelector<HTMLElement>(`tbody tr[data-row-id="pos-${brokerId}-${assetId}"]`)!;
    const over = (brokerId: number, assetId: number) => fireEvent.pointerOver(row(brokerId, assetId).querySelector('td')!, {pointerType: 'mouse'});

    it('a ticked row under the mouse lights its line; a row the chart does not show lights none', async () => {
        const overrides = {contribution: CONTRIBUTION(), onRequestPositionsSeries: vi.fn()};
        const view = render(PositionsPanel, {props: panelProps(overrides)});
        await fireEvent.click(screen.getByTestId('positions-toggle-performance'));
        await waitFor(() => expect(row(1, 22)).not.toBeNull());
        await fireEvent.click(checkbox('pos-1-22'));
        await view.rerender(
            panelProps({
                ...overrides,
                positionsSeries: response(
                    seriesFor(22, 1, [
                        ['0', '0'],
                        ['90', '0.1'],
                        ['-45', '-0.05'],
                    ]),
                ),
            }),
        );
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '2'));

        await over(1, 22);
        await waitFor(() => expect(litLine()).toBe('22-1'));

        await over(1, 11);
        await waitFor(() => expect(litLine()).toBeNull());

        await over(1, 22);
        await waitFor(() => expect(litLine()).toBe('22-1'));
        await fireEvent.pointerLeave(screen.getByTestId('contribution-table'), {pointerType: 'mouse'});
        await waitFor(() => expect(litLine()).toBeNull());

        // The table goes while a row is lit (another view): the Holdings chart starts with nothing lit.
        await over(1, 22);
        await waitFor(() => expect(litLine()).toBe('22-1'));
        await fireEvent.click(screen.getByTestId('positions-toggle-holdings'));
        await waitFor(() => expect(screen.getByTestId('exposure-table')).toBeInTheDocument());
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-state', 'ready'));
        expect(litLine()).toBeNull();
    });

    it('the Holdings table does the same: its ticked row lights its line', async () => {
        const overrides = {onRequestPositionsSeries: vi.fn()};
        const view = await mountPanel(overrides);
        await fireEvent.click(checkbox('22-1'));
        await view.rerender(
            panelProps({
                ...overrides,
                positionsSeries: response(
                    seriesFor(22, 1, [
                        ['0', '0'],
                        ['90', '0.1'],
                        ['-45', '-0.05'],
                    ]),
                ),
            }),
        );
        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-line-count', '2'));

        const cell = (key: string) => document.querySelector<HTMLElement>(`tbody tr[data-row-id="${key}"] td`)!;
        await fireEvent.pointerOver(cell('22-1'), {pointerType: 'mouse'});
        await waitFor(() => expect(litLine()).toBe('22-1'));
        await fireEvent.pointerOver(cell('11-1'), {pointerType: 'mouse'});
        await waitFor(() => expect(litLine()).toBeNull());
    });
});

// =============================================================================
// The two view choices on disk: literal keys and raw strings
// =============================================================================

describe('PositionsPanel — the view choices on disk', () => {
    const SEMANTIC = 'lf_7_dashboard-positions-semantic';
    const VISUAL = 'lf_7_dashboard-positions-visual';

    /** currentUser is 7; the client session says 99, so a key built from the wrong one shows. */
    function signIn(): void {
        transitionClientSession(99);
        session.currentUser?.set({id: 7});
    }

    const pressed = (testId: string) => waitFor(() => expect(screen.getByTestId(testId)).toHaveAttribute('aria-pressed', 'true'));
    const viewKeys = () => [...storage.keys()].filter((key) => /dashboard-positions-(semantic|visual)$/.test(key)).sort();

    it('writes the defaults as raw strings under lf_anon_ when nobody is signed in', async () => {
        await mountPanel();
        await waitFor(() => expect(storage.get('lf_anon_dashboard-positions-semantic')).toBe('holdings'));
        expect(storage.get('lf_anon_dashboard-positions-visual')).toBe('table');
        expect(viewKeys()).toEqual(['lf_anon_dashboard-positions-semantic', 'lf_anon_dashboard-positions-visual']);
    });

    it('reads a stored choice under the currentUser’s id, not the client session’s', async () => {
        signIn();
        storage.set(SEMANTIC, 'performance');
        storage.set(VISUAL, 'map');
        render(PositionsPanel, {props: panelProps({contribution: CONTRIBUTION()})});

        await pressed('positions-toggle-performance');
        await pressed('positions-toggle-map');
        expect(viewKeys()).toEqual([SEMANTIC, VISUAL]);
    });

    it('writes a new choice as a raw string under the currentUser’s id', async () => {
        signIn();
        await mountPanel({contribution: CONTRIBUTION()});

        await fireEvent.click(screen.getByTestId('positions-toggle-map'));
        await waitFor(() => expect(storage.get(VISUAL)).toBe('map'));
        await fireEvent.click(screen.getByTestId('positions-toggle-performance'));
        await waitFor(() => expect(storage.get(SEMANTIC)).toBe('performance'));
        expect(viewKeys()).toEqual([SEMANTIC, VISUAL]);
    });

    it.each([
        ['contribution', 'performance'],
        ['exposure', 'holdings'],
    ])('remaps the legacy semantic value %s to %s, and stores the new word', async (legacy, current) => {
        signIn();
        storage.set(SEMANTIC, legacy);
        render(PositionsPanel, {props: panelProps({contribution: CONTRIBUTION()})});

        await pressed(`positions-toggle-${current}`);
        await waitFor(() => expect(storage.get(SEMANTIC)).toBe(current));
    });

    it('keeps the chart view under lf_<currentUser>_dashboard-positions-chart-view', async () => {
        signIn();
        storage.set('lf_7_dashboard-positions-chart-view', 'absolute');
        await mountPanel();

        await waitFor(() => expect(chartRoot()).toHaveAttribute('data-view', 'absolute'));
        await fireEvent.click(screen.getByTestId('positions-chart-view-percentage'));
        await waitFor(() => expect(storage.get('lf_7_dashboard-positions-chart-view')).toBe('percentage'));
        expect([...storage.keys()].filter((key) => key.endsWith('dashboard-positions-chart-view'))).toEqual(['lf_7_dashboard-positions-chart-view']);
    });
});

// =============================================================================
// The rounding left over by the period's identity is no row
// =============================================================================

describe('PositionsPanel — the reconciliation residual under half a cent', () => {
    const withResidual = (period_pnl: string) =>
        ({positions: [contributionPosition(11, 1, false)], unallocated: [], other_effects: [{description: 'Other / reconciliation residual', code: null, category: 'Other', period_pnl, broker_id: null, broker_name: null, broker_ids: []}], gross_gains: '10', gross_losses: '0'}) as never;

    beforeEach(() => storage.set(getUserStorageKey('dashboard-positions-semantic'), 'performance'));

    it('is not shown, and the table it was alone in is not there', async () => {
        await mountPanel({contribution: withResidual('-0.002')});
        await waitFor(() => expect(screen.getByTestId('positions-toggle-performance')).toHaveAttribute('aria-pressed', 'true'));
        expect(screen.queryByTestId('other-period-effects-table')).toBeNull();
    });

    it('is shown from half a cent up', async () => {
        await mountPanel({contribution: withResidual('-0.01')});
        expect(await screen.findByTestId('other-period-effects-row-effect-0-Other-global')).toBeInTheDocument();
    });
});
