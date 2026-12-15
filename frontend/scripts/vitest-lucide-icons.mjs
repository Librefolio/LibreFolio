/**
 * Vitest only: load the icons a file names, not the whole `lucide-svelte` package.
 *
 * `import {X} from 'lucide-svelte'` goes through the package's root barrel, and Vitest then compiles every one of its
 * ~1 700 icons for each test file that reaches it: about 8 s, of the 10 s a hook is given. One icon imported from its
 * own path costs a few tens of milliseconds.
 *
 * For a source file that imports from the barrel, this plugin answers with a small virtual module that re-exports just
 * the names that file uses, each from the icon's own path. The name-to-path table is read from the installed package, so
 * the old names it still exports keep working. Sources are not rewritten: coverage and sourcemaps are untouched, and the
 * app build does not use this plugin.
 *
 * A file whose use of the package cannot be read here (`import * as …`, a name the table does not know) gets the real
 * barrel: the same behaviour, only slower.
 *
 * A test cannot mock the barrel: the components no longer import it. Mock the icon's own path instead
 * (`vi.mock('lucide-svelte/icons/briefcase', …)`); the plugin refuses `vi.mock('lucide-svelte')`.
 */
import fs from 'node:fs';
import path from 'node:path';

const PACKAGE = 'lucide-svelte';
const VIRTUAL = '\0lucide-icons:';
const MOCKS_BARREL = /\bvi\.(?:mock|doMock)\(\s*(['"])lucide-svelte\1/;

/** The export tables of the package, relative to its `dist/`. */
const TABLES = ['icons/index.js', 'aliases/aliases.js', 'aliases/prefixed.js', 'aliases/suffixed.js'];

/**
 * Exported icon name → the icon's file name, without extension (`AlertCircle` → `alert-circle`).
 *
 * @param {string} distDir The `dist/` folder of the installed package.
 * @returns {Map<string, string>}
 */
export function iconTable(distDir) {
    const table = new Map();
    for (const relative of TABLES) {
        const code = fs.readFileSync(path.join(distDir, relative), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
        for (const [, clause, from] of code.matchAll(/export\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"]/g)) {
            const file = path.basename(from).replace(/\.(js|svelte)$/, '');
            for (const [, name] of clause.matchAll(/\bdefault\s+as\s+(\w+)/g)) table.set(name, file);
        }
    }
    return table;
}

/**
 * The value names a source file takes from `lucide-svelte`, sorted, or `null` when a use of the package is not one this
 * can read: the file then keeps the real barrel.
 *
 * Read: `import {A, B as C, type D} from`, `export {A} from`, `import type {…} from` (no value) and
 * `const {A, B: C} = await import(…)`.
 *
 * @param {string} code The source of the importing file.
 * @returns {string[] | null}
 */
export function usedIconNames(code) {
    const names = new Set();
    let read = 0;
    const take = (/** @type {string} */ clause, /** @type {RegExp | string} */ alias) => {
        for (const item of clause.split(',')) {
            const name = item.trim();
            if (!name || name.startsWith('type ')) continue;
            names.add(name.split(alias)[0].trim());
        }
        read += 1;
    };
    for (const [, typeOnly, clause] of code.matchAll(/\b(?:import|export)\s+(type\s+)?\{([^{}]*)\}\s*from\s*['"]lucide-svelte['"]/g)) take(typeOnly ? '' : clause, /\s+as\s+/);
    for (const [, clause] of code.matchAll(/\{([^{}]*)\}\s*=\s*await\s+import\(\s*['"]lucide-svelte['"]\s*\)/g)) take(clause, ':');
    const mentioned = code.match(/['"]lucide-svelte['"]/g)?.length ?? 0;
    return read === mentioned ? [...names].sort() : null;
}

/** @param {{root: string}} options `root`: the frontend folder; only files under its `src/` are answered. */
export function lucideIcons({root}) {
    const source = path.join(root, 'src') + path.sep;
    const table = iconTable(path.join(root, 'node_modules', PACKAGE, 'dist'));
    return {
        name: 'lf:lucide-icons',
        enforce: /** @type {const} */ ('pre'),
        /**
         * @param {string} id
         * @param {string} [importer]
         */
        resolveId(id, importer) {
            if (id.startsWith(VIRTUAL)) return id;
            if (id !== PACKAGE || !importer) return null;
            const file = importer.split('?')[0];
            if (!file.startsWith(source) || !fs.existsSync(file)) return null;
            const names = usedIconNames(fs.readFileSync(file, 'utf8'));
            if (!names || !names.every((name) => table.has(name))) return null;
            return VIRTUAL + names.join(',');
        },
        /** @param {string} id */
        load(id) {
            if (!id.startsWith(VIRTUAL)) return null;
            const names = id.slice(VIRTUAL.length).split(',').filter(Boolean);
            return ['export {};', ...names.map((name) => `export {default as ${name}} from '${PACKAGE}/icons/${table.get(name)}';`)].join('\n');
        },
        /**
         * @this {{error: (message: string) => never}}
         * @param {string} code
         * @param {string} id
         */
        transform(code, id) {
            if (id.split('?')[0].endsWith('.test.ts') && MOCKS_BARREL.test(code)) {
                this.error(`vi.mock('${PACKAGE}') would not reach the components under Vitest: mock the icon's own path, '${PACKAGE}/icons/<name>'.`);
            }
            return null;
        },
    };
}
