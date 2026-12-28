/**
 * timelineLanes — the pure model of the lane timeline (PF-T1, plan PF).
 *
 * A generic time axis with lanes. A lane holds **segments** (from… to…: a band, a text, the life of a bond), **ticks** (one
 * day: a coupon) and **marks** (one version, with who wrote it). The component knows nothing of profiles or coupons: it
 * receives this model. The profile's classification card, the «history of a datum» window and the coupon calendar all
 * feed it.
 *
 * Everything the component decides without drawing lives here, so it is proved with no ECharts and no DOM
 * (`timelineLanes.test.ts`): which marks fuse into a «3», where a click on a group zooms to, how the window follows a
 * chosen tick, what the second click on a tick means, what the vertical mark on «to» says, how a lane is laid out on a
 * phone, what the axis calls a day, how wide a coupon's capsule is at this zoom, where a version's mark sits in its band.
 *
 * Days are `YYYY-MM-DD` strings, read as UTC midnights: the axis never depends on the machine's time zone.
 *
 * Not to be confused with the Trajectory theme's «time bar» (lot TJ-F2): that is a cursor to pick one day, this is a
 * chart of lanes.
 *
 * @module lib/components/charts/timelineLanes
 */
import {isoToUtcMs, utcMsToIso} from '$lib/utils/dateOnly';
import {clamp} from '$lib/utils/layout/dropdownPosition';

export const DAY_MS = 86_400_000;

/** The width at which a lane's name leaves the left of the chart and goes above the lane (the 640 px of the `sm` tier). */
const NARROW_WIDTH = 640;

/** Marks closer than this, in pixels, become one group. */
export const MARK_GROUP_GAP_PX = 18;

// ---------------------------------------------------------------------------------------------------------------------
// The model
// ---------------------------------------------------------------------------------------------------------------------

/** What a tooltip says: a title, rows of label and value, and a closing note. Already translated and formatted by the caller. */
export interface TimelineTip {
    title: string;
    rows?: readonly (readonly [string, string])[];
    note?: string;
}

/**
 * `thin`: a stretch of a lane's rail, in the colour of who wrote it; `text`: a band with its value written inside; `life`: the
 * line of a bond's life; `held`: the track — the stretch where the bond is yours or, in the profile, the bond's whole life,
 * from the first day of interest to the maturity (GR-D38).
 */
export type SegmentKind = 'thin' | 'text' | 'life' | 'held';

/** Who wrote a version: a source, a hand, or the value from before the profile. */
export type MarkWho = 'source' | 'hand' | 'before';

export interface LaneSegment {
    from: string;
    to: string;
    kind: SegmentKind;
    /** The text written inside a `text` band. */
    text?: string;
    /** Free text may be shortened to fit; anything else is written whole or left out: «0,1…» reads as another figure (GR-D45). */
    shorten?: boolean;
    /** Who wrote the value: the colour of the band, or of the stretch. A band without it is a neutral one (the coupons' plan). */
    who?: MarkWho;
    /** The name of who wrote it, at the band's right where there is room. */
    whoName?: string;
    /** The band holding the chosen day. */
    on?: boolean;
    tip?: TimelineTip;
}

/**
 * How a tick looks. Five are capsules: `collected` full with a check, `expected` a tint with an edge and a dot, `unknown`
 * dashed with «?» (its amount still to be fixed), `notRecorded` in the warning colour with «!», `past` muted (paid by the
 * issuer, in the profile). `pre`, a day the bond was not yours, is a dot; `end`, the maturity, a flag.
 */
export type TickTone = 'collected' | 'expected' | 'unknown' | 'notRecorded' | 'past' | 'pre' | 'end';

export interface LaneTick {
    /** What a click reports; `null` for a tick that cannot be chosen (the maturity, a day the bond was not yours). */
    id: string | null;
    day: string;
    tone: TickTone;
    tip?: TimelineTip;
}

export interface LaneMark {
    day: string;
    who: MarkWho;
    /** A click on it moves the cursor to its day. */
    pickable?: boolean;
    tip?: TimelineTip;
}

export interface TimelineLane {
    id: string;
    label: string;
    /** A grey rail over the whole axis, even with no version: the stretches lie on it, and the cursor is a column (GR-D43, GR-D44). */
    rail?: boolean;
    segments?: readonly LaneSegment[];
    ticks?: readonly LaneTick[];
    marks?: readonly LaneMark[];
}

/** The page's period: its first and last day. */
export interface TimelinePeriod {
    from: string;
    to: string;
}

/** The zoom window, as percentages of the axis (what ECharts' `dataZoom` takes). */
export interface ZoomWindow {
    start: number;
    end: number;
}

// ---------------------------------------------------------------------------------------------------------------------
// Days
// ---------------------------------------------------------------------------------------------------------------------

/** A `YYYY-MM-DD` day (a timestamp's day part too) as a UTC midnight, in milliseconds: `isoToUtcMs`. */
export function dayMs(day: string): number {
    return isoToUtcMs(day.slice(0, 10));
}

/** Milliseconds, as the `YYYY-MM-DD` day they fall in (UTC): `utcMsToIso`. */
export const msDay = utcMsToIso;

// ---------------------------------------------------------------------------------------------------------------------
// Marks: groups
// ---------------------------------------------------------------------------------------------------------------------

/**
 * Fuses marks that fall less than `gap` pixels from the one before them into one group: «3». `pxOf` gives a day's pixel on
 * the axis as it is zoomed now, so widening the zoom gives the marks back. The chain counts: a mark joins the group when
 * it is close to the group's last mark, not to its first.
 */
export function groupMarks<T extends {day: string}>(marks: readonly T[], pxOf: (day: string) => number, gap: number = MARK_GROUP_GAP_PX): T[][] {
    const groups: T[][] = [];
    for (const mark of marks) {
        const last = groups.at(-1);
        if (last && pxOf(mark.day) - pxOf(last[last.length - 1].day) < gap) last.push(mark);
        else groups.push([mark]);
    }
    return groups;
}

/** Where a mark stands inside the band it opens: this far from its start, or at the middle of a band narrower than twice that. */
const MARK_IN_BAND_PX = 12;

/**
 * How far from its day a mark is drawn, in pixels. A mark that opens a band with its writer's colour goes inside it, so the
 * band's start stays the day (GR-D45); a band of no width (a value written today) keeps its mark on the day, and so does a rail.
 */
export function markShift(lane: TimelineLane, day: string, pxOf: (day: string) => number): number {
    const band = lane.segments?.find((segment) => segment.kind === 'text' && segment.who && segment.from === day);
    return band ? Math.min(MARK_IN_BAND_PX, (pxOf(band.to) - pxOf(band.from)) / 2) : 0;
}

/** A group of marks of one lane. */
export interface MarkGroup {
    lane: number;
    marks: LaneMark[];
    /** How far a mark alone is drawn from its day ({@link markShift}); 0 for a group. */
    shift: number;
}

/** Every lane's marks, grouped by {@link groupMarks} where they are drawn: the flat list the marks series draws from. */
export function markGroupsOf(lanes: readonly TimelineLane[], pxOf: (day: string) => number, gap: number = MARK_GROUP_GAP_PX): MarkGroup[] {
    return lanes.flatMap((lane, index) => {
        const shift = (day: string) => markShift(lane, day, pxOf);
        return groupMarks(lane.marks ?? [], (day) => pxOf(day) + shift(day), gap).map((marks) => ({lane: index, marks, shift: marks.length === 1 ? shift(marks[0].day) : 0}));
    });
}

/** The days a click on a group zooms to: the group, with a margin of one and a half times its width and never less than ten days. */
export function groupZoomRange(group: readonly {day: string}[]): {startMs: number; endMs: number} {
    const first = dayMs(group[0].day);
    const last = dayMs(group[group.length - 1].day);
    const pad = Math.max((last - first) * 1.5, 10 * DAY_MS);
    return {startMs: first - pad, endMs: last + pad};
}

// ---------------------------------------------------------------------------------------------------------------------
// Capsules
// ---------------------------------------------------------------------------------------------------------------------

/** A capsule: its width with its sign inside, its height, the distance between two coupons under which it narrows and loses the sign. */
export const CAPSULE_WIDTH = 20;
export const CAPSULE_HEIGHT = 18;
const CAPSULE_NARROW_GAP_PX = 22;
/** A narrow capsule: its widest and its thinnest, and the air it leaves to the next one. */
const NARROW_MAX_PX = 6;
const NARROW_MIN_PX = 2;
const CAPSULE_AIR_PX = 2;
/** The click area of a tick, as wide as the neighbour allows. */
const REACH_PX = 24;

/** Whether the lanes are drawn with the coupons' track and capsules: they hold a tick, or a stretch of a bond's life. */
export function drawsCapsules(lanes: readonly TimelineLane[]): boolean {
    return lanes.some((lane) => (lane.ticks?.length ?? 0) > 0 || lane.segments?.some((segment) => segment.kind === 'held' || segment.kind === 'life'));
}

export interface CapsuleSize {
    /** The capsule's width: {@link CAPSULE_WIDTH}, or less when it is narrow. */
    width: number;
    /** The width of a tick's click area. */
    reach: number;
}

/** The smallest distance between two neighbours, in pixels; infinite with fewer than two. */
function smallestGap(days: readonly string[], pxOf: (day: string) => number): number {
    const at = days.map(pxOf).sort((a, b) => a - b);
    return at.slice(1).reduce((gap, px, index) => Math.min(gap, px - at[index]), Infinity);
}

/**
 * How wide the capsules of each lane are, at the zoom `pxOf` tells. Two coupons of a lane closer than 22 px make its own
 * narrow: 6 px, or as much as leaves 2 px of air, never under 2. The other lanes keep their signs (GR-D23: one monthly bond
 * would take them from everybody). A click area never reaches past the middle between two ticks of its lane.
 */
export function capsuleSizes(lanes: readonly TimelineLane[], pxOf: (day: string) => number): CapsuleSize[] {
    const gapsOf = (left: readonly TickTone[]) =>
        lanes.map((lane) =>
            smallestGap(
                (lane.ticks ?? []).filter((entry) => !left.includes(entry.tone)).map((entry) => entry.day),
                pxOf,
            ),
        );
    const capsules = gapsOf(['pre', 'end']);
    const reaches = gapsOf(['end']);
    return capsules.map((gap, index) => {
        const width = gap >= CAPSULE_NARROW_GAP_PX ? CAPSULE_WIDTH : clamp(gap - CAPSULE_AIR_PX, NARROW_MIN_PX, NARROW_MAX_PX);
        return {width, reach: Math.max(width, Math.min(REACH_PX, reaches[index]))};
    });
}

/** How the capsules of a chart look: all wide, all narrow, or some of each; a lane without a capsule says nothing. */
export function capsulesLook(lanes: readonly TimelineLane[], sizes: readonly CapsuleSize[]): 'wide' | 'narrow' | 'mixed' {
    const wide = sizes.filter((_, index) => lanes[index].ticks?.some((entry) => entry.tone !== 'pre' && entry.tone !== 'end')).map((size) => size.width >= CAPSULE_WIDTH);
    if (wide.every(Boolean)) return 'wide';
    return wide.some(Boolean) ? 'mixed' : 'narrow';
}

/** The air between the words of the period and the pill of its last day. */
const PERIOD_LABEL_AIR_PX = 6;

/**
 * Where the words of the period start under the plot, in pixels from its left edge: at the period's first visible day.
 * `null` when the period is out of sight, or when they would touch the pill centred on its last day (`markerWidth` wide;
 * with that day out of the window, the period's visible end).
 */
export function periodLabelLeft(at: {from: number; to: number; plotWidth: number; labelWidth: number; markerWidth: number}): number | null {
    if (at.to < 0 || at.from > at.plotWidth) return null;
    const left = Math.max(at.from, 0) + 2;
    const right = at.to <= at.plotWidth ? at.to - at.markerWidth / 2 : at.plotWidth;
    return left + at.labelWidth + PERIOD_LABEL_AIR_PX <= right ? left : null;
}

// ---------------------------------------------------------------------------------------------------------------------
// Choosing
// ---------------------------------------------------------------------------------------------------------------------

/**
 * What a click on a tick reports to the caller: the tick's id; `null` (nothing chosen) on the second click on the one tick
 * chosen, or when there is no id. A tick that is one of several chosen (a whole month) is chosen alone. A tick that has no
 * id at all (the maturity) is not a choice: the component does not call this for it.
 */
export function nextPick(selected: readonly string[], id: string | null): string | null {
    if (id === null) return null;
    if (selected.length === 1 && selected[0] === id) return null;
    return id;
}

// ---------------------------------------------------------------------------------------------------------------------
// The window
// ---------------------------------------------------------------------------------------------------------------------

/** The share of the axis, in percent, at `ms`. */
export function percentOf(ms: number, startMs: number, endMs: number): number {
    return endMs === startMs ? 0 : ((ms - startMs) / (endMs - startMs)) * 100;
}

/**
 * Where a day falls on the plot, in pixels from its left edge, with the axis zoomed to `win` and the plot `plotWidth` wide.
 * The same figure ECharts would give, from the window alone: the groups of marks are decided before the chart is drawn.
 */
export function dayPixel(startMs: number, endMs: number, win: ZoomWindow, plotWidth: number): (day: string) => number {
    const span = win.end - win.start;
    return (day) => ((percentOf(dayMs(day), startMs, endMs) - win.start) / span) * plotWidth;
}

/** The window an axis opens on: the days asked, as percentages and clamped to the axis; the whole axis when none are asked. */
export function openWindow(startMs: number, endMs: number, open?: {from: string; to: string}): ZoomWindow {
    if (!open) return {start: 0, end: 100};
    const start = clamp(percentOf(dayMs(open.from), startMs, endMs), 0, 100);
    const end = clamp(percentOf(dayMs(open.to), startMs, endMs), 0, 100);
    return end > start ? {start, end} : {start: 0, end: 100};
}

/**
 * The window that holds a chosen tick: the same window if the tick is inside, otherwise slid, keeping its width, so the
 * tick sits at its middle (as far as the axis allows).
 */
export function windowContaining(win: ZoomWindow, tickMs: number, startMs: number, endMs: number, margin: number = 1): ZoomWindow {
    const at = percentOf(tickMs, startMs, endMs);
    if (at >= win.start + margin && at <= win.end - margin) return win;
    const span = win.end - win.start;
    const start = clamp(at - span / 2, 0, 100 - span);
    return {start, end: start + span};
}

/**
 * The window after a zoom button: `factor` widens (2) or narrows (0.5) it around its middle; 0 shows the whole axis. A
 * window that would reach past the axis shows all; one at an edge stays inside it.
 */
export function zoomedWindow(win: ZoomWindow, factor: number): ZoomWindow {
    if (factor === 0) return {start: 0, end: 100};
    const half = ((win.end - win.start) / 2) * factor;
    if (half >= 50) return {start: 0, end: 100};
    const middle = (win.start + win.end) / 2;
    const start = clamp(middle - half, 0, 100 - 2 * half);
    return {start, end: start + 2 * half};
}

/** The first and last day a window shows: what the root publishes as `data-zoom`. */
export function windowDays(win: ZoomWindow, startMs: number, endMs: number): [string, string] {
    const at = (percent: number) => msDay(Math.round(startMs + ((endMs - startMs) * percent) / 100));
    return [at(win.start), at(win.end)];
}

// ---------------------------------------------------------------------------------------------------------------------
// Words
// ---------------------------------------------------------------------------------------------------------------------

/**
 * The text of the vertical mark on the period's last day: the caller's word («today») when that day is today, the day itself
 * written by `formatDay` when not. Never the word on a day that is not today (PF-D40).
 */
export function markerLabel(day: string, today: string, todayWord: string, formatDay: (day: string) => string): string {
    return day === today ? todayWord : formatDay(day);
}

/** What the axis calls a tick: the year for January's first, the month for another first, day and month otherwise. */
export function axisLabelText(ms: number, monthNames: readonly string[], withYear: boolean): string {
    const date = new Date(ms);
    const day = date.getUTCDate();
    const month = date.getUTCMonth();
    const year = date.getUTCFullYear();
    if (day === 1 && month === 0) return String(year);
    if (day === 1) return monthNames[month] + (withYear ? ` ${String(year).slice(2)}` : '');
    return `${day} ${monthNames[month]}`;
}

// ---------------------------------------------------------------------------------------------------------------------
// Layout
// ---------------------------------------------------------------------------------------------------------------------

export interface LaneLayout {
    narrow: boolean;
    /** The lane's name goes above the lane (a phone), not at its left. */
    nameAbove: boolean;
    laneHeight: number;
    gridLeft: number;
    gridRight: number;
    gridTop: number;
    gridBottom: number;
    /** Lowers the drawing inside a lane to leave room for the name above. */
    laneOffset: number;
    /** The chart's height, in pixels. */
    height: number;
}

/**
 * How the lanes sit in a chart `width` pixels wide. On a phone the name goes **above** its lane so the whole width is the
 * axis, and nothing leaves the box; on a wide card the name is a column at the left (`nameWidth`, 96 by default). Lanes with
 * `capsules` are taller, for the flag over a capsule, and leave room for the pill of «today» under the plot.
 */
export function laneLayout(width: number, laneCount: number, nameWidth: number = 96, capsules: boolean = false): LaneLayout {
    const narrow = width <= NARROW_WIDTH;
    const laneHeight = capsules ? (narrow ? 56 : 44) : narrow ? 54 : 36;
    const gridTop = 24;
    const gridBottom = capsules ? 24 : 20;
    return {
        narrow,
        nameAbove: narrow,
        laneHeight,
        gridLeft: narrow ? 14 : nameWidth,
        gridRight: 24,
        gridTop,
        gridBottom,
        laneOffset: narrow ? (capsules ? 10 : 9) : 0,
        height: gridTop + laneCount * laneHeight + gridBottom,
    };
}
