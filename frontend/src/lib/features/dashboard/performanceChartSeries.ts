/**
 * The series of the Performance chart: the stacked bars of each component (positive and negative halves sharing one row), the
 * effects' bars, and the four custom series that paint what a bar cannot (the hovered row on a narrow screen, the section
 * divider, the net label at the end of each row, the mobile row header). Built from the rows and the view the chart is in;
 * what changes while the chart is on screen (the narrow layout, the hovered row) is read through a getter when ECharts paints.
 */
import type * as echarts from 'echarts';
import {CHART_FONT_FAMILY} from '$lib/components/charts/chartFont';
import {drawnRich} from '$lib/components/charts/drawnText';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {
    axisRowBadgeOnly,
    axisRowNameOnly,
    buildAxisRich,
    desktopNetValueAvailableWidth,
    DESKTOP_NET_LABEL_FONT_SIZE,
    DESKTOP_NET_LABEL_GAP,
    measuredTextWidth,
    MOBILE_NET_LABEL_FONT_SIZE,
    MOBILE_ROW_GAP,
    mobileRowLayout,
    netValueText,
    otherEffectColor,
    palette,
    SECTION_FONT_SIZE,
    signValueColor,
} from './performanceChartLabels';
import {COMPONENT_KEYS, componentValue, lastNegativeKey, lastPositiveKey, type DisplaySlot} from './performanceChartRows';
import type {PerformanceView} from './performanceChartTooltip';

/** The id the hovered-row series is updated by, with a targeted partial `setOption`, on every mouse move. */
export const ROW_HIGHLIGHT_SERIES_ID = 'row-highlight';

export interface PerformanceSeriesView extends PerformanceView {
    displayRows: DisplaySlot[];
    /** The narrow layout, read when ECharts paints (the container can cross the threshold between two option builds). */
    isMobile: () => boolean;
    /** The key of the hovered row on a narrow screen, read when ECharts paints. */
    hoveredRowKey: () => string | null;
}

export function buildPerformanceSeries(view: PerformanceSeriesView): echarts.SeriesOption[] {
    const {isDark: themeDark, scope, displayRows, currency, t} = view;
    const colors = palette(themeDark);
    const neutrals = chartNeutrals(themeDark, scope);

    // Mobile only: label slot and bar slot are 2 separate y-axis categories, so
    // ECharts' built-in axisPointer shadow (which highlights one category band at
    // a time) shows two thin, independent strips instead of one shared row
    // highlight when hovering either. This custom series draws ONE rect spanning
    // BOTH slots that share the hovered row (see renderChart() for the hover
    // detection wiring via 'updateAxisPointer'/'globalout' events + a targeted
    // partial setOption — NOT the full reactive rebuild, for mousemove performance).
    const rowHighlightSeries: any = {
        id: ROW_HIGHLIGHT_SERIES_ID,
        name: 'row-highlight',
        type: 'custom',
        silent: true,
        clip: false,
        tooltip: {show: false},
        z: 1,
        data: view.hoveredRowKey() ? [[displayRows.findIndex((e) => e.row.key === view.hoveredRowKey()), 0]] : [],
        encode: {y: 0, x: 1},
        renderItem: (params: any, api: any) => {
            if (!view.hoveredRowKey()) return null;
            const indices: number[] = [];
            displayRows.forEach((entry, idx) => {
                if (entry.row.key === view.hoveredRowKey()) indices.push(idx);
            });
            if (indices.length === 0) return null;
            const minIdx = Math.min(...indices);
            const maxIdx = Math.max(...indices);
            const [, yTop] = api.coord([0, minIdx]);
            const [, yBottom] = api.coord([0, maxIdx]);
            const bandSize = (api.size?.([0, 0]) as number[] | undefined)?.[1] ?? 24;
            const coordSys = params.coordSys as {x: number; width: number};
            return {
                type: 'rect',
                silent: true,
                shape: {
                    x: coordSys.x,
                    y: yTop - bandSize / 2,
                    width: coordSys.width,
                    height: yBottom - yTop + bandSize,
                },
                style: {
                    fill: neutrals.performance.rowHighlight,
                },
            };
        },
    };

    // Rounded corners only on the outermost segment of each stack side: see `lastPositiveKey` and `lastNegativeKey`.
    const assetSeries = COMPONENT_KEYS.flatMap((key, index) => {
        const positiveSeries: echarts.BarSeriesOption = {
            name: `asset-${key}-positive`,
            type: 'bar',
            stack: 'positive',
            // Without this, ECharts treats the 'positive' and 'negative' stack
            // groups as two separate side-by-side bar groups (its default
            // "grouped bar" behavior for series not sharing one stack) — visually
            // offsetting the positive and negative halves of the SAME row onto
            // two different lines instead of one shared centerline. -100% forces
            // full overlap so both halves render on the exact same row.
            barGap: '-100%',
            barMaxWidth: 18,
            emphasis: {focus: 'series'},
            data: displayRows.map(({row, slot}) => {
                const value = slot === 'label' ? 0 : componentValue(row, key);
                const isOutermost = lastPositiveKey(row) === key;
                return {
                    value: value > 0 ? value : 0,
                    itemStyle: {
                        color: colors[key],
                        borderRadius: isOutermost ? [0, 4, 4, 0] : 0,
                    },
                };
            }),
            itemStyle: {color: colors[key]},
        };

        if (index === 0) {
            positiveSeries.markLine = {
                silent: true,
                symbol: 'none',
                label: {show: false},
                lineStyle: {
                    color: neutrals.performance.zeroLine,
                    width: 1,
                    opacity: 0.75,
                },
                data: [{xAxis: 0}],
            };
        }

        const negativeSeries: echarts.BarSeriesOption = {
            name: `asset-${key}-negative`,
            type: 'bar',
            stack: 'negative',
            barGap: '-100%',
            barMaxWidth: 18,
            emphasis: {focus: 'series'},
            data: displayRows.map(({row, slot}) => {
                const value = slot === 'label' ? 0 : componentValue(row, key);
                const isOutermost = lastNegativeKey(row) === key;
                return {
                    value: value < 0 ? value : 0,
                    itemStyle: {
                        color: colors[key],
                        borderRadius: isOutermost ? [4, 0, 0, 4] : 0,
                    },
                };
            }),
            itemStyle: {color: colors[key]},
        };

        return [positiveSeries, negativeSeries];
    });

    const otherPositiveSeries: echarts.BarSeriesOption = {
        name: 'other-effects-positive',
        type: 'bar',
        stack: 'positive',
        barGap: '-100%',
        barMaxWidth: 18,
        emphasis: {focus: 'series'},
        data: displayRows.map(({row, slot}) => (slot !== 'label' && row.kind === 'other' && row.net > 0 ? row.net : 0)),
        itemStyle: {
            color: (params: any) => {
                const row = displayRows[params.dataIndex]?.row;
                return row?.kind === 'other' ? otherEffectColor(row.category, themeDark) : colors.other;
            },
            borderRadius: [0, 4, 4, 0],
        },
    };

    const otherNegativeSeries: echarts.BarSeriesOption = {
        name: 'other-effects-negative',
        type: 'bar',
        stack: 'negative',
        barGap: '-100%',
        barMaxWidth: 18,
        emphasis: {focus: 'series'},
        data: displayRows.map(({row, slot}) => (slot !== 'label' && row.kind === 'other' && row.net < 0 ? row.net : 0)),
        itemStyle: {
            color: (params: any) => {
                const row = displayRows[params.dataIndex]?.row;
                return row?.kind === 'other' ? otherEffectColor(row.category, themeDark) : colors.other;
            },
            borderRadius: [4, 0, 0, 4],
        },
    };

    const sectionDividerSeries: any = {
        name: 'section-divider',
        type: 'custom',
        silent: true,
        clip: false,
        tooltip: {show: false},
        z: 15,
        data: displayRows.map((_entry, rowIndex) => [rowIndex, 0]),
        encode: {y: 0, x: 1},
        renderItem: (params: any, api: any) => {
            const rowIndex = Number(api.value(0));
            const entry = displayRows[rowIndex];
            if (!entry || entry.row.kind !== 'section' || entry.slot === 'bar') return null;
            const [, y] = api.coord([0, rowIndex]);
            const coordSys = params.coordSys as {x: number; width: number};
            // On a narrow screen the title stands on this very line (`mobileRowTextSeries`): the rule starts after it.
            const title = entry.slot === 'label' ? measuredTextWidth(entry.row.label, SECTION_FONT_SIZE) + MOBILE_ROW_GAP : 0;
            return {
                type: 'line',
                silent: true,
                shape: {
                    x1: coordSys.x + Math.min(title, coordSys.width),
                    y1: y,
                    x2: coordSys.x + coordSys.width,
                    y2: y,
                },
                style: {
                    stroke: neutrals.performance.sectionSeparator,
                    lineWidth: 1,
                },
            };
        },
    };

    const netLabelSeries: any = {
        name: 'net-labels',
        type: 'custom',
        silent: true,
        clip: false,
        tooltip: {show: false},
        z: 20,
        data: displayRows.map((_entry, rowIndex) => [rowIndex, 0]),
        encode: {y: 0, x: 1},
        renderItem: (params: any, api: any) => {
            const rowIndex = Number(api.value(0));
            const entry = displayRows[rowIndex];
            // Desktop only ('full' slot) — on mobile the net value moves onto the
            // label row via mobileRowTextSeries below (bar row has no room for it).
            if (!entry || entry.row.kind === 'section' || entry.slot !== 'full') return null;
            const [, y] = api.coord([0, rowIndex]);
            const coordSys = params.coordSys as {x: number; width: number};
            const availableWidth = desktopNetValueAvailableWidth(coordSys, scope);
            return {
                type: 'text',
                x: coordSys.x + coordSys.width + DESKTOP_NET_LABEL_GAP,
                y,
                silent: true,
                style: {
                    text: netValueText(entry.row, currency, DESKTOP_NET_LABEL_FONT_SIZE, availableWidth),
                    fill: signValueColor(entry.row.net, themeDark, scope),
                    fontFamily: CHART_FONT_FAMILY,
                    fontSize: DESKTOP_NET_LABEL_FONT_SIZE,
                    fontWeight: 700,
                    textAlign: 'left',
                    textVerticalAlign: 'middle',
                },
            };
        },
    };

    // Mobile row header: since the label row has no bar, `grid.left` shrinks to
    // almost nothing (the bar row below needs the full width) — too narrow for
    // `yAxis.axisLabel` (a chart-wide, single-width gutter) to fit the asset
    // name/status badge. So on mobile the label row's entire text (name, status
    // badge, net P&L) is drawn here as a full-width custom series instead —
    // `yAxis.axisLabel` is hidden entirely on mobile (see buildOption below).
    const mobileRowTextSeries: any = {
        name: 'mobile-row-text',
        type: 'custom',
        silent: true,
        clip: false,
        tooltip: {show: false},
        z: 25,
        data: displayRows.map((_entry, rowIndex) => [rowIndex, 0]),
        encode: {y: 0, x: 1},
        renderItem: (params: any, api: any) => {
            if (!view.isMobile()) return null;
            const rowIndex = Number(api.value(0));
            const entry = displayRows[rowIndex];
            if (!entry || entry.slot !== 'label') return null;
            const [, y] = api.coord([0, rowIndex]);
            const coordSys = params.coordSys as {x: number; width: number};
            const rich = drawnRich(buildAxisRich(themeDark, scope));

            if (entry.row.kind === 'section') {
                return {
                    type: 'text',
                    x: coordSys.x,
                    y,
                    silent: true,
                    style: {text: axisRowNameOnly(entry.row, t), rich, textAlign: 'left', textVerticalAlign: 'middle'},
                };
            }

            const badge = axisRowBadgeOnly(entry.row, view.labels);
            const layout = mobileRowLayout(entry.row, currency, view.labels, coordSys.width);
            const children: any[] = [
                {
                    type: 'text',
                    x: coordSys.x,
                    y,
                    silent: true,
                    style: {text: axisRowNameOnly(entry.row, t), rich, width: layout.nameWidth, overflow: 'truncate', ellipsis: '…', textAlign: 'left', textVerticalAlign: 'middle'},
                },
                {
                    type: 'text',
                    x: coordSys.x + coordSys.width,
                    y,
                    silent: true,
                    style: {
                        text: layout.net,
                        fill: signValueColor(entry.row.net, themeDark, scope),
                        fontFamily: CHART_FONT_FAMILY,
                        fontSize: MOBILE_NET_LABEL_FONT_SIZE,
                        fontWeight: 700,
                        textAlign: 'right',
                        textVerticalAlign: 'middle',
                    },
                },
            ];
            if (badge) {
                // Center-right: a fixed anchor, independent of the name's own length,
                // which gives way only to a net too long for the room after it.
                children.push({
                    type: 'text',
                    x: coordSys.x + layout.badgeX,
                    y,
                    silent: true,
                    style: {text: badge, rich, textAlign: 'left', textVerticalAlign: 'middle'},
                });
            }

            return {type: 'group', children};
        },
    };

    return [rowHighlightSeries, ...assetSeries, otherPositiveSeries, otherNegativeSeries, sectionDividerSeries, netLabelSeries, mobileRowTextSeries];
}
