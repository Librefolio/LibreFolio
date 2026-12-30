/**
 * The parts the public demo is recorded in: each is one test of `e2e/demo-recording.spec.ts`, with a folder of its own, and
 * can be recorded again alone. Their order is the site's: of two answers as close the first part's is handed out, so what
 * the pages open on comes first.
 */
import {existsSync} from 'node:fs';
import path from 'node:path';
import {INDEX, isRecorded, readIndex} from './recording.mjs';

/** @typedef {{pages: string[], everyCurrency?: boolean, groups?: number[], tool?: string}} Kind `pages`: the app's routes it visits. `groups`: how many of the three brokers are chosen together. `tool`: the one whose example plan it holds. */
/** @typedef {{name: string, kind: string, currency: string | null, tool?: string}} Part `kind`: which body of the spec records it. */

export const HOME = 'EUR';
// What the demo is recorded for: the currencies and the periods here, the groups of brokers and the indexes in the parts below.
// Each of them multiplies the recording, its time and its weight.
export const CURRENCIES = [HOME, 'USD'];
/**
 * The ready periods. In the app's own order: where two recorded periods are as close, the first one answers. 3M is the one
 * the pages open on. This is the only list: the recording, the visit of the site and the demo's own calendar read it.
 */
export const PERIODS = /** @type {const} */ (['3M', '1W', '1M', '6M', '1Y', '2Y', 'YTD', 'MAX', '3Y', '5Y', '10Y', 'MTD', 'QTD', 'WTD']);

/**
 * The periods of a portfolio, by how many of the three brokers are chosen: each one is a portfolio to calculate again, and
 * the heaviest of the demo. One click brings all of them, so the pages have them all as they open and on one broker; a pair
 * is chosen among several, and its other periods are answered by the closest of these: the bar says so. «Everything» is
 * always kept: the app takes its first day from the answer, so the bar would be silent over another period. To add one, write
 * it here and record the parts that have `groups` again: the recording, the demo and the visit of the site read this list.
 * @type {Readonly<Record<number, readonly string[]>>}
 */
export const PORTFOLIO_PERIODS = {1: PERIODS, 2: ['3M', 'MAX'], 3: PERIODS};

/** What one press asks on the pages as they open, and for no other choice (`demoPlaces.ts`). */
const PRESSED = 'one-press';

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
        'all-brokers': {pages: DASHBOARD, everyCurrency: true, groups: [3]},
        'one-broker': {pages: DASHBOARD, everyCurrency: true, groups: [1]},
        'broker-pairs': {pages: DASHBOARD, everyCurrency: true, groups: [2]},
        // The other assets marked as an index.
        indexes: {pages: DASHBOARD, everyCurrency: true, groups: [3, 2, 1]},
        // The allocation without each class, type, bucket and asset in turn: with another choice beside, the bar tells the filter.
        [PRESSED]: {pages: DASHBOARD, everyCurrency: true},
        'first-day': {pages: DASHBOARD},
    },
    brokers: {
        // As the pages open: every other choice is answered by the Dashboard on that broker.
        pages: {pages: BROKER},
        [PRESSED]: {pages: BROKER, everyCurrency: true},
    },
    lists: {
        pages: {pages: LISTS, everyCurrency: true},
        settings: {pages: ['/settings/[...path]', '/files']},
        [PRESSED]: {pages: ['/transactions', '/settings/[...path]']},
        'first-day': {pages: LISTS},
    },
    assets: {
        pages: {pages: ['/assets/[id]'], everyCurrency: true},
        laboratory: {pages: ['/assets'], everyCurrency: true},
        // Any other asset chosen as an index.
        'other-indexes': {pages: ['/assets'], everyCurrency: true},
        indicators: {pages: ['/assets/[id]']},
        // «Converted into»: the pages of the assets with prices in another currency, and every line and indicator.
        converted: {pages: ['/assets/[id]'], everyCurrency: true},
        [PRESSED]: {pages: ['/assets', '/assets/[id]']},
        'first-day': {pages: ['/assets/[id]']},
    },
    rates: {
        pages: {pages: ['/fx/[pair]']},
        indicators: {pages: ['/fx/[pair]']},
    },
};

/**
 * The parts nobody records, by choice: neither asked nor missing. What a visitor finds in their place is told by the bar.
 * @type {Record<string, string>}
 */
export const LEFT_OUT = {
    'dashboard other-indexes': 'the curve of a portfolio against an asset that is not marked as an index would double the recording; the figures and the table are there, and the bar names the indexes it has',
    'assets other-index-windows': 'the curves of the laboratory over a shorter window, against an asset that is not marked as an index: they are there over the period, and the bar names the indexes that have them all',
    'lists indicator-previews': 'an indicator tried in the chart settings is calculated on points the page makes up, two clicks away: the window opens and is used, and the bar says that its preview is not there',
    'tools other-weights': 'the weights of today depend on the whole set of assets, and there are thousands of sets: those a visitor finds ready ticked and those of the examples are there, and with others the targets are typed',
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
    if (Object.hasOwn(LEFT_OUT, `${category} ${part}`)) throw new Error(`«${category} ${part}» is left out of the demo by choice: ${LEFT_OUT[`${category} ${part}`]}`);
    if (part !== 'all' && !Object.hasOwn(CATEGORIES[category], part)) throw new Error(`There is no «${part}» in ${category}: all, ${Object.keys(CATEGORIES[category]).join(', ')}`);
    const kinds = (/** @type {Part} */ {kind}) => (category === 'all' || kind.startsWith(`${category} `)) && (part === 'all' || kind === `${category} ${part}`);
    const picked = PARTS.filter((one) => kinds(one) && (!currency || (one.currency ?? HOME) === currency) && one.name.includes(filter));
    if (picked.length === 0) throw new Error(`No part of ${category} ${part} is recorded ${currency ? `in ${currency} alone (${CURRENCIES.join(', ')}, where a part has one per currency)` : `with «${filter}» in its name`}`);
    return picked;
}

/**
 * The groups of brokers a part asks for in a period: only the parts that declare `groups` leave some out.
 * @param {string} kind
 * @param {string} period
 * @param {number[][]} groups
 */
export function groupsIn(kind, period, groups) {
    const [category, part] = kind.split(' ');
    return CATEGORIES[category][part].groups ? groups.filter(({length}) => PORTFOLIO_PERIODS[length].includes(period)) : groups;
}

export const partFolder = (/** @type {string} */ root, /** @type {string} */ name) => path.join(root, name.replaceAll(' ', '-'));

/** The parts that finished, and those that did not or were never recorded, by name; `untouched`: of these, the ones no run has started. */
export function partsOnDisk(/** @type {string} */ root) {
    const names = PARTS.map(({name}) => name);
    const done = (/** @type {string} */ name) => existsSync(path.join(partFolder(root, name), INDEX));
    const missing = names.filter((name) => !done(name));
    return {recorded: names.filter(done), missing, untouched: missing.filter((name) => !existsSync(partFolder(root, name)))};
}

/**
 * The currencies a site was recorded in, from the parts it lacks. A nightly leaves out every part of the dollar, on purpose;
 * a currency with only some of its parts missing is still one of the site's: what a visitor asks in it is a hole, and is told.
 * @param {readonly string[]} missing
 */
export const recordedCurrencies = (missing) => CURRENCIES.filter((code) => PARTS.some(({name, currency}) => currency === code && !missing.includes(name)));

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
