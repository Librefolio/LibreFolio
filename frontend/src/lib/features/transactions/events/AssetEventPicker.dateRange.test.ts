// @vitest-environment jsdom
/**
 * AssetEventPicker — the date window it asks the backend for (FE-B2, D0 duplicates).
 *
 * The picker reads the events of an asset within ± N days of the transaction's date, and ± 365 days
 * when the selected event is outside that list. The window is a pair of calendar days: shifting a day
 * must not depend on the browser's time zone. A shift done on local midnight and read back as UTC
 * loses a day whenever it crosses a daylight-saving change — in Europe/Rome, 25 March 2024 + 7 days
 * came back as 31 March, and 28 October 2024 − 7 days as 20 October.
 *
 * The network is a local spy: nothing is owned in a database, and only the request's dates are asserted.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, setupI18n, waitFor} from '$test/component';
import {zodiosApi} from '$lib/api';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn(async () => ({items: [{events: []}]}))},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

import AssetEventPicker from './AssetEventPicker.svelte';

const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
const ASSET_ID = 7;

/** Every date range the picker asked for, in order. */
function requestedRanges(): Array<{start: string; end: string}> {
    return query.mock.calls.map((call) => (call[0] as unknown as Array<{date_range: {start: string; end: string}}>)[0].date_range);
}

function mount(txDate: string, value: number | null = null) {
    render(AssetEventPicker, {props: {assetId: ASSET_ID, txDate, value, onChange: vi.fn()}});
}

let previousTimeZone: string | undefined;

beforeAll(async () => {
    await setupI18n();
    previousTimeZone = process.env.TZ;
    process.env.TZ = 'Europe/Rome';
});

afterAll(() => {
    if (previousTimeZone === undefined) delete process.env.TZ;
    else process.env.TZ = previousTimeZone;
});

beforeEach(() => {
    query.mockClear();
    // The slider's width is remembered per browser (the picker reads it in a try): start from the default, 7 days.
    globalThis.localStorage?.removeItem?.('librefolio-event-picker-days');
});

afterEach(() => cleanup());

describe('AssetEventPicker — the window is calendar days, whatever the time zone (FE-B2)', () => {
    it.each([
        ['crossing the spring change (end of March)', '2024-03-25', {start: '2024-03-18', end: '2024-04-01'}],
        ['crossing the autumn change (end of October)', '2024-10-28', {start: '2024-10-21', end: '2024-11-04'}],
        ['with no change inside the window', '2024-06-10', {start: '2024-06-03', end: '2024-06-17'}],
    ])('± 7 days %s', async (_name, txDate, expected) => {
        mount(txDate);
        await waitFor(() => expect(query).toHaveBeenCalled());
        expect(requestedRanges()).toEqual([expected]);
    });

    it('± 365 days for a selected event outside the list, across a change', async () => {
        // 30 March 2024 is winter time; 31 March 2023 is summer time.
        mount('2024-03-30', 999);
        await waitFor(() => expect(requestedRanges()).toContainEqual({start: '2023-03-31', end: '2025-03-30'}));
        await waitFor(() => expect(requestedRanges()).toContainEqual({start: '2024-03-23', end: '2024-04-06'}));
    });
});
