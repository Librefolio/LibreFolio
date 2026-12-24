// @vitest-environment jsdom
/**
 * ProfileTab and the sign-in provider (release 1.5, OD-5): the password row, the email address and the link of an account,
 * the rounds that begin here, and how one that came back reads.
 *
 * Which words belong to which account is `ssoAccount.test.ts`'s; here, what is drawn, what is sent, and that the address
 * is clean before the next round. Real: the tab, its row, its dialog, `oidcErrors.ts`. Replaced: the generated client, the
 * instance configuration, the exit to the provider. Texts are keys, with the values they were given.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {axiosFailure, watchConsole} from '$test/consoleSecrets';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

const mocks = await vi.hoisted(async () => {
    const {writable} = await import('svelte/store');
    return {config: {} as InstanceConfig, user: writable<Record<string, unknown> | null>(null), link: vi.fn(), start: vi.fn(), remove: vi.fn(), sync: vi.fn(), notify: vi.fn(), leaveFor: vi.fn()};
});

vi.mock('$app/navigation', () => ({goto: vi.fn(), replaceState: (path: string) => window.history.replaceState(null, '', path)}));
vi.mock('$lib/features/auth/addressBar', async (original) => ({...(await original<typeof import('$lib/features/auth/addressBar')>()), leaveFor: mocks.leaveFor}));
vi.mock('$lib/api', () => ({
    zodiosApi: {
        get_user_settings_endpoint_api_v1_settings_user_get: vi.fn(async () => ({avatar_url: null})),
        read_link_api_v1_auth_oidc_link_get: mocks.link,
        start_link_api_v1_auth_oidc_link_post: mocks.start,
        remove_link_api_v1_auth_oidc_link_delete: mocks.remove,
        start_sync_api_v1_auth_oidc_sync_post: mocks.sync,
    },
}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: mocks.notify}));
vi.mock('$lib/stores/app/auth', () => ({auth: {checkAuth: vi.fn(), logout: vi.fn()}, currentUser: mocks.user}));
vi.mock('$lib/components/ui/media/ImagePickerWrapper.svelte', async () => ({default: (await import('$test/ImagePickerStub.svelte')).default}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({
    instanceConfig: {
        get config() {
            return mocks.config;
        },
        loaded: true,
        failed: false,
        load: vi.fn(async () => undefined),
    },
}));
vi.mock('$lib/i18n', async (original) => {
    const {readable} = await import('svelte/store');
    const say = readable((key: string, options?: {values?: Record<string, string>}) => (options?.values ? `${key} [${Object.values(options.values).join(' ')}]` : key));
    return {...(await original<typeof import('$lib/i18n')>()), _: say, t: say};
});

import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import ProfileTab from './ProfileTab.svelte';

const AUTHORIZE = 'https://sso.casa.example/authorize?state=probe';
const PASSWORD = 'alice-current-secret';

const UNLINKED = {linked: false, linked_at: null, last_login_at: null, has_password: true, password_allowed: true, can_unlink: false, can_sync: false};
const LINKED = {...UNLINKED, linked: true, linked_at: '2026-03-03T10:00:00Z', last_login_at: '2026-03-04T10:00:00Z', can_unlink: true};
const ONLY_SSO = {...LINKED, has_password: false, can_unlink: false, can_sync: true};
const STRANDED = {...UNLINKED, has_password: false};

function instanceWith(password_login: 'on' | 'admins' | 'off' | null, label = 'Casa'): InstanceConfig {
    const provider = password_login === null ? null : {label, start_url: 'https://folio.casa.example/api/v1/auth/oidc/start'};
    return {profile: 'selfhosted', accounts: {registration_mode: 'invite', registration_locked: false, password_login, provider}} as unknown as InstanceConfig;
}

const refusal = (status: number, error_code: string, more: object = {}): Error => axiosFailure(status, {detail: {error_code, message: 'refused', ...more}}, JSON.stringify({current_password: PASSWORD}));
const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;

async function open(link: unknown, path = '/settings/profile'): Promise<void> {
    mocks.link.mockResolvedValue(link);
    window.history.replaceState(null, '', path);
    render(ProfileTab);
    await waitFor(() => expect(screen.getByTestId('profile-tab')).toHaveAttribute('data-busy', 'false'));
}

async function askToLink(): Promise<void> {
    await fireEvent.click(screen.getByTestId('sso-account-link'));
    await fireEvent.input(await screen.findByTestId('link-sso-password'), {target: {value: PASSWORD}});
}

beforeEach(() => {
    vi.clearAllMocks();
    mocks.config = instanceWith('on');
    mocks.user.set({id: 1, username: 'alice', email: 'alice@casa.example', is_superuser: false, created_at: '2024-03-05T10:00:00Z'});
    mocks.start.mockResolvedValue({authorization_url: AUTHORIZE});
    mocks.sync.mockResolvedValue({authorization_url: AUTHORIZE});
    mocks.remove.mockResolvedValue(undefined);
});
afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    window.history.replaceState(null, '', '/');
});

describe('the ways into the account', () => {
    it('without a provider, and with a password, the Profile is the one of before', async () => {
        mocks.config = instanceWith(null);
        await open(UNLINKED);
        expect({change: shown('change-password-button'), none: shown('profile-no-password'), sso: shown('sso-account'), sync: shown('profile-email-sync')}).toEqual({change: true, none: false, sso: false, sync: false});
    });

    it('a server that does not answer leaves it as before, too', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        mocks.link.mockRejectedValue(new Error('down'));
        render(ProfileTab);
        await waitFor(() => expect(screen.getByTestId('profile-tab')).toHaveAttribute('data-busy', 'false'));
        expect({change: shown('change-password-button'), sso: shown('sso-account')}).toEqual({change: true, sso: false});
    });

    it('no password: no change of it, an address that follows the provider, a link that stays and says why', async () => {
        await open(ONLY_SSO);
        await fireEvent.click(screen.getByTestId('profile-edit-toggle'));

        expect({change: shown('change-password-button'), none: shown('profile-no-password'), followed: shown('profile-email-followed'), off: shown('sso-account-off')}).toEqual({change: false, none: true, followed: true, off: true});
        expect(screen.getByTestId('profile-username')).toBeEnabled();
        expect(screen.getByTestId('profile-email')).toBeDisabled();
        expect(screen.getByTestId('sso-account-unlink')).toBeDisabled();
    });

    it('no password, and an address the host keeps: the field is off and says who changes it', async () => {
        await open({...ONLY_SSO, can_sync: false});
        await fireEvent.click(screen.getByTestId('profile-edit-toggle'));

        expect(screen.getByTestId('profile-username')).toBeEnabled();
        expect(screen.getByTestId('profile-email')).toBeDisabled();
        expect(screen.getByTestId('profile-email-host')).toHaveTextContent('settings.protectedEmail.message');
        expect({followed: shown('profile-email-followed'), sync: shown('profile-email-sync')}).toEqual({followed: false, sync: false});
    });

    it('a password that opens nothing here: it is not changed, and the last call is amber, with the button live', async () => {
        mocks.config = instanceWith('off');
        await open({...UNLINKED, password_allowed: false});
        expect({change: shown('change-password-button'), none: shown('profile-no-password'), warning: shown('sso-account-warning')}).toEqual({change: false, none: false, warning: true});
        expect(screen.getByTestId('sso-account-link')).toBeEnabled();
    });

    it('neither a password nor a link: said once, with a provider or without', async () => {
        await open(STRANDED);
        expect({row: shown('profile-no-password'), warning: shown('sso-account-warning')}).toEqual({row: false, warning: true});
        expect(screen.getByTestId('sso-account-link')).toBeDisabled();
        expect(screen.getByTestId('profile-email')).toBeDisabled();
        expect(screen.getByTestId('profile-email-locked')).toHaveTextContent('settings.sso.emailLocked.reason');
        expect(screen.getByTestId('profile-email-locked')).toHaveTextContent('settings.sso.emailLocked.remedy');
        cleanup();

        mocks.config = instanceWith(null);
        await open(STRANDED);
        expect(screen.getByTestId('profile-no-password')).toHaveAttribute('data-tone', 'warning');
        expect(shown('sso-account')).toBe(false);
    });
});

describe('linking', () => {
    it('sends the password and the way back, then leaves for the provider', async () => {
        await open(UNLINKED);
        await askToLink();
        await fireEvent.click(screen.getByTestId('link-sso-continue'));

        await waitFor(() => expect(mocks.leaveFor).toHaveBeenCalledWith(AUTHORIZE));
        expect(mocks.start).toHaveBeenCalledExactlyOnceWith({current_password: PASSWORD, redirect: '/settings/profile'});
        expect(screen.getByTestId('link-sso-continue')).toHaveAttribute('aria-busy', 'true');
    });

    it('asks for the password before anything', async () => {
        await open(UNLINKED);
        await fireEvent.click(screen.getByTestId('sso-account-link'));
        expect(await screen.findByTestId('link-sso-continue')).toBeDisabled();
    });

    it('a wrong password: said in the dialog, the field empty again, nothing in the console', async () => {
        const browserConsole = watchConsole();
        mocks.start.mockRejectedValue(refusal(400, 'CURRENT_PASSWORD_INVALID'));
        await open(UNLINKED);
        await askToLink();
        await fireEvent.click(screen.getByTestId('link-sso-continue'));

        expect(await screen.findByTestId('link-sso-error')).toHaveAttribute('data-code', 'CURRENT_PASSWORD_INVALID');
        expect(screen.getByTestId('link-sso-password')).toHaveValue('');
        expect(mocks.leaveFor).not.toHaveBeenCalled();
        expect(browserConsole.leaked([PASSWORD])).toEqual([]);
    });

    it('a wrong address: names the one to open, and keeps the password', async () => {
        mocks.start.mockRejectedValue(refusal(409, 'OIDC_WRONG_ADDRESS', {address: 'https://folio.casa.example'}));
        await open(UNLINKED);
        await askToLink();
        await fireEvent.click(screen.getByTestId('link-sso-continue'));

        expect(await screen.findByTestId('link-sso-error')).toHaveTextContent('https://folio.casa.example');
        expect(screen.getByTestId('link-sso-password')).toHaveValue(PASSWORD);
    });

    it('closed and opened again, it remembers nothing', async () => {
        mocks.start.mockRejectedValue(refusal(503, 'OIDC_UNAVAILABLE'));
        await open(UNLINKED);
        await askToLink();
        await fireEvent.click(screen.getByTestId('link-sso-continue'));
        await screen.findByTestId('link-sso-error');
        await fireEvent.click(screen.getByTestId('link-sso-cancel'));
        await fireEvent.click(screen.getByTestId('sso-account-link'));

        expect(await screen.findByTestId('link-sso-password')).toHaveValue('');
        expect(shown('link-sso-error')).toBe(false);
    });
});

describe('unlinking', () => {
    async function confirmUnlink(): Promise<void> {
        await fireEvent.click(screen.getByTestId('sso-account-unlink'));
        await screen.findByTestId('sso-unlink-dialog');
        expect(mocks.remove).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
    }

    it('asks first, then reads the account again', async () => {
        await open(LINKED);
        mocks.link.mockResolvedValue(UNLINKED);
        await confirmUnlink();

        await waitFor(() => expect(screen.getByTestId('sso-account')).toHaveAttribute('data-state', 'unlinked'));
        expect(mocks.remove).toHaveBeenCalledOnce();
    });

    it('refused: says why, and shows what the account has now', async () => {
        await open(LINKED);
        mocks.remove.mockRejectedValue(refusal(409, 'OIDC_LAST_WAY_IN'));
        mocks.link.mockResolvedValue({...LINKED, password_allowed: false, can_unlink: false});
        await confirmUnlink();

        expect(await screen.findByTestId('profile-sso-notice')).toHaveAttribute('data-code', 'OIDC_LAST_WAY_IN');
        await waitFor(() => expect(screen.getByTestId('sso-account-unlink')).toBeDisabled());
    });
});

describe('a round that came back', () => {
    it.each(['OIDC_SESSION_CHANGED', 'OIDC_IDENTITY_IN_USE', 'instance_blocked'])('%s: a notice, and the address is clean', async (code) => {
        await open(UNLINKED, `/settings/profile?auth_error=${code}`);
        expect(await screen.findByTestId('profile-sso-notice')).toHaveAttribute('data-code', code);
        expect(window.location.pathname + window.location.search).toBe('/settings/profile');
        expect(mocks.notify).not.toHaveBeenCalled();
    });

    it.each(['linked', 'email_updated', 'email_unchanged'])('%s: a green toast, and the address is clean', async (done) => {
        await open(LINKED, `/settings/profile?auth_done=${done}`);
        await waitFor(() => expect(mocks.notify).toHaveBeenCalledOnce());
        expect(mocks.notify.mock.calls[0][0]).toMatchObject({detail: {done}, toast: {variant: 'success'}});
        expect(window.location.search).toBe('');
        expect(shown('profile-sso-notice')).toBe(false);
    });

    it('the toast is HTML: the names in it are escaped', async () => {
        mocks.config = instanceWith('on', '<b>Casa</b>');
        await open(LINKED, '/settings/profile?auth_done=linked');
        await waitFor(() => expect(mocks.notify).toHaveBeenCalledOnce());
        expect(mocks.notify.mock.calls[0][0].toast.message).not.toContain('<b>');
    });

    it('the next round takes the notice away', async () => {
        await open(ONLY_SSO, '/settings/profile?auth_error=OIDC_OTHER_IDENTITY');
        await screen.findByTestId('profile-sso-notice');
        await fireEvent.click(screen.getByTestId('profile-email-sync'));

        await waitFor(() => expect(mocks.leaveFor).toHaveBeenCalledWith(AUTHORIZE));
        expect(mocks.sync).toHaveBeenCalledWith({redirect: '/settings/profile'});
        expect(shown('profile-sso-notice')).toBe(false);
    });
});
