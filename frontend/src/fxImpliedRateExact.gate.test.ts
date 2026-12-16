/**
 * Gate: the implied rate of an FX conversion and its spread are exact decimal text, never a float (DF-8h-8, H2-4).
 *
 * ## What this protects
 *
 * The rate a conversion's two amounts imply, `|to| / |from|`, and its spread from the market rate are computed in one
 * place each. The transaction form and the bulk editor compute them in the browser while the user types
 * (`fxConversionHelper.ts`, on the amounts' decimal text, 15 significant digits half-even through `BigInt`); the import's
 * preview reads the rate the backend's parse computed (`pair_rates`, `fx_rates.implied_rate`). Before DF-8h-8 the
 * helper took `Number`s and divided floats, and the chip (`FxImpliedRateBadge`) cut the result to four decimals: a rate of 0.0000412 read
 * 0.0000, and the import divided again a rate the backend could give.
 *
 * ## The contract
 *
 * In `FILES`, with comments stripped: no `Number(`, `parseFloat(`, `Math.abs(` or `.toFixed(`, and no `formatFixed(`:
 * the rate travels as text and is drawn by the exact formatters. A module that computes, carries or draws the implied
 * rate joins `FILES`.
 */
import {describe, expect, it} from 'vitest';
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const SRC = dirname(fileURLToPath(import.meta.url));

/** The modules that compute, carry or draw the implied rate of an FX conversion. */
const FILES = ['lib/features/fx/fxConversionHelper.ts', 'lib/features/fx/FxImpliedRateBadge.svelte', 'lib/features/transactions/import/ImportPairCashCell.svelte', 'lib/features/transactions/import/pairCellHtml.ts'];

/** The float forms refused. */
const FLOAT_FORMS: ReadonlyArray<[string, RegExp]> = [
    ['Number(…)', /(?<![\w.])Number\(/],
    ['parseFloat(…)', /(?<![\w.])parseFloat\(/],
    ['Math.abs(…)', /Math\.abs\(/],
    ['.toFixed(…)', /\.toFixed\(/],
    ['formatFixed(…)', /(?<![\w.])formatFixed\(/],
];

/** The source without its comments: `/* … *\/`, `<!-- … -->` and `//` to the end of the line (not `://`). */
function withoutComments(source: string): string {
    return source
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/<!--[\s\S]*?-->/g, '')
        .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

/** Every line of `text` holding one of the forms, as `form: line`. */
function floatLines(text: string): string[] {
    return withoutComments(text)
        .split('\n')
        .flatMap((line) => FLOAT_FORMS.filter(([, form]) => form.test(line)).map(([name]) => `${name}: ${line.trim()}`));
}

describe('the implied FX rate and its spread are decimal text, never a float (DF-8h-8)', () => {
    it.each(FILES)('%s computes and draws the rate without a float', (file) => {
        expect(floatLines(readFileSync(resolve(SRC, file), 'utf-8'))).toEqual([]);
    });

    it('sees each form it refuses, and leaves a comment and a look-alike name alone', () => {
        const probe = (text: string) => floatLines(text).length > 0;

        expect(['const a = Number(x);', 'parseFloat(t)', 'Math.abs(a)', 'rate.toFixed(4)', 'formatFixed(rate, 4)'].map(probe)).toEqual([true, true, true, true, true]);
        expect(['// Number(x) was here', '/* rate.toFixed(4) */', 'Number.isFinite(rate)', 'myNumber(x)', 'floatDecimalText(rate)'].map(probe)).toEqual([false, false, false, false, false]);
    });
});
