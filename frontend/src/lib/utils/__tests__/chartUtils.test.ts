/**
 * chartUtils.ts — `normalizeToPercentage` and the base a sampled series is measured from (Z-29b, MF n3).
 */
import {readdirSync, readFileSync, statSync} from 'node:fs';
import {join} from 'node:path';
import {describe, expect, it} from 'vitest';

import {normalizeToPercentage} from '../chartUtils';

const series = [
    {date: '2026-01-11', value: 104},
    {date: '2026-01-18', value: 110},
    {date: '2026-01-25', value: 95},
];

describe('normalizeToPercentage', () => {
    it('measures from the first present non-zero value, as ever', () => {
        expect(normalizeToPercentage(series).map((point) => Math.round(point.value * 100) / 100)).toEqual([0, 5.77, -8.65]);
    });

    it('measures from the base it is given when the series hides the day it starts on: a sampled series opens on its first bucket’s end', () => {
        // The fill's first day F was worth 100; the first bucket ends on 104.
        expect(normalizeToPercentage(series, 100).map((point) => Math.round(point.value * 100) / 100)).toEqual([4, 10, -5]);
    });

    it('falls back to the first present value on an unusable base: absent, null, NaN, infinite or zero', () => {
        const own = normalizeToPercentage(series);
        for (const base of [undefined, null, Number.NaN, Number.POSITIVE_INFINITY, 0]) {
            expect(normalizeToPercentage(series, base), String(base)).toEqual(own);
        }
    });

    it('keeps missing points as gaps and leaves an empty series alone', () => {
        const withGap = [{date: '2026-01-11', value: 0, missing: true}, ...series];

        expect(normalizeToPercentage(withGap, 100)[0]).toEqual(withGap[0]);
        expect(normalizeToPercentage([], 100)).toEqual([]);
    });
});

/**
 * One rule for the change from a base (K7a L11, D0 duplicates): `changePct` (`utils/core/changePct.ts`) is the only place that writes
 * `((end - start) / start) * 100`. `normalizeToPercentage` kept a copy; it reads the rule through `rebasePoint` now.
 */
describe('the change from a base has one home', () => {
    const LIB = new URL('../../', import.meta.url).pathname;
    const sourceFiles = (dir: string): string[] =>
        readdirSync(dir).flatMap((name) => {
            const path = join(dir, name);
            if (statSync(path).isDirectory()) return name === 'api' || name === '__tests__' ? [] : sourceFiles(path);
            return /\.(ts|svelte)$/.test(name) && !/\.test\.ts$/.test(name) ? [path] : [];
        });
    /** `((a - b) / c) * 100`: the shape of a change from a base. */
    const CHANGE_FROM_BASE = /\(\([\w.[\]]+ *- *[\w.[\]]+\) *\/ *[\w.[\]]+\) *\* *100/;
    /** Not a change from a base: where a point sits in a span, in percent of its width. */
    const NOT_A_CHANGE = ['features/transactions/import/importReportSets.ts'];

    it('normalizeToPercentage reads it through rebasePoint', () => {
        const code = readFileSync(join(LIB, 'utils/chartUtils.ts'), 'utf8');
        expect(code).toMatch(/from '\$lib\/utils\/core\/changePct'/);
        expect(code.replace(/\/\*[\s\S]*?\*\//g, '')).not.toMatch(CHANGE_FROM_BASE);
    });

    it('no other module writes the formula', () => {
        const offenders = sourceFiles(LIB)
            .map((path) => path.slice(LIB.length))
            .filter((path) => path !== 'utils/core/changePct.ts' && !NOT_A_CHANGE.includes(path))
            .filter((path) =>
                CHANGE_FROM_BASE.test(
                    readFileSync(join(LIB, path), 'utf8')
                        .replace(/\/\*[\s\S]*?\*\//g, '')
                        .replace(/\/\/.*$/gm, ''),
                ),
            );
        expect(offenders, 'a second copy of the change-from-a-base rule: use changePct / rebasePoint').toEqual([]);
    });
});
