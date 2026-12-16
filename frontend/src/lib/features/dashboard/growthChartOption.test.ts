// @vitest-environment jsdom
/**
 * The Growth chart's full option (`growthChartOption.ts`): the layout, the legend, the zoom, both axes and the tooltip's wiring.
 * What the chart draws and says under each mode, locale and privacy is pinned through the component in `GrowthChart.test.ts` and its
 * siblings; these cases pin what the builder is handed and what it hands on.
 */
import {describe, expect, it, vi} from 'vitest';
import type * as echarts from 'echarts';
import {buildGrowthFullOption, type GrowthOptionView} from './growthChartOption';
import {PNL_REFERENCE_SERIES_NAME} from './growthChartSeries';

const plan = (formatter?: unknown) => ({axisLabel: {rotate: 0, width: null, lineHeight: null, interval: 0, formatter}, splitLine: {interval: 0}});

function view(over: Partial<GrowthOptionView> = {}): GrowthOptionView {
    return {
        isDark: false,
        scope: undefined,
        viewMode: 'eur',
        pnlSubmode: 'line',
        dates: ['2026-01-01', '2026-01-02'],
        series: [{type: 'line', name: 'NAV', data: []}],
        zoomWindow: {start: 10, end: 90},
        xAxisPolicy: null,
        gridRight: '4%',
        ladderAxis: null,
        tooltip: () => ({}) as ReturnType<GrowthOptionView['tooltip']>,
        ...over,
    };
}

const axis = (option: echarts.EChartsOption, which: 'xAxis' | 'yAxis') => option[which] as Record<string, any>;

describe('buildGrowthFullOption', () => {
    it('lays the grid out on the inset it is given', () => {
        expect((buildGrowthFullOption(view({gridRight: 52})).grid as {right: number}).right).toBe(52);
        expect((buildGrowthFullOption(view({gridRight: '4%'})).grid as {right: string}).right).toBe('4%');
    });

    it('sets the zoom window it is given on an inside zoom', () => {
        const [zoom] = buildGrowthFullOption(view()).dataZoom as Array<Record<string, unknown>>;
        expect(zoom).toMatchObject({type: 'inside', start: 10, end: 90});
    });

    it('draws a time axis off the ladder and a category axis of the entry dates on it', () => {
        expect(axis(buildGrowthFullOption(view()), 'xAxis').type).toBe('time');
        const ladder = buildGrowthFullOption(view({ladderAxis: plan() as unknown as GrowthOptionView['ladderAxis']}));
        expect(axis(ladder, 'xAxis')).toMatchObject({type: 'category', data: ['2026-01-01', '2026-01-02'], boundaryGap: true});
    });

    it('leaves the reference slot out of the legend and lists a shared name once', () => {
        const series = [
            {type: 'line', name: 'Total P&L'},
            {type: 'line', name: 'Total P&L'},
            {type: 'line', name: PNL_REFERENCE_SERIES_NAME},
            {type: 'line', name: 'NAV'},
        ] as echarts.SeriesOption[];
        const legend = buildGrowthFullOption(view({series})).legend as {data: string[]};
        expect(legend.data).toEqual(['Total P&L', 'NAV']);
    });

    it('asks the view for the tooltip at hover time, not when the option is built', () => {
        const tooltip = vi.fn(() => ({}) as ReturnType<GrowthOptionView['tooltip']>);
        const option = buildGrowthFullOption(view({tooltip}));
        expect(tooltip).not.toHaveBeenCalled();
        const formatter = (option.tooltip as {formatter: (params: unknown) => string}).formatter;
        // An empty hover reads the view and writes nothing: the call must go through.
        formatter([]);
        expect(tooltip).toHaveBeenCalledTimes(1);
    });

    it('hides the lower edge label of the value axis, except for Income, whose bars stand on zero', () => {
        const label = (option: echarts.EChartsOption) => axis(option, 'yAxis').axisLabel.formatter as (value: number, index: number) => string;
        expect(label(buildGrowthFullOption(view()))(1_500, 0)).toBe('');
        expect(label(buildGrowthFullOption(view()))(1_500, 1)).not.toBe('');
        expect(label(buildGrowthFullOption(view({viewMode: 'pnl', pnlSubmode: 'income'})))(0, 0)).toBe('0');
    });

    it('writes the value ticks compact and the % ticks as a percent', () => {
        const eurTick = axis(buildGrowthFullOption(view()), 'yAxis').axisLabel.formatter as (value: number, index: number) => string;
        expect(eurTick(2_500_000, 1)).toBe('2.5M');
        expect(eurTick(-1_500, 1)).toBe('-1.5K');
        const pctTick = axis(buildGrowthFullOption(view({viewMode: 'pct'})), 'yAxis').axisLabel.formatter as (value: number, index: number) => string;
        expect(pctTick(0.05, 1)).toContain('%');
    });
});
