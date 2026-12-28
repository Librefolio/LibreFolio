/**
 * Gate: no component has colour tokens of its own (colour workstream R, R-3; closed in round 5, D4).
 *
 * ## What this protects
 *
 * R-3 moved the colour literals of the components' `<style>` blocks into CSS custom properties, one pair per use:
 * `--lf-cmp-<component>-<role>` and a `-dark` twin, in the area files of `src/lib/theme/components/`. They were a
 * stopover: each one has moved onto a colour role (`--lf-*`, `src/lib/theme/tokens.css`), the last six in round 5, and
 * the directory is gone. A colour of a component's own would come back as one of these, and it would come back wrong:
 * outside the palette, unseen by the contrast pairs, by the Designer Lab and by the designer.
 *
 * ## The rule, as this file checks it
 *
 *   (a) No file lives in `src/lib/theme/components/`.
 *   (b) No code names a token of the family, in any form: a definition, a `var()`, a `style:` directive, a
 *       `setProperty`, a `getPropertyValue`, a bare name in a string.
 *   (c) No code imports a file of that directory. A static import of a missing file already breaks the build; the
 *       message here says what to do instead.
 *   (d) The scan reads the app: the walk reaches the components, the stylesheet and the document, and opens no test and
 *       no Designer Lab file. (a)–(c) also pass on a scanner that reads the wrong directory.
 *
 * Every check is a pure function of a `{path: text}` tree. It is first run on synthetic trees that break each rule once,
 * then on the files of `src`, and last on the files of `src` with one violation added in memory.
 *
 * ## What it cannot see
 *
 * It reads source text. A name spelt with a CSS escape, or assembled across strings (`'--lf-' + 'cmp-…'`), is no mention
 * at all; and comment blanking is a floor: a `//` inside a script string swallows the rest of its line, a `/*` inside a
 * regular-expression literal everything up to the next comment end. A component token under another prefix is not this
 * family: a hand-written value is for the ratchet of `themeRoles.gate.test.ts`.
 *
 * The walk skips the tests (`*.test.ts`, `__tests__/`, `__mocks__/`: this file is made of the very forms (b) rejects) and
 * the Designer Lab, `src/lib/dev/designer-lab/` and `src/routes/designer-lab/` (D7, a developer decision of R: the Lab
 * reads and overrides colours live, by value).
 *
 * Registered in `front_utility_unit` (`scripts/test_runner/_frontend_utility.py`, action `core-unit`).
 */

import {describe, expect, it} from 'vitest';
import {readdirSync, readFileSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

/** `frontend/`: every path is read, and reported, relative to it. */
const FRONTEND = resolve(dirname(fileURLToPath(import.meta.url)), '..');

/** Where the family lived. */
const AREA_DIR = 'src/lib/theme/components';

/** The Designer Lab (D7), matched as path prefixes. */
const DESIGNER_LAB = ['src/lib/dev/designer-lab/', 'src/routes/designer-lab/'];

/** The types the walk reads: every one that can define or read a custom property. */
const SCANNED = /\.(svelte|ts|js|mjs|cjs|css|html)$/;

/** Files by path, relative to `frontend/`: the files of `src`, or a synthetic tree. */
type Tree = Record<string, string>;

// ---------------------------------------------------------------------------
// Reading
// ---------------------------------------------------------------------------

const lineAt = (text: string, offset: number): number => text.slice(0, offset).split('\n').length;
const isMarkup = (file: string): boolean => file.endsWith('.html') || file.endsWith('.svelte');
const isDesignerLab = (file: string): boolean => DESIGNER_LAB.some((prefix) => file.startsWith(prefix));

/** Replace every match with spaces, keeping newlines: line numbers survive the blanking. */
function blank(text: string, pattern: RegExp): string {
    return text.replace(pattern, (found) => found.replace(/[^\n]/g, ' '));
}

const blankCssComments = (css: string): string => blank(css, /\/\*[\s\S]*?\*\//g);
/** `//` counts as a comment only when it does not follow `:` — `https://` stays code. */
const blankJsComments = (js: string): string => blank(blank(js, /\/\*[\s\S]*?\*\//g), /(?<![:\\])\/\/[^\n]*/g);

/** A file with its comments blanked the way its type means them: a stylesheet as CSS, a script as JS, markup as HTML — and the scripts and styles of markup each by their own syntax. */
function codeOf(file: string, text: string): string {
    if (file.endsWith('.css')) return blankCssComments(text);
    if (!isMarkup(file)) return blankJsComments(text);
    let out = blank(text, /<!--[\s\S]*?-->/g);
    out = out.replace(/(<script\b[^>]*>)([\s\S]*?)(<\/script\s*>)/gi, (_m, open: string, body: string, close: string) => open + blankJsComments(body) + close);
    out = out.replace(/(<style\b[^>]*>)([\s\S]*?)(<\/style\s*>)/gi, (_m, open: string, body: string, close: string) => open + blankCssComments(body) + close);
    return out;
}

/** Whether a path (relative to `frontend/`) is code this gate reads: a type that can define or read a custom property, and neither a test (`*.test.ts`, anything under `__tests__/` or `__mocks__/`), a dependency, nor the Designer Lab. The walk opens nothing else, and `violations` drops anything else from a synthetic tree. */
function isScanned(path: string): boolean {
    if (!SCANNED.test(path) || path.endsWith('.test.ts')) return false;
    if (path.split('/').some((segment) => segment === '__tests__' || segment === '__mocks__' || segment === 'node_modules')) return false;
    return !isDesignerLab(path);
}

// ---------------------------------------------------------------------------
// The checks: a pure function of a tree
// ---------------------------------------------------------------------------

/** A component token wherever code names one: the prefix, and as much of a name as follows it. */
const MENTION = /(?<![\w-])--lf-cmp-[\w-]*/g;

/** A specifier that reaches a file of the directory: `$lib/theme/components/…`, or a relative path. */
const AREA_IMPORT = /['"`][^'"`\n]*theme\/components\/[^'"`\n]*['"`]/g;

const INSTEAD = 'take a role of tokens.css instead (skill design-system)';

/** Everything of a tree that brings the family back: one line each, empty when the tree keeps the rule. */
function violations(tree: Tree): string[] {
    const found: string[] = [];
    for (const file of Object.keys(tree).filter(isScanned).sort()) {
        if (file.startsWith(`${AREA_DIR}/`)) found.push(`${file}  → a file of component tokens: ${INSTEAD}`);
        const code = codeOf(file, tree[file]);
        for (const match of code.matchAll(MENTION)) found.push(`${file}:${lineAt(code, match.index)}  ${match[0]}  → a component token: ${INSTEAD}`);
        for (const match of code.matchAll(AREA_IMPORT)) found.push(`${file}:${lineAt(code, match.index)}  ${match[0]}  → an import of component tokens: ${INSTEAD}`);
    }
    return found;
}

// ---------------------------------------------------------------------------
// The files of src
// ---------------------------------------------------------------------------

/** Every file under `dir` the scan reads (`isScanned`): no other file is opened, and `node_modules` is not even entered. */
function walk(dir: string, acc: string[] = []): string[] {
    for (const entry of readdirSync(join(FRONTEND, dir), {withFileTypes: true})) {
        const path = `${dir}/${entry.name}`;
        if (entry.isDirectory()) {
            if (entry.name !== 'node_modules') walk(path, acc);
        } else if (isScanned(path)) acc.push(path);
    }
    return acc;
}

let srcTreeCache: Tree | undefined;

/** The files of `src`, read once for every test below. */
function srcTree(): Tree {
    srcTreeCache ??= Object.fromEntries(walk('src').map((file) => [file, readFileSync(join(FRONTEND, file), 'utf8')]));
    return srcTreeCache;
}

// ---------------------------------------------------------------------------
// Synthetic trees
// ---------------------------------------------------------------------------

const TABLE = 'src/lib/components/table/DataTable.svelte';

/** A component on the roles, and files whose comments alone name the old family. */
const CLEAN: Tree = {
    [TABLE]: [
        '<script lang="ts">',
        "    // import '$lib/theme/components/table.css';",
        "    import {t} from '$lib/i18n';",
        '</script>',
        '',
        '<!-- var(--lf-cmp-datatable-gone) -->',
        '<div class="t bg-lf-card" style="color: var(--lf-info)"></div>',
        '',
        '<style>',
        '    /* was var(--lf-cmp-datatable-border) */',
        '    .t {',
        '        border: 1px solid var(--lf-border-subtle);',
        '    }',
        '</style>',
        '',
    ].join('\n'),
    'src/lib/theme/drawnColors.ts': ['/** Colours drawn where a `var(--lf-cmp-*)` token cannot reach. */', "export const LINK = 'https://example.com'; // was --lf-cmp-datatable-row-bg", ''].join('\n'),
    'src/app.css': ':root {\n    --color-libre-green: #1a4031;\n}\n',
    'src/app.html': '<!doctype html>\n<html lang="en">\n    <head>%sveltekit.head%</head>\n</html>\n',
};

/** Every form that names a token, in a component: a `setProperty`, a `getPropertyValue`, an attribute, a directive, a definition, a read, a fallback. */
const ANY_FORM = [
    '<script lang="ts">',
    '    let el: HTMLElement;',
    "    const paint = () => el.style.setProperty('--lf-cmp-a', 'red');",
    "    const now = () => getComputedStyle(el).getPropertyValue('--lf-cmp-b');",
    '</script>',
    '',
    '<div bind:this={el} style="--lf-cmp-c: blue" style:--lf-cmp-d="red"></div>',
    '',
    '<style>',
    '    div {',
    '        --lf-cmp-e-dark: #000;',
    '        color: var( --lf-cmp-f );',
    '        background: var(--lf-surface-card, var(--lf-cmp-g));',
    '    }',
    '</style>',
    '',
].join('\n');

const named = (tree: Tree): string[] => violations(tree).map((line) => line.split('  → ')[0]);

// ---------------------------------------------------------------------------
// The gate
// ---------------------------------------------------------------------------

describe('Component colour tokens — the family is closed: a component reads the roles (R-3, round 5)', () => {
    describe('the scanner, on synthetic trees', () => {
        it('passes a tree on the roles, whose comments alone name the family', () => {
            expect(violations(CLEAN)).toEqual([]);
        });

        it('(a) fails a file in the old directory, whatever it holds', () => {
            expect(named({...CLEAN, [`${AREA_DIR}/table.css`]: ':root {\n    color: red;\n}\n'})).toEqual([`${AREA_DIR}/table.css`]);
            expect(named({...CLEAN, 'src/lib/theme/componentsOther.css': ':root {\n}\n'}), 'a near miss of the name').toEqual([]);
        });

        it('(b) fails a token in every form, in a component, a script, a stylesheet and the document', () => {
            const forms = ['3  --lf-cmp-a', '4  --lf-cmp-b', '7  --lf-cmp-c', '7  --lf-cmp-d', '11  --lf-cmp-e-dark', '12  --lf-cmp-f', '13  --lf-cmp-g'];
            expect(named({...CLEAN, [TABLE]: ANY_FORM})).toEqual(forms.map((form) => `${TABLE}:${form}`));
            expect(named({...CLEAN, 'src/lib/utils/edge.ts': 'export const EDGE = (side: string) => `var(--lf-cmp-edge-${side})`;\n'})).toEqual(['src/lib/utils/edge.ts:1  --lf-cmp-edge-']);
            expect(named({...CLEAN, 'src/app.css': ':root {\n    --lf-cmp-x: red;\n}\n'})).toEqual(['src/app.css:2  --lf-cmp-x']);
            expect(named({...CLEAN, 'src/app.html': '<style>\n    body { color: var(--lf-cmp-x); }\n</style>\n'})).toEqual(['src/app.html:2  --lf-cmp-x']);
        });

        it('(c) fails an import of the old directory: static, dynamic, relative, with a query', () => {
            for (const statement of ["import '$lib/theme/components/table.css';", 'import "../../theme/components/table.css";', "import css from '$lib/theme/components/table.css?inline';", "void import('$lib/theme/components/table.css');"]) {
                const tree = {...CLEAN, 'src/lib/utils/load.ts': `${statement}\n`};
                expect(violations(tree), statement).toEqual([expect.stringMatching(/^src\/lib\/utils\/load\.ts:1 .* → an import of component tokens/)]);
            }
        });

        it('(d) reads neither a test, nor a mock, nor the Designer Lab — and everything that merely resembles one', () => {
            for (const path of ['src/lib/components/table/DataTable.test.ts', 'src/__tests__/harness/Probe.svelte', 'src/__mocks__/$app/environment.ts', 'src/routes/designer-lab/+page.svelte', 'src/lib/dev/designer-lab/Swatch.svelte']) {
                expect(violations({...CLEAN, [path]: ANY_FORM}), path).toEqual([]);
            }
            for (const path of ['src/lib/stores/app/notify.svelte.ts', 'src/routes/designer-lab-old/+page.svelte', 'src/lib/dev/Swatch.svelte', 'src/lib/designer-lab/Swatch.svelte']) {
                expect(violations({...CLEAN, [path]: ANY_FORM}).length, path).toBeGreaterThan(0);
            }
        });
    });

    describe('the files of src', () => {
        it('(d) the walk reads every component, stylesheet and script — and no test, mock or Designer Lab file', () => {
            const files = Object.keys(srcTree());
            expect(files.filter((file) => file.endsWith('.svelte')).length, 'the walk reaches the components').toBeGreaterThan(100);
            expect(files, 'the stylesheets and the document of the app are read').toEqual(expect.arrayContaining(['src/app.css', 'src/app.html', 'src/lib/theme/tokens.css']));
            expect(files.filter((file) => file.endsWith('.test.ts') || file.includes('/__tests__/') || file.includes('/__mocks__/') || isDesignerLab(file))).toEqual([]);
        });

        it('(a)–(c) no component token, no file of them, no import of one', () => {
            expect(violations(srcTree()), `a component has a colour of its own: ${INSTEAD}`).toEqual([]);
        });

        it('one violation added to these very files, in memory, turns it red', () => {
            const src = srcTree();
            const before = violations(src);
            const component = Object.keys(src).find((file) => file.endsWith('.svelte') && file.startsWith('src/lib/components/') && src[file].includes('</style>'));
            if (!component) throw new Error('no component with a <style> block under src/lib/components');
            const added = (edit: Tree): number => violations({...src, ...edit}).length - before.length;

            expect(added({[component]: src[component].replace('</style>', '    p {\n        color: var(--lf-cmp-new);\n    }\n</style>')}), 'a read').toBe(1);
            expect(added({'src/lib/theme/tokens.css': `${src['src/lib/theme/tokens.css']}\n:root {\n    --lf-cmp-new: #fff;\n}\n`}), 'a definition').toBe(1);
            expect(added({[`${AREA_DIR}/new.css`]: ':root {\n}\n'}), 'a file').toBe(1);
            expect(added({'src/lib/newLoader.ts': "import '$lib/theme/components/new.css';\n"}), 'an import').toBe(1);
        });
    });
});
