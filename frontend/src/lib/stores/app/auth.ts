/**
 * Authentication Store
 *
 * Manages user authentication state and provides login/logout functions.
 * Uses session cookies for authentication (HttpOnly, managed by backend).
 *
 * Now uses Zodios client for type-safe API calls with Zod validation.
 */
import {setSignOutRequested} from './signOutIntent';
import {derived, get, writable} from 'svelte/store';
import {browser} from '$app/environment';
import {goto} from '$app/navigation';
import {zodiosApi} from '$lib/api';
import {isApiError} from '$lib/api/apiErrorConsole';
import {debug} from '$lib/debug';
import type {AuthError, AuthErrorKey, AuthState, AuthUser} from '$lib/types';
import {isAxiosError} from 'axios';
import {currentLanguage} from '$lib/stores/app/language';
import {userSettings} from '$lib/stores/app/settings';
import {effectiveUiPreference} from '$lib/stores/app/uiPreferences';
import {donationPopup} from '$lib/stores/app/donationPopupStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {rememberSessionOrigin} from '$lib/stores/app/providerSession';
import {notify} from '$lib/stores/app/notify.svelte';
import {_} from '$lib/i18n';

// Re-export types for backward compatibility
export type {AuthState} from '$lib/types';

/** The answer of `auth.checkAuth()`: only `unauthenticated` (a 401) means signed out. */
export type AuthCheckResult = 'authenticated' | 'unauthenticated' | 'unreachable' | 'superseded';

const initialState: AuthState = {
    user: null,
    isLoading: false,
    error: null,
    isInitialized: false,
};

// Whether the user asked to sign out: its own module (`signOutIntent.ts`), which the API client's 401 interceptor reads too.
export {isSignOutRequested} from './signOutIntent';

/** The `error_code` of a refused sign-in's `detail`, when it carries one. */
function loginErrorCode(body: unknown): unknown {
    const detail = typeof body === 'object' && body !== null ? (body as {detail?: unknown}).detail : undefined;
    return typeof detail === 'object' && detail !== null ? (detail as {error_code?: unknown}).error_code : undefined;
}

/** The login's 403 for a disabled account, sent only to whoever gave its right password (plan 36). */
function isAccountDisabled(body: unknown): boolean {
    return loginErrorCode(body) === 'ACCOUNT_DISABLED';
}

/** The login's 403 for an account waiting for its email verification (workstream E), with the right password only. */
function isEmailNotVerified(body: unknown): boolean {
    return loginErrorCode(body) === 'EMAIL_NOT_VERIFIED';
}

/** The key of a sign-in that failed with this HTTP status, or with none when nothing answered. */
function loginErrorKey(status: number | undefined, body: unknown): AuthErrorKey {
    // One key for every 401: telling an unknown user from a wrong password would reveal which accounts exist.
    if (status === 401) return 'auth.invalidCredentials';
    // A disabled account is told so only with its right password, as a 403 ACCOUNT_DISABLED (plan 36).
    if (status === 403 && isAccountDisabled(body)) return 'auth.accountDisabled';
    // The sign-in card answers it with «send the link again» (`features/email/VerificationNotice.svelte`).
    if (status === 403 && isEmailNotVerified(body)) return 'email.verification.loginRequired';
    if (status === 422) return 'auth.invalidInput';
    if (status === 429) return 'auth.tooManyAttempts';
    // No answer, or a gateway saying the server behind it is down or too slow.
    if (status === undefined || status === 502 || status === 503 || status === 504) return 'auth.loginServerUnreachable';
    if (status >= 500 && status <= 599) return 'auth.loginServerError';
    return 'auth.loginFailed';
}

/**
 * Create the authentication store
 */
function createAuthStore() {
    const {subscribe, set, update} = writable<AuthState>(initialState);
    let authOperationGeneration = 0;

    const beginAuthOperation = (): number => {
        authOperationGeneration += 1;
        return authOperationGeneration;
    };

    const isCurrentAuthOperation = (generation: number): boolean => generation === authOperationGeneration;

    return {
        subscribe,

        /**
         * Login with username/email and password
         */
        login: async (username: string, password: string): Promise<boolean> => {
            const operationGeneration = beginAuthOperation();
            update((state) => ({...state, isLoading: true, error: null}));

            try {
                debug.log('AuthStore', 'Attempting login for:', username);
                const response = await zodiosApi.login_api_v1_auth_login_post({
                    username,
                    password,
                });
                debug.log('AuthStore', 'Login response:', response);
                if (!isCurrentAuthOperation(operationGeneration)) return false;
                transitionClientSession(response.user.id);
                rememberSessionOrigin('password');
                setSignOutRequested(false);

                update((state) => ({
                    ...state,
                    user: response.user,
                    isLoading: false,
                    error: null,
                    isInitialized: true,
                }));

                // Apply user settings from login response (Bug 1 fix)
                // Handle potential array type from openapi-zod-client
                const settings = Array.isArray(response.user_settings) ? response.user_settings[0] : response.user_settings;

                if (settings && browser) {
                    debug.log('AuthStore', 'Applying user settings:', settings);

                    // Apply language preference
                    if (settings.language) {
                        currentLanguage.set(settings.language as 'en' | 'it' | 'fr' | 'es');
                    }

                    // Apply the theme in force: the user's own, else the instance's default_theme (lot UIP)
                    const {applyTheme} = await import('$lib/stores/app/themeStore');
                    applyTheme(effectiveUiPreference(settings, 'theme'));

                    // Cache settings to localStorage for userSettings store
                    // Bug 2 fix: Also update the store directly so it's available immediately
                    userSettings.setDirect(settings);
                }

                // Ephemeral signal from the backend: show the "support LibreFolio" popup
                // for this login only (see donation_popup_service.py for the trigger rules).
                if (response.show_donation_popup) {
                    debug.log('AuthStore', 'Triggering donation popup');
                    donationPopup.trigger();
                }

                return true;
            } catch (error) {
                if (!isCurrentAuthOperation(operationGeneration)) return false;
                transitionClientSession(null);
                if (!isApiError(error)) debug.log('AuthStore', 'Login error:', error);
                // A failure that is not an axios error (a response that did not match the schema, a bug) has no
                // sentence for a user.
                let authError: AuthError = {key: 'auth.loginFailed'};

                if (isAxiosError(error)) {
                    debug.log('AuthStore', 'Axios error status:', error.response?.status);
                    authError = {key: loginErrorKey(error.response?.status, error.response?.data)};
                }

                update((state) => ({
                    ...state,
                    user: null,
                    isLoading: false,
                    error: authError,
                    isInitialized: true,
                }));

                return false;
            }
        },

        /**
         * Sign the current user out. `true`: signed out, and on the login. `false`: still signed in.
         *
         * Only the server's answer removes the session cookie. So a call that fails leaves the user where they are and
         * says so; a 401 means there is no session left. `accountDeleted`: the account is gone and the answer that
         * deleted it removed the cookie, so this signs out whatever the call does. Also `false`, without a word, for a
         * call that a newer auth operation has overtaken: the state is that operation's.
         */
        logout: async ({accountDeleted = false}: {accountDeleted?: boolean} = {}): Promise<boolean> => {
            setSignOutRequested(true);
            const operationGeneration = beginAuthOperation();
            update((state) => ({...state, isLoading: true, error: null}));

            let signedOut = true;
            let status: number | undefined;
            try {
                await zodiosApi.logout_api_v1_auth_logout_post(undefined);
            } catch (error) {
                // The API client has already written its console line.
                status = isAxiosError(error) ? error.response?.status : undefined;
                signedOut = accountDeleted || status === 401;
            }

            if (!isCurrentAuthOperation(operationGeneration)) return false;
            if (!signedOut) {
                setSignOutRequested(false);
                update((state) => ({...state, isLoading: false}));
                notify({name: 'auth.logout.failed', detail: {status}, toast: {variant: 'error', message: get(_)('auth.logoutFailed')}});
                return false;
            }
            transitionClientSession(null);
            // The user left: no session of the provider «ended» for the login page to explain
            rememberSessionOrigin(undefined);
            set({
                user: null,
                isLoading: false,
                error: null,
                isInitialized: true,
            });

            // Redirect to login
            if (browser) {
                goto('/');
            }
            return true;
        },

        /**
         * Verify the session with the server.
         *
         * Only a 401 means "signed out". A timeout, a network error or a 5xx says nothing about the
         * session, so it leaves the user, the client session and `isInitialized` as they were: the
         * caller shows a retry, and nothing that watches the store reads it as a sign-out.
         * `superseded`: a newer auth operation (a login, a logout, another check) owns the answer.
         */
        checkAuth: async (): Promise<AuthCheckResult> => {
            const operationGeneration = beginAuthOperation();
            debug.log('AuthStore', 'checkAuth started');
            update((state) => ({...state, isLoading: true}));

            try {
                const response = await zodiosApi.get_me_api_v1_auth_me_get();

                debug.log('AuthStore', 'checkAuth success', response.user?.username);
                if (!isCurrentAuthOperation(operationGeneration)) return 'superseded';
                transitionClientSession(response.user.id);
                rememberSessionOrigin(response.session_origin);
                setSignOutRequested(false);
                update((state) => ({
                    ...state,
                    user: response.user,
                    isLoading: false,
                    error: null,
                    isInitialized: true,
                }));

                return 'authenticated';
            } catch (error) {
                if (!isCurrentAuthOperation(operationGeneration)) return 'superseded';
                debug.log('AuthStore', 'checkAuth failed', error);
                if (isAxiosError(error) && error.response?.status === 401) {
                    transitionClientSession(null);
                    update((state) => ({
                        ...state,
                        user: null,
                        isLoading: false,
                        error: null,
                        isInitialized: true,
                    }));
                    return 'unauthenticated';
                }
                update((state) => ({...state, isLoading: false}));
                return 'unreachable';
            }
        },

        /**
         * Clear any error message
         */
        clearError: () => {
            update((state) => ({...state, error: null}));
        },

        /**
         * Reset store to initial state
         */
        reset: () => {
            beginAuthOperation();
            setSignOutRequested(false);
            transitionClientSession(null);
            set(initialState);
        },
    };
}

// Create singleton store
export const auth = createAuthStore();

// Derived stores for convenience
export const currentUser = derived(auth, ($auth) => $auth.user);
export const isAuthenticated = derived(auth, ($auth) => $auth.user !== null);
export const isAuthLoading = derived(auth, ($auth) => $auth.isLoading);
export const authError = derived(auth, ($auth) => $auth.error);
export const isAuthInitialized = derived(auth, ($auth) => $auth.isInitialized);

/**
 * Helper to get current auth state synchronously
 */
export function getAuthState(): AuthState {
    return get(auth);
}
