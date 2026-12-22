/**
 * Which recorded answers a request asks for, and what of them the page asked.
 *
 * The same question never arrives twice in the same words: «today» moves, a card asks as many points as it has pixels,
 * the report is asked in pieces. So a request is read by meaning (`demoKey.ts`). Three routes are recorded whole and
 * answered in part: the report's sections, the positions, the transactions. The ones that take a list are read entry by
 * entry (`demoBatch.ts`). Nothing is computed: an answer is chosen, cut and moved.
 *
 * What may differ is a written list: `DRAWING_ONLY`, `REPORT_SECTIONS`, `positions`, `TRANSACTION_FILTERS`, and the names
 * `demoBatch.ts` leaves out. Every other field, one written tomorrow too, is part of the question: a request that differs
 * there is another question, and the demo answers «not available» rather than another one's figures.
 *
 * The recorder and the demo use this same module, so a question has one name on both sides.
 *
 * @module features/demo/demoQuestion
 */

import {readBatch, type DemoAnswer} from './demoBatch';
import {HISTORIC_FIELDS, type HistoricWindow} from './demoCalendar';
import {questionKey, recordedText, requestDrifts, type DemoFrame, type DemoRequest, type Json} from './demoKey';

export type {DemoFrame, DemoRequest} from './demoKey';

export interface DemoPiece {
    /** The name of the recorded answer. */
    key: string;
    /** What the recorder asks the live app for it. The request itself, when it is recorded as it came. */
    ask: DemoRequest;
    /** What of the live answer is recorded. */
    keep(answer: unknown): unknown;
    /** From the recorded answer to the part the page asked; null when the recording does not hold it. */
    cut(recorded: unknown): unknown;
}

export interface DemoQuestion {
    pieces: DemoPiece[];
    /** The days taken for a period's start without being the recorded one (`demoKey.requestDrifts`). */
    drifts: string[];
    /** The past crises the question names: their days do not move in the answer. */
    historic: HistoricWindow[];
    /** From the pieces' cuts, in their order, to the answer. */
    join(cuts: unknown[]): DemoAnswer;
}

export const REPORT = '/api/v1/portfolio/report';
export const POSITIONS = '/api/v1/portfolio/positions-series';
export const TRANSACTIONS = '/api/v1/transactions';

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

function cutTransactions(recorded: unknown, query: URLSearchParams, frame: DemoFrame): unknown {
    const rows = recorded as RecordedTransaction[];
    const numbers = (name: string) => query.getAll(name).map(Number);
    const ids = numbers('ids');
    // As the route does: `ids` answers in the order asked and ignores the other filters.
    if (ids.length > 0) return ids.flatMap((id) => rows.filter((row) => row.id === id));
    const day = (name: string) => {
        const text = query.get(name);
        return text === null ? null : recordedText(text, frame);
    };
    const [broker] = numbers('broker_id');
    const [asset] = numbers('asset_id');
    const parents = numbers('parent_ids');
    const start = day('date_start');
    // The route reads the end only beside a start.
    const end = start === null ? null : day('date_end');
    return rows.filter(
        (row) =>
            (broker === undefined || row.broker_id === broker) &&
            (asset === undefined || row.asset_id === asset) &&
            (start === null || row.date >= start) &&
            (end === null || row.date <= end) &&
            (parents.length === 0 || (row.parent_transaction_id !== null && parents.includes(row.parent_transaction_id))),
    );
}

/** The past crises a request names, wherever it writes them. */
function historicWindows(value: unknown): HistoricWindow[] {
    if (Array.isArray(value)) return value.flatMap(historicWindows);
    if (value === null || typeof value !== 'object') return [];
    return Object.entries(value).flatMap(([name, entry]) => {
        if (!HISTORIC_FIELDS.has(name)) return historicWindows(entry);
        const {start, end} = (entry ?? {}) as Partial<HistoricWindow>;
        return start ? [{start, end: end ?? start}] : [];
    });
}

const without = (body: Json, names: Iterable<string>): Json => {
    const left = new Set(names);
    return Object.fromEntries(Object.entries(body).filter(([name]) => !left.has(name)));
};

const same = (answer: unknown) => answer;

/** The one answer a request that is not a list asks for. */
function readWhole(request: DemoRequest, frame: DemoFrame): DemoPiece {
    const {pathname, searchParams} = new URL(request.url, 'http://demo.invalid');
    const method = request.method.toUpperCase();
    const body = (request.body ?? {}) as Json;
    const named = (left: Json) => questionKey({...request, body: left}, frame);

    if (method === 'POST' && pathname === REPORT) {
        // «Globale» (`group_by: asset`) is another question, not a section: it stays in the key, as the share and the currency do.
        return {key: named(without(body, Object.keys(REPORT_SECTIONS))), ask: {...request, body: wholeReportBody(body)}, keep: same, cut: (recorded) => cutReport(recorded, body)};
    }
    if (method === 'POST' && pathname === POSITIONS) {
        // The recorder puts together the positions of every request with this name.
        return {key: named(without(body, ['positions'])), ask: request, keep: same, cut: (recorded) => cutPositions(recorded, body)};
    }
    if (method === 'GET' && pathname === TRANSACTIONS && [...searchParams.keys()].every((filter) => TRANSACTION_FILTERS.has(filter))) {
        const all = {method: 'GET', url: TRANSACTIONS, body: null};
        return {key: questionKey(all, frame), ask: all, keep: same, cut: (recorded) => cutTransactions(recorded, searchParams, frame)};
    }
    return {key: questionKey(request, frame), ask: request, keep: same, cut: same};
}

export function readQuestion(request: DemoRequest, frame: DemoFrame): DemoQuestion {
    const drifts = requestDrifts(request, frame);
    const historic = historicWindows(request.body);
    const batch = readBatch(request, frame);
    if (batch === null) return {pieces: [readWhole(request, frame)], drifts, historic, join: ([body]) => ({status: 200, body})};
    // A piece speaks the recording's days.
    const recording = {...frame, shiftDays: 0};
    return {pieces: batch.pieces.map((piece) => ({...piece, key: questionKey(piece.ask, recording)})), drifts, historic, join: batch.join};
}

/**
 * The answer to a question, from the recorded ones: `read` gives the one with that name, undefined when nobody recorded
 * it. `missing` names the first piece that has none, or whose answer does not hold what was asked.
 */
export async function answerQuestion(question: DemoQuestion, read: (key: string) => Promise<unknown>): Promise<DemoAnswer | {missing: string}> {
    const cuts = await Promise.all(
        question.pieces.map(async ({key, cut}) => {
            const recorded = await read(key);
            return recorded === undefined || recorded === null ? null : (cut(recorded) ?? null);
        }),
    );
    const gap = cuts.indexOf(null);
    return gap === -1 ? question.join(cuts) : {missing: question.pieces[gap].key};
}
