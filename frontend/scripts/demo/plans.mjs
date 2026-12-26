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
        for (const {proof, primary_solution} of plans) {
            const kinds = (primary_solution?.order_rows ?? []).map((/** @type {{kind: string}} */ order) => order.kind);
            if (proof?.kind !== 'optimal_proven') wrong.push(`${tool}: the plan is ${proof?.kind}, not optimal_proven`);
            if (kinds.filter((/** @type {string} */ kind) => kind === 'buy').length < 2) wrong.push(`${tool}: the plan has fewer than two purchases`);
            if (tool === SELLER && !kinds.includes('sell')) wrong.push(`${tool}: the plan has no sale`);
        }
        return wrong;
    });
    if (problems.length > 0) throw new Error(`The example plans cannot be shown; record them again:\n  ${problems.join('\n  ')}`);
}
