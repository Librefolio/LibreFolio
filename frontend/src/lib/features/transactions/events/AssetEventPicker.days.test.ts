// @vitest-environment jsdom
/**
 * AssetEventPicker — the width of its window: remembered in the browser, and one read for a burst of changes.
 *
 * The browser's storage is a local map, so the stored key and its format are read back exactly. The network is a local
 * spy and nothing asserts a translated text.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {zodiosApi} from '$lib/api';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn()},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

import AssetEventPicker from './AssetEventPicker.svelte';

const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
const KEY = 'librefolio-event-picker-days';
let stored: Map<string, string>;

/** Every date range asked for, in order. */
const ranges = () => query.mock.calls.map((call) => (call[0] as unknown as Array<{date_range: {start: string; end: string}}>)[0].date_range);
const mount = (txDate = '2024-06-10') => render(AssetEventPicker, {props: {assetId: 7, txDate, value: null, onChange: vi.fn()}});
const slider = () => screen.getByTestId('tx-form-event-slider').querySelector('input') as HTMLInputElement;
/** Well past the wait before a read. */
const settle = () => vi.advanceTimersByTimeAsync(1_000);

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    stored = new Map();
    vi.stubGlobal('localStorage', {
        getItem: (key: string) => stored.get(key) ?? null,
        setItem: (key: string, value: string) => void stored.set(key, value),
        removeItem: (key: string) => void stored.delete(key),
    });
    query.mockReset();
    query.mockResolvedValue({items: [{events: []}]} as never);
    vi.useFakeTimers();
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

describe('AssetEventPicker — the remembered width', () => {
    it.each([
        ['the stored width', '12', {start: '2024-05-29', end: '2024-06-22'}],
        ['the widest one', '30', {start: '2024-05-11', end: '2024-07-10'}],
        ['the narrowest one', '1', {start: '2024-06-09', end: '2024-06-11'}],
    ])('reads %s', async (_name, value, range) => {
        stored.set(KEY, value);
        mount();
        await settle();

        expect(ranges()).toEqual([range]);
    });

    it.each([
        ['nothing stored', null],
        ['an empty string', ''],
        ['zero', '0'],
        ['past the widest', '31'],
        ['not a number', 'wide'],
    ])('falls back to 7 days with %s', async (_name, value) => {
        if (value !== null) stored.set(KEY, value);
        mount();
        await settle();

        expect(ranges()).toEqual([{start: '2024-06-03', end: '2024-06-17'}]);
    });

    it('stores the width the slider is moved to, as its digits', async () => {
        mount();
        await settle();
        await fireEvent.click(screen.getByTestId('tx-form-event-picker-trigger'));

        await fireEvent.input(slider(), {target: {value: '9'}});

        expect(stored.get(KEY)).toBe('9');
    });
});

describe('AssetEventPicker — one read for a burst of changes', () => {
    it('asks once, with the last date', async () => {
        const view = mount('2024-06-10');
        // Changes closer together than the wait before a read.
        await vi.advanceTimersByTimeAsync(100);
        await view.rerender({txDate: '2024-06-11'});
        await vi.advanceTimersByTimeAsync(100);
        await view.rerender({txDate: '2024-06-12'});
        await settle();

        expect(ranges()).toEqual([{start: '2024-06-05', end: '2024-06-19'}]);
    });

    it('does not ask after the field is gone', async () => {
        const view = mount();
        view.unmount();
        await settle();

        expect(query).not.toHaveBeenCalled();
    });
});
