// @vitest-environment jsdom
/**
 * TransactionFormModal — «Sync FX rates» from a missing-rate problem.
 *
 * The backend names a pair as it likes (`USD/EUR`, `eur-usd`); the sync spells it as `pairSlug` does (`EUR-USD`, ordered,
 * upper case), and one pair named twice is synced once. Every figure here is invented.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {zodiosApi} from '$lib/api';
import {schemas} from '$lib/api/generated';
import {validateTransactions} from '$lib/features/transactions/txCommitApi';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';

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
vi.mock('$lib/stores/reference/brokerStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/brokerStore')>()),
    ensureBrokersLoaded: vi.fn().mockResolvedValue(undefined),
    // The stubbed load «reads» the list (BRK-2).
    areBrokersLoaded: vi.fn(() => true),
    refreshAllBrokers: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/currencyStore')>()),
    ensureCurrenciesLoaded: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    ensureAssetsLoaded: vi.fn().mockResolvedValue(undefined),
    refreshAllAssets: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()}}));
vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/reference/fxRoutesStore', () => ({
    fxRoutesVersion: writable(0),
    ensureFxRoutesLoaded: vi.fn(async () => undefined),
    getConfiguredCurrencySet: vi.fn(() => new Set(['EUR', 'USD'])),
}));
vi.mock('$lib/features/transactions/txCommitApi', () => ({commitTransactions: vi.fn(), validateTransactions: vi.fn()}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/onboarding/onboardingGuide.svelte')>()),
    onboardingGuide: {active: null, queuedFlow: null, queuedFlows: [], queuedGuides: [], maybeStartContextual: vi.fn(() => false), queueContextual: vi.fn(), clearQueued: vi.fn(), maybeStartQueued: vi.fn(() => false), dismissHost: vi.fn()},
}));

const types = schemas.TXTypesResponse.parse({
    transaction_types: [
        {
            code: 'ADJUSTMENT',
            name: 'Adjustment',
            description: 'Manual quantity correction',
            icon_slug: 'adjustment',
            doc_slug: 'adjustment',
            asset_mode: 'required',
            cash_mode: 'forbidden',
            quantity_mode: 'required',
            requires_link: false,
            quantity_sign: 'nonzero',
            cash_sign: 'zero',
            event_compatible: true,
            cost_basis_mode: 'required_qty_pos',
        },
        {
            code: 'TRANSFER',
            name: 'Asset Transfer',
            description: 'Asset transfer between brokers',
            icon_slug: 'transfer',
            doc_slug: 'transfer',
            asset_mode: 'required',
            cash_mode: 'forbidden',
            quantity_mode: 'required',
            requires_link: true,
            quantity_sign: 'nonzero',
            cash_sign: 'zero',
            event_compatible: false,
            pair_form_layout: 'transfer_asset',
            cost_basis_mode: 'forbidden',
            cost_basis_pair: ['forbidden', 'required_qty_pos'],
        },
    ],
    event_types: [],
});

import TransactionFormModal from './TransactionFormModal.svelte';

/** The draft of the Bulk the form is opened on. */
const myRow = {id: -1, broker_id: 17, asset_id: 42, type: 'ADJUSTMENT', date: '2024-03-10', quantity: '2', cash: null, related_transaction_id: null, partner_broker_id: null, tags: [], description: '', cost_basis_override: null, cost_basis_mode: 'auto', asset_event_id: null};

beforeEach(async () => {
    vi.clearAllMocks();
    vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(types);
    await setupI18n();
    await ensureTypesLoaded();
});

afterEach(cleanup);

describe('TransactionFormModal — the FX sync a missing rate leads to', () => {
    it("asks the sync for each pair once, in the sync's own spelling", async () => {
        const issue = {operation: 'create', index: 0, code: 'wacFxUnavailable', error: 'wacFxUnavailable', params: {pairs: ['USD/EUR', 'eur-usd', 'GBP/EUR'], pair_details: [{pair: 'USD/EUR', dates: ['2024-03-01']}]}};
        vi.mocked(validateTransactions).mockResolvedValue({committed: false, issues: [issue], rawResponse: {wac_results: []}} as never);
        render(TransactionFormModal, {open: true, mode: 'create', items: [myRow] as never, onClose: vi.fn()});
        await screen.findByTestId('tx-form-quantity');
        await fireEvent.click(screen.getByTestId('tx-form-validate-now'));
        await fireEvent.click(await screen.findByTestId('tx-form-sync-fx-link'));
        const count = await screen.findByTestId('sync-modal-count');
        expect(count.dataset.itemCount).toBe('2');
    });
});
