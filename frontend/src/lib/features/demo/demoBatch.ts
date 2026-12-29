/**
 * The routes that take a list: prices, rates, events, period changes, profiles, and the assets by their ids.
 *
 * The app puts in one request whatever it misses at that moment, so the same list hardly ever comes twice. A request is
 * therefore read entry by entry, and an entry in pieces, each with one recorded answer:
 *
 * - a daily series (prices, rates, events) is recorded once, whole, and cut to the days asked;
 * - an indicator is recorded on its own, once for each period: its values and its state depend on the first day asked, so
 *   it cannot be cut out of the whole history. The ones of the settings' preview, computed on the points the page sends,
 *   are taken one by one too;
 * - anything else is recorded entry by entry.
 *
 * The pieces are then put back in the order asked. An indicator recorded alone differs from the same one asked beside
 * others by less than one part in ten million, and in how many days it read before the period: the only difference the
 * demo accepts, with the days a pair of currencies without rates says it lacks, which no screen reads. A sampled series is always answered day by day, as the app allows: the chart groups the days itself.
 *
 * @module features/demo/demoBatch
 */

import {addDays, daysBetween} from '$lib/utils/dateOnly';
import type {DemoFrame, DemoRequest, Json} from './demoKey';

/** A question with one recorded answer. */
export interface BatchPiece {
    ask: DemoRequest;
    /** What of the live answer is worth recording. */
    keep(answer: unknown): unknown;
    /** What the entry asked of it; null when the recording does not hold it. */
    cut(kept: unknown): unknown;
    /** For an indicator: what its place in the answer holds when the demo has none by choice, so that the rest of the list is answered. */
    declined?(message: string): unknown;
}

export interface DemoAnswer {
    status: number;
    body: unknown;
}

export interface Batch {
    pieces: BatchPiece[];
    /** From the pieces' cuts, in their order, to the answer. */
    join(cuts: unknown[]): DemoAnswer;
}

interface Range {
    start: string;
    end?: string | null;
}

export const PRICES = '/api/v1/assets/prices/query';
export const EVENTS = '/api/v1/assets/events/query';
export const RATES = '/api/v1/fx/currencies/convert';

/** Names of an entry, given by the page to find its answer or to have it drawn: not part of the question. */
const LABELS = ['key', 'max_points', 'sample_like'];
/** Fields that say nothing when they are empty (`saysNothing` has the one exception). */
const OPTIONAL = new Set(['target_currency', 'signals', 'annotation_requests', 'resolution', 'keys', 'changes', 'range_start', ...LABELS]);
/** The events route takes no «from the first day»: this is before any of them, and the end is after any announced one. */
const BEFORE_ANY_EVENT = '1900-01-01';
const EVENTS_AHEAD_DAYS = 3650;

const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
const isEmpty = (value: unknown) => value === undefined || value === null || (Array.isArray(value) && value.length === 0);
/** No `keys` is every voice of a profile, and an empty list is none: read for its changes alone. */
const saysNothing = (name: string, value: unknown) => OPTIONAL.has(name) && isEmpty(value) && !(name === 'keys' && Array.isArray(value));
/** The entry without `names` and without what says nothing. What is left, a field written tomorrow too, stays in the question. */
const rest = (entry: Json, names: readonly string[]): Json => Object.fromEntries(Object.entries(entry).filter(([name, value]) => !names.includes(name) && !saysNothing(name, value)));
const firstItem = (answer: unknown) => (answer as {items: Json[]}).items[0];
const inside = (day: string, {start, end}: Range) => (start === 'min' || day >= start) && (isEmpty(end) || day <= (end as string));

interface MissingRate {
    code: string;
    from_currency: string;
    last_date: string;
}
interface PriceDay {
    date: string;
    currency: string;
}
interface EventDay {
    date: string;
    value: {code: string};
}
/**
 * The rates an answer says it lacks, counted over the days asked as the backend does: what had no rate stayed in its own
 * currency, and that is so up to the last day the whole history says it of. After it, the currency is only the asset's.
 */
const missingRates = (issues: unknown, prices: PriceDay[], events: EventDay[]): unknown[] =>
    ((issues ?? []) as MissingRate[]).flatMap((issue) => {
        const values = issue.code === 'event_rate_missing' ? events.map(({date, value}) => ({date, currency: value.code})) : prices;
        const days = [...new Set(values.filter(({date, currency}) => currency === issue.from_currency && date <= issue.last_date).map(({date}) => date))];
        return days.length === 0 ? [] : [{...issue, first_date: days[0], last_date: days.at(-1), count: days.length}];
    });

/** One indicator, alone. Its name on the page is not part of the question. */
const alone = (signal: Json): Json => ({...signal, instance_id: signal.signal_code, params: signal.params ?? {}});
const named = (result: unknown, signal: Json) => ({...(result as Json), instance_id: signal.instance_id});

/** An indicator without figures, as the backend writes one it could not calculate: the page shows the message in the place of the line, and does not keep the answer. */
const failed = (signal: Json, message: string): Json => ({
    instance_id: signal.instance_id,
    signal_code: signal.signal_code,
    implementation_version: null,
    normalized_params: signal.params ?? {},
    status: 'failed',
    series: [],
    availability: null,
    warmup: null,
    annotations: [],
    warnings: [],
    error: {code: 'invalid_params', message, details: {}, retryable: false},
    data_quality: null,
});

type Reader = (entry: Json, frame: DemoFrame) => BatchPiece[];

const same = (answer: unknown) => answer;

const priceReader: Reader = (entry, {recordedOn}) => {
    const range = entry.date_range as Range;
    const base = rest(entry, [...LABELS, 'date_range', 'include_price', 'include_events', 'signals']);
    const series: BatchPiece = {
        ask: post(PRICES, [{...base, date_range: {start: 'min', end: recordedOn}, include_price: true, include_events: true}]),
        keep: same,
        cut: (kept) => {
            const whole = firstItem(kept);
            const days = <T extends {date: string}>(rows: unknown) => (rows as T[]).filter((row) => inside(row.date, range));
            const prices = days<PriceDay>(whole.prices);
            // The route's own defaults: the prices unless refused, the events only when asked. A price is converted all the same.
            const events = entry.include_events === true ? days<EventDay>(whole.events) : [];
            return {...whole, prices: entry.include_price === false ? [] : prices, events, fx_issues: missingRates(whole.fx_issues, prices, events)};
        },
    };
    const signals = ((entry.signals ?? []) as Json[]).map((signal) => ({
        ask: post(PRICES, [{...base, date_range: range, include_price: false, include_events: false, signals: [alone(signal)]}]),
        keep: same,
        cut: (kept: unknown) => named((firstItem(kept).signals as unknown[])[0], signal),
        declined: (message: string) => failed(signal, message),
    }));
    return [series, ...signals];
};

interface Rates {
    results: Array<{conversion_date: string; request_index: number}>;
    errors: unknown[];
    fx_issues: unknown[];
    signal_results: Array<{signals: unknown[]}>;
    samples: unknown[];
}

const rateReader: Reader = (entry, {recordedOn}) => {
    const range = entry.date_range as Range;
    const base = rest(entry, [...LABELS, 'date_range', 'signals']);
    const {code} = entry.from_amount as {code: string};
    const series: BatchPiece = {
        // A pair without rates is refused when it comes alone: beside a currency turned into itself, it says what is missing.
        ask: post(RATES, [
            {...base, date_range: {start: 'min', end: recordedOn}},
            {from_amount: {code, amount: '1'}, to: code, date_range: {start: recordedOn, end: recordedOn}},
        ]),
        keep: (answer) => {
            const {results, errors, fx_issues, samples} = answer as Rates;
            return {results: results.filter((row) => row.request_index === 0), errors, fx_issues, samples: samples.slice(0, 1)};
        },
        cut: (kept) => {
            const whole = kept as Rates;
            // A range with no end is its first day alone.
            const last = range.end ?? (range.start === 'min' ? recordedOn : range.start);
            const results = whole.results.filter((row) => inside(row.conversion_date, {start: range.start, end: last}));
            const first = whole.results[0]?.conversion_date;
            // The days without a rate: before the first one, or all of them. The backend counts those asked, and so does this.
            const without = first === undefined ? recordedOn : addDays(first, -1);
            if (range.start === 'min' || range.start > without) return {...whole, results};
            const last_date = last > without ? without : last;
            return {...whole, results, fx_issues: [{code: 'rate_not_found', from_currency: code, to_currency: entry.to, first_date: range.start, last_date, count: daysBetween(range.start, last_date) + 1}]};
        },
    };
    const signals = ((entry.signals ?? []) as Json[]).map((signal) => ({
        ask: post(RATES, [{...base, date_range: range, signals: [alone(signal)]}]),
        // The days come with the series: here they would be written once for every indicator.
        keep: (answer: unknown) => (answer as Rates).signal_results[0],
        cut: (kept: unknown) => ({...(kept as Json), signals: [named((kept as {signals: unknown[]}).signals[0], signal)]}),
        declined: (message: string) => ({request_index: 0, from_currency: code, to_currency: entry.to, date_range: range, signals: [failed(signal, message)]}),
    }));
    return [series, ...signals];
};

const eventReader: Reader = (entry, {recordedOn}) => {
    const range = entry.date_range as Range;
    const last = addDays(recordedOn, EVENTS_AHEAD_DAYS);
    return [
        {
            ask: post(EVENTS, [{...rest(entry, ['date_range']), date_range: {start: BEFORE_ANY_EVENT, end: last}}]),
            keep: same,
            cut: (kept) => {
                const whole = firstItem(kept);
                if (range.start < BEFORE_ANY_EVENT || (range.end ?? range.start) > last) return null;
                const asked = {start: range.start, end: range.end ?? range.start};
                const events = (whole.events as EventDay[]).filter((event) => inside(event.date, asked));
                return {...whole, events, fx_issues: missingRates(whole.fx_issues, [], events)};
            },
        },
    ];
};

/** An entry with an answer of its own, recorded as it was asked. */
const entryReader =
    (url: string): Reader =>
    (entry) => [{ask: post(url, [rest(entry, LABELS)]), keep: same, cut: firstItem}];

type Joiner = (entries: unknown[][]) => DemoAnswer;

const joinItems: Joiner = (entries) => ({status: 200, body: {items: entries.map(([item]) => item)}});

const joinPrices: Joiner = (entries) => ({status: 200, body: {items: entries.map(([item, ...signals]) => ({...(item as Json), signals}))}});

const joinRates: Joiner = (entries) => {
    const series = entries.map(([one]) => one as Rates);
    const at = (request_index: number) => (row: unknown) => ({...(row as Json), request_index});
    const results = series.flatMap((one, index) => one.results.map(at(index)));
    const signal_results = entries.flatMap(([, ...groups], index) => (groups.length === 0 ? [] : [at(index)({...(groups[0] as Json), signals: groups.flatMap((group) => (group as {signals: unknown[]}).signals)})]));
    const errors = series.flatMap((one) => one.errors);
    const fx_issues = series.flatMap((one) => one.fx_issues);
    // As the route does: a refusal only when nothing at all could be said.
    if (results.length === 0 && signal_results.length === 0 && errors.length + fx_issues.length > 0) return {status: 404, body: {detail: 'All conversions failed'}};
    return {status: 200, body: {results, success_count: results.length, errors, fx_issues, signal_results, samples: series.flatMap((one, index) => one.samples.map(at(index)))}};
};

const PROFILES = '/api/v1/assets/profile/query';
/** The assets by their ids, which travel in the address. */
const ASSETS = '/api/v1/assets';

const ROUTES: Readonly<Record<string, {read: Reader; join: Joiner}>> = {
    [PRICES]: {read: priceReader, join: joinPrices},
    [RATES]: {read: rateReader, join: joinRates},
    [EVENTS]: {read: eventReader, join: joinItems},
    ...Object.fromEntries(['/api/v1/assets/prices/period-changes', '/api/v1/fx/currencies/period-changes'].map((url) => [url, {read: entryReader(url), join: joinItems}])),
    // The profile says when it was read, beside its entries: the whole answer is each piece's.
    [PROFILES]: {
        read: (entry, frame) => entryReader(PROFILES)(entry, frame).map((piece) => ({...piece, cut: same})),
        join: (entries) => ({status: 200, body: {...(entries[0][0] as Json), items: entries.map(([answer]) => firstItem(answer))}}),
    },
};

/** The rows of some assets: each is written from that asset alone, so each is asked alone. An asset there is not has no row. */
function readAssets({method, url}: DemoRequest): Batch | null {
    const {pathname, searchParams} = new URL(url, 'http://demo.invalid');
    const ids = searchParams.getAll('asset_ids');
    if (method.toUpperCase() !== 'GET' || pathname !== ASSETS || ids.length === 0 || ids.length !== searchParams.size) return null;
    return {
        pieces: ids.map((id) => ({ask: {method: 'GET', url: `${ASSETS}?asset_ids=${id}`, body: null}, keep: same, cut: same})),
        join: (rows) => ({status: 200, body: rows.flat()}),
    };
}

/** The request read entry by entry; null when it is not a list one of these routes takes. */
export function readBatch(request: DemoRequest, frame: DemoFrame): Batch | null {
    const assets = readAssets(request);
    if (assets !== null) return assets;
    const route = request.method.toUpperCase() === 'POST' && Object.hasOwn(ROUTES, request.url) ? ROUTES[request.url] : undefined;
    if (!route || !Array.isArray(request.body) || request.body.length === 0) return null;
    const entries = (request.body as Json[]).map((entry) => route.read(entry, frame));
    return {
        pieces: entries.flat(),
        join: (cuts) => {
            let from = 0;
            return route.join(entries.map(({length}) => cuts.slice(from, (from += length))));
        },
    };
}
