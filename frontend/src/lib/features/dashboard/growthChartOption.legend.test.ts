// @vitest-environment node
/**
 * K7a L2 — the legend of the Growth chart sits below the plot and its date labels («Legenda del Portfolio Growth tagliata»,
 * developer 11/12/2026). The cut was not reproduced on the layout ECharts computes: the grid's `bottom` (30 px) is the outer
 * inset, date labels included (`containLabel`), and the legend is 25 px high at `bottom: 0`. This pins that geometry on the real
 * ECharts layout (server-side SVG, no canvas), so a taller legend or a smaller inset fails here instead of on a gallery shot.
 */
import {describe, expect, it} from 'vitest';
import * as echarts from 'echarts';
import {buildGrowthFullOption} from './growthChartOption';

const LEGEND_NAMES = ['Purchase Cost', 'Capital', 'Returns', 'Net Asset Value', 'Deposit'];
const DATES = Array.from({length: 40}, (_, index) => `2026-${String(1 + Math.floor(index / 28)).padStart(2, '0')}-${String(1 + (index % 28)).padStart(2, '0')}`);

/** Where the legend starts and where the grid's outer inset ends, both counted from the chart's top, for one label rotation. */
function measure(rotate: 0 | 45, height: number): {legendTop: number; gridOuterBottom: number; plotBottom: number} {
    const labelPlan = {axisLabel: {rotate, width: rotate ? 60 : null, lineHeight: rotate ? 14 : null, interval: 0, formatter: (value: string) => value}, splitLine: {interval: 0}};
    const option = buildGrowthFullOption({
        isDark: false,
        scope: undefined,
        viewMode: 'eur',
        pnlSubmode: 'candles',
        dates: DATES,
        series: LEGEND_NAMES.map((name, index) => ({type: 'line', name, data: DATES.map((_, day) => 100 + day + index)})) as echarts.SeriesOption[],
        zoomWindow: {start: 0, end: 100},
        xAxisPolicy: null,
        gridRight: '4%',
        ladderAxis: labelPlan as never,
        tooltip: () => ({}) as never,
    });
    const chart = echarts.init(null as never, null, {renderer: 'svg', ssr: true, width: 900, height});
    chart.setOption(option);
    // `getModel` and `getViewOfComponentModel` are ECharts internals the typings keep private: the layout is read from them.
    const internals = chart as unknown as {
        getModel(): {getComponent(name: string, index: number): unknown};
        getViewOfComponentModel(model: unknown): {group: {getLocalTransform(): number[]; getBoundingRect(): {y: number}}};
    };
    const grid = internals.getModel().getComponent('grid', 0) as {coordinateSystem: {getRect(): {y: number; height: number}}};
    const legendGroup = internals.getViewOfComponentModel(internals.getModel().getComponent('legend', 0)).group;
    const result = {legendTop: legendGroup.getLocalTransform()[5] + legendGroup.getBoundingRect().y, gridOuterBottom: height - Number.parseFloat(String((option.grid as {bottom: string | number}).bottom)), plotBottom: grid.coordinateSystem.getRect().y + grid.coordinateSystem.getRect().height};
    chart.dispose();
    return result;
}

describe('Growth chart legend and the plot above it', () => {
    it.each([
        {rotate: 0 as const, height: 260},
        {rotate: 0 as const, height: 400},
        {rotate: 45 as const, height: 300},
    ])('starts below the grid’s outer inset when the date labels are rotated by $rotate (chart $height px high)', ({rotate, height}) => {
        const {legendTop, gridOuterBottom, plotBottom} = measure(rotate, height);

        expect(legendTop, 'the legend starts at or below the end of the grid’s outer inset').toBeGreaterThanOrEqual(gridOuterBottom);
        expect(plotBottom, 'and the plot ends above it, leaving the date labels their room').toBeLessThanOrEqual(gridOuterBottom);
    });
});
