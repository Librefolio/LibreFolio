import {describe, expect, it} from 'vitest';
import {transactionTypeName} from './transactionTypeName';

/** A translator like svelte-i18n's: a missing key comes back as the key itself. */
const translate = (key: string): string => ({'transactions.types.BUY': 'Acquisto'})[key] ?? key;

describe('transactionTypeName', () => {
    it('gives the translated name of a type', () => {
        expect(transactionTypeName(translate, 'BUY')).toBe('Acquisto');
    });

    it('gives the type code, never the raw key, when the type has no name', () => {
        expect(transactionTypeName(translate, 'UNKNOWN_TYPE')).toBe('UNKNOWN_TYPE');
    });

    it('gives nothing for a type not known yet', () => {
        expect(transactionTypeName(translate, '')).toBe('');
    });
});
