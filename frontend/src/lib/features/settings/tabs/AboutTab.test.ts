// @vitest-environment jsdom
/**
 * AboutTab — component test (Vitest + jsdom).
 *
 * The diagnostics page: version and platform facts, the installed plugin
 * inventory, the per-plugin-system discovery report, and the "copy for issue"
 * payload a user pastes into a bug report.
 *
 * Why a component test and not an E2E. Almost everything interesting here is a
 * *shape* question — what the clipboard string contains, whether an empty
 * provider list hides its section, whether a signal without a docs path degrades
 * from a link to a plain box — and the shapes come from seven endpoints that are
 * each `.catch()`-guarded independently. Making the real backend return "FX
 * providers listed, asset providers 500" is not something an E2E can ask for;
 * here it is one line. The same goes for the client-side facts (`devicePixelRatio`,
 * the stored theme, the stored locale), which a browser test would have to accept
 * rather than choose.
 *
 * On not asserting translated text. `$lib/i18n` is mocked with an identity
 * translator, so every label renders as its own i18n key. Two places are asserted
 * on literal English anyway, and deliberately: the clipboard payload is
 * *specified* to be always-English (`THEME_LABELS[…].en`, `'Docker'`/`'Local'`)
 * because it is meant to be pasted into an issue read by maintainers, so the
 * English words are the contract, not a translation.
 *
 * The lists last the session (PERF-1): the About page opened again asks `GET /system/info` and the plugin
 * diagnostics, and none of its six lists; a list another consumer already read is not asked again; a failed one is;
 * «Aggiorna», an account change and a plugin settings write read the four plugin lists again. So every case starts
 * with nothing held (`forgetLists()`), and a case that mounts twice over different answers forgets in between.
 *
 * What it deliberately does NOT assert:
 *   - the layout of the two dependency tables beyond "the rows I supplied are
 *     listed"; the grid is presentation.
 *   - `scrollOnOverflow` / `Tooltip` behaviour — separate components, separate lane.
 *   - the exact `Generated:` timestamp, which is `new Date().toISOString()`; the
 *     assertion is that the line is present, not what it says.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable, writable} from 'svelte/store';
import {fireEvent, render, screen, waitFor, within} from '$test/component';

// --- Mocks --------------------------------------------------------------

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
        LOCALE_NAMES: {en: 'English', it: 'Italiano', fr: 'Français', es: 'Español'},
        LOCALE_FLAGS: {en: 'EN', it: 'IT'},
        LANGUAGE_OPTIONS: [{code: 'en', name: 'English', flag: 'EN'}],
        initI18n: () => undefined,
        saveLocalePreference: () => undefined,
    };
});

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

const storedTheme = vi.fn<() => 'light' | 'dark' | 'auto'>(() => 'light');
const resolvedTheme = vi.fn<() => 'light' | 'dark'>(() => 'light');
vi.mock('$lib/stores/app/themeStore', () => ({
    getStoredThemePreference: () => storedTheme(),
    getCurrentResolvedTheme: () => resolvedTheme(),
    applyTheme: vi.fn(),
}));

const registeredSignals = vi.fn<() => unknown[]>(() => []);
// The interface language's store, reduced to a plain writable: the real one would also switch svelte-i18n's dictionary,
// and the cases here read keys.
const language = vi.hoisted(() => ({store: null as null | {set: (value: string) => void}}));
vi.mock('$lib/stores/app/language', async (importOriginal) => {
    const {writable} = await import('svelte/store');
    const currentLanguage = writable('en');
    language.store = currentLanguage;
    return {...(await importOriginal<typeof import('$lib/stores/app/language')>()), currentLanguage};
});

vi.mock('$lib/features/signals/registry', () => ({getRegisteredSignalTypes: () => registeredSignals(), getLocalSignalDefinitions: () => []}));

// The catalogue mapper is a strict translator with its own rules and its own
// tests; what AboutTab owns is what it does with the *result*. Mocking it to a
// pass-through keeps this file honest about which contract it is checking.
vi.mock('$lib/features/signals/catalogMapper', () => ({mapBackendSignalDefinition: (raw: unknown) => raw, mergeSignalDefinitions: (remote: unknown[] | undefined, local: unknown[]) => [...(remote ?? []), ...local]}));

// The signal catalogues' store is one per session of the page, with no way back to empty: each case gets a store of its
// own, behind the same export.
const signalStore = vi.hoisted(() => ({fresh: () => {}}));
vi.mock('$lib/features/signals/signalCatalogStore.svelte', async (importOriginal) => {
    const original = await importOriginal<typeof import('$lib/features/signals/signalCatalogStore.svelte')>();
    let current = new original.SignalCatalogStore();
    signalStore.fresh = () => {
        current = new original.SignalCatalogStore();
    };
    return {
        ...original,
        signalCatalogStore: {
            load: (domain: 'asset' | 'fx', force?: boolean) => current.load(domain, force),
            definitions: (domain: 'asset' | 'fx') => current.definitions(domain),
            error: (domain: 'asset' | 'fx') => current.error(domain),
            isLoading: (domain: 'asset' | 'fx') => current.isLoading(domain),
        },
    };
});

import AboutTab from './AboutTab.svelte';
import {zodiosApi} from '$lib/api';
import {changelogModal} from '$lib/features/changelog/changelogModalStore.svelte';
import {loadProfileSources} from '$lib/features/assets/profile/profileSources';
import {savePluginSettings} from '$lib/features/plugin-settings/pluginSettingsApi';
import {signalCatalogStore} from '$lib/features/signals/signalCatalogStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {ensurePluginIconsLoaded} from '$lib/utils/broker/brokerHelpers';
import {ensureAssetProvidersCached} from '$lib/utils/providerHelpers';

// --- Fixtures -----------------------------------------------------------

const SYSTEM_INFO = {
    app_version: '2.4.1',
    python_version: '3.12.2',
    os_name: 'Linux',
    os_version: '6.8.0',
    platform: 'Linux-6.8.0-x86_64',
    deployment_mode: 'local',
    backend_dependencies: [{name: 'fastapi', version: '0.115.0'}],
    frontend_dependencies: [{name: 'svelte', version: '5.0.0'}],
};

const api = {
    sys: () => vi.mocked(zodiosApi.get_system_info_api_v1_system_info_get as never) as ReturnType<typeof vi.fn>,
    asset: () => vi.mocked(zodiosApi.list_providers_api_v1_assets_provider_get as never) as ReturnType<typeof vi.fn>,
    fx: () => vi.mocked(zodiosApi.list_providers_api_v1_fx_providers_get as never) as ReturnType<typeof vi.fn>,
    brim: () => vi.mocked(zodiosApi.list_plugins_api_v1_brokers_import_plugins_get as never) as ReturnType<typeof vi.fn>,
    diag: () => vi.mocked(zodiosApi.get_plugin_diagnostics_api_v1_system_plugin_diagnostics_get as never) as ReturnType<typeof vi.fn>,
    enrichers: () => vi.mocked(zodiosApi.list_enrichers_api_v1_assets_enrichers_get as never) as ReturnType<typeof vi.fn>,
    assetSignals: () => vi.mocked(zodiosApi.list_asset_signal_catalog_api_v1_assets_prices_signals_get as never) as ReturnType<typeof vi.fn>,
    fxSignals: () => vi.mocked(zodiosApi.list_fx_signal_catalog_api_v1_fx_currencies_signals_get as never) as ReturnType<typeof vi.fn>,
};

/** A catalogue entry as AboutTab sees it, i.e. already through the mapper. */
function backendSignal(type: string, extra: Record<string, unknown> = {}) {
    return {type, displayName: type.toUpperCase(), icon: type.slice(0, 1).toUpperCase(), category: 'trend', ...extra};
}

let accounts = 0;
const nextAccount = () => transitionClientSession(`about-tab-${++accounts}`);

/** Nothing of an earlier mount held: another account for the plugin lists, an empty store for the signal catalogues. */
function forgetLists() {
    nextAccount();
    signalStore.fresh();
}

const writeText = vi.fn(async (_text: string) => undefined);

/**
 * The clipboard surface, stubbed per test and put back after it. jsdom has none of
 * `navigator.clipboard`, `window.isSecureContext`, `document.execCommand`: each stub
 * is an own property, and `restoreStubs()` (in `afterEach`) deletes it again — or
 * restores what was there — newest first.
 */
const stubbed: {target: object; key: string; before: PropertyDescriptor | undefined}[] = [];

function stubProperty(target: object, key: string, value: unknown) {
    stubbed.push({target, key, before: Object.getOwnPropertyDescriptor(target, key)});
    Object.defineProperty(target, key, {value, configurable: true, writable: true});
}

function restoreStubs() {
    for (const {target, key, before} of stubbed.splice(0).reverse()) {
        if (before) Object.defineProperty(target, key, before);
        else Reflect.deleteProperty(target, key);
    }
}

/**
 * Plain HTTP as Chromium presents it: not a secure context, and no
 * `navigator.clipboard` at all. The legacy `execCommand('copy')` succeeds and
 * records what the hidden textarea held at that moment.
 */
function onPlainHttp() {
    const captured: (string | undefined)[] = [];
    const execCommand = vi.fn((_command: string) => {
        captured.push(document.querySelector('textarea')?.value);
        return true;
    });
    stubProperty(window, 'isSecureContext', false);
    stubProperty(navigator, 'clipboard', undefined);
    stubProperty(document, 'execCommand', execCommand);
    return {execCommand, captured};
}

/**
 * A local-storage stand-in. jsdom under this Node build exposes no usable
 * `localStorage`, so the test owns one. The tab does not read the language from
 * it: it shows and reports the one in force, chosen or not.
 */
const stored = new Map<string, string>();
const localStorageStub = {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => void stored.set(key, String(value)),
    removeItem: (key: string) => void stored.delete(key),
    clear: () => stored.clear(),
    key: (index: number) => [...stored.keys()][index] ?? null,
    get length() {
        return stored.size;
    },
};
/** A picked language, as the app leaves it: the stored word and the store. */
const setLocale = (locale: string) => {
    stored.set('librefolio-locale', locale);
    language.store?.set(locale);
};

/** Mount and wait for the seven-call `Promise.all` on mount to have settled. */
async function mount() {
    const utils = render(AboutTab);
    await waitFor(() => expect(screen.queryByTestId('about-plugin-diagnostics')).not.toBeNull());
    return utils;
}

const copyButton = () => screen.getByRole('button', {name: /settings\.copyForIssue|common\.copied/});
const diagnosticsFor = (system: string) => screen.getByTestId(`about-plugin-diagnostics-${system}`);

beforeEach(() => {
    vi.clearAllMocks();
    forgetLists();
    stored.clear();
    language.store?.set('en');
    Object.defineProperty(globalThis, 'localStorage', {value: localStorageStub, configurable: true, writable: true});
    Object.defineProperty(window, 'localStorage', {value: localStorageStub, configurable: true, writable: true});
    api.sys().mockResolvedValue(SYSTEM_INFO as never);
    api.asset().mockResolvedValue([] as never);
    api.fx().mockResolvedValue([] as never);
    api.brim().mockResolvedValue([] as never);
    api.diag().mockResolvedValue([] as never);
    api.enrichers().mockResolvedValue({enrichers: [], default_order: {}} as never);
    api.assetSignals().mockResolvedValue({items: []} as never);
    api.fxSignals().mockResolvedValue({items: []} as never);
    registeredSignals.mockReturnValue([]);
    storedTheme.mockReturnValue('light');
    resolvedTheme.mockReturnValue('light');
    stubProperty(navigator, 'clipboard', {writeText});
    // The browser exposes `navigator.clipboard` only in a secure context, and says so here.
    stubProperty(window, 'isSecureContext', true);
});

afterEach(() => {
    vi.useRealTimers();
    restoreStubs();
});

// =========================================================================
describe('AboutTab — loading and the version header', () => {
    it('shows an ellipsis for the version until the server answers', async () => {
        // The header is rendered outside the loading gate, so it needs its own
        // placeholder — this pins that it has one rather than rendering "undefined".
        let release!: (v: unknown) => void;
        api.sys().mockReturnValue(new Promise((res) => (release = res)) as never);
        render(AboutTab);

        expect(screen.getByTestId('about-version')).toHaveTextContent('...');

        release(SYSTEM_INFO);
        await waitFor(() => expect(screen.getByTestId('about-version')).toHaveTextContent('2.4.1'));
    });

    it('keeps the copy button unusable while there is nothing to copy', async () => {
        let release!: (v: unknown) => void;
        api.sys().mockReturnValue(new Promise((res) => (release = res)) as never);
        render(AboutTab);

        expect(copyButton()).toBeDisabled();

        release(SYSTEM_INFO);
        await waitFor(() => expect(copyButton()).toBeEnabled());
    });

    it('leaves the diagnostics grid out entirely when the system call fails', async () => {
        // `get_system_info` is the one call in the `Promise.all` with no
        // per-call `.catch()`, so its rejection aborts the whole block: no
        // system facts, no plugin inventory, and a permanently disabled button.
        api.sys().mockRejectedValue(new Error('boom'));
        await mount();

        expect(copyButton()).toBeDisabled();
        expect(screen.getByTestId('about-version')).toHaveTextContent('...');
        // No system facts at all: the whole `{:else if systemInfo}` grid is gone.
        expect(screen.queryByText('settings.appVersion')).toBeNull();
        expect(screen.queryByText('settings.deploymentMode')).toBeNull();
        // The page itself still renders: the links and the credits are static.
        expect(screen.getByTestId('about-tab')).toBeInTheDocument();
    });

    it('leaves the diagnostics grid out for a version-only answer, and still lists the providers', async () => {
        // Without a valid session `GET /system/info` answers `{app_version}` only
        // (`SystemInfoPublicResponse`). Unlike the rejection above the call resolves,
        // so the rest of the `try` runs, and the `'python_version' in sysInfo` guard is
        // what turns the answer into "no report".
        //
        // Why the guard matters, reasoned rather than shown. Cast to the full shape, the
        // same answer passes both `{#if systemInfo}` gates, and the credits block reads
        // `systemInfo.backend_dependencies.length` on an object without the field. The
        // TypeError comes from a render effect, after `onMount` has left its `try`/`catch`:
        // nothing in the component absorbs it, and Vitest reports an uncaught exception
        // that fails the run even when the test itself passes, which is why no test here
        // provokes it. The state before the throw is what the assertions below reject: on
        // the unguarded version the grid label renders and the copy button is enabled.
        api.sys().mockResolvedValue({app_version: 'v1.2.3'} as never);
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance'}] as never);
        api.fx().mockResolvedValue([{code: 'ecb', name: 'European Central Bank'}] as never);
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO'}] as never);
        await mount();

        // The provider lists are assigned after the guard, in the same `try`: their
        // presence shows the block ran to its end instead of landing in the `catch`.
        expect(screen.getByText('Yahoo Finance')).toBeInTheDocument();
        expect(screen.getByText('European Central Bank')).toBeInTheDocument();
        expect(screen.getByText('DEGIRO')).toBeInTheDocument();

        expect(copyButton()).toBeDisabled();
        expect(screen.queryByText('settings.appVersion')).toBeNull();
        expect(screen.queryByText('settings.deploymentMode')).toBeNull();
        // Each dependency summary reads "label (count)", hence a pattern rather than the bare key.
        expect(screen.queryByText(/settings\.backendLibraries/)).toBeNull();
        expect(screen.queryByText(/settings\.frontendLibraries/)).toBeNull();
        // The header is left unasserted: the answer does carry a version, and whether
        // the tab shows it without a report is a separate choice from this guard.
    });

    it('still shows the system facts when only the provider lists fail', async () => {
        // Each secondary call carries its own `.catch(() => [])`, which is what
        // makes a half-broken backend degrade instead of blanking the page.
        api.asset().mockRejectedValue(new Error('no assets'));
        api.fx().mockRejectedValue(new Error('no fx'));
        api.brim().mockRejectedValue(new Error('no brim'));
        api.diag().mockRejectedValue(new Error('no diagnostics'));
        api.assetSignals().mockRejectedValue(new Error('no signals'));
        api.fxSignals().mockRejectedValue(new Error('no fx signals'));

        await mount();

        expect(screen.getByTestId('about-version')).toHaveTextContent('2.4.1');
        expect(copyButton()).toBeEnabled();
        // All four systems report "ok", because a failed *diagnostics* call is
        // not the same as a failed plugin.
        for (const system of ['asset', 'fx', 'brim', 'signals']) {
            expect(diagnosticsFor(system)).toHaveAttribute('data-status', 'ok');
        }
    });
});

// =========================================================================
describe("AboutTab — the version opens the app's changelog window (A-CL1)", () => {
    // The developer's decision (A-CL1): one changelog window for the whole app, the one the Sidebar mounts, and two
    // entry points that open it through the shared `changelogModal` state — the sidebar's version and this tab's. The
    // tab used to draw a second window of its own, which could stay «loading» for good. That the Sidebar draws the
    // window the shared state opens is `Sidebar.changelog.test.ts`. The shared state is the real store, put back closed
    // after each case.
    afterEach(() => {
        changelogModal.close();
    });

    // red until A-CL1
    it("a click on the version opens the app's changelog window, and the tab draws none of its own", async () => {
        await mount();
        expect(changelogModal.open, 'precondition: the shared changelog window starts closed').toBe(false);

        await fireEvent.click(screen.getByTestId('about-version'));

        // Soft: the red must show both halves — the shared state that stays closed, and the tab's own window.
        expect.soft(changelogModal.open, "the version opens the app's changelog window").toBe(true);
        // The window belongs to the app shell: the tab, drawn and clicked, holds none.
        expect(screen.getByTestId('about-tab')).toBeInTheDocument();
        expect(screen.queryByTestId('changelog-modal'), 'the About tab draws no changelog window of its own').not.toBeInTheDocument();
    });
});

// =========================================================================
describe('AboutTab — the system facts it reports', () => {
    it('names the deployment mode by its own label, not by the raw enum', async () => {
        await mount();

        expect(screen.getByText('settings.deploymentMode').closest('div')!.parentElement).toHaveTextContent('settings.deploymentModeLocal');
    });

    it('switches the deployment label for a container install', async () => {
        api.sys().mockResolvedValue({...SYSTEM_INFO, deployment_mode: 'docker'} as never);
        await mount();

        expect(screen.getByText('settings.deploymentMode').closest('div')!.parentElement).toHaveTextContent('settings.deploymentModeDocker');
    });

    it('reports the stored theme preference on its own', async () => {
        storedTheme.mockReturnValue('dark');
        resolvedTheme.mockReturnValue('dark');
        await mount();

        const row = screen.getByText('settings.theme').closest('div')!.parentElement!;
        expect(row).toHaveTextContent('settings.themeDark');
        // "auto" is the only preference that also names what it resolved to.
        expect(row).not.toHaveTextContent('(');
    });

    it('adds the resolved theme in brackets when the preference is automatic', async () => {
        storedTheme.mockReturnValue('auto');
        resolvedTheme.mockReturnValue('dark');
        await mount();

        const row = screen.getByText('settings.theme').closest('div')!.parentElement!;
        expect(row).toHaveTextContent('settings.themeAuto');
        expect(row).toHaveTextContent('(settings.themeDark)');
    });

    it('falls back to English when no locale was ever stored', async () => {
        await mount();

        expect(screen.getByText('settings.language').closest('div')!.parentElement).toHaveTextContent('English');
    });

    it('reports the language in force by its display name', async () => {
        setLocale('it');
        await mount();

        expect(screen.getByText('settings.language').closest('div')!.parentElement).toHaveTextContent('Italiano');
    });

    it('lists the dependencies the server sent, both sides', async () => {
        await mount();

        expect(screen.getByText('fastapi')).toBeInTheDocument();
        expect(screen.getByText('svelte')).toBeInTheDocument();
    });
});

// =========================================================================
describe('AboutTab — copy for issue', () => {
    it('puts the facts on the clipboard in the always-English report form', async () => {
        setLocale('it');
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance'}] as never);
        api.fx().mockResolvedValue([{code: 'ecb', name: 'European Central Bank'}] as never);
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO'}] as never);
        await mount();

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
        const payload = writeText.mock.calls[0][0];
        expect(payload).toContain('App Version: 2.4.1');
        expect(payload).toContain('Python: 3.12.2');
        expect(payload).toContain('OS: Linux 6.8.0');
        expect(payload).toContain('Platform: Linux-6.8.0-x86_64');
        // Always English, on purpose: this text is pasted into a GitHub issue.
        expect(payload).toContain('Deployment Mode: Local');
        expect(payload).toContain('Theme: Light');
        expect(payload).toContain('Language: Italiano (it)');
        expect(payload).toContain('  - fastapi: 0.115.0');
        expect(payload).toContain('  - svelte: 5.0.0');
        expect(payload).toContain('  - Yahoo Finance');
        expect(payload).toContain('  - European Central Bank');
        expect(payload).toContain('  - DEGIRO');
        expect(payload).toContain('Generated: ');
    });

    it('reports the language seen, not English, when none was ever chosen (FM-4b)', async () => {
        // Nothing stored: the interface follows the browser's language, here Italian.
        language.store?.set('it');
        await mount();
        expect(stored.has('librefolio-locale')).toBe(false);
        expect(screen.getByText('settings.language').closest('div')!.parentElement).toHaveTextContent('Italiano');

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
        expect(writeText.mock.calls[0][0]).toContain('Language: Italiano (it)');
    });

    it('reports the language seen when another one is stored (FM-4b)', async () => {
        // What is stored and what is on screen part when the browser refuses the write that follows a choice.
        stored.set('librefolio-locale', 'it');
        language.store?.set('fr');
        await mount();
        expect(screen.getByText('settings.language').closest('div')!.parentElement).toHaveTextContent('Français');

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
        expect(writeText.mock.calls[0][0]).toContain('Language: Français (fr)');
    });

    it('says Docker in the report when that is how it runs', async () => {
        api.sys().mockResolvedValue({...SYSTEM_INFO, deployment_mode: 'docker'} as never);
        await mount();

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalled());
        expect(writeText.mock.calls[0][0]).toContain('Deployment Mode: Docker');
    });

    it('spells out both halves of an automatic theme', async () => {
        storedTheme.mockReturnValue('auto');
        resolvedTheme.mockReturnValue('dark');
        await mount();

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalled());
        expect(writeText.mock.calls[0][0]).toContain('Theme: Auto (Dark)');
    });

    it('names a fixed preference without brackets', async () => {
        storedTheme.mockReturnValue('dark');
        resolvedTheme.mockReturnValue('light');
        await mount();

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalled());
        const payload = writeText.mock.calls[0][0];
        expect(payload).toContain('Theme: Dark\n');
    });

    it('confirms the copy, then takes the confirmation back after two seconds', async () => {
        vi.useFakeTimers();
        render(AboutTab);
        await vi.waitFor(() => expect(screen.queryByTestId('about-plugin-diagnostics')).not.toBeNull());

        await fireEvent.click(copyButton());
        await vi.waitFor(() => expect(screen.queryByRole('button', {name: 'common.copied'})).not.toBeNull());

        await vi.advanceTimersByTimeAsync(1_900);
        expect(screen.queryByRole('button', {name: 'common.copied'})).not.toBeNull();

        await vi.advanceTimersByTimeAsync(200);
        await vi.waitFor(() => expect(screen.queryByRole('button', {name: 'settings.copyForIssue'})).not.toBeNull());
    });

    it('copies the report through the legacy path on plain HTTP, and confirms the copy', async () => {
        await mount();
        // No textarea on the page before the click: the one the stub reads can only be the copy's.
        expect(document.querySelector('textarea')).toBeNull();
        const http = onPlainHttp();

        await fireEvent.click(screen.getByTestId('about-copy-report'));

        await waitFor(() => expect(http.execCommand).toHaveBeenCalledTimes(1));
        expect(http.execCommand).toHaveBeenCalledWith('copy');
        expect(http.captured).toHaveLength(1);
        expect(http.captured[0]).toContain('App Version: 2.4.1');
        await waitFor(() => expect(screen.queryByRole('button', {name: 'common.copied'})).not.toBeNull());
        expect(document.querySelector('textarea')).toBeNull();
    });
});

// =========================================================================
describe('AboutTab — the installed plugin inventory', () => {
    // Each section header reads "label (count)", so no element's text equals the bare key, whether the section is there
    // or not: an exact query for it can never fail. These patterns find the header; each absence check below first
    // proves, on a render with something installed, that the very same pattern does find it.
    const assetHeader = /settings\.assetProviders/;
    const fxHeader = /settings\.fxProviders/;
    const importHeader = /settings\.importPlugins/;

    /** The positive control: one entry in every list shows all three headers. Unmounted, so the next render is alone. */
    async function expectHeadersFoundWhenInstalled() {
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance'}] as never);
        api.fx().mockResolvedValue([{code: 'ecb', name: 'European Central Bank'}] as never);
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO'}] as never);
        const installed = await mount();
        for (const header of [assetHeader, fxHeader, importHeader]) {
            expect(screen.getByText(header)).toBeInTheDocument();
        }
        installed.unmount();
    }

    it('omits a provider section entirely when nothing is installed', async () => {
        await expectHeadersFoundWhenInstalled();
        forgetLists();
        api.asset().mockResolvedValue([] as never);
        api.fx().mockResolvedValue([] as never);
        api.brim().mockResolvedValue([] as never);
        await mount();

        expect(screen.queryByText(assetHeader)).toBeNull();
        expect(screen.queryByText(fxHeader)).toBeNull();
        expect(screen.queryByText(importHeader)).toBeNull();
    });

    it('shows each section only when its own list has something in it', async () => {
        await expectHeadersFoundWhenInstalled();
        forgetLists();
        api.asset().mockResolvedValue([] as never);
        api.fx().mockResolvedValue([{code: 'ecb', name: 'European Central Bank'}] as never);
        api.brim().mockResolvedValue([] as never);
        await mount();

        expect(screen.getByText('European Central Bank')).toBeInTheDocument();
        // The other two are still empty and still absent: the three sections are
        // independent, not one block.
        expect(screen.queryByText(assetHeader)).toBeNull();
        expect(screen.queryByText(importHeader)).toBeNull();
    });

    it('links an asset provider to its help page when it declares one', async () => {
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance', provider_help_url: 'https://help.test/yf'}] as never);
        await mount();

        expect(screen.getByText('Yahoo Finance').closest('a')).toHaveAttribute('href', 'https://help.test/yf');
    });

    it('falls back to the docs url when there is no dedicated help page', async () => {
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance', docs_url: 'https://docs.test/yf'}] as never);
        await mount();

        expect(screen.getByText('Yahoo Finance').closest('a')).toHaveAttribute('href', 'https://docs.test/yf');
    });

    it('renders a provider with neither url as a plain box, not a dead link', async () => {
        api.asset().mockResolvedValue([{code: 'yf', name: 'Yahoo Finance'}] as never);
        await mount();

        expect(screen.getByText('Yahoo Finance').closest('a')).toBeNull();
    });

    it('shows the provider icon when one is published and a letter tile otherwise', async () => {
        api.asset().mockResolvedValue([
            {code: 'yf', name: 'Yahoo Finance', icon_url: 'https://cdn.test/yf.png'},
            {code: 'st', name: 'Stooq'},
        ] as never);
        await mount();

        const withIcon = screen.getByText('Yahoo Finance').closest('div')!.parentElement!;
        expect(within(withIcon).getByRole('img')).toHaveAttribute('src', 'https://cdn.test/yf.png');
        const withoutIcon = screen.getByText('Stooq').closest('div')!.parentElement!;
        expect(within(withoutIcon).queryByRole('img')).toBeNull();
    });

    it('localises an import plugin docs link, and leaves English alone', async () => {
        // `getDocsUrl` injects the locale segment into the mkdocs path — except
        // for English, whose pages live at the un-prefixed root.
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO', docs_url: '/mkdocs/plugins/degiro/'}] as never);
        await mount();
        expect(screen.getByText('DEGIRO').closest('a')).toHaveAttribute('href', '/mkdocs/plugins/degiro/');

        setLocale('fr');
        await mount();
        const links = screen.getAllByText('DEGIRO').map((n) => n.closest('a')!.getAttribute('href'));
        expect(links).toContain('/mkdocs/fr/plugins/degiro/');
    });

    it('offers no link for an import plugin without docs', async () => {
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO'}] as never);
        await mount();

        expect(screen.getByText('DEGIRO').closest('a')).toBeNull();
    });
});

// =========================================================================
describe('AboutTab — the installed signals', () => {
    it('lists what the two catalogues returned, once each', async () => {
        api.assetSignals().mockResolvedValue({items: [backendSignal('sma')]} as never);
        api.fxSignals().mockResolvedValue({items: [backendSignal('ema')]} as never);
        await mount();

        expect(screen.getByTestId('about-installed-signal-sma')).toBeInTheDocument();
        expect(screen.getByTestId('about-installed-signal-ema')).toBeInTheDocument();
    });

    it('keeps one entry when the same signal comes back from both catalogues', async () => {
        // The map is keyed by type precisely so a signal offered for both assets
        // and currencies is not listed twice.
        api.assetSignals().mockResolvedValue({items: [backendSignal('sma')]} as never);
        api.fxSignals().mockResolvedValue({items: [backendSignal('sma')]} as never);
        await mount();

        expect(screen.getAllByTestId('about-installed-signal-sma')).toHaveLength(1);
    });

    it('treats a catalogue with no items array as empty', async () => {
        api.assetSignals().mockResolvedValue({} as never);
        api.fxSignals().mockResolvedValue({} as never);
        await mount();

        expect(screen.getByTestId('about-installed-signals')).toHaveTextContent('(0)');
    });

    it('sorts by the key when there is one and by the display name otherwise', async () => {
        registeredSignals.mockReturnValue([
            {type: 'zeta', displayName: 'Alpha', icon: 'A', category: 'trend'},
            {type: 'alpha', displayNameKey: 'signals.zulu', displayName: 'Zulu', icon: 'Z', category: 'trend'},
        ]);
        await mount();

        const order = screen.getAllByTestId(/^about-installed-signal-/).map((n) => n.getAttribute('data-testid'));
        // 'Alpha' < 'signals.zulu' — the key wins over the display name when present.
        expect(order).toEqual(['about-installed-signal-zeta', 'about-installed-signal-alpha']);
    });

    it('lets a locally registered signal override the backend one of the same type', async () => {
        api.assetSignals().mockResolvedValue({items: [backendSignal('sma')]} as never);
        registeredSignals.mockReturnValue([{type: 'sma', displayName: 'Locally registered', icon: 'S', category: 'trend'}]);
        await mount();

        expect(screen.getAllByTestId('about-installed-signal-sma')).toHaveLength(1);
        expect(screen.getByTestId('about-installed-signal-sma')).toHaveTextContent('Locally registered');
    });

    it('links a signal that documents itself and leaves the rest as plain boxes', async () => {
        registeredSignals.mockReturnValue([
            {type: 'documented', displayName: 'Documented', icon: 'D', category: 'trend', docsPath: 'mkdocs/signals/documented'},
            {type: 'bare', displayName: 'Bare', icon: 'B', category: 'trend'},
        ]);
        await mount();

        expect(screen.getByTestId('about-installed-signal-documented').tagName).toBe('A');
        expect(screen.getByTestId('about-installed-signal-documented')).toHaveAttribute('href', '/mkdocs/signals/documented/');
        expect(screen.getByTestId('about-installed-signal-bare').tagName).toBe('DIV');
        expect(screen.getByTestId('about-installed-signal-bare')).not.toHaveAttribute('href');
    });

    it('prefixes the signal docs path with the stored locale', async () => {
        setLocale('es');
        registeredSignals.mockReturnValue([{type: 'documented', displayName: 'Documented', icon: 'D', category: 'trend', docsPath: '/mkdocs/signals/documented/'}]);
        await mount();

        expect(screen.getByTestId('about-installed-signal-documented')).toHaveAttribute('href', '/mkdocs/es/signals/documented/');
    });

    it('prefers the backend code over the type as the secondary line', async () => {
        // `{signal.backendSignalCode ?? signal.type}` — the code the server knows
        // it by is more useful in a bug report than the front-end slug.
        api.assetSignals().mockResolvedValue({items: [backendSignal('sma', {backendSignalCode: 'SMA_20'})]} as never);
        await mount();

        expect(screen.getByTestId('about-installed-signal-sma')).toHaveTextContent('SMA_20');
    });
});

// =========================================================================
describe('AboutTab — the enrichers (76 plan §3.10, lot C68)', () => {
    const enrichersHeader = /settings\.enrichers/;
    const enricher = (code: string, name: string, extra: Record<string, unknown> = {}) => ({code, name, accepted_identifier_types: ['ISIN'], default_priority: {}, ...extra});

    it('has its own card in the plugin diagnostics, healthy when nothing failed to load', async () => {
        await mount();

        expect(diagnosticsFor('enricher')).toHaveAttribute('data-status', 'ok');
        expect(diagnosticsFor('enricher')).toHaveAttribute('data-failures', '0');
        expect(diagnosticsFor('enricher')).toHaveTextContent('settings.pluginSystemEnricher');
    });

    it('shows an enricher that failed to load on its card, and only there', async () => {
        api.diag().mockResolvedValue([{system: 'enricher', filename: 'broken_enricher.py', error: 'ImportError: no module named justetf_scraping'}] as never);
        await mount();

        expect(diagnosticsFor('enricher')).toHaveAttribute('data-status', 'failed');
        expect(diagnosticsFor('enricher')).toHaveAttribute('data-failures', '1');
        expect(diagnosticsFor('enricher')).toHaveTextContent('broken_enricher.py');
        expect(diagnosticsFor('asset')).toHaveAttribute('data-status', 'ok');
    });

    it('lists the installed enrichers under the installed plugins, with their count, name and code', async () => {
        api.enrichers().mockResolvedValue({enrichers: [enricher('justetf', 'justETF'), enricher('yfinance', 'Yahoo Finance')], default_order: {}} as never);
        await mount();

        const section = screen.getByTestId('about-installed-enrichers');
        expect(section).toHaveTextContent(enrichersHeader);
        expect(section).toHaveTextContent('(2)');
        expect(section).toHaveTextContent('justETF');
        expect(section).toHaveTextContent('yfinance');
    });

    it('links an enricher to its help page when it declares one, and renders the others as plain boxes', async () => {
        api.enrichers().mockResolvedValue({enrichers: [enricher('justetf', 'justETF', {help_url: 'https://help.test/justetf'}), enricher('borsa_italiana', 'Borsa Italiana')], default_order: {}} as never);
        await mount();

        expect(screen.getByText('justETF').closest('a')).toHaveAttribute('href', 'https://help.test/justetf');
        expect(screen.getByText('Borsa Italiana').closest('a')).toBeNull();
    });

    it('omits the section when no enricher is installed, or when the list cannot be read', async () => {
        api.enrichers().mockResolvedValue({enrichers: [enricher('justetf', 'justETF')], default_order: {}} as never);
        const installed = await mount();
        expect(screen.getByTestId('about-installed-enrichers')).toBeInTheDocument();
        installed.unmount();

        forgetLists();
        api.enrichers().mockResolvedValue({enrichers: [], default_order: {}} as never);
        const empty = await mount();
        expect(screen.queryByTestId('about-installed-enrichers')).toBeNull();
        empty.unmount();

        forgetLists();
        api.enrichers().mockRejectedValue(new Error('offline'));
        await mount();
        expect(screen.queryByTestId('about-installed-enrichers')).toBeNull();
    });

    it('names the enrichers in the report copied for an issue', async () => {
        api.enrichers().mockResolvedValue({enrichers: [enricher('justetf', 'justETF')], default_order: {}} as never);
        await mount();

        await fireEvent.click(copyButton());

        await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
        expect(writeText.mock.calls[0][0]).toContain('Enrichers:\n  - justETF');
    });
});

describe('AboutTab — the plugin discovery report', () => {
    it('reports all six systems as healthy when nothing failed to load', async () => {
        await mount();

        for (const system of ['asset', 'fx', 'brim', 'signals', 'risk', 'tools']) {
            expect(diagnosticsFor(system)).toHaveAttribute('data-status', 'ok');
            expect(diagnosticsFor(system)).toHaveAttribute('data-failures', '0');
            expect(diagnosticsFor(system)).toHaveTextContent('settings.pluginDiagnosticsAllLoaded');
        }
    });

    it('marks only the system that failed, and counts its failures', async () => {
        api.diag().mockResolvedValue([
            {system: 'brim', filename: 'broken_broker.py', error: 'ImportError: no module named pandas'},
            {system: 'brim', filename: 'other.py', error: 'SyntaxError: line 3'},
        ] as never);
        await mount();

        expect(diagnosticsFor('brim')).toHaveAttribute('data-status', 'failed');
        expect(diagnosticsFor('brim')).toHaveAttribute('data-failures', '2');
        expect(diagnosticsFor('asset')).toHaveAttribute('data-status', 'ok');
        expect(diagnosticsFor('fx')).toHaveAttribute('data-status', 'ok');
        expect(diagnosticsFor('signals')).toHaveAttribute('data-status', 'ok');
    });

    it('lists the Risk and Tools plugin systems too, each with its own failures (C-20)', async () => {
        api.diag().mockResolvedValue([
            {system: 'risk', filename: 'risk_one.py', error: 'risk boom'},
            {system: 'tools', filename: 'tool_one.py', error: 'tool bang'},
        ] as never);
        await mount();

        expect(diagnosticsFor('risk')).toHaveAttribute('data-status', 'failed');
        expect(diagnosticsFor('risk')).toHaveTextContent('risk_one.py');
        expect(diagnosticsFor('risk')).not.toHaveTextContent('tool_one.py');
        expect(diagnosticsFor('tools')).toHaveAttribute('data-status', 'failed');
        expect(diagnosticsFor('tools')).toHaveTextContent('tool_one.py');
        expect(diagnosticsFor('tools')).not.toHaveTextContent('risk_one.py');
        expect(diagnosticsFor('risk')).toHaveTextContent('settings.pluginSystemRisk');
        expect(diagnosticsFor('tools')).toHaveTextContent('settings.pluginSystemTools');
        expect(diagnosticsFor('asset')).toHaveAttribute('data-status', 'ok');
    });

    it('names the file and the reason, so the report is actionable', async () => {
        api.diag().mockResolvedValue([{system: 'asset', filename: 'my_provider.py', error: 'ImportError: no module named yfinance'}] as never);
        await mount();

        const card = diagnosticsFor('asset');
        expect(card).toHaveTextContent('my_provider.py');
        expect(card).toHaveTextContent('ImportError: no module named yfinance');
    });

    it('keeps each system to its own failures', async () => {
        api.diag().mockResolvedValue([
            {system: 'fx', filename: 'fx_one.py', error: 'boom'},
            {system: 'signals', filename: 'sig_one.py', error: 'bang'},
        ] as never);
        await mount();

        expect(diagnosticsFor('fx')).toHaveTextContent('fx_one.py');
        expect(diagnosticsFor('fx')).not.toHaveTextContent('sig_one.py');
        expect(diagnosticsFor('signals')).toHaveTextContent('sig_one.py');
        expect(diagnosticsFor('signals')).not.toHaveTextContent('fx_one.py');
    });
});

/** 85 BTN-9 R1: the device pixel ratio's label explains itself — a button named by its words, its hint the description. */
describe('AboutTab — the device pixel ratio label explains (85 BTN-9)', () => {
    it('is a button named by settings.devicePixelRatio, described by its hint', async () => {
        await mount();
        const label = screen.getByRole('button', {name: 'settings.devicePixelRatio'});
        expect(label).toHaveAccessibleDescription('settings.devicePixelRatioHint');
    });
});

// =========================================================================
describe('AboutTab — the client diagnostics follow the window', () => {
    /** The three window facts, stubbed; `restoreStubs()` puts jsdom's own back. */
    function windowIs(width: number, height: number, ratio: number) {
        stubProperty(window, 'innerWidth', width);
        stubProperty(window, 'innerHeight', height);
        stubProperty(window, 'devicePixelRatio', ratio);
    }

    const viewportCell = () => screen.getByText('settings.viewport').parentElement!;
    const ratioCell = () => screen.getByRole('button', {name: 'settings.devicePixelRatio'}).closest('p')!.parentElement!;

    it('shows the viewport and the pixel ratio the window has when the page opens', async () => {
        windowIs(1280, 720, 2);
        await mount();

        expect(within(viewportCell()).getByText('1280 × 720')).toBeInTheDocument();
        expect(within(ratioCell()).getByText('2x')).toBeInTheDocument();
    });

    it('reads them again on a window resize, on the page and in the report', async () => {
        windowIs(1280, 720, 2);
        await mount();
        expect(within(viewportCell()).getByText('1280 × 720')).toBeInTheDocument();

        windowIs(800, 600, 1.25);
        window.dispatchEvent(new Event('resize'));

        await waitFor(() => expect(within(viewportCell()).getByText('800 × 600')).toBeInTheDocument());
        expect(within(ratioCell()).getByText('1.25x')).toBeInTheDocument();

        await fireEvent.click(copyButton());
        await waitFor(() => expect(writeText).toHaveBeenCalled());
        expect(writeText.mock.calls[0][0]).toContain('Viewport: 800x600\n');
        expect(writeText.mock.calls[0][0]).toContain('Device Pixel Ratio: 1.25x\n');
    });
});

// =========================================================================
describe('AboutTab — its lists last the session (PERF-1)', () => {
    /** One entry in each of the six lists, `suffix` telling one answer from the next. */
    function installed(suffix = '') {
        api.asset().mockResolvedValue([{code: 'yf', name: `Yahoo Finance${suffix}`}] as never);
        api.fx().mockResolvedValue([{code: 'ecb', name: `European Central Bank${suffix}`}] as never);
        api.brim().mockResolvedValue([{code: 'degiro', name: `DEGIRO${suffix}`}] as never);
        api.enrichers().mockResolvedValue({enrichers: [{code: 'justetf', name: `justETF${suffix}`}], default_order: {}} as never);
        api.assetSignals().mockResolvedValue({items: [backendSignal('sma')]} as never);
        api.fxSignals().mockResolvedValue({items: [backendSignal('ema')]} as never);
    }

    function expectShown(suffix = '') {
        for (const name of ['Yahoo Finance', 'European Central Bank', 'DEGIRO']) expect(screen.getByText(`${name}${suffix}`)).toBeInTheDocument();
        expect(screen.getByTestId('about-installed-enrichers')).toHaveTextContent(`justETF${suffix}`);
        expect(screen.getByTestId('about-installed-signal-sma')).toBeInTheDocument();
        expect(screen.getByTestId('about-installed-signal-ema')).toBeInTheDocument();
    }

    const calls = (...endpoints: (keyof typeof api)[]) => Object.fromEntries(endpoints.map((name) => [name, api[name]().mock.calls.length]));
    const PLUGIN_LISTS = ['asset', 'fx', 'brim', 'enrichers'] as const;

    /** Mount, and wait for the page to say every answer is in. */
    async function open() {
        const view = await mount();
        await waitFor(() => expect(screen.getByTestId('about-tab')).toHaveAttribute('data-busy', 'false'));
        return view;
    }

    it('opened twice: system info and diagnostics are asked each time, every list once, and the page shows the same', async () => {
        installed();
        const first = await open();
        expectShown();
        first.unmount();

        await open();

        expectShown();
        expect(calls('sys', 'diag')).toEqual({sys: 2, diag: 2});
        expect(calls(...PLUGIN_LISTS, 'assetSignals', 'fxSignals')).toEqual({asset: 1, fx: 1, brim: 1, enrichers: 1, assetSignals: 1, fxSignals: 1});
    });

    it('a list another part of the app already read is not asked again', async () => {
        installed();
        await Promise.all([loadProfileSources(), ensureAssetProvidersCached(), ensurePluginIconsLoaded(), signalCatalogStore.load('asset')]);
        expect(calls('enrichers', 'asset', 'brim', 'assetSignals'), 'precondition: each read once').toEqual({enrichers: 1, asset: 1, brim: 1, assetSignals: 1});

        await open();

        expectShown();
        expect(calls('enrichers', 'asset', 'brim', 'assetSignals')).toEqual({enrichers: 1, asset: 1, brim: 1, assetSignals: 1});
    });

    it('a list that failed is asked again at the next opening, and shows then', async () => {
        installed();
        api.enrichers().mockRejectedValueOnce(new Error('offline'));
        api.asset().mockRejectedValueOnce(new Error('offline'));
        const first = await open();
        expect(screen.queryByTestId('about-installed-enrichers'), 'precondition: the first opening could not read it').toBeNull();
        first.unmount();

        await open();

        expectShown();
        expect(calls('enrichers', 'asset')).toEqual({enrichers: 2, asset: 2});
    });

    it.each(['«Aggiorna»', 'an account change', 'a plugin settings write'] as const)('after %s the next opening reads the four plugin lists again and shows the new answers', async (change) => {
        installed();
        const first = await open();
        first.unmount();
        installed(' again');

        if (change === '«Aggiorna»') requestPortfolioRefresh();
        else if (change === 'an account change') nextAccount();
        else {
            vi.mocked(zodiosApi.update_plugin_settings_api_v1_settings_plugins_bulk_patch as never as ReturnType<typeof vi.fn>).mockResolvedValue({} as never);
            await savePluginSettings([{family: 'asset', plugin_code: 'yf', field_key: 'api_key', scope: 'system', secret_value: 'test-value'}]);
        }
        await open();

        expectShown(' again');
        expect(calls(...PLUGIN_LISTS)).toEqual({asset: 2, fx: 2, brim: 2, enrichers: 2});
    });
});

// =========================================================================
describe('AboutTab — the exact guide links', () => {
    it.each([
        ['en', '/mkdocs/user/transactions/import/degiro/'],
        ['it', '/mkdocs/it/user/transactions/import/degiro/'],
    ])('%s: an import plugin’s docs_url (a full /mkdocs/ path)', async (locale, href) => {
        setLocale(locale);
        api.brim().mockResolvedValue([{code: 'degiro', name: 'DEGIRO', docs_url: '/mkdocs/user/transactions/import/degiro/'}] as never);
        await mount();

        expect(screen.getByText('DEGIRO').closest('a')).toHaveAttribute('href', href);
    });

    it('an import plugin’s absolute docs_url goes out untouched, the interface in Italian', async () => {
        setLocale('it');
        api.brim().mockResolvedValue([
            {code: 'degiro', name: 'DEGIRO', docs_url: 'https://docs.test/degiro'},
            {code: 'probe', name: 'Probe Plugin', docs_url: '/mkdocs/user/transactions/import/probe/'},
        ] as never);
        await mount();

        // Control: a page of our own guide, in the same list, is localized.
        expect(screen.getByText('Probe Plugin').closest('a')).toHaveAttribute('href', '/mkdocs/it/user/transactions/import/probe/');
        expect(screen.getByText('DEGIRO').closest('a')).toHaveAttribute('href', 'https://docs.test/degiro');
    });

    // Today only the import plugins' docs_url is localized: an asset or FX provider's goes out as the server wrote it.
    it.each([
        ['asset', 'en'],
        ['asset', 'it'],
        ['fx', 'en'],
        ['fx', 'it'],
    ] as const)('an %s provider’s docs_url is not localized (%s)', async (system, locale) => {
        setLocale(locale);
        api[system]().mockResolvedValue([{code: 'probe', name: 'Probe Provider', docs_url: '/mkdocs/user/fx/providers/ecb/'}] as never);
        await mount();

        expect(screen.getByText('Probe Provider').closest('a')).toHaveAttribute('href', '/mkdocs/user/fx/providers/ecb/');
    });

    it.each([
        ['en', 'financial-theory/ema', '/mkdocs/financial-theory/ema/'],
        ['it', 'financial-theory/ema', '/mkdocs/it/financial-theory/ema/'],
        ['en', '/financial-theory/ema/', '/mkdocs/financial-theory/ema/'],
        ['it', '/mkdocs/financial-theory/ema/', '/mkdocs/it/financial-theory/ema/'],
    ])('%s: a signal’s docsPath %s → %s', async (locale, docsPath, href) => {
        setLocale(locale);
        registeredSignals.mockReturnValue([{type: 'documented', displayName: 'Documented', icon: 'D', category: 'trend', docsPath}]);
        await mount();

        expect(screen.getByTestId('about-installed-signal-documented')).toHaveAttribute('href', href);
    });
});
