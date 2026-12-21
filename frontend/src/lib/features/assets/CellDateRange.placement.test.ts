// @vitest-environment jsdom
/**
 * CellDateRange — where the grace popover of a late interest opens (FS-P3: moved onto the placement engine), and how
 * it closes now that its full-screen backdrop is gone.
 *
 * The grid was written against the hand-made placement before the move: the snapshot is what the old code answered.
 * jsdom lays nothing out, so the trigger's box is stubbed at each grid point; the popover is placed from an estimated
 * size (at least 260 px wide, about 200 high), never measured. Viewport 1000 × 800.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import CellDateRange from './CellDateRange.svelte';

const VIEWPORT = {width: 1000, height: 800};
const TRIGGER = {width: 120, height: 20};
const TRIGGER_ID = 'celldr-late-trigger';
const POPOVER_ID = 'celldr-grace-popover';

/** Trigger tops: the top edge, the middle, the band where the side changes, the bottom edge. */
const TOPS = [0, 300, 572, 576, 580, 584, 700, 790];
/** Trigger lefts: against the left edge, the middle, against the right edge. */
const LEFTS = [0, 400, 900];

let triggerAt = {left: 0, top: 0};

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', VIEWPORT.width);
    vi.stubGlobal('innerHeight', VIEWPORT.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        if (this.dataset.testid === TRIGGER_ID) return rect(triggerAt.left, triggerAt.top, TRIGGER.width, TRIGGER.height);
        return rect(0, 0, 0, 0);
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    document.body.innerHTML = '';
});

function mountLate() {
    const onGraceDaysChange = vi.fn();
    render(CellDateRange, {start: '2024-01-01', end: '2024-12-31', isLateInterest: true, graceDays: 30, onGraceDaysChange, onchange: vi.fn()});
}

async function open(): Promise<HTMLElement> {
    mountLate();
    await fireEvent.click(screen.getByTestId(TRIGGER_ID));
    return screen.getByTestId(POPOVER_ID);
}

/** A pointer click: the press, then the click (`detail` 1). */
async function pointerClick(target: Element): Promise<void> {
    await fireEvent.pointerDown(target);
    await fireEvent.click(target, {detail: 1});
}

describe('CellDateRange — where the grace popover opens', () => {
    // Declared (FS-P3), against the old answer: 4 px from every edge, the right one too (left 736, was 740 at
    // x = 900); 4 px between the trigger and the popover above it too (top 376 at y = 580, was 380); below while 4 + 200
    // + 4 px fit there (from y = 576 it now opens above; the old code stayed below while more than 200 px were left).
    it('places it with the engine: 4 px from the trigger and from every edge', async () => {
        const lines: string[] = [];
        for (const top of TOPS) {
            for (const left of LEFTS) {
                triggerAt = {left, top};
                const popover = await open();
                const at = Number.parseFloat(popover.style.top);
                lines.push(`${left},${top} → ${at < top ? 'above' : 'below'} top=${at} left=${popover.style.left}`);
                cleanup();
            }
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "0,0 → below top=24 left=4px",
            "400,0 → below top=24 left=400px",
            "900,0 → below top=24 left=736px",
            "0,300 → below top=324 left=4px",
            "400,300 → below top=324 left=400px",
            "900,300 → below top=324 left=736px",
            "0,572 → below top=596 left=4px",
            "400,572 → below top=596 left=400px",
            "900,572 → below top=596 left=736px",
            "0,576 → above top=372 left=4px",
            "400,576 → above top=372 left=400px",
            "900,576 → above top=372 left=736px",
            "0,580 → above top=376 left=4px",
            "400,580 → above top=376 left=400px",
            "900,580 → above top=376 left=736px",
            "0,584 → above top=380 left=4px",
            "400,584 → above top=380 left=400px",
            "900,584 → above top=380 left=736px",
            "0,700 → above top=496 left=4px",
            "400,700 → above top=496 left=400px",
            "900,700 → above top=496 left=736px",
            "0,790 → above top=586 left=4px",
            "400,790 → above top=586 left=400px",
            "900,790 → above top=586 left=736px",
          ]
        `);
    });
});

describe('CellDateRange — the grace popover follows its trigger', () => {
    it('moves with it when the page scrolls (the backdrop no longer stops the scroll)', async () => {
        triggerAt = {left: 400, top: 300};
        const popover = await open();
        expect(popover.style.top).toBe('324px');
        triggerAt = {left: 400, top: 250};
        await fireEvent.scroll(window);
        expect(popover.style.top).toBe('274px');
    });
});

describe('CellDateRange — how the grace popover closes', () => {
    it('a click outside closes it and presses nothing under it', async () => {
        const under = document.createElement('button');
        const pressed = vi.fn();
        under.addEventListener('click', pressed);
        document.body.append(under);
        await open();
        await pointerClick(under);
        expect(screen.queryByTestId(POPOVER_ID)).toBeNull();
        expect(pressed).not.toHaveBeenCalled();
    });

    it('a click on the trigger closes it, and does not open it again', async () => {
        await open();
        await pointerClick(screen.getByTestId(TRIGGER_ID));
        expect(screen.queryByTestId(POPOVER_ID)).toBeNull();
    });

    it('a click inside keeps it open', async () => {
        await open();
        await pointerClick(screen.getByTestId('celldr-grace-y'));
        expect(screen.getByTestId(POPOVER_ID)).toBeInTheDocument();
    });
});
