/**
 * The closest recorded answer, for a question nobody recorded as it was asked.
 *
 * Three things a visitor writes freely may differ from the recording: the days, what is left out of the allocation, and
 * the numbers typed by hand. `LOOSE` lists them, route by route. A question is compared without them, and every other
 * field must be equal: a currency, a broker, a benchmark, a field written tomorrow never get another one's answer.
 *
 * Among the recorded questions that are equal in the rest: the closest start wins, then the longest period, then the set
 * of assets of the laboratory that misses fewest of those asked, then the closest numbers, then the first recorded (the
 * recorder asks with the app's own defaults first). Pure: the same question has the same answer whatever was asked before.
 *
 * A ready period is answered by itself: one missing is a hole in the recording, and stays one. Only those left out by
 * choice for the brokers of a portfolio (`DemoFrame.portfolioPeriods`) get the closest of the kept ones, and no farther one:
 * the questions of a page would have figures of different periods.
 *
 * The changes of a price or a rate are never another period's: they stand beside a line that has the very days asked, and
 * would contradict it. The recorded answer gives them its shape, and what depends on the days is empty (`emptyChanges`).
 *
 * A rolling figure is never another window's: the window is written on its button, and the curve would belie it. One written
 * by hand has no answer (`isCustomWindow`, `isCustomRiskWindow`), and one that a single press shows is a hole when missing.
 *
 * @module features/demo/demoNearest
 */

import {CALENDAR_RETURN_PRESETS, calendarReturnWindowDays, DEFAULT_CALENDAR_RETURN_WINDOW} from '$lib/components/charts/calendarReturnWindow';
import {daysBetween} from '$lib/utils/dateOnly';
import {ALLOCATION, questionKey, readKey, type DemoFrame, type DemoPeriod, type DemoRequest, type Json} from './demoKey';
import type {DemoNotice} from './demoNotice';
import {isSetCut, isYearlyCut, LOTS, PLANNER_SOURCE} from './demoParts';

export interface Near {
    key: string;
    /** What to tell for each family the question belongs to; null where its own part is the recorded one. */
    notices: Array<readonly [family: string, notice: DemoNotice | null]>;
    /** What of the recorded answer is true of this question too, when it is not all of it. */
    trim?(recorded: unknown): unknown;
}

export const RISK = '/api/v1/risk/query';
export const ELIGIBILITY = '/api/v1/risk/eligibility';
export const COMPUTE = '/api/v1/tools/compute';
const PRICES = '/api/v1/assets/prices/query';
const RATES = '/api/v1/fx/currencies/convert';
const CHANGES = ['/api/v1/assets/prices/period-changes', '/api/v1/fx/currencies/period-changes'];

/** The days of a question: `min` is «from the first day»; a change up to a day has no start. */
interface Days {
    start: string | null;
    end: string | null;
}

interface Loose {
    /** `rows`: the rows asked are among the recorded ones, which are cut to them. The answer is exact: nothing is told. */
    kind: 'period' | 'filter' | 'example' | 'rows';
    /** The object that holds the fields, inside the body. */
    within(body: unknown): Json | undefined;
    fields: readonly string[];
    /** How far the recorded fields are from the ones asked; null when they are no answer. Zero where it does not matter. */
    distance?(asked: Json, recorded: Json): number | null;
    /** How many of the things asked the recorded one does not hold at all: it counts before the numbers. */
    lacks?(asked: Json, recorded: Json): number;
    /** The families this part speaks for, when they are fewer than the question's. */
    family?: string;
}

const at = (body: unknown, ...path: Array<string | number>): Json | undefined => {
    const found = path.reduce<unknown>((node, step) => (node as Record<string | number, unknown> | null | undefined)?.[step], body);
    return found !== null && typeof found === 'object' ? (found as Json) : undefined;
};
const post = (path: string) => `POST ${path}`;

const RANGE = ['date_range'];
const FROM_RANGE = (fields: Json): Days => {
    const {start, end} = (fields.date_range ?? {}) as Partial<Days>;
    return {start: start ?? 'min', end: end ?? null};
};
/** Where a route writes its days, and how to read them. */
const DAYS: Readonly<Record<string, {within: Loose['within']; fields: readonly string[]; read(fields: Json): Days}>> = {
    ...Object.fromEntries(['/api/v1/portfolio/report', '/api/v1/portfolio/positions-series', ALLOCATION, LOTS, RISK, ELIGIBILITY, '/api/v1/assets/coupons/query'].map((path) => [post(path), {within: (body: unknown) => at(body), fields: RANGE, read: FROM_RANGE}])),
    ...Object.fromEntries([PRICES, RATES, '/api/v1/assets/profile/query'].map((path) => [post(path), {within: (body: unknown) => at(body, 0), fields: RANGE, read: FROM_RANGE}])),
    ...Object.fromEntries(CHANGES.map((path) => [post(path), {within: (body: unknown) => at(body, 0), fields: ['range_start', 'as_of'], read: ({range_start = null, as_of = null}: Json) => ({start: range_start, end: as_of}) as Days}])),
    [post(PLANNER_SOURCE)]: {within: (body) => at(body), fields: ['as_of'], read: ({as_of = null}) => ({start: as_of, end: as_of}) as Days},
};

/** The routes drawn beside a daily line, which always has the days asked: the changes, and the indicators of prices and rates. */
const BESIDE_A_LINE: ReadonlySet<string> = new Set([PRICES, RATES, ...CHANGES].map(post));

/**
 * The changes over days nobody recorded, in the shape of recorded ones: the change of the period is empty, as where a price
 * is missing. The fixed periods count back from the last day alone: up to the day of the recording they are exact, up to
 * another one they are empty too.
 */
function emptyChanges(recorded: unknown, as_of: string, recordedOn: string): unknown {
    const empty = (period: Json) => Object.fromEntries(Object.entries(period).map(([name, value]) => [name, name.endsWith('change_ratio') ? null : value]));
    const {items, ...rest} = recorded as Json & {items: Array<Json & {periods: Json[]}>};
    return {...rest, items: items.map((item) => ({...item, as_of, periods: as_of === recordedOn ? item.periods : item.periods.map(empty), range_change: null, errors: []}))};
}

/** The fields typed by hand in every risk analysis, and those of each one: by code, and by method for the two stresses. */
const CURVE = /^trajectory_/;
const RISK_RATES = ['risk_free_annual_rate', 'target_annual_return'];
const RISK_TYPED: Readonly<Record<string, readonly string[]>> = {
    'stress hypothetical': ['bucket_shocks'],
    'stress historical_replay': ['replay_range', 'proxy_assets', 'excluded_assets'],
    simulation: ['horizon_days', 'path_count', 'bootstrap_seed', 'random_seed', 'sobol_start_index', 'history_start', 'history_end'],
};

/** How far two sets of numbers are, name by name: a name one of them lacks counts as zero. */
function apart(a: unknown, b: unknown): number {
    const [one, other] = [a ?? {}, b ?? {}] as Json[];
    const names = new Set([...Object.keys(one), ...Object.keys(other)]);
    return [...names].reduce((sum, name) => {
        const [x, y] = [one[name] ?? 0, other[name] ?? 0].map(Number);
        return sum + (Number.isNaN(x) || Number.isNaN(y) ? Number(one[name] !== other[name]) : Math.abs(x - y));
    }, 0);
}
const RISK_DISTANCE: Readonly<Record<string, (asked: Json, recorded: Json) => number>> = {
    'stress hypothetical': (asked, recorded) => apart(asked.bucket_shocks, recorded.bucket_shocks),
    'stress historical_replay': (asked, recorded) => {
        const [a, b] = [asked, recorded].map(({replay_range}) => replay_range as Partial<PageDays> | null);
        if (a?.ofPage) return b?.ofPage ? 0 : Number.MAX_SAFE_INTEGER;
        return a?.start && b?.start ? Math.abs(daysBetween(a.start, b.start)) : 0;
    },
};

const riskCode = (analytic: Json | undefined): string => {
    const code = String(analytic?.analytic_code);
    const method = (analytic?.parameters as Json | undefined)?.method;
    return method === undefined ? code : `${code} ${String(method)}`;
};
const count = (value: unknown): number => (Array.isArray(value) ? value.length : 0);

/** The assets asked that a recorded set does not have. */
function missingAssets(asked: Json, recorded: Json): number {
    const has = new Set((recorded.asset_ids ?? []) as number[]);
    return ((asked.asset_ids ?? []) as number[]).filter((id) => !has.has(id)).length;
}

/** `CALENDAR_RETURN_SIGNAL_CODE`, written here: its module would bring the whole API client into the demo's first script. */
export const ROLLING_RETURN = 'ASSET_CALENDAR_ROLLING_RETURN';

/** The parameters of an indicator but the other asset it is measured against, a benchmark, and the window of the rolling return. */
const typedParams = (signal: Json | undefined): string[] => Object.keys(signal?.params ?? {}).filter((name) => !/asset_ids?$/.test(name) && !(name === 'window_days' && signal?.signal_code === ROLLING_RETURN));

/** Where a question for one indicator names it. */
const signalOf = (route: string, body: unknown): Json | undefined => (route === post(PRICES) || route === post(RATES) ? at(body, 0, 'signals', 0) : undefined);

/** The windows of the rolling return that one press shows: the ready ones, and the one «Custom» opens on. */
export const ROLLING_WINDOWS: readonly number[] = [...CALENDAR_RETURN_PRESETS.map(({windowDays}) => windowDays), calendarReturnWindowDays({...DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'custom'})!];

/**
 * Whether a question asks the rolling return of an asset or a pair over a window that no single press shows: nobody
 * recorded it, by choice.
 */
export function isCustomWindow(key: string): boolean {
    const {route, body} = readKey(key);
    const signal = signalOf(route, body);
    return signal?.signal_code === ROLLING_RETURN && !ROLLING_WINDOWS.includes(at(signal, 'params')?.window_days as number);
}

/**
 * The windows of the risk's curves that one press shows, beside the period's own, which names none: the ready ones, and the two
 * years «Custom» opens on (`L3WindowControls`). Written here, as `ROLLING_RETURN` is: a test compares them with `L3_WINDOW_PRESETS`.
 */
export const RISK_WINDOWS: readonly number[] = [91, 182, 365, 730];

/** The curves of a risk question. */
const curvesOf = (body: unknown): Json[] => ((body as {analytics?: Json[]} | null)?.analytics ?? []).filter(({analytic_code}) => CURVE.test(String(analytic_code)));

/** Whether a question asks the risk's curves over a window written by hand: nobody recorded it, by choice. */
export function isCustomRiskWindow(key: string): boolean {
    const {route, body} = readKey(key);
    if (route !== post(RISK)) return false;
    const windows = curvesOf(body).map((curve) => at(curve, 'parameters')?.window_days);
    return windows.some((days) => days !== undefined && !RISK_WINDOWS.includes(days as number));
}

/** What a visitor leaves out of the allocation. */
const ALLOCATION_FILTERS = ['classes', 'types', 'exclude_asset_ids', 'exclude_buckets'];
/** Only what counts everything stands for a filter nobody recorded. No class at all is a filter too: it is an empty list, where every class is none. */
const isFiltered = ({classes, ...lists}: Json): boolean => Array.isArray(classes) || Object.values(lists).some((list) => count(list) > 0);

/** What of this question may differ. */
function looseParts(route: string, body: unknown): Loose[] {
    const days = DAYS[route];
    const parts: Loose[] = days ? [{kind: 'period', within: days.within, fields: days.fields}] : [];
    switch (route) {
        case post(ALLOCATION):
            parts.push({kind: 'filter', within: (one) => at(one), fields: ALLOCATION_FILTERS, distance: (_asked, recorded) => (isFiltered(recorded) ? null : 0)});
            break;
        case post(ELIGIBILITY):
            parts.push({kind: 'rows', within: (one) => at(one), fields: ['asset_ids'], distance: (asked, recorded) => (missingAssets(asked, recorded) > 0 ? null : 0)});
            break;
        case post(RISK): {
            // Another set answers for this one only where every analysis has a row for each asset (`demoParts.cutSet`).
            if (at(body, 'scope')?.kind === 'asset_set' && isSetCut((body as Json).analytics)) parts.push({kind: 'example', within: (one) => at(one, 'scope'), fields: ['asset_ids'], lacks: missingAssets});
            const analytics = (body as {analytics?: Json[]} | null)?.analytics ?? [];
            analytics.forEach((analytic, index) => {
                const code = riskCode(analytic);
                parts.push({kind: 'example', within: (one) => at(one, 'analytics', index, 'parameters'), fields: [...RISK_RATES, ...(RISK_TYPED[code] ?? [])], distance: RISK_DISTANCE[code], family: `${RISK} ${code}`});
            });
            break;
        }
        case post(PRICES):
        case post(RATES):
            parts.push({kind: 'example', within: (one) => at(signalOf(route, one), 'params'), fields: typedParams(signalOf(route, body)), distance: apart});
            break;
        case post(COMPUTE):
            for (let index = 0; index < count((body as Json | null)?.items); index++) {
                const names = Object.keys(at(body, 'items', index, 'parameters') ?? {}).filter((name) => name !== 'operation');
                parts.push({kind: 'example', within: (one) => at(one, 'items', index, 'parameters'), fields: names, family: COMPUTE});
            }
            break;
    }
    return parts;
}

/** The days a replay opens on are the page's own (`L4Replay`): they follow its period, and nobody typed them. */
type PageDays = Days & {ofPage: true};

/** The fields of a part, as they are in a body. */
const pick = ({within, fields}: Loose, body: unknown): Json => {
    const holder = within(body) ?? {};
    const page = at(body, 'date_range');
    const read = (name: string) => (name === 'replay_range' && page && JSON.stringify(holder[name]) === JSON.stringify(page) ? {...page, ofPage: true} : holder[name]);
    return Object.fromEntries(fields.filter((name) => holder[name] !== undefined).map((name) => [name, read(name)]));
};
/** Two parts with the same text say the same: the page's days are one thing, whichever they are. */
const textOf = (fields: Json): string => JSON.stringify(fields, (_name, value) => ((value as Partial<PageDays> | null)?.ofPage ? 'of the page' : value));

/** The question without its loose fields, as text: two with the same one differ only there. */
function strict(parts: readonly Loose[], question: [query: string[], body: unknown]): string {
    const [query, body] = structuredClone(question);
    for (const {within, fields} of parts) {
        const holder = within(body);
        if (holder) for (const name of fields) delete holder[name];
    }
    return JSON.stringify([query, body]);
}

/** The assets whose weights of today a planner asks, in the order of the name; null for any other question. */
export function weightedAssets(key: string): number[] | null {
    const {route, body} = readKey(key);
    const {requested_sections, asset_ids} = (route === post(PLANNER_SOURCE) ? at(body) : undefined) ?? {};
    return Array.isArray(requested_sections) && requested_sections.includes('current_distribution') ? ((asset_ids ?? []) as number[]) : null;
}

/** The family of those weights. A calculation speaks for it too: the visitor has gone on with the plan, and the notice about them goes. */
const WEIGHTS = `${PLANNER_SOURCE} weights`;

/** The families a question speaks for: its address, and for the risk each analysis, for an indicator the indicators apart. */
export function familiesOf(key: string): string[] {
    const {route, path, body} = readKey(key);
    if (route === post(RISK)) {
        const codes = ((body as {analytics?: Json[]} | null)?.analytics ?? []).map((analytic) => `${RISK} ${riskCode(analytic)}`);
        return [...new Set(codes)];
    }
    if ((route === post(PRICES) || route === post(RATES)) && count(at(body, 0)?.signals) > 0) return [`${path} signals`];
    if (weightedAssets(key) !== null) return [WEIGHTS];
    return route === post(COMPUTE) ? [COMPUTE, WEIGHTS] : [path];
}

/** The family an indicator tried in the chart settings speaks for: the indicators of the page behind, which take the notice away once they are the ones shown. */
export const previewFamily = (body: unknown): string => `${(body as Json | null)?.domain === 'fx' ? RATES : PRICES} signals`;

/** The asset a curve is compared with, where only the marked indexes were recorded: a portfolio's curve, and the laboratory's over a window that is not the period. */
export function curveIndex(key: string): number | null {
    const {route, body} = readKey(key);
    if (route !== post(RISK)) return null;
    const curves = curvesOf(body);
    if (at(body, 'scope')?.kind !== 'portfolio' && curves.every((curve) => at(curve, 'parameters')?.window_days === undefined)) return null;
    const index = curves.map((curve) => at(curve, 'parameters')?.comparison_asset_id).find((id) => typeof id === 'number');
    return (index as number | undefined) ?? null;
}

/** How a recorded period stands to the days asked: null when it is no answer to them. */
function periodDistance(asked: Days, recorded: Days, frame: DemoFrame): {days: number; length: number; notice: DemoNotice} | null {
    const {recordedOn, periods} = frame;
    if (recorded.end !== recordedOn) return null;
    // «From the first day» is a word, not a day: the period says which day its answer starts on.
    const everything = periods.find(({start}) => start === 'min')?.firstDay ?? null;
    const dayOf = (start: string | null) => (start === 'min' ? everything : start);
    const start = dayOf(recorded.start);
    const from = dayOf(asked.start);
    // An answer without a first day (the changes up to a day) is for a question without one.
    if ((recorded.start === null) !== (asked.start === null)) return null;
    if (recorded.start === null) return {days: 0, length: 0, notice: {kind: 'period', start: recordedOn, end: recordedOn}};
    if (start === null || from === null) return null;
    return {days: Math.abs(daysBetween(start, from)), length: daysBetween(start, recordedOn), notice: {kind: 'period', start, end: recordedOn}};
}

/** The routes of a portfolio that answer over a period, and where each names its brokers. */
const BROKERS_OF: Readonly<Record<string, (body: unknown) => unknown>> = {
    ...Object.fromEntries(['/api/v1/portfolio/report', '/api/v1/portfolio/positions-series', ALLOCATION].map((path) => [post(path), (body: unknown) => at(body)?.broker_ids])),
    [post(RISK)]: (body) => at(body, 'scope')?.broker_ids,
};

/** The ready periods recorded for as many brokers as the question names, when some were left out; null when none was. */
function keptPeriods(route: string, body: unknown, {periods, portfolioPeriods}: DemoFrame): DemoPeriod[] | null {
    const brokers = BROKERS_OF[route]?.(body);
    const kept = Array.isArray(brokers) ? portfolioPeriods?.[brokers.length] : undefined;
    return kept ? periods.filter(({name}) => kept.includes(name)) : null;
}

const isReady = ({start, end}: Days, recordedOn: string, periods: readonly DemoPeriod[]) => end === recordedOn && periods.some((period) => start === period.start || start === period.firstDay);

interface Reach {
    days: number;
    length: number;
}
const THE_DAYS_ASKED: Reach = {days: 0, length: 0};
/** The closest start first, then the longest period. */
const byReach = (a: Reach, b: Reach) => a.days - b.days || b.length - a.length;

/** How far the closest of the kept periods is: null when there is none. */
function closestKept(asked: Days, kept: DemoPeriod[], frame: DemoFrame): Reach | null {
    const all = kept.flatMap(({start}) => periodDistance(asked, {start, end: frame.recordedOn}, frame) ?? []);
    return all.sort(byReach)[0] ?? null;
}

interface RecordedQuestion {
    key: string;
    /** Its loose fields, part by part. */
    loose: Json[];
}

/** The layers of a curve, when nothing else is asked: a new rate asks again only those charged one (`trajectoryLayers.ts`). */
function layersOf(route: string, body: unknown): Json[] | null {
    const analytics = route === post(RISK) ? ((body as {analytics?: Json[]} | null)?.analytics ?? []) : [];
    return analytics.length > 0 && analytics.every(({analytic_code}) => CURVE.test(String(analytic_code))) ? analytics : null;
}

/** A recorded curve as if only `layers` had been asked of it; null when it lacks one. The backend answers each on its own. */
function onlyLayers(body: unknown, recorded: readonly Json[], layers: readonly Json[]): Json | null {
    const analytics = layers.map(({analytic_code}) => recorded.find((one) => one.analytic_code === analytic_code));
    return analytics.includes(undefined) ? null : {...(body as Json), analytics};
}

/** The rows of the layers asked, in their order. */
const cutLayers = (recorded: unknown, layers: readonly Json[]): unknown => {
    const answer = recorded as Json & {items: Json[]};
    return {...answer, items: layers.map(({analytic_code}) => answer.items.find((item) => item.analytic_code === analytic_code))};
};

/** The recorded questions, found by what may not differ. Each route is read once, when it is first needed. */
export function createNearest(recorded: Iterable<string>, frame: DemoFrame): (ask: DemoRequest) => Near | null {
    const byRoute = new Map<string, string[]>();
    for (const key of recorded) {
        const route = key.split(' ', 2).join(' ');
        const keys = byRoute.get(route);
        if (keys) keys.push(key);
        else byRoute.set(route, [key]);
    }
    /** The questions of a route by what may not differ, in the order they were recorded. */
    const read = new Map<string, Map<string, RecordedQuestion[]>>();
    const questionsOf = (route: string) => {
        let questions = read.get(route);
        if (!questions) {
            questions = new Map();
            for (const key of byRoute.get(route) ?? []) {
                const {query, body} = readKey(key);
                const parts = looseParts(route, body);
                const fixed = strict(parts, [query, body]);
                questions.set(fixed, [...(questions.get(fixed) ?? []), {key, loose: parts.map((part) => pick(part, body))}]);
            }
            read.set(route, questions);
        }
        return questions;
    };
    let curves: Array<{key: string; query: string[]; body: unknown; layers: Json[]}> | undefined;
    /** The recorded curves with more layers than those asked, and equal in the rest. */
    const curvesWith = (route: string, layers: Json[], fixed: string): RecordedQuestion[] => {
        curves ??= (byRoute.get(route) ?? []).flatMap((key) => {
            const {query, body} = readKey(key);
            const recorded = layersOf(route, body);
            return recorded ? [{key, query, body, layers: recorded}] : [];
        });
        return curves.flatMap(({key, query, body, layers: recorded}) => {
            const cut = onlyLayers(body, recorded, layers);
            const parts = cut ? looseParts(route, cut) : [];
            return cut && strict(parts, [query, cut]) === fixed ? [{key, loose: parts.map((part) => pick(part, cut))}] : [];
        });
    };

    return (ask) => {
        const key = questionKey(ask);
        const {route, query, body} = readKey(key);
        const parts = looseParts(route, body);
        if (parts.length === 0) return null;
        const asked = parts.map((part) => pick(part, body));
        const days = DAYS[route];
        const askedDays = days?.read(asked[0]);
        // The bars by year are the whole life of the portfolio: recorded on any period, they are the ones asked. The page keeps
        // them when the period changes, so a notice about them would stay for good.
        const onAnyPeriod = route === post(RISK) && isYearlyCut(body as Json) && askedDays?.end === frame.recordedOn;
        // A ready period that was not recorded is a hole in the recording: another one must not hide it.
        const kept = onAnyPeriod ? null : keptPeriods(route, body, frame);
        const ready = !onAnyPeriod && askedDays !== undefined && isReady(askedDays, frame.recordedOn, kept ?? frame.periods);

        const fixed = strict(parts, [query, body]);
        const same = questionsOf(route).get(fixed);
        const layers = same ? null : layersOf(route, body);
        const near = (same ?? (layers ? curvesWith(route, layers, fixed) : [])).flatMap(({key, loose}) => {
            const differs = loose.map((fields, index) => textOf(fields) !== textOf(asked[index]));
            const period = askedDays && differs[0] ? (ready ? null : periodDistance(askedDays, days.read(loose[0]), frame)) : undefined;
            const distances = parts.map(({distance}, index) => (distance ? distance(asked[index], loose[index]) : 0));
            if (period === null || distances.includes(null)) return [];
            const lacking = parts.reduce((sum, {lacks}, index) => sum + (lacks ? lacks(asked[index], loose[index]) : 0), 0);
            return [{key, differs, period, lacking, values: (distances as number[]).reduce((sum, one) => sum + one, 0)}];
        });
        // The sort is stable: what is equal in everything stays in the order of the recording.
        const [best] = near.sort((a, b) => byReach(a.period ?? THE_DAYS_ASKED, b.period ?? THE_DAYS_ASKED) || a.lacking - b.lacking || a.values - b.values);
        if (!best) return null;
        // The kept period that is closer was not recorded for this question: it is a hole too.
        const expected = kept && askedDays && best.period ? closestKept(askedDays, kept, frame) : null;
        if (expected && best.period && byReach(best.period, expected) > 0) return null;

        const notices = familiesOf(key).map((family) => {
            const told = parts.filter((part, index) => best.differs[index] && (part.family ?? family) === family).map(({kind}) => kind);
            // One notice a family: the numbers that are not followed first, then the filter, then the days.
            const kind = (['example', 'filter'] as const).find((one) => told.includes(one));
            const days = best.period && BESIDE_A_LINE.has(route) ? ({kind: 'series'} as const) : onAnyPeriod ? null : best.period?.notice;
            return [family, kind ? {kind} : (days ?? null)] as const;
        });
        if (layers) return {key: best.key, notices, trim: (recorded) => cutLayers(recorded, layers)};
        const trimmed = best.period && askedDays?.end && CHANGES.map(post).includes(route) ? {trim: (recorded: unknown) => emptyChanges(recorded, askedDays.end!, frame.recordedOn)} : {};
        return {key: best.key, notices, ...trimmed};
    };
}
