/**
 * The bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37): one bar a month, from the report's `months`.
 * Pure: no ECharts, no translation, no sum — the route gives every month's amounts and their total; this turns its decimal
 * strings into the numbers a bar is drawn with, and says where each piece, sign and total of a column goes.
 *
 * - a column, from the axis up: collected (full), not recorded (amber, «!»), expected (tinted with an edge), still to be
 *   fixed (hatched, «?»). A piece with an amount is in scale; one without has a fixed height (GR-D20);
 * - the part from bonds in another currency goes in the tooltip, never in the bar's height (it is already in it);
 * - the window opens on the month of «da» … the month of «a» + 24 months (PF-D35), cut to the months that keep a bar
 *   readable at the chart's width, then from last month (`openingWindow`); the bars go on to the last maturity, reached by
 *   scrolling and zooming;
 * - a month is chosen by its key (`YYYY-MM`); a second click on it chooses nothing.
 */
import {itemsThatFit} from '$lib/components/charts/itemsThatFit';
import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {currencyParts, formatCurrencyAmountNumber} from '$lib/utils/currency/currencyFormat';
import {addMonths} from '$lib/utils/dateOnly';
import {monthKey, type PortfolioCouponCalendar} from './portfolioCoupons';
import {one} from './widened';

export interface MonthBar {
    /** `YYYY-MM`. */
    key: string;
    year: number;
    month: number;
    /** Collected in the month, in the report's currency, as a number to draw. */
    collected: number;
    /** Expected on the month's past days with no income found, as a number to draw. */
    notRecorded: number;
    /** How many of those days have no known amount. */
    notRecordedUnknown: number;
    /** Expected on the month's days from today on, in the report's currency, as a number to draw. */
    expected: number;
    /** How many of the month's coupons are still to be fixed. */
    unknown: number;
    /** Collected, not recorded and expected together: the route's sum. */
    total: number;
    /** The part of `collected`, `notRecorded` and `expected` from bonds in another currency (for the tooltip). */
    otherCollected: number;
    otherNotRecorded: number;
    otherExpected: number;
}

/** One bar per month of the section, in its order. Every field is the route's, read alone: no sum is made here. */
export function monthBars(calendar: PortfolioCouponCalendar): MonthBar[] {
    return (calendar.months ?? []).map((month) => ({
        key: monthKey(month.year, month.month),
        year: month.year,
        month: month.month,
        collected: Number(month.collected),
        notRecorded: Number(month.not_recorded),
        notRecordedUnknown: month.not_recorded_unknown,
        expected: Number(month.expected),
        unknown: month.unknown,
        total: Number(month.total),
        otherCollected: Number(month.other_currencies_collected),
        otherNotRecorded: Number(month.other_currencies_not_recorded),
        otherExpected: Number(month.other_currencies_expected),
    }));
}

/** The window the bars open on, as two month keys: the month of «da» (the first month for «Tutti») … the month of «a» + 24, clamped to the bars. */
export function barsWindow(bars: readonly MonthBar[], calendar: PortfolioCouponCalendar): {from: string; to: string} {
    const first = bars[0]?.key ?? calendar.period_to.slice(0, 7);
    const last = bars[bars.length - 1]?.key ?? first;
    const clamp = (key: string) => (key < first ? first : key > last ? last : key);
    const from = one(calendar.period_from);
    return {from: from === null ? first : clamp(from.slice(0, 7)), to: clamp(addMonths(calendar.period_to, 24).slice(0, 7))};
}

/**
 * Where the opening window starts when not every month of the period fits, the one place that says it:
 * - `'reference'`: on the month before the month of «a» (last month, when «a» is today);
 * - `'period'`: on the month of «da».
 * When they all fit, the whole period is shown, whatever this says.
 */
export const OPENING_ANCHOR: OpeningAnchor = 'reference';
export type OpeningAnchor = 'period' | 'reference';

/** The width of one month on screen that keeps its bar readable: the bar (80 % of it) and the gap. */
export const MONTH_SLOT_PX = 24;
/** What of the chart's width is not plot: the value axis' labels and the grid's margins. */
export const PLOT_MARGIN_PX = 56;
/** Never fewer months than this on screen, however narrow the card. */
export const MIN_MONTHS = 3;

/** How many months fit at a readable width in a chart `width` pixels wide; all of them while the width is not measured. */
export function monthsThatFit(width: number): number {
    if (!(width > 0)) return Number.POSITIVE_INFINITY;
    return itemsThatFit(width - PLOT_MARGIN_PX, MONTH_SLOT_PX, MIN_MONTHS);
}

/**
 * The bars on screen when the chart opens, as indices (both included): the months of `open` (`barsWindow`) when they all fit
 * in `width`; else as many as fit, from where `anchor` says, never past the end of `open`: a start too close to it moves back to fill them.
 */
export function openingWindow(bars: readonly MonthBar[], open: {from: string; to: string}, width: number, reference: string, anchor: OpeningAnchor = OPENING_ANCHOR): {first: number; last: number} {
    if (bars.length === 0) return {first: 0, last: 0};
    const end = bars.length - 1;
    const indexFrom = (key: string) => {
        const found = bars.findIndex((bar) => bar.key >= key);
        return found < 0 ? end : found;
    };
    const first = indexFrom(open.from);
    let last = end;
    while (last > first && bars[last].key > open.to) last -= 1;
    const count = monthsThatFit(width);
    if (count >= last - first + 1) return {first, last};
    const start = anchor === 'period' ? first : indexFrom(addMonths(reference, -1).slice(0, 7));
    const stop = Math.min(start + count - 1, last);
    return {first: Math.max(stop - count + 1, 0), last: stop};
}

/** The width a month's label needs on the axis («gen 27»). */
export const MONTH_LABEL_PX = 44;

/** Every how many months the axis writes a label when a month is `slot` pixels wide: a divisor of 12, so January is one. */
export function monthLabelStep(slot: number): number {
    return [1, 2, 3, 4, 6].find((step) => step * slot >= MONTH_LABEL_PX) ?? 12;
}

/** Whether the axis writes the label of the month `key`, every `step` months from January. */
export function isLabelledMonth(key: string, step: number): boolean {
    return (Number(key.slice(5, 7)) - 1) % step === 0;
}

/** A click on a month: the month, or nothing when it was already the one chosen. */
export function nextMonthPick(selected: string | null, key: string): string | null {
    return selected === key ? null : key;
}

/** What a month's column is made of, from the axis up. */
export type MonthPieceKind = 'collected' | 'notRecorded' | 'notRecordedUnknown' | 'expected' | 'unknown';
export type PieceSymbol = '!' | '?';

/** One piece as it is drawn, in pixels above the axis. */
export interface PlacedPiece {
    kind: MonthPieceKind;
    bottom: number;
    height: number;
    /** The sign inside the piece; `null` when it has none, or when it stands above the column (`MonthStack.above`). */
    symbol: PieceSymbol | null;
    /** The sign stands on a disc in the card's colour: over the hatch it would not be readable. */
    disc: boolean;
}

export interface MonthStack {
    pieces: PlacedPiece[];
    /** The signs that found no room in their piece, from the column up. */
    above: PieceSymbol[];
    /** Where the next thing would stand, in pixels above the axis. */
    top: number;
}

/** The height of a piece without an amount: it is in no scale. */
const FIXED_PIECE_PX = 22;
/** The least a piece with an amount takes, so that a small one is seen. */
const MIN_PIECE_PX = 5;
/** What is left free above each piece, so that two pieces never touch. */
const PIECE_GAP_PX = 3;
/** The room a plain sign and a sign on its disc need. */
const SYMBOL_MIN_HEIGHT_PX = 16;
const SYMBOL_MIN_WIDTH_PX = 12;
const DISC_MIN_WIDTH_PX = 16;
/** The height of a line written above the column: a sign, the month's total. */
export const ABOVE_LINE_PX = 14;

/**
 * The column of a month, `width` pixels wide: what has an amount is in scale (`heightOf`), what has none has a fixed height. A
 * past coupon with no known amount has its own piece only when no amount of the month is not recorded (GR-D20).
 */
export function monthStack(bar: MonthBar, heightOf: (amount: number) => number, width: number): MonthStack {
    const stack: MonthStack = {pieces: [], above: [], top: 0};
    const add = (kind: MonthPieceKind, amount: number | null, sign: PieceSymbol | null) => {
        const slot = amount === null ? FIXED_PIECE_PX : Math.max(heightOf(amount), MIN_PIECE_PX);
        const height = slot - PIECE_GAP_PX;
        const disc = amount === null;
        const inside = sign !== null && (disc ? width >= DISC_MIN_WIDTH_PX : width >= SYMBOL_MIN_WIDTH_PX && height >= SYMBOL_MIN_HEIGHT_PX);
        stack.pieces.push({kind, bottom: stack.top, height, symbol: inside ? sign : null, disc: inside && disc});
        if (sign !== null && !inside) stack.above.push(sign);
        stack.top += slot;
    };
    if (bar.collected > 0) add('collected', bar.collected, null);
    if (bar.notRecorded > 0) add('notRecorded', bar.notRecorded, '!');
    else if (bar.notRecordedUnknown > 0) add('notRecordedUnknown', null, '!');
    if (bar.expected > 0) add('expected', bar.expected, null);
    if (bar.unknown > 0) add('unknown', null, '?');
    return stack;
}

/** The free space between a total and another one written at nearly its height, and between a total and a column beside it. */
const TOTAL_GAP_PX = 6;
const COLUMN_GAP_PX = 3;
/** A column this much taller than a total's own stands beside the text. */
const TALLER_PX = 2;

/** A month's column as the totals see it: where it ends, signs included, and how wide its total is (`null`: it has none). */
export interface TotalColumn {
    top: number;
    width: number | null;
}

/**
 * The months whose total is written, `slot` pixels a month (GR-D30). The tallest column chooses first, the earlier month at
 * equal height: a total is written unless its text would cover a taller column beside it, or a total already chosen at nearly
 * its height. Every month is asked, on screen or not, so scrolling changes nothing; the plot's edge is looked at when drawing.
 */
export function chosenTotals(columns: readonly TotalColumn[], slot: number, columnWidth: number): boolean[] {
    const chosen = columns.map(() => false);
    const order = columns.map((_, index) => index).sort((a, b) => columns[b].top - columns[a].top || a - b);
    for (const index of order) {
        const {top, width} = columns[index];
        if (width === null) continue;
        chosen[index] = columns.every((other, at) => {
            if (at === index) return true;
            const between = Math.abs(at - index) * slot - width / 2;
            if (other.top > top + TALLER_PX && between - columnWidth / 2 < COLUMN_GAP_PX) return false;
            return !chosen[at] || Math.abs(other.top - top) >= ABOVE_LINE_PX || between - (other.width ?? 0) / 2 >= TOTAL_GAP_PX;
        });
    }
    return chosen;
}

/**
 * The total written above a month, short: no cents from 1 up, the currency's symbol alone, «+» when an amount is missing from
 * it. The exact figure is in the tooltip. `null` when there is none, and with privacy on: it is an amount of the user's.
 */
export function monthTotalText(bar: MonthBar, currency: string): string | null {
    if (bar.total <= 0 || isPrivacyEnabled()) return null;
    const number = formatCurrencyAmountNumber(bar.total, {currency, sensitivity: 'personal', ...(bar.total >= 1 ? {minFraction: 0, maxFraction: 0} : {})});
    return `${number} ${currencyParts(currency).symbol || currency}${isTotalPartial(bar) ? ' +' : ''}`;
}

/** Whether a coupon of the month has no known amount: its total is then a part of the whole. */
export function isTotalPartial(bar: MonthBar): boolean {
    return bar.unknown > 0 || bar.notRecordedUnknown > 0;
}

/**
 * The top of the value axis: the largest total, raised until every column, with the signs and the total written above it, stays
 * inside `plotHeight`. 1 when no month has an amount.
 */
export function axisTop(bars: readonly MonthBar[], plotHeight: number, withTotals: boolean): number {
    const largest = Math.max(...bars.map((bar) => bar.total), 0);
    if (largest <= 0) return 1;
    const fits = (top: number) =>
        bars.every((bar) => {
            // Width 0: every sign above its column, the tallest a month can be.
            const stack = monthStack(bar, (amount) => (amount / top) * plotHeight, 0);
            const lines = stack.above.length + (withTotals && bar.total > 0 ? 1 : 0);
            return stack.top + lines * ABOVE_LINE_PX <= plotHeight;
        });
    let top = largest;
    // A plot too low for the fixed pieces alone never fits them: the steps end, and the drawing is cut at the top.
    for (let step = 0; step < AXIS_STEPS && !fits(top); step += 1) top *= AXIS_STEP;
    return top;
}

const AXIS_STEP = 1.02;
const AXIS_STEPS = 80;
