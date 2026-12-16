// @vitest-environment jsdom
/**
 * TxBulkBanners — the implied rate of a conversion the merge banner suggests (H2-4, DF-8h-8). Component test.
 *
 * The Bulk editor hands the banner `fxMarketCache`, the market rates it asked for under `fxMarketKey(from, to, date)`.
 * A key absent is a rate still on its way; a key holding null, a pair without a market rate. The chip
 * `promote-suggest-fx-info-<i>` shows the rate the two amounts imply, exact, and its tooltip says:
 *
 *   - «loading» while the key is absent;
 *   - «not available» once the key holds null;
 *   - the market rate and the spread once the key holds a point.
 *
 * Text: `$lib/i18n` is a key echo, so a line is proved by its key. Controls by `data-testid`.
 */
import {describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {readable, writable} from 'svelte/store';
import {fireEvent, render, screen} from '$test/component';
import {fxMarketKey} from '$lib/features/fx/fxMarketLookup';
import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';

vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const translator = readable((key: string) => key);
    return {...actual, _: translator, t: translator, locale: writable('en')};
});
vi.mock('$lib/api', () => {
    const zodiosApi = new Proxy({}, {get: () => vi.fn(async () => undefined)});
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});

import TxBulkBanners from './TxBulkBanners.svelte';

const DATE = '2026-03-02';
/** A withdrawal of 1000 EUR and a deposit of 1085 USD the same day: EUR → USD @ 1.0850. */
const OPS = [
    {tempId: 'a', op: 'create', fields: {type: 'WITHDRAWAL', date: DATE, cash: {code: 'EUR', amount: '-1000'}}},
    {tempId: 'b', op: 'create', fields: {type: 'DEPOSIT', date: DATE, cash: {code: 'USD', amount: '1085'}}},
];
const KEY = fxMarketKey('EUR', 'USD', DATE);

function mountBanners(fxMarketCache: Map<string, FxDataPoint | null>) {
    const props = {
        commitFailed: false,
        formError: null,
        fxMarketCache,
        issues: [],
        issuesDismissed: false,
        lastDraftKey: '',
        lastIssueDraftKey: '',
        ops: OPS,
        promoteAllOpen: false,
        promoteBannerSeen: false,
        syncFxLoading: false,
        tableRef: undefined,
        todoBlockersExpanded: false,
        todoWarningsExpanded: true,
        allSuggestions: [],
        balanceIssues: [],
        bannerSuggestions: [{tempIdA: 'a', tempIdB: 'b', targetType: 'FX_CONVERSION'}],
        fieldIssues: [],
        hasPairedDelete: false,
        hasWacFxIssues: false,
        mergeAllPairs: [],
        resolverCtx: {},
        showIssuesBanner: false,
        todoBlockerEntries: [],
        todoWarningEntries: [],
        todoWarningRowCount: 0,
        visibleOps: OPS,
        AUTO_VALIDATE_THRESHOLD: 50,
        bulkDisplayText: (_key: string, fallback: string) => fallback,
        getIssueRows: () => [],
        getVisualRowLabel: () => '',
        handleSyncFx: async () => {},
        issueRowsLabel: () => '',
        jumpToIssue: () => {},
        jumpToTodoRow: () => {},
        triggerPromoteFromSuggestion: () => {},
        possibleSplitEntries: [],
        onSplitCreate: () => {},
        onSplitLink: () => {},
    };
    return render(TxBulkBanners, {props: props as unknown as ComponentProps<typeof TxBulkBanners>});
}

async function openTooltip(): Promise<string> {
    const chip = screen.getByTestId('promote-suggest-fx-info-0');
    await fireEvent.click(chip);
    return screen.getByRole('tooltip').textContent ?? '';
}

describe('TxBulkBanners — the implied rate of a suggested conversion', () => {
    it('shows the rate the two amounts imply, exact, from the paying currency', () => {
        mountBanners(new Map());

        const chip = screen.getByTestId('promote-suggest-fx-info-0');
        expect(chip.dataset.rate).toBe('1.085');
        expect(chip.textContent).toContain('@ 1.0850');
    });

    it('a market rate still on its way (key absent) reads «loading»', async () => {
        mountBanners(new Map());

        const text = await openTooltip();
        expect(text).toContain('transactions.fxInfo.loading');
        expect(text).not.toContain('transactions.fxInfo.marketNotAvailable');
    });

    it('a pair without a market rate (key holding null) reads «not available»', async () => {
        mountBanners(new Map([[KEY, null]]));

        const text = await openTooltip();
        expect(text).toContain('transactions.fxInfo.marketNotAvailable');
        expect(text).not.toContain('transactions.fxInfo.loading');
    });

    it('a market rate that arrived gives the spread', async () => {
        mountBanners(new Map([[KEY, {date: DATE, rate: 1.08, inverseRate: 0.925925925925926, backwardFillInfo: null}]]));

        // 1.085 - 1.08 = +0.005, +0.462962962962963 % → +0.46%
        expect(await openTooltip()).toContain('+0.0050 (+0.46%)');
    });
});
