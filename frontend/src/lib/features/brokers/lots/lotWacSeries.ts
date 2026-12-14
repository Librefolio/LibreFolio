/**
 * The WAC chart's ECharts series: the WAC lines, the market price, the event and income markers, the automatic Y
 * bounds and the legend names.
 *
 * @module brokers/lots/lotWacSeries
 */

import type * as echarts from 'echarts';
import {namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {aggregateLineSeries, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import type {chartNeutrals} from '$lib/theme/chartTheme';
import {LOT_WAC_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
import type {BrokerSeries, DisplayMode, EventMarkerDatum, LotWacChartData, MarketPriceLookupPoint, MarkerSeriesDefinition, ValueKey, ValuePoint} from './lotWacChartData';
import {computePaddedValueBounds, resolveMarketPriceAtOrBefore, valueOnDrawnLine} from './lotWacPriceChartHelpers';
import type {RenderableLotBubble} from './lotWacBubbles';
import type {LotWacLabels} from './lotWacLabels';
import {incomeMarkerColor, type LotIncomeEvent} from './lotWacTooltips';

// Bidirectional "back-and-forth" arrow (custom path renders identically in chart + legend,
// unlike a rotated built-in which the legend icon ignores).
const TRANSFER_MARKER_SYMBOL = 'path://M1 10 L6 5 L6 8 L14 8 L14 5 L19 10 L14 15 L14 12 L6 12 L6 15 Z';
// Buy ▲ / Sell ▽ as explicit mirrored paths: the ECharts legend icon ignores `symbolRotate`,
// so a rotated built-in triangle would show upward in the legend for BOTH buy and sell.
const BUY_MARKER_SYMBOL = 'path://M0 17 L20 17 L10 0 Z';
const SELL_MARKER_SYMBOL = 'path://M0 0 L20 0 L10 17 Z';
const SPLIT_MARKER_SYMBOL = 'diamond';
// Income (dividend/interest) "|" markers share this series id so the ECharts series stays stable.
const LOT_INCOME_MARKER_SERIES_ID = 'lot-income-markers';

/** What the series read of the chart; the three tooltips are called later, when the pointer is on a marker. */
export interface LotWacSeriesView {
    displayMode: DisplayMode;
    data: LotWacChartData;
    labels: LotWacLabels;
    isDark: boolean;
    neutrals: ReturnType<typeof chartNeutrals>;
    brokers: ReadonlyArray<BrokerLike>;
    resolution: ChartResolution;
    incomeMarkerEvents: LotIncomeEvent[];
    priceLookupPoints: MarketPriceLookupPoint[];
    openingUnitPriceByLot: ReadonlyMap<number, number>;
    markerTooltip: (datum: EventMarkerDatum | null) => string;
    incomeTooltip: (event: LotIncomeEvent | null) => string;
    bubbleSeries: () => echarts.SeriesOption[];
}

function getSeriesColor(series: BrokerSeries, brokers: ReadonlyArray<BrokerLike>, isDark: boolean): string {
    if (series.isCombined || series.brokerId == null) {
        return themed(LOT_WAC_COLORS.combinedSeries, isDark);
    }

    const colors = getBrokerColor(series.brokerId, brokers);
    return isDark ? colors.vivid : colors.vividLight;
}

function aggregateValuePoints(points: ValuePoint[], valueKey: ValueKey, resolution: ChartResolution): ReturnType<typeof namedPoint>[] {
    const source: LineDataPoint[] = points.map((point) => ({
        date: point.date,
        value: point[valueKey] ?? Number.NaN,
    }));
    return aggregateLineSeries(source, resolution).map((point) => namedPoint(point.date, Number.isFinite(point.value) ? point.value : null));
}

export interface LotWacBoundsInput {
    data: LotWacChartData;
    valueKey: ValueKey;
    resolution: ChartResolution;
    bubbles: RenderableLotBubble[];
    includeZero: boolean;
    plotHeight: number;
}

export function computeLotWacYBounds(input: LotWacBoundsInput): {min: number; max: number} | null {
    const {data, valueKey, resolution, bubbles, includeZero, plotHeight} = input;
    const values: number[] = [];
    const collectValues = (points: ValuePoint[]) => {
        for (const point of aggregateValuePoints(points, valueKey, resolution)) {
            const value = point.value[1];
            if (value == null || value === 0 || !Number.isFinite(value)) continue;
            values.push(value);
        }
    };

    for (const brokerSeries of data.realSeries) {
        if (brokerSeries.points.some((point) => point[valueKey] != null)) collectValues(brokerSeries.points);
    }
    if (data.combinedSeries?.points.some((point) => point[valueKey] != null)) collectValues(data.combinedSeries.points);
    if (data.marketPricePoints.some((point) => point[valueKey] != null)) collectValues(data.marketPricePoints);

    values.push(...bubbles.map((entry) => entry.yValue));
    if (includeZero) values.push(0);

    const maxBubbleRadius = Math.max(0, ...bubbles.map((entry) => entry.radius));
    return computePaddedValueBounds(values, maxBubbleRadius, plotHeight);
}

function buildMarkerSeriesDefinitions(labels: LotWacLabels, isDark: boolean): MarkerSeriesDefinition[] {
    return [
        {
            key: 'buy',
            label: labels.markerLegend.buy,
            symbol: BUY_MARKER_SYMBOL,
            symbolSize: 12,
            color: themed(LOT_WAC_COLORS.markers.buy, isDark),
        },
        {
            // A lot opened by a reward in kind (project 79): the buy triangle in the income magenta
            key: 'reward',
            label: labels.markerLegend.reward,
            symbol: BUY_MARKER_SYMBOL,
            symbolSize: 12,
            color: themed(LOT_WAC_COLORS.markers.reward, isDark),
        },
        {
            key: 'sell',
            label: labels.markerLegend.sell,
            symbol: SELL_MARKER_SYMBOL,
            symbolSize: 12,
            color: themed(LOT_WAC_COLORS.markers.sell, isDark),
        },
        {
            key: 'transfer',
            label: labels.markerLegend.transfer,
            symbol: TRANSFER_MARKER_SYMBOL,
            symbolSize: 16,
            color: themed(LOT_WAC_COLORS.markers.transfer, isDark),
        },
        {
            key: 'adjustment',
            label: labels.markerLegend.adjustment,
            symbol: 'rect',
            symbolSize: 11,
            color: themed(LOT_WAC_COLORS.markers.adjustment, isDark),
        },
        {
            key: 'split',
            label: labels.markerLegend.split,
            symbol: SPLIT_MARKER_SYMBOL,
            symbolSize: 18,
            color: themed(LOT_WAC_COLORS.markers.split, isDark),
        },
    ];
}

/** Y (price) at which to drop an income "|" marker: the market price on that date, or — when the asset
 * has no price history — the mean opening unit price of the lots the distribution was allocated to. */
function incomeMarkerYValue(event: LotIncomeEvent, priceLookupPoints: MarketPriceLookupPoint[], openingUnitPriceByLot: ReadonlyMap<number, number>): number | null {
    const market = resolveMarketPriceAtOrBefore(event.date, priceLookupPoints)?.absolute ?? null;
    if (market != null) return market;
    const prices = (event.lot_ids ?? []).map((id) => openingUnitPriceByLot.get(id)).filter((value): value is number => value != null);
    if (prices.length === 0) return null;
    return prices.reduce((sum, value) => sum + value, 0) / prices.length;
}

/** Income markers as short vertical "|" glyphs (rect 2×16px) sitting at the price line on the
 * distribution date. Only meaningful on the price axis, so
 * rendered in ABS mode; returns undefined otherwise or when there are no income events. */
function buildIncomeMarkerSeries(view: LotWacSeriesView): echarts.SeriesOption | undefined {
    const {displayMode, labels, isDark, incomeMarkerEvents, priceLookupPoints, openingUnitPriceByLot, incomeTooltip} = view;
    if (displayMode !== 'absolute' || incomeMarkerEvents.length === 0) return undefined;
    const data = incomeMarkerEvents
        .map((event) => {
            const y = incomeMarkerYValue(event, priceLookupPoints, openingUnitPriceByLot);
            if (y == null) return null;
            return {
                value: [event.date, y],
                incomeEvent: event,
                itemStyle: {color: incomeMarkerColor(isDark), opacity: 0.95},
            };
        })
        .filter((entry): entry is {value: (string | number)[]; incomeEvent: LotIncomeEvent; itemStyle: {color: string; opacity: number}} => entry != null);
    if (data.length === 0) return undefined;
    return {
        id: LOT_INCOME_MARKER_SERIES_ID,
        name: labels.markerLegend.income,
        type: 'scatter',
        symbol: 'rect',
        symbolSize: [2, 16],
        itemStyle: {color: incomeMarkerColor(isDark), opacity: 0.95},
        clip: true,
        z: 5,
        data,
        emphasis: {scale: 1.4},
        tooltip: {
            trigger: 'item',
            formatter: (param: any) => incomeTooltip((param?.data?.incomeEvent ?? null) as LotIncomeEvent | null),
        },
    } as echarts.SeriesOption;
}

/** Append the income "|" markers so vertical distribution glyphs appear on the income dates
 * (plan v3 §11). No-op when there are no income events / not in ABS mode. */
export function attachIncomeMarkers(series: echarts.SeriesOption[], view: LotWacSeriesView): echarts.SeriesOption[] {
    const markerSeries = buildIncomeMarkerSeries(view);
    if (!markerSeries) return series;
    return [...series, markerSeries];
}

export function buildLotWacSeries(view: LotWacSeriesView): echarts.SeriesOption[] {
    const {displayMode, data: groupedChartData, labels, isDark, neutrals, brokers, resolution: currentResolution, markerTooltip} = view;
    const valueKey: ValueKey = displayMode === 'absolute' ? 'absolute' : 'percent';
    const series: echarts.SeriesOption[] = [];

    for (const brokerSeries of groupedChartData.realSeries) {
        if (displayMode === 'absolute' && !brokerSeries.hasAbsoluteData) continue;
        if (displayMode === 'percentage' && !brokerSeries.hasPercentData) continue;
        const color = getSeriesColor(brokerSeries, brokers, isDark);
        series.push({
            name: `${labels.wac} — ${brokerSeries.name}`,
            type: 'line',
            data: aggregateValuePoints(brokerSeries.points, valueKey, currentResolution),
            showSymbol: false,
            symbol: 'circle',
            connectNulls: false,
            lineStyle: {width: 2, color},
            itemStyle: {color},
        });
    }

    if (groupedChartData.combinedSeries) {
        const combinedSeries = groupedChartData.combinedSeries;
        const hasData = displayMode === 'absolute' ? combinedSeries.hasAbsoluteData : combinedSeries.hasPercentData;
        if (hasData) {
            const color = getSeriesColor(combinedSeries, brokers, isDark);
            series.push({
                name: `${labels.wac} — ${combinedSeries.name}`,
                type: 'line',
                data: aggregateValuePoints(combinedSeries.points, valueKey, currentResolution),
                showSymbol: false,
                symbol: 'circle',
                connectNulls: false,
                lineStyle: {width: 2.5, color, type: 'dashed'},
                itemStyle: {color},
            });
        }
    }

    const marketHasData = groupedChartData.marketPricePoints.some((point) => point[valueKey] != null);
    if (marketHasData) {
        const marketColor = themed(LOT_WAC_COLORS.marketLine, isDark);
        // Where the value is estimated from the last-known trade (no real quote), dash the segment
        // that *ends* on that point so the estimated stretch reads as such while staying one curve.
        const marketData = aggregateValuePoints(groupedChartData.marketPricePoints, valueKey, currentResolution).map((item) => {
            const date = String(item.value[0]);
            return groupedChartData.estimatedByDate.get(date) === true ? {...item, lineStyle: {type: 'dashed' as const}} : item;
        });
        series.push({
            name: labels.marketPrice,
            type: 'line',
            data: marketData,
            showSymbol: false,
            symbol: 'circle',
            connectNulls: false,
            lineStyle: {width: 2.5, color: marketColor},
            itemStyle: {color: marketColor},
        });
    }

    // G7: beyond the daily resolution the market line is drawn through one point per bucket, so the true price of a day inside a bucket is not on
    // it. A marker then rests on the drawn line at its date; its tooltip keeps the true date and price (`meta`). Daily: the price itself.
    const drawnMarket = currentResolution === 'daily' || !marketHasData ? null : aggregateValuePoints(groupedChartData.marketPricePoints, valueKey, currentResolution).map((item) => ({date: String(item.value[0]), value: item.value[1]}));
    const markerHeight = (point: EventMarkerDatum): number | null => (drawnMarket ? (valueOnDrawnLine(drawnMarket, point.date) ?? point[valueKey]) : point[valueKey]);

    for (const definition of buildMarkerSeriesDefinitions(labels, isDark)) {
        const markerSeries = groupedChartData.markerSeries.find((seriesGroup) => seriesGroup.category === definition.key);
        if (!markerSeries || markerSeries.points.length === 0) continue;

        series.push({
            name: definition.label,
            type: 'scatter',
            symbol: definition.symbol,
            symbolSize: definition.symbolSize,
            symbolRotate: definition.symbolRotate,
            clip: false,
            z: 5,
            data: markerSeries.points.map((point) => ({
                name: point.id,
                value: [point.date, markerHeight(point)],
                symbolOffset: [0, point.verticalOffsetPx],
                meta: point,
            })),
            itemStyle: {
                color: definition.color,
                opacity: 0.96,
                borderColor: neutrals.lots.markerRing,
                borderWidth: 1.5,
            },
            emphasis: {
                scale: 1.15,
                itemStyle: {
                    borderColor: neutrals.lots.markerEmphasisRing,
                    borderWidth: 2,
                },
            },
            tooltip: {
                trigger: 'item',
                formatter: (param: any) => markerTooltip((param?.data?.meta as EventMarkerDatum | undefined) ?? null),
            },
        });
    }

    series.push(...view.bubbleSeries());

    return series;
}

/** Legend names, excluding internal helper series that shouldn't appear as toggles: the per-lot
 * bubble→baseline connectors and the bubble state centre markers. Keeps the real WAC/market lines,
 * event markers, income markers and the single "lot-performance-bubbles" entry. */
export function collectLegendNames(series: echarts.SeriesOption[]): string[] {
    const names: string[] = [];
    for (const item of series) {
        const name = (item as {name?: unknown}).name;
        if (typeof name !== 'string' || name.length === 0) continue;
        if (name.startsWith('__')) continue;
        if (name.startsWith('lot-bubble-connector')) continue;
        if (name === 'lot-performance-bubble-centers') continue;
        names.push(name);
    }
    return names;
}
