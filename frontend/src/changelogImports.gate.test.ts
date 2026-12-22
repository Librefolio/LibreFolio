/**
 * The changelog stays out of the first load (FS-A3).
 *
 * `changelog.ts` inlines the repository CHANGELOG.md into its chunk, so one static import from a file the app loads at
 * start would put the whole text in the first load. This gate reads the sources under `src/` (tests excluded) and
 * allows the static import only from the two windows that show it, which are themselves imported on demand.
 */
import {readdirSync, readFileSync} from 'node:fs';
import {posix} from 'node:path';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';

describe('the changelog stays out of the first load (FS-A3)', () => {
    const SRC = fileURLToPath(new URL('./', import.meta.url));
    const sources = readdirSync(SRC, {recursive: true, encoding: 'utf8'})
        .filter((name) => /\.(ts|svelte)$/.test(name) && !/\.test\.ts$|__tests__/.test(name))
        .map((name) => ({name: name.replaceAll('\\', '/'), text: readFileSync(SRC + name, 'utf8')}));
    /** What a file loads with itself: `import … from`, `export … from` and `import '…'`; never `import type` / `export type`, nor `import()`. */
    const staticImports = (text: string): string[] => [...text.matchAll(/^[ \t]*(?:import|export)\s+(?!type\s)(?:[^;'"]*?\sfrom\s+|(?=['"]))['"]([^'"]+)['"]/gm)].map((match) => match[1]);
    /** A specifier as the file it names, relative to `src/`, without `.ts`. */
    const target = (specifier: string, file: string): string => {
        const path = specifier.startsWith('$lib/') ? `lib/${specifier.slice('$lib/'.length)}` : specifier.startsWith('.') ? posix.join(posix.dirname(file), specifier) : specifier;
        return path.replace(/\.ts$/, '');
    };
    const importersOf = (path: string): string[] =>
        sources
            .filter((file) => staticImports(file.text).some((specifier) => target(specifier.replace(/\?.*$/, ''), file.name) === path))
            .map((file) => file.name)
            .sort();

    it('reads the sources it judges', () => {
        expect(sources.length).toBeGreaterThan(100);
        expect(importersOf('lib/features/changelog/changelog')).not.toEqual([]);
    });

    it('imports changelog.ts statically only from the two modals, and its sources only from changelog.ts', () => {
        expect(importersOf('lib/features/changelog/changelog')).toEqual(['lib/components/layout/ChangelogModal.svelte', 'lib/features/changelog/WhatsNewModal.svelte']);
        expect(importersOf('lib/features/changelog/changelogSources')).toEqual(['lib/features/changelog/changelog.ts']);
    });

    it('imports the two modals only on demand', () => {
        expect(importersOf('lib/components/layout/ChangelogModal.svelte')).toEqual([]);
        expect(importersOf('lib/features/changelog/WhatsNewModal.svelte')).toEqual([]);
    });
});
