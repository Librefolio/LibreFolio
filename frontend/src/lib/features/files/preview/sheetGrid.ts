/**
 * The pure parts of the spreadsheet preview's grid (cheetah-grid): the pinned font, the column letters and the two
 * measures behind «double-click a header to widen its column».
 */

export type CheetahGridInstance = {
    dispose?: () => void;
    makeVisibleCell?: (col: number, row: number) => void;
    setColWidth?: (col: number, width: number) => void;
    getCellRect?: (col: number, row: number) => {left: number; width: number};
    getElement?: () => HTMLElement;
    invalidate?: () => void;
    /** Recompute the grid's own idea of how wide its content is. */
    updateSize?: () => void;
    /** Re-fit the scrollbars to that width. */
    updateScroll?: () => boolean;
    scrollLeft?: number;
    listen?: (type: string, listener: (event: {col: number; row: number; event: MouseEvent}) => void) => void;
};

export type CheetahGridModule = {
    ListGrid: new (options: Record<string, unknown>) => CheetahGridInstance;
    themes?: {MATERIAL_DESIGN?: {extends?: (patch: Record<string, unknown>) => unknown}};
};

/** The row-number column stays put while the rest scrolls. */
export const FROZEN_COL_COUNT = 1;

/**
 * The grid's text font, pinned rather than left to the library's default.
 *
 * {@link fitColumnWidth} measures text with a canvas ruler, and a ruler set to a
 * different font than the one being drawn is not a ruler: measuring 13px type that
 * renders at 16px cut roughly a fifth off every column, which is exactly the tail
 * of a long sentence going missing. Naming the font makes the two agree by
 * construction. The value is cheetah-grid's own fallback, so nothing changes on
 * screen — only the measurement becomes true.
 */
export const GRID_FONT = '16px sans-serif';

/** Left + right cell padding to leave around the widest value. */
const CELL_PADDING_PX = 24;

/** How close to a column border still counts as a click *on* the border. */
const BORDER_GRAB_PX = 6;

export function spreadsheetColumnLabel(index: number): string {
    let label = '';
    let current = index;

    do {
        label = String.fromCharCode(65 + (current % 26)) + label;
        current = Math.floor(current / 26) - 1;
    } while (current >= 0);

    return label;
}

/**
 * Column a header double-click means to resize.
 *
 * On the border between A and B the grid reports whichever cell owns that exact
 * pixel, so the same gesture resizes A or B depending on where the pointer landed
 * by a pixel. A spreadsheet has no such doubt: the border belongs to the column on
 * its left, so a click within {@link BORDER_GRAB_PX} of a cell's left edge is read
 * as a click on the previous column.
 */
export function columnAtBorder(grid: CheetahGridInstance, col: number, event: MouseEvent): number {
    if (col <= 0) return col;
    const element = grid.getElement?.();
    const rect = grid.getCellRect?.(col, 0);
    if (!element || !rect) return col;
    // Frozen columns do not move with the horizontal scroll, so only the scrollable
    // ones need it added back to reach the grid's own coordinate space.
    const scrolled = col >= FROZEN_COL_COUNT ? (grid.scrollLeft ?? 0) : 0;
    const pointer = event.clientX - element.getBoundingClientRect().left + scrolled;
    return pointer - rect.left <= BORDER_GRAB_PX ? col - 1 : col;
}

/** Shared text ruler for {@link fitColumnWidth} — creating a canvas per column is waste. */
let textRuler: CanvasRenderingContext2D | null = null;

/**
 * Width that shows the longest value in a column in full, header included, within
 * limits: a column narrower than its header is unreadable, and one wider than the
 * modal pushes everything else off screen.
 */
export function fitColumnWidth(col: number, records: Record<string, string | number>[], cols: number): number {
    if (!textRuler) textRuler = document.createElement('canvas').getContext('2d');
    if (!textRuler) return 140;
    textRuler.font = GRID_FONT;
    const field = col === 0 ? '__rowNumber' : `c${col - 1}`;
    const caption = col === 0 ? '#' : spreadsheetColumnLabel(Math.min(col - 1, cols - 1));
    let widest = textRuler.measureText(caption).width;
    for (const record of records) {
        const width = textRuler.measureText(String(record[field] ?? '')).width;
        if (width > widest) widest = width;
    }
    return Math.min(720, Math.max(56, Math.ceil(widest) + CELL_PADDING_PX));
}
