/**
 * formatTxQuantity — a transaction's quantity as the transactions table and the action modal show it (C-97c-1).
 * Vitest, node.
 *
 * D-C97c-1 (the coordinator, 17/10): a quantity on screen loses no digit the database keeps. `Transaction.quantity`
 * keeps ten decimals; `formatTxQuantity` writes the backend's decimal string at six (`parseFloat`, then
 * `toLocaleString` with `maximumFractionDigits: 6`), so 0.1234567891 reads +0.123457. The contract: up to ten
 * decimals, exact — the decimal string written as it is, never through a float — and everything else as today: a `+`
 * and 📈 above zero, 📉 below, `—` for nothing or zero, the interface language's notation.
 *
 * Reds today: 0.1234567891 cut at the sixth decimal; 123456789.1234567891 too, and it also holds more digits than a
 * float, so a cure through `Number` stays red on it. Guards, green today and after: a negative with one decimal, the
 * `—` of nothing and zero, and the Italian notation of a quantity within six decimals.
 *
 * Locale. The interface language through its store, as LanguageSelector sets it; the browser is pinned to en-US
 * below, so an English UI is written en-US and the English expectations are typed. The Italian one is Intl's output
 * for the decimal string, checked to differ from English.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, in the Vitest list of `front_utility_unit` (action
 * `core-unit`).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

// Node's `navigator.language` follows the host's ICU locale: pinned to en-US before any import, as jsdom's always is.
vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {waitLocale} from 'svelte-i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {formatTxCash, formatTxQuantity, formatTxQuantityHtml} from './txDisplayHelpers';

type UiLanguage = 'en' | 'it';
/** The interface locale of each language on the en-US browser. */
const LOCALE_OF: Readonly<Record<UiLanguage, string>> = {en: 'en-US', it: 'it'};

/** Change the UI language as LanguageSelector does, and check the interface locale it gives. */
async function uiLanguage(lang: UiLanguage): Promise<void> {
    currentLanguage.set(lang);
    await waitLocale(lang);
    expect(uiLocale(), `control: a ${lang} UI on the en-US browser is written ${LOCALE_OF[lang]}`).toBe(LOCALE_OF[lang]);
}

/** What Intl writes for the plain decimal `text` in `locale`, with exactly its own fraction digits: the string, never a double. */
function intlExact(locale: string, text: string): string {
    const fractionDigits = text.split('.')[1]?.length ?? 0;
    return new Intl.NumberFormat(locale, {minimumFractionDigits: fractionDigits, maximumFractionDigits: fractionDigits}).format(text as Intl.StringNumericLiteral);
}

afterEach(async () => {
    // The language is module-level state shared by every test of the file.
    await uiLanguage('en');
});

describe('formatTxQuantity — every decimal the database keeps, up to ten, exact (C-97c-1)', () => {
    it('0.1234567891 reads +0.1234567891 📈 — the ten decimals of the column, not six', async () => {
        await uiLanguage('en');

        expect(formatTxQuantity('0.1234567891')).toBe('+0.1234567891 📈');
    });

    it('123456789.1234567891 reads +123,456,789.1234567891 📈 — the decimal string as it is, never through a float', async () => {
        await uiLanguage('en');
        expect(String(Number('123456789.1234567891')), 'control: a float does not hold every digit').not.toBe('123456789.1234567891');

        expect(formatTxQuantity('123456789.1234567891')).toBe('+123,456,789.1234567891 📈');
    });
});

describe('formatTxQuantity — the sign, the emoji and the notation, as today (guards)', () => {
    it('-2.5 reads -2.5 📉: its own minus, no +', async () => {
        await uiLanguage('en');

        expect(formatTxQuantity('-2.5')).toBe('-2.5 📉');
    });

    it.each([
        {qty: null, label: 'null'},
        {qty: undefined, label: 'undefined'},
        {qty: '', label: "''"},
        {qty: '0', label: "'0'"},
        {qty: '0.0000000000', label: "'0.0000000000'"},
    ])('$label reads — : nothing, or a zero quantity', async ({qty}) => {
        await uiLanguage('en');

        expect(formatTxQuantity(qty)).toBe('—');
    });

    it('Italian UI: -12345.5 in Italian notation, without passing a locale', async () => {
        await uiLanguage('it');
        const italian = intlExact('it', '-12345.5');
        expect(italian, 'control: Italian writes the quantity otherwise than English').not.toBe(intlExact('en-US', '-12345.5'));

        expect(formatTxQuantity('-12345.5')).toBe(`${italian} 📉`);
    });
});

/**
 * DF-8e (Q2, the developer's decision of 15/12/2026): the transactions table shows every number compact — 2 decimals, or
 * the first 2 significant digits of a smaller value, half-up on the text; a quantity is not padded to 2 decimals. «Copy
 * cell» and «Copy row» copy the whole value, carried in `data-copy-text` only when digits were dropped.
 */
describe('formatTxQuantityHtml — compact in the table, whole in the copies (DF-8e)', () => {
    it.each([
        ['0.12345678', '+0.12', '+0.12345678', ' 📈'],
        ['-0.00012345', '-0.00012', '-0.00012345', ' 📉'],
        ['1234.5678', '+1,234.57', '+1,234.5678', ' 📈'],
        ['0.125', '+0.13', '+0.125', ' 📈'],
    ])('%s shows %s and copies %s', async (qty, shown, whole, emoji) => {
        await uiLanguage('en');
        expect(formatTxQuantityHtml(qty)).toBe(`<span class="tx-quantity" data-copy-text="${whole}">${shown}</span>${emoji}`);
    });

    it.each([
        ['10', '+10'],
        ['1.5', '+1.5'],
        ['-2.25', '-2.25'],
    ])('%s shows %s whole: no data-copy-text, no padding to 2 decimals', async (qty, shown) => {
        await uiLanguage('en');
        expect(formatTxQuantityHtml(qty)).toBe(`<span class="tx-quantity">${shown}</span>${qty.startsWith('-') ? ' 📉' : ' 📈'}`);
    });

    it.each([null, undefined, '', '0', '0.000'])('%j reads «—»', (qty) => {
        expect(formatTxQuantityHtml(qty)).toBe('—');
    });

    it('DF-8h-4b: aligned to its column, a quantity of 1 or more pads to the column’s decimals; under 1 keeps its own', async () => {
        await uiLanguage('en');
        const aligned = formatTxQuantityHtml as unknown as (qty: string, opts: {alignTo?: number}) => string;
        expect(aligned('10', {alignTo: 1})).toBe('<span class="tx-quantity">+10.0</span> 📈');
        expect(aligned('-3', {alignTo: 2})).toBe('<span class="tx-quantity">-3.00</span> 📉');
        expect(aligned('0.5', {alignTo: 2})).toBe('<span class="tx-quantity">+0.5</span> 📈');
    });

    it('Italian UI: the compact and the whole value in Italian notation', async () => {
        await uiLanguage('it');
        expect(formatTxQuantityHtml('-12345.678')).toBe(`<span class="tx-quantity" data-copy-text="-${intlExact('it', '12345.678')}">-${intlExact('it', '12345.68')}</span> 📉`);
    });
});

/**
 * DF-8e2 (the developer's decision, 15/12/2026): every number a detail, a form, a modal message, an error or a toast
 * shows is its FULL value — every digit of the stored decimal string (up to 15 significant digits, any number of decimal
 * places), never cut to a fixed count of decimals, never through a float; an amount keeps at least 2 decimals. Only a
 * table is compact (DF-8e, above). `formatTxQuantity` and `formatTxCash` write the action, delete and bulk modals.
 *
 * Reds today: a quantity of 15 decimals cut at 10 (`maxFrac: 10`); a cash amount written through `Number` at 2 decimals.
 * Guards: an amount within 2 decimals reads as today, padded to 2. The currency store is empty in a unit run, so an
 * amount carries its code alone; the expectations are typed, and checked against the exact helper.
 */
describe('formatTxQuantity / formatTxCash — the full value in a modal (DF-8e2)', () => {
    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('0.123456789012345 reads +0.123456789012345 📈 — all 15 decimals, not 10', async () => {
        await uiLanguage('en');
        expect(intlExact('en-US', '0.123456789012345'), 'control: Intl writes the 15 decimals from the string').toBe('0.123456789012345');

        expect(formatTxQuantity('0.123456789012345')).toBe('+0.123456789012345 📈');
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('a cash amount of 0.02600996 EUR reads +0.02600996 EUR — every digit, not +0.03', async () => {
        await uiLanguage('en');
        const whole = formatExactCurrencyAmountPlain('0.02600996', 'EUR', {showSign: true});
        expect(whole, 'control: the exact helper writes every digit, signed').toBe('+0.02600996 EUR');

        expect(formatTxCash({code: 'EUR', amount: '0.02600996'})).toBe(whole);
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('a cash amount of -1234.123456789 EUR reads -1,234.123456789 EUR — every digit, its own minus', async () => {
        await uiLanguage('en');
        const whole = formatExactCurrencyAmountPlain('-1234.123456789', 'EUR', {showSign: true});
        expect(whole, 'control: the exact helper writes every digit').toBe('-1,234.123456789 EUR');

        expect(formatTxCash({code: 'EUR', amount: '-1234.123456789'})).toBe(whole);
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    // Never through a float: this value holds more digits than a double, as the C-97c-1 quantity case above.
    it('a cash amount of 123456789.1234567891 EUR reads +123,456,789.1234567891 EUR — the string, never a float', async () => {
        await uiLanguage('en');
        expect(String(Number('123456789.1234567891')), 'control: a float does not hold every digit').not.toBe('123456789.1234567891');
        const whole = formatExactCurrencyAmountPlain('123456789.1234567891', 'EUR', {showSign: true});
        expect(whole, 'control: the exact helper writes every digit').toBe('+123,456,789.1234567891 EUR');

        expect(formatTxCash({code: 'EUR', amount: '123456789.1234567891'})).toBe(whole);
    });

    // DF-8e2: the detail shows the full value (the developer, 15/12/2026)
    it('guard: a cash amount of 5 reads +5.00 EUR — at least 2 decimals, as today', async () => {
        await uiLanguage('en');

        expect(formatTxCash({code: 'EUR', amount: '5'})).toBe('+5.00 EUR');
    });
});
