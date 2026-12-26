// @vitest-environment jsdom
/**
 * CheckMenu — the clear of a filter menu is the standard Button (85 BTN-2c).
 *
 * It exists only while a value is on; it is a text link (`variant="link"`) named by its word (the caller's
 * `clearLabel`), never a toggle nor an option, so the options stay the only `[aria-selected]` under the menu's prefix;
 * a click calls `onclear`. The options are hand-written rows of a multi-select list (85 BTN: `role="option"` with
 * `aria-selected`, inside a `listbox` with `aria-multiselectable`), where they carried `aria-pressed` before.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {createRawSnippet} from 'svelte';
import {Filter} from 'lucide-svelte';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import CheckMenu from './CheckMenu.svelte';

const TID = 'probe-menu';
const ITEMS = [
    {value: 'STOCK', label: 'Stocks', count: 3},
    {value: 'ETF', label: 'Funds', count: 2},
];

beforeAll(async () => {
    await setupI18n();
});

function mount(selected: string[]) {
    const ontoggle = vi.fn();
    const onclear = vi.fn();
    render(CheckMenu, {props: {label: 'Type', icon: Filter, items: ITEMS, selected, ontoggle, onclear, clearLabel: 'probe: clear the type', testId: TID}});
    return {ontoggle, onclear};
}

async function open(): Promise<HTMLElement> {
    await fireEvent.click(screen.getByTestId(`${TID}-button`));
    return screen.getByTestId(`${TID}-panel`);
}

describe('CheckMenu — the clear (85 BTN-2c)', () => {
    it('no value on: no clear', async () => {
        mount([]);
        const panel = await open();
        expect(within(panel).getByTestId(`${TID}-STOCK`), 'barrier: the panel is open').toBeInTheDocument();
        expect(within(panel).queryByTestId(`${TID}-clear`)).toBeNull();
    });

    it('a value on: the clear is a Button named by its word, never a toggle, and clears', async () => {
        const {onclear, ontoggle} = mount(['ETF']);
        const panel = await open();
        const clear = within(panel).getByTestId(`${TID}-clear`);
        expect(clear.tagName).toBe('BUTTON');
        expect(clear.textContent?.trim()).toBe('probe: clear the type');
        expect(clear.hasAttribute('aria-pressed'), 'the clear is never a toggle').toBe(false);
        expect(clear.hasAttribute('aria-selected'), 'nor an option: the options stay the only selectable rows').toBe(false);
        expect([...panel.querySelectorAll('[aria-selected]')].map((el) => el.getAttribute('data-testid'))).toEqual([`${TID}-STOCK`, `${TID}-ETF`]);
        expect(panel.querySelectorAll('[aria-pressed]'), 'no option is a toggle any more').toHaveLength(0);
        const list = within(panel).getByRole('listbox');
        expect(list, 'the options are one multi-select list').toHaveAttribute('aria-multiselectable', 'true');
        expect(
            within(list)
                .getAllByRole('option')
                .map((option) => [option.getAttribute('data-testid'), option.getAttribute('aria-selected')]),
            'each value is an option, selected while it is on',
        ).toEqual([
            [`${TID}-STOCK`, 'false'],
            [`${TID}-ETF`, 'true'],
        ]);
        await fireEvent.click(clear);
        expect(onclear).toHaveBeenCalledTimes(1);
        expect(ontoggle).not.toHaveBeenCalled();
    });
});

/**
 * The full form of the menu, the one the Assets list's type filter wears: the caller's own button, «Select all» and
 * «Clear all» on top whatever is on, and ids of the caller's own for the values.
 */
describe('CheckMenu — the full form', () => {
    const trigger = createRawSnippet<[{open: boolean; toggle: () => void}]>((args) => ({
        render: () => '<button type="button" data-testid="probe-trigger">probe: open</button>',
        setup: (node) => {
            node.addEventListener('click', () => args().toggle());
        },
    }));

    function mountFull(selected: string[]) {
        const onclear = vi.fn();
        const onselectall = vi.fn();
        const ontoggle = vi.fn();
        render(CheckMenu, {props: {label: 'Type', items: ITEMS, selected, ontoggle, onclear, clearLabel: 'probe: clear all', testId: TID, optionTestId: `${TID}-option`, trigger, selectAll: {label: 'probe: select all', onclick: onselectall}}});
        return {onclear, onselectall, ontoggle};
    }

    it('opens from the caller’s own button, and names the values with the caller’s prefix', async () => {
        const {ontoggle} = mountFull([]);
        expect(screen.queryByTestId(`${TID}-button`), 'the default button is not drawn').toBeNull();

        await fireEvent.click(screen.getByTestId('probe-trigger'));

        expect(screen.getAllByRole('option').map((option) => option.getAttribute('data-testid'))).toEqual([`${TID}-option-STOCK`, `${TID}-option-ETF`]);
        await fireEvent.click(screen.getByTestId(`${TID}-option-ETF`));
        expect(ontoggle.mock.calls).toEqual([['ETF']]);
    });

    it('offers «Select all» and «Clear all» on top, with nothing on as well', async () => {
        const {onclear, onselectall} = mountFull([]);
        await fireEvent.click(screen.getByTestId('probe-trigger'));

        await fireEvent.click(screen.getByRole('button', {name: 'probe: select all'}));
        await fireEvent.click(screen.getByRole('button', {name: 'probe: clear all'}));

        expect(onselectall).toHaveBeenCalledTimes(1);
        expect(onclear).toHaveBeenCalledTimes(1);
        expect(screen.getAllByRole('button', {name: 'probe: clear all'}), 'no second clear at the bottom').toHaveLength(1);
    });

    it('keeps a long name whole, on as many lines as it needs', async () => {
        mountFull([]);
        await fireEvent.click(screen.getByTestId('probe-trigger'));

        expect(within(screen.getByTestId(`${TID}-option-ETF`)).getByText('Funds')).not.toHaveClass('truncate');
    });
});

// The panel hangs from `SelectPopover` without a `placement`. jsdom has no layout: the two boxes and the viewport's width
// are stated, so this holds the wiring — the measure, and the edge written — and the E2E holds what a phone draws.
describe('CheckMenu — a panel that fits neither side of its trigger (RISK-LAB-PHONE)', () => {
    const PANEL_WIDTH = 240;

    async function openAt(viewportWidth: number): Promise<HTMLElement> {
        const box = (left: number, width: number) => ({left, right: left + width, width, top: 0, bottom: 0, height: 0, x: left, y: 0, toJSON: () => ({})}) as DOMRect;
        vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
            if (this.getAttribute('data-testid') === `${TID}-panel`) return box(0, PANEL_WIDTH);
            return this.querySelector(`[data-testid="${TID}-button"]`) ? box(154, 28) : box(0, 0);
        });
        Object.defineProperty(document.documentElement, 'clientWidth', {configurable: true, value: viewportWidth});
        mount([]);
        return open();
    }

    afterEach(() => {
        vi.restoreAllMocks();
        Reflect.deleteProperty(document.documentElement, 'clientWidth');
    });

    it('slides inside a phone: its left edge is written, 8 px short of the right edge of the screen', async () => {
        const panel = await openAt(320);
        // 320 − 8 − 240 = 72, counted from the trigger's left edge at 154.
        await waitFor(() => expect(panel.style.left).toBe('-82px'));
    });

    it('where it fits under the trigger, as on a desktop, it writes no edge of its own', async () => {
        const panel = await openAt(1280);
        expect(panel.getAttribute('style')).toBeNull();
        expect(panel.classList.contains('left-0')).toBe(true);
    });
});
