/**
 * What stops the public demo from being made or published (`scripts/demo/checks.mjs`): an answer the app would refuse, the
 * gallery's snapshot among the answers, a site too heavy.
 */
import {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {z} from 'zod';
import {MOST_BYTES, schemaProblems, snapshotProblems, weightProblems} from '../../../../scripts/demo/checks.mjs';
import {hiddenAssets, withoutAssets} from '../../../../scripts/demo/assets.mjs';
import {shownCurrencies} from '../../../../scripts/demo/currencies.mjs';
import {markedIndexes} from '../../../../scripts/demo/indexes.mjs';
import {asksWeights, weightedSets, weightQuestions} from '../../../../scripts/demo/weights.mjs';
import {isOfHiddenPair, shownPairs} from '../../../../scripts/demo/pairs.mjs';
import {linksText, publishable} from '../../../../scripts/demo/publish.mjs';
import {openSection, readRecording} from '../../../../scripts/demo/recording.mjs';
import type {DemoRequest} from './demoKey';
import {readQuestion} from './demoQuestion';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const FRAME = {recordedOn: '2027-02-11', periods: []};

let folder: string;
beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-site-'))));
afterEach(() => rmSync(folder, {recursive: true, force: true}));

const get = (url: string): DemoRequest => ({method: 'GET', url, body: null});
const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
function recorded(all: Array<[DemoRequest, unknown]>) {
    const section = openSection(folder, {...FRAME, api: 'abc', version: 'v1', database: `${FRAME.recordedOn}T10:00:00`, whole: (ask: DemoRequest) => ask.body});
    for (const [request, answer] of all) section.keep(readQuestion(request, FRAME).pieces[0], answer, 'backend');
    section.close();
    return readRecording([folder]);
}

describe('an answer the app would refuse', () => {
    const endpoints = [
        {method: 'get', path: '/api/v1/assets/:asset_id', response: z.object({id: z.number()})},
        {method: 'get', path: '/api/v1/assets/query', response: z.array(z.number())},
    ];

    it('is named, by its route and the field, never by its value', () => {
        const [problem, ...more] = schemaProblems(recorded([[get('/api/v1/assets/3'), {id: 'secret'}]]), endpoints);
        expect(more).toEqual([]);
        expect(problem).toMatch(/GET \/api\/v1\/assets\/3.*id/);
        expect(problem).not.toContain('secret');
    });

    it('is measured on its own route, the written one before the one with a name in it', () => {
        expect(
            schemaProblems(
                recorded([
                    [get('/api/v1/assets/query'), [1]],
                    [get('/api/v1/assets/3?x=1'), {id: 3}],
                ]),
                endpoints,
            ),
        ).toEqual([]);
    });

    it('is left to the browser where the recording holds only a piece of it', () => {
        expect(schemaProblems(recorded([[get('/api/v1/assets/3'), {}]]), endpoints, ['/api/v1/assets/3'])).toEqual([]);
    });

    it('is not let through because the app has no such route', () => {
        expect(schemaProblems(recorded([[get('/api/v1/other'), {}]]), endpoints)).toEqual([expect.stringMatching(/GET \/api\/v1\/other.*no such route/)]);
    });
});

describe("the gallery's snapshot", () => {
    const money = (amount: string) => ({code: 'EUR', amount});
    const report = (net: string, days: string[]) => ({summary: {net_worth: money(net)}, history: days.map((amount, day) => ({date: `2026-01-0${day + 1}`, nav_value: money(amount)}))});
    const snapshot = report('50000.00', ['49000.123', '49500.456', '50000.00']);
    const REPORT = '/api/v1/portfolio/report';
    const ask = post(REPORT, {broker_ids: [1]});

    it('is found among the reports, moved in time or cut', () => {
        for (const answer of [snapshot, report('1.00', ['49500.456']), report('50000.00', [])]) expect(snapshotProblems(recorded([[ask, answer]]), snapshot)).toHaveLength(1);
    });

    it('is not a report of «Demo», nor one with empty days as the snapshot may have', () => {
        expect(snapshotProblems(recorded([[ask, report('31000.00', ['0', '30500.789'])]]), report('50000.00', ['0', '49000.123']))).toEqual([]);
    });

    it('is found if the real file is ever put there', () => {
        const file = path.join(FRONTEND, 'e2e/dashboard-report.json');
        // The check goes away with the file.
        if (!existsSync(file)) return;
        const real = JSON.parse(readFileSync(file, 'utf8'));
        expect(snapshotProblems(recorded([[ask, {summary: {net_worth: real.summary.net_worth}, history: real.history}]]), real)).toHaveLength(1);
    });
});

describe('the pairs of currencies the demo lists', () => {
    const ROUTES = '/api/v1/fx/providers/routes';
    const rates = (code: string, to: string, days: number, more: object = {}): [DemoRequest, unknown] => [
        post('/api/v1/fx/currencies/convert', [{from_amount: {code, amount: '1'}, to, date_range: {start: 'min', end: FRAME.recordedOn}, ...more}]),
        {results: Array.from({length: days}, () => ({request_index: 0, conversion_date: FRAME.recordedOn})), errors: [], fx_issues: [], samples: [], signal_results: [{signals: [{}]}]},
    ];
    const listed = (...pairs: string[]) => ({items: pairs.map((pair) => ({base: pair.slice(0, 3), quote: pair.slice(4), priority: 1}))});

    it.each([
        ['with a rate, both ways, whichever was asked', 2, ['USD/EUR', 'EUR/USD']],
        ['not without any', 0, []],
    ])('are listed %s', (_case, days, shown) => {
        const recording = recorded([[get(ROUTES), listed('USD/EUR', 'EUR/USD')], rates('EUR', 'USD', days)]);
        expect(shownPairs(recording.answers)?.answer).toEqual(listed(...shown));
    });

    it('stay where nobody asked their rates: the visit of the demo would find it', () => {
        expect(shownPairs(recorded([[get(ROUTES), listed('EUR/USD')]]).answers)?.answer).toEqual(listed('EUR/USD'));
    });

    it('are between the currencies the demo is recorded in: the menus offer what they reach', () => {
        const recording = recorded([[get(ROUTES), listed('EUR/USD', 'AUD/EUR')], rates('EUR', 'USD', 1), rates('AUD', 'EUR', 1)]);
        expect(shownPairs(recording.answers)?.answer).toEqual(listed('EUR/USD'));
    });

    it('are the only ones whose indicators the site keeps, both ways', () => {
        const signals = [{signal_code: 'EMA', instance_id: 'a', params: {}}];
        const pairs = [
            ['EUR', 'USD'],
            ['USD', 'EUR'],
            ['AUD', 'EUR'],
            ['EUR', 'GBP'],
        ];
        // Each one is asked with its rates beside it: two questions, two keys.
        const kept = pairs.flatMap(([code, to]) => readQuestion(rates(code, to, 1, {signals})[0], FRAME).pieces.map(({key}) => key)).filter((key) => !isOfHiddenPair(key));
        const names = (all: string[]) => all.map((key) => `${/"code":"(\w+)"/.exec(key)![1]}>${/"to":"(\w+)"/.exec(key)![1]}`).sort();
        expect(names(kept.filter((key) => key.includes('"signals"')))).toEqual(['EUR>USD', 'USD>EUR']);
        expect(names(kept.filter((key) => !key.includes('"signals"'))), 'the rates stay: the list of the pairs is read from them').toEqual(['AUD>EUR', 'EUR>GBP', 'EUR>USD', 'USD>EUR']);
    });

    it('do not lose one for an indicator, which has no rates of its own', () => {
        const signals = [{signal_code: 'EMA', instance_id: 'a', params: {}}];
        const both = readQuestion(rates('EUR', 'USD', 0, {signals})[0], FRAME).pieces;
        expect(both, 'the series and the indicator').toHaveLength(2);
        const section = openSection(folder, {...FRAME, api: 'abc', version: 'v1', database: `${FRAME.recordedOn}T10:00:00`, whole: (ask: DemoRequest) => ask.body});
        section.keep(readQuestion(get(ROUTES), FRAME).pieces[0], listed('EUR/USD'), 'backend');
        section.keep(both[1], {signals: [{}]}, 'backend');
        section.close();
        expect(shownPairs(readRecording([folder]).answers)?.answer).toEqual(listed('EUR/USD'));
    });

    it('are left alone where the list was not recorded', () => {
        expect(shownPairs(recorded([rates('EUR', 'USD', 1)]).answers)).toBeNull();
    });
});

describe('the assets the demo shows', () => {
    const ASSETS = '/api/v1/assets/query';
    const all = [
        {id: 1, display_name: 'Apple Inc.', currency: 'USD'},
        {id: 2, display_name: 'Korea Tech Stock', currency: 'KRW'},
    ];

    it('are not those without prices that «Demo» never had', () => {
        expect(hiddenAssets(all, {priced: [1], moved: [1]})).toEqual(new Set([2]));
        expect(hiddenAssets(all, {priced: [1, 2], moved: []})).toEqual(new Set());
    });

    it('stop the recording when «Demo» had one that has no prices: it is a fault, and is not hidden', () => {
        expect(() => hiddenAssets(all, {priced: [1], moved: [1, 2]})).toThrow(/Korea Tech Stock.*no prices/);
    });

    it('are the only ones in the lists of the pages and of the planners, and the currencies follow', () => {
        const hidden = new Set([2]);
        expect(withoutAssets(ASSETS, all, hidden)).toEqual([all[0]]);
        const source = {
            assets: [
                {asset_id: 'asset:1', source_asset_id: 1},
                {asset_id: 'asset:2', source_asset_id: 2},
            ],
            brokers: [{broker_id: 2}],
        };
        expect(withoutAssets('/api/v1/portfolio/allocation-source', source, hidden)).toEqual({...source, assets: [source.assets[0]]});
        const currencies = {items: ['EUR', 'KRW', 'USD'].map((code) => ({code}))};
        const recording = recorded([
            [get('/api/v1/utilities/currencies?language=en'), currencies],
            [get(ASSETS), withoutAssets(ASSETS, all, hidden)],
        ]);
        expect(shownCurrencies(recording.answers)[0].answer.items.map(({code}) => code)).toEqual(['EUR', 'USD']);
    });

    it('leave every other answer as it is', () => {
        for (const [url, answer] of [
            ['/api/v1/transactions', all],
            [ASSETS, null],
            [ASSETS, {detail: 'refused'}],
        ] as const)
            expect(withoutAssets(url, answer, new Set([2]))).toBe(answer);
        expect(withoutAssets(ASSETS, all, new Set())).toBe(all);
    });
});

describe('the currencies the demo lists', () => {
    const LANGUAGES = ['en', 'it', 'fr', 'es'];
    const ASSETS = '/api/v1/assets/query';
    const listed = (language: string, ...codes: string[]) => ({items: codes.map((code) => ({code, name: `${code} in ${language}`}))});
    const lists = LANGUAGES.map((language): [DemoRequest, unknown] => [get(`/api/v1/utilities/currencies?language=${language}`), listed(language, 'AUD', 'CHF', 'EUR', 'GBP', 'JPY', 'KRW', 'USD', 'ZAR')]);

    it('are those of the recording and those of its assets, in every language', () => {
        const recording = recorded([
            ...lists,
            [
                get(ASSETS),
                [
                    {id: 1, currency: 'EUR'},
                    {id: 2, currency: 'KRW'},
                    {id: 3, currency: null},
                ],
            ],
        ]);
        const shown = shownCurrencies(recording.answers);
        expect(shown).toHaveLength(LANGUAGES.length);
        for (const [request] of lists) {
            const {key} = readQuestion(request, FRAME).pieces[0];
            expect(shown.find((one) => one.key === key)?.answer, request.url).toEqual(listed(request.url.slice(-2), 'EUR', 'KRW', 'USD'));
        }
    });

    it('stay whole without the recorded assets: a flag would be missing', () => {
        expect(shownCurrencies(recorded(lists).answers)).toEqual([]);
    });
});

describe('the indexes the demo has', () => {
    const asset = (id: number, display_name: string, is_benchmark?: boolean) => ({id, display_name, is_benchmark});

    it('are the assets marked as one, with their names, in the order of the list', () => {
        const recording = recorded([[get('/api/v1/assets/query'), [asset(3, 'Fund', false), asset(9, 'World', true), asset(4, 'Share'), asset(8, 'America', true)]]]);
        expect(markedIndexes(recording.answers)).toEqual([
            {id: 9, name: 'World'},
            {id: 8, name: 'America'},
        ]);
    });

    it('are not said without the recorded assets: every missing curve would pass for one left out', () => {
        expect(markedIndexes(recorded([[get('/api/v1/brokers'), []]]).answers)).toBeUndefined();
    });
});

describe('the weights of today the planners copy', () => {
    const page = {method: 'POST', url: '/api/v1/portfolio/allocation-source', body: {as_of: '2027-02-11', target_currency: 'EUR', requested_sections: ['assets', 'current_distribution'], broker_ids: [3, 1], asset_ids: [9, 4], fx_pairs: []}};
    const prices = {...page, body: {...page.body, requested_sections: ['assets', 'prices']}};

    it('are asked for each set of assets, group of brokers and currency, and nothing else of the question changes', () => {
        const asked = weightQuestions(page, {sets: [[9, 4], [4]], groups: [[3, 1], [1]], currencies: ['EUR', 'USD']});
        expect(asked).toHaveLength(8);
        expect(asked[0]).toEqual(page);
        expect(asked.at(-1)).toEqual({...page, body: {...page.body, asset_ids: [4], broker_ids: [1], target_currency: 'USD'}});
        expect([page, prices].map(({body}) => asksWeights(body))).toEqual([true, false]);
    });

    it('are of the sets the recording has, each once', () => {
        const asked = weightQuestions(page, {sets: [[9, 4], [4]], groups: [[3, 1], [1]], currencies: ['EUR', 'USD']});
        expect(weightedSets(recorded([...asked, prices].map((one) => [one, {}])).answers)).toEqual([[4, 9], [4]]);
    });

    it('are of no set that can be named when none was recorded: every hole would pass for one left out', () => {
        expect(weightedSets(recorded([[get('/api/v1/brokers'), []]]).answers)).toBeUndefined();
    });
});

it('a site over the ceiling is refused, with its weight', () => {
    expect(weightProblems(MOST_BYTES)).toEqual([]);
    expect(weightProblems(MOST_BYTES + 1e6)).toEqual([expect.stringMatching(/151\.0 MB/)]);
});

describe('the publication', () => {
    const FILES = {'200.html': 'app', '404.html': 'app', '.nojekyll': '', 'demo/links.json': '{}', 'demo/manifest.js': '', 'demo/recording.json': JSON.stringify({versions: ['v1.5.0'], missing: []})};
    const site = (files: Partial<typeof FILES>) => {
        mkdirSync(path.join(folder, 'demo'), {recursive: true});
        for (const [name, text] of Object.entries(files)) writeFileSync(path.join(folder, name), text);
        return folder;
    };

    it('takes a whole site', () => {
        expect(() => publishable(site(FILES), 'v1.5.0')).not.toThrow();
    });

    it('stops without the file of the links, the recording or the page every address opens', () => {
        for (const name of ['demo/links.json', 'demo/manifest.js', '404.html'] as const) {
            const {[name]: _left, ...files} = FILES;
            rmSync(folder, {recursive: true, force: true});
            expect(() => publishable(site(files), 'v1.5.0'), name).toThrow(name);
        }
    });

    it('stops on a demo with parts missing, or recorded by another version of the app, and names them', () => {
        const stops = (recording: object) => expect(() => publishable(site({...FILES, 'demo/recording.json': JSON.stringify(recording)}), 'v1.5.0'));
        stops({versions: ['v1.5.0'], missing: ['dashboard USD']}).toThrow(/dashboard USD/);
        stops({versions: ['v1.5.0', 'v1.4.9'], missing: []}).toThrow(/v1\.4\.9/);
        stops({versions: ['v1.4.9'], missing: []}).toThrow(/v1\.4\.9/);
    });

    it('writes only an https address in the file of the links, or none', () => {
        expect(linksText(null)).toBe('{}');
        expect(JSON.parse(linksText('https://app.example.org/'))).toEqual({cloud: 'https://app.example.org/'});
        for (const address of ['http://app.example.org', 'javascript:alert(1)', 'app.example.org', '', 'https://']) expect(() => linksText(address), address).toThrow(/https/);
    });
});
