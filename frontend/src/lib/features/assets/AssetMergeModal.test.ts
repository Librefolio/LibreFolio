// @vitest-environment jsdom
/**
 * AssetMergeModal, step 1 — choosing the asset the source is folded into (FS-B6). Component test (Vitest + jsdom).
 *
 * The target picker is `AssetPickerPanel mode="single"` over the asset catalogue: every asset but the source,
 * active first and then by name, inactive ones included (a matured bond is exactly what gets merged). Choosing
 * one names it in the «source → target» line and opens the way to the preview.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

vi.mock('$lib/api', () => ({zodiosApi: {}, ApiError: class ApiError extends Error {}, axiosInstance: {}}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => {
    const {readable} = await import('svelte/store');
    const asset = (id: number, name: string, active = true) => ({id, display_name: name, currency: 'EUR', asset_type: 'BOND', icon_url: null, active});
    const assets = [asset(3, 'Gamma Bond'), asset(1, 'Source Bond'), asset(9, 'Matured Bond', false), asset(2, 'Beta Bond')];
    return {
        ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
        assetStoreVersion: readable(0),
        ensureAssetsLoaded: vi.fn(async () => {}),
        refreshAllAssets: vi.fn(async () => {}),
        getAllAssets: vi.fn(() => assets.map((entry) => ({...entry}))),
        getAssetInfo: vi.fn((id: number) => assets.find((entry) => entry.id === id)),
    };
});

import AssetMergeModal from './AssetMergeModal.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

describe('AssetMergeModal — the target of the merge', () => {
    it('offers every asset but the source, and names the one chosen', async () => {
        render(AssetMergeModal, {props: {open: true, sourceAsset: {id: 1, display_name: 'Source Bond'}}});
        const picker = screen.getByTestId('asset-merge-target-select');
        expect(screen.getByTestId('asset-merge-next')).toBeDisabled();

        await fireEvent.click(within(picker).getByTestId('asset-merge-target-select-trigger'));
        await waitFor(() => expect(within(picker).getByRole('listbox')).toHaveAttribute('aria-busy', 'false'));
        const offered = within(picker)
            .queryAllByTestId(/^search-select-option-/)
            .map((element) => element.getAttribute('data-testid'));
        expect(offered).toEqual(['search-select-option-2', 'search-select-option-3', 'search-select-option-9']);

        await fireEvent.click(within(picker).getByTestId('search-select-option-3'));

        expect(screen.getByTestId('asset-merge-target')).toHaveTextContent('Gamma Bond');
        expect(screen.getByTestId('asset-merge-next')).toBeEnabled();
    });
});
