/**
 * The comparison chart's data: the histories grouped by lot, and the view of them the series and the tooltips read.
 *
 * @module brokers/lots/lotComparisonData
 */

import {z} from 'zod';
import {schemas} from '$lib/api';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import type {namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import type {ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {safeDecimal, safeString} from '$lib/types';
import {ratioToPercent} from '$lib/utils/rangeChange';
import {findPointAtOrBefore, parseValueSeriesPoint, pnlWithIncome, type AggregateReturnPoint, type AggregatedValuePoint, type LotIncomeKind, type LotValueSeriesPoint} from './lotComparisonChartHelpers';
import type {LotTranslate} from './lotChartShared';
import type {LotComparisonLabels} from './lotComparisonLabels';
import type {LotIncomeEvent} from './lotIncomeMarkers';
import type {LotCostBasisKind} from './unifiedLotsTableHelpers';

export type LotSummarySchema = z.infer<typeof schemas.LotSummarySchema>;
export type LotValueHistoryPoint = z.infer<typeof schemas.LotValueHistoryPoint>;
export type LotReturnHistoryPoint = z.infer<typeof schemas.LotReturnHistoryPoint>;
export type ChartMode = 'value' | 'return';
export type LotValueSource = 'MARKET_PRICE' | 'ESTIMATED_AT_COST';
export type ReturnUnit = 'abs' | 'pct';

export interface LotModel {
    lotId: number;
    label: string;
    valueSource: LotValueSource | null;
    /** What the lot's cost is (`LotSummarySchema.cost_basis`): its return and its share of the aggregate follow it. */
    costBasis: LotCostBasisKind;
}

export interface LotReturnSeriesPoint {
    date: string;
    /** The backend's returns, already in percent (`ratioToPercent`, the decimal point moved on its text). */
    totalReturnPct: number | null;
    relativeReturnPct: number | null;
}

export type ChartSeriesPoint = ReturnType<typeof namedPoint> & {
    bucketStart?: string;
    bucketEnd?: string;
    resolution?: ChartResolution;
    sourcePointCount?: number;
};

export function groupValuePoints(valueHistory: ReadonlyArray<LotValueHistoryPoint>): Map<number, LotValueSeriesPoint[]> {
    const grouped = new Map<number, LotValueSeriesPoint[]>();
    for (const point of valueHistory) {
        const existing = grouped.get(point.lot_id);
        const datum: LotValueSeriesPoint = parseValueSeriesPoint(point);
        if (existing) existing.push(datum);
        else grouped.set(point.lot_id, [datum]);
    }
    for (const points of grouped.values()) {
        points.sort((left, right) => left.date.localeCompare(right.date));
    }
    return grouped;
}

export function groupReturnPoints(returnHistory: ReadonlyArray<LotReturnHistoryPoint>): Map<number, LotReturnSeriesPoint[]> {
    const grouped = new Map<number, LotReturnSeriesPoint[]>();
    for (const point of returnHistory) {
        const existing = grouped.get(point.lot_id);
        const datum = {
            date: point.date,
            totalReturnPct: ratioToPercent(safeString(point.total_return)),
            relativeReturnPct: ratioToPercent(safeString(point.relative_return)),
        } satisfies LotReturnSeriesPoint;
        if (existing) existing.push(datum);
        else grouped.set(point.lot_id, [datum]);
    }
    for (const points of grouped.values()) {
        points.sort((left, right) => left.date.localeCompare(right.date));
    }
    return grouped;
}

/** What the series and the tooltips read of the chart. ECharts calls the tooltips later: the view is built at that moment. */
export interface LotComparisonView {
    t: LotTranslate;
    labels: LotComparisonLabels;
    currency: string;
    isDark: boolean;
    mode: ChartMode;
    returnUnit: ReturnUnit;
    resolution: ChartResolution;
    xAxisRange: {min: string; max: string} | null;
    visibleLots: LotModel[];
    hasEstimatedAtCostLots: boolean;
    incomeMarkerEvents: LotIncomeEvent[];
    valuePointsByLotId: Map<number, LotValueSeriesPoint[]>;
    valuePointByLotDate: Map<string, LotValueSeriesPoint>;
    returnPointsByLotId: Map<number, LotReturnSeriesPoint[]>;
    activeReturnLotsWithData: LotModel[];
    returnPctUndefinedLots: LotModel[];
    aggregatedValuePoints: AggregatedValuePoint[];
    aggregateReturnPoints: AggregateReturnPoint[];
    aggregateReturnSeriesPoints: LineDataPoint[];
    showAggregateReturn: boolean;
    brokerName: (brokerId: number | null) => string;
    incomeTooltip: (event: LotIncomeEvent | null) => string;
}

export function returnValueForLotAt(lotId: number, timestampMs: number, view: LotComparisonView): number | null {
    const {returnUnit, returnPointsByLotId, valuePointsByLotId} = view;
    if (returnUnit === 'pct') return findPointAtOrBefore(returnPointsByLotId.get(lotId) ?? [], timestampMs)?.totalReturnPct ?? null;

    const point = findPointAtOrBefore(valuePointsByLotId.get(lotId) ?? [], timestampMs);
    return point ? pnlWithIncome(point) : null;
}
