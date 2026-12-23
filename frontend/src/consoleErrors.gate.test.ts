/**
 * Gate: no caught error handed to the console by hand.
 *
 * The API client already writes one safe line per unexpected failure (`lib/api/apiErrorConsole.ts`). An error object
 * printed whole carries the request's body (passwords and files included), and the `message` of a schema mismatch
 * quotes the answer it refused. So a `catch` writes through `logLocalError`, which stays silent for a failed API call.
 *
 * What counts as a caught error: the binding of a `catch`, the parameter of `.catch(…)` and of the second callback of
 * `.then(…, …)`, the parameters of a function named like an error handler (`handle…Error`), and any name that reads as
 * one (`e`, `err`, `error`, `reason`, `…Error`, `outcome.error`). Its `.message` counts as much as the object. A console
 * method passed around as a value (`.catch(console.error)`) counts too.
 *
 * Scans `src/**` `.ts` and `.svelte` (script and markup), tests excluded. `debug.*` is outside: it writes in debug
 * builds only. A call that cannot carry an API error is declared in `ALLOWED`, by file and function. A line that prints
 * chosen fields, never the error (`reportApiFailure`, the backup job's), is not flagged and needs no entry.
 */
import {readdirSync, readFileSync, statSync} from 'node:fs';
import {join, relative, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parse} from 'svelte/compiler';
import ts from 'typescript';
import {describe, expect, it} from 'vitest';

const SRC = fileURLToPath(new URL('.', import.meta.url));

/** `fn` is the nearest named function around the call. Each entry matches exactly one flagged call. */
const ALLOWED: {file: string; fn: string; why: string}[] = [
    {file: 'hooks.client.ts', fn: 'handleError', why: 'SvelteKit handleError: render and load errors, no load calls the client'},
    {file: 'lib/api/apiErrorConsole.ts', fn: 'logLocalError', why: 'logLocalError itself, after it has ruled out an API error'},
    {file: 'lib/components/charts/GeographyMap.svelte', fn: 'registerWorldMap', why: 'a static GeoJSON file, not the API client'},
    {file: 'lib/components/ui/input/DistributionEditor.svelte', fn: 'loadCountries', why: 'a reference store: it catches its own API errors'},
    {file: 'lib/components/ui/media/ImageCropper.svelte', fn: 'initCropper', why: 'the browser loading an image'},
    {file: 'lib/components/ui/media/ImagePickerWrapper.svelte', fn: 'handleEditorError', why: 'a sentence the image editor hands over, not the error: the editor wrote its own line'},
    {file: 'lib/components/ui/select/CountrySearchSelect.svelte', fn: 'loadCountries', why: 'a reference store: it catches its own API errors'},
    {file: 'lib/components/ui/select/CurrencySearchSelect.svelte', fn: 'loadCurrencies', why: 'a reference store: it catches its own API errors'},
    {file: 'lib/components/ui/select/SectorSearchSelect.svelte', fn: 'loadSectors', why: 'a reference store: it catches its own API errors'},
    {file: 'lib/dev/designer-lab/picker/overlay.ts', fn: 'onClick', why: 'a debug-only tool reading the DOM'},
    {file: 'lib/features/files/urlFilters.ts', fn: 'parseUrlFilters', why: 'parsing the address bar'},
    {file: 'lib/features/fx/list/FxListDeleteDialogs.svelte', fn: 'confirmBulkDelete', why: 'every client call inside has its own catch'},
    {file: 'lib/features/price-refresh/onPricesCaughtUp.ts', fn: 'run', why: 'a reload that throws before any request'},
    {file: 'lib/features/risk/levels/L3BenchmarkBars.svelte', fn: '(top level)', why: 'the asset store: it catches its own API errors'},
    {file: 'lib/features/tools/pac-allocator/planner/result/ExposureMaps.svelte', fn: '(top level)', why: 'a static GeoJSON file, not the API client'},
    {file: 'lib/stores/app/clientSession.ts', fn: 'transition', why: 'resetting a store in memory'},
    {file: 'lib/stores/core/entityStore.ts', fn: 'fetchEntries', why: 'guarded by isApiError: the message of a local failure only'},
    {file: 'lib/stores/portfolio/portfolioMutation.ts', fn: 'dispatch', why: 'a listener that throws; its requests are its own'},
    {file: 'lib/utils/katexLoader.svelte.ts', fn: 'loadKatex', why: 'a chunk that does not load'},
    {file: 'routes/(app)/files/+page.svelte', fn: 'loadBrokers', why: 'the broker store: it catches its own API errors'},
    {file: 'routes/(app)/fx/[pair]/+page.svelte', fn: 'initializePage', why: 'every request inside has its own catch'},
];

const ERROR_NAME = /^(e|ex|exc|err|error|reason|failure)$|(Error|Err)$/;

interface Hit {
    file: string;
    line: number;
    fn: string;
    call: string;
}

function walk(dir: string, out: string[] = []): string[] {
    for (const name of readdirSync(dir)) {
        if (name === 'node_modules' || name === '__tests__' || name === '__mocks__') continue;
        const full = join(dir, name);
        if (statSync(full).isDirectory()) walk(full, out);
        else if (/\.(ts|svelte)$/.test(name) && !/\.(test|spec)\.ts$|\.d\.ts$/.test(name)) out.push(full);
    }
    return out;
}

function boundNames(name: ts.BindingName): string[] {
    if (ts.isIdentifier(name)) return [name.text];
    return name.elements.flatMap((element) => (ts.isBindingElement(element) ? boundNames(element.name) : []));
}

/** The name `node` is declared under, if it has one. */
function nameOf(node: ts.Node): string | null {
    if ((ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) && node.name) return node.name.getText();
    if ((ts.isArrowFunction(node) || ts.isFunctionExpression(node)) && (ts.isVariableDeclaration(node.parent) || ts.isPropertyAssignment(node.parent))) return node.parent.name.getText();
    return null;
}

/** The nearest named function around `node`. */
function enclosingName(node: ts.Node): string {
    for (let current: ts.Node | undefined = node; current; current = current.parent) {
        const name = nameOf(current);
        if (name) return name;
    }
    return '(top level)';
}

/** The names bound to a caught error by `node`, for what is inside it. */
function caughtBy(node: ts.Node): string[] {
    if (ts.isCatchClause(node) && node.variableDeclaration) return [node.variableDeclaration.name.getText()];
    if ((ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) && /^handle\w*Error$/.test(nameOf(node) ?? '')) return node.parameters.flatMap((parameter) => boundNames(parameter.name));
    if (!ts.isArrowFunction(node) && !ts.isFunctionExpression(node)) return [];
    const call = node.parent;
    if (!ts.isCallExpression(call) || !ts.isPropertyAccessExpression(call.expression)) return [];
    const method = call.expression.name.text;
    const onFailure = (method === 'catch' && call.arguments[0] === node) || (method === 'then' && call.arguments[1] === node);
    return onFailure ? node.parameters.map((parameter) => parameter.name.getText()) : [];
}

function readsAnError(node: ts.Node, caught: Set<string>): boolean {
    if (ts.isPropertyAccessExpression(node)) return ERROR_NAME.test(node.name.text) || readsAnError(node.expression, caught);
    if (ts.isIdentifier(node)) return caught.has(node.text) || ERROR_NAME.test(node.text);
    if (ts.isPropertyAssignment(node)) return readsAnError(node.initializer, caught);
    return ts.forEachChild(node, (child) => readsAnError(child, caught) || undefined) ?? false;
}

const isConsole = (node: ts.Node): boolean => (ts.isPropertyAccessExpression(node) || ts.isElementAccessExpression(node)) && ts.isIdentifier(node.expression) && node.expression.text === 'console';

/** The offending console uses of a piece of TypeScript that starts at line `firstLine` of `file`. */
function scanCode(code: string, file: string, firstLine: number, where?: string): Hit[] {
    const source = ts.createSourceFile(file, code, ts.ScriptTarget.Latest, true);
    const hits: Hit[] = [];
    const hit = (node: ts.Node, call: string) => hits.push({file, line: firstLine + source.getLineAndCharacterOfPosition(node.getStart()).line, fn: where ?? enclosingName(node), call});
    const visit = (node: ts.Node, outer: Set<string>): void => {
        const bound = caughtBy(node);
        const caught = bound.length ? new Set([...outer, ...bound]) : outer;
        if (isConsole(node)) {
            const call = node.parent;
            if (!ts.isCallExpression(call) || call.expression !== node) hit(node, node.getText());
            else if (call.arguments.some((argument) => readsAnError(argument, caught))) hit(call, call.arguments[0].getText());
        }
        ts.forEachChild(node, (child) => visit(child, caught));
    };
    visit(source, new Set());
    return hits;
}

function lineAt(text: string, offset: number): number {
    return text.slice(0, offset).split('\n').length;
}

/** A component: its two scripts, then every expression of the markup that names the console. */
function scanComponent(text: string, file: string): Hit[] {
    const root = parse(text, {modern: true});
    const hits: Hit[] = [];
    for (const script of [root.module, root.instance]) {
        if (!script) continue;
        const {start, end} = script.content as unknown as {start: number; end: number};
        hits.push(...scanCode(text.slice(start, end), file, lineAt(text, start)));
    }
    const visit = (node: unknown): void => {
        if (Array.isArray(node)) return node.forEach(visit);
        if (!node || typeof node !== 'object') return;
        const {type, start, end} = node as {type?: string; start?: number; end?: number};
        if (type?.endsWith('Expression') && start !== undefined && end !== undefined) {
            const code = text.slice(start, end);
            if (code.includes('console')) hits.push(...scanCode(`(${code});`, file, lineAt(text, start), '(markup)'));
            return;
        }
        Object.values(node).forEach(visit);
    };
    visit(root.fragment);
    return hits;
}

const scan = (text: string, file: string): Hit[] => (file.endsWith('.svelte') ? scanComponent(text, file) : scanCode(text, file, 1));

const describeHit = ({file, line, fn, call}: Hit) => `${file}:${line}  ${fn}  ${call}`;

describe('no caught error printed by hand (the API client writes its own safe line)', () => {
    it('the scanner flags every way of handing a caught error to the console', () => {
        const sample = [
            "try { go(); } catch (boom) { console.error('a', boom); }",
            "go().catch((boom) => console.warn('b', boom));",
            "go().then(ok, (boom) => console.log('c', boom));",
            "if (!outcome.ok) console.error('d', outcome.error);",
            "const run = (requestError: unknown) => console.error('e', requestError);",
            "try { go(); } catch (e) { console.warn('f', (e as Error)?.message); }",
            'try { go(); } catch (boom) { console.error(`g ${boom}`); }',
            "try { go(); } catch (boom) { console.error('h', {cause: boom}); }",
            'go().catch(console.error);',
            "try { go(); } catch (boom) { console['error']('i', boom); }",
            "function handleEditorError({message}: {message: string}) { console.error('j', message); }",
            "try { go(); } catch (e) { console.error('k', e.message); }",
            "try { go(); } catch (boom) { console.error(\n'l',\nboom,\n); }",
        ].join('\n');
        expect(scan(sample, 'sample.ts').map((h) => h.line)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]);
    });

    it('the scanner reads a component: both scripts and the markup', () => {
        const sample = [
            '<script module lang="ts">',
            "    load().catch((error) => console.error('module', error));",
            '</script>',
            '',
            '<script lang="ts">',
            "    load().catch((boom) => console.error('instance', boom));",
            '</script>',
            '',
            "<button onclick={() => save().catch((boom) => console.error('markup', boom))}>x</button>",
        ].join('\n');
        expect(scan(sample, 'sample.svelte').map((h) => [h.line, h.call])).toEqual([
            [2, "'module'"],
            [6, "'instance'"],
            [9, "'markup'"],
        ]);
    });

    it('the scanner leaves alone a line with no caught error, and the helper', () => {
        const sample = [
            "console.warn('nothing to say', {assetId});",
            "try { go(); } catch (boom) { logLocalError('through the helper', boom); }",
            "console.error('an error is only a word here', {errors: 0, errorCount});",
            "try { go(); } catch (boom) { debug.error('X', 'debug builds only', boom); }",
        ].join('\n');
        expect(scan(sample, 'sample.ts')).toEqual([]);
    });

    const files = walk(SRC);
    const hits = files.flatMap((full) => scan(readFileSync(full, 'utf8'), relative(SRC, full).split(sep).join('/')));
    const matches = (hit: Hit, entry: {file: string; fn: string}) => hit.file === entry.file && hit.fn === entry.fn;

    it('no source file under src/ hands a caught error to the console', () => {
        expect(files.length).toBeGreaterThan(100); // the scan really walked the tree
        const offending = hits.filter((hit) => !ALLOWED.some((entry) => matches(hit, entry))).map(describeHit);
        expect(offending, `write these through logLocalError ($lib/api/apiErrorConsole):\n${offending.join('\n')}`).toEqual([]);
    });

    it('every declared exception still matches exactly one call', () => {
        const stale = ALLOWED.filter((entry) => hits.filter((hit) => matches(hit, entry)).length !== 1).map((entry) => `${entry.file}  ${entry.fn}`);
        expect(stale).toEqual([]);
    });
});
