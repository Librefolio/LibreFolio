/**
 * demoBatch: the lists of prices, rates, events and changes, read entry by entry. `live` plays the backend on an invented
 * history; what it answers for each piece is «recorded», and the demo must put together what it would have answered live.
 */
import {describe, expect, it} from 'vitest';
import {addDays, daysBetween} from '$lib/utils/dateOnly';
import {EVENTS, PRICES, RATES} from './demoBatch';
import {answerQuestion, readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';

type Json = Record<string, unknown>;

const RECORDED_ON = '2027-02-11';
const FIRST_DAY = '2026-01-05';
const RECORDING: DemoFrame = {recordedOn: RECORDED_ON, periods: [{name: '1M', start: '2027-01-11'}]};
const MONTH = {start: '2027-01-11', end: RECORDED_ON};

const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
const daysFrom = (start: string, end: string) => {
    const days: string[] = [];
    for (let day = start === 'min' || start < FIRST_DAY ? FIRST_DAY : start; day <= end && day <= RECORDED_ON; day = addDays(day, 1)) days.push(day);
    return days;
};

interface Entry {
    asset_id: number;
    from_amount: {code: string; amount: string};
    to: string;
    date_range: {start: string; end: string};
    include_price?: boolean;
    include_events?: boolean;
    target_currency?: string;
    signals?: Array<{instance_id: string; signal_code: string; params?: Json}>;
}

const EVENT_DAYS = ['2026-03-02', '2027-01-20', '2027-06-01'];
/** An indicator that says which period it was computed on: cut out of another period, it would show. */
const indicator = ({instance_id, signal_code, params}: NonNullable<Entry['signals']>[number], {start, end}: Entry['date_range']) => ({
    instance_id,
    signal_code,
    normalized_params: params,
    status: start === 'min' ? 'partial' : 'ok',
    series: [{points: [{date: end, value: `${signal_code} since ${start}`}]}],
});

/** The assets are in euro, whose rates begin here: a price or an event of a day before stays in euro, and is counted. */
const FIRST_RATE = '2026-04-10';
const currencyOn = (day: string, target?: string) => (target && day >= FIRST_RATE ? target : 'EUR');
const failed = (code: string, days: string[], to?: string) => {
    const missing = days.filter((day) => to && currencyOn(day, to) !== to);
    return missing.length === 0 ? [] : [{code, from_currency: 'EUR', to_currency: to, first_date: missing[0], last_date: missing.at(-1), count: missing.length}];
};
const priceItem = ({asset_id, date_range, include_price = true, include_events = false, signals = [], target_currency}: Entry) => {
    const days = daysFrom(date_range.start, date_range.end);
    const events = include_events ? EVENT_DAYS.filter((date) => (date_range.start === 'min' || date >= date_range.start) && date <= date_range.end && date <= RECORDED_ON) : [];
    return {
        asset_id,
        prices: include_price ? days.map((date) => ({date, close: `${asset_id}/${date}`, currency: currencyOn(date, target_currency)})) : [],
        events: events.map((date) => ({date, type: 'DIVIDEND', value: {code: currencyOn(date, target_currency), amount: '1'}})),
        errors: [],
        // The prices are converted even when they are not asked for.
        fx_issues: [...failed('rate_not_found', days, target_currency), ...failed('event_rate_missing', events, target_currency)],
        signals: signals.map((signal) => indicator(signal, date_range)),
        resolution: 'daily',
        sample_bounds: null,
    };
};

/** `ILS` has no rate. */
function rates(asked: Entry[]): Json | null {
    const entries = asked.map((entry) => ({...entry, date_range: {...entry.date_range, end: entry.date_range.end ?? entry.date_range.start}}));
    const results = entries.flatMap(({from_amount, to, date_range}, request_index) => (to === 'ILS' ? [] : daysFrom(date_range.start, date_range.end).map((conversion_date) => ({from_amount, to_amount: {code: to}, conversion_date, rate: `${from_amount.code}${to}`, request_index}))));
    const signal_results = entries.flatMap(({from_amount, to, date_range, signals}, request_index) => (signals?.length ? [{request_index, from_currency: from_amount.code, to_currency: to, signals: signals.map((signal) => indicator(signal, date_range))}] : []));
    const fx_issues: Json[] = entries.flatMap(({from_amount, to, date_range: {start, end}}) => {
        // Every day asked that has no rate on it or before it, counted. «From the first day» of a pair with none is the last one.
        const first_date = start !== 'min' ? start : to === 'ILS' ? end : FIRST_DAY;
        const last_date = to === 'ILS' || end < FIRST_DAY ? end : addDays(FIRST_DAY, -1);
        return first_date > last_date ? [] : [{code: 'rate_not_found', from_currency: from_amount.code, to_currency: to, first_date, last_date, count: daysBetween(first_date, last_date) + 1}];
    });
    if (results.length + signal_results.length === 0) return null;
    return {results, success_count: results.length, errors: [], fx_issues, signal_results, samples: entries.map((_entry, request_index) => ({request_index, resolution: 'daily', sample_bounds: null}))};
}

/** An asset that was deleted: the route skips it. */
const GONE = 9;

function live({method, url, body}: DemoRequest): unknown {
    if (method === 'GET') return new URL(url, 'http://demo.invalid').searchParams.getAll('asset_ids').flatMap((id) => (Number(id) === GONE ? [] : [{asset_id: Number(id)}]));
    const entries = body as Entry[];
    if (url === RATES) return rates(entries);
    if (url === PRICES) return {items: entries.map(priceItem)};
    if (url === EVENTS)
        return {
            items: entries.map(({asset_id, date_range: {start, end}, target_currency}) => {
                const events = EVENT_DAYS.filter((date) => date >= start && date <= end);
                return {asset_id, events: events.map((date) => ({date, value: {code: currencyOn(date, target_currency), amount: '1'}})), errors: [], fx_issues: failed('event_rate_missing', events, target_currency)};
            }),
        };
    if (url.endsWith('/profile/query')) return {as_of: `${RECORDED_ON}T08:00:00Z`, items: entries.map((entry) => ({asset_id: entry.asset_id, asked: entry}))};
    return {items: entries.map((entry) => ({asked: entry}))};
}

/** The demo's answer, without what the bar is told: with exact answers only, nothing. */
async function ask(request: DemoRequest, kept: ReadonlyMap<string, unknown>) {
    const found = await answerQuestion(readQuestion(request, RECORDING), async (key) => kept.get(key));
    if ('missing' in found) return found;
    const {notices, ...answer} = found;
    expect([...notices.values()].filter((notice) => notice !== null)).toEqual([]);
    return answer;
}

/** What the recorder does with one request: every piece asked live, and kept. */
function record(...requests: DemoRequest[]) {
    const kept = new Map<string, unknown>();
    for (const request of requests) for (const {key, ask, keep} of readQuestion(request, RECORDING).pieces) kept.set(key, structuredClone(keep(live(ask))));
    return {kept, ask: (request: DemoRequest) => ask(request, kept)};
}

const signal = (instance_id: string, signal_code: string, params: Json = {period: 14}) => ({instance_id, signal_code, params});
const price = (asset_id: number, more: Json = {}) => ({asset_id, date_range: MONTH, ...more});
const pair = (code: string, to: string, more: Json = {}) => ({from_amount: {code, amount: '1'}, to, date_range: MONTH, ...more});

describe('prices', () => {
    const ASSETS = post(PRICES, [price(1), price(2)]);

    it.each([
        {asked: 'a period', body: [price(1)]},
        {asked: 'two assets, the other way round', body: [price(2), price(1)]},
        {asked: 'a year for one and a day for another', body: [price(1, {date_range: {start: '2026-02-11', end: RECORDED_ON}}), price(2, {date_range: {start: '2026-07-01', end: '2026-07-01'}})]},
        {asked: 'the days missing before a period', body: [price(1, {date_range: {start: '2026-02-11', end: '2027-01-10'}})]},
        {asked: 'from the first day', body: [price(1, {date_range: {start: 'min', end: RECORDED_ON}})]},
        {asked: 'from before the first day', body: [price(1, {date_range: {start: '2019-01-01', end: RECORDED_ON}})]},
        {asked: 'events beside the prices', body: [price(1, {include_events: true})]},
        {asked: 'events without prices', body: [price(1, {include_events: true, include_price: false})]},
    ])('$asked: as the backend would answer', async ({body}) => {
        const request = post(PRICES, body);
        expect(await record(ASSETS).ask(request)).toEqual({status: 200, body: live(request)});
    });

    it('are recorded once for each asset, whatever is asked of them', () => {
        const {kept} = record(ASSETS, post(PRICES, [price(1, {include_price: false, max_points: 90, key: 'asset:1'}), price(2, {sample_like: 'asset:1', date_range: {start: '2026-07-01', end: '2026-08-01'}})]));
        expect(kept.size).toBe(2);
    });

    it('come day by day whatever the width of the card', async () => {
        const {ask} = record(ASSETS);
        const card = (max_points: number) => ask(post(PRICES, [price(1, {key: 'asset:1', max_points}), price(2, {sample_like: 'asset:1'})]));
        expect(await card(60)).toEqual(await card(900));
        expect(await card(60)).toEqual({status: 200, body: live(ASSETS)});
    });

    it.each([
        ['an asset nobody recorded', price(9)],
        ['another currency', price(1, {target_currency: 'USD'})],
        ['a step of its own', price(1, {resolution: 'weekly'})],
        ['a field written tomorrow', price(1, {adjusted: true})],
    ])('with %s are not available', async (_case, entry) => {
        expect(await record(ASSETS).ask(post(PRICES, [price(2), entry]))).toEqual({missing: expect.stringContaining(`"asset_id":${entry.asset_id}`)});
    });

    it.each([
        {asked: 'after the first rate', start: '2026-05-01'},
        {asked: 'from before it', start: '2026-03-01'},
        {asked: 'from the first day', start: 'min'},
        {asked: 'only days before it', start: '2026-03-01', end: '2026-03-31'},
        {asked: 'up to the day before it', start: '2026-04-09', end: '2026-04-09'},
        {asked: 'the first rate alone', start: FIRST_RATE, end: FIRST_RATE},
    ])('in another currency, $asked: converted, with the days without a rate counted among those asked', async ({start, end = RECORDED_ON}) => {
        const converted = (more: Json) => post(PRICES, [price(1, {target_currency: 'USD', date_range: {start, end}, ...more})]);
        const {ask, kept} = record(post(PRICES, [price(1, {target_currency: 'USD'})]));
        expect(kept.size).toBe(1);
        for (const more of [{}, {include_events: true}, {include_events: true, include_price: false}]) expect(await ask(converted(more))).toEqual({status: 200, body: live(converted(more))});
        if (start !== 'min') {
            const events = post(EVENTS, [{asset_id: 1, target_currency: 'USD', date_range: {start, end}}]);
            expect(await record(events).ask(events)).toEqual({status: 200, body: live(events)});
        }
    });
});

describe('an indicator', () => {
    const chart = (signals: Json[], date_range = MONTH) => post(PRICES, [price(1, {date_range, signals})]);
    const YEAR = {start: '2026-02-11', end: RECORDED_ON};
    const SIX = ['EMA', 'SMA', 'MACD', 'RSI', 'BOLLINGER', 'RISK_DRAWDOWN'].map((code) => signal(code.toLowerCase(), code));

    it('is answered under the name the page gave it, any of them in any order', async () => {
        const {ask} = record(chart(SIX));
        for (const signals of [[SIX[3]], [SIX[5], SIX[0]], SIX.map((one, index) => ({...one, instance_id: `mine-${index}`}))]) expect(await ask(chart(signals))).toEqual({status: 200, body: live(chart(signals))});
    });

    it('is the one of its own period, never cut out of another', async () => {
        const {ask} = record(chart(SIX), chart(SIX, YEAR));
        expect(await ask(chart(SIX, YEAR))).toEqual({status: 200, body: live(chart(SIX, YEAR))});
        const other = {start: addDays(MONTH.start, 1), end: RECORDED_ON};
        expect(await ask(chart(SIX, other))).toEqual({missing: expect.stringContaining('"EMA"')});
    });

    it('with other parameters is not available', async () => {
        expect(await record(chart(SIX)).ask(chart([signal('ema', 'EMA', {period: 50})]))).toHaveProperty('missing');
    });

    it('on a pair of currencies comes with the rates, which are not written again beside it', async () => {
        const rate = (signals: Json[]) => post(RATES, [pair('EUR', 'GBP'), pair('EUR', 'USD', {signals})]);
        const two = [signal('a', 'EMA'), signal('b', 'RSI')];
        const {ask, kept} = record(rate(two));
        expect(await ask(rate(two))).toEqual({status: 200, body: live(rate(two))});
        const beside = [...kept].filter(([key]) => key.includes('"signals"')).map(([, answer]) => answer);
        expect(beside).toHaveLength(2);
        expect(JSON.stringify(beside)).not.toContain('conversion_date');
    });
});

describe('rates', () => {
    const PAIRS = post(RATES, [pair('EUR', 'USD'), pair('USD', 'EUR'), pair('EUR', 'ILS')]);

    it.each([
        {asked: 'two directions', body: [pair('USD', 'EUR'), pair('EUR', 'USD')]},
        {asked: 'the same pair for two missing stretches', body: [pair('EUR', 'USD', {date_range: {start: '2026-02-11', end: '2026-03-11'}}), pair('EUR', 'USD', {date_range: {start: '2027-01-01', end: '2027-01-02'}})]},
        {asked: 'one day', body: [pair('EUR', 'USD', {date_range: {start: '2026-07-01', end: '2026-07-01'}})]},
        {asked: 'from the first day', body: [pair('EUR', 'USD', {date_range: {start: 'min', end: RECORDED_ON}})]},
        {asked: 'from before the first rate', body: [pair('EUR', 'USD', {date_range: {start: '2017-02-11', end: RECORDED_ON}}), pair('USD', 'EUR')]},
        {asked: 'the day before the first rate', body: [pair('EUR', 'USD', {date_range: {start: addDays(FIRST_DAY, -1), end: RECORDED_ON}})]},
        {asked: 'only days before the first rate, among others', body: [pair('EUR', 'USD', {date_range: {start: '2025-01-01', end: '2025-01-31'}}), pair('USD', 'EUR')]},
        {asked: 'one day, with no end', body: [pair('EUR', 'USD', {date_range: {start: '2027-01-20'}}), pair('USD', 'EUR', {date_range: {start: '2025-01-01'}})]},
        {asked: 'a pair with no rate among the others', body: [pair('EUR', 'ILS'), pair('EUR', 'USD')]},
    ])('$asked: as the backend would answer', async ({body}) => {
        const request = post(RATES, body);
        expect(await record(PAIRS).ask(request)).toEqual({status: 200, body: live(request)});
    });

    it('of a pair with no rate, alone, are a 404', async () => {
        expect(live(post(RATES, [pair('EUR', 'ILS')]))).toBeNull();
        expect(await record(PAIRS).ask(post(RATES, [pair('EUR', 'ILS')]))).toHaveProperty('status', 404);
    });

    it('only from before the first rate, alone, are a 404', async () => {
        const request = post(RATES, [pair('EUR', 'USD', {date_range: {start: '2025-01-01', end: '2025-01-31'}})]);
        expect(live(request)).toBeNull();
        expect(await record(PAIRS).ask(request)).toHaveProperty('status', 404);
    });

    it.each([
        ['another amount', pair('EUR', 'USD', {from_amount: {code: 'EUR', amount: '250'}})],
        ['a pair nobody recorded', pair('EUR', 'SEK')],
    ])('with %s are not available', async (_case, entry) => {
        expect(await record(PAIRS).ask(post(RATES, [entry]))).toHaveProperty('missing');
    });
});

describe('events', () => {
    const ask = (start: string, end: string) => post(EVENTS, [{asset_id: 1, date_range: {start, end}}]);

    it('are cut to the days asked, the announced ones included', async () => {
        const recorded = record(ask(...(Object.values(MONTH) as [string, string])));
        for (const request of [ask('2027-01-01', '2027-02-01'), ask('2026-01-01', '2028-01-01'), ask('2027-03-01', '2027-04-01')]) expect(await recorded.ask(request)).toEqual({status: 200, body: live(request)});
        expect(await recorded.ask(ask('2027-02-01', '2040-01-01'))).toHaveProperty('missing');
        // One recording for every range.
        expect(recorded.kept.size).toBe(1);
    });
});

describe('the assets by their ids', () => {
    const assets = (...ids: number[]): DemoRequest => ({method: 'GET', url: `/api/v1/assets?${ids.map((id) => `asset_ids=${id}`).join('&')}`, body: null});

    it('any of them, in the order asked, from the answer of each one alone; one that is not there has no row', async () => {
        const {ask, kept} = record(assets(1), assets(2, 3), assets(GONE));
        expect(kept.size).toBe(4);
        expect(await ask(assets(3, 1))).toEqual({status: 200, body: [{asset_id: 3}, {asset_id: 1}]});
        expect(await ask(assets(2, GONE, 1))).toEqual({status: 200, body: live(assets(2, GONE, 1))});
        expect(await ask(assets(1, 4))).toHaveProperty('missing');
    });

    it('with anything else in the address it is another question', async () => {
        const {ask} = record(assets(1));
        expect(await ask({...assets(1), url: `${assets(1).url}&written_tomorrow=1`})).toHaveProperty('missing');
    });
});

describe('the entries with an answer of their own', () => {
    it.each(['/api/v1/assets/prices/period-changes', '/api/v1/fx/currencies/period-changes', '/api/v1/assets/profile/query'])('%s: any of them, in the order asked', async (url) => {
        const entry = (asset_id: number) => ({asset_id, as_of: RECORDED_ON, range_start: MONTH.start});
        const {ask, kept} = record(post(url, [entry(1), entry(2), entry(3)]));
        expect(kept.size).toBe(3);
        const some = post(url, [entry(3), entry(1)]);
        expect(await ask(some)).toEqual({status: 200, body: live(some)});
        expect(await ask(post(url, [entry(1), entry(4)]))).toHaveProperty('missing');
        expect(await ask(post(url, [{...entry(1), range_start: addDays(MONTH.start, 1)}]))).toHaveProperty('missing');
    });

    it('a profile read for its changes alone keeps asking for no voice: an empty list is not a list left out', async () => {
        const url = '/api/v1/assets/profile/query';
        const day = {asset_id: 1, date_range: {start: RECORDED_ON}};
        const changesOnly = post(url, [{...day, keys: [], changes: {key: 'ter', page: 0}}]);
        const {ask, kept} = record(changesOnly, post(url, [day]));
        expect(await ask(changesOnly)).toEqual({status: 200, body: live(changesOnly)});
        expect(await ask(post(url, [{...day, keys: null, changes: null}])), 'nothing said is every voice').toEqual({status: 200, body: live(post(url, [day]))});
        expect(kept.size).toBe(2);
        const {ask: onlyWhole} = record(post(url, [day]));
        expect(await onlyWhole(post(url, [{...day, keys: []}])), 'no voice is not every voice').toHaveProperty('missing');
    });
});
