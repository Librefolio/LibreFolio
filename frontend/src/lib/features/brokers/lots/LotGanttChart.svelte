<script lang="ts">
    import {tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {_ as t} from '$lib/i18n';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildDataZoom} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomSync, type DataZoomSyncHandle} from '$lib/components/charts/echartsDataZoomSync';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {buildGridColors, buildTooltipTheme, setupTooltipAutoHide, tooltipPositionAboveFinger} from '$lib/components/charts/echartsTooltipHelpers';
    import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
    import {type BrokerLike} from '$lib/utils/broker/brokerColors';
    import {lotStateColor} from './lotStateVisual';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
    import {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {resolveBrokerName} from './lotChartShared';
    import {applySharedZoomWindow as sharedApplyZoomWindow} from './lotGanttChartHelpers';
    import {
        buildGanttLotModels,
        buildRenderedLanes,
        buildSegmentModels,
        computeAxisRange,
        DAY_MS,
        LANE_ROW_HEIGHT,
        type EventMarkerDatum,
        type GanttSegmentSchema,
        type LaneHighlightDatum,
        type LotModel,
        type LotSummarySchema,
        type LotTimelineEventSchema,
        type RenderedLane,
        type RenderedSegment,
        type SegmentDatum,
    } from './lotGanttData';
    import {resolveQbqScale, scaleUnitPrice} from './lotWacPriceChartHelpers';
    import {buildExplicitEventMarkers, buildInferredEventMarkers} from './lotGanttMarkers';
    import {computeMarkerOverlayRects, computeOverlayRects, type MarkerOverlayRect, type OverlayRect} from './lotGanttOverlays';
    import {buildEventMarkerSeries, buildLaneHighlightSeries, buildSegmentSeries, type LotGanttRenderView} from './lotGanttSeries';
    import {buildMarkerTooltip, buildSegmentTooltip, lotLabel as lotLabelText, markerTooltipBlocks, type LotGanttTooltipView, type Translate} from './lotGanttTooltips';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';

    interface Props {
        lots: ReadonlyArray<LotSummarySchema>;
        segments: ReadonlyArray<GanttSegmentSchema>;
        events?: ReadonlyArray<LotTimelineEventSchema>;
        brokers: ReadonlyArray<BrokerLike>;
        currency: string;
        /** Asset quote_base_quantity (e.g. 100 for bonds priced per 100 nominal): unit prices arrive per single
         * unit and are written per this many, as the price chart's axis reads them. */
        quoteBaseQuantity?: number;
        selectedLotIds?: number[];
        onSelectionChange?: (lotIds: number[]) => void;
        xAxisRange?: {min: string; max: string} | null;
        onZoomChange?: (start: number, end: number) => void;
        externalZoomStart?: number | null;
        externalZoomEnd?: number | null;
        onRowDoubleClick?: (lotId: number) => void;
        /** Shared "Aperti | Chiusi" filter (lifted to the orchestrator so UnifiedLotsTable and the
         * bubbles show the same lot set — see LotsAnalysisPanel.svelte). The two-button toggle renders
         * here; the incoming `lots` are already filtered, this component only reflects/drives the state. */
        openSelected?: boolean;
        closedSelected?: boolean;
        onToggleOpen?: () => void;
        onToggleClosed?: () => void;
    }

    const STICKY_AXIS_HEIGHT = 52;
    const CHART_MIN_WIDTH = 720;
    const PULSE_DURATION_MS = 1800;
    const TOGGLE_DEBOUNCE_MS = 260;
    const LANE_CHART_MIN_HEIGHT = 160;
    const GRID_LEFT_PX = 56;
    const GRID_RIGHT_PX = 18;
    const INITIAL_ZOOM_START = 0;
    const INITIAL_ZOOM_END = 100;

    let {
        lots = [],
        segments = [],
        events = [],
        brokers = [],
        currency,
        quoteBaseQuantity = 1,
        selectedLotIds = [],
        onSelectionChange,
        xAxisRange = null,
        onZoomChange,
        externalZoomStart = null,
        externalZoomEnd = null,
        onRowDoubleClick,
        openSelected = true,
        closedSelected = true,
        onToggleOpen,
        onToggleClosed,
    }: Props = $props();

    let wrapperEl: HTMLDivElement | undefined = $state(undefined);
    let lanesScrollEl: HTMLDivElement | undefined = $state(undefined);
    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let axisContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    let axisInstance: echarts.ECharts | undefined = undefined;
    // Up only while axisInstance holds a full option (the LineChart guard). init() and clear() leave a model
    // without a grid, and the lazy x-axis patch merged into it throws on `axisBuilder` in ECharts' next frame.
    // Only the sticky axis is patched on resize, so the lanes instance needs no flag.
    let axisOptionSet = false;
    let responsiveXAxisCompact = false;
    const resizeWatcher = createResizeWatcher(() => {
        syncAxisViewport();
        chartInstance?.resize();
    });
    const axisResizeWatcher = createResizeWatcher(() => {
        axisInstance?.resize();
        if (axisInstance) {
            const policy = buildLotXAxisPolicy();
            const wasCompact = responsiveXAxisCompact;
            responsiveXAxisCompact = policy.compact;
            if (policy.axisLabel) {
                if (axisOptionSet) axisInstance.setOption({xAxis: {splitNumber: policy.splitNumber, axisLabel: policy.axisLabel}}, {lazyUpdate: true});
            } else if (wasCompact) {
                if (axisOptionSet) axisInstance.setOption(buildAxisOption(isDark), true);
            }
        }
    });
    let darkModeObserver: MutationObserver | null = null;
    let tooltipCleanup: (() => void) | null = null;
    let activeTooltipDataIndex: number | null = null;
    /** The series the active tooltip belongs to: a segment's or a marker point's. */
    let activeTooltipSeries: '__segments' | '__event-markers' = '__segments';
    let lastPointerViewPos: [number, number] | null = null;
    let dataZoomTouchPanHandle: DataZoomTouchPanHandle | null = null;
    let dataZoomSyncHandle: DataZoomSyncHandle | null = null;
    let axisDataZoomTouchPanHandle: DataZoomTouchPanHandle | null = null;
    let axisDataZoomSyncHandle: DataZoomSyncHandle | null = null;
    let isDark = $state(false);
    /** Bumped by the Designer Lab's colour edits (C4): the chart's roles are read again at the next draw. */
    let chartColorsRevision = $state(0);
    /** The neutrals of the chart (B4), read on its own element: again when the theme or a Lab colour changes. */
    let neutrals = $derived.by(() => {
        void chartColorsRevision;
        return chartNeutrals(isDark, chartContainer);
    });
    let overlayRects = $state<OverlayRect[]>([]);
    let markerOverlayRects = $state<MarkerOverlayRect[]>([]);
    let axisScrollLeft = $state(0);
    let axisContentWidthPx = $state(CHART_MIN_WIDTH);
    let pulseState = $state<{lotId: number; nonce: number} | null>(null);
    let pulseTimeoutId: ReturnType<typeof setTimeout> | null = null;
    let pulseNonce = 0;
    let lastSelectionToggleAt = 0;
    let lastSelectionToggleLotId: number | null = null;

    function syncTheme() {
        if (typeof document === 'undefined') return;
        isDark = isDarkTheme();
    }

    /** The translator of the moment, for the modules: ECharts calls some of them outside any Svelte effect. */
    const translate: Translate = (key, options) => $t(key, options);

    const lotLabel = (openingDate: string): string => lotLabelText(openingDate, translate);

    const brokerName = (brokerId: number | null): string => resolveBrokerName(brokerId, brokers);

    function brokerLike(brokerId: number | null): BrokerLike | null {
        if (brokerId == null) return null;
        return brokers.find((broker) => broker.id === brokerId) ?? {id: brokerId, name: brokerName(brokerId)};
    }

    function triggerPulse(lotId: number) {
        pulseNonce += 1;
        const nonce = pulseNonce;
        pulseState = {lotId, nonce};
        if (pulseTimeoutId != null) clearTimeout(pulseTimeoutId);
        pulseTimeoutId = setTimeout(() => {
            if (pulseState?.nonce === nonce) pulseState = null;
            pulseTimeoutId = null;
        }, PULSE_DURATION_MS);
    }

    function scrollLaneIntoView(lotId: number) {
        const lane = renderedLanes.find((entry) => entry.lotId === lotId);
        if (!lane) return;
        lanesScrollEl?.scrollTo({
            top: Math.max(0, lane.laneIndex * LANE_ROW_HEIGHT - LANE_ROW_HEIGHT),
            behavior: 'smooth',
        });
    }

    function shouldSkipToggle(lotId: number): boolean {
        const now = Date.now();
        if (lastSelectionToggleLotId === lotId && now - lastSelectionToggleAt < TOGGLE_DEBOUNCE_MS) return true;
        lastSelectionToggleLotId = lotId;
        lastSelectionToggleAt = now;
        return false;
    }

    function toggleLotSelection(lotId: number) {
        if (shouldSkipToggle(lotId)) return;
        const next = new Set(selectedLotIds);
        if (next.has(lotId)) next.delete(lotId);
        else next.add(lotId);
        onSelectionChange?.([...next]);
    }

    function handleLaneDoubleClick(lotId: number) {
        triggerPulse(lotId);
        onRowDoubleClick?.(lotId);
    }

    export function pulseLot(lotId: number): void {
        wrapperEl?.scrollIntoView({behavior: 'smooth', block: 'center'});
        triggerPulse(lotId);
    }

    const selectedLotIdSet = $derived.by(() => new Set(selectedLotIds));

    const lotModels = $derived.by((): LotModel[] => buildGanttLotModels(lots));

    const openLotIdSet = $derived.by(() => new Set(lotModels.filter((lot) => lot.openQuantity > 0 || lot.states.includes('OPEN')).map((lot) => lot.lotId)));

    const segmentModelsByLot = $derived.by(() => buildSegmentModels(segments));

    const axisRangeMs = $derived.by(() => computeAxisRange(segmentModelsByLot, xAxisRange));

    // The incoming `lots` are already filtered by the shared Aperti|Chiusi toggle (LotsAnalysisPanel),
    // so every lot model is drawn as is; only range-intersection filtering happens in the builder.
    const renderedLanes = $derived.by((): RenderedLane[] => buildRenderedLanes(lotModels, segmentModelsByLot, axisRangeMs, openLotIdSet));

    const chartHasData = $derived(renderedLanes.length > 0);
    const chartHeightPx = $derived(Math.max(LANE_CHART_MIN_HEIGHT, renderedLanes.length * LANE_ROW_HEIGHT + 16));

    const visibleBrokers = $derived.by(() => {
        const ids = new Set<number>();
        for (const lane of renderedLanes) {
            ids.add(lane.lot.openingBrokerId);
            for (const segment of lane.segments) {
                if (segment.brokerId != null) ids.add(segment.brokerId);
                if (segment.sourceBrokerId != null) ids.add(segment.sourceBrokerId);
                if (segment.destinationBrokerId != null) ids.add(segment.destinationBrokerId);
            }
        }
        return [...ids]
            .sort((a, b) => a - b)
            .map((id) => brokerLike(id))
            .filter((broker): broker is BrokerLike => broker != null);
    });

    const segmentSeriesData = $derived.by((): SegmentDatum[] =>
        renderedLanes.flatMap((lane) =>
            lane.segments.map((segment) => ({
                name: segment.key,
                value: [segment.startMs, segment.laneIndex, segment.endMs, segment.thickness],
                meta: segment,
            })),
        ),
    );

    const laneHighlightData = $derived.by((): LaneHighlightDatum[] =>
        renderedLanes
            .filter((lane) => selectedLotIdSet.has(lane.lotId) || pulseState?.lotId === lane.lotId)
            .flatMap((lane) =>
                lane.segments.map((segment) => ({
                    name: `highlight-${segment.key}`,
                    value: [segment.startMs, segment.laneIndex, segment.endMs, segment.thickness],
                    meta: {
                        segment,
                        lotId: lane.lotId,
                        pulse: pulseState?.lotId === lane.lotId,
                        selected: selectedLotIdSet.has(lane.lotId),
                    },
                })),
            ),
    );

    const eventMarkerData = $derived.by((): EventMarkerDatum[] => (events.length > 0 ? buildExplicitEventMarkers(renderedLanes, events, translate) : buildInferredEventMarkers(renderedLanes, translate)));

    function tooltipView(): LotGanttTooltipView {
        const qbqScale = resolveQbqScale(quoteBaseQuantity);
        return {t: translate, currency, scaleUnitPrice: (value) => scaleUnitPrice(value, qbqScale), brokerName, renderedLanes, segmentModelsByLot};
    }

    /** What the series' `renderItem` reads: getters, so a redraw after a selection or a zoom sees what is on screen. */
    const renderView: LotGanttRenderView = {
        t: translate,
        brokerName,
        get brokers() {
            return brokers;
        },
        get highlights() {
            return laneHighlightData;
        },
        get segments() {
            return segmentSeriesData;
        },
        get markers() {
            return eventMarkerData;
        },
        isSelected: (lotId) => selectedLotIdSet.has(lotId),
        isPulsing: (lotId) => pulseState?.lotId === lotId,
        get neutrals() {
            return neutrals;
        },
    };

    function buildOption(themeDark: boolean): echarts.EChartsOption {
        const theme = buildTooltipTheme(themeDark);
        const gridColors = buildGridColors(themeDark);
        const laneCount = Math.max(renderedLanes.length, 1);
        const minMs = axisRangeMs?.minMs ?? Date.now() - DAY_MS;
        const maxMs = axisRangeMs?.maxMs ?? Date.now();

        return {
            ...CHART_ANIMATION_CONFIG,
            animationDurationUpdate: 450,
            grid: {
                top: 8,
                right: GRID_RIGHT_PX,
                bottom: 8,
                left: GRID_LEFT_PX,
                containLabel: false,
            },
            tooltip: {
                trigger: 'item',
                position: positionTooltipAbovePointer,
                appendTo: 'body',
                backgroundColor: theme.bg,
                borderColor: theme.border,
                textStyle: {color: theme.textColor},
                formatter: (params: any) => {
                    if (params.seriesName === '__event-markers') {
                        const marker = eventMarkerData[params.dataIndex]?.meta as EventMarkerDatum['meta'] | undefined;
                        return marker ? buildMarkerTooltip(marker, themeDark, tooltipView()) : '';
                    }
                    const meta = segmentSeriesData[params.dataIndex]?.meta as RenderedSegment | undefined;
                    return meta ? buildSegmentTooltip(meta, themeDark, tooltipView()) : '';
                },
            },
            xAxis: {
                type: 'time',
                min: xAxisRange?.min ?? minMs,
                max: xAxisRange?.max ?? maxMs,
                axisLine: {
                    lineStyle: {color: gridColors.gridColor},
                },
                axisTick: {show: false},
                splitLine: {
                    lineStyle: {
                        color: gridColors.gridColor,
                    },
                },
                axisLabel: {
                    show: false,
                    color: gridColors.textColor,
                    hideOverlap: true,
                    formatter: (value: number) => formatAxisDate(uiLocale(), value),
                },
            },
            yAxis: {
                type: 'value',
                min: -0.5,
                max: laneCount - 0.5,
                interval: 1,
                inverse: true,
                axisLine: {show: false},
                axisTick: {show: false},
                axisLabel: {show: false},
                splitLine: {
                    lineStyle: {
                        color: gridColors.gridColor,
                    },
                },
            },
            series: [buildLaneHighlightSeries(themeDark, renderView), buildSegmentSeries(themeDark, renderView), buildEventMarkerSeries(themeDark, renderView)],
            dataZoom: ganttDataZoom(),
        };
    }

    /** Preserve the shared zoom window across re-renders; before the first user zoom, force the
     * same full-domain 0-100 window that LotWacPriceChart starts with. Without explicit start/end,
     * ECharts can keep a merged stale Gantt window after range changes. setOption does not re-emit
     * a 'dataZoom' event, so this cannot cause a sync ping-pong. */
    const applySharedZoomWindow = <T extends {start?: number; end?: number}>(zooms: T[]): T[] => sharedApplyZoomWindow(zooms, externalZoomStart, externalZoomEnd, INITIAL_ZOOM_START, INITIAL_ZOOM_END);

    /** Gantt bars are custom-series items whose x-value is the segment START. With the default
     * dataZoom `filterMode:'filter'` ECharts DROPS any data item whose start scrolls out of the
     * zoom window, so a bar that still overlaps the visible range vanishes entirely the moment its
     * opening event leaves the left edge. `filterMode:'none'` keeps every item and lets the
     * renderItem `clipRectByRect` trim the bar at the plot edges instead (see renderItem clip). */
    function ganttDataZoom(): any[] {
        return applySharedZoomWindow(buildDataZoom([0]).map((zoom) => ({...zoom, filterMode: 'none'})));
    }

    function buildAxisOption(themeDark: boolean): echarts.EChartsOption {
        const gridColors = buildGridColors(themeDark);
        const minMs = axisRangeMs?.minMs ?? Date.now() - DAY_MS;
        const maxMs = axisRangeMs?.maxMs ?? Date.now();
        const xAxisPolicy = buildLotXAxisPolicy({min: xAxisRange?.min ?? minMs, max: xAxisRange?.max ?? maxMs});
        responsiveXAxisCompact = xAxisPolicy.compact;
        return {
            ...CHART_ANIMATION_CONFIG,
            grid: {
                top: 4,
                right: GRID_RIGHT_PX,
                bottom: 22,
                left: GRID_LEFT_PX,
                containLabel: false,
            },
            xAxis: {
                type: 'time',
                min: xAxisRange?.min ?? minMs,
                max: xAxisRange?.max ?? maxMs,
                ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                axisLine: {lineStyle: {color: gridColors.gridColor}},
                axisTick: {show: true, lineStyle: {color: gridColors.gridColor}},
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
                min: 0,
                max: 1,
                axisLine: {show: false},
                axisTick: {show: false},
                axisLabel: {show: false},
                splitLine: {show: false},
            },
            series: [],
            dataZoom: ganttDataZoom(),
        };
    }

    function buildLotXAxisPolicy(range: {min: number | string; max: number | string} | null = xAxisRange): ReturnType<typeof buildResponsiveXAxisPolicy> {
        return buildResponsiveXAxisPolicy({
            width: axisContainer?.clientWidth ?? chartContainer?.clientWidth ?? 0,
            values: range ? [range.min, range.max] : [],
            locale: uiLocale(),
            axisType: 'time',
            horizontalPadding: GRID_LEFT_PX + GRID_RIGHT_PX,
        });
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
        axisResizeWatcher.observe(axisContainer);
    }

    function refreshOverlayRects() {
        overlayRects = computeOverlayRects(chartInstance, axisRangeMs, segmentSeriesData);
        markerOverlayRects = computeMarkerOverlayRects(chartInstance, axisRangeMs, eventMarkerData, (meta) => markerTooltipBlocks(meta, tooltipView()).map((block) => block.title));
    }

    function syncAxisViewport() {
        if (!lanesScrollEl) return;
        axisScrollLeft = lanesScrollEl.scrollLeft;
        axisContentWidthPx = Math.max(CHART_MIN_WIDTH, chartContainer?.clientWidth ?? lanesScrollEl.scrollWidth ?? CHART_MIN_WIDTH);
    }

    function handleLanesScroll() {
        syncAxisViewport();
        refreshOverlayRects();
    }

    /** Index of the '__segments' custom series in the live ECharts option — looked up by name
     * (not hardcoded) so it stays correct if buildOption()'s series order ever changes. */
    function segmentsSeriesIndex(): number | null {
        return seriesIndexByName('__segments');
    }

    function seriesIndexByName(name: '__segments' | '__event-markers'): number | null {
        const series = (chartInstance?.getOption() as {series?: Array<{name?: string}>} | undefined)?.series;
        if (!series) return null;
        const index = series.findIndex((entry) => entry?.name === name);
        return index >= 0 ? index : null;
    }

    /** ECharts tooltip `position` callback for the Gantt. Because the tooltip is driven via
     * dispatchAction(showTip, {dataIndex}) (the overlay swallows real hover), ECharts anchors
     * `point` to the segment's START (rect origin), which can be scrolled off-screen to the left.
     * We instead prefer the real pointer position captured from the overlay hover so the tooltip
     * sits above the finger/cursor on the hovered row, not above the lot opening. Falls back to the
     * data anchor for keyboard focus (no pointer). */
    function positionTooltipAbovePointer(point: [number, number], params: unknown, dom: unknown, rect: unknown, size: {contentSize: [number, number]; viewSize: [number, number]}): [number, number] {
        const anchor = lastPointerViewPos ?? point;
        return tooltipPositionAboveFinger(anchor, params, dom, rect, size, {clampTop: false});
    }

    /** Overlay hover -> native ECharts tooltip. The overlay's own `pointer-events:auto` (needed
     * for click/dblclick/keyboard selection) sits on top of the canvas and blocks the browser's
     * hit-testing from ever reaching it, so `tooltip.trigger:'item'` never fires on a real mouse
     * hover. Driving the SAME tooltip via dispatchAction with the exact dataIndex this overlay
     * represents sidesteps that entirely — no coordinate-guessing needed. When a pointer event is
     * available we record the cursor position (chart-container-relative) so the tooltip is placed
     * above the finger rather than above the (possibly off-screen) lot opening. */
    function showSegmentTooltip(rect: OverlayRect, event?: MouseEvent) {
        const seriesIndex = segmentsSeriesIndex();
        if (seriesIndex == null) return;
        if (event && chartContainer) {
            const bounds = chartContainer.getBoundingClientRect();
            lastPointerViewPos = [event.clientX - bounds.left, event.clientY - bounds.top];
        } else {
            lastPointerViewPos = null;
        }
        activeTooltipDataIndex = rect.dataIndex;
        activeTooltipSeries = '__segments';
        chartInstance?.dispatchAction({type: 'showTip', seriesIndex, dataIndex: rect.dataIndex});
    }

    /** A marker point's hover, focus or tap -> the native tooltip of its first datum, which lists every event of the
     * point (Q-G29-1); placed above the pointer, as a segment's. */
    function showMarkerTooltip(rect: MarkerOverlayRect, event?: MouseEvent) {
        const seriesIndex = seriesIndexByName('__event-markers');
        if (seriesIndex == null) return;
        if (event && chartContainer) {
            const bounds = chartContainer.getBoundingClientRect();
            lastPointerViewPos = [event.clientX - bounds.left, event.clientY - bounds.top];
        } else {
            lastPointerViewPos = null;
        }
        activeTooltipDataIndex = rect.dataIndex;
        activeTooltipSeries = '__event-markers';
        chartInstance?.dispatchAction({type: 'showTip', seriesIndex, dataIndex: rect.dataIndex});
    }

    function hideSegmentTooltip() {
        activeTooltipDataIndex = null;
        lastPointerViewPos = null;
        chartInstance?.dispatchAction({type: 'hideTip'});
    }

    /** Re-assert the currently hovered/tapped segment's tooltip after a selection re-render.
     * On touch a tap both shows the tooltip (mouseenter) and toggles selection (click); the
     * selection setOption would otherwise drop the freshly shown tip — re-showing keeps it up
     * (the touch auto-hide timer still dismisses it a few seconds later). */
    function reassertActiveTooltip() {
        if (activeTooltipDataIndex == null) return;
        const seriesIndex = seriesIndexByName(activeTooltipSeries);
        if (seriesIndex == null) return;
        chartInstance?.dispatchAction({type: 'showTip', seriesIndex, dataIndex: activeTooltipDataIndex});
    }

    function renderChart() {
        if (!chartContainer) {
            chartInstance?.clear();
            axisInstance?.clear();
            axisOptionSet = false;
            overlayRects = [];
            markerOverlayRects = [];
            return;
        }

        syncTheme();

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            tooltipCleanup?.();
            resizeWatcher.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            dataZoomSyncHandle?.dispose();
            dataZoomSyncHandle = null;
            chartInstance.dispose();
            chartInstance = undefined;
        }
        if (axisInstance && (!axisContainer || axisInstance.getDom() !== axisContainer)) {
            axisResizeWatcher.disconnect();
            axisDataZoomTouchPanHandle?.dispose();
            axisDataZoomTouchPanHandle = null;
            axisDataZoomSyncHandle?.dispose();
            axisDataZoomSyncHandle = null;
            axisInstance.dispose();
            axisInstance = undefined;
            axisOptionSet = false;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'lot-gantt');
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            dataZoomTouchPanHandle = attachDataZoomTouchPan(chartInstance, chartContainer);
            dataZoomSyncHandle = attachDataZoomSync(chartInstance, (start, end) => onZoomChange?.(start, end));
            chartInstance.on('click', (params: any) => {
                const lotId = params.info?.lotId;
                if (typeof lotId === 'number') toggleLotSelection(lotId);
            });
            chartInstance.on('dblclick', (params: any) => {
                const lotId = params.info?.lotId;
                if (typeof lotId === 'number') handleLaneDoubleClick(lotId);
            });
            chartInstance.on('rendered', refreshOverlayRects);
        }
        if (axisContainer && !axisInstance) {
            axisInstance = echarts.init(axisContainer, CHART_INIT_THEME, chartInitOptions(axisContainer));
            axisOptionSet = false;
            axisDataZoomTouchPanHandle = attachDataZoomTouchPan(axisInstance, axisContainer);
            axisDataZoomSyncHandle = attachDataZoomSync(axisInstance, (start, end) => onZoomChange?.(start, end));
        }
        setupResizeObserver();

        if (!chartHasData) {
            chartInstance.clear();
            axisInstance?.clear();
            axisOptionSet = false;
            overlayRects = [];
            markerOverlayRects = [];
            return;
        }

        syncAxisViewport();
        chartInstance.setOption(buildOption(isDark), CHART_SET_OPTION_OPTS);
        if (axisInstance) {
            axisInstance.setOption(buildAxisOption(isDark), CHART_SET_OPTION_OPTS);
            axisOptionSet = true;
        }
        chartInstance.resize();
        axisInstance?.resize();
        refreshOverlayRects();
    }

    function refreshSelectionRendering() {
        if (!chartInstance || !chartHasData) return;
        chartInstance.setOption(
            {
                // Selection only re-tints existing bars — skip the 450ms update morph so a mobile tap
                // (which both selects and shows a tooltip) doesn't animate every chart or drop the tip.
                animationDurationUpdate: 0,
                series: [
                    {name: '__lane-highlight', data: laneHighlightData},
                    {name: '__segments', data: segmentSeriesData},
                    {name: '__event-markers', data: eventMarkerData},
                ],
            },
            {notMerge: false},
        );
        refreshOverlayRects();
        reassertActiveTooltip();
    }

    $effect(() => {
        if (typeof document === 'undefined') return;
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
            axisResizeWatcher.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            dataZoomSyncHandle?.dispose();
            dataZoomSyncHandle = null;
            axisDataZoomTouchPanHandle?.dispose();
            axisDataZoomTouchPanHandle = null;
            axisDataZoomSyncHandle?.dispose();
            axisDataZoomSyncHandle = null;
            chartInstance?.dispose();
            chartInstance = undefined;
            axisInstance?.dispose();
            axisInstance = undefined;
            if (pulseTimeoutId != null) clearTimeout(pulseTimeoutId);
        };
    });

    $effect(() => {
        const start = externalZoomStart;
        const end = externalZoomEnd;
        if (start == null || end == null) {
            dataZoomSyncHandle?.applyExternal(INITIAL_ZOOM_START, INITIAL_ZOOM_END);
            axisDataZoomSyncHandle?.applyExternal(INITIAL_ZOOM_START, INITIAL_ZOOM_END);
            return;
        }
        dataZoomSyncHandle?.applyExternal(start, end);
        axisDataZoomSyncHandle?.applyExternal(start, end);
    });

    $effect(() => {
        void selectedLotIds;
        void laneHighlightData;
        void segmentSeriesData;
        void eventMarkerData;
        void pulseState;
        if (!chartInstance || !chartHasData) return;
        tick().then(refreshSelectionRendering);
    });

    $effect(() => {
        const pulseNonceValue = pulseState?.nonce;
        if (pulseNonceValue == null) return;
        void pulseNonceValue;
        tick().then(() => {
            if (pulseState == null) return;
            scrollLaneIntoView(pulseState.lotId);
        });
    });

    $effect(() => {
        void lots;
        void segments;
        void events;
        void brokers;
        void currency;
        void xAxisRange;
        void onSelectionChange;
        void onZoomChange;
        void onRowDoubleClick;
        void renderedLanes;
        void chartHasData;
        void chartHeightPx;
        void pulseState;
        void openSelected;
        void closedSelected;
        void axisContainer;
        void axisContentWidthPx;
        void uiLocale();
        // The bar labels carry the lot quantity, masked under privacy (D5′). ECharts builds them in
        // renderItem, outside this effect, so the flag is not tracked there: read it here, or
        // toggling privacy leaves the labels as they were.
        void isPrivacyEnabled();

        tick().then(() => {
            renderChart();
        });
    });
</script>

<div bind:this={wrapperEl} class="flex w-full flex-col gap-3 rounded-xl border border-lf-subtle bg-lf-card text-lf-primary p-4 shadow-sm shadow-lf-shadow-card" data-testid="lot-gantt-chart">
    <div class="flex items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-lf-secondary">
            {$t('brokers.lots.ganttTitle') || 'Lot life & custody'}
        </h3>

        <!-- 85 BTN-7: a group of pressed Buttons; the lot state's chart colour stays as a swatch before each word. -->
        {#snippet openSwatch()}
            <span class="inline-block h-2.5 w-2.5 rounded-full" style={`background-color:${lotStateColor('OPEN', isDark)}`}></span>
        {/snippet}
        {#snippet closedSwatch()}
            <span class="inline-block h-2.5 w-2.5 rounded-full" style={`background-color:${lotStateColor('CLOSED', isDark)}`}></span>
        {/snippet}
        <ButtonGroup label={$t('brokers.lots.status')} data-testid="lot-gantt-state-filter">
            <Button label={$t('brokers.lots.openOnly')} leading={openSwatch} size="sm" compact pressed={openSelected} onclick={() => onToggleOpen?.()} data-testid="lot-gantt-filter-open" />
            <Button label={$t('brokers.lots.closedOnly')} leading={closedSwatch} size="sm" compact pressed={closedSelected} onclick={() => onToggleClosed?.()} data-testid="lot-gantt-filter-closed" />
        </ButtonGroup>
    </div>

    <div class="overflow-hidden rounded-lg border border-lf-subtle">
        <div bind:this={lanesScrollEl} class="max-h-[34rem] overflow-auto" data-testid="lot-gantt-scroll" onscroll={handleLanesScroll}>
            {#if chartHasData}
                <div class="relative min-w-[720px]">
                    <div bind:this={chartContainer} class="w-full" data-testid="lot-gantt-echart" style={`height:${chartHeightPx}px; min-width:${CHART_MIN_WIDTH}px;`}></div>

                    <!-- Invisible per-segment hit targets kept in sync with the ECharts custom
                     series (see computeOverlayRects) — provide a real, focusable, testable DOM
                     element over each Gantt bar without reintroducing a fixed HTML column.
                     mouseenter/mousemove/mouseleave drive the native tooltip via dispatchAction
                     (see showSegmentTooltip) since this element's own pointer-events would
                     otherwise block the canvas from ever seeing the hover. -->
                    {#each overlayRects as rect (rect.dataIndex)}
                        <button
                            type="button"
                            class="absolute cursor-pointer bg-transparent opacity-0"
                            style={`left:${rect.left}px; top:${rect.top}px; width:${rect.width}px; height:${rect.height}px;`}
                            data-testid={`lot-gantt-segment-${rect.lotId}`}
                            aria-label={lotLabel(lots.find((lot) => lot.lot_id === rect.lotId)?.opening_date ?? '')}
                            onclick={(event) => {
                                if (event.detail !== 1) return;
                                toggleLotSelection(rect.lotId);
                            }}
                            ondblclick={() => handleLaneDoubleClick(rect.lotId)}
                            onmouseenter={(event) => showSegmentTooltip(rect, event)}
                            onmousemove={(event) => showSegmentTooltip(rect, event)}
                            onmouseleave={hideSegmentTooltip}
                            onfocus={() => showSegmentTooltip(rect)}
                            onblur={hideSegmentTooltip}
                        ></button>
                    {/each}
                    <!-- Q-G29-1: one invisible hit target per marker point, above the segments' (which cover
                     the markers on their edges): hover, focus or tap shows what happened there. -->
                    {#each markerOverlayRects as rect (rect.key)}
                        <button
                            type="button"
                            class="absolute cursor-pointer bg-transparent opacity-0"
                            style={`left:${rect.left}px; top:${rect.top}px; width:${rect.size}px; height:${rect.size}px;`}
                            data-testid={`lot-gantt-marker-${rect.lotId}`}
                            data-date={rect.date}
                            data-kinds={rect.kinds}
                            aria-label={rect.label}
                            onclick={(event) => {
                                if (event.detail !== 1) return;
                                toggleLotSelection(rect.lotId);
                            }}
                            ondblclick={() => handleLaneDoubleClick(rect.lotId)}
                            onmouseenter={(event) => showMarkerTooltip(rect, event)}
                            onmousemove={(event) => showMarkerTooltip(rect, event)}
                            onmouseleave={hideSegmentTooltip}
                            onfocus={() => showMarkerTooltip(rect)}
                            onblur={hideSegmentTooltip}
                        ></button>
                    {/each}
                </div>
            {:else}
                <div class="flex h-[220px] items-center justify-center px-4 text-center text-sm italic text-lf-muted">
                    {$t('brokers.lots.noGanttData') || 'No lot custody history in selected range'}
                </div>
            {/if}
        </div>

        {#if chartHasData}
            <div class="overflow-hidden border-t border-lf-subtle bg-lf-card" data-testid="lot-gantt-sticky-axis">
                <div bind:this={axisContainer} class="will-change-transform" style={`height:${STICKY_AXIS_HEIGHT}px; width:${axisContentWidthPx}px; min-width:${CHART_MIN_WIDTH}px; transform:translateX(-${axisScrollLeft}px);`}></div>
            </div>
        {/if}
    </div>

    {#if visibleBrokers.length > 0}
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-lf-secondary" data-testid="lot-gantt-legend">
            {#each visibleBrokers as broker (broker.id)}
                <span data-testid={`lot-gantt-legend-broker-${broker.id}`}>
                    <BrokerBadge {broker} {brokers} size={14} showName={true} nameClass="text-xs" />
                </span>
            {/each}
            <span class="inline-flex items-center gap-2 rounded-full border border-dashed border-violet-400/70 px-2 py-1 text-xs text-violet-700 dark:border-violet-300/60 dark:text-violet-200" data-testid="lot-gantt-legend-transit">
                {$t('brokers.lots.inTransit') || 'In transit'}
            </span>
        </div>
    {/if}
</div>
