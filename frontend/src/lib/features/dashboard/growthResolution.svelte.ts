/**
 * The resolution, the zoom window and the candle-width ladder of GrowthChart (FS-E8): what the chart is drawn at.
 *
 * - **The cascade** (Value, %, the P&L line): the resolution the visible days call for (daily, weekly, monthly, yearly),
 *   chosen once per history and again when a zoom or a resize settles, one aggregation per resolution, memoised on the
 *   identity of the inputs.
 * - **The ladder** (Candles, Income): the width in days of one candle or bar, the user's choice among the rungs the plot
 *   can draw, and its axis labels, planned on the measured grid.
 * - **The window**: the days on screen, kept across a redraw, placed on the buckets of whichever grid is drawn.
 * - **The view the chart opens on**: the mode and the P&L submode the user left it in, kept per user.
 * - **The plot's geometry**, read back from the laid-out grid: the controls line up with it and the ladder's offer
 *   depends on its width.
 *
 * Created once by the component, during its initialisation; every input is a getter, read when it is needed, so the
 * memo keeps the identity of the component's `aggregationInputs`. The chart is the component's: this module reads it
 * and sends only the ladder's axis.
 *
 * @module lib/features/dashboard/growthResolution
 */
import type {ECharts} from '$lib/components/charts/echarts';
import {echarts} from '$lib/components/charts/echarts';
import {zoomPercentOf} from '$lib/components/charts/chartCoreHelpers';
import {effectiveLineShape, type LineShape} from '$lib/components/charts/lineShape';
import {cascadeResolution, chooseInitialResolution, type ChartGrammar, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
import {todayIso} from '$lib/utils/dateOnly';
import {CANDLE_WIDTH_UNIT, offeredCandleWidths, reconcileCandleWidth} from './growthCandleLadder';
import {buildLadderData, buildResolutionData, buildZoomWindow, cascadeIndicesAt, countBuckets, ladderIndicesAt, type AggregatedResolutionData, type AggregationInputs, type CandleWidth} from './growthChartData';
import {clampGrowthLogicalRange, type GrowthLogicalRange} from './growthChartRange';
import {planLadderAxis, ladderAxisOption, type LadderAxisPlan} from './growthLadderAxis';
import {bucketEndDays, buildAggregationInputs, rungWitnessDays, type StepSources} from './growthStepInputs';
import type {GrowthMode, PnlSubmode} from './growthChartSeries';
import type {Translate} from './growthChartTooltip';
import {getUserStorage, setUserStorage} from '$lib/utils/storage';

// The mode and the P&L submode persist per user, with one key shared by Dashboard and
// Broker detail (AllocationPanel and PositionsPanel do the same). The candle width is
// deliberately NOT persisted: every entry into the ladder applies its opening rule.
const MODE_STORAGE_KEY = 'dashboard-growth-mode';
const SUBMODE_STORAGE_KEY = 'dashboard-growth-pnl-submode';

/** The view the user left the chart in: the grid it opens on (the cascade, or the ladder of Candles and Income). */
export function restoredGrowthView(): {mode: GrowthMode; submode: PnlSubmode} {
    const mode = getUserStorage(MODE_STORAGE_KEY, 'eur');
    const submode = getUserStorage(SUBMODE_STORAGE_KEY, 'line');
    return {mode: mode === 'pct' || mode === 'pnl' ? mode : 'eur', submode: submode === 'candles' || submode === 'income' ? submode : 'line'};
}

/** Keep the user's pick of mode or submode for the next visit. */
export function rememberGrowthView(view: {mode?: GrowthMode; submode?: PnlSubmode}): void {
    if (view.mode) setUserStorage(MODE_STORAGE_KEY, view.mode);
    if (view.submode) setUserStorage(SUBMODE_STORAGE_KEY, view.submode);
}

/** What the module reads from the component, each read when it is needed. */
interface GrowthResolutionSources {
    /** The inputs of the pipeline: the memo is keyed on their identity. */
    aggregationInputs: () => AggregationInputs;
    /** What the inputs are built from, for a coarser grid that needs a date in every bucket. */
    stepSources: () => StepSources;
    /** The days the report covers: its range, else what the history spans. */
    coveredDays: () => {start: string; end: string} | null;
    /** The chart, while the host holds one. */
    chart: () => ECharts | undefined;
    /** Candles or Income: the ladder draws the chart. */
    ladderActive: () => boolean;
    /** The Income submode is on screen. */
    incomeView: () => boolean;
    /** The cascade's grammar: candles need a far wider slot than a line. */
    grammar: () => ChartGrammar;
    /** The interface language's translator, for the ladder's axis labels. */
    translate: () => Translate;
    /** Mounted on a restored Income view: the ladder applies its opening rule at the first drawing. */
    incomeOpening: boolean;
}

/** The window a drawing places its data on, and the aggregation it draws. */
interface GrowthDrawingWindow {
    logicalRange: GrowthLogicalRange;
    activeData: AggregatedResolutionData;
    zoomWindow: {start: number; end: number};
}

export function createGrowthResolution(sources: GrowthResolutionSources) {
    const aggregationInputs = $derived(sources.aggregationInputs());
    const stepSources = $derived(sources.stepSources());
    const coveredDays = $derived(sources.coveredDays());
    const dates = $derived(aggregationInputs.dates);

    let candleWidth: CandleWidth = $state('1W');
    /** True until the ladder has picked its own opening rung; see reconcileCandleWidth(). */
    let candleWidthPending = $state(true);
    /** Set on every entry into Income — mounting on a restored Income, or switching into it —
     *  and consumed by reconcileCandleWidth(), so a redraw inside Income keeps the user's pick. */
    let incomeOpeningPending = sources.incomeOpening;
    let currentResolution: ChartResolution = $state('daily');
    let lastSyncedGrammar: ChartGrammar | null = null;
    let visibleStartDate: string | null = null;
    let visibleEndDate: string | null = null;
    let resolutionResetPending = true;

    /**
     * Fallback for the plot's left edge, used only until ECharts has laid the grid out once.
     *
     * The grid itself does not use it: `grid.left` is `'3%'` with `containLabel: true`, so
     * ECharts draws the y tick labels inside that inset and the real plot starts at
     * `3% of the width + the widest label`. That edge is measured from the laid-out grid
     * into `plotLeftPx` below, and the overlays follow the measurement. A px constant used
     * to be the grid's `left` as well; once the overlays measured, it only left an empty
     * gutter before the labels (developer review, on mobile).
     */
    const PLOT_LEFT_FALLBACK_PX = 52;
    /** Measured left edge of the plotting rectangle; see syncPlotGeometry(). */
    let plotLeftPx = $state(PLOT_LEFT_FALLBACK_PX);
    /** Measured width of the plotting rectangle; drives the candle-width availability rule. */
    let plotWidthPxMeasured = $state(0);
    /** Measured room between the plot's right edge and the canvas edge: how far the ladder's
     *  last label may reach before the canvas clips it. Read only by the axis planner. */
    let plotRightRoomPx = 0;
    /**
     * Measured TOP of the plotting rectangle — where the highest y-axis label sits.
     *
     * The overlays used to start at the top of the canvas, which put them a few pixels
     * below that label: mathematically adjacent, visually unaligned. Centring them on the
     * measured grid top lines them up with the label a reader actually compares them to.
     */
    let plotTopPx = $state(0);
    /** Which rungs the current geometry can draw: `offeredCandleWidths` holds the rules. */
    const availableCandleWidths = $derived.by(() => offeredCandleWidths({dayCount: dates.length, covered: coveredDays, plotPx: plotWidthPxMeasured, income: sources.ladderActive() && sources.incomeView()}));

    const resolutionCache = new Map<ChartResolution, {inputs: AggregationInputs; data: AggregatedResolutionData}>();
    /**
     * Same identity-keyed memo as resolutionCache, for the ladder branch — keyed on the day as
     * well, because which period is still in progress depends on it: a page left open past
     * midnight must not keep yesterday's current period.
     */
    const ladderCache = new Map<CandleWidth, {inputs: AggregationInputs; today: string; data: AggregatedResolutionData}>();
    let activeChartData: AggregatedResolutionData | null = null;
    function resetResolutionState(preservedRange: GrowthLogicalRange | null = null) {
        resolutionCache.clear();
        ladderCache.clear();
        lastSyncedGrammar = null;
        activeChartData = null;
        currentResolution = 'daily';
        resolutionResetPending = true;
        const nextRange = clampGrowthLogicalRange(preservedRange, dates);
        visibleStartDate = nextRange?.startDate ?? null;
        visibleEndDate = nextRange?.endDate ?? null;
    }

    function ensureLogicalRange(): {startDate: string; endDate: string} | null {
        if (dates.length === 0) return null;
        visibleStartDate ??= dates[0];
        visibleEndDate ??= dates[dates.length - 1];
        return {startDate: visibleStartDate, endDate: visibleEndDate};
    }

    /**
     * The resolution the chart can draw: a weekly or monthly one needs a date in every bucket, and a range with more buckets
     * than `MAX_EXTRA_WITNESS_DAYS` (a date typed in the year 1) draws the steps themselves instead.
     */
    function drawableResolution(resolution: ChartResolution): ChartResolution {
        if (resolution === 'daily' || !coveredDays) return 'daily';
        return bucketEndDays(coveredDays, resolution) === null ? 'daily' : resolution;
    }

    /** The entry is the steps themselves: the daily resolution of the density cascade, never the ladder. */
    function isStepData(entry: AggregatedResolutionData | null): boolean {
        return entry !== null && !entry.ladder && entry.resolution === 'daily';
    }

    /** The shape the entry is drawn in: the user's choice (FB-3), with steps only where the points are steps. */
    function shapeOf(entry: AggregatedResolutionData | null): LineShape {
        return effectiveLineShape(getGlobalLineShape(), isStepData(entry));
    }

    function isStepped(entry: AggregatedResolutionData | null): boolean {
        return shapeOf(entry) === 'steps';
    }

    function getResolutionData(resolution: ChartResolution): AggregatedResolutionData {
        // Identity check, not an equality list: `aggregationInputs` is rebuilt by Svelte
        // whenever any input changes, so a stale entry cannot be returned by construction.
        const inputs = aggregationInputs;
        const cached = resolutionCache.get(resolution);
        if (cached && cached.inputs === inputs) return cached.data;

        // A coarser resolution has a date in every bucket: the inputs are built again with the bucket ends.
        const extra = resolution !== 'daily' && coveredDays ? bucketEndDays(coveredDays, resolution) : null;
        const entry = buildResolutionData(extra ? buildAggregationInputs(stepSources, extra) : inputs, resolution);
        resolutionCache.set(resolution, {inputs, data: entry});
        return entry;
    }

    /**
     * Ladder branch of the same memo: identical shape, identical invalidation discipline
     * (identity of `aggregationInputs`), different bucket builder (`buildLadderData`).
     */
    function getLadderData(width: CandleWidth): AggregatedResolutionData {
        const inputs = aggregationInputs;
        const today = todayIso();
        const cached = ladderCache.get(width);
        if (cached && cached.inputs === inputs && cached.today === today) return cached.data;

        // Each period of the rung has a date at both its edges: the inputs are built again with them.
        const extra = coveredDays ? rungWitnessDays(coveredDays, width) : null;
        const entry = buildLadderData(extra ? buildAggregationInputs(stepSources, extra) : inputs, width, today);
        ladderCache.set(width, {inputs, today, data: entry});
        return entry;
    }

    /** The aggregation the current mode should render: ladder for candles/income, density
     *  cascade for everything else. One entry point, so callers never choose. */
    function getActiveAggregation(): AggregatedResolutionData {
        return sources.ladderActive() ? getLadderData(candleWidth) : getResolutionData(currentResolution);
    }

    function computeBucketCounts(startDate: string, endDate: string): {dailyCount: number; weeklyCount: number; monthlyCount: number; yearlyCount: number} {
        return countBuckets(dates, startDate, endDate);
    }

    function getZoomPercent(): {start: number; end: number} {
        return zoomPercentOf(sources.chart());
    }

    function getLogicalRangeFromChart(): {startDate: string; endDate: string} | null {
        const entry = activeChartData;
        // A cascade entry is only readable at the resolution it was built for; a ladder
        // entry carries its own buckets, whatever the cascade's resolution says.
        if (!entry || (!entry.ladder && entry.resolution !== currentResolution)) return null;
        if (entry.buckets.length === 0) return null;

        const {start, end} = getZoomPercent();
        // Each window is read the way its axis draws it: the ladder's categories by index,
        // the cascade's time axis in time.
        const {startIndex, endIndex} = entry.ladder ? ladderIndicesAt(entry, start, end) : cascadeIndicesAt(entry, start, end);
        const startBucket = entry.buckets[startIndex];
        const endBucket = entry.buckets[endIndex];

        return {
            startDate: startBucket.bucketStart,
            endDate: endBucket.bucketEnd,
        };
    }

    /** Key of the ladder axis plan on screen; null while none is (fresh instance, cascade option). */
    let lastLadderPlanKey: string | null = null;

    /**
     * Painted width of a ladder axis label: the axis' 14 px, in the chart's font family.
     *
     * WHY lazy: the family is read from the chart model at the first measure of a plan (there is
     * no model before the first option, and then nothing to measure), and `echarts.format` only
     * inside the call, so a test that mocks ECharts without it still mounts the chart.
     */
    function ladderLabelMeasure(): (text: string) => number {
        let font: string | undefined;
        return (text) => {
            if (font === undefined) {
                const family = (sources.chart() as unknown as {getModel?: () => {get?: (path: string[]) => unknown} | undefined} | undefined)?.getModel?.()?.get?.(['textStyle', 'fontFamily']);
                font = `14px ${typeof family === 'string' && family !== '' ? family : 'sans-serif'}`;
            }
            return echarts.format.getTextRect(text, font).width;
        };
    }

    /**
     * The ladder axis plan for `entry` seen through `zoom`, on the grid measured last.
     *
     * The window is passed in, not read from the chart: a render plans the window it is
     * about to send, which the chart does not hold yet. The planner rounds the fractional
     * indices the way ECharts snaps a category window, and returns an empty plan (key '')
     * while the grid is not measured.
     */
    function planLadderFor(entry: AggregatedResolutionData, zoom: {start: number; end: number}): LadderAxisPlan {
        const t = sources.translate();
        const last = Math.max(entry.buckets.length - 1, 0);
        return planLadderAxis({
            closingDates: entry.dates,
            firstDate: entry.buckets[0]?.bucketStart ?? '',
            visibleStartIndex: (zoom.start / 100) * last,
            visibleEndIndex: (zoom.end / 100) * last,
            plotWidthPx: plotWidthPxMeasured,
            leftRoomPx: plotLeftPx,
            rightRoomPx: plotRightRoomPx,
            locale: uiLocale(),
            rung: entry.rung ?? candleWidth,
            quarterLabel: (quarter) => t('dashboard.pnlAxisQuarter', {values: {quarter}}),
            labelWithYear: (label, year) => t('dashboard.pnlAxisWithYear', {values: {label, year}}),
            measureLabelPx: ladderLabelMeasure(),
        });
    }

    /**
     * Re-plan the ladder axis for the window on screen, and send it only when the plan
     * changed — as an `{xAxis}`-only option. A zoom calls this, so the update must not
     * carry `dataZoom` (it would fight the gesture) nor series (nothing moved).
     */
    function refreshLadderAxis(zoom: {start: number; end: number} = getZoomPercent()) {
        const entry = activeChartData;
        const chartInstance = sources.chart();
        if (!chartInstance || !sources.ladderActive() || !entry?.ladder) return;
        const plan = planLadderFor(entry, zoom);
        if (plan.key === lastLadderPlanKey) return;
        lastLadderPlanKey = plan.key;
        chartInstance.setOption({xAxis: ladderAxisOption(plan)});
    }

    /** Keep the selection honest when the geometry moves (the rules are `reconcileCandleWidth`'s). */
    function reconcileWidth() {
        const next = reconcileCandleWidth({candleWidth, candleWidthPending, incomeOpeningPending, incomeView: sources.incomeView(), offered: availableCandleWidths});
        candleWidth = next.candleWidth;
        candleWidthPending = next.candleWidthPending;
        incomeOpeningPending = next.incomeOpeningPending;
    }

    /** Take the user's pick among the rungs on offer; false for a rung the geometry cannot draw. The chart then redraws. */
    function selectCandleWidth(width: CandleWidth): boolean {
        if (!availableCandleWidths.includes(width)) return false;
        candleWidth = width;
        candleWidthPending = false;
        return true;
    }

    /**
     * Read the laid-out grid rectangle back from ECharts and publish its left edge and
     * width, so the floating overlays align with the PLOT instead of with an assumption
     * about how wide the tick labels are.
     *
     * Measuring beats computing here: with `containLabel: true` the gutter is derived
     * from the widest rendered label, which depends on the formatter, the font, the
     * locale and the data — every one of which can change without this file changing.
     */
    function syncPlotGeometry() {
        const chartInstance = sources.chart();
        if (!chartInstance) return;
        const rect = (chartInstance as unknown as {getModel?: () => {getComponent?: (t: string) => {coordinateSystem?: {getRect?: () => {x: number; y: number; width: number}}} | undefined}}).getModel?.()?.getComponent?.('grid')?.coordinateSystem?.getRect?.();
        if (!rect || !Number.isFinite(rect.x) || !Number.isFinite(rect.width)) return;
        plotLeftPx = Math.round(rect.x);
        plotWidthPxMeasured = Math.round(rect.width);
        plotRightRoomPx = Math.max(0, Math.round(chartInstance.getWidth() - rect.x - rect.width));
        if (Number.isFinite(rect.y)) plotTopPx = Math.round(rect.y);
    }

    let lastHistoryRef: unknown = null;
    /**
     * First|last day of the data currently on screen.
     *
     * Tracked separately from `lastHistoryRef` because the two answer different
     * questions: the reference says "is this a new array", the domain says "is this a
     * different PERIOD". Preserving the user's zoom is right for the first and wrong for
     * the second — see the reset below.
     */
    let lastDomainKey: string | null = null;

    /**
     * A new history array: the cascade starts again on it.
     * Keeping the visible window across a data refresh is a courtesy; keeping it
     * across a RANGE CHANGE is a bug. `clampGrowthLogicalRange` narrows a window
     * to the new domain but never widens it, so switching 3M -> 1Y left the old
     * three-month window sitting inside a one-year domain: no expansion, and the
     * user had to scroll to find the rest of their own data. The dashed reference
     * line, anchored to the first visible day, stayed on the old day for the same
     * reason.
     *
     * So the window is preserved only when the PERIOD is unchanged — a re-fetch,
     * a sync, a currency switch — and dropped when the period itself moved.
     */
    function followHistory(history: unknown) {
        if (history === lastHistoryRef) return;
        const domainKey = dates.length > 0 ? `${dates[0]}|${dates[dates.length - 1]}` : '';
        const periodChanged = lastDomainKey !== null && domainKey !== lastDomainKey;
        const preservedRange = periodChanged ? null : getLogicalRangeFromChart();

        lastHistoryRef = history;
        lastDomainKey = domainKey;
        resetResolutionState(preservedRange);
    }

    /**
     * Unit letter for a rung, resolved through four LITERAL translation calls.
     *
     * A key assembled from a template literal works at runtime and is invisible to the
     * project's own i18n sweep, which extracts literal arguments and
     * then checks that every referenced key resolves in all four locales. A key built at
     * runtime is never extracted, so it is never checked: the four keys happened to exist
     * everywhere, but nothing would have said so if one had not.
     *
     * Verbose on purpose. The guarantee is worth more than the four lines.
     */
    function candleWidthUnit(w: CandleWidth): string {
        const t = sources.translate();
        const unit = CANDLE_WIDTH_UNIT[w];
        if (unit === 'days') return t('datePicker.granularity.daysShort');
        if (unit === 'weeks') return t('datePicker.granularity.weeksShort');
        if (unit === 'months') return t('datePicker.granularity.monthsShort');
        return t('datePicker.granularity.yearsShort');
    }
    /** A rung's caption, `1W` or `3M` in the interface language: the ladder's buttons and the tooltip write it. */
    function candleWidthLabel(w: CandleWidth): string {
        return `${w.slice(0, -1)}${candleWidthUnit(w)}`;
    }

    /**
     * The window a drawing places its data on. A zoom on screen is kept; the first drawing of a history picks the
     * resolution its window calls for; under the ladder a rung the geometry can no longer draw is climbed out of BEFORE it
     * is asked for buckets. The window is then placed on the buckets of whichever grid is drawn, so a rung change, a
     * privacy toggle or a new locale keeps what the user was looking at.
     */
    function drawingWindow(chartWidth: number): GrowthDrawingWindow | null {
        const liveRange = getLogicalRangeFromChart();
        if (liveRange) {
            visibleStartDate = liveRange.startDate;
            visibleEndDate = liveRange.endDate;
        }
        const logicalRange = ensureLogicalRange();
        if (!logicalRange) return null;

        if (resolutionResetPending) {
            const counts = computeBucketCounts(logicalRange.startDate, logicalRange.endDate);
            currentResolution = drawableResolution(chooseInitialResolution(counts, chartWidth, sources.grammar()));
            resolutionResetPending = false;
        }

        // The ladder owns Candles and Income; the density cascade still owns Value and %.
        if (sources.ladderActive()) reconcileWidth();
        const activeData = getActiveAggregation();
        const zoomWindow = buildZoomWindow(activeData, logicalRange.startDate, logicalRange.endDate);
        activeChartData = activeData;
        return {logicalRange, activeData, zoomWindow};
    }

    /**
     * A zoom or a resize has settled: the window on screen is read back. Under the ladder the user owns the bucket width,
     * so only the axis labels are planned again for the new window — unless a resize took the pressed rung out of the
     * offer (the first measurement after an unmeasured first paint does exactly that): then `'redraw'`, and the chart is
     * rebuilt at the rung reconcileCandleWidth() picks. Off the ladder, the resolution the window calls for: the window
     * placed on it when it changed, null when it did not.
     */
    function followViewport(chartWidth: number): GrowthDrawingWindow | 'redraw' | null {
        const logicalRange = getLogicalRangeFromChart() ?? ensureLogicalRange();
        if (!logicalRange) return null;

        visibleStartDate = logicalRange.startDate;
        visibleEndDate = logicalRange.endDate;

        if (sources.ladderActive()) {
            if (availableCandleWidths.includes(candleWidth)) refreshLadderAxis();
            else return 'redraw';
            return null;
        }

        const counts = computeBucketCounts(logicalRange.startDate, logicalRange.endDate);
        const targetResolution = drawableResolution(cascadeResolution(currentResolution, counts, chartWidth, sources.grammar()));
        if (targetResolution === currentResolution) return null;

        currentResolution = targetResolution;
        const activeData = getResolutionData(targetResolution);
        const zoomWindow = buildZoomWindow(activeData, logicalRange.startDate, logicalRange.endDate);
        activeChartData = activeData;
        return {logicalRange, activeData, zoomWindow};
    }

    /** The grammar changed since the last look (a submode switch): the cascade must be asked again, under the new threshold. */
    function grammarChanged(): boolean {
        const grammar = sources.grammar();
        if (grammar === lastSyncedGrammar) return false;
        lastSyncedGrammar = grammar;
        return true;
    }

    return {
        get currentResolution() {
            return currentResolution;
        },
        get activeChartData() {
            return activeChartData;
        },
        get candleWidth() {
            return candleWidth;
        },
        get availableCandleWidths() {
            return availableCandleWidths;
        },
        get plotLeftPx() {
            return plotLeftPx;
        },
        get plotTopPx() {
            return plotTopPx;
        },
        get lastLadderPlanKey() {
            return lastLadderPlanKey;
        },
        set lastLadderPlanKey(key: string | null) {
            lastLadderPlanKey = key;
        },
        /** Switching into Income: the ladder applies its opening rule at the next drawing. */
        openIncome() {
            incomeOpeningPending = true;
        },
        resetResolutionState,
        followHistory,
        candleWidthLabel,
        getLogicalRangeFromChart,
        shapeOf,
        isStepped,
        planLadderFor,
        refreshLadderAxis,
        selectCandleWidth,
        syncPlotGeometry,
        drawingWindow,
        followViewport,
        grammarChanged,
    };
}

/** The resolution state of one GrowthChart. */
export type GrowthResolution = ReturnType<typeof createGrowthResolution>;
