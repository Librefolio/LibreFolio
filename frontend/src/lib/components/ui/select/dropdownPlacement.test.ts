/**
 * dropdownPlacement — the vertical edge `SelectPopover` writes (FS-P1).
 *
 * The side, the width, the left edge and the height are pinned in `AssetPickerPanel.test.ts`. Here: the two numbers the
 * popover used to compute itself and now takes from the placement engine — 4 px under the trigger when the list opens
 * below, and, when it opens above, its bottom edge 4 px over the trigger whatever the list's height (written as CSS
 * `bottom`, since the height is not known before the list renders).
 */
import {describe, expect, it} from 'vitest';
import {dropdownPlacement, hangingPanelPlace} from './assetPicker';

const VIEWPORT = {width: 1280, height: 800};
const AUTO = {position: 'auto' as const, minWidth: 280};

describe('dropdownPlacement — the vertical edge', () => {
    it('below: the top edge 4 px under the trigger', () => {
        const placed = dropdownPlacement({top: 100, bottom: 136, left: 40, width: 320}, VIEWPORT, AUTO);
        expect(placed).toMatchObject({side: 'bottom', top: 140});
    });

    it('above: the bottom edge 4 px over the trigger, from the viewport bottom', () => {
        const placed = dropdownPlacement({top: 700, bottom: 736, left: 40, width: 320}, VIEWPORT, AUTO);
        expect(placed).toMatchObject({side: 'top', bottom: 104});
    });

    it('a fixed side keeps the same edges', () => {
        expect(dropdownPlacement({top: 100, bottom: 136, left: 40, width: 320}, VIEWPORT, {position: 'top', minWidth: 280})).toMatchObject({side: 'top', bottom: 704});
        expect(dropdownPlacement({top: 700, bottom: 736, left: 40, width: 320}, VIEWPORT, {position: 'bottom', minWidth: 280})).toMatchObject({side: 'bottom', top: 740});
    });
});

describe('dropdownPlacement — a panel with its own room (FS-P2, the event picker)', () => {
    const PICKER = {position: 'auto' as const, minWidth: 240, enoughRoom: 200, margin: 20, heightRange: [140, 280] as [number, number]};

    it('stays below while 200 px are left there, 20 px from the bottom edge', () => {
        // Below: 800 − 580 − 20 = 200, enough.
        expect(dropdownPlacement({top: 544, bottom: 580, left: 40, width: 200}, VIEWPORT, PICKER)).toMatchObject({side: 'bottom', top: 584, maxHeight: 200});
    });

    it('opens above under 200 px when above is larger; the height between 140 and 280 px', () => {
        expect(dropdownPlacement({top: 545, bottom: 581, left: 40, width: 200}, VIEWPORT, PICKER)).toMatchObject({side: 'top', bottom: 259, maxHeight: 280});
        // 100 px above, 64 below: above, and never under 140 px high.
        expect(dropdownPlacement({top: 120, bottom: 156, left: 40, width: 200}, {width: 1280, height: 240}, PICKER)).toMatchObject({side: 'top', maxHeight: 140});
    });

    it('keeps 20 px from the side edges, and is at least 240 px wide', () => {
        expect(dropdownPlacement({top: 100, bottom: 136, left: 1200, width: 200}, VIEWPORT, PICKER)).toMatchObject({left: 1020, width: 240});
        expect(dropdownPlacement({top: 100, bottom: 136, left: 4, width: 200}, VIEWPORT, PICKER)).toMatchObject({left: 20, width: 240});
    });

    it('without the new options nothing changes: 420 px of room, 8 px from the edges, the height the room less 8', () => {
        expect(dropdownPlacement({top: 300, bottom: 336, left: 1200, width: 200}, VIEWPORT, AUTO)).toMatchObject({side: 'bottom', left: 992, width: 280, maxHeight: 448});
    });
});

// A panel that hangs under its trigger (`SelectPopover` without a `placement`): the trigger's left edge, else its right
// edge, and on a phone, where a panel fits neither side, slid to stay inside the viewport (RISK-LAB-PHONE).
describe('hangingPanelPlace — the horizontal edge of a hanging panel', () => {
    it('hangs from the trigger’s left edge when it fits there', () => {
        expect(hangingPanelPlace({left: 40, right: 76}, 384, 1280)).toBe('start');
    });

    it('hangs from the trigger’s right edge when only that side fits', () => {
        expect(hangingPanelPlace({left: 1200, right: 1236}, 384, 1280)).toBe('end');
    });

    it('slides inside the viewport when neither side fits: the offset is from the trigger’s left edge', () => {
        // The lab's «+» on a phone: 304 px of panel (the viewport less 16), the trigger 154–182 px of 320.
        expect(hangingPanelPlace({left: 154, right: 182}, 304, 320)).toBe(-146);
        // Wider screen: the panel ends 8 px before the right edge.
        expect(hangingPanelPlace({left: 154, right: 182}, 384, 430)).toBe(-116);
    });

    it('never starts left of the margin, even if the panel is wider than the viewport', () => {
        expect(hangingPanelPlace({left: 100, right: 128}, 500, 320)).toBe(-92);
    });
});
