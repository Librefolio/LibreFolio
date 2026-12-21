// @vitest-environment jsdom
/**
 * The welcome page and its `returnTo` (FE-B4, 1.5).
 *
 * `/welcome?returnTo=…` is read from the URL, so whoever wrote the link chose it. After the welcome the page navigates
 * there, and hands it to the intro tour, which navigates there after its last step. Only an in-app path may be
 * followed: the page applies the one rule of `$lib/utils/internalPath` (`safeInternalPath`). Its old copy missed the
 * control characters: the URL parser strips a tab, so `/\t/evil.example` is `//evil.example` — another site — by the
 * time the browser follows it.
 *
 * How it is tested: the real page and the real `WelcomePage`, with the probes `page.userDirectory.test.ts` uses for the
 * children that load their own data. `$app/stores` gives the URL of each case, `$app/navigation` is a spy, and the
 * onboarding controller, its guide, its API and `auth` are stand-ins. The welcome is completed with «Continue», and the
 * case reads where the page went and what the intro tour was given.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const nav = vi.hoisted(() => ({href: 'http://localhost/welcome', goto: vi.fn(async (_url: string) => undefined)}));
vi.mock('$app/navigation', () => ({goto: nav.goto}));
vi.mock('$app/stores', () => ({
    page: {
        subscribe(run: (value: unknown) => void) {
            run({url: new URL(nav.href), params: {}, route: {id: '/(app)/welcome'}, status: 200, error: null, data: {}, form: null, state: {}});
            return () => {};
        },
    },
}));

const api = vi.hoisted(() => ({
    search_users_endpoint_api_v1_users_search_get: vi.fn(),
    update_user_settings_endpoint_api_v1_settings_user_put: vi.fn(),
}));
vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}, axiosInstance: {}}));

const welcome = vi.hoisted(() => ({complete: vi.fn(async () => ({}))}));
vi.mock('$lib/stores/app/onboarding.svelte', () => ({
    onboarding: {
        findFlow: () => ({flow: 'welcome', current_version: 1, status: 'pending'}),
        hasReplay: () => false,
        completeWelcome: welcome.complete,
        skip: vi.fn(async () => true),
        clearReplay: vi.fn(),
    },
}));
const guide = vi.hoisted(() => ({maybeStartIntro: vi.fn((_returnTo?: string) => false)}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', () => ({onboardingGuide: guide}));
vi.mock('$lib/features/onboarding/onboardingApi', () => ({onboardingApi: {}}));
vi.mock('$lib/stores/app/auth', async () => {
    const {readable} = await import('svelte/store');
    return {auth: {logout: vi.fn(async () => undefined)}, currentUser: readable({id: 4108, username: 'feb4-welcome'})};
});
vi.mock('$lib/features/settings/SettingCurrency.svelte', async () => ({default: (await import('$test/harness/SettingCurrencyProbe.svelte')).default}));
vi.mock('$lib/components/charts/LineShapePreview.svelte', async () => ({default: (await import('$test/harness/LineShapePreviewProbe.svelte')).default}));
vi.mock('$lib/components/ui/media/ImagePickerWrapper.svelte', async () => ({default: (await import('$test/harness/ImagePickerWrapperProbe.svelte')).default}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {userSettings, type UserSettings} from '$lib/stores/app/settings';
import WelcomeRoute from './+page.svelte';

const SETTINGS: UserSettings = {language: 'en', base_currency: 'EUR', avatar_url: null, ui_preferences: {}, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments'}};

beforeAll(async () => {
    await setupI18n();
    // The page completes a welcome only for the account of the session.
    transitionClientSession(4108);
});

beforeEach(() => {
    nav.goto.mockClear();
    guide.maybeStartIntro.mockClear();
    welcome.complete.mockClear();
    api.search_users_endpoint_api_v1_users_search_get.mockReset().mockResolvedValue({items: []});
    api.update_user_settings_endpoint_api_v1_settings_user_put.mockReset().mockResolvedValue(SETTINGS);
    userSettings.setDirect(SETTINGS);
});

/** Opens the welcome at `/welcome?returnTo=<value>`, completes it, and gives back where the page went. */
async function continueWith(returnTo: string): Promise<{target: unknown; introReturnTo: unknown}> {
    nav.href = `http://localhost/welcome?returnTo=${encodeURIComponent(returnTo)}`;
    render(WelcomeRoute);
    await fireEvent.click(await screen.findByTestId('welcome-continue'));
    await waitFor(() => expect(nav.goto).toHaveBeenCalled());
    // The control: the welcome was completed by its own write, so the navigation is the one after it.
    expect(welcome.complete).toHaveBeenCalledTimes(1);
    expect(guide.maybeStartIntro).toHaveBeenCalledTimes(1);
    return {target: nav.goto.mock.calls[0][0], introReturnTo: guide.maybeStartIntro.mock.calls[0][0]};
}

describe('welcome page — the returnTo it follows (FE-B4)', () => {
    it.each([
        ['a tab, which the URL parser strips into //', '/\t/evil.example'],
        ['a newline, stripped the same way', '/\n/evil.example'],
        ['a protocol-relative URL', '//evil.example'],
    ])('refuses %s: the page goes to /dashboard and the intro tour gets nothing', async (_reason, value) => {
        const {target, introReturnTo} = await continueWith(value);

        expect(target, 'the page must not follow the crafted returnTo').toBe('/dashboard');
        expect(introReturnTo, 'the intro tour must not be handed the crafted returnTo').toBeUndefined();
    });

    it('follows an in-app returnTo as it is', async () => {
        const {target, introReturnTo} = await continueWith('/assets/34?tab=risk');

        expect(target).toBe('/assets/34?tab=risk');
        expect(introReturnTo).toBe('/assets/34?tab=risk');
    });
});
