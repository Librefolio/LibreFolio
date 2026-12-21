/**
 * What the three lot charts (WAC price, comparison, custody Gantt) do the same way: the user's line shape and the time axis'
 * responsive plan (the debounce that follows a zoom is `components/charts/resolutionSyncTimer`). Each chart keeps its own resolution cascade (its buckets differ);
 * these are the parts that were written three times with the same body and a different component variable.
 *
 * @module brokers/lots/lotChartResolution
 */

import type * as echarts from 'echarts';
import {applyLineShape, drawsSteps} from '$lib/components/charts/lineShape';
import {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
import type {ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';

/** Room the time axis keeps at its sides for the first and last labels, in pixels (the WAC and comparison charts' grid). */
export const LOT_AXIS_LABEL_PADDING_PX = 42;

/**
 * The user's line shape (FB-3) on the chart's lines. The steps themselves are the daily resolution; a coarser one joins its
 * buckets, so it holds no value and takes segments.
 */
export function applyLotLineShape(series: echarts.SeriesOption[], resolution: ChartResolution): echarts.SeriesOption[] {
    return applyLineShape(series, getGlobalLineShape(), {holdsValue: resolution === 'daily'});
}

/** Whether the lines are drawn as steps at this resolution: the tooltip then reads the pointed day, not the nearest point. */
export function lotDrawsSteps(resolution: ChartResolution): boolean {
    return drawsSteps(getGlobalLineShape(), resolution === 'daily');
}

export interface LotAxisRange {
    min: number | string;
    max: number | string;
}

/** The time axis' responsive plan (label density, format, grid padding) for a plot `width` px wide over `range`, none when unknown. */
export function buildLotTimeAxisPolicy({width, range, horizontalPadding = LOT_AXIS_LABEL_PADDING_PX}: {width: number; range: LotAxisRange | null; horizontalPadding?: number}): ReturnType<typeof buildResponsiveXAxisPolicy> {
    return buildResponsiveXAxisPolicy({
        width,
        values: range ? [range.min, range.max] : [],
        locale: uiLocale(),
        axisType: 'time',
        horizontalPadding,
    });
}
