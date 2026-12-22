// @vitest-environment jsdom
/**
 * The month list of the two date pickers' calendars (FM-5c): it can be seen and used.
 *
 * The list is a `SimpleSelect`'s, moved to `<body>` while open (H6-1). Two things follow, for each picker:
 * - **It is drawn over the calendar.** Both are fixed: the higher `z-index` wins, and at the same one the later in the
 *   page. The range calendar sat at 99999, over the backdrop it had (99998, gone since FS-P3), and covered the list. An
 *   ancestor with a stacking context of its own only lowers the calendar, never the list. jsdom paints nothing: the two
 *   numbers and the order in the page are what is pinned.
 * - **A click in it is a click in the calendar**, not outside it: the month changes and the calendar stays open. The
 *   calendar in its place hears the click after the list, which a browser may have removed by then and jsdom has not:
 *   there this pins the rule, not a defect seen in a browser.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, next to `datePopoverPlacement.test.ts`.
 */
import {tick} from 'svelte';
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import DateRangePicker from './DateRangePicker.svelte';
import SingleDatePicker from './SingleDatePicker.svelte';

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve));

beforeAll(async () => {
    await setupI18n();
});

async function openRange(usePortal: boolean): Promise<string> {
    render(DateRangePicker, {props: {start: '2024-01-01', end: '2024-03-01', showPresets: false, showCustomWindow: false, usePortal, onchange: vi.fn()}});
    await fireEvent.focus(screen.getByTestId('date-range-input-start'));
    return 'date-range-popover';
}

async function openSingle(): Promise<string> {
    render(SingleDatePicker, {props: {value: '2024-03-15', onchange: vi.fn(), testid: 'probe'}});
    await fireEvent.click(screen.getByTestId('probe-calendar-button'));
    return 'probe-popover';
}

/** A pointer click as a browser sends it: the presses, the release, the click (`detail` 1). */
async function pointerClick(target: Element): Promise<void> {
    await fireEvent.pointerDown(target);
    await fireEvent.mouseDown(target);
    await fireEvent.mouseUp(target);
    await fireEvent.click(target, {detail: 1});
    await tick();
}

/** The `z-index` an element declares: in its style, or in a `z-[…]` class (jsdom loads no CSS). */
function layerOf(el: HTMLElement): number {
    return Number(el.style.zIndex || /\bz-\[(\d+)\]/.exec(el.className)?.[1]);
}

describe.each([
    ['the range calendar moved to the body (an Asset cell)', () => openRange(true)],
    ['the range calendar in its place', () => openRange(false)],
    ['the calendar of one date', openSingle],
])('%s', (_name, open) => {
    /** Opens the calendar, then the month list of its first month. */
    async function openMonths() {
        const testId = await open();
        await nextFrame();
        const panel = screen.getByTestId(testId);
        const month = within(panel).getAllByTestId('calendar-month')[0];
        await pointerClick(month.querySelector('[aria-haspopup="listbox"]')!);
        const list = document.querySelector<HTMLElement>('[data-simpleselect-dropdown]');
        expect(list, 'premise: the month list is open').not.toBeNull();
        return {testId, panel, month, list: list!};
    }

    it('its month list is drawn over it', async () => {
        const {panel, list} = await openMonths();
        expect(panel.contains(list), 'premise: the list left the calendar').toBe(false);
        expect(layerOf(panel), 'premise: the calendar has a layer').toBeGreaterThan(0);
        expect(layerOf(list)).toBeGreaterThanOrEqual(layerOf(panel));
        expect(panel.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING, 'later in the page: over it on the same layer').toBeTruthy();
    });

    it('a month chosen in the list changes the month, and the calendar stays open', async () => {
        const {testId, month, list} = await openMonths();
        const before = month.dataset.month;
        expect(before, 'premise: another month is shown').not.toBe('1');
        await pointerClick(list.querySelector('[id$="-option-1"]')!);
        expect(screen.queryByTestId(testId), 'the calendar is still open').not.toBeNull();
        expect(screen.getAllByTestId('calendar-month')[0]).toHaveAttribute('data-month', '1');
        expect(document.querySelector('[data-simpleselect-dropdown]'), 'the list closed').toBeNull();
    });

    it('guard: a click elsewhere still closes the calendar', async () => {
        const testId = await open();
        await nextFrame();
        const elsewhere = document.body.appendChild(document.createElement('button'));
        try {
            await pointerClick(elsewhere);
            expect(screen.queryByTestId(testId)).toBeNull();
        } finally {
            elsewhere.remove();
        }
    });
});
