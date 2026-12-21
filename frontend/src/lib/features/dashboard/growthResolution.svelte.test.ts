// @vitest-environment jsdom
//
// The docblock above is load-bearing: under the default `node` environment a `.svelte.ts` `$derived` returns a stale
// value (`$test/runes.svelte`). `assertEffectsRun()` in `beforeAll` fails the file loudly if the docblock is ever lost.
/**
 * growthResolution — the resolution, the zoom window and the candle-width ladder of GrowthChart (FS-E8). The contract is
 * the module's header; these cases drive it the way the chart does, with a stand-in chart that only answers the window
 * on screen (`getOption().dataZoom`) and its width:
 *
 *   - **The first drawing** of a history picks the resolution its window calls for: a long history in a narrow chart is
 *     not drawn day by day, and the aggregation handed back is the one at that resolution.
 *   - **A zoom that settles** (`followViewport`): a few days on screen call for the daily grid, so the resolution changes
 *     and the window is handed back placed on the new grid; the same window again changes nothing (null).
 *   - **The ladder** (Candles, Income) owns the bucket width: a zoom never changes the cascade's resolution, and a rung the
 *     geometry does not offer is refused.
 *   - **A new history** (`followHistory`): the same array changes nothing; a new period drops the zoom, so the next drawing
 *     starts again from the whole period.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {flushSync} from 'svelte';
import type {ECharts} from '$lib/components/charts/echarts';
import {assertEffectsRun, effectRoot, reactiveBox} from '$test/runes.svelte';
import type {PortfolioHistoryPoint} from '$lib/stores/portfolio/portfolioStore.svelte';
import {buildAggregationInputs, type StepSources} from './growthStepInputs';
import {createGrowthResolution, type GrowthResolution} from './growthResolution.svelte';

const eur = (amount: number) => ({code: 'EUR', amount: amount.toFixed(2)});

function isoDays(year: number, month0: number, day1: number, count: number): string[] {
    return Array.from({length: count}, (_day, index) => new Date(Date.UTC(year, month0, day1 + index)).toISOString().slice(0, 10));
}

function historyOver(dates: readonly string[]): PortfolioHistoryPoint[] {
    return dates.map((date, index) => ({
        date,
        through: date,
        cash_value: eur(1_000 + index),
        market_value: eur(10_000 + index * 100),
        nav_value: eur(11_000 + index * 100),
        capital_baseline: eur(10_500),
        book_asset_like: eur(9_000 + index * 50),
        cash_from_contributed_capital: eur(800),
        cash_from_generated_returns: eur(200 + index),
        total_pnl: eur(500 + index * 100),
        twrr: (index * 0.001).toFixed(6),
        roi: (index * 0.0009).toFixed(6),
    }));
}

function sourcesOf(history: PortfolioHistoryPoint[]): StepSources {
    return {range: null, history, brokerPnlHistory: [], pnlCandles: null, mwrrLine: [], incomeHistory: undefined, costHistory: undefined, depositHistory: undefined, acquisitionFunding: undefined};
}

/** Two years of days: long enough that a narrow chart cannot draw them one by one. */
const TWO_YEARS = historyOver(isoDays(2024, 0, 1, 731));
/** Another period as long, which does not overlap the first. */
const LATER_YEARS = historyOver(isoDays(2027, 0, 1, 731));
const NARROW_PX = 320;

interface Harness {
    growth: GrowthResolution;
    /** The window on screen, in percent of the axis: what the stand-in chart reports. */
    zoom: {start: number; end: number};
    view: {history: PortfolioHistoryPoint[]; ladder: boolean};
    stop: () => void;
}

function mount(history: PortfolioHistoryPoint[]): Harness {
    const zoom = {start: 0, end: 100};
    const view = reactiveBox({history, ladder: false});
    const chart = {
        getOption: () => ({dataZoom: [{start: zoom.start, end: zoom.end}]}),
        getWidth: () => NARROW_PX,
        setOption: () => undefined,
        // The laid-out grid, as ECharts reports it: the plot the ladder's offer is measured on.
        getModel: () => ({getComponent: () => ({coordinateSystem: {getRect: () => ({x: 40, y: 20, width: NARROW_PX - 60})}})}),
    } as unknown as ECharts;
    const root = effectRoot(() => {
        const stepSources = $derived(sourcesOf(view.history));
        const aggregationInputs = $derived(buildAggregationInputs(stepSources));
        return createGrowthResolution({
            aggregationInputs: () => aggregationInputs,
            stepSources: () => stepSources,
            coveredDays: () => ({start: view.history[0].date, end: view.history[view.history.length - 1].date}),
            chart: () => chart,
            ladderActive: () => view.ladder,
            incomeView: () => false,
            grammar: () => 'line',
            translate: () => (key: string) => key,
            incomeOpening: false,
        });
    });
    return {growth: root.value, zoom, view, stop: root.stop};
}

describe('growthResolution', () => {
    beforeAll(() => {
        assertEffectsRun();
    });

    it('draws a long history in a narrow chart at a coarser resolution than daily, on the whole period, and hands back that aggregation', () => {
        const {growth, stop} = mount(TWO_YEARS);
        try {
            growth.followHistory(TWO_YEARS);
            const placed = growth.drawingWindow(NARROW_PX);

            expect(placed).not.toBeNull();
            expect(growth.currentResolution).not.toBe('daily');
            expect(placed?.activeData.resolution).toBe(growth.currentResolution);
            expect(growth.activeChartData).toBe(placed?.activeData);
            expect(placed?.logicalRange).toEqual({startDate: TWO_YEARS[0].date, endDate: TWO_YEARS.at(-1)?.date});
        } finally {
            stop();
        }
    });

    it('switches to the daily grid when a zoom settles on a few days, and changes nothing when the same window settles again', () => {
        const {growth, zoom, stop} = mount(TWO_YEARS);
        try {
            growth.followHistory(TWO_YEARS);
            growth.drawingWindow(NARROW_PX);
            const coarse = growth.currentResolution;
            // Positive control: the cascade did not start on the grid the zoom is about to ask for.
            expect(coarse).not.toBe('daily');

            zoom.start = 98;
            zoom.end = 100;
            const next = growth.followViewport(NARROW_PX);

            expect(next).not.toBeNull();
            expect(next).not.toBe('redraw');
            expect(growth.currentResolution).toBe('daily');
            if (next === null || next === 'redraw') throw new Error('expected a new window');
            expect(next.activeData.resolution).toBe('daily');
            expect(growth.activeChartData).toBe(next.activeData);
            // The window is the last days, read on the coarse grid (so it ends with its last bucket), not the whole period.
            expect(next.logicalRange.endDate >= (TWO_YEARS.at(-1)?.date ?? '')).toBe(true);
            expect(next.logicalRange.startDate > (TWO_YEARS.at(-60)?.date ?? '')).toBe(true);
            expect(next.zoomWindow.end).toBe(100);
            expect(next.zoomWindow.start).toBeGreaterThan(90);

            expect(growth.followViewport(NARROW_PX)).toBeNull();
            expect(growth.currentResolution).toBe('daily');
        } finally {
            stop();
        }
    });

    it('leaves the resolution alone under the ladder, and refuses a rung the geometry does not offer', () => {
        const {growth, zoom, view, stop} = mount(TWO_YEARS);
        try {
            growth.followHistory(TWO_YEARS);
            view.ladder = true;
            flushSync();
            // Measured on the laid-out grid: a narrow plot cannot draw two years of daily candles.
            growth.syncPlotGeometry();
            flushSync();
            const placed = growth.drawingWindow(NARROW_PX);
            expect(placed?.activeData.ladder).toBeTruthy();
            const resolution = growth.currentResolution;
            const pressed = growth.candleWidth;

            zoom.start = 98;
            zoom.end = 100;
            const next = growth.followViewport(NARROW_PX);

            expect(next === null || next === 'redraw').toBe(true);
            expect(growth.currentResolution).toBe(resolution);

            const offered = growth.availableCandleWidths;
            expect(offered.length).toBeGreaterThan(0);
            expect(offered).not.toContain('1D');
            expect(growth.selectCandleWidth('1D')).toBe(false);
            expect(growth.candleWidth).toBe(pressed);
            const other = offered.find((width) => width !== pressed) ?? offered[0];
            expect(growth.selectCandleWidth(other)).toBe(true);
            expect(growth.candleWidth).toBe(other);
        } finally {
            stop();
        }
    });

    it('keeps the window for the same history array, and starts again from the whole period on a new one', () => {
        const {growth, zoom, view, stop} = mount(TWO_YEARS);
        try {
            growth.followHistory(TWO_YEARS);
            growth.drawingWindow(NARROW_PX);
            zoom.start = 98;
            zoom.end = 100;
            growth.followViewport(NARROW_PX);
            expect(growth.currentResolution).toBe('daily');

            // The same array (a redraw of the same report): nothing is reset.
            growth.followHistory(TWO_YEARS);
            expect(growth.currentResolution).toBe('daily');
            expect(growth.activeChartData).not.toBeNull();

            // Another period: the zoom is dropped with it, though the chart still reports the old percentages.
            view.history = LATER_YEARS;
            flushSync();
            growth.followHistory(LATER_YEARS);
            expect(growth.activeChartData).toBeNull();
            const placed = growth.drawingWindow(NARROW_PX);

            expect(placed?.logicalRange).toEqual({startDate: LATER_YEARS[0].date, endDate: LATER_YEARS.at(-1)?.date});
            expect(growth.currentResolution).not.toBe('daily');
        } finally {
            stop();
        }
    });
});
