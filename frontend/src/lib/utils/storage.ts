/**
 * Storage Utilities — User-scoped localStorage helpers.
 *
 * Provides helper functions that namespace localStorage keys by userId
 * so that per-user preferences don't collide in multi-user deployments.
 *
 * Pattern: lf_{userId}_{baseKey}
 *
 * The signed-in user's side of `utils/storedValue.ts`, which holds the safe reads and writes and the saved-value factory.
 *
 * @module utils/storage
 */

import {get} from 'svelte/store';
import {currentUser} from '$lib/stores/app/auth';
import {readStorage, userStorageKey, writeStorage} from '$lib/utils/storedValue';

/**
 * Build a user-scoped localStorage key.
 * Falls back to 'anon' if no user is logged in.
 *
 * @param baseKey - The base key (e.g., 'assetsViewMode')
 * @returns Scoped key (e.g., 'lf_42_assetsViewMode')
 */
export function getUserStorageKey(baseKey: string): string {
    return userStorageKey(get(currentUser)?.id, baseKey);
}

/**
 * Read a value from user-scoped localStorage.
 * Returns defaultValue if not found, not in browser, or on error.
 */
export function getUserStorage(baseKey: string, defaultValue: string): string {
    if (typeof window === 'undefined') return defaultValue;
    return readStorage(getUserStorageKey(baseKey)) ?? defaultValue;
}

/**
 * Write a value to user-scoped localStorage.
 */
export function setUserStorage(baseKey: string, value: string): void {
    if (typeof window === 'undefined') return;
    writeStorage(getUserStorageKey(baseKey), value);
}
