/**
 * A double click, or a double tap, on something a chart drew: two of its `click` events on the same thing, close in time.
 * ECharts sends a `click` for every press, whatever the pointer; a browser's own `dblclick` after two taps is not something to
 * count on.
 *
 * @module charts/doublePress
 */

/** The longest wait between the two presses. */
export const DOUBLE_PRESS_MS = 400;

/** One detector per chart. Feed it what was pressed: `true` on the second press of the same thing; the next one starts over. */
export function createDoublePress(): (pressed: string) => boolean {
    let last: {pressed: string; at: number} | null = null;
    return (pressed) => {
        const at = Date.now();
        const double = last !== null && last.pressed === pressed && at - last.at <= DOUBLE_PRESS_MS;
        last = double ? null : {pressed, at};
        return double;
    };
}
