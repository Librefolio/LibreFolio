/**
 * Makes the discriminated unions of the generated client compile.
 *
 * `openapi-zod-client` writes each member as `const Member: z.ZodType<Member> = …`, which hides the `ZodObject` methods
 * `z.discriminatedUnion` needs, and writes a tag with a default as `.optional().default(…)`, while the union needs a
 * required literal. Both are read from the OpenAPI document: every member of every `discriminator` loses its
 * annotation (TypeScript infers the concrete type, the exported alias stays), and a tag with a default becomes required.
 * A new union, or a new member, needs nothing here.
 *
 * The result is then read back: a `z.discriminatedUnion` of the client with an option that is still annotated or
 * optionally tagged stops `api sync`, naming it.
 */
import {readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';

// Not union members: the exported type writes their points by date as `{}`, the inferred one keeps the fields; an uploaded file
// is a `string` in the exported type and a `File` in the schema, since FastAPI writes `format: binary` beside its media type.
const INFERRED_SCHEMAS = ['RiskTrajectorySubject', 'RiskTrajectoryRatios', 'RiskTrajectoryComparisons', 'RiskTrajectoryPortfolioTrack', 'RiskTrajectoryHolding', 'Body_upload_file_api_v1_uploads_post'];

const escapeRegExp = (/** @type {string} */ value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/**
 * Every member of every discriminated union of the document, with the names of its tags.
 * @param {unknown} document
 * @returns {Map<string, Set<string>>}
 */
function discriminatedMembers(document) {
    const members = new Map();
    const visit = (/** @type {any} */ node) => {
        if (node === null || typeof node !== 'object') return;
        const tag = node.discriminator?.propertyName;
        if (typeof tag === 'string') {
            for (const option of node.oneOf ?? node.anyOf ?? []) {
                const name = option.$ref?.split('/').pop();
                if (name) members.set(name, (members.get(name) ?? new Set()).add(tag));
            }
        }
        Object.values(node).forEach(visit);
    };
    visit(document);
    return members;
}

/**
 * Where `const name …` starts and ends in the source, or null when the client does not declare it.
 * @param {string} source
 * @param {string} name
 * @returns {[number, number] | null}
 */
function declarationSpan(source, name) {
    const head = new RegExp(`^const ${escapeRegExp(name)}\\b`, 'm').exec(source);
    if (!head) return null;
    const next = /^(?:const|type|export) /gm;
    next.lastIndex = head.index + head[0].length;
    return [head.index, next.exec(source)?.index ?? source.length];
}

/**
 * @param {string} source
 * @param {string} name
 */
function inferSchema(source, name) {
    const annotated = `const ${name}: z.ZodType<${name}> =`;
    const count = source.split(annotated).length - 1;
    if (count !== 1) throw new Error(`Expected one annotated declaration for ${name}, found ${count}`);
    return source.replace(annotated, `const ${name} =`);
}

/**
 * `tag: z.literal('v').optional().default('v')` → `tag: z.literal("v")`, inside the declaration of one schema.
 * @param {string} source
 * @param {string} name
 * @param {string} tag
 * @param {string} value
 */
function requireTag(source, name, tag, value) {
    const quote = `['"]`;
    const literal = escapeRegExp(value);
    const optional = new RegExp(`\\b${escapeRegExp(tag)}: z\\.literal\\(${quote}${literal}${quote}\\)\\.optional\\(\\)\\.default\\(${quote}${literal}${quote}\\)`, 'g');
    const span = declarationSpan(source, name);
    if (!span) throw new Error(`Expected a generated declaration for ${name}`);
    const [start, end] = span;
    const declaration = source.slice(start, end);
    const count = (declaration.match(optional) ?? []).length;
    if (count !== 1) throw new Error(`Expected one optional generated discriminator for ${name}.${tag}, found ${count}`);
    return source.slice(0, start) + declaration.replace(optional, () => `${tag}: z.literal("${value}")`) + source.slice(end);
}

/**
 * The calls of a chain such as `z.object({…}).passthrough()`, down to the first one on `z` itself.
 * @param {ts.Expression | undefined} expression
 */
function chainOf(expression) {
    const calls = [];
    let node = expression;
    while (node && ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression)) {
        calls.push({method: node.expression.name.text, call: node});
        node = node.expression.expression;
    }
    return calls;
}

/**
 * Every option of every `z.discriminatedUnion` of the client must be a bare object with a required tag.
 * @param {string} source
 */
function assertUnionsHold(source) {
    const file = ts.createSourceFile('generated.ts', source, ts.ScriptTarget.Latest, true);
    const declarations = new Map();
    const unions = /** @type {ts.CallExpression[]} */ ([]);
    const visit = (/** @type {ts.Node} */ node) => {
        if (ts.isVariableDeclaration(node) && ts.isIdentifier(node.name)) declarations.set(node.name.text, node);
        if (ts.isCallExpression(node) && node.expression.getText(file) === 'z.discriminatedUnion') unions.push(node);
        ts.forEachChild(node, visit);
    };
    visit(file);

    for (const union of unions) {
        const [tag, options] = union.arguments;
        const tagName = ts.isStringLiteralLike(tag) ? tag.text : tag.getText(file);
        for (const option of options && ts.isArrayLiteralExpression(options) ? options.elements : []) {
            if (!ts.isIdentifier(option)) continue;
            const name = option.text;
            const declaration = declarations.get(name);
            const refuse = (/** @type {string} */ why) => new Error(`${name}.${tagName}: an option of z.discriminatedUnion ${why} (scripts/fix-openapi-discriminators.mjs)`);
            if (!declaration || declaration.type) throw refuse(declaration ? 'keeps its type annotation' : 'is not declared');
            const chain = chainOf(declaration.initializer);
            // With no required field at all the generator writes `.partial()`, which makes the tag optional again.
            if (chain.some((entry) => entry.method === 'partial')) throw refuse('is partial');
            const object = chain.find((entry) => entry.method === 'object')?.call.arguments[0];
            const properties = object && ts.isObjectLiteralExpression(object) ? object.properties.filter(ts.isPropertyAssignment) : [];
            const property = properties.find((entry) => (ts.isIdentifier(entry.name) || ts.isStringLiteral(entry.name)) && entry.name.text === tagName);
            if (!property) throw refuse('has no such tag');
            if (chainOf(property.initializer).some((entry) => ['optional', 'default', 'nullable', 'nullish'].includes(entry.method))) throw refuse('keeps an optional tag');
        }
    }
}

/**
 * @param {string} source the client as `openapi-zod-client` wrote it
 * @param {any} document the OpenAPI document it was written from
 * @param {string[]} [inferred] schemas outside every union whose type is inferred too
 * @returns {string}
 */
export function fixOpenApiDiscriminators(source, document, inferred = INFERRED_SCHEMAS) {
    for (const [name, tags] of discriminatedMembers(document)) {
        // The client declares only the schemas an endpoint uses: the events of a stream are not in it.
        if (!declarationSpan(source, name)) continue;
        const annotated = `const ${name}: z.ZodType<${name}> =`;
        if (source.includes(annotated)) source = inferSchema(source, name);
        const schema = document.components?.schemas?.[name];
        for (const tag of tags) {
            const fallback = schema?.properties?.[tag]?.default;
            if (fallback !== undefined && !schema.required?.includes(tag)) source = requireTag(source, name, tag, fallback);
        }
    }
    for (const name of inferred) source = inferSchema(source, name);
    assertUnionsHold(source);
    return source;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
    const api = (/** @type {string} */ file) => new URL(`../src/lib/api/${file}`, import.meta.url);
    const [client, document] = await Promise.all([readFile(api('generated.ts'), 'utf8'), readFile(api('openapi.json'), 'utf8')]);
    await writeFile(api('generated.ts'), fixOpenApiDiscriminators(client, JSON.parse(document)));
}
