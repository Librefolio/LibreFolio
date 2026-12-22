/**
 * User Settings Store
 *
 * Manages user preferences like default currency, language, etc.
 * Loads settings from backend and caches them locally.
 *
 * Now uses Zodios client for type-safe API calls with Zod validation.
 */
import {derived, get, writable} from 'svelte/store';
import {browser} from '$app/environment';
import {zodiosApi} from '$lib/api';
import type {UserSettings} from '$lib/types';
import {getClientSessionGeneration, getClientSessionUserId, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {globalSettings} from '$lib/stores/app/globalSettings';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {writeStorage, writeStorageJson} from '$lib/utils/storedValue';
import {FALLBACK_UI_PREFERENCE_DEFAULTS, ownUiPreference, withUiPreference, type UiPreferenceKey, type UiPreferenceValues} from '$lib/stores/app/uiPreferences';

// Re-export type for backward compatibility
export type {UserSettings} from '$lib/types';

const defaultSettings: UserSettings = {
    language: 'en',
    base_currency: 'EUR',
    avatar_url: null,
    ui_preferences: {},
    ui_preference_defaults: {...FALLBACK_UI_PREFERENCE_DEFAULTS},
};

/** Whether `settings` are the built-in ones the store falls back to when the server could not be read: no user's data. */
export function isFallbackUserSettings(settings: UserSettings | null | undefined): boolean {
    return settings === defaultSettings;
}

const LEGACY_STORAGE_KEY = 'user_settings';

function storageKey(): string | null {
    const userId = getClientSessionUserId();
    return userId ? `lf_${userId}_user_settings` : null;
}

function persist(settings: UserSettings): void {
    if (!browser) return;
    const key = storageKey();
    if (key) writeStorageJson(key, settings);
    writeStorage(LEGACY_STORAGE_KEY, null);
}

/**
 * Create the user settings store
 */
function createUserSettingsStore() {
    const {subscribe, set, update} = writable<UserSettings | null>(null);
    /** The interface-preference writes (85 UIP-q): the last one still in the queue, the latest id, the latest id per key. */
    let uiWriteTail: Promise<void> | null = null;
    let uiWriteSeq = 0;
    const uiLatestWriteByKey = new Map<UiPreferenceKey, number>();
    /** «Aggiorna» turns what is held old (rule E1): it stays on screen, and `current()` withholds it until it is read again. */
    let outdated = false;
    let outdatedSeq = 0;
    /** What the server answered to a request that left at `asked`: an «Aggiorna» since then leaves it old. */
    const answered = (asked: number) => {
        if (asked === outdatedSeq) outdated = false;
    };
    registerPortfolioMutationListener('userSettings', (signal) => {
        if (signal.kind !== 'refresh') return;
        outdated = true;
        outdatedSeq++;
    });

    return {
        subscribe,

        /**
         * Load settings from backend
         */
        async load(): Promise<boolean> {
            const sessionGeneration = getClientSessionGeneration();
            const asked = outdatedSeq;
            try {
                // Zodios returns UserSettingsRead directly
                const settings = await zodiosApi.get_user_settings_endpoint_api_v1_settings_user_get();
                if (!isClientSessionCurrent(sessionGeneration)) return false;
                answered(asked);
                set(settings);

                // Cache in localStorage
                persist(settings);
                return true;
            } catch (e) {
                if (!isClientSessionCurrent(sessionGeneration)) return false;
                console.error('Failed to load user settings:', e);
                // Use defaults if not authenticated or error
                set(defaultSettings);
                return false;
            }
        },

        /**
         * Read the settings again in background, as after a write that changes what they carry (the administrator's
         * defaults). Unlike `load()`, a failed read leaves what is held; an interface-preference write still in the
         * queue wins, its answer being newer.
         */
        async refresh(): Promise<boolean> {
            const sessionGeneration = getClientSessionGeneration();
            const asked = outdatedSeq;
            try {
                const settings = await zodiosApi.get_user_settings_endpoint_api_v1_settings_user_get();
                if (!isClientSessionCurrent(sessionGeneration) || uiWriteTail) return false;
                answered(asked);
                set(settings);
                persist(settings);
                return true;
            } catch (e) {
                console.error('Failed to refresh user settings:', e);
                return false;
            }
        },

        /**
         * Update a single setting
         */
        async updateSetting(key: 'language' | 'base_currency' | 'avatar_url', value: string): Promise<boolean> {
            const sessionGeneration = getClientSessionGeneration();
            try {
                await zodiosApi.update_user_settings_endpoint_api_v1_settings_user_put({[key]: value});
                if (!isClientSessionCurrent(sessionGeneration)) return false;

                update((current) => {
                    const updated = {...current, [key]: value} as UserSettings;
                    persist(updated);
                    return updated;
                });

                return true;
            } catch (e) {
                if (!isClientSessionCurrent(sessionGeneration)) return false;
                console.error('Failed to update setting:', e);
                return false;
            }
        },

        /**
         * Set or remove one interface preference (lot UIP): applied at once, then written. The write names only `key`, so a
         * write from another tab is never undone; `null` removes the key, which then follows its global default.
         *
         * The writes go out one at a time, in the order they were made (85 UIP-q): two choices in a row could otherwise reach
         * the server out of order, and the older one would stay saved. The answer, every preference the server holds,
         * replaces the store's only for the latest write: an older answer lacks the choices made after it. A refused write
         * puts back the value its key had, unless a later write chose that key again. A write still queued when the account
         * changes is never sent.
         */
        updateUiPreference<K extends UiPreferenceKey>(key: K, value: UiPreferenceValues[K] | null): Promise<boolean> {
            const sessionGeneration = getClientSessionGeneration();
            const previous = ownUiPreference(get({subscribe}), key) ?? null;
            const id = ++uiWriteSeq;
            uiLatestWriteByKey.set(key, id);
            update((current) => {
                if (!current) return current;
                const next = withUiPreference(current, key, value);
                persist(next);
                return next;
            });
            const write = async (): Promise<boolean> => {
                if (!isClientSessionCurrent(sessionGeneration)) return false;
                const asked = outdatedSeq;
                try {
                    const response = await zodiosApi.update_user_settings_endpoint_api_v1_settings_user_put({ui_preferences: {[key]: value}});
                    if (!isClientSessionCurrent(sessionGeneration)) return false;
                    if (id === uiWriteSeq) {
                        answered(asked);
                        set(response);
                        persist(response);
                    }
                    return true;
                } catch (e) {
                    if (!isClientSessionCurrent(sessionGeneration)) return false;
                    console.error('Failed to update an interface preference:', e);
                    if (uiLatestWriteByKey.get(key) === id) {
                        update((current) => {
                            if (!current) return current;
                            const restored = withUiPreference(current, key, previous);
                            persist(restored);
                            return restored;
                        });
                    }
                    return false;
                }
            };
            // Idle: the PUT leaves now, in this call. Busy: it leaves when the write before it has settled.
            const result = uiWriteTail ? uiWriteTail.then(write) : write();
            const tail = result.then(() => {
                if (uiWriteTail === tail) uiWriteTail = null;
            });
            uiWriteTail = tail;
            return result;
        },

        /**
         * Clear settings (on logout)
         */
        clear(): void {
            outdated = false;
            set(null);
            if (browser) {
                const key = storageKey();
                if (key) writeStorage(key, null);
                writeStorage(LEGACY_STORAGE_KEY, null);
            }
        },

        /** Reset only in-memory state when the authenticated account changes. */
        reset(): void {
            outdated = false;
            set(null);
        },

        /**
         * Get current value
         */
        get(): UserSettings | null {
            return get({subscribe});
        },

        /** What the session holds from the server and «Aggiorna» has not turned old; else null: ask the server. */
        current(): UserSettings | null {
            const held = get({subscribe});
            return held !== null && !isFallbackUserSettings(held) && !outdated ? held : null;
        },

        /**
         * Set settings directly (used after login when we already have the data)
         * This updates both the store and localStorage
         */
        setDirect(settings: UserSettings): void {
            outdated = false;
            set(settings);
            persist(settings);
        },
    };
}

export const userSettings = createUserSettingsStore();

/**
 * The currency a page starts in: the user's own Default Currency. The instance's
 * `default_currency` is the one *new* users get, so it is only the fallback for a user
 * who has none — and 'EUR' the last resort before any settings are known.
 */
export const defaultDisplayCurrency = derived([userSettings, globalSettings], ([$user, $global]) => $user?.base_currency || $global.default_currency || 'EUR');

registerClientSessionReset('userSettings', () => userSettings.reset());
