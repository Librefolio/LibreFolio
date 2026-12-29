<!--
  CF-6c, over the whole life of the portfolio (TJ-F7): the return of each calendar year, the portfolio beside the
  benchmarks (mockup `mockup-L3-benchmark-barre.html`, approved by the developer on 15/12/2026). Beside L3's
  risk/return chart, or above it on a narrow section (`RiskBarsBeside`).

  Every number is the engine's (`yearly_returns`): the state (`l3YearlyBarsState.svelte.ts`) asks for them and keeps
  which bars are lit and which years the reader is looking at. The bars do not follow the period on screen: the chart
  opens on the last years that fit its width, and the earlier ones are a drag or a zoom away (two fingers on a phone).
  A year that is not whole is starred: on the axis for the portfolio, above its bar for a benchmark; the tooltip says
  from when to when.

  When a lit benchmark with a price source lacks a bar in the years on screen, a note says so and «Sync» asks the panel
  to open the sync window on it (TJ-F10). Nothing is downloaded on its own.

  The badges are the ones of «Rendimento delle posizioni» (`PositionsReturnChart.svelte`): `Button` `size="xs" pill
  outline pressed`, the series' colour as a swatch, the portfolio's name in bold.
-->
<script lang="ts">
    import {onMount, tick, untrack} from 'svelte';
    import type * as echarts from 'echarts';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {RotateCw, TriangleAlert} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {Button} from '$lib/components/ui/button';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import {CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildGridColors, buildMarqueeTooltipBlockRow, buildTooltipHeader, buildTooltipTheme, fitTooltipToWidth} from '$lib/components/charts/echartsTooltipHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {ensureAssetsLoaded} from '$lib/stores/reference/assetStore';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {growthBrokerColor} from '$lib/theme/chartPalettes';
    import {chartNeutrals, RISK_RETURN_COLORS} from '$lib/theme/chartTheme';
    import {themed} from '$lib/theme/themePair';
    import {benchmarkBarsId, openingYears, PORTFOLIO_BARS_ID, yearWindow, type BarsSyncGap, type YearBarsModel} from './benchmarkBars';
    import type {BarsBadgeState, YearlyBarsState} from './l3YearlyBarsState.svelte';

    interface Props {
        bars: YearlyBarsState;
        /** Open the sync window for the bars that are missing. */
        onsync: (gap: BarsSyncGap) => void;
    }

    let {bars, onsync}: Props = $props();

    /** Why a benchmark has no bars, in words; a reason this page does not know reads as the generic line. */
    const REASON_TEXT: Record<string, string> = {
        missing_price: 'risk.levels.l3.bars.reason.missing_price',
        no_price_source: 'risk.levels.l3.bars.reason.no_price_source',
        missing_fx: 'risk.levels.l3.bars.reason.missing_fx',
        invalid_currency: 'risk.levels.l3.bars.reason.invalid_currency',
        zero_price: 'risk.levels.l3.bars.reason.zero_price',
        insufficient_history: 'risk.levels.l3.bars.reason.insufficient_history',
    };

    /** The help of a lit badge without bars: what failed to load, or why the engine could not measure it. */
    function missingHelp(assetId: number, badge: BarsBadgeState): string {
        if (badge === 'failed') return $t('risk.states.loadFailed');
        return $t(REASON_TEXT[bars.reasonOf(assetId) ?? ''] ?? 'risk.levels.l3.bars.unavailable');
    }

    let model = $derived(bars.model);

    // ── Chart ────────────────────────────────────────────────────────────────
    let container = $state<HTMLDivElement>();
    /** The chart's width: it says how many years the chart opens on. */
    let width = $state(0);
    let shown = $derived(model ? yearWindow(model.years, bars.readerSpan, openingYears(width, model.series.length)) : null);
    let hidesYears = $derived(model !== null && shown !== null && bars.readerSpan === null && shown.last - shown.first + 1 < model.years.length);

    /** The benchmarks a sync may give the bars they lack in the years on screen. */
    let gap = $derived(model && shown ? bars.syncGap({from: model.years[shown.first], to: model.years[shown.last]}) : null);

    /** Keep the years the reader's drag or zoom left on screen. */
    function remember(chart: {getOption: () => unknown}): void {
        const years = bars.model?.years;
        const zoom = (chart.getOption() as {dataZoom?: {startValue?: unknown; endValue?: unknown; start?: unknown; end?: unknown}[]} | undefined)?.dataZoom?.[0];
        if (!years || !zoom) return;
        // A drag or a zoom leaves percentages; the window the option set is in indexes.
        const indexOf = (index: unknown, percent: unknown): number => (typeof index === 'number' ? index : Math.round((Number(percent) / 100) * (years.length - 1)));
        const from = years[indexOf(zoom.startValue, zoom.start)];
        const to = years[indexOf(zoom.endValue, zoom.end)];
        if (from !== undefined && to !== undefined) bars.moveTo({from, to});
    }

    /**
     * The chart's life (FS-C6): creation, size, theme and colours, the end, and a new chart when the element is a new
     * one. A theme switch or a Designer Lab colour edit changes `host.dark` or `host.colorsRevision`: the option is
     * rebuilt whole.
     */
    const host = createEChartHost({
        name: 'risk-l3-bars',
        setup: (chart, element) => {
            chart.on('datazoom', () => remember(chart));
            const pan = attachDataZoomTouchPan(chart, element);
            return () => pan.dispose();
        },
    });
    const dark = $derived(host.dark);
    /** Bumped on unmount too: a drawing queued by the effect never lands after the component is gone. */
    let renderGeneration = 0;

    onMount(() => {
        void ensureAssetsLoaded().catch((error: unknown) => console.error('[Risk] benchmark bars: asset list failed:', error));
        return () => {
            renderGeneration += 1;
        };
    });

    /** The colour of a series: the scatter's own for the portfolio and the chosen benchmark, the brokers' scale for the others. */
    function colorOf(id: string, isDark: boolean): string {
        void host.colorsRevision;
        if (id === PORTFOLIO_BARS_ID) return themed(RISK_RETURN_COLORS.portfolio, isDark);
        const chosenId = bars.chosenId;
        if (chosenId !== null && id === benchmarkBarsId(chosenId)) return themed(RISK_RETURN_COLORS.benchmark, isDark);
        const rank = bars.order.filter((item) => item.id !== chosenId).findIndex((item) => benchmarkBarsId(item.id) === id);
        return growthBrokerColor(Math.max(rank, 0), isDark);
    }

    function nameOf(id: string): string {
        if (id === PORTFOLIO_BARS_ID) return $t('risk.levels.l3.bars.portfolio');
        return bars.order.find((item) => benchmarkBarsId(item.id) === id)?.name ?? id;
    }

    /** The figures stand over the bars only with room for them; without, a benchmark's partial year keeps its star. */
    let figures = $derived(width >= 480 && (model?.series.length ?? 0) <= 3);

    function option(drawn: YearBarsModel, window: {first: number; last: number}, isDark: boolean): echarts.EChartsOption {
        const grid = buildGridColors(isDark, container ?? null);
        const box = buildTooltipTheme(isDark, container ?? null);
        const neutrals = chartNeutrals(isDark, container ?? null);
        const percent = (value: number) => formatPercent(value, {scale: 100, digits: 1});
        return {
            animationDuration: 250,
            grid: {left: 8, right: 8, top: 24, bottom: 8, containLabel: true},
            tooltip: {
                trigger: 'axis',
                confine: true,
                axisPointer: {type: 'shadow', shadowStyle: {color: neutrals.axisPointer.shadow}},
                backgroundColor: box.bg,
                borderColor: box.border,
                textStyle: {color: box.textColor, fontSize: 12},
                formatter: (params: unknown) => {
                    const first = (Array.isArray(params) ? params[0] : params) as {dataIndex?: number} | undefined;
                    const index = first?.dataIndex ?? -1;
                    if (index < 0) return '';
                    const rows = drawn.series
                        .filter((series) => series.values[index] !== null)
                        .map((series) => {
                            const span = series.spans[index];
                            const value = percent(series.values[index] as number);
                            const range = span && !span.complete ? `<div style="font-size:11px;color:${box.mutedColor}">${escapeHtml($t('risk.levels.l3.bars.partial', {values: {start: formatDay(span.startDate), end: formatDay(span.endDate)}}))}</div>` : '';
                            return buildMarqueeTooltipBlockRow(escapeHtml(nameOf(series.id)), escapeHtml(value), colorOf(series.id, isDark)) + range;
                        });
                    const html = buildTooltipHeader(escapeHtml(String(drawn.years[index])), box.mutedColor) + rows.join('');
                    // Beside the moving chart the bars are 310 px wide: a long name gives way there, never a figure.
                    const room = container?.clientWidth ?? 0;
                    return room > 0 ? fitTooltipToWidth(html, room - 32) : html;
                },
            },
            xAxis: {
                type: 'category',
                data: drawn.years.map((year, index) => (drawn.incomplete[index] ? `${year}*` : String(year))),
                axisTick: {show: false},
                axisLine: {lineStyle: {color: grid.gridColor}},
                axisLabel: {color: grid.textColor, fontSize: 12},
            },
            yAxis: {
                type: 'value',
                axisLabel: {color: grid.textColor, fontSize: 11, formatter: (value: number) => formatPercent(value, {scale: 100, digits: 0, trim: true})},
                splitLine: {lineStyle: {color: grid.gridColor, type: 'dashed'}},
            },
            dataZoom: [{type: 'inside', xAxisIndex: 0, startValue: window.first, endValue: window.last, ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG}],
            series: drawn.series.map((series) => ({
                id: series.id,
                type: 'bar' as const,
                name: nameOf(series.id),
                data: series.values.map((value) => value ?? '-'),
                barMaxWidth: 28,
                barGap: '12%',
                itemStyle: {color: colorOf(series.id, isDark), borderRadius: [2, 2, 0, 0]},
                label: {
                    // The portfolio's star is on the axis; a benchmark's stands on its own bar.
                    show: figures || series.assetId !== null,
                    position: 'top' as const,
                    fontSize: 10,
                    color: grid.textColor,
                    formatter: (item: {value?: unknown; dataIndex?: number}) => {
                        if (typeof item.value !== 'number') return '';
                        const star = series.assetId !== null && series.spans[item.dataIndex ?? -1]?.complete === false ? '*' : '';
                        return figures ? `${percent(item.value)}${star}` : star;
                    },
                },
                emphasis: {focus: 'series' as const},
            })),
        };
    }

    $effect(() => {
        const element = container;
        const drawn = model;
        const chartWidth = width;
        const isDark = dark;
        void uiLocale();
        void host.colorsRevision;
        if (!element || !drawn) return;
        // The reader's window is read, not watched: a redraw while it is being dragged would break the drag.
        const window = yearWindow(
            drawn.years,
            untrack(() => bars.readerSpan),
            openingYears(chartWidth, drawn.series.length),
        );
        const next = option(drawn, window, isDark);
        const generation = ++renderGeneration;
        tick().then(() => {
            if (generation !== renderGeneration) return;
            // A new element (the chart's block shown again) gets a new chart: the host lets the old one go.
            host.draw(element, (chart) => {
                chart.setOption(next, {...CHART_SET_OPTION_OPTS, notMerge: true});
                chart.resize();
            });
        });
    });
</script>

{#if bars.phase === 'waiting'}
    <div class="h-40 animate-pulse rounded-lg bg-lf-panel" data-testid="risk-l3-bars-loading" aria-hidden="true"></div>
{:else if bars.phase === 'failed' || bars.phase === 'unmeasured'}
    <section class="flex flex-col gap-1">
        <h4 class="text-sm font-semibold text-lf-secondary">{$t('risk.levels.l3.bars.title')}</h4>
        <p class="text-xs text-lf-muted" data-testid="risk-l3-bars-{bars.phase}">{$t(bars.phase === 'failed' ? 'risk.states.loadFailed' : 'risk.states.unavailable')}</p>
    </section>
{:else if model && shown}
    <!-- The `data-*` and each badge's `data-state` are the chart's contract for the tests: the canvas has no DOM. -->
    <section
        class="flex flex-col gap-2 transition-opacity {bars.refreshing ? 'opacity-60' : ''}"
        data-testid="risk-l3-bars"
        data-state={bars.refreshing ? 'refreshing' : 'ready'}
        aria-busy={bars.refreshing}
        data-years={model.years.join(',')}
        data-incomplete={model.years.filter((_, index) => model?.incomplete[index]).join(',')}
        data-series={model.series.map((series) => series.id).join(',')}
        data-figures={figures}
        data-gaps={gap?.assetIds.join(',') ?? ''}
        data-window="{model.years[shown.first]}-{model.years[shown.last]}"
    >
        <h4 class="text-sm font-semibold text-lf-secondary">{$t('risk.levels.l3.bars.title')}</h4>
        <div class="flex flex-wrap gap-1.5" role="group" aria-label={$t('risk.levels.l3.bars.legend')}>
            <Button size="xs" pill outline class="max-w-full" pressed={bars.portfolioShown} label={$t('risk.levels.l3.bars.portfolio')} onclick={() => bars.togglePortfolio()} data-testid="risk-l3-bars-legend-portfolio">
                {#snippet leading()}
                    <span class="inline-block h-2.5 w-2.5 rounded-full {bars.portfolioShown ? '' : 'opacity-40'}" style="background-color: {colorOf(PORTFOLIO_BARS_ID, dark)}"></span>
                {/snippet}
                <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-56 font-semibold">{$t('risk.levels.l3.bars.portfolio')}</span>
            </Button>
            {#each bars.order as benchmark (benchmark.id)}
                {@const badge = bars.badgeState(benchmark.id)}
                {@const on = badge !== 'off'}
                {@const missing = badge === 'unavailable' || badge === 'failed'}
                <Button size="xs" pill outline class="max-w-full" pressed={on} label={benchmark.name} help={missing ? missingHelp(benchmark.id, badge) : undefined} onclick={() => bars.toggleBenchmark(benchmark.id)} data-testid="risk-l3-bars-legend-{benchmark.id}" data-state={badge}>
                    {#snippet leading()}
                        <span class="inline-block h-2.5 w-2.5 rounded-full {on ? '' : 'opacity-40'}" style="background-color: {colorOf(benchmarkBarsId(benchmark.id), dark)}"></span>
                    {/snippet}
                    <span class="flex items-center gap-1.5">
                        <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-56">{benchmark.name}</span>
                        {#if missing}
                            <span class="inline-flex shrink-0 text-lf-warning"><TriangleAlert size={12} aria-hidden="true" /></span>
                        {/if}
                    </span>
                </Button>
            {/each}
        </div>
        <div bind:this={container} bind:clientWidth={width} class="h-64 w-full sm:h-72 @[50rem]/risk-beside:h-(--risk-beside-height)" data-testid="risk-l3-bars-chart" aria-hidden="true"></div>
        {#if hidesYears}
            <p class="text-xs leading-snug text-lf-secondary" data-testid="risk-l3-bars-hidden">{$t('risk.levels.l3.bars.hidden', {values: {count: shown.last - shown.first + 1, total: model.years.length}})}</p>
        {/if}
        <p class="text-xs leading-snug text-lf-muted" data-testid="risk-l3-bars-note">{$t('risk.levels.l3.bars.note')}</p>
        {#if gap}
            {@const missing = gap}
            <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
                <p class="min-w-0 flex-[1_1_16rem] text-xs leading-snug text-lf-secondary" data-testid="risk-l3-bars-sync-note">{$t('risk.levels.l3.bars.sync.note')}</p>
                <Button size="sm" icon={RotateCw} label={$t('risk.levels.l3.bars.sync.label')} onclick={() => onsync(missing)} data-testid="risk-l3-bars-sync">{$t('common.sync')}</Button>
            </div>
        {/if}
    </section>
{/if}
