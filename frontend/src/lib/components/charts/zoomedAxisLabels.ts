/**
 * The category labels of a price chart, re-spaced on the window a zoom leaves visible (47-1). The step of the labels is
 * computed on every point unless the policy is told how many are in view, so after a zoom (or a resize that keeps one) the
 * chart patches its x axis with a policy sized on the visible count. LineChart, CandlestickChart and PriceChartFull each wrote
 * the same block; they work out their own count and guards, and call this for the rest.
 *
 * @module components/charts/zoomedAxisLabels
 */
import {uiLocale} from '$lib/stores/app/uiLocale';
import {buildResponsiveXAxisPolicy, categoryAxisLabelPatch} from './responsiveXAxis';

/** What a re-spacing reads of the chart. */
export interface ZoomedAxisLabelsInput {
    /** The drawn container's width, px. */
    width: number;
    /** The dates of the drawn categories, in order. */
    dates: readonly string[];
    /** How many of them the zoom leaves visible; undefined for the whole axis. */
    visibleCount: number | undefined;
}

/** The part of an ECharts instance a re-spacing writes through. */
export interface AxisLabelTarget {
    setOption: (option: {xAxis: {axisLabel: Record<string, unknown>}}, opts: {lazyUpdate: boolean}) => void;
}

/**
 * Patch the chart's category x axis with a label policy sized on the visible window, written lazily. Returns whether that
 * policy is compact, which the chart keeps to tell when it leaves the compact layout.
 */
export function respaceCategoryLabels(chart: AxisLabelTarget, {width, dates, visibleCount}: ZoomedAxisLabelsInput): boolean {
    const policy = buildResponsiveXAxisPolicy({width, values: [...dates], locale: uiLocale(), axisType: 'category', visibleCount});
    chart.setOption({xAxis: {axisLabel: categoryAxisLabelPatch(policy)}}, {lazyUpdate: true});
    return policy.compact;
}
