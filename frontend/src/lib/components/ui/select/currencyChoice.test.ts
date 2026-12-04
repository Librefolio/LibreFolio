/**
 * currencyChoice — a plugin's `select` is a choice among currencies when its key speaks of a currency and every option
 * is a three-letter code; the forms then draw `CurrencySearchSelect` restricted to those codes (87 FIX-1).
 */
import {describe, expect, it} from 'vitest';
import {currencyChoice} from './currencyChoice';

describe('currencyChoice', () => {
    it('returns the codes of a select of currencies', () => {
        expect(currencyChoice('vs_currency', ['EUR', 'USD', 'JPY'])).toEqual(['EUR', 'USD', 'JPY']);
        expect(currencyChoice('preferredCurrency', ['CHF'])).toEqual(['CHF']);
    });

    it('is null for any other select', () => {
        expect(currencyChoice('preferred_currency', ['all', 'EUR', 'USD']), 'an option that is not a currency (justETF «all»)').toBeNull();
        expect(currencyChoice('preferred_language', ['ITA', 'ENG']), 'three letters, but not a currency key').toBeNull();
        expect(currencyChoice('decimal_format', ['us', 'eu'])).toBeNull();
        expect(currencyChoice('currency', []), 'an empty list').toBeNull();
        expect(currencyChoice('currency', undefined)).toBeNull();
        expect(currencyChoice(undefined, ['EUR'])).toBeNull();
    });
});
