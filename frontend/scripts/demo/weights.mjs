/**
 * «Copy current distribution» of the two planners: how much some assets weigh today, counting only them. The weights are
 * of a set of assets as a whole, so another set cannot be cut from it. The demo has the sets a visitor finds ready made
 * (all that is held, and what each broker holds) and those of the example plans; any other one is left out by choice.
 */

/** @typedef {{method: string, url: string, body: unknown}} Request */

const SOURCE = 'POST /api/v1/portfolio/allocation-source ';
const WEIGHTS = 'current_distribution';

/** Whether a question of the planners asks the weights of today. */
export const asksWeights = (/** @type {any} */ body) => Array.isArray(body?.requested_sections) && body.requested_sections.includes(WEIGHTS);

/**
 * The same question for each set of assets, group of brokers and currency.
 * @param {Request} request As the page asked it.
 * @param {{sets: number[][], groups: number[][], currencies: readonly string[]}} choices
 * @returns {Request[]}
 */
export const weightQuestions = ({method, url, body}, {sets, groups, currencies}) => sets.flatMap((asset_ids) => groups.flatMap((broker_ids) => currencies.map((target_currency) => ({method, url, body: {.../** @type {object} */ (body), asset_ids, broker_ids, target_currency}}))));

/**
 * The sets of assets whose weights are recorded, each in the order of its question's name; undefined without any, or every
 * hole would pass for one left out.
 * @param {Record<string, string>} answers Each question's file, as `readRecording` gives them.
 * @returns {number[][] | undefined}
 */
export function weightedSets(answers) {
    /** @type {Map<string, number[]>} */
    const sets = new Map();
    for (const question of Object.keys(answers)) {
        if (!question.startsWith(SOURCE)) continue;
        const body = JSON.parse(question.slice(SOURCE.length))[1];
        if (asksWeights(body)) sets.set(body.asset_ids.join(), body.asset_ids);
    }
    return sets.size > 0 ? [...sets.values()] : undefined;
}
