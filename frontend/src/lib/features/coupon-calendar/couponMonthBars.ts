/**
 * The bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37): one bar a month, from the report's `months`.
 * Pure: no ECharts, no translation, no sum — the route gives every month's collected, its expected not yet collected and how
 * many coupons are still to be fixed; this only turns its decimal strings into the numbers a bar is drawn with.
 *
 * - full = collected, hollow with a border = expected, dashed = one or more coupons still to be fixed (PF-D42);
 * - the part from bonds in another currency goes in the tooltip, never in the bar's height (it is already in it);
 * - the window opens on the month of «da» … the month of «a» + 24 months (PF-D35); the bars go on to the last maturity;
 * - a month is chosen by its key (`YYYY-MM`); a second click on it chooses nothing.
 */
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

/** One bar per month of the section, in its order. */
export function monthBars(calendar: PortfolioCouponCalendar): MonthBar[] {
    return (calendar.months ?? []).map((month) => ({
        key: monthKey(month.year, month.month),
        year: month.year,
        month: month.month,
        collected: Number(month.collected),
        expected: Number(month.expected),
        unknown: month.unknown,
        otherCollected: Number(month.other_currencies_collected),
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

/** A click on a month: the month, or nothing when it was already the one chosen. */
export function nextMonthPick(selected: string | null, key: string): string | null {
    return selected === key ? null : key;
}
