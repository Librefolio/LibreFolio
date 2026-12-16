<script lang="ts">
    /**
     * TimelineLanesChart — a generic ECharts timeline with lanes (PF-T1, plan PF).
     *
     * A lane holds bands (from… to…), ticks (one day) and marks (one version, with who wrote it). It knows nothing of
     * profiles or coupons: it takes a model (`timelineLanes.ts`) and draws it (`timelineLanesOption.ts`). The classification
     * card, the «history of a datum» window and the coupon calendar are its users.
     *
     * - **The caller owns the choice.** `selected` (the ticks chosen) and `cursor` (the day chosen) come in; a click goes
     *   out — `onpick(id)` for a tick (`null` on the second click on it, and on a click on nothing while something is
     *   chosen), `oncursor(day)` for a single version. A click on a group of close versions narrows the zoom to it.
     * - **The window follows the choice.** A chosen tick outside the window moves it (`windowContaining`).
     * - **The state is published on the root**, because an E2E cannot click a canvas: `data-selected` (the chosen ids, joined
     *   by a comma), `data-cursor` (the day), `data-zoom` (`first day/last day` of the window), and `data-chart-ready`.
     * - **The period of the page** (`period`, PF-D41): a band over its days and the vertical mark on its last day, which says
     *   the word «today» when that day is today and the date when it is not (PF-D40).
     * - **No money, no translation of its own** besides the zoom buttons: the lanes carry text the caller has already written
     *   and formatted; a personal amount in it is masked by the caller (`src/lib/utils/privacy`).
     * - **Colours** are read again at every draw (`resolveTimelineColors`), and the chart draws again on a theme switch and on
     *   the Designer Lab's edits.
     */
    import {onMount, tick, untrack} from 'svelte';
    import * as echarts from 'echarts';
    import {Maximize2, ZoomIn, ZoomOut} from 'lucide-svelte';

    import Button from '$lib/components/ui/button/Button.svelte';
    import {_ as t} from '$lib/i18n';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';

    import {CHART_INIT_THEME} from './chartFont';
    import {chartInitOptions} from './chartPixelRatio';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from './echartsDataZoomTouchPan';
    import {CHART_SET_OPTION_OPTS} from './echartsAnimationConfig';
    import {scheduleFirstRenderStabilityFix} from './echartsTooltipHelpers';
    import {buildTimelineLanesOption, resolveTimelineColors} from './timelineLanesOption';
    import {dayMs, dayPixel, groupZoomRange, laneLayout, markGroupsOf, msDay, nextPick, openWindow, percentOf, windowContaining, windowDays, zoomedWindow, type TimelineLane, type TimelinePeriod, type ZoomWindow} from './timelineLanes';

    interface Props {
        lanes: readonly TimelineLane[];
        /** The first and last day of the axis. */
        start: string;
        end: string;
        /** The real today. */
        today: string;
        /** The word on the mark when the period ends today; defaults to the interface's «today». */
        todayLabel?: string;
        /** The page's period: its band, and where the vertical mark stands (`today` when absent). */
        period?: TimelinePeriod;
        /** `false`: no band over the period, only the mark on its last day (the classification card's axis is the period itself). */
        periodBand?: boolean;
        /** The day chosen: a line crosses the lanes there. */
        cursor?: string;
        /** The ids of the ticks chosen. */
        selected?: readonly string[];
        /** The days the axis opens on; the whole axis when absent. */
        open?: {from: string; to: string};
        /** A click on a tick: its id, or `null` to clear the choice. */
        onpick?: (id: string | null) => void;
        /** A click on a single version: its day. */
        oncursor?: (day: string) => void;
        /** The narrowest window, in days. */
        minSpanDays?: number;
        /** The width of the column with the lanes' names on a wide card. */
        nameWidth?: number;
        /** Rendered as `data-testid`; also names the chart-ready signal. */
        testId?: string;
    }

    let {lanes, start, end, today, todayLabel, period, periodBand = true, cursor, selected = [], open, onpick, oncursor, minSpanDays = 7, nameWidth, testId = 'timeline-lanes'}: Props = $props();

    let container: HTMLDivElement | undefined = $state(undefined);
    let chart: echarts.ECharts | null = null;
    let touchPan: DataZoomTouchPanHandle | null = null;
    let dark = $state(false);
    /** Bumped by the Designer Lab's colour edits (C4): the option is rebuilt and its roles read again. */
    let chartColorsRevision = $state(0);
    /** The width ECharts measured, in pixels: it decides the layout (a phone puts the names above the lanes). */
    let width = $state(900);
    let win: ZoomWindow = $state({start: 0, end: 100});

    const resizeWatcher = createResizeWatcher(() => {
        chart?.resize();
        if (chart) width = chart.getWidth();
    });

    const startMs = $derived(dayMs(start));
    const endMs = $derived(dayMs(end));
    const layout = $derived(laneLayout(width, lanes.length, nameWidth));

    /** The window the axis opens on follows the axis and the days asked: a new axis is a new window. */
    $effect(() => {
        const opened = openWindow(startMs, endMs, open);
        untrack(() => {
            win = opened;
        });
    });

    /** The first chosen tick that lies on a lane, as a time: the window holds it. */
    const chosenMs = $derived.by(() => {
        for (const id of selected) {
            for (const lane of lanes) {
                const found = lane.ticks?.find((entry) => entry.id === id);
                if (found) return dayMs(found.day);
            }
        }
        return null;
    });

    $effect(() => {
        const at = chosenMs;
        if (at === null) return;
        untrack(() => {
            const moved = windowContaining(win, at, startMs, endMs);
            if (moved.start !== win.start || moved.end !== win.end) win = moved;
        });
    });

    const zoomDays = $derived(windowDays(win, startMs, endMs));

    onMount(() => {
        dark = isDarkTheme();
        const darkObserver = onThemeClassChange(() => {
            dark = isDarkTheme();
        });
        const chartColors = onChartColorsChange(() => {
            chartColorsRevision += 1;
        });
        return () => {
            darkObserver.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            touchPan?.dispose();
            chart?.dispose();
            chart = null;
        };
    });

    $effect(() => {
        // Everything the drawing depends on is read here, so each of them draws again.
        void [lanes, start, end, today, todayLabel, period, periodBand, cursor, selected, win.start, win.end, dark, chartColorsRevision, layout, container];
        void uiLocale();
        void tick().then(render);
    });

    function formatDay(day: string): string {
        return new Intl.DateTimeFormat(uiLocale(), {dateStyle: 'medium', timeZone: 'UTC'}).format(new Date(dayMs(day)));
    }

    function monthNames(): string[] {
        const names = new Intl.DateTimeFormat(uiLocale(), {month: 'short', timeZone: 'UTC'});
        return Array.from({length: 12}, (_, month) => names.format(new Date(Date.UTC(2026, month, 1))));
    }

    function render(): void {
        if (!container) return;
        if (!chart) {
            chart = echarts.init(container, CHART_INIT_THEME, chartInitOptions(container));
            attachChartReady(chart, container, testId);
            scheduleFirstRenderStabilityFix(chart, container);
            touchPan = attachDataZoomTouchPan(chart, container);
            chart.on('click', onChartClick);
            chart.on('datazoom', onDataZoom);
            // A click on nothing: the choice is cleared, once, by the canvas layer — no shape is under it.
            chart.getZr().on('click', (event: {target?: unknown}) => {
                if (!event.target && selected.length > 0) onpick?.(null);
            });
            width = chart.getWidth();
        }
        resizeWatcher.observe(container);

        const colors = resolveTimelineColors(dark, container);
        const measured = laneLayout(chart.getWidth(), lanes.length, nameWidth);
        const plotWidth = Math.max(chart.getWidth() - measured.gridLeft - measured.gridRight, 1);
        const markGroups = markGroupsOf(lanes, dayPixel(startMs, endMs, win, plotWidth));

        chart.setOption(
            buildTimelineLanesOption({
                lanes,
                start,
                end,
                today,
                todayWord: todayLabel ?? $t('chart.timeline.today'),
                period,
                periodBand,
                cursor,
                selected,
                window: win,
                layout: measured,
                colors,
                monthNames: monthNames(),
                formatDay,
                minSpanDays,
                markGroups,
            }),
            CHART_SET_OPTION_OPTS,
        );
    }

    interface ClickParams {
        seriesId?: string;
        data?: {tick?: {id: string | null}; mark?: {day: string; pickable?: boolean}; group?: {day: string}[]};
    }

    function onChartClick(raw: unknown): void {
        const params = raw as ClickParams;
        const data = params?.data;
        if (!data) return;
        if (params.seriesId === 'ticks' && data.tick) {
            if (data.tick.id === null) return;
            onpick?.(nextPick(selected, data.tick.id));
            return;
        }
        if (params.seriesId !== 'marks') return;
        if (data.group) {
            const {startMs: from, endMs: to} = groupZoomRange(data.group);
            chart?.dispatchAction({type: 'dataZoom', startValue: from, endValue: to});
            win = {start: Math.max(0, percentOf(from, startMs, endMs)), end: Math.min(100, percentOf(to, startMs, endMs))};
        } else if (data.mark?.pickable) {
            oncursor?.(data.mark.day);
        }
    }

    /** The user zoomed or panned on the canvas: the window follows. */
    function onDataZoom(): void {
        const option = chart?.getOption() as {dataZoom?: {start?: number; end?: number}[]} | undefined;
        const zoom = option?.dataZoom?.[0];
        if (zoom?.start === undefined || zoom.end === undefined) return;
        if (Math.abs(zoom.start - win.start) > 0.01 || Math.abs(zoom.end - win.end) > 0.01) win = {start: zoom.start, end: zoom.end};
    }

    function zoomBy(factor: number): void {
        win = zoomedWindow(win, factor);
    }
</script>

<div class="w-full" data-testid={testId} data-selected={selected.join(',')} data-cursor={cursor ?? ''} data-zoom={`${zoomDays[0]}/${zoomDays[1]}`}>
    <div class="mb-1 flex items-center justify-end gap-1">
        <Button label={$t('chart.timeline.zoomOut')} icon={ZoomOut} display="icon" size="xs" onclick={() => zoomBy(2)} data-testid="{testId}-zoom-out" />
        <Button label={$t('chart.timeline.zoomIn')} icon={ZoomIn} display="icon" size="xs" onclick={() => zoomBy(0.5)} data-testid="{testId}-zoom-in" />
        <Button label={$t('chart.timeline.zoomAll')} icon={Maximize2} display="icon-text" size="xs" onclick={() => zoomBy(0)} data-testid="{testId}-zoom-all" />
    </div>
    <div bind:this={container} class="w-full" style:height="{layout.height}px"></div>
</div>
