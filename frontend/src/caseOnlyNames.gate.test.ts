/**
 * No two paths under `src/` or `e2e/` differ only in letter case, folders included.
 *
 * macOS and Windows ignore case in file names by default: of `Foo.test.ts` and `foo.test.ts` a clone there keeps only
 * one, and an import resolves to whichever it kept. Linux keeps both, so nothing else turns red here.
 */
import {readdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';

/** The groups of paths that become one when case is ignored: every path given, and every folder above it. */
function caseTwins(paths: readonly string[]): string[][] {
    const spellings = new Map<string, Set<string>>();
    for (const path of paths) {
        const parts = path.split('/');
        for (let length = 1; length <= parts.length; length++) {
            const prefix = parts.slice(0, length).join('/');
            const key = prefix.toLowerCase();
            spellings.set(key, (spellings.get(key) ?? new Set<string>()).add(prefix));
        }
    }
    return [...spellings.values()].filter((group) => group.size > 1).map((group) => [...group].sort());
}

describe('names that differ only in letter case', () => {
    const FRONTEND = fileURLToPath(new URL('../', import.meta.url));
    const paths = ['src', 'e2e'].flatMap((tree) => readdirSync(FRONTEND + tree, {recursive: true, encoding: 'utf8'}).map((name) => `${tree}/${name.replaceAll('\\', '/')}`));

    it('reads the trees it judges', () => {
        expect(paths.length).toBeGreaterThan(500);
        expect(paths).toContain('src/caseOnlyNames.gate.test.ts');
        expect(paths.some((path) => path.startsWith('e2e/') && path.endsWith('.spec.ts'))).toBe(true);
    });

    it('sees a file twin and a folder twin in an invented list', () => {
        expect(caseTwins(['src/a/Card.test.ts', 'src/a/card.test.ts', 'src/a/card.ts'])).toEqual([['src/a/Card.test.ts', 'src/a/card.test.ts']]);
        // Two folders spelt apart, holding files with different names: only the folders collide.
        expect(caseTwins(['e2e/Fx/list.spec.ts', 'e2e/fx/detail.spec.ts'])).toEqual([['e2e/Fx', 'e2e/fx']]);
        expect(caseTwins(['src/a/card.ts', 'src/b/card.ts'])).toEqual([]);
    });

    it('finds none in src/ and e2e/', () => {
        const twins = caseTwins(paths).map((group) => group.join(' <-> '));
        expect(twins, 'these paths differ only in letter case, so macOS and Windows keep only one of them: rename one').toEqual([]);
    });
});
