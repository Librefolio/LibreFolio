// @vitest-environment jsdom
/**
 * Sidebar — the list of the pages scrolls with its bar hidden (SIDEBAR-SB of project 67, the developer, 09/12/2026).
 *
 * At a strong desktop zoom, and on a phone, the pages of the sidebar do not all fit: the list scrolls. The developer:
 * scrolling is right, the vertical bar is not. The same component is the phone's drawer, so one rule covers both.
 *
 * The contract under test, collapsed and expanded:
 *   - the list keeps `overflow-y-auto` (wheel, touch and keyboard still scroll it) and hides only the bar through the
 *     shared `scrollbar-hidden` of `app.css`;
 *   - it never scrolls sideways (`overflow-x-hidden`);
 *   - every page in it is a link with an `href`, so Tab reaches the last one and the browser scrolls it into view.
 * jsdom draws no scrollbar: the photos of the checkpoint prove the look, this file the classes the look comes from.
 *
 * Set up as `Sidebar.names.test.ts` (read `Sidebar.legal.test.ts` for what is replaced and why). Written red-first.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, within} from '$test/component';
import {assertEffectsRun} from '$test/runes.svelte';

vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const translator = readable((key: string): string => `⟦${key}⟧`);
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: translator, t: translator};
});
vi.mock('$lib/components/layout/ChangelogModal.svelte', () => ({default: () => {}}));
vi.mock('$lib/components/layout/ConnectionSecurityIndicator.svelte', () => ({default: () => {}}));

import {zodiosApi} from '$lib/api';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

// Loaded here, not in a hook: compiling the sidebar may take longer than a hook's 10 s when this file runs first.
const {default: Sidebar} = await import('./Sidebar.svelte');

const INSTANCE_ALIAS = 'get_instance_config_api_v1_system_instance_get';
const instanceEndpoint = zodiosApi as unknown as Record<typeof INSTANCE_ALIAS, () => Promise<InstanceConfig>>;

beforeAll(() => {
    assertEffectsRun();
});

beforeEach(() => {
    vi.spyOn(instanceEndpoint, INSTANCE_ALIAS).mockRejectedValue(new Error('no network in this test'));
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

describe('Sidebar — the pages scroll with the bar hidden (SIDEBAR-SB)', () => {
    it.each([false, true])('collapsed %s: the list scrolls vertically, never sideways, and hides its bar', (collapsed) => {
        const sidebar = render(Sidebar, {props: {collapsed, isOpen: true}}).container;

        const list = within(sidebar).getByTestId('sidebar-nav-scroll');

        expect(list.classList.contains('overflow-y-auto'), 'the list still scrolls: wheel, touch, keyboard').toBe(true);
        expect(list.classList.contains('overflow-x-hidden'), 'never sideways').toBe(true);
        expect(list.classList.contains('scrollbar-hidden'), 'the bar is hidden (app.css)').toBe(true);
    });

    it('every page in the list is a link with an href: Tab reaches the last one', () => {
        const sidebar = render(Sidebar, {props: {collapsed: false, isOpen: true}}).container;
        const list = within(sidebar).getByTestId('sidebar-nav-scroll');

        const links = Array.from(list.querySelectorAll('a'));

        expect(links.length, 'barrier: the list holds the pages').toBeGreaterThan(3);
        expect(
            links.filter((link) => !link.getAttribute('href')),
            'a link without an href is not in the Tab order',
        ).toEqual([]);
        expect(list.querySelectorAll('[tabindex="-1"]'), 'no page is taken out of the Tab order').toHaveLength(0);
    });
});
