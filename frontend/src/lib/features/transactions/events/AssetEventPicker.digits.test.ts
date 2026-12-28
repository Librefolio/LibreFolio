// @vitest-environment jsdom
/**
 * AssetEventPicker — the amount of an event in the chooser list shows every digit (DF-8e2).
 *
 * The developer's decision of 15/12/2026: every number a detail, a form or a chooser shows is its FULL value — every digit
 * of the stored decimal string, never cut to a fixed count of decimals, never through a float. The picker writes an
 * event's amount with `formatExactDecimal`'s default cut of 8 decimals, so 0.123456789 reads 0.12345678: two candidates
 * that differ in the 9th decimal look the same. Red today: 0.123456789. Guard, green today and after: an amount within
 * 8 decimals, 0.5.
 *
 * The network is a local spy answering one event, with a note of its own; the event's row is the `role="option"` of
 * the dropdown carrying that note (the amount span has no testid). Only the number is asserted, as a whole token —
 * never the translated words. The language store is `writable('en')`, so on jsdom's en-US browser the number is written
 * en-US; the expected text is Intl's from the decimal STRING.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {hasTint, mutedOnTint} from '$test/mutedOnTint';
import {zodiosApi} from '$lib/api';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn(async () => ({items: [{events: []}]}))},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));
vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));

import AssetEventPicker from './AssetEventPicker.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';

const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
const ASSET_ID = 7;
const TX_DATE = '2024-06-10';
const NOTE = 'DF8e2 picker event';

/** `text` written in en-US with exactly its own decimals, by Intl from the string. */
function intlExact(text: string): string {
    const fraction = text.split('.')[1]?.length ?? 0;
    return new Intl.NumberFormat('en-US', {minimumFractionDigits: fraction, maximumFractionDigits: fraction}).format(text as Intl.StringNumericLiteral);
}

/** `digits` as a whole number in a text: no digit, decimal mark or group separator glued to either side. */
function numberToken(digits: string): RegExp {
    return new RegExp(`(?<![\\d.,])${digits.replace(/\./g, '\\.')}(?![.,]?\\d)`);
}

/** Mount the picker on one event of `amount` in `code`, open it, and return the text of that event's row. */
async function eventRowText(amount: string, code = 'EUR', txCash: {code: string; amount: string} | null = null): Promise<string> {
    query.mockResolvedValue({items: [{events: [{id: 501, date: TX_DATE, type: 'DIVIDEND', value: {code, amount}, notes: NOTE}]}]} as never);
    render(AssetEventPicker, {props: {assetId: ASSET_ID, txDate: TX_DATE, value: null, onChange: vi.fn(), txCash}});
    // The fetch sits behind a 200 ms debounce.
    await waitFor(() => expect(query, 'premise: the picker asked for the events').toHaveBeenCalled(), {timeout: 5_000});

    await fireEvent.click(screen.getByTestId('tx-form-event-picker-trigger'));
    const dropdown = await screen.findByTestId('tx-form-event-picker-dropdown');
    let row: HTMLElement | undefined;
    await waitFor(
        () => {
            row = within(dropdown)
                .queryAllByRole('option')
                .find((option) => option.textContent?.includes(NOTE));
            expect(row, 'premise: the event of this test is listed').toBeDefined();
        },
        {timeout: 5_000},
    );
    return row?.textContent ?? '';
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    query.mockReset();
    globalThis.localStorage?.removeItem?.('librefolio-event-picker-days');
});

afterEach(() => cleanup());

describe('AssetEventPicker — an event amount shows every digit (DF-8e2)', () => {
    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('an amount of 0.123456789 reads 0.123456789 — all 9 decimals, not 8', async () => {
        expect(uiLocale(), 'control: the English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
        const whole = intlExact('0.123456789');
        expect(whole, 'control: Intl writes every digit from the string').toBe('0.123456789');

        expect(await eventRowText('0.123456789')).toMatch(numberToken(whole));
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('guard: an amount of 0.5 is listed with its digit, as today', async () => {
        expect(uiLocale(), 'control: the English UI on jsdom’s en-US browser is written en-US').toBe('en-US');

        expect(await eventRowText('0.5')).toMatch(/(?<![\d.,])0\.50?(?![.,]?\d)/);
    });
});

describe('AssetEventPicker — the delta against the cash takes its currency’s decimals (FMT-1)', () => {
    it.each([
        ['JPY', '1500', '1450', '+50'],
        ['KWD', '12.5', '12', '+0.500'],
        ['EUR', '12.5', '12', '+0.50'],
    ])('in %s, %s against an event of %s reads %s', async (code, cash, event, delta) => {
        const row = await eventRowText(event, code, {code, amount: cash});

        expect(row).toMatch(new RegExp(`Δ${delta.replace(/[+.]/g, '\\$&')}(?![.,]?\\d)`));
    });
});

describe('AssetEventPicker — the chosen event is on the selection tint', () => {
    it('writes its amount and its delta in the secondary text, across currencies too', async () => {
        query.mockResolvedValue({items: [{events: [{id: 501, date: TX_DATE, type: 'DIVIDEND', value: {code: 'USD', amount: '12'}, notes: NOTE}]}]} as never);
        render(AssetEventPicker, {props: {assetId: ASSET_ID, txDate: TX_DATE, value: 501, onChange: vi.fn(), txCash: {code: 'EUR', amount: '15'}}});
        await waitFor(() => expect(query, 'premise: the picker asked for the events').toHaveBeenCalled(), {timeout: 5_000});
        await fireEvent.click(screen.getByTestId('tx-form-event-picker-trigger'));
        const dropdown = await screen.findByTestId('tx-form-event-picker-dropdown');
        const chosen = await waitFor(() => within(dropdown).getByRole('option', {selected: true}), {timeout: 5_000});
        expect(chosen.textContent, 'premise: the delta is shown').toContain('Δ');
        expect(hasTint(chosen), 'premise: the chosen event is tinted').toBe(true);
        expect(mutedOnTint(chosen)).toEqual([]);
    });
});
