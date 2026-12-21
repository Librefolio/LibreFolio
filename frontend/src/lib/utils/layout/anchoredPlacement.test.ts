/**
 * anchoredPlacement — the one placement engine of the floating panels (FS-B12).
 *
 * Pure numbers: an anchor's frame, a panel's size and a viewport in, a position, a side and the room out. What is pinned:
 * - the four sides, each against its own edge, and the three alignments;
 * - the three ways of choosing the side: never flip, flip when the panel does not fit (with a fallback), flip towards
 *   the larger room;
 * - the clamp inside the viewport, on the cross axis always and on the main axis on request, the near edge winning;
 * - the two edge distances the selects keep on purpose (20 and 80 px, Bugfix-3 §U15);
 * - an anchor that is a point (a context menu at the pointer).
 */
import {describe, expect, it} from 'vitest';
import {anchoredPlacement, pointAnchor, type AnchorFrame, type PlacementOptions} from './anchoredPlacement';

const VIEWPORT = {width: 1000, height: 800};
const PANEL = {width: 200, height: 100};

/** A 100 × 40 anchor with its top-left corner at (`left`, `top`). */
const at = (left: number, top: number, width = 100, height = 40): AnchorFrame => ({left, top, right: left + width, bottom: top + height});

const BELOW: PlacementOptions = {side: 'bottom', gap: 4, margin: 8};

describe('anchoredPlacement — the four sides', () => {
    it('bottom: under the anchor, the gap between them', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, BELOW)).toMatchObject({side: 'bottom', left: 300, top: 344});
    });

    it('top: over the anchor, its bottom edge the gap short of it', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'top'})).toMatchObject({side: 'top', left: 300, top: 196});
    });

    it('right and left: beside the anchor, top edges aligned', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'right'})).toMatchObject({side: 'right', left: 404, top: 300});
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'left'})).toMatchObject({side: 'left', left: 96, top: 300});
    });

    it('`bottom` is the distance from the viewport bottom to the panel bottom', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'top'}).bottom).toBe(504);
        // A panel of unknown height opening above is anchored by its bottom edge: the gap over the anchor.
        expect(anchoredPlacement(at(300, 300), {width: 200, height: 0}, VIEWPORT, {...BELOW, side: 'top'}).bottom).toBe(504);
    });

    it('`room` is the space on the chosen side, from the anchor to the margin', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, BELOW).room).toBe(452);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'top'}).room).toBe(292);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'right'}).room).toBe(592);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'left'}).room).toBe(292);
    });
});

describe('anchoredPlacement — alignment on the cross axis', () => {
    it('start, end and center under the anchor', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, align: 'start'}).left).toBe(300);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, align: 'end'}).left).toBe(200);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, align: 'center'}).left).toBe(250);
    });

    it('start, end and center beside the anchor', () => {
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'right', align: 'end'}).top).toBe(240);
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, {...BELOW, side: 'right', align: 'center'}).top).toBe(270);
    });
});

describe('anchoredPlacement — the flip', () => {
    it('`none` (the default) keeps the side even when the panel does not fit', () => {
        expect(anchoredPlacement(at(300, 740), PANEL, VIEWPORT, BELOW).side).toBe('bottom');
    });

    it('`fit` at the bottom edge: opens above', () => {
        expect(anchoredPlacement(at(300, 700), PANEL, VIEWPORT, {...BELOW, flip: 'fit'})).toMatchObject({side: 'top', top: 596});
    });

    it('`fit` at the top edge: opens below', () => {
        expect(anchoredPlacement(at(300, 50), PANEL, VIEWPORT, {...BELOW, side: 'top', flip: 'fit'})).toMatchObject({side: 'bottom', top: 94});
    });

    it('`fit` at the right and left edges: the other side', () => {
        expect(anchoredPlacement(at(800, 300), PANEL, VIEWPORT, {...BELOW, side: 'right', flip: 'fit'})).toMatchObject({side: 'left', left: 596});
        expect(anchoredPlacement(at(100, 300), PANEL, VIEWPORT, {...BELOW, side: 'left', flip: 'fit'})).toMatchObject({side: 'right', left: 204});
    });

    it('`fit` exactly at the limit still fits', () => {
        // anchor bottom 688 + gap 4 + panel 100 = 792 = 800 − margin 8
        expect(anchoredPlacement(at(300, 648), PANEL, VIEWPORT, {...BELOW, flip: 'fit'}).side).toBe('bottom');
        expect(anchoredPlacement(at(300, 649), PANEL, VIEWPORT, {...BELOW, flip: 'fit'}).side).toBe('top');
    });

    it('`fit` with neither side fitting: the opposite side, or the fallback', () => {
        const tall = {width: 200, height: 500};
        expect(anchoredPlacement(at(300, 300), tall, VIEWPORT, {...BELOW, flip: 'fit'}).side).toBe('top');
        const wide = {width: 500, height: 50};
        expect(anchoredPlacement(at(450, 300), wide, VIEWPORT, {...BELOW, side: 'right', flip: 'fit', fallback: 'bottom'}).side).toBe('bottom');
    });

    it('`fit` with an unmeasured panel (size 0) never flips', () => {
        expect(anchoredPlacement(at(300, 790), {width: 200, height: 0}, VIEWPORT, {...BELOW, flip: 'fit'}).side).toBe('bottom');
    });

    it('`room`: stays when there is enough room, or more than on the other side', () => {
        const room: PlacementOptions = {...BELOW, flip: 'room', enoughRoom: 420};
        // below 452 ≥ 420
        expect(anchoredPlacement(at(300, 300), PANEL, VIEWPORT, room).side).toBe('bottom');
        // below 352 < 420, above 392 > 352: up
        expect(anchoredPlacement(at(300, 400), PANEL, VIEWPORT, room).side).toBe('top');
        // below 372 < 420, above 372 = 372: stays
        expect(anchoredPlacement(at(300, 380), PANEL, VIEWPORT, room).side).toBe('bottom');
    });

    it('`room` without `enoughRoom` measures against the panel itself', () => {
        // below 52 < 100 and above 692 > 52
        expect(anchoredPlacement(at(300, 700), PANEL, VIEWPORT, {...BELOW, flip: 'room'}).side).toBe('top');
        // below 102 ≥ 100
        expect(anchoredPlacement(at(300, 650), PANEL, VIEWPORT, {...BELOW, flip: 'room'}).side).toBe('bottom');
    });
});

describe('anchoredPlacement — the clamp', () => {
    it('the cross axis always stays inside the margin, on both edges', () => {
        expect(anchoredPlacement(at(900, 300), PANEL, VIEWPORT, BELOW).left).toBe(792);
        expect(anchoredPlacement(at(-50, 300), PANEL, VIEWPORT, BELOW).left).toBe(8);
    });

    it('a panel wider than the viewport starts at the near margin', () => {
        expect(anchoredPlacement(at(300, 300), {width: 1200, height: 100}, VIEWPORT, BELOW).left).toBe(8);
    });

    it('the main axis is clamped only on request', () => {
        expect(anchoredPlacement(at(300, 740), PANEL, VIEWPORT, BELOW).top).toBe(784);
        expect(anchoredPlacement(at(300, 740), PANEL, VIEWPORT, {...BELOW, clampMain: true}).top).toBe(692);
        expect(anchoredPlacement(at(300, -100), PANEL, VIEWPORT, {...BELOW, clampMain: true}).top).toBe(8);
    });

    it('a flipped panel taller than the room above keeps the top margin (the near edge wins)', () => {
        expect(anchoredPlacement(at(300, 300), {width: 200, height: 600}, VIEWPORT, {...BELOW, flip: 'fit', clampMain: true})).toMatchObject({side: 'top', top: 8});
    });
});

describe('anchoredPlacement — the two edge distances (Bugfix-3 §U15)', () => {
    const near = at(300, 630); // anchor bottom at 670: 130 px to the viewport bottom

    it('20 px: 110 px of room below, the panel fits', () => {
        const placed = anchoredPlacement(near, PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 20, flip: 'fit'});
        expect(placed).toMatchObject({side: 'bottom', room: 110});
    });

    it('80 px: 50 px of room below, the panel goes above', () => {
        const placed = anchoredPlacement(near, PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 80, flip: 'fit'});
        expect(placed).toMatchObject({side: 'top', room: 550});
    });

    it('the margin is also the cross-axis distance, unless `crossMargin` says otherwise', () => {
        expect(anchoredPlacement(at(900, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 20}).left).toBe(780);
        expect(anchoredPlacement(at(900, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 80}).left).toBe(720);
        // SearchSelect: 80 px from the top and bottom edges, 8 px from the sides.
        expect(anchoredPlacement(at(900, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 80, crossMargin: 8}).left).toBe(792);
        expect(anchoredPlacement(at(4, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 80, crossMargin: 8}).left).toBe(8);
        expect(anchoredPlacement(at(4, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 4, margin: 80, crossMargin: 8}).room).toBe(380);
    });

    it('`crossMargin` beside the anchor is the distance from the top and bottom edges', () => {
        expect(anchoredPlacement(at(300, 780), PANEL, VIEWPORT, {side: 'right', gap: 4, margin: 8, crossMargin: 30}).top).toBe(670);
    });
});

describe('anchoredPlacement — rooms counted in whole steps (`roomStep`, the rows of a list)', () => {
    // A 36 px anchor; with margin 80 below = 684 − y, above = y − 80; rows of 44 px; enough room = 20 rows.
    const ROWS: PlacementOptions = {side: 'bottom', gap: 4, margin: 80, flip: 'room', enoughRoom: 20 * 44, roomStep: 44};
    const row = (top: number) => at(300, top, 100, 36);

    it('the same rows on both sides: stays, although the other side has more pixels', () => {
        // below 300 px (6 rows), above 304 px (6 rows)
        expect(anchoredPlacement(row(384), PANEL, VIEWPORT, ROWS).side).toBe('bottom');
        expect(anchoredPlacement(row(384), PANEL, VIEWPORT, {...ROWS, roomStep: undefined}).side).toBe('top');
    });

    it('one row more on the other side: flips', () => {
        // below 292 px (6 rows), above 312 px (7 rows)
        expect(anchoredPlacement(row(392), PANEL, VIEWPORT, ROWS).side).toBe('top');
    });

    it('enough rows on the side: stays', () => {
        expect(anchoredPlacement(row(384), PANEL, VIEWPORT, {...ROWS, enoughRoom: 6 * 44}).side).toBe('bottom');
        expect(anchoredPlacement(row(392), PANEL, VIEWPORT, {...ROWS, enoughRoom: 6 * 44}).side).toBe('bottom');
    });

    it('`room` stays in pixels', () => {
        expect(anchoredPlacement(row(384), PANEL, VIEWPORT, ROWS).room).toBe(300);
    });
});

describe('anchoredPlacement — an anchor that is a point', () => {
    it('opens at the point, to its right and below', () => {
        expect(anchoredPlacement(pointAnchor(300, 300), PANEL, VIEWPORT, {side: 'bottom', gap: 0, margin: 0})).toMatchObject({left: 300, top: 300});
    });

    it('flips above the point near the bottom edge, and aligns its right edge at the point with `end`', () => {
        expect(anchoredPlacement(pointAnchor(900, 750), PANEL, VIEWPORT, {side: 'bottom', gap: 0, margin: 0, flip: 'fit', align: 'end'})).toMatchObject({side: 'top', left: 700, top: 650});
    });

    it('the gap is the room left between the point and the panel', () => {
        expect(anchoredPlacement(pointAnchor(300, 300), PANEL, VIEWPORT, {side: 'top', gap: 12, margin: 8})).toMatchObject({top: 188, left: 300});
    });
});
