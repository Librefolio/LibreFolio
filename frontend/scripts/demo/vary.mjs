/**
 * From the questions a page asked to those it would ask with other brokers, another currency or another first day. The page
 * is visited for real once; the recorder multiplies what it said, and never writes a question of its own from memory.
 */

/** @typedef {{method: string, url: string, body: unknown}} Request */
/** @typedef {{brokers: number[], currency: string, start: string, benchmark?: number}} Choice */
/** @typedef {{request: Request, members: number[]}} Pack `members`: the questions in it, by their place in the list. */

const sorted = (/** @type {number[]} */ list) => [...list].sort((a, b) => a - b).join();

/**
 * The same question for another choice: only the values of `from` change, wherever they stand.
 * @param {Request} request
 * @param {Choice} from What the page had chosen when it asked.
 * @param {Partial<Choice>} to
 * @returns {Request}
 */
export function vary({method, url, body}, from, to) {
    /** @type {(node: any, field: string) => any} */
    const change = (node, field) => {
        if (field === 'broker_ids' && Array.isArray(node)) return to.brokers && sorted(node) === sorted(from.brokers) ? [...to.brokers] : node;
        if (Array.isArray(node)) return node.map((entry) => change(entry, ''));
        if (node !== null && typeof node === 'object') return Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, change(entry, name)]));
        if (field === 'target_currency') return to.currency && node === from.currency ? to.currency : node;
        if (field === 'comparison_asset_id') return to.benchmark !== undefined && node === from.benchmark ? to.benchmark : node;
        return to.start && node === from.start ? to.start : node;
    };
    return {method, url, body: change(body, '')};
}

/** The app's own order: where two recorded periods are as close, the first one answers. 3M is the one the pages open on. */
export const PRESETS = /** @type {const} */ (['3M', '1W', '1M', '6M', '1Y', '2Y', 'YTD', 'MAX', '3Y', '5Y', '10Y', 'MTD', 'QTD', 'WTD']);
/** What the pages ask from while «everything» has no first day yet (`dateRangeStore`). */
export const PENDING_START = '2000-01-01';

/**
 * What the pages would ask at a period, for each group of brokers and index: `from` is what they had chosen when they asked.
 * «Everything» may start at `min`, where the API takes it; where it wants a day, the page sends the first one, or its
 * placeholder until it knows it.
 * @param {Array<{requests: Request[], from: number[], groups: number[][], indexes: number[]}>} choices
 * @param {{starts: string[], from: Omit<Choice, 'brokers'>, currency: string, problem: (request: Request) => string | null}} period
 */
export const periodQuestions = (choices, {starts, from, currency, problem}) =>
    starts.flatMap((start) =>
        choices.flatMap(({requests, from: brokers, groups, indexes}) =>
            groups.flatMap((group) => indexes.flatMap((benchmark) => requests.map((request) => vary(request, {...from, brokers}, {brokers: group, currency, start, benchmark})).filter((request) => start !== 'min' || problem(request) === null))),
        ),
    );

/** The analyses that read days of their own (`OWN_DAYS_ANALYTICS` of the backend's `risk/plan.py`): alone, they leave the period unread. */
const OWN_DAYS = /^(?:trajectory_|yearly_returns$)/;

/** What the backend prepares the series on, beside the scope and the days: the indexes named, and whether the period is read. */
const preparedOn = (/** @type {any[]} */ analytics) => [[...new Set(analytics.map(({parameters}) => parameters?.comparison_asset_id))].sort(), analytics.every(({analytic_code}) => OWN_DAYS.test(analytic_code))];

/**
 * The risk questions that differ only in their analyses, put together: the backend prepares the series once for all. It
 * reads every asset of a request on the days they share, so only the questions with the same indexes go together.
 * @param {Request[]} asked
 * @param {number} most How many analyses the route takes.
 * @returns {Pack[]}
 */
export function packRisk(asked, most) {
    /** @type {Map<string, {members: number[], size: number}[]>} */
    const groups = new Map();
    asked.forEach(({body}, index) => {
        const {analytics, ...rest} = /** @type {{analytics: unknown[]}} */ (body);
        if (analytics.length > most) throw new Error(`A risk question has ${analytics.length} analyses, and the route takes ${most}`);
        const name = JSON.stringify([rest, preparedOn(analytics)]);
        const packs = groups.get(name) ?? [];
        groups.set(name, packs);
        const last = packs.at(-1);
        if (last && last.size + analytics.length <= most) {
            last.members.push(index);
            last.size += analytics.length;
        } else packs.push({members: [index], size: analytics.length});
    });
    return [...groups.values()].flat().map(({members}) => {
        const [first] = members;
        const {method, url, body} = asked[first];
        const analytics = members.flatMap((index) => /** @type {{analytics: any[]}} */ (asked[index].body).analytics).map((one, index) => ({...one, instance_id: `q${index}`}));
        return {members, request: {method, url, body: {.../** @type {object} */ (body), analytics}}};
    });
}

/**
 * The answer to each question of a pack, as if it had been asked alone.
 * @param {Pack} pack
 * @param {Request[]} asked
 * @param {any} answer
 * @returns {unknown[]}
 */
export function unpackRisk({members}, asked, answer) {
    const analyses = members.map((index) => /** @type {{analytics: any[]}} */ (asked[index].body).analytics);
    const total = analyses.reduce((sum, one) => sum + one.length, 0);
    if (answer.items.length !== total || answer.items.some((/** @type {any} */ item, /** @type {number} */ index) => item.instance_id !== `q${index}`)) throw new Error(`The risk answer does not have the ${total} analyses asked, in their order`);
    let from = 0;
    return analyses.map((own) => {
        const items = answer.items.slice(from, (from += own.length)).map((/** @type {any} */ item, /** @type {number} */ index) => ({...item, instance_id: own[index].instance_id}));
        return {...answer, items};
    });
}
