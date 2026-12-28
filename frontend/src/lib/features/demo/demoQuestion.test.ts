/** demoQuestion: which recorded answer a request asks for (its key), and what of that answer the page asked (its cut). */
import {describe, expect, it} from 'vitest';
import {addDays} from '$lib/utils/dateOnly';
import {ALLOCATION, readKey} from './demoKey';
import {POSITIONS, readQuestion, REPORT, TRANSACTIONS, wholeReportBody, type DemoFrame, type DemoRequest} from './demoQuestion';

type Json = Record<string, unknown>;

const RECORDING: DemoFrame = {
    recordedOn: '2027-02-11',
    periods: [
        {name: '1M', start: '2027-01-11'},
        {name: '3M', start: '2026-11-11'},
    ],
};

const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
const get = (url: string): DemoRequest => ({method: 'GET', url, body: null});
/** These routes have one recorded answer; the ones read entry by entry are in `demoBatch.test.ts`. */
const onlyPiece = (request: DemoRequest) => {
    const {pieces} = readQuestion(request, RECORDING);
    expect(pieces).toHaveLength(1);
    return pieces[0];
};
const keyOf = (request: DemoRequest) => onlyPiece(request).key;
const cutOf = (request: DemoRequest, recorded: unknown) => onlyPiece(request).cut(recorded);

const REPORT_BODY: Json = {broker_ids: [3, 1, 2], date_range: {start: '2026-11-11', end: '2027-02-11'}, target_currency: 'EUR'};
const reportKey = (change: Json = {}) => keyOf(post(REPORT, {...REPORT_BODY, ...change}));

describe('the key of a question', () => {
    it.each([-1, 1])('a start %i day off is another question', (days) => {
        expect(reportKey({date_range: {start: addDays('2026-11-11', days), end: '2027-02-11'}})).not.toBe(reportKey());
    });

    it('does not depend on the order of the clicks, in the filter of the allocation', () => {
        const asked = (filter: Json) => keyOf(post('/api/v1/portfolio/allocation', {dimension: 'sector', ...filter}));
        expect(asked({classes: ['STOCK', 'BOND'], types: ['ETF_STOCK', 'CRYPTO'], exclude_buckets: ['Other', 'Unknown'], exclude_asset_ids: [10, 9]})).toBe(asked({classes: ['BOND', 'STOCK'], types: ['CRYPTO', 'ETF_STOCK'], exclude_buckets: ['Unknown', 'Other'], exclude_asset_ids: [9, 10]}));
        expect(asked({classes: ['STOCK']})).not.toBe(asked({classes: ['STOCK', 'BOND']}));
    });

    it('is the same read back from its own words', () => {
        const key = reportKey({group_by: 'asset'});
        const {route, path, query, body} = readKey(key);
        expect({route, path, query}).toEqual({route: `POST ${REPORT}`, path: REPORT, query: []});
        expect(keyOf(post(path, body))).toBe(key);
        expect(readKey(keyOf(get('/api/v1/assets?b=2 3&a=1'))).query).toEqual(['a=1', 'b=2 3']);
    });

    it('does not depend on how the page draws', () => {
        expect(reportKey({max_points: 120})).toBe(reportKey());
        expect(reportKey({max_points: 900})).toBe(reportKey({max_points: 120}));
        expect(keyOf(get('/api/v1/fx/rates?pair=EURUSD&max_points=50'))).toBe(keyOf(get('/api/v1/fx/rates?pair=EURUSD')));
    });

    it('does not depend on the order of keys, ids and parameters, nor on an undefined value', () => {
        const reordered = {target_currency: 'EUR', date_range: {end: '2027-02-11', start: '2026-11-11'}, broker_ids: [1, 2, 3]};
        expect(keyOf(post(REPORT, reordered))).toBe(reportKey());
        expect(reportKey({broker_ids: [2, 3, 1]})).toBe(reportKey());
        expect(reportKey({group_by: undefined})).toBe(reportKey());
        expect(keyOf(get('/api/v1/assets?b=2&a=1'))).toBe(keyOf(get('/api/v1/assets?a=1&b=2')));
        expect(keyOf({...post(REPORT, REPORT_BODY), method: 'post'})).toBe(reportKey());
    });

    it('sorts ids as numbers and does not touch the request', () => {
        const body = {...REPORT_BODY, broker_ids: [10, 9, 2]};
        expect(keyOf(post(REPORT, body))).toContain('[2,9,10]');
        expect(body.broker_ids).toEqual([10, 9, 2]);
    });

    it('keeps the order of a list that is not of ids', () => {
        const asked = (names: string[]) => keyOf(post('/api/v1/risk/query', {analytics: names}));
        expect(asked(['var', 'drawdown'])).not.toBe(asked(['drawdown', 'var']));
    });

    it('is another one for each choice that changes the figures', () => {
        const keys = [
            reportKey(),
            reportKey({group_by: 'asset'}),
            reportKey({target_currency: 'USD'}),
            reportKey({broker_ids: [1, 2]}),
            reportKey({broker_ids: null}),
            reportKey({include_breakdown: true}),
            reportKey({date_range: {start: '2027-01-11', end: '2027-02-11'}}),
            reportKey({date_range: null}),
        ];
        expect(new Set(keys).size).toBe(keys.length);
    });

    it('tells the method and the route apart', () => {
        const url = '/api/v1/risk/query';
        expect(keyOf(post(url, null))).not.toBe(keyOf(get(url)));
        expect(keyOf(get('/api/v1/brokers'))).not.toBe(keyOf(get('/api/v1/assets')));
        expect(keyOf(get('/api/v1/assets?id=1'))).not.toBe(keyOf(get('/api/v1/assets?id=2')));
    });

    it('returns the whole answer for a route that is not cut', () => {
        const recorded = [{id: 1}, {id: 2}];
        expect(cutOf(get('/api/v1/brokers'), recorded)).toBe(recorded);
    });
});

describe('the report', () => {
    const SWITCHES: Record<string, string[]> = {
        include_summary: ['summary'],
        include_history: ['history', 'mwrr_line'],
        include_allocation_history: ['allocation_history'],
        include_positions_contribution: ['positions_contribution'],
        include_broker_pnl_history: ['broker_pnl_history'],
        include_pnl_candles: ['pnl_candles'],
        include_income_history: ['income_history'],
        include_cost_history: ['cost_history'],
        include_deposit_history: ['deposit_history'],
        include_acquisition_funding: ['acquisition_funding'],
        include_coupon_calendar: ['coupon_calendar'],
    };
    const STEP_SWITCHES = ['include_history', 'include_allocation_history', 'include_broker_pnl_history', 'include_pnl_candles'];
    const SECTIONS = Object.values(SWITCHES).flat();
    const ALL_OFF = Object.fromEntries(Object.keys(SWITCHES).map((name) => [name, false]));
    const RECORDED: Json = {
        metadata: {currency: 'EUR'},
        data_quality: {issues: []},
        range: {start: '2026-11-11', end: '2027-02-11'},
        ...Object.fromEntries(SECTIONS.map((field) => [field, {recorded: field}])),
    };
    const cut = (switches: Json) => cutOf(post(REPORT, {...REPORT_BODY, ...switches}), RECORDED) as Json;
    const present = (answer: Json) => SECTIONS.filter((field) => answer[field] !== null);

    it('brings the summary, the history and the allocations when no switch is named', () => {
        const answer = cut({});
        expect(present(answer).sort()).toEqual(['allocation_history', 'history', 'mwrr_line', 'summary']);
        expect(answer.range).toEqual(RECORDED.range);
        expect(answer.summary).toEqual(RECORDED.summary);
    });

    it.each(Object.keys(SWITCHES))('%s alone brings its own fields and nulls for the others', (name) => {
        const answer = cut({...ALL_OFF, [name]: true});
        expect(present(answer)).toEqual(SWITCHES[name]);
        expect(Object.keys(answer).sort(), 'a section not asked is null, not absent').toEqual(Object.keys(RECORDED).sort());
        expect(answer.metadata).toEqual(RECORDED.metadata);
        expect(answer.data_quality).toEqual(RECORDED.data_quality);
        expect(answer.range).toEqual(STEP_SWITCHES.includes(name) ? RECORDED.range : null);
    });

    it('adds a section to the default ones, and takes a default one away', () => {
        const answer = cut({include_cost_history: true, include_summary: false});
        expect(present(answer).sort()).toEqual(['allocation_history', 'cost_history', 'history', 'mwrr_line']);
    });

    it('leaves the recorded answer whole for the next question', () => {
        const before = structuredClone(RECORDED);
        cut(ALL_OFF);
        expect(RECORDED).toEqual(before);
    });

    it('asked in pieces or whole, is one question', () => {
        expect(reportKey(ALL_OFF)).toBe(reportKey());
        expect(keyOf(post(REPORT, wholeReportBody(REPORT_BODY)))).toBe(reportKey());
    });

    it('wholeReportBody switches every section on and keeps the rest of the question', () => {
        const body = {...REPORT_BODY, include_summary: false, include_breakdown: false, group_by: 'asset'};
        const before = structuredClone(body);
        const whole = wholeReportBody(body);
        expect(whole).toEqual({...body, ...Object.fromEntries(Object.keys(SWITCHES).map((name) => [name, true]))});
        expect(body).toEqual(before);
        expect(cut(whole)).toEqual(RECORDED);
    });
});

describe('the allocation', () => {
    const body: Json = {dimension: 'geography', broker_ids: [1, 2], target_currency: 'EUR'};
    const recorded: Json = {slices: [{key: 'ITA'}], history: [{date: '2027-01-11'}]};

    it('with its history or without is one question, asked with it', () => {
        const [wide, narrow] = [onlyPiece(post(ALLOCATION, {...body, include_history: true})), onlyPiece(post(ALLOCATION, body))];
        expect(narrow.key).toBe(wide.key);
        expect(narrow.ask.body).toEqual({...body, include_history: true});
        expect(keyOf(post(ALLOCATION, {...body, dimension: 'asset'}))).not.toBe(wide.key);
    });

    it('has a history only for who asks it', () => {
        const before = structuredClone(recorded);
        expect(cutOf(post(ALLOCATION, {...body, include_history: true}), recorded)).toEqual(recorded);
        expect(cutOf(post(ALLOCATION, body), recorded)).toEqual({...recorded, history: null});
        expect(cutOf(post(ALLOCATION, {...body, include_history: false}), recorded)).toEqual({...recorded, history: null});
        expect(recorded).toEqual(before);
    });
});

describe('the positions', () => {
    const series = (asset_id: number, broker_id: number | null) => ({key: {asset_id, broker_id}, points: [asset_id]});
    const RECORDED = {currency: 'EUR', series: [series(1, 10), series(1, 11), series(2, 10), series(3, null)]};
    const ask = (positions: unknown[]) => post(POSITIONS, {positions, date_range: {start: '2027-01-11', end: '2027-02-11'}});

    it('come back in the order asked, with the rest of the answer', () => {
        const positions = [
            {asset_id: 2, broker_id: 10},
            {broker_id: 11, asset_id: 1},
        ];
        expect(cutOf(ask(positions), RECORDED)).toEqual({currency: 'EUR', series: [series(2, 10), series(1, 11)]});
    });

    it('a position over every broker is found with a null broker or with none', () => {
        expect(cutOf(ask([{asset_id: 3, broker_id: null}]), RECORDED)).toEqual({currency: 'EUR', series: [series(3, null)]});
        expect(cutOf(ask([{asset_id: 3}]), RECORDED)).toEqual({currency: 'EUR', series: [series(3, null)]});
    });

    it('are null when one of them was not recorded', () => {
        expect(
            cutOf(
                ask([
                    {asset_id: 1, broker_id: 10},
                    {asset_id: 9, broker_id: 10},
                ]),
                RECORDED,
            ),
        ).toBeNull();
        expect(cutOf(ask([{asset_id: 2, broker_id: null}]), RECORDED), 'one broker is not every broker').toBeNull();
    });

    it('are one question whichever are asked, and another for another period', () => {
        const some = keyOf(ask([{asset_id: 1, broker_id: 10}]));
        expect(keyOf(ask([{asset_id: 2, broker_id: 10}]))).toBe(some);
        expect(keyOf(post(POSITIONS, {positions: [], date_range: {start: '2026-11-11', end: '2027-02-11'}}))).not.toBe(some);
    });
});

describe('the transactions', () => {
    const row = (id: number, broker_id: number, asset_id: number | null, date: string, parent_transaction_id: number | null = null) => ({id, broker_id, asset_id, date, parent_transaction_id});
    /** As the route lists them: the newest first. */
    const RECORDED = [row(7, 1, 50, '2027-02-11'), row(6, 2, 50, '2027-01-20'), row(5, 1, null, '2027-01-11', 4), row(4, 1, 51, '2027-01-11'), row(3, 2, null, '2027-01-10', 2), row(2, 2, 50, '2026-11-11'), row(1, 1, 51, '2026-11-10')];
    const idsOf = (query: string) => (cutOf(get(`${TRANSACTIONS}${query}`), RECORDED) as Array<{id: number}>).map(({id}) => id);

    it.each([
        {asked: 'everything', query: '', ids: [7, 6, 5, 4, 3, 2, 1]},
        {asked: 'a broker', query: '?broker_id=1', ids: [7, 5, 4, 1]},
        {asked: 'an asset', query: '?asset_id=50', ids: [7, 6, 2]},
        {asked: 'a broker and an asset', query: '?broker_id=2&asset_id=50', ids: [6, 2]},
        {asked: 'a period, its first and last day included', query: '?date_start=2026-11-11&date_end=2027-01-11', ids: [5, 4, 3, 2]},
        {asked: 'a period with no end', query: '?date_start=2027-01-11', ids: [7, 6, 5, 4]},
        {asked: 'an end with no start, which the route does not read', query: '?date_end=2026-11-11', ids: [7, 6, 5, 4, 3, 2, 1]},
        {asked: 'a broker with none', query: '?broker_id=99', ids: []},
        {asked: 'the charges of some parents', query: '?parent_ids=2&parent_ids=4', ids: [5, 3]},
        {asked: 'the charges of a parent that has none', query: '?parent_ids=7', ids: []},
        {asked: 'the charges of some parents at one broker', query: '?parent_ids=2&parent_ids=4&broker_id=2', ids: [3]},
        {asked: 'ids, in the order asked', query: '?ids=2&ids=7&ids=4', ids: [2, 7, 4]},
        {asked: 'ids beside filters that would exclude them', query: '?ids=6&ids=1&broker_id=1&asset_id=50&date_start=2027-02-01&parent_ids=4', ids: [6, 1]},
        {asked: 'an id that is not there', query: '?ids=99&ids=3', ids: [3]},
    ])('$asked', ({query, ids}) => {
        expect(idsOf(query)).toEqual(ids);
    });

    it('are one question for every filter the demo knows', () => {
        const whole = keyOf(get(TRANSACTIONS));
        for (const query of ['?broker_id=1', '?asset_id=50', '?date_start=2027-01-11&date_end=2027-02-11', '?ids=1&ids=2', '?parent_ids=4']) expect(keyOf(get(TRANSACTIONS + query)), query).toBe(whole);
    });

    it.each(['?types=BUY', '?limit=5', '?broker_id=1&tags=core', '?without_parent=true'])('with a filter the demo does not know (%s) are another question, answered whole', (query) => {
        expect(keyOf(get(TRANSACTIONS + query))).not.toBe(keyOf(get(TRANSACTIONS)));
        expect(idsOf(query)).toEqual(RECORDED.map(({id}) => id));
    });

    it('a write on the same address is another question', () => {
        expect(keyOf(post(TRANSACTIONS, []))).not.toBe(keyOf(get(TRANSACTIONS)));
    });
});

describe('a field outside the written list', () => {
    const range = {start: '2026-11-11', end: '2027-02-11'};
    const asked: Array<[string, Json]> = [
        [REPORT, {...REPORT_BODY}],
        [POSITIONS, {broker_ids: [1], date_range: range, positions: [{asset_id: 1, broker_id: 1}]}],
        ['/api/v1/portfolio/allocation', {broker_ids: [1], date_range: range, dimension: 'sector'}],
        ['/api/v1/portfolio/lots/analysis', {asset_id: 1, broker_ids: [1], requested_analyses: ['LOT_SUMMARY']}],
        ['/api/v1/portfolio/allocation-source', {broker_ids: [1], asset_ids: [1], as_of: range.end, requested_sections: ['assets'], fx_pairs: []}],
    ];

    it.each(asked)('%s: a field nobody knows, the ownership share spelled out and a query are other questions', (url, body) => {
        const recorded = keyOf(post(url, body));
        const others = [keyOf(post(url, {...body, apply_ownership_share: true})), keyOf(post(url, {...body, written_tomorrow: 1})), keyOf(post(`${url}?written_tomorrow=1`, body))];
        expect(new Set([recorded, ...others]).size).toBe(4);
    });

    // «Demo» owns its brokers whole: a broker's page, which counts them whole, and the Dashboard on that broker show the
    // same numbers. The site is not made if one differs (`readRecording`).
    it.each(asked)('%s: a broker counted whole is the question of the Dashboard, and it is asked as the page did', (url, body) => {
        const piece = onlyPiece(post(url, {...body, apply_ownership_share: false}));
        expect(piece.key).toBe(keyOf(post(url, body)));
        expect(piece.named.body).not.toHaveProperty('apply_ownership_share');
        expect(piece.ask.body).toMatchObject({apply_ownership_share: false});
    });

    it('so it is in the scope of a risk question, where the Dashboard spells the share out', () => {
        const risk = (scope: Json) => post('/api/v1/risk/query', {scope: {kind: 'portfolio', broker_ids: [1], ...scope}, date_range: range});
        const piece = onlyPiece(risk({apply_ownership_share: false}));
        expect(piece.key).toBe(keyOf(risk({apply_ownership_share: true})));
        expect(piece.ask).toEqual(risk({apply_ownership_share: false}));
        expect(piece.key).not.toBe(keyOf(risk({apply_ownership_share: true, broker_ids: [2]})));
    });

    it('elsewhere it stays in the question', () => {
        expect(keyOf(post('/api/v1/another', {apply_ownership_share: false}))).not.toBe(keyOf(post('/api/v1/another', {})));
    });

    it('keeps the breakdown by broker in the question: it changes the summary itself', () => {
        expect(reportKey({include_breakdown: true})).not.toBe(reportKey({include_breakdown: false}));
    });
});
