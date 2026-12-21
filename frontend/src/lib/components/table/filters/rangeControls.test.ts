/**
 * rangeControls — the labels under the slider of a range filter (FS-B9).
 *
 *     formatSliderNumber(v)
 *
 *   - from a thousand on, the compact form of the interface language (`formatCompactNumber`) of the whole value with
 *     every digit: «12.345K» in English, the language's own suffix elsewhere; five labels of a narrow range all differ;
 *   - from one to a thousand, up to two decimals; under one, three significant digits.
 * The localized expectation is Intl's own compact output in this runtime (the suffixes are ICU data), checked to differ
 * from English. Node's default locale follows the host, so the interface locale is pinned to en-US before any import.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {waitLocale} from 'svelte-i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {formatSliderNumber, linearSliderValue} from './rangeControls';

describe('formatSliderNumber', () => {
    afterEach(async () => {
        currentLanguage.set('en');
        await waitLocale('en');
    });

    it.each([
        [12345, '12.345K'],
        [1000, '1K'],
        [1010.4, '1.01K'],
        [-2_500_000, '-2.5M'],
        [999.456, '999.46'],
        [1.5, '1.5'],
        [0.012345, '0.0123'],
    ])('writes %s as %s', async (value, text) => {
        currentLanguage.set('en');
        await waitLocale('en');
        expect(formatSliderNumber(value)).toBe(text);
    });

    it('gives the five labels of a narrow range five different texts', async () => {
        currentLanguage.set('en');
        await waitLocale('en');
        for (const [min, max] of [
            [1000, 1040],
            [1_200_000, 1_260_000],
        ]) {
            const labels = [0, 25, 50, 75, 100].map((pos) => formatSliderNumber(linearSliderValue(pos, min, max)));
            expect(new Set(labels).size, labels.join(' ')).toBe(5);
        }
    });

    it('writes the compact form of the interface language', async () => {
        currentLanguage.set('fr');
        await waitLocale('fr');
        const french = formatSliderNumber(2_500_000);
        expect(french).toBe(new Intl.NumberFormat('fr-FR', {notation: 'compact', maximumSignificantDigits: 15}).format(2_500_000));
        expect(french).not.toBe('2.5M');
    });
});
