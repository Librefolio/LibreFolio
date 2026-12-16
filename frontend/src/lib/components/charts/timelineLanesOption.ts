/**
 * timelineLanesOption — the ECharts option of the lane timeline (PF-T1, plan PF).
 *
 * Three series on one time axis: `segs` (custom: bands, texts, the life of a bond, the stretch where it is yours),
 * `ticks` (custom: one day each) and `marks` (scatter: a version, or a group of close versions with its count). «Today»
 * (the period's last day), the cursor and the period's band are the `markLine` and `markArea` of `segs`.
 *
 * - **Colours**: `resolveTimelineColors` reads them at each draw, from the tables of `theme/chartTheme.ts`
 *   (`chartNeutrals().timeline`, `PROFILE_TIMELINE_COLORS`, `COUPON_CALENDAR_COLORS`): nothing is kept between two draws,
 *   so a theme switch or a Designer Lab edit is a new option, never a cached one. No colour is written here.
 * - **Behaviour**: the shared helpers — the scroll-safe inside zoom (wheel = zoom, drag = pan; two fingers on a phone, by
 *   `attachDataZoomTouchPan` in the component), the shared tooltip box, the chart font.
 * - **Money**: the lanes carry text the caller has already written; a personal amount in it is masked by the caller
 *   (`src/lib/utils/privacy`). This module formats no amount.
 *
 * The builder is pure: same input, same option.
 *
 * @module lib/components/charts/timelineLanesOption
 */
import * as echarts from 'echarts';

import {chartNeutrals, COUPON_CALENDAR_COLORS, PROFILE_TIMELINE_COLORS} from '$lib/theme/chartTheme';
import {toRgba} from '$lib/theme/colorAlpha';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

import {CHART_FONT_FAMILY} from './chartFont';
import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from './chartCoreHelpers';
import {axisLabelText, dayMs, DAY_MS, markerLabel, type LaneLayout, type LaneMark, type LaneSegment, type LaneTick, type MarkGroup, type TimelineLane, type TimelinePeriod, type TimelineTip, type ZoomWindow} from './timelineLanes';

// ---------------------------------------------------------------------------------------------------------------------
// Colours
// ---------------------------------------------------------------------------------------------------------------------

/** Every colour the chart draws, read for one draw. */
export interface TimelineColors {
    axisLine: string;
    axisLabel: string;
    laneLabel: string;
    laneLabelBackground: string;
    todayLine: string;
    todayLabel: string;
    periodBand: string;
    textSegment: string;
    textSegmentBorder: string;
    textSegmentOn: string;
    thinSegment: string;
    segmentText: string;
    lifeLine: string;
    heldSegment: string;
    tickRing: string;
    hollowTick: string;
    endTick: string;
    pastTick: string;
    preTick: string;
    unknownTick: string;
    markRing: string;
    markSelectedRing: string;
    groupFill: string;
    groupBorder: string;
    groupText: string;
    source: string;
    hand: string;
    before: string;
    selectedFill: string;
    selectedStroke: string;
    cursor: string;
    coupon: string;
    notRecorded: string;
    tooltip: {background: string; border: string; text: string; muted: string};
}

/** The colours of the chart in a theme, read on `scope` (the chart's own element). */
export function resolveTimelineColors(dark: boolean, scope?: Element | null): TimelineColors {
    const neutrals = chartNeutrals(dark, scope);
    return {
        ...neutrals.timeline,
        source: themed(PROFILE_TIMELINE_COLORS.source, dark),
        hand: themed(PROFILE_TIMELINE_COLORS.hand, dark),
        before: themed(PROFILE_TIMELINE_COLORS.before, dark),
        selectedFill: themed(PROFILE_TIMELINE_COLORS.selectedBand.fill, dark),
        selectedStroke: themed(PROFILE_TIMELINE_COLORS.selectedBand.stroke, dark),
        cursor: themed(PROFILE_TIMELINE_COLORS.cursor, dark),
        coupon: themed(COUPON_CALENDAR_COLORS.coupon, dark),
        notRecorded: themed(COUPON_CALENDAR_COLORS.notRecorded, dark),
        tooltip: neutrals.tooltip.box,
    };
}

// ---------------------------------------------------------------------------------------------------------------------
// Tooltip
// ---------------------------------------------------------------------------------------------------------------------

/** The HTML of a tooltip: everything the lanes carry is escaped. */
export function tipHtml(tip: TimelineTip | undefined, colors: Pick<TimelineColors, 'tooltip'>): string {
    if (!tip) return '';
    const muted = colors.tooltip.muted;
    // Parts are joined, never interpolated whole: every text of the lanes reaches the markup through escapeHtml, in place.
    const parts = [`<div style="font-weight:600">${escapeHtml(tip.title)}</div>`];
    for (const [label, value] of tip.rows ?? []) {
        parts.push(`<div style="display:flex;justify-content:space-between;gap:12px"><span style="color:${muted}">${escapeHtml(label)}</span><span>${escapeHtml(value)}</span></div>`);
    }
    if (tip.note) parts.push(`<div style="margin-top:4px;color:${muted}">${escapeHtml(tip.note)}</div>`);
    return parts.join('');
}

// ---------------------------------------------------------------------------------------------------------------------
// Series data
// ---------------------------------------------------------------------------------------------------------------------

/** A datum of `segs`: `[lane, fromMs, toMs]`. */
interface SegmentDatum {
    value: [number, number, number];
    seg: LaneSegment;
    tip?: TimelineTip;
}

/** A datum of `ticks`: `[lane, ms]`. */
interface TickDatum {
    value: [number, number];
    tick: LaneTick;
    tip?: TimelineTip;
}

function segmentData(lanes: readonly TimelineLane[]): SegmentDatum[] {
    return lanes.flatMap((lane, index) => (lane.segments ?? []).map((seg) => ({value: [index, dayMs(seg.from), dayMs(seg.to)] as [number, number, number], seg, tip: seg.tip})));
}

function tickData(lanes: readonly TimelineLane[]): TickDatum[] {
    return lanes.flatMap((lane, index) => (lane.ticks ?? []).map((tick) => ({value: [index, dayMs(tick.day)] as [number, number], tick, tip: tick.tip})));
}

/** The scatter data of the marks: one symbol per version, or one rounded box with a count per group. */
export function markData(groups: readonly MarkGroup[], cursor: string | undefined, colors: TimelineColors, formatDay: (day: string) => string): Record<string, unknown>[] {
    const who = (mark: LaneMark) => (mark.who === 'source' ? colors.source : mark.who === 'hand' ? colors.hand : colors.before);
    return groups.map(({lane, marks}) => {
        if (marks.length > 1) {
            const first = dayMs(marks[0].day);
            const last = dayMs(marks[marks.length - 1].day);
            const chosen = marks.some((mark) => mark.day === cursor);
            return {
                value: [(first + last) / 2, lane],
                group: marks,
                symbol: 'roundRect',
                symbolSize: [24, 18],
                itemStyle: {color: colors.groupFill, borderColor: chosen ? colors.selectedStroke : colors.groupBorder, borderWidth: chosen ? 2 : 1},
                label: {show: true, formatter: String(marks.length), color: colors.groupText, fontSize: 10, fontWeight: 700},
                tip: {title: `${formatDay(marks[0].day)} – ${formatDay(marks[marks.length - 1].day)}`, rows: marks.map((mark) => [formatDay(mark.day), mark.tip?.title ?? ''] as const)},
            };
        }
        const mark = marks[0];
        const chosen = mark.day === cursor;
        return {
            value: [dayMs(mark.day), lane],
            mark,
            symbol: mark.who === 'source' ? 'circle' : 'diamond',
            symbolSize: mark.who === 'source' ? (chosen ? 16 : 13) : chosen ? 19 : 15,
            itemStyle: {color: who(mark), borderColor: chosen ? colors.markSelectedRing : colors.markRing, borderWidth: chosen ? 3 : 2},
            tip: mark.tip,
        };
    });
}

// ---------------------------------------------------------------------------------------------------------------------
// The option
// ---------------------------------------------------------------------------------------------------------------------

export interface TimelineOptionInput {
    lanes: readonly TimelineLane[];
    start: string;
    end: string;
    today: string;
    /** The word on the mark when the period ends today. */
    todayWord: string;
    period?: TimelinePeriod;
    /** Draws the period's band (default); `false` keeps the mark on its last day and no band (a card whose axis is the period). */
    periodBand?: boolean;
    cursor?: string;
    selected: readonly string[];
    window: ZoomWindow;
    layout: LaneLayout;
    colors: TimelineColors;
    monthNames: readonly string[];
    /** A day, written for a person, in the interface language. */
    formatDay: (day: string) => string;
    /** The narrowest window, in days. */
    minSpanDays: number;
    /** The marks, grouped for the zoom the chart is at. */
    markGroups: readonly MarkGroup[];
}

type Rect = {x: number; y: number; width: number; height: number};

/** Builds the whole option. Pure. */
export function buildTimelineLanesOption(input: TimelineOptionInput) {
    const {lanes, colors, layout, selected, today, period, cursor} = input;
    const periodBand = input.periodBand ?? true;
    const startMs = dayMs(input.start);
    const endMs = dayMs(input.end);
    const withYear = endMs - startMs > 366 * DAY_MS;
    const chosen = new Set(selected);
    const segs = segmentData(lanes);
    const ticks = tickData(lanes);
    const toDay = period?.to ?? today;
    const font = CHART_FONT_FAMILY;

    const clip = (rect: Rect, params: {coordSys: Rect}): Rect | null => echarts.graphic.clipRectByRect(rect, {x: params.coordSys.x, y: params.coordSys.y, width: params.coordSys.width, height: params.coordSys.height}) as Rect | null;

    const segmentColour = (seg: LaneSegment) => (seg.kind === 'text' ? (seg.on ? colors.textSegmentOn : colors.textSegment) : seg.kind === 'life' ? colors.lifeLine : seg.kind === 'held' ? colors.heldSegment : seg.on ? colors.textSegmentOn : colors.thinSegment);

    const segmentItem = (params: any, api: any) => {
        const datum = segs[params.dataIndex];
        const {seg} = datum;
        const lane = api.value(0);
        const from = api.coord([api.value(1), lane]);
        const to = api.coord([api.value(2), lane]);
        const yc = from[1] + layout.laneOffset;
        const height = seg.kind === 'text' ? 24 : seg.kind === 'life' ? 2 : seg.kind === 'held' ? 8 : 6;
        const rect = clip({x: from[0], y: yc - height / 2, width: to[0] - from[0], height}, params);
        if (!rect) return undefined;
        const radius = seg.kind === 'text' ? 6 : seg.kind === 'held' ? 3 : height / 2;
        const children: Record<string, unknown>[] = [
            {
                type: 'rect',
                shape: {...rect, r: radius},
                style: {fill: segmentColour(seg), stroke: seg.kind === 'text' ? (seg.on ? colors.selectedStroke : colors.textSegmentBorder) : seg.kind === 'thin' && seg.on ? colors.selectedStroke : null, lineWidth: 1},
            },
        ];
        if (seg.kind === 'text' && seg.text && rect.width > 40) {
            children.push({type: 'text', silent: true, style: {text: seg.text, x: rect.x + (rect.x > from[0] ? 8 : 14), y: yc, verticalAlign: 'middle', fill: colors.segmentText, font: `11px ${font}`, width: rect.width - 22, overflow: 'truncate', ellipsis: '…'}});
        }
        return {type: 'group', children};
    };

    const tickItem = (params: any, api: any) => {
        const {tick} = ticks[params.dataIndex];
        const point = api.coord([api.value(1), api.value(0)]);
        const yc = point[1] + layout.laneOffset;
        if (point[0] < params.coordSys.x - 1 || point[0] > params.coordSys.x + params.coordSys.width + 1) return undefined;
        const isChosen = tick.id !== null && chosen.has(tick.id);
        const hollow = tick.tone === 'expected';
        let [width, height] = tick.tone === 'end' ? [3, 28] : tick.tone === 'pre' ? [2, 10] : tick.tone === 'unknown' ? [2, 18] : hollow ? [6, 18] : [3, 18];
        if (tick.big) [width, height] = [hollow ? 8 : 5, 28];
        if (isChosen) [width, height] = [Math.max(width, 4), 28];
        const fill = tick.tone === 'end' ? colors.endTick : tick.tone === 'past' ? colors.pastTick : tick.tone === 'pre' ? colors.preTick : tick.tone === 'notRecorded' ? colors.notRecorded : tick.tone === 'collected' ? colors.coupon : null;
        const children: Record<string, unknown>[] = [
            // the band behind the chosen tick: the look of the chosen lot of the lots Gantt; invisible otherwise, so the target is wider than the tick
            {type: 'rect', cursor: tick.id ? 'pointer' : 'default', shape: {x: point[0] - 7, y: yc - 16, width: 14, height: 32, r: 3}, style: isChosen ? {fill: colors.selectedFill, stroke: colors.selectedStroke, lineWidth: 1.5} : {fill: toRgba(colors.tickRing, 0)}},
        ];
        // full = it happened; hollow with the coupon colour as its edge = expected; dashed = still to be fixed
        children.push(
            hollow
                ? {type: 'rect', shape: {x: point[0] - width / 2, y: yc - height / 2, width, height, r: 1}, style: {fill: colors.hollowTick, stroke: colors.coupon, lineWidth: 1.5}}
                : fill
                  ? {type: 'rect', shape: {x: point[0] - width / 2, y: yc - height / 2, width, height, r: 1}, style: {fill, stroke: colors.tickRing, lineWidth: 1}}
                  : {type: 'line', shape: {x1: point[0], y1: yc - height / 2, x2: point[0], y2: yc + height / 2}, style: {stroke: colors.unknownTick, lineWidth: isChosen ? 3 : 2, lineDash: [2, 3]}},
        );
        return {type: 'group', children};
    };

    const periodArea = period && periodBand ? {markArea: {silent: true, animation: false, itemStyle: {color: colors.periodBand}, data: [[{xAxis: dayMs(period.from)}, {xAxis: dayMs(period.to)}]]}} : {};

    return {
        animation: false,
        useUTC: true,
        textStyle: {fontFamily: font},
        grid: {left: layout.gridLeft, right: layout.gridRight, top: layout.gridTop, bottom: layout.gridBottom},
        tooltip: {
            trigger: 'item',
            confine: true,
            backgroundColor: colors.tooltip.background,
            borderColor: colors.tooltip.border,
            borderWidth: 1,
            padding: [8, 10],
            textStyle: {color: colors.tooltip.text, fontSize: 12, fontFamily: font},
            extraCssText: 'border-radius:8px;max-width:260px;white-space:normal',
            formatter: (params: {data?: {tip?: TimelineTip}}) => tipHtml(params?.data?.tip, colors),
        },
        xAxis: {
            type: 'time',
            position: 'top',
            min: startMs,
            max: endMs,
            minInterval: withYear ? 28 * DAY_MS : DAY_MS,
            axisLine: {lineStyle: {color: colors.axisLine}},
            axisTick: {lineStyle: {color: colors.axisLine}},
            splitLine: {show: false},
            axisLabel: {color: colors.axisLabel, fontSize: 11, hideOverlap: true, formatter: (value: number) => axisLabelText(value, input.monthNames, withYear)},
        },
        yAxis: {
            type: 'category',
            inverse: true,
            z: 3,
            data: lanes.map((lane) => lane.label),
            axisLine: {show: false},
            axisTick: {show: false},
            axisLabel: layout.nameAbove
                ? {inside: true, align: 'left', verticalAlign: 'bottom', margin: 0, padding: [1, 5, 1, 0], lineHeight: 14, backgroundColor: colors.laneLabelBackground, color: colors.laneLabel, fontSize: 11}
                : {color: colors.laneLabel, fontSize: 12, width: layout.gridLeft - 14, overflow: 'truncate'},
        },
        dataZoom: [
            {
                type: 'inside',
                xAxisIndex: [0],
                // `none`, not `filter`: a band that starts before the window must still be drawn, clipped
                filterMode: 'none',
                ...INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG,
                start: input.window.start,
                end: input.window.end,
                minValueSpan: input.minSpanDays * DAY_MS,
            },
        ],
        series: [
            {
                id: 'segs',
                type: 'custom',
                encode: {x: [1, 2], y: 0},
                data: segs,
                clip: true,
                ...periodArea,
                markLine: {
                    silent: true,
                    symbol: 'none',
                    animation: false,
                    data: [
                        {xAxis: dayMs(toDay), lineStyle: {type: 'dashed', color: colors.todayLine, width: 2}, label: {show: true, formatter: markerLabel(toDay, today, input.todayWord, input.formatDay), position: 'end', color: colors.todayLabel, fontSize: 11, fontWeight: 600}},
                        ...(cursor ? [{xAxis: dayMs(cursor), lineStyle: {type: 'solid', color: colors.cursor, width: 1.5}, label: {show: false}}] : []),
                    ],
                },
                renderItem: segmentItem,
            },
            {id: 'ticks', type: 'custom', encode: {x: 1, y: 0}, data: ticks, clip: true, renderItem: tickItem},
            {id: 'marks', type: 'scatter', z: 5, cursor: 'pointer', emphasis: {scale: 1.3}, symbolOffset: [0, layout.laneOffset], data: markData(input.markGroups, cursor, colors, input.formatDay)},
        ],
    };
}
