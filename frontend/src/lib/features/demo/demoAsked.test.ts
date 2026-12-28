/**
 * What the recorder of the public demo sends (`e2e/fixtures/demoRecorder.ts`), against the API it sends it to: every kind
 * of question a page asks, at every ready period and for every choice, without a server. A 422 shows up here first.
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';
import {computeStartDate} from '$lib/components/ui/date/datePresets';
import {buildRiskAnalyticRequest, buildRiskQueryRequest} from '$lib/features/risk/riskRequest';
import {DemoRecorder, DemoVisit} from '../../../../e2e/fixtures/demoRecorder';
import {requestProblem} from '../../../../scripts/demo/checks.mjs';
import {PERIODS} from '../../../../scripts/demo/parts.mjs';
import {PENDING_START, periodQuestions} from '../../../../scripts/demo/vary.mjs';
import {weightQuestions} from '../../../../scripts/demo/weights.mjs';
import {READS_BY_POST} from './demoBackend';
import type {DemoRequest} from './demoKey';

const API = JSON.parse(readFileSync(new URL('../../api/openapi.json', import.meta.url), 'utf8'));
const problem = (request: DemoRequest): string | null => requestProblem(request, API);
const post = (path: string, body: unknown): DemoRequest => ({method: 'POST', url: `/api/v1/${path}`, body});

const TODAY = new Date().toLocaleDateString('sv');
const FIRST_DAY = '2025-11-17';
const BROKERS = [1, 2, 3];
const INDEX = 9;
const start = computeStartDate('3M');
const days = {start, end: TODAY};
const portfolio = {broker_ids: BROKERS, date_range: days, target_currency: 'EUR'};
const analytic = (code: string, parameters: Parameters<typeof buildRiskAnalyticRequest>[2] = {}) => buildRiskAnalyticRequest(code, code, parameters);
const risk = (...analytics: Array<ReturnType<typeof analytic>>) => post('risk/query', buildRiskQueryRequest({scope: {kind: 'portfolio', broker_ids: BROKERS}, dateStart: start, dateEnd: TODAY, targetCurrency: 'EUR', mode: 'historical', analytics}));

/** One question of each kind, as a page opened on three months writes it. */
const ASKED: DemoRequest[] = [
    post('portfolio/report', {...portfolio, include_history: true}),
    post('portfolio/positions-series', {...portfolio, positions: [{asset_id: 4, broker_id: 1}]}),
    post('portfolio/allocation', {...portfolio, dimension: 'sector', include_history: true}),
    post('portfolio/lots/analysis', {asset_id: 4, broker_ids: BROKERS, date_range: days, requested_analyses: ['LOT_SUMMARY']}),
    risk(analytic('historical_kpi'), analytic('historical_var')),
    risk(analytic('comparison', {comparison_asset_id: INDEX})),
    risk(analytic('trajectory_benchmark', {window_days: 91, comparison_asset_id: INDEX})),
    risk(analytic('yearly_returns')),
    post('risk/eligibility', {asset_ids: [4, INDEX], date_range: days, target_currency: 'EUR'}),
    post('assets/prices/query', [{asset_id: 4, date_range: days, include_price: true, include_events: true, signals: []}]),
    post('assets/events/query', [{asset_id: 4, date_range: days}]),
    post('assets/profile/query', [{asset_id: 4, date_range: days}]),
    post('assets/coupons/query', {asset_ids: [4], date_range: days}),
    post('assets/prices/period-changes', [{asset_id: 4, as_of: TODAY, range_start: start}]),
    post('fx/currencies/convert', [{from_amount: {code: 'EUR', amount: '1'}, to: 'USD', date_range: days, signals: []}]),
    post('fx/currencies/period-changes', [{base: 'EUR', quote: 'USD', as_of: TODAY, range_start: start}]),
];
/** Asked as the page wrote them: nothing in them follows the period. */
const NEVER_VARIED = ['/api/v1/portfolio/allocation-source', '/api/v1/tools/compute'];

describe('the questions of the recording', () => {
    it('are tried here, every kind the demo answers but the ones no choice changes', () => {
        const tried = new Set([...ASKED.map(({url}) => url), ...NEVER_VARIED, '/api/v1/ai-export/snapshot']);
        expect([...READS_BY_POST].filter((url) => !tried.has(url))).toEqual([]);
        expect(ASKED.map(problem).filter(Boolean), 'the examples are good themselves').toEqual([]);
    });

    it('are all ones the API reads, at every period, for every group of brokers, currency and index', async () => {
        const sent: DemoRequest[] = [];
        // It answers as little as the recorder needs: only what it is asked is looked at.
        const backend = {
            async fetch(url: string, {method, data}: {method: string; data: {analytics?: Array<{instance_id: string}>}}) {
                sent.push({method, url, body: data});
                const answer = url.includes('/risk/') ? {items: (data.analytics ?? []).map(({instance_id}) => ({instance_id}))} : null;
                return {status: () => (answer ? 200 : 404), text: async () => JSON.stringify(answer ?? {detail: {code: 'none'}})};
            },
        };
        const starts: Record<string, string> = Object.fromEntries(PERIODS.map((preset) => [preset, computeStartDate(preset)]));
        const frame = {recordedOn: TODAY, periods: PERIODS.map((name) => ({name, start: starts[name], ...(name === 'MAX' ? {firstDay: FIRST_DAY} : {})}))};
        const everything = {brokers: BROKERS, pairs: ['EUR/USD'], benchmarks: [4, 5, INDEX], positions: Array.from({length: 60}, (_one, index) => ({asset_id: index + 1, broker_id: BROKERS[index % 3]}))};
        const recorder = new DemoRecorder(backend as never, frame, everything, problem);
        recorder.section = {has: () => false, keep: () => {}, refuse: () => {}, recorded: () => ({answers: {}}), close: () => ({answers: 0, refusals: 0})};
        for (const currency of ['EUR', 'JPY']) {
            for (const preset of PERIODS) {
                const period = {starts: preset === 'MAX' ? ['min', FIRST_DAY, PENDING_START] : [starts[preset]], from: {currency: 'EUR', start, benchmark: INDEX}, currency, problem};
                for (const request of periodQuestions([{requests: ASKED, from: BROKERS, groups: [BROKERS, [2], [1, 3]], indexes: [INDEX, 5]}], period)) recorder.add(request);
                await recorder.flush();
            }
        }
        expect([...recorder.failures.keys()]).toEqual([]);
        const routes = new Set(sent.map(({url}) => url));
        expect(ASKED.map(({url}) => url).filter((url) => !routes.has(url))).toEqual([]);
        expect(new Set(sent.map(problem))).toEqual(new Set([null]));
    });

    it('of the weights of today are ones the API reads too, for every set, group of brokers and currency', () => {
        const page = post('portfolio/allocation-source', {as_of: TODAY, target_currency: 'EUR', requested_sections: ['assets', 'current_distribution'], broker_ids: BROKERS, asset_ids: [4], fx_pairs: []});
        expect(new Set(weightQuestions(page, {sets: [[4], [4, INDEX]], groups: [BROKERS, [2]], currencies: ['EUR', 'USD']}).map(problem))).toEqual(new Set([null]));
    });

    it('that cannot start at `min` are not asked so: a day follows', () => {
        const at = (from: string) => periodQuestions([{requests: ASKED, from: BROKERS, groups: [BROKERS], indexes: [INDEX]}], {starts: [from], from: {currency: 'EUR', start, benchmark: INDEX}, currency: 'EUR', problem}).map(({url}) => url);
        const left = new Set(ASKED.map(({url}) => url).filter((url) => !at('min').includes(url)));
        expect([...left].sort()).toEqual(['/api/v1/assets/events/query', '/api/v1/assets/prices/period-changes', '/api/v1/fx/currencies/period-changes', '/api/v1/risk/eligibility', '/api/v1/risk/query']);
        expect(at(FIRST_DAY)).toHaveLength(ASKED.length);
    });
});

describe('an asset the demo does not show', () => {
    const URL_OF = '/api/v1/assets/query';
    const all = [{id: 1}, {id: 2}];

    it('is not in the recorded list', async () => {
        const kept: unknown[] = [];
        const backend = {fetch: async () => ({status: () => 200, text: async () => JSON.stringify(all)})};
        const recorder = new DemoRecorder(backend as never, {recordedOn: TODAY, periods: []}, {brokers: BROKERS, pairs: [], benchmarks: [], positions: []}, () => null, new Set([2]));
        recorder.section = {has: () => false, keep: (_piece, answer) => void kept.push(answer), refuse: () => {}, recorded: () => ({answers: {}}), close: () => ({answers: 0, refusals: 0})};
        recorder.add({method: 'GET', url: URL_OF, body: null});
        await recorder.flush();
        expect(kept).toEqual([[{id: 1}]]);
    });

    it('is not in the list the visited page receives, so nothing is asked about it', async () => {
        let answered: ((route: unknown) => Promise<void>) | undefined;
        const page = {on: () => {}, setDefaultTimeout: () => {}, setDefaultNavigationTimeout: () => {}, route: async (_path: string, handler: typeof answered) => void (answered = handler)};
        const visit = new DemoVisit(page as never, new Set([2]));
        await visit.start();
        const given: Array<{json?: unknown}> = [];
        const request = {method: () => 'GET', url: () => `http://demo.invalid${URL_OF}`, postData: () => null};
        const answer = {status: () => 200, ok: () => true, headers: () => ({'content-type': 'application/json'}), text: async () => JSON.stringify(all)};
        await answered!({request: () => request, fetch: async () => answer, abort: async () => {}, fulfill: async (what: {json?: unknown}) => void given.push(what)});
        expect(given).toEqual([{response: answer, json: [{id: 1}]}]);
        expect(visit.seen.map((one) => one.answer)).toEqual([[{id: 1}]]);
    });
});

describe('a question the API would refuse', () => {
    const report = (more: object) => problem(post('portfolio/report', {...portfolio, ...more}));

    it('is named by its field, never by its value', () => {
        expect(problem(post('assets/events/query', [{asset_id: 4, date_range: {start: 'min', end: TODAY}}]))).toMatch(/events\/query: .*date_range\.start: not a day/);
        expect(problem(post('assets/events/query', [{date_range: days}]))).toMatch(/asset_id: missing/);
        expect(report({broker_ids: ['secret']})).toMatch(/broker_ids/);
        expect(report({broker_ids: ['secret']})).not.toContain('secret');
        expect(problem(post('risk/query', {scope: {kind: 'portfolio', broker_ids: BROKERS}, date_range: days, target_currency: 'EUR', mode: 'tomorrow', analytics: [analytic('historical_kpi')]}))).toMatch(/mode: not one of/);
    });

    it('does not stop the others: each is named, once, with how many times', async () => {
        const kept: string[] = [];
        const backend = {
            async fetch(url: string, {data}: {data: {asset_ids?: number[]}}) {
                const bad = data?.asset_ids?.[0] === 1;
                return {status: () => (bad ? 422 : 200), text: async () => JSON.stringify(bad ? {detail: [{loc: ['body', 'asset_ids'], type: 'too_short', input: 'secret'}]} : {items: []})};
            },
        };
        const recorder = new DemoRecorder(backend as never, {recordedOn: TODAY, periods: []}, {brokers: BROKERS, pairs: [], benchmarks: [], positions: []}, problem);
        recorder.section = {has: () => false, keep: (piece) => void kept.push(piece.key), refuse: () => {}, recorded: () => ({answers: {}}), close: () => ({answers: 0, refusals: 0})};
        for (const [asset, end] of [
            [1, TODAY],
            [2, TODAY],
            [1, start],
        ])
            recorder.add(post('risk/eligibility', {asset_ids: [asset], date_range: {start, end}, target_currency: 'EUR'}));
        await recorder.flush();
        expect(kept).toHaveLength(1);
        expect([...recorder.failures].map(([reason, {times}]) => [reason, times])).toEqual([['POST /api/v1/risk/eligibility → 422: body.asset_ids (too_short)', 2]]);
    });
});
