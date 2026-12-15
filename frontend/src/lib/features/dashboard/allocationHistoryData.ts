/**
 * What AllocationHistoryChart draws from, as plain functions: the steps of the report as rows per resolution (daily, weekly,
 * monthly), the range a zoom shows, the dataZoom of a range. No component state: the chart keeps its caches (the datasets by
 * resolution, the sorted steps) and hands the steps in.
 *
 * @module features/dashboard/allocationHistoryData
 */

import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
import {namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {aggregateLineSeries, mapDateToBucket, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {allocationCoverage, allocationRows, allocationWitnessDays, stepHasShares, type AllocationStep} from './allocationHistorySteps';
import {rankByAverageWeight} from './allocationRank';
import {bucketEndDays} from './growthStepInputs';

export interface AllocationComponent {
    name: string;
    /** The share in percent; null on a step whose slices add up to zero or less (MF-C2). */
    value: string | null;
    amount: string;
    /** The asset id, on the asset dimension; the cash slice has none. */
    id?: number | null;
}

export interface AllocationHistoryPoint {
    /** The first day the shares hold (the history is steps, D-P4). */
    date: string;
    /** The last day they hold, inclusive. */
    through: string;
    components: AllocationComponent[];
}

export interface LogicalRange {
    startDate: string;
    endDate: string;
}

export interface TemporalBucketRow {
    date: string;
    bucketStart: string;
    bucketEnd: string;
    valuesByName: Record<string, number>;
}

export interface AggregatedAllocationDataset {
    resolution: ChartResolution;
    categoryNames: string[];
    rows: TemporalBucketRow[];
    dates: string[];
    sortedNames: string[];
    avgWeights: Record<string, number>;
    rawDataByName: Record<string, number[]>;
    seriesDataByName: Record<string, ReturnType<typeof namedPoint>[]>;
    lineSeriesByName: Record<string, LineDataPoint[]>;
}

/** One drawn series: its id, its colour and the raw categories it sums — one, except a type family (D375). */
export interface SeriesStyle {
    id: string;
    color: string;
    members: string[];
}

/** The steps in date order. */
export function sortAllocationSteps(data: AllocationHistoryPoint[]): AllocationHistoryPoint[] {
    return [...data].sort((left, right) => left.date.localeCompare(right.date));
}

/** The range the whole history covers: from the first step's day to the last step's last day; none without steps. */
export function fullLogicalRange(sorted: AllocationHistoryPoint[]): LogicalRange | null {
    if (sorted.length === 0) return null;
    return {
        startDate: sorted[0].date,
        endDate: sorted[sorted.length - 1].through,
    };
}

/**
 * The resolution the chart can draw: a weekly or monthly one needs a row in every bucket, and a history with more buckets
 * than the adapter takes (a date typed in the year 1) draws the steps themselves instead.
 */
export function drawableResolution(sorted: AllocationHistoryPoint[], resolution: ChartResolution): ChartResolution {
    if (resolution === 'daily') return 'daily';
    const coverage = allocationCoverage(sorted as AllocationStep[]);
    return coverage && bucketEndDays(coverage, resolution) !== null ? resolution : 'daily';
}

/** An axis value (an ISO string, a timestamp or a Date) as its `YYYY-MM-DD` day; none for anything else. */
export function normalizeAxisDate(value: unknown): string | null {
    if (typeof value === 'string') return value.slice(0, 10);
    if (typeof value === 'number') return new Date(value).toISOString().slice(0, 10);
    if (value instanceof Date) return value.toISOString().slice(0, 10);
    return null;
}

function finalizeDataset(resolution: ChartResolution, rows: TemporalBucketRow[], categoryNames: string[]): AggregatedAllocationDataset {
    const rawDataByName: Record<string, number[]> = {};
    const lineSeriesByName: Record<string, LineDataPoint[]> = {};

    for (const name of categoryNames) {
        rawDataByName[name] = rows.map((row) => row.valuesByName[name] ?? 0);
        lineSeriesByName[name] = rows.map((row) => ({date: row.date, value: row.valuesByName[name] ?? 0}));
    }

    const {avgWeights, sortedNames} = rankByAverageWeight(
        categoryNames,
        rows.map((row) => row.valuesByName),
    );
    const seriesDataByName: Record<string, ReturnType<typeof namedPoint>[]> = {};

    for (const name of sortedNames) {
        seriesDataByName[name] = rows.map((row) => namedPoint(row.date, row.valuesByName[name] ?? 0));
    }

    return {
        resolution,
        categoryNames,
        rows,
        dates: rows.map((row) => row.date),
        sortedNames,
        avgWeights,
        rawDataByName,
        seriesDataByName,
        lineSeriesByName,
    };
}

export function buildDailyDataset(steps: AllocationHistoryPoint[]): AggregatedAllocationDataset {
    // A step without percentages draws nothing and names no category (MF-C2).
    const categoryNames = [...new Set(steps.filter(stepHasShares).flatMap((point) => point.components.map((component) => component.name)))];
    // One row per step (and the last day of the range), read from the step that holds it: the cost is the steps, not the days.
    return finalizeDataset('daily', allocationRows(steps as AllocationStep[], categoryNames, allocationWitnessDays(steps as AllocationStep[], [])), categoryNames);
}

export function buildAggregatedDataset(sorted: AllocationHistoryPoint[], dailyDataset: AggregatedAllocationDataset, resolution: Exclude<ChartResolution, 'daily'>): AggregatedAllocationDataset {
    const rowsByDate = new Map<string, TemporalBucketRow>();
    // A bucket with no step starting in it still has its value: the rows get a date at the end of every bucket.
    const steps = sorted as AllocationStep[];
    const coverage = allocationCoverage(steps);
    const bucketEnds = coverage ? bucketEndDays(coverage, resolution) : null;
    const source = bucketEnds ? finalizeDataset('daily', allocationRows(steps, dailyDataset.categoryNames, allocationWitnessDays(steps, bucketEnds)), dailyDataset.categoryNames) : dailyDataset;

    for (const name of dailyDataset.categoryNames) {
        const aggregatedPoints = aggregateLineSeries(source.lineSeriesByName[name] ?? [], resolution);

        for (const point of aggregatedPoints) {
            const meta = point as LineDataPoint & {bucketStart?: string; bucketEnd?: string};
            const bucketStart = meta.bucketStart ?? point.date;
            const bucketEnd = meta.bucketEnd ?? point.date;
            const existing = rowsByDate.get(point.date);

            if (existing) {
                existing.valuesByName[name] = point.value ?? 0;
                if (bucketStart < existing.bucketStart) existing.bucketStart = bucketStart;
                if (bucketEnd > existing.bucketEnd) existing.bucketEnd = bucketEnd;
            } else {
                rowsByDate.set(point.date, {
                    date: point.date,
                    bucketStart,
                    bucketEnd,
                    valuesByName: {[name]: point.value ?? 0},
                });
            }
        }
    }

    const rows = [...rowsByDate.values()]
        .sort((left, right) => left.date.localeCompare(right.date))
        .map((row) => {
            const valuesByName: Record<string, number> = {};
            for (const name of dailyDataset.categoryNames) {
                valuesByName[name] = row.valuesByName[name] ?? 0;
            }
            return {...row, valuesByName};
        });

    return finalizeDataset(resolution, rows, dailyDataset.categoryNames);
}

export function bucketCountsForRange(dailyDataset: AggregatedAllocationDataset, range: LogicalRange | null): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
    const visibleRows = range ? dailyDataset.rows.filter((row) => row.date >= range.startDate && row.date <= range.endDate) : dailyDataset.rows;

    const weeklyBuckets = new Set<string>();
    const monthlyBuckets = new Set<string>();

    for (const row of visibleRows) {
        const weekly = mapDateToBucket(row.date, 'weekly');
        weeklyBuckets.add(`${weekly.bucketStart}|${weekly.bucketEnd}`);

        const monthly = mapDateToBucket(row.date, 'monthly');
        monthlyBuckets.add(`${monthly.bucketStart}|${monthly.bucketEnd}`);
    }

    return {
        dailyCount: visibleRows.length,
        weeklyCount: weeklyBuckets.size,
        monthlyCount: monthlyBuckets.size,
    };
}

function rowsIntersectingRange(rows: TemporalBucketRow[], range: LogicalRange | null): TemporalBucketRow[] {
    if (!range) return rows;
    return rows.filter((row) => row.bucketEnd >= range.startDate && row.bucketStart <= range.endDate);
}

function findRowIndexAtOrAfter(rows: TemporalBucketRow[], date: string): number {
    const index = rows.findIndex((row) => row.date >= date);
    return index === -1 ? Math.max(rows.length - 1, 0) : index;
}

function findRowIndexAtOrBefore(rows: TemporalBucketRow[], date: string): number {
    for (let index = rows.length - 1; index >= 0; index--) {
        if (rows[index].date <= date) return index;
    }
    return 0;
}

function rangeFromPercentages(rows: TemporalBucketRow[], start: number, end: number): LogicalRange | null {
    if (rows.length === 0) return null;
    const lastIndex = rows.length - 1;
    const clampedStart = Math.min(Math.max(start, 0), 100);
    const clampedEnd = Math.min(Math.max(end, 0), 100);
    const startIndex = Math.min(Math.floor((clampedStart / 100) * lastIndex), lastIndex);
    const endIndex = Math.min(Math.ceil((clampedEnd / 100) * lastIndex), lastIndex);
    const firstRow = rows[Math.min(startIndex, endIndex)];
    const lastRow = rows[Math.max(startIndex, endIndex)];

    return {
        startDate: firstRow.bucketStart,
        endDate: lastRow.bucketEnd,
    };
}

/**
 * The range a chart's dataZoom shows, as the rows' buckets. A window held as percentages is read off the rows by position; one
 * held as values (the day to day of a resolution switch) off the rows by date. `fallback` answers when the values are not days.
 */
export function visibleRangeFromDataZoom(rows: TemporalBucketRow[], dataZoom: {start?: unknown; end?: unknown; startValue?: unknown; endValue?: unknown} | undefined, fallback: LogicalRange | null): LogicalRange | null {
    const rawStart = dataZoom?.startValue;
    const rawEnd = dataZoom?.endValue;

    if (rawStart == null || rawEnd == null) {
        const start = typeof dataZoom?.start === 'number' ? dataZoom.start : 0;
        const end = typeof dataZoom?.end === 'number' ? dataZoom.end : 100;
        return rangeFromPercentages(rows, start, end);
    }

    const startDate = normalizeAxisDate(rawStart);
    const endDate = normalizeAxisDate(rawEnd);
    if (!startDate || !endDate) return fallback;

    const firstIndex = findRowIndexAtOrAfter(rows, startDate);
    const lastIndex = findRowIndexAtOrBefore(rows, endDate);
    const firstRow = rows[Math.min(firstIndex, lastIndex)];
    const lastRow = rows[Math.max(firstIndex, lastIndex)];

    return {
        startDate: firstRow.bucketStart,
        endDate: lastRow.bucketEnd,
    };
}

export function buildDataZoomOption(dataset: AggregatedAllocationDataset, range: LogicalRange | null): Record<string, unknown>[] {
    const baseDataZoom = {type: 'inside', ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG};
    const visibleRows = rowsIntersectingRange(dataset.rows, range);
    if (visibleRows.length === 0) return [{...baseDataZoom, start: 0, end: 100}];
    return [
        {
            ...baseDataZoom,
            startValue: visibleRows[0].date,
            endValue: visibleRows[visibleRows.length - 1].date,
        },
    ];
}
