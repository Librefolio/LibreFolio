import {describe, expect, it} from 'vitest';
import {createPairSlug, joinPairCodes} from './pairSlug';

describe('createPairSlug', () => {
    it('writes a pair upper case and in alphabetical order, whichever side comes first', () => {
        expect(createPairSlug('USD', 'EUR')).toBe('EUR-USD');
        expect(createPairSlug('eur', 'usd')).toBe('EUR-USD');
        expect(createPairSlug('GBP', 'CHF')).toBe('CHF-GBP');
    });
});

describe('joinPairCodes', () => {
    it('orders the codes and leaves them as written', () => {
        expect(joinPairCodes(['USD', 'EUR'])).toBe('EUR-USD');
        expect(joinPairCodes(['eur', 'USD'])).toBe('USD-eur');
    });
});
