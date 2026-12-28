/**
 * demoParts: the answers given in part. The lots and the planners' copy are recorded whole; the risk laboratory is recorded
 * on two sets of assets. Each case asks a part, against an invented recorded answer.
 */
import {describe, expect, it} from 'vitest';
import {questionKey, type DemoRequest, type Json} from './demoKey';
import {createNearest} from './demoNearest';
import {joinComparisons, splitComparisons, cutLots, cutSource, isSourceCut, wholeLotsBody, wholeSourceBody, yearlyAlone} from './demoParts';
import {answerQuestion, readQuestion, wholeBody} from './demoQuestion';

const FRAME = {recordedOn: '2027-02-11', periods: []};
const keyOf = (url: string, body: Json) => readQuestion({method: 'POST', url, body}, FRAME).pieces[0].key;

describe('the lots', () => {
    const ofLots = (name: string) => [1, 2, 3].map((lot_id) => ({lot_id, name}));
    const method = (name: string) => ({
        lots: ofLots(`${name} lot`),
        reward_lot_groups: [{group: name}],
        gantt_segments: ofLots(`${name} segment`),
        lot_events: ofLots(`${name} event`),
        value_history: ofLots(`${name} value`),
        return_history: ofLots(`${name} return`),
        income_events: [{asset_event: name}],
    });
    const WHOLE = {
        asset_id: 5,
        market_price_history: [{date: '2027-02-11'}],
        broker_wac_history: [{broker_id: 1}],
        cumulative_wac_history: [{date: '2027-02-10'}],
        calculation_metadata: {computed_date_to: '2027-02-11', selected_lot_ids: null, requested_analyses: ['ALL'], matching_methods: ['FIFO', 'LIFO']},
        methods: {FIFO: method('FIFO'), LIFO: method('LIFO')},
    };
    const ask = (more: Json) => ({asset_id: 5, broker_ids: [1], ...more});
    const cut = (more: Json) => cutLots(WHOLE, ask(more)) as typeof WHOLE;

    it('of the first view: every lot, by the two methods, without what was not asked', () => {
        const answer = cut({requested_analyses: ['LOT_SUMMARY', 'EVENT_HISTORY', 'BROKER_WAC_HISTORY'], matching_methods: ['LIFO', 'FIFO']});
        expect(Object.keys(answer.methods)).toEqual(['LIFO', 'FIFO']);
        expect(answer.methods.FIFO).toEqual({...method('FIFO'), gantt_segments: null, value_history: null, return_history: null, income_events: null});
        expect(answer).toMatchObject({asset_id: 5, market_price_history: null, broker_wac_history: WHOLE.broker_wac_history, cumulative_wac_history: null});
    });

    it('of some lots ticked: their rows only, by the method asked', () => {
        const answer = cut({requested_analyses: ['VALUE_HISTORY', 'RETURN_HISTORY'], matching_methods: ['LIFO'], selected_lot_ids: [3, 1]});
        expect(answer.methods).toEqual({LIFO: {lots: null, reward_lot_groups: null, gantt_segments: null, lot_events: null, income_events: null, value_history: [ofLots('LIFO value')[0], ofLots('LIFO value')[2]], return_history: [ofLots('LIFO return')[0], ofLots('LIFO return')[2]]}});
        expect(answer.calculation_metadata).toEqual({computed_date_to: '2027-02-11', selected_lot_ids: [3, 1], requested_analyses: ['VALUE_HISTORY', 'RETURN_HISTORY'], matching_methods: ['LIFO']});
    });

    it('a method not named is FIFO, as on the route', () => {
        expect(Object.keys(cut({requested_analyses: ['LOT_SUMMARY']}).methods)).toEqual(['FIFO']);
    });

    it('have no answer for a lot, an analysis or a method the recording does not hold', () => {
        expect(cut({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1, 99]})).toBeNull();
        expect(cut({requested_analyses: ['WRITTEN_TOMORROW']})).toBeNull();
        expect(cut({requested_analyses: ['LOT_SUMMARY'], matching_methods: ['HIFO']})).toBeNull();
        expect(cut({requested_analyses: ['LOT_SUMMARY'], selected_lot_ids: [1]}), 'the sums of some lots are not in it').toBeNull();
    });

    it('are one question, which the recorder asks whole', () => {
        const url = '/api/v1/portfolio/lots/analysis';
        const first = ask({requested_analyses: ['LOT_SUMMARY'], matching_methods: ['FIFO', 'LIFO']});
        const whole = wholeLotsBody(ask({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1]}));
        expect(new Set([first, whole, ask({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1]})].map((body) => keyOf(url, body))).size).toBe(1);
        expect(whole.selected_lot_ids).toBeUndefined();
        expect(cutLots(WHOLE, whole)).toMatchObject({methods: WHOLE.methods});
        expect(keyOf(url, {...first, reward_allocation: 'spread'})).not.toBe(keyOf(url, first));
    });

    it('leave the recorded answer whole for the next question', () => {
        const before = structuredClone(WHOLE);
        cut({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [2]});
        expect(WHOLE).toEqual(before);
    });
});

describe('what the planners copy', () => {
    const asset = (id: number, active = true) => ({asset_id: `asset:${id}`, source_asset_id: id, active});
    const broker = (id: number) => ({broker_id: `broker:${id}`, source_broker_id: id});
    const holding = (asset_id: number, broker_id: number) => ({holding_id: `holding:asset:${asset_id}:broker:${broker_id}`, asset_id: `asset:${asset_id}`, broker_id: `broker:${broker_id}`});
    const issue = (section: string, entity_id: string) => ({code: 'x', path: {section, entity_id}});
    const pair = (name: string) => ({fx_quote_id: `fx:${name}:2027-02-11:aa`, pair: name});
    /** Asset 3 is off and held at broker 2; asset 4 is off and held nowhere; asset 12 must not be taken for 1. */
    const WHOLE = {
        snapshot: {as_of: '2027-02-11'},
        provenance: ['portfolio-ledger', 'market-data', 'broker-domain', 'saved-fx', 'runtime-wac'].map((name) => ({provenance_id: `source:${name}`})),
        assets: [asset(1), asset(2), asset(3, false), asset(4, false), asset(12)],
        brokers: [broker(1), broker(2)],
        holdings: [holding(1, 1), holding(1, 2), holding(3, 2)],
        cash_balances: [
            {cash_id: 'cash:broker:1:EUR', broker_id: 'broker:1'},
            {cash_id: 'cash:broker:2:EUR', broker_id: 'broker:2'},
        ],
        prices: [1, 2, 3, 4, 12].map((id) => ({price_id: `price:asset:${id}:2027-02-11`, asset_id: `asset:${id}`})),
        classifications: [{asset_id: 'asset:1'}, {asset_id: 'asset:12'}],
        wac_contexts: [{...holding(1, 1), wac_id: 'wac:asset:1:broker:1:2027-02-11:EUR'}],
        fx_quotes: [pair('EUR/USD'), pair('EUR/GBP')],
        current_distribution: null,
        issues: [issue('assets', 'asset:4'), issue('brokers', 'broker:1'), issue('brokers', 'broker:2'), issue('holdings', 'holding:asset:1:broker:2'), issue('fx_quotes', 'fx:EUR/GBP:2027-02-11:missing'), issue('prices', 'price:asset:12:2027-02-11'), {code: 'general', path: {}}],
    };
    const ask = (more: Json) => ({as_of: '2027-02-11', target_currency: 'EUR', requested_sections: ['assets', 'brokers', 'holdings', 'cash_balances', 'prices'], broker_ids: [1, 2], asset_ids: [1], fx_pairs: [], ...more});
    const cut = (more: Json) => cutSource(WHOLE, ask(more)) as typeof WHOLE;
    const ids = (rows: unknown[], field: string) => rows.map((row) => (row as Json)[field]);

    it('are the rows of the assets and brokers asked, with their issues', () => {
        const answer = cut({broker_ids: [1]});
        expect(ids(answer.assets, 'source_asset_id')).toEqual([1]);
        expect(ids(answer.brokers, 'source_broker_id')).toEqual([1]);
        expect(ids(answer.holdings, 'holding_id')).toEqual(['holding:asset:1:broker:1']);
        expect(ids(answer.cash_balances, 'cash_id')).toEqual(['cash:broker:1:EUR']);
        expect(ids(answer.prices, 'price_id')).toEqual(['price:asset:1:2027-02-11']);
        expect(answer.issues).toEqual([issue('brokers', 'broker:1'), {code: 'general', path: {}}]);
    });

    it('a section not asked is empty', () => {
        const answer = cut({requested_sections: ['holdings']});
        expect(answer.snapshot).toEqual(WHOLE.snapshot);
        expect([answer.assets, answer.brokers, answer.prices, answer.fx_quotes]).toEqual([[], [], [], []]);
        expect(answer.issues).toEqual([issue('holdings', 'holding:asset:1:broker:2'), {code: 'general', path: {}}]);
    });

    it.each([
        [['holdings'], ['portfolio-ledger']],
        [
            ['brokers', 'cash_balances'],
            ['portfolio-ledger', 'broker-domain'],
        ],
        [['classifications'], ['portfolio-ledger', 'market-data']],
        [['fx_quotes'], ['portfolio-ledger', 'saved-fx']],
        [['wac_contexts'], ['portfolio-ledger', 'saved-fx', 'runtime-wac']],
    ])('%j say where they come from, and nothing of the others', (requested_sections, from) => {
        expect(ids(cut({requested_sections}).provenance, 'provenance_id')).toEqual(from.map((name) => `source:${name}`));
    });

    it('with no asset named: the active ones, and those held in the brokers asked', () => {
        expect(ids(cut({asset_ids: null, broker_ids: [1]}).assets, 'source_asset_id')).toEqual([1, 2, 12]);
        expect(ids(cut({asset_ids: null, broker_ids: [2]}).assets, 'source_asset_id')).toEqual([1, 2, 3, 12]);
    });

    it('the rates are those of the pairs asked', () => {
        const answer = cut({requested_sections: ['fx_quotes'], fx_pairs: ['EUR/GBP']});
        expect(ids(answer.fx_quotes, 'pair')).toEqual(['EUR/GBP']);
        expect(answer.issues).toHaveLength(2);
        expect(cut({requested_sections: ['fx_quotes'], fx_pairs: ['EUR/USD']}).issues).toHaveLength(1);
    });

    it.each([
        ['an asset', {asset_ids: [1, 99]}],
        ['a broker', {broker_ids: [1, 9]}],
        ['a pair', {fx_pairs: ['EUR/SEK']}],
    ])('have no answer for %s the recording does not hold', (_case, more) => {
        expect(cut(more)).toBeNull();
    });

    it('are one question; the weights of today depend on the assets asked, and are another each time', () => {
        const url = '/api/v1/portfolio/allocation-source';
        const whole = wholeSourceBody(ask({}), [1, 2], ['EUR/USD', 'EUR/GBP']);
        expect(new Set([ask({}), ask({asset_ids: null, broker_ids: [1]}), whole].map((body) => keyOf(url, body))).size).toBe(1);
        expect(keyOf(url, ask({target_currency: 'USD'}))).not.toBe(keyOf(url, ask({})));
        const weights = (asset_ids: number[]) => ask({requested_sections: ['assets', 'current_distribution'], asset_ids});
        expect(isSourceCut(weights([1]))).toBe(false);
        expect(keyOf(url, weights([1]))).not.toBe(keyOf(url, weights([2])));
    });
});

describe('the laboratory, cut to the assets chosen', () => {
    const ASSETS = [1, 2, 3, 4, 5, 6];
    /** Asset 5 has a comma in its name: a list of names cannot be read back from one text. */
    const nameOf = (id: number) => (id === 5 ? 'Invented, Inc.' : `Invented ${id}`);
    const named = (ids: number[]) => ids.map(nameOf).join(', ');
    const LIST: DemoRequest = {method: 'GET', url: '/api/v1/assets/query', body: null};
    /** Asset 6 is the index of comparison, and one of the wide set. */
    const INDEX = 6;
    const WIDE = ASSETS;
    const OPENING = [1, 2, 3];

    const analytic = (analytic_code: string, parameters: Json = {}) => ({instance_id: analytic_code, analytic_code, parameters});
    const ANALYTICS = [
        analytic('correlation'),
        analytic('asset_set_kpi'),
        analytic('asset_set_var'),
        analytic('asset_set_drawdown'),
        analytic('asset_set_risk_return'),
        analytic('asset_set_comparison', {comparison_asset_id: INDEX}),
        analytic('stress', {method: 'historical_replay', replay_range: {start: '2020-02-19', end: '2020-03-23'}}),
        analytic('trajectory_positions', {comparison_asset_id: INDEX}),
        analytic('trajectory_ratios', {comparison_asset_id: INDEX}),
        analytic('trajectory_benchmark', {comparison_asset_id: INDEX}),
    ];
    const ask = (asset_ids: number[], analytics = ANALYTICS): DemoRequest => ({method: 'POST', url: '/api/v1/risk/query', body: {scope: {kind: 'asset_set', asset_ids}, date_range: {start: '2026-02-11', end: '2027-02-11'}, target_currency: 'EUR', mode: 'historical', analytics}});

    const rows = (ids: number[]) => ids.map((asset_id) => ({asset_id, figure: asset_id / 10}));
    const subjects = (ids: number[], of: (id: number) => Json) => Object.fromEntries(ids.map((id) => [`asset:${id}`, of(id)]));
    const outputOf = (code: string, ids: number[]): Json => {
        if (code === 'correlation') return {kind: 'matrix', asset_ids: ids, cells: ids.flatMap((row_asset_id) => ids.map((column_asset_id) => ({row_asset_id, column_asset_id})))};
        if (code === 'asset_set_comparison') return {kind: 'comparison_set', comparison_asset_id: INDEX, items: rows(ids.filter((id) => id !== INDEX))};
        if (code === 'stress') return {kind: 'stress', method: 'historical_replay', portfolio_return: null, impacts: rows(ids)};
        if (code === 'trajectory_positions') return {kind: 'trajectory_positions', instants: ['2027-02-05'], subjects: subjects(ids, (asset_id) => ({asset_id, label: nameOf(asset_id), role: 'asset', points: {}}))};
        if (code === 'trajectory_ratios') return {kind: 'trajectory_ratios', instants: ['2027-02-05'], subjects: subjects(ids, () => ({points: {}}))};
        if (code === 'trajectory_benchmark')
            return {
                kind: 'trajectory_benchmark',
                instants: ['2027-02-05'],
                subjects: subjects(
                    ids.filter((id) => id !== INDEX),
                    () => ({points: {}}),
                ),
            };
        return {kind: `${code}_output`, items: rows(ids)};
    };

    const warning = (ids: number[], more: Json = {}) => ({code: 'assets_excluded', message: 'x', details: {asset_ids: ids, reason: 'missing_price'}, message_i18n_key: 'risk.warnings.x', message_params: {names: named(ids), count: ids.length}, ...more});
    const about = (id: number) => ({code: 'comparison', message: 'x', details: {asset_id: id}, message_i18n_key: 'risk.warnings.y', message_params: {names: nameOf(id), count: 1}});
    const OF_THE_SET = {code: 'window', message: 'x', details: {start: '2026-03-01'}, message_i18n_key: 'risk.warnings.z', message_params: {start: '2026-03-01'}};
    const stale = (ids: number[]) => ({domain: 'asset', code: 'STALE_PRICE', message_params: {count: ids.length}, count: ids.length, affected_asset_ids: ids, affected_asset_names: ids.map(nameOf), cta_action: 'sync_asset_prices', cta_target: String(ids[0])});
    const RATE = {domain: 'forex', code: 'MISSING_FX_RATES', message_params: {count: 1}, count: 1, affected_asset_ids: [], affected_fx_pairs: ['EUR-USD'], cta_target: 'EUR-USD'};

    /** A recorded answer over `ids`, with every place of the envelope that can name an asset. */
    const recordedOver = (ids: number[]) => ({
        items: ANALYTICS.map(({instance_id, analytic_code}) => ({
            instance_id,
            analytic_code,
            status: 'partial',
            output: outputOf(analytic_code, ids),
            metadata: {
                scope_reference: `asset_set:${ids.join()}`,
                excluded_assets: [{asset_id: 3, reason: 'missing_price'}],
                historical_replay_audit: {excluded_assets: [{asset_id: 3, reason: 'manual_exclusion'}], proxy_assets: [], suggested_range: {start: '2020-03-01', end: '2020-03-23'}, suggested_range_recovers: [3]},
            },
            warnings: [warning([3, 5]), warning([3]), about(INDEX), about(3), OF_THE_SET],
            data_quality: {issues: [stale([3, 5]), stale([3]), RATE]},
            error: null,
        })),
    });

    /** What the demo answers for a selection, from the recordings of the opening set and of the wide one. */
    async function lab(chosen: number[], {analytics = ANALYTICS, list = true}: {analytics?: Json[]; list?: boolean} = {}) {
        const kept = new Map<string, unknown>();
        if (list)
            kept.set(
                questionKey(LIST),
                ASSETS.map((id) => ({id, display_name: nameOf(id)})),
            );
        for (const ids of [OPENING, WIDE]) kept.set(readQuestion(ask(ids), FRAME).pieces[0].key, recordedOver(ids));
        const found = await answerQuestion(readQuestion(ask(chosen, analytics as typeof ANALYTICS), FRAME), async (key) => kept.get(key), createNearest(kept.keys(), FRAME));
        return 'missing' in found ? null : (found.body as ReturnType<typeof recordedOver>);
    }
    const item = (answer: ReturnType<typeof recordedOver>, code: string) => answer.items.find((one) => one.analytic_code === code)!;
    const assetsOf = (list: unknown) => (list as Array<{asset_id: number}>).map(({asset_id}) => asset_id);

    it('gives the rows of the assets chosen, in the tables and in the matrix', async () => {
        const answer = (await lab([2, 5]))!;
        const matrix = item(answer, 'correlation').output as {asset_ids: number[]; cells: Array<{row_asset_id: number; column_asset_id: number}>};
        expect(matrix.asset_ids).toEqual([2, 5]);
        expect(matrix.cells).toEqual([
            {row_asset_id: 2, column_asset_id: 2},
            {row_asset_id: 2, column_asset_id: 5},
            {row_asset_id: 5, column_asset_id: 2},
            {row_asset_id: 5, column_asset_id: 5},
        ]);
        for (const code of ['asset_set_kpi', 'asset_set_var', 'asset_set_drawdown', 'asset_set_risk_return', 'asset_set_comparison']) expect(assetsOf(item(answer, code).output.items), code).toEqual([2, 5]);
        expect(assetsOf(item(answer, 'stress').output.impacts)).toEqual([2, 5]);
    });

    it('never cuts the index of comparison, chosen or not', async () => {
        const answer = (await lab([2, 5]))!;
        expect(item(answer, 'asset_set_comparison').output.comparison_asset_id).toBe(INDEX);
        const positions = item(answer, 'trajectory_positions').output.subjects as Record<string, {role: string}>;
        expect(Object.keys(positions)).toEqual(['asset:2', 'asset:5', 'asset:6']);
        // As the live app says of an index that is not in the set: the page draws it as the index, not as a missing asset.
        expect(Object.values(positions).map(({role}) => role)).toEqual(['asset', 'asset', 'benchmark']);
        expect(Object.keys(item(answer, 'trajectory_ratios').output.subjects as Json)).toEqual(['asset:2', 'asset:5', 'asset:6']);
        expect(Object.keys(item(answer, 'trajectory_benchmark').output.subjects as Json)).toEqual(['asset:2', 'asset:5']);
    });

    it('keeps the index among the rows and as an asset when it is chosen too', async () => {
        const answer = (await lab([2, INDEX]))!;
        expect(assetsOf(item(answer, 'asset_set_kpi').output.items)).toEqual([2, INDEX]);
        const positions = item(answer, 'trajectory_positions').output.subjects as Record<string, {role: string}>;
        expect(positions['asset:6'].role).toBe('asset');
    });

    it('a warning and a data issue keep the chosen assets, with their names, and fall when none is left', async () => {
        const answer = (await lab([2, 5]))!;
        for (const {analytic_code, warnings, data_quality} of answer.items) {
            expect(warnings, analytic_code).toEqual([warning([5], {details: {asset_ids: [5], reason: 'missing_price'}}), about(INDEX), OF_THE_SET]);
            expect(data_quality.issues, analytic_code).toEqual([stale([5]), RATE]);
        }
    });

    /** Every asset id the answer names, wherever it stands. */
    function idsIn(node: unknown, field = ''): number[] {
        if (typeof node === 'number') return /asset_ids?$|recovers$/.test(field) ? [node] : [];
        if (Array.isArray(node)) return node.flatMap((entry) => idsIn(entry, field));
        if (node === null || typeof node !== 'object') return [];
        return Object.entries(node).flatMap(([name, entry]) => (name.startsWith('asset:') ? [Number(name.slice(6)), ...idsIn(entry)] : idsIn(entry, name)));
    }

    it('leaves no asset that was not chosen in any part of the answer', async () => {
        const answer = (await lab([2, 5]))!;
        const {metadata} = item(answer, 'stress');
        expect(metadata.scope_reference).toBe('asset_set:2,5');
        expect(metadata.excluded_assets).toEqual([]);
        expect(metadata.historical_replay_audit).toEqual({excluded_assets: [], proxy_assets: [], suggested_range: null, suggested_range_recovers: []});
        expect(idsIn(recordedOver(WIDE)), 'the walk sees the assets').toEqual(expect.arrayContaining(WIDE));
        expect([...new Set(idsIn(answer))].toSorted()).toEqual([2, 5, INDEX]);
        const text = JSON.stringify(answer);
        for (const id of [1, 3, 4]) expect(text, `name of ${id}`).not.toContain(nameOf(id));
    });

    it('a warning whose names cannot be said again is left out, never shown as numbers', async () => {
        const answer = (await lab([2, 5], {list: false}))!;
        expect(answer.items[0].warnings).toEqual([about(INDEX), OF_THE_SET]);
        expect(JSON.stringify(answer)).not.toContain('#');
    });

    it('an asset chosen that neither set holds has no row; one asset alone is a matrix of one cell', async () => {
        const answer = (await lab([2, 9]))!;
        expect(assetsOf(item(answer, 'asset_set_kpi').output.items)).toEqual([2]);
        expect((item(answer, 'correlation').output as {cells: unknown[]}).cells).toEqual([{row_asset_id: 2, column_asset_id: 2}]);
    });

    it('has no answer when no asset chosen is in the recording: a matrix cannot be empty', async () => {
        expect(await lab([8, 9])).toBeNull();
    });

    it('a set recorded is given as it was, to the letter', async () => {
        expect(await lab(OPENING)).toEqual(recordedOver(OPENING));
        expect(await lab([3, 2, 1])).toEqual(recordedOver(OPENING));
        expect(await lab(WIDE)).toEqual(recordedOver(WIDE));
    });

    it('a result without an output keeps its error, about the chosen assets only', async () => {
        const out = (asset_id: number) => ({asset_id, reason: 'no_prices_in_window', weight: null});
        const range = {start: '2020-03-01', end: '2020-03-23'};
        /** As the replay of a crisis refuses when no asset of the set covers it: the lists are in the error itself. */
        const refused = (ids: number[], recovers: number[]) => ({excluded_asset_ids: ids, excluded_assets: ids.map(out), excluded_weight_total: null, suggested_range: recovers.length > 0 ? range : null, suggested_range_recovers: recovers});
        const stress = analytic('stress', {method: 'historical_replay', replay_range: {start: '2020-02-19', end: '2020-03-23'}});
        const analytics = [stress, analytic('asset_set_kpi')];
        const failed = (instance_id: string, details: Json) => ({instance_id, analytic_code: instance_id, status: 'unavailable', output: null, metadata: null, warnings: [], data_quality: null, error: {code: 'insufficient_history', message: 'x', details}});
        const recorded = {items: [failed('stress', refused([1, 3, 5], [3])), failed('asset_set_kpi', {asset_ids: [3, 5]})]};
        const kept = new Map<string, unknown>([[readQuestion(ask(OPENING, analytics), FRAME).pieces[0].key, recorded]]);
        const found = await answerQuestion(readQuestion(ask([1, 5], analytics), FRAME), async (key) => kept.get(key), createNearest(kept.keys(), FRAME));
        const answer = 'missing' in found ? null : (found.body as typeof recorded);
        expect(answer?.items.map(({error}) => error.details)).toEqual([refused([1, 5], []), {asset_ids: [5]}]);
    });
});

describe('whether each asset can be measured, cut to the assets asked', () => {
    const ask = (asset_ids: number[]): DemoRequest => ({method: 'POST', url: '/api/v1/risk/eligibility', body: {asset_ids, date_range: {start: '2026-02-11', end: '2027-02-11'}, target_currency: 'EUR'}});
    const row = (asset_id: number) => ({asset_id, level: asset_id === 2 ? 'warning' : 'eligible', reasons: []});
    /** The advice is the set's own: asset 2 is the one that begins late. */
    const live = (ids: number[]) => ({items: ids.map(row), min_quotes: 30, stale_days: 7, common_range: {start: '2026-06-01', end: '2027-02-11'}, suggested_range: ids.includes(2) ? {start: '2026-06-01', end: '2027-02-11'} : null});
    const kept = new Map(
        [
            [1, 2, 3, 4],
            [1, 2],
        ].map((ids) => [readQuestion(ask(ids), FRAME).pieces[0].key, live(ids)]),
    );
    const answered = async (ids: number[]) => answerQuestion(readQuestion(ask(ids), FRAME), async (key) => kept.get(key), createNearest(kept.keys(), FRAME));

    it('a recorded set is given whole, its advice too', async () => {
        expect(await answered([2, 1])).toMatchObject({body: live([1, 2])});
    });

    it('another one has its rows, and no advice: the one recorded was for other assets', async () => {
        expect(await answered([4, 2])).toMatchObject({body: {items: [row(4), row(2)], min_quotes: 30, stale_days: 7, common_range: null, suggested_range: null}});
        expect(await answered([1, 5])).toHaveProperty('missing');
    });
});

describe('the bars by year', () => {
    const URL_ = '/api/v1/risk/query';
    const EVERY = [4, 7, 9, 12];
    const all = {brokers: [1, 2], pairs: [], benchmarks: EVERY, positions: []};
    const ask = (benchmark_asset_ids: number[], include_portfolio = true, more: Json = {}) => ({
        scope: {kind: 'portfolio', broker_ids: [1]},
        date_range: {start: '2026-02-11', end: '2027-02-11'},
        target_currency: 'EUR',
        analytics: [{instance_id: 'bars', analytic_code: 'yearly_returns', parameters: {benchmark_asset_ids, include_portfolio}}],
        ...more,
    });
    const request = (body: Json): DemoRequest => ({method: 'POST', url: URL_, body});
    const excluded = (asset_id: number) => ({asset_id, reason: 'missing_price', details: {}});
    const warning = (code: string, asset_ids: number[]) => ({code, details: {asset_ids}});
    /** Index 9 has no price; a warning about a slice of the portfolio names asset 7, which is an index too. */
    const live = (ids: number[], include_portfolio: boolean, status = 'ok') => ({
        items: [
            {
                instance_id: 'bars',
                analytic_code: 'yearly_returns',
                status,
                output: {kind: 'yearly_returns', portfolio_years: include_portfolio ? [{year: 2026}] : [], benchmarks: ids.map((asset_id) => ({asset_id, years: asset_id === 9 ? [] : [{year: 2026}], unavailable_reason: asset_id === 9 ? 'missing_price' : null}))},
                metadata: {n_observations: include_portfolio ? 250 : 0, params: {benchmark_asset_ids: ids, include_portfolio}, excluded_assets: ids.filter((id) => id === 9).map(excluded)},
                warnings: [warning('slice_never_held', [7]), ...(ids.includes(9) ? [warning('assets_excluded', [9])] : [])],
                data_quality: {data_quality_status: 'ok', issues: [{affected_asset_ids: [7]}]},
            },
        ],
    });
    const recorded = Object.fromEntries([true, false].map((portfolio) => [readQuestion(request(ask(EVERY, portfolio)), FRAME).pieces[0].key, live(EVERY, portfolio, 'partial')]));
    const answer = (body: Json) => answerQuestion(readQuestion(request(body), FRAME), async (key) => recorded[key]);

    it.each([[[7]], [[12, 4, 9]], [[]]])('of the indexes %j: their rows, as the live app gives them, with the portfolio and without', async (ids) => {
        for (const portfolio of [true, false]) {
            const found = (await answer(ask(ids, portfolio))) as {body: unknown};
            // One index without prices makes the whole recorded answer partial: the page treats the two alike.
            expect(found.body).toEqual(live(ids, portfolio, 'partial'));
        }
    });

    it('an index nobody recorded has no answer, never the bars of another one', async () => {
        expect(await answer(ask([7, 99]))).toHaveProperty('missing');
    });

    it('the portfolio, the brokers, the currency and the days stay in the question', () => {
        const keys = [ask([]), ask([], false), ask([], true, {target_currency: 'USD'}), ask([], true, {scope: {kind: 'portfolio', broker_ids: [2]}}), ask([], true, {date_range: {start: '2026-08-11', end: '2027-02-11'}})].map((body) => keyOf(URL_, body));
        expect(new Set(keys).size).toBe(5);
        expect(keyOf(URL_, ask([4]))).toBe(keys[0]);
    });

    it('beside another analysis they are a question of their own', () => {
        const beside = (ids: number[]) => keyOf(URL_, {...ask(ids), analytics: [...(ask(ids).analytics as Json[]), {analytic_code: 'kpi', parameters: {}}]});
        expect(beside([4])).not.toBe(beside([7]));
    });

    it('are recorded with every index, and once more for the indexes alone', () => {
        expect(wholeBody(request(ask([7], false)), all)).toEqual(ask(EVERY, false));
        expect(yearlyAlone(ask([7]))).toEqual(ask([7], false));
        expect(keyOf(URL_, yearlyAlone(ask([7])))).not.toBe(keyOf(URL_, ask([7])));
        expect(() => wholeBody(request(ask([])), {...all, benchmarks: Array.from({length: 21}, (_one, index) => index + 1)})).toThrow(/20/);
    });

    it('a refusal is handed out as it is', async () => {
        const refused = {items: [{instance_id: 'bars', analytic_code: 'yearly_returns', status: 'unavailable', output: null, metadata: null, error: {code: 'insufficient_history'}}]};
        expect(await answerQuestion(readQuestion(request(ask([7])), FRAME), async () => refused)).toMatchObject({body: refused});
    });
});

describe('the comparison with an index', () => {
    const EVERY = [4, 7, 9];
    const all = {brokers: [1, 2], pairs: [], benchmarks: EVERY, positions: []};
    const ask = (index: number, more: Json = {}, instance_id = 'l3') => ({
        scope: {kind: 'asset', asset_id: 5},
        date_range: {start: '2026-02-11', end: '2027-02-11'},
        target_currency: 'EUR',
        analytics: [{instance_id, analytic_code: 'comparison', parameters: {comparison_asset_id: index, risk_free_annual_rate: 0}}],
        ...more,
    });
    const request = (body: Json): DemoRequest => ({method: 'POST', url: '/api/v1/risk/query', body});
    /** The live answer to one index asked alone; index 9 cannot be measured. */
    const live = (index: number, instance_id = 'l3') => ({items: [{instance_id, analytic_code: 'comparison', ...(index === 9 ? {status: 'unavailable', output: null, error: {code: 'insufficient_history'}} : {status: 'ok', output: {comparison_asset_id: index, beta: index / 10}})}]});
    const whole = wholeBody(request(ask(4)), all) as Json;
    const recorded = joinComparisons(
        splitComparisons(whole)!.map((one) => {
            const [{instance_id, parameters}] = one.analytics as Array<{instance_id: string; parameters: {comparison_asset_id: number}}>;
            return live(parameters.comparison_asset_id, instance_id);
        }),
    );
    const answer = (body: Json) => answerQuestion(readQuestion(request(body), FRAME), async (key) => (key === keyOf('/api/v1/risk/query', ask(4)) ? recorded : undefined));

    it('is one recorded answer for every index, and gives the one asked as the live app does', async () => {
        for (const index of EVERY) expect(await answer(ask(index))).toMatchObject({body: live(index)});
    });

    it('with an index nobody recorded has no answer, never the one of another', async () => {
        expect(await answer(ask(99))).toHaveProperty('missing');
        const near = createNearest([keyOf('/api/v1/risk/query', ask(4))], FRAME);
        const closest = (index: number) => answerQuestion(readQuestion(request(ask(index, {date_range: {start: '2026-03-20', end: '2027-02-11'}})), FRAME), async (key) => (key === keyOf('/api/v1/risk/query', ask(4)) ? recorded : undefined), near);
        expect(await closest(7)).toMatchObject({body: live(7)});
        expect(await closest(99)).toHaveProperty('missing');
    });

    it('is asked one index at a time: beside another one its days would change', () => {
        expect(splitComparisons(whole)).toEqual(EVERY.map((index) => ask(index, {}, String(index))));
        expect(splitComparisons(ask(4, {analytics: [{instance_id: 'k', analytic_code: 'kpi', parameters: {}}]}))).toBeNull();
    });

    it('beside another analysis stays a question of its own', () => {
        const beside = (index: number) => keyOf('/api/v1/risk/query', {...ask(index), analytics: [...ask(index).analytics, {instance_id: 'k', analytic_code: 'kpi', parameters: {}}]});
        expect(beside(4)).not.toBe(beside(7));
        expect(keyOf('/api/v1/risk/query', ask(4, {target_currency: 'USD'}))).not.toBe(keyOf('/api/v1/risk/query', ask(4)));
    });
});

it('the whole question of any other route is the question itself', () => {
    const body = {dimension: 'sector', broker_ids: [1]};
    expect(wholeBody({method: 'POST', url: '/api/v1/portfolio/allocation', body}, {brokers: [1, 2], pairs: [], benchmarks: [], positions: []})).toBe(body);
});
