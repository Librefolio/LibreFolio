/**
 * GrowthChart's full option: the layout, the tooltip, the legend, the zoom, both axes (the time axis of the line views or the
 * ladder's category axis of Candles and Income) and the series. Pure: the component works out what depends on its state (the
 * axis policy, the grid inset, the ladder plan) and hands it in, and keeps the ECharts lifecycle.
 */
import type * as echarts from 'echarts';
import {CHART_ANIMATION_CONFIG} from '$lib/components/charts/echartsAnimationConfig';
import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from '$lib/components/charts/chartCoreHelpers';
import {buildTooltipTheme, tooltipPositionSide} from '$lib/components/charts/echartsTooltipHelpers';
import type {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {maskFormattedNumber} from '$lib/utils/privacy/maskable';
import {buildGrowthTooltip, type GrowthTooltipView} from './growthChartTooltip';
import {PNL_REFERENCE_SERIES_NAME, type GrowthMode, type PnlSubmode} from './growthChartSeries';
import {incomeAxisMin} from './growthIncomeAxis';
import type {ladderAxisOption} from './growthLadderAxis';

/** What the full option reads from the chart it is drawn for. */
export interface GrowthOptionView {
    isDark: boolean;
    /** The chart's container: the element the colour roles are read in. */
    scope: HTMLElement | undefined;
    viewMode: GrowthMode;
    pnlSubmode: PnlSubmode;
    /** The dates the x axis is drawn on: the active entry's, or the history's. */
    dates: string[];
    series: echarts.SeriesOption[];
    zoomWindow: {start: number; end: number};
    /** The time axis' policy (labels, split number); null under the ladder, whose category axis follows its plan. */
    xAxisPolicy: ReturnType<typeof buildResponsiveXAxisPolicy> | null;
    /** The right inset of the grid, already sized for the last time label (plan 52). */
    gridRight: number | string;
    /** The ladder's axis for the window this option sends; null off the ladder. */
    ladderAxis: ReturnType<typeof ladderAxisOption> | null;
    /** What the tooltip reads on hover: the entry and the view on screen at that moment. */
    tooltip: () => Omit<GrowthTooltipView, 'isDark' | 'theme'>;
}

/** The whole option of a full (re)build: grid, tooltip, legend, zoom, both axes and the series. */
export function buildGrowthFullOption(view: GrowthOptionView): echarts.EChartsOption {
    const {isDark, scope, viewMode, pnlSubmode, series, zoomWindow, xAxisPolicy, gridRight, ladderAxis} = view;
    const neutrals = chartNeutrals(isDark, scope);
    const {bg: tooltipBg, border: tooltipBorder, textColor, mutedColor} = buildTooltipTheme(isDark, scope);
    const gridColor = neutrals.dashboard.gridLine;
    /**
     * Bucket separators need their own colour. `gridColor` is tuned for horizontal
     * value lines, which run the full width and read even when very faint; a vertical
     * separator is a short stroke competing with the bars beside it, so at the same
     * tint it disappeared — in dark mode entirely (#1e293b is barely off the slate-800
     * background it is drawn on).
     */
    const bucketLineColor = neutrals.growth.bucketSeparator;
    // Income draws bars, which stand on zero; every other view draws a line or candles.
    const incomeBars = viewMode === 'pnl' && pnlSubmode === 'income';

    const formatTick =
        viewMode === 'pct'
            ? (v: number) => formatPercent(v, {digits: 1, signed: false})
            : (v: number) => {
                  // D18: the scaled value prints exactly, so two ticks never share a label
                  // (`5.5k`, `1.25M`) and a whole one has no decimals (`2k`, `1M`). D23: the
                  // digits and the minus come from the locale; a negative zero prints `0`.
                  // D8: the sign stays outside the mask, the k/M suffix inside it: `•••k`
                  // would still disclose the order of magnitude.
                  const abs = Math.abs(v);
                  const [scale, suffix]: [number, string] = abs >= 1_000_000 ? [1_000_000, 'M'] : abs >= 1_000 ? [1_000, 'k'] : [1, ''];
                  const scaled = v === 0 ? 0 : v / scale;
                  return maskFormattedNumber(`${scaled.toLocaleString(uiLocale(), {maximumSignificantDigits: 15})}${suffix}`);
              };
    // Tick 0 is the computed lower edge, which D25 hides with `showMinLabel: false`. But
    // `containLabel` still measures the hidden label, and D18 prints that raw edge in full
    // (`55,588k`), so the plot moved right by the width of a label nobody sees (developer
    // review, 05/10/2026: a left gap in Abs and P&L). Blank text measures nothing. Income
    // keeps its zero label: its axis starts at 0, which bars need to stand on.
    const yAxisFormatter = (v: number, index?: number) => (!incomeBars && index === 0 ? '' : formatTick(v));

    const option: echarts.EChartsOption = {
        ...CHART_ANIMATION_CONFIG,
        backgroundColor: 'transparent',
        // `top` reserves a band for the floating overlay controls (submode toggle
        // left, window selector right) so they never sit on top of the plot or its
        // y-axis labels — the developer's review found the toggle drawn over the
        // axis "600" label. Reserving in the grid rather than nudging the overlay
        // keeps the plot honest at small heights: the chart shrinks by exactly the
        // band it gives away, instead of silently drawing content underneath a
        // control. Only P&L mode shows those overlays, so only it pays the cost.
        // `left: '3%'` is the OUTER inset: with `containLabel: true` ECharts draws the
        // y tick labels inside it, so the plot edge moves with the widest label (another
        // currency, a larger portfolio). The floating overlays never assume that edge;
        // they read it back after layout (syncPlotGeometry → plotLeftPx). A px constant
        // here, shared with the overlays, left an empty gutter before the labels.
        // `top` stays 10px in every mode: the toggle is an OVERLAY and must float on
        // the plot, not push it down (developer review — reserving a band shortened
        // the chart, which was never what was asked for).
        grid: {left: '3%', right: gridRight, bottom: '30px', top: '10px', containLabel: true},
        tooltip: {
            trigger: 'axis',
            // Bugfix: `appendToBody` moves the tooltip DOM to `document.body`, which
            // requires ECharts/zrender to convert our chart-local position into
            // document-absolute coordinates (accounting for scroll) — the exact same
            // class of bug already fixed once in PriceChartFull.svelte (see commit
            // fcdd89e8: "Fix mobile tooltip scroll offset ... instead of
            // cursor-relative positioning that shifted with vertical scroll") by
            // dropping `appendToBody` entirely. Without it, the tooltip stays nested
            // inside this chart's own container (forced to `position:relative`),
            // scrolling as ONE unit with the rest of the page — no coordinate
            // conversion needed at all, so it can't drift out of sync with scroll.
            // Not needed for clipping either: this card has no `overflow-hidden`
            // ancestor.
            confine: true,
            position: tooltipPositionSide,
            // `snap: false`: the pointer's own day, which the tooltip of a step line reads (`pointedDay`).
            axisPointer: {type: 'line', snap: false, lineStyle: {color: neutrals.axisPointer.line}},
            backgroundColor: tooltipBg,
            borderColor: tooltipBorder,
            borderWidth: 1,
            textStyle: {color: neutrals.tooltip.box.text, fontSize: 12},
            formatter: (params: any) => buildGrowthTooltip(params, {...view.tooltip(), isDark, theme: {bg: tooltipBg, border: tooltipBorder, textColor, mutedColor}}),
        },
        legend: {
            type: 'scroll',
            bottom: 0,
            left: 'center',
            textStyle: {color: textColor, fontSize: 14},
            itemWidth: 14,
            itemHeight: 8,
            // Without an explicit `data`, ECharts derives the legend from EVERY
            // series name — which leaked the internal PNL_REFERENCE_SERIES_NAME
            // decoration into the UI. Derived from the real series here rather
            // than hand-listed, so a future series is included automatically and
            // only genuine non-data decorations need to opt out.
            // Duplicates are collapsed on purpose: the P&L Line submode's
            // positive/negative halves deliberately share `pnlLabels.total`, so
            // they must show as ONE "Total P&L" entry that toggles both halves.
            data: [...new Set(series.map((s) => s.name).filter((n): n is string => typeof n === 'string' && n !== PNL_REFERENCE_SERIES_NAME))],
        },
        dataZoom: [{type: 'inside', ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG, start: zoomWindow.start, end: zoomWindow.end}],
        xAxis: ladderAxis
            ? {
                  type: 'category',
                  data: view.dates,
                  boundaryGap: true,
                  // `rotate` comes from the plan, always: 0, or 45 when one label does not fit. So do `width`
                  // and `lineHeight`, the box of a rotated label (undefined here: this render replaces the axis).
                  axisLabel: {color: textColor, fontSize: 14, ...ladderAxis.axisLabel, width: ladderAxis.axisLabel.width ?? undefined, lineHeight: ladderAxis.axisLabel.lineHeight ?? undefined},
                  axisLine: {lineStyle: {color: gridColor}},
                  // Bucket separators. With boundaryGap they fall BETWEEN categories,
                  // on the bucket boundaries, which is what makes a wide body read as
                  // one bucket. Which boundaries carry one is the plan's decision, not
                  // ECharts' `'auto'`, which follows the label interval and dropped
                  // separators wherever a label was skipped. Declared once, here: a
                  // later `splitLine` key in the same literal would silently win.
                  splitLine: {show: true, lineStyle: {color: bucketLineColor, type: 'dashed'}, interval: ladderAxis.splitLine.interval},
              }
            : {
                  type: 'time',
                  axisPointer: {snap: false},
                  ...(xAxisPolicy?.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
                  axisLabel: {
                      color: textColor,
                      fontSize: 14,
                      rotate: 0,
                      formatter: xAxisPolicy?.formatter,
                      ...(xAxisPolicy?.axisLabel ?? {}),
                  },
                  axisLine: {lineStyle: {color: gridColor}},
                  splitLine: {show: false},
              },
        yAxis: {
            type: 'value',
            // Lines and candles: a min function so the y-axis auto-scales rather than
            // forcing 0, which gives detail visibility when portfolio values are large.
            // ECharts labels that edge with its raw value, not a round tick, so the label
            // is hidden and the edge stays where it is (D25). Income is an axis that includes
            // 0, like any bar chart, and its lower edge is just below the largest cost, at a
            // round number (`incomeAxisMin`, G4): ECharts' own edge was a whole tick under it.
            // Its `showMinLabel` stays PRESENT as `undefined`: the full rebuild merges `yAxis`
            // into the previous option (CHART_FULL_UPDATE_OPTS replaces only `series` and
            // `xAxis`), so an omitted key would keep the line's hidden label; `min` is
            // replaced by its own callback, which the line gets back when it returns.
            min: incomeBars ? (value: {min: number; max: number}) => incomeAxisMin(value.min, value.max) : (value: {min: number; max: number}) => Math.floor(value.min - (value.max - value.min) * 0.08),
            axisLabel: {color: textColor, fontSize: 14, formatter: yAxisFormatter, showMinLabel: incomeBars ? undefined : false},
            axisLine: {show: false},
            splitLine: {lineStyle: {color: gridColor, type: 'dashed'}},
        },
        series,
    };
    return option;
}
