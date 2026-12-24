<!--
  CouponMonthBars — the bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37): one bar a month, full for
  what was collected, hollow with a border for what is expected, dashed for a month with a coupon still to be fixed.

  - The caller owns the choice: `selected` (a month key) comes in, a click goes out through `onpick` (the month, or `null` on
    a second click or a click on nothing). The whole column of a month is its target.
  - It opens on `open` (two month keys), cut to the months that stay readable at its width (`openingWindow`), and zooms
    like the other charts (wheel, drag, two fingers). The user's zoom survives redraws and resizes.
  - Amounts are personal: the axis and the tooltip are masked while privacy is on, and redrawn when it changes.
  - It publishes its state on the root, for the tests: `data-selected` (the month key), `data-zoom` (`first/last` month on
    screen), `data-chart-ready`.

  Pattern: Svelte 5 Runes, ECharts, colours from `lib/theme/` only.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {buildDataZoom} from '$lib/components/charts/chartCoreHelpers';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import type {ECharts} from '$lib/components/charts/echarts';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {chartNeutrals, COUPON_CALENDAR_COLORS} from '$lib/theme/chartTheme';
    import {themed} from '$lib/theme/themePair';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatAxisAmount} from '$lib/components/charts/valueAxisTicks';
    import {isLabelledMonth, monthLabelStep, nextMonthPick, openingWindow, PLOT_MARGIN_PX, type MonthBar} from './couponMonthBars';

    interface Props {
        bars: readonly MonthBar[];
        /** The report's currency: the bars are in it. */
        currency: string;
        selected?: string | null;
        open?: {from: string; to: string};
        /** «a», the day the calendar is counted from. */
        reference: string;
        onpick?: (key: string | null) => void;
        height?: string;
        testId?: string;
    }

    let {bars, currency, selected = null, open, reference, onpick, height = '220px', testId = 'coupon-month-bars'}: Props = $props();

    let container: HTMLDivElement | undefined = $state(undefined);
    /** The window on screen, as indices of the bars; follows the user's zoom and pan. */
    let view = $state<{first: number; last: number} | null>(null);
    const host = createEChartHost({
        name: () => testId,
        setup: (chart, element) => {
            const touchPan = attachDataZoomTouchPan(chart, element);
            chart.on('click', onChartClick);
            chart.on('datazoom', () => onDataZoom(chart));
            chart.getZr().on('click', (event: {target?: unknown}) => {
                if (!event.target && selected !== null) onpick?.(null);
            });
            return () => touchPan.dispose();
        },
    });

    /** The chart's width: the opening window depends on it. */
    let width = $state(0);
    $effect(() => {
        const node = container;
        if (!node) return;
        width = node.clientWidth;
        if (typeof ResizeObserver === 'undefined') return;
        const observer = new ResizeObserver(() => (width = node.clientWidth));
        observer.observe(node);
        return () => observer.disconnect();
    });

    const openRange = $derived(open ?? {from: bars[0]?.key ?? '', to: bars[bars.length - 1]?.key ?? ''});
    const openIndex = $derived(openingWindow(bars, openRange, width, reference));
    const win = $derived(view ?? openIndex);
    // What the opening window is made of, the width left out: a resize never undoes the user's zoom.
    const openKey = $derived(`${openRange.from}/${openRange.to}/${reference}/${bars[0]?.key ?? ''}/${bars.length}`);

    // A new opening window (another period, another answer) replaces the user's zoom; a redraw for anything else keeps it.
    $effect(() => {
        void openKey;
        view = null;
    });
    const zoomKeys = $derived(bars.length > 0 ? `${bars[win.first]?.key ?? ''}/${bars[win.last]?.key ?? ''}` : '');

    $effect(() => {
        // Everything the drawing depends on, the privacy flag first: ECharts formatters run outside effect tracking.
        void [bars, currency, selected, win, width, host.dark, host.colorsRevision, container, isPrivacyEnabled()];
        void uiLocale();
        void tick().then(render);
    });

    function money(amount: number): string {
        return formatCurrencyAmountPlain(amount, currency, {sensitivity: 'personal'});
    }

    /**
     * An axis label from the category's own value (`YYYY-MM`): with a zoom, ECharts' index counts from the window. The year
     * is written on `first`, the first label on screen, and on every January.
     */
    function monthLabel(key: string, first: string | undefined): string {
        const [year, month] = key.split('-').map(Number);
        const withYear = month === 1 || key === first;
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
        const element = container;
        if (!element || bars.length === 0) return;
        host.draw(element, (chart) => draw(chart, element));
    }

    function draw(chart: ECharts, element: HTMLDivElement): void {
        const dark = host.dark;
        const neutrals = chartNeutrals(dark, element);
        const coupon = themed(COUPON_CALENDAR_COLORS.coupon, dark);
        const box = buildTooltipTheme(dark, element);
        const top = Math.max(...bars.map((bar) => bar.collected + bar.expected), 0);
        // A month with a coupon still to be fixed and nothing else would have no height: a small dashed column shows it.
        const placeholder = top > 0 ? top * 0.06 : 1;

        // The labels are chosen here, not by ECharts: it would leave out a January, and with it the year.
        const shown = win.last - win.first + 1;
        const step = monthLabelStep(width > 0 ? (width - PLOT_MARGIN_PX) / shown : Number.POSITIVE_INFINITY);
        const firstLabel = bars.slice(win.first, win.last + 1).find((bar) => isLabelledMonth(bar.key, step))?.key;

        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                grid: {left: 8, right: 12, top: 12, bottom: 8, containLabel: true},
                xAxis: {
                    type: 'category',
                    data: bars.map((bar) => bar.key),
                    axisLine: {lineStyle: {color: neutrals.timeline.axisLine}},
                    axisTick: {show: false},
                    axisLabel: {color: neutrals.timeline.axisLabel, interval: (_index: number, value: string) => isLabelledMonth(value, step), formatter: (value: string) => monthLabel(value, firstLabel)},
                },
                yAxis: {
                    type: 'value',
                    splitLine: {lineStyle: {color: neutrals.dashboard.gridLine}},
                    axisLabel: {color: neutrals.timeline.axisLabel, formatter: (value: number) => formatAxisAmount(value)},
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

    function onDataZoom(chart: ECharts): void {
        const option = chart.getOption() as {dataZoom?: {startValue?: number; endValue?: number}[]} | undefined;
        const zoom = option?.dataZoom?.[0];
        if (zoom?.startValue === undefined || zoom.endValue === undefined) return;
        view = {first: zoom.startValue, last: zoom.endValue};
    }
</script>

<div bind:this={container} class="w-full" style:height data-testid={testId} data-selected={selected ?? ''} data-zoom={zoomKeys}></div>
