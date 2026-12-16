import {describe, expect, it} from 'vitest';
import {cldrCurrencyDigits} from './currencyDigits';

describe('cldrCurrencyDigits', () => {
    it('gives the CLDR fraction digits, two for a code Intl does not take', () => {
        expect(cldrCurrencyDigits('EUR')).toBe(2);
        expect(cldrCurrencyDigits('JPY')).toBe(0);
        expect(cldrCurrencyDigits('KWD')).toBe(3);
        expect(cldrCurrencyDigits('not a code')).toBe(2);
    });
});
