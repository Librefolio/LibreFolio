<!--
  CouponMonthBars — the bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37): one bar a month, full for
  what was collected, hollow with a border for what is expected, dashed for a month with a coupon still to be fixed.

  - The caller owns the choice: `selected` (a month key) comes in, a click goes out through `onpick` (the month, or `null` on
    a second click or a click on nothing). The whole column of a month is its target.
  - It opens on `open` (two month keys) and zooms like the other charts (wheel, drag, two fingers).
  - Amounts are personal: the axis and the tooltip are masked while privacy is on, and redrawn when it changes.
  - It publishes its state on the root, for the tests: `data-selected` (the month key), `data-zoom` (`first/last` month on
    screen), `data-chart-ready`.

  Pattern: Svelte 5 Runes, ECharts, colours from `lib/theme/` only.
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {_ as t} from '$lib/i18n';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {buildDataZoom} from '$lib/components/charts/chartCoreHelpers';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildTooltipTheme, scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {attachDataZoomTouchPan, type DataZoomTouchPanHandle} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {chartNeutrals, COUPON_CALENDAR_COLORS} from '$lib/theme/chartTheme';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {themed} from '$lib/theme/themePair';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {maskable} from '$lib/utils/privacy/maskable';
    import {nextMonthPick, type MonthBar} from './couponMonthBars';

    interface Props {
        bars: readonly MonthBar[];
        /** The report's currency: the bars are in it. */
        currency: string;
        selected?: string | null;
        open?: {from: string; to: string};
        onpick?: (key: string | null) => void;
        height?: string;
        testId?: string;
    }

    let {bars, currency, selected = null, open, onpick, height = '220px', testId = 'coupon-month-bars'}: Props = $props();

    let container: HTMLDivElement | undefined = $state(undefined);
    let chart: echarts.ECharts | null = null;
    let touchPan: DataZoomTouchPanHandle | null = null;
    let dark = $state(false);
    let chartColorsRevision = $state(0);
    /** The window on screen, as indices of the bars; follows the user's zoom and pan. */
    let view = $state<{first: number; last: number} | null>(null);
    const resizeWatcher = createResizeWatcher(() => chart?.resize());

    const openIndex = $derived.by(() => {
        if (bars.length === 0) return {first: 0, last: 0};
        const first = open ? bars.findIndex((bar) => bar.key >= open.from) : 0;
        let lastFound = bars.length - 1;
        if (open) while (lastFound > 0 && bars[lastFound].key > open.to) lastFound -= 1;
        return {first: Math.max(first, 0), last: lastFound < 0 ? bars.length - 1 : lastFound};
    });
    const win = $derived(view ?? openIndex);
    const openKey = $derived(`${openIndex.first}/${openIndex.last}`);

    // A new opening window (another period, another answer) replaces the user's zoom; a redraw for anything else keeps it.
    $effect(() => {
        void openKey;
        view = null;
    });
    const zoomKeys = $derived(bars.length > 0 ? `${bars[win.first]?.key ?? ''}/${bars[win.last]?.key ?? ''}` : '');

    onMount(() => {
        dark = isDarkTheme();
        const darkObserver = onThemeClassChange(() => (dark = isDarkTheme()));
        const chartColors = onChartColorsChange(() => (chartColorsRevision += 1));
        return () => {
            darkObserver.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            touchPan?.dispose();
            chart?.dispose();
        };
    });

    $effect(() => {
        // Everything the drawing depends on, the privacy flag first: ECharts formatters run outside effect tracking.
        void [bars, currency, selected, win, dark, chartColorsRevision, container, isPrivacyEnabled()];
        void uiLocale();
        void tick().then(render);
    });

    function money(amount: number): string {
        return formatCurrencyAmountPlain(amount, currency, {sensitivity: 'personal'});
    }

    function axisMoney(value: number): string {
        return maskable(new Intl.NumberFormat(uiLocale(), {notation: 'compact', maximumFractionDigits: 1}).format(value), 'personal');
    }

    /** An axis label from the category's own value (`YYYY-MM`): with a zoom, ECharts' index counts from the window. */
    function monthLabel(key: string): string {
        const [year, month] = key.split('-').map(Number);
        const withYear = month === 1 || key === bars[0]?.key;
        return new Intl.DateTimeFormat(uiLocale(), {month: 'short', ...(withYear ? {year: '2-digit'} : {}), timeZone: 'UTC'}).format(new Date(Date.UTC(year, month - 1, 1)));
    }

    function tooltipHtml(bar: MonthBar, box: {mutedColor: string}): string {
        const title = new Intl.DateTimeFormat(uiLocale(), {month: 'long', year: 'numeric', timeZone: 'UTC'}).format(new Date(Date.UTC(bar.year, bar.month - 1, 1)));
        const lines = [`<div style="font-weight:600">${title}</div>`, `<div>${$t('couponCalendar.mine.tip.collected')}: ${money(bar.collected)}</div>`, `<div>${$t('couponCalendar.mine.tip.expected')}: ${money(bar.expected)}</div>`];
        if (bar.unknown > 0) lines.push(`<div>${$t('couponCalendar.mine.tip.toBeFixed')}: ${bar.unknown}</div>`);
        if (bar.otherCollected > 0 || bar.otherExpected > 0) lines.push(`<div style="color:${box.mutedColor}">${$t('couponCalendar.mine.tip.otherCurrencies', {values: {collected: money(bar.otherCollected), expected: money(bar.otherExpected)}})}</div>`);
        return lines.join('');
    }

    function render(): void {
        if (!container || bars.length === 0) return;
        if (!chart) {
            chart = echarts.init(container, CHART_INIT_THEME, chartInitOptions(container));
            attachChartReady(chart, container, testId);
            scheduleFirstRenderStabilityFix(chart, container);
            touchPan = attachDataZoomTouchPan(chart, container);
            chart.on('click', onChartClick);
            chart.on('datazoom', onDataZoom);
            chart.getZr().on('click', (event: {target?: unknown}) => {
                if (!event.target && selected !== null) onpick?.(null);
            });
        }
        resizeWatcher.observe(container);

        const neutrals = chartNeutrals(dark, container);
        const coupon = themed(COUPON_CALENDAR_COLORS.coupon, dark);
        const box = buildTooltipTheme(dark, container);
        const top = Math.max(...bars.map((bar) => bar.collected + bar.expected), 0);
        // A month with a coupon still to be fixed and nothing else would have no height: a small dashed column shows it.
        const placeholder = top > 0 ? top * 0.06 : 1;

        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                grid: {left: 8, right: 12, top: 12, bottom: 8, containLabel: true},
                xAxis: {
                    type: 'category',
                    data: bars.map((bar) => bar.key),
                    axisLine: {lineStyle: {color: neutrals.timeline.axisLine}},
                    axisTick: {show: false},
                    axisLabel: {color: neutrals.timeline.axisLabel, formatter: (value: string) => monthLabel(value)},
                },
                yAxis: {
                    type: 'value',
                    splitLine: {lineStyle: {color: neutrals.dashboard.gridLine}},
                    axisLabel: {color: neutrals.timeline.axisLabel, formatter: (value: number) => axisMoney(value)},
                },
                dataZoom: buildDataZoom([0]).map((zoom) => ({...zoom, filterMode: 'none', startValue: win.first, endValue: win.last})),
                tooltip: {
                    trigger: 'axis',
                    axisPointer: {type: 'shadow', shadowStyle: {color: neutrals.axisPointer.shadow}},
                    confine: true,
                    backgroundColor: box.bg,
                    borderColor: box.border,
                    textStyle: {color: box.textColor, fontSize: 12},
                    formatter: (params: {dataIndex?: number}[]) => {
                        const bar = bars[params[0]?.dataIndex ?? -1];
                        return bar ? tooltipHtml(bar, box) : '';
                    },
                },
                series: [
                    {
                        id: 'hit',
                        type: 'bar',
                        barGap: '-100%',
                        barCategoryGap: '20%',
                        silent: false,
                        z: 1,
                        // The whole column is the click target; the chosen month wears the selection's tint.
                        data: bars.map((bar) => ({value: top > 0 ? top : placeholder, itemStyle: {color: bar.key === selected ? neutrals.timeline.textSegmentOn : neutrals.returnHistogram.hitArea}})),
                        tooltip: {show: true},
                    },
                    {id: 'collected', type: 'bar', stack: 'month', z: 2, barCategoryGap: '20%', data: bars.map((bar) => bar.collected), itemStyle: {color: coupon}},
                    {
                        id: 'expected',
                        type: 'bar',
                        stack: 'month',
                        z: 2,
                        data: bars.map((bar) => ({
                            value: bar.expected > 0 ? bar.expected : bar.unknown > 0 ? placeholder : 0,
                            itemStyle: {color: neutrals.timeline.hollowTick, borderColor: coupon, borderWidth: 1.5, borderType: bar.unknown > 0 ? 'dashed' : 'solid'},
                        })),
                    },
                ],
            },
            CHART_SET_OPTION_OPTS,
        );
    }

    function onChartClick(raw: unknown): void {
        const index = (raw as {dataIndex?: number})?.dataIndex;
        const bar = index === undefined ? undefined : bars[index];
        if (bar) onpick?.(nextMonthPick(selected, bar.key));
    }

    function onDataZoom(): void {
        const option = chart?.getOption() as {dataZoom?: {startValue?: number; endValue?: number}[]} | undefined;
        const zoom = option?.dataZoom?.[0];
        if (zoom?.startValue === undefined || zoom.endValue === undefined) return;
        view = {first: zoom.startValue, last: zoom.endValue};
    }
</script>

<div bind:this={container} class="w-full" style:height data-testid={testId} data-selected={selected ?? ''} data-zoom={zoomKeys}></div>
