<!--
  GrowthChart — Multi-series portfolio growth chart for the Dashboard Home.

  Shows the portfolio's historical performance with a toggle between:
  - ABS mode: Stacked areas (Asset Cost + Returns + Capital) with NAV and
              Deposited Capital overlay lines. P&L = NAV − Deposited Capital.
  - % mode:   3 relative series (MWRR cumulative, TWRR, Simple ROI)

  Uses ECharts directly (LineChart wrapper is single-series only).

  Props:
  - history: PortfolioHistoryPoint[]
  - height: CSS height (default "360px")
  - loading: Show skeleton
  - baseCurrency: Label for Y-axis in ABS mode (default "EUR")
  - operations / onRequestOperations: the user's operations, marked on the line (`growthOperations.svelte.ts`)

  Pattern: Svelte 5 Runes, ECharts through the shared host (createEChartHost: the instance, its size, the theme and the
           colours).
-->
<script lang="ts">
    import {tick} from 'svelte';
    import type {ECharts} from '$lib/components/charts/echarts';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import type {SeriesOption} from 'echarts';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {shouldMaskAmount} from '$lib/utils/privacy/maskable';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {_} from '$lib/i18n';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {createResolutionSyncTimer} from '$lib/components/charts/resolutionSyncTimer';
    import {ladderAxisOption} from './growthLadderAxis';
    import {buildAggregationInputs, type StepSources} from './growthStepInputs';
    import {ratioToPercent} from '$lib/utils/rangeChange';
    import {coveredRange, dayOfAxisValue, nearestPoint} from '$lib/utils/stepSeries';
    import type {LineShape} from '$lib/components/charts/lineShape';
    import type {ChartGrammar} from '$lib/components/charts/timeSeriesAggregation';
    import type {
        PortfolioHistoryPoint,
        PortfolioBrokerPnlHistory,
        PortfolioPnlCandleSeries,
        PortfolioIncomeHistorySeries,
        PortfolioCostHistorySeries,
        PortfolioDepositHistorySeries,
        PortfolioAcquisitionFundingSeries,
        PortfolioRange,
        PortfolioMwrrLinePoint,
    } from '$lib/stores/portfolio/portfolioStore.svelte';
    import {setupTooltipAutoHide} from '$lib/components/charts/echartsTooltipHelpers';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {isDarkTheme} from '$lib/theme/themeMode';
    import type {AggregatedResolutionData, AggregationInputs, CandleWidth} from './growthChartData';
    import {buildGrowthFullSeries, buildGrowthUpdateSeries, growthEurLabels, growthPctSeries, growthPnlLabels, type GrowthMode, type GrowthSeriesContext, type GrowthSeriesData, type PnlSubmode} from './growthChartSeries';
    import {buildGrowthFullOption, growthLegendNames} from './growthChartOption';
    import type {GrowthTooltipView} from './growthChartTooltip';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import GrowthChartControls from './GrowthChartControls.svelte';
    import {createGrowthResolution, rememberGrowthView, restoredGrowthView} from './growthResolution.svelte';
    import {createGrowthOperations, type GrowthOperationsRead} from './growthOperations.svelte';
    import {ArrowLeftRight} from 'lucide-svelte';
    import {Button, ButtonGroup} from '$lib/components/ui/button';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** The history as steps: each point holds from its `date` to its `through`, both included (D-P4). */
        history: PortfolioHistoryPoint[];
        /** The days the step series cover (the report's `range`); null: what the history spans. */
        range?: PortfolioRange | null;
        /** The history's MWRR as true points (the report's `mwrr_line`): the % view's MWRR line joins them. */
        mwrrLine?: PortfolioMwrrLinePoint[];
        /** G1a — per-broker additive P&L overlay. Empty/omitted: total-only P&L mode
         *  (single-broker scope or broker-detail mount, per plan §3.2). */
        brokerPnlHistory?: PortfolioBrokerPnlHistory[];
        /** G1b — synthetic total-P&L candle series. null/undefined while not yet
         *  fetched (candles are lazy per plan §4.1) or on the candles submode's first
         *  activation, in which case `onRequestPnlCandles` fires once. */
        pnlCandles?: PortfolioPnlCandleSeries | null;
        /** G1b — called at most once per activation when the user switches to the
         *  candles submode and `pnlCandles` is not yet loaded. The caller (Dashboard)
         *  owns the actual fetch/cache; GrowthChart only signals "now I need it". */
        onRequestPnlCandles?: () => void;
        /** CO-1 — the operations to mark on the line, as the page read them; the chart never waits for them. */
        operations?: GrowthOperationsRead;
        /** CO-1 — asks the page for them, while the marks are on; `retry`: the user pressed again after a failure.
         *  Absent: no marks and no button for them. */
        onRequestOperations?: (retry: boolean) => void;
        /** G1c — signed DIVIDEND/INTEREST history. Eager (not lazy like pnlCandles):
         *  the caller fetches it on every ordinary load, per plan §4.1's sparse-payload
         *  policy — no onRequest callback needed here. */
        incomeHistory?: PortfolioIncomeHistorySeries;
        /** Batch 2 — signed FEE+TAX cost history. Same eager caller policy as incomeHistory. */
        costHistory?: PortfolioCostHistorySeries;
        /** Batch 2 — DEPOSIT history. Same eager caller policy as incomeHistory. */
        depositHistory?: PortfolioDepositHistorySeries;
        /** Batch 2 — new-vs-reinvested BUY funding split. Same eager caller policy as incomeHistory. */
        acquisitionFunding?: PortfolioAcquisitionFundingSeries;
        height?: string;
        loading?: boolean;
        /** The candles are being asked (lazy, on the first activation of the Candles submode): the chart shows a skeleton of its own until they arrive (Y-18). */
        pnlCandlesLoading?: boolean;
        baseCurrency?: string;
    }

    let {
        history = [],
        range = null,
        mwrrLine = [],
        brokerPnlHistory = [],
        pnlCandles = null,
        onRequestPnlCandles,
        operations = undefined,
        onRequestOperations = undefined,
        incomeHistory = undefined,
        costHistory = undefined,
        depositHistory = undefined,
        acquisitionFunding = undefined,
        height = '360px',
        loading = false,
        pnlCandlesLoading = false,
        baseCurrency = 'EUR',
    }: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    const {mode: restoredMode, submode: restoredSubmode} = restoredGrowthView();
    let viewMode: GrowthMode = $state(restoredMode);
    // pnlSubmode = line|candles|income (plan §5.1). All three submodes are live and the
    // picker is rendered (data-testid growth-pnl-submode-*); 'candles' is where the
    // synthetic OHLC series is shown.
    let pnlSubmode: PnlSubmode = $state(restoredSubmode);
    /** The view fell back from % to Abs because the loaded history has no % data (see the effect below). */
    let pctFallback = false;

    function isIncomeView(): boolean {
        return viewMode === 'pnl' && pnlSubmode === 'income';
    }

    function selectMode(mode: GrowthMode) {
        const wasIncome = isIncomeView();
        viewMode = mode;
        pctFallback = false;
        rememberGrowthView({mode});
        if (!wasIncome && isIncomeView()) growth.openIncome();
    }

    function selectSubmode(submode: PnlSubmode) {
        const wasIncome = isIncomeView();
        pnlSubmode = submode;
        rememberGrowthView({submode});
        if (!wasIncome && isIncomeView()) growth.openIncome();
    }
    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    /** The host's chart while it lives: set by `setup`, cleared by its undo (the reads below test it as they always have). */
    let chartInstance: ECharts | undefined = undefined;
    /** Tracks last (viewMode, pnlSubmode) combination used for full init. A pnlSubmode
     *  change (line -> candles) needs a full rebuild too even though viewMode stays 'pnl':
     *  the series TYPE changes (line -> candlestick), which the partial-update path
     *  (`{name, data}` only, see CHART_SERIES_UPDATE_OPTS) cannot express. */
    let lastRenderedMode: string | null = null;
    let lastRenderedDark: boolean | null = null;
    /** Privacy state the axis labels were last drawn with. ECharts caches axis labels, so a
     *  toggle needs a full rebuild; the tooltip formatter reads the state on every hover. */
    let lastRenderedMasked: boolean | null = null;
    /** Names of the series last drawn, in order. A broker that joins, leaves or is swapped
     *  under the P&L line changes this list, which the partial path cannot express: it sends
     *  `{name, data}` only, and ECharts would keep the old series and legend entries. */
    let lastRenderedSeriesKey: string | null = null;
    /** The shape the series on screen were built in: `step` and `smooth` are set when a series is created, so a change needs a full rebuild. */
    let lastRenderedShape: LineShape | null = null;
    /** The day the pointer is on, kept from ECharts' `updateAxisPointer` (the tooltip of a step line reads it). */
    let pointedDay: string | null = null;
    let responsiveXAxisCompact = false;
    /** The grid's right edge on screen: the time-axis inset that keeps the last label whole (plan 52), or the '4%' base. */
    let appliedGridRight: number | string = '4%';
    /** The wait after a zoom or a resize: the resolution is looked at again once the gesture has settled. */
    const resolutionSyncTimer = createResolutionSyncTimer(syncResolutionToViewport);
    /** The container changed size: the host calls this with a chart (`onResize`) and before one (`onResizeBeforeChart`), for the controls measure the box either way. */
    function onContainerResize() {
        chartInstance?.resize();
        if (chartContainer) containerWidthPx = chartContainer.clientWidth;
        growth.syncPlotGeometry();
        // The ladder's axis is planned from the measured grid, by the resolution sync
        // below; the responsive policy is for the cascade's time axis only.
        const activeChartData = growth.activeChartData;
        if (chartInstance && chartContainer && activeChartData && !ladderActive) {
            const policy = buildResponsiveXAxisPolicy({
                width: chartContainer.clientWidth,
                values: activeChartData.dates,
                locale: uiLocale(),
                axisType: 'time',
            });
            const wasCompact = responsiveXAxisCompact;
            responsiveXAxisCompact = policy.compact;
            if (policy.axisLabel) {
                chartInstance.setOption({xAxis: {splitNumber: policy.splitNumber, axisLabel: policy.axisLabel}}, {lazyUpdate: true});
            } else if (wasCompact) {
                renderChart(true);
            }
            // The '4%' base stands for other pixels at another width, so the inset may change with it.
            const gridRight = timeAxisGridRight({
                width: chartContainer.clientWidth,
                values: activeChartData.dates,
                locale: uiLocale(),
                base: '4%',
                measure: axisLabelMeasure(chartInstance, 14),
            });
            if (gridRight !== appliedGridRight) {
                appliedGridRight = gridRight;
                // Not lazy: syncPlotGeometry() reads the grid this call lays out.
                chartInstance.setOption({grid: {right: gridRight}});
                growth.syncPlotGeometry();
            }
        }
        resolutionSyncTimer.schedule();
    }

    /**
     * Candles need a far wider bucket slot than a line to stay legible, so the resolution
     * cascade is asked a grammar-specific question. Only the submode decides this — the
     * bucketing itself is identical for every grammar.
     */
    const resolutionGrammar: ChartGrammar = $derived.by(() => (viewMode === 'pnl' && pnlSubmode === 'candles' ? 'candle' : 'line'));

    /** True while a P&L submode that is driven by the ladder is on screen. */
    const ladderActive = $derived.by(() => viewMode === 'pnl' && (pnlSubmode === 'candles' || pnlSubmode === 'income'));

    /** Resolution, zoom window, candle-width ladder and the plot's geometry (`growthResolution.svelte.ts`). */
    const growth = createGrowthResolution({
        aggregationInputs: () => aggregationInputs,
        stepSources: () => stepSources,
        coveredDays: () => coveredDays,
        chart: () => chartInstance,
        ladderActive: () => ladderActive,
        incomeView: isIncomeView,
        grammar: () => resolutionGrammar,
        translate: () => $_,
        incomeOpening: restoredMode === 'pnl' && restoredSubmode === 'income',
    });

    /** The marks of the user's operations (`growthOperations.svelte.ts`): theirs are the series, the legend entries and the list. */
    const operationMarks = createGrowthOperations({
        available: () => onRequestOperations !== undefined,
        read: () => operations,
        incomeView: isIncomeView,
        empty: () => !loading && history.length === 0,
        settled: () => !loading && (history.length === 0 || lastRenderedMode !== null),
        chart: () => chartInstance,
        container: () => chartContainer,
        entry: () => growth.activeChartData,
        days: () => coveredDays,
        plotTop: () => growth.plotTopPx,
        stepped: () => growth.isStepped(growth.activeChartData),
        tooltipView,
        translate: () => $_,
    });

    /** On and off; after a failure the same press asks again. */
    function pressOperations() {
        if (operationMarks.status === 'failed') onRequestOperations?.(true);
        else operationMarks.toggle();
    }

    /**
     * Pick a candle width. This does NOT move the visible range: the window stays on the
     * same days and only the number of bodies changes, which is the entire point of the
     * control and the opposite of what it used to do.
     */
    function selectCandleWidth(width: CandleWidth) {
        if (growth.selectCandleWidth(width)) renderChart();
    }

    // IMPORTANT: 'series' must NOT be in replaceMerge here. updateChartData() below sends only
    // {name, data} per series (a deliberate partial update for smooth transitions, unchanged
    // since before this feature) — with replaceMerge, ECharts fully REPLACES matched series
    // instead of merging, discarding type/stack/lineStyle/areaStyle/itemStyle/label (which are
    // only ever set once, in applyFullOption()'s buildFullSeries()) and rendering nothing
    // (no error, just a blank chart). 'dataZoom' stays in replaceMerge defensively (this chart's
    // dataZoom is always percentage-based start/end, never startValue/endValue, so there is no
    // percentage/absolute-value merge conflict here — unlike AllocationHistoryChart — but
    // replacing it wholesale on a resolution switch is still the clearest way to reposition it).
    const CHART_SERIES_UPDATE_OPTS = {notMerge: false, replaceMerge: ['dataZoom']};
    /**
     * Width of the chart container, measured at each resize the chart host reports (`onContainerResize`) and after each full draw.
     *
     * The control labels used to collapse on a `sm:` Tailwind breakpoint, i.e. on the
     * VIEWPORT. That is the wrong quantity: a narrow chart inside a wide window kept its
     * labels and overflowed. What decides whether a label fits is the width of the box it
     * sits in, so the box is what gets measured.
     */
    let containerWidthPx = $state(0);
    const CHART_FULL_UPDATE_OPTS = {...CHART_SET_OPTION_OPTS, replaceMerge: [...CHART_SET_OPTION_OPTS.replaceMerge, 'xAxis']};

    // =========================================================================
    // Derived data for chart
    // =========================================================================

    /** Everything the steps are read from; the inputs of the pipeline are built from it (`growthStepInputs.ts`). */
    const stepSources: StepSources = $derived({range, history, brokerPnlHistory, pnlCandles, mwrrLine, incomeHistory, costHistory, depositHistory, acquisitionFunding} as StepSources);

    /** The days the report covers: its `range`, else what the history spans. */
    const coveredDays = $derived(range ?? coveredRange(history));

    /**
     * The inputs of the pipeline: one date per stretch without news (and the days the series start, end or leave a hole on),
     * with one value per date for every series; EUR mode is the Capital Baseline narrative (stacked book value, NAV and
     * baseline). The aggregations, the candle ladder and the zoom read these as they always read a daily history.
     */
    const aggregationInputs: AggregationInputs = $derived(buildAggregationInputs(stepSources));
    const dates = $derived(aggregationInputs.dates);

    // The names in the interface language (tracked for reactivity on locale change), written in `growthChartSeries.ts`.
    // Values are split from labels deliberately: the aggregation memo reads ONLY `pctValuesRaw`,
    // so a language switch renames the % series without invalidating the cache.
    const eurLabels = $derived(growthEurLabels($_));
    const pnlLabels = $derived(growthPnlLabels($_));
    const pctValuesRaw = $derived(aggregationInputs.pctValuesRaw);
    const pctSeries = $derived(growthPctSeries($_, pctValuesRaw));

    /*
     * `aggregationInputs` above is the COMPLETE set of reactive values an aggregation is allowed to read, and it is `$derived`
     * from `stepSources`: Svelte rebuilds it, with a fresh identity, whenever any source changes, and the memo of each
     * aggregation is keyed on that identity, so a stale entry cannot be returned by construction (the bug of G1b: a lazily
     * arriving prop re-rendered against an entry computed before its data existed). Deliberately NOT in it: `eurLabels`,
     * `pnlLabels`, `uiLocale()` and `baseCurrency`, which wake the render effect but are never read by an aggregation
     * (`pctValuesRaw` is split from the labels for the same reason).
     */

    const hasPctData = $derived(pctValuesRaw.mwrrCum.some((value) => value != null) || pctValuesRaw.twrr.some((value) => value != null) || pctValuesRaw.roi.some((value) => value != null));
    const hasNonZeroPctData = $derived(pctValuesRaw.mwrrCum.some((value) => value != null && value !== 0) || pctValuesRaw.twrr.some((value) => value != null && value !== 0) || pctValuesRaw.roi.some((value) => value != null && value !== 0));

    // The % button is disabled without % data, so a % view must not outlive a completed load that has none — a %
    // view restored from storage, or one the user picked before switching to a period or a broker without %
    // (I-03). It falls back to Abs for display only: the stored choice is kept, and the view returns to % once
    // a loaded history can draw it again, unless the user has picked another mode meanwhile (`selectMode`).
    $effect(() => {
        if (loading) return;
        if (viewMode === 'pct' && !hasPctData) {
            viewMode = 'eur';
            pctFallback = true;
        } else if (pctFallback && hasPctData) {
            pctFallback = false;
            viewMode = 'pct';
        }
    });

    /** The view on screen, read now: what the series are built for. */
    function seriesContext(lineShape: LineShape): GrowthSeriesContext {
        return {viewMode, pnlSubmode, eurLabels, pnlLabels, pctSeries, aggregationInputs, lineShape};
    }

    function buildChartUpdateSeries(_isDark: boolean, entry: AggregatedResolutionData, referenceDate: string | null = null): GrowthSeriesData[] {
        return buildGrowthUpdateSeries(seriesContext(growth.shapeOf(entry)), entry, referenceDate);
    }

    function buildFullSeries(isDark: boolean, seriesData: GrowthSeriesData[]): SeriesOption[] {
        return buildGrowthFullSeries(seriesContext(growth.shapeOf(growth.activeChartData)), isDark, seriesData);
    }

    /**
     * What the tooltip reads on hover: the entry and the view on screen at that moment, as the
     * formatter always has. The theme it is drawn in is the one the option was built with.
     */
    function tooltipView(): Omit<GrowthTooltipView, 'isDark' | 'theme'> {
        return {
            entry: growth.activeChartData,
            viewMode,
            pnlSubmode,
            ladderActive,
            candleWidthCaption: () => growth.candleWidthLabel(growth.candleWidth),
            eurLabels,
            pnlLabels,
            baseCurrency,
            t: $_,
            // On a stepped line the tooltip reads the day the pointer is on, not the drawn point nearest to it.
            pointedDay: growth.isStepped(growth.activeChartData) ? pointedDay : null,
            pctRows: pctSeries.map((series) => ({key: series.key, name: series.name, colorKey: series.colorKey})),
            mwrrAt: (day: string) => {
                const point = nearestPoint(mwrrLine, day);
                const value = ratioToPercent(point?.cumulative);
                return point && value !== null ? {date: point.date, value} : null;
            },
        };
    }

    function updateChartData(entry: AggregatedResolutionData, isDark: boolean, zoomWindow: {start: number; end: number}, skipAnimation: boolean, referenceDate: string | null = null) {
        if (!chartInstance) return;

        const seriesData = buildChartUpdateSeries(isDark, entry, referenceDate);

        // skipAnimation is only ever true for a resolution switch (daily <-> weekly/monthly),
        // where the data-point count per series changes drastically. If a tooltip is
        // currently showing (user hovering while zooming — the exact gesture that triggers
        // a resolution switch), ECharts can crash inside its internal _showAxisTooltip
        // reading stale series/dataIndex references once series are replaced via
        // replaceMerge. Hiding the tooltip first clears that internal state safely.
        if (skipAnimation) {
            chartInstance.dispatchAction({type: 'hideTip'});
        }

        // `step` and `smooth` are set when a series is created: going from the steps to a coarser resolution (or back) rebuilds the series.
        const shape = growth.shapeOf(entry);
        if (lastRenderedShape !== null && shape !== lastRenderedShape) {
            applyFullOption(isDark, buildFullSeries(isDark, seriesData), zoomWindow);
            lastRenderedShape = shape;
            return;
        }

        let xAxis: Record<string, unknown>;
        let gridRight: number | string | undefined;
        if (entry.ladder) {
            // A category axis takes its positions from `data` alone, so the bucket closings
            // travel with every update: a rung change replaces all of them. The labels are
            // planned for the window this update sends, not for the one on screen.
            const plan = growth.planLadderFor(entry, zoomWindow);
            growth.lastLadderPlanKey = plan.key;
            xAxis = {data: entry.dates, ...ladderAxisOption(plan)};
        } else {
            const xAxisPolicy = buildResponsiveXAxisPolicy({
                width: chartContainer?.clientWidth ?? 0,
                values: entry.dates,
                locale: uiLocale(),
                axisType: 'time',
            });
            if (responsiveXAxisCompact && !xAxisPolicy.compact) {
                applyFullOption(isDark, buildFullSeries(isDark, seriesData), zoomWindow);
                return;
            }
            responsiveXAxisCompact = xAxisPolicy.compact;
            xAxis = xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber, axisLabel: xAxisPolicy.axisLabel} : {axisLabel: {formatter: xAxisPolicy.formatter}};
            gridRight = timeAxisGridRight({
                width: chartContainer?.clientWidth ?? 0,
                values: entry.dates,
                locale: uiLocale(),
                base: '4%',
                measure: axisLabelMeasure(chartInstance, 14),
            });
            appliedGridRight = gridRight;
        }

        const series = seriesData.map((seriesEntry) => ({
            name: seriesEntry.name,
            data: seriesEntry.data,
        }));
        chartInstance.setOption(
            {
                ...(skipAnimation
                    ? {
                          animation: false,
                          animationDuration: 0,
                          animationDurationUpdate: 0,
                      }
                    : CHART_ANIMATION_CONFIG),
                dataZoom: [{type: 'inside', ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG, start: zoomWindow.start, end: zoomWindow.end}],
                // New dates are new labels: the inset travels with the axis they are drawn on.
                ...(gridRight === undefined ? {} : {grid: {right: gridRight}}),
                xAxis,
                series,
            },
            CHART_SERIES_UPDATE_OPTS,
        );
        // The partial path also relays out the grid — new values can widen the y-axis
        // labels and with them the gutter — so the overlay geometry must be re-read here
        // too, not only after a full build. The ladder's labels were planned on the old
        // grid, so they are planned again on the new one; the call sends nothing when the
        // plan did not change.
        growth.syncPlotGeometry();
        if (entry.ladder) growth.refreshLadderAxis(zoomWindow);
    }

    /** A zoom or a resize has settled: the resolution the window calls for (`growthResolution`), sent as a data update when it changed. */
    function syncResolutionToViewport() {
        if (!chartInstance || history.length === 0) return;
        const next = growth.followViewport(chartInstance.getWidth());
        if (next === 'redraw') renderChart();
        // The same points on another scale: near days part or join.
        if (next === null) operationMarks.draw();
        if (next === null || next === 'redraw') return;

        const {logicalRange, activeData: entry, zoomWindow} = next;
        const isDark = isDarkTheme();
        updateChartData(entry, isDark, zoomWindow, true, logicalRange.startDate);
        operationMarks.draw();
    }

    // =========================================================================
    // Lifecycle
    // =========================================================================

    const host = createEChartHost({
        name: 'growth',
        setup: (chart, element) => {
            chartInstance = chart;
            // Setup mobile tooltip auto-hide
            const tooltipCleanup = setupTooltipAutoHide(element, () => chartInstance);
            const touchPan = attachDataZoomTouchPan(chart, element);
            const onDataZoom = () => resolutionSyncTimer.schedule();
            chart.on('dataZoom', onDataZoom);
            // The day the pointer is on, exact because the time axis sets `snap: false`; the tooltip of a step line reads it.
            const onAxisPointer = (event: unknown) => {
                const value = (event as {axesInfo?: Array<{value?: unknown}>}).axesInfo?.[0]?.value;
                pointedDay = typeof value === 'number' && Number.isFinite(value) ? dayOfAxisValue(value) : null;
            };
            chart.on('updateAxisPointer', onAxisPointer);
            // …and the pointer line rests on a day, never between two (Y2 FB-2).
            attachDaySnap(chart);
            const detachOperations = operationMarks.attach(chart);
            return () => {
                detachOperations();
                resolutionSyncTimer.cancel();
                chart.off('dataZoom', onDataZoom);
                chart.off('updateAxisPointer', onAxisPointer);
                tooltipCleanup();
                touchPan.dispose();
                chartInstance = undefined;
                lastRenderedMode = null;
                lastRenderedDark = null;
                lastRenderedMasked = null;
                lastRenderedSeriesKey = null;
                lastRenderedShape = null;
                growth.lastLadderPlanKey = null;
            };
        },
        onResize: onContainerResize,
        onResizeBeforeChart: onContainerResize,
        onThemeChange: () => renderChart(),
        // C4: a Designer Lab edit of a category colour rebuilds the whole option, the broker lines included (TD-1b).
        onColorsChange: () => renderChart(true),
    });

    // G1b — lazy candle fetch: fire the request-callback once when the user activates the
    // candles submode and no data has arrived yet. Re-fires harmlessly if pnlCandles is
    // still null next time this effect runs (e.g. after a broker/date-range refetch reset
    // it) — the caller's own report cache makes a repeat request cheap.
    // The callback runs TRACKED on purpose (Y-16): what the caller reads synchronously inside
    // it becomes a dependency of this effect. The Dashboard's loader reads `canAsk` there, so a
    // saved Candles view on a fresh page asks again once the brokers are known; an `untrack`
    // around the call would leave it empty (pinned in e2e/portfolio/page-busy.spec.ts). After a failed
    // request the page's retry (`createLazyReportRetry`, Y-24) says when the loader may ask again — at most
    // three times, 2, 4 and 8 s later: its `canAsk`, read in the loader's guard, is what wakes this effect.
    $effect(() => {
        if (viewMode === 'pnl' && pnlSubmode === 'candles' && pnlCandles == null) {
            onRequestPnlCandles?.();
        }
    });

    // CO-1 — asked while the marks are on and not in Income. Tracked on purpose, as the candles' request above: the brokers
    // becoming known, another period and a write are read inside it and wake it again.
    $effect(() => {
        if (operationMarks.wanted) onRequestOperations?.(false);
    });

    // The marks alone: the rows arrived, or the button was pressed. The lines are not drawn again. When it is the view that
    // changed, the drawing below puts the new one on screen and the marks with it: here they would go on the old one first.
    $effect(() => {
        void operationMarks.wanted;
        void operations?.rows;
        tick().then(() => {
            if (history.length === 0 || lastRenderedMode === null || lastRenderedMode === viewKey()) operationMarks.draw();
        });
    });

    $effect(() => {
        // Re-render when data, viewMode, or locale changes.
        // Every lazily-arriving data prop must be listed: the dashboard happens to assign
        // the four income-family props in one contiguous block, so `incomeHistory` used to
        // wake the effect for the other three — correct by adjacency, not by design.
        void history;
        void range;
        void mwrrLine;
        void viewMode;
        void pnlSubmode;
        void pctSeries;
        void eurLabels;
        void pnlLabels;
        void brokerPnlHistory;
        void pnlCandles;
        void incomeHistory;
        void costHistory;
        void depositHistory;
        void acquisitionFunding;
        void uiLocale();
        // Read here, not in renderChart: the render runs inside `tick().then`, where a read
        // registers no dependency, so the privacy toggle would not redraw the axis.
        void shouldMaskAmount();

        // A new history array: the cascade starts again, and the window is kept only while the period is the same.
        growth.followHistory(history);

        if (chartContainer) {
            tick().then(() => {
                host.watch(chartContainer);
                renderChart();
                // Switching submode changes the grammar, and the grammar changes the
                // density threshold the cascade answers with — but nothing else on this
                // path re-runs the cascade (it fires only on dataZoom and resize). Without
                // this, entering the candles submode keeps the resolution chosen under the
                // line threshold and the candles stay unreadably narrow until the user
                // happens to zoom.
                if (growth.grammarChanged()) syncResolutionToViewport();
            });
        }
    });

    // =========================================================================
    // Helpers
    // =========================================================================

    /** The view asked for, as `lastRenderedMode` remembers the one on screen. */
    function viewKey(): string {
        return viewMode === 'pnl' ? `pnl:${pnlSubmode}` : viewMode;
    }

    function renderChart(forceFullXAxisRebuild = false) {
        if (!chartContainer || loading || history.length === 0) return;
        host.draw(chartContainer, (chart) => drawGrowth(chart, forceFullXAxisRebuild));
    }

    /** The drawing itself, on the host's chart: a data-only update when the view is the same, the full option otherwise. */
    function drawGrowth(chartInstance: ECharts, forceFullXAxisRebuild: boolean) {
        const isDark = isDarkTheme();
        // The window, the resolution and the rung it is drawn at (`growthResolution`): the zoom on screen is kept.
        const placed = growth.drawingWindow(chartInstance.getWidth());
        if (!placed) return;
        const {logicalRange, activeData, zoomWindow} = placed;

        // Determine if this is a data-only update (same mode+submode, same dark) or full re-init
        const renderedModeKey = viewKey();
        const masked = shouldMaskAmount();
        const seriesData = buildChartUpdateSeries(isDark, activeData, logicalRange.startDate);
        const seriesKey = seriesData.map((series) => series.name).join('\u0000');
        const shape = growth.shapeOf(activeData);
        const needsFullInit = forceFullXAxisRebuild || lastRenderedMode !== renderedModeKey || lastRenderedDark !== isDark || lastRenderedMasked !== masked || lastRenderedSeriesKey !== seriesKey || lastRenderedShape !== shape;

        if (needsFullInit) {
            applyFullOption(isDark, buildFullSeries(isDark, seriesData), zoomWindow);
        } else {
            updateChartData(activeData, isDark, zoomWindow, false, logicalRange.startDate);
        }

        lastRenderedMode = renderedModeKey;
        lastRenderedDark = isDark;
        lastRenderedMasked = masked;
        lastRenderedSeriesKey = seriesKey;
        lastRenderedShape = shape;
        // After the lines: the marks stand on what has just been drawn, and the chart never waits for them.
        operationMarks.draw();
    }

    function applyFullOption(isDark: boolean, series: SeriesOption[], zoomWindow: {start: number; end: number}) {
        if (!chartInstance) return;
        // The ladder (Candles and Income) draws on a category axis: one slot per bucket,
        // so every bar and body gets the same width from the first render, whatever the
        // zoom. Its labels and separators come from the ladder plan, not from the shared
        // responsive policy, which only serves the time axis of the other modes. The zoom
        // pipeline (buildZoomWindow/getLogicalRangeFromChart) is index/percentage-based,
        // so it reads both axes the same way.
        const xAxisPolicy = ladderActive
            ? null
            : buildResponsiveXAxisPolicy({
                  width: chartContainer?.clientWidth ?? 0,
                  values: growth.activeChartData?.dates ?? dates,
                  locale: uiLocale(),
                  axisType: 'time',
              });
        responsiveXAxisCompact = xAxisPolicy?.compact ?? false;
        // The time axis widens the right inset to keep its last label whole (plan 52); the
        // ladder's category axis ends each label at its slot and keeps the base.
        const gridRight = xAxisPolicy
            ? timeAxisGridRight({
                  width: chartContainer?.clientWidth ?? 0,
                  values: growth.activeChartData?.dates ?? dates,
                  locale: uiLocale(),
                  base: '4%',
                  measure: axisLabelMeasure(chartInstance, 14),
              })
            : '4%';
        appliedGridRight = gridRight;
        // Planned for the window this option is about to send. Before the first layout
        // the grid is unmeasured and the plan is empty; refreshLadderAxis() below fills
        // it in as soon as syncPlotGeometry() has read the grid.
        const ladderPlan = ladderActive && growth.activeChartData?.ladder ? growth.planLadderFor(growth.activeChartData, zoomWindow) : null;
        growth.lastLadderPlanKey = ladderPlan?.key ?? null;
        const ladderAxis = ladderPlan ? ladderAxisOption(ladderPlan) : null;
        const option = buildGrowthFullOption({
            isDark,
            scope: chartContainer,
            viewMode,
            pnlSubmode,
            dates: growth.activeChartData?.dates ?? dates,
            series,
            zoomWindow,
            xAxisPolicy,
            gridRight,
            ladderAxis,
            tooltip: tooltipView,
        });

        chartInstance.setOption(option, CHART_FULL_UPDATE_OPTS);
        operationMarks.afterFullOption(growthLegendNames(series));
        // The grid is laid out by setOption, so the plot rectangle only becomes readable
        // after it — never before.
        growth.syncPlotGeometry();
        if (ladderAxis) growth.refreshLadderAxis(zoomWindow);
        if (chartContainer) containerWidthPx = chartContainer.clientWidth;
        // The first drawing's stability pass (a cold reload on a phone, the layout still settling) is the host's: it runs
        // once, after the first drawing, never on a later rebuild that could interrupt a tooltip on screen.
    }
</script>

<div
    class="bg-lf-card text-lf-primary rounded-xl border border-lf-subtle shadow-sm shadow-lf-shadow-card p-4 flex flex-col gap-3"
    data-testid="growth-chart"
    data-operations={onRequestOperations ? operationMarks.status : undefined}
    data-operations-marks={onRequestOperations ? operationMarks.count : undefined}
>
    <!-- Header row: title + toggle -->
    <div class="flex items-center gap-2">
        <h2 class="text-sm font-semibold text-lf-secondary">{$_('dashboard.growth')}</h2>

        {#if onRequestOperations}
            <!-- The marks of the operations (CO-1): off with its reason in Income, where the bars already say it (CO-D5). -->
            <Button
                icon={ArrowLeftRight}
                display="icon"
                size="sm"
                compact
                class="ml-auto shrink-0"
                label={$_('dashboard.operations.toggle')}
                pressed={operationMarks.shown}
                reason={isIncomeView() ? $_('dashboard.operations.incomeReason') : undefined}
                reasonCode="income"
                help={operationMarks.status === 'failed' ? $_('dashboard.operations.failedHelp') : undefined}
                onclick={pressOperations}
                data-testid="growth-operations-toggle"
            />
        {/if}
        <!-- Abs / % / P&L segmented toggle -->
        <ButtonGroup label={$_('chart.viewGroup')} class={onRequestOperations ? 'shrink-0' : 'ml-auto'}>
            <Button label={$_('chart.viewAbsoluteShort')} size="sm" compact pressed={viewMode === 'eur'} onclick={() => selectMode('eur')} data-testid="growth-toggle-eur" />
            <Button label={$_('chart.viewPercentageShort')} size="sm" compact pressed={viewMode === 'pct'} reason={hasPctData ? undefined : $_('common.noData')} reasonCode="no-pct-data" onclick={() => hasPctData && selectMode('pct')} data-testid="growth-toggle-pct" />
            <Button label={$_('dashboard.pnl')} size="sm" compact pressed={viewMode === 'pnl'} onclick={() => selectMode('pnl')} data-testid="growth-toggle-pnl" />
        </ButtonGroup>
        <DocsLink path="user/dashboard/charts/growth/" label={$_('dashboard.docsHelp.growth')} icon="book" size={16} testId="growth-chart-docs" />
    </div>

    <!-- Chart area — container always in DOM for animation persistence -->
    <div class="relative" style="height: {height}">
        <GrowthChartControls {viewMode} {pnlSubmode} {ladderActive} resolution={growth} {containerWidthPx} {selectSubmode} {selectCandleWidth} />
        <!-- Skeleton / empty overlay -->
        {#if loading}
            <div class="absolute inset-0 z-10 bg-lf-panel rounded animate-pulse"></div>
        {:else if history.length === 0}
            <div class="absolute inset-0 z-10 flex items-center justify-center text-lf-muted text-sm">
                {$_('common.noData')}
            </div>
        {:else if viewMode === 'pnl' && pnlSubmode === 'candles' && pnlCandlesLoading && pnlCandles == null}
            <!-- The candles are asked on the first activation: until they arrive the chart is empty, so say it is waiting (Y-18). -->
            <div class="pointer-events-none absolute inset-0 z-10 bg-lf-panel rounded animate-pulse" data-testid="growth-pnl-candles-loading" aria-hidden="true"></div>
        {/if}
        <!-- Persistent chart container — never destroyed -->
        <div bind:this={chartContainer} style="height: 100%; width: 100%;" class:invisible={loading || history.length === 0}></div>
    </div>
    {#if !loading && history.length > 0 && viewMode === 'pct' && hasPctData && !hasNonZeroPctData}
        <p class="text-center text-xs text-lf-muted italic mt-1">
            {$_('dashboard.roiAllZero')}
        </p>
    {/if}
    {#if !loading && viewMode === 'pnl' && pnlSubmode === 'candles' && pnlCandles?.hypothetical === true}
        <!-- Mandatory always-visible synthetic-candle disclosure (plan §3.3), shown when the series says its highs and
             lows are synthetic (`hypothetical`): one line in the short register, scrolling instead of wrapping where it
             does not fit (R9). -->
        <p use:scrollOnOverflow class="{overflowScrollTextClass} text-center text-xs text-lf-muted italic mt-1" data-testid="growth-pnl-candles-hypothetical-label">{$_('dashboard.pnlCandlesHypotheticalShort')}</p>
    {/if}
</div>
