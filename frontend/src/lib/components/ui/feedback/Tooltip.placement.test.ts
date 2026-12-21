// @vitest-environment jsdom
/**
 * Where the Tooltip's body goes (FS-P4, characterization). The grids below were written by the placement the component
 * had before it moved onto the shared engine (`anchoredPlacement`), so they pin the same positions after the move: the
 * asked side, its flips at the viewport's edges (top ↔ bottom; left ↔ right, else below), centred on the trigger, 8 px
 * from it and at least 10 px from every edge; and with an `anchor`, beside the anchor level with the trigger, else above
 * the anchor, else below it.
 *
 * jsdom has no layout: the trigger's, the anchor's and the body's boxes are given, and the viewport is stubbed.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet} from 'svelte';
import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import Tooltip from './Tooltip.svelte';

type Box = {left: number; top: number; width: number; height: number};
type Position = 'top' | 'bottom' | 'left' | 'right';

const rect = ({left, top, width, height}: Box) => ({left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})}) as DOMRect;
const child = createRawSnippet(() => ({render: () => '<button type="button" data-testid="probe-btn">Sync</button>'}));

let triggerBox: Box;
let anchorBox: Box | null = null;
let bodySize = {width: 150, height: 40};

function stubLayout(viewport: {width: number; height: number}) {
    vi.stubGlobal('innerWidth', viewport.width);
    vi.stubGlobal('innerHeight', viewport.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        if (this.dataset.testid === 'probe-anchor' && anchorBox) return rect(anchorBox);
        if (this.dataset.testid === 'probe-wrap') return rect(triggerBox);
        if (this.dataset.testid === 'tooltip-content') return rect({left: 0, top: 0, ...bodySize});
        return rect({left: 0, top: 0, width: 0, height: 0});
    });
}

async function placedAt(position: Position, anchor: HTMLElement | null = null): Promise<string> {
    render(Tooltip, {props: {text: 'Probe', position, interactiveChild: true, testId: 'probe-wrap', anchor, children: child}});
    await fireEvent.click(screen.getByTestId('probe-btn'));
    const tip = await screen.findByTestId('tooltip-content');
    await waitFor(() => expect(tip).toHaveAttribute('data-placed', 'true'));
    const at = `top=${tip.style.top} left=${tip.style.left}`;
    cleanup();
    return at;
}

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    anchorBox = null;
    bodySize = {width: 150, height: 40};
    document.querySelector('[data-testid="probe-anchor"]')?.remove();
});

describe('Tooltip — where the body goes against its trigger', () => {
    // A 40 × 20 trigger in a 1024 × 768 page, a 150 × 40 body. The edges of each flip: above needs top ≥ 58, below needs
    // top ≤ 690, on the left needs left ≥ 168, on the right needs left ≤ 816.
    const TOPS = [0, 57, 58, 400, 690, 691, 748];
    const LEFTS = [0, 167, 168, 500, 816, 817, 1000];

    async function grid(position: Position): Promise<string[]> {
        stubLayout({width: 1024, height: 768});
        const lines: string[] = [];
        for (const top of TOPS) {
            for (const left of LEFTS) {
                triggerBox = {left, top, width: 40, height: 20};
                lines.push(`${left},${top} → ${await placedAt(position)}`);
            }
        }
        return lines;
    }

    it('asked top: above, below when the room above is missing', async () => {
        expect(await grid('top')).toMatchInlineSnapshot(`
          [
            "0,0 → top=28px left=10px",
            "167,0 → top=28px left=112px",
            "168,0 → top=28px left=113px",
            "500,0 → top=28px left=445px",
            "816,0 → top=28px left=761px",
            "817,0 → top=28px left=762px",
            "1000,0 → top=28px left=864px",
            "0,57 → top=85px left=10px",
            "167,57 → top=85px left=112px",
            "168,57 → top=85px left=113px",
            "500,57 → top=85px left=445px",
            "816,57 → top=85px left=761px",
            "817,57 → top=85px left=762px",
            "1000,57 → top=85px left=864px",
            "0,58 → top=10px left=10px",
            "167,58 → top=10px left=112px",
            "168,58 → top=10px left=113px",
            "500,58 → top=10px left=445px",
            "816,58 → top=10px left=761px",
            "817,58 → top=10px left=762px",
            "1000,58 → top=10px left=864px",
            "0,400 → top=352px left=10px",
            "167,400 → top=352px left=112px",
            "168,400 → top=352px left=113px",
            "500,400 → top=352px left=445px",
            "816,400 → top=352px left=761px",
            "817,400 → top=352px left=762px",
            "1000,400 → top=352px left=864px",
            "0,690 → top=642px left=10px",
            "167,690 → top=642px left=112px",
            "168,690 → top=642px left=113px",
            "500,690 → top=642px left=445px",
            "816,690 → top=642px left=761px",
            "817,690 → top=642px left=762px",
            "1000,690 → top=642px left=864px",
            "0,691 → top=643px left=10px",
            "167,691 → top=643px left=112px",
            "168,691 → top=643px left=113px",
            "500,691 → top=643px left=445px",
            "816,691 → top=643px left=761px",
            "817,691 → top=643px left=762px",
            "1000,691 → top=643px left=864px",
            "0,748 → top=700px left=10px",
            "167,748 → top=700px left=112px",
            "168,748 → top=700px left=113px",
            "500,748 → top=700px left=445px",
            "816,748 → top=700px left=761px",
            "817,748 → top=700px left=762px",
            "1000,748 → top=700px left=864px",
          ]
        `);
    });

    it('asked bottom: below, above when the room below is missing', async () => {
        expect(await grid('bottom')).toMatchInlineSnapshot(`
          [
            "0,0 → top=28px left=10px",
            "167,0 → top=28px left=112px",
            "168,0 → top=28px left=113px",
            "500,0 → top=28px left=445px",
            "816,0 → top=28px left=761px",
            "817,0 → top=28px left=762px",
            "1000,0 → top=28px left=864px",
            "0,57 → top=85px left=10px",
            "167,57 → top=85px left=112px",
            "168,57 → top=85px left=113px",
            "500,57 → top=85px left=445px",
            "816,57 → top=85px left=761px",
            "817,57 → top=85px left=762px",
            "1000,57 → top=85px left=864px",
            "0,58 → top=86px left=10px",
            "167,58 → top=86px left=112px",
            "168,58 → top=86px left=113px",
            "500,58 → top=86px left=445px",
            "816,58 → top=86px left=761px",
            "817,58 → top=86px left=762px",
            "1000,58 → top=86px left=864px",
            "0,400 → top=428px left=10px",
            "167,400 → top=428px left=112px",
            "168,400 → top=428px left=113px",
            "500,400 → top=428px left=445px",
            "816,400 → top=428px left=761px",
            "817,400 → top=428px left=762px",
            "1000,400 → top=428px left=864px",
            "0,690 → top=718px left=10px",
            "167,690 → top=718px left=112px",
            "168,690 → top=718px left=113px",
            "500,690 → top=718px left=445px",
            "816,690 → top=718px left=761px",
            "817,690 → top=718px left=762px",
            "1000,690 → top=718px left=864px",
            "0,691 → top=643px left=10px",
            "167,691 → top=643px left=112px",
            "168,691 → top=643px left=113px",
            "500,691 → top=643px left=445px",
            "816,691 → top=643px left=761px",
            "817,691 → top=643px left=762px",
            "1000,691 → top=643px left=864px",
            "0,748 → top=700px left=10px",
            "167,748 → top=700px left=112px",
            "168,748 → top=700px left=113px",
            "500,748 → top=700px left=445px",
            "816,748 → top=700px left=761px",
            "817,748 → top=700px left=762px",
            "1000,748 → top=700px left=864px",
          ]
        `);
    });

    it('asked left: on the left, then on the right, else below', async () => {
        expect(await grid('left')).toMatchInlineSnapshot(`
          [
            "0,0 → top=10px left=48px",
            "167,0 → top=10px left=215px",
            "168,0 → top=10px left=10px",
            "500,0 → top=10px left=342px",
            "816,0 → top=10px left=658px",
            "817,0 → top=10px left=659px",
            "1000,0 → top=10px left=842px",
            "0,57 → top=47px left=48px",
            "167,57 → top=47px left=215px",
            "168,57 → top=47px left=10px",
            "500,57 → top=47px left=342px",
            "816,57 → top=47px left=658px",
            "817,57 → top=47px left=659px",
            "1000,57 → top=47px left=842px",
            "0,58 → top=48px left=48px",
            "167,58 → top=48px left=215px",
            "168,58 → top=48px left=10px",
            "500,58 → top=48px left=342px",
            "816,58 → top=48px left=658px",
            "817,58 → top=48px left=659px",
            "1000,58 → top=48px left=842px",
            "0,400 → top=390px left=48px",
            "167,400 → top=390px left=215px",
            "168,400 → top=390px left=10px",
            "500,400 → top=390px left=342px",
            "816,400 → top=390px left=658px",
            "817,400 → top=390px left=659px",
            "1000,400 → top=390px left=842px",
            "0,690 → top=680px left=48px",
            "167,690 → top=680px left=215px",
            "168,690 → top=680px left=10px",
            "500,690 → top=680px left=342px",
            "816,690 → top=680px left=658px",
            "817,690 → top=680px left=659px",
            "1000,690 → top=680px left=842px",
            "0,691 → top=681px left=48px",
            "167,691 → top=681px left=215px",
            "168,691 → top=681px left=10px",
            "500,691 → top=681px left=342px",
            "816,691 → top=681px left=658px",
            "817,691 → top=681px left=659px",
            "1000,691 → top=681px left=842px",
            "0,748 → top=718px left=48px",
            "167,748 → top=718px left=215px",
            "168,748 → top=718px left=10px",
            "500,748 → top=718px left=342px",
            "816,748 → top=718px left=658px",
            "817,748 → top=718px left=659px",
            "1000,748 → top=718px left=842px",
          ]
        `);
    });

    it('asked right: on the right, then on the left, else below', async () => {
        expect(await grid('right')).toMatchInlineSnapshot(`
          [
            "0,0 → top=10px left=48px",
            "167,0 → top=10px left=215px",
            "168,0 → top=10px left=216px",
            "500,0 → top=10px left=548px",
            "816,0 → top=10px left=864px",
            "817,0 → top=10px left=659px",
            "1000,0 → top=10px left=842px",
            "0,57 → top=47px left=48px",
            "167,57 → top=47px left=215px",
            "168,57 → top=47px left=216px",
            "500,57 → top=47px left=548px",
            "816,57 → top=47px left=864px",
            "817,57 → top=47px left=659px",
            "1000,57 → top=47px left=842px",
            "0,58 → top=48px left=48px",
            "167,58 → top=48px left=215px",
            "168,58 → top=48px left=216px",
            "500,58 → top=48px left=548px",
            "816,58 → top=48px left=864px",
            "817,58 → top=48px left=659px",
            "1000,58 → top=48px left=842px",
            "0,400 → top=390px left=48px",
            "167,400 → top=390px left=215px",
            "168,400 → top=390px left=216px",
            "500,400 → top=390px left=548px",
            "816,400 → top=390px left=864px",
            "817,400 → top=390px left=659px",
            "1000,400 → top=390px left=842px",
            "0,690 → top=680px left=48px",
            "167,690 → top=680px left=215px",
            "168,690 → top=680px left=216px",
            "500,690 → top=680px left=548px",
            "816,690 → top=680px left=864px",
            "817,690 → top=680px left=659px",
            "1000,690 → top=680px left=842px",
            "0,691 → top=681px left=48px",
            "167,691 → top=681px left=215px",
            "168,691 → top=681px left=216px",
            "500,691 → top=681px left=548px",
            "816,691 → top=681px left=864px",
            "817,691 → top=681px left=659px",
            "1000,691 → top=681px left=842px",
            "0,748 → top=718px left=48px",
            "167,748 → top=718px left=215px",
            "168,748 → top=718px left=216px",
            "500,748 → top=718px left=548px",
            "816,748 → top=718px left=864px",
            "817,748 → top=718px left=659px",
            "1000,748 → top=718px left=842px",
          ]
        `);
    });

    it('no room on either side, left or right: below, clamped', async () => {
        stubLayout({width: 300, height: 768});
        const lines: string[] = [];
        for (const position of ['left', 'right'] as const) {
            for (const top of [100, 740]) {
                triggerBox = {left: 130, top, width: 40, height: 20};
                lines.push(`${position} ${top} → ${await placedAt(position)}`);
            }
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "left 100 → top=128px left=75px",
            "left 740 → top=718px left=75px",
            "right 100 → top=128px left=75px",
            "right 740 → top=718px left=75px",
          ]
        `);
    });

    it('a body larger than the page starts at the near edges', async () => {
        stubLayout({width: 1024, height: 768});
        bodySize = {width: 1200, height: 900};
        const lines: string[] = [];
        for (const position of ['top', 'bottom', 'left', 'right'] as const) {
            triggerBox = {left: 500, top: 400, width: 40, height: 20};
            lines.push(`${position} → ${await placedAt(position)}`);
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "top → top=10px left=10px",
            "bottom → top=10px left=10px",
            "left → top=10px left=10px",
            "right → top=10px left=10px",
          ]
        `);
    });
});

describe('Tooltip — where the body goes against an anchor (77 SEL-M)', () => {
    function anchorElement(): HTMLElement {
        const anchor = document.createElement('div');
        anchor.dataset.testid = 'probe-anchor';
        document.body.appendChild(anchor);
        return anchor;
    }

    it('beside a 300 × 300 anchor: the asked side, the other, else above, level with the trigger', async () => {
        stubLayout({width: 1024, height: 768});
        const anchor = anchorElement();
        const lines: string[] = [];
        // Right needs the anchor's right ≤ 856 (left ≤ 556); left needs its left ≥ 168.
        for (const position of ['right', 'left'] as const) {
            for (const left of [10, 167, 168, 556, 557, 700]) {
                anchorBox = {left, top: 200, width: 300, height: 300};
                triggerBox = {left: left + 10, top: 250, width: 280, height: 30};
                lines.push(`${position} ${left} → ${await placedAt(position, anchor)}`);
            }
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "right 10 → top=245px left=318px",
            "right 167 → top=245px left=475px",
            "right 168 → top=245px left=476px",
            "right 556 → top=245px left=864px",
            "right 557 → top=245px left=399px",
            "right 700 → top=245px left=542px",
            "left 10 → top=245px left=318px",
            "left 167 → top=245px left=475px",
            "left 168 → top=245px left=10px",
            "left 556 → top=245px left=398px",
            "left 557 → top=245px left=399px",
            "left 700 → top=245px left=542px",
          ]
        `);
    });

    it('a trigger near the page edge: level with it, then clamped', async () => {
        stubLayout({width: 1024, height: 768});
        const anchor = anchorElement();
        const lines: string[] = [];
        for (const top of [0, 740]) {
            anchorBox = {left: 300, top: 0, width: 300, height: 768};
            triggerBox = {left: 310, top, width: 280, height: 28};
            lines.push(`${top} → ${await placedAt('right', anchor)}`);
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "0 → top=10px left=608px",
            "740 → top=718px left=608px",
          ]
        `);
    });

    it('an anchor as wide as the page: above it, else below it', async () => {
        stubLayout({width: 1024, height: 768});
        const anchor = anchorElement();
        const lines: string[] = [];
        for (const top of [20, 57, 58, 400, 700]) {
            anchorBox = {left: 10, top, width: 1000, height: 60};
            triggerBox = {left: 20, top: top + 10, width: 980, height: 30};
            lines.push(`${top} → ${await placedAt('right', anchor)}`);
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "20 → top=88px left=435px",
            "57 → top=125px left=435px",
            "58 → top=10px left=435px",
            "400 → top=352px left=435px",
            "700 → top=652px left=435px",
          ]
        `);
    });
});

describe('Tooltip — the body follows its trigger', () => {
    it('placed again after a scroll anywhere in the page, and after a resize', async () => {
        stubLayout({width: 1024, height: 768});
        triggerBox = {left: 500, top: 400, width: 40, height: 20};
        render(Tooltip, {props: {text: 'Probe', position: 'top', interactiveChild: true, testId: 'probe-wrap', children: child}});
        await fireEvent.click(screen.getByTestId('probe-btn'));
        const tip = await screen.findByTestId('tooltip-content');
        await waitFor(() => expect(tip.style.top).toBe('352px'));

        // A table scrolled under it: the scroll of an element, caught on its way down.
        triggerBox = {left: 500, top: 300, width: 40, height: 20};
        const scroller = document.createElement('div');
        document.body.appendChild(scroller);
        await fireEvent.scroll(scroller);
        await waitFor(() => expect(tip.style.top).toBe('252px'));
        scroller.remove();

        triggerBox = {left: 300, top: 300, width: 40, height: 20};
        await fireEvent(window, new Event('resize'));
        await waitFor(() => expect(tip.style.left).toBe('245px'));
    });
});
