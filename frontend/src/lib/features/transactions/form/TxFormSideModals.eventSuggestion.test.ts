// @vitest-environment jsdom
/**
 * TxFormSideModals — what the form hands the «new event» window as its starting amount (DF-8i). Component test.
 *
 * The window reads `suggestedAmount` as money for a dividend or an interest, and as the ratio for a SPLIT, taken as it
 * is. The form's suggestion is its cash amount, money: it is offered only to a transaction whose events are money. A
 * type that can link a SPLIT (ADJUSTMENT) gets none, so a cash amount left in the draft (1500) never becomes a split
 * ratio of 1500. The Bulk editor's own ratio suggestion (`possibleSplit.suggestedRatio`) is another path and stays.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {writable} from 'svelte/store';
import {render, screen, setupI18n} from '$test/component';
import {zodiosApi} from '$lib/api';
import {SERVER_TYPES_ANSWER} from '$test/serverEventTypes';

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
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()}}));
vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));

import TxFormSideModals from './TxFormSideModals.svelte';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';

beforeAll(async () => {
    vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(structuredClone(SERVER_TYPES_ANSWER));
    await ensureTypesLoaded();
    await setupI18n();
});

/** The form's side windows with the «new event» one open, for a draft of `type` holding `cash`. */
function openEventWindow(type: string, cash: {code: string; amount: string} | null): HTMLInputElement {
    const draft = {type, asset_id: 7, date: '2024-03-10', cash};
    render(TxFormSideModals, {
        props: {
            zIndex: 50,
            createBrokerOpen: false,
            createAssetOpen: false,
            createEventOpen: true,
            onBrokerCreated: () => {},
            onAssetCreated: () => {},
            draft,
            onEventCreated: () => {},
            showFxSyncModal: false,
            fxSyncDateStart: '',
            fxSyncDateEnd: '',
            fxSyncPairs: [],
            onFxSynced: () => {},
        } as never,
    });
    return screen.getByTestId('event-create-amount') as HTMLInputElement;
}

describe('the starting amount of the «new event» window opened from the form', () => {
    it('an ADJUSTMENT (its event a SPLIT) with a cash amount left: the ratio starts empty', () => {
        expect(openEventWindow('ADJUSTMENT', {code: 'EUR', amount: '1500'}).value).toBe('');
    });

    it('a DIVIDEND keeps its cash amount as the suggestion', () => {
        expect(openEventWindow('DIVIDEND', {code: 'EUR', amount: '12.5'}).value).toBe('12.50');
    });
});
