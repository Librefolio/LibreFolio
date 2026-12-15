<!--
  PerformanceChart — Diverging stacked horizontal bar chart for dashboard Performance view.

  Semantics:
  - One row per asset position.
  - Optional "Other period effects" section below asset rows.
  - Positive components stack to the right of zero.
  - Negative components stack to the left of zero.
  - Net period P&L shown as final label on each row.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {assetMenuItems, runAssetAction} from './assetActions';
    import {t} from '$lib/i18n';
    import ContextMenu from '$lib/components/ui/ContextMenu.svelte';
    import {setupTooltipAutoHide, scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {shouldMaskAmount} from '$lib/utils/privacy/maskable';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {buildPerformanceLabels, palette} from './performanceChartLabels';
    import {buildPerformanceOption, type PerformanceOptionView} from './performanceChartOption';
    import {buildChartRows, buildDisplayRows, computeAxisBound, type AssetPeriodContribution, type ChartRow, type DisplaySlot, type OtherPeriodEffect} from './performanceChartRows';
    import {ROW_HIGHLIGHT_SERIES_ID} from './performanceChartSeries';

    interface Props {
        positions: ReadonlyArray<AssetPeriodContribution>;
        otherEffects: ReadonlyArray<OtherPeriodEffect>;
        displayCurrency?: string;
        onAnalyze?: (assetId: number) => void;
    }

    let {positions = [], otherEffects = [], displayCurrency = 'EUR', onAnalyze}: Props = $props();

    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let scrollWrapper: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | undefined = undefined;
    const resizeWatcher = createResizeWatcher(() => chartInstance?.resize());
    let darkModeObserver: MutationObserver | null = null;
    let tooltipCleanup: (() => void) | null = null;
    let isDark = $state(false);
    let needsInitialLayoutStabilityPass = false;
    let contextMenu = $state<{x: number; y: number; assetId: number; anchorEl: HTMLElement | null} | null>(null);

    // Narrow layout: label+bar side-by-side leaves almost no room for the bar itself
    // (fixed-width category label + right-side net label eat most of a narrow
    // container). Below this container width we split each logical row into two
    // category axis slots — one showing only the label+status+net P&L, the next
    // only the bar — via `displayRows` below, instead of cramming both onto one
    // thin row. Measured off the CHART CONTAINER's own rendered width (not a
    // viewport media query) since that's what actually determines whether there's
    // room — the container can be narrower than the viewport (dashboard padding/
    // sidebar) or the same, but it's always the real constraint either way.
    const NARROW_CONTAINER_THRESHOLD = 480;
    let isMobile = $state(false);
    let narrowResizeObserver: ResizeObserver | null = null;
    $effect(() => {
        if (!chartContainer) return;
        const el = chartContainer;
        isMobile = el.clientWidth > 0 && el.clientWidth < NARROW_CONTAINER_THRESHOLD;
        narrowResizeObserver?.disconnect();
        narrowResizeObserver = new ResizeObserver((entries) => {
            const width = entries[0]?.contentRect.width ?? el.clientWidth;
            isMobile = width > 0 && width < NARROW_CONTAINER_THRESHOLD;
        });
        narrowResizeObserver.observe(el);
        return () => narrowResizeObserver?.disconnect();
    });

    /** Mobile only: which logical row (matched by `ChartRow.key`, shared across its
     *  label slot AND bar slot) is currently hovered/tapped. Plain variable, not
     *  `$state` — updated imperatively via ECharts events and pushed through a
     *  targeted partial `setOption` (not the reactive rebuild `$effect`), since this
     *  needs to update on every mousemove without the cost of a full chart rebuild.
     *  See ROW_HIGHLIGHT_SERIES_ID / renderChart() for the event wiring. */
    let hoveredRowKey: string | null = null;

    let labels = $derived.by(() => buildPerformanceLabels($t));

    let componentDefs = $derived.by(() => [
        {key: 'unrealized' as const, label: labels.unrealized},
        {key: 'realized' as const, label: labels.realized},
        {key: 'income' as const, label: labels.income},
        {key: 'costs' as const, label: labels.costs},
    ]);

    let chartRows = $derived.by<ChartRow[]>(() => buildChartRows(positions, otherEffects, labels.otherPeriodEffects));

    let displayRows = $derived.by<DisplaySlot[]>(() => buildDisplayRows(chartRows, isMobile));

    let chartHeight = $derived(isMobile ? Math.max(260, chartRows.length * 54 + 32) : Math.max(260, chartRows.length * 40 + 32));
    let enableScroll = $derived(chartRows.length > 14);

    let axisBound = $derived.by(() => computeAxisBound(chartRows));

    let legendItems = $derived.by(() => {
        const colors = palette(isDark);
        return componentDefs.map((component) => ({
            ...component,
            color: colors[component.key],
        }));
    });

    function syncTheme() {
        isDark = isDarkTheme();
    }

    $effect(() => {
        if (!scrollWrapper) return;
        const wrapper = scrollWrapper;
        const hideTooltipOnScroll = () => chartInstance?.dispatchAction({type: 'hideTip'});
        wrapper.addEventListener('scroll', hideTooltipOnScroll, {passive: true});
        return () => wrapper.removeEventListener('scroll', hideTooltipOnScroll);
    });

    function visibleBottomInChartCoords(): number | null {
        if (!scrollWrapper || !chartContainer || !enableScroll) return null;
        const wrapperRect = scrollWrapper.getBoundingClientRect();
        const chartRect = chartContainer.getBoundingClientRect();
        const bottom = wrapperRect.bottom - chartRect.top;
        return Number.isFinite(bottom) ? bottom : null;
    }

    /** What the option builders read from this chart: values as they stand, and getters for what changes while it is painted. */
    function optionView(): PerformanceOptionView {
        return {
            t: $t,
            labels,
            currency: displayCurrency,
            isDark,
            scope: chartContainer,
            displayRows,
            isMobile: () => isMobile,
            hoveredRowKey: () => hoveredRowKey,
            axisBound,
            visibleBottom: visibleBottomInChartCoords,
        };
    }

    function rowFromChartEvent(params: any): ChartRow | null {
        const dataIndex = params?.dataIndex;
        if (typeof dataIndex !== 'number') return null;
        return displayRows[dataIndex]?.row ?? null;
    }

    function handleChartContextMenu(params: any) {
        const row = rowFromChartEvent(params);
        if (row?.kind === 'asset') {
            const nativeEvent = params?.event?.event as MouseEvent | PointerEvent | undefined;
            nativeEvent?.preventDefault();
            if (nativeEvent?.clientX == null || nativeEvent?.clientY == null) return;
            const anchorEl = nativeEvent.currentTarget instanceof HTMLElement ? nativeEvent.currentTarget : nativeEvent.target instanceof HTMLElement ? nativeEvent.target : (chartContainer ?? null);
            contextMenu = {x: nativeEvent.clientX, y: nativeEvent.clientY, assetId: row.assetId, anchorEl};
        }
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function renderChart() {
        if (!chartContainer || chartRows.length === 0) return;

        syncTheme();

        if (chartInstance && chartInstance.getDom() !== chartContainer) {
            tooltipCleanup?.();
            resizeWatcher.disconnect();
            delete (chartInstance.getDom() as unknown as Record<string, unknown>).__lfChart;
            chartInstance.dispose();
            chartInstance = undefined;
        }

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'performance');
            // ECharts draws to a canvas, so an axis label or a bar has no DOM a test could
            // read. Exposing the instance is the only way to assert what reached the option
            // — same hook, same name, as PriceChartFull.svelte.
            (chartContainer as unknown as Record<string, unknown>).__lfChart = chartInstance;
            needsInitialLayoutStabilityPass = true;
            setupResizeObserver();
            tooltipCleanup?.();
            tooltipCleanup = setupTooltipAutoHide(chartContainer, () => chartInstance);
            setupRowHighlightEvents(chartInstance);
            chartInstance.on('contextmenu', handleChartContextMenu);
        }

        chartInstance.setOption(buildPerformanceOption(optionView()), true);
        if (needsInitialLayoutStabilityPass) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }
    }

    /** Mobile row-highlight hover wiring (see rowHighlightSeries in buildSeries()).
     *  Uses 'updateAxisPointer' (fires for the hovered category even over "empty"
     *  rows with no bar to hit-test against, e.g. the label slot) + 'globalout' to
     *  clear on mouse leave. Pushes a targeted partial setOption — NOT a full
     *  rebuild — to stay cheap on every mousemove. Listeners are attached once (chart
     *  instance persists across data/option rebuilds), so they never accumulate. */
    function setupRowHighlightEvents(instance: echarts.ECharts) {
        instance.on('updateAxisPointer', (event: any) => {
            if (!isMobile) return;
            const axisInfo = event?.axesInfo?.find((info: any) => info.axisDim === 'y');
            const value = axisInfo?.value;
            const entry = value != null ? displayRows[Number(value)] : undefined;
            const nextKey = entry ? entry.row.key : null;
            if (nextKey === hoveredRowKey) return;
            hoveredRowKey = nextKey;
            const indices: number[] = [];
            if (nextKey) displayRows.forEach((e, idx) => e.row.key === nextKey && indices.push(idx));
            instance.setOption({series: [{id: ROW_HIGHLIGHT_SERIES_ID, data: indices.length ? [[indices[0], 0]] : []}]});
        });
        instance.on('globalout', () => {
            if (!hoveredRowKey) return;
            hoveredRowKey = null;
            instance.setOption({series: [{id: ROW_HIGHLIGHT_SERIES_ID, data: []}]});
        });
    }

    onMount(() => {
        syncTheme();
        darkModeObserver = onThemeClassChange(() => {
            syncTheme();
            renderChart();
        });
        const chartColors = onChartColorsChange(() => renderChart());

        return () => {
            tooltipCleanup?.();
            darkModeObserver?.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            if (chartInstance) delete (chartInstance.getDom() as unknown as Record<string, unknown>).__lfChart;
            chartInstance?.dispose();
        };
    });

    $effect(() => {
        void positions;
        void otherEffects;
        void displayCurrency;
        void chartRows;
        void displayRows;
        void isMobile;
        void axisBound;
        void labels;
        void uiLocale();
        // Read here, not in renderChart: the render runs inside `tick().then`, where a read
        // registers no dependency, so the privacy toggle would not redraw the labels.
        void shouldMaskAmount();

        if (!chartContainer) return;

        tick().then(() => {
            renderChart();
        });
    });
</script>

<div class="space-y-3 text-lf-primary" data-testid="performance-chart">
    {#if chartRows.length === 0}
        <p class="py-6 text-center text-sm text-lf-muted">
            {labels.noPeriodPnl}
        </p>
    {:else}
        <div class="flex flex-wrap gap-x-4 gap-y-2 text-[11px] text-lf-muted">
            {#each legendItems as item (item.key)}
                <div class="flex items-center gap-1.5">
                    <span class="h-2.5 w-2.5 rounded-sm" style="background-color:{item.color}"></span>
                    <span>{item.label}</span>
                </div>
            {/each}
        </div>

        <div class:overflow-y-auto={enableScroll} style:max-height={enableScroll ? '70dvh' : undefined} bind:this={scrollWrapper}>
            <div bind:this={chartContainer} style="width:100%;height:{chartHeight}px"></div>
        </div>
    {/if}

    {#if contextMenu}
        <ContextMenu
            x={contextMenu.x}
            y={contextMenu.y}
            anchorEl={contextMenu.anchorEl}
            items={assetMenuItems($t)}
            onAction={(id) => {
                if (!contextMenu) return;
                runAssetAction(id, contextMenu.assetId, onAnalyze);
                contextMenu = null;
            }}
            onClose={() => (contextMenu = null)}
        />
    {/if}
</div>
