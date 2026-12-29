<!--
  CouponMonthBars — the bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37; lot GR-7b): one column a month,
  made of pieces that stand apart: full = collected, amber with «!» = past and not recorded, tinted with an edge = expected,
  hatched with «?» = still to be fixed. Where each piece, sign and total goes is `couponMonthBars.ts`' to say.

  - The caller owns the choice: `selected` (a month key) comes in, a click goes out through `onpick` (the month, or `null` on
    a second click or a click on nothing). The whole column of a month is its target.
  - It opens on `open` (two month keys), cut to the months that stay readable at its width (`openingWindow`), and zooms
    like the other charts (wheel, drag, two fingers). The user's zoom survives redraws and resizes.
  - Amounts are personal: the axis and the tooltip are masked while privacy is on, the totals above the months are not
    written, and all is redrawn when it changes.
  - It publishes its state on the root, for the tests: `data-selected` (the month key), `data-zoom` (`first/last` month on
    screen), `data-chart-ready`.

  Pattern: Svelte 5 Runes, ECharts, colours from `lib/theme/` only.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {buildDataZoom} from '$lib/components/charts/chartCoreHelpers';
    import {createEChartHost} from '$lib/components/charts/echartHost.svelte';
    import {CHART_FONT_FAMILY} from '$lib/components/charts/chartFont';
    import {drawnText} from '$lib/components/charts/drawnText';
    import type {ECharts} from '$lib/components/charts/echarts';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
    import {attachDataZoomTouchPan} from '$lib/components/charts/echartsDataZoomTouchPan';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {currentLanguage} from '$lib/stores/app/language';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {currencyStoreVersion, ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {chartNeutrals, COUPON_CALENDAR_COLORS} from '$lib/theme/chartTheme';
    import {themed} from '$lib/theme/themePair';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {hatchPattern, missingHatchOf} from '$lib/theme/missingHatch';
    import {expectedFill} from '$lib/theme/expectedTint';
    import {textWidth} from '$lib/components/charts/textWidth';
    import {formatAxisAmount, hideRawEdgeLabels} from '$lib/components/charts/valueAxisTicks';
    import {ABOVE_LINE_PX, axisTop, chosenTotals, isLabelledMonth, isTotalPartial, monthLabelStep, monthStack, monthTotalText, nextMonthPick, openingWindow, PLOT_MARGIN_PX, type MonthBar, type MonthPieceKind} from './couponMonthBars';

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

    let {bars, currency, selected = null, open, reference, onpick, height = '250px', testId = 'coupon-month-bars'}: Props = $props();

    const GRID_TOP = 12;
    const GRID_BOTTOM = 8;
    /** The axis labels under the plot, as `containLabel` measures them, near enough to leave the totals their room. */
    const AXIS_LABELS_PX = 20;
    /** The height taken while the element is not laid out. */
    const FALLBACK_HEIGHT = 250;
    /** A column: its share of the month, and its bounds. */
    const PIECE_SHARE = 0.72;
    const PIECE_MIN_PX = 6;
    const PIECE_MAX_PX = 30;
    const PIECE_EDGE_PX = 1.8;
    const DISC_RADIUS_PX = 7;
    const SIGN_FONT = `800 12px ${CHART_FONT_FAMILY}`;
    const TOTAL_FONT = `600 11px ${CHART_FONT_FAMILY}`;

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

    // The totals on the canvas are written with the currency's symbol: asked for here, redrawn when it arrives.
    $effect(() => {
        void ensureCurrenciesLoaded($currentLanguage);
    });

    $effect(() => {
        // Everything the drawing depends on, the privacy flag first: ECharts formatters run outside effect tracking.
        void [bars, currency, selected, win, width, host.dark, host.colorsRevision, container, isPrivacyEnabled()];
        void uiLocale();
        void $currencyStoreVersion;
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
        const row = (label: string, value: string | number) => `<div>${$t('couponCalendar.mine.tip.row', {values: {label: $t(`couponCalendar.mine.tip.${label}`), value}})}</div>`;
        const lines = [`<div style="font-weight:600">${title}</div>`, row('collected', money(bar.collected))];
        if (bar.notRecorded > 0) lines.push(row('notRecorded', money(bar.notRecorded)));
        if (bar.notRecordedUnknown > 0) lines.push(row('notRecordedUnknown', bar.notRecordedUnknown));
        lines.push(row('expected', money(bar.expected)));
        if (bar.unknown > 0) lines.push(row('toBeFixed', bar.unknown));
        if (bar.total > 0) lines.push(`<div style="font-weight:600">${row('total', `${money(bar.total)}${isTotalPartial(bar) ? ' +' : ''}`)}</div>`);
        const other = {collected: money(bar.otherCollected), notRecorded: money(bar.otherNotRecorded), expected: money(bar.otherExpected)};
        if (bar.otherNotRecorded > 0) lines.push(`<div style="color:${box.mutedColor}">${$t('couponCalendar.mine.tip.otherCurrenciesNotRecorded', {values: other})}</div>`);
        else if (bar.otherCollected > 0 || bar.otherExpected > 0) lines.push(`<div style="color:${box.mutedColor}">${$t('couponCalendar.mine.tip.otherCurrencies', {values: other})}</div>`);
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
        const totals = bars.map((bar) => monthTotalText(bar, currency));
        const totalWidths = totals.map((text) => (text === null ? null : textWidth(text, TOTAL_FONT)));
        const written = totalsChooser(totalWidths);
        const plotHeight = Math.max((element.clientHeight || FALLBACK_HEIGHT) - GRID_TOP - GRID_BOTTOM - AXIS_LABELS_PX, 1);
        const top = axisTop(
            bars,
            plotHeight,
            totals.some((text) => text !== null),
        );
        const hasAmounts = bars.some((bar) => bar.total > 0);
        const valueAxis = hideRawEdgeLabels({min: 0, max: top}, (value) => (hasAmounts ? formatAxisAmount(value) : ''));
        const paint = pieceStyles(coupon, dark, neutrals.timeline.tickRing);

        // The labels are chosen here, not by ECharts: it would leave out a January, and with it the year.
        const shown = win.last - win.first + 1;
        const step = monthLabelStep(width > 0 ? (width - PLOT_MARGIN_PX) / shown : Number.POSITIVE_INFINITY);
        const firstLabel = bars.slice(win.first, win.last + 1).find((bar) => isLabelledMonth(bar.key, step))?.key;

        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                grid: {left: 8, right: 12, top: GRID_TOP, bottom: GRID_BOTTOM, containLabel: true},
                xAxis: {
                    type: 'category',
                    data: bars.map((bar) => bar.key),
                    axisLine: {lineStyle: {color: neutrals.timeline.axisLine}},
                    axisTick: {show: false},
                    axisLabel: {color: neutrals.timeline.axisLabel, interval: (_index: number, value: string) => isLabelledMonth(value, step), formatter: (value: string) => monthLabel(value, firstLabel)},
                },
                yAxis: {
                    type: 'value',
                    // Raised above the tallest month, for the signs and the totals: a bound that is no round tick has no label.
                    ...valueAxis.bounds,
                    splitLine: {showMaxLine: false, lineStyle: {color: neutrals.dashboard.gridLine}},
                    axisLabel: {color: neutrals.timeline.axisLabel, formatter: valueAxis.formatter},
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
                        data: bars.map((bar) => ({value: top, itemStyle: {color: bar.key === selected ? neutrals.timeline.textSegmentOn : neutrals.returnHistogram.hitArea}})),
                        tooltip: {show: true},
                    },
                    {
                        id: 'months',
                        type: 'custom',
                        z: 2,
                        // The column under it takes the click and the tooltip.
                        silent: true,
                        clip: true,
                        encode: {x: 0, y: 1},
                        data: bars.map((bar, index) => [index, bar.total]),
                        renderItem: (params: RenderParams, api: RenderApi) => drawMonth(params, api, {paint, totals, totalWidths, written, totalColor: neutrals.timeline.laneLabel}),
                    },
                ],
            },
            CHART_SET_OPTION_OPTS,
        );
    }

    /** What ECharts hands to `renderItem`, as far as it is read here. */
    interface RenderParams {
        dataIndex: number;
        coordSys: {x: number; y: number; width: number; height: number};
    }
    interface RenderApi {
        coord: (point: [number, number]) => number[];
        size: (span: [number, number]) => number[];
    }
    interface PieceStyle {
        fill: unknown;
        stroke?: string;
        lineWidth: number;
        lineDash?: number[];
        /** The colour of the sign inside or above. */
        text: string;
    }

    /** Full = it happened, tinted with an edge = expected, hatched with a dashed edge = no amount; amber = past, not recorded. */
    function pieceStyles(coupon: string, dark: boolean, card: string): Record<MonthPieceKind, PieceStyle> & {disc: string} {
        const amber = themed(COUPON_CALENDAR_COLORS.notRecorded, dark);
        const amberText = themed(COUPON_CALENDAR_COLORS.notRecordedText, dark);
        const edge = {lineWidth: PIECE_EDGE_PX};
        const dashed = {...edge, lineDash: [4, 3]};
        return {
            disc: card,
            collected: {fill: coupon, lineWidth: 0, text: coupon},
            notRecorded: {...edge, fill: themed(COUPON_CALENDAR_COLORS.notRecordedSoft, dark), stroke: amber, text: amberText},
            notRecordedUnknown: {...dashed, fill: hatchPattern(missingHatchOf(amber, card)), stroke: amber, text: amberText},
            expected: {...edge, fill: expectedFill(coupon, card), stroke: coupon, text: coupon},
            unknown: {...dashed, fill: hatchPattern(missingHatchOf(coupon, card)), stroke: coupon, text: coupon},
        };
    }

    /** Which totals are written (`chosenTotals`), worked out once for all the months at a zoom and a scale, not at every column. */
    function totalsChooser(totalWidths: readonly (number | null)[]): (slot: number, width: number, heightOf: (amount: number) => number) => boolean[] {
        let at = '';
        let chosen: boolean[] = [];
        return (slot, width, heightOf) => {
            const now = `${slot}|${heightOf(1)}`;
            if (now !== at) {
                at = now;
                const columns = bars.map((bar, index) => {
                    const stack = monthStack(bar, heightOf, width);
                    return {top: stack.top + stack.above.length * ABOVE_LINE_PX, width: totalWidths[index]};
                });
                chosen = chosenTotals(columns, slot, width);
            }
            return chosen;
        };
    }

    /** One month: its pieces, the signs that found no room in them, its total where it touches no other. */
    function drawMonth(params: RenderParams, api: RenderApi, {paint, totals, totalWidths, written, totalColor}: {paint: ReturnType<typeof pieceStyles>; totals: (string | null)[]; totalWidths: (number | null)[]; written: ReturnType<typeof totalsChooser>; totalColor: string}) {
        const index = params.dataIndex;
        const bar = bars[index];
        if (!bar) return undefined;
        const [centre, base] = api.coord([index, 0]);
        const slot = api.size([1, 0])[0];
        const width = Math.min(PIECE_MAX_PX, Math.max(PIECE_MIN_PX, slot * PIECE_SHARE));
        const heightOf = (amount: number) => api.size([1, amount])[1];
        const stack = monthStack(bar, heightOf, width);
        const text = (y: number, content: string, fill: string, font: string) => drawnText({x: centre, y, text: content, fill, font, align: 'center', verticalAlign: 'middle'}, {silent: true});
        const children: object[] = [];
        for (const piece of stack.pieces) {
            const {text: signColor, ...style} = paint[piece.kind];
            // The edge is drawn inside the piece, so the gap between two pieces stays whole.
            const inset = style.lineWidth / 2;
            const y = base - piece.bottom - piece.height;
            const radius = Math.min(5, piece.height / 3, width / 3);
            children.push({type: 'rect', silent: true, shape: {x: centre - width / 2 + inset, y: y + inset, width: width - 2 * inset, height: Math.max(piece.height - 2 * inset, 0.5), r: radius}, style});
            if (piece.symbol === null) continue;
            const middle = y + piece.height / 2;
            if (piece.disc) children.push({type: 'circle', silent: true, shape: {cx: centre, cy: middle, r: DISC_RADIUS_PX}, style: {fill: paint.disc}});
            children.push(text(middle, piece.symbol, signColor, SIGN_FONT));
        }
        let line = base - stack.top - ABOVE_LINE_PX / 2;
        for (const sign of stack.above) {
            children.push(text(line, sign, sign === '!' ? paint.notRecorded.text : paint.unknown.text, SIGN_FONT));
            line -= ABOVE_LINE_PX;
        }
        const total = totals[index];
        // A total cut by the edge of the plot is left out, and gives its place to no other.
        const edge = Math.min(centre - params.coordSys.x, params.coordSys.x + params.coordSys.width - centre);
        const half = (totalWidths[index] ?? 0) / 2;
        if (total !== null && half <= edge && written(slot, width, heightOf)[index]) children.push(text(line, total, totalColor, TOTAL_FONT));
        return {type: 'group', children};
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
