// @vitest-environment jsdom
/**
 * UpdateAvailableModal — light render test (Vitest + jsdom), F14/F12 batch.
 *
 * The modal is driven by the module-level `updateAvailable` store: it is only
 * mounted at all while `updateAvailable.release` is set. Locked here: showing
 * a release renders the modal with the release link pointing at the probed
 * URL; "later" hides without forgetting; "skip" persists the dismissal via
 * `dismissVersion` (asserted through `readCache`, the public read seam — never
 * through a storage key string re-typed here).
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {waitLocale} from 'svelte-i18n';

const storage = new Map<string, string>();
vi.stubGlobal('localStorage', {
    getItem: (k: string) => storage.get(k) ?? null,
    setItem: (k: string, v: string) => void storage.set(k, v),
    removeItem: (k: string) => void storage.delete(k),
});

import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import UpdateAvailableModal from './UpdateAvailableModal.svelte';
import {updateAvailable} from '$lib/features/update-check/updateCheckStore.svelte';
import {readCache} from '$lib/features/update-check/updateCheck';
import {currentLanguage} from '$lib/stores/app/language';

const RELEASE = {version: '1.2.4', tag: 'v1.2.4', url: 'https://example.com/release-1.2.4', name: 'Test release'};

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    storage.clear();
    updateAvailable.close();
});

describe('UpdateAvailableModal (F14)', () => {
    it('is absent with no release and renders when one is shown', async () => {
        render(UpdateAvailableModal, {currentVersion: '1.2.3'});

        expect(screen.queryByTestId('update-available-modal')).not.toBeInTheDocument();

        updateAvailable.show(RELEASE);

        await waitFor(() => expect(screen.getByTestId('update-available-modal')).toBeInTheDocument());
        expect(screen.getByTestId('update-available-message')).toBeInTheDocument();
        expect(screen.getByTestId('update-available-current')).toHaveAttribute('data-testid', 'update-available-current');
        expect(screen.getByTestId('update-available-current')).toHaveTextContent('v1.2.3');
        expect(screen.getByTestId('update-available-latest')).toHaveAttribute('data-version', RELEASE.version);
        expect(screen.getByTestId('update-available-latest')).toHaveAttribute('data-tag', RELEASE.tag);
        expect(screen.getByTestId('update-available-latest')).toHaveTextContent(RELEASE.tag);
        expect(screen.getByTestId('update-available-release')).toHaveAttribute('href', RELEASE.url);
        expect(screen.getByTestId('update-available-release')).toHaveAttribute('target', '_blank');
        // Locale-prefixed updating guide, deep-linked to the {#updating} anchor
        // (added to all four locales' installation pages for exactly this).
        expect(screen.getByTestId('update-available-guide').getAttribute('href')).toMatch(/^\/mkdocs\/([a-z]{2}\/)?user\/installation\/#updating$/);
    });

    it('"later" hides the modal without dismissing the version', async () => {
        render(UpdateAvailableModal, {currentVersion: '1.2.3'});
        updateAvailable.show(RELEASE);
        await waitFor(() => expect(screen.getByTestId('update-available-modal')).toBeInTheDocument());

        await fireEvent.click(screen.getByTestId('update-available-later'));

        await waitFor(() => expect(screen.queryByTestId('update-available-modal')).not.toBeInTheDocument());
        expect(readCache()?.dismissedVersion ?? null).toBeNull();
    });

    it('"skip" persists the dismissal for the shown version', async () => {
        render(UpdateAvailableModal, {currentVersion: '1.2.3'});
        updateAvailable.show(RELEASE);
        await waitFor(() => expect(screen.getByTestId('update-available-modal')).toBeInTheDocument());

        await fireEvent.click(screen.getByTestId('update-available-skip'));

        await waitFor(() => expect(screen.queryByTestId('update-available-modal')).not.toBeInTheDocument());
        expect(readCache()?.dismissedVersion).toBe('1.2.4');
    });

    it('stacks a requested prompt one layer above the default modal layer, and close() clears the request', async () => {
        render(UpdateAvailableModal, {currentVersion: '1.2.3'});
        // ModalBase puts the testid on its backdrop, the dialog element whose inline z-index
        // is the modal's stacking layer.
        const backdrop = () => screen.getByTestId('update-available-modal');

        // Control: an automatic prompt stays on the default layer.
        updateAvailable.show(RELEASE);
        await waitFor(() => expect(backdrop()).toBeInTheDocument());
        expect(updateAvailable.requested).toBe(false);
        expect(backdrop()).toHaveAttribute('role', 'dialog');
        expect(backdrop().style.zIndex).toBe('50');

        updateAvailable.close();
        await waitFor(() => expect(screen.queryByTestId('update-available-modal')).not.toBeInTheDocument());

        // Requested: opened from inside the changelog modal, which sits on the default layer.
        updateAvailable.show(RELEASE, {requested: true});
        await waitFor(() => expect(backdrop()).toBeInTheDocument());
        expect(updateAvailable.requested).toBe(true);
        expect(backdrop().style.zIndex).toBe('60');

        updateAvailable.close();
        expect(updateAvailable.release).toBeNull();
        expect(updateAvailable.requested).toBe(false);
        await waitFor(() => expect(screen.queryByTestId('update-available-modal')).not.toBeInTheDocument());
    });
});

describe('UpdateAvailableModal — the updating guide, in the interface language', () => {
    it.each([
        ['en', '/mkdocs/user/installation/#updating'],
        ['it', '/mkdocs/it/user/installation/#updating'],
    ] as const)('%s → %s', async (language, href) => {
        storage.set('librefolio-locale', language);
        currentLanguage.set(language);
        await waitLocale(language);
        try {
            render(UpdateAvailableModal, {currentVersion: '1.2.3'});
            updateAvailable.show(RELEASE);

            await waitFor(() => expect(screen.getByTestId('update-available-guide')).toHaveAttribute('href', href));
        } finally {
            currentLanguage.set('en');
            await waitLocale('en');
        }
    });

    it('nothing stored, the interface in Italian: the link follows the interface', async () => {
        // The interface follows the browser's language: the store says it, no word is stored.
        currentLanguage.set('it');
        storage.delete('librefolio-locale');
        await waitLocale('it');
        try {
            render(UpdateAvailableModal, {currentVersion: '1.2.3'});
            updateAvailable.show(RELEASE);

            await waitFor(() => expect(screen.getByTestId('update-available-guide')).toHaveAttribute('href', '/mkdocs/it/user/installation/#updating'));
            expect(storage.has('librefolio-locale'), 'premise: nothing stored').toBe(false);
        } finally {
            currentLanguage.set('en');
            await waitLocale('en');
        }
    });
});
