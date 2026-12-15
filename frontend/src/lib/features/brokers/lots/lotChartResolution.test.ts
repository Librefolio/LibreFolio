// @vitest-environment jsdom
/**
 * lotChartResolution: what the three lot charts share: the user's line shape and the time axis' plan.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type * as echarts from 'echarts';
import {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {chooseLineShape} from '$test/lineShape';
import {applyLotLineShape, buildLotTimeAxisPolicy, LOT_AXIS_LABEL_PADDING_PX, lotDrawsSteps} from './lotChartResolution';

describe('the line shape the user chose', () => {
    const line = {type: 'line', name: 'a', data: [] as unknown[]} as echarts.SeriesOption;
    const scatter = {type: 'scatter', name: 'b', data: [] as unknown[]} as echarts.SeriesOption;
    const stepOf = (series: echarts.SeriesOption[]) => (series[0] as {step?: unknown}).step;

    it('draws steps at the daily resolution, where the points are a value held', () => {
        chooseLineShape('steps');
        expect(stepOf(applyLotLineShape([line], 'daily'))).toBe('end');
        expect(lotDrawsSteps('daily')).toBe(true);
    });

    it.each(['weekly', 'monthly', 'yearly'] as const)('draws segments at the %s resolution, a bucket is not a held value', (resolution) => {
        chooseLineShape('steps');
        expect(stepOf(applyLotLineShape([line], resolution))).toBe(false);
        expect(lotDrawsSteps(resolution)).toBe(false);
    });

    it('smooths the lines when the choice is spline, and leaves what is not a line as it is', () => {
        chooseLineShape('spline');
        const [shaped, untouched] = applyLotLineShape([line, scatter], 'daily');
        expect((shaped as {smooth?: boolean}).smooth).toBe(true);
        expect(untouched).toBe(scatter);
        expect(lotDrawsSteps('daily')).toBe(false);
    });
});

describe('buildLotTimeAxisPolicy', () => {
    const range = {min: '2026-01-02', max: '2026-06-30'};
    const DAY = Date.UTC(2026, 2, 5);

    /** What a policy decides, with its functions read at a day: two plans built apart hold different function objects. */
    function decisions(policy: ReturnType<typeof buildResponsiveXAxisPolicy>) {
        return {data: JSON.parse(JSON.stringify(policy)), label: (policy as {formatter?: (value: number) => string}).formatter?.(DAY)};
    }
    const shared = (width: number, values: string[], horizontalPadding: number) => buildResponsiveXAxisPolicy({width, values, locale: uiLocale(), axisType: 'time', horizontalPadding});

    it('is the responsive plan of the shared axis, with the lot grids’ label padding by default', () => {
        expect(decisions(buildLotTimeAxisPolicy({width: 900, range}))).toEqual(decisions(shared(900, [range.min, range.max], LOT_AXIS_LABEL_PADDING_PX)));
    });

    it('takes the padding of a chart with a grid of its own', () => {
        // Same width, so a plan that ignored the padding would differ where it changes the labels that fit.
        for (const width of [180, 260, 400]) {
            expect(decisions(buildLotTimeAxisPolicy({width, range, horizontalPadding: 74}))).toEqual(decisions(shared(width, [range.min, range.max], 74)));
        }
    });

    it('plans over no values when the range is not known', () => {
        expect(decisions(buildLotTimeAxisPolicy({width: 900, range: null}))).toEqual(decisions(shared(900, [], LOT_AXIS_LABEL_PADDING_PX)));
    });
});
