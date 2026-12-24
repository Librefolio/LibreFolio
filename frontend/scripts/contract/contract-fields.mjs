#!/usr/bin/env node
// @ts-check
/**
 * The contract-fields check (CF-12 of release 1.5): a warning, never a red (developer decision, 24/12/2026).
 *
 * It lists every response field of the API (openapi.json) and of the Tool contracts (tool-contracts.openapi.json) that
 * nothing in frontend/src reads by name, and that has no row in contract-fields.list.tsv; and every row of that list
 * that no longer matches. A field added for a feature still to come is fine: its row says so.
 *
 * A read is a member access, a destructuring or a string with the name of the field, in TypeScript or in Svelte markup.
 * A type declaration and a write are not reads, and tests and fixtures do not count. The search is by name, so a dead
 * field with a namesake read elsewhere looks read. Left out, with no row needed: the fields served only by the routes of
 * the cloud, the schemas no route reaches, and request-only fields.
 *
 * It exits 0 whatever it finds. It exits 1 only when the check itself breaks: a schema file missing or unreadable, a
 * source it cannot parse, a malformed list.
 *
 * Command line, from any directory:
 *   node frontend/scripts/contract/contract-fields.mjs [--warnings-file FILE] [--action-name NAME]
 */

import {existsSync, readdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join, relative, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parse} from 'svelte/compiler';
import ts from 'typescript';

/** `frontend/` and the repository above it. */
const FRONTEND_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const REPO_DIR = resolve(FRONTEND_DIR, '..');

/** Routes only the cloud calls: a field served by these alone needs no reader here. */
const CLOUD_PREFIXES = ['/api/v1/panel/', '/api/v1/backup/panel/', '/api/v1/system/'];

const HEADER = ['source', 'schema', 'field', 'reason'];
const METHODS = new Set(['get', 'post', 'put', 'patch', 'delete']);
/** Generated clients and catalogues name every field: they read nothing. */
const SKIP = /(^|\/)(node_modules|i18n)\/|lib\/api\/(generated[^/]*\.ts|tool-contract-map\.generated\.ts)$/;
const TEST = /\.test\.|\.spec\.|__tests__|\/testing\/|fixture/i;
const ROUTES_SHOWN = 3;

/** The check itself cannot run: the message says why, and what to do. */
class CheckBroken extends Error {}

/**
 * @typedef {{source: string, schema: string, field: string, routes: Set<string>, cls: string}} Field
 * @typedef {{source: string, schema: string, field: string, reason: string, line: number}} Row
 */

const keyOf = (/** @type {{source: string, schema: string, field: string}} */ entry) => `${entry.source}\t${entry.schema}\t${entry.field}`;

// --- the fields on the wire ------------------------------------------------

/** Every schema name a `$ref` under `node` points at. */
function refsIn(/** @type {any} */ node, /** @type {Set<string>} */ found = new Set()) {
    if (Array.isArray(node)) node.forEach((child) => refsIn(child, found));
    else if (node && typeof node === 'object') {
        if (typeof node.$ref === 'string') found.add(node.$ref.split('/').pop() ?? '');
        Object.values(node).forEach((child) => refsIn(child, found));
    }
    return found;
}

/** `names` and every schema they reach. */
function closure(/** @type {Record<string, any>} */ schemas, /** @type {Iterable<string>} */ names) {
    const seen = new Set();
    const todo = [...names];
    while (todo.length > 0) {
        const name = /** @type {string} */ (todo.pop());
        if (seen.has(name) || !(name in schemas)) continue;
        seen.add(name);
        todo.push(...refsIn(schemas[name]));
    }
    return /** @type {Set<string>} */ (seen);
}

/** The properties of a schema, those of its inline objects included (`Schema.field.inner`). */
function propertiesOf(/** @type {any} */ node, /** @type {string} */ path, /** @type {[string, string][]} */ found = []) {
    if (Array.isArray(node)) node.forEach((child) => propertiesOf(child, path, found));
    else if (node && typeof node === 'object') {
        for (const [name, child] of Object.entries(node.properties ?? {})) {
            found.push([path, name]);
            propertiesOf(child, `${path}.${name}`, found);
        }
        for (const key of ['items', 'additionalProperties', 'anyOf', 'oneOf', 'allOf', 'prefixItems']) if (key in node) propertiesOf(node[key], path, found);
    }
    return found;
}

/** The readable name of a Tool schema: the class after `$defs/`, hex-encoded in the key; the root is `<tool>.Output`. */
function toolSchemaName(/** @type {string} */ key, /** @type {string} */ toolCode) {
    const encoded = /Ref([0-9a-f]+)$/.exec(key)?.[1];
    if (!encoded) return `${toolCode}.Output`;
    return (Buffer.from(encoded, 'hex').toString('utf8').split('/').pop() ?? key).replace(/__/g, '.');
}

/** The response fields of both contracts, keyed by `source⇥schema⇥field`, with the routes and Tools that serve each. */
function collectFields(/** @type {any} */ openapi, /** @type {any} */ tools) {
    /** @type {Map<string, Field>} */
    const fields = new Map();
    const add = (/** @type {string} */ source, /** @type {string} */ schema, /** @type {string} */ field, /** @type {string} */ route, /** @type {string} */ cls) => {
        const key = keyOf({source, schema, field});
        const entry = fields.get(key) ?? {source, schema, field, cls, routes: new Set()};
        entry.routes.add(route);
        fields.set(key, entry);
    };

    const schemas = openapi.components.schemas;
    for (const [path, item] of Object.entries(openapi.paths)) {
        for (const [method, operation] of Object.entries(/** @type {Record<string, any>} */ (item))) {
            if (!METHODS.has(method)) continue;
            // 422 is the framework's validation error, the same on every route.
            const answers = Object.entries(operation.responses ?? {}).filter(([code]) => code !== '422');
            for (const name of closure(schemas, refsIn(answers.map(([, answer]) => answer)))) {
                const schema = name.replace(/-Output$/, '');
                // A schema's name is the class's, or «module__…__Class» when two modules share it, or «Class_Argument_» for a generic.
                const cls = schema.startsWith('backend__') ? (schema.split('__').pop() ?? schema) : schema.replace(/_.*_$/, '');
                for (const [at, field] of propertiesOf(schemas[name], schema)) add('http', at, field, `${method.toUpperCase()} ${path}`, cls);
            }
        }
    }

    const toolSchemas = tools.components.schemas;
    for (const tool of tools['x-librefolio-tools'].tools) {
        const code = tool.toolCode || tool.componentKey;
        for (const name of closure(toolSchemas, [tool.output.split('/').pop()])) {
            const schema = toolSchemaName(name, code);
            const cls = schema.split('.').pop() ?? schema;
            for (const [at, field] of propertiesOf(toolSchemas[name], schema)) add('tool', at, field, `Tool ${code}`, cls);
        }
    }
    return fields;
}

const cloudOnly = (/** @type {Field} */ entry) => [...entry.routes].every((route) => CLOUD_PREFIXES.some((prefix) => (route.split(' ')[1] ?? '').startsWith(prefix)));

// --- the readers ------------------------------------------------------------

/** The names one TypeScript source reads. */
function scanScript(/** @type {string} */ text, /** @type {string} */ file, /** @type {(name: unknown) => void} */ read) {
    const source = ts.createSourceFile(`${file}.ts`, text, ts.ScriptTarget.Latest, true);
    const [broken] = /** @type {any} */ (source).parseDiagnostics ?? [];
    if (broken) throw new CheckBroken(`${file} does not parse: ${ts.flattenDiagnosticMessageText(broken.messageText, ' ')}`);

    const visit = (/** @type {ts.Node} */ node) => {
        // A type names fields without reading them.
        if (ts.isTypeNode(node) || ts.isInterfaceDeclaration(node) || ts.isTypeAliasDeclaration(node)) return;
        if (ts.isPropertyAccessExpression(node)) {
            const written = ts.isBinaryExpression(node.parent) && node.parent.left === node && node.parent.operatorToken.kind === ts.SyntaxKind.EqualsToken;
            if (!written) read(node.name.text);
        } else if (ts.isBindingElement(node) && ts.isObjectBindingPattern(node.parent)) {
            const key = node.propertyName ?? node.name;
            if (ts.isIdentifier(key) || ts.isStringLiteralLike(key)) read(key.text);
        } else if (ts.isStringLiteralLike(node)) {
            read(node.text);
        }
        ts.forEachChild(node, visit);
    };
    visit(source);
}

/** TypeScript wrappers around a value in markup: the value is read, the type is not. */
const TS_VALUE_WRAPPERS = new Set(['TSAsExpression', 'TSSatisfiesExpression', 'TSNonNullExpression', 'TSTypeAssertion', 'TSInstantiationExpression']);

/** The names one Svelte component reads, in its scripts and in its markup. */
function scanSvelte(/** @type {string} */ text, /** @type {string} */ file, /** @type {(name: unknown) => void} */ read) {
    /** @type {any} */
    let ast;
    try {
        ast = parse(text, {modern: true, filename: file});
    } catch (error) {
        throw new CheckBroken(`${file} does not parse: ${error instanceof Error ? error.message.split('\n')[0] : error}`);
    }
    for (const script of [ast.module, ast.instance]) {
        if (!script) continue;
        const open = text.indexOf('>', script.start) + 1;
        scanScript(text.slice(open, text.lastIndexOf('</script', script.end)), file, read);
    }

    const seen = new Set();
    /** @type {(node: any) => void} */
    const visit = (node) => {
        if (!node || typeof node !== 'object') return;
        if (Array.isArray(node)) return node.forEach(visit);
        if (seen.has(node)) return;
        seen.add(node);
        if (typeof node.type === 'string' && node.type.startsWith('TS')) return TS_VALUE_WRAPPERS.has(node.type) ? visit(node.expression) : undefined;
        if (node.type === 'MemberExpression') {
            if (!node.computed) read(node.property.name);
        } else if (node.type === 'AssignmentExpression' && node.operator === '=' && node.left.type === 'MemberExpression') {
            seen.add(node.left);
            visit(node.left.object);
            if (node.left.computed) visit(node.left.property);
        } else if (node.type === 'ObjectPattern') {
            for (const property of node.properties) if (property.type === 'Property') read(property.key.name ?? property.key.value);
        } else if (node.type === 'Literal') {
            read(node.value);
        }
        for (const [key, value] of Object.entries(node)) if (key !== 'parent' && value && typeof value === 'object') visit(value);
    };
    visit(ast.fragment);
}

function sourcesUnder(/** @type {string} */ directory, /** @type {string[]} */ found = []) {
    for (const entry of readdirSync(directory, {withFileTypes: true})) {
        if (entry.name === 'node_modules') continue;
        const path = join(directory, entry.name);
        if (entry.isDirectory()) sourcesUnder(path, found);
        else if (/\.(ts|js|svelte)$/.test(entry.name)) found.push(path);
    }
    return found;
}

/** Each name read under `srcDir`, with the first file (from `srcDir`) that reads it. */
function collectReads(/** @type {string} */ srcDir) {
    /** @type {Map<string, string>} */
    const reads = new Map();
    for (const path of sourcesUnder(srcDir).sort()) {
        const file = relative(srcDir, path).split(sep).join('/');
        if (SKIP.test(file) || TEST.test(`src/${file}`)) continue;
        const read = (/** @type {unknown} */ name) => {
            if (typeof name === 'string' && !reads.has(name)) reads.set(name, file);
        };
        const text = readFileSync(path, 'utf8');
        if (file.endsWith('.svelte')) scanSvelte(text, file, read);
        else scanScript(text, file, read);
    }
    return reads;
}

// --- the list ----------------------------------------------------------------

/** The rows of the list. A malformed one breaks the check: a list nobody can trust says nothing. */
function parseList(/** @type {string} */ text, /** @type {string} */ name) {
    const lines = text.replace(/\n+$/, '').split('\n');
    const broken = (/** @type {number} */ line, /** @type {string} */ why) => new CheckBroken(`${name}:${line}: ${why}`);
    if (lines[0] !== HEADER.join('\t')) throw broken(1, `the first line must be ${HEADER.join('⇥')}`);
    /** @type {Row[]} */
    const rows = [];
    const seen = new Set();
    lines.slice(1).forEach((line, index) => {
        const number = index + 2;
        const columns = line.split('\t');
        if (columns.length !== HEADER.length) throw broken(number, `${columns.length} columns instead of ${HEADER.length} (${HEADER.join('⇥')})`);
        const [source, schema, field, reason] = columns;
        if (source !== 'http' && source !== 'tool') throw broken(number, `source «${source}» is neither http nor tool`);
        if (!reason.trim()) throw broken(number, `${schema}.${field} has no reason`);
        const key = keyOf({source, schema, field});
        if (seen.has(key)) throw broken(number, `${schema}.${field} is listed twice`);
        seen.add(key);
        rows.push({source, schema, field, reason, line: number});
    });
    return rows;
}

// --- the verdict ---------------------------------------------------------------

/** `{ClassName: "path:line"}` for every Python class under `backendDir`, first one wins. */
function pythonClasses(/** @type {string} */ backendDir, /** @type {Map<string, string>} */ found = new Map()) {
    if (!existsSync(backendDir)) return found;
    for (const entry of readdirSync(backendDir, {withFileTypes: true})) {
        const path = join(backendDir, entry.name);
        if (entry.isDirectory()) pythonClasses(path, found);
        else if (entry.name.endsWith('.py'))
            readFileSync(path, 'utf8')
                .split('\n')
                .forEach((line, index) => {
                    const name = /^\s*class\s+(\w+)/.exec(line)?.[1];
                    if (name && !found.has(name)) found.set(name, `${relative(resolve(backendDir, '..'), path).split(sep).join('/')}:${index + 1}`);
                });
    }
    return found;
}

/** The warnings: first the fields with no reader and no row, then the rows that no longer match. */
function compare(/** @type {Map<string, Field>} */ fields, /** @type {Map<string, string>} */ reads, /** @type {Row[]} */ rows, /** @type {Map<string, string>} */ classes) {
    const listed = new Set(rows.map(keyOf));
    const warnings = [];
    for (const [key, entry] of [...fields].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))) {
        if (listed.has(key) || cloudOnly(entry) || reads.has(entry.field)) continue;
        const routes = [...entry.routes].sort();
        const served = routes.slice(0, ROUTES_SHOWN).join(', ') + (routes.length > ROUTES_SHOWN ? ` (+${routes.length - ROUTES_SHOWN} more)` : '');
        warnings.push(`NEW ${entry.source} ${entry.schema}.${entry.field}: no reader and no row. Class: ${classes.get(entry.cls) ?? 'not found'}. Served by: ${served}.`);
    }
    for (const row of rows) {
        const entry = fields.get(keyOf(row));
        const readIn = reads.get(row.field);
        const why = !entry ? 'no response carries it any more' : cloudOnly(entry) ? 'it is served only to the cloud, which needs no row' : readIn ? `it is now read in ${readIn}` : null;
        if (why) warnings.push(`STALE row ${row.source} ${row.schema}.${row.field} (list line ${row.line}): ${why}. Delete the row.`);
    }
    return warnings;
}

function readJson(/** @type {string} */ path) {
    try {
        return JSON.parse(readFileSync(path, 'utf8'));
    } catch (error) {
        throw new CheckBroken(`cannot read ${path}: ${error instanceof Error ? error.message : error}. 👉 Run: ./dev.py api sync`);
    }
}

/**
 * Run the check. `exitCode` is 0 whatever it finds, 1 only when the check itself breaks (`errors` says why).
 *
 * @param {{openapi?: string, toolContracts?: string, srcDir?: string, backendDir?: string, listFile?: string, warningsFile?: string, actionName?: string}} [options]
 */
export function run({
    openapi = join(FRONTEND_DIR, 'src', 'lib', 'api', 'openapi.json'),
    toolContracts = join(FRONTEND_DIR, 'src', 'lib', 'api', 'tool-contracts.openapi.json'),
    srcDir = join(FRONTEND_DIR, 'src'),
    backendDir = join(REPO_DIR, 'backend', 'app'),
    listFile = join(FRONTEND_DIR, 'scripts', 'contract', 'contract-fields.list.tsv'),
    warningsFile,
    actionName = 'contract-fields',
} = {}) {
    try {
        const fields = collectFields(readJson(openapi), readJson(toolContracts));
        if (!existsSync(listFile)) throw new CheckBroken(`the list is missing: ${listFile}`);
        const rows = parseList(readFileSync(listFile, 'utf8'), listFile);
        const warnings = compare(fields, collectReads(srcDir), rows, pythonClasses(backendDir));
        if (warningsFile) writeFileSync(warningsFile, JSON.stringify({action: actionName, warnings}, null, 2) + '\n');
        return {exitCode: 0, warnings, errors: /** @type {string[]} */ ([]), fields: fields.size, rows: rows.length};
    } catch (error) {
        if (!(error instanceof CheckBroken)) throw error;
        return {exitCode: 1, warnings: /** @type {string[]} */ ([]), errors: [error.message], fields: 0, rows: 0};
    }
}

function main(/** @type {string[]} */ args) {
    const option = (/** @type {string} */ name) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
    const result = run({warningsFile: option('--warnings-file'), actionName: option('--action-name')});
    if (result.exitCode !== 0) {
        console.error(`❌ The contract-fields check could not run.\n${result.errors.join('\n')}`);
    } else if (result.warnings.length === 0) {
        console.log(`✅ Contract fields: ${result.fields} response fields, every one read or listed (${result.rows} rows).`);
    } else {
        console.log(`⚠️ Contract fields: ${result.warnings.length} warning(s). They do not fail the run.\n${result.warnings.join('\n')}`);
        console.log('👉 For each: remove the field from the answer, connect it, or keep it with a reason in frontend/scripts/contract/contract-fields.list.tsv');
    }
    process.exitCode = result.exitCode;
}

// Run only as a command: the Vitest file imports the functions.
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
