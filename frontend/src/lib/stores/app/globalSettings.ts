/**
 * Global Settings Store
 *
 * Manages application-wide settings (admin-only configuration).
 * Loads settings from backend and caches them locally.
 */
import {get, writable} from 'svelte/store';
import {browser} from '$app/environment';
import {zodiosApi} from '$lib/api';
import {readStorageJson, writeStorage, writeStorageJson} from '$lib/utils/storedValue';

/**
 * Global settings structure
 */
export interface GlobalSettings {
    default_language: string;
    default_currency: string;
    default_theme: string;
    /** The chart line shape of every user who has not chosen one (lot UIP). */
    default_chart_line_shape: string;
    session_ttl_hours: number;
    max_file_upload_mb: number;
    // Scheduler
    scheduler_enabled: boolean;
    scheduler_current_price_frequency_minutes: number;
    scheduler_history_sync_times: string;
    scheduler_history_sync_days: string;
    scheduler_history_sync_horizon_days: number;
}

const defaultGlobalSettings: GlobalSettings = {
    default_language: 'en',
    default_currency: 'EUR',
    default_theme: 'auto',
    default_chart_line_shape: 'segments',
    session_ttl_hours: 24,
    max_file_upload_mb: 10,
    scheduler_enabled: true,
    scheduler_current_price_frequency_minutes: 10,
    scheduler_history_sync_times: '06:00,23:00',
    scheduler_history_sync_days: 'mon,tue,wed,thu,fri,sat',
    scheduler_history_sync_horizon_days: 14,
};

/** The browser's copy: the instance's settings, the same for every account, so the key is not per user. */
const STORAGE_KEY = 'global_settings';

/**
 * Create the global settings store
 */
function createGlobalSettingsStore() {
    const {subscribe, set, update} = writable<GlobalSettings>(defaultGlobalSettings);

    // Load from localStorage on init
    // A missing or invalid entry leaves the defaults.
    if (browser) {
        const cached = readStorageJson<Partial<GlobalSettings>>(STORAGE_KEY);
        if (cached) set({...defaultGlobalSettings, ...cached});
    }

    return {
        subscribe,

        /**
         * Load settings from backend
         */
        async load(): Promise<void> {
            try {
                const response = await zodiosApi.list_global_settings_api_v1_settings_global_get();
                const settings = response.items || [];

                // Convert array of {key, value} to object
                const settingsObj: Partial<GlobalSettings> = {};
                for (const s of settings) {
                    const key = s.key as keyof GlobalSettings;
                    const value = s.value;

                    // Parse based on expected type
                    if (key === 'session_ttl_hours' || key === 'scheduler_current_price_frequency_minutes' || key === 'max_file_upload_mb' || key === 'scheduler_history_sync_horizon_days') {
                        settingsObj[key] = parseInt(value, 10) || defaultGlobalSettings[key];
                    } else if (key === 'scheduler_enabled') {
                        settingsObj[key] = value === 'true';
                    } else {
                        (settingsObj as any)[key] = value;
                    }
                }

                const merged = {...defaultGlobalSettings, ...settingsObj};
                set(merged);

                // Cache in localStorage
                if (browser) {
                    writeStorageJson(STORAGE_KEY, merged);
                }
            } catch (e) {
                console.error('Failed to load global settings:', e);
                // Keep current values
            }
        },

        /**
         * Update a single setting (also updates store)
         */
        async updateSetting(key: keyof GlobalSettings, value: string | number | boolean): Promise<boolean> {
            try {
                const stringValue = String(value);
                await zodiosApi.bulk_update_global_settings_api_v1_settings_global_bulk_patch({items: [{key, value: stringValue}]});

                update((current) => {
                    const updated = {...current};
                    // Parse value based on type
                    if (key === 'session_ttl_hours' || key === 'scheduler_current_price_frequency_minutes' || key === 'max_file_upload_mb' || key === 'scheduler_history_sync_horizon_days') {
                        updated[key] = typeof value === 'number' ? value : parseInt(String(value), 10);
                    } else if (key === 'scheduler_enabled') {
                        updated[key] = value === true || value === 'true';
                    } else {
                        (updated as any)[key] = value;
                    }

                    if (browser) {
                        writeStorageJson(STORAGE_KEY, updated);
                    }
                    return updated;
                });

                return true;
            } catch (e) {
                console.error('Failed to update global setting:', e);
                return false;
            }
        },

        /**
         * Set all settings directly (used after bulk updates)
         */
        setDirect(settings: Partial<GlobalSettings>): void {
            update((current) => {
                const merged = {...current, ...settings};
                if (browser) {
                    writeStorageJson(STORAGE_KEY, merged);
                }
                return merged;
            });
        },

        /**
         * Get current value synchronously
         */
        get(): GlobalSettings {
            return get({subscribe});
        },

        /**
         * Get a specific setting value
         */
        getValue<K extends keyof GlobalSettings>(key: K): GlobalSettings[K] {
            return get({subscribe})[key];
        },

        /**
         * Clear settings (on logout if needed)
         */
        clear(): void {
            set(defaultGlobalSettings);
            if (browser) {
                writeStorage(STORAGE_KEY, null);
            }
        },
    };
}

export const globalSettings = createGlobalSettingsStore();
