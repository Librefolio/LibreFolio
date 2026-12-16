<!--
  PositionsReturnChart — the return of the ticked positions, one line each, beside the portfolio's.

  The chart under the Dashboard's holdings table (Y5-2, #48). Views of the same lines, picked by icons as the Assets list's are (F-3; the
  label is the tooltip and the accessible name): Abs, %, Rolling. Two of them, one line each: the position's
  result in money (Abs, a dashed reference at 0) or its return in «base 100» (%, a dashed reference at 100).
  A custom HTML legend turns each line on and off and says which position closed and which line leaves values out; a name too long
  for its badge scrolls by itself (`scrollOnOverflow`).

  The component is CONTROLLED: it keeps no view and no hidden set. It draws the props it is given and calls
  `onviewchange(view)` / `ontoggle(id)`. The numbers are the backend's, shaped by `positionsSeries.ts`; a missing
  value stays `null` in the data, so the line breaks instead of dropping to zero.

  Props:
  - lines: the lines to draw, in legend order (positions, then the portfolio)
  - view / onviewchange: 'absolute' | 'percentage' | 'rolling' (the percent the asset's price moved over a rolling window, FB-15)
  - hiddenIds / ontoggle: the lines switched off
  - colorOf: the colour of a line id (the same one the table's tick uses)
  - currency: the display currency of the Abs view
  - loading / failed: the states of the request
  - portfolioLabel: overrides the portfolio line's label in the legend and the tooltip
  - note: the caption under the legend that says what the portfolio line is
  - windowControls: the choice of the Rolling view's window, drawn in that view only
  - pointed: the id of a line the caller points at; it stands out and the others fade, if the chart draws it

  Pattern: Svelte 5 runes, ECharts, dark mode, privacy masking (see .claude/rules/frontend.md).
-->
<script lang="ts">
    import {onMount, tick, type Snippet} from 'svelte';
    import * as echarts from 'echarts';
    import {CalendarSync, ChartLine, Flag, TriangleAlert} from 'lucide-svelte';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS, namedPoint} from '$lib/components/charts/echartsAnimationConfig';
    import {buildMarqueeTooltipBlockRow, buildTooltipHeader, buildTooltipTheme, fitTooltipToWidth, scheduleFirstRenderStabilityFix, tooltipPositionSide} from '$lib/components/charts/echartsTooltipHelpers';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {axisLabelMeasure, buildResponsiveXAxisPolicy, timeAxisGridRight} from '$lib/components/charts/responsiveXAxis';
    import {formatAxisCurrency} from '$lib/features/brokers/lots/lotComparisonChartHelpers';
    import {_} from '$lib/i18n';
    import {Button, ButtonGroup} from '$lib/components/ui/button';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatDay, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {dayOfAxisValue} from '$lib/utils/stepSeries';
    import {applyLineShape, effectiveLineShape} from '$lib/components/charts/lineShape';
    import {getGlobalLineShape} from '$lib/stores/chartSettingsStore.svelte';
    import {attachDaySnap} from '$lib/components/charts/dayPointerSnap';
    import {attachOverflowMarqueeToDescendants, scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {lineDashes, lineOnDay, type PositionLine, type PositionsChartView} from './positionsSeries';
    import {hideRawEdgeLabels} from '$lib/components/charts/valueAxisTicks';

    interface Props {
        lines: ReadonlyArray<PositionLine>;
        view: PositionsChartView;
        onviewchange?: (view: PositionsChartView) => void;
        hiddenIds?: ReadonlySet<string>;
        ontoggle?: (id: string) => void;
        colorOf: (id: string) => string;
        currency: string;
        loading?: boolean;
        failed?: boolean;
        portfolioLabel?: string;
        note?: string;
        /** The window of the Rolling view (F-2): the page's controls, shown only in that view, between the legend and the plot. */
        windowControls?: Snippet;
        /** CSS height of the chart area. */
        height?: string;
        /** A line the caller points at, by its id: it stands out and the others fade. A line that is not drawn changes nothing. */
        pointed?: string | null;
    }

    /** The part of an axis-trigger tooltip item this chart reads. */
    interface TooltipItem {
        seriesId?: string;
        value?: unknown;
    }

    let {lines, view, onviewchange, hiddenIds = new Set<string>(), ontoggle, colorOf, currency, loading = false, failed = false, portfolioLabel, note, windowControls, height = '18rem', pointed = null}: Props = $props();

    const VIEWS: ReadonlyArray<PositionsChartView> = ['absolute', 'percentage', 'rolling'];

    const VIEW_LABEL_KEYS: Record<PositionsChartView, string> = {
        absolute: 'dashboard.positionsChart.viewAbsolute',
        percentage: 'dashboard.positionsChart.viewPercentage',
        rolling: 'dashboard.positionsChart.viewRolling',
    };
    const VIEW_HINT_KEY_NAMES: Record<PositionsChartView, string> = {
        absolute: 'dashboard.positionsChart.viewAbsoluteHint',
        percentage: 'dashboard.positionsChart.viewPercentageHint',
        rolling: 'dashboard.positionsChart.viewRollingHint',
    };
    const VIEW_HINT_KEYS = $derived<Record<PositionsChartView, string>>({absolute: $_(VIEW_HINT_KEY_NAMES.absolute), percentage: $_(VIEW_HINT_KEY_NAMES.percentage), rolling: $_(VIEW_HINT_KEY_NAMES.rolling)});

    /** Where each view draws its reference line: the start of the window (0 in money, base 100 in %), or no change (0 in the rolling return). */
    const REFERENCE_LEVEL: Record<PositionsChartView, number> = {absolute: 0, percentage: 100, rolling: 0};

    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chart: echarts.ECharts | null = null;
    let touchPanHandle: {dispose: () => void} | null = null;
    /** The marquee of the long names in the tooltip, which ECharts draws inside the chart's element (F-1). */
    let stopTooltipMarquee: (() => void) | null = null;
    let lastWidth = 0;
    /** The day the pointer is on, kept from ECharts' `updateAxisPointer` (the tooltip of a step line reads it). */
    let pointedDay: string | null = null;
    /** Bumped by a theme switch and by the Designer Lab's colour edits (C4): the whole option is built again. */
    let redrawRevision = $state(0);
    const resizeWatcher = createResizeWatcher(() => {
        if (!chart || !chartContainer) return;
        chart.resize();
        const width = chartContainer.clientWidth;
        // The x-axis labels and the right inset depend on the width: build them again, but only when it moved.
        if (width !== lastWidth) renderChart(true);
    });

    // =========================================================================
    // What is drawn
    // =========================================================================

    const hasValue = (line: PositionLine): boolean => line.points.some((point) => point.value !== null);

    /** The lines that reach the chart: switched on, and with at least one known point. */
    let drawn = $derived(lines.filter((line) => !hiddenIds.has(line.id) && hasValue(line)));

    let chartState = $derived<'loading' | 'failed' | 'empty' | 'ready'>(loading ? 'loading' : failed ? 'failed' : drawn.length === 0 ? 'empty' : 'ready');

    /** Two lines of one asset (two brokers) share its colour: each has a pattern of its own (the first is solid). */
    let dashOf = $derived(lineDashes(lines.map((line) => line.id)));

    let hasPortfolioLine = $derived(lines.some((line) => line.kind === 'portfolio'));

    function labelOf(line: PositionLine): string {
        return line.kind === 'portfolio' && portfolioLabel ? portfolioLabel : line.label;
    }

    function closedText(line: PositionLine): string | undefined {
        return line.closedOn ? $_('dashboard.positionsChart.closedOn', {values: {date: formatDay(line.closedOn)}}) : undefined;
    }

    /** What a legend entry explains beside its name: when it closed or what the portfolio line is, and that values are missing. */
    function legendHelp(line: PositionLine): string | undefined {
        const about = closedText(line) ?? (line.kind === 'portfolio' ? note : undefined);
        const incomplete = line.complete ? undefined : $_('dashboard.positionsChart.incomplete');
        return [about, incomplete].filter(Boolean).join(' · ') || undefined;
    }

    // =========================================================================
    // Lifecycle
    // =========================================================================

    onMount(() => {
        const darkObserver = onThemeClassChange(() => {
            redrawRevision += 1;
        });
        const chartColors = onChartColorsChange(() => {
            redrawRevision += 1;
        });
        return () => {
            darkObserver.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            disposeChart();
        };
    });

    /** The line standing out for the caller (`pointed`). */
    let shownLine: string | null = null;

    /**
     * Draws the line the caller points at as under the mouse (the others fade, the series' own `focus`), and puts the one
     * before it back. The chart's element says which line it is (`data-pointed-line`): a canvas has nothing else to read.
     */
    function applyPointed(): void {
        const wanted = pointed && drawn.some((line) => line.id === pointed) ? pointed : null;
        if (!chart) return;
        if (shownLine && shownLine !== wanted) chart.dispatchAction({type: 'downplay', seriesId: shownLine});
        if (wanted) chart.dispatchAction({type: 'highlight', seriesId: wanted});
        shownLine = wanted;
        const element = chart.getDom() as HTMLElement;
        if (wanted) element.setAttribute('data-pointed-line', wanted);
        else element.removeAttribute('data-pointed-line');
    }

    // On its own: pointing never redraws the chart.
    $effect(() => {
        applyPointed();
    });

    function disposeChart(): void {
        touchPanHandle?.dispose();
        touchPanHandle = null;
        stopTooltipMarquee?.();
        stopTooltipMarquee = null;
        chart?.dispose();
        chart = null;
        shownLine = null;
    }

    $effect(() => {
        void drawn;
        void dashOf;
        void view;
        void currency;
        void colorOf;
        void redrawRevision;
        // The axes and the tooltip are written in the interface locale, and ECharts runs its formatters outside
        // effect tracking: a language switch and the privacy toggle must redraw from here.
        void uiLocale();
        void isPrivacyEnabled();
        void portfolioLabel;
        const container = chartContainer;
        if (chartState !== 'ready' || !container) {
            // Leaving `ready` removes the canvas host: an instance left on the detached node would draw into nothing.
            disposeChart();
            return;
        }
        void tick().then(() => {
            if (chartContainer === container) renderChart();
        });
    });

    // =========================================================================
    // The option
    // =========================================================================

    /** The value of a tooltip item: ECharts hands `[date, value]`. */
    function itemValue(item: TooltipItem): number | null {
        const raw = Array.isArray(item.value) ? item.value[item.value.length - 1] : item.value;
        return typeof raw === 'number' && Number.isFinite(raw) ? raw : null;
    }

    function itemDate(item: TooltipItem): string {
        return Array.isArray(item.value) ? String(item.value[0]) : '';
    }

    /** One tooltip row's value: money in Abs; in %, the base-100 number with its signed percent (value − 100) beside it. */
    function tooltipValue(value: number, mutedColor: string): string {
        if (view === 'absolute') return escapeHtml(formatCurrencyAmountPlain(value, currency, {showSign: true}));
        // Rolling: the backend's percentage points as they are, signed.
        if (view === 'rolling') return escapeHtml(formatPercent(value, {digits: 2}));
        const level = formatPercent(value, {suffix: '', signed: false, digits: 2});
        // `value − 100` is a change of unit (base 100 → percent), the one `positionsSeries.ts` declares.
        const change = formatPercent(value - REFERENCE_LEVEL.percentage, {digits: 2});
        return `${escapeHtml(level)} <span style="color:${mutedColor};font-weight:400">(${escapeHtml(change)})</span>`;
    }

    /** No wider than the chart, minus ECharts' box padding and `tooltipPositionSide`'s margins: on a phone a long name gives way (ellipsis) instead of leaving the screen. */
    function fitToChart(html: string): string {
        const width = chart?.getWidth() ?? 0;
        return width > 0 ? fitTooltipToWidth(html, width - 32) : html;
    }

    /** The points whose neighbours are both unknown: a line has nothing to join them to, so they get a symbol. */
    function isolatedPoints(line: PositionLine): boolean[] {
        const known = line.points.map((point) => point.value !== null);
        return known.map((here, i) => here && !known[i - 1] && !known[i + 1]);
    }

    /** The shape of the lines (FB-3): the user's choice, with steps only when every drawn line is the Dashboard's steps. */
    function drawnShape() {
        return effectiveLineShape(
            getGlobalLineShape(),
            drawn.every((line) => line.stepped),
        );
    }

    function buildSeries(closedMarkerFill: string, referenceColor: string): echarts.SeriesOption[] {
        const level = REFERENCE_LEVEL[view];
        const built = drawn.map((line, index) => {
            const color = colorOf(line.id);
            const isolated = isolatedPoints(line);
            const series: echarts.SeriesOption & Record<string, unknown> = {
                id: line.id,
                name: labelOf(line),
                type: 'line',
                data: line.points.map((point) => namedPoint(point.date, point.value)),
                connectNulls: false,
                showSymbol: isolated.some(Boolean),
                symbol: (_value: unknown, params: {dataIndex: number}) => (isolated[params.dataIndex] ? 'circle' : 'none'),
                symbolSize: 6,
                lineStyle: {color, width: line.kind === 'portfolio' ? 2.5 : 1.75, type: dashOf.get(line.id) ?? 'solid'},
                itemStyle: {color},
                emphasis: {focus: 'series'},
            };
            // The window's start, drawn once: the first series carries it.
            if (index === 0) {
                series.markLine = {
                    silent: true,
                    symbol: 'none',
                    label: {show: false},
                    lineStyle: {type: 'dashed', color: referenceColor, width: 1},
                    data: [{yAxis: level}],
                };
            }
            // A closed position ends on its last known day: a ringed point says the line stops there for a reason.
            if (line.closedOn) {
                const last = [...line.points].reverse().find((point) => point.value !== null);
                if (last) {
                    series.markPoint = {
                        silent: true,
                        symbol: 'circle',
                        symbolSize: 9,
                        label: {show: false},
                        itemStyle: {color: closedMarkerFill, borderColor: color, borderWidth: 2},
                        data: [{name: line.id, coord: [last.date, last.value as number]}],
                    };
                }
            }
            return series;
        });
        return applyLineShape(built, drawnShape());
    }

    function buildOption(isDark: boolean, skipAnimation: boolean): echarts.EChartsOption {
        const neutrals = chartNeutrals(isDark, chartContainer);
        const box = buildTooltipTheme(isDark, chartContainer);
        const level = REFERENCE_LEVEL[view];
        const dates = [...new Set(drawn.flatMap((line) => line.points.map((point) => point.date)))].sort();
        const width = chartContainer?.clientWidth ?? 0;
        lastWidth = width;
        const xAxisPolicy = buildResponsiveXAxisPolicy({width, values: dates, locale: uiLocale(), axisType: 'time'});
        const gridRight = timeAxisGridRight({width, values: dates, locale: uiLocale(), base: '4%', measure: axisLabelMeasure(chart, 12)});
        const labelById = new Map(lines.map((line) => [line.id, labelOf(line)]));
        const steps = drawnShape() === 'steps';

        // The reference line must stay on the plot, whatever the lines do.
        const yBounds = {min: (extent: {min: number}) => Math.min(extent.min, level), max: (extent: {max: number}) => Math.max(extent.max, level)};
        // Abs: money, masked under privacy, D18 and D25 (`valueAxisTicks`): a bound taken from the data gets a blank
        // label. %: the base-100 numbers as they are (112), public.
        const moneyTicks = hideRawEdgeLabels(yBounds, (value) => formatAxisCurrency(value, currency));
        const percentTick = (value: number) => (view === 'rolling' ? formatPercent(value, {digits: 1, trim: true}) : formatPercent(value, {suffix: '', signed: false, digits: 1, trim: true}));
        const yTicks = view === 'absolute' ? moneyTicks : {bounds: yBounds, formatter: percentTick};

        return {
            ...(skipAnimation ? {animation: false, animationDuration: 0, animationDurationUpdate: 0} : CHART_ANIMATION_CONFIG),
            backgroundColor: 'transparent',
            grid: {left: '3%', right: gridRight, bottom: '28px', top: '12px', containLabel: true},
            tooltip: {
                trigger: 'axis',
                confine: true,
                position: tooltipPositionSide,
                // `snap: false`: the pointer's own day, which the tooltip of a step line reads (`pointedDay`).
                axisPointer: {type: 'line', snap: false, lineStyle: {color: neutrals.axisPointer.line}},
                backgroundColor: box.bg,
                borderColor: box.border,
                borderWidth: 1,
                textStyle: {color: box.textColor, fontSize: 12},
                formatter: (params: unknown) => {
                    // The steps: each drawn line says what it says on the pointed day (the point holding it), a line that does not
                    // exist that day is not listed. ECharts would hand each line the point nearest to the pointer.
                    const day = pointedDay;
                    if (day !== null && steps) {
                        const onDay = drawn
                            .map((line) => ({id: line.id, value: lineOnDay(line, day)?.value ?? null}))
                            .filter((row): row is {id: string; value: number} => row.value !== null)
                            .sort((left, right) => right.value - left.value);
                        if (onDay.length === 0) return '';
                        const dayHeader = buildTooltipHeader(escapeHtml(formatDayWithWeekday(day)), box.mutedColor, {from: day, to: day});
                        return fitToChart(dayHeader + onDay.map((row) => buildMarqueeTooltipBlockRow(escapeHtml(labelById.get(row.id) ?? row.id), tooltipValue(row.value, box.mutedColor), colorOf(row.id))).join(''));
                    }
                    const items = (Array.isArray(params) ? params : [params]) as TooltipItem[];
                    const rows = items
                        .map((item) => ({id: item.seriesId, value: itemValue(item), date: itemDate(item)}))
                        .filter((row): row is {id: string; value: number; date: string} => typeof row.id === 'string' && row.value !== null)
                        .sort((left, right) => right.value - left.value);
                    if (rows.length === 0) return '';
                    const header = buildTooltipHeader(escapeHtml(formatDayWithWeekday(rows[0].date)), box.mutedColor, {from: rows[0].date, to: rows[0].date});
                    return fitToChart(header + rows.map((row) => buildMarqueeTooltipBlockRow(escapeHtml(labelById.get(row.id) ?? row.id), tooltipValue(row.value, box.mutedColor), colorOf(row.id))).join(''));
                },
            },
            // Zoom and pan on the time axis. No window is named, so a redraw keeps the user's; `none` keeps every step line whole (a filter would
            // start it at its first point inside the window, losing the step carried in).
            dataZoom: [{type: 'inside', xAxisIndex: 0, filterMode: 'none', ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG}],
            xAxis: {
                type: 'time',
                axisPointer: {snap: false},
                ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                axisLabel: {color: neutrals.dashboard.text, fontSize: 12, rotate: 0, formatter: xAxisPolicy.formatter, ...(xAxisPolicy.axisLabel ?? {})},
                axisLine: {lineStyle: {color: neutrals.dashboard.gridLine}},
                splitLine: {show: false},
            },
            yAxis: {
                type: 'value',
                scale: true,
                ...yTicks.bounds,
                axisLabel: {
                    color: neutrals.dashboard.text,
                    fontSize: 12,
                    formatter: yTicks.formatter,
                },
                axisLine: {show: false},
                splitLine: {lineStyle: {color: neutrals.dashboard.gridLine, type: 'dashed'}},
            },
            series: buildSeries(neutrals.lots.markerRing, neutrals.growth.pnlReference),
        };
    }

    function renderChart(skipAnimation = false): void {
        const container = chartContainer;
        if (!container || chartState !== 'ready') return;

        if (chart && chart.getDom() !== container) disposeChart();
        if (!chart) {
            chart = echarts.init(container, CHART_INIT_THEME, chartInitOptions(container));
            attachChartReady(chart, container, 'positions-return');
            // The day the pointer is on, exact because the time axis sets `snap: false`.
            chart.on('updateAxisPointer', (event: unknown) => {
                const value = (event as {axesInfo?: Array<{value?: unknown}>}).axesInfo?.[0]?.value;
                pointedDay = typeof value === 'number' && Number.isFinite(value) ? dayOfAxisValue(value) : null;
            });
            attachDaySnap(chart);
            touchPanHandle = attachDataZoomTouchPan(chart, container);
            // A name too long for the tooltip's row scrolls by itself, as the legend's badges do.
            stopTooltipMarquee = attachOverflowMarqueeToDescendants(container);
            scheduleFirstRenderStabilityFix(chart, container);
        }
        resizeWatcher.observe(container);

        chart.setOption(buildOption(isDarkTheme(), skipAnimation), CHART_SET_OPTION_OPTS);
        // A new option forgets what stood out: a line that has just appeared under the pointer is lit too.
        applyPointed();
    }
</script>

<div class="flex flex-col gap-2 text-lf-primary" data-testid="positions-return-chart" data-state={chartState} data-view={view} data-line-count={drawn.length}>
    <h3 class="text-sm font-semibold text-lf-secondary">{$_('dashboard.positionsChart.title')}</h3>

    {#if lines.length > 0}
        <div class="flex flex-wrap gap-1.5" role="group" aria-label={$_('dashboard.positionsChart.title')}>
            {#each lines as line (line.id)}
                {@const visible = !hiddenIds.has(line.id)}
                {@const dash = dashOf.get(line.id)}
                <Button
                    size="xs"
                    pill
                    outline
                    class="max-w-full"
                    pressed={visible}
                    label={labelOf(line)}
                    help={legendHelp(line)}
                    onclick={() => ontoggle?.(line.id)}
                    data-testid="positions-chart-legend-{line.id}"
                    data-kind={line.kind}
                    data-closed={line.closedOn ? 'true' : 'false'}
                    data-dash={typeof dash === 'object' ? 'dash-dot' : (dash ?? 'solid')}
                >
                    <!-- The line's own colour is data: a swatch before the name, on the outline toggle's card or panel (BTN-COL). -->
                    {#snippet leading()}
                        <span class="inline-block h-2.5 w-2.5 rounded-full {visible ? '' : 'opacity-40'}" style="background-color: {colorOf(line.id)}" data-testid="positions-chart-swatch-{line.id}"></span>
                    {/snippet}
                    <span class="flex items-center gap-1.5">
                        <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-56 {line.kind === 'portfolio' ? 'font-semibold' : ''}" data-testid="positions-chart-legend-name-{line.id}">{labelOf(line)}</span>
                        {#if line.closedOn}
                            <Flag size={12} class="shrink-0" aria-hidden="true" />
                        {/if}
                        {#if !line.complete}
                            <span class="inline-flex shrink-0 text-lf-warning" data-testid="positions-chart-incomplete-{line.id}">
                                <TriangleAlert size={12} aria-hidden="true" />
                            </span>
                        {/if}
                    </span>
                </Button>
            {/each}
        </div>
    {/if}

    {#if view === 'rolling' && windowControls}
        <div data-testid="positions-chart-window">
            {@render windowControls()}
        </div>
    {/if}

    <!-- The plot, with the view toggle on it (Abs / %), top right as the Growth chart's toggles are (FB-12) -->
    <div class="relative" data-testid="positions-chart-plot">
        <div class="absolute right-1 top-1 z-10 rounded-lg shadow-sm shadow-lf-shadow-card">
            <ButtonGroup label={$_('dashboard.positionsChart.title')}>
                <!-- The icons of the Assets list's view toggle (F-3): each button names itself and explains its view. -->
                {#each VIEWS as option (option)}
                    {#if option === 'percentage'}
                        <Button label={$_(VIEW_LABEL_KEYS[option])} shortLabel="%" help={VIEW_HINT_KEYS[option]} size="sm" compact pressed={view === option} onclick={() => onviewchange?.(option)} data-testid="positions-chart-view-{option}" />
                    {:else}
                        <Button label={$_(VIEW_LABEL_KEYS[option])} help={VIEW_HINT_KEYS[option]} display="icon" size="sm" compact pressed={view === option} onclick={() => onviewchange?.(option)} data-testid="positions-chart-view-{option}">
                            {#snippet leading()}
                                {#if option === 'absolute'}
                                    <ChartLine size={14} data-testid="positions-chart-view-{option}-icon" />
                                {:else}
                                    <CalendarSync size={14} data-testid="positions-chart-view-{option}-icon" />
                                {/if}
                            {/snippet}
                        </Button>
                    {/if}
                {/each}
            </ButtonGroup>
        </div>

        {#if chartState === 'loading'}
            <div class="animate-pulse rounded bg-lf-panel" style:height data-testid="positions-chart-skeleton" aria-busy="true" aria-label={$_('common.loading')}></div>
        {:else if chartState === 'failed'}
            <div class="flex items-center justify-center rounded border border-dashed border-lf-input px-4 text-center text-sm text-lf-danger" style:height data-testid="positions-chart-failed" role="alert">
                {$_('dashboard.positionsChart.failed')}
            </div>
        {:else if chartState === 'empty'}
            <div class="flex items-center justify-center rounded border border-dashed border-lf-input px-4 text-center text-sm text-lf-muted" style:height data-testid="positions-chart-hint">
                {$_('dashboard.positionsChart.hint')}
            </div>
        {:else}
            <div bind:this={chartContainer} class="w-full" style:height data-testid="positions-chart-canvas"></div>
        {/if}
    </div>

    {#if lines.length > 0 && hasPortfolioLine && note}
        <p class="text-xs text-lf-muted" data-testid="positions-chart-note">{note}</p>
    {/if}
</div>
