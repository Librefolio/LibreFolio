// @vitest-environment jsdom
/**
 * Sidebar — the dot of the «Settings» entry (lot CF-7d).
 *
 * An administrator with something to look at (a security check, or one of the notices beside them) finds a dot on the
 * «Settings» entry, the start of the path of dots that leads to the row to look at. Nothing else of the entry changes.
 *   - `sidebar-settings-attention-dot`, inside the entry's link, with `data-severity` = the store's `totalSeverity`;
 *   - its name, for who does not see it, is `settings.attention.count` with `totalCount`;
 *   - absent with nothing to look at, and for a member whatever the store holds.
 *
 * Set up as `Sidebar.names.test.ts` does; the checks' store is faked (its counting is `securityChecks.test.ts`'s) and the
 * auth store is the test's own, as the header's cases sign in through `GET /auth/me`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, within} from '$test/component';
import {assertEffectsRun} from '$test/runes.svelte';

const i18n = vi.hoisted(() => ({mark: (key: string, options?: {values?: Record<string, unknown>}): string => (options?.values ? `⟦${key}·${Object.values(options.values).join(',')}⟧` : `⟦${key}⟧`)}));
const world = vi.hoisted(() => ({totalCount: 0, totalSeverity: null as 'error' | 'warning' | null}));

vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const translator = readable(i18n.mark);
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: translator, t: translator};
});
vi.mock('$lib/components/layout/ChangelogModal.svelte', () => ({default: () => {}}));
vi.mock('$lib/components/layout/ConnectionSecurityIndicator.svelte', () => ({default: () => {}}));
vi.mock('$lib/features/settings/security/securityChecks.svelte', () => ({securityChecks: world}));

import {zodiosApi} from '$lib/api';
import {auth} from '$lib/stores/app/auth';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

// Loaded here, not in a hook: compiling the sidebar may take longer than a hook's 10 s when this file runs first.
const {default: Sidebar} = await import('./Sidebar.svelte');

const INSTANCE_ALIAS = 'get_instance_config_api_v1_system_instance_get';
const instanceEndpoint = zodiosApi as unknown as Record<typeof INSTANCE_ALIAS, () => Promise<InstanceConfig>>;
/** `GET /auth/me` as the spy sees it: the generated client's types are too deep for `vi.spyOn` to instantiate. */
const meEndpoint = zodiosApi as unknown as {get_me_api_v1_auth_me_get: () => Promise<unknown>};

async function signInAs(isSuperuser: boolean): Promise<void> {
    const user = {id: isSuperuser ? 7401 : 7402, username: 'cf7d', email: 'cf7d@example.com', is_active: true, is_superuser: isSuperuser, created_at: '2026-12-23T00:00:00Z'};
    vi.spyOn(meEndpoint, 'get_me_api_v1_auth_me_get').mockResolvedValueOnce({user});
    expect(await auth.checkAuth(), 'premise: the auth store signed the user in').toBe('authenticated');
}

function settingsEntry(collapsed = false): HTMLElement {
    const sidebar = render(Sidebar, {props: {collapsed, isOpen: false}}).container;
    const link = sidebar.querySelector<HTMLElement>('nav a[href="/settings"]');
    expect(link, 'barrier: the Settings entry is drawn').not.toBeNull();
    return link as HTMLElement;
}

beforeAll(() => {
    assertEffectsRun();
});

beforeEach(() => {
    auth.reset();
    world.totalCount = 0;
    world.totalSeverity = null;
    vi.spyOn(instanceEndpoint, INSTANCE_ALIAS).mockRejectedValue(new Error('no network in this test'));
});

afterEach(() => {
    cleanup();
    auth.reset();
    vi.restoreAllMocks();
});

describe('Sidebar — the dot of the Settings entry (CF-7d)', () => {
    it.each([
        ['warning', 2, false],
        ['error', 1, false],
        ['warning', 3, true],
    ] as const)('an administrator with a %s among %i things to look at (collapsed: %s): a dot, named by the count', async (severity, count, collapsed) => {
        await signInAs(true);
        world.totalCount = count;
        world.totalSeverity = severity;

        const entry = settingsEntry(collapsed);

        const dot = within(entry).getByTestId('sidebar-settings-attention-dot');
        expect(dot).toHaveAttribute('data-severity', severity);
        expect(entry, 'the count is said, not only drawn').toHaveTextContent(`⟦settings.attention.count·${count}⟧`);
    });

    it('nothing to look at: no dot', async () => {
        await signInAs(true);

        expect(within(settingsEntry()).queryByTestId('sidebar-settings-attention-dot')).toBeNull();
    });

    it('a member never has one, whatever the store holds', async () => {
        await signInAs(false);
        world.totalCount = 4;
        world.totalSeverity = 'error';

        expect(within(settingsEntry()).queryByTestId('sidebar-settings-attention-dot')).toBeNull();
    });
});
