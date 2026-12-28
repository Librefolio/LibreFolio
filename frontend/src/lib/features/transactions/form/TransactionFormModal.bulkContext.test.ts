// @vitest-environment jsdom
/**
 * TransactionFormModal — «Validate now» on a row of the Bulk editor.
 *
 * The form sends its row together with the other rows of the batch (`getBulkContext`), its own at the end of
 * `creates[]` / `updates[]`. The answer covers the whole batch, so the form must take only what names its own rows: the
 * average cost (`wac_results`, by operation and index) and the problems. Every figure here is invented.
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

/** Another row of the same batch, also asking for its average cost. */
const otherRow = {type: 'ADJUSTMENT', broker_id: 17, asset_id: 7, date: '2024-03-01', quantity: '4', cost_basis_mode: 'auto'};

/** The draft of the Bulk the form is opened on. */
const myRow = {id: -1, broker_id: 17, asset_id: 42, type: 'ADJUSTMENT', date: '2024-03-10', quantity: '2', cash: null, related_transaction_id: null, partner_broker_id: null, tags: [], description: '', cost_basis_override: null, cost_basis_mode: 'auto', asset_event_id: null};

const wacResult = (index: number, code: string, amount: string) => ({operation: 'create', index, wac: {code, amount}, wac_qualifying_txs: [], wac_missing_pairs: []});

/** The two halves of a transfer drafted in the Bulk: the receiver asks for its average cost. */
const transfer = [
    {...myRow, type: 'TRANSFER', quantity: '-2', cost_basis_mode: null},
    {...myRow, id: -2, type: 'TRANSFER', broker_id: 18},
];

async function validateOnBulkRow(answer: {issues?: unknown[]; wac_results?: unknown[]}, items: unknown[] = [myRow]) {
    vi.mocked(validateTransactions).mockResolvedValue({committed: false, issues: answer.issues ?? [], rawResponse: {wac_results: answer.wac_results ?? []}} as never);
    render(TransactionFormModal, {open: true, mode: 'create', items: items as never, onClose: vi.fn(), getBulkContext: () => ({creates: [otherRow], updates: [], deletes: []})});
    await screen.findByTestId('tx-form-quantity');
    await fireEvent.click(screen.getByTestId('tx-form-validate-now'));
    await waitFor(() => expect(screen.getByTestId('tx-form-modal-root')).toHaveAttribute('data-validate-runs', '1'));
}

beforeEach(async () => {
    vi.clearAllMocks();
    vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(types);
    await setupI18n();
    await ensureTypesLoaded();
});

afterEach(cleanup);

describe('TransactionFormModal — the answer for a whole batch, read for one row', () => {
    it('sends its row after the others of the batch', async () => {
        await validateOnBulkRow({});
        const payload = vi.mocked(validateTransactions).mock.lastCall![0] as unknown as {creates: Array<{asset_id: number}>};
        expect(payload.creates.map((c) => c.asset_id)).toEqual([7, 42]);
    });

    it('shows the average cost of its own row, not of the first row that has one', async () => {
        await validateOnBulkRow({wac_results: [wacResult(0, 'USD', '999'), wacResult(1, 'EUR', '12.5')]});
        const amount = screen.getByTestId('tx-form-cost-basis-input-amount') as HTMLInputElement;
        await waitFor(() => expect(amount.value).toBe('12.5'));
    });

    it('takes no average cost when only another row has one', async () => {
        await validateOnBulkRow({wac_results: [wacResult(0, 'USD', '999')]});
        const amount = screen.getByTestId('tx-form-cost-basis-input-amount') as HTMLInputElement;
        expect(amount.value).toBe('');
    });

    it('of a pair, takes the cost of its receiving half and only the problems of its two halves', async () => {
        const issue = (index: number, code: string) => ({operation: 'create', index, error: code, code});
        await validateOnBulkRow({wac_results: [wacResult(0, 'USD', '999'), wacResult(2, 'EUR', '12.5')], issues: [issue(0, 'otherRowProblem'), issue(2, 'myRowProblem')]}, transfer);
        const amount = screen.getByTestId('tx-form-cost-basis-input-amount') as HTMLInputElement;
        await waitFor(() => expect(amount.value).toBe('12.5'));
        const codes = screen.queryAllByTestId('tx-form-issue').map((item) => item.dataset.code);
        expect(codes).toEqual(['myRowProblem']);
    });

    // A saved row edited from the Bulk: its place is in `updates[]`, and the answer names rows by operation and index, so
    // a result `create:1` or `update:0` is another row's even though it is the same type and the same index number.
    it('of an edited row, takes the cost named by its own operation and index', async () => {
        vi.mocked(validateTransactions).mockResolvedValue({
            committed: false,
            issues: [],
            rawResponse: {wac_results: [wacResult(1, 'USD', '999'), {...wacResult(0, 'USD', '888'), operation: 'update'}, {...wacResult(1, 'EUR', '12.5'), operation: 'update'}]},
        } as never);
        const savedRow = {...myRow, id: 5};
        const otherSaved = {id: 9, type: 'ADJUSTMENT', broker_id: 17, asset_id: 7, date: '2024-03-01', quantity: '4', cost_basis_mode: 'auto'};
        render(TransactionFormModal, {open: true, mode: 'edit', items: [savedRow] as never, onClose: vi.fn(), getBulkContext: () => ({creates: [otherRow], updates: [otherSaved], deletes: []})});
        await screen.findByTestId('tx-form-quantity');
        await fireEvent.click(screen.getByTestId('tx-form-validate-now'));
        await waitFor(() => expect(screen.getByTestId('tx-form-modal-root')).toHaveAttribute('data-validate-runs', '1'));
        const payload = vi.mocked(validateTransactions).mock.lastCall![0] as unknown as {updates: Array<{id: number}>};
        expect(payload.updates.map((u) => u.id)).toEqual([9, 5]);
        const amount = screen.getByTestId('tx-form-cost-basis-input-amount') as HTMLInputElement;
        await waitFor(() => expect(amount.value).toBe('12.5'));
    });
});
