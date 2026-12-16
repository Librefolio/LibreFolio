// @vitest-environment jsdom
/**
 * EventCreateMiniModal — the help beside «Valore» (PF-E1). The formula of the proposed value is told in words in a help beside
 * the field's label, never as a line under the field; a split asks for a ratio, which has no such formula, so it has none.
 * Asserted on `data-testid` only, never on a translated text.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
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

import {zodiosApi} from '$lib/api';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import EventCreateMiniModal from './EventCreateMiniModal.svelte';

function mount(defaultEventType: string, suggestedAmount = '') {
    render(EventCreateMiniModal, {props: {open: true, assetId: 7, assetName: 'PEPE', assetCurrency: 'EUR', defaultDate: '2024-03-10', defaultEventType, suggestedAmount}});
}

beforeAll(async () => {
    await setupI18n();
    // The window starts on the first event the server's table links to the transaction: an adjustment on a split.
    vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(structuredClone(SERVER_TYPES_ANSWER));
    await ensureTypesLoaded();
});

afterEach(() => cleanup());

describe('EventCreateMiniModal — the value help', () => {
    it('a dividend or an interest has the help beside its value', async () => {
        mount('INTEREST', '0.625');
        await screen.findByTestId('event-create-mini-modal');
        expect(screen.getByTestId('event-create-value-help')).toBeInTheDocument();
        await waitFor(() => expect(screen.getByTestId('event-create-amount')).toHaveValue('0.625'));
    });

    it('the proposed value is shown whole: six decimals are not cut to two', async () => {
        mount('DIVIDEND', '0.333333');
        await screen.findByTestId('event-create-mini-modal');
        await waitFor(() => expect(screen.getByTestId('event-create-amount')).toHaveValue('0.333333'));
    });

    it('an adjustment starts as a split, which asks for a ratio and has no such help', async () => {
        mount('ADJUSTMENT');
        await screen.findByTestId('event-create-mini-modal');
        expect(screen.queryByTestId('event-create-value-help')).toBeNull();
    });
});
