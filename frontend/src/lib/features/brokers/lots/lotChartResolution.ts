/**
 * What the three lot charts (WAC price, comparison, custody Gantt) do the same way: the debounce that follows a zoom, the
 * user's line shape, and the time axis' responsive plan. Each chart keeps its own resolution cascade (its buckets differ);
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

/** How long after the last zoom event the chart looks again for the resolution that fits its window. */
export const LOT_RESOLUTION_SYNC_DELAY_MS = 200;

/** Room the time axis keeps at its sides for the first and last labels, in pixels (the WAC and comparison charts' grid). */
export const LOT_AXIS_LABEL_PADDING_PX = 42;

export interface ResolutionSyncTimer {
    /** (Re)start the wait: only the last call within the delay runs `sync`. */
    schedule(): void;
    /** Drop a wait that has not run yet (the chart is going away). */
    cancel(): void;
}

/** A debounce for `sync`: a burst of zoom events runs it once, `delayMs` after the last one. */
export function createResolutionSyncTimer(sync: () => void, delayMs: number = LOT_RESOLUTION_SYNC_DELAY_MS): ResolutionSyncTimer {
    let timer: ReturnType<typeof setTimeout> | null = null;
    return {
        schedule() {
            if (timer) clearTimeout(timer);
            timer = setTimeout(() => {
                timer = null;
                sync();
            }, delayMs);
        },
        cancel() {
            if (timer) clearTimeout(timer);
            timer = null;
        },
    };
}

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
