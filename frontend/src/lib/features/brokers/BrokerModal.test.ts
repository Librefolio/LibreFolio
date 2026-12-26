// @vitest-environment jsdom
/**
 * R1 duplicate-name handling through the real BrokerForm, BrokerModal and trySave.
 * Only API/reference stores/toasts/notify are bounded fixtures. The synthetic
 * catalogue exercises real interpolation without asserting translated prose.
 * HTTP errors and HTTP-success/per-item failures deliberately remain different
 * contracts.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {_, addMessages, dictionary} from 'svelte-i18n';
import {get} from 'svelte/store';
import {getClientSessionUserId, transitionClientSession} from '$lib/stores/app/clientSession';
import BrokerModal from './BrokerModal.svelte';
import {trySave} from '$lib/utils/trySave';
import {schemas} from '$lib/api/generated';

const mocks = vi.hoisted(() => ({
    create: vi.fn(),
    update: vi.fn(),
    read: vi.fn(),
    plugins: vi.fn(),
    merge: vi.fn(),
    loadIcon: vi.fn(),
    notify: vi.fn(),
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));

vi.mock('$lib/api', () => ({
    zodiosApi: {
        create_brokers_api_v1_brokers_post: mocks.create,
        update_broker_api_v1_brokers__broker_id__patch: mocks.update,
        get_broker_api_v1_brokers__broker_id__get: mocks.read,
        list_plugins_api_v1_brokers_import_plugins_get: mocks.plugins,
    },
    axiosInstance: {},
}));
vi.mock('$lib/stores/reference/brokerStore', () => ({
    mergeBrokers: mocks.merge,
    ensureBrokerIconFieldsLoaded: mocks.loadIcon,
}));
vi.mock('$lib/stores/app/notify.svelte', () => ({
    notify: mocks.notify,
}));
vi.mock('$lib/stores/app/settings', async () => {
    const {readable} = await import('svelte/store');
    return {userSettings: {...readable({base_currency: 'EUR'}), load: vi.fn()}};
});
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: mocks.toasts}));
vi.mock('$lib/utils/trySave', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/utils/trySave')>();
    return {...actual, trySave: vi.fn(actual.trySave)};
});

const NAME = `R1 O'Neil <b>desk</b> & "sons"`;
const OWNER = `D'Angelo <i>owner</i>`;
const ESCAPED_NAME = 'R1 O&#39;Neil &lt;b&gt;desk&lt;/b&gt; &amp; &quot;sons&quot;';
const RECOVERY = 'To resolve this, rename the existing broker or choose a different name for the broker you are adding.';
const BASE_INITIAL_DATA = {
    description: '  Synthetic R1 draft  ',
    allow_cash_overdraft: true,
    opened_at: '2020-01-02',
};
const REOPENED_INITIAL_DATA = {
    name: 'Fresh reopened draft',
    description: 'Reopened synthetic draft',
    allow_cash_overdraft: false,
    allow_asset_shorting: true,
    is_active: true,
    opened_at: '2021-03-04',
};
const submitted = {
    name: NAME,
    description: 'Synthetic R1 draft',
    portal_url: undefined,
    icon_url: undefined,
    default_import_plugin: undefined,
    allow_cash_overdraft: true,
    allow_asset_shorting: false,
    is_active: true,
    opened_at: '2020-01-02',
    initial_balances: undefined,
};
let originalDictionary = get(dictionary);
let previousSession = getClientSessionUserId();

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

function mountModal(overrides: Record<string, unknown> = {}) {
    const callbacks = {oncreated: vi.fn(), onupdated: vi.fn(), onclose: vi.fn()};
    const view = render(BrokerModal, {
        isOpen: true,
        mode: 'create',
        initialData: BASE_INITIAL_DATA,
        ...callbacks,
        ...overrides,
    });
    return {callbacks, view};
}

beforeEach(async () => {
    await setupI18n();
    originalDictionary = structuredClone(get(dictionary));
    addMessages('en', {
        brokers: {
            created: 'created-marker[{name}]',
            duplicateNameOwn: 'duplicate-own[{name}]',
            duplicateNameOwned: 'duplicate-owned[{name}][{owner}]',
            duplicateNameExists: 'duplicate-exists[{name}]',
            duplicateNameRecovery: 'recovery-marker',
        },
    });
    vi.clearAllMocks();
    mocks.create.mockReset();
    mocks.update.mockReset();
    mocks.plugins.mockResolvedValue([]);
    // An edit opening reads the broker for its operating profile (P2 of project 67): by default it has none.
    mocks.read.mockReset();
    mocks.read.mockImplementation(async ({params}: {params: {broker_id: number}}) => ({id: params.broker_id, name: 'read', operating_profile: null}));
    mocks.loadIcon.mockResolvedValue(undefined);
    mocks.notify.mockReset();
    previousSession = getClientSessionUserId();
    transitionClientSession('r1-broker-modal-owner');
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.stubGlobal(
        'fetch',
        vi.fn(() => {
            throw new Error('BrokerModal component tests must not reach the network');
        }),
    );
});

afterEach(async () => {
    try {
        await cleanup();
        expect(fetch).not.toHaveBeenCalled();
        expect(mocks.update).not.toHaveBeenCalled();
    } finally {
        dictionary.set(originalDictionary);
        transitionClientSession(previousSession);
        vi.restoreAllMocks();
        vi.unstubAllGlobals();
    }
});

async function mountAndSubmit() {
    const {callbacks} = mountModal();
    expect(screen.getByTestId('broker-modal')).toBeVisible();
    const name = screen.getByTestId('broker-name-input');
    await fireEvent.input(name, {target: {value: `  ${NAME}  `}});
    expect(name).toHaveValue(`  ${NAME}  `);
    expect(screen.getByTestId('broker-form-submit')).toBeEnabled();
    await fireEvent.click(screen.getByTestId('broker-form-submit'));
    await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeVisible());
    await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeEnabled());
    expect(mocks.create).toHaveBeenCalledTimes(1);
    expect(mocks.create).toHaveBeenCalledWith([submitted]);
    expect(trySave).toHaveBeenCalledTimes(1);
    return callbacks;
}

function expectRetained(callbacks: Awaited<ReturnType<typeof mountAndSubmit>>) {
    expect(screen.getByTestId('broker-modal')).toBeVisible();
    expect(screen.getByTestId('broker-name-input')).toHaveValue(`  ${NAME}  `);
    expect(callbacks.onclose).not.toHaveBeenCalled();
    expect(callbacks.oncreated).not.toHaveBeenCalled();
    expect(callbacks.onupdated).not.toHaveBeenCalled();
    expect(mocks.merge).not.toHaveBeenCalled();
    expect(mocks.notify).not.toHaveBeenCalled();
    expect(mocks.toasts.success).not.toHaveBeenCalled();
}

describe('BrokerModal — tour preview', () => {
    it('exposes the currency anchor while removing every save path and refusing a forced form submit', async () => {
        const {callbacks} = mountModal({
            tourPreview: true,
            initialData: {...BASE_INITIAL_DATA, name: 'Owned tour preview broker'},
        });

        const anchor = await screen.findByTestId('broker-tour-currency');
        expect(anchor).toBeVisible();
        expect(screen.queryByTestId('broker-form-submit')).toBeNull();

        const form = anchor.closest('form');
        if (!form) throw new Error('Broker tour currency anchor is not inside the preview form');
        await fireEvent.submit(form);

        expect(mocks.create).not.toHaveBeenCalled();
        expect(mocks.update).not.toHaveBeenCalled();
        expect(callbacks.oncreated).not.toHaveBeenCalled();
        expect(callbacks.onupdated).not.toHaveBeenCalled();
        expect(callbacks.onclose).not.toHaveBeenCalled();
        expect(screen.getByTestId('broker-modal')).toBeVisible();
    });
});

describe('BrokerModal — known duplicate responses', () => {
    it.each([
        {kind: 'self', message: `You already have a broker named '${NAME}'`, key: 'duplicate-own'},
        {kind: 'other owner', message: `Broker '${NAME}' already exists (owned by '${OWNER}')`, key: 'duplicate-owned'},
        {kind: 'unknown owner', message: `Broker with name '${NAME}' already exists`, key: 'duplicate-exists'},
    ])('localizes the entire $kind per-item failure without changing its successful HTTP status', async ({message, key}) => {
        const backendMessage = `${message}. ${RECOVERY}`;
        const response = schemas.BRBulkCreateResponse.parse({
            results: [{broker_id: null, name: NAME, success: false, error: backendMessage}],
            success_count: 0,
            errors: [],
        });
        mocks.create.mockResolvedValueOnce(response);
        const callbacks = await mountAndSubmit();
        const banner = screen.getByTestId('info-banner-error');
        const expected = `${key}[${NAME}]${key === 'duplicate-owned' ? `[${OWNER}]` : ''} recovery-marker`;
        expect(banner.textContent?.trim()).toBe(expected);
        // The synthetic <b>/<i> values stay text, not executable/rendered markup.
        expect(banner.querySelector('b, i')).toBeNull();
        expect(mocks.toasts.error).not.toHaveBeenCalled();
        expectRetained(callbacks);
        // This collection contains exactly the one real trySave call asserted above.
        expect(await vi.mocked(trySave).mock.results[0].value).toEqual({status: 'success', data: response});
    });

    it('rejects array-shaped errors at the real response schema boundary', () => {
        expect(
            schemas.BRBulkCreateResponse.safeParse({
                results: [{broker_id: null, name: NAME, success: false, error: [`You already have a broker named '${NAME}'. ${RECOVERY}`]}],
                success_count: 0,
                errors: [],
            }).success,
        ).toBe(false);
        expect(mocks.create).not.toHaveBeenCalled();
    });

    it('localizes a 409 race once, escapes the success toast, and emits broker.created before callbacks on retry', async () => {
        const failure = {response: {status: 409, data: {detail: 'A broker with that name already exists'}}};
        mocks.create.mockRejectedValueOnce(failure);
        const callbacks = await mountAndSubmit();
        expect(screen.getByTestId('info-banner-error').textContent?.trim()).toBe(`duplicate-exists[${NAME}] recovery-marker`);
        expect(screen.getByTestId('info-banner-error').querySelector('b')).toBeNull();
        expect(mocks.toasts.error).toHaveBeenCalledExactlyOnceWith(`duplicate-exists[${ESCAPED_NAME}] recovery-marker`);
        expectRetained(callbacks);
        expect(await vi.mocked(trySave).mock.results[0].value).toEqual({
            status: 'error',
            message: 'A broker with that name already exists',
            error: failure,
            status_code: 409,
        });

        mocks.create.mockResolvedValueOnce(
            schemas.BRBulkCreateResponse.parse({
                results: [{broker_id: 8201, name: NAME, success: true, error: null}],
                success_count: 1,
                errors: [],
            }),
        );
        await fireEvent.click(screen.getByTestId('broker-form-submit'));
        await waitFor(() => expect(callbacks.oncreated).toHaveBeenCalledExactlyOnceWith({id: 8201}));
        expect(mocks.create).toHaveBeenCalledTimes(2);
        expect(trySave).toHaveBeenCalledTimes(2);
        expect(mocks.create).toHaveBeenNthCalledWith(2, [submitted]);
        // PV-I4: the icons are the ones the answer carries (here none), never what was typed.
        expect(mocks.merge).toHaveBeenCalledExactlyOnceWith([{id: 8201, ...submitted, icon_url: null, portal_icon_url: null}]);
        expect(mocks.notify).toHaveBeenCalledExactlyOnceWith({
            name: 'broker.created',
            detail: {brokerId: 8201},
            toast: {variant: 'success', message: `created-marker[${ESCAPED_NAME}]`},
        });
        expect(mocks.toasts.success).not.toHaveBeenCalled();
        expect(mocks.notify.mock.invocationCallOrder[0]).toBeLessThan(callbacks.oncreated.mock.invocationCallOrder[0]);
        expect(callbacks.oncreated.mock.invocationCallOrder[0]).toBeLessThan(callbacks.onclose.mock.invocationCallOrder[0]);
        expect(callbacks.onclose).toHaveBeenCalledTimes(1);
        expect(mocks.toasts.error).toHaveBeenCalledTimes(1);
    });
});

describe('BrokerModal — unknown failures are not duplicate-name matches', () => {
    it.each([
        {status: 500, message: 'Synthetic upstream save failure'},
        {status: 409, message: `Broker 'Different synthetic name' already exists (owned by '${OWNER}')`},
    ])('preserves the current trySave path for HTTP $status', async ({status, message}) => {
        const failure = {response: {status, data: {detail: message}}};
        mocks.create.mockRejectedValueOnce(failure);
        const callbacks = await mountAndSubmit();
        expect(screen.getByTestId('info-banner-error').textContent?.trim()).toBe(message);
        expect(mocks.toasts.error).toHaveBeenCalledExactlyOnceWith(message);
        expectRetained(callbacks);
        expect(await vi.mocked(trySave).mock.results[0].value).toEqual({status: 'error', message, error: failure, status_code: status});
    });

    it('preserves an unknown per-item message without turning it into an HTTP error toast', async () => {
        const response = schemas.BRBulkCreateResponse.parse({
            results: [{broker_id: null, name: NAME, success: false, error: 'Synthetic per-item rejection'}],
            success_count: 0,
            errors: [],
        });
        mocks.create.mockResolvedValueOnce(response);
        const callbacks = await mountAndSubmit();
        expect(screen.getByTestId('info-banner-error').textContent?.trim()).toBe('Synthetic per-item rejection');
        expect(mocks.toasts.error).not.toHaveBeenCalled();
        expectRetained(callbacks);
        expect(await vi.mocked(trySave).mock.results[0].value).toEqual({status: 'success', data: response});
    });
});

describe('BrokerModal — opening-context resets and stale responses', () => {
    it('clears the old error when reopened with a fresh draft', async () => {
        mocks.create.mockRejectedValueOnce({response: {status: 409, data: {detail: 'A broker with that name already exists'}}});
        const {callbacks, view} = mountModal();

        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: `  ${NAME}  `}});
        await fireEvent.click(screen.getByTestId('broker-form-submit'));
        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeVisible());
        expect(mocks.notify).not.toHaveBeenCalled();

        await view.rerender({
            isOpen: false,
            mode: 'create',
            initialData: BASE_INITIAL_DATA,
            onclose: callbacks.onclose,
            oncreated: callbacks.oncreated,
            onupdated: callbacks.onupdated,
        });
        await waitFor(() => expect(screen.queryByTestId('broker-modal')).toBeNull());

        await view.rerender({
            isOpen: true,
            mode: 'create',
            initialData: REOPENED_INITIAL_DATA,
            onclose: callbacks.onclose,
            oncreated: callbacks.oncreated,
            onupdated: callbacks.onupdated,
        });
        await waitFor(() => expect(screen.getByTestId('broker-modal')).toBeVisible());
        expect(screen.queryByTestId('info-banner-error')).toBeNull();
        expect(screen.getByTestId('broker-name-input')).toHaveValue(REOPENED_INITIAL_DATA.name);
        expect(callbacks.onclose).not.toHaveBeenCalled();
    });

    it('keeps the draft intact across unrelated rerenders while the modal stays open', async () => {
        const {callbacks, view} = mountModal();
        const name = screen.getByTestId('broker-name-input');
        await fireEvent.input(name, {target: {value: 'Draft still here'}});
        expect(name).toHaveValue('Draft still here');

        await view.rerender({
            isOpen: true,
            mode: 'create',
            brokerId: null,
            initialData: BASE_INITIAL_DATA,
            zIndex: 61,
            onclose: callbacks.onclose,
            oncreated: callbacks.oncreated,
            onupdated: callbacks.onupdated,
        });
        expect(screen.getByTestId('broker-modal')).toBeVisible();
        expect(screen.getByTestId('broker-name-input')).toHaveValue('Draft still here');
        expect(screen.queryByTestId('info-banner-error')).toBeNull();
    });

    it('ignores a late success from the previous opening after a close and reopen', async () => {
        const stale = deferred<unknown>();
        const staleResult = schemas.BRBulkCreateResponse.parse({
            results: [{broker_id: 8201, name: NAME, success: true, error: null}],
            success_count: 1,
            errors: [],
        });
        mocks.create.mockReturnValueOnce(stale.promise as never);
        const {callbacks, view} = mountModal();

        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: `  ${NAME}  `}});
        await fireEvent.click(screen.getByTestId('broker-form-submit'));
        await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeDisabled());

        await view.rerender({
            isOpen: false,
            mode: 'create',
            initialData: BASE_INITIAL_DATA,
            onclose: callbacks.onclose,
            oncreated: callbacks.oncreated,
            onupdated: callbacks.onupdated,
        });
        await waitFor(() => expect(screen.queryByTestId('broker-modal')).toBeNull());
        await view.rerender({
            isOpen: true,
            mode: 'create',
            initialData: REOPENED_INITIAL_DATA,
            onclose: callbacks.onclose,
            oncreated: callbacks.oncreated,
            onupdated: callbacks.onupdated,
        });
        await waitFor(() => expect(screen.getByTestId('broker-modal')).toBeVisible());
        expect(screen.getByTestId('broker-name-input')).toHaveValue(REOPENED_INITIAL_DATA.name);
        stale.resolve(staleResult);
        await stale.promise;
        await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeEnabled());

        expect(screen.getByTestId('broker-modal')).toBeVisible();
        expect(screen.queryByTestId('info-banner-error')).toBeNull();
        expect(screen.getByTestId('broker-name-input')).toHaveValue(REOPENED_INITIAL_DATA.name);
        expect(mocks.notify).not.toHaveBeenCalled();
        expect(mocks.toasts.success).not.toHaveBeenCalled();
        expect(callbacks.oncreated).not.toHaveBeenCalled();
        expect(callbacks.onclose).not.toHaveBeenCalled();
        expect(mocks.merge).not.toHaveBeenCalled();
    });
});

describe('BrokerModal — edit refusals answered with HTTP 200', () => {
    /*
     * PATCH /api/v1/brokers/{id} always answers HTTP 200 with a BRBulkUpdateResponse.
     * A refused item (duplicate name, balance validation, not found, access denied)
     * comes back as results[0].success === false with its reason in `error`, after a
     * server-side rollback. That is the per-item contract of the header, not an HTTP
     * error: trySave reports success, so the modal itself must read the item, as the
     * create branch already does.
     */
    const BROKER_ID = 8301;
    const EDIT_INITIAL_DATA = {
        name: 'R1 edit original desk',
        description: 'Synthetic R1 edit draft',
        portal_url: '',
        icon_url: '',
        default_import_plugin: '',
        allow_cash_overdraft: true,
        allow_asset_shorting: false,
        is_active: true,
        opened_at: '2019-05-06',
    };
    // Edit mode sends every field; '' means "clear", so the untouched draft sends this.
    const UNCHANGED_PATCH = {
        name: EDIT_INITIAL_DATA.name,
        description: EDIT_INITIAL_DATA.description,
        portal_url: '',
        icon_url: '',
        default_import_plugin: '',
        allow_cash_overdraft: true,
        allow_asset_shorting: false,
        is_active: true,
        opened_at: EDIT_INITIAL_DATA.opened_at,
    };
    const VALIDATION_REFUSAL = 'Synthetic balance refusal: EUR would fall to -125.40 on 2024-03-05';
    const OVERDRAFT_LABEL = 'overdraft-marker';
    type Callbacks = ReturnType<typeof mountModal>['callbacks'];

    beforeEach(() => {
        // The overdraft checkbox publishes no testid: reach it by role, through a
        // synthetic label from the catalogue mechanism this file already uses.
        addMessages('en', {brokers: {allowOverdraft: OVERDRAFT_LABEL}});
    });

    afterEach(() => {
        // PATCH is this block's subject and each test asserts its single call in-body.
        // Release the file-level guard, which proves the create-path blocks never PATCH.
        mocks.update.mockReset();
    });

    function mountEdit() {
        return mountModal({mode: 'edit', brokerId: BROKER_ID, initialData: EDIT_INITIAL_DATA});
    }

    function updateResponse(result: {success: boolean; validation_triggered?: boolean; error?: string | null; icon_url?: string | null; portal_icon_url?: string | null}) {
        return schemas.BRBulkUpdateResponse.parse({
            results: [{id: BROKER_ID, ...result}],
            success_count: result.success ? 1 : 0,
            errors: [],
        });
    }

    async function untickOverdraft() {
        const overdraft = screen.getByRole('checkbox', {name: OVERDRAFT_LABEL});
        expect(overdraft).toBeChecked();
        await fireEvent.click(overdraft);
        expect(overdraft).not.toBeChecked();
        return overdraft;
    }

    /** Submit, prove the exact PATCH left, deliver `response`, return once handleSubmit has finished. */
    async function submitEdit(patch: typeof UNCHANGED_PATCH, response: unknown) {
        const pending = deferred<unknown>();
        mocks.update.mockReturnValueOnce(pending.promise as never);
        expect(screen.getByTestId('broker-form-submit')).toBeEnabled();
        await fireEvent.click(screen.getByTestId('broker-form-submit'));
        await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeDisabled());
        expect(mocks.update).toHaveBeenCalledExactlyOnceWith(patch, {params: {broker_id: BROKER_ID}});
        pending.resolve(response);
        // `loading` is cleared only in handleSubmit's `finally`, after its branch has run.
        await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeEnabled());
        expect(mocks.update).toHaveBeenCalledTimes(1);
        expect(trySave).toHaveBeenCalledTimes(1);
        // HTTP said yes: whatever went wrong lives in the item, not in trySave.
        expect(await vi.mocked(trySave).mock.results[0].value).toEqual({status: 'success', data: response});
    }

    function expectRefusalRetained(callbacks: Callbacks) {
        // Soft, so that a regression reports every escaped side effect at once.
        expect.soft(mocks.merge, 'a refused update must not reach the broker cache').not.toHaveBeenCalled();
        expect.soft(callbacks.onupdated, 'a refused update must not be announced as saved').not.toHaveBeenCalled();
        expect.soft(callbacks.onclose, 'a refused update must not close the modal').not.toHaveBeenCalled();
        expect(screen.getByTestId('broker-modal')).toBeVisible();
        expect(callbacks.oncreated).not.toHaveBeenCalled();
        expect(mocks.notify).not.toHaveBeenCalled();
        expect(mocks.toasts.success).not.toHaveBeenCalled();
        // A per-item failure is told in the form, never as an HTTP error toast.
        expect(mocks.toasts.error).not.toHaveBeenCalled();
    }

    async function expectDraftStillUnsaved(callbacks: Callbacks) {
        // Nothing was saved, so leaving must still ask before discarding the draft.
        await fireEvent.click(screen.getByTestId('broker-modal-close'));
        await waitFor(() => expect(screen.getByTestId('broker-modal-discard-confirm')).toBeVisible());
        expect(callbacks.onclose).not.toHaveBeenCalled();
    }

    it('merges the icons the answer carries, never the addresses typed', async () => {
        const typed = 'https://typed.example.org/logo.png';
        const served = {icon_url: '/api/v1/icons/aHR0cHM6Ly90eXBlZC5leGFtcGxlLm9yZy9sb2dvLnBuZw.e2e', portal_icon_url: '/api/v1/icons/aHR0cHM6Ly9wb3J0YWwuZXhhbXBsZS9mYXZpY29uLmljbw.e2e'};
        mountModal({mode: 'edit', brokerId: BROKER_ID, initialData: {...EDIT_INITIAL_DATA, icon_url: typed}});
        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: NAME}});
        await submitEdit({...UNCHANGED_PATCH, name: NAME, icon_url: typed}, updateResponse({success: true, ...served}));

        expect(mocks.merge).toHaveBeenCalledExactlyOnceWith([expect.objectContaining({id: BROKER_ID, ...served})]);
        expect(JSON.stringify(mocks.merge.mock.calls)).not.toContain(typed);
    });

    it('keeps a rename refused as a duplicate open, out of the cache, and explains it in the form', async () => {
        const {callbacks} = mountEdit();
        const name = screen.getByTestId('broker-name-input');
        expect(name).toHaveValue(EDIT_INITIAL_DATA.name);
        await fireEvent.input(name, {target: {value: `  ${NAME}  `}});
        await submitEdit({...UNCHANGED_PATCH, name: NAME}, updateResponse({success: false, error: `Broker with name '${NAME}' already exists`}));

        expectRefusalRetained(callbacks);
        expect(screen.getByTestId('broker-name-input')).toHaveValue(`  ${NAME}  `);
        const banner = screen.queryByTestId('info-banner-error');
        expect(banner?.textContent?.trim(), 'the refusal must be explained in the form').toBe(`duplicate-exists[${NAME}] recovery-marker`);
        // The synthetic <b> stays text, not rendered markup.
        expect(banner?.querySelector('b, i')).toBeNull();
        await expectDraftStillUnsaved(callbacks);
    });

    it('keeps a flag change refused by balance validation open, out of the cache, and shows the reason as given', async () => {
        const {callbacks} = mountEdit();
        const overdraft = await untickOverdraft();
        await submitEdit({...UNCHANGED_PATCH, allow_cash_overdraft: false}, updateResponse({success: false, validation_triggered: true, error: VALIDATION_REFUSAL}));

        expectRefusalRetained(callbacks);
        expect(overdraft).not.toBeChecked();
        expect(screen.getByTestId('broker-name-input')).toHaveValue(EDIT_INITIAL_DATA.name);
        // Not a duplicate-name message, so there is nothing to localize: shown as given.
        expect(screen.queryByTestId('info-banner-error')?.textContent?.trim(), 'the refusal must be explained in the form').toBe(VALIDATION_REFUSAL);
        await expectDraftStillUnsaved(callbacks);
    });

    it('keeps an edit whose request fails open, out of the cache, with the draft as typed', async () => {
        const {callbacks} = mountEdit();
        mocks.update.mockRejectedValueOnce(new Error('patch-down-marker'));
        const name = screen.getByTestId('broker-name-input');
        await fireEvent.input(name, {target: {value: NAME}});

        await fireEvent.click(screen.getByTestId('broker-form-submit'));

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toHaveTextContent('patch-down-marker'));
        await waitFor(() => expect(screen.getByTestId('broker-form-submit')).toBeEnabled());
        expect(screen.getByTestId('broker-modal')).toBeVisible();
        expect(name).toHaveValue(NAME);
        expect(mocks.merge).not.toHaveBeenCalled();
        expect(callbacks.onupdated).not.toHaveBeenCalled();
        expect(callbacks.onclose).not.toHaveBeenCalled();
    });

    it('control: an accepted update, balance validation included, is merged, announced and closed', async () => {
        const {callbacks} = mountEdit();
        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: `  ${NAME}  `}});
        await untickOverdraft();
        const patch = {...UNCHANGED_PATCH, name: NAME, allow_cash_overdraft: false};
        await submitEdit(patch, updateResponse({success: true, validation_triggered: true, error: null}));

        expect(mocks.merge).toHaveBeenCalledExactlyOnceWith([{id: BROKER_ID, ...patch, icon_url: null, portal_icon_url: null}]);
        expect(callbacks.onupdated).toHaveBeenCalledExactlyOnceWith({id: BROKER_ID});
        expect(callbacks.onclose).toHaveBeenCalledTimes(1);
        expect(mocks.merge.mock.invocationCallOrder[0]).toBeLessThan(callbacks.onupdated.mock.invocationCallOrder[0]);
        expect(callbacks.onupdated.mock.invocationCallOrder[0]).toBeLessThan(callbacks.onclose.mock.invocationCallOrder[0]);
        expect(screen.queryByTestId('info-banner-error')).toBeNull();
        expect(mocks.toasts.error).not.toHaveBeenCalled();
        expect(callbacks.oncreated).not.toHaveBeenCalled();
    });
});

describe('BrokerModal — the operating profile (P2 of project 67)', () => {
    /*
     * In edit mode the modal reads the broker (`GET /brokers/{id}`) and hands its operating profile to the shared panel,
     * in a prop of its own (D8 b): `initialData` and the nine fields stay as they are. The PATCH carries
     * `operating_profile` only when the panel is ready and changed: an edit of another field never sends it, so a profile
     * cannot be overwritten by an opening that did not read it. Create mode shows no panel (D7).
     */
    const BROKER_ID = 8401;
    const OTHER_ID = 8402;
    const EDIT_DATA = {name: 'P2 profile desk', description: '', portal_url: '', icon_url: '', default_import_plugin: '', allow_cash_overdraft: false, allow_asset_shorting: false, is_active: true, opened_at: '2019-05-06'};
    /**
     * The broker exactly as `GET /brokers/{id}` serves it, dumped from the backend's `BRReadItem` (P1): every fee field
     * written out, `conversion_mode` always present (its default, `automatic` since TL-6 of project 67), `tax_regime` absent
     * (an absent regime is served absent).
     */
    const SERVED_BROKER = {
        id: 1,
        name: 'x',
        description: null,
        portal_url: null,
        icon_url: null,
        default_import_plugin: null,
        allow_cash_overdraft: false,
        allow_asset_shorting: false,
        is_active: true,
        opened_at: null,
        created_at: '2026-01-01T00:00:00Z',
        updated_at: '2026-01-01T00:00:00Z',
        user_role: null,
        user_share_percentage: null,
        operating_profile: {
            profile_version: 1,
            order_modes: [
                {
                    currency: 'EUR',
                    capability: {kind: 'whole_quantity', capability_id: 'mode:EUR', quantity_unit: 'asset_unit', quantity_step: '1'},
                    fees: [{fee_schedule_id: 'fee:EUR:buy', capability_id: 'mode:EUR', side: 'buy', fixed_fee: null, rate: '0.0019', variable_floor: null, variable_cap: {kind: 'none'}}],
                },
            ],
            conversion_mode: 'automatic',
        },
    } as const;
    const STORED = SERVED_BROKER.operating_profile;
    const ok = () => schemas.BRBulkUpdateResponse.parse({results: [{id: BROKER_ID, success: true}], success_count: 1, errors: []});

    afterEach(() => {
        mocks.update.mockReset();
    });

    async function openEdit(profile: unknown = STORED, brokerId = BROKER_ID) {
        mocks.read.mockImplementation(async () => ({id: brokerId, name: EDIT_DATA.name, operating_profile: profile}));
        const mounted = mountModal({mode: 'edit', brokerId, initialData: EDIT_DATA});
        await waitFor(() => expect(screen.getByTestId('broker-operating-profile')).toHaveAttribute('data-state', 'ready'));
        return mounted;
    }

    async function submitAndBody(): Promise<Record<string, unknown>> {
        mocks.update.mockResolvedValueOnce(ok());
        await fireEvent.click(screen.getByTestId('broker-form-submit'));
        await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1));
        return mocks.update.mock.calls[0][0] as Record<string, unknown>;
    }

    it('the served broker parses through the generated broker schemas, alone and in a list', () => {
        expect(() => schemas.BRReadItem.parse(SERVED_BROKER)).not.toThrow();
        expect(() => schemas.BRListResponse.parse({items: [SERVED_BROKER]})).not.toThrow();
    });

    it('an edit that changes only the name sends no operating_profile', async () => {
        await openEdit();
        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: 'P2 renamed desk'}});
        // The name typed before the profile's reading survives it: the profile travels in a prop of its own.
        expect(screen.getByTestId('broker-name-input')).toHaveValue('P2 renamed desk');

        const body = await submitAndBody();

        expect(body.name).toBe('P2 renamed desk');
        expect(body).not.toHaveProperty('operating_profile');
    });

    it('an edit of the section sends the whole document', async () => {
        await openEdit();
        await fireEvent.input(screen.getByTestId('broker-profile-mode-fee-rate'), {target: {value: '0.25'}});

        const body = await submitAndBody();

        const profile = schemas.BrokerOperatingProfile.parse(body.operating_profile);
        expect(profile.order_modes?.[0].fees?.[0]).toMatchObject({side: 'buy', rate: '0.0025'});
    });

    it('clearing the section sends null', async () => {
        await openEdit();
        await fireEvent.click(screen.getByTestId('broker-profile-mode-remove'));

        const body = await submitAndBody();

        expect(body).toHaveProperty('operating_profile', null);
    });

    it('a profile saved with «Converti tu» keeps it: cleared of its rules it still sends the choice, not null (TL-6)', async () => {
        await openEdit({...STORED, conversion_mode: 'manual'});
        const manual = screen.getAllByTestId('broker-profile-conversion-mode').find((card) => card.getAttribute('data-mode') === 'manual');
        expect(manual?.getAttribute('data-selected')).toBe('true');
        await fireEvent.click(screen.getByTestId('broker-profile-mode-remove'));

        const body = await submitAndBody();

        expect(body).toHaveProperty('operating_profile', {profile_version: 1, order_modes: [], conversion_mode: 'manual'});
    });

    it('a failed read leaves the form usable and the profile untouched', async () => {
        mocks.read.mockRejectedValue(new Error('synthetic read failure'));
        mountModal({mode: 'edit', brokerId: BROKER_ID, initialData: EDIT_DATA});
        await waitFor(() => expect(screen.getByTestId('broker-operating-profile')).toHaveAttribute('data-state', 'failed'));
        expect(screen.queryByTestId('broker-profile')).toBeNull();
        await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: 'P2 still saved'}});

        const body = await submitAndBody();

        expect(body.name).toBe('P2 still saved');
        expect(body).not.toHaveProperty('operating_profile');
    });

    it('a late read of another opening is ignored', async () => {
        const first = deferred<unknown>();
        mocks.read.mockImplementationOnce(() => first.promise);
        const {view} = mountModal({mode: 'edit', brokerId: BROKER_ID, initialData: EDIT_DATA});
        await view.rerender({isOpen: false});
        mocks.read.mockImplementationOnce(async () => ({id: OTHER_ID, name: 'other', operating_profile: null}));
        await view.rerender({isOpen: true, brokerId: OTHER_ID});
        await waitFor(() => expect(screen.getByTestId('broker-operating-profile')).toHaveAttribute('data-state', 'ready'));

        first.resolve({id: BROKER_ID, name: EDIT_DATA.name, operating_profile: STORED});
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect(screen.queryAllByTestId('broker-profile-mode')).toHaveLength(0);
    });

    it('a profile field the backend would refuse stops the save, and says so', async () => {
        await openEdit();
        // «Add currency» leaves a rule without a currency: the backend would refuse the whole update.
        await fireEvent.click(screen.getByTestId('broker-profile-mode-add'));

        expect(screen.getByTestId('broker-form-submit')).toBeDisabled();
        expect(screen.getByTestId('broker-operating-profile-problems')).toBeVisible();

        await fireEvent.click(screen.getAllByTestId('broker-profile-mode-remove').at(-1) as HTMLElement);
        expect(screen.getByTestId('broker-form-submit')).toBeEnabled();
        expect(screen.queryByTestId('broker-operating-profile-problems')).toBeNull();
    });

    it('create mode shows no section and sends no key', async () => {
        mountModal();
        expect(screen.queryByTestId('broker-operating-profile')).toBeNull();
        expect(mocks.read).not.toHaveBeenCalled();
    });

    it('changing the section asks before closing', async () => {
        const {callbacks} = await openEdit();
        // A big card is a radio inside a label: no text input, and still a change.
        await fireEvent.click(screen.getAllByTestId('broker-profile-tax-regime-radio')[0]);
        await fireEvent.click(screen.getByTestId('broker-modal-close'));

        await waitFor(() => expect(screen.getByTestId('broker-modal-discard-confirm')).toBeVisible());
        expect(callbacks.onclose).not.toHaveBeenCalled();
    });
});

/** 85 BTN-9, group 2: beside the two trading checkboxes left off, an icon named «About <the checkbox>», its hint the description. */
describe('BrokerForm — the help icons of the trading options (85 BTN-9)', () => {
    it.each([
        {option: 'allowOverdraft', hint: 'allowOverdraftHint'},
        {option: 'allowShorting', hint: 'allowShortingHint'},
    ])('$option off: the icon is named about it and described by its hint', async ({option, hint}) => {
        mountModal({initialData: {...BASE_INITIAL_DATA, allow_cash_overdraft: false, allow_asset_shorting: false}});
        const name = get(_)('common.aboutLabel', {values: {label: get(_)(`brokers.${option}`)}});
        const trigger = await screen.findByRole('button', {name});
        expect(trigger).toHaveAccessibleDescription(get(_)(`brokers.${hint}`));
    });

    it('an option on shows its hint as text, and no icon about it', async () => {
        mountModal({initialData: {...BASE_INITIAL_DATA, allow_cash_overdraft: true, allow_asset_shorting: false}});
        // Barrier: the other option's icon is there.
        await screen.findByRole('button', {name: get(_)('common.aboutLabel', {values: {label: get(_)('brokers.allowShorting')}})});
        expect(screen.queryByRole('button', {name: get(_)('common.aboutLabel', {values: {label: get(_)('brokers.allowOverdraft')}})})).toBeNull();
    });
});

/** «Today» is the user's calendar day: just after midnight east of Greenwich, the UTC day is still yesterday. */
describe('BrokerForm — create mode proposes the local day as «opened at»', () => {
    let previousTimeZone: string | undefined;

    beforeAll(() => {
        previousTimeZone = process.env.TZ;
        process.env.TZ = 'Europe/Rome';
    });

    afterAll(() => {
        if (previousTimeZone === undefined) delete process.env.TZ;
        else process.env.TZ = previousTimeZone;
    });

    beforeEach(() => {
        vi.useFakeTimers({toFake: ['Date']});
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it.each([
        ['just after local midnight, still the day before in UTC', '2024-06-10T22:30:00Z', '2024-06-11'],
        ['mid-day, the same day everywhere (control)', '2024-06-10T10:00:00Z', '2024-06-10'],
    ])('%s', (_label, now, expected) => {
        vi.setSystemTime(new Date(now));
        expect(new Date().getDate(), 'premise: the clock reads in Europe/Rome').toBe(Number(expected.slice(-2)));

        mountModal({initialData: {}});

        expect(within(screen.getByTestId('single-date-picker-root')).getByRole('textbox')).toHaveValue(expected);
    });
});

/**
 * FE-B1: the opening date a new broker is pre-filled with is the user's today, not the UTC one. At 00:30 of 1 January in Rome
 * the UTC calendar still says 31 December. The zone is set on the process (Node re-reads `TZ` when it is assigned), and only
 * `Date` is faked, so the timers `waitFor` relies on stay real.
 */
describe('BrokerForm — the pre-filled opening date (FE-B1)', () => {
    it('a new broker opens on the user’s calendar day, not on the UTC one', async () => {
        const zone = process.env.TZ;
        process.env.TZ = 'Europe/Rome';
        vi.useFakeTimers({toFake: ['Date']});
        try {
            vi.setSystemTime(new Date('2026-12-31T23:30:00Z'));
            expect([new Date().getDate(), new Date().toISOString().slice(0, 10)], 'control: the two calendars differ at this instant').toEqual([1, '2026-12-31']);
            mocks.create.mockResolvedValue({results: [{success: true, broker_id: 7}]});

            const {callbacks} = mountModal({initialData: {}});
            await fireEvent.input(screen.getByTestId('broker-name-input'), {target: {value: 'Opened tonight'}});
            await fireEvent.click(screen.getByTestId('broker-form-submit'));
            await waitFor(() => expect(callbacks.oncreated).toHaveBeenCalledTimes(1));

            expect(mocks.create.mock.calls[0]?.[0]?.[0]?.opened_at).toBe('2027-01-01');
        } finally {
            vi.useRealTimers();
            if (zone === undefined) delete process.env.TZ;
            else process.env.TZ = zone;
        }
    });
});

describe('BrokerModal — closing over an unsaved draft (FS-B1)', () => {
    it('the form’s own «Cancel» on an untouched form closes at once and sends nothing', async () => {
        const {callbacks} = mountModal();

        await fireEvent.click(screen.getByRole('button', {name: get(_)('common.cancel')}));

        expect(callbacks.onclose).toHaveBeenCalledTimes(1);
        expect(screen.queryByTestId('broker-modal-discard-confirm')).toBeNull();
        expect(mocks.create).not.toHaveBeenCalled();
    });

    it('asks first: «Continue editing» keeps the draft, «Discard and close» closes', async () => {
        const {callbacks} = mountModal();
        const name = screen.getByTestId('broker-name-input');
        await fireEvent.input(name, {target: {value: 'Draft broker'}});

        await fireEvent.click(screen.getByTestId('broker-modal-close'));
        await waitFor(() => expect(screen.getByTestId('broker-modal-discard-confirm')).toBeVisible());
        await fireEvent.click(screen.getByTestId('broker-modal-continue-editing'));
        await waitFor(() => expect(screen.queryByTestId('broker-modal-discard-confirm')).toBeNull());
        expect(name).toHaveValue('Draft broker');
        expect(callbacks.onclose).not.toHaveBeenCalled();

        await fireEvent.click(screen.getByTestId('broker-modal-close'));
        await fireEvent.click(await screen.findByTestId('broker-modal-discard'));
        expect(callbacks.onclose).toHaveBeenCalledTimes(1);
    });
});
