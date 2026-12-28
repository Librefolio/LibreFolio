/**
 * What the header of the holder's coupon calendar shows (lot GR-7b): the next payment and the bar of the two figures. Pure: no
 * translation, and no financial sum. Every amount is the route's; the one ratio here is the width of a piece of the bar.
 */
import type {MineRow, PortfolioCouponCalendar} from './portfolioCoupons';

export interface NextPayment {
    row: MineRow;
    /** The other bonds that pay on the same day. Their amounts are not added: each is in its bond's currency. */
    others: number;
    /** Gross, in the bond's currency: expected, or collected when only that is known. */
    amount: string | null;
    /** Why there is no amount: still to be fixed, or a past day whose amount nobody knows. */
    unknown: 'toBeFixed' | 'notKnown' | null;
}

/**
 * The next payment from «a». The route marks the next one of **each** bond (`is_next`), so the earliest day wins; of the bonds
 * that pay on that day the first by name is shown, the others are counted (GR-D21).
 */
export function nextPayment(rows: readonly MineRow[], today: string): NextPayment | null {
    const marked = rows.filter((row) => row.isNext);
    if (marked.length === 0) return null;
    const day = marked.reduce((first, row) => (row.payDate < first ? row.payDate : first), marked[0].payDate);
    const sameDay = rows.filter((row) => row.payDate === day).toSorted((a, b) => a.bondName.localeCompare(b.bondName));
    const [row] = sameDay;
    const amount = row.expected ?? row.collected;
    return {row, others: sameDay.length - 1, amount, unknown: amount !== null ? null : day >= today ? 'toBeFixed' : 'notKnown'};
}

/** The pieces of the bar, as numbers to draw. */
export interface HeaderBar {
    /** «Incassato nel periodo», gross. */
    collected: number;
    /** «Attesi nei prossimi 12 mesi», gross. */
    expected: number;
    /** The share of `expected` already collected, from 0 to 1: drawn inside its piece, never beside it (PF-D64). */
    already: number;
    /** How many coupons of the 12 months are still to be fixed. */
    unknown: number;
}

/** The bar of the header; `null` when there is nothing to draw. */
export function headerBar(calendar: PortfolioCouponCalendar): HeaderBar | null {
    const collected = Number(calendar.period_collected.gross);
    const expected = Number(calendar.next_12_months.expected);
    const unknown = calendar.next_12_months.unknown;
    if (collected <= 0 && expected <= 0 && unknown <= 0) return null;
    // More than expected may have come in: the piece is then full, not longer.
    const already = expected > 0 ? Math.min(Math.max(Number(calendar.next_12_months.collected) / expected, 0), 1) : 0;
    return {collected, expected, already, unknown};
}
