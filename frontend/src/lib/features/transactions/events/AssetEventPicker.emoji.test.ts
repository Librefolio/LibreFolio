// @vitest-environment jsdom
/**
 * AssetEventPicker — the tile of an event type: the backend's emoji (K7a L11, D0 duplicates) on the tint of the charts.
 *
 * The picker kept its own table of icons (💰 🏦 ✂️ 📊 📅): a second copy of what the backend says per event type
 * (`type_metadata.py`) and the transaction type store serves through `getEventTypeEmoji`. The picker now asks the store, and asks it
 * to load (the pages that show the picker may be opened with the table not yet fetched). The store is a stub here that writes the
 * type itself, so the test reads where the emoji comes from, not which emoji it is.
 *
 * The tint is the colour the price tooltip names the event with (round 5, GR-D40): a dividend and an interest wear the
 * colour of their income, the other types are neutral. It is compared with the charts' own entries, never with a list.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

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

import {zodiosApi} from '$lib/api';
import {CHART_TOOLTIP_COLORS, INCOME_EVENT_COLORS} from '$lib/theme/chartTheme';
import {roleNow, rolePair, type SeriesRole} from '$lib/theme/seriesRoles';
import AssetEventPicker from './AssetEventPicker.svelte';
import {EVENT_TYPES_ALL} from './eventTypes';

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

describe('AssetEventPicker — the tint under the icon', () => {
    const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
    // Back to the one event of the mock above.
    afterEach(() => query.mockReset());

    /** The tint of each type's tile, read in the open list. */
    async function tints(): Promise<Map<string, string[]>> {
        const events = EVENT_TYPES_ALL.map((type, index) => ({id: 100 + index, date: '2024-06-10', type, value: {amount: '12', code: 'EUR'}, notes: null}));
        query.mockResolvedValue({items: [{events}]} as never);
        render(AssetEventPicker, {props: {assetId: 7, txDate: '2024-06-10', value: null, onChange: vi.fn()}});
        await fireEvent.click(screen.getByTestId('tx-form-event-picker-trigger'));
        const list = await screen.findByTestId('tx-form-event-picker-dropdown');
        const tile = (type: string) => within(list).findByText(`<${type}>`, {}, {timeout: 5_000});
        const read = new Map<string, string[]>();
        for (const type of EVENT_TYPES_ALL)
            read.set(
                type,
                [...(await tile(type)).classList].filter((name) => name.startsWith('bg-')),
            );
        return read;
    }

    it('is the income’s colour of the charts for a dividend and an interest, neutral for the types that are no income', async () => {
        const tint = await tints();
        const income = {DIVIDEND: INCOME_EVENT_COLORS.dividend, INTEREST: INCOME_EVENT_COLORS.lotInterest};
        for (const [type, colour] of Object.entries(income)) {
            const [name, ...others] = tint.get(type) ?? [];
            expect(others, type).toEqual([]);
            const role = /^bg-lf-(cat-[a-z-]+)-soft$/.exec(name ?? '')?.[1];
            expect(role, `${type}: the tint of a category, not of a state (${name})`).toBeDefined();
            expect(rolePair(`--lf-${role}` as SeriesRole), type).toEqual(colour);
        }
        const neutral = EVENT_TYPES_ALL.filter((type) => !(type in income));
        expect(neutral.length, 'barrier: some types are no income').toBeGreaterThan(2);
        for (const type of neutral) {
            expect(CHART_TOOLTIP_COLORS.eventBadge(type).text, `${type}: neutral in the price tooltip too`).toBe(roleNow('--lf-text-secondary'));
            expect(tint.get(type), type).toEqual(['bg-lf-neutral']);
        }
    }, 30_000);
});
