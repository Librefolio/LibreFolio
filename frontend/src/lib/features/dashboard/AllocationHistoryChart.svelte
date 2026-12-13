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
    import {CHART_ANIMATION_CONFIG, namedPoint} from '$lib/components/charts/echartsAnimationConfig';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import {aggregateLineSeries, cascadeResolution, chooseInitialResolution, mapDateToBucket, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
    import {_, t} from '$lib/i18n';
    import {buildTooltipTheme, buildTooltipHeader, buildTooltipByThreshold, buildTooltipRow, tooltipPositionSide, setupTooltipAutoHide, scheduleFirstRenderStabilityFix, type TooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {getCountryInfo, ensureCountriesLoaded} from '$lib/stores/reference/countryStore';
    import {getSectorEmoji, ensureSectorsLoaded} from '$lib/stores/reference/sectorStore';
    import {getAssetTypeEmoji} from '$lib/features/dashboard/allocationTypeEmoji';
    import {assetTypeFamily, sectorI18nKey} from '$lib/utils/assetTypes';
    import {buildAllocationHierarchy} from '$lib/components/charts/allocationHierarchy';
    import {currentLanguage} from '$lib/stores/app/language';
    import {debug} from '$lib/debug';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {allocationCoverage, allocationRows, allocationWitnessDays, stepHasShares, type AllocationStep} from './allocationHistorySteps';
    import {bucketEndDays} from './growthStepInputs';
    import {dayOfAxisValue, indexHoldingDay} from '$lib/utils/stepSeries';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {formatDay, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
    import {bucketSpanUpTo} from '$lib/components/charts/priceChartHelpers';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {applyLineShape, effectiveLineShape} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
    import {withHexAlpha} from '$lib/theme/colorAlpha';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {rankByAverageWeight} from './allocationRank';
    import {CATEGORY_SEQUENCE, categoryColor, countryColors, COUNTRY_SEQUENCE, isUnclassifiedCountry, sequenceColor} from '$lib/theme/chartCategories';
    import {shadePoles} from '$lib/theme/chartShades';
    import {chartRoles} from '$lib/theme/roleColors';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';

    interface AllocationComponent {
        name: string;
        /** The share in percent; null on a step whose slices add up to zero or less (MF-C2). */
        value: string | null;
        amount: string;
        /** The asset id, on the asset dimension; the cash slice has none. */
        id?: number | null;
    }

    interface AllocationHistoryPoint {
        /** The first day the shares hold (the history is steps, D-P4). */
        date: string;
        /** The last day they hold, inclusive. */
        through: string;
        components: AllocationComponent[];
    }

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

    interface LogicalRange {
        startDate: string;
        endDate: string;
    }

    interface TemporalBucketRow {
        date: string;
        bucketStart: string;
        bucketEnd: string;
        valuesByName: Record<string, number>;
    }

    interface AggregatedAllocationDataset {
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
    interface SeriesStyle {
        id: string;
        color: string;
        members: string[];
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

    // Every category wears its own colour (GR1 of the designer's round 2, D-T17), read through
    // `categoryColor` (lib/theme/chartCategories): a family or a sector is the same colour as in
    // the pie, whatever its rank, in every portfolio, broker and period. The countries have no
    // colour of their own: they take the country sequence by rank (round 3, §1.4), a GR4 shade
    // of it past the fourteenth, never a silent repeat; the unclassified one keeps its own.

    /** Get an emoji/icon label for a category. */
    function getCategoryEmoji(rawName: string): string {
        if (dimension === 'sector') return getSectorEmoji(rawName);
        if (dimension === 'geo') {
            if (rawName === 'Other' || rawName === 'Unknown') return '🏳️';
            return getCountryInfo(rawName).flag_emoji || '🌍';
        }
        if (dimension === 'type') return getAssetTypeEmoji(rawName);
        return '';
    }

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

    /** Localize category label. Temporal resolution pipeline stays fully separate. */
    function localizeName(rawName: string): string {
        if (dimension === 'geo') {
            if (rawName === 'Other' || rawName === 'Unknown') return $_('common.other') || 'Other';
            const info = getCountryInfo(rawName);
            return info.name || rawName;
        }
        if (dimension === 'sector') {
            const key = `sectors.${sectorI18nKey(rawName)}`;
            const localized = $t(key);
            return localized !== key ? localized : rawName;
        }
        if (dimension === 'type') {
            // The engine injects the cash slice as "Liquidity" (capitalized) while every
            // other type is an uppercase enum — normalize so `assets.types.LIQUIDITY`
            // resolves instead of leaking the raw i18n path into the chart.
            const key = `assets.types.${rawName.toUpperCase()}`;
            const localized = $t(key);
            return localized !== key ? localized : rawName;
        }
        return rawName;
    }

    function toUtcDate(value: string): Date {
        return new Date(`${value}T00:00:00Z`);
    }

    function normalizeAxisDate(value: unknown): string | null {
        if (typeof value === 'string') return value.slice(0, 10);
        if (typeof value === 'number') return new Date(value).toISOString().slice(0, 10);
        if (value instanceof Date) return value.toISOString().slice(0, 10);
        return null;
    }

    function getFullLogicalRangeFromData(): LogicalRange | null {
        if (data.length === 0) return null;
        const sorted = sortedSteps();
        return {
            startDate: sorted[0].date,
            endDate: sorted[sorted.length - 1].through,
        };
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
        if (sortedStepsCache?.source !== data) sortedStepsCache = {source: data, steps: [...data].sort((left, right) => left.date.localeCompare(right.date))};
        return sortedStepsCache.steps;
    }

    /**
     * The resolution the chart can draw: a weekly or monthly one needs a row in every bucket, and a history with more buckets
     * than the adapter takes (a date typed in the year 1) draws the steps themselves instead.
     */
    function drawableResolution(resolution: ChartResolution): ChartResolution {
        if (resolution === 'daily') return 'daily';
        const coverage = allocationCoverage(sortedSteps() as AllocationStep[]);
        return coverage && bucketEndDays(coverage, resolution) !== null ? resolution : 'daily';
    }

    /** The steps themselves are the daily resolution, one row per step; the user's line shape (FB-3) decides how they are drawn. */
    const lineShape = () => effectiveLineShape(getGlobalLineShape(), currentResolution === 'daily');
    const isStepped = () => lineShape() === 'steps';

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

    function buildDailyDataset(): AggregatedAllocationDataset {
        const steps = sortedSteps();
        // A step without percentages draws nothing and names no category (MF-C2).
        const categoryNames = [...new Set(steps.filter(stepHasShares).flatMap((point) => point.components.map((component) => component.name)))];
        // One row per step (and the last day of the range), read from the step that holds it: the cost is the steps, not the days.
        return finalizeDataset('daily', allocationRows(steps as AllocationStep[], categoryNames, allocationWitnessDays(steps as AllocationStep[], [])), categoryNames);
    }

    function buildAggregatedDataset(resolution: Exclude<ChartResolution, 'daily'>): AggregatedAllocationDataset {
        const dailyDataset = getResolutionDataset('daily');
        const rowsByDate = new Map<string, TemporalBucketRow>();
        // A bucket with no step starting in it still has its value: the rows get a date at the end of every bucket.
        const steps = sortedSteps() as AllocationStep[];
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

    function getResolutionDataset(resolution: ChartResolution): AggregatedAllocationDataset {
        const cached = aggregatedDataCache.get(resolution);
        if (cached) return cached;

        const dataset = resolution === 'daily' ? buildDailyDataset() : buildAggregatedDataset(resolution);
        aggregatedDataCache.set(resolution, dataset);
        return dataset;
    }

    function getBucketCountsForRange(range: LogicalRange | null): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
        const dailyDataset = getResolutionDataset('daily');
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

    function getRowsIntersectingRange(rows: TemporalBucketRow[], range: LogicalRange | null): TemporalBucketRow[] {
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

    function getRangeFromPercentages(rows: TemporalBucketRow[], start: number, end: number): LogicalRange | null {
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

    function getCurrentVisibleLogicalRange(): LogicalRange | null {
        const dataset = aggregatedDataCache.get(currentResolution);
        if (!chartInstance || !dataset || dataset.rows.length === 0) return logicalRange;

        let rawStart: unknown;
        let rawEnd: unknown;

        try {
            const option = chartInstance.getOption() as any;
            const dataZoom = option?.dataZoom?.[0];
            rawStart = dataZoom?.startValue;
            rawEnd = dataZoom?.endValue;

            if (rawStart == null || rawEnd == null) {
                const start = typeof dataZoom?.start === 'number' ? dataZoom.start : 0;
                const end = typeof dataZoom?.end === 'number' ? dataZoom.end : 100;
                return getRangeFromPercentages(dataset.rows, start, end);
            }
        } catch (_) {
            return logicalRange;
        }

        const startDate = normalizeAxisDate(rawStart);
        const endDate = normalizeAxisDate(rawEnd);
        if (!startDate || !endDate) return logicalRange;

        const firstIndex = findRowIndexAtOrAfter(dataset.rows, startDate);
        const lastIndex = findRowIndexAtOrBefore(dataset.rows, endDate);
        const firstRow = dataset.rows[Math.min(firstIndex, lastIndex)];
        const lastRow = dataset.rows[Math.max(firstIndex, lastIndex)];

        return {
            startDate: firstRow.bucketStart,
            endDate: lastRow.bucketEnd,
        };
    }

    function buildDataZoomOption(dataset: AggregatedAllocationDataset, range: LogicalRange | null): Record<string, unknown>[] {
        const baseDataZoom = {type: 'inside', ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG};
        const visibleRows = getRowsIntersectingRange(dataset.rows, range);
        if (visibleRows.length === 0) return [{...baseDataZoom, start: 0, end: 100}];
        return [
            {
                ...baseDataZoom,
                startValue: visibleRows[0].date,
                endValue: visibleRows[visibleRows.length - 1].date,
            },
        ];
    }

    function formatMonthLabel(date: string): string {
        return new Intl.DateTimeFormat(uiLocale(), {
            month: 'long',
            year: 'numeric',
            timeZone: 'UTC',
        }).format(toUtcDate(date));
    }

    /**
     * Every day of the header is written in the interface language, never as raw ISO (plan 52, C2). The week
     * still running ends on its last day with data, never on the Sunday still to come: the price charts' rule.
     */
    function buildAllocationTooltipHeader(row: TemporalBucketRow, mutedColor: string): string {
        if (currentResolution === 'weekly') {
            const span = bucketSpanUpTo(row.date, row);
            return (
                buildTooltipHeader($t('chart.tooltip.weekRange', {values: {start: formatDay(span.bucketStart), end: formatDay(span.bucketEnd)}}), mutedColor, {from: span.bucketStart, to: span.bucketEnd}) +
                buildTooltipHeader($t('chart.tooltip.valueAt', {values: {date: formatDay(row.date)}}), mutedColor)
            );
        }

        if (currentResolution === 'monthly') {
            return buildTooltipHeader($t('chart.tooltip.monthLabel', {values: {month: formatMonthLabel(row.bucketStart)}}), mutedColor, {from: row.bucketStart, to: row.date}) + buildTooltipHeader($t('chart.tooltip.valueAt', {values: {date: formatDay(row.date)}}), mutedColor);
        }

        return buildTooltipHeader(formatDayWithWeekday(row.date), mutedColor, {from: row.date, to: row.date});
    }

    function getDisplayName(rawName: string): string {
        const emoji = getCategoryEmoji(rawName);
        const localized = localizeName(rawName);
        return emoji ? `${emoji} ${localized}` : localized;
    }

    /** One entry per asset family, in the hierarchy's group order, with the family's own colour and its raw members. */
    function familyStyling(dataset: AggregatedAllocationDataset, isDark: boolean): SeriesStyle[] {
        const hierarchy = buildAllocationHierarchy(
            dataset.sortedNames.map((name) => ({key: name, weight: dataset.avgWeights[name] ?? 0, item: name})),
            // One area per family and no shades (D375): a member never needs a colour of its own here.
            {resolvePrimary: assetTypeFamily, colorOf: (primary) => categoryColor('type', primary, isDark, chartContainer), shade: (base) => base},
        );
        const families: SeriesStyle[] = [];
        for (const entry of hierarchy) {
            const current = families[families.length - 1];
            // A group's first member has depth 0, so its colour is the family's own.
            if (current && current.id === entry.primary) current.members.push(entry.item);
            else families.push({id: entry.primary, color: entry.color, members: [entry.item]});
        }
        return families;
    }

    /**
     * One entry per asset, named as sent. An asset takes the colour of its rank in `colorRanks` (the pie's rule: the
     * designer's sequence, a shade of it past the last); the cash slice, which has no id, keeps the Liquidity colour,
     * and an id without a rank the Unknown one.
     */
    function assetStyling(dataset: AggregatedAllocationDataset, isDark: boolean): SeriesStyle[] {
        const idByName = new Map<string, number | null>();
        for (const point of data) for (const component of point.components) if (!idByName.has(component.name) || idByName.get(component.name) == null) idByName.set(component.name, component.id ?? null);
        const poles = shadePoles(isDark, chartRoles(isDark, chartContainer).color('--lf-surface-card'));
        return dataset.sortedNames.map((name) => {
            const id = idByName.get(name) ?? null;
            const rank = id == null ? undefined : colorRanks?.get(id);
            const color = id == null ? categoryColor('type', 'Liquidity', isDark, chartContainer) : rank === undefined ? categoryColor('type', 'Unknown', isDark, chartContainer) : sequenceColor(CATEGORY_SEQUENCE, rank, isDark, poles, chartContainer);
            return {id: name, color, members: [name]};
        });
    }

    /**
     * One entry per sector, or per country, each with its colour. A sector wears its own; a country has none: it takes
     * the country sequence (§1.4) by rank among the classified countries, a GR4 shade of it past the fourteenth (GR5),
     * while the unclassified one keeps its own colour.
     */
    function keyedStyling(dataset: AggregatedAllocationDataset, isDark: boolean): SeriesStyle[] {
        if (dimension === 'asset') return assetStyling(dataset, isDark);
        if (dimension === 'sector') return dataset.sortedNames.map((name) => ({id: name, color: categoryColor('sector', name, isDark, chartContainer), members: [name]}));
        const poles = shadePoles(isDark, chartRoles(isDark, chartContainer).color('--lf-surface-card'));
        const rounds = COUNTRY_SEQUENCE.length * 7;
        // The caller's order first (a profile ranks over its whole history, whatever the resolution), then the rest in the chart's own.
        const order = colorOrder ? [...colorOrder, ...dataset.sortedNames.filter((name) => !colorOrder.includes(name))] : dataset.sortedNames;
        const colors = countryColors(order, isDark, poles, chartContainer);
        const rank = order.filter((name) => !isUnclassifiedCountry(name)).length;
        const styling = dataset.sortedNames.map((name) => ({id: name, color: colors.get(name) ?? categoryColor('sector', 'Unknown', isDark, chartContainer), members: [name]}));
        // The sequence and its six shades give 98 colours: past them a colour comes back. Announce it rather than let it pass.
        if (rank > rounds) debug.warn('AllocationHistoryChart', `${rank} countries for ${rounds} distinct colours: ${rank - rounds} repeat an earlier colour`);
        return styling;
    }

    /**
     * The type tooltip under D375: families ranked by the day's value, then, under a family,
     * the members present that day — the generic one first, captioned as the pie captions it,
     * then the subtypes by value. A family holding only its own key is a single row. More
     * than six families: the top five and the rest summed, as before.
     */
    function buildFamilyTooltipRows(styling: readonly SeriesStyle[], dataset: AggregatedAllocationDataset, idx: number, theme: TooltipTheme, remainingLabel: string): string {
        const valueAt = (key: string) => dataset.rawDataByName[key]?.[idx] ?? 0;
        const percent = (value: number) => formatPercent(value, {digits: 1, signed: false});
        const families = styling
            .map((family) => {
                const members = family.members.map((key) => ({key, value: valueAt(key), pure: key.toUpperCase() === family.id})).filter((member) => Math.abs(member.value) > 0.01);
                return {...family, members, value: members.reduce((sum, member) => sum + member.value, 0)};
            })
            .filter((family) => Math.abs(family.value) > 0.01)
            .sort((left, right) => right.value - left.value);
        // Negative cash (decision 49) is listed on its own, after the positives: the top-five rule and «Remaining» count
        // the positive families only, so an overdraft is never folded into a sum of holdings.
        const positives = families.filter((family) => family.value > 0);
        const negatives = families.filter((family) => family.value < 0);
        const shown = positives.length <= 6 ? positives : positives.slice(0, 5);
        const rest = positives.slice(shown.length);

        const familyHtml = (family: (typeof families)[number]): string => {
            let rows = buildTooltipRow(escapeHtml(getDisplayName(family.id)), percent(family.value), family.color);
            if (!(family.members.length === 1 && family.members[0].pure)) {
                const ordered = [...family.members].sort((left, right) => (left.pure !== right.pure ? (left.pure ? -1 : 1) : right.value - left.value));
                for (const member of ordered) {
                    const label = member.pure ? $t('dashboard.allocationGeneric', {values: {type: localizeName(family.id)}}) : getDisplayName(member.key);
                    rows += `<div data-allocation-member="${escapeHtml(member.key)}" style="padding-left:16px">${buildTooltipRow(escapeHtml(label), percent(member.value))}</div>`;
                }
            }
            return `<div data-allocation-family="${escapeHtml(family.id)}">${rows}</div>`;
        };

        let html = shown.map(familyHtml).join('');
        if (rest.length > 0) {
            const sum = rest.reduce((total, family) => total + family.value, 0);
            html += buildTooltipRow(escapeHtml(`${remainingLabel} (${rest.length})`), percent(sum), theme.mutedColor);
        }
        return html + negatives.map(familyHtml).join('');
    }

    function buildChartOption(dataset: AggregatedAllocationDataset, isDark: boolean, skipAnimation: boolean): echarts.EChartsOption {
        const neutrals = chartNeutrals(isDark, chartContainer);
        const textColor = neutrals.dashboard.text;
        const gridColor = neutrals.dashboard.gridLine;
        const tooltipBg = neutrals.tooltip.box.background;
        const tooltipBorder = neutrals.tooltip.box.border;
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

        // Order and colour are decided together, once, and consumed by both the
        // series and the tooltip — they must not drift apart.
        //
        // By type, one area per family (D375, developer, 05/10/2026: «Una sola area per
        // famiglia (ETF = somma di tutti), con i sottotipi solo nel tooltip»). The family
        // order is the pie's, from buildAllocationHierarchy by vehicle, and so is its colour,
        // its own (GR1); no member is shaded here, so the stack never shows two
        // near-identical bands that read as an overlap.
        //
        // Deliberately not cached on the dataset: the dataset survives theme
        // changes, the colours do not.
        const styling: SeriesStyle[] = dimension === 'type' ? familyStyling(dataset, isDark) : keyedStyling(dataset, isDark);

        const series: echarts.SeriesOption[] = applyLineShape(
            styling.map(({id, color, members}) => {
                const emoji = getCategoryEmoji(id);
                const averageWeight = members.reduce((sum, member) => sum + (dataset.avgWeights[member] ?? 0), 0);
                const showLabel = averageWeight >= 3 && emoji;

                return {
                    id,
                    name: getDisplayName(id),
                    type: 'line',
                    stack: 'allocation',
                    // Positives stack up from 0, a negative cash share down from it (decision 49): said, not left to the default.
                    stackStrategy: 'samesign',
                    data:
                        members.length === 1
                            ? dataset.seriesDataByName[members[0]]
                            : dataset.rows.map((row) =>
                                  namedPoint(
                                      row.date,
                                      members.reduce((sum, member) => sum + (row.valuesByName[member] ?? 0), 0),
                                  ),
                              ),
                    symbol: 'none',
                    lineStyle: {color, width: 1, opacity: 0.7},
                    areaStyle: {color: withHexAlpha(color, '88')},
                    itemStyle: {color},
                    emphasis: {focus: 'series'},
                    label: showLabel
                        ? {
                              show: true,
                              position: 'inside',
                              formatter: () => emoji,
                              fontSize: 14,
                              color: neutrals.allocation.historyAreaLabel,
                              textShadowColor: neutrals.allocation.historyAreaLabelShadow,
                              textShadowBlur: 2,
                          }
                        : {show: false},
                };
            }),
            lineShape(),
        );
        // The stretch the caller asks to see (87 B3), on the first area: one shade over the whole stack
        if (highlight && series.length > 0) {
            const focus = chartRoles(isDark, chartContainer).color('--lf-focus');
            series[0] = {...series[0], markArea: {silent: true, itemStyle: {color: withHexAlpha(focus, '22'), borderColor: focus, borderWidth: 1}, data: [[{xAxis: highlight.from}, {xAxis: highlight.through}]]}} as echarts.SeriesOption;
        }

        return {
            ...(skipAnimation ? {animation: false, animationDuration: 0, animationDurationUpdate: 0} : CHART_ANIMATION_CONFIG),
            backgroundColor: 'transparent',
            grid: {left: '3%', right: gridRight, bottom: '40px', top: '10px', containLabel: true},
            tooltip: {
                trigger: 'axis',
                // Bugfix: `appendToBody` moves the tooltip DOM to `document.body`, which
                // requires ECharts/zrender to convert our chart-local position into
                // document-absolute coordinates (accounting for scroll) — the exact same
                // class of bug already fixed once in PriceChartFull.svelte (see commit
                // fcdd89e8: "Fix mobile tooltip scroll offset ... instead of
                // cursor-relative positioning that shifted with vertical scroll") and again
                // in GrowthChart.svelte, by dropping `appendToBody` entirely. Without it,
                // the tooltip stays nested inside this chart's own container (forced to
                // `position:relative`), scrolling as ONE unit with the rest of the page —
                // no coordinate conversion needed at all, so it can't drift out of sync
                // with scroll. Not needed for clipping either: this card (AllocationPanel)
                // has no `overflow-hidden` ancestor around the chart itself.
                confine: true,
                position: tooltipPositionSide,
                // `snap: false`: the pointer's own day, which the tooltip of a step line reads (`pointedDay`).
                axisPointer: {type: 'line', snap: false, lineStyle: {color: neutrals.axisPointer.line}},
                backgroundColor: tooltipBg,
                borderColor: tooltipBorder,
                borderWidth: 1,
                textStyle: {color: neutrals.tooltip.box.text, fontSize: 12},
                formatter: (params: unknown) => {
                    const items = Array.isArray(params) ? params : [params];
                    // The steps themselves: the row holding the day the pointer is on, not the drawn row nearest to it.
                    const day = isStepped() ? pointedDay : null;
                    const idx = day !== null ? indexHoldingDay(dataset.rows, day) : ((items[0] as {dataIndex?: number} | undefined)?.dataIndex ?? 0);
                    const row = dataset.rows[idx];
                    if (!row) return '';

                    const theme = buildTooltipTheme(isDark, chartContainer);
                    const header = buildAllocationTooltipHeader(day !== null ? {...row, date: day, bucketStart: day, bucketEnd: day} : row, theme.mutedColor);
                    const remainingLabel = $_('common.remaining') || 'Remaining';
                    if (dimension === 'type') return header + buildFamilyTooltipRows(styling, dataset, idx, theme, remainingLabel);

                    const allItems = styling
                        .map(({id, color}) => ({
                            name: getDisplayName(id),
                            value: dataset.rawDataByName[id]?.[idx] ?? 0,
                            color,
                        }))
                        .filter((item) => Math.abs(item.value) > 0.01);
                    // Negative cash (decision 49) gets its own rows, after the others: a share below zero is never part of «Remaining».
                    const negativeRows = allItems
                        .filter((item) => item.value < 0)
                        .map((item) => buildTooltipRow(escapeHtml(item.name), formatPercent(item.value, {digits: 1, signed: false}), item.color))
                        .join('');

                    return (
                        header +
                        buildTooltipByThreshold(
                            allItems.filter((item) => item.value > 0),
                            3,
                            theme,
                            remainingLabel,
                        ) +
                        negativeRows
                    );
                },
            },
            legend: {
                bottom: 0,
                left: 'center',
                textStyle: {color: textColor, fontSize: 14},
                itemWidth: 12,
                itemHeight: 8,
                type: 'scroll',
                width: '90%',
                pageTextStyle: {color: textColor},
                pageIconColor: textColor,
                pageIconInactiveColor: neutrals.legendPageIconInactive,
            },
            dataZoom: buildDataZoomOption(dataset, logicalRange),
            xAxis: {
                type: 'time',
                axisPointer: {snap: false},
                ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                axisLabel: {color: textColor, fontSize: 14, rotate: 0, formatter: xAxisPolicy.formatter, ...(xAxisPolicy.axisLabel ?? {})},
                axisLine: {lineStyle: {color: gridColor}},
                splitLine: {show: false},
            },
            yAxis: {
                type: 'value',
                // Shares of the NET total: with negative cash the positives add up above 100 and the cash sits below 0
                // (decision 49), so the bounds follow the stack, to the next ten. Within a point of 0–100 they stay there:
                // shares rounded to two decimals can add up to 100.01, which must not open a new band of axis.
                min: (extent: {min: number}) => (extent.min >= -1 ? 0 : Math.floor(extent.min / 10) * 10),
                max: (extent: {max: number}) => (extent.max <= 101 ? 100 : Math.ceil(extent.max / 10) * 10),
                axisLabel: {color: textColor, fontSize: 14, formatter: (value: number) => formatPercent(value, {digits: 2, signed: false, trim: true})},
                axisLine: {show: false},
                splitLine: {lineStyle: {color: gridColor, type: 'dashed'}},
            },
            series,
        };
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
