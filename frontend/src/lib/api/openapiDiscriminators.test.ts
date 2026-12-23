/**
 * The members of a discriminated union compile with no list of their names.
 *
 * `openapi-zod-client` writes each member as `const Member: z.ZodType<Member> = …`, and its tag as optional when it has
 * a default: neither is an option `z.discriminatedUnion` accepts. `scripts/fix-openapi-discriminators.mjs` reads the
 * unions from the OpenAPI document and repairs their members. While it kept a list of names, a member left out of it
 * passed `api sync` and only the type check saw it. The generator runs here with the options of `generate-api`.
 */
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {afterAll, describe, expect, it} from 'vitest';
import {fixOpenApiDiscriminators} from '../../../scripts/fix-openapi-discriminators.mjs';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const GENERATOR = path.join(FRONTEND, 'node_modules', '.bin', 'openapi-zod-client');

const scratch = mkdtempSync(path.join(tmpdir(), 'lf-openapi-discriminators-'));
afterAll(() => rmSync(scratch, {recursive: true, force: true}));

const ref = (name: string) => ({$ref: `#/components/schemas/${name}`});
const union = (...names: string[]) => ({oneOf: names.map(ref), discriminator: {propertyName: 'kind', mapping: Object.fromEntries(names.map((name) => [name.toLowerCase(), ref(name).$ref]))}});
const content = (schema: unknown) => ({content: {'application/json': {schema}}});

/** A member as pydantic writes it: its tag carries a default, or is required. The `$ref` makes the generator annotate it. */
const member = (tag: string, {required = false, fallback = true} = {}) => ({
    type: 'object',
    properties: {kind: {type: 'string', enum: [tag], ...(fallback ? {default: tag} : {})}, inner: ref('Inner')},
    required: required ? ['kind', 'inner'] : ['inner'],
});

/** One union in an answer (tags with a default) and one only in a request body (required tags). */
const document = () => ({
    openapi: '3.0.3',
    info: {title: 't', version: '1'},
    paths: {
        '/x': {
            post: {
                operationId: 'postX',
                requestBody: {required: true, ...content(union('Left', 'Right'))},
                responses: {'200': {description: 'ok', ...content(ref('Answer'))}},
            },
        },
    },
    components: {
        schemas: {
            Inner: {type: 'object', properties: {a: {type: 'string'}}, required: ['a']},
            Alpha: member('alpha'),
            Beta: member('beta'),
            Left: member('left', {required: true, fallback: false}),
            Right: member('right', {required: true, fallback: false}),
            Answer: {type: 'object', properties: {answer: union('Alpha', 'Beta')}, required: ['answer']},
        } as Record<string, unknown>,
    },
});

function generate(doc: unknown, name: string): string {
    const script: string = JSON.parse(readFileSync(path.join(FRONTEND, 'package.json'), 'utf8')).scripts['generate-api'];
    const command = script.split('&&').find((part) => part.includes('openapi-zod-client'));
    if (!command) throw new Error('generate-api no longer runs openapi-zod-client');
    const tokens = command.trim().split(/\s+/);
    const options = tokens.slice(tokens.findIndex((token) => token.endsWith('openapi-zod-client')) + 1).filter((token, index, all) => token.startsWith('--') && all[index - 1] !== '-o');
    const input = path.join(scratch, `${name}.json`);
    const output = path.join(scratch, `${name}.ts`);
    writeFileSync(input, JSON.stringify(doc));
    execFileSync(GENERATOR, [input, '-o', output, ...options], {stdio: 'pipe'});
    return readFileSync(output, 'utf8');
}

/** The declaration of one schema, on one line whatever the generator wrapped. */
const declaration = (source: string, name: string) =>
    source
        .slice(source.indexOf(`const ${name}`))
        .split(';')[0]
        .replace(/\s+/g, '');

describe('fixOpenApiDiscriminators', () => {
    it('repairs every member of a union nobody listed', () => {
        const raw = generate(document(), 'unions');
        // The defect, as the generator writes it.
        expect(declaration(raw, 'Alpha')).toContain('constAlpha:z.ZodType<Alpha>=');
        expect(declaration(raw, 'Alpha')).toContain('.optional().default(');

        const fixed = fixOpenApiDiscriminators(raw, document(), []);

        for (const name of ['Alpha', 'Beta']) {
            expect(declaration(fixed, name)).toContain(`const${name}=z.object(`);
            expect(declaration(fixed, name)).toContain(`kind:z.literal("${name.toLowerCase()}"),`);
        }
        // A union a request body alone holds counts too.
        for (const name of ['Left', 'Right']) expect(declaration(fixed, name)).toContain(`const${name}=z.object(`);
        // A schema outside every union keeps what the generator wrote.
        expect(declaration(fixed, 'Inner')).toContain('constInner:z.ZodType<Inner>=');
    });

    it('leaves alone a member of a union the client never declares', () => {
        const doc = document();
        doc.components.schemas.Streamed = union('Alpha', 'Unused');
        doc.components.schemas.Unused = member('unused');

        expect(() => fixOpenApiDiscriminators(generate(document(), 'unused'), doc, [])).not.toThrow();
    });

    it('stops at a member whose tag it cannot make required, naming it', () => {
        const doc = document();
        doc.components.schemas.Beta = member('beta', {fallback: false});

        expect(() => fixOpenApiDiscriminators(generate(doc, 'untagged'), doc, [])).toThrow(/Beta\.kind/);
    });

    it('stops at a member holding only its tag, which the generator writes as partial', () => {
        const doc = document();
        doc.components.schemas.Beta = {type: 'object', properties: {kind: {type: 'string', enum: ['beta'], default: 'beta'}}};

        expect(() => fixOpenApiDiscriminators(generate(doc, 'partial'), doc, [])).toThrow(/Beta\.kind/);
    });

    it('stops at a union of the client with a member nobody repaired, naming it', () => {
        const raw = generate(document(), 'unseen');
        const blind = document();
        blind.paths = {} as ReturnType<typeof document>['paths'];

        expect(() => fixOpenApiDiscriminators(raw, blind, [])).toThrow(/Left\.kind/);
    });

    it('stops at a schema of the hand list that the client no longer declares', () => {
        expect(() => fixOpenApiDiscriminators(generate(document(), 'stale'), document(), ['Gone'])).toThrow(/Gone/);
    });
});
