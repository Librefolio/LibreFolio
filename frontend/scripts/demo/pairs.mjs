/**
 * The pairs of currencies the demo lists: those with a rate, between the currencies it is recorded in. The test database
 * configures many without any, as the tests need, and to a visitor a page of «no rate» would look broken; and the menus of
 * the currency offer what these pairs reach (`configuredOnly` of `CurrencySearchSelect`), so another one would offer
 * figures nobody recorded. The rates are read in the recording, which is not touched.
 */
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {CURRENCIES} from './parts.mjs';

const ROUTES = 'GET /api/v1/fx/providers/routes ';
const RATES = 'POST /api/v1/fx/currencies/convert ';

export const open = (/** @type {string} */ file) => JSON.parse(gunzipSync(readFileSync(file)).toString('utf8'));
/**
 * Whether both sides are currencies of the demo. No other pair is ever shown, so nobody asks its indicators.
 * @param {{base: string, quote: string}} pair
 */
export const isBetweenShown = ({base, quote}) => CURRENCIES.includes(base) && CURRENCIES.includes(quote);
/** Whether a question asks an indicator of a pair the demo never shows: the lists of the recorded app have them all, and ask their rolling return. */
export const isOfHiddenPair = (/** @type {string} */ question) => {
    if (!question.startsWith(RATES)) return false;
    const [{from_amount, to, signals}] = JSON.parse(question.slice(RATES.length))[1];
    return signals !== undefined && !isBetweenShown({base: from_amount.code, quote: to});
};
/** One name for both directions. */
const pairOf = (/** @type {string} */ a, /** @type {string} */ b) => [a, b].sort().join('/');

/**
 * The recorded list of the pairs, cut to those the demo shows, under its question; null when it was not recorded. A pair
 * whose rates nobody asked stays: the visit of the demo would find it.
 * @param {Record<string, string>} answers Each question's file, as `readRecording` gives them.
 * @returns {{key: string, answer: {items: {base: string, quote: string}[]}} | null}
 */
export function shownPairs(answers) {
    const key = Object.keys(answers).find((one) => one.startsWith(ROUTES));
    if (key === undefined) return null;
    /** @type {Map<string, boolean>} */
    const rated = new Map();
    for (const [question, file] of Object.entries(answers)) {
        if (!question.startsWith(RATES)) continue;
        // A series asks its pair first; an indicator has no rates of its own, and says nothing.
        const {from_amount, to, signals} = JSON.parse(question.slice(RATES.length))[1][0];
        const pair = pairOf(from_amount.code, to);
        if (signals === undefined && rated.get(pair) !== true) rated.set(pair, open(file).results.length > 0);
    }
    const answer = open(answers[key]);
    const shown = (/** @type {{base: string, quote: string}} */ pair) => isBetweenShown(pair) && rated.get(pairOf(pair.base, pair.quote)) !== false;
    return {key, answer: {...answer, items: answer.items.filter(shown)}};
}
