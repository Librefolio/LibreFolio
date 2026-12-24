/**
 * Whether the last session of this browser came from the sign-in provider (`session_origin` of `/auth/me`).
 *
 * Such a session lasts a day at most, so the login page says why it ended to whoever had one. The mark outlives the
 * 401 that ends the session, a reload and a closed tab: it goes with a sign-out the user asked for, or with a session
 * that began with a password. A browser that refuses its storage shows no notice, and nothing else changes.
 */

import {browser} from '$app/environment';

const STORAGE_KEY = 'librefolio-provider-session';

export function rememberSessionOrigin(origin: 'password' | 'provider' | undefined): void {
    if (!browser) return;
    try {
        if (origin === 'provider') localStorage.setItem(STORAGE_KEY, '1');
        else localStorage.removeItem(STORAGE_KEY);
    } catch {
        // No storage: the notice of an ended session is lost, and only that
    }
}

/** For the login page, once the server said there is no session: the one before came from the provider. */
export function endedProviderSession(): boolean {
    if (!browser) return false;
    try {
        return localStorage.getItem(STORAGE_KEY) !== null;
    } catch {
        return false;
    }
}
