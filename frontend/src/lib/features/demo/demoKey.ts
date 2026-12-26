/**
 * The name of a question: what it asks, whatever the order it was written in.
 *
 * Its keys and the lists whose order says nothing are sorted, and what only says how the page draws is left out. Nothing
 * else is: a field written tomorrow is part of the name, so a request that carries it is a question nobody recorded.
 *
 * @module features/demo/demoKey
 */

export type Json = Record<string, unknown>;

export interface DemoRequest {
    method: string;
    /** Path and query, without the origin. */
    url: string;
    /** The JSON body, or null. */
    body: unknown;
}

/** A recorded period. Every one ends on the day of the recording. */
export interface DemoPeriod {
    name: string;
    /** Its first day as the app asks it: `min` for «everything». */
    start: string;
    /** The first day its answers show, where `start` is no day. */
    firstDay?: string;
}

/** What a question is read against. «Today», in the demo, is the day of the recording. */
export interface DemoFrame {
    recordedOn: string;
    periods: readonly DemoPeriod[];
    /**
     * The names of the periods a portfolio is recorded for, by how many brokers are chosen (`PORTFOLIO_PERIODS` of
     * `scripts/demo/parts.mjs`). Without it, and for a question that names no broker, all of them.
     */
    portfolioPeriods?: Readonly<Record<number, readonly string[]>>;
}

export const ALLOCATION = '/api/v1/portfolio/allocation';

/** Names that say how the page draws, not what it asks. */
const DRAWING_ONLY: ReadonlySet<string> = new Set(['max_points']);
/** The lists that follow the order of the clicks, beside those of ids (`…_ids`), on the one route that has them. */
const UNORDERED: Readonly<Record<string, readonly string[]>> = {[ALLOCATION]: ['classes', 'types', 'exclude_buckets']};

const byNumber = (list: number[]) => [...list].sort((a, b) => a - b);

/** The body with its keys and its unordered lists sorted: in any other list the order counts. */
function meaning(value: unknown, unordered: readonly string[], field = ''): unknown {
    if (Array.isArray(value)) {
        if (field.endsWith('_ids') && value.every((entry) => typeof entry === 'number')) return byNumber(value);
        if (unordered.includes(field)) return [...value].sort();
        return value.map((entry) => meaning(entry, unordered));
    }
    if (value !== null && typeof value === 'object') {
        return Object.fromEntries(
            Object.entries(value)
                .filter(([name, entry]) => entry !== undefined && !DRAWING_ONLY.has(name))
                .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
                .map(([name, entry]) => [name, meaning(entry, unordered, name)]),
        );
    }
    return value;
}

/** The name of the answer to a request. */
export function questionKey(request: DemoRequest): string {
    const {pathname, searchParams} = new URL(request.url, 'http://demo.invalid');
    const query = [...searchParams.entries()].filter(([name]) => !DRAWING_ONLY.has(name)).map(([name, value]) => `${name}=${value}`);
    return `${request.method.toUpperCase()} ${pathname} ${JSON.stringify([query.sort(), meaning(request.body ?? null, UNORDERED[pathname] ?? [])])}`;
}

/** Where a question names a currency: the one of its figures, or the two of a rate. */
const CURRENCY_FIELDS: ReadonlySet<string> = new Set(['target_currency', 'to', 'code', 'base', 'quote']);
const isCurrency = (value: unknown): value is string => typeof value === 'string' && /^[A-Z]{3}$/.test(value);

/** The currencies a question names. */
export function currenciesIn(key: string): string[] {
    const {query, body} = readKey(key);
    const fields = query.map((pair): [string, unknown] => [pair.split('=', 1)[0], pair.slice(pair.indexOf('=') + 1)]);
    const inside = (value: unknown): string[] => (value !== null && typeof value === 'object' ? Object.entries(value).flatMap(([name, entry]) => (CURRENCY_FIELDS.has(name) && isCurrency(entry) ? [entry] : inside(entry))) : []);
    return [...inside(Object.fromEntries(fields)), ...inside(body)];
}

/** The question a name stands for: its route, its query and its body, in the order of the name. */
export function readKey(key: string): {route: string; path: string; query: string[]; body: unknown} {
    const [method, path] = key.split(' ', 2);
    const route = `${method} ${path}`;
    const [query, body] = JSON.parse(key.slice(route.length + 1)) as [string[], unknown];
    return {route, path, query, body};
}
