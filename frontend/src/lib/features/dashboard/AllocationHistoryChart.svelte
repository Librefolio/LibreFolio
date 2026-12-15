<!--
  AllocationHistoryChart — 100% stacked area chart for allocation history.

  Shows how portfolio allocation by type, sector, or geography evolved over time.
  Each category is a stacked area layer whose height = percentage weight.

  Props:
  - data: AllocationHistoryPoint[] from POST /allocation-history
  - height: CSS height (default "100%")
  - loading: Show skeleton
  - highlight: a stretch of days shaded over the areas, in the focus colour (87 B3: the change chosen in a profile's
    history); none by default
  - colorOrder: geography only, the order the countries take their colours in, fixed by the caller (87 B3b: a
    profile's bars and «Area» paint a country alike); the chart's own rank by default

  Pattern: Svelte 5 Runes, ECharts, dark mode support.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import {cascadeResolution, chooseInitialResolution, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
    import {_, t} from '$lib/i18n';
    import {setupTooltipAutoHide, scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {ensureCountriesLoaded} from '$lib/stores/reference/countryStore';
    import {currentLanguage} from '$lib/stores/app/language';
    import {ensureSectorsLoaded} from '$lib/stores/reference/sectorStore';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {stepHasShares} from './allocationHistorySteps';
    import {dayOfAxisValue} from '$lib/utils/stepSeries';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {effectiveLineShape} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {buildAggregatedDataset, buildDailyDataset, bucketCountsForRange, drawableResolution as drawableResolutionOf, fullLogicalRange, sortAllocationSteps, visibleRangeFromDataZoom, type AggregatedAllocationDataset, type AllocationHistoryPoint, type LogicalRange} from './allocationHistoryData';
    import {buildAllocationOption} from './allocationHistoryOption';

    interface Props {
        data: AllocationHistoryPoint[];
        height?: string;
        loading?: boolean;
        /** Which allocation dimension is being displayed — affects label localization. */
        dimension?: 'type' | 'sector' | 'geo' | 'asset';
        /** Asset dimension only: the colour rank of each asset id (computed by the caller, as for the pie). */
        colorRanks?: ReadonlyMap<number, number>;
        /** A stretch of days shaded over the areas, both included (`YYYY-MM-DD`); none by default. */
        highlight?: {from: string; through: string} | null;
        /**
         * Geography only: the order in which the countries take their colours (87 B3b), fixed by the caller so another
         * chart can paint a country alike; a country it lacks comes after, in the chart's own rank. Without it, the chart's rank.
         */
        colorOrder?: readonly string[] | null;
    }

    // Resolution switches recompute dataZoom with absolute startValue/endValue (not
    // percentages). The shared CHART_SET_OPTION_OPTS only replaceMerges 'series', so a plain
    // merge would combine the new startValue/endValue with any stale percentage-based
    // start/end left over from the user's own interactive zoom — a documented ECharts
    // conflict that collapses the visible window to empty (blank chart). Replacing
    // 'dataZoom' wholesale avoids that merge conflict.
    // https://github.com/apache/echarts/issues/8230
    const CHART_SERIES_UPDATE_OPTS: {notMerge: boolean; replaceMerge: string[]} = {notMerge: false, replaceMerge: ['series', 'dataZoom', 'xAxis']};

    let {data = [], height = '100%', loading = false, dimension = 'type', colorRanks, highlight = null, colorOrder = null}: Props = $props();

    /** At least one step has percentages; if none has (the slices always add up to zero or less), there is nothing to draw (MF-C2). */
    let hasShares = $derived(data.some(stepHasShares));

    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    let responsiveXAxisCompact = false;
    /** The grid's right edge on screen: the time-axis inset that keeps the last label whole (plan 52), or the '4%' base. */
    let appliedGridRight: number | string = '4%';
    let dataZoomTouchPanHandle: DataZoomTouchPanHandle | null = null;
    let resizeObserver: ResizeObserver | null = null;
    let darkModeObserver: MutationObserver | null = null;
    let tooltipCleanup: (() => void) | null = null;
    let visibilityObservers: MutationObserver[] = [];
    let visibilityObserved = false;
    let lastKnownVisibility: boolean | null = null;
    let currentResolution: ChartResolution = $state('daily');
    /** The day the pointer is on, kept from ECharts' `updateAxisPointer` (the tooltip of a step line reads it). */
    let pointedDay: string | null = null;
    let logicalRange: LogicalRange | null = $state(null);

    let refDataVersion = $state(0);

    const aggregatedDataCache = new Map<ChartResolution, AggregatedAllocationDataset>();
    let lastDataRef: AllocationHistoryPoint[] | null = null;
    let lastRenderedResolution: ChartResolution | null = null;
    let resolutionCheckTimer: ReturnType<typeof setTimeout> | null = null;
    let shouldPickInitialResolution = true;
    let suppressDataZoomHandling = false;
    let needsInitialLayoutStabilityPass = false;
    /** The series ids, in order, last applied to the current instance; null before its first option. */
    let lastSeriesOrder: string | null = null;

    onMount(() => {
        darkModeObserver = onThemeClassChange(() => renderChart());
        // A colour changed without a theme switch (a Designer Lab edit, contract C4): every render builds the whole option.
        const chartColors = onChartColorsChange(() => renderChart());

        const loadRefs = async () => {
            await Promise.allSettled([ensureCountriesLoaded($currentLanguage), ensureSectorsLoaded()]);
            refDataVersion++;
        };
        loadRefs();

        return () => {
            if (resolutionCheckTimer) clearTimeout(resolutionCheckTimer);
            tooltipCleanup?.();
            disconnectVisibilityObservers();
            darkModeObserver?.disconnect();
            chartColors.disconnect();
            resizeObserver?.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            chartInstance?.dispose();
        };
    });

    $effect(() => {
        void data;
        void dimension;
        void colorRanks;
        void highlight;
        void colorOrder;
        void refDataVersion;
        void uiLocale();
        if (chartContainer) {
            tick().then(() => {
                setupVisibilityObservers();
                if (!resizeObserver && chartContainer) {
                    resizeObserver = new ResizeObserver(() => {
                        chartInstance?.resize();
                        if (chartInstance && chartContainer) {
                            const dataset = getResolutionDataset(currentResolution);
                            const policy = buildResponsiveXAxisPolicy({
                                width: chartContainer.clientWidth,
                                values: dataset.dates,
                                locale: uiLocale(),
                                axisType: 'time',
                            });
                            const wasCompact = responsiveXAxisCompact;
                            responsiveXAxisCompact = policy.compact;
                            if (policy.axisLabel) {
                                chartInstance.setOption({xAxis: {splitNumber: policy.splitNumber, axisLabel: policy.axisLabel}}, {lazyUpdate: true});
                            } else if (wasCompact) {
                                renderChart();
                            }
                            // The '4%' base stands for other pixels at another width, so the inset may change with it.
                            const gridRight = timeAxisGridRight({
                                width: chartContainer.clientWidth,
                                values: dataset.dates,
                                locale: uiLocale(),
                                base: '4%',
                                measure: axisLabelMeasure(chartInstance, 14),
                            });
                            if (gridRight !== appliedGridRight) {
                                appliedGridRight = gridRight;
                                chartInstance.setOption({grid: {right: gridRight}}, {lazyUpdate: true});
                            }
                        }
                        scheduleResolutionCheck();
                    });
                    resizeObserver.observe(chartContainer);
                }
                syncVisibilityState();
                renderChart();
            });
        }
    });

    function disconnectVisibilityObservers() {
        for (const observer of visibilityObservers) observer.disconnect();
        visibilityObservers = [];
        visibilityObserved = false;
    }

    function isChartVisible(container: HTMLElement): boolean {
        if (!container.isConnected || container.getClientRects().length === 0) return false;
        const style = getComputedStyle(container);
        return style.display !== 'none' && style.visibility !== 'hidden';
    }

    function syncVisibilityState() {
        if (!chartContainer) return;
        const visible = isChartVisible(chartContainer);
        if (visible === lastKnownVisibility) return;
        lastKnownVisibility = visible;

        if (!visible) {
            chartInstance?.dispatchAction({type: 'hideTip'});
            return;
        }

        if (chartInstance) {
            chartInstance.resize();
        }
        renderChart({skipAnimation: true});
    }

    function setupVisibilityObservers() {
        if (!chartContainer || visibilityObserved) return;
        let ancestor = chartContainer.parentElement;
        while (ancestor) {
            const observer = new MutationObserver(() => syncVisibilityState());
            observer.observe(ancestor, {attributes: true, attributeFilter: ['class', 'style', 'hidden']});
            visibilityObservers.push(observer);
            ancestor = ancestor.parentElement;
        }
        visibilityObserved = true;
    }

    function getFullLogicalRangeFromData(): LogicalRange | null {
        if (data.length === 0) return null;
        return fullLogicalRange(sortedSteps());
    }

    function invalidateTemporalCacheIfNeeded() {
        if (data === lastDataRef) return;
        aggregatedDataCache.clear();
        lastDataRef = data;
        currentResolution = 'daily';
        logicalRange = getFullLogicalRangeFromData();
        lastRenderedResolution = null;
        shouldPickInitialResolution = true;
        if (resolutionCheckTimer) {
            clearTimeout(resolutionCheckTimer);
            resolutionCheckTimer = null;
        }
    }

    /** The steps in date order, sorted once per array of data. */
    let sortedStepsCache: {source: AllocationHistoryPoint[]; steps: AllocationHistoryPoint[]} | null = null;
    function sortedSteps(): AllocationHistoryPoint[] {
        if (sortedStepsCache?.source !== data) sortedStepsCache = {source: data, steps: sortAllocationSteps(data)};
        return sortedStepsCache.steps;
    }

    /**
     * The resolution the chart can draw: a weekly or monthly one needs a row in every bucket, and a history with more buckets
     * than the adapter takes (a date typed in the year 1) draws the steps themselves instead.
     */
    function drawableResolution(resolution: ChartResolution): ChartResolution {
        return drawableResolutionOf(sortedSteps(), resolution);
    }

    /** The steps themselves are the daily resolution, one row per step; the user's line shape (FB-3) decides how they are drawn. */
    const lineShape = () => effectiveLineShape(getGlobalLineShape(), currentResolution === 'daily');

    function getResolutionDataset(resolution: ChartResolution): AggregatedAllocationDataset {
        const cached = aggregatedDataCache.get(resolution);
        if (cached) return cached;

        const dataset = resolution === 'daily' ? buildDailyDataset(sortedSteps()) : buildAggregatedDataset(sortedSteps(), getResolutionDataset('daily'), resolution);
        aggregatedDataCache.set(resolution, dataset);
        return dataset;
    }

    function getBucketCountsForRange(range: LogicalRange | null): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
        return bucketCountsForRange(getResolutionDataset('daily'), range);
    }

    function getCurrentVisibleLogicalRange(): LogicalRange | null {
        const dataset = aggregatedDataCache.get(currentResolution);
        if (!chartInstance || !dataset || dataset.rows.length === 0) return logicalRange;

        try {
            const option = chartInstance.getOption() as any;
            return visibleRangeFromDataZoom(dataset.rows, option?.dataZoom?.[0], logicalRange);
        } catch (_) {
            return logicalRange;
        }
    }

    function buildChartOption(dataset: AggregatedAllocationDataset, isDark: boolean, skipAnimation: boolean): echarts.EChartsOption {
        const xAxisPolicy = buildResponsiveXAxisPolicy({
            width: chartContainer?.clientWidth ?? 0,
            values: dataset.dates,
            locale: uiLocale(),
            axisType: 'time',
        });
        responsiveXAxisCompact = xAxisPolicy.compact;
        // The time axis widens the right inset to keep its last label whole (plan 52).
        const gridRight = timeAxisGridRight({
            width: chartContainer?.clientWidth ?? 0,
            values: dataset.dates,
            locale: uiLocale(),
            base: '4%',
            measure: axisLabelMeasure(chartInstance, 14),
        });
        appliedGridRight = gridRight;
        return buildAllocationOption(dataset, {
            dimension,
            data,
            colorRanks,
            colorOrder,
            highlight,
            scope: chartContainer,
            isDark,
            skipAnimation,
            // What a tooltip reads when it is shown, not when the option is built.
            resolution: () => currentResolution,
            lineShape,
            pointedDay: () => pointedDay,
            logicalRange,
            xAxisPolicy,
            gridRight,
            t: $t,
            _: $_,
        });
    }

    function attachDataZoomListener() {
        if (!chartInstance) return;

        chartInstance.off('dataZoom');
        chartInstance.on('dataZoom', () => {
            if (suppressDataZoomHandling) return;
            scheduleResolutionCheck();
        });
        // The day the pointer is on, exact because the time axis sets `snap: false`; the tooltip of a step line reads it.
        chartInstance.off('updateAxisPointer');
        chartInstance.on('updateAxisPointer', (event: unknown) => {
            const value = (event as {axesInfo?: Array<{value?: unknown}>}).axesInfo?.[0]?.value;
            pointedDay = typeof value === 'number' && Number.isFinite(value) ? dayOfAxisValue(value) : null;
        });
        attachDaySnap(chartInstance);
    }

    // NOTE: getCurrentVisibleLogicalRange() internally calls chartInstance.getOption(),
    // which deep-clones the entire chart option (documented ECharts behavior) — expensive
    // on charts with years of daily data. It must only run ONCE, inside the debounced
    // timeout body below (after the zoom/resize gesture settles for 200ms), never on every
    // raw dataZoom/resize tick — otherwise it runs at interaction frequency (~60/sec) and
    // causes visible stutter.
    function scheduleResolutionCheck() {
        if (resolutionCheckTimer) clearTimeout(resolutionCheckTimer);

        resolutionCheckTimer = setTimeout(() => {
            resolutionCheckTimer = null;
            if (!chartInstance) return;

            const range = getCurrentVisibleLogicalRange() ?? logicalRange ?? getFullLogicalRangeFromData();
            if (!range) return;

            logicalRange = range;

            const nextResolution = drawableResolution(cascadeResolution(currentResolution, getBucketCountsForRange(range), Math.max(chartInstance.getWidth(), 1)));
            if (nextResolution === currentResolution) return;

            currentResolution = nextResolution;
            renderChart({skipAnimation: true});
        }, 200);
    }

    function renderChart(options: {skipAnimation?: boolean} = {}) {
        if (!chartContainer || loading || data.length === 0 || !hasShares) return;
        if (!isChartVisible(chartContainer)) return;

        invalidateTemporalCacheIfNeeded();

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            chartInstance.dispose();
            chartInstance = undefined;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'allocation-history');
            // ECharts draws to a canvas, so a colour has no DOM an E2E could read.
            // Exposing the instance is the only way a test can assert that the
            // hierarchy actually reached the option — same hook, same name, as
            // PriceChartFull.svelte.
            (chartContainer as unknown as Record<string, unknown>).__lfChart = chartInstance;
            needsInitialLayoutStabilityPass = true;
            lastSeriesOrder = null;
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            dataZoomTouchPanHandle = attachDataZoomTouchPan(chartInstance, chartContainer);
        }

        const fullRange = logicalRange ?? getFullLogicalRangeFromData();
        if (!logicalRange) logicalRange = fullRange;

        if (shouldPickInitialResolution && fullRange) {
            currentResolution = drawableResolution(chooseInitialResolution(getBucketCountsForRange(fullRange), Math.max(chartInstance.getWidth(), 1)));
            shouldPickInitialResolution = false;
        }

        const activeDataset = getResolutionDataset(currentResolution);
        const isDark = isDarkTheme();
        const skipAnimation = options.skipAnimation ?? (lastRenderedResolution !== null && lastRenderedResolution !== currentResolution);
        const option = buildChartOption(activeDataset, isDark, skipAnimation);

        // skipAnimation is true exactly when the resolution changed (daily <-> weekly/monthly),
        // where the number of stacked series/points differs from the previous render. If a
        // tooltip is currently showing (user hovering while zooming — the exact gesture that
        // triggers a resolution switch), ECharts can crash inside its internal
        // _showAxisTooltip reading stale series/dataIndex references once the series are
        // replaced via replaceMerge. Hiding the tooltip first clears that internal state safely.
        if (skipAnimation) {
            chartInstance.dispatchAction({type: 'hideTip'});
        }

        // Under `replaceMerge`, ECharts keeps a series whose `id` comes back at the index it
        // had before, so a series that appears in a later render, or a re-ranked one, kept
        // its old place and the stack contradicted the order decided above (verified on
        // ECharts 6 while settling D375). When the order moved, the series are cleared first;
        // the tooltip goes too, for the same reason as above.
        const seriesOrder = ((option.series ?? []) as Array<{id?: string}>).map((entry) => entry.id ?? '').join('\u0000');
        if (lastSeriesOrder !== null && seriesOrder !== lastSeriesOrder) {
            chartInstance.dispatchAction({type: 'hideTip'});
            chartInstance.setOption({series: []}, {replaceMerge: ['series']});
        }
        lastSeriesOrder = seriesOrder;

        suppressDataZoomHandling = true;
        chartInstance.setOption(option, CHART_SERIES_UPDATE_OPTS);
        Promise.resolve().then(() => {
            suppressDataZoomHandling = false;
        });
        if (needsInitialLayoutStabilityPass) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }

        attachDataZoomListener();
        lastRenderedResolution = currentResolution;
    }
</script>

<div class="relative" style="height: {height}">
    <div class="absolute top-2 left-2 z-10 pointer-events-none">
        <ResolutionBadge resolution={currentResolution} />
    </div>

    {#if loading}
        <div class="absolute inset-0 z-10 bg-lf-panel rounded animate-pulse"></div>
    {:else if data.length === 0}
        <div class="absolute inset-0 z-10 flex items-center justify-center text-lf-muted text-sm">
            {$_('common.noData')}
        </div>
    {:else if !hasShares}
        <!-- Every day's slices add up to zero or less (MF-C2): there is no percentage to draw -->
        <div class="absolute inset-0 z-10 flex items-center justify-center px-4 text-center text-lf-muted text-sm" data-testid="allocation-history-no-shares">
            {$_('dashboard.allocationHistoryNoShares')}
        </div>
    {/if}

    <div bind:this={chartContainer} style="height: 100%; width: 100%;" class:invisible={loading || data.length === 0 || !hasShares} data-testid="allocation-history-chart"></div>
</div>
