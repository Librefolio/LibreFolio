/**
 * What the public demo shows in place of what the test database says (plan «Static Demo», SD-1): test names, users and
 * texts, the suppliers of prices and exchange rates, the web addresses and the logos. Only words change: no number, no
 * date, no order. It is applied to every recorded answer, and applying it twice changes nothing.
 *
 * The test database itself (`populate_mock_data.py`) is not touched: the tests and the guide's pictures count on it.
 */

import {siteIcon} from './icons.mjs';

/** What a supplier of prices or rates reads as. One recording serves four languages, so it is not translated. */
export const SIMULATED_SOURCE = 'Simulated';

/** The codes of the plugins that fetch prices, profiles and rates, and of the seed's own series. */
export const SUPPLIERS = new Set([
    // Asset prices and profiles
    'borsa_italiana',
    'coingecko',
    'css_scraper',
    'esma',
    'justetf',
    'manual_seed',
    'mockcount',
    'mockenrich',
    'mockprov',
    'yfinance',
    // Exchange rates
    'BANXICO',
    'BCB',
    'BCRA',
    'BCRP',
    'BDI',
    'BNR',
    'BOC',
    'BOE',
    'BOG',
    'BOI',
    'BOK',
    'CBC',
    'CBK',
    'CBN',
    'CNB',
    'ECB',
    'FED',
    'MOCKFX',
    'MOCKFX_FAIL',
    'NBP',
    'NBU',
    'NORGES',
    'RBI',
    'SARB',
    'SNB',
    'TRM',
]);

/** The plugins that exist for the tests: a catalogue of the demo does not list them. */
const MOCKS = new Set(['mockcount', 'mockenrich', 'mockprov', 'MOCKFX', 'MOCKFX_FAIL']);

/** Not suppliers: a rate typed by hand and a value computed from a schedule. The app reads both to decide what to draw. */
export const KEPT_SOURCES = new Set(['MANUAL', 'scheduled_investment']);

/** The seed's tags a person could have written: any other goes. */
export const KEPT_TAGS = new Set(['core', 'fees', 'giroconto', 'long-term', 'rebalance', 'review', 'speculative']);

/** Names that speak of a test or hold a date. Replaced wherever they stand, inside a sentence too. */
const NAMES = [
    ['Hidden Admin Broker', 'Personal Account'],
    ['Test KRW Stock', 'Korea Tech Stock'],
    ['BTP Italia 2028', 'BTP Italia'],
    ['BTP Più Sc Fb33 EUR', 'BTP Più'],
];

/** Whole texts of the seed with a better one: they speak of a test, name a supplier or hold a date. */
const TEXTS = new Map([
    ['Admin-only broker — invisible to e2e_test_user', 'Personal account'],
    ['Global developed markets ETF (accumulating) — served via JustETF', 'Global developed markets ETF (accumulating)'],
    ['Gold spot price (XAU/USD) via web scraping', 'Gold spot price (XAU/USD)'],
    ['Italian government bond (BTP Più, maturity Feb 2033) — current price scraped from Borsa Italiana', 'Italian government bond (BTP Più)'],
    ['Italian government inflation-linked bond maturing 2028', 'Italian government inflation-linked bond'],
    ['Test asset in KRW for WAC FX missing pair scenario', 'Technology company listed in South Korea'],
]);

/** Words by which the seed speaks of a test: a description that has one goes, a note loses the aside that has one. */
const TESTING = [/^\[[\w-]+\]|\btest\b|\be2e_|\bhidden\b|\bbackend\b|asset-attached|feeds lot/i, /\b(OWNER|EDITOR|VIEWER)\b/];
const speaksOfTests = (/** @type {string} */ text) => TESTING.some((pattern) => pattern.test(text));

/** The demo's assets are priced by «Simulated»: their catalogue lists it, or an asset's form shows no supplier. */
const SIMULATED_SUPPLIER = {code: SIMULATED_SOURCE, name: SIMULATED_SOURCE, description: 'Simulated prices', icon_url: null, kind: 'online_scraper', supports_search: false, tier: 'community', params_schema: [], accepted_identifier_types: []};

/** Web addresses and images: the demo sends nobody to another site and draws the app's own generic icons. */
const EMPTIED = new Set(['avatar_url', 'icon_url', 'portal_icon_url', 'portal_url', 'provider_url', 'user_avatar_url', 'user_url']);

/** Links a page offers: the guide's (`/mkdocs/…`) stay, one to another site goes. */
const LINKS = new Set(['help_url', 'page_url', 'privacy_url', 'provider_help_url', 'support_url', 'terms_url']);

const OUTSIDE = /^https?:\/\/(?!example\.com\/)/i;

/** An icon the instance keeps for another site: the address has that site inside, encoded, and nothing serves it here. */
const INSTANCE_ICON = '/api/v1/icons/';

/** The pages of the price suppliers, wherever else one is written. */
const SUPPLIER_SITE = /^https?:\/\/([a-z0-9-]+\.)*(borsaitaliana\.it|coingecko\.com|esma\.europa\.eu|finance\.yahoo\.com|justetf\.com|kitco\.com)([/?#]|$)/i;

/** A field that names a source: `provider`, `provider_code`, `providers_used`, `source_plugin_key`… */
const SOURCE_FIELD = /provider|source/i;

/** The test accounts that have no name of their own; the others keep theirs (`e2e_user_alice` → Alice). */
/** @type {Record<string, string>} */
const USERS = {admin: 'Charlie', user: 'Alex', user2: 'Robin', empty: 'Sam'};
/** @type {Record<string, string>} */
const ADDRESSES = {e2eadmin: 'charlie', e2e: 'alex', e2e2: 'robin', empty: 'sam'};

const supplierOf = (/** @type {string} */ code) => (SUPPLIERS.has(code) ? SIMULATED_SOURCE : code);

/**
 * A source as the backend writes it: a code, `provider:<code>`, or `CHAIN:<code>+<code>`.
 * @param {string} text
 * @param {boolean} inSourceField
 * @returns {string}
 */
function source(text, inSourceField) {
    if (text.startsWith('provider:')) return `provider:${supplierOf(text.slice('provider:'.length))}`;
    if (text.startsWith('CHAIN:')) return `CHAIN:${text.slice('CHAIN:'.length).split('+').map(supplierOf).join('+')}`;
    return inSourceField ? supplierOf(text) : text;
}

/**
 * @param {string} text
 * @returns {string}
 */
function words(text) {
    let out = text.replace(/([a-z0-9._+-]+)@test\.example\.com/gi, (/** @type {string} */ _, /** @type {string} */ local) => `${ADDRESSES[local] ?? local}@example.com`);
    out = out.replace(/\be2e_(?:test_|user_)?([a-z0-9]+)\b/g, (/** @type {string} */ _, /** @type {string} */ account) => USERS[account] ?? account.charAt(0).toUpperCase() + account.slice(1));
    for (const [from, to] of NAMES) out = out.replaceAll(from, to);
    return out;
}

/**
 * @param {any} value
 * @returns {any}
 */
function tags(value) {
    const kept = (/** @type {string[]} */ list) => list.filter((tag) => KEPT_TAGS.has(tag));
    if (Array.isArray(value)) return kept(value);
    if (typeof value !== 'string') return value;
    return kept(value.split(',')).join(',') || null;
}

/**
 * A note that the seed wrote for a test: `[marker] …` goes whole, an aside that speaks of one is cut out.
 * @param {string} text
 * @returns {string | null}
 */
function note(text) {
    if (/^\[[\w-]+\]/.test(text)) return null;
    return text.replace(/\s*\([^)]*\)/g, (/** @type {string} */ aside) => (speaksOfTests(aside) ? '' : aside));
}

/**
 * An address used as an identifier must stay one of its own: two assets keep two different ones (FNV-1a of the text).
 * @param {string} address
 * @returns {string}
 */
function placeholder(address) {
    let hash = 0x811c9dc5;
    for (const letter of address) hash = Math.imul(hash ^ /** @type {number} */ (letter.codePointAt(0)), 0x01000193) >>> 0;
    return `https://example.com/${hash.toString(16).padStart(8, '0')}`;
}

const isObject = (/** @type {any} */ node) => node !== null && typeof node === 'object' && !Array.isArray(node);

/**
 * A supplier's parameters: any address among them is an identifier too.
 * @param {any} node
 * @returns {any}
 */
function withoutAddresses(node) {
    if (typeof node === 'string') return OUTSIDE.test(node) ? placeholder(node) : node;
    if (Array.isArray(node)) return node.map(withoutAddresses);
    return isObject(node) ? Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, withoutAddresses(entry)])) : node;
}

/**
 * A transaction or a broker: the records whose description a user writes, and may be empty. What the app and its plugins
 * say of themselves (a scenario, a parameter, a catalogue) is left alone: their description must be there.
 */
const writtenByAUser = (/** @type {any} */ node) => ('broker_id' in node && 'quantity' in node) || 'allow_cash_overdraft' in node;

/** The catalogue of asset providers is the one whose entries have a search flag and a tier. */
const pricesAssets = (/** @type {any[]} */ list) => list.length > 0 && list.every((entry) => isObject(entry) && 'supports_search' in entry && 'tier' in entry);

/**
 * @param {any} node
 * @param {string} field
 * @returns {any}
 */
function record(node, field) {
    // An asset's bindings say which supplier its profile is read from: the demo's is read from nobody.
    if (field === 'enrichers' && isObject(node.config)) return null;
    // Their pages' addresses, one per supplier's code.
    if (field === 'page_urls') return {};
    const source = field === 'provider_params' ? withoutAddresses(node) : node;
    /** @type {Record<string, any>} */
    const out = Object.fromEntries(Object.entries(source).map(([name, entry]) => [words(name), name === 'tags' ? tags(entry) : clean(entry, name)]));
    if (writtenByAUser(node) && typeof out.description === 'string' && speaksOfTests(out.description)) out.description = null;
    return out;
}

/**
 * @param {any} node
 * @param {string} field
 * @returns {any}
 */
function clean(node, field) {
    if (siteIcon(node) !== null) return siteIcon(node);
    if (typeof node === 'string' && (EMPTIED.has(field) || node.startsWith(INSTANCE_ICON) || (LINKS.has(field) && OUTSIDE.test(node)))) return null;
    if (Array.isArray(node)) {
        const list = node.filter((entry) => !MOCKS.has(entry?.code ?? entry?.plugin_code ?? entry)).map((entry) => clean(entry, field));
        if (pricesAssets(list) && !list.some((entry) => entry.code === SIMULATED_SOURCE)) list.push({...SIMULATED_SUPPLIER});
        // Two suppliers read the same: a list of codes keeps one of each, or the app draws the same entry twice.
        return SOURCE_FIELD.test(field) && list.every((entry) => typeof entry === 'string') ? [...new Set(list)] : list;
    }
    if (isObject(node)) return record(node, field);
    if (typeof node !== 'string') return node;
    if (SUPPLIER_SITE.test(node) || (field?.startsWith('identifier') && OUTSIDE.test(node))) return placeholder(node);
    /** @type {string | null} */
    let text = TEXTS.get(node) ?? node;
    if (field === 'notes') {
        text = note(text);
        if (text === null) return null;
    }
    return words(source(text, SOURCE_FIELD.test(field)));
}

/**
 * A copy of a recorded answer as the demo hands it out.
 * @param {any} answer
 * @returns {any}
 */
export const showcase = (answer) => clean(answer, '');

/** Test words that must not be left in the demo, anywhere. */
const TEST_WORDS = [
    /e2e/i,
    /test\.example\.com/i,
    /hidden ?(admin )?broker/i,
    /Hidden→|→Hidden/,
    /test krw/i,
    /BTP Italia 2028|\bFb33\b/,
    /\(test\b|\bWAC FX\b|missing (FX )?pair/i,
    /^\[[\w-]+\]/,
    /\bmock(count|enrich|prov|fx)/i,
    /\b(access|wac|promote)-test\b|suggest-discover|balance-safe|delete-(safe|consume)|auto-prefund/i,
    /asset-attached|feeds lot|hidden from/i,
];

/** A fingerprint or an identifier: by chance its digits may read `e2e`, and it says nothing. */
const DIGITS = /(?<![a-z0-9])(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{12,})(?![a-z0-9])/gi;
const saysTest = (/** @type {string} */ text) => {
    const said = text.replace(DIGITS, '');
    return TEST_WORDS.some((pattern) => pattern.test(said));
};

/** Supplier names, which only the catalogues of what is installed may say: the plugins, their settings, the libraries. */
const SUPPLIER_WORDS = /just ?etf|yfinance|yahoo|coingecko|kitco|borsa[ _]?italiana|css_scraper|web scraping|\bscraped\b/i;

/**
 * What a cleaned answer still holds that the demo must not show, as `path: text`. An entry of a plugin catalogue (its
 * `code`, or `plugin_code`, is a supplier's) names its own supplier; elsewhere a supplier's code counts only in a field that names a
 * source: `BDI` is also Burundi's country code.
 * @param {any} value
 * @param {string} [path]
 * @param {string} [field]
 * @param {boolean} [catalogue]
 * @returns {string[]}
 */
export function leftovers(value, path = '', field = '', catalogue = false) {
    if (value !== null && typeof value === 'object') {
        // The catalogue's `default_order` lists the enrichers' codes per asset type; the app's own page lists its libraries.
        const own = catalogue || field === 'default_order' || field === 'backend_dependencies' || SUPPLIERS.has(value.code ?? value.plugin_code);
        return Object.entries(value).flatMap(([name, entry]) => {
            const at = path ? `${path}.${name}` : name;
            const inName = saysTest(name) || (!own && SUPPLIER_WORDS.test(name)) ? [`${at}: a key`] : [];
            return [...inName, ...leftovers(entry, at, Array.isArray(value) ? field : name, own)];
        });
    }
    // The name of the language a schema is written in, not a page the app opens.
    if (typeof value !== 'string' || (field === '$schema' && value.startsWith('https://json-schema.org/'))) return [];
    const supplier = !catalogue && (SUPPLIER_WORDS.test(value) || (SOURCE_FIELD.test(field) && value.split(/^provider:|^CHAIN:|\+/).some((code) => SUPPLIERS.has(code))));
    return supplier || value.startsWith(INSTANCE_ICON) || (/^\/demo\/icons\/|^\/api\/v1\/uploads\/file\//.test(value) && siteIcon(value) !== value) || /https?:\/\/(?!example\.com\/)/i.test(value) || saysTest(value) ? [`${path}: ${value.slice(0, 120)}`] : [];
}
