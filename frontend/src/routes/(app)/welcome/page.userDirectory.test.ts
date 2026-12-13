// @vitest-environment jsdom
/**
 * The welcome page and the user directory (PERF-1).
 *
 * The directory (`userDirectory`) lasts the session and names the uploaders of the files, avatars included. A completed
 * welcome may change the user's avatar, on the first run and on a replay alike, so the directory is read again.
 *
 * How it is tested: the real page and the real `WelcomePage`, with the three probes `WelcomePage.test.ts` uses in the
 * place of the children that load their own data. `$lib/api` is a spy per alias; the onboarding controller, its guide,
 * its API and `auth` are stand-ins. `userDirectory` and `userSettings` are the real ones. The directory is module state,
 * so each case reads it, samples the requests, completes the welcome, reads it again and counts the difference.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const api = vi.hoisted(() => ({
    search_users_endpoint_api_v1_users_search_get: vi.fn(),
    update_user_settings_endpoint_api_v1_settings_user_put: vi.fn(),
}));
vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}, axiosInstance: {}}));

const welcome = vi.hoisted(() => ({replay: false, complete: vi.fn(async () => ({}))}));
vi.mock('$lib/stores/app/onboarding.svelte', () => ({
    onboarding: {
        findFlow: () => ({flow: 'welcome', current_version: 1, status: welcome.replay ? 'completed' : 'pending'}),
        hasReplay: () => welcome.replay,
        completeWelcome: welcome.complete,
        skip: vi.fn(async () => true),
        clearReplay: vi.fn(),
    },
}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', () => ({onboardingGuide: {maybeStartIntro: () => false}}));
vi.mock('$lib/features/onboarding/onboardingApi', () => ({onboardingApi: {}}));
vi.mock('$lib/stores/app/auth', async () => {
    const {readable} = await import('svelte/store');
    return {auth: {logout: vi.fn(async () => undefined)}, currentUser: readable({id: 4107, username: 'perf1-welcome'})};
});
vi.mock('$lib/features/settings/SettingCurrency.svelte', async () => ({default: (await import('$test/harness/SettingCurrencyProbe.svelte')).default}));
vi.mock('$lib/components/charts/LineShapePreview.svelte', async () => ({default: (await import('$test/harness/LineShapePreviewProbe.svelte')).default}));
vi.mock('$lib/components/ui/media/ImagePickerWrapper.svelte', async () => ({default: (await import('$test/harness/ImagePickerWrapperProbe.svelte')).default}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {userSettings, type UserSettings} from '$lib/stores/app/settings';
import {loadUserDirectory} from '$lib/stores/reference/userDirectory';
import WelcomeRoute from './+page.svelte';

const SETTINGS: UserSettings = {language: 'en', base_currency: 'EUR', avatar_url: '/review/before.png', ui_preferences: {}, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments'}};
const directoryReads = () => api.search_users_endpoint_api_v1_users_search_get.mock.calls.length;

beforeAll(async () => {
    await setupI18n();
    // The page completes a welcome only for the account of the session.
    transitionClientSession(4107);
});

beforeEach(() => {
    welcome.replay = false;
    welcome.complete.mockClear();
    api.search_users_endpoint_api_v1_users_search_get.mockReset().mockResolvedValue({items: []});
    api.update_user_settings_endpoint_api_v1_settings_user_put.mockReset().mockResolvedValue(SETTINGS);
    userSettings.setDirect(SETTINGS);
});

describe('welcome page — a completed welcome makes the user directory be read again (PERF-1)', () => {
    it.each([
        {run: 'the first run', replay: false},
        {run: 'a replay', replay: true},
    ])('on $run', async ({replay}) => {
        welcome.replay = replay;
        await loadUserDirectory();
        const asked = directoryReads();
        render(WelcomeRoute);

        await fireEvent.click(await screen.findByTestId('welcome-continue'));
        await waitFor(() => expect(screen.getByTestId('welcome-page')).toHaveAttribute('data-outcome', 'completed'));
        // The control: each run completes by its own write.
        expect(welcome.complete).toHaveBeenCalledTimes(replay ? 0 : 1);
        expect(api.update_user_settings_endpoint_api_v1_settings_user_put).toHaveBeenCalledTimes(replay ? 1 : 0);

        await loadUserDirectory();
        expect(directoryReads(), 'the directory held from before the welcome was handed out again').toBe(asked + 1);
    });
});
