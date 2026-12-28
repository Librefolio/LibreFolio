<!--
  ProfileHistoryChart — the big chart of «Storia del dato» (plan 68, E6b; the mock's shot 13): the steps of one voice
  from its first day, a point where each step starts in the shape and colour of who wrote it (`profileHistory`). It publishes the number
  of points it draws (`data-point-count`) and how many were written by hand (`data-hand-count`).

  The colours are roles, read on the chart's own element at each draw: the line is the price line's, a hand-written
  point the info role, one from before the profile hollow, the axes the price axes' neutrals. A theme switch, or the Designer Lab, draws it again. Like every
  chart of the app it says when it has drawn (`data-chart-ready`, `attachChartReady`; E12, the gallery waits for it).

  Pattern: Svelte 5 Runes, ECharts, colour roles only.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import type {ECharts} from 'echarts';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {PRICE_SERIES, PROFILE_TIMELINE_COLORS, chartNeutrals} from '$lib/theme/chartTheme';
    import {themed} from '$lib/theme/themePair';
    import {buildHistoryOption, type HistoryPoint} from './profileHistory';

    interface Props {
        points: HistoryPoint[];
        /** A point's stored value as the profile writes it (the tooltip). */
        formatValue: (stored: unknown) => string;
        /** A day as the profile writes it (the tooltip). */
        formatDay: (iso: string) => string;
        /** A point's source by name (the tooltip). */
        sourceName: (code: string) => string;
        height?: string;
        testId?: string;
    }

    let {points, formatValue, formatDay, sourceName, height = '220px', testId = 'profile-history-chart'}: Props = $props();

    let container: HTMLDivElement | undefined = $state(undefined);
    const host = createEChartHost({name: () => testId});

    $effect(() => {
        void points;
        void host.dark;
        void host.colorsRevision;
        void tick().then(() => {
            const element = container;
            host.draw(element, (chart) => draw(chart, element!));
        });
    });

    function draw(chart: ECharts, container: HTMLElement): void {
        const dark = host.dark;
        const {priceAxis: axes, timeline} = chartNeutrals(dark, container);
        const option = buildHistoryOption(points, {line: themed(PRICE_SERIES.line, dark), hand: themed(PROFILE_TIMELINE_COLORS.hand, dark), before: themed(PROFILE_TIMELINE_COLORS.before, dark), card: timeline.markRing, axisLine: axes.line, axisLabel: axes.label, gridLine: axes.gridLine, formatDay});
        const box = buildTooltipTheme(dark, container);
        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                ...option,
                tooltip: {
                    trigger: 'item',
                    confine: true,
                    backgroundColor: box.bg,
                    borderColor: box.border,
                    textStyle: {color: box.textColor},
                    formatter: (params: {dataIndex?: number}) => {
                        const point = points[params.dataIndex ?? -1];
                        if (!point || point.value === null) return '';
                        return `<div style="font-weight:600">${escapeHtml(formatValue(point.stored))}</div><div>${escapeHtml(formatDay(point.date))} · ${escapeHtml(sourceName(point.source))}</div>`;
                    },
                },
            },
            CHART_SET_OPTION_OPTS,
        );
    }
</script>

<div bind:this={container} class="w-full" style:height data-testid={testId} data-point-count={points.filter((point) => point.marked && point.value !== null).length} data-hand-count={points.filter((point) => point.marked && point.byHand).length}></div>
