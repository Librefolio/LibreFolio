/** demoBackend: the `fetch` of the static demo, over an invented recording and a spy in the place of the network. */
import {gzipSync} from 'node:zlib';
import {describe, expect, it, vi} from 'vitest';
import {schemas} from '$lib/api/generated';
import {CALENDAR_RETURN_SIGNAL_CODE, extractCalendarReturnView} from '$lib/features/signals/calendarReturn';
import {createDemoBackend, type DemoManifest} from './demoBackend';
import type {Json} from './demoKey';
import type {DemoNotice} from './demoNotice';
import {readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';

const ORIGIN = 'https://demo.example';
const REPORT = '/api/v1/portfolio/report';
const PREFERENCES = '/api/v1/settings/user';
const CATALOG = '/api/v1/risk/scenario-catalog';
const FILES = '/demo/answers/';

const RECORDING: DemoFrame = {
    recordedOn: '2027-02-11',
    periods: [{name: '1M', start: '2027-01-11'}],
};
/** What the recorder calls a request made on the day of the recording. */
const recordedKey = (method: string, url: string, body: unknown = null) => readQuestion({method, url, body} satisfies DemoRequest, RECORDING).pieces[0].key;

const REPORT_AT_RECORDING = {broker_ids: [1, 2], date_range: {start: '2027-01-11', end: '2027-02-11'}};
/** The same card, as a phone asks it. */
const REPORT_AGAIN = {broker_ids: [2, 1], date_range: {start: '2027-01-11', end: '2027-02-11'}, max_points: 300};

const CONTENT: Record<string, unknown> = {
    'report.json': {metadata: {as_of: '2027-02-11'}, range: {start: '2027-01-11', end: '2027-02-11'}, summary: {net: '100.00'}, history: [{date: '2027-02-11'}], mwrr_line: [], allocation_history: {}, cost_history: {}},
    'preferences.json': {theme: 'light', language: 'en', updated_at: '2027-02-11T10:00:00Z'},
    'catalog.json': {scenarios: [{id: 'crisis', start: '2008-09-15', end: '2009-03-09'}]},
    'brokers.json': [{id: 1, opened_on: '2026-02-11'}],
    'login.json': {ok: true},
};
const MANIFEST: DemoManifest = {
    recordedOn: RECORDING.recordedOn,
    periods: [...RECORDING.periods],
    answers: {
        [recordedKey('POST', REPORT, REPORT_AT_RECORDING)]: 'report.json',
        [recordedKey('GET', PREFERENCES)]: 'preferences.json',
        [recordedKey('GET', CATALOG)]: 'catalog.json',
        [recordedKey('GET', '/api/v1/brokers')]: 'brokers.json',
        [recordedKey('POST', '/api/v1/auth/login', {})]: 'login.json',
    },
};

const NATIVE = 'from the network';
/** Serves the recorded files and answers anything else with `NATIVE`. */
const serve = async (input: RequestInfo | URL): Promise<Response> => {
    const name = String(input).startsWith(FILES) ? String(input).slice(FILES.length) : null;
    if (name === null) return new Response(NATIVE);
    return name in CONTENT ? Response.json(CONTENT[name]) : new Response('', {status: 404});
};

function demo({visitorToday = '2027-03-31', manifest = MANIFEST, language = 'en', respond = serve as typeof fetch} = {}) {
    const nativeFetch = vi.fn<typeof fetch>(respond);
    const told: Array<DemoNotice | null> = [];
    const gone = vi.fn();
    const backend = createDemoBackend({manifest, visitorToday, origin: ORIGIN, nativeFetch, filesPath: FILES, language: () => language, onNotice: (notice) => told.push(notice), onFileGone: gone});
    return {...backend, nativeFetch, told, gone};
}

const sent = (method: string, body?: unknown): RequestInit => ({method, ...(body === undefined ? {} : {body: JSON.stringify(body)})});
const refusalCode = async (response: Response) => ((await response.json()) as {detail: {code: string}}).detail.code;

describe('a recorded read', () => {
    it('is cut to what was asked, its days the recorded ones', async () => {
        const {fetch, log, nativeFetch, told} = demo();
        const response = await fetch(REPORT, sent('POST', {...REPORT_AGAIN, include_summary: false}));
        expect(response.status).toBe(200);
        expect(response.headers.get('content-type')).toContain('application/json');
        expect(await response.json()).toMatchObject({
            metadata: {as_of: '2027-02-11'},
            range: {start: '2027-01-11', end: '2027-02-11'},
            history: [{date: '2027-02-11'}],
            summary: null,
            cost_history: null,
        });
        expect(nativeFetch.mock.calls).toEqual([[`${FILES}report.json`]]);
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url: REPORT}]);
        expect(told).toEqual([]);
    });

    it.each(['2027-02-10', '2027-02-11', '2027-03-31', '2028-03-17'])('is the same whatever day the visitor comes: %s', async (visitorToday) => {
        expect(await (await demo({visitorToday}).fetch('/api/v1/brokers')).json()).toEqual(CONTENT['brokers.json']);
    });

    it.each([
        {form: 'a string', input: () => '/api/v1/brokers'},
        {form: 'a whole address', input: () => `${ORIGIN}/api/v1/brokers`},
        {form: 'a URL', input: () => new URL('/api/v1/brokers', ORIGIN)},
        {form: 'a Request', input: () => new Request(`${ORIGIN}/api/v1/brokers`)},
    ])('answers $form', async ({input}) => {
        const response = await demo().fetch(input());
        expect(await response.json()).toEqual([{id: 1, opened_on: '2026-02-11'}]);
    });

    it('reads the JSON body of a Request object', async () => {
        const {fetch, log} = demo();
        const response = await fetch(new Request(ORIGIN + REPORT, sent('POST', {...REPORT_AGAIN, include_history: false})));
        expect(response.status).toBe(200);
        expect(await response.json()).toMatchObject({summary: {net: '100.00'}, history: null});
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url: REPORT}]);
    });

    it('does not depend on the width of the screen', async () => {
        const {fetch} = demo();
        const [phone, desktop, unsized] = await Promise.all([120, 1400, undefined].map(async (max_points) => (await fetch(REPORT, sent('POST', {...REPORT_AGAIN, max_points}))).json()));
        expect(phone).toEqual(desktop);
        expect(phone).toEqual(unsized);
    });

    it('that the live app refused is refused in the same words', async () => {
        const url = '/api/v1/risk/eligibility';
        const body = {detail: {code: 'TOO_SHORT', first_day: '2027-02-04'}};
        const {fetch, log} = demo({manifest: {...MANIFEST, refusals: {[recordedKey('POST', url, {asset_ids: [1]})]: {status: 422, body}}}});
        const response = await fetch(url, sent('POST', {asset_ids: [1]}));
        expect(response.status).toBe(422);
        expect(await response.json()).toEqual({detail: {code: 'TOO_SHORT', first_day: '2027-02-04'}});
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url}]);
    });

    it('that the live app refused is still refused where a closest answer exists, and takes the notice away', async () => {
        const days = {start: '2027-01-15', end: '2027-02-11'};
        const refusals = {[recordedKey('POST', REPORT, {...REPORT_AT_RECORDING, date_range: days})]: {status: 422, body: {detail: 'too short'}}};
        const {fetch, told} = demo({manifest: {...MANIFEST, refusals}});
        await fetch(REPORT, sent('POST', {...REPORT_AGAIN, date_range: {...days, start: '2027-01-14'}}));
        expect(told).toHaveLength(1);
        const response = await fetch(REPORT, sent('POST', {...REPORT_AGAIN, date_range: days}));
        expect(response.status).toBe(422);
        expect(told.at(-1)).toBeNull();
    });

    it.each([
        {form: 'compressed', bytes: (text: string) => gzipSync(text)},
        {form: 'already opened by the host', bytes: (text: string) => Buffer.from(text)},
    ])('is read from a file $form', async ({bytes}) => {
        const {fetch} = demo({respond: async () => new Response(new Uint8Array(bytes('{"name":"Città €"}')))});
        expect(await (await fetch('/api/v1/brokers')).json()).toEqual({name: 'Città €'});
    });
});

describe('a question nobody recorded', () => {
    it('is refused and logged with its key, never answered with another one', async () => {
        const {fetch, log, nativeFetch} = demo();
        const response = await fetch(REPORT, sent('POST', {...REPORT_AGAIN, target_currency: 'USD'}));
        expect(response.status).toBe(404);
        expect(await refusalCode(response)).toBe('demo_not_recorded');
        // The key the recorder would give it, so that the log says what to record.
        expect(log).toEqual([{outcome: 'unknown', method: 'POST', url: REPORT, key: recordedKey('POST', REPORT, {...REPORT_AT_RECORDING, target_currency: 'USD'})}]);
        expect(nativeFetch).not.toHaveBeenCalled();
    });

    it('by GET, logs the address as it was asked', async () => {
        const {fetch, log} = demo();
        const response = await fetch('/api/v1/brokers?archived=true');
        expect(response.status).toBe(404);
        expect(log).toEqual([{outcome: 'unknown', method: 'GET', url: '/api/v1/brokers?archived=true', key: recordedKey('GET', '/api/v1/brokers?archived=true')}]);
    });

    it('is refused when only a part of it was recorded', async () => {
        const url = '/api/v1/portfolio/positions-series';
        const manifest = {...MANIFEST, answers: {[recordedKey('POST', url, {positions: []})]: 'positions.json'}};
        const nativeFetch = vi.fn<typeof fetch>(async () => Response.json({series: [{key: {asset_id: 1, broker_id: 1}}]}));
        const {fetch, log} = createDemoBackend({manifest, visitorToday: '2027-03-31', origin: ORIGIN, nativeFetch, filesPath: FILES});
        const ask = (...assets: number[]) => fetch(url, sent('POST', {positions: assets.map((asset_id) => ({asset_id, broker_id: 1}))}));
        expect((await ask(1)).status).toBe(200);
        const missing = await ask(1, 2);
        expect(missing.status).toBe(404);
        expect(await refusalCode(missing)).toBe('demo_not_recorded');
        expect(log.map(({outcome}) => outcome)).toEqual(['recorded', 'unknown']);
    });
});

describe('the closest answer', () => {
    const free = {...REPORT_AGAIN, date_range: {start: '2027-01-20', end: '2027-02-03'}};
    const PERIOD = {kind: 'period', start: '2027-01-11', end: '2027-02-11'};

    it('to a question on free days is handed out, told to the bar and written in the log', async () => {
        const {board, fetch, log, told} = demo();
        const response = await fetch(REPORT, sent('POST', free));
        expect(await response.json()).toMatchObject({range: {start: '2027-01-11', end: '2027-02-11'}});
        expect(board.notice).toEqual(PERIOD);
        expect(told).toEqual([PERIOD]);
        expect(log).toEqual([{outcome: 'nearest', method: 'POST', url: REPORT, notices: [PERIOD]}]);
    });

    it('stops being told with an exact one of the same family, not with another card’s', async () => {
        const {board, fetch, told} = demo();
        await fetch(REPORT, sent('POST', free));
        await fetch('/api/v1/brokers');
        expect(board.notice).toEqual(PERIOD);
        await fetch(REPORT, sent('POST', REPORT_AGAIN));
        expect(board.notice).toBeNull();
        expect(told).toEqual([PERIOD, null]);
    });

    it('that comes late does not speak over the question after it', async () => {
        const file = Promise.withResolvers<Response>();
        const second = {...MANIFEST, answers: {...MANIFEST.answers, [recordedKey('POST', REPORT, {...REPORT_AT_RECORDING, date_range: {start: '2026-11-11', end: '2027-02-11'}})]: 'slow.json'}};
        const {board, fetch} = demo({manifest: second, respond: async (input) => (String(input).endsWith('slow.json') ? file.promise : serve(input))});
        const late = fetch(REPORT, sent('POST', {...REPORT_AGAIN, date_range: {start: '2026-11-12', end: '2027-02-03'}}));
        await fetch(REPORT, sent('POST', REPORT_AGAIN));
        file.resolve(Response.json(CONTENT['report.json']));
        expect((await late).status).toBe(200);
        expect(board.notice).toBeNull();
    });
});

describe('free days on a page of rates', () => {
    const CONVERT = '/api/v1/fx/currencies/convert';
    const CHANGES = '/api/v1/fx/currencies/period-changes';
    const DAYS = ['2026-02-11', '2026-08-11', '2026-11-03', '2026-12-25', '2027-02-11'];
    const line = (start: string, end: string) => [{from_amount: {code: 'EUR', amount: '1'}, to: 'USD', date_range: {start, end}}];
    const change = (range_start: string, as_of: string) => [{base: 'EUR', quote: 'USD', range_start, as_of}];
    const files: Record<string, unknown> = {
        'line.json': {results: DAYS.map((conversion_date) => ({conversion_date, request_index: 0})), errors: [], fx_issues: [], samples: []},
        'changes.json': {items: [{base: 'EUR', quote: 'USD', as_of: '2027-02-11', periods: [], range_change: {change_ratio: '0.1'}, errors: []}]},
    };
    const manifest: DemoManifest = {
        ...MANIFEST,
        answers: {[recordedKey('POST', CONVERT, line('min', '2027-02-11'))]: 'line.json', [recordedKey('POST', CHANGES, change('2027-01-11', '2027-02-11'))]: 'changes.json'},
    };
    const respond = async (input: RequestInfo | URL) => Response.json(files[String(input).slice(FILES.length)]);
    const daysOf = async (response: Response) => ((await response.json()) as {results: Array<{conversion_date: string}>}).results.map(({conversion_date}) => conversion_date);

    it('the line has the days asked, and a longer period opened next has every day', async () => {
        const {fetch} = demo({manifest, respond});
        expect(await daysOf(await fetch(CONVERT, sent('POST', line('2026-08-11', '2026-11-03'))))).toEqual(['2026-08-11', '2026-11-03']);
        expect(await daysOf(await fetch(CONVERT, sent('POST', line('2026-02-11', '2027-02-11'))))).toEqual(DAYS);
    });

    it('the change is empty, told as such and logged as the closest; an exact one takes the notice away', async () => {
        const {board, fetch, log} = demo({manifest, respond});
        const response = await fetch(CHANGES, sent('POST', change('2026-08-11', '2026-11-03')));
        expect(await response.json()).toEqual({items: [{base: 'EUR', quote: 'USD', as_of: '2026-11-03', periods: [], range_change: null, errors: []}]});
        expect(board.notice).toEqual({kind: 'series'});
        expect(log.map(({outcome}) => outcome)).toEqual(['nearest']);
        await fetch(CHANGES, sent('POST', change('2027-01-11', '2027-02-11')));
        expect(board.notice).toBeNull();
    });
});

describe('a currency the demo was not recorded in', () => {
    const currencies = ['EUR', 'USD'];
    const NOTICE = {kind: 'currency', currencies};
    const report = (target_currency: string) => sent('POST', {...REPORT_AT_RECORDING, target_currency});
    const manifest: DemoManifest = {
        ...MANIFEST,
        currencies,
        answers: {...MANIFEST.answers, ...Object.fromEntries(currencies.map((code) => [recordedKey('POST', REPORT, {...REPORT_AT_RECORDING, target_currency: code}), 'report.json']))},
    };

    it('never gets the figures of another one: the bar says which there are, until one of them is asked', async () => {
        const {board, fetch, log} = demo({manifest});
        const response = await fetch(REPORT, report('KRW'));
        expect([response.status, await refusalCode(response)]).toEqual([404, 'demo_not_recorded']);
        expect(board.notice).toEqual(NOTICE);
        expect(log.map(({outcome}) => outcome)).toEqual(['unknown']);
        expect((await fetch(REPORT, report('USD'))).status).toBe(200);
        expect(board.notice).toBeNull();
    });

    it.each([
        ['/api/v1/fx/currencies/convert', [{from_amount: {code: 'EUR', amount: '1'}, to: 'KRW', date_range: {start: 'min', end: '2027-02-11'}}]],
        ['/api/v1/fx/currencies/convert', [{from_amount: {code: 'KRW', amount: '1'}, to: 'EUR', date_range: {start: 'min', end: '2027-02-11'}}]],
        ['/api/v1/fx/currencies/period-changes', [{base: 'EUR', quote: 'KRW', as_of: '2027-02-11'}]],
    ])('is told wherever the question names it: %s', async (url, body) => {
        const {board, fetch} = demo({manifest});
        expect((await fetch(url, sent('POST', body))).status).toBe(404);
        expect(board.notice).toEqual(NOTICE);
    });

    it('a hole in one of the recorded currencies is told as such, in the place of an older notice of the same card, until it is answered', async () => {
        const {board, fetch, told} = demo({manifest});
        const hole = sent('POST', {...REPORT_AT_RECORDING, broker_ids: [9], target_currency: 'USD'});
        expect((await fetch(REPORT, hole)).status).toBe(404);
        expect(told).toEqual([{kind: 'missing'}]);
        await fetch(REPORT, report('KRW'));
        expect(board.notice).toEqual(NOTICE);
        await fetch(REPORT, hole);
        expect(board.notice).toEqual({kind: 'missing'});
        await fetch(REPORT, report('EUR'));
        expect(board.notice).toBeNull();
    });

    it('is refused as the base currency, and one of the recorded ones is kept', async () => {
        const {board, fetch, log} = demo({manifest});
        const save = (body: unknown) => fetch(PREFERENCES, sent('PUT', body));
        const refused = await save({base_currency: 'KRW', language: 'it'});
        expect([refused.status, await refusalCode(refused)]).toEqual([403, 'demo_read_only']);
        expect(await (await fetch(PREFERENCES)).json(), 'nothing of it is kept').toMatchObject({language: 'en'});
        expect(board.notice, 'reading the preferences again does not hide why').toEqual(NOTICE);
        expect(await (await save({base_currency: 'USD'})).json()).toMatchObject({base_currency: 'USD'});
        expect(board.notice).toBeNull();
        expect((await save({language: 'fr'})).status).toBe(200);
        expect(log.map(({outcome}) => outcome)).toEqual(['refused', 'recorded', 'accepted', 'accepted']);
    });
});

describe('the window of a rolling return', () => {
    const PRICES = '/api/v1/assets/prices/query';
    const RATES = '/api/v1/fx/currencies/convert';
    const date_range = REPORT_AT_RECORDING.date_range;
    const rolling = (window_days: number) => ({instance_id: 'page', signal_code: CALENDAR_RETURN_SIGNAL_CODE, params: {window_days}});
    const day = {date: '2027-02-11', value: 1, provenance: {status: 'ok'}};
    const curve = {instance_id: 'x', signal_code: CALENDAR_RETURN_SIGNAL_CODE, status: 'ok', series: [{kind: 'line', key: 'calendar_return', semantic_id: 'calendar_return', points: [day]}]};
    const priced = (asset_id: number, window_days: number) => ({asset_id, date_range, include_price: true, signals: [rolling(window_days)]});
    const pair = (window_days: number, from = 'EUR', to = 'USD') => ({from_amount: {code: from, amount: '1'}, to, date_range, signals: [rolling(window_days)]});
    const files: Record<string, unknown> = {
        'line.json': {items: [{asset_id: 1, prices: [{date: '2027-02-11', close: '10', currency: 'EUR'}], events: [], errors: [], fx_issues: [], signals: [], resolution: 'daily', sample_bounds: null}]},
        'curve.json': {items: [{asset_id: 1, prices: [], events: [], errors: [], fx_issues: [], signals: [curve], resolution: 'daily', sample_bounds: null}]},
        'rates.json': {results: [], errors: [], fx_issues: [], samples: []},
        'rate-curve.json': {request_index: 0, from_currency: 'EUR', to_currency: 'USD', date_range, signals: [curve]},
    };
    const named = (url: string, body: unknown, ...names: string[]) => readQuestion({method: 'POST', url, body}, RECORDING).pieces.map(({key}, index) => [key, names[index]]);
    const manifest: DemoManifest = {
        ...MANIFEST,
        currencies: ['EUR', 'USD'],
        answers: Object.fromEntries([1, 2].flatMap((id) => named(PRICES, [priced(id, 30)], 'line.json', 'curve.json')).concat(named(RATES, [pair(30)], 'rates.json', 'rate-curve.json'))),
    };
    const open = (language = 'en') => demo({manifest, language, respond: (async (input: RequestInfo | URL) => Response.json(files[String(input).slice(FILES.length)])) as typeof fetch});
    /** The indicators of an answer, whichever route gave it. */
    const signalsIn = (body: {items?: Json[]; signal_results?: Json[]}) => (body.items ?? body.signal_results ?? []).flatMap(({signals}) => signals as Json[]);

    it.each<[string, string, (window_days: number) => unknown, {safeParse(body: unknown): {success: boolean}}]>([
        ['of an asset', PRICES, (days) => [priced(1, days)], schemas.FAPriceQueryResponse],
        ['of a pair', RATES, (days) => [pair(days)], schemas.FXConvertResponse],
    ])('%s written by hand: no curve, the bar names the ready ones, and one of them takes the notice away', async (_case, url, body, schema) => {
        const {fetch, board, log} = open();
        const response = await fetch(url, sent('POST', body(45)));
        expect(response.status).toBe(200);
        const answer = await response.json();
        const parsed = schema.safeParse(answer);
        expect(parsed.success, JSON.stringify(parsed)).toBe(true);
        const [signal, ...others] = signalsIn(answer);
        expect(others).toEqual([]);
        expect(signal).toMatchObject({instance_id: 'page', status: 'failed', series: [], error: {message: 'Not available in the demo'}});
        expect(extractCalendarReturnView([signal], 'page')).toMatchObject({state: 'error', points: [], problem: {code: 'calculation_failed', message: 'Not available in the demo'}});
        expect(board.notice).toEqual({kind: 'window', of: 'return'});
        expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
        const ready = await fetch(url, sent('POST', body(30)));
        expect(signalsIn(await ready.json())[0]).toMatchObject({status: 'ok'});
        expect(board.notice).toBeNull();
    });

    it('leaves the prices and the other assets of the same list as they are', async () => {
        const {fetch} = open('it');
        const {items} = await (await fetch(PRICES, sent('POST', [priced(1, 45), priced(2, 30)]))).json();
        expect(items.map(({prices, signals}: {prices: unknown[]; signals: Json[]}) => [prices.length, signals[0].status])).toEqual([
            [1, 'failed'],
            [1, 'ok'],
        ]);
        expect(items[0].signals[0].error.message).toBe('Non disponibile nella demo');
    });

    it('that is one of the buttons and is not recorded is a hole', async () => {
        const {fetch, board, log} = open();
        expect((await fetch(PRICES, sent('POST', [priced(1, 90)]))).status).toBe(404);
        expect(board.notice).toEqual({kind: 'missing'});
        expect(log.map(({outcome}) => outcome)).toEqual(['unknown']);
    });

    it('of a pair in the other direction is never the one recorded', async () => {
        const {fetch, board} = open();
        expect((await fetch(RATES, sent('POST', [pair(30, 'USD', 'EUR')]))).status).toBe(404);
        expect(board.notice).toEqual({kind: 'missing'});
    });
});

describe('a curve of the risk against an index the demo does not have, or over a window written by hand', () => {
    const RISK = '/api/v1/risk/query';
    const NOTICE = {kind: 'curve', indexes: ['World', 'America']};
    const analytic = (analytic_code: string, parameters: object) => ({instance_id: analytic_code, analytic_code, parameters});
    const risk = (index: number, {codes = ['trajectory_positions', 'trajectory_benchmark'], window_days, ...more}: {codes?: string[]; window_days?: number; scope?: object; target_currency?: string} = {}) => ({
        scope: {kind: 'portfolio', broker_ids: [1, 2], apply_ownership_share: true},
        target_currency: 'EUR',
        date_range: REPORT_AT_RECORDING.date_range,
        ...more,
        analytics: codes.map((code) => analytic(code, {comparison_asset_id: index, ...(window_days ? {window_days} : {})})),
    });
    const LABORATORY = {scope: {kind: 'asset_set', asset_ids: [1, 5]}};
    const manifest: DemoManifest = {
        ...MANIFEST,
        currencies: ['EUR', 'USD'],
        indexes: [
            {id: 9, name: 'World'},
            {id: 8, name: 'America'},
        ],
        answers: {...MANIFEST.answers, [recordedKey('POST', RISK, risk(9))]: 'brokers.json'},
    };
    const ask = async (body: object, one = demo({manifest})) => ({...one, response: await one.fetch(RISK, sent('POST', body))});

    it('is left out by choice: the bar names those it has, until one of them is chosen again', async () => {
        const {board, fetch, log, response} = await ask(risk(1));
        expect([response.status, await refusalCode(response)]).toEqual([404, 'demo_not_recorded']);
        expect(board.notice).toEqual(NOTICE);
        expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
        expect((await fetch(RISK, sent('POST', risk(9)))).status).toBe(200);
        expect(board.notice).toBeNull();
    });

    it('is left out by choice when only the layers of another risk-free rate are asked again', async () => {
        const {board, log} = await ask(risk(1, {codes: ['trajectory_ratios', 'trajectory_portfolio']}));
        expect(board.notice).toEqual(NOTICE);
        expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
    });

    it.each<[string, object, DemoManifest]>([
        ['an index it should have', risk(8), manifest],
        ['the laboratory over the period, which is recorded with every asset', risk(1, LABORATORY), manifest],
        ['a window one press shows', risk(9, {window_days: 730}), manifest],
        ['another analysis against that asset', risk(1, {codes: ['kpi', 'comparison']}), manifest],
        ['a recording that does not say its indexes', risk(1), {...manifest, indexes: undefined}],
    ])('%s: it is a hole, and the bar names no index for it', async (_case, body, recording) => {
        const {board, log, response} = await ask(body, demo({manifest: recording}));
        expect(response.status).toBe(404);
        expect(board.notice).toEqual({kind: 'missing'});
        expect(log.map(({outcome}) => outcome)).toEqual(['unknown']);
    });

    it('the laboratory over a window has the marked indexes alone', async () => {
        const {board, log} = await ask(risk(1, {...LABORATORY, window_days: 91}));
        expect(board.notice).toEqual(NOTICE);
        expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
    });

    it.each<[string, object]>([
        ['a portfolio', {}],
        ['the laboratory', LABORATORY],
    ])('%s over a window written by hand: no curve, and the bar names the ready windows of the risk until one is chosen', async (_case, scope) => {
        for (const index of [9, 1]) {
            const {board, log, response} = await ask(risk(index, {...scope, window_days: 400}));
            expect(response.status).toBe(404);
            expect(board.notice, 'the window comes before the index').toEqual({kind: 'window', of: 'risk'});
            expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
        }
        const {board, fetch} = await ask(risk(9, {window_days: 400}));
        expect((await fetch(RISK, sent('POST', risk(9)))).status).toBe(200);
        expect(board.notice).toBeNull();
    });

    it('in a currency it does not have either, the currency is what the bar says', async () => {
        expect((await ask(risk(1, {target_currency: 'KRW'}))).board.notice).toMatchObject({kind: 'currency'});
    });
});

describe('a refusal', () => {
    it.each([
        ['it', 'Nella demo non è possibile salvare', 'Non disponibile nella demo'],
        ['it-IT', 'Nella demo non è possibile salvare', 'Non disponibile nella demo'],
        ['en', 'Nothing can be saved in the demo', 'Not available in the demo'],
        ['fr', 'Dans la démo, il n’est pas possible d’enregistrer', 'Indisponible dans la démo'],
        ['es', 'En la demo no es posible guardar', 'No disponible en la demo'],
        ['de', 'Nothing can be saved in the demo', 'Not available in the demo'],
        ['constructor', 'Nothing can be saved in the demo', 'Not available in the demo'],
    ])('speaks the language of the visitor: %s', async (language, save, missing) => {
        const {fetch} = demo({language});
        const message = async (response: Response) => ((await response.json()) as {detail: {message: string}}).detail.message;
        expect(await message(await fetch('/api/v1/brokers', sent('POST', {})))).toBe(save);
        expect(await message(await fetch('/api/v1/brokers/99'))).toBe(missing);
    });

    it('to sign out keeps the visitor inside and tells the bar', async () => {
        const {board, fetch} = demo();
        const response = await fetch('/api/v1/auth/logout', sent('POST'));
        expect([response.status, await refusalCode(response)]).toEqual([403, 'demo_read_only']);
        expect(board.notice).toEqual({kind: 'signed_in'});
    });

    it.each(['/api/v1/backup/asset/1/prices?format=csv', '/api/v1/backup/fx/EUR/USD/rates?format=json'])('to export a file tells the bar: %s', async (url) => {
        const {board, fetch, log} = demo();
        expect((await fetch(url)).status).toBe(403);
        expect(board.notice).toEqual({kind: 'download'});
        expect(log).toEqual([{outcome: 'refused', method: 'GET', url}]);
    });

    it('of an ordinary write tells the bar nothing: the form says it', async () => {
        const {fetch, told} = demo();
        await fetch('/api/v1/brokers', sent('POST', {}));
        expect(told).toEqual([]);
    });
});

describe('a calculation', () => {
    const url = '/api/v1/tools/compute';
    const batch = (id: string, parameters: unknown, more = {}) => ({request_id: `r-${id}`, items: [{correlation_id: `c-${id}`, tool_code: 'planner', contract_version: '2', implementation_version: '3', schema_fingerprint: 'f', parameters, ...more}]});
    const PLAN = {request_id: 'r-recorded', results: [{correlation_id: 'c-recorded', tool_code: 'planner', status: 'success', execution_id: 'e', result: {orders: [1], note: 'c-recorded'}}], metrics: {}, success_count: 1};
    const recording = {...MANIFEST, answers: {[recordedKey('POST', url, batch('recorded', {operation: 'plan', target: 1}))]: 'plan.json'}};
    const tool = () => demo({manifest: recording, respond: async () => Response.json(PLAN)});
    const mine = (id: string) => ({...PLAN, request_id: `r-${id}`, results: [{...PLAN.results[0], correlation_id: `c-${id}`}]});
    const linesOf = async (response: Response) =>
        (await response.text())
            .split('\n')
            .filter(Boolean)
            .map((line) => JSON.parse(line) as {kind: string});

    it('gives the recorded plan under the numbers of the request, and rewrites nothing else', async () => {
        const {board, fetch} = tool();
        expect(await (await fetch(url, sent('POST', batch('a', {operation: 'plan', target: 1})))).json()).toEqual(mine('a'));
        expect(board.notice).toBeNull();
        expect(await (await fetch(url, sent('POST', batch('b', {operation: 'plan', target: 99})))).json()).toEqual(mine('b'));
        expect(board.notice).toEqual({kind: 'example'});
    });

    it.each(['', '?pausable=true'])('line by line%s, says it is running and ends with the result, never with a pause', async (query) => {
        const {fetch, log} = tool();
        const response = await fetch(`${url}/stream${query}`, sent('POST', batch('s', {operation: 'plan', target: 99})));
        expect(response.headers.get('content-type')).toContain('ndjson');
        expect(await linesOf(response)).toEqual([
            {kind: 'progress', correlation_id: 'c-s', phase: 'demo', step: null, total: null},
            {kind: 'result', response: mine('s')},
        ]);
        expect(log).toEqual([expect.objectContaining({outcome: 'nearest', url: `${url}/stream${query}`})]);
    });

    it('of an operation or a version nobody recorded is refused, and so is an answer to a pause', async () => {
        const {fetch} = tool();
        for (const body of [batch('x', {operation: 'explain'}), batch('x', {operation: 'plan'}, {contract_version: '9'})]) for (const path of [url, `${url}/stream`]) expect(await refusalCode(await fetch(path, sent('POST', body)))).toBe('demo_not_recorded');
        expect(await refusalCode(await fetch('/api/v1/tools/rounds/e', sent('POST', {answer: 'continue'})))).toBe('demo_read_only');
    });
});

describe('a write', () => {
    it.each([
        ['POST', '/api/v1/brokers'],
        ['PATCH', '/api/v1/assets'],
        ['DELETE', '/api/v1/transactions?ids=1'],
        ['PATCH', PREFERENCES],
        ['DELETE', '/api/v1/brokers'],
        ['POST', '/api/v1/auth/logout'],
        ['POST', '/api/v1/transactions/commit'],
        ['POST', '/api/v1/tools/rounds/1'],
        ['POST', '/api/v1/brokers/import/upload'],
        ['POST', '/api/v1/written/tomorrow'],
    ])('%s %s is refused', async (method, url) => {
        const {fetch, log, nativeFetch} = demo();
        const response = await fetch(url, sent(method, {name: 'invented'}));
        expect(response.status).toBe(403);
        expect(await refusalCode(response)).toBe('demo_read_only');
        expect(log).toEqual([{outcome: 'refused', method, url}]);
        expect(nativeFetch).not.toHaveBeenCalled();
    });

    it.each([
        ['POST', '/api/v1/settings/cache/clear-all'],
        ['PUT', '/api/v1/settings/plugins/yfinance'],
        ['POST', '/api/v1/users/invites'],
        ['PATCH', '/api/v1/users/2'],
        ['POST', '/api/v1/users/1/onboarding/reset'],
    ])("of the administration, %s %s, is refused in the demo's words, and the bar says it", async (method, url) => {
        const {fetch, log, board} = demo({language: 'it'});
        const response = await fetch(url, sent(method, {name: 'invented'}));
        // Not 403, nor a code: the app would say that only an administrator can, or show the code.
        expect(response.status).toBe(400);
        expect(await response.json()).toEqual({detail: 'Nella demo non è possibile salvare'});
        expect(board.notice).toEqual({kind: 'read_only'});
        expect(log).toEqual([{outcome: 'refused', method, url}]);
    });

    // The Backup tab reads a code, never a text: the backup routes and the global settings (its two rules and the space
    // limit are saved there) name it, and keep the sentence for whoever reads the message.
    it.each([
        ['PATCH', '/api/v1/settings/global/bulk'],
        ['POST', '/api/v1/backup/instance'],
        ['DELETE', '/api/v1/backup/instance/jobs/one'],
        ['PUT', '/api/v1/backup/restore/upload'],
        ['POST', '/api/v1/backup/restore/upload/from-backup'],
    ])('of %s %s is refused with the code the Backup tab reads, and the sentence', async (method, url) => {
        const {fetch, log, board} = demo({language: 'it'});
        const response = await fetch(url, sent(method, {name: 'invented'}));
        expect(response.status).toBe(400);
        expect(await response.json()).toEqual({detail: {code: 'demo_read_only', message: 'Nella demo non è possibile salvare'}});
        expect(board.notice).toEqual({kind: 'read_only'});
        expect(log).toEqual([{outcome: 'refused', method, url}]);
    });

    it('is refused even when an answer was recorded for it', async () => {
        const {fetch, nativeFetch} = demo();
        expect((await fetch('/api/v1/auth/login', sent('POST', {}))).status).toBe(403);
        expect(nativeFetch).not.toHaveBeenCalled();
    });

    it('of a preference is accepted, and the next read shows it', async () => {
        const {fetch, log} = demo();
        const written = await fetch(PREFERENCES, sent('PUT', {theme: 'dark'}));
        expect(written.status).toBe(200);
        expect(await written.json()).toEqual({theme: 'dark', language: 'en', updated_at: '2027-02-11T10:00:00Z'});
        await fetch(PREFERENCES, sent('PUT', {language: 'it'}));
        expect(await (await fetch(PREFERENCES)).json()).toEqual({theme: 'dark', language: 'it', updated_at: '2027-02-11T10:00:00Z'});
        expect(log).toEqual([
            {outcome: 'accepted', method: 'PUT', url: PREFERENCES},
            {outcome: 'accepted', method: 'PUT', url: PREFERENCES},
            {outcome: 'recorded', method: 'GET', url: PREFERENCES},
        ]);
    });

    it('of a preference stays in its own page', async () => {
        await demo().fetch(PREFERENCES, sent('PUT', {theme: 'dark'}));
        expect(await (await demo().fetch(PREFERENCES)).json()).toMatchObject({theme: 'light'});
    });

    it('of a preference is refused when no preferences were recorded', async () => {
        const {fetch} = demo({manifest: {...MANIFEST, answers: {}}});
        expect((await fetch(PREFERENCES, sent('PUT', {theme: 'dark'}))).status).toBe(403);
    });
});

/** The shapes the generated client knows: a quiet answer it refuses would be an error on the page. */
const SCHEMAS: Record<string, {parse(answer: unknown): unknown}> = {
    '/api/v1/assets/prices/sync': schemas.FABulkRefreshResponse,
    '/api/v1/fx/currencies/sync': schemas.FXSyncBulkResponse,
    '/api/v1/assets/profile/refresh': schemas.FAProfileRefreshResponse,
    '/api/v1/transactions/validate': schemas.TXBatchResponse,
};

it.each([
    {method: 'POST', url: '/api/v1/assets/prices/current', body: {asset_ids: [1, 2]}, answer: {results: [], success_count: 0, errors: []}},
    {method: 'POST', url: '/api/v1/assets/prices/current?range_start=2027-02-22', body: {asset_ids: [1]}, answer: {results: [], success_count: 0, errors: []}},
    {
        method: 'POST',
        url: '/api/v1/assets/prices/sync',
        body: [{asset_id: 4, date_range: {start: 'resume', end: '2027-02-11'}}],
        answer: {results: [{asset_id: 4, status: 'ok', points_fetched: 0, points_changed: 0, errors: [], inserted_count: 0, updated_count: 0, events_fetched: 0, events_changed: 0}], success_count: 1, errors: [], date_range: null, total_points_changed: 0},
    },
    {
        method: 'POST',
        url: '/api/v1/fx/currencies/sync',
        body: {pairs: ['EUR-USD'], start: 'min', end: '2027-02-11'},
        answer: {results: [{pair: 'EUR-USD', status: 'ok', points_fetched: 0, points_changed: 0, errors: []}], success_count: 1, errors: [], date_range: {start: 'min', end: '2027-02-11'}, total_points_changed: 0},
    },
    {method: 'POST', url: '/api/v1/assets/profile/refresh', body: [4], answer: {results: [{asset_id: 4, written: [], outcomes: [], error: null, enrichers_read: 0}]}},
    {method: 'POST', url: '/api/v1/transactions/validate', body: {creates: [{quantity: '3'}]}, answer: {results: [], success_count: 0, errors: [], committed: false, issues: [], warnings: [], wac_results: null}},
    {method: 'GET', url: '/api/v1/system/price-refresh', answer: {state: 'idle', last_refreshed: false}},
    {method: 'GET', url: '/api/v1/system/latest-release?manual=true', answer: {status: 'disabled', version: null, tag: null, url: null, name: null}},
])('$method $url hears that there is nothing new, in the words of the backend', async ({method, url, body, answer}) => {
    const {fetch, log, nativeFetch} = demo();
    const response = await fetch(url, sent(method, body));
    expect(response.status).toBe(200);
    const heard = await response.json();
    expect(heard).toEqual(answer);
    expect(() => SCHEMAS[url.split('?')[0]]?.parse(heard)).not.toThrow();
    expect(log).toEqual([{outcome: 'quiet', method, url}]);
    expect(nativeFetch).not.toHaveBeenCalled();
});

describe('a request outside the API', () => {
    it.each([
        {form: 'a string', input: () => 'https://elsewhere.example/api/v1/brokers'},
        {form: 'a URL', input: () => new URL('https://elsewhere.example/font.woff2')},
        {form: 'a Request', input: () => new Request('https://elsewhere.example/hook', {method: 'POST', body: '{}'})},
        {form: 'the same host on another port', input: () => `${ORIGIN}:8443/api/v1/brokers`},
        {form: 'an address without its scheme', input: () => '//elsewhere.example/api/v1/brokers'},
    ])('to another site never leaves: $form', async ({input}) => {
        const {fetch, log, nativeFetch} = demo();
        await expect(fetch(input())).rejects.toBeInstanceOf(TypeError);
        expect(nativeFetch).not.toHaveBeenCalled();
        expect(log).toEqual([expect.objectContaining({outcome: 'external', url: expect.stringContaining('example')})]);
    });

    it.each(['/data/world.json', `${ORIGIN}/data/world.json`, '/apiary.json', 'data:application/json,{}', 'blob:https://demo.example/0-1'])('goes to the real fetch, as it was asked: %s', async (input) => {
        const {fetch, log, nativeFetch} = demo();
        const init = {headers: {accept: 'application/json'}};
        expect(await (await fetch(input, init)).text()).toBe(NATIVE);
        expect(nativeFetch.mock.calls).toEqual([[input, init]]);
        expect(log).toEqual([]);
    });
});

describe('an aborted request', () => {
    it('rejects before anything is read', async () => {
        const {fetch, log, nativeFetch} = demo();
        const signal = AbortSignal.abort();
        await expect(fetch('/api/v1/brokers', {signal})).rejects.toMatchObject({name: 'AbortError'});
        await expect(fetch(new Request(`${ORIGIN}/api/v1/brokers`, {signal}))).rejects.toMatchObject({name: 'AbortError'});
        expect(nativeFetch).not.toHaveBeenCalled();
        expect(log).toEqual([]);
    });

    it('rejects when it is aborted while the file is on its way', async () => {
        const {fetch, nativeFetch} = demo();
        const file = Promise.withResolvers<Response>();
        nativeFetch.mockReturnValueOnce(file.promise);
        const controller = new AbortController();
        const asked = fetch('/api/v1/brokers', {signal: controller.signal});
        await vi.waitFor(() => expect(nativeFetch).toHaveBeenCalledOnce());
        controller.abort();
        file.resolve(Response.json(CONTENT['brokers.json']));
        await expect(asked).rejects.toMatchObject({name: 'AbortError'});
        // The file is good for the next question.
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect(nativeFetch).toHaveBeenCalledOnce();
    });
});

describe('the weights of today of some assets', () => {
    const SOURCE = '/api/v1/portfolio/allocation-source';
    const COMPUTE = '/api/v1/tools/compute';
    const weights = (asset_ids: number[], more: object = {}) => ({as_of: '2027-02-11', target_currency: 'EUR', requested_sections: ['assets', 'current_distribution'], broker_ids: [1, 2], asset_ids, fx_pairs: [], ...more});
    const calculation = (amount: string) => ({request_id: 'a', items: [{correlation_id: 'a', tool_code: 'pac_allocator', contract_version: '1', parameters: {operation: 'plan', amount}}]});
    const manifest: DemoManifest = {
        ...MANIFEST,
        currencies: ['EUR', 'USD'],
        weightSets: [[4, 7, 12], [4]],
        answers: {...MANIFEST.answers, [recordedKey('POST', SOURCE, weights([12, 4, 7]))]: 'brokers.json', [recordedKey('POST', COMPUTE, calculation('100'))]: 'plan.json'},
    };
    const respond = (async (input: RequestInfo | URL) => (String(input).endsWith('plan.json') ? Response.json({request_id: 'recorder', results: [{correlation_id: 'recorder', status: 'success'}]}) : serve(input))) as typeof fetch;
    const ask = async (body: object, one = demo({manifest, respond})) => ({...one, response: await one.fetch(SOURCE, sent('POST', body))});
    const outcomes = (log: Array<{outcome: string}>) => log.map(({outcome}) => outcome);

    it('are those of a recorded set, in whatever order it is ticked', async () => {
        const {board, log, response} = await ask(weights([7, 12, 4]));
        expect([response.status, board.notice, outcomes(log)]).toEqual([200, null, ['recorded']]);
    });

    it('of any other set are left out by choice, and the bar says it until the visitor goes on and calculates', async () => {
        const {board, fetch, log, response} = await ask(weights([4, 7]));
        expect([response.status, await refusalCode(response)]).toEqual([404, 'demo_not_recorded']);
        expect([board.notice, outcomes(log)]).toEqual([{kind: 'missing'}, ['left_out']]);
        expect((await fetch(COMPUTE, sent('POST', calculation('250')))).status).toBe(200);
        expect(board.notice).toEqual({kind: 'example'});
    });

    it('give the bar back to a calculation made before them too', async () => {
        const {board, fetch} = demo({manifest, respond});
        const calculate = () => fetch(COMPUTE, sent('POST', calculation('250')));
        await calculate();
        await fetch(SOURCE, sent('POST', weights([4, 7])));
        expect(board.notice).toEqual({kind: 'missing'});
        await calculate();
        expect(board.notice).toEqual({kind: 'example'});
    });

    it.each<[string, object, DemoManifest]>([
        ['a ready set in some brokers', weights([4, 7, 12], {broker_ids: [2]}), manifest],
        ['a ready set in the other currency', weights([4], {target_currency: 'USD'}), manifest],
        ['a recording that does not say its sets', weights([4, 7]), {...manifest, weightSets: undefined}],
        ['the prices of the same assets', weights([4, 7], {requested_sections: ['assets', 'prices']}), manifest],
    ])('%s: it is a hole', async (_case, body, recording) => {
        const {board, log, response} = await ask(body, demo({manifest: recording, respond}));
        expect([response.status, board.notice, outcomes(log)]).toEqual([404, {kind: 'missing'}, ['unknown']]);
    });
});

it.each([
    ['asset', '/api/v1/assets/prices/query'],
    ['fx', '/api/v1/fx/currencies/convert'],
])('an indicator tried in the settings (%s) is left out by choice: no hole, and the bar says it until the page shows its own', async (domain, url) => {
    const {board, fetch, log, nativeFetch} = demo();
    const response = await fetch('/api/v1/signals/preview', sent('POST', {domain, points: [{date: '2027-02-11', value: 1}], signals: [{instance_id: 'a', signal_code: 'EMA', params: {}}]}));
    expect([response.status, await refusalCode(response)]).toEqual([404, 'demo_not_recorded']);
    expect(board.notice).toEqual({kind: 'missing'});
    expect(log.map(({outcome}) => outcome)).toEqual(['left_out']);
    expect(nativeFetch).not.toHaveBeenCalled();
    board.answered(board.ask(), [[`${url} signals`, null]]);
    expect(board.notice).toBeNull();
});

describe('a recorded file', () => {
    const summary = sent('POST', {...REPORT_AGAIN, include_history: false, include_allocation_history: false});
    const history = sent('POST', {...REPORT_AGAIN, max_points: 40, include_summary: false});

    it('is read once for two questions asked together, and for a later one', async () => {
        const {fetch, nativeFetch} = demo();
        const [first, second] = await Promise.all([fetch(REPORT, summary), fetch(REPORT, history)]);
        expect(await first.json()).toMatchObject({summary: {net: '100.00'}, history: null, range: null});
        expect(await second.json()).toMatchObject({summary: null, history: [{date: '2027-02-11'}]});
        // Cut from the recording every time, never from the last answer.
        expect(await (await fetch(REPORT, history)).json()).toMatchObject({history: [{date: '2027-02-11'}]});
        expect(nativeFetch).toHaveBeenCalledOnce();
    });

    it.each([
        {failure: 'the network is down', fail: () => Promise.reject(new TypeError('Failed to fetch'))},
        {failure: 'the site answers an error', fail: () => Promise.resolve(new Response('', {status: 503}))},
    ])('is read again after a read that failed because $failure', async ({fail}) => {
        const {fetch, nativeFetch, gone} = demo();
        nativeFetch.mockImplementationOnce(fail);
        await expect(fetch('/api/v1/brokers')).rejects.toBeInstanceOf(TypeError);
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect(nativeFetch).toHaveBeenCalledTimes(2);
        expect(gone, 'the site is still the one of this page').not.toHaveBeenCalled();
    });

    it('that the site does not have any more is told: the page is of an older recording', async () => {
        const {board, fetch, log, nativeFetch, gone} = demo();
        nativeFetch.mockResolvedValueOnce(new Response('', {status: 404}));
        await expect(fetch('/api/v1/brokers'), 'never a refusal, which a page keeps as «there is none»').rejects.toBeInstanceOf(TypeError);
        expect(gone).toHaveBeenCalledOnce();
        expect(board.notice).toEqual({kind: 'missing'});
        expect(
            log.map(({outcome}) => outcome),
            'a hole for whoever checks the site',
        ).toEqual(['unknown']);
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect(board.notice).toBeNull();
    });
});
