/**
 * i18n Configuration for LibreFolio
 *
 * Supported languages: English, Italian, French, Spanish
 * Uses svelte-i18n for internationalization
 *
 * ⚠️ LANGUAGE CODE SYNC: The codes in SUPPORTED_LOCALES ('en', 'it', 'fr', 'es')
 * MUST match the ISO 639-1 codes accepted by Python Babel on the backend.
 * These codes are passed as `?language=XX` to utility endpoints (currencies, countries)
 * so Babel can return correctly localized names, symbols, and country names.
 * When adding new languages, verify Babel supports them (it has 1067+ locales).
 * See also: backend/app/utils/asset/translation.py (get_babel_locale)
 */
import {browser} from '$app/environment';
import {getLocaleFromNavigator, init, register} from 'svelte-i18n';
import {readStorage, writeStorage} from '$lib/utils/storedValue';

// Register language files
register('en', () => import('./en.json'));
register('it', () => import('./it.json'));
register('fr', () => import('./fr.json'));
register('es', () => import('./es.json'));

// Supported locales
export const SUPPORTED_LOCALES = ['en', 'it', 'fr', 'es'] as const;
export type SupportedLocale = (typeof SUPPORTED_LOCALES)[number];

// Default locale
export const DEFAULT_LOCALE: SupportedLocale = 'en';

// Locale display names (in their own language)
export const LOCALE_NAMES: Record<SupportedLocale, string> = {
    en: 'English',
    it: 'Italiano',
    fr: 'Français',
    es: 'Español',
};

// Locale flags (emoji)
export const LOCALE_FLAGS: Record<SupportedLocale, string> = {
    en: '🇬🇧',
    it: '🇮🇹',
    fr: '🇫🇷',
    es: '🇪🇸',
};

/**
 * Language options for UI selectors
 * Use this to populate language dropdowns consistently across the app
 */
export interface LanguageOption {
    code: SupportedLocale;
    flag: string;
    name: string;
}

export const LANGUAGE_OPTIONS: LanguageOption[] = SUPPORTED_LOCALES.map((code) => ({
    code,
    flag: LOCALE_FLAGS[code],
    name: LOCALE_NAMES[code],
}));

/**
 * Get the initial locale from browser or localStorage
 */
function getInitialLocale(): SupportedLocale {
    if (!browser) return DEFAULT_LOCALE;

    // Try localStorage first
    const stored = readStorage('librefolio-locale');
    if (stored && SUPPORTED_LOCALES.includes(stored as SupportedLocale)) {
        return stored as SupportedLocale;
    }

    // Try browser locale
    const browserLocale = getLocaleFromNavigator();
    if (browserLocale) {
        // Extract language code (e.g., 'en-US' -> 'en')
        const lang = browserLocale.split('-')[0];
        if (SUPPORTED_LOCALES.includes(lang as SupportedLocale)) {
            return lang as SupportedLocale;
        }
    }

    return DEFAULT_LOCALE;
}

/**
 * Initialize i18n
 * Call this in your root layout
 */
export function initI18n() {
    init({
        fallbackLocale: DEFAULT_LOCALE,
        initialLocale: getInitialLocale(),
    });
}

/**
 * Save locale preference to localStorage
 */
export function saveLocalePreference(locale: SupportedLocale) {
    if (browser) {
        writeStorage('librefolio-locale', locale);
    }
}

// Re-export commonly used functions from svelte-i18n
export {locale, t, _, isLoading as i18nLoading} from 'svelte-i18n';
