/**
 * Z-37: a `${` in the description of an endpoint must not break `generated.ts`.
 *
 * `openapi-zod-client` writes the description of an operation, of a non-2xx response and of a request body into a
 * template literal. Handlebars escapes the backticks there, not `${`: one that is no expression is a syntax error, and
 * `api sync` stops at the strip step (`scripts/strip-client-descriptions.mjs`, which removes those texts afterwards).
 * `scripts/sanitize-openapi-descriptions.mjs` rewrites the descriptions of the exported OpenAPI document before the
 * generator reads it (`npm run generate-api`), so no docstring has to be written around the generator.
 *
 * The description of a referred model, which `--with-description` wrote into a template literal too, reaches no code
 * since `generate-api` runs the generator without it. The generator runs here with the options of `generate-api`.
 */
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';
import {afterAll, describe, expect, it} from 'vitest';
import {neutralizeDescription, neutralizeOpenApiDescriptions} from '../../../scripts/sanitize-openapi-descriptions.mjs';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const GENERATOR = path.join(FRONTEND, 'node_modules', '.bin', 'openapi-zod-client');

const document = () => ({
    openapi: '3.0.3',
    info: {title: 't', version: '1'},
    paths: {
        '/x': {
            get: {operationId: 'getX', description: 'Reads `x` of ${a placeholder}.\nSecond line.', responses: {'200': {description: 'ok', content: {'application/json': {schema: {$ref: '#/components/schemas/Outer'}}}}}},
        },
    },
    components: {
        schemas: {
            Inner: {type: 'object', description: 'A model with `backticks` and ${a_placeholder} inside\nand a second line.', properties: {a: {type: 'string', description: 'A `field`'}}, required: ['a']},
            Outer: {type: 'object', properties: {inner: {$ref: '#/components/schemas/Inner'}}, required: ['inner']},
        },
    },
});

const scratch = mkdtempSync(path.join(tmpdir(), 'lf-openapi-descriptions-'));
afterAll(() => rmSync(scratch, {recursive: true, force: true}));

/** The options `generate-api` gives the generator, its input and output aside. */
function generatorOptions(): string[] {
    const script: string = JSON.parse(readFileSync(path.join(FRONTEND, 'package.json'), 'utf8')).scripts['generate-api'];
    const command = script.split('&&').find((part) => part.includes('openapi-zod-client'));
    if (!command) throw new Error('generate-api no longer runs openapi-zod-client');
    const tokens = command.trim().split(/\s+/);
    const options = tokens.slice(tokens.findIndex((token) => token.endsWith('openapi-zod-client')) + 1);
    return options.filter((token, index) => token.startsWith('--') && options[index - 1] !== '-o');
}

function generate(doc: unknown, name: string): string {
    const input = path.join(scratch, `${name}.json`);
    const output = path.join(scratch, `${name}.ts`);
    writeFileSync(input, JSON.stringify(doc));
    execFileSync(GENERATOR, [input, '-o', output, ...generatorOptions()], {stdio: 'pipe'});
    return readFileSync(output, 'utf8');
}

const syntaxErrors = (source: string) => (ts.transpileModule(source, {reportDiagnostics: true, fileName: 'generated.ts'}).diagnostics ?? []).length;

describe('neutralizeDescription', () => {
    it('turns a backtick into an apostrophe and defuses ${', () => {
        expect(neutralizeDescription('a `b` c ${d}')).toBe("a 'b' c $ {d}");
    });

    it('leaves a description without them as it is', () => {
        expect(neutralizeDescription('Plain text.\nSecond line.')).toBe('Plain text.\nSecond line.');
    });
});

describe('neutralizeOpenApiDescriptions', () => {
    it('rewrites the description of every schema and property, and nothing else', () => {
        const doc = document();
        const changed = neutralizeOpenApiDescriptions(doc);

        expect(changed).toBe(3);
        expect(doc.paths['/x'].get.description).toBe("Reads 'x' of $ {a placeholder}.\nSecond line.");
        expect(doc.components.schemas.Inner.description).not.toContain('`');
        expect(doc.components.schemas.Inner.properties.a.description).toBe("A 'field'");
        expect(doc.components.schemas.Inner.required).toEqual(['a']);
    });

    it('does not touch a property that is itself called description', () => {
        const doc = {components: {schemas: {M: {type: 'object', properties: {description: {type: 'string', description: 'The `text`'}}}}}};
        neutralizeOpenApiDescriptions(doc);

        expect(doc.components.schemas.M.properties.description.type).toBe('string');
        expect(doc.components.schemas.M.properties.description.description).toBe("The 'text'");
    });
});

describe('the generated client', () => {
    it('is not valid TypeScript when an endpoint description keeps a ${ that is no expression (the defect)', () => {
        expect(syntaxErrors(generate(document(), 'raw'))).toBeGreaterThan(0);
    });

    it('is valid once the descriptions are neutralized, and keeps the text', () => {
        const doc = document();
        neutralizeOpenApiDescriptions(doc);
        const source = generate(doc, 'clean');

        expect(syntaxErrors(source)).toBe(0);
        expect(source).toContain('$ {a placeholder}');
    });

    it('writes no description of a referred model in its code, so its backticks need no neutralizing', () => {
        const doc = document();
        doc.paths['/x'].get.description = 'Reads x.';
        const source = generate(doc, 'referred');

        expect(syntaxErrors(source)).toBe(0);
        expect(source).not.toContain('.describe(');
        expect(source).not.toContain('backticks');
    });
});
