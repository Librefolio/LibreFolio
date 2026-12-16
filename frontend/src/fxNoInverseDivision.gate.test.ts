/**
 * Gate: an FX rate read the other way is never divided in the frontend (DF-8h-7).
 *
 * ## What this protects
 *
 * The backend gives both directions of a pair: `rate`, and `inverse_rate`, one over it at 15 significant digits
 * half-even (`inverse_rate()` in `backend/app/services/financial_math/fx_rates.py`). A frontend `1 / rate` on a float
 * drew 17 digits where the backend keeps 15 (1 / 0.3 → 3.3333333333333335), and was a second home of the same
 * calculation. So the modules that show, cache, chart or edit an FX rate read `inverseRate` (`displayFxRate`), and a
 * CSV row written the other way keeps the file's direction until the backend orients it on save.
 *
 * ## The contract
 *
 * In `FILES`, with comments stripped: no `1 /` (or `1/`) before a name, a bracket or a number, no `** -1`, no
 * `Math.pow(…, -1)`. A new module that shows FX rates joins `FILES`.
 */
import {describe, expect, it} from 'vitest';
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const SRC = dirname(fileURLToPath(import.meta.url));

/** The modules that read an FX rate in either direction. */
const FILES = [
    'lib/features/fx/fxStoreRegistry.ts',
    'lib/features/fx/FxCard.svelte',
    'lib/features/fx/FxTable.svelte',
    'lib/features/fx/FxDataEditorSection.svelte',
    'lib/features/fx/fxEditorRows.ts',
    'lib/features/fx/list/fxListSignals.svelte.ts',
    'lib/features/fx/detail/fxDetailChartLoad.svelte.ts',
    'lib/features/signals/FxPairSignal.ts',
    'lib/features/signals/chartSignalRendering.ts',
    'lib/features/signals/chartPageSignals.ts',
    'lib/features/assets/list/assetListSignals.ts',
    'routes/(app)/fx/[pair]/+page.svelte',
];

/** The forms of «one over x». */
const INVERSE_FORMS: ReadonlyArray<[string, RegExp]> = [
    ['1 / x', /(?<![\w./])1(?:\.0*)?\s*\/\s*[\w($]/],
    ['x ** -1', /\*\*\s*\(?\s*-\s*1\b/],
    ['Math.pow(x, -1)', /Math\.pow\([^)]*,\s*-\s*1\s*\)/],
];

/** The source without its comments: `/* … *\/`, `<!-- … -->` and `//` to the end of the line (not `://`). */
function withoutComments(source: string): string {
    return source
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/<!--[\s\S]*?-->/g, '')
        .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

/** Every line of `file` holding one of the forms, as `line: form`. */
function inverseLines(file: string): string[] {
    const lines = withoutComments(readFileSync(resolve(SRC, file), 'utf-8')).split('\n');
    return lines.flatMap((line) => INVERSE_FORMS.filter(([, form]) => form.test(line)).map(([name]) => `${name}: ${line.trim()}`));
}

describe('an FX rate read the other way is the backend’s inverse, never divided here (DF-8h-7)', () => {
    it.each(FILES)('%s divides no rate', (file) => {
        expect(inverseLines(file)).toEqual([]);
    });

    it('sees each form it refuses, and leaves a comment and a URL alone', () => {
        const probe = (text: string) =>
            INVERSE_FORMS.some(([, form]) =>
                withoutComments(text)
                    .split('\n')
                    .some((line) => form.test(line)),
            );

        expect(['const v = 1 / rate;', 'x = 1/point.rate', 'y = 1.0 / (a)', 'z = rate ** -1', 'Math.pow(rate, -1)'].map(probe)).toEqual([true, true, true, true, true]);
        expect(['// 1 / rate was here', '/* 1 / rate */', 'const url = "https://x/1/y";', 'const half = 21 / 2;', 'const p = a / b;'].map(probe)).toEqual([false, false, false, false, false]);
    });
});
