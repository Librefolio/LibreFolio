/**
 * formatCount.test.ts — whole numbers and milliseconds in the interface locale.
 *
 * The expected texts are written out, with the separators each language uses: French groups with a
 * narrow no-break space (U+202F), Spanish does not group a number of four digits.
 */
import {describe, expect, it, vi} from 'vitest';
import {formatInteger, formatMs} from '../formatCount';

describe('formatInteger', () => {
    it.each([
        ['en-GB', '1,234', '1,234,567'],
        ['it', '1234', '1.234.567'],
        ['fr', '1\u202f234', '1\u202f234\u202f567'],
        ['es', '1234', '1.234.567'],
    ])('groups as %s does', (locale, thousands, millions) => {
        expect(formatInteger(1234, locale)).toBe(thousands);
        expect(formatInteger(1234567, locale)).toBe(millions);
        expect(formatInteger(0, locale)).toBe('0');
    });

    it('writes no decimals', () => {
        expect(formatInteger(12.6, 'en-GB')).toBe('13');
    });
});

describe('formatMs', () => {
    it.each([
        ['en-GB', '12,345'],
        ['it', '12.345'],
        ['fr', '12\u202f345'],
        ['es', '12.345'],
    ])('puts the figure, written as %s does, in the sentence of the catalogue', (locale, figure) => {
        const translate = vi.fn((_key: string, options: {values: {value: string}}) => `[${options.values.value}]`);

        expect(formatMs(translate, 12345, locale)).toBe(`[${figure}]`);
        expect(translate).toHaveBeenCalledWith('tools.metrics.milliseconds', {default: '{value} ms', values: {value: figure}});
    });
});
