// @vitest-environment jsdom
/**
 * The login page of an instance with a sign-in provider (release 1.5): which doors it shows for each rule on passwords,
 * and what it says when a round through the provider brings the browser back.
 *
 * Real: the page, `LoginCard`, `ForgotPasswordCard`, `oidcErrors.ts`, `providerSession.ts`. Replaced: the auth store
 * (signed out; `signInError` is what a refused password leaves), the instance configuration (the answer of each case),
 * the generated client, the frame's decoration. The translator prints the key and the provider's name it was given, so
 * no case reads a sentence. The texts behind the keys are `oidcErrors.test.ts`'s.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {AuthError} from '$lib/types';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

type Mode = 'on' | 'admins' | 'off';

const mocks = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    const {writable} = await import('svelte/store');
    return {
        signInError: writable<AuthError | null>(null),
        login: vi.fn(() => Promise.resolve(false)),
        checkAuth: vi.fn<() => Promise<string>>(),
        instance: reactiveBox<{config: InstanceConfig; loaded: boolean; failed: boolean}>({config: {} as InstanceConfig, loaded: true, failed: false}),
        load: vi.fn<() => Promise<void>>(),
        replaceState: vi.fn(),
        noopComponent: () => {},
    };
});

vi.mock('$app/environment', () => ({browser: true, dev: true, building: false, version: 'test'}));
vi.mock('$app/navigation', () => ({goto: vi.fn(() => Promise.resolve()), replaceState: mocks.replaceState}));
vi.mock('$lib/api', () => ({zodiosApi: {}}));
vi.mock('$lib/stores/app/auth', async () => {
    const {readable} = await import('svelte/store');
    return {
        auth: {checkAuth: mocks.checkAuth, clearError: () => mocks.signInError.set(null), logout: vi.fn(), login: mocks.login},
        authError: mocks.signInError,
        isAuthLoading: readable(false),
        isAuthenticated: readable(false),
    };
});
vi.mock('$lib/features/onboarding/appBootstrap.svelte', () => ({appBootstrap: {state: 'idle', error: null, load: vi.fn(() => new Promise(() => {})), resolveDestination: (path: string) => path}}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({
    DEFAULT_INSTANCE_CONFIG: {profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false}},
    instanceConfig: {
        get config() {
            return mocks.instance.config;
        },
        get loaded() {
            return mocks.instance.loaded;
        },
        get failed() {
            return mocks.instance.failed;
        },
        load: mocks.load,
    },
}));
vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const say = readable((key: string, options?: {values?: {provider?: string}}) => (options?.values?.provider ? `${key} [${options.values.provider}]` : key));
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: say, t: say};
});
vi.mock('$lib/components/ui/ThemeToggle.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/layout/LanguageSelector.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/layout/HelpMenu.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/ui/AnimatedBackground.svelte', () => ({default: mocks.noopComponent}));

import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import {rememberSessionOrigin} from '$lib/stores/app/providerSession';
import LoginPage from './+page.svelte';

const START = 'https://folio.casa.example/api/v1/auth/oidc/start';

function instanceWith(password_login: Mode, extra: Record<string, unknown> = {}, provider: unknown = {label: 'Casa', start_url: START}): InstanceConfig {
    return {profile: 'selfhosted', accounts: {registration_mode: 'invite', registration_locked: false, provider, password_login, ...extra}, email: {links: true}} as InstanceConfig;
}

async function open(path = '/'): Promise<void> {
    window.history.replaceState(null, '', path);
    render(LoginPage);
    await waitFor(() => expect(screen.getByTestId('login-modal')).toBeInTheDocument());
}

const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;
/** Which of the ways in and out of the card are drawn. */
const doors = () => ({form: shown('login-form'), provider: shown('login-provider'), or: shown('login-or'), forgot: shown('goto-forgot'), help: shown('login-cant-enter'), adminDoor: shown('login-admin-door'), register: shown('goto-register')});
const NONE = {form: false, provider: false, or: false, forgot: false, help: false, adminDoor: false, register: false};

/** jsdom has no storage here: one that holds what it is given. */
function installStorage(): void {
    const held = new Map<string, string>();
    vi.stubGlobal('localStorage', {getItem: (key: string) => held.get(key) ?? null, setItem: (key: string, value: string) => void held.set(key, value), removeItem: (key: string) => void held.delete(key)});
}

beforeEach(() => {
    installStorage();
    mocks.instance.config = instanceWith('on');
    mocks.instance.loaded = true;
    mocks.instance.failed = false;
    mocks.load.mockReset().mockResolvedValue(undefined);
    mocks.checkAuth.mockReset().mockResolvedValue('unauthenticated');
    mocks.login.mockClear();
    mocks.replaceState.mockClear();
    mocks.signInError.set(null);
});
afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    window.history.replaceState(null, '', '/');
});

describe('the ways in, by the rule on passwords', () => {
    it('no provider: the page of before, and no word about one', async () => {
        mocks.instance.config = instanceWith('on', {}, null);
        await open();

        expect(doors()).toEqual({...NONE, form: true, forgot: true});
    });

    it('on: the password form, «or», the provider', async () => {
        await open();

        expect(doors()).toEqual({...NONE, form: true, forgot: true, or: true, provider: true});
        expect(screen.getByTestId('login-provider')).toHaveTextContent('auth.oidc.signIn [Casa]');
    });

    it('admins: the provider first; the form only behind the administrators’ door', async () => {
        mocks.instance.config = instanceWith('admins');
        await open();
        expect(doors()).toEqual({...NONE, provider: true, help: true, adminDoor: true});

        await fireEvent.click(screen.getByTestId('login-admin-door'));
        expect(doors()).toEqual({...NONE, provider: true, help: true, form: true, forgot: true});
    });

    it('off: the provider and the help, no password anywhere', async () => {
        mocks.instance.config = instanceWith('off');
        await open();

        expect(doors()).toEqual({...NONE, provider: true, help: true});
    });

    it('«Register here» goes with the password: gone with admins and off, but for the first administrator', async () => {
        for (const [mode, extra, expected] of [
            ['on', {registration_mode: 'open'}, true],
            ['admins', {registration_mode: 'open'}, false],
            ['off', {registration_mode: 'open'}, false],
            ['off', {first_account_open: true}, false],
            ['admins', {first_account_open: true}, true],
        ] as const) {
            mocks.instance.config = instanceWith(mode, extra);
            await open();
            expect(shown('goto-register'), `${mode} ${JSON.stringify(extra)}`).toBe(expected);
            cleanup();
        }
    });

    it('starts the round by leaving the app, and asks to come back to the page the user wanted', async () => {
        await open();
        const link = screen.getByTestId('login-provider');
        const href = new URL(link.getAttribute('href')!);

        expect(href.origin + href.pathname).toBe(START);
        expect(href.searchParams.get('redirect')).toBe('/dashboard');
        expect(link, 'the client router must not take it').toHaveAttribute('data-sveltekit-reload');
    });

    it('waits for the instance before drawing a door, so a password form does not flash where none is allowed', async () => {
        let answer!: () => void;
        mocks.load.mockReturnValue(new Promise<void>((resolve) => (answer = resolve)));
        render(LoginPage);
        await waitFor(() => expect(mocks.checkAuth).toHaveBeenCalled());
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(shown('login-modal')).toBe(false);

        answer();
        await waitFor(() => expect(shown('login-modal')).toBe(true));
    });

    it('does not wait for ever: an instance slow to answer shows the page all the same', async () => {
        mocks.load.mockReturnValue(new Promise<void>(() => {}));
        render(LoginPage);

        await waitFor(() => expect(shown('login-modal')).toBe(true), {timeout: 3000});
    });
});

describe('what the round came back with', () => {
    it('says why it ended and takes the code out of the address, keeping the rest', async () => {
        await open('/?redirect=%2Fassets&auth_error=OIDC_GROUP_REQUIRED&auth_from=invite');

        const notice = screen.getByTestId('login-provider-notice');
        expect(notice).toHaveAttribute('data-code', 'OIDC_GROUP_REQUIRED');
        expect(notice).toHaveTextContent('auth.oidc.error.group.reason [Casa]');
        expect(notice).toHaveTextContent('auth.oidc.error.group.remedy [Casa]');
        expect(notice).toHaveTextContent('auth.oidc.fromLink');
        expect(mocks.replaceState).toHaveBeenCalledWith('/?redirect=%2Fassets', {});
    });

    it('names no link when the round began from the page itself', async () => {
        await open('/?auth_error=OIDC_GROUP_REQUIRED');

        expect(screen.getByTestId('login-provider-notice')).not.toHaveTextContent('auth.oidc.fromLink');
    });

    it('offers the link again, through the provider, while the email address waits for its confirmation', async () => {
        await open('/?auth_error=EMAIL_NOT_VERIFIED');

        expect(screen.getByTestId('login-provider-resend').getAttribute('href')).toBe(screen.getByTestId('login-provider').getAttribute('href'));
    });

    it('offers no such link for any other end', async () => {
        await open('/?auth_error=EMAIL_RATE_LIMITED');

        expect(shown('login-provider-notice')).toBe(true);
        expect(shown('login-provider-resend')).toBe(false);
    });

    it('says the account is linked', async () => {
        await open('/?auth_done=linked');

        expect(screen.getByTestId('login-success')).toHaveTextContent('auth.oidc.linked [Casa]');
        expect(screen.getByTestId('login-success')).toHaveTextContent('auth.oidc.linkedRemedy [Casa]');
        expect(shown('login-provider-notice')).toBe(false);
    });

    it('drops the notice once a password is tried: one notice at a time', async () => {
        await open('/?auth_error=OIDC_DENIED');
        await fireEvent.submit(screen.getByTestId('login-form'));
        expect(mocks.login, 'premise: the password was tried').toHaveBeenCalled();
        mocks.signInError.set({key: 'auth.invalidCredentials'});

        await waitFor(() => expect(shown('login-error')).toBe(true));
        expect(shown('login-provider-notice')).toBe(false);
    });

    it('admins: a refused password says whom it is for, and leaves the form open', async () => {
        mocks.instance.config = instanceWith('admins');
        await open();
        await fireEvent.click(screen.getByTestId('login-admin-door'));
        mocks.signInError.set({key: 'auth.invalidCredentials'});

        await waitFor(() => expect(screen.getByTestId('login-error')).toHaveTextContent('auth.oidc.wrongPassword.remedy [Casa]'));
        expect(shown('login-form')).toBe(true);
    });

    it('on: a refused password says what it always said', async () => {
        await open();
        mocks.signInError.set({key: 'auth.invalidCredentials'});

        await waitFor(() => expect(screen.getByTestId('login-error')).toHaveTextContent(/^auth\.invalidCredentials$/));
    });
});

describe('a session of the provider that ended', () => {
    it('is said to whoever had one', async () => {
        rememberSessionOrigin('provider');
        await open('/?redirect=%2Fassets');

        expect(screen.getByTestId('login-provider-notice')).toHaveAttribute('data-code', 'session-ended');
    });

    it.each([
        ['nobody came from the provider here', () => {}, '/'],
        ['the instance has no provider any more', () => (rememberSessionOrigin('provider'), (mocks.instance.config = instanceWith('on', {}, null))), '/'],
        ['the server did not answer: the session may be there', () => (rememberSessionOrigin('provider'), mocks.checkAuth.mockResolvedValue('unreachable')), '/'],
        ['the account has just been linked', () => rememberSessionOrigin('provider'), '/?auth_done=linked'],
    ])('is not said when %s', async (_why, arrange, path) => {
        arrange();
        await open(path);

        expect(shown('login-provider-notice')).toBe(false);
    });

    it('gives way to the end of a round', async () => {
        rememberSessionOrigin('provider');
        await open('/?auth_error=OIDC_DENIED');

        expect(screen.getByTestId('login-provider-notice')).toHaveAttribute('data-code', 'OIDC_DENIED');
    });
});

describe('«Can’t sign in?»', () => {
    it('on: the form of before, and what holds for who only uses the provider', async () => {
        await open();
        await fireEvent.click(screen.getByTestId('goto-forgot'));

        expect(shown('forgot-email-form')).toBe(true);
        expect(screen.getByTestId('forgot-provider')).toHaveTextContent('auth.oidc.forgot.remedy [Casa]');
    });

    it.each(['admins', 'off'] as const)('%s: no form, only whom to ask', async (mode) => {
        mocks.instance.config = instanceWith(mode);
        await open();
        await fireEvent.click(screen.getByTestId('login-cant-enter'));

        expect(shown('forgot-email-form')).toBe(false);
        expect(shown('forgot-ask-admin')).toBe(false);
        expect(screen.getByTestId('forgot-provider')).toHaveTextContent('auth.oidc.help.remedy [Casa]');
        await fireEvent.click(screen.getByTestId('forgot-back-to-login'));
        expect(shown('login-provider')).toBe(true);
    });

    it('without a provider, nothing about one', async () => {
        mocks.instance.config = instanceWith('on', {}, null);
        await open();
        await fireEvent.click(screen.getByTestId('goto-forgot'));

        expect(shown('forgot-email-form')).toBe(true);
        expect(shown('forgot-provider')).toBe(false);
    });
});
