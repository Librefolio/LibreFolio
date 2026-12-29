/**
 * timelineLanesOption — the ECharts option of the lane timeline (PF-T1, plan PF).
 *
 * Three series on one time axis: `segs` (custom: bands, texts, the life of a bond, the track where it is yours),
 * `ticks` (custom: one day each) and `marks` (scatter: a version, or a group of close versions with its count). «Today»
 * (the period's last day) and the period's band are the `markLine` and `markArea` of `segs`. Lanes of coupons
 * (`capsules`) add two: `flags`, the maturities over the capsules, each with its own tooltip, and `period`, the words of the
 * period under the plot.
 *
 * Lanes of versions (GR-8) say who wrote each value by colour and by shape: a circle a source, a diamond a hand, a hollow one
 * the value from before the profile. A lane with a `rail` adds `rails`, under its coloured stretches, and `cursor`, the column
 * on the day chosen, behind everything; on a band with its value the band itself is the cursor, with an edge (GR-D44). `pill`
 * writes the day chosen over the plot, in the words of the caller (GR-D42).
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

import {chartNeutrals, COUPON_CALENDAR_COLORS, PROFILE_TIMELINE_COLORS, versionTint} from '$lib/theme/chartTheme';
import {toRgba} from '$lib/theme/colorAlpha';
import {expectedFill} from '$lib/theme/expectedTint';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

import {CHART_FONT_FAMILY} from './chartFont';
import {drawnText} from './drawnText';
import {INSIDE_DATA_ZOOM_SCROLL_SAFE_CONFIG} from './chartCoreHelpers';
import {clamp} from '$lib/utils/layout/dropdownPosition';

import {
    axisLabelText,
    CAPSULE_HEIGHT,
    CAPSULE_WIDTH,
    dayMs,
    DAY_MS,
    markerLabel,
    type CapsuleSize,
    type LaneLayout,
    type LaneMark,
    type LaneSegment,
    type LaneTick,
    type MarkGroup,
    type MarkWho,
    type TimelineLane,
    type TimelinePeriod,
    type TimelineTip,
    type TickTone,
    type ZoomWindow,
    dayPixel,
    msDay,
} from './timelineLanes';

// ---------------------------------------------------------------------------------------------------------------------
// Colours
// ---------------------------------------------------------------------------------------------------------------------

/** Every colour the chart draws, read for one draw. */
export interface TimelineColors {
    axisLine: string;
    rail: string;
    axisLabel: string;
    laneLabel: string;
    laneLabelBackground: string;
    todayLine: string;
    todayLabel: string;
    periodBand: string;
    textSegment: string;
    textSegmentBorder: string;
    textSegmentOn: string;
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
    groupFill: string;
    groupBorder: string;
    groupText: string;
    /** Who wrote a version: its mark, its band's tint, the words on that tint. */
    who: Record<MarkWho, {mark: string; tint: string; text: string}>;
    selectedFill: string;
    selectedStroke: string;
    cursor: string;
    cursorFill: string;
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
    const card = neutrals.timeline.markRing;
    const version = (who: MarkWho) => ({mark: themed(PROFILE_TIMELINE_COLORS[who], dark), tint: versionTint(who, dark, card), text: themed(PROFILE_TIMELINE_COLORS[`${who}Text`], dark)});
    return {
        ...neutrals.timeline,
        who: {source: version('source'), hand: version('hand'), before: version('before')},
        selectedFill: themed(PROFILE_TIMELINE_COLORS.selectedBand.fill, dark),
        selectedStroke: themed(PROFILE_TIMELINE_COLORS.selectedBand.stroke, dark),
        cursor: themed(PROFILE_TIMELINE_COLORS.cursor, dark),
        cursorFill: versionTint('source', dark, card),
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
    const word = (text: string, fill: string) => [drawnText({x, y, text, fill, font: `800 12px ${CHART_FONT_FAMILY}`, align: 'center', verticalAlign: 'middle'}, {silent: true})];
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

/** The mark of a version: its shape says who wrote it before its colour does. Smaller inside a band; hollow for a value from before the profile. */
function markLook(who: MarkWho, inBand: boolean, colors: TimelineColors): Record<string, unknown> {
    if (who === 'before') return {symbol: 'diamond', symbolSize: 12, itemStyle: {color: colors.markRing, borderColor: colors.who.before.mark, borderWidth: 2}};
    const size = who === 'source' ? (inBand ? 10 : 13) : inBand ? 12 : 16;
    return {symbol: who === 'source' ? 'circle' : 'diamond', symbolSize: size, itemStyle: {color: colors.who[who].mark, borderColor: colors.markRing, borderWidth: inBand ? 1.5 : 2}};
}

/** The scatter data of the marks: one symbol per version, or one rounded box with a count per group. */
export function markData(groups: readonly MarkGroup[], lanes: readonly TimelineLane[], cursor: string | undefined, colors: TimelineColors, layout: LaneLayout, formatDay: (day: string) => string): Record<string, unknown>[] {
    // The day in the words of the mark's own tooltip: a value from before the profile has none to say
    const dayOf = (mark: LaneMark) => mark.tip?.title ?? formatDay(mark.day);
    return groups.map(({lane, marks, shift}) => {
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
                tip: {title: `${dayOf(marks[0])} – ${dayOf(marks[marks.length - 1])}`, rows: marks.map((mark) => [dayOf(mark), mark.tip?.rows?.[0]?.[1] ?? ''] as const)},
            };
        }
        const mark = marks[0];
        return {value: [dayMs(mark.day), lane], mark, symbolOffset: [shift, layout.laneOffset], ...markLook(mark.who, !lanes[lane].rail, colors), tip: mark.tip};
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
    /** What the pill over the chosen day says, already written; no pill without it. */
    cursorLabel?: string;
    /** The width of the plot, in pixels: with it, a date of the axis the pill would half cover is left out. */
    plotWidth?: number;
    /** How wide a text is, in a font: a value and a name are written where they fit. */
    measure: (text: string, font: string) => number;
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

// The words of a version's band, and of the pill
const VALUE_FONT = `800 11px ${CHART_FONT_FAMILY}`;
const TEXT_FONT = `11px ${CHART_FONT_FAMILY}`;
const WHO_FONT = `700 10px ${CHART_FONT_FAMILY}`;
const PILL_FONT = `800 10px ${CHART_FONT_FAMILY}`;

/** The line along the top of a version's band. */
const BAND_LINE_PX = 2.5;
/** A version's band: where its text starts, after the mark, or where its start is out of sight; the air at its end; the least room a shortened text is worth. */
const BAND_TEXT_PX = 23;
const BAND_CUT_TEXT_PX = 8;
const BAND_END_PX = 6;
const WHO_AIR_PX = 8;
const SHORT_TEXT_PX = 40;
/** The air between the line of «today» and words moved after it. */
const TODAY_AIR_PX = 6;
/** The rail and its coloured stretches. */
const RAIL_PX = 3;
const STRETCH_PX = 3.5;
/** The column of the cursor: its width, and how far it goes past the middle of the last lane. */
const COLUMN_WIDTH = 22;
const COLUMN_FOOT_PX = 16;
/** The dates of the axis, and the air one keeps from the pill. */
const AXIS_FONT = `11px ${CHART_FONT_FAMILY}`;
const AXIS_AIR_PX = 3;
const PILL_HEIGHT = 16;
const PILL_SIDE_PX = 8;
/** The air between the plot and the pill over it: the column starts there too. */
const PILL_AIR_PX = 2;

type Rect = {x: number; y: number; width: number; height: number};

/** Builds the whole option. Pure. */
export function buildTimelineLanesOption(input: TimelineOptionInput) {
    const {lanes, colors, layout, selected, today, period, cursor, cursorLabel, capsules, periodLabel, measure} = input;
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

    /** The track, or the line of a bond's life: cut a little outside the plot, so the plot's edge cuts it straight and no end is rounded there. */
    const trackItem = (kind: 'life' | 'held', from: number, to: number, y: number, params: {coordSys: Rect}) => {
        const rect = clip({x: from, y: y - TRACK_HEIGHT / 2, width: to - from, height: TRACK_HEIGHT}, params, TRACK_HEIGHT);
        if (!rect) return undefined;
        if (kind === 'life') return {type: 'line', shape: {x1: rect.x, y1: y, x2: rect.x + rect.width, y2: y}, style: {stroke: colors.trackOuter, lineWidth: TRACK_EDGE_PX, lineDash: [3, 3]}};
        return {type: 'rect', shape: {...rect, r: Math.min(TRACK_HEIGHT / 2, rect.width / 2)}, style: {fill: colors.track, stroke: colors.trackLine, lineWidth: TRACK_EDGE_PX}};
    };

    /** A version's band, `rect` its visible part: the tint of who wrote it, its value, and the writer's name where all three fit. */
    const versionItems = (seg: LaneSegment, who: MarkWho, rect: Rect, cut: boolean, y: number): Record<string, unknown>[] => {
        const {mark, tint, text: whoColour} = colors.who[who];
        const dashed = who === 'before';
        const edge = seg.on || dashed ? {stroke: mark, lineWidth: seg.on ? 1.5 : 1, ...(dashed ? {lineDash: [3, 2]} : {})} : {};
        const items: Record<string, unknown>[] = [{type: 'rect', shape: {...rect, r: 4}, style: {fill: tint, ...edge}}];
        if (!dashed) items.push({type: 'rect', silent: true, shape: {...rect, height: BAND_LINE_PX, r: [BAND_LINE_PX, BAND_LINE_PX, 0, 0]}, style: {fill: mark}});
        if (!seg.text) return items;
        const x = rect.x + (cut ? BAND_CUT_TEXT_PX : BAND_TEXT_PX);
        const end = rect.x + rect.width;
        const room = end - BAND_END_PX - x;
        const valueFont = seg.shorten ? TEXT_FONT : VALUE_FONT;
        const width = measure(seg.text, valueFont);
        const value = {text: seg.text, x, y, verticalAlign: 'middle', fill: dashed ? whoColour : colors.segmentText, font: valueFont};
        if (width > room) {
            if (seg.shorten && room >= SHORT_TEXT_PX) items.push(drawnText({...value, width: room, overflow: 'truncate', ellipsis: '…'}, {silent: true}));
            return items;
        }
        items.push(drawnText(value, {silent: true}));
        if (seg.whoName && x + width + WHO_AIR_PX + measure(seg.whoName, WHO_FONT) + WHO_AIR_PX <= end) {
            items.push(drawnText({text: seg.whoName, x: end - WHO_AIR_PX, y, align: 'right', verticalAlign: 'middle', fill: whoColour, font: WHO_FONT}, {silent: true}));
        }
        return items;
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
        const height = 24;
        const rect = clip({x: from[0], y: yc - height / 2, width: to[0] - from[0], height}, params);
        if (!rect) return undefined;
        if (seg.kind === 'thin') return {type: 'group', children: [{type: 'line', shape: {x1: rect.x, y1: yc, x2: rect.x + rect.width, y2: yc}, style: {stroke: seg.who ? colors.who[seg.who].mark : colors.rail, lineWidth: STRETCH_PX}}]};
        if (seg.who) return {type: 'group', children: versionItems(seg, seg.who, rect, rect.x > from[0], yc)};
        const children: Record<string, unknown>[] = [
            {
                type: 'rect',
                shape: {...rect, r: 6},
                style: {fill: seg.on ? colors.textSegmentOn : colors.textSegment, stroke: seg.on ? colors.selectedStroke : colors.textSegmentBorder, lineWidth: 1},
            },
        ];
        if (seg.text && rect.width > 40) {
            const start = rect.x + (rect.x > from[0] ? 8 : 14);
            // The line of «today» is drawn over the band: words it would cut start after it, where they fit whole.
            const afterToday = api.coord([dayMs(toDay), lane])[0] + TODAY_AIR_PX;
            const words = measure(seg.text, TEXT_FONT);
            const x = afterToday > start && afterToday - TODAY_AIR_PX < start + words && afterToday + words <= rect.x + rect.width - 8 ? afterToday : start;
            children.push(drawnText({text: seg.text, x, y: yc, verticalAlign: 'middle', fill: colors.segmentText, font: TEXT_FONT, width: rect.width - 22 - (x - start), overflow: 'truncate', ellipsis: '…'}, {silent: true}));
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
                  renderItem: (params: any) => drawnText({x: params.coordSys.x + periodLabel.left, y: params.coordSys.y + params.coordSys.height + 12, text: periodLabel.text, fill: colors.todayLabel, font: UNDER_PLOT_FONT, align: 'left', verticalAlign: 'middle'}, {silent: true}),
              },
          ]
        : [];
    const capsuleSeries = capsules ? [{id: 'flags', type: 'custom', encode: {x: 1, y: 0}, data: flags, clip: false, renderItem: flagItem}, ...periodWords] : [];

    // The rails of the lanes of versions, and the column on the day chosen, behind them
    const railData = lanes.flatMap((lane, index) => (lane.rail ? [{value: [index, startMs, endMs]}] : []));
    const railItem = (params: any, api: any) => {
        const [x1, laneY] = api.coord([api.value(1), api.value(0)]);
        const [x2] = api.coord([api.value(2), api.value(0)]);
        const y = laneY + layout.laneOffset;
        const rect = clip({x: x1, y, width: x2 - x1, height: 1}, params);
        return rect && {type: 'line', silent: true, shape: {x1: rect.x, y1: y, x2: rect.x + rect.width, y2: y}, style: {stroke: colors.rail, lineWidth: RAIL_PX, lineCap: 'round'}};
    };
    /** Where the day chosen falls, or `null` out of the window. */
    const cursorX = (params: any, api: any): number | null => {
        const [x] = api.coord([api.value(0), 0]);
        return x < params.coordSys.x - 1 || x > params.coordSys.x + params.coordSys.width + 1 ? null : x;
    };
    const cursorTop = layout.gridTop - PILL_AIR_PX;
    const columnItem = (params: any, api: any) => {
        const x = cursorX(params, api);
        if (x === null) return undefined;
        const [, lastY] = api.coord([api.value(0), lanes.length - 1]);
        const foot = lastY + layout.laneOffset + COLUMN_FOOT_PX;
        return {type: 'rect', silent: true, shape: {x: x - COLUMN_WIDTH / 2, y: cursorTop, width: COLUMN_WIDTH, height: foot - cursorTop, r: COLUMN_WIDTH / 2}, style: {fill: colors.cursorFill, stroke: colors.cursor, lineWidth: 1.2}};
    };
    const versionSeries =
        railData.length > 0
            ? [...(cursor ? [{id: 'cursor', type: 'custom', silent: true, clip: false, encode: {x: 0}, data: [{value: [dayMs(cursor), 0]}], renderItem: columnItem}] : []), {id: 'rails', type: 'custom', silent: true, clip: false, encode: {x: [1, 2], y: 0}, data: railData, renderItem: railItem}]
            : [];
    /** The pill over the sign of the day chosen: whole inside the chart, also at its two edges. */
    const pillShift = input.markGroups.find((group) => group.marks.length === 1 && group.marks[0].day === cursor)?.shift ?? 0;
    const pillPlace = (text: string, x: number, chartWidth: number) => {
        const width = measure(text, PILL_FONT) + 2 * PILL_SIDE_PX;
        return {left: clamp(x + pillShift - width / 2, 0, Math.max(0, chartWidth - width)), width};
    };
    const pillItem = (text: string) => (params: any, api: any) => {
        const x = cursorX(params, api);
        if (x === null) return undefined;
        const {left, width} = pillPlace(text, x, api.getWidth());
        const y = cursorTop - PILL_HEIGHT;
        return {
            type: 'group',
            silent: true,
            children: [
                {type: 'rect', silent: true, shape: {x: left, y, width, height: PILL_HEIGHT, r: PILL_HEIGHT / 2}, style: {fill: colors.cursor}},
                drawnText({text, x: left + width / 2, y: y + PILL_HEIGHT / 2, align: 'center', verticalAlign: 'middle', fill: colors.todayPillText, font: PILL_FONT}, {silent: true}),
            ],
        };
    };
    const pillSeries = cursor && cursorLabel ? [{id: 'pill', type: 'custom', silent: true, clip: false, z: 6, encode: {x: 0}, data: [{value: [dayMs(cursor), 0]}], renderItem: pillItem(cursorLabel)}] : [];

    /** The words of a date of the axis; none where the pill would cut them, its tick stays. */
    const axisWords = (value: number): string => {
        const words = axisLabelText(value, input.monthNames, withYear);
        if (!cursor || !cursorLabel || !input.plotWidth) return words;
        const pixel = dayPixel(startMs, endMs, input.window, input.plotWidth);
        const at = pixel(cursor);
        if (at < -1 || at > input.plotWidth + 1) return words;
        const pill = pillPlace(cursorLabel, layout.gridLeft + at, layout.gridLeft + input.plotWidth + layout.gridRight);
        const middle = layout.gridLeft + pixel(msDay(value));
        const half = measure(words, AXIS_FONT) / 2 + AXIS_AIR_PX;
        return middle + half > pill.left && middle - half < pill.left + pill.width ? '' : words;
    };

    /** The names stand clear of the column when the day chosen is the first of the axis. */
    const nameAir = railData.length > 0 ? 6 : 0;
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
            axisLabel: {color: colors.axisLabel, fontSize: 11, hideOverlap: true, formatter: axisWords},
        },
        yAxis: {
            type: 'category',
            inverse: true,
            // Over the line of «today» (a mark line, 5), which would cut a name written inside the plot
            z: layout.nameAbove ? 6 : 3,
            data: lanes.map((lane) => lane.label),
            axisLine: {show: false},
            axisTick: {show: false},
            axisLabel: layout.nameAbove
                ? {inside: true, align: 'left', verticalAlign: 'bottom', margin: 0, padding: [1, 5, 1, 0], lineHeight: 14, backgroundColor: colors.laneLabelBackground, color: colors.laneLabel, fontSize: 11}
                : {color: colors.laneLabel, fontSize: 12, width: layout.gridLeft - 14 - nameAir, overflow: 'truncate', ...(nameAir ? {margin: 8 + nameAir} : {})},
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
            ...versionSeries,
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
                    data: [{xAxis: dayMs(toDay), lineStyle: {type: 'dashed', color: colors.todayLine, width: 2}, label: {show: true, formatter: markerLabel(toDay, today, input.todayWord, input.formatDay), position: 'end', fontSize: 11, fontWeight: 600, ...todayLook}}],
                },
                renderItem: segmentItem,
            },
            // A capsule on the edge of the plot is drawn whole: `tickItem` leaves out the ones past it.
            {id: 'ticks', type: 'custom', encode: {x: 1, y: 0}, data: ticks, clip: !capsules, renderItem: tickItem},
            ...capsuleSeries,
            {id: 'marks', type: 'scatter', z: 5, itemStyle: {opacity: 1}, cursor: 'pointer', emphasis: {scale: 1.3}, symbolOffset: [0, layout.laneOffset], data: markData(input.markGroups, lanes, cursor, colors, layout, input.formatDay)},
            ...pillSeries,
        ],
    };
}
