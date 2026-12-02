// @vitest-environment jsdom
/**
 * CheckMenu — the clear of a filter menu is the standard Button (85 BTN-2c).
 *
 * It exists only while a value is on; it is a text link (`variant="link"`) named by its word (the caller's
 * `clearLabel`), never a toggle nor an option, so the options stay the only `[aria-selected]` under the menu's prefix;
 * a click calls `onclear`. The options are hand-written rows of a multi-select list (85 BTN: `role="option"` with
 * `aria-selected`, inside a `listbox` with `aria-multiselectable`), where they carried `aria-pressed` before.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {Filter} from 'lucide-svelte';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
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
