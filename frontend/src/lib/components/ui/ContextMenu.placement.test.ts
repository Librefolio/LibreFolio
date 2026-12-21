// @vitest-environment jsdom
/**
 * ContextMenu — where a pointer's menu goes (FS-P3: placed by the engine with a point anchor, `contextMenuPlacement.ts`).
 *
 * Written against the component's own placement before the move: the snapshot is what the old code answered. A mouse's
 * menu opens to the right of the point and below it; it flips to the left of the point when it would cross the right
 * edge, and above it when it would cross the bottom edge, each axis on its own, never past the top or left edge. The
 * finger's placement has its own tests (`contextMenuPlacement.test.ts`). jsdom lays nothing out: the menu's size is
 * stubbed on its box and on its offsets. Viewport 1000 × 800, menu 200 × 150.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen} from '$test/component';
import ContextMenu from './ContextMenu.svelte';

const MENU = {width: 200, height: 150};
const ITEMS = [{id: 'a', label: 'A'}];

/** Points: the left or top edge, the middle, the bands where each axis flips, the far edge, past the far edge. */
const XS = [0, 500, 799, 800, 801, 990];
const YS = [0, 400, 649, 650, 651, 790];

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

beforeEach(() => {
    vi.stubGlobal('innerWidth', 1000);
    vi.stubGlobal('innerHeight', 800);
    const isMenu = (el: HTMLElement) => el.dataset.testid === 'context-menu';
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        return isMenu(this) ? rect(0, 0, MENU.width, MENU.height) : rect(0, 0, 0, 0);
    });
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockImplementation(function (this: HTMLElement) {
        return isMenu(this) ? MENU.width : 0;
    });
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockImplementation(function (this: HTMLElement) {
        return isMenu(this) ? MENU.height : 0;
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

describe('ContextMenu — a pointer’s menu', () => {
    it('keeps the old placement over the grid, each axis flipping on its own', () => {
        const lines: string[] = [];
        for (const y of YS) {
            for (const x of XS) {
                render(ContextMenu, {props: {x, y, items: ITEMS, onAction: vi.fn(), onClose: vi.fn()}});
                const menu = screen.getByTestId('context-menu');
                lines.push(`${x},${y} → left=${menu.style.left} top=${menu.style.top}`);
                cleanup();
            }
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "0,0 → left=0px top=0px",
            "500,0 → left=500px top=0px",
            "799,0 → left=799px top=0px",
            "800,0 → left=800px top=0px",
            "801,0 → left=601px top=0px",
            "990,0 → left=790px top=0px",
            "0,400 → left=0px top=400px",
            "500,400 → left=500px top=400px",
            "799,400 → left=799px top=400px",
            "800,400 → left=800px top=400px",
            "801,400 → left=601px top=400px",
            "990,400 → left=790px top=400px",
            "0,649 → left=0px top=649px",
            "500,649 → left=500px top=649px",
            "799,649 → left=799px top=649px",
            "800,649 → left=800px top=649px",
            "801,649 → left=601px top=649px",
            "990,649 → left=790px top=649px",
            "0,650 → left=0px top=650px",
            "500,650 → left=500px top=650px",
            "799,650 → left=799px top=650px",
            "800,650 → left=800px top=650px",
            "801,650 → left=601px top=650px",
            "990,650 → left=790px top=650px",
            "0,651 → left=0px top=501px",
            "500,651 → left=500px top=501px",
            "799,651 → left=799px top=501px",
            "800,651 → left=800px top=501px",
            "801,651 → left=601px top=501px",
            "990,651 → left=790px top=501px",
            "0,790 → left=0px top=640px",
            "500,790 → left=500px top=640px",
            "799,790 → left=799px top=640px",
            "800,790 → left=800px top=640px",
            "801,790 → left=601px top=640px",
            "990,790 → left=790px top=640px",
          ]
        `);
    });
});

describe('ContextMenu — a pointer’s menu larger than the room on both sides', () => {
    it('starts at the near edge, as before', () => {
        // A 200 × 150 menu in a 150 × 100 viewport: it crosses the far edge, and flipped it would cross the near one.
        vi.stubGlobal('innerWidth', 150);
        vi.stubGlobal('innerHeight', 100);
        const lines: string[] = [];
        for (const [x, y] of [
            [100, 50],
            [0, 0],
            [149, 99],
            [60, 30],
        ]) {
            render(ContextMenu, {props: {x, y, items: ITEMS, onAction: vi.fn(), onClose: vi.fn()}});
            const menu = screen.getByTestId('context-menu');
            lines.push(`${x},${y} → left=${menu.style.left} top=${menu.style.top}`);
            cleanup();
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "100,50 → left=0px top=0px",
            "0,0 → left=0px top=0px",
            "149,99 → left=0px top=0px",
            "60,30 → left=0px top=0px",
          ]
        `);
    });
});
