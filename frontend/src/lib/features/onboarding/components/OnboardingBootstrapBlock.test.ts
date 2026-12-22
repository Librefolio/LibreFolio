// @vitest-environment jsdom
/**
 * OnboardingBootstrapBlock — the screen that replaces the app when the first setup cannot be loaded.
 *
 * It offers a retry and a sign-out, and it is all that is on screen: the `(app)` layout and the login page both render it
 * instead of everything else, app shell and toast container included. A sign-out that fails says so with a toast
 * (`auth.logout.failed`), so this screen needs a toast container of its own, exactly one.
 *
 * The real component, the real toast store and the real container; the toast is raised through `notify()`, the channel
 * the auth store uses. Assertions read test ids only.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {notify} from '$lib/stores/app/notify.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import OnboardingBootstrapBlock from './OnboardingBootstrapBlock.svelte';

beforeEach(async () => {
    toasts.clear();
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
    toasts.clear();
});

describe('OnboardingBootstrapBlock', () => {
    it('shows a toast raised while it is on screen, in one container', async () => {
        const onlogout = vi.fn(() => {
            notify({name: 'auth.logout.failed', toast: {variant: 'error', message: 'auth.logoutFailed'}});
        });
        render(OnboardingBootstrapBlock, {props: {onretry: vi.fn(), onlogout}});

        await fireEvent.click(screen.getByTestId('onboarding-bootstrap-logout'));

        expect(onlogout).toHaveBeenCalledTimes(1);
        expect(toasts.items, 'premise: the sign-out raised its toast').toHaveLength(1);
        expect(screen.queryAllByTestId('toast-region'), 'one toast container on this screen').toHaveLength(1);
        await waitFor(() => expect(screen.queryAllByTestId('toast-error')).toHaveLength(1));
    });
});
