/**
 * The comparison of two answers to one question, field by field: what the demo would hand out against what the page
 * received live. Only the time of the computation may differ, and only where it is written here.
 */

/** The field that says when an answer was computed, whatever the question. */
const CLOCK_FIELDS = new Set(['computed_at']);

/**
 * The same under a name that elsewhere is a day of the data, so by question and exact path. The profile's `as_of` is the
 * server's time before the read (`FAProfileQueryResponse`); the allocation's `as_of` is a day, and must be equal.
 * @type {Readonly<Record<string, readonly string[]>>}
 */
const CLOCK_PATHS = {'POST /api/v1/assets/profile/query': ['.as_of']};

/**
 * How many values an answer holds: what a comparison has really read.
 * @param {unknown} node
 * @returns {number}
 */
export const countValues = (node) => (node !== null && typeof node === 'object' ? Object.values(node).reduce((sum, one) => sum + countValues(one), 0) : 1);

/**
 * Where two answers differ, as paths; at most `limit` of them.
 * @param {any} a
 * @param {any} b
 * @param {{limit?: number, route?: string}} [options] `route`: the question both answer, `<method> <path>`.
 * @returns {string[]}
 */
export function differences(a, b, {limit = 5, route = ''} = {}) {
    const clockPaths = CLOCK_PATHS[route] ?? [];
    /** @type {string[]} */
    const found = [];
    /** @type {(a: any, b: any, at: string) => void} */
    const look = (a, b, at) => {
        if (found.length >= limit || Object.is(a, b)) return;
        if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) !== Array.isArray(b)) {
            found.push(`${at || '.'}: ${JSON.stringify(a)?.slice(0, 80)} ≠ ${JSON.stringify(b)?.slice(0, 80)}`);
        } else if (Array.isArray(a) && a.length !== b.length) {
            found.push(`${at || '.'}: ${a.length} ≠ ${b.length} entries`);
        } else {
            for (const name of new Set([...Object.keys(a), ...Object.keys(b)])) {
                const path = `${at}.${name}`;
                // Its time may differ, not its presence.
                const isClock = CLOCK_FIELDS.has(name) || clockPaths.includes(path);
                if (isClock && typeof a[name] === typeof b[name]) continue;
                look(a[name], b[name], path);
            }
        }
    };
    look(a, b, '');
    return found;
}
