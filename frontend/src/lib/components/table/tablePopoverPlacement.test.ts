// @vitest-environment jsdom
/**
 * Where a table's two popovers open (FS-P3: moved onto the placement engine, `utils/layout/anchoredPlacement.ts`), and
 * how they close now that the full-screen backdrop is gone.
 *
 * The grids were written against each popover's hand-made placement before the move: the snapshots are what the old
 * code answered. jsdom lays nothing out, so the trigger's box is stubbed at each grid point and the popover's size is
 * stubbed on both the box and `offsetWidth`/`offsetHeight` (the old code read the offsets). Viewport 1000 × 800.
 *
 * - `ColumnVisibilityToggle`: right edge on the trigger's right edge, 8 px from every viewport edge; above when the
 *   room below (less 8 px) is under the panel's height (at most 400) and the room above is larger; 4 px from the
 *   trigger; kept inside the screen vertically too.
 * - `DataTableColumnFilter`: left edge on the trigger's, 8 px from the side edges; above only when the room below
 *   (less 8 px) is under the panel's height and the room above is more than it; 4 px from the trigger.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import ColumnVisibilityToggle from './ColumnVisibilityToggle.svelte';
import DataTableColumnFilter from './DataTableColumnFilter.svelte';

const VIEWPORT = {width: 1000, height: 800};
const TRIGGER = {width: 100, height: 32};

/** Trigger tops: the top edge, the middle, the bands where the side changes, the bottom edge. */
const TOPS = [8, 300, 500, 506, 510, 520, 600, 760];
/** Trigger lefts: against the left edge, the middle, against the right edge. */
const LEFTS = [0, 400, 900];

let triggerAt = {left: 0, top: 0};
let panel = {width: 300, height: 250};

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

function isTrigger(el: HTMLElement): boolean {
    return el.dataset.testid === 'column-visibility-toggle' || el.dataset.testid === 'probe-anchor';
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', VIEWPORT.width);
    vi.stubGlobal('innerHeight', VIEWPORT.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        if (isTrigger(this)) return rect(triggerAt.left, triggerAt.top, TRIGGER.width, TRIGGER.height);
        return rect(0, 0, panel.width, panel.height);
    });
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockImplementation(function (this: HTMLElement) {
        return isTrigger(this) ? TRIGGER.width : panel.width;
    });
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockImplementation(function (this: HTMLElement) {
        return isTrigger(this) ? TRIGGER.height : panel.height;
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    document.body.innerHTML = '';
});

const px = (value: string): number | null => (value === '' ? null : Number.parseFloat(value));

/** The popover's geometry on screen, as one line: side, top, left. A popover anchored by its `bottom` reports its top. */
function geometry(el: HTMLElement): string {
    const top = px(el.style.top) ?? VIEWPORT.height - (px(el.style.bottom) ?? 0) - panel.height;
    const side = top < triggerAt.top ? 'above' : 'below';
    return `${triggerAt.left},${triggerAt.top} → ${side} top=${top} left=${el.style.left}`;
}

function fakeTable() {
    return {
        getColumnsForVisibility: () => [{id: 'name', header: 'Name', visible: true}],
        toggleColumnVisibilityById: vi.fn(),
        setColumnOrder: vi.fn(),
        resetColumnLayout: vi.fn(),
    };
}

async function openColumns(): Promise<HTMLElement> {
    render(ColumnVisibilityToggle, {props: {tableRef: fakeTable() as never}});
    await fireEvent.click(screen.getByTestId('column-visibility-toggle'));
    return screen.findByTestId('column-visibility-dropdown');
}

async function openFilter(): Promise<HTMLElement> {
    const anchor = document.createElement('button');
    anchor.dataset.testid = 'probe-anchor';
    anchor.className = 'filter-btn';
    document.body.append(anchor);
    render(DataTableColumnFilter, {type: 'text', anchorElement: anchor, onApply: vi.fn(), onClose: vi.fn()});
    const popover = screen.getByTestId('column-filter');
    // The second measure, after the first frame.
    await new Promise((resolve) => requestAnimationFrame(resolve));
    return popover;
}

async function grid(open: () => Promise<HTMLElement>): Promise<string[]> {
    const lines: string[] = [];
    for (const top of TOPS) {
        for (const left of LEFTS) {
            triggerAt = {left, top};
            lines.push(geometry(await open()));
            cleanup();
            document.body.innerHTML = '';
        }
    }
    return lines;
}

describe('ColumnVisibilityToggle — where the panel opens', () => {
    it('keeps the old geometry over the grid', async () => {
        panel = {width: 300, height: 250};
        expect(await grid(openColumns)).toMatchInlineSnapshot(`
          [
            "0,8 → below top=44 left=8px",
            "400,8 → below top=44 left=200px",
            "900,8 → below top=44 left=692px",
            "0,300 → below top=336 left=8px",
            "400,300 → below top=336 left=200px",
            "900,300 → below top=336 left=692px",
            "0,500 → below top=536 left=8px",
            "400,500 → below top=536 left=200px",
            "900,500 → below top=536 left=692px",
            "0,506 → below top=542 left=8px",
            "400,506 → below top=542 left=200px",
            "900,506 → below top=542 left=692px",
            "0,510 → below top=542 left=8px",
            "400,510 → below top=542 left=200px",
            "900,510 → below top=542 left=692px",
            "0,520 → above top=266 left=8px",
            "400,520 → above top=266 left=200px",
            "900,520 → above top=266 left=692px",
            "0,600 → above top=346 left=8px",
            "400,600 → above top=346 left=200px",
            "900,600 → above top=346 left=692px",
            "0,760 → above top=506 left=8px",
            "400,760 → above top=506 left=200px",
            "900,760 → above top=506 left=692px",
          ]
        `);
    });

    it('a panel taller than 400 px counts as 400, and stays inside the screen', async () => {
        panel = {width: 300, height: 700};
        triggerAt = {left: 400, top: 300};
        expect(geometry(await openColumns())).toMatchInlineSnapshot(`"400,300 → below top=336 left=200px"`);
    });
});

describe('DataTableColumnFilter — where the popover opens', () => {
    it('keeps the old geometry over the grid', async () => {
        panel = {width: 300, height: 250};
        expect(await grid(openFilter)).toMatchInlineSnapshot(`
          [
            "0,8 → below top=44 left=8px",
            "400,8 → below top=44 left=400px",
            "900,8 → below top=44 left=692px",
            "0,300 → below top=336 left=8px",
            "400,300 → below top=336 left=400px",
            "900,300 → below top=336 left=692px",
            "0,500 → below top=536 left=8px",
            "400,500 → below top=536 left=400px",
            "900,500 → below top=536 left=692px",
            "0,506 → below top=542 left=8px",
            "400,506 → below top=542 left=400px",
            "900,506 → below top=542 left=692px",
            "0,510 → below top=546 left=8px",
            "400,510 → below top=546 left=400px",
            "900,510 → below top=546 left=692px",
            "0,520 → above top=266 left=8px",
            "400,520 → above top=266 left=400px",
            "900,520 → above top=266 left=692px",
            "0,600 → above top=346 left=8px",
            "400,600 → above top=346 left=400px",
            "900,600 → above top=346 left=692px",
            "0,760 → above top=506 left=8px",
            "400,760 → above top=506 left=400px",
            "900,760 → above top=506 left=692px",
          ]
        `);
    });
});

describe('DataTableColumnFilter — little room on both sides', () => {
    it('opens above when the panel fits there with 4 + 4 px, else below (declared: it opened above as soon as the room passed its height, up to 3 px off the screen)', async () => {
        // 520 px high: below there is never room for 250 px from these tops. The old code answered
        // 251 → above top=-3 and 255 → above top=1: a panel touching or crossing the top edge.
        vi.stubGlobal('innerHeight', 520);
        panel = {width: 300, height: 250};
        const lines: string[] = [];
        for (const top of [250, 251, 255, 258, 262]) {
            triggerAt = {left: 400, top};
            const popover = await openFilter();
            const at = px(popover.style.top) ?? 520 - (px(popover.style.bottom) ?? 0) - panel.height;
            lines.push(`${top} → ${at < top ? 'above' : 'below'} top=${at}`);
            cleanup();
            document.body.innerHTML = '';
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "250 → below top=286",
            "251 → below top=287",
            "255 → below top=291",
            "258 → above top=4",
            "262 → above top=8",
          ]
        `);
    });
});

describe('ColumnVisibilityToggle — how it closes without the backdrop', () => {
    /** A pointer click: the press, then the click (`detail` 1). */
    async function pointerClick(target: Element): Promise<void> {
        await fireEvent.pointerDown(target);
        await fireEvent.click(target, {detail: 1});
    }

    it('a click outside closes it and presses nothing under it', async () => {
        const under = document.createElement('button');
        const pressed = vi.fn();
        under.addEventListener('click', pressed);
        document.body.append(under);
        await openColumns();
        await pointerClick(under);
        expect(screen.queryByTestId('column-visibility-dropdown')).toBeNull();
        expect(pressed).not.toHaveBeenCalled();
    });

    it('a click on the trigger closes it, and does not open it again', async () => {
        await openColumns();
        await pointerClick(screen.getByTestId('column-visibility-toggle'));
        expect(screen.queryByTestId('column-visibility-dropdown')).toBeNull();
    });

    it('a click inside keeps it open', async () => {
        const dropdown = await openColumns();
        await pointerClick(dropdown);
        expect(screen.getByTestId('column-visibility-dropdown')).toBeInTheDocument();
    });
});
