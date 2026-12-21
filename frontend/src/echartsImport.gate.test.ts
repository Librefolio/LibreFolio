/**
 * Gate: ECharts is imported, as a value, in one place — `src/lib/components/charts/echarts.ts` — and that place loads
 * only the parts the charts use (frontend simplification, lot FS-A5).
 *
 * ## What this protects
 *
 * `echarts.ts` imports `echarts/core` and registers the series, the components, the feature and the renderer the
 * charts draw with; the build then carries only those (about 30 % less ECharts than the whole library). The saving
 * is undone, silently, by a single value import of `'echarts'` anywhere in the app: the bundler then takes the whole
 * library again, every chart keeps working, and nothing but the size of the build says so. An import of
 * `echarts/charts`, `echarts/components`… elsewhere is the same mistake in small: a second place that registers, which
 * nobody looks at when the list in `echarts.ts` is read.
 *
 * ## The rule, as this file checks it
 *
 *   (a) Outside `echarts.ts`, no production file (`src/**` `.ts` `.svelte` `.js`, minus `*.test.ts`, `__tests__` and
 *       `__mocks__`) imports a value from `'echarts'` or from `'echarts/<anything>'`: no default, namespace or named
 *       import, no bare `import 'echarts'`, no `export … from`, no dynamic `import('echarts')`. A chart takes `echarts`
 *       from `$lib/components/charts/echarts`.
 *   (b) Types stay legal, but only in the statement form: `import type …` and `export type … from`, and
 *       `typeof import('echarts')`. A named import whose names are all marked `type` (`import {type ECharts} from
 *       'echarts'`) is refused: under `verbatimModuleSyntax` (the SvelteKit tsconfig) it is emitted as
 *       `import {} from 'echarts'`, which loads the whole library for its side effects.
 *   (c) `echarts.ts` itself imports no value from the bare `'echarts'` — the whole library — and does import
 *       `echarts/core`.
 *   (d) The scan reads something: the walk reaches more than 100 files, `echarts.ts` among them, and more than five
 *       production files take `echarts` from the app's module. A scanner that reads the wrong directory, or whose
 *       patterns match nothing, fails here.
 *
 * Every check is a pure function of a text: it is first run on synthetic sources that break each rule once — the proof
 * that each check can fail — and then on the files of `src`. Comments are blanked before anything is matched, so a
 * comment that quotes an import reads nothing.
 *
 * ## What it cannot see
 *
 * It reads source text, not the bundle. A library that re-exports ECharts, a `require('echarts')`, an import whose
 * module name is not a literal, or a default import named `type` (`import type from 'echarts'`, read as a type-only
 * import) pass. The tests are outside the scan: they may import or mock `'echarts'` as they like (in Vitest
 * `echarts/core` is the whole library, `src/__mocks__/echartsCore.ts`). Whether `echarts.ts` registers every part the
 * charts use is not checked here either — a forgotten one draws an empty chart: the gallery and the E2E are that check.
 */
import {readdirSync, readFileSync, statSync} from 'node:fs';
import {join, relative, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';

const SRC = fileURLToPath(new URL('.', import.meta.url));
const EXTENSIONS = ['.ts', '.svelte', '.js'];
/** The one module allowed to import ECharts' values, as a path relative to `src`. */
const ECHARTS_MODULE = 'lib/components/charts/echarts.ts';

function isScanned(path: string): boolean {
    if (!EXTENSIONS.some((extension) => path.endsWith(extension))) return false;
    if (path.endsWith('.test.ts') || path.endsWith('.d.ts')) return false;
    const parts = path.split(sep);
    return !parts.includes('__tests__') && !parts.includes('__mocks__') && !parts.includes('node_modules');
}

function walk(dir: string, out: string[] = []): string[] {
    for (const name of readdirSync(dir)) {
        if (name === 'node_modules' || name === '__tests__' || name === '__mocks__') continue;
        const full = join(dir, name);
        if (statSync(full).isDirectory()) walk(full, out);
        else if (isScanned(full)) out.push(full);
    }
    return out;
}

/** `text` with its comments replaced by spaces (line breaks kept, so line numbers stay true). */
function blankComments(text: string): string {
    return text.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, (comment) => comment.replace(/[^\n]/g, ' '));
}

/** One import or export of an ECharts module, as written. */
interface EchartsImport {
    line: number;
    /** The module name: `echarts`, `echarts/core`, `echarts/lib/i18n/langEN.js`… */
    module: string;
    /** Whether only types cross it: `import type`, `export type`, `typeof import(…)`. */
    typeOnly: boolean;
    text: string;
}

const MODULE = String.raw`['"](echarts(?:\/[^'"]*)?)['"]`;
/** `import … from 'echarts…'` and `export … from 'echarts…'`: the keyword, an optional `type`, the clause, the module. */
const FROM_FORM = new RegExp(String.raw`\b(import|export)\s+(type\s+)?([^'";]*?)\s*from\s*${MODULE}`, 'g');
/** `import 'echarts…'`: an import for its side effects alone. */
const BARE_FORM = new RegExp(String.raw`\bimport\s*${MODULE}`, 'g');
/** `import('echarts…')`, with the `typeof` that makes it a type when there is one. */
const DYNAMIC_FORM = new RegExp(String.raw`(\btypeof\s+)?\bimport\s*\(\s*${MODULE}\s*\)`, 'g');

/** Every import or export of an ECharts module in `source` (comments blanked first). */
export function echartsImports(source: string): EchartsImport[] {
    const text = blankComments(source);
    const lineOf = (index: number) => text.slice(0, index).split('\n').length;
    const found: EchartsImport[] = [];
    for (const match of text.matchAll(FROM_FORM)) found.push({line: lineOf(match.index), module: match[4], typeOnly: match[2] !== undefined, text: match[0]});
    for (const match of text.matchAll(BARE_FORM)) found.push({line: lineOf(match.index), module: match[1], typeOnly: false, text: match[0]});
    for (const match of text.matchAll(DYNAMIC_FORM)) found.push({line: lineOf(match.index), module: match[2], typeOnly: match[1] !== undefined, text: match[0]});
    return found.sort((left, right) => left.line - right.line);
}

/** (a)–(b): the value imports of ECharts in a file that is not `echarts.ts`, as `label:line  text`. */
export function forbiddenImports(source: string, label: string): string[] {
    return echartsImports(source)
        .filter((entry) => !entry.typeOnly)
        .map((entry) => `${label}:${entry.line}  ${entry.text.replace(/\s+/g, ' ')}`);
}

/** (c): what is wrong with the imports of `echarts.ts` — a value import of the whole library, or no `echarts/core`. */
export function echartsModuleProblems(source: string): string[] {
    const imports = echartsImports(source).filter((entry) => !entry.typeOnly);
    const problems = imports.filter((entry) => entry.module === 'echarts').map((entry) => `line ${entry.line}: the whole library — ${entry.text.replace(/\s+/g, ' ')}`);
    if (!imports.some((entry) => entry.module === 'echarts/core')) problems.push('no value import of echarts/core');
    return problems;
}

/** The production files under `src`, as `{path relative to src, with '/': text}`. */
function sources(): Record<string, string> {
    const tree: Record<string, string> = {};
    for (const file of walk(SRC)) tree[relative(SRC, file).split(sep).join('/')] = readFileSync(file, 'utf8');
    return tree;
}

describe('ECharts is imported as a value only by lib/components/charts/echarts.ts (FS-A5)', () => {
    it('the scanner refuses every value form, in any quote and across lines', () => {
        const sample = [
            "import * as echarts from 'echarts';",
            'import echarts from "echarts";',
            "import {init, graphic} from 'echarts';",
            "import {\n    init,\n} from 'echarts';",
            "import {type ECharts} from 'echarts';",
            "import 'echarts';",
            "export {graphic} from 'echarts';",
            "export * from 'echarts';",
            "const lib = await import('echarts');",
            "import {LineChart} from 'echarts/charts';",
            "import * as core from 'echarts/core';",
        ].join('\n');
        expect(forbiddenImports(sample, 'synthetic').map((hit) => hit.split('  ')[0])).toEqual(['synthetic:1', 'synthetic:2', 'synthetic:3', 'synthetic:4', 'synthetic:7', 'synthetic:8', 'synthetic:9', 'synthetic:10', 'synthetic:11', 'synthetic:12', 'synthetic:13']);
    });

    it('the scanner lets types through, and reads nothing in comments or in other modules', () => {
        const sample = [
            "import type {ECharts, EChartsOption} from 'echarts';",
            "import type * as echarts from 'echarts';",
            "export type {ECharts} from 'echarts';",
            "type Library = typeof import('echarts');",
            "// import * as echarts from 'echarts';",
            "/* import {init} from 'echarts'; */",
            "import {echarts} from '$lib/components/charts/echarts';",
            "import {echarts} from './echarts';",
            "import {thing} from 'echarts-like';",
        ].join('\n');
        expect(forbiddenImports(sample, 'synthetic')).toEqual([]);
        expect(echartsImports(sample).map((entry) => entry.typeOnly)).toEqual([true, true, true, true]);
    });

    it('the check of echarts.ts refuses the whole library and asks for echarts/core', () => {
        expect(echartsModuleProblems("import * as echarts from 'echarts';\nexport {echarts};")).toEqual(["line 1: the whole library — import * as echarts from 'echarts'", 'no value import of echarts/core']);
        expect(echartsModuleProblems("import * as echarts from 'echarts/core';\nimport * as all from 'echarts';")).toEqual(["line 2: the whole library — import * as all from 'echarts'"]);
        expect(echartsModuleProblems("import * as echarts from 'echarts/core';\nimport {LineChart} from 'echarts/charts';\nexport type {ECharts} from 'echarts';")).toEqual([]);
    });

    it('no production file but echarts.ts imports a value from echarts, and echarts.ts loads only the core', () => {
        const tree = sources();
        const paths = Object.keys(tree);
        expect(paths.length, 'the walk reached the sources').toBeGreaterThan(100);
        expect(paths, 'the walk reached echarts.ts').toContain(ECHARTS_MODULE);
        const users = paths.filter((path) => /from\s*['"](?:\$lib\/components\/charts\/echarts|\.\/echarts)['"]/.test(blankComments(tree[path])) && /\{[^}]*\becharts\b[^}]*\}/.test(tree[path]));
        expect(users.length, 'files that take echarts from the app module').toBeGreaterThan(5);

        const hits = paths.filter((path) => path !== ECHARTS_MODULE).flatMap((path) => forbiddenImports(tree[path], `src/${path}`));
        expect(hits, `a value import of ECharts outside ${ECHARTS_MODULE} brings back the whole library; take echarts from $lib/components/charts/echarts (types: import type):\n${hits.join('\n')}`).toEqual([]);
        expect(echartsModuleProblems(tree[ECHARTS_MODULE]), `${ECHARTS_MODULE} must load echarts/core and the parts it registers, never the whole library`).toEqual([]);
    });
});
