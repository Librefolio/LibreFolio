import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, AxiosHeaders, isAxiosError, type InternalAxiosRequestConfig} from 'axios';
import {get} from 'svelte/store';
import {debug} from '$lib/debug';
import {axiosFailure} from '$test/consoleSecrets';
import type {SupportedLocale} from '$lib/i18n';
import type {AuthError, AuthErrorKey} from '$lib/types';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';

const loginApi = vi.hoisted(() => vi.fn());
const logoutApi = vi.hoisted(() => vi.fn());
const meApi = vi.hoisted(() => vi.fn());
/** What `$app/environment` exports: `browser` is off but where a case turns it on (the logout navigates only there). */
const environment = vi.hoisted(() => ({browser: false}));
const goto = vi.hoisted(() => vi.fn());
const notify = vi.hoisted(() => vi.fn());

vi.mock('$app/environment', () => environment);
vi.mock('$app/navigation', () => ({goto}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify}));
// The identity translator: a message the store words itself comes through as its catalogue key.
vi.mock('$lib/i18n', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const identity = readable((key: string) => key);
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: identity, t: identity};
});
vi.mock('$lib/api', () => ({
    zodiosApi: {
        login_api_v1_auth_login_post: loginApi,
        logout_api_v1_auth_logout_post: logoutApi,
        get_me_api_v1_auth_me_get: meApi,
    },
}));
vi.mock('$lib/debug', () => ({
    debug: {
        log: vi.fn(),
        warn: vi.fn(),
        error: vi.fn(),
        info: vi.fn(),
    },
}));
vi.mock('$lib/stores/app/language', () => ({
    currentLanguage: {set: vi.fn()},
}));
vi.mock('$lib/stores/app/settings', () => ({
    userSettings: {setDirect: vi.fn()},
}));
vi.mock('$lib/stores/app/donationPopupStore.svelte', () => ({
    donationPopup: {trigger: vi.fn()},
}));

import {auth, authError, getAuthState} from './auth';
import * as authModule from './auth';
import {getClientSessionGeneration, getClientSessionUserId, registerClientSessionReset} from './clientSession';

function user(id: number, username: string) {
    return {
        id,
        username,
        email: `${username}@example.com`,
        is_admin: false,
        is_active: true,
        created_at: '2026-01-01T00:00:00Z',
    };
}

/** The config axios attaches to every error it raises. */
const REQUEST = {headers: new AxiosHeaders()} as InternalAxiosRequestConfig;

/** The server answered with this status (and this body): axios rejects with the response attached. */
function httpError(status: number, data: unknown = {detail: 'stub'}): AxiosError {
    return new AxiosError(`Request failed with status code ${status}`, status < 500 ? AxiosError.ERR_BAD_REQUEST : AxiosError.ERR_BAD_RESPONSE, REQUEST, {}, {status, statusText: '', headers: {}, config: REQUEST, data});
}

/** A signed-in store with an open client session, reached through `login()`. */
async function signIn(id: number, username: string): Promise<void> {
    loginApi.mockResolvedValueOnce({user: user(id, username), user_settings: null, show_donation_popup: false});
    expect(await auth.login(username, 'password'), 'premise: the sign-in succeeds').toBe(true);
    expect(getAuthState().user?.id, 'premise: the store holds the signed-in user').toBe(id);
    expect(getClientSessionUserId(), 'premise: the sign-in opened a client session').toBe(String(id));
}

describe('auth operation ordering', () => {
    beforeEach(() => {
        auth.reset();
        loginApi.mockReset();
        logoutApi.mockReset();
        meApi.mockReset();
    });

    it('ignores a stale checkAuth response that resolves after login', async () => {
        let resolveCheck: (value: unknown) => void = () => undefined;
        meApi.mockImplementationOnce(
            () =>
                new Promise((resolve) => {
                    resolveCheck = resolve;
                }),
        );
        loginApi.mockResolvedValueOnce({
            user: user(2, 'new-user'),
            user_settings: null,
            show_donation_popup: false,
        });

        const staleCheck = auth.checkAuth();
        expect(await auth.login('new-user', 'password')).toBe(true);

        resolveCheck({user: user(1, 'old-user')});
        expect(await staleCheck).toBe('superseded');
        expect(getAuthState().user?.id).toBe(2);
    });
});

/**
 * checkAuth — only a 401 signs the user out (K, step 19).
 *
 * `checkAuth()` used to answer a boolean, and every failure of `GET /auth/me` was a sign-out: the user
 * and the client session were cleared and the store marked initialized, so the `(app)` layout's reactive
 * redirect sent the user to the login. A server that was slow, down or answering 5xx therefore logged
 * the user out of the page they were on. The approved contract answers one of four outcomes:
 *   - `authenticated`   — a 200: the user is set and the store initialized, as before;
 *   - `unauthenticated` — **only** an HTTP 401: user `null`, store initialized, client session reset, as before;
 *   - `unreachable`     — anything else (5xx, no response, the axios timeout, a failure that is not an
 *     HTTP answer at all): user, client session and `isInitialized` stay exactly as they were, so a
 *     signed-in store keeps its user and a cold one stays uninitialized; only `isLoading` goes back to false;
 *   - `superseded`      — the answer arrived after a newer auth operation, which owns the state.
 *
 * Rejections are built as the errors axios raises (`AxiosError`, with a `response` only when the server
 * answered), so the store's `isAxiosError` sees what it sees in production. A signed-in store is reached
 * through `login()`, whose contract does not change, so the warm-up can never be what turns a case red.
 * In the `unreachable` cases the state is asserted before the outcome: there the state is what changes
 * for the user (today it is a sign-out), and the outcome is only how the layout learns about it. In the
 * other cases the state is today's, and the outcome is what changes.
 */
describe('checkAuth — only a 401 signs the user out', () => {
    /** Nothing came back: axios rejects without a response. */
    function networkError(): AxiosError {
        return new AxiosError('Network Error', AxiosError.ERR_NETWORK, REQUEST, {});
    }

    /** The client gave up waiting (the shared axios instance times out at 30 s): no response either. */
    function timeoutError(): AxiosError {
        return new AxiosError('timeout of 30000ms exceeded', AxiosError.ECONNABORTED, REQUEST, {});
    }

    /** Every failure of `GET /auth/me` that is not a 401, as [label, error]. */
    const NOT_A_401: [string, () => unknown][] = [
        ['a 500', () => httpError(500)],
        ['a 503', () => httpError(503)],
        ['a network error (no response)', networkError],
        ['an axios timeout (ECONNABORTED)', timeoutError],
        ['a failure that is not an HTTP answer', () => new Error('the response did not match the schema')],
    ];

    beforeEach(() => {
        auth.reset();
        loginApi.mockReset();
        logoutApi.mockReset();
        meApi.mockReset();
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it('premise: the fixtures are the errors axios raises — a response only when the server answered', () => {
        expect(isAxiosError(httpError(401))).toBe(true);
        expect(httpError(401).response?.status).toBe(401);
        expect(isAxiosError(networkError())).toBe(true);
        expect(networkError().response).toBeUndefined();
        expect(isAxiosError(timeoutError())).toBe(true);
        expect(timeoutError().code).toBe('ECONNABORTED');
        expect(timeoutError().response).toBeUndefined();
    });

    it('200 → authenticated: the user is set and the store initialized', async () => {
        meApi.mockResolvedValueOnce({user: user(1, 'alice')});

        const outcome = await auth.checkAuth();

        expect(outcome).toBe('authenticated');
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(getAuthState().user?.id).toBe(1);
        expect(getClientSessionUserId()).toBe('1');
    });

    it('a slow 200 is still authenticated: the store keeps no clock of its own (the 5 s panel is the layout’s)', async () => {
        vi.useFakeTimers();
        let answer: (value: unknown) => void = () => undefined;
        meApi.mockImplementationOnce(
            () =>
                new Promise((resolve) => {
                    answer = resolve;
                }),
        );

        const check = auth.checkAuth();
        await vi.advanceTimersByTimeAsync(6_000);

        expect(getAuthState(), 'nothing is decided while the answer is on its way').toMatchObject({user: null, isLoading: true, isInitialized: false});

        answer({user: user(1, 'alice')});

        expect(await check).toBe('authenticated');
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(getAuthState().user?.id).toBe(1);
    });

    it('401 at app start → unauthenticated: the store is initialized without a user', async () => {
        meApi.mockRejectedValueOnce(httpError(401));

        const outcome = await auth.checkAuth();

        expect(outcome).toBe('unauthenticated');
        expect(getAuthState()).toMatchObject({user: null, isInitialized: true, isLoading: false});
        expect(getClientSessionUserId()).toBeNull();
    });

    it('401 on a signed-in store → unauthenticated: the user and the client session are cleared', async () => {
        await signIn(1, 'alice');
        meApi.mockRejectedValueOnce(httpError(401));

        const outcome = await auth.checkAuth();

        expect(outcome).toBe('unauthenticated');
        expect(getAuthState()).toMatchObject({user: null, isInitialized: true, isLoading: false});
        expect(getClientSessionUserId(), 'a 401 ends the client session').toBeNull();
    });

    it.each(NOT_A_401)('%s at app start → unreachable: the store stays uninitialized, so nothing reads it as signed out', async (_label, failure) => {
        meApi.mockRejectedValueOnce(failure());

        const outcome = await auth.checkAuth();

        expect(getAuthState().isInitialized, 'an unanswered check must leave a cold store uninitialized: initialized-and-signed-out is what sends the layout to the login').toBe(false);
        expect(getAuthState()).toMatchObject({user: null, isLoading: false});
        expect(getClientSessionUserId()).toBeNull();
        expect(outcome).toBe('unreachable');
    });

    it.each(NOT_A_401)('%s on a signed-in store → unreachable: the user and the client session stay', async (_label, failure) => {
        await signIn(1, 'alice');
        meApi.mockRejectedValueOnce(failure());

        const outcome = await auth.checkAuth();

        expect(getAuthState().user?.id, 'an unanswered check is not a sign-out: the signed-in user stays').toBe(1);
        expect(getClientSessionUserId(), 'an unanswered check is not a sign-out: the client session stays').toBe('1');
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(outcome).toBe('unreachable');
    });

    it('a 401 overtaken by a newer sign-in → superseded: the user who just signed in stays signed in', async () => {
        let fail: (reason: unknown) => void = () => undefined;
        meApi.mockImplementationOnce(
            () =>
                new Promise((_resolve, reject) => {
                    fail = reject;
                }),
        );

        const staleCheck = auth.checkAuth();
        await signIn(2, 'new-user');
        fail(httpError(401));

        expect(await staleCheck).toBe('superseded');
        expect(getAuthState().user?.id).toBe(2);
        expect(getAuthState().isInitialized).toBe(true);
        expect(getClientSessionUserId(), 'the stale 401 must not end the new session').toBe('2');
    });
});

describe('login — the password stays out of the debug log', () => {
    // A debug build prints what `login()` hands to `debug`: an Axios error carries the request's body, and a 422 may
    // repeat the value it refused. Invented values only.
    const secret = 'invented-login-secret';

    it('a refused login logs its status, never the error or the answer', async () => {
        auth.reset();
        const logs = Object.values(vi.mocked(debug));
        logs.forEach((log) => log.mockClear());
        loginApi.mockReset();
        loginApi.mockRejectedValueOnce(axiosFailure(422, {detail: [{loc: ['body', 'password'], input: secret}]}, JSON.stringify({username: 'someone', password: secret})));

        expect(await auth.login('someone', secret)).toBe(false);

        const written = JSON.stringify(logs.flatMap((log) => log.mock.calls));
        expect(written, 'premise: the failure still leaves its status').toContain('422');
        expect(written).not.toContain(secret);
    });
});

/**
 * isSignOutRequested — a sign-out the user asked for is not a session that ended (K, step 19).
 *
 * The `(app)` layout's reactive redirect now sends a store that turns initialized and signed out to
 * `loginUrl(path + query)`, so that a session ending on a 401 brings the user back to the page that was
 * open. `auth.logout()` flips the store the same way, before its own `goto('/')`, and the reactive redirect
 * acted first: a deliberate sign-out landed on `/?redirect=%2Fdashboard` (`e2e/auth.spec.ts`: `logout returns
 * to login page`, 3a, 3b), and the next person to sign in would have landed on the previous user's page.
 * The approved contract: `auth.ts` exports `isSignOutRequested(): boolean`, which the layout reads to tell
 * the two apart —
 *   - `true` from the moment `auth.logout()` is called, so it is already set when the store flips;
 *   - `false` again after the next successful `auth.login()`, or a `checkAuth()` that answers `authenticated`;
 *   - never set by a `checkAuth()` 401: that sign-out was not requested, and it keeps the page;
 *   - cleared by `auth.reset()`.
 * The export is read through the module namespace: while it does not exist, each case fails on a message
 * naming it, instead of the whole file failing to import.
 */
describe('isSignOutRequested — a sign-out the user asked for is not a session that ended', () => {
    /** `isSignOutRequested()` of this instance of `auth.ts`: a missing export fails the case here, on this message. */
    function signOutRequested(module: typeof authModule = authModule): boolean {
        expect(module.isSignOutRequested, 'auth.ts exports isSignOutRequested(): boolean').toBeTypeOf('function');
        return module.isSignOutRequested();
    }

    /** `auth.logout()` with a server that answers it (`browser` is false here: the store navigates nowhere). */
    async function signOut(): Promise<void> {
        logoutApi.mockResolvedValueOnce(undefined);
        await auth.logout();
        expect(getAuthState(), 'premise: the logout left the store initialized and signed out').toMatchObject({user: null, isInitialized: true, isLoading: false});
    }

    beforeEach(() => {
        auth.reset();
        loginApi.mockReset();
        logoutApi.mockReset();
        meApi.mockReset();
    });

    it('false before anything happened: a freshly loaded store has not been asked to sign out', async () => {
        // A fresh instance of the module, so that this is its initial value and not the one `auth.reset()` leaves.
        vi.resetModules();
        const fresh = await import('./auth');

        expect(signOutRequested(fresh)).toBe(false);
    });

    it('auth.logout() → true from the moment it is called, so it is already set when the store flips to signed out', async () => {
        await signIn(1, 'alice');
        expect(signOutRequested(), 'premise: a signed-in user has not asked to sign out').toBe(false);
        let answerLogout: (value: unknown) => void = () => undefined;
        logoutApi.mockImplementationOnce(
            () =>
                new Promise((resolve) => {
                    answerLogout = resolve;
                }),
        );
        // What the layout's reactive redirect reads: the flag at the moment the store turns initialized and signed out.
        const readAtFlip: boolean[] = [];
        const unsubscribe = auth.subscribe((state) => {
            if (state.isInitialized && state.user === null) readAtFlip.push(signOutRequested());
        });

        try {
            const loggingOut = auth.logout();
            expect(signOutRequested(), 'requested as soon as logout() is called, while the server is still answering').toBe(true);
            answerLogout(undefined);
            await loggingOut;
        } finally {
            unsubscribe();
        }

        expect(getAuthState(), 'premise: the logout flipped the store to initialized and signed out').toMatchObject({user: null, isInitialized: true});
        expect(readAtFlip, 'whoever reacts to the flip reads a requested sign-out').toEqual([true]);
        expect(signOutRequested(), 'and it stays requested once the logout is done').toBe(true);
    });

    it('a successful auth.login() after a logout → false: whoever signs in next starts afresh', async () => {
        await signIn(1, 'alice');
        await signOut();
        expect(signOutRequested(), 'premise: the logout is a requested sign-out').toBe(true);

        await signIn(2, 'bob');

        expect(signOutRequested(), 'a successful sign-in ends the requested sign-out').toBe(false);
    });

    it('a checkAuth() 200 after a logout → false: the session is authenticated again', async () => {
        await signIn(1, 'alice');
        await signOut();
        expect(signOutRequested(), 'premise: the logout is a requested sign-out').toBe(true);
        meApi.mockResolvedValueOnce({user: user(2, 'bob')});

        expect(await auth.checkAuth(), 'premise: the check answers authenticated').toBe('authenticated');

        expect(signOutRequested(), 'an authenticated check ends the requested sign-out').toBe(false);
    });

    it('a checkAuth() 401 after a login → still false: a session that ended is not a sign-out the user asked for', async () => {
        await signIn(1, 'alice');
        expect(signOutRequested(), 'premise: a signed-in user has not asked to sign out').toBe(false);
        meApi.mockRejectedValueOnce(httpError(401));

        expect(await auth.checkAuth(), 'premise: the check answers unauthenticated').toBe('unauthenticated');
        expect(getAuthState(), 'premise: the 401 flipped the store to initialized and signed out').toMatchObject({user: null, isInitialized: true});

        expect(signOutRequested(), 'a 401 does not request a sign-out: the layout must keep the page for the login').toBe(false);
    });

    it('auth.reset() → false', async () => {
        await signIn(1, 'alice');
        await signOut();
        expect(signOutRequested(), 'premise: the logout is a requested sign-out').toBe(true);

        auth.reset();

        expect(signOutRequested(), 'a reset clears the requested sign-out').toBe(false);
    });
});

/**
 * Login errors — a catalogue key for every failure, never the transport's words (O, step 21, finding 5;
 * backlog 38, item O-15; plan A3).
 *
 * `auth.login()` stored an English sentence in `state.error` and `LoginCard` printed it as it was: the
 * sign-in error read English in every language. Step 21 turned the known failures into catalogue keys the
 * card translates when it draws, so the error also follows a language change, but it kept the axios
 * `error.message` verbatim for any other axios error: a server that was down still greeted an Italian user
 * with "Network Error", and a 500 with "Request failed with status code 500" (O-15, «Errori di rete al
 * login in inglese»). The approved contract (plan A3): `AuthState.error` is an `AuthError` (`$lib/types`),
 * now `{key: AuthErrorKey}` and nothing else — the `{message}` variant is gone, as nothing produces it any
 * more — and the key follows the failure:
 *   - an HTTP 401 → `auth.invalidCredentials`, whatever the body says. The server answers an unknown
 *     user and a wrong password with "Invalid credentials" but a disabled account with "Account is
 *     disabled" (`api/v1/auth.py`): one message for all of them keeps a stranger from learning which
 *     accounts exist (`community/faq.en.md`);
 *     (Plan 36 takes the disabled account out of the 401: after a wrong password the server answers it
 *     "Invalid credentials" like the others, and only the right password learns that it is disabled, as a
 *     403 carrying `ACCOUNT_DISABLED` — the cases at the end of this block. A 401 body naming a disabled
 *     account is legacy, and still the generic key.)
 *   - an HTTP 422 → `auth.invalidInput`;
 *   - no answer at all — an axios error without a response: `ERR_NETWORK`, the client's own timeout
 *     (`ECONNABORTED`), `ETIMEDOUT` — or a 502, 503 or 504, a gateway saying that the server behind it is
 *     down or too slow → `auth.loginServerUnreachable`. Not `auth.serverUnreachable`: that one is the
 *     {title, body} pair of the session check, telling a signed-in user "you have not been signed out",
 *     which a login cannot say;
 *   - a 429 → `auth.tooManyAttempts`: a throttling proxy today, the server's own limit later (§4.11; A8
 *     adds it);
 *   - any other 5xx (500, 501, 505, …) → `auth.loginServerError`: the server did answer, with an error of
 *     its own, and that is not "unreachable";
 *   - any other status (400, a 403 without the code, 404, 405, 409, 413, …) → `auth.loginFailed`;
 *   - a failure that is not an axios error → `auth.loginFailed`: its own message (a response that did
 *     not match the schema, a bug) is no sentence for a user;
 *   - `null` from the moment a new login starts, after a successful login, after `auth.clearError()`.
 *
 * Read through `authError`, the derived store the card subscribes to. Every failure is built as the error
 * axios raises (`httpError` above: a response only when the server answered). The 401, 422,
 * `ACCOUNT_DISABLED`, not-axios and lifecycle cases are green today on purpose: they pin what A3 keeps.
 */
describe('login errors — a catalogue key for every failure, never the transport’s words', () => {
    const keyed = (key: AuthErrorKey): AuthError => ({key});

    /** Plan 36 (§2.5): the body of the 403 that only the right password on a disabled account meets. */
    const ACCOUNT_DISABLED = {detail: {error_code: 'ACCOUNT_DISABLED', message: 'Account is disabled'}};

    /** Every 401 the sign-in can meet, as [label, response body]: the body never reaches the user. */
    const UNAUTHORIZED: [string, unknown][] = [
        ['an unknown user or a wrong password ("Invalid credentials")', {detail: 'Invalid credentials'}],
        ['a legacy 401 body naming a disabled account ("Account is disabled")', {detail: 'Account is disabled'}],
        ['a body with no detail', {}],
        ['a body that is not JSON', 'Unauthorized'],
        // Plan 36: the code belongs to the 403; on a 401 the status decides, whatever the body carries.
        ['a body carrying the ACCOUNT_DISABLED code of the 403', ACCOUNT_DISABLED],
    ];

    /** Nothing came back: axios rejects without a response, with one of these codes. */
    const NO_ANSWER: [string, () => AxiosError][] = [
        ['a network error (ERR_NETWORK, no response)', () => new AxiosError('Network Error', AxiosError.ERR_NETWORK, REQUEST, {})],
        ['the client’s own timeout (ECONNABORTED, no response)', () => new AxiosError('timeout of 30000ms exceeded', AxiosError.ECONNABORTED, REQUEST, {})],
        ['a timeout reported as ETIMEDOUT (no response)', () => new AxiosError('timeout of 30000ms exceeded', AxiosError.ETIMEDOUT, REQUEST, {})],
    ];

    /** Every failure the user is told as "the server is not responding", as [label, error]. */
    const UNREACHABLE: [string, () => AxiosError][] = [
        ...NO_ANSWER,
        ['a 502 from the gateway in front of the server', () => httpError(502, '<html>502 Bad Gateway</html>')],
        ['a 503', () => httpError(503)],
        ['a 504 from the gateway in front of the server', () => httpError(504, '<html>504 Gateway Time-out</html>')],
    ];

    /** A 429, from a throttling proxy or from the server's own limit. */
    const TOO_MANY_ATTEMPTS: [string, () => AxiosError][] = [
        ['a 429 from a throttling proxy', () => httpError(429, '<html>Too Many Requests</html>')],
        ['a 429 from the server, with a JSON detail', () => httpError(429, {detail: 'Too many login attempts'})],
    ];

    /** Every 5xx that is not a gateway's: the server answered, with an error of its own. */
    const SERVER_ERROR: [string, () => AxiosError][] = [
        ['a 500', () => httpError(500)],
        ['a 501', () => httpError(501)],
        ['a 505', () => httpError(505)],
        ['a 507', () => httpError(507)],
        ['a 511', () => httpError(511)],
        ['a 599, the top of the 5xx class', () => httpError(599)],
    ];

    /** Every other status but the 403s, which have a section of their own below, as [label, error]. */
    const OTHER_STATUS: [string, () => AxiosError][] = [
        ['a 400', () => httpError(400)],
        ['a 404', () => httpError(404)],
        ['a 405', () => httpError(405)],
        ['a 409', () => httpError(409)],
        ['a 413', () => httpError(413, '<html>413 Request Entity Too Large</html>')],
    ];

    /** Failures that are not axios errors, as [label, thrown value]. */
    const NOT_AXIOS: [string, () => unknown][] = [
        ['an Error with a technical message', () => new Error('the response did not match the schema')],
        ['a thrown value that is not an Error', () => 'boom'],
    ];

    /** `auth.login()` against a server that fails it with `failure`; answers what `authError` holds afterwards. */
    async function failedSignIn(failure: unknown): Promise<unknown> {
        loginApi.mockRejectedValueOnce(failure);
        expect(await auth.login('alice', 'wrong-password'), 'premise: the sign-in fails').toBe(false);
        return get(authError);
    }

    beforeEach(() => {
        auth.reset();
        loginApi.mockReset();
        logoutApi.mockReset();
        meApi.mockReset();
    });

    it('premise: every fixture is an axios error with the status it names, or with no response where nothing answered, and the others are not axios errors', () => {
        for (const [label, body] of UNAUTHORIZED) expect(httpError(401, body).response, label).toMatchObject({status: 401, data: body});
        for (const [label, make] of NO_ANSWER) {
            const failure = make();
            expect(isAxiosError(failure), label).toBe(true);
            expect(failure.response, `${label}: nothing answered`).toBeUndefined();
        }
        for (const [label, make] of [...UNREACHABLE, ...TOO_MANY_ATTEMPTS, ...SERVER_ERROR, ...OTHER_STATUS]) {
            const failure = make();
            expect(isAxiosError(failure), label).toBe(true);
            const status = failure.response?.status;
            expect(status === undefined || label.includes(String(status)), `${label}: the fixture answers the status its label names (${status})`).toBe(true);
        }
        for (const [label, make] of NOT_AXIOS) expect(isAxiosError(make()), label).toBe(false);
    });

    it.each(UNAUTHORIZED)('a 401 for %s → {key: auth.invalidCredentials}', async (_label, body) => {
        expect(await failedSignIn(httpError(401, body)), 'every 401 is the same catalogue key, whatever the body says: the error must not reveal whether the account exists').toEqual(keyed('auth.invalidCredentials'));
    });

    it('a 422 → {key: auth.invalidInput}', async () => {
        const failure = httpError(422, {detail: [{loc: ['body', 'username'], msg: 'Field required', type: 'missing'}]});

        expect(await failedSignIn(failure), 'a 422 is the invalid-input catalogue key').toEqual(keyed('auth.invalidInput'));
    });

    it.each(UNREACHABLE)('%s → {key: auth.loginServerUnreachable}, never the axios message', async (_label, make) => {
        expect(await failedSignIn(make()), 'no answer, or a gateway saying the server behind it is down or too slow: the server is not responding, in the language of the page').toEqual(keyed('auth.loginServerUnreachable'));
    });

    it.each(TOO_MANY_ATTEMPTS)('%s → {key: auth.tooManyAttempts}, never the axios message', async (_label, make) => {
        expect(await failedSignIn(make()), 'a 429 asks the user to wait, whoever sent it').toEqual(keyed('auth.tooManyAttempts'));
    });

    it.each(SERVER_ERROR)('%s → {key: auth.loginServerError}, never the axios message', async (_label, make) => {
        expect(await failedSignIn(make()), 'a 5xx that is not a gateway’s is the server’s own error, not an unreachable server').toEqual(keyed('auth.loginServerError'));
    });

    it.each(OTHER_STATUS)('%s → {key: auth.loginFailed}, never the axios message', async (_label, make) => {
        expect(await failedSignIn(make()), 'any other status is the login-failed catalogue key').toEqual(keyed('auth.loginFailed'));
    });

    it.each(NOT_AXIOS)('%s → {key: auth.loginFailed}, never its own message', async (_label, make) => {
        expect(await failedSignIn(make()), 'a failure that is not an axios error is the login-failed catalogue key').toEqual(keyed('auth.loginFailed'));
    });

    it('a new login clears the error from the moment it starts, and a successful one leaves none', async () => {
        expect(await failedSignIn(httpError(401)), 'premise: the failed sign-in left an error').not.toBeNull();
        let answer: (value: unknown) => void = () => undefined;
        loginApi.mockImplementationOnce(
            () =>
                new Promise((resolve) => {
                    answer = resolve;
                }),
        );

        const signingIn = auth.login('alice', 'password');

        expect(get(authError), 'a sign-in in flight shows no error').toBeNull();
        answer({user: user(1, 'alice'), user_settings: null, show_donation_popup: false});
        expect(await signingIn, 'premise: the second sign-in succeeds').toBe(true);
        expect(get(authError), 'a successful sign-in leaves no error').toBeNull();
    });

    it('auth.clearError() → null', async () => {
        expect(await failedSignIn(httpError(422)), 'premise: the failed sign-in left an error').not.toBeNull();

        auth.clearError();

        expect(get(authError), 'clearError() takes the error away').toBeNull();
    });

    /*
     * A disabled account, told only to whoever knows its password (plan 36, §2.5). The server used to answer a
     * disabled account "Account is disabled" before checking the password, so anyone could learn that it exists.
     * It now checks the password first: a wrong one is the 401 above, whatever the account, and only the right one
     * meets the disabled state, as a 403 whose `detail` carries `error_code: 'ACCOUNT_DISABLED'` (the `error_code`
     * convention of `api/v1/assets/crud.py`). The axios interceptor reacts to a 401 alone (`zodios-client.ts`), so the
     * 403 reaches this catch untouched. The code decides: a 403 without it is "any other status", the login-failed
     * key (plan A3), and never the transport's words.
     */

    /** Every 403 that does not carry the ACCOUNT_DISABLED code, as [label, response body]. */
    const FORBIDDEN_OTHERWISE: [string, unknown][] = [
        ['a plain "Forbidden" detail', {detail: 'Forbidden'}],
        ['another error code', {detail: {error_code: 'OTHER'}}],
        ['the message without the code', {detail: {message: 'Account is disabled'}}],
        ['a body with no detail', {}],
        ['a proxy page that is not JSON', '<html>403 Forbidden</html>'],
    ];

    it.each([
        ['the contract body, code and message', ACCOUNT_DISABLED],
        ['the code alone', {detail: {error_code: 'ACCOUNT_DISABLED'}}],
    ])('a 403 carrying ACCOUNT_DISABLED (%s) → {key: auth.accountDisabled}', async (_label, body) => {
        expect(await failedSignIn(httpError(403, body)), 'the right password on a disabled account is told so, as a catalogue key the card translates').toEqual(keyed('auth.accountDisabled'));
    });

    it.each(FORBIDDEN_OTHERWISE)('a 403 with %s → {key: auth.loginFailed}, like any other status', async (_label, body) => {
        expect(await failedSignIn(httpError(403, body)), 'only the ACCOUNT_DISABLED code names a disabled account; any other 403 is the login-failed key, never the transport’s words').toEqual(keyed('auth.loginFailed'));
    });
});

/**
 * The login error keys — a sentence in all four catalogues (O, step 21, finding 5; plan 36; plan A3, O-15).
 *
 * The card draws every error through the translator, and a key a catalogue lacks is drawn as the key itself
 * in that language: each key the store emits needs a sentence in en, it, fr and es. The English sentences of
 * the first three rows stay the ones the store composed until step 21 — the FAQ quotes "Invalid username or
 * password" (`community/faq.en.md`) — so nothing changes for an English reader. The other rows are keys that
 * came later, and pin the sentence their plan chose: `auth.accountDisabled` (plan 36, the one
 * `community/faq.en.md` points a disabled account to), and the three of plan A3 for O-15 — a server that does
 * not answer, a server that answers with its own error, too many attempts. The Italian, French and Spanish
 * wordings are the translator's: only their presence is asserted.
 *
 * `ENGLISH` is a `Record<AuthErrorKey, string>`: a key added to the union without a row here fails `front
 * check`, and with it the claim that these cases cover every key the store can emit.
 */
describe('login error keys — a sentence in all four catalogues', () => {
    const ENGLISH: Record<AuthErrorKey, string> = {
        'auth.invalidCredentials': 'Invalid username or password',
        'auth.invalidInput': 'Invalid input',
        'auth.loginFailed': 'Login failed',
        'auth.accountDisabled': 'This account is disabled: ask an administrator to enable it again.',
        'auth.loginServerUnreachable': 'The server is not responding: check your connection and try again in a moment.',
        'auth.loginServerError': 'The server ran into an error: try again in a moment, and if it happens again, tell an administrator.',
        'auth.tooManyAttempts': 'Too many login attempts: wait a few minutes and try again.',
        // Workstream E: an account waiting for its email verification (the sign-in card shows «send the link again»)
        'email.verification.loginRequired': 'Your email address is not verified yet: open the link in the activation email, or ask for a new one below.',
    };
    const CATALOGUES: Record<SupportedLocale, unknown> = {en, it: itCatalogue, fr, es};

    /** The leaf behind a dotted key, read from the catalogue file itself. */
    function leaf(catalogue: unknown, key: string): unknown {
        return key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);
    }

    it.each(Object.keys(ENGLISH))('%s is a sentence in en, it, fr and es', (key) => {
        const missing = Object.entries(CATALOGUES)
            .filter(([, catalogue]) => {
                const sentence = leaf(catalogue, key);
                return typeof sentence !== 'string' || sentence.trim() === '';
            })
            .map(([locale]) => locale);

        expect(missing, `${key} is a sentence in every catalogue: a key one of them lacks is drawn as the key itself in that language`).toEqual([]);
    });

    it.each(Object.entries(ENGLISH))('%s is worded in English as "%s"', (key, english) => {
        expect(leaf(en, key), `the English catalogue words ${key} as pinned here: the sentences the store composed stay as they were, for an English reader and for the docs that quote them, and the newer keys keep the sentence their plan chose`).toBe(english);
    });
});

/**
 * logout — only the server ends the session.
 *
 * The session cookie is HttpOnly and only the answer to `POST /auth/logout` removes it. `auth.logout()` swallowed a
 * failed call and showed the login page while the session was still valid, so the login page's own check put the user
 * straight back in. The contract: `logout(options?: {accountDeleted?: boolean}): Promise<boolean>`.
 *   - the server answers OK, or 401 (there is no session to end) → `true`: signed out, client session cleared,
 *     `goto('/')` in the browser, no toast;
 *   - anything else (nothing answered, the client's timeout, a 5xx, a 423, another 4xx, a failure that is not an axios
 *     error) → `false`: the user, the client session, the caches and the page stay as they were, `isLoading` and
 *     `isSignOutRequested()` go back to false (so a later 401 keeps the page to come back to), and one `notify()` says
 *     so: `auth.logout.failed` with an error toast;
 *   - `{accountDeleted: true}` → the account is gone, so it always signs out, without a toast;
 *   - a logout overtaken by a newer auth operation → `false`, and it touches nothing: no toast, and the flag is the
 *     newer operation's.
 */
describe('logout — only the server ends the session', () => {
    function noAnswer(message: string, code: string): () => AxiosError {
        return () => new AxiosError(message, code, REQUEST, {});
    }

    const NETWORK_DOWN = noAnswer('Network Error', AxiosError.ERR_NETWORK);

    /** Every failure that leaves the session alive on the server, as [label, error]. */
    const NOT_SIGNED_OUT: [string, () => unknown][] = [
        ['a network error (no response)', NETWORK_DOWN],
        ['an axios timeout (ECONNABORTED, no response)', noAnswer('timeout of 30000ms exceeded', AxiosError.ECONNABORTED)],
        ['a 500', () => httpError(500)],
        ['a 503', () => httpError(503)],
        ['a 423', () => httpError(423, {detail: {code: 'instance_awaiting_restore'}})],
        ['a 400', () => httpError(400)],
        ['a 403', () => httpError(403)],
        ['a 429', () => httpError(429)],
        ['a failure that is not an axios error', () => new Error('the response did not match the schema')],
    ];

    /** The answers after which the server holds no session: a success and a 401, as [label, arrange]. */
    const SIGNED_OUT: [string, () => void][] = [
        ['the server answers OK', () => logoutApi.mockResolvedValueOnce({message: 'Logged out successfully'})],
        ['the server answers 401: there is no session to end', () => logoutApi.mockRejectedValueOnce(httpError(401))],
    ];

    let cacheReset = vi.fn();
    let unregister: () => void = () => undefined;

    beforeEach(() => {
        auth.reset();
        loginApi.mockReset();
        logoutApi.mockReset();
        meApi.mockReset();
        goto.mockReset();
        notify.mockReset();
        environment.browser = true;
        cacheReset = vi.fn();
        unregister = registerClientSessionReset('auth.test.logout', cacheReset);
    });

    afterEach(() => {
        unregister();
        environment.browser = false;
        vi.restoreAllMocks();
    });

    /** Every toast the store asked for, whatever channel carried it through `notify()`. */
    function toastsAsked(): unknown[] {
        return notify.mock.calls.map(([options]) => (options as {toast?: unknown}).toast).filter(Boolean);
    }

    /** A signed-in store whose cache reset has not run yet: the sign-in itself opened the client session. */
    async function signedInAlice(): Promise<number> {
        await signIn(1, 'alice');
        cacheReset.mockClear();
        return getClientSessionGeneration();
    }

    /** A logout the case answers by hand. */
    function heldLogout(): {answer: (value: unknown) => void; fail: (reason: unknown) => void} {
        const held = {answer: (_value: unknown) => {}, fail: (_reason: unknown) => {}};
        logoutApi.mockImplementationOnce(
            () =>
                new Promise((resolve, reject) => {
                    held.answer = resolve;
                    held.fail = reject;
                }),
        );
        return held;
    }

    function expectSignedOut(): void {
        expect(getAuthState()).toMatchObject({user: null, isInitialized: true, isLoading: false});
        expect(getClientSessionUserId(), 'the client session ends').toBeNull();
        expect(cacheReset, 'the user-scoped caches are reset').toHaveBeenCalledTimes(1);
        expect(goto.mock.calls, 'one navigation, to the plain login').toEqual([['/']]);
        expect(authModule.isSignOutRequested(), 'a sign-out the user asked for: no page to come back to').toBe(true);
        expect(toastsAsked(), 'a sign-out that worked is visible on screen: no toast').toEqual([]);
    }

    it.each(SIGNED_OUT)('%s → true: signed out, on the plain login, without a toast', async (_label, arrange) => {
        await signedInAlice();
        arrange();

        const outcome = await auth.logout();

        expectSignedOut();
        expect(outcome, 'logout() says the user is signed out').toBe(true);
    });

    it('outside the browser a sign-out that worked navigates nowhere', async () => {
        environment.browser = false;
        await signedInAlice();
        logoutApi.mockResolvedValueOnce({message: 'Logged out successfully'});

        const outcome = await auth.logout();

        expect(getAuthState().user).toBeNull();
        expect(goto).not.toHaveBeenCalled();
        expect(outcome).toBe(true);
    });

    it.each(NOT_SIGNED_OUT)('%s → false: the user stays signed in, and nothing of the session is touched', async (_label, failure) => {
        const generation = await signedInAlice();
        logoutApi.mockRejectedValueOnce(failure());

        const outcome = await auth.logout();

        expect(getAuthState().user?.id, 'the session is still valid on the server: the user stays').toBe(1);
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(authModule.isSignOutRequested(), 'no sign-out is pending: a later 401 keeps the page to come back to').toBe(false);
        expect(getClientSessionUserId(), 'the client session stays').toBe('1');
        expect(getClientSessionGeneration(), 'the client session is not transitioned').toBe(generation);
        expect(cacheReset, 'the caches stay').not.toHaveBeenCalled();
        expect(goto, 'the page stays').not.toHaveBeenCalled();
        expect(outcome, 'logout() says the user is still signed in').toBe(false);
    });

    it.each(NOT_SIGNED_OUT)('%s → the user is told once (auth.logout.failed, an error toast), and nothing goes to the console', async (_label, failure) => {
        await signedInAlice();
        logoutApi.mockRejectedValueOnce(failure());
        const consoles = (['log', 'info', 'warn', 'error', 'debug'] as const).map((method) => vi.spyOn(console, method).mockImplementation(() => {}));

        await auth.logout();

        expect(notify, 'one notification').toHaveBeenCalledTimes(1);
        expect(notify.mock.calls[0][0]).toMatchObject({name: 'auth.logout.failed', toast: {variant: 'error', message: 'auth.logoutFailed'}});
        expect(
            consoles.flatMap((spy) => spy.mock.calls),
            'the API client writes its own console line: the store adds none',
        ).toEqual([]);
    });

    it('auth.logoutFailed is a sentence in en, it, fr and es', () => {
        const missing = Object.entries({en, it: itCatalogue, fr, es})
            .filter(([, catalogue]) => {
                const sentence = (catalogue as {auth?: Record<string, unknown>}).auth?.logoutFailed;
                return typeof sentence !== 'string' || sentence.trim() === '';
            })
            .map(([locale]) => locale);

        expect(missing, 'a key a catalogue lacks is drawn as the key itself in that language').toEqual([]);
    });

    it.each([
        ['the server answers OK', () => logoutApi.mockResolvedValueOnce({message: 'Logged out successfully'})],
        ['the network is down', () => logoutApi.mockRejectedValueOnce(NETWORK_DOWN())],
        ['the server answers 500', () => logoutApi.mockRejectedValueOnce(httpError(500))],
        ['the server answers 423', () => logoutApi.mockRejectedValueOnce(httpError(423))],
    ])('accountDeleted, %s → true: the account is gone, so it signs out, without a toast', async (_label, arrange) => {
        await signedInAlice();
        arrange();

        const outcome = await auth.logout({accountDeleted: true});

        expectSignedOut();
        expect(outcome).toBe(true);
    });

    it.each([
        ['fails on the network', (held: ReturnType<typeof heldLogout>) => held.fail(NETWORK_DOWN())],
        ['answers OK', (held: ReturnType<typeof heldLogout>) => held.answer({message: 'Logged out successfully'})],
        ['answers 401', (held: ReturnType<typeof heldLogout>) => held.fail(httpError(401))],
    ])('a logout overtaken by a newer sign-in, which %s → false, and it touches nothing', async (_label, settle) => {
        await signIn(1, 'alice');
        const held = heldLogout();
        const loggingOut = auth.logout();
        await signIn(2, 'bob');
        const generation = getClientSessionGeneration();
        notify.mockClear();

        settle(held);
        const outcome = await loggingOut;

        expect(getAuthState().user?.id, 'whoever signed in meanwhile stays').toBe(2);
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(getClientSessionUserId()).toBe('2');
        expect(getClientSessionGeneration()).toBe(generation);
        expect(authModule.isSignOutRequested(), 'the flag belongs to the newer sign-in').toBe(false);
        expect(goto).not.toHaveBeenCalled();
        expect(toastsAsked(), 'a stale failure is not news to whoever signed in since').toEqual([]);
        expect(outcome).toBe(false);
    });

    it('a logout overtaken by auth.reset() → false, without a toast', async () => {
        await signIn(1, 'alice');
        const held = heldLogout();
        const loggingOut = auth.logout();
        auth.reset();

        held.fail(NETWORK_DOWN());
        const outcome = await loggingOut;

        expect(getAuthState()).toMatchObject({user: null, isInitialized: false, isLoading: false});
        expect(authModule.isSignOutRequested()).toBe(false);
        expect(toastsAsked()).toEqual([]);
        expect(outcome).toBe(false);
    });

    it('a double click with the network down: the overtaken call changes nothing, the last one keeps the user and says it once', async () => {
        await signedInAlice();
        const first = heldLogout();
        const second = heldLogout();
        const firstClick = auth.logout();
        const secondClick = auth.logout();

        first.fail(NETWORK_DOWN());
        const firstOutcome = await firstClick;

        expect(authModule.isSignOutRequested(), 'the second sign-out is still on its way: the flag is its own').toBe(true);
        expect(getAuthState().isLoading, 'and so is the loading state').toBe(true);
        expect(toastsAsked(), 'the overtaken call says nothing').toEqual([]);

        second.fail(NETWORK_DOWN());
        const secondOutcome = await secondClick;

        expect(getAuthState().user?.id, 'the session is still valid: the user stays').toBe(1);
        expect(getAuthState()).toMatchObject({isInitialized: true, isLoading: false});
        expect(authModule.isSignOutRequested()).toBe(false);
        expect(toastsAsked(), 'exactly one toast for the two clicks').toHaveLength(1);
        expect([firstOutcome, secondOutcome]).toEqual([false, false]);
    });
});
