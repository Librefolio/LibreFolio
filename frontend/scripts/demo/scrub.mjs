/** What a recorded answer loses before anything reads it: the page that is recorded, the comparison and the demo see the same. */

import {siteIcon} from './icons.mjs';
import {SUPPLIERS} from './showcase.mjs';

/** Images and addresses of other sites. */
const ICONS = new Set(['icon_url', 'portal_url', 'avatar_url']);
/**
 * An address of the instance itself, under any name: the page loads it as an image or opens it as a link, not through the
 * demo's `fetch`, and the static site has nothing there.
 */
const INSTANCE = '/api/';
const UPLOADS = '/api/v1/uploads';
/** The preview of a file has its address in three forms: to see, to download and in small. On the site they are one. */
const FILE_PREVIEW = /^\/api\/v1\/uploads\/[^/]+\/preview$/;
const FORM = /\?(?:download=true|img_preview=\w+)$/;
const CACHES = '/api/v1/settings/cache/status';
/** `justetf_chart`: a supplier keeps what it read in caches named after itself. */
const OF_A_SUPPLIER = new RegExp(`^(?:${[...SUPPLIERS].join('|')})_`);

/**
 * No logo, no address, no account: the demo shows its own drawings (`icons.mjs`), generic icons elsewhere and a neutral
 * visitor, who looks at the administration too (`adminAnswers.mjs`). Of the uploaded files it lists the ones it has.
 * @param {string} path
 * @param {any} value
 * @returns {any}
 */
export function scrub(path, value) {
    /** @type {(node: any) => any} */
    const clean = (node) => {
        if (typeof node === 'string') return siteIcon(FILE_PREVIEW.test(path) ? node.replace(FORM, '') : node) ?? (node.startsWith(INSTANCE) ? null : node);
        if (Array.isArray(node)) return node.map(clean);
        if (node === null || typeof node !== 'object') return node;
        return Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, ICONS.has(name) ? siteIcon(entry) : clean(entry)]));
    };
    const answer = clean(value);
    if (path === UPLOADS && Array.isArray(answer?.items)) answer.items = answer.items.filter((/** @type {{url: string | null}} */ {url}) => url !== null);
    if (path === CACHES && Array.isArray(answer?.items)) for (const cache of answer.items) cache.name = cache.name.replace(OF_A_SUPPLIER, 'simulated_');
    if (path === '/api/v1/auth/me' && answer?.user) Object.assign(answer.user, {username: 'Demo', email: 'demo@example.com', is_superuser: true});
    if (path === '/api/v1/auth/users/me/deletion-preview' && answer) answer.username = 'Demo';
    return answer;
}
