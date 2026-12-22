// @vitest-environment jsdom
/**
 * TxCashDerived — component test (Vitest + jsdom). DF-8e2.
 *
 * The other value of a trade, under the amount field of the transaction form: «= <total> in total» or «= <unit price>
 * per unit». The developer's decision of 15/12/2026: every number a form or a detail shows is its FULL value — every
 * digit of the decimal string the form calculated (`data-value`), never cut to a fixed count of decimals, never through
 * a float; an amount keeps at least 2 decimals. Today the total is cut at 6 decimals and the unit price at 12.
 *
 * Reds today: a total of 1234.123456789 (9 decimals) and a unit price of 0.0000001234567891 (16 decimals, 10
 * significant). Guards, green today and after: a total within 2 decimals, padded to 2.
 *
 * Only the number is asserted, as a whole token of the text — no digit, decimal mark or separator glued to either side
 * — never the translated words around it. `base` is 1 so the sentence names no other number. The language store is
 * `writable('en')`, so on jsdom's en-US browser the number is written en-US; the expected text is Intl's from the
 * decimal STRING, never from a float.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {writable} from 'svelte/store';
import {cleanup, render, screen, setupI18n} from '$test/component';

vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));

import TxCashDerived from './TxCashDerived.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';

/** `text` written in en-US with exactly `fraction` decimals, by Intl from the string. */
function intlExact(text: string, fraction: number): string {
    return new Intl.NumberFormat('en-US', {minimumFractionDigits: fraction, maximumFractionDigits: fraction}).format(text as Intl.StringNumericLiteral);
}

/** `digits` as a whole number in a text: no digit, decimal mark or group separator glued to either side. */
function numberToken(digits: string): RegExp {
    return new RegExp(`(?<![\\d.,])${digits.replace(/\./g, '\\.')}(?![.,]?\\d)`);
}

function derivedText(mode: 'total' | 'unit_price', value: string, currency?: string): string {
    render(TxCashDerived, {props: {mode, value, base: 1, currency}});
    const element = screen.getByTestId('tx-form-cash-derived');
    expect(element.getAttribute('data-value'), 'control: the calculated value rides whole in data-value').toBe(value);
    return element.textContent ?? '';
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('TxCashDerived — the derived value shows every digit (DF-8e2)', () => {
    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('a total of 1234.123456789 reads 1,234.123456789 — all 9 decimals, not 6', () => {
        expect(uiLocale(), 'control: the English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
        const whole = intlExact('1234.123456789', 9);
        expect(whole, 'control: Intl writes every digit from the string').toBe('1,234.123456789');

        expect(derivedText('total', '1234.123456789')).toMatch(numberToken(whole));
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('a unit price of 0.0000001234567891 reads 0.0000001234567891 — all 16 decimals, not 12', () => {
        expect(uiLocale(), 'control: the English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
        const whole = intlExact('0.0000001234567891', 16);
        expect(whole, 'control: Intl writes every digit from the string').toBe('0.0000001234567891');

        expect(derivedText('unit_price', '0.0000001234567891')).toMatch(numberToken(whole));
    });

    it('at least the currency’s decimals: none for JPY, three for KWD (FMT-1)', () => {
        expect(derivedText('total', '1234', 'JPY')).toMatch(numberToken('1,234'));
        cleanup();
        expect(derivedText('total', '12.5', 'KWD')).toMatch(numberToken('12.500'));
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('guard: a total of 1234.5 reads 1,234.50 — at least 2 decimals, as today', () => {
        expect(uiLocale(), 'control: the English UI on jsdom’s en-US browser is written en-US').toBe('en-US');

        expect(derivedText('total', '1234.5')).toMatch(numberToken('1,234.50'));
    });
});
