/**
 * Centralized theme management store.
 *
 * Single source of truth for dark/light mode. Uses localStorage key
 * 'librefolio-theme' with values: 'light' | 'dark' | '' (empty = auto/system).
 *
 * Usage:
 *   import { applyTheme, getCurrentResolvedTheme, getStoredThemePreference, initThemeListener } from '$lib/stores/app/themeStore';
 */

import {readStorage, writeStorage} from '$lib/utils/storedValue';

const STORAGE_KEY = 'librefolio-theme';

export type ThemePreference = 'light' | 'dark' | 'auto';
export type ResolvedTheme = 'light' | 'dark';

/** The last choice the browser refused to store: it holds for the visit, until a choice is stored. */
let unsaved: ThemePreference | null = null;

/**
 * Get the OS-level preferred color scheme.
 */
function getSystemTheme(): ResolvedTheme {
    if (typeof window === 'undefined') return 'light';
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

/**
 * The preference in force: the stored one, or the choice the browser refused to store.
 * Returns 'auto' if nothing saved or value is empty.
 */
export function getStoredThemePreference(): ThemePreference {
    if (unsaved !== null) return unsaved;
    const saved = readStorage(STORAGE_KEY);
    if (saved === 'light' || saved === 'dark') return saved;
    return 'auto';
}

/**
 * Resolve the current effective theme (what the user actually sees).
 * If preference is 'auto', delegates to the OS setting.
 */
export function getCurrentResolvedTheme(): ResolvedTheme {
    const pref = getStoredThemePreference();
    if (pref === 'auto') return getSystemTheme();
    return pref;
}

/**
 * Apply a theme preference: update localStorage, set class on <html>.
 *
 * @param mode - 'light' | 'dark' | 'auto'
 */
export function applyTheme(mode: ThemePreference): void {
    unsaved = writeStorage(STORAGE_KEY, mode === 'auto' ? '' : mode) ? null : mode;
    if (typeof document !== 'undefined') {
        const resolved: ResolvedTheme = mode === 'auto' ? getSystemTheme() : mode;
        document.documentElement.classList.remove('light', 'dark');
        document.documentElement.classList.add(resolved);
        // PWA title bar: the green sidebar's --lf-surface-bar, the same in both themes (N2, D-T17, D-T24). Kept a pair, so a theme
        // of its own stays one edit away; themeColorMeta.gate.test.ts reads the three copies (app.html, offline.html).
        const themeColor = resolved === 'dark' ? '#1b4334' : '#1b4334';
        const meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', themeColor);
    }
}

/**
 * Initialize the OS prefers-color-scheme listener.
 * When the OS switches day/night, re-apply theme only if preference is 'auto'.
 *
 * @returns cleanup function to remove the listener
 */
export function initThemeListener(): () => void {
    if (typeof window === 'undefined') return () => {};

    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const handleChange = (_e: MediaQueryListEvent) => {
        if (getStoredThemePreference() === 'auto') {
            applyTheme('auto');
        }
    };
    mediaQuery.addEventListener('change', handleChange);

    return () => {
        mediaQuery.removeEventListener('change', handleChange);
    };
}
