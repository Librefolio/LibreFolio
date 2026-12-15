/**
 * Pure helpers extracted from LotWacPriceChart.svelte.
 *
 * LotWacPriceChart is an ECharts component, but a dense core of it never touches a canvas: rescaling per-unit prices,
 * translating an axis range and a zoom window into a visible logical range, padding axis bounds so bubbles do not spill past
 * the plot, sizing a bubble from a value, reading the market price line and matching transfer departures to arrivals.
 *
 * That is exactly the code where an off-by-one, a bad clamp, a missing null guard or a wrong branch hides, and none of it can be
 * reached in jsdom (ECharts draws to a canvas that does not exist there). So it lives here and is unit tested in a plain node
 * environment. The component keeps the ECharts wiring, the tooltip HTML (translated, therefore not asserted) and the reactive glue.
 *
 * It works out no financial figure (K7a L8, DEC-8.1): the percentage view of a line is the backend's `change_ratio` and the
 * state of a lot around an event is the event row's own `lot_quantity_*` / `lot_unit_cost_*`; a BUY's opening value is read as
 * the backend sends it (`eventOpeningValue`, V11), never recomputed as quantity × price.
 *
 * @module brokers/lots/lotWacPriceChartHelpers
 */

import {isoToUtcMs, utcMsToIso} from '$lib/utils/dateOnly';
import {safeDecimal} from '$lib/types';
import {mapDateToBucket} from '$lib/components/charts/timeSeriesAggregation';
import {themed} from '$lib/theme/themePair';
import {CHART_GAIN_LOSS, LOT_WAC_COLORS} from '$lib/theme/chartTheme';
import type {ScopeBoundary} from './lotChartShared';

/** The seven presentation-level lot chronology event kinds. */
export type LotEventKind = 'BUY' | 'REWARD' | 'REWARD_MERGE' | 'SELL' | 'ADJUSTMENT_IN' | 'ADJUSTMENT_OUT' | 'SPLIT' | 'TRANSFER_DEPART' | 'TRANSFER_ARRIVE';

/** A resolved logical date span the chart is currently showing. */
export interface LogicalRange {
    startDate: string;
    endDate: string;
}

/** Inclusive `{min, max}` date bounds (either bare days or ISO instants). */
export interface DateBounds {
    min: string;
    max: string;
}

/** A dataZoom window expressed as start/end percentages of the axis. */
export interface ZoomPercent {
    start: number;
    end: number;
}

// ---------------------------------------------------------------------------
// Dates
// ---------------------------------------------------------------------------

/** Lexicographic compare of two `YYYY-MM-DD` strings (which sorts chronologically). */
export function sortDates(a: string, b: string): number {
    return a.localeCompare(b);
}

// ---------------------------------------------------------------------------
// Price / series arithmetic
// ---------------------------------------------------------------------------

/**
 * The positive scale factor a bond's `quote_base_quantity` implies (1 for
 * stocks, e.g. 100 for a bond priced per 100 nominal). A non-positive or
 * missing input degrades to 1 so the caller can always multiply safely.
 */
export function resolveQbqScale(quoteBaseQuantity: number | null | undefined): number {
    return quoteBaseQuantity != null && quoteBaseQuantity > 0 ? quoteBaseQuantity : 1;
}

/**
 * Rescale a per-single-unit price (WAC / opening_unit_price = cost ÷ raw
 * quantity) up to the per-`quote_base_quantity` market scale that
 * `price_history.close` uses, so cost lines, bubbles and the market line share
 * one absolute price axis. A `null` price stays `null`.
 */
export function scaleUnitPrice(value: number | null, qbqScale: number): number | null {
    return value == null ? null : value * qbqScale;
}

/**
 * Blank out a weighted-average cost that is meaningless as a line point: a
 * `null` WAC stays `null`, and a WAC of exactly zero — or a WAC against an
 * empty pool — also becomes `null` (there is no cost basis to draw). Every
 * other WAC passes through.
 */
export function nullifyZeroWac(wac: number | null, poolQty: number | null): number | null {
    if (wac == null) return null;
    return wac === 0 || poolQty === 0 ? null : wac;
}

/**
 * The value of the event that opens a lot (BUY, ADJUSTMENT_IN), as the backend sends it: the lot's original cost,
 * converted at the opening date, in the currency of `unit_price` (MF-E1). `null` when the backend has none — any other
 * kind of event, or a missing conversion. Never recomputed as quantity × price: the backend is the one home of that
 * figure (V11, rule 10).
 */
export function eventOpeningValue(event: {opening_value?: unknown}): number | null {
    return safeDecimal(event.opening_value);
}

/** One day of the market price line: the backend's price (null when it cannot be read) and whether it is estimated. */
export interface MarketPriceLinePoint {
    date: string;
    value: number | null;
    estimated: boolean;
    /** The backend's `change_ratio` of the day (a fraction as text): the percentage view of the line. Null when it has none. */
    changeRatio: string | null;
}

/**
 * The market price line from the analysis' lot-independent series (`market_price_history`, Y-30): one point a
 * date, in date order. The backend sends one point a day; a repeated date keeps its first point. A price that
 * cannot be read keeps its date with a `null` value, a gap of the line.
 */
export function marketPriceLine(points: ReadonlyArray<{date: string; market_price?: unknown; estimated?: boolean | null; change_ratio?: unknown}>): MarketPriceLinePoint[] {
    const byDate = new Map<string, MarketPriceLinePoint>();
    for (const point of points) {
        if (byDate.has(point.date)) continue;
        byDate.set(point.date, {date: point.date, value: safeDecimal(point.market_price), estimated: point.estimated === true, changeRatio: typeof point.change_ratio === 'string' ? point.change_ratio : null});
    }
    return Array.from(byDate.values()).sort((left, right) => sortDates(left.date, right.date));
}

// ---------------------------------------------------------------------------
// Axis bounds & zoom
// ---------------------------------------------------------------------------

/**
 * Order a pair of resolved bounds into a valid `{min, max}`. Either side being
 * absent yields `null` (no drawable domain); otherwise the smaller string comes
 * first, swapping if the caller handed them in reversed.
 */
export function orderDateBounds(min: string | null | undefined, max: string | null | undefined): DateBounds | null {
    if (!min || !max) return null;
    return min <= max ? {min, max} : {min: max, max: min};
}

/**
 * Read a raw dataZoom `{start, end}` (whatever ECharts stored) into a clean
 * percentage window: a non-number start defaults to 0, a non-number end to 100,
 * and both are clamped into `[0, 100]`.
 */
export function readZoomPercent(zoom: {start?: unknown; end?: unknown} | null | undefined): ZoomPercent {
    const start = typeof zoom?.start === 'number' ? zoom.start : 0;
    const end = typeof zoom?.end === 'number' ? zoom.end : 100;
    return {
        start: Math.min(100, Math.max(0, start)),
        end: Math.min(100, Math.max(0, end)),
    };
}

/**
 * Project a zoom percentage window onto an axis logical range to get the range
 * actually visible. A degenerate axis (unparseable or non-increasing bounds)
 * returns the axis range unchanged; otherwise start/end are ordered and mapped
 * linearly across the UTC span.
 */
export function computeVisibleLogicalRange(axisRange: LogicalRange, zoom: ZoomPercent): LogicalRange {
    const minMs = isoToUtcMs(axisRange.startDate);
    const maxMs = isoToUtcMs(axisRange.endDate);
    if (!Number.isFinite(minMs) || !Number.isFinite(maxMs) || maxMs <= minMs) return axisRange;

    const startPercent = Math.min(zoom.start, zoom.end);
    const endPercent = Math.max(zoom.start, zoom.end);
    const spanMs = maxMs - minMs;

    return {
        startDate: utcMsToIso(minMs + spanMs * (startPercent / 100)),
        endDate: utcMsToIso(minMs + spanMs * (endPercent / 100)),
    };
}

/**
 * How many daily / weekly / monthly buckets the given dates span inside a
 * logical range. Dates outside the range are skipped; weekly and monthly counts
 * are the number of distinct bucket ends. Drives the resolution cascade.
 */
export function computeLineBucketCounts(dates: ReadonlyArray<string>, range: LogicalRange): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
    let dailyCount = 0;
    const weekly = new Set<string>();
    const monthly = new Set<string>();

    for (const date of dates) {
        if (date < range.startDate || date > range.endDate) continue;
        dailyCount += 1;
        weekly.add(mapDateToBucket(date, 'weekly').bucketEnd);
        monthly.add(mapDateToBucket(date, 'monthly').bucketEnd);
    }

    return {dailyCount, weeklyCount: weekly.size, monthlyCount: monthly.size};
}

// ---------------------------------------------------------------------------
// Bubble padding & sizing
// ---------------------------------------------------------------------------

/**
 * The extra span to add on each side of a plot so a bubble of `maxBubbleRadius`
 * px, opened at the very edge, is not clipped. The radius is converted to a
 * fraction of the plot (capped at 30%), then to a span delta that — because
 * ECharts maps `[min,max]` linearly across the plot — reserves exactly that many
 * pixels regardless of the domain width. The `1 - 2·fraction` denominator is
 * floored at 0.1 so an enormous radius cannot divide by zero or flip sign.
 */
export function bubbleEdgePadding(span: number, maxBubbleRadius: number, plotSizePx: number): number {
    const edgeFraction = Math.min(0.3, maxBubbleRadius / plotSizePx);
    return (span * edgeFraction) / Math.max(0.1, 1 - 2 * edgeFraction);
}

/**
 * Extend date bounds horizontally to reserve `maxBubbleRadius` px on each side.
 * A no-op (returns the input) without bounds, without bubbles, or when the
 * bounds are unparseable / non-increasing. Operates on ISO instants.
 */
export function padDateBoundsForBubbles(bounds: DateBounds | null, maxBubbleRadius: number, plotWidthPx: number): DateBounds | null {
    if (!bounds) return bounds;
    if (maxBubbleRadius <= 0) return bounds;
    const minMs = new Date(bounds.min).getTime();
    const maxMs = new Date(bounds.max).getTime();
    if (!Number.isFinite(minMs) || !Number.isFinite(maxMs) || maxMs <= minMs) return bounds;
    const padMs = bubbleEdgePadding(maxMs - minMs, maxBubbleRadius, Math.max(1, plotWidthPx));
    return {min: new Date(minMs - padMs).toISOString(), max: new Date(maxMs + padMs).toISOString()};
}

/**
 * The padded `{min, max}` for a y-axis given the collected values. Empty input
 * yields `null`. A real span pads 4% each side; a degenerate span (all equal)
 * pads 4% of the largest magnitude (or 1). When bubbles are present, both sides
 * are then expanded again by {@link bubbleEdgePadding} so the largest bubble is
 * not clipped vertically.
 */
export function computePaddedValueBounds(values: ReadonlyArray<number>, maxBubbleRadius: number, plotHeightPx: number): {min: number; max: number} | null {
    if (values.length === 0) return null;
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min;
    const padding = span > 0 ? span * 0.04 : Math.max(Math.abs(min), Math.abs(max), 1) * 0.04;
    let paddedMin = min - padding;
    let paddedMax = max + padding;

    if (maxBubbleRadius > 0) {
        const bubblePadding = bubbleEdgePadding(paddedMax - paddedMin, maxBubbleRadius, Math.max(1, plotHeightPx));
        paddedMin -= bubblePadding;
        paddedMax += bubblePadding;
    }

    return {min: paddedMin, max: paddedMax};
}

/** Bubbles smaller than this magnitude count as "flat" (neither gain nor loss). */
export const LOT_BUBBLE_ZERO_EPS = 0.0005;
/** Smallest / largest bubble radius, in px. */
export const LOT_BUBBLE_MIN_RADIUS = 7;
export const LOT_BUBBLE_MAX_RADIUS = 22;

/**
 * A bubble radius in `[LOT_BUBBLE_MIN_RADIUS, LOT_BUBBLE_MAX_RADIUS]`, scaled by
 * the square root of the value (so area, not radius, tracks magnitude) between
 * the series min and max. Degenerate ranges (max ≤ min, or equal roots) return
 * the midpoint radius; the normalised position is clamped to `[0, 1]`, and
 * negative inputs are floored at 0 before the root.
 */
export function lotBubbleRadius(value: number, minValue: number, maxValue: number): number {
    const mid = (LOT_BUBBLE_MIN_RADIUS + LOT_BUBBLE_MAX_RADIUS) / 2;
    if (maxValue <= minValue) return mid;
    const minRoot = Math.sqrt(Math.max(0, minValue));
    const maxRoot = Math.sqrt(Math.max(0, maxValue));
    if (maxRoot === minRoot) return mid;
    const valueRoot = Math.sqrt(Math.max(0, value));
    const normalized = Math.min(1, Math.max(0, (valueRoot - minRoot) / (maxRoot - minRoot)));
    return LOT_BUBBLE_MIN_RADIUS + normalized * (LOT_BUBBLE_MAX_RADIUS - LOT_BUBBLE_MIN_RADIUS);
}

/**
 * The green / red / neutral color for a signed bubble metric, with a dead band
 * of ±{@link LOT_BUBBLE_ZERO_EPS} around zero so a rounding crumb never paints a
 * flat lot as a gain or a loss. `isDark` selects the theme's brighter variants.
 */
export function lotBubbleSignColor(signed: number, isDark: boolean): string {
    if (signed > LOT_BUBBLE_ZERO_EPS) return themed(CHART_GAIN_LOSS.portfolio.gain, isDark);
    if (signed < -LOT_BUBBLE_ZERO_EPS) return themed(CHART_GAIN_LOSS.portfolio.loss, isDark);
    return themed(LOT_WAC_COLORS.bubbleZero, isDark);
}

// ---------------------------------------------------------------------------
// Lot timeline events
// ---------------------------------------------------------------------------

/**
 * The identity fields that make an event's key and drive transfer matching.
 *
 * The optional id / fragment fields are typed scalar-or-array to accept the API schema verbatim: its
 * OpenAPI generator emits `(x | null) | Array<x | null>` for these. The matching logic compares them
 * as scalars (an array simply never `===` a number), exactly as the original component did.
 */
export interface LotEventIdentity {
    lot_id: number;
    date: string;
    kind: LotEventKind;
    transaction_id: number;
    related_transaction_id?: number | (number | null)[] | null;
    fragment_id?: string | (string | null)[] | null;
}

/** The broker/transaction fields a transfer departure ↔ arrival match reads. */
export interface TransferMatchFields {
    lot_id: number;
    date: string;
    transaction_id: number;
    related_transaction_id?: number | (number | null)[] | null;
    fragment_id?: string | (string | null)[] | null;
    source_broker_id?: number | (number | null)[] | null;
    destination_broker_id?: number | (number | null)[] | null;
}

/** A stable de-duplication key for a timeline event. */
export function eventKey(event: LotEventIdentity): string {
    return `${event.lot_id}:${event.date}:${event.kind}:${event.transaction_id}:${event.related_transaction_id ?? ''}:${event.fragment_id ?? ''}`;
}

/** The marker series an event kind belongs to, or `null` if it draws no marker. A transfer leg read at the scope's edge
 *  (`scopeBoundary`, J-48) is a transfer marker, whatever adjustment kind carries its figures. */
export function eventCategory(kind: LotEventKind, scopeBoundary?: ScopeBoundary | null): 'buy' | 'reward' | 'sell' | 'transfer' | 'adjustment' | 'split' | null {
    if (scopeBoundary === 'IN' || scopeBoundary === 'OUT') return 'transfer';
    if (kind === 'BUY') return 'buy';
    // A lot opened by a reward in kind (project 79): its own marker, the reason the lot exists
    if (kind === 'REWARD' || kind === 'REWARD_MERGE') return 'reward';
    if (kind === 'SELL') return 'sell';
    if (kind === 'TRANSFER_ARRIVE') return 'transfer';
    if (kind === 'ADJUSTMENT_IN' || kind === 'ADJUSTMENT_OUT') return 'adjustment';
    if (kind === 'SPLIT') return 'split';
    return null;
}

/**
 * The last point whose date is at or before `date`, by binary search over a
 * date-sorted array. Returns `null` when every point is strictly after `date`.
 */
export function resolveMarketPriceAtOrBefore<T extends {date: string}>(date: string, points: ReadonlyArray<T>): T | null {
    let low = 0;
    let high = points.length - 1;
    let matchIndex = -1;

    while (low <= high) {
        const mid = Math.floor((low + high) / 2);
        if (points[mid].date <= date) {
            matchIndex = mid;
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }

    return matchIndex >= 0 ? points[matchIndex] : null;
}

/**
 * Where the DRAWN line is on `date` (G7, B9): the height an event marker rests on when the line is not the daily one.
 *
 * Beyond the daily resolution the line is drawn through one point per bucket, on the bucket's last day, so the true price of a day inside a
 * bucket is not on it: a marker at that price floats beside the line. The marker takes the line's own height instead — the straight stretch
 * between the two drawn points around the date, which is how the line is joined between buckets; the same height before the first point and
 * after the last. A point without a value is a gap, never zero: it is skipped, so the marker rests on the nearest drawn stretch. Null when the
 * line has no point with a value, and the caller keeps the true price.
 *
 * It only places a marker on a line that is drawn; the marker's tooltip still reads the true date and price. A spline draws a slightly curved
 * stretch where this reads a straight one: the difference is a few pixels at most, inside the marker.
 */
export function valueOnDrawnLine(points: ReadonlyArray<{date: string; value: number | null}>, date: string): number | null {
    const drawn = points.filter((point): point is {date: string; value: number} => typeof point.value === 'number' && Number.isFinite(point.value)).sort((left, right) => sortDates(left.date, right.date));
    if (drawn.length === 0) return null;
    if (date <= drawn[0].date) return drawn[0].value;
    const last = drawn[drawn.length - 1];
    if (date >= last.date) return last.value;
    let after = drawn.findIndex((point) => point.date >= date);
    if (after <= 0) after = 1;
    const before = drawn[after - 1];
    const next = drawn[after];
    if (next.date === date) return next.value;
    const start = isoToUtcMs(before.date);
    const end = isoToUtcMs(next.date);
    const at = isoToUtcMs(date);
    if (!Number.isFinite(start) || !Number.isFinite(end) || !Number.isFinite(at) || end === start) return next.value;
    return before.value + ((next.value - before.value) * (at - start)) / (end - start);
}

/**
 * Match a transfer arrival to its departure. A candidate departure must be the
 * same lot, dated on or before the arrival, and — when both sides name the same
 * broker slot — agree on it. It matches when the transaction ids are paired
 * (either direction) or the fragment ids are equal. The most recent, then
 * highest-id, candidate wins.
 */
export function findTransferDepartEvent<T extends TransferMatchFields>(arriveEvent: TransferMatchFields, departEvents: ReadonlyArray<T>): T | null {
    const candidates = departEvents.filter((candidate) => {
        if (candidate.lot_id !== arriveEvent.lot_id) return false;
        if (sortDates(candidate.date, arriveEvent.date) > 0) return false;
        if (candidate.source_broker_id != null && arriveEvent.source_broker_id != null && candidate.source_broker_id !== arriveEvent.source_broker_id) return false;
        if (candidate.destination_broker_id != null && arriveEvent.destination_broker_id != null && candidate.destination_broker_id !== arriveEvent.destination_broker_id) return false;
        if (arriveEvent.related_transaction_id != null && candidate.transaction_id === arriveEvent.related_transaction_id) return true;
        if (candidate.related_transaction_id != null && candidate.related_transaction_id === arriveEvent.transaction_id) return true;
        if (arriveEvent.fragment_id != null && candidate.fragment_id != null && candidate.fragment_id === arriveEvent.fragment_id) return true;
        return false;
    });

    candidates.sort((left, right) => sortDates(right.date, left.date) || right.transaction_id - left.transaction_id);
    return candidates[0] ?? null;
}

/**
 * Mirror of {@link findTransferDepartEvent}: match a departure to its arrival. A
 * candidate arrival must be the same lot, dated on or after the departure, and
 * broker-consistent; the earliest, then lowest-id, candidate wins.
 */
export function findTransferArriveEvent<T extends TransferMatchFields>(departEvent: TransferMatchFields, arriveEvents: ReadonlyArray<T>): T | null {
    const candidates = arriveEvents.filter((candidate) => {
        if (candidate.lot_id !== departEvent.lot_id) return false;
        if (sortDates(candidate.date, departEvent.date) < 0) return false;
        if (candidate.source_broker_id != null && departEvent.source_broker_id != null && candidate.source_broker_id !== departEvent.source_broker_id) return false;
        if (candidate.destination_broker_id != null && departEvent.destination_broker_id != null && candidate.destination_broker_id !== departEvent.destination_broker_id) return false;
        if (departEvent.related_transaction_id != null && candidate.transaction_id === departEvent.related_transaction_id) return true;
        if (candidate.related_transaction_id != null && candidate.related_transaction_id === departEvent.transaction_id) return true;
        if (departEvent.fragment_id != null && candidate.fragment_id != null && candidate.fragment_id === departEvent.fragment_id) return true;
        return false;
    });

    candidates.sort((left, right) => sortDates(left.date, right.date) || left.transaction_id - right.transaction_id);
    return candidates[0] ?? null;
}
