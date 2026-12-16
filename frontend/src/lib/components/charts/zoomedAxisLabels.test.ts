/**
 * `respaceCategoryLabels` (`zoomedAxisLabels.ts`): the patch of the category axis that LineChart, CandlestickChart and
 * PriceChartFull write after a zoom. What each chart does around it (when it runs, which count it passes) is pinned in
 * `chartCoreHelpers.test.ts`, and driven in `LineChart.test.ts` and `PriceChartFull.test.ts`.
 *
 * @vitest-environment node
 */
import {describe, expect, it, vi} from 'vitest';
import {buildResponsiveXAxisPolicy, categoryAxisLabelPatch} from './responsiveXAxis';
import {respaceCategoryLabels} from './zoomedAxisLabels';

const DATES = Array.from({length: 120}, (_, index) => new Date(Date.UTC(2026, 0, index + 1)).toISOString().slice(0, 10));

describe('respaceCategoryLabels', () => {
    it('patches the x axis lazily with the label patch of a category policy sized on the visible count', () => {
        const setOption = vi.fn();
        respaceCategoryLabels({setOption}, {width: 800, dates: DATES, visibleCount: 20});

        const policy = buildResponsiveXAxisPolicy({width: 800, values: DATES, locale: 'en-US', axisType: 'category', visibleCount: 20});
        expect(setOption).toHaveBeenCalledTimes(1);
        const [option, opts] = setOption.mock.calls[0];
        expect(opts).toEqual({lazyUpdate: true});
        expect(Object.keys(option)).toEqual(['xAxis']);
        expect(option.xAxis.axisLabel.interval).toBe('auto');
        expect(Object.keys(option.xAxis.axisLabel).sort()).toEqual(Object.keys(categoryAxisLabelPatch(policy)).sort());
    });

    it('returns whether the policy is compact: a narrow chart is, a wide one is not', () => {
        const target = {setOption: vi.fn()};
        expect(respaceCategoryLabels(target, {width: 200, dates: DATES, visibleCount: 60})).toBe(buildResponsiveXAxisPolicy({width: 200, values: DATES, locale: 'en-US', axisType: 'category', visibleCount: 60}).compact);
        expect(respaceCategoryLabels(target, {width: 1_600, dates: DATES, visibleCount: 4})).toBe(false);
    });

    it('sizes the policy on the window: the same width and dates read a different step when a zoom leaves fewer points', () => {
        const whole = vi.fn();
        const zoomed = vi.fn();
        respaceCategoryLabels({setOption: whole}, {width: 600, dates: DATES, visibleCount: undefined});
        respaceCategoryLabels({setOption: zoomed}, {width: 600, dates: DATES, visibleCount: 6});
        expect(JSON.stringify(zoomed.mock.calls[0][0]), 'barrier: the count reaches the policy').not.toBe(JSON.stringify(whole.mock.calls[0][0]));
    });
});
