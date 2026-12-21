/**
 * Removes from the generated API client the descriptions of its endpoint list, so the browser does not download texts
 * nothing in the app reads. They stay in `openapi.json`, from which the client is generated.
 *
 * `openapi-zod-client` runs without `--with-description`, which leaves the schemas without `.describe()`; its template
 * still writes a `description` on every entry of `makeApi([...])`, on its `errors[]` and on its `parameters[]`. Only
 * those properties are cut out, found by their place in the syntax tree: a schema written inside `makeApi` can have a
 * field that is itself called `description`. Every other byte stays as the generator wrote it.
 *
 *   node scripts/strip-client-descriptions.mjs [file]   # default: src/lib/api/generated.ts
 */
import {readFile, writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';

/** The properties of an object literal called `name`. */
const named = (node, name) => (ts.isObjectLiteralExpression(node) ? node.properties.filter((property) => ts.isPropertyAssignment(property) && property.name.text === name) : []);

/** The elements of the arrays held by the properties of `node` called `name`. */
const elementsOf = (node, name) => named(node, name).flatMap((property) => (ts.isArrayLiteralExpression(property.initializer) ? [...property.initializer.elements] : []));

/** The array of endpoints given to `makeApi`, or a failure: a generator that writes another shape must be looked at. */
function endpointsOf(file) {
    let endpoints = null;
    const visit = (node) => {
        if (ts.isCallExpression(node) && ts.isIdentifier(node.expression) && node.expression.text === 'makeApi' && node.arguments[0] && ts.isArrayLiteralExpression(node.arguments[0])) endpoints = node.arguments[0];
        else ts.forEachChild(node, visit);
    };
    visit(file);
    if (!endpoints) throw new Error('no makeApi([...]) call in the generated client: the descriptions cannot be removed');
    return endpoints;
}

/**
 * `source` without the descriptions of its endpoint list.
 * @param {string} source
 * @returns {string}
 */
export function stripEndpointDescriptions(source) {
    const file = ts.createSourceFile('generated.ts', source, ts.ScriptTarget.ES2022, true, ts.ScriptKind.TS);
    if (file.parseDiagnostics.length > 0) throw new Error(`invalid generated TypeScript: ${file.parseDiagnostics.map((diagnostic) => ts.flattenDiagnosticMessageText(diagnostic.messageText, '\n')).join('\n')}`);

    const entries = endpointsOf(file).elements.flatMap((endpoint) => [endpoint, ...elementsOf(endpoint, 'parameters'), ...elementsOf(endpoint, 'errors')]);
    const ranges = entries
        .flatMap((entry) => named(entry, 'description'))
        .map((property) => {
            const comma = /^\s*,/.exec(source.slice(property.end));
            return [property.getFullStart(), property.end + (comma ? comma[0].length : 0)];
        })
        .sort((a, b) => a[0] - b[0]);

    let kept = '';
    let from = 0;
    for (const [start, end] of ranges) {
        kept += source.slice(from, start);
        from = end;
    }
    return kept + source.slice(from);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
    const target = process.argv[2] ?? fileURLToPath(new URL('../src/lib/api/generated.ts', import.meta.url));
    const source = await readFile(target, 'utf8');
    const stripped = stripEndpointDescriptions(source);
    await writeFile(target, stripped);
    console.log(`client descriptions: ${source.length - stripped.length} characters removed from ${target}`);
}
