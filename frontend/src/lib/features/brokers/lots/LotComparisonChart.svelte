<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {CHART_ANIMATION_CONFIG} from '$lib/components/charts/echartsAnimationConfig';
    import {buildDataZoom, getChartZoomWindow} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {buildGridColors, buildTooltipTheme, scheduleFirstRenderStabilityFix, setupTooltipAutoHide, tooltipPositionSide} from '$lib/components/charts/echartsTooltipHelpers';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import {cascadeResolution, chooseInitialResolution, computeDensity, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import type {BrokerLike} from '$lib/utils/broker/brokerColors';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {resolveBrokerName} from './lotChartShared';
    import {
        aggregateReturnPoints as aggregateReturnPointsOf,
        aggregateValuePoints,
        buildBucketInfos,
        buildZoomWindowForRange as sharedBuildZoomWindowForRange,
        computeAutoYAxisRange,
        computeBucketCounts as sharedComputeBucketCounts,
        formatAxisAmount,
        formatAxisCurrency as sharedFormatAxisCurrency,
        formatAxisPercent,
        isLotIncomeKind,
        logicalRangeFromBuckets,
        parseTimeMs,
        pointKey,
        type AggregateReturnPoint,
        type AggregatedValuePoint,
        type LotValueSeriesPoint,
    } from './lotComparisonChartHelpers';
    import {groupReturnPoints, groupValuePoints, type ChartMode, type LotComparisonView, type LotIncomeEvent as ComparisonIncomeEvent, type LotReturnHistoryPoint, type LotSummarySchema, type LotValueHistoryPoint, type ReturnUnit} from './lotComparisonData';
    import {buildLotComparisonLabels, buildLotModels} from './lotComparisonLabels';
    import {AXIS_TRIGGER_ANCHOR_ID, buildPerLotHoverDotData, buildReturnSeries, buildValueSeries, emptyHoverDotsSeries, ensureAxisTriggerAnchor, lineDataPoint, LOT_INCOME_MARKER_SERIES_ID, PER_LOT_HOVER_DOTS_ID, seriesDataDateRange} from './lotComparisonSeries';
    import {buildIncomeEventTooltip, buildReturnTooltip, buildValueTooltip} from './lotComparisonTooltips';
    import {expandAtDays, lotWitnessDays, withBucketEnds} from './lotStepRows';
    import {paramsAtDay} from '$lib/components/charts/stepTooltip';
    import {dayOfAxisValue} from '$lib/utils/stepSeries';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {themed} from '$lib/theme/themePair';
    import {chartNeutrals, LOT_COMPARISON_COLORS} from '$lib/theme/chartTheme';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {applyLineShape, drawsSteps} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';

    export type LotIncomeEvent = ComparisonIncomeEvent;

    interface Props {
        selectedLots: ReadonlyArray<LotSummarySchema>;
        /** The matching method on screen (project 69): it names the realized P&L of the tooltip. */
        matchingMethod?: string;
        /** The value history as steps: each point holds from its `date` to its `through` (D-P4). */
        valueHistory: ReadonlyArray<LotValueHistoryPoint>;
        returnHistory: ReadonlyArray<LotReturnHistoryPoint>;
        /** The days the histories cover (the analysis' `range`); null: what the steps span. */
        range?: {start: string; end: string} | null;
        brokers: ReadonlyArray<BrokerLike>;
        currency: string;
        xAxisRange: {min: string; max: string} | null;
        incomeEvents?: ReadonlyArray<LotIncomeEvent>;
    }

    const LOT_COMPARISON_SET_OPTION_OPTS: {notMerge: boolean; replaceMerge: string[]} = {
        notMerge: false,
        replaceMerge: ['series', 'xAxis', 'yAxis', 'legend', 'dataZoom'],
    };

    let {selectedLots = [], valueHistory: valueSteps = [], returnHistory: returnSteps = [], range = null, brokers = [], currency, xAxisRange = null, incomeEvents = [], matchingMethod = 'FIFO'}: Props = $props();

    /**
     * The histories are steps; the chart reads points with one date each, summed and grouped by date. So they become the points of their
     * witness days (`lotStepRows.ts`): the first day of every step of every lot, the last day each lot holds, the ends of the range and of its
     * weeks and months. A lot has a point on a witness day only while it exists.
     */
    const witnessDays = $derived(lotWitnessDays<LotValueHistoryPoint | LotReturnHistoryPoint>([valueSteps, returnSteps], (point) => point.lot_id, range, withBucketEnds(range)));
    const valueHistory = $derived(expandAtDays(valueSteps, (point) => point.lot_id, witnessDays));
    const returnHistory = $derived(expandAtDays(returnSteps, (point) => point.lot_id, witnessDays));

    /** The day the pointer is on, kept from ECharts' `updateAxisPointer`: the tooltip of a step line reads it. */
    let pointedDay: string | null = null;

    let mode = $state<ChartMode>('value');
    let valueYFromZero = $state(false);
    let returnYFromZero = $state(false);
    let returnUnit = $state<ReturnUnit>('abs');
    let currentResolution: ChartResolution = $state('daily');
    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    // Up only while chartInstance holds a full option (the LineChart guard). init() and clear() leave a model
    // without a grid, and the lazy x-axis patch merged into it throws on `axisBuilder` in ECharts' next frame.
    let chartOptionSet = false;
    let responsiveXAxisCompact = false;
    let resizeAnimationFrame: number | null = null;
    let lastObservedChartSize: {width: number; height: number} | null = null;
    // The one caller that reads the entry: it thresholds sub-pixel jitter off the
    // observed content box and resizes ECharts to that exact size (rAF-coalesced),
    // rather than letting ECharts re-measure. `entry` is the forwarded first
    // ResizeObserverEntry — see createResizeWatcher.
    const resizeWatcher = createResizeWatcher((entry) => {
        if (!entry) return;

        const width = Math.round(entry.contentRect.width * 100) / 100;
        const height = Math.round(entry.contentRect.height * 100) / 100;
        if (width <= 0 || height <= 0) return;
        if (lastObservedChartSize && Math.abs(lastObservedChartSize.width - width) < 0.5 && Math.abs(lastObservedChartSize.height - height) < 0.5) return;

        lastObservedChartSize = {width, height};
        if (resizeAnimationFrame != null) return;

        resizeAnimationFrame = requestAnimationFrame(() => {
            resizeAnimationFrame = null;
            if (!chartInstance || !lastObservedChartSize) return;
            chartInstance.resize(lastObservedChartSize);
            const policy = buildLotXAxisPolicy();
            const wasCompact = responsiveXAxisCompact;
            responsiveXAxisCompact = policy.compact;
            if (policy.axisLabel) {
                if (chartOptionSet) chartInstance.setOption({xAxis: {splitNumber: policy.splitNumber, axisLabel: policy.axisLabel}}, {lazyUpdate: true});
            } else if (wasCompact) {
                renderChart();
            }
            scheduleResolutionSync();
        });
    });
    let darkModeObserver: MutationObserver | null = null;
    let tooltipCleanup: (() => void) | null = null;
    let dataZoomTouchPanHandle: DataZoomTouchPanHandle | null = null;
    let isDark = $state(false);
    /** Bumped by the Designer Lab's colour edits (C4): the chart's roles are read again at the next draw. */
    let chartColorsRevision = $state(0);
    /** The neutrals of the chart (B4), read on its own element: again when the theme or a Lab colour changes. */
    let neutrals = $derived.by(() => {
        void chartColorsRevision;
        return chartNeutrals(isDark, chartContainer);
    });
    let needsInitialLayoutStabilityPass = false;
    let lastHoverDotAxisValue: number | null = null;
    let zoomWindow = $state<{start: number; end: number} | null>(null);
    let resolutionDebounceTimer: ReturnType<typeof setTimeout> | null = null;
    let lastResolutionSourceSignature: string | null = null;

    function syncTheme() {
        if (typeof document === 'undefined') return;
        isDark = isDarkTheme();
    }
    /** Money for the absolute-return axis; masks the number under privacy, keeps the currency. */
    const formatAxisCurrency = (value: number): string => sharedFormatAxisCurrency(value, currency);

    const brokerName = (brokerId: number | null): string => resolveBrokerName(brokerId, brokers);
    function valueEstimatedLineColor(): string {
        return themed(LOT_COMPARISON_COLORS.estimatedValue, isDark);
    }

    function applyCurrentZoomWindow() {
        if (!chartInstance) return;
        const window = getChartZoomWindow(chartInstance);
        if (window) zoomWindow = window;
    }

    function resetResolutionState(): void {
        currentResolution = 'daily';
        zoomWindow = null;
    }
    /** Wrapper: counts daily/weekly/monthly buckets over the component's reactive
     *  `resolutionSourceDates`. */
    const computeBucketCounts = (startDate: string, endDate: string): {dailyCount: number; weeklyCount: number; monthlyCount: number} => sharedComputeBucketCounts(resolutionSourceDates, startDate, endDate);

    function plotWidthPx(): number {
        return chartInstance?.getWidth() ?? chartContainer?.clientWidth ?? 0;
    }

    function getLogicalRangeFromChart(): {startDate: string; endDate: string} | null {
        if (resolutionSourceDates.length === 0) return null;
        const buckets = buildBucketInfos(resolutionSourceDates, currentResolution);
        if (buckets.length === 0) return null;

        const window = chartInstance ? getChartZoomWindow(chartInstance) : zoomWindow;
        if (window) zoomWindow = window;
        return logicalRangeFromBuckets(buckets, window?.start ?? 0, window?.end ?? 100);
    }

    /** Wrapper: builds the zoom window over the component's reactive `resolutionSourceDates`. */
    const buildZoomWindowForRange = (resolution: ChartResolution, startDate: string, endDate: string): {start: number; end: number} => sharedBuildZoomWindowForRange(resolutionSourceDates, resolution, startDate, endDate);

    function syncInitialResolution(): void {
        if (currentResolution !== 'daily' || zoomWindow || resolutionSourceDates.length === 0) return;

        const startDate = resolutionSourceDates[0];
        const endDate = resolutionSourceDates[resolutionSourceDates.length - 1];
        const counts = computeBucketCounts(startDate, endDate);
        const width = plotWidthPx();
        if (computeDensity(counts.dailyCount, width) <= 0) return;

        currentResolution = chooseInitialResolution(counts, width);
    }

    function syncResolutionToViewport(): void {
        if (!chartInstance || resolutionSourceDates.length === 0) return;

        const logicalRange = getLogicalRangeFromChart();
        if (!logicalRange) return;

        const counts = computeBucketCounts(logicalRange.startDate, logicalRange.endDate);
        const width = plotWidthPx();
        if (computeDensity(counts.dailyCount, width) <= 0) return;

        const targetResolution = cascadeResolution(currentResolution, counts, width);
        if (targetResolution === currentResolution) return;

        currentResolution = targetResolution;
        zoomWindow = buildZoomWindowForRange(targetResolution, logicalRange.startDate, logicalRange.endDate);
        renderChart();
    }

    function scheduleResolutionSync(): void {
        if (resolutionDebounceTimer) clearTimeout(resolutionDebounceTimer);
        resolutionDebounceTimer = setTimeout(() => {
            resolutionDebounceTimer = null;
            syncResolutionToViewport();
        }, 200);
    }

    function handleDataZoom(): void {
        applyCurrentZoomWindow();
        scheduleResolutionSync();
    }

    const modeLabels = $derived.by(() => buildLotComparisonLabels($_, matchingMethod));

    const lotModels = $derived.by(() => buildLotModels(selectedLots, $_));

    const visibleLots = $derived.by(() => lotModels);

    const hasEstimatedAtCostLots = $derived.by(() => visibleLots.some((lot) => lot.valueSource === 'ESTIMATED_AT_COST'));

    const incomeMarkerEvents = $derived.by(() =>
        (incomeEvents ?? []).filter((event): event is LotIncomeEvent => isLotIncomeKind(event?.type) && !!event.date).sort((left, right) => left.date.localeCompare(right.date) || left.type.localeCompare(right.type) || (left.broker_id ?? -1) - (right.broker_id ?? -1)),
    );

    const valuePointsByLotId = $derived.by(() => groupValuePoints(valueHistory));

    const valuePointByLotDate = $derived.by(() => {
        const byLotDate = new Map<string, LotValueSeriesPoint>();
        for (const [lotId, points] of valuePointsByLotId.entries()) {
            for (const point of points) {
                byLotDate.set(pointKey(lotId, point.date), point);
            }
        }
        return byLotDate;
    });

    const aggregatedValuePoints = $derived.by((): AggregatedValuePoint[] =>
        aggregateValuePoints(
            visibleLots.map((lot) => lot.lotId),
            valuePointsByLotId,
        ),
    );

    const returnPointsByLotId = $derived.by(() => groupReturnPoints(returnHistory));

    const lotOpeningValueById = $derived.by(() => {
        const values = new Map<number, number>();
        for (const lot of visibleLots) {
            const firstValuePoint = valuePointsByLotId.get(lot.lotId)?.[0];
            values.set(lot.lotId, firstValuePoint?.originalCost ?? 0);
        }
        return values;
    });

    const returnAbsLotsWithData = $derived.by(() => visibleLots.filter((lot) => (valuePointsByLotId.get(lot.lotId)?.length ?? 0) > 0));

    const returnPctLotsWithData = $derived.by(() =>
        visibleLots.filter((lot) => {
            const openingValue = lotOpeningValueById.get(lot.lotId) ?? 0;
            return openingValue > 0 && (returnPointsByLotId.get(lot.lotId)?.some((point) => point.totalReturn != null) ?? false);
        }),
    );

    const returnPctUndefinedLots = $derived.by(() =>
        visibleLots.filter((lot) => {
            const hasData = (valuePointsByLotId.get(lot.lotId)?.length ?? 0) > 0 || (returnPointsByLotId.get(lot.lotId)?.length ?? 0) > 0;
            return hasData && (lotOpeningValueById.get(lot.lotId) ?? 0) <= 0;
        }),
    );

    const activeReturnLotsWithData = $derived.by(() => (returnUnit === 'pct' ? returnPctLotsWithData : returnAbsLotsWithData));

    const aggregateReturnPoints = $derived.by((): AggregateReturnPoint[] => {
        if (returnAbsLotsWithData.length < 1 && returnPctLotsWithData.length < 1) return [];
        return aggregateReturnPointsOf(
            returnAbsLotsWithData.map((lot) => lot.lotId),
            new Set(returnPctLotsWithData.map((lot) => lot.lotId)),
            valuePointsByLotId,
        );
    });

    const aggregateReturnSeriesPoints = $derived.by(() => aggregateReturnPoints.map((point) => lineDataPoint(point.date, returnUnit === 'pct' ? (point.totalReturn == null ? null : point.totalReturn * 100) : point.pnlWithIncome)).filter((point): point is LineDataPoint => point != null));

    const showAggregateReturn = $derived(activeReturnLotsWithData.length >= 1 && aggregateReturnSeriesPoints.length > 0);

    const resolutionSourceDates = $derived.by(() => {
        const dates = new Set<string>();

        if (mode === 'value') {
            for (const point of aggregatedValuePoints) dates.add(point.date);
        } else if (returnUnit === 'pct') {
            for (const point of aggregateReturnPoints) {
                if (point.totalReturn != null) dates.add(point.date);
            }
            for (const lot of returnPctLotsWithData) {
                for (const point of returnPointsByLotId.get(lot.lotId) ?? []) {
                    if (point.totalReturn != null) dates.add(point.date);
                }
            }
        } else {
            for (const point of aggregateReturnPoints) dates.add(point.date);
            for (const lot of returnAbsLotsWithData) {
                for (const point of valuePointsByLotId.get(lot.lotId) ?? []) dates.add(point.date);
            }
        }

        return Array.from(dates).sort((left, right) => left.localeCompare(right));
    });

    const resolutionSourceSignature = $derived(`${mode}|${returnUnit}|${xAxisRange?.min ?? ''}|${xAxisRange?.max ?? ''}|${resolutionSourceDates.join('|')}`);

    const emptyMessage = $derived.by(() => {
        if (selectedLots.length === 0) return modeLabels.selectLots;
        if (visibleLots.length === 0) return modeLabels.noVisibleLots;

        if (mode === 'value') {
            return aggregatedValuePoints.length > 0 ? '' : modeLabels.noData;
        }

        return activeReturnLotsWithData.length > 0 ? '' : modeLabels.noData;
    });

    const chartTitle = $derived.by(() => {
        if (mode === 'value') return modeLabels.valueTitle;
        return modeLabels.returnTitle;
    });
    /** Everything the series and the tooltips read, taken when they ask for it. */
    function chartView(): LotComparisonView {
        return {
            t: $_,
            labels: modeLabels,
            currency,
            isDark,
            mode,
            returnUnit,
            resolution: currentResolution,
            xAxisRange,
            visibleLots,
            hasEstimatedAtCostLots,
            incomeMarkerEvents,
            valuePointsByLotId,
            valuePointByLotDate,
            returnPointsByLotId,
            lotOpeningValueById,
            activeReturnLotsWithData,
            returnPctUndefinedLots,
            aggregatedValuePoints,
            aggregateReturnPoints,
            aggregateReturnSeriesPoints,
            showAggregateReturn,
            brokerName,
            incomeTooltip: (event) => buildIncomeEventTooltip(event, chartView()),
        };
    }

    /** The user's line shape (FB-3); the steps themselves are the daily resolution, a coarser one joins its buckets. */
    function withLineShape(series: echarts.SeriesOption[]): echarts.SeriesOption[] {
        return applyLineShape(series, getGlobalLineShape(), {holdsValue: currentResolution === 'daily'});
    }

    const plottedBaseSeries = $derived.by(() => ensureAxisTriggerAnchor(withLineShape(mode === 'value' ? buildValueSeries(chartView()) : buildReturnSeries(chartView())), xAxisRange));

    const autoYAxisRange = $derived.by(() => computeAutoYAxisRange(plottedBaseSeries));

    function updateHoverDots(axisValueMs: number | null): void {
        if (!chartInstance) return;
        if (axisValueMs === lastHoverDotAxisValue) return;
        lastHoverDotAxisValue = axisValueMs;
        const data = axisValueMs == null ? [] : buildPerLotHoverDotData(axisValueMs, chartView());
        chartInstance.setOption({series: [{id: PER_LOT_HOVER_DOTS_ID, data}]});
    }

    function handleUpdateAxisPointer(event: any): void {
        const axesInfo = Array.isArray(event?.axesInfo) ? event.axesInfo : [];
        const xInfo = axesInfo.find((info: any) => info?.axisDim === 'x');
        const rawValue = xInfo?.value;
        const axisValueMs = typeof rawValue === 'number' ? rawValue : parseTimeMs(rawValue);
        pointedDay = axisValueMs === null || !Number.isFinite(axisValueMs) ? null : dayOfAxisValue(axisValueMs);
        updateHoverDots(axisValueMs);
    }

    function handleChartGlobalOut(): void {
        updateHoverDots(null);
    }

    function buildOption(): echarts.EChartsOption | null {
        if (emptyMessage) return null;
        syncInitialResolution();

        const theme = buildTooltipTheme(isDark);
        const gridColors = buildGridColors(isDark);
        const baseSeries = plottedBaseSeries;
        const legendData = baseSeries.map((item) => (item as {name?: unknown}).name).filter((name): name is string => typeof name === 'string' && name !== AXIS_TRIGGER_ANCHOR_ID && name !== PER_LOT_HOVER_DOTS_ID && name !== LOT_INCOME_MARKER_SERIES_ID);
        const axisFallbackRange = seriesDataDateRange(baseSeries);
        const axisDateRange = xAxisRange ?? (axisFallbackRange ? {min: axisFallbackRange[0], max: axisFallbackRange[1]} : null);
        const xAxisPolicy = buildLotXAxisPolicy(axisDateRange);
        responsiveXAxisCompact = xAxisPolicy.compact;
        return {
            ...CHART_ANIMATION_CONFIG,
            // With `containLabel: true`, `left` is only the empty inset BEFORE the y labels
            // (ECharts adds the label width itself). 24 px left a visible empty strip on a phone
            // (developer review, 2026-09-29): 10 px keeps the labels off the card edge. `right` holds
            // half the widest time label past the last tick (plan 52): a px base does not follow the
            // width, so the resize leaves it alone.
            grid: {
                top: 62,
                right: timeAxisGridRight({
                    width: chartContainer?.clientWidth ?? 0,
                    values: axisDateRange ? [axisDateRange.min, axisDateRange.max] : [],
                    locale: uiLocale(),
                    base: 18,
                    measure: axisLabelMeasure(chartInstance, 12),
                }),
                bottom: 34,
                left: 10,
                containLabel: true,
            },
            legend: {
                show: true,
                type: 'scroll',
                data: legendData,
                top: 4,
                left: 'center',
                right: 8,
                itemWidth: 10,
                itemHeight: 10,
                itemGap: 12,
                pageIconColor: gridColors.textColor,
                pageTextStyle: {color: gridColors.textColor},
                textStyle: {
                    color: gridColors.textColor,
                    fontSize: 11,
                },
            },
            tooltip: {
                trigger: 'axis',
                position: tooltipPositionSide,
                backgroundColor: theme.bg,
                borderColor: theme.border,
                textStyle: {color: theme.textColor},
                axisPointer: {
                    type: 'line',
                    snap: false,
                    lineStyle: {color: gridColors.gridColor, width: 1},
                },
                formatter: (params: any) => {
                    // The steps themselves: each line says what it says on the pointed day, not at the drawn point nearest to it.
                    const items = Array.isArray(params) ? paramsAtDay(params, drawsSteps(getGlobalLineShape(), currentResolution === 'daily') ? pointedDay : null, baseSeries as Array<{id?: unknown; data?: unknown}>) : [params];
                    if (mode === 'value') return buildValueTooltip(items, chartView());
                    return buildReturnTooltip(items, chartView());
                },
            },
            xAxis: {
                type: 'time',
                // The pointer's own day, which the tooltip of a step line reads (`pointedDay`).
                axisPointer: {snap: false},
                ...(xAxisRange ? {min: xAxisRange.min, max: xAxisRange.max} : {}),
                ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                axisLine: {lineStyle: {color: gridColors.gridColor}},
                axisTick: {show: false},
                splitLine: {show: false},
                axisLabel: {
                    color: gridColors.textColor,
                    hideOverlap: true,
                    formatter: xAxisPolicy.formatter,
                    ...(xAxisPolicy.axisLabel ?? {}),
                },
            },
            yAxis: {
                type: 'value',
                ...(mode === 'value' && valueYFromZero
                    ? {min: 0, scale: false}
                    : mode === 'return' && returnYFromZero
                      ? {min: (v: {min: number}) => Math.min(0, v.min), max: (v: {max: number}) => Math.max(0, v.max), scale: true}
                      : autoYAxisRange
                        ? {min: autoYAxisRange.min, max: autoYAxisRange.max, scale: true}
                        : {scale: true}),
                axisLine: {show: false},
                axisTick: {show: false},
                splitLine: {lineStyle: {color: gridColors.gridColor}},
                axisLabel: {
                    color: gridColors.textColor,
                    formatter: (value: number) => (mode === 'return' ? (returnUnit === 'pct' ? formatAxisPercent(value) : formatAxisCurrency(value)) : formatAxisAmount(value)),
                },
            },
            series: [...baseSeries, emptyHoverDotsSeries(neutrals.lots.markerRing)],
            dataZoom: buildDataZoom([0]).map((zoom) => (zoomWindow ? {...zoom, start: zoomWindow.start, end: zoomWindow.end} : zoom)),
        };
    }

    function buildLotXAxisPolicy(range: {min: number | string; max: number | string} | null = xAxisRange): ReturnType<typeof buildResponsiveXAxisPolicy> {
        return buildResponsiveXAxisPolicy({
            width: chartContainer?.clientWidth ?? 0,
            values: range ? [range.min, range.max] : [],
            locale: uiLocale(),
            axisType: 'time',
            horizontalPadding: 42,
        });
    }

    function resetResizeObserverState() {
        if (resizeAnimationFrame != null) {
            cancelAnimationFrame(resizeAnimationFrame);
            resizeAnimationFrame = null;
        }
        lastObservedChartSize = null;
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function renderChart() {
        if (!chartContainer) return;

        syncTheme();

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            tooltipCleanup?.();
            resizeWatcher.disconnect();
            resetResizeObserverState();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            chartInstance.off('datazoom', handleDataZoom);
            chartInstance.off('updateAxisPointer', handleUpdateAxisPointer);
            chartInstance.getZr()?.off('globalout', handleChartGlobalOut);
            chartInstance.dispose();
            chartInstance = undefined;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            chartOptionSet = false;
            attachChartReady(chartInstance, chartContainer, 'lot-comparison');
            needsInitialLayoutStabilityPass = true;
            setupResizeObserver();
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            dataZoomTouchPanHandle = attachDataZoomTouchPan(chartInstance, chartContainer);
            chartInstance.on('datazoom', handleDataZoom);
            chartInstance.on('updateAxisPointer', handleUpdateAxisPointer);
            attachDaySnap(chartInstance);
            chartInstance.getZr().on('globalout', handleChartGlobalOut);
        }

        lastHoverDotAxisValue = null;
        const option = buildOption();
        if (!option) {
            chartInstance.clear();
            chartOptionSet = false;
            return;
        }

        chartInstance.setOption(option, LOT_COMPARISON_SET_OPTION_OPTS);
        chartOptionSet = true;
        if (needsInitialLayoutStabilityPass) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }
    }

    onMount(() => {
        syncTheme();
        darkModeObserver = onThemeClassChange(() => {
            syncTheme();
            renderChart();
        });
        const chartColors = onChartColorsChange(() => {
            chartColorsRevision += 1;
            renderChart();
        });

        return () => {
            tooltipCleanup?.();
            darkModeObserver?.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            resetResizeObserverState();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            if (resolutionDebounceTimer) clearTimeout(resolutionDebounceTimer);
            resolutionDebounceTimer = null;
            chartInstance?.off('datazoom', handleDataZoom);
            chartInstance?.off('updateAxisPointer', handleUpdateAxisPointer);
            chartInstance?.getZr()?.off('globalout', handleChartGlobalOut);
            chartInstance?.dispose();
        };
    });

    $effect(() => {
        void selectedLots;
        void valueHistory;
        void returnHistory;
        void brokers;
        void currency;
        void incomeEvents;
        void mode;
        void valueYFromZero;
        void returnYFromZero;
        void returnUnit;
        void currentResolution;
        void xAxisRange;
        void lotModels;
        void visibleLots;
        void hasEstimatedAtCostLots;
        void incomeMarkerEvents;
        void valuePointsByLotId;
        void aggregatedValuePoints;
        void returnPointsByLotId;
        void lotOpeningValueById;
        void returnAbsLotsWithData;
        void returnPctLotsWithData;
        void returnPctUndefinedLots;
        void activeReturnLotsWithData;
        void aggregateReturnPoints;
        void aggregateReturnSeriesPoints;
        void showAggregateReturn;
        void plottedBaseSeries;
        void autoYAxisRange;
        void resolutionSourceDates;
        void resolutionSourceSignature;
        void emptyMessage;
        void uiLocale();
        // ECharts calls the axis formatters outside this effect, so the privacy flag they read
        // is not tracked there: read it here, or toggling privacy leaves the axis as it was.
        void isPrivacyEnabled();

        if (resolutionSourceSignature !== lastResolutionSourceSignature) {
            lastResolutionSourceSignature = resolutionSourceSignature;
            resetResolutionState();
        }

        if (!chartContainer) return;

        tick().then(() => {
            renderChart();
        });
    });
</script>

<div class="flex w-full flex-col gap-3 rounded-xl border border-lf-subtle bg-lf-card text-lf-primary p-4 shadow-sm shadow-lf-shadow-card" data-testid="lot-comparison-chart">
    <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-lf-secondary">
            {chartTitle}
        </h3>

        <div class="ml-auto flex w-full flex-col items-end gap-2 sm:w-auto sm:flex-row sm:flex-wrap sm:items-center">
            <div class="order-last flex flex-wrap items-center justify-end gap-2 sm:order-none">
                {#if mode === 'value'}
                    <ButtonGroup label={$_('chartSettings.yAxisScale')} data-testid="lot-comparison-value-yaxis-toggle">
                        <Button label={modeLabels.yAuto} size="sm" compact pressed={!valueYFromZero} onclick={() => (valueYFromZero = false)} data-testid="lot-comparison-value-yaxis-auto" />
                        <Button label={modeLabels.yFromZero} size="sm" compact pressed={valueYFromZero} onclick={() => (valueYFromZero = true)} data-testid="lot-comparison-value-yaxis-zero" />
                    </ButtonGroup>
                {:else}
                    <ButtonGroup label={$_('chart.viewGroup')} data-testid="lot-comparison-return-abs-pct-toggle">
                        <Button label={$_('chart.showAbsolute')} shortLabel={modeLabels.returnUnitAbs} size="sm" compact pressed={returnUnit === 'abs'} onclick={() => (returnUnit = 'abs')} data-testid="lot-comparison-return-abs" />
                        <Button label={$_('chart.showPercentage')} shortLabel={modeLabels.returnUnitPercent} size="sm" compact pressed={returnUnit === 'pct'} onclick={() => (returnUnit = 'pct')} data-testid="lot-comparison-return-pct" />
                    </ButtonGroup>

                    <ButtonGroup label={$_('chartSettings.yAxisScale')} data-testid="lot-comparison-return-yaxis-toggle">
                        <Button label={modeLabels.yAuto} size="sm" compact pressed={!returnYFromZero} onclick={() => (returnYFromZero = false)} data-testid="lot-comparison-return-yaxis-auto" />
                        <Button label={modeLabels.yFromZero} size="sm" compact pressed={returnYFromZero} onclick={() => (returnYFromZero = true)} data-testid="lot-comparison-return-yaxis-zero" />
                    </ButtonGroup>
                {/if}
            </div>

            <ButtonGroup label={$_('brokers.lots.modeGroup')} class="order-first sm:order-none" data-testid="lot-comparison-mode-toggle">
                <Button label={modeLabels.value} size="sm" compact pressed={mode === 'value'} onclick={() => (mode = 'value')} data-testid="lot-comparison-mode-value" />
                <Button label={modeLabels.return} size="sm" compact pressed={mode === 'return'} onclick={() => (mode = 'return')} data-testid="lot-comparison-mode-return" />
            </ButtonGroup>
        </div>
    </div>

    {#if selectedLots.length === 0}
        <div class="flex h-80 items-center justify-center rounded-lg border border-dashed border-lf-subtle px-6 text-center text-sm text-lf-muted" data-testid="lot-comparison-empty">
            {modeLabels.selectLots}
        </div>
    {:else}
        <div class="relative h-80 w-full">
            <div class="pointer-events-none absolute left-2 top-2 z-10">
                <ResolutionBadge resolution={currentResolution} />
            </div>
            {#if emptyMessage}
                <div class="absolute inset-0 z-10 flex items-center justify-center text-center text-sm text-lf-muted">
                    {emptyMessage}
                </div>
            {/if}

            <div bind:this={chartContainer} class="h-full w-full" class:invisible={!!emptyMessage} data-testid="lot-comparison-echart"></div>
        </div>
        {#if mode === 'value' && hasEstimatedAtCostLots}
            <p class="flex items-center gap-2 text-[11px] text-lf-muted" data-testid="lot-comparison-estimated-at-cost-legend">
                <span class="h-0 w-8 border-t border-dashed" style:border-color={valueEstimatedLineColor()} data-testid="lot-comparison-estimated-at-cost-swatch"></span>
                <span>{modeLabels.estimatedAtCostLegend}</span>
            </p>
        {/if}
    {/if}
</div>
