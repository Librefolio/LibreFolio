/**
 * The shape of a currency code (DF-8h-5b): three capital letters, the contract's shape (the backend takes any 3-letter
 * code, `schemas/fx.py`). It answers «has a currency been chosen?», not «is it ISO?»: BTC is one. Every form, step and
 * reader that checks a code's shape asks it here.
 *
 * @module utils/currency/currencyCode
 */

const CURRENCY_CODE = /^[A-Z]{3}$/;

/** Whether `code` has the shape of a currency code: three capital letters. */
export function isCurrencyCode(code: unknown): code is string {
    return typeof code === 'string' && CURRENCY_CODE.test(code);
}
