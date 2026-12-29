/**
 * Which recorded answers a request asks for, and what of them the page asked.
 *
 * The same question never arrives twice in the same words: a card asks as many points as it has pixels, the report is
 * asked in pieces. So a request is read by meaning (`demoKey.ts`). Some routes are recorded once and answered in part: the
 * report's sections, the positions, the transactions, a search of people, and those of `demoParts.ts`. The ones that take a list are read entry
 * by entry (`demoBatch.ts`). Nothing is computed: an answer is chosen and cut.
 *
 * What may differ is a written list: `DRAWING_ONLY`, `asDashboard`, `REPORT_SECTIONS`, `positions`, `TRANSACTION_FILTERS`, the names
 * `demoBatch.ts`, `demoParts.ts` and `demoAdmin.ts` leave out, and what the visitor writes freely (`demoNearest.ts`), which the bar tells.
 * Every other field, one written tomorrow too, is part of the question: a request that differs there is another question,
 * and the demo answers «not available» rather than another one's figures.
 *
 * The recorder and the demo use this same module, so a question has one name on both sides.
 *
 * @module features/demo/demoQuestion
 */

import {cutPeople, PEOPLE, RUNS} from './demoAdmin';
import {readBatch, type DemoAnswer} from './demoBatch';
import {ALLOCATION, questionKey, type DemoFrame, type DemoRequest, type Json} from './demoKey';
import {COMPUTE, ELIGIBILITY, familiesOf, RISK, type Near} from './demoNearest';
import type {DemoNotice} from './demoNotice';
import {comparisonName, cutComparison, cutEligibility, cutLots, cutSet, cutSource, cutYearly, isComparisonCut, isSetCut, isSourceCut, isYearlyCut, LOT_CHOICES, LOTS, PLANNER_SOURCE, SOURCE_CHOICES, wholeComparisonBody, wholeLotsBody, wholeSourceBody, wholeYearlyBody, yearlyName} from './demoParts';

export type {DemoFrame, DemoRequest} from './demoKey';

export interface DemoPiece {
    /** The name of the recorded answer. */
    key: string;
    /** What the recorder asks the live app for it. The request itself, when it is recorded as it came. */
    ask: DemoRequest;
    /** The question the name stands for: what `demoNearest.ts` reads. */
    named: DemoRequest;
    /** What of the live answer is recorded. */
    keep(answer: unknown): unknown;
    /** Another recorded answer the cut reads, when the closest one answers for this question. */
    beside?: string;
    /** From the recorded answer to the part the page asked; null when the recording does not hold it. */
    cut(recorded: unknown, beside?: unknown): unknown;
    /** What stands in its place when the demo has none by choice (`demoBatch.ts`); without it the whole question is refused. */
    declined?(message: string): unknown;
}

export interface DemoQuestion {
    pieces: DemoPiece[];
    /** From the pieces' cuts, in their order, to the answer. */
    join(cuts: unknown[]): DemoAnswer;
}

/** The answer, and for each family of questions what the bar must tell; or the first piece that has none. */
export type DemoFound = (DemoAnswer & {notices: Map<string, DemoNotice | null>}) | {missing: string};

export const REPORT = '/api/v1/portfolio/report';
export const POSITIONS = '/api/v1/portfolio/positions-series';
export const TRANSACTIONS = '/api/v1/transactions';
/** The assets and their names, as every page reads them. */
const ASSET_LIST: DemoRequest = {method: 'GET', url: '/api/v1/assets/query', body: null};

/** The report's switches, with what each one brings. `include_breakdown` changes the summary itself: it stays in the key. */
const REPORT_SECTIONS: Readonly<Record<string, readonly string[]>> = {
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
/** The switches on when a request does not name them (`PortfolioReportQuery`). */
const REPORT_DEFAULT_ON = new Set(['include_summary', 'include_history', 'include_allocation_history']);
/** The report says its days when it carries one of these. */
const REPORT_STEP_SECTIONS = ['include_history', 'include_allocation_history', 'include_broker_pnl_history', 'include_pnl_candles'];

/** The report question with every section on: what the recorder asks, once per period and scope. */
export function wholeReportBody(body: Json): Json {
    return {...body, ...Object.fromEntries(Object.keys(REPORT_SECTIONS).map((name) => [name, true]))};
}

const asked = (body: Json, section: string): boolean => (typeof body[section] === 'boolean' ? (body[section] as boolean) : REPORT_DEFAULT_ON.has(section));

function cutReport(recorded: unknown, body: Json): unknown {
    const answer = {...(recorded as Json)};
    for (const [section, fields] of Object.entries(REPORT_SECTIONS)) {
        if (!asked(body, section)) for (const field of fields) answer[field] = null;
    }
    if (!REPORT_STEP_SECTIONS.some((section) => asked(body, section))) answer.range = null;
    return answer;
}

/** The switch of the allocation's history: a wide page asks with it, a narrow one without until its chart is opened. */
const HISTORY = 'include_history';
const wholeAllocationBody = (body: Json): Json => ({...body, [HISTORY]: true});
const cutAllocation = (recorded: unknown, body: Json): unknown => (body[HISTORY] === true ? recorded : {...(recorded as Json), history: null});

/** Every row the positions' tables may tick: each asset in each of the brokers asked, and summed over them. */
function wholePositionsBody(body: Json, everything: DemoEverything['positions']): Json {
    const brokers = body.broker_ids as number[] | null | undefined;
    const held = everything.filter(({broker_id}) => !brokers || brokers.includes(broker_id));
    const summed = [...new Set(held.map(({asset_id}) => asset_id))].map((asset_id) => ({asset_id, broker_id: null}));
    return {...body, positions: [...held, ...summed]};
}

const positionId = (key: unknown): string => {
    const {asset_id, broker_id} = (key ?? {}) as Json;
    return `${String(asset_id)}@${String(broker_id ?? null)}`;
};

function cutPositions(recorded: unknown, body: Json): unknown {
    const answer = recorded as Json;
    const byId = new Map((answer.series as Array<{key: unknown}>).map((series) => [positionId(series.key), series]));
    const series = (body.positions as unknown[]).map((key) => byId.get(positionId(key)));
    return series.includes(undefined) ? null : {...answer, series};
}

interface RecordedTransaction {
    id: number;
    broker_id: number;
    asset_id: number | null;
    date: string;
    parent_transaction_id: number | null;
}

/** The filters of the transactions list the demo knows. A request with another one is a question of its own. */
const TRANSACTION_FILTERS = new Set(['broker_id', 'asset_id', 'date_start', 'date_end', 'ids', 'parent_ids']);

function cutTransactions(recorded: unknown, query: URLSearchParams): unknown {
    const rows = recorded as RecordedTransaction[];
    const numbers = (name: string) => query.getAll(name).map(Number);
    const ids = numbers('ids');
    // As the route does: `ids` answers in the order asked and ignores the other filters.
    if (ids.length > 0) return ids.flatMap((id) => rows.filter((row) => row.id === id));
    const [broker] = numbers('broker_id');
    const [asset] = numbers('asset_id');
    const parents = numbers('parent_ids');
    const start = query.get('date_start');
    // The route reads the end only beside a start.
    const end = start === null ? null : query.get('date_end');
    return rows.filter(
        (row) =>
            (broker === undefined || row.broker_id === broker) &&
            (asset === undefined || row.asset_id === asset) &&
            (start === null || row.date >= start) &&
            (end === null || row.date <= end) &&
            (parents.length === 0 || (row.parent_transaction_id !== null && parents.includes(row.parent_transaction_id))),
    );
}

const without = (body: Json, names: Iterable<string>): Json => {
    const left = new Set(names);
    return Object.fromEntries(Object.entries(body).filter(([name]) => !left.has(name)));
};

const same = (answer: unknown) => answer;

/** The calculation a tool is asked for, without the numbers the page gives to each request. */
const computeBody = (body: Json): Json => ({items: ((body.items ?? []) as Json[]).map((item) => without(item, ['correlation_id']))});

/** The answer with the numbers of the page's own request: it refuses one that has others. */
function answerCompute(recorded: unknown, body: Json): unknown {
    const answer = recorded as Json & {results: Json[]};
    return {...answer, request_id: body.request_id, results: answer.results.map((result, index) => ({...result, correlation_id: (body.items as Json[])[index].correlation_id}))};
}

/** The field that counts a broker whole, not for the share the user owns: a broker's page asks so. */
const SHARE = 'apply_ownership_share';

/**
 * The question of the Dashboard a broker's page stands for. «Demo» owns its brokers whole, so the two show the same numbers,
 * and only the Dashboard's are recorded for every period. The page's own are compared with them, number by number, when the
 * site is made (`readRecording`): the day «Demo» owns a part of a broker, there is no site.
 */
function asDashboard(request: DemoRequest): DemoRequest {
    const {pathname} = new URL(request.url, 'http://demo.invalid');
    const body = (request.body ?? {}) as Json;
    if (pathname.startsWith('/api/v1/portfolio/') && body[SHARE] === false) return {...request, body: without(body, [SHARE])};
    const scope = (body.scope ?? {}) as Json;
    // Here the Dashboard spells the share out.
    if (pathname === RISK && scope[SHARE] === false) return {...request, body: {...body, scope: {...scope, [SHARE]: true}}};
    return request;
}

/** The one answer a request that is not a list asks for. */
function readWhole(request: DemoRequest): DemoPiece {
    const {pathname, searchParams} = new URL(request.url, 'http://demo.invalid');
    const isPost = request.method.toUpperCase() === 'POST';
    const body = (request.body ?? {}) as Json;
    const piece = (question: DemoRequest, ask: DemoRequest = request, cut: DemoPiece['cut'] = same): DemoPiece => {
        const named = asDashboard(question);
        return {key: questionKey(named), ask, named, keep: same, cut};
    };
    const but = (names: Iterable<string>): DemoRequest => ({...request, body: without(body, names)});

    if (isPost && pathname === REPORT) {
        // «Globale» (`group_by: asset`) is another question, not a section: it stays in the key, as the share and the currency do.
        return piece(but(Object.keys(REPORT_SECTIONS)), {...request, body: wholeReportBody(body)}, (recorded) => cutReport(recorded, body));
    }
    if (isPost && pathname === ALLOCATION) return piece(but([HISTORY]), {...request, body: wholeAllocationBody(body)}, (recorded) => cutAllocation(recorded, body));
    // The recorder asks it with every position (`wholePositionsBody`): it knows them, a request does not.
    if (isPost && pathname === POSITIONS) return piece(but(['positions']), request, (recorded) => cutPositions(recorded, body));
    if (isPost && pathname === LOTS) return piece(but(LOT_CHOICES), {...request, body: wholeLotsBody(body)}, (recorded) => cutLots(recorded, body));
    // The recorder asks it with every broker and pair (`demoParts.wholeSourceBody`): it knows them, a request does not.
    if (isPost && pathname === PLANNER_SOURCE && isSourceCut(body)) return piece(but(SOURCE_CHOICES), request, (recorded) => cutSource(recorded, body));
    // The recorder asks them with every index (`demoParts.wholeYearlyBody`).
    if (isPost && pathname === RISK && isYearlyCut(body)) return piece({...request, body: yearlyName(body)}, request, (recorded) => cutYearly(recorded, body));
    // So is the comparison with an index (`demoParts.wholeComparisonBody`).
    if (isPost && pathname === RISK && isComparisonCut(body)) return piece({...request, body: comparisonName(body)}, request, (recorded) => cutComparison(recorded, body));
    if (isPost && pathname === COMPUTE) return piece({...request, body: computeBody(body)}, request, (recorded) => answerCompute(recorded, body));
    if (isPost && pathname === ELIGIBILITY) return piece(request, request, (recorded) => cutEligibility(recorded, body));
    // The laboratory: the recorder asks the sets as they are, and another selection is cut from the closest of them.
    const scope = (body.scope ?? {}) as Json;
    if (isPost && pathname === RISK && scope.kind === 'asset_set' && isSetCut(body.analytics)) return {...piece(request, request, (recorded, assets) => cutSet(recorded, body, assets)), beside: questionKey(ASSET_LIST)};
    if (request.method.toUpperCase() === 'GET' && pathname === TRANSACTIONS && [...searchParams.keys()].every((filter) => TRANSACTION_FILTERS.has(filter))) {
        const all = {method: 'GET', url: TRANSACTIONS, body: null};
        return piece(all, all, (recorded) => cutTransactions(recorded, searchParams));
    }
    // What is searched for, and the moment the runs are asked from, are never the ones recorded.
    if (request.method.toUpperCase() === 'GET' && (pathname === PEOPLE || pathname === RUNS)) {
        const all = {method: 'GET', url: pathname, body: null};
        return piece(all, all, pathname === PEOPLE ? (recorded) => cutPeople(recorded, searchParams) : same);
    }
    return piece(request);
}

/** What only the recorder knows: everything a page could name in a question that is answered in part. */
export interface DemoEverything {
    brokers: number[];
    pairs: string[];
    /** The assets the choice of an index offers. */
    benchmarks: number[];
    /** What «Demo» holds or held, one for each broker. */
    positions: Array<{asset_id: number; broker_id: number}>;
}

/**
 * The body the recorder asks for a request: whole, where the demo answers it in part. A part, recorded under the name of
 * the whole, would leave rows out without an error.
 */
export function wholeBody({method, url, body}: DemoRequest, {brokers, pairs, benchmarks, positions}: DemoEverything): unknown {
    const {pathname} = new URL(url, 'http://demo.invalid');
    if (method.toUpperCase() !== 'POST') return body;
    if (pathname === REPORT) return wholeReportBody(body as Json);
    if (pathname === ALLOCATION) return wholeAllocationBody(body as Json);
    if (pathname === LOTS) return wholeLotsBody(body as Json);
    if (pathname === POSITIONS) return wholePositionsBody(body as Json, positions);
    if (pathname === PLANNER_SOURCE && isSourceCut(body as Json)) return wholeSourceBody(body as Json, brokers, pairs);
    if (pathname === RISK && isYearlyCut(body as Json)) return wholeYearlyBody(body as Json, benchmarks);
    if (pathname === RISK && isComparisonCut(body as Json)) return wholeComparisonBody(body as Json, benchmarks);
    return body;
}

export function readQuestion(request: DemoRequest, frame: DemoFrame): DemoQuestion {
    const batch = readBatch(request, frame);
    if (batch === null) return {pieces: [readWhole(request)], join: ([body]) => ({status: 200, body})};
    return {pieces: batch.pieces.map((piece) => ({...piece, key: questionKey(piece.ask), named: piece.ask})), join: batch.join};
}

/** Which notice speaks for a family that has more than one. */
const WEIGHT = {series: 1, period: 2, filter: 3, example: 4, window: 5, currency: 0, curve: 0, missing: 0, download: 0, signed_in: 0, read_only: 0};

/**
 * The answer to a question, from the recorded ones: `read` gives the one with that name, undefined when nobody recorded
 * it, and `nearest` the closest for what the visitor writes freely. `missing` names the first piece that has none, or whose
 * answer does not hold what was asked. `decline` says of a question without an answer whether the demo has none by choice: then
 * its place holds the message, the bar is told the notice, and the rest is answered.
 */
export async function answerQuestion(question: DemoQuestion, read: (key: string) => Promise<unknown>, nearest: (ask: DemoRequest) => Near | null = () => null, decline: (key: string) => {message: string; notice: DemoNotice} | null = () => null): Promise<DemoFound> {
    const notices = new Map<string, DemoNotice | null>();
    const tell = (told: Near['notices']) => {
        for (const [family, notice] of told) {
            const before = notices.get(family) ?? null;
            notices.set(family, notice && (!before || WEIGHT[notice.kind] > WEIGHT[before.kind]) ? notice : before);
        }
    };
    const cuts = await Promise.all(
        question.pieces.map(async ({key, named, beside, cut, declined}) => {
            let recorded = await read(key);
            let told: Near['notices'] | undefined;
            let more: unknown;
            if (recorded === undefined) {
                const near = nearest(named);
                if (near) {
                    [recorded, told, more] = [await read(near.key), near.notices, beside === undefined ? undefined : await read(beside)];
                    if (near.trim && recorded) recorded = near.trim(recorded);
                }
            }
            const answer = recorded === undefined || recorded === null ? null : (cut(recorded, more) ?? null);
            const ofAll = (notice: DemoNotice | null) => familiesOf(key).map((family) => [family, notice] as const);
            if (answer !== null) return {answer, told: told ?? ofAll(null)};
            const refused = declined ? decline(key) : null;
            return refused && declined ? {answer: declined(refused.message), told: ofAll(refused.notice)} : null;
        }),
    );
    const gap = cuts.indexOf(null);
    if (gap !== -1) return {missing: question.pieces[gap].key};
    // In the order asked, whichever file came first: the same question tells the same thing.
    for (const cut of cuts) tell(cut!.told);
    return {...question.join(cuts.map((cut) => cut!.answer)), notices};
}
