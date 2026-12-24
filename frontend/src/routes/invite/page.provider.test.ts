// @vitest-environment jsdom
/**
 * /invite on an instance with a sign-in provider (release 1.5): the invitation used through the provider, beside the
 * registration form or in its place, and what the page says when the round cannot start. What the page does without a
 * provider is `page.test.ts`'s.
 *
 * Real: the page, `RegisterCard`, `InviteProviderCard`, `oidcErrors.ts`. Replaced: the generated client, the instance
 * configuration, the exit to the provider (`leaveFor`), the frame's decoration.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

const mocks = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    return {instance: reactiveBox<{config: InstanceConfig}>({config: {} as InstanceConfig}), inspect: vi.fn(), register: vi.fn(), start: vi.fn(), leaveFor: vi.fn(), noopComponent: () => {}};
});

vi.mock('$app/navigation', () => ({goto: vi.fn(() => Promise.resolve()), replaceState: vi.fn()}));
vi.mock('$lib/features/auth/addressBar', () => ({replaceAddress: vi.fn(), leaveFor: mocks.leaveFor}));
vi.mock('$lib/api', () => ({
    zodiosApi: {inspect_link_token_api_v1_auth_tokens_inspect_post: mocks.inspect, register_api_v1_auth_register_post: mocks.register, start_with_invite_api_v1_auth_oidc_invite_post: mocks.start},
}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({
    DEFAULT_INSTANCE_CONFIG: {profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false}},
    instanceConfig: {
        get config() {
            return mocks.instance.config;
        },
        loaded: true,
        failed: false,
        load: vi.fn(() => Promise.resolve()),
    },
}));
vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const say = readable((key: string, options?: {values?: Record<string, string>}) => (options?.values ? `${key} [${Object.values(options.values).join(' ')}]` : key));
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: say, t: say};
});
vi.mock('$lib/components/ui/ThemeToggle.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/layout/LanguageSelector.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/layout/HelpMenu.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/ui/AnimatedBackground.svelte', () => ({default: mocks.noopComponent}));

import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import InvitePage from './+page.svelte';

const TOKEN = 'inv-Ab3_xYz09';
const AUTHORIZE = 'https://sso.casa.example/authorize?state=probe';

function instanceWith(password_login: 'on' | 'admins' | 'off', registration_mode = 'invite'): InstanceConfig {
    return {profile: 'selfhosted', accounts: {registration_mode, registration_locked: false, password_login, provider: {label: 'Casa', start_url: 'https://folio.casa.example/api/v1/auth/oidc/start'}}} as InstanceConfig;
}

const refusal = (status: number, detail: unknown): Error => Object.assign(new Error('refused'), {isAxiosError: true, response: {status, data: {detail}}});
const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;

async function open(grants_admin = false): Promise<void> {
    mocks.inspect.mockResolvedValue({status: 'valid', purpose: 'invite', expires_at: '2026-12-31T18:40:00Z', email: 'ada@casa.example', grants_admin});
    window.history.replaceState(null, '', `/invite#token=${TOKEN}`);
    render(InvitePage);
    await waitFor(() => expect(shown('invite-provider') || shown('link-status-message')).toBe(true));
}

beforeEach(() => {
    mocks.instance.config = instanceWith('on');
    mocks.inspect.mockReset();
    mocks.register.mockReset();
    mocks.start.mockReset().mockResolvedValue({authorization_url: AUTHORIZE});
    mocks.leaveFor.mockClear();
});
afterEach(() => {
    cleanup();
    window.history.replaceState(null, '', '/');
});

describe('an invitation where there is a sign-in provider', () => {
    it.each([
        ['on', false, true],
        ['on', true, true],
        ['admins', false, false],
        ['admins', true, true],
        ['off', false, false],
        ['off', true, false],
    ] as const)('%s, administrator %s: the form is there: %s; the provider always', async (mode, admin, form) => {
        mocks.instance.config = instanceWith(mode);
        await open(admin);

        expect({form: shown('register-form'), provider: shown('invite-provider'), email: shown('invite-provider-email'), admin: shown('register-invite-admin-notice')}).toEqual({form, provider: true, email: true, admin});
    });

    it('a closed registration still says so, with a provider too', async () => {
        mocks.instance.config = instanceWith('off', 'disabled');
        mocks.inspect.mockResolvedValue({status: 'valid', purpose: 'invite'});
        window.history.replaceState(null, '', `/invite#token=${TOKEN}`);
        render(InvitePage);

        await waitFor(() => expect(screen.getByTestId('link-status')).toHaveAttribute('data-status', 'closed'));
        expect(shown('invite-provider')).toBe(false);
    });

    it('starts the round with the invitation in the body, then leaves for the provider and stays busy', async () => {
        await open();
        await fireEvent.click(screen.getByTestId('invite-provider'));

        await waitFor(() => expect(mocks.leaveFor).toHaveBeenCalledWith(AUTHORIZE));
        expect(mocks.start).toHaveBeenCalledWith({invite_token: TOKEN});
        expect(screen.getByTestId('invite-provider')).toHaveAttribute('aria-busy', 'true');
    });

    it('is ready again when the browser brings the page back from its memory', async () => {
        await open();
        await fireEvent.click(screen.getByTestId('invite-provider'));
        await waitFor(() => expect(mocks.leaveFor).toHaveBeenCalled());
        await fireEvent(window, Object.assign(new Event('pageshow'), {persisted: true}));

        expect(screen.getByTestId('invite-provider')).not.toHaveAttribute('aria-busy', 'true');
    });

    it.each(['on', 'off'] as const)('%s: a round that cannot start says why, and the invitation stays usable', async (mode) => {
        mocks.instance.config = instanceWith(mode);
        mocks.start.mockRejectedValue(refusal(409, {error_code: 'OIDC_WRONG_ADDRESS', message: '', address: 'https://folio.casa.example'}));
        await open();
        await fireEvent.click(screen.getByTestId('invite-provider'));

        await waitFor(() => expect(screen.getByTestId('round-refused')).toHaveTextContent('auth.oidc.error.wrongAddress.remedy [Casa https://folio.casa.example]'));
        expect(mocks.leaveFor).not.toHaveBeenCalled();
        expect(screen.getByTestId('invite-provider')).not.toHaveAttribute('aria-busy', 'true');
    });

    it('an invitation spent meanwhile is no longer offered', async () => {
        mocks.start.mockRejectedValue(refusal(400, {error_code: 'INVITE_INVALID', message: ''}));
        await open();
        await fireEvent.click(screen.getByTestId('invite-provider'));

        await waitFor(() => expect(screen.getByTestId('link-status')).toHaveAttribute('data-status', 'unknown'));
    });

    it('a password refused because the rule changed says how to go on', async () => {
        mocks.register.mockRejectedValue(refusal(403, {error_code: 'PASSWORD_LOGIN_CLOSED', message: ''}));
        await open();
        for (const [field, value] of [
            ['register-username', 'ada'],
            ['register-password', 'Str0ng!pass'],
            ['register-confirm-password', 'Str0ng!pass'],
        ])
            await fireEvent.input(screen.getByTestId(field), {target: {value}});
        await fireEvent.submit(screen.getByTestId('register-form'));

        await waitFor(() => expect(screen.getByTestId('password-closed')).toHaveTextContent('auth.oidc.passwordClosed.remedy [Casa]'));
    });
});
