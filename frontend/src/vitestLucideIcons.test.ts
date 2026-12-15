/**
 * Vitest loads the icons a file names, not the whole `lucide-svelte` package (`scripts/vitest-lucide-icons.mjs`):
 * through the package's root barrel every test file that reaches an icon compiles all of them, about 8 s.
 *
 * The last block is a gate: a source file that uses the package in a way the plugin cannot read is served the whole
 * barrel again. Nothing breaks, so only a test notices.
 */
import {readdirSync, readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

import {AlertCircle, Pencil} from 'lucide-svelte';
import AlertCircleByPath from 'lucide-svelte/icons/alert-circle';
import PencilByPath from 'lucide-svelte/icons/pencil';
import {describe, expect, it} from 'vitest';

import config from '../vitest.config';
import {iconTable, lucideIcons, usedIconNames} from '../scripts/vitest-lucide-icons.mjs';

const SRC = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(SRC);
const TABLE = iconTable(path.join(ROOT, 'node_modules/lucide-svelte/dist'));
/** This file: a real importer under `src/`, so the plugin answers for it. */
const HERE = fileURLToPath(import.meta.url);
// The package name is assembled, and the sources written here as text use a placeholder: a quoted name in this file
// that is not an import would leave it unreadable to the plugin it tests.
const PACKAGE = ['lucide', 'svelte'].join('-');
const src = (code: string) => code.replaceAll('LUCIDE', PACKAGE);

describe('vitest lucide icons — the plugin', () => {
    it('is part of the Vitest configuration', () => {
        const plugins = (config.plugins ?? []).flat() as Array<{name?: string}>;
        expect(plugins.map((plugin) => plugin.name)).toContain('lf:lucide-icons');
    });

    it('answers a barrel import with the icons the file names, each from its own path', () => {
        const plugin = lucideIcons({root: ROOT});
        const id = plugin.resolveId(PACKAGE, HERE);
        expect(id).not.toBeNull();
        const module = plugin.load(id as string) as string;
        expect(module).toContain(src("export {default as Pencil} from 'LUCIDE/icons/pencil';"));
        expect(module.split('\n').filter((line) => line.startsWith('export {default'))).toHaveLength(2);
    });

    it('leaves the real barrel to a file outside src/', () => {
        expect(lucideIcons({root: ROOT}).resolveId(PACKAGE, path.join(ROOT, 'scripts/x.ts'))).toBeNull();
    });

    it('refuses a mock of the whole package, which would not reach the components', () => {
        const refuse = (code: string) => {
            const errors: string[] = [];
            const context = {error: (message: string) => errors.push(message) as never};
            lucideIcons({root: ROOT}).transform.call(context, src(code), path.join(SRC, 'x.test.ts'));
            return errors;
        };
        expect(refuse("vi.mock('LUCIDE', () => ({}));")).toEqual([expect.stringContaining('icons/<name>')]);
        expect(refuse("vi.mock('LUCIDE/icons/briefcase', () => ({}));")).toEqual([]);
    });

    it('gives the same component by name, by old name and by path', () => {
        expect(Pencil).toBe(PencilByPath);
        expect(AlertCircle).toBe(AlertCircleByPath);
    });
});

describe('vitest lucide icons — reading a source file', () => {
    it.each([
        ['a static import with an alias', "import {Pencil, Trash2 as Bin} from 'LUCIDE';", ['Pencil', 'Trash2']],
        ['several lines and several statements', "import {\n    Pencil,\n    Lock,\n} from 'LUCIDE';\nexport {Pencil as Edit} from 'LUCIDE';", ['Lock', 'Pencil']],
        ['types only', "import type {Icon} from 'LUCIDE';\nimport {type IconProps, Lock} from 'LUCIDE';", ['Lock']],
        ['a destructured dynamic import', "const {Trash2: Bin, Globe} = await import('LUCIDE');", ['Globe', 'Trash2']],
    ])('reads %s', (_case, code, names) => {
        expect(usedIconNames(src(code))).toEqual(names);
    });

    it.each([
        ['a namespace import', "import * as icons from 'LUCIDE';"],
        ['a whole dynamic import', "const icons = await import('LUCIDE');"],
        ['a default beside names', "import all, {Pencil} from 'LUCIDE';"],
    ])('gives up on %s', (_case, code) => {
        expect(usedIconNames(src(code))).toBeNull();
    });
});

describe('vitest lucide icons — every source file is read', () => {
    const importers = (readdirSync(SRC, {recursive: true}) as string[])
        .filter((file) => /\.(svelte|ts|js)$/.test(file))
        .map((file) => ({file, code: readFileSync(path.join(SRC, file), 'utf8')}))
        .filter(({code}) => /['"]lucide-svelte['"]/.test(code));

    it('finds the files that import icons', () => {
        expect(importers.length).toBeGreaterThan(100);
    });

    it('can read each of them, and knows every icon it names', () => {
        const slow = importers.flatMap(({file, code}) => {
            const names = usedIconNames(code);
            if (names === null) return [`${file}: a use of the package that cannot be read`];
            return names.filter((name) => !TABLE.has(name)).map((name) => `${file}: unknown icon ${name}`);
        });
        expect(slow).toEqual([]);
    });
});
