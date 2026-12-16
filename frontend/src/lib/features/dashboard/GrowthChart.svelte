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

  Pattern: Svelte 5 Runes, ECharts, MutationObserver for dark mode,
           ResizeObserver for responsive sizing.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import {shouldMaskAmount} from '$lib/utils/privacy/maskable';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {_} from '$lib/i18n';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {createResolutionSyncTimer} from '$lib/components/charts/resolutionSyncTimer';
    import {clampGrowthLogicalRange, type GrowthLogicalRange} from './growthChartRange';
    import {planLadderAxis, ladderAxisOption, type LadderAxisPlan} from './growthLadderAxis';
    import {bucketEndDays, buildAggregationInputs, rungWitnessDays, type StepSources} from './growthStepInputs';
    import {todayIso} from '$lib/utils/dateOnly';
    import {ratioToPercent} from '$lib/utils/rangeChange';
    import {coveredRange, dayOfAxisValue, nearestPoint} from '$lib/utils/stepSeries';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import {effectiveLineShape, type LineShape} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
    import {cascadeResolution, chooseInitialResolution, type ChartGrammar} from '$lib/components/charts/timeSeriesAggregation';
    import type {ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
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
    import {setupTooltipAutoHide, scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {ChartLine, ChartCandlestick, Coins} from 'lucide-svelte';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {buildLadderData, buildResolutionData, buildZoomWindow, cascadeIndicesAt, countBuckets, ladderIndicesAt, type AggregatedResolutionData, type AggregationInputs, type CandleWidth} from './growthChartData';
    import {buildGrowthFullSeries, buildGrowthUpdateSeries, type GrowthMode, type GrowthSeriesContext, type GrowthSeriesData, type PnlSubmode} from './growthChartSeries';
    import {buildGrowthFullOption} from './growthChartOption';
    import {CANDLE_WIDTH_UNIT, offeredCandleWidths, reconcileCandleWidth} from './growthCandleLadder';
    import type {GrowthTooltipView} from './growthChartTooltip';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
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

    // The mode and the P&L submode persist per user, with one key shared by Dashboard and
    // Broker detail (AllocationPanel and PositionsPanel do the same). The candle width is
    // deliberately NOT persisted: every entry into the ladder applies its opening rule.
    const MODE_STORAGE_KEY = 'dashboard-growth-mode';
    const SUBMODE_STORAGE_KEY = 'dashboard-growth-pnl-submode';

    function readStoredMode(): GrowthMode {
        const stored = getUserStorage(MODE_STORAGE_KEY, 'eur');
        return stored === 'pct' || stored === 'pnl' ? stored : 'eur';
    }

    function readStoredSubmode(): PnlSubmode {
        const stored = getUserStorage(SUBMODE_STORAGE_KEY, 'line');
        return stored === 'candles' || stored === 'income' ? stored : 'line';
    }

    const restoredMode = readStoredMode();
    const restoredSubmode = readStoredSubmode();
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
        setUserStorage(MODE_STORAGE_KEY, mode);
        if (!wasIncome && isIncomeView()) incomeOpeningPending = true;
    }

    function selectSubmode(submode: PnlSubmode) {
        const wasIncome = isIncomeView();
        pnlSubmode = submode;
        setUserStorage(SUBMODE_STORAGE_KEY, submode);
        if (!wasIncome && isIncomeView()) incomeOpeningPending = true;
    }
    // Named for the zoom it drives, NOT for a submode: it began life income-only, but
    // the mechanism was always the shared visible range. Deliberately "zoom" and not
    // "window" alone, to keep it distinct from the candle-WIDTH ladder (DBT-7), which
    // is a different control answering a different question.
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
        const unit = CANDLE_WIDTH_UNIT[w];
        if (unit === 'days') return $_('datePicker.granularity.daysShort');
        if (unit === 'weeks') return $_('datePicker.granularity.weeksShort');
        if (unit === 'months') return $_('datePicker.granularity.monthsShort');
        return $_('datePicker.granularity.yearsShort');
    }
    const candleWidthLabel = (w: CandleWidth) => `${w.slice(0, -1)}${candleWidthUnit(w)}`;
    let candleWidth: CandleWidth = $state('1W');
    /** True until the ladder has picked its own opening rung; see reconcileCandleWidth(). */
    let candleWidthPending = $state(true);
    /** Set on every entry into Income — mounting on a restored Income, or switching into it —
     *  and consumed by reconcileCandleWidth(), so a redraw inside Income keeps the user's pick. */
    let incomeOpeningPending = restoredMode === 'pnl' && restoredSubmode === 'income';
    let currentResolution: ChartResolution = $state('daily');
    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    let dataZoomTouchPanHandle: {dispose: () => void} | null = null;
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
    let lastHistoryRef: PortfolioHistoryPoint[] | null = null;
    /**
     * First|last day of the data currently on screen.
     *
     * Tracked separately from `lastHistoryRef` because the two answer different
     * questions: the reference says "is this a new array", the domain says "is this a
     * different PERIOD". Preserving the user's zoom is right for the first and wrong for
     * the second — see the reset below.
     */
    let lastDomainKey: string | null = null;
    let lastSyncedGrammar: ChartGrammar | null = null;
    let responsiveXAxisCompact = false;
    /** The grid's right edge on screen: the time-axis inset that keeps the last label whole (plan 52), or the '4%' base. */
    let appliedGridRight: number | string = '4%';
    /** The wait after a zoom or a resize: the resolution is looked at again once the gesture has settled. */
    const resolutionSyncTimer = createResolutionSyncTimer(syncResolutionToViewport);
    const resizeWatcher = createResizeWatcher(() => {
        chartInstance?.resize();
        if (chartContainer) containerWidthPx = chartContainer.clientWidth;
        syncPlotGeometry();
        // The ladder's axis is planned from the measured grid, by the resolution sync
        // below; the responsive policy is for the cascade's time axis only.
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
                syncPlotGeometry();
            }
        }
        resolutionSyncTimer.schedule();
    });
    let darkModeObserver: MutationObserver | null = null;
    let visibleStartDate: string | null = null;
    let visibleEndDate: string | null = null;
    let resolutionResetPending = true;
    let dataZoomCleanup: (() => void) | null = null;
    /** True only for very first full render after `echarts.init()`. Later rebuilds
     *  must not force extra resizes because that can interrupt a visible mobile tooltip. */
    let needsInitialLayoutStabilityPass = false;

    /**
     * Candles need a far wider bucket slot than a line to stay legible, so the resolution
     * cascade is asked a grammar-specific question. Only the submode decides this — the
     * bucketing itself is identical for every grammar.
     */
    const resolutionGrammar: ChartGrammar = $derived.by(() => (viewMode === 'pnl' && pnlSubmode === 'candles' ? 'candle' : 'line'));

    /** True while a P&L submode that is driven by the ladder is on screen. */
    const ladderActive = $derived.by(() => viewMode === 'pnl' && (pnlSubmode === 'candles' || pnlSubmode === 'income'));

    /** Which rungs the current geometry can draw: `offeredCandleWidths` holds the rules. */
    const availableCandleWidths = $derived.by(() => offeredCandleWidths({dayCount: dates.length, covered: coveredDays, plotPx: plotWidthPxMeasured, income: ladderActive && pnlSubmode === 'income'}));

    const resolutionCache = new Map<ChartResolution, {inputs: AggregationInputs; data: AggregatedResolutionData}>();
    /**
     * Same identity-keyed memo as resolutionCache, for the ladder branch — keyed on the day as
     * well, because which period is still in progress depends on it: a page left open past
     * midnight must not keep yesterday's current period.
     */
    const ladderCache = new Map<CandleWidth, {inputs: AggregationInputs; today: string; data: AggregatedResolutionData}>();
    let activeChartData: AggregatedResolutionData | null = null;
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
    /**
     * Width of the chart container, measured by the existing ResizeObserver.
     *
     * The control labels used to collapse on a `sm:` Tailwind breakpoint, i.e. on the
     * VIEWPORT. That is the wrong quantity: a narrow chart inside a wide window kept its
     * labels and overflowed. What decides whether a label fits is the width of the box it
     * sits in, so the box is what gets measured.
     */
    let containerWidthPx = $state(0);
    const CONTROLS_COMPACT_BELOW_PX = 640;
    const controlsCompact = $derived.by(() => containerWidthPx > 0 && containerWidthPx < CONTROLS_COMPACT_BELOW_PX);
    /** A phone: the chart-type buttons turn square and the candle-width ladder takes the smallest size, or one covers the other. */
    const LADDER_TIGHT_BELOW_PX = 360;
    const ladderTight = $derived(containerWidthPx > 0 && containerWidthPx < LADDER_TIGHT_BELOW_PX);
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

    // Translated labels for EUR mode (tracked for reactivity on locale change)
    const eurLabels = $derived({
        bookAssetLike: $_('dashboard.assetsAtCost'),
        bookAssetLikeTooltip: $_('dashboard.assetsAtCostTooltip'),
        cashContributed: $_('dashboard.cashFromContributedCapital'),
        cashGenerated: $_('dashboard.cashFromGeneratedReturns'),
        nav: $_('dashboard.navValue'),
        capitalBaseline: $_('dashboard.capitalBaseline'),
        capitalBaselineTooltip: $_('dashboard.capitalBaselineTooltip'),
    });

    // Translated labels for P&L mode (G1a)
    const pnlLabels = $derived({
        total: $_('dashboard.totalPnl'),
        // G1c: reuse the existing transaction-type labels (dynamic-prefix protected,
        // but a plain static reference to an existing key is safe) — no new i18n key.
        dividend: $_('transactions.types.DIVIDEND'),
        interest: $_('transactions.types.INTEREST'),
        reward: $_('transactions.types.REWARD'),
        // Batch 2: reuse existing keys — the dashboard KPI's own "Fees & taxes" grouping
        // and the DEPOSIT transaction-type label — no new i18n key for either.
        costs: $_('dashboard.feesAndTaxes'),
        deposit: $_('transactions.types.DEPOSIT'),
        acqNewCapital: $_('dashboard.pnlAcqNewCapital'),
        acqReinvested: $_('dashboard.pnlAcqReinvested'),
        // R11: the purchase value, the KPI card's own key, names both acquisition zones;
        // the two labels above stay for the tooltip rows of its halves.
        bookValue: $_('dashboard.bookValue'),
    });

    // Values are split from labels deliberately: the aggregation memo reads ONLY these,
    // so a language switch rebuilds `pctSeriesRaw` (names) without invalidating the cache.
    const pctValuesRaw = $derived(aggregationInputs.pctValuesRaw);

    const pctSeriesRaw = $derived([
        {
            key: 'mwrrCum' as const,
            name: $_('dashboard.mwrrCum'),
            values: pctValuesRaw.mwrrCum,
            lineStyle: 'solid' as const,
            colorKey: 'nav' as const,
        },
        {
            key: 'twrr' as const,
            name: $_('dashboard.twrr'),
            values: pctValuesRaw.twrr,
            lineStyle: 'dashed' as const,
            colorKey: 'invested' as const,
        },
        {
            key: 'roi' as const,
            name: $_('dashboard.roi'),
            values: pctValuesRaw.roi,
            lineStyle: 'dotted' as const,
            colorKey: 'pctCash' as const,
        },
    ]);
    // Filter out series with all-null data (e.g. MWRR when marked unreliable)
    const pctSeries = $derived(pctSeriesRaw.filter((s) => s.values.some((v) => v != null)));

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
        return ladderActive ? getLadderData(candleWidth) : getResolutionData(currentResolution);
    }

    function computeBucketCounts(startDate: string, endDate: string): {dailyCount: number; weeklyCount: number; monthlyCount: number; yearlyCount: number} {
        return countBuckets(dates, startDate, endDate);
    }

    function getZoomPercent(): {start: number; end: number} {
        if (!chartInstance) return {start: 0, end: 100};

        try {
            const option = chartInstance.getOption() as {dataZoom?: Array<{start?: number; end?: number}>};
            const zoom = option.dataZoom?.[0];
            if (typeof zoom?.start === 'number' && typeof zoom?.end === 'number') {
                return {start: zoom.start, end: zoom.end};
            }
        } catch (_) {}

        return {start: 0, end: 100};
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
                const family = (chartInstance as unknown as {getModel?: () => {get?: (path: string[]) => unknown} | undefined} | undefined)?.getModel?.()?.get?.(['textStyle', 'fontFamily']);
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
            quarterLabel: (quarter) => $_('dashboard.pnlAxisQuarter', {values: {quarter}}),
            labelWithYear: (label, year) => $_('dashboard.pnlAxisWithYear', {values: {label, year}}),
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
        if (!chartInstance || !ladderActive || !entry?.ladder) return;
        const plan = planLadderFor(entry, zoom);
        if (plan.key === lastLadderPlanKey) return;
        lastLadderPlanKey = plan.key;
        chartInstance.setOption({xAxis: ladderAxisOption(plan)});
    }

    /** Keep the selection honest when the geometry moves (the rules are `reconcileCandleWidth`'s). */
    function reconcileWidth() {
        const next = reconcileCandleWidth({candleWidth, candleWidthPending, incomeOpeningPending, incomeView: isIncomeView(), offered: availableCandleWidths});
        candleWidth = next.candleWidth;
        candleWidthPending = next.candleWidthPending;
        incomeOpeningPending = next.incomeOpeningPending;
    }

    /**
     * Pick a candle width. This does NOT move the visible range: the window stays on the
     * same days and only the number of bodies changes, which is the entire point of the
     * control and the opposite of what it used to do.
     */
    function selectCandleWidth(width: CandleWidth) {
        if (!availableCandleWidths.includes(width)) return;
        candleWidth = width;
        candleWidthPending = false;
        renderChart();
    }

    /** The view on screen, read now: what the series are built for. */
    function seriesContext(lineShape: LineShape): GrowthSeriesContext {
        return {viewMode, pnlSubmode, eurLabels, pnlLabels, pctSeries, aggregationInputs, lineShape};
    }

    function buildChartUpdateSeries(_isDark: boolean, entry: AggregatedResolutionData, referenceDate: string | null = null): GrowthSeriesData[] {
        return buildGrowthUpdateSeries(seriesContext(shapeOf(entry)), entry, referenceDate);
    }

    function buildFullSeries(isDark: boolean, seriesData: GrowthSeriesData[]): echarts.SeriesOption[] {
        return buildGrowthFullSeries(seriesContext(shapeOf(activeChartData)), isDark, seriesData);
    }

    /**
     * What the tooltip reads on hover: the entry and the view on screen at that moment, as the
     * formatter always has. The theme it is drawn in is the one the option was built with.
     */
    function tooltipView(): Omit<GrowthTooltipView, 'isDark' | 'theme'> {
        return {
            entry: activeChartData,
            viewMode,
            pnlSubmode,
            ladderActive,
            candleWidthCaption: () => candleWidthLabel(candleWidth),
            eurLabels,
            pnlLabels,
            baseCurrency,
            t: $_,
            // On a stepped line the tooltip reads the day the pointer is on, not the drawn point nearest to it.
            pointedDay: isStepped(activeChartData) ? pointedDay : null,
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
        const shape = shapeOf(entry);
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
            const plan = planLadderFor(entry, zoomWindow);
            lastLadderPlanKey = plan.key;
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
        syncPlotGeometry();
        if (entry.ladder) refreshLadderAxis(zoomWindow);
    }

    function syncResolutionToViewport() {
        if (!chartInstance || history.length === 0) return;

        const logicalRange = getLogicalRangeFromChart() ?? ensureLogicalRange();
        if (!logicalRange) return;

        visibleStartDate = logicalRange.startDate;
        visibleEndDate = logicalRange.endDate;

        // Under the ladder the user owns the bucket width, so a zoom never changes it: only
        // the axis labels are planned again, for the new window. A resize can still take
        // the pressed rung out of the offer — the first measurement after an unmeasured
        // first paint does exactly that — and then the chart is rebuilt at the rung
        // reconcileCandleWidth() picks.
        if (ladderActive) {
            if (availableCandleWidths.includes(candleWidth)) refreshLadderAxis();
            else renderChart();
            return;
        }

        const counts = computeBucketCounts(logicalRange.startDate, logicalRange.endDate);
        const plotWidthPx = chartInstance.getWidth();
        const targetResolution = drawableResolution(cascadeResolution(currentResolution, counts, plotWidthPx, resolutionGrammar));

        if (targetResolution === currentResolution) return;

        currentResolution = targetResolution;
        const entry = getResolutionData(targetResolution);
        const isDark = isDarkTheme();
        const zoomWindow = buildZoomWindow(entry, logicalRange.startDate, logicalRange.endDate);

        activeChartData = entry;
        updateChartData(entry, isDark, zoomWindow, true, logicalRange.startDate);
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
        if (!chartInstance) return;
        const rect = (chartInstance as unknown as {getModel?: () => {getComponent?: (t: string) => {coordinateSystem?: {getRect?: () => {x: number; y: number; width: number}}} | undefined}}).getModel?.()?.getComponent?.('grid')?.coordinateSystem?.getRect?.();
        if (!rect || !Number.isFinite(rect.x) || !Number.isFinite(rect.width)) return;
        plotLeftPx = Math.round(rect.x);
        plotWidthPxMeasured = Math.round(rect.width);
        plotRightRoomPx = Math.max(0, Math.round(chartInstance.getWidth() - rect.x - rect.width));
        if (Number.isFinite(rect.y)) plotTopPx = Math.round(rect.y);
    }

    // =========================================================================
    // Lifecycle
    // =========================================================================

    let tooltipCleanup: (() => void) | null = null;

    onMount(() => {
        darkModeObserver = onThemeClassChange(() => renderChart());
        // C4: a Designer Lab edit of a category colour rebuilds the whole option, the broker lines included (TD-1b).
        const chartColours = onChartColorsChange(() => renderChart(true));

        return () => {
            resolutionSyncTimer.cancel();
            dataZoomCleanup?.();
            tooltipCleanup?.();
            darkModeObserver?.disconnect();
            chartColours.disconnect();
            resizeWatcher.disconnect();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            if (chartInstance) delete (chartInstance.getDom() as unknown as Record<string, unknown>).__lfChart;
            chartInstance?.dispose();
            lastLadderPlanKey = null;
        };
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

        if (history !== lastHistoryRef) {
            // Keeping the visible window across a data refresh is a courtesy; keeping it
            // across a RANGE CHANGE is a bug. `clampGrowthLogicalRange` narrows a window
            // to the new domain but never widens it, so switching 3M -> 1Y left the old
            // three-month window sitting inside a one-year domain: no expansion, and the
            // user had to scroll to find the rest of their own data. The dashed reference
            // line, anchored to the first visible day, stayed on the old day for the same
            // reason.
            //
            // So the window is preserved only when the PERIOD is unchanged — a re-fetch,
            // a sync, a currency switch — and dropped when the period itself moved.
            const domainKey = dates.length > 0 ? `${dates[0]}|${dates[dates.length - 1]}` : '';
            const periodChanged = lastDomainKey !== null && domainKey !== lastDomainKey;
            const preservedRange = periodChanged ? null : getLogicalRangeFromChart();

            lastHistoryRef = history;
            lastDomainKey = domainKey;
            resetResolutionState(preservedRange);
        }

        if (chartContainer) {
            tick().then(() => {
                setupResizeObserver();
                renderChart();
                // Switching submode changes the grammar, and the grammar changes the
                // density threshold the cascade answers with — but nothing else on this
                // path re-runs the cascade (it fires only on dataZoom and resize). Without
                // this, entering the candles submode keeps the resolution chosen under the
                // line threshold and the candles stay unreadably narrow until the user
                // happens to zoom.
                if (resolutionGrammar !== lastSyncedGrammar) {
                    lastSyncedGrammar = resolutionGrammar;
                    syncResolutionToViewport();
                }
            });
        }
    });

    // =========================================================================
    // Helpers
    // =========================================================================

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function renderChart(forceFullXAxisRebuild = false) {
        if (!chartContainer || loading || history.length === 0) return;

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            dataZoomCleanup?.();
            dataZoomTouchPanHandle?.dispose();
            dataZoomTouchPanHandle = null;
            delete (chartInstance.getDom() as unknown as Record<string, unknown>).__lfChart;
            chartInstance.dispose();
            chartInstance = undefined;
            lastRenderedMode = null;
            lastRenderedDark = null;
            lastRenderedMasked = null;
            lastRenderedSeriesKey = null;
            lastRenderedShape = null;
            lastLadderPlanKey = null;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'growth');
            // ECharts draws to a canvas, so an axis label or a bar has no DOM a test could
            // read. Exposing the instance is the only way to assert what reached the option
            // — same hook, same name, as PriceChartFull.svelte.
            (chartContainer as unknown as Record<string, unknown>).__lfChart = chartInstance;
            needsInitialLayoutStabilityPass = true;
            // Setup mobile tooltip auto-hide
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            dataZoomTouchPanHandle = attachDataZoomTouchPan(chartInstance, chartContainer);
            dataZoomCleanup?.();
            const zoomInstance = chartInstance;
            const onDataZoom = () => resolutionSyncTimer.schedule();
            zoomInstance.on('dataZoom', onDataZoom);
            // The day the pointer is on, exact because the time axis sets `snap: false`; the tooltip of a step line reads it.
            const onAxisPointer = (event: unknown) => {
                const value = (event as {axesInfo?: Array<{value?: unknown}>}).axesInfo?.[0]?.value;
                pointedDay = typeof value === 'number' && Number.isFinite(value) ? dayOfAxisValue(value) : null;
            };
            zoomInstance.on('updateAxisPointer', onAxisPointer);
            // …and the pointer line rests on a day, never between two (Y2 FB-2).
            attachDaySnap(zoomInstance);
            dataZoomCleanup = () => {
                zoomInstance.off('dataZoom', onDataZoom);
                zoomInstance.off('updateAxisPointer', onAxisPointer);
            };
        }

        const isDark = isDarkTheme();
        const liveRange = getLogicalRangeFromChart();
        if (liveRange) {
            visibleStartDate = liveRange.startDate;
            visibleEndDate = liveRange.endDate;
        }
        const logicalRange = ensureLogicalRange();
        if (!logicalRange) return;

        if (resolutionResetPending) {
            const counts = computeBucketCounts(logicalRange.startDate, logicalRange.endDate);
            currentResolution = drawableResolution(chooseInitialResolution(counts, chartInstance.getWidth(), resolutionGrammar));
            resolutionResetPending = false;
        }

        // The ladder owns Candles and Income; the density cascade still owns Value and %.
        // reconcile() runs first so a rung the geometry can no longer draw is climbed out
        // of BEFORE it is asked to produce buckets. The window is then placed on the
        // buckets of whichever grid is drawn, so a rung change, a privacy toggle or a new
        // locale keeps what the user was looking at.
        if (ladderActive) reconcileWidth();
        const activeData = getActiveAggregation();
        const zoomWindow = buildZoomWindow(activeData, logicalRange.startDate, logicalRange.endDate);
        activeChartData = activeData;

        // Determine if this is a data-only update (same mode+submode, same dark) or full re-init
        const renderedModeKey = viewMode === 'pnl' ? `pnl:${pnlSubmode}` : viewMode;
        const masked = shouldMaskAmount();
        const seriesData = buildChartUpdateSeries(isDark, activeData, logicalRange.startDate);
        const seriesKey = seriesData.map((series) => series.name).join('\u0000');
        const shape = shapeOf(activeData);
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
    }

    function applyFullOption(isDark: boolean, series: echarts.SeriesOption[], zoomWindow: {start: number; end: number}) {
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
                  values: activeChartData?.dates ?? dates,
                  locale: uiLocale(),
                  axisType: 'time',
              });
        responsiveXAxisCompact = xAxisPolicy?.compact ?? false;
        // The time axis widens the right inset to keep its last label whole (plan 52); the
        // ladder's category axis ends each label at its slot and keeps the base.
        const gridRight = xAxisPolicy
            ? timeAxisGridRight({
                  width: chartContainer?.clientWidth ?? 0,
                  values: activeChartData?.dates ?? dates,
                  locale: uiLocale(),
                  base: '4%',
                  measure: axisLabelMeasure(chartInstance, 14),
              })
            : '4%';
        appliedGridRight = gridRight;
        // Planned for the window this option is about to send. Before the first layout
        // the grid is unmeasured and the plan is empty; refreshLadderAxis() below fills
        // it in as soon as syncPlotGeometry() has read the grid.
        const ladderPlan = ladderActive && activeChartData?.ladder ? planLadderFor(activeChartData, zoomWindow) : null;
        lastLadderPlanKey = ladderPlan?.key ?? null;
        const ladderAxis = ladderPlan ? ladderAxisOption(ladderPlan) : null;
        const option = buildGrowthFullOption({
            isDark,
            scope: chartContainer,
            viewMode,
            pnlSubmode,
            dates: activeChartData?.dates ?? dates,
            series,
            zoomWindow,
            xAxisPolicy,
            gridRight,
            ladderAxis,
            tooltip: tooltipView,
        });

        chartInstance.setOption(option, CHART_FULL_UPDATE_OPTS);
        // The grid is laid out by setOption, so the plot rectangle only becomes readable
        // after it — never before.
        syncPlotGeometry();
        if (ladderAxis) refreshLadderAxis(zoomWindow);
        if (chartContainer) containerWidthPx = chartContainer.clientWidth;
        // Bugfix: on mobile, the very FIRST render can happen while the surrounding
        // layout (KPI cards etc.) is still settling, so ECharts caches stale internal
        // dimensions — causing the position-aware tooltip (tooltipPositionSide) to
        // compute wildly wrong coordinates (reported: tooltip appears far below the
        // viewport on first load, translate3d(...) with a huge Y offset). Toggling the
        // view mode "fixed" it because that path re-triggers this same full-rebuild
        // branch on a LATER, already-settled pass.
        //
        // IMPORTANT: this forced resize() must be scoped to ONLY the very first render
        // pass, never to later full rebuilds (dark mode toggle, data updates) — resize()
        // always triggers a full internal re-render (see node_modules/echarts
        // .../TooltipView.js `render()`/`_keepShow()`), which was found to interrupt a
        // just-shown tap-triggered tooltip on mobile (it would flash and disappear
        // immediately) if a rebuild happened to fire while the tooltip was showing.
        //
        // A fixed-delay chain (immediate + next-frame + a guessed timeout) is fragile:
        // it still regressed once when unrelated dashboard changes made surrounding
        // async content settle slower, and it can still fire too early on a genuinely
        // slow COLD reload (fonts/images/KPI network calls all racing at once) — which
        // matches this bug being reported ONLY on cold reload, never on warm in-app
        // navigation where the layout is already stable by the time this mounts.
        // Two more principled, non-magic-number signals instead:
        //  1) Poll ACTUAL layout stability (position AND size — a ResizeObserver alone
        //     misses a pure reflow/reposition caused by content ABOVE this chart, e.g.
        //     a cash-balances skeleton collapsing once its data arrives) via rAF, and
        //     resize only once the container's rect stops moving for 2 straight frames.
        //  2) Also resize on the browser's `load` event — fired precisely when every
        //     page resource (fonts, images) is done loading, i.e. exactly the "cold
        //     reload settling" signal a fixed timeout could only ever approximate.
        if (needsInitialLayoutStabilityPass && chartContainer) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }
    }
</script>

<div class="bg-lf-card text-lf-primary rounded-xl border border-lf-subtle shadow-sm shadow-lf-shadow-card p-4 flex flex-col gap-3" data-testid="growth-chart">
    <!-- Header row: title + toggle -->
    <div class="flex items-center gap-2">
        <h2 class="text-sm font-semibold text-lf-secondary">{$_('dashboard.growth')}</h2>

        <!-- Abs / % / P&L segmented toggle -->
        <ButtonGroup label={$_('chart.viewGroup')} class="ml-auto">
            <Button label={$_('chart.viewAbsoluteShort')} size="sm" compact pressed={viewMode === 'eur'} onclick={() => selectMode('eur')} data-testid="growth-toggle-eur" />
            <Button label={$_('chart.viewPercentageShort')} size="sm" compact pressed={viewMode === 'pct'} reason={hasPctData ? undefined : $_('common.noData')} reasonCode="no-pct-data" onclick={() => hasPctData && selectMode('pct')} data-testid="growth-toggle-pct" />
            <Button label={$_('dashboard.pnl')} size="sm" compact pressed={viewMode === 'pnl'} onclick={() => selectMode('pnl')} data-testid="growth-toggle-pnl" />
        </ButtonGroup>
        <DocsLink path="user/dashboard/charts/growth/" label={$_('dashboard.docsHelp.growth')} icon="book" size={16} testId="growth-chart-docs" />
    </div>

    <!-- Chart area — container always in DOM for animation persistence -->
    <div class="relative" style="height: {height}">
        <!-- Top-left cluster: P&L submode toggle + resolution badge on ONE row.
             The submode toggle moved here (developer review: "il selettore su linea,
             candela e income doveva essere a sinistra"), which collided with the
             badge's former solo top-left slot. Reconciled using PriceChartFull's own
             established pattern — its controls and ResolutionBadge already share a
             single left-aligned flex row with the badge last — rather than inventing
             a new placement or silently displacing the badge. -->
        <div class="absolute z-10 flex flex-wrap items-center gap-1.5" style="left: {plotLeftPx}px; top: {plotTopPx}px; transform: translateY(-50%)">
            {#if viewMode === 'pnl'}
                <!-- Icon + label. While the chart is narrow (`controlsCompact`, measured on its box) the label folds
                     away and only the icon remains (developer review): the button then names itself (long press, rest,
                     Tab). On a phone (`ladderTight`) they are square icon buttons, so the group leaves room to the
                     ladder. `data-testid` is deliberately identical in every state — a testid that changes with the
                     width would make every E2E selector viewport-dependent. -->
                <div class="rounded-lg shadow-sm opacity-75 hover:opacity-100 transition-opacity">
                    <ButtonGroup label={$_('chart.typeGroup')}>
                        <Button label={$_('chart.typeLineShort')} icon={ChartLine} display={ladderTight ? 'icon' : 'auto'} hideWord={controlsCompact} size="sm" compact pressed={pnlSubmode === 'line'} onclick={() => selectSubmode('line')} data-testid="growth-pnl-submode-line" />
                        <Button
                            label={$_('chart.typeCandlestickShort')}
                            icon={ChartCandlestick}
                            display={ladderTight ? 'icon' : 'auto'}
                            hideWord={controlsCompact}
                            size="sm"
                            compact
                            pressed={pnlSubmode === 'candles'}
                            onclick={() => selectSubmode('candles')}
                            data-testid="growth-pnl-submode-candles"
                        />
                        <Button label={$_('dashboard.pnlSubmodeIncome')} icon={Coins} display={ladderTight ? 'icon' : 'auto'} hideWord={controlsCompact} size="sm" compact pressed={pnlSubmode === 'income'} onclick={() => selectSubmode('income')} data-testid="growth-pnl-submode-income" />
                    </ButtonGroup>
                </div>
            {/if}
            <div class="pointer-events-none">
                <!-- Hidden under the ladder: there the width is the user's explicit choice and the
                     selector already states it, so a second caption could only ever disagree.
                     The badge stays where the resolution is chosen FOR the user (Value / %). -->
                {#if !ladderActive}
                    <ResolutionBadge resolution={currentResolution} />
                {/if}
            </div>
        </div>
        {#if ladderActive}
            <!-- Candle-width ladder, top-RIGHT. Shown only where a body exists to widen:
                 Candles and Income. It selects HOW MANY DAYS one body covers — the axis
                 keeps showing the whole history — which is what the developer asked for
                 originally: "non rappresentano il tempo da mostrare, ma la larghezza in
                 giorni, che una candela copre".
                 This replaces a visible-range selector that had been built here by
                 mistake and then renamed `zoom*`, which made the wrong reading look like
                 settled vocabulary. The Line submode has no selector: a line has no body
                 whose width could change. -->
            <div class="absolute right-0 z-10 flex items-center gap-1.5" style="top: {plotTopPx}px; transform: translateY(-50%)">
                <div class="rounded-lg shadow-sm opacity-75 hover:opacity-100 transition-opacity">
                    <ButtonGroup label={$_('dashboard.barPeriod')} data-testid="growth-candle-width">
                        <!-- One button per drawable rung. A rung that the current geometry
                             cannot render is REMOVED, not disabled: a disabled control still
                             claims the chart could show that width, which is the same lie the
                             old silent aggregation told. -->
                        {#each availableCandleWidths as width (width)}
                            <Button label={candleWidthLabel(width)} size={ladderTight ? 'xs' : 'sm'} compact pressed={candleWidth === width} onclick={() => selectCandleWidth(width)} data-testid="growth-candle-width-{width.toLowerCase()}" />
                        {/each}
                    </ButtonGroup>
                </div>
            </div>
        {/if}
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
