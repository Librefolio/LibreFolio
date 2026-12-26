/**
 * The bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37): one bar a month, from the report's `months`.
 * Pure: no ECharts, no translation — the route gives every month's collected, its expected not yet collected and how many
 * coupons are still to be fixed; this turns its decimal strings into the numbers a bar is drawn with.
 *
 * - full = collected, hollow with a border = expected, dashed = one or more coupons still to be fixed (PF-D42);
 * - the part from bonds in another currency goes in the tooltip, never in the bar's height (it is already in it);
 * - the window opens on the month of «da» … the month of «a» + 24 months (PF-D35), cut to the months that keep a bar
 *   readable at the chart's width, then from last month (`openingWindow`); the bars go on to the last maturity, reached by
 *   scrolling and zooming;
 * - a month is chosen by its key (`YYYY-MM`); a second click on it chooses nothing.
 */
import {itemsThatFit} from '$lib/components/charts/itemsThatFit';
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
    /** Expected in the month and not collected, in the report's currency, as a number to draw. */
    expected: number;
    /** How many of the month's coupons are still to be fixed. */
    unknown: number;
    /** The part of `collected` and `expected` from bonds in another currency (for the tooltip). */
    otherCollected: number;
    otherExpected: number;
}

/**
 * One bar per month of the section, in its order.
 *
 * The route tells the past days not recorded (`not_recorded…`) from the days to come (`expected`, `unknown`); the bars do
 * not yet: they draw both as expected, so the two halves are added here, to draw. TEMPORARY, until the bars give the not
 * recorded its own piece (lot GR-7b): then each field is read alone and no sum stays in this file.
 */
export function monthBars(calendar: PortfolioCouponCalendar): MonthBar[] {
    return (calendar.months ?? []).map((month) => ({
        key: monthKey(month.year, month.month),
        year: month.year,
        month: month.month,
        collected: Number(month.collected),
        expected: Number(month.expected) + Number(month.not_recorded),
        unknown: month.unknown + month.not_recorded_unknown,
        otherCollected: Number(month.other_currencies_collected),
        otherExpected: Number(month.other_currencies_expected) + Number(month.other_currencies_not_recorded),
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
