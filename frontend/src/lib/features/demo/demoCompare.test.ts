/** The recorder's comparison (`scripts/demo/compare.mjs`): what may differ is written there, and nothing else passes. */
import {describe, expect, it} from 'vitest';
import {countValues, differences, exactNumber} from '../../../../scripts/demo/compare.mjs';

const PROFILE = 'POST /api/v1/assets/profile/query';
const ALLOCATION = 'POST /api/v1/portfolio/allocation';
const EARLIER = '2026-12-22T21:49:34.266403Z';
const LATER = '2026-12-22T21:50:09.896122Z';

describe('differences', () => {
    it('lets the profile say another time of the read', () => {
        expect(differences({as_of: EARLIER, items: []}, {as_of: LATER, items: []}, {route: PROFILE})).toEqual([]);
    });

    it.each([ALLOCATION, 'GET /api/v1/assets/profile/query', ''])('still reads as_of of %j, a day of the data', (route) => {
        expect(differences({as_of: '2026-12-22'}, {as_of: '2026-12-21'}, {route})).toEqual(['.as_of: "2026-12-22" ≠ "2026-12-21"']);
    });

    it('still reads the profile itself, an as_of inside it included', () => {
        const answer = (weight: string, day: string) => ({as_of: EARLIER, items: [{asset_id: 1, as_of: day, voices: {sector: weight}}]});
        expect(differences(answer('0.4', '2026-12-22'), answer('0.5', '2026-12-21'), {route: PROFILE})).toEqual(['.items.0.as_of: "2026-12-22" ≠ "2026-12-21"', '.items.0.voices.sector: "0.4" ≠ "0.5"']);
    });

    it('reports a time that is missing on one side', () => {
        expect(differences({items: []}, {as_of: LATER, items: []}, {route: PROFILE})).toHaveLength(1);
    });

    it('ignores computed_at everywhere, at any depth', () => {
        expect(differences({metadata: {computed_at: EARLIER}}, {metadata: {computed_at: LATER}}, {route: ALLOCATION})).toEqual([]);
    });

    it('names lists of different length and stops at the limit', () => {
        expect(differences({days: [1, 2]}, {days: [1]})).toEqual(['.days: 2 ≠ 1 entries']);
        expect(differences([1, 2, 3], [4, 5, 6], {limit: 2})).toEqual(['.0: 1 ≠ 4', '.1: 2 ≠ 5']);
    });
});

it.each([
    ['POST /api/v1/portfolio/allocation-source', (at: string) => ({snapshot: {generated_at: at}, provenance: [{captured_at: at}]})],
    ['GET /api/v1/settings/cache/status', (at: string) => ({items: [{name: 'prices', current_size: Number(at.slice(14, 16))}]})],
    ['GET /api/v1/settings/plugins', (at: string) => ({plugins: [{call_usage: {windows: [{resets_at: at}]}}]})],
])('%s: when it was read may differ, and only there', (route, answer) => {
    const [one, two] = [answer('2027-02-11T10:00:00Z'), answer('2027-02-11T10:01:00Z')];
    expect(differences(one, two, {route})).toEqual([]);
    expect(differences(one, two, {route: 'GET /api/v1/assets/query'})).not.toEqual([]);
    expect(differences({as_of: '2027-02-11'}, {as_of: '2027-02-12'}, {route})).toHaveLength(1);
});

describe('the brokers a report says it is of', () => {
    const REPORT = 'POST /api/v1/portfolio/report';
    const report = (broker_ids: number[] | null, more: object = {}) => ({metadata: {broker_ids, target_currency: 'EUR', ...more}, summary: {holdings: [{asset_id: 4}, {asset_id: 7}]}});

    it('may be in the order of whoever asked first', () => {
        expect(differences(report([11, 12, 10]), report([10, 11, 12]), {route: REPORT})).toEqual([]);
    });

    it.each([
        ['another broker', [11, 12, 10], [10, 11, 13]],
        ['one less', [11, 12, 10], [10, 11]],
        ['one twice', [11, 11, 10], [10, 11, 12]],
        ['none named', [11, 12, 10], null],
    ])('are still the same ones: %s', (_what, ours, live) => {
        expect(differences(report(ours), report(live), {route: REPORT})).not.toEqual([]);
    });

    it('is the one list without an order: not another of the report, nor the brokers of another answer', () => {
        const moved = {...report([10, 11, 12]), summary: {holdings: [{asset_id: 7}, {asset_id: 4}]}};
        expect(differences(report([11, 12, 10]), moved, {route: REPORT})).toEqual(['.summary.holdings.0.asset_id: 4 ≠ 7', '.summary.holdings.1.asset_id: 7 ≠ 4']);
        expect(differences({broker_ids: [2, 1]}, {broker_ids: [1, 2]}, {route: REPORT})).toHaveLength(2);
        expect(differences(report([2, 1]), report([1, 2]), {route: ALLOCATION})).toHaveLength(2);
    });
});

describe('countValues', () => {
    it('counts the leaves, a null included', () => {
        expect(countValues({a: 1, b: [null, 'x'], c: {}})).toBe(3);
    });
});

describe('an indicator recorded alone', () => {
    const PRICES = 'POST /api/v1/assets/prices/query';
    const answer = (value: number, more: Record<string, unknown> = {}) => ({items: [{prices: [{close: value}], signals: [{status: 'ok', availability: {input_coverage: {requested_points: 40, missing_points: 0}}, warmup: {used_points: 9}, series: [{points: [{value}]}], ...more}]}]});

    it('may have read another number of days, and differ in the last digits', () => {
        const beside = answer(100.000001, {availability: {input_coverage: {requested_points: 260, missing_points: 0}}, warmup: {used_points: 200}});
        beside.items[0].prices = [{close: 100}];
        expect(differences(answer(100), beside, {route: PRICES})).toEqual([]);
        expect(differences(answer(100), beside, {route: PROFILE})).not.toEqual([]);
    });

    it('is read on the scale of its largest value, one indicator at a time', () => {
        const macd = (small: number, large = 2) => ({series: [{points: [{value: large}, {value: small}]}]});
        const two = (small: number, other: number) => ({items: [{signals: [macd(small), macd(other, 1e-6)]}]});
        expect(differences(two(1e-7, 1e-9), two(1.5e-7, 1e-9), {route: PRICES})).toEqual([]);
        // The second one is a million times smaller: the same distance is a difference.
        expect(differences(two(1e-7, 1e-9), two(1e-7, 5.1e-8), {route: PRICES})).toHaveLength(1);
    });

    it.each([
        ['a value that is not the same', answer(100), answer(100.001), '.items.0.signals.0.series.0.points.0.value'],
        ['its state', answer(100), answer(100, {status: 'partial'}), '.items.0.signals.0.status'],
        ['another count', answer(100), answer(100, {availability: {input_coverage: {requested_points: 40, missing_points: 2}}}), 'missing_points'],
        ['a price, exact to the last digit', answer(100), {items: [{...answer(100).items[0], prices: [{close: 100.000001}]}]}, '.items.0.prices.0.close'],
    ])('may not differ in %s', (_case, recorded, live, field) => {
        expect(differences(recorded, live, {route: PRICES}).join()).toContain(field);
    });
});

it('a pair with no rate may count its missing days on another range, in the rates alone', () => {
    const RATES = 'POST /api/v1/fx/currencies/convert';
    const answer = (first_date: string, count: number, last_date = '2027-02-11') => ({fx_issues: [{code: 'rate_not_found', first_date, last_date, count}]});
    expect(differences(answer('2027-02-11', 1), answer('2027-02-04', 8), {route: RATES})).toEqual([]);
    expect(differences(answer('2027-02-11', 1), answer('2027-02-11', 1, '2027-02-10'), {route: RATES})).toHaveLength(1);
    expect(differences({items: [answer('2027-02-11', 1)]}, {items: [answer('2027-02-04', 8)]}, {route: 'POST /api/v1/assets/prices/query'})).toHaveLength(2);
});

describe('the figures of two answers, however they are written', () => {
    it.each([
        ['10.000000', '10'],
        ['1E+1', 10],
        ['-0.050', '-0.05'],
        ['0.000', '0'],
        ['-0', 0],
        [1e-7, '0.0000001'],
    ])('%j is %j', (a, b) => {
        expect(exactNumber(a)).toBe(exactNumber(b));
        expect(differences({v: a}, {v: b}, {asNumbers: true})).toEqual([]);
        expect(differences({v: a}, {v: b})).toHaveLength(1);
    });

    it.each([
        ['10.0000001', '10'],
        ['12345678901234567890.1', '12345678901234567890.2'],
        ['5', '-5'],
        ['2027-02-11', '2027-02-12'],
        ['10 EUR', '10'],
        [null, '0'],
    ])('%j is not %j', (a, b) => {
        expect(differences({v: a}, {v: b}, {asNumbers: true})).toHaveLength(1);
    });
});

it('the bars by year: one index without prices makes the whole recording partial, and only there', () => {
    const answer = (analytic_code: string, status: string) => ({items: [{analytic_code, status}]});
    const route = 'POST /api/v1/risk/query';
    expect(differences(answer('yearly_returns', 'partial'), answer('yearly_returns', 'ok'), {route})).toEqual([]);
    expect(differences(answer('yearly_returns', 'ok'), answer('yearly_returns', 'partial'), {route})).toHaveLength(1);
    expect(differences(answer('yearly_returns', 'partial'), answer('yearly_returns', 'unavailable'), {route})).toHaveLength(1);
    expect(differences(answer('kpi', 'partial'), answer('kpi', 'ok'), {route})).toHaveLength(1);
});

describe('a series the page received by the week', () => {
    const PRICES = 'POST /api/v1/assets/prices/query';
    const RATES = 'POST /api/v1/fx/currencies/convert';
    const DAYS = ['2027-02-05', '2027-02-06', '2027-02-07', '2027-02-08', '2027-02-09'];
    const WEEKS = ['2027-02-07', '2027-02-09'];
    const close = (date: string) => ({date, close: String(100 + DAYS.indexOf(date))});
    const signals = (dates: string[]) => [{instance_id: 'x', series: [{key: 'x', points: dates.map((date) => ({date, value: DAYS.indexOf(date)}))}]}];
    const prices = (dates: string[], resolution: string, sample_bounds: unknown = null) => ({items: [{asset_id: 1, prices: dates.map(close), signals: signals(dates), resolution, sample_bounds}]});
    const daily = prices(DAYS, 'daily');
    const ends = {first: close(DAYS[0]), last: close(DAYS[4])};

    it('is the daily one, on the days the page received', () => {
        expect(differences(daily, prices(WEEKS, 'weekly', ends), {route: PRICES})).toEqual([]);
    });

    it('has no first and last point where no price was asked', () => {
        const without = (answer: typeof daily) => ({items: [{...answer.items[0], prices: []}]});
        expect(differences(without(daily), without(prices(WEEKS, 'weekly')), {route: PRICES})).toEqual([]);
    });

    it.each([
        ['a price', {...prices(WEEKS, 'weekly', ends).items[0], prices: [close(WEEKS[0]), {...close(WEEKS[1]), close: '99'}]}, '.prices.1.close'],
        ['its first point', prices(WEEKS, 'weekly', {...ends, first: close(DAYS[1])}).items[0], '.sample_bounds.first'],
        ['a day the recording lacks', prices([...WEEKS, '2027-02-10'], 'weekly', ends).items[0], '.prices: 2 ≠ 3'],
        ["an indicator's value", {...prices(WEEKS, 'weekly', ends).items[0], signals: [{instance_id: 'x', series: [{key: 'x', points: WEEKS.map((date) => ({date, value: 9}))}]}]}, '.points.0.value'],
    ])('may not differ in %s', (_case, live, field) => {
        expect(differences(daily, {items: [live]}, {route: PRICES}).join()).toContain(field);
    });

    it('is not made of days when it was recorded by the week, and only these two routes sample', () => {
        expect(differences(prices(WEEKS, 'weekly', ends), daily, {route: PRICES})).not.toEqual([]);
        expect(differences(daily, prices(WEEKS, 'weekly', ends), {route: PROFILE})).not.toEqual([]);
    });

    it('is read the same in the rates, one conversion at a time', () => {
        const rate = (request_index: number) => (conversion_date: string) => ({request_index, conversion_date, rate: String(1 + DAYS.indexOf(conversion_date))});
        const answer = (dates: string[], resolution: string, sample_bounds: unknown = null) => {
            const results = [...dates.map(rate(0)), ...DAYS.map(rate(1))];
            return {
                results,
                success_count: results.length,
                samples: [
                    {request_index: 0, resolution, sample_bounds},
                    {request_index: 1, resolution: 'daily', sample_bounds: null},
                ],
                signal_results: [
                    {request_index: 0, signals: signals(dates)},
                    {request_index: 1, signals: signals(DAYS)},
                ],
            };
        };
        const bounds = (first: string) => ({first: rate(0)(first), last: rate(0)(DAYS[4])});
        expect(differences(answer(DAYS, 'daily'), answer(WEEKS, 'weekly', bounds(DAYS[0])), {route: RATES})).toEqual([]);
        expect(differences(answer(DAYS, 'daily'), answer(WEEKS, 'weekly', bounds(DAYS[1])), {route: RATES}).join()).toContain('.samples.0.sample_bounds.first');
    });
});
