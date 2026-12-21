/**
 * dropdownPlacement — the vertical edge `SelectPopover` writes (FS-P1).
 *
 * The side, the width, the left edge and the height are pinned in `AssetPickerPanel.test.ts`. Here: the two numbers the
 * popover used to compute itself and now takes from the placement engine — 4 px under the trigger when the list opens
 * below, and, when it opens above, its bottom edge 4 px over the trigger whatever the list's height (written as CSS
 * `bottom`, since the height is not known before the list renders).
 */
import {describe, expect, it} from 'vitest';
import {dropdownPlacement} from './assetPicker';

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
