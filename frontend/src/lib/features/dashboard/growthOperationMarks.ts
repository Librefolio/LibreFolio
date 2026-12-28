/**
 * Where the marks of the user's operations go on the Growth chart (CO-1): one mark per type and day, near days joined.
 *
 * Pure: rows, drawn points and a scale in pixels come in, groups come out. The heights only place the marks on the drawing
 * (between two points of the line, as the line is drawn); they are not figures and are never written.
 *
 * - **On the daily line** a mark stands on the operation's own day, even between two points of the line (the report gives
 *   one point per stretch without news). On a line summed up by week, month or year, and on the candles, it stands on the
 *   drawn point that holds the day.
 * - **Days closer than {@link OPERATION_GAP_PX}** share a group, which stands on the first of them. Groups are formed on
 *   the whole history and depend on the scale alone, so panning does not regroup, and two groups never overlap.
 *
 * @module features/dashboard/growthOperationMarks
 */
import type {TXReadItem} from '$lib/features/transactions/types';
import {daysBetween} from '$lib/utils/dateOnly';
import type {AggregatedResolutionData, BucketInfo} from './growthChartData';

/** The types that have a mark, in the order they stack and stand in the legend. */
export const OPERATION_TYPES = ['BUY', 'SELL', 'DIVIDEND', 'INTEREST', 'REWARD', 'DEPOSIT', 'WITHDRAWAL'] as const;
export type OperationType = (typeof OPERATION_TYPES)[number];

export function isOperationType(type: unknown): type is OperationType {
    return (OPERATION_TYPES as readonly unknown[]).includes(type);
}

export type OperationRow = Pick<TXReadItem, 'id' | 'date' | 'type' | 'broker_id' | 'asset_id' | 'quantity' | 'cash'>;

/**
 * The rows with a mark that fall in the drawn days (`span`, both ends in; null: not known yet). Said here and never left to the
 * request's filter: the last week or month drawn ends after the last day, and would take in what came later.
 */
export function operationsWithin(rows: readonly OperationRow[], span: {start: string; end: string} | null): OperationRow[] {
    return rows.filter(({type, date}) => isOperationType(type) && (!span || (date >= span.start && date <= span.end)));
}

/** Width of a mark, in pixels. */
export const OPERATION_MARK_PX = 16;
/** Two groups are at least this far apart, and so are two marks of one stack. */
export const OPERATION_GAP_PX = OPERATION_MARK_PX + 1;

/** One line a mark may stand on, a value per drawn point; `stepped`: the line holds a value to the next one. */
export interface OperationLine {
    values: ReadonlyArray<number | null>;
    stepped: boolean;
}

/** What the marks stand on: the first of `lines` with a value that day, or the candles. */
export type OperationHeights = {lines: readonly OperationLine[]; candles?: undefined} | {candles: ReadonlyArray<{high: number; low: number} | null>; lines?: undefined};

/** The rows of one type inside a group. */
export interface OperationMark {
    type: OperationType;
    rows: OperationRow[];
    /** The days the mark stands for: of its own rows, or of the drawn points that hold them. */
    from: string;
    to: string;
    /** How many drawn places (days, weeks, candles) its rows stand in. */
    slots: number;
    /** The drawn point the first of them stands in. */
    index: number;
}

export interface OperationGroup {
    /** The date on the x axis. */
    x: string;
    /** The height on the y axis: the line, or the candle's high. */
    value: number;
    /** The candle's low, for a stack that goes below; the line's own height on a line. */
    low: number;
    index: number;
    types: OperationMark[];
}

interface Slot {
    x: string;
    from: string;
    to: string;
    value: number;
    low: number;
    index: number;
}

/** The index of the last bucket that starts on or before `day`, or -1. */
function bucketAt(buckets: readonly BucketInfo[], day: string): number {
    let low = 0;
    let high = buckets.length - 1;
    let found = -1;
    while (low <= high) {
        const middle = (low + high) >> 1;
        if (buckets[middle].bucketStart <= day) {
            found = middle;
            low = middle + 1;
        } else high = middle - 1;
    }
    return found;
}

/** The height of a line on `day`, whose bucket is `index`: a drawn point, a step held, or the segment between two points. */
function lineHeight({values, stepped}: OperationLine, buckets: readonly BucketInfo[], index: number, day: string): number | null {
    let before = index;
    while (before >= 0 && values[before] == null) before -= 1;
    if (before < 0) return null;
    const value = values[before] as number;
    const start = buckets[before].date;
    if (stepped || start >= day) return value;
    let after = index + 1;
    while (after < values.length && values[after] == null) after += 1;
    if (after >= values.length) return value;
    return value + ((values[after] as number) - value) * (daysBetween(start, day) / daysBetween(start, buckets[after].date));
}

function slotOf(day: string, {buckets, ladder, resolution}: OperationEntry, heights: OperationHeights): Slot | null {
    const index = bucketAt(buckets, day);
    const bucket = buckets[index];
    // The daily grid has a bucket only where something changed: a day between two of them is on the line all the same.
    const daily = !ladder && resolution === 'daily';
    if (!bucket || day > (daily ? buckets[buckets.length - 1].bucketEnd : bucket.bucketEnd)) return null;
    if (heights.candles) {
        const candle = heights.candles[index];
        const span = bucket.period ?? {start: bucket.bucketStart, end: bucket.bucketEnd};
        return candle ? {x: bucket.date, from: span.start, to: span.end, value: candle.high, low: candle.low, index} : null;
    }
    const x = daily ? day : bucket.date;
    for (const line of heights.lines) {
        const value = lineHeight(line, buckets, index, x);
        if (value !== null) return {x, from: daily ? day : bucket.bucketStart, to: daily ? day : bucket.bucketEnd, value, low: value, index};
    }
    return null;
}

type OperationEntry = Pick<AggregatedResolutionData, 'buckets' | 'ladder' | 'resolution'>;

export interface GroupOperationsInput {
    rows: readonly OperationRow[];
    /** The types switched off in the legend: they take no place in a stack. */
    hidden: ReadonlySet<OperationType>;
    /** The points on screen. */
    entry: OperationEntry;
    heights: OperationHeights;
    /** The pixel a date of the x axis is drawn at, beyond the window too. */
    pixelOf: (x: string) => number;
}

/** The groups of the whole history, oldest first. */
export function groupOperations({rows, hidden, entry, heights, pixelOf}: GroupOperationsInput): OperationGroup[] {
    const shown = rows.filter((row) => isOperationType(row.type) && !hidden.has(row.type)).sort((a, b) => (a.date === b.date ? a.id - b.id : a.date < b.date ? -1 : 1));
    const slots = new Map<string, Slot | null>();
    const groups: Array<OperationGroup & {px: number; xs: Map<OperationType, Set<string>>}> = [];
    for (const row of shown) {
        let slot = slots.get(row.date);
        if (slot === undefined) slots.set(row.date, (slot = slotOf(row.date, entry, heights)));
        if (!slot) continue;
        const px = pixelOf(slot.x);
        if (!Number.isFinite(px)) continue;
        let group = groups[groups.length - 1];
        if (!group || px - group.px >= OPERATION_GAP_PX) groups.push((group = {x: slot.x, value: slot.value, low: slot.low, index: slot.index, types: [], px, xs: new Map()}));
        const type = row.type as OperationType;
        let mark = group.types.find((found) => found.type === type);
        if (!mark) {
            group.types.push((mark = {type, rows: [], from: slot.from, to: slot.to, slots: 0, index: slot.index}));
            group.xs.set(type, new Set());
        }
        mark.rows.push(row);
        if (slot.to > mark.to) mark.to = slot.to;
        mark.slots = group.xs.get(type)!.add(slot.x).size;
    }
    return groups.map(({x, value, low, index, types}) => ({x, value, low, index, types: types.sort((a, b) => OPERATION_TYPES.indexOf(a.type) - OPERATION_TYPES.indexOf(b.type))}));
}

/**
 * How far each mark of a stack stands from its point, in pixels (up is negative): above the line, or below it when the
 * stack would leave the plot. `y` and `topPx` are the point's and the plot's top edge.
 */
export function markOffsets({count, y, topPx, candles}: {count: number; y: number; topPx: number; candles: boolean}): {below: boolean; offsets: number[]} {
    const first = candles ? 11 : 14;
    const below = y - first - (count - 1) * OPERATION_GAP_PX - OPERATION_MARK_PX / 2 < topPx;
    return {below, offsets: Array.from({length: count}, (_, place) => (below ? 14 + place * OPERATION_GAP_PX : -first - place * OPERATION_GAP_PX))};
}
