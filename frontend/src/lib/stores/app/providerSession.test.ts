// @vitest-environment jsdom
/**
 * Whether the last session of this browser came from the sign-in provider (release 1.5): the login page tells the
 * person whose session ended on its own, and only them, that such a session lasts a day at most.
 *
 * `auth.checkAuth()` learns the origin from `/auth/me`; a 401 leaves the mark, because that is the end the page speaks
 * of; a sign-out the user asked for and a sign-in with a password remove it. A browser that refuses its storage loses
 * the notice and nothing else.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, AxiosHeaders, type InternalAxiosRequestConfig} from 'axios';

const api = vi.hoisted(() => ({login: vi.fn(), logout: vi.fn(), me: vi.fn()}));
vi.mock('$app/environment', () => ({browser: true, dev: true, building: false, version: 'test'}));
vi.mock('$app/navigation', () => ({goto: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {login_api_v1_auth_login_post: api.login, logout_api_v1_auth_logout_post: api.logout, get_me_api_v1_auth_me_get: api.me}}));

import {auth} from './auth';
import {endedProviderSession, rememberSessionOrigin} from './providerSession';

const USER = {id: 7, username: 'carla', email: 'carla@casa.example', is_active: true, is_superuser: false};
const REQUEST = {headers: new AxiosHeaders()} as InternalAxiosRequestConfig;
const refused = (status: number): AxiosError => new AxiosError('refused', AxiosError.ERR_BAD_REQUEST, REQUEST, {}, {status, statusText: '', headers: {}, config: REQUEST, data: {}});

/** jsdom has no storage here: one that holds what it is given. */
function installStorage(): void {
    const held = new Map<string, string>();
    vi.stubGlobal('localStorage', {getItem: (key: string) => held.get(key) ?? null, setItem: (key: string, value: string) => void held.set(key, value), removeItem: (key: string) => void held.delete(key)});
}

beforeEach(() => {
    installStorage();
    auth.reset();
    api.logout.mockReset().mockResolvedValue({message: 'ok'});
    api.login.mockReset().mockResolvedValue({user: USER, user_settings: null});
    api.me.mockReset().mockResolvedValue({user: USER, session_origin: 'provider'});
});
afterEach(() => vi.unstubAllGlobals());

describe('the session that came from the provider', () => {
    it('is remembered from /auth/me, and still is once the server says it is over', async () => {
        expect(endedProviderSession(), 'nothing before').toBe(false);
        expect(await auth.checkAuth()).toBe('authenticated');
        api.me.mockRejectedValue(refused(401));
        expect(await auth.checkAuth()).toBe('unauthenticated');

        expect(endedProviderSession()).toBe(true);
    });

    it('is not remembered for a session that began with a password, or that names no origin', async () => {
        await auth.checkAuth();
        api.me.mockResolvedValue({user: USER, session_origin: 'password'});
        await auth.checkAuth();
        expect(endedProviderSession()).toBe(false);

        rememberSessionOrigin('provider');
        api.me.mockResolvedValue({user: USER});
        await auth.checkAuth();
        expect(endedProviderSession()).toBe(false);
    });

    it('is forgotten by a sign-out the user asked for, also when the session was already over', async () => {
        await auth.checkAuth();
        expect(await auth.logout()).toBe(true);
        expect(endedProviderSession()).toBe(false);

        rememberSessionOrigin('provider');
        api.logout.mockRejectedValue(refused(401));
        expect(await auth.logout()).toBe(true);
        expect(endedProviderSession()).toBe(false);
    });

    it('stays while a sign-out failed: the session is still there', async () => {
        await auth.checkAuth();
        api.logout.mockRejectedValue(refused(500));
        expect(await auth.logout()).toBe(false);

        expect(endedProviderSession()).toBe(true);
    });

    it('is forgotten by a sign-in with a password', async () => {
        rememberSessionOrigin('provider');
        expect(await auth.login('carla', 'Hooks-Pass-2026')).toBe(true);

        expect(endedProviderSession()).toBe(false);
    });

    it('costs nothing but the notice when the browser refuses its storage', async () => {
        const refuse = (): never => {
            throw new DOMException('refused by the test', 'SecurityError');
        };
        vi.stubGlobal('localStorage', {getItem: refuse, setItem: refuse, removeItem: refuse});

        expect(await auth.checkAuth()).toBe('authenticated');
        expect(endedProviderSession()).toBe(false);
        expect(await auth.logout()).toBe(true);
    });
});
