/**
 * The two plans of the public demo: the example «Calculate» shows, one for each Tool. They are checked where they are
 * recorded and again where the site is made, since the app refuses an answer made for another contract.
 */
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';

const COMPUTE = 'POST /api/v1/tools/compute';
const CATALOG = 'GET /api/v1/tools/catalog';
/** The Tool that sells, whose example must show a sale. */
const SELLER = 'portfolio_rebalancer';
/** The search is over, and the last check of its answer does not agree: another draft may do. It happens on a day in tens. */
const NOT_CONFIRMED = 'allocation.proof_not_confirmed';

/**
 * The contract each Tool of the build has.
 * @param {string} contracts The text of `src/lib/api/tool-contracts.openapi.json`.
 * @returns {Record<string, string>}
 */
export function toolFingerprints(contracts) {
    /** @type {{toolCode: string, schemaFingerprint: string}[]} */
    const tools = JSON.parse(contracts)['x-librefolio-tools'].tools;
    return Object.fromEntries(tools.map(({toolCode, schemaFingerprint}) => [toolCode, schemaFingerprint]));
}

/** What a plan does not show. @type {(tool: string, plan: any) => string[]} */
function orderProblems(tool, {primary_solution}) {
    const kinds = (primary_solution?.order_rows ?? []).map((/** @type {{kind: string}} */ order) => order.kind);
    const wrong = [];
    if (kinds.filter((/** @type {string} */ kind) => kind === 'buy').length < 2) wrong.push(`${tool}: the plan has fewer than two purchases`);
    if (tool === SELLER && !kinds.includes('sell')) wrong.push(`${tool}: the plan has no sale`);
    return wrong;
}

/**
 * The first of the drafts whose plan is proven the best: one and the same answer is judged here and recorded after, since a
 * second calculation may end elsewhere. The next draft is tried only when the proof was not confirmed; anything
 * else that is wrong stops at once. Nothing of a draft left aside is given back.
 * @template Draft
 * @template Made
 * @param {{tool: string, fingerprint: string, drafts: readonly Draft[], calculate: (draft: Draft) => Promise<{answer: any, made: Made}>, say?: (line: string) => void}} choice
 *   `answer`: of `/tools/compute`, for the plan.
 * @returns {Promise<{answer: any, made: Made}>}
 */
export async function firstProven({tool, fingerprint, drafts, calculate, say = () => {}}) {
    for (const [index, draft] of drafts.entries()) {
        const one = await calculate(draft);
        const found = one.answer?.results?.[0];
        const {proof} = found?.result ?? {};
        const wrong = [];
        if (found?.status !== 'success') wrong.push(`${tool}: no plan`);
        else {
            if (found.schema_fingerprint !== fingerprint) wrong.push(`${tool}: calculated with another contract than the build's`);
            if (proof?.kind !== 'optimal_proven' && proof?.reason_code !== NOT_CONFIRMED) wrong.push(`${tool}: the plan is ${proof?.kind} (${proof?.reason_code}), not optimal_proven`);
            wrong.push(...orderProblems(tool, found.result));
        }
        const which = `${tool}: draft ${index + 1} of ${drafts.length}`;
        if (wrong.length > 0) throw new Error(`${which} cannot be shown:\n  ${wrong.join('\n  ')}`);
        if (proof.kind === 'optimal_proven') {
            say(`${which} is proven, and recorded`);
            return one;
        }
        say(`${which} is left aside: ${NOT_CONFIRMED}, within ${proof.margin?.amount} ${proof.margin?.currency}`);
    }
    throw new Error(`${tool}: none of the ${drafts.length} drafts is proven (${NOT_CONFIRMED})`);
}

/**
 * Stops, naming everything wrong, unless each Tool has its preview and a plan worth showing.
 * @param {{answers: Record<string, string>}} recording What `readRecording` gives.
 * @param {Record<string, string>} tools `toolFingerprints` of the build.
 */
export function checkPlans({answers}, tools) {
    const read = (/** @type {string} */ route) =>
        Object.entries(answers)
            .filter(([key]) => key.startsWith(`${route} `))
            .map(([, file]) => JSON.parse(gunzipSync(readFileSync(file)).toString('utf8')));
    /** @type {{tool_code: string, schema_fingerprint: string, status: string, result?: any}[]} */
    const results = read(COMPUTE).flatMap(({results}) => results);
    /** @type {{tool_code: string, schema_fingerprint: string}[]} */
    const listed = read(CATALOG).flatMap(({items}) => items);

    const problems = Object.entries(tools).flatMap(([tool, fingerprint]) => {
        const found = results.filter((one) => one.tool_code === tool && one.status === 'success');
        const plans = found.filter(({result}) => result.operation === 'plan').map(({result}) => result);
        const wrong = [];
        if (!listed.some((one) => one.tool_code === tool && one.schema_fingerprint === fingerprint)) wrong.push(`the catalogue does not list ${tool} with the contract of the build`);
        if (found.some((one) => one.schema_fingerprint !== fingerprint)) wrong.push(`${tool}: recorded with another contract than the build's`);
        if (plans.length === 0) wrong.push(`${tool}: no plan`);
        if (!found.some(({result}) => result.result_state === 'preview_ready')) wrong.push(`${tool}: no preview`);
        for (const plan of plans) {
            if (plan.proof?.kind !== 'optimal_proven') wrong.push(`${tool}: the plan is ${plan.proof?.kind}, not optimal_proven`);
            wrong.push(...orderProblems(tool, plan));
        }
        return wrong;
    });
    if (problems.length > 0) throw new Error(`The example plans cannot be shown; record them again:\n  ${problems.join('\n  ')}`);
}
