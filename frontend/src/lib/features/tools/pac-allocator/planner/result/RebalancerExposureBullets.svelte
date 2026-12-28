<!--
  F4a of project 67, step 8: one exposure dimension of the Rebalancer as a bullet chart (the developer's decision of
  13/11, option (c)). For every category a grey bar «today» (`before_weight`), a coloured bar «after the plan»
  (`final_weight`) and a thin tick on the target (`target_weight`) across both; the cash row has the same form and is the
  last. Rows by target, largest first, then by the weight after; above 12 categories the first 12 and «Show all», never
  an «Others» row (a sum). Every number is a published weight; the lengths are drawing only. Weights are public.
  Colours (skill `design-system`, «Charts»): today in the PAC's neutral grey; after in the category's colour, ranked over
  every row, so «Show all» recolours nothing; the cash in its role; the tick in the primary text with a card halo.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import {MediaQuery} from 'svelte/reactivity';
    import type * as echarts from 'echarts';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildGridColors, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {categoryColor, countryColors} from '$lib/theme/chartCategories';
    import {shadePoles} from '$lib/theme/chartShades';
    import {chartNeutrals} from '$lib/theme/chartTheme';
    import {NO_DATA_BACKGROUND, noDataFill} from '$lib/theme/missingHatch';
    import {chartRoles} from '$lib/theme/roleColors';

    import {actualColours, idealColour, isMissingWeight} from './exposureBarColours';
    import {chartPercent, compareExact, UNCATEGORISED_CATEGORY_ID, type WeightRow} from './model';
    import {bulletTooltipHtml, bulletTooltipText, type BulletRow} from './rebalancerExposureTooltip';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    const KEY = 'tools.portfolioRebalancer.planner.result.exposure';

    interface Props {
        rows: readonly BulletRow[];
        dimension: 'asset_type' | 'sector' | 'geography';
    }

    let {rows, dimension}: Props = $props();

    /** Above this many categories, the rest is one click away (the cash row stays, the last). */
    const VISIBLE = 12;
    /** Geometry, fixed so the tick spans both bars: two bars of 8 px and their gap, the tick 2 px wider than nothing. */
    const BAR = 8;
    const TICK = {width: 2, height: 24};
    const HALO = {width: TICK.width + 2, height: TICK.height + 2};

    let showAll = $state(false);
    let container = $state<HTMLDivElement>();
    /**
     * The chart's life (FS-C6): creation, size, theme and colours, the end. A theme switch or a Designer Lab edit of a
     * category colour (C4) changes `host.dark` or `host.colorsRevision`, which the option reads: it is rebuilt whole.
     */
    const host = createEChartHost({name: () => testId(`exposure-bullets-${dimension}`, profile)});
    const dark = $derived(host.dark);
    /** Bumped on unmount too: a drawing queued by the effect never lands after the component is gone. */
    let renderGeneration = 0;
    /** On a phone the name goes above the bars, on the full width. */
    const phone = new MediaQuery('max-width: 640px');

    const text = $derived(bulletTooltipText($t));

    /** A published weight, or nothing: unavailable sorts last. */
    function descending(a: BulletRow['final'], b: BulletRow['final']): number {
        if (a.kind !== 'available' || b.kind !== 'available') return Number(a.kind !== 'available') - Number(b.kind !== 'available');
        return -(compareExact(a.value, b.value) ?? 0);
    }

    /** Every category in display order (target, then after, then today, all largest first; ties by id), then the cash. */
    const ordered = $derived.by(() => {
        const categories = rows.filter((row) => row.kind === 'category');
        categories.sort((a, b) => -(compareExact(a.target, b.target) ?? 0) || descending(a.final, b.final) || descending(a.before, b.before) || a.id.localeCompare(b.id));
        return {categories, cash: rows.filter((row) => row.kind === 'cash')};
    });
    const hidden = $derived(Math.max(0, ordered.categories.length - VISIBLE));
    const shown = $derived([...(showAll ? ordered.categories : ordered.categories.slice(0, VISIBLE)), ...ordered.cash]);
    const rowHeight = $derived(phone.current ? 52 : 36);
    const height = $derived(Math.max(96, shown.length * rowHeight + 16));

    onMount(() => () => {
        renderGeneration += 1;
    });

    $effect(() => {
        const element = container;
        const next = option();
        void height;
        if (!element) return;
        const generation = ++renderGeneration;
        tick().then(() => {
            if (generation !== renderGeneration) return;
            host.draw(element, (chart) => {
                // Whole options: a row hidden by «Show all» must not linger.
                chart.setOption(next, {...CHART_SET_OPTION_OPTS, notMerge: true});
                chart.resize();
            });
        });
    });

    /** The colour after the plan of every category, by its id: ranked over every category, never over the shown ones. */
    function categoryColours(poles: ReturnType<typeof shadePoles>): Map<string, string> {
        const categories = ordered.categories;
        if (dimension === 'geography') {
            const keys = categories.map((row) => (row.key === UNCATEGORISED_CATEGORY_ID ? 'Unknown' : row.key));
            const colours = countryColors(keys, dark, poles, container ?? null);
            return new Map(categories.map((row, index) => [row.id, colours.get(keys[index]) as string]));
        }
        const weights = categories.map((row): WeightRow => ({id: row.key, label: row.label, target: row.target, final: row.final}));
        const colours = actualColours(weights, dimension, dark, poles);
        return new Map(categories.map((row, index) => [row.id, colours[index]]));
    }

    function option(): echarts.EChartsOption {
        void host.colorsRevision;
        const grid = buildGridColors(dark, container ?? null);
        const theme = buildTooltipTheme(dark, container ?? null);
        const neutrals = chartNeutrals(dark, container ?? null);
        const roles = chartRoles(dark, container ?? null);
        const card = roles.color('--lf-surface-card');
        const marks = {now: idealColour(dark), target: roles.color('--lf-text-primary'), halo: card};
        const byId = categoryColours(shadePoles(dark, card));
        const cash = categoryColor('sector', 'Liquidity', dark, container ?? null);
        const rowsShown = [...shown];
        const after = rowsShown.map((row) => (row.kind === 'cash' ? cash : (byId.get(row.id) ?? categoryColor('sector', 'Unknown', dark, container ?? null))));
        const missing = rowsShown.map((row) => row.kind !== 'cash' && isMissingWeight(row.key));
        const tooltipText = text;
        const ticks = rowsShown.map((row, index) => [chartPercent(row.target), index]);
        const onPhone = phone.current;
        return {
            grid: onPhone ? {left: 4, right: 12, top: 18, bottom: 4, containLabel: false} : {left: 8, right: 24, top: 8, bottom: 4, containLabel: true},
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
                    const row = rowsShown[index];
                    return row ? bulletTooltipHtml(row, tooltipText, theme, {now: marks.now, after: missing[index] ? NO_DATA_BACKGROUND : after[index], target: marks.target}) : '';
                },
            },
            xAxis: {type: 'value', min: 0, show: false},
            yAxis: {
                type: 'category',
                inverse: true,
                data: rowsShown.map((row) => row.label),
                axisTick: {show: false},
                axisLine: {lineStyle: {color: grid.gridColor}},
                axisLabel: onPhone ? {inside: true, color: grid.textColor, fontSize: 11, align: 'left', verticalAlign: 'bottom', margin: 0, padding: [0, 0, BAR + 6, 0]} : {color: grid.textColor, fontSize: 11, width: 160, overflow: 'truncate'},
            },
            series: [
                {id: 'now', name: tooltipText.now, type: 'bar', barWidth: BAR, barGap: '25%', itemStyle: {color: marks.now, borderRadius: [0, 2, 2, 0]}, data: rowsShown.map((row) => chartPercent(row.before))},
                {id: 'after', name: tooltipText.after, type: 'bar', barWidth: BAR, itemStyle: {borderRadius: [0, 2, 2, 0]}, data: rowsShown.map((row, index) => ({value: chartPercent(row.final), itemStyle: {color: missing[index] ? noDataFill(dark, container ?? null) : after[index]}}))},
                // The tick on the target: a halo in the card's colour under it, one pixel each side, so it reads on the grey,
                // on every category colour and on the empty track, in both themes.
                {id: 'target-halo', name: tooltipText.target, type: 'scatter', symbol: 'rect', symbolSize: [HALO.width, HALO.height], itemStyle: {color: marks.halo}, z: 3, silent: true, data: ticks},
                {id: 'target', name: tooltipText.target, type: 'scatter', symbol: 'rect', symbolSize: [TICK.width, TICK.height], itemStyle: {color: marks.target}, z: 4, data: ticks},
            ],
        };
    }
</script>

<div bind:this={container} class="w-full" style:height="{height}px" data-testid={testId('exposures-bullets', profile)} data-dimension={dimension} aria-hidden="true"></div>
{#if hidden > 0}
    <Button
        variant="link"
        label={showAll ? $t(`${KEY}.showFewer`, {default: 'Show fewer'}) : $t(`${KEY}.showAll`, {default: 'Show all ({count})', values: {count: ordered.categories.length}})}
        expanded={showAll}
        class="mt-1"
        data-testid={testId('exposures-show-all', profile)}
        onclick={() => (showAll = !showAll)}
    />
{/if}
