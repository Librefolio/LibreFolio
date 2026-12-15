<!--
  CF-6c: the return of each calendar year, the portfolio beside the benchmarks (mockup `mockup-L3-benchmark-barre.html`,
  approved by the developer on 15/12/2026). Under L3's table, before the scatter.

  Every number is the engine's (`benchmarkBars.ts`): the portfolio's bars and the chosen benchmark's come from the
  comparison L3 already holds, the pairs of the «Difference»; every other benchmark marked «benchmark» comes from a
  request of its own (`benchmarkBarsRequests.svelte.ts`), asked when its badge is lit. The first three are lit when the
  chart opens. A year that is not whole — entered late, or the year in course — is starred, and its tooltip says from
  when to when.

  The badges are the ones of «Rendimento delle posizioni» (`PositionsReturnChart.svelte`): `Button` `size="xs" pill
  outline pressed`, the series' colour as a swatch, the portfolio's name in bold.
-->
<script lang="ts">
    import {onMount, tick, untrack} from 'svelte';
    import * as echarts from 'echarts';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {TriangleAlert} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {Button} from '$lib/components/ui/button';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildGridColors, buildMarqueeTooltipBlockRow, buildTooltipHeader, buildTooltipTheme, scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {assetSelectOrder} from '$lib/components/ui/select/assetPicker';
    import {assetStoreVersion, ensureAssetsLoaded, getAllAssets, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {growthBrokerColor} from '$lib/theme/chartPalettes';
    import {RISK_RETURN_COLORS} from '$lib/theme/chartTheme';
    import {themed} from '$lib/theme/themePair';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import type {RiskPanelController} from '$lib/features/risk/riskPanelController.svelte';
    import {benchmarkBarsId, benchmarkOrder, buildYearBars, initialLit, PORTFOLIO_BARS_ID, type YearBarsModel} from './benchmarkBars';
    import {createBenchmarkBarsRequests} from './benchmarkBarsRequests.svelte';
    import {comparedAssetId, okOutput} from './levelHelpers';

    interface Props {
        controller: RiskPanelController;
    }

    let {controller}: Props = $props();

    const requests = createBenchmarkBarsRequests((assetId) => controller.runSingle('comparison', 'current_composition', {comparison_asset_id: assetId}));

    let chosen = $derived(controller.comparisonResult);
    let chosenId = $derived(comparedAssetId(chosen));
    let flagged = $derived.by(() => {
        void $assetStoreVersion;
        return assetSelectOrder(getAllAssets().filter((asset) => asset.is_benchmark === true)).map((asset) => ({id: asset.id, name: asset.display_name}));
    });
    let order = $derived(benchmarkOrder(chosenId, flagged, chosenId === null ? null : (getAssetInfo(chosenId)?.display_name ?? null)));

    /** The lit benchmarks, in the order of their badges; null until the chart first has a benchmark to light. */
    let lit = $state<number[] | null>(null);
    let portfolioShown = $state(true);
    let litIds = $derived(lit === null ? [] : order.map((item) => item.id).filter((id) => lit?.includes(id)));

    let model = $derived<YearBarsModel | null>(buildYearBars(chosen, requests.answers, {portfolio: portfolioShown, benchmarkIds: litIds}));

    // The first three are lit once the chosen comparison is in; a newly chosen benchmark is lit too — once, when the
    // choice changes, so the reader can still turn it off.
    let litFor: number | null = null;
    $effect(() => {
        if (chosenId === null || order.length === 0 || chosenId === litFor) return;
        const current = untrack(() => lit);
        lit = current === null ? initialLit(order) : current.includes(chosenId) ? current : [chosenId, ...current];
        litFor = chosenId;
    });

    // The other benchmarks' answers live as long as the chosen one's. The controller forgets that one whenever the
    // question changes — a new period or scope, a sync, new positions (`discardOnDemand`) — and keeps it when only the
    // risk-free rate moved, which no bar reads: the others follow it, and are asked again once it is back.
    $effect(() => {
        if (chosen === null) requests.clear();
    });

    // Ask each lit benchmark not yet asked, all at once. The chosen one is never asked: its comparison is L3's.
    $effect(() => {
        if (controller.catalogState !== 'ready' || okOutput(chosen) === null) return;
        for (const assetId of litIds) {
            if (assetId !== chosenId && !requests.asked(assetId)) void requests.ask(assetId);
        }
    });

    function toggleBenchmark(assetId: number): void {
        const current = lit ?? [];
        if (current.includes(assetId)) {
            lit = current.filter((id) => id !== assetId);
            if (assetId !== chosenId) requests.drop(assetId);
        } else lit = [...current, assetId];
    }

    /** Why a lit benchmark has no bars: still asked, or the engine could not measure it over the period. */
    function stateOf(assetId: number): 'ready' | 'loading' | 'unavailable' | 'off' {
        if (!litIds.includes(assetId)) return 'off';
        if (assetId === chosenId) return 'ready';
        if (requests.loading(assetId)) return 'loading';
        const answer = requests.result(assetId);
        if (answer === undefined) return 'loading';
        return okOutput(answer) === null ? 'unavailable' : 'ready';
    }

    // ── Chart ────────────────────────────────────────────────────────────────
    let dark = $state(false);
    let colorsVersion = $state(0);
    let container = $state<HTMLDivElement>();
    let chart: echarts.ECharts | null = null;
    const resizeWatcher = createResizeWatcher(() => chart?.resize());
    let renderGeneration = 0;

    onMount(() => {
        void ensureAssetsLoaded().catch((error: unknown) => console.error('[Risk] benchmark bars: asset list failed:', error));
        const readTheme = () => {
            dark = isDarkTheme();
        };
        readTheme();
        const observer = onThemeClassChange(readTheme);
        const colours = onChartColorsChange(() => {
            colorsVersion += 1;
        });
        return () => {
            renderGeneration += 1;
            observer.disconnect();
            colours.disconnect();
            resizeWatcher.disconnect();
            chart?.dispose();
            chart = null;
        };
    });

    /** The colour of a series: the scatter's own for the portfolio and the chosen benchmark, the brokers' scale for the others. */
    function colorOf(id: string, isDark: boolean): string {
        void colorsVersion;
        if (id === PORTFOLIO_BARS_ID) return themed(RISK_RETURN_COLORS.portfolio, isDark);
        if (chosenId !== null && id === benchmarkBarsId(chosenId)) return themed(RISK_RETURN_COLORS.benchmark, isDark);
        const rank = order.filter((item) => item.id !== chosenId).findIndex((item) => benchmarkBarsId(item.id) === id);
        return growthBrokerColor(Math.max(rank, 0), isDark);
    }

    function nameOf(id: string): string {
        if (id === PORTFOLIO_BARS_ID) return $t('risk.levels.l3.bars.portfolio');
        return order.find((item) => benchmarkBarsId(item.id) === id)?.name ?? id;
    }

    function yearLabel(bars: YearBarsModel, index: number): string {
        return bars.incomplete[index] ? `${bars.years[index]}*` : String(bars.years[index]);
    }

    function option(bars: YearBarsModel, isDark: boolean): echarts.EChartsOption {
        const grid = buildGridColors(isDark, container ?? null);
        const box = buildTooltipTheme(isDark, container ?? null);
        const narrow = (container?.clientWidth ?? 0) < 480;
        const percent = (value: number) => formatPercent(value, {scale: 100, digits: 1});
        return {
            animationDuration: 250,
            grid: {left: 8, right: 8, top: 24, bottom: 8, containLabel: true},
            tooltip: {
                trigger: 'axis',
                confine: true,
                axisPointer: {type: 'shadow'},
                backgroundColor: box.bg,
                borderColor: box.border,
                textStyle: {color: box.textColor, fontSize: 12},
                formatter: (params: unknown) => {
                    const first = (Array.isArray(params) ? params[0] : params) as {dataIndex?: number} | undefined;
                    const index = first?.dataIndex ?? -1;
                    if (index < 0) return '';
                    const rows = bars.series
                        .filter((series) => series.values[index] !== null)
                        .map((series) => {
                            const span = series.spans[index];
                            const value = percent(series.values[index] as number);
                            const range = span && !span.complete ? `<div style="font-size:11px;color:${box.mutedColor}">${escapeHtml($t('risk.levels.l3.bars.partial', {values: {start: formatDay(span.startDate), end: formatDay(span.endDate)}}))}</div>` : '';
                            return buildMarqueeTooltipBlockRow(escapeHtml(nameOf(series.id)), escapeHtml(value), colorOf(series.id, isDark)) + range;
                        });
                    return buildTooltipHeader(escapeHtml(String(bars.years[index])), box.mutedColor) + rows.join('');
                },
            },
            xAxis: {
                type: 'category',
                data: bars.years.map((_, index) => yearLabel(bars, index)),
                axisTick: {show: false},
                axisLine: {lineStyle: {color: grid.gridColor}},
                axisLabel: {color: grid.textColor, fontSize: 12},
            },
            yAxis: {
                type: 'value',
                axisLabel: {color: grid.textColor, fontSize: 11, formatter: (value: number) => formatPercent(value, {scale: 100, digits: 0, trim: true})},
                splitLine: {lineStyle: {color: grid.gridColor, type: 'dashed'}},
            },
            dataZoom: [{type: 'inside', xAxisIndex: 0, ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG}],
            series: bars.series.map((series) => ({
                id: series.id,
                type: 'bar' as const,
                name: nameOf(series.id),
                data: series.values.map((value) => value ?? '-'),
                barMaxWidth: 28,
                barGap: '12%',
                itemStyle: {color: colorOf(series.id, isDark), borderRadius: [2, 2, 0, 0]},
                label: {
                    show: !narrow && bars.series.length <= 3,
                    position: 'top' as const,
                    fontSize: 10,
                    color: grid.textColor,
                    formatter: (item: {value?: unknown; dataIndex?: number}) => (typeof item.value === 'number' ? `${percent(item.value)}${series.spans[item.dataIndex ?? -1]?.complete === false ? '*' : ''}` : ''),
                },
                emphasis: {focus: 'series' as const},
            })),
        };
    }

    $effect(() => {
        const element = container;
        const bars = model;
        const isDark = dark;
        void uiLocale();
        void colorsVersion;
        if (!element || !bars) return;
        const next = option(bars, isDark);
        const generation = ++renderGeneration;
        tick().then(() => {
            if (generation !== renderGeneration) return;
            const fresh = chart === null || chart.getDom() !== element;
            if (fresh) {
                chart?.dispose();
                chart = echarts.init(element, CHART_INIT_THEME, chartInitOptions(element));
                attachChartReady(chart, element, 'risk-l3-bars');
            }
            chart?.setOption(next, {...CHART_SET_OPTION_OPTS, notMerge: true});
            chart?.resize();
            if (fresh && chart) scheduleFirstRenderStabilityFix(chart, element);
            resizeWatcher.observe(element);
        });
    });
</script>

{#if model}
    <!-- `data-years` and each badge's `data-state` are the chart's contract for the tests: the canvas has no DOM. -->
    <section class="mt-4 flex flex-col gap-2" data-testid="risk-l3-bars" data-years={model.years.join(',')} data-incomplete={model.years.filter((_, index) => model?.incomplete[index]).join(',')} data-series={model.series.map((series) => series.id).join(',')}>
        <h4 class="text-sm font-semibold text-lf-secondary">{$t('risk.levels.l3.bars.title')}</h4>
        <div class="flex flex-wrap gap-1.5" role="group" aria-label={$t('risk.levels.l3.bars.legend')}>
            <Button size="xs" pill outline class="max-w-full" pressed={portfolioShown} label={$t('risk.levels.l3.bars.portfolio')} onclick={() => (portfolioShown = !portfolioShown)} data-testid="risk-l3-bars-legend-portfolio">
                {#snippet leading()}
                    <span class="inline-block h-2.5 w-2.5 rounded-full {portfolioShown ? '' : 'opacity-40'}" style="background-color: {colorOf(PORTFOLIO_BARS_ID, dark)}"></span>
                {/snippet}
                <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-56 font-semibold">{$t('risk.levels.l3.bars.portfolio')}</span>
            </Button>
            {#each order as benchmark (benchmark.id)}
                {@const barsState = stateOf(benchmark.id)}
                {@const on = barsState !== 'off'}
                <Button
                    size="xs"
                    pill
                    outline
                    class="max-w-full"
                    pressed={on}
                    label={benchmark.name}
                    help={barsState === 'unavailable' ? $t('risk.levels.l3.bars.unavailable') : undefined}
                    onclick={() => toggleBenchmark(benchmark.id)}
                    data-testid="risk-l3-bars-legend-{benchmark.id}"
                    data-state={barsState}
                >
                    {#snippet leading()}
                        <span class="inline-block h-2.5 w-2.5 rounded-full {on ? '' : 'opacity-40'}" style="background-color: {colorOf(benchmarkBarsId(benchmark.id), dark)}"></span>
                    {/snippet}
                    <span class="flex items-center gap-1.5">
                        <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-56">{benchmark.name}</span>
                        {#if barsState === 'unavailable'}
                            <span class="inline-flex shrink-0 text-lf-warning"><TriangleAlert size={12} aria-hidden="true" /></span>
                        {/if}
                    </span>
                </Button>
            {/each}
        </div>
        <div bind:this={container} class="h-64 w-full sm:h-72" data-testid="risk-l3-bars-chart" aria-hidden="true"></div>
        <p class="text-xs leading-snug text-lf-muted" data-testid="risk-l3-bars-note">{$t('risk.levels.l3.bars.note')}</p>
    </section>
{/if}
