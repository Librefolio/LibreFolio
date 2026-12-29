<!--
  R9.8: one exposure dimension (Asset type, sector) as horizontal bars: for each category the target
  and the weight after the plan, side by side. The numbers on the bars and in the box are the
  backend's exact weights, formatted; the lengths are drawing only. Weights are public: nothing to mask.
  TD-1: the weight after the plan in its category's colour, as on the dashboard (`./exposureBarColours`);
  the target in the designer's neutral grey (`PAC_EXPOSURE_COLORS.ideal`, round 3, §1.7).
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import type * as echarts from 'echarts';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import {legendColours} from '$lib/components/charts/legendColours';
    import {t} from '$lib/i18n';
    import {CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildGridColors, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {formatExactPercent} from '../format';
    import {exposureTooltipHtml, exposureTooltipText} from './exposureTooltip';
    import {chartPercent, type WeightRow} from './model';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {shadePoles} from '$lib/theme/chartShades';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {NO_DATA_BACKGROUND, noDataFill} from '$lib/theme/missingHatch';
    import {chartRoles} from '$lib/theme/roleColors';
    import {actualColours, idealColour, isMissingWeight} from './exposureBarColours';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        rows: readonly WeightRow[];
        /** The dimension, for the chart's name and test hook. */
        dimension: string;
    }

    let {rows, dimension}: Props = $props();

    let container = $state<HTMLDivElement>();
    /**
     * The chart's life (FS-C6): creation, size, theme and colours, the end. A theme switch or a Designer Lab edit of a
     * category colour (C4) changes `host.dark` or `host.colorsRevision`, which the option reads: it is rebuilt whole.
     */
    const host = createEChartHost({name: () => testId(`exposure-bars-${dimension}`, profile)});
    const dark = $derived(host.dark);
    /** Bumped on unmount too: a drawing queued by the effect never lands after the component is gone. */
    let renderGeneration = 0;

    const text = $derived(exposureTooltipText($t));
    /** Two bars and their gap per category, plus the legend. */
    const height = $derived(Math.max(120, rows.length * 44 + 40));

    onMount(() => () => {
        renderGeneration += 1;
    });

    $effect(() => {
        const element = container;
        const next = option();
        void height;
        // The figures on the bars are written in the interface locale: a language switch redraws them (M-18).
        void uiLocale();
        if (!element) return;
        const generation = ++renderGeneration;
        tick().then(() => {
            if (generation !== renderGeneration) return;
            host.draw(element, (chart) => {
                chart.setOption(next, CHART_SET_OPTION_OPTS);
                chart.resize();
            });
        });
    });

    function finalText(row: WeightRow): string {
        return row.final.kind === 'available' ? formatExactPercent(row.final.value) : '—';
    }

    function option(): echarts.EChartsOption {
        void host.colorsRevision;
        // The roles of the chart's own element: a forced theme subtree, or the Lab's preview, has its own.
        const grid = buildGridColors(dark, container ?? null);
        const theme = buildTooltipTheme(dark, container ?? null);
        const neutrals = chartNeutrals(dark, container ?? null);
        const roles = chartRoles(dark, container ?? null);
        const ideal = idealColour(dark);
        const card = roles.color('--lf-surface-card');
        const shown = [...rows];
        const actual = actualColours(shown, dimension, dark, shadePoles(dark, card));
        const missing = shown.map((row) => isMissingWeight(row.id));
        const tooltipText = text;
        const label = (format: (row: WeightRow) => string) => ({
            show: true,
            position: 'right' as const,
            color: grid.textColor,
            fontSize: 10,
            formatter: (params: unknown) => {
                const row = shown[(params as {dataIndex?: number}).dataIndex ?? -1];
                return row ? format(row) : '';
            },
        });
        return {
            grid: {left: 8, right: 64, top: 28, bottom: 4, containLabel: true},
            legend: {
                top: 0,
                left: 0,
                itemWidth: 10,
                itemHeight: 10,
                ...legendColours(neutrals, 11),
                // The actual weight has a colour per row: its swatch is an outline in the text colour, on the card.
                data: [
                    {name: tooltipText.target, itemStyle: {color: ideal}},
                    {name: tooltipText.final, itemStyle: {color: card, borderColor: grid.textColor, borderWidth: 1}},
                ],
            },
            tooltip: {
                trigger: 'axis',
                axisPointer: {type: 'shadow', shadowStyle: {color: neutrals.axisPointer.shadow}},
                confine: true,
                backgroundColor: theme.bg,
                borderColor: theme.border,
                textStyle: {color: theme.textColor, fontSize: 12},
                formatter: (params: unknown) => {
                    const first = Array.isArray(params) ? params[0] : params;
                    const index = (first as {dataIndex?: number} | undefined)?.dataIndex ?? -1;
                    const row = shown[index];
                    return row ? exposureTooltipHtml(row, tooltipText, theme, {target: ideal, final: missing[index] ? NO_DATA_BACKGROUND : actual[index]}) : '';
                },
            },
            xAxis: {type: 'value', min: 0, show: false},
            yAxis: {
                type: 'category',
                inverse: true,
                data: shown.map((row) => row.label),
                axisTick: {show: false},
                axisLine: {lineStyle: {color: grid.gridColor}},
                axisLabel: {color: grid.textColor, fontSize: 11, width: 160, overflow: 'truncate'},
            },
            series: [
                {
                    name: tooltipText.target,
                    type: 'bar',
                    barMaxWidth: 14,
                    barGap: '25%',
                    itemStyle: {color: ideal, borderRadius: [0, 3, 3, 0]},
                    label: label((row) => formatExactPercent(row.target)),
                    data: shown.map((row) => chartPercent(row.target) ?? '-'),
                },
                {
                    name: tooltipText.final,
                    type: 'bar',
                    barMaxWidth: 14,
                    itemStyle: {borderRadius: [0, 3, 3, 0]},
                    label: label(finalText),
                    data: shown.map((row, index) => ({value: chartPercent(row.final) ?? '-', itemStyle: {color: missing[index] ? noDataFill(dark, container ?? null) : actual[index]}})),
                },
            ],
        };
    }
</script>

<div bind:this={container} class="w-full" style:height="{height}px" data-testid={testId('exposures-bars', profile)} data-dimension={dimension} aria-hidden="true"></div>
