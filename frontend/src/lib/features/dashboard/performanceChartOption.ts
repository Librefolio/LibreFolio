/**
 * The Performance chart's whole ECharts option: layout (a narrow screen gets the label and the bar on separate rows), the axis
 * pointer and tooltip, both axes and the series. Built from the rows and the view the chart is in; `PerformanceChart.svelte`
 * keeps the state, the observers and the ECharts lifecycle.
 */
import type * as echarts from 'echarts';
import {buildGridColors, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {axisRowLabel, buildAxisRich} from './performanceChartLabels';
import {formatAxisAmount} from '$lib/components/charts/valueAxisTicks';
import {buildPerformanceSeries, type PerformanceSeriesView} from './performanceChartSeries';
import {buildPerformanceTooltip, createPerformanceTooltipPosition} from './performanceChartTooltip';

export interface PerformanceOptionView extends PerformanceSeriesView {
    /** The x axis runs from minus to plus this bound. */
    axisBound: number;
    /** The bottom of the visible scrolling window in the chart's coordinates, or null when the chart does not scroll. */
    visibleBottom: () => number | null;
}

export function buildPerformanceOption(view: PerformanceOptionView): echarts.EChartsOption {
    const {isDark: themeDark, scope, displayRows} = view;
    const neutrals = chartNeutrals(themeDark, scope);
    const theme = buildTooltipTheme(themeDark, scope);
    const gridColors = buildGridColors(themeDark, scope);

    return {
        animationDuration: 250,
        grid: view.isMobile()
            ? {
                  left: 4,
                  right: 4,
                  top: 12,
                  bottom: 24,
              }
            : {
                  left: 260,
                  right: 150,
                  top: 12,
                  bottom: 24,
              },
        legend: {show: false},
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                // Mobile: the native per-category shadow would show two separate
                // thin strips (label slot + bar slot are different categories) —
                // suppressed in favor of the unified rowHighlightSeries custom rect
                // (see buildPerformanceSeries()) spanning both. Desktop has one slot per row,
                // so the native shadow already covers the whole row correctly.
                type: view.isMobile() ? 'none' : 'shadow',
                shadowStyle: {
                    color: neutrals.performance.axisPointerShadow,
                },
            },
            position: createPerformanceTooltipPosition(view.visibleBottom),
            // Deliberately NOT confined to the chart container — the tooltip must be
            // able to sit above the tap point (and thus above the canvas edge for
            // rows near the top) per explicit request; `confine: true` would clamp
            // it back inside and defeat that.
            confine: false,
            // Without `appendTo`, ECharts appends the tooltip DOM node INSIDE the
            // chart's own container (api.getDom()) — which sits inside `scrollWrapper`
            // (`overflow-y-auto` when `enableScroll`) and, further up, the dashboard
            // card. Either ancestor would clip the tooltip whenever it's positioned
            // outside their bounds, silently defeating `confine: false` above (looks
            // like a stacking/z-index bug from the outside, but it's actual clipping).
            // Appending to `document.body` escapes both — ECharts still translates the
            // chart-local coordinates our position function returns into body's
            // coordinate space automatically (see TooltipHTMLContent's makeStyleCoord).
            appendTo: () => document.body,
            backgroundColor: theme.bg,
            borderColor: theme.border,
            textStyle: {color: theme.textColor},
            formatter: (params: any) => {
                const list = Array.isArray(params) ? params : [params];
                const match = list.find((item) => item?.dataIndex != null);
                const row = match ? displayRows[match.dataIndex]?.row : null;
                return row ? buildPerformanceTooltip(row, view) : '';
            },
        },
        xAxis: {
            type: 'value',
            min: -view.axisBound,
            max: view.axisBound,
            splitNumber: 4,
            axisLine: {show: false},
            axisTick: {show: false},
            splitLine: {
                show: true,
                lineStyle: {
                    color: gridColors.gridColor,
                },
            },
            axisLabel: {
                color: gridColors.textColor,
                formatter: (value: number) => formatAxisAmount(Number(value)),
                // D25: the two edges sit on ±axisBound, not on round ticks, and ECharts
                // labels them with their raw value. The labels go, the bounds stay.
                showMinLabel: false,
                showMaxLabel: false,
            },
        },
        yAxis: {
            type: 'category',
            inverse: true,
            data: displayRows.map((_entry, rowIndex) => rowIndex),
            axisLine: {show: false},
            axisTick: {show: false},
            splitLine: {show: false},
            axisLabel: {
                show: !view.isMobile(),
                width: view.isMobile() ? undefined : 235,
                margin: 12,
                color: gridColors.textColor,
                formatter: (value: string | number) => {
                    if (view.isMobile()) return '';
                    const entry = displayRows[Number(value)];
                    return entry ? axisRowLabel(entry.row, view.labels, view.t) : '';
                },
                rich: buildAxisRich(themeDark, scope, true),
            },
        },
        series: buildPerformanceSeries(view),
    };
}
