/**
 * The currencies the demo lists: those it is recorded in, and those of its assets. The list fills the menus that offer
 * every currency, and it also gives the whole app the names and the flags, and says which codes are currencies: an asset
 * in one it lacks would lose its flag, and its form would warn about it. The assets' ones are read in the recording.
 */
import {open} from './pairs.mjs';
import {CURRENCIES} from './parts.mjs';

const LISTS = 'GET /api/v1/utilities/currencies ';
const ASSETS = 'GET /api/v1/assets/query ';

/**
 * The recorded lists, one a language, cut to what the demo shows, each under its question; none without the assets.
 * @param {Record<string, string>} answers Each question's file, as `readRecording` gives them.
 * @returns {{key: string, answer: {items: {code: string}[]}}[]}
 */
export function shownCurrencies(answers) {
    const recorded = (/** @type {string} */ route) => Object.keys(answers).filter((key) => key.startsWith(route));
    const assets = recorded(ASSETS).flatMap((key) => open(answers[key]));
    if (assets.length === 0) return [];
    const shown = new Set([...CURRENCIES, ...assets.map(({currency}) => currency)]);
    return recorded(LISTS).map((key) => {
        const answer = open(answers[key]);
        return {key, answer: {...answer, items: answer.items.filter((/** @type {{code: string}} */ {code}) => shown.has(code))}};
    });
}
