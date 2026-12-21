/**
 * anchoredPlacement.ts — the one placement engine of the app's floating panels (FS-B12).
 *
 * Menus, selects, date pickers, filters and the tooltip each wrote their own "where does my panel go" (some fifteen
 * copies). They differ only on purpose, and every difference is a parameter here:
 * - the side and how it is chosen: never flipped, flipped when the panel does not fit, or flipped towards the larger
 *   room (`flip`);
 * - the distance kept from the viewport's edges (`margin`): 8 px for most, 20 px for `SimpleSelect`, 80 px for
 *   `SearchSelect` so its list never covers a modal's footer (Bugfix-3 §U15) — and on the other axis its own distance
 *   when it differs (`crossMargin`: `SearchSelect` keeps 8 px from the sides);
 * - a list that counts its room in whole rows (`roomStep`): `SearchSelect` picks its side by the rows that fit;
 * - the clamp inside the viewport: always on the cross axis, on the main axis only on request (`clampMain`, the
 *   tooltip and the fixed toolbar dropdowns);
 * - an anchor that is a point instead of an element (`pointAnchor`, a context menu at the pointer).
 *
 * Pure on purpose: an anchor's frame, a panel's size and a viewport in, numbers out. jsdom has no layout, so the
 * geometry is tested with numbers (`anchoredPlacement.test.ts`); reading the DOM is `anchoredPanel.ts`. Each component
 * keeps its own look: the engine only says where.
 *
 * Popover and anchor positioning will come in here, in this one place, once they are Baseline Widely available (T1c).
 */

export type Side = 'top' | 'bottom' | 'left' | 'right';
export type Align = 'start' | 'center' | 'end';

/** The anchor's frame in viewport pixels: an element's `getBoundingClientRect()`, or a point (`pointAnchor`). */
export interface AnchorFrame {
    top: number;
    right: number;
    bottom: number;
    left: number;
}

export interface Size {
    width: number;
    height: number;
}

export interface PlacementOptions {
    /** The side of the anchor the panel opens on, before any flip. */
    side: Side;
    /**
     * How the side may change:
     * - `none` (default): never;
     * - `fit`: when the panel does not fit on `side`, the opposite side if it fits there, else `fallback`. A panel not
     *   measured yet (size 0 on the main axis) always fits;
     * - `room`: the opposite side when the room on `side` is under `enoughRoom` and the opposite room is larger.
     */
    flip?: 'none' | 'fit' | 'room';
    /** For `room`: the room that is enough to stay. Default: the panel's own size on the main axis. */
    enoughRoom?: number;
    /**
     * For `room`: compare the rooms (and `enoughRoom`) in whole steps of this size, the rows of a list, so a side with
     * the same rows as the other but a few pixels more does not win. `room` itself stays in pixels.
     */
    roomStep?: number;
    /** For `fit`: the side taken when neither `side` nor its opposite fits. Default: the opposite side. */
    fallback?: Side;
    /** Where the panel sits along the anchor: its start edge, its centre, or its end edge. Default `start`. */
    align?: Align;
    /** Between the anchor and the panel. Default 4. */
    gap?: number;
    /** Kept between the panel and the viewport's edges on the main axis (and the cross axis without `crossMargin`). Default 8. */
    margin?: number;
    /** Kept between the panel and the viewport's edges on the cross axis. Default: `margin`. */
    crossMargin?: number;
    /** Keep the panel inside the margin on the main axis too (the cross axis always is). Default false. */
    clampMain?: boolean;
}

export interface Placement {
    side: Side;
    left: number;
    top: number;
    /** From the viewport's bottom edge to the panel's bottom edge: a panel of unknown height opening above is anchored by it. */
    bottom: number;
    /** The room on the chosen side, from the anchor's edge to the margin: the most the panel can grow there (gap included). */
    room: number;
}

const OPPOSITE: Record<Side, Side> = {top: 'bottom', bottom: 'top', left: 'right', right: 'left'};

/** A point as an anchor (a context menu at the pointer). */
export function pointAnchor(x: number, y: number): AnchorFrame {
    return {top: y, right: x, bottom: y, left: x};
}

/**
 * `value` kept between `min` and `max`; the minimum when the range is empty, so a panel larger than the viewport starts
 * at the near edge, its beginning in view.
 */
function clampFromStart(value: number, min: number, max: number): number {
    return max < min ? min : Math.min(Math.max(value, min), max);
}

const isVertical = (side: Side): boolean => side === 'top' || side === 'bottom';

/** Where a panel of size `panel` goes against `anchor`, inside `viewport`. */
export function anchoredPlacement(anchor: AnchorFrame, panel: Size, viewport: Size, options: PlacementOptions): Placement {
    const {flip = 'none', align = 'start', gap = 4, margin = 8, clampMain = false} = options;
    const crossMargin = options.crossMargin ?? margin;

    const roomOn = (side: Side): number => {
        if (side === 'bottom') return viewport.height - anchor.bottom - margin;
        if (side === 'top') return anchor.top - margin;
        if (side === 'right') return viewport.width - anchor.right - margin;
        return anchor.left - margin;
    };
    const mainSize = (side: Side): number => (isVertical(side) ? panel.height : panel.width);
    const fits = (side: Side): boolean => mainSize(side) === 0 || gap + mainSize(side) <= roomOn(side);

    let side = options.side;
    const opposite = OPPOSITE[side];
    if (flip === 'fit' && !fits(side)) {
        side = fits(opposite) ? opposite : (options.fallback ?? opposite);
    } else if (flip === 'room') {
        const steps = (px: number): number => (options.roomStep ? Math.floor(px / options.roomStep) : px);
        const enough = steps(options.enoughRoom ?? mainSize(side));
        if (steps(roomOn(side)) < enough && steps(roomOn(opposite)) > steps(roomOn(side))) side = opposite;
    }

    let left: number;
    let top: number;
    if (isVertical(side)) {
        top = side === 'bottom' ? anchor.bottom + gap : anchor.top - gap - panel.height;
        left = align === 'start' ? anchor.left : align === 'end' ? anchor.right - panel.width : (anchor.left + anchor.right) / 2 - panel.width / 2;
        left = clampFromStart(left, crossMargin, viewport.width - panel.width - crossMargin);
        if (clampMain) top = clampFromStart(top, margin, viewport.height - panel.height - margin);
    } else {
        left = side === 'right' ? anchor.right + gap : anchor.left - gap - panel.width;
        top = align === 'start' ? anchor.top : align === 'end' ? anchor.bottom - panel.height : (anchor.top + anchor.bottom) / 2 - panel.height / 2;
        top = clampFromStart(top, crossMargin, viewport.height - panel.height - crossMargin);
        if (clampMain) left = clampFromStart(left, margin, viewport.width - panel.width - margin);
    }

    return {side, left, top, bottom: viewport.height - top - panel.height, room: roomOn(side)};
}
