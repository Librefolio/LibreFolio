// @vitest-environment jsdom
/**
 * Where the two date pickers open their calendar (FS-P3: moved onto the placement engine,
 * `utils/layout/anchoredPlacement.ts`).
 *
 * The grids were written against each picker's hand-made placement before the move: the snapshots are what the old
 * code answered. jsdom lays nothing out, so the field's box is stubbed at each grid point. Both pickers place the
 * calendar from an estimated height (it is not measured), so nothing else needs stubbing.
 *
 * - `SingleDatePicker`: 280 px wide, about 330 high; above when the room below (less 8 px) is under 330 and above is
 *   larger; 4 px from the field; its left edge on the field's, 4 px from both side edges (the old code kept 4 px from
 *   the left edge only).
 * - `DateRangePicker`: two months (560 px) or one (280 px, under 576 px of viewport), about 380 or 420 high; 8 px from
 *   the fields and from every edge; above when the room below is under that height and above is larger.
 */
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

    it('one month on a narrow viewport: keeps the old geometry over the grid', async () => {
        viewport = {width: 400, height: 800};
        expect(await grid(openRange, [0, 200, 300])).toMatchInlineSnapshot(`
          [
            "0,8 → below top=50 left=8px w=280px",
            "200,8 → below top=50 left=112px w=280px",
            "300,8 → below top=50 left=112px w=280px",
            "0,300 → below top=342 left=8px w=280px",
            "200,300 → below top=342 left=112px w=280px",
            "300,300 → below top=342 left=112px w=280px",
            "0,420 → above top=-8 left=8px w=280px",
            "200,420 → above top=-8 left=112px w=280px",
            "300,420 → above top=-8 left=112px w=280px",
            "0,428 → above top=0 left=8px w=280px",
            "200,428 → above top=0 left=112px w=280px",
            "300,428 → above top=0 left=112px w=280px",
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
