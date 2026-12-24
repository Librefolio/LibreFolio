/**
 * The contract-fields check (CF-12): a warning, never a red.
 *
 * `scripts/contract/contract-fields.mjs` lists the response fields of the API and of the Tool contracts that nothing in
 * `frontend/src` reads by name. It exits 0 whatever it finds, and not 0 only when the check itself breaks. Each test
 * builds its own small tree in a temporary directory: two schema files, a few sources and a list.
 */
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join} from 'node:path';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {run} from '../scripts/contract/contract-fields.mjs';

const HEADER = 'source\tschema\tfield\treason';

const ref = (name: string) => ({$ref: `#/components/schemas/${name}`});
const answer = (name: string) => ({responses: {'200': {content: {'application/json': {schema: ref(name)}}}}});
const object = (...fields: string[]) => ({type: 'object', properties: Object.fromEntries(fields.map((field) => [field, {type: 'string'}]))});

const OPENAPI = {
    paths: {
        '/api/v1/things': {get: answer('ThingOut'), post: {requestBody: {content: {'application/json': {schema: ref('ThingIn')}}}, ...answer('ThingOut')}},
        '/api/v1/panel/status': {get: answer('PanelOut')},
    },
    components: {
        schemas: {
            ThingOut: object('in_script', 'in_markup', 'by_key', 'destructured', 'named', 'dead', 'only_test', 'only_type', 'only_written'),
            ThingIn: object('request_only'),
            PanelOut: object('panel_only'),
            NoRouteOut: object('unreached'),
        },
    },
};

const TOOLS = {
    components: {schemas: {DemoInput: object('tool_request'), DemoOutput: object('tool_dead')}},
    'x-librefolio-tools': {tools: [{toolCode: 'demo', input: '#/components/schemas/DemoInput', output: '#/components/schemas/DemoOutput'}]},
};

/** Every field of ThingOut and of the Tool is listed or read, except `dead`, `only_test`, `only_type`, `only_written` and `tool_dead`. */
const SOURCES: Record<string, string> = {
    'lib/read.ts': `
        const {destructured} = answer;
        export const a = answer.in_script;
        export const b = answer['by_key'];
        export const columns = ['named'];
        export const body = {only_written: 1};
        answer.only_written = 2;
    `,
    'lib/types.ts': `
        export interface Thing { only_type: string; 'only_type': string }
        export type Key = Pick<Thing, 'only_type'> | 'only_type';
    `,
    'lib/read.test.ts': `expect(answer.only_test).toBe(1);`,
    'lib/View.svelte': `<script lang="ts">let {answer}: {answer: {only_type: string}} = $props();</script>\n<p>{answer.in_markup}</p>`,
};

const UNREAD = [
    ['http', 'ThingOut', 'dead'],
    ['http', 'ThingOut', 'only_test'],
    ['http', 'ThingOut', 'only_type'],
    ['http', 'ThingOut', 'only_written'],
    ['tool', 'demo.Output', 'tool_dead'],
] as const;

let root: string;

function write(path: string, text: string) {
    mkdirSync(dirname(join(root, path)), {recursive: true});
    writeFileSync(join(root, path), text);
}

function writeList(...rows: string[]) {
    write('list.tsv', [HEADER, ...rows].join('\n') + '\n');
}

const rowsFor = (entries: ReadonlyArray<readonly [string, string, string]>, reason = 'kept: a test') => entries.map((entry) => [...entry, reason].join('\t'));

function check() {
    return run({
        openapi: join(root, 'openapi.json'),
        toolContracts: join(root, 'tools.json'),
        srcDir: join(root, 'src'),
        backendDir: join(root, 'backend'),
        listFile: join(root, 'list.tsv'),
        warningsFile: join(root, 'warnings.json'),
        actionName: 'Contract Fields Check',
    });
}

beforeEach(() => {
    root = mkdtempSync(join(tmpdir(), 'contract-fields-'));
    write('openapi.json', JSON.stringify(OPENAPI));
    write('tools.json', JSON.stringify(TOOLS));
    write('backend/schemas/things.py', 'class ThingOut(BaseModel):\n    dead: str\n');
    for (const [path, text] of Object.entries(SOURCES)) write(join('src', path), text);
    writeList(...rowsFor(UNREAD));
});

afterEach(() => rmSync(root, {recursive: true, force: true}));

describe('what counts as a reader', () => {
    it('is quiet when every field without a reader has a row', () => {
        expect(check()).toMatchObject({exitCode: 0, warnings: [], errors: []});
    });

    it('takes a member access, a key, a destructuring, a string and markup as a read; not a type, a write or a test', () => {
        writeList();
        const {exitCode, warnings} = check();

        expect(exitCode).toBe(0);
        const named = warnings.map((warning) => warning.match(/^NEW (\S+) (\S+)\.(\w+)/)?.slice(1));
        expect(named).toEqual(UNREAD.map((entry) => [...entry]));
    });

    it('leaves out the cloud routes, request-only fields and schemas no route reaches', () => {
        writeList();

        expect(check().warnings.join('\n')).not.toMatch(/panel_only|request_only|tool_request|unreached/);
    });
});

describe('the two kinds of warning', () => {
    it('names the schema, the field, the Python class and the routes of a new field', () => {
        writeList(...rowsFor(UNREAD.slice(1)));
        const {exitCode, warnings} = check();

        expect(exitCode).toBe(0);
        expect(warnings).toHaveLength(1);
        expect(warnings[0]).toContain('NEW http ThingOut.dead');
        expect(warnings[0]).toContain('schemas/things.py:1');
        expect(warnings[0]).toContain('GET /api/v1/things');
    });

    it('finds the Python class of a generic schema and of a module-qualified one', () => {
        const names = ['Page_Union_str__NoneType__', 'backend__app__schemas__things__Twin'];
        const paths = Object.fromEntries(names.map((name, index) => [`/api/v1/generic${index}`, {get: answer(name)}]));
        write('openapi.json', JSON.stringify({paths, components: {schemas: Object.fromEntries(names.map((name) => [name, object('dead_too')]))}}));
        write('backend/schemas/things.py', 'class Page(BaseModel):\n    pass\n\nclass Twin(BaseModel):\n    pass\n');
        writeList();
        const {warnings} = check();

        expect(warnings.find((warning) => warning.includes('Page_Union'))).toContain('schemas/things.py:1');
        expect(warnings.find((warning) => warning.includes('Twin'))).toContain('schemas/things.py:4');
    });

    it('accepts «needed later: …» as a reason', () => {
        writeList(...rowsFor(UNREAD, 'needed later: the next screen'));

        expect(check().warnings).toEqual([]);
    });

    it.each([
        ['is read now', 'http\tThingOut\tin_script\told reason', /read in .*read\.ts/],
        ['left the answer', 'http\tThingOut\tgone\told reason', /no response carries it/],
        ['is served only to the cloud', 'http\tPanelOut\tpanel_only\told reason', /cloud/],
    ])('calls stale a row whose field %s', (_why, row, reason) => {
        writeList(...rowsFor(UNREAD), row);
        const {exitCode, warnings} = check();

        expect(exitCode).toBe(0);
        expect(warnings).toHaveLength(1);
        expect(warnings[0]).toMatch(/^STALE row /);
        expect(warnings[0]).toMatch(reason);
    });

    it('writes the warnings and the name of the action for the run summary', () => {
        writeList(...rowsFor(UNREAD.slice(1)));
        const {warnings} = check();

        expect(JSON.parse(readFileSync(join(root, 'warnings.json'), 'utf8'))).toEqual({action: 'Contract Fields Check', warnings});
    });
});

describe('the check itself breaks', () => {
    it.each(['openapi.json', 'tools.json'])('exits non-zero and names the command when %s is missing', (name) => {
        rmSync(join(root, name));
        const {exitCode, errors} = check();

        expect(exitCode).not.toBe(0);
        expect(errors.join('\n')).toContain(name);
        expect(errors.join('\n')).toContain('./dev.py api sync');
    });

    it.each([
        ['a row without a reason', 'http\tThingOut\tdead\t '],
        ['a column too many', 'http\tThingOut\tdead\treason\textra'],
        ['an unknown source', 'rest\tThingOut\tdead\treason'],
        ['the same row twice', 'http\tThingOut\tonly_test\treason'],
    ])('exits non-zero on %s', (_why, row) => {
        writeList(...rowsFor(UNREAD), row);
        const {exitCode, errors} = check();

        expect(exitCode).not.toBe(0);
        expect(errors.join('\n')).toContain('list.tsv:7');
    });

    it.each([
        ['lib/broken.ts', 'export const = ;'],
        ['lib/Broken.svelte', '<p>{#if}</p>'],
    ])('exits non-zero on a source it cannot parse (%s)', (path, text) => {
        write(join('src', path), text);
        const {exitCode, errors} = check();

        expect(exitCode).not.toBe(0);
        expect(errors.join('\n')).toContain(path.split('/')[1]);
    });
});
