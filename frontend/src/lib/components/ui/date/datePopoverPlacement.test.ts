// @vitest-environment jsdom
/**
 * Where the two date pickers open their calendar (FS-P3: moved onto the placement engine,
 * `utils/layout/anchoredPlacement.ts`).
 *
 * The grids were written against each picker's hand-made placement before the move: the snapshots are what the old
 * code answered. jsdom lays nothing out, so the field's box is stubbed at each grid point. Both pickers place the
 * calendar from an estimated height (it is not measured), so nothing else needs stubbing.
 *
 * - `SingleDatePicker`: 280 px wide, counted 330 high; above when the room below (less 8 px) is under 330 and above is
 *   larger; 4 px from the field; its left edge on the field's, 4 px from both side edges (the old code kept 4 px from
 *   the left edge only). Kept on screen as the other (FM-5c).
 * - `DateRangePicker`: two months side by side (560 px) or stacked (280 px, under 576 px of viewport), counted 380 or
 *   420 high, or their measured height when that is larger; 8 px from the fields; above when the room below is under
 *   that height and above is larger. Where that would leave the screen, it moves back to 8 px from the edge, over the
 *   fields if it must; on a screen shorter than itself it scrolls inside (FM-5b). jsdom measures nothing: the last
 *   blocks give the calendar its height.
 */
import {tick} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import SingleDatePicker from './SingleDatePicker.svelte';
import DateRangePicker from './DateRangePicker.svelte';

const FIELD = {width: 160, height: 34};
const TID = 'probe';

/** Field tops: the top edge, the middle, the bands where the side changes, the bottom edge. */
const TOPS = [8, 300, 420, 428, 436, 500, 700];

let viewport = {width: 1000, height: 800};
let fieldAt = {left: 0, top: 0};

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

/** The field the calendar hangs from: the single picker's first box, or the box holding the range's two inputs. */
function isField(el: HTMLElement): boolean {
    const parent = el.parentElement;
    if (parent?.dataset.testid === `${TID}-root` && parent.firstElementChild === el) return true;
    return !!el.querySelector(':scope > label > [data-testid="date-range-input-start"]');
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', viewport.width);
    vi.stubGlobal('innerHeight', viewport.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        if (isField(this)) return rect(fieldAt.left, fieldAt.top, FIELD.width, FIELD.height);
        return rect(0, 0, 0, 0);
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve));

function line(el: HTMLElement): string {
    const width = el.style.width ? ` w=${el.style.width}` : '';
    const top = Number.parseFloat(el.style.top);
    return `${fieldAt.left},${fieldAt.top} → ${top < fieldAt.top ? 'above' : 'below'} top=${top} left=${el.style.left}${width}`;
}

async function openSingle(): Promise<string> {
    render(SingleDatePicker, {props: {value: '2024-03-15', onchange: vi.fn(), testid: TID}});
    await fireEvent.click(screen.getByTestId(`${TID}-calendar-button`));
    await nextFrame();
    return line(screen.getByTestId(`${TID}-popover`));
}

async function openRange(): Promise<string> {
    render(DateRangePicker, {props: {start: '2024-01-01', end: '2024-03-01', showPresets: false, showCustomWindow: false, onchange: vi.fn()}});
    await fireEvent.focus(screen.getByTestId('date-range-input-start'));
    await nextFrame();
    return line(screen.getByTestId('date-range-popover'));
}

async function grid(open: () => Promise<string>, lefts: number[]): Promise<string[]> {
    vi.stubGlobal('innerWidth', viewport.width);
    vi.stubGlobal('innerHeight', viewport.height);
    const lines: string[] = [];
    for (const top of TOPS) {
        for (const left of lefts) {
            fieldAt = {left, top};
            lines.push(await open());
            cleanup();
        }
    }
    return lines;
}

describe('SingleDatePicker — where the calendar opens', () => {
    // Declared (FS-P3): 4 px from the right edge too. The old calendar stopped at the edge itself (left 720 at
    // x = 800 for 280 px in 1000); everything else is the old answer.
    it('keeps the old geometry over the grid, 4 px from both side edges', async () => {
        // Its height as drawn, estimated from the classes: unmeasured, it would count as 330 and move 4 px up at 428.
        vi.spyOn(HTMLElement.prototype, 'scrollHeight', 'get').mockReturnValue(300);
        viewport = {width: 1000, height: 800};
        expect(await grid(openSingle, [0, 400, 800])).toMatchInlineSnapshot(`
          [
            "0,8 → below top=46 left=4px",
            "400,8 → below top=46 left=400px",
            "800,8 → below top=46 left=716px",
            "0,300 → below top=338 left=4px",
            "400,300 → below top=338 left=400px",
            "800,300 → below top=338 left=716px",
            "0,420 → below top=458 left=4px",
            "400,420 → below top=458 left=400px",
            "800,420 → below top=458 left=716px",
            "0,428 → below top=466 left=4px",
            "400,428 → below top=466 left=400px",
            "800,428 → below top=466 left=716px",
            "0,436 → above top=102 left=4px",
            "400,436 → above top=102 left=400px",
            "800,436 → above top=102 left=716px",
            "0,500 → above top=166 left=4px",
            "400,500 → above top=166 left=400px",
            "800,500 → above top=166 left=716px",
            "0,700 → above top=366 left=4px",
            "400,700 → above top=366 left=400px",
            "800,700 → above top=366 left=716px",
          ]
        `);
    });
});

describe('SingleDatePicker — the calendar stays inside the screen (FM-5c)', () => {
    const EDGE = 8;
    /** Estimated from the classes, not measured in a browser: one month, six weeks. */
    const ONE_MONTH = 300;

    let contentHeight = 0;
    let resized: Array<() => void> = [];

    const isPanel = (el: HTMLElement) => el.dataset.testid === `${TID}-popover`;

    beforeEach(() => {
        resized = [];
        contentHeight = ONE_MONTH;
        vi.spyOn(HTMLElement.prototype, 'scrollHeight', 'get').mockImplementation(function (this: HTMLElement) {
            return isPanel(this) ? contentHeight : 0;
        });
        vi.stubGlobal(
            'ResizeObserver',
            class {
                constructor(private readonly callback: ResizeObserverCallback) {}
                observe(target: HTMLElement) {
                    if (isPanel(target)) resized.push(() => this.callback([], this as unknown as ResizeObserver));
                }
                unobserve() {}
                disconnect() {}
            },
        );
    });

    function setScreen(width: number, height: number): void {
        viewport = {width, height};
        vi.stubGlobal('innerWidth', width);
        vi.stubGlobal('innerHeight', height);
    }

    async function open(top: number, left = 20): Promise<HTMLElement> {
        fieldAt = {left, top};
        await openSingle();
        return screen.getByTestId(`${TID}-popover`);
    }

    /** The calendar's box on screen: its content, cut at its `max-height` when it has one. */
    function boxOf(panel: HTMLElement) {
        const top = Number.parseFloat(panel.style.top);
        const max = Number.parseFloat(panel.style.maxHeight);
        const height = Number.isNaN(max) ? contentHeight : Math.min(contentHeight, max);
        return {top, bottom: top + height, height};
    }

    function expectInside(panel: HTMLElement): void {
        const {top, bottom} = boxOf(panel);
        expect(top, 'its top').toBeGreaterThanOrEqual(EDGE);
        expect(bottom, 'its bottom').toBeLessThanOrEqual(viewport.height - EDGE);
    }

    describe.each([
        {phone: 'a small phone', width: 375, height: 600},
        {phone: 'a phone on its side', width: 667, height: 375},
    ])('$phone, $width × $height', ({width, height}) => {
        it.each([
            ['at the top', 8],
            ['halfway', Math.round(height / 2) - 17],
            ['at the bottom', height - 42],
            ['half scrolled out above', -20],
            ['half scrolled out below', height - 10],
        ])('the field %s: all of it is on screen', async (_where, top) => {
            setScreen(width, height);
            const panel = await open(top);
            expectInside(panel);
            expect(boxOf(panel).height, 'nothing cut off: the screen has the room').toBe(ONE_MONTH);
        });
    });

    it('a screen shorter than the calendar: it fills the height and scrolls inside', async () => {
        setScreen(667, 280);
        const panel = await open(120);
        expect(boxOf(panel)).toEqual({top: EDGE, bottom: 280 - EDGE, height: 280 - EDGE * 2});
        expect(panel, 'jsdom loads no CSS: the class says it scrolls').toHaveClass('overflow-y-auto');
        expect(panel.style.overscrollBehavior, 'the page behind it stays still').toBe('contain');
    });

    it('its height changes while it is open: it moves to stay inside', async () => {
        setScreen(375, 667);
        const panel = await open(300);
        expect(boxOf(panel).bottom, 'premise: it opens under the field, near the bottom').toBeGreaterThan(620);
        contentHeight = 340;
        for (const notify of resized) notify();
        await tick();
        expectInside(panel);
    });

    it('4 px from both side edges, as before', async () => {
        setScreen(375, 667);
        expect((await open(100, 0)).style.left).toBe('4px');
        cleanup();
        expect((await open(100, 300)).style.left).toBe('91px');
    });

    // Guard, green before the change: where the calendar fits, its place is the one of the plain rule in the header.
    it.each([
        {screen: 'a phone', width: 375, height: 800},
        {screen: 'a laptop', width: 1280, height: 720},
        {screen: 'a desktop', width: 1920, height: 1080},
    ])('on $screen, a calendar that fits opens exactly where it did', async ({width, height}) => {
        setScreen(width, height);
        let fitting = 0;
        for (let top = 8; top < height - 34; top += 37) {
            const below = height - (top + 34) - EDGE;
            const above = top - EDGE;
            const old = below < 330 && above > below ? top - 4 - 330 : top + 34 + 4;
            const panel = await open(top);
            const {top: now} = boxOf(panel);
            expect(panel.style.overscrollBehavior, 'nothing to scroll: the wheel stays the page’s').toBe('');
            cleanup();
            if (old < EDGE || old + ONE_MONTH > height - EDGE) continue;
            fitting += 1;
            expect(now, `field at ${top}`).toBe(old);
        }
        expect(fitting, 'premise: most places fit').toBeGreaterThan(12);
    });
});

describe('DateRangePicker — where the calendar opens', () => {
    it('two months: keeps the old geometry over the grid', async () => {
        viewport = {width: 1000, height: 800};
        expect(await grid(openRange, [0, 400, 800])).toMatchInlineSnapshot(`
          [
            "0,8 → below top=50 left=8px w=560px",
            "400,8 → below top=50 left=400px w=560px",
            "800,8 → below top=50 left=432px w=560px",
            "0,300 → below top=342 left=8px w=560px",
            "400,300 → below top=342 left=400px w=560px",
            "800,300 → below top=342 left=432px w=560px",
            "0,420 → above top=32 left=8px w=560px",
            "400,420 → above top=32 left=400px w=560px",
            "800,420 → above top=32 left=432px w=560px",
            "0,428 → above top=40 left=8px w=560px",
            "400,428 → above top=40 left=400px w=560px",
            "800,428 → above top=40 left=432px w=560px",
            "0,436 → above top=48 left=8px w=560px",
            "400,436 → above top=48 left=400px w=560px",
            "800,436 → above top=48 left=432px w=560px",
            "0,500 → above top=112 left=8px w=560px",
            "400,500 → above top=112 left=400px w=560px",
            "800,500 → above top=112 left=432px w=560px",
            "0,700 → above top=312 left=8px w=560px",
            "400,700 → above top=312 left=400px w=560px",
            "800,700 → above top=312 left=432px w=560px",
          ]
        `);
    });

    // Declared (FM-5b): 8 px from the top edge too. The old calendar went to -8 and 0 (fields at 420 and 428).
    it('stacked months on a narrow viewport: keeps the old geometry over the grid, 8 px from the top edge', async () => {
        viewport = {width: 400, height: 800};
        expect(await grid(openRange, [0, 200, 300])).toMatchInlineSnapshot(`
          [
            "0,8 → below top=50 left=8px w=280px",
            "200,8 → below top=50 left=112px w=280px",
            "300,8 → below top=50 left=112px w=280px",
            "0,300 → below top=342 left=8px w=280px",
            "200,300 → below top=342 left=112px w=280px",
            "300,300 → below top=342 left=112px w=280px",
            "0,420 → above top=8 left=8px w=280px",
            "200,420 → above top=8 left=112px w=280px",
            "300,420 → above top=8 left=112px w=280px",
            "0,428 → above top=8 left=8px w=280px",
            "200,428 → above top=8 left=112px w=280px",
            "300,428 → above top=8 left=112px w=280px",
            "0,436 → above top=8 left=8px w=280px",
            "200,436 → above top=8 left=112px w=280px",
            "300,436 → above top=8 left=112px w=280px",
            "0,500 → above top=72 left=8px w=280px",
            "200,500 → above top=72 left=112px w=280px",
            "300,500 → above top=72 left=112px w=280px",
            "0,700 → above top=272 left=8px w=280px",
            "200,700 → above top=272 left=112px w=280px",
            "300,700 → above top=272 left=112px w=280px",
          ]
        `);
    });
});

/** How high the open calendar's content is, as the browser would lay it out: FM-5b. */
describe('DateRangePicker — the calendar stays inside the screen (FM-5b)', () => {
    const EDGE = 8;
    /** Estimated from the classes, not measured in a browser: two stacked months, and two side by side. */
    const STACKED = 600;
    const SIDE_BY_SIDE = 304;
    /** The line «choose the second date», shown after the first click. */
    const SECOND_DATE_LINE = 28;

    let contentHeight = 0;
    let observed: Array<{callback: ResizeObserverCallback; targets: Set<Element>}> = [];

    const isPanel = (el: HTMLElement) => el.dataset.testid === 'date-range-popover';

    beforeEach(() => {
        observed = [];
        vi.spyOn(HTMLElement.prototype, 'scrollHeight', 'get').mockImplementation(function (this: HTMLElement) {
            return isPanel(this) ? contentHeight : 0;
        });
        vi.stubGlobal(
            'ResizeObserver',
            class {
                private readonly entry: {callback: ResizeObserverCallback; targets: Set<Element>};
                constructor(callback: ResizeObserverCallback) {
                    this.entry = {callback, targets: new Set()};
                    observed.push(this.entry);
                }
                observe(target: Element) {
                    this.entry.targets.add(target);
                }
                unobserve(target: Element) {
                    this.entry.targets.delete(target);
                }
                disconnect() {
                    this.entry.targets.clear();
                }
            },
        );
    });

    function setScreen(width: number, height: number): void {
        viewport = {width, height};
        vi.stubGlobal('innerWidth', width);
        vi.stubGlobal('innerHeight', height);
    }

    async function open(top: number, left = 20): Promise<HTMLElement> {
        fieldAt = {left, top};
        render(DateRangePicker, {props: {start: '2024-01-01', end: '2024-03-01', showPresets: false, showCustomWindow: false, onchange: vi.fn()}});
        await fireEvent.focus(screen.getByTestId('date-range-input-start'));
        await nextFrame();
        return screen.getByTestId('date-range-popover');
    }

    /** The calendar's box on screen: its content, cut at its `max-height` when it has one. */
    function boxOf(panel: HTMLElement) {
        const top = Number.parseFloat(panel.style.top);
        const max = Number.parseFloat(panel.style.maxHeight);
        const height = Number.isNaN(max) ? contentHeight : Math.min(contentHeight, max);
        return {top, bottom: top + height, height};
    }

    function expectInside(panel: HTMLElement): void {
        const {top, bottom} = boxOf(panel);
        expect(top, 'its top').toBeGreaterThanOrEqual(EDGE);
        expect(bottom, 'its bottom').toBeLessThanOrEqual(viewport.height - EDGE);
    }

    describe.each([
        {phone: 'a small phone', width: 375, height: 667, content: STACKED},
        {phone: 'a phone', width: 375, height: 800, content: STACKED},
        {phone: 'a phone on its side', width: 667, height: 375, content: SIDE_BY_SIDE},
    ])('$phone, $width × $height', ({width, height, content}) => {
        it.each([
            ['at the top', 8],
            ['halfway', Math.round(height / 2) - 17],
            ['at the bottom', height - 42],
            ['half scrolled out above', -20],
            ['half scrolled out below', height - 10],
        ])('the fields %s: all of it is on screen', async (_where, top) => {
            setScreen(width, height);
            contentHeight = content;
            const panel = await open(top);
            expectInside(panel);
            expect(boxOf(panel).height, 'nothing cut off: the screen has the room').toBe(content);
        });
    });

    it('stacked months that fit above the fields sit right above them, never on them', async () => {
        setScreen(375, 800);
        contentHeight = STACKED;
        expect(boxOf(await open(700))).toEqual({top: 92, bottom: 692, height: STACKED});
    });

    it('a screen shorter than the calendar: it fills the height and scrolls inside', async () => {
        setScreen(375, 500);
        contentHeight = STACKED;
        const panel = await open(200);
        expect(boxOf(panel)).toEqual({top: EDGE, bottom: 500 - EDGE, height: 500 - EDGE * 2});
        expect(panel, 'jsdom loads no CSS: the class says it scrolls').toHaveClass('overflow-y-auto');
        expect(panel.style.overscrollBehavior, 'the page behind it stays still').toBe('contain');
    });

    it('it grows while open (the line for the second date): it moves up to stay inside', async () => {
        setScreen(375, 667);
        contentHeight = STACKED;
        const panel = await open(8);
        expect(boxOf(panel).bottom, 'premise: no more room under it').toBeGreaterThan(667 - EDGE - SECOND_DATE_LINE);

        contentHeight = STACKED + SECOND_DATE_LINE;
        for (const {callback, targets} of observed) if (targets.has(panel)) callback([], {} as ResizeObserver);
        await tick();
        expectInside(panel);
    });

    it('the phone turns while it is open: inside before and after', async () => {
        setScreen(375, 667);
        contentHeight = STACKED;
        const panel = await open(300);
        expectInside(panel);

        setScreen(667, 375);
        contentHeight = SIDE_BY_SIDE;
        fieldAt = {left: 20, top: 150};
        await fireEvent(window, new Event('resize'));
        await tick();
        expectInside(panel);
        expect(panel.style.width).toBe('560px');
    });

    it('the page scrolls under it: it follows the fields and never leaves the screen', async () => {
        setScreen(375, 667);
        contentHeight = STACKED;
        const panel = await open(500);
        for (const top of [400, 250, 100, -10]) {
            fieldAt = {left: 20, top};
            await fireEvent.scroll(window);
            await tick();
            expectInside(panel);
        }
    });

    // Declared: a laptop changes too, in the one band where the calendar went past the top edge (-44 to 7 px).
    it.each([344, 370, 395])('on a laptop, 1280 × 720, with the fields at %i it stops at 8 px from the top', async (top) => {
        setScreen(1280, 720);
        contentHeight = SIDE_BY_SIDE;
        expect(top - EDGE - 380, 'premise: the old place was past the edge').toBeLessThan(EDGE);
        expect(boxOf(await open(top, 400)).top).toBe(EDGE);
    });

    // Guard, green before the change: where the calendar fits, its place is the one of the plain rule in the header.
    it.each([
        {screen: 'a laptop', width: 1280, height: 720},
        {screen: 'a desktop', width: 1920, height: 1080},
    ])('on $screen, a calendar that fits opens exactly where it did', async ({width, height}) => {
        setScreen(width, height);
        contentHeight = SIDE_BY_SIDE;
        let fitting = 0;
        for (let top = 8; top < height - 34; top += 37) {
            const below = height - (top + 34) - EDGE;
            const above = top - EDGE;
            const old = below < 380 && above > below ? top - EDGE - 380 : top + 34 + EDGE;
            const panel = await open(top, 400);
            const {top: now} = boxOf(panel);
            expect(panel.style.overscrollBehavior, 'nothing to scroll: the wheel stays the page’s').toBe('');
            cleanup();
            if (old < EDGE || old + SIDE_BY_SIDE > height - EDGE) continue;
            fitting += 1;
            expect(now, `fields at ${top}`).toBe(old);
        }
        expect(fitting, 'premise: most places fit').toBeGreaterThan(15);
    });
});

describe('DateRangePicker — the calendar moved to the body closes without a backdrop', () => {
    /** A pointer click: the press, then the click (`detail` 1). */
    async function pointerClick(target: Element): Promise<void> {
        await fireEvent.pointerDown(target);
        await fireEvent.click(target, {detail: 1});
    }

    async function openPortal(): Promise<void> {
        viewport = {width: 1000, height: 800};
        fieldAt = {left: 100, top: 100};
        render(DateRangePicker, {props: {start: '2024-01-01', end: '2024-03-01', showPresets: false, showCustomWindow: false, usePortal: true, onchange: vi.fn()}});
        await fireEvent.focus(screen.getByTestId('date-range-input-start'));
        expect(screen.getByTestId('date-range-popover')).toBeInTheDocument();
    }

    it('a click outside closes it and presses nothing under it, even under a container that stops the click (a modal)', async () => {
        const modal = document.createElement('div');
        modal.addEventListener('click', (event) => event.stopPropagation());
        const under = document.createElement('button');
        const pressed = vi.fn();
        under.addEventListener('click', pressed);
        modal.append(under);
        document.body.append(modal);
        await openPortal();
        await pointerClick(under);
        expect(screen.queryByTestId('date-range-popover')).toBeNull();
        expect(pressed).not.toHaveBeenCalled();
        modal.remove();
    });

    it('the click that opened it by focusing a field does not close it', async () => {
        viewport = {width: 1000, height: 800};
        fieldAt = {left: 100, top: 100};
        render(DateRangePicker, {props: {start: '2024-01-01', end: '2024-03-01', showPresets: false, showCustomWindow: false, usePortal: true, onchange: vi.fn()}});
        const input = screen.getByTestId('date-range-input-start');
        // A real click on the field: the press focuses it (the calendar opens), then the click lands on it.
        await fireEvent.pointerDown(input);
        await fireEvent.focus(input);
        await fireEvent.click(input, {detail: 1});
        expect(screen.getByTestId('date-range-popover')).toBeInTheDocument();
    });

    it('a click inside keeps it open', async () => {
        await openPortal();
        await pointerClick(screen.getByTestId('date-range-popover'));
        expect(screen.getByTestId('date-range-popover')).toBeInTheDocument();
    });
});
