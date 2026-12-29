// @vitest-environment jsdom
/**
 * GlobalSettingsTab and «Password sign-in» (release 1.5, OD-5): the row follows the server's answer, a narrower rule is
 * saved only after its confirmation, and a save the server refuses is said and undone. Which choice is off, and why:
 * `passwordLoginMode.test.ts`. Mocks as in `GlobalSettingsTab.verification.test.ts`; texts are keys with their values.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable, writable} from 'svelte/store';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';
import {fireEvent, render, screen, waitFor, within} from '$test/component';

vi.mock('$lib/i18n', () => {
    const dictionary = writable((key: string, options?: {values?: Record<string, unknown>}) => (options?.values ? `${key} ${JSON.stringify(options.values)}` : key));
    return {
        _: dictionary,
        t: dictionary,
        locale: writable('en'),
        date: readable((v: unknown) => String(v)),
        time: readable((v: unknown) => String(v)),
        number: readable((v: unknown) => String(v)),
        i18nLoading: readable(false),
        SUPPORTED_LOCALES: ['en', 'it'],
        DEFAULT_LOCALE: 'en',
        LOCALE_NAMES: {en: 'English', it: 'Italiano'},
        LOCALE_FLAGS: {en: 'EN', it: 'IT'},
        LANGUAGE_OPTIONS: [
            {code: 'en', name: 'English', flag: 'EN'},
            {code: 'it', name: 'Italiano', flag: 'IT'},
        ],
        initI18n: () => undefined,
        saveLocalePreference: () => undefined,
    };
});
vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));

const axiosGet = vi.fn(async (_url: string) => ({data: null}) as {data: unknown});
const axiosPatch = vi.fn(async (_url: string, _body?: unknown) => ({data: null}) as {data: unknown});
vi.mock('$lib/api', () => {
    const cache = new Map<string, unknown>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (prop === 'axios') return {get: (url: string) => axiosGet(url), patch: (url: string, body?: unknown) => axiosPatch(url, body)};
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

const notify = vi.fn();
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: (...args: unknown[]) => notify(...args)}));
vi.mock('$lib/stores/app/globalSettings', () => ({globalSettings: {setDirect: vi.fn(), subscribe: (run: (v: unknown) => void) => (run(null), () => undefined)}}));

const instance = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    const BASE: InstanceConfig = {profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false}};
    return {
        BASE,
        box: reactiveBox<{config: InstanceConfig}>({config: BASE}),
        load: vi.fn<(options?: {force?: boolean}) => Promise<void>>().mockName('instanceConfig.load'),
    };
});
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({
    DEFAULT_INSTANCE_CONFIG: instance.BASE,
    instanceConfig: {
        get config() {
            return instance.box.config;
        },
        get loaded() {
            return true;
        },
        get failed() {
            return false;
        },
        load: instance.load,
    },
}));
vi.mock('$lib/stores/reference/currencyStore', async () => ({
    currencyStoreVersion: (await import('svelte/store')).readable(0),
    ensureCurrenciesLoaded: async () => undefined,
    getAllCurrencies: () => [{code: 'EUR', name: 'Euro', symbol: '€'}],
    currencyStore: {subscribe: (run: (v: unknown) => void) => (run({items: [], loaded: true}), () => undefined)},
}));

import GlobalSettingsTab from './GlobalSettingsTab.svelte';
import {zodiosApi} from '$lib/api';

const KEY = 'password_login';
const PATCH = '/api/v1/settings/global/bulk';
type Mode = 'on' | 'admins' | 'off';

const spy = (alias: string) => vi.mocked((zodiosApi as unknown as Record<string, unknown>)[alias] as never) as ReturnType<typeof vi.fn>;
const list = () => spy('list_global_settings_api_v1_settings_global_get');
const read = () => spy('get_password_login_api_v1_settings_global_password_login_get');

/** What `GET /settings/global/password-login` answers. */
function rule(mode: Mode, more: {refusals?: {admins?: string; off?: string}; locked?: boolean} = {}) {
    const refusal = (choice: Mode) => (choice === 'on' ? null : (more.refusals?.[choice] ?? null));
    const carla = {id: 3, username: 'carla'};
    const root = {id: 1, username: 'root'};
    return {
        chosen: mode,
        mode,
        reason: more.locked ? 'variable' : 'setting',
        locked: more.locked ?? false,
        choices: [
            {mode: 'on', refusal: refusal('on'), left_out: []},
            {mode: 'admins', refusal: refusal('admins'), left_out: [carla]},
            {mode: 'off', refusal: refusal('off'), left_out: [carla, root]},
        ],
    };
}

const row = () => screen.getByTestId(`global-setting-${KEY}`);
const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;
const settled = () => waitFor(() => expect(screen.getByTestId('global-settings-tab')).toHaveAttribute('data-busy', 'false'));

async function open(answer: unknown, stored: Mode = 'on'): Promise<void> {
    read().mockResolvedValue(answer);
    list().mockResolvedValue({
        items: [
            {key: KEY, value: stored, value_type: 'string', updated_at: null},
            {key: 'session_ttl_hours', value: '24', value_type: 'int', updated_at: null},
        ],
    });
    render(GlobalSettingsTab, {props: {canEdit: true}});
    await settled();
    await fireEvent.click(screen.getByTestId('settings-lock-toggle'));
}

async function choose(mode: Mode): Promise<void> {
    await fireEvent.click(within(row()).getByRole('combobox'));
    await fireEvent.click(await screen.findByTestId(`setting-select-option-${mode}`));
}

const refusal = (error_code: string) => Object.assign(new Error('refused'), {isAxiosError: true, response: {status: 409, data: {detail: {error_code, key: KEY}}}});

beforeEach(() => {
    vi.clearAllMocks();
    axiosGet.mockResolvedValue({data: {server_tz: 'Europe/Rome'}} as never);
    axiosPatch.mockResolvedValue({data: null} as never);
    instance.box.config = {profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false, password_login: 'on', provider: {label: 'Casa', start_url: 'https://folio.casa.example/api/v1/auth/oidc/start'}}} as InstanceConfig;
    instance.load.mockResolvedValue(undefined);
});
afterEach(() => {
    vi.restoreAllMocks();
});

describe('the row', () => {
    it('is not there without a provider, and nothing is asked', async () => {
        list().mockResolvedValue({items: [{key: 'session_ttl_hours', value: '24', value_type: 'int', updated_at: null}]});
        render(GlobalSettingsTab, {props: {canEdit: true}});
        await settled();
        expect(shown(`global-setting-${KEY}`)).toBe(false);
        expect(read()).not.toHaveBeenCalled();
    });

    it('shows the rule in force, not the one that was chosen, and that is nothing to save', async () => {
        await open(rule('on'), 'off');
        expect(row()).toHaveAttribute('data-value', 'on');
        expect(within(row()).queryByTestId('setting-save')).toBeNull();
    });

    it('a refused choice is off, with its reason under the row', async () => {
        await open(rule('on', {refusals: {off: 'PASSWORD_LOGIN_NOT_PROVEN'}}));
        expect(screen.getByTestId('password-login-refused')).toHaveAttribute('data-code', 'PASSWORD_LOGIN_NOT_PROVEN');
        await choose('off');
        expect(row()).toHaveAttribute('data-value', 'on');
    });

    it('pinned by the variable: read-only, and says which', async () => {
        await open(rule('admins', {locked: true}));
        expect(row()).toHaveAttribute('data-locked', 'true');
        expect(row()).toHaveTextContent('LIBREFOLIO_PASSWORD_LOGIN');
        expect(within(row()).getByRole('combobox')).toBeDisabled();
    });

    it('without the server’s answer it stays read-only', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        await open(undefined);
        expect(within(row()).getByRole('combobox')).toBeDisabled();
    });
});

describe('a narrower rule', () => {
    it.each([
        ['admins', ['carla'], false],
        ['off', ['carla', 'root'], true],
    ] as const)('%s: names who stays out, and is saved only once confirmed', async (mode, names, risk) => {
        await open(rule('on'));
        await choose(mode);
        await fireEvent.click(within(row()).getByTestId('setting-save'));

        expect(await screen.findByTestId('password-login-confirm')).toHaveAttribute('data-mode', mode);
        for (const name of names) expect(screen.getByTestId('password-login-left-out')).toHaveTextContent(name);
        expect(shown('password-login-risk')).toBe(risk);
        expect(axiosPatch).not.toHaveBeenCalled();

        read().mockResolvedValue(rule(mode));
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(axiosPatch).toHaveBeenCalledWith(PATCH, {items: [{key: KEY, value: mode}]}));
        await waitFor(() => expect(instance.load).toHaveBeenCalledWith({force: true}));
        expect(row()).toHaveAttribute('data-value', mode);
    });

    it('canceled: nothing is saved, and the choice is still there to undo', async () => {
        await open(rule('on'));
        await choose('admins');
        await fireEvent.click(within(row()).getByTestId('setting-save'));
        await screen.findByTestId('password-login-confirm');
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        await waitFor(() => expect(shown('password-login-confirm')).toBe(false));
        expect(axiosPatch).not.toHaveBeenCalled();
        expect(row()).toHaveAttribute('data-value', 'admins');
    });

    it('«Save all» asks too', async () => {
        await open(rule('on'));
        await choose('off');
        await fireEvent.click(screen.getAllByTestId('settings-save-all')[0]);
        await screen.findByTestId('password-login-confirm');
        expect(axiosPatch).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(axiosPatch).toHaveBeenCalledOnce());
    });

    it('refused since the page was opened: no confirmation, the reason appears, the choice goes back', async () => {
        await open(rule('on'));
        await choose('off');
        read().mockResolvedValue(rule('on', {refusals: {off: 'PASSWORD_LOGIN_NOT_PROVEN'}}));
        await fireEvent.click(within(row()).getByTestId('setting-save'));

        await screen.findByTestId('password-login-refused');
        await waitFor(() => expect(row()).toHaveAttribute('data-value', 'on'));
        expect(shown('password-login-confirm')).toBe(false);
        expect(axiosPatch).not.toHaveBeenCalled();
    });

    it('refused for a reason this page has no words for: the general failure, never the server’s sentence', async () => {
        await open(rule('admins'), 'admins');
        await choose('off');
        await fireEvent.click(within(row()).getByTestId('setting-save'));
        await screen.findByTestId('password-login-confirm');
        axiosPatch.mockRejectedValue(refusal('PASSWORD_LOGIN_OFF_MANAGED'));
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(screen.getByTestId('global-settings-tab')).toHaveTextContent('settings.saveFailed'));
    });

    it('refused by the save itself: said in words, and the choice goes back', async () => {
        await open(rule('on'));
        await choose('admins');
        await fireEvent.click(within(row()).getByTestId('setting-save'));
        await screen.findByTestId('password-login-confirm');
        axiosPatch.mockRejectedValue(refusal('PASSWORD_LOGIN_NO_ADMIN'));
        read().mockResolvedValue(rule('on', {refusals: {admins: 'PASSWORD_LOGIN_NO_ADMIN'}}));
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));

        await waitFor(() => expect(row()).toHaveAttribute('data-value', 'on'));
        expect(screen.getByTestId('global-settings-tab')).toHaveTextContent('settings.passwordLogin.noAdmin.reason');
    });
});

it('a wider rule is saved without a question, «Reset all» goes back to everyone', async () => {
    await open(rule('admins'), 'admins');
    await fireEvent.click(screen.getAllByTestId('settings-reset-all')[0]);
    expect(row()).toHaveAttribute('data-value', 'on');
    await fireEvent.click(within(row()).getByTestId('setting-save'));
    await waitFor(() => expect(axiosPatch).toHaveBeenCalledWith(PATCH, {items: [{key: KEY, value: 'on'}]}));
    expect(shown('password-login-confirm')).toBe(false);
});
