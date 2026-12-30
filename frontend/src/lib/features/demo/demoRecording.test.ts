/**
 * What may enter the recording of the public demo (`scripts/demo/recording.mjs`), and what the site is made of
 * (`scripts/demo/site.mjs`). Each refusal here stops the recording: a wrong answer in a file is one no visitor would
 * notice.
 */
import {existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';
import {build} from 'esbuild';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {apiFingerprint, isRecorded, openSection, readRecording} from '../../../../scripts/demo/recording.mjs';
import {DEMO_PREFIX, prepareDemoSite} from '../../../../scripts/demo/build.mjs';
import {CATEGORIES, CURRENCIES, groupsIn, LEFT_OUT, NOT_IN_THE_DEMO, oldParts, partFolder, PARTS, partsOnDisk, PERIODS, pickParts, PORTFOLIO_PERIODS, recordedCurrencies} from '../../../../scripts/demo/parts.mjs';
import {writeSite} from '../../../../scripts/demo/site.mjs';
import type {DemoManifest} from './demoBackend';
import type {DemoRequest} from './demoKey';
import {PLANNER_SOURCE, wholeSourceBody} from './demoParts';
import {POSITIONS, readQuestion, wholeBody} from './demoQuestion';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const DAY = '2027-02-11';
const RECORDED = [{name: '1M', start: '2027-01-11'}];
const HEAD = {recordedOn: DAY, periods: RECORDED, api: 'abc', version: 'v1.5.0', database: `${DAY}T10:00:00`};
const BROKERS = [7, 8, 9];
const PAIRS = ['EUR/USD', 'EUR/GBP'];
const HELD = [
    {asset_id: 3, broker_id: 7},
    {asset_id: 3, broker_id: 8},
    {asset_id: 4, broker_id: 9},
];
const whole = (ask: DemoRequest) => wholeBody(ask, {brokers: BROKERS, pairs: PAIRS, benchmarks: [3], positions: HELD});

const get = (url: string): DemoRequest => ({method: 'GET', url, body: null});
const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
const pieceOf = (request: DemoRequest) => readQuestion(request, {recordedOn: DAY, periods: RECORDED}).pieces[0];

let folder: string;
beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-recording-'))));
afterEach(() => rmSync(folder, {recursive: true, force: true}));

const section = (name = 'pages') => openSection(path.join(folder, name), {...HEAD, whole});
/** Every text the section wrote, opened. */
const written = (name = 'pages') =>
    readdirSync(path.join(folder, name))
        .filter((file) => file.endsWith('.gz'))
        .map((file) => gunzipSync(readFileSync(path.join(folder, name, file))).toString('utf8'));

describe('an answer enters the recording', () => {
    it('without logos, test names and suppliers: they never reach a file', () => {
        const one = section();
        one.keep(pieceOf(get('/api/v1/brokers')), {items: [{name: 'Hidden Admin Broker', icon_url: 'https://bank.example.org/logo.png', portal_icon_url: '/api/v1/icons/x', allow_cash_overdraft: false, description: 'x'}], source: 'yfinance'}, 'backend');
        one.close();
        const [text] = written();
        expect(JSON.parse(text)).toEqual({items: [{name: 'Personal Account', icon_url: null, portal_icon_url: null, allow_cash_overdraft: false, description: 'x'}], source: 'Simulated'});
    });

    it('or stops everything, when something of a test is still there', () => {
        const one = section();
        expect(() => one.keep(pieceOf(get('/api/v1/brokers')), {items: [{comment: 'see https://bank.example.org/page'}]}, 'backend')).toThrow(/bank\.example\.org/);
        expect(written()).toEqual([]);
    });

    it('never for a question that carries a value the demo rewrites: nobody would find it', () => {
        const one = section();
        expect(() => one.keep(pieceOf(post('/api/v1/portfolio/report', {source: 'yfinance'})), {}, 'backend')).toThrow(/rewrites/);
        expect(() => one.keep(pieceOf(get('/api/v1/assets/query?search=Test KRW Stock')), [], 'backend')).toThrow(/rewrites/);
    });

    it('only from the real backend, the catalogue of the rate suppliers apart', () => {
        const one = section();
        expect(() => one.keep(pieceOf(get('/api/v1/brokers')), {}, 'offline')).toThrow(/real backend/);
        expect(() => one.keep(pieceOf(get('/api/v1/brokers')), {}, undefined as never)).toThrow(/real backend/);
        expect(() => one.keep(pieceOf(get('/api/v1/fx/providers')), [], 'offline')).not.toThrow();
    });

    it('of the administration only from who answers it: refused to «Demo», and for real it speaks of the computer', () => {
        const one = section();
        const users = pieceOf(get('/api/v1/users'));
        const caches = pieceOf(get('/api/v1/settings/cache/status'));
        for (const from of ['backend', 'offline', 'admin'] as const) expect(() => one.keep(users, {items: []}, from), from).toThrow(/«written»/);
        for (const from of ['backend', 'offline', 'written'] as const) expect(() => one.keep(caches, {items: []}, from), from).toThrow(/«admin»/);
        for (const url of ['/api/v1/backup/restore/status', '/api/v1/backup/instance/jobs/1']) for (const from of ['backend', 'written', 'admin'] as const) expect(() => one.keep(pieceOf(get(url)), {}, from), url).toThrow(/administration/);
        // What depends on the role: an administrator would be given the brokers of the others.
        for (const url of ['/api/v1/brokers', '/api/v1/uploads', '/api/v1/brokers/import/files']) for (const from of ['written', 'admin'] as const) expect(() => one.keep(pieceOf(get(url)), {}, from), url).toThrow(/real backend/);
        expect(written()).toEqual([]);
        one.keep(users, {items: []}, 'written');
        one.keep(caches, {items: []}, 'admin');
        expect(() => one.refuse(pieceOf(get('/api/v1/settings/global/password-login')), {status: 404, body: {detail: 'x'}}, 'backend')).toThrow(/«admin»/);
    });

    it('with the plugins as they are installed: a setting of this computer stops it', () => {
        const field = {key: 'api_key', secret: true, default: null, value: null, is_set: false, source: 'none', locked: false, env_variable: null, updated_at: null};
        const plugins = pieceOf(get('/api/v1/settings/plugins'));
        const one = section();
        expect(() => one.keep(plugins, {plugins: [{plugin_code: 'ecb', fields: [{...field, source: 'db', is_set: true}]}]}, 'admin')).toThrow(/ecb\.api_key: a value is saved/);
        expect(written()).toEqual([]);
        expect(() => one.keep(plugins, {plugins: [{plugin_code: 'ecb', fields: [field]}]}, 'admin')).not.toThrow();
    });

    it('only as data: a file the page loaded is not an answer', () => {
        expect(() => section().keep(pieceOf(get('/api/v1/uploads/file/1')), '\ufffdPNG', 'backend')).toThrow(/not data/);
    });

    it('once: a second answer to the same question must be the same', () => {
        const one = section();
        const piece = pieceOf(get('/api/v1/brokers'));
        one.keep(piece, {items: [1]}, 'backend');
        expect(() => one.keep(piece, {items: [1]}, 'backend')).not.toThrow();
        expect(() => one.keep(piece, {items: [2]}, 'backend')).toThrow(/twice/);
    });
});

describe('what the planners copy', () => {
    const page = {broker_ids: [7], asset_ids: [3], fx_pairs: ['EUR/USD'], requested_sections: ['assets', 'prices'], as_of: DAY, target_currency: 'EUR'};

    it("is refused when the question is the page's own: a part would stand for the whole", () => {
        const one = section();
        expect(() => one.keep(pieceOf(post(PLANNER_SOURCE, page)), {}, 'backend')).toThrow(/whole/);
        for (const partial of [wholeSourceBody(page, [7, 8], PAIRS), wholeSourceBody(page, BROKERS, ['EUR/USD']), {...wholeSourceBody(page, BROKERS, PAIRS), asset_ids: [3]}]) {
            expect(() => one.keep(pieceOf(post(PLANNER_SOURCE, partial)), {}, 'backend')).toThrow(/whole/);
        }
    });

    it('is kept whole, under the name the page looks for', () => {
        const one = section();
        one.keep(pieceOf(post(PLANNER_SOURCE, wholeSourceBody(page, BROKERS, PAIRS))), {assets: []}, 'backend');
        one.close();
        expect(Object.keys(readRecording([path.join(folder, 'pages')]).answers)).toEqual([pieceOf(post(PLANNER_SOURCE, page)).key]);
    });

    it("the weights of today are the page's own question", () => {
        const one = section();
        expect(() => one.keep(pieceOf(post(PLANNER_SOURCE, {...page, requested_sections: ['current_distribution']})), {}, 'backend')).not.toThrow();
    });
});

describe('the positions', () => {
    const page = {broker_ids: [7, 8], date_range: {start: '2027-01-11', end: DAY}, target_currency: 'EUR', positions: [{asset_id: 3, broker_id: 7}]};

    it('are recorded whole, also the ones the visit never ticked: by broker and summed, of the brokers chosen only', () => {
        expect(whole(post(POSITIONS, page))).toEqual({
            ...page,
            positions: [
                {asset_id: 3, broker_id: 7},
                {asset_id: 3, broker_id: 8},
                {asset_id: 3, broker_id: null},
            ],
        });
        expect(() => section().keep(pieceOf(post(POSITIONS, page)), {}, 'backend')).toThrow(/whole/);
    });
});

describe('the sections of a recording', () => {
    const record = (name: string, url: string, head = {}) => {
        const one = openSection(path.join(folder, name), {...HEAD, whole, ...head});
        one.keep(pieceOf(get(url)), {url}, 'backend');
        one.close();
    };
    const both = () => readRecording(['pages', 'plans'].map((name) => path.join(folder, name)));

    it('are read one after the other, each in the order it was recorded: the closest answer is the first of its equals', () => {
        const one = section();
        for (const url of ['/api/v1/z', '/api/v1/a', '/api/v1/m']) one.keep(pieceOf(get(url)), {url}, 'backend');
        one.close();
        record('plans', '/api/v1/b');
        expect(Object.keys(both().answers).map((key) => key.split(' ')[1])).toEqual(['/api/v1/z', '/api/v1/a', '/api/v1/m', '/api/v1/b']);
    });

    it('can be recorded again one at a time', () => {
        record('pages', '/api/v1/a');
        record('plans', '/api/v1/b');
        record('plans', '/api/v1/c');
        expect(Object.keys(both().answers).map((key) => key.split(' ')[1])).toEqual(['/api/v1/a', '/api/v1/c']);
    });

    it('are refused together when they are of two days, two versions of the API or two databases, and the odd ones are named', () => {
        record('assets', '/api/v1/c');
        record('plans', '/api/v1/b');
        for (const [head, reason] of [
            [{recordedOn: '2027-02-12', database: '2027-02-12T10:00:00'}, /2027-02-12/],
            [{api: 'other'}, /API/],
            [{database: `${DAY}T11:00:00`}, /database/],
            [{periods: []}, /periods/],
        ] as const) {
            record('pages', '/api/v1/a', head);
            const read = () => readRecording(['pages', 'plans', 'assets'].map((name) => path.join(folder, name)));
            expect(read).toThrow(reason);
            expect(read).toThrow(/pages/);
            expect(read).not.toThrow(/plans|assets/);
        }
    });

    it('may ask the same thing: with the same answer, but for the time it was computed at', () => {
        const REPORT = '/api/v1/portfolio/report';
        const answer = (name: string, body: object) => {
            const one = section(name);
            one.keep(pieceOf(post(REPORT, whole(post(REPORT, {broker_ids: [7]})))), body, 'backend');
            one.close();
        };
        answer('pages', {metadata: {computed_at: '10:00'}, history: [1]});
        answer('plans', {metadata: {computed_at: '10:05'}, history: [1]});
        expect(Object.keys(both().answers)).toHaveLength(1);
        answer('plans', {metadata: {computed_at: '10:05'}, history: [2]});
        for (const words of [/pages/, /plans/, /portfolio\/report/]) expect(both).toThrow(words);
    });

    it('may write a number of the portfolio in two ways only where one is the pages of the brokers, never two numbers', () => {
        const asked: Array<[url: string, body: (whole?: boolean) => object]> = [
            ['/api/v1/portfolio/allocation', (whole) => ({broker_ids: [7], dimension: 'type', ...(whole ? {apply_ownership_share: false} : {})})],
            ['/api/v1/risk/query', (whole) => ({scope: {kind: 'portfolio', broker_ids: [7], apply_ownership_share: !whole}})],
        ];
        for (const [url, body] of asked) {
            rmSync(folder, {recursive: true, force: true});
            const sections = (...names: string[]) => readRecording(names.map((name) => path.join(folder, name)));
            const answer = (name: string, value: string, whole?: boolean) => {
                const one = section(name);
                one.keep(pieceOf(post(url, body(whole))), {items: [{value}]}, 'backend');
                one.close();
            };
            answer('dashboard-one-broker-EUR', '10.50');
            for (const pages of ['brokers-pages', 'brokers-one-press-EUR']) {
                answer(pages, '10.5000', true);
                const both = () => sections('dashboard-one-broker-EUR', pages);
                expect(Object.values(both().answers)).toEqual([expect.stringContaining(`${path.sep}dashboard-one-broker-EUR${path.sep}`)]);
                answer(pages, '10.51', true);
                for (const words of [new RegExp(`dashboard-one-broker-EUR and ${pages}`), new RegExp(url), /10\.50" ≠ "10\.51/]) expect(both).toThrow(words);
            }
            // Two parts of the Dashboard ask the same thing: they receive the same text.
            answer('dashboard-indexes-EUR', '10.5000');
            expect(() => sections('dashboard-one-broker-EUR', 'dashboard-indexes-EUR')).toThrow(/10\.50" ≠ "10\.5000/);
        }
    });

    it('go together from two versions of the app, which are both named: only the publication minds', () => {
        record('pages', '/api/v1/a');
        record('plans', '/api/v1/b', {version: 'v1.5.1'});
        expect(both().versions).toEqual(['v1.5.0', 'v1.5.1']);
    });

    it('are not begun on a database of another day: its portfolio would stop there', () => {
        expect(() => openSection(path.join(folder, 'pages'), {...HEAD, whole, database: '2027-02-10T23:00:00'})).toThrow(/2027-02-10/);
    });

    it('are refused when one was not finished', () => {
        section().keep(pieceOf(get('/api/v1/a')), {}, 'backend');
        expect(() => readRecording([path.join(folder, 'pages')])).toThrow(/finished/);
    });

    it('show what they hold before they are closed: a red one is never closed', () => {
        const one = section();
        one.keep(pieceOf(get('/api/v1/a')), {a: 1}, 'backend');
        const [[key, file]] = Object.entries(one.recorded().answers);
        expect(key).toContain('/api/v1/a');
        expect(JSON.parse(gunzipSync(readFileSync(file)).toString('utf8'))).toEqual({a: 1});
        expect(isRecorded(path.join(folder, 'pages'), HEAD)).toBe(false);
    });

    it('are measured on the API of the build: the many of an old one are the odd ones, not the new one', () => {
        for (const name of ['pages', 'assets']) record(name, '/api/v1/a', {api: 'old'});
        record('plans', '/api/v1/b');
        const read = () =>
            readRecording(
                ['pages', 'plans', 'assets'].map((name) => path.join(folder, name)),
                HEAD.api,
            );
        for (const words of [/pages/, /assets/]) expect(read).toThrow(words);
        expect(read).not.toThrow(/plans/);
    });

    it('are recorded already only for the same day, API and database', () => {
        record('pages', '/api/v1/a');
        const at = path.join(folder, 'pages');
        expect(isRecorded(at, HEAD)).toBe(true);
        for (const head of [{recordedOn: '2027-02-12'}, {api: 'other'}, {database: `${DAY}T11:00:00`}]) expect(isRecorded(at, {...HEAD, ...head})).toBe(false);
        expect(isRecorded(path.join(folder, 'never'), HEAD)).toBe(false);
    });
});

describe('the parts of the demo', () => {
    const named = (...choice: Parameters<typeof pickParts>) => pickParts(...choice).map(({name}) => name);

    it('a site has the currencies some part of which it holds: the euro alone in a nightly, and the dollar still when one of its parts is lost', () => {
        const dollars = named({category: 'all', currency: 'USD'});
        expect(recordedCurrencies([])).toEqual(CURRENCIES);
        expect(recordedCurrencies(dollars)).toEqual(['EUR']);
        for (const lost of dollars) expect(recordedCurrencies([lost]), lost).toEqual(CURRENCIES);
        expect(recordedCurrencies(dollars.slice(1)), 'one part of the dollar alone').toEqual(CURRENCIES);
    });

    it('are asked by category, part and currency, or all of them: every part in one category', () => {
        const categories = Object.keys(CATEGORIES);
        const each = categories.flatMap((category) => named({category}));
        expect(new Set(each).size).toBe(each.length);
        expect([...each].sort()).toEqual([...named({category: 'all'})].sort());
        expect(named({category: 'all'})).toEqual(PARTS.map(({name}) => name));
        for (const category of categories)
            expect(
                Object.keys(CATEGORIES[category])
                    .flatMap((part) => named({category, part}))
                    .sort(),
            ).toEqual([...named({category, part: 'all'})].sort());
        expect(named({category: 'dashboard', part: 'all-brokers', currency: 'USD'})).toEqual(['dashboard all-brokers USD']);
        expect(named({category: 'dashboard', filter: 'pairs EUR'})).toEqual(['dashboard broker-pairs EUR']);
    });

    it('in the home currency are all the ones it takes, those without a currency included: a nightly records them alone', () => {
        expect(named({category: 'all', currency: 'EUR'})).toEqual(PARTS.filter(({currency}) => currency === null || currency === 'EUR').map(({name}) => name));
        expect(named({category: 'rates', currency: 'EUR'})).toEqual(named({category: 'rates'}));
    });

    it('of the assets turned into a currency are one for each: a nightly records only the ones into euro', () => {
        expect(named({category: 'assets', part: 'converted'})).toEqual(['assets converted EUR', 'assets converted USD']);
        expect(named({category: 'assets', part: 'converted', currency: 'EUR'})).toEqual(['assets converted EUR']);
    });

    it('that do not exist are refused, with the ones that do', () => {
        expect(() => pickParts({category: 'risk'})).toThrow(/dashboard/);
        expect(() => pickParts({category: 'assets', part: 'x'})).toThrow(/laboratory/);
        expect(() => pickParts({category: 'rates', currency: 'USD'})).toThrow(/USD/);
    });

    it('of a portfolio ask some periods for some groups of brokers, and every other part asks them all', () => {
        const groups = [[1, 2, 3], [1, 2], [2]];
        const kinds = [...new Set(PARTS.map(({kind}) => kind))];
        const asked = (kind: string) => PERIODS.map((period) => groupsIn(kind, period, groups).length).reduce((sum, one) => sum + one, 0);
        expect(kinds.filter((kind) => asked(kind) < PERIODS.length * groups.length)).toEqual(['dashboard all-brokers', 'dashboard one-broker', 'dashboard broker-pairs', 'dashboard indexes']);
        expect(groupsIn('dashboard indexes', '3M', groups)).toEqual(groups);
        for (const period of ['1W', '6M', '1Y', 'YTD']) expect(groupsIn('dashboard indexes', period, groups), `${period}: one click away, so only the pairs go without`).toEqual([[1, 2, 3], [2]]);
        expect([PORTFOLIO_PERIODS[1], PORTFOLIO_PERIODS[3]], 'every ready period').toEqual([PERIODS, PERIODS]);
        for (const [brokers, names] of Object.entries(PORTFOLIO_PERIODS)) {
            expect(
                names.filter((name) => !(PERIODS as readonly string[]).includes(name)),
                `${brokers}: a period of the app`,
            ).toEqual([]);
            // «Everything» moves the page to the first day of its answer: with another one, the bar would tell it once and no more.
            expect(names, `${brokers}: the one the pages open on, and everything`).toEqual(expect.arrayContaining(['3M', 'MAX']));
        }
    });

    it('come in the order the closest answer is looked for: tools, euro, other currencies, first day', () => {
        const rank = ({name, currency}: (typeof PARTS)[number]) => (name.startsWith('tools') ? 0 : name.endsWith('first-day') ? 3 : currency === null || currency === 'EUR' ? 1 : 2);
        const ranks = PARTS.map(rank);
        expect(ranks).toEqual([...ranks].sort());
    });

    it('cover every page of the app, or say why not', () => {
        const root = path.join(FRONTEND, 'src/routes/(app)');
        const pages = readdirSync(root, {recursive: true, encoding: 'utf8'})
            .filter((file) => path.basename(file) === '+page.svelte')
            .map((file) => `/${path.dirname(file)}`);
        const covered = Object.values(CATEGORIES).flatMap((parts) => Object.values(parts).flatMap(({pages}) => pages));
        expect([...new Set([...covered, ...Object.keys(NOT_IN_THE_DEMO)])].sort()).toEqual(pages.sort());
    });

    it('are in euro and in dollars, and those left out by choice are neither recorded nor missing', () => {
        expect(CURRENCIES).toEqual(['EUR', 'USD']);
        const {missing} = partsOnDisk(folder);
        for (const [kind, reason] of Object.entries(LEFT_OUT)) {
            const [category, part] = kind.split(' ');
            expect(
                missing.filter((name) => name.startsWith(kind)),
                kind,
            ).toEqual([]);
            expect(() => pickParts({category, part}), 'whoever asks for it reads why').toThrow(reason);
        }
        expect(Object.keys(LEFT_OUT)).toEqual(['dashboard other-indexes', 'assets other-index-windows', 'lists indicator-previews', 'tools other-weights']);
        expect(missing, 'the laboratory answers with any asset').toContain('assets other-indexes USD');
    });

    it('have a name and a folder each', () => {
        const names = PARTS.map(({name}) => name);
        expect(new Set(names).size).toBe(names.length);
        expect(new Set(names.map((name) => partFolder(folder, name))).size).toBe(names.length);
    });

    it('of another day, API or database are old: they would be recorded again', () => {
        const names = PARTS.slice(0, 4).map(({name}) => name);
        const heads = [{}, {api: 'other'}, {database: `${DAY}T09:00:00`}, {recordedOn: '2027-02-12', database: '2027-02-12T10:00:00'}];
        names.forEach((name, index) => openSection(partFolder(folder, name), {...HEAD, whole, ...heads[index]}).close());
        expect(oldParts(folder, HEAD)).toEqual(names.slice(1));
    });

    it('are the finished ones and the missing ones, in the order the site reads them', () => {
        const [first, second, ...rest] = PARTS.map(({name}) => name);
        for (const name of [second, first]) {
            const one = openSection(partFolder(folder, name), {...HEAD, whole});
            one.close();
        }
        openSection(partFolder(folder, rest[0]), {...HEAD, whole});
        // The one opened did not finish; the others no run has started, which is not a failure.
        expect(partsOnDisk(folder)).toEqual({recorded: [first, second], missing: rest, untouched: rest.slice(1)});
    });
});

it('the fingerprint of the API changes with a field, not with the version it is built from or with its texts', () => {
    const api = (version: string, paths: object) => JSON.stringify({openapi: '3.1.0', info: {title: 'x', version}, paths});
    expect(apiFingerprint(api('v1', {a: 1}))).toBe(apiFingerprint(api('v2', {a: 1})));
    expect(apiFingerprint(api('v1', {a: 1}))).not.toBe(apiFingerprint(api('v1', {a: 2})));
    expect(apiFingerprint(api('v1', {description: 'Installed: A'}))).toBe(apiFingerprint(api('v1', {description: 'Installed: A, B'})));
    expect(apiFingerprint(api('v1', {description: {type: 'string'}}))).not.toBe(apiFingerprint(api('v1', {description: {type: 'integer'}})));
});

describe('the site', () => {
    const PAGE = readFileSync(path.join(FRONTEND, 'src/app.html'), 'utf8');
    const app = () => path.join(folder, 'build-demo');
    const site = () => path.join(folder, 'site');
    const manifest = (): DemoManifest => {
        const target: {__LF_DEMO_MANIFEST__?: DemoManifest} = {};
        new Function('globalThis', readFileSync(path.join(site(), 'demo/manifest.js'), 'utf8'))(target);
        return target.__LF_DEMO_MANIFEST__!;
    };
    beforeEach(async () => {
        mkdirSync(app());
        for (const page of ['200.html', 'index.html']) writeFileSync(path.join(app(), page), PAGE);
        writeFileSync(path.join(app(), 'faces.css'), "@font-face {src: url('/fonts/a.woff2')}");
        const one = section();
        one.keep(pieceOf(get('/api/v1/brokers')), {items: []}, 'backend');
        one.refuse(pieceOf(get('/api/v1/none')), {status: 404, body: {detail: 'none', source: 'yfinance'}}, 'backend');
        one.close();
    });
    const write = (api = HEAD.api, tools = {}) => writeSite({folder: site(), app: app(), sections: [path.join(folder, 'pages')], api, tools});

    it('is the demo build with the recording, its scripts there once, and an empty file of links', async () => {
        await prepareDemoSite(app());
        await write();
        const first = readFileSync(path.join(site(), 'index.html'), 'utf8');
        expect(first.split('/demo/boot.js')).toHaveLength(2);
        expect(first).toContain('<meta name="robots" content="noindex" />');
        expect(readFileSync(path.join(site(), 'demo/links.json'), 'utf8')).toBe('{}');
        // Each address has its own file, so a page opens again on reload; and one that is not there is the guide's to answer.
        for (const page of ['dashboard.html', 'dashboard/index.html', 'brokers.html']) expect(readFileSync(path.join(site(), page), 'utf8'), page).toBe(first);
        expect(['200.html', '404.html', 'robots.txt'].filter((name) => existsSync(path.join(site(), name)))).toEqual([]);
        expect(existsSync(path.join(site(), '.nojekyll'))).toBe(true);
        expect(JSON.parse(readFileSync(path.join(site(), 'demo/recording.json'), 'utf8'))).toEqual({recordedOn: DAY, api: 'abc', versions: ['v1.5.0'], missing: []});
        const {recordedOn, periods, portfolioPeriods, answers, refusals} = manifest();
        expect({recordedOn, periods, portfolioPeriods}).toEqual({recordedOn: DAY, periods: RECORDED, portfolioPeriods: PORTFOLIO_PERIODS});
        for (const file of Object.values(answers)) expect(existsSync(path.join(site(), 'demo/answers', file))).toBe(true);
        expect(JSON.stringify(refusals)).not.toContain('yfinance');
    });

    it('after a new recording has new addresses for all that changed: a browser that kept the old ones reads none of them', async () => {
        await prepareDemoSite(app());
        const scripts = (page: string) => [...readFileSync(path.join(site(), page), 'utf8').matchAll(new RegExp(`<script src="${DEMO_PREFIX}(/demo/[^"]+)">`, 'g'))].map(([, address]) => address);
        await write();
        const before = scripts('index.html');
        expect(before.map((address) => address.replace(/=.*/, ''))).toEqual(['/demo/manifest.js?v', '/demo/boot.js?v']);
        for (const page of ['dashboard.html', 'settings/admin/backup/index.html']) expect(scripts(page)).toEqual(before);

        const again = section();
        again.keep(pieceOf(get('/api/v1/brokers')), {items: [{id: 1}]}, 'backend');
        // The list of the currencies is cut to the shown ones when the site is made.
        again.keep(pieceOf(get('/api/v1/assets/query')), [{id: 1, currency: 'EUR'}], 'backend');
        again.keep(pieceOf(get('/api/v1/utilities/currencies?language=en')), {items: [{code: 'EUR'}, {code: 'KRW'}]}, 'backend');
        again.close();
        await write();
        const after = scripts('index.html');
        expect(after[0]).not.toBe(before[0]);
        expect(after[1], 'the code is the same').toBe(before[1]);
        expect(Object.keys(manifest().answers)).toHaveLength(3);
        expect(
            Object.values(manifest().answers).filter((file) => !/^[0-9a-f]{16}(?:\.split)?\.json\.gz$/.test(file)),
            'a file not named after its content',
        ).toEqual([]);
    });

    it('is refused on a build that is not the demo, which has no bar', async () => {
        await expect(write()).rejects.toThrow(/--demo/);
    });

    it('is refused when the API changed after the recording', async () => {
        await prepareDemoSite(app());
        await expect(write('newer')).rejects.toThrow(/API/);
    });

    it('is refused without the example plan of a Tool the build has', async () => {
        await prepareDemoSite(app());
        await expect(write(HEAD.api, {pac_allocator: 'p1'})).rejects.toThrow(/pac_allocator: no plan/);
    });

    it('is never prepared twice', async () => {
        await prepareDemoSite(app());
        await expect(prepareDemoSite(app())).rejects.toThrow(/already/);
    });
});

it("the gallery's snapshot is never read: no file the recording is made of names it", async () => {
    const entry = path.join(FRONTEND, 'e2e/demo-recording.spec.ts');
    const {metafile} = await build({entryPoints: [entry], bundle: true, write: false, metafile: true, platform: 'node', format: 'esm', packages: 'external', alias: {$lib: path.join(FRONTEND, 'src/lib')}, absWorkingDir: FRONTEND, logLevel: 'silent'});
    const files = Object.keys(metafile.inputs);
    expect(files).toContain('scripts/demo/recording.mjs');
    expect(files.filter((file) => file.includes('dashboard-report') || readFileSync(path.join(FRONTEND, file), 'utf8').includes('dashboard-report'))).toEqual([]);
});
