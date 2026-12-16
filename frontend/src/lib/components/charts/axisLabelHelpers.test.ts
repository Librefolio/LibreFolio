import {describe, expect, it} from 'vitest';
import {priceAxisLabel} from './axisLabelHelpers';

describe('priceAxisLabel', () => {
    it('falls back to English for a missing key and for an empty translation (FE-B7)', () => {
        expect(priceAxisLabel((key) => key, 'EUR')).toBe('Price axis (EUR)');
        expect(priceAxisLabel(() => '', 'EUR')).toBe('Price axis (EUR)');
        expect(priceAxisLabel((_key, values) => `Asse prezzo (${values?.currency})`, 'EUR')).toBe('Asse prezzo (EUR)');
    });
});
