// @vitest-environment jsdom
/**
 * The fixed dropdown of the toolbars (broker filter, AI Export, page size): `placeAgainst` with `FIXED_DROPDOWN`, the
 * call their components make.
 *
 * Written against the hand-made algorithm before it moved onto the placement engine (FS-P1): every number here is what
 * the old code answered, so the move is proven to change nothing. jsdom lays nothing out, so the trigger's and the
 * panel's boxes are stubbed, and the viewport is 1280 × 800.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {placeAgainst} from './anchoredPanel';
import {FIXED_DROPDOWN, UNMEASURED_PANEL} from './dropdownPosition';

const VIEWPORT = {width: 1280, height: 800};

function box(rect: {left: number; top: number; width: number; height: number}): HTMLElement {
    const el = document.createElement('div');
    el.getBoundingClientRect = () => ({...rect, right: rect.left + rect.width, bottom: rect.top + rect.height, x: rect.left, y: rect.top, toJSON: () => ({})}) as DOMRect;
    return el;
}

/** A 32 px high trigger at (`left`, `top`), 120 px wide. */
const trigger = (left: number, top: number) => box({left, top, width: 120, height: 32});
/** A panel of the given size (position irrelevant: only its size is read). */
const panel = (width: number, height: number) => box({left: 0, top: 0, width, height});

/** Where a toolbar dropdown's panel goes under (or over) its trigger, as `{left, top}`. */
function place(triggerEl: HTMLElement, panelEl: HTMLElement | null, align: 'start' | 'end') {
    const {left, top} = placeAgainst(triggerEl, panelEl, {...FIXED_DROPDOWN, align}, UNMEASURED_PANEL);
    return {left, top};
}

beforeEach(() => {
    vi.stubGlobal('innerWidth', VIEWPORT.width);
    vi.stubGlobal('innerHeight', VIEWPORT.height);
});

afterEach(() => {
    vi.unstubAllGlobals();
});

describe('the fixed toolbar dropdown', () => {
    it('opens 4 px under the trigger, at its left edge', () => {
        expect(place(trigger(100, 100), panel(224, 200), 'start')).toEqual({left: 100, top: 136});
    });

    it('aligns the right edges with `end`', () => {
        expect(place(trigger(600, 100), panel(224, 200), 'end')).toEqual({left: 496, top: 136});
    });

    it('opens above when the panel does not fit below', () => {
        expect(place(trigger(100, 700), panel(224, 200), 'start')).toEqual({left: 100, top: 496});
    });

    it('flips above even when above is short too, then keeps 8 px from the top edge', () => {
        expect(place(trigger(100, 300), panel(224, 600), 'start')).toEqual({left: 100, top: 8});
    });

    it('slides back inside the right and left edges', () => {
        expect(place(trigger(1200, 100), panel(224, 200), 'start')).toEqual({left: 1048, top: 136});
        expect(place(trigger(-50, 100), panel(224, 200), 'start')).toEqual({left: 8, top: 136});
        expect(place(trigger(100, 100), panel(224, 200), 'end')).toEqual({left: 8, top: 136});
    });

    it('a panel wider than the viewport starts at the left margin', () => {
        expect(place(trigger(100, 100), panel(1400, 200), 'start')).toEqual({left: 8, top: 136});
    });

    it('before the panel exists: 224 px wide, no height, so it never flips', () => {
        expect(place(trigger(1200, 790), null, 'start')).toEqual({left: 1048, top: 792});
    });

    it('a trigger scrolled off the top keeps the panel 8 px from the top edge', () => {
        expect(place(trigger(100, -100), panel(224, 200), 'start')).toEqual({left: 100, top: 8});
    });
});
