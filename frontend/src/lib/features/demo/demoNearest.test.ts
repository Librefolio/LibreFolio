/**
 * demoNearest: the closest recorded answer, for the days, the filter and the numbers a visitor writes freely. Each case
 * records a few questions and asks another one: which recorded one answers, and what the bar is told.
 */
import {describe, expect, it} from 'vitest';
import {CALENDAR_RETURN_PRESETS} from '$lib/components/charts/calendarReturnWindow';
import {L3_WINDOW_PRESETS} from '$lib/features/risk/levels/l3Trajectory';
import {CALENDAR_RETURN_SIGNAL_CODE} from '$lib/features/signals/calendarReturn';
import {questionKey, type DemoFrame, type DemoRequest, type Json} from './demoKey';
import {createNearest, isCustomWindow, RISK_WINDOWS, ROLLING_WINDOWS} from './demoNearest';
import {answerQuestion, readQuestion} from './demoQuestion';

const END = '2027-02-11';
const FRAME: DemoFrame = {
    recordedOn: END,
    periods: [
        {name: '1W', start: '2027-02-04'},
        {name: '1M', start: '2027-01-11'},
        {name: '3M', start: '2026-11-11'},
        {name: 'MAX', start: 'min', firstDay: '2025-02-11'},
    ],
};
const since = (start: string, end = END) => ({start, end});
const MONTH = since('2027-01-11');
const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
/** What a `period` notice says of a recorded start. */
const period = (start: string) => ({kind: 'period', start, end: END});
const EXAMPLE = {kind: 'example'};

/** Which of `recorded` answers `ask`, by its place, and what is told; null when none does. */
async function answer(recorded: DemoRequest[], ask: DemoRequest, frame = FRAME) {
    const kept = new Map(recorded.flatMap((one, index) => readQuestion(one, frame).pieces.map((piece) => [piece.key, {index}] as const)));
    const {pieces} = readQuestion(ask, frame);
    const uncut = {pieces: pieces.map((piece) => ({...piece, cut: (one: unknown) => one})), join: (cuts: unknown[]) => ({status: 200, body: cuts.map((one) => (one as {index: number}).index)})};
    const found = await answerQuestion(uncut, async (key) => kept.get(key), createNearest(kept.keys(), frame));
    return 'missing' in found ? null : {from: found.body, told: Object.fromEntries(found.notices)};
}

const REPORT = '/api/v1/portfolio/report';
const ALLOCATION = '/api/v1/portfolio/allocation';
const RISK = '/api/v1/risk/query';
const PRICES = '/api/v1/assets/prices/query';
const RATES = '/api/v1/fx/currencies/convert';
const ELIGIBILITY = '/api/v1/risk/eligibility';

describe('the bars by year', () => {
    const bars = (date_range: {start: string; end: string}): DemoRequest =>
        post(RISK, {scope: {kind: 'portfolio', broker_ids: [1]}, date_range, target_currency: 'EUR', mode: 'historical', analytics: [{instance_id: 'bars', analytic_code: 'yearly_returns', parameters: {include_portfolio: true, benchmark_asset_ids: []}}]});

    it.each([
        ['free days', since('2026-12-25')],
        ['a ready period', since('2026-11-11')],
    ])('are the whole life of the portfolio: on %s the recorded ones are exact, and nothing is told', async (_days, range) => {
        const found = await answer([bars(MONTH)], bars(range));
        expect(found?.from).toEqual([0]);
        expect(Object.values(found!.told)).toEqual([null]);
    });

    it('up to another day are another answer', async () => {
        const found = await answer([bars(MONTH)], bars(since('2026-12-25', '2027-02-01')));
        expect(Object.values(found!.told)).toEqual([period('2027-01-11')]);
    });
});

describe('free days', () => {
    /** Every route that answers over a period, with a body that says which days. */
    const ROUTES: Array<[string, (range: {start: string; end: string}) => unknown]> = [
        [REPORT, (date_range) => ({broker_ids: [1], date_range, target_currency: 'EUR'})],
        ['/api/v1/portfolio/positions-series', (date_range) => ({broker_ids: [1], date_range, positions: [{asset_id: 1, broker_id: 1}]})],
        [ALLOCATION, (date_range) => ({broker_ids: [1], date_range, dimension: 'sector'})],
        ['/api/v1/portfolio/lots/analysis', (date_range) => ({asset_id: 1, broker_ids: [1], date_range, requested_analyses: ['LOT_SUMMARY']})],
        [RISK, (date_range) => ({scope: {kind: 'portfolio', broker_ids: [1]}, date_range, target_currency: 'EUR', mode: 'historical', analytics: [{instance_id: 'k', analytic_code: 'kpi', parameters: {}}]})],
        ['/api/v1/risk/eligibility', (date_range) => ({asset_ids: [1], date_range, target_currency: 'EUR'})],
        ['/api/v1/assets/coupons/query', (date_range) => ({asset_ids: [1], date_range})],
        ['/api/v1/assets/profile/query', (date_range) => [{asset_id: 1, date_range}]],
    ];
    const familyOf = (url: string) => (url === RISK ? `${RISK} kpi` : url);

    it.each(ROUTES)('%s: the period with the closest start answers, and the bar is told its days', async (url, body) => {
        const recorded = [since('2027-02-04'), MONTH, since('2026-11-11')].map((range) => post(url, body(range)));
        const ask = (start: string, end = END) => answer(recorded, post(url, body({start, end})));
        expect(await ask('2027-01-20', '2027-02-03')).toEqual({from: [1], told: {[familyOf(url)]: period('2027-01-11')}});
        expect(await ask('2020-01-01', '2020-02-01'), 'far from any').toEqual({from: [2], told: {[familyOf(url)]: period('2026-11-11')}});
        expect(await ask('2027-01-11'), 'the recorded days are exact').toEqual({from: [1], told: {[familyOf(url)]: null}});
        expect(await ask('2027-01-11', '2027-02-10'), 'the same start with another end is not').toEqual({from: [1], told: {[familyOf(url)]: period('2027-01-11')}});
    });

    const report = (range: unknown, more: Json = {}) => post(REPORT, {broker_ids: [1], date_range: range, target_currency: 'EUR', ...more});

    it('at the same distance from two, the longest answers, whichever was recorded first', async () => {
        // 28 January is 7 days from both.
        const two = [report(since('2027-02-04')), report(since('2027-01-21'))];
        expect(await answer(two, report(since('2027-01-28', '2027-02-02')))).toMatchObject({from: [1]});
        expect(await answer([...two].reverse(), report(since('2027-01-28', '2027-02-02')))).toMatchObject({from: [0]});
    });

    it('«everything» stands on its first day, and the bar says a day', async () => {
        const recorded = [report(MONTH), report(since('min'))];
        expect(await answer(recorded, report(since('2025-03-01', '2025-06-01')))).toEqual({from: [1], told: {[REPORT]: period('2025-02-11')}});
        expect(await answer(recorded, report(since('min', '2026-01-01')))).toEqual({from: [1], told: {[REPORT]: period('2025-02-11')}});
    });

    it('a ready period nobody recorded is a hole, never covered with another', async () => {
        expect(await answer([report(MONTH)], report(since('2026-11-11')))).toBeNull();
        expect(await answer([report(MONTH)], report(since('min')))).toBeNull();
        expect(await answer([report(MONTH)], report(since('2025-02-11'))), 'nor its first day').toBeNull();
    });

    it('an answer that does not end on the recording day is nobody else’s', async () => {
        expect(await answer([report(since('2027-01-11', '2027-02-01'))], report(since('2027-01-12', '2027-02-01')))).toBeNull();
    });

    it('what a planner copies on another day is the copy of the recording day', async () => {
        const url = '/api/v1/portfolio/allocation-source';
        const source = (as_of: string) => post(url, {as_of, target_currency: 'EUR', requested_sections: ['assets'], broker_ids: [1], asset_ids: [1], fx_pairs: []});
        expect(await answer([source(END)], source('2026-12-24'))).toEqual({from: [0], told: {[url]: period(END)}});
    });
});

describe('the periods left out for the brokers of a portfolio', () => {
    /** As `PORTFOLIO_PERIODS` of `scripts/demo/parts.mjs`, by how many brokers are chosen: one or three have them all, two what the pages open on and everything. */
    const EVERY = ['1W', '1M', '3M', '6M', '1Y', '2Y', 'MAX'];
    const CUT: DemoFrame = {
        ...FRAME,
        periods: [...FRAME.periods, {name: '6M', start: '2026-08-11'}, {name: '1Y', start: '2026-02-11'}, {name: '2Y', start: '2025-02-10'}],
        portfolioPeriods: {1: EVERY, 2: ['3M', 'MAX'], 3: EVERY},
    };
    const ROUTES: Array<[string, string, (broker_ids: number[] | undefined, date_range: unknown) => unknown]> = [
        [REPORT, REPORT, (broker_ids, date_range) => ({broker_ids, date_range, target_currency: 'EUR'})],
        ['/api/v1/portfolio/positions-series', '/api/v1/portfolio/positions-series', (broker_ids, date_range) => ({broker_ids, date_range, positions: [{asset_id: 1, broker_id: 1}]})],
        [ALLOCATION, ALLOCATION, (broker_ids, date_range) => ({broker_ids, date_range, dimension: 'sector'})],
        [RISK, `${RISK} kpi`, (broker_ids, date_range) => ({scope: {kind: 'portfolio', broker_ids}, date_range, target_currency: 'EUR', mode: 'historical', analytics: [{instance_id: 'k', analytic_code: 'kpi', parameters: {}}]})],
    ];
    const STARTS = ['2027-02-04', '2027-01-11', '2026-11-11', '2026-08-11', '2026-02-11', '2025-02-10', '2025-02-11'];

    it.each(ROUTES)('%s: the closest kept one answers, of the same brokers, and the bar is told', async (url, family, body) => {
        const ask = (brokers: number[], start: string) => post(url, body(brokers, since(start)));
        // Another pair and the whole come first: neither may answer for the pair asked.
        const recorded = [ask([1, 3], '2026-11-11'), ...STARTS.map((start) => ask([1, 2, 3], start)), ask([1, 2], '2026-11-11'), ask([1, 2], '2025-02-11'), ...STARTS.map((start) => ask([2], start))];
        const from = async (brokers: number[], start: string) => answer(recorded, ask(brokers, start), CUT);
        expect(await from([1, 2, 3], '2026-08-11'), 'six months').toEqual({from: [4], told: {[family]: null}});
        expect(await from([2], '2025-02-10'), 'two years of one broker').toEqual({from: [15], told: {[family]: null}});
        expect(await from([2, 1], '2026-08-11'), 'six months of a pair').toEqual({from: [8], told: {[family]: period('2026-11-11')}});
        expect(await from([1, 2], '2025-02-10'), 'two years of a pair').toEqual({from: [9], told: {[family]: period('2025-02-11')}});
        expect(await from([1, 2], '2025-02-11'), '«everything» of a pair, by its first day').toEqual({from: [9], told: {[family]: null}});
        expect(await from([2, 3], '2026-02-11'), 'a pair nobody recorded').toBeNull();
    });

    it.each(ROUTES)('%s: a kept period nobody recorded is a hole, and so is the closest one', async (url, _family, body) => {
        const ask = (brokers: number[], start: string) => post(url, body(brokers, since(start)));
        const others = STARTS.filter((start) => start !== '2026-08-11').map((start) => ask([1, 2, 3], start));
        expect(await answer(others, ask([1, 2, 3], '2026-08-11'), CUT)).toBeNull();
        const everything = [ask([1, 2], '2025-02-11')];
        expect(await answer(everything, ask([1, 2], '2026-11-11'), CUT)).toBeNull();
        // «Everything» would answer here, beside figures of three months.
        expect(await answer(everything, ask([1, 2], '2026-08-11'), CUT)).toBeNull();
    });

    it('a question that names no broker is recorded for every period: one missing is a hole', async () => {
        const body = (start: string) => ({date_range: since(start), target_currency: 'EUR'});
        expect(await answer([post(REPORT, body('2026-11-11'))], post(REPORT, body('2026-08-11')), CUT)).toBeNull();
        const prices = (start: string) => post(PRICES, [{asset_id: 1, date_range: since(start), include_price: true, signals: [{instance_id: 'e', signal_code: 'EMA', params: {period: 20}}]}]);
        expect(await answer([prices('2026-11-11')], prices('2026-08-11'), CUT)).toBeNull();
    });
});

describe('the changes of a price or a rate, on free days', () => {
    const PERIODS = [
        {key: '1D', days: 1, change_ratio: '0.01', inverse_change_ratio: '-0.0099'},
        {key: '5Y', days: 1825, change_ratio: null, inverse_change_ratio: null},
    ];
    const EMPTY = PERIODS.map((one) => ({...one, change_ratio: null, inverse_change_ratio: null}));
    const CASES: Array<[string, Json]> = [
        ['/api/v1/assets/prices/period-changes', {asset_id: 1}],
        ['/api/v1/fx/currencies/period-changes', {base: 'EUR', quote: 'USD'}],
    ];
    const SERIES = {kind: 'series'};

    /** The answer to `ask` over changes recorded on `starts`; null when there is none. */
    async function changes(url: string, of: Json, starts: Array<string | undefined>, ask: Json) {
        const range = (range_start?: string) => ({...of, as_of: END, ...(range_start === undefined ? {} : {range_start})});
        const kept = new Map(starts.map((start) => [questionKey(post(url, [range(start)])), {items: [{...range(), periods: PERIODS, range_change: start === undefined ? null : {reference_date: start, change_ratio: '0.2'}, errors: ['a warning']}]}]));
        const found = await answerQuestion(readQuestion(post(url, [{...of, ...ask}]), FRAME), async (key) => kept.get(key), createNearest(kept.keys(), FRAME));
        return 'missing' in found ? null : {item: (found.body as {items: Json[]}).items[0], told: found.notices.get(url)};
    }

    it.each(CASES)('%s: up to the day of the recording the columns stay, and the change of the period is empty', async (url, of) => {
        const found = await changes(url, of, ['2027-01-11'], {as_of: END, range_start: '2027-01-20'});
        expect(found).toEqual({item: {...of, as_of: END, periods: PERIODS, range_change: null, errors: []}, told: SERIES});
    });

    it.each(CASES)('%s: up to another day every change is empty, and no column is lost', async (url, of) => {
        const found = await changes(url, of, ['2027-01-11'], {as_of: '2026-11-03', range_start: '2026-08-11'});
        expect(found).toEqual({item: {...of, as_of: '2026-11-03', periods: EMPTY, range_change: null, errors: []}, told: SERIES});
        expect((await changes(url, of, [undefined], {as_of: '2026-11-03'}))?.item, 'without a first day').toEqual(found?.item);
    });

    it.each(CASES)('%s: a ready period nobody recorded is a hole, and so is something never recorded', async (url, of) => {
        expect(await changes(url, of, ['2027-01-11'], {as_of: END, range_start: '2026-11-11'})).toBeNull();
        expect(await changes(url, {...of, target_currency: 'EUR'}, [], {as_of: END, range_start: '2027-01-20'})).toBeNull();
    });

    it.each(CASES)('%s: a recorded one is as it was recorded', async (url, of) => {
        expect(await changes(url, of, ['2027-01-11'], {as_of: END, range_start: '2027-01-11'})).toMatchObject({item: {range_change: {change_ratio: '0.2'}, errors: ['a warning']}, told: null});
    });
});

it("the windows of the risk's curves are its buttons', and the two years «Custom» opens on", () => {
    expect(RISK_WINDOWS).toEqual([...L3_WINDOW_PRESETS.map(({days}) => days), 730]);
});

describe('the filter of the allocation', () => {
    const allocation = (filter: Json, range = MONTH) => post(ALLOCATION, {broker_ids: [1], date_range: range, dimension: 'sector', ...filter});
    // First what one press leaves out, «no class at all» too: the whole view must be found behind them.
    const pressed = [{classes: []}, {classes: ['STOCK', 'BOND']}, {classes: ['BOND'], types: ['ETF_STOCK']}, {exclude_asset_ids: [8]}, {exclude_buckets: ['Unknown']}];
    const recorded = [...pressed.map((filter) => allocation(filter)), allocation({})];
    const WHOLE = pressed.length;

    it.each(pressed.map((filter, index) => [JSON.stringify(filter), filter, index] as const))('%s, recorded: it is its own answer, and nothing is told', async (_case, filter, index) => {
        expect(await answer(recorded, allocation(filter))).toEqual({from: [index], told: {[ALLOCATION]: null}});
    });

    it.each([
        ['a title', {exclude_asset_ids: [7]}],
        ['another part of a sector', {exclude_buckets: ['Other']}],
        ['a class nobody recorded', {classes: ['CRYPTO']}],
        ['a type kept in part', {classes: ['STOCK'], types: ['ETF_STOCK']}],
        ['two filters, each of them recorded', {classes: ['BOND', 'STOCK'], exclude_asset_ids: [8]}],
    ])('%s: the view that counts everything', async (_case, filter) => {
        expect(await answer(recorded, allocation(filter))).toEqual({from: [WHOLE], told: {[ALLOCATION]: {kind: 'filter'}}});
    });

    it('a view with something left out never stands for another one, nor for the whole', async () => {
        for (const asked of [{exclude_asset_ids: [7]}, {classes: ['CRYPTO']}, {}]) expect(await answer(recorded.slice(0, WHOLE), allocation(asked)), JSON.stringify(asked)).toBeNull();
        expect(await answer(recorded.slice(0, WHOLE), allocation({}, since('2027-01-15'))), 'on free days too').toBeNull();
    });

    it('with free days too, both differ and the filter is told', async () => {
        expect(await answer(recorded, allocation({exclude_asset_ids: [7]}, since('2027-01-15', '2027-02-01')))).toEqual({from: [WHOLE], told: {[ALLOCATION]: {kind: 'filter'}}});
    });
});

describe('the numbers typed by hand', () => {
    const analytic = (analytic_code: string, parameters: Json) => ({instance_id: analytic_code, analytic_code, parameters});
    const risk = (analytics: Json[], more: Json = {}) => post(RISK, {scope: {kind: 'portfolio', broker_ids: [1]}, date_range: MONTH, target_currency: 'EUR', mode: 'historical', analytics, ...more});

    it.each(['risk_free_annual_rate', 'target_annual_return'])('%s, in any analysis: the one with the rate of the factory', async (rate) => {
        for (const code of ['kpi', 'comparison', 'written_tomorrow']) {
            expect(await answer([risk([analytic(code, {[rate]: 0, window: 30})])], risk([analytic(code, {[rate]: 0.035, window: 30})]))).toEqual({from: [0], told: {[`${RISK} ${code}`]: EXAMPLE}});
        }
    });

    it('a shock: the ready one of the same kind with the closest values', async () => {
        const shock = (dimension: string, bucket_shocks: Json) => risk([analytic('stress', {method: 'hypothetical', dimension, bucket_shocks})]);
        const recorded = [shock('sector', {Technology: -0.3, Energy: 0}), shock('sector', {Technology: -0.1, Energy: -0.4}), shock('type', {STOCK: -0.2})];
        const told = {[`${RISK} stress hypothetical`]: EXAMPLE};
        expect(await answer(recorded, shock('sector', {Technology: -0.25}))).toEqual({from: [0], told});
        expect(await answer(recorded, shock('sector', {Energy: -0.5}))).toEqual({from: [1], told});
        expect(await answer(recorded, shock('type', {STOCK: -0.9}))).toEqual({from: [2], told});
        expect(await answer(recorded, shock('geography', {USA: -0.2}))).toBeNull();
        expect(await answer(recorded, shock('type', {STOCK: -0.2}))).toEqual({from: [2], told: {[`${RISK} stress hypothetical`]: null}});
    });

    it('a replay of the page’s own days follows them: the bar speaks of the period, not of numbers typed', async () => {
        const replay = (date_range: unknown, replay_range: unknown) =>
            post(RISK, {scope: {kind: 'portfolio', broker_ids: [1]}, date_range, target_currency: 'EUR', mode: 'historical', analytics: [analytic('stress', {method: 'historical_replay', replay_range, missing_history_policy: 'proxy', proxy_assets: {}, excluded_assets: []})]});
        const family = `${RISK} stress historical_replay`;
        const quarter = since('2026-11-11');
        // The crisis begins closer to the day asked than the quarter does.
        const recorded = [replay(quarter, {start: '2020-02-19', end: '2020-03-23'}), replay(quarter, quarter)];
        const years = since('2020-02-01');
        expect(await answer(recorded, replay(years, years))).toEqual({from: [1], told: {[family]: period('2026-11-11')}});
        expect(await answer(recorded, replay(years, since('2020-02-02'))), 'days typed are numbers typed').toEqual({from: [0], told: {[family]: EXAMPLE}});
        expect(await answer(recorded.slice(0, 1), replay(years, years)), 'only a crisis is recorded').toEqual({from: [0], told: {[family]: EXAMPLE}});
    });

    it('a crisis: the ready one with the closest start', async () => {
        const crisis = (start: string, end: string, more: Json = {}) => risk([analytic('stress', {method: 'historical_replay', replay_range: {start, end}, missing_history_policy: 'proxy', proxy_assets: {}, excluded_assets: [], ...more})]);
        const recorded = [crisis('2020-02-19', '2020-03-23'), crisis('2008-09-15', '2009-03-09')];
        const told = {[`${RISK} stress historical_replay`]: EXAMPLE};
        expect(await answer(recorded, crisis('2010-01-01', '2010-06-01'))).toEqual({from: [1], told});
        expect(await answer(recorded, crisis('2020-02-19', '2020-03-23', {excluded_assets: [4]}))).toEqual({from: [0], told});
        expect(await answer(recorded, crisis('2020-02-19', '2020-03-23', {proxy_assets: {4: 5}}))).toEqual({from: [0], told});
        expect(await answer(recorded, crisis('2020-02-19', '2020-03-23', {missing_history_policy: 'exclude'}))).toBeNull();
    });

    it('a simulation: the one of the factory with the same engine', async () => {
        const simulation = (more: Json) => risk([analytic('simulation', {process: 'gbm', regime: 'none', sampling_method: 'mc', horizon_days: 252, path_count: 1000, random_seed: 7, ...more})]);
        const recorded = [simulation({}), simulation({process: 'block_bootstrap', regime: 'crisis', random_seed: undefined, bootstrap_seed: 7})];
        const told = {[`${RISK} simulation`]: EXAMPLE};
        for (const typed of [{horizon_days: 30}, {path_count: 5000}, {random_seed: 9}, {history_start: '2020-01-01', history_end: '2021-01-01'}]) expect(await answer(recorded, simulation(typed)), JSON.stringify(typed)).toEqual({from: [0], told});
        expect(await answer(recorded, simulation({process: 'block_bootstrap', regime: 'crisis', bootstrap_seed: 8, horizon_days: 30}))).toEqual({from: [1], told});
        expect(await answer(recorded, simulation({sampling_method: 'sobol'}))).toBeNull();
        expect(await answer(recorded, simulation({regime: 'crisis'}))).toBeNull();
    });

    it('the days of a VaR are a choice from a list, not a number typed', async () => {
        const value = (horizon_days: number) => risk([analytic('historical_var', {horizon_days, confidence_level: 0.95})]);
        expect(await answer([value(1)], value(10))).toBeNull();
    });

    const ofSet = (asset_ids: number[], analytics: Json[] = [analytic('asset_set_kpi', {})]) => risk(analytics, {scope: {kind: 'asset_set', asset_ids}});

    it('the assets of the laboratory: the recorded set that misses fewest of those chosen, the first one on a tie', async () => {
        const recorded = [ofSet([1, 2, 3]), ofSet([1, 2, 3, 4, 5, 6])];
        const told = {[`${RISK} asset_set_kpi`]: EXAMPLE};
        for (const [chosen, from] of [
            [[1, 2], 0],
            [[1, 4], 1],
            [[4, 7], 1],
            [[1, 7], 0],
            [[8], 0],
        ] as const) {
            expect(await answer(recorded, ofSet([...chosen])), chosen.join()).toEqual({from: [from], told});
        }
        expect(await answer(recorded, ofSet([3, 1, 2])), 'in another order it is the same set').toEqual({from: [0], told: {[`${RISK} asset_set_kpi`]: null}});
    });

    it('the assets count before the numbers typed: a closer crisis of another set does not win', async () => {
        const crisis = (asset_ids: number[], start: string) => ofSet(asset_ids, [analytic('stress', {method: 'historical_replay', replay_range: {start, end: '2030-01-01'}})]);
        expect(await answer([crisis([9], '2020-02-19'), crisis([1, 2, 3], '2008-09-15')], crisis([1, 2], '2020-02-19'))).toMatchObject({from: [1]});
    });

    it('only for the analyses that have a row for each asset: any other one has no answer on another set', async () => {
        const hypothetical = analytic('stress', {method: 'hypothetical', dimension: 'sector', bucket_shocks: {}});
        for (const other of [analytic('portfolio_optimization', {}), analytic('written_tomorrow', {}), hypothetical]) {
            expect(await answer([ofSet([1, 2], [other])], ofSet([1], [other])), JSON.stringify(other)).toBeNull();
            const beside = [analytic('asset_set_kpi', {}), other];
            expect(await answer([ofSet([1, 2], beside)], ofSet([1], beside)), 'beside one that has').toBeNull();
            expect(await answer([ofSet([1, 2], [other])], ofSet([2, 1], [other])), 'the recorded set stays').toMatchObject({from: [0]});
        }
        const one = (asset_id: number) => risk([analytic('asset_set_kpi', {})], {scope: {kind: 'asset', asset_id}});
        expect(await answer([one(1)], one(2)), 'for a set only').toBeNull();
    });

    it('whether each asset can be measured: a set that has them all, and nothing is told', async () => {
        const eligible = (asset_ids: number[], range = MONTH) => post(ELIGIBILITY, {asset_ids, date_range: range, target_currency: 'EUR'});
        const recorded = [eligible([1, 2]), eligible([1, 2, 3, 4])];
        expect(await answer(recorded, eligible([1]))).toEqual({from: [0], told: {[ELIGIBILITY]: null}});
        expect(await answer(recorded, eligible([4, 1]))).toEqual({from: [1], told: {[ELIGIBILITY]: null}});
        expect(await answer(recorded, eligible([1, 5])), 'one of them is in none').toBeNull();
        expect(await answer(recorded, eligible([1], since('2027-01-15'))), 'on free days, the days are told').toEqual({from: [0], told: {[ELIGIBILITY]: period('2027-01-11')}});
    });

    it('only the analysis that differs is told, the others are exact', async () => {
        const both = (rate: number) => risk([analytic('drawdown', {}), analytic('kpi', {risk_free_annual_rate: rate})]);
        expect(await answer([both(0)], both(0.02))).toEqual({from: [0], told: {[`${RISK} drawdown`]: null, [`${RISK} kpi`]: EXAMPLE}});
    });

    const signal = (params: Json, signal_code = 'EMA') => ({instance_id: signal_code.toLowerCase(), signal_code, params});
    const SIGNALS: Array<[string, string, (signal: Json, range?: Json) => DemoRequest]> = [
        ['beside a price', `${PRICES} signals`, (one, date_range = MONTH) => post(PRICES, [{asset_id: 1, include_price: false, date_range, signals: [one]}])],
        ['beside a rate', `${RATES} signals`, (one, date_range = MONTH) => post(RATES, [{from_amount: {code: 'EUR', amount: '1'}, to: 'USD', date_range, signals: [one]}])],
    ];

    it.each(SIGNALS)('an indicator %s: the same one with the parameters of the factory', async (_case, family, ask) => {
        const recorded = [ask(signal({period: 14, multiplier: 2})), ask(signal({period: 14}, 'RSI'))];
        expect((await answer(recorded, ask(signal({period: 50, multiplier: 2}))))?.told[family]).toEqual(EXAMPLE);
        expect((await answer(recorded, ask(signal({period: 14, multiplier: 2}))))?.told[family]).toBeNull();
        expect(await answer(recorded, ask(signal({period: 14}, 'SMA')))).toBeNull();
    });

    it('with a window of its own, the recorded one closest to the one typed', async () => {
        const [, family, ask] = SIGNALS[0];
        const windowed = (window_days: number) => ask(signal({window_days}, 'RISK_ROLLING_VOLATILITY'));
        const kept = [7, 30, 365].map((days) => questionKey(readQuestion(windowed(days), FRAME).pieces[1].ask));
        const near = createNearest(kept, FRAME)(readQuestion(windowed(45), FRAME).pieces[1].ask);
        expect(near).toEqual({key: kept[1], notices: [[family, EXAMPLE]]});
    });

    describe.each(SIGNALS)('the rolling return %s', (_case, family, ask) => {
        const windowed = (window_days: number, range?: Json) => ask(signal({window_days}, CALENDAR_RETURN_SIGNAL_CODE), range);
        const signalKey = (request: DemoRequest) => readQuestion(request, FRAME).pieces.at(-1)!.key;

        it('is never the one of another window, the ready ones too', async () => {
            const recorded = [windowed(30), windowed(90)];
            for (const asked of [7, 45, 89, 365]) expect(await answer(recorded, windowed(asked)), `${asked} days`).toBeNull();
            expect((await answer(recorded, windowed(90)))?.told[family]).toBeNull();
        });

        it('with a window that no single press shows is told apart from a hole', () => {
            // «Custom» opens on three years.
            expect(ROLLING_WINDOWS).toEqual([...CALENDAR_RETURN_PRESETS.map(({windowDays}) => windowDays), 1095]);
            for (const days of ROLLING_WINDOWS) expect(isCustomWindow(signalKey(windowed(days))), `${days} days`).toBe(false);
            for (const days of [1, 45, 364, 730]) expect(isCustomWindow(signalKey(windowed(days))), `${days} days`).toBe(true);
            expect(isCustomWindow(signalKey(ask(signal({window_days: 45}, 'RISK_ROLLING_VOLATILITY')))), 'another indicator').toBe(false);
        });
    });

    it('a rolling return on free days is the closest period of its own window', async () => {
        const [, family, ask] = SIGNALS[1];
        const windowed = (window_days: number, range: Json) => ask(signal({window_days}, CALENDAR_RETURN_SIGNAL_CODE), range);
        const free = since('2027-01-13', '2027-02-10');
        const found = await answer([windowed(30, MONTH), windowed(90, since('2026-11-11'))], windowed(90, free));
        expect(found?.told[family]).toEqual({kind: 'series'});
        expect((found?.from as number[])[1], 'three months away, but of the window asked').toBe(1);
    });

    it('an indicator on free days is the one of the closest period; the prices beside it stay exact', async () => {
        const [, family, ask] = SIGNALS[0];
        const found = await answer([ask(signal({period: 14})), ask(signal({period: 14}), since('2026-11-11'))], ask(signal({period: 14}), since('2026-11-20', '2027-01-01')));
        expect(found?.told, 'the line is of the days asked: the bar must not name others').toEqual({[PRICES]: null, [family]: {kind: 'series'}});
        expect((found?.from as number[])[1]).toBe(1);
    });

    it('of a tool: its recorded plan or preview, whatever the draft', async () => {
        const url = '/api/v1/tools/compute';
        // The visitor has gone on: what the bar said of the weights of today goes.
        const weights = {'/api/v1/portfolio/allocation-source weights': null};
        const compute = (parameters: Json, more: Json = {}, request_id = 'a') => post(url, {request_id, items: [{correlation_id: `${request_id}-1`, tool_code: 'planner', contract_version: '2', implementation_version: '3', schema_fingerprint: 'f', parameters, ...more}]});
        const recorded = [compute({operation: 'plan', targets: [60, 40]}), compute({operation: 'preview', targets: [60, 40]})];
        expect(await answer(recorded, compute({operation: 'plan', targets: [10], written_tomorrow: 1}, {}, 'b'))).toEqual({from: [0], told: {[url]: EXAMPLE, ...weights}});
        expect(await answer(recorded, compute({operation: 'preview', targets: []}, {}, 'c'))).toEqual({from: [1], told: {[url]: EXAMPLE, ...weights}});
        expect(await answer(recorded, compute({operation: 'plan', targets: [60, 40]}, {}, 'd'))).toEqual({from: [0], told: {[url]: null, ...weights}});
        expect(await answer(recorded, compute({operation: 'explain'}))).toBeNull();
        for (const more of [{tool_code: 'rebalancer'}, {contract_version: '9'}, {implementation_version: '9'}, {schema_fingerprint: 'x'}]) expect(await answer(recorded, compute({operation: 'plan'}, more)), JSON.stringify(more)).toBeNull();
    });
});

describe('never the answer of another one', () => {
    const free = since('2027-01-20', '2027-02-03');
    const parameters = {comparison_asset_id: 9, risk_free_annual_rate: 0};
    /** Beside another analysis the index is part of the question; alone it is chosen in the answer (`demoParts.test.ts`). */
    const compared = (more: Json = {}) => [
        {instance_id: 'c', analytic_code: 'comparison', parameters: {...parameters, ...more}},
        {instance_id: 'k', analytic_code: 'kpi', parameters: {}},
    ];
    const ASKED: Array<[string, (more: Json, typed?: Json) => DemoRequest, Json[]]> = [
        [REPORT, (more) => post(REPORT, {broker_ids: [1], target_currency: 'EUR', date_range: MONTH, ...more}), [{target_currency: 'USD'}, {broker_ids: [2]}, {broker_ids: [1, 2]}, {broker_ids: undefined}, {written_tomorrow: 1}, {group_by: 'asset'}]],
        [ALLOCATION, (more) => post(ALLOCATION, {broker_ids: [1], target_currency: 'EUR', dimension: 'sector', date_range: MONTH, ...more}), [{target_currency: 'USD'}, {broker_ids: [2]}, {dimension: 'type'}, {written_tomorrow: 1}]],
        [
            RISK,
            (more) => post(RISK, {scope: {kind: 'portfolio', broker_ids: [1]}, target_currency: 'EUR', mode: 'historical', date_range: MONTH, analytics: compared(), ...more}),
            [{target_currency: 'USD'}, {scope: {kind: 'portfolio', broker_ids: [2]}}, {analytics: compared({comparison_asset_id: 8})}, {analytics: compared({comparison_asset_id: 8, risk_free_annual_rate: 0.1})}, {analytics: compared({written_tomorrow: 1})}, {written_tomorrow: 1}],
        ],
    ];

    it.each(ASKED)('%s: another currency, broker, benchmark or unknown field, on the recorded days and on free ones', async (_url, ask, others) => {
        expect(await answer([ask({})], ask({date_range: free}))).toMatchObject({from: [0]});
        for (const other of others) {
            expect(await answer([ask({})], ask(other)), JSON.stringify(other)).toBeNull();
            expect(await answer([ask({})], ask({date_range: free, ...other})), JSON.stringify(other)).toBeNull();
        }
    });

    it('a line turned into another currency is not the one of the asset’s own, nor the other way round', async () => {
        const line = (more: Json) => post(PRICES, [{asset_id: 1, date_range: MONTH, include_price: true, ...more}]);
        const change = (more: Json) => post('/api/v1/assets/prices/period-changes', [{asset_id: 1, as_of: END, range_start: MONTH.start, ...more}]);
        const indicator = (more: Json) => line({signals: [{instance_id: 'e', signal_code: 'EMA', params: {period: 20}}], ...more});
        for (const ask of [line, change, indicator]) {
            expect(await answer([ask({})], ask({target_currency: 'EUR'}))).toBeNull();
            expect(await answer([ask({target_currency: 'EUR'})], ask({}))).toBeNull();
        }
    });

    it('an indicator measured against an asset is not the one against another', async () => {
        const beta = (comparison_asset_id: number, window = 60) => post(PRICES, [{asset_id: 1, date_range: MONTH, signals: [{instance_id: 'b', signal_code: 'ROLLING_BETA', params: {comparison_asset_id, window}}]}]);
        expect(await answer([beta(9)], beta(9, 90))).not.toBeNull();
        expect(await answer([beta(9)], beta(8))).toBeNull();
        expect(await answer([beta(9)], beta(8, 90))).toBeNull();
    });

    it('a query nobody recorded, and a route without free fields, are not loosened', async () => {
        expect(await answer([post(REPORT, {date_range: MONTH})], post(`${REPORT}?written_tomorrow=1`, {date_range: free}))).toBeNull();
        const snapshot = (start: string) => post('/api/v1/ai-export/snapshot', {date_range: since(start)});
        expect(await answer([snapshot('2027-01-11')], snapshot('2027-01-12'))).toBeNull();
    });
});

it('the same question has the same answer whatever was asked before', () => {
    const ask = (start: string) => post(REPORT, {date_range: since(start, '2027-02-05')});
    const recorded = ['2027-02-04', '2027-01-11', '2026-11-11'].map((start) => questionKey(post(REPORT, {date_range: since(start)})));
    const nearest = createNearest(recorded, FRAME);
    const starts = ['2026-11-12', '2027-01-30', '2027-01-09', '2027-02-03'];
    const once = starts.map((start) => nearest(ask(start)));
    expect(starts.toReversed().map((start) => nearest(ask(start)))).toEqual(once.toReversed());
    expect(once.map((near) => recorded.indexOf(near!.key))).toEqual([2, 0, 1, 0]);
});

describe('a curve with another rate: the page asks again only the layers that are charged one', () => {
    const RATED = ['ratios', 'portfolio'];
    const layers = (names: string[], {rate = 0, window_days, index = 5}: {rate?: number; window_days?: number; index?: number} = {}) =>
        names.map((name) => ({
            instance_id: name,
            analytic_code: `trajectory_${name}`,
            parameters: {...(window_days ? {window_days} : {}), comparison_asset_id: index, ...(RATED.includes(name) ? {risk_free_annual_rate: rate, target_annual_return: rate} : {})},
        }));
    const curve = (analytics: Json[], {scope = {kind: 'portfolio', broker_ids: [1]}, range = MONTH}: {scope?: Json; range?: unknown} = {}) => post(RISK, {scope, date_range: range, target_currency: 'EUR', mode: 'historical', analytics});
    const ALL = ['positions', 'ratios', 'benchmark', 'portfolio'];
    /** The answer of a recorded question: a row for each layer, with the place of the question. */
    const rows = (ask: DemoRequest, index: number) => ({calendar: index, items: ((ask.body as Json).analytics as Json[]).map(({instance_id, analytic_code}) => ({instance_id, analytic_code, output: null, metadata: {scope_reference: 'asset_set:1,2'}}))});
    async function given(recorded: DemoRequest[], ask: DemoRequest) {
        const kept = new Map(recorded.map((one, index) => [readQuestion(one, FRAME).pieces[0].key, rows(one, index)]));
        const found = await answerQuestion(readQuestion(ask, FRAME), async (key) => kept.get(key), createNearest(kept.keys(), FRAME));
        if ('missing' in found) return null;
        const {calendar, items} = found.body as ReturnType<typeof rows>;
        return {from: calendar, layers: items.map(({instance_id}) => instance_id), told: Object.fromEntries(found.notices)};
    }
    const TOLD = {[`${RISK} trajectory_ratios`]: EXAMPLE, [`${RISK} trajectory_portfolio`]: EXAMPLE};

    it('gets them from the whole recorded curve of the same window and index, and the bar says the numbers are an example', async () => {
        const recorded = [curve(layers(ALL, {index: 6})), curve(layers(ALL, {window_days: 91})), curve(layers(ALL)), curve(layers(ALL), {scope: {kind: 'portfolio', broker_ids: [2]}})];
        expect(await given(recorded, curve(layers(RATED, {rate: 0.03})))).toEqual({from: 2, layers: RATED, told: TOLD});
        expect(await given(recorded, curve(layers(RATED, {rate: 0.03, window_days: 91})))).toEqual({from: 1, layers: RATED, told: TOLD});
        expect(await given(recorded, curve(layers(RATED, {rate: 0.03, window_days: 182}))), 'a window nobody recorded').toBeNull();
        expect(await given(recorded, curve(layers(RATED, {rate: 0.03, index: 7}))), 'an index nobody recorded').toBeNull();
    });

    it('at the recorded rate it is exact, and on other days the closest period', async () => {
        const recorded = [curve(layers(ALL))];
        expect(await given(recorded, curve(layers(RATED)))).toEqual({from: 0, layers: RATED, told: {[`${RISK} trajectory_ratios`]: null, [`${RISK} trajectory_portfolio`]: null}});
        expect(await given(recorded, curve(layers(['positions']), {range: since('2027-01-20')}))).toEqual({from: 0, layers: ['positions'], told: {[`${RISK} trajectory_positions`]: period('2027-01-11')}});
        expect(await given(recorded, curve(layers(RATED, {rate: 0.03}), {range: since('2026-11-11')})), 'a ready period is still a hole').toBeNull();
    });

    it('in the laboratory too, where only the ratios are charged', async () => {
        const scope = {kind: 'asset_set', asset_ids: [1, 2]};
        const recorded = [curve(layers(['positions', 'ratios', 'benchmark']), {scope})];
        expect(await given(recorded, curve(layers(['ratios'], {rate: 0.03}), {scope}))).toEqual({from: 0, layers: ['ratios'], told: {[`${RISK} trajectory_ratios`]: EXAMPLE}});
    });

    it('a layer the recording does not have is a hole, and so is any other analysis asked in part', async () => {
        expect(await given([curve(layers(['positions', 'ratios']))], curve(layers(RATED, {rate: 0.03})))).toBeNull();
        const kpi = {instance_id: 'k', analytic_code: 'kpi', parameters: {}};
        const risk = {instance_id: 'v', analytic_code: 'var', parameters: {}};
        expect(await given([curve([kpi, risk])], curve([kpi]))).toBeNull();
    });
});
