/**
 * A row that scrolls sideways inside its box: which sides hide more of it, and how one item is kept whole in view.
 * Shared by the scrollable `TabBar` and the Risk tab's bar of names.
 */

export type SideFade = 'none' | 'start' | 'end' | 'both';

/** A mask on the sides that hide items. No colour: the mask only takes alpha, so the fade follows the box's own roles in
 *  both themes. Whole literals, so Tailwind generates each class. */
export const SIDE_FADE_CLASSES: Record<SideFade, string> = {
    none: '',
    start: 'mask-l-from-[calc(100%-1.5rem)]',
    end: 'mask-r-from-[calc(100%-1.5rem)]',
    both: 'mask-l-from-[calc(100%-1.5rem)] mask-r-from-[calc(100%-1.5rem)]',
};

/** Which sides hide items now: more on the left once scrolled, more on the right while the row is wider. */
export function sideFade(scroller: HTMLElement): SideFade {
    const start = scroller.scrollLeft > 1;
    const end = scroller.scrollLeft + scroller.clientWidth < scroller.scrollWidth - 1;
    return start && end ? 'both' : start ? 'start' : end ? 'end' : 'none';
}

/** The width of the fade in px — `SIDE_FADE_CLASSES` draws it over 1.5rem: a revealed item keeps that much from a side that fades. */
function fadeWidth(): number {
    const root = parseFloat(getComputedStyle(document.documentElement).fontSize);
    return 1.5 * (Number.isFinite(root) && root > 0 ? root : 16);
}

/**
 * Scrolls the row — never the page — just enough to show `item` whole and clear of the fade (the designer's point 33): at
 * least the fade's width from a side where more items stay hidden, nothing from a side the row cannot scroll any further.
 * A position that already shows it so stays as the user left it. An item wider than the box keeps its start in view.
 */
export function revealInRow(scroller: HTMLElement, item: HTMLElement): void {
    const bar = scroller.getBoundingClientRect();
    const box = item.getBoundingClientRect();
    const margin = fadeWidth();
    const current = scroller.scrollLeft;
    const width = scroller.clientWidth;
    const maxScroll = scroller.scrollWidth - width;
    // The item's edges in the row's own coordinates, whatever the box shows of it now
    const start = box.left - bar.left + current;
    const end = box.right - bar.left + current;
    const leftClear = (target: number) => start >= target + (target > 1 ? margin : 0);
    const rightClear = (target: number) => end <= target + width - (target < maxScroll - 1 ? margin : 0);
    if (leftClear(current) && rightClear(current)) return;
    let target = leftClear(current) ? Math.min(maxScroll, end + margin - width) : Math.max(0, start - margin);
    if (!leftClear(target)) target = Math.max(0, start - margin);
    scroller.scrollLeft = target;
}
