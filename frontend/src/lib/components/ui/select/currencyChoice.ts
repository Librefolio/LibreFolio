/**
 * currencyChoice — tells a schema-driven `select` that is a choice among currencies (87 FIX-1).
 *
 * A plugin declares a currency parameter or setting either as `type: 'currency'` (any currency) or as a `select` whose
 * options are the currencies it supports (CoinGecko's `vs_currency`, 45 of them; justETF's 4). Both are drawn with
 * `CurrencySearchSelect` — searchable, with the flags — the second restricted to its options (`allowedCurrencies`).
 * The forms that draw a plugin's schema (price providers, enrichers, plugin settings) ask this one function.
 */

import {isCurrencyCode} from '$lib/utils/currency/currencyCode';

const SPEAKS_OF_CURRENCY = /currenc/i;

/**
 * The currency codes a `select` offers, when it is a choice among currencies: its key speaks of a currency and every
 * option is a three-letter code. `null` otherwise (a language, a number format, an empty list).
 */
export function currencyChoice(key: string | null | undefined, options: readonly string[] | null | undefined): string[] | null {
    if (!key || !SPEAKS_OF_CURRENCY.test(key) || !options || options.length === 0) return null;
    return options.every((option) => isCurrencyCode(option)) ? [...options] : null;
}
