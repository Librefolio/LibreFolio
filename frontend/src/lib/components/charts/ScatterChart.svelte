<script lang="ts">
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    /**
     * ScatterChart — risk against return, one dot per thing.
     *
     * This exists because `LineChart` cannot draw it, and the reason is worth
     * stating once so nobody spends an afternoon rediscovering it: `LineChart`
     * pins every series to `{type: 'category', data: dates}` and offers no prop
     * to change that. It has an internal scatter mode, but it feeds it
     * `dates.indexOf(d.date)` — a date turned into a category index. A
     * risk/return plot has no dates at all: both coordinates are continuous
     * numbers. Routed through `LineChart` the result is not a broken chart, it
     * is a *plausible* one — diamonds sitting on a time axis, correct-looking
     * and wrong.
     *
     * So both axes here are `type: 'value'`, and there is a unit test that says
     * so, because that single word is the whole reason for the file.
     *
     * Following the house pattern (`CorrelationHeatmap`), the arithmetic lives
     * in `scatterChartHelpers.ts` and is unit-tested there; this file is the
     * drawing. Its own spec, `ScatterChart.test.ts`, pins only the wiring the
     * builder cannot see: the selection reaching it, and a click coming back as
     * the id of the point clicked.
     *
     * Three things the container publishes deliberately:
     *
     * - `data-point-count` / `data-dropped-count`: what actually got plotted.
     *   A dot lost to a `NaN` is invisible inside a canvas, and a test that
     *   cannot see it cannot fail on it.
     * - `data-selected-id`: the selection the chart was handed, `""` for none.
     *   A highlight inside a canvas is just as invisible.
     * - `data-chart-ready`, via `attachChartReady`: without it an E2E has no
     *   signal to wait on and goes back to sleeping for a fixed number of
     *   milliseconds, which is how a suite becomes slow and flaky at once.
     *
     * Handed `trajectory` instead of `points` it draws the same chart over time (release 1.5, «Trajectory»): the
     * option comes from `scatterTrajectoryOption.ts`, and this file keeps what only a live chart can — the zoom, set
     * once and kept while time runs, the way back to the whole picture, and two fingers to move it on a phone. It then
     * publishes `data-instant` (the published date nearest to the position) and `data-zoomed`.
     */
    import {tick} from 'svelte';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {createEChartHost} from './echartHost.svelte';
    import type {ECharts} from './echarts';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from './echartsAnimationConfig';
    import {buildTooltipTheme, tooltipPositionAboveFinger} from './echartsTooltipHelpers';
    import {buildScatterOption, SCATTER_CHART_HEIGHT, type RiskReturnPoint} from './scatterChartHelpers';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {buildXYDataZoom, readZoomPercent} from './chartCoreHelpers';
    import {attachDataZoomTouchPan} from './echartsDataZoomTouchPan';
    import {nearestInstant, type Coordinates} from './scatterTrajectory';
    import {buildTrajectoryOption, trajectoryTooltip, type TrajectoryOptionInput, type TrajectoryView} from './scatterTrajectoryOption';

    interface Props {
        /** The still chart's points; left out when `trajectory` is given. */
        points?: readonly RiskReturnPoint[];
        /** The subjects over time and the position of the time bar: the chart then moves. */
        trajectory?: TrajectoryView;
        /**
         * Axis titles and the line's name, already translated. The component
         * takes no i18n dependency of its own: the caller owns the catalogue
         * and knows which surface the chart is standing on.
         */
        labels: {volatility: string; return: string; capitalMarketLine: string};
        height?: string;
        /** Rendered as `data-testid`; also namespaces the chart-ready signal. */
        testId?: string;
        /** Shown when nothing is placeable. Supplied already translated; defaults to the house em-dash. */
        emptyLabel?: string;
        /**
         * Id of the point to draw as selected, or `null` for none. The caller owns the
         * selection; the chart only shows it. The Dashboard passes nothing.
         */
        selectedId?: string | null;
        /** Called with the id of the point clicked. A click on the line or on empty space calls nothing. */
        onpointclick?: (id: string) => void;
    }

    let {points = [], trajectory, labels, height = SCATTER_CHART_HEIGHT, testId = 'risk-return-scatter', emptyLabel = '—', selectedId = null, onpointclick}: Props = $props();

    const moving = $derived(trajectory !== undefined);
    /** The drawing's size, known once there is a chart: a narrow one gets short names and smaller marks. */
    let width = $state(800);
    let heightPx = $state(420);
    let zoomed = $state(false);
    /** The window the zoom belongs to. */
    let zoomKey: string | undefined;
    /** The instance that has been handed an option: only that one has a grid to say where a value is drawn. */
    let optioned: ECharts | null = null;

    let container: HTMLDivElement | undefined = $state(undefined);
    const host = createEChartHost({
        name: () => testId,
        // Once per instance: `render()` runs on every option change, and a listener added each time would report one
        // click as many. The line's datum is a bare pair and carries no id, so only a dot answers.
        setup: (chart, element) => {
            chart.on('click', (params) => {
                const id = (params?.data as {id?: unknown} | undefined)?.id;
                if (typeof id === 'string') onpointclick?.(id);
            });
            if (!moving) return;
            // Before the first option is read: a phone's first frame is already the narrow one.
            measure(chart);
            zoomed = false;
            chart.on('datazoom', () => {
                const zooms = (chart.getOption()?.dataZoom ?? []) as {start?: unknown; end?: unknown}[];
                zoomed = zooms.map(readZoomPercent).some((window) => window.start > 0 || window.end < 100);
            });
            const pan = attachDataZoomTouchPan(chart, element, {axes: 'xy'});
            return () => pan.dispose();
        },
        onResize: (chart) => {
            chart.resize();
            if (moving) measure(chart);
        },
    });

    function measure(chart: ECharts): void {
        width = chart.getWidth();
        heightPx = chart.getHeight();
    }

    /** What the moving chart's option and tooltip are built from. */
    function trajectoryInput(view: TrajectoryView): TrajectoryOptionInput {
        const chart = host.chart;
        return {
            trajectory: view.data,
            position: view.position,
            centre: view.centre,
            selectedId,
            dark: host.dark,
            scope: container,
            labels: {...labels, ...view.labels},
            size: {width, height: heightPx},
            // Before its first option ECharts throws, and a throw here stops the whole page's redraw: the names of the
            // first frame are placed by estimate.
            toPixel: chart && chart === optioned ? (point: Coordinates) => chart.convertToPixel({gridIndex: 0}, point) as Coordinates : undefined,
        };
    }

    /** Rebuilt on a theme switch and on the Designer Lab's colour edits (C4): its roles are read again. */
    let built = $derived.by(() => {
        void host.colorsRevision;
        if (trajectory) return {moving: true as const, ...buildTrajectoryOption(trajectoryInput(trajectory))};
        return {moving: false as const, ...buildScatterOption({points, dark: host.dark, labels, selectedId})};
    });
    const pointCount = $derived(built.moving ? built.dotCount : points.length - built.droppedCount);
    const instant = $derived(trajectory?.data.dates[nearestInstant(trajectory.data.dates, trajectory.position)]);

    $effect(() => {
        void built;
        // The axes are written in the interface locale: a language switch redraws them (M-18).
        void uiLocale();
        void tick().then(() => {
            // Going empty removes the canvas host from the DOM, leaving the ECharts
            // instance bound to a detached node. Refilling then draws into nothing
            // — a blank chart with no error anywhere. Dispose instead, and let the
            // next non-empty render build a fresh instance.
            if (built.isEmpty || !container) {
                host.dispose();
                return;
            }
            render(container);
        });
    });

    /** Both coordinates are fractions, so both read as percentages. */
    function axisPercent(value: number): string {
        return formatPercent(value, {scale: 100, signed: false, digits: 1});
    }

    function render(element: HTMLDivElement): void {
        host.draw(element, (chart, first) => draw(chart, element, first));
    }

    function draw(chart: ECharts, element: HTMLDivElement, first: boolean): void {
        const {xAxis, yAxis, ...rest} = built.option;
        const box = buildTooltipTheme(host.dark, element);
        // The zoom is handed over once: a later option without it leaves the reader's window where it is. One finger
        // scrolls the page, so it drags the chart only where the pointer is not one.
        const zoom = built.moving && first ? {dataZoom: buildXYDataZoom(!(globalThis.matchMedia?.('(pointer: coarse)').matches ?? false))} : {};

        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                ...rest,
                ...zoom,
                // The helper leaves the numbers as fractions; turning 0.1 into "10.0%"
                // is presentation, so it is applied here rather than baked into the
                // option builder that the unit tests assert on.
                xAxis: {...xAxis, axisLabel: {...xAxis.axisLabel, formatter: axisPercent}},
                yAxis: {...yAxis, axisLabel: {...yAxis.axisLabel, formatter: axisPercent}},
                tooltip: {
                    position: tooltipPositionAboveFinger,
                    confine: true,
                    // The shared box: without it ECharts drew its own, white in both themes (B4).
                    backgroundColor: box.bg,
                    borderColor: box.border,
                    textStyle: {color: box.textColor},
                    formatter: (params: {data?: {id?: string; name?: string; value?: [number, number]; detail?: string}}) => {
                        const item = params.data;
                        if (trajectory) return item?.id ? trajectoryTooltip(trajectoryInput(trajectory), item.id) : '';
                        if (!item?.value) return '';
                        const [volatility, annualReturn] = item.value;
                        const nameHtml = escapeHtml(String(item.name ?? ''));
                        // The caller's line — what the dot weighs, or that it is the benchmark —
                        // sits under the name, because it says what the dot is before where.
                        const detailHtml = item.detail ? `<div>${escapeHtml(item.detail)}</div>` : '';
                        return [`<div style="font-weight:600">${nameHtml}</div>`, detailHtml, `<div style="margin-top:4px">${labels.volatility}: ${axisPercent(volatility)}</div>`, `<div>${labels.return}: ${formatPercent(annualReturn, {scale: 100, digits: 1})}</div>`].join('');
                    },
                },
            },
            CHART_SET_OPTION_OPTS,
        );
        optioned = chart;
        if (!trajectory) return;
        if (!first && trajectory.zoomKey !== zoomKey) showAll();
        zoomKey = trajectory.zoomKey;
    }

    /** Back to the whole picture, on both axes. */
    function showAll(): void {
        host.chart?.dispatchAction({
            type: 'dataZoom',
            batch: [
                {dataZoomIndex: 0, start: 0, end: 100},
                {dataZoomIndex: 1, start: 0, end: 100},
            ],
        });
        zoomed = false;
    }
</script>

<div class="relative w-full" data-testid={testId} data-point-count={pointCount} data-dropped-count={built.moving ? 0 : built.droppedCount} data-selected-id={selectedId ?? ''} data-instant={instant} data-zoomed={moving ? zoomed : undefined}>
    {#if built.isEmpty}
        <!-- An empty canvas is indistinguishable from a broken one, so the empty
             case says so in words rather than rendering nothing. -->
        <div class="flex items-center justify-center rounded-lg border border-dashed border-lf-input text-sm text-lf-muted" style:height data-testid="{testId}-empty">
            {emptyLabel}
        </div>
    {:else}
        <!-- A chart set up to move is not the still one: a switch between the two draws a new instance. -->
        {#key moving}
            <div bind:this={container} class={moving ? 'w-full touch-pan-y' : 'w-full'} style:height data-testid="{testId}-surface"></div>
        {/key}
        {#if zoomed && trajectory}
            <div class="absolute right-2 top-0">
                <Button size="xs" label={trajectory.labels.showAll} display="text" onclick={showAll} data-testid="{testId}-show-all" />
            </div>
        {/if}
    {/if}
</div>
