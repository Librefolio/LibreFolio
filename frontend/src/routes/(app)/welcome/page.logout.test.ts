// @vitest-environment jsdom
/**
 * The welcome page and its sign-out.
 *
 * The session cookie is removed only by the server's answer to `POST /auth/logout`, so `auth.logout()` says whether the
 * user is signed out (`true`) or still signed in (`false`). The welcome page puts the persisted interface language back
 * before it asks (a language picked here is only a preview), and then:
 *   - `true` → `goto('/')`, as before;
 *   - `false` → the page stays, and the previewed language is put back on it — unless the client session changed in the
 *     meantime (`false` also means «overtaken by a newer sign-in»), and then the language is the newer session's.
 *
 * How it is tested: the real page and the real `WelcomePage`, with the probes `page.returnTo.test.ts` uses for the
 * children that load their own data. `auth.logout` and `$app/navigation` are spies. The interface language is read from
 * svelte-i18n's `locale`, never from a text on screen; the persisted one from `currentLanguage`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {waitLocale} from 'svelte-i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

const nav = vi.hoisted(() => ({goto: vi.fn(async (_url: string) => undefined)}));
vi.mock('$app/navigation', () => ({goto: nav.goto}));
vi.mock('$app/stores', () => ({
    page: {
        subscribe(run: (value: unknown) => void) {
            run({url: new URL('http://localhost/welcome'), params: {}, route: {id: '/(app)/welcome'}, status: 200, error: null, data: {}, form: null, state: {}});
            return () => {};
        },
    },
}));
vi.mock('$lib/api', () => ({zodiosApi: {}, ApiError: class ApiError extends Error {}, axiosInstance: {}}));
vi.mock('$lib/stores/app/onboarding.svelte', () => ({
    onboarding: {
        findFlow: () => ({flow: 'welcome', current_version: 1, status: 'pending'}),
        hasReplay: () => false,
        completeWelcome: vi.fn(async () => ({})),
        skip: vi.fn(async () => true),
        clearReplay: vi.fn(),
    },
}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', () => ({onboardingGuide: {maybeStartIntro: () => false}}));
vi.mock('$lib/features/onboarding/onboardingApi', () => ({onboardingApi: {}}));
const session = vi.hoisted(() => ({logout: vi.fn<() => Promise<boolean>>()}));
vi.mock('$lib/stores/app/auth', async () => {
    const {readable} = await import('svelte/store');
    return {auth: {logout: session.logout}, currentUser: readable({id: 4109, username: 'logout-welcome'})};
});
vi.mock('$lib/features/settings/SettingCurrency.svelte', async () => ({default: (await import('$test/harness/SettingCurrencyProbe.svelte')).default}));
vi.mock('$lib/components/charts/LineShapePreview.svelte', async () => ({default: (await import('$test/harness/LineShapePreviewProbe.svelte')).default}));
vi.mock('$lib/components/ui/media/ImagePickerWrapper.svelte', async () => ({default: (await import('$test/harness/ImagePickerWrapperProbe.svelte')).default}));

import {locale} from '$lib/i18n';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {availableLanguages, currentLanguage} from '$lib/stores/app/language';
import {userSettings, type UserSettings} from '$lib/stores/app/settings';
import WelcomeRoute from './+page.svelte';

const SETTINGS: UserSettings = {language: 'en', base_currency: 'EUR', avatar_url: null, ui_preferences: {}, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments'}};

/** The language the interface was in each time the sign-out was asked for. */
let localeWhenAsked: Array<string | null | undefined> = [];

beforeAll(async () => {
    await setupI18n();
    // Every language a case switches to is loaded first: `locale.set` of one still loading lands later, and would hide
    // whatever was set after it.
    await Promise.all(['it', 'fr'].map((code) => waitLocale(code)));
});

beforeEach(() => {
    transitionClientSession(4109);
    userSettings.setDirect(SETTINGS);
    currentLanguage.set('en');
    nav.goto.mockClear();
    localeWhenAsked = [];
    session.logout.mockReset();
});

afterEach(() => {
    cleanup();
});

/** The sign-out answers `signedOut`, after running `meanwhile`. */
function signOutAnswers(signedOut: boolean, meanwhile: () => void = () => {}): void {
    session.logout.mockImplementation(async () => {
        localeWhenAsked.push(get(locale));
        meanwhile();
        return signedOut;
    });
}

/** Picks Italian in the welcome's language select: a preview, nothing is saved. */
async function previewItalian(): Promise<void> {
    const italian = availableLanguages.find((option) => option.code === 'it');
    if (!italian) throw new Error('premise: Italian is one of the languages');
    const control = await screen.findByTestId('welcome-language');
    await fireEvent.click(within(control).getByRole('combobox'));
    await fireEvent.click(screen.getByRole('option', {name: new RegExp(italian.name)}));
    await waitFor(() => expect(get(locale), 'premise: the page is previewed in Italian').toBe('it'));
    expect(get(currentLanguage), 'premise: the preview saves nothing').toBe('en');
}

/** Clicks «sign out» and lets everything that follows the answer run: a flush of the queue, not a wait on the clock. */
async function signOut(): Promise<void> {
    await fireEvent.click(await screen.findByTestId('welcome-logout'));
    await waitFor(() => expect(session.logout).toHaveBeenCalledTimes(1));
    await session.logout.mock.results[0].value;
    await new Promise((resolve) => setTimeout(resolve, 0));
}

describe('welcome page — signing out', () => {
    it('draws no toast container of its own: the layout holds the one of this screen', async () => {
        render(WelcomeRoute);

        expect(await screen.findByTestId('welcome-page')).toBeInTheDocument();
        expect(screen.queryAllByTestId('toast-region')).toHaveLength(0);
    });

    it('signed out → the login page; the persisted language was back before the call, and stays', async () => {
        signOutAnswers(true);
        render(WelcomeRoute);
        await previewItalian();

        await signOut();

        expect(nav.goto.mock.calls).toEqual([['/']]);
        expect(localeWhenAsked, 'the persisted language is restored before the sign-out').toEqual(['en']);
        expect(get(locale)).toBe('en');
    });

    it('not signed out → the page stays: no navigation', async () => {
        signOutAnswers(false);
        render(WelcomeRoute);

        await signOut();

        expect(nav.goto, 'the session is still valid: leaving the welcome would only bring the user back').not.toHaveBeenCalled();
        expect(screen.getByTestId('welcome-page')).toBeInTheDocument();
        expect(get(locale), 'nothing was previewed: the language stays').toBe('en');
    });

    it('not signed out → the previewed language is put back on the page, and still not saved', async () => {
        signOutAnswers(false);
        render(WelcomeRoute);
        await previewItalian();

        await signOut();

        await waitFor(() => expect(get(locale), 'the user is still on this page, in the language they were previewing').toBe('it'));
        expect(localeWhenAsked, 'the persisted language is restored before the sign-out').toEqual(['en']);
        expect(get(currentLanguage), 'a preview is not a saved preference').toBe('en');
        expect(nav.goto).not.toHaveBeenCalled();
    });

    it('overtaken by a newer sign-in → neither the language nor the page is touched', async () => {
        // Whoever signed in meanwhile has a client session and a language of their own.
        signOutAnswers(false, () => {
            transitionClientSession(4110);
            currentLanguage.set('fr');
        });
        render(WelcomeRoute);
        await previewItalian();

        await signOut();

        expect(get(locale), 'the preview belongs to the session that ended: it is not put on the new one').toBe('fr');
        expect(nav.goto, 'the sign-out did not happen').not.toHaveBeenCalled();
    });
});
