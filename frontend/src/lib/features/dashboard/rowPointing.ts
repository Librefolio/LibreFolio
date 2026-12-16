/**
 * Which row of a positions table the user points at, for the charts below it to light up (the Holdings and the
 * Period tables of the Dashboard), as the pie and the map follow the Allocation table.
 *
 * The rows are `DataTable`'s, so the mouse and the focus are followed from the element around them. A finger points
 * at nothing (a tap selects, it never leaves a slice lit), and the focus counts only when it shows (the keyboard,
 * not a click). The mouse wins over the focus while it is on a row.
 */

/** The row pointed at: its chart key (`makePositionKey`), its asset and the name shown. */
export interface PointedPosition {
    key: string;
    assetId: number;
    assetName: string;
}

/**
 * Follows the rows inside `element` and tells `onPoint` which position is pointed at (`null` for none), once per change.
 * `positionOf` reads a row by its `data-row-id`. Returns the teardown, which points at nothing.
 */
export function watchPointedRow(element: HTMLElement, positionOf: (rowId: string) => PointedPosition | null, onPoint: (position: PointedPosition | null) => void): () => void {
    let hovered: PointedPosition | null = null;
    let focused: PointedPosition | null = null;
    let sent: string | null = null;

    const under = (target: EventTarget | null): PointedPosition | null => {
        const rowId = target instanceof Element ? target.closest('tr[data-row-id]')?.getAttribute('data-row-id') : null;
        return rowId ? positionOf(rowId) : null;
    };
    const publish = () => {
        const position = hovered ?? focused;
        const key = position?.key ?? null;
        if (key === sent) return;
        sent = key;
        onPoint(position);
    };
    const over = (event: PointerEvent) => {
        if (event.pointerType !== 'mouse') return;
        hovered = under(event.target);
        publish();
    };
    const leave = () => {
        hovered = null;
        publish();
    };
    const focusIn = (event: FocusEvent) => {
        focused = event.target instanceof Element && event.target.matches(':focus-visible') ? under(event.target) : null;
        publish();
    };
    const focusOut = () => {
        focused = null;
        publish();
    };

    element.addEventListener('pointerover', over);
    element.addEventListener('pointerleave', leave);
    element.addEventListener('focusin', focusIn);
    element.addEventListener('focusout', focusOut);
    return () => {
        element.removeEventListener('pointerover', over);
        element.removeEventListener('pointerleave', leave);
        element.removeEventListener('focusin', focusIn);
        element.removeEventListener('focusout', focusOut);
        // The table goes (another view): nothing is pointed any more.
        hovered = focused = null;
        publish();
    };
}
