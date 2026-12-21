/**
 * Where a context menu goes, from the point that opened it (FS-P3: placed by the engine, `anchoredPlacement`, with
 * a point anchor; one call per axis, since each axis flips on its own).
 *
 * A finger's menu (85 BTN-0, the developer's phone test of 24/11/2026): a menu opened at the point of a long press,
 * drawn to its right and below, sits under the thumb. A finger's menu goes:
 * - horizontally: to the LEFT of the finger (its right edge a gap short of the point); centred on the finger when the
 *   room on the left is not enough; always inside the viewport;
 * - vertically: ABOVE the finger (its bottom edge a gap short of the point); below only when there is no room above.
 *
 * A mouse's menu (`pointerMenuPosition`): to the right of the point and below it; to the left of the point when it would
 * cross the right edge, above it when it would cross the bottom edge, each axis on its own; never past the top or left
 * edge.
 *
 * Pure on purpose: jsdom has no layout, so the geometry is tested here with numbers.
 */
import {anchoredPlacement, pointAnchor} from '$lib/utils/layout/anchoredPlacement';

/** Room between the finger's point and the menu, so the fingertip does not cover its edge. */
export const FINGER_GAP_PX = 12;
/** The menu never touches the viewport's edge. */
export const VIEWPORT_PAD_PX = 8;

export interface Size {
    width: number;
    height: number;
}

export interface FingerMenuPosition {
    left: number;
    top: number;
    horizontal: 'left' | 'centre';
    vertical: 'above' | 'below';
}

/**
 * The top-left corner of a menu of size `menu`, opened by a finger at `point`, in a viewport of size `viewport`.
 *
 * A menu wider (or taller) than the viewport starts at the near edge, its beginning in view and the rest reached by
 * scrolling: the engine's clamp lets the near edge win, as `OnboardingCoachmark.svelte` places its card (D0-bis, FE-B8).
 */
export function fingerMenuPosition(point: {x: number; y: number}, menu: Size, viewport: Size): FingerMenuPosition {
    const anchor = pointAnchor(point.x, point.y);
    const leftOfFinger = anchoredPlacement(anchor, menu, viewport, {side: 'left', gap: FINGER_GAP_PX, margin: VIEWPORT_PAD_PX});
    const horizontal = FINGER_GAP_PX + menu.width <= leftOfFinger.room ? 'left' : 'centre';
    const vertical = anchoredPlacement(anchor, menu, viewport, {side: 'top', flip: 'fit', fallback: 'bottom', align: 'center', gap: FINGER_GAP_PX, margin: VIEWPORT_PAD_PX, clampMain: true});
    return {
        left: horizontal === 'left' ? leftOfFinger.left : vertical.left,
        top: vertical.top,
        horizontal,
        vertical: vertical.side === 'top' ? 'above' : 'below',
    };
}

/** The top-left corner of a menu of size `menu`, opened by a mouse (or a key) at `point`, in a viewport of size `viewport`. */
export function pointerMenuPosition(point: {x: number; y: number}, menu: Size, viewport: Size): {left: number; top: number} {
    const anchor = pointAnchor(point.x, point.y);
    const across = anchoredPlacement(anchor, menu, viewport, {side: 'right', flip: 'fit', gap: 0, margin: 0, clampMain: true});
    const down = anchoredPlacement(anchor, menu, viewport, {side: 'bottom', flip: 'fit', gap: 0, margin: 0, clampMain: true});
    return {left: across.left, top: down.top};
}
