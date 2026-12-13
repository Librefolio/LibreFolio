/**
 * buttonsFit — the buttons of a footer on one row when they fit, in a column when they do not (lane 66, DLG-2). The rule
 * is «fit or not», never a screen width: the same three buttons may fit in English and not in French.
 *
 *   - `fitsInRow(widths, gap, available)`: pure; the natural widths plus the gaps between them against the room.
 *   - `columnOrder(buttons)`: pure; in a column «Cancel» comes first, then from the least to the most destructive tone
 *     (primary, warning, danger), so the button that loses work is last. 📌 Two buttons of one tone keep the order given.
 *   - `buttonsFit(node, {onchange, key?})`: a Svelte action on the footer. It measures the footer's children at their
 *     natural width — shrink off, `max-content`, whatever layout they are drawn in (stretched in a column, squeezed in a
 *     row) — and reports `row` or `column`: once at mount, then when the footer is resized (`ResizeObserver`, reported
 *     on the next frame, so the change it causes never re-enters the observer) and when its parameters change (`key`:
 *     the labels). A layout is reported only when it changes. Without `ResizeObserver` (jsdom) it reports nothing and
 *     the caller keeps its row.
 *
 * The caller draws the layout itself: in a column it changes the order in the DOM (the Tab order follows what is seen),
 * never `order` in CSS, and publishes `data-layout`.
 */

export type ButtonsLayout = 'row' | 'column';
export type ButtonTone = 'cancel' | 'primary' | 'warning' | 'danger';

/** Under one pixel is rounding, not overflow. */
const HAIR_PX = 1;

/** The widths plus the gaps fit the room. No room measured (no layout) or a single button: they fit. */
export function fitsInRow(widths: readonly number[], gap: number, available: number): boolean {
    if (widths.length < 2 || available <= 0) return true;
    const needed = widths.reduce((sum, w) => sum + w, 0) + gap * (widths.length - 1);
    return needed <= available + HAIR_PX;
}

const RANK: Record<ButtonTone, number> = {cancel: 0, primary: 1, warning: 2, danger: 3};

/** «Cancel» first, then from the least to the most destructive; ties in the order given (a stable sort). */
export function columnOrder<T extends {tone: ButtonTone}>(buttons: readonly T[]): T[] {
    return buttons
        .map((button, index) => ({button, index}))
        .sort((a, b) => RANK[a.button.tone] - RANK[b.button.tone] || a.index - b.index)
        .map(({button}) => button);
}

/** The footer's layout from its children at their natural width. Leaves every inline style as it found it. */
export function measureButtonsLayout(node: HTMLElement): ButtonsLayout {
    const items = Array.from(node.children) as HTMLElement[];
    if (items.length < 2) return 'row';
    const nodeStyle = {direction: node.style.flexDirection, wrap: node.style.flexWrap};
    const saved = items.map((el) => ({flex: el.style.flex, width: el.style.width}));
    node.style.flexDirection = 'row';
    node.style.flexWrap = 'nowrap';
    for (const el of items) {
        el.style.flex = 'none';
        el.style.width = 'max-content';
    }
    // Layout widths, not `getBoundingClientRect`: the modal opens with a scale transition.
    const widths = items.map((el) => el.offsetWidth);
    const style = getComputedStyle(node);
    const gap = parseFloat(style.columnGap) || 0;
    const available = node.clientWidth - (parseFloat(style.paddingLeft) || 0) - (parseFloat(style.paddingRight) || 0);
    items.forEach((el, i) => {
        el.style.flex = saved[i].flex;
        el.style.width = saved[i].width;
    });
    node.style.flexDirection = nodeStyle.direction;
    node.style.flexWrap = nodeStyle.wrap;
    return fitsInRow(widths, gap, available) ? 'row' : 'column';
}

export interface ButtonsFitParams {
    onchange: (layout: ButtonsLayout) => void;
    /** Anything that changes the buttons' natural widths (their labels): a new value measures again. */
    key?: unknown;
}

export function buttonsFit(node: HTMLElement, initial: ButtonsFitParams) {
    let params = initial;
    if (typeof ResizeObserver === 'undefined') {
        return {
            update(next: ButtonsFitParams) {
                params = next;
            },
        };
    }
    let reported: ButtonsLayout | null = null;
    let frame = 0;

    function report(layout: ButtonsLayout) {
        if (layout === reported) return;
        reported = layout;
        params.onchange(layout);
    }

    report(measureButtonsLayout(node));
    const observer = new ResizeObserver(() => {
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => report(measureButtonsLayout(node)));
    });
    observer.observe(node);

    return {
        update(next: ButtonsFitParams) {
            params = next;
            report(measureButtonsLayout(node));
        },
        destroy() {
            observer.disconnect();
            cancelAnimationFrame(frame);
        },
    };
}
