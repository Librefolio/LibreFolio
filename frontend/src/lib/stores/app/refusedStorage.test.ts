// @vitest-environment jsdom
/**
 * The values the app keeps in the browser, when the browser refuses them (FM-4).
 *
 * A browser may refuse `localStorage` altogether (cookies blocked) or only a write (no room left). The language, the
 * theme and the user's settings then work for the visit and are not remembered: nothing throws, and nothing shown is
 * lost. The last describe pins the keys and the formats a browser already holds, which must not change.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n} from '$test/component';

vi.mock('$app/environment', () => ({browser: true, dev: true, building: false, version: 'test'}));
vi.mock('$app/navigation', () => ({goto: vi.fn()}));
const api = vi.hoisted(() => ({readSettings: vi.fn()}));
vi.mock('$lib/api/generated', () => ({createApiClient: () => ({use: vi.fn(), get_user_settings_endpoint_api_v1_settings_user_get: api.readSettings})}));

import {locale} from 'svelte-i18n';
import {initI18n, saveLocalePreference} from '$lib/i18n';
import {apiRequestHeaders} from '$lib/api/zodios-client';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {userSettings, type UserSettings} from '$lib/stores/app/settings';
import {applyTheme, getCurrentResolvedTheme, getStoredThemePreference, initThemeListener} from '$lib/stores/app/themeStore';
import ThemeToggle from '$lib/components/ui/ThemeToggle.svelte';

const SETTINGS: UserSettings = {language: 'it', base_currency: 'CHF', avatar_url: null, ui_preferences: {}, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments'}};

/** Install a storage: a working one, one that refuses writes, or one that refuses everything. Answers what it holds. */
function installStorage(refuses: 'nothing' | 'writes' | 'everything'): Map<string, string> {
    const held = new Map<string, string>();
    const refuse = (): never => {
        throw new DOMException('refused by the test', refuses === 'writes' ? 'QuotaExceededError' : 'SecurityError');
    };
    vi.stubGlobal('localStorage', {
        getItem: (key: string) => (refuses === 'everything' ? refuse() : (held.get(key) ?? null)),
        setItem: (key: string, value: string) => (refuses === 'nothing' ? void held.set(key, String(value)) : refuse()),
        removeItem: (key: string) => (refuses === 'everything' ? refuse() : void held.delete(key)),
        clear: () => held.clear(),
    });
    return held;
}

/** The system's theme, which jsdom does not have: light at the start of each case, and `switchTo` turns it. */
const system = {
    dark: false,
    listeners: new Set<() => void>(),
    switchTo(dark: boolean): void {
        this.dark = dark;
        this.listeners.forEach((listener) => listener());
    },
};

const shownTheme = () => document.documentElement.className;

beforeEach(() => {
    system.dark = false;
    system.listeners.clear();
    vi.stubGlobal('matchMedia', () => ({
        get matches() {
            return system.dark;
        },
        addEventListener: (_type: string, listener: () => void) => void system.listeners.add(listener),
        removeEventListener: (_type: string, listener: () => void) => void system.listeners.delete(listener),
    }));
    // The theme store holds a refused choice in memory: a write that works clears the previous case's.
    installStorage('nothing');
    applyTheme('auto');
    document.documentElement.classList.remove('light', 'dark');
    transitionClientSession(7);
    userSettings.reset();
    api.readSettings.mockReset().mockResolvedValue(SETTINGS);
});

describe.each(['writes', 'everything'] as const)('the browser refuses %s', (refuses) => {
    beforeEach(() => void installStorage(refuses));

    it('the theme chosen is applied all the same, and holds for the visit', () => {
        expect(() => applyTheme('dark')).not.toThrow();
        expect(shownTheme()).toBe('dark');
        expect(getStoredThemePreference()).toBe('dark');
        expect(getCurrentResolvedTheme()).toBe('dark');
    });

    it('a change of the system’s theme does not replace the one chosen', () => {
        const stop = initThemeListener();
        system.switchTo(true);
        applyTheme('light');
        system.switchTo(false);
        system.switchTo(true);
        expect(shownTheme()).toBe('light');
        expect(getStoredThemePreference()).toBe('light');
        stop();
    });

    it('back to the system’s theme: it is followed again', () => {
        const stop = initThemeListener();
        applyTheme('light');
        applyTheme('auto');
        system.switchTo(true);
        expect(getStoredThemePreference()).toBe('auto');
        expect(shownTheme()).toBe('dark');
        stop();
    });

    it('the header’s button starts from the theme shown: its first click changes it', async () => {
        await setupI18n();
        applyTheme('dark');
        render(ThemeToggle);
        await fireEvent.click(screen.getByTestId('theme-toggle'));
        expect(shownTheme()).toBe('light');
    });

    it('the settings the server sent stay, not replaced by the built-in ones', async () => {
        expect(await userSettings.load()).toBe(true);
        expect(userSettings.get()).toEqual(SETTINGS);
    });

    it('signing out clears the settings', () => {
        expect(() => userSettings.setDirect(SETTINGS)).not.toThrow();
        expect(() => userSettings.clear()).not.toThrow();
        expect(userSettings.get()).toBeNull();
    });

    it('the language starts from the browser’s own, and choosing one does not fail', () => {
        expect(() => initI18n()).not.toThrow();
        expect(() => saveLocalePreference('fr')).not.toThrow();
    });

    it('an API request leaves with the default language', () => {
        expect(apiRequestHeaders()).toEqual({'Accept-Language': 'en'});
    });
});

describe('the theme, when the browser refuses a choice for a while', () => {
    it('the choice refused wins over an older one stored', () => {
        const held = installStorage('writes');
        held.set('librefolio-theme', 'light');
        applyTheme('dark');
        expect(getStoredThemePreference()).toBe('dark');
        applyTheme('auto');
        expect(getStoredThemePreference()).toBe('auto');
    });

    it('from the next choice it accepts, the stored value is the one read', () => {
        installStorage('everything');
        applyTheme('dark');
        const held = installStorage('nothing');
        applyTheme('light');
        expect(getStoredThemePreference()).toBe('light');
        held.set('librefolio-theme', 'dark');
        expect(getStoredThemePreference(), 'read from the browser, not from memory').toBe('dark');
    });
});

describe('a working browser storage: the keys and the formats a browser already holds', () => {
    let held: Map<string, string>;
    beforeEach(() => {
        held = installStorage('nothing');
    });

    it('the language: its code, read by the interface and by the requests', async () => {
        saveLocalePreference('fr');
        expect([...held]).toEqual([['librefolio-locale', 'fr']]);
        expect(apiRequestHeaders()).toEqual({'Accept-Language': 'fr'});
        initI18n();
        // The language changes once its catalogue has loaded.
        await vi.waitFor(() => expect(get(locale)).toBe('fr'));
    });

    it('the theme: light, dark, and an empty string for the system’s', () => {
        for (const [mode, stored] of [
            ['light', 'light'],
            ['dark', 'dark'],
            ['auto', ''],
        ] as const) {
            applyTheme(mode);
            expect([...held]).toEqual([['librefolio-theme', stored]]);
            expect(getStoredThemePreference()).toBe(mode);
        }
    });

    it('the settings: JSON under the user’s key, the old shared key removed; both gone at sign-out', () => {
        held.set('user_settings', '{}');
        userSettings.setDirect(SETTINGS);
        expect([...held]).toEqual([['lf_7_user_settings', JSON.stringify(SETTINGS)]]);
        held.set('user_settings', '{}');
        userSettings.clear();
        expect([...held]).toEqual([]);
    });
});
