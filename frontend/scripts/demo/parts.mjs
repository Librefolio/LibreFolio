/**
 * The parts the public demo is recorded in: each is one test of `e2e/demo-recording.spec.ts`, with a folder of its own, and
 * can be recorded again alone. Their order is the site's: of two answers as close the first part's is handed out, so what
 * the pages open on comes first.
 */
import {existsSync} from 'node:fs';
import path from 'node:path';
import {INDEX, isRecorded, readIndex} from './recording.mjs';

/** @typedef {{pages: string[], everyCurrency?: boolean, tool?: string}} Kind `pages`: the app's routes it visits. `tool`: the one whose example plan it holds. */
/** @typedef {{name: string, kind: string, currency: string | null, tool?: string}} Part `kind`: which body of the spec records it. */

export const HOME = 'EUR';
export const CURRENCIES = [HOME, 'USD', 'GBP', 'CHF', 'JPY'];

const DASHBOARD = ['/dashboard'];
const BROKER = ['/brokers/[id]'];
const LISTS = ['/brokers', '/transactions', '/assets', '/fx'];
const TOOL = ['/tools', '/tools/[tool_code]'];

/**
 * Every part, by category, as `./dev.py mkdocs demo <category> <part>` names them. One that takes too long is split here.
 * @type {Record<string, Record<string, Kind>>}
 */
export const CATEGORIES = {
    tools: {
        pac: {pages: TOOL, tool: 'pac_allocator'},
        rebalancer: {pages: TOOL, tool: 'portfolio_rebalancer'},
    },
    dashboard: {
        'all-brokers': {pages: DASHBOARD, everyCurrency: true},
        'one-broker': {pages: DASHBOARD, everyCurrency: true},
        'broker-pairs': {pages: DASHBOARD, everyCurrency: true},
        // The other assets marked as an index, then any other asset chosen as one.
        indexes: {pages: DASHBOARD, everyCurrency: true},
        'other-indexes': {pages: DASHBOARD, everyCurrency: true},
        'first-day': {pages: DASHBOARD},
    },
    brokers: {
        pages: {pages: BROKER, everyCurrency: true},
        indexes: {pages: BROKER, everyCurrency: true},
        'other-indexes': {pages: BROKER, everyCurrency: true},
    },
    lists: {
        pages: {pages: LISTS, everyCurrency: true},
        settings: {pages: ['/settings/[...path]', '/files']},
        'first-day': {pages: LISTS},
    },
    assets: {
        pages: {pages: ['/assets/[id]'], everyCurrency: true},
        laboratory: {pages: ['/assets'], everyCurrency: true},
        'other-indexes': {pages: ['/assets'], everyCurrency: true},
        indicators: {pages: ['/assets/[id]']},
        'first-day': {pages: ['/assets/[id]']},
    },
    rates: {
        pages: {pages: ['/fx/[pair]']},
        indicators: {pages: ['/fx/[pair]']},
    },
};

/** @type {Record<string, string>} */
export const NOT_IN_THE_DEMO = {'/welcome': 'the first access of a new user, and «Demo» has finished it'};

/** The Tools' catalogue must be the plans' own; then what the pages open on, in euro; the pages opened on «everything» last. */
const order = (/** @type {Part} */ {kind, currency, tool}) => (tool ? 0 : kind.endsWith('first-day') ? 3 : currency === null || currency === HOME ? 1 : 2);

/** @type {Part[]} */
export const PARTS = Object.entries(CATEGORIES)
    .flatMap(([category, parts]) =>
        Object.entries(parts).flatMap(
            /** @returns {Part[]} */ ([part, {everyCurrency, tool}]) => {
                const kind = `${category} ${part}`;
                return everyCurrency ? CURRENCIES.map((currency) => ({name: `${kind} ${currency}`, kind, currency, tool})) : [{name: kind, kind, currency: null, tool}];
            },
        ),
    )
    .sort((a, b) => order(a) - order(b) || CURRENCIES.indexOf(a.currency ?? HOME) - CURRENCIES.indexOf(b.currency ?? HOME));

/**
 * The parts a command asks for; an error with the names there are, when it asks for none of them.
 * @param {{category: string, part?: string, currency?: string, filter?: string}} choice `category` and `part` may be `all`; the
 *     home currency brings the parts that have none, which are recorded in it.
 */
export function pickParts({category, part = 'all', currency, filter = ''}) {
    if (category !== 'all' && !Object.hasOwn(CATEGORIES, category)) throw new Error(`There is no category «${category}»: all, ${Object.keys(CATEGORIES).join(', ')}`);
    if (part !== 'all' && category === 'all') throw new Error(`«${part}» needs its category before it, not «all»`);
    if (part !== 'all' && !Object.hasOwn(CATEGORIES[category], part)) throw new Error(`There is no «${part}» in ${category}: all, ${Object.keys(CATEGORIES[category]).join(', ')}`);
    const kinds = (/** @type {Part} */ {kind}) => (category === 'all' || kind.startsWith(`${category} `)) && (part === 'all' || kind === `${category} ${part}`);
    const picked = PARTS.filter((one) => kinds(one) && (!currency || (one.currency ?? HOME) === currency) && one.name.includes(filter));
    if (picked.length === 0) throw new Error(`No part of ${category} ${part} is recorded ${currency ? `in ${currency} alone (${CURRENCIES.join(', ')}, where a part has one per currency)` : `with «${filter}» in its name`}`);
    return picked;
}

export const partFolder = (/** @type {string} */ root, /** @type {string} */ name) => path.join(root, name.replaceAll(' ', '-'));

/** The parts that finished, and those that did not or were never recorded, by name; `untouched`: of these, the ones no run has started. */
export function partsOnDisk(/** @type {string} */ root) {
    const names = PARTS.map(({name}) => name);
    const done = (/** @type {string} */ name) => existsSync(path.join(partFolder(root, name), INDEX));
    const missing = names.filter((name) => !done(name));
    return {recorded: names.filter(done), missing, untouched: missing.filter((name) => !existsSync(partFolder(root, name)))};
}

/** The finished parts of another day or API, or of a database before the last one: they would be recorded again. */
export function oldParts(/** @type {string} */ root, /** @type {{recordedOn: string, api: string}} */ {recordedOn, api}) {
    const {recorded} = partsOnDisk(root);
    const databases = recorded.map((name) => readIndex(partFolder(root, name))).filter((index) => index?.recordedOn === recordedOn && index.api === api);
    const database =
        databases
            .map((index) => index?.database ?? '')
            .sort()
            .at(-1) ?? '';
    return recorded.filter((name) => !isRecorded(partFolder(root, name), {recordedOn, api, database}));
}
