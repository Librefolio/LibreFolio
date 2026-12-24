/**
 * The comparison of two answers to one question, field by field: what the demo would hand out against what the page
 * received live. Only what is written here may differ: the time of the computation, and what an indicator read before the
 * period.
 */

/** The field that says when an answer was computed, whatever the question. */
const CLOCK_FIELDS = new Set(['computed_at']);

/**
 * The same under a name that elsewhere is a day of the data, so by question and exact path. The profile's `as_of` is the
 * server's time before the read (`FAProfileQueryResponse`); the allocation's `as_of` is a day, and must be equal. What the
 * planners copy says when it was read, and a plugin when its count of calls starts again.
 * @type {Readonly<Record<string, RegExp>>}
 */
const CLOCK_PATHS = {
    'POST /api/v1/assets/profile/query': /^\.as_of$/,
    'POST /api/v1/portfolio/allocation-source': /^\.(?:snapshot\.generated_at|provenance\.\d+\.captured_at)$/,
    'GET /api/v1/settings/plugins': /^\.plugins\.\d+\.call_usage\.windows\.\d+\.resets_at$/,
};

/**
 * An indicator recorded alone, against the same one asked beside others (`demoBatch.ts`): how many days it read before the
 * period, and the last digits of its values, on the scale of its largest one: a MACD crosses zero. Nothing else of it, its
 * state above all.
 */
const INDICATOR_COUNTS = /^\.(?:items|signal_results)\.\d+\.signals\.\d+\.(?:availability\.input_coverage\.(?:first_available_date|requested_points|available_points)|warmup\.used_points)$/;
const INDICATOR_VALUES = /^\.(?:items|signal_results)\.\d+\.signals\.\d+\.series\./;
const INDICATOR = /^\.(?:items|signal_results)\.\d+\.signals\.\d+$/;
const INDICATOR_PRECISION = 1e-7;
const INDICATOR_ROUTES = new Set(['POST /api/v1/assets/prices/query', 'POST /api/v1/fx/currencies/convert']);

/** @type {(node: unknown) => number} */
const largest = (node) => (typeof node === 'number' ? Math.abs(node) : node !== null && typeof node === 'object' ? Object.values(node).reduce((most, entry) => Math.max(most, largest(entry)), 0) : 0);

/**
 * A pair of currencies with no rate at all: how many days lack one, and from which, is counted over the days asked, and the
 * demo recorded them all. No screen reads these two of the rates' answer (`fxIssueSentence` is for prices).
 */
const RATES_ROUTE = 'POST /api/v1/fx/currencies/convert';
const MISSING_RATE_COUNTS = /^\.fx_issues\.\d+\.(?:first_date|count)$/;

/**
 * The bars by year are recorded with every index: one without prices makes the whole answer `partial`, and the page treats
 * it as `ok` (`benchmarkBarsRequests.svelte.ts`).
 */
const YEARLY_ROUTE = 'POST /api/v1/risk/query';
const isYearlyStatus = (/** @type {any} */ a, /** @type {any} */ b) => a?.analytic_code === 'yearly_returns' && a.status === 'partial' && b?.status === 'ok';

/**
 * A number in its shortest writing, exact: `10.000000` and `1E+1` are `1e1`. Null when the value is not a number.
 * @param {unknown} value
 */
export function exactNumber(value) {
    if (typeof value !== 'string' && typeof value !== 'number') return null;
    const [, sign, whole, fraction = '', power = '0'] = /^(-?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$/i.exec(String(value)) ?? [];
    if (whole === undefined) return null;
    const digits = `${whole}${fraction}`.replace(/^0+/, '');
    const short = digits.replace(/0+$/, '');
    return short === '' ? '0' : `${sign}${short}e${Number(power) - fraction.length + digits.length - short.length}`;
}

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
 * @param {{limit?: number, route?: string, asNumbers?: boolean}} [options] `route`: the question both answer, `<method>
 * <path>`. `asNumbers`: two writings of one number (`10.0`, `10.000000`) are equal.
 * @returns {string[]}
 */
export function differences(a, b, {limit = 5, route = '', asNumbers = false} = {}) {
    const clockPath = CLOCK_PATHS[route];
    const hasIndicators = INDICATOR_ROUTES.has(route);
    let scale = 0;
    /** @type {string[]} */
    const found = [];
    /** @type {(a: any, b: any, at: string) => void} */
    const look = (a, b, at) => {
        if (found.length >= limit || Object.is(a, b)) return;
        if (asNumbers && exactNumber(a) !== null && exactNumber(a) === exactNumber(b)) return;
        if (route === RATES_ROUTE && typeof a === typeof b && MISSING_RATE_COUNTS.test(at)) return;
        if (hasIndicators && typeof a === typeof b && INDICATOR_COUNTS.test(at)) return;
        if (hasIndicators && INDICATOR.test(at)) scale = largest(b?.series);
        if (hasIndicators && typeof a === 'number' && typeof b === 'number' && INDICATOR_VALUES.test(at) && Math.abs(a - b) <= INDICATOR_PRECISION * scale) return;
        if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) !== Array.isArray(b)) {
            found.push(`${at || '.'}: ${JSON.stringify(a)?.slice(0, 80)} ≠ ${JSON.stringify(b)?.slice(0, 80)}`);
        } else if (Array.isArray(a) && a.length !== b.length) {
            found.push(`${at || '.'}: ${a.length} ≠ ${b.length} entries`);
        } else {
            for (const name of new Set([...Object.keys(a), ...Object.keys(b)])) {
                const path = `${at}.${name}`;
                // Its time may differ, not its presence.
                const isClock = CLOCK_FIELDS.has(name) || clockPath?.test(path);
                if (isClock && typeof a[name] === typeof b[name]) continue;
                if (route === YEARLY_ROUTE && name === 'status' && isYearlyStatus(a, b)) continue;
                look(a[name], b[name], path);
            }
        }
    };
    look(a, b, '');
    return found;
}
