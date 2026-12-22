// @vitest-environment jsdom
/**
 * The welcome page and what it leaves in the session: the user directory (PERF-1) and the avatar held (PV-I4).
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
    get_user_settings_endpoint_api_v1_settings_user_get: vi.fn(),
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
    api.get_user_settings_endpoint_api_v1_settings_user_get.mockReset().mockResolvedValue(SETTINGS);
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

// PV-I4: the answer of a first run carries no settings, and the address typed must not stay in the session's ones.
describe('welcome page — the avatar held after a first run is the one the instance serves (PV-I4)', () => {
    const TYPED = 'https://example.test/picked.png';
    const SERVED = '/api/v1/icons/c2VydmVk.e2e';
    const settingsReads = () => api.get_user_settings_endpoint_api_v1_settings_user_get.mock.calls.length;

    async function finishWelcome(pickAvatar: boolean) {
        render(WelcomeRoute);
        if (pickAvatar) {
            await fireEvent.click(await screen.findByTestId('welcome-avatar-choose'));
            await fireEvent.click(screen.getByTestId('image-picker-wrapper-probe-select'));
        }
        await fireEvent.click(await screen.findByTestId('welcome-continue'));
        await waitFor(() => expect(screen.getByTestId('welcome-page')).toHaveAttribute('data-outcome', 'completed'));
    }

    it('reads the served address of a new avatar', async () => {
        api.get_user_settings_endpoint_api_v1_settings_user_get.mockResolvedValue({...SETTINGS, avatar_url: SERVED});

        await finishWelcome(true);

        expect(welcome.complete).toHaveBeenCalledWith(expect.anything(), expect.objectContaining({welcome_settings: expect.objectContaining({avatar_url: TYPED})}));
        expect(userSettings.get()?.avatar_url).toBe(SERVED);
    });

    it('keeps the avatar of before when that read fails, and goes on', async () => {
        api.get_user_settings_endpoint_api_v1_settings_user_get.mockRejectedValue(new Error('offline'));

        await finishWelcome(true);

        expect(settingsReads()).toBe(1);
        expect(userSettings.get()?.avatar_url).toBe(SETTINGS.avatar_url);
    });

    it('asks nothing when the avatar did not change', async () => {
        await finishWelcome(false);

        expect(settingsReads()).toBe(0);
        expect(userSettings.get()?.avatar_url).toBe(SETTINGS.avatar_url);
    });
});
