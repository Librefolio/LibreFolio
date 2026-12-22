/**
 * Which recorded answer a request asks for, and what of it the page asked.
 *
 * The same question never arrives twice in the same words: «today» moves, a card asks as many points as it has pixels,
 * the report is asked in pieces. So a request is read by meaning: its days become labels (`demoCalendar.dayLabel`), the
 * points are ignored, and three routes are recorded whole and answered in part — the report's sections, the positions, the
 * transactions. Nothing is computed: an answer is chosen, cut and moved.
 *
 * What may differ is a written list: `DRAWING_ONLY`, `REPORT_SECTIONS`, `positions`, `TRANSACTION_FILTERS`. Every other
 * field, one written tomorrow too, is part of the question: a request that differs there is another question, and the demo
 * answers «not available» rather than another one's figures.
 *
 * The recorder and the demo use this same module, so a question has one name on both sides.
 *
 * @module features/demo/demoQuestion
 */

import {dayLabel, dayOf, labelDay, periodDrift, type DemoPeriod} from './demoCalendar';

export interface DemoRequest {
    method: string;
    /** Path and query, without the origin. */
    url: string;
    /** The JSON body, or null. */
    body: unknown;
}

/** What a question is read against: the recording's day and periods, and how far the demo has moved them. */
export interface DemoFrame {
    recordedOn: string;
    periods: readonly DemoPeriod[];
    shiftDays: number;
}

export interface DemoQuestion {
    /** The name of the recorded answer. */
    key: string;
    /** The days taken for a period's start without being the recorded one: `<field>: <period> <days>`. None on the recording's day. */
    drifts: string[];
    /** From the recorded answer to the one the page asked; null when the recording does not hold it. */
    cut(recorded: unknown): unknown;
}

type Json = Record<string, unknown>;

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
        return text === null ? null : labelDay(labelText(text, frame), frame.recordedOn, frame.periods);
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

function labelText(text: string, frame: DemoFrame): string {
    const day = dayOf(text);
    return day === null ? text : dayLabel(day, frame.shiftDays, frame.recordedOn, frame.periods) + text.slice(day.length);
}

/** Names that say how the page draws, not what it asks. */
const DRAWING_ONLY = new Set(['max_points']);

/** The body with its days as labels, its object keys sorted and its lists of ids (`…_ids`) sorted: in any other list the order counts. */
function meaning(value: unknown, frame: DemoFrame, field = ''): unknown {
    if (typeof value === 'string') return labelText(value, frame);
    if (Array.isArray(value)) return field.endsWith('_ids') && value.every((entry) => typeof entry === 'number') ? [...value].sort((a, b) => a - b) : value.map((entry) => meaning(entry, frame));
    if (value !== null && typeof value === 'object') {
        return Object.fromEntries(
            Object.entries(value)
                .filter(([name, entry]) => entry !== undefined && !DRAWING_ONLY.has(name))
                .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
                .map(([name, entry]) => [name, meaning(entry, frame, name)]),
        );
    }
    return value;
}

function driftsOf(value: unknown, frame: DemoFrame, field = ''): string[] {
    if (typeof value === 'string') {
        const day = dayOf(value);
        const drift = day === null ? null : periodDrift(day, frame.shiftDays, frame.recordedOn, frame.periods);
        return drift === null || drift.days === 0 ? [] : [`${field}: ${drift.period} ${drift.days > 0 ? '+' : ''}${drift.days}`];
    }
    if (Array.isArray(value)) return value.flatMap((entry) => driftsOf(entry, frame, field));
    if (value !== null && typeof value === 'object') return Object.entries(value).flatMap(([name, entry]) => driftsOf(entry, frame, name));
    return [];
}

const without = (body: Json, names: Iterable<string>): Json => {
    const left = new Set(names);
    return Object.fromEntries(Object.entries(body).filter(([name]) => !left.has(name)));
};

export function readQuestion(request: DemoRequest, frame: DemoFrame): DemoQuestion {
    const {pathname, searchParams} = new URL(request.url, 'http://demo.invalid');
    const method = request.method.toUpperCase();
    const body = (request.body ?? {}) as Json;
    const query = [...searchParams.entries()].filter(([filter]) => !DRAWING_ONLY.has(filter)).map(([filter, value]) => `${filter}=${labelText(value, frame)}`);
    const name = (content: unknown) => `${method} ${pathname} ${JSON.stringify(content)}`;
    // These two take no query: one that came would be a question nobody recorded.
    const asBody = (content: Json) => name(query.length === 0 ? meaning(content, frame) : [query.sort(), meaning(content, frame)]);
    const drifts = [...new Set([...[...searchParams.entries()].flatMap(([filter, value]) => driftsOf(value, frame, filter)), ...driftsOf(request.body, frame)])];

    if (method === 'POST' && pathname === REPORT) {
        // «Globale» (`group_by: asset`) is another question, not a section: it stays in the key, as the share and the currency do.
        return {key: asBody(without(body, Object.keys(REPORT_SECTIONS))), drifts, cut: (recorded) => cutReport(recorded, body)};
    }
    if (method === 'POST' && pathname === POSITIONS) {
        return {key: asBody(without(body, ['positions'])), drifts, cut: (recorded) => cutPositions(recorded, body)};
    }
    if (method === 'GET' && pathname === TRANSACTIONS && [...searchParams.keys()].every((filter) => TRANSACTION_FILTERS.has(filter))) {
        return {key: name(null), drifts, cut: (recorded) => cutTransactions(recorded, searchParams, frame)};
    }
    return {key: name([query.sort(), meaning(request.body ?? null, frame)]), drifts, cut: (recorded) => recorded};
}
