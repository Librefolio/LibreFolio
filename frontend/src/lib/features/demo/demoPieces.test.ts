/** What the answers of the demo share: split when the site is written (`scripts/demo/pieces.mjs`), joined by the app. */
import {mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {writeAnswers} from '../../../../scripts/demo/pieces.mjs';
import {createDemoBackend} from './demoBackend';
import {readQuestion} from './demoQuestion';

const DAY = '2027-02-11';
const long = (seed: string) => Array.from({length: 400}, (_one, index) => ({date: `day ${index}`, value: `${seed}${index}`}));
const HISTORY = long('a');
/** Two answers alike but for a few rows, one with a part of its own, a short one. */
const ANSWERS: Record<string, unknown> = {
    '/api/v1/brokers': {holdings: ['by broker'], history: HISTORY, items: [{output: {points: long('b')}}, {output: null}], last: 1},
    '/api/v1/fx/providers': {holdings: ['summed'], history: HISTORY, items: [{output: null}, {output: {points: long('b')}}]},
    '/api/v1/assets/query': [{history: long('c')}],
    '/api/v1/system/info': {version: '1'},
};

let folder: string;
beforeEach(() => {
    folder = mkdtempSync(path.join(tmpdir(), 'lf-pieces-'));
    mkdirSync(path.join(folder, 'recorded'));
    mkdirSync(path.join(folder, 'site'));
});
afterEach(() => rmSync(folder, {recursive: true, force: true}));

function written() {
    const files = Object.keys(ANSWERS).map((url, index) => {
        const file = path.join(folder, 'recorded', `${index}.json.gz`);
        writeFileSync(file, gzipSync(JSON.stringify(ANSWERS[url])));
        return [url, file] as const;
    });
    const names = writeAnswers(
        files.map(([, file]) => file),
        path.join(folder, 'site'),
    ) as Map<string, string>;
    return Object.fromEntries(files.map(([url, file]) => [url, names.get(file)!]));
}

describe('what two answers have in common', () => {
    it('is one file, and what is only of one stays in it', () => {
        const names = written();
        expect(Object.values(names)).toEqual(['0.split.json.gz', '1.split.json.gz', '2.json.gz', '3.json.gz']);
        // The history, and the output that stands at another place in each.
        expect(readdirSync(path.join(folder, 'site'))).toHaveLength(4 + 2);
    });

    it('is put back by the app: each answer is the recorded one to the byte, however often it is read', async () => {
        const names = written();
        const frame = {recordedOn: DAY, periods: []};
        const asked: string[] = [];
        const {fetch} = createDemoBackend({
            manifest: {...frame, answers: Object.fromEntries(Object.entries(names).map(([url, name]) => [readQuestion({method: 'GET', url, body: null}, frame).pieces[0].key, name]))},
            visitorToday: DAY,
            origin: 'https://demo.example',
            nativeFetch: (async (url: string) => (asked.push(url), new Response(readFileSync(path.join(folder, 'site', url))))) as never,
            filesPath: '',
        });
        for (const _time of [1, 2]) for (const [url, answer] of Object.entries(ANSWERS)) expect(await (await fetch(url)).text(), url).toBe(JSON.stringify(answer));
        expect(new Set(asked).size, 'each file is read once').toBe(asked.length);
    });
});
