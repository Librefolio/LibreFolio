// @vitest-environment jsdom
/**
 * /reset-password when the server offers the second way back in (release 1.5): linking the account to the sign-in
 * provider, beside a new password or in its place. What the page does without that offer is `page.test.ts`'s.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';

const mocks = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    return {instance: reactiveBox<{config: InstanceConfig}>({config: {} as InstanceConfig}), load: vi.fn<() => Promise<void>>(), inspect: vi.fn(), reset: vi.fn(), start: vi.fn(), leaveFor: vi.fn(), noopComponent: () => {}};
});

vi.mock('$app/navigation', () => ({goto: vi.fn(() => Promise.resolve()), replaceState: vi.fn()}));
vi.mock('$lib/features/auth/addressBar', () => ({replaceAddress: vi.fn(), leaveFor: mocks.leaveFor}));
vi.mock('$lib/api', () => ({
    zodiosApi: {inspect_link_token_api_v1_auth_tokens_inspect_post: mocks.inspect, reset_password_with_link_api_v1_auth_password_reset_post: mocks.reset, start_with_reset_link_api_v1_auth_oidc_reset_link_post: mocks.start},
}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({
    DEFAULT_INSTANCE_CONFIG: {profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false}},
    instanceConfig: {
        get config() {
            return mocks.instance.config;
        },
        loaded: true,
        failed: false,
        load: mocks.load,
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
import ResetPasswordPage from './+page.svelte';

const TOKEN = 'rst-Ab3_xYz09';
const AUTHORIZE = 'https://sso.casa.example/authorize?state=probe';
const refusal = (status: number, detail: unknown): Error => Object.assign(new Error('refused'), {isAxiosError: true, response: {status, data: {detail}}});
const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;

async function open(offer: {password_allowed?: boolean; provider_link?: boolean}): Promise<void> {
    mocks.inspect.mockResolvedValue({status: 'valid', purpose: 'password_reset', expires_at: '2026-12-24T15:30:00Z', username: 'carla', ...offer});
    window.history.replaceState(null, '', `/reset-password#token=${TOKEN}`);
    render(ResetPasswordPage);
    await waitFor(() => expect(shown('reset-password-modal')).toBe(true));
}

beforeEach(() => {
    mocks.instance.config = {profile: 'selfhosted', accounts: {registration_mode: 'invite', registration_locked: false, password_login: 'on', provider: {label: 'Casa', start_url: 'https://folio.casa.example/api/v1/auth/oidc/start'}}} as InstanceConfig;
    mocks.load.mockReset().mockResolvedValue(undefined);
    mocks.inspect.mockReset();
    mocks.reset.mockReset();
    mocks.start.mockReset().mockResolvedValue({authorization_url: AUTHORIZE});
    mocks.leaveFor.mockClear();
});
afterEach(() => {
    cleanup();
    window.history.replaceState(null, '', '/');
});

describe('the link of an administrator, on an instance with a provider', () => {
    it('both ways: a new password, or the link to the provider', async () => {
        await open({password_allowed: true, provider_link: true});

        expect(shown('reset-password-form')).toBe(true);
        expect(shown('reset-password-provider')).toBe(true);
        expect(screen.getByTestId('reset-password-ways')).toHaveTextContent('auth.oidc.back.remedyBoth [Casa]');
        expect(screen.getByTestId('reset-password-account')).toHaveTextContent('carla');
    });

    it('an account that may not use a password: the provider alone', async () => {
        await open({password_allowed: false, provider_link: true});

        expect(shown('reset-password-form')).toBe(false);
        expect(shown('reset-password-provider')).toBe(true);
        expect(screen.getByTestId('reset-password-ways')).toHaveTextContent('auth.oidc.back.remedy [Casa]');
        expect(screen.getByTestId('reset-password-account'), 'whose account it is stays said').toHaveTextContent('carla');
    });

    it.each([{}, {password_allowed: true, provider_link: false}])('no offer (%j): the page of before', async (offer) => {
        await open(offer);

        expect(shown('reset-password-form')).toBe(true);
        expect(shown('reset-password-provider')).toBe(false);
        expect(shown('reset-password-ways')).toBe(false);
    });

    it('starts the round with the link in the body and leaves for the provider', async () => {
        await open({password_allowed: true, provider_link: true});
        await fireEvent.click(screen.getByTestId('reset-password-provider'));

        await waitFor(() => expect(mocks.leaveFor).toHaveBeenCalledWith(AUTHORIZE));
        expect(mocks.start).toHaveBeenCalledWith({token: TOKEN});
    });

    it('a round that cannot start says why in place of the ways, and the link stays usable', async () => {
        mocks.start.mockRejectedValue(refusal(503, {error_code: 'OIDC_UNAVAILABLE', message: ''}));
        await open({password_allowed: true, provider_link: true});
        await fireEvent.click(screen.getByTestId('reset-password-provider'));

        await waitFor(() => expect(screen.getByTestId('round-refused')).toHaveTextContent('auth.oidc.error.down.reason [Casa]'));
        expect(shown('reset-password-ways')).toBe(false);
        expect(shown('reset-password-form')).toBe(true);
    });

    it('a link spent meanwhile is no longer offered', async () => {
        mocks.start.mockRejectedValue(refusal(400, {error_code: 'TOKEN_INVALID', message: ''}));
        await open({password_allowed: false, provider_link: true});
        await fireEvent.click(screen.getByTestId('reset-password-provider'));

        await waitFor(() => expect(screen.getByTestId('link-status')).toHaveAttribute('data-status', 'unknown'));
    });

    it('a new password refused because the rule changed says how to go on', async () => {
        mocks.reset.mockRejectedValue(refusal(403, {error_code: 'PASSWORD_LOGIN_CLOSED', message: ''}));
        await open({password_allowed: true, provider_link: true});
        for (const field of ['reset-password-new', 'reset-password-confirm']) await fireEvent.input(screen.getByTestId(field), {target: {value: 'Str0ng!pass'}});
        await fireEvent.submit(screen.getByTestId('reset-password-form'));

        await waitFor(() => expect(screen.getByTestId('password-closed')).toHaveTextContent('auth.oidc.passwordClosed.reason [Casa]'));
    });
});
