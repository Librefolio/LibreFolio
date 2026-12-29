/**
 * chartCoreHelpers.ts — Shared logic for both LineChart (PriceChartFull) and CandlestickChart.
 *
 * Extracted to avoid duplication and ensure fixes apply uniformly.
 * Contains: overlay signal series builder, yAxis config builders, color palette,
 * and dataZoom config.
 */

import type {RenderedSignal} from '$lib/components/charts/chartSignalContract';
import type {AxisScaleSettings} from '$lib/stores/chartSettingsStore.svelte';
import type {ECharts} from 'echarts';
import {buildBandSeries, buildBarSeries, buildSignalReferencePrimitives, COLORS} from './lineChartHelpers';
import {toRgba} from '$lib/theme/colorAlpha';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {formatPriceAxisTick, hideRawEdgeLabels} from './valueAxisTicks';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {chartNeutrals} from '$lib/theme/chartTheme';

// =============================================================================
// Types
// =============================================================================

export interface ChartColors {
    green: string;
    red: string;
    axis: string;
    label: string;
    gridLine: string;
}

export interface YAxisConfig {
    mode: 'auto' | 'include0' | 'custom';
    min?: number;
    max?: number;
    isPercentage?: boolean;
}

export interface ConfigurableAxisDescriptor {
    key: string;
    label: string;
    unit?: RenderedSignal['unit'];
    defaultMin?: number;
    defaultMax?: number;
}

// =============================================================================
// Color palette for dark/light mode
// =============================================================================

/** The price charts' colours: gain and loss, and the axes on their roles (`chartNeutrals().priceAxis`), read on `scope`. */
export function getChartColors(dark: boolean, scope?: Element | null): ChartColors {
    const {priceAxis} = chartNeutrals(dark, scope);
    return {
        green: dark ? COLORS.greenDark : COLORS.greenLight,
        red: dark ? COLORS.redDark : COLORS.redLight,
        axis: priceAxis.line,
        label: priceAxis.label,
        gridLine: priceAxis.gridLine,
    };
}

// =============================================================================
// Y-axis builders
// =============================================================================

/**
 * Build the primary price Y-axis config.
 */
export function buildPriceYAxis(config: YAxisConfig, colors: ChartColors, opts: {gridIndex?: number; showGridLines?: boolean} = {}): any {
    const {mode, min, max, isPercentage} = config;
    const {gridIndex = 0, showGridLines = true} = opts;

    const isCustom = mode === 'custom';
    const isInclude0 = mode === 'include0';
    let effectiveMin = isCustom && min !== undefined ? min : undefined;
    let effectiveMax = isCustom && max !== undefined ? max : undefined;
    if (effectiveMin !== undefined && effectiveMax !== undefined && effectiveMin > effectiveMax) {
        [effectiveMin, effectiveMax] = [effectiveMax, effectiveMin];
    }

    return {
        type: 'value',
        gridIndex,
        position: 'left',
        min: effectiveMin,
        max: effectiveMax,
        scale: !isInclude0,
        axisLine: {show: true, lineStyle: {color: colors.axis}},
        axisTick: {show: true},
        axisLabel: {
            color: colors.label,
            fontSize: 14,
            formatter: isPercentage ? (v: number) => formatPercent(v, {digits: 1, signed: false}) : formatPriceAxisTick,
        },
        splitLine: {
            show: showGridLines,
            lineStyle: {color: colors.gridLine, type: 'dashed' as const},
        },
    };
}

/** Assign stable ECharts indexes to canonical independent axes. */
export function assignOverlaySignalAxes(overlaySignals: RenderedSignal[]): RenderedSignal[] {
    const axisIndexes = new Map<string, number>();
    const usedIndexes = new Set<number>([0]);

    for (const signal of overlaySignals) {
        if (!signal.axisKey && (signal.yAxisIndex ?? 0) > 0) {
            const index = signal.yAxisIndex!;
            axisIndexes.set(`legacy:${index}`, index);
            usedIndexes.add(index);
        }
    }

    function nextIndex(): number {
        let index = 1;
        while (usedIndexes.has(index)) index++;
        usedIndexes.add(index);
        return index;
    }

    return overlaySignals.map((signal) => {
        if (signal.axisRole === 'price') return {...signal, yAxisIndex: 0};

        if (signal.axisKey && (signal.axisRole === 'independent' || signal.axisRole === 'volume')) {
            const key = `${signal.axisRole}:${signal.axisKey}`;
            let index = axisIndexes.get(key);
            if (index === undefined) {
                index = nextIndex();
                axisIndexes.set(key, index);
            }
            return {...signal, yAxisIndex: index};
        }

        return signal;
    });
}

export function secondaryAxisSettingsKey(signal: RenderedSignal): string | null {
    if (signal.axisKey && (signal.axisRole === 'independent' || signal.axisRole === 'volume')) {
        return `${signal.axisRole}:${signal.axisKey}`;
    }
    const index = signal.yAxisIndex ?? 0;
    return index > 0 ? `legacy:${index}` : null;
}

export function collectConfigurableSecondaryAxes(overlaySignals: RenderedSignal[]): ConfigurableAxisDescriptor[] {
    const assigned = assignOverlaySignalAxes(overlaySignals);
    const descriptors = new Map<string, ConfigurableAxisDescriptor>();
    for (const signal of assigned) {
        if (signal.data.length === 0) continue;
        const key = secondaryAxisSettingsKey(signal);
        if (!key || descriptors.has(key)) continue;
        descriptors.set(key, {
            key,
            label: signal.axisLabel ?? signal.label,
            unit: signal.unit,
            defaultMin: signal.axisMinimum,
            defaultMax: signal.axisMaximum,
        });
    }
    return [...descriptors.values()];
}

function resolveSecondaryAxisScale(signals: RenderedSignal[], settings: AxisScaleSettings | undefined): {min?: number; max?: number; scale: boolean} {
    const mode = settings?.mode ?? 'auto';
    if (mode === 'custom') {
        let min = settings?.min;
        let max = settings?.max;
        if (min !== undefined && max !== undefined && min > max) {
            [min, max] = [max, min];
        }
        return {
            min,
            max,
            scale: true,
        };
    }
    let dataMin: number | undefined;
    let dataMax: number | undefined;
    for (const signal of signals) {
        for (const point of signal.data) {
            if (point.missing || !Number.isFinite(point.value)) continue;
            dataMin = dataMin === undefined ? point.value : Math.min(dataMin, point.value);
            dataMax = dataMax === undefined ? point.value : Math.max(dataMax, point.value);
        }
    }
    if (mode === 'include0') {
        return {
            min: dataMin === undefined ? undefined : Math.min(dataMin, 0),
            max: dataMax === undefined ? undefined : Math.max(dataMax, 0),
            scale: false,
        };
    }
    return {
        min: dataMin,
        max: dataMax,
        scale: true,
    };
}

/** The room of one right-hand axis: its figures, its name under them, and the air before the next one. */
const SECONDARY_AXIS_STEP_PX = 55;

function formatSecondaryTick(value: number): string {
    if (Math.abs(value) >= 100) return formatFixed(value, 0);
    if (Math.abs(value) >= 1) return formatFixed(value, 2);
    return formatFixed(value, 4, {trim: true});
}

/** Build all active non-price Y-axes from canonical axis metadata. */
export function buildSecondaryYAxes(
    overlaySignals: RenderedSignal[],
    dark: boolean,
    gridIndex: number = 0,
    showAxes: boolean = true,
    axisSettings: Record<string, AxisScaleSettings> = {},
): {
    axes: any[];
    hasSecondary: boolean;
    hasTertiary: boolean;
    extraAxesCount: number;
    nextAxisIndex: number;
} {
    const signalByIndex = new Map<number, RenderedSignal>();
    const signalsByIndex = new Map<number, RenderedSignal[]>();
    for (const signal of overlaySignals) {
        const index = signal.yAxisIndex ?? 0;
        if (index > 0 && signal.data.length > 0) {
            if (!signalByIndex.has(index)) signalByIndex.set(index, signal);
            signalsByIndex.set(index, [...(signalsByIndex.get(index) ?? []), signal]);
        }
    }

    const activeIndexes = [...signalByIndex.keys()].sort((left, right) => left - right);
    const maxIndex = activeIndexes.at(-1) ?? 0;
    const axes: any[] = [];
    const fallbackColor = chartNeutrals(dark).secondaryAxisFallback;

    for (let index = 1; index <= maxIndex; index++) {
        const signal = signalByIndex.get(index);
        const active = signal !== undefined;
        const color = signal?.color ?? fallbackColor;
        const label = signal?.axisLabel ?? (index === 1 ? 'RSI' : index === 2 ? 'MACD' : `AXIS ${index}`);
        const settingsKey = signal ? secondaryAxisSettingsKey(signal) : null;
        const scale = signal ? resolveSecondaryAxisScale(signalsByIndex.get(index) ?? [signal], settingsKey ? axisSettings[settingsKey] : undefined) : {min: 0, max: 1, scale: false};

        // A bound read from the data is no round figure, and the top one stands under the chart's round buttons: blank, as on
        // the money axes (`valueAxisTicks`). A bound the user typed keeps its label.
        const typed = settingsKey !== null && axisSettings[settingsKey]?.mode === 'custom';
        const bounds = {min: active ? scale.min : 0, max: active ? scale.max : 1};
        const ticks = typed || bounds.min === bounds.max ? {bounds, formatter: formatSecondaryTick} : hideRawEdgeLabels(bounds, formatSecondaryTick);

        axes.push({
            type: 'value',
            gridIndex,
            name: active && showAxes ? label : '',
            nameLocation: 'start' as const,
            nameGap: 5,
            nameTextStyle: {
                color,
                fontSize: 9,
                fontWeight: 'bold',
                // Under its own figures, right of the axis: centred on it, the name fell on the last date.
                align: 'left',
                padding: [0, 0, 0, 4],
            },
            nameTruncate: {maxWidth: SECONDARY_AXIS_STEP_PX - 6, ellipsis: '…'},
            show: active && showAxes,
            position: 'right' as const,
            offset: (index - 1) * SECONDARY_AXIS_STEP_PX,
            ...ticks.bounds,
            axisLine: {
                show: active && showAxes,
                lineStyle: {color},
            },
            axisTick: {show: active && showAxes},
            axisLabel: {
                show: active && showAxes,
                color,
                fontSize: 10,
                formatter: ticks.formatter,
            },
            splitLine: {show: false},
            scale: scale.scale,
        });
    }

    return {
        axes,
        hasSecondary: signalByIndex.has(1),
        hasTertiary: signalByIndex.has(2),
        extraAxesCount: activeIndexes.length,
        nextAxisIndex: axes.length + 1,
    };
}

// =============================================================================
// Overlay signal series builder
// =============================================================================

/**
 * Build ECharts series for all overlay signals.
 * Returns an array of series configs ready to push into the main series array.
 *
 * @param overlaySignals - Array of rendered signals
 * @param dates - Array of date strings (x-axis categories)
 * @param dark - Whether dark mode is active
 * @param xAxisIndex - Which x-axis to bindto (default: 0)
 */
export function buildOverlaySignalSeries(overlaySignals: RenderedSignal[], dates: string[], dark: boolean, xAxisIndex: number = 0): any[] {
    const series: any[] = [];

    if (!overlaySignals || overlaySignals.length === 0) return series;

    for (const signal of overlaySignals) {
        if (!signal.data.length) continue;

        const sType = signal.seriesType ?? 'line';
        const signalLookup = new Map(signal.data.map((point) => [point.date, point.missing ? null : point.value]));
        const signalSeriesData: any[] = dates.map((date) => signalLookup.get(date) ?? null);

        if (sType === 'band' && signal.bandData) {
            const bandSeries = buildBandSeries(signal, dates, dark);
            for (const bs of bandSeries) {
                bs.xAxisIndex = xAxisIndex;
            }
            series.push(...bandSeries);
            continue;
        }

        if (sType === 'bar') {
            const barS = buildBarSeries(signal, signalSeriesData, dark);
            barS.xAxisIndex = xAxisIndex;
            series.push(barS);
            continue;
        }

        // LINE series
        const overlaySeries: any = {
            type: 'line',
            name: signal.label,
            data: signalSeriesData,
            connectNulls: signal.connectNulls ?? true,
            smooth: false,
            symbol: 'none',
            showSymbol: false,
            sampling: 'lttb',
            xAxisIndex,
            yAxisIndex: signal.yAxisIndex ?? 0,
            lineStyle: {color: signal.color, width: signal.lineWidth, type: signal.lineType, opacity: signal.opacity ?? 1},
            itemStyle: {color: signal.color, opacity: signal.opacity ?? 1},
            ...(sType === 'area'
                ? {
                      areaStyle: {
                          color: toRgba(signal.color, signal.fillOpacity ?? 0.2),
                          origin: 0,
                      },
                  }
                : {}),
            emphasis: {focus: 'none'},
            z: sType === 'area' || (signal.opacity != null && signal.opacity < 1) ? 0 : 1,
            ...buildSignalReferencePrimitives(signal, dark),
        };

        // Marker points (start/end arrows)
        if ((signal.markerStart || signal.markerEnd) && signalSeriesData.length > 0) {
            const markData: any[] = [];

            if (signal.markerStart) {
                for (let i = 0; i < signalSeriesData.length; i++) {
                    if (signalSeriesData[i] !== null && signalSeriesData[i] !== undefined) {
                        markData.push({
                            coord: [dates[i], signalSeriesData[i]],
                            symbol: signal.markerStart,
                            symbolSize: Math.max(signal.lineWidth * 3, 8),
                            symbolRotate: 0,
                            itemStyle: {color: signal.color},
                        });
                        break;
                    }
                }
            }
            if (signal.markerEnd) {
                for (let i = signalSeriesData.length - 1; i >= 0; i--) {
                    if (signalSeriesData[i] !== null && signalSeriesData[i] !== undefined) {
                        markData.push({
                            coord: [dates[i], signalSeriesData[i]],
                            symbol: signal.markerEnd,
                            symbolSize: Math.max(signal.lineWidth * 3, 8),
                            symbolRotate: 0,
                            itemStyle: {color: signal.color},
                        });
                        break;
                    }
                }
            }
            if (markData.length > 0) {
                overlaySeries.markPoint = {data: markData, label: {show: false}, animation: false};
            }
        }

        series.push(overlaySeries);
    }

    return series;
}

// =============================================================================
// DataZoom config
// =============================================================================

/**
 * Build inside-type dataZoom config for synchronised zoom across multiple x-axes.
 *
 * moveOnMouseMove drives DESKTOP mouse-drag pan only — this is safe unconditionally
 * (genuine mouse pointer events never compete with native page scroll, since desktop
 * page-scroll uses the wheel, handled independently via zoomOnMouseWheel above).
 *
 * Touch-drag pan is intentionally NOT enabled here (moveOnMouseMove also nominally
 * covers touch, but per zrender's HandlerProxy.js, touch-sourced pointer movement is
 * unreliable for RoamController-driven pan on modern mobile browsers — verified while
 * building the treemap's zoom guard, see echartsTreemapZoomGuard.ts's doc comment).
 * Mobile pan is instead provided by attachDataZoomTouchPan()'s manual two-finger
 * bridge (one finger is ALWAYS reserved for native page scroll, never intercepted —
 * same "two fingers, not one" rationale as the treemap's touch-pan bridge).
 */
export const INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG = {
    zoomOnMouseWheel: true,
    moveOnMouseMove: true,
    moveOnMouseWheel: false,
    preventDefaultMouseMove: false,
};

export function buildDataZoom(xAxisIndices: number[]): any[] {
    return [
        {
            type: 'inside',
            xAxisIndex: xAxisIndices,
            filterMode: 'filter',
            ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG,
        },
    ];
}

/**
 * The inside zoom of a chart with a value on each axis (the moving risk/return chart): the x component first, then the y
 * one. Unlike {@link buildDataZoom} it hides nothing: `filterMode: 'none'` keeps a path whose end is out of view.
 *
 * `dragToPan`: whether dragging with one pointer moves the view. Not on a touch screen, where the one finger that scrolls
 * the page would drag the chart along; two fingers move it there (`attachDataZoomTouchPan`, `{axes: 'xy'}`).
 */
export function buildXYDataZoom(dragToPan: boolean) {
    const inside = {type: 'inside' as const, filterMode: 'none' as const, ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG, moveOnMouseMove: dragToPan};
    return [
        {...inside, xAxisIndex: [0]},
        {...inside, yAxisIndex: [0]},
    ];
}

/**
 * Read the current dataZoom window (start/end percentages, 0-100) from a chart's
 * first dataZoom component. Returns null if the chart has no dataZoom configured yet
 * (e.g. called before the first `setOption`).
 *
 * Shared by echartsDataZoomTouchPan.ts (touch-drag pan) and any cross-chart dataZoom
 * sync bridge (e.g. linked time-series chart ↔ timeline chart zoom/pan sync) so both
 * read/compare the SAME percentage-based window representation.
 */
export function getChartZoomWindow(chart: ECharts): {start: number; end: number} | null {
    const opt = chart.getOption() as {dataZoom?: Array<{start?: number; end?: number}>};
    const dz = opt?.dataZoom?.[0];
    if (!dz) return null;
    return {start: dz.start ?? 0, end: dz.end ?? 100};
}

/** A dataZoom window expressed as start/end percentages of the axis. */
export interface ZoomPercent {
    start: number;
    end: number;
}

/**
 * Read a raw dataZoom `{start, end}` (whatever ECharts stored) into a clean
 * percentage window: a non-number start defaults to 0, a non-number end to 100,
 * and both are clamped into `[0, 100]`.
 */
export function readZoomPercent(zoom: {start?: unknown; end?: unknown} | null | undefined): ZoomPercent {
    const start = typeof zoom?.start === 'number' ? zoom.start : 0;
    const end = typeof zoom?.end === 'number' ? zoom.end : 100;
    return {
        start: Math.min(100, Math.max(0, start)),
        end: Math.min(100, Math.max(0, end)),
    };
}

/** The window a chart shows, in percent: the whole axis while there is no chart, no dataZoom or nothing to read. */
export function zoomPercentOf(chart: ECharts | null | undefined): ZoomPercent {
    try {
        return readZoomPercent(chart ? getChartZoomWindow(chart) : null);
    } catch {
        return readZoomPercent(null);
    }
}

// =============================================================================
// Grid right margin helper
// =============================================================================

/**
 * Compute right margin based on how many extra y-axes are visible.
 */
export function computeRightMargin(extraAxesCount: number): number {
    return extraAxesCount > 0 ? 60 + (extraAxesCount - 1) * SECONDARY_AXIS_STEP_PX : 12;
}
