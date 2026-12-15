/**
 * `sumOf` — the one place a chart adds up its members (K7a L11, D0 duplicates).
 *
 * It lived in `echartsTooltipHelpers.ts` (L4a); the allocation modules kept their own `reduce` sums beside it. It is a list sum with
 * no chart in it, so it lives in `utils/core`, and the four modules that added by hand call it. The sum is the same one: added in the
 * order given, from 0, so a float total is the one a `reduce` makes (the allocation tests pin the numbers).
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';
import {sumOf} from '../sumOf';

describe('sumOf', () => {
    it('adds what valueOf reads, in order, and is 0 for nothing', () => {
        expect(sumOf([{v: 1}, {v: 2}, {v: 3.5}], (item) => item.v)).toBe(6.5);
        expect(sumOf([], () => 1)).toBe(0);
    });

    it('adds in the order it is given, so a float sum is the one a reduce makes', () => {
        const values = [0.1, 0.2, 0.3, 0.7, 1e-9];
        expect(sumOf(values, (value) => value)).toBe(values.reduce((total, value) => total + value, 0));
    });
});

describe('the modules that add up members call sumOf, none a reduce of their own', () => {
    const MODULES = ['../../../components/charts/allocationRings.ts', '../../../components/charts/allocationHierarchy.ts', '../../../features/dashboard/allocationRank.ts', '../../../components/charts/echartsTooltipHelpers.ts', '../../../features/dashboard/allocationHistoryOption.ts'];
    const read = (path: string) =>
        readFileSync(new URL(path, import.meta.url), 'utf8')
            .replace(/\/\*[\s\S]*?\*\//g, '')
            .replace(/\/\/.*$/gm, '');

    it.each(MODULES)('%s', (path) => {
        const code = read(path);
        expect(code, 'a hand-written sum: `.reduce((sum, x) => sum + …, 0)`').not.toMatch(/\.reduce\(\s*\(\s*(?:sum|total|acc)\b[^)]*\)\s*=>\s*(?:sum|total|acc)\s*\+/);
        expect(code).toMatch(/from '\$lib\/utils\/core\/sumOf'|from '\.\/sumOf'/);
    });
});
