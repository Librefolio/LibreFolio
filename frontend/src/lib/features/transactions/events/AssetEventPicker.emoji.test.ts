// @vitest-environment jsdom
/**
 * AssetEventPicker — the emoji of an event type is the backend's (K7a L11, D0 duplicates).
 *
 * The picker kept its own table of icons (💰 🏦 ✂️ 📊 📅): a second copy of what the backend says per event type
 * (`type_metadata.py`) and the transaction type store serves through `getEventTypeEmoji`. The picker now asks the store, and asks it
 * to load (the pages that show the picker may be opened with the table not yet fetched). The store is a stub here that writes the
 * type itself, so the test reads where the emoji comes from, not which emoji it is.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';

const ensureTypesLoaded = vi.hoisted(() => vi.fn(async () => undefined));

vi.mock('$lib/api', () => ({
    zodiosApi: {
        query_events_bulk_api_v1_assets_events_query_post: vi.fn(async () => ({items: [{events: [{id: 5, date: '2024-06-10', type: 'INTEREST', value: {amount: '12', code: 'EUR'}, notes: null}]}]})),
        get_events_by_ids_api_v1_assets_events_get: vi.fn(async () => ({items: [{events: [{id: 5, date: '2024-06-10', type: 'INTEREST', value: {amount: '12', code: 'EUR'}, notes: null}]}]})),
    },
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

vi.mock('$lib/features/transactions/transactionTypeStore', async () => {
    const {writable} = await import('svelte/store');
    return {ensureTypesLoaded, getEventTypeEmoji: (type: string | null | undefined) => `<${type}>`, typesVersion: writable(0)};
});

import AssetEventPicker from './AssetEventPicker.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('AssetEventPicker — the icon of the selected event', () => {
    it('is the store’s emoji of its type, not a table of the picker’s own', async () => {
        render(AssetEventPicker, {props: {assetId: 7, txDate: '2024-06-10', value: 5, onChange: vi.fn()}});

        const trigger = screen.getByTestId('tx-form-event-picker-trigger');
        await waitFor(() => expect(trigger.textContent).toContain('<INTEREST>'));
        expect(trigger.textContent).not.toContain('🏦');
    });

    it('asks the store to load the types', async () => {
        render(AssetEventPicker, {props: {assetId: 7, txDate: '2024-06-10', value: null, onChange: vi.fn()}});
        await waitFor(() => expect(ensureTypesLoaded).toHaveBeenCalled());
    });
});
