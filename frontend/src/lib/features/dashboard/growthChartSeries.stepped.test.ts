/**
 * The growth chart's series when the entry is the steps themselves (D-P4, Y5-3).
 *
 * A step line holds its value from one date to the next and then jumps, so ECharts draws it with `step: 'end'`; the P&L
 * halves (positive green, negative red) must change sign AT the next date, not at the interpolated crossing a slope has;
 * and the history's MWRR, a line of a few true values, stays joined by slopes whatever the rest does.
 */
import type {LineShape} from '$lib/components/charts/lineShape';
import {describe, expect, it} from 'vitest';
import {namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import type {AggregationInputs, SeriesPoint} from './growthChartData';
import {buildGrowthFullSeries, splitBySign, type GrowthSeriesContext, type GrowthSeriesData, type PctSeriesSpec} from './growthChartSeries';

const point = (date: string, value: number | null): SeriesPoint => ({...namedPoint(date, value), bucketStart: date, bucketEnd: date, resolution: 'daily'});
const xy = (points: SeriesPoint[]) => points.map((entry) => [entry.value[0], entry.value[1]]);

describe('splitBySign on a step line', () => {
    const points = [point('2026-01-01', 430), point('2026-01-11', -50), point('2026-01-21', -50)];

    it('changes sign at the next date: the positive half drops to the axis there and the negative one starts there', () => {
        const {positive, negative} = splitBySign(points, true);
        expect(xy(positive)).toEqual([
            ['2026-01-01', 430],
            ['2026-01-11', 0],
            ['2026-01-11', null],
            ['2026-01-21', null],
        ]);
        expect(xy(negative)).toEqual([
            ['2026-01-01', null],
            ['2026-01-11', 0],
            ['2026-01-11', -50],
            ['2026-01-21', -50],
        ]);
    });

    it('keeps the interpolated crossing for a line that is not stepped', () => {
        const {positive} = splitBySign(points, false);
        const crossing = positive.find((entry) => entry.value[1] === 0)!;
        expect(String(crossing.value[0])).toMatch(/^2026-01-0[1-9]T|^2026-01-1[01]T/);
        expect(crossing.value[0]).not.toBe('2026-01-11');
    });

    it('leaves a run of one sign, a zero and a gap alone', () => {
        const flat = [point('2026-01-01', 5), point('2026-01-02', 0), point('2026-01-03', null), point('2026-01-04', 6)];
        expect(xy(splitBySign(flat, true).positive)).toEqual(xy(splitBySign(flat, false).positive));
    });
});

describe('buildGrowthFullSeries with a stepped entry', () => {
    const labels = {bookAssetLike: 'Assets', bookAssetLikeTooltip: 'Assets', cashContributed: 'Cash', cashGenerated: 'Gen', nav: 'NAV', capitalBaseline: 'Baseline', capitalBaselineTooltip: 'Baseline'};
    const pnlLabels = {total: 'P&L', dividend: 'Div', interest: 'Int', reward: 'Rew', costs: 'Costs', deposit: 'Dep', acqNewCapital: 'New', acqReinvested: 'Re', bookValue: 'Book'};
    const pct: PctSeriesSpec[] = [
        {key: 'mwrrCum', name: 'MWRR', values: [], lineStyle: 'solid', colorKey: 'nav'},
        {key: 'twrr', name: 'TWRR', values: [], lineStyle: 'dashed', colorKey: 'invested'},
    ];
    const context = (viewMode: 'eur' | 'pct' | 'pnl', stepped: boolean, lineShape: LineShape = stepped ? 'steps' : 'segments'): GrowthSeriesContext => ({viewMode, pnlSubmode: 'line', eurLabels: labels, pnlLabels, pctSeries: pct, aggregationInputs: {} as AggregationInputs, lineShape});
    const data = (count: number): GrowthSeriesData[] => Array.from({length: count}, (_, index) => ({name: `s${index}`, data: [point('2026-01-01', 1)]}));
    const stepOf = (series: unknown) => (series as {step?: unknown}).step;

    // SH-5, S21: with more sold short than owned the cost is below zero. The top of the stack stays cost plus cash,
    // so the cash has to stand on the cost and not restart from zero, as a same-sign stack would draw it.
    it('stacks the cash on a cost below zero, and keeps a same-sign stack otherwise', () => {
        const strategies = (cost: number) => {
            const stacked = data(5);
            stacked[0] = {name: 'cost', data: [point('2026-01-01', cost)]};
            return buildGrowthFullSeries(context('eur', false), false, stacked)
                .filter((series) => (series as {stack?: string}).stack === 'bookValue')
                .map((series) => (series as {stackStrategy?: string}).stackStrategy);
        };

        expect(strategies(-5)).toEqual(['all', 'all', 'all']);
        expect(strategies(5)).toEqual(['samesign', 'samesign', 'samesign']);
    });

    it('holds every Abs line and stacked area to the next date', () => {
        const series = buildGrowthFullSeries(context('eur', true), false, data(5));
        expect(series.map(stepOf)).toEqual(['end', 'end', 'end', 'end', 'end']);
    });

    it('draws no step when the entry is not the steps', () => {
        expect(buildGrowthFullSeries(context('eur', false), false, data(5)).map(stepOf)).toEqual([false, false, false, false, false]);
    });

    it('steps the P&L halves and the brokers, and the reference line too', () => {
        const series = buildGrowthFullSeries(context('pnl', true), false, data(4));
        expect(series.map(stepOf)).toEqual(['end', 'end', 'end', 'end']);
    });

    it('steps TWRR and ROI but joins the MWRR by its true points, across the days between them', () => {
        const series = buildGrowthFullSeries(context('pct', true), false, data(2));
        expect(series.map(stepOf)).toEqual([false, 'end']);
        expect(series.map((entry) => (entry as {connectNulls?: boolean}).connectNulls)).toEqual([true, false]);
    });

    it('draws a spline that cannot overshoot, on every line including the MWRR', () => {
        const series = buildGrowthFullSeries(context('pct', false, 'spline'), false, data(2));
        expect(series.map((entry) => (entry as {smooth?: boolean}).smooth)).toEqual([true, true]);
        expect(series.map((entry) => (entry as {smoothMonotone?: string}).smoothMonotone)).toEqual(['x', 'x']);
        expect(series.map(stepOf)).toEqual([false, false]);
    });

    it('joins the MWRR across a gap even when nothing is stepped', () => {
        const series = buildGrowthFullSeries(context('pct', false), false, data(2));
        expect(series.map((entry) => (entry as {connectNulls?: boolean}).connectNulls)).toEqual([true, false]);
    });
});
