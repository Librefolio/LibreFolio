/**
 * The generated API client ships without the descriptions of the OpenAPI document; they stay in `openapi.json`.
 *
 * Two steps of `npm run generate-api` make it so: `openapi-zod-client` runs without `--with-description`, so no schema
 * carries `.describe()`, and `scripts/strip-client-descriptions.mjs`, run right after it, removes the `description`
 * properties the generator's template still writes in `makeApi([...])`: of an endpoint, of its `errors[]` entries and of
 * its `parameters[]` entries. It cuts those ranges out of the source and leaves every other byte as it is, so a schema
 * written inside `makeApi`, with a field that is itself called `description`, keeps it.
 *
 * The last describe reads the real client: `generated.ts` is ignored by git and written by `./dev.py api sync`.
 */
import {execFileSync, spawnSync} from 'node:child_process';
import {cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';
import {afterAll, beforeAll, describe, expect, it} from 'vitest';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const GENERATOR = path.join(FRONTEND, 'node_modules', '.bin', 'openapi-zod-client');
const STRIP = path.join(FRONTEND, 'scripts', 'strip-client-descriptions.mjs');

const scratch = realpathSync(mkdtempSync(path.join(tmpdir(), 'lf-client-descriptions-')));
afterAll(() => rmSync(scratch, {recursive: true, force: true}));

/** Loaded per test, through a path the bundler does not analyse: a broken script fails its own cases, not the real client's. */
async function strip(source: string): Promise<string> {
    const module = (await import(/* @vite-ignore */ STRIP)) as {stripEndpointDescriptions: (text: string) => string};
    return module.stripEndpointDescriptions(source);
}

const parse = (source: string) => ts.createSourceFile('generated.ts', source, ts.ScriptTarget.Latest, true);
const syntaxErrors = (source: string) => (ts.transpileModule(source, {reportDiagnostics: true, fileName: 'generated.ts'}).diagnostics ?? []).length;

/** A module as a tree of kinds and leaf texts: blind to blanks, comments and commas. */
function tree(source: string): unknown {
    const file = parse(source);
    const read = (node: ts.Node): unknown => {
        const children: unknown[] = [];
        node.forEachChild((child) => void children.push(read(child)));
        return children.length ? [node.kind, ...children] : [node.kind, node.getText(file)];
    };
    return read(file);
}

const lines = (source: string) => source.split('\n').filter((line) => line.trim() !== '');

/** Whether `part` is `whole` with characters cut out, none added or moved. */
function isCutFrom(part: string, whole: string): boolean {
    let at = 0;
    for (const character of part) {
        at = whole.indexOf(character, at) + 1;
        if (at === 0) return false;
    }
    return true;
}

/** The shape of the generator's output: every place a `description` can be, in and out of `makeApi`. */
const CLIENT = [
    'import { makeApi, Zodios } from "@zodios/core";',
    'import { z } from "zod";',
    '',
    '// description: a comment stays',
    'const Holder = z.object({ description: z.string() }).passthrough();',
    'const META = { description: `not in makeApi` };',
    '',
    'const endpoints = makeApi([',
    '  {',
    '    method: "post",',
    '    path: "/a",',
    '    alias: "a",',
    '    description: `First line, with &#x60;ticks&#x60;.',
    'Second line with ${placeholder}.`,',
    '    requestFormat: "json",',
    '    parameters: [',
    '      {',
    '        name: "body",',
    '        description: `The body.`,',
    '        type: "Body",',
    '        schema: z.object({ description: z.string() }).partial(),',
    '      },',
    '    ],',
    '    response: z.object({ description: z.string() }).passthrough(),',
    '    errors: [',
    '      {',
    '        status: 409,',
    '        description: "Taken.",',
    '        schema: Holder,',
    '      },',
    '      {',
    '        status: 422,',
    "        description: 'Validation Error',",
    '        schema: z.object({ description: z.string() }),',
    '      },',
    '    ],',
    '  },',
    ']);',
    '',
    'export const api = new Zodios(endpoints);',
    '',
].join('\n');

/** `CLIENT` without the four texts of its `makeApi` entries. */
const STRIPPED = CLIENT.replace('    description: `First line, with &#x60;ticks&#x60;.\nSecond line with ${placeholder}.`,\n', '').replace('        description: `The body.`,\n', '').replace('        description: "Taken.",\n', '').replace("        description: 'Validation Error',\n", '');

describe('stripEndpointDescriptions', () => {
    it('removes the description of the endpoint, of its parameters and of its errors, a string or a template', async () => {
        const out = await strip(CLIENT);

        expect(tree(out)).toEqual(tree(STRIPPED));
    });

    it('cuts them out and leaves the rest of the source as it was', async () => {
        const out = await strip(CLIENT);

        expect(isCutFrom(out, CLIENT), 'the output adds or moves characters').toBe(true);
        expect(lines(out)).toEqual(lines(STRIPPED));
        expect(out.startsWith(CLIENT.slice(0, CLIENT.indexOf('makeApi(')))).toBe(true);
        expect(out.endsWith(CLIENT.slice(CLIENT.indexOf(']);')))).toBe(true);
    });

    it('changes nothing the second time', async () => {
        const once = await strip(CLIENT);

        expect(await strip(once)).toBe(once);
    });

    it.each([
        ['an unfinished statement after the call', `${CLIENT}const broken = ;\n`],
        ['a ${ that is no expression in a description', CLIENT.replace('${placeholder}', '${a placeholder}')],
    ])('throws on a source with syntax errors: %s', async (_name, source) => {
        expect(syntaxErrors(source), 'the case is not a syntax error').toBeGreaterThan(0);
        await strip(CLIENT);

        await expect(strip(source)).rejects.toThrow();
    });

    it.each([
        ['no call at all', 'export const a = { description: "x" };\n'],
        ['another function', CLIENT.replace('makeApi([', 'makeEndpoints([')],
        ['a call without an array literal', 'const list = [];\nconst endpoints = makeApi(list);\n'],
    ])('throws when there is no makeApi([...]) call: %s', async (_name, source) => {
        expect(syntaxErrors(source)).toBe(0);
        await strip(CLIENT);

        await expect(strip(source)).rejects.toThrow();
    });
});

describe('a client written with the options of generate-api, then stripped', () => {
    const object = {type: 'object', properties: {description: {type: 'string'}}, required: ['description']};
    const content = (schema: unknown) => ({'application/json': {schema}});
    const document = {
        openapi: '3.0.3',
        info: {title: 't', version: '1'},
        paths: {
            '/a': {
                post: {
                    operationId: 'postA',
                    description: 'TEXT of the endpoint, with `ticks`, "quotes" and ${placeholder}.\nSecond line.',
                    parameters: [{name: 'q', in: 'query', required: false, description: 'TEXT of the parameter.', schema: {type: 'string'}}],
                    requestBody: {description: 'TEXT of the body.', required: true, content: content(object)},
                    responses: {
                        '200': {description: 'ok', content: content({$ref: '#/components/schemas/Outer'})},
                        '404': {description: 'TEXT of an error without content.'},
                        '409': {description: 'TEXT of an error.', content: content(object)},
                    },
                },
            },
        },
        components: {
            schemas: {
                Inner: {type: 'object', description: 'FIELD text of the referred model.', properties: {description: {type: 'string', description: 'FIELD text.'}}, required: ['description']},
                Outer: {type: 'object', properties: {inner: {$ref: '#/components/schemas/Inner'}, description: {type: 'string'}}, required: ['inner']},
            },
        },
    };
    let written = '';

    /** The options `generate-api` gives the generator, its input and output aside. */
    function generatorOptions(): string[] {
        const script: string = JSON.parse(readFileSync(path.join(FRONTEND, 'package.json'), 'utf8')).scripts['generate-api'];
        const command = script.split('&&').find((part) => part.includes('openapi-zod-client'));
        if (!command) throw new Error('generate-api no longer runs openapi-zod-client');
        const tokens = command.trim().split(/\s+/);
        const options = tokens.slice(tokens.findIndex((token) => token.endsWith('openapi-zod-client')) + 1);
        return options.filter((token, index) => token.startsWith('--') && options[index - 1] !== '-o');
    }

    beforeAll(() => {
        const input = path.join(scratch, 'document.json');
        const output = path.join(scratch, 'document.ts');
        writeFileSync(input, JSON.stringify(document));
        execFileSync(GENERATOR, [input, '-o', output, ...generatorOptions()], {stdio: 'pipe'});
        written = readFileSync(output, 'utf8');
    }, 60_000);

    const fields = (source: string) => source.match(/description: z\./g)?.length ?? 0;

    it('keeps no description text in its code, only in the comments of the types', async () => {
        for (const text of ['TEXT of the endpoint', 'TEXT of the body', 'TEXT of an error without content', 'TEXT of an error.', 'FIELD text']) expect(written, 'the generator no longer writes this text').toContain(text);

        const out = await strip(written);
        const code = ts.transpileModule(out, {compilerOptions: {removeComments: true, target: ts.ScriptTarget.Latest}}).outputText;

        expect(syntaxErrors(out)).toBe(0);
        expect(out, 'the comments of the types lost the texts').toContain('FIELD text.');
        expect(code).not.toContain('TEXT');
        expect(code).not.toContain('FIELD');
        expect(code).not.toContain('.describe(');
    });

    it('keeps the fields called description, those of the schemas written inside makeApi too', async () => {
        const insideMakeApi = written.slice(written.indexOf('makeApi('));
        expect(fields(insideMakeApi), 'the generator no longer inlines a schema in makeApi').toBeGreaterThan(0);

        const out = await strip(written);

        expect(fields(out)).toBe(fields(written));
        expect(isCutFrom(out, written)).toBe(true);
    });
});

describe('node scripts/strip-client-descriptions.mjs', () => {
    const run = (script: string, args: string[], cwd: string) => spawnSync(process.execPath, [script, ...args], {cwd, encoding: 'utf8'});

    it('rewrites the file it is given', async () => {
        const file = path.join(scratch, 'given.ts');
        writeFileSync(file, CLIENT);

        const result = run(STRIP, [file], FRONTEND);

        expect(result.status, result.stderr).toBe(0);
        expect(readFileSync(file, 'utf8')).toBe(await strip(CLIENT));
    });

    it('rewrites src/lib/api/generated.ts without an argument', async () => {
        expect(existsSync(STRIP), 'the script exists').toBe(true);
        // A copy of the scripts with its own src/: the default never touches the real client here.
        const copy = path.join(scratch, 'frontend');
        cpSync(path.join(FRONTEND, 'scripts'), path.join(copy, 'scripts'), {recursive: true});
        symlinkSync(path.join(FRONTEND, 'node_modules'), path.join(copy, 'node_modules'), 'dir');
        const file = path.join(copy, 'src', 'lib', 'api', 'generated.ts');
        mkdirSync(path.dirname(file), {recursive: true});
        writeFileSync(file, CLIENT);

        const result = run(path.join(copy, 'scripts', path.basename(STRIP)), [], copy);

        expect(result.status, result.stderr).toBe(0);
        expect(readFileSync(file, 'utf8')).toBe(await strip(CLIENT));
    });

    it('fails and leaves the file alone when there is no makeApi([...]) call', () => {
        expect(existsSync(STRIP), 'the script exists').toBe(true);
        const file = path.join(scratch, 'refused.ts');
        const source = 'export const a = { description: "x" };\n';
        writeFileSync(file, source);

        const result = run(STRIP, [file], FRONTEND);

        expect(result.status).not.toBe(0);
        expect(readFileSync(file, 'utf8')).toBe(source);
    });
});

describe('the real client', () => {
    const REFRESH = 'run ./dev.py api sync';

    it('has no description on any endpoint, parameter or error', async () => {
        const {api} = await import('./generated');
        const endpoints = api.api as unknown as {path: string; method: string; parameters?: object[]; errors?: object[]}[];
        const entries = endpoints.flatMap((endpoint) => [endpoint, ...(endpoint.parameters ?? []), ...(endpoint.errors ?? [])].map((entry) => ({at: `${endpoint.method} ${endpoint.path}`, entry})));
        expect(endpoints.some((endpoint) => endpoint.parameters?.length)).toBe(true);
        expect(endpoints.some((endpoint) => endpoint.errors?.length)).toBe(true);

        const described = entries.filter(({entry}) => 'description' in entry).map(({at}) => at);

        expect({count: described.length, first: described.slice(0, 5)}, REFRESH).toEqual({count: 0, first: []});
    });

    it('has no .describe() on any schema', () => {
        const source = readFileSync(path.join(FRONTEND, 'src', 'lib', 'api', 'generated.ts'), 'utf8');
        expect(source).toContain('makeApi([');
        let describes = 0;
        const visit = (node: ts.Node): void => {
            if (ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression) && node.expression.name.text === 'describe') describes += 1;
            node.forEachChild(visit);
        };

        visit(parse(source));

        expect(describes, REFRESH).toBe(0);
    });
});
