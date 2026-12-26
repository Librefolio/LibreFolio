/**
 * The indexes the demo has: the assets marked as one. The curve of a portfolio is recorded against these alone
 * (`LEFT_OUT` of `parts.mjs`), and the bar names them when a visitor compares it with another asset.
 */
import {open} from './pairs.mjs';

const ASSETS = 'GET /api/v1/assets/query ';

/**
 * Read in the recorded list, in its order; undefined without it.
 * @param {Record<string, string>} answers Each question's file, as `readRecording` gives them.
 * @returns {{id: number, name: string}[] | undefined}
 */
export function markedIndexes(answers) {
    const key = Object.keys(answers).find((one) => one.startsWith(ASSETS));
    if (key === undefined) return undefined;
    /** @type {{id: number, display_name: string, is_benchmark?: boolean | null}[]} */
    const assets = open(answers[key]);
    return assets.filter(({is_benchmark}) => is_benchmark).map(({id, display_name}) => ({id, name: display_name}));
}
