// @vitest-environment jsdom
/**
 * ReviewStep — the asset picker of a resolve card (FS-B6). Component test (Vitest + jsdom).
 *
 * The card mounts `AssetPickerPanel mode="single"` over the asset catalogue: the file's candidates lead the list, a
 * choice resolves the card, and the create action keeps the test id the specs already drive
 * (`search-select-create-new`). The panel's own behaviour is `AssetPickerPanel*.test.ts`'s.
 *
 * Text: `$lib/i18n` is a key echo, so nothing translated is read.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {readable, writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, waitFor, within} from '$test/component';

vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const translator = readable((key: string) => key);
    return {...actual, _: translator, t: translator, locale: writable('en')};
});
vi.mock('$lib/api', () => ({zodiosApi: {}, ApiError: class ApiError extends Error {}, axiosInstance: {}}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => {
    const {readable: store} = await import('svelte/store');
    const asset = (id: number, name: string, active = true) => ({id, display_name: name, currency: 'EUR', asset_type: 'ETF', icon_url: null, active});
    return {
        ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
        assetStoreVersion: store(0),
        ensureAssetsLoaded: vi.fn(async () => {}),
        // Not sorted: the step orders them (active first, then by name).
        getAllAssets: vi.fn(() => [asset(3, 'Gamma Fund'), asset(1, 'Alpha Fund'), asset(9, 'Retired Fund', false), asset(2, 'Beta Fund')]),
    };
});
vi.mock('$lib/components/table/DataTable.svelte', async () => ({default: (await import('$test/harness/DataTableStub.svelte')).default}));
vi.mock('$lib/components/table/ColumnVisibilityToggle.svelte', async () => ({default: (await import('$test/harness/DataTableStub.svelte')).default}));

import ReviewStep from './ReviewStep.svelte';
import type {AssetResolution} from './importTypes';

const RESOLUTION = {
    fakeAssetId: -1,
    extractedName: 'Invented Fund',
    extractedSymbol: null,
    extractedIsin: null,
    candidates: [{asset_id: 3, name: 'Gamma Fund', match_confidence: 'MEDIUM'}],
    resolvedAssetId: null,
    txCount: 1,
    sourceFiles: ['invented.csv'],
} as unknown as AssetResolution;

function mountReview() {
    const resolveAssetManual = vi.fn(async () => {});
    const startCreateAsset = vi.fn();
    const props = {
        assetResolutions: [RESOLUTION],
        autoFixingBrokerId: null,
        candidatesRefreshing: false,
        duplicateRecheckError: null,
        duplicateRecheckRunning: false,
        importPreparing: false,
        inspectAssetLoading: false,
        recheckingOpenings: false,
        showBeforeHistory: false,
        step4ShowResolveSection: true,
        step4TableRef: undefined,
        brokerOpeningIssues: [],
        step4BeforeHistoryCount: 0,
        step4RepresentedNoAccountCount: 0,
        step4BeforeOpeningCount: 0,
        step4Columns: [],
        step4DeselectDbDup: 0,
        step4DeselectPendingDup: 0,
        step4HasDeselectReasons: false,
        step4MissingAssetCount: 0,
        step4Rows: [],
        step4SelectedCount: 0,
        step4SelectedDuplicateCount: 0,
        step4TotalCount: 0,
        step4UnresolvedCount: 1,
        autoFixBrokerOpening: vi.fn(),
        confidenceBadgeClass: () => '',
        openAssetInspector: vi.fn(),
        openBrokerOpeningEditById: vi.fn(),
        openMergeFromCard: vi.fn(),
        recheckOpenings: vi.fn(),
        resolveAssetManual,
        startCreateAsset,
        step4DeselectAll: vi.fn(),
        step4SelectAll: vi.fn(),
        step4SelectVisible: vi.fn(),
    };
    render(ReviewStep, {props: props as unknown as ComponentProps<typeof ReviewStep>});
    return {resolveAssetManual, startCreateAsset};
}

async function openPicker(): Promise<HTMLElement> {
    const picker = screen.getByTestId('asset-select');
    await fireEvent.click(within(picker).getByTestId('asset-select-trigger'));
    await waitFor(() => expect(within(picker).queryByRole('listbox')).toHaveAttribute('aria-busy', 'false'));
    return picker;
}

const optionIds = (picker: HTMLElement): string[] =>
    within(picker)
        .queryAllByTestId(/^search-select-option-/)
        .map((element) => (element.getAttribute('data-testid') ?? '').replace('search-select-option-', ''));

afterEach(() => {
    cleanup();
});

describe('ReviewStep — the asset picker of a resolve card', () => {
    it('leads with the file’s candidate, then active assets by name, then the inactive ones', async () => {
        mountReview();

        const picker = await openPicker();

        expect(optionIds(picker)).toEqual(['3', '1', '2', '9']);
        expect(within(picker).getByTestId('search-select-option-3')).toHaveTextContent('importWizard.confidence.medium');
    });

    it('a choice resolves the card with its asset', async () => {
        const {resolveAssetManual} = mountReview();
        const picker = await openPicker();

        await fireEvent.click(within(picker).getByTestId('search-select-option-2'));

        expect(resolveAssetManual).toHaveBeenCalledExactlyOnceWith(-1, 2, RESOLUTION);
    });

    it('«new asset» keeps the specs’ id and starts the creation for this card', async () => {
        const {startCreateAsset} = mountReview();
        const picker = await openPicker();

        await fireEvent.click(within(picker).getByTestId('search-select-create-new'));

        expect(startCreateAsset).toHaveBeenCalledExactlyOnceWith(RESOLUTION);
    });
});
