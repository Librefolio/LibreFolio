// @vitest-environment jsdom
/**
 * AssetProfileEditor (plan 68, E9b2): «Modifica i dati» of the «Profilo» tab opens the profile window in `save` mode over
 * the asset page.
 *
 * Pinned:
 * - closed, it reads nothing and mounts nothing;
 * - opened, it reads the catalogue, the profile of today («Adesso») and the enrichers' names, then mounts the window in
 *   `save` mode with the asset, its name, the catalogue, «Adesso» and the names (RN-25b: `sourceNames` reaches the
 *   window);
 * - «Salva Tutto» done: the profile memory of the asset is forgotten, the window closes, the page is told (it reads the
 *   tab again); «Annulla» closes and tells nothing.
 * - PERF-1: the enrichers' list is the session's, read once however often the editor opens and shared with
 *   `loadProfileSources`; a failed read closes with the tab's message and is asked again at the next opening; an account
 *   change while it is being read raises no error message and hands the window nothing of the previous account.
 *
 * How it is tested: the API a spy per method; the profile window stood in by a recorder of its props (its own test is
 * `ProfileEditModal.test.ts`).
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const profileWindow = vi.hoisted(() => {
    const mounts: Array<Record<string, unknown>> = [];
    function ProfileEditModalStandIn(anchor: ChildNode, props: Record<string, unknown>): void {
        const element = document.createElement('div');
        element.setAttribute('data-testid', 'stand-in-profile-window');
        anchor.before(element);
        mounts.push(props);
    }
    return {mounts, ProfileEditModalStandIn};
});
vi.mock('$lib/features/assets/profile/ProfileEditModal.svelte', () => ({default: profileWindow.ProfileEditModalStandIn}));

vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (!cache.has(prop))
                    cache.set(
                        prop,
                        vi.fn(async () => undefined),
                    );
                return cache.get(prop);
            },
        },
    );
    return {zodiosApi, schemas, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()}}));

import {render, screen, setupI18n, waitFor} from '$test/component';
import {zodiosApi} from '$lib/api';
import {clearProfileMemory} from '$lib/features/assets/profile/profileStore';
import {loadProfileSources} from '$lib/features/assets/profile/profileSources';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import AssetProfileEditor from './AssetProfileEditor.svelte';

const api = (name: string) => vi.mocked((zodiosApi as unknown as Record<string, ReturnType<typeof vi.fn>>)[name]);
const queryFn = () => api('query_profile_api_v1_assets_profile_query_post');
const lastWindow = () => profileWindow.mounts.at(-1) as Record<string, unknown> & {onsaved: (pending: Record<string, unknown>) => void; oncancel: () => void};

const CATALOGUE = [{key: 'ter', shape: 'percentage', sign: 'non_negative', unit: null, groups: ['key_figures'], key_figure: true, charted: true, volatile: false, choices: [], map_keys: null, topic: 'costs'}];
const TODAY = {as_of: '2026-11-18T10:00:00Z', items: [{asset_id: 9, voices: {ter: [{date: '2026-11-18', through: '2026-11-18', value: '0.0022', source: 'justetf', update_id: 3, opened_on: '2026-11-08', source_date: null}]}, changes: null}]};
const ENRICHERS = {enrichers: [{code: 'justetf', name: 'justETF'}], default_order: {}};

/** The enrichers' list lasts the session (PERF-1): every case starts on an account of its own. */
let accounts = 0;
const nextAccount = () => transitionClientSession(`asset-profile-editor-${++accounts}`);
const enrichersFn = () => api('list_enrichers_api_v1_assets_enrichers_get');

beforeEach(async () => {
    await setupI18n();
    vi.clearAllMocks();
    nextAccount();
    clearProfileMemory();
    profileWindow.mounts.length = 0;
    api('profile_catalogue_api_v1_assets_profile_catalogue_get').mockResolvedValue({voices: CATALOGUE});
    queryFn().mockResolvedValue(TODAY);
    api('list_enrichers_api_v1_assets_enrichers_get').mockResolvedValue(ENRICHERS);
});

describe('AssetProfileEditor', () => {
    it('reads nothing and mounts nothing while closed', async () => {
        render(AssetProfileEditor, {open: false, assetId: 9, assetName: 'Vanguard FTSE All-World'});
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(queryFn()).not.toHaveBeenCalled();
        expect(screen.queryByTestId('stand-in-profile-window')).toBeNull();
    });

    it('opens the window in save mode with the catalogue, «Adesso» and the enrichers’ names', async () => {
        render(AssetProfileEditor, {open: true, assetId: 9, assetName: 'Vanguard FTSE All-World', assetType: 'ETF'});
        await waitFor(() => expect(profileWindow.mounts.length).toBeGreaterThan(0));
        expect(lastWindow().mode).toBe('save');
        // 87 B2 (D-27): the window knows the asset's type, to offer only the voices it has
        expect(lastWindow().assetType).toBe('ETF');
        expect(lastWindow().assetId).toBe(9);
        expect(lastWindow().assetName).toBe('Vanguard FTSE All-World');
        expect(lastWindow().catalogue).toEqual(CATALOGUE);
        expect(lastWindow().current).toEqual({ter: {value: '0.0022', source: 'justetf'}});
        expect(lastWindow().sourceNames).toEqual({justetf: 'justETF'});
    });

    it('after «Salva Tutto» forgets the asset’s profile, closes and tells the page; «Annulla» tells nothing', async () => {
        const onsaved = vi.fn();
        const view = render(AssetProfileEditor, {open: true, assetId: 9, assetName: 'Vanguard FTSE All-World', onsaved});
        await waitFor(() => expect(profileWindow.mounts.length).toBeGreaterThan(0));
        expect(queryFn()).toHaveBeenCalledTimes(1);

        lastWindow().onsaved({ter: {key: 'ter', kind: 'value', value: '0.0019', origin: 'new'}});
        await waitFor(() => expect(onsaved).toHaveBeenCalledOnce());

        // Closed and forgotten: opening again mounts a new window, on a new read of the profile of today. (The stand-in
        // leaves its element behind when unmounted, so the closing is read from the new mount, not from the DOM.)
        const mountsBefore = profileWindow.mounts.length;
        await view.rerender({open: true, assetId: 9, assetName: 'Vanguard FTSE All-World', onsaved});
        await waitFor(() => expect(queryFn()).toHaveBeenCalledTimes(2));
        await waitFor(() => expect(profileWindow.mounts.length).toBe(mountsBefore + 1));
        lastWindow().oncancel();
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(onsaved).toHaveBeenCalledOnce();
    });
});

describe('AssetProfileEditor — the enrichers’ list is the session’s (PERF-1)', () => {
    const OPEN = {open: true, assetId: 9, assetName: 'Vanguard FTSE All-World'};
    const mounted = async (before: number) => waitFor(() => expect(profileWindow.mounts.length).toBeGreaterThan(before));
    /** Lets every continuation of an answered read run: a macrotask after it. */
    const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

    function held() {
        let resolve!: (value: unknown) => void;
        let reject!: (reason: unknown) => void;
        const promise = new Promise<unknown>((yes, no) => {
            resolve = yes;
            reject = no;
        });
        enrichersFn().mockReturnValueOnce(promise as never);
        return {resolve, reject};
    }

    it('two editors one after the other read it once', async () => {
        const first = render(AssetProfileEditor, {...OPEN});
        await mounted(0);
        first.unmount();

        const before = profileWindow.mounts.length;
        render(AssetProfileEditor, {...OPEN});
        await mounted(before);

        expect(lastWindow().sourceNames).toEqual({justetf: 'justETF'});
        expect(enrichersFn()).toHaveBeenCalledTimes(1);
    });

    it('shares it with the profile’s sources: what «Ultime variazioni» read is not asked again', async () => {
        await loadProfileSources();

        render(AssetProfileEditor, {...OPEN});
        await mounted(0);

        expect(lastWindow().sourceNames).toEqual({justetf: 'justETF'});
        expect(enrichersFn()).toHaveBeenCalledTimes(1);
    });

    it('a failed read closes with the tab’s message, once, and the next opening asks again', async () => {
        enrichersFn().mockRejectedValueOnce(new Error('offline') as never);
        const view = render(AssetProfileEditor, {...OPEN});
        await waitFor(() => expect(toasts.error).toHaveBeenCalledTimes(1));
        expect(profileWindow.mounts).toHaveLength(0);
        view.unmount();

        render(AssetProfileEditor, {...OPEN});
        await mounted(0);

        expect(lastWindow().sourceNames).toEqual({justetf: 'justETF'});
        expect(enrichersFn()).toHaveBeenCalledTimes(2);
        expect(toasts.error).toHaveBeenCalledTimes(1);
    });

    it.each(['answers', 'fails'] as const)('an account change while it is being read, which then %s: no error message, nothing of the previous account in a window', async (end) => {
        const older = held();
        render(AssetProfileEditor, {...OPEN});
        await waitFor(() => expect(enrichersFn()).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(queryFn()).toHaveBeenCalledTimes(1));
        await flush();
        enrichersFn().mockResolvedValue({enrichers: [{code: 'justetf', name: 'second account'}], default_order: {}});

        nextAccount();
        if (end === 'answers') older.resolve({enrichers: [{code: 'justetf', name: 'first account'}], default_order: {}});
        else older.reject(new Error('offline'));
        await flush();
        await flush();

        expect(toasts.error).not.toHaveBeenCalled();
        for (const window of profileWindow.mounts) expect(window.sourceNames).not.toEqual({justetf: 'first account'});
    });
});
