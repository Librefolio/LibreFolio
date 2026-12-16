// @vitest-environment jsdom
/**
 * TxFormSideModals — the value «+ Nuovo evento» proposes (PF-E1, PF-D49).
 *
 * The backend sends the quantity held at the start of the day and the quote base for the broker, asset and day the form has
 * (`POST /transactions/event-value-basis`); the window proposes income ÷ quantity × base. Inside the Bulk, a draft of the same
 * broker and asset that has a quantity makes the proposal empty: the backend's quantity does not know it. Asserted on the
 * field's value and on what is asked of the backend; the network is a local spy.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';

const mocks = vi.hoisted(() => ({basis: vi.fn()}));

vi.mock('$lib/api', () => {
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (prop === 'event_value_basis_api_v1_transactions_event_value_basis_post') return mocks.basis;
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
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    getAssetInfo: vi.fn(() => ({display_name: 'BTP 2030', currency: 'EUR'})),
}));
vi.mock('../txStore.svelte', () => ({txStoreGet: vi.fn(() => undefined)}));

import TxFormSideModals from './TxFormSideModals.svelte';
import type {FormDraft} from './txFormTypes';

const DRAFT = {broker_id: 3, asset_id: 42, type: 'INTEREST', date: '2026-03-02', quantity: '', cash: {code: 'EUR', amount: '12.50'}, tags: [], description: '', asset_event_id: null, cost_basis_override: null, link_uuid: null} as unknown as FormDraft;

function mount(draft: FormDraft, getBulkContext?: () => {creates: Record<string, unknown>[]; updates: Record<string, unknown>[]; deletes: number[]}) {
    render(TxFormSideModals, {
        props: {
            zIndex: 60,
            createBrokerOpen: false,
            createAssetOpen: false,
            createEventOpen: true,
            onBrokerCreated: vi.fn(),
            onAssetCreated: vi.fn(),
            draft,
            getBulkContext,
            onEventCreated: vi.fn(),
            showFxSyncModal: false,
            fxSyncDateStart: '',
            fxSyncDateEnd: '',
            fxSyncPairs: [],
            onFxSynced: vi.fn(),
        },
    });
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    mocks.basis.mockReset();
    mocks.basis.mockResolvedValue([{broker_id: 3, asset_id: 42, date: '2026-03-02', held_quantity: '2000', quote_base_quantity: 100}]);
});

afterEach(() => cleanup());

describe('TxFormSideModals — the proposed value of a new event', () => {
    it('asks the backend for the broker, the asset and the day, and proposes income ÷ quantity × base', async () => {
        mount(DRAFT);

        await waitFor(() => expect(screen.getByTestId('event-create-amount')).toHaveValue('0.625'));
        expect(mocks.basis).toHaveBeenCalledWith([{broker_id: 3, asset_id: 42, date: '2026-03-02'}]);
    });

    it('stays empty when nothing is held at the start of the day', async () => {
        mocks.basis.mockResolvedValue([{broker_id: 3, asset_id: 42, date: '2026-03-02', held_quantity: '0', quote_base_quantity: 100}]);
        mount(DRAFT);

        await waitFor(() => expect(mocks.basis).toHaveBeenCalled());
        await screen.findByTestId('event-create-amount');
        expect(screen.getByTestId('event-create-amount')).toHaveValue('');
    });

    it('stays empty when the backend answers nothing or fails', async () => {
        mocks.basis.mockRejectedValue(new Error('boom'));
        mount(DRAFT);

        await waitFor(() => expect(mocks.basis).toHaveBeenCalled());
        expect(screen.getByTestId('event-create-amount')).toHaveValue('');
    });

    it('asks nothing for another type than a dividend or an interest', async () => {
        mount({...DRAFT, type: 'ADJUSTMENT'} as FormDraft);

        await screen.findByTestId('event-create-amount');
        expect(mocks.basis).not.toHaveBeenCalled();
    });

    it('inside the Bulk, a draft of the same broker and asset with a quantity leaves it empty', async () => {
        mount(DRAFT, () => ({creates: [{broker_id: 3, asset_id: 42, quantity: '1000'}], updates: [], deletes: []}));

        await waitFor(() => expect(mocks.basis).toHaveBeenCalled());
        await screen.findByTestId('event-create-amount');
        expect(screen.getByTestId('event-create-amount')).toHaveValue('');
    });

    it('inside the Bulk, drafts of another asset do not stop it', async () => {
        mount(DRAFT, () => ({creates: [{broker_id: 3, asset_id: 99, quantity: '1000'}], updates: [], deletes: []}));

        await waitFor(() => expect(screen.getByTestId('event-create-amount')).toHaveValue('0.625'));
    });
});
