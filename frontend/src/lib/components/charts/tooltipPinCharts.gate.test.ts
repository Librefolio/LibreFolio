// @vitest-environment node
/**
 * J-5, «one test per chart»: every chart of the app keeps its details box where it is clicked.
 *
 * ## What it protects
 *
 * The pin is the host's: `createEChartHost()` attaches it to every chart it creates (echartHost.test.ts), and what it
 * does is proven once on a real ECharts (echartsTooltipPin.test.ts). So a chart has it when it is drawn through the
 * host and draws an ECharts box, and each case below says so of one chart, with what is its own: the measure mode, where
 * it never pins, or hit targets ECharts never hears. A new chart fails here until it is listed.
 *
 * ## What is not asserted
 *
 * Each chart's own gestures in a browser: that is the E2E of the chart, and a phone in the developer's hand. These
 * cases read the source, so they prove the wiring, not the behaviour.
 */
import {readFileSync, readdirSync} from 'node:fs';
import {join, relative} from 'node:path';
import {describe, expect, it} from 'vitest';

const LIB = join(process.cwd(), 'src/lib');
const source = (path: string): string => readFileSync(join(LIB, path), 'utf8');

interface Chart {
    /** The file that writes the chart's `tooltip` option; `null` for a chart with no box. */
    box: string | null;
    /** Never pinned in measure mode. */
    measure?: true;
}

const own = (path: string): [string, Chart] => [path, {box: path}];

const CHARTS = new Map<string, Chart>([
    own('components/charts/AllocationPieChart.svelte'),
    ['components/charts/CandlestickChart.svelte', {box: 'components/charts/CandlestickChart.svelte', measure: true}],
    // The world map writes a label on the drawing at hover: it has no box to keep.
    ['components/charts/GeographyMap.svelte', {box: null}],
    own('components/charts/LineChart.svelte'),
    ['components/charts/PriceChartFull.svelte', {box: 'components/charts/PriceChartFull.svelte', measure: true}],
    own('components/charts/ReturnHistogramChart.svelte'),
    own('components/charts/ScatterChart.svelte'),
    own('components/charts/SemiDonutChart.svelte'),
    ['components/charts/TimelineLanesChart.svelte', {box: 'components/charts/timelineLanesOption.ts'}],
    own('features/assets/profile/ProfileHistoryChart.svelte'),
    own('features/brokers/lots/LotComparisonChart.svelte'),
    own('features/brokers/lots/LotGanttChart.svelte'),
    own('features/brokers/lots/LotWacPriceChart.svelte'),
    own('features/coupon-calendar/CouponMonthBars.svelte'),
    ['features/dashboard/AllocationHistoryChart.svelte', {box: 'features/dashboard/allocationHistoryOption.ts'}],
    own('features/dashboard/ExposureTreemap.svelte'),
    own('features/dashboard/GrowthChart.svelte'),
    ['features/dashboard/PerformanceChart.svelte', {box: 'features/dashboard/performanceChartOption.ts'}],
    own('features/dashboard/PositionsReturnChart.svelte'),
    own('features/risk/CorrelationHeatmap.svelte'),
    own('features/risk/levels/L3BenchmarkBars.svelte'),
    own('features/tools/pac-allocator/planner/result/ExposureBars.svelte'),
    own('features/tools/pac-allocator/planner/result/ExposureMaps.svelte'),
    own('features/tools/pac-allocator/planner/result/RebalancerExposureBullets.svelte'),
]);

/** Every component that draws a chart, by the host or by itself. */
function chartComponents(dir: string = LIB): string[] {
    return readdirSync(dir, {withFileTypes: true}).flatMap((entry) => {
        const path = join(dir, entry.name);
        if (entry.isDirectory()) return entry.name === '__tests__' ? [] : chartComponents(path);
        return entry.name.endsWith('.svelte') && /createEChartHost\(|echarts\.init\(/.test(readFileSync(path, 'utf8')) ? [relative(LIB, path)] : [];
    });
}

describe('J-5 — every chart gets the pinned box', () => {
    it('lists every chart of the app', () => {
        expect(chartComponents().sort()).toEqual([...CHARTS.keys()].sort());
    });

    it.each([...CHARTS])('%s', (path, {box, measure}) => {
        const code = source(path);

        expect(code, 'drawn through the host, which attaches the pin').toMatch(/createEChartHost\(/);
        expect(code, 'never created by hand, which would leave the pin out').not.toMatch(/echarts\.init\(/);
        if (box) expect(source(box), 'draws a details box').toMatch(/\btooltip:/);
        else expect(code, 'has no details box').not.toMatch(/\btooltip:/);
        // Only the measure mode turns the pin off.
        expect(/tooltipPin: \(\) => !measureMode/.test(code)).toBe(measure === true);
        expect(/tooltipPin:/.test(code)).toBe(measure === true);
    });
});
