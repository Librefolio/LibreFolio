// @vitest-environment jsdom
/**
 * PreferencesTab — component test (Vitest + jsdom).
 *
 * The user's own three preferences: language, base currency, theme. It takes no
 * props at all, so everything that decides its behaviour arrives from two reads
 * (`/settings/global` for the defaults, and the current values: the settings the
 * session holds from the server, else `GET /settings/user`, PERF-1) and leaves
 * through one PUT — all fully controllable from here. Each case starts with the
 * session holding nothing.
 *
 * Why a component test and not an E2E. The happy path is already covered by
 * `front-utility settings`; what is not covered is everything that happens when
 * the server says no. Reaching the error ladder through Playwright means making
 * the real backend reject a settings write on command, and reaching the
 * `loadGlobalDefaults` failure means making it reject *only* the global GET —
 * neither is something a live server offers. The other half of the contract is
 * the PUT body, which is the whole point of a per-field save (`{language}` and
 * nothing else) and is never visible on screen.
 *
 * On not asserting translated text. `$lib/i18n` is mocked with an identity
 * translator, so every label renders as its own i18n *key*. The three per-row
 * action buttons are addressed by their accessible name (the standard `Button`'s
 * `label`, project 85) `common.save | common.undo | common.reset` — a key, stable
 * across EN/IT/FR/ES, not a sentence. The theme toggles are likewise
 * `settings.themeLight|Dark|Auto`. Nothing here reads a CSS
 * class: "this row is modified" is asserted through the *presence of the save
 * button*, which is what the user can actually act on.
 *
 * What it deliberately does NOT assert:
 *   - the internals of `SettingSelect` / `SettingCurrency` / `SettingTheme` and
 *     of `SettingsLayout`. They are a sibling lane's components; here they are
 *     only the surface through which the tab is driven.
 *   - the currency dropdown's own list. `CurrencySearchSelect` fetches it from
 *     the reference stores, which are stubbed empty — the currency path is
 *     exercised through `saveField('default_currency')` instead, which is the
 *     part PreferencesTab owns.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {readable, writable} from 'svelte/store';
import {fireEvent, render, screen, waitFor, within} from '$test/component';

// --- Mocks --------------------------------------------------------------

// The identity translator: components render i18n keys verbatim, so an
// assertion can name the message without naming any one language. The two
// language options are the ones this file supplies, so addressing them by name
// is addressing the wiring, not a catalogue entry.
vi.mock('$lib/i18n', () => {
    const identity = readable((key: string) => key);
    return {
        _: identity,
        t: identity,
        locale: writable('en'),
        date: readable((v: unknown) => String(v)),
        time: readable((v: unknown) => String(v)),
        number: readable((v: unknown) => String(v)),
        i18nLoading: readable(false),
        SUPPORTED_LOCALES: ['en', 'it'],
        DEFAULT_LOCALE: 'en',
        LOCALE_NAMES: {en: 'English', it: 'Italiano'},
        LOCALE_FLAGS: {en: 'EN', it: 'IT'},
        LANGUAGE_OPTIONS: [
            {code: 'en', name: 'English', flag: 'EN'},
            {code: 'it', name: 'Italiano', flag: 'IT'},
        ],
        initI18n: () => undefined,
        saveLocalePreference: () => undefined,
    };
});

// zodiosApi has dozens of methods; a Proxy lazily mints (and caches) a spy per
// property, so `vi.mocked(zodiosApi.foo)` retrieves the same fn to program.
vi.mock('$lib/api', () => {
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (!cache.has(prop))
                    cache.set(
                        prop,
                        vi.fn(async () => undefined),
                    );
                return cache.get(prop);
            },
        },
    );
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});

const notify = vi.fn();
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: (...args: unknown[]) => notify(...args)}));

const applyTheme = vi.fn();
vi.mock('$lib/stores/app/themeStore', () => ({
    applyTheme: (...args: unknown[]) => applyTheme(...args),
    getStoredThemePreference: () => 'auto',
    getCurrentResolvedTheme: () => 'light',
}));

const setLanguage = vi.fn();
vi.mock('$lib/stores/app/language', () => {
    const store = writable('en');
    return {
        currentLanguage: {
            subscribe: store.subscribe,
            set: (v: string) => {
                store.set(v);
                setLanguage(v);
            },
        },
        // The real module re-exports LANGUAGE_OPTIONS as availableLanguages.
        availableLanguages: [
            {code: 'en', name: 'English', flag: 'EN'},
            {code: 'it', name: 'Italiano', flag: 'IT'},
        ],
    };
});

const setDirect = vi.fn();
// The record a case declares to be the built-in settings the real store falls back to when the server could not be read.
const fallbackRecord = vi.hoisted(() => ({current: null as unknown}));
// What the store already holds when the tab writes to it. Null (the store before its
// first load) unless a test says otherwise: see `beforeEach`.
const storedSettings = vi.fn<() => Record<string, unknown> | null>();
// Whether «Aggiorna» has aged what the store holds (PERF-1): `get()` still answers it, `current()` no longer does. Which
// signals age it, and what makes it current again, is `settings.test.ts`'s.
const sessionAge = vi.hoisted(() => ({aged: false}));
// A writable-based fake of the user settings store (lot UIP): the tab reads `$userSettings` for «follows the global
// default», and `updateUiPreference` is the optimistic write the real store makes: it applies the key, sends the PUT
// through the mocked client (so the body is observable as `userPut()`), takes the answer, and puts the key back on failure.
vi.mock('$lib/stores/app/settings', async () => {
    const {writable, get: storeGet} = await import('svelte/store');
    const {withUiPreference} = await import('$lib/stores/app/uiPreferences');
    const {zodiosApi} = await import('$lib/api');
    const store = writable<any>(null);
    const userSettings = {
        subscribe: store.subscribe,
        setDirect: (value: unknown) => {
            setDirect(value);
            sessionAge.aged = false;
            store.set(value);
        },
        get: () => storedSettings() ?? storeGet(store),
        // What the store holds from the server and has not aged. It reads the store, never `get()`'s stand-in above.
        current: () => {
            const value = storeGet(store);
            return value === null || value === fallbackRecord.current || sessionAge.aged ? null : value;
        },
        updateUiPreference: async (key: string, value: unknown) => {
            const before = storeGet(store);
            const previous = before?.ui_preferences?.[key] ?? null;
            if (before) store.set(withUiPreference(before, key as never, value as never));
            try {
                const response = await (zodiosApi as any).update_user_settings_endpoint_api_v1_settings_user_put({ui_preferences: {[key]: value}});
                sessionAge.aged = false;
                store.set(response);
                return true;
            } catch {
                const current = storeGet(store);
                if (current) store.set(withUiPreference(current, key as never, previous as never));
                return false;
            }
        },
        reset: () => {
            sessionAge.aged = false;
            store.set(null);
        },
    };
    return {userSettings, isFallbackUserSettings: (settings: unknown) => settings !== null && settings === fallbackRecord.current};
});

// The currency dropdown fetches its own catalogue; stub it with two entries so
// the row is drivable without any network, and inert everywhere else.
vi.mock('$lib/stores/reference/currencyStore', () => ({
    currencyStoreVersion: writable(0),
    ensureCurrenciesLoaded: vi.fn(async () => undefined),
    getAllCurrencies: () => [
        {code: 'EUR', name: 'Euro', symbol: '\u20AC', flag_emoji: '', country_codes: [], country_names: []},
        {code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '', country_codes: [], country_names: []},
    ],
    getCurrencyInfo: (code: string) => ({code, name: code, symbol: code, flag_emoji: '', country_codes: [], country_names: []}),
    isCurrenciesLoaded: () => true,
}));
vi.mock('$lib/stores/reference/fxRoutesStore', () => ({
    fxRoutesVersion: writable(0),
    ensureFxRoutesLoaded: vi.fn(async () => undefined),
    getConfiguredCurrencySet: () => new Set<string>(),
    getConfiguredPairSlugs: () => new Set<string>(),
    invalidateFxRoutes: vi.fn(),
}));

// OnboardingReplaySection has its own full behavioural coverage in
// OnboardingReplaySection.test.ts (replay/busy/error/armed-badge). Here it
// would otherwise drag in the onboarding controller, guide and appBootstrap
// singletons just to prove *placement*, so it is replaced with a one-testid
// probe — see the harness file's own doc comment.
vi.mock('$lib/features/onboarding/components/OnboardingReplaySection.svelte', async () => ({
    default: (await import('$test/harness/OnboardingReplaySectionProbe.svelte')).default,
}));

import PreferencesTab from './PreferencesTab.svelte';
import {zodiosApi} from '$lib/api';
import {locale} from '$lib/i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {userSettings} from '$lib/stores/app/settings';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import type {UserSettings} from '$lib/types';

// --- Helpers ------------------------------------------------------------

const globalGet = () => vi.mocked(zodiosApi.list_global_settings_api_v1_settings_global_get as never) as ReturnType<typeof vi.fn>;
const userGet = () => vi.mocked(zodiosApi.get_user_settings_endpoint_api_v1_settings_user_get as never) as ReturnType<typeof vi.fn>;
const userPut = () => vi.mocked(zodiosApi.update_user_settings_endpoint_api_v1_settings_user_put as never) as ReturnType<typeof vi.fn>;

/** The server's global-defaults shape: a flat list of key/value strings. */
function globalItems(over: Record<string, string> = {}) {
    return {items: Object.entries({default_language: 'en', default_currency: 'EUR', default_theme: 'auto', ...over}).map(([key, value]) => ({key, value}))};
}

/**
 * `GET /settings/user` as it answers after lot UIP: the user's own preference keys (only the ones they chose) and the
 * administrator's default of each. No `theme` at the top level.
 */
function userRead(over: {language?: string | null; base_currency?: string | null; own?: {theme?: string; chart_line_shape?: string}; defaults?: {theme?: string; chart_line_shape?: string}} = {}) {
    const {own = {}, defaults = {}, ...rest} = over;
    return {language: 'en', base_currency: 'EUR', avatar_url: null, ...rest, ui_preferences: own, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments', ...defaults}};
}

/** An axios-shaped rejection, recognised by `isAxiosError`. */
function axiosError(message: string): Error {
    return Object.assign(new Error(message), {isAxiosError: true, response: {status: 500, data: {}}});
}

/** A promise this test resolves by hand, so "in flight" is a state we control. */
function deferred<T>(): {promise: Promise<T>; resolve: (value: T) => void; reject: (reason: unknown) => void} {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

/** Mount and wait for the loading spinner to give way to the three rows. */
async function mount() {
    const utils = render(PreferencesTab);
    await waitFor(() => expect(screen.queryByTestId('preference-language')).not.toBeNull());
    // Loading hands the answer to the store once (lot UIP: the tab reads `$userSettings`); the cases below look at writes.
    setDirect.mockClear();
    return utils;
}

const languageRow = () => screen.getByTestId('preference-language');
const currencyRow = () => screen.getByTestId('preference-currency');
const themeRow = () => screen.getByTestId('preference-theme');
const lineShapeRow = () => screen.getByTestId('preference-line-shape');

/**
 * Pick a language through the `SimpleSelect` combobox. The option label is one
 * of the two this file put into the mocked `LANGUAGE_OPTIONS`, so naming it is
 * naming a value the test supplied, not a catalogue string.
 */
async function chooseLanguage(name: string) {
    await fireEvent.click(within(languageRow()).getByRole('combobox'));
    // The option renders "<flag> <label>", so the accessible name contains the
    // label rather than equalling it. The open list is a child of <body> (H6-1),
    // not of the row; only one list is open at a time.
    await fireEvent.click(await screen.findByRole('option', {name: new RegExp(name)}));
}

/** Pick a theme through the radio group — addressed by i18n key, not by label. */
async function chooseTheme(theme: 'light' | 'dark' | 'auto') {
    const key = {light: 'settings.themeLight', dark: 'settings.themeDark', auto: 'settings.themeAuto'}[theme];
    await fireEvent.click(within(themeRow()).getByRole('button', {name: key}));
}

/**
 * Pick a currency through `CurrencySearchSelect`. The two codes come from the
 * stubbed currency store above, so the option label is a value this file
 * supplied rather than anything the catalogue decides.
 */
async function chooseCurrency(code: string) {
    await fireEvent.click(within(currencyRow()).getByRole('combobox'));
    await fireEvent.click(await within(currencyRow()).findByTestId(`search-select-option-${code}`));
}

/** The per-row action buttons, keyed by their (untranslated) name key. */
function rowButton(row: HTMLElement, action: 'save' | 'undo' | 'reset'): HTMLElement | null {
    return within(row).queryByRole('button', {name: `common.${action}`});
}

/** The error banner, or null while there is nothing to report. */
function banner(): HTMLElement | null {
    return screen.queryByTestId('info-banner-error');
}

beforeEach(() => {
    currentLanguage.set('en');
    locale.set('en');
    vi.clearAllMocks();
    // clearAllMocks keeps implementations, so a stored record one test programmed would leak.
    storedSettings.mockReturnValue(null);
    // Nor may a case find the settings an earlier one loaded.
    userSettings.reset();
    fallbackRecord.current = null;
    globalGet().mockResolvedValue(globalItems() as never);
    userGet().mockResolvedValue(userRead({language: 'en', base_currency: 'EUR'}) as never);
    userPut().mockResolvedValue({} as never);
});

// =========================================================================
describe('PreferencesTab — loading', () => {
    it('shows nothing editable until both GETs have answered', async () => {
        const pending = deferred<unknown>();
        userGet().mockReturnValue(pending.promise as never);
        render(PreferencesTab);

        // isLoading gates the whole body: no row exists yet to be edited.
        expect(screen.queryByTestId('preference-language')).toBeNull();

        pending.resolve(userRead());
        await waitFor(() => expect(screen.queryByTestId('preference-language')).not.toBeNull());
    });

    it('shows all three rows once loaded', async () => {
        await mount();

        expect(languageRow()).toBeInTheDocument();
        expect(currencyRow()).toBeInTheDocument();
        expect(themeRow()).toBeInTheDocument();
    });

    it('still becomes usable when the user GET fails, rather than spinning forever', async () => {
        // `loadSettings` swallows the error and only clears isLoading in `finally`.
        // The user keeps the fallback values, which is a usable page, not a dead one.
        userGet().mockRejectedValue(axiosError('boom'));
        await mount();

        expect(themeRow()).toBeInTheDocument();
        // Nothing looks modified, because edited and original were both left at the fallback.
        expect(rowButton(themeRow(), 'save')).toBeNull();
    });

    it('falls back to the hardcoded defaults when the global GET fails', async () => {
        // FALLBACK_DEFAULTS is language=en, currency=EUR, theme=auto. The user's own
        // values are 'it'/'USD'/'dark', so every row is non-default and offers Reset.
        globalGet().mockRejectedValue(new Error('offline'));
        userGet().mockResolvedValue(userRead({language: 'it', base_currency: 'USD', own: {theme: 'dark'}}) as never);
        await mount();

        expect(rowButton(languageRow(), 'reset')).not.toBeNull();
        expect(rowButton(currencyRow(), 'reset')).not.toBeNull();
        expect(rowButton(themeRow(), 'reset')).not.toBeNull();
    });

    it('treats an empty global-settings list as no override at all', async () => {
        // `items: []` leaves every lookup undefined, so the `||` fallbacks decide —
        // the same outcome as a failed request, reached by a different branch.
        globalGet().mockResolvedValue({items: []} as never);
        userGet().mockResolvedValue(userRead({language: 'en', base_currency: 'EUR'}) as never);
        await mount();

        expect(rowButton(themeRow(), 'reset')).toBeNull();
    });

    it('follows the default theme that comes with the user settings when the user has none of their own', async () => {
        // The default theme is `ui_preference_defaults.theme` of the user GET (lot UIP): no own key, so the row follows it,
        // offers no Reset, and the saved effective theme is the default.
        userGet().mockResolvedValue(userRead({defaults: {theme: 'dark'}}) as never);
        await mount();

        expect(rowButton(themeRow(), 'reset')).toBeNull();
        expect(rowButton(themeRow(), 'save')).toBeNull();
        expect(within(themeRow()).getByTestId('preference-theme-badge-global')).toBeInTheDocument();
        expect(within(themeRow()).queryByTestId('preference-theme-badge-auto')).toBeNull();
    });

    it('an own theme equal to the default is still own: Reset is offered', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}, defaults: {theme: 'dark'}}) as never);
        await mount();

        expect(rowButton(themeRow(), 'reset')).not.toBeNull();
    });

    it('shows the row neither modified nor non-default when the user has no own theme', async () => {
        // No own key: the effective theme is the default, nothing to save, nothing to reset.
        userGet().mockResolvedValue(userRead({language: 'en', base_currency: 'EUR'}) as never);
        await mount();

        expect(rowButton(themeRow(), 'save')).toBeNull();
        expect(rowButton(themeRow(), 'reset')).toBeNull();
    });

    it('falls back to the app locale and to EUR when the server sends neither', async () => {
        // The other two `||` fallbacks in `loadSettings`: `$currentLanguage` (mocked
        // to 'en') and the literal 'EUR'. Both land on the house defaults, so no row
        // reports itself as non-default.
        userGet().mockResolvedValue(userRead({language: null, base_currency: null}) as never);
        await mount();

        expect(rowButton(languageRow(), 'reset')).toBeNull();
        expect(rowButton(currencyRow(), 'reset')).toBeNull();
    });
});

// =========================================================================
describe('PreferencesTab — a modified row offers save and undo', () => {
    it('offers neither until something changes', async () => {
        await mount();

        expect(rowButton(themeRow(), 'save')).toBeNull();
        expect(rowButton(themeRow(), 'undo')).toBeNull();
    });

    it('offers both as soon as the theme is changed', async () => {
        await mount();
        await chooseTheme('dark');

        expect(rowButton(themeRow(), 'save')).not.toBeNull();
        expect(rowButton(themeRow(), 'undo')).not.toBeNull();
    });

    it('puts the previous value back on undo, without touching the server', async () => {
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'undo')!);

        await waitFor(() => expect(rowButton(themeRow(), 'save')).toBeNull());
        expect(userPut()).not.toHaveBeenCalled();
    });

    it('reset is a draft (UIP-2): no call, the row falls back to the global default and offers save and undo', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}}) as never);
        await mount();

        await fireEvent.click(rowButton(themeRow(), 'reset')!);

        await waitFor(() => expect(rowButton(themeRow(), 'save')).not.toBeNull());
        expect(rowButton(themeRow(), 'undo')).not.toBeNull();
        expect(within(themeRow()).getByTestId('preference-theme-badge-global')).toBeInTheDocument();
        expect(userPut()).not.toHaveBeenCalled();
        expect(applyTheme).not.toHaveBeenCalled();
    });

    it('picking a theme calls neither the server nor applyTheme before Save', async () => {
        await mount();
        await chooseTheme('dark');

        expect(rowButton(themeRow(), 'save')).not.toBeNull();
        expect(userPut()).not.toHaveBeenCalled();
        expect(applyTheme).not.toHaveBeenCalled();
    });
});

// =========================================================================
describe('PreferencesTab — what a single-field save puts on the wire', () => {
    it('sends the theme alone, and applies it locally only after the request succeeds', async () => {
        const pending = deferred<unknown>();
        userPut().mockReturnValue(pending.promise as never);
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        // One key, not the whole settings object: a per-field save must not
        // resubmit the two fields the user did not touch.
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {theme: 'dark'}});
        expect(applyTheme).not.toHaveBeenCalled();

        pending.resolve({});

        await waitFor(() => expect(applyTheme).toHaveBeenCalledWith('dark'));
    });

    it('sends the language alone, and switches the app locale only after the request succeeds', async () => {
        const pending = deferred<unknown>();
        userPut().mockReturnValue(pending.promise as never);
        await mount();
        await chooseLanguage('Italiano');

        await fireEvent.click(rowButton(languageRow(), 'save')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({language: 'it'});
        expect(setLanguage).not.toHaveBeenCalled();

        pending.resolve({});

        await waitFor(() => expect(setLanguage).toHaveBeenCalledWith('it'));
    });

    it('applies the theme locally after a successful request', async () => {
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(applyTheme).toHaveBeenCalledWith('dark');
    });

    it('switches the app locale after a successful request', async () => {
        await mount();
        await chooseLanguage('Italiano');

        await fireEvent.click(rowButton(languageRow(), 'save')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({language: 'it'});
        expect(setLanguage).toHaveBeenCalledWith('it');
    });

    it('sends the base currency alone, and mirrors it into the settings store', async () => {
        await mount();
        await chooseCurrency('USD');

        await fireEvent.click(rowButton(currencyRow(), 'save')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({base_currency: 'USD'});
        // The base-currency change is the one the app caches from login, so the
        // store copy is what stops the rest of the UI showing the old currency.
        expect(setDirect).toHaveBeenCalledWith({...userRead(), language: 'en', base_currency: 'USD'});
        expect(applyTheme).not.toHaveBeenCalled();
    });

    it('mirrors what the server answered into the settings store, so the rest of the app sees the theme it now holds', async () => {
        // The PUT carries `{ui_preferences: {theme}}`; the answer carries every preference the server holds, and the store takes it.
        userPut().mockResolvedValue(userRead({own: {theme: 'dark'}}) as never);
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(setDirect).toHaveBeenCalledTimes(1));
        expect(setDirect).toHaveBeenCalledWith({...userRead({own: {theme: 'dark'}}), language: 'en', base_currency: 'EUR'});
    });

    it('publishes a saved event naming the field, and a success toast', async () => {
        await mount();
        await chooseTheme('light');
        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(notify).toHaveBeenCalledTimes(1));
        const event = notify.mock.calls[0][0];
        expect(event.name).toBe('settings.preferences.saved');
        expect(event.detail).toEqual({fields: 1, field: 'theme', value: 'light'});
        // The variant is the contract; the message is a translated sentence.
        expect(event.toast.variant).toBe('success');
    });

    it('stops offering save once the value has landed', async () => {
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(rowButton(themeRow(), 'save')!);

        // originalValues moves to the saved value, so the row is no longer modified.
        await waitFor(() => expect(rowButton(themeRow(), 'save')).toBeNull());
    });
});

// =========================================================================
describe('PreferencesTab — the settings store keeps what a save does not own', () => {
    // The store holds the user's whole settings record, and the sidebar reads the avatar
    // from it. A preference save owns three of its fields: handing `setDirect` those three
    // alone replaces the record, and the avatar is gone from the sidebar until the next
    // reload. `future_field` stands for any field this tab has never heard of.
    const STORED = {...userRead(), avatar_url: 'https://example.test/me.png', future_field: 'kept'};

    const cases: [string, () => Promise<void>, () => HTMLElement, Record<string, unknown>][] = [
        ['theme', () => chooseTheme('dark'), themeRow, {ui_preferences: {theme: 'dark'}}],
        ['language', () => chooseLanguage('Italiano'), languageRow, {language: 'it'}],
        ['base currency', () => chooseCurrency('USD'), currencyRow, {base_currency: 'USD'}],
    ];

    it.each(cases)('saving the %s keeps the avatar and every other stored field', async (_field, choose, row, saved) => {
        storedSettings.mockReturnValue({...STORED});
        // The answer of the write carries what the server now holds: for the theme, the own key.
        userPut().mockResolvedValue(saved as never);
        await mount();
        await choose();

        await fireEvent.click(rowButton(row(), 'save')!);

        await waitFor(() => expect(setDirect).toHaveBeenCalledTimes(1));
        const handed = setDirect.mock.calls[0][0];
        expect(handed, 'the avatar the sidebar reads is still in the store').toHaveProperty('avatar_url', STORED.avatar_url);
        expect(handed, 'a field the tab knows nothing about is still in the store').toHaveProperty('future_field', 'kept');
        expect(handed, 'the store carries the value just saved, and the rest as it was').toEqual({...STORED, ...saved});
    });

    it('keeps them through save all too', async () => {
        // The bulk path writes the store from its own call site, once, after the loop.
        storedSettings.mockReturnValue({...STORED});
        userPut().mockResolvedValue({ui_preferences: {theme: 'dark'}} as never);
        await mount();
        await chooseTheme('dark');
        await chooseLanguage('Italiano');
        await chooseCurrency('USD');

        await fireEvent.click(screen.getByTestId('settings-save-all'));

        await waitFor(() => expect(setDirect).toHaveBeenCalledTimes(1));
        const handed = setDirect.mock.calls[0][0];
        expect(handed, 'the avatar the sidebar reads is still in the store').toHaveProperty('avatar_url', STORED.avatar_url);
        expect(handed, 'the store carries the three values just saved, and the rest as it was').toEqual({...STORED, language: 'it', base_currency: 'USD', ui_preferences: {theme: 'dark'}});
    });
});

// =========================================================================
describe('PreferencesTab — when the save fails', () => {
    it("shows the transport's own message for an axios failure", async () => {
        userPut().mockRejectedValue(axiosError('Request failed with status code 500'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(banner()!).toHaveTextContent('Request failed with status code 500');
    });

    it('says why the server refused, when it gave a reason, and not the status code of the request', async () => {
        const refused = {status: 403, data: {detail: {code: 'read_only', message: 'Nothing is saved here.'}}};
        userPut().mockRejectedValue(Object.assign(axiosError('Request failed with status code 403'), {response: refused}));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(banner()!).toHaveTextContent('Nothing is saved here.');
        expect(banner()!).not.toHaveTextContent('status code');
    });

    it('falls back to a translated failure for anything that is not an axios error', async () => {
        userPut().mockRejectedValue(new TypeError('boom'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(banner()!).toHaveTextContent('settings.saveFailed');
    });

    it('keeps the edit on screen so the user can retry, and says nothing succeeded', async () => {
        userPut().mockRejectedValue(axiosError('nope'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(rowButton(themeRow(), 'save')).not.toBeNull();
        expect(notify).toHaveBeenCalledWith(
            expect.objectContaining({
                name: 'settings.preferences.save.failed',
                detail: {field: 'theme', reason: 'nope'},
                toast: expect.objectContaining({variant: 'error'}),
            }),
        );
    });

    it('lets the user dismiss the banner without losing the edit', async () => {
        userPut().mockRejectedValue(axiosError('nope'));
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(rowButton(themeRow(), 'save')!);
        await waitFor(() => expect(banner()).not.toBeNull());

        await fireEvent.click(within(banner()!).getByTestId('info-banner-dismiss'));

        await waitFor(() => expect(banner()).toBeNull());
        expect(rowButton(themeRow(), 'save')).not.toBeNull();
    });

    it('clears the previous error when a new attempt begins', async () => {
        userPut().mockRejectedValueOnce(axiosError('first'));
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(rowButton(themeRow(), 'save')!);
        await waitFor(() => expect(banner()).not.toBeNull());

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).toBeNull());
    });

    it('does not apply the rejected theme locally, and raises an error toast', async () => {
        userPut().mockRejectedValue(axiosError('nope'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(rowButton(themeRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(applyTheme).not.toHaveBeenCalled();
        expect(notify).toHaveBeenCalledWith(
            expect.objectContaining({
                name: 'settings.preferences.save.failed',
                detail: {field: 'theme', reason: 'nope'},
                toast: expect.objectContaining({variant: 'error'}),
            }),
        );
    });

    it('does not switch to the rejected language locally', async () => {
        userPut().mockRejectedValue(axiosError('nope'));
        await mount();
        await chooseLanguage('Italiano');

        await fireEvent.click(rowButton(languageRow(), 'save')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(setLanguage).not.toHaveBeenCalled();
    });
});

// =========================================================================
describe('PreferencesTab — save all', () => {
    /** The layout's header buttons, addressed by their (untranslated) name key. */
    const bulk = (action: 'saveAll' | 'undoAll' | 'resetAll') => screen.queryByRole('button', {name: `common.${action}`});

    it('offers no bulk action while nothing is modified', async () => {
        await mount();

        expect(bulk('saveAll')).toBeNull();
        expect(bulk('undoAll')).toBeNull();
        expect(bulk('resetAll')).toBeNull();
    });

    it('offers reset all when at least one persisted value differs from the global default', async () => {
        userGet().mockResolvedValue(userRead({language: 'it', base_currency: 'EUR'}) as never);
        await mount();

        expect(rowButton(languageRow(), 'reset')).not.toBeNull();
        expect(bulk('resetAll')).not.toBeNull();
    });

    it('does not offer reset all when every persisted value already matches the global defaults', async () => {
        await mount();

        expect(rowButton(languageRow(), 'reset')).toBeNull();
        expect(rowButton(currencyRow(), 'reset')).toBeNull();
        expect(rowButton(themeRow(), 'reset')).toBeNull();
        expect(bulk('resetAll')).toBeNull();
    });

    it('sends one request per modified field and none for the untouched ones', async () => {
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {theme: 'dark'}});
    });

    it('sends both when two fields changed, one request each', async () => {
        await mount();
        await chooseTheme('dark');
        await chooseLanguage('Italiano');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(2));
        expect(userPut()).toHaveBeenCalledWith({language: 'it'});
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {theme: 'dark'}});
    });

    it('sends only the currency when only the currency changed', async () => {
        // The bulk path is three independent `if`s, not a loop: the theme leg must
        // stay untaken, and in particular `applyTheme` must not fire for an
        // unchanged theme.
        await mount();
        await chooseCurrency('USD');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({base_currency: 'USD'});
        expect(applyTheme).not.toHaveBeenCalled();
        expect(setLanguage).not.toHaveBeenCalled();
    });

    it('sends all three, in the fixed order language, currency, theme', async () => {
        await mount();
        await chooseTheme('dark');
        await chooseLanguage('Italiano');
        await chooseCurrency('USD');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(3));
        expect(userPut().mock.calls.map((c) => c[0])).toEqual([{language: 'it'}, {base_currency: 'USD'}, {ui_preferences: {theme: 'dark'}}]);
        const event = notify.mock.calls[0][0];
        expect(event.detail).toMatchObject({fields: 3, saved: ['language', 'default_currency', 'theme'], failed: [], language: 'it', currency: 'USD', theme: 'dark'});
    });

    it('falls back to a translated failure when the bulk save trips on a non-axios error', async () => {
        userPut().mockRejectedValue(new TypeError('boom'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(banner()!).toHaveTextContent('settings.saveFailed');
        expect(notify).toHaveBeenCalledWith(
            expect.objectContaining({
                name: 'settings.preferences.save.failed',
                detail: expect.objectContaining({fields: 0, saved: [], failed: ['theme']}),
                toast: expect.objectContaining({variant: 'error'}),
            }),
        );
    });

    it('reports how many fields were actually persisted', async () => {
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(notify).toHaveBeenCalledTimes(1));
        const event = notify.mock.calls[0][0];
        expect(event.name).toBe('settings.preferences.saved');
        expect(event.detail).toMatchObject({fields: 1, saved: ['theme'], failed: [], theme: 'dark'});
        expect(event.toast.variant).toBe('success');
    });

    it('says nothing at all when the bulk save had nothing to save', async () => {
        // `saveAll` is reachable with no changes — SettingsLayout hides the button,
        // but undoAll() between click and handler, or a second click, gets here.
        // The guard is `saved.length > 0`: no request, no event, no toast.
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(bulk('undoAll')!);
        await waitFor(() => expect(bulk('saveAll')).toBeNull());

        expect(userPut()).not.toHaveBeenCalled();
        expect(notify).not.toHaveBeenCalled();
    });

    it('continues after a rejection and reports saved versus failed fields', async () => {
        userPut()
            .mockRejectedValueOnce(axiosError('down'))
            .mockResolvedValueOnce({} as never);
        await mount();
        await chooseTheme('dark');
        await chooseLanguage('Italiano');

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(banner()).not.toBeNull());
        expect(userPut()).toHaveBeenCalledTimes(2);
        expect(userPut().mock.calls.map((c) => c[0])).toEqual([{language: 'it'}, {ui_preferences: {theme: 'dark'}}]);
        expect(setLanguage).not.toHaveBeenCalled();
        expect(applyTheme).toHaveBeenCalledWith('dark');
        expect(rowButton(languageRow(), 'save')).not.toBeNull();
        expect(rowButton(themeRow(), 'save')).toBeNull();
        const event = notify.mock.calls[0][0];
        expect(event.name).toBe('settings.preferences.save.partial');
        expect(event.detail).toMatchObject({fields: 1, saved: ['theme'], failed: ['language'], reasons: {language: 'down'}});
        expect(event.toast.variant).toBe('warning');
    });

    it('puts every row back on undo all', async () => {
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(bulk('undoAll')!);

        await waitFor(() => expect(rowButton(themeRow(), 'save')).toBeNull());
        expect(bulk('saveAll')).toBeNull();
    });

    it('moves every row to its default on reset all, as drafts: nothing reaches the server', async () => {
        // Language and currency differ from the globals; the own theme and line shape go back to following the default.
        globalGet().mockResolvedValue(globalItems({default_language: 'it', default_currency: 'USD'}) as never);
        userGet().mockResolvedValue(userRead({language: 'en', base_currency: 'EUR', own: {theme: 'dark', chart_line_shape: 'steps'}, defaults: {theme: 'light'}}) as never);
        await mount();

        expect(bulk('resetAll')).not.toBeNull();
        await fireEvent.click(bulk('resetAll')!);

        await waitFor(() => expect(rowButton(themeRow(), 'save')).not.toBeNull());
        expect(rowButton(languageRow(), 'save')).not.toBeNull();
        expect(rowButton(currencyRow(), 'save')).not.toBeNull();
        expect(rowButton(lineShapeRow(), 'save')).not.toBeNull();
        expect(within(themeRow()).getByTestId('preference-theme-badge-global')).toBeInTheDocument();
        expect(within(lineShapeRow()).getByTestId('preference-line-shape-badge-global')).toBeInTheDocument();
        expect(userPut()).not.toHaveBeenCalled();
        expect(applyTheme).not.toHaveBeenCalled();
    });

    it('save all after reset all sends the language, the currency and ONE PUT with both interface keys as null', async () => {
        globalGet().mockResolvedValue(globalItems({default_language: 'it', default_currency: 'USD'}) as never);
        userGet().mockResolvedValue(userRead({language: 'en', base_currency: 'EUR', own: {theme: 'dark', chart_line_shape: 'steps'}, defaults: {theme: 'light'}}) as never);
        userPut().mockResolvedValue(userRead({language: 'it', base_currency: 'USD', defaults: {theme: 'light'}}) as never);
        await mount();

        await fireEvent.click(bulk('resetAll')!);
        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(3));
        expect(userPut().mock.calls.map((c) => c[0])).toEqual([{language: 'it'}, {base_currency: 'USD'}, {ui_preferences: {theme: null, chart_line_shape: null}}]);
        await waitFor(() => expect(applyTheme).toHaveBeenCalledWith('light'));
    });

    it('save all with theme and line shape modified sends them together in one PUT, only the modified keys', async () => {
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-spline'));

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {theme: 'dark', chart_line_shape: 'spline'}});
        const event = notify.mock.calls.map((c) => c[0]).find((e) => e.name === 'settings.preferences.saved');
        expect(event.detail).toMatchObject({fields: 2, saved: ['theme', 'chart_line_shape'], failed: [], theme: 'dark', chart_line_shape: 'spline'});
    });

    it('save all with only the line shape modified sends only chart_line_shape', async () => {
        await mount();
        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-steps'));

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {chart_line_shape: 'steps'}});
        expect(applyTheme).not.toHaveBeenCalled();
    });

    it('save all with language, currency, theme and line shape: separate language and currency PUTs, then one for the interface keys', async () => {
        await mount();
        await chooseLanguage('Italiano');
        await chooseCurrency('USD');
        await chooseTheme('light');
        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-steps'));

        await fireEvent.click(bulk('saveAll')!);

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(3));
        expect(userPut().mock.calls.map((c) => c[0])).toEqual([{language: 'it'}, {base_currency: 'USD'}, {ui_preferences: {theme: 'light', chart_line_shape: 'steps'}}]);
    });
});

// =========================================================================
describe('PreferencesTab — the category filter', () => {
    /** The desktop category nav renders one tab per category, labelled by key (project 85: `role="tab"`). */
    const navButton = (key: string) => screen.getByRole('tab', {name: key});

    it('shows all three rows under the default (no category selected)', async () => {
        await mount();

        expect(screen.queryByTestId('preference-language')).not.toBeNull();
        expect(screen.queryByTestId('preference-currency')).not.toBeNull();
        expect(screen.queryByTestId('preference-theme')).not.toBeNull();
    });

    it.each([
        ['settings.categoryDisplay', 'preference-language'],
        ['settings.categoryCurrency', 'preference-currency'],
        ['settings.categoryAppearance', 'preference-theme'],
    ])('narrows to a single row under %s', async (categoryKey, kept) => {
        await mount();

        await fireEvent.click(navButton(categoryKey));

        await waitFor(() => expect(screen.queryByTestId(kept)).not.toBeNull());
        for (const other of ['preference-language', 'preference-currency', 'preference-theme'].filter((t) => t !== kept)) {
            expect(screen.queryByTestId(other)).toBeNull();
        }
    });

    it('brings the other rows back when the filter is cleared', async () => {
        await mount();
        await fireEvent.click(navButton('settings.categoryDisplay'));
        await waitFor(() => expect(screen.queryByTestId('preference-theme')).toBeNull());

        await fireEvent.click(navButton('settings.all'));

        await waitFor(() => expect(screen.queryByTestId('preference-theme')).not.toBeNull());
    });

    it('keeps an edit made under one category when the filter moves away and back', async () => {
        await mount();
        await chooseTheme('dark');
        await fireEvent.click(navButton('settings.categoryDisplay'));
        await waitFor(() => expect(screen.queryByTestId('preference-theme')).toBeNull());

        await fireEvent.click(navButton('settings.categoryAppearance'));

        // editedValues is not rebuilt by the filter: the pending change survives.
        await waitFor(() => expect(screen.queryByTestId('preference-theme')).not.toBeNull());
        expect(rowButton(themeRow(), 'save')).not.toBeNull();
    });
});

// =========================================================================
describe('PreferencesTab — onboarding replay section placement', () => {
    /** The desktop category nav renders one tab per category, labelled by key (project 85: `role="tab"`). */
    const navButton = (key: string) => screen.getByRole('tab', {name: key});
    const onboardingProbe = () => screen.queryByTestId('onboarding-replay-section-probe');

    it('appears under the default (no category selected, i.e. "All")', async () => {
        await mount();

        expect(onboardingProbe()).not.toBeNull();
    });

    it.each(['settings.categoryDisplay', 'settings.categoryCurrency', 'settings.categoryAppearance'])('disappears under %s', async (categoryKey) => {
        await mount();

        await fireEvent.click(navButton(categoryKey));

        await waitFor(() => expect(onboardingProbe()).toBeNull());
    });

    it('appears alone (no preference row) under the onboarding category', async () => {
        await mount();

        await fireEvent.click(navButton('onboarding.settings.category'));

        await waitFor(() => expect(onboardingProbe()).not.toBeNull());
        expect(screen.queryByTestId('preference-language')).toBeNull();
        expect(screen.queryByTestId('preference-currency')).toBeNull();
        expect(screen.queryByTestId('preference-theme')).toBeNull();
    });
});

// =========================================================================
describe('PreferencesTab — Runes read boundaries', () => {
    // The layout root contains only the desktop navigation, a tablist of
    // `role="tab"` entries (project 85); the mobile trigger lives outside it.
    const category = (key: string) => within(within(screen.getByTestId('settings-layout')).getByRole('navigation')).getByRole('tab', {name: key});

    const expectInitialReadsOnly = () => {
        expect(globalGet().mock.calls).toEqual([[]]);
        expect(userGet().mock.calls).toEqual([[]]);
    };

    it('keeps exactly the two initial GETs across draft, category and live locale changes', async () => {
        await mount();
        await tick();
        expectInitialReadsOnly();

        await chooseLanguage('Italiano');
        await chooseCurrency('USD');
        await chooseTheme('dark');
        expect(screen.getByTestId('settings-save-all')).toBeEnabled();
        expectInitialReadsOnly();

        await fireEvent.click(category('settings.categoryDisplay'));
        expect(languageRow()).toBeInTheDocument();
        expect(screen.queryByTestId('preference-theme')).not.toBeInTheDocument();
        expectInitialReadsOnly();

        currentLanguage.set('it');
        locale.set('it');
        await tick();
        expect(within(languageRow()).getByRole('combobox')).toHaveTextContent('Italiano');
        expect(within(languageRow()).getByTestId('setting-save')).toBeEnabled();
        expectInitialReadsOnly();

        await fireEvent.click(category('settings.categoryAppearance'));
        expect(within(themeRow()).getByTestId('setting-save')).toBeEnabled();
        await fireEvent.click(category('settings.all'));
        expect(within(currencyRow()).getByRole('combobox')).toHaveTextContent('USD');
        expect(within(themeRow()).getByTestId('setting-save')).toBeEnabled();
        expectInitialReadsOnly();
        expect(userPut()).not.toHaveBeenCalled();
        expect(applyTheme).not.toHaveBeenCalled();
        expect(setDirect).not.toHaveBeenCalled();
    });

    it('does not let late global defaults overwrite a draft made after the user GET', async () => {
        const globals = deferred<ReturnType<typeof globalItems>>();
        const user = deferred<ReturnType<typeof userRead>>();
        globalGet().mockReturnValue(globals.promise);
        userGet().mockReturnValue(user.promise);
        render(PreferencesTab);

        await waitFor(expectInitialReadsOnly);
        user.resolve(userRead());
        await waitFor(() => expect(languageRow()).toBeInTheDocument());
        // The user GET, not Promise.all, owns the loading gate.
        expect(screen.getByTestId('settings-layout')).toHaveAttribute('data-busy', 'false');
        await chooseLanguage('Italiano');
        await chooseCurrency('USD');
        await chooseTheme('dark');
        expect(within(languageRow()).queryByTestId('setting-reset')).not.toBeInTheDocument();
        expect(screen.queryByTestId('settings-reset-all')).not.toBeInTheDocument();

        globals.resolve(globalItems({default_language: 'it', default_currency: 'USD', default_theme: 'light'}));
        // Bulk Reset depends on the persisted values versus the global defaults
        // and remains available while dirty. Its appearance proves the late
        // response was consumed; per-field Reset is intentionally hidden until
        // that field is no longer modified.
        await waitFor(() => expect(screen.getByTestId('settings-reset-all')).toBeEnabled());
        expect(within(languageRow()).getByRole('combobox')).toHaveTextContent('Italiano');
        expect(within(currencyRow()).getByRole('combobox')).toHaveTextContent('USD');
        for (const row of [languageRow(), currencyRow(), themeRow()]) {
            expect(within(row).getByTestId('setting-save')).toBeEnabled();
        }
        expect(userPut()).not.toHaveBeenCalled();
        expectInitialReadsOnly();

        // Theme has no semantic selected-value attribute. Observe the retained
        // draft at its existing write boundary, not through styling or a new seam.
        await fireEvent.click(screen.getByTestId('settings-save-all'));
        await waitFor(() =>
            expect(notify).toHaveBeenCalledWith(
                expect.objectContaining({
                    name: 'settings.preferences.saved',
                    detail: expect.objectContaining({fields: 3, saved: ['language', 'default_currency', 'theme'], failed: [], language: 'it', currency: 'USD', theme: 'dark'}),
                    toast: expect.objectContaining({variant: 'success'}),
                }),
            ),
        );
        expect(userPut().mock.calls).toEqual([[{language: 'it'}], [{base_currency: 'USD'}], [{ui_preferences: {theme: 'dark'}}]]);
        expect(setLanguage).toHaveBeenCalledWith('it');
        expect(applyTheme).toHaveBeenCalledWith('dark');
        expect(setDirect).toHaveBeenCalledWith(expect.objectContaining({language: 'it', base_currency: 'USD'}));
        expectInitialReadsOnly();
    });

    it('a remount asks the global defaults again and not the user settings it already holds, and discards only the old local draft', async () => {
        const first = await mount();
        await chooseLanguage('Italiano');
        expect(within(languageRow()).getByTestId('setting-save')).toBeEnabled();
        expectInitialReadsOnly();

        first.unmount();
        expect(screen.queryByTestId('preference-language')).not.toBeInTheDocument();
        await mount();
        await tick();

        expect(within(languageRow()).getByRole('combobox')).toHaveTextContent('English');
        expect(within(languageRow()).queryByTestId('setting-save')).not.toBeInTheDocument();
        expect(globalGet().mock.calls).toEqual([[], []]);
        expect(userGet().mock.calls).toEqual([[]]);
        expect(userPut()).not.toHaveBeenCalled();
    });
});

// =========================================================================
describe('PreferencesTab — where a preference comes from (lot UIP)', () => {
    const themeBadge = (kind: 'global' | 'auto') => within(themeRow()).queryByTestId(`preference-theme-badge-${kind}`);

    it('badges the theme Global while the user has no own theme', async () => {
        userGet().mockResolvedValue(userRead() as never);
        await mount();

        expect(themeBadge('global')).not.toBeNull();
        expect(themeBadge('global')).toHaveAttribute('data-source', 'global');
    });

    it('shows no Global badge once the user has an own theme', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}}) as never);
        await mount();

        expect(themeBadge('global')).toBeNull();
    });

    it('badges the theme Auto when the saved effective theme is auto, own or inherited', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'auto'}}) as never);
        const first = await mount();
        expect(themeBadge('auto')).not.toBeNull();
        expect(themeBadge('auto')).toHaveAttribute('data-source', 'auto');
        expect(themeBadge('global'), 'own, though auto: it does not follow the global default').toBeNull();
        first.unmount();

        userSettings.reset();
        userGet().mockResolvedValue(userRead({defaults: {theme: 'auto'}}) as never);
        await mount();
        expect(themeBadge('auto'), 'inherited auto').not.toBeNull();
        expect(themeBadge('global')).not.toBeNull();
    });

    it('shows no Auto badge when the effective theme is not auto', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'light'}}) as never);
        await mount();

        expect(themeBadge('auto')).toBeNull();
    });

    it('offers no reset on the theme row while there is no own theme, and one when there is', async () => {
        userGet().mockResolvedValue(userRead() as never);
        const first = await mount();
        expect(within(themeRow()).queryByTestId('setting-reset')).toBeNull();
        first.unmount();

        userSettings.reset();
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}}) as never);
        await mount();
        expect(within(themeRow()).getByTestId('setting-reset')).toBeInTheDocument();
    });

    it('the theme reset is a draft; its Save sends {ui_preferences: {theme: null}} once, then applies the default', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}, defaults: {theme: 'light'}}) as never);
        userPut().mockResolvedValue(userRead({defaults: {theme: 'light'}}) as never);
        await mount();

        await fireEvent.click(within(themeRow()).getByTestId('setting-reset'));
        expect(userPut()).not.toHaveBeenCalled();
        expect(themeBadge('global')).not.toBeNull();

        await fireEvent.click(within(themeRow()).getByTestId('setting-save'));

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {theme: null}});
        await waitFor(() => expect(applyTheme).toHaveBeenCalledWith('light'));
        await waitFor(() => expect(within(themeRow()).queryByTestId('setting-save')).toBeNull());
        const event = notify.mock.calls.map((c) => c[0]).find((e) => e.name === 'settings.preferences.saved');
        expect(event.detail).toEqual({fields: 1, field: 'theme', value: null});
    });

    it('the Global badge follows the theme draft: it appears on reset and goes away when a theme is picked', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'dark'}}) as never);
        await mount();
        expect(themeBadge('global')).toBeNull();

        await fireEvent.click(within(themeRow()).getByTestId('setting-reset'));
        await waitFor(() => expect(themeBadge('global')).not.toBeNull());

        await chooseTheme('light');
        await waitFor(() => expect(themeBadge('global')).toBeNull());
        expect(userPut()).not.toHaveBeenCalled();
    });

    it('the Auto badge follows the theme draft, including the inherited default', async () => {
        userGet().mockResolvedValue(userRead({own: {theme: 'light'}, defaults: {theme: 'auto'}}) as never);
        await mount();
        expect(themeBadge('auto')).toBeNull();

        await chooseTheme('auto');
        await waitFor(() => expect(themeBadge('auto')).not.toBeNull());

        await fireEvent.click(within(themeRow()).getByTestId('setting-undo'));
        await waitFor(() => expect(themeBadge('auto')).toBeNull());
        await fireEvent.click(within(themeRow()).getByTestId('setting-reset'));
        await waitFor(() => expect(themeBadge('global')).not.toBeNull());
        expect(themeBadge('auto'), 'null follows the default, which is auto').not.toBeNull();
    });

    it('a failed theme PUT does not apply the theme and keeps the draft', async () => {
        userPut().mockRejectedValue(axiosError('nope'));
        await mount();
        await chooseTheme('dark');

        await fireEvent.click(within(themeRow()).getByTestId('setting-save'));

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(banner()).not.toBeNull());
        expect(applyTheme).not.toHaveBeenCalled();
        expect(within(themeRow()).getByTestId('setting-save')).toBeInTheDocument();
    });

    it('picking a line shape is a draft: no PUT, save and undo appear, the picker shows the pick', async () => {
        await mount();

        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-steps'));

        await waitFor(() => expect(within(lineShapeRow()).queryByTestId('setting-save')).not.toBeNull());
        expect(within(lineShapeRow()).queryByTestId('setting-undo')).not.toBeNull();
        expect(within(lineShapeRow()).getByTestId('preference-line-shape-picker')).toHaveAttribute('data-value', 'steps');
        expect(within(lineShapeRow()).queryByTestId('preference-line-shape-badge-global')).toBeNull();
        expect(userPut()).not.toHaveBeenCalled();
    });

    it('the line shape row Save sends exactly {ui_preferences: {chart_line_shape}} once', async () => {
        userPut().mockResolvedValue(userRead({own: {chart_line_shape: 'spline'}}) as never);
        await mount();
        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-spline'));

        await fireEvent.click(within(lineShapeRow()).getByTestId('setting-save'));

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {chart_line_shape: 'spline'}});
        await waitFor(() => expect(within(lineShapeRow()).queryByTestId('setting-save')).toBeNull());
        const event = notify.mock.calls.map((c) => c[0]).find((e) => e.name === 'settings.preferences.saved');
        expect(event.detail).toEqual({fields: 1, field: 'chart_line_shape', value: 'spline'});
        expect(applyTheme).not.toHaveBeenCalled();
    });

    it('undo on the line shape row restores the saved value without a call', async () => {
        userGet().mockResolvedValue(userRead({own: {chart_line_shape: 'steps'}}) as never);
        await mount();
        await fireEvent.click(within(lineShapeRow()).getByTestId('preference-line-shape-picker-spline'));

        await fireEvent.click(within(lineShapeRow()).getByTestId('setting-undo'));

        await waitFor(() => expect(within(lineShapeRow()).queryByTestId('setting-save')).toBeNull());
        expect(within(lineShapeRow()).getByTestId('preference-line-shape-picker')).toHaveAttribute('data-value', 'steps');
        expect(userPut()).not.toHaveBeenCalled();
    });

    it('badges the line shape Global while the user has none of their own, and offers no reset', async () => {
        userGet().mockResolvedValue(userRead() as never);
        await mount();

        expect(within(lineShapeRow()).getByTestId('preference-line-shape-badge-global')).toBeInTheDocument();
        expect(within(lineShapeRow()).queryByTestId('setting-reset')).toBeNull();
    });

    it('shows no Global badge on the line shape once the user has chosen one, and offers reset', async () => {
        userGet().mockResolvedValue(userRead({own: {chart_line_shape: 'steps'}}) as never);
        await mount();

        expect(within(lineShapeRow()).queryByTestId('preference-line-shape-badge-global')).toBeNull();
        expect(within(lineShapeRow()).getByTestId('setting-reset')).toBeInTheDocument();
    });

    it('the line shape reset is a draft: no call, the badge comes back, Save then sends chart_line_shape null', async () => {
        userGet().mockResolvedValue(userRead({own: {chart_line_shape: 'steps'}, defaults: {chart_line_shape: 'spline'}}) as never);
        userPut().mockResolvedValue(userRead({defaults: {chart_line_shape: 'spline'}}) as never);
        await mount();

        await fireEvent.click(within(lineShapeRow()).getByTestId('setting-reset'));

        await waitFor(() => expect(within(lineShapeRow()).getByTestId('preference-line-shape-badge-global')).toBeInTheDocument());
        expect(within(lineShapeRow()).getByTestId('preference-line-shape-picker')).toHaveAttribute('data-value', 'spline');
        expect(userPut()).not.toHaveBeenCalled();

        await fireEvent.click(within(lineShapeRow()).getByTestId('setting-save'));

        await waitFor(() => expect(userPut()).toHaveBeenCalledTimes(1));
        expect(userPut()).toHaveBeenCalledWith({ui_preferences: {chart_line_shape: null}});
        await waitFor(() => expect(within(lineShapeRow()).queryByTestId('setting-reset')).toBeNull());
    });
});

// =========================================================================
describe('PreferencesTab — the settings the session already holds (PERF-1)', () => {
    const language = () => within(languageRow()).getByRole('combobox');
    const currency = () => within(currencyRow()).getByRole('combobox');

    it('shows what the session holds from the server, and asks only the global defaults', async () => {
        userSettings.setDirect(userRead({language: 'it', base_currency: 'USD', own: {theme: 'dark'}}) as unknown as UserSettings);

        await mount();

        expect(language()).toHaveTextContent('Italiano');
        expect(currency()).toHaveTextContent('USD');
        expect(within(themeRow()).queryByTestId('preference-theme-badge-global'), 'the own theme held').toBeNull();
        expect(screen.queryByTestId('setting-save'), 'nothing looks edited').toBeNull();
        expect(userGet()).not.toHaveBeenCalled();
        expect(globalGet()).toHaveBeenCalledTimes(1);
    });

    it('asks the server when what the session holds are the built-in fallback settings', async () => {
        const fallback = userRead();
        fallbackRecord.current = fallback;
        userSettings.setDirect(fallback as unknown as UserSettings);
        userGet().mockResolvedValue(userRead({language: 'it', base_currency: 'USD'}) as never);

        await mount();

        expect(language()).toHaveTextContent('Italiano');
        expect(userGet()).toHaveBeenCalledTimes(1);
    });

    it('asks the server once «Aggiorna» has aged what the session holds, and the store adopts the answer', async () => {
        const held = {...userRead({language: 'en', base_currency: 'EUR'}), future_field: 'kept'};
        userSettings.setDirect(held as unknown as UserSettings);
        sessionAge.aged = true;
        const answer = userRead({language: 'it', base_currency: 'USD'});
        userGet().mockResolvedValue(answer as never);

        await mount();

        expect(userGet(), 'the aged settings were shown as current').toHaveBeenCalledTimes(1);
        expect(language()).toHaveTextContent('Italiano');
        expect(currency()).toHaveTextContent('USD');
        // Over what was held: a key the answer does not carry is kept.
        expect(userSettings.get()).toEqual({...held, ...answer});
        expect(userSettings.current(), 'what was just read is current again').toBe(userSettings.get());
    });

    it('an answer that arrives after the account changed is not handed to the new account', async () => {
        transitionClientSession('preferences-tab-late-a');
        const late = deferred<unknown>();
        userGet().mockReturnValue(late.promise as never);
        render(PreferencesTab);
        await waitFor(() => expect(userGet(), 'precondition: the read is out').toHaveBeenCalledTimes(1));

        // The real store resets itself on this; the stand-in is emptied by hand.
        transitionClientSession('preferences-tab-late-b');
        userSettings.reset();
        setDirect.mockClear();
        late.resolve(userRead({language: 'it', base_currency: 'USD'}));
        // A macrotask boundary: everything the answer sets off has run.
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect(setDirect, 'one account was handed the settings of another').not.toHaveBeenCalled();
        expect(userSettings.get()).toBeNull();
    });
});
