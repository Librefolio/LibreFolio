/**
 * Where a Tooltip's body goes (FS-P4: placed by the shared engine, `anchoredPlacement`). Pure: the boxes in viewport
 * pixels in, the body's top-left corner out; reading the DOM stays in `Tooltip.svelte`.
 *
 * Against its trigger: on the asked side, centred on the trigger, 8 px from it. Above or below, it flips to the other
 * side when it does not fit; on the left or the right, to the other side when that fits, else below. Always at least
 * 10 px from every viewport edge; a body larger than the viewport starts at the near edges.
 *
 * Against an `anchor` (77 SEL-M: the reason of a disabled item of a row menu goes against the whole menu): beside the
 * anchor, the asked side first (right unless `left` is asked) then the other, level with the trigger; with no room on
 * either side, above the anchor, else below it: never over it.
 */
import {anchoredPlacement, type AnchorFrame, type Side, type Size} from '$lib/utils/layout/anchoredPlacement';

/** Between the trigger (or the anchor) and the body. */
const GAP = 8;
/** Kept between the body and the viewport's edges. */
const EDGE = 10;

const OPTIONS = {flip: 'fit', align: 'center', gap: GAP, margin: EDGE, clampMain: true} as const;

export function tooltipPlacement(trigger: AnchorFrame, anchor: AnchorFrame | null, body: Size, viewport: Size, position: Side): {left: number; top: number} {
    if (!anchor) {
        const horizontal = position === 'left' || position === 'right';
        return anchoredPlacement(trigger, body, viewport, {...OPTIONS, side: position, fallback: horizontal ? 'bottom' : undefined});
    }
    // Beside the anchor and level with the trigger: the anchor's sides, the trigger's height.
    const besideFrame = {left: anchor.left, right: anchor.right, top: trigger.top, bottom: trigger.bottom};
    const beside = anchoredPlacement(besideFrame, body, viewport, {...OPTIONS, side: position === 'left' ? 'left' : 'right', fallback: 'top'});
    if (beside.side === 'left' || beside.side === 'right') return beside;
    return anchoredPlacement(anchor, body, viewport, {...OPTIONS, side: 'top', fallback: 'bottom'});
}
