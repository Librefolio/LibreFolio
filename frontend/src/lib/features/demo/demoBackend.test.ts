/** demoBackend: the `fetch` of the static demo, over an invented recording and a spy in the place of the network. */
import {describe, expect, it, vi} from 'vitest';
import {createDemoBackend, type DemoManifest} from './demoBackend';
import {readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';

const ORIGIN = 'https://demo.example';
const REPORT = '/api/v1/portfolio/report';
const PREFERENCES = '/api/v1/settings/user';
const CATALOG = '/api/v1/risk/scenario-catalog';
const FILES = '/demo/answers/';

const RECORDING: DemoFrame = {
    recordedOn: '2027-02-11',
    periods: [{name: '1M', start: '2027-01-11'}],
    shiftDays: 0,
};
/** What the recorder calls a request made on the day of the recording. */
const recordedKey = (method: string, url: string, body: unknown = null) => readQuestion({method, url, body} satisfies DemoRequest, RECORDING).pieces[0].key;

const REPORT_AT_RECORDING = {broker_ids: [1, 2], date_range: {start: '2027-01-11', end: '2027-02-11'}};
/** The same card on 2027-03-31, when «today» in the demo is 2027-03-25: the month starts on its recorded day, moved. */
const REPORT_LATER = {broker_ids: [2, 1], date_range: {start: '2027-02-22', end: '2027-03-25'}, max_points: 300};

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

function demo({visitorToday = '2027-03-31', manifest = MANIFEST} = {}) {
    const nativeFetch = vi.fn<typeof fetch>(serve);
    const backend = createDemoBackend({manifest, visitorToday, origin: ORIGIN, nativeFetch, filesPath: FILES});
    return {...backend, nativeFetch};
}

const sent = (method: string, body?: unknown): RequestInit => ({method, ...(body === undefined ? {} : {body: JSON.stringify(body)})});
const refusalCode = async (response: Response) => ((await response.json()) as {detail: {code: string}}).detail.code;

describe('a recorded read', () => {
    it('is cut to what was asked and moved to today', async () => {
        const {fetch, log, nativeFetch, shift} = demo();
        expect(shift).toEqual({shiftDays: 42, clockLagDays: 6, today: '2027-03-25'});
        const response = await fetch(REPORT, sent('POST', {...REPORT_LATER, include_summary: false}));
        expect(response.status).toBe(200);
        expect(response.headers.get('content-type')).toContain('application/json');
        expect(await response.json()).toMatchObject({
            metadata: {as_of: '2027-03-25'},
            range: {start: '2027-02-22', end: '2027-03-25'},
            history: [{date: '2027-03-25'}],
            summary: null,
            cost_history: null,
        });
        expect(nativeFetch.mock.calls).toEqual([[`${FILES}report.json`]]);
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url: REPORT}]);
    });

    it('is not moved on the day of the recording', async () => {
        const {fetch} = demo({visitorToday: '2027-02-11'});
        expect(await (await fetch('/api/v1/brokers')).json()).toEqual(CONTENT['brokers.json']);
    });

    it.each([
        {form: 'a string', input: () => '/api/v1/brokers'},
        {form: 'a whole address', input: () => `${ORIGIN}/api/v1/brokers`},
        {form: 'a URL', input: () => new URL('/api/v1/brokers', ORIGIN)},
        {form: 'a Request', input: () => new Request(`${ORIGIN}/api/v1/brokers`)},
    ])('answers $form', async ({input}) => {
        const response = await demo().fetch(input());
        expect(await response.json()).toEqual([{id: 1, opened_on: '2026-03-25'}]);
    });

    it('reads the JSON body of a Request object', async () => {
        const {fetch, log} = demo();
        const response = await fetch(new Request(ORIGIN + REPORT, sent('POST', {...REPORT_LATER, include_history: false})));
        expect(response.status).toBe(200);
        expect(await response.json()).toMatchObject({summary: {net: '100.00'}, history: null});
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url: REPORT}]);
    });

    it('does not depend on the width of the screen', async () => {
        const {fetch} = demo();
        const [phone, desktop, unsized] = await Promise.all([120, 1400, undefined].map(async (max_points) => (await fetch(REPORT, sent('POST', {...REPORT_LATER, max_points}))).json()));
        expect(phone).toEqual(desktop);
        expect(phone).toEqual(unsized);
    });

    it.each(['2027-02-21', '2027-02-23', '2027-02-25'])('of a month that starts on %s, not on its recorded day moved, is not available', async (start) => {
        const {fetch} = demo();
        const response = await fetch(REPORT, sent('POST', {...REPORT_LATER, date_range: {start, end: '2027-03-25'}}));
        expect(await refusalCode(response)).toBe('demo_not_recorded');
    });

    it('takes a start counted from today only in the SD-0 proof, and says how far it was', async () => {
        const {fetch, log} = demo({manifest: {...MANIFEST, startTolerance: 3}});
        expect((await fetch(REPORT, sent('POST', {...REPORT_LATER, date_range: {start: '2027-02-25', end: '2027-03-25'}}))).status).toBe(200);
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url: REPORT, drifts: ['start: 1M +3']}]);
    });

    it('that the live app refused is refused in the same words, its days moved', async () => {
        const url = '/api/v1/risk/eligibility';
        const body = {detail: {code: 'TOO_SHORT', first_day: '2027-02-04'}};
        const {fetch, log} = demo({manifest: {...MANIFEST, refusals: {[recordedKey('POST', url, {asset_ids: [1]})]: {status: 422, body}}}});
        const response = await fetch(url, sent('POST', {asset_ids: [1]}));
        expect(response.status).toBe(422);
        expect(await response.json()).toEqual({detail: {code: 'TOO_SHORT', first_day: '2027-03-18'}});
        expect(log).toEqual([{outcome: 'recorded', method: 'POST', url}]);
    });

    it("of a replayed crisis keeps the days of the crisis and moves the portfolio's", async () => {
        const url = '/api/v1/risk/query';
        const crisis = {start: '2020-02-19', end: '2020-03-23'};
        const ask = (end: string) => ({date_range: {start: '2027-01-11', end}, analytics: [{parameters: {replay_range: crisis}}]});
        const answer = {analyzed_range: crisis, params: {replay_range: crisis}, composition_as_of: '2027-02-11'};
        const manifest = {...MANIFEST, answers: {[recordedKey('POST', url, ask('2027-02-11'))]: 'replay.json'}};
        const {fetch} = createDemoBackend({manifest, visitorToday: '2027-03-31', origin: ORIGIN, nativeFetch: async () => Response.json(answer), filesPath: FILES});
        const later = {...ask('2027-03-25'), date_range: {start: '2027-02-22', end: '2027-03-25'}};
        expect(await (await fetch(url, sent('POST', later))).json()).toEqual({...answer, composition_as_of: '2027-03-25'});
    });

    it('keeps the days of the crises where they are', async () => {
        expect(await (await demo().fetch(CATALOG)).json()).toEqual(CONTENT['catalog.json']);
    });
});

describe('a question nobody recorded', () => {
    it('is refused and logged with its key, never answered with another one', async () => {
        const {fetch, log, nativeFetch} = demo();
        const response = await fetch(REPORT, sent('POST', {...REPORT_LATER, target_currency: 'USD'}));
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

describe('a write', () => {
    it.each([
        ['POST', '/api/v1/brokers'],
        ['PATCH', '/api/v1/assets'],
        ['DELETE', '/api/v1/transactions?ids=1'],
        ['PUT', '/api/v1/settings/global'],
        ['PATCH', PREFERENCES],
        ['DELETE', '/api/v1/brokers'],
        ['POST', '/api/v1/auth/logout'],
        ['POST', '/api/v1/assets/prices/sync'],
        ['POST', '/api/v1/brokers/import/upload'],
        ['POST', '/api/v1/written/tomorrow'],
        ['POST', '/api/v1/users/1/onboarding/reset'],
    ])('%s %s is refused', async (method, url) => {
        const {fetch, log, nativeFetch} = demo();
        const response = await fetch(url, sent(method, {name: 'invented'}));
        expect(response.status).toBe(403);
        expect(await refusalCode(response)).toBe('demo_read_only');
        expect(log).toEqual([{outcome: 'refused', method, url}]);
        expect(nativeFetch).not.toHaveBeenCalled();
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
        expect(await written.json()).toEqual({theme: 'dark', language: 'en', updated_at: '2027-03-25T10:00:00Z'});
        await fetch(PREFERENCES, sent('PUT', {language: 'it'}));
        expect(await (await fetch(PREFERENCES)).json()).toEqual({theme: 'dark', language: 'it', updated_at: '2027-03-25T10:00:00Z'});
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

it.each([
    {method: 'POST', url: '/api/v1/assets/prices/current', body: {asset_ids: [1, 2]}, answer: {results: [], success_count: 0, errors: []}},
    {method: 'POST', url: '/api/v1/assets/prices/current?range_start=2027-02-22', body: {asset_ids: [1]}, answer: {results: [], success_count: 0, errors: []}},
    {method: 'GET', url: '/api/v1/system/price-refresh', answer: {state: 'idle', last_refreshed: false}},
    {method: 'GET', url: '/api/v1/system/latest-release?manual=true', answer: {status: 'disabled', version: null, tag: null, url: null, name: null}},
])('the poll $method $url hears that there is nothing new', async ({method, url, body, answer}) => {
    const {fetch, log, nativeFetch} = demo();
    const response = await fetch(url, sent(method, body));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual(answer);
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

describe('a recorded file', () => {
    const summary = sent('POST', {...REPORT_LATER, include_history: false, include_allocation_history: false});
    const history = sent('POST', {...REPORT_LATER, max_points: 40, include_summary: false});

    it('is read once for two questions asked together, and for a later one', async () => {
        const {fetch, nativeFetch} = demo();
        const [first, second] = await Promise.all([fetch(REPORT, summary), fetch(REPORT, history)]);
        expect(await first.json()).toMatchObject({summary: {net: '100.00'}, history: null, range: null});
        expect(await second.json()).toMatchObject({summary: null, history: [{date: '2027-03-25'}]});
        // Moved from the recording every time, never from the last answer.
        expect(await (await fetch(REPORT, history)).json()).toMatchObject({history: [{date: '2027-03-25'}]});
        expect(nativeFetch).toHaveBeenCalledOnce();
    });

    it.each([
        {failure: 'the network is down', fail: () => Promise.reject(new TypeError('Failed to fetch'))},
        {failure: 'the site answers an error', fail: () => Promise.resolve(new Response('', {status: 503}))},
    ])('is read again after a read that failed because $failure', async ({fail}) => {
        const {fetch, nativeFetch} = demo();
        nativeFetch.mockImplementationOnce(fail);
        await expect(fetch('/api/v1/brokers')).rejects.toBeInstanceOf(TypeError);
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect((await fetch('/api/v1/brokers')).status).toBe(200);
        expect(nativeFetch).toHaveBeenCalledTimes(2);
    });
});
