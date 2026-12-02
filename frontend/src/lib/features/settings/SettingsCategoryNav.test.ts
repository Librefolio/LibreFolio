// @vitest-environment jsdom
/**
 * SettingsCategoryNav — component test (Vitest + jsdom), project 76, lot S1a.
 *
 * The category menu every settings page shares (Global settings, Preferences, and from S1b Plugins), extracted from
 * the two copies those pages had. The pages' own tests (`SettingsLayout.test.ts`, `GlobalSettingsTab.test.ts`) stay
 * as they were and prove that nothing they had is lost; this file pins the component's own contract:
 *
 *   - **sidebar**: a vertical `tablist`, one `tab` per entry, «All» first, each with `{prefix}-category-{key}` and
 *     `aria-selected` (project 85: a choice in a list, not a toggle); a click reports the entry's id; an entry's icon is
 *     drawn, «All» has none;
 *   - **phone**: the «Category» label and a trigger (the standard `Button`, a disclosure with `aria-expanded`) with the
 *     page's label and icon; the list (a `listbox` of `option`s with `aria-selected`) opens and closes on the trigger,
 *     a choice reports its id and closes it, a click outside closes it, a click inside does not; the listener goes with
 *     the block;
 *   - **keys**: an entry's test id ends with its `testKey` when it has one (Preferences' «All», whose id is '').
 *
 * `$lib/i18n` is mocked with an identity translator: the label reads `settings.category`.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import {Globe, User} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, within} from '$test/component';

vi.mock('$lib/i18n', () => ({_: readable((key: string) => key)}));

import SettingsCategoryNav from './SettingsCategoryNav.svelte';

const ENTRIES = [
    {id: '', testKey: 'all', label: 'All'},
    {id: 'profile', icon: User, label: 'Profile'},
    {id: 'global', icon: Globe, label: 'Global'},
];

function mount(props: Record<string, unknown> = {}) {
    const onselect = vi.fn();
    const result = render(SettingsCategoryNav, {mode: 'sidebar', entries: ENTRIES, selected: '', onselect, testIdPrefix: 'nav', ...props} as never);
    return {...result, onselect};
}

afterEach(cleanup);

describe('SettingsCategoryNav — the sidebar', () => {
    it('draws one tab per entry, in order, each with its test id, in a vertical tablist', () => {
        const {container} = mount();
        const nav = container.querySelector('nav');
        expect(nav).not.toBeNull();
        expect(within(nav as HTMLElement).getByRole('tablist')).toHaveAttribute('aria-orientation', 'vertical');
        expect(
            within(nav as HTMLElement)
                .getAllByRole('tab')
                .map((tab) => tab.getAttribute('data-testid')),
        ).toEqual(['nav-category-all', 'nav-category-profile', 'nav-category-global']);
    });

    it('selects the selected entry alone', () => {
        mount({selected: 'global'});
        expect(['all', 'profile', 'global'].map((key) => screen.getByTestId(`nav-category-${key}`).getAttribute('aria-selected'))).toEqual(['false', 'false', 'true']);
    });

    it('reports the id of the entry clicked, «All» included', async () => {
        const {onselect} = mount({selected: 'profile'});
        await fireEvent.click(screen.getByTestId('nav-category-global'));
        await fireEvent.click(screen.getByTestId('nav-category-all'));
        expect(onselect.mock.calls).toEqual([['global'], ['']]);
    });

    it('draws an icon for a category and none for «All»; the selected one adds its chevron', () => {
        mount({selected: 'global'});
        expect(screen.getByTestId('nav-category-all').querySelectorAll('svg')).toHaveLength(0);
        expect(screen.getByTestId('nav-category-profile').querySelectorAll('svg')).toHaveLength(1);
        expect(screen.getByTestId('nav-category-global').querySelectorAll('svg')).toHaveLength(2);
    });

    it('adds no document listener', () => {
        const add = vi.spyOn(document, 'addEventListener');
        mount();
        expect(add).not.toHaveBeenCalledWith('click', expect.any(Function));
        add.mockRestore();
    });
});

describe('SettingsCategoryNav — the phone dropdown', () => {
    const phone = (props: Record<string, unknown> = {}) => mount({mode: 'phone', triggerLabel: 'Global', triggerIcon: Globe, selected: 'global', ...props});
    const block = () => screen.getByText('settings.category').closest('div') as HTMLElement;

    it("shows the label, and a trigger with the page's text and icon", () => {
        phone();
        expect(screen.getByTestId('nav-mobile-category-trigger')).toHaveTextContent('Global');
        // The chevron, plus the page's icon
        expect(screen.getByTestId('nav-mobile-category-trigger').querySelectorAll('svg')).toHaveLength(2);
        expect(within(block()).getAllByRole('button')).toHaveLength(1);
    });

    it('opens on the trigger, listing every entry with its test id, the selected one selected', async () => {
        phone();
        expect(screen.getByTestId('nav-mobile-category-trigger')).toHaveAttribute('aria-expanded', 'false');
        await fireEvent.click(screen.getByTestId('nav-mobile-category-trigger'));
        expect(screen.getByTestId('nav-mobile-category-trigger')).toHaveAttribute('aria-expanded', 'true');
        const menu = screen.getByTestId('nav-mobile-category-menu');
        expect(menu).toHaveAttribute('role', 'listbox');
        expect(
            within(menu)
                .getAllByRole('option')
                .map((option) => [option.getAttribute('data-testid'), option.getAttribute('aria-selected')]),
        ).toEqual([
            ['nav-mobile-category-all', 'false'],
            ['nav-mobile-category-profile', 'false'],
            ['nav-mobile-category-global', 'true'],
        ]);
    });

    it('reports a choice and closes in one press', async () => {
        const {onselect} = phone();
        await fireEvent.click(screen.getByTestId('nav-mobile-category-trigger'));
        await fireEvent.click(screen.getByTestId('nav-mobile-category-profile'));
        expect(onselect).toHaveBeenCalledWith('profile');
        expect(screen.queryByTestId('nav-mobile-category-menu')).toBeNull();
    });

    it('closes on a second press of the trigger and on a click outside, not on one inside', async () => {
        phone();
        const trigger = screen.getByTestId('nav-mobile-category-trigger');
        await fireEvent.click(trigger);
        await fireEvent.click(trigger);
        expect(screen.queryByTestId('nav-mobile-category-menu')).toBeNull();

        await fireEvent.click(trigger);
        await fireEvent.click(screen.getByText('settings.category'));
        expect(screen.getByTestId('nav-mobile-category-menu')).toBeInTheDocument();

        await fireEvent.click(document.body);
        expect(screen.queryByTestId('nav-mobile-category-menu')).toBeNull();
    });

    it('removes its document listener when it goes', () => {
        const remove = vi.spyOn(document, 'removeEventListener');
        phone();
        cleanup();
        expect(remove).toHaveBeenCalledWith('click', expect.any(Function));
        remove.mockRestore();
    });
});

describe('SettingsCategoryNav — counts and dots (76 S1b, the Plugins menu)', () => {
    const COUNTED = [
        {id: 'all', label: 'All', count: 3},
        {id: 'asset', icon: User, label: 'Prices', count: 2, dot: true},
        {id: 'fx', icon: Globe, label: 'FX rates', count: 0},
    ];

    it('shows each count, publishes it as data-count, and the dot with its label for screen readers', () => {
        mount({entries: COUNTED, selected: 'all', dotLabel: 'Has plugins to configure'});
        expect(['all', 'asset', 'fx'].map((key) => [screen.getByTestId(`nav-category-${key}`).getAttribute('data-count'), screen.getByTestId(`nav-category-${key}`).textContent?.replace(/\s+/g, ' ').trim()])).toEqual([
            ['3', 'All 3'],
            ['2', 'Prices Has plugins to configure 2'],
            ['0', 'FX rates 0'],
        ]);
        expect(within(screen.getByTestId('nav-category-asset')).getByTestId('nav-category-dot')).toBeInTheDocument();
        expect(within(screen.getByTestId('nav-category-fx')).queryByTestId('nav-category-dot')).toBeNull();
    });

    it('draws the same counts and dot in the phone dropdown', async () => {
        mount({mode: 'phone', entries: COUNTED, selected: 'all', triggerLabel: 'All', dotLabel: 'Has plugins to configure'});
        await fireEvent.click(screen.getByTestId('nav-mobile-category-trigger'));
        expect(screen.getByTestId('nav-mobile-category-asset')).toHaveAttribute('data-count', '2');
        expect(within(screen.getByTestId('nav-mobile-category-asset')).getByTestId('nav-mobile-category-dot')).toBeInTheDocument();
    });

    it('draws no count and no data-count for an entry without one (Global settings, Preferences)', () => {
        mount();
        expect(screen.getByTestId('nav-category-profile')).not.toHaveAttribute('data-count');
        expect(screen.getByTestId('nav-category-profile').textContent?.trim()).toBe('Profile');
    });
});
