/**
 * The comparison chart's ECharts series: the value stack, the return lines, the income markers, the hidden anchor of the
 * axis tooltip and the hover dots.
 *
 * @module brokers/lots/lotComparisonSeries
 */

import type * as echarts from 'echarts';
import {namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {aggregateLineSeries, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {LOT_COMPARISON_COLORS} from '$lib/theme/chartTheme';
import {withAlpha} from '$lib/theme/colorAlpha';
import {themed} from '$lib/theme/themePair';
import {comprehensiveValue, findPointAtOrBefore, lotColor as sharedLotColor, parseTimeMs, pnlWithIncome} from './lotComparisonChartHelpers';
import {drawnNetPoints, netLineValue, returnValueForLotAt, type ChartSeriesPoint, type LotComparisonView} from './lotComparisonData';
import {attachIncomeMarkers, buildIncomeMarkerScatter, incomeMarkerDatum, LOT_INCOME_MARKER_SERIES_ID, type IncomeMarkerDatum} from './lotIncomeMarkers';

/**
 * Empirically confirmed ECharts 6.0.0 bug (r2-hover-lines-disappear-per-lot): with the
 * chart-level `tooltip.trigger:'axis'` (needed for the Aggregate mode's "all values at this
 * date" tooltip, which works correctly), hovering ANYWHERE on the chart makes every
 * *individual per-lot* line series (different lots open on different dates, so their data
 * arrays start/stop at different points) vanish completely — not just their tooltip marker,
 * the whole rendered line — for as long as the tooltip is open. Reproduced deterministically
 * (exact same date, `chartInstance.convertToPixel`-computed hover position) and ruled out by
 * elimination, one candidate at a time, via a live-debuggable chart instance:
 * `emphasis`/`blur` config (incl. `emphasis:{disabled:true}`), `z`/`zlevel`, `stack` removal,
 * normalizing every series to one shared date backbone with explicit `null`s, `connectNulls`,
 * `hoverLayerThreshold`, `clip`, `sampling`/`large`/`progressive`, `animation`, dropping the
 * per-point `name` field, the `renderer` (canvas vs `svg` — same bug in both, so it is not a
 * canvas dirty-rect/hover-layer repaint artifact), and every `tooltip.axisPointer.type`
 * (`line`/`shadow`/`cross`/`none`). The ONLY thing that fixes it is giving the per-lot line
 * series their OWN `tooltip.trigger:'item'` (confirmed live): ECharts merges this with the
 * chart-level tooltip config, so these series just fall out of the axis-trigger tooltip
 * computation that corrupts their rendering, while still using the same formatter/theme when
 * hovered directly (the shared formatter below already normalizes a single item's `params`
 * into a 1-element array). The visible trade-off is minor: hovering a specific per-lot line
 * shows only that lot's tooltip instead of joining the shared axis tooltip, but the lines
 * never disappear again — a clear net win over the alternative (rewriting the whole tooltip
 * as fully custom, non-native DOM to sidestep axis-trigger entirely).
 */
export const PER_LOT_LINE_TOOLTIP_OVERRIDE: {trigger: 'item'} = {trigger: 'item'};

/**
 * Hidden full-range line that participates in the chart-level axis tooltip so the shared
 * "values at this date" infobox fires even when EVERY visible series carries the
 * PER_LOT_LINE_TOOLTIP_OVERRIDE above (return mode with a single plotted lot / no aggregate
 * return series). Without it those modes have no axis-trigger series left, so the axis tooltip
 * never fires and no infobox appears (r2 fix4). It is opacity-0 / symbol:'none' so it never
 * paints, and every tooltip builder filters it out by this id so it contributes no row.
 */
export const AXIS_TRIGGER_ANCHOR_ID = 'axis-trigger-anchor';

/**
 * Empty scatter overlay that renders the "position dot" on each visible per-lot line at the
 * hovered date (r3 fix5). The per-lot lines carry PER_LOT_LINE_TOOLTIP_OVERRIDE (item trigger),
 * so ECharts never draws a native axisPointer symbol on them; we drive this overlay manually
 * from the `updateAxisPointer` event and clear it on `globalout`. Kept out of the tooltip and
 * legend; per-point color matches each lot's line.
 */
export const PER_LOT_HOVER_DOTS_ID = 'per-lot-hover-dots';

export const AGGREGATE_RETURN_SERIES_ID = 'return-aggregate';

/** The lines after fees and taxes, one per mode, each in the colour of the line it is the net of. */
export const AGGREGATE_NET_RETURN_SERIES_ID = 'return-aggregate-net';
export const AGGREGATE_NET_VALUE_SERIES_ID = 'value-net';

/** Dashes (on, off, in pixels) of the net line; dots where the line it is the net of is dashed already, estimated at cost. */
const NET_LINE_DASHES = [5, 4];
const NET_LINE_DOTS = [2, 3];
/** The same two in the legend, in its square of 10. */
const NET_LEGEND_DASHES = 'path://M0 4h4v2H0zM6 4h4v2H6z';
const NET_LEGEND_DOTS = 'path://M0 4h2v2H0zM4 4h2v2H4zM8 4h2v2H8z';

export function aggregateReturnColor(isDark: boolean): string {
    return themed(LOT_COMPARISON_COLORS.aggregateReturn, isDark);
}

export function lineDataPoint(date: string, value: number | null | undefined): LineDataPoint | null {
    if (value == null || !Number.isFinite(value)) return null;
    return {date, value};
}

function pointBucketMeta(point: LineDataPoint): {bucketStart: string; bucketEnd: string; resolution: ChartResolution; sourcePointCount?: number} {
    const meta = point as Partial<{bucketStart: string; bucketEnd: string; resolution: ChartResolution; sourcePointCount: number}>;
    return {
        bucketStart: typeof meta.bucketStart === 'string' ? meta.bucketStart : point.date,
        bucketEnd: typeof meta.bucketEnd === 'string' ? meta.bucketEnd : point.date,
        resolution: meta.resolution ?? 'daily',
        sourcePointCount: meta.sourcePointCount,
    };
}

function toChartSeriesPoints(points: LineDataPoint[], resolution: ChartResolution): ChartSeriesPoint[] {
    return aggregateLineSeries(points, resolution).map((point) => {
        const meta = pointBucketMeta(point);
        return {
            ...namedPoint(point.date, point.missing ? null : point.value),
            ...meta,
        };
    });
}

function returnSeriesUnitLabel(view: LotComparisonView): string {
    const {returnUnit, labels: modeLabels} = view;
    return returnUnit === 'pct' ? modeLabels.returnUnitPercent : modeLabels.returnUnitAbs;
}

export function returnSeriesName(label: string, view: LotComparisonView): string {
    return `${label} (${returnSeriesUnitLabel(view)})`;
}

/** Whether the net line is dotted: its gross line, the comprehensive value estimated at cost, is dashed. */
function netLineIsDotted(view: LotComparisonView): boolean {
    return view.mode === 'value' && view.hasEstimatedAtCostLots;
}

/**
 * The line after fees and taxes, or none (`drawnNetPoints`). It keeps a null on a day the net is unknown, where the other
 * lines drop the point and join its neighbours: a net joined across that day would say it is known.
 */
function buildNetSeries(view: LotComparisonView, line: {id: string; name: string; color: string; width: number; z: number}): echarts.SeriesOption[] {
    const points = drawnNetPoints(view).map((point): LineDataPoint => lineDataPoint(point.date, netLineValue(point, view)) ?? {date: point.date, value: 0, missing: true});
    if (points.length === 0) return [];
    return [
        {
            id: line.id,
            name: line.name,
            type: 'line',
            data: toChartSeriesPoints(points, view.resolution),
            showSymbol: false,
            symbol: 'none',
            connectNulls: false,
            smooth: false,
            lineStyle: {width: line.width, color: line.color, type: netLineIsDotted(view) ? NET_LINE_DOTS : NET_LINE_DASHES},
            itemStyle: {color: line.color},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}},
            z: line.z,
            zlevel: 0,
        },
    ];
}

/** A line's entry in the legend: its name, and for the net line dashes in place of the round mark. */
export function legendEntry(series: echarts.SeriesOption, view: LotComparisonView): string | {name: string; icon: string} | null {
    if (typeof series.name !== 'string') return null;
    if (series.id !== AGGREGATE_NET_RETURN_SERIES_ID && series.id !== AGGREGATE_NET_VALUE_SERIES_ID) return series.name;
    return {name: series.name, icon: netLineIsDotted(view) ? NET_LEGEND_DOTS : NET_LEGEND_DASHES};
}

/** Income "|" markers (rect 2×16px) sitting on the relevant line at each distribution date:
 *  - value mode: one marker on the aggregate comprehensive-value line.
 *  - return mode: one marker per involved lot at its total-return line height.
 * Coloured by type (dividend/interest). */
function buildIncomeMarkerData(view: LotComparisonView): IncomeMarkerDatum[] {
    const {mode, isDark, activeReturnLotsWithData, incomeMarkerEvents, aggregatedValuePoints} = view;
    const data: IncomeMarkerDatum[] = [];
    for (const event of incomeMarkerEvents) {
        const timestamp = parseTimeMs(event.date);
        if (timestamp == null) continue;
        if (mode === 'value') {
            const agg = findPointAtOrBefore(aggregatedValuePoints, timestamp);
            const y = agg ? comprehensiveValue(agg) : null;
            if (y != null) data.push(incomeMarkerDatum(event, y, isDark));
        } else if (mode === 'return') {
            for (const lotId of event.lot_ids ?? []) {
                if (!activeReturnLotsWithData.some((lot) => lot.lotId === lotId)) continue;
                const y = returnValueForLotAt(lotId, timestamp, view);
                if (y == null) continue;
                data.push(incomeMarkerDatum(event, y, isDark));
            }
        }
    }
    return data;
}

function buildIncomeMarkerSeries(view: LotComparisonView): echarts.SeriesOption | undefined {
    const {incomeMarkerEvents, incomeTooltip} = view;
    if (incomeMarkerEvents.length === 0) return undefined;
    const data = buildIncomeMarkerData(view);
    if (data.length === 0) return undefined;
    return buildIncomeMarkerScatter({name: LOT_INCOME_MARKER_SERIES_ID, data, incomeTooltip, isDark: view.isDark, z: 8});
}

export function seriesDataDateRange(series: echarts.SeriesOption[]): [string, string] | null {
    let min: string | null = null;
    let max: string | null = null;
    for (const item of series) {
        const data = (item as {data?: unknown[]}).data;
        if (!Array.isArray(data)) continue;
        for (const raw of data) {
            const x = Array.isArray((raw as {value?: unknown[]})?.value) ? (raw as {value: unknown[]}).value[0] : Array.isArray(raw) ? (raw as unknown[])[0] : null;
            if (typeof x !== 'string' || x.trim() === '') continue;
            if (min == null || x < min) min = x;
            if (max == null || x > max) max = x;
        }
    }
    return min != null && max != null ? [min, max] : null;
}

/** Every distinct x-date present in the given series, sorted ascending. Used to build a DENSE
 * axis-trigger anchor so the shared infobox + per-lot hover dots fire at every plotted date
 * (with a time axis, a 2-point anchor only snaps near its endpoints). */
function seriesDataDates(series: echarts.SeriesOption[]): string[] {
    const dates = new Set<string>();
    for (const item of series) {
        const data = (item as {data?: unknown[]}).data;
        if (!Array.isArray(data)) continue;
        for (const raw of data) {
            const x = Array.isArray((raw as {value?: unknown[]})?.value) ? (raw as {value: unknown[]}).value[0] : Array.isArray(raw) ? (raw as unknown[])[0] : null;
            if (typeof x !== 'string' || x.trim() === '') continue;
            dates.add(x);
        }
    }
    return Array.from(dates).sort((left, right) => left.localeCompare(right));
}

/** Prepend the hidden axis-trigger anchor (see AXIS_TRIGGER_ANCHOR_ID) only when no visible
 * series is left to drive the chart-level axis tooltip — i.e. every series opted out via the
 * per-lot item-trigger override. No-op otherwise, so value mode keeps its native axis
 * tooltip untouched. */
export function ensureAxisTriggerAnchor(series: echarts.SeriesOption[], xAxisRange: {min: string; max: string} | null): echarts.SeriesOption[] {
    const hasAxisSeries = series.some((item) => {
        const trigger = (item as {tooltip?: {trigger?: string}}).tooltip?.trigger;
        const data = (item as {data?: unknown[]}).data;
        return trigger !== 'item' && Array.isArray(data) && data.length > 0;
    });
    if (hasAxisSeries) return series;

    const anchorDates = seriesDataDates(series);
    let anchorData: Array<ReturnType<typeof namedPoint>>;
    if (anchorDates.length > 0) {
        anchorData = anchorDates.map((date) => namedPoint(date, 0));
    } else {
        const range = xAxisRange ? ([xAxisRange.min, xAxisRange.max] as [string, string]) : seriesDataDateRange(series);
        if (!range) return series;
        anchorData = [namedPoint(range[0], 0), namedPoint(range[1], 0)];
    }

    const anchor: echarts.SeriesOption = {
        id: AXIS_TRIGGER_ANCHOR_ID,
        name: AXIS_TRIGGER_ANCHOR_ID,
        type: 'line',
        data: anchorData,
        showSymbol: false,
        symbol: 'none',
        connectNulls: false,
        lineStyle: {opacity: 0, width: 0},
        itemStyle: {opacity: 0},
        emphasis: {disabled: true},
        z: 0,
        zlevel: 0,
    };
    return [anchor, ...series];
}

export function buildValueSeries(view: LotComparisonView): echarts.SeriesOption[] {
    const {isDark, labels: modeLabels, hasEstimatedAtCostLots, aggregatedValuePoints, resolution} = view;
    const residualColor = themed(LOT_COMPARISON_COLORS.residual, isDark);
    const proceedsColor = themed(LOT_COMPARISON_COLORS.proceeds, isDark);
    const incomeColor = themed(LOT_COMPARISON_COLORS.income, isDark);
    const originalCostColor = themed(LOT_COMPARISON_COLORS.originalCost, isDark);
    const estimatedValueColor = themed(LOT_COMPARISON_COLORS.estimatedValue, isDark);
    const residualLineColor = hasEstimatedAtCostLots ? estimatedValueColor : residualColor;
    const residualSeriesName = hasEstimatedAtCostLots ? modeLabels.residualValueEstimatedAtCost : modeLabels.residualValue;
    const aggregateTotalColor = hasEstimatedAtCostLots ? estimatedValueColor : themed(LOT_COMPARISON_COLORS.aggregateTotal, isDark);
    const aggregateLineType = hasEstimatedAtCostLots ? 'dashed' : 'solid';
    const residualData = toChartSeriesPoints(
        aggregatedValuePoints.map((point) => lineDataPoint(point.date, point.openValue)).filter((point): point is LineDataPoint => point != null),
        resolution,
    );
    const proceedsData = toChartSeriesPoints(
        aggregatedValuePoints.map((point) => lineDataPoint(point.date, point.proceeds)).filter((point): point is LineDataPoint => point != null),
        resolution,
    );
    const incomeData = toChartSeriesPoints(
        aggregatedValuePoints.map((point) => lineDataPoint(point.date, point.income)).filter((point): point is LineDataPoint => point != null),
        resolution,
    );
    const comprehensiveData = toChartSeriesPoints(
        aggregatedValuePoints.map((point) => lineDataPoint(point.date, comprehensiveValue(point))).filter((point): point is LineDataPoint => point != null),
        resolution,
    );
    const openingData = toChartSeriesPoints(
        aggregatedValuePoints.map((point) => lineDataPoint(point.date, point.originalCost)).filter((point): point is LineDataPoint => point != null),
        resolution,
    );

    const series: echarts.SeriesOption[] = [
        {
            id: 'value-residual',
            name: residualSeriesName,
            type: 'line',
            stack: 'value-aggregate',
            data: residualData,
            showSymbol: false,
            symbol: 'none',
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 1.8, color: residualLineColor, type: aggregateLineType},
            areaStyle: {color: withAlpha(residualLineColor, isDark ? 0.4 : 0.22)},
            itemStyle: {color: residualLineColor},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}, areaStyle: {opacity: isDark ? 0.4 : 0.22}},
            z: 3,
            zlevel: 0,
        },
        {
            id: 'value-proceeds',
            name: modeLabels.saleProceeds,
            type: 'line',
            stack: 'value-aggregate',
            data: proceedsData,
            showSymbol: false,
            symbol: 'none',
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 1.8, color: proceedsColor},
            areaStyle: {color: withAlpha(proceedsColor, isDark ? 0.42 : 0.26)},
            itemStyle: {color: proceedsColor},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}, areaStyle: {opacity: isDark ? 0.42 : 0.26}},
            z: 1,
            zlevel: 0,
        },
        {
            id: 'value-income',
            name: modeLabels.cumulativeIncome,
            type: 'line',
            stack: 'value-aggregate',
            data: incomeData,
            showSymbol: false,
            symbol: 'none',
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 1.8, color: incomeColor},
            areaStyle: {color: withAlpha(incomeColor, isDark ? 0.36 : 0.2)},
            itemStyle: {color: incomeColor},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}, areaStyle: {opacity: isDark ? 0.36 : 0.2}},
            z: 1,
            zlevel: 0,
        },
        {
            id: 'value-comprehensive',
            name: modeLabels.comprehensiveValue,
            type: 'line',
            data: comprehensiveData,
            showSymbol: false,
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 2.6, color: aggregateTotalColor, type: aggregateLineType},
            itemStyle: {color: aggregateTotalColor},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}},
            z: 5,
            zlevel: 0,
        },
        ...buildNetSeries(view, {id: AGGREGATE_NET_VALUE_SERIES_ID, name: modeLabels.netLine, color: aggregateTotalColor, width: 1.8, z: 7}),
        {
            id: 'value-opening',
            name: modeLabels.aggregateOpeningValue,
            type: 'line',
            data: openingData,
            showSymbol: false,
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 2.2, color: originalCostColor},
            itemStyle: {color: originalCostColor},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}},
            z: 4,
            zlevel: 0,
        },
    ];

    return attachIncomeMarkers(series, buildIncomeMarkerSeries(view));
}

export function buildReturnSeries(view: LotComparisonView): echarts.SeriesOption[] {
    const {isDark, labels: modeLabels, returnUnit, resolution, showAggregateReturn, aggregateReturnSeriesPoints, activeReturnLotsWithData, returnPointsByLotId, valuePointsByLotId} = view;
    const lotColor = (lotId: number): string => sharedLotColor(lotId, isDark);
    const series: echarts.SeriesOption[] = [];

    if (showAggregateReturn) {
        const color = aggregateReturnColor(isDark);
        series.push({
            id: AGGREGATE_RETURN_SERIES_ID,
            name: returnSeriesName(modeLabels.aggregateReturn, view),
            type: 'line',
            data: toChartSeriesPoints(aggregateReturnSeriesPoints, resolution),
            showSymbol: false,
            symbol: 'none',
            connectNulls: false,
            smooth: false,
            lineStyle: {width: 2.4, color},
            areaStyle: {color: withAlpha(color, isDark ? 0.18 : 0.14), origin: 0},
            itemStyle: {color},
            emphasis: {scale: false, focus: 'none'},
            blur: {lineStyle: {opacity: 1}, itemStyle: {opacity: 1}, areaStyle: {opacity: isDark ? 0.18 : 0.14}},
            z: 2,
            zlevel: 0,
        });
        series.push(...buildNetSeries(view, {id: AGGREGATE_NET_RETURN_SERIES_ID, name: returnSeriesName(modeLabels.netLine, view), color, width: 2.2, z: 8}));
    }

    // Individual lot lines only when 2+ lots are plotted; with a single lot we show the
    // aggregate area alone (R7.5) so the shape reads the P&L from 0 instead of a lone flat line.
    if (activeReturnLotsWithData.length >= 2) {
        for (const lot of activeReturnLotsWithData) {
            const color = lotColor(lot.lotId);
            const data =
                returnUnit === 'pct'
                    ? toChartSeriesPoints(
                          (returnPointsByLotId.get(lot.lotId) ?? []).map((point) => lineDataPoint(point.date, point.totalReturnPct)).filter((point): point is LineDataPoint => point != null),
                          resolution,
                      )
                    : toChartSeriesPoints(
                          (valuePointsByLotId.get(lot.lotId) ?? []).map((point) => lineDataPoint(point.date, pnlWithIncome(point))).filter((point): point is LineDataPoint => point != null),
                          resolution,
                      );
            series.push({
                id: `return-${lot.lotId}`,
                name: returnSeriesName(lot.label, view),
                type: 'line',
                data,
                showSymbol: false,
                connectNulls: false,
                smooth: false,
                lineStyle: {width: 2.5, color},
                itemStyle: {color},
                emphasis: {scale: false, focus: 'none'},
                tooltip: PER_LOT_LINE_TOOLTIP_OVERRIDE,
                z: 6,
                zlevel: 0,
            });
        }
    }

    return attachIncomeMarkers(series, buildIncomeMarkerSeries(view));
}

/** Position dots for return-mode per-lot lines at a hovered date (r3 fix5). */
export function buildPerLotHoverDotData(axisValueMs: number, view: LotComparisonView): Array<{value: [number, number]; itemStyle: {color: string}}> {
    const {mode, isDark, activeReturnLotsWithData} = view;
    const lotColor = (lotId: number): string => sharedLotColor(lotId, isDark);
    const dots: Array<{value: [number, number]; itemStyle: {color: string}}> = [];
    if (mode !== 'return' || activeReturnLotsWithData.length < 2) return dots;

    for (const lot of activeReturnLotsWithData) {
        const y = returnValueForLotAt(lot.lotId, axisValueMs, view);
        if (y == null) continue;
        dots.push({value: [axisValueMs, y], itemStyle: {color: lotColor(lot.lotId)}});
    }
    return dots;
}

export function emptyHoverDotsSeries(ringColor: string): echarts.SeriesOption {
    return {
        id: PER_LOT_HOVER_DOTS_ID,
        name: PER_LOT_HOVER_DOTS_ID,
        type: 'scatter',
        data: [],
        symbol: 'circle',
        symbolSize: 9,
        silent: true,
        tooltip: {show: false},
        animation: false,
        legendHoverLink: false,
        itemStyle: {borderColor: ringColor, borderWidth: 1.5},
        emphasis: {disabled: true},
        z: 12,
        zlevel: 0,
    };
}
