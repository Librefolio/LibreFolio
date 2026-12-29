/**
 * The widths of the Targets step's table, and whether its bars have room (question 12 of release 1.5; the developer, 29/12).
 *
 * The table keeps every column at its minimum width and scrolls sideways when their sum passes its card; the pinned tick
 * column then covers the start of the names. The bars only repeat «Now» and «Target %» as a picture, so they are the column
 * that steps aside: below `barsNeed()` they start hidden. The minimums are here once, read by the columns and by the sum.
 */

/** A column's minimum on a wide screen, in px. */
export const TARGETS_MIN = {
    /** Six px under 160: with them the PAC keeps its bars in the 702 px card of a 1280 px screen, in Spanish too. A longer name scrolls by itself. */
    asset: 154,
    /** Its title, which the table never cuts, makes it wider: see `BARS_AND_ACTIONS`. */
    bar: 100,
    /** «Aujourd’hui», the widest title, 87 px with its padding. */
    now: 88,
    target: 128,
    limits: 176,
} as const;

/** The ticks (the checkbox 24, the gap 4, the filter 20, the padding 16) and the card's two borders, in px. */
export const TICKS_AND_BORDERS = 64 + 2;

/**
 * The bars and the actions together, in px: both are as wide as their title. The widest pair of one language is Spanish,
 * «DISTRIBUCIÓN» 106.3 and «Acciones» 69.9 with their padding (Italian 166, English 167, French 161), and not the widest
 * title of each, which no language shows together. Measured in Noto Sans: a wider font may still scroll a few px.
 */
export const BARS_AND_ACTIONS = 177;

/** The narrowest card, in px, that holds every column with the bars in: 789 with «Now» (the Rebalancer), 701 without (the PAC). */
export function barsNeed(showNow: boolean): number {
    return TICKS_AND_BORDERS + TARGETS_MIN.asset + (showNow ? TARGETS_MIN.now : 0) + TARGETS_MIN.target + TARGETS_MIN.limits + BARS_AND_ACTIONS;
}

/**
 * Whether a card `width` px wide is too narrow for the bars; a width of 0 is a card not drawn yet. One threshold both ways:
 * hiding a column does not change the card's width, nor does the page's scrollbar, whose room is always kept (`app.css`).
 */
export function barsLackRoom(width: number, showNow: boolean): boolean {
    return width > 0 && width < barsNeed(showNow);
}
