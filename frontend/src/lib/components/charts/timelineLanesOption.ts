/**
 * timelineLanesOption — the ECharts option of the lane timeline (PF-T1, plan PF).
 *
 * Three series on one time axis: `segs` (custom: bands, texts, the life of a bond, the track where it is yours),
 * `ticks` (custom: one day each) and `marks` (scatter: a version, or a group of close versions with its count). «Today»
 * (the period's last day), the cursor and the period's band are the `markLine` and `markArea` of `segs`. Lanes of coupons
 * (`capsules`) add two: `flags`, the maturities over the capsules, each with its own tooltip, and `period`, the words of the
 * period under the plot.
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
import {echarts} from './echarts';

import {chartNeutrals, COUPON_CALENDAR_COLORS, PROFILE_TIMELINE_COLORS} from '$lib/theme/chartTheme';
import {toRgba} from '$lib/theme/colorAlpha';
import {expectedFill} from '$lib/theme/expectedTint';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

import {CHART_FONT_FAMILY} from './chartFont';
import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from './chartCoreHelpers';
import {axisLabelText, CAPSULE_HEIGHT, CAPSULE_WIDTH, dayMs, DAY_MS, markerLabel, type CapsuleSize, type LaneLayout, type LaneMark, type LaneSegment, type LaneTick, type MarkGroup, type TimelineLane, type TimelinePeriod, type TimelineTip, type TickTone, type ZoomWindow} from './timelineLanes';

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
    track: string;
    trackLine: string;
    trackOuter: string;
    period: string;
    periodLine: string;
    tickRing: string;
    capsuleSign: string;
    endTick: string;
    pastTick: string;
    todayPillText: string;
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
    /** The tint of an expected coupon. */
    expected: string;
    notRecorded: string;
    tooltip: {background: string; border: string; text: string; muted: string};
}

/** The colours of the chart in a theme, read on `scope` (the chart's own element). */
export function resolveTimelineColors(dark: boolean, scope?: Element | null): TimelineColors {
    const neutrals = chartNeutrals(dark, scope);
    const coupon = themed(COUPON_CALENDAR_COLORS.coupon, dark);
    return {
        ...neutrals.timeline,
        source: themed(PROFILE_TIMELINE_COLORS.source, dark),
        hand: themed(PROFILE_TIMELINE_COLORS.hand, dark),
        before: themed(PROFILE_TIMELINE_COLORS.before, dark),
        selectedFill: themed(PROFILE_TIMELINE_COLORS.selectedBand.fill, dark),
        selectedStroke: themed(PROFILE_TIMELINE_COLORS.selectedBand.stroke, dark),
        cursor: themed(PROFILE_TIMELINE_COLORS.cursor, dark),
        coupon,
        expected: expectedFill(coupon, neutrals.timeline.tickRing),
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

/** The ticks of every lane, the maturities first: their poles stand behind the capsules, whatever the caller's order (GR-D17). */
function tickData(lanes: readonly TimelineLane[]): TickDatum[] {
    const ticks = lanes.flatMap((lane, index) => (lane.ticks ?? []).map((tick) => ({value: [index, dayMs(tick.day)] as [number, number], tick, tip: tick.tip})));
    return [...ticks.filter(({tick}) => tick.tone === 'end'), ...ticks.filter(({tick}) => tick.tone !== 'end')];
}

// ---------------------------------------------------------------------------------------------------------------------
// Capsules
// ---------------------------------------------------------------------------------------------------------------------

/** The track: its height, and the edge of it and of the line of the bond's life. */
const TRACK_HEIGHT = 14;
const TRACK_EDGE_PX = 1.6;
/** Above the lane's middle: the top of the maturity's pole; below it, its foot. */
const POLE_TOP_PX = 21;
const POLE_FOOT_PX = 13;
/** The height of a tick's click area, and of the band behind a chosen one. */
const TARGET_HEIGHT = 32;

/** The fill and the edge of a capsule: full = it happened, a tint with an edge = expected, dashed = its amount is not fixed. */
function capsuleStyle(tone: TickTone, colors: TimelineColors, width: number): {fill: string; stroke: string; lineWidth: number; lineDash?: number[]} {
    const wide = width >= CAPSULE_WIDTH;
    // The thinnest ones take a hairline, or their edges would fill the air between them.
    const edge = (px: number) => (wide ? px : width < 6 ? 1 : 1.5);
    if (tone === 'expected') return {fill: colors.expected, stroke: colors.coupon, lineWidth: edge(2)};
    if (tone === 'unknown') return {fill: colors.tickRing, stroke: colors.coupon, lineWidth: edge(1.8), lineDash: wide ? [3, 2] : [2, 2]};
    return {fill: tone === 'notRecorded' ? colors.notRecorded : tone === 'past' ? colors.pastTick : colors.coupon, stroke: colors.tickRing, lineWidth: wide ? 1.8 : 1};
}

/** The sign inside a wide capsule; a coupon the issuer paid has none. The check is a line, so no font has to hold it. */
function capsuleSign(tone: TickTone, x: number, y: number, colors: TimelineColors): Record<string, unknown>[] {
    const word = (text: string, fill: string) => [{type: 'text', silent: true, style: {x, y, text, fill, font: `800 12px ${CHART_FONT_FAMILY}`, align: 'center', verticalAlign: 'middle'}}];
    if (tone === 'notRecorded') return word('!', colors.capsuleSign);
    if (tone === 'unknown') return word('?', colors.coupon);
    if (tone === 'expected') return [{type: 'circle', silent: true, shape: {cx: x, cy: y, r: 2.6}, style: {fill: colors.coupon}}];
    if (tone !== 'collected') return [];
    const check = [
        [x - 4, y],
        [x - 1.2, y + 2.8],
        [x + 4, y - 3],
    ];
    return [{type: 'polyline', silent: true, shape: {points: check}, style: {fill: null, stroke: colors.capsuleSign, lineWidth: 2, lineCap: 'round', lineJoin: 'round'}}];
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
    /** Lanes of coupons: how wide each lane's capsules are at this zoom. Absent: the lanes have none. */
    capsules?: readonly CapsuleSize[];
    /** The words of the period, and where they start on the plot. */
    periodLabel?: {text: string; left: number} | null;
}

/** The padding of the pill of «today», up and down, then at its sides. */
export const TODAY_PILL_PADDING: [number, number] = [3, 7];
/** The font of the words under the plot, as they are measured. */
export const UNDER_PLOT_FONT = `600 11px ${CHART_FONT_FAMILY}`;

type Rect = {x: number; y: number; width: number; height: number};

/** Builds the whole option. Pure. */
export function buildTimelineLanesOption(input: TimelineOptionInput) {
    const {lanes, colors, layout, selected, today, period, cursor, capsules, periodLabel} = input;
    const periodBand = input.periodBand ?? true;
    const startMs = dayMs(input.start);
    const endMs = dayMs(input.end);
    const withYear = endMs - startMs > 366 * DAY_MS;
    const chosen = new Set(selected);
    const segs = segmentData(lanes);
    const ticks = tickData(lanes);
    const toDay = period?.to ?? today;
    const font = CHART_FONT_FAMILY;

    const clip = (rect: Rect, params: {coordSys: Rect}, spare: number = 0): Rect | null => echarts.graphic.clipRectByRect(rect, {x: params.coordSys.x - spare, y: params.coordSys.y, width: params.coordSys.width + 2 * spare, height: params.coordSys.height}) as Rect | null;

    const segmentColour = (seg: LaneSegment) => (seg.kind === 'text' ? (seg.on ? colors.textSegmentOn : colors.textSegment) : seg.on ? colors.textSegmentOn : colors.thinSegment);

    /** The track, or the line of a bond's life: cut a little outside the plot, so the plot's edge cuts it straight and no end is rounded there. */
    const trackItem = (kind: 'life' | 'held', from: number, to: number, y: number, params: {coordSys: Rect}) => {
        const rect = clip({x: from, y: y - TRACK_HEIGHT / 2, width: to - from, height: TRACK_HEIGHT}, params, TRACK_HEIGHT);
        if (!rect) return undefined;
        if (kind === 'life') return {type: 'line', shape: {x1: rect.x, y1: y, x2: rect.x + rect.width, y2: y}, style: {stroke: colors.trackOuter, lineWidth: TRACK_EDGE_PX, lineDash: [3, 3]}};
        return {type: 'rect', shape: {...rect, r: Math.min(TRACK_HEIGHT / 2, rect.width / 2)}, style: {fill: colors.track, stroke: colors.trackLine, lineWidth: TRACK_EDGE_PX}};
    };

    const segmentItem = (params: any, api: any) => {
        const datum = segs[params.dataIndex];
        const {seg} = datum;
        const lane = api.value(0);
        const from = api.coord([api.value(1), lane]);
        const to = api.coord([api.value(2), lane]);
        const yc = from[1] + layout.laneOffset;
        if (seg.kind === 'life' || seg.kind === 'held') {
            const item = trackItem(seg.kind, from[0], to[0], yc, params);
            return item && {type: 'group', children: [item]};
        }
        const height = seg.kind === 'text' ? 24 : 6;
        const rect = clip({x: from[0], y: yc - height / 2, width: to[0] - from[0], height}, params);
        if (!rect) return undefined;
        const radius = seg.kind === 'text' ? 6 : height / 2;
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

    /** Where a tick stands, or `null` when its day is out of the window. */
    const tickPlace = (params: any, api: any): {x: number; y: number} | null => {
        const [x, laneY] = api.coord([api.value(1), api.value(0)]);
        return x < params.coordSys.x - 1 || x > params.coordSys.x + params.coordSys.width + 1 ? null : {x, y: laneY + layout.laneOffset};
    };

    const tickItem = (params: any, api: any) => {
        const {tick, value} = ticks[params.dataIndex];
        const place = tickPlace(params, api);
        if (!place) return undefined;
        const {x, y} = place;
        const cursor = tick.id ? 'pointer' : 'default';
        if (tick.tone === 'end') return {type: 'group', children: [{type: 'line', cursor, shape: {x1: x, y1: y - POLE_TOP_PX, x2: x, y2: y + POLE_FOOT_PX}, style: {stroke: colors.endTick, lineWidth: 2.8}}]};
        const {width, reach} = capsules?.[value[0]] ?? {width: CAPSULE_WIDTH, reach: CAPSULE_WIDTH};
        const box = (boxWidth: number, height: number, r: number) => ({x: x - boxWidth / 2, y: y - height / 2, width: boxWidth, height, r});
        // the click area, invisible: wider than the sign, never over the neighbour's
        const children: Record<string, unknown>[] = [{type: 'rect', cursor, shape: box(reach, TARGET_HEIGHT, 0), style: {fill: toRgba(colors.tickRing, 0)}}];
        if (tick.id !== null && chosen.has(tick.id)) {
            // the band behind the chosen tick: the look of the chosen lot of the lots Gantt
            children.push({type: 'rect', cursor, shape: box(Math.max(14, width + 8), TARGET_HEIGHT, 5), style: {fill: colors.selectedFill, stroke: colors.selectedStroke, lineWidth: 1.5}});
        }
        if (tick.tone === 'pre') children.push({type: 'circle', cursor, shape: {cx: x, cy: y, r: 3}, style: {fill: colors.pastTick, stroke: colors.tickRing, lineWidth: 1}});
        else {
            const wide = width >= CAPSULE_WIDTH;
            const style = capsuleStyle(tick.tone, colors, width);
            // An edge in the coupon's colour is drawn inside, so the air to the next capsule stays whole; the card's ring stands outside.
            const inset = style.stroke === colors.coupon ? style.lineWidth : 0;
            children.push({type: 'rect', cursor, shape: box(width - inset, CAPSULE_HEIGHT - inset, wide ? 9 : Math.min(3, width / 2)), style});
            if (wide) children.push(...capsuleSign(tick.tone, x, y, colors));
        }
        return {type: 'group', children};
    };

    /** The maturity's flag, over the capsule of the last coupon, which falls on the same day. */
    const flags = ticks.filter(({tick}) => tick.tone === 'end').map(({value, tip}) => ({value, tip}));
    const flagItem = (params: any, api: any) => {
        const place = tickPlace(params, api);
        if (!place) return undefined;
        const {x, y} = place;
        const top = y - POLE_TOP_PX;
        const points = [
            [x, top],
            [x + 10, top + 4],
            [x, top + 8],
        ];
        return {type: 'group', children: [{type: 'polygon', cursor: 'default', shape: {points}, style: {fill: colors.endTick}}]};
    };

    const periodWords = periodLabel
        ? [
              {
                  id: 'period',
                  type: 'custom',
                  silent: true,
                  clip: false,
                  data: [[startMs, 0]],
                  renderItem: (params: any) => ({
                      type: 'text',
                      silent: true,
                      style: {x: params.coordSys.x + periodLabel.left, y: params.coordSys.y + params.coordSys.height + 12, text: periodLabel.text, fill: colors.todayLabel, font: UNDER_PLOT_FONT, align: 'left', verticalAlign: 'middle'},
                  }),
              },
          ]
        : [];
    const capsuleSeries = capsules ? [{id: 'flags', type: 'custom', encode: {x: 1, y: 0}, data: flags, clip: false, renderItem: flagItem}, ...periodWords] : [];

    const todayLook = capsules ? {color: colors.todayPillText, backgroundColor: colors.todayLabel, borderRadius: 8, padding: TODAY_PILL_PADDING, distance: 3} : {color: colors.todayLabel};
    const periodStyle = capsules ? {color: colors.period, borderColor: colors.periodLine, borderWidth: 1, borderType: [3, 3]} : {color: colors.periodBand};
    const periodArea = period && periodBand ? {markArea: {silent: true, animation: false, itemStyle: periodStyle, data: [[{xAxis: dayMs(period.from)}, {xAxis: dayMs(period.to)}]]}} : {};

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
                        {xAxis: dayMs(toDay), lineStyle: {type: 'dashed', color: colors.todayLine, width: 2}, label: {show: true, formatter: markerLabel(toDay, today, input.todayWord, input.formatDay), position: 'end', fontSize: 11, fontWeight: 600, ...todayLook}},
                        ...(cursor ? [{xAxis: dayMs(cursor), lineStyle: {type: 'solid', color: colors.cursor, width: 1.5}, label: {show: false}}] : []),
                    ],
                },
                renderItem: segmentItem,
            },
            // A capsule on the edge of the plot is drawn whole: `tickItem` leaves out the ones past it.
            {id: 'ticks', type: 'custom', encode: {x: 1, y: 0}, data: ticks, clip: !capsules, renderItem: tickItem},
            ...capsuleSeries,
            {id: 'marks', type: 'scatter', z: 5, cursor: 'pointer', emphasis: {scale: 1.3}, symbolOffset: [0, layout.laneOffset], data: markData(input.markGroups, cursor, colors, input.formatDay)},
        ],
    };
}
