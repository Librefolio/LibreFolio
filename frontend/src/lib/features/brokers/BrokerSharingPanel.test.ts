// @vitest-environment jsdom
/**
 * BrokerSharingPanel — component test (Vitest + jsdom).
 *
 * The panel decides who may see and who may change a broker. It is the UI half of
 * one endpoint whose contract is unusually sharp: the bulk PUT is documented as
 * *"sends the COMPLETE desired access list"* and the server diffs it against what
 * exists, so whatever this panel holds in `accesses` at the moment Save is pressed
 * becomes the whole truth for that broker. Everything below is written with that
 * in mind — most tests end on the body handed to the API, not on what the screen
 * says, because the body is the thing that changes permissions.
 *
 * Why a component test when `e2e/brokers/broker-sharing.spec.ts` already exists:
 * that spec drives the happy path against a live server, and the happy path is not
 * where this file's risk lives. The risk is in the three API calls failing, in the
 * arithmetic of shares, and in the guards — and reaching those through Playwright
 * means a server that refuses on demand, which is not a thing that exists here.
 * With `$lib/api` mocked, a rejected load, a rejected save, a save still in flight
 * and a user search that dies are each one line.
 *
 * The chart is stubbed (`$test/harness/SemiDonutChartStub.svelte`) for two reasons
 * spelled out in that file: ECharts cannot paint in jsdom, and stubbing it turns
 * `chartSlices` — a derivation whose only production consumer is a canvas — into
 * something readable. The E2E already proves a real canvas with a non-zero bitmap.
 *
 * What it deliberately does NOT assert:
 *   - translated text. Role labels, column titles, the confirm sentence and both
 *     button captions come from the four-language catalogue. Rows are addressed by
 *     `access-entry-{user_id}`, state by `data-testid`, and the one error message
 *     asserted verbatim is a string this test itself injected as the API's
 *     `response.data.detail`.
 *   - CSS classes. The colour of a role badge is not a contract; membership of a
 *     column is, and that is read from `sharing-{owners,editors,viewers}-column`.
 *   - the donut's pixels. `data-slices` is the *input* to the chart, nothing more.
 *
 * The Runes regressions require additive role trigger/option and Reset testids
 * in the owning production panel. pickRole uses those precise handles while
 * preserving its callers and its role/share postconditions. Older Reset/footer
 * lookups remain unchanged; they are not a selector-cleanup campaign.
 *
 * Left uncovered on purpose: `$: if (brokerId)` skipping a falsy id (broker ids
 * come from a route and are never 0), and the `readOnly` early-returns inside
 * `handleAddUser` / `startEdit` / `confirmRemove` / `handleSave` — when `readOnly`
 * is set the entire `{#if !readOnly}` block that hosts those controls is never
 * rendered, so the guards have no caller. What *is* asserted is the surface: that
 * a read-only panel offers no way in. The load-failed guards are asserted through
 * their public state (`data-access-state`) and by synthetic save dispatch, because
 * the real button is disabled (natively: a Save button off without a reason, 85 BTN-7;
 * only `busy` is `aria-disabled`, and the Button drops those clicks itself).
 *
 * The last block switches the UI language to French and reads the percentages the
 * panel prints — formatted numbers, never translated text. Its notes are beside it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync, tick} from 'svelte';
import {get} from 'svelte/store';
import {_ as translate, locale, waitLocale} from 'svelte-i18n';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

// --- Mocks --------------------------------------------------------------
// zodiosApi: a Proxy minting a cached spy per method, so `api[NAME]` in a test and
// the call inside the component are the same fn (pattern from AssetModal.test.ts).
vi.mock('$lib/api', () => {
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
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
// The contact row copies an address: the clipboard is mocked, the subject is what is handed to it.
const clipboard = vi.hoisted(() => ({writeTextToClipboard: vi.fn<(text: string) => Promise<void>>()}));
vi.mock('$lib/utils/clipboard', async (importOriginal) => ({...(await importOriginal<object>()), writeTextToClipboard: clipboard.writeTextToClipboard}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));

// $app/navigation: goto is the R3-F4 subject (leave flow navigates on success).
vi.mock('$app/navigation', () => ({goto: vi.fn()}));

// auth: a minimal controllable readable store. Default `user: null` keeps every
// pre-existing test on its current path (no self-service block); the leave
// tests set a user whose id is present in the mounted access list.
const authStore = vi.hoisted(() => {
    type AuthState = {user: {id: number; username: string} | null};
    let value: AuthState = {user: null};
    const subs = new Set<(v: AuthState) => void>();
    return {
        subscribe(fn: (v: AuthState) => void) {
            subs.add(fn);
            fn(value);
            return () => subs.delete(fn);
        },
        set(v: AuthState) {
            value = v;
            for (const fn of subs) fn(value);
        },
    };
});
vi.mock('$lib/stores/app/auth', () => ({auth: authStore}));
vi.mock('$lib/components/charts/SemiDonutChart.svelte', async () => ({
    default: (await import('$test/harness/SemiDonutChartStub.svelte')).default,
}));

import BrokerSharingPanel from './BrokerSharingPanel.svelte';
import BrokerSharingPanelHarness from '$test/harness/BrokerSharingPanelHarness.svelte';
import {zodiosApi} from '$lib/api';
import {goto} from '$app/navigation';
import {currentLanguage} from '$lib/stores/app/language';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {toasts} from '$lib/stores/app/toastStore.svelte';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const api = zodiosApi as any;
const gotoMock = vi.mocked(goto);
const LIST = 'list_broker_access_api_v1_brokers__broker_id__access_get';
const SEARCH = 'search_users_endpoint_api_v1_users_search_get';
const PUT = 'bulk_update_broker_access_api_v1_brokers__broker_id__access_put';
const DELETE_ME = 'leave_broker_access_api_v1_brokers__broker_id__access_me_delete';
const PATCH_ME = 'update_own_broker_role_api_v1_brokers__broker_id__access_me_patch';

type Role = 'OWNER' | 'EDITOR' | 'VIEWER';

// =========================================================================
// Fixtures
// =========================================================================

/**
 * One row of the access list, as the API returns it (share is a string there).
 *
 * `email` is optional and left OUT of the row when omitted (a list from before the address was read); pass `null` or
 * a non-string to build the malformed rows the panel must survive.
 */
function access(user_id: number, username: string, role: Role, share = 0, avatar_url: string | null = null, email?: unknown) {
    return {user_id, username, avatar_url, role, share_percentage: String(share), ...(email === undefined ? {} : {email})};
}

/** A promise the test decides when — and whether — to settle. */
function deferred<T>() {
    let resolve!: (v: T) => void;
    let reject!: (e: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

/** An axios-shaped rejection, which is what `trySave` knows how to read. */
function httpError(detail: string, status = 400) {
    return {response: {data: {detail}, status, statusText: 'Bad Request'}};
}

interface MountOptions {
    accesses?: ReturnType<typeof access>[];
    users?: {id: number; username: string; avatar_url: string | null}[];
    props?: Record<string, unknown>;
}

/**
 * Render the panel with both read calls programmed, and wait until the access list
 * is known-good. Failed reads are a different state, not an empty-good list.
 */
async function mountPanel({accesses = [], users = [], props = {}}: MountOptions = {}) {
    api[LIST].mockResolvedValue({items: accesses});
    api[SEARCH].mockResolvedValue({items: users});
    const utils = render(BrokerSharingPanel, {brokerId: 7, ...props});
    await settled();
    return utils;
}

async function settled() {
    await waitFor(() => expect(panel()).toHaveAttribute('data-access-state', 'ready'));
}

async function loadFailed() {
    await waitFor(() => expect(panel()).toHaveAttribute('data-access-state', 'error'));
}

function panel(): HTMLElement {
    return screen.getByTestId('broker-sharing-panel');
}

function panelErrorKey(): string | null {
    return panel().getAttribute('data-error-key');
}

function editErrorKey(): string | null {
    return screen.getByTestId('sharing-edit-user-modal').querySelector('[data-edit-error-key]')?.getAttribute('data-edit-error-key') ?? null;
}

// =========================================================================
// Readers — everything addressed by user id or by testid, never by position
// =========================================================================

function entry(userId: number): HTMLElement {
    return screen.getByTestId(`access-entry-${userId}`);
}

/** Which of the three role columns holds this user, or null when absent. */
function columnOf(userId: number): Role | null {
    const table: Record<string, Role> = {'sharing-owners-column': 'OWNER', 'sharing-editors-column': 'EDITOR', 'sharing-viewers-column': 'VIEWER'};
    for (const [testid, role] of Object.entries(table)) {
        if (within(screen.getByTestId(testid)).queryByTestId(`access-entry-${userId}`)) return role;
    }
    return null;
}

/** The ids currently rendered in one column, in DOM order. */
function idsIn(column: string): number[] {
    return [...screen.getByTestId(column).querySelectorAll('[data-testid^="access-entry-"]')].map((el) => Number(el.getAttribute('data-testid')!.replace('access-entry-', '')));
}

function saveBtn(): HTMLButtonElement {
    return screen.getByTestId('sharing-save-btn') as HTMLButtonElement;
}

function errorText(): string | null {
    return screen.queryByTestId('info-banner-error')?.textContent?.trim() ?? null;
}

/** The `data` array handed to SemiDonutChart, via the stub: each owner with its key, the user id its colour follows. */
function slices(): {key: number; name: string; percentage: number; avatarUrl: string | null}[] {
    return JSON.parse(screen.getByTestId('semi-donut-stub').getAttribute('data-slices') ?? '[]');
}

/** Body of the last bulk PUT — the whole point of the panel. */
function lastPutBody(): {user_id: number; role: Role; share_percentage: number}[] | undefined {
    return api[PUT].mock.calls.at(-1)?.[0];
}

// =========================================================================
// Drivers
// =========================================================================

/**
 * Legacy footer readers count the role trigger among otherwise unlabelled
 * buttons. Keep that same set when the trigger gains a testid; excluding it
 * would silently shift every existing Remove/Cancel index. New role selection
 * below does not use these positional readers.
 */
function plainButtons(scope: HTMLElement): HTMLButtonElement[] {
    return within(scope)
        .getAllByRole('button')
        .filter((b) => !b.hasAttribute('data-testid') || ['sharing-add-role-trigger', 'sharing-edit-role-trigger'].includes(b.getAttribute('data-testid')!)) as HTMLButtonElement[];
}

/**
 * Choose a role in the dropdown of `scope` (the add form or the edit dialog).
 *
 * The optional legacy argument is retained so all existing callers, including
 * F3, stay unchanged. Scope identity replaces the index. Picking OWNER must
 * still reveal the share input; picking any other role must remove it.
 */
async function pickRole(scope: HTMLElement, role: Role, _opts: {triggerIndex?: number} = {}) {
    const scopeId = scope.getAttribute('data-testid');
    expect(['sharing-add-form', 'sharing-edit-user-modal']).toContain(scopeId);
    const kind = scopeId === 'sharing-add-form' ? 'add' : 'edit';
    const prefix = `sharing-${kind}-role-option-`;
    await fireEvent.click(within(scope).getByTestId(`sharing-${kind}-role-trigger`));
    await waitFor(() => {
        expect(
            within(scope)
                .getAllByTestId(new RegExp(`^${prefix}`))
                .map((button) => button.getAttribute('data-testid')),
        ).toEqual(['OWNER', 'EDITOR', 'VIEWER'].map((value) => `${prefix}${value}`));
    });
    await fireEvent.click(within(scope).getByTestId(`${prefix}${role}`));
    await waitFor(() => expect(within(scope).queryAllByTestId(new RegExp(`^${prefix}`))).toHaveLength(0));

    if (role === 'OWNER') {
        await waitFor(() => expect(within(scope).getAllByRole('spinbutton')).toHaveLength(1));
    } else {
        await waitFor(() => expect(within(scope).queryAllByRole('spinbutton')).toHaveLength(0));
    }
}

/** The share field of a scope. Only rendered while the chosen role is OWNER. */
function shareInput(scope: HTMLElement): HTMLInputElement {
    return within(scope).getByRole('spinbutton') as HTMLInputElement;
}

/** Type into a `bind:value` number field; ends on the value it promises. */
async function typeShare(scope: HTMLElement, value: string) {
    const input = shareInput(scope);
    await fireEvent.input(input, {target: {value}});
    await waitFor(() => expect(input).toHaveValue(Number(value)));
}

/** Open the add dialog; ends when the form is on screen. */
async function openAdd(): Promise<HTMLElement> {
    await fireEvent.click(screen.getByTestId('sharing-add-user-btn'));
    await waitFor(() => expect(screen.getByTestId('sharing-add-form')).toBeInTheDocument());
    return screen.getByTestId('sharing-add-form');
}

/** Pick a candidate in the UserSearchSelect; ends when Add becomes usable. */
async function pickUser(userId: number) {
    await fireEvent.click(screen.getByTestId('sharing-user-select-trigger'));
    const option = await waitFor(() => {
        const el = document.querySelector(`[data-testid="search-select-option-${userId}"]`);
        expect(el).toBeTruthy();
        return el!;
    });
    await fireEvent.click(option);
    await waitFor(() => expect(screen.getByTestId('sharing-confirm-add')).toBeEnabled());
}

/** Open the edit dialog on a row; ends when the dialog is on screen. */
async function openEdit(userId: number): Promise<HTMLElement> {
    await fireEvent.click(entry(userId));
    await waitFor(() => expect(screen.getByTestId('sharing-edit-user-modal')).toBeInTheDocument());
    return screen.getByTestId('sharing-edit-user-modal');
}

/**
 * The edit dialog's footer buttons, by source order: close (×), role trigger,
 * Remove, Cancel. Asserted, not assumed — and each caller checks the effect.
 */
function editRemoveButton(dialog: HTMLElement): HTMLButtonElement {
    const buttons = plainButtons(dialog);
    expect(buttons).toHaveLength(4);
    return buttons[2];
}

beforeEach(() => {
    for (const name of [LIST, SEARCH, PUT, DELETE_ME, PATCH_ME]) api[name].mockReset();
    api[PUT].mockResolvedValue({results: [], success_count: 0});
    vi.mocked(toasts.success).mockClear();
    vi.mocked(toasts.error).mockClear();
    gotoMock.mockClear();
    clipboard.writeTextToClipboard.mockReset();
    clipboard.writeTextToClipboard.mockResolvedValue(undefined);
    authStore.set({user: null});
});

// =========================================================================
// Loading
// =========================================================================

describe('BrokerSharingPanel — loading', () => {
    it('publishes loading before the access read settles, then ready after it succeeds', async () => {
        await setupI18n();
        const flight = deferred<{items: ReturnType<typeof access>[]}>();
        api[LIST].mockReturnValue(flight.promise);

        render(BrokerSharingPanel, {brokerId: 7});

        expect(panel()).toHaveAttribute('data-access-state', 'loading');
        expect(panel()).toHaveAttribute('aria-busy', 'true');

        flight.resolve({items: [access(1, 'alice', 'OWNER', 1)]});

        await settled();
        expect(panel()).toHaveAttribute('aria-busy', 'false');
        expect(columnOf(1)).toBe('OWNER');
    });

    it('asks for the broker it was given and files each grant under its role', async () => {
        await setupI18n();
        await mountPanel({
            accesses: [access(1, 'alice', 'OWNER', 0.6), access(2, 'bob', 'EDITOR'), access(3, 'carol', 'VIEWER'), access(4, 'dave', 'OWNER', 0.4)],
        });

        expect(api[LIST]).toHaveBeenCalledWith({params: {broker_id: 7}});
        expect(idsIn('sharing-owners-column')).toEqual([1, 4]);
        expect(idsIn('sharing-editors-column')).toEqual([2]);
        expect(idsIn('sharing-viewers-column')).toEqual([3]);
        expect(errorText()).toBeNull();
    });

    it('normalises what the API sends: a string share becomes a number, an unusable one becomes zero', async () => {
        await setupI18n();
        // `share_percentage` arrives as a string from the JSON payload, and
        // `avatar_url` is typed loosely enough that a non-string can arrive.
        await mountPanel({
            accesses: [
                {user_id: 1, username: 'alice', avatar_url: 'http://img/a.png', role: 'OWNER', share_percentage: '0.25'},
                {user_id: 2, username: 'bob', avatar_url: 42, role: 'OWNER', share_percentage: 'not-a-number'},
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
            ] as any,
        });

        // Only alice reaches the chart: bob's unreadable share became 0, and the
        // chart drops zero-share owners. Her avatar is passed with the preview
        // suffix; bob's non-string avatar was coerced to null, so no initial-only
        // slice carries a bogus URL.
        expect(slices()).toEqual([{key: 1, name: 'alice', percentage: 25, avatarUrl: 'http://img/a.png?img_preview=64x64'}]);
        expect(columnOf(2)).toBe('OWNER');
    });

    it('hands the chart each owner’s user id as its key, the one its colour follows (§1.5), whatever the order of the list', async () => {
        await setupI18n();
        // Owners listed out of the order of their ids, and a viewer among them, who has no share and no slice.
        await mountPanel({
            accesses: [access(7, 'gina', 'OWNER', 0.3), access(2, 'bob', 'OWNER', 0.5), access(5, 'eve', 'VIEWER'), access(4, 'dora', 'OWNER', 0.2)],
        });

        expect(
            slices()
                .map((slice) => slice.name)
                .sort(),
            'barrier: the three owners reach the chart, the viewer does not',
        ).toEqual(['bob', 'dora', 'gina']);
        expect(Object.fromEntries(slices().map((slice) => [slice.name, slice.key]))).toEqual({gina: 7, bob: 2, dora: 4});
    });

    it('falls back to the initial of the name when a user has no picture, in every column', async () => {
        await setupI18n();
        await mountPanel({
            accesses: [access(1, 'alice', 'OWNER', 1, 'http://img/a.png'), access(2, 'bob', 'EDITOR'), access(3, 'carol', 'VIEWER')],
        });

        // alice has an avatar: an image carries her name, and no initial is drawn.
        // (`LazyImage` renders a placeholder and the real file, hence "at least".)
        expect(within(entry(1)).getAllByRole('img', {name: 'alice'}).length).toBeGreaterThan(0);
        expect(within(entry(1)).queryByText('A')).not.toBeInTheDocument();
        // bob and carol do not, in two differently-styled columns.
        expect(within(entry(2)).getByText('B')).toBeInTheDocument();
        expect(within(entry(3)).getByText('C')).toBeInTheDocument();
        expect(within(entry(2)).queryAllByRole('img')).toHaveLength(0);

        // …and the edit dialog makes the same choice for the same user.
        const dialog = await openEdit(2);
        expect(within(dialog).getByText('B')).toBeInTheDocument();
    });

    it('treats a response without an items list as an empty access list', async () => {
        await setupI18n();
        api[LIST].mockResolvedValue({});
        render(BrokerSharingPanel, {brokerId: 7});
        await settled();

        expect(idsIn('sharing-owners-column')).toEqual([]);
        expect(slices()).toEqual([]);
        expect(errorText()).toBeNull();
        expect(saveBtn()).toBeDisabled();
    });

    it('renders a failed load as a blocked, retryable state instead of an editable empty list', async () => {
        await setupI18n();
        api[LIST].mockRejectedValue(new Error('NEEDLE-LOAD-FAILED'));
        render(BrokerSharingPanel, {brokerId: 7});
        await loadFailed();

        // The failed GET is not collapsed into "empty, therefore safe to edit".
        expect(panelErrorKey()).toBe('brokers.sharing.loadFailedBlocking');
        expect(screen.getByTestId('sharing-load-error-state')).toBeInTheDocument();
        expect(screen.getByTestId('sharing-retry-load-btn')).toBeVisible();
        expect(panel()).toHaveAttribute('aria-invalid', 'true');
        expect(screen.queryByTestId('sharing-add-user-btn')).not.toBeInTheDocument();
        expect(idsIn('sharing-owners-column')).toEqual([]);
        expect(saveBtn()).toBeDisabled();
    });

    it('returns to a normal editable state after a failed load is retried successfully', async () => {
        await setupI18n();
        api[LIST].mockRejectedValueOnce(new Error('NEEDLE-FIRST-LOAD-FAILED')).mockResolvedValueOnce({items: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        render(BrokerSharingPanel, {brokerId: 7});
        await loadFailed();

        await fireEvent.click(screen.getByTestId('sharing-retry-load-btn'));

        await settled();
        expect(panel()).not.toHaveAttribute('aria-invalid');
        expect(errorText()).toBeNull();
        expect(columnOf(1)).toBe('OWNER');
        expect(screen.getByTestId('sharing-add-user-btn')).toBeVisible();
        expect(saveBtn()).toBeDisabled();
        expect(api[LIST]).toHaveBeenCalledTimes(2);

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());

        await fireEvent.click(saveBtn());

        await waitFor(() => expect(api[PUT]).toHaveBeenCalledTimes(1));
        expect(lastPutBody()).toEqual([
            {user_id: 1, role: 'OWNER', share_percentage: 1},
            {user_id: 2, role: 'EDITOR', share_percentage: 0},
        ]);
    });

    it('reloads when the broker changes, and drops the previous broker rows', async () => {
        await setupI18n();
        const {rerender} = await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});
        expect(columnOf(1)).toBe('OWNER');

        api[LIST].mockResolvedValue({items: [access(5, 'carol', 'VIEWER')]});
        await rerender({brokerId: 8});

        await waitFor(() => expect(columnOf(5)).toBe('VIEWER'));
        expect(api[LIST].mock.calls.map((c: [{params: {broker_id: number}}]) => c[0].params.broker_id)).toEqual([7, 8]);
        expect(screen.queryByTestId('access-entry-1')).not.toBeInTheDocument();
    });

    it('dismissing the error banner clears it', async () => {
        await setupI18n();
        api[LIST].mockRejectedValue(new Error('NEEDLE-DISMISS-ME'));
        render(BrokerSharingPanel, {brokerId: 7});
        await loadFailed();
        expect(panelErrorKey()).toBe('brokers.sharing.loadFailedBlocking');

        await fireEvent.click(within(screen.getByTestId('info-banner-error')).getByTestId('info-banner-dismiss'));

        await waitFor(() => expect(screen.queryByTestId('info-banner-error')).not.toBeInTheDocument());
        expect(panelErrorKey()).toBeNull();
    });
});

// =========================================================================
// Save
// =========================================================================

describe('BrokerSharingPanel — save', () => {
    it('sends the complete desired list, then reports success and stops offering to save', async () => {
        await setupI18n();
        const onChanged = vi.fn();
        const onCancel = vi.fn();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')], props: {onChanged, onCancel}});

        // A single local change: bob becomes an EDITOR.
        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(columnOf(2)).toBe('EDITOR'));
        expect(saveBtn()).toBeEnabled();

        await fireEvent.click(saveBtn());

        await waitFor(() => expect(api[PUT]).toHaveBeenCalledTimes(1));
        // Every grant travels, not just the edited one — the endpoint replaces.
        expect(lastPutBody()).toEqual([
            {user_id: 1, role: 'OWNER', share_percentage: 1},
            {user_id: 2, role: 'EDITOR', share_percentage: 0},
        ]);
        expect(api[PUT].mock.calls[0][1]).toEqual({params: {broker_id: 7}});
        expect(onChanged).toHaveBeenCalledTimes(1);
        expect(onCancel).toHaveBeenCalledTimes(1); // the modal wrapper's auto-close
        expect(toasts.success).toHaveBeenCalledTimes(1);
        // The saved state became the new baseline: nothing left to save.
        await waitFor(() => expect(saveBtn()).toBeDisabled());
        expect(errorText()).toBeNull();
    });

    it('F3 — after a successful save the bound hasChanges is already false when onCancel fires', async () => {
        await setupI18n();
        // The bug: the modal wrapper binds `hasChanges` and pops the unsaved-changes
        // confirm whenever it is true at close time. handleSave used to call
        // `onCancel` in the same flush that cleared the dirty state, so the binding
        // still read true and every successful save was followed by a "discard
        // changes?" dialog. The fix is `await tick()` before `onCancel?.()`.
        //
        // The harness binds hasChanges like the modal does and probes the value at
        // the exact moment onCancel fires; the mirror span proves the binding is
        // live before the save, so `false` afterwards is an observation, not a
        // constant.
        const onChanged = vi.fn();
        const onCancelProbe = vi.fn();
        api[LIST].mockResolvedValue({items: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        api[SEARCH].mockResolvedValue({items: []});
        render(BrokerSharingPanelHarness, {brokerId: 7, onChanged, onCancelProbe});
        await settled();

        const harnessFlag = () => screen.getByTestId('harness-has-changes').getAttribute('data-value');
        expect(harnessFlag()).toBe('false'); // clean baseline

        // Dirty the draft: bob becomes an EDITOR. The binding must go live —
        // without this, the probe's `false` below could never have read `true`.
        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());
        await waitFor(() => expect(harnessFlag()).toBe('true'));

        await fireEvent.click(saveBtn());

        await waitFor(() => expect(onCancelProbe).toHaveBeenCalledTimes(1));
        // F3: by the time the modal wrapper is asked to close, the bound value
        // has already recomputed to false — no unsaved-changes confirm.
        expect(onCancelProbe).toHaveBeenCalledWith(false);
        await waitFor(() => expect(harnessFlag()).toBe('false'));
    });

    it('embedded — no onCancel — saves without one and stays put', async () => {
        await setupI18n();
        const onChanged = vi.fn();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')], props: {onChanged}});

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());

        await fireEvent.click(saveBtn());

        await waitFor(() => expect(saveBtn()).toBeDisabled());
        expect(onChanged).toHaveBeenCalledTimes(1);
        expect(screen.getByTestId('broker-sharing-panel')).toBeInTheDocument();
    });

    it('renders a refused save inline, keeps the draft, and fires no toast', async () => {
        await setupI18n();
        const onChanged = vi.fn();
        const onCancel = vi.fn();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')], props: {onChanged, onCancel}});
        // The server's own words — injected here, so asserting them verbatim is
        // asserting a value this test provided, not a translation.
        api[PUT].mockRejectedValue(httpError('NEEDLE-SERVER-REFUSED', 400));

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());
        await fireEvent.click(saveBtn());

        await waitFor(() => expect(errorText()).toBe('NEEDLE-SERVER-REFUSED'));
        // `trySave` is called with `toast: false`, so the banner is the whole
        // report — a toast as well would be the same news twice.
        expect(toasts.error).not.toHaveBeenCalled();
        expect(toasts.success).not.toHaveBeenCalled();
        expect(onChanged).not.toHaveBeenCalled();
        expect(onCancel).not.toHaveBeenCalled();
        // The draft survives, and can be saved again.
        expect(columnOf(2)).toBe('EDITOR');
        expect(saveBtn()).toBeEnabled();
    });

    it('falls back to its own sentence when the failure carries no readable message', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        // An error whose only text is its class name: `trySave` calls that
        // uninformative and reaches for the caller's `fallback` instead.
        api[PUT].mockRejectedValue(new Error(''));

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());
        await fireEvent.click(saveBtn());

        // The sentence itself is a translation, so what is asserted is that the
        // banner appeared with something other than the empty message.
        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeInTheDocument());
        expect(errorText()).not.toBe('');
        expect(errorText()).not.toBe('Error');
    });

    it('is not offered while a save is in flight, and becomes available again if it fails', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        const flight = deferred<unknown>();
        api[PUT].mockReturnValue(flight.promise);

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());

        await fireEvent.click(saveBtn());
        await waitFor(() => expect(saveBtn()).toBeDisabled());

        flight.reject(httpError('NEEDLE-LATE-REFUSAL'));
        await waitFor(() => expect(errorText()).toBe('NEEDLE-LATE-REFUSAL'));
        expect(saveBtn()).toBeEnabled();
    });

    it('drops a second press while a save is in flight: one write, never two (85 BTN-7: the Save button is busy)', async () => {
        // Until 85 BTN-7 this case pinned the opposite: `disabled={!hasChanges || saving}` was the only thing between
        // the user and two concurrent writes, and jsdom's synthetic dispatch reached the handler of that disabled
        // button, so a second dispatch started a second PUT. The Save button is now the standard Button with
        // `busy={saving}`: `aria-busy` and `aria-disabled` while the write is in flight, the focus kept, and every
        // click dropped by the button itself before it reaches `handleSave` — the guard the old case was waiting for.
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        const flight = deferred<unknown>();
        api[PUT].mockReturnValue(flight.promise);

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(saveBtn()).toBeEnabled());

        await fireEvent.click(saveBtn());
        await waitFor(() => expect(saveBtn(), 'in flight, the Save button says it is busy').toHaveAttribute('aria-busy', 'true'));
        expect(saveBtn(), 'busy is off for the user').toBeDisabled();
        expect(saveBtn(), 'and never natively disabled: the focus stays on it').not.toHaveAttribute('disabled');
        expect(api[PUT], 'positive control: the first press started the write').toHaveBeenCalledTimes(1);

        await fireEvent.click(saveBtn());

        expect(api[PUT], 'the second press, in flight, is dropped: one write').toHaveBeenCalledTimes(1);
        flight.resolve({results: [], success_count: 0});
        await waitFor(() => expect(saveBtn()).not.toHaveAttribute('aria-busy'));
        expect(saveBtn(), 'saved, nothing left to save').toBeDisabled();
        expect(api[PUT], 'and no write was queued behind the first').toHaveBeenCalledTimes(1);
    });

    it('Reset puts the loaded configuration back and withdraws the offer to save', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        // No Reset control until something is actually different.
        expect(screen.queryByTestId('sharing-reset-btn')).not.toBeInTheDocument();

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(columnOf(2)).toBe('EDITOR'));

        // Its hard-coded English `title` («Reset») is gone (85 BTN-7): the icon Button is named by the catalogue,
        // `brokers.sharing.undoChanges`, as its accessible name, and carries no `title` at all.
        const reset = screen.getByTestId('sharing-reset-btn');
        const undoName = get(translate)('brokers.sharing.undoChanges');
        expect(undoName, 'premise: the catalogue words the name (svelte-i18n echoes a missing key back)').not.toBe('brokers.sharing.undoChanges');
        expect(reset).toHaveAccessibleName(undoName);
        expect(reset, 'no browser tooltip: the name is the accessible name').not.toHaveAttribute('title');
        await fireEvent.click(reset);

        await waitFor(() => expect(columnOf(2)).toBe('VIEWER'));
        expect(saveBtn()).toBeDisabled();
        expect(screen.queryByTestId('sharing-reset-btn')).not.toBeInTheDocument();
        expect(api[PUT]).not.toHaveBeenCalled();
    });
});

// =========================================================================
// Add user
// =========================================================================

describe('BrokerSharingPanel — add user', () => {
    it('opens on the full candidate list, minus everyone already granted access', async () => {
        await setupI18n();
        await mountPanel({
            accesses: [access(1, 'alice', 'OWNER', 1)],
            users: [
                {id: 1, username: 'alice', avatar_url: null},
                {id: 9, username: 'zoe', avatar_url: null},
            ],
        });

        await openAdd();
        await waitFor(() => expect(api[SEARCH]).toHaveBeenCalledWith({queries: {q: '', exclude_broker_id: 7}}));
        await fireEvent.click(screen.getByTestId('sharing-user-select-trigger'));

        // alice is already an owner, so she is filtered out client-side even
        // though the search answered with her.
        await waitFor(() => expect(document.querySelector('[data-testid="search-select-option-9"]')).toBeTruthy());
        expect(document.querySelector('[data-testid="search-select-option-1"]')).toBeNull();
        // One candidate left, so the "nobody to add" hint stays away.
        expect(screen.queryByTestId('sharing-no-other-users')).not.toBeInTheDocument();
    });

    it('does not call an unfinished search empty', async () => {
        // The hint is gated on `!loadingUsers` as well as on the list being empty,
        // which is the difference between "nobody to add" and "not answered yet".
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});
        const flight = deferred<{items: {id: number; username: string; avatar_url: string | null}[]}>();
        api[SEARCH].mockReturnValue(flight.promise);

        await openAdd();
        expect(screen.queryByTestId('sharing-no-other-users')).not.toBeInTheDocument();

        flight.resolve({items: []});

        await waitFor(() => expect(screen.getByTestId('sharing-no-other-users')).toBeInTheDocument());
    });

    it('reports a dead user search as "no candidates" — the same picture as an empty list', async () => {
        // Pinning current behaviour, not endorsing it: `loadSelectableUsers`
        // swallows the rejection into `availableUsers = []`, so a broken search
        // and a broker everyone already belongs to look identical to the user.
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});
        api[SEARCH].mockRejectedValue(new Error('NEEDLE-SEARCH-DOWN'));

        await openAdd();

        await waitFor(() => expect(screen.getByTestId('sharing-no-other-users')).toBeInTheDocument());
        expect(screen.queryByTestId('info-banner-error')).not.toBeInTheDocument();
        expect(screen.getByTestId('sharing-confirm-add')).toBeDisabled();
    });

    it('adds a viewer with no share, and leaves the chart alone', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        await openAdd();
        await pickUser(9);
        await fireEvent.click(screen.getByTestId('sharing-confirm-add'));

        await waitFor(() => expect(columnOf(9)).toBe('VIEWER'));
        expect(screen.queryByTestId('sharing-add-form')).not.toBeInTheDocument();
        expect(slices().map((s) => s.name)).toEqual(['alice']);
        expect(saveBtn()).toBeEnabled();
    });

    it('clamps a new owner share to what is still unallocated', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.4)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        const form = await openAdd();
        await pickRole(form, 'OWNER');
        expect(shareInput(form)).toHaveAttribute('max', '60'); // 100 − alice's 40
        await pickUser(9);
        await typeShare(screen.getByTestId('sharing-add-form'), '90');
        await fireEvent.click(screen.getByTestId('sharing-confirm-add'));

        await waitFor(() => expect(columnOf(9)).toBe('OWNER'));
        // 90 asked, 60 granted — `Math.min(newSharePercent, maxNewShare)`.
        expect(slices()).toEqual([
            {key: 1, name: 'alice', percentage: 40, avatarUrl: null},
            {key: 9, name: 'zoe', percentage: 60, avatarUrl: null},
        ]);
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toEqual([
            {user_id: 1, role: 'OWNER', share_percentage: 0.4},
            {user_id: 9, role: 'OWNER', share_percentage: 0.6},
        ]);
    });

    it('does not clamp the other end: a negative share is added as written', async () => {
        // The `min="0"` on the field is markup only — `handleAddUser` bounds the
        // value from above (`Math.min(…, maxNewShare)`) and never from below, so
        // a typed negative reaches the body as a negative fraction of ownership.
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.4)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        const form = await openAdd();
        await pickRole(form, 'OWNER');
        await pickUser(9);
        await typeShare(screen.getByTestId('sharing-add-form'), '-40');
        await fireEvent.click(screen.getByTestId('sharing-confirm-add'));

        await waitFor(() => expect(columnOf(9)).toBe('OWNER'));
        // Below zero, so the chart drops the slice: on screen this owner simply
        // has no wedge, while the number travels to the server intact.
        expect(slices().map((s) => s.name)).toEqual(['alice']);
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toContainEqual({user_id: 9, role: 'OWNER', share_percentage: -0.4});
    });

    it('drops a typed share when the role moves away from owner', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.2)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        const form = await openAdd();
        await pickRole(form, 'OWNER');
        await typeShare(form, '50');
        await pickRole(form, 'EDITOR'); // hides the field *and* zeroes the value
        await pickUser(9);
        await fireEvent.click(screen.getByTestId('sharing-confirm-add'));

        await waitFor(() => expect(columnOf(9)).toBe('EDITOR'));
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toContainEqual({user_id: 9, role: 'EDITOR', share_percentage: 0});
    });

    it('refuses to add nobody, from the button and from the keyboard alike', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.5)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        const form = await openAdd();
        expect(screen.getByTestId('sharing-confirm-add')).toBeDisabled();

        // Enter in the share field calls `handleAddUser` directly, bypassing the
        // disabled button — which is why the function needs its own `!selectedUser`
        // guard, and has one.
        await pickRole(form, 'OWNER');
        await typeShare(form, '30');
        await fireEvent.keyDown(shareInput(form), {key: 'Enter'});

        expect(screen.getByTestId('sharing-add-form')).toBeInTheDocument();
        expect(idsIn('sharing-owners-column')).toEqual([1]);
        expect(saveBtn()).toBeDisabled();
    });

    it('closing the add dialog forgets the selection', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)], users: [{id: 9, username: 'zoe', avatar_url: null}]});

        await openAdd();
        await pickUser(9);
        const closed = plainButtons(screen.getByTestId('sharing-add-user-modal'));
        expect(closed).toHaveLength(3); // header ×, role trigger, footer Cancel
        await fireEvent.click(closed[2]);
        await waitFor(() => expect(screen.queryByTestId('sharing-add-form')).not.toBeInTheDocument());

        await openAdd();
        expect(screen.getByTestId('sharing-confirm-add')).toBeDisabled();
        expect(idsIn('sharing-viewers-column')).toEqual([]);
    });
});

// =========================================================================
// Edit and remove
// =========================================================================

describe('BrokerSharingPanel — edit and remove', () => {
    it('opens on the row it was asked about, with that row values', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.35), access(2, 'bob', 'VIEWER')]});

        const dialog = await openEdit(1);

        // Pre-filled from the entry, not from the previous dialog: the share field
        // is present (so the role read OWNER) and carries alice's own 35%.
        expect(shareInput(dialog)).toHaveValue(35);
        expect(within(dialog).getByText('alice')).toBeInTheDocument();
    });

    it('moves a user between columns and zeroes the share the role no longer allows', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.7), access(2, 'bob', 'OWNER', 0.3)]});

        const dialog = await openEdit(2);
        await pickRole(dialog, 'VIEWER', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));

        await waitFor(() => expect(columnOf(2)).toBe('VIEWER'));
        expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();
        expect(slices()).toEqual([{key: 1, name: 'alice', percentage: 70, avatarUrl: null}]);
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toContainEqual({user_id: 2, role: 'VIEWER', share_percentage: 0});
    });

    it('cancelling an edit changes nothing', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});

        const dialog = await openEdit(2);
        await pickRole(dialog, 'OWNER', {triggerIndex: 1});
        await typeShare(dialog, '10');
        const buttons = plainButtons(dialog);
        expect(buttons).toHaveLength(4); // ×, role trigger, Remove, Cancel
        await fireEvent.click(buttons[3]);

        await waitFor(() => expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument());
        expect(columnOf(2)).toBe('VIEWER');
        expect(saveBtn()).toBeDisabled();
    });

    it('Enter in the share field confirms the edit; another key leaves the dialog open', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.4), access(2, 'bob', 'VIEWER')]});
        const dialog = await openEdit(2);
        await pickRole(dialog, 'OWNER');
        await typeShare(dialog, '30');

        await fireEvent.keyDown(shareInput(dialog), {key: 'Tab'});
        expect(columnOf(2)).toBe('VIEWER');
        await fireEvent.keyDown(shareInput(dialog), {key: 'Enter'});

        await waitFor(() => expect(columnOf(2)).toBe('OWNER'));
        expect(slices()).toContainEqual({key: 2, name: 'bob', percentage: 30, avatarUrl: null});
    });

    it('the ✕ of «Add user» closes it and forgets the person chosen', async () => {
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)], users: [{id: 3, username: 'carol', avatar_url: null}]});
        await openAdd();
        await pickUser(3);

        await fireEvent.click(within(screen.getByTestId('sharing-add-user-modal')).getByRole('button', {name: get(translate)('common.close')}));
        await waitFor(() => expect(screen.queryByTestId('sharing-add-form')).toBeNull());

        await openAdd();
        expect(screen.getByTestId('sharing-confirm-add')).toBeDisabled();
    });

    it('the ✕ of the edit window closes it and applies nothing', async () => {
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR');

        await fireEvent.click(within(dialog).getByRole('button', {name: get(translate)('common.close')}));

        await waitFor(() => expect(screen.queryByTestId('sharing-edit-user-modal')).toBeNull());
        expect(columnOf(2)).toBe('VIEWER');
        expect(screen.getByTestId('sharing-save-btn')).toBeDisabled();
    });

    it('removing a user asks first, and the answer decides', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});

        // Say no.
        await fireEvent.click(editRemoveButton(await openEdit(2)));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-cancel')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-cancel')).not.toBeInTheDocument());
        expect(columnOf(2)).toBe('VIEWER');
        expect(saveBtn()).toBeDisabled();

        // Say yes.
        await fireEvent.click(editRemoveButton(await openEdit(2)));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));

        await waitFor(() => expect(screen.queryByTestId('access-entry-2')).not.toBeInTheDocument());
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toEqual([{user_id: 1, role: 'OWNER', share_percentage: 1}]);
    });

    it('refuses to remove the only owner, and says so without opening the dialog', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});

        await fireEvent.click(editRemoveButton(await openEdit(1)));

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeInTheDocument());
        expect(panelErrorKey()).toBe('brokers.sharing.lastOwnerRemovalWarning');
        expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument();
        expect(columnOf(1)).toBe('OWNER');
        expect(saveBtn()).toBeDisabled();
    });

    it('allows removing an owner once a second one exists', async () => {
        // The guard counts owners, so the same click is refused above and allowed
        // here — the precondition is the count, not the role.
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 0.5), access(4, 'dave', 'OWNER', 0.5)]});

        await fireEvent.click(editRemoveButton(await openEdit(1)));

        await waitFor(() => expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(screen.queryByTestId('access-entry-1')).not.toBeInTheDocument());
        expect(idsIn('sharing-owners-column')).toEqual([4]);
    });
});

// =========================================================================
// Read-only
// =========================================================================

describe('BrokerSharingPanel — read-only', () => {
    it('shows who has access and offers no way to change it', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')], props: {readOnly: true}});

        expect(columnOf(1)).toBe('OWNER');
        expect(columnOf(2)).toBe('VIEWER');
        // Not "hidden": absent. There is no add button, no save row, and the
        // rows themselves are inert, so `startEdit`'s own guard is never reached.
        expect(screen.queryByTestId('sharing-add-user-btn')).not.toBeInTheDocument();
        expect(screen.queryByTestId('sharing-save-btn')).not.toBeInTheDocument();
        expect(entry(1)).toBeDisabled();
        expect(entry(2)).toBeDisabled();

        await fireEvent.click(entry(1));
        expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();
    });

    it('offers no reset either, whatever the data says', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)], props: {readOnly: true}});

        expect(screen.getByTestId('broker-sharing-panel'), 'presence barrier: the panel is drawn').toBeInTheDocument();
        expect(screen.queryByTestId('sharing-reset-btn')).not.toBeInTheDocument();
        expect(screen.queryByTestId('sharing-add-user-modal')).not.toBeInTheDocument();
    });
});

// =========================================================================
// States the panel offers and the server refuses
//
// Each of these describes something a user can build here and press Save on. The
// endpoint rejects all three (400/422), so they are not holes in the permission
// model — they are configurations the panel lets someone assemble and only the
// round-trip refuses. Written as descriptions of today's behaviour: whichever way
// the decision goes, these are the tests that will say it changed.
// =========================================================================

describe('BrokerSharingPanel — states the panel offers', () => {
    it('lets total ownership pass 100%: it warns, and keeps Save available', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        expect(screen.queryByTestId('info-banner-warning')).not.toBeInTheDocument();

        // The edit dialog's share field bounds nothing: `saveEdit` divides by 100
        // and stores the result, and `max="100"` is markup only.
        const dialog = await openEdit(2);
        await pickRole(dialog, 'OWNER', {triggerIndex: 1});
        await typeShare(dialog, '250');
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));

        await waitFor(() => expect(screen.getByTestId('info-banner-warning')).toBeInTheDocument());
        expect(saveBtn()).toBeEnabled();
        await fireEvent.click(saveBtn());
        await waitFor(() => expect(api[PUT]).toHaveBeenCalled());
        expect(lastPutBody()).toContainEqual({user_id: 2, role: 'OWNER', share_percentage: 2.5});
    });

    it('refuses to demote the last owner to viewer or editor, and tells them to promote another owner first', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});

        const dialog = await openEdit(1);
        await pickRole(dialog, 'VIEWER', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));

        await waitFor(() => expect(editErrorKey()).toBe('brokers.sharing.lastOwnerDemotionWarning'));
        expect(columnOf(1)).toBe('OWNER');
        expect(screen.getByTestId('sharing-edit-user-modal')).toBeInTheDocument();
        expect(saveBtn()).toBeDisabled();
        expect(api[PUT]).not.toHaveBeenCalled();

        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));

        await waitFor(() => expect(editErrorKey()).toBe('brokers.sharing.lastOwnerDemotionWarning'));
        expect(columnOf(1)).toBe('OWNER');
        expect(saveBtn()).toBeDisabled();
    });

    it('keeps the last owner invariant intact after a refused demotion, so the old empty-list save path stays closed', async () => {
        await setupI18n();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});

        const dialog = await openEdit(1);
        await pickRole(dialog, 'VIEWER', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(editErrorKey()).toBe('brokers.sharing.lastOwnerDemotionWarning'));
        expect(columnOf(1)).toBe('OWNER');

        await fireEvent.click(editRemoveButton(screen.getByTestId('sharing-edit-user-modal')));

        await waitFor(() => expect(panelErrorKey()).toBe('brokers.sharing.lastOwnerRemovalWarning'));
        expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument();
        expect(columnOf(1)).toBe('OWNER');
        expect(saveBtn()).toBeDisabled();
        expect(api[PUT]).not.toHaveBeenCalled();
    });

    it('after a failed load, save refuses to write the unknown access list', async () => {
        await setupI18n();
        api[LIST].mockRejectedValue(new Error('NEEDLE-LOAD-FAILED'));
        api[SEARCH].mockResolvedValue({items: [{id: 9, username: 'zoe', avatar_url: null}]});
        render(BrokerSharingPanel, {brokerId: 7});
        await loadFailed();

        expect(screen.queryByTestId('sharing-add-user-btn')).not.toBeInTheDocument();
        expect(saveBtn()).toBeDisabled();
        await fireEvent.click(saveBtn());

        expect(api[PUT]).not.toHaveBeenCalled();
        expect(lastPutBody()).toBeUndefined();
        expect(panel()).toHaveAttribute('data-access-state', 'error');
    });
});

// =========================================================================
// Self-service leave (F4) — navigation ordering (R3-F4)
// =========================================================================

describe('BrokerSharingPanel — self-service leave (F4, R3-F4, R5-F4)', () => {
    /**
     * R3-F4: on a successful leave the panel must navigate to /brokers BEFORE
     * calling onChanged — on the broker detail page, onChanged reloads the very
     * broker that was just cascade-deleted, and when that reload threw, the
     * earlier order (onChanged first) skipped the goto entirely: the modal
     * stayed open over a stale page. The assertions therefore check not only
     * THAT both fire, but their invocation order.
     *
     * R5-F4: a successful leave ends with `onCancel?.()` so the host modal
     * (BrokerSharingModal's handleRequestClose) closes too, instead of staying
     * open over the /brokers page the goto just navigated to. The locked order
     * is therefore goto → onChanged → onCancel; a failed leave fires NONE of
     * the three (error toast only — the panel must stay open with its data).
     *
     * Both response branches are covered: broker_deleted true (last owner,
     * cascade) and false (access lost, broker survives) — both navigate.
     */

    /** Mount with alice (id 1) as the signed-in user and an OWNER of the broker. */
    async function mountAsAlice() {
        authStore.set({user: {id: 1, username: 'alice'}});
        const onChanged = vi.fn();
        const onCancel = vi.fn();
        await mountPanel({
            accesses: [access(1, 'alice', 'OWNER', 0.5), access(2, 'bob', 'OWNER', 0.5)],
            props: {onChanged, onCancel},
        });
        return {onChanged, onCancel};
    }

    /** Open the leave confirm and accept it; ends when the DELETE has fired. */
    async function confirmLeave() {
        await fireEvent.click(screen.getByTestId('sharing-self-leave-btn'));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(api[DELETE_ME]).toHaveBeenCalledTimes(1));
    }

    it('leave with broker surviving: navigates to /brokers BEFORE onChanged, then closes the host modal', async () => {
        await setupI18n();
        const {onChanged, onCancel} = await mountAsAlice();
        api[DELETE_ME].mockResolvedValue({success: true, message: 'Access removed', broker_deleted: false});

        await confirmLeave();
        // The confirm is spent — the modal closed.
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument());

        await waitFor(() => expect(gotoMock).toHaveBeenCalledWith('/brokers'));
        await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(1));
        // R5-F4: the host modal is closed after a successful leave.
        await waitFor(() => expect(onCancel).toHaveBeenCalledTimes(1));
        // R3-F4 + R5-F4: the ordering IS the fix — goto → onChanged → onCancel.
        expect(gotoMock.mock.invocationCallOrder[0]).toBeLessThan(onChanged.mock.invocationCallOrder[0]);
        expect(onChanged.mock.invocationCallOrder[0]).toBeLessThan(onCancel.mock.invocationCallOrder[0]);
        // The call carried the broker this panel is mounted for.
        expect(api[DELETE_ME].mock.calls[0][1]).toEqual({params: {broker_id: 7}});
        expect(toasts.success).toHaveBeenCalledTimes(1);
    });

    it('leave with broker cascade-deleted (last owner): same navigation, same order, same close', async () => {
        await setupI18n();
        const {onChanged, onCancel} = await mountAsAlice();
        api[DELETE_ME].mockResolvedValue({success: true, message: 'Broker deleted: the last owner left', broker_deleted: true});

        await confirmLeave();
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument());

        await waitFor(() => expect(gotoMock).toHaveBeenCalledWith('/brokers'));
        await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(onCancel).toHaveBeenCalledTimes(1));
        expect(gotoMock.mock.invocationCallOrder[0]).toBeLessThan(onChanged.mock.invocationCallOrder[0]);
        expect(onChanged.mock.invocationCallOrder[0]).toBeLessThan(onCancel.mock.invocationCallOrder[0]);
    });

    it('a failed leave neither navigates nor reports a change nor closes the modal', async () => {
        await setupI18n();
        const {onChanged, onCancel} = await mountAsAlice();
        api[DELETE_ME].mockRejectedValue(new Error('NEEDLE-LEAVE-FAILED'));

        await confirmLeave();

        await waitFor(() => expect(toasts.error).toHaveBeenCalledTimes(1));
        expect(gotoMock).not.toHaveBeenCalled();
        expect(onChanged).not.toHaveBeenCalled();
        // R5-F4: the failure path must not close the host modal either.
        expect(onCancel).not.toHaveBeenCalled();
    });

    it.each<['leave' | 'demote', Role, string]>([
        ['leave', 'OWNER', DELETE_ME],
        ['demote', 'EDITOR', PATCH_ME],
    ])('%s: a second «yes» before the answer is back sends nothing more', async (command, role, endpoint) => {
        await setupI18n();
        authStore.set({user: {id: 1, username: 'alice'}});
        await mountPanel({accesses: [access(1, 'alice', role, role === 'OWNER' ? 0.5 : 0), access(2, 'bob', 'OWNER', 0.5)]});
        api[endpoint].mockReturnValue(new Promise(() => {}));

        await fireEvent.click(screen.getByTestId(`sharing-self-${command}-btn`));
        const yes = await screen.findByTestId('confirm-modal-confirm');
        await fireEvent.click(yes);
        await fireEvent.click(yes);

        expect(api[endpoint]).toHaveBeenCalledTimes(1);
        expect(screen.getByTestId(`sharing-self-${command}-btn`)).toBeDisabled();
    });

    // R4-F4 — the leave confirm carries the "what to do instead" hint ONLY for
    // the last owner (whose leaving cascade-deletes the broker), rendered in
    // italics (ConfirmModal.descriptionItalic). ConfirmModal's description <p>
    // has no data-testid; it is located structurally as the sibling of
    // `confirm-modal-message`, and the asserted class (`italic`) IS the feature
    // — the same deliberate exception as the F15 badge palette.
    function leaveDescription(): HTMLElement | null {
        return screen.getByTestId('confirm-modal-message').parentElement?.querySelector('p.description') ?? null;
    }

    it('last-owner leave confirm shows the italic guidance hint', async () => {
        await setupI18n();
        // Alice is the ONLY owner → selfIsLastOwner.
        authStore.set({user: {id: 1, username: 'alice'}});
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});

        await fireEvent.click(screen.getByTestId('sharing-self-leave-btn'));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-message')).toBeInTheDocument());

        const desc = leaveDescription();
        expect(desc, 'last-owner leave must carry the guidance hint paragraph').not.toBeNull();
        expect(desc!.classList.contains('italic')).toBe(true);
        expect(desc!.textContent?.trim().length).toBeGreaterThan(0);
    });

    it('non-last-owner leave confirm shows no hint paragraph at all', async () => {
        await setupI18n();
        await mountAsAlice(); // alice + bob both OWNER → not the last one

        await fireEvent.click(screen.getByTestId('sharing-self-leave-btn'));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-message')).toBeInTheDocument());

        expect(leaveDescription()).toBeNull();
    });
});

// =========================================================================
describe('BrokerSharingPanel — Runes read and binding boundaries', () => {
    const expectOneRead = () => expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}]]);
    const boundDirty = () => screen.getByTestId('harness-has-changes');

    it('does not refetch the ACL for local roles, shares, candidates, auth, locale or readOnly', async () => {
        await setupI18n();
        api[LIST].mockResolvedValue({items: [access(1, 'alice', 'OWNER', 0.6), access(2, 'bob', 'VIEWER')]});
        api[SEARCH].mockResolvedValue({items: [{id: 9, username: 'zoe', avatar_url: null}]});
        const {component} = render(BrokerSharingPanelHarness, {brokerId: 7});
        await settled();
        const mountedPanel = panel();
        expectOneRead();

        const edit = await openEdit(2);
        await pickRole(edit, 'EDITOR');
        expectOneRead();
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(columnOf(2)).toBe('EDITOR'));
        expectOneRead();

        const owner = await openEdit(1);
        await typeShare(owner, '40');
        expectOneRead();
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(slices()).toEqual([{key: 1, name: 'alice', percentage: 40, avatarUrl: null}]));
        expectOneRead();

        const add = await openAdd();
        await pickRole(add, 'OWNER');
        await pickUser(9);
        await typeShare(add, '30');
        expect(screen.getByTestId('sharing-confirm-add')).toBeEnabled();
        expectOneRead();
        await fireEvent.click(screen.getByTestId('sharing-confirm-add'));
        await waitFor(() => expect(columnOf(9)).toBe('OWNER'));
        expect(slices()).toEqual([
            {key: 1, name: 'alice', percentage: 40, avatarUrl: null},
            {key: 9, name: 'zoe', percentage: 30, avatarUrl: null},
        ]);
        expectOneRead();

        authStore.set({user: {id: 2, username: 'bob'}});
        await waitFor(() => expect(screen.getByTestId('sharing-self-demote-btn')).toBeEnabled());
        expectOneRead();
        try {
            locale.set('it');
            await waitLocale('it');
            await tick();
            expect(columnOf(2)).toBe('EDITOR');
            expect(columnOf(9)).toBe('OWNER');
            expect(saveBtn()).toBeEnabled();
            expectOneRead();

            // svelte-core/src/props.svelte.js stores direct-render props in a
            // single $state.raw object: rerender replaces it even for a partial
            // update and invalidates the brokerId read too. Drive this change
            // through the compiled legacy host instead, leaving brokerId alone.
            component.setReadOnly(true);
            await tick();
            expect(panel()).toBe(mountedPanel);
            expect(panel()).toHaveAttribute('data-access-state', 'ready');
            expect(entry(2)).toBeDisabled();
            expect(screen.getByTestId('sharing-self-service')).toBeInTheDocument();
            expect(screen.queryByTestId('sharing-save-btn')).not.toBeInTheDocument();
            expect(boundDirty()).toHaveAttribute('data-value', 'true');
            expectOneRead();
            component.setReadOnly(false);
            await tick();
            expect(panel()).toBe(mountedPanel);
            expect(entry(2)).toBeEnabled();
            expect(saveBtn()).toBeEnabled();
            expect(boundDirty()).toHaveAttribute('data-value', 'true');
            expect(slices()).toEqual([
                {key: 1, name: 'alice', percentage: 40, avatarUrl: null},
                {key: 9, name: 'zoe', percentage: 30, avatarUrl: null},
            ]);
            expectOneRead();
        } finally {
            locale.set('en');
            await waitLocale('en');
            await tick();
        }
        expectOneRead();
        expect(api[PUT]).not.toHaveBeenCalled();
        expect(api[PATCH_ME]).not.toHaveBeenCalled();
        expect(api[DELETE_ME]).not.toHaveBeenCalled();
    });

    it('reads exactly once per broker change and again for the same broker on remount', async () => {
        await setupI18n();
        const first = await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1)]});
        expectOneRead();

        const next = deferred<{items: ReturnType<typeof access>[]}>();
        api[LIST].mockReturnValueOnce(next.promise);
        await first.rerender({brokerId: 8});
        expect(panel()).toHaveAttribute('data-access-state', 'loading');
        next.resolve({items: [access(8, 'owned-broker-eight', 'OWNER', 1)]});
        await settled();
        expect(entry(8)).toHaveTextContent('owned-broker-eight');
        expect(screen.queryByTestId('access-entry-1')).not.toBeInTheDocument();
        expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}], [{params: {broker_id: 8}}]]);

        first.unmount();
        expect(screen.queryByTestId('broker-sharing-panel')).not.toBeInTheDocument();
        api[LIST].mockResolvedValue({items: [access(8, 'owned-broker-eight', 'OWNER', 1)]});
        render(BrokerSharingPanel, {brokerId: 8});
        await settled();
        await tick();
        expect(entry(8)).toHaveTextContent('owned-broker-eight');
        expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}], [{params: {broker_id: 8}}], [{params: {broker_id: 8}}]]);
    });

    it('publishes bound dirty true for an edit and false after Reset without a read or write', async () => {
        await setupI18n();
        const onChanged = vi.fn();
        const onCancelProbe = vi.fn();
        api[LIST].mockResolvedValue({items: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        render(BrokerSharingPanelHarness, {brokerId: 7, onChanged, onCancelProbe});
        await settled();
        expect(boundDirty()).toHaveAttribute('data-value', 'false');

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR');
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(boundDirty()).toHaveAttribute('data-value', 'true'));
        expect(columnOf(2)).toBe('EDITOR');
        expect(saveBtn()).toBeEnabled();
        await fireEvent.click(screen.getByTestId('sharing-reset-btn'));

        await waitFor(() => expect(boundDirty()).toHaveAttribute('data-value', 'false'));
        expect(columnOf(2)).toBe('VIEWER');
        expect(saveBtn()).toBeDisabled();
        expect(screen.queryByTestId('sharing-reset-btn')).not.toBeInTheDocument();
        expectOneRead();
        expect(api[PUT]).not.toHaveBeenCalled();
        expect(onChanged).not.toHaveBeenCalled();
        expect(onCancelProbe).not.toHaveBeenCalled();
    });

    it('keeps bound dirty true during and after a refused save without invoking close', async () => {
        await setupI18n();
        const onChanged = vi.fn();
        const onCancelProbe = vi.fn();
        const save = deferred<unknown>();
        api[LIST].mockResolvedValue({items: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        api[PUT].mockReturnValue(save.promise);
        render(BrokerSharingPanelHarness, {brokerId: 7, onChanged, onCancelProbe});
        await settled();
        expect(boundDirty()).toHaveAttribute('data-value', 'false');

        const dialog = await openEdit(2);
        await pickRole(dialog, 'EDITOR');
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(boundDirty()).toHaveAttribute('data-value', 'true'));
        await fireEvent.click(saveBtn());
        expect(api[PUT]).toHaveBeenCalledTimes(1);
        expect(saveBtn()).toBeDisabled();
        expect(boundDirty()).toHaveAttribute('data-value', 'true');
        expect(onCancelProbe).not.toHaveBeenCalled();

        save.reject(httpError('RUNES-BOUND-SAVE-REFUSED'));
        await waitFor(() => expect(errorText()).toBe('RUNES-BOUND-SAVE-REFUSED'));
        expect(boundDirty()).toHaveAttribute('data-value', 'true');
        expect(columnOf(2)).toBe('EDITOR');
        expect(saveBtn()).toBeEnabled();
        expectOneRead();
        expect(onChanged).not.toHaveBeenCalled();
        expect(onCancelProbe).not.toHaveBeenCalled();
        expect(toasts.success).not.toHaveBeenCalled();
        expect(toasts.error).not.toHaveBeenCalled();
    });
});

// =========================================================================
describe('BrokerSharingPanel — Runes self-service boundaries', () => {
    it.each([false, true])('EDITOR self-demotion reloads after success before onChanged, without closing (readOnly=%s)', async (readOnly) => {
        await setupI18n();
        authStore.set({user: {id: 2, username: 'bob'}});
        const onChanged = vi.fn();
        const onCancel = vi.fn();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'EDITOR')], props: {readOnly, onChanged, onCancel}});
        const patch = deferred<unknown>();
        const reload = deferred<{items: ReturnType<typeof access>[]}>();
        api[PATCH_ME].mockReturnValue(patch.promise);
        api[LIST].mockReturnValueOnce(reload.promise);

        expect(screen.getByTestId('sharing-self-demote-btn')).toBeEnabled();
        await fireEvent.click(screen.getByTestId('sharing-self-demote-btn'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        expect(api[PATCH_ME].mock.calls).toEqual([[{role: 'VIEWER'}, {params: {broker_id: 7}}]]);
        expect(screen.getByTestId('sharing-self-demote-btn')).toBeDisabled();
        expect(api[LIST]).toHaveBeenCalledTimes(1);
        expect(onChanged).not.toHaveBeenCalled();
        expect(toasts.success).not.toHaveBeenCalled();

        patch.resolve({});
        await waitFor(() => expect(api[LIST]).toHaveBeenCalledTimes(2));
        expect(panel()).toHaveAttribute('data-access-state', 'loading');
        expect(onChanged).not.toHaveBeenCalled();
        expect(onCancel).not.toHaveBeenCalled();
        expect(gotoMock).not.toHaveBeenCalled();

        reload.resolve({items: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')]});
        await settled();
        await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(1));
        expect(columnOf(2)).toBe('VIEWER');
        expect(screen.getByTestId('sharing-self-leave-btn')).toBeEnabled();
        expect(screen.queryByTestId('sharing-self-demote-btn')).not.toBeInTheDocument();
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument());
        expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}], [{params: {broker_id: 7}}]]);
        expect(onCancel).not.toHaveBeenCalled();
        expect(gotoMock).not.toHaveBeenCalled();
        expect(api[PUT]).not.toHaveBeenCalled();
        expect(toasts.success).toHaveBeenCalledTimes(1);
        expect(toasts.error).not.toHaveBeenCalled();
        if (readOnly) {
            expect(entry(2)).toBeDisabled();
            expect(screen.queryByTestId('sharing-save-btn')).not.toBeInTheDocument();
        } else {
            expect(saveBtn()).toBeDisabled();
        }
    });

    it.each([false, true])('EDITOR self-demotion failure keeps the role and confirmation without reload or callbacks (readOnly=%s)', async (readOnly) => {
        await setupI18n();
        authStore.set({user: {id: 2, username: 'bob'}});
        const onChanged = vi.fn();
        const onCancel = vi.fn();
        await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'EDITOR')], props: {readOnly, onChanged, onCancel}});
        api[PATCH_ME].mockRejectedValue(httpError('RUNES-DEMOTE-REFUSED'));

        await fireEvent.click(screen.getByTestId('sharing-self-demote-btn'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(toasts.error).toHaveBeenCalledTimes(1));
        expect(api[PATCH_ME].mock.calls).toEqual([[{role: 'VIEWER'}, {params: {broker_id: 7}}]]);
        expect(panel()).toHaveAttribute('data-access-state', 'ready');
        expect(columnOf(2)).toBe('EDITOR');
        expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument();
        expect(screen.getByTestId('sharing-self-demote-btn')).toBeEnabled();
        expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}]]);
        expect(onChanged).not.toHaveBeenCalled();
        expect(onCancel).not.toHaveBeenCalled();
        expect(gotoMock).not.toHaveBeenCalled();
        expect(api[PUT]).not.toHaveBeenCalled();
        expect(toasts.success).not.toHaveBeenCalled();

        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).not.toBeInTheDocument());
        expect(screen.getByTestId('sharing-self-leave-btn')).toBeEnabled();
    });

    it('keeps VIEWER self-leave usable in readOnly mode and preserves navigation then change then close', async () => {
        await setupI18n();
        authStore.set({user: {id: 2, username: 'bob'}});
        const order: string[] = [];
        gotoMock.mockImplementation(async () => {
            order.push('goto');
        });
        const onChanged = vi.fn(() => order.push('changed'));
        const onCancel = vi.fn(() => order.push('cancel'));
        try {
            await mountPanel({accesses: [access(1, 'alice', 'OWNER', 1), access(2, 'bob', 'VIEWER')], props: {readOnly: true, onChanged, onCancel}});
            api[DELETE_ME].mockResolvedValue({success: true, broker_deleted: false});
            expect(entry(2)).toBeDisabled();
            expect(screen.getByTestId('sharing-self-leave-btn')).toBeEnabled();
            expect(screen.queryByTestId('sharing-add-user-btn')).not.toBeInTheDocument();
            expect(screen.queryByTestId('sharing-save-btn')).not.toBeInTheDocument();
            expect(screen.queryByTestId('sharing-self-demote-btn')).not.toBeInTheDocument();

            await fireEvent.click(screen.getByTestId('sharing-self-leave-btn'));
            await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
            await waitFor(() => expect(order).toEqual(['goto', 'changed', 'cancel']));
            expect(api[DELETE_ME].mock.calls).toEqual([[undefined, {params: {broker_id: 7}}]]);
            expect(gotoMock).toHaveBeenCalledWith('/brokers');
            expect(api[LIST].mock.calls).toEqual([[{params: {broker_id: 7}}]]);
            expect(toasts.success).toHaveBeenCalledTimes(1);
            expect(toasts.error).not.toHaveBeenCalled();
        } finally {
            gotoMock.mockReset();
        }
    });
});

// =========================================================================
// Percentages in the UI language
// =========================================================================

/**
 * Every percentage the panel prints, written the reader's way.
 *
 * Defect (after train 37): six template sites print `toFixed(1)` and a `%` — allocated and
 * available over the donut, each entry's share in the owners, editors and viewers columns, and
 * the add dialog's `(max …)` hint — so a French reader gets `65.7%` where French writes
 * `65,7 %`. The cure hands the same pre-rounded values (`Math.round(fraction * 10000) / 100`)
 * to the shared `formatPercent` with `{signed: false, digits: 1, locale: $currentLanguage}`:
 * same digit, same rounding, no sign; only the notation follows the UI language.
 *
 * Fixture. alice and dave own 45.67% and 20%, bob edits and carol views: allocated 65.67%,
 * available and the add dialog's max 34.33%. Every figure keeps a decimal in both notations and
 * none rounds on a tie. French expectations mirror the panel's own arithmetic on the fractions put
 * in rather than restating its result.
 *
 * Expectations. French strings come from `Intl.NumberFormat('fr', {style: 'percent', …})` in
 * this runtime and are never written down: Node puts U+00A0 before the `%`, a browser may put
 * U+202F. The English control is literal — today's exact text, which the cure must leave alone,
 * down to the absence of the `+` that `formatPercent` adds by default.
 *
 * Language. Switched as the app does, `currentLanguage.set` (which also drives svelte-i18n),
 * before the mount. The panel is a runes component, whose template tracks whatever it reads; the
 * in-place switch is the legacy BrokerCard's subject (BrokerCard.test.ts), not this one's.
 *
 * Selection. By `data-testid` and the panel's own markup: the figures over the donut are the
 * leaves of `ownership-chart-section` whose text is a number with `%`, read as a sorted multiset
 * because only their translated labels tell them apart; an entry's share is what follows the `·`
 * the template puts after the role label; the max hint is the share field's own row. Role
 * labels, column titles and every other translated string are never read.
 */
describe('BrokerSharingPanel — percentages in the UI language', () => {
    const ALICE = 0.4567;
    const DAVE = 0.2;
    const ACCESSES = [access(1, 'alice', 'OWNER', ALICE), access(4, 'dave', 'OWNER', DAVE), access(2, 'bob', 'EDITOR'), access(3, 'carol', 'VIEWER')];

    /** The panel's pre-rounding, which the cure keeps: a fraction to hundredths of a percent. */
    const hundredths = (fraction: number): number => Math.round(fraction * 10000) / 100;
    /** `totalAllocated`: the owners' shares, summed in the panel's order. */
    const TOTAL = ALICE + DAVE;
    /** `totalAllocatedPercent`, `availablePercent` and, with OWNER picked in the add dialog, `maxNewShare`. */
    const ALLOCATED = hundredths(TOTAL);
    const AVAILABLE = hundredths(1 - TOTAL);
    const MAX_NEW_SHARE = Math.max(0, hundredths(1 - TOTAL));

    /** Today's English text, exactly: `toFixed(1)` and a `%`. */
    const ENGLISH = {allocated: '65.7%', available: '34.3%', alice: '45.7%', dave: '20.0%', noShare: '0.0%', max: '34.3%'};

    const FRENCH_PERCENT = new Intl.NumberFormat('fr', {style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1});
    /** French notation, one digit, for a value already in percent — `formatPercent` divides by 100 for `Intl`. */
    const french = (percent: number): string => FRENCH_PERCENT.format(percent / 100);

    /** `text` with its no-break spaces spelled out, so a message tells U+00A0 and U+202F from a space. */
    function spelled(text: string): string {
        return text.replace(/[\u00a0\u202f]/g, (space) => `\\u${space.charCodeAt(0).toString(16).padStart(4, '0')}`);
    }

    /** Allocated and available as printed over the donut: a sorted multiset of the leaves that hold a number with `%`. */
    function overDonut(): string[] {
        return [...screen.getByTestId('ownership-chart-section').querySelectorAll('*')]
            .filter((element) => element.children.length === 0)
            .map((element) => (element.textContent ?? '').trim())
            .filter((text) => /\d/.test(text) && text.includes('%'))
            .sort();
    }

    /** An entry's share: the text after the `·` that follows its role label. */
    function shareOf(userId: number): string {
        const text = entry(userId).textContent ?? '';
        const separator = text.lastIndexOf('\u00b7');
        if (separator < 0) throw new Error(`access-entry-${userId} has no "·" before its share: ${JSON.stringify(text)}`);
        return text.slice(separator + 1).trim();
    }

    /** Open the add dialog and pick OWNER; ends on the share field's row — the field and its `% (max …)` hint. */
    async function maxHintRow(): Promise<string> {
        const form = await openAdd();
        await pickRole(form, 'OWNER');
        return shareInput(form).parentElement?.textContent ?? '';
    }

    /** Change the UI language as LanguageSelector does, then flush. The controls name the layer if the language did not move. */
    async function switchLanguage(lang: 'en' | 'fr'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
        flushSync();
        await tick();
        expect(get(currentLanguage), `control: the app language is ${lang}`).toBe(lang);
        expect(get(locale), `control: the svelte-i18n locale is ${lang}`).toBe(lang);
    }

    /** Boot i18n as every test of this file does, then put the UI in French before the mount. */
    async function frenchUi(): Promise<void> {
        await setupI18n();
        await switchLanguage('fr');
    }

    beforeAll(async () => {
        await setupI18n();
        // French joins English up front, so a switch never waits on a loader.
        await waitLocale('fr');
        // Control: this runtime has French ICU data and every figure keeps a decimal, so each
        // French expectation differs from today's text — or the French tests would prove nothing.
        for (const percent of [ALLOCATED, AVAILABLE, hundredths(ALICE), hundredths(DAVE), 0, MAX_NEW_SHARE]) {
            expect(french(percent), `${percent}: French notation has a decimal comma`).toContain(',');
        }
    });

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await switchLanguage('en');
    });

    it('English UI (control): allocated, available, every share and the max hint print exactly today’s text', async () => {
        await setupI18n();
        await mountPanel({accesses: ACCESSES});

        expect(overDonut(), 'allocated and available').toEqual([ENGLISH.allocated, ENGLISH.available].sort());
        expect(shareOf(1), 'alice, owners column').toBe(ENGLISH.alice);
        expect(shareOf(4), 'dave, owners column').toBe(ENGLISH.dave);
        expect(shareOf(2), 'bob, editors column').toBe(ENGLISH.noShare);
        expect(shareOf(3), 'carol, viewers column').toBe(ENGLISH.noShare);
        expect(await maxHintRow(), 'the add dialog’s max hint').toContain(`(max ${ENGLISH.max})`);
    });

    it('Spanish UI (P-15): the «max» hint is the catalogue’s own text, not an English literal', async () => {
        await setupI18n();
        await waitLocale('es');
        currentLanguage.set('es');
        await waitLocale('es');
        flushSync();
        await tick();
        await mountPanel({accesses: ACCESSES});

        const expected = get(translate)('brokers.sharing.maxShare', {values: {max: formatPercent(MAX_NEW_SHARE, {signed: false, digits: 1})}});
        expect(expected, 'control: the key exists in the catalogue').not.toBe('brokers.sharing.maxShare');
        expect(await maxHintRow(), 'the add dialog’s max hint').toContain(expected);
    });

    it('French UI: allocated and available over the donut are written in French notation', async () => {
        await frenchUi();
        await mountPanel({accesses: ACCESSES});

        const expected = [french(ALLOCATED), french(AVAILABLE)].sort();
        expect(overDonut(), `allocated and available in French notation, ${spelled(JSON.stringify(expected))}`).toEqual(expected);
    });

    /** One entry per column, each a template site of its own: the column, its role, the user, the share put in. */
    const COLUMNS: Array<[column: string, role: Role, userId: number, share: number]> = [
        ['owners', 'OWNER', 1, ALICE],
        ['editors', 'EDITOR', 2, 0],
        ['viewers', 'VIEWER', 3, 0],
    ];

    it.each(COLUMNS)('French UI: the %s column writes its entry’s share in French notation', async (column, role, userId, share) => {
        await frenchUi();
        await mountPanel({accesses: ACCESSES});
        expect(columnOf(userId), `control: user ${userId} sits in the ${column} column`).toBe(role);

        const expected = french(hundredths(share));
        expect(shareOf(userId), `${column} column, user ${userId}: French notation, ${spelled(expected)}`).toBe(expected);
    });

    it('French UI: the add dialog’s max hint is written in French notation', async () => {
        await frenchUi();
        await mountPanel({accesses: ACCESSES});

        const expected = `(max ${french(MAX_NEW_SHARE)})`;
        expect(await maxHintRow(), `the max hint in French notation, ${spelled(expected)}`).toContain(expected);
    });
});

// =========================================================================
// Contact row (lot PV-A1)
//
// Under every chip, OUTSIDE it (a link inside a button is invalid), the user's e-mail as a `mailto:` link with a copy
// button — in the three columns and also read-only, which is the whole point: a person who cannot change the list can
// still see whom to write to. The API already sends `email`; the panel used to drop it while loading.
//
// Addressed by `access-contact-{id}` (never `access-entry-`: the specs select that prefix for chips), its link
// `access-contact-{id}-mailto`, its button `access-contact-{id}-copy`. Words are read by key and proved to be words.
// A freshly added, not yet saved user is NOT covered here: that case waits for a design answer.
// =========================================================================

describe('BrokerSharingPanel — contact row (PV-A1)', () => {
    const MAIL = {1: 'alice.zq@example.test', 2: 'bob.zq+tag@sub.example.test', 3: 'carol.zq@example.test'} as const;

    /** Users with an address in each column, plus three who must have no row: null, absent, not a string. */
    function list() {
        return [access(1, 'alice', 'OWNER', 1, null, MAIL[1]), access(2, 'bob', 'EDITOR', 0, null, MAIL[2]), access(3, 'carol', 'VIEWER', 0, null, MAIL[3]), access(4, 'dave', 'VIEWER', 0, null, null), access(5, 'erin', 'EDITOR'), access(6, 'frank', 'VIEWER', 0, null, 42)];
    }

    const COLUMN = {OWNER: 'sharing-owners-column', EDITOR: 'sharing-editors-column', VIEWER: 'sharing-viewers-column'} as const;
    const WITH_MAIL: [number, Role][] = [
        [1, 'OWNER'],
        [2, 'EDITOR'],
        [3, 'VIEWER'],
    ];
    const WITHOUT_MAIL = [4, 5, 6];

    function contact(userId: number): HTMLElement {
        return screen.getByTestId(`access-contact-${userId}`);
    }

    /** A word read by key — and proved to be a real word, not the key echoed back for a missing one. */
    function resolved(key: string): string {
        const text = get(translate)(key);
        expect(text, `the catalogue must hold ${key}`).not.toBe(key);
        return text;
    }

    describe.each([false, true])('readOnly=%s', (readOnly) => {
        it("draws a contact row for every user with an address, in that user's column, with a mailto link and a copy button", async () => {
            await setupI18n();
            await mountPanel({accesses: list(), props: {readOnly}});

            for (const [id, role] of WITH_MAIL) {
                expect(columnOf(id), `premise: the chip of ${id}`).toBe(role);
                const row = within(screen.getByTestId(COLUMN[role])).getByTestId(`access-contact-${id}`);
                expect(screen.getAllByTestId(`access-contact-${id}`), 'one row per user').toHaveLength(1);
                const link = within(row).getByTestId(`access-contact-${id}-mailto`);
                expect(link.tagName).toBe('A');
                expect(link).toHaveAttribute('href', `mailto:${MAIL[id as 1 | 2 | 3]}`);
                expect(link).toHaveTextContent(MAIL[id as 1 | 2 | 3]);
                const copy = within(row).getByTestId(`access-contact-${id}-copy`);
                expect(copy.tagName).toBe('BUTTON');
                expect(copy).toHaveAccessibleName(resolved('common.copyEmail'));
            }
        });

        it("keeps the row outside the chip, after it, and leaves the chip's name and state as they were", async () => {
            await setupI18n();
            await mountPanel({accesses: list(), props: {readOnly}});
            const edit = resolved('common.edit');

            for (const [id] of WITH_MAIL) {
                const chip = entry(id);
                const row = contact(id);
                expect(chip.contains(row), 'a link inside a button is invalid').toBe(false);
                expect(row.contains(chip)).toBe(false);
                expect(row.closest('[data-testid^="access-entry-"]')).toBeNull();
                expect(chip.querySelector('a, button'), 'nothing interactive inside the chip').toBeNull();
                expect(chip.compareDocumentPosition(row) & Node.DOCUMENT_POSITION_FOLLOWING, 'under the chip').toBeTruthy();
                expect(chip.textContent).not.toContain(MAIL[id as 1 | 2 | 3]);
            }
            for (const user of list()) {
                const chip = entry(user.user_id);
                expect(chip.tagName).toBe('BUTTON');
                expect(chip).toHaveAccessibleName(`${edit}: ${user.username}`);
                if (readOnly) expect(chip).toBeDisabled();
                else expect(chip).toBeEnabled();
            }
        });

        it('draws no row at all for an address that is null, missing or not a string', async () => {
            await setupI18n();
            await mountPanel({accesses: list(), props: {readOnly}});

            for (const id of WITHOUT_MAIL) {
                expect(entry(id), `presence barrier: the chip of ${id} is drawn`).toBeInTheDocument();
                expect(screen.queryByTestId(`access-contact-${id}`)).toBeNull();
                expect(screen.queryByTestId(`access-contact-${id}-mailto`)).toBeNull();
                expect(screen.queryByTestId(`access-contact-${id}-copy`)).toBeNull();
            }
            // Only the three real addresses became links: nothing like `mailto:null`, `mailto:42` or `mailto:undefined`.
            const links = [...panel().querySelectorAll('a[href^="mailto:"]')].map((a) => a.getAttribute('href'));
            expect(links.sort()).toEqual(WITH_MAIL.map(([id]) => `mailto:${MAIL[id as 1 | 2 | 3]}`).sort());
        });

        it('lists only chips under access-entry-: the contact rows do not match that prefix', async () => {
            await setupI18n();
            await mountPanel({accesses: list(), props: {readOnly}});

            expect(idsIn('sharing-owners-column')).toEqual([1]);
            expect(idsIn('sharing-editors-column').sort()).toEqual([2, 5]);
            expect(idsIn('sharing-viewers-column').sort()).toEqual([3, 4, 6]);
            expect(panel().querySelectorAll('[data-testid^="access-entry-"]')).toHaveLength(list().length);
            expect([...panel().querySelectorAll('[data-testid^="access-contact-"]')].every((el) => !el.getAttribute('data-testid')!.startsWith('access-entry-'))).toBe(true);
        });

        it('a click on the link or on the copy button opens no edit dialog and copies the whole address', async () => {
            await setupI18n();
            await mountPanel({accesses: list(), props: {readOnly}});

            const link = screen.getByTestId('access-contact-2-mailto');
            link.addEventListener('click', (event) => event.preventDefault()); // jsdom cannot navigate to mailto:
            await fireEvent.click(link);
            expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();

            await fireEvent.click(screen.getByTestId('access-contact-2-copy'));
            await waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith(MAIL[2]));
            await waitFor(() => expect(toasts.success).toHaveBeenCalledExactlyOnceWith(resolved('common.emailCopied')));
            expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();
            if (!readOnly) expect(saveBtn()).toBeDisabled();
            expect(api[PUT]).not.toHaveBeenCalled();
        });
    });

    it('a click on the link or the copy button does not mark the panel as changed (the bound hasChanges stays false)', async () => {
        await setupI18n();
        api[LIST].mockResolvedValue({items: list()});
        api[SEARCH].mockResolvedValue({items: []});
        render(BrokerSharingPanelHarness, {brokerId: 7});
        await settled();
        const flag = () => screen.getByTestId('harness-has-changes').getAttribute('data-value');
        expect(flag()).toBe('false');

        const link = screen.getByTestId('access-contact-1-mailto');
        link.addEventListener('click', (event) => event.preventDefault());
        await fireEvent.click(link);
        await fireEvent.click(screen.getByTestId('access-contact-1-copy'));
        await waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith(MAIL[1]));
        await tick();
        expect(flag()).toBe('false');
        expect(saveBtn()).toBeDisabled();
        expect(screen.queryByTestId('sharing-reset-btn')).not.toBeInTheDocument();
        expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();
    });

    it('a refused copy toasts an error and still opens nothing', async () => {
        await setupI18n();
        clipboard.writeTextToClipboard.mockRejectedValue(new Error('denied'));
        await mountPanel({accesses: list()});

        await fireEvent.click(screen.getByTestId('access-contact-3-copy'));
        await waitFor(() => expect(toasts.error).toHaveBeenCalledExactlyOnceWith(resolved('common.error')));
        expect(toasts.success).not.toHaveBeenCalled();
        expect(screen.queryByTestId('sharing-edit-user-modal')).not.toBeInTheDocument();
        expect(saveBtn()).toBeDisabled();
    });

    it('an edit moves the row with its chip and keeps the address; Reset brings it back', async () => {
        await setupI18n();
        await mountPanel({accesses: list()});

        const dialog = await openEdit(2);
        await pickRole(dialog, 'VIEWER', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(columnOf(2)).toBe('VIEWER'));

        const row = within(screen.getByTestId('sharing-viewers-column')).getByTestId('access-contact-2');
        expect(within(row).getByTestId('access-contact-2-mailto')).toHaveAttribute('href', `mailto:${MAIL[2]}`);
        expect(within(screen.getByTestId('sharing-editors-column')).queryByTestId('access-contact-2')).toBeNull();

        await fireEvent.click(screen.getByTestId('sharing-reset-btn'));
        await waitFor(() => expect(columnOf(2)).toBe('EDITOR'));
        const back = within(screen.getByTestId('sharing-editors-column')).getByTestId('access-contact-2');
        expect(within(back).getByTestId('access-contact-2-mailto')).toHaveAttribute('href', `mailto:${MAIL[2]}`);
        expect(saveBtn()).toBeDisabled();
    });

    it('removing a user removes the chip and its row together', async () => {
        await setupI18n();
        await mountPanel({accesses: list()});

        await fireEvent.click(editRemoveButton(await openEdit(3)));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));

        await waitFor(() => expect(screen.queryByTestId('access-entry-3')).not.toBeInTheDocument());
        expect(screen.queryByTestId('access-contact-3')).toBeNull();
        expect(screen.queryByTestId('access-contact-3-mailto')).toBeNull();
        expect(contact(1), 'the others stay').toBeInTheDocument();
    });

    it('the bulk PUT after an edit still holds exactly user_id, role and share_percentage, e-mails or not', async () => {
        await setupI18n();
        await mountPanel({accesses: list()});

        const dialog = await openEdit(3);
        await pickRole(dialog, 'EDITOR', {triggerIndex: 1});
        await fireEvent.click(screen.getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(columnOf(3)).toBe('EDITOR'));
        expect(saveBtn()).toBeEnabled();
        await fireEvent.click(saveBtn());

        await waitFor(() => expect(api[PUT]).toHaveBeenCalledTimes(1));
        expect(lastPutBody()).toEqual([
            {user_id: 1, role: 'OWNER', share_percentage: 1},
            {user_id: 2, role: 'EDITOR', share_percentage: 0},
            {user_id: 3, role: 'EDITOR', share_percentage: 0},
            {user_id: 4, role: 'VIEWER', share_percentage: 0},
            {user_id: 5, role: 'EDITOR', share_percentage: 0},
            {user_id: 6, role: 'VIEWER', share_percentage: 0},
        ]);
        for (const row of lastPutBody()!) expect(Object.keys(row).sort()).toEqual(['role', 'share_percentage', 'user_id']);
    });
});
