// @vitest-environment jsdom
/**
 * ReviewStep — the «already represented without an account export» note (IP-4, L10d). Component test (Vitest + jsdom).
 *
 * A Crédit Agricole file imported without its account export gives rows the parse lists in `represented_indexes`: they fall
 * on days LibreFolio already holds with the account, so they are shown and never selected. The review step says how many
 * OPERATIONS that is (never the neutral legs): `import-wizard-represented-no-account`, `data-count` = the number, worded by
 * `importWizard.reportSet.alreadyRepresentedNoAccount` (count = the same number); none: no note.
 *
 * Text: `$lib/i18n` is a key echo (`key(name=value)`), so the note is proved by its key and number.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {readable, writable} from 'svelte/store';
import {cleanup, render, screen} from '$test/component';

vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const shown = (key: string, options?: {values?: Record<string, unknown>}) => {
        const values = options?.values;
        if (!values) return key;
        const listed = Object.keys(values)
            .sort()
            .map((name) => `${name}=${String(values[name])}`);
        return `${key}(${listed.join(', ')})`;
    };
    const translator = readable(shown);
    return {...actual, _: translator, t: translator, locale: writable('en')};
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
vi.mock('$lib/components/table/DataTable.svelte', async () => ({default: (await import('$test/harness/DataTableRowClassStub.svelte')).default}));
vi.mock('$lib/components/table/ColumnVisibilityToggle.svelte', async () => ({default: (await import('$test/harness/DataTableStub.svelte')).default}));

import ReviewStep from './ReviewStep.svelte';
import type {MergedTx} from './importTypes';
import {withPreFloorDateTodo} from '$lib/features/transactions/preFloorDate';

import ReviewStep from './ReviewStep.svelte';
import type {MergedTx} from './importTypes';

const NOTE = 'import-wizard-represented-no-account';

function row(index: number): MergedTx {
    return {
        index,
        sourceFileId: 'file-1',
        sourceIndex: index,
        tx: {broker_id: 1, type: 'BUY', date: '2024-03-10', asset_id: 5, quantity: '1', tags: [], description: `Invented row ${index}`} as MergedTx['tx'],
        selected: false,
        duplicateStatus: 'unique',
        dupMatches: [],
        todos: [],
    } as MergedTx;
}

function mountReview(represented: number | undefined) {
    const rows = [row(0), row(1)];
    const props: Record<string, unknown> = {
        assetResolutions: [],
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
        step4BeforeHistoryCount: 2,
        step4BeforeOpeningCount: 0,
        step4Columns: [],
        step4DeselectDbDup: 0,
        step4DeselectPendingDup: 0,
        step4HasDeselectReasons: false,
        step4MissingAssetCount: 0,
        step4Rows: rows,
        step4SelectedCount: 0,
        step4SelectedDuplicateCount: 0,
        step4TotalCount: 0,
        step4UnresolvedCount: 0,
        autoFixBrokerOpening: vi.fn(),
        clearResolution: vi.fn(),
        confidenceBadgeClass: () => '',
        openAssetInspector: vi.fn(),
        openBrokerOpeningEditById: vi.fn(),
        openMergeFromCard: vi.fn(),
        recheckOpenings: vi.fn(),
        resolveAssetManual: vi.fn(),
        startCreateAsset: vi.fn(),
        step4DeselectAll: vi.fn(),
        step4SelectAll: vi.fn(),
        step4SelectVisible: vi.fn(),
    };
    if (represented !== undefined) props.step4RepresentedNoAccountCount = represented;
    return render(ReviewStep, {props: props as unknown as ComponentProps<typeof ReviewStep>});
}

afterEach(() => {
    cleanup();
});

describe('ReviewStep — the represented-without-account note', () => {
    it('shows the count of operations, worded by its key', () => {
        mountReview(3);
        const note = screen.getByTestId(NOTE);
        expect(note).toHaveAttribute('data-count', '3');
        expect(note.textContent).toContain('importWizard.reportSet.alreadyRepresentedNoAccount');
        expect(note.textContent).toContain('count=3');
    });

    it.each([0, undefined])('shows nothing when the count is %s', (count) => {
        mountReview(count);
        expect(screen.queryByTestId(NOTE)).toBeNull();
    });
});
