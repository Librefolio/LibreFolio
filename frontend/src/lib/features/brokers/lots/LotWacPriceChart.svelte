<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildDataZoom} from '$lib/components/charts/chartCoreHelpers';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import {cascadeResolution, chooseInitialResolution, computeDensity, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
    import {attachDataZoomSync, type DataZoomSyncHandle} from '$lib/components/charts/echartsDataZoomSync';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {buildGridColors, buildTooltipTheme, scheduleFirstRenderStabilityFix, setupTooltipAutoHide, tooltipPositionSide} from '$lib/components/charts/echartsTooltipHelpers';
    import type {BrokerLike} from '$lib/utils/broker/brokerColors';
    import {isLotIncomeKind} from './lotComparisonChartHelpers';
    import {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {safeDecimal} from '$lib/types';
    import {formatPercent as sharedFormatPercent} from '$lib/utils/core/formatPercent';
    import {formatAxisNumber as sharedFormatAxisNumber, normalizeZero, resolveBrokerName} from './lotChartShared';
    import {
        applyLotEvent,
        cloneLotEventState,
        computeLineBucketCounts as computeLineBucketCountsShared,
        computeVisibleLogicalRange,
        eventKey,
        eventTimelineOrder as eventTimelineOrderShared,
        marketPriceLine,
        orderDateBounds,
        padDateBoundsForBubbles,
        readZoomPercent,
        resolveQbqScale,
        scaleUnitPrice as scaleUnitPriceShared,
        sortDates,
    } from './lotWacPriceChartHelpers';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {expandAtDays, lotWitnessDays, withBucketEnds} from './lotStepRows';
    import {paramsAtDay} from '$lib/components/charts/stepTooltip';
    import {dayOfAxisValue} from '$lib/utils/stepSeries';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {applyLineShape, drawsSteps} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
    import {buildLotWacChartData} from './lotWacChartData';
    import type {BrokerWACHistoryPoint, CumulativeWACHistoryPoint, DisplayMode, EventMarkerDatum, EventStateSnapshot, LotSummarySchema, LotTimelineEventSchema, MarketPriceHistoryPoint, MarketPriceLookupPoint, ValueKey} from './lotWacChartData';
    import {buildLotWacLabels} from './lotWacLabels';
    import {buildLotBubblePoints, buildLotBubbleSeries, buildLotBubbleTooltip, buildRenderableLotBubbles, type LotBubbleView} from './lotWacBubbles';
    import {attachIncomeMarkers, buildLotWacSeries, collectLegendNames, computeLotWacYBounds, type LotWacSeriesView} from './lotWacSeries';
    import {buildAxisTooltip, buildIncomeEventTooltip, buildMarkerTooltip, type LotIncomeEvent, type LotWacTooltipView} from './lotWacTooltips';

    // Fixed (non-containLabel) grid bounds shared byte-for-byte with LotGanttChart.svelte so the
    // two charts' X axes are pixel-perfect aligned regardless of how wide either chart's Y-axis
    // labels happen to be (containLabel:true would make that alignment drift with content).
    const GRID_TOP_PX = 62;
    const GRID_LEFT_PX = 56;
    const GRID_RIGHT_PX = 18;
    const GRID_BOTTOM_PX = 34;

    type ComponentProps = {
        brokerWacHistory: BrokerWACHistoryPoint[];
        cumulativeWacHistory: CumulativeWACHistoryPoint[];
        /** The asset's market price each day of the analysis, whatever lots are open (Y-30): the price line, the
         * axis dates and the bubbles' opening price. It stays with a FAILED analysis, as the average-cost lines do. */
        marketPriceHistory: MarketPriceHistoryPoint[];
        /** The days the histories cover (the analysis' `range`); null: what the steps span. The three histories above are steps (D-P4): each point holds from its `date` to its `through`. */
        range?: {start: string; end: string} | null;
        lotEvents: LotTimelineEventSchema[];
        /** Lots to overlay as per-lot performance bubbles (plan v3 round-2). Only LONG lots are drawn. */
        lots?: LotSummarySchema[];
        /** Implicit selection (plan v3 §13): empty = all visible lots; otherwise only these are highlighted. */
        selectedLotIds?: number[];
        /** Asset-linked DIVIDEND/INTEREST transactions (plan v3 §11): rendered as dashed vertical
         * markers on the date of the income transaction. */
        incomeEvents?: ReadonlyArray<LotIncomeEvent>;
        brokers: ReadonlyArray<BrokerLike>;
        currency: string;
        /** Asset quote_base_quantity (e.g. 100 for bonds priced per 100 nominal). Used to rescale the
         * per-single-unit WAC / opening_unit_price (cost ÷ raw quantity) UP to the per-quote market
         * scale that market_price_history.market_price uses, so cost lines/bubbles align with the market line.
         * Defaults to 1 (no-op for stocks). */
        quoteBaseQuantity?: number;
        xAxisRange?: {min: string; max: string} | null;
        onZoomChange?: (start: number, end: number) => void;
        externalZoomStart?: number | null;
        externalZoomEnd?: number | null;
        onRangeComputed?: (min: string, max: string) => void;
        onLoadingChange?: (loading: boolean) => void;
        /** Double-click on an event marker (BUY/SELL/TRANSFER/SPLIT/ADJUSTMENT) — plan v3 §9. */
        onEventDoubleClick?: (event: LotTimelineEventSchema) => void;
        /** Click on a performance bubble toggles that lot's selection (plan v3 §13). */
        onSelectionChange?: (ids: number[]) => void;
    };

    interface LogicalRange {
        startDate: string;
        endDate: string;
    }

    interface LotEventState {
        quantity: number | null;
        unitPrice: number | null;
    }

    let {
        brokerWacHistory: brokerWacSteps = [],
        cumulativeWacHistory: cumulativeWacSteps = [],
        marketPriceHistory: marketPriceSteps = [],
        range = null,
        lotEvents = [],
        lots = [],
        selectedLotIds = [],
        incomeEvents = [],
        brokers = [],
        currency,
        quoteBaseQuantity = 1,
        xAxisRange = null,
        onZoomChange,
        externalZoomStart = null,
        externalZoomEnd = null,
        onRangeComputed,
        onLoadingChange,
        onEventDoubleClick,
        onSelectionChange,
    }: ComponentProps = $props();

    /**
     * The three histories are steps; the chart reads points with one date each. So they become the points of their witness days
     * (`lotStepRows.ts`): the first day of every step, the last day each series holds, the ends of the range and of its weeks and months.
     */
    const seriesKey = (point: object): string => ('broker_id' in point ? String((point as {broker_id?: number | null}).broker_id) : 'total');
    const witnessDays = $derived(lotWitnessDays<BrokerWACHistoryPoint | CumulativeWACHistoryPoint | MarketPriceHistoryPoint>([brokerWacSteps, cumulativeWacSteps, marketPriceSteps], seriesKey, range, withBucketEnds(range)));
    const brokerWacHistory = $derived(expandAtDays(brokerWacSteps, seriesKey, witnessDays));
    const cumulativeWacHistory = $derived(expandAtDays(cumulativeWacSteps, seriesKey, witnessDays));
    const marketPriceHistory = $derived(expandAtDays(marketPriceSteps, seriesKey, witnessDays));

    /** The day the pointer is on, kept from ECharts' `updateAxisPointer`: the tooltip of a step line reads it. */
    let pointedDay: string | null = null;

    /** The user's line shape (FB-3); the steps themselves are the daily resolution, a coarser one joins its buckets. */
    const withLineShape = (series: echarts.SeriesOption[]): echarts.SeriesOption[] => applyLineShape(series, getGlobalLineShape(), {holdsValue: currentResolution === 'daily'});

    let displayMode = $state<DisplayMode>('absolute');
    // #3: absolute Y axis — automatic (data-fit) or anchored at 0. Mirrors the LotComparisonChart
    // value toggle and prevents the percentage-mode 0-clamp from leaking into abs on toggle-back.
    let absYFromZero = $state(false);
    let wrapperEl: HTMLDivElement | undefined = $state(undefined);
    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    // Up only while chartInstance holds a full option (the LineChart guard). init() and clear() leave a model
    // without a grid, and the lazy x-axis patch merged into it throws on `axisBuilder` in ECharts' next frame.
    let chartOptionSet = false;
    let responsiveXAxisCompact = false;
    const resizeWatcher = createResizeWatcher(() => {
        chartInstance?.resize();
        if (chartInstance) {
            const policy = buildLotXAxisPolicy();
            const wasCompact = responsiveXAxisCompact;
            responsiveXAxisCompact = policy.compact;
            if (policy.axisLabel) {
                if (chartOptionSet) chartInstance.setOption({xAxis: {splitNumber: policy.splitNumber, axisLabel: policy.axisLabel}}, {lazyUpdate: true});
            } else if (wasCompact) {
                renderChart();
            }
        }
        scheduleResolutionSync();
    });
    let darkModeObserver: MutationObserver | null = null;
    let pulseTimers: ReturnType<typeof setTimeout>[] = [];

    /** Public: briefly pulse (highlight → downplay, cycled ×3) the bubble for the given lot so clicking a
     * data-quality warning row draws the eye to the matching bubble. Scrolls the chart into view first.
     * No-op if the lot has no bubble (filtered out, or price-less with a null return). */
    export function pulseLot(lotId: number): void {
        wrapperEl?.scrollIntoView({behavior: 'smooth', block: 'nearest'});
        if (!chartInstance) return;
        const dataIndex = renderableBubbles().findIndex((entry) => entry.point.lotId === lotId);
        if (dataIndex < 0) return;
        for (const timer of pulseTimers) clearTimeout(timer);
        pulseTimers = [];
        for (let cycle = 0; cycle < 3; cycle += 1) {
            pulseTimers.push(setTimeout(() => chartInstance?.dispatchAction({type: 'highlight', seriesId: 'lot-performance-bubbles', dataIndex}), cycle * 440));
            pulseTimers.push(setTimeout(() => chartInstance?.dispatchAction({type: 'downplay', seriesId: 'lot-performance-bubbles', dataIndex}), cycle * 440 + 220));
        }
    }
    let tooltipCleanup: (() => void) | null = null;
    let dataZoomTouchPanHandle: DataZoomTouchPanHandle | null = null;
    let dataZoomSyncHandle: DataZoomSyncHandle | null = null;
    let isDark = $state(false);
    /** Bumped by the Designer Lab's colour edits (C4): the chart's roles are read again at the next draw. */
    let chartColorsRevision = $state(0);
    /** The neutrals of the chart (B4), read on its own element: again when the theme or a Lab colour changes. */
    let neutrals = $derived.by(() => {
        void chartColorsRevision;
        return chartNeutrals(isDark, chartContainer);
    });
    let needsInitialLayoutStabilityPass = false;
    let currentResolution: ChartResolution = $state('daily');
    let shouldPickInitialResolution = true;
    let resolutionDebounceTimer: ReturnType<typeof setTimeout> | null = null;
    let dataZoomResolutionCleanup: (() => void) | null = null;
    let lastResolutionInputRefs: [BrokerWACHistoryPoint[], CumulativeWACHistoryPoint[], MarketPriceHistoryPoint[]] | null = null;

    /** Local name for this chart's numeric unwrap. Delegates to the shared
     *  `safeDecimal`: the body used to be copied five times, and two of those
     *  copies went through `safeString`, which answers `null` for a value that
     *  is already a number. */
    const parseNumber = (value: unknown): number | null => safeDecimal(value);

    /** Figures follow the interface locale (M-18): the shared formatter's default,
     *  so it is called with no locale argument. */
    const formatAxisNumber = (value: number): string => sharedFormatAxisNumber(value);

    /** The market price line (Y-30): the backend's lot-independent series, one point a date, in date order. */
    const marketLine = $derived(marketPriceLine(marketPriceHistory));

    const lineSeriesDates = $derived.by(() => {
        const dateSet = new Set<string>();
        for (const point of brokerWacHistory) dateSet.add(point.date);
        for (const point of cumulativeWacHistory) dateSet.add(point.date);
        for (const point of marketLine) dateSet.add(point.date);
        return Array.from(dateSet).sort(sortDates);
    });

    /** Positive quote_base_quantity scale factor (1 for stocks, e.g. 100 for bonds priced per 100
     * nominal). */
    const qbqScale = $derived(resolveQbqScale(quoteBaseQuantity));

    /** Rescale a per-single-unit price up to the per-quote_base_quantity market scale that
     * market_price_history.market_price uses (see {@link scaleUnitPriceShared}); binds the reactive qbqScale. */
    function scaleUnitPrice(value: number | null): number | null {
        return scaleUnitPriceShared(value, qbqScale);
    }

    const brokerName = (brokerId: number | null): string => resolveBrokerName(brokerId, brokers, {unknown: (id) => `Broker ${id}`});

    function syncTheme() {
        isDark = isDarkTheme();
    }

    function resetResolutionIfInputsChanged() {
        const refs: [BrokerWACHistoryPoint[], CumulativeWACHistoryPoint[], MarketPriceHistoryPoint[]] = [brokerWacHistory, cumulativeWacHistory, marketPriceHistory];
        if (lastResolutionInputRefs && refs.every((ref, index) => ref === lastResolutionInputRefs?.[index])) return;

        lastResolutionInputRefs = refs;
        currentResolution = 'daily';
        shouldPickInitialResolution = true;
    }

    function getFullLineRange(): LogicalRange | null {
        if (lineSeriesDates.length === 0) return null;
        return {
            startDate: lineSeriesDates[0],
            endDate: lineSeriesDates[lineSeriesDates.length - 1],
        };
    }

    function getXAxisBounds(): {min: string; max: string} | null {
        const min = xAxisRange?.min ?? groupedChartData.minDate ?? lineSeriesDates[0] ?? null;
        const max = xAxisRange?.max ?? groupedChartData.maxDate ?? lineSeriesDates[lineSeriesDates.length - 1] ?? null;
        return orderDateBounds(min, max);
    }

    /** Extend the x-domain horizontally by the largest bubble radius so lots opened on the first/last
     * date don't spill past — and get clipped at (series use clip:true) — the plot edges. Mirrors the
     * vertical bubble padding already applied to the y-axis (computeAutoYAxisBounds). The pixel radius
     * is converted into a time delta via the current plot width; because ECharts maps the padded
     * [min,max] linearly across the plot, the span cancels out and each side reserves exactly
     * maxBubbleRadius px regardless of how wide the date range is. Applied to the axis display bounds
     * only (not getXAxisBounds, which drives zoom/bucketing). No-op without bubbles or a real span. */
    function padXBoundsForBubbles(bounds: {min: string; max: string} | null): {min: string; max: string} | null {
        const maxBubbleRadius = Math.max(0, ...renderableBubbles().map((entry) => entry.radius));
        const plotWidth = Math.max(1, (chartContainer?.clientWidth ?? 640) - GRID_LEFT_PX - GRID_RIGHT_PX);
        return padDateBoundsForBubbles(bounds, maxBubbleRadius, plotWidth);
    }

    function getAxisLogicalRange(): LogicalRange | null {
        const bounds = getXAxisBounds();
        return bounds ? {startDate: bounds.min, endDate: bounds.max} : getFullLineRange();
    }

    function getPlotWidthPx(): number {
        if (!chartInstance) return 1;
        return Math.max(chartInstance.getWidth() - GRID_LEFT_PX - GRID_RIGHT_PX, 1);
    }

    function computeLineBucketCounts(range: LogicalRange): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
        return computeLineBucketCountsShared(lineSeriesDates, range);
    }

    function getZoomPercent(): {start: number; end: number} {
        if (!chartInstance) return {start: 0, end: 100};

        try {
            const option = chartInstance.getOption() as {dataZoom?: Array<{start?: number; end?: number}>};
            return readZoomPercent(option.dataZoom?.[0]);
        } catch (_) {
            return {start: 0, end: 100};
        }
    }

    function getVisibleLogicalRangeFromChart(): LogicalRange | null {
        const axisRange = getAxisLogicalRange();
        if (!axisRange) return null;
        return computeVisibleLogicalRange(axisRange, getZoomPercent());
    }

    function pickInitialResolution() {
        if (!shouldPickInitialResolution) return;
        shouldPickInitialResolution = false;

        const fullRange = getFullLineRange();
        if (!fullRange) {
            currentResolution = 'daily';
            return;
        }

        const counts = computeLineBucketCounts(fullRange);
        const plotWidthPx = getPlotWidthPx();
        currentResolution = computeDensity(counts.dailyCount, plotWidthPx) === 0 ? 'daily' : chooseInitialResolution(counts, plotWidthPx);
    }

    function syncResolutionToViewport() {
        if (!chartInstance || lineSeriesDates.length === 0) return;

        const range = getVisibleLogicalRangeFromChart() ?? getFullLineRange();
        if (!range) return;

        const counts = computeLineBucketCounts(range);
        const plotWidthPx = getPlotWidthPx();
        if (computeDensity(counts.dailyCount, plotWidthPx) === 0) return;

        const nextResolution = cascadeResolution(currentResolution, counts, plotWidthPx);
        if (nextResolution === currentResolution) return;

        currentResolution = nextResolution;
        chartInstance.dispatchAction({type: 'hideTip'});
        renderChart({animate: false});
    }

    function scheduleResolutionSync() {
        if (resolutionDebounceTimer) clearTimeout(resolutionDebounceTimer);
        resolutionDebounceTimer = setTimeout(() => {
            resolutionDebounceTimer = null;
            syncResolutionToViewport();
        }, 200);
    }

    const eventTimelineOrder = (event: LotTimelineEventSchema): number => eventTimelineOrderShared(event.kind);

    const eventStateSnapshots = $derived.by(() => {
        const stateByLot = new Map<number, LotEventState>();
        const snapshots = new Map<string, EventStateSnapshot>();
        const sortedEvents = [...lotEvents].sort((left, right) => sortDates(left.date, right.date) || eventTimelineOrder(left) - eventTimelineOrder(right) || left.transaction_id - right.transaction_id);

        for (const event of sortedEvents) {
            const before = cloneLotEventState(stateByLot.get(event.lot_id));
            const after = applyLotEvent(before, event);

            snapshots.set(eventKey(event), {
                quantityBefore: before.quantity,
                quantityAfter: after.quantity,
                unitPriceBefore: before.unitPrice,
                unitPriceAfter: after.unitPrice,
            });
            stateByLot.set(event.lot_id, after);
        }

        return snapshots;
    });

    const labels = $derived(buildLotWacLabels($_));

    const groupedChartData = $derived.by(() => buildLotWacChartData({brokerWacHistory, cumulativeWacHistory, marketLine, lotEvents, brokers, combinedName: labels.combined, brokerName, scaleUnitPrice}));

    let hasAbsoluteData = $derived(groupedChartData.hasAbsoluteData);
    let hasLotBubblePercentData = $derived(lots.some((lot) => lot.direction === 'LONG' && parseNumber(lot.total_return) != null));
    let hasPercentData = $derived(groupedChartData.hasPercentData || hasLotBubblePercentData);
    let showChart = $derived((groupedChartData.totalPointCount > 0 || (displayMode === 'percentage' && hasLotBubblePercentData)) && (displayMode === 'absolute' ? hasAbsoluteData : hasPercentData));
    /** Published as `data-price-line`: the chart draws its market price line — the condition its series is pushed on. */
    let priceLineDrawn = $derived(showChart && groupedChartData.marketPricePoints.some((point) => (displayMode === 'absolute' ? point.absolute : point.percent) != null));
    let emptyMessage = $derived.by(() => {
        if (groupedChartData.totalPointCount === 0 && !(displayMode === 'percentage' && hasLotBubblePercentData)) return labels.noData;
        if (displayMode === 'absolute' && !hasAbsoluteData) return labels.noData;
        if (displayMode === 'percentage' && !hasPercentData) return labels.noData;
        return '';
    });

    let incomeMarkerEvents = $derived.by((): LotIncomeEvent[] => (incomeEvents ?? []).filter((event): event is LotIncomeEvent => isLotIncomeKind(event?.type) && !!event.date));

    /** Opening unit price (cost basis / share) per lot id — the fallback height for income "|" markers on
     * transactions-only assets that have no market price (e.g. Lonate: the buy price height). */
    const openingUnitPriceByLot = $derived.by(() => {
        const map = new Map<number, number>();
        for (const lot of lots) {
            const value = scaleUnitPrice(parseNumber(lot.opening_unit_price));
            if (value != null) map.set(lot.lot_id, value);
        }
        return map;
    });

    function tooltipView(): LotWacTooltipView {
        return {t: $_, labels, currency, isDark, displayMode, brokerName, scaleUnitPrice, eventStateSnapshots};
    }

    const lotSelectionSet = $derived.by(() => new Set(selectedLotIds));

    /** Sorted, non-null market prices for at-or-before lookups (bubble opening price). */
    const priceLookupPoints = $derived.by<MarketPriceLookupPoint[]>(() => marketLine.flatMap((point) => (point.value == null ? [] : [{date: point.date, absolute: point.value, percent: null}])));

    const lotBubblePoints = $derived.by(() => buildLotBubblePoints({lots, priceLookupPoints, selectedLotIds: lotSelectionSet, brokers, brokerName, isDark}));

    function renderableBubbles() {
        return buildRenderableLotBubbles(lotBubblePoints, displayMode, scaleUnitPrice);
    }

    function bubbleView(): LotBubbleView {
        return {labels, currency, isDark, neutrals, selectable: !!onSelectionChange, bubbleTooltip: (point) => buildLotBubbleTooltip(point, bubbleView())};
    }

    function seriesView(): LotWacSeriesView {
        return {
            displayMode,
            data: groupedChartData,
            labels,
            isDark,
            neutrals,
            brokers,
            resolution: currentResolution,
            incomeMarkerEvents,
            priceLookupPoints,
            openingUnitPriceByLot,
            markerTooltip: (datum) => buildMarkerTooltip(datum, tooltipView()),
            incomeTooltip: (event) => buildIncomeEventTooltip(event, tooltipView()),
            bubbleSeries: () => buildLotBubbleSeries(renderableBubbles(), bubbleView()),
        };
    }

    function computeAutoYAxisBounds(valueKey: ValueKey): {min: number; max: number} | null {
        return computeLotWacYBounds({
            data: groupedChartData,
            valueKey,
            resolution: currentResolution,
            bubbles: renderableBubbles(),
            includeZero: valueKey === 'percent' || absYFromZero,
            plotHeight: Math.max(1, (chartContainer?.clientHeight ?? 288) - GRID_TOP_PX - GRID_BOTTOM_PX),
        });
    }

    function buildOption(): echarts.EChartsOption {
        const theme = buildTooltipTheme(isDark);
        const gridColors = buildGridColors(isDark);
        const view = seriesView();
        const series = attachIncomeMarkers(buildLotWacSeries(view), view);
        const rawXBounds = getXAxisBounds();
        const xAxisBounds = padXBoundsForBubbles(rawXBounds);
        // Build the axis policy from the *raw* bounds, so the horizontal bubble padding can't nudge an
        // edge across a year boundary and add the year to the edge labels.
        const xAxisPolicy = buildLotXAxisPolicy(rawXBounds);
        responsiveXAxisCompact = xAxisPolicy.compact;
        const autoYBounds = computeAutoYAxisBounds(displayMode === 'absolute' ? 'absolute' : 'percent');
        const yAxisMin = displayMode === 'percentage' ? (autoYBounds ? Math.min(0, autoYBounds.min) : (value: {min: number}) => Math.min(0, value.min)) : absYFromZero ? 0 : ((autoYBounds?.min ?? null) as unknown as number);
        const yAxisMax = displayMode === 'percentage' ? (autoYBounds ? Math.max(0, autoYBounds.max) : (value: {max: number}) => Math.max(0, value.max)) : ((autoYBounds?.max ?? null) as unknown as number);

        // In percentage mode, emphasise the 0% baseline so gains/losses read against a clear zero.
        if (displayMode === 'percentage') {
            series.push({
                name: '__zero-baseline',
                type: 'line',
                data: [],
                silent: true,
                markLine: {
                    silent: true,
                    symbol: 'none',
                    animation: false,
                    label: {show: false},
                    lineStyle: {color: neutrals.lots.wacZeroLine, width: 1.5, type: 'solid'},
                    data: [{yAxis: 0}],
                },
                z: 0,
                zlevel: 0,
            } as echarts.SeriesOption);
        }

        return {
            ...CHART_ANIMATION_CONFIG,
            grid: {
                top: GRID_TOP_PX,
                right: GRID_RIGHT_PX,
                bottom: GRID_BOTTOM_PX,
                left: GRID_LEFT_PX,
                containLabel: false,
            },
            legend: {
                type: 'scroll',
                data: collectLegendNames(series),
                top: 4,
                left: 'center',
                right: 8,
                itemWidth: 10,
                itemHeight: 10,
                itemGap: 12,
                pageIconColor: gridColors.textColor,
                pageTextStyle: {
                    color: gridColors.textColor,
                },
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
                    // The pointer's own day, which the tooltip of a step line reads (`pointedDay`).
                    snap: false,
                    lineStyle: {
                        color: gridColors.gridColor,
                        width: 1,
                    },
                },
                formatter: (params: any) => {
                    if (!Array.isArray(params)) return buildAxisTooltip([params], tooltipView());
                    // The steps themselves: each line says what it says on the pointed day, not at the drawn point nearest to it. The event markers are not lines.
                    const day = drawsSteps(getGlobalLineShape(), currentResolution === 'daily') ? pointedDay : null;
                    const lines = params.filter((param) => param?.seriesType === 'line');
                    const others = params.filter((param) => param?.seriesType !== 'line');
                    return buildAxisTooltip([...paramsAtDay(lines, day, series as Array<{id?: unknown; data?: unknown}>), ...others], tooltipView());
                },
            },
            xAxis: {
                type: 'time',
                axisPointer: {snap: false},
                ...(xAxisBounds ? {min: xAxisBounds.min, max: xAxisBounds.max} : {}),
                ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                axisLine: {
                    lineStyle: {color: gridColors.gridColor},
                },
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
                scale: true,
                // Always set min/max explicitly: setOption merges yAxis, so omitting them lets the
                // percentage-mode 0-clamp persist into absolute mode (user report). Runtime null =
                // "auto" (ECharts clears the merged bound); cast keeps TS happy without changing it.
                min: yAxisMin,
                max: yAxisMax,
                axisLine: {show: false},
                axisTick: {show: false},
                splitLine: {
                    lineStyle: {
                        color: gridColors.gridColor,
                    },
                },
                axisLabel: {
                    color: gridColors.textColor,
                    formatter: (value: number) => (displayMode === 'absolute' ? formatAxisNumber(value) : sharedFormatPercent(normalizeZero(value), {digits: 0, signed: false})),
                },
            },
            series: withLineShape(series),
            // Preserve the shared zoom window across re-renders: setOption otherwise resets
            // dataZoom to 0-100 on every data/label change, silently desyncing this chart from
            // the Gantt (whose window stayed put). Applying the external window here keeps the
            // x-axis in sync; setOption does not re-emit a 'dataZoom' event, so no ping-pong.
            dataZoom: applySharedZoomWindow(buildDataZoom([0])),
        };
    }

    function buildLotXAxisPolicy(range: {min: number | string; max: number | string} | null = getXAxisBounds()): ReturnType<typeof buildResponsiveXAxisPolicy> {
        return buildResponsiveXAxisPolicy({
            width: chartContainer?.clientWidth ?? 0,
            values: range ? [range.min, range.max] : [],
            locale: uiLocale(),
            axisType: 'time',
            horizontalPadding: 42,
        });
    }

    function applySharedZoomWindow<T extends {start?: number; end?: number}>(zooms: T[]): T[] {
        if (externalZoomStart == null || externalZoomEnd == null) return zooms;
        return zooms.map((zoom) => ({...zoom, start: externalZoomStart as number, end: externalZoomEnd as number}));
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function renderChart(opts?: {animate?: boolean}) {
        if (!chartContainer) return;

        syncTheme();
        resetResolutionIfInputsChanged();

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            tooltipCleanup?.();
            resizeWatcher.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            dataZoomSyncHandle?.dispose();
            dataZoomSyncHandle = null;
            dataZoomResolutionCleanup?.();
            dataZoomResolutionCleanup = null;
            chartInstance.dispose();
            chartInstance = undefined;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            chartOptionSet = false;
            attachChartReady(chartInstance, chartContainer, 'lot-wac-price');
            needsInitialLayoutStabilityPass = true;
            setupResizeObserver();
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            dataZoomTouchPanHandle = attachDataZoomTouchPan(chartInstance, chartContainer);
            dataZoomSyncHandle = attachDataZoomSync(chartInstance, (start, end) => onZoomChange?.(start, end));
            const zoomInstance = chartInstance;
            const onDataZoom = () => scheduleResolutionSync();
            zoomInstance.on('dataZoom', onDataZoom);
            const onAxisPointer = (event: unknown) => {
                const value = (event as {axesInfo?: Array<{value?: unknown}>}).axesInfo?.[0]?.value;
                pointedDay = typeof value === 'number' && Number.isFinite(value) ? dayOfAxisValue(value) : null;
            };
            zoomInstance.on('updateAxisPointer', onAxisPointer);
            attachDaySnap(zoomInstance);
            dataZoomResolutionCleanup = () => {
                zoomInstance.off('dataZoom', onDataZoom);
                zoomInstance.off('updateAxisPointer', onAxisPointer);
            };
            chartInstance.on('dblclick', (params: any) => {
                const event = (params?.seriesType === 'scatter' ? (params?.data?.meta as EventMarkerDatum | undefined)?.event : undefined) ?? null;
                if (event) onEventDoubleClick?.(event);
            });
            chartInstance.on('click', (params: any) => {
                const lotBubbleId = params?.data?.lotBubbleId as number | undefined;
                if (lotBubbleId == null || !onSelectionChange) return;
                const current = new Set(selectedLotIds);
                if (current.has(lotBubbleId)) current.delete(lotBubbleId);
                else current.add(lotBubbleId);
                onSelectionChange(Array.from(current));
            });
        }

        if (!showChart) {
            currentResolution = 'daily';
            shouldPickInitialResolution = true;
            chartInstance.clear();
            chartOptionSet = false;
            return;
        }

        pickInitialResolution();

        const option = buildOption();
        if (opts?.animate === false) {
            // A selection-only change just re-tints bubbles/lines — don't replay the entry animation.
            (option as {animation?: boolean}).animation = false;
            (option as {animationDurationUpdate?: number}).animationDurationUpdate = 0;
        }
        chartInstance.setOption(option, {
            ...CHART_SET_OPTION_OPTS,
            replaceMerge: [...CHART_SET_OPTION_OPTS.replaceMerge, 'xAxis'],
        });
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
            if (resolutionDebounceTimer) clearTimeout(resolutionDebounceTimer);
            for (const timer of pulseTimers) clearTimeout(timer);
            pulseTimers = [];
            tooltipCleanup?.();
            darkModeObserver?.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            dataZoomSyncHandle?.dispose();
            dataZoomSyncHandle = null;
            dataZoomResolutionCleanup?.();
            dataZoomResolutionCleanup = null;
            chartInstance?.dispose();
        };
    });

    $effect(() => {
        if (displayMode === 'percentage' && !hasPercentData && hasAbsoluteData) {
            displayMode = 'absolute';
        }
    });

    let prevRenderDeps: unknown[] = [];
    $effect(() => {
        const renderDeps: unknown[] = [groupedChartData, displayMode, absYFromZero, currency, labels, uiLocale(), brokers, xAxisRange, eventStateSnapshots, lotBubblePoints];
        void selectedLotIds;

        // Selection-only re-renders leave every geometry input referentially identical (the $derived
        // inputs only get a new reference when their sources change) — suppress animation for those so
        // a tap doesn't replay the whole chart's entry transition (see mobile Gantt tooltip fix).
        const selectionOnly = prevRenderDeps.length > 0 && renderDeps.every((value, index) => value === prevRenderDeps[index]);
        prevRenderDeps = renderDeps;

        if (!chartContainer) return;
        tick().then(() => {
            renderChart(selectionOnly ? {animate: false} : undefined);
        });
    });

    $effect(() => {
        void groupedChartData;
        void onRangeComputed;
        void onLoadingChange;

        if (groupedChartData.minDate && groupedChartData.maxDate) {
            onRangeComputed?.(groupedChartData.minDate, groupedChartData.maxDate);
        }
        onLoadingChange?.(false);
    });

    $effect(() => {
        const start = externalZoomStart;
        const end = externalZoomEnd;
        if (start == null || end == null) return;
        dataZoomSyncHandle?.applyExternal(start, end);
        scheduleResolutionSync();
    });
</script>

<div bind:this={wrapperEl} class="rounded-lg border border-lf-subtle/80 bg-lf-panel/80 text-lf-primary p-4" data-testid="lot-wac-price-chart" data-state={showChart ? 'drawn' : 'empty'} data-price-line={priceLineDrawn ? 'drawn' : 'absent'}>
    <div class="mb-3 flex items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-lf-secondary">{labels.wac} / {labels.marketPrice}</h3>

        <div class="flex items-center gap-2">
            {#if displayMode === 'absolute'}
                <ButtonGroup label={$_('chartSettings.yAxisScale')} data-testid="lot-wac-yaxis-toggle">
                    <Button label={labels.yAuto} size="sm" compact pressed={!absYFromZero} onclick={() => (absYFromZero = false)} data-testid="lot-wac-yaxis-auto" />
                    <Button label={labels.yFromZero} size="sm" compact pressed={absYFromZero} onclick={() => (absYFromZero = true)} data-testid="lot-wac-yaxis-zero" />
                </ButtonGroup>
            {/if}

            <ButtonGroup label={$_('chart.viewGroup')}>
                <Button label={$_('chart.showAbsolute')} shortLabel={labels.abs} size="sm" compact pressed={displayMode === 'absolute'} onclick={() => (displayMode = 'absolute')} data-testid="lot-wac-toggle-absolute" />
                <Button
                    label={$_('chart.showPercentage')}
                    shortLabel={labels.pct}
                    size="sm"
                    compact
                    pressed={displayMode === 'percentage'}
                    reason={!hasPercentData ? labels.noData : undefined}
                    reasonCode="no-percent-data"
                    onclick={() => hasPercentData && (displayMode = 'percentage')}
                    data-testid="lot-wac-toggle-percentage"
                />
            </ButtonGroup>
        </div>
    </div>

    <div class="relative h-72 w-full">
        <div class="absolute left-2 top-2 z-10 pointer-events-none">
            <ResolutionBadge resolution={currentResolution} />
        </div>

        {#if emptyMessage}
            <div class="absolute inset-0 z-10 flex items-center justify-center text-center text-sm text-lf-muted">
                {emptyMessage}
            </div>
        {/if}

        <div bind:this={chartContainer} class="h-full w-full" class:invisible={!showChart}></div>
    </div>
</div>
